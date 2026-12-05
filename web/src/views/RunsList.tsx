// Runs EXPLORER — the standalone #/runs route (v0.0.8 R3; binding anchor:
// docs/evidence/v008-redesign/mock-runs.html). The R2/V4 IA surgery moved
// the observability zones to the Dashboard route: this page is table-first,
// page-wide, with the anchor pagehead (h1 + "N in view" + search + filter
// chips) and the master-detail pair at >=1280px (review V4): list on the
// 12-col span-8, the detail on span-4 — an UNSELECTED run renders the
// guidance panel, never a blank column.
//
// Six columns (brief §7, binding): Run (name + id secondary line) /
// Status / Methodology / Runtime / Duration / Started. The Duration face
// (v0.0.8 R3b, owner ruling B 12/05): the server's optional duration_ms
// renders via the SHARED runRow.fmtDuration; an unmeasured run carries no
// key -> the honest em-dash + title "timing in run view" (ruling A stays
// the absent face — durations are NEVER derived client-side from partial
// fields (runRow honesty law, pinned in runRow.test.ts)).
//
// Filters: the SAME server-side params as before (runtime / methodology /
// status ride listRuns — datasourceTabReset / endpointSync / registry pins
// stay true). The anchor's filter CHIPS are disclosures wrapping those
// exact controls; the search box is CLIENT-side over the loaded page
// (name/id substring) because the listRuns contract has no q param — the
// API is frozen this blade (design §6 iron law).
//
// >=1280px master-detail: click/Enter selects in place; below that the
// rows navigate the existing #/run/<id> deep links (unchanged scheme —
// ArtifactLane.test.ts pins runRouteLink). <768px the table collapses to
// labelled blocks via theme.css (data-label) and the shell is topnav.
// Offline -> ErrorPanel; zero rows -> "no runs" copy; filters exclude all
// -> "No runs match the current filters" + clear-filters action; first
// load -> skeleton rows. The fetch/filter/cursor/SSE state machine below
// is deliberately identical to v0.0.3.1 (no regressions).

import { useCallback, useEffect, useState, type ReactNode } from "react";
import { listRuns, type ListRunsParams, type RunSummary } from "../api";
import { useDatasourceEntries, useDatasourceTab } from "../endpointSync";
import { runRowModel, type RunRowSource } from "../runRow";
import { fullValueTitle } from "../truncate";
import RunDetail from "./RunDetail";
import {
  StatusChip, MethodologyBadge, NoDevActivityChip, CopyButton, fmtTime,
  ErrorPanel, RuntimeChip, Button, Input, Select, Tabs, useViewportWidth,
  NO_DATASOURCE_TEXT,
} from "./shared";

const PAGE_SIZE = 25;

// --- table topology pure maps (views/RunsList.test.ts pins) ---------------
/** Columns are BINDING (v0.0.8 R3 brief §7, moving the v0.0.3.2 five-column
 *  ruling): exactly these six. The ledger records the 5->6 edit (Duration
 *  joins, Status moves ahead of Methodology per the anchor row order). */
export const RUN_TABLE_COLUMNS = ["Run", "Status", "Methodology", "Runtime", "Duration", "Started"] as const;

/** Fixed-layout column widths (%), one per column — CF-6.1 sizing law
 *  carried: sized so the status column's chip BOX fits its longest single
 *  line at every shell width AND the six uppercase-free headers never
 *  clip mid-word (R3 vision pass: 7% squeezed 'Duration' to 'Durati').
 *  Run keeps the wrap budget, Duration stays the narrowest real header. */
export const RUN_COL_WIDTHS = [24, 20, 16, 11, 12, 17] as const;

/** >=1280px: master-detail (list + RunDetail panel). Below: route pages. */
export function runsLayout(width: number): "master-detail" | "list-full" {
  return width >= 1280 ? "master-detail" : "list-full";
}

/** Selected-row class: the .row-selected utility (accent-soft + inset
 *  rail) applies ONLY in master-detail and ONLY to the matching row. */
export function selectedRowClass(selectedId: string | null, runId: string, masterDetail: boolean): string {
  return masterDetail && selectedId === runId ? " row-selected" : "";
}

/** Row activation (click/Enter): select in place, or navigate the existing
 *  deep link (encodeURIComponent kept byte-compatible with the old hrefs). */
export function openRunAction(masterDetail: boolean, runId: string):
  { kind: "select" } | { kind: "navigate"; hash: string } {
  return masterDetail ? { kind: "select" } : { kind: "navigate", hash: `#/run/${encodeURIComponent(runId)}` };
}

/** RunSummary -> the six columns via the SHARED runRow model (line model
 *  unchanged except Duration: v0.0.8 R3b renders the server's duration_ms
 *  through runRow.fmtDuration — the ONE shared formatter; runtime split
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
    durationText: m.timing.durationText, // server duration_ms, or null (absent)
    progressText: m.progress.text,
    devActivity: row.dev_activity,
  };
}

// ---------------- Duration column (ruling B: server value, honest dash) ---
/** v0.0.8 R3b (owner ruling B, ledger 12/05): a measured run ships
 *  duration_ms (the backend's ONE law) -> the cell renders the formatted
 *  span via the SHARED runRow.fmtDuration (never raw ms digits). An
 *  unmeasured run carries no key -> ruling A's honest em-dash + timing
 *  pointer stays the ABSENT face, unchanged. */
export const DURATION_CELL_TITLE = "timing in run view";
export function durationCellText(durationText: string | null): string {
  return durationText ?? "—";
}

// ---------------- search + empty-state pure models ------------------------
/** Client-side search over the LOADED page (name / id substring, case-
 *  insensitive). An empty query is the identity — never a filter of
 *  nothing. Server-side filters have already shaped `runs`. */
export function visibleRuns(runs: RunSummary[], query: string): RunSummary[] {
  const q = query.trim().toLowerCase();
  if (!q) return runs;
  return runs.filter((r) =>
    (r.title ?? "").toLowerCase().includes(q) || r.run_id.toLowerCase().includes(q));
}

/** Any active narrowing (server filters OR the search box)? Drives the
 *  empty-state choice below. */
export function hasActiveNarrowing(f: { runtime: string; methodology: string; status: string }, query: string): boolean {
  return Boolean(f.runtime || f.methodology || f.status || query.trim());
}

export const NO_RUNS_COPY = "No runs yet — this datasource has no execution records.";
export const NO_MATCH_COPY = "No runs match the current filters";
export type ExplorerEmptyState = "skeleton" | "error" | "no-runs" | "no-match" | "rows";
/** Which face the list area shows (viewCount = AFTER the client search). */
export function emptyStateKind(opts: {
  error: boolean; loading: boolean; serverCount: number; viewCount: number; narrowing: boolean;
}): ExplorerEmptyState {
  if (opts.error) return "error";
  if (opts.serverCount === 0 && opts.loading) return "skeleton";
  if (opts.serverCount === 0) return opts.narrowing ? "no-match" : "no-runs";
  if (opts.viewCount === 0) return "no-match";
  return "rows";
}

/** Right pane of the >=1280 master-detail: guidance until a row is
 *  picked — the column is NEVER blank (brief §3). */
export function detailPaneMode(selectedId: string | null): "guidance" | "detail" {
  return selectedId ? "detail" : "guidance";
}

/** The pagehead counter phrase — the count AFTER search over the loaded
 *  rows, never the server total (never claims rows that are not shown). */
export function inViewLabel(n: number): string {
  return `${n} in view`;
}

const TableHead = () => (
  <>
    <colgroup>
      {RUN_COL_WIDTHS.map((w, i) => <col key={RUN_TABLE_COLUMNS[i]} style={{ width: `${w}%` }} />)}
    </colgroup>
    <thead>
      {/* R3 header-fit law (vision pass): at the list-full bands the six
          labels must still print whole — the cell padding steps 12->8
          below the lg breakpoint (token-equivalent space-3/space-2),
          buying each narrow column its label's width. */}
      <tr>{RUN_TABLE_COLUMNS.map((c) => <th key={c} scope="col" className="px-2 lg:px-3">{c}</th>)}</tr>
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
          <td><div className="h-4 w-8 rounded band-muted animate-pulse" /></td>
          <td><div className="h-4 w-24 rounded band-muted animate-pulse" /></td>
        </tr>
      ))}
    </tbody>
  );
}

// The anchor's filter chips (mock-runs pagehead): a button chip that
// DISCLOSES the exact control the v0.0.4 filters used — same aria-labels,
// same values flowing into listRuns params. `summary` is the current face
// ("all" when nothing is picked).
function FilterChip({ kind, summary, active, children }:
{ kind: string; summary: string; active: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex flex-col items-start">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className={`chip${active ? " chip-active" : ""}`}
        title={`${kind} filter`}
      >
        <span className="min-w-0 truncate-1">{kind}: {summary} ▾</span>
      </button>
      {open && (
        <div className="card card-raised absolute mt-1 p-2 flex flex-col gap-1 min-w-[200px]"
             style={{ zIndex: "var(--z-sticky)" }}>
          {children}
        </div>
      )}
    </span>
  );
}

// The anchor's guidance panel (mock-runs right pane, unselected): centered
// face — the column is never blank and the copy claims nothing about data.
function GuidancePanel() {
  return (
    <div className="flex flex-col items-center justify-center text-center min-h-[420px] p-4"
         data-testid="guidance-panel">
      <div className="card flex items-center justify-center w-11 h-11 text-xl text-ink-soft" aria-hidden>
        ↗
      </div>
      <div className="mt-3 font-semibold text-ink">Select a run</div>
      <p className="ds-small mt-1">its summary, workflow and evidence appear here.</p>
      <p className="ds-small mt-1">Shortcut: Enter on a focused row.</p>
    </div>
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
  // R3: the search box is client-side (the listRuns contract carries no q
  // param — API frozen, design §6). It never touches the fetch machine.
  const [query, setQuery] = useState("");
  // R3: the /stats zones moved to the Dashboard route — this view no
  // longer fetches or renders them (single source, one cadence owner).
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
    // fetchPage identity covers mount, filters AND the datasource switch
    // (v0.0.6.1: its ds closure changes only when the endpoint sync lands).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchPage, active]);

  // stats refetch: R3 — MOVED OUT with the zones to views/Dashboard.tsx
  // (mount / datasource switch + the SSE invalidation tick — the same
  // cadence contract, now owned by one view).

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

  const clearFilters = () => {
    setFilters({ runtime: "", methodology: "", status: "" });
    setQuery("");
  };

  const rows = visibleRuns(runs, query);
  const narrowing = hasActiveNarrowing(filters, query);
  const emptyState = emptyStateKind({
    error: Boolean(error), loading, serverCount: runs.length,
    viewCount: rows.length, narrowing,
  });

  const explorer = (
    <div className="flex flex-col gap-4 min-w-0">
      {/* anchor pagehead: h1 + in-view count, then search + filter chips */}
      <div className="ds-pagehead flex-wrap">
        <h1>Runs</h1>
        <span className="ds-sub">{inViewLabel(rows.length)}</span>
        <div className="ml-auto flex flex-wrap items-center gap-2 min-w-0">
          <Input
            aria-label="Search runs"
            placeholder="Search name, id…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-[180px] max-w-full"
          />
          <FilterChip kind="status" active={Boolean(filters.status)}
                      summary={filters.status || "all"}>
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
          </FilterChip>
          <FilterChip kind="methodology" active={Boolean(filters.methodology)}
                      summary={filters.methodology || "all"}>
            <Input
              aria-label="methodology filter"
              placeholder="methodology, e.g. superpowers"
              value={filters.methodology}
              onChange={(e) => setFilters((f) => ({ ...f, methodology: e.target.value }))}
            />
          </FilterChip>
          <FilterChip kind="runtime" active={Boolean(filters.runtime)}
                      summary={filters.runtime || "all"}>
            <Input
              aria-label="runtime filter"
              placeholder="runtime, e.g. hermes"
              value={filters.runtime}
              onChange={(e) => setFilters((f) => ({ ...f, runtime: e.target.value }))}
            />
          </FilterChip>
        </div>
      </div>

      {datasources.length > 1 && (
        <Tabs items={datasources.map((d) => d.name)} active={active} onChange={setActive}
              ariaLabel="Datasource" controlsId="runs-list" />
      )}

      {error && <ErrorPanel message={error} onRetry={() => void fetchPage(false)} />}

      {emptyState === "skeleton" && (
        <div aria-label="Loading" aria-busy="true">
          <table className="runs-table">
            <TableHead />
            <SkeletonRows />
          </table>
        </div>
      )}

      {emptyState === "no-runs" && (
        <div className="card p-6 text-center text-ink-soft" data-testid="runs-empty-face">
          {/* V4b state audit: an empty registry is a stated absence with
              its route to the fix — never the "no runs" claim, which would
              blame a datasource that does not exist. */}
          {datasources.length === 0 ? NO_DATASOURCE_TEXT : NO_RUNS_COPY}
        </div>
      )}

      {emptyState === "no-match" && (
        <div className="card p-6 text-center text-ink-soft flex flex-col items-center gap-3"
             data-testid="no-match-panel">
          <p>{NO_MATCH_COPY}</p>
          <Button variant="secondary" className="px-4" onClick={clearFilters}>
            Clear filters
          </Button>
        </div>
      )}

      {(emptyState === "rows") && (
        <table id="runs-list" className="runs-table">
          <caption className="sr-only">
            Argus run list; {masterDetail ? "select a row to see details in the right pane" : "press Enter or click to open details"}.
          </caption>
          <TableHead />
          <tbody aria-busy={loading}>
            {rows.map((r) => {
              // Cells come from the SHARED runRow model (honesty rules live
              // there): Duration shows the server's formatted duration_ms
              // when the row carries it — the em-dash + pointer otherwise
              // (never a client-side derivation).
              const m = runTableCells(r);
              const selected = masterDetail && selectedId === m.runId;
              // v0.0.4.1 T1 (Roy ruling) row typography: Run column title =
              // .clamp-2 (two lines, full value on title), run_id / chips =
              // .truncate-1 single line (full value on title + CopyButton);
              // R3/V3: the dev-activity chip joins that law — no wrapping
              // chrome inside the Status cell, no Stages-line collision.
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
                  <td data-label="Status">
                    <div className="flex flex-col gap-1 items-start min-w-0">
                      <StatusChip status={m.status} />
                      <NoDevActivityChip devActivity={m.devActivity} />
                      <span className="text-xs text-ink-soft">Stages {m.progressText}</span>
                    </div>
                  </td>
                  <td data-label="Methodology">
                    <MethodologyBadge methodology={m.methodology} />
                  </td>
                  <td data-label="Runtime">
                    {m.runtimeIds && <RuntimeChip ids={m.runtimeIds} />}
                  </td>
                  <td data-label="Duration" title={m.durationText ? undefined : DURATION_CELL_TITLE}>
                    <span className="font-mono tabular-nums text-ink-soft">{durationCellText(m.durationText)}</span>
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

  if (!masterDetail) return explorer;

  // >=1280px (R3 anchor parity): the mock's 12-col grid — list span 8,
  // right pane span 4 (guidance until picked, then the SAME RunDetail
  // component — no second implementation). The <1280 deep-link route
  // pages are untouched.
  return (
    <div className="ds-grid items-start">
      <div className="col-span-8 min-w-0">{explorer}</div>
      <aside className="card card-raised detail-panel col-span-4 min-w-0 p-3"
             aria-label="Run details for the selected row"
             data-testid="runs-detail-pane">
        {detailPaneMode(selectedId) === "detail" ? (
          <RunDetail key={selectedId!} runId={selectedId!} invalidateSignal={invalidateSignal} datasourceEndpoint={datasourceEndpoint} />
        ) : (
          <GuidancePanel />
        )}
      </aside>
    </div>
  );
}
