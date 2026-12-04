// runRowModel — pure information-hierarchy layer for the runs list
// (v0.0.3.1 blade 3). The view renders exactly what this returns; keeping it
// a function makes the row semantics testable without a DOM.
//
// Honesty rules baked in (Global Constraints / Review Focus 5):
//  * No new API fields beyond the ONE amendment (runtime, 2026-12-01 Roy).
//    RunSummary carries no `ended`, so duration is never derivable from a
//    list row -> durationText stays null -> the view renders NOTHING (a
//    missing value, not a dash placeholder claiming unavailability; the
//    detail page owns the "Not available" message).
//  * Methodology tone follows the SOLE mapping table in tokens.css header:
//      superpowers -> success | declared-corroborated -> info | unrecognized -> neutral
//    A recognized-but-not-superpowers value is a declared name, i.e. the
//    declared-corroborated slot -> info.
//  * Line 2's source words: `methodology` is always available (it is the
//    word the v0.0.3 row carried); the amendment adds MAYBE `runtime` ->
//    runtimeIds renders as the FIRST chip when present (comma list shown
//    verbatim). Absent/null -> methodology-only fallback, never a dash.

import type { RunSummary, RunStatus } from "./api";

export const UNTITLED = "Untitled run";
export const UNRECOGNIZED = "unrecognized";

export type MethodologyState = "recognized" | "unrecognized";
export type MethodologyTone = "success" | "info" | "neutral";

/** A RunSummary row; `ended` is accepted so the same model can serve any
 *  caller that does have both ends (the list never provides it). */
export type RunRowSource = RunSummary & { ended?: string | null };

export interface RunRowTiming {
  /** raw ISO passthrough — formatting is the view's job (fmtTime). */
  started: string | null;
  /** formatted duration, ONLY when both ends exist in the row's data. */
  durationText: string | null;
}

export interface RunRowModel {
  /** line 1: the objective (title, or the honest untitled fallback). */
  objective: string;
  hasTitle: boolean;
  /** line 2 source word: the methodology value the row actually carries. */
  source: string;
  methodologyState: MethodologyState;
  /** badge tone slot from the sole tokens.css mapping table. */
  methodologyTone: MethodologyTone;
  /** trace.py 4-value projection, passed through for the status chip. */
  status: RunStatus;
  /** Contract amendment 2026-12-01: RunSummary.runtime split VERBATIM on
   *  commas (single id -> one element; 'alpha,zeta' -> both ids shown).
   *  null/absent/empty -> null: no chip, no dash — the pre-amendment row. */
  runtimeIds: string[] | null;
  progress: { done: number; total: number; text: string };
  timing: RunRowTiming;
  /** true ONLY for an explicit dev_activity === false (null/absent/true -> false). */
  noDevActivity: boolean;
  /** line 3 secondary monospace line + copy target. */
  runId: string;
}

export function methodologyState(methodology: string): MethodologyState {
  return methodology && methodology !== UNRECOGNIZED ? "recognized" : "unrecognized";
}

export function methodologyTone(methodology: string): MethodologyTone {
  if (methodologyState(methodology) === "unrecognized") return "neutral";
  return methodology === "superpowers" ? "success" : "info";
}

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

export function runRowModel(row: RunRowSource): RunRowModel {
  const title = row.title?.trim();
  const startedMs = parseMs(row.started);
  const endedMs = parseMs(row.ended);
  return {
    objective: title ? row.title! : UNTITLED,
    hasTitle: Boolean(title),
    source: row.methodology || UNRECOGNIZED,
    methodologyState: methodologyState(row.methodology),
    methodologyTone: methodologyTone(row.methodology),
    status: row.status,
    runtimeIds: row.runtime ? row.runtime.split(",") : null,
    progress: {
      done: row.stages_done,
      total: row.stages_total,
      text: `${row.stages_done}/${row.stages_total}`,
    },
    timing: {
      started: row.started,
      durationText:
        startedMs !== null && endedMs !== null && endedMs >= startedMs
          ? fmtDuration(endedMs - startedMs)
          : null,
    },
    noDevActivity: row.dev_activity === false,
    runId: row.run_id,
  };
}
