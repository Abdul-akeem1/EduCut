// Turns what the student typed into the Requirements the backend checks.
// The full requirements form (caption rules, sections) comes with M2.

import { formatDuration } from '@/lib/format'
import type { Requirements } from '@/types/analysis'

/** The form as typed, kept as text so a half-typed value is never lost. */
export interface RequirementsDraft {
  minMinutes: string
  minSeconds: string
  maxMinutes: string
  maxSeconds: string
  captionsRequired: boolean
}

export const EMPTY_DRAFT: RequirementsDraft = {
  minMinutes: '',
  minSeconds: '',
  maxMinutes: '',
  maxSeconds: '',
  captionsRequired: false,
}

export type DraftErrors = Partial<Record<'min' | 'max' | 'form', string>>

export type DraftResult =
  | { requirements: Requirements; errors?: undefined }
  | { requirements?: undefined; errors: DraftErrors }

/** Seconds, undefined for "no limit", or an error message. */
function readLength(minutes: string, seconds: string): number | undefined | string {
  const m = minutes.trim()
  const s = seconds.trim()
  if (m === '' && s === '') return undefined
  if (!/^\d*$/.test(m) || !/^\d*$/.test(s) || Number(s) > 59) {
    return 'Enter whole minutes, and seconds from 0 to 59.'
  }
  const total = Number(m) * 60 + Number(s)
  return total > 0 ? total : 'Enter a length longer than 0:00, or leave both boxes empty for no limit.'
}

export function toRequirements(draft: RequirementsDraft): DraftResult {
  const min = readLength(draft.minMinutes, draft.minSeconds)
  const max = readLength(draft.maxMinutes, draft.maxSeconds)
  const errors: DraftErrors = {}

  if (typeof min === 'string') errors.min = min
  if (typeof max === 'string') errors.max = max
  if (typeof min === 'number' && typeof max === 'number' && min > max) {
    errors.min = `The minimum (${formatDuration(min)}) is longer than the maximum (${formatDuration(max)}).`
  }
  if (min === undefined && max === undefined && !draft.captionsRequired) {
    errors.form = 'Choose at least one requirement to check.'
  }
  if (Object.keys(errors).length > 0) return { errors }

  return {
    requirements: {
      ...(typeof min === 'number' && { minDurationSeconds: min }),
      ...(typeof max === 'number' && { maxDurationSeconds: max }),
      captionsRequired: draft.captionsRequired,
      requiredSections: [],
    },
  }
}

/** Short descriptions for the report, e.g. ["Length 3:00 to 5:00", "Captions required"]. */
export function describeRequirements(requirements: Requirements): string[] {
  const { minDurationSeconds: min, maxDurationSeconds: max } = requirements
  const lines: string[] = []
  if (min !== undefined && max !== undefined) lines.push(`Length ${formatDuration(min)} to ${formatDuration(max)}`)
  else if (max !== undefined) lines.push(`Maximum length ${formatDuration(max)}`)
  else if (min !== undefined) lines.push(`Minimum length ${formatDuration(min)}`)
  if (requirements.captionsRequired) lines.push('Captions required')
  return lines
}
