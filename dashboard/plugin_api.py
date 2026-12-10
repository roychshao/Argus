"""Argus dashboard backend: a read-only FastAPI router over past sessions.

Loaded by the Hermes dashboard host as the plugin's `api` module (Task 6's
manifest points at this file), and equally importable standalone — the
import-time surface is exactly `router` (controller ruling: no side effects,
HERMES_HOME is read at REQUEST time, not here).

Endpoints (plan Task 5):
  GET /runs                  -> {"runs": [Run.summary_row() ...],
                                 "warnings": [...]}
  GET /runs/{session_id}     -> Run.to_dict(); unknown id -> 404
                                {"error": "unknown session"}

Degradation contract (controller ruling 1 / Review-Focus): a read failure —
corrupt or missing state.db (v0.0.1.1: sources is db-only; transcript-open
OSError gaps are gone) — NEVER surfaces as a 500.  The list endpoint
degrades to honest summary-only rows plus a `warnings` line naming the
reason; the detail endpoint 404s only for ids that are truly unresolvable.

Cache (ruling 2): _load_classified results memoized per
(home, max-mtime of state.db + sessions dir); any change invalidates.

Read-only everywhere: sqlite opens only through sources' `mode=ro` gate; this
module never writes and never creates a db file.  sources._query_sessions is
reached (module-attribute access, same package) solely to rebuild degraded
listings after a list_runs failure — the public API cannot return on that
failure mode; see the reconciled CHECKPOINT-RECONCILIATION comment in
_load_classified.
"""

import os
import sqlite3
from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from argus import sources
from argus.adapters.superpowers import classify
from argus.sources import (
    UnknownSession,
    get_run_detail,
    list_runs,
)
from argus.trace import Run, Stage, Worker

router = APIRouter()

# key: str(home) -> {"stamp": float, "runs": list[Run], "warnings": list[str]}
_CACHE: dict = {}


def _home() -> Path:
    """Hermes home resolved per request (plan constraint; tests monkeypatch env)."""
    return Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))


def _stamp(home: Path) -> float:
    """Max mtime over state.db + the sessions dir and its files — cheap walk.
    Paths route through sources._mapping (final-review wave 4): a renamed
    transcripts dir would otherwise freeze this stamp and the cache forever."""
    stamp = 0.0
    for p in (home / sources._mapping["state_db_file"],
              home / sources._mapping["transcripts_dir"]):
        try:
            if p.is_dir():
                stamp = max(stamp, p.stat().st_mtime)
                for f in p.iterdir():
                    try:
                        stamp = max(stamp, f.stat().st_mtime)
                    except OSError:
                        pass
            elif p.exists():
                stamp = max(stamp, p.stat().st_mtime)
        except OSError:
            pass
    return stamp


def _load_cached(home: Path) -> tuple[list[Run], list[str]]:
    key, stamp = str(home), _stamp(home)
    hit = _CACHE.get(key)
    if hit and hit["stamp"] == stamp:
        return hit["runs"], hit["warnings"]
    runs, warnings = _load_classified(home)
    _CACHE[key] = {"stamp": stamp, "runs": runs, "warnings": warnings}
    return runs, warnings


def _db_warnings(home: Path) -> list[str]:
    """One-line reason when state.db is absent/corrupt (never raises)."""
    db = home / sources._mapping["state_db_file"]
    if not db.is_file():
        return [f"no state.db under {home}"]
    try:
        con = sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            con.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
        finally:
            con.close()
    except sqlite3.Error as exc:
        return [f"state.db unreadable: {exc}"]
    return []


def _unknown_row(session_id: str, started=None) -> Run:
    """Summary-only stand-in: one honest 'unknown' main stage (never a
    vacuous 'done' over an empty stage list — Task 3 ruling)."""
    return Run(
        session_id=session_id,
        started=started,
        methodology="unrecognized",
        stages=[Stage(name="main", kind="other", status="unknown",
                      started=started,
                      worker=Worker(session_id=session_id, status="unknown"))],
    )


def _children(home: Path, run: Run) -> dict:
    """{child_session_id: get_run_detail(...)} for each delegate stage (brief
    composition).  Ruling 3: stages with worker.session_id None are skipped —
    classify() handles the missing entry."""
    kids: dict = {}
    for stage in run.stages:
        cid = stage.worker.session_id if stage.worker else None
        if not cid or cid == run.session_id or cid in kids:
            continue
        try:
            kids[cid] = get_run_detail(home, cid)
        except (UnknownSession, sqlite3.Error, OSError):
            continue
    return kids


def _classify_full(home: Path, run: Run) -> Run:
    try:
        return classify(run, _children(home, run))
    except OSError:  # unreadable child transcript: label-less fallback
        return run


def _load_classified(home: Path) -> tuple[list[Run], list[str]]:
    warnings = _db_warnings(home)
    try:
        tops = list_runs(home)
    except (sqlite3.Error, OSError) as exc:
        # sources guards sqlite errors; the OSError branch is defensive-only
        # since v0.0.1.1 (sources is db-only, no transcript opens left).
        #
        # CHECKPOINT-RECONCILIATION SITE — RECONCILED (v0.0.1.1 Task 1):
        # sources._query_sessions now returns dict rows keyed
        # sid/parent/started/... and the top-level rule is
        # parent_session_id IS NULL AND archived=0 AND hidden=0, ordered
        # started_at DESC (VERIFIED@hermes main git.14c58b5, 2026-11-30
        # probe).  This salvage mirror matches sources.list_runs exactly;
        # the public API cannot return on this failure mode.
        warnings.append(f"listing degraded by read failure: {exc}")
        try:
            rows = sorted((r for r in sources._query_sessions(home)
                           if r["parent"] is None and not r["archived"] and not r["hidden"]),
                          key=lambda r: (r["started"] if r["started"] is not None else float("-inf"),
                                         str(r["sid"])), reverse=True)
            runs = []
            for r in rows[:sources._mapping["max_list_runs"]]:
                try:
                    runs.append(_classify_full(home, get_run_detail(home, r["sid"])))
                except (UnknownSession, sqlite3.Error, OSError):
                    runs.append(_unknown_row(r["sid"], sources._iso(r["started"])))
            return runs, warnings
        except Exception as inner:  # never-500: widened catch — a row-shape
            # change in sources raises ValueError on unpack, not sqlite3.Error;
            # degrade to an empty list with an honest warning instead.
            return [], warnings + [f"db salvage failed: {type(inner).__name__}: {inner}"]
    runs = []
    for row in tops:
        try:
            detail = get_run_detail(home, row.session_id)
        except (UnknownSession, sqlite3.Error, OSError) as exc:
            warnings.append(f"{row.session_id}: detail unavailable, summary only ({exc})")
            runs.append(row)
            continue
        runs.append(_classify_full(home, detail))
    return runs, warnings


@router.get("/runs")
def get_runs():
    runs, warnings = _load_cached(_home())
    return {"runs": [run.summary_row() for run in runs], "warnings": warnings}


def census_from_runs(runs):
    """v0.0.10.2 U1 (honesty plan §U1): the honest-unknown census — how much
    the pipeline is DECLINING to answer, counted per verdict class. This is
    the measurement rail for ADR-0005 re-evaluation trigger 1 (rising
    unknown-share outside what the law covers); pure function, no reads."""
    return {
        "stages_unknown": sum(1 for r in runs for s in r.stages
                              if s.status == "unknown"),
        "delegates_goalless": sum(1 for r in runs for s in r.stages
                                  if s.kind == "other" and s.name == ""),
        "runs_unrecognized": sum(1 for r in runs
                                 if r.methodology == "unrecognized"),
        "runs_total": len(runs),
    }


@router.get("/census")
def get_census():
    runs, warnings = _load_cached(_home())
    return {"census": census_from_runs(runs), "warnings": warnings}


@router.get("/runs/{session_id}")
def get_run(session_id: str):
    home = _home()
    runs, _ = _load_cached(home)
    for run in runs:
        if run.session_id == session_id:
            return run.to_dict()
    # not top-level (e.g. a child session): resolve directly, still read-only.
    try:
        detail = get_run_detail(home, session_id)
    except (UnknownSession, sqlite3.Error):
        return JSONResponse(status_code=404, content={"error": "unknown session"})
    except OSError:
        return _unknown_row(session_id).to_dict()
    return _classify_full(home, detail).to_dict()
