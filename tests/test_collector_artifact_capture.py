"""Task 1 — collector-side capture model (v0.0.19 worker/run artifacts).

Pure + stateful disk-read capture: pre-state BEFORE the tool call, post-state
AFTER, no-change gate, deletion scan, pre-import replay. Stdlib-only,
standalone — never imports the argus package (repo law).

TDD: these tests are the RED step — they fail (module missing) until
collector/hermes/artifact_capture.py is implemented.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from collector.hermes.artifact_capture import (  # noqa: E402
    CONTENT_CAP_BYTES,
    TEXT_PROBE_BYTES,
    ArtifactCapture,
    is_text,
    read_capped,
)


# ---- helpers ---------------------------------------------------------------

def _resolver(raw, cd_dir):
    """Candidate-chain resolver stand-in: join cd_dir + raw path.

    The real mapper passes a resolver built on _profile_path_candidates
    (first existing candidate wins); for these tests a plain join is the
    honest minimal chain — the capture model only requires a path-or-None
    answer.
    """
    if not isinstance(raw, str) or not raw:
        return None
    if cd_dir and not Path(raw).is_absolute():
        return str(Path(cd_dir) / raw)
    return raw


def _capture():
    return ArtifactCapture(_resolver)


# ---- constants (binding values, verbatim) ----------------------------------

def test_constants_pinned():
    assert CONTENT_CAP_BYTES == 262_144
    assert TEXT_PROBE_BYTES == 8192


# ---- read_capped / is_text primitives ---------------------------------------

def test_read_capped_returns_content_and_flags(tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes(b"hello")
    text, truncated = read_capped(str(p))
    assert text == "hello"
    assert truncated is False
    # unreadable -> (None, False)
    text, truncated = read_capped(str(tmp_path / "missing.txt"))
    assert text is None
    assert truncated is False


def test_is_text_nul_and_strict_reencode():
    assert is_text("plain text") is True
    assert is_text("nul\x00inside") is False
    # lone surrogate (produced by surrogateescape on invalid UTF-8 bytes)
    # must fail a strict re-encode -> binary
    assert is_text("\udcff") is False


# ---- the required capture-model tests ---------------------------------------

def test_added_file_emits_observation(tmp_path):
    """pre absent, post present -> exists=True, pre_existed=False, final."""
    cd = str(tmp_path)
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "new.txt"}, cd)
    (tmp_path / "new.txt").write_text("hello world", encoding="utf-8")
    obs = cap.post_tool_call("write_file", {"path": "new.txt"}, "evt-add", cd)
    assert obs is not None
    assert obs["event_id"] == "evt-add"
    assert obs["path"] == "new.txt"
    assert obs["pre_existed"] is False
    assert obs["exists"] is True
    assert obs["is_text"] is True
    assert obs["truncated"] is False
    assert obs["final"] == "hello world"
    assert "original" not in obs  # pre-state was absent


def test_modified_file_emits_observation_with_original(tmp_path):
    """pre present -> original captured; modified content -> final."""
    cd = str(tmp_path)
    (tmp_path / "f.txt").write_text("v1", encoding="utf-8")
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "f.txt"}, cd)
    (tmp_path / "f.txt").write_text("v2", encoding="utf-8")
    obs = cap.post_tool_call("write_file", {"path": "f.txt"}, "evt-mod", cd)
    assert obs is not None
    assert obs["pre_existed"] is True
    assert obs["exists"] is True
    assert obs["original"] == "v1"
    assert obs["final"] == "v2"
    assert obs["is_text"] is True
    assert obs["truncated"] is False


def test_no_change_write_emits_nothing(tmp_path):
    """identical content -> None; a host-blocked write -> None."""
    cd = str(tmp_path)
    # (a) identical content: pre == post -> no-change gate
    (tmp_path / "same.txt").write_text("identical", encoding="utf-8")
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "same.txt"}, cd)
    (tmp_path / "same.txt").write_text("identical", encoding="utf-8")
    assert cap.post_tool_call("write_file", {"path": "same.txt"},
                              "evt-same", cd) is None
    # (b) host blocked the write: the file never appeared (pre absent,
    #     post absent) -> pre-state None + final None -> None
    cap2 = _capture()
    cap2.pre_tool_call("write_file", {"path": "blocked.txt"}, cd)
    assert cap2.post_tool_call("write_file", {"path": "blocked.txt"},
                               "evt-blocked", cd) is None


def test_deletion_scan_detects_removed_path(tmp_path):
    """existed pre, gone post -> exists=False, content = last-known."""
    cd = str(tmp_path)
    (tmp_path / "gone.txt").write_text("last-known-content", encoding="utf-8")
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "gone.txt"}, cd)
    (tmp_path / "gone.txt").unlink()
    obs_list = cap.post_scan("evt-scan", cd)
    assert len(obs_list) == 1
    obs = obs_list[0]
    assert obs["exists"] is False
    assert obs["pre_existed"] is True
    assert obs["is_text"] is True
    assert obs["truncated"] is False
    assert obs["original"] == "last-known-content"  # last-known serves as
    # the pre-deletion content
    assert obs["event_id"] == "evt-scan"
    assert obs["path"] == "gone.txt"
    assert "final" not in obs


def test_written_then_deleted_is_net_absent(tmp_path):
    """post_scan + no-change gate -> nothing emitted; raw events stay the
    fact stream."""
    cd = str(tmp_path)
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "net.txt"}, cd)  # pre: absent
    (tmp_path / "net.txt").write_text("temp", encoding="utf-8")
    (tmp_path / "net.txt").unlink()  # written, then deleted
    assert cap.post_scan("evt-net", cd) == []


def test_cap_over_marks_truncated_no_content(tmp_path):
    """>256 KB -> truncated=True, original/final absent (content NOT
    stored)."""
    cd = str(tmp_path)
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "big.txt"}, cd)  # pre: absent
    (tmp_path / "big.txt").write_bytes(b"x" * (CONTENT_CAP_BYTES + 1))
    obs = cap.post_tool_call("write_file", {"path": "big.txt"}, "evt-cap", cd)
    assert obs is not None
    assert obs["exists"] is True
    assert obs["truncated"] is True
    assert obs["is_text"] is False
    assert "original" not in obs
    assert "final" not in obs


def test_nul_bytes_mark_binary(tmp_path):
    """NUL in the file -> is_text False, no content stored."""
    cd = str(tmp_path)
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "bin.dat"}, cd)  # pre: absent
    (tmp_path / "bin.dat").write_bytes(b"abc\x00def")
    obs = cap.post_tool_call("write_file", {"path": "bin.dat"}, "evt-nul", cd)
    assert obs is not None
    assert obs["exists"] is True
    assert obs["is_text"] is False
    assert "final" not in obs


def test_invalid_utf8_mark_binary(tmp_path):
    """invalid UTF-8 bytes -> strict re-encode fails -> is_text False,
    no content stored."""
    cd = str(tmp_path)
    cap = _capture()
    cap.pre_tool_call("write_file", {"path": "bad.dat"}, cd)  # pre: absent
    (tmp_path / "bad.dat").write_bytes(b"valid\xff\xfe tail")
    obs = cap.post_tool_call("write_file", {"path": "bad.dat"}, "evt-utf8", cd)
    assert obs is not None
    assert obs["exists"] is True
    assert obs["is_text"] is False
    assert "final" not in obs


def test_replay_typed_added(tmp_path):
    """replay_added: content at replay time, typed Added (pre_existed False)."""
    cd = str(tmp_path)
    (tmp_path / "pre.txt").write_text("written pre-import", encoding="utf-8")
    cap = _capture()
    obs = cap.replay_added(str(tmp_path / "pre.txt"), "evt-replay")
    assert obs["pre_existed"] is False
    assert obs["exists"] is True
    assert obs["final"] == "written pre-import"
    assert obs["event_id"] == "evt-replay"
    assert obs["path"] == str(tmp_path / "pre.txt")