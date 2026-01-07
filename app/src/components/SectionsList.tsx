import { useStore } from '../hooks/useStore'

export default function SectionsList() {
  const { project, setCurrentTime } = useStore()

  if (!project?.sections.length && !project?.repeatedRegions.length) {
    return null
  }

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  const sectionColors: Record<string, string> = {
    intro: '#e94560',
    verse: '#4ade80',
    chorus: '#fbbf24',
    bridge: '#60a5fa',
    outro: '#a78bfa',
    unknown: '#6b7280'
  }

  return (
    <div className="sections-list">
      <div style={{ marginBottom: '12px', fontSize: '13px', fontWeight: 600 }}>
        Structure
      </div>

      {/* Repeated regions */}
      {project.repeatedRegions.map((region, i) => (
        <div
          key={`repeat-${i}`}
          style={{
            padding: '8px',
            marginBottom: '8px',
            background: 'var(--bg-primary)',
            borderRadius: '6px',
            fontSize: '12px'
          }}
        >
          <div style={{ color: 'var(--warning)', marginBottom: '4px' }}>
            {region.type === 'intro_loop' ? '🔄 Intro Loop' : '🔄 Repeat'}
          </div>
          {region.type === 'intro_loop' && (
            <div style={{ color: 'var(--text-secondary)' }}>
              {region.loop_length} bars × {region.num_repetitions} times
              <span style={{ marginLeft: '8px' }}>
                ({Math.round((region.confidence || 0) * 100)}% confident)
              </span>
            </div>
          )}
        </div>
      ))}

      {/* Sections */}
      {project.sections.map((section) => (
        <div
          key={section.id}
          className="section-item"
          onClick={() => setCurrentTime(section.start_time)}
        >
          <div
            className="section-marker"
            style={{
              background: sectionColors[section.section_type] || sectionColors.unknown
            }}
          />
          <span className="section-name">{section.label}</span>
          <span className="section-time">
            {formatTime(section.start_time)}
          </span>
        </div>
      ))}

      {/* Beat grid info */}
      {project.beatGrid && (
        <div style={{
          marginTop: '16px',
          padding: '12px',
          background: 'var(--bg-primary)',
          borderRadius: '6px',
          fontSize: '12px'
        }}>
          <div style={{ fontWeight: 600, marginBottom: '8px' }}>Beat Grid</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '4px', color: 'var(--text-secondary)' }}>
            <span>Tempo:</span>
            <span>{project.beatGrid.tempo.toFixed(1)} BPM</span>
            <span>Confidence:</span>
            <span>{Math.round(project.beatGrid.tempo_confidence * 100)}%</span>
            <span>Bars:</span>
            <span>{project.beatGrid.bars.length}</span>
            <span>Time Sig:</span>
            <span>{project.beatGrid.time_signature[0]}/{project.beatGrid.time_signature[1]}</span>
          </div>
        </div>
      )}
    </div>
  )
}
