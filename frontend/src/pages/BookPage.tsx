import { deleteBook } from '../api'
import { AppLink } from '../components/AppLink'
import { BookDetail } from '../components/BookDetail'
import { useBook } from '../hooks/useBook'
import type { Book } from '../types'

interface BookPageProps {
  bookId: number
  cachedBook?: Book
  profileId: number
  onBookLoaded: (book: Book) => void
  onDeleted: (book: Book) => void
}

export function BookPage({
  bookId,
  cachedBook,
  profileId,
  onBookLoaded,
  onDeleted,
}: BookPageProps) {
  const { book, loading, error, retry } = useBook(bookId, cachedBook, onBookLoaded, profileId)

  async function handleDelete() {
    if (!book) return
    await deleteBook(book.id)
    onDeleted(book)
  }

  return (
    <div className="page">
      <p>
        <AppLink to="/" className="back-link">
          ← Back to library
        </AppLink>
      </p>

      {loading && (
        <p className="state-message" role="status">
          Loading book…
        </p>
      )}

      {error && !loading && (
        <div className="page-card">
          <h2>Could not load this book</h2>
          <div className="banner banner--error" role="alert">
            <span>{error}</span>
            <button type="button" className="button button--ghost" onClick={retry}>
              Try again
            </button>
          </div>
        </div>
      )}

      {book && <BookDetail book={book} onDelete={handleDelete} />}
    </div>
  )
}
