"""Waveform extraction for visualization."""

import numpy as np
import librosa
from typing import Tuple
import hashlib
import os

from ..models.track import Track, WaveformPeaks


def get_file_hash(file_path: str) -> str:
    """Get SHA256 hash of file for cache invalidation."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()[:16]


def analyze_track(file_path: str) -> Track:
    """Analyze basic track properties."""
    # Load just enough to get duration and sample rate
    y, sr = librosa.load(file_path, sr=None, mono=True)
    duration = len(y) / sr

    return Track(
        id=f"track_{get_file_hash(file_path)}",
        path=file_path,
        filename=os.path.basename(file_path),
        sample_rate=sr,
        duration=duration,
        channels=1,  # We load as mono for analysis
        file_hash=get_file_hash(file_path)
    )


def extract_waveform_peaks(
    file_path: str,
    samples_per_peak: int = 512,
    target_peaks: int = 2000
) -> WaveformPeaks:
    """
    Extract waveform peaks for visualization.

    Args:
        file_path: Path to audio file
        samples_per_peak: Number of samples per peak (auto-adjusted based on duration)
        target_peaks: Target number of peaks for the visualization

    Returns:
        WaveformPeaks with positive and negative peak arrays
    """
    # Load audio
    y, sr = librosa.load(file_path, sr=None, mono=True)
    duration = len(y) / sr

    # Adjust samples_per_peak to hit target_peaks approximately
    total_samples = len(y)
    samples_per_peak = max(samples_per_peak, total_samples // target_peaks)

    # Calculate number of complete windows
    num_peaks = total_samples // samples_per_peak

    peaks_positive = []
    peaks_negative = []

    for i in range(num_peaks):
        start = i * samples_per_peak
        end = start + samples_per_peak
        chunk = y[start:end]

        peaks_positive.append(float(np.max(chunk)))
        peaks_negative.append(float(np.min(chunk)))

    return WaveformPeaks(
        peaks_positive=peaks_positive,
        peaks_negative=peaks_negative,
        samples_per_peak=samples_per_peak,
        sample_rate=sr,
        duration=duration
    )


def get_waveform_at_resolution(
    file_path: str,
    start_time: float,
    end_time: float,
    num_peaks: int = 500
) -> Tuple[list, list]:
    """
    Get waveform peaks for a specific time range at desired resolution.

    Used for zoomed views.
    """
    y, sr = librosa.load(
        file_path,
        sr=None,
        mono=True,
        offset=start_time,
        duration=end_time - start_time
    )

    if len(y) == 0:
        return [], []

    samples_per_peak = max(1, len(y) // num_peaks)
    num_complete = len(y) // samples_per_peak

    peaks_pos = []
    peaks_neg = []

    for i in range(num_complete):
        start = i * samples_per_peak
        end = start + samples_per_peak
        chunk = y[start:end]
        peaks_pos.append(float(np.max(chunk)))
        peaks_neg.append(float(np.min(chunk)))

    return peaks_pos, peaks_neg
