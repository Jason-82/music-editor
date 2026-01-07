import type {
  Track,
  WaveformPeaks,
  BeatGrid,
  Section,
  RepeatedRegion,
  MotifOccurrence,
  MotifCluster,
  EDL,
  CommandResponse
} from '../types'

let ENGINE_URL = 'http://localhost:8765'

// Initialize engine URL from Electron
export async function initializeApi(): Promise<void> {
  if (window.electronAPI) {
    ENGINE_URL = await window.electronAPI.getEngineUrl()
  }
}

// Health check
export async function checkHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${ENGINE_URL}/health`)
    return response.ok
  } catch {
    return false
  }
}

// Analyze track
export async function analyzeTrack(filePath: string): Promise<{
  track: Track
  waveform: WaveformPeaks
}> {
  const response = await fetch(`${ENGINE_URL}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ file_path: filePath })
  })

  if (!response.ok) {
    throw new Error(`Analysis failed: ${response.statusText}`)
  }

  return response.json()
}

// Get beat grid
export async function getBeatGrid(
  filePath: string,
  options?: {
    manualTempo?: number
    manualOffset?: number
    timeSignature?: [number, number]
  }
): Promise<BeatGrid> {
  const response = await fetch(`${ENGINE_URL}/beatgrid`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      file_path: filePath,
      manual_tempo: options?.manualTempo,
      manual_offset: options?.manualOffset,
      time_signature: options?.timeSignature ?? [4, 4]
    })
  })

  if (!response.ok) {
    throw new Error(`Beat grid detection failed: ${response.statusText}`)
  }

  const data = await response.json()
  return data.beat_grid
}

// Get structure
export async function getStructure(
  filePath: string,
  trackId?: string
): Promise<{
  sections: Section[]
  repeated_regions: RepeatedRegion[]
}> {
  const response = await fetch(`${ENGINE_URL}/structure`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      file_path: filePath,
      track_id: trackId
    })
  })

  if (!response.ok) {
    throw new Error(`Structure detection failed: ${response.statusText}`)
  }

  return response.json()
}

// Search motif
export async function searchMotif(
  filePath: string,
  snippetStart: number,
  snippetEnd: number,
  trackId?: string
): Promise<{
  occurrences: MotifOccurrence[]
  clusters: MotifCluster[]
}> {
  const response = await fetch(`${ENGINE_URL}/motif/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      file_path: filePath,
      snippet_start: snippetStart,
      snippet_end: snippetEnd,
      track_id: trackId
    })
  })

  if (!response.ok) {
    throw new Error(`Motif search failed: ${response.statusText}`)
  }

  return response.json()
}

// Process command
export async function processCommand(
  command: string,
  projectId: string,
  filePath: string
): Promise<CommandResponse> {
  const response = await fetch(`${ENGINE_URL}/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      command,
      project_id: projectId,
      file_path: filePath
    })
  })

  if (!response.ok) {
    throw new Error(`Command processing failed: ${response.statusText}`)
  }

  return response.json()
}

// Apply edit
export async function applyEdit(
  projectId: string,
  candidateId: string,
  edl: EDL
): Promise<{ success: boolean; duration: number }> {
  const response = await fetch(`${ENGINE_URL}/edl/apply`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_id: projectId,
      candidate_id: candidateId,
      edl
    })
  })

  if (!response.ok) {
    throw new Error(`Apply edit failed: ${response.statusText}`)
  }

  return response.json()
}

// Get EDL
export async function getEDL(projectId: string): Promise<EDL> {
  const response = await fetch(`${ENGINE_URL}/edl/${projectId}`)

  if (!response.ok) {
    throw new Error(`Get EDL failed: ${response.statusText}`)
  }

  return response.json()
}

// Render preview
export async function renderPreview(
  projectId: string,
  filePath: string,
  startTime: number = 0,
  duration: number = 10
): Promise<Blob> {
  const response = await fetch(`${ENGINE_URL}/render/preview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_id: projectId,
      file_path: filePath,
      start_time: startTime,
      duration
    })
  })

  if (!response.ok) {
    throw new Error(`Render preview failed: ${response.statusText}`)
  }

  return response.blob()
}

// Render final
export async function renderFinal(
  projectId: string,
  filePath: string,
  outputPath: string,
  options?: {
    format?: 'wav' | 'mp3'
    sampleRate?: number
    bitrate?: number
    normalize?: boolean
  }
): Promise<{ success: boolean; output_path: string }> {
  const response = await fetch(`${ENGINE_URL}/render/final`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_id: projectId,
      file_path: filePath,
      output_path: outputPath,
      format: options?.format ?? 'wav',
      sample_rate: options?.sampleRate ?? 44100,
      bitrate: options?.bitrate ?? 320,
      normalize: options?.normalize ?? true
    })
  })

  if (!response.ok) {
    throw new Error(`Render failed: ${response.statusText}`)
  }

  return response.json()
}
