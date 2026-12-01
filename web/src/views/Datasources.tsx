// Datasource Registry page (v0.0.3.1 Task 5): add/remove/ping entries and
// render each through the PURE datasourceView model (plan Step 1) — every
// status is dot + text dual-coded, missing values say so honestly, and
// non-http registry entries stay VISIBLE (audit E: the registry already
// pins them offline with a reason; this page consumes that, never re-parses
// storage). dataset ids ride the entry cached by the last successful ping.

import { useState } from "react";
import { loadEntries, saveEntries, addEntry, removeEntry, pingAndMark } from "../registry";
import { datasourceView, ISOLATION_NOTE } from "../datasourceView";
import type { DataSourceEntry } from "../api";
import { fmtTime } from "./shared";

// dot hue ONLY (m2 contrast rule); the word lives in v.statusLabel.
const TONE_DOT: Record<"success" | "error" | "neutral", string> = {
  success: "bg-success",
  error: "bg-error",
  neutral: "bg-neutral",
};

export default function Datasources() {
  const [entries, setEntries] = useState<DataSourceEntry[]>(() => loadEntries());
  const [name, setName] = useState("");
  const [endpoint, setEndpoint] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  const touch = "min-h-[40px] px-3 rounded-md border border-line bg-panel text-sm text-ink placeholder:text-ink-soft";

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

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-lg font-bold text-ink">資料源註冊表</h1>
      <p className="text-sm text-ink-soft">存在瀏覽器 localStorage（<code className="font-mono">argus.datasources</code>）——儀表板本地狀態。</p>
      <p className="text-sm text-ink-soft bg-panel-alt border border-line rounded-md px-3 py-2">{ISOLATION_NOTE}</p>
      <ul className="flex flex-col gap-2">
        {entries.map((e) => {
          const v = datasourceView(e);
          return (
            <li key={v.name} className="bg-panel rounded-md p-3 border border-line">
              <div className="flex flex-wrap items-center gap-2">
                <span aria-hidden className={`w-3 h-3 rounded-full ${TONE_DOT[v.statusTone]}`} />
                <span className="font-semibold text-ink">{v.name}</span>
                {/* non-http kind badge keeps audit-E entries observable */}
                {v.kindLabel && (
                  <span className="inline-flex items-center rounded border border-line bg-panel-alt px-1.5 py-0.5 text-xs font-mono text-ink"
                    title="connection_type（來源未提供進一步語義）">
                    {v.kindLabel}
                  </span>
                )}
                <span className="text-xs text-ink-soft font-mono break-all">{v.endpointLabel}</span>
                <span className="text-xs text-ink">{v.statusLabel}</span>
                <span className="ml-auto flex gap-1">
                  <button onClick={() => void onPing(v.name)} disabled={busy === v.name}
                    className={`${touch} font-semibold`}>
                    {busy === v.name ? "測試中…" : "測試連線"}
                  </button>
                  <button onClick={() => update(removeEntry(entries, v.name))}
                    className={`${touch} text-error`} aria-label={`移除 ${v.name}`}>移除</button>
                </span>
              </div>
              <p className="text-xs text-ink-soft mt-2">本 instance datasets: {v.datasetsText}</p>
              <p className="text-xs text-ink-soft mt-1">最近接收時間：{v.lastReceivedText}</p>
              {v.lastError && (
                <p className="text-xs text-error mt-1 break-all">連線失敗：{v.lastError}</p>
              )}
              <p className="text-xs text-ink-soft mt-1">
                上次檢查：{v.lastChecked ? fmtTime(v.lastChecked) : "尚未檢查過（點「測試連線」）"}
              </p>
            </li>
          );
        })}
      </ul>
      <div className="bg-panel rounded-md p-3 border border-line flex flex-col gap-2">
        <p className="font-semibold text-sm text-ink">新增資料源</p>
        <input className={touch} placeholder="名稱" value={name} onChange={(ev) => setName(ev.target.value)} />
        {/* F2 (final review 3f): the old long placeholder measured 359.9px vs
            a 336px input at the 420px viewport -> visibly clipped. Keep the
            visible hint to the short 「https://…」 form; the full example +
            留空 semantics live on title (hover) and aria-label (AT). */}
        <input className={touch} placeholder="https://…"
          title="endpoint（留空=同來源；例：http://localhost:8230）"
          aria-label="endpoint（留空=同來源；例：http://localhost:8230）"
          value={endpoint} onChange={(ev) => setEndpoint(ev.target.value)} />
        <button onClick={onAdd} disabled={!name.trim()}
          className="self-start min-h-[40px] px-4 py-2 rounded-md bg-primary text-panel font-semibold hover:bg-primary-hover disabled:opacity-40">
          新增
        </button>
      </div>
    </div>
  );
}
