// Runs EXPLORER — the standalone #/runs route (12/12 full-cut REWRITE).
// The full-cut wire cut the methodology face: the six-column table becomes
// FIVE columns — Run (name + id secondary line) / Status / Runtime /
// Duration / Started. The Duration face (v0.0.8 R3b, owner ruling B
// 12/05): the server's optional duration_ms renders via the ONE shared
// fmtDuration; an unmeasured run carries no key -> the honest em-dash +
// title "timing in run view" (ruling A stays the absent face —
// durations are NEVER derived client-side from partial fields).
//
// Filters: runtime / status / project ride listRuns (the methodology
// filter param is CUT with the identification face). v0.0.13 (Run
// Project Grouping, Task 3): the project dropdown's options come from
// GET /api/v1/projects — the run-bound roster (a project with zero
// bound runs never appears; full-mask law), wrapped {"projects": [...]}.
// The filter CHIPS are disclosures wrapping those exact controls; the
// search box is CLIENT-side over the loaded page (name/id substring)
// because the listRuns contract has no q param.
//
// >=1280px master-detail: click/Enter selects in place; below that the
// rows navigate the existing #/run/<id> deep links (unchanged scheme).
// <768px the table collapses to labelled blocks via theme.css
// (data-label) and the shell is topnav. Offline -> ErrorPanel; zero rows
// -> "no runs" copy; filters exclude all -> "No runs match the current
// filters" + clear-filters action; first load -> skeleton rows. The
// fetch/filter/cursor/SSE state machine is unchanged (no regressions).
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { listProjects, listRuns, type ListRunsParams, type RunSummary } from "../api";
import { useDatasourceEntries, useDatasourceTab } from "../endpointSync";
import { fullValueTitle } from "../truncate";
import {
  StatusChip, fmtTime, ErrorPanel, RuntimeChip, Button,
  Input, Tabs, NO_DATASOURCE_TEXT,
} from "./shared";

const PAGE_SIZE = 25;

// --- table topology pure maps (views/RunsList.test.ts pins) ---------------
/** Columns are BINDING (12/12 full-cut: the Methodology column is CUT —
 *  five columns, the ledger records the 6->5 edit). */
export const RUN_TABLE_COLUMNS = ["Run", "Status", "Runtime", "Duration", "Started"] as const;

/** Fixed-layout column widths (%), one per column — CF-6.1 sizing law
 *  carried: sized so the status column's chip BOX fits its longest single
 *  line at every shell width AND the five uppercase-free headers never
 *  clip mid-word. */
export const RUN_COL_WIDTHS = [30, 24, 14, 14, 18] as const;

/** The run detail is a standalone page (#/run/:id) — the list never shows
 *  an inline detail panel. v0.0.12 Q2: the >=1280 master-detail split is
 *  CUT; clicking/Enter a row always navigates the deep link. */
export function runsLayout(_width: number): "list-full" {
  return "list-full";
}

/** Row activation (click/Enter): always navigate the existing deep link
 *  (encodeURIComponent kept byte-compatible with the old hrefs). */
export function openRunAction(_masterDetail: boolean, runId: string):
  { kind: "navigate"; hash: string } {
  return { kind: "navigate", hash: `#/run/${encodeURIComponent(runId)}` };
}

/** avg/whole ms -> readable span (the ONE shared formatter — the old
 *  runRow.fmtDuration home is CUT; this is its new single home). */
export function fmtDuration(ms: number): string {
  const s = ms / 1000;
  if (s < 90) return `${Math.max(1, Math.round(s))}s`;
  const m = s / 60;
  if (m < 90) return `${m.toFixed(m < 10 ? 1 : 0)}min`;
  return `${(m / 60).toFixed(1)}h`;
}

/** RunSummary -> the five columns (12/12 full-cut: inline fact mapping —
 *  the runRow identification model is CUT; honest fallbacks unchanged:
 *  untitled -> "Untitled", runtime split verbatim, duration server-only
 *  or null). v0.0.13: project rides as an OPTIONAL badge under the title. */
export function runTableCells(row: RunSummary) {
  const runtimeIds = row.runtime
    ? row.runtime.split(",").map((s) => s.trim()).filter(Boolean)
    : null;
  return {
    runId: row.run_id,
    objective: row.title ?? "Untitled",
    hasTitle: row.title !== null && row.title !== undefined,
    project: row.project, // v0.0.13: OPTIONAL — absent key means no project
    status: row.status,
    runtimeIds: runtimeIds && runtimeIds.length > 0 ? runtimeIds : null,
    started: row.started, // raw ISO passthrough — fmtTime is the view's job
    // server duration_ms, or null (absent) — NEVER a client derivation
    durationText: typeof row.duration_ms === "number"
      ? fmtDuration(row.duration_ms) : null,
    progressText: `${row.stages_done}/${row.stages_total}`,
  };
}

// ---------------- Duration column (ruling B: server value, honest dash) ---
/** v0.0.8 R3b (owner ruling B, ledger 12/05): a measured run ships
 *  duration_ms (the backend's ONE law) -> the cell renders the formatted
 *  span via fmtDuration (never raw ms digits). An unmeasured run carries
 *  no key -> ruling A's honest em-dash + timing pointer stays the ABSENT
 *  face, unchanged. */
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
 *  empty-state choice below. 12/12 full-cut: the methodology filter is gone.
 *  v0.0.13 Task 3: project joins the narrowing set (OPTIONAL key —
 *  the v0.0.4 pins that call this with runtime+status alone stay
 *  type-legal). */
export function hasActiveNarrowing(f: { runtime: string; status: string; project?: string }, query: string): boolean {
  return Boolean(f.runtime || f.status || f.project || query.trim());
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
      {/* R3 header-fit law (vision pass): at the list-full bands the five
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
function FilterChip({ kind, summary, active, children, highlight = false }:
{ kind: string; summary: string; active: boolean; children: ReactNode; highlight?: boolean }) {
  const [open, setOpen] = useState(false);
  const chipStyle = highlight && !active ? { borderColor: 'var(--color-accent)' } : {};
  return (
    <span className="relative inline-flex flex-col items-start" style={{ overflow: "visible" }}>
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className={`chip${active ? " chip-active" : ""}`}
        style={chipStyle}
        title={`${kind} filter`}
      >
        <span className="min-w-0 truncate-1">{kind}: {summary} ▾</span>
      </button>
      {open && (
        <div className="card card-raised absolute right-0 mt-1 p-2 flex flex-col gap-1 min-w-[220px] border border-border shadow-lg"
             style={{ zIndex: 9999 }}
             onClick={() => setOpen(false)}>
          {children}
        </div>
      )}
    </span>
  );
}

// Custom dropdown option button — matches the chip aesthetic instead of
// using native <select> options that inherit OS styling.
function FilterOption({ 
  value, 
  current, 
  onClick,
  label
}: { 
  value: string; 
  current: string; 
  onClick: (v: string) => void;
  label?: string;
}) {
  const isSelected = value === current || (value === "" && !current);
  const displayLabel = label || (value || "all");
  return (
    <button
      type="button"
      onClick={() => onClick(value)}
      className={`w-full text-left px-3 py-2 rounded text-sm transition-colors ${
        isSelected
          ? "bg-accent text-surface"
          : "hover:bg-surface-muted text-ink"
      }`}
    >
      {displayLabel}
    </button>
  );
}

export default function RunsList({ invalidateSignal, datasourceEndpoint }:
{ invalidateSignal?: number; datasourceEndpoint?: string }) {
  // v0.0.6.1: the snapshot reloads exactly when the ACTIVE endpoint string
  // changes; fetchPage below rides that identity (refetch on switch).
  const datasources = useDatasourceEntries(datasourceEndpoint);
  // F-61-A: the tab index resets to 0 exactly when the active endpoint
  // identity changes (the new "current" entry sits at index 0); same-endpoint
  // re-renders keep the user's pick. setActive(0) below stays a no-op there.
  const [active, setActive] = useDatasourceTab(datasourceEndpoint);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // R3: the search box is client-side (the listRuns contract carries no q
  // param — API frozen, design §6). It never touches the fetch machine.
  const [query, setQuery] = useState("");
  // 12/12 full-cut: the methodology filter is CUT (no identification rides
  // the wire) — the filter state carries runtime + status. v0.0.13
  // (Run Project Grouping, Task 3): project joins the server-filter set.
  const [filters, setFilters] = useState<{ runtime: string; status: string; project: string }>({
    runtime: "", status: "", project: "",
  });
  // v0.0.13 Task 3: the dropdown roster — GET /api/v1/projects, the
  // run-bound distinct project names (wrapped {"projects": [...]}).
  // Refetch rides the datasource identity; a failed/absent roster
  // degrades to [] (the dropdown then shows only "All projects" —
  // absence, never an error face).
  const [projects, setProjects] = useState<string[]>([]);

  const ds = datasources[active];

  const fetchPage = useCallback(
    async (append: boolean, nextCursor?: string | null) => {
      if (!ds) return;
      setLoading(true);
      setError(null);
      const params: ListRunsParams = {
        limit: PAGE_SIZE,
        runtime: filters.runtime || undefined,
        status: (filters.status || undefined) as ListRunsParams["status"],
        project: filters.project || undefined,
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

  // v0.0.13 Task 3: the project roster refetches exactly when the ACTIVE
  // datasource changes (same identity law as the runs fetch). The stale-
  // response guard keeps a slow answer from a previous datasource from
  // overwriting the current roster.
  useEffect(() => {
    if (!ds) { setProjects([]); return; }
    let alive = true;
    listProjects(ds)
      .then((r) => { if (alive) setProjects(r.projects); })
      .catch(() => { if (alive) setProjects([]); });
    return () => { alive = false; };
  }, [ds]);

  // SSE frame -> invalidate the current page fetch (never a fake row insert).
  // App-level debounce keeps a burst to one refetch; appended "More" pages
  // reset to page 1 on invalidate — honest, the cursor stays available.
  useEffect(() => {
    if (invalidateSignal) void fetchPage(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invalidateSignal]);

  // v0.0.12 Q2: the run detail is a standalone page (#/run/:id) — no inline
  // selection / right-pane. Clicking or pressing Enter on a row always
  // navigates the deep link.
  const onOpen = (runId: string) => {
    const action = openRunAction(false, runId);
    window.location.hash = action.hash;
  };

  const clearFilters = () => {
    setFilters({ runtime: "", status: "", project: "" });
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
            <FilterOption
              value=""
              current={filters.status}
              onClick={(v) => setFilters((f) => ({ ...f, status: v }))}
              label="All statuses"
            />
            <FilterOption
              value="done"
              current={filters.status}
              onClick={(v) => setFilters((f) => ({ ...f, status: v }))}
              label="done"
            />
            <FilterOption
              value="failed"
              current={filters.status}
              onClick={(v) => setFilters((f) => ({ ...f, status: v }))}
              label="failed"
            />
            <FilterOption
              value="running"
              current={filters.status}
              onClick={(v) => setFilters((f) => ({ ...f, status: v }))}
              label="running"
            />
            <FilterOption
              value="unknown"
              current={filters.status}
              onClick={(v) => setFilters((f) => ({ ...f, status: v }))}
              label="unknown"
            />
          </FilterChip>
          <FilterChip kind="project" active={Boolean(filters.project)}
                      summary={filters.project || "all"}
                      highlight={true}>
            <FilterOption
              value=""
              current={filters.project}
              onClick={(v) => setFilters((f) => ({ ...f, project: v }))}
              label="All projects"
            />
            {projects.map((p) => (
              <FilterOption
                key={p}
                value={p}
                current={filters.project}
                onClick={(v) => setFilters((f) => ({ ...f, project: v }))}
                label={p}
              />
            ))}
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
            Argus run list; press Enter or click to open the run detail page.
          </caption>
          <TableHead />
          <tbody aria-busy={loading}>
            {rows.map((r) => {
              // Cells come from the inline fact mapping (12/12 full-cut: the
              // runRow identification model is CUT): Duration shows the
              // server's formatted duration_ms when the row carries it —
              // the em-dash + pointer otherwise (never a client-side
              // derivation).
              const m = runTableCells(r);
              // v0.0.4.1 T1 (Roy ruling) row typography: Run column title =
              // .clamp-2 (two lines, full value on title), run_id / chips =
              // .truncate-1 single line (full value on title + CopyButton).
              return (
                <tr
                  key={m.runId}
                  tabIndex={0}
                  className="runs-row"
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
                    {/* v0.0.13: project badge under the title (OPTIONAL) */}
                    {m.project && (
                      <div className="mt-1">
                        <span className="chip text-xs" style={{ backgroundColor: 'var(--color-accent-soft)' }}>
                          {m.project}
                        </span>
                      </div>
                    )}
                    <div className="mt-1.5 flex items-center gap-x-2 text-xs text-ink-soft min-w-0">
                      <span className="font-mono truncate-1" title={m.runId}>{m.runId}</span>
                    </div>
                  </td>
                  <td data-label="Status">
                    <div className="flex flex-col gap-1 items-start min-w-0">
                      <StatusChip status={m.status} />
                      <span className="text-xs text-ink-soft">Stages {m.progressText}</span>
                    </div>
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

  return explorer;
}
