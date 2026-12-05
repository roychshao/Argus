// v0.0.8 R3 — the Dashboard ROUTE (#/). Design §6 (binding anchor:
// docs/evidence/v008-redesign/mock-dashboard.html): the four-zone
// observability page is a page of its own and renders at 100% content
// width — no runs table, no master-detail column. The runs list moved to
// the standalone Runs Explorer (#/runs) in the same blade (review V4).
//
// The view is deliberately thin: every zone, number and honesty face
// lives in the pinned StatsCards models (views/StatsCards.tsx — unchanged
// semantics, zero-loss). This file owns only (a) the /stats fetch cadence
// and (b) the anchor pagehead.
//
// /stats client contract (openapi staleness rule, unchanged since v0.0.4
// T4): the endpoint is not event-driven — refetch on mount, on the
// datasource switch and on the SSE invalidation tick, never more often.
import { useCallback, useEffect, useState } from "react";
import { getStats, type StatsResponse } from "../api";
import { useDatasourceEntries } from "../endpointSync";
import StatsCards from "./StatsCards";
import { NO_DATASOURCE_TEXT } from "./shared";

/** The pagehead sub-line: the observation window the numbers cover.
 *  Both halves must be present or the line says NOTHING (an absent
 *  window is never rendered as a guess — honesty law, model-pure). */
export function dashboardWindowNote(since?: string | null, until?: string | null): string | null {
  if (!since || !until) return null;
  return `Window ${since.slice(0, 10)} → ${until.slice(0, 10)}`;
}

export default function Dashboard({ invalidateSignal, datasourceEndpoint }:
{ invalidateSignal?: number; datasourceEndpoint?: string }) {
  // The active datasource is the registry head (entry 0) — the same
  // endpoint App syncs; endpointSync invalidates the snapshot on switch.
  const datasources = useDatasourceEntries(datasourceEndpoint);
  const ds = datasources[0];
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  // V4b state audit: the fetch cadence carries an explicit loading flag —
  // the pre-flight face is STATED ("Loading…"), never the Not-available
  // face by accident of an empty initial state.
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    if (!ds) return;
    setLoading(true);
    try {
      setStats(await getStats(ds));
      setError(null);
    } catch (e) {
      setStats(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [ds]);

  useEffect(() => {
    void load();
  }, [load, invalidateSignal]);

  if (!ds) {
    // no datasource at all is an ABSENCE, stated — never a silent
    // all-Not-available dashboard (V4b state audit).
    return (
      <div className="flex flex-col gap-4 min-w-0" data-testid="dashboard-view">
        <div className="ds-pagehead"><h1>Observability</h1></div>
        <p className="card p-6 text-center text-ink-soft" data-testid="no-datasource">
          {NO_DATASOURCE_TEXT}
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4 min-w-0" data-testid="dashboard-view">
      <div className="ds-pagehead">
        <h1>Observability</h1>
        {dashboardWindowNote(stats?.window?.since, stats?.window?.until) && !error && (
          <span className="ds-sub">{dashboardWindowNote(stats?.window?.since, stats?.window?.until)}</span>
        )}
      </div>
      <StatsCards data={stats} error={error} loading={loading} onRetry={() => void load()} />
    </div>
  );
}
