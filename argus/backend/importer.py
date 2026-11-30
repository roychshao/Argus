"""Hermes historical importer — state.db -> Raw Store -> Canonical Store
(v0.0.3 blade 2/8, Task 3).

Pipeline (storage-policy §1/§3, design spec 'Historical'): every state.db
row becomes one RawEvent (payload verbatim, permanent), the normalizer
derives 0..n canonical events per row, and BOTH planes are written through
the blade-4 single ingestion door ``argus.backend.ingest.ingest_events`` —
ruling R-G: POST /ingest and this importer share ONE implementation (no
bypass), so dispositions are byte-identical via either entry point. App
wiring passes a door closing over its EventBus (live SSE on import); the
CLI path calls the default door, which hits ingest_events directly.

## Re-import policy

Out-of-order backfill re-imports renumber seq (ruling R4 recomputes
0..n-1 per run over the batch's events); collisions surface honestly as
per-event id-conflict / seq-conflict refusals — first arrival is the fact
and stored rows are never mutated. Same-dataset re-import replays through
import_manifest ids and lands all-duplicate with zero rewrite. The README
sentence is carried by Task 8; the canonical text lives in
``argus/backend/ingest.py`` under the same heading.

Ruling R1 — id determinism across re-imports:
``argus.backend.storage.import_manifest`` maps
``(dataset_id, native_key) -> event_id`` (append-only, ordered), where
``native_key = '<native_type>:<native_id>'`` of the raw row. First import of
a dataset mints UUIDv7s and records them; re-import with the SAME
dataset_id reuses the recorded ids, so every event lands ``duplicate``
(Review Focus 3, zero rewrite). A DIFFERENT dataset_id mints fresh ids —
raw rows are always accepted under their own dataset; canonical rows share
the (run_id, seq) uniqueness space, so re-importing the same HOME under a
second dataset refuses its canonical plane with honest 'seq-conflict'
rejections instead of corrupting the first projection.

Ruling R4 — seq: assigned here per run_id over ALL of the run's events,
sorted by (occurred_at, native row order, position within the row), values
0..n-1 — a deterministic replay read contract: same source rows + same
dataset_id => byte-identical canonical store.

``derive_all(store)`` is the RF3 replay equation made callable: rebuild the
canonical dicts from the raw store + import_manifest alone (no source home,
no HTTP) — used by tests to assert derive_all(raw) == canonical.

The ``declared`` parameter is accepted for signature stability with
Task 4/5: the declared channel belongs to the interpretation layer
(contracts/semantic-pipeline.md §Declared) — this blade writes no
interpretation rows, so it is intentionally unused (iron law: no
side effects invented). ``python -m argus.backend.importer <hermes-home>``
CLI below.
"""
import argparse
import json
import os
import sqlite3
from pathlib import Path
from typing import Iterator

from ..events import new_event_id
from ..runtimes import hermes as rh
from .ingest import MAX_EVENTS, ingest_events
from .normalizers.hermes import native_type_of, sessions_to_raw_events
from .storage import Store, json_bytes_default

__all__ = ["import_home", "derive_all", "main"]

#: door-chunk caps: stay strictly under the wire caps of ruling R-I so an
#: import never 413s on packaging alone (a single >3.4 MB event is the
#: honest pathological exception and refuses as a batch, zero writes).
CHUNK_MAX_EVENTS = MAX_EVENTS
CHUNK_MAX_BYTES = 3_500_000


def _native_key(raw: dict) -> str:
    return f"{native_type_of(raw['payload'])}:{raw['native_id']}"


def _row_order(raw: dict) -> tuple:
    """R4 tiebreak 'native row order': sessions rows rank before message
    rows; within a table, by row id (session id string / message id float)."""
    payload = raw["payload"]
    if native_type_of(payload) == "session":
        return (0, 0.0, str(payload.get("id")))
    mid = payload.get("id")
    try:
        mid = float(mid)
    except (TypeError, ValueError):
        mid = 0.0
    return (1, mid, "")


def import_home(store: Store, home: Path, dataset_id: str | None = None,
                declared: dict[str, str] | None = None,
                door=None) -> dict:
    """Import one Hermes home into `store`; returns
    {"dataset_id", "accepted", "duplicate", "rejected"} summed over the
    canonical dispositions the door reports (the raw-plane twin rides the
    same idempotency inside the door — first arrival is the fact on both
    planes, so no separate tally is fabricated).

    ``door`` (ruling R-G): callable(store, batch) -> (status, body). The
    default is the ONE shared implementation, argus.backend.ingest.
    ingest_events — the CLI path; app wiring passes a door closing over its
    EventBus so imported events also publish live frames. Every write this
    function performs goes through that door: no bypass.

    ``declared`` is forwarded to the door (batch key ``_declared``) so
    scan_run judges this import with the caller's declared map; None lets
    the door fall back to $ARGUS_DATA/declared.toml.

    Missing state.db => zero rows, all-zero counts, nothing raised (review
    focus 5: the service survives; there is nothing to fabricate). A corrupt
    db => sqlite3.Error is caught the same way with one WARNINGS line.
    """
    door = door or ingest_events
    dataset_id = dataset_id or new_event_id()
    counts = {"accepted": 0, "duplicate": 0, "rejected": 0}
    home = Path(home).expanduser()
    try:
        rows = list(sessions_to_raw_events(home, dataset_id))
    except sqlite3.Error as exc:
        rh._warn(f"{home}: state.db unreadable ({exc}) — batch refused")
        return {"dataset_id": dataset_id, **counts}

    plan: list[tuple[dict, list[dict]]] = []
    all_events: list[tuple[dict, dict]] = []  # (raw, event)
    for raw in rows:
        events = canonicalize_with(raw)
        native_key = _native_key(raw)
        ids = store.manifest_get(dataset_id, native_key)
        need = max(len(events), 1)  # a raw row always owns >= 1 id
        while len(ids) < need:
            new_id = new_event_id()
            store.manifest_put(dataset_id, native_key, new_id)
            ids.append(new_id)
        raw_id = f"raw://{dataset_id}/{ids[0]}"
        raw["raw_id"] = raw_id  # replace the provisional id (ruling R1)
        for i, ev in enumerate(events):
            ev["event_id"] = ids[i]
            ev["source"]["raw_ref"] = raw_id
        plan.append((raw, events))
        all_events.extend((raw, ev) for ev in events)

    _assign_seq(all_events)

    for evs, tws in _run_batches(plan):
        batch: dict = {"events": evs, "origin": "historical_import",
                       "_raw_twins": [{"ref": t["raw_id"], "raw": t}
                                      for t in tws]}
        if declared is not None:
            batch["_declared"] = declared
        status, body = door(store, batch)
        if status == 200:
            for res in body["results"]:
                _tally(counts, res["disposition"])
        else:  # whole-chunk transport refusal (413/400) — honest zero writes
            counts["rejected"] += len(evs)
            rh._warn(f"import batch refused: {status} {body}")
    return {"dataset_id": dataset_id, **counts}


def _run_batches(plan: list[tuple[dict, list[dict]]]):
    """Pack the plan into door batches that keep every run's events in ONE
    batch wherever the caps allow (ruling R-J: scan_run runs once per run
    on the import path); a run larger than the caps splits in seq order,
    twins ride with their run's first chunk. Loose 0-event rows (system
    rows) become a twins-only trailer batch."""
    groups: dict[str, dict] = {}
    order: list[str] = []
    loose: list[dict] = []
    for raw, events in plan:
        clean = {k: v for k, v in raw.items() if k != "context"}
        if not events:
            loose.append(clean)
            continue
        run = events[0]["trace"]["run_id"]
        if run not in groups:
            groups[run] = {"events": [], "twins": []}
            order.append(run)
        groups[run]["events"].extend(events)
        groups[run]["twins"].append(clean)
    batches: list[tuple[list, list]] = []
    for run in order:
        evs, tws = groups[run]["events"], groups[run]["twins"]
        chunk: list[dict] = []
        size = 64
        first = True
        for ev in evs:
            est = len(json.dumps(ev, separators=(",", ":"),
                                 default=json_bytes_default)) + 2
            if chunk and (len(chunk) >= CHUNK_MAX_EVENTS
                          or size + est > CHUNK_MAX_BYTES):
                batches.append((chunk, tws if first else []))
                first = False
                chunk, size = [], 64
            chunk.append(ev)
            size += est
        batches.append((chunk, tws if first else []))
    if loose:
        batches.append(([], loose))
    return batches


def canonicalize_with(raw: dict) -> list[dict]:
    """canonicalize() with the context key normalized: the ``context`` rides
    on raw dicts streamed straight from a home; replay paths re-attach it via
    _context_from_raws() before calling this."""
    from .normalizers.hermes import canonicalize
    ctx = raw.get("context")
    clean = {k: v for k, v in raw.items() if k != "context"}
    if ctx is not None:
        clean["context"] = ctx
    return canonicalize(clean)


def _context_from_raws(raws: list[dict]) -> dict:
    """Rebuild the canonicalize context from raw payloads alone — every
    input of derive_all is a row already in the Raw Store (RF3)."""
    k = rh._mapping
    sessions: dict[str, dict] = {}
    for raw in sorted(raws, key=_row_order):
        if native_type_of(raw["payload"]) == "session":
            sessions[str(raw["payload"].get("id"))] = raw["payload"]
    messages: dict[str, list] = {}
    for raw in sorted(raws, key=_row_order):
        payload = raw["payload"]
        if native_type_of(payload) == "message":
            messages.setdefault(str(payload.get(k["msg_session_column"])),
                                []).append(payload)
    return {"sessions": sessions, "messages": messages}


def _assign_seq(all_events: list[tuple[dict, dict]]) -> None:
    """R4: per run_id, integers 0..n-1 in (occurred_at, native row order,
    position within the row) sequence. Input order is deterministic (raw
    stream order), so equal keys keep stable manifest order on replay."""
    by_run: dict[str, list] = {}
    for raw, ev in all_events:
        by_run.setdefault(ev["trace"]["run_id"], []).append((raw, ev))
    for evs in by_run.values():
        order = sorted(
            enumerate(evs),
            key=lambda pair: (pair[1][1]["occurred_at"],
                              _row_order(pair[1][0]), pair[0]))
        for seq, (_, (_raw, ev)) in enumerate(order):
            ev["seq"] = seq


def _tally(counts: dict, disposition: str) -> None:
    counts[disposition] = counts.get(disposition, 0) + 1


# ------------------------------------------------------------------- replay


def derive_all(store: Store, dataset_id: str | None = None) -> Iterator[dict]:
    """Rebuild canonical event dicts from the Raw Store + import_manifest
    alone. Yields fully-formed events (event_id + seq included), equal to
    what import_home wrote: the RF3 replay equation derive_all(raw)==canonical
    is `list(derive_all(store)) == stored canonical events` as a set on
    (run_id, seq)."""
    rows = list(store.iter_raw(dataset_id))
    ctx = _context_from_raws(rows)
    all_events: list[tuple[dict, dict]] = []
    for raw in rows:
        events = canonicalize_with({**raw, "context": ctx})
        ids = store.manifest_get(raw["dataset_id"], _native_key(raw))
        for i, ev in enumerate(events):
            ev["event_id"] = ids[i] if i < len(ids) else raw["raw_id"].rsplit("/", 1)[-1]
            ev["source"]["raw_ref"] = raw["raw_id"]
        all_events.extend((raw, ev) for ev in events)
    _assign_seq(all_events)
    for _, ev in all_events:
        yield ev


# ---------------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> dict:
    """python -m argus.backend.importer <hermes-home> [--dataset-id X]
    [--store PATH] — writes straight through the shared ingest door
    (``door=None`` -> argus.backend.ingest.ingest_events, ruling R-G: the
    exact code POST /ingest runs; the CLI door writes facts AND their
    interpretation — only SSE publish is bus-gated)."""
    ap = argparse.ArgumentParser(prog="argus.backend.importer")
    ap.add_argument("home", type=Path)
    ap.add_argument("--dataset-id", default=None)
    ap.add_argument("--store",
                    default=os.environ.get("ARGUS_DATA", "./argus-data"))
    args = ap.parse_args(argv)
    store_path = Path(args.store)
    if store_path.is_dir() or not store_path.suffix:
        store_path = store_path / "argus.db"
    store = Store(store_path)
    try:
        result = import_home(store, args.home, dataset_id=args.dataset_id)
    finally:
        store.close()
    print(json.dumps(result, sort_keys=True))
    return result


if __name__ == "__main__":
    main()
