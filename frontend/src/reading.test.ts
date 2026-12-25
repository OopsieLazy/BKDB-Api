import { describe, expect, it } from 'vitest'
import {
  isReadingStatus,
  parseShelvesInput,
  readingStatusLabel,
  readingSummary,
  shelvesToInput,
} from './reading'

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
    expect(readingStatusLabel('read')).toBe('Completed')
    expect(readingStatusLabel('on_hold')).toBe('On hold')
    expect(readingStatusLabel('dropped')).toBe('Dropped')
    expect(isReadingStatus('on_hold')).toBe(true)
    expect(isReadingStatus('finished')).toBe(false)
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
    ).toBe('Completed · 4/5')
  })
})
