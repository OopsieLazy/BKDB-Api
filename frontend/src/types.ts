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
}

/** Query filters supported by GET /api/books. */
export interface BookFilters {
  search?: string
  author_id?: number
  division_id?: number
  skip?: number
  limit?: number
}
