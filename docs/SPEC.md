# Dance Audio Engineer - Product Specification

## Overview

Dance Audio Engineer is a local-first desktop application that helps dance teachers create performance cuts quickly and safely by talking to an AI-powered audio engineer.

## Target Users

- **Primary**: Dance teachers editing songs to exact lengths (e.g., 1:00)
- **Needs**: Beat-perfect cuts, clean endings, quick manual override
- **Technical Level**: Non-technical; should never require audio engineering knowledge

## Core User Stories (MVP1)

### 1. Upload and Visualize
> "I want to upload a song and see its waveform with a bar grid so I understand its structure."

- Drag-drop or file picker for MP3/WAV/M4A
- Waveform display with beat markers
- Bar numbers and time ruler
- Auto-detected tempo with confidence indicator

### 2. Natural Language Editing
> "Make a 60-second cut, include chorus, 8-count intro, end on a downbeat."

- Text input or push-to-talk voice
- AI interprets and proposes edit plan
- Shows what will be kept/removed
- Multiple candidates when ambiguous

### 3. Loop Manipulation
> "Shorten intro loop to 4 bars."

- Auto-detect repeated intro sections
- Propose cut points at bar boundaries
- Preview before/after

### 4. Section Rearrangement
> "Move section A to follow section B."

- Visual section markers
- Drag-and-drop or voice command
- Crossfade transitions

### 5. Preview and Compare
> "Preview A/B candidates and choose."

- Quick preview buttons for each option
- A/B/C comparison
- Visual diff of timeline

### 6. Export with History
> "Export WAV/MP3 and save edit version."

- WAV (lossless) and MP3 (compressed) export
- Automatic version history
- Undo/redo across sessions

## UX Flows

### Flow 1: Quick Edit

```
[Open File] → [Auto Analysis] → [See Waveform + Grid]
     ↓
[Type/Speak Command] → [See Candidates] → [Preview] → [Apply]
     ↓
[Export] → [Done]
```

### Flow 2: Manual Adjustment

```
[Select Region] → [Right-click: Cut/Delete/Keep]
     ↓
[Adjust Selection] → [Snap to Bar] → [Apply]
```

### Screen Layouts

#### Main Editor
```
┌─────────────────────────────────────────────────────┐
│ [Open] [Export]                    Dance Audio Eng. │
├─────────────────────────────────────┬───────────────┤
│                                     │ Command Panel │
│         WAVEFORM + GRID             │ [Text input]  │
│         (Timeline view)             │ [🎤 Voice]    │
│                                     ├───────────────┤
│                                     │ Candidates    │
│                                     │ [A] Cut end   │
│                                     │ [B] Cut mid   │
├─────────────────────────────────────┤ [C] Smart cut │
│ [⏮][▶][⏹][⏭]  0:32.5 / 3:24.0     ├───────────────┤
├─────────────────────────────────────┤ Sections      │
│ Engine connected | 44.1kHz | Local  │ • Intro       │
└─────────────────────────────────────┴───────────────┘
```

## Command Examples

| User Says | App Interprets | Actions |
|-----------|----------------|---------|
| "Make this exactly 60 seconds" | Target duration | Propose 3 cut strategies |
| "8-count intro" | Keep 2 bars | KEEP_INTRO_BARS(2) |
| "End on a clean downbeat" | Bar-aligned ending | Snap + fade out |
| "Include the chorus" | Find chorus section | Ensure chorus in output |
| "Remove bars 5-8" | Delete range | DELETE_RANGE(4, 8) |
| "Add a 2-bar count-in" | Insert clicks | ADD_COUNT_IN(2, click) |

## Confidence & Fallback Rules

### When confident (>70%):
- Execute immediately
- Show result with "Undo" option

### When uncertain (30-70%):
- Propose 2-3 candidates
- Require user selection
- Show preview for each

### When confused (<30%):
- Ask clarifying question
- "Did you mean X or Y?"
- Never guess destructively

## Definition of Done

### MVP0 (Foundation)
- [ ] App loads and displays waveform
- [ ] Beat grid detection works
- [ ] Basic playback with transport controls
- [ ] Engine health check passes

### MVP1 (Usable)
- [ ] Text commands create edit plans
- [ ] Candidates displayed and previewable
- [ ] Apply edits non-destructively
- [ ] Export WAV with proper fades
- [ ] Version history works
- [ ] Intro loop detection works
- [ ] Section visualization works

### MVP2 (Voice + Motif)
- [ ] Push-to-talk voice input
- [ ] "This sound" motif search
- [ ] Multiple track comparison
- [ ] Cloud backup (opt-in)

## Technical Constraints

1. **Non-destructive**: Original files never modified
2. **Bar snapping**: Default snap to bars, override available
3. **No engineering knowledge**: User never sees dB, Hz, etc.
4. **Offline-first**: Works without internet
5. **Fast**: Analysis <10s for typical 3-min song

## Data Model Summary

```
Project
├── Track (original audio metadata)
├── BeatGrid (tempo, beats, bars, downbeats)
├── Sections[] (detected structure)
├── EDL (current edit state)
│   └── Clips[] (non-destructive instructions)
└── Versions[] (history snapshots)
```

## Success Metrics

1. **Task completion**: User can create 60s cut in <2 minutes
2. **Accuracy**: Beat grid correct for 90%+ of pop/dance music
3. **No clicks**: Zero audible artifacts at edit points
4. **Adoption**: Dance teachers prefer this over Audacity
