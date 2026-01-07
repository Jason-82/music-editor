"""Pytest configuration and fixtures."""

import pytest
import numpy as np
import tempfile
import os
import soundfile as sf


@pytest.fixture
def temp_dir():
    """Temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def click_track_120bpm(temp_dir):
    """Generate a synthetic click track at 120 BPM."""
    sr = 44100
    duration = 10  # seconds
    tempo = 120  # BPM
    beat_interval = 60 / tempo  # seconds per beat

    # Generate audio
    samples = int(duration * sr)
    audio = np.zeros(samples)

    # Add clicks at each beat
    beat_time = 0
    while beat_time < duration:
        sample_idx = int(beat_time * sr)
        # Short click (sine burst)
        click_duration = 0.02  # 20ms
        click_samples = int(click_duration * sr)
        t = np.arange(click_samples) / sr
        click = 0.8 * np.sin(2 * np.pi * 1000 * t) * np.exp(-t * 50)

        end_idx = min(sample_idx + click_samples, samples)
        audio[sample_idx:end_idx] = click[:end_idx - sample_idx]

        beat_time += beat_interval

    # Save to file
    file_path = os.path.join(temp_dir, "click_120bpm.wav")
    sf.write(file_path, audio, sr)
    return file_path


@pytest.fixture
def click_track_90bpm(temp_dir):
    """Generate a synthetic click track at 90 BPM."""
    sr = 44100
    duration = 10
    tempo = 90

    samples = int(duration * sr)
    audio = np.zeros(samples)

    beat_interval = 60 / tempo
    beat_time = 0
    while beat_time < duration:
        sample_idx = int(beat_time * sr)
        click_duration = 0.02
        click_samples = int(click_duration * sr)
        t = np.arange(click_samples) / sr
        click = 0.8 * np.sin(2 * np.pi * 1000 * t) * np.exp(-t * 50)

        end_idx = min(sample_idx + click_samples, samples)
        audio[sample_idx:end_idx] = click[:end_idx - sample_idx]

        beat_time += beat_interval

    file_path = os.path.join(temp_dir, "click_90bpm.wav")
    sf.write(file_path, audio, sr)
    return file_path


@pytest.fixture
def looped_track_8bars(temp_dir):
    """Generate a track with 8-bar loop repeated twice."""
    sr = 44100
    tempo = 120
    bars = 16  # Total bars (8 repeated)
    beats_per_bar = 4
    beat_duration = 60 / tempo
    bar_duration = beat_duration * beats_per_bar

    duration = bars * bar_duration
    samples = int(duration * sr)

    # Generate first 8 bars with distinctive pattern
    first_8_bars = np.zeros(int(8 * bar_duration * sr))

    for bar in range(8):
        bar_start = int(bar * bar_duration * sr)

        # Add a distinctive chord/tone for each bar
        freq = 220 * (1 + bar * 0.1)  # Slightly different freq per bar
        bar_samples = int(bar_duration * sr)
        t = np.arange(bar_samples) / sr

        # Simple synth tone with envelope
        tone = 0.3 * np.sin(2 * np.pi * freq * t)
        envelope = np.exp(-t * 2)  # Quick decay
        tone *= envelope

        # Add kick on beat 1
        kick_t = np.arange(int(0.1 * sr)) / sr
        kick = 0.5 * np.sin(2 * np.pi * 60 * kick_t) * np.exp(-kick_t * 30)
        tone[:len(kick)] += kick

        end_idx = min(bar_start + bar_samples, len(first_8_bars))
        first_8_bars[bar_start:end_idx] = tone[:end_idx - bar_start]

    # Create full audio by repeating
    audio = np.concatenate([first_8_bars, first_8_bars])

    file_path = os.path.join(temp_dir, "loop_8bars.wav")
    sf.write(file_path, audio, sr)
    return file_path


@pytest.fixture
def simple_audio(temp_dir):
    """Generate a simple 5-second audio file."""
    sr = 44100
    duration = 5
    t = np.linspace(0, duration, int(duration * sr))

    # Simple sine wave with varying frequency
    audio = 0.5 * np.sin(2 * np.pi * 440 * t) * (1 - t / duration)

    file_path = os.path.join(temp_dir, "simple.wav")
    sf.write(file_path, audio, sr)
    return file_path
