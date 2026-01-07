"""Structure analysis: section detection and repeat finding."""

import numpy as np
import librosa
from typing import List, Tuple, Optional
from sklearn.cluster import AgglomerativeClustering
import uuid

from ..models.track import Section, SectionType, BeatGrid


def detect_structure(
    file_path: str,
    beat_grid: BeatGrid,
    min_section_bars: int = 4
) -> Tuple[List[Section], List[dict]]:
    """
    Detect song structure and repeated regions.

    Returns:
        Tuple of (sections, repeated_regions)
    """
    # Load audio
    y, sr = librosa.load(file_path, sr=22050, mono=True)

    # Build bar-level features
    bar_features = extract_bar_features(y, sr, beat_grid)

    if len(bar_features) < 2:
        return [], []

    # Compute self-similarity matrix
    similarity_matrix = compute_similarity_matrix(bar_features)

    # Detect repeated regions (especially intro loops)
    repeated_regions = find_repeated_regions(
        similarity_matrix, beat_grid, min_length=2
    )

    # Segment into sections using similarity clustering
    sections = segment_into_sections(
        similarity_matrix, beat_grid, min_section_bars
    )

    # Label sections with types (heuristic)
    sections = label_sections(sections, bar_features, beat_grid)

    return sections, repeated_regions


def extract_bar_features(
    y: np.ndarray,
    sr: int,
    beat_grid: BeatGrid
) -> np.ndarray:
    """
    Extract features for each bar.

    Combines chroma, spectral, and rhythm features.
    """
    features_list = []

    for bar_start, bar_end in beat_grid.bars:
        start_sample = int(bar_start * sr)
        end_sample = int(bar_end * sr)

        if end_sample > len(y):
            break

        bar_audio = y[start_sample:end_sample]

        if len(bar_audio) < 512:
            continue

        # Chroma features (harmonic content)
        chroma = librosa.feature.chroma_cqt(y=bar_audio, sr=sr)
        chroma_mean = np.mean(chroma, axis=1)

        # Spectral features
        spectral_centroid = np.mean(
            librosa.feature.spectral_centroid(y=bar_audio, sr=sr)
        )
        spectral_bandwidth = np.mean(
            librosa.feature.spectral_bandwidth(y=bar_audio, sr=sr)
        )

        # RMS energy
        rms = np.mean(librosa.feature.rms(y=bar_audio))

        # MFCCs (timbre)
        mfcc = librosa.feature.mfcc(y=bar_audio, sr=sr, n_mfcc=13)
        mfcc_mean = np.mean(mfcc, axis=1)

        # Combine features
        bar_feature = np.concatenate([
            chroma_mean,
            [spectral_centroid / 10000],  # Normalize
            [spectral_bandwidth / 10000],
            [rms],
            mfcc_mean / 100  # Normalize
        ])

        features_list.append(bar_feature)

    return np.array(features_list)


def compute_similarity_matrix(features: np.ndarray) -> np.ndarray:
    """Compute bar-to-bar similarity matrix using cosine similarity."""
    # Normalize features
    norms = np.linalg.norm(features, axis=1, keepdims=True)
    norms[norms == 0] = 1
    normalized = features / norms

    # Cosine similarity
    similarity = np.dot(normalized, normalized.T)

    return similarity


def find_repeated_regions(
    similarity_matrix: np.ndarray,
    beat_grid: BeatGrid,
    min_length: int = 2,
    threshold: float = 0.85
) -> List[dict]:
    """
    Find repeated bar sequences, especially at the beginning (intro loops).

    Returns list of repeated regions with:
    - start_bar, end_bar
    - repeat_start, repeat_end (what it repeats)
    - confidence
    """
    n_bars = similarity_matrix.shape[0]
    repeated_regions = []

    # Look for diagonal patterns in similarity matrix
    # indicating repeated sequences

    # First, find intro loops (bars 0-N that repeat)
    intro_loops = find_intro_loop(similarity_matrix, min_length, threshold)
    if intro_loops:
        repeated_regions.append(intro_loops)

    # Find other repeated sections
    for length in range(min_length, min(16, n_bars // 2) + 1):
        for start in range(n_bars - length * 2 + 1):
            # Check if bars [start:start+length] repeat at [start+length:start+2*length]
            region1 = slice(start, start + length)
            region2 = slice(start + length, start + length * 2)

            sub_sim = similarity_matrix[region1, region2]
            diag_mean = np.mean(np.diag(sub_sim))

            if diag_mean > threshold:
                # Found a repeat
                bar_times_1 = (
                    beat_grid.bars[start][0] if start < len(beat_grid.bars) else 0,
                    beat_grid.bars[start + length - 1][1] if start + length - 1 < len(beat_grid.bars) else 0
                )
                bar_times_2 = (
                    beat_grid.bars[start + length][0] if start + length < len(beat_grid.bars) else 0,
                    beat_grid.bars[start + length * 2 - 1][1] if start + length * 2 - 1 < len(beat_grid.bars) else 0
                )

                repeated_regions.append({
                    "type": "repeat",
                    "start_bar": start,
                    "end_bar": start + length,
                    "repeat_start_bar": start + length,
                    "repeat_end_bar": start + length * 2,
                    "start_time": bar_times_1[0],
                    "end_time": bar_times_1[1],
                    "repeat_start_time": bar_times_2[0],
                    "repeat_end_time": bar_times_2[1],
                    "length_bars": length,
                    "confidence": float(diag_mean)
                })

    # Deduplicate overlapping regions, keep highest confidence
    repeated_regions = deduplicate_regions(repeated_regions)

    return repeated_regions


def find_intro_loop(
    similarity_matrix: np.ndarray,
    min_length: int = 2,
    threshold: float = 0.85
) -> Optional[dict]:
    """
    Specifically detect intro loops (repeating pattern at start).

    Dance music often has 4 or 8 bar intro loops.
    """
    n_bars = similarity_matrix.shape[0]

    # Try common loop lengths: 2, 4, 8 bars
    for loop_length in [8, 4, 2]:
        if loop_length * 2 > n_bars:
            continue

        # Check if bars 0:loop_length are similar to bars loop_length:2*loop_length
        region1 = slice(0, loop_length)
        region2 = slice(loop_length, loop_length * 2)

        sub_sim = similarity_matrix[region1, region2]
        diag_mean = np.mean(np.diag(sub_sim))

        if diag_mean > threshold:
            return {
                "type": "intro_loop",
                "start_bar": 0,
                "end_bar": loop_length,
                "loop_length": loop_length,
                "num_repetitions": count_loop_repetitions(
                    similarity_matrix, loop_length, threshold
                ),
                "confidence": float(diag_mean)
            }

    return None


def count_loop_repetitions(
    similarity_matrix: np.ndarray,
    loop_length: int,
    threshold: float
) -> int:
    """Count how many times a loop pattern repeats."""
    n_bars = similarity_matrix.shape[0]
    count = 1

    for i in range(1, n_bars // loop_length):
        start = i * loop_length
        if start + loop_length > n_bars:
            break

        region1 = slice(0, loop_length)
        region2 = slice(start, start + loop_length)

        sub_sim = similarity_matrix[region1, region2]
        diag_mean = np.mean(np.diag(sub_sim))

        if diag_mean > threshold:
            count += 1
        else:
            break

    return count


def deduplicate_regions(regions: List[dict]) -> List[dict]:
    """Remove overlapping regions, keeping highest confidence."""
    if not regions:
        return []

    # Sort by confidence descending
    sorted_regions = sorted(regions, key=lambda r: r.get("confidence", 0), reverse=True)
    kept = []

    for region in sorted_regions:
        overlaps = False
        for kept_region in kept:
            if regions_overlap(region, kept_region):
                overlaps = True
                break
        if not overlaps:
            kept.append(region)

    return kept


def regions_overlap(r1: dict, r2: dict) -> bool:
    """Check if two regions overlap significantly."""
    start1, end1 = r1.get("start_bar", 0), r1.get("end_bar", 0)
    start2, end2 = r2.get("start_bar", 0), r2.get("end_bar", 0)

    overlap_start = max(start1, start2)
    overlap_end = min(end1, end2)

    if overlap_start >= overlap_end:
        return False

    overlap_size = overlap_end - overlap_start
    min_size = min(end1 - start1, end2 - start2)

    return overlap_size > min_size * 0.5


def segment_into_sections(
    similarity_matrix: np.ndarray,
    beat_grid: BeatGrid,
    min_section_bars: int = 4
) -> List[Section]:
    """
    Segment the track into sections using clustering.
    """
    n_bars = similarity_matrix.shape[0]

    if n_bars < min_section_bars * 2:
        # Track too short, return single section
        if beat_grid.bars:
            return [Section(
                id=str(uuid.uuid4())[:8],
                label="Main",
                section_type=SectionType.UNKNOWN,
                start_time=beat_grid.bars[0][0],
                end_time=beat_grid.bars[-1][1],
                start_bar=0,
                end_bar=n_bars,
                confidence=0.5
            )]
        return []

    # Use novelty-based segmentation
    novelty = compute_novelty_curve(similarity_matrix)

    # Find peaks in novelty curve (section boundaries)
    boundaries = find_section_boundaries(novelty, min_section_bars)

    # Ensure we have start and end
    if not boundaries or boundaries[0] != 0:
        boundaries = [0] + boundaries
    if boundaries[-1] != n_bars:
        boundaries.append(n_bars)

    # Create sections
    sections = []
    for i in range(len(boundaries) - 1):
        start_bar = boundaries[i]
        end_bar = boundaries[i + 1]

        if start_bar >= len(beat_grid.bars) or end_bar > len(beat_grid.bars):
            continue

        start_time = beat_grid.bars[start_bar][0]
        end_time = beat_grid.bars[min(end_bar, len(beat_grid.bars)) - 1][1]

        sections.append(Section(
            id=str(uuid.uuid4())[:8],
            label=f"Section {i + 1}",
            section_type=SectionType.UNKNOWN,
            start_time=start_time,
            end_time=end_time,
            start_bar=start_bar,
            end_bar=end_bar,
            confidence=0.7
        ))

    return sections


def compute_novelty_curve(similarity_matrix: np.ndarray) -> np.ndarray:
    """Compute novelty curve from self-similarity matrix."""
    n = similarity_matrix.shape[0]
    novelty = np.zeros(n)

    kernel_size = 4  # Compare 4 bars before/after

    for i in range(kernel_size, n - kernel_size):
        before = similarity_matrix[i-kernel_size:i, i-kernel_size:i]
        after = similarity_matrix[i:i+kernel_size, i:i+kernel_size]
        cross = similarity_matrix[i-kernel_size:i, i:i+kernel_size]

        # Novelty is high when cross-similarity is low
        # (meaning before and after are different)
        novelty[i] = np.mean(before) + np.mean(after) - 2 * np.mean(cross)

    return novelty


def find_section_boundaries(
    novelty: np.ndarray,
    min_section_bars: int
) -> List[int]:
    """Find peaks in novelty curve as section boundaries."""
    from scipy.signal import find_peaks

    # Normalize novelty
    if np.max(novelty) > 0:
        novelty = novelty / np.max(novelty)

    # Find peaks with minimum distance
    peaks, _ = find_peaks(novelty, distance=min_section_bars, height=0.3)

    return sorted(peaks.tolist())


def label_sections(
    sections: List[Section],
    bar_features: np.ndarray,
    beat_grid: BeatGrid
) -> List[Section]:
    """
    Apply heuristic labels to sections (intro, verse, chorus, etc.)

    Uses energy and position as primary indicators.
    """
    if not sections or len(bar_features) == 0:
        return sections

    # Calculate average energy per section
    section_energies = []
    for section in sections:
        start = section.start_bar
        end = min(section.end_bar, len(bar_features))
        if start < end:
            # Energy is typically stored in RMS feature
            energy = np.mean(bar_features[start:end, -14])  # RMS position in feature vector
            section_energies.append(energy)
        else:
            section_energies.append(0)

    if not section_energies:
        return sections

    mean_energy = np.mean(section_energies)

    # Label based on position and energy
    for i, section in enumerate(sections):
        if i == 0:
            # First section is usually intro
            section.label = "Intro"
            section.section_type = SectionType.INTRO
        elif i == len(sections) - 1:
            # Last section is usually outro
            section.label = "Outro"
            section.section_type = SectionType.OUTRO
        elif section_energies[i] > mean_energy * 1.2:
            # High energy sections are likely chorus/drop
            section.label = f"Chorus {i}"
            section.section_type = SectionType.CHORUS
        else:
            # Lower energy sections are verses
            section.label = f"Verse {i}"
            section.section_type = SectionType.VERSE

    return sections
