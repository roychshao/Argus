// v0.0.4 T4 — stats card model tests (RED-FIRST, brief Step 2).
// Iron law (plan Global Constraints): the cards NEVER carry a frontend
// constant count — every rendered number must derive from the /stats
// payload (case "no constants" mutates two payloads and demands different
// outputs). Missing field -> "Not available" (v0.0.3.1 discipline);
// an honest 0 -> "0" (never dressed, never a forever-skeleton).
// Shape is the openapi StatsResponse (amendment 12/01) verbatim, INCLUDING
// the R-T3-1 4th by_status bucket ('unknown'), duration.count (the
// denominator footnote source) and synthetic_datasets (the banner driver).
import { describe, expect, it } from "vitest";
import type { StatsResponse } from "../api";
import { statsViewModel, NOT_AVAILABLE } from "./StatsCards";

const full: StatsResponse = {
  totals: { runs: 11, by_status: { done: 6, running: 1, failed: 3, unknown: 1 } },
  by_methodology: { superpowers: 2, "declared:kanban": 1, unrecognized: 8 },
  duration: { avg_ms: 2746957.6, p50_ms: 1248448, count: 9 },
  window: { since: "2026-11-01T17:57:27+00:00", until: "2026-11-27T16:49:13+00:00" },
  synthetic_datasets: ["demo:42", "demo:42:declared"],
};

const byKind = (data: StatsResponse | null | undefined, kind: string) =>
  statsViewModel(data).cards.find((c) => c.kind === kind);

describe("statsViewModel — totals + status cards", () => {
  it("total runs card mirrors totals.runs verbatim", () => {
    expect(byKind(full, "total")!.value).toBe("11");
  });
  it("per-status counts come from by_status (4 buckets, R-T3-1)", () => {
    const cells = byKind(full, "status")!.statuses!;
    expect(cells.map((c) => [c.status, c.count])).toEqual([
      ["done", 6], ["failed", 3], ["running", 1], ["unknown", 1],
    ]);
  });
  it("status cells are DUAL-CODED: every bucket carries a tone AND a word", () => {
    for (const c of byKind(full, "status")!.statuses!) {
      expect(c.label.length, `status ${c.status} lacks a word label`).toBeGreaterThan(0);
      expect(c.tone.length).toBeGreaterThan(0);
    }
    // the unknown bucket is NEUTRAL (never an error/warning hue)
    expect(byKind(full, "status")!.statuses!.find(c => c.status === "unknown")!.tone)
      .toBe("neutral");
  });
  it("a missing by_status key -> null count for THAT cell (Not available), no crash", () => {
    const cut = structuredClone(full) as unknown as StatsResponse;
    delete (cut.totals.by_status as Record<string, unknown>).unknown;
    const cell = byKind(cut, "status")!.statuses!.find(c => c.status === "unknown")!;
    expect(cell.count).toBeNull();
  });
});

describe("statsViewModel — duration card (denominator honesty)", () => {
  it("avg present -> formatted value + 'N runs 計入' denominator footnote", () => {
    const c = byKind(full, "duration")!;
    expect(c.value).not.toBe(NOT_AVAILABLE);
    expect(c.hint).toBe("9 runs 計入");
  });
  it("avg null + count 0 -> Not available with the TRUE zero denominator", () => {
    const zero = { ...full, duration: { avg_ms: null, p50_ms: null, count: 0 } };
    const c = byKind(zero, "duration")!;
    expect(c.value).toBe(NOT_AVAILABLE);
    expect(c.hint).toBe("0 runs 計入");
  });
  it("duration object entirely absent -> Not available, NO fabricated denominator", () => {
    const cut = structuredClone(full) as unknown as Record<string, unknown>;
    delete cut.duration;
    const c = byKind(cut as unknown as StatsResponse, "duration")!;
    expect(c.value).toBe(NOT_AVAILABLE);
    expect(c.hint ?? "").not.toMatch(/[0-9]+ runs/);
  });
});

describe("statsViewModel — methodology distribution", () => {
  it("segments sorted count-desc, name-asc, share derived from totals.runs", () => {
    const segs = byKind(full, "methodology")!.segments!;
    expect(segs.map((s) => s.name)).toEqual(["unrecognized", "superpowers", "declared:kanban"]);
    expect(segs[0].share).toBeCloseTo(8 / 11);
  });
  it("0-division safe: runs=0 with by_methodology={} -> no NaN anywhere", () => {
    const empty: StatsResponse = {
      totals: { runs: 0, by_status: { done: 0, running: 0, failed: 0, unknown: 0 } },
      by_methodology: {}, duration: { avg_ms: null, p50_ms: null, count: 0 },
      window: { since: null, until: null }, synthetic_datasets: [],
    };
    const v = statsViewModel(empty);
    for (const c of v.cards) {
      expect(c.value).not.toMatch(/NaN|undefined|null/);
      for (const s of c.segments ?? []) expect(Number.isFinite(s.share ?? 0)).toBe(true);
    }
    // EMPTY DB = true zeros, not skeleton-forever, not Not available:
    expect(v.cards.find((c) => c.kind === "total")!.value).toBe("0");
    expect(v.banner).toBeNull();
  });
});

describe("statsViewModel — synthetic banner (data-driven, design §4)", () => {
  it("non-empty synthetic_datasets -> banner listing the datasets", () => {
    expect(statsViewModel(full).banner).toEqual({
      datasets: ["demo:42", "demo:42:declared"],
    });
  });
  it("empty list or missing field -> no banner (an honest real store)", () => {
    expect(statsViewModel({ ...full, synthetic_datasets: [] }).banner).toBeNull();
    const cut = structuredClone(full) as unknown as Record<string, unknown>;
    delete cut.synthetic_datasets;
    expect(statsViewModel(cut as unknown as StatsResponse).banner).toBeNull();
  });
});

describe("statsViewModel — anti-constant discipline (mutation knife iii)", () => {
  it("absent payload -> EVERY card Not available (never a skeleton, never a number)", () => {
    for (const data of [null, undefined]) {
      const v = statsViewModel(data);
      expect(v.cards).toHaveLength(4);
      for (const c of v.cards) expect(c.value).toBe(NOT_AVAILABLE);
      expect(v.banner).toBeNull();
    }
  });
  it("the model is a FUNCTION of the data: different payloads -> different values", () => {
    const other = { ...full, totals: { runs: 42, by_status: { done: 40, running: 1, failed: 1, unknown: 0 } } };
    expect(byKind(other, "total")!.value).toBe("42");
    expect(byKind(other, "total")!.value).not.toBe(byKind(full, "total")!.value);
    expect(byKind(other, "status")!.statuses![0].count).toBe(40);
  });
});
