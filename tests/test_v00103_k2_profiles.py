"""v0.0.10.3 knife K2 — the declaration laws: validate() v2 slots + the
registered-graph laws L1-L10 (Profile-Spec §3/§6.1; Roy 12/12 ruling).

12/12 full-cut rewritten:
  * the registration/freeze machinery is CUT — there is NO PROFILES table,
    NO register/get/unregister door; validate() is the ONE door and the
    leaf carries NO built-in profiles (superpowers/hermes-kanban left with
    the cut);
  * identity/grammar/conformance/gating blocks are CUT — the Profile
    carries meta + workflow ONLY;
  * the grammar observation families: the check family is RESTORED
    minimally (Roy ruling, after the cut) — workflow.checks rows are the
    id carriers, so a GATE node IS declarable (L6 needs >=1 check_ref;
    L8 resolves check: against the checks rows). The remaining families
    (claim/path/line/script) stay CUT: every ref of those kinds is
    UNRESOLVABLE at L8 (red at the law, recorded in
    _law_l8_ref_integrity);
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
    """The maximal LEGAL v2 profile post-full-cut — meta + workflow ONLY, task
    nodes, a skip diamond (setup optional), sequential edges, event-carries
    artifacts (the open observation-side kind), quality rows, roles,
    completion. Task-only on purpose: the gate battery lives in its own
    section below (gates ARE declarable since the check-family restore —
    Roy ruling). Passes L1-L10."""
    meta = _meta2(
        pid=pid,
        description="Task-driven development: design -> plan -> setup -> "
                    "implement -> finish.",
        purpose="turn the agent development process into an auditable engineering workflow",
        applicability=("multi-step software development",),
        groups=("bootstrap", "meta"),
        reserved_groups=("deliverables",),
        provenance={"generated_by": "hand-ported",
                    "approved_by": ("2026-12-12: K2 full-cut ruling",)},
    )
    wf = _wf2(
        nodes=(
            _node("design", purpose="produce a form that can be vetoed"),
            _node("plan", purpose="cut into an executable knife"),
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
            {"id": "gold-law", "statement": "gold never self-outputs rules"},
            {"id": "rerun-law", "statement": "every knife re-runs on committed-state"},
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
    # 12/12 full-cut: the registration/freeze machinery is GONE — no PROFILES
    # table, no register/get/unregister. validate() is the one door.
    for attr in ("PROFILES", "register", "get", "unregister",
                 "GrammarBlock", "IdentityBlock", "ConformanceBlock",
                 "GatingBlock"):
        assert not hasattr(P, attr), attr


def test_builtin_profile_modules_are_cut():
    # superpowers + hermes_kanban left with the full-cut: the profiles leaf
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
    # NOTE: skill_steps and evidence_classes have been REMOVED entirely (Roy 12/17:
    # client agent actively reports progress, so observation-related fields are unnecessary).
])
def test_v1_workflow_slots_forbidden_in_v2(slot, value):
    prof = P.Profile(
        meta=_meta2(),
        workflow=P.WorkflowBlock(version=2, nodes=(_node("a"),), **{slot: value}))
    with pytest.raises(ValueError, match="FORBIDDEN in a v2 workflow"):
        P.validate(prof)


def test_v1_meta_labels_forbidden_in_v2():
    prof = P.Profile(meta=_meta2(labels={"zh": "probe"}))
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


# --------------------------------------------- L6 gate discipline ---
# check family minimally restored (Roy ruling, post-full-cut): gates ARE declarable — L6's
# check_ref resolves against the workflow.checks rows at L8. The
# negative discipline still fires target-only below; the POSITIVE gate
# battery (gate + rollback rework) is restored in its own section.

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


# ---------------- check family minimally restored (Roy ruling, post-full-cut) ----------------
# the check family returns as declared rows: workflow.checks is the id
# carrier — L8's check: resolves to it, so L6's gate check_ref has a
# resolution target and gates become declarable.
# The rework structure (verify gate + rollback edge) walks the door once.

def test_checks_slot_presence_projection():
    # the checks row mirrors the quality row: id + statement required,
    # closed roster (unknown keys red — L9 declaration binary),
    # statement ≤300.
    P.validate(P.Profile(meta=_meta2(),
                         workflow=_wf2(checks=({"id": "c1",
                                               "statement": "green gate passes"},))))
    prof = P.Profile(meta=_meta2(),
                     workflow=_wf2(checks=({"statement": "green gate passes"},)))
    with pytest.raises(ValueError, match="missing required field"):
        P.validate(prof)
    prof = P.Profile(meta=_meta2(),
                     workflow=_wf2(checks=({"id": "c1"},)))
    with pytest.raises(ValueError, match="missing required field"):
        P.validate(prof)
    prof = P.Profile(meta=_meta2(),
                     workflow=_wf2(checks=({"id": "c1", "statement": "s",
                                            "bogus": "x"},)))
    with pytest.raises(ValueError, match="unknown slot name"):
        P.validate(prof)
    prof = P.Profile(meta=_meta2(),
                     workflow=_wf2(checks=({"id": "c1",
                                            "statement": "s" * 301},)))
    with pytest.raises(ValueError, match="at most 300"):
        P.validate(prof)


def test_l8_positive_check_ref_resolves_against_a_declared_row():
    # L8 positive: check: resolves to the workflow.checks rows (the family is back).
    wf = _wf2(nodes=(_node("a", done_when=("check:ok",)),),
              checks=({"id": "ok", "statement": "s"},))
    P.validate(P.Profile(meta=_meta2(), workflow=wf))


def test_l8_positive_carries_check_resolves_against_a_declared_row():
    # carries kind=check resolves to the checks rows (the check family is the id carrier).
    wf = _wf2(artifacts=({"id": "a1", "requiredness": "required",
                          "carries": {"kind": "check", "ref": "ok"}},),
              checks=({"id": "ok", "statement": "s"},))
    P.validate(P.Profile(meta=_meta2(), workflow=wf))


def test_l6_positive_gate_with_check_ref_is_declarable():
    # L6 positive (the restored battery): a gate with a resolvable
    # check_ref + an on=pass out-edge passes the door (this ends the
    # post-full-cut state where gates could not be declared).
    wf = _wf2(nodes=(_node("a"),
                     _node("g", kind="gate", check_ref=("check:green",)),
                     _node("b")),
              edges=(_edge("a", "g", "sequential"),
                     _edge("g", "b", "sequential", on="pass")),
              checks=({"id": "green", "statement": "green gate passes"},))
    P.validate(P.Profile(meta=_meta2(), workflow=wf))


def test_rework_profile_verify_gate_with_rollback_validates():
    # rework structure end-to-end (Roy ruling): verify gate (check_ref
    # resolves) + on=pass forward edge + on=fail rollback edge — L4
    # (source is a gate, target is not a gate, target has a forward path
    # back to the source) / L6 / L8 all pass.
    wf = _wf2(nodes=(_node("design"), _node("implement"),
                     _node("verify", kind="gate",
                           check_ref=("check:verify-green",)),
                     _node("complete")),
              edges=(_edge("design", "implement", "sequential"),
                     _edge("implement", "verify", "sequential"),
                     _edge("verify", "complete", "sequential", on="pass"),
                     _edge("verify", "implement", "rollback", on="fail")),
              checks=({"id": "verify-green",
                       "statement": "only a green gate counts as done"},))
    P.validate(P.Profile(meta=_meta2(), workflow=wf))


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


def test_l8_negative_check_ref_without_a_row_is_red():
    # the existence law post check-family minimal restore: check: ref
    # resolves to the workflow.checks rows — when the row is absent it
    # is still red (L8 existence law; pre-full-cut it was "family cut"
    # red, now it is "row absent" red).
    wf = _wf2(nodes=(_node("a", done_when=("check:nope",)),), edges=())
    prof = P.Profile(meta=_meta2(), workflow=wf)
    with pytest.raises(ValueError, match="L8"):
        P.validate(prof)


def test_l8_negative_other_grammar_families_stay_cut():
    # full-cut maintained: the claim/path/line/script families have no
    # id-carrier rows — such refs of carries are red at L8 (families
    # other than check are not restored).
    for kind in ("claim", "path", "line", "script"):
        wf = _wf2(artifacts=({"id": "a1", "requiredness": "required",
                              "carries": {"kind": kind, "ref": "x"}},))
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


# ------------------------ v0.0.13 project meta slot (Task 1) ------------------
# The run-grouping label: optional prose (≤120, NO pattern — names like
# "my-project_v2" are legal, plan Review Focus). Absent == ungrouped ==
# None (the absence law); empty string is red like every other prose slot
# (§2 empty-forbidden — the only legal "not declared" writing is key absence).

def test_project_field_is_optional():
    """A profile without a project field is valid — project = None."""
    prof = P.Profile(meta=_meta2())
    P.validate(prof)
    assert prof.meta.project is None


def test_project_field_accepts_string():
    """A profile declaring project = "argus" validates and carries it."""
    prof = P.Profile(meta=_meta2(project="argus"))
    P.validate(prof)
    assert prof.meta.project == "argus"


def test_project_allows_special_characters():
    """"my-project_v2" is legal — the prose slot carries no pattern
    (Review Focus: no validation beyond the schema format/max_len)."""
    prof = P.Profile(meta=_meta2(project="my-project_v2"))
    P.validate(prof)
    assert prof.meta.project == "my-project_v2"


def test_empty_project_rejected():
    """Empty string is red (V2.empty, §2 empty-forbidden) — same law as every other
    prose slot; the legal unspecified writing is key absence."""
    prof = P.Profile(meta=_meta2(project=""))
    with pytest.raises(ValueError, match="non-empty"):
        P.validate(prof)


def test_project_over_120_rejected():
    """The FIELD_DOMAINS prose max_len=120 bound."""
    prof = P.Profile(meta=_meta2(project="x" * 121))
    with pytest.raises(ValueError, match="at most 120"):
        P.validate(prof)
