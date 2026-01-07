import { useStore } from '../hooks/useStore'
import { renderFinal } from '../services/api'

interface HeaderProps {
  onOpenFile: () => void
}

export default function Header({ onOpenFile }: HeaderProps) {
  const { project, setLoading, setError } = useStore()

  const handleExport = async () => {
    if (!project || !window.electronAPI) return

    const defaultName = project.name.replace(/\.[^/.]+$/, '') + '_edit.wav'
    const outputPath = await window.electronAPI.saveFile(defaultName)

    if (!outputPath) return

    setLoading(true)
    try {
      const format = outputPath.endsWith('.mp3') ? 'mp3' : 'wav'
      await renderFinal(project.id, project.filePath, outputPath, { format })
      alert(`Exported to: ${outputPath}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Export failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <header className="app-header">
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        <h1 style={{ fontSize: '16px', fontWeight: 600 }}>
          Dance Audio Engineer
        </h1>
        {project && (
          <span style={{ color: 'var(--text-secondary)', fontSize: '14px' }}>
            {project.name}
          </span>
        )}
      </div>

      <div style={{ display: 'flex', gap: '8px' }}>
        <button className="btn btn-secondary" onClick={onOpenFile}>
          Open
        </button>
        {project && (
          <button className="btn btn-primary" onClick={handleExport}>
            Export
          </button>
        )}
      </div>
    </header>
  )
}
