"""Argus v0.0.11 A2 — F-E classifier knife: TC-18 (13 legs) + Z-C §4/§5
full 49-leg trial corpus + 26 cross-script twins + fixture documents +
closed-set membership lint (加詞＝契約事件).

Acceptance wording (LIMIT-3, verbatim, must never upgrade to "fully
verified"): verified for Latin word-boundary corpus + Z-C V4 CJK
amendment (probe-green); broader CJK corpus pending.

Rule provenance (verbatim laws implemented, zero improvisation):
  * REV5 §3.2 — Latin arm (full-word/full-phrase token equality, case
    folded, never substring) + R0 structural precondition + aggregate law.
  * Z-C amendment §1 (docs/superpowers/plans/2026-12-08-argus-zc-
    amendment.md) — V4 edge-anchor CJK law: IN = run-equality OR
    head-noun suffix anchor; OUT/Q = both run edges; BLOCK = 4th closed
    set, full-equality only, voids IN; dual literals, zero normalizer.
  * Z-C §2 — qualifier-domain collision law (R2') + script-invariance
    law (twin legs below); G1/G3 re-pins are amendment consequences,
    not regressions (Z-C §2 table).
  * REV4 §3.2 — closed-set word lists (零增刪) + 彙總律.
  * rev2 §4.2 — frontmatter name: (stage 1) + verification-mention
    token face (stage 3, literal token regex, prose-mention shape only).

Deviation-count leg note: the classifier is module-layer; it derives NO
deviations (A3's read-plane job) — every triple below carries the honest
0 in the deviations slot, pinned so a future wiring accident shows up
here first.
"""
import ast
import hashlib
from pathlib import Path

import pytest

from argus import skill_parser as sp

FIXROOT = Path(__file__).parent / "fixtures" / "skills"

LIMIT3 = ("verified for Latin word-boundary corpus + Z-C V4 CJK amendment "
          "(probe-green); broader CJK corpus pending")


def _parse_fixture(skill_dir):
    return sp.parse_skill((FIXROOT / skill_dir / "SKILL.md").read_text(
        encoding="utf-8"))


def _mini_doc(heading):
    """Wrap one heading in a 2-entry R0-satisfying body (the heading-leg
    triple needs a document face: class comes from classify, candidates/
    deviations counts from the aggregate law)."""
    body = heading + "\n\n1. First entry of the probe list.\n" \
                     "2. Second entry of the probe list.\n"
    return sp.parse_skill("---\nname: mini-fixture\n---\n\n# Mini\n\n" + body)


def _class_of(doc):
    return doc["lists"][0]["class"]


# ----------------------------------------------------- TC-18: REV5 §3.4, 13 legs
# (label, heading, class, n_candidates, n_deviations) — expectations verbatim
# from REV5 §3.3/§3.4 (probe output) and Z-C §5 (control matrix, Latin legs
# 五版皆零破).
TC18_HEADINGS = [
    ("C1 Steps hits (positive)", "## Steps", "(i)", 0),
    ("C2 Stepsize must NOT hit (neg)", "## Stepsize", "(ii)", 1),
    ("C3 Preprocessing must NOT hit (neg)", "## Preprocessing", "(ii)", 1),
    ("C4 Changelog -> iii (neg-excl)", "## Changelog", "(iii)", 0),
    ("C5 Configuration -> iii (neg-excl)", "## Configuration", "(iii)", 0),
    ("C6 Workflow Configuration -> ii", "## Workflow Configuration", "(ii)", 1),
    ("C7 Steps (sample output) -> ii trap", "## Steps (sample output)", "(ii)", 1),
    ("C8 IN/OUT simultaneous -> ii", "## Process Changes", "(ii)", 1),
    ("T1 true skill: ## Procedure", "## Procedure", "(i)", 0),
    ("T2 true skill: 教學循環＋定語",
     "## 教學循環（這是他的固定模式，逐題照走）", "(i)", 0),
]


@pytest.mark.parametrize("label,heading,want_class,n_cand",
                         TC18_HEADINGS, ids=[t[0] for t in TC18_HEADINGS])
def test_TC18_heading_legs_class_candidates_deviations(label, heading,
                                                       want_class, n_cand):
    got, rule = sp.classify_heading(heading)
    assert got == want_class, f"{label}: via {rule}"
    doc = _mini_doc(heading)
    assert _class_of(doc) == want_class
    assert len(doc["candidates"]) == n_cand
    assert len(doc.get("deviations", [])) == 0     # module layer: never any
    if want_class == "(i)":
        assert doc["steps_status"] == "established"
    elif n_cand:
        assert doc["steps_status"] == "not_established"


TC18_AGG = [
    ("A1 two class-(i) lists", ["## Steps", "## Workflow"],
     "not_established", "never concatenated -> declared_steps empty", 2),
    ("A2 one (i) + one (iii)", ["## Steps", "## Changelog"],
     "established", "steps from the single (i) list", 0),
    ("A3 zero (i) + one (ii)", ["## Stepsize"],
     "not_established", "candidates[] carries the honest-uncertain list", 1),
]


def _agg_doc(headings):
    parts = ["---\nname: mini-agg\n---\n\n# Mini\n\n"]
    for h in headings:
        parts.append(h + "\n\n1. Entry one.\n2. Entry two.\n\n")
    return sp.parse_skill("".join(parts))


@pytest.mark.parametrize("label,headings,want_status,note,n_cand",
                         TC18_AGG, ids=[t[0] for t in TC18_AGG])
def test_TC18_aggregate_law(label, headings, want_status, note, n_cand):
    doc = _agg_doc(headings)
    assert doc["steps_status"] == want_status, f"{label}: {note}"
    assert len(doc["candidates"]) == n_cand
    if label.startswith("A1"):
        assert doc["declared_steps"] == []     # 彙總律: 永不串接


# --------------------------------- Z-C §4: 49-leg trial corpus, module-backed
# (label, heading, expected class) — transcribed from
# docs/evidence/v011-zc/zc_probe_output.txt (V4 = adopted law, 49/49).
# Latin 13 = C1..C8/T1/T2 (scored above) + A1..A3; the tables below carry
# the CJK families: W/CE 8, P 4, BLOCK 3, M 4, F 5, G 3, real corpus 12.
ZC_W_CE = [
    ("W1 程序設計準則 (CE1)", "## 程序設計準則", "(ii)"),
    ("W2 惡性循環成因說明 (CE2)", "## 惡性循環成因說明", "(ii)"),
    ("W3 工作流程圖 (CE3)", "## 工作流程圖", "(ii)"),
    ("W4 安装程序 (CE4)", "## 安装程序", "(ii)"),
    ("W4t 安裝程序 (traditional twin of CE4)", "## 安裝程序", "(ii)"),
    ("W5 日誌輪轉機制 (OUT prefix edge -> iii)", "## 日誌輪轉機制", "(iii)"),
    ("W6 日誌分析流程 (IN∧OUT)", "## 日誌分析流程", "(ii)"),
    ("W7 設定同步步驟 (IN∧OUT)", "## 設定同步步驟", "(ii)"),
]
ZC_P = [
    ("P1 安裝步驟", "## 安裝步驟", "(i)"),
    ("P2 教學循環＋定語", "## 教學循環（這是他的固定模式，逐題照走）", "(i)"),
    ("P3 掃描流程", "## 掃描流程", "(i)"),
    ("P4 流程 standalone", "## 流程", "(i)"),
]
ZC_BLOCK = [
    ("B1 驱动程序 (driver)", "## 驱动程序", "(ii)"),
    ("B2 驅動程序 (driver, trad)", "## 驅動程序", "(ii)"),
    ("B3 執行程序 (exec program)", "## 執行程序", "(ii)"),
]
ZC_M = [
    ("M1 Workflow 步驟配置", "## Workflow 步驟配置", "(ii)"),
    ("M2 Steps 附範例輸出", "## Steps 附範例輸出", "(ii)"),
    ("M3 步驟 Configuration", "## 步驟 Configuration", "(ii)"),
    ("M4 30 天學習 workflow", "## 30 天學習 workflow", "(i)"),
]
ZC_F = [
    ("F1 步驟（示例）", "## 步驟（示例）", "(ii)"),
    ("F2 步驟：輸出範例", "## 步驟：輸出範例", "(ii)"),
    ("F3 步驟＼示例＼", "## 步驟＼示例＼", "(ii)"),
    ("F4 安裝步驟（配置） qualifier-domain -> (ii) [Z-C②]",
     "## 安裝步驟（配置）", "(ii)"),
    ("F5 Steps (configuration) Latin twin -> (ii)", "## Steps (configuration)",
     "(ii)"),
]
# G1/G3 are Z-C §2 RE-PINS toward their traditional twins (amendment
# consequence, upgrade not regression); G2 stays (ii) — 循环 in run
# prefix, edge-anchor never hits.
ZC_G = [
    ("G1 安装步骤 -> (i) (re-pin: trad twin 安裝步驟 is (i))", "## 安装步骤", "(i)"),
    ("G2 循环依赖检查 -> (ii) unchanged", "## 循环依赖检查", "(ii)"),
    ("G3 版本记录 -> (iii) (re-pin: trad twin 版本記錄 is (iii))", "## 版本记录", "(iii)"),
]
# Real-corpus 12 legs pinned from the A1p live scan (Z-C §5: 4 body-verified
# true positives + 8 honest-uncertain); titles quoted from
# docs/evidence/v011-zc/zc_probe_output.txt section (a).
ZC_REAL = [
    ("real:有新版本时", "## 有新版本时", "(ii)"),
    ("real:Per-family 三件套 (mandatory)", "## Per-family 三件套 (mandatory)", "(ii)"),
    ("real:deep-research 用法", "## 用法", "(ii)"),
    ("real:Voice Channel 实况模式（/voice join）除错",
     "## Voice Channel 实况模式（/voice join）除错", "(ii)"),
    ("real:job-search-scan-tw 掃描流程 (body-verified)", "## 掃描流程", "(i)"),
    ("real:leetcode-coaching 教學循環 (body-verified)",
     "## 教學循環（這是他的固定模式，逐題照走）", "(i)"),
    ("real:三種連線方式（先選對再動手）", "## 三種連線方式（先選對再動手）", "(ii)"),
    ("real:resume-cv 流程 (body-verified)", "## 流程", "(i)"),
    ("real:設計課程大綱（排程之前）", "## 設計課程大綱（排程之前）", "(ii)"),
    ("real:排程模式（兩個 cron job）", "## 排程模式（兩個 cron job）", "(ii)"),
    ("real:seo-analysis 用法", "## 用法", "(ii)"),
    ("real:travel-itinerary-planning 流程 (body-verified)", "## 流程", "(i)"),
]

ZC_ALL = (ZC_W_CE + ZC_P + ZC_BLOCK + ZC_M + ZC_F + ZC_G + ZC_REAL)


@pytest.mark.parametrize("label,heading,want", ZC_ALL,
                         ids=[t[0] for t in ZC_ALL])
def test_ZC_V4_trial_corpus_legs(label, heading, want):
    got, rule = sp.classify_heading(heading)
    assert got == want, f"{label}: got {got} via {rule}"


# --------------------------------- Z-C §5 twin legs: script-invariance law
# 26 legs = 13 CJK bases (W1..W7, W4t, P1, G1, G2, G3, F4) × opencc
# s2t/t2t twins, transcribed from zc_probe_output.txt section (c) —
# simplified/traditional literals pinned here as DATA (dual-literal law:
# the classifier never normalizes, so both spellings are tested as given).
ZC_TWINS = [
    ("W1[t2s]", "## 程序设计准则", "(ii)"),
    ("W1[s2t]", "## 程序設計準則", "(ii)"),
    ("W2[t2s]", "## 恶性循环成因说明", "(ii)"),
    ("W2[s2t]", "## 惡性循環成因說明", "(ii)"),
    ("W3[t2s]", "## 工作流程图", "(ii)"),
    ("W3[s2t]", "## 工作流程圖", "(ii)"),
    ("W4[t2s]", "## 安装程序", "(ii)"),
    ("W4[s2t]", "## 安裝程序", "(ii)"),
    ("W4t[t2s]", "## 安装程序", "(ii)"),
    ("W4t[s2t]", "## 安裝程序", "(ii)"),
    ("W5[t2s]", "## 日志轮转机制", "(iii)"),
    ("W5[s2t]", "## 日誌輪轉機制", "(iii)"),
    ("W6[t2s]", "## 日志分析流程", "(ii)"),
    ("W6[s2t]", "## 日誌分析流程", "(ii)"),
    ("W7[t2s]", "## 设定同步步骤", "(ii)"),
    ("W7[s2t]", "## 設定同步步驟", "(ii)"),
    ("P1[t2s]", "## 安装步骤", "(i)"),
    ("P1[s2t]", "## 安裝步驟", "(i)"),
    ("G1[t2s]", "## 安装步骤", "(i)"),
    ("G1[s2t]", "## 安裝步驟", "(i)"),
    ("G2[t2s]", "## 循环依赖检查", "(ii)"),
    ("G2[s2t]", "## 循環依賴檢查", "(ii)"),
    ("G3[t2s]", "## 版本记录", "(iii)"),
    ("G3[s2t]", "## 版本記錄", "(iii)"),
    ("F4[t2s]", "## 安装步骤（配置）", "(ii)"),
    ("F4[s2t]", "## 安裝步驟（配置）", "(ii)"),
]


@pytest.mark.parametrize("label,heading,want", ZC_TWINS,
                         ids=[t[0] for t in ZC_TWINS])
def test_ZC_script_invariance_twins(label, heading, want):
    assert sp.classify_heading(heading)[0] == want


# ---------------------------------------------------- the 8 named controls,
# by name (owner-named strings from REV5 §3 head + the aggregate trap):
NAMED8 = [
    ("Stepsize", "## Stepsize", "(ii)"),
    ("Preprocessing", "## Preprocessing", "(ii)"),
    ("Workflow Configuration", "## Workflow Configuration", "(ii)"),
    ("Changelog", "## Changelog", "(iii)"),
    ("Configuration", "## Configuration", "(iii)"),
    ("Steps (sample output)", "## Steps (sample output)", "(ii)"),
    ("Process Changes (IN and OUT simultaneous)", "## Process Changes", "(ii)"),
    ("Steps (positive)", "## Steps", "(i)"),
]


@pytest.mark.parametrize("label,heading,want", NAMED8,
                         ids=[t[0] for t in NAMED8])
def test_owner_named_control_strings(label, heading, want):
    assert sp.classify_heading(heading)[0] == want


def test_multi_procedural_never_concatenated_by_name():
    """'multi-procedural' named string: two class-(i) lists => (i)>=2 ->
    not_established, all candidates with provenance, never concatenated."""
    doc = _agg_doc(["## Steps", "## Workflow"])
    assert doc["steps_status"] == "not_established"
    assert doc["declared_steps"] == []
    assert [c["item_n"] for c in doc["candidates"]] == [2, 2]


def test_IN_and_OUT_simultaneous_law_no_preemption():
    """Z-C R2' core: IN∧OUT collision -> (ii), never a preemptive (iii)."""
    cls, rule = sp.classify_heading("## Workflow Configuration")
    assert cls == "(ii)" and rule.startswith("R2'")
    cls, rule = sp.classify_heading("## 安裝步驟（配置）")
    assert cls == "(ii)" and rule.startswith("R2'")


# ------------------------------------------------------------- fixture docs
def test_fixture_procedural_established_and_verification_tokens():
    doc = _parse_fixture("fake-procedural-skill")
    assert doc["name"] == "fake-procedural-skill"
    assert doc["steps_status"] == "established"
    rows = doc["declared_steps"]
    assert [r["ordinal"] for r in rows] == [1, 2]
    assert rows[0]["verification_mention"] is False
    assert rows[1]["verification_mention"] is True
    assert rows[1]["declared_shape"] == "prose-mention"   # token级 only
    assert rows[0]["declared_shape"] is None
    # coexist law: the Notes (ii) list still shows in candidates[]
    assert len(doc["candidates"]) == 1
    assert doc["candidates"][0]["heading"] == "## Notes"


def test_fixture_ambiguous_candidates_not_established_zero_deviations():
    """TC-18b shape (REV3 §5.5): candidates 有、deviations 零."""
    doc = _parse_fixture("fake-ambiguous-skill")
    assert doc["steps_status"] == "not_established"
    assert len(doc["candidates"]) == 1
    assert doc["declared_steps"] == []
    assert len(doc.get("deviations", [])) == 0


def test_fixture_multi_list_two_candidates_never_concatenated():
    """TC-18c shape: not_established + 兩候選 with provenance."""
    doc = _parse_fixture("fake-multi-list-skill")
    assert doc["steps_status"] == "not_established"
    assert doc["declared_steps"] == []          # 永不串接 (彙總律)
    assert [c["heading"] for c in doc["candidates"]] == ["## Steps",
                                                         "## Workflow"]


def test_fixture_changelog_zero_candidates_zero_registration():
    """TC-18d shape: class (iii) — 非步 + 零候選登記 (與 ambiguous 之分由
    字集載體明說, REV4 §3.3)."""
    doc = _parse_fixture("fake-changelog-skill")
    assert doc["steps_status"] is None          # 三類全空 -> 無步宣稱
    assert doc["candidates"] == []
    assert doc["declared_steps"] == []
    assert doc["lists"][0]["class"] == "(iii)"


def test_fixture_cjk_truepositive_established():
    doc = _parse_fixture("fake-cjk-scan-flow-skill")
    assert doc["steps_status"] == "established"
    assert len(doc["declared_steps"]) == 3


def test_fixture_teaching_loop_T2_full_document():
    doc = _parse_fixture("fake-cjk-teaching-loop-skill")
    assert doc["steps_status"] == "established"
    rows = doc["declared_steps"]
    assert len(rows) == 4
    assert [r["verification_mention"] for r in rows] == [False, False, True,
                                                        False]


def test_fixture_four_counterexamples_all_uncertain_never_established():
    """The 4 former CJK counterexamples (A1p CE1-CE4) are now correct:
    every one lands (ii); nothing enters steps; nothing is (iii)."""
    doc = _parse_fixture("fake-cjk-counterexample-skill")
    assert doc["steps_status"] == "not_established"
    assert {l["class"] for l in doc["lists"]} == {"(ii)"}
    assert len(doc["candidates"]) == 4
    assert doc["declared_steps"] == []


def test_fixture_block_artifact_nouns_voided():
    doc = _parse_fixture("fake-cjk-artifact-block-skill")
    assert doc["steps_status"] == "not_established"
    assert {l["class"] for l in doc["lists"]} == {"(ii)"}
    assert len(doc["candidates"]) == 3


def test_fixture_collision_coexist_and_qualifier_domain():
    doc = _parse_fixture("fake-cjk-collision-skill")
    assert doc["steps_status"] == "established"
    assert len(doc["declared_steps"]) == 2                 # from 安裝步驟
    assert len(doc["candidates"]) == 1                     # F4 (ii) shown
    assert doc["candidates"][0]["heading"] == "## 安裝步驟（配置）"
    iii = [l for l in doc["lists"] if l["class"] == "(iii)"]
    assert len(iii) == 1                                   # W5 zero-registered


def test_fixture_r0_fenced_and_single_entry_not_candidates():
    doc = _parse_fixture("fake-fence-r0-skill")
    assert doc["lists"] == []
    assert doc["steps_status"] is None
    assert doc["candidates"] == []


def test_no_frontmatter_name_is_none_and_body_name_ignored():
    doc = sp.parse_skill("# Headless\n\n## Steps\n\n1. a\n2. b\n")
    assert doc["name"] is None
    assert doc["steps_status"] == "established"
    doc2 = sp.parse_skill("# Head\n\nname: not-frontmatter\n")
    assert doc2["name"] is None


def test_candidate_row_shape_is_heading_range_count_sha():
    """REV4 §3.2 R3 / schema-spec §1: candidate = {標題, 行區間, 條數, sha};
    sha = sha256 over the list's declared entry texts (deterministic,
    replay-stable; pin re-derives it from the fixture file, not from the
    module under test)."""
    doc = _parse_fixture("fake-multi-list-skill")
    cand = doc["candidates"][0]
    assert set(cand) == {"heading", "line_lo", "line_hi", "item_n", "sha256",
                         "class"}
    assert cand["line_lo"] < cand["line_hi"]
    assert cand["item_n"] == 2
    lines = (FIXROOT / "fake-multi-list-skill" / "SKILL.md").read_text(
        encoding="utf-8").splitlines()
    entries = [ln[m.end():] for ln in lines[cand["line_lo"] - 1:cand["line_hi"]]
               if (m := sp.NUM_RE.match(ln))]
    assert len(entries) == cand["item_n"]
    assert hashlib.sha256("\n".join(entries).encode("utf-8")).hexdigest() \
        == cand["sha256"]


def test_declared_step_row_key_is_normalized_text_not_ordinal():
    """REV4 §2.6 條1: lowercase + whitespace-folded + decoration-stripped."""
    doc = sp.parse_skill("## Steps\n\n1. Run **PyTest   now** `please`\n"
                         "2. b\n")
    assert doc["declared_steps"][0]["row_key"] == "run pytest now please"


# ------------------------------------------------------- closed-set lint law
# Membership is pinned to the contract literals: changing a set without
# updating these pins (which carry the cites) = red. 加詞＝契約事件.
CONTRACT_IN = {
    "latin": ("steps", "workflow", "procedure", "process", "playbook",
              "loop", "cycle"),        # REV4 §3.2 verbatim (零增刪)
    "cjk": ("步驟", "步骤", "流程", "程序", "循環", "循环", "手順", "手顺"),
}
CONTRACT_OUT = {
    "latin": ("changelog", "release notes", "version history", "changes",
              "configuration", "config", "settings"),                 # REV4 §3.2
    "cjk": ("變更記錄", "变更记录", "版本記錄", "版本记录", "日誌", "日志",
            "設定", "设定", "配置"),                                   # REV4 §3.2
}
CONTRACT_Q = {
    "latin": ("sample", "output", "example", "demo", "screenshot"),   # REV4 §3.2
    "cjk": ("範例", "范例", "樣本", "样本", "輸出", "输出", "示例"),   # REV4 §3.2
}
CONTRACT_BLOCK = {
    "cjk": ("安裝程序", "安装程序", "驅動程序", "驱动程序",
            "執行程序", "执行程序"),   # Z-C §1 (4th set, initial 3 words 6 forms)
}


@pytest.mark.parametrize("name,want", [
    ("IN_LATIN", CONTRACT_IN["latin"]), ("IN_CJK", CONTRACT_IN["cjk"]),
    ("OUT_LATIN", CONTRACT_OUT["latin"]), ("OUT_CJK", CONTRACT_OUT["cjk"]),
    ("Q_LATIN", CONTRACT_Q["latin"]), ("Q_CJK", CONTRACT_Q["cjk"]),
    ("BLOCK_CJK", CONTRACT_BLOCK["cjk"]),
])
def test_closed_set_membership_requires_contract_cite(name, want):
    got = getattr(sp, name)
    assert isinstance(got, tuple), "closed sets are module-level frozen tuples"
    assert got == want, (f"{name} membership changed — adding or removing "
                         "a word is a contract event: cite REV4 §3.2 / "
                         "Z-C §1 and §3 in the amendment BEFORE editing "
                         "argus/skill_parser.py, then this pin.")


def test_closed_sets_are_immutable_tuples():
    """Frozen-tuple discipline: membership is bound at import; concatenation
    yields a new object and never mutates the module's set."""
    for name in ("IN_LATIN", "IN_CJK", "OUT_LATIN", "OUT_CJK", "Q_LATIN",
                 "Q_CJK", "BLOCK_CJK", "IN_SET", "OUT_SET", "Q_SET",
                 "BLOCK_SET"):
        assert isinstance(getattr(sp, name), tuple), name
    _ = sp.IN_SET + ("steps",)
    assert isinstance(sp.IN_SET, tuple)


def test_dual_literal_completeness_via_opencc_audit_only():
    """Z-C §3 decision A: every CJK word lists BOTH literals — t2s of each
    literal must also live in the same pool. opencc here is the OFFLINE
    auditor of the pair table, never a runtime dependency of the module."""
    pytest.importorskip("opencc")
    import opencc
    t2s = opencc.OpenCC("t2s").convert
    for pool in (sp.IN_CJK, sp.OUT_CJK, sp.Q_CJK, sp.BLOCK_CJK):
        for w in pool:
            assert t2s(w) in pool, f"dual-literal law broken for {w}"


def test_blocked_match_is_full_equality_only():
    """BLOCK arm: a run strictly equal to the literal voids IN; prefix or
    suffix positions never match BLOCK (Z-C §1)."""
    assert sp.hit("安裝程序", "## 安裝程序", kind="block")
    assert not sp.hit("安裝程序", "## 安裝程序更新指南", kind="block")
    assert not sp.hit("驱动程序", "## 驱动程序更新指南", kind="block")
    # F-A2-R1 (A3 順路): the tail-superstring form — literal at the RUN
    # END; full-equality-only means this never voids, and an endswith
    # mutation of the BLOCK arm would be visible exactly here:
    assert not sp.hit("安裝程序", "## 重新安裝程序", kind="block")
    assert not sp.hit("安装程序", "## 重新安装程序", kind="block")
    assert sp.hit("程序", "## 重新安裝程序", kind="in")   # IN arm holds


def test_IN_suffix_anchor_and_prefix_never_hits():
    assert sp.hit("步驟", "安裝步驟", kind="in")      # head-noun suffix
    assert sp.hit("步驟", "步驟", kind="in")          # full equality
    assert not sp.hit("步驟", "步驟安裝", kind="in")  # prefix NEVER
    assert not sp.hit("程序", "程序設計準則", kind="in")  # CE1 geometry
    assert not sp.hit("循環", "惡性循環成因說明", kind="in")  # CE2 mid-run


def test_OUT_edge_anchor_both_ends():
    """OUT/Q arm: equality OR either run edge; mid-run never (Z-C §1)."""
    assert sp.hit("日誌", "日誌輪轉機制", kind="out")   # prefix edge (W5)
    assert sp.hit("配置", "安裝步驟（配置）", kind="out")  # full-run equality
    assert sp.hit("輸出", "附範例輸出", kind="q")        # suffix edge (M2 Q arm)
    assert not sp.hit("日誌", "分析日誌輪轉", kind="out")  # mid-run NEVER


# ------------------------------------------------------------ discipline pins
def test_limit3_wording_present_verbatim_and_no_fully_verified_claim():
    src = Path(sp.__file__).read_text(encoding="utf-8")
    flat = " ".join(src.split())
    assert " ".join(LIMIT3.split()) in flat, "LIMIT-3 wording row missing"
    assert "fully verified" not in flat.lower(), \
        "LIMIT-3: no full-verification claim may enter the module"


def test_module_zero_normalizer_zero_opencc_runtime():
    """Z-C §3: zero normalizer at classifier runtime — imports are pure
    stdlib re/hashlib; no opencc, no unicodedata/NFKC anywhere."""
    tree = ast.parse(Path(sp.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "hashlib", "re"}, imported
    src = Path(sp.__file__).read_text(encoding="utf-8")
    assert "unicodedata" not in src
    assert "import opencc" not in src


def test_zero_wire_consumers_import_graph_pin():
    """Plan §A2 golden-untouched How: skill_parser is module-layer — only
    tests import it until A3 wires it (import-graph pin)."""
    root = Path(sp.__file__).parent
    offenders = []
    for py in root.rglob("*.py"):
        if py.name == "skill_parser.py":
            continue
        tree = ast.parse(py.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            if any(n.endswith("skill_parser") for n in names):
                offenders.append(py.name)
    assert offenders == [], f"wire consumer appeared before A3: {offenders}"


def test_zero_methodology_name_literals():
    """G-nobranch: no methodology NAMES in the classifier source (the
    closed sets are methodology-neutral heading vocabulary only)."""
    src = Path(sp.__file__).read_text(encoding="utf-8").lower()
    for name in ("superpowers", "fakeflow", "brainstorming"):
        assert name not in src, name


def test_probe_transcribed_expectations_self_consistency():
    """Trial-corpus arithmetic == the probe's m=49: the 10 Latin heading
    legs (C1..C8,T1,T2) + W/CE 8 + P 4 + BLOCK 3 + M 4 + F 5 + G 3 +
    real 12 = 49 scored legs; the A1..A3 aggregate legs are the 3 extra
    彙總律 probes of the TC-18 thirteen-leg family. (Z-C §4's prose slot
    says "Latin 13"; the probe's trial_corpus transcribed at 49 counts
    the 10 LAT heading legs — P2 duplicates T2 by design. Registered in
    the a2 report as a doc-arithmetic footnote, zero semantic effect.)"""
    assert len(TC18_HEADINGS) + len(ZC_ALL) == 49
    assert len(ZC_TWINS) == 26
    assert len(TC18_AGG) == 3
