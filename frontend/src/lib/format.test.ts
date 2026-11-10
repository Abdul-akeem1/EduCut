import { describe, expect, it } from 'vitest'
import { formatDuration } from './format'

describe('formatDuration', () => {
  it('formats minutes and seconds', () => {
    expect(formatDuration(252)).toBe('4:12')
    expect(formatDuration(300)).toBe('5:00')
  })

  it('formats hours when needed', () => {
    expect(formatDuration(3725)).toBe('1:02:05')
  })

  it('clamps negative input to zero', () => {
    expect(formatDuration(-3)).toBe('0:00')
  })
})
