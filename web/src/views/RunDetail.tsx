// RunDetail — 12/12 全砍 REWRITE (Roy 12/12 ruling: 全砍，零向後兼容).
// The six-zone V2 reading order is REPLACED by the fact-only zone set:
//   1. Run Overview  — title (single line, full value on title), status
//      chip (dual-coded), started, the declared profile chip
//      (profile_meta — id + display prose ONLY, K4/K5), copy run_id.
//      NO methodology/recognition chip: identification rides nothing.
//   2. Workflow      — the PROJECTED face: the pure projector
//      (uiProjector) picks rail/dag/strip from the run's DECLARED
//      profile data (steps.graph + steps.reserved_groups); every
//      carrier renders the plan ONLY — NO face is keyed on a run's
//      identity (the projector input carries no identity field; the
//      structural enforcement of the ruling). Absent declaration ->
//      the honest empty sentence (dark law: never blank, never 無).
//   3. Tasks         — the fact-gated wire projection (detail.tasks);
//      ABSENT == "No task data observed for this run."
//   4. Stages        — the run's worker-group facts verbatim (name /
//      status / started / ended / model / goal / Tools (N) / summary).
//   5. Raw Events    — LAST: the full paged fact stream with a
//      client-side search box over the fields the row surfaces (kind /
//      payload.name / payload.status / seq / raw_ref), kind + worker
//      selects, and the inline inspector (redacted excerpt) as a
//      clearly SECONDARY tier. Counts are stated over the LOADED pages
//      only — the cursor pagination walk never claims to filter the
//      whole stream.
// Honesty laws carried UNCHANGED: null/absent fields render the stated
// fallback; 缺 != 0; unobserved is never a failure claim; the
// no-href-hash law (F-T4-R1) binds every face; duration is NEVER
// derived client-side (ruling A: the server's faces only).
// Narrow master-detail panes: EVERY responsive face here is CSS
// (container queries on .rd-root + the existing media rules) — the
// component has zero JS width-branching code.
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  getRunDetail as fetchRunDetail,
  listRunEvents,
  type CanonicalEvent,
  type RunDetail as RunDetailData, type RunStatus,
} from "../api";
import { useDatasourceEntries } from "../endpointSync";
// v0.0.11 K5 (§4b/§4c): the pure projector + the data-driven carriers
// the plan picks. The dispatch on plan.carrier renders rail/dag/strip
// purely from the run's declared profile data — the rail arm is the
// generic default. No methodology-specific carrier exists (DELETED,
// zero trace — Roy 12/12).
import { project } from "../uiProjector";
import { observedPhases } from "../phaseModel";
import WorkflowDag from "./WorkflowDag";
import WorkflowStrip from "./WorkflowStrip";
import WorkflowRail from "./WorkflowRail";
import TaskHierarchy from "./TaskHierarchy";
import OverviewBadges from "./OverviewBadges";
import { sectionAnchors } from "../anchorModel";
import { redactedExcerpt, redactString } from "../redact";
import { Section } from "../components/Section";
import {
  StatusChip, CopyButton, fmtTime, ErrorPanel, Button, Input, Select,
  NO_DATASOURCE_TEXT,
} from "./shared";

// Long args render as an explicit excerpt with an expand-to-full control —
// the full string is ALREADY in the RunDetail response, so expanding reads
// from that one API object (no fabricated event↔tool association).
const ARGS_EXCERPT_LEN = 160;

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

export default function RunDetail({ datasourceEndpoint, runId, invalidateSignal }: {
  datasourceEndpoint?: string; runId: string; invalidateSignal?: number;
}) {
  const datasources = useDatasourceEntries(datasourceEndpoint);
  const ds = datasources[0];
  const [detail, setDetail] = useState<RunDetailData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [events, setEvents] = useState<CanonicalEvent[]>([]);
  const [nextAfterSeq, setNextAfterSeq] = useState<number | null>(null);
  const [query, setQuery] = useState("");
  const [kindFilter, setKindFilter] = useState("");
  const [workerFilter, setWorkerFilter] = useState("");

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
      setEvents((prev) => (after === undefined ? page.items : [...prev, ...page.items]));
      setNextAfterSeq(page.next_after_seq);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, [ds, runId]);

  useEffect(() => {
    setEvents([]);
    setNextAfterSeq(null);
    if (ds) void loadEvents();
  }, [ds, runId, loadEvents]);

  // SSE invalidation tick -> refetch detail + first events page (the same
  // cadence contract the runs list rides; never a fake row insert).
  useEffect(() => {
    if (invalidateSignal) {
      void load();
      setEvents([]);
      setNextAfterSeq(null);
      void loadEvents();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invalidateSignal]);

  // ---- the PROJECTED workflow face (zone 2) --------------------------
  // The projector input carries NO identity field (structural law):
  // declared graph + reserved groups in, plan out; the carrier pick is
  // the declared layout verbatim with the rail default. The OBSERVATION
  // face rides the wire's tasks projection (the pure phaseModel
  // derivation: stage_marker task titles ARE the stated stage names) —
  // a stated absence projects to null statuses, never a stand-in.
  const plan = useMemo(() => project({
    graph: detail?.steps?.graph ?? null,
    reservedGroups: detail?.steps?.reserved_groups ?? null,
    phases: observedPhases(detail?.tasks),
  }), [detail]);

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

  if (!ds) {
    return <div className="p-4 text-ink-soft">{NO_DATASOURCE_TEXT}</div>;
  }
  if (error) {
    return <div className="p-4"><ErrorPanel message={error} onRetry={() => void load()} /></div>;
  }
  if (!detail) {
    return <div className="p-4 text-ink-soft" data-testid="rd-loading">Loading…</div>;
  }

  const anchors = sectionAnchors({ hasDatasource: Boolean(ds) });
  const main = detail.stages.find((s) => s.name === "main");
  const graph = detail.steps?.graph;

  return (
    <div className="rd-root p-4 flex flex-col gap-4" data-testid="run-detail">
      {/* zone 1 — Run Overview */}
      <header className="rd-overview">
        <h1 className="text-xl font-semibold truncate-1 max-w-[560px]"
            title={detail.title ?? undefined}>
          {detail.title ?? "Untitled"}
        </h1>
        <div className="flex flex-wrap items-center gap-2 mt-2">
          <StatusChip status={foldStatus(detail)} />
          {detail.profile_meta && (
            <span className="chip" title={`profile: ${detail.profile_meta.id}`}>
              <span className="font-mono truncate-1">
                {detail.profile_meta.display_name ?? detail.profile_meta.id}
              </span>
            </span>
          )}
          <span className="text-sm text-ink-soft">started {fmtTime(detail.started)}</span>
          <CopyButton text={detail.run_id} />
        </div>
        <OverviewBadges detail={detail} />
        <div className="mt-2">
          <nav className="rd-anchors" aria-label="Section anchors">
            {anchors.map((a) => (
              <button key={a.id} type="button" className="rd-anchor"
                      onClick={() => document.getElementById(a.id)?.scrollIntoView()}>
                {a.label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* zone 2 — Workflow: the projected face (declared data only) */}
      <Section label="Workflow" id="workflow-heading">
        {graph ? (
          plan.carrier === "dag" ? <WorkflowDag plan={plan} />
            : plan.carrier === "strip" ? <WorkflowStrip plan={plan} />
            : <WorkflowRail plan={plan} />
        ) : (
          <p className="text-ink-soft" data-testid="wf-absent">
            No declared workflow profile for this run.
          </p>
        )}
      </Section>

      {/* zone 3 — Tasks: the fact-gated wire projection */}
      <Section label="Tasks" id="tasks-heading">
        {detail.tasks ? (
          <TaskHierarchy detail={detail.tasks} />
        ) : (
          <p className="text-ink-soft">No task data observed for this run.</p>
        )}
      </Section>

      {/* zone 4 — Stages: the run's worker-group facts verbatim */}
      <Section label="Stages" id="stages-heading">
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
              </div>
              {s.worker && (
                <dl className="mt-2 grid gap-1 text-sm">
                  {s.worker.model && (
                    <div className="flex gap-2">
                      <dt className="text-ink-soft">Model</dt>
                      <dd className="font-mono truncate-1">{s.worker.model}</dd>
                    </div>
                  )}
                  {s.worker.goal && (
                    <div className="flex gap-2">
                      <dt className="text-ink-soft">Goal</dt>
                      <dd className="truncate-1">{s.worker.goal}</dd>
                    </div>
                  )}
                  <div className="flex gap-2">
                    <dt className="text-ink-soft">Tools</dt>
                    <dd>({s.worker.tools_total})</dd>
                  </div>
                  {s.worker.summary && (
                    <div className="flex gap-2">
                      <dt className="text-ink-soft">Summary</dt>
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

      {/* zone 5 — Raw Events: the paged fact stream */}
      {ds && (
        <Section label="Raw Events" id="raw-events-heading">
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
          <ul className="flex flex-col gap-1">
            {shown.map((ev) => <EventRow key={ev.event_id} ev={ev} />)}
          </ul>
          {nextAfterSeq !== null && (
            <Button className="mt-2" onClick={() => void loadEvents(nextAfterSeq)}>
              Load more
            </Button>
          )}
          {events.length === 0 && (
            <p className="text-ink-soft">No events loaded for this run.</p>
          )}
        </Section>
      )}
    </div>
  );
}
