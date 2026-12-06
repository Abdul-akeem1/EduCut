import { describe, expect, it } from 'vitest'
import { describeRequirements, EMPTY_DRAFT, toRequirements } from './form'

describe('toRequirements', () => {
  it('reads minutes and seconds', () => {
    const result = toRequirements({ ...EMPTY_DRAFT, minMinutes: '3', maxMinutes: '5', maxSeconds: '30' })
    expect(result.requirements).toEqual({
      minDurationSeconds: 180,
      maxDurationSeconds: 330,
      captionsRequired: false,
      requiredSections: [],
    })
  })

  it('treats an empty box as zero when the other is filled', () => {
    expect(toRequirements({ ...EMPTY_DRAFT, maxSeconds: '45' }).requirements?.maxDurationSeconds).toBe(45)
  })

  it('leaves out a limit with both boxes empty', () => {
    const result = toRequirements({ ...EMPTY_DRAFT, captionsRequired: true })
    expect(result.requirements).toEqual({ captionsRequired: true, requiredSections: [] })
  })

  it.each([
    ['-1', ''],
    ['2.5', ''],
    ['abc', ''],
    ['1', '60'],
  ])('rejects %s minutes and %s seconds', (minutes, seconds) => {
    const result = toRequirements({ ...EMPTY_DRAFT, maxMinutes: minutes, maxSeconds: seconds })
    expect(result.errors?.max).toBe('Enter whole minutes, and seconds from 0 to 59.')
  })

  it('rejects a zero length', () => {
    expect(toRequirements({ ...EMPTY_DRAFT, minMinutes: '0', minSeconds: '0' }).errors?.min).toMatch(
      /longer than 0:00/,
    )
  })

  it('rejects a minimum longer than the maximum', () => {
    const result = toRequirements({ ...EMPTY_DRAFT, minMinutes: '6', maxMinutes: '5' })
    expect(result.errors?.min).toBe('The minimum (6:00) is longer than the maximum (5:00).')
  })

  it('asks for at least one requirement', () => {
    expect(toRequirements(EMPTY_DRAFT).errors?.form).toBe('Choose at least one requirement to check.')
  })
})

describe('describeRequirements', () => {
  it('describes each requirement', () => {
    expect(
      describeRequirements({ minDurationSeconds: 180, maxDurationSeconds: 300, captionsRequired: true, requiredSections: [] }),
    ).toEqual(['Length 3:00 to 5:00', 'Captions required'])
    expect(describeRequirements({ maxDurationSeconds: 300, captionsRequired: false, requiredSections: [] })).toEqual([
      'Maximum length 5:00',
    ])
    expect(describeRequirements({ minDurationSeconds: 60, captionsRequired: false, requiredSections: [] })).toEqual([
      'Minimum length 1:00',
    ])
  })
})
