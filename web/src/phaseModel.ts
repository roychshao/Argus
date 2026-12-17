// phaseModel — the pure derivation of the workflow zone's OBSERVATION
// face from the wire's TASKS projection. The steps.phases wire face
// was cut with the old steps logic; the tasks projection is what
// carries the source's stated phases now: a stage_marker plan_task
// event surfaces as a task node whose title IS the stated stage_name
// (tasks.py), and whose status rides that stream's own worker_status
// law. This module extracts exactly those facts — it joins nothing,
// infers nothing, and never touches the declaration face.
//
// Fold law (mirrors the backend's run-status display fold, STATUS_MAP):
// interrupted/timed_out fold to failed for the phase face (its
// vocabulary is closed at five values); unknown stays unknown — iron
// law 1: never defaulted to done. A worker_spawned item NEVER joins:
// its title is goal prose, not a stated stage name.
//
// Purity: no I/O, no React, no clocks — deterministic in, deterministic
// out; the projector owns the id-space join and first-wins dedupe.

import type { StepPhase, TaskProjection, TaskStatus } from "./api";
import type { PhaseWorkerFact } from "./uiProjector";

/** The phase-face status fold (the six task statuses -> the phase
 *  vocabulary; the display-fold mirror is documented on the module). */
const PHASE_STATUS_FOLD: Record<TaskStatus, StepPhase["status"]> = {
  done: "done",
  failed: "failed",
  running: "running",
  interrupted: "failed",
  timed_out: "failed",
  unknown: "unknown",
};

/** The observation face: one StepPhase per stage_marker task that
 *  STATED a name, in wire order. An absent/empty tasks face derives []
 *  — the workflow zone then renders every declared node `No progress reported`
 *  (the observation-face word), never a fabricated status.
 *  The OPTIONAL workerId filter narrows the face to ONE worker's
 *  stated markers (the inner diagram's observation face — the worker's
 *  own events' stated phases); omitted == the whole stream (the
 *  run-level face, unchanged). */
export function observedPhases(
  tasks: TaskProjection | null | undefined,
  workerId?: string,
): StepPhase[] {
  if (!tasks) return [];
  const out: StepPhase[] = [];
  for (const item of tasks.items) {
    if (item.source_kind !== "stage_marker") continue;
    if (workerId !== undefined && item.worker_id !== workerId) continue;
    const name = item.title;
    // a marker without a stated name has no join key — honest absence,
    // skipped (never String()-coerced, never positionally guessed).
    if (typeof name !== "string" || name === "") continue;
    out.push({
      phase: name,
      // runtime off-vocabulary statuses degrade to unknown, never done
      status: PHASE_STATUS_FOLD[item.status] ?? "unknown",
    });
  }
  return out;
}

/** The phase<->worker statements (Task 6, the query-time law, design
 *  §3): ONE fact per stage_marker task that STATED a phase name AND
 *  carries a worker_id — the task's worker_id IS the stating event's
 *  trace.worker_id (tasks.py copies it verbatim), so a worker_id on a
 *  stated marker IS a subagent statement by construction (root events
 *  carry no worker_id — the explicit-run-lifecycle collector law).
 *  Extraction only: no dedupe, no fold (the projector owns the
 *  per-node accumulation); a marker without a stated name has no join
 *  key and never rides; a spawn is not a phase statement. */
export function phaseWorkerFacts(
  tasks: TaskProjection | null | undefined,
): PhaseWorkerFact[] {
  if (!tasks) return [];
  const out: PhaseWorkerFact[] = [];
  for (const item of tasks.items) {
    if (item.source_kind !== "stage_marker") continue;
    const name = item.title;
    const wid = item.worker_id;
    if (typeof name !== "string" || name === "") continue;
    if (typeof wid !== "string" || wid === "") continue;
    out.push({ phase: name, worker_id: wid });
  }
  return out;
}

/** The chip-face input for a run detail (2026-12-17 live-test fix):
 *  the backend's DERIVED phase<->worker facts (``phase_workers`` on
 *  run_detail — worker-stated markers, the live carrier) when present;
 *  the tasks-face derivation (``phaseWorkerFacts`` — the import/demo
 *  carrier) as the fallback; ``[]`` when neither carries a fact —
 *  absence stays absence, never an empty stand-in claimed as whole. */
export function pickPhaseWorkers(detail: {
  phase_workers?: PhaseWorkerFact[];
  tasks?: TaskProjection | null;
} | null | undefined): PhaseWorkerFact[] {
  return detail?.phase_workers ?? phaseWorkerFacts(detail?.tasks);
}
