/** Shared shapes for the Bookshelf API (mirrors app/schemas.py). */

export type ReadingStatus =
  | 'want_to_read'
  | 'reading'
  | 'read'
  | 'on_hold'
  | 'dropped'

export interface Reading {
  status: ReadingStatus
  rating: number | null
  review: string | null
  private_notes: string | null
  date_added: string | null
  date_started: string | null
  date_read: string | null
  current_page: number | null
  owned_copies: number
  read_count: number
  shelves: string[]
  updated_at: string | null
}

export interface ReadingUpdate {
  status?: ReadingStatus
  rating?: number | null
  review?: string | null
  private_notes?: string | null
  date_added?: string | null
  date_started?: string | null
  date_read?: string | null
  current_page?: number | null
  owned_copies?: number
  read_count?: number
  shelves?: string[]
}

export interface ImportIssue {
  row: number
  message: string
}

export interface ImportReport {
  dry_run: boolean
  total_rows: number
  valid_rows: number
  skipped_rows: number
  created_books: number
  updated_books: number
  errors: ImportIssue[]
  warnings: ImportIssue[]
}

export interface Author {
  id: number
  name: string
}

/** A shared library tag (M5.2); not profile-scoped. */
export interface Tag {
  id: number
  name: string
}

/** A local profile (M4); reading entries and shelves are scoped to its id. */
export interface Profile {
  id: number
  name: string
  created_at: string
  is_default: boolean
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
  home_room: string | null
  home_shelf: string | null
  home_box: string | null
  tags: string[]
  goodreads_book_id: number | null
  reading: Reading | null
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
  home_room?: string | null
  home_shelf?: string | null
  home_box?: string | null
  tags?: string[] | null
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

/** One edition returned by GET /api/lookup?title=...&author=... */
export interface BookLookupCandidate {
  title: string
  author_name: string
  synopsis: string | null
  date_published: string | null
  publisher: string | null
  page_count: number | null
  isbn_10: string | null
  isbn_13: string | null
  cover_url: string | null
  source: 'open_library' | 'google_books'
}

/** Query filters supported by GET /api/books. */
export interface BookFilters {
  search?: string
  author_id?: number
  division_id?: number
  collection?: string
  reading_status?: ReadingStatus
  tag?: string
  profile_id?: number
  skip?: number
  limit?: number
}
