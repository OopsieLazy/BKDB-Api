import type { Reading, ReadingStatus } from './types'

export const READING_STATUS_OPTIONS: Array<{ value: ReadingStatus; label: string }> = [
  { value: 'want_to_read', label: 'Want to read' },
  { value: 'reading', label: 'Currently reading' },
  { value: 'read', label: 'Completed' },
  { value: 'on_hold', label: 'On hold' },
  { value: 'dropped', label: 'Dropped' },
]

export function readingStatusLabel(status: ReadingStatus): string {
  return READING_STATUS_OPTIONS.find((option) => option.value === status)?.label ?? status
}

export function isReadingStatus(value: string): value is ReadingStatus {
  return READING_STATUS_OPTIONS.some((option) => option.value === value)
}

/** Parse a comma-separated shelves input into trimmed, de-duplicated names. */
export function parseShelvesInput(value: string): string[] {
  const shelves: string[] = []
  const seen = new Set<string>()
  for (const raw of value.split(',')) {
    const name = raw.trim().replace(/\s+/g, ' ')
    if (!name) continue
    const key = name.toLowerCase()
    if (seen.has(key)) continue
    seen.add(key)
    shelves.push(name)
  }
  return shelves
}

export function shelvesToInput(shelves: string[]): string {
  return shelves.join(', ')
}

export function readingSummary(reading: Reading | null): string {
  const status = reading?.status ?? 'want_to_read'
  const label = readingStatusLabel(status)
  if (reading?.rating) return `${label} · ${reading.rating}/5`
  return label
}
