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
    # declare a run -> clear-on-declaration (Task 3): the buffer is popped
    # at the mint, and ingest stops (the run is declared -> no re-buffer)
    m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
               args=f"argus import-profile {_write_profile(tmp_path)}")
    _ok_post(m, "pytest -q again")
    assert "s" not in m._prebuf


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


# ---------------------------------------------------------------- Task 3 tests
def _declared(tmp_path, **cfg):
    """Session with a declared run (read succeeds) — the mint face."""
    m = _fresh(**cfg)
    _start(m)
    p = _write_profile(tmp_path)
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {p}")
    return m, out, p


def test_replays_match_hit_and_string(tmp_path):
    from argus.events import CanonicalEvent
    m0 = _fresh()
    _start(m0)
    _ok_post(m0, "pytest -q tests/")                      # anchor hit
    _ok_post(m0, "argus mark-phase suite-green")          # explicit claim
    buffered_ts = {e["t"] for e in m0._prebuf["s"]}       # observation times
    out = m0.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                      args=f"argus import-profile {_write_profile(tmp_path)}")
    kinds = [e["kind"] for e in out]
    assert kinds[:3] == ["run_started", "tool_call", "profile_bound"]
    marks = [e for e in out if e["kind"] == "stage_marker"]
    assert len(marks) == 2
    assert {e["payload"]["stage_name"] for e in marks} == {"suite-green"}
    for e in marks:
        CanonicalEvent.from_dict(e)                      # wire contract
        assert e["source"]["raw_ref"].startswith("raw://live/")
        # honest timeline: the marker carries the BUFFERED observation time,
        # never the replay time (a now()-stamped replay would fail this)
        assert e["occurred_at"] in buffered_ts
        assert e["seq"] > out[0]["seq"]                  # replay arrives last


def test_replay_marks_are_per_entry_not_deduped(tmp_path):
    # two buffered pytest runs -> two markers (mirror live per-call semantics;
    # mark_done only needs >=1 — duplicates are honest facts)
    m2 = _fresh()
    _start(m2)
    _ok_post(m2, "pytest one")
    _ok_post(m2, "pytest two")
    out2 = m2.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                       args=f"argus import-profile {_write_profile(tmp_path)}")
    assert len([e for e in out2 if e["kind"] == "stage_marker"]) == 2


def test_no_replay_into_second_run(tmp_path):
    m, out1, p = _declared(tmp_path)
    assert [e["kind"] for e in out1].count("run_started") == 1
    _ok_post(m, "pytest -q")          # live marker under run 1 (declared)
    out2 = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                      args=f"argus import-profile {p}")
    assert [e["kind"] for e in out2] == ["run_started", "tool_call",
                                         "profile_bound"]  # no replay markers


def test_prose_quote_is_not_replayed(tmp_path):
    # Bug B law: write_file content is a PROSE field — the buffer never
    # scans it, so a quoted mark-phase command cannot mint a marker.
    m = _fresh()
    _start(m)
    _ok_post(m, '{"path": "notes.md", "content": "run argus mark-phase suite-green here"}',
             name="write_file")
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {_write_profile(tmp_path)}")
    assert [e for e in out if e["kind"] == "stage_marker"] == []


def test_deferred_bind_replays_strings_only(tmp_path):
    m = _fresh()
    _start(m)
    _ok_post(m, "pytest -q")                        # anchor evidence
    _ok_post(m, "argus mark-phase suite-green")     # string evidence
    missing = str(tmp_path / "no-such-profile.toml")
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {missing}")
    kinds = [e["kind"] for e in out]
    assert "run_started" in kinds and "profile_bound" not in kinds  # deferred
    marks = [e["payload"]["stage_name"] for e in out
             if e["kind"] == "stage_marker"]
    assert marks == ["suite-green"]  # string leg only; the anchor leg needs
                                     # checks — unknown on a failed read
    # heal: make the file readable, later hook binds — NO replay on heal.
    # (heal + the probe's own tool_call event = the full return; the point
    # is: no stage_marker among them.)
    (tmp_path / "no-such-profile.toml").write_text(_PROFILE)
    healed = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                        args="echo heal-probe")
    assert [e["kind"] for e in healed] == ["profile_bound", "tool_call"]


def test_replay_fail_open(monkeypatch, tmp_path):
    # a replay defect must never take down the declaration events
    from collector.hermes import mapper as mp
    m = _fresh()
    _start(m)
    _ok_post(m, "pytest -q")
    def _boom(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(mp, "_args_hit", _boom)
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {_write_profile(tmp_path)}")
    assert [e["kind"] for e in out[:3]] == ["run_started", "tool_call",
                                            "profile_bound"]


# ---------------------------------------------------------------- Task 4 tests
_PROFILE_ART = '''\
[meta]
id = "prof-replay-art"
name = "P"

[[workflow.checks]]
id = "suite-green"
statement = "The full test suite passes"
match = ["pytest"]

[[workflow.artifacts]]
id = "plan-doc"
node = "plan"
path = "decisions.md"
requiredness = "required"
'''


def test_replays_artifact_declaration(tmp_path):
    from argus.events import CanonicalEvent
    m = _fresh()
    _start(m)
    _ok_post(m, '{"path": "decisions.md", "content": "the plan..."}',
             name="write_file")
    p = tmp_path / "art.toml"
    p.write_text(_PROFILE_ART)
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {p}")
    tcs = [e for e in out if e["kind"] == "tool_call"
           and e["payload"].get("name") == "write_file"]
    assert len(tcs) == 1
    CanonicalEvent.from_dict(tcs[0])
    decls = m.declarations_drain()
    assert decls == [{"event_id": tcs[0]["event_id"], "path": "decisions.md"}]


def test_declaration_replay_is_verbatim(tmp_path):
    # byte-equality law: "./decisions.md" != "decisions.md" -> no replay
    m = _fresh()
    _start(m)
    _ok_post(m, '{"path": "./decisions.md", "content": "x"}', name="write_file")
    p = tmp_path / "art.toml"
    p.write_text(_PROFILE_ART)
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {p}")
    assert not [e for e in out if e["kind"] == "tool_call"
                and e["payload"].get("name") == "write_file"]
    assert m.declarations_drain() == []


def test_no_declaration_replay_when_read_failed(tmp_path):
    m = _fresh()
    _start(m)
    _ok_post(m, '{"path": "decisions.md", "content": "x"}', name="write_file")
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {tmp_path / 'gone.toml'}")
    assert not [e for e in out if e["kind"] == "tool_call"
                and e["payload"].get("name") == "write_file"]
    assert m.declarations_drain() == []


# ------------------------------------------- fix-loop replay (Roy 12/19)
def test_replays_iteration_marker(tmp_path):
    # Roy ruling 12/19: pre-import fix-loop evidence (the mark-iteration
    # convention command) MUST be replayed — it mirrors the live
    # iteration_marker leg (payload {check_id}), so a fix loop that ran
    # before the profile import is not silently dropped.
    from argus.events import CanonicalEvent
    m = _fresh()
    _start(m)
    _ok_post(m, "argus mark-iteration suite-green")   # fix-loop claim
    buffered_ts = {e["t"] for e in m._prebuf["s"]}
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {_write_profile(tmp_path)}")
    iters = [e for e in out if e["kind"] == "iteration_marker"]
    assert len(iters) == 1
    assert iters[0]["payload"]["check_id"] == "suite-green"
    CanonicalEvent.from_dict(iters[0])                # wire contract
    assert iters[0]["source"]["raw_ref"].startswith("raw://live/")
    assert iters[0]["occurred_at"] in buffered_ts     # honest timeline
