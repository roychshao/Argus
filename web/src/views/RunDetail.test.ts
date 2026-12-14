// RunDetail.test.ts — 12/12 full-cut REWRITE: the fact-only detail page.
// The old six-zone pins (Methodology recognition card, Relations,
// Progress strip, evidence drill, artifacts lane, rework section) are
// CUT with the identification faces. What remains pinned: the pure
// event-search predicate (clock law: occurred_at is NOT a search
// field), the stage-fold status law, the carrier dispatch on the
// plan, and the structural no-identification law on the source.
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { eventMatches } from "./RunDetail";
import { phaseExpansion, PhaseExpansion } from "./RunDetail";
import { project } from "../uiProjector";
import type {
  CanonicalEvent, RunDetail as RunDetailData, RunStage, RunWorker,
  StepPhase, TaskNode, TaskProjection, TaskStatus, WorkflowGraph,
} from "../api";

const rawSrc = fs.readFileSync(new URL("./RunDetail.tsx", import.meta.url), "utf8");
// comments document the cut (the header names what left); the structural
// law is about the SHIPPED CODE — strip comments before scanning.
const src = rawSrc.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const ev = (over: Partial<CanonicalEvent> = {}): CanonicalEvent => ({
  event_id: "e1", occurred_at: "2026-12-01T00:00:00Z",
  source: { runtime: "hermes", native_id: "n1", native_type: "x",
            raw_ref: "raw://live/e1" },
  trace: { run_id: "r1" }, seq: 7, kind: "tool_call",
  payload: {}, ...over,
});

describe("eventMatches — the client search predicate", () => {
  it("an empty query is the identity — never a filter of nothing", () => {
    expect(eventMatches(ev(), "")).toBe(true);
    expect(eventMatches(ev(), "   ")).toBe(true);
  });
  it("matches kind / seq / raw_ref substrings, case-insensitive", () => {
    expect(eventMatches(ev(), "TOOL_CALL")).toBe(true);
    expect(eventMatches(ev(), "7")).toBe(true);
    expect(eventMatches(ev(), "RAW://LIVE")).toBe(true);
    expect(eventMatches(ev(), "zzz")).toBe(false);
  });
  it("matches payload.name / payload.status when the strings are there", () => {
    expect(eventMatches(ev({ payload: { name: "Bash" } }), "bash")).toBe(true);
    expect(eventMatches(ev({ payload: { status: "done" } }), "done")).toBe(true);
    // a non-string payload field never String()-coerces into the haystack
    expect(eventMatches(ev({ payload: { name: 42 } }), "42")).toBe(false);
  });
  it("CLOCK LAW: occurred_at is deliberately NOT a search field", () => {
    const e = ev({ occurred_at: "2026-12-25T08:00:00Z" });
    expect(eventMatches(e, "2026-12-25")).toBe(false);
  });
});

describe("carrier dispatch — the projected face (K5, structural)", () => {
  it("the source dispatches on plan.carrier into the three carriers", () => {
    expect(src).toContain('plan.carrier === "dag"');
    expect(src).toContain('plan.carrier === "strip"');
    expect(src).toContain("<WorkflowRail");
    expect(src).toContain("<WorkflowDag");
    expect(src).toContain("<WorkflowStrip");
  });
  it("the projector input carries NO identity field (the structural law)", () => {
    expect(src).toContain("project({");
    const projCall = src.slice(src.indexOf("project({"), src.indexOf("}), [detail]"));
    expect(projCall).toContain("graph:");
    expect(projCall).toContain("reservedGroups:");
    expect(projCall).not.toMatch(/methodology|identity|recognition/);
  });
  it("the plan type is the projector's inferred face (no separate alias)", () => {
    // RunDetail consumes project()'s return directly — there is no
    // hand-rolled plan type to drift from the projector contract.
    expect(src).not.toMatch(/interface\s+\w*Plan\w*\s*\{/);
  });
  it("the observation face rides the wire's TASKS projection (stage_marker join)", () => {
    // the phases input is derived by the pure model from detail.tasks
    // (marker task titles ARE the stated stage names) — never a
    // stand-in, never an identity field.
    expect(src).toContain('from "../phaseModel"');
    expect(src).toMatch(/phases: observedPhases\(detail\?\.tasks\)/);
  });
  it("the stage rows carry a status rail (wire statuses only, visual)", () => {
    expect(src).toContain("stage-rail");
    expect(src).toMatch(/STAGE_RAIL_CLASS\[s\.status\]/);
  });
  it("the absent-declaration face states the absence (never blank, never 無)", () => {
    expect(src).toContain("No declared workflow profile");
    expect(src).not.toMatch(/無/);
  });
});

describe("12/12 full-cut structural law — the source carries no identification tokens", () => {
  it("no methodology/fingerprint/recognition/evidence-grammar/Sdd token", () => {
    for (const bad of ["methodology", "fingerprint", "recognition",
                       "evidence_grammar", "Sdd", "runModel", "outcomeModel",
                       "progressModel", "stepsModel", "tasksModel",
                       "InterpretationPanel", "VerificationPanel",
                       "ArtifactLane", "ReworkSection"]) {
      expect(src).not.toContain(bad);
    }
  });
  it("the workflow zone reads the plan ONLY (projector-driven, K5)", () => {
    expect(src).toContain('from "../uiProjector"');
    expect(src).toContain("plan.carrier");
  });
  it("the tasks face feeds the workflow graph (observedPhases), never a separate zone", () => {
    // Roy 12/12: the tasks zone is REMOVED — the wire's tasks projection
    // now rides the WORKFLOW graph as the observation face (the pure
    // phaseModel derivation); there is no standalone Tasks section.
    expect(src).toContain("detail?.tasks");
    expect(src).toContain("observedPhases");
    expect(src).not.toContain("No task data observed for this run.");
  });
});

// ---- Task 6 (explicit-run-lifecycle): the chip-node expansion ---------
// The panel answers "which stage is this node / who made it" at the node. Its
// data source is the EVENT-DERIVED face already in run_detail (tasks +
// stages) — complete + synchronous; the paged raw-event stream is never
// the source (a partial page would claim a partial count as whole).
// IRON LAW: an unbound worker (inner_meta ABSENT) renders a plain
// summary — a diagram element there would be fabrication.

const markerTask = (
  title: string | undefined, wid: string | undefined, seq: number,
  status: TaskStatus = "done",
): TaskNode => ({
  task_id: `marker:m${seq}`, source_kind: "stage_marker", run_id: "r1",
  ...(title !== undefined ? { title } : {}),
  ...(wid !== undefined ? { worker_id: wid } : {}),
  status,
  evidence: [{ event_id: `ev${seq}`, run_id: "r1", seq }],
});

const spawnTask = (wid: string, seq: number): TaskNode => ({
  task_id: `worker:${wid}`, source_kind: "worker_spawned", run_id: "r1",
  worker_id: wid, status: "done",
  evidence: [{ event_id: `ev${seq}`, run_id: "r1", seq }],
});

const workerRow = (over: Partial<RunWorker> = {}): RunWorker => ({
  session_id: "w1", model: null, goal: null, summary: null,
  tools: [], status: "done", tools_total: 0, ...over,
});

const stageRow = (name: string, w: RunWorker | null): RunStage => ({
  name, kind: "other", status: w?.status ?? "unknown",
  started: null, ended: null, worker: w,
});

const detailOf = (
  stages: RunStage[], tasks?: TaskProjection,
): RunDetailData => ({ run_id: "r1", title: "T", started: null, stages, tasks });

const linGraph: WorkflowGraph = {
  nodes: [{ id: "design", label: "Design" }, { id: "implement" }],
  edges: [{ from: "design", to: "implement", kind: "sequential" }],
};
const ph = (name: string, status: StepPhase["status"]): StepPhase =>
  ({ phase: name, status });

describe("Task 6 — phaseExpansion: the chip-node panel derivation (pure)", () => {
  it("(d) a MAIN-ONLY phase opens NOTHING — null facts (no chip, no expansion)", () => {
    const d = detailOf(
      [stageRow("main", workerRow({ session_id: "r1" }))],
      { items: [markerTask("design", undefined, 1)], containment_edges: [] },
    );
    const p = project({ graph: linGraph, phases: [ph("design", "done")] });
    expect(phaseExpansion(d, p, "design")).toBeNull();
    // no selection / unknown selection: nothing opens either
    expect(phaseExpansion(d, p, null)).toBeNull();
    expect(phaseExpansion(d, p, "ghost")).toBeNull();
  });

  it("worker-stated phase -> facts: main-stated flag, worker status + event count", () => {
    const d = detailOf(
      [stageRow("", workerRow({ session_id: "w1", status: "running" }))],
      { items: [
          spawnTask("w1", 1),
          markerTask("design", "w1", 2),
          markerTask("design", "w1", 3),      // the worker stated it twice
          markerTask("design", undefined, 4), // the main stream stated it too
        ], containment_edges: [] },
    );
    const p = project({
      graph: linGraph,
      phaseWorkers: [{ phase: "design", worker_id: "w1" }],
    });
    const facts = phaseExpansion(d, p, "design");
    expect(facts).not.toBeNull();
    expect(facts!.phase).toBe("design");
    expect(facts!.mainStated).toBe(true);
    expect(facts!.workers).toHaveLength(1);
    expect(facts!.workers[0].workerId).toBe("w1");
    // the status rides the STAGES face (wire status, never a fold guess)
    expect(facts!.workers[0].status).toBe("running");
    // the event count rides the tasks face (evidence rows = event
    // occurrences): spawn(1) + two stated markers(2) == 3
    expect(facts!.workers[0].eventCount).toBe(3);
  });

  it("a bound worker carries its inner face; an UNBOUND worker carries NONE (iron law)", () => {
    const inner = { steps: { graph: linGraph } };
    const bound = detailOf(
      [stageRow("", workerRow({ session_id: "w1", inner_meta: inner }))],
      { items: [markerTask("design", "w1", 1)], containment_edges: [] },
    );
    const unbound = detailOf(
      [stageRow("", workerRow({ session_id: "w1" }))],
      { items: [markerTask("design", "w1", 1)], containment_edges: [] },
    );
    const p = project({
      graph: linGraph, phaseWorkers: [{ phase: "design", worker_id: "w1" }],
    });
    const bf = phaseExpansion(bound, p, "design")!;
    expect(bf.workers[0].inner).toEqual(inner);
    const uf = phaseExpansion(unbound, p, "design")!;
    // absence stays absence — never null-degraded, never a stand-in
    expect(uf.workers[0].inner).toBeUndefined();
  });

  it("a worker with no stage row degrades to unknown (never done by default)", () => {
    const d = detailOf([], {
      items: [markerTask("design", "w1", 1)], containment_edges: [],
    });
    const p = project({
      graph: linGraph, phaseWorkers: [{ phase: "design", worker_id: "w1" }],
    });
    const facts = phaseExpansion(d, p, "design")!;
    expect(facts.workers[0].status).toBe("unknown");
  });
});

describe("Task 6 — PhaseExpansion renders the panel (node-only)", () => {
  const innerGraph: WorkflowGraph = {
    nodes: [{ id: "a", label: "A" }, { id: "b" }, { id: "c" }],
    edges: [
      { from: "a", to: "b", kind: "sequential" },
      { from: "b", to: "c", kind: "sequential" },
    ],
  };

  it("(b) a worker WITH an inner profile renders its inner diagram — node count == inner phases", () => {
    const html = renderToStaticMarkup(createElement(PhaseExpansion, {
      facts: {
        phase: "design", label: "Design", mainStated: true,
        workers: [{
          workerId: "w1", status: "done", eventCount: 4,
          inner: { steps: { graph: innerGraph } },
          // the worker's stated phases (its events' observation face)
          phases: [ph("a", "done"), ph("b", "done"), ph("c", "running")],
        }],
      },
    }));
    // the SAME uiProjector + carrier dispatch render the inner face —
    // three declared inner nodes -> three node boxes in the markup
    expect((html.match(/class="wf-node /g) ?? []).length).toBe(3);
    expect(html).toContain("wf-dag");           // the dag carrier rendered
    expect(html).toContain(">Design<");          // the phase heading
    expect(html).toContain("Completed");         // the worker status word
  });

  it("(c) a worker WITHOUT an inner profile: plain summary, NO diagram element", () => {
    const html = renderToStaticMarkup(createElement(PhaseExpansion, {
      facts: {
        phase: "design", label: "Design", mainStated: false,
        workers: [{
          workerId: "w1", status: "failed", eventCount: 7,
          inner: undefined, phases: [],
        }],
      },
    }));
    // the plain summary: status + event count
    expect(html).toContain("Failed");
    expect(html).toContain("7 events");
    // IRON LAW: no diagram element for an unbound worker — the source
    // never declared it, the panel never fabricates it
    expect(html).not.toContain("<svg");
    expect(html).not.toContain("wf-graph");
    expect(html).not.toContain("wf-dag");
    expect(html).not.toContain("wf-node");
  });
});
