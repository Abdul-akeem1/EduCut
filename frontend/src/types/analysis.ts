// Shared data shapes. These mirror backend/app/schemas.py — change both together.

export interface Requirements {
  /** Maximum allowed video length in seconds. */
  maxDurationSeconds?: number
  /** Minimum allowed video length in seconds. */
  minDurationSeconds?: number
  captionsRequired: boolean
  /** Section names the video should cover, e.g. ["Introduction", "Method"]. */
  requiredSections: string[]
}

export interface CaptionSegment {
  start: number // seconds
  end: number // seconds
  text: string
}

export type CheckStatus = 'met' | 'not_met' | 'needs_review'

export interface CheckResult {
  id: string
  requirement: string
  status: CheckStatus
  /** Human-readable measured value, e.g. "4:12 of 5:00 maximum". */
  measured: string
  message: string
  /** Optional timestamp (seconds) to jump to in the player. */
  at?: number
}

/** Subtitle file types the backend can write. */
export type CaptionFormat = 'srt' | 'vtt'

/** What POST /api/captions/export turns into a subtitle file. */
export interface CaptionExport {
  format: CaptionFormat
  captions: CaptionSegment[]
}

export interface AnalysisResult {
  durationSeconds: number
  captions: CaptionSegment[]
  checks: CheckResult[]
}
