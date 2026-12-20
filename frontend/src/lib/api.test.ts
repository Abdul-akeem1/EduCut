import { afterEach, describe, expect, it, vi } from 'vitest'
import { analyseVideo, exportCaptions } from './api'
import type { CaptionSegment, Requirements } from '@/types/analysis'

const REQUIREMENTS: Requirements = { maxDurationSeconds: 300, captionsRequired: true, requiredSections: [] }
const CAPTIONS: CaptionSegment[] = [{ start: 0, end: 1.5, text: 'Um, hello — café 🎓' }]

/** Make fetch return the response, or throw anything else (as a failed request does). */
function stubFetch(response: Response | Error | DOMException) {
  const fetch = vi.fn(async () => {
    if (!(response instanceof Response)) throw response
    return response
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
  vi.useRealTimers()
})

describe('analyseVideo', () => {
  it('sends the chosen video unchanged, with the requirements', async () => {
    const bytes = new Uint8Array([0, 1, 2, 250, 251, 255])
    const video = new File([bytes], 'my demo.mp4', { type: 'video/mp4' })
    const fetch = stubFetch(json({ durationSeconds: 3, captions: [], checks: [] }))

    await analyseVideo(video, REQUIREMENTS)

    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/analyse')
    const form = init.body as FormData
    const sent = form.get('video') as File
    expect(sent.name).toBe('my demo.mp4')
    expect(new Uint8Array(await sent.arrayBuffer())).toEqual(bytes)
    expect(JSON.parse(form.get('requirements') as string)).toEqual(REQUIREMENTS)
  })

  it("shows the backend's reason when it rejects the video", async () => {
    stubFetch(json({ detail: 'Could not read notes.mp4: Invalid data found when processing input' }, 422))

    await expect(analyseVideo(new File([], 'notes.mp4'), REQUIREMENTS)).rejects.toThrow(
      'Could not read notes.mp4: Invalid data found when processing input',
    )
  })

  it('falls back to a general message when the reason is not text', async () => {
    stubFetch(json({ detail: [{ loc: ['body', 'video'], msg: 'Field required' }] }, 422))

    await expect(analyseVideo(new File([], 'a.mp4'), REQUIREMENTS)).rejects.toThrow('Analysis failed (422)')
  })

  it('explains when the backend is not running', async () => {
    stubFetch(new TypeError('Failed to fetch'))

    await expect(analyseVideo(new File([], 'a.mp4'), REQUIREMENTS)).rejects.toThrow(
      'Could not reach the EduCut backend',
    )
  })

  it.each([502, 503, 504])('explains when the dev server cannot reach the backend (%d)', async (status) => {
    stubFetch(new Response('', { status }))

    await expect(analyseVideo(new File([], 'a.mp4'), REQUIREMENTS)).rejects.toThrow(
      'Could not reach the EduCut backend',
    )
  })

  it('lets a cancelled check end quietly', async () => {
    stubFetch(new DOMException('Aborted', 'AbortError'))

    await expect(analyseVideo(new File([], 'a.mp4'), REQUIREMENTS)).rejects.toMatchObject({ name: 'AbortError' })
  })
})

describe('exportCaptions', () => {
  it('asks the backend for the file and returns it', async () => {
    const fetch = stubFetch(new Response('WEBVTT\n\n00:00:00.000 --> 00:00:01.500\nUm, hello — café 🎓\n'))

    const file = await exportCaptions(CAPTIONS, 'vtt')

    const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/captions/export')
    expect(init.method).toBe('POST')
    expect(JSON.parse(init.body as string)).toEqual({ format: 'vtt', captions: CAPTIONS })
    expect(await file.text()).toContain('Um, hello — café 🎓')
  })

  it('reports a failure', async () => {
    stubFetch(new Response('', { status: 500 }))

    await expect(exportCaptions(CAPTIONS, 'srt')).rejects.toThrow('Could not create the SRT file (500)')
  })
})

describe('mock mode', () => {
  it('works without the backend', async () => {
    vi.stubEnv('VITE_USE_MOCK', 'true')
    vi.resetModules()
    const mock = await import('./api')
    const fetch = stubFetch(new Error('fetch should not be called in mock mode'))
    vi.useFakeTimers()

    const analysis = mock.analyseVideo(new File([], 'a.mp4'), REQUIREMENTS)
    await vi.advanceTimersByTimeAsync(1200)

    expect((await analysis).checks.length).toBeGreaterThan(0)
    expect(await (await mock.exportCaptions(CAPTIONS, 'srt')).text()).toContain('-->')
    expect(fetch).not.toHaveBeenCalled()
  })
})
