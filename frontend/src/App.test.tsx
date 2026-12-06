import { fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { analyseVideo, exportCaptions } from '@/lib/api'
import { saveFile } from '@/lib/download'
import type { AnalysisResult } from '@/types/analysis'

vi.mock('@/lib/api', () => ({
  getHealth: vi.fn(async () => ({ status: 'ok' })),
  analyseVideo: vi.fn(),
  exportCaptions: vi.fn(),
}))
vi.mock('@/lib/download', () => ({ saveFile: vi.fn() }))

const RESULT: AnalysisResult = {
  durationSeconds: 75,
  captions: [{ start: 0, end: 2, text: 'Hello, this is my demo.' }],
  checks: [
    {
      id: 'length',
      requirement: 'Maximum length 1:00',
      status: 'not_met',
      measured: '1:15 of 1:00 maximum (0:15 over)',
      message: 'The video is 0:15 longer than the 1:00 maximum.',
      at: 60,
    },
    {
      id: 'captions',
      requirement: 'Captions required',
      status: 'needs_review',
      measured: '1 caption segment generated',
      message: 'Automatic captions can contain errors. Read them through while you watch the video.',
    },
  ],
}

const VIDEO = new File(['not really a video'], 'my demo.mp4', { type: 'video/mp4' })

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => 'blob:preview')
  URL.revokeObjectURL = vi.fn()
})

afterEach(() => {
  vi.clearAllMocks()
})

/** Fill in "1:00 maximum, captions required" and continue to the Video step. */
function enterRequirements() {
  render(<App />)
  const maximum = screen.getByRole('group', { name: 'Maximum length' })
  fireEvent.change(within(maximum).getByLabelText('Minutes'), { target: { value: '1' } })
  fireEvent.click(screen.getByLabelText('Captions are required'))
  fireEvent.click(screen.getByRole('button', { name: 'Continue' }))
}

function chooseVideo() {
  fireEvent.change(screen.getByLabelText('Video file'), { target: { files: [VIDEO] } })
}

describe('EduCut flow', () => {
  it('checks a video and shows the report', async () => {
    vi.mocked(analyseVideo).mockResolvedValue(RESULT)
    enterRequirements()

    expect(screen.getByRole('heading', { level: 1, name: 'Video' })).toHaveFocus()
    expect(screen.getByText(/Checking against: Maximum length 1:00 · Captions required/)).toBeInTheDocument()

    chooseVideo()
    expect(screen.getByText('my demo.mp4')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Check my video' }))

    expect(await screen.findByRole('heading', { level: 1, name: /Report/ })).toHaveFocus()
    expect(analyseVideo).toHaveBeenCalledWith(
      VIDEO,
      { maxDurationSeconds: 60, captionsRequired: true, requiredSections: [] },
      expect.any(AbortSignal),
    )
    expect(screen.getByRole('heading', { name: '1 of 2 requirements not met' })).toBeInTheDocument()
    expect(screen.getByRole('article', { name: 'Maximum length 1:00' })).toHaveTextContent('Not met')
    expect(screen.getByRole('article', { name: 'Captions required' })).toHaveTextContent('Needs review')
  })

  it('moves the video to the time a check points to', async () => {
    vi.mocked(analyseVideo).mockResolvedValue(RESULT)
    enterRequirements()
    chooseVideo()
    fireEvent.click(screen.getByRole('button', { name: 'Check my video' }))

    fireEvent.click(await screen.findByRole('button', { name: 'Go to 1:00 in the video' }))

    const player = screen.getByLabelText('Preview of my demo.mp4') as HTMLVideoElement
    expect(player.currentTime).toBe(60)
    expect(player).toHaveFocus()
  })

  it('downloads the captions named after the video', async () => {
    vi.mocked(analyseVideo).mockResolvedValue(RESULT)
    const file = new Blob(['1\n00:00:00,000 --> 00:00:02,000\nHello, this is my demo.\n'])
    vi.mocked(exportCaptions).mockResolvedValue(file)
    enterRequirements()
    chooseVideo()
    fireEvent.click(screen.getByRole('button', { name: 'Check my video' }))

    fireEvent.click(await screen.findByRole('button', { name: 'Download SRT' }))

    await vi.waitFor(() => expect(saveFile).toHaveBeenCalledWith(file, 'my demo.srt'))
    expect(exportCaptions).toHaveBeenCalledWith(RESULT.captions, 'srt')
  })

  it("shows the backend's reason and lets the student try again", async () => {
    vi.mocked(analyseVideo)
      .mockRejectedValueOnce(new Error('Could not read my demo.mp4: Invalid data found when processing input'))
      .mockResolvedValueOnce(RESULT)
    enterRequirements()
    chooseVideo()
    fireEvent.click(screen.getByRole('button', { name: 'Check my video' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('This video could not be checked')
    expect(alert).toHaveTextContent('Could not read my demo.mp4: Invalid data found when processing input')
    expect(within(alert).getByRole('button', { name: 'Try again' })).toHaveFocus()

    fireEvent.click(within(alert).getByRole('button', { name: 'Try again' }))

    expect(await screen.findByRole('heading', { level: 1, name: /Report/ })).toBeInTheDocument()
  })

  it('can cancel a check', async () => {
    let signal: AbortSignal | undefined
    vi.mocked(analyseVideo).mockImplementation(
      (_video, _requirements, abortSignal) =>
        new Promise((_resolve, reject) => {
          signal = abortSignal
          abortSignal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')))
        }),
    )
    enterRequirements()
    chooseVideo()
    fireEvent.click(screen.getByRole('button', { name: 'Check my video' }))

    expect(await screen.findByText('Checking your video…')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Report/ })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(signal?.aborted).toBe(true)
    expect(await screen.findByText('Check cancelled.')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Check my video' })).toHaveFocus()
  })

  it('needs at least one requirement', () => {
    render(<App />)

    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Choose at least one requirement to check.')
    expect(screen.getByRole('heading', { level: 1, name: 'Requirements' })).toBeInTheDocument()
  })

  it('explains a minimum longer than the maximum next to the field', () => {
    render(<App />)
    const minimum = screen.getByRole('group', { name: 'Minimum length' })
    fireEvent.change(within(minimum).getByLabelText('Minutes'), { target: { value: '6' } })
    const maximum = screen.getByRole('group', { name: 'Maximum length' })
    fireEvent.change(within(maximum).getByLabelText('Minutes'), { target: { value: '5' } })

    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))

    const minutes = within(minimum).getByLabelText('Minutes')
    expect(minutes).toHaveAttribute('aria-invalid', 'true')
    expect(minutes).toHaveAccessibleDescription('The minimum (6:00) is longer than the maximum (5:00).')
  })
})
