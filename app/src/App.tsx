import { useEffect, useState } from 'react'
import { useStore } from './hooks/useStore'
import { initializeApi, checkHealth, analyzeTrack, getBeatGrid, getStructure } from './services/api'
import Header from './components/Header'
import WelcomeScreen from './components/WelcomeScreen'
import Editor from './components/Editor'
import StatusBar from './components/StatusBar'

export default function App() {
  const { project, isLoading, error, setLoading, setError, setEngineConnected, loadTrack, setBeatGrid, setSections } = useStore()
  const [initializing, setInitializing] = useState(true)

  // Initialize app
  useEffect(() => {
    const init = async () => {
      await initializeApi()

      // Check engine health
      const connected = await checkHealth()
      setEngineConnected(connected)

      if (!connected) {
        console.log('Engine not connected, will retry...')
        // Retry a few times
        for (let i = 0; i < 5; i++) {
          await new Promise(r => setTimeout(r, 2000))
          const retry = await checkHealth()
          if (retry) {
            setEngineConnected(true)
            break
          }
        }
      }

      setInitializing(false)
    }

    init()
  }, [])

  // Handle file open
  const handleOpenFile = async () => {
    if (!window.electronAPI) {
      // Web fallback - would use file input
      console.log('No Electron API available')
      return
    }

    const filePath = await window.electronAPI.openFile()
    if (!filePath) return

    setLoading(true)
    setError(null)

    try {
      // Analyze track
      const { track, waveform } = await analyzeTrack(filePath)
      loadTrack(filePath, track, waveform)

      // Get beat grid
      const beatGrid = await getBeatGrid(filePath)
      setBeatGrid(beatGrid)

      // Get structure
      const { sections, repeated_regions } = await getStructure(filePath, track.id)
      setSections(sections, repeated_regions)

    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load track')
    } finally {
      setLoading(false)
    }
  }

  if (initializing) {
    return (
      <div className="app-container">
        <div className="loading">
          <div className="spinner" />
          <span>Starting Dance Audio Engineer...</span>
        </div>
      </div>
    )
  }

  return (
    <div className="app-container">
      <Header onOpenFile={handleOpenFile} />

      <main className="app-main">
        {isLoading ? (
          <div className="loading">
            <div className="spinner" />
            <span>Analyzing track...</span>
          </div>
        ) : project ? (
          <Editor />
        ) : (
          <WelcomeScreen onOpenFile={handleOpenFile} />
        )}
      </main>

      {error && (
        <div style={{
          padding: '12px 20px',
          background: 'var(--error)',
          color: 'white',
          fontSize: '14px'
        }}>
          {error}
        </div>
      )}

      <StatusBar />
    </div>
  )
}
