# Argus Storage Policy — Raw Store / Canonical Store (v0.0.2 Knife 1b)

> Reference documents: `contracts/argus.openapi.yaml` (CanonicalEvent, RawEvent),
> `argus/events.py` (materialized dataclass and `new_event_id()`).
> Retention clauses resolved at Kickoff 2026-11-30; changing this file requires Roy's
> confirmation.

## 1. Raw Event Store (append-only)

- **Append-only**: a raw row is never rewritten, never deleted after write (see §4
  retention).
- Row format == OpenAPI `components/schemas.RawEvent`:
  `raw_id / received_at / dataset_id / runtime / native_id / payload`.
- **`raw_id = "raw://" + dataset_id + "/" + event_id`**.
  The `event_id` here and the `event_id` of the corresponding canonical event are
  **the same UUID**: canonical ↔ raw pair one-to-one — this is the entire system's
  traceability lifeline (when debugging, `source.raw_ref` on the canonical side jumps
  straight to the raw original; on reparse, raw jumps straight back to rebuild
  canonical). The mandatory `source.raw_ref` is this rule's contract-ization (iron law
  3).
- `payload` is the source's verbatim bytes/JSON — **never rewritten, never abbreviated**;
  excerpts/truncation exist only on the canonical side.

## 2. dataset_id rules

| Source | dataset_id |
|---|---|
| Live (`IngestRequest.origin = "live"`) | constant `live` |
| Historical Import (`origin = "historical_import"`) | each import has **the importer generate one UUIDv7** (using `argus.events.new_event_id()`), shared by all raw rows of that batch |

One historical import batch = one dataset = one unit that can be independently
replayed/voided.

## 3. Canonical Store = a fully reconstructible derivative

The Canonical Store is a **derivative (derived)** of the Raw Store, not the source of
facts:

- **A parser/normalizer upgrade → replay the raw to get new canonical**, with no need
  for the source side to resend data. This is the entire reason raw must be kept
  "verbatim, complete".
- The idempotency/dedup basis at rebuild time: **the dedup index = `event_id` unique**.
  The same `event_id` arriving again: same content → `duplicate`; different content →
  `rejected` + `reason: "id-conflict"` (see `IngestResponse`).
- The canonical row format == `components/schemas.CanonicalEvent`, materialized by
  `argus/events.py`; the three iron laws (status closed vocabulary, absent fields
  create no values, `raw_ref` mandatory) are enforced in `CanonicalEvent.from_dict()`.

## 4. Retention

- **Raw: permanent**. It must never be reclaimed under any circumstance — it is the
  sole collateral of the right to rebuild.
- **Canonical: reclaimable, reconstructible**. Under storage pressure any dataset's
  canonical rows may be dropped, then rebuilt later by raw replay.

## 5. §Projection: canonical six-value status → trace.py four-value status

Review Focus 2. The canonical vocabulary (`EventStatus` / `argus.events.STATUSES`,
six values) projects onto `argus/trace.py`'s `Stage/Worker.status` (four values
`done|failed|running|unknown`) by the rules below, consistent with the current behavior
of `sources.py`'s `_mapping.status_map`:

| canonical | trace.py four-value |
|---|---|
| `done` | `done` |
| `failed` | `failed` |
| `interrupted` | `failed` |
| `timed_out` | `failed` |
| `running` | `running` |
| `unknown` | `unknown` |
| (unknown source value outside the vocabulary) | `unknown` (never lands as `done` — iron law 1) |

**v0.0.2 scope: this section only records, does not change `trace.py`**; the projection
logic is implemented by a later knife (the normalizer/server knife).