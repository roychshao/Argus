"""HTTP-surface tests for the v0.0.3 standalone backend (Task 5, blade 4/8).

Pins, per the brief Step 1 list + controller rulings R-G..R-M:
- contract example files POSTed verbatim round-trip with correct
  dispositions (200) / refusals (400 invalid-request, 413 batch-too-large,
  zero writes);
- 500-event batch passes, 501st refuses whole-batch with zero side effects
  (the R-I mutation pin);
- SSE exactly-one-frame-per-ingest, no ghosts on duplicate re-POST,
  Last-Event-ID resume (ring replay / reconnect-too-old fallback), double-
  publish suppression (Review Focus 6);
- /runs cursor stability + methodology/status/runtime filters + the
  RunSummary field-set == contract properties drift pin;
- RunDetail == openapi shape from the canonical projection (worker-grouped
  stages; the 'main'/'' + kind 'other' labels documented in query.py);
- interpretation {current, history} read face + declared-channel revision;
- ruling R-G: one implementation — POST /ingest results byte-identical to
  direct ingest_events(), and an imported home replays identically over
  HTTP;
- ruling R-J: activity_index assignment + scan hooks on the live/app doors.

TestClient stream note: httpx iter_lines/iter_text buffer chunked bodies
here; all SSE reads use raw iter_raw() chunks split on the \\n\\n frame
separator (verified mechanics).
"""
import asyncio
import json
import re
import sqlite3
import threading
from pathlib import Path

import jsonschema
import pytest
import yaml
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.importer import import_home
from argus.backend.ingest import ingest_events
from argus.backend.query import _summary_row
from argus.backend.sse import RING_MAX, RECONNECT_TOO_OLD, EventBus
from argus.backend.storage import Store
from argus.events import new_event_id

from conftest import assistant, call, delegate_call, make_real_format_home, user

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "contracts" / "examples"
DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml").read_text())
Schemas = DOC["components"]["schemas"]
MARKER = "superpowers:brainstorming"
UUID7 = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def validate(name, payload):
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


#: v0.0.6 T3 (F-T2-R1 carried fix): the T2 jsonschema accommodation is
#: DELETED here — the amendment is now in contracts/argus.openapi.yaml
#: (AMENDMENT 2026-12-02, OWNER-approved additive), so every response on
#: the wire validates against the REAL schema, steps/hints content
#: included (the recursive-strip blind spot over nested undeclared keys
#: is closed: additionalProperties:false permits ONLY the declared keys,
#: and those are now schema-checked, not stripped).


def load_example(fname):
    return json.loads((EXAMPLES / fname).read_text())


# ------------------------------------------------------------------ fixtures

@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    """declared.toml lookups never escape into the repo working dir."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def bus():
    return EventBus()


@pytest.fixture
def client(store, bus):
    with TestClient(create_app(store, bus)) as c:
        c.argus_bus = bus
        yield c


def mk_event(run="r1", seq=0, kind="message", payload=None, eid=None,
             ds="live", ts=None, runtime="hermes", worker=None):
    eid = eid or new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    trace = {"run_id": run}
    if worker is not None:
        trace["worker_id"] = worker
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-01-01T00:00:00+00:00",
        "source": {"runtime": runtime, "native_id": f"n-{eid[:8]}",
                   "native_type": "message", "raw_ref": f"raw://{ds}/{eid}"},
        "trace": trace, "seq": seq, "kind": kind, "payload": payload,
    }


def batch(*events, origin="live"):
    return {"events": list(events), "origin": origin}


def post_ok(client, body):
    res = client.post("/ingest", json=body)
    assert res.status_code == 200, res.text
    validate("IngestResponse", res.json())
    return res.json()


def envelopes(client, res):
    validate("ErrorEnvelope", res.json())
    return res.json()["error"]["code"]


# ------------------------------------------------- contract example round-trips

def test_live_example_file_roundtrips(client, store):
    body = load_example("ingest-request-live.json")
    out = post_ok(client, body)
    assert [r["disposition"] for r in out["results"]] == ["accepted", "accepted"]
    assert [r["event_id"] for r in out["results"]] == \
        [e["event_id"] for e in body["events"]]
    assert store.run_ids() == ["run-2026-11-30-0009"]
    # synthesized raw twins: the received event is its own raw row (§1)
    for ev in body["events"]:
        raw = store.get_raw(ev["event_id"])
        assert raw is not None and raw["dataset_id"] == "live"
        assert raw["payload"] == ev


def test_historical_example_file_roundtrips(client, store):
    out = post_ok(client, load_example("ingest-request-historical.json"))
    assert all(r["disposition"] == "accepted" for r in out["results"])
    raw = store.get_raw(out["results"][0]["event_id"])
    assert raw["dataset_id"] == "01a22c49-5e1e-7007-b11a-4511aa6159ef"


def test_conflicting_example_dispositions(client, store):
    out = post_ok(client, load_example("ingest-request-conflicting.json"))
    assert [r["disposition"] for r in out["results"]] == \
        ["accepted", "rejected"]
    assert out["results"][1]["reason"] == "id-conflict"
    # the stored event is untouched first arrival (RF1)
    stored = store.get_canonical(out["results"][0]["event_id"])
    assert stored == load_example("ingest-request-conflicting.json")["events"][0]


def test_bare_event_example_wraps_as_one_event_batch(client):
    ev = load_example("valid-one-event.json")
    out = post_ok(client, batch(ev))
    assert out["results"] == [{"index": 0, "event_id": ev["event_id"],
                               "disposition": "accepted"}]


def test_valid_live_batch_example(client):
    out = post_ok(client, load_example("valid-live-batch.json"))
    assert all(r["disposition"] == "accepted" for r in out["results"])


# ------------------------------------------------------- transport refusals

def test_501_event_batch_413_zero_writes(client, store):
    """The R-I mutation pin: dropping the count check goes RED here."""
    events = [mk_event("cap", i) for i in range(501)]
    res = client.post("/ingest", json=batch(*events))
    assert res.status_code == 413
    assert envelopes(client, res) == "batch-too-large"
    assert store.run_ids() == []
    assert list(store.iter_raw()) == []


def test_500_event_batch_passes(client, store):
    events = [mk_event("cap", i) for i in range(500)]
    out = post_ok(client, batch(*events))
    assert all(r["disposition"] == "accepted" for r in out["results"])
    assert len(store.canonical_by_run("cap", limit=1000)) == 500


def test_oversized_example_413(client, store):
    res = client.post("/ingest", json=load_example(
        "ingest-request-oversized.json"))
    assert res.status_code == 413 and "batch-too-large" in res.text
    assert list(store.iter_raw()) == []


def test_4mb_wire_cap(client, store):
    big = mk_event("huge", 0, payload={"role": "user", "text": "x" * 4_500_000})
    res = client.post("/ingest", json=batch(big))
    assert res.status_code == 413
    assert envelopes(client, res) == "batch-too-large"
    assert store.run_ids() == []


def test_bad_uuid7_400_invalid_request(client, store):
    res = client.post("/ingest", json=batch(load_example("invalid-bad-uuid7.json")))
    assert res.status_code == 400
    assert envelopes(client, res) == "invalid-request"
    assert store.run_ids() == []


def test_missing_origin_400(client):
    res = client.post("/ingest", json=load_example("invalid-batch-no-origin.json"))
    assert res.status_code == 400
    assert "origin" in res.json()["error"]["message"]


def test_missing_raw_ref_400(client):
    res = client.post("/ingest", json=batch(load_example("invalid-no-raw-ref.json")))
    assert res.status_code == 400


def test_off_vocabulary_status_400(client):
    res = client.post("/ingest", json=batch(load_example("invalid-status-vocab.json")))
    assert res.status_code == 400
    assert "vocabulary" in json.dumps(res.json()["error"]["details"]["errors"])


def test_non_json_body_400(client):
    res = client.post("/ingest", content=b"not json{",
                      headers={"content-type": "application/json"})
    assert res.status_code == 400


def test_private_door_keys_are_not_wire_fields(client):
    res = client.post("/ingest", json={"events": [mk_event()], "origin": "live",
                                       "_raw_twins": []})
    assert res.status_code == 400
    assert "unknown top-level" in res.json()["error"]["message"]


def test_mixed_datasets_400_zero_writes(client, store):
    res = client.post("/ingest", json=batch(
        mk_event("m1", 0, ds="live"), mk_event("m1", 1, ds="deadbeef")))
    assert res.status_code == 400
    assert "dataset" in res.json()["error"]["message"]
    assert store.run_ids() == []


def test_live_origin_dataset_pinned(client, store):
    res = client.post("/ingest", json=batch(mk_event("m2", 0, ds="notlive")))
    assert res.status_code == 400
    assert store.run_ids() == []


# -------------------------------------------------------- idempotency (RF1)

def test_repost_same_batch_all_duplicate_zero_rewrite(client, store):
    body = batch(mk_event("dup", 0), mk_event("dup", 1))
    first = post_ok(client, body)
    snap = {r["event_id"]: store.get_canonical(r["event_id"])
            for r in first["results"]}
    raw_snap = [dict(x) for x in store.iter_raw()]
    again = post_ok(client, body)
    assert all(r["disposition"] == "duplicate" for r in again["results"])
    assert all("reason" not in r for r in again["results"])
    assert {e: store.get_canonical(e) for e in snap} == snap
    assert [dict(x) for x in store.iter_raw()] == raw_snap


def test_id_conflict_keeps_stored_event_byte_identical(client, store):
    ev = mk_event("cf", 0)
    post_ok(client, batch(ev))
    evil = dict(ev)
    evil["payload"] = {"role": "user", "text": "rewritten after the fact"}
    out = post_ok(client, batch(evil))
    assert out["results"][0]["disposition"] == "rejected"
    assert out["results"][0]["reason"] == "id-conflict"
    assert store.get_canonical(ev["event_id"]) == ev  # mutation branch RED


# ---------------------------------------------------------- id minting leniency

def test_absent_event_id_adopted_from_raw_ref_then_idempotent(client, store):
    eid = new_event_id()
    ev = mk_event("mint", 0)
    ev.pop("event_id")
    ev["source"]["raw_ref"] = f"raw://live/{eid}"
    out = post_ok(client, batch(ev))
    assert out["results"][0]["event_id"] == eid
    assert store.get_canonical(eid)["event_id"] == eid
    ev2 = dict(ev, event_id=eid)
    out2 = post_ok(client, batch(ev2))          # same body replays duplicate
    assert out2["results"][0]["disposition"] == "duplicate"


def test_absent_event_id_mints_uuidv7_and_reports_it(client, store):
    ev = mk_event("mint2", 0)
    ev.pop("event_id")
    ev["source"]["raw_ref"] = "raw://live/provisional-slot"
    out = post_ok(client, batch(ev))
    minted = out["results"][0]["event_id"]
    assert UUID7.match(minted)
    assert store.get_canonical(minted)["trace"]["run_id"] == "mint2"


# ------------------------------------------------------------------ instance

def test_instance_info_shape(client):
    info = client.get("/api/v1/instance").json()
    validate("InstanceInfo", info)
    # v0.0.4 T5 (F4): version == PRODUCT RELEASE label (dashboard sidebar
    # reads this); capabilities.contract_version == contract SERVED. The
    # additive /stats amendment does NOT bump the contract key (ADR-0004
    # §Decision.4 — feature-probe, no breaking change). These two lines
    # must never re-converge to one constant.
    assert info["version"] == "0.0.10.2"  # release trio (v0.0.10.2 honesty knife)
    assert info["capabilities"] == {"live_stream": True,
                                    "contract_version": "0.0.3"}
    post_ok(client, batch(mk_event("i1", 0)))
    assert "live" in client.get("/api/v1/instance").json()["dataset_ids"]


# -------------------------------------------------------------- /runs list

def _three_runs(client):
    """run-a oldest, run-b middle, run-c newest — deterministic listing."""
    for i, (run, ts) in enumerate([("run-a", "2026-02-01T00:00:00+00:00"),
                                   ("run-b", "2026-02-02T00:00:00+00:00"),
                                   ("run-c", "2026-02-03T00:00:00+00:00")]):
        post_ok(client, batch(
            mk_event(run, 0, kind="run_started",
                     payload={"title": f"title {run}"}, ts=ts),
            mk_event(run, 1, kind="run_status",
                     payload={"status": "done"}, ts=ts)))


def test_runs_fieldset_equals_contract_properties(client):
    _three_runs(client)
    row = client.get("/api/v1/runs").json()["items"][0]
    validate("RunSummary", row)
    props = set(Schemas["RunSummary"]["properties"])
    # drift pin: exact property set once interpreted (dev_activity present)
    assert set(row) == props
    required = set(Schemas["RunSummary"]["required"])
    assert required <= set(row)


def test_runs_cursor_pagination_stable_order(client):
    _three_runs(client)
    seen, cursor = [], None
    while True:
        params = {"limit": 1}
        if cursor:
            params["cursor"] = cursor
        page = client.get("/api/v1/runs", params=params).json()
        seen += [i["run_id"] for i in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            break
        assert len(seen) < 10  # cursor loop guard
    assert seen == ["run-a", "run-b", "run-c"]     # MIN(occurred_at), stable


def test_runs_bad_params_400(client):
    for bad in ({"limit": 0}, {"limit": 101}, {"limit": "x"},
                {"cursor": "not-a-cursor"}, {"status": "exploded"}):
        res = client.get("/api/v1/runs", params=bad)
        assert res.status_code == 400, bad
        assert envelopes(client, res) == "invalid-request"


def test_runs_methodology_and_status_filters(client, store, tmp_path):
    # superpowers run: marker in the received message text (its own raw twin)
    post_ok(client, batch(mk_event("sp", 0, kind="run_started",
                                   payload={"title": "skill run"},
                                   ts="2026-03-01T00:00:00+00:00"),
                          mk_event("sp", 1, ts="2026-03-01T00:00:30+00:00",
                                   payload={"role": "user",
                                            "text": f"please {MARKER} now"}),
                          mk_event("sp", 2, kind="run_status",
                                   payload={"status": "done"},
                                   ts="2026-03-01T00:01:00+00:00")))
    # plain run, still running (no run_status at all -> unknown, never done)
    post_ok(client, batch(mk_event("plain", 0, kind="run_started",
                                   payload={},
                                   ts="2026-03-02T00:00:00+00:00"),
                          mk_event("plain", 1, ts="2026-03-02T00:00:30+00:00",
                                   payload={"role": "user", "text": "hi"})))
    ids = lambda **kw: [r["run_id"] for r in
                        client.get("/api/v1/runs", params=kw).json()["items"]]
    assert ids(methodology="superpowers") == ["sp"]
    assert ids(methodology="unrecognized") == ["plain"]   # R-M: included
    assert ids(status="unknown") == ["plain"]
    assert ids(status="done") == ["sp"]
    assert ids(runtime="hermes") == ["sp", "plain"]
    assert ids(runtime="nope") == []
    sp = client.get("/api/v1/runs/sp").json()
    assert sp["methodology"] == "superpowers" and sp["dev_activity"] is None
    # tool activity lands dev_activity True (R-J ladder via scan_run)
    post_ok(client, batch(mk_event("sp", 3, kind="tool_call",
                                   ts="2026-03-01T00:02:00+00:00",
                                   payload={"name": "read_file"})))
    assert client.get("/api/v1/runs/sp").json()["dev_activity"] is True


# ------------------------------------------------- /runs runtime field
# Contract amendment 2026-12-01 (Roy): RunSummary.runtime, additive and
# optional in the schema; query.py projects it with the uniformity rule.

def test_runs_runtime_uniform_single_id(client):
    _three_runs(client)                       # every event runtime 'hermes'
    rows = client.get("/api/v1/runs").json()["items"]
    assert rows
    for row in rows:
        validate("RunSummary", row)
        assert row["runtime"] == "hermes"


def test_runs_runtime_mixed_comma_sorted(client):
    # seeded OUT of sorted order (zeta first) — the wire value MUST be the
    # sorted join. MUTATION CHECK: drop sorted() in _summary_row -> RED.
    post_ok(client, batch(
        mk_event("mix", 0, kind="run_started", payload={"title": "mixed"},
                 runtime="zeta", ts="2026-04-01T00:00:00+00:00"),
        mk_event("mix", 1, runtime="alpha", ts="2026-04-01T00:00:30+00:00"),
        mk_event("mix", 2, kind="run_status", payload={"status": "done"},
                 runtime="zeta", ts="2026-04-01T00:01:00+00:00")))
    row = client.get("/api/v1/runs").json()["items"][0]
    validate("RunSummary", row)
    assert row["runtime"] == "alpha,zeta"


def test_summary_row_runtime_null_defensive(store):
    """A zero-event run CANNOT exist via the API (Store.run_ids() is event-
    derived), so the null branch is pinned honestly at the _summary_row
    unit level with a hand-built facts dict — not a fake HTTP scenario."""
    f = {"events": [], "title": None, "started": None, "rec": None,
         "methodology": "unrecognized", "stages": [], "status": "unknown"}
    row = _summary_row(store, "ghost", f)
    assert row["runtime"] is None
    validate("RunSummary", row)               # null is wire-legal


def test_runs_runtime_filter_semantics_unchanged(client):
    # The filter stays SET MEMBERSHIP (`runtime in _runtime_of(f)`), not
    # equality on the new joined field: 'alpha' matches the mixed run whose
    # row value is 'alpha,zeta'. And for a uniform run the row's runtime
    # equals exactly what the filter matched — the pinned relation.
    post_ok(client, batch(
        mk_event("mix", 0, kind="run_started", payload={"title": "mixed"},
                 runtime="zeta", ts="2026-04-01T00:00:00+00:00"),
        mk_event("mix", 1, runtime="alpha", ts="2026-04-01T00:00:30+00:00")))
    post_ok(client, batch(
        mk_event("uni", 0, kind="run_started", payload={"title": "u"},
                 ts="2026-04-02T00:00:00+00:00")))
    hits = {r["run_id"]: r for r in client.get(
        "/api/v1/runs", params={"runtime": "alpha"}).json()["items"]}
    assert set(hits) == {"mix"} and hits["mix"]["runtime"] == "alpha,zeta"
    hits = {r["run_id"]: r for r in client.get(
        "/api/v1/runs", params={"runtime": "hermes"}).json()["items"]}
    assert set(hits) == {"uni"} and hits["uni"]["runtime"] == "hermes"


# -------------------------------------------------------------- run detail

def _detail_run(client):
    ts = "2026-04-01T00:00:0%d+00:00"
    return batch(
        mk_event("det", 0, kind="run_started",
                 payload={"title": "Det", "model": "m1"}, ts=ts % 0),
        mk_event("det", 1, kind="tool_call",
                 payload={"name": "read_file", "args_excerpt": '{"path":"a"}'},
                 ts=ts % 1, worker="det"),
        mk_event("det", 2, kind="tool_result",
                 payload={"name": "read_file", "ok": True,
                          "text_excerpt": "fine"}, ts=ts % 2, worker="det"),
        mk_event("det", 3, kind="worker_spawned",
                 payload={"goal_excerpt": "collect notes", "model": "m2"},
                 ts=ts % 3, worker="w1"),
        mk_event("det", 4, kind="tool_call",
                 payload={"name": "mystery_tool"}, ts=ts % 4, worker="w1"),
        mk_event("det", 5, kind="worker_status",
                 payload={"status": "interrupted"}, ts=ts % 5, worker="w1"),
        mk_event("det", 6, kind="run_status",
                 payload={"status": "done"}, ts=ts % 6),
    )


def test_run_detail_contract_shape_and_worker_grouping(client):
    out = post_ok(client, _detail_run(client))
    detail = client.get("/api/v1/runs/det").json()
    # T3 amendment landed: the real schema validates the real wire (T2
    # accommodation F-T2-R1 retired -- see header note above).
    validate("RunDetail", detail)
    stages = detail["stages"]
    assert [s["name"] for s in stages] == ["main", ""]      # R-L labels
    assert all(s["kind"] == "other" for s in stages)        # known v0.0.3
    main, child = stages
    assert main["status"] == "done" and child["status"] == "failed"  # §5 map
    assert child["worker"]["session_id"] == "w1"            # contract exception
    assert child["worker"]["goal"] == "collect notes"
    assert child["worker"]["model"] == "m2"
    assert main["worker"]["model"] == "m1"
    assert main["worker"]["tools"] == [
        {"name": "read_file", "ok": True,
         "ts": "2026-04-01T00:00:01+00:00", "args": '{"path":"a"}'}]
    assert main["worker"]["tools_total"] == 1
    assert child["worker"]["tools"] == [
        {"name": "mystery_tool", "ok": False,
         "ts": "2026-04-01T00:00:04+00:00", "args": None}]  # pending: no result
    assert child["worker"]["tools_total"] == 1
    assert detail["methodology"] == "unrecognized"          # no evidence, honest
    assert sum(1 for s in stages if s["status"] == "done") == 1


def test_run_detail_pending_tool_call_never_ok(client):
    post_ok(client, batch(
        mk_event("pend", 0, kind="run_started", payload={},
                 ts="2026-04-02T00:00:00+00:00"),
        mk_event("pend", 1, kind="tool_call",
                 payload={"name": "terminal", "args_excerpt": "{}"})))
    tools = client.get("/api/v1/runs/pend").json()["stages"][0]["worker"]["tools"]
    assert tools == [{"name": "terminal", "ok": False, "ts": tools[0]["ts"],
                     "args": "{}"}]


def test_run_not_found_404s_everywhere(client):
    for path in ("/api/v1/runs/ghost", "/api/v1/runs/ghost/events",
                 "/api/v1/runs/ghost/interpretation"):
        res = client.get(path)
        assert res.status_code == 404, path
        assert envelopes(client, res) == "run-not-found"


# ------------------------------------------------------------- events page

def test_events_page_seq_ascending_and_cursors(client):
    evs = [mk_event("pg", i) for i in range(7)]
    post_ok(client, batch(*evs))
    page = client.get("/api/v1/runs/pg/events", params={"limit": 3}).json()
    validate("EventPage", page)
    assert [e["seq"] for e in page["items"]] == [0, 1, 2]
    assert page["next_after_seq"] == 2
    page2 = client.get("/api/v1/runs/pg/events",
                       params={"after_seq": 2, "limit": 10}).json()
    assert [e["seq"] for e in page2["items"]] == [3, 4, 5, 6]
    assert page2["next_after_seq"] is None
    assert all(e["event_id"] == v["event_id"]
               for e, v in zip(page2["items"], evs[3:]))


def test_events_bad_params_400(client):
    post_ok(client, batch(mk_event("bp", 0)))
    for bad in ({"limit": 501}, {"after_seq": -1}, {"after_seq": "x"}):
        assert client.get("/api/v1/runs/bp/events", params=bad).status_code == 400


# --------------------------------------------------------- interpretation face

def test_interpretation_current_none_then_declared_revision(client, store,
                                                            tmp_path):
    # direct store write == a run the live door never touched: no records yet
    ev = mk_event("ich", 0)
    store.write_raw({"raw_id": ev["source"]["raw_ref"],
                     "received_at": ev["occurred_at"], "dataset_id": "live",
                     "runtime": "hermes", "native_id": ev["source"]["native_id"],
                     "payload": ev})
    store.put_canonical(ev)
    view = client.get("/api/v1/runs/ich/interpretation").json()
    validate("InterpretationResponse", view)
    assert view == {"current": None, "history": []}
    # live ingest BEFORE any declaration: first record is the None judgment
    post_ok(client, batch(mk_event("ich", 1)))
    assert client.get("/api/v1/runs/ich/interpretation").json()["current"][
        "methodology"] is None
    # the declared channel arrives: [dataset] live = superpowers
    (tmp_path / "data").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "declared.toml").write_text(
        '[dataset]\n"live" = "superpowers"\n')
    post_ok(client, batch(mk_event("ich", 2)))       # live door scan_run sees it
    view = client.get("/api/v1/runs/ich/interpretation").json()
    assert view["current"]["methodology"] == "superpowers"
    assert {"type": "declared", "ref": "config://declared",
            "value": "superpowers"} in view["current"]["evidence"]
    hist = view["history"]
    assert len(hist) == 2                              # revision chain append
    assert [h["methodology"] for h in hist] == [None, "superpowers"]
    assert hist[0]["supersedes"] is None
    assert hist[1]["supersedes"] == hist[0]["interpretation_id"]
    for rec in hist:
        # T3 amendment: strict real-schema validation + exact field-set
        # drift pin (recognition is now a DECLARED optional property).
        validate("InterpretationRecord", rec)
        assert set(rec) <= set(Schemas["InterpretationRecord"]["properties"])
        assert set(Schemas["InterpretationRecord"]["properties"]) - {"recognition"} <= set(rec)


def test_interpretation_fingerprint_via_live_ingest(client):
    post_ok(client, batch(
        mk_event("fp", 0, kind="run_started", payload={"title": "fp"}),
        mk_event("fp", 1, payload={"role": "user",
                                   "text": f"use {MARKER} then build"})))
    cur = client.get("/api/v1/runs/fp/interpretation").json()["current"]
    assert cur["methodology"] == "superpowers"
    fp = [x for x in cur["evidence"] if x["type"] == "fingerprint"]
    assert len(fp) == 1 and fp[0]["value"] == MARKER


def test_declared_corrupt_file_warns_once_and_serves(client, store, tmp_path,
                                                     caplog):
    (tmp_path / "data").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "declared.toml").write_text("[dataset\nbroken")
    with caplog.at_level("WARNING", logger="argus.backend.ingest"):
        out = post_ok(client, batch(mk_event("dc", 0)))
    assert len(caplog.records) == 1 and "corrupt" in caplog.text
    assert out["results"][0]["disposition"] == "accepted"
    cur = client.get("/api/v1/runs/dc/interpretation").json()["current"]
    assert cur["methodology"] is None                  # empty declarations


# ---------------------------------------------------------------- activities

def test_activity_index_assigned_on_ingest(client, store):
    post_ok(client, batch(
        mk_event("act", 0, kind="tool_call",
                 payload={"name": "delegate_task"}),
        mk_event("act", 1, kind="tool_result",
                 payload={"name": "mystery_tool", "ok": True}),
        mk_event("act", 2, kind="message", payload={"role": "user",
                                                    "text": "hi"})))
    rows = {r["event_id"]: r for r in store.activities_for_run("act")}
    assert len(rows) == 2                              # message: no row (R-J)
    cats = sorted(r["category"] for r in rows.values())
    assert cats == ["SPAWN", "UNKNOWN"]                # §Mapping iron rule
    assert {r["mapping_version"] for r in rows.values()} == {"hermes-v2"}
    # v0.0.11 K1 (C8): maps/hermes.toml carries the kanban_* rows and the
    # toml-local mapping_version stamp (hermes-v1→v2; §Version law: N
    # bumps when rows change). The spec fallback "hermes-v1" in
    # normalizers/hermes.py is untouched — the toml value wins.
    assert {r["activity"] for r in rows.values()} == {"delegate_task",
                                                      "mystery_tool"}


# ------------------------------------------------------------------- SSE

def sse_read(client, want_data, hook=None, headers=None, delay=0.4,
             limit=20.0):
    """Open /api/v1/stream (worker thread + watchdog so a silent stream
    FAILS instead of hanging), optionally fire hook() on a timer, and
    collect frames (raw iter_raw chunks split on the blank-line separator —
    the verified-delivery pattern, module docstring)."""
    frames, box = [], {}

    def worker():
        try:
            with client.stream("GET", "/api/v1/stream",
                               headers=headers or {}) as resp:
                assert resp.status_code == 200
                assert resp.headers["content-type"].startswith(
                    "text/event-stream")
                timer = threading.Timer(delay, hook) if hook else None
                if timer:
                    timer.start()
                buf = ""
                for chunk in resp.iter_raw():
                    buf += chunk.decode("utf-8", "replace")
                    while "\n\n" in buf:
                        frames.append(buf.split("\n\n", 1)[0])
                        buf = buf.split("\n\n", 1)[1]
                        if _n_data(frames) >= want_data:
                            break
                    if _n_data(frames) >= want_data:
                        break
                if timer:
                    timer.join()
        except BaseException as exc:               # surface in main thread
            box["err"] = exc

    th = threading.Thread(target=worker, daemon=True)
    th.start()
    th.join(limit)
    if _n_data(frames) < want_data:
        if box.get("err"):
            raise box["err"]
        raise AssertionError(
            f"SSE watchdog: wanted {want_data} data frames in {limit}s, "
            f"got {frames}")
    return frames


def _n_data(frames):
    return sum(1 for f in frames if "data:" in f)


def frame_ids(frames):
    out = []
    for f in frames:
        if "data:" not in f:
            continue                       # ': reconnect-too-old' comment
        lines = dict(l.split(": ", 1) for l in f.splitlines())
        payload = json.loads(lines["data"])
        validate("StreamEvent", payload)
        assert lines["id"] == payload["event_id"]   # id: field carries event_id
        out.append(payload["event_id"])
    return out


def test_sse_exactly_one_frame_per_ingested_event(client):
    # Review Focus 6: ingest one event -> the stream carries it EXACTLY once;
    # e1 predates the connection and must not leak in (no silent replay face)
    e1 = mk_event("sse", 0)
    post_ok(client, batch(e1))
    e2, e3 = mk_event("sse", 1), mk_event("sse", 2)

    def hook():
        client.post("/ingest", json=batch(e2))
        client.post("/ingest", json=batch(e3))    # sentinel: stream end signal

    frames = sse_read(client, 2, hook=hook)
    assert frame_ids(frames) == [e2["event_id"], e3["event_id"]]


def test_sse_duplicate_repost_emits_no_ghost(client):
    e1 = mk_event("gh", 0)
    post_ok(client, batch(e1))
    e2, e3 = mk_event("gh", 1), mk_event("gh", 2)

    def hook():
        client.post("/ingest", json=batch(e2))    # accepted -> 1 frame
        client.post("/ingest", json=batch(e2))    # duplicate -> silence
        client.post("/ingest", json=batch(e3))    # accepted -> sentinel frame

    frames = sse_read(client, 2, hook=hook,
                      headers={"Last-Event-ID": e1["event_id"]})
    assert frame_ids(frames) == [e2["event_id"], e3["event_id"]]


def test_sse_resume_replays_ring_then_live(client):
    e0, e1, e2 = (mk_event("rs", i) for i in range(3))
    post_ok(client, batch(e0, e1))                # land in the ring, no readers

    def hook():
        client.post("/ingest", json=batch(e2))    # live after the replay

    frames = sse_read(client, 2, hook=hook,
                      headers={"Last-Event-ID": e0["event_id"]})
    assert frame_ids(frames) == [e1["event_id"], e2["event_id"]]  # e0 never re-sent


def test_sse_reconnect_too_old_then_live(store, bus):
    tiny = EventBus(ring_max=2)
    with TestClient(create_app(store, tiny)) as client:
        e1, e2, e3 = (mk_event("old", i) for i in range(3))
        post_ok(client, batch(e1))
        post_ok(client, batch(e2))
        post_ok(client, batch(e3))                # evicts e1 from the ring
        frames = sse_read(client, 1, hook=lambda: client.post(
            "/ingest", json=batch(mk_event("old", 3))),
            headers={"Last-Event-ID": e1["event_id"]})
        assert frames[0].startswith(": reconnect-too-old")  # no schema invented
        assert len(frame_ids(frames)) == 1


def test_bus_double_publish_suppressed():
    """Mutation pin: drop the event_id guard and the stream ghosts (RF6)."""
    b = EventBus()
    ev = {"event_id": new_event_id(), "run_id": "r", "seq": 0,
          "kind": "message"}
    assert b.publish(ev) is True
    assert b.publish(ev) is False
    assert len(b._ring) == 1


def test_fresh_connect_gets_no_replay(client):
    """Live-only without Last-Event-ID: the ring never double-feeds a
    fresh consumer (it refetches via /events)."""
    e = mk_event("fr", 0)
    post_ok(client, batch(e))
    e2 = mk_event("fr", 1)
    frames = sse_read(client, 1, hook=lambda: client.post(
        "/ingest", json=batch(e2)))
    assert frame_ids(frames) == [e2["event_id"]]


def test_sse_subscriber_queues_default_bounded_to_ring():
    """Final-review F1 fix value: the per-subscriber asyncio.Queue is
    bounded at the ring width (maxsize=1000), not unbounded."""
    assert RING_MAX == 1000
    assert EventBus()._queue_max == RING_MAX


def test_sse_stalled_subscriber_overflow_is_bounded_and_honest():
    """Final-review F1 mutation pin: remove the queue maxsize and no drop
    ever happens — this test goes RED (no sentinel, unbounded growth).
    A stalled subscriber whose bounded queue overflows skips the incoming
    frame, stays bounded, and its NEXT read yields RECONNECT_TOO_OLD (the
    SSE route renders it as the existing ': reconnect-too-old' comment ->
    /events refetch), never silent loss; live frames then resume."""
    bus = EventBus(queue_max=2)
    evs = [{"event_id": new_event_id(), "run_id": "ov", "seq": i,
            "kind": "message"} for i in range(6)]

    async def drive():
        sub = bus.subscribe()
        first = asyncio.ensure_future(sub.__anext__())
        await asyncio.sleep(0)              # generator up: binds loop, registers
        assert bus.publish(evs[0]) is True
        seq = [await first]                 # e1 delivered; generator parked
        for ev in evs[1:5]:                 # e2, e3 queue; e4, e5 overflow-drop
            assert bus.publish(ev) is True
        await asyncio.sleep(0)              # let the _offer callbacks run
        q = bus._subs[0]
        assert q.maxsize == 2 and len(q._queue) <= 2   # no unbounded growth
        for _ in range(3):                  # e2, e3, then the honesty sentinel
            seq.append(await sub.__anext__())
        assert bus.publish(evs[5]) is True  # live path resumes after the signal
        await asyncio.sleep(0)
        seq.append(await sub.__anext__())
        await sub.aclose()
        return seq

    seq = asyncio.run(drive())
    assert [e["event_id"] for e in seq[:3]] == [e["event_id"] for e in evs[:3]]
    assert seq[3] is RECONNECT_TOO_OLD
    assert seq[4]["event_id"] == evs[5]["event_id"]


def test_project_status_off_vocabulary_falls_back_to_unknown():
    """Final-review F4 (defense-in-depth pin): the closed status vocabulary
    is enforced upstream by CanonicalEvent.from_dict (argus/events.py), so
    the STATUS_MAP.get fallback is unreachable through any stored/HTTP path.
    Reached directly here (private-helper imports are house style in this
    suite): an off-table value must project 'unknown' — NEVER 'done'."""
    from argus.backend.query import _project_status
    assert _project_status("mystery-status") == "unknown"
    assert _project_status(None) == "unknown"
    assert _project_status("done") == "done"      # in-vocabulary hit unchanged


# ------------------------------------------------------- R-G one door, R-J

def test_post_and_direct_call_byte_identical(store, tmp_path):
    """The same wire batch through the HTTP route and through the direct
    door (fresh store each) yields byte-identical (status, results)."""
    body = batch(mk_event("gd", 0), mk_event("gd", 1))
    with TestClient(create_app(Store(tmp_path / "a.db"), EventBus())) as ca:
        res = ca.post("/ingest", json=body)
        assert res.status_code == 200
        http_out = (res.status_code, res.json())
    s_b = Store(tmp_path / "b.db")
    try:
        direct = ingest_events(s_b, json.loads(json.dumps(body)), bus=EventBus())
    finally:
        s_b.close()
    assert http_out == direct
    # refusal classes too:
    s_c = Store(tmp_path / "c.db")
    try:
        bad_status, bad_body = ingest_events(
            s_c, {"events": [mk_event("gd", 0)], "origin": "sideways"},
            bus=EventBus())
        assert bad_status == 400
        assert bad_body["error"]["code"] == "invalid-request"
    finally:
        s_c.close()


def test_imported_home_replays_identically_over_http(tmp_path):
    home = make_real_format_home(tmp_path / "h", sessions=[
        {"id": "gx", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:02:00", "end_reason": "cli_close",
         "model": "m", "title": "T",
         "messages": [
             user("go", ts="2026-01-01T10:00:00"),
             assistant(calls=[call("read_file", arguments={"path": "a"},
                                   result={"ok": True})],
                       ts="2026-01-01T10:00:30"),
             assistant("done", ts="2026-01-01T10:02:00")]}])
    s_a = Store(tmp_path / "a.db")
    res = import_home(s_a, home, dataset_id="dg1")   # default CLI door
    assert res["rejected"] == 0 and res["accepted"] > 0
    events = [e for r in s_a.run_ids()
              for e in s_a.canonical_by_run(r, limit=1000)]
    with TestClient(create_app(Store(tmp_path / "b.db"), EventBus())) as cb:
        out = post_ok(cb, batch(*events, origin="historical_import"))
    assert all(r["disposition"] == "accepted" for r in out["results"])
    ids_a = sorted(e["event_id"] for r in s_a.run_ids()
                   for e in s_a.canonical_by_run(r, limit=1000))
    assert ids_a == sorted(r["event_id"] for r in out["results"])
    s_a.close()


def test_app_wired_import_door_scans_and_publishes(store, tmp_path, bus):
    """Ruling R-J app path: import through a bus-closing door -> activity
    rows AND first interpretation records, exactly once per run."""
    home = make_real_format_home(tmp_path / "h", sessions=[
        {"id": "wx", "started_at": "2026-01-01T10:00:00",
         "ended_at": "2026-01-01T10:01:00", "end_reason": "cli_close",
         "messages": [
             user(f"please run {MARKER}", ts="2026-01-01T10:00:00"),
             assistant(calls=[call("terminal", arguments={"command": "ls"},
                                   result={"ok": True})],
                       ts="2026-01-01T10:00:30")]}])
    res = import_home(store, home, dataset_id="dw1",
                      door=lambda s, b: ingest_events(s, b, bus=bus))
    assert res["accepted"] > 0
    assert store.activities_for_run("wx")            # activity assigned
    cur = store.latest_interpretation("wx")
    assert cur is not None and cur["methodology"] == "superpowers"
    assert cur["dev_activity"] is True               # EXECUTE observed
    ids = {e["event_id"] for e in store.canonical_by_run("wx", limit=100)}
    assert set(bus._index) == ids                  # SSE published per event


def test_cli_import_door_scans_and_is_replay_clean(store, tmp_path):
    """Pre-review correction (R-J, controller ruling): interpretation
    rides EVERY door. A pure CLI import (door=None, no bus) leaves every
    touched run with its latest interpretation the moment import returns
    (ADR-0002 — identification is deterministic, not deferred; v0.0.3
    acceptance: imported runs render with their methodology badge). A
    second identical import adds ZERO rows on all three planes: raw,
    canonical, interpretation."""
    home = make_real_format_home(tmp_path / "h", sessions=[
        {"id": "cy", "started_at": "2026-01-01T10:00:00",
         "end_reason": "cli_close",
         "messages": [user(f"please run {MARKER}", ts="2026-01-01T10:00:00"),
                      assistant(calls=[call("terminal", arguments={"command": "ls"},
                                            result={"ok": True})],
                                ts="2026-01-01T10:00:30")]}])
    res = import_home(store, home, dataset_id="dcy")   # default CLI door, no bus
    assert res["rejected"] == 0 and res["accepted"] > 0
    cur = store.latest_interpretation("cy")            # scanned at import time
    assert cur is not None and cur["methodology"] == "superpowers"
    assert cur["dev_activity"] is True                 # EXECUTE observed
    assert store.activities_for_run("cy")              # R-J assignment: always
    raw1 = [dict(x) for x in store.iter_raw()]
    can1 = store.canonical_by_run("cy", limit=1000)
    h1 = store.interpretation_history("cy")
    assert len(h1) == 1                               # one door scan per run
    res2 = import_home(store, home, dataset_id="dcy")  # identical replay
    assert res2["accepted"] == 0 and res2["rejected"] == 0
    assert res2["duplicate"] > 0
    assert [dict(x) for x in store.iter_raw()] == raw1        # raw plane frozen
    assert store.canonical_by_run("cy", limit=1000) == can1   # canonical frozen
    assert store.interpretation_history("cy") == h1           # ZERO new records


def test_reimport_renumbered_backfill_refuses_seq_conflict_honestly(tmp_path):
    """## Re-import policy made testable: the SAME run_id imported from a
    different home (fresh dataset ids) collides on (run_id, seq) slots."""
    s = Store(tmp_path / "a.db")
    h1 = make_real_format_home(tmp_path / "h1", sessions=[
        {"id": "z", "started_at": "2026-01-01T10:00:00",
         "messages": [user("old home", ts="2026-01-01T10:00:00")]}])
    h2 = make_real_format_home(tmp_path / "h2", sessions=[
        {"id": "z", "started_at": "2026-01-02T10:00:00",
         "messages": [user("backfill home", ts="2026-01-02T10:00:00")]}])
    r1 = import_home(s, h1, dataset_id="d1")
    snap = s.get_canonical(s.canonical_by_run("z", limit=10)[0]["event_id"])
    r2 = import_home(s, h2, dataset_id="d2")
    assert r1["accepted"] > 0
    assert r2["rejected"] > 0                        # honest refusal, no 500
    assert s.get_canonical(s.canonical_by_run("z", limit=10)[0]["event_id"]) == snap
    s.close()


def test_missing_state_db_batch_refused_service_alive(client, tmp_path):
    empty = tmp_path / "nohome"
    (empty / "sessions").mkdir(parents=True)
    s = Store(tmp_path / "x.db")
    res = import_home(s, empty, dataset_id="dn")     # RF5: service survives
    assert res == {"dataset_id": "dn", "accepted": 0, "duplicate": 0,
                   "rejected": 0}
    assert client.get("/api/v1/instance").status_code == 200
    s.close()


# ================================================================= v0.0.3.1
# blade 1 (audit A/B/C/D/S1): keyset cursor, honest 4xx codes, sanitized
# error bodies, dual 4MB boundary tests. Mutation pins noted per test.

import base64                                    # noqa: E402  (section-local)
import logging                                   # noqa: E402

from argus.backend import app as app_module      # noqa: E402
from argus.backend.ingest import MAX_BODY_BYTES  # noqa: E402
from argus.backend.query import decode_cursor    # noqa: E402

CANARY = "SENSINEL-canary"


def _run_pair(run, ts):
    """A minimal done run: run_started + run_status at one timestamp."""
    return batch(
        mk_event(run, 0, kind="run_started",
                 payload={"title": f"title {run}"}, ts=ts),
        mk_event(run, 1, kind="run_status", payload={"status": "done"}, ts=ts))


def _paginate(client, limit=1, first_cursor=None):
    """Drain /runs pages from an optional starting cursor; (seen, cursors)."""
    seen, cursor, guard = [], first_cursor, 0
    while True:
        params = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        page = client.get("/api/v1/runs", params=params).json()
        seen += [i["run_id"] for i in page["items"]]
        cursor = page["next_cursor"]
        if cursor is None:
            return seen
        guard += 1
        assert guard < 20, "cursor loop guard"


# ------------------------------------------------- (a) keyset: no dup/skip

def test_pagination_insert_behind_cursor_no_reread_no_skip(client):
    """Audit A + Review Focus 3: the old offset cursor RE-READS run-a when
    a backfilled run lands behind the frontier (mutation spot: revert the
    cursor to offset and the no-duplicate assert below goes RED).
    Keyset semantics: the in-flight traversal is the snapshot at frontier
    time — every run shown exactly once; a run inserted BEHIND the cursor
    appears in a fresh full traversal, never half-spliced mid-scan."""
    post_ok(client, _run_pair("run-a", "2026-06-01T00:00:00+00:00"))
    post_ok(client, _run_pair("run-c", "2026-06-03T00:00:00+00:00"))
    page1 = client.get("/api/v1/runs", params={"limit": 1}).json()
    assert [i["run_id"] for i in page1["items"]] == ["run-a"]
    cursor = page1["next_cursor"]
    # mid-pagination backfill: started BEFORE the already-shown run-a
    post_ok(client, _run_pair("run-b", "2026-05-31T00:00:00+00:00"))
    seen = _paginate(client, limit=1, first_cursor=cursor)
    traversed = ["run-a"] + seen
    assert len(traversed) == len(set(traversed)), traversed   # no dup: RED on offset
    assert set(traversed) == {"run-a", "run-c"}              # snapshot complete
    # a fresh full traversal shows every run exactly once, ordered
    assert _paginate(client, limit=1) == ["run-b", "run-a", "run-c"]


def test_pagination_concurrent_newer_append_no_dup_no_skip(client):
    """Audit A companion: a run appended AFTER the frontier during
    pagination is picked up once, and nothing repeats."""
    post_ok(client, _run_pair("run-a", "2026-06-01T00:00:00+00:00"))
    post_ok(client, _run_pair("run-c", "2026-06-03T00:00:00+00:00"))
    page1 = client.get("/api/v1/runs", params={"limit": 1}).json()
    cursor = page1["next_cursor"]
    post_ok(client, _run_pair("run-d", "2026-06-04T00:00:00+00:00"))
    seen = _paginate(client, limit=1, first_cursor=cursor)
    traversed = ["run-a"] + seen
    assert sorted(traversed) == ["run-a", "run-c", "run-d"]  # no skip
    assert len(traversed) == len(set(traversed))             # no dup


# ------------------------------------------------ (b) same occurred_at ties

def test_same_timestamp_runs_deterministic_keyset_pages(client):
    """Audit A: three runs sharing one occurred_at paginate in run_id
    order (the tiebreaker is part of the cursor key — dropping run_id from
    the keyset comparison goes RED: pages 2+ would skip the tied runs)."""
    ts = "2026-05-01T00:00:00+00:00"
    for run in ("tie-c", "tie-a", "tie-b"):                  # insert order != key order
        post_ok(client, _run_pair(run, ts))
    first = client.get("/api/v1/runs", params={"limit": 1}).json()
    assert [i["run_id"] for i in first["items"]] == ["tie-a"]
    rest = _paginate(client, limit=1, first_cursor=first["next_cursor"])
    assert ["tie-a"] + rest == ["tie-a", "tie-b", "tie-c"]   # no dup/skip
    assert _paginate(client, limit=1) == ["tie-a", "tie-b", "tie-c"]  # stable repeat


# ------------------------------------------- (c) legacy offset cursor compat

def test_legacy_offset_cursor_still_pages(client):
    """Review Focus 1: a v0.0.3 'o:' cursor (b64: + 'o:<n>') keeps working,
    decoded as an offset into the keyed run list (deprecated, not removed)."""
    _three_runs(client)
    legacy = "b64:" + base64.urlsafe_b64encode(b"o:1").decode()
    assert decode_cursor(legacy) == {"mode": "offset", "offset": 1}
    page = client.get("/api/v1/runs",
                      params={"limit": 1, "cursor": legacy}).json()
    assert [i["run_id"] for i in page["items"]] == ["run-b"]
    # the server answers with a modern cursor; the next page stays correct
    assert decode_cursor(page["next_cursor"])["mode"] == "keyset"
    page2 = client.get("/api/v1/runs", params={"limit": 1,
                                               "cursor": page["next_cursor"]}).json()
    assert [i["run_id"] for i in page2["items"]] == ["run-c"]
    assert page2["next_cursor"] is None


def test_undecodable_cursor_400(client):
    res = client.get("/api/v1/runs", params={"cursor": "b64:!!!!"})
    assert res.status_code == 400
    assert envelopes(client, res) == "invalid-request"


# ------------------------------------------------ (d) honest 4xx codes

def test_wrong_method_405_method_not_allowed(client):
    """Audit B: 405 must answer method-not-allowed, never internal-error.
    Message carries fixed text + method/path ONLY (no body echo)."""
    for res, verb, path in ((client.get("/ingest"), "GET", "/ingest"),
                            (client.post("/api/v1/runs"), "POST",
                             "/api/v1/runs")):
        assert res.status_code == 405
        assert envelopes(client, res) == "method-not-allowed", res.text
        msg = res.json()["error"]["message"]
        assert verb in msg and path in msg
    # route-level companions (audit B disposition): 404 and 400 codes
    res = client.get("/api/v1/nope-at-all")
    assert res.status_code == 404 and envelopes(client, res) == "not-found"
    res = client.get("/api/v1/runs", params={"limit": 0})
    assert res.status_code == 400 and envelopes(client, res) == "invalid-request"


# ------------------------------------------------ (e) sanitized error bodies

def test_error_bodies_never_echo_input(client):
    """Audit S1 + Review Focus 2: a bad body containing the sentinel gets a
    400 whose ENTIRE response body is sentinel-free. Mutation pin: the old
    'unknown top-level key(s): [...]' message echoed the key names → RED."""
    res = client.post("/ingest", json={"events": [mk_event("cn", 0)],
                                       "origin": "live", CANARY: True})
    assert res.status_code == 400
    assert envelopes(client, res) == "invalid-request"
    assert "unknown top-level" in res.json()["error"]["message"]
    assert CANARY not in res.text
    # broken JSON whose raw bytes carry the sentinel: parser errors stay fixed-text
    res = client.post("/ingest", content=b'{"events": ["' + CANARY.encode()
                      + b'", ', headers={"content-type": "application/json"})
    assert res.status_code == 400
    assert envelopes(client, res) == "invalid-request"
    assert CANARY not in res.text


def test_crash_500_internal_error_message_is_generic(store, bus, monkeypatch,
                                                     caplog):
    """Audit S1 (_crash): the exception text goes to the server log only —
    never the response body. Mutation pin: str(exc) in the envelope → RED."""
    def boom(_store):
        raise RuntimeError(f"exploded on {CANARY}")
    monkeypatch.setattr(app_module, "instance_info", boom)
    with caplog.at_level(logging.DEBUG, logger="argus.backend.app"):
        with TestClient(create_app(store, bus),
                        raise_server_exceptions=False) as c:
            res = c.get("/api/v1/instance")
    assert res.status_code == 500
    _validate_envelope(res)
    assert res.json()["error"]["code"] == "internal-error"
    assert CANARY not in res.text
    assert CANARY in caplog.text               # server-side debug only


def _validate_envelope(res):
    import jsonschema as _js
    _js.Draft202012Validator(
        {"$ref": "#/components/schemas/ErrorEnvelope",
         "components": DOC["components"]}).validate(res.json())


# ------------------------------------------------ (f) dual 4MB boundaries

def _sized_batch(run, target_len, plane):
    """One valid event whose JSON serialization is EXACTLY target_len bytes
    (padding rides payload.text; no escaping there)."""
    def build(pad):
        return {"events": [mk_event(run, 0,
                                    payload={"role": "user",
                                             "text": "x" * pad})],
                "origin": "live"}
    probe = json.dumps(build(0), separators=(",", ":")).encode("utf-8")
    pad = target_len - len(probe)
    assert pad > 0
    body = build(pad)
    assert len(json.dumps(body, separators=(",", ":")).encode("utf-8")) \
        == target_len, f"{plane} probe drifted"
    return body


def test_wire_plane_4mb_under_equal_over(client, store):
    """Audit C (wire face, app.py): the check is len(body_bytes) > cap —
    under/equal PASS, over refuses with zero writes."""
    under = _sized_batch("wlou", MAX_BODY_BYTES - 1000, "wire")
    equal = _sized_batch("wleq", MAX_BODY_BYTES, "wire")
    over = _sized_batch("wlov", MAX_BODY_BYTES + 1, "wire")
    for name, body in (("under", under), ("equal", equal)):
        res = client.post("/ingest", content=json.dumps(
            body, separators=(",", ":")).encode("utf-8"),
            headers={"content-type": "application/json"})
        assert res.status_code == 200, (name, res.text)
    assert {r["disposition"] for r in res.json()["results"]} == {"accepted"}
    res = client.post("/ingest", content=json.dumps(
        over, separators=(",", ":")).encode("utf-8"),
        headers={"content-type": "application/json"})
    assert res.status_code == 413
    assert envelopes(client, res) == "batch-too-large"
    assert store.run_ids().count("wlov") == 0


def test_door_plane_4mb_under_equal_over(store):
    """Audit C (door face, ingest.py): importers never see the wire, yet
    the canonical serialization stays under the same cap. Equal PASSES —
    the contract says 'over either limit' refuses (exceeds semantics)."""
    for name, target, want in (
            ("under", MAX_BODY_BYTES - 1000, 200),
            ("equal", MAX_BODY_BYTES, 200),
            ("over", MAX_BODY_BYTES + 1, 413)):
        body = _sized_batch(f"d{name}", target, "door")
        status, payload = ingest_events(store, body)
        assert status == want, (name, payload)
    # the over-page wrote nothing on any plane; the equal-page landed
    status, payload = ingest_events(store, _sized_batch("dover2",
                                                        MAX_BODY_BYTES + 1, "door"))
    assert status == 413 and payload["error"]["code"] == "batch-too-large"
    assert store.run_ids().count("dover2") == 0
    assert "dequal" in store.run_ids()


def test_both_caps_agree_equal_passes_over_refuses():
    """Boundary semantics cross-check: MAX_BODY_BYTES is inclusive
    (openapi 'over either limit ... refused') on both planes."""
    assert MAX_BODY_BYTES == 4 * 1024 * 1024


# ==================================================== v0.0.6 T2: RunDetail
# additive derivation face (§5.2-§5.4). steps/hints are QUERY-TIME (builder-
# check #6): they ride the same-pass raw sweep, never the record — so live
# freshness, descriptor absence and the NULL-recognition fallback all surface
# HERE. SYNTHETIC events marked per §5.4 fixture discipline.

from fixtures.fakemethodology import MARKER as FAKEFLOW_MARKER
from fixtures.fakemethodology import register as ff_register
from fixtures.fakemethodology import unregister as ff_unregister


def _rail_batch(run="spw", tail=None):
    """A full superpowers rail through the REAL ingest door (review focus
    1's substrate): design -> plan -> implement -> (pytest, git commit) ->
    finish, then the terminal run_status. SYNTHETIC (composed for the
    derivation matrix, not a captured home)."""
    ts = "2026-05-01T00:00:%02d+00:00"

    def sk(seq, skill):
        return mk_event(run, seq, kind="tool_call", payload={
            "name": "skill_view",
            "args_excerpt": '{"skill": "superpowers:%s"}' % skill},
            ts=ts % seq)

    evs = [
        mk_event(run, 0, kind="run_started", payload={"title": "rail"},
                 ts=ts % 0),
        sk(1, "brainstorming"),                       # design
        sk(2, "writing-plans"),                       # plan
        sk(3, "executing-plans"),                     # implement
        mk_event(run, 4, kind="tool_call", payload={
            "name": "terminal",
            "args_excerpt": '{"command": "pytest -q"}'}, ts=ts % 4),
        mk_event(run, 5, kind="tool_result", payload={
            "name": "terminal", "ok": True,
            "text_excerpt": "502 passed"}, ts=ts % 5),
        mk_event(run, 6, kind="tool_call", payload={
            "name": "terminal",
            "args_excerpt": '{"command": "git commit -m rail"}'}, ts=ts % 6),
        mk_event(run, 7, kind="tool_result", payload={
            "name": "terminal", "ok": False,
            "text_excerpt": "nothing to commit"}, ts=ts % 7),
        sk(8, "verification-before-completion"),      # finish
        mk_event(run, 9, kind="run_status", payload={"status": "done"},
                 ts=ts % 9),
    ]
    return batch(*evs)


def test_run_detail_superpowers_carries_steps(client, store):
    post_ok(client, _rail_batch())
    detail = client.get("/api/v1/runs/spw").json()
    validate("RunDetail", detail)
    assert detail["recognition"] == "recognized"
    assert detail["methodology"] == "superpowers"
    steps = detail["steps"]                      # descriptor present -> keys
    assert [p["phase"] for p in steps["phases"]] == [
        "bootstrap", "design", "plan", "setup", "implement", "review",
        "finish", "meta"]                        # §5.1 declaration order
    by_phase = {p["phase"]: p for p in steps["phases"]}
    # Roy amendment 1: status from run_status events only — every observed
    # phase rides root(done) ∧ run done -> done (F-T1-R1 fold)
    for phase in ("design", "plan", "implement", "finish"):
        assert by_phase[phase]["status"] == "done", phase
        assert len(by_phase[phase]["instances"]) == 1
    for phase in ("bootstrap", "setup", "review", "meta"):
        row = by_phase[phase]
        assert row["status"] == "unobserved" and row["instances"] == [] \
            and row["span"] is None, phase       # observed-absence, not fail
    assert steps["order_notes"] == []            # monotone rail, no rework
    inst = by_phase["design"]["instances"][0]
    assert inst["marker"] == "superpowers:brainstorming"
    assert inst["skill"] == "brainstorming" and inst["ordinal"] == 1
    assert inst["event_id"] and inst["ts"] == "2026-05-01T00:00:01+00:00"
    # verification hints: raw-text sweep of the SAME pass (§5.3)
    hints = detail["verification_hints"]
    assert [(h["hint"], h["ok"]) for h in hints] == [
        ("test-observed", True), ("vcs-observed", False)]
    # seq order, ts = the CALL events' stamps (§5.3); ok rides the paired
    # tool_result's boolean verbatim — no exit-code semantics invented
    assert [h["ts"] for h in hints] == ["2026-05-01T00:00:04+00:00",
                                        "2026-05-01T00:00:06+00:00"]
    # steps never touch storage or the record chain (§5.2): one record,
    # no steps/hints columns or keys
    assert len(store.interpretation_history("spw")) == 1
    assert "steps" not in store.latest_interpretation("spw")
    # list rows stay lean (perf honesty): no derivation fields there
    row = client.get("/api/v1/runs", params={"limit": 50}).json()["items"][0]
    assert "steps" not in row and "recognition" not in row


def test_run_detail_wire_steps_content_is_schema_checked(client, store,
                                                         monkeypatch):
    """F-T2-R1 escape-hatch pin (T3): steps rides the REAL schema on the
    REAL wire -- a run whose derivation emits phases[0].status='banana'
    MUST be contract-rejected end-to-end. Re-adding the T2 strip shim
    makes this RED (a stripped payload can never be rejected on the
    status enum). SYNTHETIC mutation of the query-time derivation only;
    stored facts and the record are untouched."""
    post_ok(client, _rail_batch())
    import argus.steps as _steps
    real = _steps.derive_steps

    def banana(events, markers_by_event, workflow):
        out = real(events, markers_by_event, workflow)
        out["phases"][0]["status"] = "banana"
        return out

    monkeypatch.setattr(_steps, "derive_steps", banana)
    detail = client.get("/api/v1/runs/spw").json()
    assert detail["steps"]["phases"][0]["status"] == "banana"  # wire carries it
    with pytest.raises(jsonschema.ValidationError):
        validate("RunDetail", detail)


def test_run_detail_plain_run_derivation_keys_absent(client):
    """Review focus 4/5 + mutation knife (iii): no methodology -> the
    steps/verification_hints keys are ABSENT (never null, never []);
    recognition is always the string projection."""
    ts = "2026-05-02T00:00:0%d+00:00"
    post_ok(client, batch(
        mk_event("pln", 0, kind="run_started", payload={"title": "plain"},
                 ts=ts % 0),
        mk_event("pln", 1, payload={"role": "user", "text": "chat only"},
                 ts=ts % 1),
        mk_event("pln", 2, kind="run_status", payload={"status": "done"},
                 ts=ts % 2)))
    detail = client.get("/api/v1/runs/pln").json()
    validate("RunDetail", detail)
    assert detail["recognition"] == "unrecognized"
    assert "steps" not in detail
    assert "verification_hints" not in detail


def test_run_detail_registered_without_descriptor_keys_absent(client):
    """fakeflow (v0.0.5 T4 fixture): recognized methodology, NO workflow
    descriptor -> degradation to the generic view: steps/hints keys
    absent even though recognition == 'recognized'."""
    ff_register()
    try:
        ts = "2026-05-03T00:00:0%d+00:00"
        post_ok(client, batch(
            mk_event("ffl", 0, kind="run_started", payload={"title": "ff"},
                     ts=ts % 0),
            mk_event("ffl", 1, payload={
                "role": "user", "text": f"under {FAKEFLOW_MARKER} regime"},
                ts=ts % 1),
            mk_event("ffl", 2, kind="run_status",
                     payload={"status": "done"}, ts=ts % 2)))
        detail = client.get("/api/v1/runs/ffl").json()
        assert detail["methodology"] == "fakeflow"
        assert detail["recognition"] == "recognized"
        assert "steps" not in detail
        assert "verification_hints" not in detail
    finally:
        ff_unregister()


def test_run_detail_null_recognition_old_record_falls_back(client, store):
    """§5.4 NULL backfill (#12) + mutation knife (ii): old records (or
    post-ALTER NULLs) are NEVER rewritten by the read — query derives the
    presentation value live from the fact stream."""
    post_ok(client, _rail_batch(run="old"))
    assert store.latest_interpretation("old")["recognition"] == "recognized"
    con = sqlite3.connect(store.path)
    con.execute("UPDATE interpretation SET recognition = NULL")
    con.commit()
    con.close()
    assert store.latest_interpretation("old")["recognition"] is None
    detail = client.get("/api/v1/runs/old").json()
    assert detail["recognition"] == "recognized"   # methodology resolved
    assert "steps" in detail                      # gate rides methodology,
    assert "verification_hints" in detail         #   not the stored value
    assert store.latest_interpretation("old")["recognition"] is None  # read
    # never rewrites: the NULL survives every number of reads
    ts = "2026-05-04T00:00:0%d+00:00"
    post_ok(client, batch(
        mk_event("oldp", 0, kind="run_started", payload={}, ts=ts % 0),
        mk_event("oldp", 1, kind="run_status", payload={"status": "failed"},
                 ts=ts % 1)))
    con = sqlite3.connect(store.path)
    con.execute("UPDATE interpretation SET recognition = NULL"
                " WHERE run_id = 'oldp'")
    con.commit()
    con.close()
    # no record value + no methodology -> the LADDER rides the events
    assert client.get("/api/v1/runs/oldp").json()["recognition"] == \
        "unrecognized"


def test_run_detail_interrupted_arms_read_differently(client):
    """Review focus 3, API twin: live-shaped interrupted SYNTHETIC run ->
    insufficient-evidence; the same interruption in historical folded form
    (run_status failed, what the import path emits) -> unrecognized. The
    asymmetry is the fact stream's, presented as-is."""
    ts = "2026-05-05T00:00:0%d+00:00"
    post_ok(client, batch(                              # SYNTHETIC arms
        mk_event("arm-l", 0, kind="run_started", payload={}, ts=ts % 0),
        mk_event("arm-l", 1, payload={"role": "user", "text": "halted"},
                 ts=ts % 1),
        mk_event("arm-l", 2, kind="run_status",
                 payload={"status": "interrupted"}, ts=ts % 2)))
    post_ok(client, batch(
        mk_event("arm-h", 0, kind="run_started", payload={}, ts=ts % 0),
        mk_event("arm-h", 1, payload={"role": "user", "text": "halted"},
                 ts=ts % 1),
        mk_event("arm-h", 2, kind="run_status",
                 payload={"status": "failed"}, ts=ts % 2)))
    assert client.get("/api/v1/runs/arm-l").json()["recognition"] == \
        "insufficient-evidence"
    assert client.get("/api/v1/runs/arm-h").json()["recognition"] == \
        "unrecognized"


def test_run_detail_steps_see_markers_landed_after_the_record(client, store):
    """Review focus 1 (#6漏洞的刀): a marker batch arriving AFTER the last
    record append must still ride the rail — a record-reading shortcut goes
    RED here. Same-run chronology: record chain stays at 1 (R-B: evidence-
    only drift never appends), yet the review phase lights up."""
    post_ok(client, _rail_batch(run="live"))
    first = store.latest_interpretation("live")
    by_phase = {p["phase"]: p
                for p in client.get("/api/v1/runs/live").json()
                ["steps"]["phases"]}
    assert by_phase["review"]["instances"] == []
    post_ok(client, batch(mk_event(
        "live", 10, kind="tool_call", payload={
            "name": "skill_view",
            "args_excerpt": '{"skill": "superpowers:requesting-code-review"}'},
        ts="2026-05-06T00:00:10+00:00")))
    detail = client.get("/api/v1/runs/live").json()
    by_phase = {p["phase"]: p for p in detail["steps"]["phases"]}
    assert len(by_phase["review"]["instances"]) == 1
    assert by_phase["review"]["status"] == "done"   # owner root, run done
    assert store.latest_interpretation("live")["interpretation_id"] == \
        first["interpretation_id"]                  # no re-judgment
