"""FastAPI application for Dance Audio Engineer."""

import os
import uuid
import tempfile
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ..analysis.waveform import analyze_track, extract_waveform_peaks
from ..analysis.beatgrid import detect_beatgrid
from ..analysis.structure import detect_structure
from ..analysis.motif import search_motif, index_track_for_motif_search, cluster_motif_occurrences
from ..edl.engine import EDLEngine
from ..edl.renderer import render_edl, render_preview
from ..llm.planner import CommandPlanner
from ..models.track import Track, BeatGrid, WaveformPeaks, Section, MotifCluster
from ..models.edl import EDL, RenderParams, EditCandidate
from ..models.commands import EditPlan, CommandResponse
from ..models.project import ProjectSummary

app = FastAPI(
    title="Dance Audio Engineer API",
    description="Audio analysis and editing engine for dance music",
    version="0.1.0"
)

# CORS for Electron app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage (would be SQLite in production)
tracks_cache = {}
beatgrids_cache = {}
motif_indices_cache = {}
edl_engines = {}
projects = {}


# ============ Health Check ============

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": "0.1.0"}


# ============ Track Analysis ============

class AnalyzeRequest(BaseModel):
    file_path: str


class AnalyzeResponse(BaseModel):
    track: Track
    waveform: WaveformPeaks


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest):
    """
    Analyze a track and return basic info + waveform.

    This is the first endpoint called after loading a file.
    """
    file_path = request.file_path

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        track = analyze_track(file_path)
        waveform = extract_waveform_peaks(file_path)

        # Cache for later use
        tracks_cache[track.id] = track

        return AnalyzeResponse(track=track, waveform=waveform)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ Beat Grid ============

class BeatGridRequest(BaseModel):
    file_path: str
    manual_tempo: Optional[float] = None
    manual_offset: Optional[float] = None
    time_signature: tuple = (4, 4)


class BeatGridResponse(BaseModel):
    beat_grid: BeatGrid


@app.post("/beatgrid", response_model=BeatGridResponse)
async def get_beatgrid(request: BeatGridRequest):
    """Detect beat grid for a track."""
    file_path = request.file_path

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        beat_grid = detect_beatgrid(
            file_path,
            manual_tempo=request.manual_tempo,
            manual_offset=request.manual_offset,
            time_signature=request.time_signature
        )

        # Cache
        track_id = f"track_{hash(file_path) % 10000}"
        beatgrids_cache[track_id] = beat_grid

        return BeatGridResponse(beat_grid=beat_grid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ Structure Detection ============

class StructureRequest(BaseModel):
    file_path: str
    track_id: Optional[str] = None


class StructureResponse(BaseModel):
    sections: List[dict]
    repeated_regions: List[dict]


@app.post("/structure", response_model=StructureResponse)
async def get_structure(request: StructureRequest):
    """Detect song structure and repeated regions."""
    file_path = request.file_path

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    # Get or detect beat grid
    track_id = request.track_id or f"track_{hash(file_path) % 10000}"
    beat_grid = beatgrids_cache.get(track_id)

    if not beat_grid:
        beat_grid = detect_beatgrid(file_path)
        beatgrids_cache[track_id] = beat_grid

    try:
        sections, repeated_regions = detect_structure(file_path, beat_grid)

        return StructureResponse(
            sections=[s.model_dump() for s in sections],
            repeated_regions=repeated_regions
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ Motif Search ============

class MotifSearchRequest(BaseModel):
    file_path: str
    snippet_start: float
    snippet_end: float
    track_id: Optional[str] = None


class MotifSearchResponse(BaseModel):
    occurrences: List[dict]
    clusters: List[dict]


@app.post("/motif/search", response_model=MotifSearchResponse)
async def motif_search(request: MotifSearchRequest):
    """Search for occurrences of a selected snippet."""
    file_path = request.file_path

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    track_id = request.track_id or f"track_{hash(file_path) % 10000}"

    # Get or create motif index
    if track_id not in motif_indices_cache:
        motif_indices_cache[track_id] = index_track_for_motif_search(file_path)

    # Get beat grid for alignment
    beat_grid = beatgrids_cache.get(track_id)

    try:
        occurrences = search_motif(
            file_path,
            request.snippet_start,
            request.snippet_end,
            motif_index=motif_indices_cache[track_id],
            beat_grid=beat_grid
        )

        # Cluster occurrences
        clusters = []
        if beat_grid and len(occurrences) > 1:
            clusters = cluster_motif_occurrences(occurrences, beat_grid)

        return MotifSearchResponse(
            occurrences=[o.model_dump() for o in occurrences],
            clusters=[c.model_dump() for c in clusters]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ Command Processing ============

class CommandRequest(BaseModel):
    command: str
    project_id: str
    file_path: str


@app.post("/command", response_model=CommandResponse)
async def process_command(request: CommandRequest):
    """Process a natural language command."""
    try:
        # Get or create project context
        track_id = f"track_{hash(request.file_path) % 10000}"

        # Get beat grid
        beat_grid = beatgrids_cache.get(track_id)
        if not beat_grid:
            beat_grid = detect_beatgrid(request.file_path)
            beatgrids_cache[track_id] = beat_grid

        # Get or create EDL engine
        if request.project_id not in edl_engines:
            track = tracks_cache.get(track_id) or analyze_track(request.file_path)
            edl_engines[request.project_id] = EDLEngine(
                track_id=track_id,
                track_duration=track.duration,
                beat_grid=beat_grid
            )

        engine = edl_engines[request.project_id]

        # Build project summary
        sections, repeats = [], []
        try:
            sections, repeats = detect_structure(request.file_path, beat_grid)
        except:
            pass

        summary = ProjectSummary(
            track_duration=engine.track_duration,
            tempo=beat_grid.tempo,
            tempo_confidence=beat_grid.tempo_confidence,
            bar_count=len(beat_grid.bars),
            sections=[s.model_dump() for s in sections],
            repeated_regions=repeats,
            current_edl_duration=engine.edl.duration,
            clip_count=len(engine.edl.clips)
        )

        # Plan actions
        planner = CommandPlanner()
        edit_plan = planner.plan(request.command, summary)

        # Execute actions if confident
        if edit_plan.confidence >= 0.7 and not edit_plan.needs_confirmation:
            candidates = []
            for action in edit_plan.actions:
                action_candidates = engine.apply_action(action)
                candidates.extend(action_candidates)

            # Apply best candidate
            if candidates:
                best = max(candidates, key=lambda c: c.score)
                engine.set_edl(best.edl)

            return CommandResponse(
                success=True,
                edit_plan=edit_plan,
                changes_summary=f"Applied: {edit_plan.intent_summary}"
            )
        else:
            return CommandResponse(
                success=True,
                edit_plan=edit_plan,
                changes_summary="Awaiting confirmation"
            )

    except Exception as e:
        return CommandResponse(
            success=False,
            error=str(e)
        )


# ============ EDL Operations ============

class ApplyEditRequest(BaseModel):
    project_id: str
    candidate_id: str
    edl: dict


@app.post("/edl/apply")
async def apply_edit(request: ApplyEditRequest):
    """Apply a selected edit candidate."""
    if request.project_id not in edl_engines:
        raise HTTPException(status_code=404, detail="Project not found")

    engine = edl_engines[request.project_id]

    try:
        edl = EDL(**request.edl)
        engine.set_edl(edl)
        return {"success": True, "duration": engine.edl.duration}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/edl/{project_id}")
async def get_edl(project_id: str):
    """Get current EDL for a project."""
    if project_id not in edl_engines:
        raise HTTPException(status_code=404, detail="Project not found")

    engine = edl_engines[project_id]
    return engine.edl.model_dump()


# ============ Rendering ============

class RenderRequest(BaseModel):
    project_id: str
    file_path: str
    output_path: str
    format: str = "wav"
    sample_rate: int = 44100
    bitrate: int = 320
    normalize: bool = True


@app.post("/render/final")
async def render_final(request: RenderRequest, background_tasks: BackgroundTasks):
    """Render final output file."""
    if request.project_id not in edl_engines:
        raise HTTPException(status_code=404, detail="Project not found")

    engine = edl_engines[request.project_id]

    params = RenderParams(
        format=request.format,
        sample_rate=request.sample_rate,
        bitrate=request.bitrate,
        normalize=request.normalize
    )

    try:
        output_path = render_edl(
            engine.edl,
            request.file_path,
            request.output_path,
            params
        )
        return {"success": True, "output_path": output_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class PreviewRequest(BaseModel):
    project_id: str
    file_path: str
    start_time: float = 0.0
    duration: float = 10.0


@app.post("/render/preview")
async def render_preview_endpoint(request: PreviewRequest):
    """Render a quick preview."""
    if request.project_id not in edl_engines:
        raise HTTPException(status_code=404, detail="Project not found")

    engine = edl_engines[request.project_id]

    try:
        preview_path = render_preview(
            engine.edl,
            request.file_path,
            preview_duration=request.duration,
            start_time=request.start_time
        )
        return FileResponse(preview_path, media_type="audio/wav")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ Startup/Shutdown ============

@app.on_event("startup")
async def startup():
    """Initialize on startup."""
    print("Dance Audio Engineer engine started")


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown."""
    # Clean up temporary files
    import glob
    for f in glob.glob(os.path.join(tempfile.gettempdir(), 'preview_*.wav')):
        try:
            os.unlink(f)
        except:
            pass
