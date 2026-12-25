import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { Book } from '../types'
import { NavigationContext } from '../router'
import { WheelSelector } from './WheelSelector'

function book(id: number, title: string, author: string): Book {
  return {
    id,
    title,
    synopsis: null,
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
    reading: {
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
    },
    author: { id, name: author },
    division: { id: 810, code: '810', label: 'American Literature in English', class_id: 800 },
    created_at: '2026-12-23T10:00:00',
    updated_at: null,
  }
}

const books = [
  book(1, 'The Joy of x', 'Steven Strogatz'),
  book(2, 'Dune', 'Frank Herbert'),
  book(3, 'Scythe', 'Neal Shusterman'),
]

function renderWheel(onOpen = vi.fn()) {
  render(
    <NavigationContext.Provider value={vi.fn()}>
      <WheelSelector books={books} onBookOpened={onOpen} />
    </NavigationContext.Provider>,
  )
  return { onOpen, wheel: screen.getByRole('region', { name: 'Book cover wheel' }) }
}

describe('WheelSelector', () => {
  it('opens the center book and rotates with previous/next and keyboard including wrap', async () => {
    const { onOpen, wheel } = renderWheel()
    expect(screen.getByRole('heading', { name: 'The Joy of x' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Open book details' })).toHaveAttribute(
      'href',
      '/books/1',
    )

    fireEvent.click(screen.getByRole('button', { name: 'The Joy of x by Steven Strogatz' }))
    expect(onOpen).toHaveBeenCalledWith(books[0])

    fireEvent.keyDown(wheel, { key: 'ArrowRight' })
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Dune' })).toBeInTheDocument(),
    )
    fireEvent.keyDown(wheel, { key: 'Enter' })
    expect(onOpen).toHaveBeenCalledWith(books[1])

    // Wrap backwards from the first book to the last.
    fireEvent.keyDown(wheel, { key: 'Home' })
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'The Joy of x' })).toBeInTheDocument(),
    )
    fireEvent.keyDown(wheel, { key: 'ArrowLeft' })
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Scythe' })).toBeInTheDocument(),
    )

    fireEvent.click(screen.getByRole('button', { name: 'Next book' }))
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'The Joy of x' })).toBeInTheDocument(),
    )
  })

  it('spins with horizontal pointer drag and selects the nearest center', async () => {
    const { wheel } = renderWheel()
    fireEvent.pointerDown(wheel, { pointerId: 1, button: 0, clientX: 520 })
    fireEvent.pointerMove(wheel, { pointerId: 1, clientX: 380 })
    await new Promise((resolve) => setTimeout(resolve, 150))
    fireEvent.pointerUp(wheel, { pointerId: 1, clientX: 380 })
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Dune' })).toBeInTheDocument(),
    )
  })

  it('clicking a side cover spins it to the center instead of opening it', async () => {
    const { onOpen } = renderWheel()
    fireEvent.click(screen.getByRole('button', { name: 'Dune by Frank Herbert' }))
    expect(onOpen).not.toHaveBeenCalled()
    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Dune' })).toBeInTheDocument(),
    )
  })
})
