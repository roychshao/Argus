# Observation Face Reintroduction — Design (2026-12-15)

**Status**: design approved by the owner in chat (2026-12-15, 「可以」 on the
presented design). Ruling chain: the 12/12 full-cut (04be2e3) removed the
derivation machinery and the wire face; on 12/15 the owner chose option **B**
(re-introduce derivation) from the A/B fork after the cut-residue diagnosis
of the three dashboard confusions (#1 untitled — fixed in 6c8ec08; #3
completed — lifecycle truth, by design; #2 Not observed — this design).

## Intent and why

The run-detail workflow diagram renders the DECLARED workflow nodes, but the
per-node observation status reads "Not observed" everywhere — including runs
that visibly produced the declared files. Diagnosis: the 12/12 full-cut
removed the derivation machinery (steps.py, artifacts_grammar.py) and the
wire face (`steps.phases`), while the frontend projector still renders
per-node observation wording from undefined input — a post-cut inconsistency
that reads like a bug but is not. Owner ruling B: bring the observation
back — rules-first derivation matching DECLARED profile conditions against
OBSERVED events, and restore the phases wire face in its pre-cut shape.

## Goals

- A workflow node is **observed** when at least one write-semantic tool call
  in the run declares a file path matching a DECLARED artifact row bound to
  that node. Nodes light up from evidence, never from prose.
- Derivation is **rules-first and deterministic**: a vocabulary TABLE of
  write tools + verbatim path matching. No prose matching, no LLM judgment,
  no methodology identification (ADR-0001/0003/0005 neutrality).
- **Query-time** derivation: existing runs light up retroactively (no
  re-ingest), no new event kinds, zero collector changes.
- Restore the pre-cut `steps.phases` wire shape verbatim (frozen per
  ledger-R5) — consciously re-pinned; the owner signed this wire change
  with the B ruling.
- Absence law kept: zero instances → `unobserved` (a display state, never a
  failure claim); no binding/declaration → the face is absent, never
  invented.

## Non-goals

- No methodology recognition (the old 1610-line steps.py ladder, recognition
  faces, evidence grammar) — cut by owner ruling; not resurrected.
- No new event kinds; no collector-side artifact fan-out; no client emission
  changes. The client agent keeps doing exactly one thing: write profiles.
- No run-level status semantics change (#3): status remains the lifecycle
  derivation from worker stages — honest, untouched.
- No rework/order_notes face (cut; out of scope — the required-list
  amendment covers `phases` only).

## Anti-goals (would make this a failure)

- Prose/fuzzy matching of node purposes against event text (non-deterministic;
  violates the vocabulary-table law).
- Deriving observation from read-class or terminal events (不抽不猜 — a read
  is not a production fact; guessing files from redirect strings is
  forbidden; the negative stays IN the table, visible to tests).
- Re-introducing cut identification machinery (fingerprints, recognition,
  evidence grammar) under the guise of observation.
- Any wire change beyond the owner-signed phases face.

## Constraints

- **Product boundaries** (argus-product-boundaries): client ONLY writes
  profiles; Argus derives by matching declared conditions against observed
  events; the frozen wire is the last resort — here one owner-signed face.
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
- **Current event reality**: the hermes collector's tool_call payload is
  `{name, args_excerpt(≤200 chars)}`; write tools put `"path"` first in the
  args JSON, so the path is extractable from the excerpt (verified against
  the demo run: 15 write events, all path-first). Truncation honesty: a path
  beyond the excerpt = no match = unobserved (never guessed).

## Approaches considered

1. **A — align the UI with the cut** (render declared structure only, drop
   observation wording). Small, no wire change. Owner rejected: wants the
   observation back — the demo's whole point is "the process is observed".
2. **B1 — full resurrection of the old derivation machinery** (steps.py +
   artifacts_grammar + check_grammars + evidence_grammar + collector fan-out
   + an artifact event kind). Rejected: reverses the owner's 12/12 ruling
   wholesale; re-introduces methodology recognition; ingest-time fan-out
   does not light up existing runs; a new event kind widens the wire.
3. **B2 — minimal query-time derivation (CHOSEN)**: one small schema field
   (`path` on artifacts rows) + one pure backend derivation module
   (resurrected vocabulary table + path matcher) + the `steps.phases` wire
   face restored in its pre-cut shape + web unchanged (the projector's
   phases type and rendering are already alive post-cut). Retroactive on
   existing runs; no new event kinds; no collector/client changes.
   - Placement sub-fork: **query-time** (chosen — retroactive, zero ingest
     change, wire = the signed phases face only) vs **ingest-time fan-out**
     (the old design — rejected: needs an artifact event kind, only future
     runs light up).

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
  instances) — display states only; run-level status untouched (#3).
- `phases` rides INSIDE `steps` (pre-cut law: no descriptor → no steps face
  → no carrier — never invented); the required list is amended to
  `[phases]` (order_notes stays absent — the rework face is cut).
- Demo profiles get artifacts rows authored as demo data (the client-side
  declaration role; the forged tasklog-dev.toml declared none). The verify
  node stays honestly unobserved (pytest runs via terminal — terminal
  declares nothing).

## What's left for the builder

- The exact pre-cut `steps.phases` item shape (`phase`/`status`/`span`/
  `instances` field types) from openapi history
  (`04be2e3~1:contracts/argus.openapi.yaml`, ~lines 938-1000) — restore
  verbatim; amend only what this design signs.
- Schema knife mechanics: the FIELD_DOMAINS `artifacts.path` entry (type,
  requiredness, bounds/format — decide and state), WorkflowBlock row-doc
  comment, K6 regeneration, equality-pin updates (all three legs,
  consciously), the client skill VALUE-DOMAIN block verbatim regeneration,
  template example if the template carries artifacts rows.
- Derivation module: pure, stdlib-only, zero I/O (old artifacts_grammar
  discipline); `ARTIFACT_TOOLS` table {write_file:("path",),
  patch:("path",), write:("path","file_path"), edit:("path","file_path"),
  execute_code:()} + terminal-style documented negatives; lenient args parse
  (json.loads; the `__bytes_b64__` envelope branch dropped unless the
  current collector can emit it — decide and state); matcher: declared
  artifacts rows (path + node) × run tool_call events → per-node instances
  + status + span (min/max instance timestamps; null when no ts — no
  invented clocks).
- Wire: openapi `steps.phases` re-add (pre-cut shape + conscious required
  amendment) + golden re-pin (the harness update is part of the knife).
- Web: verify the projector renders (types alive); vitest; `npm run build`
  before any e2e trio. NO web src changes expected — if one is needed it is
  a web knife within this design.
- Test gates: TDD red-first pins (positive / false-green negative /
  costumed near-miss per the runner-row discipline where applicable); full
  pytest WITHOUT --basetemp; wire golden; vitest; redline
  `test_redline_files_zero_diff_vs_base` needs no amendment (additive
  module; no removed lines).
- Ledger entry per the repo knife convention; demo data: artifacts rows on
  tasklog-dev.toml + my-workflow.toml; restart the backend; verify the 4
  demo runs light up on local + the public tunnel; screenshot + vision
  self-check BEFORE showing the owner (visual delivery discipline).
- Rollback story: the knife is additive (one schema field, one module, one
  wire face) — revert = remove; pre-cut shapes preserved in history.
