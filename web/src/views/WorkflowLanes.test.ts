// WorkflowLanes.test.ts — v0.0.9 W1 rendered pins for the lanes face
// (instruction §4.2/§4.3). The law this file exists to hold: the
// renderer draws ONLY what the shipped projections say — a lane per
// rail phase, a node per marker observation, sequence lines, and a
// DEPENDENCY connector that can never appear. The anti-inference
// knife: two adjacent phases in ANY order, with or without rework keys,
// produce lanes with NO edge beyond sequence — the drawing code has no
// path from event order to a dependency.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import WorkflowLanes from "./WorkflowLanes";
import SuperpowersWorkflow from "./SuperpowersWorkflow";
import type {
  DataSourceEntry, ReworkAttempt, RunDetail, StepInstance, StepPhase,
  WorkflowSteps,
} from "../api";

const T = (s: number) => `2026-12-06T00:0${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}+00:00`;

const ds: DataSourceEntry = {
  name: "test", endpoint: "http://example.test", connection_type: "http",
  auth: null, status: "online", last_checked: null,
};

const at = (over: Partial<ReworkAttempt> = {}): ReworkAttempt => ({
  seq: 1, event_id: "bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb", ...over,
});

const inst = (over: Partial<StepInstance> = {}): StepInstance => ({
  marker: "superpowers:x", skill: "x", event_id: "ev-1", seq: 1,
  ts: T(10), worker_id: "run-1", ordinal: 1, ...over,
});

const phase = (p: string, status: StepPhase["status"], instances: StepInstance[]): StepPhase =>
  ({ phase: p, status, span: null, instances });

const steps = (phases: StepPhase[], order_notes: WorkflowSteps["order_notes"] = []): WorkflowSteps =>
  ({ phases, order_notes });

const detail = (over: Partial<RunDetail>): RunDetail => ({
  run_id: "run-1", title: "R", started: T(0), methodology: "superpowers",
  recognition: "recognized", stages: [], steps: steps([
    phase("plan", "done", [inst()]),
    phase("implement", "running", [inst({ seq: 4, event_id: "ev-4", skill: "executing", marker: "superpowers:executing", worker_id: "w-impl", ts: T(40) })]),
  ]),
  ...over,
});

const render = (d: RunDetail) =>
  renderToStaticMarkup(createElement(WorkflowLanes, { detail: d, selectedPhase: null, onSelect: () => undefined }));

// ------------------------------------------------------------- rail arms
describe("the rail gate — no flow is ever fabricated", () => {
  it("no steps key -> the lanes face renders NOTHING", () => {
    const d = detail({});
    delete d.steps;
    expect(render(d)).toBe("");
  });
  it("ambiguous recognition -> nothing (the borrowed-methodology law)", () => {
    expect(render(detail({ recognition: "ambiguous" }))).toBe("");
  });
});

// ---------------------------------------------------------- lanes face
describe("stage lanes over sequence (§4.2)", () => {
  const html = render(detail({}));
  it("one row per phase lane, rail order", () => {
    expect(html).toContain("wf-lane-plan");
    expect(html).toContain("wf-lane-implement");
    expect(html.indexOf("wf-lane-plan")).toBeLessThan(html.indexOf("wf-lane-implement"));
  });
  it("sequence grammar: the plain line + the honest caption, never a dependency arrow", () => {
    expect(html).toContain("wf-seq-line");
    expect(html).toContain("Sequence continuation — order only");
    expect(html).toContain("Dependencies: Not observed");
    expect(html).toContain("the event model records no explicit dependency");
  });
  it("the standing no-blame note rides the section", () => {
    expect(html).toContain("Observed repetition; cause not inferred.");
  });
  it("nodes are buttons with the seq/worker identity in the title (a11y + provenance)", () => {
    expect(html).toContain("aria-pressed");
    expect(html).toContain("worker w-impl");
    expect(html).toContain("seq 4");
  });
  it("worker attribution renders as labeled chips", () => {
    expect(html).toContain("wf-wchip");
  });
});

// ----------------------------------------------------------- rework law
describe("rework markers — attach from facts, never from adjacency", () => {
  const regression = {
    instances: [{
      id: "rw-57c984889f2b",
      signal: "phase_regression" as const, linkage: "confirmed" as const,
      target: { phases: { from: "implement", to: "plan" } },
      attempt_count: 3, first_seq: 1, last_seq: 4,
      attempts: [
        at({ seq: 2, event_id: "ev-2", worker_id: "run-1", detail: { phase: "plan", skill: "brainstorm", marker: "superpowers:brainstorm", ordinal: 1, phase_status: "done" } }),
        at({ seq: 4, event_id: "ev-4", worker_id: "w-impl", detail: { phase: "implement", skill: "executing", marker: "superpowers:executing", ordinal: 1, phase_status: "running" } }),
      ],
      evidence: [{ event_id: "ev-4", seq: 4 }],
    }],
    summary: { instances: 1, by_signal: { phase_regression: 1, ledger_fix_round: 0, verification_retry: 0 }, confirmed_n: 1, inferred_n: 0 },
  };
  it("order_notes ALONE draw no marker (the old face keeps its arc; the lanes read the rework key)", () => {
    const html = render(detail({ steps: steps([phase("plan", "done", [inst()]), phase("implement", "done", [inst({ seq: 4, event_id: "ev-4" })])], [{ from_phase: "implement", to_phase: "plan" }]) }));
    expect(html).not.toContain("wf-marker-rw");
  });
  it("a phase_regression marker renders on BOTH named lanes, graded", () => {
    const html = render(detail({ rework: regression }));
    expect(html).toContain("wf-marker-rw-57c984889f2b");
    expect((html.match(/Phase regression ×3 — linkage confirmed/g) ?? []).length).toBe(2);
  });
  it("an inferred chain says so in words and muted grammar, never hides", () => {
    const html = render(detail({
      rework: {
        ...regression,
        instances: [{ ...regression.instances[0], id: "rw-inf0000001", linkage: "inferred" as const }],
        summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 0, inferred_n: 1 },
      },
    }));
    expect(html).toContain("wf-marker-rw-inf0000001");
    expect(html).toContain("wf-marker-inferred");
    expect(html).toContain("wf-node-inferred");
    expect(html).toContain("linkage inferred");
  });
  it("a verification_retry attaches through attempt carriers landing in a window", () => {
    const html = render(detail({
      rework: {
        instances: [{
          id: "rw-vr00000001", signal: "verification_retry" as const, linkage: "confirmed" as const,
          target: { check: "test" as const, command: "pytest -q" },
          attempt_count: 2, first_seq: 1, last_seq: 4,
          attempts: [at({ seq: 4, event_id: "ev-4", worker_id: "w-impl", detail: { check: "test", command: "pytest -q" } })],
          evidence: [{ event_id: "ev-4", seq: 4 }],
        }],
        summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 1, inferred_n: 0 },
      },
    }));
    // seq 4 OPENS the implement window on stream w-impl (the window
    // law's start is inclusive) — the marker lands there, proving
    // carrier-window attachment.
    expect(html).toContain("wf-marker-rw-vr00000001");
  });
  it("a ledger_fix_round attaches to NO lane and says where it lives", () => {
    const html = render(detail({
      rework: {
        instances: [{
          id: "rw-lf00000001", signal: "ledger_fix_round" as const, linkage: "confirmed" as const,
          target: { task_n: 3 },
          attempt_count: 2, first_seq: 1, last_seq: 4,
          attempts: [at({ seq: 2, event_id: "ev-2", detail: { path: "docs/LEDGER.md", text_digest: "ab12", strength: "file-landed", round: 1, of: 3 } })],
          evidence: [{ event_id: "ev-2", seq: 2 }],
        }],
        summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 1, verification_retry: 0 }, confirmed_n: 1, inferred_n: 0 },
      },
    }));
    expect(html).not.toContain("wf-marker-rw-lf00000001");
    expect(html).toContain("wf-marker-runlevel");
    expect(html).toContain("attach to task identity, not to a phase lane");
  });
});

// ------------------------------------------------- dense fallback face
describe("dense/narrow fallback list (§4.2) — the same view.rows", () => {
  const html = render(detail({}));
  it("the list face ships in the DOM beside the lane band", () => {
    expect(html).toContain("wf-list");
    expect(html).toContain("Workflow observations by sequence");
    expect(html).toContain("seq 1");
    expect(html).toContain("seq 4");
  });
  it("list rows are buttons into the same drawer — selection is one face", () => {
    expect(html).toContain("wf-list-btn");
    expect((html.match(/aria-pressed/g) ?? []).length).toBeGreaterThanOrEqual(4);
  });
  it("a rework-hit carrier says so in the list too — never marker-free", () => {
    const withRw = render(detail({
      rework: {
        instances: [{
          id: "rw-nl00000001", signal: "phase_regression" as const, linkage: "confirmed" as const,
          target: { phases: { from: "implement", to: "plan" } },
          attempt_count: 2, first_seq: 1, last_seq: 4,
          attempts: [at({ seq: 4, event_id: "ev-4", worker_id: "w-impl", detail: { phase: "implement", skill: "executing", marker: "superpowers:executing", ordinal: 1, phase_status: "running" } })],
          evidence: [{ event_id: "ev-4", seq: 4 }],
        }],
        summary: { instances: 1, by_signal: { phase_regression: 1, ledger_fix_round: 0, verification_retry: 0 }, confirmed_n: 1, inferred_n: 0 },
      },
    }));
    expect(withRw).toContain("wf-list-rework");
  });
});

// ------------------------------------------------------ partial / empty
describe("partial and empty faces (§4.2 empty/partial)", () => {
  it("an unobserved phase keeps its lane with the Not observed word — neutral", () => {
    const html = render(detail({ steps: steps([phase("plan", "done", [inst()]), phase("review", "unobserved", [])]) }));
    expect(html).toContain("wf-lane-empty-review");
    expect(html).toContain("No marker observations on this lane");
    expect(html).toContain("Not observed");
  });
  it("no timestamps -> the sequence-only sentence", () => {
    const html = render(detail({ steps: steps([phase("plan", "done", [inst({ ts: null })])]) }));
    expect(html).toContain("placed by sequence order, not elapsed time");
  });
  it("worker bars without clocks say Timing not provided — never fake intervals", () => {
    const html = render(detail({
      stages: [{ name: "main", kind: "other", status: "done", started: null, ended: null, worker: null }],
    }));
    expect(html).toContain("placed by sequence order");
  });
});

// -------------------------------------------------- rail integration
// FOLD re-pin comment (owner ruling 2026-12-09:「Legacy 抽屜維持預設收起」):
// the rail body is collapsed-by-default behind the Legacy disclosure and
// rides `hidden`, mounted, while folded. The assertions below are DOM
// MEMBERSHIP claims against the rendered document (contain / byte order),
// never paint/visibility claims — they hold expanded AND collapsed.
describe("rail + lanes coexist (§4.1 one model)", () => {
  it("the workflow section carries the rail AND mounts the lanes face below it", () => {
    const html = renderToStaticMarkup(createElement(SuperpowersWorkflow, { ds, detail: detail({}) }));
    expect(html).toContain('data-testid="sp-rail"');
    expect(html).toContain('data-testid="wf-lanes"');
    expect(html.indexOf('data-testid="sp-rail"')).toBeLessThan(html.indexOf('data-testid="wf-lanes"'));
  });
  it("the rail stays untouched: node markup keeps its own testid family", () => {
    const html = renderToStaticMarkup(createElement(SuperpowersWorkflow, { ds, detail: detail({}) }));
    expect(html).toContain('data-testid="sp-rail"');
    expect(html).toContain("sp-node");
  });
});

// ------------------------------------------------- U1 refinement pins
// v0.0.9 U1 (closing W1 review P3-b/c/d): the honest captions and the
// dense fan. These are RENDERED pins — the laws live in workflowView,
// the face must say them in the exact shipped words.
describe("U1 P3-b — laneless markers are stated by WHY they are laneless", () => {
  it("a windowless verification_retry gets the laneless sentence, not the ledger one", () => {
    const html = render(detail({
      steps: steps([phase("implement", "done", [inst({ seq: 10, event_id: "ev-10", worker_id: "w-impl" })])]),
      rework: {
        instances: [{
          id: "rw-wn0000001", signal: "verification_retry" as const, linkage: "confirmed" as const,
          target: { check: "test" as const, command: "pytest -q" },
          attempt_count: 2, first_seq: 2, last_seq: 3,
          attempts: [at({ seq: 2, event_id: "ev-2", worker_id: "w-ghost" }), at({ seq: 3, event_id: "ev-3", worker_id: "w-ghost" })],
          evidence: [{ event_id: "ev-3", seq: 3 }],
        }],
        summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 1, inferred_n: 0 },
      },
    }));
    // attaches to no lane chip, yet the face states it (P3-b was: invisible)
    expect(html).not.toContain("wf-marker-rw-wn0000001");
    expect(html).toContain("wf-marker-laneless");
    expect(html).toContain("1 rework instance does not land on a phase lane from their recorded facts — listed in the Rework section below.");
    // the ledger sentence is NOT borrowed for it
    expect(html).not.toContain("wf-marker-runlevel");
  });
  it("ledger and laneless markers state in TWO truthful sentences when both ship", () => {
    const html = render(detail({
      rework: {
        instances: [
          {
            id: "rw-lf00000002", signal: "ledger_fix_round" as const, linkage: "confirmed" as const,
            target: { task_n: 3 },
            attempt_count: 2, first_seq: 1, last_seq: 4,
            attempts: [at({ seq: 2, event_id: "ev-2" })],
            evidence: [{ event_id: "ev-2", seq: 2 }],
          },
          {
            id: "rw-wn0000002", signal: "verification_retry" as const, linkage: "inferred" as const,
            target: { check: "test" as const, command: "pytest -q" },
            attempt_count: 2, first_seq: 20, last_seq: 21,
            attempts: [at({ seq: 20, event_id: "ev-20", worker_id: "w-ghost" }), at({ seq: 21, event_id: "ev-21", worker_id: "w-ghost" })],
            evidence: [{ event_id: "ev-21", seq: 21 }],
          },
        ],
        summary: { instances: 2, by_signal: { phase_regression: 0, ledger_fix_round: 1, verification_retry: 1 }, confirmed_n: 1, inferred_n: 1 },
      },
    }));
    expect(html).toContain("wf-marker-runlevel");
    expect(html).toContain("1 rework instance attach to task identity, not to a phase lane");
    expect(html).toContain("wf-marker-laneless");
    expect(html).toContain("1 rework instance does not land on a phase lane from their recorded facts");
  });
});

describe("U1 P3-c — root-stream overlap never reads as parallel workers", () => {
  const wStage = (name: string, sid: string, a: number, b: number) => ({
    name, kind: "other" as const, status: "done" as const,
    started: T(a), ended: T(b),
    worker: { session_id: sid, model: null, goal: null, summary: null, tools: [], status: "done" as const, tools_total: 0 },
  });
  it("run-vs-worker overlap states the interval fact only; worker-vs-worker keeps the parallel sentence", () => {
    const html = render(detail({
      stages: [
        { name: "main", kind: "other", status: "done", started: T(0), ended: T(60), worker: null },
        wStage("w2", "w2", 30, 90),
        wStage("w3", "w3", 40, 110),
      ],
    }));
    // run-1 pairs with BOTH workers → stated as overlap, not parallel
    expect((html.match(/wf-overlap-run-note/g) ?? []).length).toBe(2);
    expect(html).toContain("Recorded intervals overlap between the run stream and w2");
    expect(html).toContain("stated as interval overlap, not as parallel workers");
    // w2 vs w3 are peers → the parallel sentence stays theirs
    expect(html).toContain("wf-parallel-note");
    expect(html).toContain("Parallel work observed: w2 and w3 — their recorded intervals overlap.");
    // the run id never rides the parallel sentence
    expect(html).not.toMatch(/Parallel work observed: run-1/);
    expect(html).not.toMatch(/Parallel work observed: .* and run-1/);
  });
});

describe("U1 P3-d — clamped dense nodes keep separate hit targets", () => {
  // seq 1 and 2 both clamp to left 17% (pct 0 and 11): the rear node
  // must NOT sit inside the front node's box.
  const dense = render(detail({
    steps: steps([phase("plan", "done", [
      inst({ seq: 1, event_id: "ev-1" }),
      inst({ seq: 2, event_id: "ev-2" }),
      inst({ seq: 10, event_id: "ev-10" }),
    ])]),
  }));
  it("equal-edge siblings fan vertically in seq order, the lone node keeps its seat", () => {
    expect(dense).toContain("top:calc(50% - 23px)");
    expect(dense).toContain("top:calc(50% + 23px)");
    // the seq-10 node sits alone at its edge — no top override
    expect(dense).toContain('left:83%"');
    expect((dense.match(/wf-node-slot/g) ?? []).length).toBe(3);
  });
  it("the track grows to hold the fan and the clamped lefts stay truthful", () => {
    // U1 fix round (P3-2): the height rides a CLASS + custom property so
    // the stacked-mobile CSS override can win — never an inline min-height.
    expect(dense).toContain("wf-lane-track-fan");
    expect(dense).toContain("--wf-fan-rows:2");
    expect(dense).not.toContain("min-height:92px");
    // two siblings still read left 17 — placement untouched, only the stack fans
    expect((dense.match(/left:17%(?:;|")/g) ?? []).length).toBe(2);
  });
  it("a non-dense lane draws NO fan (zero style churn for readable rows)", () => {
    const plain = render(detail({}));
    expect(plain).not.toContain("top:calc");
    expect(plain).not.toContain("wf-lane-track-fan");
    expect(plain).not.toContain("--wf-fan-rows");
  });
});

describe("U1 fix round P2-1 — the fan buckets on PROXIMITY, not exact edge equality", () => {
  // The demo-42-r01 shape: four NEAR-edge siblings (22/30/32/35 — deltas
  // 8/2/3, none EXACTLY equal) in one lane. v0.0.9-U1 fanned only bit-equal
  // clamped edges and these 18-collision-pair boxes shipped; the law is now
  // one chip footprint (NODE_FAN_NEAR_PCT = 34% = the .wf-node-slot
  // max-width cap), so a near-edge cluster fans on separate rows.
  const near = render(detail({
    steps: steps([phase("plan", "done", [
      inst({ seq: 10, event_id: "ev-10" }),
      inst({ seq: 13, event_id: "ev-13" }),
      inst({ seq: 14, event_id: "ev-14" }),
      inst({ seq: 15, event_id: "ev-15" }),
      // a far node (delta >= 34 to every cluster member) shares row 0
      inst({ seq: 30, event_id: "ev-30" }),
    ])]),
  }));
  it("near-edge siblings with UNEQUAL lefts still fan apart vertically", () => {
    // one proximity cluster, 4 first-fit rows, seq-ordered and centred:
    // dy = -69/-23/+23/+69 — every row appears in the shipped markup.
    expect(near).toContain("top:calc(50% - 69px)");
    expect(near).toContain("top:calc(50% - 23px)");
    expect(near).toContain("top:calc(50% + 23px)");
    expect(near).toContain("top:calc(50% + 69px)");
  });
  it("no two nodes sharing a row sit within one chip footprint of each other", () => {
    // The collision-free law per PAIR: separated on at least one axis —
    // >= 34% on the sequence axis (the slot max-width cap, so the boxes
    // cannot touch at ANY width) or >= 46px on the vertical (row step).
    const slots = [...near.matchAll(/class="wf-node-slot" style="left:(\d+)%(?:;top:calc\(50% ([+-]) (\d+)px\))?"/g)]
      .map((m) => ({ left: Number(m[1]), dy: m[2] ? Number(m[3]) * (m[2] === "-" ? -1 : 1) : 0 }));
    expect(slots.length).toBe(5);
    for (let i = 0; i < slots.length; i++)
      for (let j = i + 1; j < slots.length; j++)
        expect(
          Math.abs(slots[i].left - slots[j].left) >= 34
          || Math.abs(slots[i].dy - slots[j].dy) >= 46,
        ).toBe(true);
  });
  it("a node a full footprint clear of the cluster keeps its seat — no fan rows invented", () => {
    // seq 30 sits left 83 (clamped), delta 58 to the cluster head: its own
    // singleton cluster, dy 0, at the vertical centre like every readable row.
    const slots = [...near.matchAll(/class="wf-node-slot" style="left:(\d+)%(?:;top:calc\(50% ([+-]) (\d+)px\))?"/g)]
      .map((m) => ({ left: Number(m[1]), dy: m[2] ? Number(m[3]) * (m[2] === "-" ? -1 : 1) : 0 }));
    const far = slots.find((s) => s.left === 83)!;
    expect(far.dy).toBe(0); // no top override — the plain seat
    expect(near).toContain("wf-lane-track-fan");
    expect(near).toContain("--wf-fan-rows:4");
  });
});
