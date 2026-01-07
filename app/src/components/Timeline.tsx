import { useEffect, useRef, useState } from 'react'
import { useStore } from '../hooks/useStore'

export default function Timeline() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const containerRef = useRef<HTMLDivElement>(null)
  const { project, currentTime, setCurrentTime, selectedRegion, setSelectedRegion } = useStore()
  const [isDragging, setIsDragging] = useState(false)

  // Draw waveform and grid
  useEffect(() => {
    const canvas = canvasRef.current
    const container = containerRef.current
    if (!canvas || !container || !project?.waveform) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // Set canvas size
    const rect = container.getBoundingClientRect()
    canvas.width = rect.width
    canvas.height = rect.height

    const { peaks_positive, peaks_negative, duration } = project.waveform
    const width = canvas.width
    const height = canvas.height
    const centerY = height / 2

    // Clear
    ctx.fillStyle = 'var(--waveform-bg)'
    ctx.fillStyle = '#0f3460'
    ctx.fillRect(0, 0, width, height)

    // Draw beat grid
    if (project.beatGrid) {
      const pxPerSecond = width / duration

      // Draw bar lines
      ctx.strokeStyle = 'rgba(233, 69, 96, 0.4)'
      ctx.lineWidth = 1
      project.beatGrid.downbeats.forEach((time) => {
        const x = time * pxPerSecond
        ctx.beginPath()
        ctx.moveTo(x, 0)
        ctx.lineTo(x, height)
        ctx.stroke()
      })

      // Draw beat lines (lighter)
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.15)'
      project.beatGrid.beats.forEach((time) => {
        if (!project.beatGrid?.downbeats.includes(time)) {
          const x = time * pxPerSecond
          ctx.beginPath()
          ctx.moveTo(x, 0)
          ctx.lineTo(x, height)
          ctx.stroke()
        }
      })
    }

    // Draw sections
    if (project.sections.length > 0) {
      const pxPerSecond = width / duration
      const colors = ['#e9456033', '#4ade8033', '#fbbf2433', '#60a5fa33']

      project.sections.forEach((section, i) => {
        const x = section.start_time * pxPerSecond
        const w = (section.end_time - section.start_time) * pxPerSecond
        ctx.fillStyle = colors[i % colors.length]
        ctx.fillRect(x, 0, w, height)

        // Section label
        ctx.fillStyle = '#ffffff88'
        ctx.font = '11px sans-serif'
        ctx.fillText(section.label, x + 4, 14)
      })
    }

    // Draw waveform
    const samplesPerPixel = peaks_positive.length / width
    ctx.fillStyle = '#e94560'

    for (let x = 0; x < width; x++) {
      const sampleIndex = Math.floor(x * samplesPerPixel)
      const posVal = peaks_positive[sampleIndex] || 0
      const negVal = peaks_negative[sampleIndex] || 0

      const topY = centerY - posVal * centerY * 0.9
      const bottomY = centerY - negVal * centerY * 0.9
      const barHeight = bottomY - topY

      ctx.fillRect(x, topY, 1, barHeight)
    }

    // Draw playhead
    const playheadX = (currentTime / duration) * width
    ctx.strokeStyle = '#ffffff'
    ctx.lineWidth = 2
    ctx.beginPath()
    ctx.moveTo(playheadX, 0)
    ctx.lineTo(playheadX, height)
    ctx.stroke()

    // Draw selected region
    if (selectedRegion) {
      const startX = (selectedRegion[0] / duration) * width
      const endX = (selectedRegion[1] / duration) * width
      ctx.fillStyle = 'rgba(255, 255, 255, 0.2)'
      ctx.fillRect(startX, 0, endX - startX, height)
    }

  }, [project, currentTime, selectedRegion])

  // Handle click to seek
  const handleMouseDown = (e: React.MouseEvent) => {
    if (!project?.waveform || !containerRef.current) return

    const rect = containerRef.current.getBoundingClientRect()
    const x = e.clientX - rect.left
    const time = (x / rect.width) * project.waveform.duration

    setCurrentTime(time)
    setIsDragging(true)
  }

  const handleMouseMove = (e: React.MouseEvent) => {
    if (!isDragging || !project?.waveform || !containerRef.current) return

    const rect = containerRef.current.getBoundingClientRect()
    const x = Math.max(0, Math.min(e.clientX - rect.left, rect.width))
    const time = (x / rect.width) * project.waveform.duration

    setCurrentTime(time)
  }

  const handleMouseUp = () => {
    setIsDragging(false)
  }

  // Time ruler labels
  const renderTimeRuler = () => {
    if (!project?.waveform) return null

    const duration = project.waveform.duration
    const markers: JSX.Element[] = []
    const interval = duration > 120 ? 30 : duration > 60 ? 10 : 5

    for (let t = 0; t <= duration; t += interval) {
      const pct = (t / duration) * 100
      const mins = Math.floor(t / 60)
      const secs = Math.floor(t % 60)
      markers.push(
        <span
          key={t}
          style={{
            position: 'absolute',
            left: `${pct}%`,
            transform: 'translateX(-50%)',
            fontSize: '10px',
            color: 'var(--text-secondary)'
          }}
        >
          {mins}:{secs.toString().padStart(2, '0')}
        </span>
      )
    }

    return (
      <div style={{ position: 'relative', height: '20px', marginBottom: '4px' }}>
        {markers}
      </div>
    )
  }

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {renderTimeRuler()}
      <div
        ref={containerRef}
        className="waveform-container"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        style={{ cursor: 'crosshair' }}
      >
        <canvas
          ref={canvasRef}
          style={{ width: '100%', height: '100%' }}
        />
      </div>

      {/* Info bar */}
      <div style={{
        display: 'flex',
        gap: '16px',
        marginTop: '8px',
        fontSize: '12px',
        color: 'var(--text-secondary)'
      }}>
        {project?.beatGrid && (
          <>
            <span>
              {project.beatGrid.tempo.toFixed(1)} BPM
              {project.beatGrid.tempo_confidence < 0.8 && ' (low confidence)'}
            </span>
            <span>{project.beatGrid.bars.length} bars</span>
          </>
        )}
        {project?.track && (
          <span>{project.track.duration.toFixed(1)}s</span>
        )}
      </div>
    </div>
  )
}
