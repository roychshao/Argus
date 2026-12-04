// TrendChart.tsx — v0.0.8 T5 original inline-SVG trend chart. The view is
// THIN by law: every coordinate, segment and tick arrives from the pure
// trendModel.ts transform (vitest-pinned); this file only maps the model to
// SVG elements. Zero chart libraries (brief directive 9; vector-illustration
// convention — the geometry is computed in code, not configured).
//
// Null-vs-zero rendering (the T2 bucket contract made visible):
//   * carrier-less bucket  -> the polyline BREAKS at that x and a hollow
//     gap ring sits on the baseline; no bridge, no zero.
//   * observed zero        -> a filled dot sitting on the baseline.
// Colors ride tokens.css variables only (theme law; tokens.test.ts keeps
// hex literals out of views).
import type { TrendsFace } from "../api";
import type { TrendChartModel } from "../trendModel";
import { trendChartModel } from "../trendModel";

export const TREND_GRANULARITY_WORD: Record<"hour" | "day", string> = {
  hour: "by hour",
  day: "by day",
};

export function TrendChart({ trends }: { trends?: TrendsFace | null }) {
  const m: TrendChartModel = trendChartModel(trends);
  if (m.empty) {
    return (
      <div className="card p-4" data-testid="trend-chart">
        <div className="text-xs text-ink-soft">Trends</div>
        <p className="text-sm text-ink-soft mt-1">
          No events yet — nothing to plot.
        </p>
      </div>
    );
  }
  return (
    <div className="card p-4" data-testid="trend-chart">
      <div className="text-xs text-ink-soft">
        Trends — {m.bucketCount} {m.granularity === "day" ? "days" : "hours"}
      </div>
      <svg
        viewBox={`0 0 ${m.width} ${m.height}`}
        role="img"
        aria-label={`Trend chart — ${TREND_GRANULARITY_WORD[m.granularity]}`}
        className="w-full h-auto mt-2"
        data-testid="trend-svg"
      >
        {/* y grid + labels */}
        {m.yTicks.map((t) => (
          <g key={`y:${t.label}`}>
            <line x1={m.plot.left} x2={m.plot.right} y1={t.y} y2={t.y}
                  stroke="var(--color-border)" strokeWidth={1} />
            <text x={m.plot.left - 6} y={t.y + 3} textAnchor="end"
                  fontSize={10} fill="var(--color-ink-soft)">{t.label}</text>
          </g>
        ))}
        {/* x tick labels on the baseline */}
        {m.xTicks.map((t, i) => (
          <text key={`x:${i}`} x={t.x} y={m.plot.bottom + 14}
                textAnchor="middle" fontSize={10}
                fill="var(--color-ink-soft)">{t.label}</text>
        ))}
        {m.series.filter((s) => s.hasData).map((s) => (
          <g key={s.key as string} data-testid={`trend-series-${s.key}`}>
            {s.segments.map((seg, i) => (
              <polyline
                key={i}
                points={seg.map((p) => `${p.x},${p.y}`).join(" ")}
                fill="none" stroke={s.colorVar} strokeWidth={2}
              />
            ))}
            {s.points.map((p, i) =>
              p.y === null ? (
                // carrier-less: hollow gap ring ON the baseline
                <circle key={i} cx={p.x} cy={m.baselineY} r={3} fill="none"
                        stroke={s.colorVar} strokeWidth={1} strokeDasharray="2 2"
                        data-testid="trend-gap-marker">
                  <title>No events observed in this bucket</title>
                </circle>
              ) : (
                <circle key={i} cx={p.x} cy={p.y} r={2} fill={s.colorVar}>
                  <title>{`${s.label}: ${p.v}`}</title>
                </circle>
              ))}
          </g>
        ))}
      </svg>
      {/* legend — word labels, dual-coded line + name; a series whose
          buckets are ALL null is absent with a stated reason, not hidden */}
      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs">
        {m.series.map((s) => (
          <span key={s.key as string} className="inline-flex items-center gap-1.5">
            <span aria-hidden className="w-3 h-0.5 shrink-0"
                  style={{ background: s.hasData ? s.colorVar : "var(--color-border)" }} />
            <span className={s.hasData ? "text-ink" : "text-ink-soft"}>
              {s.label}
              {!s.hasData && " — no events observed in range"}
            </span>
          </span>
        ))}
        <span className="inline-flex items-center gap-1.5 text-ink-soft">
          <span aria-hidden className="w-2 h-2 shrink-0 rounded-full border border-dashed"
                style={{ borderColor: "var(--color-ink-soft)" }} />
          Hollow ring — bucket not observed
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
