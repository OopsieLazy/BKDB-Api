import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import {
  ApiError,
  createBook,
  createProfile,
  deleteBook,
  deleteCover,
  deleteProfile,
  getBook,
  importGoodreads,
  isAbortError,
  listAuthors,
  listBooks,
  listDewey,
  listProfiles,
  lookupBooksByTitleAuthor,
  lookupIsbn,
  updateBook,
  updateProfile,
  updateReading,
  uploadCover,
} from './api'
import type { Book, BookInput } from './types'

const fetchMock = vi.fn<typeof fetch>()

const book: Book = {
  id: 1,
  title: 'The Joy of x',
  synopsis: 'A guided tour of math.',
  date_published: '2012-10-02',
  isbn_10: '0306406152',
  isbn_13: '9780306406157',
  publisher: 'Wiley',
  page_count: 316,
  cover_url: 'https://covers.openlibrary.org/b/id/12345-L.jpg',
  dewey_number: null,
  collection: null,
  call_number: null,
  home_room: null,
  home_shelf: null,
  home_box: null,
  tags: [],
  goodreads_book_id: null,
  reading: {
    status: 'want_to_read',
    rating: null,
    review: null,
    private_notes: null,
    date_added: null,
    date_started: null,
    date_read: null,
    current_page: null,
    owned_copies: 1,
    read_count: 0,
    shelves: [],
    updated_at: null,
  },
  author: { id: 1, name: 'Steven Strogatz' },
  division: { id: 510, code: '510', label: 'Mathematics', class_id: 500 },
  created_at: '2026-12-21T10:00:00',
  updated_at: null,
}

const input: BookInput = {
  title: 'The Joy of x',
  author_name: 'Steven Strogatz',
  division_id: 510,
  synopsis: 'A guided tour of math.',
  date_published: '2012-10-02',
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

beforeEach(() => {
  fetchMock.mockReset()
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('books API client', () => {
  it('lists books with query filters and skips empty params', async () => {
    fetchMock.mockResolvedValue(jsonResponse([book]))

    await expect(
      listBooks({
        search: 'joy',
        division_id: 510,
        collection: 'YA Fiction',
        author_id: undefined,
      }),
    ).resolves.toEqual([book])

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/books?search=joy&division_id=510&collection=YA+Fiction')
    expect(init?.method).toBeUndefined()
    expect(new Headers(init?.headers).get('Accept')).toBe('application/json')
  })

  it('uses /api/books with no query string when filters are empty', async () => {
    fetchMock.mockResolvedValue(jsonResponse([]))
    await listBooks()
    expect(fetchMock.mock.calls[0][0]).toBe('/api/books')
  })

  it('gets one book for a deep-linked page', async () => {
    fetchMock.mockResolvedValue(jsonResponse(book))

    await expect(getBook(7)).resolves.toEqual(book)
    expect(fetchMock.mock.calls[0][0]).toBe('/api/books/7')
    expect(fetchMock.mock.calls[0][1]?.method).toBeUndefined()
  })

  it('creates a book with a JSON POST body', async () => {
    fetchMock.mockResolvedValue(jsonResponse(book, 201))

    await expect(createBook(input)).resolves.toEqual(book)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/books')
    expect(init?.method).toBe('POST')
    expect(init?.body).toBe(JSON.stringify(input))
    expect(new Headers(init?.headers).get('Content-Type')).toBe('application/json')
  })

  it('updates a book with PATCH and its id in the path', async () => {
    const updated = { ...book, title: 'The Joy of X' }
    fetchMock.mockResolvedValue(jsonResponse(updated))

    await expect(updateBook(7, { ...input, title: 'The Joy of X' })).resolves.toEqual(updated)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/books/7')
    expect(init?.method).toBe('PATCH')
  })

  it('updates reading state with PATCH', async () => {
    const updated = {
      ...book,
      reading: { ...book.reading!, status: 'read' as const, rating: 5 },
    }
    fetchMock.mockResolvedValue(jsonResponse(updated))

    await expect(
      updateReading(7, { status: 'read', rating: 5, shelves: ['favorites'] }),
    ).resolves.toEqual(updated)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/books/7/reading')
    expect(init?.method).toBe('PATCH')
    expect(init?.body).toBe(JSON.stringify({ status: 'read', rating: 5, shelves: ['favorites'] }))
  })

  it('uploads and deletes a local cover with profile_id', async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse({ ...book, cover_url: '/api/covers/book-7-a.png' }))
      .mockResolvedValueOnce(jsonResponse({ ...book, cover_url: null }))
    const file = new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47])], 'cover.png', {
      type: 'image/png',
    })

    await uploadCover(7, file, 2)
    const [uploadUrl, uploadInit] = fetchMock.mock.calls[0]
    expect(uploadUrl).toBe('/api/books/7/cover?profile_id=2')
    expect(uploadInit?.method).toBe('POST')
    expect(uploadInit?.body).toBeInstanceOf(FormData)
    if (uploadInit?.body instanceof FormData) {
      expect(uploadInit.body.get('file')).toBeInstanceOf(File)
    }
    expect(new Headers(uploadInit?.headers).has('Content-Type')).toBe(false)

    await deleteCover(7, 2)
    const [deleteUrl, deleteInit] = fetchMock.mock.calls[1]
    expect(deleteUrl).toBe('/api/books/7/cover?profile_id=2')
    expect(deleteInit?.method).toBe('DELETE')
  })

  it('imports Goodreads CSV with FormData and query options', async () => {
    const report = {
      dry_run: true,
      total_rows: 2,
      valid_rows: 1,
      skipped_rows: 1,
      created_books: 0,
      updated_books: 0,
      errors: [{ row: 3, message: 'Title is required.' }],
      warnings: [],
    }
    fetchMock.mockResolvedValue(jsonResponse(report))
    const file = new File(['Title,Author\n'], 'goodreads.csv', { type: 'text/csv' })

    await expect(
      importGoodreads(file, { dryRun: true, divisionId: 810, collection: 'YA Fiction' }),
    ).resolves.toEqual(report)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe(
      '/api/import/goodreads?dry_run=true&division_id=810&collection=YA+Fiction',
    )
    expect(init?.method).toBe('POST')
    const body = init?.body
    expect(body).toBeInstanceOf(FormData)
    if (body instanceof FormData) {
      expect(body.get('file')).toBeInstanceOf(File)
    }
    expect(new Headers(init?.headers).has('Content-Type')).toBe(false)
  })

  it('deletes a book and handles 204 No Content', async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))

    await expect(deleteBook(7)).resolves.toBeUndefined()

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe('/api/books/7')
    expect(init?.method).toBe('DELETE')
  })

  it('loads authors and the Dewey tree', async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([{ id: 1, name: 'Steven Strogatz' }]))
      .mockResolvedValueOnce(
        jsonResponse([
          {
            id: 500,
            code: '500',
            label: 'Science',
            divisions: [{ id: 510, code: '510', label: 'Mathematics', class_id: 500 }],
          },
        ]),
      )

    await expect(listAuthors()).resolves.toEqual([{ id: 1, name: 'Steven Strogatz' }])
    await expect(listDewey()).resolves.toEqual([
      {
        id: 500,
        code: '500',
        label: 'Science',
        divisions: [{ id: 510, code: '510', label: 'Mathematics', class_id: 500 }],
      },
    ])
    expect(fetchMock.mock.calls[0][0]).toBe('/api/authors')
    expect(fetchMock.mock.calls[1][0]).toBe('/api/dewey')
  })

  it('looks up ISBN metadata through the encoded endpoint', async () => {
    const metadata = {
      title: 'The Joy of x',
      author_name: 'Steven Strogatz',
      synopsis: 'A guided tour of math.',
      date_published: '2012-10-02',
      publisher: 'Wiley',
      page_count: 316,
      isbn_10: '0306406152',
      isbn_13: '9780306406157',
      cover_url: 'https://covers.openlibrary.org/b/id/12345-L.jpg',
      source: 'open_library',
    }
    fetchMock.mockResolvedValue(jsonResponse(metadata))

    await expect(lookupIsbn(' 978-0-306-40615-7 ')).resolves.toEqual(metadata)
    expect(fetchMock.mock.calls[0][0]).toBe('/api/isbn/978-0-306-40615-7')
  })

  it('searches editions by title and author through /api/lookup', async () => {
    const candidates = [
      {
        title: 'Dune',
        author_name: 'Frank Herbert',
        isbn_13: '9780441172719',
        cover_url: 'https://covers.openlibrary.org/b/id/9-L.jpg',
        source: 'open_library',
      },
    ]
    fetchMock.mockResolvedValue(jsonResponse(candidates))

    await expect(lookupBooksByTitleAuthor(' Dune ', ' Frank Herbert ')).resolves.toEqual(
      candidates,
    )
    expect(fetchMock.mock.calls[0][0]).toBe(
      '/api/lookup?title=Dune&author=Frank+Herbert',
    )
    expect(fetchMock.mock.calls[0][1]?.method).toBeUndefined()
  })

  it('formats FastAPI validation error arrays into a readable message', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(
        {
          detail: [
            {
              loc: ['body', 'title'],
              msg: 'String should have at least 1 character',
              type: 'string_too_short',
            },
          ],
        },
        422,
      ),
    )

    const error = await createBook(input).catch((caught: unknown) => caught)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 422,
      message: 'title: String should have at least 1 character',
    })
  })

  it('formats object/string error details and 404s', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ detail: 'Book not found' }, 404))

    await expect(deleteBook(99)).rejects.toMatchObject({
      name: 'ApiError',
      status: 404,
      message: 'Book not found',
    })
  })

  it('turns network failures into a calm ApiError', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))

    await expect(listBooks()).rejects.toMatchObject({
      name: 'ApiError',
      status: 0,
      message: 'Could not reach the library server. Is the API running?',
    })
  })

  it('rethrows abort errors so callers can ignore cancelled loads', async () => {
    const abortError = new DOMException('Aborted', 'AbortError')
    fetchMock.mockRejectedValue(abortError)

    await expect(listBooks({}, new AbortController().signal)).rejects.toBe(abortError)
    expect(isAbortError(abortError)).toBe(true)
    expect(isAbortError(new Error('nope'))).toBe(false)
  })

  it('lists, creates, renames, and deletes local profiles', async () => {
    const owner = {
      id: 1,
      name: 'Owner',
      created_at: '2026-12-21T10:00:00',
      is_default: true,
    }
    const alex = {
      id: 2,
      name: 'Alex',
      created_at: '2026-12-23T10:00:00',
      is_default: false,
    }
    fetchMock
      .mockResolvedValueOnce(jsonResponse([owner]))
      .mockResolvedValueOnce(jsonResponse(alex, 201))
      .mockResolvedValueOnce(jsonResponse({ ...alex, name: 'Sam' }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }))

    await expect(listProfiles()).resolves.toEqual([owner])
    expect(fetchMock.mock.calls[0][0]).toBe('/api/profiles')

    await expect(createProfile('Alex')).resolves.toEqual(alex)
    const createCall = fetchMock.mock.calls[1]
    expect(createCall[0]).toBe('/api/profiles')
    expect(createCall[1]?.method).toBe('POST')
    expect(createCall[1]?.body).toBe(JSON.stringify({ name: 'Alex' }))

    await expect(updateProfile(2, 'Sam')).resolves.toEqual({ ...alex, name: 'Sam' })
    const updateCall = fetchMock.mock.calls[2]
    expect(updateCall[0]).toBe('/api/profiles/2')
    expect(updateCall[1]?.method).toBe('PATCH')
    expect(updateCall[1]?.body).toBe(JSON.stringify({ name: 'Sam' }))

    await expect(deleteProfile(2)).resolves.toBeUndefined()
    const deleteCall = fetchMock.mock.calls[3]
    expect(deleteCall[0]).toBe('/api/profiles/2')
    expect(deleteCall[1]?.method).toBe('DELETE')
  })

  it('passes profile_id to profile-scoped book, reading, and import requests', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([book]))
    await listBooks({ profile_id: 2, skip: 0, limit: 12 })
    expect(fetchMock.mock.calls[0][0]).toBe('/api/books?profile_id=2&skip=0&limit=12')

    fetchMock.mockResolvedValueOnce(jsonResponse(book))
    await getBook(7, undefined, 2)
    expect(fetchMock.mock.calls[1][0]).toBe('/api/books/7?profile_id=2')

    fetchMock.mockResolvedValueOnce(jsonResponse(book))
    await createBook(input, 2)
    expect(fetchMock.mock.calls[2][0]).toBe('/api/books?profile_id=2')

    fetchMock.mockResolvedValueOnce(jsonResponse(book))
    await updateBook(7, input, 2)
    expect(fetchMock.mock.calls[3][0]).toBe('/api/books/7?profile_id=2')

    fetchMock.mockResolvedValueOnce(jsonResponse(book))
    await updateReading(7, { status: 'read' }, 2)
    expect(fetchMock.mock.calls[4][0]).toBe('/api/books/7/reading?profile_id=2')

    const report = {
      dry_run: true,
      total_rows: 0,
      valid_rows: 0,
      skipped_rows: 0,
      created_books: 0,
      updated_books: 0,
      errors: [],
      warnings: [],
    }
    fetchMock.mockResolvedValueOnce(jsonResponse(report))
    const file = new File(['Title,Author\n'], 'goodreads.csv', { type: 'text/csv' })
    await importGoodreads(file, { dryRun: true, divisionId: 810, profileId: 2 })
    expect(fetchMock.mock.calls[5][0]).toBe(
      '/api/import/goodreads?dry_run=true&division_id=810&profile_id=2',
    )
  })
})
