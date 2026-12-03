// v0.0.6.1 decision 3: endpoint-change invalidation, shared by every view
// that fetches THROUGH a datasource entry. The registry lives in
// localStorage; App keeps the ACTIVE endpoint in state (App.tsx syncs
// loadEntries()[0]?.endpoint on hashchange/storage/REGISTRY_EVENT). Views
// receive it as the `datasourceEndpoint` prop: while the string is stable
// they keep their mount-time snapshot (zero churn, same as before v0.0.6.1);
// the moment it CHANGES (shell quick-switch or 「設為目前」), the next
// render's fetches must run against the FRESH registry. Refetch chains ride
// the entry-object identity (fetchPage/load callbacks), so exactly ONE
// reload happens per switch — never a fetch against the dead endpoint,
// never a mount-time double fetch.
import { useEffect, useRef, useState } from "react";
import { loadEntries } from "./registry";
import type { DataSourceEntry } from "./api";

export function useDatasourceEntries(datasourceEndpoint?: string): DataSourceEntry[] {
  const [entries, setEntries] = useState<DataSourceEntry[]>(() => loadEntries());
  const prevEndpoint = useRef(datasourceEndpoint);
  useEffect(() => {
    // The ref guard is the whole design: an unchanged endpoint (mount, and
    // every unrelated re-render) must NOT touch state. Drop
    // `datasourceEndpoint` from the deps below and a switch stops
    // invalidating the views (pinned by datasourceSwitch.test.ts).
    if (prevEndpoint.current === datasourceEndpoint) return;
    prevEndpoint.current = datasourceEndpoint;
    setEntries(loadEntries());
  }, [datasourceEndpoint]);
  return entries;
}
