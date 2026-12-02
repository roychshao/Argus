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

Push path (T2): mapped events go to an in-memory queue;
pump() — on the dedicated background thread when config.background, or
driven manually by tests — write-aheads to the spool, POSTs
{base_url}/ingest with origin="live" (urllib, stdlib-only), and follows
reliability-spec §Retry/§Offline Buffer: exponential backoff 1s->60s on
failure (§Retry bullet 1, next_retry_delay), batch splitting at the door
caps (§Retry bullet 3), dead-letter for every non-retryable outcome and
for per-event rejected dispositions inside a 200 (review F-1) — the
buffer never silently drops.
"""
import json
import logging
import threading
import urllib.error
import urllib.request
from collections import deque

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
                 mapper=None, spool=None, reconciler=None):
        self.config = config or CollectorConfig()
        self.base_url = self.config.base_url
        self.mapper = mapper or CollectorMapper(self.config)
        self.spool = spool or Spool(self.config.spool_path,
                                    dead_letter_path=self.config.dead_letter_path,
                                    max_bytes=self.config.spool_max_bytes)
        if not self.spool.path.parent.is_dir():
            # T3 hardening: the reconciler side now shares the plugin-data
            # dir (state + ledger); first-run hosts where Hermes has not
            # created it yet would make EVERY pump fail with ENOENT. The
            # host normally owns this dir (docs 'Store durable state',
            # #UNVERIFIED U4) — this only removes the silent-wheel-spin.
            try:
                self.spool.path.parent.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass                            # pump stays fail-open
        self._pending: list[dict] = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._fail_streak = 0           # consecutive drain failures -> §Retry backoff
        self._restore_seq_from_spool()  # restart-resume: §Ordering slots continue, not restart
        # T3: the 對帳臂. Built lazily-cheap (no I/O in __init__ beyond the
        # spool it borrows); the db high-water reseed closes task-2's
        # post-drain-crash window (task-2-report concerns).
        self._last_reconcile = {"at": 0.0}
        self._reconcile_time = 0.0
        if reconciler is not None:
            self.reconciler = reconciler
        elif self.config.reconcile_enabled:
            from .reconciler import Reconciler
            self.reconciler = Reconciler(self.config, spool=self.spool)
        else:
            self.reconciler = None       # importer-only == v0.0.4.x, untouched
        if self.reconciler is not None:
            self._seed_seq_from_db()     # db high-water closes task-2's
            # post-drain-crash window for BOTH construction paths (injected
            # reconciler in tests == production path: same reseed contract).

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
        the whole spool in §5 order, and settle it chunk by chunk:
        200 -> events leave the buffer; per-event REJECTED results are
        dead-lettered, never silently dropped (review F-1, §Idempotency
        bullet 3: the integrator MUST stop re-sending them); retryable
        transport/5xx/408/429 answers retain the rest of the buffer and
        arm the §Retry backoff (next_retry_delay); non-retryable 4xx
        dead-letters its chunk (same content, same fate — §Retry bullet 2).
        Returns {posted, spooled, results, events, failed, rejected,
        dead_lettered}.
        """
        with self._lock:
            events, self._pending = self._pending, []
        if events:
            try:
                self.spool.append_many(events)
            except OSError:                     # disk full MID-BATCH (F-T2-3):
                buffered = self.spool.last_batch_buffered
                with self._lock:                # records[buffered:] only re-queue —
                    self._pending = events[buffered:] + self._pending
                # the durably-fsynced head STAYS on disk (re-queueing it would
                # re-append and re-POST a duplicate: the 31-for-30 window).
                _logger.warning("argus-collector: spool write failed "
                                "(%d event(s) durably buffered, %d re-queued "
                                "in memory); retry backoff armed",
                                buffered, len(events) - buffered)   # body-free
                self._fail_streak += 1
                return {"posted": 0, "spooled": buffered, "results": [],
                        "events": events, "failed": True,
                        "rejected": 0, "dead_lettered": 0}
        try:
            batch = self.spool.events()          # §5 drain order
        except OSError:
            _logger.warning("argus-collector: spool read failed; nothing "
                            "posted this round (retry backoff armed)")
            self._fail_streak += 1
            return {"posted": 0, "spooled": 0, "results": [], "events": [],
                    "failed": True, "rejected": 0, "dead_lettered": 0}
        if not batch:
            return {"posted": 0, "spooled": 0, "results": [], "events": [],
                    "failed": False, "rejected": 0, "dead_lettered": 0}
        results, failed = [], False
        dead_ids: set[str] = set()
        dead_lettered = rejected = 0
        queue = deque(self._chunks(batch))     # §Retry bullet 3: split, never drop
        while queue:
            chunk = queue.popleft()
            status, body = self._post(chunk)
            if status == 200 and body is not None:
                chunk_results = body.get("results", [])
                results.extend(chunk_results)
                self._fail_streak = 0
                by_id = {e.get("event_id"): e for e in chunk}
                rejects = [r for r in chunk_results
                           if r.get("disposition") == "rejected"]
                if rejects:                      # F-1: dead-letter, never re-send
                    reasons: dict[str, int] = {}
                    for r in rejects:
                        ev = by_id.get(r.get("event_id"))
                        if ev is None:
                            continue
                        reason = str(r.get("reason") or "rejected")
                        self.spool.dead_letter(ev, reason)
                        dead_ids.add(ev["event_id"])
                        dead_lettered += 1
                        rejected += 1
                        reasons[reason] = reasons.get(reason, 0) + 1
                    _logger.warning(
                        "argus-collector: %d event(s) rejected inside a 200 "
                        "batch (%s) — dead-lettered, not re-sent "
                        "(§Idempotency/§Retry)",
                        len(rejects),
                        ", ".join(f"{k} x{v}" for k, v in sorted(reasons.items())))
            elif status == 413:  # §Retry bullet 3: batch-too-large MUST be
                if len(chunk) > 1:          # split and re-sent, NEVER dropped
                    mid = len(chunk) // 2
                    queue.appendleft(chunk[mid:])
                    queue.appendleft(chunk[:mid])
                    continue
                self.spool.dead_letter(chunk[0], "http-413-oversized-event")
                dead_ids.add(chunk[0].get("event_id"))
                dead_lettered += 1
                _logger.warning("argus-collector: single event exceeds the "
                                "door batch cap — dead-lettered (count only)")
            elif status in self._RETRY_STATUSES or status >= 500:
                failed = True                    # §Retry bullet 2: RETRY
                break                            # transport pain: keep the rest
            else:                                # other 4xx: dead-letter chunk
                for e in chunk:
                    self.spool.dead_letter(e, f"http-{status}")
                    dead_ids.add(e.get("event_id"))
                    dead_lettered += 1
                _logger.warning("argus-collector: /ingest answered non-retryable "
                                "HTTP %s — %d event(s) dead-lettered (§Retry "
                                "bullet 2), not retried", status, len(chunk))
        try:
            if failed and not dead_ids:
                pass                             # BASE discipline: spool untouched
            else:                                # settle dead-lettered ids out
                all_recs = self.spool.read_all()
                kept = [r for r in all_recs if UNDELIVERED_KEY in r
                        or (failed and r.get("event_id") not in dead_ids)]
                self.spool.rewrite(kept)
        except OSError:
            _logger.warning("argus-collector: spool settle-write failed; "
                            "already-posted events replay as duplicates (§5 "
                            "at-least-once x idempotency)")
        # T3 wiring: the delivery ledger — one line per SETTLED door
        # outcome, the cross-arm slot signal the reconciler reads (never
        # raises; fail-open).
        try:
            from .reconciler import append_ledger
            append_ledger(self.config.ledger_path, batch, results, "live",
                          trigger=self.config.ledger_compact_trigger_lines,
                          closed_tail=self.config.ledger_closed_tail_lines)
        except Exception as exc:
            _logger.warning("argus-collector: ledger write skipped (%s)",
                            type(exc).__name__)
        if failed:
            self._fail_streak += 1
            _logger.warning("argus-collector: push failed, spool retained; "
                            "next retry in %.1fs (§Retry backoff)",
                            self.next_retry_delay())
            return {"posted": 0, "spooled": len(batch), "results": results,
                    "events": batch, "failed": True,
                    "rejected": rejected, "dead_lettered": dead_lettered}
        return {"posted": len(batch), "spooled": 0, "results": results,
                "events": batch, "failed": False,
                "rejected": rejected, "dead_lettered": dead_lettered}

    #: §Retry bullet 2: retryable answers (0 == transport failure/timeout).
    _RETRY_STATUSES = frozenset({0, 408, 429})

    def _chunks(self, batch):
        """§Retry bullet 3 / integration-contract §2: split at <=500 events
        and <= batch_max_bytes; every event is submitted exactly once."""
        chunk, size = [], 256                      # envelope headroom
        for e in batch:
            b = len(json.dumps(e, default=str).encode("utf-8")) + 1
            if chunk and (len(chunk) >= self.config.batch_max_events
                          or size + b > self.config.batch_max_bytes):
                yield chunk
                chunk, size = [], 256
            chunk.append(e)
            size += b
        if chunk:
            yield chunk

    def next_retry_delay(self) -> float:
        """§Retry bullet 1: base 1s, x2 per consecutive failure, cap 60s,
        reset on the next success — with FULL JITTER by default (contract
        MUST, reliability-spec.md:46-47; config.retry_full_jitter=False is
        the deterministic-test seam only, see task-2-report fix round)."""
        import random
        delay = min(self.config.retry_base_s * (2 ** max(self._fail_streak - 1, 0)),
                    self.config.retry_cap_s)
        if self.config.retry_full_jitter and self._fail_streak:
            delay = random.random() * delay        # full jitter (per AWS arc)
        return delay

    def status(self) -> dict:
        """Simple status getter (F-1): dead-letter count + drop counter
        surface here for the T3 reconciler's honest-gap arithmetic; the
        reconcile arm adds its ledger/cursor summary (T3 status wiring).
        Never raises."""
        try:
            spooled = len(self.spool.events())
        except Exception:
            spooled = -1
        try:
            dl = self.spool.dead_letter_count()
        except Exception:
            dl = -1
        out = {"spooled": spooled, "pending": len(self.peek()),
               "dead_letter": dl, "dropped": self.spool.dropped_count,
               "fail_streak": self._fail_streak}
        if self.reconciler is not None:
            try:
                out["reconcile"] = self.reconciler.status()
            except Exception as exc:
                out["reconcile"] = {"error": type(exc).__name__}
        else:
            out["reconcile"] = {"enabled": False}
        return out

    def _restore_seq_from_spool(self) -> None:
        """Restart-resume (Task 2 BUILD: ordering preserved): a fresh
        mapper must continue each run's seq PAST the highest buffered
        slot, or post-restart events would occupy taken (run_id, seq)
        slots and die as dead-letters. Buffer-local read, fail-open."""
        try:
            for r in self.spool.events():
                run_id = (r.get("trace") or {}).get("run_id")
                seq = r.get("seq")
                if run_id is None or not isinstance(seq, int):
                    continue
                if seq + 1 > self.mapper._seq.get(run_id, 0):
                    self.mapper._seq[run_id] = seq + 1
        except Exception as exc:
            _logger.warning("argus-collector: seq restore skipped (%s)",
                            type(exc).__name__)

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

    # ----------------------------------------------------- reconcile arm

    def _seed_seq_from_db(self) -> None:
        """Startup reseed (task-2-report concern closure): the mapper's
        per-run counters continue PAST the db-side R4 high-water, so
        post-restart events never re-occupy stored slots. Fail-open."""
        try:
            self.reconciler.seed_mapper_seq(self.mapper)
        except Exception as exc:
            _logger.warning("argus-collector: db seq seed skipped (%s)",
                            type(exc).__name__)

    def reconcile_tick(self) -> dict:
        """Drive one reconciler pass (the background loop calls this on
        config.reconcile_interval_s; tests call it directly). Fail-open:
        any reconciler surprise is logged by class name, never raised
        into the host or the pump loop."""
        if self.reconciler is None:
            return {"disabled": True, "pushed": 0}
        import time as _t
        try:
            stats = self.reconciler.tick()
        except Exception as exc:               # tick() is already fail-open
            stats = {"error": type(exc).__name__}
        self._last_reconcile = stats
        self._reconcile_time = _t.time()
        return stats

    # ----------------------------------------------------- background

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, daemon=True,
                                        name="argus-collector-push")
        self._thread.start()

    def _loop(self) -> None:
        import time as _t
        while not self._stop.is_set():
            failed = False
            try:
                stats = self.pump()
                failed = stats.get("failed", False)
            except Exception as exc:        # pump is fail-open toward the host too
                _logger.warning("argus-collector pump iteration failed (%s)",
                                type(exc).__name__)
                failed = True
            # T3: the 對帳臂 ticks on its own period — a raising/slow db
            # never starves the push loop (reconcile_tick is fail-open).
            if (self.reconciler is not None
                    and _t.time() - self._reconcile_time
                    >= self.config.reconcile_interval_s):
                try:
                    self.reconcile_tick()
                except Exception as exc:
                    _logger.warning("argus-collector: reconcile tick failed "
                                    "fail-open (%s)", type(exc).__name__)
            # §Retry bullet 1: after a failure the poll interval is replaced
            # by the exponential schedule (mutation gate iii: strip this and
            # the retry-count test goes RED). No spin on disk-full either.
            self._stop.wait(self.next_retry_delay() if failed
                            else self.config.poll_interval_s)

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
