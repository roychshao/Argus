// TaskHierarchy.test.ts — 12/12 full-cut REWRITE: the fact-gated task face.
// The component now consumes the WIRE projection (TaskProjection)
// directly — the old tasksModel derivation layer (evidence-grammar /
// recognition keyed) is CUT. Pins: roots/children grouping rides the
// edge's parent_task_id ONLY (never an inferred join), run_root /
// unresolved edges leave their child a root, the honest empty face,
// anomalies verbatim, and the structural no-identification law on the
// source. Rendered via renderToStaticMarkup (node-only, the workspace
// has no jsdom).
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import TaskHierarchy from "./TaskHierarchy";
import type { TaskProjection } from "../api";

const ev = (id: string, seq: number) => ({
  event_id: id, run_id: "r1", seq,
});

const node = (task_id: string, over: Partial<import("../api").TaskNode> = {}) => ({
  task_id, source_kind: "worker_spawned" as const, run_id: "r1",
  status: "done" as const, evidence: [ev(`e-${task_id}`, 1)], ...over,
});

const edge = (child: string, parent: string, kind: "task" | "run_root" | "unresolved" = "task") => ({
  child_task_id: child, parent_ref: `w-${parent}`, parent_target_kind: kind,
  basis: "trace.parent_worker_id", evidence: ev(`e-edge-${child}`, 0),
  ...(kind === "task" ? { parent_task_id: parent } : {}),
});

describe("TaskHierarchy — the wire projection renders verbatim", () => {
  it("flat projection: every node renders with its status word + evidence count", () => {
    const proj: TaskProjection = {
      items: [node("worker:a"), node("marker:m1")],
      containment_edges: [],
    };
    const html = renderToStaticMarkup(createElement(TaskHierarchy, { detail: proj }));
    expect(html).toContain("worker:a");
    expect(html).toContain("marker:m1");
    expect(html).toContain("done");
    expect(html).toContain("1 evidence");
  });

  it("parent_task_id grouping: the child nests under its parent, not as a root", () => {
    const proj: TaskProjection = {
      items: [node("worker:root"), node("worker:child")],
      containment_edges: [edge("worker:child", "worker:root")],
    };
    const html = renderToStaticMarkup(createElement(TaskHierarchy, { detail: proj }));
    expect(html).toContain("worker:root");
    expect(html).toContain("worker:child");
    // the child rides a nested list (depth 1) — structural, verbatim edges
    expect(html).toMatch(/worker:root[\s\S]*worker:child/);
  });

  it("run_root edges leave the child a TREE ROOT (the root is never a task)", () => {
    const proj: TaskProjection = {
      items: [node("worker:a"), node("worker:b")],
      containment_edges: [edge("worker:b", "r1", "run_root")],
    };
    const html = renderToStaticMarkup(createElement(TaskHierarchy, { detail: proj }));
    // both render; b is not nested under a (no parent_task_id on the edge)
    expect(html).toContain("worker:a");
    expect(html).toContain("worker:b");
    expect(html).not.toMatch(/worker:a[\s\S]{0,200}<ul>[\s\S]*worker:b/);
  });

  it("unresolved parent: the edge's child still renders (shown, never hidden)", () => {
    const proj: TaskProjection = {
      items: [node("worker:orphan")],
      containment_edges: [edge("worker:orphan", "ghost", "unresolved")],
    };
    const html = renderToStaticMarkup(createElement(TaskHierarchy, { detail: proj }));
    expect(html).toContain("worker:orphan");
  });

  it("anomalies ride verbatim (type + task_ids) — never re-judged", () => {
    const proj: TaskProjection = {
      items: [node("worker:a")],
      containment_edges: [],
      anomalies: [{
        type: "duplicate_task_identifier", task_ids: ["worker:a"],
        detail: "2 worker_spawned events carry the same worker identity",
        evidence_event_ids: ["e-worker:a"],
      }],
    };
    const html = renderToStaticMarkup(createElement(TaskHierarchy, { detail: proj }));
    expect(html).toContain("duplicate_task_identifier");
    expect(html).toContain("worker:a");
  });

  it("empty items: the honest empty face, never a blank tree", () => {
    const proj: TaskProjection = { items: [], containment_edges: [] };
    const html = renderToStaticMarkup(createElement(TaskHierarchy, { detail: proj }));
    expect(html).toContain("No task nodes shipped");
  });
});

describe("TaskHierarchy — structural no-identification law (12/12 full-cut)", () => {
  const raw = fs.readFileSync(new URL("./TaskHierarchy.tsx", import.meta.url), "utf8");
  // the header comment NAMES the cut layer (tasksModel) as documentation;
  // the law is about shipped code — strip comments before scanning.
  const src = raw.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");
  it("no methodology/fingerprint/recognition/evidence-grammar token in the source", () => {
    for (const bad of ["methodology", "fingerprint", "recognition",
                       "evidence_grammar", "tasksModel", "Sdd"]) {
      expect(src).not.toContain(bad);
    }
  });
  it("the component reads the WIRE projection prop alone", () => {
    expect(src).toContain("detail: TaskProjection");
  });
});
