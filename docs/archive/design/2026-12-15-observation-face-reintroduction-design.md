# Observation Face Reintroduction — Design (2026-12-15, REV2 after builder-check)

**Status**: design approved by the owner in chat (2026-12-15, 「可以」 on the
presented design). Ruling chain: the 12/12 full-cut (04be2e3) removed the
derivation machinery and the wire face; on 12/15 the owner chose option **B**
(re-introduce derivation) from the A/B fork after the cut-residue diagnosis
of the three dashboard confusions (#1 untitled — fixed in 6c8ec08; #3
completed — lifecycle truth, by design; #2 Not observed — this design).
REV2: builder-check (fresh subagent, grounded in repo + data measurements)
returned 4 questions; all four resolve WITHIN the owner's standing laws —
the resolutions are recorded below and the affected sections corrected.

## Intent and why

The run-detail workflow diagram renders the DECLARED workflow nodes, but the
per-node observation status reads "Not observed" everywhere — including runs
that visibly produced the declared files. Diagnosis: the 12/12 full-cut
removed the derivation machinery (steps.py, artifacts_grammar.py) and the
wire face (`steps.phases`), while the frontend projector still renders
per-node observation wording from undefined input — a post-cut inconsistency
that reads like a bug but is not. Owner ruling B: bring the observation
back — rules-first derivation matching DECLARED profile conditions against
OBSERVED events, and restore the phases wire face in its pre-cut shape
(as amended by this design's resolutions).

## Goals

- A workflow node is **observed** when at least one write-semantic tool call
  in the run declares a file path matching a DECLARED artifact row bound to
  that node. Nodes light up from evidence, never from prose.
- Derivation is **rules-first and deterministic**: a vocabulary TABLE of
  write tools + verbatim path matching. No prose matching, no LLM judgment,
  no methodology identification (ADR-0001/0003/0005 neutrality).
- **Both arms + one matcher**: (1) live collector-side extraction at hook
  time (FULL args — declarations ride an INTERNAL storage table, no new
  event kinds); (2) a one-time historical backfill arm reading the runtime's
  persisted transcript (lights up EXISTING runs retroactively — verified
  feasible: the demo run's full args survive in the hermes home state.db);
  (3) a query-time pure matcher joining declared artifact rows against the
  stored declarations.
- Restore the `steps.phases` wire face in the pre-cut outer shape
  (frozen per ledger-R5), consciously amended where this design signs the
  amendment (status enum, instances item shape, required list).
- Absence law kept: zero instances → `unobserved` (a display state, never a
  failure claim); no binding/declaration → the face is absent, never
  invented.

## Non-goals

- No methodology recognition (the old 1610-line steps.py ladder, recognition
  faces, evidence grammar) — cut by owner ruling; not resurrected.
- No new event kinds; no client emission changes. The client agent keeps
  doing exactly one thing: write profiles. Collector-side extraction IS in
  scope (the collector is Argus's observation layer) but declarations ride
  an internal storage table — the wire carries only the signed phases face.
- No run-level status semantics change (#3): status remains the lifecycle
  derivation from worker stages — honest, untouched.
- No rework/order_notes face (cut; out of scope — the required-list
  amendment covers `phases` only).
- The historical backfill is a ONE-TIME repair script (demo/legacy data),
  not a permanent rescan surface.

## Anti-goals (would make this a failure)

- Prose/fuzzy matching of node purposes against event text (non-deterministic;
  violates the vocabulary-table law).
- Deriving observation from read-class or terminal events (不抽不猜 — a read
  is not a production fact; guessing files from redirect strings is
  forbidden; the negative stays IN the table, visible to tests).
- Regex-guessing paths out of TRUNCATED excerpts (the builder-check proved
  excerpt-only matching infeasible; a regex salvage would be exactly the
  guessing the honesty law forbids).
- Re-introducing cut identification machinery (fingerprints, recognition,
  evidence grammar) under the guise of observation.
- Any wire change beyond the owner-signed phases face.

## Constraints

- **Product boundaries** (argus-product-boundaries): client ONLY writes
  profiles; Argus derives by matching declared conditions against observed
  events; the frozen wire is the last resort — here one owner-signed face.
  The collector IS the observation layer: extracting declarations from the
  FULL args it already receives at hook time is derivation, not a client
  duty shift (the old a4b66ec design did exactly this, owner-reviewed).
- **Knife discipline**: TDD red-first; full pytest WITHOUT --basetemp; wire
  golden BEFORE(base×2)==AFTER(tip×2) with a CONSCIOUS re-pin for the signed
  change; NO CHANGELOG/README version edits (knife rides the ledger);
  opencc per-char s2t scan on added CJK; traditional Chinese only in CJK
  prose.
- **Schema single-source law**: `FIELD_DOMAINS` in `argus/profiles/domains.py`
  is the single source; the K6 generator (`scripts/gen_profile_schema.py`),
  `docs/schema/profile-spec-v1.json`, the three equality-pin legs, and the
  in-repo client skill's machine-generated VALUE-DOMAIN block all ride it.
  A new field regenerates the schema and consciously trips the pins (schema
  change, not bypass). The value-domain block is copied verbatim from the
  generator output, never hand-retyped.
- **Resurrection source**: the pre-cut `argus/artifacts_grammar.py` (107
  lines, pure stdlib, zero I/O, in git history at 04be2e3~1) carries the
  vocabulary/matching discipline verbatim: write-semantic tools only; paths
  VERBATIM (normalization would lie about the bytes the source carried); a
  candidate is the source's CLAIM the call operated on that path — never a
  claim the write succeeded (success pairing is read-side, out of scope).
- **Event reality (VERIFIED 12/15 against the demo DB + the runtime
  transcript)**: the canonical tool_call payload is `{name, args_excerpt
  (≤200 chars)}`; write_file puts `content` FIRST — only 3/15 excerpts parse
  as JSON, only 5/15 contain the path substring, so excerpt-only query-time
  matching is INFEASIBLE (builder-check Q1, independently re-measured).
  Full args exist ONLY in the runtime's persisted transcript
  (`messages.tool_calls` in the hermes home state.db — verified: 16/16
  write items carry `path` in the FULL args string). Hook kwargs carry the
  FULL args at call time. Hence live extraction must be collector-side at
  hook time, and retroactive lighting needs the one-time transcript
  backfill.

## Approaches considered

1. **A — align the UI with the cut** (render declared structure only, drop
   observation wording). Small, no wire change. Owner rejected: wants the
   observation back — the demo's whole point is "the process is observed".
2. **B1 — full resurrection of the old derivation machinery** (steps.py +
   artifacts_grammar + check_grammars + evidence_grammar + collector fan-out
   + an artifact event kind). Rejected: reverses the owner's 12/12 ruling
   wholesale; re-introduces methodology recognition; a new event kind
   widens the wire.
3. **B2 — minimal derivation (CHOSEN)**: one small schema field (`path` on
   artifacts rows) + the resurrected vocabulary table driving BOTH the live
   collector-side extraction and the one-time backfill + a query-time pure
   matcher + the `steps.phases` wire face restored (amended as signed here)
   + a small web knife (status word/dot/progress + the projector consuming
   the wire face).
   - Placement sub-fork (RESOLVED by builder-check Q1): excerpt-only
     query-time matching is infeasible (write_file excerpts carry no path)
     → chosen: live ingest-time extraction (internal table) + one-time
     historical backfill from the runtime transcript + query-time matching.
     The old fan-out into new EVENT kinds stays rejected (wire widening);
     the internal table keeps the wire at the signed phases face only.

## Builder-check resolution (2026-12-15 — all four answered within owner laws)

- **Q1 (extraction feasibility)**: the design-as-first-written was broken —
  verified: write_file excerpts are content-first; 3/15 parse; 5/15 contain
  the path. RESOLUTION: collector-side extraction from FULL hook args (the
  old discipline, verbatim) + one-time backfill arm reading the runtime
  transcript (`messages.tool_calls`, verified 16/16 path-bearing) → the 4
  demo runs DO light up retroactively. Declarations ride an INTERNAL table
  (`artifact_decl`), not the wire. Owner constraints all hold: client still
  writes profiles only; wire = the signed phases face only; rules-first.
- **Q2 (status enum)**: the pre-cut frozen enum [done, failed, running,
  unknown, unobserved] has no `observed`, and the web renders only that
  five-value set (api.ts StepPhase.status, wfTerms.ts stepStatusWord/
  phaseDotClass, uiProjector progress counts `done` only). Emitting
  `observed` unamended would render lit nodes as "Status unconfirmed" and
  count 0 progress — invisible/broken. RESOLUTION (builder call): amend the
  enum consciously — add `observed`; web knife renders the new word/dot and
  counts observed toward progress. Reusing `done` was REJECTED: it would
  re-create the exact #3 overclaim confusion (node-level "done" ≠ workflow
  complete) the owner flagged.
- **Q3 (instances item shape)**: the pre-cut item shape carried marker/skill
  (fingerprint/descriptor recognition — forbidden by the anti-goals), so it
  cannot be restored verbatim. RESOLUTION (builder call, within the signed
  phases-face scope): instances items = pure observed facts
  `{event_id, seq, ts, worker_id?, path}` — no marker, no skill, nothing
  identifying. The outer shape (phase/status/span/instances, required-list
  amendment to `[phases]`) stays per the pre-cut freeze.
- **Q4 ("web unchanged" premise)**: false — RunDetail.tsx feeds the
  projector `phases: observedPhases(detail?.tasks)` (tasks projection from
  stage_marker titles; hermes emits none → all-unobserved today), and the
  current wire StepsFace carries only graph + reserved_groups. RESOLUTION
  (builder call): the wire `steps.phases` REPLACES the tasks-derived
  observedPhases as the projector's observation face (single source — no
  coexistence, no double-count); the tasks face stays for its own
  projection. The premise is corrected: a web knife IS required (enum word/
  dot/progress + the RunDetail source swap).

## Decisions

**Owner (Roy, 12/15)**: option B; the wire-face revival signature (the fork
was presented as "協議欄位要復活＝需要你簽名" → 「B」→ 「可以」 on this design).

**Builder (my calls, stated for correction)**:
- Field placement: `path` on `workflow.artifacts` rows — the row family
  already exists with node binding + requiredness + carries; adding the
  field is table-driven via FIELD_DOMAINS (rows are dicts; the loader is
  field-name-generic).
- Match semantics: verbatim string equality (no normalization, no glob).
  Glob/suffix matching = a future knife if the demo honestly needs it.
- Node status vocabulary: `observed` (≥1 instance) / `unobserved` (0
  instances) — display states only; run-level status untouched (#3); the
  enum amendment is conscious (Q2).
- Instances items: `{event_id, seq, ts, worker_id?, path}` (Q3).
- `phases` rides INSIDE `steps` (pre-cut law: no descriptor → no steps face
  → no carrier — never invented); the required list is amended to
  `[phases]` (order_notes stays absent — the rework face is cut).
- Observation face source: wire `steps.phases` replaces tasks-derived
  observedPhases in the projector (Q4); no coexistence.
- Declaration storage: INTERNAL `artifact_decl` table (event_id → path,
  added to `_DDL` — created at connect time, IF NOT EXISTS; no migration
  framework exists by ruling) — not a wire payload field.
- Backfill: ONE-TIME script (not a permanent rescan surface); transcript
  item ↔ canonical event matching by call-id/native-id where available,
  else (run, tool name, order) — builder detail, pinned by tests.
- Demo profiles get artifacts rows authored as demo data (the client-side
  declaration role; the forged tasklog-dev.toml declared none). The verify
  node lights up only if an artifact row honestly matches an observed write
  (pytest via terminal declares nothing) — honest darkness allowed.

## What's left for the builder

- The pre-cut `steps.phases` outer shape from openapi history
  (`04be2e3~1:contracts/argus.openapi.yaml`, ~lines 938-1000) — restore the
  outer fields verbatim; amend ONLY the signed points (status enum +=
  observed; instances item shape per Q3; required list → [phases]).
- Schema knife mechanics: the FIELD_DOMAINS `artifacts.path` entry (type/
  requiredness/bounds/format — decide and state), WorkflowBlock row-doc
  comment, K6 regeneration, equality-pin updates (all three legs,
  consciously), the client skill VALUE-DOMAIN block verbatim regeneration,
  template example if the template carries artifacts rows.
- Storage: `artifact_decl` table in `_DDL` (event_id, run_id?, path —
  columns per the matcher's needs; IF NOT EXISTS at connect).
- Derivation modules (pure where possible): the resurrected vocabulary
  table + verbatim path extraction (live arm: collector hook → internal
  table); the one-time backfill arm (transcript → internal table, same
  extraction discipline); the query-time matcher (artifact_decl × declared
  artifacts rows → per-node instances/status/span; span = min/max instance
  timestamps, null when no ts — no invented clocks).
- Wire: openapi `steps.phases` re-add (amended shape) + golden re-pin
  (harness update is part of the knife).
- Web knife: StepPhase type (+observed), wfTerms word/dot, uiProjector
  progress count, RunDetail source swap (wire phases replace tasks-derived).
  `npm run build` before any e2e trio; vitest green.
- Test gates: TDD red-first pins (positive / false-green negative /
  costumed near-miss per the runner-row discipline); full pytest WITHOUT
  --basetemp; wire golden re-pin; vitest; redline test needs no amendment
  (additive; no removed lines).
- Ledger entry per the repo knife convention; demo data: artifacts rows on
  tasklog-dev.toml + my-workflow.toml; run the backfill; restart the
  backend; verify the 4 demo runs light up on local + the public tunnel;
  screenshot + vision self-check BEFORE showing the owner.
- Rollback story: additive knife (one schema field, one table, two modules,
  one wire face, a small web knife) — revert = remove; pre-cut shapes
  preserved in history.
