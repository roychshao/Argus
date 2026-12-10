"""v0.0.10.2 honesty blade (plan 2026-12-10-v00102-honesty.md).

Three sites where the pipeline currently FABRIFICATES a positive answer
where the evidence is silent. TDD: each leg is RED on the pre-blade tree.

  T-H1  unmapped clean end_reason -> unknown (was silently "done")
  T-H2  goal-less delegate stage -> stays kind="other" (was fabricated
        "plan_task", which joined the task plane)
  T-U1  honest-unknown census counts (dashboard), pure function
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from argus.runtimes.hermes import _session_status            # noqa: E402
from argus.trace import Run, Stage, Worker                    # noqa: E402
from argus.adapters.superpowers import _reclassify_delegate  # noqa: E402


# ------------------------------------------------------------------ T-H1
def _an(n_rows=1, pending=()):
    return {"rows": [{"role": "assistant"}] * n_rows, "pending": list(pending),
            "first_user": [], "last_assistant": "", "delegates": [], "tools": [],
            "tools_total": 0}


def test_unmapped_clean_close_is_unknown_not_done():
    # an end_reason wording the verified map has never seen: the blade's
    # honesty law = we do not KNOW this ended well, so we say unknown.
    assert _session_status({"end_reason": "mystery_close"}, _an()) == "unknown"


def test_mapped_close_still_done():
    assert _session_status({"end_reason": "cli_close"}, _an()) == "done"
    assert _session_status({"end_reason": "agent_close"}, _an()) == "done"


def test_fail_markers_and_pending_keep_law():
    assert _session_status({"end_reason": "interrupted"}, _an()) == "failed"
    assert _session_status({"end_reason": "cli_close"}, _an(pending=["x"])) == "unknown"
    assert _session_status({}, _an()) == "running"          # never ended
    assert _session_status({"end_reason": "cli_close"}, _an(n_rows=0)) == "unknown"


# ------------------------------------------------------------------ T-H2
def _delegate_stage(worker=None):
    return Stage(name="", kind="other", worker=worker or Worker())


def test_goalless_delegate_is_not_fabricated_into_a_task():
    st = _reclassify_delegate(_delegate_stage(), children={})
    assert st.kind == "other"          # was "plan_task" (fabrication)
    assert st.name == ""


def test_goal_present_delegates_keep_their_two_way_split():
    w = Worker(session_id="c1", goal="Fix the retry wiring until tests pass")
    st = _reclassify_delegate(_delegate_stage(w), children={})
    assert st.kind == "plan_task"
    assert st.name.startswith("Fix the retry")
    w2 = Worker(session_id="c2", goal="Look over PR 58, needs review verdict")
    assert _reclassify_delegate(_delegate_stage(w2), children={}).kind == "review"


def test_child_title_fallback_still_names_the_stage():
    import types
    w = Worker(session_id="c3")                        # no goal on the record
    children = {"c3": types.SimpleNamespace(title="Draft the migration guide")}
    st = _reclassify_delegate(_delegate_stage(w), children=children)
    assert st.kind == "plan_task"           # 'draft' is production work
    assert st.name.startswith("Draft the")


# ------------------------------------------------------------------ T-U1
def _runs():
    return [
        Run(session_id="a", methodology="superpowers",
            stages=[Stage(name="t1", kind="plan_task", status="done"),
                    Stage(name="t2", kind="plan_task", status="unknown"),
                    Stage(name="", kind="other")]),                    # goal-less
        Run(session_id="b", methodology="unrecognized", stages=[]),
    ]


def test_census_counts_honest_unknowns():
    from dashboard.plugin_api import census_from_runs
    c = census_from_runs(_runs())
    assert c == {"stages_unknown": 2,          # a/t2 + the goal-less delegate
                 "delegates_goalless": 1,      # a's kind-other empty stage
                 "runs_unrecognized": 1,       # b
                 "runs_total": 2}
    # dimensions overlap by design: a goal-less delegate is unknown AND
    # goalless; the census counts per VERDICT CLASS, not partitioned sets.


# ------------------------------------------------------------------ T-H3
# (Knife-2, owner「a」12/10 — appended; see plan LEDGER)
def test_skeleton_fingerprint_failure_is_visible_not_silent():
    # the fail-open stays non-crashing (the host contract), but it must
    # LOUDLY warn — silent fingerprint loss masquerades as a legitimately
    # unrecognized run.
    import warnings
    import collector.skeleton as sk
    import argus.backend.runtimes_registry as reg
    real = reg.fingerprints
    try:
        def boom():
            raise RuntimeError("registry exploded")
        reg.fingerprints = boom
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            assert sk.extract_fingerprint_markers("anything superpowers:x") == []
        msgs = [str(x.message) for x in w]
        assert any("fingerprint" in m.lower() for m in msgs), msgs
    finally:
        reg.fingerprints = real


def test_skeleton_fingerprint_normal_path_unregressed():
    # the warn-fix must not change the happy path: markers still survive
    # skeletonization through the registry (data-driven, no literals).
    from collector.skeleton import extract_fingerprint_markers
    hits = extract_fingerprint_markers('x superpowers:writing-plans y')
    assert any("writing-plans" in h for h in hits), hits
