// trendModel.test.ts — v0.0.8 T5 pins for the PURE trends transform behind
// views/TrendChart.tsx (RED-first per plan Task 5 Step 1), UPDATED by the
// v0.0.8 V-T blade per design §7.5a OWNER ruling (trend-connect): the
// count series rides TRUE zeros (no nulls from the backend at all), a
// null is bridged VISUALLY by a dashed segment between the adjacent real
// points — never left broken, never zero-filled. Pin renewals carry a
// per-pin reason comment. The chart axis math's classic killers stay
// pinned here: empty buckets, a single bucket, all-null buckets and
// all-zero buckets must never emit NaN/Infinity, and a 0 stays a real
// point ON the baseline — the null-vs-zero distinction moves from
// "gap in the line" to "dashed bridge vs filled dot".
import { describe, expect, it } from "vitest";
import type { TrendBucket, TrendsFace } from "./api";
import { trendChartModel, niceCeil, bucketLabel } from "./trendModel";

const b = (over: Partial<TrendBucket> & { ts: string }): TrendBucket => ({
  runs_n: null, failed_n: null, tool_calls: null,
  tokens_in: null, tokens_out: null, ...over,
});

const finite = (m: ReturnType<typeof trendChartModel>) => {
  for (const s of m.series) {
    for (const p of s.points) {
      expect(Number.isFinite(p.x), `${s.key} x finite`).toBe(true);
      if (p.y !== null) expect(Number.isFinite(p.y), `${s.key} y finite`).toBe(true);
    }
    for (const seg of s.segments) for (const p of seg) {
      expect(Number.isFinite(p.x) && Number.isFinite(p.y)).toBe(true);
    }
  }
  for (const t of m.xTicks) expect(Number.isFinite(t.x)).toBe(true);
  for (const t of m.yTicks) expect(Number.isFinite(t.y)).toBe(true);
};

describe("trendChartModel — degenerations never divide by zero", () => {
  it("undefined / null trends -> empty model, no ticks, no NaN", () => {
    for (const input of [undefined, null, { granularity: "hour", buckets: [] } as TrendsFace]) {
      const m = trendChartModel(input);
      expect(m.empty).toBe(true);
      expect(m.bucketCount).toBe(0);
      expect(m.xTicks).toEqual([]);
      expect(m.yTicks).toEqual([]);
      expect(m.yMax).toBe(1);
      finite(m);
    }
  });

  it("SINGLE bucket -> centered x, one segment of one point, finite", () => {
    const m = trendChartModel({
      granularity: "day",
      buckets: [b({ ts: "2026-12-01T00:00:00+00:00", runs_n: 3, tool_calls: 7 })],
    });
    expect(m.empty).toBe(false);
    expect(m.bucketCount).toBe(1);
    const cx = m.plot.left + (m.plot.right - m.plot.left) / 2;
    for (const s of m.series) for (const p of s.points) expect(p.x).toBe(cx);
    const runs = m.series.find((s) => s.key === "runs_n")!;
    expect(runs.segments).toHaveLength(1);
    expect(runs.segments[0]).toHaveLength(1);
    expect(m.xTicks).toHaveLength(1);
    finite(m);
  });

  it("ALL-NULL buckets -> no segments, no bridges, hasData false, finite x", () => {
    // V-T renewal: bridges were born with the ruling; an all-null series
    // has NO real endpoints to connect, so BOTH face lists stay empty —
    // a bridge into nowhere would draw an unseen claim.
    const m = trendChartModel({
      granularity: "hour",
      buckets: Array.from({ length: 4 }, (_, i) =>
        b({ ts: `2026-12-01T0${i}:00:00+00:00` })),
    });
    expect(m.empty).toBe(false);
    for (const s of m.series) {
      expect(s.hasData).toBe(false);
      expect(s.segments).toEqual([]);
      expect(s.bridges).toEqual([]);
      expect(s.points.every((p) => p.y === null)).toBe(true);
    }
    expect(m.yMax).toBe(1); // no observed max -> safe floor, never 0-division
    finite(m);
  });

  it("ALL-ZERO buckets -> yMax 1, points sit ON the baseline (zeros are real)", () => {
    const m = trendChartModel({
      granularity: "day",
      buckets: [0, 1, 2].map((i) => b({
        ts: `2026-12-0${i + 1}T00:00:00+00:00`,
        runs_n: 0, failed_n: 0, tool_calls: 0,
      })),
    });
    expect(m.yMax).toBe(1);
    const runs = m.series.find((s) => s.key === "runs_n")!;
    expect(runs.hasData).toBe(true);
    expect(runs.segments).toHaveLength(1);
    for (const p of runs.segments[0]) expect(p.y).toBe(m.baselineY);
    finite(m);
  });

  it("niceCeil: 1/2/5 ladder + floor 1 (the only scale ladder the axis uses)", () => {
    expect(niceCeil(0)).toBe(1);
    expect(niceCeil(1)).toBe(1);
    expect(niceCeil(3)).toBe(5);
    expect(niceCeil(8)).toBe(10);
    expect(niceCeil(12)).toBe(20);
    expect(niceCeil(480000)).toBe(500000);
  });
});

describe("trendChartModel — §7.5a: true zeros, bridges, and the null ledger", () => {
  const mixed = trendChartModel({
    granularity: "day",
    buckets: [
      b({ ts: "2026-12-01T00:00:00+00:00", runs_n: 2, tool_calls: 4 }),
      b({ ts: "2026-12-02T00:00:00+00:00", runs_n: 0, tool_calls: 0 }),
      b({ ts: "2026-12-03T00:00:00+00:00" }), // legacy face: every value null
      b({ ts: "2026-12-04T00:00:00+00:00", runs_n: 3, tool_calls: 9 }),
    ],
  });

  it("a null BREAKS the SOLID segments but the line CONTINUES via a bridge", () => {
    // RENEWED (was "segments split, never bridged"): §7.5a rules the
    // trend VISUALLY CONTINUOUS — "how can you call it a Trend if it's not connected". Solid segments
    // stay the observed-only runs (a solid stroke across a null would
    // claim data that was never seen); the null stretch is carried by
    // exactly ONE dashed bridge joining the adjacent REAL points.
    const runs = mixed.series.find((s) => s.key === "runs_n")!;
    expect(runs.segments).toHaveLength(2);
    expect(runs.segments[0]).toHaveLength(2);
    expect(runs.segments[1]).toHaveLength(1);
    expect(runs.bridges).toHaveLength(1);
    const br = runs.bridges[0];
    expect(br.fromIndex).toBe(1);   // last real point BEFORE the gap
    expect(br.toIndex).toBe(3);     // first real point AFTER the gap
    expect(br.x1).toBe(runs.points[1].x);
    expect(br.y1).toBe(runs.points[1].y);
    expect(br.x2).toBe(runs.points[3].x);
    expect(br.y2).toBe(runs.points[3].y);
    finite(mixed);
  });

  it("a null-at-the-edge series bridges nothing (no claim into nowhere)", () => {
    const edge = trendChartModel({
      granularity: "day",
      buckets: [
        b({ ts: "2026-12-03T00:00:00+00:00" }),
        b({ ts: "2026-12-04T00:00:00+00:00", tokens_in: 5 }),
        b({ ts: "2026-12-05T00:00:00+00:00", tokens_in: 8 }),
      ],
    });
    const tin = edge.series.find((s) => s.key === "tokens_in")!;
    expect(tin.bridges).toEqual([]);
    expect(tin.segments).toHaveLength(1);
    expect(tin.segments[0]).toHaveLength(2);
  });

  it("null bucket point has y === null; zero bucket has y === baselineY", () => {
    const runs = mixed.series.find((s) => s.key === "runs_n")!;
    expect(runs.points[2].y).toBeNull();
    expect(runs.points[1].y).toBe(mixed.baselineY);
    expect(runs.points[2].v).toBeNull();
    expect(runs.points[1].v).toBe(0);
  });

  it("an all-null token series reports hasData false -> honest legend line", () => {
    for (const key of ["tokens_in", "tokens_out"] as const) {
      const s = mixed.series.find((x) => x.key === key)!;
      expect(s.hasData).toBe(false);
      expect(s.points.every((p) => p.v === null)).toBe(true);
    }
  });

  it("granularity passes through VERBATIM (label is the view's map, not math)", () => {
    expect(mixed.granularity).toBe("day");
    expect(trendChartModel({ granularity: "hour", buckets: [b({ ts: "2026-12-01T05:00:00+00:00", runs_n: 1 })] }).granularity)
      .toBe("hour");
  });

  it("bucket labels: day = MM-DD, hour = MM-DD HH:00 (string ops, no clock math)", () => {
    expect(bucketLabel("2026-12-01T00:00:00+00:00", "day")).toBe("12-01");
    expect(bucketLabel("2026-12-01T13:00:00+00:00", "hour")).toBe("12-01 13:00");
  });

  it("x ticks stay <= 8 and ALWAYS include the last bucket", () => {
    const many = trendChartModel({
      granularity: "day",
      buckets: Array.from({ length: 30 }, (_, i) =>
        b({ ts: `2026-11-${String(i + 1).padStart(2, "0")}T00:00:00+00:00`, runs_n: i })),
    });
    expect(many.xTicks.length).toBeLessThanOrEqual(8);
    expect(many.xTicks.at(-1)!.label).toBe("11-30");
    finite(many);
  });

  it("the three count series share ONE scale: the global max sits on top", () => {
    const pts = mixed.series.flatMap((s) => s.points.filter((p) => p.y !== null));
    const top = Math.min(...pts.map((p) => p.y!));
    const atTop = pts.find((p) => p.y === top)!;
    const globalMax = Math.max(...pts.map((p) => p.v!));
    expect(atTop.v).toBe(globalMax);          // the highest pixel == the biggest count
    expect(globalMax).toBeLessThanOrEqual(mixed.yMax);
    expect(mixed.yTicks.at(-1)!.y).toBe(mixed.plot.top);
    void top;
  });
});

// ---- v0.0.8 V4b — VT-I-1: the runs-cohort ledger halves ----------------
// trends.unbucketed_runs (present iff > 0) has a UI face now; the model
// exposes it plus the bucket-side sum so the view stays thin. MUTATION
// KNIFE: dropping unbucketedRuns from the model kills the named test.
describe("v0.0.8 V4b — cohort ledger: unbucketedRuns + runsInBuckets", () => {
  it("key present -> the count rides through VERBATIM; sum closes over true-zero buckets", () => {
    const m = trendChartModel({
      granularity: "day",
      buckets: [
        b({ ts: "2026-11-01T00:00:00+00:00", runs_n: 4 }),
        b({ ts: "2026-11-02T00:00:00+00:00", runs_n: 0 }),
        b({ ts: "2026-11-03T00:00:00+00:00", runs_n: 2 }),
      ],
      unbucketed_runs: 3,
    });
    expect(m.unbucketedRuns).toBe(3);
    expect(m.runsInBuckets).toBe(6);            // 4 + 0 + 2 — the TRUE zero adds
  });
  it("key absent -> null: the view must say NOTHING about unbucketed runs", () => {
    const m = trendChartModel({ granularity: "day", buckets: [b({ ts: "2026-11-01T00:00:00+00:00", runs_n: 1 })] });
    expect(m.unbucketedRuns).toBeNull();
    expect(m.runsInBuckets).toBe(1);
  });
  it("legacy payload (null runs_n) -> runsInBuckets goes null, never an under-claim sum", () => {
    const m = trendChartModel({
      granularity: "day",
      buckets: [
        b({ ts: "2026-11-01T00:00:00+00:00", runs_n: 4 }),
        b({ ts: "2026-11-02T00:00:00+00:00", runs_n: null }),
      ],
      unbucketed_runs: 1,
    });
    expect(m.runsInBuckets).toBeNull();         // a partial sum would lie
    expect(m.unbucketedRuns).toBe(1);            // the server's own number still rides
  });
});

// ---- v0.0.8 V4b carry (V4a-N-2): the FAILED-side symmetric ledger -------
describe("V4b carry V4a-N-2 — unbucketedFailedRuns + failedInBuckets", () => {
  it("key present -> VERBATIM; sum over true-zero failed buckets", () => {
    const m = trendChartModel({
      granularity: "day",
      buckets: [
        b({ ts: "2026-11-01T00:00:00+00:00", runs_n: 4, failed_n: 2 }),
        b({ ts: "2026-11-02T00:00:00+00:00", runs_n: 0, failed_n: 0 }),
      ],
      unbucketed_runs: 3, unbucketed_failed_n: 1,
    });
    expect(m.unbucketedFailedRuns).toBe(1);
    expect(m.failedInBuckets).toBe(2);
    expect(m.unbucketedRuns).toBe(3);
    expect(m.runsInBuckets).toBe(4);
  });
  it("key absent -> null ledger half (absence == not asserted)", () => {
    const m = trendChartModel({
      granularity: "day",
      buckets: [b({ ts: "2026-11-01T00:00:00+00:00", runs_n: 1, failed_n: 1 })],
      unbucketed_runs: 1,
    });
    expect(m.unbucketedFailedRuns).toBeNull();
    expect(m.failedInBuckets).toBe(1);          // sum still real; no segment needs it
  });
  it("legacy null failed_n -> failedInBuckets null, the server number still rides", () => {
    const m = trendChartModel({
      granularity: "day",
      buckets: [b({ ts: "2026-11-01T00:00:00+00:00", failed_n: null })],
      unbucketed_failed_n: 2,
    });
    expect(m.failedInBuckets).toBeNull();
    expect(m.unbucketedFailedRuns).toBe(2);
  });
});
