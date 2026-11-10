import { useEffect, useState } from 'react'
import { getHealth } from '@/lib/api'

// Placeholder shell for the four-step flow. Each step gets built out in src/features/<step>/.
const STEPS = ['Requirements', 'Video', 'Review', 'Report'] as const

export default function App() {
  const [step, setStep] = useState(0)
  const [backend, setBackend] = useState('checking…')

  useEffect(() => {
    getHealth()
      .then((h) => setBackend(h.status))
      .catch(() => setBackend('not running'))
  }, [])

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="flex items-center justify-between border-b px-6 py-3">
        <span className="text-lg font-semibold">EduCut</span>
        <span className="text-sm text-muted-foreground">Backend: {backend}</span>
      </header>

      <nav aria-label="Progress" className="px-6 py-4">
        <ol className="flex flex-wrap gap-2">
          {STEPS.map((name, i) => (
            <li key={name}>
              <button
                type="button"
                onClick={() => setStep(i)}
                aria-current={i === step ? 'step' : undefined}
                className={`rounded-md border px-3 py-1.5 text-sm ${
                  i === step ? 'bg-primary text-primary-foreground' : 'hover:bg-muted'
                }`}
              >
                {i + 1}. {name}
              </button>
            </li>
          ))}
        </ol>
      </nav>

      <main className="px-6 py-4">
        <h1 className="text-2xl font-semibold">{STEPS[step]}</h1>
        <p className="mt-2 text-muted-foreground">This step is not built yet.</p>
      </main>
    </div>
  )
}
