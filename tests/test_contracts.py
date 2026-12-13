"""Contract lint — the single-file OpenAPI contract, 12/12 全砍 REWRITE.

The knife law this file enforces (Roy 12/12 ruling — cut everything,
zero backward compat):

  * SINGLE FILE — contracts/argus.openapi.yaml is the one contract
    (no external $ref; Roy single-file ruling);
  * RE-PIN — the contract file's sha256 is PINNED below. The 全砍 wire
    cut moved it (the Sdd*/Interpretation*/Verification*/Rework*/
    Relation*/Artifact*/StepLayer components + the /interpretation path
    + the methodology param are GONE; RunDetail/RunSummary/Stats
    reshaped to the facts-only wire). ANY future drift reds this pin —
    a legitimate contract edit re-pins it HERE, in the same commit;
  * SEALED EVENT PROTOCOL — the event plane is untouched by the cut:
    CanonicalEvent/EventKind (nine-for-one)/EventStatus (closed
    6-value vocabulary)/the payload-by-kind mapping/IngestRequest all
    keep their exact pre-cut shapes (the cut is a READ-plane move);
  * the read-plane faces pin the NEW direction: RunSummary/RunDetail/
    StatsResponse carry FACTS + the declared profile faces only —
    methodology/recognition/dev_activity/verification/rework/
    failure_facets/bottleneck/by_methodology/sdd_evidence are absent
    keys (the absence law — never null/empty degradation).

The BASE-lineage aggregate pins (frozen digests vs 7a91152 etc.) left
with the cut: the lineage they pinned is gone; the file-level sha256
pin above is the new single witness.
"""
import hashlib
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "contracts" / "argus.openapi.yaml"

DOC = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
SCHEMAS = DOC["components"]["schemas"]

#: RE-PIN (12/12 全砍): the contract file's sha256 AT the cut. The old
#: frozen digests (1f41b393 golden / ddf7264 aggregate / a4258d5) are
#: DEAD — the wire changed (Roy authorized). A legitimate contract edit
#: re-pins THIS constant in the same commit.
#: RE-PIN v0.0.12 (run-carries-a-profile, this blade): the append-only
#: `profile_bound` EventKind + ProfileBoundPayload component + mapping
#: entry moved the file — ADDITIVE only: required lists, the existing
#: nine-value vocabulary and every pre-existing component untouched.
#: RE-PIN v0.0.12 Task 4 (run-carries-a-profile query cut, this blade):
#: the ADDITIVE optional `profile_id` on RunSummary + RunDetail (the
#: run's OWN bound profile; Roy 12/13「加，可動contract」) + the
#: RunSummary/RunDetail/RunListPage description amendments (全遮 list
#: law + per-run binding law). required lists UNCHANGED everywhere; the
#: event plane (EventKind/PayloadByKind/ProfileBoundPayload) is
#: byte-untouched. Pure-additive: `git diff` carries no '-' content
#: lines in any pre-existing schema body.
CONTRACT_SHA256 = (
    "3f0abbc6a426fc1df60a94ff0912e26ad07935684a15e397c664c3353560c7c1")

#: the CUT component names — they must never come back.
CUT_COMPONENTS = (
    "SddTaskEvidence", "SddEvidenceLine", "SddScriptRun",
    "InterpretationRecord", "InterpretationResponse",
    "VerificationRecord", "VerificationEvidence", "RelationEdge",
    "ArtifactEntry", "ArtifactOccurrence", "StepLayer",
    "ReworkInstance", "ReworkAttempt", "ReworkSummary",
)


def test_openapi_version_is_31x():
    assert DOC["openapi"].startswith("3.1")


def test_no_external_refs():
    # Roy single-file ruling: every $ref stays inside the file.
    txt = CONTRACT.read_text(encoding="utf-8")
    for m in re.finditer(r"\$ref:\s*['\"]?([^'\"\s]+)", txt):
        assert m.group(1).startswith("#/components/"), m.group(1)


def test_contract_sha256_repin():
    """THE re-pin: the whole contract file, byte-for-byte."""
    got = hashlib.sha256(CONTRACT.read_bytes()).hexdigest()
    assert got == CONTRACT_SHA256, (
        f"contract drifted: {got} != {CONTRACT_SHA256} — a legitimate "
        "contract edit re-pins this constant in the same commit (the "
        "12/12 全砍 RE-PIN)")


def test_path_roster_is_pinned():
    assert sorted(DOC["paths"]) == sorted([
        "/ingest",
        "/api/v1/instance",
        "/api/v1/runs",
        "/api/v1/runs/{run_id}",
        "/api/v1/runs/{run_id}/events",
        "/api/v1/stream",
        "/api/v1/stats",
    ])
    # the interpretation endpoint is CUT (the read-plane identification
    # plane is gone)
    assert "/api/v1/runs/{run_id}/interpretation" not in DOC["paths"]


def test_runs_query_params_pinned():
    params = [p["name"] for p in DOC["paths"]["/api/v1/runs"]["get"]
              ["parameters"]]
    assert params == ["runtime", "status", "limit", "cursor"]
    # the methodology filter is CUT with the interpretation plane
    assert "methodology" not in params


def test_component_roster_is_pinned():
    """The exact surviving schema set — the CUT components never return."""
    assert sorted(SCHEMAS) == sorted([
        "ArtifactPayload", "CanonicalEvent", "ErrorEnvelope", "EventKind",
        "EventPage", "EventSource", "EventStatus", "EventTrace",
        "IngestRequest", "IngestResponse", "InstanceInfo",
        "MessagePayload", "ProfileBoundPayload", "ProfileMeta", "RawEvent",
        "RunDetail", "RunListPage", "RunStartedPayload", "RunStatusPayload",
        "RunSummary", "StageMarkerPayload", "StatsResponse", "StreamEvent",
        "TaskContainmentEdge", "TaskEvidenceOccurrence", "TaskNode",
        "ToolCallPayload", "ToolResultPayload", "WorkerSpawnedPayload",
        "WorkerStatusPayload", "WorkflowGraph", "WorkflowGraphEdge",
        "WorkflowGraphNode",
    ])
    for gone in CUT_COMPONENTS:
        assert gone not in SCHEMAS, gone


# ====================== the SEALED event protocol (untouched by the cut) ==

def test_event_protocol_is_sealed():
    """The event plane keeps its exact pre-cut shapes: the nine-for-one
    payload mapping, CanonicalEvent's required seven, the closed
    6-value EventStatus vocabulary, the append-only EventKind enum.
    v0.0.12 (run-carries-a-profile, ADDITIVE): `profile_bound` appended
    to the append-only enum (10 values) + its mapping entry + the
    ProfileBoundPayload component — required lists and the existing
    nine-value vocabulary are untouched."""
    assert dict(DOC["x-argus-payload-by-kind"]) == {
        "run_started": "RunStartedPayload",
        "run_status": "RunStatusPayload",
        "stage_marker": "StageMarkerPayload",
        "worker_spawned": "WorkerSpawnedPayload",
        "worker_status": "WorkerStatusPayload",
        "tool_call": "ToolCallPayload",
        "tool_result": "ToolResultPayload",
        "artifact": "ArtifactPayload",
        "message": "MessagePayload",
        "profile_bound": "ProfileBoundPayload",
    }
    assert SCHEMAS["CanonicalEvent"]["required"] == [
        "event_id", "occurred_at", "source", "trace", "seq", "kind",
        "payload"]
    assert SCHEMAS["EventStatus"]["enum"] == [
        "done", "failed", "running", "interrupted", "timed_out", "unknown"]
    # v0.0.12 additive re-pin: 9 -> 10 (profile_bound appended last,
    # append-only; the nine pre-existing values keep their order)
    assert len(SCHEMAS["EventKind"]["enum"]) == 10
    assert SCHEMAS["EventKind"]["enum"][-1] == "profile_bound"
    assert SCHEMAS["IngestRequest"]["required"] == ["events", "origin"]


# ====================== the read faces (the NEW direction) ==

def test_run_summary_is_facts_only():
    rs = SCHEMAS["RunSummary"]
    assert rs["required"] == ["run_id", "title", "started", "stages_done",
                              "stages_total", "status"]
    for gone in ("methodology", "dev_activity"):
        assert gone not in rs["properties"], gone
    # the OPTIONAL faces stay optional (runtime amendment, duration law)
    assert "runtime" in rs["properties"]
    assert "duration_ms" in rs["properties"]
    # v0.0.12 Task 4 additive re-pin: `profile_id` (the run's OWN bound
    # profile) is an OPTIONAL READ key — required list unchanged above.
    assert "profile_id" in rs["properties"]
    assert rs["properties"]["profile_id"]["type"] == "string"
    assert rs["additionalProperties"] is False


def test_run_detail_is_facts_plus_declared_faces():
    rd = SCHEMAS["RunDetail"]
    assert rd["required"] == ["run_id", "title", "started", "stages"]
    assert rd["additionalProperties"] is False
    for gone in ("methodology", "recognition", "dev_activity", "steps_phases",
                 "verification_hints", "verifications", "artifacts",
                 "relations", "sdd_evidence", "rework"):
        assert gone not in rd["properties"], gone
    # the declared faces are OPTIONAL keys (the absence law)
    assert "profile_meta" in rd["properties"]
    # v0.0.12 Task 4 additive re-pin: `profile_id` (the run's OWN bound
    # profile) is an OPTIONAL READ key — required list unchanged above.
    assert "profile_id" in rd["properties"]
    assert rd["properties"]["profile_id"]["type"] == "string"
    steps = rd["properties"]["steps"]
    assert set(steps["properties"]) == {"graph", "reserved_groups"}
    assert "required" not in steps
    assert steps["properties"]["graph"]["$ref"] == \
        "#/components/schemas/WorkflowGraph"
    assert "tasks" in rd["properties"]


def test_stats_response_has_no_identification_faces():
    st = SCHEMAS["StatsResponse"]
    assert st["required"] == ["totals", "duration", "window",
                              "synthetic_datasets"]
    for gone in ("by_methodology", "verification", "runs_with_verification",
                 "rework_count", "avg_step_duration_ms", "failure_facets",
                 "bottleneck"):
        assert gone not in st["properties"], gone
    # the surviving analytics faces stay
    for face in ("by_tool", "worker_perf", "trends", "tokens", "missing",
                 "tool_calls_total", "synthetic_datasets"):
        assert face in st["properties"], face


def test_declared_face_components_are_strict_open_strings():
    for name in ("ProfileMeta", "WorkflowGraph", "WorkflowGraphNode",
                 "WorkflowGraphEdge"):
        assert SCHEMAS[name]["additionalProperties"] is False, name
    # value domains stay OPEN strings with a pointer to the single
    # source (domains.py) — no hand-copied enum tables on the wire
    for face, field in ((SCHEMAS["WorkflowGraphNode"], "kind"),
                        (SCHEMAS["WorkflowGraphEdge"], "kind"),
                        (SCHEMAS["WorkflowGraphEdge"], "on")):
        assert face["properties"][field]["type"] == "string"
        assert "enum" not in face["properties"][field]


def test_error_envelope_is_the_only_error_face():
    env = SCHEMAS["ErrorEnvelope"]
    assert env["additionalProperties"] is False
    # every non-200 response $refs it
    for path, ops in DOC["paths"].items():
        for method, op in ops.items():
            if not method.startswith(("get", "post", "put", "delete")):
                continue
            for code, resp in op.get("responses", {}).items():
                if code.startswith("2"):
                    continue
                ref = (resp.get("content", {})
                       .get("application/json", {})
                       .get("schema", {}).get("$ref", ""))
                assert ref == "#/components/schemas/ErrorEnvelope", (
                    path, method, code, ref)


def test_all_required_field_names_snake_case():
    def walk(node):
        if isinstance(node, dict):
            req = node.get("required")
            if isinstance(req, list):          # schema required-lists only
                for name in req:
                    if isinstance(name, str) and not name.startswith("/"):
                        assert re.match(r"^[a-z][a-z0-9_]*$", name), name
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(DOC)
