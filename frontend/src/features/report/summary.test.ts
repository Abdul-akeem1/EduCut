import { describe, expect, it } from 'vitest'
import type { CheckResult, CheckStatus } from '@/types/analysis'
import { summarise } from './summary'

function checks(...statuses: CheckStatus[]): CheckResult[] {
  return statuses.map((status, i) => ({ id: `c${i}`, requirement: 'R', status, measured: '', message: '' }))
}

describe('summarise', () => {
  it('reports everything met', () => {
    expect(summarise(checks('met', 'met'))).toEqual({
      status: 'met',
      title: 'All requirements met',
      detail: 'The video meets all 2 requirements you entered.',
    })
    expect(summarise(checks('met')).detail).toBe('The video meets the requirement you entered.')
  })

  it('asks for review when nothing failed', () => {
    const summary = summarise(checks('met', 'needs_review'))
    expect(summary.status).toBe('needs_review')
    expect(summary.title).toBe('1 item needs your review')
  })

  it('puts requirements not met first', () => {
    const summary = summarise(checks('not_met', 'needs_review', 'met'))
    expect(summary.status).toBe('not_met')
    expect(summary.title).toBe('1 of 3 requirements not met')
    expect(summary.detail).toBe(
      'Fix the item marked “Not met” before you submit, and review the item marked “Needs review”.',
    )
  })

  it('counts several problems', () => {
    const summary = summarise(checks('not_met', 'not_met'))
    expect(summary.title).toBe('2 of 2 requirements not met')
    expect(summary.detail).toBe('Fix the 2 items marked “Not met” before you submit.')
  })

  it('handles a report with no checks', () => {
    expect(summarise([]).status).toBeNull()
  })
})
