import { updateBook } from '../api'
import { AppLink } from '../components/AppLink'
import { BookForm } from '../components/BookForm'
import { useBook } from '../hooks/useBook'
import { useAppNavigate } from '../router'
import type { Book, BookInput, DeweyClass } from '../types'

interface BookEditPageProps {
  bookId: number
  cachedBook?: Book
  dewey: DeweyClass[]
  deweyLoading: boolean
  profileId: number
  onBookLoaded: (book: Book) => void
  onUpdated: (book: Book) => void
}

export function BookEditPage({
  bookId,
  cachedBook,
  dewey,
  deweyLoading,
  profileId,
  onBookLoaded,
  onUpdated,
}: BookEditPageProps) {
  const navigate = useAppNavigate()
  const { book, loading, error, retry } = useBook(bookId, cachedBook, onBookLoaded, profileId)

  async function handleSubmit(input: BookInput) {
    if (!book) return
    const updated = await updateBook(book.id, input, profileId)
    onUpdated(updated)
  }

  return (
    <div className="page">
      <p>
        <AppLink to={`/books/${bookId}`} className="back-link">
          ← Back to book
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

      {book && (
        <BookForm
          key={`edit-${book.id}`}
          mode="edit"
          initialBook={book}
          dewey={dewey}
          deweyLoading={deweyLoading}
          onCancel={() => navigate(`/books/${book.id}`)}
          onSubmit={handleSubmit}
        />
      )}
    </div>
  )
}
