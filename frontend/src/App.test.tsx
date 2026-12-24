import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import {
  createBook,
  deleteBook,
  getBook,
  listAuthors,
  listBooks,
  listDewey,
  lookupIsbn,
  updateBook,
} from './api'
import type { Author, Book, DeweyClass, IsbnLookup } from './types'

vi.mock('./api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./api')>()
  return {
    ...actual,
    listBooks: vi.fn(),
    listAuthors: vi.fn(),
    listDewey: vi.fn(),
    getBook: vi.fn(),
    createBook: vi.fn(),
    updateBook: vi.fn(),
    deleteBook: vi.fn(),
    lookupIsbn: vi.fn(),
  }
})

const mockedListBooks = vi.mocked(listBooks)
const mockedListAuthors = vi.mocked(listAuthors)
const mockedListDewey = vi.mocked(listDewey)
const mockedGetBook = vi.mocked(getBook)
const mockedCreateBook = vi.mocked(createBook)
const mockedUpdateBook = vi.mocked(updateBook)
const mockedDeleteBook = vi.mocked(deleteBook)
const mockedLookupIsbn = vi.mocked(lookupIsbn)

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
  isbn_10: '0306406152',
  isbn_13: '9780306406157',
  publisher: 'Wiley',
  page_count: 316,
  cover_url: 'https://covers.openlibrary.org/b/id/12345-L.jpg',
  dewey_number: '510',
  collection: null,
  call_number: null,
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
  isbn_10: null,
  isbn_13: null,
  publisher: null,
  page_count: null,
  cover_url: null,
  dewey_number: null,
  collection: null,
  call_number: null,
  author: { id: 3, name: 'Frank Herbert' },
  division: { id: 510, code: '510', label: 'Mathematics', class_id: 500 },
  created_at: '2026-12-22T09:00:00',
  updated_at: null,
}

const scythe: Book = {
  ...dune,
  id: 5,
  title: 'Scythe',
  author: { id: 4, name: 'Neal Shusterman' },
  division: { id: 810, code: '810', label: 'American Literature in English', class_id: 800 },
  dewey_number: '813.6',
  collection: 'YA Fiction',
  call_number: 'YA SHU',
  synopsis: 'Two teens are chosen to glean.',
}

const lookupMetadata: IsbnLookup = {
  title: 'Dune',
  author_name: 'Frank Herbert',
  synopsis: 'Desert planet.',
  date_published: '1965-08-01',
  publisher: 'Chilton',
  page_count: 412,
  isbn_10: '0441172717',
  isbn_13: '9780441172719',
  cover_url: 'https://covers.openlibrary.org/b/id/9-L.jpg',
  source: 'open_library',
}

beforeEach(() => {
  window.history.replaceState(null, '', '/')
  vi.resetAllMocks()
  mockedListDewey.mockResolvedValue(dewey)
  mockedListAuthors.mockResolvedValue(authors)
  mockedListBooks.mockResolvedValue([joy])
  mockedGetBook.mockResolvedValue(joy)
})

describe('Bookshelf App with routed pages', () => {
  it('lists the library as real book links and opens /books/:id details', async () => {
    const user = userEvent.setup()
    render(<App />)

    expect(screen.getByRole('heading', { name: 'Your library' })).toBeInTheDocument()
    const card = await screen.findByRole('link', { name: /The Joy of x/ })
    expect(card).toHaveAttribute('href', '/books/1')

    expect(await screen.findByRole('option', { name: 'Steven Strogatz' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '510 Mathematics' })).toBeInTheDocument()

    await user.click(card)
    expect(window.location.pathname).toBe('/books/1')
    const detail = screen.getByRole('article')
    expect(within(detail).getByRole('heading', { name: 'The Joy of x' })).toBeInTheDocument()
    expect(within(detail).getByText('by Steven Strogatz')).toBeInTheDocument()
    expect(within(detail).getByText('A guided tour of math.')).toBeInTheDocument()
    expect(within(detail).getByText('9780306406157')).toBeInTheDocument()
    expect(within(detail).getByText('510')).toBeInTheDocument()
    expect(
      within(detail).getByRole('img', { name: 'Cover of The Joy of x' }),
    ).toHaveAttribute('src', 'https://covers.openlibrary.org/b/id/12345-L.jpg')
    expect(within(detail).getByRole('link', { name: 'Edit book' })).toHaveAttribute(
      'href',
      '/books/1/edit',
    )
    expect(within(detail).getByRole('button', { name: 'Delete book' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: '← Back to library' })).toHaveAttribute(
      'href',
      '/',
    )
  })

  it('searches and filters through the API and shows an empty state', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockImplementation(async (filters) =>
      filters?.search === 'dune' ? [] : [joy],
    )
    render(<App />)

    await screen.findByRole('link', { name: /The Joy of x/ })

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
    expect(await screen.findByRole('link', { name: /The Joy of x/ })).toBeInTheDocument()

    await user.selectOptions(screen.getByLabelText('Author'), '2')
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ author_id: 2 }),
        expect.anything(),
      ),
    )

    await user.selectOptions(screen.getByLabelText('Collection'), 'YA Fiction')
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ collection: 'YA Fiction' }),
        expect.anything(),
      ),
    )
  })

  it('navigates to /books/new, validates, creates a book, and opens its page', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedCreateBook.mockResolvedValue(dune)
    render(<App />)

    expect(
      await screen.findByRole('heading', { name: 'Your shelves are empty' }),
    ).toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'Add a book' }))
    expect(window.location.pathname).toBe('/books/new')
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
        isbn: null,
        publisher: null,
        page_count: null,
        cover_url: null,
        dewey_number: null,
        collection: null,
        call_number: null,
      }),
    )
    expect(await screen.findByRole('heading', { name: 'Dune' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/books/2')
    expect(screen.getByText('Added “Dune” to your library.')).toBeInTheDocument()
    expect(mockedGetBook).not.toHaveBeenCalled()
  })

  it('looks up an ISBN and prefills metadata and cover before saving', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedLookupIsbn.mockResolvedValue(lookupMetadata)
    mockedCreateBook.mockResolvedValue({
      ...dune,
      synopsis: 'Desert planet.',
      date_published: '1965-08-01',
      isbn_10: '0441172717',
      isbn_13: '9780441172719',
      publisher: 'Chilton',
      page_count: 412,
      cover_url: 'https://covers.openlibrary.org/b/id/9-L.jpg',
    })
    render(<App />)
    await screen.findByRole('heading', { name: 'Your shelves are empty' })

    await user.click(screen.getByRole('link', { name: 'Add a book' }))
    const form = screen.getByRole('form', { name: 'Add a book' })
    await user.click(within(form).getByRole('button', { name: 'Look up ISBN' }))
    expect(screen.getByText('Enter an ISBN first.')).toBeInTheDocument()

    await user.type(within(form).getByLabelText('ISBN (optional)'), '978-0-441-17271-9')
    await user.click(within(form).getByRole('button', { name: 'Look up ISBN' }))
    await waitFor(() => expect(mockedLookupIsbn).toHaveBeenCalledWith('978-0-441-17271-9'))

    await waitFor(() => expect(within(form).getByLabelText('Title')).toHaveValue('Dune'))
    expect(within(form).getByLabelText('Author')).toHaveValue('Frank Herbert')
    expect(within(form).getByLabelText('Publisher (optional)')).toHaveValue('Chilton')
    expect(within(form).getByLabelText('Pages (optional)')).toHaveValue(412)
    expect(within(form).getByLabelText('Publication date (optional)')).toHaveValue('1965-08-01')
    expect(within(form).getByLabelText('Synopsis (optional)')).toHaveValue('Desert planet.')
    expect(within(form).getByLabelText('ISBN (optional)')).toHaveValue('9780441172719')
    expect(within(form).getByRole('status')).toHaveTextContent('Found on Open Library')
    expect(within(form).getByRole('img', { name: 'Cover for Dune' })).toHaveAttribute(
      'src',
      'https://covers.openlibrary.org/b/id/9-L.jpg',
    )

    await user.selectOptions(within(form).getByLabelText('Dewey division'), '510')
    await user.click(within(form).getByRole('button', { name: 'Add book' }))
    await waitFor(() =>
      expect(mockedCreateBook).toHaveBeenCalledWith({
        title: 'Dune',
        author_name: 'Frank Herbert',
        division_id: 510,
        date_published: '1965-08-01',
        synopsis: 'Desert planet.',
        isbn: '9780441172719',
        publisher: 'Chilton',
        page_count: 412,
        cover_url: 'https://covers.openlibrary.org/b/id/9-L.jpg',
        dewey_number: null,
        collection: null,
        call_number: null,
      }),
    )
    expect(await screen.findByRole('img', { name: 'Cover of Dune' })).toBeInTheDocument()
  })

  it('files Scythe under Dewey 813.6, YA Fiction, and YA SHU via suggestion', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedCreateBook.mockResolvedValue(scythe)
    render(<App />)
    await screen.findByRole('heading', { name: 'Your shelves are empty' })

    await user.click(screen.getByRole('link', { name: 'Add a book' }))
    const form = screen.getByRole('form', { name: 'Add a book' })
    await user.type(within(form).getByLabelText('Title'), 'Scythe')
    await user.type(within(form).getByLabelText('Author'), 'Neal Shusterman')
    await user.selectOptions(within(form).getByLabelText('Dewey division'), '510')
    await user.type(within(form).getByLabelText('Dewey number (optional)'), '813.6')
    await user.click(within(form).getByRole('button', { name: 'Add book' }))
    expect(screen.getByText('Dewey number must belong to the chosen division.')).toBeInTheDocument()

    await user.selectOptions(within(form).getByLabelText('Dewey division'), '810')
    await user.selectOptions(within(form).getByLabelText('Collection (optional)'), 'YA Fiction')
    await user.click(within(form).getByRole('button', { name: 'Suggest call code' }))
    expect(within(form).getByLabelText('Shelf call number (optional)')).toHaveValue('YA SHU')
    await user.click(within(form).getByRole('button', { name: 'Add book' }))

    await waitFor(() =>
      expect(mockedCreateBook).toHaveBeenCalledWith(
        expect.objectContaining({
          title: 'Scythe',
          author_name: 'Neal Shusterman',
          division_id: 810,
          dewey_number: '813.6',
          collection: 'YA Fiction',
          call_number: 'YA SHU',
        }),
      ),
    )
    expect(await screen.findByRole('heading', { name: 'Scythe' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/books/5')
    const detail = screen.getByRole('article')
    expect(within(detail).getByText('813.6')).toBeInTheDocument()
    expect(within(detail).getByText('YA Fiction')).toBeInTheDocument()
    expect(within(detail).getByText('YA SHU')).toBeInTheDocument()
  })

  it('shows a server error in the form and keeps the draft', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedCreateBook.mockRejectedValue(new Error('title: String should have at least 1 character'))
    render(<App />)
    await screen.findByRole('heading', { name: 'Your shelves are empty' })

    await user.click(screen.getByRole('link', { name: 'Add a book' }))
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

  it('opens /books/:id/edit, saves changes, and returns to the book page', async () => {
    const user = userEvent.setup()
    const updated = {
      ...joy,
      title: 'The Joy of X',
      updated_at: '2026-12-22T09:00:00',
    }
    mockedUpdateBook.mockResolvedValue(updated)
    render(<App />)

    await user.click(await screen.findByRole('link', { name: /The Joy of x/ }))
    await user.click(screen.getByRole('link', { name: 'Edit book' }))
    expect(window.location.pathname).toBe('/books/1/edit')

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
    expect(window.location.pathname).toBe('/books/1')
    expect(screen.getByText('Saved changes to “The Joy of X”.')).toBeInTheDocument()
    expect(mockedGetBook).not.toHaveBeenCalled()
  })

  it('requires confirmation before deleting and returns to the library', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockReset()
    mockedListBooks.mockResolvedValueOnce([joy]).mockResolvedValue([])
    mockedDeleteBook.mockResolvedValue(undefined)
    render(<App />)

    await user.click(await screen.findByRole('link', { name: /The Joy of x/ }))
    await user.click(screen.getByRole('button', { name: 'Delete book' }))

    const group = screen.getByRole('group', { name: 'Confirm delete' })
    expect(within(group).getByText('Delete “The Joy of x” permanently?')).toBeInTheDocument()
    expect(mockedDeleteBook).not.toHaveBeenCalled()

    await user.click(within(group).getByRole('button', { name: 'Confirm delete' }))
    await waitFor(() => expect(mockedDeleteBook).toHaveBeenCalledWith(1))
    expect(window.location.pathname).toBe('/')
    expect(
      await screen.findByRole('heading', { name: 'Your shelves are empty' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Deleted “The Joy of x” from your library.')).toBeInTheDocument()
  })

  it('deep-links /books/:id by fetching the book when it is not cached', async () => {
    window.history.replaceState(null, '', '/books/99')
    mockedGetBook.mockResolvedValue(dune)
    render(<App />)

    expect(await screen.findByRole('heading', { name: 'Dune' })).toBeInTheDocument()
    expect(mockedGetBook).toHaveBeenCalledWith(99, expect.anything())
    expect(mockedListBooks).not.toHaveBeenCalled()
    expect(screen.getByRole('link', { name: '← Back to library' })).toHaveAttribute(
      'href',
      '/',
    )
  })

  it('shows a deep-link load error with a working retry', async () => {
    const user = userEvent.setup()
    window.history.replaceState(null, '', '/books/404')
    mockedGetBook.mockRejectedValueOnce(new Error('Book not found.')).mockResolvedValue(dune)
    render(<App />)

    expect(await screen.findByRole('heading', { name: 'Could not load this book' })).toBeInTheDocument()
    expect(screen.getByRole('alert')).toHaveTextContent('Book not found.')
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('heading', { name: 'Dune' })).toBeInTheDocument()
    expect(mockedGetBook).toHaveBeenCalledTimes(2)
  })

  it('updates the page on browser back/forward and renders not-found routes', async () => {
    const user = userEvent.setup()
    render(<App />)
    await user.click(await screen.findByRole('link', { name: /The Joy of x/ }))
    expect(window.location.pathname).toBe('/books/1')

    act(() => {
      window.history.replaceState(null, '', '/books/new')
      window.dispatchEvent(new PopStateEvent('popstate'))
    })
    expect(window.location.pathname).toBe('/books/new')
    expect(await screen.findByRole('heading', { name: 'Add a book' })).toBeInTheDocument()

    act(() => {
      window.history.replaceState(null, '', '/missing-page')
      window.dispatchEvent(new PopStateEvent('popstate'))
    })
    expect(screen.getByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Back to library' })).toHaveAttribute('href', '/')
  })

  it('falls back to a code placeholder when a cover image fails to load', async () => {
    const user = userEvent.setup()
    render(<App />)
    await user.click(await screen.findByRole('link', { name: /The Joy of x/ }))
    const cover = screen.getByRole('img', { name: 'Cover of The Joy of x' })
    fireEvent.error(cover)
    expect(screen.queryByRole('img', { name: 'Cover of The Joy of x' })).not.toBeInTheDocument()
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

    expect(await screen.findByRole('link', { name: /Book 01/ })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /Book 13/ })).not.toBeInTheDocument()
    expect(screen.getByText('Showing 12 books')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Load more books' }))
    expect(await screen.findByRole('link', { name: /Book 13/ })).toBeInTheDocument()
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

  it('shows a library load error with a working retry', async () => {
    const user = userEvent.setup()
    mockedListBooks
      .mockRejectedValueOnce(new Error('Could not reach the library server. Is the API running?'))
      .mockResolvedValue([joy])
    render(<App />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Could not reach the library server. Is the API running?',
    )
    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByRole('link', { name: /The Joy of x/ })).toBeInTheDocument()
    expect(mockedListBooks).toHaveBeenCalledTimes(2)
  })
})
