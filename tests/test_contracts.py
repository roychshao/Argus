"""Contract lint — the single-file OpenAPI contract, 12/12 full-cut REWRITE.

The knife law this file enforces (Roy 12/12 ruling — cut everything,
zero backward compat):

  * SINGLE FILE — contracts/argus.openapi.yaml is the one contract
    (no external $ref; Roy single-file ruling);
  * RE-PIN — the contract file's sha256 is PINNED below. The full-cut wire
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

#: RE-PIN (12/12 full-cut): the contract file's sha256 AT the cut. The old
#: frozen digests (1f41b393 golden / ddf7264 aggregate / a4258d5) are
#: DEAD — the wire changed (Roy authorized). A legitimate contract edit
#: re-pins THIS constant in the same commit.
#: RE-PIN v0.0.12 (run-carries-a-profile, this blade): the append-only
#: `profile_bound` EventKind + ProfileBoundPayload component + mapping
#: entry moved the file — ADDITIVE only: required lists, the existing
#: nine-value vocabulary and every pre-existing component untouched.
#: RE-PIN v0.0.12 Task 4 (run-carries-a-profile query cut, this blade):
#: the ADDITIVE optional `profile_id` on RunSummary + RunDetail (the
#: run's OWN bound profile; Roy 12/13 "add; may move contract") + the
#: RunSummary/RunDetail/RunListPage description amendments (full-mask list
#: law + per-run binding law). required lists UNCHANGED everywhere; the
#: event plane (EventKind/PayloadByKind/ProfileBoundPayload) is
#: byte-untouched. Pure-additive: `git diff` carries no '-' content
#: lines in any pre-existing schema body.
#: RE-PIN v0.0.12 Task 5 (explicit-run-lifecycle, this blade): the
#: ADDITIVE optional `profile_id` + `inner_meta` on the WORKER
#: projection (the worker's OWN inner-profile face — the run-level
#: profile face's SAME shape, so the frontend projector renders it
#: unchanged; Roy 12/13 design approval). required lists UNCHANGED
#: (the worker required list keeps its seven keys); the event plane
#: (EventKind/PayloadByKind/ProfileBoundPayload) and every
#: pre-existing schema body are byte-untouched. Pure-additive proof:
#: `git diff` carries ZERO '-' content lines (55 insertions only).
#: RE-PIN v0.0.13 (run-project-grouping Task 2, this blade): the
#: ADDITIVE project-grouping touch (docs/plans/2026-12-14-run-project-
#: grouping.md Task 2) — (a) the `project` query param on /api/v1/runs
#: (the run's DERIVED project filter; run_profile_bind → declared
#: meta.project join), (b) the NEW path /api/v1/projects (the distinct
#: sorted project names of the bound runs) + the NEW component
#: ProjectList, (c) the OPTIONAL `project` property on RunSummary +
#: the RunSummary description amendment note. required lists UNCHANGED
#: everywhere (the RunSummary required list keeps its six keys); the
#: event plane (EventKind/PayloadByKind/ProfileBoundPayload) and every
#: pre-existing schema body are byte-untouched. Pure-additive proof:
#: `git diff HEAD~ -- contracts/argus.openapi.yaml` carries ZERO '-'
#: content lines (72 insertions only).
#: RE-PIN observation-face Task 5 (2026-12-15, this blade): the
#: OWNER-signed `steps.phases` wire face (design REV2 Q2/Q3 + the
#: absence-law resolution) — the steps object +`phases` (OPTIONAL READ
#: property: the query-time matcher's OBSERVED phases face; the status
#: enum carries the CONSCIOUS `observed` append — the pre-cut five
#: values keep their order; the instances items are the Q3 observed-
#: facts shape {event_id, seq, ts, worker_id?, path} — NO marker/skill,
#: the recognition face stays CUT) + the RunDetail/steps description
#: amendment notes. required lists UNTOUCHED everywhere (RunDetail
#: keeps [run_id, title, started, stages]; steps keeps NO required
#: list — phases rides OPTIONAL per the absence law); the event plane
#: (EventKind/EventStatus/PayloadByKind) and every pre-existing
#: component are byte-untouched; NO new component (the phases shape is
#: inline — the roster pin is untouched). Pure-additive proof:
#: `git diff HEAD~ -- contracts/argus.openapi.yaml` carries ZERO '-'
#: content lines (116 insertions only — the description amendments are
#: layered AMENDMENT notes, no pre-existing line touched).
#: Runtime side: the wire-golden digest 0fa141ea… is UNCHANGED — the
#: golden corpus is unbound (no profile_bound facts) and the dark legs
#: run with an empty profiles dir, so the signed face is DARK there
#: (phases ride ONLY bound runs whose profile declares artifact paths);
#: re-run base×2 == tip×2 proven in the Task 5 report.
#: RE-PIN observation-face Task 6 (2026-12-15, R10 controller ruling):
#: the /ingest REQUEST face — IngestRequest += ONE additive OPTIONAL
#: `artifact_declarations` property (array of {event_id, path} objects,
#: both required non-empty strings — the live arm's collector-extracted
#: claims; request-side only). PURE-ADDITIVE proof: the contract diff
#: carries ZERO '-' content lines (34 insertions — a layered AMENDMENT
#: note on the IngestRequest description + the new property block).
#: additionalProperties:false STAYS (the key is now DECLARED, so the
#: app.py route gate allows exactly it); required [events, origin]
#: UNTOUCHED; no component added/removed (the roster pin is untouched);
#: the RESPONSE face (steps.phases) is UNTOUCHED — the wire-golden
#: digest 0fa141ea… does NOT move (request-side only; base×2 == tip×2
#: verified in the Task 6 report).
CONTRACT_SHA256 = (
    # RE-PIN check-evidence-progress final-review fix wave (2026-12-15):
    # DOCS-ONLY prose pass — the steps.phases description + face-presence
    # note now acknowledge the done_when overlay (a node whose every
    # declared ref is satisfied rides `done`). PROSE-ONLY: enum values,
    # order, required lists, structure all UNTOUCHED (`done` already
    # rode the StepPhase enum). Old pin caaa5f1f... -> new, recorded
    # honestly per the re-pin law.
    # RE-PIN v0.0.19 Task 3 (wire door, this blade): the ONLY legitimate
    # openapi edit is the /ingest REQUEST face — IngestRequest += ONE
    # additive OPTIONAL `artifact_observations` property (array of
    # {event_id, path, pre_existed, exists, is_text, truncated} objects
    # + OPTIONAL original/final string sides — the capture layer's
    # disk-read facts; request-side only) + the layered AMENDMENT note
    # in the IngestRequest description. additionalProperties:false
    # STAYS (the key is now DECLARED, so the app.py route gate allows
    # exactly it); required [events, origin] UNTOUCHED; NO new
    # component (inline shape — the roster pin is untouched); the
    # RESPONSE face UNTOUCHED — the wire-golden digest does NOT move
    # (request-side only). Pure-additive proof: the contract diff
    # carries ZERO '-' content lines. Old pin 65043cf7... -> new,
    # recorded honestly per the re-pin law.
    # RE-PIN v0.0.19 Task 5 (worker/run artifacts, this blade): the
    # legitimate openapi edits are PURE-ADDITIVE — TWO new GET routes
    # (/api/v1/runs/{run_id}/artifacts + /api/v1/runs/{run_id}/workers/
    # {worker_id}/artifacts — the derivation faces) + the FOUR new
    # components (ArtifactFileList/ArtifactFile/ArtifactHunk/
    # ArtifactHunkRow — the derived file/hunk/row shapes) + RunDetail's
    # additive OPTIONAL keys (`artifact_count` PRESENT IFF > 0 + the
    # `phase_workers` declaration with its per-row OPTIONAL
    # `artifact_count`, PRESENT IFF > 0). additionalProperties:false
    # STAYS; every required list UNTOUCHED; the event protocol SEALED.
    # Pure-additive proof: git diff vs HEAD~ carries ZERO '-' content
    # lines. Old pin 987fe16e... -> new, recorded honestly per the
    # re-pin law.
    # RE-PIN (token usage faces, this blade): the legitimate openapi
    # edits are PURE-ADDITIVE — RunDetail gets FOUR new additive OPTIONAL
    # keys (`tokens`, `worker_tokens`, `stage_tokens`, `stages_detail` —
    # the run/stage/worker token usage + per-DAG-node popup detail).
    # RE-PINNED AGAIN for the artifact STAGE GROUPING: ArtifactFileList
    # gains ONE new additive OPTIONAL key (`stages`) + a new
    # ArtifactStageGroup component. additionalProperties:false STAYS;
    # every required list UNTOUCHED.
    # Old pin 6ceb877f... -> 9a9ca222... -> new, recorded honestly per
    # the re-pin law.
    "57b2a073550413016498fb035d5defbd564762bebdc457aa04b5c7bb3cef1c55")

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
        "12/12 full-cut RE-PIN)")


def test_path_roster_is_pinned():
    assert sorted(DOC["paths"]) == sorted([
        "/ingest",
        "/api/v1/instance",
        "/api/v1/runs",
        "/api/v1/projects",          # v0.0.13 additive (Task 2)
        "/api/v1/runs/{run_id}",
        "/api/v1/runs/{run_id}/events",
        # v0.0.19 additive (Task 5, worker/run artifacts): the two
        # derivation faces — the worker face + the MAIN run face
        "/api/v1/runs/{run_id}/workers/{worker_id}/artifacts",
        "/api/v1/runs/{run_id}/artifacts",
        "/api/v1/stream",
        "/api/v1/stats",
    ])
    # the interpretation endpoint is CUT (the read-plane identification
    # plane is gone)
    assert "/api/v1/runs/{run_id}/interpretation" not in DOC["paths"]


def test_projects_endpoint_is_additive():
    """v0.0.13 (run-project-grouping Task 2) additive re-pin: the new
    /api/v1/projects path answers 200 with the ProjectList component
    and accepts no parameters; ProjectList is a strict object with the
    one required `projects` array of strings (the distinct sorted
    roster — no nulls possible in the shape)."""
    op = DOC["paths"]["/api/v1/projects"]["get"]
    assert "parameters" not in op
    assert op["responses"]["200"]["content"]["application/json"]["schema"][
        "$ref"] == "#/components/schemas/ProjectList"
    pl = SCHEMAS["ProjectList"]
    assert pl["additionalProperties"] is False
    assert pl["required"] == ["projects"]
    assert pl["properties"]["projects"]["type"] == "array"
    assert pl["properties"]["projects"]["items"]["type"] == "string"


def test_artifacts_faces_are_additive():
    """v0.0.19 (worker/run artifacts, Task 5) additive re-pin: the two
    derivation routes answer 200 with the ArtifactFileList component
    and 404 with the ErrorEnvelope (run-not-found — the standing
    run-route discipline); RunDetail's `artifact_count` + the
    `phase_workers` rows' `artifact_count` are OPTIONAL integer keys
    with minimum 1 (PRESENT IFF > 0 — the absence law: never 0, never
    null); every required list is UNTOUCHED."""
    for path in ("/api/v1/runs/{run_id}/artifacts",
                 "/api/v1/runs/{run_id}/workers/{worker_id}/artifacts"):
        op = DOC["paths"][path]["get"]
        assert op["responses"]["200"]["content"]["application/json"][
            "schema"]["$ref"] == "#/components/schemas/ArtifactFileList"
        assert op["responses"]["404"]["content"]["application/json"][
            "schema"]["$ref"] == "#/components/schemas/ErrorEnvelope"
    rd = SCHEMAS["RunDetail"]
    # required list UNTOUCHED (the additive law)
    assert rd["required"] == ["run_id", "title", "started", "stages"]
    ac = rd["properties"]["artifact_count"]
    assert ac["type"] == "integer"
    assert ac["minimum"] == 1
    pw = rd["properties"]["phase_workers"]
    assert pw["type"] == "array"
    row = pw["items"]
    assert row["required"] == ["phase", "worker_id"]
    assert row["properties"]["artifact_count"]["type"] == "integer"
    assert row["properties"]["artifact_count"]["minimum"] == 1
    # the derived face shapes, pinned value-by-value
    afl = SCHEMAS["ArtifactFileList"]
    assert afl["required"] == ["files"]
    assert afl["properties"]["files"]["items"][
        "$ref"] == "#/components/schemas/ArtifactFile"
    af = SCHEMAS["ArtifactFile"]
    assert af["required"] == ["path", "change_type", "added", "removed",
                              "is_text", "truncated"]
    assert af["properties"]["change_type"]["enum"] == [
        "added", "modified", "deleted"]
    assert af["properties"]["is_text"]["type"] == "boolean"
    assert af["properties"]["truncated"]["type"] == "boolean"
    ah = SCHEMAS["ArtifactHunk"]
    assert ah["required"] == ["old_start", "old_lines", "new_start",
                              "new_lines", "rows"]
    ar = SCHEMAS["ArtifactHunkRow"]
    assert ar["required"] == ["kind", "old_ln", "new_ln", "text"]
    assert ar["properties"]["kind"]["enum"] == ["ctx", "add", "del"]
    assert ar["properties"]["old_ln"]["type"] == ["integer", "null"]
    assert ar["properties"]["new_ln"]["type"] == ["integer", "null"]


def test_runs_query_params_pinned():
    params = [p["name"] for p in DOC["paths"]["/api/v1/runs"]["get"]
              ["parameters"]]
    # v0.0.13 additive re-pin (Task 2): `project` appended LAST — the
    # pre-existing four keep their order (runtime, status, limit, cursor)
    assert params == ["runtime", "status", "limit", "cursor", "project"]
    # the methodology filter is CUT with the interpretation plane
    assert "methodology" not in params


def test_component_roster_is_pinned():
    """The exact surviving schema set — the CUT components never return."""
    assert sorted(SCHEMAS) == sorted([
        "ArtifactFile", "ArtifactFileList", "ArtifactHunk",
        "ArtifactHunkRow",            # v0.0.19 additive (Task 5)
        "ArtifactPayload",
        "ArtifactStageGroup",         # v0.0.20 additive (the stage grouping)
        "CanonicalEvent", "ErrorEnvelope", "EventKind",
        "EventPage", "EventSource", "EventStatus", "EventTrace",
        "IngestRequest", "IngestResponse", "InstanceInfo",
        "IterationMarkerPayload", "MessagePayload", "ProfileBoundPayload",
        "ProfileMeta", "RawEvent",
        "ProjectList", "RunDetail", "RunListPage", "RunStartedPayload",
        "RunStatusPayload", "RunSummary", "StageMarkerPayload",
        "StatsResponse", "StreamEvent", "TaskContainmentEdge",
        "TaskEvidenceOccurrence", "TaskNode", "ToolCallPayload",
        "ToolResultPayload", "WorkerSpawnedPayload", "WorkerStatusPayload",
        "WorkflowGraph", "WorkflowGraphEdge", "WorkflowGraphNode",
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
    nine-value vocabulary are untouched. 12/16 blade closeout (ADDITIVE):
    `iteration_marker` appended (11 values) + IterationMarkerPayload —
    fix-loop tracking; required lists and the prior vocabulary untouched."""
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
        "iteration_marker": "IterationMarkerPayload",
    }
    assert SCHEMAS["CanonicalEvent"]["required"] == [
        "event_id", "occurred_at", "source", "trace", "seq", "kind",
        "payload"]
    assert SCHEMAS["EventStatus"]["enum"] == [
        "done", "failed", "running", "interrupted", "timed_out", "unknown"]
    # v0.0.12 additive re-pin: 9 -> 10 (profile_bound appended last,
    # append-only; the nine pre-existing values keep their order)
    # 12/16 blade-closeout re-pin: 10 -> 11 (iteration_marker appended
    # last, append-only — fix-loop tracking, unreleased blade)
    assert len(SCHEMAS["EventKind"]["enum"]) == 11
    assert SCHEMAS["EventKind"]["enum"][-1] == "iteration_marker"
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
    # v0.0.13 Task 2 additive re-pin: `project` (the run's DERIVED
    # project — run_profile_bind → the bound declaration's meta.project)
    # is an OPTIONAL READ key — required list unchanged above.
    assert "project" in rs["properties"]
    assert rs["properties"]["project"]["type"] == "string"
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
    # observation-face Task 5 (2026-12-15, OWNER-signed): `phases`
    # joins the steps face as an OPTIONAL property (the absence law —
    # the required list stays UNTOUCHED: steps keeps NO required list,
    # RunDetail keeps [run_id, title, started, stages]).
    assert set(steps["properties"]) == {"graph", "reserved_groups",
                                        "phases"}
    assert "required" not in steps
    assert steps["properties"]["graph"]["$ref"] == \
        "#/components/schemas/WorkflowGraph"
    # the amended phases shape, pinned value-by-value (design Q2/Q3):
    # status enum = the pre-cut five + the CONSCIOUS `observed` append;
    # instances items = the observed-facts shape (NO marker/skill —
    # the recognition face stays CUT); worker_id OPTIONAL (Q3).
    ph = steps["properties"]["phases"]
    assert ph["type"] == "array"
    item = ph["items"]
    assert item["required"] == ["phase", "status", "span", "instances"]
    assert item["properties"]["status"]["enum"] == [
        "done", "failed", "running", "unknown", "unobserved", "observed"]
    inst = item["properties"]["instances"]["items"]
    assert inst["required"] == ["event_id", "seq", "ts", "path"]
    assert "worker_id" in inst["properties"]
    assert "marker" not in inst["properties"]
    assert "skill" not in inst["properties"]
    assert "tasks" in rd["properties"]


def test_worker_projection_carries_optional_inner_faces():
    """v0.0.12 explicit-run-lifecycle Task 5 additive re-pin: the WORKER
    projection (RunDetail stages[].worker) carries the OPTIONAL
    `profile_id` + `inner_meta` — the worker's OWN inner-profile face,
    the run-level profile face's SAME shape (profile_meta + steps), so
    the frontend projector renders it unchanged. The required list is
    UNCHANGED (the additive law: seven keys, untouched); inner_meta's
    steps mirror the run-level steps (graph + reserved_groups, each
    key gating on its own declaration — no required list)."""
    rd = SCHEMAS["RunDetail"]
    worker = rd["properties"]["stages"]["items"]["properties"]["worker"]
    assert worker["required"] == [
        "session_id", "model", "goal", "summary", "tools", "status",
        "tools_total"]
    assert "profile_id" in worker["properties"]
    assert worker["properties"]["profile_id"]["type"] == "string"
    inner = worker["properties"]["inner_meta"]
    assert inner["additionalProperties"] is False
    assert "required" not in inner
    assert inner["properties"]["profile_meta"]["$ref"] == \
        "#/components/schemas/ProfileMeta"
    steps = inner["properties"]["steps"]
    assert set(steps["properties"]) == {"graph", "reserved_groups"}
    assert "required" not in steps
    assert steps["properties"]["graph"]["$ref"] == \
        "#/components/schemas/WorkflowGraph"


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


def test_release_label_trio_consistent():
    # Roy ruling 12/16 (live-test finding): the runtime label must not drift
    # from the shipped release. v0.0.11-v0.0.14 shipped without bumping the
    # trio, so the wire reported 0.0.10.3 while CHANGELOG said v0.0.14. Pin
    # the FastAPI version literal in app.py to query.RELEASE_VERSION so any
    # future one-sided bump fails here.
    from argus.backend.query import RELEASE_VERSION
    src = (Path(__file__).resolve().parents[1] / "argus" / "backend"
           / "app.py").read_text(encoding="utf-8")
    m = re.search(r'FastAPI\(\s*title="Argus backend",\s*version="([^"]+)"', src)
    assert m, "FastAPI version literal not found in app.py"
    assert m.group(1) == RELEASE_VERSION, (
        f"release-label drift: app.py version={m.group(1)} != "
        f"query.RELEASE_VERSION={RELEASE_VERSION}")
