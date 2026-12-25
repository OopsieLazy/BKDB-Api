import type { Book } from './types'

/** Standard local shelving sections offered by the form/filter. */
export const COLLECTION_OPTIONS = ['Fiction', 'YA Fiction', 'Non-Fiction', 'Reference'] as const

const COLLECTION_PREFIXES: Record<string, string> = {
  Fiction: 'FIC',
  'YA Fiction': 'YA',
  Reference: 'REF',
}

/**
 * Starting shelf-code suggestion from collection + author surname, e.g.
 * "YA Fiction" + "Neal Shusterman" -> "YA SHU". Always editable by the user;
 * this is a shelf label, not a formal Cutter table.
 */
export function suggestCallNumber(collection: string, authorName: string): string {
  const prefix = COLLECTION_PREFIXES[collection] ?? ''
  const parts = authorName.trim().split(/\s+/).filter(Boolean)
  const surname = (parts[parts.length - 1] ?? '').replace(/[^A-Za-z]/g, '').toUpperCase()
  if (!prefix || surname.length === 0) return ''
  return `${prefix} ${surname.slice(0, 3)}`
}

/**
 * DDC division owning a strict three-digit/decimal number:
 * 813.6 -> division 810 (divisions cover 810-819), 005.133 -> division 0.
 */
export function deweyNumberDivision(deweyNumber: string): number | null {
  const match = /^(\d{3})(?:\.\d+)?$/.exec(deweyNumber.trim())
  if (!match) return null
  return Math.floor(Number(match[1]) / 10) * 10
}

/** Compact list-row label showing local shelving first, then strict DDC. */
export function shelfSummary(
  book: Pick<Book, 'division' | 'dewey_number' | 'collection' | 'call_number'>,
): string {
  const local = [book.collection, book.call_number].filter(Boolean).join(' · ')
  const ddc = book.dewey_number ? `DDC ${book.dewey_number}` : ''
  if (local) return [local, ddc].filter(Boolean).join(' · ')
  return [`${book.division.code} ${book.division.label}`, ddc].filter(Boolean).join(' · ')
}

/** Parse a comma-separated tags input into trimmed, case-insensitively unique names. */
export function parseTagsInput(value: string): string[] {
  const tags: string[] = []
  const seen = new Set<string>()
  for (const raw of value.split(',')) {
    const name = raw.trim().split(/\s+/).join(' ')
    if (!name) continue
    const key = name.toLowerCase()
    if (seen.has(key)) continue
    seen.add(key)
    tags.push(name)
  }
  return tags
}

/** Compact home-location label from optional room / shelf / box pieces. */
export function homeLocationSummary(
  book: Pick<Book, 'home_room' | 'home_shelf' | 'home_box'>,
): string {
  return [book.home_room, book.home_shelf, book.home_box]
    .filter((part): part is string => Boolean(part))
    .join(' · ')
}
