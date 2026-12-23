"""Task 2 — entry reliability: the bounded observations hold queue.

v0.0.19 worker/run artifacts. The Collector gains a SECOND bounded queue
for capture observations, separate from the events queue:

- cap = 500 entries OR ~64 MB summed content bytes, whichever hits first;
- overflow -> drop the OLDEST + ONE log line + the _dropped_obs counter
  (fail-open — the host sees nothing);
- HOLD-UNTIL-CONFIRMED: an observation leaves the queue ONLY on a 2xx
  confirmation; a transport failure re-queues it with its event (the
  transcript net is impossible for content — Roy rejected best-effort
  loss);
- the POST body carries the additive `artifact_observations` key ONLY
  when observations ride (request-side absence law), and ONLY entries
  whose event_id rides the chunk (the decls rule — door strictness);
- handle() never raises (fail-open law), even with a poisoned mapper.

TDD: these tests are the RED step — they fail until the entry wiring
exists.
"""
import json
import logging
import sys
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes import entry as entry_mod  # noqa: E402
from collector.hermes.config import CollectorConfig  # noqa: E402
from collector.hermes.entry import Collector  # noqa: E402


class _FakeResp:
    def __init__(self, status, body):
        self.status = status
        self._body = json.dumps(body).encode()

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _declared_collector(tmp_path):
    """A Collector with a run DECLARED on session "s" + a write_file flow
    queued, so one observation (added) + its events sit ready to pump."""
    c = Collector(CollectorConfig(background=False, base_url="http://x"))
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    c.handle("on_session_start", session_id="s", model="gpt")
    c.handle("pre_tool_call", session_id="s", tool_name="terminal",
             args=f"argus import-profile {p}")
    target = str(tmp_path / "w.txt")
    c.handle("pre_tool_call", session_id="s", tool_name="write_file",
             args={"path": target, "content": "hi"})
    Path(target).write_text("done", encoding="utf-8")
    c.handle("post_tool_call", session_id="s", tool_name="write_file",
             args={"path": target, "content": "hi"}, status="ok")
    return c, target


# ------------------------------------------------------------------- caps
def test_observation_queue_caps_pinned():
    # binding values, verbatim: 500 entries OR ~64 MB, whichever first.
    assert entry_mod._OBS_MAX_ENTRIES == 500
    assert entry_mod._OBS_MAX_BYTES == 64 * 1024 * 1024


# --------------------------------------- hold-until-confirmed (the pump)
def test_transport_failure_holds_then_delivers_on_confirm(tmp_path,
                                                          monkeypatch):
    # pump 1: transport failure -> events re-queued, observation HELD
    # (neither dropped nor delivered). pump 2: 200 -> the observation
    # rides the body and leaves the queue ONLY on this confirmation.
    calls = {"n": 0}
    captured = []

    def fake_urlopen(req, timeout):
        calls["n"] += 1
        captured.append(json.loads(req.data))
        if calls["n"] == 1:
            raise urllib.error.URLError("connection refused")
        return _FakeResp(200, {"results": []})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    c, target = _declared_collector(tmp_path)

    stats = c.pump()  # transport failure
    assert stats["failed"] is True
    assert c.peek()  # events re-queued, not dropped
    assert len(c._observations) == 1  # held (not delivered, not dropped)
    assert c._dropped_obs == 0

    stats = c.pump()  # confirmed
    assert stats["posted"] >= 1 and stats["failed"] is False
    body = captured[-1]
    assert "artifact_observations" in body
    obs = body["artifact_observations"]
    assert len(obs) == 1
    assert obs[0]["path"] == target
    assert obs[0]["final"] == "done"
    assert obs[0]["pre_existed"] is False
    # the event_id rides the chunk (door strictness): it must be an event
    # in the posted batch
    ids = {e["event_id"] for e in body["events"]}
    assert obs[0]["event_id"] in ids
    # CONFIRMED -> the observation leaves the queue (hold-until-confirm)
    assert len(c._observations) == 0


def test_observation_key_absent_when_nothing_observed(tmp_path,
                                                      monkeypatch):
    # request-side absence law: no observations -> the key is ABSENT
    # (the body shape stays {events, origin} + declarations when those).
    captured = {}

    def fake_urlopen(req, timeout):
        captured["body"] = json.loads(req.data)
        return _FakeResp(200, {"results": []})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    c = Collector(CollectorConfig(background=False, base_url="http://x"))
    p = tmp_path / "p.toml"
    p.write_text('[meta]\nid = "prof-1"\n')
    c.handle("on_session_start", session_id="s", model="gpt")
    c.handle("pre_tool_call", session_id="s", tool_name="terminal",
             args=f"argus import-profile {p}")
    stats = c.pump()
    assert stats["posted"] == 3 and not stats["failed"]
    assert "artifact_observations" not in captured["body"]


# ------------------------------------------------- overflow: drop-oldest
def test_entry_cap_overflow_drops_oldest_and_logs_once(caplog):
    # 500-entry cap: the 501st append drops the OLDEST + ONE log line +
    # the counter (fail-open).
    c = Collector(CollectorConfig(background=False))
    with caplog.at_level(logging.WARNING, logger="argus.collector"):
        for i in range(entry_mod._OBS_MAX_ENTRIES):
            c._add_observation({"event_id": f"e{i}", "path": f"p{i}"})
        assert len(c._observations) == entry_mod._OBS_MAX_ENTRIES
        assert c._dropped_obs == 0
        c._add_observation({"event_id": "overflow", "path": "pX"})
    assert len(c._observations) == entry_mod._OBS_MAX_ENTRIES  # bounded
    assert c._dropped_obs == 1
    assert c._observations[0]["event_id"] == "e1"  # the OLDEST is gone
    assert c._observations[-1]["event_id"] == "overflow"  # newest kept
    drops = [r for r in caplog.records
             if "overflow" in r.getMessage().lower()
             and r.name == "argus.collector"]
    assert len(drops) == 1  # ONE log line


def test_byte_cap_overflow_drops_oldest(monkeypatch):
    # ~64 MB cap (summed content bytes), whichever hits first: here the
    # BYTE cap fires first (the entry count is far below 500).
    monkeypatch.setattr(entry_mod, "_OBS_MAX_BYTES", 100)
    c = Collector(CollectorConfig(background=False))
    c._add_observation({"event_id": "e1", "final": "x" * 60})
    c._add_observation({"event_id": "e2", "final": "y" * 60})  # 120 > 100
    assert c._dropped_obs == 1
    assert [o["event_id"] for o in c._observations] == ["e2"]
    assert c._obs_bytes == 60


# ------------------------------------------------------------- fail-open
class _PoisonMapper:
    """A mapper that raises on EVERY entry point handle/pump may touch."""

    dropped_no_run = 0

    def map_hook(self, hook, **kwargs):
        raise RuntimeError("boom")

    def declarations_drain(self):
        raise RuntimeError("boom")

    def observations_drain(self):
        raise RuntimeError("boom")


def test_handle_with_poisoned_mapper_never_raises():
    # the fail-open law: handle() never raises, whatever the mapper does.
    c = Collector(CollectorConfig(background=False), mapper=_PoisonMapper())
    c.handle("pre_tool_call", session_id="s")  # must NOT raise
    c.handle("post_llm_call", session_id="s")  # must NOT raise
    c.handle("on_session_start", session_id="s")  # must NOT raise
    assert not c.peek()


class _ObsPoisonMapper:
    """map_hook fine; only the ADDITIVE observations drain is poisoned —
    the shipped events channel must still pump."""

    dropped_no_run = 0

    def map_hook(self, hook, **kwargs):
        return []

    def declarations_drain(self):
        return []

    def observations_drain(self):
        raise RuntimeError("boom")


def test_pump_survives_poisoned_observations_drain(monkeypatch):
    # an additive-channel defect must never take the events channel down.
    def fake_urlopen(req, timeout):
        return _FakeResp(200, {"results": []})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    c = Collector(CollectorConfig(background=False,
                                  base_url="http://x"),
                  mapper=_ObsPoisonMapper())
    c._pending.extend([{"event_id": "e1"}, {"event_id": "e2"}])
    stats = c.pump()  # must NOT raise
    assert stats["posted"] == 2 and not stats["failed"]
    assert not c.peek()