"""The one ingestion door — POST /ingest semantics made callable
(v0.0.3 blade 4/8, Task 5).

Ruling R-G (no bypass): BOTH entry points run through ``ingest_events`` —
the HTTP route (argus/backend/app.py) and the historical importer's write
door (argus/backend/importer.py, whose ``door=None`` default calls this
function directly, CLI path included). Idempotency dispositions for the same
canonical events are therefore byte-identical via either door;
tests/test_backend_api.py pins that equality. The per-event write sequence
is: raw twin first (receipt is permanent, storage-policy §1/§4), canonical
put (§3 honest idempotency), then the ruling R-J post-write hooks —
activity_index assignment (hermes tool_call/tool_result, maps/hermes.toml,
mapping_version from the toml else 'hermes-v1'), SSE publish of the
StreamEvent per ACCEPTED canonical event after its write (R-K, bus-gated),
and ``scan_run`` per batch-touched run — the scan rides EVERY door, bus or
not: a run imported through any door has its interpretation record at
latest the moment ingest_events returns (pre-review correction; ADR-0002 —
identification is deterministic, not deferred; v0.0.3 acceptance: imported
runs render with their methodology badge). Only SSE publish requires a bus.

Ruling R-H — dataset identity: ``dataset_id`` is read from each event's
``source.raw_ref`` grammar (``raw://<dataset_id>/<event_id>``), never from a
wire field. ``origin=live`` forces/validates dataset ``live``; a batch whose
events name MORE than one dataset is a 400 invalid-request — whole batch,
zero writes (one batch = one dataset, storage-policy §2).

Ruling R-I — refusals are transport-level, never per-event: more than 500
events OR a wire body serializing over 4 MB is 413 batch-too-large (zero
writes); schema-invalid content (``CanonicalEvent.from_dict`` iron laws +
the UUIDv7 event_id pattern + the origin enum) is 400 invalid-request (zero
writes). event_id absent on the wire is the documented leniency
(integration-contract §1 / reliability-spec §ID): the id is taken from the
raw_ref's last segment when that is a valid UUIDv7 (keeping the §1 pairing),
else freshly minted — either way results[].event_id reports it. Per-event
accepted/duplicate/rejected outcomes live inside the 200 IngestResponse
(kickoff knife-2 pin).

HTTP vs door extensions: a batch dict may carry the PRIVATE keys
``_raw_twins`` (list of ``{"ref": raw_id, "raw": RawEvent-dict}`` — the
importer's verbatim source rows; the event's raw_ref must name one) and
``_declared`` (the declared map the caller wants scan_run to use). They
never travel on the wire; when absent, each event's raw twin is the
received event JSON itself. The 4 MB body cap is a wire transport check
computed over the public {events, origin} serialization.

## Re-import policy

Out-of-order backfill: the importer renumbers ``seq`` per run over ALL
events of the (re-)imported batch (ruling R4 recomputes 0..n-1), so a
re-import under a DIFFERENT dataset_id whose events replay onto occupied
``(run_id, seq)`` slots is refused honestly, event by event, as
``rejected`` / ``seq-conflict`` (same-id different-content stays
``id-conflict``) — first arrival is the fact and stored rows are never
mutated (storage-policy §3). A re-import under the SAME dataset_id replays
through the import_manifest ids and lands all-duplicate with zero rewrite.
Task 8 carries this paragraph in the README.

declared.toml honesty (Task 4 review): reading a CORRUPT
``$ARGUS_DATA/declared.toml`` logs exactly one ``logging.warning`` per load
and treats the channel as empty — never raises (§Declared: enhancement,
never a precondition).
"""
import json
import logging
import os
import re
import tomllib
from datetime import datetime, timezone
from pathlib import Path

from ..events import CanonicalEvent, new_event_id
from .interpretation import load_declared, scan_run
from .normalizers.hermes import (MAPPING_VERSION, MAPS_DIR, canonicalize,
                                 load_tool_map)
from .sse import EventBus
from .storage import Store, json_bytes_default

__all__ = ["ingest_events", "declared_with_warning", "MAX_EVENTS",
           "MAX_BODY_BYTES", "UUID7_RE"]

#: openapi IngestRequest caps (components + /ingest 413 description).
MAX_EVENTS = 500
MAX_BODY_BYTES = 4 * 1024 * 1024

#: openapi CanonicalEvent.event_id pattern (single literal, RFC 9562 v7).
UUID7_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")

_ORIGINS = ("live", "historical_import")

_logger = logging.getLogger("argus.backend.ingest")

# maps/hermes.toml [tool] tables are pure data; one process-wide read is
# enough (mapping_version rides along, activity-taxonomy §Version).
_TOOL_MAP_CACHE: dict[str, tuple[dict[str, str], str]] = {}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _envelope(code: str, message: str, details: dict | None = None) -> dict:
    err = {"code": code, "message": message}
    if details:
        err["details"] = details
    return {"error": err}


def declared_with_warning(path: Path | None = None) -> dict[str, str]:
    """load_declared with the Task-4-review honesty: a CORRUPT file earns one
    logging.warning per load, then counts as no declarations. A missing file
    is silent (§Declared). This function never raises."""
    if path is None:
        path = Path(os.environ.get("ARGUS_DATA", "./argus-data")) / "declared.toml"
    try:
        if path.is_file():
            with path.open("rb") as fh:
                tomllib.load(fh)
    except tomllib.TOMLDecodeError:
        _logger.warning("declared.toml at %s is corrupt — treating it as no "
                        "declarations (semantic-pipeline §Declared)", path)
    except OSError:
        pass  # unreadable == absent for the optional channel; load_declared restates
    return load_declared(path)


def _tool_map_and_version(runtime: str = "hermes") -> tuple[dict[str, str], str]:
    if runtime not in _TOOL_MAP_CACHE:
        version = MAPPING_VERSION
        try:
            with (Path(MAPS_DIR) / f"{runtime}.toml").open("rb") as fh:
                data = tomllib.load(fh)
            if isinstance(data.get("mapping_version"), str):
                version = data["mapping_version"]
        except (OSError, tomllib.TOMLDecodeError):
            pass
        # load_tool_map applies the §Mapping closed-vocabulary filter
        _TOOL_MAP_CACHE[runtime] = (load_tool_map(runtime), version)
    return _TOOL_MAP_CACHE[runtime]


def _dataset_of(raw_ref: str) -> str:
    return raw_ref[len("raw://"):].rsplit("/", 1)[0]


def _assign_activity(store: Store, ev: dict) -> None:
    """Ruling R-J: activity_index rows for hermes tool_call/tool_result
    events (category from maps/hermes.toml; unlisted tool => UNKNOWN, the
    §Mapping iron rule). Classification is enhancement, never a precondition:
    a conflicted re-append is logged and swallowed, the ingest stands."""
    if ev["source"]["runtime"] != "hermes" or ev["kind"] not in ("tool_call", "tool_result"):
        return
    name = ev["payload"].get("name")
    if not isinstance(name, str):
        return  # §Index: activity is the source tool name verbatim — absent
    #        stays absent (iron law 2); no name, no row, no guessing.
    table, version = _tool_map_and_version("hermes")
    category = table.get(name, "UNKNOWN")
    try:
        store.put_activity(ev["event_id"], category, name, version)
    except ValueError as exc:  # id-conflict on re-mapping — honest, non-fatal
        _logger.warning("activity_index refused for %s: %s", ev["event_id"], exc)


def ingest_events(store: Store, batch: dict, *, bus: EventBus | None = None,
                  declared: dict[str, str] | None = None) -> tuple[int, dict]:
    """Process one IngestRequest batch; returns (http_status, response_body).
    Body may carry the private door keys ``_raw_twins`` / ``_declared``
    (module docstring). Zero writes whenever the status is 400/413."""
    if not isinstance(batch, dict):
        return 400, _envelope("invalid-request", "body must be a JSON object")
    twins_raw = batch.get("_raw_twins")
    batch_declared = batch.get("_declared")
    events = batch.get("events")
    origin = batch.get("origin")

    # ---------------------------------------------------------- transport
    # R-DUAL-4MB face 2 (audit C): the CANONICAL-SERIALIZATION cap — every
    # door (importer paths included, which never see a wire body) is
    # governed here. The wire face is app.py's len(body_bytes) check before
    # JSON parse (parse-layer DoS guard); the two are distinct duties, not
    # a duplicate. 'exceeds' semantics: exactly-at-cap passes on both faces.
    wire = {"events": events, "origin": origin}
    if len(json.dumps(wire, separators=(",", ":"),
                      default=json_bytes_default).encode("utf-8")) > MAX_BODY_BYTES:
        return 413, _envelope("batch-too-large",
                              "wire body exceeds the 4 MB batch cap — split and resend")
    if not isinstance(origin, str) or origin not in _ORIGINS:
        return 400, _envelope("invalid-request",
                              'origin must be "live" or "historical_import" '
                              "(openapi IngestRequest; no side channel)")
    if not isinstance(events, list) or not events:
        if not twins_raw:  # door path may carry pure raw receipts (0-event rows)
            return 400, _envelope("invalid-request",
                                  "events must be a non-empty array (minItems 1)")
        events = []
    if len(events) > MAX_EVENTS:
        return 413, _envelope("batch-too-large",
                              f"batch carries {len(events)} events; the cap is "
                              f"{MAX_EVENTS} — split and resend")

    # ---------------------------------------------------- validate whole batch
    twins_by_ref = {t["ref"]: t["raw"] for t in (twins_raw or [])}
    prepared: list[tuple[int, dict]] = []
    problems: list[str] = []
    datasets: set[str] = set()
    for i, ev in enumerate(events):
        if not isinstance(ev, dict):
            problems.append(f"events[{i}]: must be an object")
            continue
        ev = dict(ev)  # never mutate the caller's batch
        eid = ev.get("event_id")
        if eid is None:
            # Leniency FIRST (integration-contract §1): from_dict requires
            # event_id, so the id is resolved before schema validation —
            # from the raw_ref twin uuid when it is a valid UUIDv7 (keeping
            # the §1 pairing), else freshly minted.
            src = ev.get("source")
            ref0 = src.get("raw_ref") if isinstance(src, dict) else None
            last0 = (ref0[len("raw://"):].rsplit("/", 1)[-1]
                     if isinstance(ref0, str) and ref0.startswith("raw://")
                     else None)
            ev["event_id"] = (last0 if isinstance(last0, str)
                              and UUID7_RE.match(last0) else new_event_id())
        elif not isinstance(eid, str) or not UUID7_RE.match(eid):
            problems.append(f"events[{i}]: event_id {eid!r} is not a UUIDv7")
            continue
        try:
            CanonicalEvent.from_dict(ev)  # iron laws incl. raw_ref '^raw://'
        except ValueError as exc:
            problems.append(f"events[{i}]: {exc}")
            continue
        ref = ev["source"]["raw_ref"]
        tail = ref[len("raw://"):]
        if "/" not in tail or not tail.rsplit("/", 1)[0] or not tail.rsplit("/", 1)[-1]:
            problems.append(f"events[{i}]: raw_ref {ref!r} does not match "
                            "raw://<dataset_id>/<event_id> (storage-policy §1)")
            continue
        datasets.add(_dataset_of(ref))
        prepared.append((i, ev))
    if problems:
        return 400, _envelope("invalid-request",
                              "batch is schema-invalid; nothing was stored",
                              {"errors": problems[:10], "count": len(problems)})
    if len(datasets) > 1:
        return 400, _envelope("invalid-request",
                              "mixed datasets in one batch — one batch is one "
                              "dataset (storage-policy §2, ruling R-H)",
                              {"datasets": sorted(datasets)})
    if origin == "live" and datasets and datasets != {"live"}:
        return 400, _envelope("invalid-request",
                              "origin=live requires every raw_ref to name the "
                              "'live' dataset (storage-policy §2, ruling R-H)")

    # ---------------------------------------------------------------- write
    results: list[dict] = []
    touched: set[str] = set()
    referenced: set[str] = set()
    for i, ev in prepared:
        ref = ev["source"]["raw_ref"]
        referenced.add(ref)
        raw = twins_by_ref.get(ref)            # fan-out rows share one twin
        if raw is None:                        # HTTP path: the received event
            raw = {"raw_id": ref,                   # is its own raw twin
                   "received_at": _utc_now_iso(),
                   "dataset_id": _dataset_of(ref),
                   "runtime": ev["source"]["runtime"],
                   "native_id": ev["source"]["native_id"],
                   "payload": ev}
        store.write_raw(raw)                   # canonical pairs by same uuid (§1)
        disposition, reason = store.put_canonical(ev)
        res: dict = {"index": i, "event_id": ev["event_id"],
                     "disposition": disposition}
        if reason:
            res["reason"] = reason
        results.append(res)
        if disposition == "accepted":
            _assign_activity(store, ev)        # R-J hook (always: pure data)
            touched.add(ev["trace"]["run_id"])
            if bus is not None:                # R-K: publish AFTER the write
                bus.publish({"event_id": ev["event_id"],
                             "run_id": ev["trace"]["run_id"],
                             "seq": ev["seq"], "kind": ev["kind"]})
    for ref in sorted(set(twins_by_ref) - referenced):   # zero-event receipts
        store.write_raw(twins_by_ref[ref])               # (system rows etc.)
    if touched:
        # R-J scan hook on EVERY door (pre-review correction): every
        # batch-touched run has its latest interpretation the moment
        # ingest_events returns — identification is deterministic, not
        # deferred (ADR-0002; v0.0.3 acceptance: imported runs render with
        # their methodology badge). Run-packed importer batches => once
        # per run; a duplicate-only replay leaves `touched` empty and
        # appends nothing. SSE publish (in the write loop) stays the ONLY
        # bus-gated hook — a stream needs a bus, a judgment needs only
        # the store.
        use_declared = declared if declared is not None else (
            batch_declared if batch_declared is not None
            else declared_with_warning())
        for run_id in sorted(touched):         # deterministic scan order
            scan_run(store, run_id, use_declared)
    return 200, {"results": results}
