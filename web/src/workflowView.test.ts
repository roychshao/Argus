// workflowView.test.ts — v0.0.9 W1 pure-model pins for the workflow
// lanes face (instruction §4.3). The fixtures cover the mandated matrix:
// linear workflow / parallel workers with SUPPORTED overlapping
// intervals / sequence without dependency / retry-rework sequence with
// linkage grading / interrupted state / missing timestamps / partially
// observed workflow / no workflow structure / dense listing. The law
// under test is the §4.1 one, restated as a knife: NO renderer input
// order, phase adjacency, worker co-occurrence or name similarity may
// ever mint a dependency or causal edge — the view's dependency face
// is a structural constant, and its connectors come ONLY from the
// shipped steps/tasks/rework facts.
import { describe, expect, it } from "vitest";
import type {
  ReworkInstance, RunDetail, RunStage, StepInstance, StepPhase,
  TaskEvidenceOccurrence, TaskNode, WorkflowSteps,
} from "./api";
import {
  buildWorkflowView, seqPct, wfOutcomeGlyph, wfPhaseGlyph, wfTaskGlyph,
} from "./workflowView";

const T = (s: number) => `2026-12-06T00:${String(Math.floor(s / 60) % 60).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}+00:00`;

const inst = (over: Partial<StepInstance> = {}): StepInstance => ({
  marker: "superpowers:x", skill: "x", event_id: "ev-1", seq: 1,
  ts: T(1), worker_id: "run-1", ordinal: 1, ...over,
});

const phase = (p: string, status: StepPhase["status"], instances: StepInstance[],
               span: StepPhase["span"] = null): StepPhase =>
  ({ phase: p, status, span, instances });

const detail = (over: Partial<RunDetail> = {}): RunDetail => ({
  run_id: "run-1", title: "R", started: T(0), methodology: "superpowers",
  recognition: "recognized", stages: [], ...over,
});

const steps = (phases: StepPhase[], order_notes: WorkflowSteps["order_notes"] = []): WorkflowSteps =>
  ({ phases, order_notes });

const rw = (over: Partial<ReworkInstance> & { id: string }): ReworkInstance => ({
  signal: "verification_retry", linkage: "confirmed", target: {},
  attempt_count: 2, first_seq: 1, last_seq: 2,
  attempts: [], evidence: [], ...over,
});

// ------------------------------------------------------------- no flow
describe("no workflow structure — the existing honest empty state owns it", () => {
  it("absent steps key -> observed false, everything empty", () => {
    const v = buildWorkflowView(detail());
    expect(v.observed).toBe(false);
    expect(v.lanes).toEqual([]);
    expect(v.rows).toEqual([]);
    expect(v.markers).toEqual([]);
  });
  it("ambiguous recognition forces the generic arm — no rail borrowed", () => {
    const v = buildWorkflowView(detail({
      recognition: "ambiguous",
      steps: steps([phase("plan", "done", [inst()])]),
    }));
    expect(v.observed).toBe(false);
  });
});

// ---------------------------------------------------------- linear work
describe("linear workflow — lanes, order, passthrough", () => {
  const v = buildWorkflowView(detail({
    steps: steps([
      phase("bootstrap", "done", [inst({ marker: "superpowers:bootstrap", skill: "bootstrap", seq: 1 })]),
      phase("plan", "done", [inst({ marker: "superpowers:planning", skill: "planning", seq: 5, event_id: "ev-5" })]),
      phase("implement", "done", [inst({ marker: "superpowers:executing", skill: "executing", seq: 9, event_id: "ev-9" })]),
    ]),
  }));
  it("one lane per phase IN RAIL ORDER — never re-sorted by the view", () => {
    expect(v.lanes.map((l) => l.phase)).toEqual(["bootstrap", "plan", "implement"]);
    expect(v.lanes[0].isBootstrap).toBe(true);
  });
  it("nodes carry the shipped facts verbatim", () => {
    expect(v.lanes[1].nodes[0]).toMatchObject({
      seq: 5, event_id: "ev-5", skill: "planning", status: "done", worker: "run-1",
    });
  });
  it("list fallback rows cover every node in seq order (dense/narrow face)", () => {
    expect(v.rows.map((r) => r.seq)).toEqual([1, 5, 9]);
  });
});

// ------------------------------------------------- sequence, never cause
describe("sequence without dependency — the anti-inference knife (§4.3)", () => {
  it("adjacent phases mint NO edge: dependenciesObserved is a constant false", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [inst()]), phase("implement", "done", [inst({ seq: 2, event_id: "ev-2" })])]),
    }));
    expect(v.dependenciesObserved).toBe(false);
    // and the ONLY edges the view can produce are rework markers from the
    // rework key — absent key == zero connectors drawn, order or not.
    expect(v.markers).toEqual([]);
  });
  it("order_notes WITHOUT the rework key mint no marker (one derivation)", () => {
    const v = buildWorkflowView(detail({
      steps: steps(
        [phase("review", "done", [inst({ seq: 1 })]), phase("finish", "done", [inst({ seq: 2, event_id: "ev-2" })])],
        [{ from_phase: "finish", to_phase: "review" }],
      ),
    }));
    expect(v.markers).toEqual([]);
    // the lane nodes still carry zero rework tally — nothing inferred.
    for (const l of v.lanes) for (const n of l.nodes) expect(n.reworkN).toBe(0);
  });
  it("input shuffle cannot reorder: nodes sort by the shipped seq only", () => {
    const a = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [
        inst({ seq: 7, event_id: "ev-7" }), inst({ seq: 3, event_id: "ev-3" }),
      ])]),
    }));
    expect(a.lanes[0].nodes.map((n) => n.seq)).toEqual([3, 7]);
  });
});

// -------------------------------------------------------- parallel proof
const stage = (over: Partial<RunStage> = {}): RunStage => ({
  name: "s", kind: "other", status: "done", started: T(0), ended: T(10),
  worker: null, ...over,
});

describe("parallel workers — only where intervals OVERLAP (§4.1)", () => {
  it("overlapping worker stage intervals form ONE stated parallel pair", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("implement", "running", [inst()])]),
      stages: [
        stage({ name: "main", started: T(0), ended: T(60) }),
        stage({ name: "w2", started: T(30), ended: T(90), worker: { session_id: "w2", model: null, goal: null, summary: null, tools: [], status: "running", tools_total: 0 } }),
      ],
    }));
    expect(v.workerLanes).toHaveLength(2);
    expect(v.parallelPairs).toEqual([{ a: "run-1", b: "w2" }]);
  });
  it("disjoint intervals state NO parallelism", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("implement", "done", [inst()])]),
      stages: [
        stage({ name: "main", started: T(0), ended: T(30) }),
        stage({ name: "w2", started: T(40), ended: T(90), worker: { session_id: "w2", model: null, goal: null, summary: null, tools: [], status: "done", tools_total: 0 } }),
      ],
    }));
    expect(v.parallelPairs).toEqual([]);
  });
  it("un-timed bars never overlap anything — absence is not concurrency", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("implement", "done", [inst()])]),
      stages: [
        stage({ name: "a", started: null, ended: null, worker: { session_id: "wa", model: null, goal: null, summary: null, tools: [], status: "done", tools_total: 0 } }),
        stage({ name: "b", started: null, ended: null, worker: { session_id: "wb", model: null, goal: null, summary: null, tools: [], status: "done", tools_total: 0 } }),
      ],
    }));
    expect(v.parallelPairs).toEqual([]);
    expect(v.workerLanes.every((l) => !l.timed)).toBe(true);
  });
});

// ------------------------------------------------------- rework markers
describe("retry/rework sequence — linkage grading rides the wire (§4.2)", () => {
  it("lane-2 markers attach to the phases they NAME — and only those", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [inst()]), phase("review", "done", [inst({ seq: 2, event_id: "ev-2" })])]),
      rework: { instances: [rw({
        id: "rw-a", signal: "phase_regression", linkage: "confirmed",
        target: { phases: { from: "review", to: "plan" } },
        attempts: [
          { seq: 2, event_id: "ev-2", detail: { phase: "review", skill: "x", marker: "superpowers:x", ordinal: 1, phase_status: "done" } },
          { seq: 1, event_id: "ev-1", detail: { phase: "plan", skill: "x", marker: "superpowers:x", ordinal: 1, phase_status: "done" } },
        ],
      })], summary: { instances: 1, by_signal: { phase_regression: 1, ledger_fix_round: 0, verification_retry: 0 }, confirmed_n: 1, inferred_n: 0 } },
    }));
    const m = v.markers[0];
    expect(m.phases.sort()).toEqual(["plan", "review"]);
    expect(m.linkage).toBe("confirmed");
    // the exact event carrier bumps the node tally, graded confirmed
    const planNode = v.lanes.find((l) => l.phase === "plan")!.nodes[0];
    expect(planNode.reworkN).toBe(1);
    expect(planNode.reworkLinkage).toBe("confirmed");
  });
  it("a named phase the rail does not have attaches nowhere (identified, never invented)", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [inst()])]),
      rework: { instances: [rw({ id: "rw-b", signal: "phase_regression", target: { phases: { from: "ghost", to: "plan" } } })],
                summary: { instances: 1, by_signal: { phase_regression: 1, ledger_fix_round: 0, verification_retry: 0 }, confirmed_n: 1, inferred_n: 0 } } ,
    }));
    expect(v.markers[0].phases).toEqual(["plan"]);
  });
  it("lane-3 attempts attach through the EVIDENCE-WINDOW law on their own stream", () => {
    // worker w2 has one marker at seq 10 (window 10..open); the attempt
    // at seq 12 lands inside it; the root-stream attempt lands nowhere.
    const v = buildWorkflowView(detail({
      steps: steps([phase("implement", "done", [
        inst({ seq: 10, event_id: "ev-10", worker_id: "w2" }),
      ])]),
      rework: { instances: [rw({
        id: "rw-c", signal: "verification_retry", linkage: "inferred",
        target: { check: "test", command: "pytest x" },
        attempts: [
          { seq: 11, event_id: "ev-11", worker_id: "run-1", outcome: "failed", detail: { check: "test", command: "pytest x", tool: "terminal" } },
          { seq: 12, event_id: "ev-12", worker_id: "w2", outcome: "passed", detail: { check: "test", command: "pytest x", tool: "terminal" } },
        ],
      })], summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 0, inferred_n: 1 } },
    }));
    expect(v.markers[0].phases).toEqual(["implement"]);
    expect(v.markers[0].linkage).toBe("inferred");
  });
  it("lane-1 ledger markers attach to NO lane — run-level face only", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("implement", "done", [inst()])]),
      rework: { instances: [rw({ id: "rw-d", signal: "ledger_fix_round", target: { task_n: 3 },
                                 attempts: [{ seq: 4, event_id: "ev-4", detail: { path: "docs/LEDGER.md", text_digest: "d", strength: "file-landed", round: 1, of: 5 } }] })],
                summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 1, verification_retry: 0 }, confirmed_n: 1, inferred_n: 0 } },
    }));
    expect(v.markers[0].phases).toEqual([]);
    expect(v.unattachedMarkerIds).toEqual(["rw-d"]);
  });
  it("U1 (P3-b): a verification_retry whose attempts land in NO lane window is laneless too", () => {
    // Both attempts ride stream w9, which never appears on the rail:
    // the window law says nothing — the marker must ride the run-level
    // set so the caption states it, never an invented attach.
    const v = buildWorkflowView(detail({
      steps: steps([phase("implement", "done", [inst({ seq: 10, event_id: "ev-10", worker_id: "w2" })])]),
      rework: { instances: [rw({
        id: "rw-e", signal: "verification_retry", linkage: "confirmed",
        target: { check: "test", command: "pytest u" },
        attempts: [
          { seq: 2, event_id: "ev-2", worker_id: "w9", outcome: "failed", detail: { check: "test", command: "pytest u", tool: "terminal" } },
          { seq: 3, event_id: "ev-3", worker_id: "w9", outcome: "passed", detail: { check: "test", command: "pytest u", tool: "terminal" } },
        ],
      })], summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 1, inferred_n: 0 } },
    }));
    expect(v.markers[0].phases).toEqual([]);
    expect(v.unattachedMarkerIds).toEqual(["rw-e"]);
    // no lane carries a marker chip for it either
    expect(v.markers[0]).toMatchObject({ signal: "verification_retry" });
  });
});

// ----------------------------------------------------------- task link
const task = (id: string, over: Partial<TaskNode> = {}): TaskNode => ({
  task_id: id, source_kind: "worker_spawned", run_id: "run-1", status: "done",
  evidence: [{ event_id: `te-${id}`, run_id: "run-1", seq: 6 } satisfies TaskEvidenceOccurrence],
  ...over,
});

describe("task nodes within the relevant stage — evidence-window law", () => {
  it("a task event inside a phase window links; outside/other-stream does not", () => {
    const v = buildWorkflowView(detail({
      steps: steps([
        phase("plan", "done", [inst({ seq: 5, event_id: "ev-5" })]),
        phase("implement", "done", [inst({ seq: 8, event_id: "ev-8" })]),
      ]),
      tasks: { items: [
        task("worker:a", { worker_id: "run-1", evidence: [{ event_id: "te-a", run_id: "run-1", seq: 6 }] }),   // in plan window 5..8
        task("worker:b", { worker_id: "run-1", evidence: [{ event_id: "te-b", run_id: "run-1", seq: 2 }] }),   // before every window
        task("worker:c", { worker_id: "w9", evidence: [{ event_id: "te-c", run_id: "run-1", seq: 6, worker_id: "w9" }] }), // other stream
      ], containment_edges: [] },
    }));
    expect(v.lanes.find((l) => l.phase === "plan")!.relatedTaskIds).toEqual(["worker:a"]);
    expect(v.lanes.find((l) => l.phase === "implement")!.relatedTaskIds).toEqual([]);
  });
  it("NO tasks key never breaks the view — the link list stays empty", () => {
    const v = buildWorkflowView(detail({ steps: steps([phase("plan", "done", [inst()])]) }));
    expect(v.lanes[0].relatedTaskIds).toEqual([]);
  });
});

// ---------------------------------------------------- five-state faces
describe("five-state encoding — shapes, never folds (§4.2/§5.3)", () => {
  it("phase folds map to their OWN glyphs", () => {
    expect(wfPhaseGlyph("done")).toBe("success");
    expect(wfPhaseGlyph("failed")).toBe("failure");
    expect(wfPhaseGlyph("running")).toBe("pending");
    expect(wfPhaseGlyph("unknown")).toBe("status-unconfirmed");
    expect(wfPhaseGlyph("unobserved")).toBe("not-observed");
  });
  it("interrupted and timed_out NEVER fold into failure", () => {
    expect(wfTaskGlyph("interrupted")).toBe("interrupted");
    expect(wfTaskGlyph("timed_out")).toBe("timed-out");
    expect(wfTaskGlyph("failed")).toBe("failure");
    expect(wfTaskGlyph("unknown")).toBe("not-observed");
  });
  it("an absent outcome field is not-observed, never success", () => {
    expect(wfOutcomeGlyph(undefined)).toBe("not-observed");
    expect(wfOutcomeGlyph("unanswered")).toBe("unanswered");
  });
});

// ------------------------------------------------------ missing timing
describe("missing timestamps — sequence placement is stated", () => {
  it("no clocks anywhere -> sequenceOnly, lanes say Timing", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [inst({ ts: null })]), phase("implement", "done", [inst({ ts: null, seq: 2, event_id: "ev-2" })])]),
      stages: [stage({ started: null, ended: null })],
    }));
    expect(v.sequenceOnly).toBe(true);
    expect(v.lanes.every((l) => !l.timingObserved)).toBe(true);
    expect(v.workerLanes[0].timed).toBe(false);
  });
  it("one clocked node clears sequenceOnly", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [inst({ ts: null }), inst({ ts: T(3), seq: 2, event_id: "ev-2" })])]),
    }));
    expect(v.sequenceOnly).toBe(false);
  });
});

// --------------------------------------------------- partial workflow
describe("partially observed workflow — gaps stay visible, never repaired", () => {
  it("zero-instance phases render an empty lane with their status word", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [inst()]), phase("review", "unobserved", []), phase("finish", "unknown", [])]),
    }));
    expect(v.lanes[1].nodes).toEqual([]);
    expect(v.lanes[1].status).toBe("unobserved");
    expect(v.lanes[2].status).toBe("unknown");
    expect(v.lanes[2].timingObserved).toBe(false);
  });
  it("meta rows keep OUT of the lane band, under their own caption list", () => {
    const v = buildWorkflowView(detail({
      steps: steps([phase("plan", "done", [inst()]), phase("meta", "done", [inst({ seq: 2, event_id: "ev-2", skill: "using-superpowers", marker: "superpowers:using-superpowers" })])]),
    }));
    expect(v.lanes.map((l) => l.phase)).toEqual(["plan"]);
    expect(v.meta.map((l) => l.phase)).toEqual(["meta"]);
  });
});

// ------------------------------------------------------------ placement
describe("seq placement math — bounded and deterministic", () => {
  it("endpoints pin at 0 and 100, ties center at 50", () => {
    expect(seqPct(3, 3, 9)).toBe(0);
    expect(seqPct(9, 3, 9)).toBe(100);
    expect(seqPct(6, 3, 9)).toBe(50);
    expect(seqPct(1, 5, 5)).toBe(50);
    expect(seqPct(1, null, null)).toBe(0);
  });
});
