import { useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage, updateReading } from '../api'
import { AppLink } from '../components/AppLink'
import { useBook } from '../hooks/useBook'
import { useAppNavigate } from '../router'
import { parseShelvesInput, READING_STATUS_OPTIONS, shelvesToInput } from '../reading'
import type { Book, ReadingStatus } from '../types'

interface ReadingPageProps {
  bookId: number
  cachedBook?: Book
  profileId: number
  onBookLoaded: (book: Book) => void
  onUpdated: (book: Book) => void
}

interface ReadingFormProps {
  book: Book
  profileId: number
  onUpdated: (book: Book) => void
}

interface FieldErrors {
  currentPage?: string
  ownedCopies?: string
  readCount?: string
}

function ReadingForm({ book, profileId, onUpdated }: ReadingFormProps) {
  const navigate = useAppNavigate()
  const reading = book.reading
  const [status, setStatus] = useState<ReadingStatus>(reading?.status ?? 'want_to_read')
  const [rating, setRating] = useState(reading?.rating ? String(reading.rating) : '')
  const [dateAdded, setDateAdded] = useState(reading?.date_added ?? '')
  const [dateStarted, setDateStarted] = useState(reading?.date_started ?? '')
  const [dateRead, setDateRead] = useState(reading?.date_read ?? '')
  const [currentPage, setCurrentPage] = useState(
    reading?.current_page !== null && reading?.current_page !== undefined
      ? String(reading.current_page)
      : '',
  )
  const [ownedCopies, setOwnedCopies] = useState(String(reading?.owned_copies ?? 1))
  const [readCount, setReadCount] = useState(String(reading?.read_count ?? 0))
  const [shelves, setShelves] = useState(shelvesToInput(reading?.shelves ?? []))
  const [review, setReview] = useState(reading?.review ?? '')
  const [privateNotes, setPrivateNotes] = useState(reading?.private_notes ?? '')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors: FieldErrors = {}
    const pagesText = currentPage.trim()
    if (pagesText) {
      const pages = Number(pagesText)
      if (!Number.isInteger(pages) || pages < 0 || pages > 20000) {
        nextErrors.currentPage = 'Enter a whole number between 0 and 20000.'
      }
    }
    const owned = Number(ownedCopies)
    if (!Number.isInteger(owned) || owned < 0 || owned > 999) {
      nextErrors.ownedCopies = 'Enter a whole number between 0 and 999.'
    }
    const reads = Number(readCount)
    if (!Number.isInteger(reads) || reads < 0 || reads > 999) {
      nextErrors.readCount = 'Enter a whole number between 0 and 999.'
    }
    setFieldErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) {
      setFormError('Please fix the highlighted fields.')
      return
    }

    setSaving(true)
    setFormError(null)
    try {
      const updated = await updateReading(
        book.id,
        {
          status,
          rating: rating ? Number(rating) : null,
          review: review.trim() || null,
          private_notes: privateNotes.trim() || null,
          date_added: dateAdded || null,
          date_started: dateStarted || null,
          date_read: dateRead || null,
          current_page: pagesText ? Number(pagesText) : null,
          owned_copies: owned,
          read_count: reads,
          shelves: parseShelvesInput(shelves),
        },
        profileId,
      )
      onUpdated(updated)
    } catch (caught) {
      setFormError(errorMessage(caught))
    } finally {
      setSaving(false)
    }
  }

  const headingId = 'reading-form-title'

  return (
    <div className="panel-card">
      <p className="eyebrow">Reading tracker</p>
      <h2 id={headingId}>Reading details</h2>
      <p className="panel-intro">
        {book.title} by {book.author.name}
      </p>

      <form className="book-form" onSubmit={handleSubmit} aria-labelledby={headingId} noValidate>
        <div className="field-row">
          <div className="field">
            <label htmlFor="reading-status">Status</label>
            <select
              id="reading-status"
              value={status}
              onChange={(event) => setStatus(event.target.value as ReadingStatus)}
            >
              {READING_STATUS_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="reading-rating">Rating (optional)</label>
            <select
              id="reading-rating"
              value={rating}
              onChange={(event) => setRating(event.target.value)}
            >
              <option value="">Unrated</option>
              {[1, 2, 3, 4, 5].map((value) => (
                <option key={value} value={value}>
                  {value} of 5
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor="reading-date-added">Date added (optional)</label>
            <input
              id="reading-date-added"
              type="date"
              value={dateAdded}
              onChange={(event) => setDateAdded(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="reading-date-started">Date started (optional)</label>
            <input
              id="reading-date-started"
              type="date"
              value={dateStarted}
              onChange={(event) => setDateStarted(event.target.value)}
            />
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor="reading-date-read">Date read (optional)</label>
            <input
              id="reading-date-read"
              type="date"
              value={dateRead}
              onChange={(event) => setDateRead(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="reading-current-page">Current page (optional)</label>
            <input
              id="reading-current-page"
              type="number"
              min={0}
              max={20000}
              value={currentPage}
              onChange={(event) => {
                setCurrentPage(event.target.value)
                setFieldErrors((previous) => ({ ...previous, currentPage: undefined }))
              }}
              aria-invalid={Boolean(fieldErrors.currentPage)}
              aria-describedby={fieldErrors.currentPage ? 'reading-page-error' : undefined}
            />
            {fieldErrors.currentPage && (
              <p id="reading-page-error" className="field-error">
                {fieldErrors.currentPage}
              </p>
            )}
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor="reading-owned">Owned copies</label>
            <input
              id="reading-owned"
              type="number"
              min={0}
              max={999}
              value={ownedCopies}
              onChange={(event) => {
                setOwnedCopies(event.target.value)
                setFieldErrors((previous) => ({ ...previous, ownedCopies: undefined }))
              }}
              aria-invalid={Boolean(fieldErrors.ownedCopies)}
              aria-describedby={fieldErrors.ownedCopies ? 'reading-owned-error' : undefined}
            />
            {fieldErrors.ownedCopies && (
              <p id="reading-owned-error" className="field-error">
                {fieldErrors.ownedCopies}
              </p>
            )}
          </div>
          <div className="field">
            <label htmlFor="reading-read-count">Times read</label>
            <input
              id="reading-read-count"
              type="number"
              min={0}
              max={999}
              value={readCount}
              onChange={(event) => {
                setReadCount(event.target.value)
                setFieldErrors((previous) => ({ ...previous, readCount: undefined }))
              }}
              aria-invalid={Boolean(fieldErrors.readCount)}
              aria-describedby={fieldErrors.readCount ? 'reading-count-error' : undefined}
            />
            {fieldErrors.readCount && (
              <p id="reading-count-error" className="field-error">
                {fieldErrors.readCount}
              </p>
            )}
          </div>
        </div>

        <div className="field">
          <label htmlFor="reading-shelves">Shelves / tags (optional)</label>
          <input
            id="reading-shelves"
            placeholder="e.g. favorites, book club"
            value={shelves}
            onChange={(event) => setShelves(event.target.value)}
          />
          <p className="field-hint">Comma-separated custom shelves; separate from collection.</p>
        </div>

        <div className="field">
          <label htmlFor="reading-review">Review (optional)</label>
          <textarea
            id="reading-review"
            rows={4}
            maxLength={50000}
            value={review}
            onChange={(event) => setReview(event.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="reading-notes">Private notes (optional)</label>
          <textarea
            id="reading-notes"
            rows={3}
            maxLength={50000}
            value={privateNotes}
            onChange={(event) => setPrivateNotes(event.target.value)}
          />
        </div>

        {formError && (
          <p className="form-error" role="alert">
            {formError}
          </p>
        )}

        <div className="form-actions">
          <button type="submit" className="button button--primary" disabled={saving}>
            {saving ? 'Saving…' : 'Save reading'}
          </button>
          <button
            type="button"
            className="button button--ghost"
            onClick={() => navigate(`/books/${book.id}`)}
            disabled={saving}
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  )
}

export function ReadingPage({
  bookId,
  cachedBook,
  profileId,
  onBookLoaded,
  onUpdated,
}: ReadingPageProps) {
  const { book, loading, error, retry } = useBook(bookId, cachedBook, onBookLoaded, profileId)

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
        <ReadingForm key={book.id} book={book} profileId={profileId} onUpdated={onUpdated} />
      )}
    </div>
  )
}
