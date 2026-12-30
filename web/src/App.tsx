// Tiny dependency-free hash router (no react-router).
// Routes (anchors mock-dashboard/mock-runs):
//   #/             -> Dashboard (full-width four zones, NO runs table)
//   #/runs         -> Runs Explorer (table primary + master-detail >=1280)
//   #/run/:id      -> RunDetail deep link — scheme UNCHANGED (ArtifactLane
//                     pins runRouteLink; e2e rebuilds ride it)
//   #/datasources  -> registry
// The root "#/" showed the list first; the shell splits the IA, so the
// root becomes the Dashboard and the list lives at #/runs — no fragment
// migration is needed (no shipped artifact deep-links the old root list;
// the only in-app list pointer, RunDetail's back link, moved to #/runs).
// The SSE live client lives at App level: one connection per datasource
// switch; each frame bumps `liveTick`, which the views turn into a refetch
// (invalidate), never a fake row insert.
//
// The shell: a dark 240px SIDEBAR band at
// >=1024px (logo + version, Runs/Datasources nav with the accent active state,
// the SSE status dot+word at the band foot); below 1024px it collapses
// to a single top nav ROW with an aria-expanded disclosure — no drawer, no
// lost actions (the 768-1023 flip rides shellMode).
// Content is fluid (no max-w cap) so RunsList can do its own
// >=1280px master-detail split; route pages below that are unchanged.

import { useEffect, useRef, useState } from "react";
import RunsList from "./views/RunsList";
import Dashboard from "./views/Dashboard";
import RunDetail from "./views/RunDetail";
import Artifacts from "./views/Artifacts";
import Datasources from "./views/Datasources";
import ThemeSettings from "./views/ThemeSettings";
import { connectLive, type LiveStatus } from "./live";
import { needsResync } from "./eventsFeed";
import { loadEntries, REGISTRY_EVENT } from "./registry";
import DatasourceSwitcher from "./DatasourceSwitcher";
import { getInstanceInfo, type DataSourceEntry } from "./api";
import { useViewportWidth } from "./views/shared";

export function parseRoute(hash: string): { view: string; param?: string; param2?: string } {
  const path = hash.replace(/^#/, "") || "/";
  if (path.startsWith("/run/")) {
    const rest = path.slice("/run/".length);
    // the worker artifacts route
    // (:id/worker/:wid/artifacts) — checked FIRST, because its path also
    // starts with /run/. Both ids decode (the standing scheme).
    const wm = rest.match(/^([^/]+)\/worker\/([^/]+)\/artifacts$/);
    if (wm) {
      return {
        view: "workerArtifacts",
        param: decodeURIComponent(wm[1]),
        param2: decodeURIComponent(wm[2]),
      };
    }
    // the run-level artifacts route (:id/artifacts) — before the generic
    // run route. An empty id falls through (never a runArtifacts of "").
    if (rest.endsWith("/artifacts")) {
      const id = rest.slice(0, -"/artifacts".length);
      if (id !== "") {
        return { view: "runArtifacts", param: decodeURIComponent(id) };
      }
    }
    return { view: "run", param: decodeURIComponent(rest) };
  }
  if (path === "/runs") return { view: "runs" };
  if (path === "/datasources") return { view: "datasources" };
  if (path === "/themes") return { view: "themes" };
  return { view: "dashboard" };
}

// --- shell topology pure maps (App.test.ts pins the boundaries) -----------
/** >=1024px keeps the dark sidebar band (240px, full document height).
 *  768-1023px is the collapsed single-row top nav — at 768px the
 *  240px rail left a 496px content column (< the 640px floor the runs table
 *  needs); narrowing the rail cannot reach 640 in this band, so the band
 *  flips to topnav (content = viewport - 32px padding = 736px @768). */
export function shellMode(width: number): "sidebar" | "topnav" {
  return width >= 1024 ? "sidebar" : "topnav";
}
/** The disclosure control exists only in topnav mode (aria-expanded). */
export function shellCollapseButton(width: number): boolean {
  return shellMode(width) === "topnav";
}
/** Fixed sidebar column width (240px). */
export const SIDEBAR_WIDTH_PX = 240;

// The build serves web/dist from the SAME origin as the API (app.py
// web_dist), so this synthetic entry only ever reads the real instance
// version for the sidebar brand line. Registry/localStorage untouched.
const SAME_ORIGIN: DataSourceEntry = {
  name: "Local", endpoint: "", connection_type: "http",
  auth: null, status: "unknown", last_checked: null,
};

function LiveDot({ status }: { status: LiveStatus }) {
  // Semantic hues (legacy accent/warn aliases removed) —
  // the dot is paired with a WORD label, so state is dual-coded.
  // The connecting dot rides the RUNNING hue (.dot-running,
  // contrast ring per the design system), not the anomaly-warning slot. Text
  // inherits from the dark shell (.sidebar-shell) — 13.4:1, never ink.
  const [label, dot] = status === "live"
    ? ["Live", "bg-success"]
    : status === "connecting"
      ? ["Connecting", "dot-running"]
      : ["Offline", "bg-neutral"];
  return (
    <span
      data-testid="live-indicator"
      title={`SSE ${status}`}
      className="inline-flex items-center gap-1.5 text-xs px-2"
    >
      <span
        aria-hidden
        className={`w-2.5 h-2.5 rounded-full ${dot} ${status === "live" ? "animate-pulse" : ""}`}
      />
      {label}
    </span>
  );
}

const IconHome = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
    <path d="M2,8 L8,2 L14,8 M4,7 V13 H12 V7" />
  </svg>
);
const IconList = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden>
    <path d="M3,5 H13 M3,8 H13 M3,11 H13" />
  </svg>
);
const IconDatabase = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden>
    <ellipse cx="8" cy="4" rx="5" ry="2" />
    <path d="M3,4 V12 C3,13.1 5.2,14 8,14 C10.8,14 13,13.1 13,12 V4" />
  </svg>
);
const IconDroplet = () => (
  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" aria-hidden>
    <path d="M8,2 C8,2 3.5,6.5 3.5,9.5 A4.5,4.5 0 0 0 12.5,9.5 C12.5,6.5 8,2 8,2 Z" />
  </svg>
);

function navIcon(href: string) {
  if (href === "#/") return <IconHome />;
  if (href === "#/runs") return <IconList />;
  if (href === "#/datasources") return <IconDatabase />;
  return <IconDroplet />;
}

function NavLink({ href, active, children }: { href: string; active: boolean; children: string }) {
  // keyboard-navigable by construction: plain anchors, focus ring is global
  // (theme.css :focus-visible). Active = accent dot + weight (design-system).
  return (
    <a
      href={href}
      className={`sidebar-item min-h-[40px] px-3 py-2 text-sm inline-flex items-center gap-2${active ? " sidebar-item-active" : ""}`}
      {...(active ? { "aria-current": "page" as const } : {})}
    >
      {active && (
        <svg width="6" height="6" viewBox="0 0 6 6" aria-hidden>
          <circle cx="3" cy="3" r="3" fill="var(--color-running)" />
        </svg>
      )}
      {navIcon(href)}
      {children}
    </a>
  );
}

export default function App() {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));
  const [liveStatus, setLiveStatus] = useState<LiveStatus>("connecting");
  const [liveTick, setLiveTick] = useState(0);
  const tickRef = useRef(0);
  // Resync: track the previous live status to detect the transition back to
  // "live" (a fresh EventSource after a fatal close carries no Last-Event-ID, so
  // the offline gap must be re-fetched — see the onStatus handler in connectLive).
  const prevLiveStatus = useRef<LiveStatus>("connecting");
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const onHash = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  // the live connection follows the ACTIVE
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
      onStatus: (s) => {
        // Resync: a fresh EventSource after a fatal close carries no
        // Last-Event-ID (browsers only resend it on *automatic* reconnects), so
        // events missed while the stream was down never streamed. The old
        // global-refetch self-healed them; the append-only events feed does not.
        // On the transition back to live, bump the tick -> RunDetail refetches
        // the run faces + appends the missed events via after=cursor.
        if (needsResync(prevLiveStatus.current, s)) setLiveTick(++tickRef.current);
        prevLiveStatus.current = s;
        setLiveStatus(s);
      },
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

  // Shell-only state: viewport mode + collapsed-nav disclosure + the
  // real instance version for the sidebar brand line (hidden until known —
  // never a guessed constant).
  const width = useViewportWidth();
  const mode = shellMode(width);
  const [navOpen, setNavOpen] = useState(false);
  const [version, setVersion] = useState<string | null>(null);

  useEffect(() => {
    let dead = false;
    getInstanceInfo(SAME_ORIGIN)
      .then((info) => { if (!dead) setVersion(info.version); })
      .catch(() => { /* honest absence: no version line, no fake string */ });
    return () => { dead = true; };
  }, []);

  const brand = (
    <a href="#/" className="sidebar-item px-2 py-1 font-bold inline-flex items-center gap-2"
       style={{ fontSize: "var(--text-brand)",
                 fontFamily: "Georgia, 'Times New Roman', serif" }}>
      <svg width="22" height="22" viewBox="0 0 28 28" fill="none" aria-hidden>
        <circle cx="14" cy="14" r="12" stroke="currentColor" strokeWidth="2" />
        <path d="M6,14 Q14,6.5 22,14 Q14,21.5 6,14 Z" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
        <circle cx="14" cy="14" r="3.2" fill="var(--color-accent)" />
      </svg>
      Argus
    </a>
  );
  const brandVersion = version && (
    <p className="sidebar-muted text-xs px-2 mt-1" style={{ fontFamily: "var(--font-mono)" }}>
      v{version}
    </p>
  );
  const navLinks = (
    <>
      <NavLink href="#/" active={route.view === "dashboard"}>Dashboard</NavLink>
      <NavLink href="#/runs" active={route.view === "runs" || route.view === "run" || route.view === "runArtifacts" || route.view === "workerArtifacts"}>Runs</NavLink>
      <NavLink href="#/datasources" active={route.view === "datasources"}>Datasources</NavLink>
      <NavLink href="#/themes" active={route.view === "themes"}>Themes</NavLink>
    </>
  );
  // The views ALSO get the active endpoint string. Any change
  // (quick-switcher or "Set current") flows through the REGISTRY_EVENT sync
  // above into this prop, and endpointSync.ts invalidates their data.
  const datasourceEndpoint = endpoint ?? undefined;
  const view = (
    <>
      {route.view === "dashboard" && <Dashboard invalidateSignal={liveTick} datasourceEndpoint={datasourceEndpoint} />}
      {route.view === "runs" && <RunsList invalidateSignal={liveTick} datasourceEndpoint={datasourceEndpoint} />}
      {route.view === "run" && <RunDetail key={route.param!} runId={route.param!} invalidateSignal={liveTick} datasourceEndpoint={datasourceEndpoint} />}
      {route.view === "workerArtifacts" && <Artifacts key={`wa-${route.param}-${route.param2}`} runId={route.param!} workerId={route.param2} invalidateSignal={liveTick} datasourceEndpoint={datasourceEndpoint} />}
      {route.view === "runArtifacts" && <Artifacts key={`ra-${route.param}`} runId={route.param!} invalidateSignal={liveTick} datasourceEndpoint={datasourceEndpoint} />}
      {route.view === "datasources" && <Datasources />}
      {route.view === "themes" && <ThemeSettings />}
    </>
  );

  if (mode === "sidebar") {
    // Owner visual fix: the band is a NORMAL-FLOW flex column so it
    // stretches to the FULL DOCUMENT height (a `fixed` aside was pinned to
    // viewport height and left a cream gap under it on tall pages). The
    // brand+nav block is `sticky top-0` so navigation stays reachable at
    // every scroll position; the live indicator sits at the band FOOT
    // (mt-auto) — on long pages that is the document bottom, the accepted
    // trade-off of a continuous band (see task-5 report).
    return (
      <div className="flex min-h-screen">
        <aside
          className="sidebar-shell flex flex-col py-3"
          style={{ flex: `0 0 ${SIDEBAR_WIDTH_PX}px`, width: SIDEBAR_WIDTH_PX,
                   zIndex: "var(--z-sidebar)" }}
        >
          <div className="sticky top-0">
            <div className="px-2">
              {brand}
              {brandVersion}
            </div>
            {/* quick-switch: persistent, directly under the brand */}
            <div className="mt-2"><DatasourceSwitcher /></div>
            <nav aria-label="Main navigation" className="mt-4 flex flex-col gap-1 px-2">
              {navLinks}
            </nav>
          </div>
          <div className="mt-auto px-1 pt-3"
               style={{ borderTop: "var(--border-1) solid var(--color-sidebar-surface)" }}>
            <LiveDot status={liveStatus} />
          </div>
        </aside>
        <main className="min-w-0 flex-1 p-4">
          {view}
        </main>
      </div>
    );
  }

  // <1024px: single-row dark top nav. Disclosure never hides a
  // function: brand, SSE status and the toggle stay on the bar; links drop
  // to a second row only when opened (no drawer mechanism).
  return (
    <div className="min-h-screen">
      <header
        className="sidebar-shell sticky top-0 flex flex-wrap items-center gap-1 px-2 py-2"
        style={{ zIndex: "var(--z-sidebar)" }}
      >
        {brand}
        {brandVersion}
        <LiveDot status={liveStatus} />
        {/* quick-switch: same component, bar-right in topnav mode */}
        <div className="ml-auto min-w-0 max-w-[55%]"><DatasourceSwitcher /></div>
        <button
          type="button"
          className="sidebar-item min-h-[40px] px-3 py-2 text-sm"
          aria-expanded={navOpen}
          aria-controls="global-nav"
          onClick={() => setNavOpen((v) => !v)}
        >
          {navOpen ? "Collapse ▲" : "Menu ☰"}
        </button>
        <nav
          id="global-nav"
          aria-label="Main navigation"
          className={navOpen ? "order-last flex w-full flex-col gap-1 px-1 pt-2" : "hidden"}
        >
          {navLinks}
        </nav>
      </header>
      <main className="p-4">{view}</main>
    </div>
  );
}
