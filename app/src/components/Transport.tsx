import { useEffect, useRef, useState } from 'react'
import { useStore } from '../hooks/useStore'

export default function Transport() {
  const { project, isPlaying, currentTime, setPlaying, setCurrentTime } = useStore()
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const animationRef = useRef<number | null>(null)

  // Create audio element
  useEffect(() => {
    if (!project?.filePath) return

    const audio = new Audio(`file://${project.filePath}`)
    audioRef.current = audio

    audio.addEventListener('ended', () => {
      setPlaying(false)
      setCurrentTime(0)
    })

    return () => {
      audio.pause()
      audio.src = ''
    }
  }, [project?.filePath])

  // Sync playback
  useEffect(() => {
    const audio = audioRef.current
    if (!audio) return

    if (isPlaying) {
      audio.currentTime = currentTime
      audio.play()

      const updateTime = () => {
        setCurrentTime(audio.currentTime)
        animationRef.current = requestAnimationFrame(updateTime)
      }
      animationRef.current = requestAnimationFrame(updateTime)
    } else {
      audio.pause()
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current)
      }
    }

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current)
      }
    }
  }, [isPlaying])

  // Sync seek
  useEffect(() => {
    const audio = audioRef.current
    if (!audio || isPlaying) return

    audio.currentTime = currentTime
  }, [currentTime])

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = Math.floor(seconds % 60)
    const ms = Math.floor((seconds % 1) * 10)
    return `${mins}:${secs.toString().padStart(2, '0')}.${ms}`
  }

  const handlePlayPause = () => {
    setPlaying(!isPlaying)
  }

  const handleStop = () => {
    setPlaying(false)
    setCurrentTime(0)
  }

  const handleSkipBack = () => {
    const newTime = Math.max(0, currentTime - 5)
    setCurrentTime(newTime)
  }

  const handleSkipForward = () => {
    const duration = project?.track?.duration || 0
    const newTime = Math.min(duration, currentTime + 5)
    setCurrentTime(newTime)
  }

  if (!project) return null

  return (
    <div className="transport-controls">
      <button
        className="btn btn-secondary transport-btn"
        onClick={handleSkipBack}
        title="Skip back 5s"
      >
        ⏮
      </button>

      <button
        className="btn btn-primary transport-btn"
        onClick={handlePlayPause}
        title={isPlaying ? 'Pause' : 'Play'}
        style={{ width: '48px', height: '48px' }}
      >
        {isPlaying ? '⏸' : '▶'}
      </button>

      <button
        className="btn btn-secondary transport-btn"
        onClick={handleStop}
        title="Stop"
      >
        ⏹
      </button>

      <button
        className="btn btn-secondary transport-btn"
        onClick={handleSkipForward}
        title="Skip forward 5s"
      >
        ⏭
      </button>

      <div className="time-display">
        {formatTime(currentTime)}
      </div>

      <div style={{
        marginLeft: 'auto',
        fontSize: '13px',
        color: 'var(--text-secondary)'
      }}>
        / {formatTime(project.track?.duration || 0)}
      </div>

      {project.edl && (
        <div style={{
          marginLeft: '16px',
          padding: '4px 12px',
          background: 'var(--bg-tertiary)',
          borderRadius: '4px',
          fontSize: '13px'
        }}>
          Edit: {(project.edl.clips.reduce((acc, c) => acc + (c.source_end - c.source_start), 0)).toFixed(1)}s
        </div>
      )}
    </div>
  )
}
