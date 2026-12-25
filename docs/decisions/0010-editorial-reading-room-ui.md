# ADR 0010 — Editorial reading-room visual system (M4.5 UI overhaul)

- **Status:** Accepted — palette/typography/layout remain; corner-radius and
  cover-scale decisions are superseded by ADR 0011 (square edges, larger covers)
- **Date:** 2026-12-24
- **Deciders:** Owner, Agent
- **Related:** ADR 0002 frontend, ADR 0007 kiosk wheel, ADR 0009 local
  profiles, M4.5 roadmap, `docs/STYLE.md`

## Context

By M4 the functional skeleton was complete (catalogue, ISBN/reverse lookup,
reading tracker, Goodreads import, kiosk wheel, local profiles). The owner
noted: "the ui once skeleton done will need over haul to look good, slot in
roadmap." Earlier owner UI direction was also clear: an Indigo-inspired simple
browse, flat list rows without per-book bubbles, sharp 2–6px edges, and wider
poster-like wheel covers.

The existing CSS used warm paper/green tokens and 4px corners, but typography,
hierarchy, surfaces, and the kiosk stage still felt like a functional scaffold.
M4.5 is a visual/polish pass with no backend or workflow changes.

## Decision

Keep plain CSS design tokens (no UI framework, no new dependency) and adopt an
**editorial reading-room** visual system across every page.

- **Palette & type:** warm parchment paper (`--paper`, `--surface`), deep
  forest green for primary actions/rules (`--green`, `--green-dark`,
  `--green-deep`), antique gold for metadata/eyebrows (`--gold`,
  `--gold-bright`), terracotta danger, and a subtle paper-light/green/amber
  ambient background. Display headings use the existing Palatino/Iowan/Georgia
  serif stack; body/data use the system sans stack; small labels use uppercase
  tracked sans with tabular numbers where relevant.
- **Shell:** full-width sticky translucent parchment header with a centered
  `.header-inner` matching the app column; square-ish 4px brand mark; profile
  switcher separated by a hairline; compact header buttons with
  `aria-current="page"` styling; a focus-visible skip link to `#main-content`.
  The header becomes static below 720px so the wrapped mobile header does not
  cover a third of the viewport.
- **Library/list:** centered catalogue column with editorial heading and short
  subtitle; ledger-style filter toolbar (top green rule, 5→2→1 responsive
  columns); flat bordered book list with CSS-only catalogue numbers, gold hover
  accent, larger cover thumbnails with a soft print shadow, serif titles,
  uppercase gold shelf metadata, sharp reading-status tags and two-line
  synopsis. No per-book bubbles.
- **Kiosk wheel:** dark forest "spotlight" stage with warm radial glow, vignette
  and a fine gold horizon line; cream poster cards on the dark ground, wider
  4/5 covers and a gold-rimmed center selection; rule-flanked Previous/Next
  controls; selected-book info panel with a gold left rule. Geometry,
  pointer/keyboard/inertia behavior, reduced-motion and no-dependency 3D remain
  unchanged.
- **Detail:** larger cover hero with print shadow, large editorial title and
  italic serif author, rule-bounded metadata ledger (auto-fit grid), tinted
  reading band with green rule, serif synopsis/review, quiet outline danger
  action and framed delete confirmation.
- **Forms & management:** panels get a 3px forest top rule; fields use tracked
  uppercase labels, clear focus/invalid states and slightly recessed inputs;
  edition finder, profile creation and cover preview use gold-left callout
  blocks; inline status/error messages become compact ruled banners; import
  report, edition rows and profile list share flat bordered rows.
- **Accessibility:** one `--radius: 4px` token everywhere; stronger focus rings
  (light gold on the dark wheel stage); AA-oriented dark text/action colors;
  semantic headings/landmarks/roles unchanged; added skip link, focusable main
  target, `aria-current` header state and text (not color-only) badges; reduced
  motion still disables transitions.
- **Performance:** CSS only (+~2.4 KB gzip); no runtime JS for visual effects,
  no web fonts or remote assets, no backend/migration/API changes.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Editorial reading-room CSS overhaul (chosen) | Cohesive bookish identity, sharp edges, richer hierarchy, no dependencies/assets, preserves all behavior/tests | Custom CSS to maintain; subjective look needs owner review; desktop visual pass still manual | Chosen for M4.5 |
| Keep existing minimal styles + spot fixes | Lowest risk | Would not satisfy the requested visual overhaul | Too timid |
| Add Tailwind/component library | Fast utility styling | New runtime/build dependency, class churn, ADR required; plain CSS already adequate | Unnecessary |
| Dark theme app-wide | Dramatic | Lower long-session reading comfort, clashes with paper-library identity, larger contrast audit | Rejected; dark reserved for the wheel stage |

## Consequences

- **Positive:** all routes share one confident visual language; flat catalogue
  and kiosk wheel now feel designed rather than placeholders; better hierarchy,
  hover/focus feedback, mobile wrapping and skip-link navigation; zero new
  dependencies or backend surface.
- **Negative / trade-offs:** stylesheet grew from 3.99 KB to 6.38 KB gzip;
  header is intentionally static on phones to protect viewport space; dark
  wheel stage needs light focus ring; visual taste is subjective and may get
  follow-up tweaks from the owner.
- **Follow-ups:** owner visual review/tweaks after merge; desktop/tablet and
  full axe/keyboard browser pass; optionally add screenshots/visual regression
  checks when a browser test runner is adopted (M5).
- **Revisit when:** the owner wants a different theme, a real design-system
  package, or hosted multi-user branding.

## Verification

- Frontend (Node 22.24.0): `npm run lint` clean, `npm run typecheck` clean,
  `npm run test` → **7 files, 50 tests passed** (existing 49 + skip-link/
  `aria-current` check), `npm run build` → JS `index-B_uVvvn4.js` 273.69 kB
  (82.04 kB gzip), CSS `index-CL4wtFk7.css` 27.63 kB (6.38 kB gzip), HTML
  0.62 kB (0.38 kB gzip); `npm audit --omit=dev` clean.
- Browser smoke (native app viewport 449×528): library list, wheel, book detail
  (`/books/7`), `/profiles`, and `/books/new` rendered with zero console
  warnings/errors; `scrollWidth === clientWidth` (449) confirming no horizontal
  overflow; wheel stage 425×384 with center card 163×270 inside bounds.
- Backend unchanged from M4: `ruff check`, `ruff format --check`, `pytest`
  **72 passed**, `pip_audit` clean.
