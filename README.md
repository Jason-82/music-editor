# Dance Audio Engineer

AI-powered audio editing app for dance teachers. Talk to your audio engineer to create performance cuts quickly and safely.

## Features

- **Waveform + Bar Grid**: Upload songs and see beat-aligned waveforms
- **Natural Language Editing**: "Make a 60-second cut, include chorus, 8-count intro"
- **Non-Destructive**: All edits are reversible with full version history
- **Beat-Perfect Cuts**: Automatic snapping to beats/bars
- **Local-First**: Your audio stays on your computer

## Quick Start

### Prerequisites

- Node.js 18+
- Python 3.11+
- ffmpeg (installed and in PATH)

### Installation

```bash
# Install Node dependencies
npm install

# Install Python dependencies
npm run engine:install

# Start development
npm run dev
```

This starts:
- Python engine on http://localhost:8765
- Electron app with hot reload

## Architecture

```
/app          # Electron + React + TypeScript frontend
/engine       # Python FastAPI backend for audio analysis
/docs         # Documentation and specs
```

## Core Concepts

### Project Structure
- **Track**: Original audio file with metadata
- **Beat Grid**: Detected tempo, beats, bars, downbeats
- **Sections**: Detected song structure (intro, verse, chorus)
- **EDL**: Edit Decision List - non-destructive edit instructions
- **Version**: Snapshot of EDL state for undo/redo

### Local-First Privacy

- All audio processing happens locally
- No audio uploaded to cloud services
- LLM commands processed with local context only
- Easy cache deletion for privacy

## License

Private - All rights reserved
