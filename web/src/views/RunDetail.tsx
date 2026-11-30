// RunDetail (Task 7): deep link #/run/<id>, header facts, stages rendered as
// accordion on mobile / horizontal columns at >=768px, worker drawer
// (goal/summary/tools), plus the InterpretationPanel evidence drill-down.
// Honesty rules carried from the plugin path: 'Tools (N)' uses tools_total
// (never the capped array length), null/absent fields render nothing, stage
// kinds are shown verbatim — the backend labels everything 'other' except
// 'main', so no methodology-flavored names are invented.

import { useCallback, useEffect, useState } from "react";
import {
  getRunDetail as fetchRunDetail,
  getRunInterpretation,
  type DataSourceEntry, type InterpretationResponse,
  type RunDetail as RunDetailData, type RunStage, type RunWorker,
} from "../api";
import { loadEntries } from "../registry";
import InterpretationPanel from "./InterpretationPanel";
import {
  StatusChip, MethodologyBadge, NoDevActivityChip, fmtTime, ErrorPanel,
} from "./shared";

const KIND_LABEL: Record<string, string> = {
  plan_task: "plan_task", review: "review", gate: "gate", other: "other",
};

function WorkerDrawer({ worker }: { worker: RunWorker }) {
  const [open, setOpen] = useState(false);
  const truncated = worker.tools.length < worker.tools_total;
  return (
    <div className="mt-2">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="min-h-[40px] max-w-full px-3 rounded border border-ink/20 text-sm bg-bg hover:border-accent/40 flex items-center gap-2"
      >
        <span className="truncate">Worker（{worker.session_id ?? "無 session"}）</span>
        <span aria-hidden>{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="mt-2 ml-2 pl-3 border-l-2 border-accent/30 flex flex-col gap-2">
          {worker.model && <p className="text-xs text-ink/70">model: <code className="font-mono">{worker.model}</code></p>}
          {worker.goal && (
            <div>
              <p className="text-xs font-semibold text-ink/70">目標</p>
              <p className="text-sm whitespace-pre-wrap">{worker.goal}</p>
            </div>
          )}
          {worker.summary && (
            <div>
              <p className="text-xs font-semibold text-ink/70">摘要</p>
              <p className="text-sm whitespace-pre-wrap">{worker.summary}</p>
            </div>
          )}
          <div>
            {/* N is tools_total — the full count, not the capped array (blade-6 honesty) */}
            <p className="text-xs font-semibold text-ink/70">Tools ({worker.tools_total})</p>
            <ul className="flex flex-col gap-1 mt-1">
              {worker.tools.map((t, i) => (
                <li key={`${t.name}:${t.ts}:${i}`} className="text-xs bg-bg rounded p-2 border border-ink/10">
                  <span className={`font-mono ${t.ok ? "text-accent" : "text-alert"}`}>{t.name}</span>
                  {t.ts && <span className="text-ink/50 ml-2">{fmtTime(t.ts)}</span>}
                  {t.args && <pre className="whitespace-pre-wrap break-all text-ink/60 mt-1">{t.args}</pre>}
                </li>
              ))}
            </ul>
            {truncated && (
              <p className="text-xs text-warn mt-1">
                僅顯示前 {worker.tools.length} 筆（共 {worker.tools_total}）——其餘超出回傳上限。
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function StageFacts({ stage }: { stage: RunStage }) {
  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-semibold">{stage.name || "（未命名階段）"}</span>
        <span className="text-xs font-mono text-ink/60 rounded bg-bg px-1.5 py-0.5 border border-ink/10">
          {KIND_LABEL[stage.kind] ?? stage.kind}
        </span>
        <StatusChip status={stage.status} />
      </div>
      <div className="text-xs text-ink/60 mt-1 flex flex-wrap gap-3">
        <span>開始：{fmtTime(stage.started)}</span>
        <span>結束：{fmtTime(stage.ended)}</span>
      </div>
      {stage.worker && <WorkerDrawer worker={stage.worker} />}
    </>
  );
}

export default function RunDetail({ runId, invalidateSignal }:
  { runId: string; invalidateSignal?: number }) {
  const [ds] = useState<DataSourceEntry[]>(() => loadEntries());
  const [detail, setDetail] = useState<RunDetailData | null>(null);
  const [interp, setInterp] = useState<InterpretationResponse | null>(null);
  const [interpError, setInterpError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [openStage, setOpenStage] = useState<number | null>(null);

  const load = useCallback(async () => {
    if (!ds[0]) return;
    setLoading(true);
    setError(null);
    try {
      // CT2: the interpretation fetch failure is KEPT, not swallowed —
      // the panel shows '解讀記錄載入失敗' + retry instead of pretending
      // the run has no records. The run detail itself still renders.
      const [d, i] = await Promise.all([
        fetchRunDetail(ds[0], runId),
        getRunInterpretation(ds[0], runId).then(
          (r) => ({ ok: true as const, r }),
          (e: unknown) => ({ ok: false as const,
                             message: e instanceof Error ? e.message : String(e) })),
      ]);
      setDetail(d);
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
  if (loading && !detail) return <p className="text-sm text-ink/60">載入中…</p>;
  if (!detail) return null;

  return (
    <div className="flex flex-col gap-4">
      <a href="#/" className="text-sm text-accent min-h-[40px] inline-flex items-center">← 回到 Runs</a>

      <div className="bg-panel rounded-lg p-4 border border-ink/10">
        <h1 className="text-lg font-bold break-all">{detail.title ?? detail.run_id}</h1>
        <div className="flex flex-wrap gap-2 items-center mt-2">
          <MethodologyBadge methodology={detail.methodology} />
          <NoDevActivityChip devActivity={detail.dev_activity} />
          <span className="text-xs text-ink/60">開始：{fmtTime(detail.started)}</span>
        </div>
        <p className="text-xs text-ink/50 font-mono mt-1 break-all">{detail.run_id}</p>
      </div>

      {/* mobile <768px: accordion; desktop md (>=768px): horizontal columns */}
      <ol className="flex flex-col gap-2 md:hidden">
        {detail.stages.map((s, i) => (
          <li key={i} className="bg-panel rounded-lg border border-ink/10">
            <button
              onClick={() => setOpenStage(openStage === i ? null : i)}
              aria-expanded={openStage === i}
              className="w-full text-left min-h-[44px] px-3 py-2 flex items-center gap-2"
            >
              <span className="font-semibold">{s.name || `階段 ${i + 1}`}</span>
              <span className="ml-auto text-xs text-ink/50">{openStage === i ? "▲" : "▼"}</span>
            </button>
            {openStage === i && <div className="px-3 pb-3"><StageFacts stage={s} /></div>}
          </li>
        ))}
      </ol>
      <ol className="hidden md:grid grid-flow-col auto-cols-[minmax(240px,1fr)] gap-3 items-start overflow-x-auto">
        {detail.stages.map((s, i) => (
          <li key={i} className="bg-panel rounded-lg p-3 border border-ink/10 min-w-[240px] overflow-hidden">
            <StageFacts stage={s} />
          </li>
        ))}
      </ol>

      {ds[0] && <InterpretationPanel ds={ds[0]} runId={runId} data={interp}
                                     error={interpError}
                                     onRetry={() => void load()} />}
    </div>
  );
}
