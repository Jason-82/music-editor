import { useStore } from '../hooks/useStore'
import { applyEdit, getEDL } from '../services/api'

export default function CandidatesPanel() {
  const {
    project,
    candidates,
    selectedCandidateId,
    setSelectedCandidateId,
    setEDL,
    setError,
    setLoading
  } = useStore()

  if (!candidates.length) {
    return (
      <div className="candidates-panel">
        <div style={{
          color: 'var(--text-secondary)',
          fontSize: '13px',
          textAlign: 'center',
          padding: '20px'
        }}>
          Enter a command above to see edit options
        </div>
      </div>
    )
  }

  const handleSelect = (candidateId: string) => {
    setSelectedCandidateId(candidateId)
  }

  const handleApply = async (candidateId: string) => {
    if (!project) return

    const candidate = candidates.find(c => c.id === candidateId)
    if (!candidate) return

    setLoading(true)
    try {
      await applyEdit(project.id, candidateId, candidate.edl)
      const edl = await getEDL(project.id)
      setEDL(edl)
      setSelectedCandidateId(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to apply edit')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="candidates-panel">
      <div style={{ marginBottom: '12px', fontSize: '13px', fontWeight: 600 }}>
        Edit Options
      </div>

      {candidates.map((candidate, index) => (
        <div
          key={candidate.id}
          className={`candidate-card ${selectedCandidateId === candidate.id ? 'selected' : ''}`}
          onClick={() => handleSelect(candidate.id)}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{
              width: '24px',
              height: '24px',
              borderRadius: '50%',
              background: 'var(--accent)',
              color: 'white',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '12px',
              fontWeight: 600
            }}>
              {String.fromCharCode(65 + index)}
            </span>
            <div className="candidate-label">{candidate.label}</div>
            <span style={{
              marginLeft: 'auto',
              fontSize: '11px',
              color: 'var(--text-secondary)'
            }}>
              {Math.round(candidate.score * 100)}%
            </span>
          </div>

          <div className="candidate-description">
            {candidate.description}
          </div>

          <div style={{ display: 'flex', gap: '8px', marginTop: '8px' }}>
            <button
              className="btn btn-secondary"
              style={{ flex: 1, fontSize: '12px', padding: '4px 8px' }}
              onClick={(e) => {
                e.stopPropagation()
                // Preview would play audio
                console.log('Preview:', candidate.id)
              }}
            >
              Preview
            </button>
            <button
              className="btn btn-primary"
              style={{ flex: 1, fontSize: '12px', padding: '4px 8px' }}
              onClick={(e) => {
                e.stopPropagation()
                handleApply(candidate.id)
              }}
            >
              Apply
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}
