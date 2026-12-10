"""Argus sources reader v2: REAL Hermes state.db -> neutral Run objects (read-only).

Usage (library): list_runs(home) / get_run_detail(home, session_id).
Hermes home defaults to $HERMES_HOME else ~/.hermes (plan constraint; tests
pass fixture homes explicitly).

v0.0.1.1 reconciliation (plan .superpowers/sdd/v0011-task-1-brief.md): every
session transcript lives ONLY in state.db (`sessions` + `messages` tables),
measured 2026-11-30 against hermes-agent main @ git.14c58b5 via
fixtures/real/state.db + fixtures/real/probe-report.json.  The v0.0.1
sessions/*.jsonl read path and iter_jsonl are RETIRED — post-flush homes may
not even have those files (they hold only the gateway routing mirror and
request dumps now).

Hard rules:
- state.db is opened ONLY via sqlite `mode=ro` URI behind an `is_file()` gate
  (pattern proven in probe.py:57-69).  A home with no state.db yields [] —
  nothing is created.
- Status honesty (controller rulings): "done" requires positive completion
  evidence (clean end_reason over non-empty transcript, or a mapped
  completed result entry); "unknown" is used whenever not derivable — never a
  fabricated done, including over malformed delegate payloads (Review Focus).
- Malformed JSON anywhere in the db (tool_calls, delegate results) degrades
  to one skipped row / unknown stage + a line appended to WARNINGS (module
  ledger, reset by each public call) — never a crash.
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ..probe import default_home
from ..trace import Run, Stage, ToolCall, Worker

runtime_id = "hermes"

# Every schema fact lives here, each cited to the 2026-11-30 real-data probe
# (fixtures/real/state.db, git-ignored; report in fixtures/real/probe-report.json).
# The v0.0.1 `# UNVERIFIED` quarantine is cleared: layout facts are now
# VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited).
_mapping = {
    # --- state.db layout (PRAGMA table_info against fixtures/real/state.db) ---
    "state_db_file": "state.db",       # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "sessions_table": "sessions",      # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "messages_table": "messages",      # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    # sessions columns (probe: PRAGMA table_info(sessions))
    "id_column": "id",                 # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "parent_id_column": "parent_session_id",  # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "created_at_column": "started_at",  # REAL epoch seconds (VERIFIED@hermes main git.14c58b5 2026-11-30 probe)
    "ended_at_column": "ended_at",     # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "end_reason_column": "end_reason",  # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "title_column": "title",           # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "model_column": "model",           # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "archived_column": "archived",     # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "hidden_column": "hidden",         # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    # top-level run rule: parent_session_id IS NULL AND archived=0 AND
    # hidden=0, ordered started_at DESC.
    "child_source_value": "subagent",  # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: delegate children)
    # --- messages columns ---
    "msg_id_column": "id",             # INTEGER AUTOINCREMENT; row order == id (VERIFIED@hermes main git.14c58b5 2026-11-30 probe)
    "msg_session_column": "session_id",  # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "msg_role_column": "role",         # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "msg_content_column": "content",   # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "msg_tool_name_column": "tool_name",  # set on role='tool' rows (VERIFIED@hermes main git.14c58b5 2026-11-30 probe)
    "msg_tool_call_id_column": "tool_call_id",  # links result row -> call id (VERIFIED@hermes main git.14c58b5 2026-11-30 probe)
    "msg_tool_calls_column": "tool_calls",  # JSON array on assistant rows (VERIFIED@hermes main git.14c58b5 2026-11-30 probe)
    "msg_ts_column": "timestamp",      # REAL epoch (VERIFIED@hermes main git.14c58b5 2026-11-30 probe)
    # --- session_model_usage table (v0.0.8 T1, owner ruling 1B) ---
    "usage_table": "session_model_usage",  # VERIFIED@2026-12-04 PRAGMA table_info against /root/replay-home/state.db
    "usage_session_column": "session_id",  # VERIFIED@2026-12-04 (same probe; PK half)
    "usage_model_column": "model",         # VERIFIED@2026-12-04 (PK half — one row per (session, model))
    "usage_provider_column": "billing_provider",  # VERIFIED@2026-12-04 (sort tiebreak half)
    "usage_source_column": "cost_source",  # VERIFIED@2026-12-04 (nullable TEXT)
    # the canonical run_status `usage` keys == these column names 1:1
    "usage_token_columns": ("input_tokens", "output_tokens",
                            "cache_read_tokens", "cache_write_tokens",
                            "reasoning_tokens"),  # VERIFIED@2026-12-04 INTEGER
    "usage_cost_columns": ("estimated_cost_usd", "actual_cost_usd"),  # VERIFIED@2026-12-04 REAL
    "role_user": "user",               # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: roles user|assistant|tool|system)
    "role_assistant": "assistant",     # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "role_tool": "tool",               # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    # --- tool_calls entry grammar (probe: messages.tool_calls samples) ---
    "call_id_keys": ("id", "call_id"),  # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: both keys present, equal)
    "call_func_key": "function",       # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "call_name_key": "name",           # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "call_args_key": "arguments",      # JSON-STRING (VERIFIED@hermes main git.14c58b5 2026-11-30 probe)
    "args_excerpt_len": 200,           # ToolCall.args = first 200 chars (v0.0.1.1 plan constraint)
    "delegate_tool_name": "delegate_task",  # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    # --- delegate result payload (probe: real results[] sample) ---
    "result_results_key": "results",   # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: results[] per task_index; NO child session id inside)
    "result_index_key": "task_index",  # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "result_status_key": "status",     # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "result_summary_key": "summary",   # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "result_model_key": "model",       # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    "result_goal_key": "goal",         # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: arguments.tasks[].goal)
    "result_tasks_key": "tasks",       # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe-report cited)
    # --- status vocabulary ---
    "status_map": {
        "completed": "done",           # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: only value ever observed)
        # UNVERIFIED — seen: only completed + agent_close/cli_close in the
        # 2026-11-30 probe; reconcile at v0.0.2.  Vocabulary carried from
        # v0.0.1 (README checklist); behaviour unchanged.
        "failed": "failed",            # UNVERIFIED
        "interrupted": "failed",       # UNVERIFIED
        "timed_out": "failed",         # UNVERIFIED
        "running": "running",          # UNVERIFIED — no failing/running sample in the probe db; vocabulary kept from v0.0.1 (README checklist)
    },
    "end_reason_map": {
        "cli_close": "done",           # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: top-level sessions)
        "agent_close": "done",         # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: delegate children)
    },
    "fail_text_markers": ("interrupted", "timed_out", "timed out", "failed",
                          "crashed", "error"),
    #   UNVERIFIED — only 'completed'/'agent_close'/'cli_close' observed; the
    #   wording of failing end_reason/result statuses has no real sample yet
    #   (README checklist).
    # --- caps (brief-pinned) ---
    "max_list_runs": 100,               # Argus policy constant (not Hermes schema)
    "max_tools_per_worker": 500,       # cap; Worker.tools_total carries the real count. Argus policy constant (not Hermes schema)
    # --- cache-stamp path only (plugin_api._stamp); NOT a data source anymore ---
    "transcripts_dir": "sessions",     # VERIFIED@hermes main git.14c58b5 (2026-11-30 probe: dir exists, holds gateway mirror + request dumps)
}

# Per-call warning ledger: public functions clear it on entry and append
# honest lines while degrading (malformed rows, unusable delegate payloads).
WARNINGS: list[str] = []


def _warn(msg: str) -> None:
    WARNINGS.append(msg)


class UnknownSession(KeyError):
    """session_id not present in state.db (or the db is unreadable).

    Task 5 maps this to HTTP 404; it must never surface as a 500.
    """


# --------------------------------------------------------------- state.db


def _connect_ro(home: Path):
    """Read-only sqlite connection behind the is_file() gate (probe.py:57-69
    pattern); returns None when the db is absent — never creates it."""
    db = home / _mapping["state_db_file"]
    if not db.is_file():
        return None
    # as_uri() percent-encodes; plain f-string breaks on spaces/special chars.
    return sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)


def _rows_to_dicts(cur):
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


def _query_sessions(home: Path) -> list[dict]:
    """ALL session rows as dicts keyed by the canonical names
    sid/parent/started/ended/end_reason/archived/hidden/title/model; raises
    sqlite3.Error on a corrupt/unreadable db — callers decide how graceful
    that is.  CHECKPOINT-RECONCILIATION: dashboard/plugin_api.py's salvage
    path mirrors this row shape and the top-level rule."""
    k = _mapping
    con = _connect_ro(home)
    if con is None:
        return []
    try:
        sql = (
            f'SELECT "{k["id_column"]}" AS sid, '
            f'"{k["parent_id_column"]}" AS parent, '
            f'"{k["created_at_column"]}" AS started, '
            f'"{k["ended_at_column"]}" AS ended, '
            f'"{k["end_reason_column"]}" AS end_reason, '
            f'"{k["archived_column"]}" AS archived, '
            f'"{k["hidden_column"]}" AS hidden, '
            f'"{k["title_column"]}" AS title, '
            f'"{k["model_column"]}" AS model '
            f'FROM "{k["sessions_table"]}"'
        )
        return _rows_to_dicts(con.execute(sql))
    finally:
        con.close()


def _query_messages(home: Path, session_id: str) -> list[dict]:
    """One session's transcript rows, chronological (id ASC — AUTOINCREMENT
    insert order, the verified ordering column)."""
    k = _mapping
    con = _connect_ro(home)
    if con is None:
        return []
    try:
        sql = (
            f'SELECT "{k["msg_id_column"]}" AS mid, '
            f'"{k["msg_role_column"]}" AS role, '
            f'"{k["msg_content_column"]}" AS content, '
            f'"{k["msg_tool_name_column"]}" AS tool_name, '
            f'"{k["msg_tool_call_id_column"]}" AS tool_call_id, '
            f'"{k["msg_tool_calls_column"]}" AS tool_calls, '
            f'"{k["msg_ts_column"]}" AS ts '
            f'FROM "{k["messages_table"]}" '
            f'WHERE "{k["msg_session_column"]}" = ? '
            f'ORDER BY "{k["msg_id_column"]}" ASC'
        )
        return _rows_to_dicts(con.execute(sql, (session_id,)))
    finally:
        con.close()


# ------------------------------------------------------------- derivation


def _iso(ts) -> str | None:
    """REAL epoch seconds -> ISO 8601 UTC at the sources edge (the API has
    always carried ISO strings; the db stores floats)."""
    if ts is None:
        return None
    if isinstance(ts, str):
        return ts
    try:
        return datetime.fromtimestamp(float(ts), timezone.utc).isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _norm(text) -> str:
    return " ".join(str(text).split()) if text else ""


def _excerpt(text, limit: int) -> str | None:
    if not text:
        return None
    return _norm(text)[:limit]


def _parse_json(text, what: str, sid: str):
    """(value, ok): never raises; a failure appends one honest warning."""
    if text is None:
        return None, False
    if isinstance(text, (dict, list)):
        return text, True
    try:
        return json.loads(text), True
    except (json.JSONDecodeError, TypeError, ValueError):
        _warn(f"{sid}: malformed {what} JSON — row skipped")
        return None, False


def _call_ids(entry: dict) -> list[str]:
    return [str(entry[key]) for key in _mapping["call_id_keys"]
            if entry.get(key) is not None]


def _result_marker(content):
    """TRI-STATE success-marker reading (v0.0.10.2 Knife-3, H4 honesty law:
    OWNER「H4做」12/10): None == nothing readable was said (absent content
    or unparseable prose — NO CLAIM), True == readable without a
    success:false marker, False == the marker says failure. The OLD
    binary law turned "unreadable" into a positive True on the history
    arm; the carrier-less verdict is absence (steps.py:606 gate +
    _ok_of already handle None — read side needs zero changes)."""
    if content is None:
        return None
    if not isinstance(content, (dict, list)):
        try:
            content = json.loads(content)
        except (json.JSONDecodeError, TypeError, ValueError):
            _warn("-: malformed tool result JSON — ok absent (no claim), "
                  "row kept and visible")
            return None
    if isinstance(content, dict):
        return content.get("success") is not False
    return True


def _result_says_failure(content) -> bool:
    """success:false marker check on a tool result row's content.

    v0.0.1.1 Task 2 polish: a parse failure here does NOT skip the row (the
    call is kept, ok=True -- the result row exists); only this marker
    heuristic is skipped.  The warning wording now matches that behaviour.

    v0.0.10.2 Knife-3 (H4): truth source is _result_marker — "says
    failure" is now PRECISELY "was read and said no" (marker False), and
    callers that need the honesty tri-state read _result_marker directly.
    """
    return _result_marker(content) is False


def _analyze(home: Path, sid: str) -> dict:
    """Single pass over one session's message rows.

    Returns {rows, tools, tools_total, pending, first_user, last_assistant,
    delegates}.  `delegates` = one entry per delegate_task CALL, in message
    order: {"args": arguments JSON string | None, "result": result-row
    content | None}.  Malformed tool_calls JSON skips that row's calls with
    one warning each (Review Focus 1); one row may carry MULTIPLE calls.
    """
    k = _mapping
    rows = _query_messages(home, sid)
    results: dict[str, str | None] = {}
    for r in rows:
        if r["role"] == k["role_tool"] and r["tool_call_id"] is not None:
            results.setdefault(str(r["tool_call_id"]), r["content"])
    tools: list[ToolCall] = []
    tools_total = 0
    pending = False
    launched: set[str] = set()  # call ids an assistant row has emitted so far
    first_user = last_assistant = None
    delegates: list[dict] = []
    cap = k["max_tools_per_worker"]

    for r in rows:
        if r["role"] == k["role_user"] and first_user is None:
            if isinstance(r["content"], str):
                first_user = r["content"]
        elif r["role"] == k["role_tool"]:
            # v0.0.1.1 Task 2 polish: a result row for a call an assistant
            # row already launched RESOLVES it -- not a pending tail (the
            # following assistant row recomputes below).  Only an orphan
            # tool row (never launched) keeps the conservative heuristic.
            tid = r["tool_call_id"]
            # Fix round 1: resolving THIS row is not enough -- any OTHER
            # launched call still lacking a result row keeps the tail pending
            # (partial resolution must never fabricate `done`).
            pending = (tid is None or str(tid) not in launched
                       or any(c not in results for c in launched))
        elif r["role"] == k["role_assistant"]:
            if r["content"]:
                last_assistant = r["content"]
            if not r["tool_calls"]:
                pending = False
                continue
            calls, ok = _parse_json(r["tool_calls"], "tool_calls", sid)
            if not ok or not isinstance(calls, list):
                if ok:
                    _warn(f"{sid}: tool_calls JSON is not a list — row skipped")
                continue
            row_pending = False
            for entry in calls:
                if not isinstance(entry, dict):
                    _warn(f"{sid}: bad tool_calls entry — call skipped")
                    row_pending = True
                    continue
                func = entry.get(k["call_func_key"])
                name = func.get(k["call_name_key"]) if isinstance(func, dict) else None
                if not isinstance(name, str):
                    _warn(f"{sid}: tool_calls entry without function.name — call skipped")
                    continue
                cid = next(iter(_call_ids(entry)), None)
                launched.update(_call_ids(entry))
                raw_result = results.get(cid) if cid in results else None
                has_result = cid in results if cid else False
                args = func.get(k["call_args_key"]) if isinstance(func, dict) else None
                if args is not None and not isinstance(args, str):
                    args = json.dumps(args)
                tools_total += 1  # real count BEFORE the cap (Worker.tools_total)
                if len(tools) < cap:
                    tools.append(ToolCall(
                        name=name,
                        # H4 tri-state (Knife-3): no result row at all ==
                        # the old False (unanswered claim, untouched law);
                        # result present but unreadable == None (absence),
                        # NOT the old borrowed True.
                        ok=(False if not has_result
                            else _result_marker(raw_result)),
                        ts=_iso(r["ts"]),
                        args=_excerpt(args, k["args_excerpt_len"]) if args else None,
                    ))
                if not has_result:
                    row_pending = True
                if name == k["delegate_tool_name"]:
                    delegates.append({"args": args, "result": raw_result})
            pending = row_pending
    return {"rows": rows, "tools": tools, "tools_total": tools_total,
            "pending": pending, "first_user": first_user,
            "last_assistant": last_assistant, "delegates": delegates}


def _session_status(meta: dict, an: dict) -> str:
    """Main/child worker status from the verified fields (plan contract):
    last-row shape + end_reason.  Pruned (no rows) -> unknown; an unresolved
    tool call at close -> unknown (no completion evidence); a clean close ->
    done; never ended -> running."""
    k = _mapping
    if not an["rows"]:
        return "unknown"
    er = str(meta.get("end_reason") or "")
    er_l = er.lower()
    if er:
        if any(m in er_l for m in k["fail_text_markers"]):
            return "failed"
        if an["pending"]:
            return "unknown"
        # v0.0.10.2 honesty fix H1 (plan 2026-12-10-v00102-honesty.md):
        # an end_reason wording that the VERIFIED map has never seen is
        # unmapped — it does not borrow "done" anymore. Known corpus is
        # unaffected (only cli_close/agent_close observed; census in the
        # plan doc), so the law change is golden-neutral by construction.
        mapped = k["end_reason_map"].get(er_l)
        return mapped if mapped is not None else "unknown"
    return "running"


# ------------------------------------------------------------- run building


def _main_stage(meta: dict, an: dict) -> Stage:
    status = _session_status(meta, an)
    return Stage(
        name="main",
        kind="other",
        status=status,
        started=_iso(meta["started"]),
        ended=_iso(meta["ended"]),
        worker=Worker(
            session_id=meta["sid"],
            model=meta["model"],
            goal=_excerpt(an["first_user"], 500),
            tools=an["tools"],
            tools_total=an["tools_total"],
            status=status,
        ),
    )


def _run_title(meta: dict, an: dict) -> str | None:
    return meta["title"] or _excerpt(an["first_user"], 120)


def _parse_delegate(call: dict, sid: str) -> tuple[list, dict | None, bool]:
    """(tasks, entries-by-index, payload_broken).

    tasks: arguments.tasks (goal strings). entries: results[] keyed by
    task_index. payload_broken iff a result row exists but is unusable —
    the caller must then report `unknown` (+warning) and NEVER done
    (Review Focus 2)."""
    k = _mapping
    args, ok = _parse_json(call["args"], "delegate arguments", sid)
    tasks = []
    if ok and isinstance(args, dict) and isinstance(args.get(k["result_tasks_key"]), list):
        for t in args[k["result_tasks_key"]]:
            goal = t.get(k["result_goal_key"]) if isinstance(t, dict) else None
            tasks.append(goal if isinstance(goal, str) else None)
    else:
        _warn(f"{sid}: delegate_task call arguments without tasks[].goal — no goals")
        tasks = [None]
    if call["result"] is None:
        return tasks, None, False  # pending: no result row yet
    payload, ok = _parse_json(call["result"], "delegate result", sid)
    if not ok or not isinstance(payload, dict):
        return tasks, None, True
    raw = payload.get(k["result_results_key"])
    if not isinstance(raw, list):
        _warn(f"{sid}: delegate result JSON missing 'results' — stages unknown")
        return tasks, None, True
    entries = {}
    for e in raw:
        if isinstance(e, dict):
            entries[e.get(k["result_index_key"])] = e
    return tasks, entries, False


def _child_stage(home: Path, parent_sid: str, task_goal: str | None,
                 entry: dict | None, child_meta: dict | None,
                 broken: bool, child_an_cache: dict) -> Stage:
    k = _mapping
    child_an = None
    child_id = child_meta["sid"] if child_meta else None
    summary = model = None
    if entry is not None:
        s = entry.get(k["result_summary_key"])
        summary = _excerpt(s, 500) if isinstance(s, str) else None
        m = entry.get(k["result_model_key"])
        model = m if isinstance(m, str) else None

    status = "unknown"
    if not broken:
        if child_meta is not None:
            child_an = child_an_cache.get(child_id)
            if child_an is None:
                child_an = child_an_cache[child_id] = _analyze(home, child_id)
            if model is None:
                model = child_meta["model"]
        # cascade (plan contract): result-JSON status first, then the child's
        # end_reason, then fail markers — all on verified fields now.
        mapped = None
        if entry is not None:
            raw_status = entry.get(k["result_status_key"])
            if isinstance(raw_status, str):
                mapped = k["status_map"].get(raw_status.strip().lower())
        if mapped == "done" and (
            not summary
            or (child_an is not None and not child_an["rows"])
        ):
            mapped = None  # done needs completion evidence, not just a word
        if mapped:
            status = mapped
        elif child_an is not None and child_an["rows"]:
            status = _session_status(child_meta, child_an)
        elif entry is not None:
            text = _norm(json.dumps(entry, default=str)).lower()
            if any(m in text for m in k["fail_text_markers"]):
                status = "failed"
    if summary is None and child_an is not None:
        summary = _excerpt(child_an["last_assistant"], 500)
    goal = _excerpt(task_goal, 500) if task_goal else None
    started = ended = None
    tools, tools_total = [], 0
    if child_meta is not None:
        started, ended = _iso(child_meta["started"]), _iso(child_meta["ended"])
        if child_an is None:
            child_an = child_an_cache.setdefault(child_id, _analyze(home, child_id))
        tools, tools_total = child_an["tools"], child_an["tools_total"]
        if goal is None:
            goal = _excerpt(child_an["first_user"], 500)
    return Stage(
        name="",  # the adapter's classify() sets it from the worker goal
        kind="other",
        status=status,
        started=started,
        ended=ended,
        worker=Worker(session_id=child_id, model=model, goal=goal,
                      summary=summary, tools=tools, tools_total=tools_total,
                      status=status),
    )


def _build_run(home: Path, meta: dict, all_sessions: list[dict],
               *, detail: bool) -> Run:
    an = _analyze(home, meta["sid"])
    run = Run(session_id=meta["sid"], title=_run_title(meta, an),
              started=_iso(meta["started"]), methodology="unrecognized",
              stages=[_main_stage(meta, an)])
    if not detail:
        return run

    children = [c for c in all_sessions if c["parent"] == meta["sid"]]
    child_an_cache: dict = {}

    def first_msg(child):  # FK+goal evidence; one cheap query per child
        ca = child_an_cache.get(child["sid"])
        if ca is None:
            ca = child_an_cache[child["sid"]] = _analyze(home, child["sid"])
        return _norm(ca["first_user"] or "")

    used: set[str] = set()
    pending_links: list[tuple[int, dict | None, bool]] = []  # (pos, entry, broken)
    for call in an["delegates"]:
        tasks, entries, broken = _parse_delegate(call, meta["sid"])
        for idx, goal in enumerate(tasks):
            entry = (entries or {}).get(idx) if entries is not None else None
            child_meta = None
            g = _norm(goal) if goal else ""
            if g:
                for c in children:
                    if c["sid"] not in used and first_msg(c) == g:
                        used.add(c["sid"])
                        child_meta = c
                        break
            pos = len(run.stages)
            if child_meta is None and g:
                pending_links.append((pos, entry, broken))  # child rows may be pruned
            run.stages.append(_child_stage(home, meta["sid"], goal, entry,
                                           child_meta, broken, child_an_cache))
    # Second pass, STILL FK-scoped: unmatched tasks take the remaining FK
    # children oldest-first.  (v0.0.1's cross-payload pool guessing that
    # ignored the parent FK is deleted; alignment here can never reach a
    # session that isn't this run's child.)
    free = [c for c in children if c["sid"] not in used]
    free.sort(key=lambda c: (c["started"] if c["started"] is not None else 0.0,
                             str(c["sid"])))
    for pos, entry, broken in pending_links:
        if not free:
            break
        c = free.pop(0)
        used.add(c["sid"])
        goal = run.stages[pos].worker.goal
        run.stages[pos] = _child_stage(home, meta["sid"], goal, entry, c,
                                       broken, child_an_cache)
    for c in children:  # FK orphans (parent rows pruned, async spawns): honest stages
        if c["sid"] in used:
            continue
        used.add(c["sid"])
        run.stages.append(_child_stage(home, meta["sid"], None, None, c,
                                       False, child_an_cache))
    return run


# ------------------------------------------------------------ public API


def list_runs(home=None) -> list[Run]:
    """One Run per TOP-LEVEL session (parent_session_id IS NULL, archived=0,
    hidden=0), newest first (started_at DESC), capped at max_list_runs.

    methodology='unrecognized' (the adapters label it); each row carries
    exactly one main-agent stage — no child fan-out here.  Child sessions
    (source='subagent' with a parent FK) never appear as top-level runs
    (Review Focus 4).  Corrupt/missing state.db -> [] (graceful, never a
    raise, never a write).
    """
    WARNINGS.clear()
    home = Path(home).expanduser() if home is not None else default_home()
    try:
        rows = _query_sessions(home)
    except sqlite3.Error:
        return []
    top = [r for r in rows if r["parent"] is None
           and not r["archived"] and not r["hidden"]]
    top.sort(key=lambda r: (r["started"] if r["started"] is not None else float("-inf"),
                            str(r["sid"])), reverse=True)
    return [_build_run(home, r, rows, detail=False)
            for r in top[: _mapping["max_list_runs"]]]


def get_run_detail(home=None, session_id: str = None) -> Run:
    """Full view of one session (any id in the db — archived/hidden/child all
    resolvable, Review Focus 4): main stage PLUS a Stage(kind='other') per
    delegate task.  Children are linked ONLY via the parent_session_id FK
    (+ goal text evidence) — the v0.0.1 pool-order guessing is deleted.
    Worker fields come from the child's own sessions row + messages.

    Raises UnknownSession (KeyError subclass) for ids absent from state.db or
    when the db cannot be read — Task 5 turns that into a 404, never a 500.
    """
    WARNINGS.clear()
    home = Path(home).expanduser() if home is not None else default_home()
    try:
        rows = _query_sessions(home)
    except sqlite3.Error as exc:
        raise UnknownSession(f"state.db unreadable: {exc}") from exc
    for r in rows:
        if r["sid"] == session_id:
            return _build_run(home, r, rows, detail=True)
    raise UnknownSession(session_id)
