"""Argus sources reader: raw Hermes-home data -> neutral Run objects (read-only).

Usage (library): list_runs(home) / get_run_detail(home, session_id) /
iter_jsonl(path).  Hermes home defaults to $HERMES_HOME else ~/.hermes
(plan constraint; tests pass fixture homes explicitly).

Hard rules inherited from the plan and probe.py:
- state.db is opened ONLY via sqlite `mode=ro` URI behind an `is_file()` gate
  (pattern proven in probe.py:57-69); transcripts are opened in text mode and
  never written.  A home with no state.db yields [] — nothing is created.
- Streaming only: jsonl files are read line-by-line via iter_jsonl with the
  MAX_LINES per-file cap; whole-file reads are never used.
- Status honesty (controller rulings, .superpowers/sdd/task-3-brief.md +
  progress.md Task 1 log): a run's status comes from the session's OWN
  completion state in the transcript (a gpt turn with no pending tool_calls
  at EOF, or an explicit ``completed`` flag) — never a vacuous "all stages
  done" over an empty stage list; "unknown" is used whenever not derivable.

SCHEMA SOURCE: no real host data was available in the sandbox, so every
schema fact below is pinned to the SYNTHETIC schema defined by
tests/conftest.py + fixtures/probe-report-synthetic.json, isolated in the
single `_mapping` dict and tagged `# UNVERIFIED`.  At the deferred real-data
checkpoint (fixtures/README.md), re-run `python3 -m argus.probe fixtures/real`
and reconcile each value here; only this module should need edits.
"""

import json
import sqlite3
from pathlib import Path
from typing import Iterator

from .probe import default_home
from .trace import Run, Stage, ToolCall, Worker

MAX_LINES = 200_000  # per-file streaming cap, pinned by the plan (probe.py:22 parity)

# Every schema assumption lives here. Values are the synthetic-schema facts;
# each needs confirming against a real home at the deferred checkpoint.
_mapping = {
    # --- state.db layout (where to verify: fixtures/real/state.db via
    #     `python3 -m argus.probe fixtures/real` -> state_db.tables /
    #     sessions_columns in fixtures/probe-report.json) ---
    "state_db_file": "state.db",          # UNVERIFIED — probe-report state_db.exists
    "sessions_table": "sessions",         # UNVERIFIED — probe-report tables list
    "id_column": "id",                    # UNVERIFIED — PRAGMA table_info(sessions)
    "parent_id_column": "parent_id",      # UNVERIFIED — PRAGMA table_info(sessions)
    "created_at_column": "created_at",    # UNVERIFIED — PRAGMA table_info(sessions)
    # (top-level test lives in list_runs: parent_id IS NULL — UNVERIFIED: the real
    #  marker may instead be a kind column or sentinel parent id; check at checkpoint.)
    # --- transcripts (verify: ls fixtures/real/sessions at checkpoint) ---
    "transcripts_dir": "sessions",              # UNVERIFIED — fixtures/README.md layout
    "transcript_name_for_id": "*_{session_id}.jsonl",  # UNVERIFIED — README shows
    #   YYYYMMDD_<id>.jsonl; real naming may differ (uuid-only, nested dirs, ...).
    "transcript_name_bare": "{session_id}.jsonl",  # UNVERIFIED — bare-<id> fallback
    #   in _transcript_path when the glob finds nothing.
    # --- jsonl line grammar (verify: first lines of fixtures/real/sessions/*.jsonl;
    #     synthetic grammar is DEFINED in tests/conftest.py) ---
    "role_key": "role",                   # UNVERIFIED
    "user_roles": ("user", "human"),      # UNVERIFIED — probe sample showed "gpt" only
    "gpt_roles": ("gpt", "assistant"),    # UNVERIFIED — mirrors probe.py:127
    "content_key": "content",             # UNVERIFIED
    "ts_key": "ts",                       # UNVERIFIED — real exports may use "timestamp"
    "model_key": "model",                 # UNVERIFIED
    "completed_key": "completed",         # UNVERIFIED — ruling: use if it exists in real data
    "tool_calls_key": "tool_calls",       # UNVERIFIED — entries: str name OR dict
    "call_name_key": "name",              # UNVERIFIED
    "call_ok_key": "ok",                  # UNVERIFIED — explicit per-call bool
    #   (dict call entry, or inside its result dict).
    "call_result_key": "result",          # UNVERIFIED — inline results; real format may
    #                                          split results into separate lines.
    "result_child_id_key": "session_id",  # UNVERIFIED
    "result_status_key": "status",        # UNVERIFIED
    "result_summary_key": "summary",      # UNVERIFIED
    "delegate_tool_name": "delegate_task",  # UNVERIFIED — only marker probe saw
    # --- result status vocabulary (Review-Focus: never done on absent evidence) ---
    "status_map": {                        # UNVERIFIED — real payload wording unknown
        "completed": "done", "success": "done", "done": "done",
        "failed": "failed", "interrupted": "failed", "timed_out": "failed",
        "running": "running",
    },
    "fail_text_markers": ("interrupted", "timed_out", "timed out", "failed"),
    #   UNVERIFIED — substring scan of free-text results (probe.py counts marker
    #   lines by substring too); check against real delegate_task result text.
    # --- caps (brief-pinned) ---
    "max_list_runs": 100,
    "max_tools_per_worker": 500,          # cap; Worker.tools_total carries the real
    #   count so the frontend can render "+N more" (Review-Focus line 2).
}

# brief-pinned guard: iter_jsonl must cap at exactly this
assert MAX_LINES == 200_000


class UnknownSession(KeyError):
    """session_id not present in state.db (or the db is unreadable).

    Task 5 maps this to HTTP 404; it must never surface as a 500.
    """


class _JsonlStream:
    """Line-by-line jsonl iterator with skip/truncate accounting.

    Returned by iter_jsonl(); satisfies Iterator[dict] and exposes .bad_lines
    / .truncated / .lines_seen once fully consumed.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self.bad_lines = 0
        self.truncated = False
        self.lines_seen = 0

    def __iter__(self) -> Iterator[dict]:
        return self._run()

    def __next__(self) -> dict:  # supports direct next() before full iteration
        if self._gen is None:
            self._gen = self._run()
        return next(self._gen)

    _gen = None

    def _run(self) -> Iterator[dict]:
        # builtins.open (not Path.open): tests monkeypatch it to prove
        # streaming-only; io.Path.open would bypass the patch.
        with open(self.path, "r", encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh):
                if i >= MAX_LINES:
                    self.truncated = True
                    return
                self.lines_seen = i + 1
                try:
                    obj = json.loads(line)
                except (json.JSONDecodeError, ValueError):
                    self.bad_lines += 1
                    continue
                if isinstance(obj, dict):
                    yield obj
                else:
                    self.bad_lines += 1


def iter_jsonl(path) -> Iterator[dict]:
    """Stream one jsonl file: dict lines only, bad lines skipped+counted,
    capped at MAX_LINES per file. Never reads the whole file."""
    return _JsonlStream(Path(path))


# --------------------------------------------------------------- state.db


def _connect_ro(home: Path):
    """Read-only sqlite connection behind the is_file() gate (probe.py:57-69
    pattern); returns None when the db is absent — never creates it."""
    db = home / _mapping["state_db_file"]
    if not db.is_file():
        return None
    # as_uri() percent-encodes; plain f-string breaks on spaces/special chars.
    return sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)


def _query_sessions(home: Path) -> list[tuple]:
    """All sessions as (id, parent_id, created_at); raises sqlite3.Error on a
    corrupt/unreadable db — callers decide how graceful that is."""
    con = _connect_ro(home)
    if con is None:
        return []
    try:
        sql = (
            f"SELECT \"{_mapping['id_column']}\", \"{_mapping['parent_id_column']}\", "
            f"\"{_mapping['created_at_column']}\" FROM \"{_mapping['sessions_table']}\""
        )
        return con.execute(sql).fetchall()
    finally:
        con.close()


# ------------------------------------------------------------- transcripts


def _transcript_path(home: Path, session_id: str) -> Path | None:
    sess_dir = home / _mapping["transcripts_dir"]
    if not sess_dir.is_dir():
        return None
    matches = sorted(
        sess_dir.glob(_mapping["transcript_name_for_id"].format(session_id=session_id))
    )
    if matches:
        return matches[0]
    fallback = sess_dir / _mapping["transcript_name_bare"].format(session_id=session_id)  # UNVERIFIED naming fallback
    return fallback if fallback.is_file() else None


def _trunc(text: str | None, limit: int) -> str | None:
    if not text:
        return None
    text = " ".join(str(text).split())
    return text[:limit]


def _analyze_transcript(path: Path) -> dict:
    """Single streaming pass: main-agent view of one session transcript.

    Returns {status, title, model, tools, tools_total, delegates, started_ts,
    ended_ts}.
    status derivation (controller ruling):
      - last gpt turn still has tool_calls without results at EOF -> running
      - any explicit completed flag, or a gpt turn with no pending calls
        at EOF -> done
      - no gpt turn at all -> unknown  (honest; never a fabricated done)
    """
    k = _mapping
    status, model = "unknown", None
    first_user, title = None, None
    tools: list[ToolCall] = []
    tools_total = 0  # every tool call seen, incl. those past the cap
    delegates: list = []  # one entry per delegate_task call, in order
    started_ts = ended_ts = None
    saw_gpt = pending = explicit_done = False
    cap = k["max_tools_per_worker"]

    for obj in iter_jsonl(path):
        role = obj.get(k["role_key"])
        ts = obj.get(k["ts_key"])
        if ts:
            started_ts = started_ts or ts
            ended_ts = ts
        if obj.get(k["completed_key"]) is True:
            explicit_done = True
        if role in k["user_roles"] and first_user is None:
            content = obj.get(k["content_key"])
            if isinstance(content, str):
                first_user = content
        elif role in k["gpt_roles"]:
            saw_gpt = True
            if obj.get(k["model_key"]):
                model = obj[k["model_key"]]
            pending = False
            for call in obj.get(k["tool_calls_key"]) or []:
                if isinstance(call, str):
                    name, result, ok = call, None, True
                    # bare marker line (probe.py-style); result unknown ->
                    # treated as pending for completion derivation, ok=True is
                    # the only bool ToolCall can carry. UNVERIFIED in real data.
                elif isinstance(call, dict):
                    name = call.get(k["call_name_key"]) or "tool"
                    result = call.get(k["call_result_key"])
                    ok = call.get(k["call_ok_key"])
                    if ok is None:
                        ok = bool(result.get(k["call_ok_key"], True)) if isinstance(result, dict) else result is not None
                else:
                    continue
                if name == k["delegate_tool_name"]:
                    delegates.append(result)
                tools_total += 1  # real count BEFORE the cap (Worker.tools_total)
                if len(tools) < cap:
                    tools.append(ToolCall(name=str(name), ok=bool(ok), ts=ts))
                if result is None:
                    pending = True
        # other roles (system/tool splits, ...) — not in synthetic grammar. UNVERIFIED.

    title = _trunc(first_user, 120)
    if pending and not explicit_done:
        status = "running"
    elif explicit_done or saw_gpt:
        status = "done"
    else:
        status = "unknown"
    return {
        "status": status,
        "title": title,
        "goal": _trunc(first_user, 500),
        "model": model,
        "tools": tools,
        "tools_total": tools_total,
        "delegates": delegates,
        "started_ts": started_ts,
        "ended_ts": ended_ts,
    }


def _main_stage(session_id: str, info: dict, started: str | None) -> Stage:
    return Stage(
        name="main",
        kind="other",
        status=info["status"],
        started=info["started_ts"] or started,
        ended=info["ended_ts"],
        worker=Worker(
            session_id=session_id,
            model=info["model"],
            goal=info["goal"],
            tools=info["tools"],
            tools_total=info.get("tools_total", len(info["tools"])),
            status=info["status"],
        ),
    )


def _delegate_result_view(result) -> dict:
    """Normalize a delegate_task result (dict payload or free text)."""
    k = _mapping
    out = {"child_id": None, "mapped_status": None, "summary": None, "text": ""}
    if isinstance(result, dict):
        out["child_id"] = result.get(k["result_child_id_key"])
        raw = result.get(k["result_status_key"])
        if isinstance(raw, str):
            out["mapped_status"] = k["status_map"].get(raw.strip().lower())
        s = result.get(k["result_summary_key"])
        out["summary"] = _trunc(s, 500) if isinstance(s, str) else None
        out["text"] = " ".join(str(v).lower() for v in result.values())
    elif isinstance(result, str):
        out["summary"] = _trunc(result, 500)
        out["text"] = result.lower()
    return out


def _resolve_child(home: Path, view: dict) -> dict:
    """Status/goal cascade for one delegate stage (Review-Focus lines 3+5):
    failure text or status wins; else the structured result status (done only
    WITH a summary — never mark a worker done on absent summary); else the
    child transcript's own completion state; else unknown. No exceptions when
    the child transcript is missing."""
    if any(m in view["text"] for m in _mapping["fail_text_markers"]):
        status = "failed"
    elif view["mapped_status"] and not (
        view["mapped_status"] == "done" and not view["summary"]
    ):
        status = view["mapped_status"]
    else:
        status = None

    child_id = view["child_id"]
    goal = model = None
    child_tools: list[ToolCall] = []
    child_tools_total = 0
    if child_id:
        path = _transcript_path(home, child_id)
        if path is not None:
            cinfo = _analyze_transcript(path)
            goal, model, child_tools = cinfo["goal"], cinfo["model"], cinfo["tools"]
            child_tools_total = cinfo.get("tools_total", len(child_tools))
            if status is None:
                status = cinfo["status"]
    if status is None:
        status = "unknown"
    return {"child_id": child_id, "status": status, "goal": goal,
            "model": model, "tools": child_tools, "tools_total": child_tools_total}


def _run_row(home: Path, session_id: str, created_at,
             *, detail_children: list[str] | None = None) -> Run:
    path = _transcript_path(home, session_id)
    if path is not None:
        info = _analyze_transcript(path)
    else:
        # honest empty: db row exists, transcript absent
        info = {"status": "unknown", "title": None, "goal": None, "model": None,
                "tools": [], "tools_total": 0, "delegates": [],
                "started_ts": None, "ended_ts": None}
    run = Run(
        session_id=session_id,
        title=info["title"],
        started=created_at,  # db created_at — honest regardless of transcript state
        methodology="unrecognized",
        stages=[_main_stage(session_id, info, created_at)],
    )
    if detail_children is not None:
        # get_run_detail: additionally fill delegate_task calls as stages.
        pool = list(detail_children)
        for result in info["delegates"]:
            view = _delegate_result_view(result)
            if not view["child_id"] and pool:
                # linkable via db parent_id only (first unconsumed child)
                view["child_id"] = pool.pop(0)
            r = _resolve_child(home, view)
            stage = Stage(
                name="",  # Task 4 classify() sets it from the child goal
                kind="other",
                status=r["status"],
                started=None,  # delegate call ts not carried in result payload (synthetic)
                ended=None,
                worker=Worker(
                    session_id=view["child_id"],
                    model=r["model"],
                    goal=r["goal"],
                    summary=view["summary"],
                    tools=r["tools"],
                    tools_total=r["tools_total"],
                    status=r["status"],
                ),
            )
            run.stages.append(stage)
    return run


# ------------------------------------------------------------ public API


def list_runs(home=None) -> list[Run]:
    """One Run per TOP-LEVEL session, newest first, capped at 100.

    methodology='unrecognized' (Task 4's classify() upgrades it); each row
    carries exactly one stage for the MAIN agent — no child fan-out here, and
    no vacuous 'done': status comes from the transcript's completion state
    (controller ruling).  Corrupt/missing state.db -> [] (graceful, never a
    raise, never a write).
    """
    home = Path(home).expanduser() if home is not None else default_home()
    try:
        rows = _query_sessions(home)
    except sqlite3.Error:
        return []
    top = [(sid, created) for sid, pid, created in rows if pid is None]  # UNVERIFIED top-level rule
    top.sort(key=lambda r: (r[1] or "", str(r[0])), reverse=True)  # UNVERIFIED:
    #  real homes may order by rowid/updated_at instead
    return [_run_row(home, sid, created)
            for sid, created in top[: _mapping["max_list_runs"]]]


def get_run_detail(home=None, session_id: str = None) -> Run:
    """Full view of one session: main stage PLUS a Stage(kind='other') per
    delegate_task call, with the child Worker linked by result payload id or
    db parent_id (session_id None when not linkable; status unknown when the
    child transcript is missing). Child tools capped at 500.

    Raises UnknownSession (KeyError subclass) for ids absent from state.db or
    when the db cannot be read — Task 5 turns that into a 404, never a 500.
    """
    home = Path(home).expanduser() if home is not None else default_home()
    try:
        rows = _query_sessions(home)
    except sqlite3.Error as exc:
        raise UnknownSession(f"state.db unreadable: {exc}") from exc
    for sid, pid, created in rows:
        if sid == session_id:
            children = [csid for csid, cpid, _ in sorted(
                rows, key=lambda r: (r[2] or "", str(r[0]))
            ) if cpid == session_id]
            return _run_row(home, sid, created, detail_children=children)
    raise UnknownSession(session_id)
