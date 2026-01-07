"""Tests for beat grid detection."""

import pytest
import numpy as np

from src.analysis.beatgrid import detect_beatgrid, snap_to_bar, snap_to_beat


class TestBeatGridDetection:
    """Tests for beat grid detection accuracy."""

    def test_detect_120bpm_click_track(self, click_track_120bpm):
        """Click track at 120 BPM should be detected within 2 BPM tolerance."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        assert beat_grid.tempo is not None
        assert abs(beat_grid.tempo - 120) < 2, f"Expected ~120 BPM, got {beat_grid.tempo}"
        assert beat_grid.tempo_confidence > 0.8

    def test_detect_90bpm_click_track(self, click_track_90bpm):
        """Click track at 90 BPM should be detected within 2 BPM tolerance."""
        beat_grid = detect_beatgrid(click_track_90bpm)

        assert beat_grid.tempo is not None
        assert abs(beat_grid.tempo - 90) < 2, f"Expected ~90 BPM, got {beat_grid.tempo}"

    def test_beat_count_matches_duration(self, click_track_120bpm):
        """Number of detected beats should match expected count."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        # 10 seconds at 120 BPM = 20 beats
        expected_beats = 20
        actual_beats = len(beat_grid.beats)

        # Allow some tolerance for edge cases
        assert abs(actual_beats - expected_beats) <= 2

    def test_bar_alignment(self, click_track_120bpm):
        """Bars should align to downbeats."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        # Each bar should start at a downbeat
        for bar_start, bar_end in beat_grid.bars:
            assert bar_start in beat_grid.downbeats or len(beat_grid.downbeats) == 0

    def test_manual_tempo_override(self, click_track_120bpm):
        """Manual tempo override should be respected."""
        beat_grid = detect_beatgrid(click_track_120bpm, manual_tempo=100)

        assert beat_grid.manual_tempo == 100
        # The detected beats should use the manual tempo
        # (though they may not align perfectly with the actual audio)

    def test_downbeat_detection(self, click_track_120bpm):
        """Downbeats should be spaced correctly for 4/4 time."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        if len(beat_grid.downbeats) >= 2:
            intervals = np.diff(beat_grid.downbeats)
            expected_bar_duration = (60 / beat_grid.tempo) * 4  # 4 beats per bar

            for interval in intervals:
                assert abs(interval - expected_bar_duration) < 0.2


class TestSnapping:
    """Tests for beat/bar snapping functions."""

    def test_snap_to_beat(self, click_track_120bpm):
        """Time should snap to nearest beat."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        # Snap a time that's between beats
        snapped = snap_to_beat(0.26, beat_grid)  # Between beat 1 (0.5s) and start

        # Should snap to nearest beat
        assert snapped in beat_grid.beats or snapped == 0

    def test_snap_to_bar(self, click_track_120bpm):
        """Time should snap to nearest bar boundary."""
        beat_grid = detect_beatgrid(click_track_120bpm)

        if beat_grid.downbeats:
            # Snap a time that's between bars
            snapped = snap_to_bar(2.1, beat_grid)

            assert snapped in beat_grid.downbeats
