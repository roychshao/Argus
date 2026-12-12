// runRowModel — pure information-hierarchy layer for the runs list
// (v0.0.3.1 blade 3). The view renders exactly what this returns; keeping it
// a function makes the row semantics testable without a DOM.
//
// Honesty rules baked in (Global Constraints / Review Focus 5):
//  * Duration: v0.0.8 R3b (owner ruling B, ledger 12/05) — the list row may
//    now carry the OPTIONAL server field duration_ms (the backend's ONE
//    duration law); when present it renders via the SHARED fmtDuration
//    (never raw ms digits, never a client-side derivation of it). An
//    absent duration_ms == unmeasured run -> durationText stays null ->
//    the view renders the em-dash pointer (ruling A stays the absent
//    face). The ended-both-ends derivation remains ONLY for callers that
//    genuinely have both ends (the list never does).
//  * Methodology tone is STATE-driven (v0.0.11 K5 §4c migration, P3):
//      unrecognized -> neutral | recognized (declared-corroborated) -> info
//    The former name-tone table (SUCCESS_TONE_METHODOLOGIES) is REMOVED —
//    a per-methodology presentation roster is the profile's DECLARED
//    data (the view_hints tone slot, §4a activation), never a frontend
//    name table; faces without profile data on the wire render the
//    state slots only (the built-in list badge lands the
//    declared-corroborated info slot like every recognized run).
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
  /** formatted duration: the SERVER's duration_ms (v0.0.8 R3b) when the
   *  row carries it, else the both-ends derivation for callers that have
   *  them; null == unmeasured (absent face — never 0, never null-filled). */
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

/** The tone law is STATE-driven (v0.0.11 K5 §4c: the name-tone table
 *  REMOVED — a per-methodology presentation roster is the profile's
 *  declared data, the view_hints tone slot (§4a activation), never a
 *  frontend name table): unrecognized -> neutral; recognized
 *  (declared-corroborated) -> info. The `success` slot stays in the
 *  badge system for the status faces (StatusChip done); the
 *  methodology chip never claims it by name. */
export function methodologyTone(methodology: string): MethodologyTone {
  return methodologyState(methodology) === "unrecognized" ? "neutral" : "info";
}

function parseMs(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const ms = Date.parse(iso);
  return Number.isNaN(ms) ? null : ms;
}

/** SHARED ms -> readable-span formatter (v0.0.8 R3b, controller display
 *  ruling): ONE shape for the run family — s under 90s granularity,
 *  "Hh Mm"/"Mm Ss" beyond; a nonzero sub-second span floors to 1s and
 *  never shows "0s" (Math.max(1, round), StatsCards.tsx:123-129
 *  precedent). Exported so no caller forks a second formatter. */
export function fmtDuration(ms: number): string {
  const s = ms > 0 ? Math.max(1, Math.round(ms / 1000)) : 0; // nonzero never
  const h = Math.floor(s / 3600);                            // renders as 0s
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
        row.duration_ms != null && Number.isFinite(row.duration_ms)
          ? fmtDuration(row.duration_ms)
          : startedMs !== null && endedMs !== null && endedMs >= startedMs
            ? fmtDuration(endedMs - startedMs)
            : null,
    },
    noDevActivity: row.dev_activity === false,
    runId: row.run_id,
  };
}
