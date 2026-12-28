// trendModel.ts — the PURE data transform behind views/TrendChart.tsx
// (repo pattern: pure model + thin view — the view stays thin, every number
// and coordinate is computed HERE and pinned by trendModel.test.ts).
//
// Input: the `trends` face (GET /stats). Output: everything the SVG needs
// — axis scales, tick labels and per-series point/segment geometry. Zero
// chart libraries: the chart is original inline SVG, coordinates computed in
// code (vector-illustration convention).
//
// Honesty law (per-pin reasons in trendModel.test.ts):
//   * a 0 bucket value == observed zero — a filled point ON the baseline
//     (the backend now ships TRUE zeros for every bucket of the count
//     series — an empty window bucket genuinely started nothing).
//   * a null bucket value == NO observation of that quantity in the
//     bucket (legacy count payloads + the token series, whose history
//     before the zero-fill amendment is honestly all-null). The line stays VISUALLY
//     CONTINUOUS: adjacent real points ride a DASHED BRIDGE segment —
//     visual continuity, NEVER data continuity. A null is never drawn
//     as a point and never zero-filled; the hollow gap-ring is
//     RETIRED (the bridge plus its labelled hover carries the gap).
//   * the granularity word comes from the API field, never inferred here.
//
// Division-safety law (classic axis killer, pinned): every emitted
// coordinate is finite for EVERY input degeneration — empty buckets [],
// a single bucket, all-null buckets, all-zero buckets. The model never
// divides by (n - 1) or by max without a guard.

import type { TrendBucket, TrendsFace } from "./api";

export interface TrendPoint {
  x: number;
  /** null == NO observation in this bucket (never drawn as a
   *  point; a bridge may span it). A 0 is a real observed zero. */
  y: number | null;
  /** raw bucket value (null | number) — the view's title text source. */
  v: number | null;
}

/** One dashed BRIDGE across an unobserved stretch — from the
 *  LAST real point before the gap to the FIRST real point after it.
 *  fromIndex/toIndex are BUCKET indices: the view renders the hover
 *  title from their labels (the interpolated range — visual only).
 *  A gap touching the series edge (leading/trailing nulls) has no real
 *  neighbour on one side and therefore NO bridge — nothing to connect. */
export interface TrendBridge {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  fromIndex: number;
  toIndex: number;
}

export interface TrendSeriesModel {
  key: keyof TrendBucket;
  label: string;
  /** which y-axis this series rides — count series left, token series right. */
  axis: "left" | "right";
  /** tokens.css variable the stroke/fill rides (never a hex literal). */
  colorVar: string;
  /** (anchor legend law): the runs series is the ONE area-filled line;
   *  a null dash = solid stroke, a non-null dash = the dashed second
   *  series treatment. Style metadata only — never a value source. */
  showArea: boolean;
  dash: string | null;
  points: TrendPoint[];
  /** maximal runs of consecutive non-null points — the SOLID line pieces.
   *  a null no longer BREAKS the visible line (the bridges below
   *  carry the connection); segments stay the observed-only runs so the
   *  view never paints a solid claim across an unobserved bucket. */
  segments: { x: number; y: number }[][];
  /** The dashed bridges straddling null runs (see above). */
  bridges: TrendBridge[];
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
  /** nice-rounded LEFT (count) axis ceiling, always >= 1 so y-scaling never divides by 0. */
  yMax: number;
  /** nice-rounded RIGHT (token) axis ceiling. */
  yMaxRight: number;
  yTicks: { y: number; label: string }[];
  yTicksRight: { y: number; label: string }[];
  xTicks: TrendAxisTick[];
  series: TrendSeriesModel[];
  /** buckets.length === 0 — the honest empty line, drawn instead of axes. */
  empty: boolean;
  /** baseline y (value 0) — where observed zeros sit. */
  baselineY: number;
  /** The cohort ledger. unbucketedRuns is the
   *  server's optional key (present iff > 0); null == not asserted
   *  (older server OR no unbucketable starts) -> the view says nothing. */
  unbucketedRuns: number | null;
  /** sum of the NUMERIC runs_n buckets. null when any bucket carries a
   *  null count (legacy pre-zero-fill payload) — the ledger half would be a
   *  lie then, so the view renders only the server's own number. */
  runsInBuckets: number | null;
  /** The symmetric ledger: the FAILED half.
   *  unbucketedFailedRuns rides trends.unbucketed_failed_n (present iff
   *  > 0, subset of unbucketedRuns); failedInBuckets sums the numeric
   *  failed_n buckets, null under the same legacy-null guard. */
  unbucketedFailedRuns: number | null;
  failedInBuckets: number | null;
}

export const CHART_W = 760;
export const CHART_H = 240;
const PAD = { left: 48, right: 44, top: 16, bottom: 36 };

// Series list (declaration order == legend order). The three count
// series always render when data exists; the token series ride the
// usage facts — pre-amendment history is honestly all-null (absent != 0).
const SERIES: Array<{ key: keyof TrendBucket; label: string; colorVar: string;
                      axis: "left" | "right"; showArea?: boolean; dash?: string }> = [
  { key: "runs_n", label: "Runs started", colorVar: "var(--color-accent)", axis: "left", showArea: true },
  { key: "failed_n", label: "Failed", colorVar: "var(--color-error)", axis: "left", dash: "5 4" },
  { key: "tool_calls", label: "Tool calls", colorVar: "var(--color-info)", axis: "left" },
  { key: "tokens_in", label: "Tokens in", colorVar: "var(--color-success)", axis: "right" },
  { key: "tokens_out", label: "Tokens out", colorVar: "var(--color-muted-purple)", axis: "right" },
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

  // x: buckets are CONTIGUOUS equal-width intervals (the law ships every
  // bucket in range), so index spacing IS time-linear. A single bucket
  // centers (never divides by n-1 == 0).
  const xAt = (i: number): number =>
    n <= 1 ? PAD.left + plotW / 2 : PAD.left + (i * plotW) / (n - 1);

  // Dual axis: the three count series share the LEFT scale; the two token
  // series ride a separate RIGHT scale. Tokens are a different unit and
  // their magnitude must not flatten the count lines onto the baseline.
  let maxLeft = 0;
  let maxRight = 0;
  for (const b of buckets) {
    for (const s of SERIES) {
      const v = (b as unknown as Record<string, unknown>)[s.key];
      if (!isNum(v)) continue;
      if (s.axis === "left") maxLeft = Math.max(maxLeft, v);
      else maxRight = Math.max(maxRight, v);
    }
  }
  const yMax = niceCeil(maxLeft);        // left (count) axis — keeps the field
  const yMaxRight = niceCeil(maxRight);  // right (token) axis
  const yAtLeft = (v: number): number =>
    PAD.top + plotH * (1 - v / yMax); // yMax >= 1 always — no 0 division
  const yAtRight = (v: number): number =>
    PAD.top + plotH * (1 - v / yMaxRight);
  const yAtFor = (axis: "left" | "right") => (axis === "left" ? yAtLeft : yAtRight);

  const series: TrendSeriesModel[] = SERIES.map((s) => {
    const points: TrendPoint[] = buckets.map((b, i) => {
      const v = (b as unknown as Record<string, unknown>)[s.key];
      return { x: xAt(i), y: isNum(v) ? yAtFor(s.axis)(v) : null, v: isNum(v) ? v : null };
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
    // bridges: connect each null run's REAL neighbours. Only
    // interior gaps bridge (an edge gap has no neighbour on one side —
    // inventing a bridge into nowhere would draw an unseen claim).
    const bridges: TrendBridge[] = [];
    let lastReal = -1;
    for (let i = 0; i < points.length; i++) {
      if (points[i].y !== null) {
        if (lastReal >= 0 && i - lastReal > 1) {
          bridges.push({ x1: points[lastReal].x, y1: points[lastReal].y!,
                         x2: points[i].x, y2: points[i].y!,
                         fromIndex: lastReal, toIndex: i });
        }
        lastReal = i;
      }
    }
    return { key: s.key, label: s.label, colorVar: s.colorVar, axis: s.axis,
             showArea: s.showArea === true, dash: s.dash ?? null,
             points, segments, bridges,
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
    ? [0, yMax / 2, yMax].map((v) => ({ y: yAtLeft(v), label: tickLabel(v) }))
    : [];
  const yTicksRight = n > 0 && maxRight > 0
    ? [0, yMaxRight / 2, yMaxRight].map((v) => ({ y: yAtRight(v), label: tickLabel(v) }))
    : [];

  // the runs-cohort ledger halves, computed HERE so the
  // view stays thin. runsInBuckets only sums when EVERY bucket is a
  // number (true-zero law); a legacy null count makes the sum an
  // under-claim, so it goes null and the view renders the bare ledger.
  const unbucketed = trends?.unbucketed_runs;
  const unbucketedRuns = isNum(unbucketed) ? unbucketed : null;
  const runsInBuckets = buckets.every((b) => isNum(b.runs_n))
    ? buckets.reduce((a, b) => a + (b.runs_n as number), 0)
    : null;
  // V4a symmetric ledger (V4b carry V4a-N-2): the failed half, same
  // presence + legacy-null laws as the runs half.
  const unbucketedFailed = trends?.unbucketed_failed_n;
  const unbucketedFailedRuns = isNum(unbucketedFailed) ? unbucketedFailed : null;
  const failedInBuckets = buckets.every((b) => isNum(b.failed_n))
    ? buckets.reduce((a, b) => a + (b.failed_n as number), 0)
    : null;

  return {
    width: CHART_W,
    height: CHART_H,
    plot: { left: PAD.left, top: PAD.top, right: CHART_W - PAD.right, bottom: baselineY },
    bucketCount: n,
    granularity,
    yMax,
    yMaxRight,
    yTicks,
    yTicksRight,
    xTicks,
    series,
    empty: n === 0,
    baselineY,
    unbucketedRuns,
    runsInBuckets,
    unbucketedFailedRuns,
    failedInBuckets,
  };
}
