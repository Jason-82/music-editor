"""Command planner: converts natural language to edit actions."""

import json
import re
import uuid
from typing import Optional, List
from ..models.commands import EditPlan, EditAction, ActionType, ConfirmationOption
from ..models.project import ProjectSummary
from .prompts import PLANNER_SYSTEM_PROMPT, format_project_context


class CommandPlanner:
    """
    Plans edit actions from natural language commands.

    In production, this would call an LLM API.
    For MVP, we use rule-based parsing with LLM as fallback.
    """

    def __init__(self, llm_client=None):
        """
        Initialize planner.

        Args:
            llm_client: Optional LLM client (OpenAI, Anthropic, etc.)
        """
        self.llm_client = llm_client

    def plan(
        self,
        command: str,
        project_summary: ProjectSummary
    ) -> EditPlan:
        """
        Convert a natural language command to an edit plan.

        Args:
            command: User's natural language command
            project_summary: Current project state

        Returns:
            EditPlan with actions to execute
        """
        # Try rule-based parsing first (fast, reliable for common commands)
        rule_based_plan = self._rule_based_parse(command, project_summary)

        if rule_based_plan and rule_based_plan.confidence >= 0.7:
            return rule_based_plan

        # Fall back to LLM if available
        if self.llm_client:
            llm_plan = self._llm_parse(command, project_summary)
            if llm_plan:
                return llm_plan

        # Return rule-based plan even if low confidence
        if rule_based_plan:
            return rule_based_plan

        # Can't parse command
        return EditPlan(
            id=str(uuid.uuid4())[:8],
            user_command=command,
            intent_summary="Could not understand command",
            actions=[],
            needs_confirmation=True,
            clarification_question="I didn't understand that command. Could you rephrase it?",
            confidence=0.0
        )

    def _rule_based_parse(
        self,
        command: str,
        summary: ProjectSummary
    ) -> Optional[EditPlan]:
        """Rule-based parsing for common commands."""
        command_lower = command.lower().strip()
        actions = []
        confidence = 0.8
        intent = ""

        # Pattern: duration commands
        duration_match = re.search(
            r'(\d+)\s*(?:second|sec|s)\s*(?:cut|version|edit)?',
            command_lower
        )
        if duration_match:
            seconds = int(duration_match.group(1))
            actions.append(EditAction(
                action_type=ActionType.SET_TARGET_DURATION,
                params={"seconds": seconds},
                confidence=0.95,
                reasoning=f"User requested {seconds} second duration"
            ))
            intent = f"Create {seconds}-second cut"

        # Pattern: keep N bars of intro
        intro_bars_match = re.search(
            r'keep\s*(?:only\s*)?(?:the\s*)?(?:first\s*)?(\d+)\s*bars?\s*(?:of\s*)?(?:the\s*)?(?:intro)?',
            command_lower
        )
        if intro_bars_match:
            bars = int(intro_bars_match.group(1))
            actions.append(EditAction(
                action_type=ActionType.KEEP_INTRO_BARS,
                params={"bars": bars},
                confidence=0.95,
                reasoning=f"User requested keeping first {bars} bars"
            ))
            intent = f"Keep first {bars} bars"
            confidence = 0.9

        # Pattern: shorten intro loop to N bars
        shorten_intro_match = re.search(
            r'shorten\s*(?:the\s*)?intro\s*(?:loop\s*)?to\s*(\d+)\s*bars?',
            command_lower
        )
        if shorten_intro_match:
            bars = int(shorten_intro_match.group(1))
            actions.append(EditAction(
                action_type=ActionType.KEEP_INTRO_BARS,
                params={"bars": bars},
                confidence=0.9,
                reasoning=f"Shorten intro loop to {bars} bars"
            ))
            intent = f"Shorten intro to {bars} bars"
            confidence = 0.85

        # Pattern: 8-count intro (2 bars in 4/4)
        if '8-count' in command_lower or '8 count' in command_lower:
            if 'intro' in command_lower:
                actions.append(EditAction(
                    action_type=ActionType.KEEP_INTRO_BARS,
                    params={"bars": 2},
                    confidence=0.9,
                    reasoning="8-count = 2 bars in 4/4 time"
                ))
                intent = "Set 8-count (2 bar) intro"

        # Pattern: include chorus
        if 'include' in command_lower and 'chorus' in command_lower:
            # Find chorus section
            for section in summary.sections:
                if section.get('section_type') == 'chorus' or 'chorus' in section.get('label', '').lower():
                    actions.append(EditAction(
                        action_type=ActionType.KEEP_SECTION,
                        params={"section_id": section.get('id')},
                        confidence=0.8,
                        reasoning="Keep detected chorus section"
                    ))
                    intent += ", include chorus"
                    break

        # Pattern: end on downbeat
        if 'downbeat' in command_lower or 'clean end' in command_lower:
            actions.append(EditAction(
                action_type=ActionType.APPLY_FADE_OUT,
                params={"duration": 1.5, "type": "equal_power"},
                snap="bar",
                confidence=0.9,
                reasoning="Clean ending on downbeat with fade"
            ))
            if intent:
                intent += ", end on downbeat"
            else:
                intent = "End on downbeat with fade"

        # Pattern: fade out
        fade_out_match = re.search(
            r'(?:add\s*)?(?:a\s*)?(?:short\s*)?fade\s*out(?:\s*of\s*(\d+(?:\.\d+)?)\s*(?:second|sec|s)?)?',
            command_lower
        )
        if fade_out_match:
            duration = float(fade_out_match.group(1)) if fade_out_match.group(1) else 2.0
            actions.append(EditAction(
                action_type=ActionType.APPLY_FADE_OUT,
                params={"duration": duration, "type": "equal_power"},
                confidence=0.95,
                reasoning=f"Add {duration}s fade out"
            ))
            intent = f"Add {duration}s fade out"

        # Pattern: count-in
        count_in_match = re.search(
            r'(?:add\s*)?(?:a\s*)?(\d+)?\s*(?:-?\s*)?bar\s*count\s*-?\s*in(?:\s*with\s*(clicks?|silent))?',
            command_lower
        )
        if count_in_match:
            bars = int(count_in_match.group(1)) if count_in_match.group(1) else 2
            style = "click" if not count_in_match.group(2) or "click" in count_in_match.group(2) else "silent"
            actions.append(EditAction(
                action_type=ActionType.ADD_COUNT_IN,
                params={"bars": bars, "style": style},
                confidence=0.95,
                reasoning=f"Add {bars}-bar {style} count-in"
            ))
            intent = f"Add {bars}-bar count-in"

        # Pattern: remove bars N-M
        remove_bars_match = re.search(
            r'remove\s*bars?\s*(\d+)\s*(?:-|to|through)\s*(\d+)',
            command_lower
        )
        if remove_bars_match:
            start_bar = int(remove_bars_match.group(1)) - 1  # Convert to 0-indexed
            end_bar = int(remove_bars_match.group(2))
            actions.append(EditAction(
                action_type=ActionType.DELETE_RANGE,
                params={"start_bar": start_bar, "end_bar": end_bar},
                confidence=0.9,
                reasoning=f"Remove bars {start_bar+1}-{end_bar}"
            ))
            intent = f"Remove bars {start_bar+1}-{end_bar}"

        if not actions:
            return None

        return EditPlan(
            id=str(uuid.uuid4())[:8],
            user_command=command,
            intent_summary=intent or "Edit track",
            actions=actions,
            needs_confirmation=confidence < 0.7,
            confidence=confidence
        )

    def _llm_parse(
        self,
        command: str,
        summary: ProjectSummary
    ) -> Optional[EditPlan]:
        """Parse command using LLM."""
        if not self.llm_client:
            return None

        # Format context
        context = format_project_context(summary.model_dump())

        # Create prompt
        prompt = f"""{PLANNER_SYSTEM_PROMPT}

{context}

USER COMMAND: {command}

Respond with a JSON edit plan:"""

        try:
            # This would be the actual LLM call
            # response = self.llm_client.complete(prompt)
            # plan_data = json.loads(response)
            # return EditPlan(id=str(uuid.uuid4())[:8], user_command=command, **plan_data)
            pass
        except Exception as e:
            print(f"LLM parsing failed: {e}")

        return None

    def generate_confirmation_options(
        self,
        command: str,
        summary: ProjectSummary,
        ambiguity_reason: str
    ) -> List[ConfirmationOption]:
        """Generate options for ambiguous commands."""
        options = []

        # Example: duration ambiguity
        if "duration" in ambiguity_reason.lower():
            for seconds in [30, 60, 90]:
                options.append(ConfirmationOption(
                    id=f"duration_{seconds}",
                    label=f"{seconds} seconds",
                    description=f"Cut track to {seconds} seconds",
                    actions=[EditAction(
                        action_type=ActionType.SET_TARGET_DURATION,
                        params={"seconds": seconds},
                        confidence=0.9
                    )]
                ))

        return options
