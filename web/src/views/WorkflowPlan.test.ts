// WorkflowPlan.test.ts — v0.0.10.3 K5 carrier legs (renderToStaticMarkup,
// node-only; createElement per the workspace's no-JSX test discipline).
// Pins:
//  * the carriers render the PLAN's data only: the declaration slots
//    as chips, the layered nodes with their joined statuses, the edges
//    with the exact-pair recovery join, the progress facts;
//  * the §2:84 two-words law ON THE FACES: the declaration-slot row
//    carries `Unspecified` for slots the profile did not commit and
//    NEVER the observation word; the node row carries `No progress reported`
//    for unobserved nodes and NEVER the declaration word — the faces
//    never mix;
//  * STRUCTURAL no-name law on the carrier sources: no methodology/
//    identity token exists in WorkflowDag/WorkflowStrip/WorkflowRail
//    (a name branch cannot be expressed — the projector's input type
//    carries no identity to branch on);
//  * the RunDetail dispatch: the carrier is PICKED by plan.carrier
//    (dag/strip/rail arms — every arm generic), and the ZERO-TRACE
//    law (Roy 12/12, no backward compat): the methodology-specific
//    carrier is DELETED — no name survives in the dispatch source,
//    and the rail gate still routes through railRows(detail) only.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import { project } from "../uiProjector";
import { phaseWorkerFacts } from "../phaseModel";
import WorkflowDag, { levelRows } from "./WorkflowDag";
import WorkflowStrip from "./WorkflowStrip";
import WorkflowRail from "./WorkflowRail";
import type { StepPhase, WorkflowGraph } from "../api";

const dagSrc = fs.readFileSync(new URL("./WorkflowDag.tsx", import.meta.url), "utf8");
const stripSrc = fs.readFileSync(new URL("./WorkflowStrip.tsx", import.meta.url), "utf8");
const railSrc = fs.readFileSync(new URL("./WorkflowRail.tsx", import.meta.url), "utf8");
const rdSrc = fs.readFileSync(new URL("./RunDetail.tsx", import.meta.url), "utf8");

const phase = (name: string, status: StepPhase["status"]): StepPhase =>
  ({ phase: name, status });

const graph: WorkflowGraph = {
  nodes: [
    { id: "plan", label: "Plan", kind: "task" },
    { id: "implement", kind: "task" },
  ],
  edges: [{ from: "plan", to: "implement", kind: "order" }],
};

describe("K5 §4b — WorkflowDag renders the plan's data", () => {
  const plan = project({
    graph,
    viewHints: [{ layout: "dag", lane_by: "worker", tone: "ok-first", emphasize: ["plan"] }],
    phases: [phase("plan", "done"), phase("implement", "running")],
    orderNotes: [{ from_phase: "plan", to_phase: "implement" }],
  });
  const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));

  it("declared hint slots render their values (no Unspecified chip)", () => {
    expect(html).toContain("layout: dag");
    expect(html).toContain("lane_by: worker");
    expect(html).toContain("tone: ok-first");
    expect(html).not.toContain("Unspecified");
  });
  it("the observation join renders status words; unobserved -> the observation word only", () => {
    expect(html).toContain("Completed");      // plan: done
    expect(html).toContain("Running");        // implement: running
    expect(html).not.toContain("Unspecified"); // no declaration word on the node face
  });
  it("emphasize rides the declared pointer (the ring class lands on the node)", () => {
    expect(html).toContain("wf-node-emph");
  });
  it("the recovery styling rides the EXACT pair join only", () => {
    expect(html).toContain("wf-edge-recovery");
    expect(html).toContain("recovery observed");
  });
  it("progress facts render over the observation face", () => {
    expect(html).toContain("1/2 steps done");
  });
});

describe("K5 §2:84 — the two absence words NEVER mix on the faces", () => {
  it("the dag face is CLEAN when nothing is declared (no chip row); declared slots DO render", () => {
    // Roy 12/12: the graph face carries the reading — the hint-chip row
    // is noise when the profile committed NO slots. The §2:84
    // Unspecified face stays pinned on the rail/strip carriers (which
    // always render it). A declared slot, however, renders its value.
    const bare = project({ graph });
    const bareHtml = renderToStaticMarkup(createElement(WorkflowDag, { plan: bare }));
    expect(bareHtml).not.toContain("wf-plan-hints");   // clean face
    const declared = project({ graph, viewHints: [{ tone: "ok-first" }] });
    const decHtml = renderToStaticMarkup(createElement(WorkflowDag, { plan: declared }));
    expect(decHtml).toContain("wf-plan-hints");
    expect(decHtml).toContain("tone: ok-first");
  });
  it("an unobserved declared node -> the observation face says No progress reported (never Unspecified)", () => {
    const plan = project({ graph, phases: [phase("plan", "done")] });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(html).toContain("No progress reported");
    expect(html).not.toContain("Unspecified");
  });
});

describe("K5 §4b — WorkflowStrip renders the plan compactly", () => {
  it("the node strip + declared slots ride the same law", () => {
    const plan = project({
      graph,
      viewHints: [
        { layout: "strip", lane_by: "worker", tone: "ok-first", emphasize: ["implement"] },
      ],
      phases: [phase("plan", "done"), phase("implement", "failed")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowStrip, { plan }));
    expect(html).toContain("data-testid=\"wf-strip\"");
    expect(html).toContain("layout: strip");
    expect(html).toContain("Completed");
    expect(html).toContain("Failed");
    expect(html).not.toContain("Unspecified"); // every slot declared
  });
  it("undeclared slots render the declaration word on the strip face too", () => {
    // BOTH graph nodes carry a phase -> the observation face is COMPLETE,
    // so the face-wide absence of the observation word is the real §2:84
    // law (an unobserved DECLARED node would legitimately render it).
    const plan = project({
      graph, phases: [phase("plan", "done"), phase("implement", "done")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowStrip, { plan }));
    expect(html).toContain("Unspecified");
    expect(html).not.toContain("No progress reported"); // observation face complete
  });
});

describe("K5 §4b — WorkflowRail renders the plan (the generic observation-face default)", () => {
  it("the ordered node rail + status words ride the projection (no name anywhere)", () => {
    const plan = project({
      graph,
      viewHints: [{ layout: "rail", lane_by: "worker", tone: "ok-first", emphasize: ["plan"] }],
      phases: [phase("plan", "done"), phase("implement", "running")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowRail, { plan }));
    expect(html).toContain('data-testid="wf-rail"');
    expect(html).toContain("layout: rail");
    expect(html).toContain("Completed");   // plan: done
    expect(html).toContain("Running");     // implement: running
    expect(html).not.toContain("Unspecified"); // every slot declared
  });
  it("undeclared slots render the declaration word on the rail face too", () => {
    const plan = project({
      graph, phases: [phase("plan", "done"), phase("implement", "done")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowRail, { plan }));
    expect(html).toContain("Unspecified");
    expect(html).not.toContain("No progress reported"); // observation face complete
  });
});

describe("K5 §4b/§4c — STRUCTURAL no-name law on the carrier sources", () => {
  it("WorkflowDag/WorkflowStrip/WorkflowRail contain no identity token (no name branch exists)", () => {
    for (const src of [dagSrc, stripSrc, railSrc]) {
      expect(src.toLowerCase()).not.toContain("methodology");
      expect(src.toLowerCase()).not.toContain("superpowers");
    }
  });
});

describe("K5 graphics legs — dots, bar, tone, connectors (the visual faces)", () => {
  const plan = project({
    graph,
    viewHints: [{ layout: "dag", lane_by: "worker", tone: "ok-first",
                  emphasize: ["plan"] }],
    phases: [phase("plan", "done"), phase("implement", "running")],
    orderNotes: [{ from_phase: "plan", to_phase: "implement" }],
  });
  const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));

  it("every node face carries a status ball + glyph (dual-coded: hue + shape + word)", () => {
    // the SVG graph node IS a ball (wf-node-ball) carrying the hue via
    // the status class on the <g> (wf-node-done/wf-node-running) + a
    // SHAPE glyph (wf-node-glyph-check for done, -ring for running) —
    // the dual-coding law (hue channel + shape channel + the status
    // WORD text). Roy 12/16: nodes as balls + color, no boxes.
    expect(html).toContain("wf-node-done");        // plan: done
    expect(html).toContain("wf-node-running");     // implement: running
    expect(html).toContain("wf-node-ball");        // the ball (hue) face
    expect(html).toContain("wf-node-glyph-check"); // done: ✓ shape channel
    expect(html).toContain("wf-node-glyph-ring");  // running: ring shape
  });
  it("the progress face renders a bar whose fill is the done ratio", () => {
    expect(html).toContain("wf-bar");
    expect(html).toMatch(/width:\s*50%/);       // 1 of 2 done
  });
  it("tone ok-first rides a root modifier (the declared tone tints the face)", () => {
    expect(html).toContain("wf-tone-ok");
  });
  it("the graph draws the declared edges as SVG arrows (the dependency face)", () => {
    // 1 declared edge -> exactly 1 edge path (the dependency structure
    // SEEN as an arrow, not listed as text)
    expect((html.match(/class="wf-edge/g) ?? []).length).toBe(1);
    expect(html).toContain("marker-end");
  });
});

describe("K5 graphics legs — the same dot/bar/tone contract on rail + strip", () => {
  it("the rail face carries dots, bar fill and the tone modifier", () => {
    const railPlan = project({
      graph,
      viewHints: [{ layout: "rail", tone: "ok-first" }],
      phases: [phase("plan", "done"), phase("implement", "failed")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowRail, { plan: railPlan }));
    expect(html).toContain("ds-dot-success");
    expect(html).toContain("ds-dot-error");
    expect(html).toContain("wf-tone-ok");
    expect(html).toMatch(/width:\s*50%/);
  });
  it("the strip face carries dots, a full bar and the risk tone modifier", () => {
    const stripPlan = project({
      graph,
      viewHints: [{ layout: "strip", tone: "risk-first" }],
      phases: [phase("plan", "done"), phase("implement", "done")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowStrip, { plan: stripPlan }));
    expect(html).toContain("ds-dot-success");
    expect(html).toContain("wf-tone-risk");
    expect(html).toMatch(/width:\s*100%/);
  });
  it("an UNOBSERVED node face rides the hollow dot (absence is a shape, not a hue)", () => {
    const p = project({ graph, phases: [] });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan: p }));
    // the SVG graph node carries the unobserved face via wf-node-unobserved
    // (the hollow-ring shape lives in CSS; the word face still states
    // "No progress reported")
    expect(html).toContain("wf-node-unobserved");
    expect(html).not.toContain("wf-tone-");     // no tone declared -> no modifier
  });
  it("tone risk-first rides its own modifier on the dag face too", () => {
    const p = project({
      graph, viewHints: [{ tone: "risk-first" }],
      phases: [phase("plan", "failed")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan: p }));
    expect(html).toContain("wf-tone-risk");
  });
});

describe("K5 §4c — the RunDetail dispatch picks the carrier from the plan", () => {
  it("the carrier is picked by plan.carrier (dag/strip/rail arms — every arm generic)", () => {
    expect(rdSrc).toContain('plan.carrier === "dag"');
    expect(rdSrc).toContain('plan.carrier === "strip"');
    expect(rdSrc).toContain("<WorkflowDag plan={plan}");
    expect(rdSrc).toContain("<WorkflowStrip plan={plan}");
    expect(rdSrc).toContain("<WorkflowRail plan={plan}");
  });
  // Roy 12/12 ruling (no backward compat): the methodology-specific
  // carrier is DELETED — this pin IS the zero-trace law: reintroducing
  // any carrier reference (import, mount, or name in a comment) goes RED.
  it("ZERO TRACE: the retired carrier leaves no name in the dispatch source", () => {
    expect((rdSrc.match(/<SuperpowersWorkflow/g) ?? []).length).toBe(0);
    expect(rdSrc).not.toContain("SuperpowersWorkflow");
    // (identifier pin IS the law — .superpowers/ doc-path citations are
    //  project process files, not carrier traces)
  });
  it("the plan is projected from the wire face only (no identity input)", () => {
    expect(rdSrc).toContain("project({");
    // 12/12 full-cut: the projection reads the OPTIONAL wire faces verbatim
    // (detail?.steps?.graph) — an absent declaration projects to null,
    // never a derived stand-in.
    expect(rdSrc).toMatch(/graph: detail\?\.steps\?\.graph/);
    expect(rdSrc).toMatch(/reservedGroups: detail\?\.steps\?\.reserved_groups/);
  });
  it("the rail arm routes through the PROJECTED plan only (12/12 full-cut: railRows/detail gate CUT with WorkflowLanes)", () => {
    // the old railRows(detail) gate belonged to the retired lanes view;
    // the rail now receives the projector output — no detail-shaped
    // row model exists anymore.
    expect(rdSrc).toMatch(/<WorkflowRail plan=\{plan\}/);
    expect(rdSrc).not.toMatch(/railRows\(/);
  });
});

// ---- v0.0.14 rework face (Roy ruling: restore the check family so
// gates are declarable; the rollback edge renders end-to-end) --------
describe("v0.0.14 rework — the backward (rollback) edge face", () => {
  // the demo's declared structure: design → implement → verify(gate)
  // → complete, plus the rework arc verify → implement (rollback,
  // on=fail) — the L4-declared way back.
  const reworkGraph: WorkflowGraph = {
    nodes: [
      { id: "design", kind: "task" },
      { id: "implement", kind: "task" },
      { id: "verify", kind: "gate" },
      { id: "complete", kind: "task" },
    ],
    edges: [
      { from: "design", to: "implement", kind: "sequential" },
      { from: "implement", to: "verify", kind: "sequential" },
      { from: "verify", to: "complete", kind: "sequential", on: "pass" },
      { from: "verify", to: "implement", kind: "rollback", on: "fail" },
    ],
  };

  it("levelRows EXCLUDES backward edges — levels ride the forward DAG only", () => {
    // a rollback edge would close a cycle (verify→implement while
    // implement→verify is forward) — the positioning graph must drop
    // it: four forward levels, one node each.
    const nodes = reworkGraph.nodes.map((n) => ({
      id: n.id, declared: true, status: null, emphasized: false,
    }));
    const rows = levelRows(nodes, reworkGraph.edges!);
    expect(rows).toEqual([["design"], ["implement"], ["verify"],
                          ["complete"]]);
  });

  it("the projector passes the edge kind + on through (UiPlanEdge)", () => {
    const plan = project({ graph: reworkGraph });
    const rb = plan.edges.find((e) => e.kind === "rollback")!;
    expect(rb).toMatchObject({ from: "verify", to: "implement",
                               on: "fail" });
  });

  it("ACTIVE rework face: source failed -> solid warning + 'rework' marker", () => {
    const plan = project({
      graph: reworkGraph,
      phases: [phase("design", "done"), phase("implement", "done"),
               phase("verify", "failed")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(html).toContain("wf-edge-rework");
    expect(html).toContain("wf-edge-rework-active");
    expect(html).toContain('data-active="true"');
    expect(html).toContain(">rework</text>");
    // React escapes the '>' in the title text (-> becomes -&gt;)
    expect(html).toContain("rework: rollback verify -&gt; implement");
  });

  it("SUBDUED rework face: source not failed -> dashed, no marker", () => {
    const plan = project({
      graph: reworkGraph,
      phases: [phase("design", "done"), phase("implement", "done"),
               phase("verify", "done")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(html).toContain("wf-edge-rework");
    expect(html).not.toContain("wf-edge-rework-active");
    expect(html).toContain('data-active="false"');
    expect(html).not.toContain(">rework</text>");
  });

  it("an unobserved source stays SUBDUED (absence is never a failure claim)", () => {
    const plan = project({ graph: reworkGraph, phases: [] });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(html).toContain("wf-edge-rework");
    expect(html).not.toContain("wf-edge-rework-active");
  });

  it("COUNT face: verify x3 -> 'rework ×2' rides the edge (active AND subdued)", () => {
    // the source's first-wins join says failed -> ACTIVE face, the
    // observed count rides in warning ink
    const active = project({
      graph: reworkGraph,
      phases: [phase("design", "done"), phase("implement", "done"),
               phase("verify", "failed"), phase("verify", "failed"),
               phase("verify", "done")],
    });
    const actHtml = renderToStaticMarkup(
      createElement(WorkflowDag, { plan: active }));
    expect(actHtml).toContain("wf-edge-rework-active");
    expect(actHtml).toContain("rework ×2");
    // the run CLOSED done (the last verify passed) -> the join says
    // done -> SUBDUED face, but the observed count still rides (quiet
    // ink — the face claims no active state)
    const subdued = project({
      graph: reworkGraph,
      phases: [phase("design", "done"), phase("implement", "done"),
               phase("verify", "done"), phase("verify", "done"),
               phase("verify", "done")],
    });
    const subHtml = renderToStaticMarkup(
      createElement(WorkflowDag, { plan: subdued }));
    expect(subHtml).not.toContain("wf-edge-rework-active");
    expect(subHtml).toContain("rework ×2");
    expect(subHtml).toContain("wf-rework-marker-quiet");
  });

  it("NEVER a fake 0: one observation claims no count (today's face)", () => {
    const plan = project({
      graph: reworkGraph,
      phases: [phase("verify", "failed")],
    });
    const html = renderToStaticMarkup(createElement(WorkflowDag, { plan }));
    expect(html).not.toContain("rework ×");
    expect(html).toContain(">rework</text>");   // the active face as today
  });
});

// ---- Task 6 (explicit-run-lifecycle): the phase<->worker derivation ---
// The query-time law (design §3): the mapping is derived at projection
// time from the event-derived faces — a stage_marker task's worker_id
// IS the stating event's trace.worker_id; nothing stored, nothing
// backend-side. Root events carry no worker_id, so a worker_id on a
// stated marker IS a subagent statement by construction.
describe("Task 6 — the projector derives the phase<->worker face", () => {
  it("phaseWorkers accumulate per node: distinct ids, first-stated order", () => {
    const plan = project({
      graph,
      phaseWorkers: [
        { phase: "implement", worker_id: "w2" },
        { phase: "plan", worker_id: "w1" },
        { phase: "plan", worker_id: "w1" },   // duplicate: deduped
        { phase: "plan", worker_id: "w2" },
      ],
    });
    const byId = new Map(plan.nodes.map((n) => [n.id, n]));
    expect(byId.get("plan")!.workers).toEqual(["w1", "w2"]);
    expect(byId.get("implement")!.workers).toEqual(["w2"]);
  });

  it("no phaseWorkers input -> every node's workers is [] (no chip, no expansion)", () => {
    const plan = project({ graph, phases: [phase("plan", "done")] });
    for (const n of plan.nodes) expect(n.workers).toEqual([]);
  });

  it("an observed-only node joins workers by name equality (the status join's rule)", () => {
    const plan = project({
      graph,
      phases: [phase("hotfix", "running")],
      phaseWorkers: [{ phase: "hotfix", worker_id: "w1" }],
    });
    const hot = plan.nodes.find((n) => n.id === "hotfix")!;
    expect(hot.declared).toBe(false);
    expect(hot.workers).toEqual(["w1"]);
  });

  it("phaseWorkerFacts extracts STATED worker markers only — root markers never ride", () => {
    const mk = (title: string | undefined, wid: string | undefined) => ({
      task_id: `marker:${title}:${wid ?? "root"}`,
      source_kind: "stage_marker" as const,
      run_id: "r1",
      ...(title !== undefined ? { title } : {}),
      ...(wid !== undefined ? { worker_id: wid } : {}),
      status: "done" as const,
      evidence: [],
    });
    expect(phaseWorkerFacts(null)).toEqual([]);
    expect(phaseWorkerFacts(undefined)).toEqual([]);
    const facts = phaseWorkerFacts({
      items: [
        mk("design", "w1"),          // a subagent stated it
        mk("implement", undefined),  // the main stream stated it — NOT a worker fact
        mk(undefined, "w1"),         // a marker without a stated name has no join key
        { task_id: "worker:w1", source_kind: "worker_spawned" as const,
          run_id: "r1", worker_id: "w1", status: "done" as const,
          evidence: [] },            // a spawn is not a phase statement
      ],
      containment_edges: [],
    });
    expect(facts).toEqual([{ phase: "design", worker_id: "w1" }]);
  });
});
