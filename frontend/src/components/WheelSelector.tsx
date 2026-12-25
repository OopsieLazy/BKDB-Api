import { useEffect, useRef, useState } from 'react'
import type { CSSProperties, KeyboardEvent, PointerEvent } from 'react'
import { readingSummary } from '../reading'
import { shelfSummary } from '../shelving'
import { sharpCoverUrl } from '../covers'
import { circularOffset, visibleWheelIndices } from '../wheel'
import { AppLink } from './AppLink'
import type { Book } from '../types'

interface WheelSelectorProps {
  books: Book[]
  onBookOpened: (book: Book) => void
}

interface DragState {
  pointerId: number
  startX: number
  startPos: number
  moved: boolean
  lastTime: number
  velocity: number
  targetIndex: number | null
}

function prefersReducedMotion(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

function WheelCard({
  book,
  index,
  offset,
  onPointerAction,
}: {
  book: Book
  index: number
  offset: number
  onPointerAction: (index: number) => void
}) {
  const [coverFailed, setCoverFailed] = useState(false)
  const coverSrc = sharpCoverUrl(book.cover_url)
  const distance = Math.abs(offset)
  const visible = distance <= 3.25
  const isCenter = Math.round(offset) === 0 && distance < 0.5
  const style: CSSProperties = {
    transform: `translate(-50%, -50%) translateX(calc(${offset} * var(--wheel-x))) translateZ(calc(-1 * ${distance} * var(--wheel-z))) rotateY(calc(${offset} * var(--wheel-angle))) scale(${Math.max(0.8, 1 - distance * 0.08)})`,
    opacity: visible ? Math.max(0.15, 1 - distance * 0.26) : 0,
    zIndex: Math.round(100 - distance * 10),
    pointerEvents: visible ? 'auto' : 'none',
  }
  return (
    <button
      type="button"
      className={`wheel-card${isCenter ? ' is-center' : ''}`}
      style={style}
      data-wheel-index={index}
      tabIndex={-1}
      aria-label={`${book.title} by ${book.author.name}`}
      onClick={(event) => {
        // Keyboard/screen-reader synthesized clicks have detail 0; pointer
        // clicks are handled by the stage pointer up/down logic.
        if (event.detail === 0) onPointerAction(index)
      }}
    >
      <span className="wheel-cover" aria-hidden="true">
        {coverSrc && !coverFailed ? (
          <img
            src={coverSrc}
            alt=""
            draggable={false}
            decoding="async"
            onError={() => setCoverFailed(true)}
          />
        ) : (
          <span className="wheel-cover-empty">{book.division.code}</span>
        )}
      </span>
      <span className="wheel-card-title">{book.title}</span>
      <span className="wheel-card-author">{book.author.name}</span>
    </button>
  )
}

/**
 * Kiosk-style circular cover wheel. Books sit on a wrap-around ring with z
 * depth; drag horizontally with inertia/snap, use arrow/Home/End/Enter or the
 * Previous/Next/Open buttons. No dependency; CSS 3D transforms only.
 */
export function WheelSelector({ books, onBookOpened }: WheelSelectorProps) {
  const count = books.length
  const [position, setPositionState] = useState(0)
  const positionRef = useRef(0)
  const stageRef = useRef<HTMLDivElement | null>(null)
  const rafRef = useRef<number | null>(null)
  const dragRef = useRef<DragState | null>(null)
  const [dragging, setDragging] = useState(false)

  useEffect(() => {
    return () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current)
    }
  }, [])

  function updatePosition(next: number) {
    positionRef.current = next
    setPositionState(next)
  }

  function cancelAnimation() {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
  }

  function animateTo(target: number) {
    cancelAnimation()
    const start = positionRef.current
    const delta = target - start
    if (Math.abs(delta) < 0.001) {
      updatePosition(target)
      return
    }
    if (prefersReducedMotion() || typeof requestAnimationFrame === 'undefined') {
      updatePosition(target)
      return
    }
    // rAF passes its own frame timestamp, which is not guaranteed to share an
    // origin with performance.now() (notably in jsdom). Take the start time
    // from the first frame so the animation clock is always consistent.
    let startTime: number | null = null
    const duration = Math.min(420, Math.max(180, 160 + Math.abs(delta) * 45))
    const step = (now: number) => {
      if (startTime === null) startTime = now
      const elapsed = Math.max(0, now - startTime)
      const progress = Math.min(1, elapsed / duration)
      const eased = 1 - Math.pow(1 - progress, 3)
      updatePosition(start + delta * eased)
      if (progress < 1) {
        rafRef.current = requestAnimationFrame(step)
      } else {
        rafRef.current = null
        updatePosition(target)
      }
    }
    rafRef.current = requestAnimationFrame(step)
  }

  function rotateTo(index: number) {
    const current = positionRef.current
    animateTo(current + circularOffset(index - current, count))
  }

  function rotateBy(step: number) {
    animateTo(Math.round(positionRef.current) + step)
  }

  function handleCardAction(index: number) {
    const current = positionRef.current
    const delta = circularOffset(index - current, count)
    if (Math.abs(delta) < 0.25) {
      onBookOpened(books[index])
    } else {
      animateTo(current + delta)
    }
  }

  function handlePointerDown(event: PointerEvent<HTMLDivElement>) {
    if (event.button !== 0 || count === 0) return
    cancelAnimation()
    const target = (event.target as HTMLElement).closest<HTMLElement>('[data-wheel-index]')
    const targetIndex = target?.dataset.wheelIndex
      ? Number(target.dataset.wheelIndex)
      : null
    dragRef.current = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startPos: positionRef.current,
      moved: false,
      lastTime: performance.now(),
      velocity: 0,
      targetIndex,
    }
    try {
      event.currentTarget.setPointerCapture?.(event.pointerId)
    } catch {
      // jsdom/older browsers may not implement pointer capture.
    }
  }

  function handlePointerMove(event: PointerEvent<HTMLDivElement>) {
    const drag = dragRef.current
    if (!drag || drag.pointerId !== event.pointerId) return
    const dx = event.clientX - drag.startX
    if (!drag.moved) {
      if (Math.abs(dx) <= 6) return
      drag.moved = true
      setDragging(true)
    }
    const width = stageRef.current?.getBoundingClientRect().width || 760
    const spacing = Math.min(220, Math.max(96, width * 0.22))
    const next = drag.startPos - dx / spacing
    const now = performance.now()
    const dt = Math.max(1, now - drag.lastTime)
    drag.velocity = (next - positionRef.current) / dt
    drag.lastTime = now
    updatePosition(next)
  }

  function handlePointerUp(event: PointerEvent<HTMLDivElement>) {
    const drag = dragRef.current
    if (!drag || drag.pointerId !== event.pointerId) return
    dragRef.current = null
    setDragging(false)
    try {
      event.currentTarget.releasePointerCapture?.(event.pointerId)
    } catch {
      // ignore missing pointer capture
    }
    if (!drag.moved) {
      if (drag.targetIndex !== null) handleCardAction(drag.targetIndex)
      return
    }
    const recent = performance.now() - drag.lastTime < 120
    const inertia = recent ? Math.max(-3, Math.min(3, drag.velocity * 90)) : 0
    animateTo(Math.round(positionRef.current + inertia))
  }

  function handlePointerCancel() {
    if (!dragRef.current) return
    dragRef.current = null
    setDragging(false)
    animateTo(Math.round(positionRef.current))
  }

  const activeIndex = ((Math.round(position) % count) + count) % count
  const selected = books[activeIndex]
  const visible = visibleWheelIndices(count, position)

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === 'ArrowLeft') {
      event.preventDefault()
      rotateBy(-1)
    } else if (event.key === 'ArrowRight') {
      event.preventDefault()
      rotateBy(1)
    } else if (event.key === 'Home') {
      event.preventDefault()
      rotateTo(0)
    } else if (event.key === 'End') {
      event.preventDefault()
      rotateTo(count - 1)
    } else if (event.key === 'Enter') {
      event.preventDefault()
      onBookOpened(selected)
    }
  }

  return (
    <div className="wheel-shell">
      <div
        ref={stageRef}
        className={`wheel-stage${dragging ? ' is-dragging' : ''}`}
        role="region"
        aria-roledescription="carousel"
        aria-label="Book cover wheel"
        tabIndex={0}
        onKeyDown={handleKeyDown}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerCancel}
      >
        {visible.map((index) => (
          <WheelCard
            key={books[index].id}
            book={books[index]}
            index={index}
            offset={circularOffset(index - position, count)}
            onPointerAction={handleCardAction}
          />
        ))}
      </div>

      <div className="wheel-controls">
        <button
          type="button"
          className="button button--ghost"
          onClick={() => rotateBy(-1)}
          aria-label="Previous book"
        >
          ←
        </button>
        <span className="wheel-position" aria-hidden="true">
          {activeIndex + 1} / {count}
        </span>
        <button
          type="button"
          className="button button--ghost"
          onClick={() => rotateBy(1)}
          aria-label="Next book"
        >
          →
        </button>
      </div>

      <div className="wheel-info" aria-live="polite">
        <div>
          <p className="eyebrow">Selected</p>
          <h3>{selected.title}</h3>
          <p className="wheel-author">by {selected.author.name}</p>
          <p className="wheel-meta">
            {shelfSummary(selected)} · {readingSummary(selected.reading)}
          </p>
        </div>
        <AppLink
          to={`/books/${selected.id}`}
          className="button button--primary"
          onClick={() => onBookOpened(selected)}
        >
          Open book details
        </AppLink>
      </div>
      <p className="field-hint wheel-hint">
        Drag the wheel or use ← → Home End; press Enter to open the selected book. Center
        book is selected; click a side cover to spin it to the front.
      </p>
    </div>
  )
}
