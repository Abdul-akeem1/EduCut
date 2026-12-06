import { useEffect, useRef, useState } from 'react'
import { ReportStep } from '@/features/report/ReportStep'
import { EMPTY_DRAFT } from '@/features/requirements/form'
import { RequirementsStep } from '@/features/requirements/RequirementsStep'
import { useAnalysis } from '@/features/video/useAnalysis'
import { VideoStep } from '@/features/video/VideoStep'
import { useLocalFile } from '@/hooks/useLocalFile'
import { getHealth } from '@/lib/api'
import type { Requirements } from '@/types/analysis'

// Caption review (M4) becomes a step between Video and Report when it is built
const STEPS = [
  { id: 'requirements', name: 'Requirements' },
  { id: 'video', name: 'Video' },
  { id: 'report', name: 'Report' },
] as const

type Step = (typeof STEPS)[number]['id']

export default function App() {
  const [backend, setBackend] = useState('checking…')
  const [step, setStep] = useState<Step>('requirements')
  const [draft, setDraft] = useState(EMPTY_DRAFT)
  const [requirements, setRequirements] = useState<Requirements | null>(null)
  const { file, previewUrl, choose } = useLocalFile()
  const analysis = useAnalysis()
  const heading = useRef<HTMLHeadingElement>(null)
  const moved = useRef(false)

  useEffect(() => {
    getHealth()
      .then((h) => setBackend(h.status))
      .catch(() => setBackend('not running'))
  }, [])

  // After moving step, put focus on the new heading so screen readers announce it
  useEffect(() => {
    if (moved.current) heading.current?.focus()
    moved.current = false
  }, [step])

  function goTo(next: Step) {
    moved.current = true
    setStep(next)
  }

  const running = analysis.state.status === 'running'
  const done = analysis.state.status === 'done' ? analysis.state : null
  const reachable: Record<Step, boolean> = {
    requirements: true,
    video: requirements !== null,
    report: done !== null,
  }

  function continueWith(next: Requirements) {
    // A report for different requirements would be misleading
    if (JSON.stringify(next) !== JSON.stringify(requirements)) analysis.reset()
    setRequirements(next)
    goTo('video')
  }

  function chooseFile(next: File) {
    choose(next)
    analysis.reset()
  }

  async function check() {
    if (!file || !requirements) return
    if (await analysis.start(file, requirements)) goTo('report')
  }

  function checkAnother() {
    choose(null)
    analysis.reset()
    goTo('video')
  }

  const current = STEPS.find((s) => s.id === step)!

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="flex items-center justify-between border-b px-6 py-3 print:hidden">
        <span className="text-lg font-semibold">EduCut</span>
        <span className="text-sm text-muted-foreground">Backend: {backend}</span>
      </header>

      <nav aria-label="Progress" className="px-6 py-4 print:hidden">
        <ol className="flex flex-wrap gap-2">
          {STEPS.map(({ id, name }, i) => (
            <li key={id}>
              <button
                type="button"
                onClick={() => goTo(id)}
                disabled={!reachable[id] || running}
                aria-current={id === step ? 'step' : undefined}
                className={`rounded-md border px-3 py-1.5 text-sm focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50 ${
                  id === step ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'
                }`}
              >
                {i + 1}. {name}
              </button>
            </li>
          ))}
        </ol>
      </nav>

      <main className="px-6 py-4 print:p-0">
        <h1 ref={heading} tabIndex={-1} className="mb-4 text-2xl font-semibold outline-none">
          {step === 'report' && <span className="hidden print:inline">EduCut </span>}
          {current.name}
        </h1>

        {step === 'requirements' && (
          <RequirementsStep draft={draft} onChange={setDraft} onContinue={continueWith} />
        )}

        {step === 'video' && requirements && (
          <VideoStep
            requirements={requirements}
            file={file}
            previewUrl={previewUrl}
            analysis={analysis.state}
            onFileChange={chooseFile}
            onCheck={check}
            onCancel={analysis.cancel}
            onViewReport={() => goTo('report')}
            onChangeRequirements={() => goTo('requirements')}
          />
        )}

        {step === 'report' && done && file && requirements && (
          <ReportStep
            result={done.result}
            finishedAt={done.finishedAt}
            file={file}
            previewUrl={previewUrl}
            requirements={requirements}
            onCheckAnother={checkAnother}
            onChangeRequirements={() => goTo('requirements')}
          />
        )}
      </main>
    </div>
  )
}
