import { describe, expect, it } from "vitest";
import { progressFacts, stallSeconds, PROGRESS_UNAVAILABLE_TEXT } from "./progressModel";
import type { StepPhase } from "./api";

const ph = (phase: string, status: StepPhase["status"], opts: {
  workers?: string[]; start?: string | null; end?: string | null;
} = {}): StepPhase => ({
  phase, status,
  span: opts.start || opts.end
    ? { start: opts.start ?? null, end: opts.end ?? null }
    : null,
  instances: (opts.workers ?? (status === "unobserved" ? [] : ["main"])).map(
    (w, i) => ({
      marker: `${w}#m`, skill: phase, event_id: `e${i}`, seq: i,
      ts: (opts.end ?? opts.start) ?? null, worker_id: w, ordinal: 1,
    })),
});

describe("progressFacts (v0.0.10.3 progress strip)", () => {
  it("absent steps -> null (the strip never fabricates a phase list)", () => {
    expect(progressFacts(undefined)).toBeNull();
    expect(progressFacts(null)).toBeNull();
    expect(progressFacts([] as StepPhase[])).toBeNull();
  });

  it("counts done/failed/running over the WORKFLOW phases only", () => {
    const f = progressFacts([
      ph("bootstrap", "unobserved"),
      ph("plan", "done", { start: "2026-12-10T10:00:00+00:00", end: "2026-12-10T10:03:00+00:00" }),
      ph("implement", "done", { start: "2026-12-10T10:03:00+00:00", end: "2026-12-10T10:17:00+00:00", workers: ["w-impl"] }),
      ph("review", "running", { start: "2026-12-10T10:17:00+00:00", workers: ["w-rev", "w-rev2"] }),
      ph("gate", "unobserved"),
      ph("meta", "done", { workers: ["main"] }), // reserved group — excluded
    ])!;
    expect(f.total).toBe(4); // bootstrap + meta excluded
    expect(f.done).toBe(2);
    expect(f.failed).toBe(0);
    expect(f.running.map((r) => r.phase)).toEqual(["review"]);
    expect(f.running[0].workers).toEqual(["w-rev", "w-rev2"]);
    expect(f.unobserved).toEqual(["gate"]);
    expect(f.lastActivity).toBe("2026-12-10T10:17:00+00:00");
  });

  it("failed phases count separately and never fold into done (law)", () => {
    const f = progressFacts([
      ph("a", "done"), ph("b", "failed"), ph("c", "unknown"),
    ])!;
    expect([f.done, f.failed, f.unknown]).toEqual([1, 1, 1]);
    expect(f.unobserved).toEqual([]);
  });

  it("declaration order is preserved for the remaining list", () => {
    const f = progressFacts([
      ph("x", "unobserved"), ph("y", "done"), ph("z", "unobserved"),
    ])!;
    expect(f.unobserved).toEqual(["x", "z"]);
  });

  it("lastActivity = max observed ts across spans/instances; null when clocks absent", () => {
    const f = progressFacts([
      ph("a", "done", { end: "2026-12-10T10:20:00+00:00" }),
      ph("b", "running", { start: "2026-12-10T10:30:00+00:00" }),
    ])!;
    expect(f.lastActivity).toBe("2026-12-10T10:30:00+00:00");
    expect(progressFacts([ph("a", "done")])!.lastActivity).toBeNull();
  });

  it("worker ids dedupe and keep first-appearance order", () => {
    const f = progressFacts([
      ph("r", "running", { workers: ["w-a", "w-a", "w-b"] }),
    ])!;
    expect(f.running[0].workers).toEqual(["w-a", "w-b"]);
  });
});

describe("stallSeconds", () => {
  it("age of the last activity against the injected clock", () => {
    expect(stallSeconds("2026-12-10T10:00:00+00:00",
      Date.parse("2026-12-10T10:01:30+00:00"))).toBe(90);
  });
  it("no clock / no activity -> null, never a guess", () => {
    expect(stallSeconds(null, 0)).toBeNull();
    expect(stallSeconds("not-a-date", 0)).toBeNull();
  });
});

describe("copy constants", () => {
  it("the unavailable line names the reason without claiming failure", () => {
    expect(PROGRESS_UNAVAILABLE_TEXT).toMatch(/declared phase list/);
    expect(PROGRESS_UNAVAILABLE_TEXT).not.toMatch(/failed/i);
  });
});
