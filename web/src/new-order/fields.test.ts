import { describe, expect, it } from 'vitest'

import { cleanVin, parseChecklist, topField, VIN_PATTERN } from './fields'

describe('VIN rules', () => {
  it.each([
    ['1ftfw1e50pfa00001', true],
    ['1FTFW1E50PFA0000', false],
    ['1FTFW1E50PFA0000O', false],
    ['1FTFW1E50PFA0000I', false],
  ])('%s valid: %s', (vin, valid) => {
    expect(VIN_PATTERN.test(cleanVin(vin))).toBe(valid)
  })
})

describe('parseChecklist', () => {
  it('makes one item per non-blank line', () => {
    expect(parseChecklist(' Lift kit \n\nTires\n', false)).toEqual([
      { label: 'Lift kit', received: false },
      { label: 'Tires', received: false },
    ])
  })

  it('marks everything received when parts are on the shelf', () => {
    expect(parseChecklist('Winch', true)).toEqual([{ label: 'Winch', received: true }])
  })

  it('caps items like the API does', () => {
    const items = parseChecklist(Array.from({ length: 40 }, (_, i) => `Part ${i}`).join('\n'), false)
    expect(items).toHaveLength(30)
  })
})

describe('topField', () => {
  it('maps nested error paths to their input', () => {
    expect(topField('parts_checklist.0.label')).toBe('parts_checklist')
    expect(topField('vin')).toBe('vin')
    expect(topField(undefined)).toBeUndefined()
  })
})
