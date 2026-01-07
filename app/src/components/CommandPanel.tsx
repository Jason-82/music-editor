import { useState, useRef } from 'react'
import { useStore } from '../hooks/useStore'
import { processCommand, getEDL } from '../services/api'

export default function CommandPanel() {
  const { project, setError, setCandidates, setEDL, setLoading } = useStore()
  const [command, setCommand] = useState('')
  const [lastResult, setLastResult] = useState<string | null>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  const handleSubmit = async () => {
    if (!command.trim() || !project) return

    setLoading(true)
    setLastResult(null)

    try {
      const response = await processCommand(command, project.id, project.filePath)

      if (response.success) {
        setLastResult(response.changes_summary || 'Command processed')

        // Get updated EDL
        const edl = await getEDL(project.id)
        setEDL(edl)

        // Clear command
        setCommand('')
      } else {
        setError(response.error || 'Command failed')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Command failed')
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const exampleCommands = [
    'Make this 60 seconds',
    'Keep only first 4 bars of intro',
    '8-count intro',
    'Add 2-bar count-in with clicks',
    'End on a downbeat with fade out'
  ]

  return (
    <div className="command-panel">
      <div style={{ marginBottom: '12px', fontSize: '13px', fontWeight: 600 }}>
        Talk to your audio engineer
      </div>

      <textarea
        ref={inputRef}
        className="command-input"
        value={command}
        onChange={(e) => setCommand(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="e.g., Make a 60-second cut with an 8-count intro..."
        rows={3}
      />

      <div style={{ display: 'flex', gap: '8px', marginTop: '8px' }}>
        <button
          className="btn btn-primary"
          onClick={handleSubmit}
          disabled={!command.trim()}
          style={{ flex: 1 }}
        >
          Send
        </button>

        {/* Future: push-to-talk button */}
        <button
          className="btn btn-secondary"
          title="Voice input (coming soon)"
          disabled
        >
          🎤
        </button>
      </div>

      {lastResult && (
        <div style={{
          marginTop: '12px',
          padding: '8px 12px',
          background: 'var(--bg-primary)',
          borderRadius: '6px',
          fontSize: '13px',
          color: 'var(--success)'
        }}>
          ✓ {lastResult}
        </div>
      )}

      <div style={{ marginTop: '16px' }}>
        <div style={{ fontSize: '11px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
          Quick commands:
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
          {exampleCommands.map((cmd) => (
            <button
              key={cmd}
              className="btn btn-secondary"
              style={{ fontSize: '11px', padding: '4px 8px' }}
              onClick={() => setCommand(cmd)}
            >
              {cmd}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
