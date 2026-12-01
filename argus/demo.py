"""Argus v0.0.4 T4 — demo dataset generator (design spec §4).

``python -m argus.demo seed [DIR] [--store PATH] [--count N] [--seed S]``
synthesizes a REALISTIC Hermes home (state.db with the verified
sessions/messages layout — same facts conftest.make_real_format_home uses,
cited to hermes main git.14c58b5 via the 2026-11-30 probe report) and
imports it through the REAL DOOR: ``argus.backend.importer.import_home`` →
``argus.backend.ingest.ingest_events`` (ruling R-G — the exact code
POST /ingest runs). NOTHING in this module writes store._con directly:
every canonical event therefore has a permanent raw twin, and every
event's provenance (``source.raw_ref`` → raw row) unfolds to a verbatim
row of the generated file on disk. That is the honesty chain the brief
demands — a demo run looks exactly like an imported one, AND is provably
synthetic (dataset id ``demo:<seed>``, banner driven by /stats
``synthetic_datasets``, Review Focus 5).

Corpus shapes (all statuses + all methodology buckets, R-T3-1 footnote:
the four by_status buckets must all be reachable):

  * sdd-full   — superpowers fingerprinted, the COMPLETE shape:
                 brainstorm -> plan -> implement -> verify -> review,
                 one delegate child per stage, markers ride the raw rows.
  * sdd-quick  — superpowers via a single skill_view call.
  * plain-dev  — unrecognized methodology, real dev tools (dev_activity True).
  * non-dev    — unrecognized; only tools outside maps/hermes.toml
                 (UNKNOWN iron rule) -> dev_activity False.
  * failed     — end_reason 'failed' (fail_text_markers) -> status failed.
  * wip        — no ended_at/end_reason -> status running (never gets a
                 terminal end -> honest duration-denominator exclusion).
  * pruned     — sessions row says cli_close but the transcript is gone
                 ("missing end" — no positive completion evidence) ->
                 status unknown (the 4th bucket; never defaulted to done).
  * declared   — imported as a SECOND dataset ``demo:<seed>:declared``
                 with the declared channel (import_home's ``declared``
                 parameter -> the door's scan_run): methodology stays
                 silent, evidence carries `declared:<name>` — the §3
                 'declared:' bucket. Kept in its own home because the
                 declared map keys are DATASET-granular (§Declared): one
                 dataset cannot be declared and undeclared at once.

Determinism: everything derives from ``--seed S`` (default 42) via
``random.Random(S)`` — offsets are spread over a 30-day window anchored
at the fixed demo epoch (_ANCHOR_START), so two ``seed`` runs with the
same arguments produce byte-equal /stats values (pinned by
tests/test_backend_demo.py::test_seed_consistency).

NO AUTO-SEED (AMENDMENT, Roy 12/02, binding): nothing in app/ or boot
imports this module; the product never seeds itself. Seeding is a manual
operator command — screenshots shown to Roy are taken on a demo-seeded
store, and the empty-db state keeps its own honest control shot.
"""
import argparse
import json
import random
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .backend.importer import import_home
from .backend.query import SYNTHETIC_DATASET_PREFIX, stats_view
from .backend.storage import Store

__all__ = ["build_home", "seed", "verify", "main",
           "DEFAULT_SEED", "DEMO_DECLARED_METHODOLOGY"]

#: brief default: fixed seed argument for the timestamp spread
DEFAULT_SEED = 42
#: default number of top-level runs in the main home (7 templates =>
#: full shape coverage from count >= 7; design §4 '全形態覆蓋')
DEFAULT_COUNT = 10

#: 30-day spread window (design §4: 時間戳遍歷 30 天), fixed anchor so the
#: corpus is deterministic across invocations (see module docstring).
_ANCHOR_START = datetime(2026, 11, 1, tzinfo=timezone.utc)
_SPAN = timedelta(days=30)

#: name declared on the `declared:` channel — deliberately NOT a registered
#: fingerprint id, so scan_run projects methodology=None + declared evidence
#: (the honest `declared:<name>` bucket, semantic-pipeline §Resolution).
DEMO_DECLARED_METHODOLOGY = "kanban"

MODELS = ("claude-opus-4-1", "qwen3.8-flash-next", "gpt-5.2-cod")

#: superpowers stage markers of the full shape (adapter id is the string
#: before ':', argus/adapters/superpowers._MARKER_RE matches the whole).
SDD_STAGES = [
    ("superpowers:brainstorming", "頭腦風暴：把需求打磨成設計"),
    ("superpowers:writing-plans", "寫實作計畫（plan）"),
    ("superpowers:executing-plans", "照計畫實作（implement）"),
    ("superpowers:verification-before-completion", "完成前驗證（verify 全綠閘門）"),
    ("superpowers:requesting-code-review", "程式碼審查（review）：交付 VERDICT"),
]

# --------------------------------------------------------------------- state.db
# VERIFIED@hermes main git.14c58b5 (2026-11-30 probe; same table shapes the
# test-suite builder tests/conftest.py uses — production code may not import
# tests/, so the DDL is cited-duplicated here, columns verbatim).
_SESSIONS_DDL = """
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    source TEXT,
    parent_session_id TEXT,
    started_at REAL,
    ended_at REAL,
    end_reason TEXT,
    model TEXT,
    title TEXT,
    message_count INTEGER,
    tool_call_count INTEGER,
    archived INTEGER DEFAULT 0,
    hidden INTEGER DEFAULT 0,
    pinned INTEGER DEFAULT 0,
    cwd TEXT,
    git_branch TEXT
)
"""
_MESSAGES_DDL = """
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    role TEXT,
    content TEXT,
    tool_name TEXT,
    tool_call_id TEXT,
    tool_calls TEXT,
    timestamp REAL,
    active INTEGER DEFAULT 1,
    compacted INTEGER DEFAULT 0
)
"""


def _iso(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).isoformat()


class _Call:
    """One tool call + optional result row (the verified real encoding lives
    in the home builder: JSON-arguments string in the assistant row, a
    linked role='tool' row keyed by tool_call_id)."""

    def __init__(self, name, arguments=None, result=None):
        self.name = name
        self.arguments = arguments
        self.result = result


def _skill_view(marker):
    return _Call("skill_view", {"name": marker},
                 {"ok": True, "skill": marker})


def _delegate(tasks, results):
    """delegate_task in the verified real shape (tasks[].goal arguments +
    results[] aligned by task_index)."""
    args = {"tasks": [{"goal": g} for g in tasks]}
    res = {"results": [dict({"task_index": i, "status": "completed"}, **e)
                       for i, e in enumerate(results)]}
    return _Call("delegate_task", args, res)


# ------------------------------------------------------------------- shapes
# Each template: fn(rng, t0) -> list[session dict] for ONE top-level run,
# t0 = the run's start datetime. Session dicts follow the verified row
# columns; `_messages` is the builder-private list of message entries.

def _msg_user(text, ts):
    return {"role": "user", "content": text, "ts": ts}


def _msg_assistant(content, ts, calls=()):
    return {"role": "assistant", "content": content, "ts": ts, "calls": list(calls)}


def _run_session(sid, title, model, start, end, end_reason, messages,
                 parent=None):
    s = {"id": sid, "title": title, "model": model,
         "started_at": start, "ended_at": end, "end_reason": end_reason,
         "messages": messages}
    if parent is not None:
        s["parent"] = parent
    return s


def _tpl_sdd_full(rng, t0, sid):
    """brainstorm -> plan -> implement -> verify -> review, one child per
    stage (the complete superpowers shape)."""
    dur = rng.uniform(45 * 60, 3 * 3600)
    end = t0 + timedelta(seconds=dur)
    children, msgs = [], []
    msgs.append(_msg_user("把 demo 統計卡的想法做成完整功能", t0))
    for k, (marker, goal) in enumerate(SDD_STAGES):
        frac = (k + 1) / (len(SDD_STAGES) + 2)
        c_start = t0 + timedelta(seconds=dur * frac)
        c_end = c_start + timedelta(seconds=rng.uniform(60, 900))
        cid = f"{sid}-c{k + 1}"
        children.append(_run_session(
            cid, None, MODELS[k % len(MODELS)], c_start, c_end,
            "agent_close",
            [_msg_user(f"Use {marker} — {goal}", c_start),
             _msg_assistant(None, c_start + timedelta(seconds=20),
                            [_skill_view(marker)]),
             _msg_assistant(f"{goal}：完成。", c_end)],
            parent=sid))
        msgs.append(_msg_assistant(
            None, c_start - timedelta(seconds=5),
            [_delegate([f"Use {marker} — {goal}"],
                       [{"status": "completed", "summary": f"{goal} 完成",
                         "model": MODELS[k % len(MODELS)]}])]))
    msgs.append(_msg_assistant("五階段全綠，交付完成。", end - timedelta(seconds=10)))
    return [children, _run_session(sid, "重構匯入管線（superpowers SDD 全流程）",
                                   MODELS[0], t0, end, "cli_close", msgs)]


def _tpl_sdd_quick(rng, t0, sid):
    dur = rng.uniform(8 * 60, 50 * 60)
    end = t0 + timedelta(seconds=dur)
    msgs = [_msg_user("快速做個 spike：stats 端點草案", t0),
            _msg_assistant(None, t0 + timedelta(seconds=15),
                           [_skill_view("superpowers:spike")]),
            _msg_assistant(None, t0 + timedelta(seconds=30),
                           [_Call("read_file", {"path": "argus/backend/query.py"},
                                  {"ok": True})]),
            _msg_assistant("spike 完成，結論附在 code/spike-stats.py。", end)]
    return [[], _run_session(sid, "Spike：stats 端點可行性（superpowers:spike）",
                             MODELS[1], t0, end, "cli_close", msgs)]


def _tpl_plain_dev(rng, t0, sid):
    dur = rng.uniform(6 * 60, 90 * 60)
    end = t0 + timedelta(seconds=dur)
    msgs = [_msg_user("修掉 flaky 的 concurrent import 測試", t0),
            _msg_assistant(None, t0 + timedelta(seconds=20),
                           [_Call("search_files", {"pattern": "flaky"},
                                  {"ok": True, "matches": 2})]),
            _msg_assistant(None, t0 + timedelta(seconds=40),
                           [_Call("patch", {"path": "tests/test_backend_concurrency.py"},
                                  {"ok": True})]),
            _msg_assistant(None, t0 + timedelta(seconds=70),
                           [_Call("terminal", {"command": "pytest tests/test_backend_concurrency.py"},
                                  {"ok": True, "success": True})]),
            _msg_assistant("測試穩定綠了。", end)]
    return [[], _run_session(sid, "Fix flaky concurrency test", MODELS[2],
                             t0, end, "cli_close", msgs)]


def _tpl_non_dev(rng, t0, sid):
    dur = rng.uniform(3 * 60, 25 * 60)
    end = t0 + timedelta(seconds=dur)
    # ONLY tools absent from maps/hermes.toml -> every activity row is
    # UNKNOWN -> dev_activity False (§Dev-Activity ladder, honest non-dev).
    msgs = [_msg_user("幫我找週日早上開著的咖啡廳並排路線", t0),
            _msg_assistant(None, t0 + timedelta(seconds=15),
                           [_Call("maps", {"query": "咖啡廳", "kind": "poi"},
                                  {"ok": True, "places": 5})]),
            _msg_assistant(None, t0 + timedelta(seconds=45),
                           [_Call("maps", {"from": "家中", "to": "咖啡店A",
                                           "kind": "route"},
                                  {"ok": True})]),
            _msg_assistant("路線與營業時間整理好了。", end)]
    return [[], _run_session(sid, "找咖啡廳與路線（非開發任務）", MODELS[0],
                             t0, end, "cli_close", msgs)]


def _tpl_failed(rng, t0, sid):
    dur = rng.uniform(5 * 60, 70 * 60)
    end = t0 + timedelta(seconds=dur)
    msgs = [_msg_user("把部署腳本搬上 CI runner", t0),
            _msg_assistant(None, t0 + timedelta(seconds=25),
                           [_Call("terminal", {"command": "deploy.sh --prod"},
                                  {"ok": False, "success": False,
                                   "error": "runner offline"})]),
            _msg_assistant("部署器離線，先暫停。", end)]
    return [[], _run_session(sid, "部署腳本上 CI（失敗中止）", MODELS[1],
                             t0, end, "failed", msgs)]


def _tpl_wip(rng, t0, sid):
    # no ended_at, no end_reason -> _session_status says running (Review
    # Focus: an open run is NEVER estimated into the duration pool — the
    # /stats count field exposes the real denominator).
    msgs = [_msg_user("升級 Tailwind 到 v4（進行中）", t0),
            _msg_assistant(None, t0 + timedelta(seconds=30),
                           [_Call("read_file", {"path": "web/tailwind.config.ts"},
                                  {"ok": True})]),
            _msg_assistant(None, t0 + timedelta(seconds=60),
                           [_Call("terminal", {"command": "npm run build"},
                                  {"ok": True, "success": True})]),
            _msg_assistant("先處理 breaking change 清單…", t0 + timedelta(seconds=90))]
    return [[], _run_session(sid, "WIP：Tailwind v4 升級", MODELS[2],
                             t0, None, None, msgs)]


def _tpl_pruned(rng, t0, sid):
    # the "missing end" shape: sessions row carries a clean end_reason but
    # the transcript is gone -> no positive completion evidence -> status
    # unknown (iron law 1: never defaulted to done), and no terminal event
    # -> excluded from duration.count. Covers the by_status 4th bucket
    # (R-T3-1 footnote).
    return [[], _run_session(sid, "(transcript 已修剪的歷史 run)", MODELS[0],
                             t0, None, "cli_close", [])]


def _tpl_declared(rng, t0, sid):
    """The declared-only run (its own home/dataset). No fingerprints: the
    methodology comes ONLY from the declared channel the seed command
    passes to import_home -> evidence 'declared:kanban', methodology None
    (§Declared + §Resolution)."""
    dur = rng.uniform(10 * 60, 80 * 60)
    end = t0 + timedelta(seconds=dur)
    msgs = [_msg_user("整理這週的kanban 停止卡並結算", t0),
            _msg_assistant(None, t0 + timedelta(seconds=20),
                           [_Call("search_files", {"pattern": "kanban"},
                                  {"ok": True, "matches": 4})]),
            _msg_assistant(None, t0 + timedelta(seconds=50),
                           [_Call("write_file", {"path": "notes/weekly.md"},
                                  {"ok": True})]),
            _msg_assistant("週報與結算清單寫好了。", end)]
    return [[], _run_session(sid, "週報整理（kanban 宣告方法論）", MODELS[2],
                             t0, end, "cli_close", msgs)]


TEMPLATES = [_tpl_sdd_full, _tpl_sdd_quick, _tpl_plain_dev, _tpl_non_dev,
             _tpl_failed, _tpl_wip, _tpl_pruned]


# ----------------------------------------------------------------- home builder


def _write_home(path: Path, sessions: list[dict]) -> Path:
    """Materialize a real-format Hermes home: <path>/state.db (+ the
    sessions/ mirror dir real homes carry — sources reads nothing from it)."""
    path.mkdir(parents=True, exist_ok=True)
    (path / "sessions").mkdir(exist_ok=True)
    (path / "state.db").unlink(missing_ok=True)  # the generator owns its homes
    con = sqlite3.connect(path / "state.db")
    con.execute(_SESSIONS_DDL)
    con.execute(_MESSAGES_DDL)
    call_seq = 0
    for s in sessions:
        rows = []  # (role, content, tool_name, tool_call_id, tool_calls, ts)
        n_calls = 0
        for m in s["messages"]:
            ts = m["ts"].timestamp()
            if m["role"] == "user":
                rows.append(("user", m["content"], None, None, None, ts))
            else:
                tc_json = None
                if m["calls"]:
                    entries = []
                    for c in m["calls"]:
                        call_seq += 1
                        cid = f"call_demo{call_seq:06d}"
                        args = c.arguments
                        entries.append({
                            "id": cid, "call_id": cid, "type": "function",
                            "function": {
                                "name": c.name,
                                "arguments": json.dumps(
                                    args, ensure_ascii=False)
                                if isinstance(args, (dict, list))
                                else (args if args is not None else ""),
                            },
                        })
                        if c.result is not None:
                            # verified real shape: the result row rides the
                            # same session, timestamped right after the call
                            rows.append(("tool", json.dumps(
                                c.result, ensure_ascii=False),
                                c.name, cid, None, ts + 0.5))
                    n_calls += len(m["calls"])
                    tc_json = json.dumps(entries, ensure_ascii=False)
                rows.append(("assistant", m["content"], None, None, tc_json, ts))
        con.execute(
            "INSERT INTO sessions (id, source, parent_session_id, started_at,"
            " ended_at, end_reason, model, title, message_count,"
            " tool_call_count, archived, hidden)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0)",
            (s["id"], "subagent" if s.get("parent") else "oneshot",
             s.get("parent"), s["started_at"].timestamp(),
             s["ended_at"].timestamp() if s["ended_at"] else None,
             s.get("end_reason"), s.get("model"), s.get("title"),
             len(rows), n_calls))
        for role, content, tool_name, tcid, tc, ts in rows:
            con.execute(
                "INSERT INTO messages (session_id, role, content, tool_name,"
                " tool_call_id, tool_calls, timestamp) VALUES (?,?,?,?,?,?,?)",
                (s["id"], role, content, tool_name, tcid, tc, ts))
    con.commit()
    con.close()
    return path


def build_home(path: Path, seed_value: int = DEFAULT_SEED,
               count: int = DEFAULT_COUNT) -> list[dict]:
    """Synthesize the MAIN demo home at `path`; returns the session list
    (also on disk — the importer re-reads state.db, nothing is passed
    in-memory: the door reads a real file, honest provenance)."""
    rng = random.Random(seed_value)
    starts = sorted(rng.uniform(0, (_SPAN - timedelta(hours=2)).total_seconds())
                    for _ in range(count))
    sessions: list[dict] = []
    for i, off in enumerate(starts):
        tpl = TEMPLATES[i % len(TEMPLATES)]
        t0 = _ANCHOR_START + timedelta(seconds=off)
        children, run_main = tpl(rng, t0, f"demo-{seed_value}-r{i + 1:02d}")
        sessions.extend(children)
        sessions.append(run_main)
    _write_home(path, sessions)
    return sessions


def build_declared_home(path: Path, seed_value: int = DEFAULT_SEED) -> list[dict]:
    """The one declared-only run lives in its own home (dataset-granular
    declared channel — see module docstring)."""
    rng = random.Random(seed_value + 1)
    t0 = _ANCHOR_START + timedelta(seconds=rng.uniform(0, (_SPAN - timedelta(hours=2)).total_seconds()))
    _, run_main = _tpl_declared(rng, t0, f"demo-{seed_value}-declared")
    _write_home(path, [run_main])
    return [run_main]


def _slug(dataset_id: str) -> str:
    return dataset_id.replace(":", "_").replace("/", "_")


def dataset_ids(seed_value: int) -> tuple[str, str]:
    """(main, declared) dataset ids — both carry the anchored `demo:`
    prefix the query.py probe matches (grammar, design §4)."""
    return (f"{SYNTHETIC_DATASET_PREFIX}{seed_value}",
            f"{SYNTHETIC_DATASET_PREFIX}{seed_value}:declared")


def resolve_store(arg: str | Path | None) -> Path:
    """Same rule as the importer CLI: a directory (or extension-less path)
    gets `argus.db` inside it; default $ARGUS_DATA else ./argus-data."""
    import os
    if arg is None:
        arg = os.environ.get("ARGUS_DATA", "./argus-data")
    p = Path(arg)
    if p.is_dir() or not p.suffix:
        p = p / "argus.db"
    return p


def seed(store_arg: str | Path | None = None, *, seed_value: int = DEFAULT_SEED,
         count: int = DEFAULT_COUNT) -> dict:
    """Generate + import the demo corpus through the real door. Returns an
    honest summary (dataset ids, per-dataset dispositions, home paths)."""
    db_path = resolve_store(store_arg)
    homes_root = db_path.parent / "demo-homes"
    main_ds, decl_ds = dataset_ids(seed_value)
    home_main = homes_root / _slug(main_ds)
    home_decl = homes_root / _slug(decl_ds)
    build_home(home_main, seed_value, count)
    build_declared_home(home_decl, seed_value)
    store = Store(db_path)
    try:
        # declared={} pins the main import against stray declared.toml
        # files: the demo corpus must be reproducible from (seed, count)
        # alone. The declared run's map keys ITS OWN dataset id only.
        res_main = import_home(store, home_main, dataset_id=main_ds,
                               declared={})
        res_decl = import_home(store, home_decl, dataset_id=decl_ds,
                               declared={decl_ds: DEMO_DECLARED_METHODOLOGY})
        s = stats_view(store)
    finally:
        store.close()
    return {
        "store": str(db_path),
        "seed": seed_value,
        "count": count,
        "homes": {"main": str(home_main), "declared": str(home_decl)},
        "datasets": {"main": res_main, "declared": res_decl},
        "synthetic_datasets": s["synthetic_datasets"],
        "totals": s["totals"],
    }


# -------------------------------------------------------------------- verify


def format_stats_table(s: dict) -> str:
    """The console answer: totals / statuses / methodologies / duration /
    window / synthetic list, computed ONLY from the stats dict."""
    t = s["totals"]
    by = t["by_status"]
    d = s["duration"]
    w = s["window"]

    def dur(ms):
        if ms is None:
            return "Not available"
        m = ms / 60000
        return f"{m:.1f} min" if m < 90 else f"{m / 60:.1f} h"

    meth = sorted(s["by_methodology"].items(), key=lambda kv: (-kv[1], kv[0]))
    lines = [
        "ARGUS DEMO STATS (via /stats aggregation — stats_view)",
        f"  runs              : {t['runs']}",
        f"  by_status         : done {by.get('done', 0)} | failed {by.get('failed', 0)}"
        f" | running {by.get('running', 0)} | unknown {by.get('unknown', 0)}"
        f"  (sum == runs: {sum(by.values()) == t['runs']})",
        f"  by_methodology    : " + " | ".join(f"{k} {v}" for k, v in meth),
        f"  duration          : avg {dur(d['avg_ms'])} | p50 {dur(d['p50_ms'])}"
        f" | count {d['count']}/{t['runs']} runs 計入",
        f"  window            : {w['since']}  ->  {w['until']}",
        f"  synthetic_datasets: {', '.join(s['synthetic_datasets']) or '(none — real store)'}",
    ]
    return "\n".join(lines)


def verify(store_arg: str | Path | None = None, *, seed_value: int = DEFAULT_SEED,
           count: int = DEFAULT_COUNT, keep: bool = False) -> dict:
    """seed into a fresh (temp unless --store given) store -> stats_view ->
    print the table. Proves generator+door+aggregation agree."""
    import shutil
    temp_root = None
    if store_arg is None:
        temp_root = Path(tempfile.mkdtemp(prefix="argus-demo-verify-"))
        store_arg = temp_root / "argus-data"
    summary = seed(store_arg, seed_value=seed_value, count=count)
    store = Store(resolve_store(store_arg))
    try:
        stats = stats_view(store)
    finally:
        store.close()
    print(format_stats_table(stats))
    print(json.dumps({k: summary[k] for k in
                      ("store", "datasets", "homes")}, ensure_ascii=False,
                     default=str))
    if temp_root is not None and not keep:
        shutil.rmtree(temp_root, ignore_errors=True)
    return stats


# ------------------------------------------------------------------------ CLI


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(prog="argus.demo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("seed", help="synthesize + import the demo corpus")
    sp.add_argument("dir", nargs="?", default=None,
                    help="store directory (holds argus.db + demo-homes/)")
    sp.add_argument("--store", default=None,
                    help="explicit store path (file or dir)")
    sp.add_argument("--count", type=int, default=DEFAULT_COUNT,
                    help=f"top-level runs in the main home (default {DEFAULT_COUNT})")
    sp.add_argument("--seed", type=int, default=DEFAULT_SEED,
                    help="timestamp-spread seed (default 42)")
    vp = sub.add_parser("verify", help="seed a temp store, print the stats table")
    vp.add_argument("--store", default=None)
    vp.add_argument("--count", type=int, default=DEFAULT_COUNT)
    vp.add_argument("--seed", type=int, default=DEFAULT_SEED)
    vp.add_argument("--keep", action="store_true",
                    help="with --store: leave the seeded store in place")
    args = ap.parse_args(argv)
    if args.cmd == "seed":
        out = seed(args.store or args.dir, seed_value=args.seed,
                   count=args.count)
        print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
        return out
    return verify(args.store, seed_value=args.seed, count=args.count,
                  keep=args.keep)


if __name__ == "__main__":
    main(sys.argv[1:])
