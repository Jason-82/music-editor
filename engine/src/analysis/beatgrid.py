"""Beat and tempo detection for dance music editing."""

import numpy as np
import librosa
from typing import Optional, List, Tuple

from ..models.track import BeatGrid


def detect_beatgrid(
    file_path: str,
    manual_tempo: Optional[float] = None,
    manual_offset: Optional[float] = None,
    time_signature: Tuple[int, int] = (4, 4)
) -> BeatGrid:
    """
    Detect beat grid from audio file.

    For dance music, we prioritize:
    1. Stable bar alignment over perfect BPM
    2. Clear downbeat detection for counting

    Args:
        file_path: Path to audio file
        manual_tempo: Override detected tempo (BPM)
        manual_offset: Override first beat position (seconds)
        time_signature: Time signature as (numerator, denominator)

    Returns:
        BeatGrid with tempo, beats, downbeats, and bars
    """
    # Load audio
    y, sr = librosa.load(file_path, sr=22050, mono=True)
    duration = len(y) / sr

    # Detect tempo and beats
    if manual_tempo is not None:
        tempo = manual_tempo
        # Use beat tracker with prior
        beat_frames = librosa.beat.beat_track(
            y=y, sr=sr, bpm=tempo, units='frames'
        )[1]
    else:
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        tempo = float(tempo)

    # Convert frames to times
    beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

    # Apply manual offset if provided
    if manual_offset is not None and len(beat_times) > 0:
        offset_diff = manual_offset - beat_times[0]
        beat_times = [t + offset_diff for t in beat_times]

    # Calculate confidence based on beat consistency
    confidence = calculate_tempo_confidence(beat_times, tempo)

    # Determine downbeats (first beat of each bar)
    beats_per_bar = time_signature[0]
    downbeats = []
    bars = []

    # Find strong beats using onset strength
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)

    # Try to align downbeats to strong onsets
    downbeat_indices = find_downbeats(
        beat_times, onset_env, sr, beats_per_bar
    )

    for i in downbeat_indices:
        if i < len(beat_times):
            downbeats.append(beat_times[i])

    # Build bar boundaries
    for i in range(len(downbeats) - 1):
        bars.append((downbeats[i], downbeats[i + 1]))

    # Add final bar if we have beats after last downbeat
    if downbeats and beat_times:
        last_db = downbeats[-1]
        remaining_beats = [t for t in beat_times if t > last_db]
        if len(remaining_beats) >= beats_per_bar:
            bar_duration = (60.0 / tempo) * beats_per_bar
            bars.append((last_db, last_db + bar_duration))

    return BeatGrid(
        tempo=tempo,
        tempo_confidence=confidence,
        beats=beat_times,
        downbeats=downbeats,
        bars=bars,
        time_signature=time_signature,
        manual_tempo=manual_tempo,
        manual_offset=manual_offset
    )


def calculate_tempo_confidence(beat_times: List[float], tempo: float) -> float:
    """
    Calculate confidence in tempo detection.

    Returns 0-1 score based on beat interval consistency.
    """
    if len(beat_times) < 4:
        return 0.5

    expected_interval = 60.0 / tempo
    intervals = np.diff(beat_times)

    # Calculate how consistent the intervals are
    deviations = np.abs(intervals - expected_interval)
    mean_deviation = np.mean(deviations)

    # Convert to 0-1 confidence (lower deviation = higher confidence)
    # A deviation of 0 = confidence 1.0
    # A deviation of half the beat interval = confidence ~0.5
    confidence = np.exp(-mean_deviation / (expected_interval * 0.5))

    return float(np.clip(confidence, 0.0, 1.0))


def find_downbeats(
    beat_times: List[float],
    onset_env: np.ndarray,
    sr: int,
    beats_per_bar: int
) -> List[int]:
    """
    Find indices of downbeats (first beat of each bar).

    Uses onset strength to identify strong beats.
    """
    if len(beat_times) < beats_per_bar:
        return [0] if beat_times else []

    hop_length = 512  # Default librosa hop length
    frame_rate = sr / hop_length

    # Get onset strength at each beat
    beat_strengths = []
    for beat_time in beat_times:
        frame_idx = int(beat_time * frame_rate)
        if frame_idx < len(onset_env):
            beat_strengths.append(onset_env[frame_idx])
        else:
            beat_strengths.append(0)

    beat_strengths = np.array(beat_strengths)

    # Try each phase offset to find strongest downbeat pattern
    best_phase = 0
    best_score = 0

    for phase in range(beats_per_bar):
        downbeat_indices = list(range(phase, len(beat_times), beats_per_bar))
        if downbeat_indices:
            score = np.mean([beat_strengths[i] for i in downbeat_indices])
            if score > best_score:
                best_score = score
                best_phase = phase

    return list(range(best_phase, len(beat_times), beats_per_bar))


def snap_to_beat(time: float, beat_grid: BeatGrid) -> float:
    """Snap a time to the nearest beat."""
    if not beat_grid.beats:
        return time

    beats = np.array(beat_grid.beats)
    idx = np.argmin(np.abs(beats - time))
    return beat_grid.beats[idx]


def snap_to_bar(time: float, beat_grid: BeatGrid) -> float:
    """Snap a time to the nearest bar boundary."""
    if not beat_grid.downbeats:
        return snap_to_beat(time, beat_grid)

    downbeats = np.array(beat_grid.downbeats)
    idx = np.argmin(np.abs(downbeats - time))
    return beat_grid.downbeats[idx]


def get_bar_at_time(time: float, beat_grid: BeatGrid) -> Optional[int]:
    """Get the bar index at a given time."""
    for i, (bar_start, bar_end) in enumerate(beat_grid.bars):
        if bar_start <= time < bar_end:
            return i
    return None


def time_to_bar_beat(time: float, beat_grid: BeatGrid) -> Tuple[int, int]:
    """Convert time to (bar, beat) position."""
    bar_idx = get_bar_at_time(time, beat_grid)
    if bar_idx is None:
        return (0, 0)

    bar_start = beat_grid.bars[bar_idx][0]
    beats_in_bar = [
        b for b in beat_grid.beats
        if beat_grid.bars[bar_idx][0] <= b < beat_grid.bars[bar_idx][1]
    ]

    beat_in_bar = 0
    for i, beat_time in enumerate(beats_in_bar):
        if beat_time <= time:
            beat_in_bar = i

    return (bar_idx, beat_in_bar)
