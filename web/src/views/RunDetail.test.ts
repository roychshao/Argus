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
import { phaseExpansion, PhaseExpansion, RunArtifactsEntry } from "./RunDetail";
import WorkflowRail from "./WorkflowRail";
import { project } from "../uiProjector";
import type {
  CanonicalEvent, RunDetail as RunDetailData, RunStage, RunWorker,
  StepPhase, StepPhaseRow, TaskNode, TaskProjection, TaskStatus,
  WorkflowGraph,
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
  it("the RUN-level observation face IS the wire's steps.phases (Q4 single source)", () => {
    // Task 8 (Q4 resolution): `detail?.steps?.phases ?? []` REPLACES
    // the tasks-derived observedPhases(...) at the RUN level — single
    // source, no coexistence, no double-count. The tasks projection
    // still rides the zone through the phase<->worker statements
    // (phaseWorkerFacts, unchanged) and the WORKER inner face (pinned
    // in the Task 8 block below — a different projection, untouched).
    expect(src).toContain('from "../phaseModel"');
    expect(src).toMatch(/phases: detail\?\.steps\?\.phases \?\? \[\]/);
    expect(src).not.toMatch(/phases: observedPhases\(detail\?\.tasks\)/);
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
  it("the tasks face rides the workflow zone (chips + worker inner face), never a separate zone", () => {
    // Roy 12/12: the tasks zone is REMOVED — there is no standalone
    // Tasks section. Post-Task-8 (Q4): the RUN-level observation face
    // is the wire's steps.phases (pinned above). 2026-12-17 live-test
    // fix: the chip face consumes the wire's derived phase_workers via
    // pickPhaseWorkers (tasks-face fallback inside the selector), and
    // the WORKER inner face prefers the wire's inner_phases with the
    // tasks derivation as its fallback — the tasks face still rides
    // the zone, never a separate zone.
    expect(src).toContain("pickPhaseWorkers(");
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

// ---- Task 8 (observation-face): the wire `steps.phases` face at the
// RUN level (Q4 single source) + the `observed` evidence word (Q2) ----
// The run-level project() call consumes `detail?.steps?.phases ?? []`
// (pinned structurally in the carrier-dispatch block above); the
// WORKER inner face KEEPS its tasks-derived projection (a different
// projection — pinned below). ABSENCE LAW (Task 5): steps.phases is
// OPTIONAL — a detail WITHOUT it projects to [] and renders `Not
// observed` per declared node (the honest post-cut-aligned state for
// profiles without artifact rows); never a crash, never a fabricated
// carrier.

const wirePh = (
  phase: string, status: StepPhase["status"],
): StepPhaseRow => ({
  phase, status, span: null, instances: [],
});

const detailWith = (over: Partial<RunDetailData> = {}): RunDetailData =>
  ({ run_id: "r1", title: "T", started: null, stages: [], ...over });

describe("Task 8 — Q4: the RUN-level single source (structural)", () => {
  const runCallAt = src.indexOf("const plan = useMemo(() => project({");
  const runCall = src.slice(runCallAt, src.indexOf("}), [detail]"));

  it("the run-level project() call consumes the WIRE face — no tasks-derived phases coexist", () => {
    expect(runCallAt).toBeGreaterThan(-1);
    expect(runCall).toContain("phases: detail?.steps?.phases ?? []");
    // single source, no coexistence/double-count: the run-level call
    // NEVER re-derives phases from the tasks projection.
    expect(runCall).not.toContain("observedPhases");
    // the phase<->worker chip statements (Task 6) are a DIFFERENT
    // derivation: 2026-12-17 live-test fix — the wire's derived
    // phase_workers face (pickPhaseWorkers, tasks-face fallback
    // inside the selector). Phases stay wire-only; the selector only
    // feeds the chip face.
    expect(runCall).toContain("phaseWorkers: pickPhaseWorkers(detail)");
  });

  it("the WORKER inner face prefers the wire inner_phases, tasks derivation as fallback", () => {
    // 2026-12-17 live-test fix: the inner face's statuses ride the
    // backend's worker-scoped observation (inner_phases — the live
    // carrier); the tasks-derived projection stays as the fallback
    // (the import/demo carrier — a different projection).
    expect(src).toMatch(/inner_phases \?\? observedPhases\(detail\.tasks, wid\)/);
  });
});

describe("Task 8 — the absence law + the observed face (behavioral)", () => {
  it("ABSENCE: a detail WITHOUT steps.phases -> [] -> No progress reported per declared node (never a crash, never a fabricated carrier)", () => {
    const noSteps = detailWith();
    const stepsNoPhases = detailWith({ steps: { graph: linGraph } });
    // the EXACT run-level expression (Q4 single source):
    const phasesOf = (d: RunDetailData): StepPhase[] => d.steps?.phases ?? [];
    expect(phasesOf(noSteps)).toEqual([]);
    expect(phasesOf(stepsNoPhases)).toEqual([]);
    const plan = project({ graph: linGraph, phases: phasesOf(noSteps) });
    // every declared node: null status (the observation face stated
    // NOTHING — never a stand-in).
    expect(plan.nodes.every((n) => n.status === null)).toBe(true);
    const html = renderToStaticMarkup(createElement(WorkflowRail, { plan }));
    // two declared nodes -> two `No progress reported` words; NO evidence
    // word, NO lit hue (absence is a SHAPE, never a color claim).
    expect((html.match(/>No progress reported</g) ?? []).length).toBe(2);
    expect(html).not.toContain(">Observed<");
    expect(html).not.toContain("ds-dot-success");
  });

  it("PRESENT: wire rows (observed + unobserved) feed the projector UNCHANGED -> the evidence word + the lit done hue (Q2)", () => {
    const detail = detailWith({
      steps: {
        graph: linGraph,
        phases: [
          wirePh("design", "observed"),
          wirePh("implement", "unobserved"),
        ],
      },
    });
    const plan = project({
      graph: detail.steps?.graph ?? null,
      phases: detail.steps?.phases ?? [],
    });
    expect(plan.nodes.find((n) => n.id === "design")?.status).toBe("observed");
    expect(plan.nodes.find((n) => n.id === "implement")?.status)
      .toBe("unobserved");
    const html = renderToStaticMarkup(createElement(WorkflowRail, { plan }));
    // the EVIDENCE word (Q2 — NOT the done word: #3 overclaim law)
    // + the LIT dot class reusing the done hue (no new CSS claim).
    expect(html).toContain(">Observed<");
    expect(html).toContain("ds-dot-success");
    expect(html).not.toContain(">Completed<");
    // the unobserved sibling still states its display state
    expect(html).toContain(">No progress reported<");
  });

  it("PROGRESS: observed counts toward the lit nodes (R2 — the pin asserts observed is counted)", () => {
    // R2: after the Q4 swap the run-level wire vocabulary is
    // {observed, unobserved} — no pin here asserts `done` contributes
    // at the run level; the worker inner face keeps its own
    // tasks-derived projection (done statuses ride THAT face).
    const plan = project({
      phases: [
        wirePh("a", "observed"),
        wirePh("b", "observed"),
        wirePh("c", "unobserved"),
      ],
    });
    expect(plan.progress).toEqual({ done: 2, total: 3 });
  });
});

// 2026-12-17 live-test fix: the LIVE chip carrier. The backend derives
// the phase<->worker facts from worker-stated markers (phase_workers on
// run_detail) and the worker's OWN inner observation face (inner_phases
// on the worker entry) — both fact-gated, ABSENT when there is no
// fact. The frontend consumes the wire faces; the tasks-face derivation
// stays as the fallback (import/demo carrier).
import { pickPhaseWorkers } from "../phaseModel";

describe("live chip faces — phase_workers + inner_phases (2026-12-17 fix)", () => {
  it("pickPhaseWorkers: the wire face wins when present", () => {
    const d = {
      phase_workers: [{ phase: "design", worker_id: "w1" }],
      tasks: { items: [markerTask("implement", "w2", 1)], containment_edges: [] },
    } as unknown as RunDetailData;
    expect(pickPhaseWorkers(d)).toEqual([{ phase: "design", worker_id: "w1" }]);
  });

  it("pickPhaseWorkers: the tasks-face fallback when the wire key is ABSENT", () => {
    const d = detailOf(
      [stageRow("main", workerRow({ session_id: "r1" }))],
      { items: [markerTask("design", "w1", 1)], containment_edges: [] },
    );
    expect(pickPhaseWorkers(d)).toEqual([{ phase: "design", worker_id: "w1" }]);
  });

  it("pickPhaseWorkers: [] when neither carries a fact (absence stays absent)", () => {
    expect(pickPhaseWorkers({} as RunDetailData)).toEqual([]);
    expect(pickPhaseWorkers(detailOf([], undefined))).toEqual([]);
  });

  it("phaseExpansion: the worker's inner_phases ride its inner face statuses", () => {
    const inner = { steps: { graph: linGraph } };
    const innerPhases = [ph("w-design", "done"), ph("w-implement", "observed")];
    const d = detailOf(
      [stageRow("", workerRow({
        session_id: "w1", inner_meta: inner, inner_phases: innerPhases,
      }))],
      { items: [markerTask("design", "w1", 1)], containment_edges: [] },
    );
    const p = project({
      graph: linGraph, phaseWorkers: [{ phase: "design", worker_id: "w1" }],
    });
    const facts = phaseExpansion(d, p, "design");
    expect(facts).not.toBeNull();
    // the inner face observation comes from the WIRE face — not a
    // tasks-face re-derivation (the live worker marks its inner checks)
    expect(facts!.workers[0].phases).toEqual(innerPhases);
  });

  it("phaseExpansion: without inner_phases the tasks fallback rides (unchanged)", () => {
    const d = detailOf(
      [stageRow("", workerRow({ session_id: "w1" }))],
      { items: [markerTask("design", "w1", 1)], containment_edges: [] },
    );
    const p = project({
      graph: linGraph, phaseWorkers: [{ phase: "design", worker_id: "w1" }],
    });
    const facts = phaseExpansion(d, p, "design");
    expect(facts!.workers[0].phases).toEqual([{ phase: "design", status: "done" }]);
  });

  it("structural: the plan input consumes pickPhaseWorkers; the inner face prefers inner_phases", () => {
    expect(src).toContain("pickPhaseWorkers(");
    expect(src).toContain("inner_phases ?? observedPhases(");
  });
});

describe("F2 raw events — no kind-family accent (Roy 12/17: raw events stay raw)", () => {
  it("keeps the touch target floor literal (touchLaw pin survives)", () => {
    expect(src).toMatch(/rd-event-head min-h-\[40px\]/);
  });
});

// v0.0.19 (worker/run artifacts, Task 7): the GATED artifacts entries.
// The absence law — the entry rides ONLY when the count is present AND
// > 0; an absent/0 count means the entry is NOT in the DOM (never a
// dead/zero button). The worker row is a whole-row link (the mockup's
// role=link treatment); the run-level entry is a solo button.
describe("v0.0.19 Task 7 — the gated artifacts entries (absence law)", () => {
  it("worker row WITH a positive count: whole-row link + Artifacts → in the DOM", () => {
    const html = renderToStaticMarkup(createElement(PhaseExpansion, {
      runId: "r1",
      facts: {
        phase: "design", label: "Design", mainStated: false,
        workers: [{
          workerId: "w1", status: "done", eventCount: 3,
          inner: undefined, phases: [], artifactCount: 2,
        }],
      },
    }));
    expect(html).toContain("Artifacts →");
    expect(html).toContain("#/run/r1/worker/w1/artifacts");
    // the whole row is the link (the mockup's role=link treatment)
    expect(html).toMatch(/<a href="[^"]*\/worker\/w1\/artifacts"/);
  });

  it("worker row WITHOUT the count key: the entry is NOT in the DOM", () => {
    const html = renderToStaticMarkup(createElement(PhaseExpansion, {
      runId: "r1",
      facts: {
        phase: "design", label: "Design", mainStated: false,
        workers: [{
          workerId: "w1", status: "done", eventCount: 3,
          inner: undefined, phases: [],
        }],
      },
    }));
    expect(html).not.toContain("Artifacts");
    expect(html).not.toContain("/artifacts");
  });

  it("worker row with count 0: hidden (the gate is present && > 0)", () => {
    const html = renderToStaticMarkup(createElement(PhaseExpansion, {
      runId: "r1",
      facts: {
        phase: "design", label: "Design", mainStated: false,
        workers: [{
          workerId: "w1", status: "done", eventCount: 3,
          inner: undefined, phases: [], artifactCount: 0,
        }],
      },
    }));
    expect(html).not.toContain("Artifacts");
  });

  it("RunArtifactsEntry WITH a positive count: the run-level link rides", () => {
    const html = renderToStaticMarkup(
      createElement(RunArtifactsEntry, { runId: "r1", count: 3 }),
    );
    // the count RIDES the label (a bare "Artifacts →" was invisible
    // enough that the entry went unseen) — the number is evidence.
    expect(html).toContain("Artifacts");
    expect(html).toContain("(3)");
    expect(html).toContain("#/run/r1/artifacts");
  });

  it("RunArtifactsEntry with the count ABSENT: nothing renders (no dead button)", () => {
    const html = renderToStaticMarkup(
      createElement(RunArtifactsEntry, { runId: "r1" }),
    );
    expect(html).toBe("");
  });

  it("RunArtifactsEntry with count 0: nothing renders", () => {
    const html = renderToStaticMarkup(
      createElement(RunArtifactsEntry, { runId: "r1", count: 0 }),
    );
    expect(html).toBe("");
  });
});
