// Datasource Registry UI: add/remove entries + honest ping state.

import { useState } from "react";
import { loadEntries, saveEntries, addEntry, removeEntry, pingAndMark } from "../registry";
import type { DataSourceEntry } from "../api";

export default function Datasources() {
  const [entries, setEntries] = useState<DataSourceEntry[]>(() => loadEntries());
  const [name, setName] = useState("");
  const [endpoint, setEndpoint] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  const touch = "min-h-[40px] px-3 rounded border border-ink/20 bg-panel text-sm";

  const update = (next: DataSourceEntry[]) => { setEntries(next); saveEntries(next); };

  const onAdd = () => {
    if (!name.trim()) return;
    update(addEntry(entries, {
      name: name.trim(),
      endpoint: endpoint.trim().replace(/\/+$/, ""),
      connection_type: "http",
      auth: null,
      status: "unknown",
      last_checked: null,
    }));
    setName(""); setEndpoint("");
  };

  const onPing = async (n: string) => {
    setBusy(n);
    try {
      const { entries: next } = await pingAndMark(entries, n);
      setEntries(next);
    } finally {
      setBusy(null);
    }
  };

  const dot = (s: DataSourceEntry["status"]) =>
    s === "online" ? "bg-accent" : s === "offline" ? "bg-alert" : "bg-ink/30";

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-lg font-bold">資料源註冊表</h1>
      <p className="text-sm text-ink/60">存在瀏覽器 localStorage（<code className="font-mono">argus.datasources</code>）——儀表板本地狀態。</p>
      <ul className="flex flex-col gap-2">
        {entries.map((e) => (
          <li key={e.name} className="bg-panel rounded-lg p-3 border border-ink/10">
            <div className="flex flex-wrap items-center gap-2">
              <span className={`w-3 h-3 rounded-full ${dot(e.status)}`} aria-hidden />
              <span className="font-semibold">{e.name}</span>
              <span className="text-xs text-ink/60 font-mono break-all">{e.endpoint || "（同來源）"}</span>
              <span className="ml-auto flex gap-1">
                <button onClick={() => void onPing(e.name)} disabled={busy === e.name}
                  className={`${touch} font-semibold`}>
                  {busy === e.name ? "測試中…" : "測試連線"}
                </button>
                <button onClick={() => update(removeEntry(entries, e.name))}
                  className={`${touch} text-alert`} aria-label={`移除 ${e.name}`}>移除</button>
              </span>
            </div>
            {e.status === "offline" && e.last_error && (
              <p className="text-xs text-alert mt-2 break-all">連線失敗：{e.last_error}</p>
            )}
            {e.last_checked && (
              <p className="text-xs text-ink/50 mt-1">上次檢查：{new Date(e.last_checked).toLocaleString()}</p>
            )}
          </li>
        ))}
      </ul>
      <div className="bg-panel rounded-lg p-3 border border-ink/10 flex flex-col gap-2">
        <p className="font-semibold text-sm">新增資料源</p>
        <input className={touch} placeholder="名稱" value={name} onChange={(ev) => setName(ev.target.value)} />
        <input className={touch} placeholder="endpoint（留空=同來源；例：http://localhost:8230）"
          value={endpoint} onChange={(ev) => setEndpoint(ev.target.value)} />
        <button onClick={onAdd} disabled={!name.trim()}
          className="self-start min-h-[40px] px-4 py-2 rounded bg-accent text-panel font-semibold disabled:opacity-40">
          新增
        </button>
      </div>
    </div>
  );
}
