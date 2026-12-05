// trendModel.ts — v0.0.8 T5 PURE data transform behind views/TrendChart.tsx
// (repo pattern: stepsModel/outcomeModel — the view stays thin, every number
// and coordinate is computed HERE and pinned by trendModel.test.ts).
//
// Input: the T2 `trends` face (GET /stats). Output: everything the SVG needs
// — axis scales, tick labels and per-series point/segment geometry. Zero
// chart libraries: the chart is original inline SVG, coordinates computed in
// code (vector-illustration convention).
//
// Honesty law (T2 face contract, binding for the RENDER):
//   * a null bucket value == carrier-less — NO observation happened in that
//     bucket. It renders as a GAP in the line + a hollow gap marker; it is
//     NEVER joined across and NEVER a zero.
//   * a 0 bucket value == observed zero — a filled point sitting ON the
//     baseline. Zero and gap must stay visually distinct (brief directive 9).
//   * the granularity word comes from the API field, never inferred here.
//
// Division-safety law (classic axis killer, pinned): every emitted
// coordinate is finite for EVERY input degeneration — empty buckets [],
// a single bucket, all-null buckets, all-zero buckets. The model never
// divides by (n - 1) or by max without a guard.

import type { TrendBucket, TrendsFace } from "./api";

export interface TrendPoint {
  x: number;
  /** null == carrier-less bucket: no y coordinate exists for it. */
  y: number | null;
  /** raw bucket value (null | number) — the view's title text source. */
  v: number | null;
}

export interface TrendSeriesModel {
  key: keyof TrendBucket;
  label: string;
  /** tokens.css variable the stroke/fill rides (never a hex literal). */
  colorVar: string;
  /** R2 (anchor legend law): the runs series is the ONE area-filled line;
   *  a null dash = solid stroke, a non-null dash = the dashed second
   *  series treatment. Style metadata only — never a value source. */
  showArea: boolean;
  dash: string | null;
  points: TrendPoint[];
  /** maximal runs of consecutive non-null points — a null breaks the
   *  polyline; segments are never bridged across a carrier-less bucket. */
  segments: { x: number; y: number }[][];
  /** all buckets null -> the series draws nothing and says why. */
  hasData: boolean;
}

export interface TrendAxisTick {
  x: number;
  label: string;
}

export interface TrendChartModel {
  /** view box, hand-computed; the SVG carries no responsive magic. */
  width: number;
  height: number;
  plot: { left: number; top: number; right: number; bottom: number };
  bucketCount: number;
  /** hour | day — VERBATIM from the API field (the label maps it at render). */
  granularity: "hour" | "day";
  /** nice-rounded axis ceiling, always >= 1 so y-scaling never divides by 0. */
  yMax: number;
  yTicks: { y: number; label: string }[];
  xTicks: TrendAxisTick[];
  series: TrendSeriesModel[];
  /** buckets.length === 0 — the honest empty line, drawn instead of axes. */
  empty: boolean;
  /** baseline y (value 0) — where observed zeros sit. */
  baselineY: number;
}

export const CHART_W = 760;
export const CHART_H = 240;
const PAD = { left: 48, right: 16, top: 16, bottom: 36 };

// Series roster (declaration order == legend order). The three count
// series always render when data exists; the token series ride the T1
// usage facts — pre-v0.0.8 history is honestly all-null (absent != 0).
const SERIES: Array<{ key: keyof TrendBucket; label: string; colorVar: string;
                      showArea?: boolean; dash?: string }> = [
  { key: "runs_n", label: "Runs started", colorVar: "var(--color-accent)", showArea: true },
  { key: "failed_n", label: "Failed", colorVar: "var(--color-error)", dash: "5 4" },
  { key: "tool_calls", label: "Tool calls", colorVar: "var(--color-info)" },
  { key: "tokens_in", label: "Tokens in", colorVar: "var(--color-success)" },
  { key: "tokens_out", label: "Tokens out", colorVar: "var(--color-muted-purple)" },
];

function isNum(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}

/** round an observed max UP to 1/2/5 x 10^k, floor 1 — all-zero data gets
 *  yMax 1 so the baseline is still a real labeled tick, never 0/0. */
export function niceCeil(v: number): number {
  if (v <= 1) return 1;
  const exp = Math.floor(Math.log10(v));
  const base = Math.pow(10, exp);
  for (const m of [1, 2, 5, 10]) {
    if (v <= m * base) return m * base;
  }
  return 10 * base;
}

/** tick label: compact, no fake precision — integers plain, halves as .5. */
function tickLabel(v: number): string {
  return Number.isInteger(v) ? String(v) : v.toFixed(1);
}

/** bucket-start label from the UTC ISO ts string (string ops — the buckets
 *  arrive already floored; no clock math, no locale drift):
 *  day  -> "MM-DD", hour -> "MM-DD HH:00". */
export function bucketLabel(ts: string, granularity: "hour" | "day"): string {
  const date = ts.slice(5, 10);
  return granularity === "day" ? date : `${date} ${ts.slice(11, 13)}:00`;
}

export function trendChartModel(trends?: TrendsFace | null): TrendChartModel {
  const buckets = Array.isArray(trends?.buckets) ? trends!.buckets : [];
  const granularity: "hour" | "day" = trends?.granularity === "day" ? "day" : "hour";
  const n = buckets.length;
  const plotW = CHART_W - PAD.left - PAD.right;
  const plotH = CHART_H - PAD.top - PAD.bottom;
  const baselineY = PAD.top + plotH;

  // x: buckets are CONTIGUOUS equal-width intervals (the T2 law ships every
  // bucket in range), so index spacing IS time-linear. A single bucket
  // centers (never divides by n-1 == 0).
  const xAt = (i: number): number =>
    n <= 1 ? PAD.left + plotW / 2 : PAD.left + (i * plotW) / (n - 1);

  // yMax over EVERY non-null value of EVERY series (one shared scale —
  // the honest picture of relative magnitudes is the chart's whole point).
  let observedMax = 0;
  for (const b of buckets) {
    for (const s of SERIES) {
      const v = (b as unknown as Record<string, unknown>)[s.key];
      if (isNum(v) && v > observedMax) observedMax = v;
    }
  }
  const yMax = niceCeil(observedMax);
  const yAt = (v: number): number =>
    PAD.top + plotH * (1 - v / yMax); // yMax >= 1 always — no 0 division

  const series: TrendSeriesModel[] = SERIES.map((s) => {
    const points: TrendPoint[] = buckets.map((b, i) => {
      const v = (b as unknown as Record<string, unknown>)[s.key];
      return { x: xAt(i), y: isNum(v) ? yAt(v) : null, v: isNum(v) ? v : null };
    });
    const segments: { x: number; y: number }[][] = [];
    let run: { x: number; y: number }[] = [];
    for (const p of points) {
      if (p.y === null) {
        if (run.length) segments.push(run);
        run = [];
      } else {
        run.push({ x: p.x, y: p.y });
      }
    }
    if (run.length) segments.push(run);
    return { key: s.key, label: s.label, colorVar: s.colorVar,
             showArea: s.showArea === true, dash: s.dash ?? null,
             points, segments,
             hasData: points.some((p) => p.v !== null) };
  });

  // x ticks: at most 7 evenly spaced indices, always including the LAST
  // bucket (the freshest end of history matters most).
  const xTicks: TrendAxisTick[] = [];
  if (n > 0) {
    const stepIdx = Math.max(1, Math.ceil(n / 7));
    for (let i = 0; i < n; i += stepIdx) {
      xTicks.push({ x: xAt(i), label: bucketLabel(buckets[i].ts, granularity) });
    }
    const lastIdx = n - 1;
    if (lastIdx % stepIdx !== 0) {
      xTicks.push({ x: xAt(lastIdx), label: bucketLabel(buckets[lastIdx].ts, granularity) });
    }
  }

  // y ticks: 0, half, top — labels ride the nice max, never fake decimals.
  const yTicks = n > 0
    ? [0, yMax / 2, yMax].map((v) => ({ y: yAt(v), label: tickLabel(v) }))
    : [];

  return {
    width: CHART_W,
    height: CHART_H,
    plot: { left: PAD.left, top: PAD.top, right: CHART_W - PAD.right, bottom: baselineY },
    bucketCount: n,
    granularity,
    yMax,
    yTicks,
    xTicks,
    series,
    empty: n === 0,
    baselineY,
  };
}
