import { describe, expect, it } from 'vitest'
import { parseRoute } from './router'

describe('parseRoute', () => {
  it('matches library, add, detail, edit, and unknown routes', () => {
    expect(parseRoute('/')).toEqual({ name: 'library' })
    expect(parseRoute('/books/new')).toEqual({ name: 'new-book' })
    expect(parseRoute('/books/12')).toEqual({ name: 'book', id: 12 })
    expect(parseRoute('/books/12/edit')).toEqual({ name: 'edit-book', id: 12 })
    expect(parseRoute('/books/12/reading')).toEqual({ name: 'reading-book', id: 12 })
    expect(parseRoute('/import')).toEqual({ name: 'import' })
    expect(parseRoute('/profiles')).toEqual({ name: 'profiles' })
    expect(parseRoute('/books/12/')).toEqual({ name: 'book', id: 12 })
    expect(parseRoute('/books/0')).toEqual({ name: 'not-found' })
    expect(parseRoute('/books/abc')).toEqual({ name: 'not-found' })
    expect(parseRoute('/shelves')).toEqual({ name: 'not-found' })
  })
})
