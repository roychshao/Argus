"""v0.0.7 T1 — argus/artifacts_grammar.py pure-table tests (plan Task 1 Step 1).

Table-driven, zero I/O. The grammar is the single truth source for
"which tool args declare a file artifact", shared verbatim by BOTH arms
(normalizers/hermes.py fan-out, collector/mapper.py live fan-out). Pinned
here per the plan's Interfaces + Review Focus 2/3:

  * table hit -> candidates; table miss (read_file, terminal, unknown tool)
    -> NOTHING (no name-similarity guessing, UNKNOWN-iron-rule discipline);
  * execute_code is IN the table with ZERO keys — terminal-command redirect
    strings ("echo hi > /tmp/f") never yield artifacts (anti-goal: 不抽不猜);
  * deep-path negative (Review Focus 2): args JSON longer than 200 chars
    with the path past the canonical excerpt cap — the grammar reads the
    FULL args object, so the path returns complete;
  * args shapes: dict / JSON str / bytes / non-JSON / None; path key
    present but empty or non-string -> candidate refused (iron law 2);
  * paths kept VERBATIM (absolute or relative), never normalized.

Import discipline (mirrors tests/test_steps_pure.py::test_steps_py_is_pure_stdlib):
argus/artifacts_grammar.py imports stdlib ONLY — no argus.*, no I/O —
pinned by source scan below (the plan Task 1: PURE module, no normalizer/
collector imports).
"""
import json
import re
from pathlib import Path

from argus.artifacts_grammar import ARTIFACT_TOOLS, artifact_candidates

REPO_ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------ import hygiene


def test_artifacts_grammar_py_is_pure_stdlib():
    src = (REPO_ROOT / "argus" / "artifacts_grammar.py").read_text(
        encoding="utf-8")
    bad = [ln for ln in src.splitlines()
           if re.match(r"\s*(import argus|from argus)", ln)]
    assert not bad, \
        f"argus/artifacts_grammar.py must import zero argus modules: {bad}"


# ------------------------------------------------------------- table shape


def test_table_lists_only_write_semantics_tools():
    assert "write_file" in ARTIFACT_TOOLS
    assert "patch" in ARTIFACT_TOOLS
    # read-class tools are NOT in the table = never produce (design §3.1)
    assert "read_file" not in ARTIFACT_TOOLS
    assert "search_files" not in ARTIFACT_TOOLS
    assert "session_search" not in ARTIFACT_TOOLS
    # execute_code IS listed but declares ZERO path keys — the negative is
    # a documented table decision, not an accident of absence (design
    # Anti-goals: never guess files from redirect strings).
    assert ARTIFACT_TOOLS["execute_code"] == ()
    # every value is a tuple of str keys
    assert all(isinstance(k, str) and isinstance(v, tuple)
               and all(isinstance(s, str) for s in v)
               for k, v in ARTIFACT_TOOLS.items())


# -------------------------------------------------------------- table hits


def test_write_file_yields_one_candidate():
    got = artifact_candidates("write_file", {"path": "/tmp/notes.md",
                                             "content": "hello"})
    assert got == [{"path": "/tmp/notes.md", "artifact_kind": "file"}]


def test_patch_yields_one_candidate():
    got = artifact_candidates("patch", {"path": "src/app.py",
                                        "old_string": "a",
                                        "new_string": "b"})
    assert got == [{"path": "src/app.py", "artifact_kind": "file"}]


def test_args_accept_json_string_form():
    args = json.dumps({"path": "out/report.txt", "content": "x" * 300})
    assert artifact_candidates("write_file", args) == \
        [{"path": "out/report.txt", "artifact_kind": "file"}]


def test_args_accept_bytes_form():
    args = json.dumps({"path": "a.md", "content": "hi"}).encode("utf-8")
    assert artifact_candidates("write_file", args) == \
        [{"path": "a.md", "artifact_kind": "file"}]


def test_bytes_form_of_bytes_marker_still_decodes():
    # the json_bytes_default discipline twin: a whole-args bytes blob that
    # already carries the {"__bytes_b64__": ...} marker form round-trips.
    import base64
    inner = json.dumps({"path": "b.md"}).encode("utf-8")
    wrapped = json.dumps({"__bytes_b64__":
                          base64.b64encode(inner).decode("ascii")})
    assert artifact_candidates("write_file", wrapped.encode("utf-8")) == \
        [{"path": "b.md", "artifact_kind": "file"}]


# --------------------------------------------- deep path beyond 200 (RF-2)


def test_path_past_200_char_excerpt_cap_survives_whole():
    # Review Focus 2: the excerpt cap is NOT the grammar's input — the
    # FULL args object is, so a path buried past char 200 returns intact.
    args = {"content": "x" * 400, "path": "/very/deep/dir/目标-file.py"}
    blob = json.dumps(args)
    assert len(blob) > 200
    assert blob.index("path") > 200          # the key sits past the cap
    for form in (args, blob, blob.encode("utf-8")):
        assert artifact_candidates("write_file", form) == \
            [{"path": "/very/deep/dir/目标-file.py",
              "artifact_kind": "file"}], form


# ---------------------------------------------------------- table misses


def test_read_file_never_produces():
    assert artifact_candidates("read_file", {"path": "a.py"}) == []


def test_terminal_and_execute_code_never_produce():
    assert artifact_candidates("terminal",
                               {"command": "echo hi > /tmp/f"}) == []
    assert artifact_candidates("execute_code",
                               {"code": "echo hi > /tmp/f"}) == []
    assert artifact_candidates("execute_code",
                               {"code": "open('f','w').write('x')"}) == []


def test_unlisted_tool_never_produces():
    assert artifact_candidates("mystery_tool", {"path": "a.py"}) == []
    # near-miss names are NOT guessed (no name-similarity, taxonomy rule)
    assert artifact_candidates("write_files", {"path": "a.py"}) == []
    assert artifact_candidates("patching", {"path": "a.py"}) == []


def test_non_string_tool_name_never_produces():
    assert artifact_candidates(None, {"path": "a.py"}) == []
    assert artifact_candidates(7, {"path": "a.py"}) == []


# ------------------------------------------------------- args honesty edge


def test_args_not_json_produces_nothing():
    assert artifact_candidates("write_file", "{not json") == []
    assert artifact_candidates("write_file", "") == []
    assert artifact_candidates("write_file", None) == []
    assert artifact_candidates("write_file", b"\xff\xfe not utf8 json") == []
    # valid JSON but not an object
    assert artifact_candidates("write_file", json.dumps(["a", "b"])) == []
    assert artifact_candidates("write_file", 42) == []


def test_path_key_empty_or_non_string_refused():
    assert artifact_candidates("write_file", {"path": ""}) == []
    assert artifact_candidates("write_file", {"path": None}) == []
    assert artifact_candidates("write_file", {"path": 123}) == []
    assert artifact_candidates("write_file", {"path": ["a.py"]}) == []
    assert artifact_candidates("write_file", {"content": "no path key"}) == []


def test_paths_verbatim_no_normalization():
    for p in ("a.py", "./a.py", "../pkg/a.py", "/tmp/a.py", "C:\\a.py",
             "  spaced  ", "a" * 500):
        assert artifact_candidates("write_file", {"path": p}) == \
            [{"path": p, "artifact_kind": "file"}]


# ------------------------------------------------- multiple candidates


def test_multi_key_tool_yields_multiple_files_deduping_same_path():
    # the dual-file-args shape (spec §3.1 write/edit aliases carry both
    # path key spellings): two distinct paths -> two candidates, table
    # order; the same path under both keys -> ONE candidate (a call
    # declares one artifact, never two).
    got = artifact_candidates("write", {"file_path": "b.txt", "path": "a.txt"})
    assert [c["path"] for c in got] == ["a.txt", "b.txt"]
    same = artifact_candidates("edit", {"path": "a.txt",
                                        "file_path": "a.txt"})
    assert same == [{"path": "a.txt", "artifact_kind": "file"}]
