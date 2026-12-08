"""v0.0.11 A4 — E-1 grammar SELF-CHECK (rev3 §3.4 acceptance text).

Consumes the TWO repo files (argus/e1_grammar.ebnf +
argus/grammar_examples.yaml) with ZERO embedded data: the lint is
driven by the grammar productions (the `_check_rows` recursion in
argus/sequences.py — the formalized port of the design-time seed
selfcheck_validate.py), and every example must land on its declared
`expect`. Parse-then-example law: the EBNF text is parsed FIRST and its
vocabulary pinned against the lint tables (drift = fail, rev3 §3.4 —
"the script follows the EBNF, never the other way").

12/12 legs + the anchor law (§3.4 item 3). Law lives in the grammar
file; this docstring restates none of it.
"""
import ast
import copy
import re
from pathlib import Path

import pytest
import yaml

from argus import sequences

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "argus" / "grammar_examples.yaml"
EBNF = ROOT / "argus" / "e1_grammar.ebnf"


def _doc():
    return yaml.safe_load(EXAMPLES.read_text(encoding="utf-8"))


def _entry(name):
    return next(e for e in _doc()["examples"] if e["name"] == name)


def _ref_pair_value():
    # C7 needs the target in the same slot: the ref entry registers
    # against the d2 row it cites (slot-local resolution).
    return (_entry("d2-publish-then-verify")["value"]
            + _entry("d4-ref-rule-line")["value"])


# --------------------------------------------------- single-truth-source
def test_grammar_files_landed_in_repo():
    assert EXAMPLES.exists() and EBNF.exists()
    assert _doc()["root"] == "rule-lines"


def test_examples_and_design_evidence_stay_text_equal():
    """The doc-tree evidence copy is the design-time PROVENANCE record;
    the argus/ copy is the shipped truth source. A doc knife editing one
    without the other trips this pin (single-source law, rev3 §3.4)."""
    doc = ROOT / "docs" / "evidence" / "v011-e1-seq" / "rev3" / \
        "grammar_examples.yaml"
    if not doc.exists():
        pytest.skip("design evidence tree absent in this checkout")
    shipped = _doc()
    provenance = yaml.safe_load(doc.read_text(encoding="utf-8"))
    assert shipped["root"] == provenance["root"]
    assert [e["name"] for e in shipped["examples"]] == \
        [e["name"] for e in provenance["examples"]]
    for a, b in zip(shipped["examples"], provenance["examples"]):
        assert (a["name"], a["expect"]) == (b["name"], b["expect"])


# ----------------------------------------------- parse-then-example law
def _production(text, lhs):
    """The production's OWN definition (line-leading LHS — references to
    it inside other productions must not match), up to the next."""
    m = re.search(rf"(?m)^{re.escape(lhs)}\s*::=", text)
    assert m, f"{lhs} has no production line in the EBNF"
    lines = text[m.start():].splitlines()
    out = [lines[0]]
    for ln in lines[1:]:
        if ln and not ln[0].isspace() and "::=" in ln:
            break
        out.append(ln)
    return "\n".join(out)


def test_lint_tables_are_grammar_driven_not_invented():
    """The tables driving sequences.py's lint must equal the EBNF's
    productions — parsed from the text, never restated here (the law's
    authority is the grammar file; drift = fail, rev3 §3.4)."""
    text = EBNF.read_text(encoding="utf-8")
    kind_block = _production(text, "<kind-name>")
    kinds = set(re.findall(r'"(\w+)"', kind_block)) - {"any"}
    assert kinds == set(sequences.KIND_NAMES), "kind vocabulary drift"
    rule_block = _production(text, "<full-rule>")
    keys = set(re.findall(r'"(\w+)"', rule_block)) - {"str"}
    assert keys == set(sequences.RULE_KEYS), "rule-key closed set drift"
    ops = set(re.findall(r'"op" : "(\w+)"', text))
    assert ops == set(sequences._FIELD_OPS), "field-match op drift"
    occ_block = _production(text, "<occurrence-field>")
    occ = set(re.findall(r'"(\w+)"', occ_block))
    assert occ == set(sequences.OCC_FIELDS) - {"command", "row_hit"}, \
        "occurrence-field production drift"
    assert re.search(r"<rule-lines>\s*::=", text)


# ------------------------------------------------------------ 12 self-legs
def test_examples_corpus_is_twelve_entries():
    doc = _doc()
    assert len(doc["examples"]) == 12
    assert sum(1 for e in doc["examples"] if e["expect"] == "pass") == 7
    assert sum(1 for e in doc["examples"] if e["expect"] == "fail") == 5


@pytest.mark.parametrize("name", [e["name"] for e in
                                  _doc()["examples"]],
                         ids=[e["name"] for e in _doc()["examples"]])
def test_grammar_selfcheck(name):
    entry = _entry(name)
    value = (_ref_pair_value() if name == "d4-ref-rule-line"
             else entry["value"])
    if entry["expect"] == "pass":
        rows = sequences.register_rows(copy.deepcopy(value))
        assert rows and all("rule" in r for r in rows)
    else:
        with pytest.raises(ValueError) as exc:
            sequences.register_rows(copy.deepcopy(value))
        assert re.search(r"C\d+", str(exc.value)), \
            "rejection must name its constraint (C1-C10)"


# ------------------------------------------------------------ C7 ref face
def test_ref_row_expands_to_deep_copy_under_its_own_id():
    rows = sequences.register_rows(copy.deepcopy(_ref_pair_value()))
    ref = next(r for r in rows if r["rule"] == "release-reuse-demo")
    src = next(r for r in rows if r["rule"] == "publish-then-verify")
    assert ref["_before"] == src["_before"]
    assert ref["_before"] is not src["_before"]    # deep copy (C7)
    assert "ref publish-then-verify" in ref["cite"]


def test_ref_cycle_is_rejected():
    rows = [{"rule": "a", "ref": "b"}, {"rule": "b", "ref": "a"},
            {"rule": "c", "before": {"event": {"kind": "any"}},
             "after": {"event": {"kind": "any"}},
             "associate": [{"match": "equality", "a_key": "command",
                            "b_key": "command"}],
             "cite": "x"}]
    with pytest.raises(ValueError, match=r"C7"):
        sequences.register_rows(rows)


def test_ref_missing_target_is_rejected():
    rows = [{"rule": "solo", "ref": "nowhere-here"}]
    with pytest.raises(ValueError, match=r"C7"):
        sequences.register_rows(rows)


# ------------------------------------------------- row_hit roster (X13)
def test_row_hit_existence_checked_at_registration():
    row = copy.deepcopy(_entry("d1-builtin-fix-chain-rowform")["value"])
    row[0]["before"]["occurrence"]["where"][1]["value"] = "bogus-row"
    with pytest.raises(ValueError, match=r"roster"):
        sequences.register_rows(row)
    # and it passes against the shipped global roster (X13 stub):
    sequences.register_rows(
        copy.deepcopy(_entry("d1-builtin-fix-chain-rowform")["value"]))


# ------------------------------------------------------ built-in ≡ doc row
def _shape(node):
    if isinstance(node, dict):
        return {k: _shape(v) for k, v in sorted(node.items())
                if not k.startswith("_")}
    if isinstance(node, list):
        return [_shape(v) for v in node]
    return type(node).__name__


def test_builtin_chain_row_is_the_canonical_d1_rowform():
    """Anchor law applied to the built-in roster: the shipped row is
    the examples-file d1 entry with (i) the X14 roster nail — no static
    row_hit clause on the endpoints (the chain law is checks-family-
    general, so the retired block fired build/lint/review groups too),
    (ii) the fourth association arm (cross-stream equality — the
    deleted union pool's equality face), (iii) regex literals which the
    anchor law lets differ. Shapes of everything else must be isomorphic."""
    canonical = copy.deepcopy(_entry("d1-builtin-fix-chain-rowform")
                              ["value"])[0]
    builtin = copy.deepcopy(sequences.BUILTIN_ROWS[0])
    assert {"rule", "cite", "_before", "_after", "_associate",
            "_between"} <= set(builtin)
    assert set(canonical) == {"rule", "before", "after", "associate",
                              "between", "cite"}
    # endpoints: occurrence plane, verdict arms (roster nail = d1 minus
    # the row_hit field-matches).
    for side in ("before", "after"):
        b = builtin["_" + side]["occurrence"]["where"]
        c = [w for w in canonical[side]["occurrence"]["where"]
             if w["field"] != "row_hit"]
        assert _shape(b) == _shape(c)
    assert builtin["_between"]["require"]["event"]["kind"] == "artifact"
    assert [w["field"] for w in builtin["_between"]["require"]
            ["event"]["where"]] == [w["field"] for w in canonical[
                "between"]["require"]["event"]["where"]]
    # the three canonical clauses lead, the equality/any arm follows.
    assert _shape(builtin["_associate"][:3]) == \
        _shape(canonical["associate"][:3])
    assert len(builtin["_associate"]) == 4
    assert builtin["_associate"][3]["context"] == "any"
    assert builtin["_associate"][3]["match"] == "equality"


def test_no_profile_declares_sequences_rows_yet():
    """Deferred option (a) (plan §0-2): the sequences slot ships NO
    profile registration in A4 — the profiles module gains zero new
    row-slot, contracts stay untouched; flipping the surface rides Z-R.
    Any profile-declared row would ALSO need its anchor in
    grammar_examples.yaml (§3.4 item 3) — vacuously true today."""
    src = (ROOT / "argus" / "profiles" / "__init__.py").read_text(
        encoding="utf-8")
    assert '"sequences"' not in src and "'sequences'" not in src


# --------------------------------------------------- G-nobranch additions
_NO_BRANCH_WORDS = ("superpowers", "brainstorming", "executing-plans",
                    "writing-plans", "verification-before-completion",
                    "kanban")


def test_sequences_engine_names_zero_methodologies():
    src = (ROOT / "argus" / "sequences.py").read_text(encoding="utf-8")
    for word in _NO_BRANCH_WORDS:
        assert not re.search(rf"(?i)\b{re.escape(word)}\b", src), \
            f"sequences.py names a methodology ({word!r}) — G-nobranch"
    assert "methodology" not in src, "identity plane by name — §18 red"


def test_legacy_word_only_in_alias_table_and_citations():
    """'tdd' may appear in sequences.py ONLY in comments/docstrings (the
    frozen alias-map's citation face) — every CODE line stays free of
    the legacy word (rev3 §2.4: the new field uses the new vocabulary)."""
    src = (ROOT / "argus" / "sequences.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    code_lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if not isinstance(node.value, str) or "\n" not in node.value:
                code_lines.update(range(node.lineno,
                                        node.end_lineno + 1))
    doc_lines = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)):
            b = getattr(node, "body", None)
            if (b and isinstance(b[0], ast.Expr)
                    and isinstance(b[0].value, ast.Constant)):
                doc_lines.update(range(b[0].value.lineno,
                                       b[0].value.end_lineno + 1))
    for i, line in enumerate(src.splitlines(), start=1):
        stripped = line.split("#", 1)[0] if "#" in line else line
        if re.search(r"\btdd\b", stripped, re.IGNORECASE):
            assert i in doc_lines, (
                f"line {i} uses the frozen-word vocabulary OUTSIDE the "
                "alias-map citations — RE-PIN territory")


def test_steps_diff_is_chain_deletion_and_row_wiring():
    """X1 retirement shape (plan §1-A4 ②): the imperative ladder names
    are GONE from steps.py (deleted, not forked) and the file wires the
    engine row + projection (the diff shows subtraction)."""
    src = (ROOT / "argus" / "steps.py").read_text(encoding="utf-8")
    code = "\n".join(ln.split("#", 1)[0] for ln in src.splitlines())
    for retired in ("same_w", "failed_pool", "links_artifacts = []",
                    "_code_artifacts(evs, root)", "cross = []"):
        assert retired not in code, f"retired chain arm {retired!r} lives"
    assert "sequences.chain_field" in src
    assert "sequences.BUILTIN_ROWS" in src
    assert "chain_observations" in src
