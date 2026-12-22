import { useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage } from '../api'
import type { Book, BookInput, DeweyClass } from '../types'

interface BookFormProps {
  mode: 'add' | 'edit'
  initialBook?: Book
  dewey: DeweyClass[]
  deweyLoading: boolean
  onCancel: () => void
  onSubmit: (input: BookInput) => Promise<void>
}

type FieldName = 'title' | 'authorName' | 'divisionId'

/**
 * Shared Add/Edit form. The parent owns the API call: this component validates
 * the fields, shows any server error inline, and calls `onSubmit`.
 */
export function BookForm({
  mode,
  initialBook,
  dewey,
  deweyLoading,
  onCancel,
  onSubmit,
}: BookFormProps) {
  const [title, setTitle] = useState(initialBook?.title ?? '')
  const [authorName, setAuthorName] = useState(initialBook?.author.name ?? '')
  const [divisionId, setDivisionId] = useState(
    initialBook ? String(initialBook.division.id) : '',
  )
  const [datePublished, setDatePublished] = useState(initialBook?.date_published ?? '')
  const [synopsis, setSynopsis] = useState(initialBook?.synopsis ?? '')
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<FieldName, string>>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  function clearFieldError(field: FieldName) {
    setFieldErrors((previous) => {
      if (!previous[field]) return previous
      const next = { ...previous }
      delete next[field]
      return next
    })
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors: Partial<Record<FieldName, string>> = {}

    if (!title.trim()) nextErrors.title = 'Enter a title.'
    if (!authorName.trim()) nextErrors.authorName = 'Enter an author.'
    if (!divisionId) nextErrors.divisionId = 'Choose a Dewey division.'

    setFieldErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) {
      setFormError('Please fix the highlighted fields.')
      return
    }

    setFormError(null)
    setSaving(true)
    try {
      await onSubmit({
        title: title.trim(),
        author_name: authorName.trim(),
        division_id: Number(divisionId),
        date_published: datePublished || null,
        synopsis: synopsis.trim() || null,
      })
    } catch (error) {
      setFormError(errorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  const headingId = 'book-form-title'

  return (
    <div className="panel-card">
      <p className="eyebrow">{mode === 'add' ? 'New record' : 'Editing'}</p>
      <h2 id={headingId}>{mode === 'add' ? 'Add a book' : 'Edit book'}</h2>
      <p className="panel-intro">
        {mode === 'add'
          ? 'Describe the book and pick its Dewey division. You can fill in the rest later.'
          : 'Change any field and save. Only the fields you send are updated.'}
      </p>

      <form className="book-form" onSubmit={handleSubmit} aria-labelledby={headingId} noValidate>
        <div className="field">
          <label htmlFor="book-title">Title</label>
          <input
            id="book-title"
            name="title"
            value={title}
            onChange={(event) => {
              setTitle(event.target.value)
              clearFieldError('title')
            }}
            aria-invalid={Boolean(fieldErrors.title)}
            aria-describedby={fieldErrors.title ? 'book-title-error' : undefined}
            autoFocus
            required
          />
          {fieldErrors.title && (
            <p id="book-title-error" className="field-error">
              {fieldErrors.title}
            </p>
          )}
        </div>

        <div className="field">
          <label htmlFor="book-author">Author</label>
          <input
            id="book-author"
            name="author_name"
            value={authorName}
            onChange={(event) => {
              setAuthorName(event.target.value)
              clearFieldError('authorName')
            }}
            aria-invalid={Boolean(fieldErrors.authorName)}
            aria-describedby={fieldErrors.authorName ? 'book-author-error' : undefined}
            required
          />
          {fieldErrors.authorName && (
            <p id="book-author-error" className="field-error">
              {fieldErrors.authorName}
            </p>
          )}
        </div>

        <div className="field">
          <label htmlFor="book-division">Dewey division</label>
          <select
            id="book-division"
            name="division_id"
            value={divisionId}
            onChange={(event) => {
              setDivisionId(event.target.value)
              clearFieldError('divisionId')
            }}
            aria-invalid={Boolean(fieldErrors.divisionId)}
            aria-describedby={fieldErrors.divisionId ? 'book-division-error' : undefined}
            required
          >
            <option value="">{deweyLoading ? 'Loading divisions…' : 'Choose a division…'}</option>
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
          {fieldErrors.divisionId && (
            <p id="book-division-error" className="field-error">
              {fieldErrors.divisionId}
            </p>
          )}
        </div>

        <div className="field">
          <label htmlFor="book-date">Publication date (optional)</label>
          <input
            id="book-date"
            name="date_published"
            type="date"
            value={datePublished}
            onChange={(event) => setDatePublished(event.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="book-synopsis">Synopsis (optional)</label>
          <textarea
            id="book-synopsis"
            name="synopsis"
            rows={4}
            maxLength={5000}
            value={synopsis}
            onChange={(event) => setSynopsis(event.target.value)}
          />
        </div>

        {formError && (
          <p className="form-error" role="alert">
            {formError}
          </p>
        )}

        <div className="form-actions">
          <button type="submit" className="button button--primary" disabled={saving}>
            {saving ? 'Saving…' : mode === 'add' ? 'Add book' : 'Save changes'}
          </button>
          <button
            type="button"
            className="button button--ghost"
            onClick={onCancel}
            disabled={saving}
          >
            Cancel
          </button>
        </div>
      </form>
    </div>
  )
}
