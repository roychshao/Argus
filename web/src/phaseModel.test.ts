// phaseModel.test.ts — the OBSERVATION-face derivation pins. The
// workflow zone's phases input rides the wire's TASKS projection:
// only stage_marker items (whose title IS the stage_name the source
// stated — tasks.py) may join the declared node ids; worker_spawned
// titles are goal prose and NEVER join. The status fold mirrors the
// backend's run-status fold law (STATUS_MAP): interrupted/timed_out
// fold to failed FOR DISPLAY on the phase face (whose vocabulary is
// closed at five values); unknown stays unknown — iron law 1: never
// defaulted to done.
import { describe, expect, it } from "vitest";
import { observedPhases } from "./phaseModel";
import type { TaskProjection, TaskStatus } from "./api";

let seq = 0;
const marker = (title?: string, status: TaskStatus = "done",
                 worker_id?: string) => ({
  task_id: `marker:m${++seq}`, source_kind:
    "stage_marker" as const, run_id: "r1",
  ...(worker_id ? { worker_id } : {}),
  ...(title !== undefined ? { title } : {}),
  status, evidence: [],
});

const spawn = (title: string, status: TaskStatus = "done") => ({
  task_id: "worker:w1", source_kind: "worker_spawned" as const,
  run_id: "r1", title, status, evidence: [],
});

const proj = (items: TaskProjection["items"]): TaskProjection =>
  ({ items, containment_edges: [] });

describe("observedPhases — the tasks-face derivation (pure)", () => {
  it("an absent face derives NOTHING (never a derived stand-in)", () => {
    expect(observedPhases(null)).toEqual([]);
    expect(observedPhases(undefined)).toEqual([]);
    expect(observedPhases(proj([]))).toEqual([]);
  });

  it("only stage_marker items join — a spawn title is goal prose", () => {
    const out = observedPhases(proj([
      spawn("run the subtask through the whole delivery pipeline"),
      marker("design", "done", "w1"),
    ]));
    expect(out).toEqual([{ phase: "design", status: "done" }]);
  });

  it("a marker without a stated name cannot join (skipped, honest)", () => {
    const out = observedPhases(proj([marker(undefined, "done")]));
    expect(out).toEqual([]);
  });

  it("the status fold mirrors the backend display fold law", () => {
    const cases: [TaskStatus, "done" | "failed" | "running"
      | "unknown"][] = [
      ["done", "done"], ["failed", "failed"], ["running", "running"],
      ["interrupted", "failed"], ["timed_out", "failed"],
      ["unknown", "unknown"],
    ];
    for (const [src, want] of cases) {
      expect(observedPhases(proj([marker("design", src)])))
        .toEqual([{ phase: "design", status: want }]);
    }
  });

  it("an off-vocabulary runtime status -> unknown, never done "
     + "(iron law 1 at the type boundary)", () => {
    const rogue = marker("design", "weird" as TaskStatus);
    expect(observedPhases(proj([rogue])))
      .toEqual([{ phase: "design", status: "unknown" }]);
  });

  it("wire order is preserved (the projector owns first-wins dedupe)", () => {
    const out = observedPhases(proj([
      marker("design", "done"),
      marker("implement", "running"),
      marker("design", "failed"),   // a second statement rides too
    ]));
    expect(out.map((p) => p.phase))
      .toEqual(["design", "implement", "design"]);
  });
});
