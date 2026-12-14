# Argus Reliability Spec — ID / Idempotency / Ordering / Retry / Offline Buffer (v0.0.2 Knife 4)

> Reference documents: `contracts/argus.openapi.yaml` (`event_id`, `seq`,
> `IngestRequest`/`IngestResponse`),
> `contracts/storage-policy.md` (`raw_id`/`dataset_id` rules),
> `contracts/integration-contract.md` (Integrator-side duties). This file is the
> **sole authority** for the reliability clauses — other files only cite this file's
> section anchors (§ID, §Idempotency, §Ordering, §Retry, §Offline Buffer,
> §Assignment Matrix) and establish no separate clauses.
> Implementation belongs to v0.0.3 (ROADMAP v3: this version is spec only, zero code);
> at that time this file is the acceptance baseline.

## 1. §ID — the event_id lifecycle

- `event_id` **MUST** be a UUIDv7, its layout governed by the
  `argus/events.py::new_event_id()` implementation, quoted verbatim:
  "stdlib UUIDv7 (RFC 9562 layout: 48-bit unix_ts_ms | 4-bit ver=7 | 12-bit rand_a |
  2-bit var=10 | 62-bit rand_b), uuid6-style assembly"; rand_a carries a per-process
  sub-sequence, so same-millisecond bursts still keep lexicographic monotonicity.
  Reason: the dedup index and the buffer drain order both depend on the id's
  time-sortability.
- `event_id` **MUST** be generated once by the producer (see §Assignment Matrix) and
  be lifetime-invariant — across retries, across offline-buffer residence, across
  split resends, the same event always carries the same id.
- Retries **MUST NOT** swap IDs. Swapping an ID equals storing the same fact as two
  new events; the very premise of the idempotency key's (§Idempotency) existence is
  this clause.

## 2. §Idempotency — dedup happens in the Raw Store

- The Raw Store **MUST** maintain a unique index on `event_id` (storage-policy §3).
  Reason: transport-layer at-least-once (§Offline Buffer) is unavoidable; the only
  honest home for "duplicate arrival" is the idempotency key, not pretending it cannot
  happen.
- A duplicate delivery (same id, same content) **MUST** be reported as
  `disposition: "duplicate"` inside the 200's `IngestResponse.results[]` — not an
  error; canonical MUST NOT be rewritten because of it.
- Same id, different content **MUST** be reported `rejected` +
  `reason: "id-conflict"`, and the already-stored canonical event **MUST NOT** change
  (first-arrival-is-fact); the integrator **MUST** stop resending that event and
  record a dead-letter (§Retry). Infinite resending of id-conflict is a bug, not a
  policy.

## 3. §Ordering — seq and the gap-honesty clause

- The sort key is `(run_id, seq)`; within one run `seq` (integer ≥ 0) **MUST** be
  monotonic and unique — it is the sole sort basis for the deterministic replay read
  (`GET /api/v1/runs/{run_id}/events` in ascending seq order).
- `seq` **MUST** be assigned by the Normalizer when the event enters the canonical
  store; the integrator carries seq only when the source carries its own sequence.
  When the source is unordered, assignment follows `occurred_at`, with `event_id`
  lexicographic order as the tiebreaker (kickoff iron law quoted verbatim: "when the
  source is unordered, the Normalizer designates by occurred_at+event_id").
- Out-of-order arrival **MUST** be tolerated: write order does not constrain read
  order; the projection side always reads by `seq`.
- A `seq` jump (a hole) **MUST** be explicitly marked as a gap by the projection;
  **MUST NOT** fabricate fake events to fill the hole — fabricating an event is a
  disguised violation of iron law 2 (absent fields create no values); an honest hole
  beats a fake completeness.

## 4. §Retry — backoff and dead-letter

- The integrator's retries **MUST** use exponential backoff: base 1s, cap 60s, full
  jitter; **MUST** retry infinitely (under the buffer-drain semantics, an event dies
  only through dead-letter, never by attempts exhaustion).
  Reason: jitter prevents a large batch of integrators from recovering simultaneously
  and synchronizing into a stampede on the backend.
- 429, 5xx, timeout **MUST** retry; the remaining 4xx (except 408/429) **MUST NOT**
  retry — the 4xx semantics are "resending the same content necessarily meets the same
  fate"; they **MUST** enter the dead-letter record for human handling.
- Over the batch cap (413 `batch-too-large`, ≤500 events / ≤4 MB,
  integration-contract §2) **MUST** be split and resent; **MUST NOT** discard any
  event.

## 5. §Offline Buffer — the sender's self-rescue when disconnected

- When it cannot reach the backend the integrator **MUST** write to a local
  append-only buffer (the path is self-managed by the integrator; the backend
  **MUST NOT** know of its existence). Reason: "disconnection loses no data" is a
  sender duty (ROADMAP principle 5), not a backend storage responsibility.
- The drain order **MUST** be `occurred_at, event_id` (ascending) — consistent with
  §Ordering's tiebreaker rule, guaranteeing the offline back-filled timeline matches
  what online onlookers saw.
- The effect **MUST** be understood as "at-least-once (buffer + §Retry) × ingestion
  idempotency (§Idempotency) = exactly-once": the two layers each guard half; neither
  layer **MUST NOT** assume the other covers for it.
- Whether a buffer exists **MUST NOT** affect `GET /api/v1/instance` reachability: the
  liveness check measures the backend's own health, not the sender's queue depth.

## 6. §Assignment Matrix — who produces what on each of the two paths

| Path | `event_id` | `seq` | `dataset_id` | `raw_id` |
|---|---|---|---|---|
| Live (`origin: "live"`) | the integrator (producer side) issues with `new_event_id()` | assigned by the Normalizer at store-insert (§Ordering) | constant `live` (storage-policy §2) | derived by ingestion: `raw://live/<event_id>` |
| Historical Import (`origin: "historical_import"`) | **importer-generated** (one UUIDv7 per event) | assigned by the Normalizer at store-insert (§Ordering) | **importer generates one UUIDv7 per import** (storage-policy §2) | derived by ingestion: `raw://<dataset_id>/<event_id>` |

- The importer **MUST** self-produce `event_id` (the matrix row governs); ingestion-side
  back-filling (the leniency path in the openapi `POST /ingest` description) is
  reserved only for senders genuinely unable to issue IDs — this is a **leniency
  clause, not the regular path**; once an id drifts from its moment of generation,
  §ID's time-sortability is void.
- The **rules and derivation** of the `dataset_id` and `raw_id` columns **MUST** be
  finalized by the ingestion side: canonical ↔ raw pair one-to-one by **the same
  UUID** (storage-policy §1, the traceability lifeline); `raw_id` is always derived by
  ingestion per `raw://<dataset_id>/<event_id>`; the **value** of `dataset_id` is
  produced by the importer per the syntax defined in storage-policy §2 (one UUIDv7 per
  import) — "finalized by the ingestion side" refers to the syntax and derivation
  rules, not the value itself. The sender **MUST NOT** invent its own syntax, nor
  **MUST NOT** carry these two fields directly in the request.
- **status completeness (Task 2 review closed, binding all payloads and projections
  that carry status)**: a canonical event output by the Normalizer, its
  `RunStatusPayload` / `WorkerStatusPayload` **MUST** always carry the `status` field
  — when evidence is missing it **MUST** output `unknown`, **MUST NOT** omit the
  field, **MUST NOT** default to `done` (the projection-side statement of iron law 1:
  an absent status field is worse than `unknown`, because it invites downstream to
  fabricate default values).

### Verification basis (README "§ Still UNVERIFIED — closed in v0.0.2" and the Deferred
to v0.0.3 clauses after it)

- **The Live row is contract-only**: the live path has no implementation in this
  version (`CanonicalEventNormalizer`'s live implementation is v0.0.3; SSE is
  undefined, `capabilities.live_stream` is pinned false); the matrix's live issuance
  division has no real execution to back it up yet.
- **The Historical row is the only direction that has run on real data**: v0.0.1's
  Hermes reader reads state.db directly — a bypass read, not through /ingest —
  "importer generates event_id + dataset_id" is a design lookahead for the v0.0.3
  importer, not a description of the current state.
- The status vocabulary's `failed` / `interrupted` / `timed_out` have never appeared in
  real data (README item 1); this file's status-completeness clause (§Assignment
  Matrix last item) defends against that gap, to be accepted at the v0.0.3
  reconciliation against real transcripts.
- The pending row-level check and goal 500-character truncation (README items 2/3) are
  Hermes Normalizer known limitations, owned by integration-contract §4; no separate
  clause is established here.

## 7. Cross-reference points

| openapi / md location | Cites this file's section |
|---|---|
| `POST /ingest` 400 description | §ID (event_id structure mandatory ruling) + integration-contract §1 |
| `POST /ingest` 500 description | §Retry |
| `CanonicalEvent.event_id` description | §ID |
| `CanonicalEvent.seq` description | §Ordering |
| `RunStatusPayload` / `WorkerStatusPayload` description | §Assignment Matrix (status completeness) |
| integration-contract §2 MUST checklist | §Idempotency, §Retry, §Offline Buffer |