# Argus Integration Contract (v0.0.2 Knife 2)

> Reference documents: `contracts/argus.openapi.yaml` (paths and all schema components),
> `contracts/storage-policy.md` (raw/canonical retention),
> `contracts/reliability-spec.md` (the SHOULD→MUST clauses for ID/idempotency/ordering/
> retry/buffer, finalized by Knife 4).
> This file governs "the Integrator side's duties" — the HTTP face itself is governed by
> openapi.yaml; when the two files conflict, `argus.openapi.yaml` is the single source
> of definition (Roy's single-file ruling); this file only adds assembly obligations,
> no fields.

## 1. Duty boundaries (thin capture, ROADMAP architecture principle 1)

The Integrator (a Plugin / Hook / Adapter installed in the Agent environment) has one
and only one duty:

```
capture (source-native events) → transform (into CanonicalEvent shape) → POST /ingest
```

- **No storage**: it does not land raw, does not maintain a canonical store, does not
  touch datasets — the Raw Store / Canonical Store all live on the Ingestion Layer
  (Backend) side.
- **No normalization**: it does not interpret methodology, does not add semantics, does
  not erase runtime fields; fields the source does not have stay **absent** (iron law
  2) — no fabricated default values.
- One integrator is responsible for exactly one runtime's native capture (the Hermes
  integrator, the Claude Code integrator...); cross-runtime confluence happens in the
  Backend, not on the client.

`event_id` is issued by the producer — for Live the integrator issues it, for Historical
Import the importer self-produces it (the normative path is in reliability-spec
§Assignment Matrix); ingestion back-filling an absent `event_id` is a **leniency
clause**, reserved only for senders genuinely unable to issue IDs — not the regular
path. Once generated it is lifetime-invariant (reliability-spec §ID). `seq` is assigned
by the normalizer when the event enters the canonical store; the integrator carries it
only when the source carries a sequence.

## 2. MUST consistency checklist

- The integrator **MUST** achieve idempotency by "resending with an unchanged
  `event_id`" (reliability-spec §Idempotency): retries never swap IDs;
  same ID + same content → `duplicate` (reported inside a 200, not an error); same ID +
  different content → `rejected` + `reason: "id-conflict"`, and the integrator **MUST**
  stop resending that event and record a dead-letter (infinite retry on id-conflict =
  bug).
- The integrator **MUST** read per-event success/failure only from
  `IngestResponse.results[]`, and **MUST NOT** treat `rejected` as a transport-layer
  failure (4xx/5xx are the transport failures; see the openapi `POST /ingest`
  description).
- When offline the integrator **MUST** enter an append-only offline buffer and drain per
  `contracts/reliability-spec.md` §Offline Buffer (order `occurred_at, event_id`);
  at-least-once × ingestion idempotency = exactly-once effect. Whether a buffer exists
  does not affect `GET /api/v1/instance` reachability.
- Retries **MUST** follow reliability-spec §Retry: exponential backoff base 1s, cap 60s,
  full jitter; 429/5xx/timeout must retry, 4xx (except 408/429) must not retry.
- Batch caps **MUST** be self-enforced client-side: one batch ≤500 events and ≤4 MB;
  over the cap the whole batch is turned away with 413 `batch-too-large` (whole-batch
  rejection, no partial write); it **MUST** be split and resent, and **MUST NOT**
  discard any event.
- Replay / historical import **MUST** go through the same `POST /ingest`, marking the
  batch-level source with `IngestRequest.origin = "historical_import"` — no bypass, no
  stuffing straight into the store; each batch gets one UUIDv7 `dataset_id` generated
  by the importer (storage-policy §2).
- For every canonical event the integrator produces, its `source.raw_ref` **MUST** be
  `raw://<dataset_id>/<event_id>` (the contract-ization of storage-policy §1;
  `tests/test_contracts.py` lints all canonical examples continuously).

## 3. Where the Datasource Registry lives

The Registry (Name / Endpoint / Connection type / Auth / Status) is the Datasource-driven
Dashboard's **local state**, **NOT** a backend endpoint; the backend only exposes
`GET /api/v1/instance` as the Registry's "test connection" endpoint.
One Dashboard may connect to multiple Argus Instances (local/LAN/remote); each
connection's liveness check follows that endpoint's response `api_version` and
`capabilities`.

This version pins `capabilities.live_stream` to `false`: SSE `/api/v1/stream` is
**NOT defined** in v0.0.2 (cursor-paginated reads of
`/api/v1/runs/{run_id}/events` are the only incremental read), and it flips to true
only when v0.0.3 enables it.

## 4. Known limitations (closing the two items left over from README §Still UNVERIFIED)

The two items below are carried over from v0.0.1.1; this version rules their ownership:
registered as **Hermes Normalizer known limitations, to be handled at the v0.0.3
reconciliation** — not contract gaps of this version:

1. **pending row-level check**: the assistant-branch pending determination currently
   looks only at **the current row**'s calls (`argus/runtimes/hermes.py:343`, migrated
   in from `sources.py` by v0.0.2 Knife 3) — after real transcripts show samples of
   mid-session dropped result rows, the Hermes Normalizer upgrade algorithm closes it.
2. **goal 500-character truncation**: the goal excerpt at `argus/runtimes/hermes.py:470`
   truncates at 500 characters (migrated in from `sources.py:468` by v0.0.2 Knife 3);
   a methodology marker past the 500th character escapes detection. The canonical side
   carries `WorkerSpawnedPayload.goal_excerpt`, and the truncation strategy is registered
   here in plain text; whether to change it to a schema-level truncation policy is for
   the Hermes Normalizer to decide at v0.0.3.

## 5. Cross-index

| Topic | Authoritative document |
|---|---|
| HTTP face (paths, request/response schema, error codes) | `contracts/argus.openapi.yaml` |
| raw/canonical retention, `raw_id`/`dataset_id` rules, status projection | `contracts/storage-policy.md` |
| ID/idempotency/ordering/retry/offline buffer | `contracts/reliability-spec.md` (Knife 4) |
| integrator duties, MUST checklist, known-limitation ownership | this file |