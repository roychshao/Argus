"""Tests for the v0.0.3 interpretation engine (Task 4, blade 3/8).

Locks the brief's Task 4 Step 1 cases plus the controller rulings:
- (a) the marker lives at index 2050+ of the child's first_user row — beyond
  EVERY canonical excerpt cap (goal_excerpt 500, message.text 2000): the
  fingerprint scan must still hit, and it hits ONLY because it re-reads the
  raw twin (semantic-pipeline §Full-Text). Mutation check: a canonical-only
  sweep goes RED here (payload-level assertion below proves the marker is
  absent from the entire canonical plane of the run).
- R-A evidence shapes: fingerprint {type, ref=canonical event_id, value=
  matched marker}, deduped on identical value+ref; declared
  {type, ref="config://declared", value=<name>}.
- (b) revision chain: unknown record -> declared-corroborated superpowers
  record, supersedes links, history len 2, latest exactly 1 (§Revision).
- (c) declared name WITHOUT a registered adapter -> methodology None
  (projects unrecognized) but the declared evidence item is kept (§Resolution,
  R-C); dataset keys win over runtime keys (R-F).
- (d) rescan with the same inputs returns None and appends nothing;
  evidence-only drift does NOT append (R-B — replay stability).
- (e) dev_activity True/False/None from activity_index rows (R-D); a
  dev_activity flip DOES append (the comparison is (methodology, dev_activity)).
- load_declared: missing/corrupt file = {} (never raises, §Declared).
- record field table = §Record, 8 columns, produced_by pinned, id UUIDv7.

Fixture discipline (R5): the 501+ home is built fresh with the conftest
real-format builder; shared factories are never mutated. The anti-circularity
grep — 'superpowers:' appears exactly once across all serialized state.db
rows — runs inside test (a), like Task 3 did.
"""
import json
import re

import pytest

import argus.backend.interpretation as interpretation
from argus import events
from argus.adapters import superpowers as sp_adapter
from argus.backend.importer import import_home
from argus.backend.interpretation import FINGERPRINTS, load_declared, scan_run
from argus.backend.normalizers.hermes import sessions_to_raw_events
from argus.backend.storage import Store

from conftest import assistant, delegate_call, make_real_format_home, user

MARKER = "superpowers:brainstorming"
UUIDV7 = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


def put_pair(store, run_id, dataset_id="dint", runtime="hermes", text="hello",
             occurred_at="2026-01-01T00:00:00+00:00"):
    """One raw row + its canonical twin (event_id shared UUID, storage-policy
    §1): the minimal honest surface scan_run consumes outside the importer."""
    event_id = events.new_event_id()
    raw_id = f"raw://{dataset_id}/{event_id}"
    seq = len(store.canonical_by_run(run_id, limit=1000))
    store.write_raw({"raw_id": raw_id, "received_at": occurred_at,
                     "dataset_id": dataset_id, "runtime": runtime,
                     "native_id": event_id,
                     "payload": {"id": seq, "session_id": run_id,
                                 "role": "user", "content": text,
                                 "timestamp": 1.0}})
    ev = {"event_id": event_id, "occurred_at": occurred_at,
          "source": {"runtime": runtime, "native_id": str(seq),
                     "native_type": "message", "raw_ref": raw_id},
          "trace": {"run_id": run_id}, "seq": seq, "kind": "message",
          "payload": {"role": "user", "text": text[:2000]}}
    assert store.put_canonical(ev) == ("accepted", None)
    return ev


# ------------------------------------------------------------ fingerprint plane

def _marker_home(tmp_path):
    """Child first_user carries the marker at index 2051 — beyond the 500
    goal_excerpt AND the 2000 message.text caps: reachable ONLY via raw."""
    goal = "p" * 2050 + " " + MARKER + " finish the job"
    home = make_real_format_home(tmp_path / "h", sessions=[
        {"id": "ix", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:03:00", "end_reason": "cli_close",
         "model": "gpt-test",
         "messages": [
             user("run the skill", ts="2026-01-01T10:00:00"),
             assistant(calls=[delegate_call(["run the skill"],
                                           [{"status": "completed",
                                             "summary": "shipped"}])],
                       ts="2026-01-01T10:00:20")]},
        {"id": "ix1", "parent": "ix", "started_at": "2026-01-01T10:00:21",
         "ended_at": "2026-01-01T10:02:00", "end_reason": "agent_close",
         "model": "gpt-test",
         "messages": [user(goal, ts="2026-01-01T10:00:21"),
                      assistant("worked", ts="2026-01-01T10:02:00")]}])
    return goal, home


def test_fingerprint_hits_beyond_every_canonical_excerpt(store, tmp_path):
    """Brief Step 1(a): 501+-char marker still resolves superpowers — via the
    raw hop only. A canonical-only sweep goes RED on this test."""
    goal, home = _marker_home(tmp_path)
    import_home(store, home, dataset_id="dmark")

    # anti-circularity grep (RF2): the marker rides exactly one carrier
    rows = list(sessions_to_raw_events(home, "dmark"))
    blob = json.dumps([r["payload"] for r in rows], sort_keys=True)
    assert blob.count("superpowers:") == 1
    assert goal.count("superpowers:") == 1

    # the WHOLE canonical plane of the run is marker-free (mutation proof:
    # sweep canonical instead of raw and scan_run below answers unrecognized)
    evs = [e for r in store.run_ids()
           for e in store.canonical_by_run(r, limit=1000)]
    assert all(MARKER not in json.dumps(e["payload"]) for e in evs)

    # pre-review correction (R-J): import_home's CLI door already scanned
    # the run — assert END STATE, not append-on-return (ADR-0002:
    # identification is deterministic, not deferred). A canonical-only
    # sweep mutation makes THIS record's methodology None -> RED.
    rec = store.latest_interpretation("ix")
    assert rec is not None and rec["methodology"] == "superpowers"
    assert scan_run(store, "ix") is None  # idempotent rescan appends nothing
    fp = [x for x in rec["evidence"] if x["type"] == "fingerprint"]
    assert len(fp) == 1  # R-A: dedupe identical value+ref
    assert fp[0]["value"] == MARKER
    assert fp[0]["ref"].startswith("0") and UUIDV7.match(fp[0]["ref"])
    # ref == the canonical event whose raw twin carries the marker
    carrier = [e for e in evs if e["kind"] == "message"
               and MARKER in store.get_raw(e["event_id"])["payload"]["content"]]
    assert len(carrier) == 1
    assert fp[0]["ref"] == carrier[0]["event_id"]


def test_repeated_marker_in_one_raw_dedupes(store):
    put_pair(store, "dd", text=f"go {MARKER} and {MARKER} again")
    rec = scan_run(store, "dd")
    assert rec["methodology"] == "superpowers"
    eid = store.canonical_by_run("dd", limit=10)[0]["event_id"]
    assert rec["evidence"] == [{"type": "fingerprint", "ref": eid,
                                "value": MARKER}]  # R-A: dedupe value+ref


def test_distinct_markers_same_raw_are_separate_evidence(store):
    put_pair(store, "dm", text=f"first {MARKER}, then superpowers:executing-plans")
    rec = scan_run(store, "dm")
    eid = store.canonical_by_run("dm", limit=10)[0]["event_id"]
    assert rec["evidence"] == [
        {"type": "fingerprint", "ref": eid, "value": MARKER},
        {"type": "fingerprint", "ref": eid, "value": "superpowers:executing-plans"},
    ]


def test_no_evidence_projects_none_methodology(store):
    put_pair(store, "clean", dataset_id="dclean", text="just chatting")
    rec = scan_run(store, "clean")
    assert rec["methodology"] is None
    assert rec["evidence"] == []


# ------------------------------------------------------------------ declared

def test_declared_runtime_key_corroborates_registered_adapter(store):
    put_pair(store, "dr", dataset_id="drt", runtime="hermes", text="hi")
    rec = scan_run(store, "dr", declared={"hermes": "superpowers"})
    assert rec["methodology"] == "superpowers"  # R-C: registered name
    assert rec["evidence"] == [{"type": "declared",
                                "ref": "config://declared",
                                "value": "superpowers"}]  # R-A


def test_declared_without_adapter_keeps_evidence_projects_none(store):
    """Brief Step 1(c): unrecognized methodology, declared value preserved."""
    put_pair(store, "dc", dataset_id="dc")
    rec = scan_run(store, "dc", declared={"dc": "hephaestus"})
    assert rec["methodology"] is None
    assert {"type": "declared", "ref": "config://declared",
            "value": "hephaestus"} in rec["evidence"]


def test_dataset_key_wins_over_runtime_key(store):
    put_pair(store, "dw", dataset_id="dW", runtime="hermes")
    rec = scan_run(store, "dw",
                   declared={"hermes": "zephyr", "dW": "superpowers"})
    assert rec["methodology"] == "superpowers"
    assert [x["value"] for x in rec["evidence"]] == ["superpowers"]
    # the reverse: the precise (dataset) declaration wins even when it is the
    # unregistered one — runtime must not override it
    put_pair(store, "dw2", dataset_id="dZ", runtime="hermes")
    rec2 = scan_run(store, "dw2",
                    declared={"hermes": "superpowers", "dZ": "zephyr"})
    assert rec2["methodology"] is None
    assert [x["value"] for x in rec2["evidence"]] == ["zephyr"]


# ------------------------------------------------------------------- revision

def test_revision_chain_unknown_to_superpowers(store, tmp_path):
    """Brief Step 1(b): scan -> None-methodology record; declared arrives;
    rescan appends, supersedes links, history 2, latest exactly 1."""
    put_pair(store, "chain", dataset_id="dchain", text="no marker here")
    r1 = scan_run(store, "chain")
    assert r1 is not None and r1["methodology"] is None
    assert r1["supersedes"] is None
    r2 = scan_run(store, "chain", declared={"dchain": "superpowers"})
    assert r2 is not None and r2["methodology"] == "superpowers"
    assert r2["supersedes"] == r1["interpretation_id"]
    assert r1["interpretation_id"] != r2["interpretation_id"]
    hist = store.interpretation_history("chain")
    assert len(hist) == 2
    assert [h["supersedes"] for h in hist] == [None, r1["interpretation_id"]]
    latest = store.latest_interpretation("chain")
    assert latest["interpretation_id"] == r2["interpretation_id"]


def test_rescan_is_idempotent_zero_append(store, tmp_path):
    """Brief Step 1(d): identical inputs -> scan returns None, no new row.
    Pre-review correction (R-J): the import door already judged run 'ix'
    (ADR-0002 — identification rides every door, not deferred), so the
    pin is END STATE: a latest record exists after import and a same-
    judgment rescan (declared corroborating the fingerprint) appends 0."""
    goal, home = _marker_home(tmp_path)
    import_home(store, home, dataset_id="dmark")
    declared = {"dmark": "superpowers"}
    r1 = store.latest_interpretation("ix")
    assert r1 is not None and r1["methodology"] == "superpowers"
    rows1 = store.interpretation_history("ix")
    assert len(rows1) == 1  # exactly the door's one scan — no append-on-import pile-up
    assert scan_run(store, "ix", declared=declared) is None
    assert store.interpretation_history("ix") == rows1


def test_evidence_only_drift_does_not_append(store):
    """R-B: the no-change comparison is ONLY (methodology, dev_activity) —
    new evidence for the same judgment is recalculation, not revision."""
    put_pair(store, "drift", dataset_id="ddf", text=f"use {MARKER} now")
    r1 = scan_run(store, "drift")
    assert r1["methodology"] == "superpowers"
    put_pair(store, "drift", dataset_id="ddf", text=f"again {MARKER} later")
    assert scan_run(store, "drift") is None
    assert len(store.interpretation_history("drift")) == 1


# ---------------------------------------------------------------- dev_activity

def test_dev_activity_true_false_none(store):
    e1 = put_pair(store, "devT", dataset_id="ddev", text="read it")
    store.put_activity(e1["event_id"], "READ", "read_file", "v1")
    assert scan_run(store, "devT")["dev_activity"] is True

    e2 = put_pair(store, "devF", dataset_id="ddev", text="chatter")
    store.put_activity(e2["event_id"], "UNKNOWN", "mystery_tool", "v1")
    assert scan_run(store, "devF")["dev_activity"] is False

    put_pair(store, "devN", dataset_id="ddev", text="no activity rows yet")
    assert scan_run(store, "devN")["dev_activity"] is None


def test_dev_activity_flip_appends_revision(store):
    """The comparison covers (methodology, dev_activity): a dev_activity flip
    on the same methodology IS a revision (brief Step 1(e) + R-B)."""
    e = put_pair(store, "flip", dataset_id="dfl", text="talk only")
    store.put_activity(e["event_id"], "UNKNOWN", "mystery", "v1")
    r1 = scan_run(store, "flip")
    assert r1["dev_activity"] is False
    e2 = put_pair(store, "flip", dataset_id="dfl", text="now a command")
    store.put_activity(e2["event_id"], "EXECUTE", "terminal", "v1")
    r2 = scan_run(store, "flip")
    assert r2 is not None and r2["dev_activity"] is True
    assert r2["supersedes"] == r1["interpretation_id"]
    assert r2["methodology"] is None == r1["methodology"]
    # False -> True on an unchanged methodology must also append: a
    # comparison that ignored dev_activity returns None here and goes RED
    e3 = put_pair(store, "flip2", dataset_id="dfl", text="chatter")
    store.put_activity(e3["event_id"], "UNKNOWN", "mystery", "v1")
    s1 = scan_run(store, "flip2")
    assert s1["dev_activity"] is False
    e4 = put_pair(store, "flip2", dataset_id="dfl", text="a command")
    store.put_activity(e4["event_id"], "EXECUTE", "terminal", "v1")
    s2 = scan_run(store, "flip2")
    assert s2 is not None and s2["dev_activity"] is True
    assert s2["supersedes"] == s1["interpretation_id"]


# ------------------------------------------------------------------ load_declared

def test_load_declared_reads_both_sections(tmp_path):
    p = tmp_path / "declared.toml"
    p.write_text('[runtime]\nhermes = "superpowers"\n\n'
                 '[dataset]\n"abc-123" = "hephaestus"\n')
    assert load_declared(p) == {"hermes": "superpowers",
                                "abc-123": "hephaestus"}


def test_load_declared_missing_file_is_empty(tmp_path):
    assert load_declared(tmp_path / "nope.toml") == {}


def test_load_declared_corrupt_file_is_empty(tmp_path):
    p = tmp_path / "bad.toml"
    p.write_text("[runtime\nhermes = ")
    assert load_declared(p) == {}


def test_load_declared_missing_section_is_empty(tmp_path):
    p = tmp_path / "only.toml"
    p.write_text('[dataset]\n"d1" = "superpowers"\n')
    assert load_declared(p) == {"d1": "superpowers"}


# ----------------------------------------------------------------- record shape

def test_record_field_table_and_ids(store, monkeypatch):
    monkeypatch.setattr(interpretation, "_utc_now_iso",
                        lambda: "2026-11-30T00:00:00+00:00")
    put_pair(store, "shape", dataset_id="dsh", text="hi")
    rec = scan_run(store, "shape")
    # §Record 8 columns + v0.0.6 additive recognition (contracts amendment
    # lands in T3; the record dict carries it from here on)
    assert set(rec) == {"interpretation_id", "run_id", "methodology",
                        "dev_activity", "evidence", "supersedes",
                        "produced_by", "created_at", "recognition"}
    assert UUIDV7.match(rec["interpretation_id"])
    assert rec["produced_by"] == "argus-backend/interpretation@0.0.7.1"
    # v0.0.7.1 T5 re-pin: PRODUCED_BY stamped @0.0.7.1 since the scan
    # JUDGMENT moved (T1 conflicts lift — see interpretation.py's bump
    # comment); the pre-amendment face @0.0.6 stays documented in the
    # migration fixture (test_storage_migration_v006) as STORED history.
    assert rec["created_at"] == "2026-11-30T00:00:00+00:00"
    assert rec["run_id"] == "shape"


def test_fingerprints_table_shares_the_adapter_regex():
    assert set(FINGERPRINTS) == {"superpowers"}
    assert FINGERPRINTS["superpowers"] is sp_adapter._MARKER_RE  # single source


# ------------------------------------------- v0.0.3.1 blade 1: (g) + (h)

def test_multi_adapter_tiebreak_lowest_id_wins(store, monkeypatch):
    """Audit D: the rule is 'lexicographically smallest adapter id wins'
    (interpretation.py min(fp_adapters)) — pinned the moment a second
    adapter can be registered. Evidence enumerates EVERY hit, ordered
    (seq, adapter, marker); the enumeration is deterministic across calls."""
    monkeypatch.setattr(interpretation, "FINGERPRINTS", {
        "zeta": re.compile("ZETA-MARK"),
        "alpha": re.compile("ALPHA-MARK"),
    })
    put_pair(store, "tb", dataset_id="dtb",
             text="first ZETA-MARK then ALPHA-MARK and ZETA-MARK again")
    rec = scan_run(store, "tb")
    assert rec["methodology"] == "alpha"          # min(adapter id) decides
    eid = store.canonical_by_run("tb", limit=10)[0]["event_id"]
    assert rec["evidence"] == [                    # full listing, (adapter, marker) order
        {"type": "fingerprint", "ref": eid, "value": "ALPHA-MARK"},
        {"type": "fingerprint", "ref": eid, "value": "ZETA-MARK"},
    ]
    evs = store.canonical_by_run("tb", limit=10)
    e1, a1 = interpretation._fingerprint_hits(store, evs)
    e2, a2 = interpretation._fingerprint_hits(store, evs)
    assert e1 == e2 and a1 == a2 == ["alpha", "zeta"]  # stable, both adapters listed


def test_marker_only_in_canonical_never_hits(store):
    """Audit G reverse proof (input isolation): the fingerprint scan reads
    ONLY the raw plane (§Full-Text). A marker planted in the canonical
    message.text while the raw twin stays clean must NOT be recognized."""
    event_id = events.new_event_id()
    raw_id = f"raw://dcanon/{event_id}"
    store.write_raw({"raw_id": raw_id,
                     "received_at": "2026-01-01T00:00:00+00:00",
                     "dataset_id": "dcanon", "runtime": "hermes",
                     "native_id": event_id,
                     "payload": {"id": 0, "session_id": "canonly",
                                 "role": "user", "content": "plain chat",
                                 "timestamp": 1.0}})
    ev = {"event_id": event_id, "occurred_at": "2026-01-01T00:00:00+00:00",
          "source": {"runtime": "hermes", "native_id": "0",
                     "native_type": "message", "raw_ref": raw_id},
          "trace": {"run_id": "canonly"}, "seq": 0, "kind": "message",
          "payload": {"role": "user", "text": f"use {MARKER} now"}}
    assert store.put_canonical(ev) == ("accepted", None)
    # the canonical plane visibly carries the marker...
    assert MARKER in json.dumps(store.get_canonical(event_id)["payload"])
    # ...and the scan still sees nothing: raw is the only input.
    rec = scan_run(store, "canonly")
    assert rec["methodology"] is None
    assert rec["evidence"] == []


# ============================================================ v0.0.6 T2
# recognition enters the record (§5.4): the ladder rides scan_run's fresh
# judgment, the revision comparison tuple grows its third member (R-B
# extension), and PRODUCED_BY moves to @0.0.6. Arm cells for
# interrupted/timed_out are SYNTHETIC store-level inserts (real data never
# carries them — reliability-spec:96; §5.4 裁決).

def put_status(store, run_id, status,
               occurred_at="2026-01-02T00:00:00+00:00"):
    """One SYNTHETIC run_status canonical event + raw twin (design §5.4:
    the ladder's inputs are canonical run_status events; the interrupted/
    timed_out arms are unreachable through the hermes normalizer (the
    historical import folds them to failed, runtimes/hermes.py:94-95) —
    pinned at store level on purpose, never by 'fixing' the normalizer."""
    event_id = events.new_event_id()
    raw_id = f"raw://dstat/{event_id}"
    seq = len(store.canonical_by_run(run_id, limit=1000))
    store.write_raw({"raw_id": raw_id, "received_at": occurred_at,
                     "dataset_id": "dstat", "runtime": "hermes",
                     "native_id": event_id,
                     "payload": {"status": status}})
    ev = {"event_id": event_id, "occurred_at": occurred_at,
          "source": {"runtime": "hermes", "native_id": str(seq),
                     "native_type": "status", "raw_ref": raw_id},
          "trace": {"run_id": run_id}, "seq": seq, "kind": "run_status",
          "payload": {"status": status}}
    assert store.put_canonical(ev) == ("accepted", None)
    return ev


def test_recognition_recognized_from_fingerprint(store):
    put_pair(store, "rg1", text=f"use {MARKER}")
    rec = scan_run(store, "rg1")
    assert rec["recognition"] == "recognized"


def test_recognition_declared_corroboration_is_recognized(store):
    """§5.4 row 1 includes the registered-declared path: methodology
    resolved by declaration -> recognized (methodology_resolved, not
    fingerprint-only)."""
    put_pair(store, "rg2", dataset_id="ddec", text="plain prose")
    rec = scan_run(store, "rg2", declared={"ddec": "superpowers"})
    assert rec["methodology"] == "superpowers"
    assert rec["recognition"] == "recognized"


@pytest.mark.parametrize("status,want", [
    (None, "insufficient-evidence"),        # events but never a run_status
    ("running", "insufficient-evidence"),
    ("interrupted", "insufficient-evidence"),   # SYNTHETIC live-arm shape
    ("timed_out", "insufficient-evidence"),     # SYNTHETIC live-arm shape
    ("done", "unrecognized"),
    ("failed", "unrecognized"),
])
def test_recognition_ladder_matrix(store, status, want):
    """§5.4 ladder on a marker-free run (methodology never resolves):
    evidence present never silently degrades to unrecognized — the ladder
    terminal only fires on an OBSERVED run end (review focus 2)."""
    put_pair(store, "lad", text="plain prose, nothing registered")
    if status is not None:
        put_status(store, "lad", status)
    rec = scan_run(store, "lad")
    assert rec["methodology"] is None
    assert rec["recognition"] == want


def test_recognition_arm_asymmetry_is_factual(store):
    """Builder-check #7, pinned as-is: the SAME interruption reads
    differently on the two arms because the FACT STREAM differs — the
    historical import folds interrupted->failed (runtimes/hermes.py:94-95)
    -> terminal -> unrecognized; the live arm keeps interrupted
    -> insufficient-evidence. Not a bug to 'fix' (that would mean touching
    the normalizer — outside this blade's allowed Core diff)."""
    put_pair(store, "arm-live", text="interrupted work")
    put_status(store, "arm-live", "interrupted")        # SYNTHETIC shapes
    put_pair(store, "arm-hist", text="interrupted work")
    put_status(store, "arm-hist", "failed")             # folded form
    assert scan_run(store, "arm-live")["recognition"] == "insufficient-evidence"
    assert scan_run(store, "arm-hist")["recognition"] == "unrecognized"


def test_recognition_unknown_is_the_zero_event_defensive_cell(store):
    """§5.4 last row: reachable only at store level (API listing is
    canonical-derived, such a run never surfaces)."""
    rec = scan_run(store, "ghost-run")
    assert rec is not None
    assert rec["methodology"] is None
    assert rec["recognition"] == "unknown"


def test_recognition_flip_appends_new_record(store):
    """R-B extension, the append knife: (methodology, dev_activity) hold
    while recognition moves insufficient->terminal -> a NEW record rides
    the chain (dropping recognition from the comparison tuple goes RED
    here — mutation knife (i))."""
    put_pair(store, "flip", text="nothing registered here")
    put_status(store, "flip", "running")
    r1 = scan_run(store, "flip")
    assert r1["recognition"] == "insufficient-evidence"
    assert scan_run(store, "flip") is None          # nothing moved
    put_status(store, "flip", "done")               # terminal, same judgment
    r2 = scan_run(store, "flip")
    assert r2 is not None, "recognition flip must append"
    assert r2["recognition"] == "unrecognized"
    assert r2["supersedes"] == r1["interpretation_id"]
    assert len(store.interpretation_history("flip")) == 2


def test_marker_drift_without_judgment_change_still_never_appends(store):
    """R-B extended to the recognition era: a NEW fingerprint marker batch
    (evidence grows, methodology/dev_activity/recognition identical) is
    recalculation, not re-judgment — zero append (steps freshness is
    query-time's job, §5.2; the API-side twin lives in test_backend_api's
    live-freshness test)."""
    put_pair(store, "drift", text=f"use {MARKER}")
    r1 = scan_run(store, "drift")
    assert r1["recognition"] == "recognized"
    put_pair(store, "drift", text="now also superpowers:writing-plans")
    assert scan_run(store, "drift") is None
    hist = store.interpretation_history("drift")
    assert len(hist) == 1
    assert hist[0]["evidence"] == r1["evidence"]    # record NOT rewritten


def test_scan_run_never_persists_steps_or_hints(store):
    """Steps/hints are derived views (§5.2 builder-check #6): the record
    dict carries EXACTLY the 9 §Record columns — no steps, no hints, and
    none of them rides the revision comparison."""
    put_pair(store, "pure", text=f"use {MARKER} then run pytest and git commit")
    rec = scan_run(store, "pure")
    assert set(rec) == {"interpretation_id", "run_id", "methodology",
                        "dev_activity", "evidence", "supersedes",
                        "produced_by", "created_at", "recognition"}
