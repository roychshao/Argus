"""Argus v0.0.7 Task 2 — query-time RunDetail `artifacts` view (red-first).

Derivation-only tests: the blade adds NO storage I/O of its own — every
fixture below is a canonical event list fed straight into the pure view
(one exception: the two real-door tests at the bottom, which ride
ingest_events -> Store -> run_detail to pin ABSENCE and presence on the
wire).

Binding inputs (ledger F-T1-R1/R3, design §3.1/§3.3):
  * pairing NEVER assumes seq adjacency — artifact <-> call pair via the
    shared source.raw_ref group + grammar-hit ordinal, seq-ascending
    (row-tail fan-out, plan §Task-1 deviation 1);
  * stored artifact payloads may carry `summary` ABSENT (not null) — the
    read face treats absent-as-null and never KeyErrors (F-T1-R3);
  * `ok` comes from the PAIRED tool_call's tool_result via the existing
    name-FIFO discipline (query.py _tool_rows precedent); unpaired /
    unanswered == null == 未觀察到, never a success default
    (Review Focus 4);
  * stage == phase iff the artifact ts falls inside that phase's span AND
    the artifact's worker is one of the phase's owning instances (steps
    instances); anything else null (steps_view None included).
"""
import json

from argus.backend.ingest import ingest_events
from argus.backend.query import _artifacts_view, _pair_tool_calls, run_detail
from argus.backend.storage import Store
from argus.events import new_event_id

RUN = "r1"


def T(n: int) -> str:
    return f"2026-05-01T00:00:{n:02d}+00:00"


def ev(kind, payload, seq, *, raw="rowA", worker=None, ts=None, live=False,
       eid=None):
    """Canonical event with an explicit raw_ref row handle (`raw`) — the
    history arm shares one raw_ref across every event fanned out from a
    source row; `live=True` mirrors the collector arm where raw_ref is
    raw://live/<the event's own id> (per-event twin, mapper.py:323)."""
    eid = eid or new_event_id()
    ref = f"raw://live/{eid}" if live else f"raw://hist/{raw}"
    trace = {"run_id": RUN}
    if worker is not None:
        trace["worker_id"] = worker
    return {"event_id": eid, "occurred_at": ts or T(seq % 60),
            "source": {"runtime": "hermes", "native_id": f"n-{raw}-{seq}",
                       "native_type": "message" if not live else "pre_tool_call",
                       "raw_ref": ref},
            "trace": trace, "seq": seq, "kind": kind, "payload": payload}


def started(seq=0, **kw):
    return ev("run_started", {"title": "t", "model": "m"}, seq, **kw)


def call(name, args, seq, **kw):
    """tool_call; args -> full JSON into args_excerpt unless `raw_excerpt`
    is handed instead (truncated-excerpt simulations)."""
    kw2 = dict(kw)
    excerpt = kw2.pop("raw_excerpt", None)
    if excerpt is None:
        excerpt = json.dumps(args)
    return ev("tool_call", {"name": name, "args_excerpt": excerpt}, seq, **kw2)


def result(name, ok, seq, **kw):
    return ev("tool_result", {"name": name, "ok": ok, "text_excerpt": "x"},
              seq, **kw)


def art(path, seq, *, summary=..., **kw):
    """artifact event — `summary=...` (default) OMITS the key entirely,
    the stored-shape reality pinned by ledger F-T1-R3; pass a value to
    include it."""
    payload = {"path": path, "artifact_kind": "file"}
    if summary is not ...:
        payload["summary"] = summary
    return ev("artifact", payload, seq, **kw)


def view(events, steps_view=None):
    return _artifacts_view(events, steps_view, _pair_tool_calls(events))


def by_path(entries):
    return {e["path"]: e for e in entries}


# ----------------------------------------------------------- ok three-state

def test_ok_true_false_and_unanswered_none():
    events = [
        started(),
        call("write_file", {"path": "/a.py", "content": "x"}, 1, raw="row1"),
        art("/a.py", 2, raw="row1"),
        result("write_file", True, 3, raw="row2"),
        call("patch", {"path": "/a.py"}, 4, raw="row3"),
        art("/a.py", 5, raw="row3"),
        result("patch", False, 6, raw="row4"),
        call("write_file", {"path": "/b.py", "content": "y"}, 7, raw="row5"),
        art("/b.py", 8, raw="row5"),
        # deliberately NO second-batch result for /b.py's call
    ]
    entries = by_path(view(events))
    assert [o["ok"] for o in entries["/a.py"]["occurrences"]] == [True, False]
    assert entries["/b.py"]["occurrences"][0]["ok"] is None   # 未觀察到 — never False
    assert entries["/b.py"]["occurrences"][0]["call_name"] == "write_file"


def test_orphan_artifact_null_name_and_null_ok():
    # a stored artifact with NO grammar-hit call in reach: honest nulls,
    # the occurrence itself still ships (the event IS the fact).
    events = [started(), art("/ghost", 1, raw="rowSolo")]
    entries = view(events)
    occ = entries[0]["occurrences"][0]
    assert occ["call_name"] is None and occ["ok"] is None


# ------------------------------------------- pairing: raw_ref + hit ordinal

def test_multi_call_row_pairs_by_raw_ref_ordinal_not_seq_adjacency():
    # F-T1-R1 BINDING: row-tail fan-out puts BOTH artifacts after ALL
    # three calls of the row; /p.py's seq-neighbour is the patch call —
    # an adjacency pairing would attribute /p.py to `patch` (and its ok
    # to the patch result). raw_ref + grammar-hit ordinal must give
    # write_file.
    events = [
        started(),
        call("write_file", {"path": "/p.py", "content": "x"}, 1, raw="rowX"),
        call("read_file", {"path": "/p.py"}, 2, raw="rowX"),   # table miss: declares nothing
        call("patch", {"path": "/q.py"}, 3, raw="rowX"),
        art("/p.py", 4, raw="rowX"),
        art("/q.py", 5, raw="rowX"),
        result("patch", False, 6),
        result("write_file", True, 7),
    ]
    entries = by_path(view(events))
    assert entries["/p.py"]["occurrences"][0]["call_name"] == "write_file"
    assert entries["/p.py"]["occurrences"][0]["ok"] is True
    assert entries["/q.py"]["occurrences"][0]["call_name"] == "patch"
    assert entries["/q.py"]["occurrences"][0]["ok"] is False


def test_repeat_same_path_same_row_pairs_fifo():
    # rework on one row: both patch calls stay in order; occurrence i
    # pairs call i (ordinal), so the ok sequence [False, True] is honest.
    events = [
        started(),
        call("patch", {"path": "/a.py"}, 1, raw="rowX"),
        call("patch", {"path": "/a.py"}, 2, raw="rowX"),
        art("/a.py", 3, raw="rowX"),
        art("/a.py", 4, raw="rowX"),
        result("patch", False, 5),
        result("patch", True, 6),
    ]
    occ = by_path(view(events))["/a.py"]["occurrences"]
    assert [o["ok"] for o in occ] == [False, True]
    assert [o["call_name"] for o in occ] == ["patch", "patch"]


def test_truncated_excerpt_pairs_by_row_grammar_hit_ordinal():
    # Review Focus 2's read-side twin: the artifact carries the FULL path
    # (producer read complete args); the call's excerpt truncated to
    # unparseable JSON. Evidence is impossible -> the raw_ref group's
    # grammar-hit ordinal (opaque call first) pairs it.
    opaque = json.dumps({"path": "/long.py", "content": "z" * 250})[:200]
    events = [
        started(),
        call("write_file", None, 1, raw="rowX", raw_excerpt=opaque),
        call("patch", {"path": "/short.py"}, 2, raw="rowX"),
        art("/long.py", 3, raw="rowX"),
        art("/short.py", 4, raw="rowX"),
        result("write_file", True, 5),
        result("patch", True, 6),
    ]
    entries = by_path(view(events))
    assert entries["/long.py"]["occurrences"][0]["call_name"] == "write_file"
    assert entries["/long.py"]["occurrences"][0]["ok"] is True
    assert entries["/short.py"]["occurrences"][0]["call_name"] == "patch"


def test_live_arm_pairs_preceding_hit_call():
    # collector arm: raw_ref is PER-EVENT (mapper.py:323) so the row
    # grouping cannot pair there; the batch-adjacent preceding grammar-hit
    # call of the same worker stream is the pairing (T1 live fan-out
    # returns [tool_call, *artifacts] as ONE arrival batch).
    opaque = json.dumps({"path": "/live.py", "content": "w" * 250})[:200]
    events = [
        started(live=True),
        call("read_file", {"path": "/live.py"}, 1, live=True),
        call("write_file", None, 2, live=True, raw_excerpt=opaque),
        art("/live.py", 3, live=True),
        result("write_file", False, 4, live=True),
    ]
    occ = view(events)[0]["occurrences"][0]
    assert occ["call_name"] == "write_file"
    assert occ["ok"] is False      # paired call answered failure — surfaces, not null


def test_live_arm_never_pairs_a_table_miss():
    # a live artifact with only a read_file (table miss) in reach stays
    # UNPAIRED — call_name null. Adjacency never upgrades a non-grammar
    # tool into a producer.
    events = [
        started(live=True),
        call("read_file", {"path": "/ghost.py"}, 1, live=True),
        art("/ghost.py", 2, live=True),
    ]
    occ = view(events)[0]["occurrences"][0]
    assert occ["call_name"] is None and occ["ok"] is None


def test_live_artifact_never_pairs_forward_to_a_later_call():
    # F-T2-R2 negative nail (ledger): lane 3 (live adjacency) is
    # BACKWARD-ONLY — `c["seq"] < ev["seq"]`. A grammar-hit call that
    # arrives AFTER the artifact must never pair forward to it: the
    # emitter invariant (T1 fans [tool_call, *artifacts] in one batch)
    # makes a forward pair chronologically impossible, and pairing one
    # would steal the LATER call's ok. BOTH calls are opaque (truncated
    # excerpts -> no lane-1 evidence slots; live raw_refs share no row
    # handle for lane 2), so ONLY the seq direction decides — dropping
    # the filter makes lane 3's newest-first scan take the later call
    # (mutation-checked: the filter removal turns this red).
    opaque_a = json.dumps({"path": "/back.py", "content": "q" * 250})[:200]
    opaque_b = json.dumps({"path": "/other.py", "old": "z" * 250})[:200]
    events = [
        started(live=True),
        call("write_file", None, 1, live=True, raw_excerpt=opaque_a),  # declaring
        art("/back.py", 2, live=True),
        call("patch", None, 3, live=True, raw_excerpt=opaque_b),       # LATER hit
        result("patch", False, 4, live=True),
        result("write_file", True, 5, live=True),
    ]
    occ = view(events)[0]["occurrences"][0]
    assert occ["call_name"] == "write_file"   # the EARLIER call, not patch
    assert occ["ok"] is True                  # not the later call's False


# ------------------------------------------------------------- stage helper

STEPS_VIEW = {
    "phases": [
        {"phase": "implement", "status": "done",
         "span": {"start": T(3), "end": T(8)},
         "instances": [{"worker_id": "w1", "marker": "m", "skill": "s",
                        "event_id": new_event_id(), "seq": 1, "ts": T(3),
                        "ordinal": 1}]},
        {"phase": "verify", "status": "running",
         "span": None,   # recognized run, no instance carries a ts
         "instances": [{"worker_id": RUN, "marker": "m", "skill": "s",
                        "event_id": new_event_id(), "seq": 2, "ts": None,
                        "ordinal": 1}]},
    ],
    "order_notes": [],
}


def test_stage_span_and_owner_rules():
    events = [
        started(),
        call("write_file", {"path": "/in.py", "content": "x"}, 1, ts=T(5)),
        art("/in.py", 2, ts=T(5), worker="w1"),                      # in span, owner
        call("write_file", {"path": "/notowner.py", "content": "x"}, 3, ts=T(5)),
        art("/notowner.py", 4, ts=T(5)),                             # in span, NOT owner (root)
        call("write_file", {"path": "/outside.py", "content": "x"}, 5, ts=T(20)),
        art("/outside.py", 6, ts=T(20), worker="w1"),                # outside span
        call("write_file", {"path": "/nullspan.py", "content": "x"}, 7, ts=T(9), worker="w1"),
        art("/nullspan.py", 8, ts=T(9), worker="w1"),                # verify's span is None
    ]
    entries = by_path(view(events, steps_view=STEPS_VIEW))
    assert entries["/in.py"]["occurrences"][0]["stage"] == "implement"
    assert entries["/notowner.py"]["occurrences"][0]["stage"] is None
    assert entries["/outside.py"]["occurrences"][0]["stage"] is None
    # recognized run WITH a null-span phase: no invented clocks (steps.py
    # span discipline) -> stage honestly null
    assert entries["/nullspan.py"]["occurrences"][0]["stage"] is None


def test_stage_null_when_steps_view_none():
    # unrecognized run (steps key absent in RunDetail) -> occurrences
    # still ship, stage null everywhere.
    events = [started(),
              call("write_file", {"path": "/a.py", "content": "x"}, 1),
              art("/a.py", 2)]
    occ = by_path(view(events, steps_view=None))["/a.py"]["occurrences"][0]
    assert occ["stage"] is None


# ------------------------------------------------------- shape and ordering

def test_entry_shape_and_first_seen_order():
    events = [
        started(),
        call("write_file", {"path": "/b.py", "content": "x"}, 1, raw="r-b1"),
        art("/b.py", 2, raw="r-b1"),
        call("patch", {"path": "/a.py"}, 3, raw="r-a1"),
        art("/a.py", 4, raw="r-a1"),
        call("patch", {"path": "/b.py"}, 5, raw="r-b2"),
        art("/b.py", 6, raw="r-b2"),
    ]
    entries = view(events)
    assert [e["path"] for e in entries] == ["/b.py", "/a.py"]   # first-occurrence order
    assert [o["seq"] for o in entries[0]["occurrences"]] == [2, 6]  # seq ascending
    for e in entries:
        assert set(e) == {"path", "kind", "occurrences"}
        assert e["kind"] == "file"
        for o in e["occurrences"]:
            assert set(o) == {"event_id", "seq", "occurred_at", "worker_id",
                              "ok", "call_name", "stage"}
            assert o["worker_id"] == RUN        # root fallback: absent == the run's main


def test_worker_id_resolves_per_stream():
    events = [
        started(),
        call("write_file", {"path": "/w.py", "content": "x"}, 1, worker="w9"),
        art("/w.py", 2, worker="w9"),
    ]
    occ = view(events)[0]["occurrences"][0]
    assert occ["worker_id"] == "w9"


def test_summary_absent_and_present_both_tolerated():
    # F-T1-R3: the stored payload's summary key is ABSENT, not null —
    # the view must not KeyError and must not surface a fabricated null
    # either (occurrences carry no summary field at all).
    events = [started(),
              call("write_file", {"path": "/a.py", "content": "x"}, 1, raw="rA"),
              art("/a.py", 2, raw="rA"),                                    # absent
              call("patch", {"path": "/a.py"}, 3, raw="rB"),
              art("/a.py", 4, raw="rB", summary=None),                      # null
              call("write_file", {"path": "/a.py", "content": "y"}, 5, raw="rC"),
              art("/a.py", 6, raw="rC", summary="a prose summary"),         # string
              ]
    occs = by_path(view(events))["/a.py"]["occurrences"]
    assert [o["ok"] for o in occs] == [None, None, None]  # no results — honest absence
    assert all("summary" not in o for o in occs)


def test_zero_artifact_events_yields_none_not_empty_list():
    events = [started(), call("read_file", {"path": "/x"}, 1)]
    assert view(events) is None


# ------------------------------------------------- name-FIFO pair machinery

def test_pair_index_answers_fifo_by_name_per_worker_stream():
    c_main = call("write_file", {"path": "/m.py", "content": "x"}, 1)
    c_w = call("write_file", {"path": "/w.py", "content": "y"}, 2, worker="w1")
    res = result("write_file", True, 3)      # main stream only
    events = [started(), c_main, c_w, res]
    index = _pair_tool_calls(events)
    assert index[c_main["event_id"]] is True
    # the worker's call belongs to ITS stream: no result there yet —
    # None (未觀察到), never main's True bleeding across streams.
    assert index[c_w["event_id"]] is None


def test_pair_index_unanswered_is_none_answered_false_is_false():
    c1 = call("patch", {"path": "/a"}, 1)
    c2 = call("patch", {"path": "/b"}, 2)
    events = [started(), c1, c2, result("patch", False, 3)]
    index = _pair_tool_calls(events)
    assert index[c1["event_id"]] is False    # answered-failure surfaces
    assert index[c2["event_id"]] is None     # the OTHER call stays unanswered


# ------------------------------------------------------ run_detail on the wire

def test_run_detail_absent_when_zero_artifact_events(tmp_path):
    store = Store(tmp_path / "argus.db")
    ingest_events(store, {"events": [
        started(live=True),
        call("write_file", {"path": "/a.py", "content": "x"}, 1, live=True),
        result("write_file", True, 2, live=True),
        ev("run_status", {"status": "done"}, 3, live=True),
    ], "origin": "live"})
    detail = run_detail(store, RUN)
    assert "artifacts" not in detail          # iron law 2: never an empty list
    store.close()


def test_run_detail_ships_artifacts_view(tmp_path):
    store = Store(tmp_path / "argus.db")
    ingest_events(store, {"events": [
        started(live=True),
        call("write_file", {"path": "/a.py", "content": "x"}, 1, live=True),
        art("/a.py", 2, live=True),
        result("write_file", True, 3, live=True),
        ev("run_status", {"status": "done"}, 4, live=True),
    ], "origin": "live"})
    detail = run_detail(store, RUN)
    assert [e["path"] for e in detail["artifacts"]] == ["/a.py"]
    occ = detail["artifacts"][0]["occurrences"][0]
    assert occ["ok"] is True and occ["call_name"] == "write_file"
    assert occ["stage"] is None               # unrecognized run: no steps rail
    store.close()


# ---------------------------------------------- F-T2-R1: double-truncated row

def test_two_truncated_calls_one_row_pair_by_row_ordinal_not_reversed():
    """LEDGER F-T2-R1 BINDING: lane 2 (same raw_ref ordinal) when BOTH
    calls on the row carry >200-char args — every excerpt is opaque, lane
    1 is blind, so ONLY the row-ordinal decides the pairing. The shipped
    fixture (fixtures/synthetic/artifact_home, the 09:19:00 row) proves it
    on real rows; this unit pin makes an ordinal reversal in the pool
    walk red without a home. Mutation check: reversing the pool
    (sorted(...)[::-1]) swaps the two verdicts -> red."""
    trunc_a = json.dumps({"content": "c" * 240, "path": "/deep/a/x1.py"})[:200]
    trunc_b = json.dumps({"content": "d" * 240, "path": "/deep/b/x2.py"})[:200]
    assert "/deep" not in trunc_a and "/deep" not in trunc_b  # excerpt blind
    events = [
        started(),
        call("write_file", None, 1, raw="rowZ", raw_excerpt=trunc_a),
        call("write_file", None, 2, raw="rowZ", raw_excerpt=trunc_b),
        art("/deep/a/x1.py", 3, raw="rowZ"),
        art("/deep/b/x2.py", 4, raw="rowZ"),
        result("write_file", True, 5),
        result("write_file", False, 6),
    ]
    entries = by_path(view(events))
    occ1 = entries["/deep/a/x1.py"]["occurrences"][0]
    occ2 = entries["/deep/b/x2.py"]["occurrences"][0]
    assert occ1["call_name"] == "write_file" and occ2["call_name"] == "write_file"
    assert occ1["ok"] is True and occ2["ok"] is False


# ------------------------------------------------------- F-T1-R4 alias note

def test_file_path_alias_is_write_edit_only():
    """LEDGER F-T1-R4 (fixture authoring law, code-side): the `file_path`
    alias keys exist ONLY on the generic write/edit rows. A `write_file`
    or `patch` row carrying `file_path` instead of `path` declares
    NOTHING (table keys are per-tool, no cross-tool alias guessing)."""
    events = [
        started(),
        call("write_file", {"file_path": "/alias.py", "content": "x"}, 1,
             raw="rowA"),
        art("/alias.py", 2, raw="rowA"),          # hand-made artifact to
        result("write_file", True, 3, raw="rowA"),  # show pairing stays blind
        call("write", {"file_path": "/alias2.py", "content": "y"}, 4,
             raw="rowB"),
        art("/alias2.py", 5, raw="rowB"),
        result("write", True, 6, raw="rowC"),
    ]
    entries = view(events)
    byp = by_path(entries)
    # the write_file file_path row declared NO artifact in the grammar —
    # the only occurrence for /alias.py is the (orphan) event itself,
    # unpaired, call_name None; while `write` + file_path pairs normally.
    assert byp["/alias.py"]["occurrences"][0]["call_name"] is None
    assert byp["/alias.py"]["occurrences"][0]["ok"] is None
    assert byp["/alias2.py"]["occurrences"][0]["call_name"] == "write"
    assert byp["/alias2.py"]["occurrences"][0]["ok"] is True
