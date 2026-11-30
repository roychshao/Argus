"""EventBus — in-process fan-out for GET /api/v1/stream (v0.0.3 blade 4/8, Task 5).

Ruling R-K: an asyncio queue set plus a ring buffer of the last 1000 published
StreamEvents. Every publish carries a monotonically increasing ordinal; a
reconnect with ``Last-Event-ID`` resumes by replaying the ring entries whose
ordinal is strictly greater than the one recorded for that event_id — frames
already delivered are NEVER re-sent (openapi /api/v1/stream: at-least-once
over the event_id idempotency key, contracts/reliability-spec.md
§Idempotency).

Resume fallback (R-K, no invented contract): when the Last-Event-ID is unknown
to the ring — evicted or never seen — the stream emits the SSE *comment* line
``: reconnect-too-old`` (comments carry no schema; the StreamEvent contract is
untouched) and then continues with live frames. The client's documented move
is to refetch the backlog via GET /api/v1/runs/{run_id}/events (seq/after_seq
is the durable cursor; the ring is a convenience window, not the store).

Thread model: publish() is called from sync route handlers running in
Starlette's threadpool (via ingest_events, after each canonical write), so it
is thread-safe (threading.Lock) and hands frames to the subscribers' loop
with ``loop.call_soon_threadsafe``. The loop is bound on the first async
subscribe (or by app lifespan). Double-publish suppression lives here: an
event_id already in the ring is never enqueued or replayed twice.
"""
import asyncio
import collections
import threading

RING_MAX = 1000


class EventBus:
    """Ring buffer + subscriber queues; publish() sync, subscribe() async."""

    def __init__(self, ring_max: int = RING_MAX):
        self._lock = threading.Lock()
        self._ring = collections.deque(maxlen=ring_max)  # [(ordinal, ev)]
        self._index: dict[str, int] = {}                 # event_id -> ordinal
        self._ordinal = 0                               # last assigned
        self._subs: list[asyncio.Queue] = []
        self._loop: asyncio.AbstractEventLoop | None = None

    # ------------------------------------------------------------- wiring

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """App wiring (lifespan/subscribe) records the loop publish() must
        hop back onto. Last binder wins — one loop per process in practice."""
        self._loop = loop

    def contains(self, event_id: str) -> bool:
        """True when event_id is inside the replay ring (resume is possible)."""
        with self._lock:
            return event_id in self._index

    # ----------------------------------------------------------- producer

    def publish(self, ev: dict) -> bool:
        """Fan out one StreamEvent {event_id, run_id, seq, kind}. Returns
        False (and stores nothing) when the event_id was already published —
        the SSE double-publish suppression (Review Focus 6): a re-ingested
        duplicate never ghosts through the stream."""
        eid = ev["event_id"]
        with self._lock:
            if eid in self._index:
                return False
            if len(self._ring) == self._ring.maxlen:
                # eviction: drop the index entry so contains()/resume are
                # honest about what the ring can still replay
                _gone_ord, gone = self._ring[0]
                self._index.pop(gone["event_id"], None)
            self._ordinal += 1
            ordrogen = self._ordinal
            self._ring.append((ordrogen, ev))
            self._index[eid] = ordrogen
            loop, subs = self._loop, list(self._subs)
        if loop is not None and subs:
            for q in subs:
                try:
                    loop.call_soon_threadsafe(q.put_nowait, (ordrogen, ev))
                except RuntimeError:
                    pass  # loop closed mid-shutdown: subscriber is gone
        return True

    # ---------------------------------------------------------- consumer

    def _replay(self, last_event_id: str | None):
        """(frames, too_old): ring entries after last_event_id; too_old is
        True when a resume was requested from an id the ring cannot locate."""
        with self._lock:
            items = list(self._ring)
            index = dict(self._index)
        if last_event_id is None:
            return [], False  # fresh connect: live frames only, no replay
        start = index.get(last_event_id)
        if start is None:
            return [], True   # evicted/unknown -> caller emits reconnect-too-old
        return [it for it in items if it[0] > start], False

    async def subscribe(self, last_event_id: str | None = None):
        """Async iterator of StreamEvent dicts — the consumed face Task 5's
        SSE route frames as 'id:'/'data:' lines."""
        try:
            self.bind_loop(asyncio.get_running_loop())
        except RuntimeError:
            pass
        queue: asyncio.Queue = asyncio.Queue()
        with self._lock:
            self._subs.append(queue)
        try:
            last_delivered = 0
            if last_event_id is not None:
                items, _too_old = self._replay(last_event_id)
                for ordinal, ev in items:
                    last_delivered = ordinal
                    yield ev
            while True:
                ordinal, ev = await queue.get()
                if ordinal <= last_delivered:
                    continue  # raced replay window — never deliver twice
                last_delivered = ordinal
                yield ev
        finally:
            with self._lock:
                if queue in self._subs:
                    self._subs.remove(queue)
