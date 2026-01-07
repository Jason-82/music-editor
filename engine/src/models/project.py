"""Project and version management models."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime


class ProjectVersion(BaseModel):
    """A snapshot of the project state (for undo/redo)."""

    id: str
    version_number: int
    timestamp: datetime
    label: str  # User-friendly description
    edl_snapshot: Dict[str, Any]  # Serialized EDL

    # Command that created this version
    command: Optional[str] = None


class Project(BaseModel):
    """A complete project with track, analysis, and edit history."""

    id: str
    name: str
    created_at: datetime
    updated_at: datetime

    # Track info
    track_path: str
    track_id: str

    # Cached analysis
    beat_grid_cache: Optional[Dict[str, Any]] = None
    sections_cache: Optional[List[Dict[str, Any]]] = None
    waveform_cache_path: Optional[str] = None

    # Current EDL
    current_edl: Dict[str, Any]

    # Version history
    versions: List[ProjectVersion] = []
    current_version: int = 0

    # UI state
    selected_region_start: Optional[float] = None
    selected_region_end: Optional[float] = None
    playhead_position: float = 0.0
    zoom_level: float = 1.0

    def get_version(self, version_number: int) -> Optional[ProjectVersion]:
        """Get a specific version."""
        for v in self.versions:
            if v.version_number == version_number:
                return v
        return None

    def can_undo(self) -> bool:
        return self.current_version > 0

    def can_redo(self) -> bool:
        return self.current_version < len(self.versions) - 1


class ProjectSummary(BaseModel):
    """Summary of project state for LLM context."""

    track_duration: float
    tempo: float
    tempo_confidence: float
    bar_count: int

    sections: List[Dict[str, Any]]
    repeated_regions: List[Dict[str, Any]]

    current_edl_duration: float
    clip_count: int

    # Selected motif (if any)
    selected_motif: Optional[Dict[str, Any]] = None

    # Current selection
    selection_start: Optional[float] = None
    selection_end: Optional[float] = None
    selection_bar_start: Optional[int] = None
    selection_bar_end: Optional[int] = None
