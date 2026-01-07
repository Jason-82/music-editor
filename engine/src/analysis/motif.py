"""Motif search: find similar sounds throughout the track."""

import numpy as np
import librosa
from typing import List, Optional, Tuple
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import DBSCAN
import uuid

from ..models.track import MotifCluster, MotifOccurrence, BeatGrid


class MotifIndex:
    """Index for fast motif searching."""

    def __init__(
        self,
        features: np.ndarray,
        times: np.ndarray,
        hop_duration: float
    ):
        self.features = features
        self.times = times
        self.hop_duration = hop_duration


def index_track_for_motif_search(
    file_path: str,
    hop_duration: float = 0.1,
    window_duration: float = 0.5
) -> MotifIndex:
    """
    Create a searchable index of audio features.

    Uses sliding window with overlap to create embeddings.
    """
    y, sr = librosa.load(file_path, sr=22050, mono=True)
    duration = len(y) / sr

    hop_samples = int(hop_duration * sr)
    window_samples = int(window_duration * sr)

    features_list = []
    times_list = []

    for start_sample in range(0, len(y) - window_samples, hop_samples):
        window = y[start_sample:start_sample + window_samples]
        time = start_sample / sr

        # Extract features for this window
        feature = extract_motif_features(window, sr)
        features_list.append(feature)
        times_list.append(time)

    return MotifIndex(
        features=np.array(features_list),
        times=np.array(times_list),
        hop_duration=hop_duration
    )


def extract_motif_features(audio: np.ndarray, sr: int) -> np.ndarray:
    """Extract features for a short audio snippet."""
    features = []

    # MFCCs (timbre)
    mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=20)
    features.extend(np.mean(mfcc, axis=1))
    features.extend(np.std(mfcc, axis=1))

    # Spectral features
    spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr))
    spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=audio, sr=sr))
    spectral_rolloff = np.mean(librosa.feature.spectral_rolloff(y=audio, sr=sr))

    features.extend([
        spectral_centroid / 10000,
        spectral_bandwidth / 10000,
        spectral_rolloff / 10000
    ])

    # Zero crossing rate (percussiveness indicator)
    zcr = np.mean(librosa.feature.zero_crossing_rate(audio))
    features.append(zcr)

    # RMS energy
    rms = np.mean(librosa.feature.rms(y=audio))
    features.append(rms)

    # Onset strength (transient content)
    onset_env = librosa.onset.onset_strength(y=audio, sr=sr)
    features.append(np.max(onset_env))
    features.append(np.mean(onset_env))

    return np.array(features)


def search_motif(
    file_path: str,
    snippet_start: float,
    snippet_end: float,
    motif_index: Optional[MotifIndex] = None,
    beat_grid: Optional[BeatGrid] = None,
    top_k: int = 20,
    threshold: float = 0.7
) -> List[MotifOccurrence]:
    """
    Search for occurrences of a selected snippet.

    Args:
        file_path: Path to audio file
        snippet_start: Start time of query snippet (seconds)
        snippet_end: End time of query snippet (seconds)
        motif_index: Pre-computed index (created if None)
        beat_grid: Beat grid for alignment
        top_k: Maximum number of results
        threshold: Minimum similarity threshold

    Returns:
        List of MotifOccurrence sorted by time
    """
    # Load query snippet
    y, sr = librosa.load(
        file_path,
        sr=22050,
        mono=True,
        offset=snippet_start,
        duration=snippet_end - snippet_start
    )

    if len(y) < 512:
        return []

    # Extract query features
    query_features = extract_motif_features(y, sr)

    # Create index if not provided
    if motif_index is None:
        motif_index = index_track_for_motif_search(file_path)

    # Compute similarities
    query_reshaped = query_features.reshape(1, -1)
    similarities = cosine_similarity(query_reshaped, motif_index.features)[0]

    # Find matches above threshold
    matches = []
    for i, sim in enumerate(similarities):
        if sim >= threshold:
            time = motif_index.times[i]

            # Skip matches that overlap with query
            if abs(time - snippet_start) < (snippet_end - snippet_start) * 0.5:
                continue

            bar_index = 0
            beat_position = 0.0

            if beat_grid:
                # Align to beat grid
                bar_index = get_bar_at_time(time, beat_grid)
                beat_position = get_beat_position_in_bar(time, beat_grid)

            matches.append(MotifOccurrence(
                time=time,
                end_time=time + (snippet_end - snippet_start),
                bar_index=bar_index,
                beat_position=beat_position,
                score=float(sim)
            ))

    # Sort by time and take top_k
    matches.sort(key=lambda m: m.time)

    # Remove overlapping matches (keep highest score)
    matches = remove_overlapping_matches(matches, snippet_end - snippet_start)

    return matches[:top_k]


def remove_overlapping_matches(
    matches: List[MotifOccurrence],
    snippet_duration: float
) -> List[MotifOccurrence]:
    """Remove overlapping matches, keeping highest scoring."""
    if not matches:
        return []

    # Sort by score descending
    sorted_matches = sorted(matches, key=lambda m: m.score, reverse=True)
    kept = []

    for match in sorted_matches:
        overlaps = False
        for kept_match in kept:
            if abs(match.time - kept_match.time) < snippet_duration * 0.5:
                overlaps = True
                break
        if not overlaps:
            kept.append(match)

    # Re-sort by time
    kept.sort(key=lambda m: m.time)
    return kept


def cluster_motif_occurrences(
    occurrences: List[MotifOccurrence],
    beat_grid: BeatGrid
) -> List[MotifCluster]:
    """
    Cluster motif occurrences by their beat position.

    E.g., finds "hits on beat 1" vs "hits on beat 3".
    """
    if len(occurrences) < 2:
        return []

    # Extract beat positions
    positions = np.array([
        [occ.bar_index, occ.beat_position]
        for occ in occurrences
    ])

    # Cluster by beat position (not bar index)
    beat_positions = positions[:, 1].reshape(-1, 1)

    clustering = DBSCAN(eps=0.2, min_samples=2).fit(beat_positions)

    # Group occurrences by cluster
    clusters = {}
    for i, label in enumerate(clustering.labels_):
        if label == -1:  # Noise
            continue
        if label not in clusters:
            clusters[label] = []
        clusters[label].append(occurrences[i])

    # Create MotifCluster objects
    result = []
    for label, cluster_occs in clusters.items():
        avg_beat_pos = np.mean([o.beat_position for o in cluster_occs])
        beat_name = ["1", "2", "3", "4"][int(avg_beat_pos) % 4]

        result.append(MotifCluster(
            id=str(uuid.uuid4())[:8],
            label=f"Beat {beat_name} pattern",
            occurrences=cluster_occs,
            confidence=np.mean([o.score for o in cluster_occs]),
            reference_start=cluster_occs[0].time,
            reference_end=cluster_occs[0].end_time
        ))

    return result


def get_bar_at_time(time: float, beat_grid: BeatGrid) -> int:
    """Get bar index at a given time."""
    for i, (start, end) in enumerate(beat_grid.bars):
        if start <= time < end:
            return i
    return 0


def get_beat_position_in_bar(time: float, beat_grid: BeatGrid) -> float:
    """Get position within the current bar (0.0 to beats_per_bar)."""
    bar_idx = get_bar_at_time(time, beat_grid)

    if bar_idx >= len(beat_grid.bars):
        return 0.0

    bar_start, bar_end = beat_grid.bars[bar_idx]
    bar_duration = bar_end - bar_start

    if bar_duration == 0:
        return 0.0

    position = (time - bar_start) / bar_duration * beat_grid.time_signature[0]
    return position
