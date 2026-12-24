import { createBook } from '../api'
import { AppLink } from '../components/AppLink'
import { BookForm } from '../components/BookForm'
import { useAppNavigate } from '../router'
import type { Book, BookInput, DeweyClass } from '../types'

interface NewBookPageProps {
  dewey: DeweyClass[]
  deweyLoading: boolean
  profileId: number
  onCreated: (book: Book) => void
}

export function NewBookPage({
  dewey,
  deweyLoading,
  profileId,
  onCreated,
}: NewBookPageProps) {
  const navigate = useAppNavigate()

  async function handleSubmit(input: BookInput) {
    const created = await createBook(input, profileId)
    onCreated(created)
  }

  return (
    <div className="page">
      <p>
        <AppLink to="/" className="back-link">
          ← Back to library
        </AppLink>
      </p>
      <BookForm
        mode="add"
        dewey={dewey}
        deweyLoading={deweyLoading}
        onCancel={() => navigate('/')}
        onSubmit={handleSubmit}
      />
    </div>
  )
}
