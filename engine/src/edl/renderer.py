"""Audio rendering from EDL."""

import numpy as np
import librosa
import soundfile as sf
import subprocess
import tempfile
import os
from typing import Optional
import uuid

from ..models.edl import EDL, Clip, Fade, FadeType, RenderParams


def render_edl(
    edl: EDL,
    source_path: str,
    output_path: str,
    params: RenderParams
) -> str:
    """
    Render EDL to output file.

    Args:
        edl: Edit Decision List
        source_path: Path to source audio
        output_path: Path for output file
        params: Render parameters

    Returns:
        Path to rendered file
    """
    # Load source audio
    y, sr = librosa.load(source_path, sr=params.sample_rate, mono=False)

    # Handle mono/stereo
    if y.ndim == 1:
        y = np.stack([y, y])  # Convert mono to stereo

    # Calculate output length
    output_duration = edl.duration
    if edl.count_in_bars > 0 and edl.clips:
        # Add count-in duration (assume 4/4 time)
        first_clip = edl.clips[0]
        # Estimate bar duration from first clip
        bar_duration = 2.0  # Default 2 seconds per bar at 120 BPM
        output_duration += edl.count_in_bars * bar_duration

    output_samples = int(output_duration * params.sample_rate)
    output = np.zeros((2, output_samples))

    # Track timeline offset for count-in
    timeline_offset = 0.0

    # Generate count-in if needed
    if edl.count_in_bars > 0:
        bar_duration = 2.0  # Estimate
        count_in_duration = edl.count_in_bars * bar_duration
        timeline_offset = count_in_duration

        if edl.count_in_style == "click":
            count_in = generate_click_track(
                edl.count_in_bars,
                bar_duration,
                params.sample_rate
            )
            count_in_samples = len(count_in)
            output[0, :count_in_samples] = count_in
            output[1, :count_in_samples] = count_in

    # Render each clip
    for clip in edl.clips:
        rendered_clip = render_clip(clip, y, sr)

        # Calculate timeline position
        timeline_start_sample = int((clip.timeline_start + timeline_offset) * sr)
        clip_samples = rendered_clip.shape[1]

        # Ensure we don't exceed output buffer
        end_sample = min(timeline_start_sample + clip_samples, output_samples)
        actual_samples = end_sample - timeline_start_sample

        if actual_samples > 0 and timeline_start_sample >= 0:
            output[:, timeline_start_sample:end_sample] += rendered_clip[:, :actual_samples]

    # Normalize if requested
    if params.normalize:
        output = normalize_audio(output, params.target_loudness)

    # Clip to prevent distortion
    output = np.clip(output, -1.0, 1.0)

    # Write output
    if params.format == "wav":
        sf.write(output_path, output.T, sr, subtype=f'PCM_{params.bit_depth}')
    else:
        # Write to temp WAV then convert to MP3
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            tmp_path = tmp.name
            sf.write(tmp_path, output.T, sr)

        # Convert to MP3 using ffmpeg
        subprocess.run([
            'ffmpeg', '-y', '-i', tmp_path,
            '-b:a', f'{params.bitrate}k',
            output_path
        ], capture_output=True)

        os.unlink(tmp_path)

    return output_path


def render_clip(clip: Clip, source: np.ndarray, sr: int) -> np.ndarray:
    """Render a single clip with fades and gain."""
    # Extract clip region from source
    start_sample = int(clip.source_start * sr)
    end_sample = int(clip.source_end * sr)

    # Ensure valid range
    start_sample = max(0, start_sample)
    end_sample = min(source.shape[1], end_sample)

    if start_sample >= end_sample:
        return np.zeros((2, 1))

    clip_audio = source[:, start_sample:end_sample].copy()

    # Apply gain
    clip_audio *= clip.gain

    # Apply fade in
    if clip.fade_in:
        clip_audio = apply_fade(clip_audio, sr, clip.fade_in, is_fade_in=True)

    # Apply fade out
    if clip.fade_out:
        clip_audio = apply_fade(clip_audio, sr, clip.fade_out, is_fade_in=False)

    return clip_audio


def apply_fade(
    audio: np.ndarray,
    sr: int,
    fade: Fade,
    is_fade_in: bool
) -> np.ndarray:
    """Apply fade to audio."""
    fade_samples = int(fade.duration * sr)
    fade_samples = min(fade_samples, audio.shape[1])

    if fade_samples <= 0:
        return audio

    # Generate fade curve
    t = np.linspace(0, 1, fade_samples)

    if fade.curve == FadeType.LINEAR:
        curve = t
    elif fade.curve == FadeType.EXPONENTIAL:
        curve = t ** 2
    elif fade.curve == FadeType.LOGARITHMIC:
        curve = np.sqrt(t)
    else:  # EQUAL_POWER
        curve = np.sin(t * np.pi / 2)

    if not is_fade_in:
        curve = curve[::-1]  # Reverse for fade out

    # Apply fade
    if is_fade_in:
        audio[:, :fade_samples] *= curve
    else:
        audio[:, -fade_samples:] *= curve

    return audio


def generate_click_track(bars: int, bar_duration: float, sr: int) -> np.ndarray:
    """Generate a click track for count-in."""
    total_duration = bars * bar_duration
    total_samples = int(total_duration * sr)

    click = np.zeros(total_samples)

    # Generate clicks at each beat (assume 4/4)
    beats_per_bar = 4
    beat_duration = bar_duration / beats_per_bar

    for bar in range(bars):
        for beat in range(beats_per_bar):
            beat_time = bar * bar_duration + beat * beat_duration
            beat_sample = int(beat_time * sr)

            # Higher pitch click on beat 1
            if beat == 0:
                freq = 1000
                amplitude = 0.8
            else:
                freq = 800
                amplitude = 0.5

            # Short click (50ms)
            click_duration = 0.05
            click_samples = int(click_duration * sr)

            t = np.arange(click_samples) / sr
            click_wave = amplitude * np.sin(2 * np.pi * freq * t)

            # Apply envelope
            envelope = np.exp(-t * 30)
            click_wave *= envelope

            # Add to output
            end_sample = min(beat_sample + click_samples, total_samples)
            actual_samples = end_sample - beat_sample
            if actual_samples > 0:
                click[beat_sample:end_sample] += click_wave[:actual_samples]

    return click


def normalize_audio(audio: np.ndarray, target_loudness: float = -14.0) -> np.ndarray:
    """
    Normalize audio to target loudness (simplified LUFS approximation).

    For proper LUFS measurement, use a dedicated library.
    """
    # Simple RMS-based normalization
    rms = np.sqrt(np.mean(audio ** 2))

    if rms < 1e-10:
        return audio

    # Convert target loudness to linear
    target_rms = 10 ** (target_loudness / 20)

    # Apply gain
    gain = target_rms / rms
    gain = min(gain, 10.0)  # Limit gain to prevent excessive amplification

    return audio * gain


def render_preview(
    edl: EDL,
    source_path: str,
    preview_duration: float = 10.0,
    start_time: float = 0.0
) -> str:
    """
    Render a quick preview of the EDL.

    Returns path to temporary preview file.
    """
    preview_path = os.path.join(
        tempfile.gettempdir(),
        f'preview_{uuid.uuid4().hex[:8]}.wav'
    )

    # Create a sub-EDL for preview
    preview_edl = EDL(
        id=f'preview_{edl.id}',
        track_id=edl.track_id,
        clips=[],
        count_in_bars=0
    )

    # Find clips that overlap with preview region
    preview_end = start_time + preview_duration

    for clip in edl.clips:
        if clip.timeline_end < start_time:
            continue
        if clip.timeline_start > preview_end:
            break

        # Clip overlaps with preview region
        new_clip = clip.model_copy()

        # Adjust for preview window
        if clip.timeline_start < start_time:
            # Trim start
            trim = start_time - clip.timeline_start
            new_clip.source_start += trim
            new_clip.timeline_start = 0
        else:
            new_clip.timeline_start -= start_time

        if clip.timeline_end > preview_end:
            # Trim end
            trim = clip.timeline_end - preview_end
            new_clip.source_end -= trim

        preview_edl.clips.append(new_clip)

    # Render with low quality for speed
    params = RenderParams(
        format="wav",
        sample_rate=22050,
        bit_depth=16,
        normalize=False
    )

    render_edl(preview_edl, source_path, preview_path, params)

    return preview_path
