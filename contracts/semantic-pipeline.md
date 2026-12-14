# Argus Semantic Pipeline — Interpretation Records / Evidence / revision chain (v0.0.2.1 Knife 1)

> Reference documents: `contracts/argus.openapi.yaml` (`CanonicalEvent`, `EventSource.raw_ref`,
> `InterpretationRecord`/`InterpretationResponse`), `contracts/storage-policy.md`
> (§1 raw↔canonical same-UUID pairing, §3 derived positioning), `contracts/reliability-spec.md`
> (§Idempotency's recomputation-equivalence premise); decision basis:
> `docs/adr/0001-interpretation-layer-separation.md`,
> `docs/adr/0002-deterministic-methodology-resolution.md`,
> `docs/adr/0003-open-methodology-field-and-taxonomy-placement.md`.
> This file is the **sole authority** for the interpretation-pipeline (Detection / Resolution /
> interpretation records / revision / dev_activity / declared channel) clauses — other files
> only cite this file's section anchors (§Record, §Evidence, §Resolution, §Full-Text,
> §Declared, §Revision, §Dev-Activity, §Store), and establish no separate clauses.
> spec-only: implementation belongs to v0.0.3 (ROADMAP v3; this knife carries zero code).

## 1. §Record — the interpretation-record field table

Each record in the Interpretation Store **MUST** carry exactly the following fields
(ADR-0001 field table, v0.0.2.1 finalizes its persistent form):

| Field | Semantics |
|---|---|
| `interpretation_id` | record primary key — UUIDv7 (same layout as `argus/events.py::new_event_id()`, reliability-spec §ID) |
| `run_id` | the interpreted run |
| `methodology` | adapter id or `null` (→ projected as `unrecognized`) |
| `dev_activity` | `boolean \| null` — whether this run is observed to have development activity (the §Dev-Activity definition) |
| `evidence[]` | `{type, ref, value}` — type ∈ `fingerprint \| declared` (ADR-0002); ref points back to a canonical event or a declaration source |
| `supersedes` | the previous interpretation-record id — the identification-history chain |
| `produced_by` | the component that produced this record (normalizer / adapter / user-declaration) |
| `created_at` | UTC wall clock, the moment the record was produced |

- Interpretation records **MUST NOT** carry fields outside the table
  (`additionalProperties: false`, openapi `InterpretationRecord`).
- Interpretation records are **derivative artifacts**: recomputable from canonical (when
  necessary via `raw_ref` for full text, §Full-Text), sharing the Canonical Store's
  storage-policy §4 "reclaimable, reconstructible" positioning (ADR-0001 rule 2).
- The CanonicalEvent fact stream **MUST** stay at zero interpretation content: event
  fields and enums **MUST NOT** add methodology proper nouns (ADR-0001 rule 1).

## 2. §Evidence — evidence has exactly two types

A run being tagged with a methodology **MUST** rest on only the following two decisive
evidence types (ADR-0002 ruling 1), each `evidence[]` entry being `{type, ref, value}`:

| type | ref | value | Semantics |
|---|---|---|---|
| `fingerprint` | the canonical `event_id` where the hit sits | the matched marker string | the adapter's custom decisive marker; currently the fingerprint table's only entry `superpowers`, regex `superpowers:[A-Za-z0-9][A-Za-z0-9._-]*` (same string as `argus/adapters/superpowers.py`) |
| `declared` | `config://declared` | the methodology name the user declared | a declaration at the integrator configuration layer (§Declared) |

- **MUST NOT** implement any confidence score — rule-point systems and statistical models
  are both excluded (ADR-0002 ruling 3): an interpretation record carries only evidence
  type and provenance; "how much it looks like" is not a semantics Argus should invent.
- Evidence **MUST** support Workflow Resolution (identity identification), **MUST NOT**
  constitute any compliance verdict (ADR-0002 ruling 5); "loading/declaring a skill" ≠
  "following that methodology".

## 3. §Resolution — projection value domain and no-hit semantics

- The `methodology` projection field is an **open string** (ADR-0003 ruling 1): value
  domain = registered adapter ids ∪ `unrecognized`; the two existing values' semantics are
  unchanged (backward compatible, only relaxed never tightened).
- All evidence miss → single value **`unrecognized`** (a single noun, no separate `custom`
  — ADR-0002 ruling 2).
- Declaring a methodology name with no adapter correspondence in this install: the
  projection still **MUST** be `unrecognized`, but the declared value and provenance
  **MUST** be fully preserved in the interpretation record's `evidence[]` — data is not
  dropped, not mislabeled.
- An `unrecognized` run **MUST** go through the general Run/Event view (ROADMAP principle
  9).

## 4. §Full-Text — detection must not rely on truncated text alone

- fingerprint matching **MUST** be able to obtain the full text: via the canonical event's
  `source.raw_ref` looking back into the raw store (storage-policy §1's one-hop direct
  reach).
- fingerprint scanning **MUST NOT** rely only on the canonical-side truncated excerpt —
  the current goal 500-character truncation (`argus/runtimes/hermes.py:470`, registered in
  integration-contract §4) is a known misjudgment source: a marker landing past the 500th
  character is mislabeled `unrecognized`. The implementation fix is listed for v0.0.3
  (same debt).
- The raw side **MUST NOT** have any alternative detection shortcut carried by the
  canonical excerpt: only the raw full text and the evidence entries can answer "why this
  verdict".

## 5. §Declared — the declaration channel

- The declaration channel is `$ARGUS_DATA/declared.toml`, syntax (TOML, readable by
  stdlib `tomllib`):

  ```toml
  [runtime]
  hermes = "superpowers"        # key = runtime id, value = methodology name

  [dataset]
  "<dataset_id>" = "superpowers" # key = the dataset_id of storage-policy §2, value = methodology name
  ```

- Sections `[runtime]` / `[dataset]`, values are always methodology-name strings; a
  `[dataset]` hit **MUST** take precedence over `[runtime]` (a more precise declaration
  overrides a broader declaration).
- How a run maps to a `[dataset]` key: take the `dataset_id` carried by its raw/canonical
  rows (canonical paired via `source.raw_ref`, storage-policy §1/§2).
- Missing file/missing section = no declaration (empty set), **MUST NOT** error because of
  a missing file — a declaration is an optional enhancement, not a prerequisite.
- On a declaration hit **MUST** produce evidence
  `{type: "declared", ref: "config://declared", value: <name>}` (§Evidence table).

## 6. §Revision — a re-judgment only appends, never rewrites in place

- A re-judgment **MUST** = append a new record + `supersedes` pointing at the previous
  record's id, **MUST NOT** overwrite in place (ADR-0001 rule 3); the first-version
  record's `supersedes` is `null`.
- A `run_id`'s `latest` (the `supersedes` chain's end) **MUST** be exactly one; all
  historical versions **MUST** be queryable
  (`GET /api/v1/runs/{run_id}/interpretation`'s `{current, history}`, `history` in
  `created_at` ascending order).
- Replaying the whole event stream **MUST** be able to reproduce every verdict and its
  basis — first judging `unrecognized`, later obtaining clear evidence and re-judging,
  both versions are on the chain (the ADR-0001 Context requirement, same v0.0.3
  acceptance).
- Idempotency: rerunning detection with the same input, if the result's `methodology` and
  `dev_activity` are both identical to the latest record → **MUST NOT** append (an
  identity recomputation is not a re-judgment).

## 7. §Dev-Activity — annotating non-development runs

- Every interpretation record carries `dev_activity: boolean | null`, semantics:

  | Condition | Value | Presentation |
  |---|---|---|
  | activity_index has ≥1 non-UNKNOWN activity (`category ≠ UNKNOWN`) | `true` | as usual |
  | activity_index has rows but all UNKNOWN | `false` | UI labels "no development activity observed" |
  | activity_index has no rows at all (insufficient data) | `null` | no label (absence creates no value, iron law 2) |

- `dev_activity` is an **optional added field** in `RunSummary` / `RunDetail` — an existing
  response may lack this field, consumers **MUST** tolerate absence.
- The annotation is presentation information, not a classification verdict: a
  non-development run **MUST** still display as usual, data does not disappear, no
  misclassification (ADR-0002 Consequences, Roy's ruling). For the activity vocabulary and
  index-entry shape see `contracts/activity-taxonomy.md`.

## 8. §Store — the Interpretation Store's positioning

- The v0.0.3 backend storage **MUST** store the Interpretation Store separately from the
  Canonical Store (ADR-0001 Decision), entries are exactly the §Record field table.
- The methodology-injection phase boundary **MUST** be carried by interpretation records,
  **MUST NOT** be written back to the fact stream — the `stage_marker` kind is only for
  factual phase boundaries explicitly emitted by the source/runtime (ADR-0003 ruling 2;
  openapi `StageMarkerPayload` description in tune).
- The adapter's duty **MUST** be narrowed to a pure function of "canonical events (when
  necessary via raw full text) → interpretation record"; **MUST NOT** write back
  fact-stream events or run fields (ADR-0001 rule 4).
- Contract version negotiation: the consumer side **MUST** first read
  `GET /api/v1/instance`'s `capabilities` before delivering/interpreting, deciding
  behavior by `contract_version` (ADR-0004 ruling 2).

## 9. Cross-reference points

| Document / location | Cites this file's section |
|---|---|
| openapi `InterpretationRecord` description | §Record |
| openapi `RunSummary.methodology` / `RunDetail.methodology` (open string) | §Resolution |
| openapi `RunSummary.dev_activity` / `RunDetail.dev_activity` | §Dev-Activity |
| openapi `StageMarkerPayload` description | §Store (stage_marker exits the fact stream) |
| openapi `GET /api/v1/runs/{run_id}/interpretation` | §Record, §Revision |
| `contracts/activity-taxonomy.md` | §Dev-Activity (UNKNOWN-determination input) |
| `argus/backend/interpretation.py` (v0.0.3 implementation) | this file's full text is the acceptance baseline |

---

# Amendment — 2026-12-02, v0.0.6 contract-tuple expansion

> **amendment 2026-12-02 (v0.0.6), OWNER-approved additive** (Roy 12/02 approval —
> contract touchpoints: additive only, backward compatible — existing required fields
> zero change, this section's new fields all optional, Event Protocol and Collector
> contract zero diff, pinned by `tests/test_contracts.py` hash-pin). The §1–§9 text above
> is **preserved verbatim**; the three sections below are appended clauses, numbered
> §10–§12. Code-first-then-contract discipline: this section's text ratifies the wire
> shape already delivered by Task 2 (`argus/backend/query.py` / `argus/steps.py` /
> openapi) — not a new design.

## 10. §Recognition — the observation-completeness field (orthogonal to methodology)

- The `methodology` field-value semantics are **unchanged** (§Resolution/ADR-0002:
  identification comes only from fingerprint/declared evidence); this section adds an
  orthogonal "observation completeness" discriminator `recognition`, a four-state value
  domain whose criteria always cite **fact-stream-queryable events**, never guessing
  sub-states from status values (extension of ADR-0002's no-guessing iron law):

| recognition | Condition (all canonical-event-level facts); evaluation order: the zero-canonical-event defensive cell (`unknown`) **precedes** the other judgments — with no events there is no `run_status` to speak of, and it must not fall into the insufficient cell — the rest follow the table order, first hit wins |
|---|---|
| `recognized` | fingerprint hit or registered-declared hit (the current §Evidence path) |
| `insufficient-evidence` | zero hits ∧ (no `run_status` event at all ∨ latest `run_status` ∈ {running, interrupted, timed_out, unknown}) |
| `unrecognized` | zero hits ∧ latest `run_status` ∈ {done, failed} |
| `unknown` | the run has zero canonical events (a defensive cell reachable only at store level — API enumeration comes from canonical, so this run does not exist on the normal path) |

- **UI wording is not contract** (Roy's correction 2): this table only pins "condition →
  field value"; frontend display copy (including "no run-end event observed, no
  methodology evidence observed — cannot judge yet" / "run end observed; no decisive
  evidence of a registered methodology observed" and the like) belongs to the
  presentation layer, **does not constitute a contract clause** — changing wording does
  not require touching this file. The `unrecognized` wording must not imply "observation
  complete / data complete".
- **Arm asymmetry registered as fact** (builder-check #7): the historical-import path
  folds interrupted/timed_out into failed (`argus/runtimes/hermes.py` STATUS_MAP), the
  live collector arm preserves interrupted (`collector/mapper.py`) → the same
  "interrupted" run reads as `unrecognized` through historical import and
  `insufficient-evidence` through live. This is a difference in the fact stream itself,
  **not a bug**: this contract **does not** require the two arms to be symmetric, and the
  implementer **MUST NOT** smooth it over by "fixing" the normalizer (stability
  constraint); the UI annotates import sources.
- **Carriage**: record field `recognition` (storage adds a column, NULL = pre-v0.0.6 old
  rows) + RunDetail field `recognition`. Old rows **MUST NOT** be batch-backfilled /
  re-ingested: query reads NULL → derives in place from the fact stream per this table
  for presentation, **MUST NOT** write back to the record (derivations do not land on
  disk, §Derivation same principle); any subsequent scan_run appending a new record
  writes the field value along with it.
- **Events exist but no run_status event → `insufficient-evidence`**, never silently
  classified as `unrecognized` (no guessing into a cell, review focus 2).

## 11. §Derivation — steps / verification_hints are query-time derived views

**Positioning**: `steps` and `verification_hints` (RunDetail optional fields, the openapi
AMENDED face) are **read-time derivations** — **not into storage, not into the revision
comparison tuple, replay-invariant** (builder-check #6: steps' input is **not** the
record's evidence[]; the record only carries the verdict — a live run's later-phase
instances reading the record must distort). The execution topology belongs to
`argus/steps.py` pure functions + `query.py` single-point feeding (canonical events +
the same-pass raw full-text sweep hit set + descriptor).

**Normative shape (normative derivation-output shape, ledger-R5 freeze, openapi
`RunDetail.steps` verbatim mirror)**:

```json
{"phases":[{"phase":"<string>","status":"done|failed|running|unknown|unobserved",
            "span":{"start":"<ISO|null>","end":"<ISO>"} | null,
            "instances":[{"marker":"<string>","skill":"<string>",
                          "event_id":"<uuid7>","seq":<int>,
                          "ts":"<ISO|null>","worker_id":"<string>",
                          "ordinal":<int>}]}],
 "order_notes":[{"from_phase":"<string>","to_phase":"<string>"}]}
```

`verification_hints` is an array of `{"hint": string, "event_id": uuid7, "ts": ISO|null,
"ok": boolean|null}`; a hint whose ts falls inside a phase span belongs to that phase,
and unattributed ones are listed as 'unassociated' (attribution is the presentation
layer, not a field contract).

**Derivation rules**:

- **declared-type evidence does not constitute a step**: derivation only takes
  `type=="fingerprint"` hits; a `ref=="config://declared"` declaration only decides
  methodology attribution and produces no instance.
- **marker only locates, produces no evidence**: phase `status` is **judged by events
  only** (F-T1-R1 fold, order binding): all done ∧ the run's latest `run_status` ∈
  {done,failed} → `done`; any failed → `failed`; any running → `running`;
  interrupted/timed_out/status missing/ambiguous → `unknown` — **interrupted is not
  completion**; zero instances → `unobserved`.
- **`unobserved` is a display state, not a status state**: observed-absence, **MUST NOT**
  be rendered as failure or any negative verdict; wording 'not observed' (bootstrap-class
  phases default per phase grading to 'the source usually does not record').
- **orphan-canonical skip**: a canonical row with no paired twin on the raw side → that
  event is **honestly absent** from both derivation channels (markers/hints), same
  principle as interpretation §Full-Text's orphan-skip discipline; byte-type raw payloads
  are invisible to the derivation channels (F-T2-R2 registered as a known false-negative
  face, same discipline as the fingerprint channel, no separate law).
- **repetition = Nth observation** (`ordinal` counting from 1); **rework = order recovery**
  (`order_notes`: a phase-rank decrease appears against seq order; both instances listed,
  **no cause claimed**).
- **verification hints only reach 'test/version-control activity observed'**:
  success/failure cites only the event `ok` boolean raw value, never parses exit-code,
  never claims a pass; the scan target is the raw full text, not the excerpt.
- **descriptor absent = the field entirely absent**: when a run's methodology has no
  corresponding workflow descriptor, the `steps`/`verification_hints` fields **do not
  appear** (not null, not empty arrays), and consumers degrade to the general view; the
  two fields **MUST** appear together or be absent together.
- Wording iron laws carry over from the plan Global Constraints: skip = 'not observed',
  retry = 'Nth observation', rework = 'order recovery'; this amendment section (§10–§13)
  contains no compliance-verdict wording about any run (derivation only states
  observations, never judges behavior).

## 12. §Revision — comparison-tuple amendment (appended, original text untouched)

§6's original text (v0.0.2.1) stays; **amendment 2026-12-02 (v0.0.6), OWNER-approved
additive**: R-B's "append only when latest flips" comparison tuple expands from
`(methodology, dev_activity)` to:

```
(methodology, dev_activity, recognition)
```

- `steps`/`verification_hints` are **not** in the comparison tuple — read-time
  derivations, revision chain zero pollution (§Derivation; builder-check #6 same-principle
  extension).
- The idempotency clause stands: same input rerun, the triple all identical → **MUST NOT**
  append.
- This section is part of the §Revision clauses; when §6's original text and this append
  conflict, this append prevails (the comparison-tuple entry count).

## 13. Cross-reference points (amendment)

| Document / location | Cites this amendment section |
|---|---|
| openapi `RunDetail.recognition` / `InterpretationRecord.recognition` | §10 (§Recognition) |
| openapi `RunDetail.steps` / `RunDetail.verification_hints` | §11 (§Derivation) |
| `argus/steps.py` (derive_steps / derive_verification / classify_recognition) | §10, §11 are the acceptance baseline |
| `argus/backend/query.py` (`_steps_projection` / `run_detail`) | §11 (query-time positioning) |
| `argus/backend/interpretation.py` (R-B triple) | §12 (§Revision after the amendment) |

## 14. §Wording — UI copy language amendment (appended, original text untouched)

**amendment 2026-12-04 (v0.0.8 T3, Roy 12/04 ruling 2A)**: the language of the whole-site
UI product copy (frontend copy tables + backend read-time-derived on-screen strings) is
**English**; §3/§11's state→wording mapping method and the wording iron laws (skip = not
observed, retry = Nth observation, rework = order recovery, absent ≠ 0, claim ≠
verification evidence) are **language-agnostic, zero revision** — this section only swaps
the language of the rendered strings; the mapping table itself is untouched.

- Chinese in the demo/synthetic corpora (run titles, original dialogue text) is **data
  content**, not UI copy (ruling 3A) — outside this section's constrained scan face.
- `SKILL_STEPS` descriptor titles are from this version on **verbatim English** of
  SKILL.md (ruling 2A), consistent with openapi `StepLayer.title`'s "SKILL.md wording
  verbatim" claim, repairing the existing contradiction between the old Chinese paraphrases
  and the contract claim.
- §1–§9's text stays verbatim untouched (additive-only); this section is a language
  amendment clause — when it conflicts with §1–§9, "the law is unchanged, the language is
  English" prevails.

---

## 15. §Evidence-Grounding — three-tier evidence law for landed methodology artifacts (v0.0.8.1 T1 amendment, OWNER-approved 12/05; §1–§14 verbatim untouched, this section is pure addition)

**The law (owner 12/05, canonical): what an agent says is not evidence —
what a superpowers skill LANDS in a contract file is.** The query-time
derivation `argus.steps.derive_sdd_evidence` (fed the SAME single raw-twin
sweep as every other read face — zero new raw reads) grades each
observation into exactly one of three strengths, reusing the existing
confirmed/inferred vocabulary family and inventing no new concept family
(§Derivation discipline):

- **mechanical** — a registered SDD script (`argus.evidence_grammar.
  SDD_SCRIPTS`: task-done / task-brief / task-start / review-package /
  sdd-workspace) invoked in a command-bearing tool_call, PAIRED with a
  GREEN result (structured `exit_code == 0`, else the live-arm status
  "ok"). A `task-done` writes its ledger line only when the tests are
  green — the strongest signal. Owner ruling 1A: the script call + green
  result pairing IS the carrier; the ledger append happens INSIDE the
  script and never surfaces as a separate write event — the derivation
  invents no observation plane the sources cannot show.
- **file-landed** — TWO observation channels, per the controller ruling
  (v0081-T1, ledger 12/05): (1) a WRITE-SEMANTIC tool event
  (`WRITE_CHANNELS` rows — the same tool set as §Declared artifacts, plus
  the content keys) whose declared path matches the contract-path grammar
  and whose payload CONTENT carries a ledger-line hit; (2) an APPEND
  COMMAND (`cat`/`tee`/`printf`/`echo` redirecting `>>` to, or `tee -a`,
  a contract path) whose VERBATIM command bytes carry a ledger-line hit —
  SDD convention appends ledgers by terminal heredoc (this repo's own
  V-cycle ledger is the existence proof of the channel). This is NOT the
  v0.0.7 anti-guessing plane: the ARTIFACT multiset (this section's
  sibling law) stays zero-diff; evidence reads OBSERVED event bytes and
  invents nothing. Counterexamples are law, not advice: a redirect to a
  NON-contract path declares NOTHING; prose quoting a ledger line in
  chat is claim-only, NEVER file-landed.
- **claim-only** — the same line grammar present ONLY in assistant prose.
  `self_reported` rides status `not_observed` and NEVER promotes
  (ADR-0002, §5 ladder untouched). No chat NLP: the judgment is purely
  the negative 'claim present, carrier absent' against the two carrier
  channels.

**Conflict law (owner ruling 4A): a claim and the ledger that disagree
are rendered DUAL** — both ship inside `sdd_evidence[].lines[]`, each
graded with its own strength; the file tier decides nothing silently and
the claim is never erased (4A doctrine: no cause attribution). **Per-run
attribution (ruling 2A): evidence counts in the run whose events carried
the write/execution**; lines another run appended to the same file never
appear in this run's records — they count for the run that actually
carried the write (no pointer affordance ships).

**The wire (RunDetail, additive):** OPTIONAL READ key `sdd_evidence` —
array of per-task records `{task_n, status ∈ {mechanical, file-landed,
not_observed}, lines[], script_runs[]}`, appearing ONLY for a run whose
methodology resolves to an evidence-grammar registered methodology AND
whose stream carries at least one observation — absent == no methodology
carrier observed, NEVER an empty array or null (iron law 2, §Derivation).
`text` entries are VERBATIM lines with a sha256 `text_digest` and the
observing `event_id`/`raw_ref` — the acceptance answer to 'Task N claims
completion — which file, which line supports it, by which event was it
observed' is one field walk.

**Grammar placement law (R15, extended):** every path, line, script and
claim pattern lives in `argus/evidence_grammar.py` (pure data + pure
matchers, stdlib-only, zero I/O, zero backend imports — the
artifacts_grammar discipline). The derivation code carries ZERO
methodology vocabulary (pinned by source scan); an UNLISTED path is not
recognized (unlisted path = not recognized); the extension seam for a future methodology
is one `EVIDENCE_METHODOLOGIES` row + its grammar rows + its pins.

**Red line (this version's architecture selling point):** pure READ
plane — `argus/events.py`, `collector/`, storage DDL, ingest, normalizer
carry ZERO diff; no new event kind is observed, the evidence rides the
events the fact stream ALREADY ships. The record plane never stores this
view (v0.0.6 lesson 'reading a record always distorts'): replay-stable
derivation over the fact stream, builder-check #6 family.


## 16. §Task-Hierarchy — read-time task identity and containment law (v0.0.9 H1 amendment, OWNER-approved 12/06; §1–§15 verbatim untouched, this section is pure addition)

**The projection.** RunDetail gains the OPTIONAL READ key `tasks`: a
query-time projection over the run's OWN canonical event stream
(`argus/tasks.py:derive_tasks`, pure stdlib, zero I/O — the steps/
verifications/sdd_evidence builder-check #6 family). NEVER stored in the
Interpretation Store, NEVER part of a revision tuple, replay-deterministic
(shuffled input order yields byte-identical output — pinned). Zero new
SQL, zero raw sweeps: every field rides the canonical events the fact
stream already ships.

**Identity (separate from display, §2.2).** A task exists ONLY where the
source stated it: `worker:<session_id>` from an explicit `worker_spawned`
event, or `marker:<event_id>` from an explicit `stage_marker` whose
`payload.stage_kind == plan_task`. `title` (goal_excerpt / stage_name) is
a DISPLAY field — it never takes part in identity or in any edge
decision. The run's root worker is NOT a task: no root task is ever
invented (a child whose recorded parent is the root session rides
`parent_target_kind == run_root`).

**Containment edges — the FK-only law (§2.1).** An edge is created ONLY
where the source explicitly recorded the relationship, i.e. the
session-FK carrier `trace.parent_worker_id` written by the normalizer's
parent-session walk (`normalizers/hermes.py:_owner_ctx`). This is the
ONE deterministic containment source in the current instrumentation.
NEVER an edge from: similar task names, temporal proximity, worker spawn
order, shared run ids, prose ("I will split this into three tasks"),
file/branch names (mutation-knife pinned in tests/test_v009_h1_tasks.py
— adjacency + identical-name corpora provably ship zero edges).
Task-level (non-worker-level) parent references are NOT observed in
Hermes payloads — honest gap, surfaced as such, no fabrication in the
collector or backend.

**Dependencies — not observed (separate concepts, §2.2).** Containment
and dependency are DIFFERENT relations. The event model carries NO
carrier for an explicit dependency (no kind, no payload field, no
structured artifact records one), so the projection emits NO dependency
field at all: absence of dependency data == dependency not observed,
rendered "Not observed", NEVER a guess. Smallest additive
instrumentation requirement (v-next candidate, deliberately NOT
implemented in this version per design §0 — an unfilled fake field would
violate the no-invention law): a `depends_on[]` reference on a
task-bearing `tool_call` payload, plus its normalizer carrier.

**Status.** The task's status is the LAST `worker_status` on the task's
OWN stream, surfaced in the closed EventStatus vocabulary verbatim
(done/failed/running/interrupted/timed_out/unknown). `unknown` ==
unanswered (the stream never said — never defaulted to done, absence is
not zero and not success); `interrupted` stays `interrupted` and is
never folded into completed. A `run_status` is a RUN fact, never a task
status, and is never used to fill one.

**Malformed handling — surface, never repair (§2.2).**
duplicate_task_identifier (several spawn facts, one identity),
cyclic_containment (FK walk re-enters), conflicting_parent_reference
(one stream, distinct parent values) ship in `anomalies` with their
task ids and evidence pointers while ALL underlying facts stay listed
unchanged; a missing FK target rides its edge as
`parent_target_kind == unresolved` (shown with provenance, never
hidden). The derivation never crashes and never repairs a cycle into a
false hierarchy.

**Empty-state distinction (§2.2).** No task fact at all == the key is
ABSENT ("No task data observed for this run." — never null, never an
empty outer object, iron law 2). Tasks observed with no hierarchy fact
== key PRESENT with `containment_edges: []`. These two states are
different sentences and different UI states; the inner empty array is
the honest zero-record statement, not a degradation.

**Red line (this blade's architecture invariant).** Pure READ plane:
`argus/events.py`, `collector/`, storage DDL, ingest, normalizer carry
ZERO diff; no new event kind; the wire change is ADDITIVE-optional on
RunDetail with the required list byte-frozen (R7/ADR-0004 feature-probe
discipline).

## 17. §Rework — three-signal attempt-sequence derivation law (v0.0.9 K1 amendment, OWNER-approved 12/06; §1–§16 verbatim untouched, this section is pure addition)

**The projection.** RunDetail gains the OPTIONAL READ key `rework`: a
query-time attempt-sequence projection over the run's OWN canonical
event stream (`argus/rework.py:derive_rework`, pure stdlib, zero I/O —
the steps/verifications/sdd_evidence/tasks builder-check #6 family).
NEVER stored, NEVER part of a revision tuple, replay-deterministic
(shuffled input order and PYTHONHASHSEED flips yield byte-identical
output — pinned). Zero new SQL, zero second raw sweep: lane 3 rides the
SAME caller sweep through `derive_verifications(..., attempt_trace=True)`.
Appears ONLY when at least one instance was observed — ABSENT == "No
rework observed." (never null, never an empty outer object, iron law 2).

**The count law (§3.1). A rework INSTANCE is counted ONLY on one of
three deterministic signal lanes** — each an observable, recorded
recurrence with per-attempt provenance; NOTHING else:

1. `ledger_fix_round` — the §15 evidence grammar's LANDED `fix-round`
   ledger lines (`Task N: fix round R/5`: the skill contract explicitly
   recording a repeat round). Reuse, not re-parse: lines arrive through
   `derive_sdd_evidence` (classified, deduped, task-attributed); the
   round NUMBER is read via `evidence_grammar.FIX_ROUND_RE` (grammar
   plane, R15 placement law extended). Only LANDED lines count — a
   fix-round sentence in agent prose is claim-only and NEVER forms an
   instance (§15 tier law + instruction §3.1: 'I will retry' is a claim,
   not proof; mutation-pinned wire-side too).
2. `phase_regression` — the §Derivation rail law's `order_notes` (a
   phase-rank decrease in seq order; 'both instances listed as-is'). One instance per
   note: `by_signal.phase_regression` per run SUMS to the dashboard
   `rework_count`/`rework_hotspots` — the SAME notes counted, the COUNT
   law byte-compatible, this face the per-run INSPECTION layer, never a
   second competing metric (§3.3).
3. `verification_retry` — a FAILED check observation followed by a NEW
   execution of the SAME identifiable target. The R9 chain's linkage law
   RE-AIMED at attempt sequences: command equality on one worker stream
   == linkage `confirmed`; the chain's similarity arm (same-worker
   target-token overlap) and cross arm (cross-stream command equality)
   == linkage `inferred`. Nearest-predecessor selection mirrors the
   chain's max-seq law. The verdicts, pairing, and token grammar are
   the chain's OWN machinery (attempt_trace surfaces the occurrence
   rows — zero re-derivation, zero second implementation).

**FORBIDDEN inferences (mutation-pinned, §3.1):** same TOOL NAME twice
is not rework; temporal proximity links nothing; the same file touched
without a recorded relationship counts nothing; an agent SAYING it
retried counts nothing; a later success UNLINKABLE to a failure is not
a rework instance; passed→passed repetition has no failed→re-run signal
and stays uncounted.

**Linkage grading is first-class data (§3.2/§3.4).** Weakly linked
sequences ride `linkage: inferred` — VISIBLE, never folded into a
confirmed count, never hidden. `resolution` states ONLY what a later
fact said (lane 1: landed task-complete for the SAME Task N after the
last round; lane 2: the to-phase's EXISTING status fold via
REWORK_PHASE_LAW; lane 3: the sequence's LAST ANSWERED outcome). Key
ABSENT == never answered; the unanswered fourth state rides
`summary.unanswered_instance_ids` — missing, invalid, unanswered, and
zero stay four distinct states.

**Per-attempt surface (§3.2).** seq + carrier event + clock and worker
WHERE CARRIED + lane-specific `detail` verbatim from the fact it rides;
`gap_ms` between consecutive clocks only when BOTH parse and the delta
is non-negative (the v0.0.8 V1 duration-validity law mirrored — absent
== timing not observed, never zero-filled, never negative). `evidence`
is the provenance hop union (event_id + seq + raw_ref where the carrier
exposes one) — the Raw Events inspector jump anchors (§3.3).

**No rate, no cause (§3.2 + ruling 4A wording law).** The event model
offers no defensible denominator — this face ships COUNTS only; a
rework count is an observed recurrence, never proof of why. No cause,
reason, blame, or rate field can exist on `rework`
(additionalProperties false; a shape-scan test forbids the vocabulary).

**Red line (this blade's architecture invariant).** Pure READ plane:
`argus/events.py`, `collector/`, storage DDL, ingest, sse, normalizers
carry ZERO diff; no new event kind; openapi ADDITIVE-optional (required
lists byte-frozen; ReworkInstance/ReworkAttempt/ReworkSummary join the
frozen-aggregate exclusion roster as additive defs). `argus/steps.py`
carries a DECLARED additive-only touch — one keyword-only parameter
(`attempt_trace`, default OFF: every pre-existing call site
byte-identical, the §10 `conflicts` precedent; the removed signature
line is allowed EXACTLY by the red-line test).

## 18. §Observation-Gating — grammar_scoped surfacing decoupled from identity (PROPOSED amendment, 2026-12-06, docs-only design basis — NOT yet OWNER-approved; decision pending open question Q2 in docs/adr/0006; §1–§17 verbatim untouched, this section is pure addition)

**The gate law.** A read-time derived observation face may declare exactly
one `observation_gate` value:

- `identity_scoped` — today's §15 law, byte-frozen: the face renders only
  where the run's `methodology` resolves (fingerprint ∪ declared, §Evidence)
  to a registered evidence-grammar methodology AND the stream carries at
  least one observation. Every existing face (steps, verification_hints,
  sdd_evidence) stays here. This amendment changes NOTHING for them.
- `grammar_scoped` — NEW: the face renders iff (1) its methodology evidence
  profile is REGISTERED in this install, AND (2) the run's own canonical
  event stream carries at least ONE verbatim hit of a registered grammar row
  of that profile (path/line/script/claim/check grammar — the §15 grammar
  placement law unchanged). Identity resolution is NOT an input: a run whose
  `methodology == unrecognized` renders the face honestly — 'identity
  unrecognized, but these landings were observed' is a true sentence, not a
  contradiction.

**The red line (ADR-0006 decision 1).** A grammar hit NEVER writes the
`methodology` field, NEVER enters the §12 revision comparison tuple, NEVER
becomes a third `evidence[].type`, and NEVER forms an identity claim. UI
wording of a grammar_scoped face takes OBSERVATION as its only subject
("observed / not observed <construct>"); a methodology-attribution
sentence MUST NOT appear in it. Surfacing without this decoupling is the
forbidden inference 'having a spec file ≠ using SDD' restated.

**Dedup law — profiles are VIEWS over facts.** A grammar_scoped hit creates
NO canonical fact duplication: the same event bytes are the SAME fact no
matter how many profiles' grammars match them. Observation faces consume
the ONE existing raw-twin sweep (zero new raw reads, zero new event kinds,
zero storage DDL diff — the builder-check #6 red line family); a byte range
matched by two profiles is STORED once, DERIVED-INTO-TWO-VIEWS, each with
its own provenance (event_id + raw_ref). Re-ingest to "materialize" a
profile is forbidden.

**Co-occurrence / conflict law.** When ≥2 grammar-only profiles hit the
same bytes (e.g. two SDD-family profiles sharing a `Task N: complete`
line grammar): BOTH faces render IN PARALLEL, each labeled with its own
profile provenance and citations. There is NO auto-arbitration and NO
aggregate state in the observation plane — arbitration (cf. `ambiguous`,
§10) is the IDENTITY plane's duty and its absence up here is deliberate
(pending Q5; this section states the parallel-render rule the owner
brief prescribes, not a ranking law).

**Normative illustration (non-binding example, TDD).** The behavioral
signature of TDD — the SAME test command observed RED, then a source-edit
observation, then GREEN (a composition of §11 verification facts, exit
codes already carried) — MAY surface as methodology-neutral observed
activity SEQUENCE rows, e.g. `check_sequences`: 'observation 1: command X
failed (event …); observation 2: command X passed (event …)'. This is a
statement of sequence, NEVER a TDD-conformance claim, NEVER a
`methodology` assignment (ADR-0002 ruling 3, ADR-0005: inferring TDD from
test frequency or commit interleaving is the inference plane and stays
permanently shut). The only honest identity route for TDD remains
`declared` (Path A).

**Presence law (unchanged, iron law 2).** grammar_scoped faces follow §15
verbatim: absent == no carrier observed, NEVER an empty array or null;
every field rides the events the fact stream already ships; replay of the
same stream yields byte-identical output.


## 19. §Profile-Registration — the Methodology Evidence Profile as the sixth registry slice (v0.0.10 M1 amendment, OWNER-ruled 2026-12-07: "strategy+specification+registry", pure-Python carrier; §1–§18 verbatim untouched, this section is pure addition)

**The registration law.** A Methodology Evidence Profile (formal spec:
`docs/architecture/methodology-evidence-profile.md`; design basis: ADR-0006
owner rulings 2026-12-06/07) is registered data, not code paths: six
optionally-absent blocks (`meta`, `identity`, `grammar`, `workflow`,
`conformance`, `gating`), each independently versioned, carried as pure
stdlib-only Python (`argus/profiles/`). Registration rides the EXISTING
`runtimes_registry` seam as its sixth slice (`RuntimeSpec.profiles`,
profile-id -> Profile), keyed by the profile's own `meta.id`, with the
same merge/conflict/withdraw mechanics and the same object-identity
shadowing refusal as the fingerprint and workflow slices. The live table
is `argus.profiles.PROFILES` — the direct door and the runtime-slice door
land in that ONE table; a second profile store is forbidden (§4.2
single-adaptation-point law). An unregistered profile id degrades exactly
as §18 prescribes: its grammar_scoped face renders nowhere; lookup returns
None, never raises, never guesses.

**Validation law — registration-is-lint, zero runtime schema validator.** All
structural validation runs at register time and raises ValueError before
anything is stored: id kebab and globally unique; stability in the
three-value roster; every present block carries an integer `version >= 1`;
every regex slot compiles; every cite-bearing grammar row carries a
non-empty cite; observation_gate in §18's two values; row slot names in
the closed per-family roster (an unknown slot name is a typo that silently
never matches — it must fail at registration, not at observation). After
a successful registration the read faces TRUST the table: no query-time
schema validation exists or may be added while the pure-Python carrier
ruling holds.

**Dedup law (restated, unchanged).** Same bytes are the same fact: profile
registration NEVER duplicates, re-stamps, or re-derives canonical events.
Profiles remain VIEWS over the one event stream (§18 dedup law verbatim);
this amendment adds no event kinds, no storage DDL, no collector or ingest
diff, and — this knife — no wire change at all: `contracts/argus.openapi.yaml`
is untouched and un-pinned here, because no new READ key ships until a
profile is actually ported (the `<id>_evidence` key family is a later
knife, with its own RE-PIN per protocol).

**Import-direction law.** `argus/profiles/` is a pure-data leaf: it imports
stdlib only and MUST NOT import `argus.backend.*`, `argus.runtimes.*`, or
`argus.adapters.*` — enforced AST-wise by `tests/test_import_direction.py`
(the existing lint family, extended, not replaced). The registry's crossing
into the package is the single legal edge in that direction.

## 20. §Profile-Read-Law — the superpowers port: read faces through the profile table (v0.0.10 M2 amendment, pure addition; §1–§19 verbatim untouched)

**The port fact.** The superpowers methodology is now carried as one
complete Methodology Evidence Profile (`argus/profiles/superpowers.py`,
six blocks, every row EXTRACTED from the scattered sources of §1's
inventory of `docs/architecture/methodology-migration.md` — derivation
expressions over `argus/evidence_grammar.py` / `argus/check_grammars.py`
tables, verbatim moves for the descriptor tables; zero restated values).
`argus/adapters/superpowers.py` RETIRES to a compatibility shim: its
descriptive DATA is re-exported from the profile (import identity across
the registry crossing — the M-1/M-3 pin law — is exactly what a plain
re-export preserves); the module keeps ONLY the deterministic run->run
rewriter FUNCTIONS, which are identity-plane code, not profile data.

**The single adaptation point (M-6).** Methodology-keyed evidence rows
enter the derivation at exactly ONE place: `argus/steps.py::_evidence_view`
(resolving a methodology id to its profile's grammar rows, or None).
`derive_sdd_evidence` and the `steps.py:1327` matcher family take an
explicit `methodology` parameter; the DEFAULT (`None`) preserves the
pre-port module-table byte behavior exactly — every existing call site
keeps its contract. The wire path (`query.run_detail`) passes the run's
resolved methodology. A methodology with NO registered profile, or with
a profile whose `grammar` block is absent, gets NO evidence face at all
— there is NO silent global fallback to the legacy rows (the M1 review
risk item, closed; §15's safe-direction law stands unchanged for
profile-less methodologies).

**The gate successor.** `EVIDENCE_METHODOLOGIES` (the §15 identity-
membership seam) becomes COMPATIBILITY data only: the wire seam is now
`steps.evidence_plane_open(methodology)` — true exactly when a
registered profile with a grammar block claims that id. For superpowers
this is behavior-preserving (`gating.observation_gate = identity_scoped`,
§18: "changes NOTHING" for identity-carried methodologies — proven by
the byte-golden of this knife, `docs/evidence/v010-m2/`). The
`grammar_scoped` branch of §7(a) (migration doc) is NOT wired here — it
belongs to the P-091 knife with its own wire additions and RE-PIN.

**Built-in carrier wiring.** normalizers/ stays byte-zero (spec §7.4 red
line): the built-in profile rides the hermes carrier's 6th slice with
the wiring executed at the runtimes_registry module tail — the same
door register() replays for a runtime-declared slice (lint, id match,
ownership recorded on the spec slice, freeze, store into
`argus.profiles.PROFILES`), so unregistering the carrier withdraws the
profile exactly like the fingerprint and workflow slices.

**Withdraw law (M1 review minors 1–2, closed).** All three registry
slice withdrawals (`_withdraw_fingerprints`, `_withdraw_workflows`,
`_withdraw_profiles`) pop a key ONLY while the live table still maps it
to the SAME OBJECT the withdrawing spec carries; an entry a different
door replaced stays registered to its current owner and the withdraw
warns (honest degradation — never a silent spec-slice↔table drift).

**Freeze law (M1 review minor 3, closed).** Trust-after-register
presumes immutability: BOTH doors run `argus.profiles.freeze()` right
after the lint passes — every block slot becomes a read-only VIEW of
the same data (`MappingProxyType` over the ORIGINAL dicts: rows seen
through a registered Profile are literally the rows extracted, single
source preserved); lists in tuple slots convert to tuples. Row mutation
through a registered Profile raises. The module-level grammar tables
the rows derive from remain governed by their own verbatim pin tests.

**Deferral, scoped (M1 review minor 1).** The conformance block's
test_id EXISTENCE check (profile spec §4 rule 2's last clause) runs at
PYTEST COLLECTION time in the conformance suite
(`tests/test_v010_m2_port.py::test_conformance_test_ids_exist`), not
inside `register()` — register-time I/O would break the pure-carrier
ruling. The coverage-matrix law itself is NOT deferred: every grammar
row names its pin test in `conformance.pins`, and the matrix's
completeness (one pin per row, one counterexample per detection rule)
is asserted by that suite on every run.

**Extraction edges (the §19 import law, read exactly).** §19's
"imports stdlib only" sentence is about the package's DEFENSIVE edge —
profiles MUST NOT import `argus.backend`/`argus.runtimes`/`argus.adapters`
(the lint roster, unchanged, plus the docstring's stricter prose).
Ported profiles MAY import the pure grammar leaves (`evidence_grammar`,
`check_grammars`) because extraction over those tables IS the single
source — the owner ruling 12/07 'extract rather than copy'; and the shim re-export
(`adapters -> profiles`) plus the registry's bridges are the only other
edges INTO `argus/profiles/`. Shipped-code reads of
`argus.profiles.PROFILES` live at exactly three sites: this table's
registration doors (runtimes_registry), the adaptation point
(steps._evidence_view), and the profiles package's own accessors — a
test enforces the roster.

**Runtime-neutrality law (owner 2026-12-07, mid-M2): a Profile must not
depend on a runtime.** Every matcher-bearing profile field keys on
RUNTIME-NEUTRAL canonical surfaces only — marker TEXT, file paths,
ledger-line shapes, COMMAND text, prose forms, abstract evidence-class
roles. A per-runtime tool name (`write_file`, `skill_view`,
`execute_code`, the sqlite row shapes) may never gate a profile
observation: the runtime coupling lives EXCLUSIVELY in (a) the runtime
slice (the registry carrier contract — which runtime's reader feeds the
stream) and (b) the read-path vocabulary mapping the §15/§16 derivation
already owns (`WRITE_CHANNELS` tool rows, `_call_command`'s arg keys —
v0.0.6 law). Cite/provenance strings are legal history, not matchers.
One profile must serve EVERY runtime that produces the canonical
shapes. Enforcement artifact: the dual-arm portability golden —
`tests/test_v010_m2_port.py::test_portability_dual_arm_identical_
profile_observations` (same corpus through the live /ingest arm and the
importer/state.db arm → IDENTICAL profile-observation multisets, the
fullflow dual-arm precedent extended to the evidence plane) plus
`test_portability_identity_marker_is_runtime_arm_agnostic` (identity
hit under a foreign-shaped runtime event) and the static matcher-field
audit `test_portability_audit_zero_runtime_tokens_in_matcher_fields`.
Portability is a CONFORMANCE-VERIFIED property of the profile data,
never a carrier-specific code path.

## 21. §Kanban-Vocabulary — Hermes Kanban methodology finalization + the S1-K1 identity-feed gap note (v0.0.11 K1 amendment, OWNER-ruling basis 2026-12-07 §8 Q1/Q2/Q6; §1–§20 verbatim untouched, this section is pure addition)

### 21.1 Final status vocabulary (Q6 — "K1 real-schema audit finalizes,
§21 carries the finalization line")

The Hermes kanban task lifecycle has EXACTLY NINE states, verbatim, in
board order, `archived` last as the reserved restore state:

    triage, todo, scheduled, ready, running, blocked, review, done, archived

FINAL BASIS (schema audit 2026-12-07, superseding the design brief's
8-state guess and ROADMAP's 6-state guess — recorded as superseded, not
edited away):

* tool contract: `tools/kanban_tools_schemas.py:79` — the
  `kanban_list.status` filter enum is `[*DEFAULT_WORKFLOW.keys(),
  ARCHIVED]`;
* workflow module: `hermes_cli/kanban_workflow.py:114-139` —
  DEFAULT_WORKFLOW columns (triage/todo/scheduled/ready/running/blocked/
  review/done, :115-124) + `:28 ARCHIVED = "archived"`; `:98-99` —
  ARCHIVED is RESERVED and can never be a column (hence 8 columns,
  9 states: `phase_order` = the columns; `archived` rides `phases`
  only);
* host board DB probe: `~/.hermes/kanban.db` exists with 0 task rows
  today (recorded honestly — the vocabulary therefore finalizes from
  the CONTRACT + workflow module, corroborated by the live scratch-board
  pipeline probe of 2026-12-07 which produced real
  `created/commented/blocked/unblocked/completed` task_events and a
  terminal `done`);
* VERIFIED@hermes-src git.14c58b59 (source tree readable in-sandbox;
  the design knife's UNVERIFIED flag on §0's DB row is CLEARED here).

### 21.2 Name placement (Q1) and identity law (Q2)

`kanban_*` tool NAMES are RUNTIME vocabulary: their lawful home is the
hermes activity map `argus/backend/normalizers/maps/hermes.toml`
(`mapping_version` `hermes-v1`→`hermes-v2`, the 15 rostered tools;
UNKNOWN iron rule intact for every other name). The profile grammar
keys ONLY neutral surfaces — args content, artifact paths, command text
(§20 portability law); NO grammar row name-matches (pinned by
`tests/test_v011_k1_profile.py::test_grammar_lines_key_content_not_names`).
Identity is MUTATING-ONLY (Q2): read-only `kanban_list`/`kanban_show`/
`kanban_attachments` never fingerprint — "checked the board ≠ uses the
kanban methodology" (§18 wording law's mirror).

### 21.3 S1-K1 annex — the identity-feed gap (RECORDED, not bypassed)

K1 ATTEMPTED the lawful registry-side derivation (profile
identity.fingerprints → compiled → `_FINGERPRINTS` aggregate at the
built-in seam; `interpretation.py` zero-touch — mechanically it works:
`sorted(FINGERPRINTS)` gains `hermes-kanban` with zero attribution
drift on the golden fixture corpus and the replay home, both grep-clean
of `kanban_*` name strings). It is NOT shipped because the OWNER-FROZEN
fake-runtime symmetry suite pins the built-ins roster verbatim
(`test_extensibility_fake_runtime.py:181/:377`
`set(FINGERPRINTS) == {"superpowers"}`) and the acceptance law demands
those suites keep their original results UNTOUCHED — a registration-
only knife may not edit them. Measured, not theorised: the trial patch
turned exactly that assertion RED (2 failed — the roster pins at
`:181` AND `:377` both flip), then reverted.

RESOLUTION OPTIONS for K2 (the lawful bridge knife), in preference order:
  (a) amend the symmetry-suite roster pins to derive from the registry
      built-ins (`set(FINGERPRINTS) == set(built-in ids)`) — R1's "the
      4th slice pays for the fold" tax, folded once, methodology-free;
  (b) a profile-fingerprint bridge that registers through the SAME
      RuntimeSpec.fingerprints door with an identity pin per profile;
  (c) fold `_ADAPTER_MARKERS`/`_WORKFLOWS`/`_PROFILES` accessor
      triplets while adding the slice (DEBT pool-2 continuation).
Until then `hermes-kanban` is REGISTERED-NOT-SURFACED: the identity
plane answers `not_observed` (ADR-0002 honest state) and the wire
carries no `hermes-kanban_evidence` key (absence ≠ empty, §15; C6/C7 =
K2). `freshness` of any future board face is `event-derived` (Q3 — T-b
declined).


---

## 22. §Honesty-Addendum — unmapped close wording, goal-less delegates, and the truncation register (v0.0.10.2 honesty blade, OWNER-approved 2026-12-12 "open"; §1–§21 verbatim untouched, this section is pure addition)

- **H1 honesty beyond the end_reason map**: a run whose `end_reason` is
  **unregistered wording** (not in `runtimes/hermes.py`'s verified
  `end_reason_map`, nor containing `fail_text_markers`) has its status
  projected as `unknown` — no longer borrowing `done`.
  Mirroring §10's criteria spirit: only a word form queryable in the
  fact stream can carry 'complete'.
- **H2 goal-less delegate**: a delegate stage with no goal / no readable
  child title **keeps the factory `kind="other"`, `name=""`** — intent
  must not be fabricated with default values; the task plane keeps the
  plan_task-only law (extension of the §H1/K1 design discipline).
- **H6 truncation register (second source appended)**: besides this
  file's §Full-Text-registered goal-500 truncation, the tool_result-side
  `TOOL_RESULT_CAP=400` landed truncation is likewise listed as a
  **known honest limitation** — looking back at raw can only retrieve
  the pre-truncation text; the cure for the reading gap belongs to a
  future Evidence Aggregation layer (full-text carriage on the write
  face), and the current contract takes no truncated text as a judgeable
  premise.
- **H7 recognition value-domain addendum**: §10 table's 'four states'
  was a first draft; v0.0.7.1 T1/C4 (R13) already added `ambiguous` as
  the actual fifth state (judged before `recognized` when `conflicts`
  is non-empty). This clause is a doc-after-the-fact code note; the
  table body stays unchanged per the §1–§21 verbatim discipline, and
  reading follows this clause.

## 23. §Workflow-Profile-Spec — externalizable workflow profiles: TOML carrier through the registration gate, and the client-agent forge skill (Profile Spec blade, OWNER-approved 2026-12-12; §1–§22 verbatim untouched, this section is pure addition)

**Carrier externalization law (A1 — §19 carrier amendment).** The §19
six-block Profile system (`meta`/`identity`/`grammar`/`workflow`/
`conformance`/`gating`, each independently versioned) is no longer
carrier-exclusive pure Python. **Pure-Python carriage is the form of
built-in Profiles; once external authors exist, data files (TOML) import
through the existing registration gate — the 'registration-is-lint, zero
runtime validator' semantics are preserved as-is.** §19's body stays
verbatim untouched (additive-append law); this §23 is the
carrier-amendment registration site (§22 precedent form). The live table
remains `argus.profiles.PROFILES` — built-in and imported Profiles land
in that ONE table; a second profile store remains forbidden (§4.2
single-adaptation-point law).

**Loader placement (A2 — ruling confirmed, no text change).** The TOML
loader is a non-leaf backend module (`argus/backend/profile_files.py`)
+ an import-profile tool; the leaf directory `argus/profiles/`'s
stdlib-only cap is kept. The import-direction/AST pins are satisfied
automatically.

**Recognition bridge (A3 — E4 takes option b) — ⛔ CUT, NOT IMPLEMENTED
(Roy 12/11 ruling).** Ruling: 'no longer care which methodology it is;
just render the workflow per the profile definition'. The E4 bridge
described in this paragraph = extending methodology recognition, which
collides with this ruling; and its target, the §21.3 debt, was removed
with the 12/8 pivot Q-P8. The K1 knife is therefore cut (a leaf, with no
knife dependencies). The text below is kept as a record, NOT implemented
— the roster pin `set(FINGERPRINTS)=={"superpowers"}` stays exactly
as-is, no re-shaping. Related context = 12/8 pivot Q-P1/Q-P2.
~~External Profile fingerprints derived via registry→FINGERPRINTS + a
stability gate reaching the identity face (§21.3 option b — the mandatory
solution, otherwise §5's candidate state has nowhere to sit). The roster
pin `test_extensibility_fake_runtime.py:181/:377` reshapes per the
RE-PIN procedure to `⊇ {"superpowers"}` + a stability-gate leg.~~

**Declaration-face honesty (A4 — new red-line sentence).** The Profile
declaration face is under the same confidence ban — consistent with the
observation plane (§3): a Profile must not carry a confidence/fitting
score anywhere. Registered as a one-sentence clause, to keep later knives
from going astray.

**Design-ruling register (A5/A6).** A5 — the L10 skip-diamond local
topology is finalized (the D(u,m,t) five-tuple condition + six red-form
enumerations; three target-only negative examples; the RC2.fail withdrawn
because the self-tightening over-passed the law, rule count 29→28,
registered as-is). A6 — the format-alias table's 11 aliases
(ID/REF/RE/TOOLNAME/FAMILY/PROOFREF/DPROSE/PROSE(n)/PATHIDX/TESTID/ENUM)
are the SINGLE source for roster format/length columns; scattered regex
is forbidden.

**forge skill (K6) — client-agent auto-capture, OWNER 2026-12-12.** One
`argus-profile-forge` skill lets any client agent, during development,
capture its own workflow into a Profile: the agent checks whether Argus
is enabled; if so, it writes the workflow as a TOML Profile and imports
it through the registration gate. The skill's prompt is **generated**
from the Profile JSON Schema (single source FIELD_DOMAINS → schema →
prompt; humans never hand-copy value domains), so the skill and the
schema cannot drift apart. This auto-trigger ruling overrides the §10-C
'ask once when zero fitting' recommendation; Profile reuse / client-side
storage is decided by the implementation side.

**Unchanged.** The six-block roster, the optionally-absent /
independently-versioned-each law, the TOML decision, the E1–E4 names and
boundaries, registration-is-lint / zero runtime validator, and the
anti-scope-creep list (no profile marketplace / signed distribution /
runtime schema validator / confidence scores) all stay as before. Full
spec text: `docs/architecture/profile-specification-v1.md` (REV2.2.4);
machine evidence: `docs/evidence/v0104-profilespec/`.