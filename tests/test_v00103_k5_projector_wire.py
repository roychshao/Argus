"""v0.0.10.3 K5 — the projector wire faces: `steps.reserved_groups`
(§4c migration: the frontend literal groups moved to the profile side)
+ the §4a view_hints ACTIVATION (the door closes the vocabulary) + the
dark legs. 12/12 full-cut REWRITE (Roy ruling):

  * the registration machinery + runtimes_registry are CUT — the
    declared profiles are read from $ARGUS_DATA/profiles/*.toml.
    v0.0.12 (run-carries-a-profile, Task 4): the binding is PER-RUN —
    each run carries the profile id it bound (a `profile_bound` event
    through the ingest door -> run_profile_bind), and run_detail shows
    the run's OWN bound profile (NO global fallback; the projector
    input still carries NO identity field — the structural law, pinned
    below);
  * reserved_groups rides INSIDE steps with the declared group names —
    the key gates on its OWN declaration (never null/empty degradation);
    a meta-only declaration projects reserved_groups WITHOUT a graph
    (and profile_meta stays ABSENT — it rides the graph);
  * §4a activation: view_hints rows are TABLES with CLOSED keys, every
    value inside the domains.py vocabulary (single source — the frontend
    projector consumes the declared values and never re-types them);
    loose scalar rows are the retired v1 placeholder: tolerated in v1,
    RED in v2;
  * DARK: empty/missing dir == missing-dir = empty-set — facts-only wire; invalid
    declarations are skipped honestly; the golden pin rides the
    REGENERATED harness (the full-cut wire cut moved the digest once —
    expected per Roy's ruling).

The old built-in v1 dark legs (superpowers/hermes-kanban) are CUT with
the built-ins: there is no registration table, no built-in profile, and
no per-run methodology gate left to darken.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from argus import profiles as P
from argus.backend.app import create_app
from argus.backend.query import _declared_profile, _declared_profiles, \
    _profile_meta, _reserved_groups
from argus.backend.storage import Store
from argus.backend.sse import EventBus
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]

#: the committed wire-golden pin the dark leg must reproduce byte-for-byte
#: (§9-K3/K5 dark law; docs/evidence/v0104-profilespec/golden-run).
GOLDEN_PIN = (ROOT / "docs" / "evidence" / "v0104-profilespec" / "golden-run"
              / "GOLDEN.sha256")
GOLDEN_HARNESS = ROOT / "docs" / "evidence" / "v010-m2" / "golden_wire.py"

DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml")
                     .read_text(encoding="utf-8"))
Schemas = DOC["components"]["schemas"]


def validate(name, payload):
    import jsonschema
    schema = {"$ref": f"#/components/schemas/{name}",
              "components": DOC["components"]}
    jsonschema.Draft202012Validator(schema).validate(payload)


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


def mk_event(run="r1", seq=0, kind="message", payload=None, eid=None,
             ts=None, runtime="k5-carrier"):
    eid = eid or new_event_id()
    if payload is None:
        payload = {"role": "user", "text": f"event {seq}"}
    return {
        "event_id": eid,
        "occurred_at": ts or "2026-01-01T00:00:00+00:00",
        "source": {"runtime": runtime, "native_id": f"n-{eid[:8]}",
                   "native_type": "message",
                   "raw_ref": f"raw://live/{eid}"},
        "trace": {"run_id": run}, "seq": seq, "kind": kind, "payload": payload,
    }


def post_run(client, run_id, profile_id=None):
    """Ingest ONE minimal run — plain facts.

    v0.0.12 (run-carries-a-profile, Task 4): a run shows its declared
    faces only when BOUND — `profile_id` appends a `profile_bound`
    event through the SAME door (the collector's binding transport;
    Task 3 records it). profile_id None == the unbound run (the
    declared faces stay absent — the sane empty state)."""
    evs = [
        mk_event(run=run_id, seq=0, kind="run_started",
                 payload={"title": f"{run_id} rail"},
                 ts="2026-12-12T00:00:00+00:00"),
        mk_event(run=run_id, seq=1, kind="tool_call",
                 payload={"name": "terminal", "args_excerpt": "ls"},
                 ts="2026-12-12T00:00:01+00:00"),
        mk_event(run=run_id, seq=2, kind="run_status",
                 payload={"status": "done"}, ts="2026-12-12T00:00:02+00:00"),
    ]
    if profile_id is not None:
        evs.append(mk_event(run=run_id, seq=3, kind="profile_bound",
                             payload={"profile_id": profile_id},
                             ts="2026-12-12T00:00:03+00:00"))
    res = client.post("/ingest", json={"events": evs, "origin": "live"})
    assert res.status_code == 200, res.text
    return res.json()


# ------------------------------------------------------- the v2 test profile --

#: A two-block v2 profile (meta + workflow ONLY) declaring BOTH K5 faces:
#: the workflow graph (K4 face, rides) + reserved_groups/view_hints (the
#: §4c/§4a declaration faces). Passes validate()/L1-L10 at the door.
PROBE_TOML = """
[meta]
version = 2
id = "k5-probe"
stability = "stable"
display_name = "K5 Probe"
description = "K5 projector observation-plane probe — minimal v2 profile."
reserved_groups = ["bootstrap", "meta"]

[[meta.view_hints]]
lane_by = "worker"
layout = "dag"
tone = "ok-first"
emphasize = ["design", "finish"]

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"

[[workflow.nodes]]
id = "implement"

[[workflow.nodes]]
id = "finish"

[[workflow.edges]]
from = "design"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "implement"
to = "finish"
kind = "sequential"
"""


def _declare(text, name="k5-probe.toml", data=None):
    d = (data or Path(os.environ["ARGUS_DATA"])) / "profiles"
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text(text, encoding="utf-8")
    return p


def _v2_profile(pid="k5-probe", **meta_kw):
    """The dataclass builder (the DOOR tests never touch the wire)."""
    meta_kw.setdefault("stability", "stable")
    meta_kw.setdefault("display_name", "K5 Probe")
    meta_kw.setdefault("description", "K5 projector observation-plane probe — minimal v2 profile.")
    meta_kw.setdefault("reserved_groups", ("bootstrap", "meta"))
    meta_kw.setdefault("view_hints", (
        {"lane_by": "worker", "layout": "dag", "tone": "ok-first",
         "emphasize": ["design", "finish"]},))
    return P.Profile(
        meta=P.MetaBlock(version=2, id=pid, **meta_kw),
        workflow=P.WorkflowBlock(
            version=2,
            nodes=({"id": "design", "label": "Design"}, {"id": "implement"},
                   {"id": "finish"}),
            edges=({"from": "design", "to": "implement",
                    "kind": "sequential"},
                   {"from": "implement", "to": "finish",
                    "kind": "sequential"})))


# ============================== 1. positive — declared == on the wire ==


def test_declared_reserved_groups_open_the_key_on_the_wire(client):
    """(a) WITH a declaration on disk carrying meta.reserved_groups AND
    the run BOUND to it (v0.0.12 Task 4 per-run binding): the
    key rides INSIDE steps (the rail's data home) with the declared
    group names — and the whole detail validates against the RE-PINNED
    schema."""
    _declare(PROBE_TOML)
    post_run(client, "k5run", profile_id="k5-probe")
    detail = client.get("/api/v1/runs/k5run").json()
    validate("RunDetail", detail)
    assert "steps" in detail
    # §12 tuple law + verbatim restatement (declaration fidelity)
    assert detail["steps"]["reserved_groups"] == ["bootstrap", "meta"]
    # the K4 faces keep riding (graph + minimal profile_meta)
    assert "graph" in detail["steps"]
    assert detail["profile_meta"]["id"] == "k5-probe"
    # the CUT faces leave zero trace
    for gone in ("methodology", "recognition", "dev_activity",
                 "sdd_evidence", "verification", "relations", "artifacts",
                 "rework", "interpretation"):
        assert gone not in detail, gone


def test_reserved_groups_projection_is_json_native(client):
    """§12 tuple law: the declared slot never rides the wire as a Python
    tuple — _json_native emits a plain list (json round-trips)."""
    _declare(PROBE_TOML)
    post_run(client, "k5run2", profile_id="k5-probe")
    detail = client.get("/api/v1/runs/k5run2").json()
    rg = detail["steps"]["reserved_groups"]
    assert isinstance(rg, list) and not isinstance(rg, tuple)
    json.dumps(detail)                    # no TypeError: JSON-native


def test_reserved_groups_without_a_graph_ride_alone(client):
    """The per-key gating law: a meta-only declaration (reserved_groups,
    NO workflow) projects `steps.reserved_groups` WITHOUT a graph — and
    profile_meta stays ABSENT (it rides the graph, K4)."""
    _declare("""
[meta]
version = 2
id = "k5-nograph"
stability = "stable"
reserved_groups = ["deliverables"]
""", name="k5-nograph.toml")
    post_run(client, "k5nosteps", profile_id="k5-nograph")
    detail = client.get("/api/v1/runs/k5nosteps").json()
    assert detail["steps"] == {"reserved_groups": ["deliverables"]}
    assert "profile_meta" not in detail
    validate("RunDetail", detail)


# ============================== 2. DARK — no declaration, facts only ==


def test_dark_no_declaration_keeps_the_wire_facts_only(client):
    """DARK: empty dir == missing-dir = empty-set — no steps, no profile_meta, and
    the detail still validates against the RE-PINNED schema."""
    (Path(os.environ["ARGUS_DATA"]) / "profiles").mkdir(parents=True)
    post_run(client, "plain")
    detail = client.get("/api/v1/runs/plain").json()
    assert "steps" not in detail
    assert "profile_meta" not in detail
    validate("RunDetail", detail)


def test_dark_invalid_declaration_is_skipped_honestly(client):
    """An INVALID TOML on disk never 500s the read face — it is skipped
    (the loader door reds it) and the declared faces stay ABSENT."""
    d = Path(os.environ["ARGUS_DATA"]) / "profiles"
    d.mkdir(parents=True)
    (d / "bad.toml").write_text(
        '[meta]\nversion = 2\nid = "bad"\nreserved_groups = ["Bootstrap"]\n',
        encoding="utf-8")                 # bad name domain → invalid
    post_run(client, "plain2")
    detail = client.get("/api/v1/runs/plain2").json()
    assert "steps" not in detail
    assert _declared_profiles() == []     # skipped, never fatal


def test_query_structural_laws_hold_under_per_run_binding(client):
    """Structural laws, re-pinned under v0.0.12 Task 4 per-run binding:
    the binding now rides the STORE (a `profile_bound` event -> the
    run_profile_bind table), and run_detail resolves the run's own id —
    but query.py STILL imports no identification module (docstrings may
    NAME the cut; imports may not ride it) and _declared_profile stays
    the parameterless declaration-order projection. An UNBOUND run
    shows facts only (the declared faces absent — the sane empty
    state)."""
    import inspect
    assert list(inspect.signature(_declared_profile).parameters) == []
    src = (ROOT / "argus" / "backend" / "query.py").read_text(
        encoding="utf-8")
    joined = "\n".join(ln for ln in src.splitlines()
                       if ln.lstrip().startswith(("import ", "from ")))
    for gone in ("runtimes_registry", "interpretation", "fingerprint",
                 "evidence_grammar", "rework"):
        assert gone not in joined, gone
    post_run(client, "plain3")
    detail = client.get("/api/v1/runs/plain3").json()
    assert "steps" not in detail          # unbound: facts only


def test_dark_proof_golden_digest_byte_equal(tmp_path):
    """DARK, the byte leg: with the profiles dir EMPTY, the wire golden
    digest is byte-equal to the committed RE-PINNED pin. Proven by
    re-running the golden harness in a fresh process."""
    if not (GOLDEN_HARNESS.is_file() and GOLDEN_PIN.is_file()):
        pytest.skip("golden harness/pin not present in this tree")
    data = tmp_path / "argus-data"
    (data / "profiles").mkdir(parents=True)     # empty dir = empty set (§5)
    out = tmp_path / "golden-out"
    env = {**os.environ, "ARGUS_DATA": str(data)}
    proc = subprocess.run(
        [sys.executable, str(GOLDEN_HARNESS), "--root", str(ROOT),
         "--out", str(out)],
        env=env, capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, f"golden harness failed: {proc.stderr}"
    got = (out / "GOLDEN.sha256").read_text().strip()
    pin = GOLDEN_PIN.read_text().strip()
    assert got == pin, (
        f"wire golden drifted while no profile is declared: {got} != {pin}")


# ====================== 3. §4a ACTIVATION — the door closes the vocabulary ==


def test_view_hints_declared_table_form_passes_the_door():
    """The activated declared form: table rows with closed keys, every
    value inside the CLOSED vocabulary (domains.py single source),
    emphasize entries are declared node ids (L1)."""
    prof = _v2_profile(pid="k5-hints-ok")
    P.validate(prof)                          # raises on any defect
    assert prof.meta.view_hints[0]["layout"] == "dag"


def test_view_hints_off_vocabulary_values_are_red():
    """The activation closed the vocabulary: lane_by/layout/tone values
    outside domains.py are RED at the door (single source — the
    frontend never re-types them)."""
    for field, bad in (("lane_by", "manager"), ("layout", "grid"),
                       ("tone", "speed-first")):
        prof = _v2_profile(pid="k5-hints-bad",
                           view_hints=({field: bad},))
        with pytest.raises(ValueError, match=field):
            P.validate(prof)


def test_view_hints_unknown_keys_are_red():
    """Closed keys: a row slot outside the roster is RED (L9
    declaration-binary face — no weight/probability/confidence key can
    ever land)."""
    prof = _v2_profile(pid="k5-hints-unknown",
                       view_hints=({"zoom": 3},))
    with pytest.raises(ValueError, match="unknown"):
        P.validate(prof)


def test_view_hints_emphasize_cap_is_red():
    """roster :469: emphasize ≤16 entries each — the 17th entry is RED."""
    prof = _v2_profile(
        pid="k5-hints-cap",
        view_hints=({"emphasize": tuple(f"n{i}" for i in range(17))},))
    with pytest.raises(ValueError, match="16"):
        P.validate(prof)


def test_view_hints_emphasize_dangling_pointer_is_red():
    """L1.name law (K5 activation): an emphasize entry that is not a
    declared node id is RED (the pointer must resolve)."""
    prof = _v2_profile(pid="k5-hints-dangle",
                       view_hints=({"emphasize": ["no-such-node"]},))
    with pytest.raises(ValueError, match="emphasize"):
        P.validate(prof)


def test_view_hints_loose_scalar_row_v2_is_red_v1_tolerated():
    """The pure-extension law: the loose scalar row is the RETIRED v1
    placeholder — tolerated in a v1 file (the M1 fixture shape stays
    green), RED in a v2 file (the activated form is the table)."""
    v1 = P.Profile(meta=P.MetaBlock(version=1, id="k5-v1-loose",
                                    stability="stable",
                                    view_hints=("rail",)))
    P.validate(v1)                            # tolerated: v1 placeholder
    v2 = _v2_profile(pid="k5-v2-loose", view_hints=("dag",))
    with pytest.raises(ValueError, match="tables with closed keys"):
        P.validate(v2)


def test_reserved_groups_name_domain_is_red():
    """The reserved_groups name domain (domains.py single source): a
    label outside the group-name lexeme is RED at the door."""
    for bad in (("Bootstrap",), ("boo king",), ("",), ("9lives",)):
        prof = _v2_profile(pid="k5-rg-bad", reserved_groups=bad)
        with pytest.raises(ValueError, match="reserved_groups"):
            P.validate(prof)


# ====================== 4. the constraint legs (Roy 12/12, no gate logic) ==


def test_no_lifecycle_or_identity_data_on_the_new_faces():
    """reserved_groups is a pure declaration face: the projected value
    is the declared group-name list ONLY — NO stability / fingerprint /
    recognition / promotion data ever rides it (the identity plane is
    CUT; the wire gates on NOTHING)."""
    cand = _v2_profile(pid="k5-cand", stability="candidate")
    rg = _reserved_groups(cand)
    assert list(rg) == ["bootstrap", "meta"]   # declared names, JSON-native
    meta = _profile_meta(cand)
    assert meta == {"id": "k5-cand", "display_name": "K5 Probe",
                    "description": "K5 projector observation-plane probe — minimal v2 profile."}
    for forbidden in ("stability", "fingerprints", "recognition",
                      "promotion", "candidate", "labels", "provenance"):
        assert forbidden not in meta
        assert forbidden not in (rg or ())


def test_projection_carries_no_second_value_domain_table():
    """SINGLE SOURCE: the projection re-states declared rows — it builds
    NO value-domain table of its own (validate()/FIELD_DOMAINS in
    argus/profiles/domains.py stay the one home)."""
    src = (ROOT / "argus" / "backend" / "query.py").read_text(
        encoding="utf-8")
    for token in ("FIELD_DOMAINS", "NODE_KINDS", "EDGE_KINDS",
                  "ON_VALUES", "REQUIREDNESS", "LANE_BY_VALUES",
                  "LAYOUT_VALUES", "TONE_VALUES"):
        assert token not in src, token


def test_openapi_schema_side_k5_faces():
    """The RE-PINNED schema carries the K5 faces: steps.reserved_groups
    is an OPTIONAL string array; the by_methodology component face is
    GONE (the identification plane left)."""
    steps = Schemas["RunDetail"]["properties"]["steps"]
    rg = steps["properties"]["reserved_groups"]
    assert rg["type"] == "array"
    assert rg["items"] == {"type": "string"}
    assert "reserved_groups" not in steps.get("required", [])
    assert "by_methodology" not in Schemas["StatsResponse"]["properties"]
