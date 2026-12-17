// StatsCards.test.ts — 12/12 full-cut REWRITE: the dashboard card model.
// The methodology-distribution + verification-evidence cards are CUT
// with the identification faces (Roy 12/12, zero backward compat) —
// the model carries the fact-only five (total/status/duration/metrics/
// tokens) + the KPI band + the analytics extension. Every honesty pin
// carries over: NOT_AVAILABLE is the ONLY filler, the tokens absent
// face stays BYTE-EQUAL to the backend constant, absent != 0, the demo
// banner keys off synthetic_datasets ONLY, true zeros render "0".
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import type { StatsResponse } from "../api";
import {
  statsViewModel, analyticsModel, kpiBandModel, rateFace, durationFace,
  NOT_AVAILABLE, TOKENS_ABSENT_LINE,
} from "./StatsCards";

const full: StatsResponse = {
  totals: { runs: 11, by_status: { done: 6, running: 1, failed: 3, unknown: 1 } },
  duration: { avg_ms: 2746957.6, p50_ms: 1248448, count: 9, invalid_n: 2 },
  window: { since: "2026-11-01T17:57:27+00:00", until: "2026-11-27T16:49:13+00:00" },
  synthetic_datasets: ["demo:42", "demo:42:declared"],
  tool_calls_total: 340,
  by_tool: [
    { name: "Bash", calls: 100, ok_n: 90, fail_n: 5, p50_ms: 1200 },
    { name: "Read", calls: 240, ok_n: 240, fail_n: 0, p50_ms: null },
  ],
  worker_perf: [
    { status_fold: "done", runs_n: 4, p50_ms: 90000, avg_ms: 95000 },
    { status_fold: "failed", runs_n: 2, p50_ms: null, avg_ms: null },
  ],
  trends: { granularity: "hour", buckets: [] },
  tokens: {
    input: 1000, output: 500, cache_read: 50, reasoning: 10,
    cost_estimated: 0.25, cost_actual: 0.3, n_runs_with_usage: 8, missing_n: 3,
  },
  missing: {
    run_duration_ms: { value: 2746957.6, n: 9, missing_n: 2 },
    tool_calls_total: { value: 340, n: 11, missing_n: 0 },
    token: { value: 1560, n: 8, missing_n: 3 },
    cost: { value: 0.3, n: 8, missing_n: 3 },
  },
};

const byKind = (data: StatsResponse | null | undefined, kind: string) =>
  statsViewModel(data).cards.find((c) => c.kind === kind);

describe("statsViewModel — the fact-only five (12/12 full-cut roster)", () => {
  it("the card roster is exactly total/status/duration/metrics/tokens", () => {
    expect(statsViewModel(full).cards.map((c) => c.kind)).toEqual(
      ["total", "status", "duration", "metrics", "tokens"]);
  });
  it("total runs card mirrors totals.runs verbatim", () => {
    expect(byKind(full, "total")!.value).toBe("11");
  });
  it("per-status counts come from by_status (4 buckets, R-T3-1)", () => {
    const cells = byKind(full, "status")!.statuses!;
    expect(cells.map((c) => [c.status, c.count])).toEqual(
      [["done", 6], ["failed", 3], ["running", 1], ["unknown", 1]]);
    // dual-coding law: every bucket carries a WORD, never color-only
    expect(cells.every((c) => c.label.length > 0)).toBe(true);
  });
  it("no data -> every value Not available (the ONLY filler), no banner claim", () => {
    const v = statsViewModel(null);
    for (const c of v.cards) {
      expect(c.value).toBe(NOT_AVAILABLE);
      for (const s of c.statuses ?? []) expect(s.count).toBeNull();
    }
    expect(v.banner).toBeNull();
  });
  it("duration card keeps its denominator + the invalid ledger line (V4b)", () => {
    const c = byKind(full, "duration")!;
    expect(c.hint).toContain("9 runs counted");
    expect(c.hint).toContain("invalid 2");
  });
  it("metrics card: tool calls + token + cost rows (rework/avg-step CUT)", () => {
    const rows = byKind(full, "metrics")!.rows!;
    expect(rows.map((r) => r.label)).toEqual(["Tool calls", "Token", "Cost"]);
    expect(rows[0].value).toBe("340");
    expect(rows[0].hint).toBe("sample 11 | missing 0");
    expect(rows[1].value).toBe("1560");
    expect(rows[2].value).toBe("0.3");
  });
  it("metrics OMITS Token+Cost rows when usage absent (no empty placeholder face)", () => {
    const noUsage: StatsResponse = {
      ...full,
      tokens: { input: null, output: null, cache_read: null, reasoning: null,
                cost_estimated: null, cost_actual: null,
                n_runs_with_usage: 0, missing_n: 11 },
      missing: {
        ...full.missing,
        token: { value: null, n: 0, missing_n: 11, reason: TOKENS_ABSENT_LINE },
        cost: { value: null, n: 0, missing_n: 11, reason: TOKENS_ABSENT_LINE },
      },
    };
    const rows = byKind(noUsage, "metrics")!.rows!;
    // v0.0.16 hygiene (Roy R2a): an absent usage fact is NOT rendered as a
    // placeholder row — the Token/Cost lines are simply omitted. The absent
    // line is a MODEL-level honesty fact only (the tokens card value, pinned
    // below); it is never painted as a dead metrics row, and the KPI band
    // omits + redistributes its tokens cell too (so no dead cell either).
    expect(rows.map((r) => r.label)).not.toContain("Token");
    expect(rows.map((r) => r.label)).not.toContain("Cost");
    // Tool calls is core-shape and still renders.
    expect(rows.map((r) => r.label)).toContain("Tool calls");
  });
  it("metrics KEEPS Token+Cost rows when usage present", () => {
    const rows = byKind(full, "metrics")!.rows!;
    expect(rows.map((r) => r.label)).toEqual(["Tool calls", "Token", "Cost"]);
  });
  it("tokens card absent face is the ONE line, never a 0-fill", () => {
    const noUsage: StatsResponse = {
      ...full,
      tokens: { input: null, output: null, cache_read: null, reasoning: null,
                cost_estimated: null, cost_actual: null,
                n_runs_with_usage: 0, missing_n: 11 },
    };
    expect(byKind(noUsage, "tokens")!.value).toBe(TOKENS_ABSENT_LINE);
  });
  it("the absent line stays BYTE-EQUAL to the backend constant (query.py)", () => {
    const py = fs.readFileSync(
      new URL("../../../argus/backend/query.py", import.meta.url), "utf8");
    const m = py.match(/TOKEN_COST_ABSENT_REASON = "(.*?)"/);
    expect(m).not.toBeNull();
    expect(TOKENS_ABSENT_LINE).toBe(m![1]);
  });
  it("EMPTY DB = true zeros, not skeleton-forever, not Not available", () => {
    const empty: StatsResponse = {
      totals: { runs: 0, by_status: { done: 0, running: 0, failed: 0, unknown: 0 } },
      duration: { avg_ms: null, p50_ms: null, count: 0 },
      window: { since: null, until: null }, synthetic_datasets: [],
      tool_calls_total: 0, by_tool: [], worker_perf: [],
      trends: { granularity: "hour", buckets: [] },
      tokens: { input: null, output: null, cache_read: null, reasoning: null,
                cost_estimated: null, cost_actual: null,
                n_runs_with_usage: 0, missing_n: 0 },
      missing: {},
    };
    const v = statsViewModel(empty);
    for (const c of v.cards) {
      expect(c.value).not.toMatch(/NaN|undefined/);
    }
    expect(v.cards.find((c) => c.kind === "total")!.value).toBe("0");
    expect(v.banner).toBeNull();
  });
  it("the demo banner keys off synthetic_datasets ONLY", () => {
    expect(statsViewModel(full).banner).toEqual({
      datasets: ["demo:42", "demo:42:declared"],
    });
    expect(statsViewModel({ ...full, synthetic_datasets: [] }).banner).toBeNull();
  });
});

describe("rateFace / durationFace — the KPI band math", () => {
  it("rate: absent halves stay Not available; whole 0 -> em-dash + 0 of 0", () => {
    expect(rateFace(null, null)).toEqual({ value: NOT_AVAILABLE, note: null });
    expect(rateFace(3, null)).toEqual({ value: NOT_AVAILABLE, note: null });
    expect(rateFace(0, 0)).toEqual({ value: "—", note: "0 of 0" });
    expect(rateFace(6, 11)).toEqual({ value: "55%", note: "6 of 11" });
  });
  it("duration: p50 headline + avg/counted/invalid notes ride independently", () => {
    const d = durationFace(full);
    expect(d.p50Text).not.toBe(NOT_AVAILABLE);
    expect(d.avgText).toContain("avg");
    expect(d.countedText).toBe("9 runs counted");
    expect(d.invalidText).toBe("invalid 2");
    const bare = durationFace({ ...full, duration: { avg_ms: null, p50_ms: null, count: 0 } });
    expect(bare.p50Text).toBe(NOT_AVAILABLE);
    expect(bare.countedText).toBe("0 runs counted");
    expect(bare.invalidText).toBeNull();
  });
  it("kpiBandModel: five cells, texts derived from the pinned models", () => {
    const k = kpiBandModel(full);
    expect(k.cells.map((c) => c.id)).toEqual(
      ["total", "success-rate", "failure-rate", "duration", "tokens"]);
    expect(k.cells[0].value).toBe("11");
    expect(k.cells[1].value).toBe("55%");
    expect(k.cells[2].value).toBe("27%");
    expect(k.runs).toBe(11);
  });
  it("kpiBandModel OMITS the Tokens cell + redistributes to full width when usage absent", () => {
    const noUsage: StatsResponse = {
      ...full,
      tokens: { input: null, output: null, cache_read: null, reasoning: null,
                cost_estimated: null, cost_actual: null,
                n_runs_with_usage: 0, missing_n: 11 },
    };
    const k = kpiBandModel(noUsage);
    // v0.0.16 hygiene (Roy R2a): the tokens cell is dropped, not left as an
    // em-dash placeholder; the remaining cells' lg col-span must sum to 12
    // (full-width band, no 2-col hole).
    expect(k.cells.map((c) => c.id)).not.toContain("tokens");
    expect(k.cells).toHaveLength(4);
    const lgSum = k.cells.reduce((acc, c) => {
      const m = c.colClass.match(/lg:col-span-(\d+)/);
      return acc + (m ? Number(m[1]) : 0);
    }, 0);
    expect(lgSum).toBe(12);
  });
  it("kpiBandModel KEEPS the Tokens cell (5 cells, span sums 12) when usage present", () => {
    const k = kpiBandModel(full);
    expect(k.cells.map((c) => c.id)).toContain("tokens");
    const lgSum = k.cells.reduce((acc, c) => {
      const m = c.colClass.match(/lg:col-span-(\d+)/);
      return acc + (m ? Number(m[1]) : 0);
    }, 0);
    expect(lgSum).toBe(12);
  });
});

describe("analyticsModel — by_tool + worker_perf (honest absence faces)", () => {
  it("by_tool rows sort by name; pending = calls - ok - fail (third state)", () => {
    const a = analyticsModel(full);
    expect(a.tools!.map((r) => r.name)).toEqual(["Bash", "Read"]);
    expect(a.tools![0].pending_n).toBe(5);
    expect(a.tools![1].p50Text).toBe(NOT_AVAILABLE); // null p50, never 0
  });
  it("worker_perf rows carry fold label + tone (dual-coded)", () => {
    const a = analyticsModel(full);
    expect(a.workers!.map((w) => w.fold)).toEqual(["done", "failed"]);
    expect(a.workers![0].runs_n).toBe(4);
    expect(a.workers![1].p50Text).toBe(NOT_AVAILABLE);
  });
  it("absent faces -> null -> NO section (never an empty panel)", () => {
    const a = analyticsModel({ ...full, by_tool: undefined as never, worker_perf: undefined as never });
    expect(a.tools).toBeNull();
    expect(a.workers).toBeNull();
  });
});

describe("12/12 full-cut structural law — the view source carries no identification faces", () => {
  const raw = fs.readFileSync(new URL("./StatsCards.tsx", import.meta.url), "utf8");
  // comments document the cut (the header NAMES the removed panels);
  // the law is about shipped code — strip comments before scanning.
  const src = raw.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");
  it("no by_methodology / verification / failure_facets / bottleneck / rework token", () => {
    for (const bad of ["by_methodology", "Methodology", "methodology",
                       "verification", "Verification", "failure_facets",
                       "bottleneck", "rework", "avg_step_duration",
                       "FailureFacets"]) {
      expect(src).not.toContain(bad);
    }
  });
});
