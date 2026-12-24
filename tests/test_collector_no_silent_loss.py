"""Review point 4 — the collector must not silently lose events.

Three holes, all in Collector:
(a) ``handle()`` extends a ``deque(maxlen=_QUEUE_MAX)``; on overflow the
    oldest events are dropped by the deque itself with NO count, so the
    loss is invisible to ``status()``.
(b) a 200 ``/ingest`` answer carries a per-event ``results`` list with a
    ``disposition`` (accepted / duplicate / rejected); the pump counted
    ``len(chunk)`` as posted regardless, so rejected events looked shipped.
(c) a 413 split re-queues a sub-batch on ANY non-200 — including a
    non-retryable 4xx the main loop would drop — so a schema refusal is
    pointlessly retried forever.

These tests are the RED step: they fail against the current entry.py.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes import entry  # noqa: E402
from collector.hermes.entry import Collector  # noqa: E402


class _FakeMapper:
    """Minimal mapper stand-in: returns canned events, no decls/obs."""
    def __init__(self, events):
        self._events = events
        self.dropped_no_run = 0

    def map_hook(self, hook, **kwargs):
        return list(self._events)

    def declarations_drain(self):
        return []

    def observations_drain(self):
        return []


class _FakeConfig:
    base_url = "http://127.0.0.1:1"
    batch_max_events = 100
    batch_max_bytes = 1 << 20
    timeout_s = 1
    retry_base_s = 0.01
    retry_cap_s = 0.02
    retry_full_jitter = False
    background = False
    poll_interval_s = 0.01


def _collector(events):
    return Collector(_FakeConfig(), mapper=_FakeMapper(events))


def _ev(i):
    return {"event_id": f"01800000-0000-7000-8000-{i:012d}", "seq": i}


# ---- (a) queue overflow is counted, not silent -----------------------------

def test_handle_overflow_is_counted(monkeypatch):
    monkeypatch.setattr(entry, "_QUEUE_MAX", 3)
    col = _collector([_ev(1)])
    for _ in range(5):                      # 5 extends of 1 event, cap 3
        col.handle("hook")
    st = col.status()
    assert st["pending"] == 3               # deque kept the newest 3
    assert st["dropped"] >= 2, (            # the 2 oldest were counted dropped
        f"overflow must be counted, got dropped={st['dropped']}")


# ---- (b) a 200 with rejected events does not count them as posted ----------

def test_posted_honors_per_event_rejected(monkeypatch):
    col = _collector([_ev(1), _ev(2)])
    col.handle("hook")                      # feed the 2 events into _pending
    body = {"results": [
        {"index": 0, "event_id": _ev(1)["event_id"], "disposition": "accepted"},
        {"index": 1, "event_id": _ev(2)["event_id"], "disposition": "rejected",
         "reason": "bad"},
    ]}
    monkeypatch.setattr(col, "_post", lambda *a, **k: (200, body))
    stats = col.pump()
    assert stats["posted"] == 1, (
        f"only the accepted event is posted, got {stats['posted']}")
    assert col.status()["dropped"] >= 1, "the rejected event is counted dropped"


def test_all_accepted_posts_everything(monkeypatch):
    col = _collector([_ev(1), _ev(2)])
    col.handle("hook")
    body = {"results": [
        {"index": 0, "event_id": _ev(1)["event_id"], "disposition": "accepted"},
        {"index": 1, "event_id": _ev(2)["event_id"], "disposition": "accepted"},
    ]}
    monkeypatch.setattr(col, "_post", lambda *a, **k: (200, body))
    assert col.pump()["posted"] == 2


# ---- (c) a 413 sub-batch drops a non-retryable 4xx, never re-queues --------

def test_split_subbatch_drops_non_retryable_4xx(monkeypatch):
    col = _collector([_ev(i) for i in range(1, 5)])
    col.handle("hook")
    monkeypatch.setattr(entry.Collector, "_chunks",
                        lambda self, batch: [list(batch)])  # one chunk of 4
    answers = iter([(413, None), (400, None), (200, None)])
    monkeypatch.setattr(col, "_post", lambda *a, **k: next(answers))
    col.pump()
    st = col.status()
    assert st["pending"] == 0, (
        f"a 400 sub-batch must be dropped, not re-queued; pending={st['pending']}")
    assert st["dropped"] >= 2, "the dropped sub-batch events are counted"
