// The only place the frontend talks to the backend.
// Set VITE_USE_MOCK=true in .env.local to work on the UI without the Python server.

import type { AnalysisResult, Requirements } from '@/types/analysis'

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

export async function getHealth(): Promise<{ status: string }> {
  if (USE_MOCK) return { status: 'ok (mock)' }
  const res = await fetch('/api/health')
  if (!res.ok) throw new Error(`Backend unavailable (${res.status})`)
  return res.json()
}

export async function analyseVideo(
  video: File,
  requirements: Requirements,
  signal?: AbortSignal,
): Promise<AnalysisResult> {
  if (USE_MOCK) return mockAnalysis(signal)

  const form = new FormData()
  form.append('video', video)
  form.append('requirements', JSON.stringify(requirements))

  const res = await fetch('/api/analyse', { method: 'POST', body: form, signal })
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}))
    throw new Error(detail.detail ?? `Analysis failed (${res.status})`)
  }
  return res.json()
}

// --- Mock data: 4:12 video against a 5:00 limit ---------------------------

async function mockAnalysis(signal?: AbortSignal): Promise<AnalysisResult> {
  await new Promise<void>((resolve, reject) => {
    const t = setTimeout(resolve, 1200)
    signal?.addEventListener('abort', () => {
      clearTimeout(t)
      reject(new DOMException('Aborted', 'AbortError'))
    })
  })
  return {
    durationSeconds: 252,
    captions: [
      { start: 0, end: 4.2, text: 'Hi, my name is Alex and this is my project demo.' },
      { start: 4.2, end: 9.8, text: 'In this introduction I will outline the problem.' },
      { start: 41.0, end: 47.5, text: 'Um, so the method I used was a design science approach.' },
      { start: 120.3, end: 126.0, text: 'Here are the results from the ten sample videos.' },
      { start: 200.1, end: 205.4, text: 'Uh, the caption accuracy was within the target.' },
      { start: 240.0, end: 251.0, text: 'To conclude, the prototype met most requirements.' },
    ],
    checks: [
      {
        id: 'length',
        requirement: 'Maximum length 5:00',
        status: 'met',
        measured: '4:12 of 5:00 maximum',
        message: 'The video is within the length limit.',
      },
      {
        id: 'captions',
        requirement: 'Captions required',
        status: 'needs_review',
        measured: '6 caption segments generated',
        message: 'Automatic captions can contain errors. Please review them before submitting.',
      },
    ],
  }
}
