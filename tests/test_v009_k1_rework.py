"""v0.0.9 K1 — the read-time REWORK attempt-sequence projection + wire.

THE LAW (instruction 2026-12-06 §3, design 2026-12-06-argus-v009 §0
Rework row): a rework instance ships ONLY on one of the three
deterministic signal lanes — landed `Task N: fix round R/5` ledger lines
(lane 1), the steps projection's order_notes phase-rank decreases (lane
2, byte-compatible with the dashboard rework_count), and the R9 red->
green chain's linkage law re-aimed at failed->re-run verification
sequences (lane 3: command equality confirmed / similarity + cross-
stream inferred). A rework count is an OBSERVED recurrence, never proof
of why — no cause vocabulary anywhere.

MUTATION KNIVES this file must catch:
  (a) prose-only fix rounds counted as rework -> the claim-only tests
      RED (§3.1 red line, both pure-synthesized and wire-real);
  (b) repeated tool calls with the SAME TOOL NAME but no identity link
      counted -> test_unrelated_repeated_calls_never_counted RED;
  (c) a weakly linked sequence silently upgraded to confirmed -> the
      linkage tests RED (cross-stream / similarity stay inferred);
  (d) a rate, denominator, or cause field ever appearing -> the shape
      scan test RED (§3.2);
  (e) the phase lane drifting from the dashboard count law -> the
      count-consistency tests RED (rework_count == order_notes sum);
  (f) derive_rework MUTATING its inputs (steps_view/sdd/events) -> the
      no-input-mutation tests RED (read-time view law);
  (g) derivation made order-sensitive -> test_shuffle_stability RED;
  (h) the outer `rework` key shipping empty/null instead of ABSENCE ->
      the absence tests RED (iron law 2);
  (i) missing timestamps becoming zero clocks / invented gaps -> the
      missing-timestamps test RED (gap_ms absent);
  (j) attempts not traceable to source events -> the provenance tests
      RED (every event_id ∈ the run's canonical stream);
  (k) re-ingest of the same batch changing the answer -> the wire
      idempotency test RED;
  (l) this blade touching events.py/collector/storage/ingest/sse/
      normalizers -> test_redline_files_zero_diff_vs_base RED (steps.py
      rides the DECLARED additive-only discipline of
      tests/test_v009_h1_tasks.py — one keyword-only parameter).
"""
import copy
import json
from datetime import datetime, timezone
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from argus import rework as RW
from argus import steps
from argus import evidence_grammar as ev
from argus.backend import ingest
from argus.backend.app import create_app
from argus.backend.query import _parse_ts as backend_parse_ts
from argus.backend.storage import Store
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())
SCHEMAS = DOC["components"]["schemas"]

#: the blade's BASE (branch point, commit f6b1a31 — v0.0.9 ledger tip).
BASE_REF = "f6b1a31"

TS = "2026-12-06T00:00:%02d+00:00"
LEDGER = ".superpowers/sdd/k1/progress.md"


def validate(name, payload):
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


# ------------------------------------------------- pure scene primitives

def _e(seq, kind="message", *, run="r1", worker=None, ts=None,
       payload=None, eid=None):
    """Canonical event dict (full source four-piece set, the
    test_steps_pure discipline) — pure-lane input only."""
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    ev_ = {"event_id": eid or f"e{seq}", "seq": seq, "kind": kind,
           "payload": payload or {}, "trace": trace,
           "source": {"runtime": "hermes", "native_id": f"n{seq}",
                      "native_type": "message",
                      "raw_ref": f"raw://hermes/n{seq}"}}
    if ts is not None:
        ev_["occurred_at"] = ts
    return ev_


def _meta(evs):
    return {e["event_id"]: e.get("metadata") or {} for e in evs}


def _call(seq, command, **kw):
    return _e(seq, "tool_call",
              payload={"name": kw.pop("name", "terminal"),
                       "args_excerpt": json.dumps({"command": command})},
              **kw)


def _result(seq, *, ec=0, output="5 passed in 0.12s", **kw):
    ev_ = _e(seq, "tool_result",
             payload={"name": kw.pop("name", "terminal"), "ok": ec == 0,
                      "text_excerpt": output}, **kw)
    return ev_


def _twin_events(evs, ec_by_result):
    """raw_sweep texts for the pure face: exit_code twins for results."""
    texts = {}
    for e in evs:
        if e["event_id"] in ec_by_result:
            texts[e["event_id"]] = json.dumps({
                "role": "tool",
                "content": json.dumps({"output": "ran",
                                       "exit_code": ec_by_result[
                                           e["event_id"]],
                                       "error": None})})
    return texts


def _corpus(*, run="r1", worker=None, seqs_calls):
    """[call, result] x N over the same (or given) stream, clocks ON."""
    evs, texts = [], {}
    for seq, (cmd, ec) in seqs_calls:
        evs.append(_call(seq, cmd, run=run, worker=worker, ts=TS % seq))
        rid = _result(seq + 1, ec=ec, run=run, worker=worker,
                      ts=TS % (seq + 1))
        evs.append(rid)
        texts[rid["event_id"]] = json.dumps({
            "role": "tool",
            "content": json.dumps({"output": "5 passed in 0.12s"
                                   if ec == 0 else "1 failed",
                                   "exit_code": ec, "error": None})})
    return evs, texts


# ========================================================= lane 3 (pure)

def test_lane3_failed_then_rerun_is_confirmed_instance():
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_x.py", 1)),
        (3, ("pytest -q tests/test_x.py", 0))])
    r = RW.derive_rework(evs, texts, _meta(evs))
    assert r is not None
    insts = [i for i in r["instances"] if i["signal"] == "verification_retry"]
    assert len(insts) == 1
    inst = insts[0]
    assert inst["linkage"] == "confirmed"           # command equality, 1 stream
    assert inst["target"] == {"check": "test",
                              "command": "pytest -q tests/test_x.py",
                              "tool": "terminal"}
    assert inst["attempt_count"] == 2
    outcomes = [a["outcome"] for a in inst["attempts"]]
    assert outcomes == ["failed", "passed"]          # §3.4 linked success
    assert inst["resolution"] == "resolved"
    assert inst["attempts"][1]["gap_ms"] == 2000     # 00:01 -> 00:03 UTC
    for a in inst["attempts"]:
        assert a["detail"]["result_event_id"]        # the answering hop


def test_lane3_last_failed_is_unresolved():
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_x.py", 1)),
        (3, ("pytest -q tests/test_x.py", 1))])
    r = RW.derive_rework(evs, texts, _meta(evs))
    inst = r["instances"][0]
    assert inst["resolution"] == "unresolved"
    assert inst["id"] in r["summary"]["unresolved_instance_ids"]


def test_lane3_cross_stream_equality_downgrades_to_inferred():
    """§3.4 'multiple workers where explicit links exist': the SAME
    command failing on w1 and being re-run on w2 links by command
    equality ONLY — the chain's cross arm — so the instance is INFERRED,
    never confirmed."""
    evs, texts = _corpus(run="r1", worker="w1", seqs_calls=[
        (1, ("pytest -q tests/test_x.py", 1))])
    evs2, texts2 = _corpus(run="r1", worker="w2", seqs_calls=[
        (3, ("pytest -q tests/test_x.py", 0))])
    all_evs = evs + evs2
    r = RW.derive_rework(all_evs, {**texts, **texts2}, _meta(all_evs))
    inst = r["instances"][0]
    assert inst["linkage"] == "inferred"
    assert sorted(inst["workers"]) == ["w1", "w2"]
    assert r["summary"]["confirmed_n"] == 0
    assert r["summary"]["inferred_n"] == 1


def test_lane3_similarity_link_is_inferred_with_from_command():
    """The chain's `similar` arm re-aimed: renamed re-run of the same
    target file (token overlap, same stream) rides inferred with the
    linked_from_command provenance."""
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_a.py", 1)),
        (3, ("pytest -q tests/test_a.py -x", 0))])
    r = RW.derive_rework(evs, texts, _meta(evs))
    inst = r["instances"][0]
    assert inst["linkage"] == "inferred"
    assert inst["target"]["command"] == "pytest -q tests/test_a.py -x"
    assert inst["target"]["linked_from_command"] == \
        "pytest -q tests/test_a.py"
    assert [a["outcome"] for a in inst["attempts"]] == ["failed", "passed"]


def test_unlinked_repeated_failures_never_become_confirmed():
    """§3.4 'repeated activity without sufficient linkage': two failed
    commands with NO identity link (disjoint targets, no equality) are
    NOT instances at all."""
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_aaa.py", 1)),
        (3, ("pytest -q tests/test_bbb.py", 1))])
    assert RW.derive_rework(evs, texts, _meta(evs)) is None


def test_unrelated_repeated_calls_never_counted():
    """§3.4 + the instruction's red line: two calls of the same TOOL,
    unrelated commands, no check-class content -> zero instances (same
    tool name twice is NOT rework)."""
    evs = [_e(1, "tool_call", payload={"name": "read_file",
                                       "args_excerpt": json.dumps(
                                           {"path": "a.md"})}),
           _e(2, "tool_result", payload={"name": "read_file", "ok": True,
                                         "text_excerpt": "x"}),
           _e(3, "tool_call", payload={"name": "read_file",
                                       "args_excerpt": json.dumps(
                                           {"path": "b.md"})}),
           _e(4, "tool_result", payload={"name": "read_file", "ok": True,
                                         "text_excerpt": "y"})]
    assert RW.derive_rework(evs, {}, _meta(evs)) is None


def test_passed_then_passed_is_not_an_instance():
    """No failed observation means no failed->re-run link exists; a
    repeated PASS of the same command is repetition WITHOUT the §3.1
    signal (kept honest: uncounted)."""
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_x.py", 0)),
        (3, ("pytest -q tests/test_x.py", 0))])
    assert RW.derive_rework(evs, texts, _meta(evs)) is None


def test_lane3_unanswered_attempt_is_the_fourth_state():
    """§3.4 'unresolved and unanswered': the re-run call carries NO
    result event -> outcome unanswered, no resolution fact, listed in
    summary.unanswered_instance_ids."""
    call = _call(1, "pytest -q tests/test_x.py")
    result = _result(2, ec=1)
    re_call = _call(3, "pytest -q tests/test_x.py")
    evs = [call, result, re_call]
    r = RW.derive_rework(evs, _twin_events(evs, {result["event_id"]: 1}),
                         _meta(evs))
    inst = r["instances"][0]
    assert [a["outcome"] for a in inst["attempts"]] == \
        ["failed", "unanswered"]
    assert "resolution" not in inst
    assert "result_event_id" not in inst["attempts"][1]["detail"]
    assert inst["id"] in r["summary"]["unanswered_instance_ids"]


def test_missing_timestamps_never_invent_gaps():
    """§3.4 'missing timestamps': no clocks -> attempts count via seq,
    occurred_at/gap_ms ABSENT (not zero)."""
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_x.py", 1)),
        (3, ("pytest -q tests/test_x.py", 0))])
    for e in evs:
        e.pop("occurred_at", None)
    r = RW.derive_rework(evs, texts, _meta(evs))
    inst = r["instances"][0]
    for a in inst["attempts"]:
        assert "occurred_at" not in a and "gap_ms" not in a
    assert inst["attempt_count"] == 2                # counted by seq alone


# ========================================================= lane 2 (pure)

WF2 = {"brainstorm": "design", "execute": "implement", "wrap": "finish"}


def _rail_corpus():
    # markers ride markers_by_event — the derive_steps input contract
    evs = [_e(1, "tool_call", payload={"name": "skill_view"},
              eid="e1", ts=TS % 1),
           _e(3, "tool_call", payload={"name": "skill_view"},
              eid="e3", ts=TS % 3),
           _e(5, "tool_call", payload={"name": "skill_view"},
              eid="e5", ts=TS % 5),
           _e(7, "run_status", payload={"status": "done"}, eid="e7")]
    markers = {"e1": ["superpowers:brainstorm"],
               "e3": ["superpowers:wrap"],
               "e5": ["superpowers:execute"]}
    return evs, markers


def test_lane2_one_instance_per_order_note_count_law():
    evs, markers = _rail_corpus()
    sv = steps.derive_steps(evs, markers, WF2)
    assert sv["order_notes"] == [{"from_phase": "finish",
                                  "to_phase": "implement"}]
    r = RW.derive_rework(evs, {}, _meta(evs), steps_view=sv)
    lane2 = [i for i in r["instances"]
             if i["signal"] == "phase_regression"]
    assert len(lane2) == len(sv["order_notes"]) == 1   # the dashboard unit
    inst = lane2[0]
    assert inst["linkage"] == "confirmed"
    assert inst["target"] == {"phases": {"from": "finish",
                                         "to": "implement"}}
    # attempts: BOTH instances stay listed, merged chronologically
    assert [(a["seq"], a["detail"]["phase"]) for a in inst["attempts"]] \
        == [(3, "finish"), (5, "implement")]
    assert inst["attempt_count"] == 1              # to-phase occurrences
    assert inst["attempts"][1]["detail"]["ordinal"] == 1
    assert inst["attempts"][1]["gap_ms"] == 2000
    # §3.4 provenance: every attempt cites its carrier event
    ids = {e["event_id"] for e in evs}
    assert all(a["event_id"] in ids for a in inst["attempts"])


def test_lane2_resolution_reads_the_phase_status_law():
    """done/unresolved come from the EXISTING fold; the undetermined
    fold (no terminal run_status) leaves resolution absent — never
    guessed (markers locate, events judge)."""
    evs, markers = _rail_corpus()
    sv_done = steps.derive_steps(evs, markers, WF2)
    r = RW.derive_rework(evs, {}, _meta(evs), steps_view=sv_done)
    inst = r["instances"][0]
    assert inst["attempts"][1]["detail"]["phase_status"] == "done"
    assert inst["resolution"] == "resolved"

    evs_open = [e for e in evs if e["kind"] != "run_status"]
    sv_open = steps.derive_steps(evs_open, markers, WF2)
    r2 = RW.derive_rework(evs_open, {}, _meta(evs_open), steps_view=sv_open)
    assert r2["instances"][0]["attempts"][1]["detail"]["phase_status"] \
        == "unknown"
    assert "resolution" not in r2["instances"][0]


def test_lane2_no_note_no_instance():
    evs = [_e(1, "tool_call", payload={"name": "skill_view"}, eid="e1"),
           _e(2, "tool_call", payload={"name": "skill_view"}, eid="e2")]
    sv = steps.derive_steps(
        evs, {"e1": ["superpowers:brainstorm"],
              "e2": ["superpowers:execute"]}, WF2)
    assert sv["order_notes"] == []
    assert RW.derive_rework(evs, {}, _meta(evs), steps_view=sv) is None


# ========================================================= lane 1 (pure)

def _sdd_fix_round(*, strength="file-landed", complete_after=False):
    """A record shaped EXACTLY like derive_sdd_evidence ships (lines
    seq-ascending, NO _seq key — the popped plane; task attribution
    already resolved)."""
    w1 = _e(5, "tool_call", payload={"name": "write_file"}, eid="w1",
            ts=TS % 5)
    lines = [{"kind": "fix-round",
              "text": "- Task 2: fix round 1/5 (1 addressed, 0 open).",
              "text_digest": "d1", "strength": strength, "path": LEDGER,
              "event_id": "w1", "raw_ref": "raw://hermes/n5",
              "ts": TS % 5}]
    events = [w1]
    if complete_after:
        w2 = _e(9, "tool_call", payload={"name": "write_file"}, eid="w2",
                ts=TS % 9)
        lines.append({"kind": "task-complete",
                      "text": "- Task 2: complete (review clean).",
                      "text_digest": "d2", "strength": "file-landed",
                      "path": LEDGER, "event_id": "w2",
                      "raw_ref": "raw://hermes/n9", "ts": TS % 9})
        events.append(w2)
    return events, [{"task_n": 2, "status": "file-landed",
                     "lines": lines, "script_runs": []}]


def test_lane1_landed_fix_round_is_a_confirmed_instance():
    evs, sdd = _sdd_fix_round()
    r = RW.derive_rework(evs, {}, _meta(evs), sdd_records=sdd)
    assert r is not None
    inst = r["instances"][0]
    assert inst["signal"] == "ledger_fix_round"
    assert inst["linkage"] == "confirmed"           # the contract RECORDED it
    assert inst["target"] == {"task_n": 2}
    d = inst["attempts"][0]["detail"]
    assert d["round"] == 1 and d["of"] == 5          # FIX_ROUND_RE read
    assert d["strength"] == "file-landed" and d["path"] == LEDGER
    assert "resolution" not in inst                  # nothing answered later
    assert inst["attempts"][0]["event_id"] == "w1"


def test_lane1_landed_complete_after_resolves():
    evs, sdd = _sdd_fix_round(complete_after=True)
    inst = RW.derive_rework(evs, {}, _meta(evs), sdd_records=sdd)["instances"][0]
    assert inst["resolution"] == "resolved"


def test_lane1_claim_only_never_counts():
    """§3.1: an agent SAYING the round line is a claim, not a carrier —
    zero instances, key ABSENT (the wire shows "No rework observed.").
    """
    evs, sdd = _sdd_fix_round(strength="claim-only")
    assert RW.derive_rework(evs, {}, _meta(evs), sdd_records=sdd) is None


def test_lane1_run_level_task_none_never_forms_identity():
    w = _e(4, "tool_call", payload={"name": "write_file"}, eid="w4")
    sdd = [{"task_n": None, "status": "file-landed",
            "lines": [{"kind": "fix-round",
                       "text": "Task 7: fix round 2/5 (0 addressed).",
                       "text_digest": "d", "strength": "file-landed",
                       "path": LEDGER, "event_id": "w4",
                       "raw_ref": "raw://hermes/n4", "ts": TS % 4}],
            "script_runs": []}]
    assert RW.derive_rework([w], {}, {w["event_id"]: {}},
                            sdd_records=sdd) is None


@pytest.mark.parametrize("line,want", [
    ("Task 2: fix round 1/5 (1 addressed, 0 open).", (1, 5)),
    ("Task 12: fix round 3/5 (2 addressed, 1 open).", (3, 5)),
])
def test_fix_round_grammar_matches_the_ledger_line_shape(line, want):
    """The capture grammar stays 1:1 with the LEDGER_LINES fix-round ROW
    for ledger-shaped lines (round-of read from the line, never a
    positional guess)."""
    kinds = [h["kind"] for h in ev.matched_ledger_lines(line)]
    assert "fix-round" in kinds
    m = ev.FIX_ROUND_RE.search(line)
    assert (int(m.group(1)), int(m.group(2))) == want


# ===================================================== laws across lanes

def test_no_input_mutation_read_time_law():
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_x.py", 1)),
        (3, ("pytest -q tests/test_x.py", 0))])
    evs_copy, texts_copy = copy.deepcopy(evs), copy.deepcopy(texts)
    r_ev, r_mark = _rail_corpus()
    sv = steps.derive_steps(r_ev, r_mark, WF2)
    sv_copy = copy.deepcopy(sv)
    RW.derive_rework(evs, texts, _meta(evs), steps_view=sv)
    assert evs == evs_copy and texts == texts_copy
    assert sv == sv_copy                            # rail view untouched


def test_shuffle_stability_and_replay_determinism():
    evs, sdd = _sdd_fix_round(complete_after=True)
    evs.append(_e(1, "message", payload={"role": "user", "text": "go"}))
    a = RW.derive_rework(list(evs), {}, _meta(evs), sdd_records=sdd)
    shuffled = list(reversed(evs))
    sdd_shuffled = copy.deepcopy(sdd)
    sdd_shuffled[0]["lines"].reverse()
    b = RW.derive_rework(shuffled, {}, _meta(shuffled),
                         sdd_records=sdd_shuffled)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_shape_carries_no_rate_no_cause_no_dependency():
    """§3.2: no rate denominator exists -> NO rate ever ships; §3.1
    no-blame: no cause/reason/why vocabulary can appear on this face."""
    evs, texts = _corpus(seqs_calls=[
        (1, ("pytest -q tests/test_x.py", 1)),
        (3, ("pytest -q tests/test_x.py", 0))])
    r = RW.derive_rework(evs, texts, _meta(evs))
    blob = json.dumps(r).lower()
    for banned in ("rate", "\"cause", "reason", "\"why"):
        assert banned not in blob, banned


def test_parse_ts_mirrors_the_backend_law():
    """rework._parse_ts must AGREE with query._parse_ts (naive == UTC,
    aware passthrough) — the duration-validity law has ONE meaning across
    planes; drift here would split gap_ms from the dashboard clocks."""
    for stamp in ("2026-12-06T00:00:01", "2026-12-06T00:00:01+00:00",
                  "2026-12-06T08:00:01+08:00"):
        assert RW._parse_ts(stamp) == backend_parse_ts(stamp)
    assert RW._gap_ms("2026-12-06T00:00:05", "2026-12-06T00:00:01") is None
    assert RW._gap_ms("not-a-time", TS % 1) is None
    assert RW._gap_ms(TS % 1, TS % 2) == 1000


def test_linkage_vocabulary_is_the_chains():
    assert RW.REWORK_LINKAGES == ("confirmed", "inferred")
    assert RW.REWORK_SIGNALS == ("phase_regression", "ledger_fix_round",
                                 "verification_retry")


# ================================================================ wire

@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def client(store):
    with TestClient(create_app(store, None)) as c:
        yield c


def _mk_event(run, seq, kind, payload, *, worker=None, ts=None):
    eid = new_event_id()
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {"event_id": eid,
            "occurred_at": ts or (TS % seq),
            "source": {"runtime": "hermes", "native_id": f"n{eid[:8]}",
                       "native_type": "message",
                       "raw_ref": f"raw://h/{eid}"},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def _twin(ref, payload):
    return {"ref": ref, "raw": {"raw_id": ref, "received_at": TS % 0,
                                "dataset_id": "h", "runtime": "hermes",
                                "native_id": ref.rsplit("/", 1)[-1][:8],
                                "payload": payload}}


def seed(client, store, events, twin_overrides=None):
    twins = [_twin(e["source"]["raw_ref"], e) for e in events]
    if twin_overrides:
        for t, e in zip(twins, events):
            if e["event_id"] in twin_overrides:
                t["raw"]["payload"] = twin_overrides[e["event_id"]]
    status, body = ingest.ingest_events(
        store, {"events": events, "origin": "historical_import",
                "_raw_twins": twins})
    assert status == 200, body
    return twins


def pytest_twin(exit_code):
    """The R14' tier-3 truth: the grammar scans the FULL RAW TWIN text —
    canonical text_excerpt is a lossy plane and NEVER answers passed.
    K1 wire fixtures carry the summary in the twin (v0071 lesson,
    reused)."""
    return {"role": "tool", "content": json.dumps(
        {"output": "5 passed in 0.10s" if exit_code == 0 else
         "1 failed in 0.10s",
         "exit_code": exit_code, "error": None})}


def skill_marker(pool, run, seq, skill="subagent-driven-development"):
    pool.append(_mk_event(run, seq, "tool_call", {
        "name": "skill_view",
        "args_excerpt": json.dumps({"name": f"superpowers:{skill}"})}))
    return seq + 1


def append_door(pool, run, seq, path, lines):
    body = "\n".join(lines)
    pool.append(_mk_event(run, seq, "tool_call", {
        "name": "terminal",
        "args_excerpt": json.dumps(
            {"command": f"cat >> {path} << 'EOF'\n{body}\nEOF"})}))
    pool.append(_mk_event(run, seq + 1, "tool_result", {
        "name": "terminal", "ok": True, "text_excerpt": ""}))
    return seq + 2


def detail_of(client, run):
    res = client.get(f"/api/v1/runs/{run}")
    assert res.status_code == 200
    d = res.json()
    validate("RunDetail", d)
    return d


def test_wire_ledger_lane_full_ladder_and_replay_idempotency(client, store):
    """§3.4 end-to-end: /ingest (twins included) -> R-J resolves
    superpowers -> landed fix-round lines become a confirmed lane-1
    instance; re-ingesting the SAME batch changes NOTHING (duplicate
    ingestion idempotency, read-time views included)."""
    run = "k1wire"
    evs = [_mk_event(run, 0, "run_started", {"title": "K1 wire run"})]
    seq = skill_marker(evs, run, 1)
    seq = append_door(evs, run, seq, LEDGER,
                      ["- Task 2: fix round 1/5 (1 addressed, 0 open).",
                       "- Task 2: fix round 2/5 (2 addressed, 0 open)."])
    seq = append_door(evs, run, seq, LEDGER,
                      ["- Task 2: complete (review clean)."])
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs)

    d = detail_of(client, run)
    assert d["methodology"] == "superpowers"
    r = d["rework"]
    validate("ReworkSummary", r["summary"])
    inst = r["instances"][0]
    assert inst["signal"] == "ledger_fix_round"
    assert inst["linkage"] == "confirmed"
    assert inst["target"] == {"task_n": 2}
    assert inst["attempt_count"] == 2
    assert [a["detail"]["round"] for a in inst["attempts"]] == [1, 2]
    assert inst["resolution"] == "resolved"
    ids = {e["event_id"] for e in evs}
    for a in inst["attempts"]:
        assert a["event_id"] in ids
        assert a["raw_ref"].startswith("raw://")     # §3.3 jump anchors

    first = json.dumps(d["rework"], sort_keys=True)
    seed(client, store, evs)                        # duplicate ingestion
    d2 = detail_of(client, run)
    assert json.dumps(d2["rework"], sort_keys=True) == first


def test_wire_prose_fix_round_never_counts(client, store):
    """§3.1 red line, wire side: the SAME line in assistant PROSE (no
    carrier) ships NO rework at all — key ABSENT, never zero."""
    run = "k1prose"
    evs = [_mk_event(run, 0, "run_started", {"title": "prose only"})]
    seq = skill_marker(evs, run, 1)
    evs.append(_mk_event(run, seq, "message", {
        "role": "assistant",
        "text": "Task 2: fix round 1/5 (1 addressed, 0 open). Retrying."}))
    seq += 1
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs)
    d = detail_of(client, run)
    assert "rework" not in d
    if "sdd_evidence" in d:                          # claims stay visible
        for rec in d["sdd_evidence"]:
            for line in rec["lines"]:
                assert not (line["kind"] == "fix-round"
                            and line["strength"] == "file-landed")


def test_wire_phase_regression_matches_dashboard_count(client, store):
    """§3.4 count consistency across faces: the lane-2 instance count
    equals the run's order_notes AND the corpus rework_count /stats
    reports (one law, two views — no competing metric)."""
    run = "k1rail"
    evs = [_mk_event(run, 0, "run_started", {"title": "rail run"})]
    seq = skill_marker(evs, run, 1, skill="subagent-driven-development")
    seq = skill_marker(evs, run, seq, skill="finishing-a-development-branch")
    seq = skill_marker(evs, run, seq, skill="executing-plans")
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs)

    d = detail_of(client, run)
    notes = d["steps"]["order_notes"]
    assert {"from_phase": "finish", "to_phase": "implement"} in notes
    r = d["rework"]
    lane2 = [i for i in r["instances"]
             if i["signal"] == "phase_regression"]
    assert len(lane2) == len(notes)
    stats = client.get("/api/v1/stats").json()
    # ONE LAW, two faces: the dashboard corpus count == this run's
    # lane-2 instances == the notes the rail projection shipped.
    assert stats["rework_count"] == len(notes)
    assert stats["rework_count"] == r["summary"]["by_signal"][
        "phase_regression"] == 1


def test_wire_verification_lane_clean(client, store):
    run = "k1ver2"
    evs = [_mk_event(run, 0, "run_started", {"title": "ver run 2"})]
    seq = skill_marker(evs, run, 1)
    result_ids = {}
    for ec in (1, 0):
        evs.append(_mk_event(run, seq, "tool_call", {
            "name": "terminal",
            "args_excerpt": json.dumps(
                {"command": "pytest -q tests/test_k1.py"})}))
        rid = _mk_event(run, seq + 1, "tool_result", {
            "name": "terminal", "ok": ec == 0,
            "text_excerpt": "1 failed" if ec else "5 passed in 0.1s"})
        result_ids[rid["event_id"]] = ec
        evs.append(rid)
        seq += 2
    evs.append(_mk_event(run, seq, "run_status", {"status": "done"}))
    seed(client, store, evs, twin_overrides={
        eid: pytest_twin(ec) for eid, ec in result_ids.items()})

    d = detail_of(client, run)
    r = d["rework"]
    assert [i["signal"] for i in r["instances"]] == ["verification_retry"]
    inst = r["instances"][0]
    assert inst["linkage"] == "confirmed"
    assert [a["outcome"] for a in inst["attempts"]] == ["failed", "passed"]
    assert inst["resolution"] == "resolved"
    assert inst["evidence"], inst
    ids = {e["event_id"] for e in evs}
    assert all(h["event_id"] in ids for h in inst["evidence"])


def test_wire_absent_for_clean_run(client, store):
    """Iron law 2 wire side: a run with zero rework evidence carries NO
    `rework` key at all (never null, never {"instances": []})."""
    run = "k1clean"
    evs = [_mk_event(run, 0, "run_started", {"title": "clean"}),
           _mk_event(run, 1, "message",
                     {"role": "assistant", "text": "all good"}),
           _mk_event(run, 2, "run_status", {"status": "done"})]
    seed(client, store, evs)
    d = detail_of(client, run)
    assert "rework" not in d


def test_wire_rejects_cause_and_rate_fields(client, store):
    """additionalProperties false is the contract teeth: a cause/rate
    field on the instance cannot ship without a contract amendment."""
    good = {"id": "rw-" + "0" * 12, "signal": "verification_retry",
            "linkage": "confirmed",
            "target": {"check": "test", "command": "pytest"},
            "attempt_count": 1, "first_seq": 1, "last_seq": 1,
            "attempts": [{"seq": 1, "event_id": new_event_id()}],
            "evidence": [{"event_id": new_event_id(), "seq": 1}]}
    validate("ReworkInstance", good)
    for extra in ({"cause": "flaky test"}, {"rework_rate": 0.5}):
        with pytest.raises(jsonschema.ValidationError):
            validate("ReworkInstance", {**good, **extra})
    for bad_attempt in ([{"seq": 1, "event_id": "nope"}],          # id shape
                        [{"seq": 1, "event_id": new_event_id(),
                          "outcome": "success"}]):                  # vocab
        with pytest.raises(jsonschema.ValidationError):
            validate("ReworkInstance",
                     {**good, "attempts": bad_attempt})


@pytest.mark.skipif(not (ROOT / ".git").exists(),
                    reason="F1 MINOR-2: git-history sentinel needs a .git "
                    "checkout; in git-less copies (sdist/tarball) SKIP "
                    "cleanly — the law stays ENFORCED wherever git exists")
def test_redline_files_zero_diff_vs_base():
    """design §2: events/collector/storage/ingest/sse/normalizers carry
    ZERO diff — K1 is a PURE READ move over query.py + steps.py's one
    declared additive parameter + one new derivation module + the
    additive wire (steps.py proof lives in test_v009_h1_tasks)."""
    import subprocess
    changed = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--name-only", BASE_REF, "--",
         "argus/events.py", "argus/backend/storage.py",
         "argus/backend/ingest.py", "argus/backend/sse.py",
         "argus/backend/normalizers", "collector/",
         # DECLARED AMENDMENT v0.0.10.2 Knife-2 (owner「a」12/10, plan
         # 2026-12-10-v00102-honesty.md): collector/skeleton.py loud
         # fail-open (H3), wire-zero — keeper legs in
         # tests/test_v0102_honesty.py; everything else stays ZERO diff.
         ":(" + "exclude)collector/skeleton.py",
         # DECLARED AMENDMENT v0.0.10.2 Knife-3 (owner「H4做」12/10, plan
         # 2026-12-10-v00102-h4-tristate.md): normalizers/hermes.py
         # role_tool + collector/mapper.py _post_tool_call gain the ok
         # TRI-STATE (readable-unchanged rows byte-identical — keeper legs
         # tests/test_v0102_h4_tristate.py; openapi relaxation RE-PIN'd at
         # test_storage_migration_v006). Everything else stays ZERO diff.
         ":(" + "exclude)collector/mapper.py",
        # DECLARED AMENDMENT v0.0.10.3 knife-2 (owner「先進倉好了」12/11,
        # plan 2026-12-11-v00103-progress.md): collector/ gains plugin.yaml
        # (native manifest) + __init__ register re-export (U0 seam fix) —
        # zero RUNTIME behaviour change: mapper/spool/config untouched, the
        # re-export imports the same object. Keeper legs in
        # tests/test_v0103_collector_manifest.py (byte-pins both files).
        ":(" + "exclude" + ")collector/plugin.yaml",
        ":(" + "exclude" + ")collector/__init__.py",
         ":(" + "exclude)argus/backend/normalizers/hermes.py",
         # DECLARED AMENDMENT v0.0.11 K1 (12/07, same-branch blade):
         # maps/ is runtime dictionary DATA whose §Version law requires
         # bumps (C8 kanban_* rows); normalizers CODE stays zero-diff.
         ":(exclude)argus/backend/normalizers/maps/"],
        capture_output=True, text=True, check=True).stdout.split()
    assert changed == [], changed
