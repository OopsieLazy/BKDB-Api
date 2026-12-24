import { useCallback, useEffect, useMemo, useState } from 'react'
import { errorMessage, isAbortError, listAuthors, listDewey } from './api'
import { AppLink } from './components/AppLink'
import { BookEditPage } from './pages/BookEditPage'
import { BookPage } from './pages/BookPage'
import { ImportPage } from './pages/ImportPage'
import { LibraryPage } from './pages/LibraryPage'
import { NewBookPage } from './pages/NewBookPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { ReadingPage } from './pages/ReadingPage'
import { NavigationContext, parseRoute } from './router'
import type { Author, Book, DeweyClass } from './types'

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
  const [pathname, setPathname] = useState(() => window.location.pathname)
  const [dewey, setDewey] = useState<DeweyClass[]>([])
  const [authors, setAuthors] = useState<Author[]>([])
  const [deweyLoading, setDeweyLoading] = useState(true)
  const [metaError, setMetaError] = useState<string | null>(null)
  const [metaRetry, setMetaRetry] = useState(0)
  const [bookCache, setBookCache] = useState<Map<number, Book>>(() => new Map())
  const [notice, setNotice] = useState<string | null>(null)

  const navigate = useCallback((to: string) => {
    if (window.location.pathname === to) return
    window.history.pushState(null, '', to)
    setPathname(to)
  }, [])

  useEffect(() => {
    function handlePopState() {
      setPathname(window.location.pathname)
    }
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  // Load Dewey classes and authors once (needed for filters and book forms).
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

  const route = useMemo(() => parseRoute(pathname), [pathname])

  const rememberBook = useCallback((book: Book) => {
    setBookCache((previous) => {
      const next = new Map(previous)
      next.set(book.id, book)
      return next
    })
  }, [])

  const forgetBook = useCallback((bookId: number) => {
    setBookCache((previous) => {
      if (!previous.has(bookId)) return previous
      const next = new Map(previous)
      next.delete(bookId)
      return next
    })
  }, [])

  function retryMetadata() {
    setDeweyLoading(true)
    setMetaError(null)
    setMetaRetry((count) => count + 1)
  }

  function handleBookOpened(book: Book) {
    setNotice(null)
    rememberBook(book)
  }

  function handleCreated(book: Book) {
    rememberBook(book)
    setNotice(`Added “${book.title}” to your library.`)
    navigate(`/books/${book.id}`)
  }

  function handleUpdated(book: Book) {
    rememberBook(book)
    setNotice(`Saved changes to “${book.title}”.`)
    navigate(`/books/${book.id}`)
  }

  function handleDeleted(book: Book) {
    forgetBook(book.id)
    setNotice(`Deleted “${book.title}” from your library.`)
    navigate('/')
  }

  function handleReadingUpdated(book: Book) {
    rememberBook(book)
    setNotice(`Updated reading for “${book.title}”.`)
    navigate(`/books/${book.id}`)
  }

  return (
    <NavigationContext.Provider value={navigate}>
      <div className="app">
        <header className="site-header">
          <AppLink to="/" className="brand-link">
            <div className="brand">
              <BrandMark />
              <div>
                <p className="eyebrow">Local-first home library</p>
                <h1>Bookshelf</h1>
              </div>
            </div>
          </AppLink>
          <div className="header-actions">
            <AppLink
              to="/import"
              className="button button--ghost"
              onClick={() => setNotice(null)}
            >
              Import
            </AppLink>
            <AppLink
              to="/books/new"
              className="button button--primary"
              onClick={() => setNotice(null)}
            >
              Add a book
            </AppLink>
          </div>
        </header>

        <p className="notice" role="status" aria-live="polite">
          {notice}
        </p>

        <main className="route-content">
          {metaError && (
            <div className="banner banner--error" role="alert">
              <span>{metaError}</span>
              <button type="button" className="button button--ghost" onClick={retryMetadata}>
                Try again
              </button>
            </div>
          )}

          {route.name === 'library' && (
            <LibraryPage
              dewey={dewey}
              authors={authors}
              onBookOpened={handleBookOpened}
            />
          )}

          {route.name === 'new-book' && (
            <NewBookPage
              dewey={dewey}
              deweyLoading={deweyLoading}
              onCreated={handleCreated}
            />
          )}

          {route.name === 'book' && (
            <BookPage
              key={`book-${route.id}`}
              bookId={route.id}
              cachedBook={bookCache.get(route.id)}
              onBookLoaded={rememberBook}
              onDeleted={handleDeleted}
            />
          )}

          {route.name === 'edit-book' && (
            <BookEditPage
              key={`edit-${route.id}`}
              bookId={route.id}
              cachedBook={bookCache.get(route.id)}
              dewey={dewey}
              deweyLoading={deweyLoading}
              onBookLoaded={rememberBook}
              onUpdated={handleUpdated}
            />
          )}

          {route.name === 'reading-book' && (
            <ReadingPage
              key={`reading-${route.id}`}
              bookId={route.id}
              cachedBook={bookCache.get(route.id)}
              onBookLoaded={rememberBook}
              onUpdated={handleReadingUpdated}
            />
          )}

          {route.name === 'import' && (
            <ImportPage dewey={dewey} deweyLoading={deweyLoading} />
          )}

          {route.name === 'not-found' && <NotFoundPage />}
        </main>
      </div>
    </NavigationContext.Provider>
  )
}
