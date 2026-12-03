// ArtifactLane — v0.0.7 T3 檔案軌道 (design §3.4): the horizontal, time-x
// artifact lane that REPLACES the v0.0.6 static empty card on BOTH arms.
// The pure semantics live in ../artifactsModel.ts (three-way laneState,
// x=occurred_at positioning, same-path serial lines, the drawer stage
// line); this file is render + the ONE manual cross-run history scan.
//
// Structure laws carried from v0.0.6 (SuperpowersWorkflow.tsx, cockpit
// language):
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
export function laneHeading(): string { return "本 run 產出的檔案（Artifacts）"; }
export function laneAriaLabel(): string { return "Artifacts（產物）"; }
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
          如實羅列事件層見到的呼叫工具：
          {writeNames.map((n) => (
            <span key={n} className="chip font-mono max-w-full ml-1" title={n}>
              <span className="truncate-1">{n}</span>
            </span>
          ))}
          ——請於事件流核對這些呼叫的 args 與結果。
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
        此 run 未觀測到 artifact 事件，也未觀測到寫入類工具呼叫——兩項都是觀察結果，不是宣稱。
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
        error: errored ? "部分 run 讀取失敗——以上計數只含成功讀取者" : null,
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
    <section aria-label={laneAriaLabel()} data-testid="artifact-lane"
             className="card p-4 flex flex-col gap-2">
      <h2 className="font-semibold text-ink">{laneHeading()}</h2>

      {state !== "data" && <ZeroState state={state} writeNames={write.names} />}

      {state === "data" && (
        <>
          <p className="text-xs text-ink-soft">
            {counts.files} 個檔案／{counts.occurrences} 次檔案操作——每個點＝一次 artifact 事件（x 軸＝發生時間），同檔案的點以細線串成序列。
            {model.timeMissing && `（部分或全部點位無法定位：${TIME_MISSING_TEXT}——以發生序均布）`}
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
              <div className="sp-legend flex flex-wrap gap-3 mt-2" aria-label="檔案軌道圖例">
                {model.kinds.map((k) => (
                  <span key={k.kind} className="sp-legend-item">
                    <span aria-hidden className="w-2 h-2 rounded-full bg-info" />
                    <span className="font-mono">{k.kind}</span>（{k.count} 次）
                  </span>
                ))}
                <span className="sp-legend-item"><DotGlyph ok={true} selected={false} />成功</span>
                <span className="sp-legend-item"><DotGlyph ok={false} selected={false} />失敗</span>
                <span className="sp-legend-item"><DotGlyph ok={null} selected={false} />未觀察到（無配對結果）</span>
              </div>
            </div>
            <aside className="sp-drawer" aria-label="檔案細節" data-testid="artifact-drawer"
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
  const worker = p.occ.worker_id === rootId ? "主 worker" : `委派 ${shortId(p.occ.worker_id)}`;
  const title = `${p.occ.occurred_at ? fmtTime(p.occ.occurred_at) : TIME_MISSING_TEXT}｜seq ${p.occ.seq}｜${word}｜${worker}`;
  return (
    <button type="button" className="al-dot"
            style={p.xPct !== null ? { left: `${p.xPct}%` } : undefined}
            aria-current={selected ? "true" : "false"}
            aria-label={`檔案操作：${word}（${worker}）`}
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
    <ul className="vp-steps list-none m-0 p-0" aria-label="證據三檔"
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
        <button type="button" className="sp-x" aria-label="關閉檔案細節" onClick={onClose}>✕</button>
      </div>
      <p className="sp-dsub">
        <span className="chip font-mono max-w-full" title={kind}>
          <span aria-hidden className="w-2 h-2 rounded-full bg-info" />
          <span className="truncate-1">{kind}</span>
        </span>
        {` ${occ.occurred_at ? fmtTime(occ.occurred_at) : TIME_MISSING_TEXT}｜seq ${occ.seq}`}
      </p>
      <h3 className="sp-h3">階段歸屬</h3>
      <p className="sp-hintline" title={`worker 完整 id：${occ.worker_id}`}>
        {stageLineText(occ, { rootId: detail.run_id, spanText })}
      </p>
      {occ.call_name && (
        <p className="text-xs text-ink-soft mt-1">
          宣告呼叫：<code className="font-mono text-ink" title={occ.call_name}>{occ.call_name}</code>
        </p>
      )}
      {/* v0.0.7.1 T4 (brief §6 drawer law): 呼叫過／檔案已觀察／結果已驗證
          — three INDEPENDENT evidence lamps. The THIRD lights ONLY on a
          confirmed verified-by edge onto a PASSED verification record
          (self-reported 宣稱 rows are the pinned negative — dark + the
          honest why). Dark rides the NEUTRAL dot by law (absence of an
          observation is never a failure claim). */}
      <h3 className="sp-h3">證據三檔</h3>
      <ArtifactTiers detail={detail} occ={occ} />
      <h3 className="sp-h3">同 run 出現序列</h3>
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
              <span className="sp-ord" title="重複操作為觀察事實，不判成因">
                · {ordinalOccurrenceText(i + 1)}
              </span>
            )}
            {o.worker_id !== detail.run_id && (
              <span className="sp-ord" title={`委派 worker（完整 id：${o.worker_id}）`}>
                · 委派 {shortId(o.worker_id)}
              </span>
            )}
          </span>
        </button>
      ))}
      <h3 className="sp-h3">跨 run 歷史</h3>
      {!hist && (
        <>
          <p className="text-xs text-ink-soft mb-2">
            掃描其他 run 的檔案事件（有界：最近 {CROSS_RUN_SCAN_CAP} 個 run 起算，手動觸發）。
          </p>
          <Button variant="secondary" className="self-start px-3" onClick={onScan}>
            掃描跨 run 歷史
          </Button>
        </>
      )}
      {hist?.scanning && <p className="text-sm text-ink-soft">掃描中…（上限 {CROSS_RUN_SCAN_CAP} runs）</p>}
      {hist && !hist.scanning && (
        <>
          {hist.error && <p className="text-xs text-error" role="alert">{hist.error}</p>}
          <p className="text-xs text-ink-soft" title={`掃描上限 ${CROSS_RUN_SCAN_CAP} runs`}>
            {scanRunsLabel(hist.scanned, hist.exhausted)}
          </p>
          {hist.hits && hist.hits.length === 0 && (
            <p className="text-xs text-ink-soft mt-1">其餘被掃描的 run 未見此檔案路徑。</p>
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
                        title={`到 run ${h.run_id} 開啟（完整 id 於此）`}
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
        證據：<code className="font-mono truncate-1 inline-block align-bottom max-w-full">{shortId(occ.event_id)}</code>
        ＝artifact 事件本體（經 API 事件端點可回溯 raw_ref）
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
        展開 raw hop（回溯本事件的 raw_ref 來源列）
      </summary>
      {hop.phase === "loading" && (
        <p className="text-xs text-ink-soft mt-1">讀取事件端點中…（每頁 {HOP_PAGE_LIMIT} 筆，上限 {HOP_MAX_PAGES} 頁）</p>
      )}
      {hop.phase === "done" && hop.found && (
        <>
          <p className="text-xs mt-1">
            <code className="font-mono text-ink" title={hop.found.raw_ref}>{hop.found.raw_ref}</code>
            {" "}<CopyButton text={hop.found.raw_ref} />
          </p>
          <p className="text-xs text-ink-soft mt-1">
            runtime {hop.found.runtime ?? "未觀察到"}｜native_type{" "}
            <code className="font-mono text-ink">{hop.found.native_type ?? "未觀察到"}</code>｜
            native_id <span title={hop.found.native_id ?? ""}>{hop.found.native_id ?? "未觀察到"}</span>
          </p>
          <p className="text-xs text-ink-soft mt-1">
            完整原始列（未截斷的 args／結果本文）保存在 Raw Store，經此 raw_ref 取得——本面板顯示的皆為摘錄。
          </p>
        </>
      )}
      {hop.phase === "done" && !hop.found && (
        <p className="text-xs text-ink-soft mt-1">
          事件端點的分頁（{hop.pages} 頁）未見本事件 id——raw hop 未觀察到，不作推測。
        </p>
      )}
    </details>
  );
}
