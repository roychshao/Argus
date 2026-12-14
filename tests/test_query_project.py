"""v0.0.13 (Run Project Grouping, Task 2) — query-layer project derivation.

The project lives in the profile meta (the declaration door is the single
source of truth — Task 1). A run DERIVES its project by joining
``run_profile_bind`` → the on-disk declaration (``get_run_project``);
the run list projects it as an OPTIONAL ``project`` key (absence law:
the key is absent when the source never declared — never null-filled),
filters it via ``list_runs_page(project=...)`` /
``GET /api/v1/runs?project=X``, and ``GET /api/v1/projects`` returns the
distinct sorted project names of the BOUND runs.

The brief's three cases, adapted to the real architecture (the brief's
sample tests were pseudo-code — ``query_runs`` does not exist; the list
face is ``list_runs_page``, and since v0.0.12 the list is full-masked to bound
runs):

  (a) filter by project — two profiles declare different projects, runs
      bind to each: the filtered page carries ONLY the matching run and
      the row carries the derived project;
  (b) profile WITHOUT a project field — the derived project is None and
      the wire row OMITS the key (the repo's absence law; the brief's
      "returns null" maps to derived None + absent key, the same
      discipline ``profile_id``/``duration_ms` ride);
  (c) unbound run — no ``run_profile_bind`` entry → no project. Pinned
      at the derivation function (``get_run_project`` is None), because
      an unbound run never reaches the list at all (full-mask law).

Plus the plan Review Focus edges:
  * nonexistent project filter → empty page, never an error;
  * special characters (``my-project_v2``) ride through verbatim;
  * a GHOST binding (bound id with no on-disk declaration) → no project,
    the binding fact still rides (nothing is fabricated);
  * ``GET /api/v1/projects`` → distinct, sorted, no nulls, no ghosts;
  * the HTTP wire: ``GET /api/v1/runs?project=X`` filters end-to-end.

Empty-string policy (Task 1 review note): ``project = ""`` is RED at the
profile door (prose non-empty law) — ``""`` can never exist in a stored
declaration, so the query layer does NOT normalize; the derivation
returns the declared value verbatim (or None when absent).
"""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.ingest import ingest_events
from argus.backend.query import get_run_project, list_runs_page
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
        "source": {"runtime": "t2-project", "native_id": f"n-{eid[:8]}",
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
        _ev(run_id, 0, "run_started", {"title": title or f"{run_id} t2"},
            ts=ts),
        _ev(run_id, 1, "run_status", {"status": "done"}, ts=end_ts),
    ])


def _bind(store, run_id, profile_id, seq=7,
          ts="2026-12-13T00:00:07+00:00"):
    """Bind a run through the ONE door: an accepted profile_bound event
    records the binding (the run_profile_bind write)."""
    _ingest(store, [_ev(run_id, seq, "profile_bound",
                        {"profile_id": profile_id}, ts=ts)])


def _declare(text, name):
    """Store one profile TOML under $ARGUS_DATA/profiles (the carrier)."""
    d = Path(os.environ["ARGUS_DATA"]) / "profiles"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


#: Declares project = "argus" — the grouping label Task 1 added.
ARGUS_PROF = """
[meta]
version = 2
id = "argus-prof"
stability = "stable"
display_name = "ARGUS"
project = "argus"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"
"""

#: A DIFFERENT project with special characters ("my-project_v2" — the
#: plan Review Focus: prose slot, no pattern, must ride verbatim).
OTHER_PROF = """
[meta]
version = 2
id = "other-prof"
stability = "stable"
display_name = "OTHER"
project = "my-project_v2"

[workflow]
version = 2

[[workflow.nodes]]
id = "build"
label = "Build"
"""

#: NO project field — backward compatibility (the pre-v0.0.13 shape).
NOPROJ_PROF = """
[meta]
version = 2
id = "noproj-prof"
stability = "stable"
display_name = "NOPROJ"

[workflow]
version = 2

[[workflow.nodes]]
id = "plan"
label = "Plan"
"""


# ============================== (a) filter by project ==


def test_list_filters_by_project(store):
    """(a) two profiles declare different projects, one run each: the
    filtered page carries ONLY the matching run, and the row carries
    the derived project verbatim."""
    _declare(ARGUS_PROF, "argus.toml")
    _declare(OTHER_PROF, "other.toml")
    _mk_run(store, "r-argus")
    _mk_run(store, "r-other", ts="2026-12-13T01:00:00+00:00",
            end_ts="2026-12-13T01:00:05+00:00")
    _bind(store, "r-argus", "argus-prof")
    _bind(store, "r-other", "other-prof", ts="2026-12-13T01:00:07+00:00")
    page = list_runs_page(store, project="argus")
    assert [i["run_id"] for i in page["items"]] == ["r-argus"]
    assert page["items"][0]["project"] == "argus"
    # the special-character project filters the same way (Review Focus)
    page2 = list_runs_page(store, project="my-project_v2")
    assert [i["run_id"] for i in page2["items"]] == ["r-other"]
    assert page2["items"][0]["project"] == "my-project_v2"
    # unfiltered: every row carries its OWN derived project
    rows = {i["run_id"]: i.get("project")
            for i in list_runs_page(store)["items"]}
    assert rows == {"r-argus": "argus", "r-other": "my-project_v2"}


def test_filter_nonexistent_project_returns_empty_page(store):
    """Plan Review Focus: a filter value no run carries answers an EMPTY
    page — never an error, never a fallthrough to all runs."""
    _declare(ARGUS_PROF, "argus.toml")
    _mk_run(store, "r-argus")
    _bind(store, "r-argus", "argus-prof")
    page = list_runs_page(store, project="nonexistent")
    assert page["items"] == []
    assert page["next_cursor"] is None


# ============================== (b) no project declared ==


def test_bound_profile_without_project_omits_the_key(store):
    """(b) the brief's "returns null" case in the repo's absence-law
    shape: the derived project is None AND the wire row OMITS the key
    (the same discipline profile_id/duration_ms ride — never null-fill,
    never fabricate). The binding fact itself still rides."""
    _declare(NOPROJ_PROF, "noproj.toml")
    _mk_run(store, "r-noproj")
    _bind(store, "r-noproj", "noproj-prof")
    assert get_run_project(store, "r-noproj") is None
    item, = list_runs_page(store)["items"]
    assert item["run_id"] == "r-noproj"
    assert item["profile_id"] == "noproj-prof"    # the binding fact
    assert "project" not in item                  # absent, never null


# ============================== (c) unbound / ghost ==


def test_unbound_and_ghost_runs_have_no_project(store):
    """(c) the brief's unbound case, pinned at the derivation level (an
    unbound run never reaches the full-mask list) + the ghost-binding edge:
    bound to a profile id NO on-disk declaration matches → no project,
    the binding fact rides (nothing is fabricated — the iron law)."""
    _declare(ARGUS_PROF, "argus.toml")
    _mk_run(store, "r-unbound")
    _mk_run(store, "r-ghost")
    _bind(store, "r-ghost", "ghost-prof")
    assert get_run_project(store, "r-unbound") is None
    assert get_run_project(store, "r-ghost") is None
    items = {i["run_id"]: i for i in list_runs_page(store)["items"]}
    assert "r-unbound" not in items               # full-mask: hidden from list
    assert items["r-ghost"]["profile_id"] == "ghost-prof"
    assert "project" not in items["r-ghost"]


# ============================== the /projects face ==


def test_projects_endpoint_lists_distinct_sorted_no_nulls(client, store):
    """GET /api/v1/projects — the distinct sorted project names of the
    BOUND runs: no nulls (a no-project profile contributes nothing), no
    ghosts (an unresolvable binding contributes nothing), duplicates
    collapse (two runs of one project -> one entry)."""
    _declare(ARGUS_PROF, "argus.toml")
    _declare(OTHER_PROF, "other.toml")
    _declare(NOPROJ_PROF, "noproj.toml")
    _mk_run(store, "p-a1")
    _mk_run(store, "p-a2", ts="2026-12-13T01:00:00+00:00",
            end_ts="2026-12-13T01:00:05+00:00")
    _mk_run(store, "p-other", ts="2026-12-13T02:00:00+00:00",
            end_ts="2026-12-13T02:00:05+00:00")
    _mk_run(store, "p-noproj", ts="2026-12-13T03:00:00+00:00",
            end_ts="2026-12-13T03:00:05+00:00")
    _mk_run(store, "p-ghost", ts="2026-12-13T04:00:00+00:00",
            end_ts="2026-12-13T04:00:05+00:00")
    _bind(store, "p-a1", "argus-prof")
    _bind(store, "p-a2", "argus-prof", ts="2026-12-13T01:00:07+00:00")
    _bind(store, "p-other", "other-prof", ts="2026-12-13T02:00:07+00:00")
    _bind(store, "p-noproj", "noproj-prof", ts="2026-12-13T03:00:07+00:00")
    _bind(store, "p-ghost", "ghost-prof", ts="2026-12-13T04:00:07+00:00")
    res = client.get("/api/v1/projects")
    assert res.status_code == 200, res.text
    body = res.json()
    # distinct + sorted, no nulls, no ghosts, duplicates collapsed
    assert body == {"projects": ["argus", "my-project_v2"]}


def test_projects_endpoint_empty_corpus_is_an_empty_list(client, store):
    """Empty corpus (missing-dir = empty-set discipline): no runs -> empty list,
    never an error."""
    res = client.get("/api/v1/projects")
    assert res.status_code == 200, res.text
    assert res.json() == {"projects": []}


# ============================== the HTTP wire ==


def test_http_runs_project_filter(client, store):
    """GET /api/v1/runs?project=X — the wire-level filter: only the
    matching run comes back, and its row carries the project."""
    _declare(ARGUS_PROF, "argus.toml")
    _declare(OTHER_PROF, "other.toml")
    _mk_run(store, "h-argus")
    _mk_run(store, "h-other", ts="2026-12-13T01:00:00+00:00",
            end_ts="2026-12-13T01:00:05+00:00")
    _bind(store, "h-argus", "argus-prof")
    _bind(store, "h-other", "other-prof", ts="2026-12-13T01:00:07+00:00")
    res = client.get("/api/v1/runs", params={"project": "argus"})
    assert res.status_code == 200, res.text
    body = res.json()
    assert [i["run_id"] for i in body["items"]] == ["h-argus"]
    assert body["items"][0]["project"] == "argus"
    # a filter value nothing carries: empty page, still 200 (Review Focus)
    empty = client.get("/api/v1/runs", params={"project": "nope"})
    assert empty.status_code == 200
    assert empty.json()["items"] == []
