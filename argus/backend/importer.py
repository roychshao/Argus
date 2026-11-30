"""Hermes historical importer — state.db -> Raw Store -> Canonical Store
(v0.0.3 blade 2/8, Task 3).

Pipeline (storage-policy §1/§3, design spec 'Historical'): every state.db
row becomes one RawEvent (payload verbatim, permanent), the normalizer
derives 0..n canonical events per row, and BOTH planes are written straight
through the Task-2 ``Store`` — write_raw + put_canonical are the whole body
of POST /ingest semantics; Task 5's endpoint reuses this same Store surface
(no HTTP middleware in this blade, per the brief).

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

from ..events import CanonicalEvent, new_event_id
from ..runtimes import hermes as rh
from .normalizers.hermes import native_type_of, sessions_to_raw_events
from .storage import Store

__all__ = ["import_home", "derive_all", "main"]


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
                declared: dict[str, str] | None = None) -> dict:
    """Import one Hermes home into `store`; returns
    {"dataset_id", "accepted", "duplicate", "rejected"} summed over BOTH the
    raw and canonical write planes (an accepted raw and its canonical events
    count separately — the honest arithmetic of a batch).

    Missing state.db => zero rows, all-zero counts, nothing raised (review
    focus 5: the service survives; there is nothing to fabricate). A corrupt
    db => sqlite3.Error is caught the same way with one WARNINGS line.
    """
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

    for raw, events in plan:
        _tally(counts, store.write_raw({k: v for k, v in raw.items()
                                        if k != "context"})[0])
        for ev in events:
            _tally(counts, _put_validated(store, ev)[0])
    return {"dataset_id": dataset_id, **counts}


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


def _put_validated(store: Store, ev: dict) -> tuple[str, str | None]:
    """CanonicalEvent.from_dict enforces the iron laws BEFORE the store sees
    a row (storage.py delegates law enforcement to the caller); an invalid
    event is refused, never mutated into validity."""
    try:
        CanonicalEvent.from_dict(ev)
    except ValueError as exc:
        rh._warn(f"canonical event refused: {exc}")
        return ("rejected", "invalid-event")
    return store.put_canonical(ev)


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
    [--store PATH] — writes straight into the Store (brief: no HTTP
    middleware in this blade; the /ingest endpoint of Task 5 reuses
    import_home itself)."""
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
