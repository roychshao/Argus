// tasksModel.ts — v0.0.9 H2 pure read model for the Task Hierarchy face
// (instruction 2026-12-06 §2.3; generic-face audit amendment F-1: the
// section mounts on the fact-gated `tasks` KEY, never on the rail branch).
//
// NOTHING here derives a relationship: the backend projection (argus/
// tasks.py, wire TaskNode/TaskContainmentEdge/TaskEvidenceOccurrence) is
// the SOLE edge source and it emits containment edges ONLY from the
// explicit session-FK carrier trace.parent_worker_id. This module only
// lays the shipped facts out — deterministically, crash-free, never
// silently repairing a malformed shape into a false hierarchy (§2.2):
//  * a child nests under a parent ONLY via a single `task`-kind edge;
//  * a `run_root` edge keeps the child at top level, annotated (the run
//    root is never a task — no root task is invented);
//  * an `unresolved` edge keeps the child at top level, SHOWN with its
//    verbatim parent_ref — the missing target is never hidden;
//  * a child with conflicting parent references is never merged under
//    one guess: it stays standalone and BOTH edges ride the row;
//  * cyclic members can never be reached by the DFS (no root opens the
//    loop): they re-enter the top level, cycle-flagged, facts intact;
//  * titles take NO part in any layout decision (anti-name-inference
//    law §2.1 — mutation-pinned by tasksModel.test.ts).
//
// DEPENDENCY LAW (§2.2 separate concepts): the wire ships no dependency
// field because the event model carries no dependency carrier — so a
// dependency is ALWAYS "Not observed", stated once, never guessed.
import type {
  TaskAnomaly, TaskContainmentEdge, TaskNode, TaskProjection, TaskStatus,
} from "./api";
import type { BadgeTone } from "./views/shared";

// ------------------------------------------------------------- stated copy
// §2.3 empty/partial states — verbatim where the instruction quotes them.
export const TASK_NO_DATA_TEXT = "No task data observed for this run.";
export const TASK_NO_HIERARCHY_TEXT =
  "Tasks observed — no hierarchy relationship recorded.";
export const TASK_DEPENDENCY_TEXT =
  "Dependencies: Not observed — the event model records no explicit dependency.";
export const TASK_RUN_ROOT_TEXT =
  "recorded parent is the run root — a worker lane, never a task";
export const TASK_CYCLE_NOTE_TEXT =
  "recorded parent references form a loop — the row is not nested under any parent";
export const TASK_CONFLICT_NOTE_TEXT =
  "conflicting parent references recorded — both edges are kept, no parent is chosen";
export const TASK_UNRESOLVED_PREFIX = "relationship target not observed — recorded parent ref";
export const TASK_TITLE_ABSENT_TEXT = "Task title Not observed";
export const TASK_WORKER_ABSENT_TEXT = "worker Not observed";
export const TASK_TIME_ABSENT_TEXT = "Timing Not observed";

/** Anomaly display copy — one deterministic phrase per wire enum value,
 *  an OBSERVATION, never a cause claim (no-blame law). The wire's own
 *  `detail` string rides beside it; nothing here re-narrates it. */
export const ANOMALY_COPY: Record<TaskAnomaly["type"], string> = {
  duplicate_task_identifier: "One task identity was stated by more than one event — every fact stays listed.",
  cyclic_containment: "Recorded parent references form a loop — no hierarchy repair is applied; the facts stay listed.",
  conflicting_parent_reference: "A worker stream recorded more than one parent value — every recorded edge stays listed.",
};

/** Task status faces ride the EXISTING vocabulary (§2.3: no new status
 *  words): done/failed/running match StatusChip labels; interrupted and
 *  timed_out keep their own words and never fold into done/failed here;
 *  unknown == the stream never said -> the established observed-absence
 *  word "Not observed" (NOT a 0, NOT a success, NOT "Unknown-failure").
 *  Every face is dot (shape) + text — color never carries meaning alone. */
export interface TaskStatusView { tone: BadgeTone; label: string; pulse?: boolean }
export function taskStatusView(status: TaskStatus): TaskStatusView {
  switch (status) {
    case "done": return { tone: "success", label: "Completed" };
    case "failed": return { tone: "error", label: "Failed" };
    case "running": return { tone: "running", label: "Running", pulse: true };
    case "interrupted": return { tone: "warning", label: "Interrupted" };
    case "timed_out": return { tone: "warning", label: "Timed out" };
    case "unknown": return { tone: "neutral", label: "Not observed" };
  }
}

// ------------------------------------------------------------- tree layout
export interface TaskBranch {
  node: TaskNode;
  /** 0 == top level; nesting ONLY comes from single `task`-kind edges. */
  depth: number;
  /** the edge that nested this branch (undefined == none applied). */
  edge?: TaskContainmentEdge;
  /** every edge recorded for this task (0, 1, or >1 == conflicting). */
  edges: TaskContainmentEdge[];
  /** true when the derivation flagged this node inside a containment cycle
   *  (computed from the SHIPPED edges only — never from order/names). */
  cycle: boolean;
  children: TaskBranch[];
}

export interface TaskTreeView {
  observed: boolean;                 // false == the `tasks` KEY is absent
  nodes: TaskNode[];                 // derivation order, unchanged
  byId: Map<string, TaskNode>;
  /** forest for the tree face: roots in derivation order, DFS order. */
  branches: TaskBranch[];
  edges: TaskContainmentEdge[];      // wire order, unchanged
  anomalies: TaskAnomaly[];          // absent key == []
  /** containment recorded == at least one edge ships (§2.2 distinction). */
  hierarchyObserved: boolean;
  /** flat table rows for the compact alternative: derivation order +
   *  the parent DISPLAY the tree face states (never a re-derivation). */
  rows: { node: TaskNode; edges: TaskContainmentEdge[]; cycle: boolean }[];
}

/** Cycle membership over the SHIPPED task-kind parent map — mirrors the
 *  derivation's own detection (a re-entered chain); input order never
 *  matters, and a self-reference is a cycle of one. */
function cycleNodeIds(edges: TaskContainmentEdge[]): Set<string> {
  const parentOf = new Map<string, string>();
  for (const e of edges) {
    if (e.parent_target_kind === "task" && e.parent_task_id !== undefined) {
      if (!parentOf.has(e.child_task_id)) parentOf.set(e.child_task_id, e.parent_task_id);
    }
  }
  const inCycle = new Set<string>();
  for (const start of parentOf.keys()) {
    if (inCycle.has(start)) continue;
    const seen = new Map<string, number>();
    const chain: string[] = [];
    let cur: string | undefined = start;
    while (cur !== undefined && !seen.has(cur)) {
      seen.set(cur, chain.length);
      chain.push(cur);
      cur = parentOf.get(cur);
    }
    if (cur !== undefined) {
      for (const id of chain.slice(seen.get(cur)!)) inCycle.add(id);
    }
  }
  return inCycle;
}

export function buildTaskTree(tasks: TaskProjection | undefined | null): TaskTreeView {
  if (!tasks) {
    return { observed: false, nodes: [], byId: new Map(), branches: [],
             edges: [], anomalies: [], hierarchyObserved: false, rows: [] };
  }
  const nodes = tasks.items;               // wire order is the derivation order
  const byId = new Map(nodes.map((n) => [n.task_id, n]));
  const edges = tasks.containment_edges;
  const anomalies = tasks.anomalies ?? [];
  const edgesOf = new Map<string, TaskContainmentEdge[]>();
  for (const e of edges) {
    const list = edgesOf.get(e.child_task_id) ?? [];
    list.push(e);
    edgesOf.set(e.child_task_id, list);
  }
  const cycles = cycleNodeIds(edges);

  const branchOf = new Map<string, TaskBranch>();
  const roots: TaskBranch[] = [];
  for (const node of nodes) branchOf.set(node.task_id, {
    node, depth: 0, edges: edgesOf.get(node.task_id) ?? [],
    cycle: cycles.has(node.task_id), children: [],
  });
  // a child nests ONLY under a single task-kind edge to a listed parent
  for (const node of nodes) {
    const br = branchOf.get(node.task_id)!;
    const single = br.edges.length === 1 ? br.edges[0] : undefined;
    if (br.cycle || !single) continue;
    if (single.parent_target_kind !== "task" || single.parent_task_id === undefined) continue;
    const parent = branchOf.get(single.parent_task_id);
    if (!parent || parent === br) continue;   // self-reference: cycle already flagged
    br.edge = single;
  }
  // attach, then order: DFS from the derivation-order roots; any node the
  // walk cannot reach (a cycle member whose only edge is task-kind and was
  // skipped) re-enters the TOP LEVEL — facts stay listed, nothing vanishes
  const visited = new Set<string>();
  const walk = (br: TaskBranch, depth: number) => {
    if (visited.has(br.node.task_id)) return;  // DFS guard, never infinite
    visited.add(br.node.task_id);
    br.depth = depth;
    if (depth === 0) roots.push(br);
    for (const child of nodes) {               // derivation order among siblings
      const cb = branchOf.get(child.task_id)!;
      if (cb.edge && cb.edge.parent_task_id === br.node.task_id && !visited.has(cb.node.task_id)) {
        cb.depth = depth + 1;
        br.children.push(cb);
        walk(cb, depth + 1);
      }
    }
  };
  for (const node of nodes) {
    const br = branchOf.get(node.task_id)!;
    if (!br.edge) walk(br, 0);
  }
  for (const node of nodes) {                  // unreachable cycle members
    const br = branchOf.get(node.task_id)!;
    if (!visited.has(br.node.task_id)) walk(br, 0);
  }

  return {
    observed: true, nodes, byId, branches: roots, edges, anomalies,
    hierarchyObserved: edges.length > 0,
    rows: nodes.map((node) => ({
      node, edges: edgesOf.get(node.task_id) ?? [], cycle: cycles.has(node.task_id),
    })),
  };
}

/** The parent DISPLAY for one edge — the three wire kinds, stated in words.
 *  `byId` labels a task parent by title-first (display only), falling back
 *  to the composite identity; nothing is renamed or rewritten. */
export function edgeTargetText(edge: TaskContainmentEdge,
                              byId: Map<string, TaskNode>): string {
  switch (edge.parent_target_kind) {
    case "run_root": return TASK_RUN_ROOT_TEXT;
    case "unresolved": return `${TASK_UNRESOLVED_PREFIX} ${edge.parent_ref}`;
    case "task": {
      const parent = edge.parent_task_id ? byId.get(edge.parent_task_id) : undefined;
      return `parent task ${parent?.title?.trim() ? parent.title : edge.parent_task_id ?? edge.parent_ref}`;
    }
  }
}

/** The containment connector label for a nested row (distinct visual +
 *  verbal channel from the dependency line, §2.3). */
export const CONTAINMENT_LABEL = "contained in";

// ---------------------------------------------------------------- timing
export interface TaskTiming {
  start: string | null;      // earliest observed clock on the node's evidence
  end: string | null;        // latest observed clock
  durationMs: number | null; // ONLY when BOTH clocks parse; null == Not observed
}
/** Timing from the shipped evidence stamps ONLY — no invented clocks, no
 *  run-level window borrowed (§2.2 provenance fields are the whole truth). */
export function taskTiming(node: TaskNode): TaskTiming {
  const stamps = node.evidence
    .map((e) => (typeof e.occurred_at === "string" ? Date.parse(e.occurred_at) : NaN))
    .filter((t) => !Number.isNaN(t));
  if (stamps.length === 0) return { start: null, end: null, durationMs: null };
  const min = Math.min(...stamps);
  const max = Math.max(...stamps);
  const iso = (t: number) => node.evidence.find(
    (e) => typeof e.occurred_at === "string" && Date.parse(e.occurred_at) === t,
  )!.occurred_at!;
  return { start: iso(min), end: iso(max),
           durationMs: stamps.length >= 2 && max > min ? max - min : (stamps.length >= 2 ? 0 : null) };
}

/** Human duration over OBSERVED stamps only; null renders the stated
 *  absence — never 0, never a blank (缺 != 0). */
export function fmtDuration(ms: number | null): string {
  if (ms === null) return TASK_TIME_ABSENT_TEXT;
  if (ms < 1000) return `${ms} ms`;
  const s = Math.round(ms / 1000);
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  const rs = s % 60;
  if (m < 60) return rs ? `${m}m ${rs}s` : `${m}m`;
  const h = Math.floor(m / 60);
  return `${h}h ${m % 60}m`;
}

/** Duplicate detection for the row face — counted from the SHIPPED
 *  evidence list (identity law), never from names: >1 distinct event for
 *  one identity == duplicate_task_identifier (the anomaly also rides). */
export function isDuplicateNode(node: TaskNode): boolean {
  const ids = new Set(node.evidence.map((e) => e.event_id));
  return ids.size > 1;
}
