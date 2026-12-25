import { useCallback, useEffect, useMemo, useState } from 'react'
import { errorMessage, isAbortError, listAuthors, listDewey, listProfiles, listTags } from './api'
import { AppLink } from './components/AppLink'
import { BookEditPage } from './pages/BookEditPage'
import { BookPage } from './pages/BookPage'
import { ImportPage } from './pages/ImportPage'
import { LibraryPage } from './pages/LibraryPage'
import { NewBookPage } from './pages/NewBookPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { ProfilesPage } from './pages/ProfilesPage'
import { ReadingPage } from './pages/ReadingPage'
import { NavigationContext, parseRoute } from './router'
import type { Author, Book, DeweyClass, Profile, Tag } from './types'

const ACTIVE_PROFILE_KEY = 'bookshelf.activeProfileId'

function readStoredProfileId(): number {
  try {
    const raw = window.localStorage.getItem(ACTIVE_PROFILE_KEY)
    const id = raw ? Number(raw) : Number.NaN
    return Number.isInteger(id) && id > 0 ? id : 1
  } catch {
    return 1
  }
}

function BrandMark() {
  return (
    <svg
      className="brand-mark"
      viewBox="0 0 48 48"
      aria-hidden="true"
      focusable="false"
    >
      <rect x="2" y="2" width="44" height="44" className="brand-mark__bg" />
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
  const [tags, setTags] = useState<Tag[]>([])
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [activeProfileId, setActiveProfileId] = useState(readStoredProfileId)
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

  // Load Dewey classes, authors, and profiles once (needed for filters/forms).
  useEffect(() => {
    const controller = new AbortController()
    let active = true
    Promise.all([
      listDewey(controller.signal),
      listAuthors(controller.signal),
      listProfiles(controller.signal),
      listTags(controller.signal),
    ])
      .then(([deweyData, authorData, profileData, tagData]) => {
        if (!active) return
        setDewey(deweyData)
        setAuthors(authorData)
        setTags(tagData)
        setProfiles(profileData)
        setActiveProfileId((previous) =>
          profileData.some((profile) => profile.id === previous)
            ? previous
            : (profileData[0]?.id ?? previous),
        )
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

  // Remember the selected profile in this browser; it is not an auth token,
  // just a convenience so reloads land back on the same local profile.
  useEffect(() => {
    try {
      window.localStorage.setItem(ACTIVE_PROFILE_KEY, String(activeProfileId))
    } catch {
      // Private mode or storage disabled: selection still works in memory.
    }
  }, [activeProfileId])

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

  function selectProfile(profileId: number) {
    if (profileId === activeProfileId) return
    setActiveProfileId(profileId)
    // Reading data is profile-specific, so cached books belong to the old profile.
    setBookCache(new Map())
    setNotice(null)
  }

  function handleProfileCreated(profile: Profile) {
    setProfiles((previous) =>
      [...previous, profile].sort((left, right) => left.id - right.id),
    )
    setNotice(`Created profile “${profile.name}”.`)
  }

  function handleProfileUpdated(profile: Profile) {
    setProfiles((previous) =>
      previous.map((item) => (item.id === profile.id ? profile : item)),
    )
    setNotice(`Renamed profile to “${profile.name}”.`)
  }

  function handleProfileDeleted(profileId: number) {
    const removed = profiles.find((profile) => profile.id === profileId)
    const remaining = profiles.filter((profile) => profile.id !== profileId)
    setProfiles(remaining)
    if (profileId === activeProfileId) {
      setActiveProfileId(remaining[0]?.id ?? 1)
      setBookCache(new Map())
    }
    setNotice(
      removed
        ? `Deleted profile “${removed.name}” and its reading data.`
        : 'Profile deleted.',
    )
  }

  return (
    <NavigationContext.Provider value={navigate}>
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <header className="site-header">
        <div className="header-inner">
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
            <div className="profile-switcher">
              <label htmlFor="header-profile">Profile</label>
              <select
                id="header-profile"
                value={activeProfileId}
                onChange={(event) => selectProfile(Number(event.target.value))}
              >
                {profiles.length === 0 ? (
                  <option value={activeProfileId}>Loading…</option>
                ) : (
                  profiles.map((profile) => (
                    <option key={profile.id} value={profile.id}>
                      {profile.name}
                    </option>
                  ))
                )}
              </select>
            </div>
            <AppLink
              to="/profiles"
              className="button button--ghost"
              aria-current={route.name === 'profiles' ? 'page' : undefined}
              onClick={() => setNotice(null)}
            >
              Profiles
            </AppLink>
            <AppLink
              to="/import"
              className="button button--ghost"
              aria-current={route.name === 'import' ? 'page' : undefined}
              onClick={() => setNotice(null)}
            >
              Import
            </AppLink>
            <AppLink
              to="/books/new"
              className="button button--primary"
              aria-current={route.name === 'new-book' ? 'page' : undefined}
              onClick={() => setNotice(null)}
            >
              Add a book
            </AppLink>
          </div>
        </div>
      </header>

      <div className="app">
        <p className="notice" role="status" aria-live="polite">
          {notice}
        </p>

        <main id="main-content" className="route-content" tabIndex={-1}>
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
              key={`library-${activeProfileId}`}
              dewey={dewey}
              authors={authors}
              tags={tags}
              profileId={activeProfileId}
              onBookOpened={handleBookOpened}
            />
          )}

          {route.name === 'new-book' && (
            <NewBookPage
              dewey={dewey}
              deweyLoading={deweyLoading}
              profileId={activeProfileId}
              onCreated={handleCreated}
            />
          )}

          {route.name === 'book' && (
            <BookPage
              key={`book-${route.id}-${activeProfileId}`}
              bookId={route.id}
              cachedBook={bookCache.get(route.id)}
              profileId={activeProfileId}
              onBookLoaded={rememberBook}
              onDeleted={handleDeleted}
            />
          )}

          {route.name === 'edit-book' && (
            <BookEditPage
              key={`edit-${route.id}-${activeProfileId}`}
              bookId={route.id}
              cachedBook={bookCache.get(route.id)}
              dewey={dewey}
              deweyLoading={deweyLoading}
              profileId={activeProfileId}
              onBookLoaded={rememberBook}
              onUpdated={handleUpdated}
            />
          )}

          {route.name === 'reading-book' && (
            <ReadingPage
              key={`reading-${route.id}-${activeProfileId}`}
              bookId={route.id}
              cachedBook={bookCache.get(route.id)}
              profileId={activeProfileId}
              onBookLoaded={rememberBook}
              onUpdated={handleReadingUpdated}
            />
          )}

          {route.name === 'import' && (
            <ImportPage
              dewey={dewey}
              deweyLoading={deweyLoading}
              profileId={activeProfileId}
            />
          )}

          {route.name === 'profiles' && (
            <ProfilesPage
              profiles={profiles}
              activeProfileId={activeProfileId}
              onSelect={selectProfile}
              onCreated={handleProfileCreated}
              onUpdated={handleProfileUpdated}
              onDeleted={handleProfileDeleted}
            />
          )}

          {route.name === 'not-found' && <NotFoundPage />}
        </main>
      </div>
    </NavigationContext.Provider>
  )
}
