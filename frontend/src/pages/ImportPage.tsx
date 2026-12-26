import { useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage, importGoodreads } from '../api'
import { AppLink } from '../components/AppLink'
import { COLLECTION_OPTIONS } from '../shelving'
import type { DeweyClass, ImportReport } from '../types'

interface ImportPageProps {
  dewey: DeweyClass[]
  deweyLoading: boolean
  profileId: number
}

export function ImportPage({ dewey, deweyLoading, profileId }: ImportPageProps) {
  const [file, setFile] = useState<File | null>(null)
  const [divisionId, setDivisionId] = useState('0')
  const [collection, setCollection] = useState('')
  const [report, setReport] = useState<ImportReport | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<'preview' | 'import' | null>(null)

  async function runImport(dryRun: boolean) {
    if (!file) {
      setError('Choose a Goodreads CSV file first.')
      return
    }
    setBusy(dryRun ? 'preview' : 'import')
    setError(null)
    try {
      const nextReport = await importGoodreads(file, {
        dryRun,
        divisionId: Number(divisionId),
        collection: collection || undefined,
        profileId,
      })
      setReport(nextReport)
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(null)
    }
  }

  function handlePreview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void runImport(true)
  }

  return (
    <div className="page">
      <p>
        <AppLink to="/" className="back-link">
          ← Back to library
        </AppLink>
      </p>

      <div className="panel-card">
        <p className="eyebrow">Goodreads</p>
        <h2>Import Goodreads library</h2>
        <p className="panel-intro">
          In Goodreads, choose My Books → Import and Export → Export Library, then upload
          that CSV here. Preview first: nothing is saved until you confirm the import.
        </p>

        <form className="book-form" onSubmit={handlePreview} aria-labelledby="import-heading">
          <h2 id="import-heading" className="sr-only">
            Goodreads CSV import
          </h2>

          <div className="field">
            <label htmlFor="import-file">Goodreads CSV file</label>
            <input
              id="import-file"
              type="file"
              accept=".csv,text/csv"
              onChange={(event) => {
                setFile(event.target.files?.[0] ?? null)
                setReport(null)
                setError(null)
              }}
            />
            <p className="field-hint">
              File must be a UTF-8 Goodreads Export Library CSV, 5 MB or smaller.
            </p>
          </div>

          <div className="field-row">
            <div className="field">
              <label htmlFor="import-division">Default Dewey division for new books</label>
              <select
                id="import-division"
                value={divisionId}
                onChange={(event) => {
                  setDivisionId(event.target.value)
                  setReport(null)
                }}
              >
                <option value="0">
                  {deweyLoading ? 'Loading divisions…' : '000 General Works / unassigned'}
                </option>
                {dewey
                  .filter((deweyClass) => deweyClass.id !== 0)
                  .map((deweyClass) => (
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
            </div>
            <div className="field">
              <label htmlFor="import-collection">Default collection for new books</label>
              <select
                id="import-collection"
                value={collection}
                onChange={(event) => {
                  setCollection(event.target.value)
                  setReport(null)
                }}
              >
                <option value="">No default collection</option>
                {COLLECTION_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}

          <div className="form-actions">
            <button
              type="submit"
              className="button button--primary"
              disabled={busy !== null}
            >
              {busy === 'preview' ? 'Checking CSV…' : 'Preview import'}
            </button>
            {report?.dry_run && report.valid_rows > 0 && (
              <button
                type="button"
                className="button button--secondary"
                onClick={() => void runImport(false)}
                disabled={busy !== null}
              >
                {busy === 'import'
                  ? 'Importing…'
                  : `Import ${report.valid_rows} ${report.valid_rows === 1 ? 'row' : 'rows'}`}
              </button>
            )}
          </div>
        </form>

        {report && (
          <section className="import-report" aria-labelledby="import-report-heading">
            <h3 id="import-report-heading">
              {report.dry_run ? 'Preview only — nothing saved yet' : 'Import complete'}
            </h3>
            <p role="status">
              {report.dry_run
                ? `${report.valid_rows} of ${report.total_rows} rows are ready to import; ${report.skipped_rows} skipped.`
                : `Imported ${report.valid_rows} of ${report.total_rows} rows: ${report.created_books} new books, ${report.updated_books} updated; ${report.skipped_rows} skipped.`}
            </p>

            {report.errors.length > 0 && (
              <div className="import-issues">
                <h4>Rows skipped ({report.errors.length})</h4>
                <ul>
                  {report.errors.map((issue, index) => (
                    <li key={`error-${issue.row}-${index}`}>
                      Row {issue.row}: {issue.message}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {report.warnings.length > 0 && (
              <div className="import-issues">
                <h4>Warnings ({report.warnings.length})</h4>
                <ul>
                  {report.warnings.map((issue, index) => (
                    <li key={`warning-${issue.row}-${index}`}>
                      Row {issue.row}: {issue.message}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {!report.dry_run && report.valid_rows > 0 && (
              <p>
                <AppLink to="/" className="button button--secondary">
                  View library
                </AppLink>
              </p>
            )}
          </section>
        )}
      </div>

      <div className="panel-card">
        <p className="eyebrow">Goodreads</p>
        <h2>Export Goodreads CSV</h2>
        <p className="panel-intro">
          Download the active profile’s books, ratings, reviews, dates, and shelves as a
          Goodreads-compatible CSV. Import it into Goodreads or keep it with your backups.
        </p>

        <div className="download-action">
          <a
            href={`/api/export/goodreads?profile_id=${profileId}`}
            className="button button--secondary"
            download
          >
            Download Goodreads CSV
          </a>
          <p className="field-hint">
            Goodreads has only three exclusive shelves, so On hold and Dropped export as
            to-read. Use the ZIP backup for a lossless copy of every status.
          </p>
        </div>
      </div>
    </div>
  )
}
