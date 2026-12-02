"""argus-collector plugin entry — the Hermes plugin SDK surface (T1 skeleton).

SDK shape (VERIFIED against docs fetched 2026-12-02 — cited, not guessed):
- a plugin ships ``plugin.yaml`` + ``__init__.py`` exposing
  ``register(ctx)`` and calls ``ctx.register_hook(name, callback)`` for
  every observer hook it consumes
  (https://hermes-agent.nousresearch.com/docs/developer-guide/plugins);
- hook callbacks receive keyword arguments and should accept ``**kwargs``
  (additive-field compatibility); every payload carries
  ``telemetry_schema_version == "hermes.observer.v1"``; callbacks are
  fail-open HOST-side too (Hermes catches and warns) and the docs
  explicitly endorse offloading network export to a background thread
  (https://hermes-agent.nousresearch.com/docs/developer-guide/observer-hooks).

# UNVERIFIED on-host (confirm on GX10 / sandbox-Hermes first run — see
# docs/runtime-integration-guide.md appendix "Collector plugin surface"):
#   U1  register() return value / whether the host passes a settings dict
#       (plugin.yaml config_schema -> ctx) — this seam takes config only
#       via module-global override or the optional kwarg below.
#   U2  whether CHILD sessions also fire on_session_start/end and the
#       ordering vs subagent_start/stop (mapper rule: a session already
#       registered as a child yields no run events).
#   U3  exact on_session_* / subagent_* field availability per host build
#       (docs name completed/interrupted/reason and child_status-class
#       fields "where available" / "role/status fields").
#   U4  plugin_data_dir()/ctx.state durability surface for the spool path
#       (T1 falls back to ~/.hermes/plugin-data/argus-collector/, config.py).
Any of these resolving differently is an adapter fix in THIS file only —
mapper/spool/config are host-agnostic.

Fail-open discipline (v0.0.5 Global Constraints): NOTHING raised inside
the collector may surface to the host. handle() catches every exception,
logs a warning naming only the hook + exception class (never payload
content — Review Focus 1), and spools a ``_undelivered_hook`` record so
the fact is not silently lost.

Push path (T1 minimal): mapped events go to an in-memory queue;
pump() — on the dedicated background thread when config.background, or
driven manually by tests — write-aheads to the spool, POSTs
{base_url}/ingest with origin="live" (urllib, stdlib-only), and on any
transport failure leaves the spool intact (no silent drop). Backoff,
splitting and dead-letter arrive in T2 (design §3).
"""
import json
import logging
import threading
import urllib.error
import urllib.request

from .config import CollectorConfig
from .mapper import CollectorMapper
from .spool import Spool, UNDELIVERED_KEY

_logger = logging.getLogger("argus.collector")

#: every hook the collector consumes (recon §4.1 minus api_* — usage
#: telemetry is optional scope; tool/session/turn/subagent are the T1 set).
HOOK_NAMES = (
    "on_session_start",
    "on_session_end",
    "on_session_reset",
    "pre_tool_call",
    "post_tool_call",
    "post_llm_call",
    "subagent_start",
    "subagent_stop",
)


class Collector:
    """Queue + fail-open wrapper + push pump (skeleton)."""

    def __init__(self, config: CollectorConfig | None = None, *,
                 mapper=None, spool=None):
        self.config = config or CollectorConfig()
        self.base_url = self.config.base_url
        self.mapper = mapper or CollectorMapper(self.config)
        self.spool = spool or Spool(self.config.spool_path)
        self._pending: list[dict] = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------ host surface

    def handle(self, hook: str, **kwargs) -> None:
        """The callback body registered with the host. Never raises."""
        try:
            events = self.mapper.map_hook(hook, **kwargs)
            if events:
                with self._lock:
                    self._pending.extend(events)
        except Exception as exc:            # fail-open: host sees nothing
            try:                            # log NAMES only, never payload
                _logger.warning("argus-collector hook %s failed fail-open (%s); "
                                "hook payload spooled undelivered", hook,
                                type(exc).__name__)
            except Exception:
                pass
            try:
                self.spool.append({UNDELIVERED_KEY: hook,
                                   "captured_at": _now_iso(),
                                   "kwargs": kwargs})
            except Exception:               # spool itself must not explode upward
                _logger.warning("argus-collector: spool write failed for %s", hook)

    # ------------------------------------------------------------ pump

    def peek(self) -> list[dict]:
        with self._lock:
            return list(self._pending)

    def pump(self) -> dict:
        """Drain the queue -> POST /ingest. Write-ahead into the spool
        FIRST (at-least-once §5 — a crash mid-POST loses nothing), replay
        the whole spool, and empty it only when the door answered 200.
        Returns {"posted","spooled","results","events"}."""
        with self._lock:
            events, self._pending = self._pending, []
        if events:
            self.spool.append_many(events)
        batch = self.spool.events()
        if not batch:
            return {"posted": 0, "spooled": 0, "results": [], "events": []}
        results, ok = [], True
        for i in range(0, len(batch), self.config.batch_max_events):
            chunk = batch[i:i + self.config.batch_max_events]
            status, body = self._post(chunk)
            if status == 200 and body is not None:
                results.extend(body.get("results", []))
            else:
                ok = False
                break               # transport/door pain: keep the WHOLE spool
        if ok:
            kept = [r for r in self.spool.read_all() if UNDELIVERED_KEY in r]
            self.spool.rewrite(kept)
            return {"posted": len(batch), "spooled": 0,
                    "results": results, "events": batch}
        _logger.warning("argus-collector: push failed, %d event(s) retained "
                        "in spool (retry policy is T2)", len(batch))
        return {"posted": 0, "spooled": len(batch), "results": [],
                "events": batch}

    def _post(self, events) -> tuple[int, dict | None]:
        body = json.dumps({"events": events, "origin": "live"}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/ingest", data=body, method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_s) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            _logger.warning("argus-collector: /ingest answered HTTP %s", exc.code)
            return exc.code, None
        except Exception as exc:            # URLError, timeout, refused...
            _logger.warning("argus-collector: /ingest unreachable (%s)",
                            type(exc).__name__)
            return 0, None

    # ----------------------------------------------------- background

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, daemon=True,
                                        name="argus-collector-push")
        self._thread.start()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.pump()
            except Exception as exc:        # pump is fail-open toward the host too
                _logger.warning("argus-collector pump iteration failed (%s)",
                                type(exc).__name__)
            self._stop.wait(self.config.poll_interval_s)

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None


def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


# ------------------------------------------------------------- SDK surface

def register(ctx, config: CollectorConfig | None = None) -> Collector:
    """Hermes plugin entry point (docs/developer-guide/plugins — the host
    calls ``register(ctx)``; the optional config kwarg is the test/host
    override seam, # UNVERIFIED U1). Registers exactly the consumed hooks
    (observer-hooks perf rule) and starts the dedicated push thread."""
    col = Collector(config or CollectorConfig.from_env())
    for hook in HOOK_NAMES:
        ctx.register_hook(hook, _callback_for(col, hook))
    if col.config.background:
        col.start()
    return col


def _callback_for(col: Collector, hook: str):
    def _cb(**kwargs):
        col.handle(hook, **kwargs)
    _cb.__name__ = f"argus_collector_{hook}"
    return _cb
