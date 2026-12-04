// v0.0.4 T4 — Runs 頁統計卡 (design spec §4; F1 unblocked by the OWNER
// 12/01 amendment, /stats endpoint landed T3).
//
// ALL numbers flow from GET /api/v1/stats through the PURE model below —
// the frontend never carries a constant count (plan iron law; pinned by
// StatsCards.test.ts "anti-constant discipline"). Missing field -> the
// v0.0.3.1 "Not available" word (an absent fact is not a zero and not a
// skeleton forever); a present 0 renders as a true "0".
//
// Honesty surfaces the model MUST keep:
//   * by_status is the FOUR-bucket projection (done/failed/running/
//     unknown — R-T3-1 footnote); status is dual-coded (dot + word, never
//     color-only); the unknown chip rides the NEUTRAL tone.
//   * the duration card always footnotes its denominator ("<n> runs 計入")
//     — unterminated runs are excluded by the server, never estimated.
//   * the methodology mini-bar divides by totals.runs with a 0-division
//     guard (share null -> the segment renders as a badge, never NaN%).
//   * the demo banner keys off stats.synthetic_datasets ONLY (server-side
//     `demo:` prefix probe) — click unfolds the honest origin sentence.
//
// Layout (spec §4): one row of FOUR cards at >=1280px (xl breakpoint),
// two-column fold on narrow screens (grid-cols-2 @420px verified by the
// T4 shots); v0.0.7.1 T5 adds TWO more cards (驗證證據 / 基礎指標) on the
// same grid — six cards, still grid-cols-2 xl:grid-cols-4 (two wrap rows).
// Card chrome = the shared .card system.

import { useState } from "react";
import type { RunStatus, StatsResponse } from "../api";
import { methodologyTone } from "../runRow";
import { Badge, type BadgeTone } from "./shared";

export const NOT_AVAILABLE = "Not available";

export interface StatusCell {
  status: RunStatus;
  /** dual-coding half 1: the word label (never color-only). */
  label: string;
  /** null == field absent -> "Not available"; 0 is a REAL zero. */
  count: number | null;
  /** dual-coding half 2: the tokens.css tone (sole mapping table). */
  tone: BadgeTone;
}

export interface MethodologyCell {
  name: string;
  count: number | null;
  /** count / totals.runs, null when either side is missing or runs == 0
   *  (0-division guard — the bar segment falls back to equal width). */
  share: number | null;
}

/** v0.0.7.1 T5 — verification record tally cell (RECORDS, not runs). */
export interface VerificationCell {
  status: "passed" | "failed" | "partial" | "not_observed" | "not_applicable";
  label: string;
  /** null == field absent (old server) -> NOT_AVAILABLE, never 0-filled. */
  count: number | null;
  tone: BadgeTone;
}

/** v0.0.7.1 T5 — one metric line of the base-metrics card; every value
 *  arrives from the payload, the hint is the server-declared triplet
 *  (樣本 n｜缺 missing_n) — 每卡樣本數＋缺失率上UI (plan §5.1). */
export interface MetricRow {
  label: string;
  value: string;
  hint: string | null;
}

export interface StatsCardModel {
  kind: "total" | "status" | "duration" | "methodology" | "verification" | "metrics";
  label: string;
  /** every rendered number arrives here as a string derived from the
   *  payload; "Not available" is the ONLY filler. */
  value: string;
  hint?: string;
  statuses?: StatusCell[];
  segments?: MethodologyCell[];
  verifications?: VerificationCell[];
  rows?: MetricRow[];
}

export interface StatsViewModel {
  cards: StatsCardModel[];
  banner: { datasets: string[] } | null;
}

const STATUS_BUCKETS: Array<{ status: RunStatus; label: string; tone: BadgeTone }> = [
  { status: "done", label: "Completed", tone: "success" },
  { status: "failed", label: "Failed", tone: "error" },
  { status: "running", label: "Running", tone: "running" },
  // R-T3-1: the 4th bucket is real — neutral tone, never an alarm.
  { status: "unknown", label: "Unknown", tone: "neutral" },
];

function isNum(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}

/** avg ms -> readable span (same shape discipline as runRow.fmtDuration). */
function fmtDuration(ms: number): string {
  const s = ms / 1000;
  if (s < 90) return `${Math.max(1, Math.round(s))}s`;
  const m = s / 60;
  if (m < 90) return `${m.toFixed(m < 10 ? 1 : 0)}min`;
  return `${(m / 60).toFixed(1)}h`;
}

/** THE pure card model — tests import this directly (StatsCards.test.ts).
 *  data == null/undefined is the honest pre-flight/error state: four
 *  cards, every value "Not available", no banner claim either way. */
export function statsViewModel(
  data?: StatsResponse | null,
): StatsViewModel {
  const totals = data?.totals;
  const runs = isNum(totals?.runs) ? totals!.runs : null;

  const total: StatsCardModel = {
    kind: "total",
    label: "Total Runs",
    value: runs === null ? NOT_AVAILABLE : String(runs),
    hint: data?.window?.since && data?.window?.until
      ? `Window ${data.window.since.slice(0, 10)} → ${data.window.until.slice(0, 10)}`
      : undefined,
  };

  const byStatus = totals?.by_status as Record<string, unknown> | undefined;
  const statuses: StatusCell[] = STATUS_BUCKETS.map((b) => {
    const v = byStatus?.[b.status];
    return { status: b.status, label: b.label, tone: b.tone,
             count: isNum(v) ? v : null };
  });
  const statusSum = statuses.every((s) => s.count !== null)
    ? String(statuses.reduce((a, s) => a + (s.count ?? 0), 0))
    : NOT_AVAILABLE;

  const dur = data?.duration;
  const duration: StatsCardModel = {
    kind: "duration",
    label: "Average Duration",
    value: isNum(dur?.avg_ms) ? fmtDuration(dur!.avg_ms) : NOT_AVAILABLE,
    // denominator footnote ONLY when the server asserted a count (missing
    // object -> no fabricated number next to "runs 計入").
    hint: isNum(dur?.count) ? `${dur!.count} runs counted` : undefined,
  };

  let segments: MethodologyCell[] | undefined;
  let methValue: string;
  if (data?.by_methodology && typeof data.by_methodology === "object") {
    const entries = Object.entries(data.by_methodology).filter(([, n]) => isNum(n));
    segments = entries
      .sort((a, b) => (b[1] as number) - (a[1] as number) || (a[0] < b[0] ? -1 : 1))
      .map(([name, count]) => ({
        name,
        count: count as number,
        share: runs !== null && runs > 0 ? (count as number) / runs : null,
      }));
    // card headline: the corpus size the distribution splits (data-derived
    // fallback to the segment sum when totals is absent).
    methValue = String(runs ?? segments.reduce((a, s) => a + (s.count ?? 0), 0));
  } else {
    methValue = NOT_AVAILABLE;
  }
  const methodology: StatsCardModel = {
    kind: "methodology",
    label: "Methodology Distribution",
    value: methValue,
    segments,
  };

  // ---- v0.0.7.1 T5: 驗證證據 card + 基礎指標 card. Every number rides
  // the payload; absent key == NOT_AVAILABLE (0-fill forbidden — 缺資料
  // 不可當 0 law; a present 0 renders a true "0"). The triplet hints
  // (樣本 n｜缺 m) come from data.missing ONLY — never recomputed here.
  const VER_BUCKETS: Array<VerificationCell> = [
    { status: "passed", label: "Passed", tone: "success", count: null },
    { status: "failed", label: "Failed", tone: "error", count: null },
    { status: "partial", label: "Partial", tone: "info", count: null },
    { status: "not_observed", label: "Not observed", tone: "neutral", count: null },
    { status: "not_applicable", label: "Not applicable", tone: "neutral", count: null },
  ];
  const ver = data?.verification;
  const verCells: VerificationCell[] = VER_BUCKETS.map((b) => ({
    ...b,
    count: isNum(ver?.[b.status]) ? (ver![b.status] as number) : null,
  }));
  const verTriplet = data?.missing?.verification_records;
  const verification: StatsCardModel = {
    kind: "verification",
    label: "Verification Evidence",
    value: isNum(ver?.records_total) ? String(ver!.records_total) : NOT_AVAILABLE,
    // n runs 有記錄｜缺 m runs — ONLY when the server asserted both
    // halves; a missing object never fabricates the footnote.
    hint: isNum(verTriplet?.n) && isNum(verTriplet?.missing_n)
      ? `${verTriplet!.n} runs with records | missing ${verTriplet!.missing_n}`
      : undefined,
    verifications: verCells,
  };

  const tripHint = (k: string): string | null => {
    const t = data?.missing?.[k];
    return t && isNum(t.n) && isNum(t.missing_n)
      ? `sample ${t.n} | missing ${t.missing_n}` : null;
  };
  const tripValue = (k: string): string => {
    const t = data?.missing?.[k];
    if (!t) return NOT_AVAILABLE;              // old server: key absent
    if (isNum(t.value)) return String(t.value);
    return t.reason ?? NOT_AVAILABLE;          // null value + reason ==
  };                                          // honest 來源未提供 (token/cost)
  const avgStep = data?.avg_step_duration_ms;
  const metrics: StatsCardModel = {
    kind: "metrics",
    label: "Base Metrics",
    value: isNum(data?.tool_calls_total) ? String(data!.tool_calls_total)
                                         : NOT_AVAILABLE,
    hint: tripHint("tool_calls_total") ?? undefined,
    rows: [
      { label: "Tool calls", value: isNum(data?.tool_calls_total)
          ? String(data!.tool_calls_total) : NOT_AVAILABLE,
        hint: tripHint("tool_calls_total") },
      { label: "Rework — sequence recovery", value: isNum(data?.rework_count)
          ? String(data!.rework_count) : NOT_AVAILABLE,
        hint: tripHint("rework_count") },
      { label: "Avg step duration", value: isNum(avgStep) ? fmtDuration(avgStep!)
          : NOT_AVAILABLE,
        hint: tripHint("step_duration_ms") },
      { label: "Token", value: tripValue("token"),
        hint: tripHint("token") },
      { label: "Cost", value: tripValue("cost"), hint: tripHint("cost") },
    ],
  };

  const sd = data?.synthetic_datasets;
  const banner = Array.isArray(sd) && sd.length > 0 ? { datasets: sd } : null;

  return {
    cards: [
      total,
      { kind: "status", label: "Status", value: statusSum, statuses },
      duration,
      methodology,
      verification,
      metrics,
    ],
    banner,
  };
}

// ------------------------------------------------------------------ faces

function SyntheticBanner({ datasets }: { datasets: string[] }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="card p-3 border-warning/50" data-testid="synthetic-banner">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 text-sm text-ink w-full text-left"
      >
        <Badge tone="warning" title="synthetic data">
          <span className="min-w-0 whitespace-normal">Demo data — synthetic, through the normal import pipeline</span>
        </Badge>
        <span className="text-ink-soft">
          {datasets.length} demo datasets — click for the origin
        </span>
      </button>
      {open && (
        <div className="mt-2 text-xs text-ink-soft flex flex-col gap-1">
          <p>
            This store was seeded by <code className="font-mono">python -m argus.demo seed</code>
            {" "}: a realistic Hermes home is synthesized, then imported through the
            <b> front-door pipeline</b> — the same ingest door as any historical import.
            The product never auto-seeds at startup. Every event's provenance expands
            to the source line in the generated file.
          </p>
          <ul className="font-mono break-all">
            {datasets.map((d) => <li key={d}>{d}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}

export default function StatsCards({
  data, error,
}: { data?: StatsResponse | null; error?: string | null }) {
  // An error payload is the "field absent" case at the whole-request
  // level: the model renders its honest all-Not-available face
  // (data=null), the footnote states WHY — never a skeleton forever,
  // never zeros.
  const v = statsViewModel(error ? null : data);
  return (
    <div className="stats-cards flex flex-col gap-2" aria-label="Stats cards">
      {v.banner && <SyntheticBanner datasets={v.banner.datasets} />}
      {error && (
        <p className="text-xs text-ink-soft">
          Stats failed to load: {error} — the cards below honestly show Not available.
        </p>
      )}
      <div className="grid grid-cols-2 xl:grid-cols-4 gap-2">
        {v.cards.map((c) => (
          <div key={c.kind} className="card p-4 min-w-0" data-testid={`stats-card-${c.kind}`}>
            <div className="text-xs text-ink-soft">{c.label}</div>
            <div className="mt-1 text-xl font-semibold text-ink break-words">{c.value}</div>
            {c.hint && <div className="mt-0.5 text-xs text-ink-soft">{c.hint}</div>}
            {c.statuses && (
              <div className="mt-2 flex flex-wrap gap-x-2 gap-y-1">
                {c.statuses.map((s) => (
                  <Badge key={s.status} tone={s.tone} title={`${s.status}: ${s.count ?? NOT_AVAILABLE}`}>
                    <span className="min-w-0 whitespace-normal">
                      {s.label} {s.count === null ? NOT_AVAILABLE : s.count}
                    </span>
                  </Badge>
                ))}
              </div>
            )}
            {c.segments && (
              <div className="mt-2 flex flex-col gap-1">
                {/* stacked mini-bar; equal-width fallback when share is
                    null (no denominator -> no fake proportion) */}
                {c.segments.length > 0 && (
                  <div className="flex h-2 rounded overflow-hidden bg-surface-muted"
                       aria-hidden>
                    {c.segments.map((s) => (
                      <div key={s.name}
                           className={s.name === "superpowers" ? "bg-success"
                                 : s.name.startsWith("declared:") ? "bg-info"
                                 : "bg-neutral"}
                           style={{ width: `${(s.share ?? 1 / (c.segments!.length || 1)) * 100}%` }} />
                    ))}
                  </div>
                )}
                {c.segments.map((s) => (
                  <div key={s.name} className="flex items-center gap-1 text-xs min-w-0">
                    {/* legend label = identifier: single-line truncate-1;
                        full methodology name rides the Badge title (T1). */}
                    <Badge tone={methodologyTone(s.name)} title={s.name}>
                      <span className="font-mono truncate-1">
                        {s.name}
                      </span>
                    </Badge>
                    <span className="text-ink-soft">
                      {s.count === null ? NOT_AVAILABLE : s.count}
                      {s.share !== null && ` · ${Math.round(s.share * 100)}%`}
                    </span>
                  </div>
                ))}
                {c.segments.length === 0 && (
                  <span className="text-xs text-ink-soft">No runs yet — no distribution to show.</span>
                )}
              </div>
            )}
            {c.verifications && (
              <div className="mt-2 flex flex-wrap gap-x-2 gap-y-1">
                {c.verifications.map((s) => (
                  <Badge key={s.status} tone={s.tone} title={`${s.status}: ${s.count ?? NOT_AVAILABLE}`}>
                    <span className="min-w-0 whitespace-normal">
                      {s.label} {s.count === null ? NOT_AVAILABLE : s.count}
                    </span>
                  </Badge>
                ))}
              </div>
            )}
            {c.rows && (
              <div className="mt-2 flex flex-col gap-1">
                {c.rows.map((r) => (
                  <div key={r.label} className="text-xs min-w-0"
                       data-testid={`stats-row-${r.label}`}>
                    <span className="text-ink">{r.label} </span>
                    <span className="text-ink font-semibold">{r.value}</span>
                    {r.hint && (
                      <span className="text-ink-soft"> · {r.hint}</span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
