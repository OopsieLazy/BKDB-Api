import { createContext, useContext } from 'react'

export type Route =
  | { name: 'library' }
  | { name: 'new-book' }
  | { name: 'import' }
  | { name: 'profiles' }
  | { name: 'book'; id: number }
  | { name: 'edit-book'; id: number }
  | { name: 'reading-book'; id: number }
  | { name: 'not-found' }

/** Match a URL pathname to one of the small set of app pages. */
export function parseRoute(pathname: string): Route {
  const path = pathname.replace(/\/+$/, '') || '/'
  if (path === '/') return { name: 'library' }
  if (path === '/books/new') return { name: 'new-book' }
  if (path === '/import') return { name: 'import' }
  if (path === '/profiles') return { name: 'profiles' }
  const editMatch = /^\/books\/(\d+)\/edit$/.exec(path)
  if (editMatch) {
    const id = Number(editMatch[1])
    return id > 0 ? { name: 'edit-book', id } : { name: 'not-found' }
  }
  const readingMatch = /^\/books\/(\d+)\/reading$/.exec(path)
  if (readingMatch) {
    const id = Number(readingMatch[1])
    return id > 0 ? { name: 'reading-book', id } : { name: 'not-found' }
  }
  const bookMatch = /^\/books\/(\d+)$/.exec(path)
  if (bookMatch) {
    const id = Number(bookMatch[1])
    return id > 0 ? { name: 'book', id } : { name: 'not-found' }
  }
  return { name: 'not-found' }
}

export const NavigationContext = createContext<(to: string) => void>(() => {})

export function useAppNavigate(): (to: string) => void {
  return useContext(NavigationContext)
}
