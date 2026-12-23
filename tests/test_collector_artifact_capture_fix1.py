"""Fix round 1 — F1/R7 and F2/R8 for collector capture model (v0.0.19 worker/artifacts).

F1/R7: stateless post_scan re-emits the same deletion → dedup via resolved-deleted
F2/R8: write-then-delete-with-intervening-post leaves only Added → emit retraction

TDD: these tests are the RED step — they fail until the module implements R7/R8.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.artifact_capture import (  # noqa: E402
    ArtifactCapture,
)


def _resolver(raw, cd_dir):
    """Candidate-chain resolver stand-in: join cd_dir + raw path."""
    if not isinstance(raw, str) or not raw:
        return None
    if cd_dir and not Path(raw).is_absolute():
        return str(Path(cd_dir) / raw)
    return raw


def _capture():
    return ArtifactCapture(_resolver)


# ---- F1/R7 tests: resolved-deleted dedup ------------------------------------

def test_post_scan_dedup_two_calls_emit_once(tmp_path):
    """R7: two consecutive post_scan calls emit the deletion ONCE, not twice.

    The design §7 says "stat every tracked path not already resolved-deleted" —
    after emitting a deletion, the path must be marked resolved so a second scan
    does not re-emit.
    """
    cd = str(tmp_path)
    (tmp_path / "d.txt").write_text("content", encoding="utf-8")
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "d.txt"}, cd)
    (tmp_path / "d.txt").unlink()  # file now gone

    # First scan: emits the deletion
    obs_list1 = cap.post_scan("evt-scan1", cd)
    assert len(obs_list1) == 1
    obs1 = obs_list1[0]
    assert obs1["exists"] is False
    assert obs1["path"] == "d.txt"
    assert obs1["original"] == "content"
    assert obs1["event_id"] == "evt-scan1"

    # Second scan: must NOT re-emit (resolved-deleted)
    obs_list2 = cap.post_scan("evt-scan2", cd)
    assert obs_list2 == []  # deduped — entry removed after first emission


def test_post_tool_call_deletion_then_scan_does_not_reemit(tmp_path):
    """R7: a post_tool_call DELETED followed by post_scan does not re-emit.

    After post_tool_call emits a deletion, the path is resolved-deleted; a
    subsequent post_scan must not emit the same deletion again.
    """
    cd = str(tmp_path)
    (tmp_path / "e.txt").write_text("last-known", encoding="utf-8")
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "e.txt"}, cd)
    (tmp_path / "e.txt").unlink()  # file gone

    # post_tool_call emits DELETED
    obs = cap.post_tool_call("write_file", {"path": "e.txt"}, "evt-del", cd)
    assert obs is not None
    assert obs["exists"] is False
    assert obs["pre_existed"] is True
    assert obs["original"] == "last-known"
    assert obs["event_id"] == "evt-del"

    # post_scan must NOT re-emit (resolved-deleted by post_tool_call)
    obs_list = cap.post_scan("evt-scan", cd)
    assert obs_list == []  # deduped


# ---- F2/R8 tests: write-then-delete-with-intervening-post retraction --------

def test_written_then_deleted_with_post_emits_retraction(tmp_path):
    """R8: the S4 scenario — write X, post emits Added, X removed, a later
    post_scan emits a retraction with exists=False and pre_existed=False.

    The design §9 matrix row `!pre_existed && !exists` → "net absent" must be
    reachable from the stored observation stream. The collector must emit a
    retraction so Task 5 can derive net-absent.
    """
    cd = str(tmp_path)
    cap = _capture()

    # pre_tool_call: file doesn't exist yet
    cap.pre_tool_call("write_file", {"path": "x.txt"}, cd)
    assert cap._pending["x.txt"]["pre_existed"] is False

    # Write the file (simulating a tool call that creates it)
    (tmp_path / "x.txt").write_text("temp", encoding="utf-8")

    # post_tool_call emits Added (pre_existed=False, exists=True)
    obs_add = cap.post_tool_call("write_file", {"path": "x.txt"}, "evt-add", cd)
    assert obs_add is not None
    assert obs_add["exists"] is True
    assert obs_add["pre_existed"] is False
    assert obs_add["final"] == "temp"
    assert obs_add["event_id"] == "evt-add"

    # File is removed (out-of-vocab rm — no hooks)
    (tmp_path / "x.txt").unlink()

    # post_scan: file is GONE, pre_existed=False, but was emitted (Added)
    # → must emit a RETRACTION (the net-absent fact)
    obs_list = cap.post_scan("evt-scan", cd)
    assert len(obs_list) == 1
    retraction = obs_list[0]
    assert retraction["exists"] is False
    assert retraction["pre_existed"] is False  # the net-absent fact
    assert retraction["path"] == "x.txt"
    assert retraction["event_id"] == "evt-scan"
    # retraction does NOT carry original/final (content was already captured in Added)
    assert "original" not in retraction
    assert "final" not in retraction

    # After retraction emission, the path is resolved-deleted (R7)
    # A second scan must NOT re-emit
    obs_list2 = cap.post_scan("evt-scan2", cd)
    assert obs_list2 == []


def test_never_emitted_absent_path_emits_nothing(tmp_path):
    """R8: a tracked path that was never emitted (no pre, no post) still
    emits nothing — the no-change gate is UNCHANGED.

    A path whose disk state never changed (pre absent AND now absent, never
    emitted) emits nothing — the existing gate semantics are preserved.
    """
    cd = str(tmp_path)
    cap = _capture()

    # pre_tool_call: file doesn't exist
    cap.pre_tool_call("write_file", {"path": "ghost.txt"}, cd)
    assert cap._pending["ghost.txt"]["pre_existed"] is False

    # File is never written, never emitted — post_scan must emit nothing
    obs_list = cap.post_scan("evt-scan", cd)
    assert obs_list == []  # gate unchanged: nothing happened