"""Track and audio analysis data models."""

from typing import List, Optional
from pydantic import BaseModel, Field
from enum import Enum


class Track(BaseModel):
    """Represents an audio track."""

    id: str
    path: str
    filename: str
    sample_rate: int
    duration: float  # seconds
    channels: int = 2
    file_hash: str  # For cache invalidation

    class Config:
        json_schema_extra = {
            "example": {
                "id": "track_abc123",
                "path": "/path/to/song.mp3",
                "filename": "song.mp3",
                "sample_rate": 44100,
                "duration": 180.5,
                "channels": 2,
                "file_hash": "sha256_abc123"
            }
        }


class BeatGrid(BaseModel):
    """Beat and bar timing information for a track."""

    tempo: float  # BPM
    tempo_confidence: float = Field(ge=0.0, le=1.0)
    beats: List[float]  # Beat times in seconds
    downbeats: List[float]  # First beat of each bar
    bars: List[tuple[float, float]]  # (start, end) for each bar
    time_signature: tuple[int, int] = (4, 4)  # numerator, denominator

    # For manual override
    manual_tempo: Optional[float] = None
    manual_offset: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "tempo": 120.0,
                "tempo_confidence": 0.95,
                "beats": [0.0, 0.5, 1.0, 1.5],
                "downbeats": [0.0, 2.0],
                "bars": [[0.0, 2.0], [2.0, 4.0]],
                "time_signature": [4, 4]
            }
        }


class SectionType(str, Enum):
    """Types of song sections."""

    INTRO = "intro"
    VERSE = "verse"
    CHORUS = "chorus"
    BRIDGE = "bridge"
    OUTRO = "outro"
    BREAKDOWN = "breakdown"
    BUILD = "build"
    DROP = "drop"
    UNKNOWN = "unknown"


class Section(BaseModel):
    """A detected section of the track."""

    id: str
    label: str
    section_type: SectionType = SectionType.UNKNOWN
    start_time: float
    end_time: float
    start_bar: int
    end_bar: int
    confidence: float = Field(ge=0.0, le=1.0)
    is_repeat: bool = False
    repeat_of: Optional[str] = None  # ID of section this repeats

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time

    @property
    def bar_count(self) -> int:
        return self.end_bar - self.start_bar


class MotifOccurrence(BaseModel):
    """A single occurrence of a detected motif."""

    time: float  # Start time in seconds
    end_time: float
    bar_index: int
    beat_position: float  # Position within bar (0-based)
    score: float = Field(ge=0.0, le=1.0)  # Similarity score


class MotifCluster(BaseModel):
    """A cluster of similar sound occurrences (e.g., snare hits)."""

    id: str
    label: Optional[str] = None
    occurrences: List[MotifOccurrence]
    confidence: float = Field(ge=0.0, le=1.0)

    # Reference snippet that defined this motif
    reference_start: float
    reference_end: float

    @property
    def count(self) -> int:
        return len(self.occurrences)


class WaveformPeaks(BaseModel):
    """Downsampled waveform data for visualization."""

    peaks_positive: List[float]  # Max values per window
    peaks_negative: List[float]  # Min values per window
    samples_per_peak: int
    sample_rate: int
    duration: float


class AnalysisResult(BaseModel):
    """Complete analysis result for a track."""

    track: Track
    waveform: WaveformPeaks
    beat_grid: Optional[BeatGrid] = None
    sections: List[Section] = []
    motif_clusters: List[MotifCluster] = []

    # Analysis metadata
    analysis_version: str = "1.0"
    cached: bool = False
