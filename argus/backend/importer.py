"""Hermes historical importer — state.db -> Raw Store -> Canonical Store
(v0.0.3 blade 2/8, Task 3; v0.0.4 T1: every runtime-specific touchpoint in
this module — reader, normalizer, manifest key, seq tiebreak, warning ledger
— now arrives through an explicit ``argus.backend.runtimes_registry.RuntimeSpec``
lookup instead of direct imports, so a second integration imports with zero
core diff. The default ``runtime="hermes"`` keeps every v0.0.3 call path,
dispositions and byte shapes identical.)

Pipeline (storage-policy §1/§3, design spec 'Historical'): every state.db
row becomes one RawEvent (payload verbatim, permanent), the normalizer
derives 0..n canonical events per row, and BOTH planes are written through
the blade-4 single ingestion door ``argus.backend.ingest.ingest_events`` —
ruling R-G: POST /ingest and this importer share ONE implementation (no
bypass), so dispositions are byte-identical via either entry point. App
wiring passes a door closing over its EventBus (live SSE on import); the
CLI path calls the default door, which hits ingest_events directly.

## Re-import policy

Same-dataset re-import replays through import_manifest ids and lands
all-duplicate with zero rewrite. When the normalizer derives MORE events
for the same rows than a previous (older-code) import stored — the v0.0.7
artifact fan-out is exactly that case — the increment is TAIL-APPENDED
(v0.0.7 T1, design §Goal-2): events whose event_id is already stored keep
their stored seq and stored bytes verbatim (hash-set identity), and the
new events land after max(stored)+1 per run; chronology is carried by
occurred_at, never by renumbering. Out-of-order backfill rows follow the
same rule on this path (duplicate + tail-append; seq churn is retired —
the door's R1/R4 "first arrival wins, renumbering refused" semantics are
UNCHANGED and still govern the direct POST /ingest face (canonical text
lives in ``argus/backend/ingest.py`` under the same heading). The README
sentence is carried by the v0.0.3 blade Task 8.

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
import logging
import os
import sqlite3
from pathlib import Path
from typing import Iterator

from ..events import new_event_id
from .ingest import MAX_EVENTS, ingest_events
from .runtimes_registry import lookup, spec_ids
from .storage import Store, json_bytes_default, stored_event_seqs

__all__ = ["import_home", "derive_all", "main"]

_logger = logging.getLogger("argus.backend.importer")

#: door-chunk caps: stay strictly under the wire caps of ruling R-I so an
#: import never 413s on packaging alone (a single >3.4 MB event is the
#: honest pathological exception and refuses as a batch, zero writes).
CHUNK_MAX_EVENTS = MAX_EVENTS
CHUNK_MAX_BYTES = 3_500_000


def _runtime_spec(runtime: str):
    """Import doors REQUIRE a reader: a runtime id that never registered
    has nothing to read from — refuse loudly (an import cannot invent
    rows), unlike the fact-plane paths that degrade silently.
    (v0.0.4 T1: this replaced the module-level direct imports of
    argus.runtimes.hermes / normalizers — same objects, via the registry.)"""
    spec = lookup(runtime)
    if spec is None or spec.read is None or spec.canonicalize is None \
            or spec.native_type_of is None:
        raise ValueError(
            f"runtime {runtime!r} is not registered for historical import "
            f"(registered: {sorted(spec_ids()) or 'none'}) — import needs a "
            "reader + normalizer; live ingest of its canonical events is "
            "unaffected")
    return spec


def _native_key(raw: dict, spec) -> str:
    return f"{spec.native_type_of(raw['payload'])}:{raw['native_id']}"


def _row_order(raw: dict) -> tuple:
    """R4 tiebreak 'native row order', dispatched per row through the
    registry. A row whose runtime is unregistered (or declares no ranker)
    lands honestly AFTER every ranked row — never merged into hermes'
    session/message order space."""
    spec = lookup(raw["runtime"])
    if spec is None or spec.row_order is None:
        return (2, 0.0, str(raw["raw_id"]))
    return spec.row_order(raw)


def import_home(store: Store, home: Path, dataset_id: str | None = None,
                declared: dict[str, str] | None = None,
                door=None, *, runtime: str = "hermes") -> dict:
    """Import one runtime home into `store`; returns
    {"dataset_id", "accepted", "duplicate", "rejected"} summed over the
    canonical dispositions the door reports (the raw-plane twin rides the
    same idempotency inside the door — first arrival is the fact on both
    planes, so no separate tally is fabricated).

    ``door`` (ruling R-G): callable(store, batch) -> (status, body). The
    default is the ONE shared implementation, argus.backend.ingest.
    ingest_events — the CLI path; app wiring passes a door closing over its
    EventBus so imported events also publish live frames. Every write this
    function performs goes through that door: no bypass.

    ``runtime`` (v0.0.4 T1): the RuntimeRegistry id whose spec supplies the
    reader/normalizer/manifest/ranking helpers. The default "hermes" makes
    every v0.0.3 call site byte-identical; a second integration imports
    through the SAME function with its own id.

    ``declared`` is forwarded to the door (batch key ``_declared``) so
    scan_run judges this import with the caller's declared map; None lets
    the door fall back to $ARGUS_DATA/declared.toml.

    Missing state.db => zero rows, all-zero counts, nothing raised (review
    focus 5: the service survives; there is nothing to fabricate). A corrupt
    db => sqlite3.Error is caught the same way with one WARNINGS line.
    """
    spec = _runtime_spec(runtime)
    door = door or ingest_events
    dataset_id = dataset_id or new_event_id()
    counts = {"accepted": 0, "duplicate": 0, "rejected": 0}
    try:
        home = Path(home).expanduser()   # path-like locators normalize once;
    except TypeError:                    # non-filesystem homes pass through
        pass
    try:
        rows = list(spec.read(home, dataset_id))
    except sqlite3.Error as exc:
        (spec.warn or _logger.warning)("home unreadable: %s (%s) — batch refused"
                                       % (home, exc))
        return {"dataset_id": dataset_id, **counts}

    plan: list[tuple[dict, list[dict]]] = []
    all_events: list[tuple[dict, dict]] = []  # (raw, event)
    for raw in rows:
        events = spec.canonicalize(raw)  # rows keep the private context key
        # (canonicalize's cross-row facts, R2); twins strip it in _run_batches
        native_key = _native_key(raw, spec)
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

    _assign_seq(all_events, store=store)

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
            (spec.warn or _logger.warning)("import batch refused: %s %s",
                                           status, body)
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


def canonicalize_with(raw: dict, *, runtime: str = "hermes") -> list[dict]:
    """canonicalize() for one raw dict through its RuntimeSpec — the
    ``context`` rides on raw dicts streamed straight from a home; replay
    paths re-attach it via the spec's context_from_raws before calling this
    (v0.0.4 T1: dispatch moved from the direct normalizer import to the
    registry; the resolved function is the identical object)."""
    return _runtime_spec(runtime).canonicalize(raw)


def _assign_seq(all_events: list[tuple[dict, dict]], store=None) -> None:
    """R4: per run_id, integers in (occurred_at, native row order, position
    within the row) sequence. Input order is deterministic (raw stream
    order), so equal keys keep stable manifest order on replay.
    v0.0.4 T1: the row-order tiebreak is each row's runtime's spec fn
    (_row_order above) — identical values for hermes rows.

    v0.0.7 T1 (design §Goal-2, builder-check #2): when a ``store`` is
    given, an event whose ``event_id`` is ALREADY stored keeps its stored
    seq — the replay never renumbers what landed first (first arrival is
    the fact; the door's duplicate comparison then sees the stored bytes
    verbatim). Only genuinely new events (the grown normalizer's
    increments — artifact fan-out) are ordered by the classic R4 key and
    appended after max(stored)+1, per run. An empty run (first import)
    degenerates to the untouched 0..n-1 chronological numbering, so the
    fresh-import bytes are byte-identical to every previous release."""
    by_run: dict[str, list] = {}
    for raw, ev in all_events:
        by_run.setdefault(ev["trace"]["run_id"], []).append((raw, ev))
    for run_id, evs in by_run.items():
        order = sorted(
            enumerate(evs),
            key=lambda pair: (pair[1][1]["occurred_at"],
                              _row_order(pair[1][0]), pair[0]))
        stored = stored_event_seqs(store, run_id) if store is not None else {}
        if not stored:
            for seq, (_, (_raw, ev)) in enumerate(order):
                ev["seq"] = seq
            continue
        if not any(ev["event_id"] in stored for _, (_raw, ev) in order):
            # A run with stored events but ZERO id overlap in this batch
            # is not a replay — it is the same HOME imported under a
            # SECOND dataset_id (ruling R1's documented case). Pre-v0.0.7
            # chronological numbering is kept: the door's honest
            # id-conflict / seq-conflict refusals still fire — second
            # datasets never silently merge into the first projection.
            for seq, (_, (_raw, ev)) in enumerate(order):
                ev["seq"] = seq
            continue
        max_seq = max(stored.values())
        fresh = []
        for _, (raw, ev) in order:
            seq = stored.get(ev["event_id"])
            if seq is not None:
                ev["seq"] = seq          # stored position is the fact
            else:
                fresh.append(ev)
        for tail, ev in enumerate(fresh, start=max_seq + 1):
            # increments tail-append; the run's chronology rides
            # occurred_at (§Goal-2), never the seq ledger.
            ev["seq"] = tail


def _tally(counts: dict, disposition: str) -> None:
    counts[disposition] = counts.get(disposition, 0) + 1


# ------------------------------------------------------------------- replay


def derive_all(store: Store, dataset_id: str | None = None) -> Iterator[dict]:
    """Rebuild canonical event dicts from the Raw Store + import_manifest
    alone. Yields fully-formed events (event_id + seq included), equal to
    what import_home wrote: the RF3 replay equation derive_all(raw)==canonical
    is `list(derive_all(store)) == stored canonical events` as a set on
    (run_id, seq).

    v0.0.4 T1: rows dispatch to their own runtime's spec (replay context
    rebuilt per runtime through spec.context_from_raws). A row whose runtime
    is NOT registered is skipped with a warning — honest absence, never a
    guess (the stored fact plane is untouched; only its canonical replay
    cannot be rebuilt without a normalizer)."""
    rows = list(store.iter_raw(dataset_id))
    by_runtime: dict[str, list[dict]] = {}
    for raw in rows:
        by_runtime.setdefault(raw["runtime"], []).append(raw)
    contexts: dict[str, dict] = {}
    for rt, rs in by_runtime.items():
        spec = lookup(rt)
        if spec is None or spec.canonicalize is None:
            continue  # warned once per row below, never silently
        contexts[rt] = (spec.context_from_raws(rs)
                        if spec.context_from_raws else {})
    all_events: list[tuple[dict, dict]] = []
    for raw in rows:
        rt = raw["runtime"]
        spec = lookup(rt)
        if spec is None or spec.canonicalize is None:
            _logger.warning(
                "derive_all: raw row %s names unregistered runtime %r — "
                "skipped (its canonical events are not derivable; register "
                "the runtime to replay its history)", raw["raw_id"], rt)
            continue
        events = spec.canonicalize({**raw, "context": contexts[rt]})
        ids = store.manifest_get(raw["dataset_id"], _native_key(raw, spec))
        for i, ev in enumerate(events):
            ev["event_id"] = ids[i] if i < len(ids) else raw["raw_id"].rsplit("/", 1)[-1]
            ev["source"]["raw_ref"] = raw["raw_id"]
        all_events.extend((raw, ev) for ev in events)
    _assign_seq(all_events, store=store)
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
