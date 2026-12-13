# Argus Design System — v0.0.3.2 (Warm Gruvbox)

> Blade T2, final proofed at T6. The SOLE palette table lives in the header
> comment of `web/src/tokens.css`; values are pixel-calibrated from
> `docs/evidence/v0032-ui-style-ref.png` and anchored by design spec §3
> (`docs/superpowers/specs/2026-12-01-argus-v0032-design.md`). The v0.0.3.1
> "graphite" table is superseded and retired.

## 1. Principles

1. **One color source.** Every hex lives in `web/src/tokens.css`. Components
   consume tokens via `var(--color-*)` or `theme.css` utilities — enforced by
   `web/src/tokens.test.ts` (a grep-style test: zero hex literals anywhere in
   `web/src` outside `tokens.css`, comments stripped; red-first verified).
2. **Restraint is the design.** Pixel census of the reference: canvas-family
   warm white ≈67%, dark ink/sidebar ≈14.7%, muted band, brown accent ≈0.9%.
   Accent appears ONLY on: active nav, selected row, focus ring, primary
   button. Never as a field fill, never behind large text.
3. **Status is never color-only.** Every state renders hue (dot / rail /
   tint) **plus** a text label (v0.0.3.1 doctrine, unchanged).
4. **Text contrast ≥ 4.5:1** everywhere (computed in `tokens.test.ts` from
   the shipped tokens, not from this document).

## 2. Color tokens

Format: `--color-X` (full) + `--color-X-rgb` ("R G B" triplet for tailwind
`<alpha-value>` maps). Contrast column = computed WCAG ratio.

| Token | Value | Role | Contrast evidence |
|---|---|---|---|
| `canvas` | `#f9f3ea` | main page field (body) | ink on it 13.8 |
| `surface` | `#fbf7f0` | cards, panels | ink on it 14.3 |
| `surface-muted` | `#f6efe6` | table head, zebra band, chip fill | ink on it 13.4 |
| `border` | `#d8ccbc` | 1px hairlines (measured `#dad1c7`) | non-text |
| `ink` | `#282522` | primary text; doubles as sidebar field | ≥13 on all fields |
| `ink-soft` | `#6f675d` | secondary text only | 5.0 on canvas, 5.2 on surface |
| `sidebar` | `#282522` | left nav field (T4 shell) | text 13.4 |
| `sidebar-surface` | `#332f2b` | nav hover band | text 11.7 |
| `sidebar-text` | `#f5f0e8` | nav text | — |
| `accent` | `#a65e36` | active/selected/focus/primary btn | **WHITE 4.91 ✓ (F2 fallback `#9a5730` not needed)**; `surface` text 4.6 ✓ |
| `accent-hover` | `#8f4f2e` | accent hover | WHITE 6.3 |
| `accent-soft` | `#eed8c5` | selected-row bg | ink 11.1 |
| `success` | `#687442` | done · methodology **superpowers** | as text 4.6 on canvas |
| `success-soft` | `#e5e9d4` | success tint | ink 12.3 |
| `error` | `#b04a35` | failed | as text 4.9 on canvas |
| `error-soft` | `#f3ded5` | error tint | ink 11.8 |
| `running` | `#d18b32` | in-progress dot/pulse — NEW, replaces v0.0.3.1's warning-as-in-progress slot | **2.3 on its soft → DOT/RAIL ONLY, never text** (test-guarded) |
| `running-soft` | `#f6e6c8` | running tint | ink 12.4 |
| `info` | `#45707a` | methodology **declared-corroborated** — gruvbox cyan, deliberately not SaaS blue | as text 4.9 on canvas |
| `neutral` | `#8a8378` | methodology **unrecognized**, unknown/offline dots | dot ≥3.5 |
| `warning` | `#a07826` | ANOMALY NOTICES ONLY (dev_activity=false, hidden-raw toggle) — value carried from v0.0.3.1 by design decision (T2 brief: "your call, documented"); never text | dot 3.5–3.6 |
| `muted-purple` | `#7f589a` | category anchor — RuntimeChip dot ONLY; carried over, T5 may recolor to the gruvbox board | dot 5.2 |

**Methodology mapping (SOLE — views must not hand-pick):**
`superpowers → success` · `declared-corroborated → info` · `unrecognized → neutral`

**State semantics:** `done→success` · `failed→error` · `running→running`
(SSE "Connecting" interim dot uses the running hue in T4; today it is still
`bg-warning` and re-renders via the transitional value — T4 re-points it) ·
anomaly→`warning` · unknown/offline→`neutral`.

### Status chip recipe (T4/T5)

`background: var(--color-*-soft)` (or `surface-muted`), **text = `ink`**,
hue appears as the 8px `aria-hidden` dot (plus label text). A status hue may
be used as *text* only on `canvas`/`surface` and only for `success`, `error`,
`info` — the test table pins exactly these. `running`/`warning` never carry
text (they fail 4.5; they are dot/rail hues).

### Identifier truncation recipe (v0.0.4.1 T1 — Roy typography ruling)

Identifiers (runtime id / methodology / declared name / run_id / worker session /
endpoint URL / chip value) are **never to mid-word wrap** (`break-words`/`break-all`/
`word-break` are banned on identifier containers, pinned dead by a static scan test).
Overflow strategy = truncation:

- `.truncate-1` (theme.css @layer utilities) = `nowrap + text-overflow:
  ellipsis + overflow:hidden + min-width:0` — single-line truncation, **must**
  be paired with `title` (full value; run_id additionally gets a CopyButton).
  It shrinks fine when placed in a flex/grid chain; when the parent chain lacks
  `min-w-0` the utility class self-supplies it.
- `.clamp-2` = `line-clamp:2` (+-webkit prefix) — for **content** titles like
  the run title: at most two lines + ellipsis, **must** be paired with the full
  `title` value.
- The dual-encoded status dot always sits **outside** the truncating span (Badge
  structure); `shrink-0` does not shrink; the CopyButton is a 40px touch target,
  `shrink-0 + nowrap`.
- Multi-line **content** (payload/args pre, goalExcerpt, error messages, dataset
  list expansion) may wrap per the v0.0.4 rules — wrapping is content's right,
  not identifiers' default.

## 3. Component tokens (measured consumers, not invented scales)

Each token below lists what consumes it *today* (measured by grep over
`web/src`) or which blade task adopts it — no speculative tokens.

| Section | Token | Value | Consumer (measured) |
|---|---|---|---|
| typography | `--font-sans` | system stack | `theme.css` body |
| typography | `--font-mono` | system mono | `font-mono` ids ×19 (tailwind default = same stack) |
| typography | `--text-label/-body/-brand` | 12/14/18px | `text-xs` ×50 / `text-sm` ×23 / `text-lg` ×3 |
| spacing | `--space-1…6` | 4·8·12·16·24px | `gap-1/2` ×34, `p-3/4` ×13, `mt-1/2` ×23 |
| spacing | `--touch-min` | 40px | `min-h-[40px]` ×13 (spec §4 touch floor) |
| radius | `--radius-sm/-md/-full` | 4/6/9999px | chips `rounded` ×~20, `rounded-md` ×27, dots `rounded-full` ×13 — rule: ≤6px surfaces |
| border | `--border-1` / `--border-rail` | 1px / 4px | every hairline; `border-l-4` status rail (`ErrorPanel`) |
| shadow | `--shadow-card` | `0 1px 2px ink/6%` | **none today** (measured: `shadow-*` grep = 0 — flat fields with 1px lines are the language); single optional elevation reserved for T4's master-detail panel |
| focus | `--focus-ring/-offset` | 2px accent / 2px | `theme.css :focus-visible` (accent owns focus per spec §3) |
| z-index | `--z-sidebar` / `--z-sticky` | 20 / 10 | none today (grep = 0); reserved so T4's fixed sidebar + sticky table head share one stack |
| motion | `--motion-fast/-base`, `--ease-standard` | 120/200ms | only `animate-pulse` ×3 today; T4/T5 hover/selection transitions MUST use these |

## 4. Motion & `prefers-reduced-motion`

`theme.css` carries a global media query zeroing `transition-duration`,
`animation-duration` (to 0.01ms) and animation iteration — covering
tailwind's `animate-pulse` on running/LIVE dots without any component opt-in.
Tested by `tokens.test.ts`.

## 5. Transitional aliases (RETIRED in T5 — historical record)

The theme.css alias block is **deleted as of v0.0.3.2 T5**; every view now
consumes the token names directly or through the theme.css utilities. The
final alias → token mapping, kept for archaeology (writing one of these
class names now renders nothing — `viewsMigration.test.ts` fails the build
before that can happen):

| Old name (tailwind) | Alias → new token | Notes |
|---|---|---|
| `bg` | → `canvas` | body/hover fields |
| `panel` | → `surface` | incl. `text-panel` button text (4.6:1 on accent ✓) |
| `panel-alt` | → `surface-muted` | chip fills |
| `line` | → `border` | hairlines |
| `primary`, `primary-hover` | → `accent`, `accent-hover` | graphite era over |
| `orange-accent` | → `accent` | had zero consumers at removal |

Never aliases (real tokens under the same names, still live): `ink`,
`ink-soft`, `success`, `warning`, `error`, `info`, `neutral`, `muted-purple`.
The former residue — `tailwind.config.ts` still declaring the old color names
against the deleted `--color-*-rgb` vars — was RESOLVED at T6 (CF-6.3): the
seven dead entries are removed; the names above are now the whole palette
surface, and `viewsMigration.test.ts` keeps any re-introduction red.

## 6. Honest-presentation carries (unchanged) + masking-scan blind spots

No statistics cards (F1 closed), no speculated timings, five-zone detail
semantics and fixed honesty sentences stay as tested. (T2 wording, final
state: the shell it deferred HAS landed — dark sidebar ≥1024px, collapsed
topnav <1024px (CF-T6.1 band flip keeps the 768px content column ≥640px),
master-detail list+panel ≥1280px.)

Display-masking enforcement (redact.test.ts T3-7 + CF-T5.3) is static
source-grep over `web/src/views/*.tsx`. What it does NOT see, stated
honestly (T5 scope decision from the T3 review):

* sink kinds: only `<pre>`, `<p>` and `<td>` blocks are scanned; `{expr}`
  inside `<span>`/`<li>`/`<div>`/JSX children props (Chip/Badge) is NOT
  auto-scanned — the noise-to-signal was judged too high. The known
  span/li-class sinks (both InterpretationPanel evidence values, CF-T5.1)
  are pinned individually instead; any NEW sink in an unscanned element
  relies on review discipline, not the scanner.
* identifiers: the `<p>`/`<td>` heuristic fires on payload/args/value/
  excerpt name fragments; a data string flowing through an identifier that
  never mentions them (e.g. a renamed field) slips past — allow-list
  entries carry the justification chain so drift goes red. Since T6
  (CF-6.2) the allow-list is matched PER EXPRESSION: one allow-listed
  expression can no longer vouch for a raw sink sharing its block.
* string literals are stripped before matching (honest banner copy like
  "Full payload" is prose, not a data chain).
* CF-T5.2: the `\b` whole-token rules cannot see a credential glued behind
  word chars (`keyZghp_…` renders unchanged) — pinned as a known
  limitation, not fixed, per the false-deletion-rate discipline of Review Focus 4.

## 7. Evidence

* `tokens.test.ts` — 43 tests: SOLE table lock (25: set + 22 values +
  triplets + F2), contrast math (16), hex discipline + reduced-motion (2).
  (The alias-existence pin was removed together with the alias block in T5;
  `viewsMigration.test.ts` (8) is its retirement-time successor.)
* `.superpowers/sdd-v0032/shots/v0032-t2-palette.png` — live app screenshot
  (uvicorn `build_app`, tmp home, seeded runs across all 4 statuses;
  1280×900 chromium headless).
* T6 closeout evidence: `v0032-final-{1280,1024,768,420,360}.png` (five-
  viewport sweep from `e2e_v0032.py`, flows 1–12 of instruction §7, all
  assertions in-code) + `v0032-t6-chip-1440-{base,head}.png` (CF-6.1
  before/after). T5-round pixel-level human vision review was
  DEGRADED to element-geometry sweeps + PIL diff (endpoint down that round;
  T6 round recovered — 7/7 shots real vision review — stated in the delivery ledger, not hidden).
