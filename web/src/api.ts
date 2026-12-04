// Typed client for the Argus v0.0.3 HTTP surface (contracts/argus.openapi.yaml
// frozen at a4258d5). Base URL always comes from the registry entry.
// 4xx/5xx carry the ErrorEnvelope {error:{code,message,details?}} shape.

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
  methodology: string;
  stages_done: number;
  stages_total: number;
  status: RunStatus;
  /** Contract amendment 2026-12-01 (Roy, additive/wire-compatible):
   *  source runtime id(s) — single id when uniform, comma-joined sorted
   *  ids when the run spans runtimes, null when no events (defensive).
   *  Absent == pre-amendment server. */
  runtime?: string | null;
  dev_activity?: boolean | null; // absent == not asserted — tolerate
}

export interface RunListPage {
  items: RunSummary[];
  next_cursor: string | null;
}

export interface ToolCall {
  name: string;
  ok: boolean;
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
}

export interface RunStage {
  name: string;
  kind: "plan_task" | "review" | "gate" | "other";
  status: RunStatus;
  started: string | null;
  ended: string | null;
  worker: RunWorker | null;
}

// v0.0.6 AMENDMENT 2026-12-02 (contracts/argus.openapi.yaml RunDetail schema,
// OWNER-approved additive; ledger-R5 frozen shape). ALL keys optional —
// consumers MUST tolerate absence (old servers) and null (legacy
// recognition). `steps`/`verification_hints` are co-present/co-absent and
// appear ONLY when the methodology resolves to a registered workflow
// descriptor (semantic-pipeline §Derivation) — there is NO steps:null case;
// absence IS the generic-view signal (stepsModel.railRows keys on it).
export type Recognition =
  | "recognized" | "insufficient-evidence" | "unrecognized" | "unknown"
  // v0.0.7.1 T1 (openapi enum append, design C4/R13): >=2 registered
  // adapters carry STRONG-tier evidence at once — no single attribution.
  | "ambiguous";

export interface StepInstance {
  marker: string;   // verbatim fingerprint hit
  skill: string;    // descriptor key (marker suffix)
  event_id: string; // canonical event carrying the observation
  seq: number;
  ts: string | null; // null == clock not provided (never invented)
  worker_id: string; // owning worker; root worker == run_id
  ordinal: number;   // 1-based per-skill occurrence counter
}

export interface StepPhase {
  phase: string;
  // `unobserved` is a DISPLAY state (observed-absence), not a failure.
  status: "done" | "failed" | "running" | "unknown" | "unobserved";
  // null when no instance carries a ts (no invented clocks).
  span: { start: string | null; end: string | null } | null;
  instances: StepInstance[];
  /** v0.0.7.1 T3 additive (openapi StepLayer; design C9): the phase's
   *  SKILL_STEPS descriptor rows rendered — the Step layer between Stage
   *  and Activity. ABSENT == a run from before this amendment; EMPTY ==
   *  the phase's skills carry no explicit numbered steps (stage-direct,
   *  never invented). */
  steps?: StepLayer[];
}

// v0.0.7.1 T3 additive read model (openapi StepLayer; brief §1, design
// C9): step STATUS is event-derived ONLY — done requires >=1 evidence
// event for EVERY cited evidence class (marker 數量 != 完成數); unknown
// == partial evidence, never guessed to done.
export interface StepLayer {
  step_id: string;               // descriptor row identity (skill:N)
  title: string;                 // SKILL.md wording, verbatim
  status: "done" | "failed" | "running" | "unknown" | "unobserved";
  evidence: string[];            // canonical event ids (seq order); EMPTY
  //   == nothing observed — never an inference of success from emptiness
  /** v0.0.7.1 T4 additive (openapi StepLayer): false == the descriptor
   *  marks this step INTERNAL by definition (observable:False in the
   *  adapter table) — no event surface can evidence it. The UI renders
   *  the honest internal row, NEVER an unobserved-lookalike. Absent /
   *  true == observable (the pre-amendment reading — tolerate). */
  observable?: boolean;
}

// v0.0.7.1 T3 additive read model (openapi RelationEdge; design C3/R11,
// owner brief §4): graded relations over ids the run ALREADY ships — no
// new entities, no fabricated uuids (R11). strength law (R11): explicit
// id / parent-child session / source-event carrier == confirmed; same
// path / temporal proximity / name similarity == inferred ONLY. `basis`
// states the carrier or names the heuristic verbatim.
export interface RelationEdge {
  kind: "delegation" | "produced" | "verified-by" | "candidate";
  a_type: "run" | "worker" | "tool_call" | "activity" | "artifact"
  | "verification";
  a_id: string;
  b_type: "run" | "worker" | "tool_call" | "activity" | "artifact"
  | "verification";
  b_id: string;
  strength: "confirmed" | "inferred";
  basis: string;
}

export interface WorkflowSteps {
  phases: StepPhase[];             // declaration order — never re-sorted here
  order_notes: { from_phase: string; to_phase: string }[]; // rework = recovery
}

// v0.0.7 T2 additive read model (openapi ArtifactEntry/ArtifactOccurrence):
// one entry per distinct path (first-occurrence order), occurrences seq
// ascending. `stage` rides the OCCURRENCE (ledger D3 ruling), never the
// entry. `ok` verbatim from the paired tool_result; null == 未觀察到.
export interface ArtifactOccurrence {
  event_id: string;
  seq: number;
  occurred_at: string;
  worker_id: string;
  ok: boolean | null;
  call_name: string | null;
  stage: string | null;
}

export interface ArtifactEntry {
  path: string;
  kind: string;
  occurrences: ArtifactOccurrence[];
}

export interface VerificationHint {
  hint: string;           // open value space (test-observed / vcs-observed today)
  event_id: string;
  ts: string | null;
  ok: boolean | null;     // paired tool_result verbatim; null == no result seen
}

// v0.0.7.1 T2 additive read model (openapi VerificationRecord/
// VerificationEvidence; design C1/C7, ruling R9): the evidence-closed-loop
// derivation. ABSENT key == nothing observed (never [], never null — iron
// law 2). verification_hints is DEPRECATED for one version alongside it.
export interface VerificationEvidence {
  event_id: string;
  source: "ok" | "exit_code" | "status" | "prose"; // R9 priority surface
  exit_code: number | null;  // only for source "exit_code"; null == absence
  strength: "confirmed" | "inferred"; // id pairing vs name-FIFO (C6)
  raw_ref: string;           // raw:// hop (brief §3)
  ts: string | null;
}

export interface VerificationRecord {
  id: string;                // deterministic derivation key (not stored)
  check: "test" | "build" | "lint" | "review";
  status: "passed" | "failed" | "partial" | "not_observed" | "not_applicable";
  /** v0.0.7.1 T3 additive (openapi, ruling R14'): WHY the run reads
   *  not_observed although execution completed — the registered check-
   *  grammar table (argus/check_grammars.py, R15) found no result
   *  summary to cite: "Command finished normally; outcome not observed." (check_
   *  grammars.NOT_OBSERVED_BASIS). null/absent ==
   *  every other state of the law answered directly. */
  basis?: string | null;
  self_reported: boolean;    // 自述 != verified — never promoted (§3)
  tool: string | null;
  command: string | null;
  evidence: VerificationEvidence[];
  links: {
    step: string | null;     // T3 lands it (span-membership, query.py
    //   _land_verification_steps): first containing step span by START
    //   order claims the verification; null == no span contains any
    //   evidence ts (未觀察到, never a guessed attribution)
    artifacts: { event_id: string; path: string;
                 strength: "confirmed" | "inferred" }[];
  };
  tdd: {
    cycle: "red-green-incomplete" | "red-green" | "green-only" | "none";
    red: string | null;      // event id carrying the failure
    green: string | null;    // event id carrying the pass
    strength: "confirmed" | "inferred";
  };
}

export interface RunDetail {
  run_id: string;
  title: string | null;
  started: string | null;
  methodology: string;
  dev_activity?: boolean | null;
  /** v0.0.6 additive (§Recognition): always present on new servers; absent
   *  == old server, null == legacy record (read face derives live). */
  recognition?: Recognition | null;
  steps?: WorkflowSteps;
  verification_hints?: VerificationHint[];  // DEPRECATED v0.0.7.1 (one
  //   version coexistence with `verifications` — CHANGELOG note)
  /** v0.0.7.1 T2 additive (design C1/C7, ruling R9): verification
   *  derivation v2 — derives for EVERY run; ABSENT == nothing observed. */
  verifications?: VerificationRecord[];
  stages: RunStage[];
  /** v0.0.7 additive (design §3.3): the run's artifact roll-up. ABSENT
   *  when the run carries zero artifact events (iron law 2 — an empty
   *  list never ships); occurrence `stage` is per-occurrence (D3). */
  artifacts?: ArtifactEntry[];
  /** v0.0.7.1 T3 additive (design C3/R11, owner brief §4): graded
   *  relations, pure query-time derivation. Appears ONLY when at least
   *  one edge was derived — ABSENT == nothing observed (iron law 2: an
   *  empty list never ships). */
  relations?: RelationEdge[];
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

export interface Evidence {
  type: "fingerprint" | "declared";
  ref: string;
  value: string;
}

export interface InterpretationRecord {
  interpretation_id: string;
  run_id: string;
  methodology: string | null;
  dev_activity: boolean | null;
  /** v0.0.6 additive (openapi InterpretationRecord.recognition): append-time
   *  observational-completeness judgment. Absent == pre-v0.0.6 record;
   *  null == legacy NULL column (read face derives — never rewrites). */
  recognition?: Recognition | null;
  evidence: Evidence[];
  supersedes: string | null;
  produced_by: string;
  created_at: string;
}

export interface InterpretationResponse {
  current: InterpretationRecord | null;
  history: InterpretationRecord[];
}

// GET /api/v1/stats — v0.0.4 T3 contract amendment (OWNER approved 12/01),
// openapi StatsResponse VERBATIM (additionalProperties:false on every
// object). Note the pieces the card model depends on: by_status carries the
// FOURTH 'unknown' bucket (R-T3-1 footnote — sum(by_status) == totals.runs
// is the honesty law), duration.count is the denominator the avg card must
// expose, and synthetic_datasets (the `demo:` probe) is the ONLY source
// the UI demo banner may key off. Staleness (openapi description, binding
// for clients): /stats is NOT event-driven — refetch on the SAME cadence
// that invalidates the runs list (SSE frame -> refetch both).
export interface StatsResponse {
  totals: {
    runs: number;
    by_status: { done: number; running: number; failed: number; unknown: number };
  };
  by_methodology: Record<string, number>;
  duration: { avg_ms: number | null; p50_ms: number | null; count: number };
  window: { since: string | null; until: string | null };
  synthetic_datasets: string[];
  // ---- v0.0.7.1 T5 ADDITIVE (openapi StatsResponse): every key optional
  // — an old server OMITS them (never null-filled by the client; the card
  // model renders NOT_AVAILABLE, 缺資料不可當 0). `verification` counts
  // RECORDS (self_reported rows live inside not_observed by backend law
  // and are carved in .self_reported). `missing` carries the per-metric
  // honesty triplet {value, n, missing_n, reason?}.
  runs_with_verification?: number;
  verification?: {
    passed?: number; failed?: number; partial?: number;
    not_observed?: number; not_applicable?: number;
    records_total?: number; self_reported?: number;
  };
  rework_count?: number;
  tool_calls_total?: number;
  avg_step_duration_ms?: number | null;
  missing?: Record<string, {
    value: number | null; n: number; missing_n: number; reason?: string;
  }>;
}

export interface ListRunsParams {
  runtime?: string;
  methodology?: string;
  status?: RunStatus | "";
  limit?: number;
  cursor?: string;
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
    methodology: params.methodology,
    status: params.status,
    limit: params.limit,
    cursor: params.cursor,
  });

export const getRunDetail = (d: DataSourceEntry, runId: string): Promise<RunDetail> =>
  request(d, `/api/v1/runs/${encodeURIComponent(runId)}`);

export const listRunEvents = (d: DataSourceEntry, runId: string, afterSeq?: number, limit?: number): Promise<EventPage> =>
  request(d, `/api/v1/runs/${encodeURIComponent(runId)}/events`, { after_seq: afterSeq, limit });

export const getRunInterpretation = (d: DataSourceEntry, runId: string): Promise<InterpretationResponse> =>
  request(d, `/api/v1/runs/${encodeURIComponent(runId)}/interpretation`);

export const getStats = (d: DataSourceEntry): Promise<StatsResponse> =>
  request(d, "/api/v1/stats");
