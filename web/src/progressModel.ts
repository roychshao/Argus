// v0.0.10.3 progress strip — pure aggregation over the declared phase list
// (steps.phases, same source the cockpit rail consumes). Law: progress is
// the recognition dividend — no descriptor, no progress axis; unobserved
// phases are the PROFILE'S DECLARATION, never a claim about the future;
// failed never folds into done (status is event-gated upstream, untouched).

import type { StepPhase } from "./api";
import { BOOTSTRAP_GROUP, META_GROUP } from "./stepsModel";

export interface ProgressRunning {
  phase: string;
  workers: string[]; // deduped, first-appearance order
}

export interface ProgressFacts {
  total: number;      // workflow phases (reserved groups excluded)
  done: number;
  failed: number;
  unknown: number;    // "unconfirmed" faces: stated, never guessed around
  running: ProgressRunning[];
  unobserved: string[]; // declaration order; rendered "declared, not yet observed"
  lastActivity: string | null; // max observed ts; null == no clock evidence
}

export const PROGRESS_UNAVAILABLE_TEXT =
  "No declared phase list — progress is unavailable until a methodology is recognized. This is an absence of evidence, not a stalled run.";

export function progressFacts(
  phases: StepPhase[] | null | undefined,
): ProgressFacts | null {
  if (!phases || phases.length === 0) return null;
  const workflow = phases.filter(
    (p) => p.phase !== BOOTSTRAP_GROUP && p.phase !== META_GROUP,
  );
  if (workflow.length === 0) return null;
  const f: ProgressFacts = {
    total: workflow.length, done: 0, failed: 0, unknown: 0,
    running: [], unobserved: [], lastActivity: null,
  };
  const bump = (iso: string | null) => {
    if (iso && (!f.lastActivity || Date.parse(iso) > Date.parse(f.lastActivity))) {
      f.lastActivity = iso;
    }
  };
  for (const p of workflow) {
    switch (p.status) {
      case "done": f.done += 1; break;
      case "failed": f.failed += 1; break;
      case "unknown": f.unknown += 1; break;
      case "unobserved": f.unobserved.push(p.phase); break;
      case "running": {
        const workers: string[] = [];
        for (const i of p.instances) {
          if (i.worker_id && !workers.includes(i.worker_id)) workers.push(i.worker_id);
        }
        f.running.push({ phase: p.phase, workers });
        break;
      }
    }
    bump(p.span?.start ?? null);
    bump(p.span?.end ?? null);
    for (const i of p.instances) bump(i.ts);
  }
  return f;
}

/** The clock seam lives in the MODEL (view-source law: no Date reads in
 * RunDetail.tsx); components pass wallNow() where a live age is wanted. */
export const wallNow = (): number => Date.now();

/** Seconds since the last observed activity, against an injected clock.
 *  null whenever either side is missing — an idle claim needs two facts. */
export function stallSeconds(lastActivity: string | null, nowMs: number): number | null {
  if (!lastActivity) return null;
  const t = Date.parse(lastActivity);
  return Number.isFinite(t) ? Math.max(0, Math.round((nowMs - t) / 1000)) : null;
}
