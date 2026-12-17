// uiProjector — v0.0.10.3 K5 (§4b): the PURE, DETERMINISTIC, MODEL-FREE
// UI projection.
//
//   ui_plan = project(profile.workflow + view_hints, steps observation)
//
// The flowchart/DAG/progress faces are ALL generated from data: the
// declared graph (wire `steps.graph`, K4), the declared view-hint rows
// (§4a activation), and the observation face (descriptor phases +
// order notes). NO face is keyed on a run's identity — the input type
// carries NO identity field AT ALL (the structural enforcement of the
// 12/11-12 ruling: render from the profile's declared data only; a
// name-keyed branch cannot even be expressed at the type level).
//
// SINGLE SOURCE: the view_hints closed vocabulary (lane_by / layout /
// tone / emphasize, roster :469) lives in argus/profiles/domains.py —
// the register door enforces it (validate()/FIELD_DOMAINS). This
// module RE-TYPES NO vocabulary: declared values pass through
// opaquely; the carrier pick compares the declared layout against the
// literals the renderers handle (a rendering contract with a safe
// fall-through, NOT a validation table). An off-vocabulary value —
// which the door reds, so it can never ride the wire — would fall
// through to the observation-face default instead of being guessed.
//
// UI RENDERING LAW (spec §2:84): declaration-face absence renders the
// `Unspecified` chip — never a CJK "none"/blank, and NEVER `No progress reported` (that
// word belongs to the OBSERVATION face, stepsModel). The plan carries
// the slot states (declared value or null + the unspecified list);
// the carriers render the chips.
//
// Determinism: same input -> deep-equal plan (no clocks, no
// randomness, stable iteration order). Purity: no I/O, no React, no
// store — the vitest legs feed it directly.

import type { StepPhase, WorkflowGraph } from "./api";
import { BOOTSTRAP_GROUP, META_GROUP } from "./wfTerms";

/** A declared view-hint row (the §4a closed vocabulary — values are
 *  OPEN strings here: the door (validate()/FIELD_DOMAINS) owns the
 *  domains; this module re-types nothing). The wire carry of these
 *  rows is a recorded gap (later knife) — the pure input is the
 *  projector's contract today. */
export interface ViewHintRow {
  lane_by?: string;
  layout?: string;
  tone?: string;
  emphasize?: string[];
}

/** A phase<->worker statement (Task 6, the query-time law, design §3):
 *  the phase a worker's event landed on + the worker that stated it —
 *  derived at query time from the event-derived faces (a stage_marker
 *  task's worker_id IS the stating event's trace.worker_id). NOTHING
 *  is stored and NOTHING is backend-side: the projector accumulates
 *  these per node; the carriers render the result or stay clean. */
export interface PhaseWorkerFact {
  phase: string;
  worker_id: string;
}

/** The node-level rework fact (2026-12-17 fix loop on the DAG, Roy's
 *  decision): the query-time iteration law derived a node's rework count
 *  from its iteration_marker events (a check the client iterates toward
 *  resolves to the node that gates on it). The DAG renders a quiet
 *  "↻×N" badge on nodes carrying one. rework_count >= 1 only (a single
 *  observation is a real zero, never a claim; the face is ABSENT — not
 *  zero — when nothing reworked). */
export interface NodeReworkFact {
  phase: string;
  rework_count: number;
}

export interface ProjectorInput {
  /** The DECLARED workflow graph (wire `steps.graph`, K4) —
   *  undefined/null == not declared. */
  graph?: WorkflowGraph | null;
  /** The DECLARED view-hint rows — undefined == nothing declared ->
   *  every hint slot renders Unspecified (the §2:84 law). */
  viewHints?: readonly ViewHintRow[] | null;
  /** The OBSERVATION face: descriptor phases in rail order (wire
   *  `steps.phases`). undefined == nothing observed. */
  phases?: readonly StepPhase[] | null;
  /** The observed order notes (wire `steps.order_notes`) — the
   *  recovery join source (an edge is "walked" ONLY on an exact
   *  (from,to) pair match; traversal is never inferred). */
  orderNotes?: readonly { from_phase: string; to_phase: string }[] | null;
  /** The DECLARED reserved group labels (wire `steps.reserved_groups`,
   *  K5 §4c). undefined == not declared -> the steps.py runtime mirror
   *  (stepsModel BOOTSTRAP/META) is the fallback, never the source. */
  reservedGroups?: readonly string[] | null;
  /** The phase<->worker statements (Task 6, the query-time law): the
   *  workers whose events landed on each phase, derived from the
   *  event-derived faces at projection time (phaseModel's
   *  phaseWorkerFacts). undefined/null == nothing stated -> every
   *  node's workers is [] (no chip, no expansion — the macro DAG
   *  stays clean; absence is a SHAPE, never a fabrication). */
  phaseWorkers?: readonly PhaseWorkerFact[] | null;
  /** The node-level rework statements (2026-12-17 fix loop on the DAG):
   *  per-node rework counts derived at query time from the run's
   *  iteration_marker events (the backend `node_reworks` face). A node
   *  named here carries reworkCount; every other node's is null (no
   *  badge). undefined/null == nothing reworked -> no badge anywhere (the
   *  absence law — absence is a shape, never a fabricated 0). */
  nodeReworks?: readonly NodeReworkFact[] | null;
}

export interface UiPlanNode {
  /** the node id — declared graph id or observed phase name. */
  id: string;
  label?: string;
  kind?: string;
  requiredness?: string;
  /** declared face: the node came from the profile's declared graph. */
  declared: boolean;
  /** observation face: the joined status when an observed phase name
   *  equals the node id (a data join, never an inference); null == no
   *  observation — renders `No progress reported` (the observation-face word,
   *  §2:84), NEVER the declaration word. */
  status: StepPhase["status"] | null;
  /** true == a declared emphasize pointer names this node (the L1
   *  law pins pointers to declared ids, so an observed-only node can
   *  never be emphasized). */
  emphasized: boolean;
  /** The subagent workers whose events landed on this phase (Task 6):
   *  distinct worker ids, first-stated order (deterministic). EMPTY ==
   *  no subagent event landed here — the carriers render NO chip and
   *  offer NO expansion (a main-only phase opens nothing; the macro
   *  DAG stays clean). Derived at projection time from the
   *  phaseWorkers statements — never stored, never inferred. */
  workers: string[];
  /** The fix-loop rework count (2026-12-17, Roy's decision): how many
   *  times this node was reworked, derived at projection time from the
   *  nodeReworks statements (the query-time iteration law) — never
   *  stored, never inferred. null == no rework fact (the node renders NO
   *  badge); >= 1 == the quiet "↻×N" badge rides the node. */
  reworkCount: number | null;
}

export interface UiPlanEdge {
  from: string;
  to: string;
  kind: string;
  on?: string;
  /** true == the EXACT (from,to) pair matches an order note (the
   *  recovery-arc mechanism renders it per §4d); false == an
   *  untraversed declared edge — gray solid, never dressed as walked
   *  (no dependency carrier ships on the wire; traversal is never
   *  inferred). */
  recovery: boolean;
  /** The REWORK COUNT for this edge (the observation law, Roy): for a
   *  declared ROLLBACK edge, (the number of observed plan_task markers
   *  at the edge's SOURCE stage) - 1 — the rework condition's firing
   *  count, derived purely from the observation face (the phaseModel
   *  1:1 law: one StepPhase per stage_marker task — counting phases
   *  per name IS counting markers). null == no count to claim: the
   *  source was never observed, or observed exactly once (zero reworks
   *  — a REAL zero the face never dresses as a claim; absence is never
   *  0 either). Forward edges and non-rollback kinds never carry one.
   *  The backend law (argus/tasks.count_reworks) keys on the SAME
   *  declared rollback rows over the canonical events — no wire field
   *  carries this number; it is derived here from the existing
   *  channels or not at all. */
  reworkCount: number | null;
}

export interface UiPlan {
  /** The carrier this plan picks: the declared layout slot verbatim
   *  when present, else the observation-face default "rail" (the
   *  built-in example IS rail — §4c). The dispatch compares against
   *  the literals the renderers handle and falls through to "rail" —
   *  a rendering contract, never a validation table. */
  carrier: string;
  /** the declared layout value verbatim, or null == the profile did
   *  not commit the slot (Unspecified chip face). */
  layout: string | null;
  /** last-declared-wins merge over the rows (deterministic; the
   *  roster's rows are a list — order is the declaration order). */
  laneBy: string | null;
  tone: string | null;
  /** declared emphasize node names — declaration order, deduped. */
  emphasize: string[];
  /** the declaration slots the profile did NOT commit — the carriers
   *  render these as Unspecified chips (§2:84: never a CJK "none"/blank, never
   *  the observation word). Slot NAMES are the plan's shape, not a
   *  re-typed value vocabulary. */
  unspecified: string[];
  nodes: UiPlanNode[];
  edges: UiPlanEdge[];
  /** the EFFECTIVE reserved group labels: the wire-declared list when
   *  present, else the steps.py runtime mirror (documented fallback). */
  reservedGroups: string[];
  /** progress facts over the OBSERVATION face: LIT/total across the
   *  observed phases — the `done` count is the LIT-node count (status
   *  `done` OR `observed`, Task 8/R2: the wire face's evidence word
   *  lights the node; `done` never appears at the run level); null ==
   *  nothing observed (never 0/0 — the absent face renders no progress
   *  claim). */
  progress: { done: number; total: number } | null;
}

/** The four declaration slots — the plan's SHAPE (a fixed interface),
 *  never a value-domain table. */
const HINT_SLOTS = ["lane_by", "layout", "tone", "emphasize"] as const;

export function project(input: ProjectorInput): UiPlan {
  const rows = input.viewHints ?? [];
  const graph = input.graph ?? null;
  const phases = input.phases ?? [];

  // --- declared hint slots: last-declared-wins (deterministic merge
  // over the declaration order; emphasize accumulates, deduped) ---
  let layout: string | null = null;
  let laneBy: string | null = null;
  let tone: string | null = null;
  const emphasize: string[] = [];
  const declaredSlots = new Set<string>();
  for (const row of rows) {
    if (row.layout !== undefined) { layout = row.layout; declaredSlots.add("layout"); }
    if (row.lane_by !== undefined) { laneBy = row.lane_by; declaredSlots.add("lane_by"); }
    if (row.tone !== undefined) { tone = row.tone; declaredSlots.add("tone"); }
    if (row.emphasize !== undefined) {
      declaredSlots.add("emphasize");
      for (const name of row.emphasize) {
        if (!emphasize.includes(name)) emphasize.push(name);
      }
    }
  }
  // --- the §2:84 law face: slots the profile did not commit ---
  const unspecified = HINT_SLOTS.filter((s) => !declaredSlots.has(s));

  // --- carrier pick: declared layout verbatim ?? the natural carrier.
  // A declared graph WITH edges IS a dependency structure — the dag
  // carrier is the honest rendering (an edge needs a graph face to be
  // SEEN; the rail cannot show dependencies). A graph without edges
  // (or no declaration) defaults to the rail. (pass-through + natural
  // default — NO enumeration beyond the two carriers this face
  // renders; the door owns the vocabulary) ---
  const hasDeclaredEdges = (input.graph?.edges?.length ?? 0) > 0;
  const carrier = layout ?? (hasDeclaredEdges ? "dag" : "rail");

  // --- nodes: declared graph first (declaration order), then the
  // observed-only phases (rail order); the status join is a data
  // equality on the id space, never an inference ---
  const statusOf = new Map<string, StepPhase["status"]>();
  for (const p of phases) {
    if (!statusOf.has(p.phase)) statusOf.set(p.phase, p.status);
  }
  // --- the phase<->worker accumulation (Task 6, the query-time law):
  // distinct worker ids per phase, first-stated order (deterministic).
  // The join is the SAME name equality as the status join — a worker
  // statement lands on the node whose id equals the stated phase, on
  // BOTH lanes (declared + observed-only). ---
  const workersOf = new Map<string, string[]>();
  for (const f of input.phaseWorkers ?? []) {
    const list = workersOf.get(f.phase);
    if (!list) {
      workersOf.set(f.phase, [f.worker_id]);
    } else if (!list.includes(f.worker_id)) {
      list.push(f.worker_id);
    }
  }
  // --- the node-level rework accumulation (2026-12-17 fix loop on the
  // DAG): the rework count per phase from the query-time iteration law.
  // The join is the SAME name equality as the status/worker joins — a
  // rework statement lands on the node whose id equals the stated phase,
  // on BOTH lanes. A node with no statement stays null (no badge; the
  // absence law — never a fabricated 0). ---
  const reworkOf = new Map<string, number>();
  for (const f of input.nodeReworks ?? []) {
    if (!reworkOf.has(f.phase)) reworkOf.set(f.phase, f.rework_count);
  }
  const nodes: UiPlanNode[] = [];
  const seen = new Set<string>();
  for (const n of graph?.nodes ?? []) {
    seen.add(n.id);
    nodes.push({
      id: n.id,
      label: n.label,
      kind: n.kind,
      requiredness: n.requiredness,
      declared: true,
      status: statusOf.get(n.id) ?? null,
      emphasized: emphasize.includes(n.id),
      workers: workersOf.get(n.id) ?? [],
      reworkCount: reworkOf.get(n.id) ?? null,
    });
  }
  for (const p of phases) {
    if (seen.has(p.phase)) continue;
    seen.add(p.phase);
    nodes.push({
      id: p.phase,
      declared: false,
      status: p.status,
      // an observed-only node can never carry a declared emphasize
      // pointer (L1 pins pointers to declared ids) — false by
      // construction, not by judgment.
      emphasized: false,
      workers: workersOf.get(p.phase) ?? [],
      reworkCount: reworkOf.get(p.phase) ?? null,
    });
  }

  // --- edges: declared verbatim; the recovery flag is an EXACT
  // (from,to) pair join against the order notes (§4d — an edge never
  // claims traversal it did not observe) ---
  const notePairs = new Set<string>();
  for (const n of input.orderNotes ?? []) {
    notePairs.add(`${n.from_phase}->${n.to_phase}`);
  }
  // --- the rework count (observation law, Roy): the rework condition
  // is a declared ROLLBACK out-edge; its firing count = (the number of
  // observed plan_task markers at the edge's SOURCE stage) - 1. The
  // observation face carries one StepPhase per stage_marker task (the
  // phaseModel 1:1 law), so counting phases per name IS counting
  // markers. A source observed 0 or 1 times claims NOTHING (null):
  // absence is never 0, and a single observation (zero reworks) is a
  // real zero the face never dresses as a claim. The "rollback"
  // literal is the rendering contract's own key (the same discipline
  // as the carrier pick below) — the door owns the vocabulary. ---
  const markerCount = new Map<string, number>();
  for (const p of phases) {
    markerCount.set(p.phase, (markerCount.get(p.phase) ?? 0) + 1);
  }
  const edges: UiPlanEdge[] = (graph?.edges ?? []).map((e) => {
    const n = e.kind === "rollback" ? (markerCount.get(e.from) ?? 0) : 0;
    return {
      from: e.from,
      to: e.to,
      kind: e.kind,
      on: e.on,
      recovery: notePairs.has(`${e.from}->${e.to}`),
      reworkCount: n >= 2 ? n - 1 : null,
    };
  });

  // --- progress facts: over the DECLARED workflow when a graph is
  // declared (the workflow's actual steps — "how far it has come" reads
  // X-of-Y declared steps done), else over the observation face.
  // LIT = `done` OR `observed` (Task 8, R2): the run-level wire face
  // (steps.phases, Q4 single source) emits the {observed, unobserved}
  // base PLUS `done` from the done_when overlay (a node whose every
  // declared ref is satisfied) — either word lights the count.
  // Counting both keeps the ONE progress math honest on BOTH faces:
  // the tasks-derived WORKER inner face (observedPhases fold) CAN
  // state `done`.
  // null == nothing to count (no declared graph AND nothing observed;
  // an absent face never renders a 0/0 claim) ---
  const isLit = (s: StepPhase["status"] | null | undefined): boolean =>
    s === "done" || s === "observed";
  const declaredNodes = graph?.nodes ?? [];
  const progress = declaredNodes.length > 0
    ? {
        done: declaredNodes.filter((n) => isLit(statusOf.get(n.id))).length,
        total: declaredNodes.length,
      }
    : phases.length > 0
      ? {
          done: phases.filter((p) => isLit(p.status)).length,
          total: phases.length,
        }
      : null;

  // --- effective reserved groups: wire-declared list ?? the steps.py
  // runtime mirror (documented fallback — never the source) ---
  const declaredReserved = input.reservedGroups;
  const reservedGroups = declaredReserved && declaredReserved.length > 0
    ? [...declaredReserved]
    : [BOOTSTRAP_GROUP, META_GROUP];

  return {
    carrier, layout, laneBy, tone, emphasize, unspecified,
    nodes, edges, reservedGroups, progress,
  };
}
