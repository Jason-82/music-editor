"""Edit Decision List (EDL) and rendering models."""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from enum import Enum


class SnapMode(str, Enum):
    """Snapping modes for edits."""

    BAR = "bar"
    BEAT = "beat"
    TIME = "time"  # No snapping


class FadeType(str, Enum):
    """Types of fades."""

    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    LOGARITHMIC = "logarithmic"
    EQUAL_POWER = "equal_power"


class Fade(BaseModel):
    """A fade in or fade out."""

    type: Literal["in", "out"]
    duration: float  # seconds
    curve: FadeType = FadeType.EQUAL_POWER


class Transition(BaseModel):
    """Transition between clips."""

    type: Literal["cut", "crossfade"]
    duration: float = 0.0  # For crossfade
    curve: FadeType = FadeType.EQUAL_POWER


class Clip(BaseModel):
    """A clip in the EDL timeline."""

    id: str

    # Source timing (in original track)
    source_start: float  # seconds
    source_end: float  # seconds

    # Timeline position (in output)
    timeline_start: float

    # Optional modifications
    fade_in: Optional[Fade] = None
    fade_out: Optional[Fade] = None
    gain: float = 1.0  # Volume multiplier

    # Time stretch (future)
    time_stretch: float = 1.0

    # Metadata
    snap_mode: SnapMode = SnapMode.BAR
    source_bar_start: Optional[int] = None
    source_bar_end: Optional[int] = None

    @property
    def source_duration(self) -> float:
        return self.source_end - self.source_start

    @property
    def timeline_end(self) -> float:
        return self.timeline_start + (self.source_duration / self.time_stretch)


class EDL(BaseModel):
    """Edit Decision List - non-destructive edit instructions."""

    id: str
    track_id: str
    clips: List[Clip] = []
    transitions: List[Transition] = []

    # Global settings
    target_duration: Optional[float] = None
    normalize: bool = True
    target_loudness: float = -14.0  # LUFS

    # Count-in
    count_in_bars: int = 0
    count_in_style: Literal["click", "silent"] = "click"

    @property
    def duration(self) -> float:
        if not self.clips:
            return 0.0
        return max(clip.timeline_end for clip in self.clips)

    def get_clip_at_time(self, time: float) -> Optional[Clip]:
        """Get the clip playing at a given timeline time."""
        for clip in self.clips:
            if clip.timeline_start <= time < clip.timeline_end:
                return clip
        return None


class RenderParams(BaseModel):
    """Parameters for rendering."""

    format: Literal["wav", "mp3"] = "wav"
    sample_rate: int = 44100
    bit_depth: int = 16  # For WAV
    bitrate: int = 320  # kbps for MP3
    normalize: bool = True
    target_loudness: float = -14.0  # LUFS


class RenderJob(BaseModel):
    """A rendering job."""

    id: str
    edl_id: str
    params: RenderParams
    status: Literal["pending", "processing", "complete", "failed"] = "pending"
    progress: float = 0.0
    output_path: Optional[str] = None
    error: Optional[str] = None


class EditCandidate(BaseModel):
    """A candidate edit for user selection."""

    id: str
    label: str
    description: str
    edl: EDL
    preview_path: Optional[str] = None
    score: float = Field(ge=0.0, le=1.0)  # Confidence/quality score
