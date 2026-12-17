"""Tests for the resurrected argus/artifacts_grammar.py (observation-face Task 3).

Pure vocabulary + extraction module: stdlib only, zero I/O (old discipline
verbatim).  Resurrected from the a4b66ec lineage and amended per the signed
Task 3 brief (observation-face design REV2):

- ``terminal`` ADDED to ARTIFACT_TOOLS as an IN-TABLE documented negative
  (hermes writes via shell — never guessed);
- the ``__bytes_b64__`` envelope branch DROPPED (hook args never carry a
  storage envelope — recorded, not guessed);
- lenient parse: dict passthrough, else guarded json.loads
  (ValueError/TypeError/RecursionError -> []);
- paths VERBATIM (NO normalization, no glob, no case folding);
- dedup within the call in table order.

Step 1 pins (per the brief):
- positives: write_file/patch with the measured CONTENT-FIRST full-args
  shape (Review Focus 1 — the excerpt never carries the path; only FULL
  args do) -> one candidate; write/edit ``file_path`` fallback;
- negatives: ``terminal``, ``execute_code`` (in-table documented
  negatives), ``read_file`` (NOT in the table — read is not a production
  fact), truncated-JSON excerpt (Review Focus 2: unparseable -> declares
  nothing, never guessed), empty/None args, non-dict JSON -> all [];
- verbatim pin: ``"./A.MD"`` stays ``"./A.MD"`` (the near-miss case/
  normalization MATCHING lives downstream, Task 4 costume pin);
- dedup pin: the same path under two keys -> one candidate;
- purity: stdlib-only imports, zero argus imports (source scan).
"""
import json
import re
import sys
from pathlib import Path

import pytest

from argus.artifacts_grammar import ARTIFACT_TOOLS, artifact_candidates

REPO_ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------- signed table shape


def test_table_equals_signed_interface_verbatim():
    # The signed ARTIFACT_TOOLS value, verbatim — terminal rides as the
    # 6th in-table documented negative; read-class stays ABSENT.
    assert ARTIFACT_TOOLS == {
        "write_file": ("path",),
        "patch": ("path",),
        "write": ("path", "file_path"),
        "edit": ("path", "file_path"),
        "execute_code": (),
        "terminal": (),
    }


def test_read_class_tools_are_absent_from_the_table():
    # never extract, never guess: a read is not a production fact — read-class tools are
    # NOT in the table, so they can never produce candidates.
    assert "read_file" not in ARTIFACT_TOOLS
    assert "search_files" not in ARTIFACT_TOOLS
    assert "session_search" not in ARTIFACT_TOOLS


def test_module_is_pure_stdlib():
    # Old discipline verbatim: PURE module — stdlib only, zero argus
    # imports, zero I/O (source scan; mirrors the steps.py purity pin).
    src = (REPO_ROOT / "argus" / "artifacts_grammar.py").read_text(
        encoding="utf-8")
    mods = {m.group(1) for m in re.finditer(
        r"^\s*(?:import|from)\s+([A-Za-z_][A-Za-z0-9_]*)",
        src, re.MULTILINE)}
    bad = sorted(mods - set(sys.stdlib_module_names))
    assert not bad, f"non-stdlib imports in artifacts_grammar: {bad}"
    assert not any(m == "argus" or m.startswith("argus.") for m in mods)


# ------------------------------------------------------------- table hits


@pytest.mark.parametrize("tool", ["write_file", "patch"])
def test_content_first_full_args_yield_one_candidate(tool):
    # Review Focus 1: the MEASURED real shape is content-first — a
    # 200-char excerpt never carries the path; only FULL args do.  The
    # grammar consumes the COMPLETE args object, so the declared path
    # returns whole even when the content dwarfs it.
    args = {"path": "a.md", "content": "x" * 400}
    assert artifact_candidates(tool, args) == [
        {"path": "a.md", "artifact_kind": "file"}]


@pytest.mark.parametrize("tool", ["write_file", "patch"])
def test_json_str_and_bytes_forms_of_full_args(tool):
    # The args contract: dict | JSON str | bytes (complete args, any
    # carrier form).
    args = {"path": "a.md", "content": "hi"}
    want = [{"path": "a.md", "artifact_kind": "file"}]
    assert artifact_candidates(tool, json.dumps(args)) == want
    assert artifact_candidates(tool, json.dumps(args).encode("utf-8")) == want


@pytest.mark.parametrize("tool", ["write", "edit"])
def test_file_path_fallback(tool):
    # write/edit carry the dual key spellings ("path", "file_path") —
    # a call with ONLY file_path still declares its artifact.
    args = {"file_path": "b.md", "content": "hi"}
    assert artifact_candidates(tool, args) == [
        {"path": "b.md", "artifact_kind": "file"}]


# ------------------------------------------------------ documented negatives


def test_terminal_declares_nothing():
    # In-table documented negative: hermes writes via shell — files from
    # redirect strings ("echo hi > f") are NEVER guessed (never extract, never guess).
    assert "terminal" in ARTIFACT_TOOLS
    assert artifact_candidates("terminal",
                               {"command": "echo hi > /tmp/f"}) == []


def test_execute_code_declares_nothing():
    # In-table documented negative: guessing files from code text
    # ("open('f','w')") is forbidden — the empty tuple keeps the
    # negative decision IN the table, visible to tests.
    assert ARTIFACT_TOOLS["execute_code"] == ()
    assert artifact_candidates("execute_code",
                               {"code": "open('f','w').write('x')"}) == []


def test_read_file_is_not_in_the_table():
    # Table miss = declares NOTHING (no name-similarity guessing).
    assert artifact_candidates("read_file", {"path": "a.py"}) == []
    assert artifact_candidates("read_file", {"path": "a.py",
                                             "offset": 1}) == []


# ------------------------------------------------------ args honesty edges


def test_truncated_json_excerpt_declares_nothing():
    # Review Focus 2: a declaration is the source's CLAIM — an excerpt
    # truncated mid-JSON is unparseable, so it declares NOTHING (never
    # regex-salvaged).
    blob = json.dumps({"path": "a.md", "content": "x" * 400})
    truncated = blob[:200]
    assert not truncated.endswith("}")
    with pytest.raises(ValueError):
        json.loads(truncated)          # the excerpt genuinely fails to parse
    assert artifact_candidates("write_file", truncated) == []
    assert artifact_candidates("write_file", "{not json") == []


def test_empty_and_none_args_declare_nothing():
    assert artifact_candidates("write_file", "") == []
    assert artifact_candidates("write_file", None) == []
    assert artifact_candidates("write_file", {}) == []
    assert artifact_candidates("write_file", b"") == []


def test_non_dict_json_declares_nothing():
    # Valid JSON that is not an object declares nothing; neither does a
    # non-str/non-bytes/non-dict Python value.
    assert artifact_candidates("write_file", json.dumps(["a", "b"])) == []
    assert artifact_candidates("write_file", "42") == []
    assert artifact_candidates("write_file", 42) == []
    assert artifact_candidates("write_file", ["a", "b"]) == []


def test_path_values_must_be_non_empty_strings():
    # Nothing is defaulted or coerced: empty / None / non-str values are
    # refused; a missing path key declares nothing.
    assert artifact_candidates("write_file", {"path": ""}) == []
    assert artifact_candidates("write_file", {"path": None}) == []
    assert artifact_candidates("write_file", {"path": 123}) == []
    assert artifact_candidates("write_file", {"content": "no path key"}) == []


# ------------------------------------------------------------- verbatim pin


def test_paths_stay_verbatim_no_normalization():
    # "./A.MD" stays "./A.MD" — no case folding, no prefix stripping,
    # no normalization of any kind (the grammar would LIE about the
    # bytes the source carried).  Downstream near-miss MATCHING
    # (Plan.MD vs plan.md) is Task 4's costume pin.
    got = artifact_candidates("write_file", {"path": "./A.MD",
                                             "content": "x"})
    assert got == [{"path": "./A.MD", "artifact_kind": "file"}]
    assert got[0]["path"] == "./A.MD"


# -------------------------------------------------------------- dedup pin


def test_same_path_under_two_keys_is_one_candidate():
    # Dedup WITHIN the call, in table order: a call declares one
    # artifact per distinct path, never two.
    got = artifact_candidates("write", {"path": "a.txt",
                                        "file_path": "a.txt"})
    assert got == [{"path": "a.txt", "artifact_kind": "file"}]
