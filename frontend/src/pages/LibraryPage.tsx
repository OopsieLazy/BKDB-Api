import { useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent, MouseEvent } from 'react'
import { errorMessage, isAbortError, listBooks, updateReading } from '../api'
import { AppLink } from '../components/AppLink'
import { WheelSelector } from '../components/WheelSelector'
import { sharpCoverUrl } from '../covers'
import { isReadingStatus, READING_STATUS_OPTIONS } from '../reading'
import { COLLECTION_OPTIONS, shelfSummary } from '../shelving'
import type { Author, Book, BookFilters, DeweyClass, ReadingStatus, Tag } from '../types'

interface LibraryPageProps {
  dewey: DeweyClass[]
  authors: Author[]
  tags: Tag[]
  profileId: number
  onBookOpened: (book: Book) => void
}

interface FilterState {
  search: string
  authorId: string
  divisionId: string
  collection: string
  readingStatus: string
  tag: string
}

const EMPTY_FILTERS: FilterState = {
  search: '',
  authorId: '',
  divisionId: '',
  collection: '',
  readingStatus: '',
  tag: '',
}
// Fetch one extra row to learn whether another page exists without a count endpoint.
const PAGE_SIZE = 12
type ViewMode = 'list' | 'true-list' | 'wheel'
const LIST_STATUS_KEY_PREFIX = 'bookshelf.libraryStatus.'

function readStoredListStatus(profileId: number): string {
  try {
    const saved = window.localStorage.getItem(`${LIST_STATUS_KEY_PREFIX}${profileId}`) ?? ''
    return isReadingStatus(saved) ? saved : ''
  } catch {
    return ''
  }
}

function storeListStatus(profileId: number, status: string) {
  try {
    const key = `${LIST_STATUS_KEY_PREFIX}${profileId}`
    if (status) window.localStorage.setItem(key, status)
    else window.localStorage.removeItem(key)
  } catch {
    // Storage may be unavailable; the selected list still works in memory.
  }
}

function BookCover({ book, lazy = true }: { book: Book; lazy?: boolean }) {
  const [failed, setFailed] = useState(false)
  const coverSrc = sharpCoverUrl(book.cover_url)
  if (!coverSrc || failed) {
    return (
      <span className="book-cover" aria-hidden="true">
        <span className="book-cover-empty">{book.division.code}</span>
      </span>
    )
  }
  return (
    <span className="book-cover" aria-hidden="true">
      <img
        src={coverSrc}
        alt=""
        loading={lazy ? 'lazy' : undefined}
        decoding="async"
        onError={() => setFailed(true)}
      />
    </span>
  )
}

export function LibraryPage({
  dewey,
  authors,
  tags,
  profileId,
  onBookOpened,
}: LibraryPageProps) {
  const [books, setBooks] = useState<Book[]>([])
  const [booksLoading, setBooksLoading] = useState(true)
  const [booksError, setBooksError] = useState<string | null>(null)
  const [booksRetry, setBooksRetry] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [loadMoreError, setLoadMoreError] = useState<string | null>(null)
  const loadMoreAbortRef = useRef<AbortController | null>(null)

  const [searchInput, setSearchInput] = useState('')
  const [filters, setFilters] = useState<FilterState>(() => ({
    ...EMPTY_FILTERS,
    readingStatus: readStoredListStatus(profileId),
  }))
  const [viewMode, setViewMode] = useState<ViewMode>('list')
  const [statusBusyId, setStatusBusyId] = useState<number | null>(null)
  const [statusError, setStatusError] = useState<string | null>(null)

  const apiFilters = useMemo<BookFilters>(
    () => ({
      search: filters.search || undefined,
      author_id: filters.authorId ? Number(filters.authorId) : undefined,
      division_id: filters.divisionId ? Number(filters.divisionId) : undefined,
      collection: filters.collection || undefined,
      reading_status: filters.readingStatus
        ? (filters.readingStatus as ReadingStatus)
        : undefined,
      tag: filters.tag || undefined,
      profile_id: profileId,
    }),
    [filters, profileId],
  )

  // Reload the library whenever filters, retry, or List/Wheel view changes.
  // List uses one extra row to detect more pages; Wheel requests up to 200.
  useEffect(() => {
    const controller = new AbortController()
    let active = true
    const isWheel = viewMode === 'wheel'
    listBooks(
      { ...apiFilters, skip: 0, limit: isWheel ? 200 : PAGE_SIZE + 1 },
      controller.signal,
    )
      .then((data) => {
        if (!active) return
        setBooks(isWheel ? data : data.slice(0, PAGE_SIZE))
        setHasMore(!isWheel && data.length > PAGE_SIZE)
        setLoadMoreError(null)
      })
      .catch((error: unknown) => {
        if (!active || isAbortError(error)) return
        setBooksError(errorMessage(error))
      })
      .finally(() => {
        if (active) setBooksLoading(false)
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [apiFilters, booksRetry, viewMode])

  const hasActiveFilters = Boolean(
    filters.search ||
      filters.authorId ||
      filters.divisionId ||
      filters.collection ||
      filters.readingStatus ||
      filters.tag ||
      searchInput,
  )

  function applyFilters(next: FilterState) {
    if (
      next.search === filters.search &&
      next.authorId === filters.authorId &&
      next.divisionId === filters.divisionId &&
      next.collection === filters.collection &&
      next.readingStatus === filters.readingStatus &&
      next.tag === filters.tag
    ) {
      return
    }
    loadMoreAbortRef.current?.abort()
    setLoadingMore(false)
    setLoadMoreError(null)
    setBooksLoading(true)
    setBooksError(null)
    if (next.readingStatus !== filters.readingStatus) {
      storeListStatus(profileId, next.readingStatus)
    }
    setFilters(next)
  }

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    applyFilters({ ...filters, search: searchInput.trim() })
  }

  function handleFilterChange(
    field: 'authorId' | 'divisionId' | 'collection' | 'readingStatus' | 'tag',
    value: string,
  ) {
    applyFilters({ ...filters, [field]: value })
  }

  function clearFilters() {
    setSearchInput('')
    applyFilters(EMPTY_FILTERS)
  }

  function changeView(next: ViewMode) {
    if (next === viewMode) return
    loadMoreAbortRef.current?.abort()
    setLoadingMore(false)
    setLoadMoreError(null)
    setBooksLoading(true)
    setBooksError(null)
    setBooks([])
    setHasMore(false)
    setViewMode(next)
  }

  function retryBooks() {
    loadMoreAbortRef.current?.abort()
    setLoadingMore(false)
    setLoadMoreError(null)
    setBooksLoading(true)
    setBooksError(null)
    setBooksRetry((count) => count + 1)
  }

  async function loadMoreBooks() {
    if (loadingMore || !hasMore) return
    loadMoreAbortRef.current?.abort()
    const controller = new AbortController()
    loadMoreAbortRef.current = controller
    setLoadingMore(true)
    setLoadMoreError(null)
    try {
      const next = await listBooks(
        { ...apiFilters, skip: books.length, limit: PAGE_SIZE + 1 },
        controller.signal,
      )
      if (controller.signal.aborted) return
      const page = next.slice(0, PAGE_SIZE)
      setBooks((previous) => [
        ...previous,
        ...page.filter((item) => !previous.some((book) => book.id === item.id)),
      ])
      setHasMore(next.length > PAGE_SIZE)
    } catch (error) {
      if (controller.signal.aborted || isAbortError(error)) return
      setLoadMoreError(errorMessage(error))
    } finally {
      if (!controller.signal.aborted) setLoadingMore(false)
    }
  }

  async function handleStatusChange(book: Book, status: ReadingStatus) {
    if (book.reading?.status === status) return
    setStatusBusyId(book.id)
    setStatusError(null)
    try {
      const updated = await updateReading(book.id, { status }, profileId)
      if (filters.readingStatus) {
        // Moving a book out of (or within) the active list: refetch so another
        // page fills the gap and counts stay accurate.
        setBooksRetry((count) => count + 1)
      } else {
        setBooks((previous) =>
          previous.map((item) => (item.id === book.id ? updated : item)),
        )
      }
    } catch (error) {
      setStatusError(errorMessage(error))
    } finally {
      setStatusBusyId(null)
    }
  }

  function handleBookClick(event: MouseEvent<HTMLAnchorElement>, book: Book) {
    // Keep normal open-in-new-tab behavior; for in-app clicks seed the detail cache.
    if (event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
      onBookOpened(book)
    }
  }

  function renderStatusSelect(book: Book, className = 'book-status-select') {
    return (
      <select
        id={`book-status-${book.id}`}
        className={className}
        aria-label={`Status for ${book.title}`}
        value={book.reading?.status ?? 'want_to_read'}
        disabled={statusBusyId === book.id}
        onChange={(event) =>
          void handleStatusChange(book, event.target.value as ReadingStatus)
        }
      >
        {READING_STATUS_OPTIONS.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    )
  }

  return (
    <section className="library" aria-labelledby="library-heading" aria-busy={booksLoading}>
      <div className="section-heading">
        <div>
          <p className="eyebrow">Catalogue</p>
          <h2 id="library-heading">Your library</h2>
          <p className="library-subtitle">
            Search the shelves, flip between cover list, true list, and wheel, or add a
            new book.
          </p>
        </div>
        <div className="section-controls">
          <div className="status-list-control">
            <label htmlFor="filter-reading-status">List</label>
            <select
              id="filter-reading-status"
              value={filters.readingStatus}
              onChange={(event) => handleFilterChange('readingStatus', event.target.value)}
            >
              <option value="">All books</option>
              {READING_STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <p className="library-count" role="status" aria-live="polite">
            {booksLoading && books.length === 0
              ? 'Loading…'
              : hasMore
                ? `Showing ${books.length} ${books.length === 1 ? 'book' : 'books'}`
                : `${books.length} ${books.length === 1 ? 'book' : 'books'}`}
          </p>
          <div className="view-toggle" role="group" aria-label="Library view">
            <button
              type="button"
              className="view-toggle-button"
              aria-pressed={viewMode === 'list'}
              onClick={() => changeView('list')}
            >
              List
            </button>
            <button
              type="button"
              className="view-toggle-button"
              aria-pressed={viewMode === 'true-list'}
              onClick={() => changeView('true-list')}
            >
              True list
            </button>
            <button
              type="button"
              className="view-toggle-button"
              aria-pressed={viewMode === 'wheel'}
              onClick={() => changeView('wheel')}
            >
              Wheel
            </button>
          </div>
        </div>
      </div>

      <form className="toolbar" role="search" onSubmit={handleSearch}>
        <div className="field field--search">
          <label htmlFor="library-search">Search</label>
          <div className="search-row">
            <input
              id="library-search"
              type="search"
              placeholder="Title, author, or ISBN"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
            />
            <button type="submit" className="button button--secondary">
              Search
            </button>
          </div>
        </div>

        <div className="field">
          <label htmlFor="filter-author">Author</label>
          <select
            id="filter-author"
            value={filters.authorId}
            onChange={(event) => handleFilterChange('authorId', event.target.value)}
          >
            <option value="">All authors</option>
            {authors.map((author) => (
              <option key={author.id} value={author.id}>
                {author.name}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-division">Dewey division</label>
          <select
            id="filter-division"
            value={filters.divisionId}
            onChange={(event) => handleFilterChange('divisionId', event.target.value)}
          >
            <option value="">All divisions</option>
            {dewey.map((deweyClass) => (
              <optgroup key={deweyClass.id} label={`${deweyClass.code} ${deweyClass.label}`}>
                {deweyClass.divisions.map((division) => (
                  <option key={division.id} value={division.id}>
                    {division.code} {division.label}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-collection">Collection</label>
          <select
            id="filter-collection"
            value={filters.collection}
            onChange={(event) => handleFilterChange('collection', event.target.value)}
          >
            <option value="">All collections</option>
            {COLLECTION_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-tag">Tag</label>
          <select
            id="filter-tag"
            value={filters.tag}
            onChange={(event) => handleFilterChange('tag', event.target.value)}
          >
            <option value="">All tags</option>
            {tags.map((tag) => (
              <option key={tag.id} value={tag.name}>
                {tag.name}
              </option>
            ))}
          </select>
        </div>

        {hasActiveFilters && (
          <button
            type="button"
            className="button button--ghost toolbar-clear"
            onClick={clearFilters}
          >
            Clear filters
          </button>
        )}
      </form>

      {booksError && (
        <div className="banner banner--error" role="alert">
          <span>{booksError}</span>
          <button type="button" className="button button--ghost" onClick={retryBooks}>
            Try again
          </button>
        </div>
      )}

      {statusError && (
        <div className="banner banner--error" role="alert">
          <span>{statusError}</span>
        </div>
      )}

      {booksLoading && books.length === 0 ? (
        <p className="state-message" role="status">
          Loading your library…
        </p>
      ) : books.length === 0 && !booksError ? (
        <div className="empty-state">
          <h3>{hasActiveFilters ? 'No books match those filters' : 'Your shelves are empty'}</h3>
          <p>
            {hasActiveFilters
              ? 'Try a different search, author, Dewey division, or collection.'
              : 'Add the first book to start your catalogue.'}
          </p>
          {hasActiveFilters ? (
            <button type="button" className="button button--secondary" onClick={clearFilters}>
              Clear filters
            </button>
          ) : (
            <AppLink to="/books/new" className="button button--primary">
              Add your first book
            </AppLink>
          )}
        </div>
      ) : books.length > 0 ? (
        <div className="library-results">
          {viewMode === 'wheel' ? (
            <WheelSelector
              key={JSON.stringify(apiFilters)}
              books={books}
              onBookOpened={onBookOpened}
            />
          ) : viewMode === 'true-list' ? (
            <ul className="true-list" aria-label="Books in your library">
              {books.map((book) => (
                <li key={book.id} className="true-list-row">
                  <AppLink
                    to={`/books/${book.id}`}
                    className="true-list-link"
                    onClick={(event) => handleBookClick(event, book)}
                  >
                    <span className="true-list-title">{book.title}</span>
                    <span className="true-list-author">{book.author.name}</span>
                  </AppLink>
                  {renderStatusSelect(book, 'book-status-select true-list-select')}
                </li>
              ))}
            </ul>
          ) : (
            <ul className="book-list" aria-label="Books in your library">
              {books.map((book) => (
                <li key={book.id}>
                  <div className="book-card">
                    <AppLink
                      to={`/books/${book.id}`}
                      className="book-card-link"
                      onClick={(event) => handleBookClick(event, book)}
                    >
                      <BookCover book={book} />
                      <span className="book-card-body">
                        <span className="book-card-topline">
                          <span className="book-card-title">{book.title}</span>
                          <span className="book-card-year">
                            {book.date_published ? book.date_published.slice(0, 4) : '—'}
                          </span>
                        </span>
                        <span className="book-card-author">{book.author.name}</span>
                        <span className="book-card-meta">{shelfSummary(book)}</span>
                        {book.synopsis && (
                          <span className="book-card-synopsis">{book.synopsis}</span>
                        )}
                      </span>
                    </AppLink>
                    <div className="book-card-actions">
                      <label className="book-status-label" htmlFor={`book-status-${book.id}`}>
                        Status
                      </label>
                      {renderStatusSelect(book)}
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}

          {viewMode !== 'wheel' && loadMoreError && (
            <div className="banner banner--error" role="alert">
              <span>{loadMoreError}</span>
            </div>
          )}

          {viewMode !== 'wheel' && hasMore && (
            <div className="load-more">
              <button
                type="button"
                className="button button--secondary"
                onClick={loadMoreBooks}
                disabled={loadingMore || booksLoading}
              >
                {loadingMore ? 'Loading more…' : 'Load more books'}
              </button>
            </div>
          )}
        </div>
      ) : null}
    </section>
  )
}
