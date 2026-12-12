"""v0.0.11 knife K2 — the Profile-Spec v2 declaration slots + registered-graph
laws L1–L10 (docs/architecture/profile-specification-v1.md §3/§6.1/§9-K2).

The knife law this file enforces:

  * PURE EXTENSION — the workflow/meta v2 slots are OPTIONAL dataclass fields
    with absence-neutral defaults; the built-in v1 profiles (superpowers /
    hermes-kanban) keep registering and validating UNCHANGED (an absent v2
    slot == "not declared", never rendered empty/none — spec §2 禁空/EMPTY-OK);
  * SINGLE SOURCE — every v2 value domain is READ from
    ``argus/profiles/domains.py:FIELD_DOMAINS``; there is NO second value-domain
    table in ``argus/profiles/__init__.py`` (spec §6.1:381-389);
  * v1-forbidden-in-v2 — the four v1 workflow legacy slots and ``meta.labels``
    are FORBIDDEN in a v2 file (version >= 2); mixed write == red;
  * the registered-graph laws L1–L10 (§3:177-218) run as named functions at
    the register door, each with a positive case and a target-only negative
    (anti-interception review, §8:554 — the negative names ITS law, not another
    rule catching first).

RECORDED gaps / interpretations (recorded, not bypassed):
  * ``edges.default`` is mandated by L5 (§3:193) but omitted from the §6.1
    roster — the field spec was added to domains.py per the task's "extend
    domains.py if a field spec is missing" rule.
  * L10's "diamond edge carries on=/condition_ref = red" form is SUBSUMED by
    L6/RC2 (on= on a non-gate out-edge) and the row-level conditional-presence
    rule (condition_ref on a non-branch edge); those fire first, so L10 does
    not re-check it and no target-only L10 case for it is constructible.
  * A pure forward cycle also trips L7 (no terminal); the L2 negative below is
    built with a gate exit so L2 fires target-only.
  * ``emphasize``/view_hints is the v1 loose tuple — its activation is a later
    knife; L1.name covers edge endpoints + artifact.node + checks.node only.
  * T1–T3 (§3:232-240) are observation-side termination laws with NO
    register-time lint face (T1's loop exclusion is structural via L2+L4).

Registration hygiene mirrors the M1/M2 suites: every registration is torn down.
"""
import pytest

from argus import profiles as P
from argus.profiles import domains as D
from argus.profiles import hermes_kanban as HK
from argus.profiles import superpowers as SP


@pytest.fixture
def clean_table():
    before = dict(P.PROFILES)
    yield
    P.PROFILES.clear()
    P.PROFILES.update(before)


# --------------------------------------------------------------- builders ---

def _meta2(pid="k2-probe", **kw):
    kw.setdefault("stability", "stable")
    return P.MetaBlock(version=2, id=pid, **kw)


def _wf2(**kw):
    kw.setdefault("version", 2)
    return P.WorkflowBlock(**kw)


def _node(nid, **kw):
    row = {"id": nid}
    row.update(kw)
    return row


def _edge(src, dst, kind, **kw):
    row = {"from": src, "to": dst, "kind": kind}
    row.update(kw)
    return row


def _grammar2():
    """grammar rows carrying ids — the §3.0 referenceability anchor for L8."""
    return P.GrammarBlock(
        version=1,
        contract_paths=({"id": "plan-doc", "pattern": "docs/plans/",
                         "cite": "k2-test"},),
        lines=({"id": "ledger-lines", "kind": "task-complete",
                "pattern": r"Task\s+\d+", "cite": "k2-test"},),
        claims=({"id": "commit", "kind": "task-complete",
                 "pattern": r"(?i)git commit", "cite": "k2-test"},),
        checks=({"id": "review-verdict", "check": "review", "tool": "ledger",
                 "pattern": r"(?i)verdict", "cite": "k2-test"},
                {"id": "pytest-board", "check": "test", "tool": "terminal",
                 "pattern": r"pytest( |$)", "cite": "k2-test"},
                {"id": "x", "check": "test", "tool": "terminal",
                 "pattern": r"x", "cite": "k2-test"},),
    )


def _full_v2_profile(pid="k2-probe"):
    """The §8 normative superpowers example, as a dataclass Profile — the
    positive baseline that exercises EVERY v2 slot and passes L1–L10."""
    meta = _meta2(
        pid=pid,
        description="Skill-driven development: design -> plan -> setup -> "
                    "TDD -> review -> verification -> finish.",
        purpose="把 agent 開發過程變成可審計的工程流程",
        applicability=("多步驟軟體開發", "需要 review/gate 的交付"),
        groups=("bootstrap", "meta"),
        provenance={"generated_by": "hand-ported",
                    "approved_by": ("2026-12-07: owner port 裁決",)},
    )
    wf = _wf2(
        nodes=(
            _node("design", purpose="拿出可被否決的形態"),
            _node("plan", purpose="切成可執行的刀"),
            _node("setup", requiredness="optional"),
            _node("implement", done_when=("artifact:ledger",)),
            _node("review-gate", kind="gate",
                  check_ref=("check:review-verdict",)),
            _node("verify-gate", kind="gate",
                  check_ref=("check:pytest-board",)),
            _node("finish", done_when=("artifact:blade-commit",)),
        ),
        edges=(
            _edge("design", "plan", "sequential"),
            _edge("plan", "setup", "sequential"),
            _edge("plan", "implement", "sequential"),
            _edge("setup", "implement", "sequential"),
            _edge("implement", "review-gate", "sequential"),
            _edge("review-gate", "verify-gate", "sequential", on="pass"),
            _edge("review-gate", "implement", "retry", on="fail",
                  max_attempts=3),
            _edge("verify-gate", "finish", "sequential", on="pass"),
            _edge("verify-gate", "implement", "rollback", on="fail"),
        ),
        artifacts=(
            {"id": "plan-doc", "node": "plan", "requiredness": "conditional",
             "condition_ref": "node:setup",
             "carries": {"kind": "path", "ref": "plan-doc"}},
            {"id": "ledger", "node": "implement", "requiredness": "required",
             "carries": {"kind": "line", "ref": "ledger-lines"}},
            {"id": "board-run", "node": "verify-gate",
             "requiredness": "required",
             "carries": {"kind": "check", "ref": "pytest-board"}},
            {"id": "blade-commit", "node": "finish",
             "requiredness": "required",
             "carries": {"kind": "claim", "ref": "commit"}},
            {"id": "run-report", "node": "finish", "requiredness": "optional",
             "carries": {"kind": "event", "ref": "report"}},
        ),
        quality=(
            {"id": "gold-law", "statement": "gold 絕不規則自輸出",
             "enforced_by": "check:review-verdict"},
            {"id": "rerun-law", "statement": "每刀 committed-state 復跑"},
        ),
        roles=(
            {"role": "implementer",
             "tools": ("terminal", "patch", "write_file")},
            {"role": "reviewer", "tools": ("read_file",)},
        ),
        completion={"requires": ("artifact:ledger", "artifact:board-run",
                                 "artifact:blade-commit")},
    )
    return P.Profile(meta=meta, grammar=_grammar2(), workflow=wf)


# ============================================== 1. positive: the whole v2 ====

def test_full_v2_profile_validates():
    P.validate(_full_v2_profile())            # no raise — every slot legal


def test_full_v2_profile_registers_and_is_readable(clean_table):
    prof = _full_v2_profile(pid="k2-register")
    P.register(prof)
    got = P.get("k2-register")
    assert got is prof
    # every v2 slot is declared and readable (never empty-rendered)
    assert got.workflow.nodes and got.workflow.edges
    assert got.workflow.artifacts and got.workflow.quality
    assert got.workflow.roles and got.workflow.completion
    assert got.meta.description and got.meta.provenance
    # M2 freeze law: re-validating the REGISTERED (frozen) profile passes —
    # rows are read-only views, the same law sees the same values.
    P.validate(got)


def test_frozen_v2_rows_are_readonly_views(clean_table):
    from types import MappingProxyType
    prof = _full_v2_profile(pid="k2-frozen")
    P.register(prof)
    assert isinstance(prof.workflow.nodes[0], MappingProxyType)
    with pytest.raises(TypeError):
        prof.workflow.nodes[0]["id"] = "x"     # row rebind raises


# ============================================ 2. absence law (built-ins) ====

def test_builtin_profiles_are_v1_and_absent_v2():
    # superpowers + hermes-kanban ride v1 slots; the v2 slots are ABSENT
    # (None/()) — the absence law, never rendered empty/none.
    for prof in (SP.PROFILE, HK.PROFILE):
        P.validate(prof)                       # still legal, unchanged
        assert prof.meta.version == 1
        assert prof.meta.description is None
        assert prof.meta.purpose is None
        assert prof.meta.applicability == ()
        assert prof.meta.groups == ()
        assert prof.meta.provenance is None
        assert prof.workflow.version == 1
        assert prof.workflow.nodes == ()
        assert prof.workflow.edges == ()
        assert prof.workflow.artifacts == ()
        assert prof.workflow.quality == ()
        assert prof.workflow.roles == ()
        assert prof.workflow.completion is None


def test_v1_workflow_slots_still_legal_at_version_one():
    # the built-in shape: version=1 + v1 slots present is NOT mixed-write red
    prof = P.Profile(meta=P.MetaBlock(version=1, id="v1-legacy"),
                     workflow=P.WorkflowBlock(
                         version=1,
                         phases={"plan": "p"}, phase_order=("plan",)))
    P.validate(prof)


# ======================================= 3. v1-forbidden-in-v2 (mixed=red) ==

@pytest.mark.parametrize("slot,value", [
    ("phases", {"plan": "p"}),
    ("phase_order", ("plan",)),
    ("skill_steps", {"s": {}}),
    ("evidence_classes", ("artifact",)),
])
def test_v1_workflow_slots_forbidden_in_v2(slot, value):
    wf = _wf2(nodes=(_node("a"),))
    wf_kwargs = {slot: value}
    prof = P.Profile(
        meta=_meta2(),
        workflow=P.WorkflowBlock(version=2, nodes=(_node("a"),), **wf_kwargs))
    with pytest.raises(ValueError, match="FORBIDDEN in a v2 workflow"):
        P.validate(prof)


def test_v1_meta_labels_forbidden_in_v2():
    prof = P.Profile(meta=_meta2(labels={"zh": "探針"}))
    with pytest.raises(ValueError, match="FORBIDDEN in a v2 meta"):
        P.validate(prof)


def test_v2_with_empty_v1_slots_is_legal():
    # absence law: the v1 slots at their empty defaults are NOT declared
    prof = P.Profile(meta=_meta2(), workflow=_wf2(nodes=(_node("a"),)))
    P.validate(prof)


# ============================== 4. value domains (single source, §6.1) ======

def test_single_source_the_table_is_imported_not_copied():
    # __init__ reads FIELD_DOMAINS from domains.py — same object, no 2nd table
    assert P.FIELD_DOMAINS is D.FIELD_DOMAINS
    assert D.field_domain("workflow", "nodes", "id") is not None


def test_bad_node_kind_enum_rejected():
    prof = P.Profile(meta=_meta2(),
                     workflow=_wf2(nodes=(_node("a", kind="weird"),)))
    with pytest.raises(ValueError, match="must be one of"):
        P.validate(prof)


def test_bad_edge_kind_enum_rejected():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b")),
                      edges=(_edge("a", "b", "diagonal"),)))
    with pytest.raises(ValueError, match="must be one of"):
        P.validate(prof)


def test_free_text_ref_rejected():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a", check_ref=("not-a-ref",)),)))
    with pytest.raises(ValueError, match="ref"):
        P.validate(prof)


def test_max_attempts_below_two_rejected():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b")),
                      edges=(_edge("a", "b", "sequential",
                                   max_attempts=1),)))
    with pytest.raises(ValueError, match=">= 2"):
        P.validate(prof)


def test_prose_over_max_len_rejected():
    prof = P.Profile(meta=_meta2(purpose="x" * 301))
    with pytest.raises(ValueError, match="at most 300"):
        P.validate(prof)


def test_empty_prose_rejected():
    prof = P.Profile(meta=_meta2(description="   "))
    with pytest.raises(ValueError, match="non-empty"):
        P.validate(prof)


def test_applicability_item_over_120_rejected():
    prof = P.Profile(meta=_meta2(applicability=("x" * 121,)))
    with pytest.raises(ValueError, match="at most 120"):
        P.validate(prof)


def test_applicability_over_8_items_rejected():
    prof = P.Profile(meta=_meta2(applicability=tuple("a" for _ in range(9))))
    with pytest.raises(ValueError, match="at most 8"):
        P.validate(prof)


def test_bad_groups_format_rejected():
    prof = P.Profile(meta=_meta2(groups=("Bad_Group",)))
    with pytest.raises(ValueError, match="does not match"):
        P.validate(prof)


def test_bad_tool_format_rejected():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(roles=({"role": "dev", "tools": ("NOT A TOOL",)},)))
    with pytest.raises(ValueError, match="does not match"):
        P.validate(prof)


def test_node_name_never_node_prefixed():
    # §3.0:129-134 — edge endpoints are bare node-names, never ``node:``
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b")),
                      edges=(_edge("node:a", "b", "sequential"),)))
    with pytest.raises(ValueError, match="node-name"):
        P.validate(prof)


def test_duplicate_node_id_rejected():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("a"))))
    with pytest.raises(ValueError, match="duplicate id"):
        P.validate(prof)


def test_provenance_bad_generated_by_rejected():
    prof = P.Profile(
        meta=_meta2(provenance={"generated_by": "guessed"}))
    with pytest.raises(ValueError, match="must be one of"):
        P.validate(prof)


def test_provenance_unknown_key_rejected():
    prof = P.Profile(
        meta=_meta2(provenance={"generated_by": "hand-ported",
                                "extra": "x"}))
    # inline tables share the row-slot validator -> the v1-house phrase
    with pytest.raises(ValueError, match="unknown slot"):
        P.validate(prof)


def test_approved_by_bad_dprose_rejected():
    prof = P.Profile(
        meta=_meta2(provenance={"generated_by": "hand-ported",
                                "approved_by": ("not-a-date",)}))
    with pytest.raises(ValueError, match="does not match"):
        P.validate(prof)


def test_carries_unknown_kind_rejected():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(artifacts=({"id": "a", "requiredness": "required",
                                  "carries": {"kind": "video", "ref": "x"}},)))
    with pytest.raises(ValueError, match="must be one of"):
        P.validate(prof)


# ===================== 5. conditional presence (row-local, RC4 bidirectional)

def test_conditional_node_requires_condition_ref():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a", requiredness="conditional"),)))
    with pytest.raises(ValueError, match="required when"):
        P.validate(prof)


def test_condition_ref_without_conditional_rejected():
    # RC4 bidirectional: condition_ref present => requiredness=conditional
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a", condition_ref="node:a"),)))
    with pytest.raises(ValueError, match="does not hold"):
        P.validate(prof)


def test_branch_edge_requires_condition_ref():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b")),
                      edges=(_edge("a", "b", "branch"),)))
    with pytest.raises(ValueError, match="required when"):
        P.validate(prof)


def test_condition_ref_on_sequential_edge_rejected():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b")),
                      edges=(_edge("a", "b", "sequential",
                                   condition_ref="node:b"),)))
    with pytest.raises(ValueError, match="does not hold"):
        P.validate(prof)


# ------------------------------------------------------------- L1 endpoints --

def test_l1_positive_endpoints_declared():
    P.validate(_full_v2_profile())            # all edges/artifacts resolve


def test_l1_negative_ghost_endpoint():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b")),
                      edges=(_edge("a", "b", "sequential"),
                             _edge("b", "ghost", "sequential"))))
    with pytest.raises(ValueError, match="L1"):
        P.validate(prof)


def test_l1_negative_ghost_artifact_node():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(
            nodes=(_node("a"),),
            artifacts=({"id": "x", "node": "ghost",
                        "requiredness": "required",
                        "carries": {"kind": "line", "ref": "ledger-lines"}},),
        ),
        grammar=_grammar2())
    with pytest.raises(ValueError, match="L1"):
        P.validate(prof)


def test_l1_negative_ghost_checks_node():
    # grammar.checks[].node is the L1.name pointer (roster:504) — build the
    # block immutably (GrammarBlock is frozen); a ghost target is red.
    g = P.GrammarBlock(
        version=1,
        checks=({"id": "x", "check": "test", "tool": "terminal",
                 "pattern": "x", "cite": "k2", "node": "ghost"},))
    prof = P.Profile(meta=_meta2(), grammar=g,
                     workflow=_wf2(nodes=(_node("a"),)))
    with pytest.raises(ValueError, match="L1"):
        P.validate(prof)


# ------------------------------------------------------- L2 forward is DAG --

def test_l2_negative_forward_cycle():
    # b<->c forward cycle; a is the entry; gate c gives the terminal exit so
    # L7 passes and L2 fires target-only (anti-interception).
    g = _grammar2()
    prof = P.Profile(
        meta=_meta2(), grammar=g,
        workflow=_wf2(
            nodes=(_node("a"), _node("b"),
                   _node("c", kind="gate", check_ref=("check:x",)),
                   _node("t")),
            edges=(_edge("a", "b", "sequential"),
                   _edge("b", "c", "sequential"),
                   _edge("c", "b", "sequential", on="pass"),
                   _edge("c", "t", "sequential", on="pass"))))
    with pytest.raises(ValueError, match="L2"):
        P.validate(prof)


def test_l2_positive_retry_rollback_are_backward():
    # the §8 retry/rollback arcs are backward — excluded from the DAG check
    P.validate(_full_v2_profile())


# ------------------------------------------------------ L3 fork/join pairing --

def _fork_join_wf(**edge_over):
    edges = (_edge("f", "b1", "parallel"), _edge("f", "b2", "parallel"),
             _edge("b1", "j", "sequential"), _edge("b2", "j", "sequential"),
             _edge("j", "end", "sequential"))
    return _wf2(nodes=(_node("start"), _node("f", kind="fork"),
                       _node("b1"), _node("b2"), _node("j", kind="join"),
                       _node("end")),
                edges=(_edge("start", "f", "sequential"),) + edges)


def test_l3_positive_fork_converges_to_one_join():
    prof = P.Profile(meta=_meta2(), workflow=_fork_join_wf())
    P.validate(prof)


def test_l3_negative_fork_one_out():
    wf = _wf2(nodes=(_node("f", kind="fork"), _node("j", kind="join")),
              edges=(_edge("f", "j", "sequential"),))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L3"):
        P.validate(prof)


def test_l3_negative_branches_different_joins():
    wf = _wf2(
        nodes=(_node("f", kind="fork"), _node("b1"), _node("b2"),
               _node("j1", kind="join"), _node("j2", kind="join")),
        edges=(_edge("f", "b1", "parallel"), _edge("f", "b2", "parallel"),
               _edge("b1", "j1", "sequential"),
               _edge("b2", "j2", "sequential")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L3"):
        P.validate(prof)


def test_l3_negative_parallel_outside_group():
    # a parallel marker with no fork group around it
    wf = _wf2(nodes=(_node("a"), _node("b"), _node("c")),
              edges=(_edge("a", "b", "sequential"),
                     _edge("a", "c", "parallel"),
                     _edge("b", "c", "sequential")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L3"):
        P.validate(prof)


# --------------------------------------------- L4 backward-edge constraints --

def test_l4_positive_gate_retry_rollback():
    P.validate(_full_v2_profile())            # §8 arcs are gate-sourced


def test_l4_negative_retry_from_non_gate():
    # b->a retry: source b is a task — no authority to declare a way back.
    # The retry is backward, so L7's entry/terminal still pass => L4 only.
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(
            nodes=(_node("a"), _node("b")),
            edges=(_edge("a", "b", "sequential"),
                   _edge("b", "a", "retry", max_attempts=2))))
    with pytest.raises(ValueError, match="L4"):
        P.validate(prof)


def test_l4_negative_rollback_to_gate():
    prof = P.Profile(
        meta=_meta2(), grammar=_grammar2(),
        workflow=_wf2(
            nodes=(_node("a"), _node("g1", kind="gate",
                                     check_ref=("check:x",)),
                   _node("g2", kind="gate", check_ref=("check:x",))),
            edges=(_edge("a", "g1", "sequential"),
                   _edge("g1", "g2", "sequential", on="pass"),
                   _edge("g2", "g1", "rollback", on="fail"))))
    with pytest.raises(ValueError, match="L4"):
        P.validate(prof)


# ------------------------------------------- L5 branch condition + defaults --

def test_l5_positive_one_default_per_group():
    wf = _wf2(
        nodes=(_node("a"), _node("b"), _node("c")),
        edges=(_edge("a", "b", "branch", condition_ref="node:b",
                     default=True),
               _edge("a", "c", "branch", condition_ref="node:c")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    P.validate(prof)


def test_l5_negative_two_defaults_one_group():
    wf = _wf2(
        nodes=(_node("a"), _node("b"), _node("c")),
        edges=(_edge("a", "b", "branch", condition_ref="node:b",
                     default=True),
               _edge("a", "c", "branch", condition_ref="node:c",
                     default=True)))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L5"):
        P.validate(prof)


# ----------------------------------------------------- L6 gate discipline ---

def test_l6_positive_gates_fully_marked():
    P.validate(_full_v2_profile())


def test_l6_negative_gate_without_check_ref():
    # gate with a legal pass out-edge but EMPTY check_ref (RC3) — the graph
    # is otherwise sound (no cycle: a->g->b), so L6 fires target-only.
    wf = _wf2(
        nodes=(_node("a"), _node("g", kind="gate"), _node("b")),
        edges=(_edge("a", "g", "sequential"),
               _edge("g", "b", "sequential", on="pass")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L6"):
        P.validate(prof)


def test_l6_negative_gate_no_out_edge():
    wf = _wf2(
        nodes=(_node("a"), _node("g", kind="gate",
                                 check_ref=("check:x",))),
        edges=(_edge("a", "g", "sequential"),))
    prof = P.Profile(meta=_meta2(), grammar=_grammar2(), workflow=wf)
    with pytest.raises(ValueError, match="L6"):
        P.validate(prof)


def test_l6_negative_on_on_non_gate():
    # RC2: a task out-edge must not borrow pass/fail
    wf = _wf2(
        nodes=(_node("a"), _node("b")),
        edges=(_edge("a", "b", "sequential", on="pass"),))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L6"):
        P.validate(prof)


def test_l6_negative_fail_edge_sequential_kind():
    # a fail edge (on=fail) must be retry|rollback|branch — sequential is red.
    # The edge is forward, so L4 does not intercept; L6 fires target-only.
    wf = _wf2(
        nodes=(_node("a"), _node("g", kind="gate",
                                 check_ref=("check:x",)), _node("b")),
        edges=(_edge("a", "g", "sequential"),
               _edge("g", "b", "sequential", on="fail")))
    prof = P.Profile(meta=_meta2(), grammar=_grammar2(), workflow=wf)
    with pytest.raises(ValueError, match="L6"):
        P.validate(prof)


# ------------------------------------------- L7 entry / reachability --------

def test_l7_positive_single_chain():
    prof = P.Profile(meta=_meta2(),
                     workflow=_wf2(nodes=(_node("a"), _node("b")),
                                   edges=(_edge("a", "b", "sequential"),)))
    P.validate(prof)


def test_l7_negative_two_entries():
    # two disconnected components => two entry nodes
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b"), _node("c"),
                             _node("d")),
                      edges=(_edge("a", "b", "sequential"),
                             _edge("c", "d", "sequential"))))
    with pytest.raises(ValueError, match="L7"):
        P.validate(prof)


def test_l7_negative_island_node():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b"), _node("island")),
                      edges=(_edge("a", "b", "sequential"),)))
    with pytest.raises(ValueError, match="L7"):
        P.validate(prof)


# ------------------------------------------------- L8 reference integrity ---

def test_l8_positive_all_refs_resolve():
    P.validate(_full_v2_profile())


def test_l8_negative_dangling_completion_ref():
    prof = _full_v2_profile()
    object.__setattr__(prof.workflow, "completion",
                       {"requires": ("check:nope",)})
    with pytest.raises(ValueError, match="L8"):
        P.validate(prof)


def test_l8_negative_dangling_quality_enforced_by():
    prof = _full_v2_profile()
    object.__setattr__(prof.workflow, "quality",
                       ({"id": "q", "statement": "s",
                         "enforced_by": "claim:nope"},))
    with pytest.raises(ValueError, match="L8"):
        P.validate(prof)


def test_l8_negative_dangling_done_when():
    wf = _wf2(nodes=(_node("a", done_when=("artifact:nope",)),), edges=())
    prof = P.Profile(meta=_meta2(), grammar=_grammar2(), workflow=wf)
    with pytest.raises(ValueError, match="L8"):
        P.validate(prof)


def test_l8_positive_event_carries_is_open_set():
    # carries kind=event -> ArtifactKind name (ID format), NO existence check
    wf = _wf2(
        nodes=(_node("a"),),
        artifacts=({"id": "rep", "node": "a", "requiredness": "optional",
                    "carries": {"kind": "event", "ref": "report"}},))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    P.validate(prof)


# --------------------------------------------- L9 declaration binary --------

def test_l9_negative_float_value():
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a"), _node("b")),
                      edges=(_edge("a", "b", "sequential",
                                   max_attempts=2.5),)))
    with pytest.raises(ValueError, match="L9"):
        P.validate(prof)


def test_l9_negative_weight_key():
    # the closed roster rejects a quantitative key — L9 declaration binary
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(nodes=(_node("a", weight=0.9),)))
    with pytest.raises(ValueError, match="L9"):
        P.validate(prof)


# ------------------------------------------- L10 out-edge shape law ---------

def test_l10_positive_skip_diamond():
    # §8 plan -> (setup?) -> implement is the legal diamond D(u,m,t)
    P.validate(_full_v2_profile())


def test_l10_negative_m_not_optional():
    wf = _wf2(
        nodes=(_node("u"), _node("m", requiredness="required"),
               _node("t")),
        edges=(_edge("u", "m", "sequential"), _edge("u", "t", "sequential"),
               _edge("m", "t", "sequential")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L10"):
        P.validate(prof)


def test_l10_negative_m_multi_out():
    wf = _wf2(
        nodes=(_node("u"), _node("m", requiredness="optional"),
               _node("t"), _node("t2")),
        edges=(_edge("u", "m", "sequential"), _edge("u", "t", "sequential"),
               _edge("m", "t", "sequential"),
               _edge("m", "t2", "sequential")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L10"):
        P.validate(prof)


def test_l10_negative_three_sequential_outs():
    wf = _wf2(
        nodes=(_node("u"), _node("a"), _node("b"), _node("c")),
        edges=(_edge("u", "a", "sequential"), _edge("u", "b", "sequential"),
               _edge("u", "c", "sequential")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L10"):
        P.validate(prof)


def test_l10_negative_mixed_sequential_branch():
    wf = _wf2(
        nodes=(_node("u"), _node("a"), _node("b")),
        edges=(_edge("u", "a", "sequential"),
               _edge("u", "b", "branch", condition_ref="node:a")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L10"):
        P.validate(prof)


# ------------------------------------- register() door integration ----------

def test_register_rejects_invalid_v2_before_storing(clean_table):
    before = set(P.PROFILES)
    bad = P.Profile(meta=_meta2(pid="k2-bad"),
                    workflow=_wf2(nodes=(_node("a", kind="weird"),)))
    with pytest.raises(ValueError):
        P.register(bad)
    assert set(P.PROFILES) == before          # nothing stored
    assert P.get("k2-bad") is None


def test_unregister_then_reregister_v2(clean_table):
    prof = _full_v2_profile(pid="k2-cycle")
    P.register(prof)
    assert P.get("k2-cycle") is prof
    P.unregister("k2-cycle")
    assert P.get("k2-cycle") is None