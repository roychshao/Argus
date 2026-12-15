"""Task 4 (run-carries-a-profile, v0.0.12) — the QUERY cut, red-first.

The four brief cases, plus the edges the cut must not break:

  (a) full-mask (Roy's call): a store with one bound + one unbound run —
      ``list_runs_page`` returns ONLY the bound run. Unbound runs are
      hidden from the list; their events stay in storage (the anti-goal:
      the filter never deletes data — a direct run-detail URL still
      answers).
  (b) the bound run's summary carries ``profile_id`` — the run's OWN
      binding (additive OPTIONAL key, contract amendment v0.0.12).
  (c) ``run_detail(bound_run)`` shows the bound profile's meta — the
      run's OWN bound Profile resolved from the on-disk declarations,
      NOT the global first-valid-by-id fallback (the Q4 law: the Profile
      a run shows is the one THIS run bound, even when another declared
      profile sorts first by id).
  (d) ``run_detail(unbound_run)`` returns a detail with NO profile_meta
      (absent, not fake) and does NOT raise — the sane empty state for
      a hand-typed ``#/run/<id>`` of a still-unbound run. Iron law:
      absence means the source never said; never fabricate a binding.

Edges this file also pins:
  * a run bound to a profile id that NO on-disk declaration matches
    (the TOML was deleted/invalid): the binding is a fact the source
    said -> ``profile_id`` rides; the declared faces stay absent (the
    declaration is missing — None==NOT-DECLARED law);
  * the keyset-pagination spine survives the swap to bound_run_ids()
    (same MIN(occurred_at)/run_id order, bound-only);
  * the HTTP wire: GET /api/v1/runs lists bound runs only; a direct
    GET of an unbound (existing) run answers 200 facts-only; a GET of
    a run that never existed stays 404 run-not-found.
"""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.ingest import ingest_events
from argus.backend.query import list_runs_page, run_detail, run_exists
from argus.backend.sse import EventBus
from argus.backend.storage import Store
from argus.events import new_event_id


@pytest.fixture(autouse=True)
def _isolated_argus_data(tmp_path, monkeypatch):
    """declared TOML lookups never escape into the repo working dir."""
    monkeypatch.setenv("ARGUS_DATA", str(tmp_path / "data"))


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "argus.db")
    yield s
    s.close()


@pytest.fixture
def client(store):
    with TestClient(create_app(store, EventBus())) as c:
        yield c


def _ev(run, seq, kind="message", payload=None, ts=None, worker_id=None):
    """A valid canonical wire event (the ONE door's input shape)."""
    eid = new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    trace = {"run_id": run}
    if worker_id is not None:
        trace["worker_id"] = worker_id
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-12-13T00:00:00+00:00",
        "source": {"runtime": "t4-carrier", "native_id": f"n-{eid[:8]}",
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": trace, "seq": seq, "kind": kind,
        "payload": payload,
    }


def _ingest(store, events):
    status, body = ingest_events(store, {"events": events,
                                         "origin": "live"})
    assert status == 200, body
    return body


def _mk_run(store, run_id, *, ts="2026-12-13T00:00:00+00:00",
             end_ts="2026-12-13T00:00:05+00:00", title=None):
    """ONE minimal run: run_started + terminal run_status."""
    _ingest(store, [
        _ev(run_id, 0, "run_started", {"title": title or f"{run_id} t4"},
            ts=ts),
        _ev(run_id, 1, "run_status", {"status": "done"}, ts=end_ts),
    ])


def _bind(store, run_id, profile_id, seq=7,
          ts="2026-12-13T00:00:07+00:00"):
    """Bind a run through the ONE door: an accepted profile_bound event
    records the binding (Task 3's write)."""
    _ingest(store, [_ev(run_id, seq, "profile_bound",
                        {"profile_id": profile_id}, ts=ts)])


def _declare(text, name):
    """Store one profile TOML under $ARGUS_DATA/profiles (the carrier)."""
    d = Path(os.environ["ARGUS_DATA"]) / "profiles"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


#: A valid v2 declaration (meta + workflow graph) — the resolver source.
PROBE_A = """
[meta]
version = 2
id = "aaa-prof"
stability = "stable"
display_name = "AAA"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"
"""

#: The SECOND declaration — sorts AFTER aaa-prof by meta.id. A run bound
#: to THIS id must show THIS profile, never the first-by-id fallback.
PROBE_Z = """
[meta]
version = 2
id = "zzz-prof"
stability = "stable"
display_name = "ZZZ"
description = "the run's own binding"

[workflow]
version = 2

[[workflow.nodes]]
id = "implement"
label = "Implement"
"""

#: Task 5 (explicit-run-lifecycle): the INNER declaration a WORKER binds
#: — two phases + one sequential edge, the declared structure the
#: worker's `inner_meta` mirrors (phases/edges present).
INNER_PROBE = """
[meta]
version = 2
id = "inner-prof"
stability = "stable"
display_name = "INNER"

[workflow]
version = 2

[[workflow.nodes]]
id = "explore"
label = "Explore"

[[workflow.nodes]]
id = "build"
label = "Build"

[[workflow.edges]]
from = "explore"
to = "build"
kind = "sequential"
"""


def _mk_worker_run(store, run_id, wid, *,
                   ts="2026-12-13T00:00:00+00:00",
                   end_ts="2026-12-13T00:00:05+00:00"):
    """ONE run with ONE worker group: root start/status + the worker's
    spawn/status (trace.worker_id carries the group identity — the
    worker entry's session_id == the worker_id, per the collector)."""
    _ingest(store, [
        _ev(run_id, 0, "run_started", {"title": f"{run_id} t5"}, ts=ts),
        _ev(run_id, 1, "worker_spawned", {"goal_excerpt": "inner work"},
            ts=ts, worker_id=wid),
        _ev(run_id, 2, "worker_status", {"status": "done"}, ts=end_ts,
            worker_id=wid),
        _ev(run_id, 3, "run_status", {"status": "done"}, ts=end_ts),
    ])


def _bind_worker(store, run_id, wid, profile_id, seq=9,
                 ts="2026-12-13T00:00:09+00:00"):
    """Bind a WORKER through the ONE door: a profile_bound event
    CARRYING trace.worker_id records the inner binding (Task 4's ingest
    route — the write Task 5's read plane consumes)."""
    _ingest(store, [_ev(run_id, seq, "profile_bound",
                        {"profile_id": profile_id}, ts=ts, worker_id=wid)])


def _worker_of(d, wid):
    """The worker projection whose session_id is `wid`."""
    stage, = (s for s in d["stages"]
              if s["worker"]["session_id"] == wid)
    return stage["worker"]


# ============================== (a)+(b) full-mask list + profile_id ==


def test_list_runs_page_hides_unbound_runs_full_screen(store):
    """(a) full-mask: one bound + one unbound run -> the list returns ONLY
    the bound run. The unbound run's events stay in storage (the filter
    hides the VIEW, never the data)."""
    _mk_run(store, "r-bound")
    _mk_run(store, "r-unbound")
    _bind(store, "r-bound", "aaa-prof")
    page = list_runs_page(store)
    assert [i["run_id"] for i in page["items"]] == ["r-bound"]
    # the hidden run is still real: its events remain queryable
    assert run_exists(store, "r-unbound")
    assert store.profile_bound_for("r-unbound") is None


def test_bound_summary_carries_the_runs_own_profile_id(store):
    """(b) the bound run's RunSummary carries profile_id — the run's
    OWN binding (additive OPTIONAL key)."""
    _mk_run(store, "r-bound")
    _bind(store, "r-bound", "zzz-prof")
    item, = list_runs_page(store)["items"]
    assert item["run_id"] == "r-bound"
    assert item["profile_id"] == "zzz-prof"


# ============================== (c) per-run run_detail ==


def test_run_detail_shows_the_runs_own_bound_profile(store):
    """(c) run_detail(bound_run) shows the bound profile's meta — the
    run's OWN binding, NOT the global first-valid-by-id: two declared
    profiles (aaa-prof sorts first), the run bound to zzz-prof -> the
    wire shows zzz-prof (the Q4 law)."""
    _declare(PROBE_A, "aaa.toml")
    _declare(PROBE_Z, "zzz.toml")
    _mk_run(store, "r-bound")
    _bind(store, "r-bound", "zzz-prof")
    d = run_detail(store, "r-bound")
    assert d["profile_id"] == "zzz-prof"
    assert d["profile_meta"]["id"] == "zzz-prof"
    assert d["profile_meta"]["display_name"] == "ZZZ"
    assert d["profile_meta"]["description"] == "the run's own binding"
    # the run's OWN declared graph rides (verbatim projection)
    assert d["steps"]["graph"]["nodes"] == [
        {"id": "implement", "label": "Implement"}]


# ============================== (d) unbound empty state ==


def test_run_detail_of_unbound_run_is_a_sane_empty_state(store):
    """(d) run_detail(unbound_run) does NOT raise and carries NO
    profile face — even WITH a valid declaration on disk (the old
    global binding would have shown it; the per-run law must not).
    Absent, never fake: iron law — the source never said."""
    _declare(PROBE_A, "aaa.toml")
    _mk_run(store, "r-unbound")
    d = run_detail(store, "r-unbound")          # must not raise
    assert "profile_meta" not in d
    assert "steps" not in d
    assert "profile_id" not in d
    # the facts face stays intact (the run is real, just unbound)
    assert d["run_id"] == "r-unbound"
    assert d["title"] == "r-unbound t4"
    assert d["stages"]


# ============================== the unresolved-binding edge ==


def test_bound_but_unresolved_profile_keeps_the_binding_fact(store):
    """A run bound to a profile id NO on-disk declaration matches (the
    TOML gone/invalid): the binding is a fact the source said ->
    profile_id rides (list AND detail); the declared faces stay absent
    (None==NOT-DECLARED — nothing is fabricated)."""
    _declare(PROBE_A, "aaa.toml")
    _mk_run(store, "r-ghost")
    _bind(store, "r-ghost", "ghost-prof")
    d = run_detail(store, "r-ghost")            # must not raise
    assert d["profile_id"] == "ghost-prof"      # the binding fact
    assert "profile_meta" not in d              # no declaration -> no face
    assert "steps" not in d
    # the list side: bound (storage join) -> listed, id rides
    item, = list_runs_page(store)["items"]
    assert item["run_id"] == "r-ghost"
    assert item["profile_id"] == "ghost-prof"


# ============================== pagination spine sanity ==


def test_list_paginates_over_the_bound_spine(store):
    """The keyset-pagination spine survives the swap to bound_run_ids():
    same MIN(occurred_at)/run_id order, bound-only, cursor walk lands
    every bound run exactly once."""
    _mk_run(store, "r-two", ts="2026-12-13T01:00:00+00:00",
            end_ts="2026-12-13T01:00:05+00:00")
    _mk_run(store, "r-one")
    _bind(store, "r-one", "aaa-prof")
    _bind(store, "r-two", "aaa-prof", ts="2026-12-13T01:00:07+00:00")
    _mk_run(store, "r-hidden")                  # unbound: never paged
    page1 = list_runs_page(store, limit=1)
    assert [i["run_id"] for i in page1["items"]] == ["r-one"]
    assert page1["next_cursor"] is not None
    page2 = list_runs_page(store, limit=1,
                           cursor=_decode(page1["next_cursor"]))
    assert [i["run_id"] for i in page2["items"]] == ["r-two"]
    assert page2["next_cursor"] is None


def _decode(cursor):
    from argus.backend.query import decode_cursor
    return decode_cursor(cursor)


# ============================== the HTTP wire ==


def test_http_wire_full_screen_and_unbound_empty_state(client, store):
    """The wire level: GET /api/v1/runs lists bound runs only; a direct
    GET of an unbound (existing) run answers 200 facts-only (the sane
    empty state — never a crash, never a fake profile); a GET of a run
    that never existed stays 404 run-not-found."""
    _declare(PROBE_A, "aaa.toml")
    _mk_run(store, "h-bound")
    _mk_run(store, "h-unbound")
    _bind(store, "h-bound", "aaa-prof")
    res = client.get("/api/v1/runs")
    assert res.status_code == 200
    assert [i["run_id"] for i in res.json()["items"]] == ["h-bound"]
    assert res.json()["items"][0]["profile_id"] == "aaa-prof"
    # the direct unbound URL: 200, facts only, no profile face
    d = client.get("/api/v1/runs/h-unbound")
    assert d.status_code == 200, d.text
    body = d.json()
    assert body["run_id"] == "h-unbound"
    assert "profile_meta" not in body
    assert "steps" not in body
    assert "profile_id" not in body
    # a run that never existed: the standing 404 law
    gone = client.get("/api/v1/runs/no-such-run")
    assert gone.status_code == 404
    assert gone.json()["error"]["code"] == "run-not-found"


# ========== Task 5 (explicit-run-lifecycle): workers carry their
# ========== inner profile face (the read plane; red-first) ==========


def test_bound_worker_carries_the_inner_profile_face(store):
    """(a) a worker bound to an inner profile -> its stage entry carries
    `profile_id` + `inner_meta` — the run-level profile face's SAME
    shape (profile_meta + steps), so the frontend projector renders it
    unchanged. Phases (nodes) + edges ride the declared graph. The
    phase<->worker mapping is NOT derived here (query-time law: the
    frontend projector derives it from events)."""
    _declare(INNER_PROBE, "inner.toml")
    _mk_worker_run(store, "r-w", "w")
    _bind_worker(store, "r-w", "w", "inner-prof")
    d = run_detail(store, "r-w")
    worker = _worker_of(d, "w")
    assert worker["profile_id"] == "inner-prof"
    inner = worker["inner_meta"]
    # SAME shape as the run-level profile face: profile_meta + steps
    assert inner["profile_meta"]["id"] == "inner-prof"
    assert inner["profile_meta"]["display_name"] == "INNER"
    graph = inner["steps"]["graph"]
    assert graph["nodes"] == [{"id": "explore", "label": "Explore"},
                              {"id": "build", "label": "Build"}]
    assert graph["edges"] == [{"from": "explore", "to": "build",
                               "kind": "sequential"}]
    # the binding is PER-WORKER: the run never bound (no run-level
    # profile_bound) -> no run-level face; the MAIN worker carries
    # neither key (absent, never fake)
    assert "profile_id" not in d
    main = _worker_of(d, "r-w")
    assert "profile_id" not in main
    assert "inner_meta" not in main


def test_unbound_worker_carries_no_inner_face(store):
    """(b) an unbound worker -> BOTH fields absent (None==NOT-DECLARED
    law) even WITH a valid inner declaration on disk; no crash. Iron
    law: absence means the source never said; never fabricate."""
    _declare(INNER_PROBE, "inner.toml")
    _mk_worker_run(store, "r-u", "w")
    d = run_detail(store, "r-u")              # must not raise
    worker = _worker_of(d, "w")
    assert "profile_id" not in worker
    assert "inner_meta" not in worker
    # the run-level face is absent too (the run never bound)
    assert "profile_id" not in d


def test_run_level_face_is_untouched_by_worker_faces(store):
    """(c) the run-level face is untouched: the first-wins RUN binding
    still renders next to a worker's inner face — both faces ride side
    by side, each from its OWN binding (run_profile_bind /
    worker_profile_bind)."""
    _declare(PROBE_A, "aaa.toml")
    _declare(INNER_PROBE, "inner.toml")
    _mk_worker_run(store, "r-both", "w")
    _bind(store, "r-both", "aaa-prof")              # run-level binding
    _bind_worker(store, "r-both", "w", "inner-prof")
    d = run_detail(store, "r-both")
    assert d["profile_id"] == "aaa-prof"            # run-level: unchanged
    assert d["profile_meta"]["id"] == "aaa-prof"
    assert d["steps"]["graph"]["nodes"] == [
        {"id": "design", "label": "Design"}]
    worker = _worker_of(d, "w")
    assert worker["profile_id"] == "inner-prof"     # worker: its own face
    assert worker["inner_meta"]["profile_meta"]["id"] == "inner-prof"


def test_worker_bound_but_unresolved_keeps_the_binding_fact(store):
    """The worker mirror of the run-level unresolved edge: a worker
    bound to an id NO on-disk declaration matches (the TOML
    gone/invalid) -> `profile_id` rides (the binding is a fact the
    source said); `inner_meta` stays absent (the declaration is
    missing — nothing is fabricated, the iron law)."""
    _declare(INNER_PROBE, "inner.toml")
    _mk_worker_run(store, "r-gw", "w")
    _bind_worker(store, "r-gw", "w", "ghost-prof")
    d = run_detail(store, "r-gw")            # must not raise
    worker = _worker_of(d, "w")
    assert worker["profile_id"] == "ghost-prof"     # the binding fact
    assert "inner_meta" not in worker                # no declaration


#: A declaration WITHOUT the display_name slot — the fallback must
#: stay silent (absence law: the source never said -> None).
PROBE_PLAIN = """
[meta]
version = 2
id = "plain-prof"
stability = "stable"

[workflow]
version = 2

[[workflow.nodes]]
id = "work"
label = "Work"
"""


def _mk_run_no_title(store, run_id, *,
                     ts="2026-12-13T00:00:00+00:00",
                     end_ts="2026-12-13T00:00:05+00:00"):
    """A run whose run_started carries NO title — the hermes one-shot
    face: the session hook gives no title, the payload stays empty."""
    _ingest(store, [
        _ev(run_id, 0, "run_started", {}, ts=ts),
        _ev(run_id, 1, "run_status", {"status": "done"}, ts=end_ts),
    ])


def test_title_falls_back_to_bound_display_name(store):
    """Knife fix (Roy 12/15, dashboard-confusion #1 — runs all showed
    "Untitled"): a run the runtime never titled falls back to its bound
    profile's DECLARED display_name — the SAME run_profile_bind ->
    declaration join get_run_project uses. Declared prose is a fact the
    source said; the fallback fabricates nothing."""
    _declare(PROBE_A, "aaa.toml")               # display_name = "AAA"
    _mk_run_no_title(store, "r-tfb")
    _bind(store, "r-tfb", "aaa-prof")
    d = run_detail(store, "r-tfb")
    assert d["title"] == "AAA"


def test_event_title_still_wins_over_the_fallback(store):
    """The runtime's OWN title (when it emits one) keeps priority —
    the fallback only fills the None face."""
    _declare(PROBE_A, "aaa.toml")
    _mk_run(store, "r-tfw", title="runtime said it")
    _bind(store, "r-tfw", "aaa-prof")
    d = run_detail(store, "r-tfw")
    assert d["title"] == "runtime said it"


def test_title_fallback_never_fabricates(store):
    """Absence law: an unbound run, and a bound declaration WITHOUT the
    display_name slot -> title stays None (the web shows its honest
    "Untitled"; nothing is invented)."""
    _mk_run_no_title(store, "r-unbound-nt")     # no binding at all
    assert run_detail(store, "r-unbound-nt")["title"] is None
    _declare(PROBE_PLAIN, "plain.toml")         # no display_name slot
    _mk_run_no_title(store, "r-plain")
    _bind(store, "r-plain", "plain-prof")
    assert run_detail(store, "r-plain")["title"] is None
