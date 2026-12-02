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
import { useCallback, useEffect, useState } from "react";
import {
  getRunDetail as fetchRunDetail,
  getRunInterpretation,
  listRunEvents,
  type DataSourceEntry, type InterpretationResponse,
  type RunDetail as RunDetailData,
} from "../api";
import { loadEntries } from "../registry";
import { deriveRunTiming, deriveRunStatus, timelineRows, type TimelineRow } from "../runModel";
import { UNTITLED, methodologyState } from "../runRow";
import { shortId, findSkeletonTier } from "../evidence";
import { redactedExcerpt } from "../redact";
import { fullValueTitle } from "../truncate";
import InterpretationPanel from "./InterpretationPanel";
import {
  StatusChip, MethodologyBadge, NoDevActivityChip, CopyButton, fmtTime, ErrorPanel,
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
          {tool.ok ? "成功" : "失敗"}
        </span>
        <span className="text-ink-soft">{tool.ts ? fmtTime(tool.ts) : "時間未提供"}</span>
        {needsExcerpt && (
          <Button
            variant="secondary"
            onClick={() => setFull((v) => !v)}
            aria-expanded={full}
            className="ml-auto px-2 text-xs"
          >
            {full ? "收起完整內容 ▲" : "展開完整內容 ▼"}
          </Button>
        )}
      </div>
      {args && (
        <>
          <p className="text-[11px] text-ink-soft mt-1">
            {needsExcerpt && !full
              ? `以下為截斷節錄（args 前 ${ARGS_EXCERPT_LEN} 字元，共 ${args.length}）`
              : "以下為 RunDetail 回傳之完整 args 欄位"}
            {red.masked && " · 含顯示層憑證遮罩"}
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
        <span className="chip font-mono max-w-full" title={row.kind}>{row.kind}</span>
        <StatusChip status={row.status} />
        {row.timeMissing && (
          <span className="chip" title="stage.started 為 null 或無法解析">時間未提供</span>
        )}
        <span className="text-xs text-ink-soft break-words min-w-0">
          開始 {row.started ? fmtTime(row.started) : "—"} ／ 結束 {row.ended ? fmtTime(row.ended) : "—"}
        </span>
        <span className="ml-auto text-xs text-ink-soft" aria-hidden>{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="px-3 pb-3 flex flex-col gap-2 pt-2" style={{ borderTop: "var(--border-1) solid var(--color-border)" }}>
          {(row.model || row.sessionId) && (
            <p className="text-xs text-ink-soft">
              {row.model && <>model：<code className="font-mono text-ink">{row.model}</code>{" · "}</>}
              {row.sessionId && <>worker session：<code className="font-mono text-ink truncate-1 inline-block align-bottom"
                            title={row.sessionId}>{shortId(row.sessionId)}</code></>}
            </p>
          )}
          {row.goalExcerpt && (
            <div>
              <p className="text-xs font-semibold text-ink-soft">目標節錄</p>
              <p className="text-sm text-ink whitespace-pre-wrap">{row.goalExcerpt}</p>
            </div>
          )}
          <div>
            {/* N is tools_total — the full count, not the capped array (blade-6 honesty) */}
            <p className="text-xs font-semibold text-ink-soft">
              活動（tools）— 回傳 {row.activities.length} 筆／共 {row.toolsTotal} 筆
            </p>
            {row.activities.length === 0 ? (
              <p className="text-xs text-ink-soft mt-1">目前來源未提供此活動層資料。</p>
            ) : (
              <ul className="flex flex-col gap-1 mt-1.5">
                {row.activities.map((t, i) => <ActivityRow key={i} tool={t} index={i} />)}
              </ul>
            )}
            {row.toolsTruncated && (
              <p className="text-xs text-ink mt-1">
                <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-warning mr-1.5" />
                僅顯示前 {row.activities.length} 筆（共 {row.toolsTotal}）——其餘超出回傳上限。
              </p>
            )}
          </div>
        </div>
      )}
    </li>
  );
}

function Overview({ detail }: { detail: RunDetailData }) {
  const timing = deriveRunTiming(detail);
  const status = deriveRunStatus(detail);
  // runtime/datasource line: ONLY what the stages' workers actually carry.
  const models = [...new Set(detail.stages.map((s) => s.worker?.model).filter((m): m is string => Boolean(m)))];
  const hasTitle = Boolean(detail.title?.trim());
  return (
    <section aria-label="Run 總覽" className="card p-4 flex flex-col gap-2">
      <h1 className="text-lg font-bold text-ink clamp-2 max-w-[70ch]"
          title={fullValueTitle(hasTitle ? detail.title : null)}>
        {hasTitle ? detail.title : UNTITLED}
      </h1>
      <div className="flex flex-wrap gap-2 items-center">
        <StatusChip status={status} />
        <MethodologyBadge methodology={detail.methodology} />
        <NoDevActivityChip devActivity={detail.dev_activity} />
      </div>
      <div className="text-xs text-ink-soft flex flex-wrap gap-x-4 gap-y-1">
        <span>開始：{timing.started ? fmtTime(timing.started) : "目前來源未提供此類資料"}</span>
        {timing.ended ? (
          <>
            <span>結束：{fmtTime(timing.ended)}</span>
            {timing.durationText && <span>期間：{timing.durationText}</span>}
          </>
        ) : timing.partial ? (
          <span>結束時間：來源未齊全（尚有階段未結束）</span>
        ) : (
          <span>結束：目前來源未提供此類資料</span>
        )}
      </div>
      <p className="text-xs text-ink-soft">
        runtime／datasource：
        {models.length > 0
          ? <> worker model <code className="font-mono text-ink">{models.join("、")}</code>
              {" · "}worker session {detail.stages.filter((s) => s.worker?.session_id).length}/{detail.stages.length} 個階段有記錄</>
          : " 來源未提供"}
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

export default function RunDetail({ runId, invalidateSignal }:
  { runId: string; invalidateSignal?: number }) {
  const [ds] = useState<DataSourceEntry[]>(() => loadEntries());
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
  if (loading && !detail) return <p className="text-sm text-ink-soft">載入中…</p>;
  if (!detail) return null;

  const rows = timelineRows(detail);

  return (
    <div className="flex flex-col gap-4">
      <a href="#/" className="btn btn-secondary self-start">← 回到 Runs</a>

      {/* zone 1 — Run Overview */}
      <Overview detail={detail} />

      {/* zone 2 — Execution Timeline (stage rows; activities nest inside each) */}
      <section aria-label="執行時間軸" className="flex flex-col gap-2">
        <h2 className="font-semibold text-ink">執行時間軸</h2>
        <p className="text-xs text-ink-soft">
          節點＝階段（依開始時間排序；無法解析時間者排尾並標「時間未提供」，不造假時間戳）；展開＝該 worker 的活動列。
          {methodologyState(detail.methodology) === "unrecognized" && "（methodology 未識別——時間軸僅陳列事實）"}
        </p>
        <ol className="flex flex-col gap-2">
          {rows.length === 0 && (
            <li className="card p-3 text-sm text-ink-soft">
              目前來源未提供此類資料——此 run 沒有階段記錄。
            </li>
          )}
          {rows.map((r) => <TimelineRowView key={r.key} row={r} />)}
        </ol>
      </section>

      {/* zones 3+4 — Methodology Analysis + Evidence Drill-down */}
      {ds[0] && <InterpretationPanel ds={ds[0]} runId={runId} data={interp}
                                     error={interpError}
                                     skeletonRun={skeletonRun}
                                     onRetry={() => void load()} />}

      {/* zone 5 — Outcome / Verification (static honesty card; nothing invented) */}
      <section aria-label="結果與驗證" className="card p-4">
        <h2 className="font-semibold text-ink">結果與驗證（Outcome / Verification）</h2>
        <p className="text-sm text-ink mt-1">目前來源未提供此類資料</p>
        <p className="text-xs text-ink-soft mt-1">
          <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-neutral mr-1.5" />
          test／build／commit 結果需 v0.0.4+ 的 collector 資料面——本頁不顯示推測值。
        </p>
      </section>
    </div>
  );
}
