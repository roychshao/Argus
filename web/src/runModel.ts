// runModel — the pure derivation layer behind the v0.0.3.1 blade-4 Run
// Detail redesign. The view renders exactly what these functions return so
// the timeline/timing semantics get vitest coverage without a DOM.
//
// Honesty rules baked in (Global Constraints / Review Focus 5):
//  * No new API fields. RunDetail carries no run-level `ended`, `duration`
//    or `status` — they are DERIVED from `stages` and only when the stage
//    data actually supports it (missing/garbage timestamps -> null, never a
//    guessed clock value).
//  * deriveRunTiming: `ended` exists ONLY when every stage is terminal
//    (done/failed) AND every stage carries a parseable `ended`; a partially
//    finished run gets `partial: true` so the view can say
//    「結束時間：來源未齊全」instead of implying the run never ended.
//  * timelineRows: rows order by parseable stage `started` ascending;
//    stages without a usable `started` append at the end IN STAGE-ARRAY
//    (seq) ORDER, tagged timeMissing — never fake timestamps.

import type { RunDetail, RunStatus, ToolCall } from "./api";
import { shortId } from "./evidence";
import { redactedExcerpt } from "./redact";

export const UNTITLED_STAGE = "Untitled stage";

const TERMINAL: ReadonlySet<RunStatus> = new Set(["done", "failed"]);

function parseMs(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const ms = Date.parse(iso);
  return Number.isNaN(ms) ? null : ms;
}

function fmtDuration(ms: number): string {
  const s = Math.floor(ms / 1000);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m ${s % 60}s`;
  return `${s}s`;
}

export interface RunTiming {
  /** raw ISO passthrough — formatting is the view's job (fmtTime). */
  started: string | null;
  /** derived end: ONLY when all stages terminal AND all stage endeds parse. */
  ended: string | null;
  /** formatted duration, ONLY when both ends exist and ended >= started. */
  durationText: string | null;
  /** stages exist and every stage status is done/failed. */
  allTerminal: boolean;
  /** stages exist and at least one is not terminal -> 來源未齊全 banner. */
  partial: boolean;
}

export function deriveRunTiming(detail: RunDetail): RunTiming {
  const stages = detail.stages;

  // started: run-level value when parseable, else the earliest parseable
  // stage start — always as the ORIGINAL ISO string (no Date laundering).
  let started: string | null = null;
  let startedMs = parseMs(detail.started);
  if (startedMs !== null) {
    started = detail.started;
  } else {
    let best: number | null = null;
    for (const s of stages) {
      const ms = parseMs(s.started);
      if (ms !== null && (best === null || ms < best)) {
        best = ms;
        started = s.started;
      }
    }
    startedMs = best;
  }

  const hasStages = stages.length > 0;
  const allTerminal = hasStages && stages.every((s) => TERMINAL.has(s.status));
  // ended = latest stage ended, but ONLY if the derivation is complete
  const endedMs = allTerminal && stages.every((s) => parseMs(s.ended) !== null)
    ? Math.max(...stages.map((s) => parseMs(s.ended)!))
    : null;

  return {
    started,
    ended: endedMs !== null ? rawOf(stages, endedMs) : null,
    durationText:
      startedMs !== null && endedMs !== null && endedMs >= startedMs
        ? fmtDuration(endedMs - startedMs)
        : null,
    allTerminal,
    partial: hasStages && !allTerminal,
  };
}

// raw passthrough helper: keep the ORIGINAL ISO string of the stage holding
// the max-ended moment (no Date round-trip normalization).
function rawOf(stages: RunDetail["stages"], ms: number): string | null {
  for (let i = stages.length - 1; i >= 0; i--) {
    if (parseMs(stages[i].ended) === ms) return stages[i].ended;
  }
  return null;
}

/** run-level status projected from stage statuses (no API field exists). */
export function deriveRunStatus(detail: RunDetail): RunStatus {
  const stages = detail.stages;
  if (stages.length === 0) return "unknown";
  if (stages.some((s) => s.status === "failed")) return "failed";
  if (stages.some((s) => s.status === "running")) return "running";
  if (stages.every((s) => s.status === "done")) return "done";
  return "unknown";
}

export interface TimelineRow {
  /** stable React key (stage index + name). */
  key: string;
  /** original position in detail.stages (seq order for the missing-time bucket). */
  seq: number;
  /** stage name verbatim; fallback: worker short session id; else （未命名階段）. */
  label: string;
  kind: string; // stage.kind verbatim — the backend labels, we don't rename
  status: RunStatus;
  started: string | null; // raw passthrough (garbage stays visible)
  ended: string | null;
  /** true when `started` is missing/unparseable -> view tags 時間未提供. */
  timeMissing: boolean;
  model: string | null;
  sessionId: string | null;
  goalExcerpt: string | null;
  /** worker tool calls (the activity layer of the timeline) — may be empty. */
  activities: ToolCall[];
  toolsTotal: number;
  /** true when the returned array is shorter than tools_total (capped). */
  toolsTruncated: boolean;
}

const GOAL_EXCERPT_LEN = 80;

export function timelineRows(detail: RunDetail): TimelineRow[] {
  const rows: TimelineRow[] = detail.stages.map((s, i) => {
    const w = s.worker;
    const label = s.name?.trim()
      || (w?.session_id ? `worker ${shortId(w.session_id)}` : UNTITLED_STAGE);
    const goal = w?.goal?.trim();
    // CF-T4.1 (v0.0.3.2 T3 carry): redact-BEFORE-slice — the old raw
    // `goal.slice(0, GOAL_EXCERPT_LEN)` let the 80-char cut land mid-token
    // and render the credential remnant unmasked. Ellipsis semantics keep
    // the ORIGINAL-length `truncated` flag (redact.ts rule).
    const excerpt = goal ? redactedExcerpt(goal, GOAL_EXCERPT_LEN) : null;
    return {
      key: `${i}:${s.name}`,
      seq: i,
      label,
      kind: s.kind,
      status: s.status,
      started: s.started,
      ended: s.ended,
      timeMissing: parseMs(s.started) === null,
      model: w?.model ?? null,
      sessionId: w?.session_id ?? null,
      goalExcerpt: excerpt ? excerpt.text + (excerpt.truncated ? "…" : "") : null,
      activities: w?.tools ?? [],
      toolsTotal: w?.tools_total ?? 0,
      toolsTruncated: Boolean(w) && (w!.tools.length < w!.tools_total),
    };
  });

  const timed = rows.filter((r) => parseMs(r.started) !== null);
  const untimed = rows.filter((r) => parseMs(r.started) === null); // filter keeps seq order
  timed.sort((a, b) => {
    const d = parseMs(a.started)! - parseMs(b.started)!;
    return d !== 0 ? d : a.seq - b.seq; // same instant -> stage order wins
  });
  return [...timed, ...untimed];
}
