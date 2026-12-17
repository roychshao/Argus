// uiProjector.test.ts — v0.0.10.3 K5 (§4b) pure-projector legs (TDD).
// The projector is the UI's SINGLE generated face: given the profile's
// declared workflow graph + view_hints + the observation face, the
// ui_plan is generated from data. Pins:
//  * STRUCTURAL no-name law (source grep): the module contains NO
//    methodology/superpowers token — a name-keyed branch cannot even
//    be expressed there (the structural enforcement of the 12/11-12
//    ruling; discipline alone would not survive a refactor);
//  * purity + determinism: same input -> deep-equal plan, no I/O;
//  * carrier pick: declared layout verbatim, else the observation-face
//    default "rail" — pass-through + default, NO validation table
//    (the register door owns the closed vocabulary, SINGLE SOURCE);
//  * §2:84 slot law face: undeclared slots land in `unspecified`
//    (the carriers render the Unspecified chip); declared slots never;
//  * the observation join is a data equality on the id space (never
//    an inference); recovery = EXACT (from,to) pair match only;
//  * reservedGroups: wire-declared list wins; the steps.py runtime
//    mirror is the documented fallback, never the source.
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import { project, type ProjectorInput, type UiPlan } from "./uiProjector";
import { BOOTSTRAP_GROUP, META_GROUP } from "./wfTerms";
import type { StepPhase, WorkflowGraph } from "./api";

const src = fs.readFileSync(new URL("./uiProjector.ts", import.meta.url), "utf8");

const phase = (name: string, status: StepPhase["status"]): StepPhase =>
  ({ phase: name, status });

const graph = (over: Partial<WorkflowGraph> = {}): WorkflowGraph => ({
  nodes: [
    { id: "plan", label: "Plan", kind: "task", requiredness: "required" },
    { id: "implement", kind: "task" },
  ],
  edges: [
    { from: "plan", to: "implement", kind: "order" },
  ],
  ...over,
});

describe("K5 §4b — the projector is STRUCTURALLY name-free", () => {
  it("the module contains no methodology token at all (no name branch exists)", () => {
    // structural law: not "we never branch on names" — the WORDS are
    // absent, so a future edit cannot add `if methodology === ...`
    // without breaking this pin.
    expect(src.toLowerCase()).not.toContain("methodology");
    expect(src.toLowerCase()).not.toContain("superpowers");
  });
  it("the input type carries no run-identity field (identity plane phased out)", () => {
    // ProjectorInput's shape is pinned by construction here: the only
    // keys are the declared graph, the hint rows, and the observation
    // face — no id/methodology/run field exists to branch on.
    const input: ProjectorInput = {
      graph: graph(),
      viewHints: [{ layout: "dag" }],
      phases: [phase("plan", "done")],
      orderNotes: [],
      reservedGroups: ["alpha"],
    };
    const keys = Object.keys(input).sort();
    expect(keys).toEqual(["graph", "orderNotes", "phases", "reservedGroups", "viewHints"]);
  });
});

describe("K5 §4b — purity + determinism", () => {
  it("same input -> deep-equal plan (no clocks, no randomness, stable order)", () => {
    const input: ProjectorInput = {
      graph: graph(),
      viewHints: [{ layout: "dag", lane_by: "worker", tone: "ok-first", emphasize: ["plan"] }],
      phases: [phase("plan", "done"), phase("implement", "running")],
      orderNotes: [{ from_phase: "plan", to_phase: "implement" }],
      reservedGroups: ["bootstrap", "meta"],
    };
    const a = project(input);
    const b = project(input);
    expect(JSON.stringify(a)).toBe(JSON.stringify(b));
    expect(a).toEqual(b);
  });
});

describe("K5 §4b — carrier pick (pass-through + default, no validation)", () => {
  it("no view_hints -> the NATURAL carrier: a declared graph WITH edges is a dag (dependencies need a graph face)", () => {
    // Roy 12/12: the carrier pick's default is the NATURAL carrier —
    // a graph carrying edges IS a dependency structure, so the dag
    // carrier renders it (the rail cannot show dependencies).
    const plan = project({ graph: graph(), phases: [phase("plan", "done")] });
    expect(plan.carrier).toBe("dag");
    expect(plan.layout).toBeNull();
  });
  it("no view_hints + a graph WITHOUT edges -> the rail (no dependency structure to draw)", () => {
    const plan = project({
      graph: graph({ edges: [] }), phases: [phase("plan", "done")],
    });
    expect(plan.carrier).toBe("rail");
    expect(plan.layout).toBeNull();
  });
  it("declared layout rides VERBATIM (dag / strip)", () => {
    expect(project({ viewHints: [{ layout: "dag" }] }).carrier).toBe("dag");
    expect(project({ viewHints: [{ layout: "strip" }] }).carrier).toBe("strip");
  });
  it("an off-vocabulary value passes through unguessed — the DOOR reds it first", () => {
    // the projector re-types NO vocabulary (SINGLE SOURCE: the closed
    // domains live in argus/profiles/domains.py and the register
    // door validates); a value the door rejected can never ride the
    // wire — if one ever arrives, it falls through to the renderer's
    // safe arm instead of being corrected here.
    const plan = project({ viewHints: [{ layout: "grid" }] });
    expect(plan.carrier).toBe("grid");
  });
});

describe("K5 §4a/§2:84 — hint slots: declared values + the Unspecified face", () => {
  it("nothing declared -> every slot is unspecified (the §2:84 chip law)", () => {
    const plan = project({});
    expect(plan.unspecified).toEqual(["lane_by", "layout", "tone", "emphasize"]); // §4a roster order
    expect(plan.layout).toBeNull();
    expect(plan.laneBy).toBeNull();
    expect(plan.tone).toBeNull();
    expect(plan.emphasize).toEqual([]);
  });
  it("declared slots never land in unspecified (last-declared-wins merge)", () => {
    const plan = project({
      viewHints: [
        { layout: "rail", lane_by: "worker", tone: "ok-first" },
        { layout: "dag", tone: "risk-first" },
      ],
    });
    expect(plan.layout).toBe("dag");
    expect(plan.laneBy).toBe("worker");
    expect(plan.tone).toBe("risk-first");
    expect(plan.unspecified).toEqual(["emphasize"]);
  });
  it("emphasize: declaration order, deduped", () => {
    const plan = project({
      viewHints: [{ emphasize: ["implement", "plan", "implement"] }],
    });
    expect(plan.emphasize).toEqual(["implement", "plan"]);
    // the slot order IS the §4a roster order (lane_by, layout, tone,
    // emphasize) — HINT_SLOTS single-sources it
    expect(plan.unspecified).toEqual(["lane_by", "layout", "tone"]);
  });
});

describe("K5 §4b — nodes: declared graph first, observation joined by data", () => {
  it("declared nodes render in declaration order; the status join is an id equality", () => {
    const plan = project({
      graph: graph(),
      phases: [phase("plan", "done")],
    });
    expect(plan.nodes.map((n) => n.id)).toEqual(["plan", "implement"]);
    expect(plan.nodes[0]).toMatchObject({ declared: true, status: "done" });
    // declared but unobserved -> null status (the observation face's
    // absence — renders `No progress reported`, never the declaration word)
    expect(plan.nodes[1].status).toBeNull();
  });
  it("observed-only phases trail (emphasized false by construction — L1 pins pointers to declared ids)", () => {
    const plan = project({
      graph: graph({ nodes: [{ id: "plan", kind: "task" }] }),
      phases: [phase("plan", "done"), phase("extra-observed", "failed")],
      viewHints: [{ emphasize: ["extra-observed"] }],
    });
    const extra = plan.nodes.find((n) => n.id === "extra-observed")!;
    expect(extra.declared).toBe(false);
    expect(extra.status).toBe("failed");
    expect(extra.emphasized).toBe(false);
  });
});

describe("K5 §4d — edges: recovery is an EXACT pair join, never inferred", () => {
  it("an edge claims traversal ONLY on an exact (from,to) order-note match", () => {
    const plan = project({
      graph: graph(),
      orderNotes: [{ from_phase: "plan", to_phase: "implement" }],
    });
    expect(plan.edges[0]).toMatchObject({ from: "plan", to: "implement", recovery: true });
  });
  it("a reversed note does NOT dress the edge as walked (no direction guessing)", () => {
    const plan = project({
      graph: graph(),
      orderNotes: [{ from_phase: "implement", to_phase: "plan" }],
    });
    expect(plan.edges[0].recovery).toBe(false);
  });
});

describe("K5 §4b — progress facts + reserved groups", () => {
  it("progress rides the observation face; nothing observed -> null (never 0/0)", () => {
    expect(project({}).progress).toBeNull();
    const plan = project({
      phases: [phase("a", "done"), phase("b", "done"), phase("c", "failed")],
    });
    expect(plan.progress).toEqual({ done: 2, total: 3 });
  });
  it("a DECLARED graph counts the DECLARED total (how far it has come = X-of-Y steps)", () => {
    // Roy 12/12: with a declared workflow the progress reads against
    // the declared steps (the workflow's actual size), not the observed
    // count — a run that stated 1 of 3 steps reads 0/3, not 0/1.
    const plan = project({
      graph: {
        nodes: [{ id: "a" }, { id: "b" }, { id: "c" }],
        edges: [],
      },
      phases: [phase("a", "done")],
    });
    expect(plan.progress).toEqual({ done: 1, total: 3 });
  });
  it("reservedGroups: the wire-declared list wins; the mirror is the fallback", () => {
    expect(project({ reservedGroups: ["alpha", "beta"] }).reservedGroups)
      .toEqual(["alpha", "beta"]);
    expect(project({}).reservedGroups).toEqual([BOOTSTRAP_GROUP, META_GROUP]);
    expect(project({ reservedGroups: [] }).reservedGroups)
      .toEqual([BOOTSTRAP_GROUP, META_GROUP]);
  });
});

describe("Task 8 (R2) — progress counts `observed` toward the lit nodes", () => {
  // The run-level wire face (Task 5) emits ONLY {observed, unobserved}
  // — `done` does not appear at the run level (Q4 single source), so
  // these pins assert OBSERVED is counted; the tasks-derived WORKER
  // inner face keeps its own projection (done statuses ride THAT
  // face — the existing pins above cover it).
  it("observed lights the count: {observed, observed, unobserved} -> 2/3", () => {
    const plan = project({
      phases: [phase("a", "observed"), phase("b", "observed"),
               phase("c", "unobserved")],
    });
    expect(plan.progress).toEqual({ done: 2, total: 3 });
  });
  it("the DECLARED branch counts observed the same way (X-of-Y lit)", () => {
    const plan = project({
      graph: { nodes: [{ id: "a" }, { id: "b" }, { id: "c" }], edges: [] },
      phases: [phase("a", "observed")],
    });
    expect(plan.progress).toEqual({ done: 1, total: 3 });
  });
});

describe("K5 §4b — the plan is a plain data shape (JSON-native, tuple-law safe)", () => {
  it("the whole plan survives a JSON round-trip unchanged (§12: wire is JSON/list)", () => {
    const plan: UiPlan = project({
      graph: graph(),
      viewHints: [{ layout: "dag", emphasize: ["plan"] }],
      phases: [phase("plan", "done")],
      orderNotes: [{ from_phase: "plan", to_phase: "implement" }],
      reservedGroups: ["bootstrap", "meta"],
    });
    expect(JSON.parse(JSON.stringify(plan))).toEqual(plan);
  });
});

describe("v0.0.14 rework count — the plan carries the observed firing count (Roy's rule)", () => {
  // the rework condition = the DECLARED rollback out-edge; the count =
  // (observed plan_task markers at the edge's source stage) - 1 — the
  // observation face carries one StepPhase per stage_marker task (the
  // phaseModel 1:1 law), so counting phases per name IS counting
  // markers. No wire field carries the number; it is derived here.
  const reworkGraph: WorkflowGraph = {
    nodes: [
      { id: "implement", kind: "task" },
      { id: "verify", kind: "gate" },
    ],
    edges: [
      { from: "implement", to: "verify", kind: "sequential" },
      { from: "verify", to: "implement", kind: "rollback", on: "fail" },
    ],
  };
  const rb = (plan: UiPlan) =>
    plan.edges.find((e) => e.kind === "rollback")!;
  const v = (status: StepPhase["status"]): StepPhase =>
    phase("verify", status);

  it("verify x3 -> reworkCount 2 (markers - 1, the observation law)", () => {
    const plan = project({
      graph: reworkGraph,
      phases: [v("failed"), v("failed"), v("done")],
    });
    expect(rb(plan).reworkCount).toBe(2);
  });
  it("a single observation claims NOTHING (null — never a fake 0)", () => {
    const plan = project({ graph: reworkGraph, phases: [v("done")] });
    expect(rb(plan).reworkCount).toBeNull();
  });
  it("no observation -> null (absence is never 0)", () => {
    const plan = project({ graph: reworkGraph, phases: [] });
    expect(rb(plan).reworkCount).toBeNull();
  });
  it("forward edges never carry a count; retry edges do not either", () => {
    const plan = project({
      graph: reworkGraph,
      phases: [v("failed"), v("failed"), v("failed")],
    });
    expect(plan.edges.find((e) => e.kind === "sequential")!.reworkCount)
      .toBeNull();
    const retry = project({
      graph: {
        nodes: reworkGraph.nodes,
        edges: [{ from: "verify", to: "implement", kind: "retry" }],
      },
      phases: [v("failed"), v("failed"), v("failed")],
    });
    expect(retry.edges[0].reworkCount).toBeNull();
  });
  it("markers at OTHER stages never move the count", () => {
    const plan = project({
      graph: reworkGraph,
      phases: [phase("implement", "done"), phase("implement", "done"),
               phase("implement", "done"), v("failed")],
    });
    expect(rb(plan).reworkCount).toBeNull();   // verify x1 -> no claim
  });
});
