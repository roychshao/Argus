#!/usr/bin/env python3
"""scripts/backfill_artifact_decls.py — one-time artifact-declaration
backfill (Task 7, observation-face blade): transcript -> artifact_decl,
retroactive lighting.

The live arm (Task 6) extracts declarations from FULL hook args at hook
time; events ingested BEFORE that arm carry no declarations. This script
is the internal repair arm: it re-derives the SAME declarations from the
already-captured transcript (``<home>/state.db`` ``messages.tool_calls``
— FULL args, the content-first write_file shape included) and lights the
runs retroactively, so the observation matcher's ``steps.phases`` face
lights them (Task 5) without re-ingesting anything.

Matching (verified, not assumed):
  * repo-side — ``collector/hermes/mapper.py`` ``_MIRROR_KEYS`` includes
    ``tool_call_id``: every canonical tool_call event mirrors the hook's
    tool_call_id into ``metadata``. PRIMARY match:
    ``metadata.tool_call_id == item["id"]``.
  * fallback (pinned in tests/test_backfill_artifact_decls.py) — a
    canonical event WITHOUT the mirror key pairs by (run, tool name,
    order): the k-th mirror-less event of a run (by seq) with the k-th
    item of the same name in that run's session (by timestamp, row id).
    Position is the ONLY signal in that world; a mixed-world ambiguity
    (a dropped event beside mirror-less siblings) is intrinsic to
    position matching — recorded here, never resolved by guessing.
  * an item matching NOTHING (its event was dropped — no declared run)
    declares NOTHING: no positional salvage for a missing primary hit.

Extraction: the Task 3 vocabulary (``artifact_candidates``) — write-family
tools ONLY; read-class/terminal/execute_code declare NOTHING (never extract, never guess).
The args handed to the vocabulary are the transcript's FULL arguments
string (never a 200-char excerpt — Review Focus 1/2).

Write: Task 2's ``add_artifact_decl`` — INSERT OR IGNORE, PRIMARY KEY
(event_id, path): a re-run lands ZERO duplicate rows (Review Focus 5).
DIRECT storage write — the internal repair arm, NOT the /ingest door
(demo-seed precedent). Product boundary: observation-side derivation from
already-captured transcript bytes; the client agent pays ZERO load and
never emits/reports/signals a declaration.

Safety: ``<home>/state.db`` is opened READ-ONLY and never mutated; a
missing state.db -> zero rows, clean exit, never an error (a home whose
state.db carries no messages table reads the same). Unparseable
transcript rows / truncated args JSON -> declare nothing, never guessed.

SYNTHETIC unit tests live in tests/test_backfill_artifact_decls.py — the
REAL demo-home smoke run (the 4 demo runs' faces lighting) is Task 9's
verification, not this script's contract.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from argus.artifacts_grammar import artifact_candidates
from argus.backend.storage import Store

__all__ = ["backfill", "main"]


def _read_canonical(store: Store) -> list[tuple]:
    """Every canonical row as (event_id, run_id, seq, event_dict), ordered
    (run_id, seq). A malformed event JSON carries no claim: the row is
    skipped, never crash (the repair arm reads what the store honestly
    holds)."""
    rows = store._read(
        "SELECT event_id, run_id, seq, event FROM canonical"
        " ORDER BY run_id, seq")
    out: list[tuple] = []
    for event_id, run_id, seq, event_json in rows:
        try:
            ev = json.loads(event_json)
        except (ValueError, TypeError):
            continue
        if isinstance(ev, dict):
            out.append((event_id, run_id, seq, ev))
    return out


def _build_indexes(canonical: list[tuple]):
    """(by_tcid, session_run, pool) from the canonical rows.

    by_tcid    — tool_call_id -> (event_id, run_id): the PRIMARY match
                 table (first-wins by (run_id, seq): a duplicate mirror
                 key is data corruption, the first honest row stays).
    session_run — source.native_id -> run_id: the session->run bridge the
                 fallback needs (every canonical event carries the
                 session's native_id).
    pool       — (run_id, tool name) -> [(seq, event_id)] ascending: the
                 mirror-LESS tool_call events, the fallback's only
                 candidates.
    """
    by_tcid: dict[str, tuple[str, str]] = {}
    session_run: dict[str, str] = {}
    pool: dict[tuple[str, str], list[tuple[int, str]]] = {}
    for event_id, run_id, seq, ev in canonical:
        meta = ev.get("metadata")
        meta = meta if isinstance(meta, dict) else {}
        payload = ev.get("payload")
        payload = payload if isinstance(payload, dict) else {}
        source = ev.get("source")
        source = source if isinstance(source, dict) else {}
        sid = source.get("native_id")
        if isinstance(sid, str) and sid and sid not in session_run:
            session_run[sid] = run_id
        if ev.get("kind") != "tool_call":
            continue
        tcid = meta.get("tool_call_id")
        if isinstance(tcid, str) and tcid:
            if tcid not in by_tcid:
                by_tcid[tcid] = (event_id, run_id)
        else:
            name = payload.get("name")
            if isinstance(name, str):
                pool.setdefault((run_id, name), []).append((seq, event_id))
    return by_tcid, session_run, pool


def _match_item(item, session_id, by_tcid, session_run, pool):
    """-> (event_id, run_id) | None for ONE transcript item.

    PRIMARY: ``metadata.tool_call_id == item["id"]``. FALLBACK (the
    canonical event lacks the mirror key): (run, tool name, order) — the
    k-th mirror-less event of the run pairs with the k-th item of the
    same name in that run's session, transcript order. An item with no
    primary hit AND no pool slot matches NOTHING — declared honestly as
    absent, never salvaged positionally.
    """
    if not isinstance(item, dict):
        return None
    iid = item.get("id")
    if isinstance(iid, str) and iid:
        hit = by_tcid.get(iid)
        if hit is not None:
            return hit
    fn = item.get("function")
    fn = fn if isinstance(fn, dict) else {}
    name = fn.get("name")
    run = session_run.get(session_id) if isinstance(session_id, str) else None
    if run is None or not isinstance(name, str):
        return None
    bucket = pool.get((run, name))
    if not bucket:
        return None
    _seq, event_id = bucket.pop(0)
    return (event_id, run)


def backfill(home, db) -> dict:
    """One backfill pass: transcript FULL args -> artifact_decl rows.

    Returns the summary counts ``{transcript_items, matched_items,
    declarations, transcript_missing}``. ``declarations`` counts the
    declaration writes ISSUED (INSERT OR IGNORE — a re-run issues the
    same count and lands ZERO new rows). A missing ``<home>/state.db``
    returns the zero summary WITHOUT opening anything: clean exit, never
    an error.
    """
    state_db = Path(home) / "state.db"
    summary = {"transcript_items": 0, "matched_items": 0,
               "declarations": 0, "transcript_missing": False}
    if not state_db.exists():
        summary["transcript_missing"] = True
        return summary

    store = Store(db)
    try:
        by_tcid, session_run, pool = _build_indexes(_read_canonical(store))
        try:
            con = sqlite3.connect(f"file:{state_db}?mode=ro", uri=True)
        except sqlite3.Error:
            con = None
        if con is None:
            return summary          # unreadable home: zero rows, no error
        try:
            rows = con.execute(
                "SELECT session_id, tool_calls FROM messages"
                " WHERE tool_calls IS NOT NULL AND tool_calls != ''"
                " ORDER BY timestamp, id").fetchall()
        except sqlite3.Error:
            rows = []               # no messages table: zero rows, no error
        finally:
            con.close()

        for session_id, tool_calls_json in rows:
            try:
                items = json.loads(tool_calls_json)
            except (ValueError, TypeError):
                continue            # unparseable row: no claim, never guessed
            if not isinstance(items, list):
                continue
            for item in items:
                summary["transcript_items"] += 1
                target = _match_item(item, session_id, by_tcid, session_run,
                                     pool)
                if target is None:
                    continue
                summary["matched_items"] += 1
                fn = item.get("function") if isinstance(item, dict) else {}
                fn = fn if isinstance(fn, dict) else {}
                for cand in artifact_candidates(fn.get("name"),
                                                fn.get("arguments")):
                    store.add_artifact_decl(target[0], target[1],
                                            cand["path"])
                    summary["declarations"] += 1
    finally:
        store.close()
    return summary


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(
        prog="backfill_artifact_decls",
        description="One-time backfill: hermes-home transcript FULL args"
                    " -> artifact_decl rows (retroactive lighting)."
                    " Re-runnable: INSERT OR IGNORE, zero duplicates.")
    ap.add_argument("--home", required=True,
                    help="hermes-home directory holding state.db")
    ap.add_argument("--db", required=True,
                    help="the argus store (argus.db) to repair")
    args = ap.parse_args(argv)
    out = backfill(args.home, args.db)
    print(json.dumps(out, ensure_ascii=False))
    return out


if __name__ == "__main__":
    main()
