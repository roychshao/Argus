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
// T4 shots); v0.0.7.1 T5 adds TWO more cards (Verification Evidence /
// Base Metrics) on the same grid, and v0.0.8 T5 adds the Token & Cost
// card (seven) plus the analytics sections below the grid (by_tool
// table, worker perf cards, trends SVG chart, failure facets) — still
// grid-cols-2 xl:grid-cols-4 (wrapping rows). Card chrome = the shared
// .card system.

import { useState } from "react";
import type { RunStatus, StatsResponse, ToolPerfRow, WorkerPerfRow } from "../api";
import { methodologyTone } from "../runRow";
import TrendChart from "./TrendChart";
import FailureFacets from "./FailureFacets";
import { Badge, type BadgeTone } from "./shared";

export const NOT_AVAILABLE = "Not available";

// v0.0.8 T5 (brief directive 10): the tokens card's absent face is the ONE
// line, BYTE-EQUAL to query.py's TOKEN_COST_ABSENT_REASON constant —
// StatsCards.test.ts pins the equality against the backend source file.
// An absent token fact is never rendered as a 0 (honest absence).
export const TOKENS_ABSENT_LINE = "Source provided no token or cost data.";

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
  kind: "total" | "status" | "duration" | "methodology" | "verification" | "metrics" | "tokens";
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

  // ---- v0.0.8 T5: tokens card (T2 face + the T1/T2 twin-law totals).
  // Key absent == an older server -> one honest Not available line. Present
  // with zero usage runs == the single absent line, BYTE-EQUAL to the
  // backend constant — never a 0-fill. Present with usage == the server's
  // canonical grand total (missing.token.value; the face's four columns plus
  // cache_write feed it, per the openapi tokens description) and the field
  // rows, each null riding NOT_AVAILABLE (absent != 0).
  const tok = data?.tokens;
  let tokens: StatsCardModel;
  if (!tok || typeof tok !== "object") {
    tokens = { kind: "tokens", label: "Token & Cost", value: NOT_AVAILABLE };
  } else if (isNum(tok.n_runs_with_usage) && tok.n_runs_with_usage > 0) {
    const money = (v: number): string => `$${v >= 1 ? v.toFixed(2) : v.toFixed(4)}`;
    const tokRows: MetricRow[] = ([
      ["Input", tok.input], ["Output", tok.output],
      ["Cache read", tok.cache_read], ["Reasoning", tok.reasoning],
    ] as const).map(([label, v]) => ({
      label, value: isNum(v) ? String(v) : NOT_AVAILABLE, hint: null,
    }));
    if (isNum(tok.cost_actual)) {
      tokRows.push({ label: "Cost actual", value: money(tok.cost_actual), hint: null });
    }
    if (isNum(tok.cost_estimated)) {
      tokRows.push({ label: "Cost estimated", value: money(tok.cost_estimated), hint: null });
    }
    const grand = data?.missing?.token?.value;
    tokens = {
      kind: "tokens",
      label: "Token & Cost",
      value: isNum(grand) ? String(grand) : NOT_AVAILABLE,
      hint: `${tok.n_runs_with_usage} runs with usage | missing ${isNum(tok.missing_n) ? tok.missing_n : NOT_AVAILABLE}`,
      rows: tokRows,
    };
  } else {
    tokens = { kind: "tokens", label: "Token & Cost", value: TOKENS_ABSENT_LINE };
  }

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
      tokens,
    ],
    banner,
  };
}

// ---- v0.0.8 T5: the analytics extension model (by_tool table, worker
// perf cards). PURE: every number derives from the payload; a key absent
// == an older server that ships no such face -> null -> NO section at all
// (honest absence — an empty section would claim an observed nothing).

export interface ToolPerfCell {
  name: string;
  calls: number;
  ok_n: number;
  fail_n: number;
  /** calls - ok_n - fail_n: answered is the ONLY terminal state; pending
   *  is the third state, never folded into fail (absent != a failure). */
  pending_n: number;
  p50Text: string;
}

export interface WorkerPerfCell {
  fold: RunStatus;
  label: string;
  tone: BadgeTone;
  runs_n: number;
  p50Text: string;
  avgText: string;
}

export interface AnalyticsModel {
  tools: ToolPerfCell[] | null;
  workers: WorkerPerfCell[] | null;
}

export function analyticsModel(data?: StatsResponse | null): AnalyticsModel {
  let tools: ToolPerfCell[] | null = null;
  if (Array.isArray(data?.by_tool)) {
    tools = [...data!.by_tool]
      .sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0))
      .map((r: ToolPerfRow) => ({
        name: r.name,
        calls: isNum(r.calls) ? r.calls : 0,
        ok_n: isNum(r.ok_n) ? r.ok_n : 0,
        fail_n: isNum(r.fail_n) ? r.fail_n : 0,
        pending_n: (isNum(r.calls) ? r.calls : 0)
          - (isNum(r.ok_n) ? r.ok_n : 0)
          - (isNum(r.fail_n) ? r.fail_n : 0),
        p50Text: isNum(r.p50_ms) ? fmtDuration(r.p50_ms) : NOT_AVAILABLE,
      }));
  }
  let workers: WorkerPerfCell[] | null = null;
  if (Array.isArray(data?.worker_perf)) {
    workers = [...data!.worker_perf]
      .sort((a, b) => (a.status_fold < b.status_fold ? -1
        : a.status_fold > b.status_fold ? 1 : 0))
      .map((r: WorkerPerfRow) => {
        const bucket = STATUS_BUCKETS.find((b) => b.status === r.status_fold);
        return {
          fold: r.status_fold,
          label: bucket?.label ?? "Unknown",
          tone: bucket?.tone ?? "neutral",
          runs_n: isNum(r.runs_n) ? r.runs_n : 0,
          p50Text: isNum(r.p50_ms) ? fmtDuration(r.p50_ms) : NOT_AVAILABLE,
          avgText: isNum(r.avg_ms) ? fmtDuration(r.avg_ms) : NOT_AVAILABLE,
        };
      });
  }
  return { tools, workers };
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

// ------------------------------------------------- v0.0.8 T5 analytics faces

function ToolPerfTable({ rows }: { rows: ToolPerfCell[] }) {
  return (
    <div className="card p-4 min-w-0" data-testid="analytics-by-tool">
      <div className="text-xs text-ink-soft">
        Tool performance — {rows.length} tools
      </div>
      {rows.length === 0 && (
        <p className="text-sm text-ink-soft mt-1">No tool calls observed.</p>
      )}
      {rows.length > 0 && (
        <table className="mt-2 w-full text-xs min-w-0">
          <thead>
            <tr className="text-left text-ink-soft">
              <th scope="col">Tool</th>
              <th scope="col" className="text-right">Calls</th>
              <th scope="col" className="text-right">Ok</th>
              <th scope="col" className="text-right">Failed</th>
              <th scope="col" className="text-right">Unanswered</th>
              <th scope="col" className="text-right">P50</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.name} data-testid={`by-tool-row-${r.name}`}>
                <td className="font-mono truncate-1 max-w-[22ch]" title={r.name}>{r.name}</td>
                <td className="text-right text-ink">{r.calls}</td>
                <td className="text-right text-ink">{r.ok_n}</td>
                <td className="text-right text-ink">{r.fail_n}</td>
                <td className="text-right text-ink-soft" title="Calls no result has answered yet — a third state, never a failure">
                  {r.pending_n}
                </td>
                <td className="text-right text-ink-soft">{r.p50Text}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function WorkerPerfCards({ cells }: { cells: WorkerPerfCell[] }) {
  return (
    <div className="card p-4 min-w-0" data-testid="analytics-worker-perf">
      <div className="text-xs text-ink-soft"
             title="Worker streams only — the run's own main stream is counted by the Status card">
        Worker performance — {cells.reduce((a, c) => a + c.runs_n, 0)} streams
      </div>
      {cells.length === 0 && (
        <p className="text-sm text-ink-soft mt-1">No delegated worker streams observed.</p>
      )}
      <div className="mt-2 grid grid-cols-2 gap-2">
        {cells.map((c) => (
          <div key={c.fold} className="band-muted rounded p-2 min-w-0"
               data-testid={`worker-fold-${c.fold}`}>
            <Badge tone={c.tone} title={`status_fold: ${c.fold}`}>
              <span className="min-w-0 whitespace-normal">{c.label}</span>
            </Badge>
            <div className="mt-1 text-xl font-semibold text-ink">{c.runs_n}</div>
            <div className="text-xs text-ink-soft">P50 {c.p50Text} · avg {c.avgText}</div>
          </div>
        ))}
      </div>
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
  const a = analyticsModel(error ? null : data);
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
      {/* v0.0.8 T5 analytics extension — sections appear ONLY when the
          server ships the face (key absent == older server == honest
          silence, never an empty section claiming an observed nothing).
          Corpus-wide expansion honesty: these faces carry no event ids,
          so no number here offers a click-to-events expansion — the drill
          path stays where anchors exist (run detail, evidence rows). */}
      {(a.tools !== null || a.workers !== null) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-2 min-w-0">
          {a.tools !== null && <ToolPerfTable rows={a.tools} />}
          {a.workers !== null && <WorkerPerfCards cells={a.workers} />}
        </div>
      )}
      {!error && data?.trends && <TrendChart trends={data.trends} />}
      {!error && (data?.failure_facets || data?.bottleneck) && (
        <FailureFacets facets={data.failure_facets} bottleneck={data.bottleneck} />
      )}
    </div>
  );
}
