// RunDetail — v0.0.3.1 blade-4 information architecture. Five zones, top to
// bottom, over the FROZEN RunDetail API shape (no new fields — Review Focus 5):
//   1. Run Overview    objective + full run_id w/ copy, status chip DERIVED
//                      from stages, runtime/datasource from what workers
//                      actually carry, started + ended/duration ONLY when
//                      deriveRunTiming can prove them (partial -> 來源未齊全).
//   2. Execution Timeline  timelineRows(): stages ordered by started, the
//                      missing-time bucket appended in seq order tagged
//                      時間未提供; each row expands to the worker's tool
//                      (activity) rows — stage/activity stay separate layers.
//   3./4. Methodology Analysis + Evidence Drill-down  -> InterpretationPanel.
//   5. Outcome / Verification  static honest card — the API carries no
//                      test/build/commit data; nothing is invented.
// Honesty rules carried from v0.0.3: 'Tools (N)' uses tools_total (never the
// capped array length); stage kinds shown verbatim; null/absent fields render
// the stated fallback, never a placeholder claiming data exists.
// v0.0.3.2 T5: colors are token-backed utilities/names only (.card/.chip/
// .band-muted + real-token tailwind classes; the transitional alias block is
// retired). Narrow master-detail column reading is handled by flex-wrap +
// break rules — the component itself has zero width-branching code.
// v0.0.6 T4 (design §5.5) — methodology-specific split, keyed PURELY on the
// presence of the additive `steps` key (railRows() == null otherwise;
// Review Focus 4): recognized+descriptor runs render the SuperpowersWorkflow
// rail as PRIMARY with the old timeline folded into a 「事實流」 section
// (structure preserved; the drawer's delegation buttons open it via
// details.open + scrollIntoView — never an href hash, F-T4-R1); every
// other run —
// unrecognized / insufficient-evidence / unknown / ambiguous (v0.0.7.1 T1:
// the one recognition-keyed split, inside railRows — generic view even
// when steps is present) / recognized-without-
// descriptor / old server — keeps the generic view and gains a paged 「事件
// 流」 section (data-testid="events-page") and the recognition wording
// card. Absent additive fields == degrade to the CURRENT view, never a
// blank page.
// v0.0.7 T3 (design §3.4): the static artifact empty card is RETIRED —
// both arms mount the event-driven ArtifactLane (data-testid="artifact-
// lane") after the split block; its state (data | write-calls-silent |
// empty — FB-07-1 three-state fix) keys off the additive `artifacts` key
// and the run's WRITE tool rows — never off a guess, never off a server
// release label (a label can't proxy the store era).
import { useCallback, useEffect, useState } from "react";
import {
  getRunDetail as fetchRunDetail,
  getRunInterpretation,
  listRunEvents,
  type CanonicalEvent, type DataSourceEntry, type InterpretationResponse,
  type RunDetail as RunDetailData,
} from "../api";
import { useDatasourceEntries } from "../endpointSync";
import { deriveRunTiming, timelineRows, type TimelineRow } from "../runModel";
import { UNTITLED, methodologyState } from "../runRow";
import { shortId, findSkeletonTier, payloadPreview } from "../evidence";
import { redactedExcerpt } from "../redact";
import { fullValueTitle } from "../truncate";
import { recognitionCopy, railRows, workerLinkUnconfirmed,
  WORKER_LINK_UNCONFIRMED_TEXT } from "../stepsModel";
import InterpretationPanel from "./InterpretationPanel";
import SuperpowersWorkflow from "./SuperpowersWorkflow";
import ArtifactLane from "./ArtifactLane";
import OverviewBadges from "./OverviewBadges";
import VerificationPanel from "./VerificationPanel";
import {
  StatusChip, NoDevActivityChip, CopyButton, fmtTime, ErrorPanel,
  Button,
} from "./shared";

// Long args render as an explicit excerpt with an expand-to-full control —
// the full string is ALREADY in the RunDetail response, so expanding reads
// from that one API object (no fabricated event↔tool association).
const ARGS_EXCERPT_LEN = 160;

function ActivityRow({ tool, index }: { tool: TimelineRow["activities"][number]; index: number }) {
  const [full, setFull] = useState(false);
  const args = tool.args ?? "";
  const needsExcerpt = args.length > ARGS_EXCERPT_LEN;
  // F1 redact-before-slice: redactedExcerpt masks the FULL string first and
  // only then applies the char window (see redact.ts for the length
  // behaviour). The window is now over the MASKED rendering; the banner's
  // char counts below stay anchored to the ORIGINAL args length.
  const red = redactedExcerpt(args, full ? args.length : ARGS_EXCERPT_LEN);
  return (
    <li key={`${tool.name}:${tool.ts ?? "-"}:${index}`}
        className="text-xs card band-muted p-2">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-ink truncate-1" title={tool.name}>{tool.name}</span>
        {/* color + text dual-coded; hues as dot only */}
        <span className="inline-flex items-center gap-1 text-ink">
          <span aria-hidden className={`w-2 h-2 rounded-full ${tool.ok ? "bg-success" : "bg-error"}`} />
          {tool.ok ? "Success" : "Failed"}
        </span>
        <span className="text-ink-soft">{tool.ts ? fmtTime(tool.ts) : "Time not provided"}</span>
        {needsExcerpt && (
          <Button
            variant="secondary"
            onClick={() => setFull((v) => !v)}
            aria-expanded={full}
            className="ml-auto px-2 text-xs"
          >
            {full ? "Collapse full content ▲" : "Expand full content ▼"}
          </Button>
        )}
      </div>
      {args && (
        <>
          <p className="text-[11px] text-ink-soft mt-1">
            {needsExcerpt && !full
              ? `Truncated excerpt — first ${ARGS_EXCERPT_LEN} of ${args.length} args characters`
              : "Full args field as returned by RunDetail"}
            {red.masked && " · display-layer credential masking applied"}
          </p>
          <pre className="whitespace-pre-wrap break-all text-ink mt-1 max-h-48 overflow-auto">{red.text}</pre>
        </>
      )}
    </li>
  );
}

function TimelineRowView({ row }: { row: TimelineRow }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="card">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="w-full text-left min-h-[44px] px-3 py-2 flex flex-wrap items-center gap-2"
      >
        <span className="font-semibold text-ink">{row.label}</span>
        <span className="chip font-mono max-w-full" title={row.kind}>
          <span className="truncate-1">{row.kind}</span>
        </span>
        <StatusChip status={row.status} />
        {row.timeMissing && (
          <span className="chip" title="stage.started is null or unparseable">Time not provided</span>
        )}
        <span className="text-xs text-ink-soft break-words min-w-0">
          Start {row.started ? fmtTime(row.started) : "—"} / End {row.ended ? fmtTime(row.ended) : "—"}
        </span>
        <span className="ml-auto text-xs text-ink-soft" aria-hidden>{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="px-3 pb-3 flex flex-col gap-2 pt-2" style={{ borderTop: "var(--border-1) solid var(--color-border)" }}>
          {(row.model || row.sessionId) && (
            <p className="text-xs text-ink-soft">
              {row.model && <>model: <code className="font-mono text-ink">{row.model}</code>{" · "}</>}
              {row.sessionId && <>worker session: <code className="font-mono text-ink truncate-1 inline-block align-bottom"
                            title={row.sessionId}>{shortId(row.sessionId)}</code></>}
            </p>
          )}
          {row.goalExcerpt && (
            <div>
              <p className="text-xs font-semibold text-ink-soft">Goal excerpt</p>
              <p className="text-sm text-ink whitespace-pre-wrap">{row.goalExcerpt}</p>
            </div>
          )}
          <div>
            {/* N is tools_total — the full count, not the capped array (blade-6 honesty) */}
            <p className="text-xs font-semibold text-ink-soft">
              Activity / tools — {row.activities.length} of {row.toolsTotal} returned
            </p>
            {row.activities.length === 0 ? (
              <p className="text-xs text-ink-soft mt-1">The current source does not provide activity-level data.</p>
            ) : (
              <ul className="flex flex-col gap-1 mt-1.5">
                {row.activities.map((t, i) => <ActivityRow key={i} tool={t} index={i} />)}
              </ul>
            )}
            {row.toolsTruncated && (
              <p className="text-xs text-ink mt-1">
                <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-warning mr-1.5" />
                Showing the first {row.activities.length} of {row.toolsTotal} — the rest exceed the return cap.
              </p>
            )}
          </div>
        </div>
      )}
    </li>
  );
}

// The timeline <ol> — shared by BOTH views: the generic zone-2 section and
// the workflow view's collapsed 「事實流」 details (structure preserved).
function TimelineList({ detail }: { detail: RunDetailData }) {
  const rows = timelineRows(detail);
  return (
    <ol className="flex flex-col gap-2">
      {rows.length === 0 && (
        <li className="card p-3 text-sm text-ink-soft">
          The current source does not provide this data — this run has no stage records.
        </li>
      )}
      {rows.map((r) => <TimelineRowView key={r.key} row={r} />)}
    </ol>
  );
}

// ------------------------------------------------- v0.0.6 generic events page
// Paged GET /runs/{id}/events walk (existing api.ts listRunEvents), loaded
// on demand with a 「載入下一頁」 cursor — no fabricated windowing. kind /
// 狀態 columns show the CANONICAL values verbatim; the row expands to the
// event payload through the same payloadPreview masking discipline as the
// evidence drill (masked by default; raw ride the panel's toggle, not here).
const EVENTS_PAGE_SIZE = 50;

function eventStatusText(e: CanonicalEvent): string {
  const s = e.payload.status;
  return typeof s === "string" && s !== "" ? s : "—";
}

function EventRow({ event }: { event: CanonicalEvent }) {
  const [open, setOpen] = useState(false);
  const prev = payloadPreview(event.payload);
  return (
    <li className="card">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="w-full text-left min-h-[44px] px-3 py-2 flex flex-wrap items-center gap-2"
      >
        <span className="chip font-mono max-w-full" title={event.kind}>
          <span className="truncate-1">{event.kind}</span>
        </span>
        <span className="font-mono text-xs text-ink-soft">seq {event.seq}</span>
        <span className="text-xs text-ink-soft">{fmtTime(event.occurred_at)}</span>
        <span className="text-xs text-ink">{eventStatusText(event)}</span>
        <span className="ml-auto font-mono text-xs text-ink-soft truncate-1 max-w-[45%]"
              title={event.source.raw_ref}>{event.source.raw_ref}</span>
        <span className="text-xs text-ink-soft" aria-hidden>{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="px-3 pb-3 pt-2 flex flex-col gap-1"
             style={{ borderTop: "var(--border-1) solid var(--color-border)" }}>
          <p className="text-xs text-ink card band-muted px-2 py-1">
            {prev.truncated ? "Truncated excerpt — get the full payload via the events endpoint pages" : "Full payload below"}
          </p>
          <p className="text-xs text-ink-soft">
            {prev.masked ? "Content masked by the display layer — credential patterns" : "No common credential pattern detected — showing raw text"}
          </p>
          <pre className="whitespace-pre-wrap break-all band-muted rounded p-2 max-h-64 overflow-auto text-ink">{prev.maskedText}</pre>
        </div>
      )}
    </li>
  );
}

function EventsSection({ ds, runId }: { ds: DataSourceEntry; runId: string }) {
  const [items, setItems] = useState<CanonicalEvent[]>([]);
  const [nextAfterSeq, setNextAfterSeq] = useState<number | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchPage = useCallback(async (after: number | undefined) => {
    setLoading(true);
    setError(null);
    try {
      const p = await listRunEvents(ds, runId, after, EVENTS_PAGE_SIZE);
      setItems((acc) => (after === undefined ? p.items : [...acc, ...p.items]));
      setNextAfterSeq(p.next_after_seq);
      setLoaded(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [ds, runId]);

  useEffect(() => { void fetchPage(undefined); }, [fetchPage]);

  return (
    <section aria-label="Event stream" data-testid="events-page" className="card p-4 flex flex-col gap-2">
      <h2 className="font-semibold text-ink">Event stream</h2>
      <p className="text-xs text-ink-soft">
        The factual stream, paged — kind / status are canonical verbatim values; an expanded row is that event's payload after display-layer masking. Right column: raw_ref source pointers.
      </p>
      {error && <p className="text-sm text-error" role="alert">Event load failed: {error}</p>}
      {loading && !loaded && <p className="text-sm text-ink-soft">Loading…</p>}
      {loaded && items.length === 0 && (
        <p className="text-sm text-ink-soft">No canonical events to list for this run yet.</p>
      )}
      <ul className="flex flex-col gap-2">
        {items.map((e) => <EventRow key={e.event_id} event={e} />)}
      </ul>
      {nextAfterSeq !== null && (
        <Button variant="secondary" className="self-start px-3"
                disabled={loading} onClick={() => void fetchPage(nextAfterSeq)}>
          {loading ? "Loading…" : "Load next page ▼"}
        </Button>
      )}
    </section>
  );
}

function Overview({ detail, evidenceCount }:
  { detail: RunDetailData; evidenceCount?: number }) {
  const timing = deriveRunTiming(detail);
  // runtime/datasource line: ONLY what the stages' workers actually carry.
  const models = [...new Set(detail.stages.map((s) => s.worker?.model).filter((m): m is string => Boolean(m)))];
  const hasTitle = Boolean(detail.title?.trim());
  return (
    <section aria-label="Run overview" className="card p-4 flex flex-col gap-2">
      <h1 className="text-lg font-bold text-ink clamp-2 max-w-[70ch]"
          title={fullValueTitle(hasTitle ? detail.title : null)}>
        {hasTitle ? detail.title : UNTITLED}
      </h1>
      {/* v0.0.7.1 T4 (brief §6 / Review Focus 5): FOUR independent badges
          — run status / methodology recognition / outcome rollup /
          evidence completeness — each driven by ONE source field, never
          a single green badge. The dev_activity anomaly chip rides on. */}
      <OverviewBadges detail={detail} ruleHits={evidenceCount} />
      <div className="flex flex-wrap gap-2 items-center">
        <NoDevActivityChip devActivity={detail.dev_activity} />
      </div>
      <div className="text-xs text-ink-soft flex flex-wrap gap-x-4 gap-y-1">
        <span>Start: {timing.started ? fmtTime(timing.started) : "Not provided by the current source"}</span>
        {timing.ended ? (
          <>
            <span>End: {fmtTime(timing.ended)}</span>
            {timing.durationText && <span>Duration: {timing.durationText}</span>}
          </>
        ) : timing.partial ? (
          <span>End time: source incomplete — stages are still open</span>
        ) : (
          <span>End: not provided by the current source</span>
        )}
      </div>
      <p className="text-xs text-ink-soft">
        runtime / datasource:
        {models.length > 0
          ? <> worker model <code className="font-mono text-ink">{models.join(", ")}</code>
              {" · "}worker session recorded on {detail.stages.filter((s) => s.worker?.session_id).length}/{detail.stages.length} stages</>
          : " Not provided by source"}
      </p>
      <div className="flex items-center gap-2 min-w-0">
        {/* run_id = identifier: one line + ellipsis; the FULL value rides
            title AND the CopyButton (v0.0.4.1 T1). */}
        <p className="text-xs text-ink-soft font-mono truncate-1" title={detail.run_id}>{detail.run_id}</p>
        <CopyButton text={detail.run_id} />
      </div>
    </section>
  );
}

export default function RunDetail({ runId, invalidateSignal, datasourceEndpoint }:
  { runId: string; invalidateSignal?: number; datasourceEndpoint?: string }) {
  // v0.0.6.1: endpoint change -> fresh registry snapshot; `load`'s [ds] dep
  // turns that into exactly one refetch against the NEW instance.
  const ds = useDatasourceEntries(datasourceEndpoint);
  const [detail, setDetail] = useState<RunDetailData | null>(null);
  const [interp, setInterp] = useState<InterpretationResponse | null>(null);
  const [interpError, setInterpError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  // F-T4-R1: skeleton-tier honesty chip state — true only when the events
  // probe POSITIVELY saw metadata.tier == "skeleton" (see load below).
  const [skeletonRun, setSkeletonRun] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!ds[0]) return;
    setLoading(true);
    setError(null);
    try {
      // CT2: the interpretation fetch failure is KEPT, not swallowed —
      // the panel shows '解讀記錄載入失敗' + retry instead of pretending
      // the run has no records. The run detail itself still renders.
      // F-T4-R1 tier probe: no chip == full tier is the STATED rule — the
      // live collector stamps metadata.tier ("full"|"skeleton") on every
      // event and the importer arm omits the key, so an unmarked run is
      // full. A failed events probe likewise renders no chip: the label
      // rides positive evidence only, never an inference from a broken
      // fetch (and never claims skeleton without seeing the marker).
      const [d, i, skeleton] = await Promise.all([
        fetchRunDetail(ds[0], runId),
        getRunInterpretation(ds[0], runId).then(
          (r) => ({ ok: true as const, r }),
          (e: unknown) => ({ ok: false as const,
                             message: e instanceof Error ? e.message : String(e) })),
        findSkeletonTier((afterSeq, limit) => listRunEvents(ds[0], runId, afterSeq, limit))
          .then((r) => r.skeleton, () => false),
      ]);
      setDetail(d);
      setSkeletonRun(skeleton);
      if (i.ok) { setInterp(i.r); setInterpError(null); }
      else { setInterp(null); setInterpError(i.message); }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [ds, runId]);

  useEffect(() => { void load(); }, [load]);
  // SSE frame -> refetch this detail (no fake rows)
  useEffect(() => {
    if (invalidateSignal) void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invalidateSignal]);

  if (error) return <ErrorPanel message={error} onRetry={() => void load()} />;
  if (loading && !detail) return <p className="text-sm text-ink-soft">Loading…</p>;
  if (!detail) return null;

  // THE split (Review Focus 4): keyed on the presence of the additive
  // steps key — with the ONE v0.0.7.1 exception inside railRows():
  // recognition "ambiguous" forces the generic view even when the server
  // ships steps (the methodology projection stays deterministic per R13).
  const rail = railRows(detail);
  // Generic view only: the §5.4 wording card (recognized/absent/null render
  // nothing — the existing view already states what it observed).
  const recCard = rail ? null : recognitionCopy(detail.recognition);

  return (
    <div className="flex flex-col gap-4">
      <a href="#/runs" className="btn btn-secondary self-start">← Back to Runs</a>

      {/* zone 1 — Run Overview (four badges, T4) */}
      <Overview detail={detail} evidenceCount={interp?.current?.evidence.length} />

      {rail ? (
        <>
          {/* methodology-specific PRIMARY view (design §5.5 R6 cockpit rail) */}
          {ds[0] && <SuperpowersWorkflow ds={ds[0]} detail={detail}
                                         evidenceTotal={interp?.current?.evidence.length} />}

          {/* the generic timeline, demoted to a collapsible fact stream —
              structure preserved, honesty intact; the drawer's delegation
              rows are BUTTONS that set details.open + scrollIntoView on
              this id (F-T4-R1: NEVER an href hash — this app routes on
              location.hash and a fragment jump unmounts the view). */}
          <details id="fact-stream" className="card p-3">
            <summary className="min-h-[40px] font-semibold text-ink cursor-pointer">
              Factual stream — run timeline
            </summary>
            <p className="text-xs text-ink-soft mt-1 mb-2">
              Nodes = stages, sorted by start time; unparseable times sort last, tagged "Time not provided" — never a fabricated timestamp. Expand a node for that worker's activity rows.
            </p>
            <TimelineList detail={detail} />
          </details>
        </>
      ) : (
        <>
          {recCard && (
            <section aria-label="Recognition status" className="card p-3 flex flex-col gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span aria-hidden className="w-2 h-2 rounded-full bg-neutral" />
                <span className="chip font-mono">
                  <span className="truncate-1">{recCard.label}</span>
                </span>
                <span className="text-sm text-ink">{recCard.note}</span>
              </div>
              {/* 辨識解釋＝陳列實際命中的證據（rule hits 列），不畫假
                  stage；證據為空時如實說未觀察到，不補猜。 */}
              <p className="text-xs text-ink-soft">
                The observed evidence rows below explain why attribution is impossible — counts are never completion evidence:
              </p>
              <div className="flex flex-wrap gap-1.5" data-testid="recognition-evidence">
                {(interp?.current?.evidence ?? []).length === 0
                  ? <span className="text-xs text-ink-soft">No methodology evidence events observed</span>
                  : interp?.current?.evidence.map((e, i) => (
                      <span key={`${e.ref}:${i}`} className="chip font-mono max-w-full" title={e.value}>
                        <span className="truncate-1">{e.value}</span>
                      </span>
                    ))}
              </div>
            </section>
          )}

          {/* zone 2 — Execution Timeline (stage rows; activities nest inside each) */}
          <section aria-label="Run timeline" className="flex flex-col gap-2">
            <h2 className="font-semibold text-ink">Run timeline</h2>
            <p className="text-xs text-ink-soft">
              Nodes = stages, sorted by start time; unparseable times sort last, tagged "Time not provided" — never a fabricated timestamp. Expand a node for that worker's activity rows.
              {methodologyState(detail.methodology) === "unrecognized" && " — methodology unrecognized; the timeline lists facts only"}
            </p>
            {/* brief §1 (delegation 判斷): delegate activity with ZERO
                worker-attribution edges — say so, verbatim, never guess. */}
            {workerLinkUnconfirmed(detail) && (
              <p className="text-xs text-ink" data-testid="worker-link-note">
                {WORKER_LINK_UNCONFIRMED_TEXT}
              </p>
            )}
            <TimelineList detail={detail} />
          </section>

          {/* v0.0.6 generic-view addition: the paged fact-stream page.
              (The v0.0.6 static artifact empty card that used to sit here
              is REPLACED by the event-driven ArtifactLane below — both
              arms — v0.0.7 T3 / design §3.4.) */}
          {ds[0] && <EventsSection ds={ds[0]} runId={runId} />}
        </>
      )}

      {/* v0.0.7 T3: the artifact lane — ONE mount, OUTSIDE the rail/generic
          ternary so BOTH arms render it (design §3.4); it decides its own
          state (data | write-calls-silent | empty) from the RunDetail
          `artifacts` key + WRITE rows (FB-07-1: no release-label proxy). */}
      {ds[0] && <ArtifactLane ds={ds[0]} detail={detail} />}

      {/* zones 3+4 — Methodology Analysis + Evidence Drill-down (both views) */}
      {ds[0] && <InterpretationPanel ds={ds[0]} runId={runId} data={interp}
                                     error={interpError}
                                     skeletonRun={skeletonRun}
                                     onRetry={() => void load()} />}

      {/* v0.0.7.1 T4 — zone 5 (Verification) is now the independent
          VerificationPanel mounted ONCE for BOTH arms (design C7: the
          derive runs for every run); the v0.0.6 static generic card is
          retired — its honesty sentence rides the panel's empty arm. */}
      <VerificationPanel detail={detail} />
    </div>
  );
}
