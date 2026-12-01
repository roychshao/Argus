// Mobile-first runs list (v0.0.3.1 blade 3 information architecture):
// line 1 = objective (title, or (未命名 run)), line 2 = source/methodology/
// status/progress chips (hue as dot/badge bg, ink text), line 3 = started +
// run_id as secondary monospace with a copy button. ≤420px single column;
// cursor "更多"; runtime/methodology/status filters; offline -> ErrorPanel;
// zero rows -> empty state; first load -> skeleton rows. The fetch/state
// machine below is deliberately identical to v0.0.3 (no regressions).

import { useCallback, useEffect, useState } from "react";
import { listRuns, type DataSourceEntry, type ListRunsParams, type RunSummary } from "../api";
import { loadEntries } from "../registry";
import { runRowModel } from "../runRow";
import { StatusChip, MethodologyBadge, NoDevActivityChip, CopyButton, fmtTime, ErrorPanel, RuntimeChip } from "./shared";

const PAGE_SIZE = 25;

function SkeletonRow() {
  return (
    <div aria-hidden className="bg-panel border border-line rounded-md p-3 min-h-[88px] animate-pulse">
      <div className="h-4 w-2/3 rounded bg-panel-alt" />
      <div className="mt-2 flex gap-2">
        <div className="h-4 w-16 rounded bg-panel-alt" />
        <div className="h-4 w-16 rounded bg-panel-alt" />
      </div>
      <div className="mt-2 h-3 w-1/2 rounded bg-panel-alt" />
    </div>
  );
}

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

  const touch = "min-h-[40px] px-3 rounded-md border border-line bg-panel text-sm text-ink placeholder:text-ink-soft";

  return (
    <div className="flex flex-col gap-4">
      {datasources.length > 1 && (
        <div className="flex flex-wrap gap-2 text-sm">
          {datasources.map((d, i) => (
            <button key={d.name} onClick={() => setActive(i)}
              className={`${touch} ${i === active ? "border-primary font-semibold text-primary" : "text-ink"}`}>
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

      {!error && runs.length === 0 && loading && (
        <div className="flex flex-col gap-2" aria-label="載入中" aria-busy="true">
          <SkeletonRow />
          <SkeletonRow />
          <SkeletonRow />
        </div>
      )}

      {!error && runs.length === 0 && !loading && (
        <div className="bg-panel rounded-md border border-line p-6 text-center text-ink-soft">
          尚無 run——資料源目前沒有任何執行紀錄。
        </div>
      )}

      <ul className="flex flex-col gap-2" aria-busy={loading}>
        {runs.map((r) => {
          // Line 2 (above): the runtime chip renders FIRST when the
          // 2026-12-01 amendment field carries ids; otherwise the row is
          // the methodology-only fallback. durationText is always null
          // here: RunSummary has no end field, and a list row never claims
          // or dashes what the data cannot support (detail page owns that).
          const m = runRowModel(r);
          return (
            <li key={m.runId} className="relative">
              <a
                href={`#/run/${encodeURIComponent(m.runId)}`}
                className="block bg-panel rounded-md p-3 border border-line hover:border-primary/50 min-h-[40px]"
              >
                {/* line 1 — objective */}
                <div className="font-semibold text-ink max-w-[60ch] truncate"
                  title={m.hasTitle ? r.title ?? undefined : undefined}>
                  {m.objective}
                </div>
                {/* line 2 — runtime / source / methodology / status / progress.
                    The runtime chip renders FIRST when the amendment field
                    carries ids; pre-amendment rows keep the methodology-only
                    fallback (no dash, no invented runtime). */}
                <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs">
                  {m.runtimeIds && <RuntimeChip ids={m.runtimeIds} />}
                  <MethodologyBadge methodology={m.source} />
                  <StatusChip status={m.status} />
                  <NoDevActivityChip devActivity={r.dev_activity} />
                  {m.timing.durationText && (
                    <span className="text-ink-soft">耗時 {m.timing.durationText}</span>
                  )}
                  <span className="text-ink-soft">階段 {m.progress.text}</span>
                </div>
                {/* line 3 — started + run_id (secondary monospace; copy sits right) */}
                <div className="mt-1.5 flex flex-wrap items-center gap-x-3 pr-24 text-xs text-ink-soft">
                  {m.timing.started && <span>開始 {fmtTime(m.timing.started)}</span>}
                  <span className="font-mono">{m.runId}</span>
                </div>
              </a>
              <div className="absolute bottom-2 right-2">
                <CopyButton text={m.runId} />
              </div>
            </li>
          );
        })}
      </ul>

      {loading && <p className="text-sm text-ink-soft text-center">載入中…</p>}

      {!loading && cursor && (
        <button onClick={() => void fetchPage(true, cursor)}
          className="self-center min-h-[40px] px-6 py-2 rounded-md bg-primary text-panel font-semibold hover:bg-primary-hover">
          更多
        </button>
      )}
    </div>
  );
}
