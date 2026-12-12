"""v0.0.11 knife K2 — the declaration laws: validate() v2 slots + the
registered-graph laws L1-L10 (Profile-Spec §3/§6.1; Roy 12/12 ruling).

12/12 全砍 rewritten:
  * the registration/freeze machinery is CUT — there is NO PROFILES table,
    NO register/get/unregister door; validate() is the ONE door and the
    leaf carries NO built-in profiles (superpowers/hermes-kanban left with
    the cut);
  * identity/grammar/conformance/gating blocks are CUT — the Profile
    carries meta + workflow ONLY;
  * the grammar observation families (check/claim/path/line/script) are
    CUT: every ref of those kinds is UNRESOLVABLE at L8 (red at the law,
    recorded in _law_l8_ref_integrity). Consequence, pinned below: a GATE
    node is undeclarable (L6 requires >=1 check_ref; check_ref's only
    domain kind is check:; L8 reds check: refs) — the §8 gate arcs are
    gone with the identity plane;
  * the value domains stay argus/profiles/domains.py:FIELD_DOMAINS — the
    single source (the loader/validate build NO second table).

Registration hygiene: N/A — no table exists to tear down.
"""
import pytest

from argus import profiles as P
from argus.profiles import domains as D

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]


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


def _full_v2_profile(pid="k2-probe"):
    """The maximal LEGAL v2 profile post-全砍 — meta + workflow ONLY, task
    nodes, a skip diamond (setup optional), sequential edges, event-carries
    artifacts (the open observation-side kind), quality rows, roles,
    completion. NO gate node (undeclarable: L6 needs check_ref; every
    check: ref is unresolvable at L8 — recorded). Passes L1-L10."""
    meta = _meta2(
        pid=pid,
        description="Task-driven development: design -> plan -> setup -> "
                    "implement -> finish.",
        purpose="把 agent 開發過程變成可審計的工程流程",
        applicability=("多步驟軟體開發",),
        groups=("bootstrap", "meta"),
        reserved_groups=("deliverables",),
        provenance={"generated_by": "hand-ported",
                    "approved_by": ("2026-12-12: K2 全砍裁決",)},
    )
    wf = _wf2(
        nodes=(
            _node("design", purpose="拿出可被否決的形態"),
            _node("plan", purpose="切成可執行的刀"),
            _node("setup", requiredness="optional"),
            _node("implement", done_when=("artifact:ledger",)),
            _node("finish", done_when=("artifact:blade-commit",)),
        ),
        edges=(
            _edge("design", "plan", "sequential"),
            _edge("plan", "setup", "sequential"),
            _edge("plan", "implement", "sequential"),
            _edge("setup", "implement", "sequential"),
            _edge("implement", "finish", "sequential"),
        ),
        artifacts=(
            {"id": "ledger", "node": "implement",
             "requiredness": "required",
             "carries": {"kind": "event", "ref": "task-complete"}},
            {"id": "blade-commit", "node": "finish",
             "requiredness": "required",
             "carries": {"kind": "event", "ref": "commit-created"}},
            {"id": "run-report", "node": "finish", "requiredness": "optional",
             "carries": {"kind": "event", "ref": "report"}},
        ),
        quality=(
            {"id": "gold-law", "statement": "gold 絕不規則自輸出"},
            {"id": "rerun-law", "statement": "每刀 committed-state 復跑"},
        ),
        roles=(
            {"role": "implementer",
             "tools": ("terminal", "patch", "write_file")},
            {"role": "reviewer", "tools": ("read_file",)},
        ),
        completion={"requires": ("artifact:ledger", "artifact:blade-commit")},
    )
    return P.Profile(meta=meta, workflow=wf)


# ============================== 1. positive: the whole v2 ===

def test_full_v2_profile_validates():
    P.validate(_full_v2_profile())            # no raise — every slot legal


def test_the_profiles_leaf_exposes_no_registration_surface():
    # 12/12 全砍: the registration/freeze machinery is GONE — no PROFILES
    # table, no register/get/unregister. validate() is the one door.
    for attr in ("PROFILES", "register", "get", "unregister",
                 "GrammarBlock", "IdentityBlock", "ConformanceBlock",
                 "GatingBlock"):
        assert not hasattr(P, attr), attr


def test_builtin_profile_modules_are_cut():
    # superpowers + hermes_kanban left with the 全砍: the profiles leaf
    # carries ONLY the declaration vocabulary (__init__ + domains).
    names = sorted(p.name for p in (ROOT / "argus" / "profiles").iterdir()
                   if p.suffix == ".py")
    assert names == ["__init__.py", "domains.py"]


def test_profile_carries_meta_and_workflow_only():
    prof = _full_v2_profile()
    assert not hasattr(prof, "grammar")
    assert not hasattr(prof, "identity")
    assert not hasattr(prof, "conformance")
    assert not hasattr(prof, "gating")


def test_v1_workflow_slots_still_legal_at_version_one():
    # the v1 shape: version=1 + v1 slots present is NOT mixed-write red
    prof = P.Profile(meta=P.MetaBlock(version=1, id="v1-legacy"),
                     workflow=P.WorkflowBlock(
                         version=1,
                         phases={"plan": "p"}, phase_order=("plan",)))
    P.validate(prof)


# ======================= 3. v1-forbidden-in-v2 (mixed=red) ==

@pytest.mark.parametrize("slot,value", [
    ("phases", {"plan": "p"}),
    ("phase_order", ("plan",)),
    ("skill_steps", {"s": {}}),
    ("evidence_classes", ("artifact",)),
])
def test_v1_workflow_slots_forbidden_in_v2(slot, value):
    prof = P.Profile(
        meta=_meta2(),
        workflow=P.WorkflowBlock(version=2, nodes=(_node("a"),), **{slot: value}))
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
    with pytest.raises(ValueError, match="unknown"):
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
                        "carries": {"kind": "event", "ref": "report"}},),
        ))
    with pytest.raises(ValueError, match="L1"):
        P.validate(prof)


# ------------------------------------------------------- L2 forward is DAG --

def test_l2_negative_forward_cycle():
    # b<->c forward cycle; a is the entry; c->t gives the terminal exit so
    # L7 passes and L2 fires target-only (anti-interception).
    prof = P.Profile(
        meta=_meta2(),
        workflow=_wf2(
            nodes=(_node("a"), _node("b"), _node("c"), _node("t")),
            edges=(_edge("a", "b", "sequential"),
                   _edge("b", "c", "sequential"),
                   _edge("c", "b", "sequential"),
                   _edge("c", "t", "sequential"))))
    with pytest.raises(ValueError, match="L2"):
        P.validate(prof)


# -------------------------------------- L3 fork/join pairing --

def _fork_join_wf():
    return _wf2(nodes=(_node("start"), _node("f", kind="fork"),
                       _node("b1"), _node("b2"), _node("j", kind="join"),
                       _node("end")),
                edges=(_edge("start", "f", "sequential"),
                       _edge("f", "b1", "parallel"),
                       _edge("f", "b2", "parallel"),
                       _edge("b1", "j", "sequential"),
                       _edge("b2", "j", "sequential"),
                       _edge("j", "end", "sequential")))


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
# 12/12 全砍: gates are UNDECLARABLE (L6 needs >=1 check_ref; check_ref's
# only domain kind is check:; L8 reds every check: ref — the grammar rows
# are gone). The negative discipline still fires target-only below; the
# positive gate battery left with the identity plane.

def test_l6_negative_gate_without_check_ref():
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
    prof = P.Profile(meta=_meta2(), workflow=wf)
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
    wf = _wf2(
        nodes=(_node("a"), _node("g", kind="gate",
                                 check_ref=("check:x",)), _node("b")),
        edges=(_edge("a", "g", "sequential"),
               _edge("g", "b", "sequential", on="fail")))
    prof = P.Profile(meta=_meta2(), workflow=wf)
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
                       {"requires": ("artifact:nope",)})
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
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L8"):
        P.validate(prof)


def test_l8_negative_grammar_family_refs_are_red():
    # 12/12 全砍 recorded law: the grammar observation families
    # (check/claim/path/line/script) have NO id-carrying rows left — a
    # check: ref passes the domain (check ∈ DONE_WHEN_TARGETS) but is
    # UNRESOLVABLE at L8. Red at the law.
    wf = _wf2(nodes=(_node("a", done_when=("check:nope",)),), edges=())
    prof = P.Profile(meta=_meta2(), workflow=wf)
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
    # plan -> (setup?) -> implement is the legal diamond D(u,m,t)
    wf = _wf2(nodes=(_node("u"), _node("m", requiredness="optional"),
                      _node("t")),
              edges=(_edge("u", "m", "sequential"),
                     _edge("u", "t", "sequential"),
                     _edge("m", "t", "sequential")))
    P.validate(P.Profile(meta=_meta2(), workflow=wf))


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
