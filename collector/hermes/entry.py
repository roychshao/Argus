"""argus-collector plugin entry — minimal rebuild (2026-12-12).

Standalone Hermes native plugin: ``register(ctx)`` registers exactly the 8
consumed observer hooks; a ``Collector`` holds an in-memory bounded queue +
a daemon push thread that POSTs batches to ``/ingest``. Every callback is
fail-open — nothing is raised to the host; a failure logs the hook + the
exception CLASS only (never payload content). On persistent push failure the
batch is re-queued (bounded) then dropped with a warning — never silent,
never raised into the agent loop.

SDK shape (docs/developer-guide/plugins + /observer-hooks): a plugin ships
``plugin.yaml`` + ``__init__.py`` exposing ``register(ctx)``; callbacks
accept ``**kwargs``; the host injects ``telemetry_schema_version``; network
export is offloaded to a background thread (endorsed by the docs).

CUT for minimal (vs the pre-full-cut collector): spool write-ahead, dead-letter,
reconciler reconciliation arm, delivery ledger, restart seq-restore. Additive later.
"""
import json
import logging
import random
import threading
import urllib.error
import urllib.request
from collections import deque

from .config import CollectorConfig
from .mapper import CollectorMapper

_logger = logging.getLogger("argus.collector")

#: every hook the collector consumes (the live-push core set).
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

#: retryable transport/HTTP answers (0 == transport failure/timeout).
_RETRY_STATUSES = frozenset({0, 408, 429})

#: bounded in-memory queue (minimal — no disk spool). On overflow the oldest
#: are dropped and counted (status().dropped), so the loss is observable.
_QUEUE_MAX = 10_000

#: v0.0.19 Task 2 — the observations HOLD queue caps: 500 entries OR
#: ~64 MB summed content bytes, WHICHEVER HITS FIRST. Overflow drops the
#: OLDEST (one log line + the _dropped_obs counter — fail-open).
#: Module-level so tests can monkeypatch them (same convention as the
#: mapper's _PREBUF_SESSIONS_MAX).
_OBS_MAX_ENTRIES = 500
_OBS_MAX_BYTES = 64 * 1024 * 1024


class Collector:
    """In-memory queue + fail-open handle + background push pump."""

    def __init__(self, config=None, *, mapper=None):
        self.config = config or CollectorConfig()
        self.base_url = self.config.base_url
        self.mapper = mapper or CollectorMapper(self.config)
        self._pending = deque(maxlen=_QUEUE_MAX)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None
        self._fail_streak = 0
        self._dropped = 0
        self._posted = 0
        # v0.0.19 Task 2: the observations hold queue — bounded (caps
        # above), HOLD-UNTIL-CONFIRMED: an observation leaves it ONLY on
        # a 2xx confirmation (a transport failure re-queues it with its
        # event). Mutated only on the pump thread (absorb/retire); the
        # lock guards the cross-thread readers (status).
        self._observations = deque()
        self._obs_bytes = 0     # summed content bytes (byte-cap currency)
        self._dropped_obs = 0   # overflow drops (observable loss counter)

    # ------------------------------------------------------ host surface
    def handle(self, hook, **kwargs):
        """The callback body registered with the host. Never raises."""
        try:
            events = self.mapper.map_hook(hook, **kwargs)
            if events:
                with self._lock:
                    # the deque silently drops its oldest on overflow; count
                    # it so status() reports the loss instead of hiding it
                    overflow = max(0, len(self._pending) + len(events)
                                   - _QUEUE_MAX)
                    self._pending.extend(events)
                    if overflow:
                        self._dropped += overflow
                if overflow:
                    try:
                        _logger.warning(
                            "argus-collector: pending queue at cap %d — "
                            "dropped %d event(s) (oldest first)",
                            _QUEUE_MAX, overflow)
                    except Exception:
                        pass
        except Exception as exc:  # fail-open: the host sees nothing
            try:
                _logger.warning("argus-collector hook %s failed fail-open (%s)",
                                hook, type(exc).__name__)
            except Exception:
                pass

    def peek(self):
        with self._lock:
            return list(self._pending)

    # ------------------------------------------------------------- pump
    def pump(self):
        """Drain queue -> chunk -> POST /ingest. Returns a stats dict.

        200 -> events leave the buffer. 413 on a multi-event chunk -> split
        and retry the halves. Retryable (0/408/429/5xx) -> re-queue (front,
        order-preserving) + arm the backoff. Other 4xx -> drop + warn (a
        non-retryable schema/policy refusal is not re-sent).

        v0.0.19 Task 2: the capture observations ride the POST body under
        the additive ``artifact_observations`` key — ONLY entries whose
        event_id rides the chunk (the decls rule; door strictness).
        HOLD-UNTIL-CONFIRMED: observations leave the bounded queue ONLY
        on a 2xx confirmation; a transport failure re-queues them with
        their event (Roy rejected best-effort loss — the transcript net
        is impossible for captured content). Unlike the declarations
        (drained fresh per pump, lost on re-queue), the held observations
        survive the retry."""
        with self._lock:
            events = list(self._pending)
            self._pending.clear()
        # Task 2: the mapper's buffered observations move into the bounded
        # hold queue FIRST (overflow -> drop-oldest + ONE log line).
        self._absorb_observations()
        if not events:
            return {"posted": 0, "failed": False, "dropped": 0}
        # Task 6 (live arm): the mapper's buffered artifact declarations
        # ride the POST body (the ONE additive optional request key).
        # A declaration rides ONLY the chunk containing its event_id —
        # the door's strictness law (unknown event_id -> 400 whole
        # batch) can never be tripped by a 413 split. Re-queued events
        # lose their declarations (honest best-effort; the transcript
        # backfill is the retroactive safety net).
        decls = self.mapper.declarations_drain()
        retry_buf = []
        posted = 0
        for chunk in self._chunks(events):
            ride = self._ride_observations(chunk)
            status, body = self._post(chunk, decls, ride)
            if status == 200:
                # a 200 carries a per-event results list; a rejected event
                # is NOT stored, so it must not count as posted (review 4)
                results = body.get("results") if isinstance(body, dict) else None
                rejected = sum(1 for r in (results or [])
                               if isinstance(r, dict)
                               and r.get("disposition") == "rejected")
                posted += len(chunk) - rejected
                if rejected:
                    self._dropped += rejected
                    try:
                        _logger.warning(
                            "argus-collector: /ingest 200 rejected %d of %d "
                            "event(s) — counted dropped, not posted",
                            rejected, len(chunk))
                    except Exception:
                        pass
                self._fail_streak = 0
                # CONFIRMED -> the riding observations leave the queue
                self._retire_observations(ride)
            elif status == 413 and len(chunk) > 1:
                mid = len(chunk) // 2
                for sub in (chunk[:mid], chunk[mid:]):
                    sub_ride = self._ride_observations(sub)
                    s, sub_body = self._post(sub, decls, sub_ride)
                    if s == 200:
                        # same law as the main loop: a rejected event is
                        # not stored, so it does not count as posted
                        results = (sub_body.get("results")
                                   if isinstance(sub_body, dict) else None)
                        rej = sum(1 for r in (results or [])
                                  if isinstance(r, dict)
                                  and r.get("disposition") == "rejected")
                        posted += len(sub) - rej
                        if rej:
                            self._dropped += rej
                        self._retire_observations(sub_ride)
                    elif s in _RETRY_STATUSES or s >= 500:
                        retry_buf.extend(sub)  # transport pain: keep + back off
                        self._fail_streak += 1
                    else:
                        # non-retryable 4xx: drop, never re-queue — a schema
                        # refusal will not succeed on retry, and the main
                        # loop already drops these (review point 4c)
                        self._dropped += len(sub)
                        self._fail_streak += 1
            elif status in _RETRY_STATUSES or status >= 500:
                retry_buf.extend(chunk)  # transport pain: keep + back off
                self._fail_streak += 1
            else:  # non-retryable 4xx: drop (warn), never re-send
                self._dropped += len(chunk)
                self._fail_streak += 1
                try:
                    _logger.warning("argus-collector: /ingest answered "
                                    "non-retryable HTTP %s — dropped %d event(s)",
                                    status, len(chunk))
                except Exception:
                    pass
        if retry_buf:
            with self._lock:
                before = len(self._pending)
                self._pending.extendleft(reversed(retry_buf))
                after = len(self._pending)
                if after < before + len(retry_buf):  # queue overflow dropped some
                    self._dropped += (before + len(retry_buf)) - after
        self._posted += posted
        return {"posted": posted, "failed": bool(retry_buf), "dropped": self._dropped}

    # ------------------------------------------------- observations queue
    def _absorb_observations(self):
        """Move the mapper's buffered observations into the bounded
        hold-queue (overflow -> drop-oldest + ONE log line + counter).
        Guarded fail-open: an ADDITIVE-channel defect must never take the
        shipped events channel down (the pump's whole point)."""
        try:
            drained = self.mapper.observations_drain()
        except Exception as exc:
            try:
                _logger.warning(
                    "argus-collector: observations drain failed fail-open "
                    "(%s)", type(exc).__name__)
            except Exception:
                pass
            return
        for obs in drained:
            self._add_observation(obs)

    def _add_observation(self, obs):
        """Bounded append into the hold queue. Cap: _OBS_MAX_ENTRIES
        entries OR _OBS_MAX_BYTES summed content bytes, WHICHEVER HITS
        FIRST. Overflow -> drop the OLDEST + ONE log line + the
        _dropped_obs counter (fail-open — the host sees nothing)."""
        if not isinstance(obs, dict):
            return  # honest: a non-dict observation is not appendable
        with self._lock:
            self._obs_bytes += self._obs_content_bytes(obs)
            # A single entry can never exceed the byte cap alone (the
            # capture model caps each content side at 256 KB), but the
            # `self._observations` guard keeps the loop terminating for
            # ANY future shape.
            while self._observations and (
                    len(self._observations) >= _OBS_MAX_ENTRIES
                    or self._obs_bytes > _OBS_MAX_BYTES):
                old = self._observations.popleft()
                self._obs_bytes -= self._obs_content_bytes(old)
                self._dropped_obs += 1
                try:
                    _logger.warning(
                        "argus-collector: observations hold-queue overflow "
                        "(cap %d entries / %d content bytes) — dropped the "
                        "oldest observation (%d dropped so far)",
                        _OBS_MAX_ENTRIES, _OBS_MAX_BYTES, self._dropped_obs)
                except Exception:
                    pass
            self._observations.append(obs)

    def _ride_observations(self, chunk):
        """The held observations whose event_id rides THIS chunk — the
        decls rule (door strictness: an observation must name an event
        in the batch, or the WHOLE batch 400s)."""
        ids = {e.get("event_id") for e in chunk if isinstance(e, dict)}
        if not ids:
            return []
        with self._lock:
            return [o for o in self._observations
                    if isinstance(o, dict) and o.get("event_id") in ids]

    def _retire_observations(self, obs_list):
        """Retire 2xx-CONFIRMED observations from the hold queue — they
        leave it ONLY on confirmation (hold-until-confirmed; a transport
        failure re-queues them with their event). Identity-based: two
        equal-but-distinct observations are distinct entries."""
        if not obs_list:
            return
        gone = {id(o) for o in obs_list}
        with self._lock:
            kept = [o for o in self._observations if id(o) not in gone]
            # recompute the byte counter from the kept set (self-
            # correcting — no drift)
            self._obs_bytes = sum(self._obs_content_bytes(o) for o in kept)
            self._observations = deque(kept)

    @staticmethod
    def _obs_content_bytes(obs) -> int:
        """The observation's summed CONTENT bytes (original + final) —
        the byte-cap currency. surrogateescape round-trips what the
        capture model produced (lone surrogates included)."""
        total = 0
        for key in ("original", "final"):
            val = obs.get(key)
            if isinstance(val, str):
                total += len(val.encode("utf-8", errors="surrogateescape"))
        return total

    def _chunks(self, batch):
        """Split at <=batch_max_events and <=batch_max_bytes (door caps)."""
        chunk, size = [], 256  # envelope headroom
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

    def next_retry_delay(self):
        """Exp backoff base*2^(streak-1) capped, full jitter by default."""
        delay = min(self.config.retry_base_s * (2 ** max(self._fail_streak - 1, 0)),
                    self.config.retry_cap_s)
        if self.config.retry_full_jitter and self._fail_streak:
            delay = random.random() * delay
        return delay

    def status(self):
        return {"pending": len(self._pending), "posted": self._posted,
                "dropped": self._dropped, "fail_streak": self._fail_streak,
                "dropped_no_run": self.mapper.dropped_no_run,
                "dropped_obs": self._dropped_obs}

    def _post(self, events, decls=(), obs=()):
        body_obj = {"events": events, "origin": "live"}
        # Task 6: the additive optional key — ABSENT when nothing
        # declares (request-side absence law; the body shape stays
        # {events, origin}). Only declarations whose event_id is IN this
        # chunk ride (door strictness: the id must exist in the batch or
        # already be stored).
        ids = {e.get("event_id") for e in events if isinstance(e, dict)}
        ride = [d for d in decls if d.get("event_id") in ids]
        if ride:
            body_obj["artifact_declarations"] = ride
        # v0.0.19 Task 2: the ADDITIVE observations key — ABSENT when
        # nothing rides (request-side absence law; the body shape stays
        # {events, origin}). Only observations whose event_id is IN this
        # chunk ride (door strictness — same rule as the declarations).
        ride_obs = [o for o in obs
                    if isinstance(o, dict) and o.get("event_id") in ids]
        if ride_obs:
            body_obj["artifact_observations"] = ride_obs
        body = json.dumps(body_obj).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/ingest", data=body, method="POST",
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_s) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            return exc.code, None
        except Exception:  # URLError, timeout, refused...
            return 0, None

    # -------------------------------------------------------- background
    def start(self):
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, daemon=True,
                                        name="argus-collector-push")
        self._thread.start()

    def _loop(self):
        while not self._stop.is_set():
            failed = False
            try:
                failed = self.pump().get("failed", False)
            except Exception as exc:  # pump is fail-open toward the host too
                try:
                    _logger.warning("argus-collector pump iteration failed (%s)",
                                    type(exc).__name__)
                except Exception:
                    pass
                failed = True
            self._stop.wait(self.next_retry_delay() if failed
                            else self.config.poll_interval_s)

    def stop(self, timeout=5.0):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None


# ------------------------------------------------------------- SDK surface
def register(ctx, config=None):
    """Hermes plugin entry point (the host calls ``register(ctx)``; the
    optional config kwarg is the test/host override seam). Registers exactly
    the consumed hooks (observer-hooks perf rule) + starts the push thread.
    Returns the Collector (inspect/test seam)."""
    col = Collector(config or CollectorConfig.load())
    for hook in HOOK_NAMES:
        ctx.register_hook(hook, _callback_for(col, hook))
    if col.config.background:
        col.start()
    return col


def _callback_for(col, hook):
    def _cb(**kwargs):
        col.handle(hook, **kwargs)
    _cb.__name__ = f"argus_collector_{hook}"
    return _cb