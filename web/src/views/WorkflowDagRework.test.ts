// WorkflowDagRework.test.ts — Roy 12/17 (fix loop on the DAG): the
// node-level REWORK marker driven by `iteration_marker`.
// Pins:
//  * a phase node carrying a rework fact (the projector-joined
//    nodeReworks face — the query-time iteration_reworks law) renders a
//    quiet "↻×N" corner badge (top-left, mirroring the worker chip's
//    top-right); the count is the STATED rework count, never a fake 1;
//  * a node WITHOUT a rework fact carries NO badge (absence is a
//    shape, never a fabrication — the absence law);
//  * the badge is NON-interactive quiet metadata (it must NOT open the
//    worker expansion — that face is gated on workers, not rework).
// Node-only render discipline (no jsdom in this repo): structural pins
// on the rendered markup + the projector join.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { project } from "../uiProjector";
import type { StepPhase, WorkflowGraph } from "../api";
import WorkflowDag from "./WorkflowDag";

const phase = (name: string, status: StepPhase["status"]): StepPhase =>
  ({ phase: name, status });

const graph: WorkflowGraph = {
  nodes: [
    { id: "plan", label: "Plan", kind: "task" },
    { id: "implement", kind: "task" },
  ],
  edges: [{ from: "plan", to: "implement", kind: "order" }],
};

describe("fix loop — the projector joins the node_reworks face", () => {
  it("a node with a rework fact carries reworkCount; others stay null", () => {
    const plan = project({
      graph,
      phases: [phase("plan", "done"), phase("implement", "done")],
      nodeReworks: [{ phase: "implement", rework_count: 3 }],
    });
    const imple = plan.nodes.find((n) => n.id === "implement");
    const planNode = plan.nodes.find((n) => n.id === "plan");
    expect(imple?.reworkCount).toBe(3);
    expect(planNode?.reworkCount).toBeNull();
  });

  it("absence (no nodeReworks) leaves every reworkCount null — never 0", () => {
    const plan = project({ graph, phases: [phase("plan", "done")] });
    for (const n of plan.nodes) expect(n.reworkCount).toBeNull();
  });
});

describe("fix loop — the quiet ↻×N corner badge", () => {
  it("a reworked node renders the rework badge (vector icon + STATED count)", () => {
    const plan = project({
      graph,
      phases: [phase("plan", "done"), phase("implement", "done")],
      nodeReworks: [{ phase: "implement", rework_count: 3 }],
    });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan }));
    expect(html).toContain('data-testid="wf-rework-implement"');
    // the count is the STATED rework count (a vector ↻ glyph is tofu in
    // the mono face, so the mark is drawn: an arc + a filled head)
    expect(html).toContain(">×3</text>");
    expect(html).toContain("wf-rework-icon-arc");
    expect(html).toContain("wf-rework-icon-head");
    // the non-reworked node carries NO badge
    expect(html).not.toContain('data-testid="wf-rework-plan"');
  });

  it("a node with NO rework fact renders no badge (absence is a shape)", () => {
    const plan = project({
      graph,
      phases: [phase("plan", "done"), phase("implement", "done")],
    });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan }));
    expect(html).not.toContain("wf-rework-");
  });
});