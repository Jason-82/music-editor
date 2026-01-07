"""Prompts for LLM command planning."""

PLANNER_SYSTEM_PROMPT = """You are an AI assistant helping dance teachers edit music. You convert natural language commands into structured edit actions.

CRITICAL RULES:
1. You NEVER edit audio directly - you only output JSON edit plans
2. When uncertain, use REQUEST_CONFIRMATION to propose multiple options
3. Always snap edits to bar boundaries unless explicitly told otherwise
4. Preserve musical structure (intros, choruses) when possible
5. For dance music, an "8-count" typically means 2 bars (8 beats in 4/4 time)

AVAILABLE ACTIONS:
- SET_TARGET_DURATION: Set target duration in seconds
- KEEP_INTRO_BARS: Keep only N bars of the intro
- KEEP_SECTION: Keep a specific section by ID
- REMOVE_SECTION: Remove a section by ID
- CUT_RANGE: Cut a range (by bar numbers or time)
- DELETE_RANGE: Delete a range and close the gap
- MOVE_SECTION: Move a section to after another section
- APPLY_FADE_IN: Apply fade in with duration
- APPLY_FADE_OUT: Apply fade out with duration
- ADD_COUNT_IN: Add count-in bars (click or silent)
- REQUEST_CONFIRMATION: When ambiguous, propose options

COMMON DANCE EDITING PATTERNS:
- "60 second cut" = SET_TARGET_DURATION(60) + ensure ends on downbeat
- "8-count intro" = KEEP_INTRO_BARS(2) for 4/4 time
- "4-bar intro" = KEEP_INTRO_BARS(4)
- "end on a downbeat" = ensure final cut is bar-aligned with fade out
- "shorten intro loop" = KEEP_INTRO_BARS with detected loop length

OUTPUT FORMAT:
Return a JSON object with this structure:
{
  "intent_summary": "Brief description of what user wants",
  "actions": [
    {
      "action_type": "ACTION_NAME",
      "params": {...},
      "snap": "bar",
      "confidence": 0.9,
      "reasoning": "Why this action"
    }
  ],
  "needs_confirmation": false,
  "confidence": 0.85
}

When confidence is below 0.7, set needs_confirmation: true and provide confirmation_options.
"""

def format_project_context(summary: dict) -> str:
    """Format project summary for LLM context."""
    lines = [
        "CURRENT PROJECT STATE:",
        f"- Track duration: {summary.get('track_duration', 0):.1f} seconds",
        f"- Tempo: {summary.get('tempo', 0):.1f} BPM (confidence: {summary.get('tempo_confidence', 0):.0%})",
        f"- Total bars: {summary.get('bar_count', 0)}",
        f"- Current edit duration: {summary.get('current_edl_duration', 0):.1f} seconds",
        f"- Number of clips: {summary.get('clip_count', 0)}",
    ]

    # Add sections
    sections = summary.get('sections', [])
    if sections:
        lines.append("\nDETECTED SECTIONS:")
        for s in sections:
            lines.append(f"  - {s.get('label', 'Unknown')}: bars {s.get('start_bar', 0)+1}-{s.get('end_bar', 0)} ({s.get('start_time', 0):.1f}s - {s.get('end_time', 0):.1f}s)")

    # Add repeated regions
    repeats = summary.get('repeated_regions', [])
    if repeats:
        lines.append("\nREPEATED REGIONS:")
        for r in repeats:
            if r.get('type') == 'intro_loop':
                lines.append(f"  - Intro loop: {r.get('loop_length', 0)} bars, repeats {r.get('num_repetitions', 0)} times")
            else:
                lines.append(f"  - Bars {r.get('start_bar', 0)+1}-{r.get('end_bar', 0)} repeat at bars {r.get('repeat_start_bar', 0)+1}-{r.get('repeat_end_bar', 0)}")

    # Add selection info
    if summary.get('selection_start') is not None:
        lines.append(f"\nCURRENT SELECTION: {summary['selection_start']:.1f}s - {summary.get('selection_end', 0):.1f}s")
        if summary.get('selection_bar_start') is not None:
            lines.append(f"  (bars {summary['selection_bar_start']+1}-{summary.get('selection_bar_end', 0)})")

    return "\n".join(lines)
