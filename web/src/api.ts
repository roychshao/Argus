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
  /** Contract amendment v0.0.8 R3b (owner ruling B, ledger 12/05,
   *  additive/wire-compatible): whole-ms run duration from the backend's
   *  ONE duration law (start -> main-stage terminal run_status).
   *  Absent == unmeasured run (never null, never 0) — tolerate. */
  duration_ms?: number;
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

// v0.0.8.1 T2 additive read model (contracts/argus.openapi.yaml
// SddTaskEvidence/SddEvidenceLine/SddScriptRun — AMENDMENT 2026-12-05,
// OWNER-approved; design 2026-12-05-argus-v0081 §2.3). SHAPES ARE
// VERBATIM FROM THE CONTRACT: keys, enums and required lists mirror
// components/schemas one-for-one (additionalProperties:false on every
// object), sddEvidenceModel.test.ts face-pins each key set. Evidence
// tiers (semantic-pipeline §15): mechanical == registered SDD script +
// GREEN result pairing; file-landed == an observed write/append on a
// contract path carrying a ledger line; claim-only == assistant prose
// alone — self_reported, never promoted (ADR-0002). ABSENT
// `sdd_evidence` == no methodology carrier observed (iron law 2 — an
// empty list never ships on the wire; a present key always has >=1
// observation or script invocation somewhere).
export interface SddEvidenceLine {
  kind: "task-complete" | "fix-round" | "ruling" | "parked" | "final-review"
  | "minor-deferred" | "ledger-identity";   // the 7 grammar rows
  text: string;                             // VERBATIM matched line
  text_digest: string;                      // sha256 hex, cross-channel id
  strength: "file-landed" | "claim-only";
  path?: string | null;                     // carrier path; prose == null
  event_id: string;
  raw_ref?: string;
  ts?: string | null;
}

export interface SddScriptRun {
  script: "task-done" | "task-brief" | "task-start" | "review-package"
  | "sdd-workspace";                        // the 5-name registry
  task_n?: number | null;                   // command grammar ONLY
  green: boolean | null;                    // null == outcome never observed
  exit_code?: number | null;
  event_id: string;
  result_event_id?: string | null;          // null == call never answered
  raw_ref?: string;
  ts?: string | null;
}

export interface SddTaskEvidence {
  task_n: number | null;                    // null == run-level record
  status: "mechanical" | "file-landed" | "not_observed";
  lines: SddEvidenceLine[];                 // derivation seq order
  script_runs: SddScriptRun[];
}

// v0.0.9 H1 additive read model (contracts/argus.openapi.yaml
// TaskNode/TaskContainmentEdge/TaskEvidenceOccurrence — AMENDMENT
// 2026-12-06, OWNER-approved per the 12/06 instruction §2 + design §0 H1
// row). SHAPES ARE VERBATIM FROM THE CONTRACT: keys, enums and required
// lists mirror components/schemas one-for-one (additionalProperties:false
// on every object), tasksModel.test.ts face-pins each key set against the
// shipped openapi file. THE FACT GATE (audit amendment F-1, generic-face
// audit #17): the `tasks` key is gated by FACTS, not methodology — it
// appears on EVERY run whose stream carries >=1 task fact
// (worker_spawned / stage_marker plan_task). ABSENT == "No task data
// observed for this run." (never null, never an empty outer object —
// iron law 2). Tasks observed with NO hierarchy fact ship
// containment_edges == [] — the inner empty array is the honest
// zero-record statement distinguishing the two §2.2 states. NO DEPENDENCY
// FIELD SHIPS: the event model carries no explicit dependency carrier, so
// a dependency is always and only "Not observed" on this wire (§2.1/§2.2
// separate-concepts law — absence == never recorded, never a guess).
export type TaskStatus =
  // the CLOSED canonical EventStatus vocabulary verbatim (openapi
  // EventStatus): `unknown` == the stream never said — absence, not
  // zero, not done; `interrupted` stays interrupted, never folded.
  | "done" | "failed" | "running" | "interrupted" | "timed_out" | "unknown";

export interface TaskEvidenceOccurrence {
  event_id: string;                    // the canonical event carrying the fact
  run_id: string;
  seq: number;
  worker_id?: string;                  // ABSENT == root stream, never guessed
  occurred_at?: string | null;         // null == clock not provided
  raw_ref?: string;                    // iron law 3 pointer into the Raw Store
}

export interface TaskNode {
  task_id: string;                     // stable composite identity (worker:/
  //   marker:) — DISTINCT from `title`, never derived from it (§2.2)
  source_kind: "worker_spawned" | "stage_marker";
  run_id: string;
  worker_id?: string;                  // ABSENT == no dedicated worker observed
  title?: string;                      // display ONLY; ABSENT == source never
  //   said; takes NO part in identity or edge decisions (§2.1 law)
  status: TaskStatus;
  evidence: TaskEvidenceOccurrence[];  // seq-ascending; >1 event for one
  //   worker identity == duplicate_task_identifier (also in anomalies)
}

export interface TaskContainmentEdge {
  child_task_id: string;
  parent_ref: string;                  // trace.parent_worker_id VERBATIM
  parent_task_id?: string;             // ONLY when parent_target_kind == task
  parent_target_kind: "task" | "run_root" | "unresolved";
  basis: string;                       // the carrier, in words (R11 audit trail)
  evidence: TaskEvidenceOccurrence;    // FIRST carrier event — provenance anchor
}

export interface TaskAnomaly {
  type: "duplicate_task_identifier" | "cyclic_containment"
  | "conflicting_parent_reference";
  task_ids: string[];
  detail: string;                      // observation, never a cause claim
  evidence_event_ids?: string[];
}

export interface TaskProjection {
  items: TaskNode[];                   // derivation order, minItems 1
  containment_edges: TaskContainmentEdge[]; // [] == hierarchy NOT recorded
  anomalies?: TaskAnomaly[];           // ABSENT == nothing malformed observed
}

// v0.0.9 K1 additive read model (contracts/argus.openapi.yaml
// ReworkInstance/ReworkAttempt/ReworkSummary — AMENDMENT 2026-12-06,
// OWNER-approved per the 12/06 instruction §3 + design §0 Rework row,
// semantic-pipeline §17). SHAPES ARE VERBATIM FROM THE CONTRACT: keys,
// enums and required lists mirror components/schemas one-for-one
// (additionalProperties:false on every object); reworkModel.test.ts
// face-pins each key set against the shipped openapi file. THE WIRE
// ALREADY SHIPS THIS KEY (argus/rework.py:derive_rework, merged in K1)
// — this block is frontend exposure of an existing fact channel, NOT a
// contract change. THREE deterministic signal lanes only; `linkage`
// grades the attempt link with the R9 chain's own vocabulary; no cause
// field can exist (§3.1 no-blame law) and NO RATE FIELD SHIPS (§3.2:
// no defensible denominator — counts only). ABSENT `rework` key ==
// "No rework observed." (iron law 2: never null, never an empty array).
export type ReworkSignal =
  | "phase_regression" | "ledger_fix_round" | "verification_retry";
export type ReworkLinkage = "confirmed" | "inferred";
export type ReworkOutcome = "passed" | "failed" | "unanswered" | "not_observed";

export interface ReworkAttemptDetail {
  // lane 1 — landed ledger line
  path?: string;
  text_digest?: string;
  strength?: "file-landed";
  round?: number;
  of?: number;
  // lane 2 — rail instance of the involved phase
  phase?: string;
  skill?: string;
  marker?: string;
  ordinal?: number;
  phase_status?: StepPhase["status"];
  // lane 3 — the check occurrence
  check?: "build" | "lint" | "review" | "test";
  command?: string;
  tool?: string | null;
  result_event_id?: string;
}

export interface ReworkAttempt {
  seq: number;                        // the fact-stream order carrier
  event_id: string;                   // the attempt's carrying event
  raw_ref?: string;                   // iron law 3 pointer into the Raw Store
  occurred_at?: string;               // ABSENT == no clock observed
  worker_id?: string;                 // ABSENT == never attributed
  outcome?: ReworkOutcome;            // ABSENT on lanes whose fact says no verdict
  gap_ms?: number;                    // ABSENT == timing not observed / invalid
  detail?: ReworkAttemptDetail;       // ABSENT == the fact carries no lane payload
}

export interface ReworkEvidenceHop {
  event_id: string;
  seq: number;
  occurred_at?: string;               // ABSENT == no clock observed
  raw_ref?: string;                   // ABSENT == no twin ref of its own
}

export interface ReworkInstanceTarget {
  task_n?: number;                    // lane 1
  phases?: { from: string; to: string }; // lane 2
  check?: "build" | "lint" | "review" | "test"; // lane 3
  command?: string;
  tool?: string | null;
  linked_from_command?: string;       // lane 3 similarity arm
}

export interface ReworkInstance {
  id: string;                         // deterministic rw-<sha1 12> key
  signal: ReworkSignal;
  linkage: ReworkLinkage;
  target: ReworkInstanceTarget;
  attempt_count: number;              // observed recurrences, never a rate
  first_seq: number;
  last_seq: number;
  workers?: string[];                 // ABSENT == every attempt silent
  resolution?: "resolved" | "unresolved"; // ABSENT == never stated
  attempts: ReworkAttempt[];          // chronological, deterministic
  evidence: ReworkEvidenceHop[];      // provenance hop union
}

export interface ReworkSummary {
  instances: number;
  by_signal: Record<ReworkSignal, number>;
  confirmed_n: number;
  inferred_n: number;
  unresolved_instance_ids?: string[]; // present iff non-empty
  unanswered_instance_ids?: string[]; // the fourth state, distinct
}

export interface ReworkProjection {
  instances: ReworkInstance[];        // minItems 1 — an empty list never ships
  summary: ReworkSummary;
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
  /** v0.0.11 A5 additive (schema-spec §5 PLANE-2 — nested additive of the
   *  existing verifications component; wire application pending the
   *  option-(a) deferral, fixture-fed). FULL multiset bound to this
   *  coordinate — every occurrence ships, a passed row NEVER offsets a
   *  failed one (§15 4A same-source law). ABSENT == the plane face was
   *  never derived (pre-v0.0.11 record face). */
  occurrences?: VerificationOccurrence[];
  /** v0.0.11 A5 additive (schema-spec §5 PLANE-3): read-time derived
   *  display aggregate. ABSENT == not derived. */
  aggregate?: VerificationAggregate;
  tdd: {
    cycle: "red-green-incomplete" | "red-green" | "green-only" | "none";
    red: string | null;      // event id carrying the failure
    green: string | null;    // event id carrying the pass
    strength: "confirmed" | "inferred";
  };
}

// v0.0.11 A0 schema (docs/superpowers/plans/2026-12-08-argus-schema-spec.md
// 附錄 A — the STAGED openapi draft). WIRE APPLICATION PENDING THE
// OPTION-(A) DEFERRAL (plan §0-2 / schema-spec §8: the openapi node is not
// applied to contracts/argus.openapi.yaml; the backend ships neither key
// today — both stay DARK). The UI consumes these OPTIONAL shapes through
// vitest fixtures ONLY; every key/enum below mirrors 附錄 A field-by-field
// (key-set face-pin: views/RunDetailA5.test.ts).
export interface DeclaredStepRow {
  /** display ordinal — NEVER a cross-version comparison input (REV4 §2.6) */
  ordinal?: number;
  /** the declared entry text, verbatim (class-(i) assertion row) */
  text?: string;
  /** normalized-text identity key (REV4 §2.6) */
  row_key?: string;
}

export interface CandidateList {
  /** class-(ii) registration (REV4 §3.2 R3) — NEVER enters absent verdicts */
  heading?: string;
  line_lo?: number;
  line_hi?: number;
  item_n?: number;
  sha256?: string;
}

export interface SkillContractEntry {
  skill_id: string;
  /** sha over the RAW-PLANE full text (§1 contract_sha256 row);
   *  absent == the load never answered — no sha fact exists yet */
  contract_sha256?: string;
  declared_via: "present" | "absent";
  detected_via: "event" | "not_observed";
  steps_status?: "established" | "not_established" | "not_observed";
  declared_steps?: DeclaredStepRow[];
  candidates?: CandidateList[];
}

export interface ContractWindow {
  /** W_k = [rank(L_k), rank(L_k+1)) — the two name-cards of ONE object
   *  (REV5 §5-5); seq_hi null == open to run end (REV5 §5-4) */
  load_ordinal: number;
  seq_lo: number;
  seq_hi?: number | null;
}

export interface ContractVersionRef {
  sha: string;
  load_ordinal: number;
}

export interface EvidenceEventRef {
  event_id: string;
  seq?: number;
  raw_ref?: string;
}

export interface DeviationSource {
  window: ContractWindow;
  /** REQUIRED per schema-spec 附錄 A DeviationSource
   *  (required: [window, contract_sha, evidence]) — the window's
   *  contract version (64-hex, raw-plane sha). F-A5-R1 closeout: the
   *  TS face previously widened this to optional, contradicting the
   *  authoritative draft; a fired source row always names the
   *  declaration domain it was adjudicated under. */
  contract_sha: string;
  evidence: EvidenceEventRef[];
}

export type DeviationKind =
  | "Missing" | "Skipped" | "Out of Order" | "Modified" | "Unverified";

export interface DeviationEntry {
  skill_id: string;
  /** the five-name catalogue is FROZEN (BASE §C.1 / REV4 §7) — not_observed
   *  is NEVER a sixth kind (§4: it is a step_observation display state) */
  kind: DeviationKind;
  /** row identity (skill_id, assertion_row_key, kind) — REV4 §2.5 */
  assertion_row_key: string;
  sources: DeviationSource[];
  /** derived ⋃(sources.contract_sha), never hand-filled (REV4 §2.6) */
  contract_versions?: ContractVersionRef[];
  strength?: "confirmed" | "inferred";
  /** catalogue subdivision (e.g. not_executed / no_result — REV4 §4.3) */
  sub_state?: string;
  /** 鄰近觀察描述, never a negative verdict (§11 wording law) */
  not_observed_context?: string;
  /** convenience projection of ⋃sources.evidence for old readers
   *  (REV4 §2.6 additive) — ONE rendering law: the face reads sources[],
   *  this union is NEVER rendered as a second family */
  observed_evidence?: EvidenceEventRef[];
}

export interface VerificationOccurrence {
  /** PLANE-2 material (schema-spec §5): verdict passed/failed/null ==
   *  outcome not observed; a passed occurrence NEVER offsets a failed one */
  verdict: "passed" | "failed" | null;
  /** occurrence provenance: (window, sha) */
  window?: ContractWindow;
  contract_sha?: string;
}

export type VerificationAggregate = "passed" | "failed" | "mixed" | "no-result";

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
  /** v0.0.8.1 T2 additive (openapi RunDetail.sdd_evidence; design
   *  §2.3): the SDD evidence rail for evidence-grammar registered runs.
   *  Appears ONLY when the methodology resolves to a registered
   *  evidence grammar AND >=1 carrier/script invocation was observed —
   *  ABSENT == recognized run, zero evidence observations (honest
   *  quiet, never an error); an EMPTY ARRAY NEVER SHIPS. */
  sdd_evidence?: SddTaskEvidence[];
  /** v0.0.9 H1 additive (openapi RunDetail.tasks; audit amendment F-1):
   *  the read-time TASK HIERARCHY projection — gated by FACTS, NOT by
   *  methodology: it ships on every run (recognized OR unrecognized)
   *  whose stream carries >=1 task fact. ABSENT == "No task data
   *  observed for this run." — the consumer mounts on THIS key, never
   *  on the rail/steps branch. */
  tasks?: TaskProjection;
  /** v0.0.9 K1 additive (openapi RunDetail.rework; semantic-pipeline
   *  §17): the read-time REWORK attempt-sequence projection — three
   *  deterministic signal lanes, linkage-graded, counts only (no rate,
   *  no cause). Gated by FACTS, not methodology: it ships on every run
   *  with >=1 observed recurrence. ABSENT == "No rework observed." —
   *  never null, never an empty array (iron law 2). */
  rework?: ReworkProjection;
  /** v0.0.11 A1/A5 additive (schema-spec §1/§8 — dark by absence: the
   *  serializer attaches NOTHING while the 顯形 flag is off; ABSENT key ==
   *  no skill carrier observed and none declared — NEVER null, NEVER an
   *  empty array (iron law 2). Wire application pending option-(a)
   *  deferral; the UI face is SkillPlane (components/SkillPlane.tsx). */
  skill_contracts?: SkillContractEntry[];
  /** v0.0.11 A3/A5 additive (schema-spec §4/§8): read-time derived
   *  deviation rows over the fact stream; the ledger completion arm is
   *  constant-false dark by law (LIMIT-1). ABSENT == the run carries no
   *  skill_def — NEVER an empty array or null (iron law 2); a PRESENT
   *  key ALWAYS has >=1 row (a defensive [] renders its own stated
   *  zero face). The UI face is DeviationBlock
   *  (components/DeviationBlock.tsx). */
  deviations?: DeviationEntry[];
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
// v0.0.8 T2 ADDITIVE deepening faces (openapi StatsResponse; every key
// optional — an older server omits them and the surfaces render NOT_AVAILABLE,
// never 0-filled). Shapes are VERBATIM from contracts/argus.openapi.yaml:
// by_tool rows, worker_perf rows, failure_facets, bottleneck, trends buckets
// (V-T §7.5a: count buckets carry TRUE numbers — an event-less bucket is an
// observed zero; null stays type-legal for pre-V-T payloads and renders as
// an unobserved gap bridged in dashed) and the tokens rollup.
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

export interface FailureFacetsFace {
  /** result-EVENT count per structured exit_code value (counts only,
   *  zero cause vocabulary — ruling 4A). */
  exit_code_hist: Record<string, number>;
  failed_verifications: number;
  /** stage_marker event count per stage_kind fact observed. */
  by_stage_kind: Record<string, number>;
}

export interface BottleneckFace {
  slowest_stage_p50: { step_id: string; p50_ms: number } | null;
  slowest_tool: { name: string; p50_ms: number } | null;
  /** order_note counts per (from_phase, to_phase) — a COUNT, never a
   *  causal claim (rail semantics law, ruling 4A). */
  rework_hotspots: { from_phase: string; to_phase: string; rework_n: number }[];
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
   *  from every failed_n bucket — a subset of unbucketed_runs. Closes
   *  the symmetric identity sum(failed_n) + unbucketed_failed_n ==
   *  totals.by_status.failed. Shapes are VERBATIM from the openapi. */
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

export interface StatsResponse {
  totals: {
    runs: number;
    by_status: { done: number; running: number; failed: number; unknown: number };
  };
  by_methodology: Record<string, number>;
  duration: {
    avg_ms: number | null; p50_ms: number | null; count: number;
    /** v0.0.8 V1 §7.1 duration-validity law (openapi, additive optional
     *  key, present iff > 0): runs whose endpoints EXIST but are invalid
     *  — clock skew or an unparseable stamp. They contribute NOTHING to
     *  avg/p50/count (never a zero-fill); V4b gives them a UI face so an
     *  invalid run never vanishes silently from the cohort view.
     *  INVALID ⊆ missing (runs - count); absent key == none observed. */
    invalid_n?: number;
  };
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
  // ---- v0.0.8 T2 ADDITIVE deepening (openapi StatsResponse; optional
  // keys, required list untouched — an older server omits them and every
  // face below renders its honest NOT_AVAILABLE empty line, never 0-fill).
  by_tool?: ToolPerfRow[];
  worker_perf?: WorkerPerfRow[];
  failure_facets?: FailureFacetsFace;
  bottleneck?: BottleneckFace;
  trends?: TrendsFace;
  tokens?: TokensFace;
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
