"""Task 2 — mapper capture wiring (v0.0.19 worker/run artifacts).

The finalized Task 1 capture model (``artifact_capture.py``) is wired into
the mapper's pre/post tool-call faces + the replay leg. The observations
buffer is a SEPARATE ADDITIVE channel: the declarations pipeline must stay
byte-identical (the scope law — existing declaration tests stay green).

Wire rules pinned here (design §8):
- an observation's event_id = the SAME minted tool_call event the
  declaration names (the join is clean);
- a DROPPED tool_call (no declared run) leaves no event to attach ->
  NOTHING is buffered (door strictness: an unknown event_id 400s the
  whole batch);
- post_scan runs after ANY tool call (deletion = disk-existence checks,
  never shell grammar).

TDD: these tests are the RED step — they fail until the mapper wiring
exists.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.config import CollectorConfig  # noqa: E402
from collector.hermes.mapper import CollectorMapper  # noqa: E402


def _declared(tmp_path, sid="s", pid="prof-1"):
    """A mapper with a run DECLARED on `sid` (via a root import). The
    import hook is a terminal call, which declares + captures NOTHING
    (in-table documented negative)."""
    p = tmp_path / f"{pid}.toml"
    p.write_text(f'[meta]\nid = "{pid}"\nname = "P"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id=sid, model="gpt")
    m.map_hook("pre_tool_call", session_id=sid, tool_name="terminal",
                args=f"argus import-profile {p}")
    return m


def _pre(m, sid, tool_name, args):
    """The pre_tool_call hook; returns the MINTED tool_call event."""
    evs = m.map_hook("pre_tool_call", session_id=sid, tool_name=tool_name,
                     args=args)
    return next(e for e in evs if e["kind"] == "tool_call")


# ------------------------------------------------------------- ADDED flow
def test_added_write_flow_emits_observation_on_the_minted_event(tmp_path):
    # pre absent -> file written -> post: an ADDED observation riding the
    # MINTED tool_call event (the same event the declaration names).
    m = _declared(tmp_path)
    target = str(tmp_path / "new.txt")
    tc = _pre(m, "s", "write_file", {"path": target, "content": "hi"})
    Path(target).write_text("hello world", encoding="utf-8")
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": target, "content": "hi"}, status="ok")
    obs = m.observations_drain()
    assert len(obs) == 1
    o = obs[0]
    assert o["event_id"] == tc["event_id"]  # the clean join (design §8)
    assert o["path"] == target              # verbatim, no normalization
    assert o["pre_existed"] is False
    assert o["exists"] is True
    assert o["is_text"] is True
    assert o["truncated"] is False
    assert o["final"] == "hello world"
    assert "original" not in obs[0]         # pre-state was absent


# ------------------------------------------------------------ MODIFIED flow
def test_modified_flow_carries_original_and_final(tmp_path):
    m = _declared(tmp_path)
    target = tmp_path / "f.txt"
    target.write_text("v1", encoding="utf-8")
    _pre(m, "s", "write_file", {"path": str(target), "content": "v2"})
    target.write_text("v2", encoding="utf-8")
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": str(target), "content": "v2"}, status="ok")
    obs = m.observations_drain()
    assert len(obs) == 1
    o = obs[0]
    assert o["pre_existed"] is True
    assert o["exists"] is True
    assert o["original"] == "v1"
    assert o["final"] == "v2"


# ------------------------------------------------------------- DELETED flow
def test_deleted_flow_carries_last_known_content(tmp_path):
    # existed pre, GONE post -> DELETED with the last-known content.
    m = _declared(tmp_path)
    target = tmp_path / "gone.txt"
    target.write_text("last-known", encoding="utf-8")
    _pre(m, "s", "write_file", {"path": str(target), "content": "x"})
    target.unlink()
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": str(target), "content": "x"}, status="ok")
    obs = m.observations_drain()
    assert len(obs) == 1
    o = obs[0]
    assert o["pre_existed"] is True
    assert o["exists"] is False
    assert o["original"] == "last-known"
    assert "final" not in o


def test_post_scan_emits_deletion_after_any_tool_call(tmp_path):
    # the deletion scan runs after ANY tool call: a terminal call (which
    # declares + captures NOTHING itself) still surfaces a tracked path
    # that vanished — deletion detection is a disk-existence check.
    m = _declared(tmp_path)
    target = tmp_path / "rm.txt"
    target.write_text("content", encoding="utf-8")
    tc = _pre(m, "s", "write_file", {"path": str(target), "content": "c"})
    target.unlink()
    m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
               args={"command": "rm file"}, status="ok")
    obs = m.observations_drain()
    assert len(obs) == 1
    o = obs[0]
    assert o["event_id"] == tc["event_id"]  # rides the tracked call's event
    assert o["exists"] is False
    assert o["pre_existed"] is True
    assert o["original"] == "content"


def test_written_then_deleted_emits_retraction(tmp_path):
    # R8 wiring: an emitted ADDED path that later vanishes -> the
    # net-absent RETRACTION (pre_existed False, exists False).
    m = _declared(tmp_path)
    target = tmp_path / "temp.txt"
    _pre(m, "s", "write_file", {"path": str(target), "content": "t"})
    target.write_text("temp", encoding="utf-8")
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": str(target), "content": "t"}, status="ok")
    assert len(m.observations_drain()) == 1  # the ADDED fact
    target.unlink()
    m.map_hook("post_tool_call", session_id="s", tool_name="terminal",
               args={"command": "rm temp.txt"}, status="ok")
    obs = m.observations_drain()
    assert len(obs) == 1
    o = obs[0]
    assert o["pre_existed"] is False
    assert o["exists"] is False
    assert "original" not in o and "final" not in o


# ------------------------------------------------------------- no-change
def test_no_change_write_emits_nothing(tmp_path):
    # identical content -> the no-change gate suppresses the observation.
    m = _declared(tmp_path)
    target = tmp_path / "same.txt"
    target.write_text("identical", encoding="utf-8")
    _pre(m, "s", "write_file", {"path": str(target), "content": "i"})
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": str(target), "content": "identical"},
               status="ok")
    assert m.observations_drain() == []


# --------------------------------------------------------------- the drain
def test_observations_drain_empties(tmp_path):
    m = _declared(tmp_path)
    target = str(tmp_path / "d.txt")
    _pre(m, "s", "write_file", {"path": target, "content": "x"})
    Path(target).write_text("x", encoding="utf-8")
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": target, "content": "x"}, status="ok")
    assert len(m.observations_drain()) == 1
    assert m.observations_drain() == []  # drain empties


# ------------------------------------------------------------- replay leg 4
def test_replay_leg4_captures_typed_added(tmp_path):
    # A pre-import write buffered, then an import declaring the run with
    # the path as a workflow artifact -> leg-4 replay captures the content
    # AT REPLAY TIME, typed Added (the pre-state was never observed).
    target = tmp_path / "w.txt"
    target.write_text("pre-import content", encoding="utf-8")
    prof = tmp_path / "art.toml"
    prof.write_text(
        '[meta]\nid = "prof-replay"\n\n'
        f'[[workflow.artifacts]]\npath = "{target}"\n')
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    # pre-import phase: the write is buffered (no run yet, status ok)
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": str(target), "content": "x"}, status="ok")
    out = m.map_hook("pre_tool_call", session_id="s", tool_name="terminal",
                     args=f"argus import-profile {prof}")
    tcs = [e for e in out if e["kind"] == "tool_call"
           and e["payload"].get("name") == "write_file"]
    assert len(tcs) == 1  # the replayed leg-4 tool_call
    obs = m.observations_drain()
    assert len(obs) == 1
    o = obs[0]
    assert o["event_id"] == tcs[0]["event_id"]  # the clean join
    assert o["path"] == str(target)             # verbatim
    assert o["pre_existed"] is False            # typed Added — never
    # fabricated (the write happened before the run existed)
    assert o["exists"] is True
    assert o["final"] == "pre-import content"   # content at replay time
    # the declaration itself is UNCHANGED (byte-identical item)
    assert m.declarations_drain() == [
        {"event_id": tcs[0]["event_id"], "path": str(target)}]


# --------------------------------------- scope law: declarations untouched
def test_declarations_pipeline_byte_identical_and_separate(tmp_path):
    # THE scope-law pin: the declarations pipeline produces byte-identical
    # items ({event_id, path} ONLY) even with the capture wiring active,
    # and observations NEVER merge into the declarations buffer.
    m = _declared(tmp_path)
    target = str(tmp_path / "plan.md")
    tc = _pre(m, "s", "write_file", {"content": "x" * 400, "path": target})
    # (the declaration rides the FULL args, not the 200-char excerpt —
    # pinned in test_ingest_artifact_decls.py; here: byte-identical item)
    decls = m.declarations_drain()
    assert decls == [{"event_id": tc["event_id"], "path": target}]
    for d in decls:
        assert set(d) == {"event_id", "path"}  # no observation keys leaked
    Path(target).write_text("x", encoding="utf-8")
    m.map_hook("post_tool_call", session_id="s", tool_name="write_file",
               args={"path": target, "content": "x"}, status="ok")
    # observations live in their OWN buffer — the declarations are intact
    assert len(m.observations_drain()) == 1
    assert m.declarations_drain() == []  # nothing new buffered here


def test_undeclared_session_buffers_no_observations(tmp_path):
    # Door-strictness mirror of the declarations law: a DROPPED tool_call
    # (no declared run) leaves no event to attach -> the post face buffers
    # NOTHING (an observation must name an event that exists).
    m = CollectorMapper(CollectorConfig())
    m.map_hook("on_session_start", session_id="s", model="gpt")
    target = str(tmp_path / "u.txt")
    m.map_hook("pre_tool_call", session_id="s", tool_name="write_file",
               args={"path": target, "content": "x"})
    Path(target).write_text("x", encoding="utf-8")
    assert m.map_hook("post_tool_call", session_id="s",
                      tool_name="write_file",
                      args={"path": target, "content": "x"},
                      status="ok") == []  # dropped — no declared run
    assert m.observations_drain() == []