import { describe, expect, it } from 'vitest'
import { circularOffset, visibleWheelIndices, wrapIndex } from './wheel'

describe('wheel helpers', () => {
  it('finds shortest signed circular offsets', () => {
    expect(circularOffset(0, 5)).toBe(0)
    expect(circularOffset(1, 5)).toBe(1)
    expect(circularOffset(4, 5)).toBe(-1)
    expect(circularOffset(-1, 5)).toBe(-1)
    expect(circularOffset(-4, 5)).toBe(1)
    expect(circularOffset(3, 7)).toBe(3)
    expect(circularOffset(4, 7)).toBe(-3)
  })

  it('wraps indices and limits visible cards for large rings', () => {
    expect(wrapIndex(-1, 5)).toBe(4)
    expect(wrapIndex(7, 5)).toBe(2)
    expect(visibleWheelIndices(5, 2)).toEqual([0, 1, 2, 3, 4])
    const visible = visibleWheelIndices(200, 0)
    expect(visible).toHaveLength(9)
    expect(visible).toContain(196)
    expect(visible).toContain(4)
    expect(visibleWheelIndices(0, 0)).toEqual([])
  })
})
