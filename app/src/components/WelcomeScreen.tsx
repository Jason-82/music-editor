interface WelcomeScreenProps {
  onOpenFile: () => void
}

export default function WelcomeScreen({ onOpenFile }: WelcomeScreenProps) {
  return (
    <div className="welcome-screen">
      <div>
        <h1 className="welcome-title">Dance Audio Engineer</h1>
        <p className="welcome-subtitle">
          Create perfect performance cuts by talking to your AI audio engineer.
          Beat-perfect edits, non-destructive workflow, version history.
        </p>
      </div>

      <button className="btn btn-primary" onClick={onOpenFile} style={{ fontSize: '16px', padding: '12px 24px' }}>
        Open Audio File
      </button>

      <div style={{ color: 'var(--text-secondary)', fontSize: '13px', maxWidth: '400px' }}>
        <p style={{ marginBottom: '8px' }}>Supported formats: MP3, WAV, M4A, FLAC, OGG</p>
        <p>
          Try commands like: "Make a 60-second cut with an 8-count intro" or
          "Shorten the intro loop to 4 bars"
        </p>
      </div>

      <div style={{
        marginTop: '40px',
        padding: '16px',
        background: 'var(--bg-secondary)',
        borderRadius: '8px',
        fontSize: '13px',
        color: 'var(--text-secondary)'
      }}>
        <strong style={{ color: 'var(--text-primary)' }}>Local-First Privacy</strong>
        <p style={{ marginTop: '8px' }}>
          Your audio stays on your computer. All processing happens locally.
        </p>
      </div>
    </div>
  )
}
