// FailureFacets.test.ts — v0.0.8 T5 pins for the pure failure/bottleneck
// model (views/FailureFacets.tsx). Laws pinned: absent == NO panel (older
// server never gets a fake-empty section), exit-code keys sort NUMERICALLY,
// empty maps keep their honest empty lines (absent != 0), bottleneck nulls
// render as stated absence, hotspot rows are COUNTS with zero cause words,
// and every derived order is explicit (Review Focus: determinism).
import { describe, expect, it } from "vitest";
import { failureModel, fmtSpanMs } from "./FailureFacets";

describe("failureModel — honest absence", () => {
  it("both faces absent -> null: the view renders NO panel at all", () => {
    expect(failureModel(undefined, undefined)).toBeNull();
    expect(failureModel(null, null)).toBeNull();
  });
  it("facets present but empty -> rows arrays empty, maps honest, no 0-fills", () => {
    const m = failureModel({ exit_code_hist: {}, failed_verifications: 0, by_stage_kind: {} }, null)!;
    expect(m.exitCodes).toEqual([]);
    expect(m.stageKinds).toEqual([]);
    expect(m.failedVerifications).toBe(0); // a TRUE zero from the face
    expect(m.bottleneck).toBeNull();
  });
  it("failed_verifications absent -> null -> NOT_AVAILABLE at render", () => {
    const m = failureModel({} as never, null)!;
    expect(m.failedVerifications).toBeNull();
  });
});

describe("failureModel — distributions", () => {
  it("exit codes sort NUMERIC ascending, not lexicographic (10 after 2)", () => {
    const m = failureModel({
      exit_code_hist: { "10": 1, "2": 3, "0": 8, "1": 2 },
      failed_verifications: 2,
      by_stage_kind: {},
    }, null)!;
    expect(m.exitCodes.map((r) => r.key)).toEqual(["0", "1", "2", "10"]);
    expect(m.exitCodes.map((r) => r.count)).toEqual([8, 2, 3, 1]);
    expect(m.exitCodes[0].tone).toBe("success");
    expect(m.exitCodes[1].tone).toBe("error");
  });
  it("stage kinds sort by key (backend order never trusted)", () => {
    const m = failureModel({
      exit_code_hist: {}, failed_verifications: 0,
      by_stage_kind: { gate: 2, review: 1, plan_task: 4 },
    }, null)!;
    expect(m.stageKinds.map((r) => r.key)).toEqual(["gate", "plan_task", "review"]);
  });
});

describe("failureModel — bottleneck", () => {
  it("null slowest halves render as stated absence, never a fake name", () => {
    const m = failureModel(null, {
      slowest_stage_p50: null, slowest_tool: null, rework_hotspots: [],
    })!;
    expect(m.bottleneck!.slowestStage).toBeNull();
    expect(m.bottleneck!.slowestTool).toBeNull();
    expect(m.bottleneck!.hotspots).toEqual([]);
  });
  it("p50 texts ride the shared duration shape; hotspots keep payload order", () => {
    const m = failureModel(null, {
      slowest_stage_p50: { step_id: "requesting-code-review:3", p50_ms: 749668 },
      slowest_tool: { name: "delegate_task", p50_ms: 500 },
      rework_hotspots: [
        { from_phase: "finish", to_phase: "review", rework_n: 2 },
        { from_phase: "build", to_phase: "plan", rework_n: 1 },
      ],
    })!;
    expect(m.bottleneck!.slowestStage!.stepId).toBe("requesting-code-review:3");
    expect(m.bottleneck!.slowestStage!.p50Text).toBe("12min");
    expect(m.bottleneck!.slowestTool!.p50Text).toBe("1s");
    expect(m.bottleneck!.hotspots).toEqual([
      { from: "finish", to: "review", n: 2 },
      { from: "build", to: "plan", n: 1 },
    ]);
  });
  it("the hotspot vocabulary names NO cause (ruling 4A string law)", () => {
    const src = failureModel(null, {
      slowest_stage_p50: null, slowest_tool: null,
      rework_hotspots: [{ from_phase: "a", to_phase: "b", rework_n: 1 }],
    })!;
    const blob = JSON.stringify(src.bottleneck).toLowerCase();
    for (const banned of ["because", "due to", "caused", "blame", "reason"]) {
      expect(blob, `cause vocabulary leaked: ${banned}`).not.toContain(banned);
    }
  });
});

describe("fmtSpanMs — same display discipline as the duration card", () => {
  it("s / min / h bands", () => {
    expect(fmtSpanMs(500)).toBe("1s");
    expect(fmtSpanMs(89_900)).toBe("90s");
    expect(fmtSpanMs(90_000)).toBe("1.5min");
    expect(fmtSpanMs(3_600_000)).toBe("60min");
  });
});
