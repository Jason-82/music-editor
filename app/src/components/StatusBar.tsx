import { useStore } from '../hooks/useStore'

export default function StatusBar() {
  const { project, engineConnected, isLoading } = useStore()

  return (
    <div className="status-bar">
      <div className="status-item">
        <div className={`status-dot ${engineConnected ? '' : 'error'}`} />
        <span>{engineConnected ? 'Engine connected' : 'Engine disconnected'}</span>
      </div>

      <div style={{ display: 'flex', gap: '16px' }}>
        {isLoading && (
          <span style={{ color: 'var(--accent)' }}>Processing...</span>
        )}

        {project && (
          <>
            <span>{project.track?.sample_rate} Hz</span>
            <span>{project.track?.channels === 2 ? 'Stereo' : 'Mono'}</span>
          </>
        )}

        <span>Local-first: Your audio stays on your computer</span>
      </div>
    </div>
  )
}
