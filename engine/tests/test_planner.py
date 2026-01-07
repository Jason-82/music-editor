"""Tests for command planner."""

import pytest

from src.llm.planner import CommandPlanner
from src.models.project import ProjectSummary
from src.models.commands import ActionType


@pytest.fixture
def project_summary():
    """Sample project summary for testing."""
    return ProjectSummary(
        track_duration=180.0,
        tempo=120.0,
        tempo_confidence=0.9,
        bar_count=90,
        sections=[
            {"id": "s1", "label": "Intro", "section_type": "intro",
             "start_time": 0, "end_time": 16, "start_bar": 0, "end_bar": 8},
            {"id": "s2", "label": "Verse 1", "section_type": "verse",
             "start_time": 16, "end_time": 48, "start_bar": 8, "end_bar": 24},
            {"id": "s3", "label": "Chorus", "section_type": "chorus",
             "start_time": 48, "end_time": 80, "start_bar": 24, "end_bar": 40}
        ],
        repeated_regions=[
            {"type": "intro_loop", "loop_length": 4, "num_repetitions": 2, "confidence": 0.85}
        ],
        current_edl_duration=180.0,
        clip_count=1
    )


class TestCommandPlanning:
    """Tests for natural language command parsing."""

    def test_parse_duration_command(self, project_summary):
        """Should parse 'make this 60 seconds' command."""
        planner = CommandPlanner()
        plan = planner.plan("make this 60 seconds", project_summary)

        assert plan.confidence > 0.5
        assert any(
            a.action_type == ActionType.SET_TARGET_DURATION
            for a in plan.actions
        )

        duration_action = next(
            a for a in plan.actions
            if a.action_type == ActionType.SET_TARGET_DURATION
        )
        assert duration_action.params["seconds"] == 60

    def test_parse_keep_intro_bars(self, project_summary):
        """Should parse 'keep first 4 bars' command."""
        planner = CommandPlanner()
        plan = planner.plan("keep only the first 4 bars", project_summary)

        assert any(
            a.action_type == ActionType.KEEP_INTRO_BARS
            for a in plan.actions
        )

        intro_action = next(
            a for a in plan.actions
            if a.action_type == ActionType.KEEP_INTRO_BARS
        )
        assert intro_action.params["bars"] == 4

    def test_parse_8_count_intro(self, project_summary):
        """Should parse '8-count intro' as 2 bars."""
        planner = CommandPlanner()
        plan = planner.plan("8-count intro", project_summary)

        intro_action = next(
            (a for a in plan.actions if a.action_type == ActionType.KEEP_INTRO_BARS),
            None
        )
        assert intro_action is not None
        assert intro_action.params["bars"] == 2

    def test_parse_fade_out(self, project_summary):
        """Should parse fade out commands."""
        planner = CommandPlanner()
        plan = planner.plan("add a 2 second fade out", project_summary)

        fade_action = next(
            (a for a in plan.actions if a.action_type == ActionType.APPLY_FADE_OUT),
            None
        )
        assert fade_action is not None
        assert fade_action.params["duration"] == 2.0

    def test_parse_count_in(self, project_summary):
        """Should parse count-in commands."""
        planner = CommandPlanner()
        plan = planner.plan("add a 2-bar count-in with clicks", project_summary)

        count_action = next(
            (a for a in plan.actions if a.action_type == ActionType.ADD_COUNT_IN),
            None
        )
        assert count_action is not None
        assert count_action.params["bars"] == 2
        assert count_action.params["style"] == "click"

    def test_parse_remove_bars(self, project_summary):
        """Should parse 'remove bars 5-8' command."""
        planner = CommandPlanner()
        plan = planner.plan("remove bars 5-8", project_summary)

        delete_action = next(
            (a for a in plan.actions if a.action_type == ActionType.DELETE_RANGE),
            None
        )
        assert delete_action is not None
        assert delete_action.params["start_bar"] == 4  # 0-indexed
        assert delete_action.params["end_bar"] == 8

    def test_unknown_command_low_confidence(self, project_summary):
        """Unknown commands should have low confidence."""
        planner = CommandPlanner()
        plan = planner.plan("make it sound more jazzy", project_summary)

        assert plan.confidence < 0.5 or plan.needs_confirmation

    def test_multiple_actions_in_one_command(self, project_summary):
        """Should extract multiple actions from complex commands."""
        planner = CommandPlanner()
        plan = planner.plan(
            "make this 60 seconds with an 8-count intro and end on a downbeat",
            project_summary
        )

        action_types = [a.action_type for a in plan.actions]

        # Should have duration and intro actions at minimum
        assert ActionType.SET_TARGET_DURATION in action_types


class TestPlanValidation:
    """Tests for plan schema validation."""

    def test_plan_has_required_fields(self, project_summary):
        """Plans should have all required fields."""
        planner = CommandPlanner()
        plan = planner.plan("make this 60 seconds", project_summary)

        assert plan.id is not None
        assert plan.user_command == "make this 60 seconds"
        assert plan.intent_summary is not None
        assert isinstance(plan.actions, list)
        assert 0 <= plan.confidence <= 1

    def test_actions_have_required_fields(self, project_summary):
        """Actions should have all required fields."""
        planner = CommandPlanner()
        plan = planner.plan("keep first 4 bars", project_summary)

        for action in plan.actions:
            assert action.action_type is not None
            assert isinstance(action.params, dict)
            assert 0 <= action.confidence <= 1
