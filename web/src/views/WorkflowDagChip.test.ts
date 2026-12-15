// WorkflowDagChip.test.ts — Task 6 (explicit-run-lifecycle): the QUIET
// subagent bridge chip on the macro DAG (design §5, Roy 12/13 bar).
// Pins:
//  * chip presence rule: a phase node with >=1 subagent worker (the
//    projector-derived workers face) carries the small "w" chip in the
//    node corner; "w×N" when N>1; a node WITHOUT subagents carries NO
//    chip and NO interactive face (the macro flow stays clean);
//  * the chip is QUIET metadata, not a status: it rides neutral token
//    inks (theme.css) — no status hue, no glow;
//  * interactivity is GATED on the chip: only chip-bearing nodes get
//    the role=button / click wiring (a main-only phase opens NOTHING —
//    the handler must not be reachable on a plain node).
// Node-only render discipline (no jsdom in this repo): the click wiring
// itself is pinned structurally on the source (renderToStaticMarkup
// never serializes handlers).
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import { project } from "../uiProjector";
import type { StepPhase, WorkflowGraph } from "../api";
import WorkflowDag from "./WorkflowDag";

const dagSrc = fs.readFileSync(new URL("./WorkflowDag.tsx", import.meta.url), "utf8");

const phase = (name: string, status: StepPhase["status"]): StepPhase =>
  ({ phase: name, status });

const graph: WorkflowGraph = {
  nodes: [
    { id: "plan", label: "Plan", kind: "task" },
    { id: "implement", kind: "task" },
  ],
  edges: [{ from: "plan", to: "implement", kind: "order" }],
};

describe("Task 6 — the bridge chip presence rule (>=1 subagent event)", () => {
  it("a phase WITH a subagent worker renders the quiet \"w\" chip on its node", () => {
    const plan = project({
      graph,
      phases: [phase("plan", "done"), phase("implement", "running")],
      phaseWorkers: [{ phase: "plan", worker_id: "w1" }],
    });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan, onNodeSelect: () => {} }));
    // the chip rides the plan node corner — quiet metadata, never a status
    expect(html).toContain('data-testid="wf-chip-plan"');
    expect(html).toContain(">w</text>");
    expect(html).not.toContain("w×");       // one worker: no count claim
  });

  it("N>1 workers render \"w×N\" (the stated count, never a fake 1)", () => {
    const plan = project({
      graph,
      phaseWorkers: [
        { phase: "plan", worker_id: "w1" },
        { phase: "plan", worker_id: "w2" },
      ],
    });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan, onNodeSelect: () => {} }));
    expect(html).toContain('data-testid="wf-chip-plan"');
    expect(html).toContain(">w×2</text>");
  });

  it("a phase WITHOUT subagents: NO chip, NO interactive face (macro stays clean)", () => {
    const plan = project({
      graph,
      phases: [phase("plan", "done"), phase("implement", "done")],
    });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan, onNodeSelect: () => {} }));
    expect(html).not.toContain("wf-chip-");
    expect(html).not.toContain("wf-node-chipbtn");
    // main-only nodes never become buttons: the click face is unreachable
    expect(html).not.toContain('role="button"');
  });

  it("the chip is NOT a status: it rides neutral inks, never a status hue", () => {
    const plan = project({
      graph,
      phases: [phase("plan", "failed")],
      phaseWorkers: [{ phase: "plan", worker_id: "w1" }],
    });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan, onNodeSelect: () => {} }));
    // the chip shape exists on the failed node ...
    expect(html).toContain('data-testid="wf-chip-plan"');
    // ... but the node's STATUS face is unchanged (the chip adds no hue:
    // status still rides the dot + word only)
    expect(html).toContain("wf-node-failed");
    expect(html).toContain(">Failed</text>");
  });
});

describe("Task 6 — chip interactivity gating (structural)", () => {
  it("the click wiring exists ONLY on chip-bearing nodes (workers.length gate)", () => {
    // the handler rides the node group ONLY when the node carries >=1
    // worker — a main-only phase cannot open the panel (design §5:
    // "Nodes with no subagent involvement: no chip, no expansion")
    expect(dagSrc).toMatch(/n\.workers\.length > 0/);
    expect(dagSrc).toContain("onNodeSelect");
    // the gating condition must sit on the same render path as the
    // chip face (one gate, both faces — no drift between them)
    const gate = dagSrc.indexOf("n.workers.length > 0");
    expect(gate).toBeGreaterThan(-1);
    expect(dagSrc.slice(gate)).toContain("onClick");
  });
  it("the chip face is small + neutral (quiet chip, no loud border/glow)", () => {
    // geometry: the chip is a corner badge — small fixed-height pill,
    // corner placement, width hugging the label (not a full-width
    // banner)
    expect(dagSrc).toContain("chipWidth");
    expect(dagSrc).toContain("CHIP_H");
    // the styling law lives in theme.css: token-only inks, no glow
    const themeSrc = fs.readFileSync(new URL("../theme.css", import.meta.url), "utf8");
    expect(themeSrc).toContain(".wf-node-chip");
    // the chip recipe must not carry a drop-shadow/glow (the current
    // node's glow stays the loudest highlight on the face)
    const chipBlock = themeSrc.slice(themeSrc.indexOf(".wf-node-chip {"));
    const chipRule = chipBlock.slice(0, chipBlock.indexOf("}"));
    expect(chipRule).not.toContain("drop-shadow");
    expect(chipRule).not.toContain("filter");
  });
});

describe("fix wave — the anchored expansion yields the backward arcs (stray-fragment fix, Roy 12/13)", () => {
  // The defect: with the anchored chip-node panel OPEN, the opaque panel
  // is seated beneath the node row — exactly where the backward
  // (retry/rollback) arcs dip. The arc cutting the panel left stray
  // dashed stubs poking out beside the NON-expanded nodes. The fix
  // (WorkflowDag.tsx, BACKWARD_EDGE_KINDS branch): while a panel is
  // open (expandedId != null) the backward arcs YIELD — not rendered,
  // marker + label included — and return in full when it closes. The
  // inner face inside the panel carries no expandedId, so its own
  // rework arcs are unaffected. These pins lock that law so a future
  // edit cannot silently reintroduce the stray stubs.
  const rollbackGraph: WorkflowGraph = {
    nodes: [
      { id: "fix", label: "Fix", kind: "task" },
      { id: "verify", label: "Verify", kind: "task" },
    ],
    edges: [
      { from: "fix", to: "verify", kind: "order" },
      { from: "verify", to: "fix", kind: "rollback" },
    ],
  };
  const phases = [phase("fix", "done"), phase("verify", "done")];

  it("with NO panel open, the rollback arc RENDERS (wf-edge-rework present)", () => {
    const plan = project({ graph: rollbackGraph, phases });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan, onNodeSelect: () => {} }));
    expect(html).toContain("wf-edge-rework-verify-fix");
  });

  it("with the panel OPEN (expandedId set), the backward arc YIELDS — zero wf-edge-rework", () => {
    const plan = project({ graph: rollbackGraph, phases });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, {
        plan, onNodeSelect: () => {}, expandedId: "fix",
      }));
    expect(html).not.toContain("wf-edge-rework");
  });

  it("the yield is gated on expandedId alone (a closed panel keeps the full labeled arc)", () => {
    // structural pin: the source carries the explicit `expandedId != null`
    // guard inside the backward-edge branch (the single law both faces
    // above obey) — guards against a refactor dropping the yield.
    expect(dagSrc).toMatch(/expandedId != null/);
    expect(dagSrc).toMatch(/BACKWARD_EDGE_KINDS\.has\(e\.kind\)/);
  });
});

describe("fix R11 — observed dag nodes render LIT (not hollow); word stays distinct", () => {
  // Ruling R11 (mechanical completion of the owner-signed observed face,
  // NOT a new product decision): the run-detail face emits status
  // "observed" for evidence-present phases (Brainstorm/Plan/Implement).
  // nodeStatusClass had arms for done/failed/running/unknown then fell
  // through to wf-node-unobserved (the HOLLOW ring) for observed — so
  // the word said "Observed" while the circle drew unfilled/gray. The
  // Rail/Strip phase dots already follow the R2 convention (LIT = done
  // OR observed; wfTerms.ts PHASE_DOT_CLASSES maps observed ->
  // ds-dot-success, uiProjector progress counts observed as lit). The
  // DAG node must do the same: observed reuses the LIT done class
  // (wf-node-done = filled success dot, theme.css). The word channel
  // (stepStatusWord) still says "Observed", never "Completed" — only
  // the node hue is unified, the text stays the distinct evidence face.
  const observedGraph: WorkflowGraph = {
    nodes: [
      { id: "brainstorm", label: "Brainstorm", kind: "task" },
      { id: "plan", label: "Plan", kind: "task" },
      { id: "implement", label: "Implement", kind: "task" },
    ],
    edges: [
      { from: "brainstorm", to: "plan", kind: "order" },
      { from: "plan", to: "implement", kind: "order" },
    ],
  };
  const observedPhases = [
    phase("brainstorm", "observed"),
    phase("plan", "observed"),
    phase("implement", "observed"),
  ];

  it("an observed node renders the LIT done class (wf-node-done), NOT hollow unobserved", () => {
    const plan = project({ graph: observedGraph, phases: observedPhases });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan }));
    // LIT: observed reuses the done class (filled success dot, theme.css)
    expect(html).toContain("wf-node-done");
    // NOT hollow: the unobserved ring class must not appear on any node
    expect(html).not.toContain("wf-node-unobserved");
  });

  it("the word channel stays distinct: observed reads \"Observed\", never \"Completed\"", () => {
    const plan = project({ graph: observedGraph, phases: observedPhases });
    const html = renderToStaticMarkup(
      createElement(WorkflowDag, { plan }));
    // hue unifies (lit), the WORD still distinguishes evidence-present
    expect(html).toContain(">Observed</text>");
    expect(html).not.toContain(">Completed</text>");
  });
});
