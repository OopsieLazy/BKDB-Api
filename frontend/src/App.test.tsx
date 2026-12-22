import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import {
  createBook,
  deleteBook,
  listAuthors,
  listBooks,
  listDewey,
  updateBook,
} from './api'
import type { Author, Book, DeweyClass } from './types'

vi.mock('./api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./api')>()
  return {
    ...actual,
    listBooks: vi.fn(),
    listAuthors: vi.fn(),
    listDewey: vi.fn(),
    createBook: vi.fn(),
    updateBook: vi.fn(),
    deleteBook: vi.fn(),
  }
})

const mockedListBooks = vi.mocked(listBooks)
const mockedListAuthors = vi.mocked(listAuthors)
const mockedListDewey = vi.mocked(listDewey)
const mockedCreateBook = vi.mocked(createBook)
const mockedUpdateBook = vi.mocked(updateBook)
const mockedDeleteBook = vi.mocked(deleteBook)

const dewey: DeweyClass[] = [
  {
    id: 500,
    code: '500',
    label: 'Science',
    divisions: [{ id: 510, code: '510', label: 'Mathematics', class_id: 500 }],
  },
  {
    id: 800,
    code: '800',
    label: 'Literature',
    divisions: [
      { id: 810, code: '810', label: 'American Literature in English', class_id: 800 },
    ],
  },
]

const authors: Author[] = [
  { id: 1, name: 'Steven Strogatz' },
  { id: 2, name: 'Ursula K. Le Guin' },
]

const joy: Book = {
  id: 1,
  title: 'The Joy of x',
  synopsis: 'A guided tour of math.',
  date_published: '2012-10-02',
  author: { id: 1, name: 'Steven Strogatz' },
  division: { id: 510, code: '510', label: 'Mathematics', class_id: 500 },
  created_at: '2026-12-21T10:00:00',
  updated_at: null,
}

const dune: Book = {
  id: 2,
  title: 'Dune',
  synopsis: 'Desert planet.',
  date_published: null,
  author: { id: 3, name: 'Frank Herbert' },
  division: { id: 510, code: '510', label: 'Mathematics', class_id: 500 },
  created_at: '2026-12-22T09:00:00',
  updated_at: null,
}

beforeEach(() => {
  vi.clearAllMocks()
  mockedListDewey.mockResolvedValue(dewey)
  mockedListAuthors.mockResolvedValue(authors)
  mockedListBooks.mockResolvedValue([joy])
})

describe('Bookshelf App', () => {
  it('loads the library, fills filters, and shows a selected book', async () => {
    const user = userEvent.setup()
    render(<App />)

    expect(screen.getByRole('heading', { name: 'Your library' })).toBeInTheDocument()
    const card = await screen.findByRole('button', { name: /The Joy of x/ })
    expect(card).toHaveAttribute('aria-pressed', 'false')

    expect(await screen.findByRole('option', { name: 'Steven Strogatz' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '510 Mathematics' })).toBeInTheDocument()

    await user.click(card)
    expect(card).toHaveAttribute('aria-pressed', 'true')
    const detail = screen.getByRole('article')
    expect(within(detail).getByRole('heading', { name: 'The Joy of x' })).toBeInTheDocument()
    expect(within(detail).getByText('by Steven Strogatz')).toBeInTheDocument()
    expect(within(detail).getByText('A guided tour of math.')).toBeInTheDocument()
    expect(within(detail).getByRole('button', { name: 'Edit book' })).toBeInTheDocument()
    expect(within(detail).getByRole('button', { name: 'Delete book' })).toBeInTheDocument()
  })

  it('searches and filters through the API and shows an empty state', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockImplementation(async (filters) =>
      filters?.search === 'dune' ? [] : [joy],
    )
    render(<App />)

    await screen.findByRole('button', { name: /The Joy of x/ })

    await user.type(screen.getByLabelText('Search'), 'dune')
    await user.click(screen.getByRole('button', { name: 'Search' }))
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ search: 'dune' }),
        expect.anything(),
      ),
    )
    expect(
      await screen.findByRole('heading', { name: 'No books match those filters' }),
    ).toBeInTheDocument()

    const searchForm = screen.getByRole('search')
    await user.click(within(searchForm).getByRole('button', { name: 'Clear filters' }))
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ search: undefined, author_id: undefined, division_id: undefined }),
        expect.anything(),
      ),
    )
    expect(await screen.findByRole('button', { name: /The Joy of x/ })).toBeInTheDocument()

    await user.selectOptions(screen.getByLabelText('Author'), '2')
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ author_id: 2 }),
        expect.anything(),
      ),
    )
  })

  it('validates the add form, creates a book, and shows it selected', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedCreateBook.mockResolvedValue(dune)
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: 'Your shelves are empty' }),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Add a book' }))
    expect(screen.getByRole('heading', { name: 'Add a book' })).toBeInTheDocument()
    const form = screen.getByRole('form', { name: 'Add a book' })

    await user.click(within(form).getByRole('button', { name: 'Add book' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Please fix the highlighted fields.')
    expect(screen.getByText('Enter a title.')).toBeInTheDocument()
    expect(screen.getByText('Enter an author.')).toBeInTheDocument()
    expect(screen.getByText('Choose a Dewey division.')).toBeInTheDocument()

    await user.type(within(form).getByLabelText('Title'), 'Dune')
    await user.type(within(form).getByLabelText('Author'), 'Frank Herbert')
    await user.selectOptions(within(form).getByLabelText('Dewey division'), '510')
    await user.type(within(form).getByLabelText('Synopsis (optional)'), 'Desert planet.')
    await user.click(within(form).getByRole('button', { name: 'Add book' }))

    await waitFor(() =>
      expect(mockedCreateBook).toHaveBeenCalledWith({
        title: 'Dune',
        author_name: 'Frank Herbert',
        division_id: 510,
        date_published: null,
        synopsis: 'Desert planet.',
      }),
    )
    expect(await screen.findByRole('heading', { name: 'Dune' })).toBeInTheDocument()
    expect(screen.getByText('Added “Dune” to your library.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Dune/ })).toHaveAttribute('aria-pressed', 'true')
  })

  it('shows a server error in the form and keeps the draft', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedCreateBook.mockRejectedValue(new Error('title: String should have at least 1 character'))
    render(<App />)
    await screen.findByRole('heading', { name: 'Your shelves are empty' })

    await user.click(screen.getByRole('button', { name: 'Add a book' }))
    const form = screen.getByRole('form', { name: 'Add a book' })
    await user.type(within(form).getByLabelText('Title'), 'Dune')
    await user.type(within(form).getByLabelText('Author'), 'Frank Herbert')
    await user.selectOptions(within(form).getByLabelText('Dewey division'), '510')
    await user.click(within(form).getByRole('button', { name: 'Add book' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'title: String should have at least 1 character',
    )
    expect(within(form).getByLabelText('Title')).toHaveValue('Dune')
  })

  it('edits a selected book and updates the library list', async () => {
    const user = userEvent.setup()
    const updated = {
      ...joy,
      title: 'The Joy of X',
      updated_at: '2026-12-22T09:00:00',
    }
    mockedUpdateBook.mockResolvedValue(updated)
    render(<App />)

    await user.click(await screen.findByRole('button', { name: /The Joy of x/ }))
    await user.click(screen.getByRole('button', { name: 'Edit book' }))

    const form = screen.getByRole('form', { name: 'Edit book' })
    const titleInput = within(form).getByLabelText('Title')
    expect(titleInput).toHaveValue('The Joy of x')

    await user.clear(titleInput)
    await user.type(titleInput, 'The Joy of X')
    await user.click(within(form).getByRole('button', { name: 'Save changes' }))

    await waitFor(() =>
      expect(mockedUpdateBook).toHaveBeenCalledWith(
        1,
        expect.objectContaining({
          title: 'The Joy of X',
          author_name: 'Steven Strogatz',
          division_id: 510,
        }),
      ),
    )
    expect(await screen.findByRole('heading', { name: 'The Joy of X' })).toBeInTheDocument()
    expect(screen.getByText('Saved changes to “The Joy of X”.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /The Joy of X/ })).toBeInTheDocument()
  })

  it('requires confirmation before deleting a book', async () => {
    const user = userEvent.setup()
    mockedDeleteBook.mockResolvedValue(undefined)
    render(<App />)

    await user.click(await screen.findByRole('button', { name: /The Joy of x/ }))
    await user.click(screen.getByRole('button', { name: 'Delete book' }))

    const group = screen.getByRole('group', { name: 'Confirm delete' })
    expect(within(group).getByText('Delete “The Joy of x” permanently?')).toBeInTheDocument()
    expect(mockedDeleteBook).not.toHaveBeenCalled()

    await user.click(within(group).getByRole('button', { name: 'Confirm delete' }))
    await waitFor(() => expect(mockedDeleteBook).toHaveBeenCalledWith(1))
    expect(
      await screen.findByRole('heading', { name: 'Your shelves are empty' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Deleted “The Joy of x” from your library.')).toBeInTheDocument()
  })

  it('loads additional books in pages with Load more', async () => {
    const user = userEvent.setup()
    const many: Book[] = Array.from({ length: 13 }, (_, index) => ({
      ...joy,
      id: index + 1,
      title: `Book ${String(index + 1).padStart(2, '0')}`,
    }))
    mockedListBooks.mockImplementation(async (filters = {}) => {
      const skip = filters.skip ?? 0
      const limit = filters.limit ?? 13
      return many.slice(skip, skip + limit)
    })
    render(<App />)

    expect(await screen.findByRole('button', { name: /Book 01/ })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Book 13/ })).not.toBeInTheDocument()
    expect(screen.getByText('Showing 12 books')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Load more books' }))
    expect(await screen.findByRole('button', { name: /Book 13/ })).toBeInTheDocument()
    expect(screen.getByText('13 books')).toBeInTheDocument()
    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: 'Load more books' }),
      ).not.toBeInTheDocument(),
    )
    expect(mockedListBooks).toHaveBeenLastCalledWith(
      expect.objectContaining({ skip: 12, limit: 13 }),
      expect.anything(),
    )
  })

  it('shows a load error with a working retry', async () => {
    const user = userEvent.setup()
    mockedListBooks
      .mockRejectedValueOnce(new Error('Could not reach the library server. Is the API running?'))
      .mockResolvedValue([joy])
    render(<App />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not reach the library server. Is the API running?',
    )
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('button', { name: /The Joy of x/ })).toBeInTheDocument()
    expect(mockedListBooks).toHaveBeenCalledTimes(2)
  })
})
