// v0.0.6.1 decision 2: the datasource quick-switcher — ONE component,
// mounted by both shell modes (sidebar under the brand, topnav at the bar
// right). Native <select>: keyboard-usable by construction, no href-hash
// jump (v0.0.6 lesson), no custom focus management to get wrong.
// Choosing an option = saveEntries(setActive(...)) — the REGISTRY_EVENT
// fired inside saveEntries re-syncs App's endpoint state (App.tsx:119),
// which threads the views' invalidation (endpointSync.ts).
// The current datasource is shown with name + status dot+word (design
// system: state is never color-only); words come from the SAME
// datasourceView table the Datasources page uses — single source.
import { useEffect, useState } from "react";
import type { DataSourceEntry } from "./api";
import { loadEntries, saveEntries, setActive, activeEntry, REGISTRY_EVENT } from "./registry";

export interface SwitcherStatus {
  dotClass: string;
  word: string;
}

// Dot hues mirror the shell's LiveDot vocabulary (bg-success / bg-neutral);
// offline rides the neutral dot + the 離線 word (dot+word dual-coded).
export function switcherStatus(status: DataSourceEntry["status"]): SwitcherStatus {
  return status === "online"
    ? { dotClass: "bg-success", word: "上線" }
    : status === "offline"
      ? { dotClass: "bg-neutral", word: "離線" }
      : { dotClass: "bg-neutral", word: "未測試" };
}

export default function DatasourceSwitcher() {
  const [entries, setEntries] = useState<DataSourceEntry[]>(() => loadEntries());

  useEffect(() => {
    const sync = () => setEntries(loadEntries());
    window.addEventListener(REGISTRY_EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(REGISTRY_EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  const current = activeEntry(entries);
  const s = switcherStatus(current?.status ?? "unknown");
  const value = current?.name ?? "";

  return (
    <div data-testid="datasource-switcher" className="flex min-w-0 flex-col gap-1 px-2 py-1">
      <span className="sidebar-muted inline-flex min-w-0 items-center gap-1.5 text-xs">
        <span aria-hidden className={`w-2.5 h-2.5 shrink-0 rounded-full ${s.dotClass}`} />
        <span className="truncate-1" title={current ? `${current.name}（${s.word}）` : "無資料源"}>
          {current ? current.name : "無資料源"} · {s.word}
        </span>
      </span>
      <label className="sr-only" htmlFor="datasource-switcher-select">快速切換資料源</label>
      <select
        id="datasource-switcher-select"
        className="sidebar-item min-h-[40px] w-full min-w-0 rounded-md px-2 py-1 text-sm"
        style={{
          backgroundColor: "var(--color-sidebar-surface)",
          color: "var(--color-sidebar-text)",
          border: "var(--border-1) solid var(--color-sidebar-surface)",
        }}
        value={value}
        onChange={(ev) => saveEntries(setActive(loadEntries(), ev.target.value))}
      >
        {!current && <option value="">（無資料源）</option>}
        {entries.map((e, i) => (
          // the active row is index 0 by contract — mark it in the list too
          <option key={e.name} value={e.name}>
            {i === 0 ? `${e.name}（目前）` : e.name}
          </option>
        ))}
      </select>
    </div>
  );
}
