"""Hermes observer hooks -> Argus CanonicalEvent mapper (minimal rebuild).

STANDALONE: no ``argus`` import (event-id minter vendored in u7.py;
artifact vocabulary vendored in artifact_vocab.py), the
status/end-reason/fail-marker tables INLINED (they came from the deleted
``argus.runtimes.hermes`` via runtimes_registry), artifacts/tier/skeleton
fan-outs CUT. Produces contract-shaped dicts the /ingest door validates.

Mapping (hook kwargs per docs/developer-guide/observer-hooks):

| hook                          | canonical event(s)                       |
|-------------------------------|------------------------------------------|
| on_session_start              | run_started                              |
| on_session_end                | run_status (status NEVER defaulted done) |
| on_session_reset              | FK link only, no event                   |
| post_llm_call                 | message(user) + message(assistant)       |
| pre_tool_call                 | tool_call {name, args_excerpt(200)}; + profile_bound {profile_id} when the args parse as `argus import-profile <file>` (read via tomllib); FULL args -> artifact declarations buffered |
| post_tool_call                | tool_result {name, ok, text_excerpt(400)}; + stage_marker{gate, <check id>} when args hit a bound check's match tokens and status=="ok" |
| subagent_start                | worker_spawned {goal_excerpt(500)}       |
| subagent_stop                 | worker_status {status}                   |

run_id = ROOT session id (parent-FK walk to the top, cycle-guarded).
Id discipline: event_id minted HERE (UUIDv7 via vendored u7), raw_ref =
``raw://live/<same-uuid>`` (the /ingest dataset rule for origin=live),
seq = arrival-ordered per-run counter.
"""
import json
import logging
import os
import re
import threading
import tomllib
from collections import deque
from datetime import datetime, timezone

from .artifact_capture import ArtifactCapture
from .artifact_vocab import artifact_candidates
from .u7 import new_event_id

#: shared collector logger (same name config.py uses) so drop warnings and
#: config warnings correlate in one stream.
_logger = logging.getLogger("argus.collector")

#: The agent session's working directory, read at hook time through hermes's
#: PUBLIC plugin API (``hermes_cli.plugin_session.session_cwd``) — never the
#: gateway process's own cwd. The collector plugin runs INSIDE the gateway
#: process while the client agent's files live in the session workspace, so a
#: RELATIVE ``import-profile`` path must resolve against the session cwd.
#: Absolute paths are unaffected. Returns "" when no session cwd is recorded
#: (e.g. pre-session hooks); callers then fall back to the raw arg.
def _session_cwd() -> str:
    try:
        from hermes_cli.plugin_session import session_cwd
        return (session_cwd() or "").strip()
    except Exception:
        return ""


# ---- inlined status vocabulary (was argus.runtimes.hermes._mapping) --------
_STATUS_MAP = {
    "completed": "done",
    "failed": "failed",
    "interrupted": "failed",
    "timed_out": "failed",
    "running": "running",
}
_END_REASON_MAP = {
    "cli_close": "done",
    "agent_close": "done",
}
_FAIL_MARKERS = ("interrupted", "timed_out", "timed out", "failed",
                 "crashed", "error")
_ARGS_EXCERPT_LEN = 200

# ---- import-profile detection grammars -------------------------------------
# The collector parses the pre_tool_call args itself (the client agent pays
# zero load). Any documented form (argus/backend/profile_files.py main()
# strips the optional `import-profile` token, so all three are equivalent):
#   argus import-profile <f>   |   argus <f>   |   python -m
#   argus.backend.profile_files <f>
# On Windows the console scripts are `argus.exe` / `python.exe`, so the
# `(?:\.exe)?` makes those match too — a venv invocation like
# `.venv\Scripts\argus.exe import-profile x.toml` would otherwise silently
# miss and never declare the run (the installer's empty-dashboard trap).
# Heuristic by design: the captured <f> must look like a profile file
# (.toml); a miss, or any defect reading it, emits NO bind event — the
# absence law (absence means the source never said; never fabricate a
# profile_id).
_IMPORT_PROFILE_RE = re.compile(
    # Command head. Three forms (argus/backend/profile_files.py main() strips
    # the optional `import-profile` token, so all are equivalent):
    #   argus [flags] import-profile <f>  |  argus <f>  |  python -m
    #   argus.backend.profile_files <f>
    # The `import-profile` form tolerates flags AND their values
    # BETWEEN the binary and the subcommand (`argus --data-dir X import-profile
    # Y.toml`, `--data-dir=X`, a bare `--verbose`, ...) — `(?:\s+(?!import-
    # profile\b)\S+)*` skips any run of tokens that are not the subcommand.
    # On Windows the console scripts are `argus.exe` / `python.exe`, so the
    # `(?:\.exe)?` makes those match too.
    # The binary may be wrapped
    # in quotes — a full venv path quoted out of caution, `"C:/.../argus.exe"
    # import-profile x.toml`. The closing `"` (raw) or `\"` (the JSON-escape
    # form _json_args delivers) sat right after `argus.exe`, and the token-skip
    # below requires whitespace before each token, so all three alternatives
    # missed. `(?:\\?")?` after each binary tolerates the optional closing
    # quote (one optional backslash, then a quote) — raw `"` and `\"` alike.
    r"(?:argus(?:\.exe)?(?:\\?\")?(?:\s+(?!import-profile\b)\S+)*\s+import-profile"
    r"|python(?:\.exe)?(?:\\?\")?\s+-m\s+argus\.backend\.profile_files"
    r"|argus(?:\.exe)?(?:\\?\")?)"
    # The profile path may be DOUBLE-quoted, SINGLE-quoted (a path with
    # spaces, e.g. `"C:\My Docs\a b.toml"`), or bare. The bare-only capture
    # `[^\s\"']+` excluded quote chars, so a quoted arg silently missed. The
    # three alternatives each capture the path; the caller takes the first
    # non-None group (see _profile_bound_from_args).
    r"\s+(?:\"([^\"]+?\.toml)\"|'([^']+?\.toml)'|([^\s\"']+\.toml))")

# ---- MSYS/git-bash drive-letter paths --------------------------------------
# On Windows under git-bash the client agent's shell hands the collector
# POSIX-style mount paths like ``/c/Users/roych/...``. Native Python
# ``open()`` mis-resolves those (a leading-slash path is interpreted against
# the current drive root, yielding ``C:\\c\\Users\\...``), so the read fails
# and the bind is dropped even though the file exists. This regex recognises a
# single-letter MSYS drive prefix (``/c/``, ``/d/`` ...) so ``_resolve_profile_
# path`` can also try the native ``C:/...`` form as a fallback candidate. It is
# deliberately narrow (one letter, then a slash) so ordinary POSIX absolute
# paths like ``/usr/share/x.toml`` never match.
_MSYS_DRIVE_RE = re.compile(r"^/([A-Za-z])/(.+)")


def _win_path(p: str) -> str:
    """Normalize an MSYS ``/c/x`` path to the native ``C:/x`` form; return ``p``
    unchanged when it is not an MSYS drive path. Shared by the raw arg and the
    ``cd`` target so both resolve the same way on Windows."""
    m = _MSYS_DRIVE_RE.match(p)
    return "{}:{}".format(m.group(1).upper(), "/" + m.group(2)) if m else p


#: A ``cd <dir>`` token in a command string. The gateway cannot see
#: the client shell's cwd (a ``cd`` is internal to the client shell), so to
#: resolve a RELATIVE import path the collector parses the ``cd`` target out of
#: the command itself. Best-effort by design: it
#: catches ``cd <dir> &&`` / ``cd <dir>;`` and quoted dirs, but misses pushd /
#: subshells / multi-command chains. A miss just means no extra candidate — the
#: absence law is untouched (a candidate only binds on a real isfile + read).
_CD_RE = re.compile(r"""\bcd\s+(?:"([^"]+)"|'([^']+)'|([^\s;&|]+))""")


def _cd_target_before(command: str, import_pos: int):
    """The ``cd`` target in effect at the import command — the last ``cd``
    token that STARTS before ``import_pos`` (the import match position). This
    is the directory the client shell was actually in when it ran the import.
    Returns None when there is no preceding ``cd`` (then only the raw +
    session-cwd candidates apply)."""
    best = None
    for m in _CD_RE.finditer(command):
        if m.start() >= import_pos:
            break
        best = next((g for g in m.groups() if g is not None), None)
    return best

# ---- the mark-gate convention command (check-completion evidence) ----------
# The client emits "argus mark-gate <check-id>" when a gate/check has PASSED
# (a convention tool-call; the binary need NOT exist — the collector matches
# the STRING, word-boundary semantics). The
# check id is NOT validated against the bound profile's checks — the collector
# stays dumb; the backend drops unknowns.
# The grammar requires the literal
# `argus mark-gate <id>` COMMAND form — a bare "mark-gate <word>" is NOT
# enough. The loose form fired on prose inside command strings (a shell
# comment "# no-op argus shim: mark-gate markers are ..." and an echo of
# "mark-gate is collector-matched" each minted garbage stage_markers).
# Residual limit, accepted: prose that quotes the full command form is
# indistinguishable from an invocation without full shell parsing — the
# prefix narrows the false-positive space to that case only.
_MARK_GATE_RE = re.compile(r"\bargus\s+mark-gate\s+([a-z][a-z0-9-]{0,63})\b")

# ---- the mark-stage convention command (stage declaration) -----------------
# The client emits "argus mark-stage <node-id>" when a worker STARTS work on a
# declared workflow node. Emits a stage_marker with stage_kind="plan_task" —
# the ONE stage_kind tasks.py treats as a stated task — so the node lights up
# as a stated phase on the tasks face, and when the emitter is a subagent (a
# child session; _event then stamps trace.worker_id) a worker chip lands on
# the declared node. The node id is NOT validated here — the projection drops
# unknowns (absence law).
# Stage declaration (plan_task) is a distinct semantic from
# check completion (gate, mark-gate) and from fix-loop attempts (iteration,
# mark-iteration); the three no longer share one verb. Subagents emit this at
# work start; the main agent names the node id in the dispatch context.
# Same literal `argus mark-stage <id>` COMMAND-form requirement as mark-gate.
_MARK_STAGE_RE = re.compile(r"\bargus\s+mark-stage\s+([a-z][a-z0-9-]{0,63})\b")

# ---- the mark-iteration convention command (fix-loop tracking) -------------
# The client emits "argus mark-iteration <check-id>" after each FAILED test run
# during a fix loop, to track how many iterations have been attempted. The
# backend can use these to count fix loop attempts per check.
# Same `argus` command-form requirement as mark-gate.
_MARK_ITERATION_RE = re.compile(r"\bargus\s+mark-iteration\s+([a-z][a-z0-9-]{0,63})\b")

# ---- caps (mirrored from the deleted normalizers/hermes.py) ---------------
_MESSAGE_TEXT_CAP = 2000
_TOOL_RESULT_CAP = 400
_GOAL_CAP = 500

# ---- observer fields mirrored into event metadata (source-native only) ----
_MIRROR_KEYS = (
    "session_id", "task_id", "turn_id", "api_request_id", "tool_call_id",
    "parent_session_id", "child_session_id", "parent_turn_id",
    "parent_subagent_id", "child_subagent_id", "child_role",
    "duration_ms", "status", "error_type", "error_message",
    "model", "platform", "telemetry_schema_version",
    "completed", "interrupted", "reason", "is_first_turn",
)

#: Pre-import replay buffer: bounded session count (oldest evicted) so a
#: long-running gateway cannot accumulate an unbounded number of per-session
#: deques. Module-level so tests can monkeypatch it.
_PREBUF_SESSIONS_MAX = 64


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _excerpt(text, limit: int):
    """First `limit` chars; absent/empty stays None (never fabricated)."""
    if not text:
        return None
    if not isinstance(text, str):
        text = str(text)
    return text[:limit]


def _text(content):
    if not isinstance(content, str) or not content:
        return None
    return content[:_MESSAGE_TEXT_CAP]


def _json_args(args):
    if args is None:
        return None
    return args if isinstance(args, str) else json.dumps(args, default=str)


#: The args fields that CARRY a command (the session is running it).
#: Verified against the current Hermes tools: terminal -> ``command``;
#: execute_code / browser_exec -> ``code``; process_manage / computer_use
#: carry NO command field (they drive existing processes / the desktop). The
#: remaining names are defensive superset — a MISSED command field would
#: re-introduce the false-negative. Prose fields (content / old_text /
#: new_string / ...) are NEVER scanned, so quoting the command in prose
#: cannot mint a ghost run.
COMMAND_KEYS = frozenset({"command", "code", "script", "cmd",
                          "shell_command", "background_command"})


def _scan_targets(args_str):
    """The strings to apply the import grammar to: the values of the
    command-carrying fields when ``args_str`` parses to a JSON object, else
    the whole string (the pre-Bug-B behavior, kept for non-JSON / non-object
    args so a plain command string still matches). Keyed on field NAME shape,
    not a tool_name whitelist — runtime-agnostic, so a new/renamed command
    tool is auto-covered (a whitelist would silently miss it)."""
    if not args_str:
        return []
    try:
        obj = json.loads(args_str)
    except (json.JSONDecodeError, ValueError, TypeError):
        return [args_str]
    if isinstance(obj, dict):
        return [obj[k] for k in COMMAND_KEYS if isinstance(obj.get(k), str)]
    return [args_str]


def _str_or_none(value):
    return value if isinstance(value, str) and value else None


def _args_hit(args: str, tokens) -> bool:
    """True iff any token occurs in ``args`` at a word boundary — the
    SAME semantics as argus/check_tokens.py's ``token_hits`` regex
    (case-sensitive; multi-word phrases need exact word order). The
    flat token list comes from the bound profile's ``workflow.checks``
    ``match`` field — the collector matches it directly, so
    there is no vendored table to drift (standalone law)."""
    return any(re.search(rf"\b{re.escape(token)}\b", args)
               for token in tokens)


def _workflow_checks(data) -> tuple:
    """``workflow.checks`` rows as ``( {"id": str, "match": (str, ...)}, ... )``
    — lenient: a row is kept only with a non-empty string id; ``match``
    defaults to () when absent or not a list of non-empty strings (a row
    without an anchor can never hit — absence is not a wildcard)."""
    wf = data.get("workflow")
    rows = wf.get("checks") if isinstance(wf, dict) else None
    if not isinstance(rows, list):
        return ()
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        cid = row.get("id")
        if not (isinstance(cid, str) and cid):
            continue
        match = row.get("match")
        tokens = (tuple(t for t in match if isinstance(t, str) and t)
                  if isinstance(match, list) else ())
        out.append({"id": cid, "match": tokens})
    return tuple(out)


def _workflow_artifact_paths(data) -> tuple:
    """``workflow.artifacts`` paths as a verbatim ``tuple[str, ...]`` —
    lenient like ``_workflow_checks``: a row is kept only with a non-empty
    string ``path``. VERBATIM (no normalization): the declaration replay
    joins on byte equality, so "./decisions.md" never matches
    "decisions.md" — the join has no safety net (honest-limits design).
    """
    wf = data.get("workflow")
    rows = wf.get("artifacts") if isinstance(wf, dict) else None
    if not isinstance(rows, list):
        return ()
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        path = row.get("path")
        if isinstance(path, str) and path:
            out.append(path)
    return tuple(out)


def _safe(hook: str) -> str:
    return "".join(c if c.isalnum() or c == "_" else "_" for c in str(hook))


class CollectorMapper:
    """Stateful hook->event mapper (FK map + per-run seq counters, locked)."""

    def __init__(self, config=None):
        self.config = config
        self._parents: dict = {}     # child session -> parent session
        self._seq: dict = {}         # run_id -> next seq
        self._current_run: dict = {}  # session -> declared run_id. Root: minted
        #   on `import-profile`. Child: inherited from the parent's current run
        #   at spawn time (the spawn-time pin). Absent = undeclared -> drop.
        self._run_checks: dict = {}   # run_id -> () of {id, match} rows from
        #   the bound profile's workflow.checks (post_tool_call
        #   matches hook args against these when the typed status is "ok").
        self._start_info: dict = {}  # session -> {title, model} cached at start
        self._decls: list = []       # buffered {event_id, path}
        #   artifact declarations (drained by the pump onto the wire)
        # The capture model (disk-read) + its ADDITIVE
        # observations buffer — SEPARATE from _decls (the declarations
        # pipeline is UNCHANGED, byte-identical items; observations ride
        # their own wire key). _last_tc remembers the MINTED tool_call
        # event per session: the observation's attach anchor —
        # an observation names the SAME tool_call event the declaration
        # names; a dropped event leaves no anchor -> nothing buffered).
        self._capture = ArtifactCapture(resolver=self._artifact_resolver)
        self._observations: list = []
        self._last_tc: dict = {}
        self._lock = threading.Lock()
        # observability: events dropped because the session has NO declared
        # run (the absence law). Counter + once-per-session warn set so an empty
        # dashboard is diagnosable from the gateway log. Mutated only under
        # self._lock (in _event), so no separate synchronization needed.
        self.dropped_no_run = 0
        self._drop_notified: set = set()
        # deferred-bind self-heal: a session whose import grammar matched but
        # whose profile read FAILED still mints a run (the command ran), and we
        # remember {run_id, path} here so a LATER hook can re-attempt the read
        # and emit the profile_bound once the file becomes readable. The run
        # flows meanwhile; the bind (and any dashboard visibility) self-heals.
        self._pending_bind: dict = {}  # session -> {"run_id": str, "path": str}
        # observability: a session whose bind was deferred (grammar matched,
        # read failed) gets ONE INFO line so the operator can see WHY the run is
        # unbound — the old bare `except` swallowed this silently. Once per
        # session (not per self-heal re-attempt) so the gateway log stays clean.
        self._bind_defer_notified: set = set()
        # Pre-import replay buffer (marker reliability):
        # session -> deque of tool-call evidence entries. MEMORY-only:
        # ingest while the session has NO declared run; replayed
        # into the new run at declaration and cleared. NEVER
        # stored — the storage law is unchanged (no run, nothing stored).
        self._prebuf: dict = {}

    def run_id_for(self, session_id: str):
        """The session's CURRENT run — the UUIDv7 a root import minted, or the
        spawn-time pin a child inherited. None = undeclared (events drop)."""
        return self._current_run.get(str(session_id))

    def is_child(self, session_id: str) -> bool:
        return str(session_id) in self._parents

    def map_hook(self, hook, **kwargs):
        """Pure-in/pure-out; raises ValueError on un-rootable payloads.
        Unknown hooks -> [] (forward compat, docs: fields are additive).
        An event with no declared run drops (None) — the absence law."""
        with self._lock:
            handler = getattr(self, f"_{_safe(hook)}", None)
            if handler is None:
                return []
            return [e for e in handler(kwargs) if e is not None]

    # -------------------------------------------------- session lifecycle
    def _on_session_start(self, kw):
        sid = self._sid(kw)
        # Nothing auto-starts: a run exists only when an import declares it.
        # Cache the session's title/model so the declaring import can stamp
        # run_started with them.
        self._start_info[sid] = {
            "title": _str_or_none(kw.get("title")),
            "model": _str_or_none(kw.get("model") or kw.get("response_model"))}
        return []

    def _on_session_end(self, kw):
        sid = self._sid(kw)
        self._prebuf.pop(sid, None)  # buffer cleanup (bounded memory)
        self._last_tc.pop(sid, None)  # capture anchor cleanup (same law)
        if self.is_child(sid):
            return []  # worker_status is the subagent_stop fact
        if self.run_id_for(sid) is None:
            return []  # no declared run -> nothing to close
        reason = _str_or_none(kw.get("reason"))
        payload = {"status": self._end_status(kw, reason), "end_reason": reason}
        # Attach the RUN's accumulated token usage (from post_api_request
        # hooks), keyed by run_id (run-level, not session-level) — the
        # absence law: only when usage was actually observed, never a 0.
        # Not popped: each run_status carries the run's cumulative total, and
        # Argus's last-by-seq usage law keeps the final (complete) total.
        run_id = self.run_id_for(sid)
        usage = getattr(self, "_usage_buf", {}).get(run_id) if run_id else None
        if usage:
            payload["usage"] = usage
        return [self._event("run_status", "on_session_end", sid, kw, payload=payload)]

    def _on_session_reset(self, kw):
        old, new = kw.get("old_session_id"), kw.get("new_session_id")
        if old and new:
            self._parents.setdefault(str(new), str(old))
        if old:
            self._prebuf.pop(str(old), None)  # buffer cleanup
            self._last_tc.pop(str(old), None)  # capture anchor cleanup
        return []

    # ---------------------------------------------------------- turn face
    def _post_llm_call(self, kw):
        sid = self._sid(kw)
        out = []
        for role, key in (("user", "user_message"),
                          ("assistant", "assistant_response")):
            text = _text(kw.get(key))
            if text is not None:
                out.append(self._event("message", "post_llm_call", sid, kw,
                                       payload={"role": role, "text": text}))
        return out

    def _post_api_request(self, kw):
        # Capture per-LLM-call token usage from the post_api_request hook and
        # accumulate it per session; attached to run_status at session end.
        # The hook's `usage` summary carries prompt_tokens/total_tokens etc.
        # (normalized by Hermes via normalize_usage). Absent usage -> no-op.
        sid = self._sid(kw)
        usage = kw.get("usage")
        if not isinstance(usage, dict) or not usage:
            return []
        run_id = self.run_id_for(sid)
        if run_id is None:
            return []  # no declared run -> never fabricate
        buf = getattr(self, "_usage_buf", None)
        if buf is None:
            buf = self._usage_buf = {}
        acc = buf.setdefault(run_id, {})
        prompt = usage.get("prompt_tokens") or 0
        total = usage.get("total_tokens") or 0
        completion = usage.get("completion_tokens")
        if completion is None:
            completion = max(0, total - prompt)
        acc["input_tokens"] = acc.get("input_tokens", 0) + prompt
        acc["output_tokens"] = acc.get("output_tokens", 0) + completion
        # Per-worker (subagent) usage: if this session is a known child
        # (worker), also accumulate under the worker's session id so the
        # worker's token usage can be reported separately from the parent.
        parents = getattr(self, "_parents", {})
        if str(sid) in parents:
            wbuf = getattr(self, "_worker_usage_buf", None)
            if wbuf is None:
                wbuf = self._worker_usage_buf = {}
            wacc = wbuf.setdefault(str(sid), {"input_tokens": 0, "output_tokens": 0})
            wacc["input_tokens"] += prompt
            wacc["output_tokens"] += completion
        return []

    # --------------------------------------------------------- tool face
    def _pre_tool_call(self, kw):
        sid = self._sid(kw)
        name = _str_or_none(kw.get("tool_name"))
        if name is None:
            raise ValueError("pre_tool_call without tool_name (contract-required "
                             "payload 'name' is never fabricated)")
        args = _json_args(kw.get("args"))
        pid, checks, artifact_paths, matched, path, cd_dir = \
            self._profile_bound_from_args(args)
        # The capture model's PRE face — record the
        # pre-state (disk-read, capped) for every path this vocab tool
        # declares (the resolver is the candidate chain).
        # Called for EVERY tool call, declared or not: the pending map is
        # the model's state; the WIRE gate (an observation must name a
        # MINTED event) lives on the post face. Called under map_hook's
        # lock — never re-acquires (same law as _buffer_decls).
        self._capture.pre_tool_call(name, kw.get("args"), cd_dir)
        # Self-heal FIRST: a prior import in this session may have minted a
        # run but deferred its bind (the profile read failed then). Re-attempt
        # that read on every tool_call; once it succeeds, emit the profile_bound
        # the backend records. The run has been flowing all along.
        heal = self._heal_pending_bind(sid, kw, "pre_tool_call")
        # An import on a ROOT session DECLARES a run. Mint rules:
        #  * a read that SUCCEEDED always mints a fresh run — "each import = one
        #    task = one run" (test_second_import_mints_another_run);
        #  * a read that FAILED mints ONLY when the session has no current run
        #    yet — the command ran, so the run + event stream
        #    must exist even though the profile is unreadable. An already-
        #    declared session keeps its run (a failed re-read must not orphan it).
        # Bind (*** is emitted ONLY on a real read; otherwise deferred to a
        # later self-heal. Absence law: no grammar match -> no run; no successful
        # read -> no profile_id.
        should_mint = matched and not self.is_child(sid) and (
            pid is not None or self.run_id_for(sid) is None)
        if should_mint:
            run_id = new_event_id()
            self._current_run[sid] = run_id
            self._run_checks[run_id] = checks
            info = self._start_info.get(sid, {})
            started = self._event("run_started", "pre_tool_call", sid, kw,
                                  payload={"title": info.get("title"),
                                           "model": info.get("model")})
            tc = self._event("tool_call", "pre_tool_call", sid, kw,
                             payload={"name": name,
                                      "args_excerpt": _excerpt(args, _ARGS_EXCERPT_LEN)
                                      if args else None})
            self._buffer_decls(name, kw.get("args"), tc)
            self._remember_tc(sid, tc)
            out = [started, tc]
            if pid is not None:
                out.append(self._event("profile_bound", "pre_tool_call", sid, kw,
                                       payload={"profile_id": pid}))
            else:
                # Read failed — DEFER the bind: remember it so a later hook can
                # self-heal it once the file becomes readable. The run flows.
                self._pending_bind[sid] = {"run_id": run_id, "path": path,
                                           "cd_dir": cd_dir}
                # Surface the deferred bind ONCE per session. A bare read
                # failure would be swallowed silently — an operator with
                # an empty dashboard had no signal. Now the log says WHY the run
                # is unbound and how to fix it; the bind self-heals when readable.
                if sid not in self._bind_defer_notified:
                    self._bind_defer_notified.add(sid)
                    cands = self._profile_path_candidates(path, cd_dir)
                    _logger.info(
                        "argus-collector: session %s ran `import-profile %s` "
                        "but the profile could not be read (missing / unreadable "
                        "/ invalid) — the run is declared and its events flow, "
                        "but the bind is DEFERRED until the file is readable (it "
                        "will self-heal). Looked for it at: %s (session cwd = "
                        "%r). A RELATIVE path resolves against the session cwd, "
                        "NOT a `cd` in the command — if the profile lives in "
                        "another directory, re-import with an ABSOLUTE path.",
                        sid, path, "; ".join(cands), _session_cwd())
            # Pre-import replay: the buffer was popped BEFORE the try so a
            # replay defect can never resurrect entries or take down the
            # declaration events (fail-open, design doc honest-limits).
            buf = self._prebuf.pop(sid, None)
            if buf:
                try:
                    out.extend(self._replay_preimport(buf, sid, checks,
                                                      artifact_paths))
                except Exception:
                    _logger.warning(
                        "argus-collector: pre-import replay failed (fail-open)"
                        " — the declaration events stand", exc_info=True)
            return heal + out
        # Normal path: the observed tool_call (+ profile_bound when a CHILD
        # session imports — that binds the worker, never mints a run). _event
        # drops (None) when no run is declared, so map_hook filters it out.
        out = [self._event("tool_call", "pre_tool_call", sid, kw,
                           payload={"name": name,
                                    "args_excerpt": _excerpt(args, _ARGS_EXCERPT_LEN)
                                    if args else None})]
        self._buffer_decls(name, kw.get("args"), out[0])
        self._remember_tc(sid, out[0])
        if pid is not None:
            out.append(self._event("profile_bound", "pre_tool_call", sid, kw,
                                   payload={"profile_id": pid}))
        return heal + out

    def _heal_pending_bind(self, sid, kw, hook):
        """Deferred self-heal. A session whose import grammar matched but
        whose profile read FAILED minted a run and stored {run_id, path, cd_dir} in
        ``_pending_bind``. On a LATER hook, re-attempt the read; if it now
        succeeds, emit the profile_bound (real profile_id) so the backend can
        record the binding and the run becomes visible. Returns [] when there is
        nothing pending or the read still fails (the run keeps flowing; the bind
        simply waits). Never fabricates: a profile_id only ever comes from a
        successful read."""
        sid = str(sid)
        pend = self._pending_bind.get(sid)
        if pend is None:
            return []
        # NOTE: the pre-import buffer was popped at the original declaration
        # — heal NEVER replays (design doc's deferred-bind limit).
        pid, checks, _ = self._read_profile(pend["path"],
                                            cd_dir=pend.get("cd_dir"))
        if pid is None:
            return []  # still unreadable — keep the run flowing, bind waits
        run_id = pend["run_id"]
        self._run_checks[run_id] = checks
        del self._pending_bind[sid]
        return [self._event("profile_bound", hook, sid, kw,
                            payload={"profile_id": pid})]

    def _buffer_decls(self, name, args, tool_call_event):
        """Buffer the artifact declarations the FULL
        hook args carry — the collector IS the observation layer (the
        client agent pays ZERO load: the args are the hook kwargs it
        already sent; extraction is derivation, not a duty-shift). A
        declaration rides the MINTED tool_call event_id; when the event
        DROPPED (no declared run) there is no event_id to attach ->
        buffer NOTHING (the door's strictness law: a declaration must
        name an event that exists). Vocabulary: the VENDORED table
        (artifact_vocab) — read-class/terminal/execute_code declare
        NOTHING (never extract, never guess). Called under map_hook's lock — never
        re-acquires."""
        if tool_call_event is None:
            return
        event_id = tool_call_event["event_id"]
        for cand in artifact_candidates(name, args):
            self._decls.append({"event_id": event_id,
                                "path": cand["path"]})

    def _remember_tc(self, sid, tool_call_event):
        """Remember the MINTED tool_call event as this session's attach
        anchor for the capture observations — an observation's
        event_id = the SAME minted tool_call event the declaration names —
        the join is clean). A DROPPED event (no declared run) leaves NO
        anchor: the post face then buffers NOTHING (door strictness — an
        observation must name an event that exists, or the whole batch
        400s). Same law as _buffer_decls' dropped-event gate."""
        if tool_call_event is None:
            self._last_tc.pop(sid, None)
        else:
            self._last_tc[sid] = tool_call_event["event_id"]

    def declarations_drain(self) -> list[dict]:
        """Pop the buffered declarations {event_id, path} — lock-protected
        like the seq counters (called from the pump thread; map_hook's
        lock is NOT held here). Empty list = nothing buffered (honest
        absence — the source never said)."""
        with self._lock:
            out = self._decls
            self._decls = []
            return out

    def observations_drain(self) -> list[dict]:
        """Pop the buffered capture observations — lock-protected like
        the seq counters / declarations_drain (called from the pump
        thread; map_hook's lock is NOT held here). Empty list = nothing
        buffered (honest absence). The buffer is SEPARATE from ``_decls``:
        the declarations pipeline is UNCHANGED (byte-identical items —
        the scope law); observations ride their own additive wire key."""
        with self._lock:
            out = self._observations
            self._observations = []
            return out

    def _profile_path_candidates(self, raw: str, cd_dir=None) -> list:
        """Candidate filesystem paths for an import arg, in priority order —
        the first that EXISTS wins. The client agent runs
        ``argus import-profile <path>`` from its session workspace, but the
        collector lives in the gateway process (a different cwd), so a path can
        arrive in a form the gateway cannot open directly:
          1. the raw arg — an absolute native path, or one that already exists
             as-is;
          2. an MSYS drive mapping — git-bash on Windows hands the collector
             ``/c/Users/...`` which native ``open()`` mis-resolves against the
             current drive root; map the single-letter drive to ``C:/Users/...``
             so the real file is found;
          3. for a RELATIVE arg, the session-cwd join (the agent's workspace);
          4. for a RELATIVE arg, the ``cd <dir>`` target parsed from
             the command string — the gateway can't see the client shell's cd,
             so ``cd <subdir> && import <rel>`` resolves here (MSYS-mapped like
             the raw arg). A miss adds no candidate; the absence law is untouched.
        Pure — returns the candidate list; the caller picks the first isfile.
        """
        cands = [raw]
        win = _win_path(raw)
        if win != raw:
            cands.append(win)
        if not os.path.isabs(raw):
            base = _session_cwd()
            if base:
                cands.append(os.path.join(base, raw))
            if cd_dir:
                cands.append(os.path.join(_win_path(cd_dir), raw))
        return cands

    def _resolve_profile_path(self, raw: str, cd_dir=None) -> str:
        """Resolve an import arg's path for reading via the candidate chain
        (``_profile_path_candidates``): return the first candidate that exists
        as a file, else fall back to the raw arg so ``open()`` fails and the
        absence law drops the bind (never fabricate a profile_id)."""
        for cand in self._profile_path_candidates(raw, cd_dir):
            if os.path.isfile(cand):
                return cand
        return raw

    def _artifact_resolver(self, raw: str, cd_dir=None):
        """The ArtifactCapture resolver (reuse the candidate
        chain ``_profile_path_candidates`` for all disk reads). The FIRST
        EXISTING candidate wins. When nothing exists yet (the ADDED case —
        the common write flow) the answer is the candidate the tool WILL
        write: the first ABSOLUTE candidate (the raw arg itself when
        absolute; the session-cwd join for a relative path — the agent's
        workspace, where its tools write). A relative path with NO absolute
        candidate anywhere is UNRESOLVABLE from the gateway (its cwd is
        unrelated to the session) -> None, and the capture model skips the
        path (honest absence — never a fabricated pre-state). This is the
        ``str | None`` resolver contract the capture module
        documents ("built on _profile_path_candidates: the first existing
        candidate wins, None when unresolvable") — ``_profile_path_candidates``
        itself returns a candidate LIST, so the injection is this wrapper,
        not the raw chain method."""
        cands = self._profile_path_candidates(raw, cd_dir)
        for cand in cands:
            if os.path.isfile(cand):
                return cand
        for cand in cands:
            if os.path.isabs(cand):
                return cand
        return None

    def _read_profile(self, path: str, cd_dir=None):
        """Read the profile file at ``path`` (resolved via the candidate chain)
        and return ``(profile_id, checks, artifact_paths)`` — the real
        ``meta.id``, the ``workflow.checks`` tuple, and the verbatim
        ``workflow.artifacts`` path tuple (leg-3 join). Degrades to
        ``(None, (), ())`` on ANY defect (missing/unreadable file, malformed
        TOML, absent/empty meta.id).
        Never raises. This is the ONLY source of a profile_id (absence law)."""
        try:
            with open(self._resolve_profile_path(path, cd_dir), "rb") as fh:
                data = tomllib.load(fh)
        except Exception:  # OSError (missing/unreadable), TOMLDecodeError, ...
            return None, (), ()
        if not isinstance(data, dict):
            return None, (), ()
        meta = data.get("meta")
        pid = meta.get("id") if isinstance(meta, dict) else None
        pid = pid if isinstance(pid, str) and pid else None
        return pid, _workflow_checks(data), _workflow_artifact_paths(data)

    def _profile_bound_from_args(self, args):
        """Detect an import-profile invocation in the command-carrying args
        fields. Returns ``(profile_id, checks, artifact_paths, matched,
        path, cd_dir)`` — ``artifact_paths`` feeds the declaration replay:
          * ``matched`` — the grammar matched, i.e. the session RAN an import
            command. This is INDEPENDENT of whether the read succeeded, so
            a run can be declared on the command alone;
          * ``path`` — the raw profile path the grammar captured (None if no
            match);
          * ``cd_dir`` — the ``cd <dir>`` target parsed from the command before
            the import (None if there is no preceding cd);
          * ``profile_id`` / ``checks`` — the REAL read result, ``(None, ())``
            unless a read actually succeeded (absence law: a profile_id only ever
            comes from a successful read).
        The grammar is applied ONLY to the command-carrying fields
        (``_scan_targets``) — never to prose fields (content / old_text /
        new_string), so quoting the command in a memory/write_file/patch call
        cannot mint a ghost run.
        Never raises: the heuristic must never take the tool_call event down."""
        for target in _scan_targets(args):
            m = _IMPORT_PROFILE_RE.search(target)
            if m is None:
                continue
            # The path is the first non-None capture group — the regex
            # captures it as double-quoted | single-quoted | bare, and exactly
            # one of the three alternatives matches (the others are None).
            path = next((g for g in m.groups() if g is not None), None)
            if path is None:
                continue
            # The `cd <dir>` target in effect at the import — the
            # gateway can't see the client shell's cd, so parse it here and
            # thread it into the read so a relative path resolves against it.
            cd_dir = _cd_target_before(target, m.start())
            pid, checks, artifact_paths = self._read_profile(
                path, cd_dir=cd_dir)
            return pid, checks, artifact_paths, True, path, cd_dir
        return None, (), (), False, None, None

    def _buffer_preentry(self, sid, kw):
        """Buffer one pre-import tool-call evidence entry (MEMORY-only).

        Ingest face of the replay buffer: called from _post_tool_call ONLY
        while the session has no declared run and the typed status is "ok"
        (error/blocked calls are not phase evidence; declared sessions are
        handled by the live path). The entry keeps what the replay needs
        and nothing more: the command-carrying fields (prose
        fields are NEVER scanned), the artifact path candidates (vocab-
        gated), the observer mirror keys (a replayed event carries the
        same metadata face), and the observed time. NEVER stored as events
        — the storage law is unchanged: no run, nothing stored. Bounded per
        session (deque maxlen) and in session count (_PREBUF_SESSIONS_MAX,
        oldest evicted).
        """
        buf_max = getattr(self.config, "preimport_buf_max", 200)
        if buf_max <= 0:
            return
        args_str = _json_args(kw.get("args"))
        entry = {
            "t": _now_iso(),
            "name": _str_or_none(kw.get("tool_name")),
            "cmd": " ".join(_scan_targets(args_str)),
            "paths": tuple(c["path"] for c in
                           artifact_candidates(kw.get("tool_name"),
                                               kw.get("args"))),
            "ok": True,
            "mirror": {k: kw[k] for k in _MIRROR_KEYS
                       if kw.get(k) is not None},
        }
        if (sid not in self._prebuf
                and len(self._prebuf) >= _PREBUF_SESSIONS_MAX):
            self._prebuf.pop(next(iter(self._prebuf)))  # oldest session
            _logger.debug("argus-collector: pre-import buffer session cap "
                          "reached — evicted the oldest session's buffer")
        self._prebuf.setdefault(sid, deque(maxlen=buf_max)).append(entry)

    def _replay_preimport(self, entries, sid, checks, artifact_paths):
        """Replay buffered pre-import evidence under the JUST-declared run.

        Replays the marker legs that mirror live post_tool_call
        (check-hit + mark-gate + mark-iteration) plus the declaration
        leg. No validation — the backend drops unknown check ids:
          leg 1: ok-status entry whose command string hits a bound check's
                 match tokens -> stage_marker{gate, check id} (break after
                 the first hit, like live);
          leg 2: `argus mark-gate <id>` command form -> stage_marker.
          leg 3: `argus mark-iteration <id>` command form ->
                 iteration_marker{check_id} (fix-loop replay — pre-import
                 fix-loop evidence must NOT be dropped).
        ``artifact_paths`` drives leg 4 (below). Emitted events
        carry occurred_at = the buffered observation time (honest timeline);
        seq is assigned here (arrival order). Called under map_hook's lock —
        never re-acquires. The CALLER pops the buffer and owns fail-open.
        """
        out = []
        for e in entries:
            if checks and e["cmd"]:
                for check in checks:
                    if _args_hit(e["cmd"], check["match"]):
                        out.append(self._event(
                            "stage_marker", "post_tool_call", sid, e["mirror"],
                            payload={"stage_kind": "gate",
                                     "stage_name": check["id"]},
                            occurred_at=e["t"]))
                        break
            m = _MARK_GATE_RE.search(e["cmd"] or "")
            if m is not None:
                out.append(self._event(
                    "stage_marker", "post_tool_call", sid, e["mirror"],
                    payload={"stage_kind": "gate", "stage_name": m.group(1)},
                    occurred_at=e["t"]))
            # Leg 3 (fix-loop replay): the mark-iteration
            # convention command — mirrors the live iteration_marker leg so
            # pre-import fix-loop evidence is replayed, not silently dropped.
            # Same payload shape as live ({check_id}); a string leg (needs no
            # checks), so it replays even on a deferred bind, like leg 2. The
            # buffer only ingests ok-status entries — no ok re-check here.
            m_iter = _MARK_ITERATION_RE.search(e["cmd"] or "")
            if m_iter is not None:
                out.append(self._event(
                    "iteration_marker", "post_tool_call", sid, e["mirror"],
                    payload={"check_id": m_iter.group(1)},
                    occurred_at=e["t"]))
            # Leg 4: artifact declarations. A buffered write/patch
            # whose path VERBATIM-matches a declared workflow artifact ->
            # replay the tool_call (occurred_at = observation time) and
            # attach the declaration to its event_id (the door's
            # strictness law: a declaration must name an event that
            # exists). _decls append is lock-safe: under map_hook's lock,
            # same law as _buffer_decls.
            if artifact_paths and e["paths"]:
                for p in e["paths"]:
                    if p in artifact_paths:  # verbatim membership — no normalize
                        tc = self._event(
                            "tool_call", "post_tool_call", sid, e["mirror"],
                            payload={"name": e["name"],
                                     "args_excerpt": _excerpt(
                                         e["cmd"] or "; ".join(e["paths"]),
                                         _ARGS_EXCERPT_LEN)},
                            occurred_at=e["t"])
                        if tc is not None:
                            out.append(tc)
                            self._decls.append({"event_id": tc["event_id"],
                                                "path": p})
                            # (leg-4 capture): the replayed
                            # write's content at REPLAY time, typed Added —
                            # the pre-state was never observed (the work
                            # happened before the run existed:
                            # best effort, never a fabricated pre-state).
                            # Same event_id as the declaration (the clean
                            # join). The ADDITIVE buffer — the declaration
                            # item itself is UNCHANGED.
                            obs = self._capture.replay_added(
                                p, tc["event_id"])
                            if obs is not None:  # secret path -> no capture
                                self._observations.append(obs)
        return out

    def _post_tool_call(self, kw):
        sid = self._sid(kw)
        status = _str_or_none(kw.get("status"))
        result = kw.get("result")
        if result is not None and not isinstance(result, str):
            result = json.dumps(result, default=str)
        # tri-state ok: True ONLY for "ok"; False ONLY for explicit "error";
        # blocked/cancelled/unknown/silent => key ABSENT (dropped below).
        ok = {"ok": True, "error": False}.get((status or "").lower())
        # Pre-import replay buffer (ingest face): while the session has NO
        # declared run, keep ok-status evidence in MEMORY for the
        # declaration-time replay. Wire behavior is unchanged —
        # events still drop via _event (absence law).
        if ok and self.run_id_for(sid) is None:
            self._buffer_preentry(sid, kw)
        out = [self._event("tool_result", "post_tool_call", sid, kw,
                           payload={"name": _str_or_none(kw.get("tool_name")),
                                    "ok": ok,
                                    "text_excerpt": _excerpt(result, _TOOL_RESULT_CAP)
                                    if result else None})]
        # Observe a check PASS — the host's typed status
        # "ok" + the hook args hitting a bound check's flat match token list.
        # Reuses the EXISTING stage_marker kind (no new wire kind, no openapi
        # change); a marker for an undeclared run drops via _event (absence law).
        run_id = self.run_id_for(sid)
        if run_id is not None and (status or "").lower() == "ok":
            args = _json_args(kw.get("args"))
            if args:
                for check in self._run_checks.get(run_id, ()):
                    if _args_hit(args, check["match"]):
                        marker = self._event(
                            "stage_marker", "post_tool_call", sid, kw,
                            payload={"stage_kind": "gate",
                                     "stage_name": check["id"]})
                        if marker is not None:
                            out.append(marker)
                        break  # Only one marker per tool call
                # the mark-gate convention command — the `argus mark-gate
                # <check-id>` command form inside the args string (prose/comment
                # mentions without the command form no longer
                # match), with the host's typed status "ok" — emits the SAME
                # stage_marker shape (frozen wire: kind gate, name = the check
                # id). The id is NOT validated against _run_checks (backend
                # drops unknowns); an undeclared run drops via _event (absence
                # law), as above.
                m = _MARK_GATE_RE.search(args)
                if m is not None:
                    marker = self._event(
                        "stage_marker", "post_tool_call", sid, kw,
                        payload={"stage_kind": "gate",
                                 "stage_name": m.group(1)})
                    if marker is not None:
                        out.append(marker)
                # (fix-loop tracking): the mark-iteration convention
                # command — "mark-iteration <check-id>" after each FAILED test
                # run during a fix loop. Emits iteration_marker events to track
                # how many iterations have been attempted for each check.
                m_iter = _MARK_ITERATION_RE.search(args)
                if m_iter is not None:
                    iter_marker = self._event(
                        "iteration_marker", "post_tool_call", sid, kw,
                        payload={"check_id": m_iter.group(1)})
                    if iter_marker is not None:
                        out.append(iter_marker)
                # the mark-stage convention command (stage declaration) — the
                # `argus mark-stage <node-id>` command form. Emits a plan_task
                # stage_marker (the tasks-projection lane, tasks.py) so the
                # declared node lights up as a stated phase; when the emitter
                # is a subagent the child-session stamp makes _event carry
                # worker_id, so a worker chip lands on the node. Distinct
                # semantic from mark-gate (check completion)
                # — subagents emit this at work start.
                m_stage = _MARK_STAGE_RE.search(args)
                if m_stage is not None:
                    stage_marker = self._event(
                        "stage_marker", "post_tool_call", sid, kw,
                        payload={"stage_kind": "plan_task",
                                 "stage_name": m_stage.group(1)})
                    if stage_marker is not None:
                        out.append(stage_marker)
        # The capture model's POST face + the deletion
        # scan. post_tool_call reads the FINAL disk state and emits ONLY
        # on a real change (the no-change gate); post_scan runs after ANY
        # tool call (deletion detection = disk-existence checks, never
        # shell grammar). Both are gated on the attach
        # anchor: the observation's event_id must be a MINTED tool_call
        # event (the declaration join). With no run declared
        # the pre-side event dropped — there is no event to name, so the
        # buffer stays EMPTY (door strictness: an unknown event_id 400s
        # the whole batch). Under map_hook's lock — never re-acquires.
        anchor = self._last_tc.get(sid)
        if anchor is not None:
            obs = self._capture.post_tool_call(kw.get("tool_name"),
                                               kw.get("args"), anchor, None)
            if obs is not None:
                self._observations.append(obs)
            for scan_obs in self._capture.post_scan(anchor, None):
                self._observations.append(scan_obs)
        return out

    # ------------------------------------------------------ subagent face
    def _subagent_start(self, kw):
        parent, child = kw.get("parent_session_id"), kw.get("child_session_id")
        if not child or not parent:
            raise ValueError("subagent_start without parent/child session ids")
        self._parents.setdefault(str(child), str(parent))
        # Spawn-time pin: the child rides the run its parent is in RIGHT NOW.
        # A later parent re-import does not drag an already-spawned worker along.
        pin = self._current_run.get(str(parent))
        if pin is not None:
            self._current_run[str(child)] = pin
        return [self._event("worker_spawned", "subagent_start", str(child), kw,
                            payload={"goal_excerpt": _excerpt(kw.get("child_goal"), _GOAL_CAP)
                                     if kw.get("child_goal") else None,
                                     "model": _str_or_none(kw.get("model"))},
                            worker=str(child), parent_worker=str(parent))]

    def _subagent_stop(self, kw):
        parent, child = kw.get("parent_session_id"), kw.get("child_session_id")
        if not child:
            raise ValueError("subagent_stop without child_session_id")
        if parent:
            self._parents.setdefault(str(child), str(parent))
        raw = _str_or_none(kw.get("child_status") or kw.get("status"))
        status = _STATUS_MAP.get(raw.lower(), "unknown") if raw else "unknown"
        payload = {"status": status}
        # Attach the worker's accumulated token usage (absence law: only when
        # usage was actually observed for this worker session).
        wusage = getattr(self, "_worker_usage_buf", {}).pop(str(child), None)
        if wusage:
            payload["usage"] = wusage
        return [self._event("worker_status", "subagent_stop", str(child), kw,
                            payload=payload,
                            worker=str(child),
                            parent_worker=str(parent) if parent else None)]

    # ----------------------------------------------------------- helpers
    def _sid(self, kw) -> str:
        sid = kw.get("session_id")
        if not sid:
            raise ValueError("hook payload without session_id cannot root a run")
        return str(sid)

    def _end_status(self, kw, reason) -> str:
        if kw.get("completed") is True:
            return "done"
        if kw.get("interrupted") is True:
            return "interrupted"
        if reason and any(m in reason.lower() for m in _FAIL_MARKERS):
            return "failed"
        if reason and reason.lower() in _END_REASON_MAP:
            return _END_REASON_MAP[reason.lower()]
        return "unknown"  # never a defaulted done

    def _event(self, kind, hook, session_id, kw, payload,
               worker=None, parent_worker=None, occurred_at=None):
        run_id = self.run_id_for(session_id)
        if run_id is None:
            # No declared run for this session (undeclared, or a worker whose
            # parent had no run at spawn) — drop. Iron law: never fabricate.
            # Observable: count every drop + warn ONCE per session (never per
            # event — zero spam) so "why is my dashboard empty?" is answerable
            # from the gateway log without reading source.
            self.dropped_no_run += 1
            sid = str(session_id)
            if sid not in self._drop_notified:
                self._drop_notified.add(sid)
                _logger.info(
                    "argus-collector: session %s has NO declared run — its "
                    "events are dropped. Declare one by running "
                    "`argus import-profile <profile.toml>` in that session "
                    "(the argus-profile-forge skill forges one).", sid)
            return None
        seq = self._seq.get(run_id, 0)
        self._seq[run_id] = seq + 1
        event_id = new_event_id()
        meta = {"origin": "live", "hook": hook}
        if self.config is not None:
            meta["profile"] = getattr(self.config, "profile", "default")
        for key in _MIRROR_KEYS:
            if key in kw and kw[key] is not None:
                meta[key] = kw[key]
        trace = {"run_id": run_id}
        if worker is not None:
            trace["worker_id"] = worker
        elif self.is_child(session_id):
            # Child sessions self-identify as the worker; root events carry no
            # worker_id (they ARE the run's main face).
            trace["worker_id"] = session_id
        if parent_worker is None and self.is_child(session_id):
            parent_worker = str(self._parents[str(session_id)])
        if parent_worker is not None:
            trace["parent_worker_id"] = parent_worker
        return {
            "event_id": event_id,
            "occurred_at": occurred_at or _now_iso(),
            "source": {"runtime": "hermes", "native_id": str(session_id),
                       "native_type": hook, "raw_ref": f"raw://live/{event_id}"},
            "trace": trace,
            "seq": seq,
            "kind": kind,
            "payload": {k: v for k, v in payload.items() if v is not None},
            "metadata": meta,
        }