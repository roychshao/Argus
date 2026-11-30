import { useCallback, useEffect, useState } from "react";
import {
  getRunDetail as fetchRunDetail,
  getRunInterpretation,
  type DataSourceEntry, type InterpretationResponse, type RunDetail as RunDetailData,
} from "../api";
import { loadEntries } from "../registry";
import { StatusChip, MethodologyBadge, NoDevActivityChip, fmtTime, ErrorPanel } from "./shared";

export default function RunDetail({ runId }: { runId: string }) {
  const [ds] = useState<DataSourceEntry[]>(() => loadEntries());
  const [detail, setDetail] = useState<RunDetailData | null>(null);
  const [interp, setInterp] = useState<InterpretationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!ds[0]) return;
    setLoading(true);
    setError(null);
    try {
      const [d, i] = await Promise.all([
        fetchRunDetail(ds[0], runId),
        getRunInterpretation(ds[0], runId).catch(() => null), // interpretation is bonus context
      ]);
      setDetail(d);
      setInterp(i);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [ds, runId]);

  useEffect(() => { void load(); }, [load]);

  if (error) return <ErrorPanel message={error} onRetry={() => void load()} />;
  if (loading) return <p className="text-sm text-ink/60">載入中…</p>;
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
      </div>
      <ol className="flex flex-col gap-2">
        {detail.stages.map((s, i) => (
          <li key={i} className="bg-panel rounded-lg p-3 border border-ink/10">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">{s.name}</span>
              <span className="text-xs text-ink/60 font-mono">{s.kind}</span>
              <StatusChip status={s.status} />
            </div>
            {s.worker && (
              <p className="text-xs text-ink/70 mt-1">
                worker tools: {s.worker.tools.length}/{s.worker.tools_total}
                {s.worker.model ? `・${s.worker.model}` : ""}
              </p>
            )}
          </li>
        ))}
      </ol>
      {interp?.current && (
        <div className="bg-panel rounded-lg p-3 border border-ink/10 text-sm">
          <p className="font-semibold">解讀（最新版本）</p>
          <p className="text-ink/70 mt-1">
            methodology: <code className="font-mono">{interp.current.methodology ?? "unrecognized"}</code>
            ・證據 {interp.current.evidence.length} 條・歷史 {interp.history.length} 版
          </p>
        </div>
      )}
    </div>
  );
}
