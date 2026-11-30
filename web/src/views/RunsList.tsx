// Mobile-first runs list: ≤420px single column; cursor "更多"; runtime/
// methodology/status filters; offline -> ErrorPanel; zero rows -> empty state.

import { useCallback, useEffect, useState } from "react";
import { listRuns, type DataSourceEntry, type ListRunsParams, type RunSummary } from "../api";
import { loadEntries } from "../registry";
import { StatusChip, MethodologyBadge, NoDevActivityChip, fmtTime, ErrorPanel } from "./shared";

const PAGE_SIZE = 25;

export default function RunsList({ invalidateSignal }: { invalidateSignal?: number }) {
  const [datasources] = useState<DataSourceEntry[]>(() => loadEntries());
  const [active, setActive] = useState(0);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState<{ runtime: string; methodology: string; status: string }>({
    runtime: "", methodology: "", status: "",
  });

  const ds = datasources[active];

  const fetchPage = useCallback(
    async (append: boolean, nextCursor?: string | null) => {
      if (!ds) return;
      setLoading(true);
      setError(null);
      const params: ListRunsParams = {
        limit: PAGE_SIZE,
        runtime: filters.runtime || undefined,
        methodology: filters.methodology || undefined,
        status: (filters.status || undefined) as ListRunsParams["status"],
        cursor: nextCursor ?? undefined,
      };
      try {
        const page = await listRuns(ds, params);
        setRuns((prev) => (append ? [...prev, ...page.items] : page.items));
        setCursor(page.next_cursor);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
        if (!append) setRuns([]);
      } finally {
        setLoading(false);
      }
    },
    [ds, filters],
  );

  useEffect(() => {
    void fetchPage(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active, filters.runtime, filters.methodology, filters.status]);

  // SSE frame -> invalidate the current page fetch (never a fake row insert).
  // App-level debounce keeps a burst to one refetch; appended "更多" pages
  // reset to page 1 on invalidate — honest, the cursor stays available.
  useEffect(() => {
    if (invalidateSignal) void fetchPage(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invalidateSignal]);

  const touch = "min-h-[40px] px-3 rounded border border-ink/20 bg-panel text-sm";

  return (
    <div className="flex flex-col gap-4">
      {datasources.length > 1 && (
        <div className="flex flex-wrap gap-2 text-sm">
          {datasources.map((d, i) => (
            <button key={d.name} onClick={() => setActive(i)}
              className={`${touch} ${i === active ? "border-accent text-accent font-semibold" : ""}`}>
              {d.name}
            </button>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 gap-2">
        <input
          aria-label="runtime 篩選"
          placeholder="runtime（例：hermes）"
          className={touch}
          value={filters.runtime}
          onChange={(e) => setFilters((f) => ({ ...f, runtime: e.target.value }))}
        />
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          <input
            aria-label="methodology 篩選"
            placeholder="methodology（例：superpowers）"
            className={touch}
            value={filters.methodology}
            onChange={(e) => setFilters((f) => ({ ...f, methodology: e.target.value }))}
          />
          <select
            aria-label="status 篩選"
            className={touch}
            value={filters.status}
            onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
          >
            <option value="">全部狀態</option>
            <option value="done">done</option>
            <option value="failed">failed</option>
            <option value="running">running</option>
            <option value="unknown">unknown</option>
          </select>
        </div>
      </div>

      {error && <ErrorPanel message={error} onRetry={() => void fetchPage(false)} />}

      {!error && runs.length === 0 && !loading && (
        <div className="bg-panel rounded-lg p-6 text-center text-ink/70">
          尚無 run——資料源目前沒有任何執行紀錄。
        </div>
      )}

      <ul className="flex flex-col gap-2">
        {runs.map((r) => (
          <li key={r.run_id}>
            <a
              href={`#/run/${encodeURIComponent(r.run_id)}`}
              className="block bg-panel rounded-lg p-3 border border-ink/10 hover:border-accent/40 min-h-[40px]"
            >
              <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:gap-2">
                <span className="font-semibold truncate">{r.title ?? r.run_id}</span>
                <span className="sm:ml-auto flex flex-wrap items-center gap-1">
                  <StatusChip status={r.status} />
                  <MethodologyBadge methodology={r.methodology} />
                  <NoDevActivityChip devActivity={r.dev_activity} />
                </span>
              </div>
              <div className="text-xs text-ink/60 mt-1 flex gap-3">
                <span>{fmtTime(r.started)}</span>
                <span>階段 {r.stages_done}/{r.stages_total}</span>
              </div>
            </a>
          </li>
        ))}
      </ul>

      {loading && <p className="text-sm text-ink/60 text-center">載入中…</p>}

      {!loading && cursor && (
        <button onClick={() => void fetchPage(true, cursor)}
          className="self-center min-h-[40px] px-6 py-2 rounded bg-accent text-panel font-semibold">
          更多
        </button>
      )}
    </div>
  );
}
