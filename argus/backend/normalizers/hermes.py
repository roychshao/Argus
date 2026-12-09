"""Hermes historical normalizer — state.db rows -> raw + canonical events
(v0.0.3 blade 2/8, Task 3).

Contract anchors:
- contracts/storage-policy.md §1/§3 — the Raw Event Store keeps source rows
  verbatim and permanent; Canonical Store is its derived projection, fully
  rebuildable from raw (``derive_all(raw) == canonical``).
- contracts/semantic-pipeline.md §Full-Text — every excerpt below is a
  canonical-side truncation; the FULL text is reachable only through the
  event's ``source.raw_ref`` hop back to the raw row. This is the fix for
  the known 500-char fingerprint false-negative source.
- contracts/reliability-spec.md §Assignment Matrix — status completeness:
  ``run_status`` / ``worker_status`` payloads ALWAYS carry ``status``; when
  the evidence is missing it is ``unknown``, never omitted, never ``done``.
- contracts/activity-taxonomy.md §Mapping — tool->category data lives in
  ``maps/hermes.toml`` (not in code); unlisted tool => UNKNOWN.

Field caps (canonical side ONLY — ruling R3 + controller clarification
2026-11-30; the raw payload is the state.db row verbatim, full text):
    message.text                 first 2000 chars of the row's content
    tool_call.args_excerpt       first 200 chars (v0.0.1.1 discipline,
                                 hermes.py ``_excerpt(args, 200)``)
    tool_result.text_excerpt     first 400 chars
    worker_spawned.goal_excerpt  first 500 chars (integration-contract §4
                                 known limitation — the reason §Full-Text
                                 exists: the fingerprint scan must re-read
                                 the raw row)

Schema ground truth: every state.db fact is read through
``argus.runtimes.hermes._mapping`` / ``_iso`` / ``_connect_ro`` — this module
copies no schema guesses and never re-implements the verified-format probe
constants (they live, cited, in argus/runtimes/hermes.py).

``canonicalize(raw)`` returns CanonicalEvent dicts MINUS ``event_id`` and
``seq``: ruling R1 assigns ids via the importer's ``import_manifest`` table
(keyed ``'<native_type>:<native_id>'``) and ruling R4 assigns seq. When the
raw dict carries the importer-supplied ``"context"`` key
(``{"sessions": {id: payload}, "messages": {id: [payloads]}}``, reconstructable
from the raw store alone) the cross-row facts are completed too: root run_id
(FK walk, R2), ``parent_worker_id``, the pending-tail status computation
(``_session_status`` reuse), and the child's goal excerpt. Without context,
status events honestly land ``unknown`` — never a defaulted ``done``.

Kind coverage this blade: message / tool_call / tool_result / run_started /
run_status / worker_spawned / worker_status. ``artifact`` is produced since
v0.0.7 T1 (Route A, design 2026-12-03): assistant rows whose tool_calls hit
the pure grammar table (argus/artifacts_grammar) fan out one artifact event
per declared path, from the FULL args — a source CLAIM of an operation on
that path, never a success assertion. ``stage_marker`` is not produced
(methodology boundaries live in interpretation records — ADR-0001/0003,
contracts/semantic-pipeline.md §Store).

Stdlib + argus.* only; no dashboard import.
"""
import json
import sqlite3
import tomllib
from pathlib import Path

from ...events import (EventSource, EventTrace, new_event_id)
# v0.0.7 T1: the artifact grammar is a PURE argus-level module (stdlib only,
# mirrors argus/steps.py discipline) — both arms import the SAME function,
# so artifact production is arm-identical by construction (design §3.1).
from ...artifacts_grammar import artifact_candidates
# Z-CAR B1: the writer-side tool-kind rule shares the read plane's ONE
# closed-set literal (argus/skill_def.py) — no second copy of "skill_view".
from ...skill_def import is_full_text_carrier
from ..storage import json_bytes_default
# v0.0.4 T1: the crossing into argus.runtimes.hermes goes through the
# registry bridge (runtimes_registry is the single file allowed to import
# runtime modules — tests/test_import_direction.py); the helper names below
# are exactly the objects this module imported directly before the registry
# (identity, not copies).
from .. import runtimes_registry as _registry

_rt = _registry.runtime_module("hermes")
_call_ids = _rt._call_ids
_connect_ro = _rt._connect_ro
_excerpt = _rt._excerpt
_iso = _rt._iso
_mapping = _rt._mapping
_parse_json = _rt._parse_json
_result_says_failure = _rt._result_says_failure
_session_status = _rt._session_status

runtime_id = "hermes"

#: mapping_version stamped on activity rows derived from maps/hermes.toml
#: (contracts/activity-taxonomy.md §Version). canonicalize keeps it for
#: signature stability; activity_index rows are written by Task 5.
MAPPING_VERSION = "hermes-v1"

#: message.text cap (controller clarification 2026-11-30).
MESSAGE_TEXT_CAP = 2000
#: tool_result.text_excerpt cap (R3).
TOOL_RESULT_CAP = 400
#: worker_spawned.goal_excerpt cap (R3 / integration-contract §4).
GOAL_CAP = 500

# Deterministic fallback when a row carries no timestamp AND its session has
# no started_at: the epoch, as a sentinel — required-field completion, never
# a plausible-looking fake time (replay computes the identical value).
_EPOCH0 = "1970-01-01T00:00:00+00:00"

MAPS_DIR = Path(__file__).parent / "maps"

# closed §Vocabulary set — an out-of-vocabulary map value is treated as
# unlisted (=> UNKNOWN), contracts/activity-taxonomy.md §Mapping.
# v0.0.4 T1: the set moved to the registry (generic map loading lives
# there now); this name stays as the module's alias for it.
_CATEGORIES = _registry.CATEGORIES


def _row(raw: dict, key: str):
    return raw["payload"].get(key)


def native_type_of(payload: dict) -> str:
    """'message' for rows of the messages table (role column present),
    'session' for rows of the sessions table. native_key is built as
    '<native_type>:<native_id>' (ruling R1)."""
    return "message" if "role" in payload else "session"


def _ts(payload: dict, sessions: dict | None) -> str:
    """occurred_at / received_at source (R3): the row's own timestamp,
    else its session's started_at, else the deterministic epoch sentinel.
    Every input is source data, so replay computes the identical string."""
    iso = _iso(payload.get("timestamp"))
    if iso:
        return iso
    if sessions is not None:
        sess = sessions.get(str(payload.get("session_id")))
        if sess:
            iso = _iso(sess.get("started_at"))
            if iso:
                return iso
    return _EPOCH0


def _session_usage(con) -> dict:
    """v0.0.8 T1 (owner ruling 1B): per-session token/cost rollup from the
    state.db `session_model_usage` table, consumed by the run_status
    emitter. Rows are accumulated in an explicit
    (session_id, model, billing_provider) sort — float SUM order is
    therefore deterministic and two imports of one db are bit-identical
    (Review Focus 1). Honesty rules (absent != 0):

    * table missing / columns missing / any query error -> {} (舊庫
      degrade: run_status simply carries no usage key — never 0, no crash);
    * a column whose every row is NULL -> that key absent;
    * cost_source: one distinct value -> it; disagreeing rows -> absent
      (no single label covers a mixed rollup — nothing invented);
    * zero rows / a session with only NULLs -> session absent.

    Pure SQLite read behind the importer's mode=ro handle — journal-mode
    safe (delete and wal alike), zero writes."""
    k = _mapping
    num_cols = list(k["usage_token_columns"]) + list(k["usage_cost_columns"])
    cols = ([k["usage_session_column"], k["usage_model_column"],
             k["usage_provider_column"]] + num_cols
            + [k["usage_source_column"]])
    try:
        rows = con.execute(
            "SELECT " + ", ".join(f'"{c}"' for c in cols)
            + f' FROM "{k["usage_table"]}" ORDER BY '
            + ", ".join(f'"{c}"' for c in cols[:3])).fetchall()
    except sqlite3.Error:
        return {}                    # honest degrade: usage never appears
    summed: dict[str, dict] = {}
    sources: dict[str, set] = {}
    for row in rows:
        sid = str(row[0])
        acc = summed.setdefault(sid, {})
        for col, val in zip(num_cols, row[3:-1]):
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                continue             # NULL (or typeless junk): not a summand
            acc[col] = acc.get(col, 0) + val
        src = row[-1]
        if isinstance(src, str) and src:
            sources.setdefault(sid, set()).add(src)
    out: dict[str, dict] = {}
    for sid, acc in summed.items():
        srcs = sources.get(sid, set())
        if len(srcs) == 1:
            acc[k["usage_source_column"]] = next(iter(srcs))
        if acc:
            out[sid] = acc
    return out


def sessions_to_raw_events(home: Path, dataset_id: str):
    """Stream one RawEvent dict per state.db row (sessions rows first, then
    messages rows by id) — payload VERBATIM, full text, nothing rewritten
    (storage-policy §1). ``raw_id`` carries a FRESH event_id: under ruling R1
    the durable pairing comes from ``import_manifest``, and the importer
    replaces raw_id with the manifest id before writing. Also attaches the
    private ``context`` key (sessions map + per-session message payloads,
    plus — v0.0.8 T1 — the per-session ``usage`` rollup when the
    session_model_usage table has rows) that lets ``canonicalize`` finish
    the cross-row facts; Store ignores
    keys outside the RawEvent schema, so it never reaches the raw table.

    A home without state.db yields nothing (the is_file() gate in
    _connect_ro — nothing is created, nothing is invented); a corrupt db
    raises sqlite3.Error and the importer degrades honestly.
    """
    con = _connect_ro(Path(home))
    if con is None:
        return
    try:
        k = _mapping
        sess_sql = f'SELECT * FROM "{k["sessions_table"]}" ORDER BY ' \
            f'"{k["created_at_column"]}" ASC NULLS LAST, ' \
            f'"{k["id_column"]}" ASC'
        sess_rows = _dicts(con.execute(sess_sql))
        msg_sql = f'SELECT * FROM "{k["messages_table"]}" ' \
            f'ORDER BY "{k["msg_id_column"]}" ASC'
        msg_rows = _dicts(con.execute(msg_sql))
        usage_map = _session_usage(con)   # v0.0.8 T1 ({} on a table-less db)
    finally:
        con.close()
    sessions_map = {str(r["id"]): r for r in sess_rows}
    messages_map: dict[str, list] = {}
    for r in msg_rows:
        messages_map.setdefault(str(r[k["msg_session_column"]]), []).append(r)
    ctx = {"sessions": sessions_map, "messages": messages_map}
    if usage_map:
        # The usage map rides the SAME private context key (Store ignores
        # it — the raw plane stays row-verbatim). Absent == source never
        # said: a table-less / zero-row home leaves no usage anywhere.
        ctx["usage"] = usage_map
    for payload in sess_rows:
        yield _raw_of(payload, dataset_id, sessions_map, ctx)
    for payload in msg_rows:
        yield _raw_of(payload, dataset_id, sessions_map, ctx)


def _raw_of(payload: dict, dataset_id: str, sessions_map: dict,
            ctx: dict) -> dict:
    return {
        "raw_id": f"raw://{dataset_id}/{new_event_id()}",
        "received_at": (_iso(payload.get("started_at"))
                        if native_type_of(payload) == "session"
                        else _ts(payload, sessions_map)) or _EPOCH0,
        "dataset_id": dataset_id,
        "runtime": "hermes",
        "native_id": str(payload["id"]),
        "payload": payload,
        "context": ctx,
    }


def _dicts(cur) -> list[dict]:
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, row)) for row in cur.fetchall()]


# --------------------------------------------------------------- canonicalize


def canonicalize(raw: dict, mapping_version: str = MAPPING_VERSION) -> list[dict]:
    """One raw row -> 0..n CanonicalEvent dicts (ruling R3's per-row
    canonicalization), complete except event_id/seq (rulings R1/R4 — the
    importer's) and the cross-row trace/status/goal facts, which need the
    ``context`` key described in the module docstring.

    ``mapping_version`` is kept for signature stability with the activity
    layer (contracts/activity-taxonomy.md §5); this blade emits no activity
    facts into the event itself (the event stream stays interpretation-free,
    ADR-0001 rule 1).

    Row-type dispatch by payload shape (the verified schema keeps the full
    column set verbatim): a payload with 'role' is a messages row, else a
    sessions row.
    """
    payload = raw["payload"]
    if "role" in payload:
        return _message_events(raw, payload, raw.get("context"))
    return _session_events(raw, payload, raw.get("context"))


def _source(raw: dict, payload: dict, native_type: str) -> dict:
    return EventSource(runtime="hermes", native_id=str(payload["id"]),
                       native_type=native_type,
                       raw_ref=raw["raw_id"]).to_dict()


def _trace(run_id: str, worker_id: str | None = None,
           parent_worker_id: str | None = None) -> dict:
    # R2: stage_id is NOT populated by the normalizer — stages are
    # query-side projections; methodology boundaries live in interpretation
    # records (ADR-0001, contracts/semantic-pipeline.md §Store).
    return EventTrace(run_id=run_id, worker_id=worker_id,
                      parent_worker_id=parent_worker_id).to_dict()


def _root_of(sid: str, sessions: dict | None) -> str:
    """R2: run_id = ROOT session id — walk parent_session_id (payload-FK) to
    the top. Unknown owner (no sessions row / no ctx) -> the owner itself."""
    cur, seen = sid, set()
    while sessions is not None and cur in sessions and cur not in seen:
        seen.add(cur)
        parent = sessions[cur].get(_mapping["parent_id_column"])
        if parent is None:
            break
        cur = str(parent)
    return cur


def _owner_ctx(sid: str, ctx: dict | None):
    """(root run_id, parent_worker_id) for the session that owns a row."""
    sessions = ctx["sessions"] if ctx else None
    root = _root_of(sid, sessions)
    parent = None
    if sessions is not None and sid in sessions:
        p = sessions[sid].get(_mapping["parent_id_column"])
        parent = str(p) if p is not None else None
    return root, parent


def _event(raw, payload, native_type, occurred_at, trace, kind,
           payload_fields: dict) -> dict:
    # event_id/seq deliberately absent: CanonicalEvent.to_dict-style
    # _drop_absent semantics — the importer fills them (R1/R4).
    return {
        "occurred_at": occurred_at,
        "source": _source(raw, payload, native_type),
        "trace": trace,
        "kind": kind,
        "payload": {k: v for k, v in payload_fields.items() if v is not None},
    }


def _message_events(raw: dict, payload: dict, ctx: dict | None) -> list[dict]:
    k = _mapping
    sid = str(payload.get(k["msg_session_column"]))
    root, parent = _owner_ctx(sid, ctx)
    occurred = _ts(payload, ctx["sessions"] if ctx else None)
    trace = _trace(root, worker_id=sid, parent_worker_id=parent)
    role = payload.get(k["msg_role_column"])
    content = payload.get(k["msg_content_column"])

    if role == k["role_user"]:
        return [_event(raw, payload, "message", occurred, trace, "message",
                       {"role": role, "text": _text(content)})]
    if role == k["role_assistant"]:
        calls_col = payload.get(k["msg_tool_calls_column"])
        if not calls_col:
            return [_event(raw, payload, "message", occurred, trace, "message",
                           {"role": role, "text": _text(content)})]
        calls, ok = _parse_json(calls_col, "tool_calls", sid)
        if not ok or not isinstance(calls, list):
            if ok:
                _warn_ctx(f"{sid}: tool_calls JSON is not a list — row skipped")
            return []  # malformed -> honest skip (v0.0.1.1 Review Focus 1)
        out = []
        artifacts: list[dict] = []
        for entry in calls:
            if not isinstance(entry, dict):
                _warn_ctx(f"{sid}: bad tool_calls entry — call skipped")
                continue
            func = entry.get(k["call_func_key"])
            name = func.get(k["call_name_key"]) if isinstance(func, dict) else None
            if not isinstance(name, str):
                _warn_ctx(f"{sid}: tool_calls entry without function.name — call skipped")
                continue
            args = func.get(k["call_args_key"]) if isinstance(func, dict) else None
            if args is not None and not isinstance(args, str):
                args = json.dumps(args, default=json_bytes_default)
            out.append(_event(
                raw, payload, "message", occurred, trace, "tool_call",
                {"name": name,
                 "args_excerpt": _excerpt(args, k["args_excerpt_len"])
                 if args else None}))
            # v0.0.7 T1 (Route A): grammar-table hits fan out an artifact
            # event per declared path — from the FULL args in hand (before
            # any excerpt truncation, Review Focus 2), appended AT THE ROW
            # TAIL in call order so a replay under the grown grammar keeps
            # the row's positional manifest ids stable (plan §3.2 #1/#3).
            for cand in artifact_candidates(name, func.get(k["call_args_key"])):
                artifacts.append(_event(
                    raw, payload, "message", occurred, trace, "artifact",
                    {"path": cand["path"],
                     "artifact_kind": cand["artifact_kind"]}))
        return out + artifacts
    if role == k["role_tool"]:
        # R3 ok = the result is linked to a call (tool_call_id present — the
        # result-row-exists half of hermes.py's discipline, see :335) AND the
        # failure marker says it succeeded. Cross-row call matching is a
        # query-side concern; the raw twin carries everything.
        ok = payload.get(k["msg_tool_call_id_column"]) is not None \
            and not _result_says_failure(content)
        name = payload.get(k["msg_tool_name_column"])
        # Z-CAR B1 write point 2 (plan §3 B1; history arm): the twin was
        # ALREADY the verbatim source row (full text); the canonical face
        # now matches it for the skill carrier kind — AS-IS, no _norm, no
        # slice. Every other tool kind keeps the 400-cap path byte-for-byte
        # (differential proof: tests/test_v011_zcar_differential.py).
        if is_full_text_carrier(name) and isinstance(content, str) and content:
            text_excerpt = content
        else:
            text_excerpt = _excerpt(content, TOOL_RESULT_CAP)
        return [_event(raw, payload, "message", occurred, trace, "tool_result",
                       {"name": name,
                        "ok": bool(ok),
                        "text_excerpt": text_excerpt})]
    return []  # system / other roles: raw persists verbatim, no fact stream


def _text(content):
    """message.text = first 2000 chars of the content AS-IS (controller
    clarification 2026-11-30); absent/empty stays absent (iron law 2)."""
    if not isinstance(content, str) or not content:
        return None
    return content[:MESSAGE_TEXT_CAP]


def _session_events(raw: dict, payload: dict, ctx: dict | None) -> list[dict]:
    k = _mapping
    sid = str(payload[k["id_column"]])
    parent = payload.get(k["parent_id_column"])
    started = _iso(payload.get(k["created_at_column"])) or _EPOCH0
    ended = _iso(payload.get(k["ended_at_column"]))
    rows = ctx["messages"].get(sid, []) if ctx else []
    # status vocabulary (R3): hermes._session_status (done/failed/running/
    # unknown, all inside the closed 6-value EventStatus) on the session's
    # own rows; without context the pending tail is unresolved -> unknown.
    if ctx:
        status = _session_status({"end_reason": payload.get(k["end_reason_column"])},
                                 {"rows": rows, "pending": _pending(rows)})
    else:
        status = "unknown"
    end_reason = payload.get(k["end_reason_column"])
    model = payload.get(k["model_column"]) or None
    status_at = ended or started
    # v0.0.8 T1 (owner ruling 1B): OPTIONAL token rollup for the ROOT
    # run_status event, from the importer's state.db read (ctx["usage"]);
    # absent key == no table / no rows / pure-import source — never a
    # fabricated 0-SUM. Child rows are worker_status facts: usage stays
    # on run_status only (the 9-kind vocabulary and required lists are
    # untouched). The live hooks arm (collector/mapper.py) is unchanged
    # by design — no state.db handle at fire time — the reconcile/import
    # arms carry the rollup (final consistency).
    usage = (ctx.get("usage", {}).get(sid) or None) if ctx else None

    if parent is None:
        return [
            _event(raw, payload, "session", started, _trace(sid),
                   "run_started",
                   {"title": payload.get(k["title_column"]) or None,
                    "model": model}),
            _event(raw, payload, "session", status_at, _trace(sid),
                   "run_status", {"status": status,
                                  "end_reason": end_reason,
                                  "usage": usage}),
        ]
    # child session row = the spawn fact, AT THE CHILD'S POSITION (R3): its
    # trace targets the child; the delegate_task call row in the parent
    # contributes only its tool_call (SPAWN category comes via the map).
    root = _root_of(sid, ctx["sessions"] if ctx else None)
    trace = _trace(root, worker_id=sid, parent_worker_id=str(parent))
    goal = next((r[k["msg_content_column"]] for r in rows
                 if r.get(k["msg_role_column"]) == k["role_user"]
                 and isinstance(r.get(k["msg_content_column"]), str)), None)
    return [
        _event(raw, payload, "session", started, trace, "worker_spawned",
               {"goal_excerpt": _excerpt(goal, GOAL_CAP), "model": model}),
        _event(raw, payload, "session", status_at, trace, "worker_status",
               {"status": status}),
    ]


def _pending(rows: list[dict]) -> bool:
    """Faithful mirror of argus.runtimes.hermes._analyze's pending logic,
    replayed over verbatim payloads instead of a live query: an unresolved
    tool call at the transcript tail must never read as done (v0.0.1.1
    fix-round-1 semantics, hermes.py:287-343)."""
    k = _mapping
    results: dict[str, object] = {}
    for r in rows:
        if r.get(k["msg_role_column"]) == k["role_tool"] \
                and r.get(k["msg_tool_call_id_column"]) is not None:
            results.setdefault(str(r[k["msg_tool_call_id_column"]]),
                               r.get(k["msg_content_column"]))
    launched: set[str] = set()
    pending = False
    for r in rows:
        role = r.get(k["msg_role_column"])
        if role == k["role_tool"]:
            tid = r.get(k["msg_tool_call_id_column"])
            pending = (tid is None or str(tid) not in launched
                       or any(c not in results for c in launched))
        elif role == k["role_assistant"]:
            if not r.get(k["msg_tool_calls_column"]):
                pending = False
                continue
            calls, ok = _parse_json(r.get(k["msg_tool_calls_column"]),
                                    "tool_calls", str(r.get("session_id")))
            if not ok or not isinstance(calls, list):
                continue
            row_pending = False
            for entry in calls:
                if not isinstance(entry, dict):
                    row_pending = True
                    continue
                ids = _call_ids(entry)
                launched.update(ids)
                cid = next(iter(ids), None)
                if not (cid in results if cid else False):
                    row_pending = True
            pending = row_pending
    return pending


_WARN_SINK: list = []  # canonicalize-side ledger (context-free warnings);
# the row-parse warnings raised inside hermes._parse_json go to the module
# ledger argus.runtimes.hermes.WARNINGS, which Task 5 surfaces honestly.


def _warn_ctx(msg: str) -> None:
    _WARN_SINK.append(msg)


# ------------------------------------------------------- activity map helper


def load_tool_map(runtime: str = "hermes",
                  maps_dir: Path | str = MAPS_DIR) -> dict[str, str]:
    """maps/<runtime>.toml [tool] table. Missing file / bad TOML / illegal
    category -> dropped rows; lookup misses mean UNKNOWN (§Mapping: mapping
    failure is identical to unlisted — classification is enhancement, never
    a precondition)."""
    path = Path(maps_dir) / f"{runtime}.toml"
    try:
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError):
        return {}
    table = data.get("tool") if isinstance(data.get("tool"), dict) else {}
    return {str(name): val for name, val in table.items()
            if isinstance(val, str) and val in _CATEGORIES}


def tool_category(name: str | None, runtime: str = "hermes") -> str:
    """activity for one canonical tool_call/tool_result payload.name —
    unknown tools are UNKNOWN, never a name-similarity guess (§Mapping)."""
    if not isinstance(name, str):
        return "UNKNOWN"
    return load_tool_map(runtime).get(name, "UNKNOWN")


# ----------------------------------------------- importer helpers (v0.0.4 T1)
# Relocated verbatim from argus/backend/importer.py (rulings R4/R1 tiebreak
# and RF3 replay context are HERMES facts — they belong with this runtime
# module; the importer reaches them through the RuntimeSpec fields below).


def row_order(raw: dict) -> tuple:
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


def context_from_raws(raws: list[dict]) -> dict:
    """Rebuild the canonicalize context from raw payloads alone — every
    input of derive_all is a row already in the Raw Store (RF3)."""
    k = _mapping
    sessions: dict[str, dict] = {}
    for raw in sorted(raws, key=row_order):
        if native_type_of(raw["payload"]) == "session":
            sessions[str(raw["payload"].get("id"))] = raw["payload"]
    messages: dict[str, list] = {}
    for raw in sorted(raws, key=row_order):
        payload = raw["payload"]
        if native_type_of(payload) == "message":
            messages.setdefault(str(payload.get(k["msg_session_column"])),
                                []).append(payload)
    return {"sessions": sessions, "messages": messages}


# ------------------------------------------------------ self-registration ---
# v0.0.4 T1 (design §1): the built-in Hermes integration registers through
# the SAME public API a third party uses (runtimes_registry.register, called
# from this module — no registry-internal wiring). Every callable below is
# the exact object the pre-registry importer/ingest imported directly, so
# dispatch moves to a lookup with zero behavior change; the values mirror
# the old module constants (MAPS_DIR/MAPPING_VERSION/_warn/_MARKER_RE).
_registry.register(_registry.RuntimeSpec(
    runtime_id=runtime_id,
    canonicalize=canonicalize,
    read=sessions_to_raw_events,
    native_type_of=native_type_of,
    context_from_raws=context_from_raws,
    row_order=row_order,
    warn=_rt._warn,
    maps_dir=MAPS_DIR,
    mapping_version=MAPPING_VERSION,
    fingerprints={"superpowers": _registry.adapter_marker("superpowers")},
    workflows={"superpowers": _registry.adapter_workflow("superpowers")},
    reader_hint="argus.runtimes.hermes (state.db)",
))
