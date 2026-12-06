// workflowView.ts — v0.0.9 W1 pure read model for the WORKFLOW
// VISUALIZATION face (instruction 2026-12-06 §4). ONE competing model
// is the standing crime, so everything here reads the SAME projections
// every other face reads: the stages rail through stepsModel.railRows
// (the argus/steps.py semantics over the wire — first-appearance order,
// event-derived status folds, raw spans), the task projection through
// the H2 fact-gated `tasks` key, and the rework projection through the
// K1 fact-gated `rework` key. This module ONLY lays those facts out:
//
//  * LANE LAW — stage/phase lanes ride the rail's passthrough order
//    (steps.py's first-appearance order is the grammar; nothing here
//    re-sorts, renames or invents a phase). bootstrap is a lane,
//    dimmed, never a judgeable node; meta stays outside order
//    semantics under its own caption (stepsModel splitRail law).
//  * SEQUENCE LAW — the horizontal axis is canonical SEQ (the
//    fact-stream order every plane already trusts). Timestamps label
//    nodes where the events carry them; with no parseable clock the
//    view degrades to sequence placement + a stated "Time not
//    provided" — never an invented chronology, never equal-spaced
//    pseudo-time.
//  * PARALLELISM LAW (§4.1) — parallel bars are drawn ONLY where two
//    worker streams' OBSERVED intervals overlap (the stage face's
//    started/ended stamps). No overlap evidence == chronological
//    order, no parallel lanes — stated, not silently flattened.
//  * DEPENDENCY LAW (§4.1/§4.2) — the wire ships no dependency
//    carrier (H1/H2 law: the event model records none), so
//    dependenciesObserved is structurally FALSE and the renderer draws
//    ZERO dependency connectors. Sequence continuation lines are a
//    visually distinct, WEAKER grammar and are labelled as sequence —
//    temporal adjacency is never promoted to a causal edge
//    (mutation-pinned: the anti-inference knife below).
//  * REWORK MARKER LAW (§4.2/§3.1) — a marker attaches to a phase
//    lane ONLY through the lane's own fact (a phase_regression names
//    its from/to phases; a verification_retry's attempt seq+worker
//    lands inside the rail law's OWN evidence-window rule — the same
//    marker-window containment the backend uses for step evidence).
//    A ledger_fix_round names a task number, not a phase: it renders
//    in the run-level Rework face and attaches nowhere here. Linkage
//    grade (confirmed|inferred) rides every marker — inferred renders
//    muted + dashed + worded, never folded into the confirmed grammar.
//  * FIVE-STATE ENCODING (§4.2) — success / failure / interrupted /
//    pending / not-observed each carry their OWN shape + word, built
//    on the existing status vocabulary (stepsModel words, tasksModel
//    faces); unknown stays "Status unconfirmed" — never folded into
//    not-observed, interrupted never folds into done/failed (§5.3).
import type {
  ReworkInstance, RunDetail, StepPhase, TaskNode,
} from "./api";
import { railRows, splitRail, BOOTSTRAP_GROUP } from "./stepsModel";
import { markerPhaseNames } from "./reworkModel";

export type LanePhase = StepPhase;

// A lane node: ONE marker observation (the rail's instance verbatim),
// placed on the seq axis. Identity = the carrying event.
export interface WfNode {
  phase: string;
  skill: string;
  marker: string;
  ordinal: number;
  seq: number;
  ts: string | null;
  worker: string;         // root stream == run id (trace law)
  event_id: string;
  /** node status == the PHASE's shipped fold (a marker never
   *  establishes status — Roy amendment 1 carries through unchanged). */
  status: StepPhase["status"];
  /** rework grade on THIS node: how many lane-2/3 attempts land here. */
  reworkN: number;
  reworkLinkage: "confirmed" | "inferred" | null;
}

export interface WfMarker {
  id: string;
  signal: ReworkInstance["signal"];
  linkage: "confirmed" | "inferred";
  attemptCount: number;
  targetText: { from: string; to: string } | null;
  /** rail lanes this marker touches from its OWN facts (never layout). */
  phases: string[];
  resolution: "resolved" | "unresolved" | undefined;
}

export interface WfLane {
  phase: string;
  isBootstrap: boolean;
  status: StepPhase["status"];
  span: StepPhase["span"];
  nodes: WfNode[];
  workers: string[];           // distinct owning streams, first-seq order
  timingObserved: boolean;     // any node/stamp carries a clock
  partial: boolean;            // lane observed but nodes incomplete
  relatedTaskIds: string[];    // evidence-window law, §4.2 identity link
}

export interface WfWorkerLane {
  worker: string;              // root == run id; else worker session id
  isRoot: boolean;
  model: string | null;
  status: "done" | "failed" | "running" | "unknown";
  bars: {
    label: string;
    started: string | null;
    ended: string | null;
    timed: boolean;            // BOTH endpoints parse
    status: "done" | "failed" | "running" | "unknown";
  }[];
  timed: boolean;              // any timed bar == placeable on the clock
}

export interface WfParallelPair { a: string; b: string }

export interface WorkflowView {
  /** false == no rail (steps key absent / ambiguous / malformed) — the
   *  EXISTING honest empty state owns that arm; this view never draws a
   *  fabricated flow. */
  observed: boolean;
  lanes: WfLane[];             // workflow lanes, rail order (bootstrap rides first, dimmed)
  meta: WfLane[];              // reserved meta rows, outside order
  markers: WfMarker[];         // rail-attaching rework markers, wire order
  /** markers NO lane can place from their own recorded facts — a
   *  ledger fix round names a task number, never a phase, and a
   *  verification_retry whose attempt windows land outside every
   *  stream's lane windows attaches nowhere. U1 (W1 review P3-b): the
   *  set covers ALL laneless markers so the run-level caption can be
   *  truthful on both arms; the instances still ride the run-level
   *  Rework face, never a lane. */
  unattachedMarkerIds: string[];
  workerLanes: WfWorkerLane[]; // from the stage face's worker attribution
  parallelPairs: WfParallelPair[]; // OVERLAPPING OBSERVED intervals only
  parallelismStated: boolean;  // worker lanes exist
  sequenceOnly: boolean;       // no parseable clock anywhere on the rail
  minSeq: number | null;
  maxSeq: number | null;
  /** §4.2 dependency grammar: the count of explicit dependency edges
   *  the data supports — structurally 0 on this wire (see dependency
   *  law header). Renderers MUST NOT draw a dependency from anything
   *  else; the UI states the standing sentence. */
  dependenciesObserved: false;
  /** dense fallback rows: one per lane node, seq order. */
  rows: WfNode[];
}

const EMPTY: WorkflowView = {
  observed: false, lanes: [], meta: [], markers: [], unattachedMarkerIds: [],
  workerLanes: [], parallelPairs: [], parallelismStated: false,
  sequenceOnly: true, minSeq: null, maxSeq: null,
  dependenciesObserved: false, rows: [],
};

function parseTs(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const v = Date.parse(iso);
  return Number.isNaN(v) ? null : v;
}

/** The evidence-window law, mirrored from the backend's step windows
 *  (argus/steps.py derive_step_layers: an instance LOCATES a window on
 *  ITS OWN worker stream, open until the next instance in that stream).
 *  Placement ONLY — a window is not a dependency, not a child edge, not
 *  causality (the §2.1/§4.1 red line); the drawer says so in words. */
function laneWindows(lanes: LanePhase[]): Map<string, { from: number; to: number | null; phase: string }[]> {
  const byWorker = new Map<string, { seq: number; phase: string }[]>();
  for (const p of lanes) {
    for (const inst of p.instances) {
      const list = byWorker.get(inst.worker_id) ?? [];
      list.push({ seq: inst.seq, phase: p.phase });
      byWorker.set(inst.worker_id, list);
    }
  }
  const windows = new Map<string, { from: number; to: number | null; phase: string }[]>();
  for (const [w, list] of byWorker) {
    list.sort((x, y) => x.seq - y.seq);
    windows.set(w, list.map((e, i) => ({
      from: e.seq,
      to: i + 1 < list.length ? list[i + 1].seq : null,
      phase: e.phase,
    })));
  }
  return windows;
}

function phaseOfSeq(windows: Map<string, { from: number; to: number | null; phase: string }[]>,
                    worker: string, seq: number): string | null {
  for (const win of windows.get(worker) ?? []) {
    // The window START is inclusive: the carrier observation locates its
    // own window (backend step windows are [start, next) on the carrier
    // stream). Exclusive starts would drop the wire's own attempts and
    // force renderers to invent placement — the §4.1 red line.
    if (seq >= win.from && (win.to === null || seq < win.to)) return win.phase;
  }
  return null;
}

export function buildWorkflowView(detail: RunDetail): WorkflowView {
  const rows = railRows(detail);              // ONE gate, the rail law
  if (!rows) return { ...EMPTY };
  const { workflow, meta } = splitRail(rows);

  // ---- lane nodes (instances verbatim, seq order within the lane)
  const allNodes: WfNode[] = [];
  for (const p of [...workflow, ...meta]) {
    for (const inst of p.instances) {
      allNodes.push({
        phase: p.phase, skill: inst.skill, marker: inst.marker,
        ordinal: inst.ordinal, seq: inst.seq, ts: inst.ts,
        worker: inst.worker_id, event_id: inst.event_id,
        status: p.status, reworkN: 0, reworkLinkage: null,
      });
    }
  }
  const seqs = allNodes.map((n) => n.seq);
  const minSeq = seqs.length ? Math.min(...seqs) : null;
  const maxSeq = seqs.length ? Math.max(...seqs) : null;
  const sequenceOnly = !allNodes.some((n) => parseTs(n.ts) !== null);

  // ---- rework markers, from the K1 key ONLY
  const lanesByName = new Map<string, LanePhase>(
    [...workflow, ...meta].map((p) => [p.phase, p]));
  const windows = laneWindows([...workflow, ...meta]);
  const markers: WfMarker[] = [];
  const unattachedMarkerIds: string[] = [];
  for (const inst of detail.rework?.instances ?? []) {
    let phases: string[] = [];
    const pair = markerPhaseNames(inst);
    if (pair) {
      // lane 2 names its phases verbatim — keep the ones the rail has.
      phases = [...new Set([pair.from, pair.to].filter((p) => lanesByName.has(p)))];
    } else if (inst.signal === "verification_retry") {
      // lane 3 attaches through the window law on its OWN attempt
      // carriers (worker stream + seq) — never from layout order.
      const hits = new Set<string>();
      for (const a of inst.attempts) {
        if (typeof a.worker_id === "string") {
          const ph = phaseOfSeq(windows, a.worker_id, a.seq);
          if (ph !== null) hits.add(ph);
        }
      }
      phases = [...hits];
    }
    // U1 (W1 review P3-b): ANY marker that lands on no lane rides the
    // run-level caption — the ledger round (names a task number, never
    // a phase) AND a verification_retry whose attempts fall in no
    // window AND a regression whose named phases the rail does not
    // have. Nothing is hidden on the lanes face, nothing is invented.
    if (phases.length === 0) {
      unattachedMarkerIds.push(inst.id);
    }
    markers.push({
      id: inst.id, signal: inst.signal, linkage: inst.linkage,
      attemptCount: inst.attempt_count,
      targetText: pair, phases, resolution: inst.resolution,
    });
    // Node-level tally ONLY on an exact carrier match: the attempt IS
    // this marker instance's event (lane 2), or the attempt's event id
    // names the node (a lane-3 occurrence never fabricates a hit).
    for (const a of inst.attempts) {
      for (const n of allNodes) {
        if (a.event_id !== n.event_id && !(n.seq === a.seq && n.worker === a.worker_id)) {
          continue;
        }
        n.reworkN += 1;
        n.reworkLinkage = n.reworkLinkage === "inferred" || inst.linkage === "inferred"
          ? "inferred" : "confirmed";
      }
    }
  }

  const buildLane = (p: LanePhase): WfLane => {
    const nodes = allNodes
      .filter((n) => n.phase === p.phase)
      .sort((a, b) => a.seq - b.seq);
    const workers = [...new Set(nodes.map((n) => n.worker))];
    const timingObserved = nodes.some((n) => parseTs(n.ts) !== null)
      || (p.span !== null && (parseTs(p.span?.start) !== null || parseTs(p.span?.end) !== null));
    return {
      phase: p.phase, isBootstrap: p.phase === BOOTSTRAP_GROUP,
      status: p.status, span: p.span, nodes, workers, timingObserved,
      partial: nodes.length > 0 && nodes.some((n) => parseTs(n.ts) === null),
      relatedTaskIds: [],
    };
  };
  const lanes = workflow.map(buildLane);
  const metaLanes = meta.map(buildLane);

  // ---- task identity link through the SAME evidence-window law
  const taskNodes = detail.tasks?.items ?? [];
  for (const lane of [...lanes, ...metaLanes]) {
    const ids: string[] = [];
    for (const t of taskNodes) {
      for (const e of t.evidence) {
        // the EVIDENCE row's own carrier wins; absent == root stream
        const ew = e.worker_id ?? detail.run_id;
        if (phaseOfSeq(windows, ew, e.seq) === lane.phase) ids.push(t.task_id);
      }
    }
    lane.relatedTaskIds = [...new Set(ids)];
  }

  // ---- worker lanes from the stage face (the runtime-attributed plane)
  const byWorker = new Map<string, WfWorkerLane>();
  for (const s of detail.stages) {
    const w = s.worker?.session_id ?? detail.run_id;
    const lane = byWorker.get(w) ?? {
      worker: w, isRoot: w === detail.run_id,
      model: s.worker?.model ?? null, status: s.status, bars: [], timed: false,
    };
    lane.bars.push({
      label: s.name, started: s.started, ended: s.ended,
      timed: parseTs(s.started) !== null && parseTs(s.ended) !== null,
      status: s.status,
    });
    if (s.worker?.model && !lane.model) lane.model = s.worker.model;
    byWorker.set(w, lane);
  }
  const workerLanes = [...byWorker.values()].map((l) => ({
    ...l, timed: l.bars.some((b) => b.timed),
  }));
  // parallelism: strict overlap of two DIFFERENT workers' observed
  // intervals. An un-timed bar NEVER overlaps anything (absence is not
  // concurrency — §4.1; it stays sequence-placed with its own note).
  const parallelPairs: WfParallelPair[] = [];
  const timed = workerLanes.filter((l) => l.timed);
  const spansOf = (l: WfWorkerLane) => {
    const pts = l.bars.map((b) => [parseTs(b.started), parseTs(b.ended ?? b.started)]
      .map((v) => v ?? NaN)).filter((p) => !Number.isNaN(p[0]));
    if (!pts.length) return null;
    return [Math.min(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1] ?? p[0]))] as const;
  };
  for (let i = 0; i < timed.length; i += 1) {
    for (let j = i + 1; j < timed.length; j += 1) {
      const a = spansOf(timed[i]); const b = spansOf(timed[j]);
      if (a && b && a[0] < b[1] && b[0] < a[1]) {
        parallelPairs.push({ a: timed[i].worker, b: timed[j].worker });
      }
    }
  }

  return {
    observed: true,
    lanes, meta: metaLanes, markers, unattachedMarkerIds,
    workerLanes: [...byWorker.values()].map((l) => ({
      ...l, timed: l.bars.some((b) => b.timed),
    })),
    parallelPairs,
    parallelismStated: workerLanes.length > 0,
    sequenceOnly, minSeq, maxSeq,
    dependenciesObserved: false,
    rows: [...allNodes].sort((a, b) => a.seq - b.seq),
  };
}

// ------------------------------------------------------------- 5-state map
// §4.2 explicit encoding over the EXISTING vocabularies (steps/phase
// folds + the task face's never-folded interrupted/timed_out + the K1
// outcome four-state). `glyph` names the SHAPE; the WORD rides the
// existing copy constants — color is never the sole channel.
export type WfGlyph =
  | "success" | "failure" | "interrupted" | "timed-out" | "pending"
  | "unanswered" | "not-observed" | "status-unconfirmed";

export function wfPhaseGlyph(status: StepPhase["status"]): WfGlyph {
  switch (status) {
    case "done": return "success";
    case "failed": return "failure";
    case "running": return "pending";
    case "unknown": return "status-unconfirmed";
    case "unobserved": return "not-observed";
    default: return "status-unconfirmed";   // off-vocabulary: never a guess
  }
}

export function wfTaskGlyph(status: TaskNode["status"]): WfGlyph {
  switch (status) {
    case "done": return "success";
    case "failed": return "failure";
    case "running": return "pending";
    case "interrupted": return "interrupted";
    case "timed_out": return "timed-out";
    case "unknown": return "not-observed";
  }
}

export function wfOutcomeGlyph(outcome: string | undefined): WfGlyph {
  switch (outcome) {
    case "passed": return "success";
    case "failed": return "failure";
    case "unanswered": return "unanswered";
    case "not_observed": return "not-observed";
    default: return "not-observed";        // absent field == never a verdict
  }
}

/** Bar placement on the seq axis: seq is the trusted order, so EVERY
 *  node is placeable without any clock (the honest fallback). pct is
 *  the node's share of the [minSeq, maxSeq] window, centered. */
export function seqPct(seq: number, minSeq: number | null, maxSeq: number | null): number {
  if (minSeq === null || maxSeq === null) return 0;
  if (maxSeq === minSeq) return 50;
  return Math.round(((seq - minSeq) / (maxSeq - minSeq)) * 100);
}
