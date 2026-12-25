# ADR 0011 — Square corners and larger, sharper book covers

- **Status:** Accepted
- **Date:** 2026-12-24
- **Deciders:** Owner, Agent
- **Related:** ADR 0010 editorial reading-room UI, M4.5 owner feedback

## Context

After reviewing M4.5, the owner gave two direct notes:

1. "Books look blurry and small."
2. "The border rounded px does not fit aesthetic (remove)."

ADR 0010 kept one 4px `--radius` token, small list thumbnails (~62×88 px) and
a 16rem-max wheel card. Provider covers can also be low resolution: Google
Books API thumbnails default to `zoom=1` (~128 px) and older/alternate Open
Library URLs may use `-S`/`-M` sizes. Scaling those up to poster cards, or using
CSS 3D scaling/`will-change`, can make covers look soft as well as small.

## Decision

Refine the M4.5 editorial reading-room system (palette, typography, rules,
layout all stay):

- **Square edges everywhere:** remove the `--radius` token and every
  `border-radius` declaration (buttons, inputs, panels, covers, badges, chips,
  profile rows, wheel cards, brand mark SVG uses default square corners).
  Update the CSS corner rule and STYLE guide to say no rounding; do not
  reintroduce rounded corners without owner approval.
- **Larger cover presentation:**
  - Library column widens to 1120 px max; flat list covers grow to **6rem ×
    9rem** (2:3) with stronger print shadow; rows/titles/metadata scale up
    proportionally; mobile covers grow to 4.2rem × 6.3rem.
  - Detail hero cover grows to **11rem × 16.5rem** (mobile 6.8rem × 10.2rem).
  - Wheel cards grow to `clamp(12.5rem, 30vw, 19rem)`, stage height 35rem
    (tablet 31rem, mobile 26.5rem), wider spacing; side-card scale floor
    raised (0.8 vs 0.7) and Z-depth reduced so neighbor books stay larger;
    drag spacing updated to match; `will-change`/`backface-visibility` removed
    from cards. Form cover preview max-height 16rem; edition thumbs 3rem ×
    4.2rem.
- **Sharper cover display without mutating stored data:** add
  `frontend/src/covers.ts` `sharpCoverUrl()`:
  - upgrades `http://` to `https://`;
  - upgrades Open Library `-S.jpg`/`-M.jpg` suffixes to `-L.jpg` (preserving
    query strings);
  - upgrades Google Books `books/content` `zoom=1|2` to `zoom=3` (or adds
    `zoom=3` when absent; leaves higher zoom alone).
  Used by library rows, wheel cards, detail hero, form preview and edition
  candidates. Stored `cover_url` values stay untouched for backwards
  compatibility; `decoding="async"` added on display images.
- **No backend/API/schema/dependency changes:** visual/display-only fix.

## Options considered

| Option | Pros | Cons | Why not chosen |
| --- | --- | --- | --- |
| Square edges + bigger covers + URL upgrade helper (chosen) | Directly addresses owner feedback; improves existing stored covers without migration; no dependency | Larger rows/wheel cards use more space; CSS/helper mapping must know provider URL patterns | Chosen |
| Change backend stored URLs / re-fetch provider metadata | Clean DB values | Migration for existing books, violates visual-only scope, provider URL rules vary | Deferred |
| Keep rounding/4px token | Less CSS churn | Contradicts explicit owner aesthetic note | Rejected |
| Switch to image proxy/resizer | Full control of sizes/format | External service or new backend/image dependency; privacy/ops overhead | Not needed for local library |

## Consequences

- **Positive:** sharp, consistent square-edged bookish aesthetic; covers are
  prominently readable in list, wheel and detail; existing Google/Open Library
  covers display at higher resolution without data migration; no dependency or
  API churn; one extra small pure helper with tests.
- **Negative / trade-offs:** list rows are taller (fewer per viewport) and
  wheel cards need more vertical room, especially on phones; Google `zoom=3`
  may fetch a larger image over network; if a provider URL pattern changes,
  `sharpCoverUrl` simply falls back to the stored URL; owner desktop review
  still pending.
- **Follow-ups:** owner visual sign-off on desktop; optional backend provider
  URL preference (request large/zoom=3 at fetch time) if desired later; full
  browser/axe pass in M5.
- **Revisit when:** provider URL patterns change, local cover caching/upload
  arrives (M5), or owner wants a different corner treatment.

## Verification

- Frontend (Node 22.24.0): lint clean, strict typecheck clean, **8 files / 54
  tests passed** (4 new `covers.test.ts` cases: missing/blank, Open Library
  -S/-M→-L with query, Google http→https + zoom=1/2→3 / missing / zoom=4,
  unrelated URLs; wheel drag test updated for wider spacing); build
  `index-D2nvDpxh.js` 274.11 kB (82.21 kB gzip), `index-BaygA0P4.css` 26.65 kB
  (6.31 kB gzip), HTML 0.38 kB gzip; `npm audit --omit=dev` clean.
- Source search: no `border-radius` or `--radius` remains in `frontend/src`.
- Browser smoke (449×528): list covers render 67×101 px (mobile token; 96×144
  desktop token in CSS), wheel stage 425×424 with center card 184×303, computed
  `border-radius: 0px` on cards/toolbar, no horizontal overflow.
- Backend unchanged: ruff check/format clean, **72 tests passed**, `pip_audit`
  clean.
