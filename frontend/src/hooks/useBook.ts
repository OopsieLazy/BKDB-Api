import { useCallback, useEffect, useState } from 'react'
import { errorMessage, getBook, isAbortError } from '../api'
import type { Book } from '../types'

interface BookState {
  book: Book | null
  loading: boolean
  error: string | null
  retry: () => void
}

/**
 * Show a book straight from the navigation cache when available; otherwise
 * fetch /api/books/{id} for deep links and refreshes. Cancelled fetches are
 * ignored and the retry button restarts the load.
 */
export function useBook(
  bookId: number,
  cachedBook: Book | undefined,
  onBookLoaded: (book: Book) => void,
  profileId?: number,
): BookState {
  const [fetchedBook, setFetchedBook] = useState<Book | null>(null)
  const [loading, setLoading] = useState(!cachedBook)
  const [error, setError] = useState<string | null>(null)
  const [retryCount, setRetryCount] = useState(0)

  useEffect(() => {
    if (cachedBook) return
    const controller = new AbortController()
    let active = true
    getBook(bookId, controller.signal, profileId)
      .then((book) => {
        if (!active) return
        setFetchedBook(book)
        onBookLoaded(book)
      })
      .catch((caught: unknown) => {
        if (!active || isAbortError(caught)) return
        setError(errorMessage(caught))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [bookId, cachedBook, onBookLoaded, profileId, retryCount])

  const retry = useCallback(() => {
    setLoading(true)
    setError(null)
    setRetryCount((count) => count + 1)
  }, [])

  const book = cachedBook ?? fetchedBook
  return { book, loading: loading && !book, error: book ? null : error, retry }
}
