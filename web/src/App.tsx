// Tiny dependency-free hash router (task-6 pin: no react-router).
// Routes: #/ -> RunsList | #/run/:id -> RunDetail | #/datasources -> registry

import { useEffect, useState } from "react";
import RunsList from "./views/RunsList";
import RunDetail from "./views/RunDetail";
import Datasources from "./views/Datasources";

export function parseRoute(hash: string): { view: string; param?: string } {
  const path = hash.replace(/^#/, "") || "/";
  if (path.startsWith("/run/")) return { view: "run", param: decodeURIComponent(path.slice("/run/".length)) };
  if (path === "/datasources") return { view: "datasources" };
  return { view: "runs" };
}

export default function App() {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));

  useEffect(() => {
    const onHash = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  return (
    <div className="min-h-screen">
      <header className="bg-panel border-b border-ink/10 px-4 py-3 flex items-center gap-3">
        <a href="#/" className="font-bold text-accent text-lg">Argus</a>
        <nav className="ml-auto flex gap-2 text-sm">
          <a href="#/" className="px-3 py-2 rounded hover:bg-bg">Runs</a>
          <a href="#/datasources" className="px-3 py-2 rounded hover:bg-bg">資料源</a>
        </nav>
      </header>
      <main className="mx-auto max-w-3xl p-4">
        {route.view === "runs" && <RunsList />}
        {route.view === "run" && <RunDetail runId={route.param!} />}
        {route.view === "datasources" && <Datasources />}
      </main>
    </div>
  );
}
