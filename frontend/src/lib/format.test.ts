import { describe, expect, it } from 'vitest'
import { fileBaseName, formatDuration, formatFileSize, plural } from './format'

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

describe('formatFileSize', () => {
  it.each([
    [0, '0 bytes'],
    [512, '512 bytes'],
    [2048, '2.0 KB'],
    [48.3 * 1024 * 1024, '48.3 MB'],
    [1.5 * 1024 ** 3, '1.5 GB'],
  ])('%d bytes is %s', (bytes, expected) => {
    expect(formatFileSize(bytes)).toBe(expected)
  })
})

describe('fileBaseName', () => {
  it('drops only the last extension', () => {
    expect(fileBaseName('my talk.final.mp4')).toBe('my talk.final')
  })

  it('keeps names without an extension', () => {
    expect(fileBaseName('recording')).toBe('recording')
    expect(fileBaseName('.hidden')).toBe('.hidden')
  })
})

describe('plural', () => {
  it('uses the singular only for one', () => {
    expect(plural(1, 'caption')).toBe('1 caption')
    expect(plural(0, 'caption')).toBe('0 captions')
    expect(plural(2, 'item needs', 'items need')).toBe('2 items need')
  })
})
