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
import { statsViewModel, analyticsModel, kpiBandModel, rateFace, durationFace, NOT_AVAILABLE, TOKENS_ABSENT_LINE } from "./StatsCards";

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
  it("avg present -> formatted value + 'N runs counted' denominator footnote", () => {
    const c = byKind(full, "duration")!;
    expect(c.value).not.toBe(NOT_AVAILABLE);
    expect(c.hint).toBe("9 runs counted");
  });
  it("avg null + count 0 -> Not available with the TRUE zero denominator", () => {
    const zero = { ...full, duration: { avg_ms: null, p50_ms: null, count: 0 } };
    const c = byKind(zero, "duration")!;
    expect(c.value).toBe(NOT_AVAILABLE);
    expect(c.hint).toBe("0 runs counted");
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
      expect(v.cards).toHaveLength(7);   // v0.0.7.1 T5: +驗證證據 +基礎指標；v0.0.8 T5: +Token & Cost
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

// ------------------------------------------- v0.0.7.1 T5 analytics cards
const withT5: StatsResponse = {
  ...full,
  runs_with_verification: 7,
  verification: { passed: 12, failed: 2, partial: 1, not_observed: 5,
                  not_applicable: 0, records_total: 20, self_reported: 3 },
  rework_count: 4,
  tool_calls_total: 138,
  avg_step_duration_ms: 8450.5,
  missing: {
    run_duration_ms: { value: 2746957.6, n: 9, missing_n: 2 },
    step_duration_ms: { value: 8450.5, n: 40, missing_n: 6 },
    rework_count: { value: 4, n: 5, missing_n: 6 },
    tool_calls_total: { value: 138, n: 11, missing_n: 0 },
    verification_records: { value: 20, n: 7, missing_n: 4 },
    token: { value: null, n: 0, missing_n: 11,
             reason: "Source provided no token or cost data." },
    cost: { value: null, n: 0, missing_n: 11,
            reason: "Source provided no token or cost data." },
  },
};

describe("statsViewModel — v0.0.7.1 T5 verification + metrics cards", () => {
  it("verification card: records_total headline + five honest cells + triplet hint", () => {
    const c = byKind(withT5, "verification")!;
    expect(c.value).toBe("20");
    expect(c.verifications!.map((v) => [v.status, v.count])).toEqual([
      ["passed", 12], ["failed", 2], ["partial", 1],
      ["not_observed", 5], ["not_applicable", 0],
    ]);
    expect(c.hint).toBe("7 runs with records | missing 4");
    // the not_applicable 0 is a TRUE zero (a present 0 renders 0):
    expect(c.verifications!.find(v => v.status === "not_applicable")!.count).toBe(0);
  });
  it("metrics card: tool_calls headline + per-row 樣本/缺 hints from data.missing ONLY", () => {
    const c = byKind(withT5, "metrics")!;
    expect(c.value).toBe("138");
    const rows = Object.fromEntries(c.rows!.map((r) => [r.label, r]));
    expect(rows["Tool calls"].value).toBe("138");
    expect(rows["Tool calls"].hint).toBe("sample 11 | missing 0");
    expect(rows["Rework — sequence recovery"].value).toBe("4");
    expect(rows["Rework — sequence recovery"].hint).toBe("sample 5 | missing 6");
    expect(rows["Avg step duration"].hint).toBe("sample 40 | missing 6");
    // token/cost = 「Not provided by source」恆標 — the SERVER reason verbatim, never
    // a 0 and never an invented estimate (缺資料不可當 0 law):
    expect(rows["Token"].value).toBe("Source provided no token or cost data.");
    expect(rows["Cost"].value).toBe("Source provided no token or cost data.");
    for (const r of c.rows!) expect(r.value).not.toMatch(/NaN|undefined/);
  });
  it("pre-amendment server (T5 keys absent) -> honest Not available, NEVER 0-fill", () => {
    const old = structuredClone(withT5) as unknown as Record<string, unknown>;
    delete old.verification; delete old.missing;
    delete old.runs_with_verification; delete old.rework_count;
    delete old.tool_calls_total; delete old.avg_step_duration_ms;
    const v = statsViewModel(old as unknown as StatsResponse);
    const vc = v.cards.find((c) => c.kind === "verification")!;
    expect(vc.value).toBe(NOT_AVAILABLE);
    expect(vc.hint).toBeUndefined();
    expect(vc.verifications!.every((s) => s.count === null)).toBe(true);
    const mc = v.cards.find((c) => c.kind === "metrics")!;
    expect(mc.value).toBe(NOT_AVAILABLE);
    expect(mc.rows!.every((r) => r.value === NOT_AVAILABLE)).toBe(true);
    expect(mc.rows!.every((r) => r.hint === null)).toBe(true);
  });
  it("no fabricated denominator: value present but missing triplet absent -> no hint", () => {
    const cut = structuredClone(withT5) as unknown as Record<string, unknown>;
    delete (cut.missing as Record<string, unknown>).verification_records;
    const c = statsViewModel(cut as unknown as StatsResponse)
      .cards.find((x) => x.kind === "verification")!;
    expect(c.value).toBe("20");
    expect(c.hint).toBeUndefined();
  });
  it("anti-constant knife: mutated payload numbers -> mutated card strings", () => {
    const other: StatsResponse = {
      ...withT5,
      tool_calls_total: (withT5.tool_calls_total ?? 0) + 1,
      missing: { ...withT5.missing,
                 tool_calls_total: { value: 139, n: 11, missing_n: 0 } },
    };
    expect(byKind(other, "metrics")!.value).toBe("139");
    expect(byKind(other, "metrics")!.value)
      .not.toBe(byKind(withT5, "metrics")!.value);
  });
});

// ---- v0.0.8 T5: analytics surfaces ----------------------------------------
// by_tool rows, worker_perf cells, the tokens card (present/absent), and
// the byte-equality of the absent line against the BACKEND constant.
describe("v0.0.8 T5 — tokens card honesty", () => {
  const tok = (over: Record<string, unknown> = {}) => ({
    input: 120, output: 30, cache_read: 40, reasoning: 5,
    cost_estimated: 0.0042, cost_actual: null,
    n_runs_with_usage: 3, missing_n: 8, ...over,
  });
  const base = (data: Record<string, unknown>): StatsResponse =>
    ({ ...full, ...data }) as unknown as StatsResponse;

  it("ABSENT line is BYTE-EQUAL to query.py TOKEN_COST_ABSENT_REASON", async () => {
    // dynamic string import (redact.test.ts precedent): the repo tsconfig
    // ships no @types/node, so a bare `import "node:fs"` would not typecheck.
    const fsSpec = "node:fs";
    const fs = (await import(fsSpec)) as unknown as {
      readFileSync(path: URL, encoding: string): string;
    };
    const src = fs.readFileSync(
      new URL("../../../argus/backend/query.py", import.meta.url), "utf8");
    const m = /TOKEN_COST_ABSENT_REASON = "([^"]*)"/.exec(src);
    expect(m, "backend constant not found").not.toBeNull();
    expect(TOKENS_ABSENT_LINE).toBe(m![1]);
  });

  it("face present, zero usage runs -> the single absent line, NO 0-fill", () => {
    const c = byKind(base({ tokens: tok({ n_runs_with_usage: 0, missing_n: 11,
      input: null, output: null, cache_read: null, reasoning: null,
      cost_estimated: null }) }), "tokens")!;
    expect(c.value).toBe(TOKENS_ABSENT_LINE);
    expect(c.rows).toBeUndefined();
    expect(c.hint).toBeUndefined();
  });

  it("face present with usage -> totals rows + runs/missing hint, cost actual>est rows", () => {
    const c = byKind(base({ tokens: tok(),
      missing: { ...full.missing, token: { value: 195, n: 3, missing_n: 8 } },
    }), "tokens")!;
    expect(c.value).toBe("195");
    expect(c.hint).toBe("3 runs with usage | missing 8");
    const rows = Object.fromEntries(c.rows!.map((r) => [r.label, r.value]));
    expect(rows["Input"]).toBe("120");
    expect(rows["Cache read"]).toBe("40");
    expect(rows["Cost estimated"]).toBe("$0.0042");
    expect(rows["Cost actual"]).toBeUndefined(); // null == absent row, not Not available
    expect(rows["Reasoning"]).toBe("5");
  });

  it("face key absent (older server) -> NOT_AVAILABLE, no rows, no hint", () => {
    const c = byKind(base({}), "tokens")!;
    expect(c.value).toBe(NOT_AVAILABLE);
    expect(c.rows).toBeUndefined();
    expect(c.hint).toBeUndefined();
  });

  it("anti-constant knife: doubled usage numbers -> doubled card numbers", () => {
    const a = base({ tokens: tok(), missing: { token: { value: 195, n: 3, missing_n: 8 } } });
    const b = base({ tokens: tok({ input: 240 }), missing: { token: { value: 315, n: 3, missing_n: 8 } } });
    expect(byKind(b, "tokens")!.value).toBe("315");
    expect(byKind(b, "tokens")!.value).not.toBe(byKind(a, "tokens")!.value);
    const rowB = byKind(b, "tokens")!.rows!.find((r) => r.label === "Input")!;
    expect(rowB.value).toBe("240");
  });

  // ---- F-T5-R1 (v0.0.8 T5 review): discriminating canonical-vs-sum states.
  // The fixtures above are additively COINCIDENTAL (120+30+40+5 = 195 = the
  // pinned canonical; doubled knife 240+30+40+5 = 315), so a headline that
  // fabricates a local column sum (mutation M4) survived the whole suite.
  // These pins make canonical != sum and canonical-key-absent states RED.
  it("canonical != column sum (cache_write delta, t5-9 state): headline rides the SERVER total", () => {
    // Live shape from the t5-9 shot: the four face columns sum to 166828 but
    // the server canonical grand total (columns + cache_write, per the
    // openapi tokens description) is 166928. A sum-of-present-columns
    // fabrication renders 166828 here -> RED; the law says 166928.
    const cols = { input: 120_000, output: 40_000, cache_read: 6_800, reasoning: 28 };
    const sum = cols.input + cols.output + cols.cache_read + cols.reasoning; // 166828
    const c = byKind(base({ tokens: tok(cols),
      missing: { token: { value: 166_928, n: 3, missing_n: 8 } } }), "tokens")!;
    expect(sum).toBe(166828);                 // fixture self-check: canonical != sum
    expect(c.value).toBe("166928");
    expect(c.value).not.toBe(String(sum));
    expect(c.hint).toBe("3 runs with usage | missing 8");
    const rows = Object.fromEntries(c.rows!.map((r) => [r.label, r.value]));
    expect([rows["Input"], rows["Output"], rows["Cache read"], rows["Reasoning"]])
      .toEqual(["120000", "40000", "6800", "28"]); // columns still ride the face
  });

  it("all-present EXACT state (control): canonical == column sum -> both laws agree", () => {
    // The paired control for the delta fixture: with no cache_write delta the
    // canonical and the local sum coincide, and the exact value stays pinned.
    const c = byKind(base({ tokens: tok(),
      missing: { token: { value: 195, n: 3, missing_n: 8 } } }), "tokens")!;
    expect(c.value).toBe("195");
    const rows = Object.fromEntries(c.rows!.map((r) => [r.label, r.value]));
    expect([rows["Input"], rows["Output"], rows["Cache read"], rows["Reasoning"]])
      .toEqual(["120", "30", "40", "5"]);
  });

  it("tokens present with usage but missing.token key ABSENT -> NOT_AVAILABLE headline", () => {
    // Honest absence (a headline is a claim about the WHOLE corpus): the rows
    // and hint stay real, but with no server-asserted canonical total the
    // headline must read Not available. Any fabrication says a number -> RED.
    const usage = { tokens: tok() };
    const noMissingKey = base(usage);                       // missing absent entirely
    const stripped = base({ ...usage,
      missing: { cost: { value: null, n: 0, missing_n: 11 } } }); // token key deleted
    for (const data of [noMissingKey, stripped]) {
      const c = byKind(data, "tokens")!;
      expect(c.value).toBe(NOT_AVAILABLE);
      expect(c.hint).toBe("3 runs with usage | missing 8");
      const rows = Object.fromEntries(c.rows!.map((r) => [r.label, r.value]));
      expect(rows["Input"]).toBe("120");
    }
  });
});

describe("v0.0.8 T5 — analyticsModel (by_tool table + worker cards)", () => {
  const tools = [
    { name: "patch", calls: 2, ok_n: 1, fail_n: 0, p50_ms: 500 },
    { name: "delegate_task", calls: 10, ok_n: 8, fail_n: 1, p50_ms: null },
  ];
  it("rows sort by name; pending is the honest third column, never folded into fail", () => {
    const a = analyticsModel({ ...full, by_tool: tools } as unknown as StatsResponse);
    expect(a.tools!.map((r) => r.name)).toEqual(["delegate_task", "patch"]);
    expect(a.tools![0].pending_n).toBe(1);   // 10 - 8 - 1
    expect(a.tools![0].p50Text).toBe(NOT_AVAILABLE); // null == unmeasured, not 0
    expect(a.tools![1].p50Text).toBe("1s");
  });
  it("M-B1 render-side pin: name attribution is PER ROW — an Unanswered call never borrows another name's measurement", () => {
    // Mirrors the backend ix2 corpus (tests/test_v008_stats.py): alpha
    // stayed unanswered while a result of the OTHER name (beta) landed
    // globally earlier. Per-name keying shows as per-row: alpha keeps
    // pending_n 1 / no p50, beta keeps its 3000ms — totals alone
    // (2 calls, 1 ok) would ride any wrong pairing, so assert per name.
    const a = analyticsModel({ ...full, by_tool: [
      { name: "alpha", calls: 1, ok_n: 0, fail_n: 0, p50_ms: null },
      { name: "beta", calls: 1, ok_n: 1, fail_n: 0, p50_ms: 3000 },
    ] } as unknown as StatsResponse);
    expect(a.tools![0]).toMatchObject({ name: "alpha", pending_n: 1 });
    expect(a.tools![0].p50Text).toBe(NOT_AVAILABLE);
    expect(a.tools![1]).toMatchObject({ name: "beta", pending_n: 0 });
    expect(a.tools![1].p50Text).toBe("3s");
  });
  it("by_tool key absent -> null -> NO section renders (older server)", () => {
    expect(analyticsModel(full).tools).toBeNull();
    expect(analyticsModel(null).tools).toBeNull();
  });
  it("worker folds ride the four-bucket words/tone table; absent fold -> no card", () => {
    const a = analyticsModel({ ...full, worker_perf: [
      { status_fold: "failed", runs_n: 2, p50_ms: 3_600_000, avg_ms: 4_000_000 },
      { status_fold: "done", runs_n: 10, p50_ms: 345_810, avg_ms: 430_711.4 },
    ] } as unknown as StatsResponse);
    expect(a.workers!.map((w) => [w.fold, w.label, w.tone])).toEqual([
      ["done", "Completed", "success"], ["failed", "Failed", "error"],
    ]);
    expect(a.workers![0].p50Text).toBe("5.8min");
    expect(a.workers![1].avgText).not.toBe("0");
  });
  it("empty arrays -> empty sections with 0-count headers, NOT null (true zeros)", () => {
    const a = analyticsModel({ ...full, by_tool: [], worker_perf: [] } as unknown as StatsResponse);
    expect(a.tools).toEqual([]);
    expect(a.workers).toEqual([]);
  });
});

describe("v0.0.8 T5 — first paint of the new analytics sections", () => {
  it("older-server payload renders ZERO analytics panels (honest absence)", async () => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const StatsCards = (await import("./StatsCards")).default;
    const html = renderToStaticMarkup(
      createElement(StatsCards as never, { data: full, error: null }));
    expect(html).not.toContain("analytics-by-tool");
    expect(html).not.toContain("analytics-worker-perf");
    expect(html).not.toContain("trend-chart");
    expect(html).not.toContain("failure-facets");
    // and the tokens card shows the honest one-liner absence face
    expect(html).toContain("Not available");
  });
  it("v0.0.8 payload renders every analytics section", async () => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const StatsCards = (await import("./StatsCards")).default;
    const data = { ...full,
      by_tool: [{ name: "read_file", calls: 3, ok_n: 3, fail_n: 0, p50_ms: 500 }],
      worker_perf: [{ status_fold: "done", runs_n: 10, p50_ms: 345810, avg_ms: 430711.4 }],
      trends: { granularity: "day", buckets: [
        { ts: "2026-11-01T00:00:00+00:00", runs_n: 2, failed_n: 0, tool_calls: 12, tokens_in: null, tokens_out: null }] },
      failure_facets: { exit_code_hist: {}, failed_verifications: 0, by_stage_kind: {} },
      bottleneck: { slowest_stage_p50: null, slowest_tool: { name: "read_file", p50_ms: 500 }, rework_hotspots: [] },
      tokens: { input: null, output: null, cache_read: null, reasoning: null,
                cost_estimated: null, cost_actual: null, n_runs_with_usage: 0, missing_n: 11 },
    } as unknown as StatsResponse;
    const html = renderToStaticMarkup(
      createElement(StatsCards as never, { data, error: null }));
    for (const id of ["analytics-by-tool", "analytics-worker-perf", "trend-chart",
                      "failure-facets", "bottleneck-panel"]) {
      expect(html, `missing panel ${id}`).toContain(id);
    }
    // tokens absent face: the single line, and NOT a 0 anywhere near it
    expect(html).toContain("Source provided no token or cost data.");
    // a true-zero bucket counts render as 0, nulls never do
    expect(html).toContain("Tool performance — 1 tools");
    expect(html).toContain("11-01"); // day-bucket tick label from the API ts
  });
});

// ------------------------------------- v0.0.8 R2: four-zone dashboard pins
// Layout law (brief §Pins): the KPI band is ONE continuous strip of five
// unequal cells (span 4/2/2/2/2 at lg), every section is present with its
// columns, tooltips/legends/empty states carry their anchor strings, and
// the honesty faces degrade honestly on older payloads. Pure helpers
// (rateFace/durationFace/kpiBandModel) carry the band's ONLY new math and
// are anti-constant-pinned; every number rides the payload.
describe("v0.0.8 R2 — rateFace + durationFace (band-only new math)", () => {
  it("rate % + 'n of m' from payload; null -> Not available; runs 0 -> em-dash + true '0 of 0'", () => {
    expect(rateFace(8, 11)).toEqual({ value: "73%", note: "8 of 11" });
    expect(rateFace(6, null)).toEqual({ value: NOT_AVAILABLE, note: null });
    expect(rateFace(null, 11)).toEqual({ value: NOT_AVAILABLE, note: null });
    // an empty corpus is a real 0/0 — the ratio is undefined, never 0%:
    expect(rateFace(0, 0)).toEqual({ value: "—", note: "0 of 0" });
  });
  it("anti-constant knife: doubled done count -> doubled rate", () => {
    const other = {
      ...full,
      totals: { runs: 11, by_status: { done: 12, running: -1, failed: 0, unknown: 0 } },
    };
    expect(rateFace(12, 11).value).not.toBe(rateFace(6, 11).value);
    expect(byKind(other, "total")!.value).toBe("11");
  });
  it("duration face: p50 headline + avg note + denominator, each payload-independent", () => {
    const d = durationFace(full);
    expect(d.p50Text).toBe("21min");                   // 1248448 ms -> fmtDuration
    expect(d.avgText).toBe("avg 46min");               // 2746957.6 ms
    expect(d.countedText).toBe("9 runs counted");      // denominator law kept
    const cut = structuredClone(full) as unknown as Record<string, unknown>;
    delete cut.duration;
    const a = durationFace(cut as unknown as StatsResponse);
    expect(a.p50Text).toBe(NOT_AVAILABLE);
    expect(a.avgText).toBeNull();
    expect(a.countedText).toBeNull();                  // no fabricated denominator
  });
  it("older server without the p50 key -> honest Not available, the avg face stays real", () => {
    const d = durationFace({ ...full, duration: { avg_ms: 60000, count: 3 } as never });
    expect(d.p50Text).toBe(NOT_AVAILABLE);
    expect(d.avgText).toBe("avg 60s");
    expect(d.countedText).toBe("3 runs counted");
  });
});

describe("v0.0.8 R2 — kpiBandModel: five unequal cells, honest tokens face", () => {
  it("exactly five cells, ids + lg spans 4/2/2/2/2", () => {
    const k = kpiBandModel(full);
    expect(k.cells.map((c) => c.id)).toEqual(
      ["total", "success-rate", "failure-rate", "duration", "tokens"]);
    expect(k.cells.map((c) => (c.colClass.match(/lg:col-span-\d+/) ?? [""])[0]))
      .toEqual(["lg:col-span-4", "lg:col-span-2", "lg:col-span-2", "lg:col-span-2", "lg:col-span-2"]);
  });
  it("rates derive from by_status/totals — anti-constant knife (mutate -> values move)", () => {
    const a = kpiBandModel(full);
    const b = kpiBandModel({
      ...full,
      totals: { runs: 12, by_status: { done: 10, running: 1, failed: 1, unknown: 0 } },
    });
    expect([a.cells[1].value, a.cells[1].note]).toEqual(["55%", "6 of 11"]);
    expect([b.cells[1].value, b.cells[1].note]).toEqual(["83%", "10 of 12"]);
    expect(b.cells[2].value).toBe("8%");
  });
  it("tokens ABSENT face: em-dash headline + the byte-equal constant line + n x/y", () => {
    const k = kpiBandModel({ ...full, tokens: {
      input: null, output: null, cache_read: null, reasoning: null,
      cost_estimated: null, cost_actual: null, n_runs_with_usage: 0, missing_n: 11,
    } } as unknown as StatsResponse);
    const tok = k.cells.find((c) => c.id === "tokens")!;
    expect(tok.value).toBe("—");
    expect(tok.note).toContain(TOKENS_ABSENT_LINE);   // the constant VERBATIM
    expect(tok.note).toContain("n 0/11");
    expect(kpiBandModel(null).cells.find((c) => c.id === "tokens")!.value)
      .toBe(NOT_AVAILABLE);                            // key absent == plain Not available
  });
  it("tokens PRESENT face: server canonical grand total + the usage triplet", () => {
    const k = kpiBandModel({ ...full,
      tokens: { input: 120, output: 30, cache_read: 40, reasoning: 5,
                cost_estimated: 0.0042, cost_actual: null,
                n_runs_with_usage: 3, missing_n: 8 },
      missing: { token: { value: 195, n: 3, missing_n: 8 } },
    } as unknown as StatsResponse);
    const tok = k.cells.find((c) => c.id === "tokens")!;
    expect(tok.value).toBe("195");
    expect(tok.note).toBe("3 runs with usage | missing 8");
  });
  it("error payload (data=null): every cell Not available — never zeros", () => {
    for (const c of kpiBandModel(null).cells) {
      expect(c.value).toBe(NOT_AVAILABLE);
      expect(c.value).not.toMatch(/NaN|undefined/);
    }
  });
});

describe("v0.0.8 R2 — the four zones render (DOM-shape pins)", () => {
  const render = async (data: StatsResponse | null, error: string | null = null) => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const StatsCards = (await import("./StatsCards")).default;
    return renderToStaticMarkup(createElement(StatsCards as never, { data, error }));
  };
  const v008: StatsResponse = {
    ...withT5,
    by_tool: [{ name: "read_file", calls: 3, ok_n: 2, fail_n: 0, p50_ms: 500 }],
    worker_perf: [{ status_fold: "done", runs_n: 10, p50_ms: 345810, avg_ms: 430711.4 }],
    trends: { granularity: "day", buckets: [
      { ts: "2026-11-01T00:00:00+00:00", runs_n: 2, failed_n: 0, tool_calls: 12, tokens_in: null, tokens_out: null },
      // V-T (§7.5a) PIN RENEWAL: the second day is a TRUE-ZERO bucket —
      // the backend ships counts for every bucket; the token columns
      // stay null (usage never observed). The old all-null count bucket
      // was the carrier-less face this ruling retires.
      { ts: "2026-11-02T00:00:00+00:00", runs_n: 0, failed_n: 0, tool_calls: 0, tokens_in: null, tokens_out: null },
    ] },
    failure_facets: { exit_code_hist: {}, failed_verifications: 0, by_stage_kind: {} },
    bottleneck: { slowest_stage_p50: null,
      slowest_tool: { name: "delegate_task", p50_ms: 500 },
      rework_hotspots: [{ from_phase: "finish", to_phase: "review", rework_n: 2 }] },
    tokens: { input: 120, output: 30, cache_read: 40, reasoning: 5,
              cost_estimated: 0.0042, cost_actual: null,
              n_runs_with_usage: 3, missing_n: 8 },
    missing: { ...withT5.missing, token: { value: 195, n: 3, missing_n: 8 } },
  } as unknown as StatsResponse;

  it("zone 1: ONE kpi-band strip with the five cells as its direct children", async () => {
    const html = await render(v008);
    expect(html).toContain('class="ds-strip"');
    const cells = [...html.matchAll(/kpi-cell-(total|success-rate|failure-rate|duration|tokens)/g)];
    expect(cells).toHaveLength(5);
    expect(html).toContain("data-testid=\"comp-bar-status\"");
    // the counts line dual-codes the bar (word + number, never color-only):
    expect(html).toMatch(/6 Completed · 3 Failed · 1 Running · 1 Unknown/);
    // the strip appears exactly ONCE (one continuous band, not five cards):
    expect((html.match(/ds-strip/g) ?? []).length).toBe(1);
  });
  it("zones 2-4: each Section present with its anchor columns", async () => {
    const html = await render(v008);
    for (const label of [">Trends<", ">Performance<", ">Failure &amp; Flow<"]) {
      expect(html, `section label missing: ${label}`).toContain(label);
    }
    for (const col of ["lg:col-span-8", "lg:col-span-7", "lg:col-span-5",
                       "lg:col-span-4", "lg:col-span-3"]) {
      expect(html, `zone column missing: ${col}`).toContain(col);
    }
  });
  it("tool table keeps the per-name FIFO caption + the third-state column", async () => {
    const html = await render(v008);
    expect(html).toContain("pairing keys on tool name, FIFO — never sequence adjacency");
    expect(html).toContain(">Unanswered<");
    expect(html).toContain("a third state, never a failure");
    expect(html).toContain('title="3 calls"');          // inline-bar tooltip
  });
  it("worker panel keeps BOTH honesty notes (streams-only + interrupted-never-folds)", async () => {
    const html = await render(v008);
    expect(html).toContain("Worker streams only");
    expect(html).toContain("main stream is counted by the Status card");
    expect(html).toContain("interrupted never folds into done — counts come from status events only");
  });
  it("empty exit-code histogram states itself — never blank", async () => {
    const html = await render(v008);                // exit_code_hist == {}
    expect(html).toContain("No failed exit codes observed in corpus");
    expect(html).toContain('data-testid="histogram-empty"');
  });
  it("failure headline trio + rework hotspot chips are data-derived", async () => {
    const html = await render(v008);
    expect(html).toContain("verifications failed");
    expect(html).toContain("not observed");
    expect(html).toContain("runs failed");
    expect(html).toContain("finish → review");
    expect(html).toContain(">×2<");
  });
  it("trends: V-T true-zero + bridge legend + per-point tooltips (pin renewal, §7.5a)", async () => {
    // RENEWED: was the carrier-less gap-ring face ("gap-marker"/"Hollow
    // ring"). The owner ruling retires the count-column ring — a zero
    // bucket now says "0 runs" with a baseline dot; the gap face that
    // remains is the DASHED BRIDGE legend entry (token nulls).
    const html = await render(v008);
    expect(html).not.toContain('data-testid="trend-gap-marker"');  // face retired
    expect(html).toContain("Dashed bridge — nothing observed in between");
    expect(html).toContain("Filled dot — observed value, zero sits on the baseline");
    expect(html).toContain('data-testid="trend-legend"');
    expect(html).toContain("11-01");
    expect(html).toContain("11-01 · 2 runs · 0 failed");           // combined per-point face
    expect(html).toContain("11-02 · 0 runs · 0 failed");           // TRUE zero said out loud
  });
  it("older server (core shape only): band + metrics face render, analytics faces stay silent", async () => {
    const html = await render(full);
    expect(html).toContain("kpi-band");
    expect(html).toContain("Base Metrics");                    // honesty face keeps a home
    for (const id of ["analytics-by-tool", "analytics-worker-perf", "trend-chart", "failure-facets"]) {
      expect(html, `older server must not render ${id}`).not.toContain(id);
    }
  });
  it("error state: no distribution bar is painted where nothing was observed", async () => {
    const html = await render(null, "boom");
    expect(html).toContain("Stats failed to load");
    expect(html).not.toContain("comp-bar-status");
    expect(html).not.toContain("0 of 0");                      // absence, not a fake zero
    expect(html).toContain(NOT_AVAILABLE);
  });
});

// ---- v0.0.8 R2b — F-R2-1: tool-table containment (viewport-INDEPENDENT) --
// The review proved the old offStatsN viewport probe is STRUCTURALLY BLIND
// here: the table bled 415px min-content into a 396px .ds-panel at 1440
// while scrollWidth == viewport (the adjacent worker panel PAINTS OVER the
// P50 column — no overflow, no scroll, just overwritten glyphs). jsdom/
// node cannot measure paint, so these pins bind the MECHANISM instead,
// truncate.test.ts theme-pin style: (1) theme.css carries the containment
// rule (fixed layout + ellipsis faces); (2) the shipped header carries a
// 100% column budget with full-value titles on the wide th. Deleting or
// loosening either half re-opens the paint-over and reddens here at ANY
// viewport. (theme.css read at module top level — truncate.test.ts pattern;
// vitest collection callbacks are synchronous.)
const themeCss = await (async () => {
  const fsSpec = "node:fs";
  const fs = (await import(fsSpec)) as unknown as {
    readFileSync(path: URL, encoding: string): string;
  };
  return fs.readFileSync(new URL("../theme.css", import.meta.url), "utf8");
})();

describe("v0.0.8 R2b — tool-table containment (F-R2-1)", () => {
  it("theme.css: .ds-panel .ds-table is table-layout fixed (min-content cannot widen the table)", () => {
    const rule = themeCss.match(/\.ds-panel\s+\.ds-table\s*(?:,\s*[^{]*)?{([^}]*)}/);
    expect(rule, "F-R2-1 containment rule missing from theme.css").toBeTruthy();
    expect(rule![1]).toMatch(/table-layout:\s*fixed/);
  });
  it("theme.css: panel table cells clip WITH the ellipsis face (never a mid-glyph paint-over)", () => {
    const rule = themeCss.match(
      /\.ds-panel\s+\.ds-table\s+th,\s*\.ds-panel\s+\.ds-table\s+td\s*{([^}]*)}/);
    expect(rule, "F-R2-1 cell clip rule missing from theme.css").toBeTruthy();
    expect(rule![1]).toMatch(/overflow:\s*hidden/);
    expect(rule![1]).toMatch(/text-overflow:\s*ellipsis/);
  });

  const render = async (data: StatsResponse) => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const StatsCards = (await import("./StatsCards")).default;
    return renderToStaticMarkup(createElement(StatsCards as never, { data, error: null }));
  };
  const withTools: StatsResponse = {
    ...full,
    by_tool: [
      { name: "read_file", calls: 3, ok_n: 2, fail_n: 0, p50_ms: 500 },
      { name: "delegate_task", calls: 9, ok_n: 6, fail_n: 1, p50_ms: 61000 },
    ],
  } as unknown as StatsResponse;

  it("Unanswered column stays the DERIVED third state (calls-ok-fail), never a failure fold", async () => {
    // pin-edit ledger (R2b): the old toContain("a third state, never a failure")
    // rides UNCHANGED (zone-3 test above); this ADDS the numeric face — the
    // visible word alone is honest only if the number beside it is derived.
    const html = await render(withTools);
    const cells = [...html.matchAll(/<td class="text-right text-ink-soft" title="Calls no result[\s\S]*?>(\d+)<\/td>/g)];
    // rows sorted calls-desc by analyticsModel: delegate_task(9-6-1), read_file(3-2-0)
    expect(cells.map((c) => c[1]), "one Unanswered cell per row").toEqual(["2", "1"]);
    // anti-constant knife: same rows, read_file calls 4/0/0 -> the OTHER arithmetic
    const other = structuredClone(withTools);
    (other as any).by_tool[0] = { name: "read_file", calls: 4, ok_n: 0, fail_n: 0, p50_ms: 500 };
    const h2 = await render(other);
    const cells2 = [...h2.matchAll(/<td class="text-right text-ink-soft" title="Calls no result[\s\S]*?>(\d+)<\/td>/g)];
    expect(cells2.map((c) => c[1])).toEqual(["2", "4"]);
  });

  it("tool table header: six budgeted columns summing to 100%, each carrying its full value as title", async () => {
    const html = await render(withTools);
    const thead = /data-testid="analytics-by-tool"[\s\S]*?<thead>([\s\S]*?)<\/thead>/.exec(html);
    expect(thead, "tool table thead not rendered").toBeTruthy();
    const ths = [...thead![1].matchAll(/<th[^>]*>([^<]*)<\/th>/g)];
    expect(ths.map((t) => t[1])).toEqual(["Tool", "Calls", "Ok", "Failed", "Unanswered", "P50"]);
    let budget = 0;
    for (const t of thead![1].matchAll(/<th[^>]*/g)) {
      const w = /style="width:\s*([\d.]+)%"/.exec(t[0]);
      expect(w, `<th ${t[0]}> lacks a column-width budget`).toBeTruthy();
      budget += Number(w![1]);
      const clipped = /title="([^"]*)"/.exec(t[0]);
      expect(clipped, `<th ${t[0]}> clipped text must keep its full value on title`).toBeTruthy();
    }
    expect(budget, "column budget must sum to the panel width").toBe(100);
  });
  it("P50 header face is pinned (the column the paint-over used to erase)", async () => {
    const html = await render(withTools);
    expect(html).toContain(">P50</th>");
  });
});

// ---- v0.0.8 V4b — VT-I-1: the duration invalid_n face ------------------
// A run whose endpoints EXIST but are INVALID (clock skew / malformed
// stamp) contributes nothing to avg/p50/count (§7.1). Before V4b it
// vanished from the cohort silently; the server's optional
// duration.invalid_n (present iff > 0) now rides the SAME ledger line as
// the denominator footnote — established "N runs counted" + "invalid M",
// no new concept family. MUTATION KNIFE: dropping invalidText from the
// note/hint join kills the named tests here by name.
describe("v0.0.8 V4b — duration invalid_n face (VT-I-1)", () => {
  const withInvalid: StatsResponse = {
    ...full,
    duration: { avg_ms: 2746957.6, p50_ms: 1248448, count: 9, invalid_n: 2 },
  };
  it("card hint: invalid_n present -> 'N runs counted · invalid M'", () => {
    expect(byKind(withInvalid, "duration")!.hint).toBe("9 runs counted · invalid 2");
  });
  it("key absent -> the SAME hint as before, with NO 'invalid' word", () => {
    const h = byKind(full, "duration")!.hint!;
    expect(h).toBe("9 runs counted");
    expect(h).not.toMatch(/invalid/);
  });
  it("durationFace exposes invalidText payload-derived; absent -> null", () => {
    expect(durationFace(withInvalid).invalidText).toBe("invalid 2");
    expect(durationFace(full).invalidText).toBeNull();
    expect(durationFace(null).invalidText).toBeNull();
  });
  it("kpi band duration note carries the invalid count between the same · joins", () => {
    const cell = kpiBandModel(withInvalid).cells.find((c) => c.id === "duration")!;
    expect(cell.note).toBe("avg 46min · 9 runs counted · invalid 2");
    // anti-constant knife: flipped invalid count -> flipped rendered number
    const other: StatsResponse = {
      ...withInvalid,
      duration: { ...withInvalid.duration, invalid_n: 7 },
    };
    expect(kpiBandModel(other).cells.find((c) => c.id === "duration")!.note)
      .toBe("avg 46min · 9 runs counted · invalid 7");
  });
  it("rendered: the duration KPI cell states the invalid count", async () => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const StatsCards = (await import("./StatsCards")).default;
    const html = renderToStaticMarkup(
      createElement(StatsCards as never, { data: withInvalid, error: null }));
    expect(html).toContain("avg 46min · 9 runs counted · invalid 2");
    // the note must live INSIDE the duration cell, not somewhere else:
    expect(/data-testid="kpi-cell-duration"[\s\S]*?invalid 2[\s\S]*?<\/div>\s*<\/div>/.test(html))
      .toBe(true);
  });
});

// ---- v0.0.8 V4b — state audit: stats faces loading + error/retry -------
describe("v0.0.8 V4b — stats faces: loading states and error retry", () => {
  const render = async (props: Record<string, unknown>) => {
    const { createElement } = await import("react");
    const { renderToStaticMarkup } = await import("react-dom/server");
    const StatsCards = (await import("./StatsCards")).default;
    return renderToStaticMarkup(createElement(StatsCards as never, props));
  };
  it("loading pre-flight STATES itself (aria-busy Loading…) — never a silent skeleton", async () => {
    const html = await render({ data: null, error: null, loading: true });
    expect(html).toContain("stats-loading");
    expect(html).toContain("Loading…");
    expect(html).toContain("aria-busy=\"true\"");
    // and it still claims nothing: no fake-zero note anywhere new
    expect(html).not.toContain("0 of 0");
  });
  it("loaded data + a refetch does NOT stamp the pre-flight line", async () => {
    const html = await render({ data: full, error: null, loading: true });
    expect(html).not.toContain("stats-loading");
  });
  it("error + onRetry -> the stated failure carries a Retry affordance", async () => {
    const html = await render({ data: null, error: "boom", onRetry: () => {}, loading: false });
    expect(html).toContain("Stats failed to load");
    expect(html).toContain("stats-retry");
    expect(html).toContain("Retry");
  });
  it("error WITHOUT onRetry keeps the byte-equal sentence alone (no dead affordance)", async () => {
    const html = await render({ data: null, error: "boom", loading: false });
    expect(html).toContain("Stats failed to load: boom — the dashboard below honestly shows Not available.");
    expect(html).not.toContain("stats-retry");
  });
});

