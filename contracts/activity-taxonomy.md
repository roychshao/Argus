# Argus Activity Taxonomy — Standard Activity Vocabulary v1 (v0.0.2.1 Knife 1)

> Reference documents: `contracts/argus.openapi.yaml` (`ToolCallPayload`, `CanonicalEvent`),
> `contracts/storage-policy.md` (derived store reconstructible positioning), `contracts/semantic-pipeline.md`
> §Dev-Activity (this file's vocabulary is the input to its UNKNOWN determination); decision basis:
> `docs/adr/0003-open-methodology-field-and-taxonomy-placement.md` ruling 4.
> This file is the **sole authority** for the activity vocabulary and the tool→activity mapping
> spec — other files only cite this file's section anchors
> (§Vocabulary, §Mapping, §Index, §Version); the mapping **data** (which tool counts as which
> category) lives in per-runtime files and is NOT maintained here.
> spec-only: the activity_index implementation belongs to v0.0.3.

## 1. §Vocabulary — the ten-category vocabulary (v1)

The standardized software-development activity vocabulary **MUST** be exactly the
ten categories below (uppercase nouns are the normative values).
This is the observation plane's activity taxonomy, **NOT** a methodology's proper
nouns — no category name may come from a single adapter's phase vocabulary
(extension of ADR-0001 rule 1):

| Category | Semantics |
|---|---|
| `READ` | reading existing content: reading files, grep, retrieval, looking at transcript/diff |
| `WRITE` | changing content: creating/editing/patching files, writing settings |
| `EXECUTE` | executing commands: shell commands, build, scripts (not for verification purposes) |
| `TEST` | execution for verification purposes: running tests, lint, type checks |
| `VCS` | version-control operations: commit, branch, merge, PR/MR lifecycle |
| `SPAWN` | dispatching sub-agents/workers: delegate, subagent, worker spawn |
| `REVIEW` | review: code review, spec review, giving/receiving review feedback |
| `COMMUNICATE` | communicating with people/systems: replying to user messages, notifications, sending messages |
| `META` | observation and self-management activity itself: scheduling, memo/skill recording, pipeline transit |
| `UNKNOWN` | unclassified — **the default value**, see the §Mapping iron law |

- The ten categories are a closed vocabulary: adding a category = a version bump (§Version `v2`);
  in-place expansion **MUST NOT** happen.
- `UNKNOWN` **MUST** be the only possible value when a mapping fails; `UNKNOWN` is not an
  assertion of an activity category — it is the honest record of "source semantics
  insufficient to classify".

## 2. §Mapping — where the tool→activity mapping lives, and its iron laws

- The mapping rules **MUST** be stored as a **per-runtime data file**, at
  `argus/backend/normalizers/maps/<runtime>.toml` (example: `maps/hermes.toml`).
  The mapping rules **MUST NOT** enter the core schema or this file (ADR-0003 ruling 4:
  core does not collect runtime/methodology-specific data).
- In-file syntax: a `[tool]` section, key = the runtime-native tool name (verbatim
  string), value = a §Vocabulary category name:

  ```toml
  [tool]
  read_file = "READ"
  patch = "WRITE"
  terminal = "EXECUTE"
  ```

- **The UNKNOWN iron law: an unlisted tool is always `UNKNOWN` — MUST NOT classify by
  name similarity, guessing, or default rules.** Absence creates no values (iron law 2),
  stated here on the activity plane: what a never-seen tool is called does not matter;
  what matters is claiming what it did.
- The mapping input **MUST** use only facts already in the canonical event
  (`ToolCallPayload.name`); it **MUST NOT** add fields to CanonicalEvent for the sake
  of mapping.
- A mapping failure (missing file, illegal category value) is handled exactly like an
  unlisted tool: that event is recorded `UNKNOWN`, and the service **MUST NOT** break —
  classification is an enhancement, not a prerequisite.

## 3. §Index — activity_index entry shape

activity_index is a canonical derivative (reconstructible by replay from raw, same
positioning as storage-policy §3/§4); every row **MUST** carry exactly:

| Column | Semantics |
|---|---|
| `event_id` | the classified canonical event id (idempotency key, same source as reliability-spec §ID) |
| `category` | one of the ten categories (§Vocabulary) — this row's classification verdict |
| `activity` | the source activity name, kept verbatim (example: the matched tool name); **MUST NOT** be rewritten or dropped because of classification |
| `mapping_version` | the mapping-table version applied when this row was produced (§Version) |

- The dev_activity derivation (semantic-pipeline §Dev-Activity) **MUST** read only this
  index's `category` column, and MUST NOT re-scan event source text to re-guess.
- A repeated assignment for the same `event_id` **MUST** be handled by idempotent
  semantics (same content = duplicate, zero rewrite).

## 4. §Version — mapping_version string rules

- The value has the shape `<runtime>-v<N>` (example: `hermes-v1`); `N` increments when
  that runtime's mapping file content changes.
- Every activity_index row **MUST** record the `mapping_version` in effect — after a
  rebuild one can tell which rows came from an old table. A version bump **MUST** rebuild
  the index by replay; **MUST NOT** rewrite stored rows in place.
- A breaking change to the vocabulary itself (adding/dropping categories) establishes a
  new `v2` vocabulary version registered in this file — that is new-ADR territory
  (ADR-0004 ruling 4's coexistence-contract discipline).

## 5. Cross-reference points

| Document / location | Cites this file's section |
|---|---|
| `contracts/semantic-pipeline.md` §Dev-Activity | §Index (non-UNKNOWN determination), §Vocabulary (UNKNOWN semantics) |
| `argus/backend/normalizers/maps/hermes.toml` (v0.0.3 data file) | §Mapping |
| `argus/backend/normalizers/hermes.py` canonicalize (v0.0.3) | §Index, §Version |