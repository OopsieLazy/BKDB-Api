import { useState } from 'react'
import { errorMessage } from '../api'
import { sharpCoverUrl } from '../covers'
import { readingSummary } from '../reading'
import { homeLocationSummary } from '../shelving'
import type { Book } from '../types'
import { AppLink } from './AppLink'

interface BookDetailProps {
  book: Book
  onDelete: () => Promise<void>
  onCoverUpload: (file: File) => Promise<void>
  onCoverRemove: () => Promise<void>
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

export function BookDetail({
  book,
  onDelete,
  onCoverUpload,
  onCoverRemove,
}: BookDetailProps) {
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [coverFailed, setCoverFailed] = useState(false)
  const [coverBusy, setCoverBusy] = useState<'upload' | 'remove' | null>(null)
  const [coverError, setCoverError] = useState<string | null>(null)
  const headingId = 'book-detail-title'
  const isbn = book.isbn_13 ?? book.isbn_10
  const coverSrc = sharpCoverUrl(book.cover_url)

  async function handleCoverUpload(file: File) {
    setCoverBusy('upload')
    setCoverError(null)
    try {
      await onCoverUpload(file)
      setCoverFailed(false)
    } catch (error) {
      setCoverError(errorMessage(error))
    } finally {
      setCoverBusy(null)
    }
  }

  async function handleCoverRemove() {
    setCoverBusy('remove')
    setCoverError(null)
    try {
      await onCoverRemove()
      setCoverFailed(false)
    } catch (error) {
      setCoverError(errorMessage(error))
    } finally {
      setCoverBusy(null)
    }
  }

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

      <div className="detail-top">
        {coverSrc && !coverFailed ? (
          <img
            className="detail-cover"
            src={coverSrc}
            alt={`Cover of ${book.title}`}
            decoding="async"
            onError={() => setCoverFailed(true)}
          />
        ) : (
          <div className="detail-cover detail-cover--empty" aria-hidden="true">
            {book.division.code}
          </div>
        )}
        <div className="detail-heading">
          <h2 id={headingId}>{book.title}</h2>
          <p className="detail-author">by {book.author.name}</p>
        </div>
      </div>

      <div className="cover-upload">
        <label htmlFor="book-cover-file">Upload cover (PNG, JPEG, WebP; max 2 MB)</label>
        <div className="cover-upload-row">
          <input
            id="book-cover-file"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            disabled={coverBusy !== null}
            onChange={(event) => {
              const file = event.target.files?.[0]
              event.target.value = ''
              if (file) void handleCoverUpload(file)
            }}
          />
          {book.cover_url?.startsWith('/api/covers/') && (
            <button
              type="button"
              className="button button--ghost"
              onClick={() => void handleCoverRemove()}
              disabled={coverBusy !== null}
            >
              {coverBusy === 'remove' ? 'Removing…' : 'Remove uploaded cover'}
            </button>
          )}
        </div>
        {coverError && (
          <p className="form-error" role="alert">
            {coverError}
          </p>
        )}
      </div>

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
          <dt>Dewey number</dt>
          <dd>{book.dewey_number ?? 'Not recorded'}</dd>
        </div>
        <div>
          <dt>Collection</dt>
          <dd>{book.collection ?? 'Not recorded'}</dd>
        </div>
        <div>
          <dt>Shelf call number</dt>
          <dd>{book.call_number ?? 'Not recorded'}</dd>
        </div>
        <div>
          <dt>Home location</dt>
          <dd>{homeLocationSummary(book) || 'Not recorded'}</dd>
        </div>
        <div>
          <dt>Tags</dt>
          <dd>{book.tags.length ? book.tags.join(', ') : 'None'}</dd>
        </div>
        <div>
          <dt>Published</dt>
          <dd>{formatDay(book.date_published)}</dd>
        </div>
        <div>
          <dt>Added to library</dt>
          <dd>{formatDay(book.created_at)}</dd>
        </div>
        <div>
          <dt>ISBN</dt>
          <dd>{isbn ?? 'Not recorded'}</dd>
        </div>
        <div>
          <dt>Pages</dt>
          <dd>{book.page_count ? String(book.page_count) : 'Not recorded'}</dd>
        </div>
        <div>
          <dt>Publisher</dt>
          <dd>{book.publisher ?? 'Not recorded'}</dd>
        </div>
      </dl>

      <section className="detail-reading" aria-labelledby="detail-reading-heading">
        <div className="detail-reading-head">
          <div>
            <h3 id="detail-reading-heading">Reading</h3>
            <p className="reading-summary">{readingSummary(book.reading)}</p>
          </div>
          <AppLink
            to={`/books/${book.id}/reading`}
            className="button button--secondary"
          >
            Update reading
          </AppLink>
        </div>
        {book.reading?.shelves && book.reading.shelves.length > 0 && (
          <p className="reading-line">Shelves: {book.reading.shelves.join(', ')}</p>
        )}
        {book.reading?.date_read && (
          <p className="reading-line">Finished {formatDay(book.reading.date_read)}</p>
        )}
        {book.reading?.review && (
          <p className="reading-review">{book.reading.review}</p>
        )}
      </section>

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
            <AppLink to={`/books/${book.id}/edit`} className="button button--primary">
              Edit book
            </AppLink>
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
