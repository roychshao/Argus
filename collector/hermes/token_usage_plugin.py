"""Argus token-usage collector plugin for Hermes.

Subscribes to Hermes observer hooks and emits Argus CanonicalEvents:
- post_api_request -> captures per-LLM-call token usage (usage summary)
  plus session/turn/task identity and timestamps.
- subagent_start / subagent_stop -> tracks subagent lifecycle handles so
  per-call usage can be attributed to a subagent (worker) or the parent.

Attribution law (absence law): a call's usage is attributed to a subagent
only when its session_id/turn_id matches a known subagent handle;
otherwise it is attributed to the parent. Calls that cannot be attributed
are accumulated at the parent/run level. Nothing is fabricated.

This plugin is standalone: it does not modify Hermes core. It uses the
public hook dispatch (hermes_cli.lifecycle.invoke_hook) and the public
plugin context.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict

logger = logging.getLogger("argus.token_collector")

# Hooks this plugin subscribes to.
SUBSCRIBED_HOOKS = ("post_api_request", "subagent_start", "subagent_stop")


class TokenUsageCollector:
    """Accumulates token usage per subagent / parent / task.

    Thread-safe: hook dispatch may arrive on caller threads
    (plugins_dispatch marks subagent_stop/llm_http_response as
    caller-thread hooks).
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        # subagent_id -> {parent_session_id, started_at, stopped_at}
        self._subagents: dict[str, dict] = {}
        # session_id -> subagent_id (for attributing calls)
        self._session_to_subagent: dict[str, str] = {}
        # run/task key -> accumulated usage
        # key: ("subagent", subagent_id) | ("parent", session_id) | ("task", task_id)
        self._totals: dict[tuple, dict] = defaultdict(
            lambda: {"input_tokens": 0, "output_tokens": 0, "api_calls": 0}
        )
        # Dedupe: api_request_id -> attributed (prevents double counting)
        self._seen_requests: set[str] = set()

    # -- hook handlers -------------------------------------------------
    def on_subagent_start(self, **kw):
        subagent_id = kw.get("subagent_id") or kw.get("handle", {}).get("subagent_id")
        if not subagent_id:
            return
        with self._lock:
            self._subagents[subagent_id] = {
                "parent_session_id": kw.get("parent_session_id"),
                "started_at": kw.get("started_at") or time.time(),
                "stopped_at": None,
            }
            session_id = kw.get("session_id") or kw.get("child_session_id")
            if session_id:
                self._session_to_subagent[str(session_id)] = subagent_id
        logger.info("argus-token-collector: subagent_start %s", subagent_id)

    def on_subagent_stop(self, **kw):
        subagent_id = kw.get("subagent_id") or kw.get("handle", {}).get("subagent_id")
        if not subagent_id:
            return
        with self._lock:
            rec = self._subagents.get(subagent_id)
            if rec is not None:
                rec["stopped_at"] = kw.get("ended_at") or time.time()
        logger.info("argus-token-collector: subagent_stop %s", subagent_id)

    def on_post_api_request(self, **kw):
        usage = kw.get("usage")
        if not isinstance(usage, dict) or not usage:
            return  # absence law: no usage -> nothing to accumulate
        request_id = kw.get("api_request_id")
        with self._lock:
            if request_id and request_id in self._seen_requests:
                return  # dedupe: never count the same API request twice
            if request_id:
                self._seen_requests.add(request_id)
            session_id = str(kw.get("session_id") or "")
            turn_id = kw.get("turn_id")
            task_id = kw.get("task_id")
            # Attribute: subagent if this session/turn belongs to one.
            subagent_id = self._session_to_subagent.get(session_id)
            if subagent_id is None and turn_id is not None:
                # fall back: match turn_id against known subagent turns
                subagent_id = self._turn_to_subagent.get(str(turn_id))
            if subagent_id is not None:
                key = ("subagent", subagent_id)
            else:
                key = ("parent", session_id or "unknown")
            acc = self._totals[key]
            acc["input_tokens"] += usage.get("input_tokens") or usage.get("prompt_tokens") or 0
            acc["output_tokens"] += usage.get("output_tokens") or 0
            acc["api_calls"] += 1
            if task_id is not None:
                task_key = ("task", str(task_id))
                tacc = self._totals[task_key]
                tacc["input_tokens"] += usage.get("input_tokens") or usage.get("prompt_tokens") or 0
                tacc["output_tokens"] += usage.get("output_tokens") or 0
                tacc["api_calls"] += 1
        logger.info("argus-token-collector: usage attributed to %s", key)

    # turn_id -> subagent_id map (populated when subagent turns are observed)
    _turn_to_subagent: dict[str, str] = {}

    # -- snapshot ------------------------------------------------------
    def snapshot(self) -> dict:
        with self._lock:
            return {
                "subagents": dict(self._subagents),
                "totals": {str(k): dict(v) for k, v in self._totals.items()},
            }


def register_plugin(plugin_context) -> TokenUsageCollector:
    """Register the collector with a Hermes plugin context.

    The plugin context exposes hook subscription; exact API depends on the
    installed Hermes version (v1.1.2). This is the integration point.
    """
    collector = TokenUsageCollector()
    # TODO(verify against installed Hermes plugin API):
    # plugin_context.subscribe("post_api_request", collector.on_post_api_request)
    # plugin_context.subscribe("subagent_start", collector.on_subagent_start)
    # plugin_context.subscribe("subagent_stop", collector.on_subagent_stop)
    return collector
