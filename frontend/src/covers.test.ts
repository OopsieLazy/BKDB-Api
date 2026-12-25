import { describe, expect, it } from 'vitest'
import { sharpCoverUrl } from './covers'

describe('sharpCoverUrl', () => {
  it('returns null for missing or blank URLs', () => {
    expect(sharpCoverUrl(null)).toBeNull()
    expect(sharpCoverUrl(undefined)).toBeNull()
    expect(sharpCoverUrl('   ')).toBeNull()
  })

  it('upgrades Open Library size suffixes to large while keeping queries', () => {
    expect(sharpCoverUrl('https://covers.openlibrary.org/b/id/12345-M.jpg')).toBe(
      'https://covers.openlibrary.org/b/id/12345-L.jpg',
    )
    expect(
      sharpCoverUrl('https://covers.openlibrary.org/b/id/12345-S.jpg?default=false'),
    ).toBe('https://covers.openlibrary.org/b/id/12345-L.jpg?default=false')
    expect(sharpCoverUrl('https://covers.openlibrary.org/b/id/12345-L.jpg')).toBe(
      'https://covers.openlibrary.org/b/id/12345-L.jpg',
    )
  })

  it('upgrades Google Books thumbnails to sharper zoom and https', () => {
    expect(
      sharpCoverUrl(
        'http://books.google.com/books/content?id=abc&printsec=frontcover&img=1&zoom=1&source=gbs_api',
      ),
    ).toBe(
      'https://books.google.com/books/content?id=abc&printsec=frontcover&img=1&zoom=3&source=gbs_api',
    )
    expect(sharpCoverUrl('https://books.google.com/books/content?id=abc')).toBe(
      'https://books.google.com/books/content?id=abc&zoom=3',
    )
    expect(
      sharpCoverUrl('https://books.google.com/books/content?id=abc&zoom=4'),
    ).toBe('https://books.google.com/books/content?id=abc&zoom=4')
  })

  it('leaves unrelated cover URLs and local cover paths unchanged', () => {
    expect(sharpCoverUrl('https://example.com/covers/book.jpg')).toBe(
      'https://example.com/covers/book.jpg',
    )
    expect(sharpCoverUrl('/api/covers/book-1-abc.png')).toBe('/api/covers/book-1-abc.png')
  })
})
