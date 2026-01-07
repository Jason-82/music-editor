import { useStore } from '../hooks/useStore'
import Timeline from './Timeline'
import Transport from './Transport'
import CommandPanel from './CommandPanel'
import SectionsList from './SectionsList'
import CandidatesPanel from './CandidatesPanel'

export default function Editor() {
  const { project } = useStore()

  if (!project) return null

  return (
    <>
      <div className="editor-panel">
        <div className="timeline-container">
          <Timeline />
        </div>
        <Transport />
      </div>

      <aside className="sidebar">
        <CommandPanel />
        <CandidatesPanel />
        <SectionsList />
      </aside>
    </>
  )
}
