import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import {
  createBook,
  createProfile,
  deleteBook,
  deleteCover,
  deleteProfile,
  getBook,
  importGoodreads,
  listAuthors,
  listBooks,
  listDewey,
  listProfiles,
  listTags,
  lookupBooksByTitleAuthor,
  lookupIsbn,
  updateBook,
  updateProfile,
  updateReading,
  uploadCover,
} from './api'
import type {
  Author,
  Book,
  BookLookupCandidate,
  DeweyClass,
  IsbnLookup,
  Profile,
  Reading,
  Tag,
} from './types'

vi.mock('./api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./api')>()
  return {
    ...actual,
    listBooks: vi.fn(),
    listAuthors: vi.fn(),
    listDewey: vi.fn(),
    listProfiles: vi.fn(),
    listTags: vi.fn(),
    createProfile: vi.fn(),
    updateProfile: vi.fn(),
    deleteProfile: vi.fn(),
    getBook: vi.fn(),
    createBook: vi.fn(),
    updateBook: vi.fn(),
    deleteBook: vi.fn(),
    uploadCover: vi.fn(),
    deleteCover: vi.fn(),
    lookupIsbn: vi.fn(),
    lookupBooksByTitleAuthor: vi.fn(),
    updateReading: vi.fn(),
    importGoodreads: vi.fn(),
  }
})

const mockedListBooks = vi.mocked(listBooks)
const mockedListAuthors = vi.mocked(listAuthors)
const mockedListDewey = vi.mocked(listDewey)
const mockedListProfiles = vi.mocked(listProfiles)
const mockedListTags = vi.mocked(listTags)
const mockedCreateProfile = vi.mocked(createProfile)
const mockedUpdateProfile = vi.mocked(updateProfile)
const mockedDeleteProfile = vi.mocked(deleteProfile)
const mockedGetBook = vi.mocked(getBook)
const mockedCreateBook = vi.mocked(createBook)
const mockedUpdateBook = vi.mocked(updateBook)
const mockedDeleteBook = vi.mocked(deleteBook)
const mockedUploadCover = vi.mocked(uploadCover)
const mockedDeleteCover = vi.mocked(deleteCover)
const mockedLookupIsbn = vi.mocked(lookupIsbn)
const mockedLookupBooksByTitleAuthor = vi.mocked(lookupBooksByTitleAuthor)
const mockedUpdateReading = vi.mocked(updateReading)
const mockedImportGoodreads = vi.mocked(importGoodreads)

function makeReading(overrides: Partial<Reading> = {}): Reading {
  return {
    status: 'want_to_read',
    rating: null,
    review: null,
    private_notes: null,
    date_added: null,
    date_started: null,
    date_read: null,
    current_page: null,
    owned_copies: 1,
    read_count: 0,
    shelves: [],
    updated_at: null,
    ...overrides,
  }
}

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

const ownerProfile: Profile = {
  id: 1,
  name: 'Owner',
  created_at: '2026-12-21T10:00:00',
  is_default: true,
}

const alexProfile: Profile = {
  id: 2,
  name: 'Alex',
  created_at: '2026-12-23T10:00:00',
  is_default: false,
}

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
  home_room: null,
  home_shelf: null,
  home_box: null,
  tags: [],
  goodreads_book_id: null,
  reading: makeReading(),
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
  home_room: null,
  home_shelf: null,
  home_box: null,
  tags: [],
  goodreads_book_id: null,
  reading: makeReading(),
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
  home_room: null,
  home_shelf: null,
  home_box: null,
  tags: [],
  synopsis: 'Two teens are chosen to glean.',
  reading: makeReading({ status: 'read', rating: 4, shelves: ['favorites'] }),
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

const editionCandidates: BookLookupCandidate[] = [
  lookupMetadata,
  {
    title: 'Dune',
    author_name: 'Frank Herbert',
    synopsis: null,
    date_published: null,
    publisher: null,
    page_count: null,
    isbn_10: null,
    isbn_13: null,
    cover_url: null,
    source: 'google_books',
  },
]

beforeEach(() => {
  window.history.replaceState(null, '', '/')
  window.localStorage.clear()
  vi.resetAllMocks()
  mockedListDewey.mockResolvedValue(dewey)
  mockedListAuthors.mockResolvedValue(authors)
  mockedListProfiles.mockResolvedValue([ownerProfile])
  mockedListTags.mockResolvedValue([])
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

  it('switches to the wheel view and requests all filtered books up to 200', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([joy, dune])
    render(<App />)

    await screen.findByRole('link', { name: /The Joy of x/ })
    expect(screen.getByRole('button', { name: 'Wheel' })).toHaveAttribute(
      'aria-pressed',
      'false',
    )
    await user.click(screen.getByRole('button', { name: 'Wheel' }))
    expect(screen.getByRole('button', { name: 'Wheel' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ limit: 200, skip: 0 }),
        expect.anything(),
      ),
    )
    expect(
      await screen.findByRole('region', { name: 'Book cover wheel' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'The Joy of x' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open book details' })).toHaveAttribute(
      'href',
      '/books/1',
    )

    await user.click(screen.getByRole('button', { name: 'Next book' }))
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Dune' })).toBeInTheDocument(),
    )
    await user.click(screen.getByRole('link', { name: 'Open book details' }))
    expect(window.location.pathname).toBe('/books/2')
    expect(await screen.findByRole('article')).toHaveTextContent('Dune')

    // Back to list mode requests the normal page size.
    window.history.replaceState(null, '', '/')
    window.dispatchEvent(new PopStateEvent('popstate'))
    await screen.findByRole('link', { name: /The Joy of x/ })
    await user.click(screen.getByRole('button', { name: 'List' }))
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ limit: 13, skip: 0 }),
        expect.anything(),
      ),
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

    await user.selectOptions(screen.getByLabelText('List'), 'read')
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ reading_status: 'read' }),
        expect.anything(),
      ),
    )
  })

  it('changes a book status from the main dashboard and saves it per profile', async () => {
    const user = userEvent.setup()
    const paused = { ...joy, reading: makeReading({ status: 'on_hold' }) }
    mockedUpdateReading.mockResolvedValue(paused)
    render(<App />)

    const statusSelect = await screen.findByLabelText('Status for The Joy of x')
    expect(statusSelect).toHaveValue('want_to_read')
    expect(
      within(statusSelect)
        .getAllByRole('option')
        .map((option) => option.textContent),
    ).toEqual(['Want to read', 'Currently reading', 'Completed', 'On hold', 'Dropped'])

    await user.selectOptions(statusSelect, 'on_hold')
    await waitFor(() =>
      expect(mockedUpdateReading).toHaveBeenCalledWith(1, { status: 'on_hold' }, 1),
    )
    await waitFor(() =>
      expect(screen.getByLabelText('Status for The Joy of x')).toHaveValue('on_hold'),
    )
  })

  it('filters the dashboard by MAL-style list and remembers it per profile', async () => {
    const user = userEvent.setup()
    render(<App />)
    await screen.findByRole('link', { name: /The Joy of x/ })

    const listSelect = screen.getByLabelText('List')
    expect(listSelect).toHaveValue('')
    await user.selectOptions(listSelect, 'dropped')
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ reading_status: 'dropped', profile_id: 1 }),
        expect.anything(),
      ),
    )
    expect(listSelect).toHaveValue('dropped')
    expect(window.localStorage.getItem('bookshelf.libraryStatus.1')).toBe('dropped')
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
        home_room: null,
        home_shelf: null,
        home_box: null,
        tags: [],
      }, 1),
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
        home_room: null,
        home_shelf: null,
        home_box: null,
        tags: [],
      }, 1),
    )
    expect(await screen.findByRole('img', { name: 'Cover of Dune' })).toBeInTheDocument()
  })

  it('finds editions by title and author and uses one to prefill the cover and ISBN', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedLookupBooksByTitleAuthor.mockResolvedValue(editionCandidates)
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

    await user.click(
      within(form).getByRole('button', { name: 'Find editions for cover & ISBN' }),
    )
    expect(screen.getByText('Enter a title first.')).toBeInTheDocument()

    await user.type(within(form).getByLabelText('Title'), 'Dune')
    await user.type(within(form).getByLabelText('Author'), 'Frank Herbert')
    await user.click(
      within(form).getByRole('button', { name: 'Find editions for cover & ISBN' }),
    )
    await waitFor(() =>
      expect(mockedLookupBooksByTitleAuthor).toHaveBeenCalledWith('Dune', 'Frank Herbert'),
    )

    const list = await within(form).findByRole('list', { name: 'Matching editions' })
    expect(within(list).getAllByRole('listitem')).toHaveLength(2)
    expect(within(list).getByText(/9780441172719/)).toBeInTheDocument()
    expect(within(list).getByText(/No ISBN listed/)).toBeInTheDocument()

    await user.click(
      within(list).getByRole('button', { name: /Use Dune edition \(1965/ }),
    )
    expect(within(form).queryByRole('list', { name: 'Matching editions' })).not.toBeInTheDocument()
    expect(within(form).getByLabelText('ISBN (optional)')).toHaveValue('9780441172719')
    expect(within(form).getByLabelText('Publisher (optional)')).toHaveValue('Chilton')
    expect(within(form).getByLabelText('Pages (optional)')).toHaveValue(412)
    expect(within(form).getByLabelText('Synopsis (optional)')).toHaveValue('Desert planet.')
    expect(within(form).getByRole('status')).toHaveTextContent('Used Open Library edition')
    expect(within(form).getByRole('img', { name: 'Cover for Dune' })).toHaveAttribute(
      'src',
      'https://covers.openlibrary.org/b/id/9-L.jpg',
    )

    await user.selectOptions(within(form).getByLabelText('Dewey division'), '510')
    await user.click(within(form).getByRole('button', { name: 'Add book' }))
    await waitFor(() =>
      expect(mockedCreateBook).toHaveBeenCalledWith(
        expect.objectContaining({
          title: 'Dune',
          author_name: 'Frank Herbert',
          isbn: '9780441172719',
          cover_url: 'https://covers.openlibrary.org/b/id/9-L.jpg',
        }),
        1,
      ),
    )
  })

  it('reports when no editions match and when the edition lookup fails', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    mockedLookupBooksByTitleAuthor.mockResolvedValueOnce([]).mockRejectedValueOnce(
      new Error('Lookup services are unavailable right now.'),
    )
    render(<App />)
    await screen.findByRole('heading', { name: 'Your shelves are empty' })

    await user.click(screen.getByRole('link', { name: 'Add a book' }))
    const form = screen.getByRole('form', { name: 'Add a book' })
    await user.type(within(form).getByLabelText('Title'), 'Unfindable')
    const findButton = within(form).getByRole('button', {
      name: 'Find editions for cover & ISBN',
    })
    await user.click(findButton)
    expect(await within(form).findByRole('status')).toHaveTextContent(
      'No matching editions found',
    )

    await user.click(findButton)
    expect(await within(form).findByRole('alert')).toHaveTextContent(
      'Lookup services are unavailable right now.',
    )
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
        1,
      ),
    )
    expect(await screen.findByRole('heading', { name: 'Scythe' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/books/5')
    const detail = screen.getByRole('article')
    expect(within(detail).getByText('813.6')).toBeInTheDocument()
    expect(within(detail).getByText('YA Fiction')).toBeInTheDocument()
    expect(within(detail).getByText('YA SHU')).toBeInTheDocument()
  })

  it('uploads and removes a local cover from the book page', async () => {
    const user = userEvent.setup()
    const uploaded = { ...joy, cover_url: '/api/covers/book-1-abc.png' }
    mockedUploadCover.mockResolvedValue(uploaded)
    mockedDeleteCover.mockResolvedValue(joy)
    render(<App />)

    await user.click(await screen.findByRole('link', { name: /The Joy of x/ }))
    const file = new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47])], 'cover.png', {
      type: 'image/png',
    })
    const input = screen.getByLabelText('Upload cover (PNG, JPEG, WebP; max 2 MB)')
    await user.upload(input, file)
    await waitFor(() => expect(mockedUploadCover).toHaveBeenCalledWith(1, file, 1))
    await waitFor(() =>
      expect(screen.getByRole('img', { name: 'Cover of The Joy of x' })).toHaveAttribute(
        'src',
        '/api/covers/book-1-abc.png',
      ),
    )

    await user.click(screen.getByRole('button', { name: 'Remove uploaded cover' }))
    await waitFor(() => expect(mockedDeleteCover).toHaveBeenCalledWith(1, 1))
    await waitFor(() =>
      expect(
        screen.queryByRole('button', { name: 'Remove uploaded cover' }),
      ).not.toBeInTheDocument(),
    )
  })

  it('saves home room, shelf, and box and shows them on book detail', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([])
    const located = {
      ...dune,
      home_room: 'Living room',
      home_shelf: 'Shelf 2',
      home_box: 'Box A',
      tags: ['favorites', 'signed copy'],
    }
    mockedCreateBook.mockResolvedValue(located)
    render(<App />)
    await screen.findByRole('heading', { name: 'Your shelves are empty' })

    await user.click(screen.getByRole('link', { name: 'Add a book' }))
    const form = screen.getByRole('form', { name: 'Add a book' })
    await user.type(within(form).getByLabelText('Title'), 'Dune')
    await user.type(within(form).getByLabelText('Author'), 'Frank Herbert')
    await user.selectOptions(within(form).getByLabelText('Dewey division'), '510')
    await user.type(within(form).getByLabelText('Home room (optional)'), 'Living room')
    await user.type(within(form).getByLabelText('Home shelf (optional)'), 'Shelf 2')
    await user.type(within(form).getByLabelText('Home box (optional)'), 'Box A')
    await user.type(within(form).getByLabelText('Tags (optional)'), 'favorites, signed copy')
    await user.click(within(form).getByRole('button', { name: 'Add book' }))

    await waitFor(() =>
      expect(mockedCreateBook).toHaveBeenCalledWith(
        expect.objectContaining({
          title: 'Dune',
          home_room: 'Living room',
          home_shelf: 'Shelf 2',
          home_box: 'Box A',
          tags: ['favorites', 'signed copy'],
        }),
        1,
      ),
    )
    const detail = await screen.findByRole('article')
    expect(within(detail).getByText('Home location')).toBeInTheDocument()
    expect(within(detail).getByText('Living room · Shelf 2 · Box A')).toBeInTheDocument()
    expect(within(detail).getByText('favorites, signed copy')).toBeInTheDocument()
  })

  it('filters the dashboard by shared library tag', async () => {
    const user = userEvent.setup()
    const tags: Tag[] = [{ id: 1, name: 'favorites' }]
    mockedListTags.mockResolvedValue(tags)
    render(<App />)
    await screen.findByRole('link', { name: /The Joy of x/ })
    await waitFor(() =>
      expect(screen.getByRole('option', { name: 'favorites' })).toBeInTheDocument(),
    )
    const tagSelect = screen.getByLabelText('Tag')
    await user.selectOptions(tagSelect, 'favorites')
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ tag: 'favorites' }),
        expect.anything(),
      ),
    )
  })

  it('updates reading state and shows it on the book page', async () => {
    const user = userEvent.setup()
    const updated = {
      ...joy,
      reading: makeReading({
        status: 'read',
        rating: 5,
        review: 'Loved it.',
        date_read: '2026-03-04',
        shelves: ['favorites'],
        updated_at: '2026-12-23T10:00:00',
      }),
    }
    mockedUpdateReading.mockResolvedValue(updated)
    render(<App />)

    await user.click(await screen.findByRole('link', { name: /The Joy of x/ }))
    await user.click(screen.getByRole('link', { name: 'Update reading' }))
    expect(window.location.pathname).toBe('/books/1/reading')

    const form = screen.getByRole('form', { name: 'Reading details' })
    await user.selectOptions(within(form).getByLabelText('Status'), 'read')
    await user.selectOptions(within(form).getByLabelText('Rating (optional)'), '5')
    await user.type(within(form).getByLabelText('Date read (optional)'), '2026-03-04')
    await user.type(within(form).getByLabelText('Shelves / tags (optional)'), 'favorites')
    await user.type(within(form).getByLabelText('Review (optional)'), 'Loved it.')
    await user.click(within(form).getByRole('button', { name: 'Save reading' }))

    await waitFor(() =>
      expect(mockedUpdateReading).toHaveBeenCalledWith(
        1,
        expect.objectContaining({
          status: 'read',
          rating: 5,
          review: 'Loved it.',
          date_read: '2026-03-04',
          shelves: ['favorites'],
        }),
        1,
      ),
    )
    expect(await screen.findByRole('heading', { name: 'The Joy of x' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/books/1')
    expect(screen.getByText('Updated reading for “The Joy of x”.')).toBeInTheDocument()
    const detail = screen.getByRole('article')
    expect(within(detail).getByText('Completed · 5/5')).toBeInTheDocument()
    expect(within(detail).getByText('Shelves: favorites')).toBeInTheDocument()
    expect(within(detail).getByText('Loved it.')).toBeInTheDocument()
  })

  it('previews and imports a Goodreads CSV from /import', async () => {
    const user = userEvent.setup()
    mockedImportGoodreads
      .mockResolvedValueOnce({
        dry_run: true,
        total_rows: 3,
        valid_rows: 2,
        skipped_rows: 1,
        created_books: 0,
        updated_books: 0,
        errors: [{ row: 4, message: 'Title is required.' }],
        warnings: [{ row: 2, message: 'Ignored invalid ISBN value.' }],
      })
      .mockResolvedValueOnce({
        dry_run: false,
        total_rows: 3,
        valid_rows: 2,
        skipped_rows: 1,
        created_books: 1,
        updated_books: 1,
        errors: [{ row: 4, message: 'Title is required.' }],
        warnings: [{ row: 2, message: 'Ignored invalid ISBN value.' }],
      })
    render(<App />)

    await user.click(screen.getByRole('link', { name: 'Import' }))
    expect(window.location.pathname).toBe('/import')
    expect(
      screen.getByRole('heading', { name: 'Import Goodreads library' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Download Goodreads CSV' })).toHaveAttribute(
      'href',
      '/api/export/goodreads?profile_id=1',
    )

    const file = new File(['Title,Author\nScythe,Neal Shusterman\n'], 'goodreads.csv', {
      type: 'text/csv',
    })
    await user.upload(screen.getByLabelText('Goodreads CSV file'), file)
    await user.selectOptions(
      screen.getByLabelText('Default Dewey division for new books'),
      '810',
    )
    await user.selectOptions(
      screen.getByLabelText('Default collection for new books'),
      'YA Fiction',
    )
    await user.click(screen.getByRole('button', { name: 'Preview import' }))
    await waitFor(() =>
      expect(mockedImportGoodreads).toHaveBeenCalledWith(expect.any(File), {
        dryRun: true,
        divisionId: 810,
        collection: 'YA Fiction',
        profileId: 1,
      }),
    )

    expect(
      await screen.findByRole('heading', { name: 'Preview only — nothing saved yet' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText('2 of 3 rows are ready to import; 1 skipped.'),
    ).toBeInTheDocument()
    expect(screen.getByText('Row 4: Title is required.')).toBeInTheDocument()
    expect(screen.getByText('Row 2: Ignored invalid ISBN value.')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Import 2 rows' }))
    await waitFor(() =>
      expect(mockedImportGoodreads).toHaveBeenLastCalledWith(expect.any(File), {
        dryRun: false,
        divisionId: 810,
        collection: 'YA Fiction',
        profileId: 1,
      }),
    )
    expect(
      await screen.findByRole('heading', { name: 'Import complete' }),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Imported 2 of 3 rows: 1 new books, 1 updated; 1 skipped.'),
    ).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'View library' })).toHaveAttribute('href', '/')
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
        1,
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
    expect(mockedGetBook).toHaveBeenCalledWith(99, expect.anything(), 1)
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

  it('switches local profiles from the header and scopes library requests', async () => {
    const user = userEvent.setup()
    mockedListProfiles.mockResolvedValue([ownerProfile, alexProfile])
    mockedListBooks.mockResolvedValue([joy])
    render(<App />)

    const switcher = screen.getByLabelText('Profile')
    await waitFor(() =>
      expect(within(switcher).getByRole('option', { name: 'Alex' })).toBeInTheDocument(),
    )
    await screen.findByRole('link', { name: /The Joy of x/ })
    expect(switcher).toHaveValue('1')

    await user.selectOptions(switcher, '2')
    await waitFor(() =>
      expect(mockedListBooks).toHaveBeenLastCalledWith(
        expect.objectContaining({ profile_id: 2 }),
        expect.anything(),
      ),
    )
    expect(switcher).toHaveValue('2')
    await waitFor(() =>
      expect(window.localStorage.getItem('bookshelf.activeProfileId')).toBe('2'),
    )
  })

  it('provides a skip link and marks the active header destination', async () => {
    const user = userEvent.setup()
    render(<App />)
    expect(screen.getByRole('link', { name: 'Skip to main content' })).toHaveAttribute(
      'href',
      '#main-content',
    )
    expect(document.getElementById('main-content')).toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'Profiles' }))
    expect(window.location.pathname).toBe('/profiles')
    expect(screen.getByRole('link', { name: 'Profiles' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(screen.getByRole('link', { name: 'Add a book' })).not.toHaveAttribute(
      'aria-current',
    )
  })

  it('adds a text-only true list view with slim rows and no covers', async () => {
    const user = userEvent.setup()
    mockedListBooks.mockResolvedValue([joy, dune])
    render(<App />)

    await screen.findByRole('link', { name: /The Joy of x/ })
    expect(document.querySelector('.book-cover')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'True list' }))
    expect(screen.getByRole('button', { name: 'True list' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    const list = await screen.findByRole('list', { name: 'Books in your library' })
    expect(within(list).getAllByRole('listitem')).toHaveLength(2)
    expect(within(list).getByRole('link', { name: /The Joy of x/ })).toHaveAttribute(
      'href',
      '/books/1',
    )
    expect(within(list).getByRole('link', { name: /Dune/ })).toHaveAttribute(
      'href',
      '/books/2',
    )
    expect(document.querySelector('.book-cover')).toBeNull()
    expect(document.querySelector('.true-list-row')).toBeInTheDocument()
    expect(screen.getByLabelText('Status for The Joy of x')).toHaveValue('want_to_read')
  })

  it('creates, switches, renames, and deletes local profiles on /profiles', async () => {
    const user = userEvent.setup()
    mockedListProfiles.mockResolvedValue([ownerProfile])
    render(<App />)

    await user.click(await screen.findByRole('link', { name: 'Profiles' }))
    expect(window.location.pathname).toBe('/profiles')
    expect(screen.getByRole('heading', { name: 'Local profiles' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Download backup (ZIP)' })).toHaveAttribute(
      'href',
      '/api/backup',
    )

    const list = screen.getByRole('list', { name: 'Profiles' })
    expect(within(list).queryByRole('button', { name: 'Delete profile' })).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Create profile' }))
    expect(screen.getByText('Enter a profile name.')).toBeInTheDocument()

    mockedCreateProfile.mockResolvedValue(alexProfile)
    await user.type(screen.getByLabelText('New profile name'), 'Alex')
    await user.click(screen.getByRole('button', { name: 'Create profile' }))
    await waitFor(() => expect(mockedCreateProfile).toHaveBeenCalledWith('Alex'))
    expect(await within(list).findByText('Alex')).toBeInTheDocument()
    expect(screen.getByText('Created profile “Alex”.')).toBeInTheDocument()

    await user.click(within(list).getByRole('button', { name: 'Use profile' }))
    await waitFor(() => expect(screen.getByLabelText('Profile')).toHaveValue('2'))
    expect(window.localStorage.getItem('bookshelf.activeProfileId')).toBe('2')

    const alexRow = within(list).getByText('Alex').closest('li')
    expect(alexRow).not.toBeNull()
    await user.click(within(alexRow as HTMLElement).getByRole('button', { name: 'Rename' }))
    const renameInput = screen.getByLabelText('Name for Alex')
    await user.clear(renameInput)
    await user.type(renameInput, 'Sam')
    mockedUpdateProfile.mockResolvedValue({ ...alexProfile, name: 'Sam' })
    await user.click(screen.getByRole('button', { name: 'Save name' }))
    await waitFor(() => expect(mockedUpdateProfile).toHaveBeenCalledWith(2, 'Sam'))

    const samRow = (await within(list).findByText('Sam')).closest('li')
    expect(samRow).not.toBeNull()
    expect(within(samRow as HTMLElement).getByText('Active')).toBeInTheDocument()
    await user.click(within(samRow as HTMLElement).getByRole('button', { name: 'Delete profile' }))
    const confirm = screen.getByRole('group', { name: 'Confirm profile delete' })
    mockedDeleteProfile.mockResolvedValue(undefined)
    await user.click(within(confirm).getByRole('button', { name: 'Confirm delete profile' }))
    await waitFor(() => expect(mockedDeleteProfile).toHaveBeenCalledWith(2))
    expect(within(list).queryByText('Sam')).not.toBeInTheDocument()
    await waitFor(() => expect(screen.getByLabelText('Profile')).toHaveValue('1'))
    expect(screen.getByText('Deleted profile “Sam” and its reading data.')).toBeInTheDocument()
  })
})
