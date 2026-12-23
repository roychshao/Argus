"""The one ingestion door — POST /ingest semantics made callable
(v0.0.3 blade 4/8, Task 5).

Ruling R-G (no bypass): the HTTP route (argus/backend/app.py) is THE door —
``ingest_events`` carries every write. (12/12 full-cut: the historical importer
is CUT — no second door exists.) Idempotency dispositions for the same
canonical events are byte-identical via the one door. The per-event write
sequence is: raw twin first (receipt is permanent, storage-policy §1/§4),
canonical put (§3 honest idempotency), then the R-K post-write hook — SSE
publish of the StreamEvent per ACCEPTED canonical event after its write
(bus-gated). The R-J hooks (activity_index assignment + the interpretation
scan_run) are CUT with the registry/interpretation modules — no
identification and no activity vocabulary ride the ingest door anymore.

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

HTTP vs door extensions: a batch dict may carry the PRIVATE key
``_raw_twins`` (list of ``{"ref": raw_id, "raw": RawEvent-dict}`` — the
caller's verbatim source rows; the event's raw_ref must name one). It
never travels on the wire; when absent, each event's raw twin is the
received event JSON itself. The 4 MB body cap is a wire transport check
computed over the public {events, origin} serialization.

## Re-import policy

Out-of-order backfill: a re-import under a DIFFERENT dataset_id whose
events replay onto occupied ``(run_id, seq)`` slots is refused honestly,
event by event, as ``rejected`` / ``seq-conflict`` (same-id different-
content stays ``id-conflict``) — first arrival is the fact and stored
rows are never mutated (storage-policy §3). A re-import under the SAME
dataset_id replays through the import_manifest ids and lands all-
duplicate with zero rewrite.

"""
import json
import re
from datetime import datetime, timezone

from ..events import CanonicalEvent, new_event_id
from .sse import EventBus
from .storage import Store, json_bytes_default

__all__ = ["ingest_events", "MAX_EVENTS", "MAX_BODY_BYTES", "UUID7_RE"]

#: openapi IngestRequest caps (components + /ingest 413 description).
MAX_EVENTS = 500
MAX_BODY_BYTES = 4 * 1024 * 1024

#: openapi CanonicalEvent.event_id pattern (single literal, RFC 9562 v7).
UUID7_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")

_ORIGINS = ("live", "historical_import")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _envelope(code: str, message: str, details: dict | None = None) -> dict:
    err = {"code": code, "message": message}
    if details:
        err["details"] = details
    return {"error": err}


def _dataset_of(raw_ref: str) -> str:
    return raw_ref[len("raw://"):].rsplit("/", 1)[0]


def ingest_events(store: Store, batch: dict, *,
                  bus: EventBus | None = None) -> tuple[int, dict]:
    """Process one IngestRequest batch; returns (http_status, response_body).
    Body may carry the private door key ``_raw_twins`` (module docstring).
    Zero writes whenever the status is 400/413."""
    if not isinstance(batch, dict):
        return 400, _envelope("invalid-request", "body must be a JSON object")
    twins_raw = batch.get("_raw_twins")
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

    # ------------------------------------------------- artifact declarations
    # Task 6 (live arm): the ONE additive optional request key — the
    # observation layer's claims {event_id, path}, extracted collector-
    # side from FULL hook args (the client agent pays zero load; the
    # canonical events are untouched — the key rides request-side only,
    # byte-identical). DOOR STRICTNESS: every event_id MUST exist in
    # this batch (post-leniency, the resolved ids above) or ALREADY be
    # stored — else 400 invalid-request for the WHOLE batch, zero
    # writes. run_id comes FROM the event (batch or storage), never the
    # wire; the path is VERBATIM (no normalization).
    decls_raw = batch.get("artifact_declarations")
    decls: list[tuple[str, str, str]] = []  # (event_id, run_id, path)
    if decls_raw is not None:
        if not isinstance(decls_raw, list):
            return 400, _envelope("invalid-request",
                                  "artifact_declarations must be an array "
                                  "of {event_id, path} objects")
        batch_ids = {ev["event_id"] for _, ev in prepared}
        dprobs: list[str] = []
        for i, d in enumerate(decls_raw):
            if not isinstance(d, dict):
                dprobs.append(f"artifact_declarations[{i}]: must be an object")
                continue
            eid, path = d.get("event_id"), d.get("path")
            if not isinstance(eid, str) or not eid:
                dprobs.append(f"artifact_declarations[{i}]: event_id must be "
                              "a non-empty string")
                continue
            if not isinstance(path, str) or not path:
                dprobs.append(f"artifact_declarations[{i}]: path must be a "
                              "non-empty string (verbatim — no "
                              "normalization)")
                continue
            if eid in batch_ids:
                run_id = next(ev["trace"]["run_id"]
                              for _, ev in prepared
                              if ev["event_id"] == eid)
            else:
                stored = store.get_canonical(eid)
                if stored is None:
                    dprobs.append(
                        f"artifact_declarations[{i}]: event_id {eid!r} "
                        "exists neither in this batch nor in storage "
                        "(door strictness — the claim must name a real "
                        "event)")
                    continue
                run_id = stored["trace"]["run_id"]
            decls.append((eid, run_id, path))
        if dprobs:
            return 400, _envelope(
                "invalid-request",
                "artifact_declarations invalid; nothing was stored",
                {"errors": dprobs[:10], "count": len(dprobs)})

    # ------------------------------------------------- artifact observations
    # v0.0.19 Task 3 (wire door): the SECOND additive optional request
    # key — the capture layer's disk-read facts {event_id, path,
    # pre_existed, exists, is_text, truncated} + the OPTIONAL
    # original/final content sides. FAIL-CLOSED, the SAME discipline
    # as the declarations above: a bad item (non-list, non-dict,
    # missing/invalid event_id or path, non-boolean flag, non-string
    # content side, or an event_id that exists neither in this batch
    # nor in storage) refuses the WHOLE batch — 400 invalid-request,
    # zero writes. run_id comes FROM the event (batch or storage),
    # never the wire; the path is VERBATIM. The four flags pass to
    # the store AS-IS (the 0/1 int read-back is the honest stored
    # form — no coercion, reviewer M3). Content sides ride ONLY when
    # present (absence law — never a placeholder, never a None).
    obs_raw = batch.get("artifact_observations")
    obs_items: list[dict] = []  # resolved items (run_id attached)
    if obs_raw is not None:
        if not isinstance(obs_raw, list):
            return 400, _envelope("invalid-request",
                                  "artifact_observations must be an array "
                                  "of observation objects")
        obs_batch_ids = {ev["event_id"] for _, ev in prepared}
        oprobs: list[str] = []
        for i, o in enumerate(obs_raw):
            if not isinstance(o, dict):
                oprobs.append(f"artifact_observations[{i}]: must be an "
                              "object")
                continue
            eid, path = o.get("event_id"), o.get("path")
            if not isinstance(eid, str) or not eid:
                oprobs.append(f"artifact_observations[{i}]: event_id must "
                              "be a non-empty string")
                continue
            if not isinstance(path, str) or not path:
                oprobs.append(f"artifact_observations[{i}]: path must be a "
                              "non-empty string (verbatim — no "
                              "normalization)")
                continue
            bad = False
            for f in ("pre_existed", "exists", "is_text", "truncated"):
                if not isinstance(o.get(f), bool):
                    oprobs.append(f"artifact_observations[{i}]: {f} must "
                                  "be a boolean (openapi IngestRequest)")
                    bad = True
            for side in ("original", "final"):
                if side in o and not isinstance(o[side], str):
                    oprobs.append(f"artifact_observations[{i}]: {side} "
                                  "must be a string when present "
                                  "(absence law — no placeholder)")
                    bad = True
            if bad:
                continue
            if eid in obs_batch_ids:
                run_id = next(ev["trace"]["run_id"]
                              for _, ev in prepared
                              if ev["event_id"] == eid)
            else:
                stored = store.get_canonical(eid)
                if stored is None:
                    oprobs.append(
                        f"artifact_observations[{i}]: event_id {eid!r} "
                        "exists neither in this batch nor in storage "
                        "(door strictness — the observation must name "
                        "a real event)")
                    continue
                run_id = stored["trace"]["run_id"]
            item = {"event_id": eid, "run_id": run_id, "path": path}
            for f in ("pre_existed", "exists", "is_text", "truncated"):
                item[f] = o[f]
            for side in ("original", "final"):
                if side in o:
                    item[side] = o[side]
            obs_items.append(item)
        if oprobs:
            return 400, _envelope(
                "invalid-request",
                "artifact_observations invalid; nothing was stored",
                {"errors": oprobs[:10], "count": len(oprobs)})

    # ---------------------------------------------------------------- write
    results: list[dict] = []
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
            if bus is not None:                # R-K: publish AFTER the write
                bus.publish({"event_id": ev["event_id"],
                             "run_id": ev["trace"]["run_id"],
                             "seq": ev["seq"], "kind": ev["kind"]})
            # T3 (run-carries-a-profile): the binding is recorded ONLY for
            # an ACCEPTED profile_bound — the accepted branch guarantees the
            # run has a canonical event (Task 2's caller-side invariant);
            # rejected/duplicate events never write a binding row. A payload
            # MISSING profile_id (contract-violating; the door's from_dict
            # leniency admits it) records NOTHING — presence guard, iron
            # law: absence means the source never said, never fabricate.
            if ev["kind"] == "profile_bound":
                pid = ev["payload"].get("profile_id")
                if pid is not None:
                    # Task 4 (route by worker presence): a profile_bound
                    # carrying trace.worker_id binds that WORKER to an inner
                    # profile; WITHOUT it, it binds the run (the demo corpus
                    # path is unchanged — root events carry no worker_id).
                    wid = ev["trace"].get("worker_id")
                    if wid is not None:
                        store.record_worker_binding(wid, pid)
                    else:
                        store.record_profile_binding(ev["trace"]["run_id"], pid)
    # Task 6: the observation-layer declarations — stored AFTER the
    # canonical events (the claim references an event that now exists),
    # via Task 2's INSERT OR IGNORE helper (idempotent by construction).
    # The canonical events above are untouched: byte-identical with or
    # without the key.
    for eid, run_id, path in decls:
        store.add_artifact_decl(eid, run_id, path)
    # v0.0.19 Task 3 (wire door): the capture observations — stored
    # AFTER the canonical events (the observation names an event that
    # now exists), through Task 4's INSERT OR IGNORE helpers
    # (idempotent by construction). The four flags pass AS-IS (the 0/1
    # int read-back is the honest stored form — no coercion); the
    # content sides ride ONLY when captured (absence law). The
    # canonical events above are untouched: byte-identical with or
    # without the key.
    for item in obs_items:
        store.add_artifact_obs(item)
        for side in ("original", "final"):
            if side in item:
                store.add_artifact_content(item["event_id"], item["path"],
                                           side, item[side])
    for ref in sorted(set(twins_by_ref) - referenced):   # zero-event receipts
        store.write_raw(twins_by_ref[ref])               # (system rows etc.)
    return 200, {"results": results}
