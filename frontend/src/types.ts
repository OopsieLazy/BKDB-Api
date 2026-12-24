/** Shared shapes for the Bookshelf API (mirrors app/schemas.py). */

export interface Author {
  id: number
  name: string
}

export interface Division {
  id: number
  code: string
  label: string
  class_id: number
}

export interface DeweyClass {
  id: number
  code: string
  label: string
  divisions: Division[]
}

export interface Book {
  id: number
  title: string
  synopsis: string | null
  date_published: string | null
  isbn_10: string | null
  isbn_13: string | null
  publisher: string | null
  page_count: number | null
  cover_url: string | null
  dewey_number: string | null
  collection: string | null
  call_number: string | null
  author: Author
  division: Division
  created_at: string
  updated_at: string | null
}

/** Body for POST /api/books and PATCH /api/books/{id}. */
export interface BookInput {
  title: string
  author_name: string
  division_id: number
  synopsis: string | null
  date_published: string | null
  isbn?: string | null
  publisher?: string | null
  page_count?: number | null
  cover_url?: string | null
  dewey_number?: string | null
  collection?: string | null
  call_number?: string | null
}

/** Metadata returned by GET /api/isbn/{isbn}; not yet a stored book. */
export interface IsbnLookup {
  title: string
  author_name: string
  synopsis: string | null
  date_published: string | null
  publisher: string | null
  page_count: number | null
  isbn_10: string | null
  isbn_13: string
  cover_url: string | null
  source: 'open_library' | 'google_books'
}

/** Query filters supported by GET /api/books. */
export interface BookFilters {
  search?: string
  author_id?: number
  division_id?: number
  collection?: string
  skip?: number
  limit?: number
}
