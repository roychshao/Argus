"""Pre-import replay buffer tests (marker-reliability blade, 2026-12-19).

Iron-law guard: the buffer is MEMORY-only — events for an undeclared session
still DROP (test_undeclared_events_still_drop); only the replay at
declaration (Task 3) may re-emit evidence under the new run.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig
from collector.hermes.mapper import CollectorMapper

_PROFILE = '''\
[meta]
id = "prof-replay"
name = "P"

[[workflow.checks]]
id = "suite-green"
statement = "The full test suite passes"
match = ["pytest"]
'''


def _fresh(**cfg):
    return CollectorMapper(CollectorConfig(**cfg))


def _start(m, sid="s"):
    m.map_hook("on_session_start", session_id=sid, model="gpt")


def _ok_post(m, args, sid="s", name="terminal", status="ok"):
    return m.map_hook("post_tool_call", session_id=sid, tool_name=name,
                      status=status, args=args)


def _write_profile(tmp_path, extra=""):
    p = tmp_path / "replay.toml"
    p.write_text(_PROFILE + extra)
    return str(p)


def test_ingests_only_while_undeclared_and_ok(tmp_path):
    m = _fresh()
    _start(m)
    _ok_post(m, "pytest -q tests/")            # undeclared -> buffered
    assert len(m._prebuf["s"]) == 1
    e = m._prebuf["s"][0]
    assert e["cmd"] == "pytest -q tests/" and e["ok"] is True
    assert e["name"] == "terminal" and e["t"]
    _ok_post(m, "ruff check .", status="error")  # error -> NOT buffered
    assert len(m._prebuf["s"]) == 1
    # declare a run -> ingest stops (the entry stays until Task 3's
    # clear-on-declaration; this test pins the INGEST face only)
    m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
               args=f"argus import-profile {_write_profile(tmp_path)}")
    _ok_post(m, "pytest -q again")
    assert len(m._prebuf["s"]) == 1


def test_undeclared_events_still_drop(tmp_path):
    # the iron law is untouched: buffering changes NO wire behavior
    m = _fresh()
    _start(m)
    assert _ok_post(m, "pytest -q") == []      # dropped (no run)
    assert m.dropped_no_run == 1               # the observable drop counter
    assert len(m._prebuf["s"]) == 1            # ...but the evidence is kept


def test_buffer_bounded_and_off_switch():
    m = _fresh(preimport_buf_max=3)
    _start(m)
    for i in range(5):
        _ok_post(m, f"pytest run {i}")
    assert len(m._prebuf["s"]) == 3
    assert m._prebuf["s"][-1]["cmd"] == "pytest run 4"  # latest kept
    m0 = _fresh(preimport_buf_max=0)
    _start(m0, "s0")
    _ok_post(m0, "pytest -q", sid="s0")
    assert not getattr(m0, "_prebuf", {}).get("s0")


def test_session_cap_evicts_oldest(monkeypatch):
    from collector.hermes import mapper as mp
    monkeypatch.setattr(mp, "_PREBUF_SESSIONS_MAX", 2)
    m = _fresh()
    for sid in ("a", "b", "c"):
        _start(m, sid)
        _ok_post(m, "pytest x", sid=sid)
    assert list(m._prebuf.keys()) == ["b", "c"]   # "a" evicted (oldest)


def test_cleanup_on_session_end_and_reset():
    m = _fresh()
    _start(m)
    _ok_post(m, "pytest -q")
    assert m._prebuf.get("s")
    m.map_hook("on_session_end", session_id="s", reason="cli_close")
    assert "s" not in m._prebuf
    _start(m, "r1")
    _ok_post(m, "pytest -q", sid="r1")
    m.map_hook("on_session_reset", session_id="r1", old_session_id="r1",
               new_session_id="r2")
    assert "r1" not in m._prebuf
