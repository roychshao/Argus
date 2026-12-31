// RunDetail — the fact-only reading order.
// The six-zone V2 reading order is REPLACED by the fact-only zone set:
//   1. Run Overview  — title (single line, full value on title), status
//      chip (dual-coded), started, the declared profile chip
//      (profile_meta — id + display prose ONLY), copy run_id.
//      NO methodology/recognition chip: identification rides nothing.
//   2. Workflow      — the PROJECTED face: the pure projector
//      (uiProjector) picks the carrier from the run's DECLARED profile
//      data (steps.graph + steps.reserved_groups). A declared graph
//      WITH edges renders the DAG carrier as a real GRAPH (nodes +
//      dependency arrows — "make it into a graph"); every carrier
//      renders the plan ONLY — NO face is keyed on a run's identity.
//      Absent declaration -> the honest empty sentence (dark law).
//   3. Stages        — the run's worker-group facts verbatim (name /
//      status / started / ended / model / goal / Tools (N) / summary).
//   4. Raw Events    — LAST + FOLDED by default (predictions folded
//      up): the paged fact stream is the SECONDARY tier, shown
//      on demand. The tasks projection no longer has its own zone — it
//      rides the WORKFLOW graph as the observation face (phaseModel).
// Honesty laws carried UNCHANGED: null/absent fields render the stated
// fallback; absent != 0; unobserved is never a failure claim; the
// no-href-hash law binds every face; duration is NEVER
// derived client-side (the server's faces only).
// Narrow master-detail panes: EVERY responsive face here is CSS
// (container queries on .rd-root + the existing media rules) — the
// component has zero JS width-branching code.
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { useVirtualizer } from "@tanstack/react-virtual";
import {
  getRunDetail as fetchRunDetail,
  listRunEvents,
  type CanonicalEvent,
  type InnerProfileFace,
  type RunDetail as RunDetailData, type RunStatus, type StepPhase,
} from "../api";
import { appendCappedEvents } from "../eventsFeed";
import { useDatasourceEntries } from "../endpointSync";
// The pure projector + the data-driven carriers
// the plan picks. The dispatch on plan.carrier renders rail/dag/strip
// purely from the run's declared profile data — the rail arm is the
// generic default. No methodology-specific carrier exists (deleted,
// zero trace).
import { project, type UiPlan } from "../uiProjector";
import { observedPhases, pickPhaseWorkers } from "../phaseModel";
import WorkflowDag from "./WorkflowDag";
import WorkflowStrip from "./WorkflowStrip";
import WorkflowRail from "./WorkflowRail";
import OverviewBadges from "./OverviewBadges";
import { redactedExcerpt, redactString } from "../redact";
import { Section } from "../components/Section";
import {
  StatusChip, fmtTime, ErrorPanel, Button, Input, Select,
  NO_DATASOURCE_TEXT,
} from "./shared";

// Long args render as an explicit excerpt with an expand-to-full control —
// the full string is ALREADY in the RunDetail response, so expanding reads
// from that one API object (no fabricated event↔tool association).
const ARGS_EXCERPT_LEN = 160;

/** The gap (px) between a clicked node's bottom edge and the anchored
 *  expansion panel — the caret lives in this gap so the panel reads as
 *  unfolding FROM the node. A visual spacing value, NOT a layout
 *  constant: the panel's position is measured from the node itself. */
const EXPANSION_GAP_PX = 10;

/** The panel's max width (px) — MIRRORS the anchored wrapper's CSS cap
 *  `width: min(560px, 100%)` (theme.css) so the horizontal clamp can
 *  keep the panel INSIDE the workflow scope even when the clicked node
 *  is the LAST (rightmost) one — no run-off past the right edge, no
 *  clipping. A constant mirroring the CSS cap, not a layout magic
 *  number: the position itself stays MEASURED from the node. */
const EXPANSION_MAX_W_PX = 560;

/** The run's fold status over its stages (failed > running > done >
 *  unknown — the same fold the backend's _facts applies; this face is
 *  the wire's `stages` statuses, never a re-derivation from clocks). */
function foldStatus(detail: RunDetailData): RunStatus {
  const statuses = detail.stages.map((s) => s.status);
  if (statuses.includes("failed")) return "failed";
  if (statuses.includes("running")) return "running";
  if (statuses.length > 0 && statuses.every((s) => s === "done")) return "done";
  return "unknown";
}

/** The stage-row status rail: the wire's own stage statuses rendered
 *  as a colored rail (visual status indicator; the StatusChip word
 *  beside it stays the text channel — dual-coded). Off-vocabulary ->
 *  the neutral rail, never a guessed hue. */
const STAGE_RAIL_CLASS: Record<RunStatus, string> = {
  done: "stage-rail-done",
  failed: "stage-rail-failed",
  running: "stage-rail-running",
  unknown: "stage-rail-unknown",
};

/** The event search predicate — field equality/substring ONLY over the
 *  fields the row surfaces (the clock law: occurred_at is deliberately
 *  NOT a search field). Pure, exported for the pin tests. */
export function eventMatches(ev: CanonicalEvent, q: string): boolean {
  const needle = q.trim().toLowerCase();
  if (!needle) return true;
  const hay: string[] = [ev.kind, String(ev.seq), ev.source.raw_ref];
  const name = ev.payload?.name;
  if (typeof name === "string") hay.push(name);
  const status = ev.payload?.status;
  if (typeof status === "string") hay.push(status);
  return hay.some((h) => h.toLowerCase().includes(needle));
}

function EventRow({ ev }: { ev: CanonicalEvent }) {
  const [open, setOpen] = useState(false);
  const args = typeof ev.payload?.args === "string" ? ev.payload.args as string : null;
  const excerpt = args ? redactedExcerpt(args, ARGS_EXCERPT_LEN) : null;
  const red = redactString(JSON.stringify(ev.payload, null, 2));
  return (
    <li className="rd-event" data-testid={`event-row-${ev.seq}`}>
      <button type="button" className="rd-event-head min-h-[40px]" onClick={() => setOpen(!open)}
              aria-expanded={open}>
        <span className="font-mono">{ev.seq}</span>
        <span className="font-mono">{ev.kind}</span>
        <span>{fmtTime(ev.occurred_at)}</span>
        {ev.trace.worker_id && <span className="font-mono truncate-1">{ev.trace.worker_id}</span>}
      </button>
      {open && (
        <div className="rd-event-body rd-secondary">
          {excerpt && (
            <p className="rd-args">
              <span className="truncate-1">{excerpt.text}</span>
              {excerpt.truncated && <span className="text-ink-soft"> …</span>}
            </p>
          )}
          <pre className="rd-payload whitespace-pre-wrap break-all">{red.text}</pre>
          <p className="font-mono text-xs">{ev.source.raw_ref}</p>
        </div>
      )}
    </li>
  );
}

// ---- the chip-node expansion -------------------------------------------
// Clicking a CHIP-bearing node opens the panel under the workflow
// section: who executed the phase (main + the worker list with wire
// statuses). Per worker WITH an inner profile -> the inner workflow
// diagram — the SAME uiProjector + carrier dispatch as zone 2, fed
// the worker's inner_meta face (the EXACT run-level mirror) + the
// worker's stated phases (reuse, no second engine). Per worker
// WITHOUT -> a plain summary (status + event count), NEVER a diagram:
// the absence law — an unbound worker's inner workflow was never
// declared, and a diagram there would be fabrication.
// DATA SOURCE LAW: the event-derived faces already in run_detail
// (tasks + stages) — complete + synchronous. The paged raw-event
// stream is NEVER the source (a partial page would claim a partial
// count as whole); the phase<->worker mapping is the query-time
// derivation: a stage_marker task's worker_id IS the
// stating event's trace.worker_id — nothing stored, nothing
// backend-side.

export interface PhaseWorkerRow {
  workerId: string;
  /** the wire status from the stages face (unknown == no row — never
   *  defaulted to done). */
  status: RunStatus;
  /** the worker's event count over the TASKS face: the evidence rows
   *  across its task nodes — each row IS a canonical event occurrence
   *  (event_id + seq + occurred_at). The complete synchronous face;
   *  the paged raw stream never feeds it. */
  eventCount: number;
  /** the worker's inner profile face (wire) — ABSENT
   *  (undefined) == the source never declared it: render the plain
   *  summary, NEVER a diagram (the absence law). */
  inner?: InnerProfileFace;
  /** the worker's stated phases — its events' observation face for
   *  the inner diagram (the phaseModel worker-filtered join). */
  phases: StepPhase[];
  /** ADDITIVE optional: the
   *  worker's derived artifact file count — PRESENT IFF > 0 (the
   *  absence law). ABSENT == the worker observed no artifacts: the
   *  row's "Artifacts" entry hides (never a dead/zero button). */
  artifactCount?: number;
}

export interface PhaseExpansionFacts {
  /** the phase node id (the declared id or the observed phase name). */
  phase: string;
  label?: string;
  /** the main stream stated this phase — root events carry no
   *  worker_id, so a stated marker without one IS the main stream's
   *  statement (the explicit-run-lifecycle collector law). */
  mainStated: boolean;
  /** the subagent workers whose events landed on the phase (the
   *  projector's chip face — >=1 by the panel's opening gate). */
  workers: PhaseWorkerRow[];
  /** ADDITIVE optional — the DAG node's stage detail (from the run's
   *  stages_detail): started/ended (stage_marker occurred_at), tokens
   *  (calculated), workers_spawned. ABSENT == no stage detail observed. */
  stageStarted?: string | null;
  stageEnded?: string | null;
  stageTokens?: { input: number | null; output: number | null };
  workersSpawned?: string[];
}

/** The panel derivation (pure): facts for the selected chip-bearing
 *  node, or null — NOTHING opens without a chip (a main-only phase,
 *  an unknown selection, or a stale selection after a refetch all
 *  yield null; the panel simply is not there). */
export function phaseExpansion(
  detail: RunDetailData,
  plan: UiPlan,
  selectedId: string | null,
): PhaseExpansionFacts | null {
  if (!selectedId) return null;
  const node = plan.nodes.find((n) => n.id === selectedId);
  // The panel opens ONLY on chip-bearing nodes (>=1 subagent
  // worker). A main-only phase has no chip — clicking opens NOTHING.
  if (!node || node.workers.length === 0) return null;
  const items = detail.tasks?.items ?? [];
  const mainStated = items.some((t) => t.source_kind === "stage_marker"
    && t.title === node.id && t.worker_id === undefined);
  const workers = node.workers.map((wid) => {
    const stage = detail.stages.find((s) => s.worker?.session_id === wid);
    const own = items.filter((t) => t.worker_id === wid);
    return {
      workerId: wid,
      status: stage?.status ?? "unknown",
      eventCount: own.reduce((n, t) => n + t.evidence.length, 0),
      // the inner face rides the worker entry (wire) — absent
      // stays absent (never null-degraded, never a stand-in). The
      // inner face's STATUSES prefer the wire's inner_phases (the
      // backend's worker-scoped observation — the live carrier);
      // the tasks-face derivation is the fallback
      // (the import/demo carrier).
      inner: stage?.worker?.inner_meta,
      phases: stage?.worker?.inner_phases ?? observedPhases(detail.tasks, wid),
      // the artifact count for this worker — the SAME name-equality
      // join the projector uses (phase_workers rows carry the resolved
      // node id). undefined when the row or the count is absent (the
      // absence law: the entry hides, never a dead/zero button).
      artifactCount: detail.phase_workers?.find(
        (pw) => pw.phase === node.id && pw.worker_id === wid,
      )?.artifact_count,
    };
  });
  const sd = detail.stages_detail?.find((x) => x.name === node.id);
  return {
    phase: node.id, label: node.label, mainStated, workers,
    stageStarted: sd?.started, stageEnded: sd?.ended,
    stageTokens: sd?.tokens, workersSpawned: sd?.workers_spawned,
  };
}

/** The inner workflow face: the SAME uiProjector + carrier dispatch as
 *  zone 2 — the worker's inner_meta (the run-level face's EXACT
 *  mirror) renders through the SAME engine, fed the worker's stated
 *  phases as the observation face. NO chip/expansion wiring rides the
 *  inner face (the panel IS the run-level node's expansion; nested
 *  expansion is not in the design's scope). */
function InnerWorkerFace({ inner, phases }: {
  inner: InnerProfileFace;
  phases: StepPhase[];
}) {
  const innerPlan = project({
    graph: inner.steps?.graph ?? null,
    reservedGroups: inner.steps?.reserved_groups ?? null,
    phases,
  });
  return (
    <div className="wf-expansion-inner" data-testid="wf-expansion-inner">
      {innerPlan.carrier === "dag" ? <WorkflowDag plan={innerPlan} />
        : innerPlan.carrier === "strip" ? <WorkflowStrip plan={innerPlan} />
        : <WorkflowRail plan={innerPlan} />}
    </div>
  );
}

/** The expansion panel (under the workflow section): who executed the
 *  phase + the per-worker faces. An unbound worker renders the plain
 *  summary (status + event count) — the diagram branch exists ONLY
 *  for a DECLARED inner face (the absence law, pinned structurally).
 *  When `runId` is present AND a worker row carries
 *  a positive artifact_count, the row becomes a whole-row link to the
 *  worker's artifacts face (the mockup's role=link treatment) with an
 *  "Artifacts →" affordance; the absence law hides the entry when the
 *  count is absent/0. */
export function PhaseExpansion({ facts, onClose, runId }: {
  facts: PhaseExpansionFacts;
  /** the close control (the chip re-click also toggles); absent ==
   *  no close button (the face stays a plain reading panel). */
  onClose?: () => void;
  /** The run id — when present
   *  AND a worker row carries a positive artifact_count, the row
   *  becomes a whole-row link to the worker's artifacts face. Absent
   *  == no link (the rows stay plain reading panels). */
  runId?: string;
}) {
  return (
    <div className="wf-expansion" data-testid="wf-expansion">
      <div className="wf-expansion-head">
        <span className="wf-expansion-title font-mono">
          {facts.label ?? facts.phase}
        </span>
        <span className="wf-expansion-sub">
          {facts.workers.length} worker{facts.workers.length > 1 ? "s" : ""} executed this phase
        </span>
        {(facts.stageStarted || facts.stageTokens || (facts.workersSpawned && facts.workersSpawned.length > 0)) && (
          <span className="wf-expansion-sub font-mono" data-testid="wf-stage-detail">
            {facts.stageStarted && <span>start {fmtTime(facts.stageStarted)} · </span>}
            {facts.stageEnded && <span>end {fmtTime(facts.stageEnded)} · </span>}
            {facts.stageTokens && <span>{facts.stageTokens.input ?? "—"} in · {facts.stageTokens.output ?? "—"} out · </span>}
            {facts.workersSpawned && facts.workersSpawned.length > 0 && (
              <span>{facts.workersSpawned.length} worker{facts.workersSpawned.length > 1 ? "s" : ""} spawned</span>
            )}
          </span>
        )}
        {onClose && (
          <button type="button" className="wf-expansion-close"
                  onClick={onClose} aria-label="Close phase expansion">
            ×
          </button>
        )}
      </div>
      {facts.mainStated && (
        <p className="wf-expansion-main text-sm text-ink-soft">
          main agent executed this phase
        </p>
      )}
      <ul className="wf-expansion-workers">
        {facts.workers.map((w) => {
          // the gate (the absence law): the entry rides ONLY when the
          // count is present AND > 0 AND the run id is known. An
          // absent/0 count means the row stays a plain reading panel
          // (never a dead/zero button).
          const gated = w.artifactCount !== undefined && w.artifactCount > 0
            && runId !== undefined;
          const body = (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono">{w.workerId}</span>
                <StatusChip status={w.status} />
                {gated && (
                  <span className="artifacts-btn artifacts-btn-row">Artifacts →</span>
                )}
              </div>
              {w.inner ? (
                <InnerWorkerFace inner={w.inner} phases={w.phases} />
              ) : (
                <p className="wf-expansion-summary text-sm text-ink-soft">
                  {w.eventCount} events · no inner workflow declared
                </p>
              )}
            </>
          );
          return (
            <li key={w.workerId} className="wf-expansion-worker"
                data-testid={`wf-expansion-worker-${w.workerId}`}>
              {gated ? (
                <a href={`#/run/${encodeURIComponent(runId)}/worker/${encodeURIComponent(w.workerId)}/artifacts`}
                   className="wf-expansion-worker-link">
                  {body}
                </a>
              ) : (
                body
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/** The run-level "Artifacts →" entry (the pagehead). The absence law:
 *  the entry rides ONLY when the count is present AND > 0; an absent/0
 *  count renders NOTHING (never a dead/zero button — a run with no
 *  main-agent artifacts offers no entry). */
export function RunArtifactsEntry({ runId, count }: {
  runId: string;
  /** the run's main-agent artifact file count — PRESENT IFF > 0 (the
   *  absence law). ABSENT/0 == no entry (never a dead button). */
  count?: number;
}) {
  if (count === undefined || count <= 0) return null;
  return (
    <a href={`#/run/${encodeURIComponent(runId)}/artifacts`}
       className="artifacts-btn"
       title={`${count} artifact file${count > 1 ? "s" : ""} on this run`}>
      Artifacts <span className="font-mono">({count})</span> →
    </a>
  );
}

export default function RunDetail({ datasourceEndpoint, runId, invalidateSignal }: {
  datasourceEndpoint?: string; runId: string; invalidateSignal?: number;
}) {
  const datasources = useDatasourceEntries(datasourceEndpoint);
  const ds = datasources[0];
  const [detail, setDetail] = useState<RunDetailData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [events, setEvents] = useState<CanonicalEvent[]>([]);
  const [nextAfterSeq, setNextAfterSeq] = useState<number | null>(null);
  // the always-current events cursor (mirrors nextAfterSeq). The invalidate
  // effect reads THIS (not the state) so a tick landing right after a run
  // switch can never use the previous run's stale cursor — the ref is reset
  // to null on every run/ds change and updated on every fetch.
  const cursorRef = useRef<number | null>(null);
  const [query, setQuery] = useState("");
  const [kindFilter, setKindFilter] = useState("");
  const [workerFilter, setWorkerFilter] = useState("");
  // Raw Events folds by default (predictions folded up) — the fact
  // stream is the SECONDARY tier; the graph face carries the reading.
  const [eventsOpen, setEventsOpen] = useState(false);
  // The chip-node selection — the expansion panel opens on a
  // CHIP-bearing node only (the handler rides WorkflowDag's gate; a
  // re-click toggles it closed). A main-only phase never selects.
  const [expandedPhase, setExpandedPhase] = useState<string | null>(null);
  // The panel is ANCHORED to the node it was opened
  // from, not dropped below the whole graph. The position is a MEASURED
  // fact (getBoundingClientRect of the clicked node against a
  // position:relative scope) — it holds at every node count / width with
  // no layout magic constants. `anchor` null == not measured yet: the
  // panel keeps its in-flow (below-graph) position; the CSS container
  // query also degrades it to flow on narrow panes (the node ring +
  // proximity keep the connection implied there).
  //   - the panel's x is CLAMPED inside the scope (a chip on the LAST
  //     node must not run off the right edge); `caretLeft` keeps the
  //     caret on the NODE even when the clamp shifts the panel.
  //   - `reserve` (px) = how far the anchored panel reaches below the
  //     graph face; the WorkflowDag spacer pushes the progress row (and
  //     everything below) clear of it — the opened panel never covers
  //     the progress caption or the next Section. Measured, never a
  //     constant; 0 whenever the panel is not lifted out of flow.
  const wfScopeRef = useRef<HTMLDivElement | null>(null);
  const expansionRef = useRef<HTMLDivElement | null>(null);
  const [anchor, setAnchor] =
    useState<{ left: number; top: number; caretLeft: number } | null>(null);
  const [reserve, setReserve] = useState(0);

  const measureAnchor = useCallback(() => {
    const scope = wfScopeRef.current;
    if (!scope || !expandedPhase) { setAnchor(null); return; }
    const node = scope.querySelector<SVGGElement>(
      `[data-testid="wf-node-${expandedPhase}"]`);
    if (!node) { setAnchor(null); return; }
    const sr = scope.getBoundingClientRect();
    const nr = node.getBoundingClientRect();
    const centerX = nr.left - sr.left + nr.width / 2;    // node centre-x
    // the panel width IS the CSS cap; clamp its centre so the panel
    // stays inside the scope at every node position (the last-node
    // case) — no run-off, no clipping.
    const panelW = Math.min(EXPANSION_MAX_W_PX, sr.width);
    const left = Math.min(Math.max(centerX, panelW / 2),
                          sr.width - panelW / 2);
    const top = nr.bottom - sr.top + EXPANSION_GAP_PX; // just below it
    // the caret keeps pointing at the NODE when the panel is clamped:
    // the node's centre-x relative to the wrapper's left edge.
    const caretLeft = centerX - (left - panelW / 2);
    // functional + equality-guarded: a re-measure that lands on the same
    // spot never re-renders (ResizeObserver can't loop).
    setAnchor((prev) => (prev && prev.left === left && prev.top === top
      && prev.caretLeft === caretLeft)
      ? prev : { left, top, caretLeft });
  }, [expandedPhase]);

  // the reserve: how far the anchored panel reaches below the graph.
  // ONLY when the panel is actually lifted out of flow — the narrow-pane
  // container query degrades the wrapper to static (in flow, below the
  // graph), where it pushes the sections down by itself and a reserve
  // would double-count. Reading the COMPUTED position keeps the
  // responsive decision in CSS (the view carries zero width-branching).
  const measureReserve = useCallback(() => {
    const scope = wfScopeRef.current;
    const wrapper = expansionRef.current;
    const settle = (px: number) =>
      setReserve((prev) => (prev === px ? prev : px));
    if (!scope || !wrapper || !expandedPhase) { settle(0); return; }
    if (getComputedStyle(wrapper).position !== "absolute") {
      settle(0); return;
    }
    // the FIRST svg.wf-graph in the scope = the run-level graph (the
    // panel's inner face renders after it in document order).
    const svg = scope.querySelector("svg.wf-graph");
    if (!svg) { settle(0); return; }
    const wr = wrapper.getBoundingClientRect();
    const sr = svg.getBoundingClientRect();
    settle(Math.max(0, Math.ceil(wr.bottom - sr.bottom)));
  }, [expandedPhase]);

  useLayoutEffect(() => {
    measureAnchor();
    const scope = wfScopeRef.current;
    if (!scope) return;
    if (typeof ResizeObserver === "undefined") {
      const onResize = () => measureAnchor();
      window.addEventListener("resize", onResize);
      return () => window.removeEventListener("resize", onResize);
    }
    // re-anchor whenever the workflow face resizes (pane / window) — the
    // measured position stays true at any container width.
    const ro = new ResizeObserver(() => measureAnchor());
    ro.observe(scope);
    return () => ro.disconnect();
  }, [measureAnchor]);

  const load = useCallback(async () => {
    if (!ds) return;
    try {
      const d = await fetchRunDetail(ds, runId);
      setDetail(d);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, [ds, runId]);

  useEffect(() => { void load(); }, [load]);

  const loadEvents = useCallback(async (after?: number) => {
    if (!ds) return;
    try {
      const page = await listRunEvents(ds, runId, after);
      // Live feed: APPEND the new events (after=cursor) + cap at the latest
      // 500 so a long live session never grows unbounded. No reset -> no flicker.
      // The full-fetch arm (after===undefined) REPLACES atomically in the same
      // setState — we never pre-clear to [] first, so there is no blank frame
      // between "old events gone" and "new events here" (no flicker
      // / no stale in ANY mode).
      setEvents((prev) => (after === undefined ? page.items : appendCappedEvents(prev, page.items, 500)));
      setNextAfterSeq(page.next_after_seq);
      cursorRef.current = page.next_after_seq;
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, [ds, runId]);

  // run/ds switch: do NOT pre-clear events to [] (that blank frame is the
  // flicker). The initial full fetch below REPLACES the list atomically; the
  // ref cursor is reset so a concurrent invalidate tick can never read the
  // previous run's cursor. The fetch is the single source of the new face.
  useEffect(() => {
    cursorRef.current = null;
    if (ds) void loadEvents();
  }, [ds, runId, loadEvents]);

  // SSE invalidation tick -> refetch the run faces (they stay live) and
  // APPEND new events after the cursor (no reset, no flicker). The
  // offline-gap recovery rides this same append — App bumps the tick on the
  // ->"live" transition, so missed events come back via after=cursor.
  // The cursor is read from cursorRef (always current) so a tick that lands
  // right after a run switch can never use the stale previous-run cursor —
  // the effect deliberately depends ONLY on invalidateSignal, not on the
  // cursor state, so it fires exactly once per tick with the live value.
  useEffect(() => {
    if (invalidateSignal) {
      void load();
      void loadEvents(cursorRef.current ?? undefined);
    }
  }, [invalidateSignal, load, loadEvents]);

  // ---- the PROJECTED workflow face (zone 2) --------------------------
  // The projector input carries NO identity field (structural law):
  // declared graph + reserved groups in, plan out; the carrier pick is
  // the declared layout verbatim with the rail default. The OBSERVATION
  // face IS the wire's `steps.phases` face
  // (SINGLE SOURCE): `detail?.steps?.phases ?? []` REPLACES the tasks-derived
  // observedPhases(...) at the RUN level — no coexistence, no
  // double-count. ABSENT steps.phases (the absence law: the binding
  // profile declares no artifact row with a path) projects to [] ->
  // every declared node renders `No progress reported` — never a crash, never
  // a fabricated carrier. The tasks projection still rides the zone
  // through the phase<->worker chip statements (below); the WORKER
  // inner face (phaseExpansion) keeps its OWN tasks-derived projection
  // (observedPhases(detail.tasks, wid) — a different projection,
  // untouched by the single-source swap).
  const plan = useMemo(() => project({
    graph: detail?.steps?.graph ?? null,
    reservedGroups: detail?.steps?.reserved_groups ?? null,
    phases: detail?.steps?.phases ?? [],
    // the phase<->worker statements: the wire's derived
    // phase_workers face when present (the LIVE carrier — worker-
    // stated markers); the tasks-face derivation
    // (the import/demo carrier) as the fallback. Absence stays
    // absence — pickPhaseWorkers returns [] and no chip rides.
    phaseWorkers: pickPhaseWorkers(detail),
    // the fix-loop face: the wire's derived
    // node_reworks face when present (iteration_marker counts resolved to
    // the gating node); ABSENT stays absence -> every node's reworkCount
    // is null and no ↻×N badge rides (the absence law).
    nodeReworks: detail?.node_reworks ?? null,
  }), [detail]);

  // the panel facts for the selected chip node — null ==
  // nothing opens: no selection, a main-only phase, or a stale
  // selection after a refetch (the node no longer carries the chip).
  const expansion = useMemo(
    () => (detail ? phaseExpansion(detail, plan, expandedPhase) : null),
    [detail, plan, expandedPhase]);

  // the reserve is measured once the panel is MOUNTED and anchored (the
  // anchor state lands a render after the click) and re-measured
  // whenever the anchor moves or the panel's facts change (a refetch
  // can resize it). The equality guard inside measureReserve keeps a
  // settled value from re-rendering.
  useLayoutEffect(() => {
    measureReserve();
  }, [measureReserve, anchor, expansion]);

  // the chip-node toggle: a CHIP-bearing node's activation opens /
  // closes its expansion. Nodes without subagents never carry the
  // handler (WorkflowDag's `n.workers.length > 0` gate) — a main-only
  // phase opens nothing.
  const handleChip = (id: string) =>
    setExpandedPhase((cur) => (cur === id ? null : id));

  const kinds = useMemo(
    () => Array.from(new Set(events.map((e) => e.kind))).sort(), [events]);
  const workers = useMemo(
    () => Array.from(new Set(events.map((e) => e.trace.worker_id)
      .filter((w): w is string => Boolean(w)))).sort(), [events]);

  const shown = useMemo(() => events.filter((e) =>
    eventMatches(e, query)
    && (!kindFilter || e.kind === kindFilter)
    && (!workerFilter || e.trace.worker_id === workerFilter)),
    [events, query, kindFilter, workerFilter]);

  // Virtualize the raw-events list so a long run (hundreds of
  // events) does NOT render every row at once — the section is bounded by a
  // scroll viewport, and only the visible window (+ overscan) is in the DOM.
  // `estimateSize` matches the closed head's min-h (40px); `measureElement`
  // re-measures each row so an EXPANDED row (the open payload body, variable
  // height) keeps the window correct without a fixed-height guess. The count
  // is gated on eventsOpen so a FOLDED section mounts zero rows (the virtual
  // scroll element is not in the tree yet).
  const eventsParentRef = useRef<HTMLDivElement | null>(null);
  const eventVirtualizer = useVirtualizer({
    count: eventsOpen ? shown.length : 0,
    getScrollElement: () => eventsParentRef.current,
    estimateSize: () => 40,
    overscan: 6,
  });

  if (!ds) {
    return <div className="p-4 text-ink-soft">{NO_DATASOURCE_TEXT}</div>;
  }
  if (error) {
    return <div className="p-4"><ErrorPanel message={error} onRetry={() => void load()} /></div>;
  }
  if (!detail) {
    return <div className="p-4 text-ink-soft" data-testid="rd-loading">Loading…</div>;
  }

  const main = detail.stages.find((s) => s.name === "main");
  const graph = detail.steps?.graph;

  return (
    <div className="rd-root p-4 flex flex-col gap-4" data-testid="run-detail">
      {/* zone 1 — Run Overview */}
      <header className="rd-overview">
        <a href="#/runs"
           className="inline-flex items-center gap-1 text-sm text-ink-soft hover:text-ink"
           style={{ marginBottom: "0.4rem" }}>
          ← Runs
        </a>
        <h1 className="text-xl font-semibold truncate-1 max-w-[560px]"
            title={detail.title ?? undefined}>
          {detail.title ?? "Untitled"}
        </h1>
        <div className="flex flex-wrap items-center gap-2 mt-2">
          <StatusChip status={foldStatus(detail)} />
          <RunArtifactsEntry runId={runId} count={detail.artifact_count} />
          {detail.profile_meta && (
            <span className="chip" title={`profile: ${detail.profile_meta.id}`}>
              <span className="font-mono truncate-1">
                {detail.profile_meta.display_name ?? detail.profile_meta.id}
              </span>
            </span>
          )}
          <span className="text-sm text-ink-soft">started {fmtTime(detail.started)}</span>
          {detail.tokens && (
            <span className="chip" title="token usage — input / output">
              <span className="font-mono">
                {detail.tokens.input ?? "—"} in · {detail.tokens.output ?? "—"} out
              </span>
            </span>
          )}
        </div>
        <OverviewBadges detail={detail} />
      </header>

      {/* zone 2 — Workflow: the PROJECTED face (declared data only).
          The carrier pick (uiProjector) renders the dag graph when the
          declared profile has edges — the dependency structure SEEN.
          The dag nodes carry the QUIET subagent bridge chip;
          activating a CHIP-bearing node opens the expansion panel
          ANCHORED to that node (a measured position beneath it + a
          caret + a ring on the node) so it reads as unfolding FROM the
          node, not a detached card below the graph. */}
      <Section label="Workflow" id="workflow-heading">
        <div className="wf-scope" ref={wfScopeRef}>
          {graph ? (
            plan.carrier === "dag" ? (
              <WorkflowDag plan={plan} onNodeSelect={handleChip}
                           expandedId={expansion ? expansion.phase : null}
                           expansionReserve={reserve} />
            ) : plan.carrier === "strip" ? <WorkflowStrip plan={plan} />
              : <WorkflowRail plan={plan} />
          ) : (
            <p className="text-ink-soft" data-testid="wf-absent">
              No declared workflow profile for this run.
            </p>
          )}
          {expansion && (
            <div ref={expansionRef}
                 className={`wf-expansion-anchor${anchor ? " wf-anchored" : ""}`}
                 style={anchor ? { left: anchor.left, top: anchor.top } : undefined}>
              {anchor && (
                <span className="wf-expansion-caret" aria-hidden="true"
                      style={{ left: anchor.caretLeft }} />
              )}
              <PhaseExpansion facts={expansion} runId={runId}
                              onClose={() => setExpandedPhase(null)} />
            </div>
          )}
        </div>
      </Section>

      {/* zone 3 — Workers: the run's worker-group facts verbatim */}
      <Section label="Workers" id="stages-heading">
        <ul className="flex flex-col gap-2">
          {detail.stages.map((s, i) => (
            <li key={`${s.name}-${i}`}
                className={`card p-3 stage-rail ${STAGE_RAIL_CLASS[s.status] ?? "stage-rail-unknown"}`}
                data-testid={`stage-row-${i}`}>
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono">{s.name || `worker ${i}`}</span>
                <StatusChip status={s.status} />
                <span className="text-sm text-ink-soft">
                  {fmtTime(s.started)} → {s.ended ? fmtTime(s.ended) : "—"}
                </span>
                {detail.stage_tokens?.[s.name] && (
                  <span className="chip" title={`stage tokens: ${s.name}`}>
                    <span className="font-mono">
                      {detail.stage_tokens[s.name].input ?? "—"} in ·{" "}
                      {detail.stage_tokens[s.name].output ?? "—"} out
                    </span>
                  </span>
                )}
              </div>
              {s.worker && (
                <dl className="mt-2 grid gap-1 text-sm">
                  {s.worker.model && (
                    <div className="flex gap-2 min-w-0">
                      <dt className="text-ink-soft shrink-0">Model</dt>
                      <dd className="font-mono min-w-0 truncate-1">{s.worker.model}</dd>
                    </div>
                  )}
                  {s.worker.goal && (
                    <div className="flex gap-2 min-w-0">
                      <dt className="text-ink-soft shrink-0">Goal</dt>
                      {/* the goal is CONTENT (design-system: "wrapping is
                          content's right") — it WRAPS inside the card, never
                          bleeds past the edge. min-w-0 lets the grid row
                          shrink; word-break keeps long tokens inside. */}
                      <dd className="min-w-0 break-words">{s.worker.goal}</dd>
                    </div>
                  )}
                  <div className="flex gap-2 min-w-0">
                    <dt className="text-ink-soft shrink-0">Tools</dt>
                    <dd>({s.worker.tools_total})</dd>
                  </div>
                  {s.worker.summary && (
                    <div className="flex gap-2 min-w-0">
                      <dt className="text-ink-soft shrink-0">Summary</dt>
                      <dd className="clamp-2">{s.worker.summary}</dd>
                    </div>
                  )}
                </dl>
              )}
            </li>
          ))}
        </ul>
        {main === undefined && detail.stages.length === 0 && (
          <p className="text-ink-soft">No stage facts observed for this run.</p>
        )}
      </Section>

      {/* zone 4 — Raw Events: the paged fact stream, FOLDED by default
          (predictions folded up) — the secondary tier. */}
      {ds && (
        <section className="ds-section" aria-labelledby="raw-events-heading">
          <div className="flex items-center justify-between gap-2">
            <h2 className="ds-sect" id="raw-events-heading">
              Raw Events
              {events.length > 0 && (
                <span className="rd-fold-count"> · {events.length}</span>
              )}
            </h2>
            <button type="button"
                    className="rd-fold-btn"
                    onClick={() => setEventsOpen(!eventsOpen)}
                    aria-expanded={eventsOpen}
                    data-testid="raw-events-toggle">
              {eventsOpen ? "Hide" : "Show"}
            </button>
          </div>
          {eventsOpen && (
            <>
              <div className="flex flex-wrap gap-2 mb-2">
                <Input placeholder="Search kind / name / status / seq / raw_ref"
                       value={query} onChange={(e) => setQuery(e.target.value)}
                       aria-label="Search events" />
                <Select value={kindFilter} onChange={(e) => setKindFilter(e.target.value)}
                        aria-label="Filter by kind">
                  <option value="">All kinds</option>
                  {kinds.map((k) => <option key={k} value={k}>{k}</option>)}
                </Select>
                <Select value={workerFilter} onChange={(e) => setWorkerFilter(e.target.value)}
                        aria-label="Filter by worker">
                  <option value="">All workers</option>
                  {workers.map((w) => <option key={w} value={w}>{w}</option>)}
                </Select>
              </div>
              <p className="text-sm text-ink-soft mb-2" data-testid="events-count">
                {shown.length} of {events.length} loaded events
              </p>
              <div ref={eventsParentRef} className="rd-events-virtual"
                   data-testid="events-virtual"
                   style={{ height: 420, overflowY: "auto" }}>
                <div className="rd-events-virtual-sizer"
                     style={{ height: eventVirtualizer.getTotalSize(),
                              position: "relative", width: "100%" }}>
                  {eventVirtualizer.getVirtualItems().map((vi) => {
                    const ev = shown[vi.index];
                    return (
                      <div key={ev.event_id} data-index={vi.index}
                           ref={eventVirtualizer.measureElement}
                           className="rd-events-virtual-row"
                           style={{ position: "absolute", top: 0, left: 0,
                                    width: "100%",
                                    transform: `translateY(${vi.start}px)` }}>
                        <EventRow ev={ev} />
                      </div>
                    );
                  })}
                </div>
              </div>
              {nextAfterSeq !== null && (
                <Button className="mt-2" onClick={() => void loadEvents(nextAfterSeq)}>
                  Load more
                </Button>
              )}
              {events.length === 0 && (
                <p className="text-ink-soft">No events loaded for this run.</p>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}
