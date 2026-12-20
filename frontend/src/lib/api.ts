// The only place the frontend talks to the backend.
// Set VITE_USE_MOCK=true in .env.local to work on the UI without the Python server.

import type { AnalysisResult, CaptionExport, CaptionFormat, CaptionSegment, Requirements } from '@/types/analysis'

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

const UNREACHABLE = 'Could not reach the EduCut backend. Check that it is running, then try again.'

export async function getHealth(): Promise<{ status: string }> {
  if (USE_MOCK) return { status: 'ok (mock)' }
  const res = await fetch('/api/health')
  if (!res.ok) throw new Error(`Backend unavailable (${res.status})`)
  return res.json()
}

/** Sends the video exactly as chosen. EduCut never changes the student's file. */
export async function analyseVideo(
  video: File,
  requirements: Requirements,
  signal?: AbortSignal,
): Promise<AnalysisResult> {
  if (USE_MOCK) return mockAnalysis(signal)

  const form = new FormData()
  form.append('video', video)
  form.append('requirements', JSON.stringify(requirements))

  const res = await send('/api/analyse', { method: 'POST', body: form, signal })
  if (!res.ok) throw new Error(await errorMessage(res, `Analysis failed (${res.status})`))
  return res.json()
}

/** Turns captions into an SRT or VTT file, with the text exactly as given. */
export async function exportCaptions(captions: CaptionSegment[], format: CaptionFormat): Promise<Blob> {
  if (USE_MOCK) return new Blob([MOCK_CAPTION_FILES[format]], { type: 'text/plain' })

  const body: CaptionExport = { format, captions }
  const res = await send('/api/captions/export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    throw new Error(await errorMessage(res, `Could not create the ${format.toUpperCase()} file (${res.status})`))
  }
  return res.blob()
}

// The dev server answers with these when it can't reach the backend
const PROXY_ERRORS = [502, 503, 504]

async function send(url: string, init: RequestInit): Promise<Response> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch (error) {
    // A cancelled request is not an error to show
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new Error(UNREACHABLE)
  }
  if (PROXY_ERRORS.includes(res.status)) throw new Error(UNREACHABLE)
  return res
}

/** The backend's own explanation if it sent one, e.g. "Could not read notes.mp4: …". */
async function errorMessage(res: Response, fallback: string): Promise<string> {
  const body = await res.json().catch(() => ({}))
  return typeof body.detail === 'string' ? body.detail : fallback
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
        measured: '4:12 of 5:00 maximum (0:48 under)',
        message:
          'The video length meets the requirement. ' +
          'Length is measured from the start of the file to the end, not from when you start speaking.',
      },
      {
        id: 'captions',
        requirement: 'Captions required',
        status: 'needs_review',
        measured: '6 caption segments generated',
        message: 'Automatic captions can contain errors. Read them through while you watch the video.',
      },
    ],
  }
}

const MOCK_CAPTION_FILES: Record<CaptionFormat, string> = {
  srt: '1\n00:00:00,000 --> 00:00:04,200\nHi, my name is Alex and this is my project demo.\n',
  vtt: 'WEBVTT\n\n00:00:00.000 --> 00:00:04.200\nHi, my name is Alex and this is my project demo.\n',
}
