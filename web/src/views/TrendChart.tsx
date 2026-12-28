// TrendChart.tsx — original inline-SVG trend chart,
// axis-complete face (mock-dashboard Trends panel):
//   * y ticks on DASHED gridlines + solid axis lines (baseline + y axis);
//   * x date labels under the baseline (trendModel ticks — <=8, always
//     including the last bucket);
//   * legend row: the runs series is the solid line + soft area fill, the
//     failed series the DASHED second line (styling metadata arrives from
//     trendModel — semantics unchanged, rendering added);
//   * per-point native title tooltips: "<bucket> · N runs · N failed"
//     (the mock's combined face; token/tool points keep "<label>: <v>");
//   * hover highlight via .ds-chart-dot (theme.css, append-only; the
//     global prefers-reduced-motion law zeroes its transition).
// The view is THIN by law: every coordinate, segment and tick arrives from
// the pure trendModel.ts transform (vitest-pinned); this file only maps
// the model to SVG elements. Zero chart libraries (brief directive 9).
//
// Null-vs-zero rendering — (per-pin reasons in TrendChart.test.ts):
//   * null bucket -> NO point is drawn and the line stays visually
//     CONTINUOUS via a DASHED BRIDGE between the adjacent real points;
//     hovering the bridge states the interpolated range — visual
//     continuity, never a data claim. The hollow gap-ring is retired:
//     counts arrive true-zero from the backend, and a token gap is
//     carried by the bridge instead of a baseline impostor.
//   * observed zero -> a filled dot sitting on the baseline (unchanged).
// Colors ride tokens.css variables only (theme law; tokens.test.ts keeps
// hex literals out of views).
import type { TrendsFace } from "../api";
import type { TrendChartModel } from "../trendModel";
import { trendChartModel, bucketLabel } from "../trendModel";
import { Tooltip } from "../components/Tooltip";

export const TREND_GRANULARITY_WORD: Record<"hour" | "day", string> = {
  hour: "by hour",
  day: "by day",
};

/** the cohort ledger LINE — pure text
 *  over the model's four halves, in the established "n | missing m"
 *  triplet shape, one " · " segment per cohort. A legacy null count
 *  drops that segment's bucket-side sum (an under-claim would lie); a
 *  key the server never asserted adds NO segment (absence == not
 *  asserted — nothing is invented, nothing silently vanishes). */
export function runsLedgerText(m: Pick<TrendChartModel,
  "runsInBuckets" | "unbucketedRuns" | "failedInBuckets" | "unbucketedFailedRuns">): string {
  const seg: string[] = [];
  if (m.unbucketedRuns !== null) {
    seg.push(m.runsInBuckets !== null
      ? `${m.runsInBuckets} runs in buckets | unbucketed ${m.unbucketedRuns}`
      : `unbucketed ${m.unbucketedRuns}`);
  }
  if (m.unbucketedFailedRuns !== null) {
    seg.push(m.failedInBuckets !== null
      ? `${m.failedInBuckets} failed in buckets | unbucketed failed ${m.unbucketedFailedRuns}`
      : `unbucketed failed ${m.unbucketedFailedRuns}`);
  }
  return seg.join(" · ");
}

export function TrendChart({ trends }: { trends?: TrendsFace | null }) {
  const m: TrendChartModel = trendChartModel(trends);
  const buckets = Array.isArray(trends?.buckets) ? trends!.buckets : [];
  // The anchor's combined per-day tooltip face: ts + the two run counts.
  // All values arrive VERBATIM from the buckets (null == not observed is
  // said out loud — never folded into a zero; the chart keeps this half of the
  // honesty law even though the backend now ships true-zero counts).
  const bucketTip = (i: number): string => {
    const b = buckets[i];
    const runs = b.runs_n === null ? "runs not observed" : `${b.runs_n} runs`;
    const failed = b.failed_n === null ? "failed not observed" : `${b.failed_n} failed`;
    return `${bucketLabel(b.ts, m.granularity)} · ${runs} · ${failed}`;
  };
  if (m.empty) {
    return (
      <div className="min-w-0" data-testid="trend-chart">
        <div className="ds-kpi-label">Trends</div>
        <p className="text-sm text-ink-soft mt-1">
          No events yet — nothing to plot.
        </p>
        {(m.unbucketedRuns !== null || m.unbucketedFailedRuns !== null) && (
          // defensive honesty (V4b): even with no buckets drawn, a server
          // that asserts unbucketed runs gets its ledger line — the count
          // must not vanish behind the empty face.
          <p className="ds-small mt-1" data-testid="trend-run-ledger">
            {runsLedgerText(m)}
          </p>
        )}
      </div>
    );
  }
  return (
    <div className="min-w-0" data-testid="trend-chart">
      <div className="ds-kpi-label">
        Trends — {m.bucketCount} {m.granularity === "day" ? "days" : "hours"}
      </div>
      <svg
        viewBox={`0 0 ${m.width} ${m.height}`}
        role="img"
        aria-label={`Trend chart — ${TREND_GRANULARITY_WORD[m.granularity]}`}
        className="w-full h-auto mt-2 block"
        data-testid="trend-svg"
      >
        {/* y gridlines (dashed) + tick labels on the ds scale */}
        {m.yTicks.map((t) => (
          <g key={`y:${t.label}`}>
            <line x1={m.plot.left} x2={m.plot.right} y1={t.y} y2={t.y}
                  stroke="var(--color-border)" strokeWidth={1} strokeDasharray="3 3" />
            <text x={m.plot.left - 6} y={t.y + 3} textAnchor="end"
                  fill="var(--color-ink-soft)" style={{ fontSize: "var(--text-th)" }}>
              {t.label}
            </text>
          </g>
        ))}
        {/* axis lines: the baseline and the y axis (anchor: solid ink-soft) */}
        <line x1={m.plot.left} x2={m.plot.right} y1={m.baselineY} y2={m.baselineY}
              stroke="var(--color-ink-soft)" strokeWidth={1} />
        <line x1={m.plot.left} x2={m.plot.left} y1={m.plot.top} y2={m.baselineY}
              stroke="var(--color-ink-soft)" strokeWidth={1} />
        {/* right y axis: the token series ride their own scale */}
        {m.yTicksRight.map((t) => (
          <text key={`yr:${t.label}`} x={m.plot.right + 6} y={t.y + 3} textAnchor="start"
                fill="var(--color-ink-soft)" style={{ fontSize: "var(--text-th)" }}>
            {t.label}
          </text>
        ))}
        <line x1={m.plot.right} x2={m.plot.right} y1={m.plot.top} y2={m.baselineY}
              stroke="var(--color-ink-soft)" strokeWidth={1} />
        {/* x date labels under the baseline */}
        {m.xTicks.map((t, i) => (
          <text key={`x:${i}`} x={t.x} y={m.plot.bottom + 14}
                textAnchor="middle" fill="var(--color-ink-soft)"
                style={{ fontSize: "var(--text-th)" }}>{t.label}</text>
        ))}
        {m.series.filter((s) => s.hasData).map((s) => (
          <g key={s.key as string} data-testid={`trend-series-${s.key}`}>
            {/* the anchor's one area fill, under the runs line only */}
            {s.showArea && s.segments.map((seg, i) => seg.length >= 2 && (
              <polygon key={`a:${i}`}
                       points={`${seg[0].x},${m.baselineY} ${seg.map((p) => `${p.x},${p.y}`).join(" ")} ${seg[seg.length - 1].x},${m.baselineY}`}
                       fill={s.colorVar} opacity={0.12} />
            ))}
            {s.segments.map((seg, i) => (
              <polyline
                key={i}
                points={seg.map((p) => `${p.x},${p.y}`).join(" ")}
                fill="none" stroke={s.colorVar} strokeWidth={s.showArea ? 1.6 : 2}
                {...(s.dash ? { strokeDasharray: s.dash } : {})}
              />
            ))}
            {/* the dashed BRIDGE — visual continuity across an
                unobserved stretch. It is a claim about the LINE, never
                about the DATA: the hover states the interpolated range
                and the fact that nothing was observed inside it. */}
            {s.bridges.map((br, i) => (
              <g key={`bridge:${i}`} data-testid="trend-bridge">
                <line x1={br.x1} y1={br.y1} x2={br.x2} y2={br.y2}
                      stroke={s.colorVar} strokeWidth={1.4}
                      strokeDasharray="3 4" opacity={0.65}>
                  <title>{`${bucketLabel(buckets[br.fromIndex].ts, m.granularity)} → ${bucketLabel(buckets[br.toIndex].ts, m.granularity)} — ${s.label}: interpolated bridge, nothing observed between`}</title>
                </line>
              </g>
            ))}
            {s.points.map((p, i) => p.y === null ? null : (
              // real value (zero included — it sits ON the baseline):
              // a filled dot; the null-bucket ring marker is retired,
              // the gap face is the bridge itself.
              <circle key={i} className="ds-chart-dot" cx={p.x} cy={p.y} r={2.4}
                      fill={s.colorVar} stroke={s.colorVar} strokeWidth={1.2}>
                <title>{s.key === "runs_n" || s.key === "failed_n"
                  ? bucketTip(i) : `${bucketLabel(buckets[i].ts, m.granularity)} · ${s.label} ${p.v}`}</title>
              </circle>
            ))}
          </g>
        ))}
      </svg>
      {/* the runs cohort is a CLOSED ledger — the server's
          optional unbucketed_runs (present iff > 0) rides the established
          n | missing triplet shape, so runs whose start cannot be
          bucketed never vanish silently from the trend's cohort. */}
      {(m.unbucketedRuns !== null || m.unbucketedFailedRuns !== null) && (
        <Tooltip text="Runs with no bucketable start event are counted on their own ledger line">
          <p className="ds-small mt-1" data-testid="trend-run-ledger">
            {runsLedgerText(m)}
          </p>
        </Tooltip>
      )}
      {/* legend — word labels, dual-coded line + name; a series whose
          buckets are ALL null is absent with a stated reason, not hidden */}
      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs" data-testid="trend-legend">
        {m.series.map((s) => (
          <span key={s.key as string} className="inline-flex items-center gap-1.5">
            <span aria-hidden className="w-3 h-0.5 shrink-0"
                  style={s.hasData
                    ? (s.dash
                        ? { borderTop: `2px dashed ${s.colorVar}`, height: 0 }
                        : { background: s.colorVar })
                    : { background: "var(--color-border)" }} />
            <span className={s.hasData ? "text-ink" : "text-ink-soft"}>
              {s.label}
              {!s.hasData && " — no events observed in range"}
            </span>
          </span>
        ))}
        <span className="inline-flex items-center gap-1.5 text-ink-soft">
          <span aria-hidden className="w-3 h-0.5 shrink-0"
                style={{ borderTop: "2px dashed var(--color-ink-soft)", height: 0 }} />
          Dashed bridge — nothing observed in between, visual continuity only
        </span>
        <span className="inline-flex items-center gap-1.5 text-ink-soft">
          <span aria-hidden className="w-1.5 h-1.5 shrink-0 rounded-full"
                style={{ background: "var(--color-ink-soft)" }} />
          Filled dot — observed value, zero sits on the baseline
        </span>
      </div>
    </div>
  );
}

export default TrendChart;
