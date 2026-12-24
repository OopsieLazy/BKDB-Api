import type { AnchorHTMLAttributes, MouseEvent } from 'react'
import { useAppNavigate } from '../router'

interface AppLinkProps extends Omit<AnchorHTMLAttributes<HTMLAnchorElement>, 'href'> {
  to: string
}

/**
 * Real anchor for app navigation: left-click uses the in-app History router,
 * while modifiers/right-click/new-tab keep normal browser behavior.
 */
export function AppLink({ to, onClick, ...rest }: AppLinkProps) {
  const navigate = useAppNavigate()

  function handleClick(event: MouseEvent<HTMLAnchorElement>) {
    onClick?.(event)
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return
    }
    event.preventDefault()
    navigate(to)
  }

  return <a href={to} onClick={handleClick} {...rest} />
}
