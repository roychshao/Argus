// Runs list (v0.0.3.2 T4 table redesign; information architecture from
// v0.0.3.1 blade 3): a five-column table — Run / Methodology / Status /
// Runtime / Started (columns binding per brief). Run cell = objective
// (title, or the honest (未命名 run) fallback) with run_id as a secondary
// monospace line + CopyButton (40px target kept). The objective never
// truncates silently: titles clamp at two lines (.clamp-2), identifiers
// (run_id/chips) sit on one line with ellipsis (.truncate-1) — the full
// value always rides title/CopyButton. v0.0.4.1 T1, Roy typography ruling.
// >=1280px the list pairs with the SAME RunDetail component in a 40% detail
// column (master-detail; click/Enter selects); below 1280px rows navigate
// to the existing #/run/<id> route pages, deep links unchanged. <768px the
// table collapses to labelled blocks via theme.css (data-label), so no
// column information is hidden.
// Offline -> ErrorPanel; zero rows -> empty state; first load -> skeleton
// rows. The fetch/filter/cursor/SSE state machine below is deliberately
// identical to v0.0.3.1 (no regressions).

import { useCallback, useEffect, useState } from "react";
import { getStats, listRuns, type ListRunsParams, type RunSummary, type StatsResponse } from "../api";
import { useDatasourceEntries, useDatasourceTab } from "../endpointSync";
import { runRowModel, type RunRowSource } from "../runRow";
import { fullValueTitle } from "../truncate";
import RunDetail from "./RunDetail";
import StatsCards from "./StatsCards";
import {
  StatusChip, MethodologyBadge, NoDevActivityChip, CopyButton, fmtTime,
  ErrorPanel, RuntimeChip, Button, Input, Select, Tabs, useViewportWidth,
} from "./shared";

const PAGE_SIZE = 25;

// --- table topology pure maps (views/RunsList.test.ts pins) ---------------
/** Columns are BINDING (task-4 brief Step 2): exactly these five. */
export const RUN_TABLE_COLUMNS = ["Run", "Methodology", "Status", "Runtime", "Started"] as const;

/** Fixed-layout column widths (%), one per column — CF-6.1 (task-5 review):
 *  sized so the Methodology chip's BOX fits at every shell width (narrowest
 *  list-full now = 768px topnav, content 736px after the CF-T6.1 band flip);
 *  Run keeps the wrap budget, the rest carry chips/dates with no clipping —
 *  shared.tsx chips cap at max-w-full and long values wrap inside. */
export const RUN_COL_WIDTHS = [32, 18, 16, 16, 18] as const;

/** >=1280px: master-detail (list + RunDetail panel). Below: route pages. */
export function runsLayout(width: number): "master-detail" | "list-full" {
  return width >= 1280 ? "master-detail" : "list-full";
}

/** Selected-row class: the .row-selected utility (accent-soft + rail)
 *  applies ONLY in master-detail and ONLY to the matching row. */
export function selectedRowClass(selectedId: string | null, runId: string, masterDetail: boolean): string {
  return masterDetail && selectedId === runId ? " row-selected" : "";
}

/** Row activation (click/Enter): select in place, or navigate the existing
 *  deep link (encodeURIComponent kept byte-compatible with the old hrefs). */
export function openRunAction(masterDetail: boolean, runId: string):
  { kind: "select" } | { kind: "navigate"; hash: string } {
  return masterDetail ? { kind: "select" } : { kind: "navigate", hash: `#/run/${encodeURIComponent(runId)}` };
}

/** RunSummary -> the five columns via the SHARED runRow model (line model
 *  unchanged: duration is never derived from a list row, runtime split
 *  verbatim, untitled fallback honest). */
export function runTableCells(row: RunRowSource) {
  const m = runRowModel(row);
  return {
    runId: m.runId,
    objective: m.objective,
    hasTitle: m.hasTitle,
    methodology: m.source,
    status: m.status,
    runtimeIds: m.runtimeIds,
    started: m.timing.started, // raw ISO passthrough — fmtTime is the view's job
    durationText: m.timing.durationText, // always null for list rows (pinned)
    progressText: m.progress.text,
    devActivity: row.dev_activity,
  };
}

const TableHead = () => (
  <>
    <colgroup>
      {RUN_COL_WIDTHS.map((w, i) => <col key={RUN_TABLE_COLUMNS[i]} style={{ width: `${w}%` }} />)}
    </colgroup>
    <thead>
      <tr>{RUN_TABLE_COLUMNS.map((c) => <th key={c} scope="col">{c}</th>)}</tr>
    </thead>
  </>
);

// Skeleton keeps the table shape (restyled, not removed — brief).
function SkeletonRows() {
  return (
    <tbody aria-busy="true">
      {[0, 1, 2].map((i) => (
        <tr key={i} aria-hidden className="runs-row">
          <td>
            <div className="h-4 w-2/3 rounded band-muted animate-pulse" />
            <div className="mt-2 h-3 w-1/2 rounded band-muted animate-pulse" />
          </td>
          <td><div className="h-4 w-16 rounded band-muted animate-pulse" /></td>
          <td><div className="h-4 w-16 rounded band-muted animate-pulse" /></td>
          <td><div className="h-4 w-12 rounded band-muted animate-pulse" /></td>
          <td><div className="h-4 w-24 rounded band-muted animate-pulse" /></td>
        </tr>
      ))}
    </tbody>
  );
}

export default function RunsList({ invalidateSignal, datasourceEndpoint }:
{ invalidateSignal?: number; datasourceEndpoint?: string }) {
  // v0.0.6.1: the snapshot reloads exactly when the ACTIVE endpoint string
  // changes; fetchPage below rides that identity (refetch on switch).
  const datasources = useDatasourceEntries(datasourceEndpoint);
  // F-61-A: the tab index resets to 0 exactly when the active endpoint
  // identity changes (the new 「目前」 entry sits at index 0); same-endpoint
  // re-renders keep the user's pick. setActive(0) below stays a no-op there.
  const [active, setActive] = useDatasourceTab(datasourceEndpoint);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // v0.0.4 T4: the stats cards ride the SAME invalidation cadence as the
  // list (openapi /stats staleness rule: the endpoint is not event-driven,
  // so "refetch on the list-invalidate cadence" is THE client contract).
  // Filter changes deliberately do NOT refetch stats — /stats ignores
  // filters (whole-corpus snapshot, design §3).
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [statsError, setStatsError] = useState<string | null>(null);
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

  const fetchStats = useCallback(async () => {
    if (!ds) return;
    try {
      setStats(await getStats(ds));
      setStatsError(null);
    } catch (e) {
      setStats(null);
      setStatsError(e instanceof Error ? e.message : String(e));
    }
  }, [ds]);

  useEffect(() => {
    void fetchPage(false);
    // fetchPage identity covers mount, filters AND the datasource switch
    // (v0.0.6.1: its ds closure changes only when the endpoint sync lands).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchPage, active]);

  // stats refetch: mount / datasource switch + the SSE invalidation tick —
  // the same cadence the list refetch uses (see the state comment above).
  useEffect(() => {
    void fetchStats();
  }, [fetchStats, active, invalidateSignal]);

  // SSE frame -> invalidate the current page fetch (never a fake row insert).
  // App-level debounce keeps a burst to one refetch; appended "更多" pages
  // reset to page 1 on invalidate — honest, the cursor stays available.
  useEffect(() => {
    if (invalidateSignal) void fetchPage(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invalidateSignal]);

  // --- T4 shell/selection state (view-only; the machine above untouched) --
  const masterDetail = runsLayout(useViewportWidth()) === "master-detail";
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const onOpen = (runId: string) => {
    const action = openRunAction(masterDetail, runId);
    if (action.kind === "select") setSelectedId(runId);
    else window.location.hash = action.hash;
  };

  const listColumn = (
    <div className="flex flex-col gap-4 min-w-0">
      {/* v0.0.4 T4 stats cards — the TOP slot of the list (design §4);
          all values arrive from /stats via the pure model, never a
          frontend constant. */}
      <StatsCards data={stats} error={statsError} />
      {datasources.length > 1 && (
        <Tabs items={datasources.map((d) => d.name)} active={active} onChange={setActive}
              ariaLabel="Datasource" controlsId="runs-list" />
      )}

      <div className="grid grid-cols-1 gap-2">
        <Input
          aria-label="runtime filter"
          placeholder="runtime, e.g. hermes"
          value={filters.runtime}
          onChange={(e) => setFilters((f) => ({ ...f, runtime: e.target.value }))}
        />
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
          <Input
            aria-label="methodology filter"
            placeholder="methodology, e.g. superpowers"
            value={filters.methodology}
            onChange={(e) => setFilters((f) => ({ ...f, methodology: e.target.value }))}
          />
          <Select
            aria-label="status filter"
            value={filters.status}
            onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
          >
            <option value="">All statuses</option>
            <option value="done">done</option>
            <option value="failed">failed</option>
            <option value="running">running</option>
            <option value="unknown">unknown</option>
          </Select>
        </div>
      </div>

      {error && <ErrorPanel message={error} onRetry={() => void fetchPage(false)} />}

      {!error && runs.length === 0 && loading && (
        <div aria-label="Loading" aria-busy="true">
          <table className="runs-table">
            <TableHead />
            <SkeletonRows />
          </table>
        </div>
      )}

      {!error && runs.length === 0 && !loading && (
        <div className="card p-6 text-center text-ink-soft">
          No runs yet — this datasource has no execution records.
        </div>
      )}

      {!error && runs.length > 0 && (
        <table id="runs-list" className="runs-table">
          <caption className="sr-only">
            Argus run list; {masterDetail ? "select a row to see details in the right pane" : "press Enter or click to open details"}.
          </caption>
          <TableHead />
          <tbody aria-busy={loading}>
            {runs.map((r) => {
              // Cells come from the SHARED runRow model (honesty rules live
              // there): durationText is always null in a list row — the
              // detail page owns end/duration, never a dash here.
              const m = runTableCells(r);
              const selected = masterDetail && selectedId === m.runId;
              // v0.0.4.1 T1 (Roy ruling) row typography: Run 欄 title = .clamp-2
              // (兩行上限，全值在 title), run_id / chips = .truncate-1 單行
              // ellipsis（全值在 title + CopyButton）; td 由 theme.css 裁行。
              return (
                <tr
                  key={m.runId}
                  tabIndex={0}
                  className={`runs-row${selectedRowClass(selectedId, m.runId, masterDetail)}`}
                  onClick={() => onOpen(m.runId)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") { e.preventDefault(); onOpen(m.runId); }
                  }}
                >
                  <td data-label="Run" className="max-w-[46ch]">
                    <span className="font-semibold text-ink clamp-2"
                          title={fullValueTitle(m.hasTitle ? r.title : null)}>
                      {m.objective}
                    </span>
                    {selected && <span className="sr-only">Selected — details in the right pane</span>}
                    <div className="mt-1.5 flex items-center gap-x-2 text-xs text-ink-soft min-w-0">
                      <span className="font-mono truncate-1" title={m.runId}>{m.runId}</span>
                      <CopyButton text={m.runId} />
                    </div>
                  </td>
                  <td data-label="Methodology">
                    <MethodologyBadge methodology={m.methodology} />
                  </td>
                  <td data-label="Status">
                    <div className="flex flex-col gap-1 items-start">
                      <StatusChip status={m.status} />
                      <NoDevActivityChip devActivity={m.devActivity} />
                      <span className="text-xs text-ink-soft">Stages {m.progressText}</span>
                    </div>
                  </td>
                  <td data-label="Runtime">
                    {m.runtimeIds && <RuntimeChip ids={m.runtimeIds} />}
                  </td>
                  <td data-label="Started">
                    {m.started && <span className="text-sm text-ink-soft">{fmtTime(m.started)}</span>}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      {loading && <p className="text-sm text-ink-soft text-center">Loading…</p>}

      {!loading && cursor && (
        <Button variant="primary" className="self-center px-6"
                onClick={() => void fetchPage(true, cursor)}>
          More
        </Button>
      )}
    </div>
  );

  if (!masterDetail) return listColumn;

  // >=1280px (spec §4): list 60% / RunDetail component 40% — the SAME
  // RunDetail, no second implementation; deep-link route pages below 1280
  // are untouched. Placeholder text claims nothing about data.
  return (
    <div className="flex items-start gap-4">
      <div className="w-[60%]">{listColumn}</div>
      <aside className="card card-raised detail-panel w-[40%] min-w-0 p-3"
             aria-label="Run details for the selected row">
        {selectedId ? (
          <RunDetail key={selectedId} runId={selectedId} invalidateSignal={invalidateSignal} datasourceEndpoint={datasourceEndpoint} />
        ) : (
          <p className="text-sm text-ink-soft p-2">
            Select any run in the left column — click or Enter — to see its details here.
          </p>
        )}
      </aside>
    </div>
  );
}
