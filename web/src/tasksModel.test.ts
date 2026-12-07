// tasksModel.test.ts — v0.0.9 H2 pure-model pins for the Task Hierarchy
// face (instruction §2.3/§2.4; generic-face audit amendment F-1: the face
// hangs on the fact-gated `tasks` key, so the MODEL's only inputs are the
// wire's shipped facts — this file's mutation knives prove no layout rule
// ever reaches for names, order or proximity).
//
// MUTATION KNIVES:
//  * EDGE-FROM-NAME: nesting keyed off title similarity would survive the
//    wire tests — the title-invariance knife below flips every title and
//    demands an IDENTICAL layout.
//  * SILENT REPAIR: a cycle or conflict auto-resolved into one parent
//    would empty the flags — the cycle/conflict pins demand BOTH facts
//    stay listed AND the flag renders.
//  * HIDDEN TARGET: an unresolved parent swallowed (edge dropped, or the
//    child vanishing) kills the unresolved conservation pin.
//  * ABSENT==EMPTY CONFLATION: missing key vs containment_edges==[] must
//    split on `observed`/`hierarchyObserved` EXACTLY (§2.2's two states).
//  * STATUS FOLD: interrupted/timed_out mapped onto failed/done/unknown
//    reddens the six-way status face pin.
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import type {
  TaskContainmentEdge, TaskEvidenceOccurrence, TaskNode, TaskProjection,
  TaskStatus,
} from "./api";
import type { TaskBranch } from "./tasksModel";
import {
  ANOMALY_COPY, CONTAINMENT_LABEL, TASK_CYCLE_NOTE_TEXT, TASK_CONFLICT_NOTE_TEXT,
  TASK_DEPENDENCY_TEXT, TASK_NO_DATA_TEXT, TASK_NO_HIERARCHY_TEXT,
  TASK_RUN_ROOT_TEXT, TASK_TIME_ABSENT_TEXT, TASK_TITLE_ABSENT_TEXT,
  buildTaskTree, edgeTargetText, fmtDuration, isDuplicateNode,
  taskStatusView, taskTiming,
} from "./tasksModel";

// ---------------------------------------------------------------- fixtures
const T = (s: number) => `2026-12-06T00:0${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}+00:00`;

const ev = (over: Partial<TaskEvidenceOccurrence> = {}): TaskEvidenceOccurrence => ({
  event_id: "11111111-1111-7111-8111-111111111111",
  run_id: "run-1", seq: 1, occurred_at: T(1),
  raw_ref: "raw://h/1", ...over,
});

const node = (task_id: string, over: Partial<TaskNode> = {}): TaskNode => ({
  task_id, source_kind: "worker_spawned", run_id: "run-1",
  status: "done", worker_id: task_id.replace("worker:", ""),
  title: `task ${task_id}`, evidence: [ev()], ...over,
});

const edge = (child_task_id: string, parent_ref: string,
              over: Partial<TaskContainmentEdge> = {}): TaskContainmentEdge => ({
  child_task_id, parent_ref,
  parent_target_kind: over.parent_task_id ? "task" : "unresolved",
  basis: "trace.parent_worker_id — session-FK carrier from the normalizer walk",
  evidence: ev({ worker_id: child_task_id.replace("worker:", "") }),
  ...over,
});

const proj = (items: TaskNode[], edges: TaskContainmentEdge[] = [],
             anomalies?: TaskProjection["anomalies"]): TaskProjection =>
  anomalies ? { items, containment_edges: edges, anomalies }
            : { items, containment_edges: edges };

// ------------------------------------------------- wire face pins (openapi)
// Types mirror contracts/argus.openapi.yaml VERBATIM — the required lists
// are PARSED FROM the shipped contract, never restated from memory.
function schemaSlice(name: string): string {
  const yaml = fs.readFileSync(new URL("../../contracts/argus.openapi.yaml",
    import.meta.url), "utf8");
  const start = yaml.indexOf(`\n    ${name}:\n`);
  expect(start, `${name} missing from the contract`).toBeGreaterThan(-1);
  const rel = yaml.slice(start + 5).search(/\n {4}[A-Z]\w*:\n/);
  const next = rel === -1 ? yaml.length : start + 5 + rel;
  return yaml.slice(start, next);
}
function requiredList(name: string): string[] {
  const m = schemaSlice(name).match(/required:\s*\[([^\]]*)\]/);
  expect(m, `${name} ships no inline required list`).not.toBeNull();
  return m![1].split(",").map((s) => s.trim()).filter(Boolean);
}
function enumOf(name: string, prop: string): string[] {
  const slice = schemaSlice(name);
  const at = slice.indexOf(`${prop}:`);
  expect(at, `${name}.${prop} missing`).toBeGreaterThan(-1);
  const m = slice.slice(at).match(/enum:\s*\[([\s\S]*?)\]/);
  expect(m, `${name}.${prop} ships no inline enum`).not.toBeNull();
  return m![1].split(",").map((s) => s.trim()).filter(Boolean);
}

describe("wire face pins — types mirror the merged H1 contract verbatim", () => {
  it("TaskNode ships EXACTLY the contract required face", () => {
    expect(requiredList("TaskNode")).toEqual(
      ["task_id", "source_kind", "run_id", "status", "evidence"]);
    expect(Object.keys(node("worker:x")).sort()).toEqual(
      ["evidence", "run_id", "source_kind", "status", "task_id", "title", "worker_id"].sort());
  });
  it("TaskContainmentEdge ships EXACTLY the contract required face", () => {
    expect(requiredList("TaskContainmentEdge")).toEqual(
      ["child_task_id", "parent_ref", "parent_target_kind", "basis", "evidence"]);
  });
  it("TaskEvidenceOccurrence ships EXACTLY the contract required face", () => {
    expect(requiredList("TaskEvidenceOccurrence")).toEqual(
      ["event_id", "run_id", "seq"]);
  });
  it("enums ride the closed vocabularies verbatim", () => {
    expect(enumOf("TaskContainmentEdge", "parent_target_kind"))
      .toEqual(["task", "run_root", "unresolved"]);
    expect(enumOf("TaskNode", "source_kind"))
      .toEqual(["worker_spawned", "stage_marker"]);
    const src = fs.readFileSync(new URL("./api.ts", import.meta.url), "utf8");
    for (const k of ["done", "failed", "running", "interrupted", "timed_out", "unknown"]) {
      expect(src, `EventStatus value ${k} missing from the TS face`).toContain(`"${k}"`);
    }
    expect(src).toContain("tasks?: TaskProjection");
    expect(src).toContain('parent_target_kind: "task" | "run_root" | "unresolved"');
  });
});

// ------------------------------------------------------------- gate states
describe("absence / emptiness — the §2.2 two states split cleanly", () => {
  it("absent key == no task data; never the empty-projection face", () => {
    const v = buildTaskTree(undefined);
    expect(v.observed).toBe(false);
    expect(v.hierarchyObserved).toBe(false);
    expect(v.nodes).toEqual([]);
  });
  it("null survives defensively with the SAME absent face (never crashes)", () => {
    expect(buildTaskTree(null).observed).toBe(false);
  });
  it("tasks with containment_edges == [] == tasks observed, hierarchy NOT recorded", () => {
    const v = buildTaskTree(proj([node("worker:a"), node("worker:b")]));
    expect(v.observed).toBe(true);
    expect(v.hierarchyObserved).toBe(false);
    expect(v.branches.length).toBe(2);
    expect(v.branches.every((b) => b.depth === 0 && !b.edge)).toBe(true);
  });
  it("copy law: the two states use DIFFERENT stated sentences", () => {
    expect(TASK_NO_DATA_TEXT).toBe("No task data observed for this run.");
    expect(TASK_NO_HIERARCHY_TEXT).not.toBe(TASK_NO_DATA_TEXT);
    expect(TASK_DEPENDENCY_TEXT).toContain("Not observed");
  });
});

// --------------------------------------------------------------- §2.4 faces
describe("tree layout — every instruction §2.4 fixture shape", () => {
  it("one parent with multiple children: all nest under the parent, depth 1", () => {
    const items = [node("worker:m"), node("worker:c1"), node("worker:c2"), node("worker:c3")];
    const edges = [edge("worker:m", "run-1", { parent_target_kind: "run_root" }),
      ...["c1", "c2", "c3"].map((c) => edge(`worker:${c}`, "m", { parent_task_id: "worker:m" }))];
    const v = buildTaskTree(proj(items, edges));
    expect(v.hierarchyObserved).toBe(true);
    expect(v.branches.length).toBe(1);
    const root = v.branches[0];
    expect(root.node.task_id).toBe("worker:m");
    expect(root.depth).toBe(0);
    expect(root.children.length).toBe(3);
    expect(root.children.map((c) => c.node.task_id)).toEqual(["worker:c1", "worker:c2", "worker:c3"]);
    expect(root.children.every((c) => c.depth === 1)).toBe(true);
  });

  it("nested hierarchy keeps grandchild depth 2 under child depth 1", () => {
    const items = [node("worker:m"), node("worker:c"), node("worker:g")];
    const edges = [edge("worker:m", "run-1", { parent_target_kind: "run_root" }),
      edge("worker:c", "m", { parent_task_id: "worker:m" }),
      edge("worker:g", "c", { parent_task_id: "worker:c" })];
    const v = buildTaskTree(proj(items, edges));
    const m = v.branches[0];
    expect(m.node.task_id).toBe("worker:m");
    const c = m.children[0];
    expect(c.depth).toBe(1);
    expect(c.node.task_id).toBe("worker:c");
    expect(c.children[0].depth).toBe(2);
    expect(c.children[0].node.task_id).toBe("worker:g");
  });

  it("run_root edges: the child stays top level, annotated — no root task is invented", () => {
    const v = buildTaskTree(proj(
      [node("worker:a")],
      [edge("worker:a", "run-1", { parent_target_kind: "run_root" })]));
    expect(v.branches.length).toBe(1);
    expect(v.branches[0].depth).toBe(0);
    expect(v.branches[0].edge).toBeUndefined();   // NOT nested — annotation face only
    expect(edgeTargetText(v.branches[0].edges[0], v.byId)).toBe(TASK_RUN_ROOT_TEXT);
  });

  it("missing relationship target: edge SHIPS with verbatim ref, child visible", () => {
    const v = buildTaskTree(proj(
      [node("worker:w")],
      [edge("worker:w", "ghost-session", { parent_target_kind: "unresolved" })]));
    expect(v.branches.length).toBe(1);
    expect(v.branches[0].edges[0].parent_ref).toBe("ghost-session");
    expect(edgeTargetText(v.branches[0].edges[0], v.byId))
      .toContain("ghost-session");
    expect(edgeTargetText(v.branches[0].edges[0], v.byId)).toContain("not observed");
  });

  it("cyclic relationship: facts preserved, cycle-flagged, NOTHING vanishes", () => {
    const items = [node("worker:a"), node("worker:b")];
    const edges = [edge("worker:a", "b", { parent_task_id: "worker:b" }),
      edge("worker:b", "a", { parent_task_id: "worker:a" })];
    const v = buildTaskTree(proj(items, edges,
      [{ type: "cyclic_containment", task_ids: ["worker:a", "worker:b"], detail: "d" }]));
    // no nesting possible without a lie — BOTH stay top level, flagged
    expect(v.branches.length).toBe(2);
    expect(v.branches.every((b) => b.cycle && !b.edge)).toBe(true);
    expect(v.byId.size).toBe(2);
    expect(TASK_CYCLE_NOTE_TEXT).toContain("loop");
  });

  it("self-parent cycle(1) flags exactly one node", () => {
    const v = buildTaskTree(proj([node("worker:a")],
      [edge("worker:a", "a", { parent_task_id: "worker:a" })]));
    expect(v.branches.length).toBe(1);
    expect(v.branches[0].cycle).toBe(true);
  });

  it("conflicting parent references: BOTH edges ride the row, no parent chosen", () => {
    const items = [node("worker:w")];
    const edges = [edge("worker:w", "p1"), edge("worker:w", "p2")];
    const v = buildTaskTree(proj(items, edges,
      [{ type: "conflicting_parent_reference", task_ids: ["worker:w"], detail: "d" }]));
    expect(v.branches.length).toBe(1);
    expect(v.branches[0].edges.length).toBe(2);
    expect(v.branches[0].edge).toBeUndefined();
  });

  it("dual TASK-kind parents (P-093): the edge-count guard face — flat, both edges ride", () => {
    // The mutation gap h2-review finding 1 pinned for v-next: the conflict
    // fixture above pairs two UNRESOLVED-kind edges, where the
    // parent_target_kind guard alone blocks nesting — `edges.length === 1`
    // is only load-bearing when BOTH edges resolve to task parents, which
    // no shipped fixture exercised. This is that face: the same child is
    // claimed by two task-kind containment edges, arriving as the exact
    // wire projection shape argus/tasks.py derive_tasks ships for a
    // two-spawn conflict (additionalProperties:false face, verbatim
    // detail string from the derivation).
    const items = [
      node("worker:p1", { title: "Plan the split" }),
      node("worker:p2", { title: "Rescue the branch" }),
      node("worker:w"),
    ];
    const edges = [
      edge("worker:w", "p1", { parent_task_id: "worker:p1",
        evidence: ev({ seq: 1, event_id: "e-1", raw_ref: "raw://h/e-1" }) }),
      edge("worker:w", "p2", { parent_task_id: "worker:p2",
        evidence: ev({ seq: 4, event_id: "e-4", raw_ref: "raw://h/e-4" }) }),
    ];
    const v = buildTaskTree(proj(items, edges,
      [{ type: "conflicting_parent_reference", task_ids: ["worker:w"],
         detail: "worker stream carries conflicting trace.parent_worker_id values" }]));
    // conflict LISTED — never auto-repaired away
    expect(v.anomalies.map((a) => a.type)).toEqual(["conflicting_parent_reference"]);
    expect(v.anomalies[0].task_ids).toEqual(["worker:w"]);
    // the child nests under NEITHER leg: standalone, no single edge applied
    expect(v.branches.length).toBe(3);
    const byId = new Map(v.branches.map((b) => [b.node.task_id, b]));
    const w = byId.get("worker:w")!;
    expect(w.depth).toBe(0);
    expect(w.edge).toBeUndefined();          // the `=== 1` guard's whole point
    expect(w.edges.length).toBe(2);          // BOTH edges ride the row
    // no parent gets a nesting child either (a guess-nest would show here)
    expect(byId.get("worker:p1")!.children.length).toBe(0);
    expect(byId.get("worker:p2")!.children.length).toBe(0);
    // BOTH parents surfaced verbatim, with provenance on every leg
    expect(new Set(w.edges.map((e) => e.parent_ref))).toEqual(new Set(["p1", "p2"]));
    expect(new Set(w.edges.map((e) => e.parent_task_id))).toEqual(
      new Set(["worker:p1", "worker:p2"]));
    for (const e of w.edges) {
      expect(e.evidence.event_id).toBeTruthy();
      expect(e.evidence.raw_ref).toMatch(/^raw:\/\//);
      expect(e.basis).toContain("trace.parent_worker_id");
    }
    expect(edgeTargetText(w.edges[0], v.byId)).toContain("Plan the split");
    expect(edgeTargetText(w.edges[1], v.byId)).toContain("Rescue the branch");
    // §14 UI law on the conflict copy: English-only, paren-free, no cause claim
    expect(TASK_CONFLICT_NOTE_TEXT).not.toMatch(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/u);
    expect(TASK_CONFLICT_NOTE_TEXT).not.toMatch(/[()（）]/);
    expect(ANOMALY_COPY.conflicting_parent_reference).not.toMatch(/[()（）]/);
  });

  it("duplicate identifier: one node, both facts counted by isDuplicateNode", () => {
    const v = buildTaskTree(proj([node("worker:w", {
      evidence: [ev({ seq: 1, event_id: "e1" }), ev({ seq: 5, event_id: "e2" })],
    })]));
    expect(v.nodes.length).toBe(1);
    expect(isDuplicateNode(v.nodes[0])).toBe(true);
    expect(isDuplicateNode(node("worker:x"))).toBe(false);
  });

  it("marker tasks are standalone rows — the wire gives them no parent carrier", () => {
    const v = buildTaskTree(proj([
      node("worker:m"),
      node("marker:evt-1", { source_kind: "stage_marker", worker_id: undefined,
        title: "plan task one" }),
    ], [edge("worker:m", "run-1", { parent_target_kind: "run_root" })]));
    const marker = v.branches.find((b) => b.node.task_id === "marker:evt-1")!;
    expect(marker.depth).toBe(0);
    expect(marker.edges).toEqual([]);
  });

  it("cross-worker execution rides the shipped edge unchanged", () => {
    const items = [node("worker:p"), node("worker:k")];
    const edges = [edge("worker:k", "p", { parent_task_id: "worker:p",
      evidence: ev({ worker_id: "k" }) })];
    const v = buildTaskTree(proj(items, edges));
    expect(v.branches[0].children[0].node.worker_id).toBe("k");
    expect(v.branches[0].children[0].edge!.evidence.worker_id).toBe("k");
  });

  it("dependency is a separate concept: the model exposes NO dependency field", () => {
    const v = buildTaskTree(proj([node("worker:a"), node("worker:b")],
      [edge("worker:b", "a", { parent_task_id: "worker:a" })]));
    const e = v.branches[0].children[0].edge!;
    expect(e.parent_target_kind).toBe("task");
    // the edge face has NO dependency key of any kind (wire is frozen:
    // additionalProperties:false, required list without depends_on)
    expect(Object.keys(e).sort()).toEqual(
      ["basis", "child_task_id", "evidence", "parent_ref",
        "parent_target_kind", "parent_task_id"]);
    // the only dependency statement is the standing Not-observed copy
    expect(TASK_DEPENDENCY_TEXT).toContain("Dependencies: Not observed");
  });
});

// ------------------------------------------------- §2.1 anti-inference knife
describe("no relationship is created from names, order or proximity", () => {
  it("rewriting EVERY title leaves the layout byte-identical — titles are display-only", () => {
    const items = [node("worker:m"), node("worker:c1"), node("worker:c2")];
    const edges = [edge("worker:c1", "m", { parent_task_id: "worker:m" }),
      edge("worker:c2", "m", { parent_task_id: "worker:m" })];
    const a = buildTaskTree(proj(items, edges));
    const renamed = items.map((n) => ({ ...n, title: "IDENTICAL LOOKALIKE" }));
    const b = buildTaskTree(proj(renamed, edges));
    // LAYOUT equality (identity, depth, nesting, edge refs) — titles are
    // the one field allowed to differ, so they are projected out.
    const layoutOf = (v: typeof a): string => {
      function one(br: TaskBranch): {
        id: string; depth: number; edge: string | null; cycle: boolean;
        children: ReturnType<typeof one>[];
      } {
        return {
          id: br.node.task_id, depth: br.depth,
          edge: br.edge ? `${br.edge.child_task_id}->${br.edge.parent_ref}` : null,
          cycle: br.cycle, children: br.children.map(one),
        };
      }
      return JSON.stringify(v.branches.map(one));
    };
    expect(layoutOf(b)).toEqual(layoutOf(a));
    // a title that SOUNDS like a parent changes nothing either
    const loud = items.map((n) => ({ ...n, title: "parent of everything" }));
    const c = buildTaskTree(proj(loud, []));
    expect(c.branches.length).toBe(3);
    expect(c.hierarchyObserved).toBe(false);
  });
  it("item ORDER alone never nests: reversed input with no edges stays flat", () => {
    const items = [node("worker:a"), node("worker:b"), node("worker:c")];
    const v = buildTaskTree(proj([...items].reverse(), []));
    expect(v.branches.length).toBe(3);
    expect(v.branches.every((b) => b.depth === 0)).toBe(true);
  });
  it("layout is deterministic: same facts, stable tree", () => {
    const items = [node("worker:m"), node("worker:c")];
    const edges = [edge("worker:c", "m", { parent_task_id: "worker:m" })];
    const one = JSON.stringify(buildTaskTree(proj(items, edges)).branches);
    const two = JSON.stringify(buildTaskTree(proj(items, edges)).branches);
    expect(two).toBe(one);
  });
});

// ------------------------------------------------------------ status/timing
describe("status + timing faces — existing vocabulary, absence stated", () => {
  it("all six EventStatus values render DISTINCT dot+word faces, never folded", () => {
    const labels = new Set<string>();
    for (const s of ["done", "failed", "running", "interrupted", "timed_out", "unknown"] as TaskStatus[]) {
      const v = taskStatusView(s);
      expect(v.label.length).toBeGreaterThan(0);
      labels.add(v.label);
    }
    expect(labels.size).toBe(6);                     // six faces, six words
    expect(taskStatusView("interrupted").label).toBe("Interrupted");
    expect(taskStatusView("unknown").label).toBe("Not observed");
    expect(taskStatusView("done").label).toBe("Completed");
    expect(taskStatusView("done").tone).not.toBe(taskStatusView("interrupted").tone);
  });

  it("timing derives from shipped evidence stamps ONLY; no stamp == Not observed, never 0", () => {
    const t = taskTiming(node("worker:x", {
      evidence: [ev({ seq: 1, occurred_at: T(10) }), ev({ seq: 2, occurred_at: T(70) })],
    }));
    expect(t.durationMs).toBe(60_000);
    expect(fmtDuration(t.durationMs)).toBe("1m");
    const none = taskTiming(node("worker:x", { evidence: [ev({ occurred_at: null })] }));
    expect(none.durationMs).toBeNull();
    expect(fmtDuration(null)).toBe(TASK_TIME_ABSENT_TEXT);
    expect(TASK_TIME_ABSENT_TEXT).toContain("Not observed");
    const one = taskTiming(node("worker:x", { evidence: [ev({ occurred_at: T(5) })] }));
    expect(one.durationMs).toBeNull();               // one stamp measures no span
    expect(one.start).not.toBeNull();                // but the stamp still shows
  });

  it("title absent renders the stated absence", () => {
    const n = node("worker:x");
    delete (n as Partial<TaskNode>).title;
    expect(n.title).toBeUndefined();
    expect(TASK_TITLE_ABSENT_TEXT).toContain("Not observed");
  });

  it("anomaly copy: one phrase per wire enum, observation-only, never a cause claim", () => {
    expect(Object.keys(ANOMALY_COPY)).toEqual(
      ["duplicate_task_identifier", "cyclic_containment", "conflicting_parent_reference"]);
    for (const c of Object.values(ANOMALY_COPY)) {
      expect(c).not.toMatch(/because|caused|due to/);
    }
    expect(CONTAINMENT_LABEL).toBe("contained in");
  });

  it("edgeTargetText names a task parent by title, falling back to the identity", () => {
    const p = node("worker:p", { title: "Plan the split" });
    expect(edgeTargetText(edge("worker:c", "p", { parent_task_id: "worker:p" }),
      new Map([[p.task_id, p]]))).toContain("Plan the split");
    const anon = node("worker:p");
    delete (anon as Partial<TaskNode>).title;
    expect(edgeTargetText(edge("worker:c", "p", { parent_task_id: "worker:p" }),
      new Map([[anon.task_id, anon]]))).toContain("worker:p");
  });
});
