import { describe, expect, it } from 'vitest'
import { parseShelvesInput, readingStatusLabel, readingSummary, shelvesToInput } from './reading'

describe('reading helpers', () => {
  it('parses and de-duplicates shelf input', () => {
    expect(parseShelvesInput('favorites,  book club, , Favorites ')).toEqual([
      'favorites',
      'book club',
    ])
    expect(parseShelvesInput(' , ')).toEqual([])
    expect(shelvesToInput(['favorites', 'book club'])).toBe('favorites, book club')
  })

  it('formats status labels and summaries', () => {
    expect(readingStatusLabel('reading')).toBe('Currently reading')
    expect(readingSummary(null)).toBe('Want to read')
    expect(
      readingSummary({
        status: 'read',
        rating: 4,
        review: null,
        private_notes: null,
        date_added: null,
        date_started: null,
        date_read: null,
        current_page: null,
        owned_copies: 1,
        read_count: 1,
        shelves: [],
        updated_at: null,
      }),
    ).toBe('Read · 4/5')
  })
})
