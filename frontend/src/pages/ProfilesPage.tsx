import { useState } from 'react'
import type { FormEvent } from 'react'
import { createProfile, deleteProfile, errorMessage, updateProfile } from '../api'
import { AppLink } from '../components/AppLink'
import type { Profile } from '../types'

interface ProfilesPageProps {
  profiles: Profile[]
  activeProfileId: number
  onSelect: (profileId: number) => void
  onCreated: (profile: Profile) => void
  onUpdated: (profile: Profile) => void
  onDeleted: (profileId: number) => void
}

/**
 * Local profile management (M4). Profiles are names, not password accounts:
 * the catalogue is shared, while reading entries and shelves belong to one
 * profile. The default profile can be renamed but never deleted.
 */
export function ProfilesPage({
  profiles,
  activeProfileId,
  onSelect,
  onCreated,
  onUpdated,
  onDeleted,
}: ProfilesPageProps) {
  const [newName, setNewName] = useState('')
  const [createError, setCreateError] = useState<string | null>(null)
  const [creating, setCreating] = useState(false)
  const [rowError, setRowError] = useState<string | null>(null)
  const [renamingId, setRenamingId] = useState<number | null>(null)
  const [renameValue, setRenameValue] = useState('')
  const [savingId, setSavingId] = useState<number | null>(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null)
  const [deletingId, setDeletingId] = useState<number | null>(null)

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const clean = newName.trim()
    if (!clean) {
      setCreateError('Enter a profile name.')
      return
    }
    setCreating(true)
    setCreateError(null)
    try {
      const created = await createProfile(clean)
      onCreated(created)
      setNewName('')
    } catch (error) {
      setCreateError(errorMessage(error))
    } finally {
      setCreating(false)
    }
  }

  function startRename(profile: Profile) {
    setRowError(null)
    setConfirmDeleteId(null)
    setRenamingId(profile.id)
    setRenameValue(profile.name)
  }

  async function handleRename(event: FormEvent<HTMLFormElement>, profile: Profile) {
    event.preventDefault()
    const clean = renameValue.trim()
    if (!clean) {
      setRowError('Enter a profile name.')
      return
    }
    setSavingId(profile.id)
    setRowError(null)
    try {
      const updated = await updateProfile(profile.id, clean)
      onUpdated(updated)
      setRenamingId(null)
    } catch (error) {
      setRowError(errorMessage(error))
    } finally {
      setSavingId(null)
    }
  }

  async function handleDelete(profile: Profile) {
    setDeletingId(profile.id)
    setRowError(null)
    try {
      await deleteProfile(profile.id)
      onDeleted(profile.id)
      setConfirmDeleteId(null)
      if (renamingId === profile.id) setRenamingId(null)
    } catch (error) {
      setRowError(errorMessage(error))
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div className="page">
      <p>
        <AppLink to="/" className="back-link">
          ← Back to library
        </AppLink>
      </p>

      <div className="panel-card">
        <p className="eyebrow">Accounts</p>
        <h2 id="profiles-heading">Local profiles</h2>
        <p className="panel-intro">
          Profiles are local names with no passwords, meant for a private localhost library.
          The book catalogue is shared; each profile has its own reading status, ratings,
          reviews, dates, shelves, and notes.
        </p>

        <div className="download-action">
          <a href="/api/backup" className="button button--secondary" download>
            Download backup (ZIP)
          </a>
          <p className="field-hint">
            Includes the SQLite database and local cover files. Keep it private; stop the
            server before restoring a backup.
          </p>
        </div>

        <form
          className="profile-create"
          onSubmit={handleCreate}
          aria-label="Create profile"
          noValidate
        >
          <div className="field">
            <label htmlFor="new-profile-name">New profile name</label>
            <div className="lookup-row">
              <input
                id="new-profile-name"
                name="profile_name"
                maxLength={80}
                placeholder="e.g. Alex"
                value={newName}
                onChange={(event) => {
                  setNewName(event.target.value)
                  setCreateError(null)
                }}
                aria-invalid={Boolean(createError)}
                aria-describedby={createError ? 'new-profile-error' : undefined}
              />
              <button
                type="submit"
                className="button button--primary"
                disabled={creating}
              >
                {creating ? 'Creating…' : 'Create profile'}
              </button>
            </div>
            {createError && (
              <p id="new-profile-error" className="form-error" role="alert">
                {createError}
              </p>
            )}
            <p className="field-hint">
              Names are unique ignoring case. Deleting a custom profile removes only its
              reading entries and shelves; books remain. The default profile cannot be
              deleted.
            </p>
          </div>
        </form>

        {rowError && (
          <p className="form-error" role="alert">
            {rowError}
          </p>
        )}

        <ul className="profile-list" aria-label="Profiles">
          {profiles.map((profile) => {
            const isActive = profile.id === activeProfileId
            const isRenaming = renamingId === profile.id
            const isConfirmingDelete = confirmDeleteId === profile.id
            return (
              <li key={profile.id} className="profile-row">
                <div className="profile-row-main">
                  <div>
                    <span className="profile-name">{profile.name}</span>
                    <span className="profile-badges">
                      {isActive && <span className="profile-badge">Active</span>}
                      {profile.is_default && (
                        <span className="profile-badge profile-badge--muted">Default</span>
                      )}
                    </span>
                  </div>
                  {!isRenaming && (
                    <div className="profile-actions">
                      {!isActive && (
                        <button
                          type="button"
                          className="button button--secondary"
                          onClick={() => onSelect(profile.id)}
                        >
                          Use profile
                        </button>
                      )}
                      <button
                        type="button"
                        className="button button--ghost"
                        onClick={() => startRename(profile)}
                      >
                        Rename
                      </button>
                      {!profile.is_default && (
                        <button
                          type="button"
                          className="button button--danger"
                          onClick={() => {
                            setRowError(null)
                            setConfirmDeleteId(profile.id)
                          }}
                        >
                          Delete profile
                        </button>
                      )}
                    </div>
                  )}
                </div>

                {isRenaming && (
                  <form
                    className="profile-rename"
                    onSubmit={(event) => void handleRename(event, profile)}
                    aria-label={`Rename ${profile.name}`}
                    noValidate
                  >
                    <div className="field">
                      <label htmlFor={`rename-profile-${profile.id}`}>
                        Name for {profile.name}
                      </label>
                      <div className="lookup-row">
                        <input
                          id={`rename-profile-${profile.id}`}
                          maxLength={80}
                          value={renameValue}
                          onChange={(event) => {
                            setRenameValue(event.target.value)
                            setRowError(null)
                          }}
                        />
                        <button
                          type="submit"
                          className="button button--primary"
                          disabled={savingId === profile.id}
                        >
                          {savingId === profile.id ? 'Saving…' : 'Save name'}
                        </button>
                        <button
                          type="button"
                          className="button button--ghost"
                          onClick={() => setRenamingId(null)}
                          disabled={savingId === profile.id}
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  </form>
                )}

                {isConfirmingDelete && (
                  <div className="confirm-box profile-confirm" role="group" aria-label="Confirm profile delete">
                    <p>
                      Delete {profile.name}? Its reading entries and shelves will be removed;
                      books and other profiles stay.
                    </p>
                    <div className="confirm-actions">
                      <button
                        type="button"
                        className="button button--danger"
                        onClick={() => void handleDelete(profile)}
                        disabled={deletingId === profile.id}
                      >
                        {deletingId === profile.id ? 'Deleting…' : 'Confirm delete profile'}
                      </button>
                      <button
                        type="button"
                        className="button button--ghost"
                        onClick={() => setConfirmDeleteId(null)}
                        disabled={deletingId === profile.id}
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                )}
              </li>
            )
          })}
        </ul>
      </div>
    </div>
  )
}
