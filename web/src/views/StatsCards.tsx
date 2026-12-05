// v0.0.4 T4 — Runs 頁統計卡 — REBUILT v0.0.8 R2 into the four-zone 12-col
// observability dashboard (binding anchor:
// docs/evidence/v008-redesign/mock-dashboard.html + design §6):
//
//   Zone 1  KPI BAND   — ONE continuous bordered strip (ds-strip), five
//            unequal cells span 4/2/2/2/2: Total runs (26px numeral +
//            10px four-tone composition bar + counts line) | Success rate
//            | Failure rate | P50 duration (+avg +denominator) | Tokens
//            (honest two-state, absent face BYTE-EQUAL to query.py).
//   Zone 2  Trends     — span 8 TrendChart (upgraded in views/TrendChart)
//            + span 4 panel: Methodology composition bar + legend chips,
//            Run status bar + counts.
//   Zone 3  Performance — span 7 tool table (inline calls bar + per-name
//            FIFO caption) + span 5 worker_perf + span 5 flow metrics.
//   Zone 4  Failure & Flow — span 5 failure facets (histogram empty state
//            NEVER blank) + span 4 bottleneck + span 3 rework hotspots.
//
// The PURE models below are UNCHANGED from v0.0.8 T5 — every behavioral/
// honesty pin in StatsCards.test.ts rides them. The view stays thin: it
// maps model output to the anchor's ds-* primitives (Section, StatusChip,
// Tooltip, .ds-strip/.ds-grid/.ds-panel/.ds-kpi-*). Colors: var() tokens
// only (tokens.test.ts census); numerals tabular via the ds scale.
//
// Honesty surfaces the model MUST keep (all still rendered):
//   * by_status is the FOUR-bucket projection (done/failed/running/
//     unknown — R-T3-1); every bucket carries a WORD next to its tone —
//     never color-only (counts line + chips dual-code the bar).
//   * the duration cell keeps its denominator ("N runs counted") —
//     unterminated runs are excluded by the server, never estimated.
//   * methodology shares divide by totals.runs with the 0-division guard
//     (share null -> equal-width fallback, never NaN%).
//   * tokens absent -> the single constant line (byte-equal pin), never a
//     0; an absent fact is never rendered as zero anywhere.
//   * analytics sections appear ONLY when the server ships the face
//     (honest absence — no fake-empty panels); true zeros render "0".
//   * the demo banner keys off stats.synthetic_datasets ONLY.

import { useState } from "react";
import type { RunStatus, StatsResponse, ToolPerfRow, WorkerPerfRow } from "../api";
import { methodologyTone } from "../runRow";
import TrendChart from "./TrendChart";
import FailureFacets from "./FailureFacets";
import { Badge, Button, type BadgeTone } from "./shared";
import { Section } from "../components/Section";
import { StatusChip, type ChipTone } from "../components/StatusChip";
import { Tooltip } from "../components/Tooltip";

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
    // object -> no fabricated number next to "runs counted"). V4b (VT-I-1):
    // the server's optional invalid_n extends the same ledger line —
    // broken-endpoint runs say their count, never a silent vanish.
    hint: isNum(dur?.count)
      ? `${dur!.count} runs counted${isNum(dur?.invalid_n) ? ` · invalid ${dur!.invalid_n}` : ""}`
      : undefined,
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

// ---------------------------------------------------------------- R2 band
// The KPI-band faces are DERIVED from the pinned card models above (no
// second source of truth); the two new pure helpers below carry the only
// NEW math (rate %, p50/avg split) and are pinned anti-constant.

/** whole === null -> honest Not available (no payload, no claim);
 *  whole === 0 -> no division is possible: the em-dash absence + the true
 *  "0 of 0" note — a missing ratio is never rendered as 0% (absent != 0). */
export function rateFace(
  part: number | null, whole: number | null,
): { value: string; note: string | null } {
  if (whole === null || part === null) return { value: NOT_AVAILABLE, note: null };
  if (whole === 0) return { value: "—", note: "0 of 0" };
  return { value: `${Math.round((part / whole) * 100)}%`, note: `${part} of ${whole}` };
}

/** the duration cell's three faces: p50 headline, avg note, denominator.
 *  Each rides the payload independently — an older server without the
 *  p50 key keeps the avg face honest, never a fabricated p50. */
export function durationFace(data?: StatsResponse | null): {
  p50Text: string; avgText: string | null; countedText: string | null;
  invalidText: string | null;
} {
  const dur = data?.duration;
  return {
    p50Text: isNum(dur?.p50_ms) ? fmtDuration(dur!.p50_ms) : NOT_AVAILABLE,
    avgText: isNum(dur?.avg_ms) ? `avg ${fmtDuration(dur!.avg_ms)}` : null,
    // the denominator footnote law carries over verbatim from the card:
    countedText: isNum(dur?.count) ? `${dur!.count} runs counted` : null,
    // V4b (VT-I-1): the §7.1 invalid ledger, same face language as the
    // card hint; key absent (older server OR zero such runs) -> no line.
    invalidText: isNum(dur?.invalid_n) ? `invalid ${dur!.invalid_n}` : null,
  };
}

export interface KpiCell {
  id: "total" | "success-rate" | "failure-rate" | "duration" | "tokens";
  label: string;
  /** the headline string — data-derived, NOT_AVAILABLE is the only filler
   *  (the em-dash appears ONLY in the tokens/rate zero-denominator faces,
   *  each paired with its honest note). */
  value: string;
  note: string | null;
  colClass: string;
}

/** THE band model — every cell's text arrives from statsViewModel /
 *  rateFace / durationFace; tests import this (StatsCards.test.ts). */
export function kpiBandModel(data?: StatsResponse | null): {
  cells: KpiCell[];
  statuses: StatusCell[];
  runs: number | null;
} {
  const v = statsViewModel(data);
  const card = (kind: StatsCardModel["kind"]) => v.cards.find((c) => c.kind === kind)!;
  const statuses = card("status").statuses!;
  const runs = isNum(data?.totals?.runs) ? data!.totals.runs : null;
  const part = (s: RunStatus) => statuses.find((x) => x.status === s)!.count;
  const succ = rateFace(part("done"), runs);
  const fail = rateFace(part("failed"), runs);
  const dur = durationFace(data);
  const tokCard = card("tokens");
  // the tokens cell: absent face == the byte-equal constant line rides the
  // NOTE, the headline is the em-dash (anchor); present == grand total +
  // the server's usage triplet; key absent == plain Not available.
  const tokFace = tokCard.value === TOKENS_ABSENT_LINE
    ? { value: "—", note: `${TOKENS_ABSENT_LINE} · n ${isNum(data?.tokens?.n_runs_with_usage)
        ? data!.tokens!.n_runs_with_usage : 0}/${runs ?? NOT_AVAILABLE}` }
    : { value: tokCard.value, note: tokCard.hint ?? null };
  return {
    statuses,
    runs,
    cells: [
      { id: "total", label: "Total runs", value: card("total").value,
        note: card("total").hint ?? null,
        colClass: "col-span-12 md:col-span-6 lg:col-span-4" },
      { id: "success-rate", label: "Success rate", value: succ.value, note: succ.note,
        colClass: "col-span-12 md:col-span-6 lg:col-span-2" },
      { id: "failure-rate", label: "Failure rate", value: fail.value, note: fail.note,
        colClass: "col-span-12 md:col-span-6 lg:col-span-2" },
      { id: "duration", label: "P50 duration", value: dur.p50Text,
        note: [dur.avgText, dur.countedText, dur.invalidText].filter(Boolean).join(" · ") || null,
        colClass: "col-span-12 md:col-span-6 lg:col-span-2" },
      { id: "tokens", label: "Tokens", value: tokFace.value, note: tokFace.note,
        colClass: "col-span-12 md:col-span-6 lg:col-span-2" },
    ],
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
        className="flex items-center gap-2 text-sm text-ink w-full text-left min-h-[40px]"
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

// ----------------------------------------------- R2 shared zone pieces

/** BadgeTone -> the StatusChip tone space (muted-purple has no chip dot —
 *  the neutral hue stands in; runtime never routes it here anyway). */
function chipTone(t: BadgeTone): ChipTone {
  return t === "muted-purple" ? "neutral" : t;
}

/** tokens.css fill for a tone — a var() reference table, never a hex. */
const TONE_FILL: Record<BadgeTone, string> = {
  success: "var(--color-success)",
  error: "var(--color-error)",
  running: "var(--color-running)",
  neutral: "var(--color-neutral)",
  info: "var(--color-info)",
  warning: "var(--color-warning)",
  "muted-purple": "var(--color-muted-purple)",
};

/** The anchor composition bar (mock-dashboard .kpi-strip / methodology):
 *  a 10px four-tone strip; a null share falls back to EQUAL width (no
 *  denominator -> no fake proportion), the word dual-coding lives in the
 *  counts line the caller renders next to it. */
function CompBar({ testId, cells, equal }: {
  testId: string;
  cells: Array<{ key: string; share: number | null; tone: BadgeTone }>;
  equal: boolean;
}) {
  return (
    <div className="ds-bar-comp mt-2" data-testid={testId} aria-hidden="true">
      {cells.map((c) => (
        <div key={c.key}
             style={{ width: `${(equal ? 1 / cells.length : c.share ?? 0) * 100}%`,
                      background: TONE_FILL[c.tone] }} />
      ))}
    </div>
  );
}

/** "6 Completed · 3 Failed · 1 Running · 1 Unknown" — the words that
 *  dual-code the bar; a null count rides NOT_AVAILABLE, never a 0. */
function countsLine(cells: Array<{ label: string; count: number | null }>): string {
  return cells.map((c) => `${c.count === null ? NOT_AVAILABLE : c.count} ${c.label}`).join(" · ");
}

// ------------------------------------------------- v0.0.8 T5 analytics faces

function ToolPerfTable({ rows }: { rows: ToolPerfCell[] }) {
  const maxCalls = rows.reduce((m, r) => Math.max(m, r.calls), 0);
  return (
    <div className="ds-panel min-w-0 col-span-12 lg:col-span-7" data-testid="analytics-by-tool">
      <div className="ds-kpi-label">
        Tool performance — {rows.length} tools
      </div>
      {rows.length === 0 && (
        <p className="ds-small mt-1">No tool calls observed.</p>
      )}
      {rows.length > 0 && (
        <table className="ds-table mt-2 w-full min-w-0 max-sm:[&_th]:px-1 max-sm:[&_td]:px-1">
          <thead>
            {/* F-R2-1: the column budget rides table-layout:fixed (theme.css
                .ds-panel .ds-table) — sums to 100% so the table can never
                exceed the panel; every header carries its full value on
                title for the ellipsis face at narrow widths. */}
            <tr>
              <th scope="col" style={{ width: "22%" }} title="Tool">Tool</th>
              <th scope="col" style={{ width: "14%" }} title="Calls">Calls</th>
              <th scope="col" className="text-right" style={{ width: "8%" }} title="Ok">Ok</th>
              <th scope="col" className="text-right" style={{ width: "14%" }} title="Failed">Failed</th>
              <th scope="col" className="text-right" style={{ width: "20%" }} title="Unanswered">Unanswered</th>
              <th scope="col" className="text-right" style={{ width: "22%" }} title="P50">P50</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.name} data-testid={`by-tool-row-${r.name}`}>
                <td className="ds-mono truncate-1 max-w-[16ch]" title={r.name}>{r.name}</td>
                <td>
                  {/* inline calls bar — width rides the max row; the exact
                      count lives in the tooltip, never a truncated number */}
                  <Tooltip text={`${r.calls} calls`}>
                    <div className="ds-bar"
                         style={{ background:
                           `linear-gradient(90deg, var(--color-accent) ` +
                           `${maxCalls > 0 ? Math.round((r.calls / maxCalls) * 100) : 0}%, ` +
                           `var(--color-surface-muted) 0%)` }} />
                  </Tooltip>
                </td>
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
      <p className="ds-small mt-1">pairing keys on tool name, FIFO — never sequence adjacency</p>
    </div>
  );
}

function WorkerPerfCards({ cells }: { cells: WorkerPerfCell[] }) {
  return (
    <div className="ds-panel min-w-0 col-span-12 lg:col-span-5" data-testid="analytics-worker-perf">
      <div className="ds-kpi-label"
           title="Worker streams only — the run's own main stream is counted by the Status card">
        Worker performance — {cells.reduce((a, c) => a + c.runs_n, 0)} streams
      </div>
      {cells.length === 0 && (
        <p className="ds-small mt-1">No delegated worker streams observed.</p>
      )}
      <div className="mt-2 grid grid-cols-2 gap-2">
        {cells.map((c) => (
          <div key={c.fold} className="min-w-0"
               data-testid={`worker-fold-${c.fold}`}
               title={`status_fold: ${c.fold}`}>
            <StatusChip tone={chipTone(c.tone)} label={c.label} size="sm" />
            <div className="ds-kpi-num mt-1" style={{ fontSize: "22px" }}>{c.runs_n}</div>
            <div className="ds-small">P50 {c.p50Text} · avg {c.avgText}</div>
          </div>
        ))}
      </div>
      <p className="ds-small mt-2">interrupted never folds into done — counts come from status events only</p>
    </div>
  );
}

export default function StatsCards({
  data, error, loading, onRetry,
}: { data?: StatsResponse | null; error?: string | null
     loading?: boolean; onRetry?: () => void }) {
  // An error payload is the "field absent" case at the whole-request
  // level: the model renders its honest all-Not-available face
  // (data=null), the footnote states WHY — never a skeleton forever,
  // never zeros.
  const v = statsViewModel(error ? null : data);
  const a = analyticsModel(error ? null : data);
  const k = kpiBandModel(error ? null : data);
  const card = (kind: StatsCardModel["kind"]) => v.cards.find((c) => c.kind === kind)!;
  const statusCard = card("status");
  const methCard = card("methodology");
  const verCard = card("verification");
  const metricsCard = card("metrics");
  const tokensCard = card("tokens");
  const runs = k.runs;
  const statusCells = (statusCard.statuses ?? []).map((s) => ({
    key: s.status, share: s.count !== null && runs !== null && runs > 0 ? s.count / runs : null,
    tone: s.tone,
  }));
  // No payload at all -> NO bar (honest absence — an equal-width fallback
  // there would claim a distribution that was never observed); a present
  // corpus with runs == 0 keeps the pre-existing equal-width law.
  const statusAbsent = (statusCard.statuses ?? []).every((s) => s.count === null);
  const statusEqual = runs === null || runs === 0;
  const trends = !error && data?.trends ? data.trends : null;
  const zone4 = !!(data?.failure_facets || data?.bottleneck
    || (!error && data?.verification));
  return (
    <div className="stats-cards flex flex-col gap-2" aria-label="Stats cards">
      {v.banner && <SyntheticBanner datasets={v.banner.datasets} />}
      {loading && !data && !error && (
        // V4b state audit: the pre-flight face states that it is WAITING
        // (the same "Loading…" word the RunDetail page ships) instead of
        // silently wearing the error face's Not-available look.
        <p className="text-sm text-ink-soft" aria-busy="true" data-testid="stats-loading">
          Loading…
        </p>
      )}
      {error && (
        <p className="text-xs text-ink-soft">
          Stats failed to load: {error} — the dashboard below honestly shows Not available.
          {onRetry && (
            <Button variant="secondary" className="ml-2 px-2 text-xs"
                    onClick={onRetry} data-testid="stats-retry">
              Retry
            </Button>
          )}
        </p>
      )}

      {/* ---- Zone 1 — the KPI band: ONE continuous strip, five unequal
          cells (anchor .kpi-strip). The strip chrome + hairline dividers
          are theme.css .ds-strip (R2, append-only). ---- */}
      <div className="ds-strip" data-testid="kpi-band">
        {k.cells.map((c) => (
          <div key={c.id} className={`${c.colClass} min-w-0`} data-testid={`kpi-cell-${c.id}`}
               {...(c.id === "tokens" && tokensCard.rows
                 ? { title: tokensCard.rows.map((r) => `${r.label} ${r.value}`).join(" · ") }
                 : {})}>
            <div className="ds-kpi-label">{c.label}</div>
            <div className={`ds-kpi-num${c.value === "—" ? " text-ink-soft" : ""}`}>
              {c.value}
            </div>
            {c.id === "total" && (
              <>
                {!statusAbsent && <CompBar testId="comp-bar-status" cells={statusCells} equal={statusEqual} />}
                <div className="ds-small mt-1">{countsLine(statusCard.statuses ?? [])}</div>
              </>
            )}
            {c.note && <div className="ds-kpi-note mt-1 break-words">{c.note}</div>}
          </div>
        ))}
      </div>

      {/* ---- Zone 2 — Trends: chart span 8 + composition panel span 4 ---- */}
      <Section label="Trends" id="sect-trends">
        <div className="ds-grid">
          {trends && (
            <div className="ds-panel min-w-0 col-span-12 lg:col-span-8">
              <TrendChart trends={trends} />
            </div>
          )}
          <div className={`ds-panel min-w-0 ${trends ? "col-span-12 lg:col-span-4" : "col-span-12"}`}
               data-testid="composition-panel">
            <div className="ds-kpi-label">{methCard.label}</div>
            {methCard.segments && methCard.segments.length > 0 && (
              <>
                <CompBar testId="comp-bar-methodology" equal={!methCard.segments.some((s) => s.share !== null)}
                  cells={methCard.segments.map((s) => ({
                    key: s.name, share: s.share,
                    tone: methodologyTone(s.name) as BadgeTone,
                  }))} />
                <div className="mt-2 flex flex-col gap-1">
                  {methCard.segments.map((s) => (
                    <div key={s.name} className="flex items-center gap-2 min-w-0">
                      <StatusChip tone={chipTone(methodologyTone(s.name))}
                                  label={s.name} size="sm" title={s.name} />
                      <span className="ds-small">
                        {s.count === null ? NOT_AVAILABLE : s.count}
                        {s.share !== null && ` · ${Math.round(s.share * 100)}%`}
                      </span>
                    </div>
                  ))}
                </div>
              </>
            )}
            {methCard.segments && methCard.segments.length === 0 && (
              <span className="ds-small">No runs yet — no distribution to show.</span>
            )}
            <div className="ds-kpi-label mt-4">Run status</div>
            {!statusAbsent && <CompBar testId="comp-bar-runstatus" cells={statusCells} equal={statusEqual} />}
            <div className="ds-small mt-1">{countsLine(statusCard.statuses ?? [])}</div>
            <div className="mt-2 flex flex-wrap gap-x-2 gap-y-1">
              {(statusCard.statuses ?? []).map((s) => (
                <StatusChip key={s.status} tone={chipTone(s.tone)}
                            label={`${s.label} ${s.count === null ? NOT_AVAILABLE : s.count}`}
                            title={`${s.status}: ${s.count ?? NOT_AVAILABLE}`} />
              ))}
            </div>
          </div>
        </div>
      </Section>

      {/* ---- Zone 3 — Performance: tools span 7 + workers span 5 +
          flow metrics span 5. The tool/worker panels appear ONLY when the
          server ships the face (key absent == older server == honest
          silence); the metrics face always renders with its honest
          Not-available rows (it is core-shape, like the KPI band). ---- */}
      <Section label="Performance" id="sect-performance">
        <div className="ds-grid">
          {a.tools !== null && <ToolPerfTable rows={a.tools} />}
          {a.workers !== null && <WorkerPerfCards cells={a.workers} />}
          <div className="ds-panel min-w-0 col-span-12 lg:col-span-5"
               data-testid="stats-card-metrics">
            <div className="ds-kpi-label">{metricsCard.label}</div>
            <div className="mt-1 flex flex-col gap-1">
              {(metricsCard.rows ?? []).map((r) => (
                <div key={r.label} className="min-w-0 text-xs"
                     data-testid={`stats-row-${r.label}`}>
                  <span className="text-ink">{r.label} </span>
                  <span className="text-ink font-semibold break-words">{r.value}</span>
                  {r.hint && <span className="ds-small"> · {r.hint}</span>}
                </div>
              ))}
            </div>
          </div>
        </div>
      </Section>

      {/* ---- Zone 4 — Failure & Flow: facets span 5 + bottleneck span 4 +
          rework hotspots span 3. Gated on the faces (honest absence),
          EXCEPT a server that ships only the v0.0.7.1 verification face
          still gets its evidence panel (no honesty-face regression). ---- */}
      {zone4 && (
        <Section label="Failure & Flow" id="sect-failure-flow">
          <div className="ds-grid">
            <FailureFacets
              facets={error ? undefined : data?.failure_facets}
              bottleneck={error ? undefined : data?.bottleneck}
              verification={error ? null : verCard}
              runsFailed={statusCard.statuses?.find((s) => s.status === "failed")?.count ?? null}
            />
          </div>
        </Section>
      )}
    </div>
  );
}
