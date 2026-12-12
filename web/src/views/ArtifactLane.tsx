// ArtifactLane — v0.0.7 T3 檔案軌道 (design §3.4): the horizontal, time-x
// artifact lane that REPLACES the v0.0.6 static empty card on BOTH arms.
// The pure semantics live in ../artifactsModel.ts (three-way laneState,
// x=occurred_at positioning, same-path serial lines, the drawer stage
// line); this file is render + the ONE manual cross-run history scan.
//
// Structure laws carried from v0.0.6 (the retired cockpit face's
// language — v0.0.11 K5, zero trace):
//  * drawer = the same .sp-drawer floated surface inside the same
//    .sp-cols grid (sticky >=1280px, below-lane narrower — pure CSS, zero
//    JS width branching); header = mono path head…tail + CopyButton + ✕;
//  * in-app jumps are NEVER href hashes (F-T4-R1) — the cross-run jump is
//    a BUTTON assigning the EXISTING #/run/<id> route via runRouteLink
//    (zero new routes, zero sidebar items);
//  * states are SHAPE + COLOR + WORD triple-coded on the dots (check-disc
//    成功 / cross-disc 失敗 / dashed 未觀察到) — the lane legend carries
//    the words; 「未觀察到」 rows are neutral BY LAW (no error/warning
//    hue may enter that branch);
//  * truncation ruling: every clipped value (paths, ids, timestamps)
//    carries .truncate-1 + the full value in title (truncate.ts).
// Honesty (Global Constraints): the lane NEVER claims observation was
// complete; the cross-run footnote counts exactly what it scanned. The
// lane reads NO server state (FB-07-1 fix round): the old pre-v007 arm
// keyed off the /instance release label was permanently unreachable
// post-release — a server label can never proxy the store era — so the
// store-era truth rides the write-calls-silent copy instead, and the
// lane performs zero /instance probe.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { DataSourceEntry, RunDetail as RunDetailData, RunSummary } from "../api";
import { getRunDetail, listRuns, listRunEvents } from "../api";
import { deriveRunTiming } from "../runModel";
import { ARTIFACT_EMPTY_TEXT, TIME_MISSING_TEXT } from "../stepsModel";
import { shortId } from "../evidence";
import { fullValueTitle } from "../truncate";
import {
  CROSS_RUN_SCAN_CAP, WRITE_CALLS_SILENT_TEXT, artifactResultText,
  buildArtifactLane, crossRunHits, hasWriteToolCalls, laneState,
  ordinalOccurrenceText, pathDisplay, rawHopOf, scanRunsLabel, scanTally,
  spineCapExhausted, stageLineText, verificationTiers,
  type ArtifactPoint, type CrossRunHit, type LaneState, type RawHop,
} from "../artifactsModel";
import { CopyButton, fmtTime, Button } from "./shared";

// ---- copy table (exact strings pinned by ArtifactLane.test.ts) -----------
export function laneHeading(): string { return "Artifacts"; }
export function laneAriaLabel(): string { return "Artifacts"; }
/** EXISTING run route (App hash router) — never an in-page fragment. */
export function runRouteLink(runId: string): string {
  return `#/run/${encodeURIComponent(runId)}`;
}
/** section counts: entries (檔案) vs occurrences (操作事件) — never conflated. */
export function sectionKindCounts(
  entries: { occurrences: readonly unknown[] }[],
): { files: number; occurrences: number } {
  return {
    files: entries.length,
    occurrences: entries.reduce((a, e) => a + e.occurrences.length, 0),
  };
}

// ------------------------------------------------------------- dot glyph
// SHAPE is the primary code (v0.0.6 C4 grammar), color secondary, WORD in
// the legend/aria — 未觀察到 stays neutral BY LAW (dashed, no red/warning).
function DotGlyph({ ok, selected }: { ok: boolean | null; selected: boolean }) {
  const ring = selected ? "var(--color-accent)" : "none";
  if (ok === true) {
    return (
      <svg className="al-glyph" viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8" fill="var(--color-success)" stroke={ring} strokeWidth="2" />
        <path d="M6.4 10.4l2.4 2.6 4.6-5.4" stroke="var(--color-surface)" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (ok === false) {
    return (
      <svg className="al-glyph" viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8" fill="var(--color-error)" stroke={ring} strokeWidth="2" />
        <path d="M6.8 6.8l6.4 6.4M13.2 6.8l-6.4 6.4" stroke="var(--color-surface)" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg className="al-glyph" viewBox="0 0 20 20" aria-hidden="true">
      <circle cx="10" cy="10" r="7.4" fill="var(--color-canvas)" stroke="var(--color-neutral)" strokeWidth="1.6" strokeDasharray="3 2.6" />
      <circle cx="10" cy="10" r="2.2" fill="var(--color-ink-soft)" />
    </svg>
  );
}

// ------------------------------------------------------- zero-state cards
function ZeroState({ state, writeNames }:
  { state: LaneState; writeNames: string[] }) {
  if (state === "write-calls-silent") {
    return (
      <>
        <p className="text-sm text-ink mt-1">
          <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-warning mr-1.5" />
          {WRITE_CALLS_SILENT_TEXT}
        </p>
        <p className="text-xs text-ink-soft mt-1">
          Tool calls seen at the event layer, listed verbatim:
          {writeNames.map((n) => (
            <span key={n} className="chip font-mono max-w-full ml-1" title={n}>
              <span className="truncate-1">{n}</span>
            </span>
          ))}
          — cross-check these calls' args and results in the event stream.
        </p>
      </>
    );
  }
  return (
    <>
      <p className="text-sm text-ink mt-1">
        <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-neutral mr-1.5" />
        {ARTIFACT_EMPTY_TEXT}
      </p>
      <p className="text-xs text-ink-soft mt-1">
        No artifact events and no write-tool calls were observed in this run — both are observation results, not claims.
      </p>
    </>
  );
}

// ------------------------------------------------------ cross-run history
interface HistoryState {
  scanning: boolean;
  error: string | null;
  scanned: number;
  exhausted: boolean;
  hits: CrossRunHit[] | null;
}

export default function ArtifactLane({ ds, detail }:
  { ds: DataSourceEntry; detail: RunDetailData }) {
  const entries = detail.artifacts;
  const timing = useMemo(() => deriveRunTiming(detail), [detail]);
  const model = useMemo(() => buildArtifactLane(entries, timing), [entries, timing]);
  const write = useMemo(() => hasWriteToolCalls(detail), [detail]);
  // FB-07-1: THREE states, keyed off the run's own evidence only — no
  // /instance release probe (a server label never evidenced the store era).
  const state: LaneState = laneState(entries, { hasWriteCalls: write.has });
  const [sel, setSel] = useState<{ pathIndex: number; occIndex: number } | null>(null);
  const laneRef = useRef<HTMLDivElement | null>(null);

  // selection identity follows the EVENT (re-fetch/invalidate keeps the
  // same open node); a vanished event closes the drawer honestly.
  const selPath = sel ? entries?.[sel.pathIndex] : undefined;
  const selOcc = selPath?.occurrences[sel?.occIndex ?? -1];
  useEffect(() => {
    if (sel && !selOcc) setSel(null);
  }, [sel, selOcc]);

  const close = useCallback((returnFocus: boolean) => {
    setSel(null);
    if (returnFocus) {
      const first = laneRef.current?.querySelector("button.al-dot");
      (first as HTMLElement | null)?.focus();
    }
  }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(true); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close]);

  // ---------------- the ONE manual, bounded cross-run scan (design §3.3) --
  const [hist, setHist] = useState<HistoryState | null>(null);
  useEffect(() => { setHist(null); }, [sel?.pathIndex, sel?.occIndex]);
  const scanHistory = useCallback(async (path: string) => {
    setHist({ scanning: true, error: null, scanned: 0, exhausted: false, hits: null });
    try {
      const ids: string[] = [];
      let cursor: string | undefined;
      let exhausted = false;
      walk: for (;;) {
        const page = await listRuns(ds, { limit: 50, cursor });
        for (let i = 0; i < page.items.length; i++) {
          const r = page.items[i] as RunSummary;
          if (r.run_id !== detail.run_id) ids.push(r.run_id);
          if (ids.length >= CROSS_RUN_SCAN_CAP) {
            // F-T3-R3: the spine walked EXACTLY to the cap (the cap landed
            // on the final item of the final page) IS 窮盡 — do not claim
            // 「未窮盡」 when nothing spine-left exists.
            exhausted = spineCapExhausted(
              i === page.items.length - 1, page.next_cursor !== null);
            break walk;
          }
        }
        if (!page.next_cursor) { exhausted = true; break; }
        cursor = page.next_cursor;
      }
      const scannedDetails: { run_id: string; artifacts?: RunDetailData["artifacts"] }[] = [];
      let errored = false;
      const BATCH = 8;
      for (let i = 0; i < ids.length; i += BATCH) {
        const settled = await Promise.allSettled(
          ids.slice(i, i + BATCH).map((id) => getRunDetail(ds, id)));
        for (const s of settled) {
          if (s.status === "fulfilled") scannedDetails.push({ run_id: s.value.run_id, artifacts: s.value.artifacts });
          else errored = true;
        }
      }
      setHist({
        scanning: false,
        error: errored ? "Some runs failed to load — the counts above include successful reads only" : null,
        // F-T3-R3: this run joins the tally by presence ONLY on an
        // exhausted walk — at the cap the +1 would read 「201／上限 200」.
        scanned: scanTally(scannedDetails.length, exhausted),
        exhausted,
        hits: crossRunHits(scannedDetails, path),
      });
    } catch (e) {
      setHist({ scanning: false, error: e instanceof Error ? e.message : String(e),
                scanned: 0, exhausted: false, hits: null });
    }
  }, [ds, detail.run_id]);

  const counts = entries ? sectionKindCounts(entries) : { files: 0, occurrences: 0 };

  return (
    <section aria-label={laneAriaLabel()} data-testid="artifact-lane">
      {/* v0.0.8 R4 zone 5: the heading moves onto the Section caps-label
          face (design §6 — same label string via laneHeading(), the
          three-state semantics and every selector below UNTOUCHED).
          v0.0.10 M5: id hook ONLY (the anchor-chip scroll target) — the
          heading element, its text and the state machine are unchanged. */}
      <h2 className="ds-sect" id="artifacts-heading">{laneHeading()}</h2>

      {state !== "data" && <ZeroState state={state} writeNames={write.names} />}

      {state === "data" && (
        <>
          <p className="text-xs text-ink-soft">
            {counts.files} files / {counts.occurrences} file operations — each dot is one artifact event, the x-axis is occurrence time; dots of one file are threaded into a sequence by a thin line.
            {model.timeMissing && ` — some or all dots are not placeable: ${TIME_MISSING_TEXT}; spread evenly by occurrence order`}
          </p>
          <div className={sel ? "sp-cols sp-cols-open" : "sp-cols"}>
            <div className="min-w-0" ref={laneRef}>
              <ol className="flex flex-col gap-1 list-none m-0 p-0">
                {model.rows.map((row) => {
                  const even = row.points.some((p) => p.xPct === null);
                  return (
                    <li key={`${row.entryIndex}:${row.path}`} className="al-row">
                      <span className="font-mono text-xs text-ink truncate-1" title={row.path}>
                        {pathDisplay(row.path)}
                      </span>
                      <div className="al-track">
                        <div className={even ? "al-inner al-inner-even" : "al-inner"}>
                          {!even && row.points.length > 1 && (
                            <span aria-hidden className="al-line" style={{
                              left: `${Math.min(...row.points.map((p) => p.xPct!))}%`,
                              width: `${Math.max(...row.points.map((p) => p.xPct!)) - Math.min(...row.points.map((p) => p.xPct!))}%`,
                            }} />
                          )}
                          {row.points.map((p) => (
                            <LaneDot key={p.key} p={p} pathIndex={row.entryIndex}
                                     rootId={detail.run_id}
                                     selected={sel?.pathIndex === row.entryIndex && selOcc?.event_id === p.event_id}
                                     onSelect={setSel} />
                          ))}
                        </div>
                      </div>
                    </li>
                  );
                })}
              </ol>
              <div className="sp-legend flex flex-wrap gap-3 mt-2" aria-label="Artifact lane legend">
                {model.kinds.map((k) => (
                  <span key={k.kind} className="sp-legend-item">
                    <span aria-hidden className="w-2 h-2 rounded-full bg-info" />
                    <span className="font-mono">{k.kind}</span> · {k.count}x
                  </span>
                ))}
                <span className="sp-legend-item"><DotGlyph ok={true} selected={false} />Success</span>
                <span className="sp-legend-item"><DotGlyph ok={false} selected={false} />Failed</span>
                <span className="sp-legend-item"><DotGlyph ok={null} selected={false} />Not observed — no paired result</span>
              </div>
            </div>
            <aside className="sp-drawer" aria-label="Artifact details" data-testid="artifact-drawer"
                   hidden={sel === null} key={sel ? `${sel.pathIndex}:${sel.occIndex}` : "closed"}>
              {sel && selOcc && selPath && (
                <OccurrenceDrawer ds={ds} detail={detail} path={selPath.path} kind={selPath.kind}
                                  occ={selOcc} occIndex={sel.occIndex} occurrences={selPath.occurrences}
                                  hist={hist} onScan={() => void scanHistory(selPath.path)}
                                  onSelectOcc={(i) => setSel({ pathIndex: sel.pathIndex, occIndex: i })}
                                  onClose={() => close(true)} />
              )}
            </aside>
          </div>
        </>
      )}
    </section>
  );
}

function LaneDot({ p, pathIndex, rootId, selected, onSelect }:
  { p: ArtifactPoint; pathIndex: number; rootId: string; selected: boolean;
    onSelect: (sel: { pathIndex: number; occIndex: number }) => void }) {
  const word = artifactResultText(p.occ.ok);
  const worker = p.occ.worker_id === rootId ? "Root worker" : `Delegated ${shortId(p.occ.worker_id)}`;
  const title = `${p.occ.occurred_at ? fmtTime(p.occ.occurred_at) : TIME_MISSING_TEXT} · seq ${p.occ.seq} · ${word} · ${worker}`;
  return (
    <button type="button" className="al-dot"
            style={p.xPct !== null ? { left: `${p.xPct}%` } : undefined}
            aria-current={selected ? "true" : "false"}
            aria-label={`File operation: ${word} — ${worker}`}
            title={title}
            onClick={() => onSelect({ pathIndex, occIndex: p.occIndex })}>
      <DotGlyph ok={p.occ.ok} selected={selected} />
    </button>
  );
}

function ArtifactTiers({ detail, occ }:
  { detail: RunDetailData;
    occ: NonNullable<RunDetailData["artifacts"]>[number]["occurrences"][number] }) {
  const tiers = verificationTiers(occ, { relations: detail.relations,
                                         verifications: detail.verifications });
  return (
    <ul className="vp-steps list-none m-0 p-0" aria-label="Three evidence tiers"
        data-testid="artifact-tiers">
      {[tiers.called, tiers.fileObserved, tiers.resultVerified].map((t) => (
        <li key={t.word} className="text-xs flex flex-wrap items-center gap-2 min-w-0"
            title={t.why}>
          <span aria-hidden
                className={`w-2 h-2 shrink-0 rounded-full ${t.state === "lit" ? "bg-success" : "bg-neutral"}`} />
          <span className="text-ink">{t.word}</span>
          <span className="text-ink-soft truncate-1">{t.why}</span>
        </li>
      ))}
    </ul>
  );
}

// ---------------------------------------------------------------- drawer
function OccurrenceDrawer({ ds, detail, path, kind, occ, occIndex, occurrences,
                            hist, onScan, onSelectOcc, onClose }:
  { ds: DataSourceEntry; detail: RunDetailData; path: string; kind: string;
    occ: NonNullable<RunDetailData["artifacts"]>[number]["occurrences"][number];
    occIndex: number; occurrences: NonNullable<RunDetailData["artifacts"]>[number]["occurrences"];
    hist: HistoryState | null;
    onScan: () => void;
    onSelectOcc: (i: number) => void;
    onClose: () => void }) {
  // D3: the stage line reads THIS OCCURRENCE's stage; its span text comes
  // from the steps rail phase of the same name (only if the run has steps).
  const phaseSpan = occ.stage
    ? detail.steps?.phases.find((p) => p.phase === occ.stage)?.span
    : undefined;
  const spanText = phaseSpan?.start && phaseSpan?.end
    ? `${fmtTime(phaseSpan.start)} → ${fmtTime(phaseSpan.end)}`
    : null;
  const goRun = (runId: string) => { window.location.hash = runRouteLink(runId).slice(1); };
  return (
    <>
      <div className="sp-dhead">
        <DotGlyph ok={occ.ok} selected />
        {/* F-T3-R1 (ledger): ONE truncation layer — pathDisplay already
            cuts head…tail (48 chars); the .truncate-1 CSS clip on top of
            that re-cut the LABEL at drawer width and ate the FILENAME.
            .al-dpath wraps instead of clipping (head…tail law + full
            value in title + CopyButton unchanged). */}
        <span className="sp-pname text-sm font-bold font-mono al-dpath min-w-0" title={path}>
          {pathDisplay(path)}
        </span>
        <CopyButton text={path} />
        <button type="button" className="sp-x" aria-label="Close artifact details" onClick={onClose}>✕</button>
      </div>
      <p className="sp-dsub">
        <span className="chip font-mono max-w-full" title={kind}>
          <span aria-hidden className="w-2 h-2 rounded-full bg-info" />
          <span className="truncate-1">{kind}</span>
        </span>
        {` ${occ.occurred_at ? fmtTime(occ.occurred_at) : TIME_MISSING_TEXT} · seq ${occ.seq}`}
      </p>
      <h3 className="sp-h3">Stage attribution</h3>
      <p className="sp-hintline" title={`worker full id: ${occ.worker_id}`}>
        {stageLineText(occ, { rootId: detail.run_id, spanText })}
      </p>
      {occ.call_name && (
        <p className="text-xs text-ink-soft mt-1">
          Declared call: <code className="font-mono text-ink" title={occ.call_name}>{occ.call_name}</code>
        </p>
      )}
      {/* v0.0.7.1 T4 (brief §6 drawer law): 呼叫過／檔案已觀察／結果已驗證
          — three INDEPENDENT evidence lamps. The THIRD lights ONLY on a
          confirmed verified-by edge onto a PASSED verification record
          (self-reported 宣稱 rows are the pinned negative — dark + the
          honest why). Dark rides the NEUTRAL dot by law (absence of an
          observation is never a failure claim). */}
      <h3 className="sp-h3">Evidence tiers</h3>
      <ArtifactTiers detail={detail} occ={occ} />
      <h3 className="sp-h3">Occurrence sequence in this run</h3>
      {occurrences.map((o, i) => (
        <button type="button" key={`${o.event_id}:${i}`}
                className="sp-irow text-left w-full al-occurl"
                aria-current={i === occIndex ? "true" : "false"}
                onClick={() => onSelectOcc(i)}>
          <span className="sp-it font-mono truncate-1" title={o.occurred_at ?? TIME_MISSING_TEXT}>
            {o.occurred_at ? fmtTime(o.occurred_at) : TIME_MISSING_TEXT}
          </span>
          <span className="sp-iv">
            <DotGlyph ok={o.ok} selected={i === occIndex} />
            <span>{artifactResultText(o.ok)}</span>
            <span className="sp-ord">seq {o.seq}</span>
            {ordinalOccurrenceText(i + 1) && (
              <span className="sp-ord" title="repeated operations are observed facts, cause not named">
                · {ordinalOccurrenceText(i + 1)}
              </span>
            )}
            {o.worker_id !== detail.run_id && (
              <span className="sp-ord" title={`Delegated worker — full id: ${o.worker_id}`}>
                · Delegated {shortId(o.worker_id)}
              </span>
            )}
          </span>
        </button>
      ))}
      <h3 className="sp-h3">Cross-run history</h3>
      {!hist && (
        <>
          <p className="text-xs text-ink-soft mb-2">
            Scans the file events of other runs — bounded, starting from the most recent {CROSS_RUN_SCAN_CAP} runs, manually triggered.
          </p>
          <Button variant="secondary" className="self-start px-3" onClick={onScan}>
            Scan cross-run history
          </Button>
        </>
      )}
      {hist?.scanning && <p className="text-sm text-ink-soft">Scanning… cap {CROSS_RUN_SCAN_CAP} runs</p>}
      {hist && !hist.scanning && (
        <>
          {hist.error && (
            // V4b state audit: a failed scan must keep its retry — the
            // pre-flight trigger button only renders while !hist, so the
            // error face carries its own re-scan affordance.
            <>
              <p className="text-xs text-error" role="alert">{hist.error}</p>
              <Button variant="secondary" className="self-start px-3 mt-1" onClick={onScan}>
                Retry scan
              </Button>
            </>
          )}
          <p className="text-xs text-ink-soft" title={`scan cap: ${CROSS_RUN_SCAN_CAP} runs`}>
            {scanRunsLabel(hist.scanned, hist.exhausted)}
          </p>
          {hist.hits && hist.hits.length === 0 && (
            <p className="text-xs text-ink-soft mt-1">The other scanned runs show no occurrence of this path.</p>
          )}
          {hist.hits?.map((h, i) => (
            <div className="sp-irow" key={`${h.run_id}:${h.seq}:${i}`}>
              <span className="sp-it font-mono truncate-1" title={h.occurred_at ?? TIME_MISSING_TEXT}>
                {h.occurred_at ? fmtTime(h.occurred_at) : TIME_MISSING_TEXT}
              </span>
              <span className="sp-iv">
                <DotGlyph ok={h.ok} selected={false} />
                <span>{artifactResultText(h.ok)}</span>
                <Button variant="ghost" className="px-2 text-xs min-w-0"
                        title={`Open run ${h.run_id} — full id here`}
                        onClick={() => goRun(h.run_id)}>
                  <span className="font-mono truncate-1 max-w-[16ch]" title={h.run_id}>
                    {shortId(h.run_id)}
                  </span>
                </Button>
                {h.stage && <span className="sp-ord">· {h.stage}</span>}
              </span>
            </div>
          ))}
        </>
      )}
      <p className="text-xs text-ink-soft mt-2" title={fullValueTitle(occ.event_id)}>
        Evidence: <code className="font-mono truncate-1 inline-block align-bottom max-w-full">{shortId(occ.event_id)}</code>
        = the artifact event itself — raw_ref traceable through the API events endpoint
      </p>
      <RawHopSection ds={ds} detail={detail} occ={occ} />
    </>
  );
}

/** T4 acceptance leg: the drawer's raw hop is EXPANDABLE — opening it
 *  walks the EXISTING events endpoint pages (bounded) until this
 *  artifact's event_id surfaces, then shows its source handles verbatim
 *  (raw_ref = the pointer into the Raw Store, storage-policy §1). The
 *  lookup is user-triggered, like the cross-run scan — no eager fan-out.
 *  Nothing is inferred: no page ever carried the id == 「未觀察到」. */
const HOP_PAGE_LIMIT = 500;
const HOP_MAX_PAGES = 20;

function RawHopSection({ ds, detail, occ }:
  { ds: DataSourceEntry; detail: RunDetailData;
    occ: NonNullable<RunDetailData["artifacts"]>[number]["occurrences"][number] }) {
  const [hop, setHop] = useState<{ phase: "idle" | "loading" | "done";
                                   found: RawHop | null; pages: number }>(
    { phase: "idle", found: null, pages: 0 });
  const load = useCallback(async () => {
    setHop({ phase: "loading", found: null, pages: 0 });
    const pages: { items: { event_id: string; source?: Record<string, string> }[] }[] = [];
    let cursor: number | undefined;
    try {
      for (let i = 0; i < HOP_MAX_PAGES; i++) {
        const page = await listRunEvents(ds, detail.run_id, cursor, HOP_PAGE_LIMIT);
        pages.push(page);
        const found = rawHopOf(pages, occ.event_id);
        if (found) { setHop({ phase: "done", found, pages: pages.length }); return; }
        if (page.next_after_seq === null) break;
        cursor = page.next_after_seq;
      }
      setHop({ phase: "done", found: null, pages: pages.length });
    } catch (e) {
      setHop({ phase: "done", found: null, pages: pages.length });
    }
  }, [ds, detail.run_id, occ.event_id]);
  return (
    <details className="mt-2" data-testid="artifact-rawhop"
             onToggle={(e) => {
               const el = e.currentTarget as HTMLDetailsElement;
               if (el.open && hop.phase === "idle") void load();
             }}>
      <summary className="text-xs text-ink-soft cursor-pointer">
        Expand raw hop — trace this event's raw_ref source line
      </summary>
      {hop.phase === "loading" && (
        <p className="text-xs text-ink-soft mt-1">Reading the events endpoint… {HOP_PAGE_LIMIT} per page, cap {HOP_MAX_PAGES} pages</p>
      )}
      {hop.phase === "done" && hop.found && (
        <>
          <p className="text-xs mt-1">
            <code className="font-mono text-ink" title={hop.found.raw_ref}>{hop.found.raw_ref}</code>
            {" "}<CopyButton text={hop.found.raw_ref} />
          </p>
          <p className="text-xs text-ink-soft mt-1">
            runtime {hop.found.runtime ?? "not observed"} · native_type{" "}
            <code className="font-mono text-ink">{hop.found.native_type ?? "not observed"}</code> ·
            native_id <span title={hop.found.native_id ?? ""}>{hop.found.native_id ?? "not observed"}</span>
          </p>
          <p className="text-xs text-ink-soft mt-1">
            The full raw line — untruncated args / result text — lives in the Raw Store, reachable through this raw_ref; everything this panel shows is an excerpt.
          </p>
        </>
      )}
      {hop.phase === "done" && !hop.found && (
        <p className="text-xs text-ink-soft mt-1">
          After {hop.pages} pages of the events endpoint, this event's id was not seen — raw hop not observed, no guessing.
        </p>
      )}
    </details>
  );
}
