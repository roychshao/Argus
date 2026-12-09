"""Hermes observer hooks -> Argus Event Protocol mapper (v0.0.5 T1).

Mapping table (plan Task 1 Step 2; recon §4 — hook kwargs shapes cited to
https://hermes-agent.nousresearch.com/docs/developer-guide/observer-hooks
fetched 2026-12-02):

| hook (kwargs per docs)                     | canonical event(s)                       |
|--------------------------------------------|------------------------------------------|
| on_session_start (session_id[, model])     | run_started  (payload from present fields)|
| post_llm_call (session_id, user_message,   | message(role=user) + message(role=assistant)
|   assistant_response[, model, turn_id])    |   — empty side omitted (iron law 2)      |
| pre_tool_call (session_id, tool_name,      | tool_call {name, args_excerpt(200)}      |
|   args, tool_call_id, turn_id, ...)        |                                          |
| post_tool_call (… + result, status,        | tool_result {name, ok, text_excerpt(400)}|
|   duration_ms, error_type)                 |   ok = (status == "ok"); hook status and |
|                                            |   duration mirror in metadata            |
| subagent_start (parent/child_session_id,   | worker_spawned {goal_excerpt(500)}       |
|   child_goal, child_role, parent_turn_id)  |                                          |
| subagent_stop (parent/child_session_id,    | worker_status {status via importer's}    |
|   child_status, duration_ms)               |   status_map (runtimes/hermes._mapping)  |
| on_session_end (session_id[, completed,    | run_status {status, end_reason}          |
|   interrupted, reason])                    |   status ALWAYS present, never defaulted |
|                                            |   done (contracts/reliability-spec §     |
|                                            |   Assignment Matrix completeness row)    |
| on_session_reset (old/new_session_id)      | NO event in T1: records the FK link so   |
|                                            |   the root walk follows the new identity  |

Status vocabulary honesty: tool ``status`` (ok|error|blocked|cancelled —
docs §Tool Lifecycle) maps onto the frozen tool_result payload as
``ok: bool`` + metadata mirror; run/worker statuses map into the closed
6-value EventStatus via the importer's own tables so both arms agree.
``post_llm_call`` has NO dedicated kind because the contract's ``message``
kind IS the faithful representation (role+text, == the importer's message
events) — no UNKNOWN-kind rule needed; a hook payload that cannot be
rooted to a session_id is a mapper ValueError (fail-open wrapper spools
it — collector/plugin_entry.py), never a fabricated trace.

run_id derivation (recon §4.2, design §1): run_id = the ROOT session id —
the same rule as the importer arm's ``_root_of`` (parent_session_id FK
walk, cycle-guarded). The hook face learns the FK from subagent_start
(parent/child ids) and on_session_reset links; determinism is pinned by
tests/test_collector_live_loop.py::test_same_session_same_run_id_across_arms.

Id/sequence discipline: event_id minted HERE (reliability-spec §ID +
§Assignment Matrix live row: integrator mints, UUIDv7 via argus.events.
new_event_id), raw_ref = raw://live/<same-uuid> (§1 pairing), seq =
arrival-ordered per-run counter (§Ordering: source unordered ->
occurred_at order; live arrival order IS occurred_at order).

Thread safety: hooks may fire from any host thread; every map_hook call
runs under one lock, so (run_id, seq) assignment and the FK map stay
consistent. Mapping functions are otherwise pure over (kwargs, state).
"""
import json
import threading
from datetime import datetime, timezone

from argus.backend import runtimes_registry
from argus.artifacts_grammar import artifact_candidates
from argus.events import new_event_id
# Z-CAR B1: the SAME closed-set literal the read plane matches on —
# one fact source for the writer-side tool-kind rule (argus/skill_def.py:
# FULL_TEXT_CARRIER_TOOLS == frozenset({SKILL_VIEW})).
from argus.skill_def import is_full_text_carrier

from .skeleton import apply_tier

# Verified-format helpers come through the sanctioned bridge (same objects
# the normalizer uses — excerpts and status vocabularies stay arm-identical).
_RT = runtimes_registry.runtime_module("hermes")
_excerpt = _RT._excerpt
_mapping = _RT._mapping

#: canonical-side caps — mirrored from argus/backend/normalizers/hermes.py
#: (MESSAGE_TEXT_CAP :83, TOOL_RESULT_CAP :85, GOAL_CAP :87). Kept as
#: literals with the cite (importing that module would pull the whole
#: backend normalizer for three integers).
MESSAGE_TEXT_CAP = 2000
TOOL_RESULT_CAP = 400
GOAL_CAP = 500

#: kwargs mirrored into event metadata (source-native fields ONLY — the
#: metadata contract's rule; the keys below are exactly the observer
#: correlation/lifecycle fields the docs name).
_MIRROR_KEYS = (
    "session_id", "task_id", "turn_id", "api_request_id", "tool_call_id",
    "parent_session_id", "child_session_id", "parent_turn_id",
    "parent_subagent_id", "child_subagent_id", "child_role",
    "duration_ms", "status", "error_type", "error_message",
    "model", "platform", "telemetry_schema_version",
    "completed", "interrupted", "reason", "is_first_turn",
)

#: run_status evidence order (docs §Session Lifecycle: completed /
#: interrupted / reason are the session-end fields).
_FAIL_MARKERS = _mapping["fail_text_markers"]
_END_REASON_MAP = _mapping["end_reason_map"]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _text(content) -> str | None:
    """message.text discipline == normalizers/hermes.py _text: first 2000
    chars AS-IS; absent/empty stays absent (iron law 2)."""
    if not isinstance(content, str) or not content:
        return None
    return content[:MESSAGE_TEXT_CAP]


def _json_args(args) -> str | None:
    if args is None:
        return None
    return args if isinstance(args, str) else json.dumps(args, default=str)


def derive_run_id(session_id: str, parents: dict[str, str]) -> str:
    """Walk the child->parent map to the root session id — the collector-
    face twin of normalizers/hermes.py ``_root_of`` (ruling R2). Unknown
    owner -> itself (top-level run). Cycle-guarded exactly like the
    reference (seen-set), so a pathological map terminates honestly."""
    cur, seen = str(session_id), set()
    while cur in parents and cur not in seen:
        seen.add(cur)
        nxt = parents[cur]
        if nxt is None:
            break
        cur = str(nxt)
    return cur


class CollectorMapper:
    """Stateful hook->event mapper (FK map + per-run seq counters)."""

    def __init__(self, config=None):
        from .config import CollectorConfig
        self.config = config or CollectorConfig()
        self._parents: dict[str, str] = {}     # child session -> parent session
        self._seq: dict[str, int] = {}         # run_id -> next seq
        self._lock = threading.Lock()

    # ---------------------------------------------------------- state

    def run_id_for(self, session_id: str) -> str:
        return derive_run_id(str(session_id), self._parents)

    def is_child(self, session_id: str) -> bool:
        return str(session_id) in self._parents

    # ------------------------------------------------------- entrypoint

    def map_hook(self, hook: str, **kwargs) -> list[dict]:
        """Pure-in/pure-out mapping; raises ValueError on payloads that
        cannot be rooted (the fail-open wrapper spools those). Unknown
        hooks are ignored (forward compatibility — docs: fields are
        additive)."""
        with self._lock:
            handler = getattr(self, f"_{_safe(hook)}", None)
            if handler is None:
                return []
            return handler(kwargs)

    # ------------------------------------------------- session lifecycle

    def _on_session_start(self, kw):
        sid = self._sid(kw)
        if self.is_child(sid):
            # Child identity is owned by subagent_start (worker_spawned);
            # the importer arm maps child session ROWS the same way
            # (normalizers/hermes.py _session_events) — no run_started.
            return []
        return [self._event("run_started", "on_session_start", sid, kw,
                            payload={"title": _str_or_none(kw.get("title")),
                                     "model": _str_or_none(kw.get("model") or kw.get("response_model")),
                                     "runtime_version": None})]

    def _on_session_end(self, kw):
        sid = self._sid(kw)
        if self.is_child(sid):
            return []            # worker_status is the subagent_stop fact
        reason = _str_or_none(kw.get("reason"))
        return [self._event("run_status", "on_session_end", sid, kw,
                            payload={"status": self._end_status(kw, reason),
                                     "end_reason": reason})]

    def _on_session_reset(self, kw):
        old, new = kw.get("old_session_id"), kw.get("new_session_id")
        if old and new:
            # FK mirror for the root walk (docs: reset moves one identity
            # to a new one). Whether state.db rows link the same way is an
            # on-host reconcile fact (recon §5 Q-list) — reconciler (T3)
            # owns the truth; emitting no event keeps the live face honest.
            self._parents.setdefault(str(new), str(old))
        return []

    # -------------------------------------------------------- turn face

    def _post_llm_call(self, kw):
        sid = self._sid(kw)
        out = []
        for role, key in (("user", "user_message"), ("assistant", "assistant_response")):
            text = _text(kw.get(key))
            if text is not None:
                out.append(self._event("message", "post_llm_call", sid, kw,
                                       payload={"role": role, "text": text}))
        return out

    # --------------------------------------------------------- tool face

    def _pre_tool_call(self, kw):
        sid = self._sid(kw)
        name = _str_or_none(kw.get("tool_name"))
        if name is None:
            # F-3 (task-1-review): ToolCallPayload.required == [name]
            # (openapi:493-497). A payload without tool_name cannot root a
            # contract-valid tool_call — refuse at the mapper edge (ValueError,
            # à la _sid); the fail-open wrapper spools it as an _undelivered_hook
            # trace, the door never sees a schema-invalid event.
            raise ValueError("pre_tool_call without tool_name (contract-required "
                             "payload 'name' is never fabricated — iron law 2)")
        args = _json_args(kw.get("args"))
        events = [self._event("tool_call", "pre_tool_call", sid, kw,
                              payload={"name": name,
                                       "args_excerpt": _excerpt(args, _mapping["args_excerpt_len"])
                                       if args else None})]
        # v0.0.7 T1 (Route A, live arm): the SAME grammar table the
        # historical normalizer fans out from — fed the RAW kwargs args
        # BEFORE _json_args serialization (Review Focus 2: the full
        # object is in hand at emit time, so a path past the 200-char
        # excerpt cap survives whole). tool_call first, then its
        # artifacts, in table-key order.
        for cand in artifact_candidates(name, kw.get("args")):
            events.append(self._event("artifact", "pre_tool_call", sid, kw,
                                      payload={"path": cand["path"],
                                               "artifact_kind":
                                                   cand["artifact_kind"]}))
        return events

    def _post_tool_call(self, kw):
        sid = self._sid(kw)
        status = _str_or_none(kw.get("status"))
        name = _str_or_none(kw.get("tool_name"))
        result = kw.get("result")
        if result is not None and not isinstance(result, str):
            result = json.dumps(result, default=str)
        # Z-CAR B1 write point 1 (plan §3 B1; live arm): a skill_view
        # result is emitted AS-IS — no _norm whitespace collapse, no
        # TOOL_RESULT_CAP slice. The door makes the received event its
        # own raw twin (ingest.py), so the full verbatim text lands in
        # the raw plane and skill_def's sha pins the FULL text face.
        # Every other tool kind keeps the old 400-cap path byte-for-byte
        # (differential proof: tests/test_v011_zcar_differential.py).
        if result and is_full_text_carrier(name):
            face = result
        else:
            face = _excerpt(result, TOOL_RESULT_CAP) if result else None
        return [self._event("tool_result", "post_tool_call", sid, kw,
                            payload={"name": name,
                                     "ok": status == "ok",
                                     "text_excerpt": face})]

    # ------------------------------------------------------ subagent face

    def _subagent_start(self, kw):
        parent, child = kw.get("parent_session_id"), kw.get("child_session_id")
        if not child or not parent:
            raise ValueError("subagent_start without parent/child session ids")
        self._parents.setdefault(str(child), str(parent))
        return [self._event("worker_spawned", "subagent_start", str(child), kw,
                            payload={"goal_excerpt": _excerpt(kw.get("child_goal"), GOAL_CAP)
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
        status = _mapping["status_map"].get(raw.lower(), "unknown") if raw else "unknown"
        return [self._event("worker_status", "subagent_stop", str(child), kw,
                            payload={"status": status},
                            worker=str(child),
                            parent_worker=str(parent) if parent else None)]

    # ----------------------------------------------------------- helpers

    def _sid(self, kw) -> str:
        sid = kw.get("session_id")
        if not sid:
            raise ValueError(f"hook payload without session_id cannot root a run")
        return str(sid)

    def _end_status(self, kw, reason) -> str:
        if kw.get("completed") is True:
            return "done"                      # positive completion evidence
        if kw.get("interrupted") is True:
            return "interrupted"
        if reason and any(m in reason.lower() for m in _FAIL_MARKERS):
            return "failed"
        if reason and reason.lower() in _END_REASON_MAP:
            return _END_REASON_MAP[reason.lower()]
        return "unknown"                       # never a defaulted done

    def _event(self, kind, hook, session_id, kw, payload,
               worker=None, parent_worker=None) -> dict:
        run_id = self.run_id_for(session_id)
        seq = self._seq.get(run_id, 0)
        self._seq[run_id] = seq + 1
        event_id = new_event_id()
        meta = {
            "origin": "live",                  # F2: existing free-valued field
            "tier": self.config.tier,
            "profile": self.config.profile,
            "hook": hook,
        }
        for key in _MIRROR_KEYS:
            if key in kw and kw[key] is not None:
                meta[key] = kw[key]
        trace = {"run_id": run_id}
        if worker is not None:
            trace["worker_id"] = worker
        elif kind not in ("run_started", "run_status"):
            # == importer _message_events/_owner_ctx: every fact is traced
            # to the session that owns it (root or child), always.
            trace["worker_id"] = session_id
        if parent_worker is None and self.is_child(session_id):
            parent_worker = str(self._parents[str(session_id)])
        if parent_worker is not None:
            trace["parent_worker_id"] = parent_worker
        event = {
            "event_id": event_id,
            "occurred_at": _now_iso(),
            "source": {"runtime": "hermes", "native_id": str(session_id),
                       "native_type": hook, "raw_ref": f"raw://live/{event_id}"},
            "trace": trace,
            "seq": seq,
            "kind": kind,
            "payload": {k: v for k, v in payload.items() if v is not None},
            "metadata": meta,
        }
        # R-COL-1 tier seam (design §2, T4): full == identity; skeleton
        # strips the prose bodies but KEEPS the fingerprint whitelist
        # channel (tool name + skill_view markers extracted from args).
        # The metadata.tier marker is set above BEFORE the transform, so
        # a skeleton run is honestly labelled regardless of its payload.
        return apply_tier(event, self.config.tier)


def _safe(hook: str) -> str:
    return "".join(c if c.isalnum() or c == "_" else "_" for c in str(hook))


def _str_or_none(value):
    return value if isinstance(value, str) and value else None
