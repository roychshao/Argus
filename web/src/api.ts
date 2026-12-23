// Typed client for the Argus HTTP surface (contracts/argus.openapi.yaml,
// 12/12 full-cut RE-PIN). Base URL always comes from the registry entry.
// 4xx/5xx carry the ErrorEnvelope {error:{code,message,details?}} shape.
//
// full-cut wire law (Roy 12/12, zero backward compat): the methodology /
// recognition / fingerprint / evidence / verification / rework /
// artifacts / relations faces are CUT — they are ABSENT keys on the
// wire (never null, never empty degradation). What remains: run facts
// (title/started/stages/status/runtime/duration), the fact-gated tasks
// projection, and the DECLARED profile faces (profile_meta +
// steps.graph + steps.reserved_groups) from the on-disk TOML
// declarations. The Sdd* M-4 wire-mirror types are cut with the
// evidence grammar (Roy authorized).

// v0.0.19 (worker/run artifacts, Task 7): the artifact faces' wire
// shape is the Task 6 PURE MODEL's ArtifactFace — imported, NOT
// re-derived (the model mirrors the openapi ArtifactFileList /
// ArtifactFile schemas; one source, no drift).
import type { ArtifactFace } from "./artifactsModel";

export interface DataSourceEntry {
  name: string;
  endpoint: string; // "" == same origin (dev proxy / backend serves dist)
  // Registry audit E: connection_type is a STRING at runtime — non-http
  // entries survive the load (pinned offline) so the page can show them.
  connection_type: string;
  auth: null;
  status: "unknown" | "online" | "offline";
  last_checked: string | null;
  last_error?: string | null;
  /** Cached from the last SUCCESSFUL /api/v1/instance ping (dashboard-local
   *  state only, never a contract object). Absent == never pinged OK. */
  dataset_ids?: string[];
}

export interface InstanceInfo {
  name: string;
  version: string;
  api_version: string;
  dataset_ids: string[];
  capabilities: { live_stream: boolean; contract_version?: string };
}

export type RunStatus = "done" | "failed" | "running" | "unknown";

export interface RunSummary {
  run_id: string;
  title: string | null;
  started: string | null;
  stages_done: number;
  stages_total: number;
  status: RunStatus;
  /** Contract amendment 2026-12-01 (Roy, additive/wire-compatible):
   *  source runtime id(s) — single id when uniform, comma-joined sorted
   *  ids when the run spans runtimes, null when no events (defensive). */
  runtime?: string | null;
  /** v0.0.8 R3b: whole-ms run duration from the backend's ONE duration
   *  law (start -> main-stage terminal run_status). ABSENT == unmeasured
   *  run (never null, never 0) — tolerate. */
  duration_ms?: number;
  /** v0.0.13 Run Project Grouping (Task 2, additive): the run's DERIVED
   *  project — the bound declaration's meta.project (the ONE derivation,
   *  run_profile_bind → meta.project join). ABSENT == the bound profile
   *  declares no project (or the binding resolves to none) — the
   *  absence law: never null-filled (same discipline duration_ms
   *  rides); consumers MUST tolerate absence as "no project". */
  project?: string;
}

export interface RunListPage {
  items: RunSummary[];
  next_cursor: string | null;
}

export interface ToolCall {
  name: string;
  ok?: boolean | null;   // undefined/null == the result said NOTHING
                         // readable (absence, never a claim)
  ts: string | null;
  args: string | null;
}

export interface RunWorker {
  session_id: string | null;
  model: string | null;
  goal: string | null;
  summary: string | null;
  tools: ToolCall[];
  status: RunStatus;
  tools_total: number;
  /** v0.0.12 explicit-run-lifecycle (Task 5, ADDITIVE optional): the id
   *  of the INNER profile this worker bound (the worker_profile_bind
   *  fact, first-wins). ABSENT == the worker never bound an inner
   *  profile — the source never said (iron law; consumers MUST
   *  tolerate absence). A bound id that matches no on-disk declaration
   *  keeps the id with inner_meta absent. */
  profile_id?: string;
  /** v0.0.12 (Task 5, ADDITIVE optional): the worker's INNER profile
   *  face — the EXACT mirror of the run-level profile face, so the
   *  frontend projector renders it unchanged (reuse, no second
   *  engine). ABSENT == no inner declaration (never null-degraded,
   *  never a stand-in — the absence law). */
  inner_meta?: InnerProfileFace;
  /** 2026-12-17 live-test fix (ADDITIVE optional): the worker's OWN
   *  inner-face OBSERVATION — the inner declaration x the worker's
   *  events x the worker's decl rows, derived query-time by the SAME
   *  engine as the run-level phases face. ABSENT == no carrier (the
   *  inner profile declares no artifact path) or the worker is
   *  unbound — never an all-dark stand-in (the absence law). */
  inner_phases?: StepPhase[];
}

/** The worker's inner profile face (Task 5 wire mirror): the run-level
 *  face's SAME shape — profile_meta + steps (graph / reserved_groups,
 *  each gated on its own declaration). */
export interface InnerProfileFace {
  profile_meta?: ProfileMeta;
  steps?: {
    graph?: WorkflowGraph;
    reserved_groups?: string[];
  };
}

export interface RunStage {
  name: string;
  kind: string;
  status: RunStatus;
  started: string | null;
  ended: string | null;
  worker: RunWorker | null;
}

// ---- the DECLARED faces (new-direction carrier; K4/K5) --------------

// v0.0.10.3 K4 additive read model (openapi WorkflowGraph /
// WorkflowGraphNode / WorkflowGraphEdge): the declared workflow graph.
// Typed fields = what the read faces consume; the wire is closed
// (additionalProperties:false) and the domains live in the backend
// single source — this module re-types NO vocabulary.
export interface WorkflowGraphNode {
  id: string;
  kind?: string;
  label?: string;
  purpose?: string;
  requiredness?: string;
}

export interface WorkflowGraphEdge {
  from: string;
  to: string;
  kind: string;
  on?: string;
  condition_ref?: string;
  max_attempts?: number;
}

export interface WorkflowGraph {
  nodes: WorkflowGraphNode[];
  edges?: WorkflowGraphEdge[];
}

/** v0.0.10.3 K4 additive (openapi RunDetail.profile_meta): the MINIMAL
 *  UI-projection set — profile id + declared display prose ONLY. NO
 *  stability / fingerprint / recognition / promotion data ever rides
 *  this face (Roy 12/12: the identity plane is phased out — K1 cut). */
export interface ProfileMeta {
  id: string;
  display_name?: string;
  description?: string;
}

/** post-full-cut steps face: DECLARED graph + reserved group labels +
 *  the OBSERVED phases face (Task 5 restoration, owner-signed). The
 *  old steps logic (order_notes/skill_steps) stays CUT — the projector
 *  consumes the declared graph + the wire's observed phases face (order
 *  Notes stay undefined in the pure input). */
export interface StepsFace {
  /** ABSENT == not declared (the dark law). */
  graph?: WorkflowGraph;
  /** K5 §4c: the profile's DECLARED reserved descriptor group labels.
   *  ABSENT == not declared; the frontend literal fallback (wfTerms
   *  BOOTSTRAP/META) is the documented fallback, never the source. */
  reserved_groups?: string[];
  /** Task 5 (observation-face, OWNER-signed): the run's OBSERVED phases
   *  face — the query-time matcher (declared artifacts rows × stored
   *  declarations × canonical events) over the binding profile's
   *  declarations. ABSENT (the absence law) == the binding profile
   *  declares NO artifacts row with a path: the web renders every
   *  declared node unobserved — never a crash, never a fabricated
   *  carrier. Zero stored declarations is NOT absence: the face rides
   *  with every node `unobserved`. DETAIL-only (the list face never
   *  carries it). */
  phases?: StepPhaseRow[];
}

/** One observed instance in a `steps.phases` row (Task 5 wire, design
 *  Q3): pure observed facts — event_id + seq + ts + the VERBATIM-
 *  matched declared path. NO marker, NO skill (the recognition face
 *  stays CUT); `worker_id` rides ONLY when the event's trace carries
 *  one (never fabricated). Field names verbatim from the openapi. */
export interface StepPhaseInstance {
  event_id: string;
  seq: number;
  /** the event's occurred_at; null == clock not provided (never invented). */
  ts: string | null;
  /** present ONLY when the source stated it (trace worker_id). */
  worker_id?: string;
  /** the declared path the stored declaration matched VERBATIM
   *  (byte-for-byte — no normalization, the Review-Focus-3 law). */
  path: string;
}

/** A `steps.phases` row (Task 5 wire, owner-signed): ONE declared node
 *  per row, IN DECLARATION order — the openapi item shape verbatim
 *  ({phase, status, span, instances}, all four required). Extends
 *  StepPhase, so the projector consumes the rows UNCHANGED (the RUN-
 *  level single source, Q4: `detail?.steps?.phases ?? []`). The BASE
 *  derivation emits ONLY `observed` (>=1 instance — evidence present)
 *  or `unobserved` (zero instances — observed-absence, a DISPLAY
 *  state, never a failure claim); the done_when overlay may ride
 *  `done` on a satisfied node (a node-level `done` != workflow
 *  complete — the #3 overclaim law). */
export interface StepPhaseRow extends StepPhase {
  /** min/max of the instances' ts; null when no instance carries a
   *  clock (no invented clocks, ever). */
  span: { start: string | null; end: string | null } | null;
  /** the observed declarations in seq order (a total deterministic
   *  order — input row order never leaks). */
  instances: StepPhaseInstance[];
}

/** The projector's pure status vocabulary (uiProjector input type).
 *  The wire's observed face rides StepPhaseRow (above) — it EXTENDS
 *  this type, so the projector consumes the wire rows unchanged.
 *  `observed` (Task 5, design Q2) is the EVIDENCE word — evidence
 *  present; NOT `done` (a node-level observation never claims workflow
 *  completion — the #3 lifecycle truth). */
export interface StepPhase {
  phase: string;
  // `unobserved` is a DISPLAY state (observed-absence), not a failure.
  status: "done" | "failed" | "running" | "unknown" | "unobserved"
    | "observed";
}

// ---- tasks (fact-gated, survived full-cut: pure fact derivation) --------

/** The wire status vocabulary (argus/tasks.py TASK_STATUSES — the
 *  backend single source; off-vocabulary degrades to unknown). */
export type TaskStatus =
  | "done" | "failed" | "running" | "interrupted" | "timed_out" | "unknown";

export interface TaskEvidenceOccurrence {
  event_id: string;
  run_id: string;
  seq: number;
  /** absent == the carrier carried no clock (never invented). */
  occurred_at?: string;
  worker_id?: string;
  raw_ref?: string;
}

export interface TaskNode {
  task_id: string;
  source_kind: "worker_spawned" | "stage_marker";
  run_id: string;
  worker_id?: string;
  /** DISPLAY field only — identity is the composite key, never the text. */
  title?: string;
  status: TaskStatus;
  evidence: TaskEvidenceOccurrence[];
}

/** The ONE containment source: the explicit session-FK carrier
 *  trace.parent_worker_id — never inferred (design §0/§2.1). */
export interface TaskContainmentEdge {
  child_task_id: string;
  parent_ref: string;
  parent_target_kind: "task" | "run_root" | "unresolved";
  basis: string;
  evidence: TaskEvidenceOccurrence;
  /** absent == the parent is not a task (run_root / unresolved). */
  parent_task_id?: string;
}

export interface TaskAnomaly {
  type: "duplicate_task_identifier" | "cyclic_containment"
    | "conflicting_parent_reference";
  task_ids: string[];
  detail: string;
  evidence_event_ids: string[];
}

export interface TaskProjection {
  items: TaskNode[];
  containment_edges: TaskContainmentEdge[];
  /** present iff >=1 data-quality condition was observed. */
  anomalies?: TaskAnomaly[];
}

// ---- run detail (full-cut wire) -----------------------------------------

export interface RunDetail {
  run_id: string;
  title: string | null;
  started: string | null;
  stages: RunStage[];
  /** v0.0.9 H1 (audit amendment F-1): the read-time TASK HIERARCHY
   *  projection — gated by FACTS, not methodology. ABSENT == "No task
   *  data observed for this run." */
  tasks?: TaskProjection;
  /** v0.0.10.3 K4: the MINIMAL UI-projection set (profile id + declared
   *  display prose ONLY). ABSENT == no on-disk declaration. */
  profile_meta?: ProfileMeta;
  /** v0.0.10.3 K4/K5: the DECLARED faces — steps.graph +
   *  steps.reserved_groups. ABSENT == not declared (dark law). */
  steps?: StepsFace;
  /** 2026-12-17 live-test fix (ADDITIVE optional): the DERIVED
   *  phase<->worker facts (the live chip carrier) — worker-stated
   *  markers resolved against the bound profile (node id, or a check
   *  id some node's done_when references). ABSENT == no worker stated
   *  a resolvable phase (the absence law); the tasks-face derivation
   *  stays the fallback (pickPhaseWorkers). */
  phase_workers?: {
    phase: string;
    worker_id: string;
    /** v0.0.19 (worker/run artifacts, Task 5, ADDITIVE optional): the
     *  worker's derived artifact file count — PRESENT IFF > 0 (the
     *  absence law). ABSENT == the worker observed no artifacts: the
     *  per-worker "Artifacts" entry hides (never a dead/zero button). */
    artifact_count?: number;
  }[];
  /** 2026-12-17 fix loop on the DAG (Roy's decision, ADDITIVE optional):
   *  the DERIVED per-node rework counts from `iteration_marker` events —
   *  a check the client iterates toward (mark-iteration <check-id>)
   *  resolves to the node that GATES on it (the earliest declared gate).
   *  The workflow DAG renders a quiet "↻×N" badge on those nodes so a
   *  forward-only fix loop is visible. ABSENT == no iteration_marker
   *  resolved to a rework >= 1 (the absence law — never an empty list,
   *  never a 0). */
  node_reworks?: { phase: string; rework_count: number }[];
  /** v0.0.19 (worker/run artifacts, Task 5, ADDITIVE optional): the MAIN
   *  agent's derived artifact file count — PRESENT IFF > 0 (the absence
   *  law). ABSENT == the run observed no main-agent artifacts: the
   *  run-level "Artifacts" entry hides (never a dead/zero button). */
  artifact_count?: number;
}

export interface CanonicalEvent {
  event_id: string;
  occurred_at: string;
  source: { runtime: string; native_id: string; native_type: string; raw_ref: string };
  trace: { run_id: string; stage_id?: string | null; worker_id?: string | null; parent_worker_id?: string | null };
  seq: number;
  kind: string;
  payload: Record<string, unknown>;
  metadata?: Record<string, unknown>;
}

export interface EventPage {
  items: CanonicalEvent[];
  next_after_seq: number | null;
}

// ---- stats (full-cut wire) -----------------------------------------------

export interface ToolPerfRow {
  name: string;
  /** EVERY call counts; ok_n/fail_n only what a result ANSWERED —
   *  calls - ok_n - fail_n == pending (third state, never a silent fail). */
  calls: number;
  ok_n: number;
  fail_n: number;
  /** pinned nearest-rank p50 over paired call->result latencies;
   *  null == nothing measurable (absent != 0). */
  p50_ms: number | null;
}

export interface WorkerPerfRow {
  status_fold: RunStatus; // interrupted/timed_out folded to failed by backend law
  runs_n: number;         // WORKER STREAMS, main group excluded
  p50_ms: number | null;
  avg_ms: number | null;
}

export interface TrendBucket {
  ts: string; // bucket start, UTC ISO floored to the granularity
  /** v0.0.8 V-T (§7.5a): count columns carry TRUE numbers for every
   *  bucket in range — an event-less bucket is an OBSERVED zero of this
   *  datasource-window (null stays type-legal for pre-V-T payloads and
   *  is then rendered as an unobserved gap, never a zero). */
  runs_n: number | null;
  failed_n: number | null;
  tool_calls: number | null;
  /** tokens keep absent != 0: null == NO usage fact observed — the
   *  chart bridges across, it never zero-fills. */
  tokens_in: number | null;
  tokens_out: number | null;
}

export interface TrendsFace {
  granularity: "hour" | "day"; // span law over the window face (<=7d = hour)
  buckets: TrendBucket[];
  /** V-T I-3 ledger: runs whose START cannot be bucketed (present iff
   *  > 0; sum(runs_n) + unbucketed_runs == totals.runs). */
  unbucketed_runs?: number;
  /** v0.0.8 V4a ledger (VT-N-2, present iff > 0): FAILED runs excluded
   *  from every failed_n bucket — a subset of unbucketed_runs. */
  unbucketed_failed_n?: number;
}

export interface TokensFace {
  input: number | null;
  output: number | null;
  cache_read: number | null;
  reasoning: number | null;
  cost_estimated: number | null;
  cost_actual: number | null;
  n_runs_with_usage: number;
  missing_n: number; // totals.runs - n_runs_with_usage (absent != 0)
}

// GET /api/v1/stats — post-full-cut shape: by_methodology / verification /
// rework_count / avg_step_duration_ms / failure_facets / bottleneck /
// runs_with_verification faces are CUT (the interpretation + evidence
// grammar modules are gone). Every remaining key is REQUIRED (the
// backend emits them all; absent != 0 honesty rides `missing`).
export interface StatsResponse {
  totals: {
    runs: number;
    by_status: { done: number; running: number; failed: number; unknown: number };
  };
  duration: {
    avg_ms: number | null; p50_ms: number | null; count: number;
    /** v0.0.8 V1 §7.1 duration-validity law (additive optional key,
     *  present iff > 0): runs whose endpoints EXIST but are invalid —
     *  clock skew or an unparseable stamp. INVALID ⊆ missing; absent
     *  key == none observed. */
    invalid_n?: number;
  };
  window: { since: string | null; until: string | null };
  synthetic_datasets: string[];
  tool_calls_total: number;
  by_tool: ToolPerfRow[];
  worker_perf: WorkerPerfRow[];
  trends: TrendsFace;
  tokens: TokensFace;
  missing: Record<string, {
    value: number | null; n: number; missing_n: number; reason?: string;
  }>;
}

export interface ListRunsParams {
  runtime?: string;
  status?: RunStatus | "";
  /** v0.0.13 Run Project Grouping (Task 2, additive): filter the list by
   *  the run's DERIVED project (run_profile_bind → bound declaration's
   *  meta.project). A value no run carries answers an empty page — never
   *  an error. ABSENT == no project filter. */
  project?: string;
  limit?: number;
  cursor?: string;
}

/** GET /api/v1/projects (v0.0.13 Run Project Grouping, additive) — the
 *  distinct sorted project names of the BOUND runs (run_profile_bind →
 *  declared meta.project join). WRAPPED shape `{"projects": [...]}` (NOT
 *  a bare array — Task 2 review note 1); the UI project-filter dropdown's
 *  data source. Run-bound: a profile whose runs are all unbound (or that
 *  declares no project) never appears here. */
export interface ProjectList {
  projects: string[];
}

export class ApiError extends Error {
  code: string;
  status: number;
  constructor(code: string, message: string, status = 0) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

const base = (d: DataSourceEntry): string =>
  d.endpoint.replace(/\/+$/, "");

async function request<T>(d: DataSourceEntry, path: string, params?: Record<string, string | number | undefined>): Promise<T> {
  const url = new URL(base(d) + path, window.location.href);
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== "") url.searchParams.set(k, String(v));
    }
  }
  const rel = base(d) + path + (url.search || "");
  let res: Response;
  try {
    res = await fetch(rel);
  } catch (e) {
    throw new ApiError("network", `Cannot reach datasource: ${e instanceof Error ? e.message : String(e)}`);
  }
  if (!res.ok) {
    let code = `http-${res.status}`;
    let message = res.statusText || "Request failed";
    try {
      const body = await res.json();
      if (body && body.error) {
        code = body.error.code ?? code;
        message = body.error.message ?? message;
      }
    } catch {
      /* non-JSON error body — keep the http-status code */
    }
    throw new ApiError(code, message, res.status);
  }
  return (await res.json()) as T;
}

export const getInstanceInfo = (d: DataSourceEntry): Promise<InstanceInfo> =>
  request(d, "/api/v1/instance");

export const listRuns = (d: DataSourceEntry, params: ListRunsParams = {}): Promise<RunListPage> =>
  request(d, "/api/v1/runs", {
    runtime: params.runtime,
    status: params.status,
    project: params.project,
    limit: params.limit,
    cursor: params.cursor,
  });

/** v0.0.13 Run Project Grouping (Task 3): the project roster for the
 *  runs-list filter dropdown — the wrapped {"projects": [...]} face of
 *  GET /api/v1/projects (the client reads `.projects`, never a bare
 *  array; Task 2 review note 1). Run-bound roster (full-mask law). */
export const listProjects = (d: DataSourceEntry): Promise<ProjectList> =>
  request(d, "/api/v1/projects");

export const getRunDetail = (d: DataSourceEntry, runId: string): Promise<RunDetail> =>
  request(d, `/api/v1/runs/${encodeURIComponent(runId)}`);

export const listRunEvents = (d: DataSourceEntry, runId: string, afterSeq?: number, limit?: number): Promise<EventPage> =>
  request(d, `/api/v1/runs/${encodeURIComponent(runId)}/events`, { after_seq: afterSeq, limit });

export const getStats = (d: DataSourceEntry): Promise<StatsResponse> =>
  request(d, "/api/v1/stats");

// v0.0.19 (worker/run artifacts, Task 7): the two artifact faces. The
// wire shape is the Task 6 PURE MODEL's ArtifactFace ({files: ...}) —
// one source, no drift (see the import at the top of this file).

/** The worker's artifact face (GET .../workers/{worker_id}/artifacts):
 *  the net-state files the worker touched, ordered by first-observation
 *  seq. 404 -> run-not-found (the ErrorEnvelope the request() throws). */
export const getWorkerArtifacts = (
  d: DataSourceEntry, runId: string, workerId: string,
): Promise<ArtifactFace> =>
  request(d, `/api/v1/runs/${encodeURIComponent(runId)}/workers/${encodeURIComponent(workerId)}/artifacts`);

/** The run-level (main agent) artifact face (GET .../artifacts): the
 *  main stream's own net-state files. Same 404 shape. */
export const getRunArtifacts = (
  d: DataSourceEntry, runId: string,
): Promise<ArtifactFace> =>
  request(d, `/api/v1/runs/${encodeURIComponent(runId)}/artifacts`);
