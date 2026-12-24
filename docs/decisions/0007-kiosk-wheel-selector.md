# ADR 0007 — Kiosk 3D cover-wheel selector

- **Status:** Accepted
- **Date:** 2026-12-23
- **Deciders:** Owner, Agent
- **Related:** M3.5 roadmap, ADR 0002 frontend, ADR 0004 History API routing

## Context

Owner UI direction after M3: a Spotify-playlist/kiosk-style circular selector
where covers are visible left and right of a large center book, and dragging
horizontally spins the "wheel" with z-depth. The owner answered four design
questions (2026-12-23):

1. **Placement:** Library **List | Wheel** toggle (same filters/search/header).
2. **Geometry:** circular ring with wrap-around (last connects to first).
3. **Selection/open:** drag/arrows rotate, center selects; click a side cover
   to spin it to center; click center/Enter/Open button opens `/books/:id`.
4. **Data:** wheel requests all filtered results up to API limit 200; list
   keeps 12-per-page Load more.

## Decision

Add a dependency-free `WheelSelector` component used by `LibraryPage` when
`viewMode === 'wheel'`:
- **Ring math:** arbitrary continuous `position`; for each rendered book
  `offset = circularOffset(index - position, count)` (shortest signed distance,
  wrap-around). Only up to 9 nearby indices are rendered for large libraries.
- **3D layout:** CSS `perspective` stage; each card transform combines
  `translateX(offset * --wheel-x) translateZ(-|offset| * --wheel-z)
  rotateY(offset * --wheel-angle) scale(...)` with opacity and z-index falling
  off by depth; responsive CSS variables for narrow screens; single `--radius`
  token reused.
- **Interaction:** pointer down/move/up on the stage with pointer capture
  (guarded for jsdom), 6 px drag threshold, horizontal drag maps to ring
  position, velocity-projected snap with cubic ease-out via
  `requestAnimationFrame`, reduced-motion snaps instantly, pointer cancel
  snaps. Keyboard on the focusable stage: ArrowLeft/Right step, Home/End jump,
  Enter opens selected. Previous/Next buttons and an `Open book details` link
  plus a live selected-book panel provide accessible alternatives.
- **Clicks:** pointer release without drag selects/opens by target index;
  synthesized keyboard/AT clicks (`detail === 0`) follow the same rule; side
  covers spin to center without opening; center cover opens.
- **Data:** wheel mode calls `listBooks({...filters, skip: 0, limit: 200})` and
  hides Load more; list mode is unchanged. Switching view clears current rows
  and shows loading while refetching. Wheel remounts (`key` on filters) at
  center on filter changes.
- **No new dependency**; no WebGL/Three.js; no backend changes.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| CSS 3D ring + pointer events (chosen) | Lightweight, testable, accessible controls, no deps | Snapping/velocity math maintained by us | Chosen |
| WebGL/Three.js ring | Richer lighting/physics | Large dependency, heavier mobile cost, harder a11y/tests | Overkill |
| `scroll-snap` horizontal carousel | Native scrolling | Hard to get true wrap-around/ring z-depth | Chosen ring is more faithful |
| Dedicated `/browse` page | Full kiosk layout freedom | Extra route; filters/header duplicated | Owner chose List | Wheel toggle |

## Consequences

- **Positive:** kiosk-like browsing on the existing library with cover
  placeholders/onError fallback, keyboard/wrap/reduced-motion support,
  drag-inertia feel, filtered results, no dependencies, existing list remains
  available for dense/accessible browsing.
- **Negative / trade-offs:** wheel only covers up to 200 filtered books (API
  cap); animation state imperatively updates React position on each frame
  (fine for small DOM window); custom pointer math needs browser QA; no
  mouse-wheel/trackpad spin mapping yet (drag/touch/keyboard/buttons only);
  no infinite virtualization beyond 200.
- **Follow-ups:** optional mouse wheel/Shift+wheel or trackpad support; show
  reading-status badge on covers; cover images preloading strategy; browser
  QA/axe pass in M5.
- **Revisit when:** library size exceeds 200 in wheel or richer 3D effects are
  requested.

## Verification

- 4 `wheel.ts` helper assertions (circular offsets, wrap, 9-card render
  window), 3 WheelSelector component tests (center open, side spin-select,
  keyboard/wrap/next, drag snap with inertia delay), and App test covering
  List→Wheel toggle, `limit=200` request, selected info/Open link navigation,
  and list reload.
- Frontend gate: strict typecheck, oxlint clean, **42 tests across 7 files**,
  production build 79.79 KB gzip JS / 3.55 KB gzip CSS; backend unchanged (63
  tests).
