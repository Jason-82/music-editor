// Track and analysis types
export interface Track {
  id: string
  path: string
  filename: string
  sample_rate: number
  duration: number
  channels: number
  file_hash: string
}

export interface WaveformPeaks {
  peaks_positive: number[]
  peaks_negative: number[]
  samples_per_peak: number
  sample_rate: number
  duration: number
}

export interface BeatGrid {
  tempo: number
  tempo_confidence: number
  beats: number[]
  downbeats: number[]
  bars: [number, number][]
  time_signature: [number, number]
  manual_tempo?: number
  manual_offset?: number
}

export interface Section {
  id: string
  label: string
  section_type: string
  start_time: number
  end_time: number
  start_bar: number
  end_bar: number
  confidence: number
  is_repeat: boolean
  repeat_of?: string
}

export interface RepeatedRegion {
  type: string
  start_bar: number
  end_bar: number
  loop_length?: number
  num_repetitions?: number
  confidence: number
}

export interface MotifOccurrence {
  time: number
  end_time: number
  bar_index: number
  beat_position: number
  score: number
}

export interface MotifCluster {
  id: string
  label?: string
  occurrences: MotifOccurrence[]
  confidence: number
  reference_start: number
  reference_end: number
}

// EDL types
export interface Fade {
  type: 'in' | 'out'
  duration: number
  curve: string
}

export interface Clip {
  id: string
  source_start: number
  source_end: number
  timeline_start: number
  fade_in?: Fade
  fade_out?: Fade
  gain: number
  time_stretch: number
  snap_mode: string
  source_bar_start?: number
  source_bar_end?: number
}

export interface EDL {
  id: string
  track_id: string
  clips: Clip[]
  transitions: any[]
  target_duration?: number
  normalize: boolean
  target_loudness: number
  count_in_bars: number
  count_in_style: string
}

export interface EditCandidate {
  id: string
  label: string
  description: string
  edl: EDL
  preview_path?: string
  score: number
}

// Command types
export interface EditAction {
  action_type: string
  params: Record<string, any>
  snap: string
  confidence: number
  reasoning?: string
}

export interface EditPlan {
  id: string
  user_command: string
  intent_summary: string
  actions: EditAction[]
  needs_confirmation: boolean
  confirmation_options?: any[]
  clarification_question?: string
  confidence: number
}

export interface CommandResponse {
  success: boolean
  edit_plan?: EditPlan
  error?: string
  preview_paths?: string[]
  changes_summary?: string
}

// Project types
export interface Project {
  id: string
  name: string
  filePath: string
  track?: Track
  waveform?: WaveformPeaks
  beatGrid?: BeatGrid
  sections: Section[]
  repeatedRegions: RepeatedRegion[]
  edl?: EDL
  candidates: EditCandidate[]
}

// App state
export interface AppState {
  project: Project | null
  isLoading: boolean
  error: string | null
  isPlaying: boolean
  currentTime: number
  selectedRegion: [number, number] | null
  engineConnected: boolean
}
