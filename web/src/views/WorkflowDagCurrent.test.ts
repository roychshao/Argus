// WorkflowDagCurrent.test.ts — Task 5 (check-evidence-progress): the
// CURRENT marker must advance on the REAL `done` status the Task 4
// backend evaluator emits (derive_phases overlay: a node whose
// done_when refs are all satisfied rides status "done" on the wire).
// Pins (through the REAL projector + the REAL component — no mocked
// status logic anywhere):
//  1. first two nodes done + third not -> current = the THIRD node
//     (the heavier ring + the progress face's "current:" name move);
//  2. ALL nodes done -> current = null (no fabricated current — the
//     progress face drops the "current:" claim entirely);
//  3. (regression, the absence law — Roy's ruling: ZERO observation
//     does NOT light) a run with NO observation face (the wire's
//     steps.phases ABSENT -> the projector input []) projects every
//     declared node to status null -> current = null (no ring, no
//     `current:` claim — the first node must NOT light); with no
//     declared nodes at all it is null too. An all-unobserved face
//     (status `unobserved` is a REAL non-null status) keeps current
//     at the FIRST declared node — pinned verbatim so a future edit
//     cannot silently change it.
// Node-only render discipline (no jsdom in this repo): assertions ride
// renderToStaticMarkup, exactly like the sibling WorkflowDagChip test.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { project } from "../uiProjector";
import type { StepPhase, WorkflowGraph } from "../api";
import WorkflowDag from "./WorkflowDag";

const phase = (name: string, status: StepPhase["status"]): StepPhase =>
  ({ phase: name, status });

/** A three-node declared chain — the minimal face that can express
 *  "first two done, third not" and "all done". */
const chain: WorkflowGraph = {
  nodes: [
    { id: "gather", label: "Gather", kind: "task" },
    { id: "check", label: "Check", kind: "task" },
    { id: "report", label: "Report", kind: "task" },
  ],
  edges: [
    { from: "gather", to: "check", kind: "order" },
    { from: "check", to: "report", kind: "order" },
  ],
};

/** The id wearing the current ring in the rendered markup (null when
 *  no node carries it) — read off the node <g> whose class list holds
 *  `wf-node-current`, so the assertion is on the RING, not on prose. */
function currentRingNode(html: string): string | null {
  const m = html.match(
    /class="wf-node[^"]*wf-node-current[^"]*"[^>]*data-testid="wf-node-([^"]+)"/,
  );
  return m ? m[1] : null;
}

describe("Task 5 — current advances on the REAL done status (wire -> projector -> currentNodeId)", () => {
  it("first two nodes done + third running -> current = the THIRD node", () => {
    const plan = project({
      graph: chain,
      phases: [
        phase("gather", "done"),
        phase("check", "done"),
        phase("report", "running"),
      ],
    });
    // the projector carries the wire `done` 1:1 into the node face
    expect(plan.nodes.map((n) => n.status)).toEqual(
      ["done", "done", "running"],
    );
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    // the current ring sits on the third declared node ...
    expect(currentRingNode(html)).toBe("report");
    // ... and NOT on the two done nodes (exactly one ring, on report)
    expect((html.match(/wf-node-current/g) || []).length).toBe(1);
    // the progress face names the third node as current
    expect(html).toContain("current:");
    expect(html).toMatch(/current:[\s\S]*?Report/);
  });

  it("ALL nodes done -> current = null (no fabricated current)", () => {
    const plan = project({
      graph: chain,
      phases: [
        phase("gather", "done"),
        phase("check", "done"),
        phase("report", "done"),
      ],
    });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    // no node wears the current ring ...
    expect(currentRingNode(html)).toBeNull();
    expect(html).not.toContain("wf-node-current");
    // ... and the progress face makes NO current claim at all
    expect(html).not.toContain("current:");
    // the done count still reads honestly: 3/3
    expect(html).toContain("3/3 steps done");
  });
});

describe("Task 5 — absence law regression (no observation never fabricates a current)", () => {
  it("NO declared nodes at all -> current = null (nothing to claim)", () => {
    // the wire-absent shape with no graph either: an empty plan
    const plan = project({});
    expect(plan.nodes).toHaveLength(0);
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(currentRingNode(html)).toBeNull();
    expect(html).not.toContain("wf-node-current");
    expect(html).not.toContain("current:");
  });

  it("declared graph + steps.phases ABSENT (projector input []) -> current = null (zero observation, no fabrication)", () => {
    // RunDetail feeds `detail?.steps?.phases ?? []` — the wire-absent
    // face projects to [] -> every declared node's status is null.
    // Roy's ruling (a): ZERO observation -> current = null. The first
    // node must NOT light — a claimed current without any observation
    // would be fabrication (no ring, no `current:` claim).
    const plan = project({ graph: chain, phases: [] });
    expect(plan.nodes.map((n) => n.status)).toEqual([null, null, null]);
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(currentRingNode(html)).toBeNull();
    expect(html).not.toContain("wf-node-current");
    // the progress face makes NO current claim at all
    expect(html).not.toContain("current:");
    // the count face stays honest: 0/3 done
    expect(html).toContain("0/3 steps done");
  });

  it("all-unobserved face -> current stays at the FIRST declared node (the Not-observed face)", () => {
    const plan = project({
      graph: chain,
      phases: [
        phase("gather", "unobserved"),
        phase("check", "unobserved"),
        phase("report", "unobserved"),
      ],
    });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(currentRingNode(html)).toBe("gather");
    expect((html.match(/wf-node-current/g) || []).length).toBe(1);
    expect(html).toContain("0/3 steps done");
  });
});
