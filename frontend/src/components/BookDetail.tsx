import { useState } from 'react'
import { errorMessage } from '../api'
import type { Book } from '../types'

interface BookDetailProps {
  book: Book
  onEdit: () => void
  onDelete: () => Promise<void>
}

function formatDay(value: string | null): string {
  if (!value) return 'Not recorded'
  // YYYY-MM-DD values are local calendar days; add a local midnight time so
  // the browser does not shift them a day by parsing them as UTC.
  const parsed = value.length === 10 ? new Date(`${value}T00:00:00`) : new Date(value)
  if (Number.isNaN(parsed.getTime())) return value
  return parsed.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

export function BookDetail({ book, onEdit, onDelete }: BookDetailProps) {
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const headingId = 'book-detail-title'

  async function handleDelete() {
    setDeleting(true)
    setDeleteError(null)
    try {
      await onDelete()
    } catch (error) {
      setDeleteError(errorMessage(error))
      setDeleting(false)
    }
  }

  return (
    <article className="panel-card detail-card" aria-labelledby={headingId}>
      <p className="eyebrow">Book details</p>
      <h2 id={headingId}>{book.title}</h2>
      <p className="detail-author">by {book.author.name}</p>

      <dl className="detail-grid">
        <div>
          <dt>Dewey class</dt>
          <dd>{String(book.division.class_id).padStart(3, '0')}</dd>
        </div>
        <div>
          <dt>Dewey division</dt>
          <dd>
            {book.division.code} {book.division.label}
          </dd>
        </div>
        <div>
          <dt>Published</dt>
          <dd>{formatDay(book.date_published)}</dd>
        </div>
        <div>
          <dt>Added to library</dt>
          <dd>{formatDay(book.created_at)}</dd>
        </div>
      </dl>

      <section className="detail-synopsis" aria-labelledby="book-synopsis-heading">
        <h3 id="book-synopsis-heading">Synopsis</h3>
        <p>{book.synopsis || 'No synopsis yet.'}</p>
      </section>

      {deleteError && (
        <p className="form-error" role="alert">
          {deleteError}
        </p>
      )}

      <div className="detail-actions">
        {!confirmingDelete ? (
          <>
            <button type="button" className="button button--primary" onClick={onEdit}>
              Edit book
            </button>
            <button
              type="button"
              className="button button--danger"
              onClick={() => setConfirmingDelete(true)}
            >
              Delete book
            </button>
          </>
        ) : (
          <div className="confirm-box" role="group" aria-label="Confirm delete">
            <p>Delete “{book.title}” permanently?</p>
            <div className="confirm-actions">
              <button
                type="button"
                className="button button--danger"
                onClick={handleDelete}
                disabled={deleting}
              >
                {deleting ? 'Deleting…' : 'Confirm delete'}
              </button>
              <button
                type="button"
                className="button button--ghost"
                onClick={() => setConfirmingDelete(false)}
                disabled={deleting}
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>
    </article>
  )
}
