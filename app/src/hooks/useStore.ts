import { create } from 'zustand'
import type {
  Project,
  Track,
  WaveformPeaks,
  BeatGrid,
  Section,
  RepeatedRegion,
  EDL,
  EditCandidate
} from '../types'

interface AppStore {
  // Project state
  project: Project | null
  isLoading: boolean
  error: string | null

  // Playback state
  isPlaying: boolean
  currentTime: number
  selectedRegion: [number, number] | null

  // Engine state
  engineConnected: boolean

  // Edit candidates
  candidates: EditCandidate[]
  selectedCandidateId: string | null

  // Actions
  setProject: (project: Project | null) => void
  updateProject: (updates: Partial<Project>) => void
  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void
  setPlaying: (playing: boolean) => void
  setCurrentTime: (time: number) => void
  setSelectedRegion: (region: [number, number] | null) => void
  setEngineConnected: (connected: boolean) => void
  setCandidates: (candidates: EditCandidate[]) => void
  setSelectedCandidateId: (id: string | null) => void

  // Complex actions
  loadTrack: (filePath: string, track: Track, waveform: WaveformPeaks) => void
  setBeatGrid: (beatGrid: BeatGrid) => void
  setSections: (sections: Section[], repeatedRegions: RepeatedRegion[]) => void
  setEDL: (edl: EDL) => void
}

export const useStore = create<AppStore>((set, get) => ({
  // Initial state
  project: null,
  isLoading: false,
  error: null,
  isPlaying: false,
  currentTime: 0,
  selectedRegion: null,
  engineConnected: false,
  candidates: [],
  selectedCandidateId: null,

  // Basic setters
  setProject: (project) => set({ project }),
  updateProject: (updates) =>
    set((state) => ({
      project: state.project ? { ...state.project, ...updates } : null
    })),
  setLoading: (isLoading) => set({ isLoading }),
  setError: (error) => set({ error }),
  setPlaying: (isPlaying) => set({ isPlaying }),
  setCurrentTime: (currentTime) => set({ currentTime }),
  setSelectedRegion: (selectedRegion) => set({ selectedRegion }),
  setEngineConnected: (engineConnected) => set({ engineConnected }),
  setCandidates: (candidates) => set({ candidates }),
  setSelectedCandidateId: (selectedCandidateId) => set({ selectedCandidateId }),

  // Complex actions
  loadTrack: (filePath, track, waveform) => {
    const projectId = `project_${Date.now()}`
    set({
      project: {
        id: projectId,
        name: track.filename,
        filePath,
        track,
        waveform,
        sections: [],
        repeatedRegions: [],
        candidates: []
      },
      candidates: [],
      selectedCandidateId: null,
      currentTime: 0,
      selectedRegion: null,
      error: null
    })
  },

  setBeatGrid: (beatGrid) => {
    const { project } = get()
    if (project) {
      set({
        project: { ...project, beatGrid }
      })
    }
  },

  setSections: (sections, repeatedRegions) => {
    const { project } = get()
    if (project) {
      set({
        project: { ...project, sections, repeatedRegions }
      })
    }
  },

  setEDL: (edl) => {
    const { project } = get()
    if (project) {
      set({
        project: { ...project, edl }
      })
    }
  }
}))
