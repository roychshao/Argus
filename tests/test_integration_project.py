"""v0.0.13 (Run Project Grouping, Task 3) — end-to-end project filtering.

The integration knife: a profile DECLARES ``project`` (Task 1's door), a
run BINDS to it, and the query layer's derivation (Task 2) carries the
project through BOTH the ``list_runs_page(project=...)`` call and the
HTTP wire (``GET /api/v1/runs?project=X`` / ``GET /api/v1/projects``).

The brief's sample test was pseudo-code (``list_runs_page(store,
project=...)`` returns the page dict, not a bare list — and since
v0.0.12 the list is full-masked to BOUND runs), so this file pins the real
shape: bound runs only, page dict, optional-key absence law.

Case matrix (the plan's Task 3 acceptance, at the integration level):

  1. filter — one bound run under project "test-project": the filtered
     page carries exactly it, row carries the derived project;
  2. unfiltered — the same run comes back with no project param;
  3. backward compat — a profile WITHOUT the project field keeps
     working (the row OMITS the key: absent-never-null wire discipline,
     Task 2 review note);
  4. HTTP end-to-end — the same flow through the FastAPI wire, plus
     ``GET /api/v1/projects`` returning the wrapped roster shape
     ({"projects": [...]}, Task 2 review note 1) for the UI dropdown.
"""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from argus.backend.app import create_app
from argus.backend.ingest import ingest_events
from argus.backend.query import list_runs_page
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


def _ev(run, seq, kind="message", payload=None, ts=None):
    """A valid canonical wire event (the ONE door's input shape)."""
    eid = new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-12-13T00:00:00+00:00",
        "source": {"runtime": "t3-integration", "native_id": f"n-{eid[:8]}",
                   "native_type": kind, "raw_ref": f"raw://live/{eid}"},
        "trace": {"run_id": run}, "seq": seq, "kind": kind,
        "payload": payload,
    }


def _ingest(store, events):
    status, body = ingest_events(store, {"events": events,
                                         "origin": "live"})
    assert status == 200, body
    return body


def _mk_run(store, run_id, *, ts="2026-12-13T00:00:00+00:00",
             end_ts="2026-12-13T00:00:05+00:00"):
    """ONE minimal run: run_started + terminal run_status."""
    _ingest(store, [
        _ev(run_id, 0, "run_started", {"title": f"{run_id} t3"}, ts=ts),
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


#: The brief's test-project profile — project declared at the meta door.
PROJ_PROF = """
[meta]
version = 2
id = "test-prof"
stability = "stable"
display_name = "TEST"
project = "test-project"

[workflow]
version = 2

[[workflow.nodes]]
id = "build"
label = "Build"
"""

#: Backward-compat profile: NO project field (the pre-v0.0.13 shape).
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


def test_integration_project_filtering(store):
    """End-to-end: profile with project → query → filter."""
    _declare(PROJ_PROF, "test-project.toml")
    # Create run bound to this profile
    _mk_run(store, "r-tp")
    _bind(store, "r-tp", "test-prof")

    # Query with filter
    runs = list_runs_page(store, project="test-project")["items"]
    assert len(runs) == 1
    assert runs[0]["run_id"] == "r-tp"
    assert runs[0]["project"] == "test-project"

    # Query without filter
    all_runs = list_runs_page(store)["items"]
    assert len(all_runs) == 1
    assert all_runs[0]["project"] == "test-project"


def test_integration_no_project_profile_still_works(store):
    """Backward compat (global constraint): a profile WITHOUT the
    project field keeps working — the derived project is None and the
    row OMITS the key (absent-never-null, Task 2 review note 2); the
    unfiltered list still carries the bound run."""
    _declare(NOPROJ_PROF, "noproj.toml")
    _mk_run(store, "r-np")
    _bind(store, "r-np", "noproj-prof")
    item, = list_runs_page(store)["items"]
    assert item["run_id"] == "r-np"
    assert "project" not in item          # absent, never null
    # a project filter this run cannot match: empty page, never an error
    assert list_runs_page(store, project="test-project")["items"] == []


def test_integration_http_wire_and_roster(client, store):
    """The same flow across the HTTP wire: GET /api/v1/runs?project=X
    filters end-to-end, and GET /api/v1/projects answers the wrapped
    roster shape {"projects": [...]} the UI dropdown consumes (Task 2
    review note 1 — NOT a bare array)."""
    _declare(PROJ_PROF, "test-project.toml")
    _declare(NOPROJ_PROF, "noproj.toml")
    _mk_run(store, "r-tp")
    _mk_run(store, "r-np", ts="2026-12-13T01:00:00+00:00",
            end_ts="2026-12-13T01:00:05+00:00")
    _bind(store, "r-tp", "test-prof")
    _bind(store, "r-np", "noproj-prof", ts="2026-12-13T01:00:07+00:00")

    res = client.get("/api/v1/runs", params={"project": "test-project"})
    assert res.status_code == 200, res.text
    body = res.json()
    assert [i["run_id"] for i in body["items"]] == ["r-tp"]
    assert body["items"][0]["project"] == "test-project"

    roster = client.get("/api/v1/projects")
    assert roster.status_code == 200, roster.text
    assert roster.json() == {"projects": ["test-project"]}