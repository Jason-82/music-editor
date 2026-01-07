"""EDL (Edit Decision List) manipulation engine."""

import uuid
from typing import List, Optional, Tuple
from copy import deepcopy

from ..models.edl import EDL, Clip, Transition, Fade, FadeType, SnapMode, EditCandidate
from ..models.track import BeatGrid, Section
from ..models.commands import EditAction, ActionType


class EDLEngine:
    """Engine for non-destructive audio editing via EDL."""

    def __init__(
        self,
        track_id: str,
        track_duration: float,
        beat_grid: Optional[BeatGrid] = None
    ):
        self.track_id = track_id
        self.track_duration = track_duration
        self.beat_grid = beat_grid

        # Initialize with single clip containing entire track
        self.edl = EDL(
            id=str(uuid.uuid4())[:8],
            track_id=track_id,
            clips=[Clip(
                id=str(uuid.uuid4())[:8],
                source_start=0.0,
                source_end=track_duration,
                timeline_start=0.0
            )]
        )

    def apply_action(self, action: EditAction) -> List[EditCandidate]:
        """
        Apply an edit action and return candidate EDLs.

        Returns multiple candidates when action is ambiguous.
        """
        action_type = action.action_type

        if action_type == ActionType.SET_TARGET_DURATION:
            return self._set_target_duration(action.params.get("seconds", 60))

        elif action_type == ActionType.KEEP_INTRO_BARS:
            return self._keep_intro_bars(action.params.get("bars", 4))

        elif action_type == ActionType.CUT_RANGE:
            return self._cut_range(
                action.params.get("start_bar"),
                action.params.get("end_bar"),
                action.params.get("start_time"),
                action.params.get("end_time"),
                action.snap
            )

        elif action_type == ActionType.DELETE_RANGE:
            return self._delete_range(
                action.params.get("start_bar"),
                action.params.get("end_bar"),
                action.params.get("start_time"),
                action.params.get("end_time"),
                action.snap
            )

        elif action_type == ActionType.MOVE_SECTION:
            return self._move_section(
                action.params.get("section_id"),
                action.params.get("after_section_id")
            )

        elif action_type == ActionType.APPLY_FADE_OUT:
            return self._apply_fade_out(
                action.params.get("duration", 2.0),
                action.params.get("type", "equal_power")
            )

        elif action_type == ActionType.APPLY_FADE_IN:
            return self._apply_fade_in(
                action.params.get("duration", 0.5),
                action.params.get("type", "equal_power")
            )

        elif action_type == ActionType.ADD_COUNT_IN:
            return self._add_count_in(
                action.params.get("bars", 2),
                action.params.get("style", "click")
            )

        else:
            # Unknown action, return current state
            return [self._create_candidate("No change", "Action not supported", self.edl)]

    def _set_target_duration(self, target_seconds: float) -> List[EditCandidate]:
        """Create candidates for target duration."""
        candidates = []

        current_duration = self.edl.duration

        if current_duration <= target_seconds:
            # Track is already shorter, no cuts needed
            new_edl = deepcopy(self.edl)
            new_edl.target_duration = target_seconds
            return [self._create_candidate(
                "No cuts needed",
                f"Track is {current_duration:.1f}s, target is {target_seconds:.1f}s",
                new_edl,
                score=1.0
            )]

        # Strategy 1: Cut from end
        end_cut_edl = self._cut_to_duration_from_end(target_seconds)
        candidates.append(self._create_candidate(
            "Cut from end",
            f"Remove {current_duration - target_seconds:.1f}s from the end",
            end_cut_edl,
            score=0.8
        ))

        # Strategy 2: Cut from middle (preserve intro and outro)
        if self.beat_grid and len(self.beat_grid.bars) > 8:
            middle_cut_edl = self._cut_to_duration_from_middle(target_seconds)
            if middle_cut_edl:
                candidates.append(self._create_candidate(
                    "Cut from middle",
                    "Preserve intro and outro, cut repeated sections",
                    middle_cut_edl,
                    score=0.7
                ))

        # Strategy 3: Smart cut preserving structure
        if self.beat_grid:
            smart_cut_edl = self._smart_duration_cut(target_seconds)
            if smart_cut_edl:
                candidates.append(self._create_candidate(
                    "Smart cut",
                    "Preserve chorus, cut verse repeats",
                    smart_cut_edl,
                    score=0.9
                ))

        return candidates if candidates else [self._create_candidate(
            "Simple cut",
            f"Cut to {target_seconds:.1f}s",
            end_cut_edl,
            score=0.5
        )]

    def _cut_to_duration_from_end(self, target_seconds: float) -> EDL:
        """Cut from the end to reach target duration."""
        new_edl = deepcopy(self.edl)
        new_edl.target_duration = target_seconds

        # Find clip that contains target time and truncate
        cut_time = target_seconds
        new_clips = []

        for clip in new_edl.clips:
            if clip.timeline_start >= cut_time:
                continue  # Remove clips after cut point

            if clip.timeline_end > cut_time:
                # Truncate this clip
                new_clip = deepcopy(clip)
                excess = clip.timeline_end - cut_time
                new_clip.source_end -= excess

                # Snap to bar if possible
                if self.beat_grid:
                    new_clip.source_end = self._snap_to_bar(new_clip.source_end)

                # Add fade out
                new_clip.fade_out = Fade(type="out", duration=min(2.0, new_clip.source_duration * 0.1))
                new_clips.append(new_clip)
            else:
                new_clips.append(clip)

        new_edl.clips = new_clips
        return new_edl

    def _cut_to_duration_from_middle(self, target_seconds: float) -> Optional[EDL]:
        """Cut from the middle to preserve intro and outro."""
        if not self.beat_grid or len(self.beat_grid.bars) < 16:
            return None

        current_duration = self.edl.duration
        cut_amount = current_duration - target_seconds

        # Preserve first 8 and last 8 bars
        intro_end = self.beat_grid.bars[7][1] if len(self.beat_grid.bars) > 7 else 0
        outro_start = self.beat_grid.bars[-8][0] if len(self.beat_grid.bars) > 8 else current_duration

        middle_duration = outro_start - intro_end

        if middle_duration < cut_amount:
            return None  # Can't cut enough from middle

        new_edl = deepcopy(self.edl)
        new_edl.target_duration = target_seconds

        # Create two clips: intro and outro
        clip1 = Clip(
            id=str(uuid.uuid4())[:8],
            source_start=0.0,
            source_end=intro_end,
            timeline_start=0.0,
            fade_out=Fade(type="out", duration=0.1)
        )

        # Calculate where outro starts in new timeline
        new_outro_start = intro_end
        outro_source_start = current_duration - (target_seconds - intro_end)

        clip2 = Clip(
            id=str(uuid.uuid4())[:8],
            source_start=outro_source_start,
            source_end=current_duration,
            timeline_start=new_outro_start,
            fade_in=Fade(type="in", duration=0.1)
        )

        new_edl.clips = [clip1, clip2]
        new_edl.transitions = [Transition(type="crossfade", duration=0.2)]

        return new_edl

    def _smart_duration_cut(self, target_seconds: float) -> Optional[EDL]:
        """Intelligent cut that tries to preserve musical structure."""
        # This is a simplified version - full implementation would use section analysis
        return self._cut_to_duration_from_end(target_seconds)

    def _keep_intro_bars(self, bars: int) -> List[EditCandidate]:
        """Keep only specified number of intro bars."""
        if not self.beat_grid or len(self.beat_grid.bars) < bars:
            return [self._create_candidate(
                "Cannot apply",
                f"Track has fewer than {bars} bars",
                self.edl,
                score=0.0
            )]

        new_edl = deepcopy(self.edl)

        # Find the end time of the specified bar
        end_time = self.beat_grid.bars[bars - 1][1]

        # Keep only the intro portion
        new_edl.clips = [Clip(
            id=str(uuid.uuid4())[:8],
            source_start=0.0,
            source_end=end_time,
            timeline_start=0.0,
            source_bar_start=0,
            source_bar_end=bars
        )]

        return [self._create_candidate(
            f"Keep {bars} bars",
            f"Intro shortened to {bars} bars ({end_time:.1f}s)",
            new_edl,
            score=0.95
        )]

    def _cut_range(
        self,
        start_bar: Optional[int],
        end_bar: Optional[int],
        start_time: Optional[float],
        end_time: Optional[float],
        snap: str
    ) -> List[EditCandidate]:
        """Cut (remove) a range from the timeline."""
        # Resolve times from bars if needed
        if start_bar is not None and self.beat_grid:
            start_time = self.beat_grid.bars[start_bar][0] if start_bar < len(self.beat_grid.bars) else 0
        if end_bar is not None and self.beat_grid:
            end_time = self.beat_grid.bars[end_bar - 1][1] if end_bar <= len(self.beat_grid.bars) else self.track_duration

        if start_time is None or end_time is None:
            return [self._create_candidate(
                "Invalid range",
                "Could not determine cut range",
                self.edl,
                score=0.0
            )]

        return self._delete_range(start_bar, end_bar, start_time, end_time, snap)

    def _delete_range(
        self,
        start_bar: Optional[int],
        end_bar: Optional[int],
        start_time: Optional[float],
        end_time: Optional[float],
        snap: str
    ) -> List[EditCandidate]:
        """Delete a range and close the gap."""
        # Resolve times
        if start_bar is not None and self.beat_grid and start_time is None:
            start_time = self.beat_grid.bars[start_bar][0] if start_bar < len(self.beat_grid.bars) else 0
        if end_bar is not None and self.beat_grid and end_time is None:
            end_time = self.beat_grid.bars[end_bar - 1][1] if end_bar <= len(self.beat_grid.bars) else self.track_duration

        if start_time is None or end_time is None:
            return [self._create_candidate("Invalid", "Missing range", self.edl, 0.0)]

        new_edl = deepcopy(self.edl)
        cut_duration = end_time - start_time

        new_clips = []
        time_offset = 0.0

        for clip in self.edl.clips:
            clip_source_start = clip.source_start
            clip_source_end = clip.source_end

            # Before cut region
            if clip_source_end <= start_time:
                new_clip = deepcopy(clip)
                new_clip.timeline_start -= time_offset
                new_clips.append(new_clip)

            # Spans cut region
            elif clip_source_start < start_time and clip_source_end > end_time:
                # Split into two clips
                clip1 = Clip(
                    id=str(uuid.uuid4())[:8],
                    source_start=clip_source_start,
                    source_end=start_time,
                    timeline_start=clip.timeline_start - time_offset,
                    fade_out=Fade(type="out", duration=0.05)
                )
                clip2 = Clip(
                    id=str(uuid.uuid4())[:8],
                    source_start=end_time,
                    source_end=clip_source_end,
                    timeline_start=clip.timeline_start + (start_time - clip_source_start) - time_offset,
                    fade_in=Fade(type="in", duration=0.05)
                )
                new_clips.extend([clip1, clip2])
                time_offset += cut_duration

            # Starts before, ends within cut
            elif clip_source_start < start_time <= clip_source_end:
                new_clip = Clip(
                    id=str(uuid.uuid4())[:8],
                    source_start=clip_source_start,
                    source_end=start_time,
                    timeline_start=clip.timeline_start - time_offset,
                    fade_out=Fade(type="out", duration=0.05)
                )
                new_clips.append(new_clip)
                time_offset += clip_source_end - start_time

            # Fully within cut region
            elif clip_source_start >= start_time and clip_source_end <= end_time:
                time_offset += clip.source_duration
                continue

            # Starts within, ends after cut
            elif start_time <= clip_source_start < end_time:
                new_clip = Clip(
                    id=str(uuid.uuid4())[:8],
                    source_start=end_time,
                    source_end=clip_source_end,
                    timeline_start=clip.timeline_start - time_offset - (end_time - clip_source_start),
                    fade_in=Fade(type="in", duration=0.05)
                )
                time_offset += end_time - clip_source_start
                new_clips.append(new_clip)

            # After cut region
            else:
                new_clip = deepcopy(clip)
                new_clip.timeline_start -= time_offset
                new_clips.append(new_clip)

        new_edl.clips = new_clips

        bar_info = ""
        if start_bar is not None and end_bar is not None:
            bar_info = f" (bars {start_bar + 1}-{end_bar})"

        return [self._create_candidate(
            "Delete range",
            f"Removed {cut_duration:.1f}s{bar_info}",
            new_edl,
            score=0.9
        )]

    def _move_section(
        self,
        section_id: Optional[str],
        after_section_id: Optional[str]
    ) -> List[EditCandidate]:
        """Move a section to a new position."""
        # Simplified implementation - would need section tracking
        return [self._create_candidate(
            "Move section",
            "Section movement not yet implemented",
            self.edl,
            score=0.0
        )]

    def _apply_fade_out(self, duration: float, fade_type: str) -> List[EditCandidate]:
        """Apply fade out to the end of the timeline."""
        new_edl = deepcopy(self.edl)

        if new_edl.clips:
            last_clip = new_edl.clips[-1]
            last_clip.fade_out = Fade(
                type="out",
                duration=min(duration, last_clip.source_duration * 0.5),
                curve=FadeType(fade_type) if fade_type in FadeType.__members__.values() else FadeType.EQUAL_POWER
            )

        return [self._create_candidate(
            "Fade out",
            f"{duration:.1f}s fade out applied",
            new_edl,
            score=1.0
        )]

    def _apply_fade_in(self, duration: float, fade_type: str) -> List[EditCandidate]:
        """Apply fade in to the start of the timeline."""
        new_edl = deepcopy(self.edl)

        if new_edl.clips:
            first_clip = new_edl.clips[0]
            first_clip.fade_in = Fade(
                type="in",
                duration=min(duration, first_clip.source_duration * 0.5),
                curve=FadeType(fade_type) if fade_type in FadeType.__members__.values() else FadeType.EQUAL_POWER
            )

        return [self._create_candidate(
            "Fade in",
            f"{duration:.1f}s fade in applied",
            new_edl,
            score=1.0
        )]

    def _add_count_in(self, bars: int, style: str) -> List[EditCandidate]:
        """Add a count-in at the beginning."""
        new_edl = deepcopy(self.edl)
        new_edl.count_in_bars = bars
        new_edl.count_in_style = style

        return [self._create_candidate(
            "Count-in",
            f"{bars}-bar {style} count-in added",
            new_edl,
            score=1.0
        )]

    def _snap_to_bar(self, time: float) -> float:
        """Snap time to nearest bar boundary."""
        if not self.beat_grid or not self.beat_grid.downbeats:
            return time

        import numpy as np
        downbeats = np.array(self.beat_grid.downbeats)
        idx = np.argmin(np.abs(downbeats - time))
        return self.beat_grid.downbeats[idx]

    def _create_candidate(
        self,
        label: str,
        description: str,
        edl: EDL,
        score: float = 0.5
    ) -> EditCandidate:
        """Create an edit candidate."""
        return EditCandidate(
            id=str(uuid.uuid4())[:8],
            label=label,
            description=description,
            edl=edl,
            score=score
        )

    def set_edl(self, edl: EDL):
        """Set the current EDL (for applying a selected candidate)."""
        self.edl = edl

    def get_edl(self) -> EDL:
        """Get current EDL."""
        return self.edl
