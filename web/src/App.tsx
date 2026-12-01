// Tiny dependency-free hash router (task-6 pin: no react-router).
// Routes: #/ -> RunsList | #/run/:id -> RunDetail | #/datasources -> registry
// The SSE live client lives at App level: one connection per datasource
// switch; each frame bumps `liveTick`, which the views turn into a refetch
// (invalidate), never a fake row insert.

import { useEffect, useRef, useState } from "react";
import RunsList from "./views/RunsList";
import RunDetail from "./views/RunDetail";
import Datasources from "./views/Datasources";
import { connectLive, type LiveStatus } from "./live";
import { loadEntries, REGISTRY_EVENT } from "./registry";

export function parseRoute(hash: string): { view: string; param?: string } {
  const path = hash.replace(/^#/, "") || "/";
  if (path.startsWith("/run/")) return { view: "run", param: decodeURIComponent(path.slice("/run/".length)) };
  if (path === "/datasources") return { view: "datasources" };
  return { view: "runs" };
}

function LiveDot({ status }: { status: LiveStatus }) {
  // Task 5 cleanup: semantic hues (legacy accent/warn aliases removed) —
  // the dot is paired with a WORD label, so state is dual-coded (m2 rule).
  const [label, color] = status === "live"
    ? ["直播中", "bg-success"]
    : status === "connecting"
      ? ["連線中", "bg-warning"]
      : ["離線", "bg-neutral"];
  return (
    <span
      data-testid="live-indicator"
      title={`SSE ${status}`}
      className="inline-flex items-center gap-1.5 text-xs text-ink/70 px-2"
    >
      <span
        aria-hidden
        className={`w-2.5 h-2.5 rounded-full ${color} ${status === "live" ? "animate-pulse" : ""}`}
      />
      {label}
    </span>
  );
}

export default function App() {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));
  const [liveStatus, setLiveStatus] = useState<LiveStatus>("connecting");
  const [liveTick, setLiveTick] = useState(0);
  const tickRef = useRef(0);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const onHash = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // CT3 (blade-7 review w2): the live connection follows the ACTIVE
  // datasource endpoint. Registry lives in localStorage: cross-tab edits
  // ride the 'storage' event, same-tab edits ride REGISTRY_EVENT (fired by
  // saveEntries), and navigating back from #/datasources rides hashchange.
  // The effect deps on the endpoint STRING, so a change closes the old
  // EventSource cleanly (connectLive().close) before opening the new one.
  const [endpoint, setEndpoint] = useState<string | null>(
    () => loadEntries()[0]?.endpoint ?? null);

  useEffect(() => {
    const sync = () => setEndpoint(loadEntries()[0]?.endpoint ?? null);
    window.addEventListener("hashchange", sync);
    window.addEventListener("storage", sync);
    window.addEventListener(REGISTRY_EVENT, sync);
    return () => {
      window.removeEventListener("hashchange", sync);
      window.removeEventListener("storage", sync);
      window.removeEventListener(REGISTRY_EVENT, sync);
    };
  }, []);

  useEffect(() => {
    if (endpoint === null) {
      setLiveStatus("offline");
      return;
    }
    return connectLive(endpoint, {
      onStatus: setLiveStatus,
      onFrame: () => {
        // debounce bursts: one invalidate per frame window
        if (timerRef.current) return;
        timerRef.current = setTimeout(() => {
          timerRef.current = null;
          setLiveTick(++tickRef.current);
        }, 300);
      },
    }).close;
  }, [endpoint]);

  useEffect(() => () => {
    if (timerRef.current) clearTimeout(timerRef.current);
  }, []);

  return (
    <div className="min-h-screen">
      <header className="bg-panel border-b border-ink/10 px-4 py-3 flex items-center gap-3">
        <a href="#/" className="font-bold text-primary text-lg">Argus</a>
        <LiveDot status={liveStatus} />
        <nav className="ml-auto flex gap-2 text-sm">
          <a href="#/" className="px-3 py-2 rounded hover:bg-bg">Runs</a>
          <a href="#/datasources" className="px-3 py-2 rounded hover:bg-bg">資料源</a>
        </nav>
      </header>
      <main className="mx-auto max-w-3xl p-4">
        {route.view === "runs" && <RunsList invalidateSignal={liveTick} />}
        {route.view === "run" && <RunDetail key={route.param!} runId={route.param!} invalidateSignal={liveTick} />}
        {route.view === "datasources" && <Datasources />}
      </main>
    </div>
  );
}
