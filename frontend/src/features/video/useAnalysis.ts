import { useCallback, useEffect, useRef, useState } from 'react'
import { analyseVideo } from '@/lib/api'
import type { AnalysisResult, Requirements } from '@/types/analysis'

export type AnalysisState =
  | { status: 'idle' }
  | { status: 'running'; startedAt: number }
  | { status: 'cancelled' }
  | { status: 'failed'; message: string }
  | { status: 'done'; result: AnalysisResult; finishedAt: number }

/** Runs one analysis at a time, with cancel. */
export function useAnalysis() {
  const [state, setState] = useState<AnalysisState>({ status: 'idle' })
  const controller = useRef<AbortController | null>(null)

  /** Resolves to true if this check finished, false if it failed or was cancelled. */
  const start = useCallback(async (video: File, requirements: Requirements): Promise<boolean> => {
    controller.current?.abort()
    const current = new AbortController()
    controller.current = current
    setState({ status: 'running', startedAt: Date.now() })

    try {
      const result = await analyseVideo(video, requirements, current.signal)
      if (current.signal.aborted) return false
      setState({ status: 'done', result, finishedAt: Date.now() })
      return true
    } catch (error) {
      // Cancelling or starting again already set the state
      if (!current.signal.aborted) {
        setState({ status: 'failed', message: error instanceof Error ? error.message : String(error) })
      }
      return false
    }
  }, [])

  const cancel = useCallback(() => {
    controller.current?.abort()
    setState({ status: 'cancelled' })
  }, [])

  const reset = useCallback(() => {
    controller.current?.abort()
    setState({ status: 'idle' })
  }, [])

  // Stop waiting if the page is closed mid-check
  useEffect(() => () => controller.current?.abort(), [])

  return { state, start, cancel, reset }
}
