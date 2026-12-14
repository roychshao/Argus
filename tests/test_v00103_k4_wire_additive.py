"""v0.0.10.3 K4 — the E3 wire faces: `steps.graph` + `profile_meta`
(+ `steps.reserved_groups`, the K5 carrier) driven by the ON-DISK
declared TOML profiles. 12/12 full-cut REWRITE (Roy ruling):

  * the registration machinery + runtimes_registry are CUT — the
    declared profiles are read from $ARGUS_DATA/profiles/*.toml.
    v0.0.12 (run-carries-a-profile, Task 4): the binding is PER-RUN —
    each run carries the profile id it bound (a `profile_bound` event
    through the ingest door -> the run_profile_bind table), and
    run_detail shows the run's OWN bound profile resolved by id
    against the declarations (NO global first-valid fallback). The
    projector input carries NO identity/fingerprint/methodology field
    (the structural law — pinned below);
  * the wire carries FACTS + the declared faces only: methodology /
    recognition / dev_activity / sdd_evidence / verification / relations /
    artifacts / rework / interpretation faces are CUT — absent keys,
    never null/empty degradation (the absence law);
  * DARK law: with NO valid declaration on disk (empty or missing dir —
    missing-dir = empty-set) the declared faces are ALL ABSENT and the wire bytes
    are facts-only (the golden pin, RE-PINNED with the full-cut wire cut);
  * an INVALID TOML on disk is skipped honestly (a broken declaration
    never 500s the read face);
  * schema side: contracts/argus.openapi.yaml is RE-PINNED to the cut
    wire (Sdd*/Interpretation*/Verification*/Rework*/Relation*/
    ArtifactEntry/ArtifactOccurrence/StepLayer components + the
    /interpretation path + the methodology param are GONE; RunDetail
    required = [run_id, title, started, stages]).

The golden digest 1f41b393… is DEAD (the wire CHANGED — expected per the
full-cut ruling); the committed pin rides docs/evidence/v0104-profilespec/
golden-run/GOLDEN.sha256, regenerated with the cut harness.
"""
import hashlib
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
from argus.backend.query import (_declared_graph, _declared_profile,
                                 _declared_profiles, _profile_meta,
                                 _reserved_groups)
from argus.backend.storage import Store
from argus.backend.sse import EventBus
from argus.events import new_event_id

ROOT = Path(__file__).resolve().parents[1]

#: the committed wire-golden pin the dark leg must reproduce byte-for-byte
#: (§9-K3/K4 dark law; docs/evidence/v0104-profilespec/golden-run).
GOLDEN_PIN = (ROOT / "docs" / "evidence" / "v0104-profilespec" / "golden-run"
              / "GOLDEN.sha256")
GOLDEN_HARNESS = ROOT / "docs" / "evidence" / "v010-m2" / "golden_wire.py"

DOC = yaml.safe_load((ROOT / "contracts" / "argus.openapi.yaml")
                     .read_text(encoding="utf-8"))
Schemas = DOC["components"]["schemas"]


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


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
             ts=None, runtime="k4-carrier"):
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


def post_run(client, run_id, title=None, profile_id=None):
    """Ingest ONE minimal run — plain facts.

    v0.0.12 (run-carries-a-profile, Task 4): a run shows its declared
    faces only when BOUND — `profile_id` appends a `profile_bound`
    event through the SAME door (the collector's binding transport;
    Task 3 records it). profile_id None == the unbound run (the
    declared faces stay absent — the sane empty state)."""
    evs = [
        mk_event(run=run_id, seq=0, kind="run_started",
                 payload={"title": title or f"{run_id} rail"},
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

#: A two-block v2 profile (meta + workflow ONLY — the identity/grammar/
#: conformance/gating blocks are CUT) with the DECLARED workflow graph:
#: nodes carry label/purpose/requiredness prose+enum rows, edges are plain
#: sequential. Passes validate()/L1-L10 at the door. NO gate node: gates
#: ride check_ref and every check: ref is unresolvable post-full-cut.
PROBE_TOML = """
[meta]
version = 2
id = "k4-probe"
stability = "stable"
display_name = "K4 Probe"
description = "K4 observation-plane projection probe — minimal v2 profile."
reserved_groups = ["bootstrap", "meta"]

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"
purpose = "produce a form that can be vetoed"

[[workflow.nodes]]
id = "implement"
requiredness = "optional"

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


def _declare(tmp_path, text, name="k4-probe.toml", data=None):
    """Store one profile TOML under $ARGUS_DATA/profiles (the ONLY carrier
    now — the registration table is CUT)."""
    d = (data or Path(os.environ["ARGUS_DATA"])) / "profiles"
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text(text, encoding="utf-8")
    return p


# ============================== 1. positive — declared == on the wire ==


def test_declared_v2_profile_opens_the_faces_on_the_wire(client, tmp_path):
    """(a) WITH a valid declaration on disk AND the run BOUND to it
    (v0.0.12 Task 4 per-run binding): `steps.graph` +
    `profile_meta` + `steps.reserved_groups` appear on the wire with the
    right shape — and the whole detail validates against the RE-PINNED
    schema (the cut wire: required [run_id, title, started, stages])."""
    _declare(tmp_path, PROBE_TOML)
    post_run(client, "k4run", profile_id="k4-probe")
    detail = client.get("/api/v1/runs/k4run").json()
    validate("RunDetail", detail)
    # the additive binding fact rides (v0.0.12 Task 4)
    assert detail["profile_id"] == "k4-probe"
    # the CUT faces leave ZERO trace on the detail (absence law)
    for gone in ("methodology", "recognition", "dev_activity",
                 "sdd_evidence", "verification", "relations", "artifacts",
                 "rework", "interpretation"):
        assert gone not in detail, gone
    # steps.graph — the DECLARED graph projected onto the face
    assert "steps" in detail and "graph" in detail["steps"]
    graph = detail["steps"]["graph"]
    assert [n["id"] for n in graph["nodes"]] == ["design", "implement",
                                                 "finish"]
    assert graph["edges"] == [
        {"from": "design", "to": "implement", "kind": "sequential"},
        {"from": "implement", "to": "finish", "kind": "sequential"}]
    # projection fidelity: the declared prose/enum rows ride VERBATIM
    assert graph["nodes"][0]["label"] == "Design"
    assert graph["nodes"][0]["purpose"] == "produce a form that can be vetoed"
    assert graph["nodes"][1]["requiredness"] == "optional"
    # profile_meta — the minimal UI-projection set
    assert detail["profile_meta"] == {
        "id": "k4-probe", "display_name": "K4 Probe",
        "description": "K4 observation-plane projection probe — minimal v2 profile."}
    # reserved_groups — the K5 declaration face
    assert detail["steps"]["reserved_groups"] == ["bootstrap", "meta"]


def test_graph_projection_is_json_native_no_tuples(client, tmp_path):
    """§12 tuple law: the declaration rows never ride the wire as Python
    tuples — the projection emits JSON lists/dicts only (json.dumps
    round-trips the WHOLE detail)."""
    _declare(tmp_path, PROBE_TOML)
    post_run(client, "k4run", profile_id="k4-probe")
    detail = client.get("/api/v1/runs/k4run").json()
    graph = detail["steps"]["graph"]

    def walk(node):
        assert not isinstance(node, tuple), "tuple on the wire (§12)"
        if isinstance(node, dict):
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(graph)
    walk(detail["profile_meta"])
    json.dumps(detail)                    # no TypeError: JSON-native


def test_nodes_only_profile_omits_the_edges_key(client, tmp_path):
    """The absence law on the graph face: a profile declaring nodes but
    NO edges projects `nodes` only — `edges` stays ABSENT (never an
    empty list; edges imply nodes by L1, so nodes is the required face).
    ONE node: L7 demands exactly one entry (no forward in-edges)."""
    _declare(tmp_path, """
[meta]
version = 2
id = "k4-nodes-only"
stability = "stable"

[workflow]
version = 2

[[workflow.nodes]]
id = "design"
label = "Design"
""", name="k4-nodes-only.toml")
    post_run(client, "k4run2", profile_id="k4-nodes-only")
    detail = client.get("/api/v1/runs/k4run2").json()
    graph = detail["steps"]["graph"]
    assert graph["nodes"] == [{"id": "design", "label": "Design"}]
    assert "edges" not in graph


def test_binding_resolves_the_runs_own_profile_by_id(client, tmp_path):
    """The PER-RUN binding law (v0.0.12 Task 4, replacing the old
    instance-level FIRST-valid-by-id wire binding): the wire shows the
    profile THIS run bound — resolved by id from the on-disk
    declarations — even when another declared profile sorts FIRST by
    id. An INVALID file never hijacks the resolution (skipped
    honestly)."""
    _declare(tmp_path, PROBE_TOML.replace('id = "k4-probe"',
                                          'id = "z-probe"'),
             name="z.toml")
    _declare(tmp_path, PROBE_TOML.replace('id = "k4-probe"',
                                          'id = "a-probe"'),
             name="a.toml")
    (tmp_path / "data" / "profiles" / "broken.toml").write_text(
        "[meta\nversion = 2\n", encoding="utf-8")   # malformed → skipped
    # the resolution source: valid declarations sorted by meta.id; the
    # broken file is skipped (never fatal, never hijacks).
    assert [p.meta.id for p in _declared_profiles()] == ["a-probe",
                                                         "z-probe"]
    # the run binds z-probe (NOT the first-by-id a-probe): the wire
    # shows the run's OWN profile — the Q4 per-run law.
    post_run(client, "k4run3", profile_id="z-probe")
    detail = client.get("/api/v1/runs/k4run3").json()
    assert detail["profile_id"] == "z-probe"
    assert detail["profile_meta"]["id"] == "z-probe"


# ============================== 2. DARK — no declaration, facts only ==


def test_dark_empty_dir_keeps_the_wire_facts_only(client, tmp_path):
    """DARK: with the profiles dir EMPTY (missing-dir = empty-set), the declared
    faces are ALL ABSENT — the wire carries facts only, and the detail
    still validates against the RE-PINNED schema."""
    (tmp_path / "data" / "profiles").mkdir(parents=True)
    post_run(client, "plain")
    detail = client.get("/api/v1/runs/plain").json()
    assert "steps" not in detail
    assert "profile_meta" not in detail
    validate("RunDetail", detail)


def test_dark_missing_dir_same_as_empty(client, tmp_path):
    """A MISSING profiles dir is the EMPTY SET (§5 precedent) — the same
    facts-only wire, never an error."""
    assert not (tmp_path / "data" / "profiles").exists()
    post_run(client, "plain2")
    detail = client.get("/api/v1/runs/plain2").json()
    assert "steps" not in detail
    assert "profile_meta" not in detail
    validate("RunDetail", detail)


def test_dark_invalid_declaration_never_opens_the_gate(client, tmp_path):
    """DARK honesty: an INVALID TOML on disk is skipped (ValueError at
    the loader door) — the declared faces stay ABSENT and the read face
    never 500s."""
    d = tmp_path / "data" / "profiles"
    d.mkdir(parents=True)
    (d / "bad.toml").write_text(
        '[meta]\nversion = 2\nid = "bad"\nstability = "beta"\n',
        encoding="utf-8")                    # bad enum → invalid
    post_run(client, "plain3")
    detail = client.get("/api/v1/runs/plain3").json()
    assert "steps" not in detail
    assert "profile_meta" not in detail
    assert _declared_profiles() == []        # skipped, never fatal


def test_dark_proof_golden_digest_byte_equal(tmp_path):
    """DARK, the byte leg: with the profiles dir EMPTY, the wire golden
    digest is byte-equal to the committed RE-PINNED pin (the full-cut wire
    cut moved the digest once — expected per Roy's ruling; the pin now
    rides the regenerated harness). Proven by re-running the golden
    harness in a fresh process."""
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
        f"wire golden drifted while the profiles dir is empty: {got} != {pin}")


# ====================== 3. the constraint legs (Roy 12/12, no gate logic) ==


def test_no_lifecycle_or_identity_data_on_the_new_faces():
    """profile_meta is a pure DISPLAY projection: NO stability /
    fingerprint / recognition / promotion key ever rides it — even for a
    candidate-stability profile (the two-state law: lifecycle stays in
    the leaf, the wire gates on NOTHING)."""
    cand = P.Profile(
        meta=P.MetaBlock(version=2, id="k4-cand", stability="candidate"),
        workflow=P.WorkflowBlock(version=2, nodes=({"id": "a"},),
                                 edges=()))
    meta = _profile_meta(cand)
    assert meta == {"id": "k4-cand"}          # absent slots stay ABSENT
    for forbidden in ("stability", "fingerprints", "recognition",
                      "promotion", "candidate", "labels", "view_hints",
                      "provenance", "purpose", "applicability", "groups",
                      "reserved_groups"):
        assert forbidden not in meta
    graph = _declared_graph(cand)
    for row in graph["nodes"]:
        assert "stability" not in row


def test_the_projector_input_carries_no_identity_field():
    """The STRUCTURAL law (the task's keep-law): query.py imports no
    identification module (the registry/interpretation plane is CUT;
    docstrings may NAME the cut, imports may not ride it), and
    _declared_profile stays the parameterless declaration-order
    projection. v0.0.12 Task 4: the WIRE binding moved to the per-run
    store (run_detail resolves the run's bound id) — the structural
    pins below are unchanged."""
    import inspect
    assert list(inspect.signature(_declared_profile).parameters) == []
    src = (ROOT / "argus" / "backend" / "query.py").read_text(
        encoding="utf-8")
    import_lines = [ln for ln in src.splitlines()
                    if ln.lstrip().startswith(("import ", "from "))]
    joined = "\n".join(import_lines)
    for gone in ("runtimes_registry", "interpretation", "fingerprint",
                 "evidence_grammar", "steps", "rework"):
        assert gone not in joined, gone
    # the binding function itself: dir scan -> first valid by id
    assert "_declared_profiles" in inspect.getsource(_declared_profile)


def test_projection_carries_no_second_value_domain_table():
    """SINGLE SOURCE: the projection re-states declared rows — it builds
    NO value-domain table of its own (validate()/FIELD_DOMAINS in
    argus/profiles/domains.py stay the one home)."""
    src = (ROOT / "argus" / "backend" / "query.py").read_text(
        encoding="utf-8")
    for token in ("FIELD_DOMAINS", "NODE_KINDS", "EDGE_KINDS",
                  "ON_VALUES", "REQUIREDNESS"):
        assert token not in src, token


def test_no_builtin_profiles_remain():
    """12/12 full-cut: superpowers/hermes-kanban are CUT — the leaf carries
    the declaration vocabulary ONLY, and no in-memory table exists."""
    names = sorted(p.name for p in (ROOT / "argus" / "profiles").iterdir()
                   if p.suffix == ".py")
    assert names == ["__init__.py", "domains.py"]
    assert not hasattr(P, "PROFILES")
    assert not hasattr(P, "get")


# ============================== 4. the openapi RE-PIN leg ==


def test_openapi_is_re_pinned_to_the_cut_wire():
    """The contract matches the cut wire (RE-PIN, Roy-authorized):
      * RunDetail required == [run_id, title, started, stages] — the
        methodology field is GONE; profile_meta/steps are OPTIONAL;
      * the Sdd*/Interpretation*/Verification*/Rework*/Relation*/
        ArtifactEntry/ArtifactOccurrence/StepLayer components are GONE;
      * the /interpretation path is GONE; the methodology query param is
        GONE; StatsResponse has no by_methodology; RunSummary has no
        methodology/dev_activity;
      * the declared-face components (ProfileMeta/WorkflowGraph*) exist
        and stay strict."""
    rd = Schemas["RunDetail"]
    assert rd["required"] == ["run_id", "title", "started", "stages"]
    assert rd["additionalProperties"] is False
    assert "profile_meta" in rd["properties"]
    assert "steps" in rd["properties"]
    assert "graph" in rd["properties"]["steps"]["properties"]
    assert "reserved_groups" in rd["properties"]["steps"]["properties"]
    # the CUT components leave zero trace
    for gone in ("SddTaskEvidence", "SddEvidenceLine", "SddScriptRun",
                 "InterpretationRecord", "InterpretationResponse",
                 "VerificationRecord", "VerificationEvidence",
                 "RelationEdge", "ArtifactEntry", "ArtifactOccurrence",
                 "StepLayer", "ReworkInstance", "ReworkAttempt",
                 "ReworkSummary"):
        assert gone not in Schemas, gone
    # the CUT paths/params
    assert "/api/v1/runs/{run_id}/interpretation" not in DOC["paths"]
    params = [p["name"] for p in DOC["paths"]["/api/v1/runs"]["get"]
              ["parameters"]]
    assert "methodology" not in params
    # stats/summary faces
    assert "by_methodology" not in Schemas["StatsResponse"]["properties"]
    assert "methodology" not in Schemas["StatsResponse"]["required"]
    assert "methodology" not in Schemas["RunSummary"]["properties"]
    assert "dev_activity" not in Schemas["RunSummary"]["properties"]
    # the declared-face components exist and are strict
    for name in ("ProfileMeta", "WorkflowGraph", "WorkflowGraphNode",
                 "WorkflowGraphEdge"):
        assert name in Schemas, name
        assert Schemas[name]["additionalProperties"] is False, name
    assert Schemas["ProfileMeta"]["required"] == ["id"]
    assert Schemas["WorkflowGraph"]["required"] == ["nodes"]


def test_schema_side_declared_faces_are_open_strings():
    """The schema-side value domains stay OPEN strings with a pointer to
    the single source (no hand-copied enum tables — domains.py is the
    one home)."""
    for face, field in ((Schemas["WorkflowGraphNode"], "kind"),
                        (Schemas["WorkflowGraphEdge"], "kind"),
                        (Schemas["WorkflowGraphEdge"], "on")):
        assert face["properties"][field]["type"] == "string"
        assert "enum" not in face["properties"][field]
