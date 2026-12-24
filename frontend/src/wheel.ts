/** Small math helpers for the circular book wheel (unit-testable). */

/** Shortest signed distance from 0 to delta on a ring of `count` items. */
export function circularOffset(delta: number, count: number): number {
  if (count <= 0) return 0
  let offset = ((delta % count) + count) % count
  if (offset > count / 2) offset -= count
  return offset
}

/** Normalize an arbitrary index into 0..count-1. */
export function wrapIndex(index: number, count: number): number {
  if (count <= 0) return 0
  return ((index % count) + count) % count
}

/** Indices near `center` to render for a large ring (max 9 cards in the DOM). */
export function visibleWheelIndices(count: number, center: number): number[] {
  if (count <= 0) return []
  if (count <= 9) return Array.from({ length: count }, (_, index) => index)
  const results = new Set<number>()
  const base = Math.round(center)
  for (let offset = -4; offset <= 4; offset += 1) {
    results.add(wrapIndex(base + offset, count))
  }
  return [...results]
}
