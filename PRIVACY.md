# Privacy Policy - Dance Audio Engineer

**Last updated: January 2026**

## Our Commitment

Dance Audio Engineer is designed with privacy as a core principle. Your audio files and creative work stay on your computer.

## Local-First Architecture

### What stays local:
- **Your audio files** - Never uploaded to any server
- **Analysis data** - Beat grids, structure detection, waveforms computed locally
- **Edit history** - All versions stored locally in SQLite
- **Project files** - Saved to your chosen locations

### What we don't collect:
- No audio content
- No usage telemetry (by default)
- No personal information
- No account required

## Technical Details

### Processing
All audio processing happens on your computer using:
- Python audio libraries (librosa, soundfile)
- Local FFmpeg installation
- No cloud APIs for audio analysis

### LLM Commands
When you use voice/text commands:
- Commands are processed locally first (rule-based parsing)
- If an LLM API is configured (optional), only the text command is sent, never audio
- You control whether any external API is used

### Cache Files
The app creates cache files to speed up repeated analysis:
- Location: `~/.dance-audio-engineer/cache/`
- Contains: Waveform data, beat grids, feature embeddings
- You can delete these anytime via Settings > Clear Cache

## Data Deletion

To completely remove all app data:

1. **Uninstall the application**
2. **Delete cache folder:**
   - macOS: `~/Library/Application Support/dance-audio-engineer/`
   - Windows: `%APPDATA%\dance-audio-engineer\`
   - Linux: `~/.config/dance-audio-engineer/`

3. **Delete any project files** you created

## Your Rights

Since we don't collect data, there's nothing to request or delete from our servers. Your data is entirely under your control.

## Future Features

If we add optional cloud features (e.g., cloud backup, sharing):
- They will be **opt-in only**
- Clear consent will be required
- This policy will be updated

## Contact

Questions about privacy? Open an issue on our GitHub repository.

---

*This app is designed for dance teachers who need to edit music for performances. We respect that your song selections and choreography timings may be confidential or copyrighted material you're working with legally.*
