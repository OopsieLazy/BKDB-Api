/**
 * API client: every call to the FastAPI backend goes through here.
 *
 * Components never build URLs or parse error shapes themselves. FastAPI sends
 * `{"detail": "message"}` for HTTPException and `{"detail": [{loc, msg}, ...]}`
 * for validation errors (422); this module turns either into a readable Error.
 */
import type {
  Author,
  Book,
  BookFilters,
  BookInput,
  BookLookupCandidate,
  DeweyClass,
  ImportReport,
  IsbnLookup,
  Profile,
  ReadingUpdate,
  Tag,
} from './types'

const API_BASE = '/api'

interface ValidationProblem {
  loc?: Array<string | number>
  msg?: string
}

interface ErrorPayload {
  detail?: unknown
  message?: string
}

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function formatDetail(detail: unknown): string | null {
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => {
        if (!item || typeof item !== 'object') return null
        const problem = item as ValidationProblem
        if (!problem.msg) return null
        const field = Array.isArray(problem.loc)
          ? problem.loc.filter((part) => part !== 'body').at(-1)
          : undefined
        return field ? `${String(field)}: ${problem.msg}` : problem.msg
      })
      .filter((part): part is string => Boolean(part))
    return parts.length ? parts.join(', ') : null
  }
  return null
}

function errorMessageFromBody(payload: unknown, status: number): string {
  if (payload && typeof payload === 'object') {
    const body = payload as ErrorPayload
    const detail = formatDetail(body.detail)
    if (detail) return detail
    if (typeof body.message === 'string' && body.message.trim()) return body.message
  }
  return `The server rejected the request (HTTP ${status}).`
}

/** Turn any thrown value into a sentence safe to show in the UI. */
export function errorMessage(error: unknown): string {
  if (error instanceof Error && error.message) return error.message
  return 'Something went wrong. Please try again.'
}

export function isAbortError(error: unknown): boolean {
  // DOMException is not always `instanceof Error` across jsdom/browser realms,
  // so identify the abort by its shape instead.
  return (
    typeof error === 'object' &&
    error !== null &&
    'name' in error &&
    (error as { name?: unknown }).name === 'AbortError'
  )
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
  if (options.body !== undefined && !isFormData) {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, { ...options, headers })
  } catch (error) {
    // Cancelled requests are not failures; let the caller ignore them.
    if (isAbortError(error)) throw error
    throw new ApiError('Could not reach the library server. Is the API running?', 0)
  }

  if (response.status === 204) {
    return undefined as T
  }

  const text = await response.text()
  let payload: unknown = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    throw new ApiError(errorMessageFromBody(payload, response.status), response.status)
  }
  if (payload === null) {
    throw new ApiError('The server returned an unexpected empty response.', response.status)
  }
  return payload as T
}

function queryString(params: Record<string, string | number | undefined | null>): string {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      query.set(key, String(value))
    }
  }
  const text = query.toString()
  return text ? `?${text}` : ''
}

export function listTags(signal?: AbortSignal): Promise<Tag[]> {
  return request<Tag[]>('/tags', { signal })
}

export function listProfiles(signal?: AbortSignal): Promise<Profile[]> {
  return request<Profile[]>('/profiles', { signal })
}

export function createProfile(name: string): Promise<Profile> {
  return request<Profile>('/profiles', {
    method: 'POST',
    body: JSON.stringify({ name }),
  })
}

export function updateProfile(profileId: number, name: string): Promise<Profile> {
  return request<Profile>(`/profiles/${profileId}`, {
    method: 'PATCH',
    body: JSON.stringify({ name }),
  })
}

export function deleteProfile(profileId: number): Promise<void> {
  return request<void>(`/profiles/${profileId}`, { method: 'DELETE' })
}

export function listBooks(filters: BookFilters = {}, signal?: AbortSignal): Promise<Book[]> {
  const query = queryString({
    search: filters.search?.trim() || undefined,
    author_id: filters.author_id,
    division_id: filters.division_id,
    collection: filters.collection?.trim() || undefined,
    reading_status: filters.reading_status,
    tag: filters.tag?.trim() || undefined,
    profile_id: filters.profile_id,
    skip: filters.skip,
    limit: filters.limit,
  })
  return request<Book[]>(`/books${query}`, { signal })
}

export function getBook(
  bookId: number,
  signal?: AbortSignal,
  profileId?: number,
): Promise<Book> {
  const query = queryString({ profile_id: profileId })
  return request<Book>(`/books/${bookId}${query}`, { signal })
}

export function createBook(input: BookInput, profileId?: number): Promise<Book> {
  const query = queryString({ profile_id: profileId })
  return request<Book>(`/books${query}`, { method: 'POST', body: JSON.stringify(input) })
}

export function updateBook(
  bookId: number,
  changes: BookInput,
  profileId?: number,
): Promise<Book> {
  const query = queryString({ profile_id: profileId })
  return request<Book>(`/books/${bookId}${query}`, {
    method: 'PATCH',
    body: JSON.stringify(changes),
  })
}

export function deleteBook(bookId: number): Promise<void> {
  return request<void>(`/books/${bookId}`, { method: 'DELETE' })
}

export function listAuthors(signal?: AbortSignal): Promise<Author[]> {
  return request<Author[]>('/authors', { signal })
}

export function listDewey(signal?: AbortSignal): Promise<DeweyClass[]> {
  return request<DeweyClass[]>('/dewey', { signal })
}

export function lookupIsbn(isbn: string): Promise<IsbnLookup> {
  return request<IsbnLookup>(`/isbn/${encodeURIComponent(isbn.trim())}`)
}

/** Reverse lookup: title/author -> candidate editions with ISBNs/covers. */
export function lookupBooksByTitleAuthor(
  title: string,
  author?: string,
): Promise<BookLookupCandidate[]> {
  const query = queryString({ title: title.trim(), author: author?.trim() || undefined })
  return request<BookLookupCandidate[]>(`/lookup${query}`)
}

export function uploadCover(
  bookId: number,
  file: File,
  profileId?: number,
): Promise<Book> {
  const query = queryString({ profile_id: profileId })
  const form = new FormData()
  form.append('file', file)
  return request<Book>(`/books/${bookId}/cover${query}`, {
    method: 'POST',
    body: form,
  })
}

export function deleteCover(bookId: number, profileId?: number): Promise<Book> {
  const query = queryString({ profile_id: profileId })
  return request<Book>(`/books/${bookId}/cover${query}`, { method: 'DELETE' })
}

export function updateReading(
  bookId: number,
  changes: ReadingUpdate,
  profileId?: number,
): Promise<Book> {
  const query = queryString({ profile_id: profileId })
  return request<Book>(`/books/${bookId}/reading${query}`, {
    method: 'PATCH',
    body: JSON.stringify(changes),
  })
}

export interface ImportOptions {
  dryRun: boolean
  divisionId: number
  collection?: string
  profileId?: number
}

export function importGoodreads(file: File, options: ImportOptions): Promise<ImportReport> {
  const query = queryString({
    dry_run: options.dryRun ? 'true' : 'false',
    division_id: options.divisionId,
    collection: options.collection?.trim() || undefined,
    profile_id: options.profileId,
  })
  const form = new FormData()
  form.append('file', file)
  return request<ImportReport>(`/import/goodreads${query}`, {
    method: 'POST',
    body: form,
  })
}
