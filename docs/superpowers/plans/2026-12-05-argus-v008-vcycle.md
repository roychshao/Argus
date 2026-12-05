# Argus v0.0.8 — Post-Review Refinement Plan (V-cycle, 2026-12-05)

Input = Roy's 12/05 review notes (six sections, canonical). Status of v0.0.8
before this plan: T1–T6 + R1–R5 all settled, dual-seat FINAL APPROVE 0 MANDATORY,
approval package v2 @ `d50fb73` — NOT approved; refinement cycle opens.
Constraints restated by the review: stay on branch `v0.0.8`; no version bump,
no tag, no merge to master, no self-approval. Wait for human review at the end.

Design home: `docs/superpowers/specs/2026-12-04-argus-v008-design.md` §7
(addendum this cycle).

## Blades

### V1 — Backend: Duration-Validity Law (review §1)
BASE = V-cycle docs commit. Paths: `argus/backend/query.py`,
`argus/backend/steps.py` (if span faces), `contracts/argus.openapi.yaml`
(additive-only + RE-PIN per convention), `tests/test_v008_v1_*.py`.
Red lines: `argus/events.py`, `collector/`, storage DDL, raw plane — zero diff;
**no stored timestamp is ever rewritten** (guard lives in the read/derivation
path; regression pin: canonical rows byte-equal before/after stats calls).

Law (one place, all consumers):
- valid ⇔ both endpoints parse AND delta_ms >= 0;
- delta < 0 ⇒ INVALID (clock skew) — excluded from every aggregate;
- missing / null / unparseable endpoint ⇒ UNMEASURED — key absent, never 0;
- zero ⇒ valid measurement (real 0, kept in n);
- naive ISO stamps treated as UTC at read time (dissolves F-T2-R12; ordering
  and stats must not crash on naive/aware mixes or mixed offsets);
- malformed stamps ⇒ no invented span, counted honestly, no 500.

Surfaces to harden (audit every ts-delta consumer): `_run_duration_ms` (list +
stats one law), stats `duration` facet + `missing.run_duration_ms` (add
optional `invalid_n` ⊆ missing_n; existing keys keep their meaning — additive),
worker_perf durs, by_tool durs, avg_step_duration, trends cohorts, timeline
stage spans on the wire (zero-span honest tick already shipped R5; negative
must render as invalid, never a bar).
Regression tests: clock-skew corpus (contract-legal negative spans via /ingest),
naive+aware mix, malformed via store-level fixture (honestly document which
paths ingestion validates), zero-duration run, long-running run, empty corpus.
DoD: full pytest green (baseline 819+1 zero loss); openapi diff = additive
descriptions/optional keys only; RE-PIN line updated & recomputed equal;
mutation spot: flip the guard → named tests die.

### V2 — RunDetail information architecture (review §2)
Paths: `web/src/views/RunDetail*.tsx`, related components/tests. Backend
zero-diff (Model rides the wire already: `query.py:261`).
New zone order (Roy's structure):
1. **Run Overview** — task, status, Duration, Model, Workers (context first).
2. **Execution Timeline** — two-track proportional bar + collision handling kept.
3. **Methodology** — methodology-specific UI (cockpit rail becomes the zone-3
   carrier), phases, evidence, fit.
4. **Artifacts** — actual outputs prominent (lane state machine untouched).
5. **Verification** — results + evidence (rail blocks relocate here).
6. **Raw Events** — full data LAST: search box + kind/stage/worker filters +
   expandable rows; inline inspector stays (secondary tier, no modal).
Rules: primary flow column vs secondary inspector visually distinct; density
budget — first viewport = zones 1–2 only, each zone a header-labelled section;
zero observability loss (badges, five states, 缺≠0, evidence drill all kept);
not a repaint — zone topology + reading order must change; layout pins updated
only with stated reason; EN-only copy law holds.
DoD: vitest green (baseline zero loss), geometry probes (collision 0, no
overflow), vision-checked 1440/768/390 screenshots.

### V3 — Responsive + Accessibility (review §3) — after V2
Desktop/tablet/mobile matrix gate (reuse r5 harness): zero horizontal overflow
every cell; interactive controls ≥40px touch height (clears carried M-B3
legacy ×2 + sweep for new surfaces); keyboard: tab order, focus-visible,
Enter/Space operate all toggles, aria-expanded on collapsibles, tooltips +
disclosure reachable without mouse; no squeezed columns / mid-word breaks
(0.0.4.1 truncation law).

### V4 — Data-volume + edge-case corpus (review §4)
Backend arm (after V1): 10k-event run perf (honest ms measurement, no invented
target), long-running run, multi-worker parallel fan-out, tool failure/retry/
rework streams, missing usage/duration/verification combos, clock skew +
malformed (extend V1 corpus across ALL faces incl. trends).
Front arm (after V2/V3): empty / loading / error states for every zone; stats
faces never misleading under absence (denominator + n/missing_n/invalid_n).
e2e: extend DoD walker with a V-line section.

### V5 — Quality gates + delivery package (review §5–§6)
Full pytest + vitest + build + e2e (two consecutive green runs); baseline
non-regression table; RE-PIN + red-line byte proofs; before/after screenshots
(v-before/ vs v-after/); delivery package v3 PDF: (1) changes+reasons
(2) before/after UI (3) test results + new tests (4) unresolved items
(5) git diff + commit list (6) per-requirement status table for review §1–§6.
Every failing/skipped test explained, nothing hidden. No tag, no merge, no
version bump; branch `v0.0.8` awaits human review.

## Review-note traceability
§1 → V1 (+V4 backend corpus) · §2 → V2 · §3 → V3 · §4 → V4 · §5 → V1–V5 gates
· §6 → V5 package.
