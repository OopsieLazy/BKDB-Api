import { useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import {
  createBook,
  deleteBook,
  errorMessage,
  isAbortError,
  listAuthors,
  listBooks,
  listDewey,
  updateBook,
} from './api'
import { BookDetail } from './components/BookDetail'
import { BookForm } from './components/BookForm'
import type { Author, Book, BookFilters, BookInput, DeweyClass } from './types'

type PanelMode = 'view' | 'add' | 'edit'

interface FilterState {
  search: string
  authorId: string
  divisionId: string
}

const EMPTY_FILTERS: FilterState = { search: '', authorId: '', divisionId: '' }
// Fetch one extra row to learn whether another page exists without a count endpoint.
const PAGE_SIZE = 12

function sortBooks(books: Book[]): Book[] {
  return [...books].sort(
    (left, right) =>
      left.title.localeCompare(right.title, undefined, { sensitivity: 'base' }) ||
      left.id - right.id,
  )
}

function BrandMark() {
  return (
    <svg
      className="brand-mark"
      viewBox="0 0 48 48"
      aria-hidden="true"
      focusable="false"
    >
      <rect x="2" y="2" width="44" height="44" rx="11" className="brand-mark__bg" />
      <path
        d="M10 15.5c4.5-1.2 9-.8 14 1.7v20c-5-2.5-9.5-2.9-14-1.7v-20Z"
        className="brand-mark__page"
      />
      <path
        d="M24 17.2c5-2.5 9.5-2.9 14-1.7v20c-4.5-1.2-9-.8-14 1.7v-20Z"
        className="brand-mark__page brand-mark__page--shade"
      />
      <path d="M24 17.2v20" className="brand-mark__spine" />
    </svg>
  )
}

export default function App() {
  const [books, setBooks] = useState<Book[]>([])
  const [dewey, setDewey] = useState<DeweyClass[]>([])
  const [authors, setAuthors] = useState<Author[]>([])
  const [booksLoading, setBooksLoading] = useState(true)
  const [deweyLoading, setDeweyLoading] = useState(true)
  const [booksError, setBooksError] = useState<string | null>(null)
  const [metaError, setMetaError] = useState<string | null>(null)
  const [booksRetry, setBooksRetry] = useState(0)
  const [metaRetry, setMetaRetry] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [loadMoreError, setLoadMoreError] = useState<string | null>(null)
  const loadMoreAbortRef = useRef<AbortController | null>(null)

  const [searchInput, setSearchInput] = useState('')
  const [filters, setFilters] = useState<FilterState>(EMPTY_FILTERS)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [panelMode, setPanelMode] = useState<PanelMode>('view')
  const [notice, setNotice] = useState<string | null>(null)

  const apiFilters = useMemo<BookFilters>(
    () => ({
      search: filters.search || undefined,
      author_id: filters.authorId ? Number(filters.authorId) : undefined,
      division_id: filters.divisionId ? Number(filters.divisionId) : undefined,
    }),
    [filters],
  )

  // Load Dewey classes and authors once (needed for filters and the form).
  useEffect(() => {
    const controller = new AbortController()
    let active = true
    Promise.all([listDewey(controller.signal), listAuthors(controller.signal)])
      .then(([deweyData, authorData]) => {
        if (!active) return
        setDewey(deweyData)
        setAuthors(authorData)
      })
      .catch((error: unknown) => {
        if (!active || isAbortError(error)) return
        setMetaError(errorMessage(error))
      })
      .finally(() => {
        if (active) setDeweyLoading(false)
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [metaRetry])

  // Reload the library whenever the applied filters change.
  useEffect(() => {
    const controller = new AbortController()
    let active = true
    listBooks({ ...apiFilters, skip: 0, limit: PAGE_SIZE + 1 }, controller.signal)
      .then((data) => {
        if (!active) return
        setBooks(data.slice(0, PAGE_SIZE))
        setHasMore(data.length > PAGE_SIZE)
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
  }, [apiFilters, booksRetry])

  const selectedBook = books.find((book) => book.id === selectedId) ?? null
  const hasActiveFilters = Boolean(
    filters.search || filters.authorId || filters.divisionId || searchInput,
  )

  // Event-driven loading: changing a filter clears the selection and starts
  // the loading state before the effect fetches the new list.
  function applyFilters(next: FilterState) {
    if (
      next.search === filters.search &&
      next.authorId === filters.authorId &&
      next.divisionId === filters.divisionId
    ) {
      return
    }
    loadMoreAbortRef.current?.abort()
    setLoadingMore(false)
    setLoadMoreError(null)
    setBooksLoading(true)
    setBooksError(null)
    setSelectedId(null)
    setPanelMode((mode) => (mode === 'edit' ? 'view' : mode))
    setFilters(next)
  }

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    applyFilters({ ...filters, search: searchInput.trim() })
  }

  function handleFilterChange(field: 'authorId' | 'divisionId', value: string) {
    applyFilters({ ...filters, [field]: value })
  }

  function clearFilters() {
    setSearchInput('')
    applyFilters(EMPTY_FILTERS)
  }

  function retryMetadata() {
    setDeweyLoading(true)
    setMetaError(null)
    setMetaRetry((count) => count + 1)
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

  function openAddForm() {
    setSelectedId(null)
    setPanelMode('add')
    setNotice(null)
  }

  async function handleCreate(input: BookInput) {
    const created = await createBook(input)
    setBooks((previous) => sortBooks([...previous.filter((book) => book.id !== created.id), created]))
    setSelectedId(created.id)
    setPanelMode('view')
    setNotice(`Added “${created.title}” to your library.`)
  }

  async function handleUpdate(input: BookInput) {
    if (selectedId === null) return
    const updated = await updateBook(selectedId, input)
    setBooks((previous) =>
      sortBooks(previous.map((book) => (book.id === updated.id ? updated : book))),
    )
    setPanelMode('view')
    setNotice(`Saved changes to “${updated.title}”.`)
  }

  async function handleDelete() {
    if (!selectedBook) return
    const title = selectedBook.title
    await deleteBook(selectedBook.id)
    setBooks((previous) => previous.filter((book) => book.id !== selectedBook.id))
    setSelectedId(null)
    setPanelMode('view')
    setNotice(`Deleted “${title}” from your library.`)
  }

  return (
    <div className="app">
      <header className="site-header">
        <div className="brand">
          <BrandMark />
          <div>
            <p className="eyebrow">Local-first home library</p>
            <h1>Bookshelf</h1>
          </div>
        </div>
        <button type="button" className="button button--primary" onClick={openAddForm}>
          Add a book
        </button>
      </header>

      <p className="notice" role="status" aria-live="polite">
        {notice}
      </p>

      <main className="workspace">
        <section
          className="library"
          aria-labelledby="library-heading"
          aria-busy={booksLoading}
        >
          <div className="section-heading">
            <div>
              <p className="eyebrow">Catalogue</p>
              <h2 id="library-heading">Your library</h2>
            </div>
            <p className="library-count" role="status" aria-live="polite">
              {booksLoading && books.length === 0
                ? 'Loading…'
                : hasMore
                  ? `Showing ${books.length} ${books.length === 1 ? 'book' : 'books'}`
                  : `${books.length} ${books.length === 1 ? 'book' : 'books'}`}
            </p>
          </div>

          <form className="toolbar" role="search" onSubmit={handleSearch}>
            <div className="field field--search">
              <label htmlFor="library-search">Search</label>
              <div className="search-row">
                <input
                  id="library-search"
                  type="search"
                  placeholder="Title or author"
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
                  <optgroup
                    key={deweyClass.id}
                    label={`${deweyClass.code} ${deweyClass.label}`}
                  >
                    {deweyClass.divisions.map((division) => (
                      <option key={division.id} value={division.id}>
                        {division.code} {division.label}
                      </option>
                    ))}
                  </optgroup>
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

          {booksLoading && books.length === 0 ? (
            <p className="state-message" role="status">
              Loading your library…
            </p>
          ) : books.length === 0 && !booksError ? (
            <div className="empty-state">
              <h3>{hasActiveFilters ? 'No books match those filters' : 'Your shelves are empty'}</h3>
              <p>
                {hasActiveFilters
                  ? 'Try a different search, author, or Dewey division.'
                  : 'Add the first book to start your catalogue.'}
              </p>
              {hasActiveFilters ? (
                <button
                  type="button"
                  className="button button--secondary"
                  onClick={clearFilters}
                >
                  Clear filters
                </button>
              ) : (
                <button
                  type="button"
                  className="button button--primary"
                  onClick={openAddForm}
                >
                  Add your first book
                </button>
              )}
            </div>
          ) : books.length > 0 ? (
            <div className="library-results">
              <ul className="book-list" aria-label="Books in your library">
                {books.map((book) => {
                  const isSelected = selectedId === book.id
                  return (
                    <li key={book.id}>
                      <button
                        type="button"
                        className={`book-card${isSelected ? ' is-selected' : ''}`}
                        aria-pressed={isSelected}
                        onClick={() => {
                          setSelectedId(book.id)
                          setPanelMode('view')
                          setNotice(null)
                        }}
                      >
                        <span className="book-cover" aria-hidden="true">
                          {book.cover_url ? (
                            <img src={book.cover_url} alt="" loading="lazy" />
                          ) : (
                            <span className="book-cover-empty">{book.division.code}</span>
                          )}
                        </span>
                        <span className="book-card-body">
                          <span className="book-card-topline">
                            <span className="book-card-title">{book.title}</span>
                            <span className="book-card-year">
                              {book.date_published ? book.date_published.slice(0, 4) : '—'}
                            </span>
                          </span>
                          <span className="book-card-author">{book.author.name}</span>
                          <span className="book-card-meta">
                            {book.division.code} {book.division.label}
                          </span>
                          {book.synopsis && (
                            <span className="book-card-synopsis">{book.synopsis}</span>
                          )}
                        </span>
                      </button>
                    </li>
                  )
                })}
              </ul>

              {loadMoreError && (
                <div className="banner banner--error" role="alert">
                  <span>{loadMoreError}</span>
                </div>
              )}

              {hasMore && (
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

        <aside className="panel" aria-label="Book panel">
          {metaError && (
            <div className="banner banner--error" role="alert">
              <span>{metaError}</span>
              <button type="button" className="button button--ghost" onClick={retryMetadata}>
                Try again
              </button>
            </div>
          )}

          {panelMode === 'add' && (
            <BookForm
              key="add"
              mode="add"
              dewey={dewey}
              deweyLoading={deweyLoading}
              onCancel={() => setPanelMode('view')}
              onSubmit={handleCreate}
            />
          )}

          {panelMode === 'edit' && selectedBook && (
            <BookForm
              key={`edit-${selectedBook.id}`}
              mode="edit"
              initialBook={selectedBook}
              dewey={dewey}
              deweyLoading={deweyLoading}
              onCancel={() => setPanelMode('view')}
              onSubmit={handleUpdate}
            />
          )}

          {panelMode === 'view' && selectedBook && (
            <BookDetail
              key={selectedBook.id}
              book={selectedBook}
              onEdit={() => {
                setPanelMode('edit')
                setNotice(null)
              }}
              onDelete={handleDelete}
            />
          )}

          {panelMode === 'view' && !selectedBook && (
            <div className="panel-card welcome-card">
              <p className="eyebrow">Welcome</p>
              <h2>Your home shelves, in order</h2>
              <p>
                Browse your catalogue by title, author, or Dewey division. Select a book to
                see its details, or add a new one to keep the collection growing.
              </p>
              <p className="welcome-hint">
                Tip: books are shelved by their Dewey division code, from 000 General Works
                through 900 History and Geography.
              </p>
            </div>
          )}
        </aside>
      </main>
    </div>
  )
}
