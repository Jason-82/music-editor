"""Tests for EDL engine and rendering."""

import pytest
import os
import numpy as np
import soundfile as sf

from src.analysis.beatgrid import detect_beatgrid
from src.edl.engine import EDLEngine
from src.edl.renderer import render_edl
from src.models.edl import RenderParams
from src.models.commands import EditAction, ActionType


class TestEDLEngine:
    """Tests for EDL manipulation."""

    def test_initial_edl_contains_full_track(self, simple_audio):
        """Initial EDL should contain single clip with full track."""
        engine = EDLEngine(
            track_id="test",
            track_duration=5.0
        )

        edl = engine.get_edl()
        assert len(edl.clips) == 1
        assert edl.clips[0].source_start == 0
        assert edl.clips[0].source_end == 5.0

    def test_set_target_duration(self, click_track_120bpm):
        """SET_TARGET_DURATION should create candidates."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        engine = EDLEngine(
            track_id="test",
            track_duration=10.0,
            beat_grid=beat_grid
        )

        action = EditAction(
            action_type=ActionType.SET_TARGET_DURATION,
            params={"seconds": 5}
        )

        candidates = engine.apply_action(action)
        assert len(candidates) >= 1

        # At least one candidate should have duration close to target
        durations = [c.edl.duration for c in candidates]
        assert any(abs(d - 5) < 1 for d in durations)

    def test_keep_intro_bars(self, click_track_120bpm):
        """KEEP_INTRO_BARS should truncate to specified bars."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        engine = EDLEngine(
            track_id="test",
            track_duration=10.0,
            beat_grid=beat_grid
        )

        action = EditAction(
            action_type=ActionType.KEEP_INTRO_BARS,
            params={"bars": 2}
        )

        candidates = engine.apply_action(action)
        assert len(candidates) >= 1

        # Result should be approximately 2 bars (4 seconds at 120 BPM)
        best = max(candidates, key=lambda c: c.score)
        expected_duration = (60 / beat_grid.tempo) * 4 * 2  # 2 bars
        assert abs(best.edl.duration - expected_duration) < 0.5

    def test_apply_fade_out(self, simple_audio):
        """APPLY_FADE_OUT should add fade to last clip."""
        engine = EDLEngine(
            track_id="test",
            track_duration=5.0
        )

        action = EditAction(
            action_type=ActionType.APPLY_FADE_OUT,
            params={"duration": 1.5, "type": "equal_power"}
        )

        candidates = engine.apply_action(action)
        assert len(candidates) == 1

        # Last clip should have fade out
        last_clip = candidates[0].edl.clips[-1]
        assert last_clip.fade_out is not None
        assert last_clip.fade_out.duration == 1.5

    def test_add_count_in(self, simple_audio):
        """ADD_COUNT_IN should set count-in parameters."""
        engine = EDLEngine(
            track_id="test",
            track_duration=5.0
        )

        action = EditAction(
            action_type=ActionType.ADD_COUNT_IN,
            params={"bars": 2, "style": "click"}
        )

        candidates = engine.apply_action(action)
        assert len(candidates) == 1

        edl = candidates[0].edl
        assert edl.count_in_bars == 2
        assert edl.count_in_style == "click"


class TestRendering:
    """Tests for audio rendering."""

    def test_render_produces_output(self, simple_audio, temp_dir):
        """Rendering should produce an output file."""
        engine = EDLEngine(
            track_id="test",
            track_duration=5.0
        )

        output_path = os.path.join(temp_dir, "output.wav")
        params = RenderParams(format="wav", sample_rate=44100)

        render_edl(engine.edl, simple_audio, output_path, params)

        assert os.path.exists(output_path)
        # Check it's a valid audio file
        audio, sr = sf.read(output_path)
        assert len(audio) > 0

    def test_render_duration_matches_edl(self, simple_audio, temp_dir):
        """Rendered audio duration should match EDL duration."""
        engine = EDLEngine(
            track_id="test",
            track_duration=5.0
        )

        # Truncate to 3 seconds
        engine.edl.clips[0].source_end = 3.0

        output_path = os.path.join(temp_dir, "output.wav")
        params = RenderParams(format="wav", sample_rate=44100)

        render_edl(engine.edl, simple_audio, output_path, params)

        audio, sr = sf.read(output_path)
        rendered_duration = len(audio) / sr

        assert abs(rendered_duration - 3.0) < 0.1

    def test_render_no_clicks_at_cuts(self, click_track_120bpm, temp_dir):
        """Cuts should not produce audible clicks (fades applied)."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        engine = EDLEngine(
            track_id="test",
            track_duration=10.0,
            beat_grid=beat_grid
        )

        # Apply a cut
        action = EditAction(
            action_type=ActionType.SET_TARGET_DURATION,
            params={"seconds": 5}
        )
        candidates = engine.apply_action(action)
        best = max(candidates, key=lambda c: c.score)
        engine.set_edl(best.edl)

        output_path = os.path.join(temp_dir, "output.wav")
        params = RenderParams(format="wav", sample_rate=44100)

        render_edl(engine.edl, click_track_120bpm, output_path, params)

        # Check for clicks by looking for sudden amplitude changes
        audio, sr = sf.read(output_path)
        diff = np.abs(np.diff(audio))

        # Clicks would show as very high diff values
        # With proper fades, max diff should be reasonable
        max_diff = np.max(diff)
        assert max_diff < 0.5, f"Potential click detected: max diff = {max_diff}"
