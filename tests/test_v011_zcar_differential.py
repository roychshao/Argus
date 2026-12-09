"""v0.0.11 Z-CAR-IMPL (B1) — owner requirement R1: the machine proof.

ONLY the two skill-view collector write points changed
(collector/mapper.py _post_tool_call, argus/backend/normalizers/hermes.py
role_tool branch); EVERY other event's byte behaviour is unchanged. This
file proves it mechanically, both arms, including the raw twins:

  * differential leg — the SAME multiset of NON-skill_view payloads runs
    through the pre-B1 writer expression (re-derived from base 32e8973)
    and the new mapper; every face matches, and the full events
    (ids/timestamps scrubbed positionally) are byte-equal.
  * rule-off equivalence — emptying FULL_TEXT_CARRIER_TOOLS reproduces
    the old writer exactly (the register is the ONLY delta).
  * predicate closure — the name test is closed-set EQUALITY against
    the single argus/skill_def.SKILL_VIEW literal (ARTIFACT_TOOLS
    precedent: a tool-kind data-fidelity rule, not a methodology
    branch); lookalike names keep the 400-cap face.
  * AT-3 category pin — non-skill_view >400 results still excerpt to
    400 (_norm + slice), both arms.
  * AT-3b — the skeleton tier strips skill_view full text (the tier
    cost law holds; the amendment never bypasses apply_tier).
  * arm identity — mapper._excerpt IS normalizer._excerpt and both
    TOOL_RESULT_CAPs are still 400 (probe LEG 6).
"""
import json

import pytest
from fastapi.testclient import TestClient

import argus.skill_def as skill_def
import collector.mapper as cm
from argus.backend.normalizers import hermes as nh
from argus.backend.app import create_app
from argus.backend.importer import import_home
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from collector.config import CollectorConfig
from collector.mapper import CollectorMapper

import conftest  # real-format home helpers (tests/conftest.py)

# ------------------------------------------------------------------ corpora

NASTY = (
    "  lead-in spaces\n\ttabs\t\tand   double  spaces\n\n\n"
    + "word " * 150                       # crosses the 400 cap
    + "trailing   \n  \n"
)
NORMED = " ".join(NASTY.split())[:400]    # the OLD writer face, re-derived
LONG = "Z" * 3646                        # plain long text, > cap, no whitespace


def _old_face(result):
    """The PRE-B1 writer expression, verbatim from collector/mapper.py
    :242-246 at base 32e8973: `_excerpt(result, TOOL_RESULT_CAP) if result
    else None`."""
    return cm._excerpt(result, cm.TOOL_RESULT_CAP) if result else None


def _scrub(events):
    """Neutralise the two per-mint volatile fields (event_id / raw_ref
    tail, occurred_at) POSITIONALLY so two runs over the same kwargs
    compare as pure bytes."""
    out = []
    for i, e in enumerate(events):
        e = json.loads(json.dumps(e))
        e["event_id"] = f"<id-{i}>"
        e["occurred_at"] = "<ts>"
        tail = e["source"]["raw_ref"].rsplit("/", 1)[-1]
        e["source"]["raw_ref"] = e["source"]["raw_ref"].replace(tail, f"<id-{i}>")
        out.append(e)
    return json.dumps(out, sort_keys=True, ensure_ascii=False)


NON_SKILL_RESULTS = [
    ("terminal", NASTY),
    ("terminal", LONG),
    ("read_file", "  a\tb  \n" + "c" * 900),
    ("write_file", NASTY),
    ("search_files", ""),                       # falsy: key omitted (iron law 2)
    ("delegate_task", None),                    # no result row at all
    ("execute_code", NORMED[:200]),
    ("web_search", "result with\nnewlines\n" * 40),
    ("skill_viewer", NASTY),                    # lookalike names: OLD path
    ("Skill_View", NASTY),
    ("skill_view ", NASTY),
]


def drive(mapper, sid="diff-live"):
    """One session over the whole hook face; no exact `skill_view` name
    anywhere (the lookalikes pin the closed-set equality)."""
    evs = list(mapper.map_hook("on_session_start", session_id=sid, model="m"))
    for i, (name, result) in enumerate(NON_SKILL_RESULTS):
        evs += mapper.map_hook("pre_tool_call", session_id=sid,
                               tool_name=name, args={"x": i},
                               tool_call_id=f"{sid}-c{i}")
        kw = {"session_id": sid, "tool_name": name, "status": "ok",
              "duration_ms": i, "tool_call_id": f"{sid}-c{i}"}
        if result is not None:
            kw["result"] = result
        evs += mapper.map_hook("post_tool_call", **kw)
    evs += mapper.map_hook("post_llm_call", session_id=sid,
                           user_message="go  on\n now",
                           assistant_response="done")
    evs += mapper.map_hook("subagent_start", parent_session_id=sid,
                           child_session_id=f"{sid}-kid", child_goal=NASTY)
    evs += mapper.map_hook("subagent_stop", parent_session_id=sid,
                           child_session_id=f"{sid}-kid",
                           child_status="completed")
    evs += mapper.map_hook("on_session_end", session_id=sid, completed=True)
    return evs


def _ruleoff_mapper_events(sid):
    """The NEW code with the register emptied == the OLD code (the tool-
    kind register is the ONLY behavioural delta)."""
    real = cm.is_full_text_carrier
    cm.is_full_text_carrier = lambda name: False
    try:
        return drive(CollectorMapper(), sid=sid)
    finally:
        cm.is_full_text_carrier = real


# ------------------------------------------------------------- mapper face

def test_r1_live_mapper_differential_non_skill_events_byte_identical():
    new = drive(CollectorMapper())
    results = [e for e in new if e["kind"] == "tool_result"]
    assert len(results) == len(NON_SKILL_RESULTS)   # a row per post_tool_call
    for ev, (_, result) in zip(results, NON_SKILL_RESULTS):
        assert ev["payload"].get("text_excerpt") == _old_face(result)
    # whole-batch byte comparison against the rule-off run:
    assert _scrub(new) == _scrub(_ruleoff_mapper_events("diff-live"))


def test_r1_rule_off_parity_is_the_old_writer(monkeypatch):
    """Register-off (closed set emptied) reproduces the old mapper face for
    a REAL skill_view row too — the delta is exactly the register
    membership, nothing else (patched at the single fact source)."""
    monkeypatch.setattr(skill_def, "FULL_TEXT_CARRIER_TOOLS", frozenset())
    evs = CollectorMapper().map_hook(
        "post_tool_call", session_id="r1-off", tool_name="skill_view",
        result=NASTY, status="ok")
    assert evs[0]["payload"]["text_excerpt"] == _old_face(NASTY)


# ---------------------------------------------------------------- door face

def test_r1_live_door_raw_twins_byte_identical(tmp_path):
    """Non-skill_view raw twins the door persists are byte-equal
    old-vs-new (twin == received event, ingest.py:253-256; asserted from
    the store, not just the wire)."""
    store = Store(tmp_path / "diff.db")
    client = TestClient(create_app(store, EventBus()))
    a = drive(CollectorMapper(), sid="door-new")
    b = _ruleoff_mapper_events("door-old")
    assert client.post("/ingest", json={"events": a,
                                        "origin": "live"}).status_code == 200
    assert client.post("/ingest", json={"events": b,
                                        "origin": "live"}).status_code == 200
    twins = {r["raw_id"]: r["payload"] for r in store.iter_raw()}
    faces = {}
    for raw_id, ev in twins.items():
        if ev.get("kind") == "tool_result":
            faces.setdefault(ev["trace"]["run_id"], []).append(
                (ev["seq"], ev["payload"].get("text_excerpt")))
    expect = [_old_face(r) for _, r in NON_SKILL_RESULTS]
    for run in ("door-new", "door-old"):
        got = sorted(faces[run])
        assert [f for _, f in got] == expect


# ----------------------------------------------------------- history arm

def _hist_sessions(sid):
    """Explicit ts on every row — the conftest builder's ts=None on
    result rows is a BUILDER artifact (OBS-Z1), not a pipeline law; the
    legs here stay honest by pinning timestamps (owner R3)."""
    return [{
        "id": sid, "started_at": 1_700_000_000.0,
        "end_reason": "cli_close", "ended_at": 1_700_000_200.0, "model": "m",
        "messages": [
            {"user": "mix", "ts": 1_700_000_010.0},
            {"assistant": "", "ts": 1_700_000_020.0, "calls": [
                conftest.call("terminal", arguments={"command": "pytest"},
                              id=f"{sid}-t1"),
                conftest.call("read_file", arguments={"path": "a.py"},
                              id=f"{sid}-t2"),
                conftest.call("skill_viewer", arguments={"name": "lookalike"},
                              id=f"{sid}-t3"),
            ]},
            {"role": "tool", "content": NASTY, "tool_name": "terminal",
             "tool_call_id": f"{sid}-t1", "ts": 1_700_000_030.0},
            {"role": "tool", "content": LONG, "tool_name": "read_file",
             "tool_call_id": f"{sid}-t2", "ts": 1_700_000_040.0},
            {"role": "tool", "content": NASTY, "tool_name": "skill_viewer",
             "tool_call_id": f"{sid}-t3", "ts": 1_700_000_050.0},
        ],
    }]


def test_r1_history_importer_differential_non_skill_rows(tmp_path, monkeypatch):
    """Non-skill_view source rows: importer canonical faces and raw twin
    payloads are byte-identical rule-on vs rule-off."""
    store_a = Store(tmp_path / "a.db")
    import_home(store_a, conftest.make_real_format_home(
        tmp_path / "home_a", _hist_sessions("hista")), dataset_id="hist-a")
    monkeypatch.setattr(skill_def, "FULL_TEXT_CARRIER_TOOLS", frozenset())
    store_b = Store(tmp_path / "b.db")
    import_home(store_b, conftest.make_real_format_home(
        tmp_path / "home_b", _hist_sessions("histb")), dataset_id="hist-b")

    def shape(store, run):
        evs = store.canonical_by_run(run)
        return ([{k: v for k, v in e.items()
                  if k not in ("event_id", "source")} for e in evs],
                sorted(json.dumps(r["payload"], sort_keys=True,
                                  ensure_ascii=False) for r in store.iter_raw()))

    sa, ra = shape(store_a, "hista")
    sb, rb = shape(store_b, "histb")
    # seq numbers are per-run, run ids differ — normalise the two spots:
    strip = lambda evts: [{k: v for k, v in e.items() if k != "trace"}
                          for e in evts]
    assert strip(sa) == strip(sb)
    # tool_result faces: OLD 400+_norm on both runs (skill rows absent here)
    fa = [e["payload"].get("text_excerpt") for e in sa if e["kind"] == "tool_result"]
    fb = [e["payload"].get("text_excerpt") for e in sb if e["kind"] == "tool_result"]
    assert fa == fb == [_old_face(NASTY), _old_face(LONG), _old_face(NASTY)]
    # raw twins = verbatim native rows — the B1 write point moved nothing:
    norm = lambda rows: [json.loads(x).get("content") for x in rows
                         if isinstance(json.loads(x), dict)
                         and "content" in json.loads(x)]
    assert sorted(norm(ra)) == sorted(norm(rb)) != []


# ------------------------------------------------------------- predicate

@pytest.mark.parametrize("name,expected", [
    ("skill_view", True),
    ("skill_viewer", False),
    ("skill_view ", False),
    ("Skill_View", False),
    (" SKILL_view", False),
    ("terminal", False),
    (None, False),
    ("", False),
])
def test_r1_predicate_is_closed_set_equality(name, expected):
    assert skill_def.is_full_text_carrier(name) is expected
    assert skill_def.FULL_TEXT_CARRIER_TOOLS == frozenset({skill_def.SKILL_VIEW})


def test_r1_lookalikes_keep_the_old_face():
    for name in ("skill_viewer", "Skill_View", "skill_view "):
        evs = CollectorMapper().map_hook(
            "post_tool_call", session_id="lk", tool_name=name,
            result=NASTY, status="ok")
        assert evs[0]["payload"]["text_excerpt"] == _old_face(NASTY)
        assert len(evs[0]["payload"]["text_excerpt"]) == 400


# ------------------------------------------------------- AT-3 / AT-3b caps

def test_at3_non_skill_long_results_still_400_live():
    evs = CollectorMapper().map_hook(
        "post_tool_call", session_id="a3", tool_name="terminal",
        result=LONG, status="ok")
    assert evs[0]["payload"]["text_excerpt"] == LONG[:400]


def test_at3_non_skill_long_results_still_400_history(tmp_path):
    store = Store(tmp_path / "a3.db")
    sessions = [{
        "id": "a3-run", "started_at": 1_700_000_000.0, "end_reason": None,
        "ended_at": None, "model": "m",
        "messages": [
            {"assistant": "", "ts": 1_700_000_020.0, "calls": [
                conftest.call("terminal", arguments={"command": "ls"},
                              id="a3-t1")]},
            {"role": "tool", "content": NASTY, "tool_name": "terminal",
             "tool_call_id": "a3-t1", "ts": 1_700_000_030.0},
        ],
    }]
    import_home(store, conftest.make_real_format_home(tmp_path / "h", sessions),
                dataset_id="dset-a3")
    tr = [e for e in store.canonical_by_run("a3-run")
          if e["kind"] == "tool_result"][0]
    assert tr["payload"]["text_excerpt"] == NORMED      # _norm + 400: OLD


def test_at3b_skeleton_tier_strips_skill_view_full_text():
    """§5.1 law: the amendment MUST NOT let skill_view bypass apply_tier —
    a skeleton run pays the tier cost and honestly lands carrier-absent."""
    m = CollectorMapper(CollectorConfig(tier="skeleton"))
    evs = m.map_hook("post_tool_call", session_id="sk", tool_name="skill_view",
                     result=NASTY, status="ok")
    assert "text_excerpt" not in evs[0]["payload"]
    assert evs[0]["metadata"]["tier"] == "skeleton"


def test_arm_identity_helpers_and_caps_unchanged():
    """Probe LEG 6 re-pinned: BOTH arms still share the ONE _excerpt
    function object for the non-carrier path; the 400 cap is untouched."""
    assert cm._excerpt is nh._excerpt
    assert cm.TOOL_RESULT_CAP == nh.TOOL_RESULT_CAP == 400
