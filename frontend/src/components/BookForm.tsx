import { useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage, lookupBooksByTitleAuthor, lookupIsbn } from '../api'
import { sharpCoverUrl } from '../covers'
import {
  COLLECTION_OPTIONS,
  deweyNumberDivision,
  parseTagsInput,
  suggestCallNumber,
} from '../shelving'
import type { Book, BookInput, BookLookupCandidate, DeweyClass } from '../types'

interface BookFormProps {
  mode: 'add' | 'edit'
  initialBook?: Book
  dewey: DeweyClass[]
  deweyLoading: boolean
  onCancel: () => void
  onSubmit: (input: BookInput) => Promise<void>
}

type FieldName =
  | 'title'
  | 'authorName'
  | 'divisionId'
  | 'isbn'
  | 'pageCount'
  | 'deweyNumber'
  | 'callNumber'

function providerName(source: BookLookupCandidate['source']): string {
  return source === 'open_library' ? 'Open Library' : 'Google Books'
}

function EditionOption({
  candidate,
  disabled,
  onChoose,
}: {
  candidate: BookLookupCandidate
  disabled: boolean
  onChoose: (candidate: BookLookupCandidate) => void
}) {
  const [coverFailed, setCoverFailed] = useState(false)
  const coverSrc = sharpCoverUrl(candidate.cover_url)
  const year = candidate.date_published?.slice(0, 4)
  const details = [year, candidate.publisher, candidate.isbn_13 ?? candidate.isbn_10]
    .filter((part): part is string => Boolean(part))
    .join(' · ')
  return (
    <li className="edition-card">
      <span className="edition-cover" aria-hidden="true">
        {coverSrc && !coverFailed ? (
          <img src={coverSrc} alt="" onError={() => setCoverFailed(true)} />
        ) : (
          <span>{year ?? '—'}</span>
        )}
      </span>
      <span className="edition-info">
        <strong>{candidate.title}</strong>
        <span>{candidate.author_name}</span>
        <span className="edition-meta">
          {details || 'No ISBN listed'} · {providerName(candidate.source)}
        </span>
      </span>
      <button
        type="button"
        className="button button--secondary"
        onClick={() => onChoose(candidate)}
        disabled={disabled}
        aria-label={`Use ${candidate.title} edition${details ? ` (${details})` : ''}`}
      >
        Use this edition
      </button>
    </li>
  )
}

/**
 * Shared Add/Edit form. The parent owns saving: this component validates the
 * fields, can prefill metadata from an ISBN lookup, shows server errors inline,
 * and calls `onSubmit`. Users always review the prefilled fields before saving.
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
  const [isbn, setIsbn] = useState(initialBook?.isbn_13 ?? initialBook?.isbn_10 ?? '')
  const [publisher, setPublisher] = useState(initialBook?.publisher ?? '')
  const [pageCount, setPageCount] = useState(
    initialBook?.page_count ? String(initialBook.page_count) : '',
  )
  const [coverUrl, setCoverUrl] = useState(initialBook?.cover_url ?? null)
  const [deweyNumber, setDeweyNumber] = useState(initialBook?.dewey_number ?? '')
  const [collection, setCollection] = useState(initialBook?.collection ?? '')
  const [callNumber, setCallNumber] = useState(initialBook?.call_number ?? '')
  const [homeRoom, setHomeRoom] = useState(initialBook?.home_room ?? '')
  const [homeShelf, setHomeShelf] = useState(initialBook?.home_shelf ?? '')
  const [homeBox, setHomeBox] = useState(initialBook?.home_box ?? '')
  const [tagsInput, setTagsInput] = useState(initialBook?.tags.join(', ') ?? '')
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<FieldName, string>>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [lookupError, setLookupError] = useState<string | null>(null)
  const [lookupMessage, setLookupMessage] = useState<string | null>(null)
  const [lookupBusy, setLookupBusy] = useState(false)
  const [editions, setEditions] = useState<BookLookupCandidate[]>([])
  const [editionsError, setEditionsError] = useState<string | null>(null)
  const [editionsMessage, setEditionsMessage] = useState<string | null>(null)
  const [editionsBusy, setEditionsBusy] = useState(false)
  const [saving, setSaving] = useState(false)

  const collectionChoices: string[] = [...COLLECTION_OPTIONS]
  const currentCollection = initialBook?.collection
  if (currentCollection && !collectionChoices.includes(currentCollection)) {
    collectionChoices.push(currentCollection)
  }
  const suggestedCallNumber = suggestCallNumber(collection, authorName)

  function clearFieldError(field: FieldName) {
    setFieldErrors((previous) => {
      if (!previous[field]) return previous
      const next = { ...previous }
      delete next[field]
      return next
    })
  }

  async function handleLookup() {
    if (!isbn.trim()) {
      setFieldErrors((previous) => ({ ...previous, isbn: 'Enter an ISBN first.' }))
      setLookupMessage(null)
      return
    }
    setLookupBusy(true)
    setLookupError(null)
    setLookupMessage(null)
    try {
      const found = await lookupIsbn(isbn)
      setTitle(found.title)
      setAuthorName(found.author_name)
      setSynopsis(found.synopsis ?? '')
      setDatePublished(found.date_published ?? '')
      setPublisher(found.publisher ?? '')
      setPageCount(found.page_count ? String(found.page_count) : '')
      setCoverUrl(found.cover_url)
      setIsbn(found.isbn_13)
      setFieldErrors((previous) => {
        const next = { ...previous }
        delete next.isbn
        delete next.title
        delete next.authorName
        return next
      })
      setLookupMessage(
        `Found on ${providerName(found.source)}. Check the fields and save when ready.`,
      )
    } catch (error) {
      setLookupError(errorMessage(error))
    } finally {
      setLookupBusy(false)
    }
  }

  async function handleFindEditions() {
    if (!title.trim()) {
      setFieldErrors((previous) => ({ ...previous, title: 'Enter a title first.' }))
      setEditionsMessage(null)
      return
    }
    setEditionsBusy(true)
    setEditionsError(null)
    setEditionsMessage(null)
    setEditions([])
    try {
      const found = await lookupBooksByTitleAuthor(title, authorName)
      setEditions(found)
      setEditionsMessage(
        found.length > 0
          ? `Found ${found.length} edition${found.length === 1 ? '' : 's'}. Choose one to fill the cover and ISBN.`
          : 'No matching editions found. Try a shorter title, add the author, or enter an ISBN.',
      )
    } catch (error) {
      setEditionsError(errorMessage(error))
    } finally {
      setEditionsBusy(false)
    }
  }

  function chooseEdition(candidate: BookLookupCandidate) {
    setTitle(candidate.title)
    setAuthorName(candidate.author_name)
    if (candidate.synopsis) setSynopsis(candidate.synopsis)
    setDatePublished(candidate.date_published ?? '')
    setPublisher(candidate.publisher ?? '')
    setPageCount(candidate.page_count ? String(candidate.page_count) : '')
    setCoverUrl(candidate.cover_url)
    const pickedIsbn = candidate.isbn_13 ?? candidate.isbn_10
    if (pickedIsbn) setIsbn(pickedIsbn)
    setFieldErrors((previous) => {
      const next = { ...previous }
      delete next.isbn
      delete next.title
      delete next.authorName
      return next
    })
    setEditions([])
    setEditionsError(null)
    setEditionsMessage(
      `Used ${providerName(candidate.source)} edition. Check the fields and save when ready.`,
    )
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const nextErrors: Partial<Record<FieldName, string>> = {}

    if (!title.trim()) nextErrors.title = 'Enter a title.'
    if (!authorName.trim()) nextErrors.authorName = 'Enter an author.'
    if (!divisionId) nextErrors.divisionId = 'Choose a Dewey division.'

    const pagesText = pageCount.trim()
    if (pagesText) {
      const pages = Number(pagesText)
      if (!Number.isInteger(pages) || pages < 1 || pages > 20000) {
        nextErrors.pageCount = 'Enter a whole number between 1 and 20000.'
      }
    }

    const deweyText = deweyNumber.trim()
    if (deweyText) {
      const owningDivision = deweyNumberDivision(deweyText)
      if (owningDivision === null) {
        nextErrors.deweyNumber = 'Use 3 digits with an optional decimal, e.g. 813.6.'
      } else if (divisionId && owningDivision !== Number(divisionId)) {
        nextErrors.deweyNumber = 'Dewey number must belong to the chosen division.'
      }
    }

    const callText = callNumber.trim().toUpperCase().replace(/\s+/g, ' ')
    if (
      callText &&
      (callText.length > 40 || !/^[A-Z0-9][A-Z0-9 .'-]*$/.test(callText))
    ) {
      nextErrors.callNumber =
        'Use up to 40 letters, digits, spaces, periods, hyphens or apostrophes.'
    }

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
        isbn: isbn.trim() || null,
        publisher: publisher.trim() || null,
        page_count: pagesText ? Number(pagesText) : null,
        cover_url: coverUrl,
        dewey_number: deweyText || null,
        collection: collection || null,
        call_number: callText || null,
        home_room: homeRoom.trim() || null,
        home_shelf: homeShelf.trim() || null,
        home_box: homeBox.trim() || null,
        tags: parseTagsInput(tagsInput),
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
          ? 'Type an ISBN to pull in details and a cover, or fill the fields yourself.'
          : 'Change any field and save. Only the fields you send are updated.'}
      </p>

      <form className="book-form" onSubmit={handleSubmit} aria-labelledby={headingId} noValidate>
        <div className="field">
          <label htmlFor="book-isbn">ISBN (optional)</label>
          <div className="lookup-row">
            <input
              id="book-isbn"
              name="isbn"
              inputMode="numeric"
              placeholder="978-0-306-40615-7"
              value={isbn}
              onChange={(event) => {
                setIsbn(event.target.value)
                clearFieldError('isbn')
              }}
              aria-invalid={Boolean(fieldErrors.isbn)}
              aria-describedby={fieldErrors.isbn ? 'book-isbn-error' : undefined}
            />
            <button
              type="button"
              className="button button--secondary"
              onClick={handleLookup}
              disabled={lookupBusy || saving}
            >
              {lookupBusy ? 'Looking up…' : 'Look up ISBN'}
            </button>
          </div>
          {fieldErrors.isbn && (
            <p id="book-isbn-error" className="field-error">
              {fieldErrors.isbn}
            </p>
          )}
          {lookupError && (
            <p className="form-error" role="alert">
              {lookupError}
            </p>
          )}
          {lookupMessage && (
            <p className="lookup-message" role="status">
              {lookupMessage}
            </p>
          )}
        </div>

        {coverUrl && (
          <div className="cover-preview">
            <img
              src={sharpCoverUrl(coverUrl) ?? coverUrl}
              alt={`Cover for ${title.trim() || 'this book'}`}
            />
          </div>
        )}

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

        <div
          className="edition-lookup"
          role="group"
          aria-label="Find editions by title and author"
        >
          <div className="edition-lookup-head">
            <button
              type="button"
              className="button button--secondary"
              onClick={handleFindEditions}
              disabled={editionsBusy || lookupBusy || saving}
            >
              {editionsBusy ? 'Searching editions…' : 'Find editions for cover & ISBN'}
            </button>
            <p className="field-hint">
              Search the title and author above for matching editions, then pick a cover and
              ISBN to prefill the form.
            </p>
          </div>
          {editionsError && (
            <p className="form-error" role="alert">
              {editionsError}
            </p>
          )}
          {editionsMessage && (
            <p className="lookup-message" role="status">
              {editionsMessage}
            </p>
          )}
          {editions.length > 0 && (
            <ul className="edition-list" aria-label="Matching editions">
              {editions.map((candidate, index) => (
                <EditionOption
                  key={`${candidate.source}-${candidate.isbn_13 ?? candidate.isbn_10 ?? index}`}
                  candidate={candidate}
                  disabled={saving}
                  onChoose={chooseEdition}
                />
              ))}
            </ul>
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

        <div className="field-row">
          <div className="field">
            <label htmlFor="book-dewey-number">Dewey number (optional)</label>
            <input
              id="book-dewey-number"
              name="dewey_number"
              inputMode="decimal"
              placeholder="e.g. 813.6"
              maxLength={32}
              value={deweyNumber}
              onChange={(event) => {
                setDeweyNumber(event.target.value)
                clearFieldError('deweyNumber')
              }}
              aria-invalid={Boolean(fieldErrors.deweyNumber)}
              aria-describedby={fieldErrors.deweyNumber ? 'book-dewey-error' : undefined}
            />
            {fieldErrors.deweyNumber && (
              <p id="book-dewey-error" className="field-error">
                {fieldErrors.deweyNumber}
              </p>
            )}
          </div>

          <div className="field">
            <label htmlFor="book-collection">Collection (optional)</label>
            <select
              id="book-collection"
              name="collection"
              value={collection}
              onChange={(event) => setCollection(event.target.value)}
            >
              <option value="">Not assigned</option>
              {collectionChoices.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="field">
          <label htmlFor="book-call-number">Shelf call number (optional)</label>
          <div className="lookup-row">
            <input
              id="book-call-number"
              name="call_number"
              placeholder="e.g. FIC SHU or YA SHU"
              maxLength={40}
              value={callNumber}
              onChange={(event) => {
                setCallNumber(event.target.value.toUpperCase())
                clearFieldError('callNumber')
              }}
              aria-invalid={Boolean(fieldErrors.callNumber)}
              aria-describedby={fieldErrors.callNumber ? 'book-call-error' : undefined}
            />
            <button
              type="button"
              className="button button--ghost"
              onClick={() => {
                setCallNumber(suggestedCallNumber)
                clearFieldError('callNumber')
              }}
              disabled={!suggestedCallNumber || saving}
            >
              Suggest call code
            </button>
          </div>
          {fieldErrors.callNumber && (
            <p id="book-call-error" className="field-error">
              {fieldErrors.callNumber}
            </p>
          )}
          <p className="field-hint">
            Local shelving label, separate from strict Dewey. Suggestion uses collection +
            author surname; edit it to match your library.
          </p>
        </div>

        <fieldset className="location-fields">
          <legend>Home location (optional)</legend>
          <div className="field-row field-row--three">
            <div className="field">
              <label htmlFor="book-home-room">Home room (optional)</label>
              <input
                id="book-home-room"
                name="home_room"
                maxLength={80}
                placeholder="e.g. Living room"
                value={homeRoom}
                onChange={(event) => setHomeRoom(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="book-home-shelf">Home shelf (optional)</label>
              <input
                id="book-home-shelf"
                name="home_shelf"
                maxLength={80}
                placeholder="e.g. Shelf 2"
                value={homeShelf}
                onChange={(event) => setHomeShelf(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="book-home-box">Home box (optional)</label>
              <input
                id="book-home-box"
                name="home_box"
                maxLength={80}
                placeholder="e.g. Box A"
                value={homeBox}
                onChange={(event) => setHomeBox(event.target.value)}
              />
            </div>
          </div>
          <p className="field-hint">Where the physical copy lives; searchable from the library.</p>
        </fieldset>

        <div className="field">
          <label htmlFor="book-tags">Tags (optional)</label>
          <input
            id="book-tags"
            name="tags"
            maxLength={1200}
            placeholder="e.g. favorites, signed copy"
            value={tagsInput}
            onChange={(event) => setTagsInput(event.target.value)}
          />
          <p className="field-hint">
            Comma-separated shared library tags; searchable and filterable from the library.
          </p>
        </div>

        <div className="field-row">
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
            <label htmlFor="book-pages">Pages (optional)</label>
            <input
              id="book-pages"
              name="page_count"
              type="number"
              min={1}
              max={20000}
              value={pageCount}
              onChange={(event) => {
                setPageCount(event.target.value)
                clearFieldError('pageCount')
              }}
              aria-invalid={Boolean(fieldErrors.pageCount)}
              aria-describedby={fieldErrors.pageCount ? 'book-pages-error' : undefined}
            />
            {fieldErrors.pageCount && (
              <p id="book-pages-error" className="field-error">
                {fieldErrors.pageCount}
              </p>
            )}
          </div>
        </div>

        <div className="field">
          <label htmlFor="book-publisher">Publisher (optional)</label>
          <input
            id="book-publisher"
            name="publisher"
            value={publisher}
            onChange={(event) => setPublisher(event.target.value)}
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
          <button type="submit" className="button button--primary" disabled={saving || lookupBusy || editionsBusy}>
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
