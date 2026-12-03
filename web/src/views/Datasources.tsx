// Datasource Registry page (v0.0.3.1 Task 5): add/remove/ping entries and
// render each through the PURE datasourceView model (plan Step 1) — every
// status is dot + text dual-coded, missing values say so honestly, and
// non-http registry entries stay VISIBLE (audit E: the registry already
// pins them offline with a reason; this page consumes that, never re-parses
// storage). dataset ids ride the entry cached by the last successful ping.
// v0.0.3.2 T5: restyle onto the token utilities (.card/.chip/.band-muted,
// shared Button/Input/Badge — full default/hover/focus/active/disabled
// states), and make the FOUR connection states explicit per entry:
// 已註冊（registry 存在，事實）/ 已檢查（有無測過 + last_checked 時間）/
// 連線結果（statusLabel 上線|離線|未測試，dot+text）/ 已收資料（成功 ping
// 快取的 dataset ids，缺→誠實 Not available 語句）。texts come from
// datasourceView verbatim; the only derived bit is the datasets chip dot
// tone (ids present & non-empty -> success, else neutral), mirroring the
// model's own branch — never a new claim.
import { useEffect, useState } from "react";
import { loadEntries, saveEntries, addEntry, removeEntry, pingAndMark, setActive, activeEntry, REGISTRY_EVENT } from "../registry";
import { datasourceView, ISOLATION_NOTE } from "../datasourceView";
import type { DataSourceEntry } from "../api";
import { Badge, Button, Input, fmtTime } from "./shared";

export default function Datasources() {
  const [entries, setEntries] = useState<DataSourceEntry[]>(() => loadEntries());
  const [name, setName] = useState("");
  const [endpoint, setEndpoint] = useState("");
  const [busy, setBusy] = useState<string | null>(null);

  const update = (next: DataSourceEntry[]) => { setEntries(next); saveEntries(next); };

  // v0.0.6.1: the shell quick-switcher changes the registry from OUTSIDE
  // this page's own handlers — ride the same events App syncs on so the
  // 「目前」 mark can never point at a stale row.
  useEffect(() => {
    const sync = () => setEntries(loadEntries());
    window.addEventListener(REGISTRY_EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(REGISTRY_EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  // decision 1/4: the ACTIVE datasource is entries[0] (App.tsx contract).
  const currentName = activeEntry(entries)?.name;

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
    <div className="flex flex-col gap-4 min-w-0">
      <h1 className="text-lg font-bold text-ink">資料源註冊表</h1>
      <p className="text-sm text-ink-soft">存在瀏覽器 localStorage（<code className="font-mono">argus.datasources</code>）——儀表板本地狀態。</p>
      <p className="text-sm text-ink card band-muted px-3 py-2">{ISOLATION_NOTE}</p>
      <ul className="flex flex-col gap-2">
        {entries.map((e) => {
          const v = datasourceView(e);
          const hasDatasets = Array.isArray(e.dataset_ids) && e.dataset_ids.length > 0;
          return (
            <li key={v.name} className="card p-3 flex flex-col gap-2 min-w-0">
              <div className="flex flex-wrap items-center gap-2 min-w-0">
                <span className="font-semibold text-ink truncate-1" title={v.name}>{v.name}</span>
                {/* non-http kind badge keeps audit-E entries observable */}
                {v.kindLabel && (
                  <span className="chip font-mono" title="connection_type（來源未提供進一步語義）">
                    <span className="truncate-1" title={v.kindLabel}>{v.kindLabel}</span>
                  </span>
                )}
                {/* endpoint = identifier: one line + ellipsis, full URL on title (T1) */}
                <span className="text-xs text-ink-soft font-mono truncate-1" title={v.endpointLabel}>{v.endpointLabel}</span>
                <span className="ml-auto flex gap-1">
                  <Button variant="secondary" onClick={() => void onPing(v.name)} disabled={busy === v.name}>
                    {busy === v.name ? "測試中…" : "測試連線"}
                  </Button>
                  {/* v0.0.6.1 quick switch from the page itself: the active
                      row says 目前 and its button is disabled (no churn). */}
                  <Button variant="secondary"
                    onClick={() => update(setActive(entries, v.name))}
                    disabled={v.name === currentName}
                    aria-label={`設為目前：${v.name}`}>
                    {v.name === currentName ? "目前" : "設為目前"}
                  </Button>
                  <Button variant="destructive"
                    onClick={() => update(removeEntry(entries, v.name))}
                    aria-label={`移除 ${v.name}`}>移除</Button>
                </span>
              </div>
              {/* the FOUR states, each dot+text (never color-only) */}
              <div className="flex flex-wrap gap-1.5">
                <Badge tone="success" title="此資料源存在於 localStorage 註冊表">已註冊</Badge>
                {v.lastChecked ? (
                  <Badge tone="neutral" title="registry last_checked">已檢查 {fmtTime(v.lastChecked)}</Badge>
                ) : (
                  <Badge tone="neutral" title="尚未執行任何測試連線">尚未檢查</Badge>
                )}
                <Badge tone={v.statusTone} title={`connection status: ${e.status}`}>{v.statusLabel}</Badge>
                <Badge tone={hasDatasets ? "success" : "neutral"}
                  title="本 instance datasets——由上次成功 ping 快取">
                  <span className="truncate-1" title={`已收資料：${v.datasetsText}`}>已收資料：{v.datasetsText}</span>
                </Badge>
              </div>
              <p className="text-xs text-ink-soft">最近接收時間：{v.lastReceivedText}</p>
              {v.lastError && (
                /* content-wrap: error messages are CONTENT (multi-line ok),
                   never identifiers — break rules stay (v0.0.4.1 T1 rule). */
                <p className="text-xs text-error break-all">連線失敗：{v.lastError}</p>
              )}
            </li>
          );
        })}
      </ul>
      <div className="card p-3 flex flex-col gap-2 min-w-0">
        <p className="font-semibold text-sm text-ink">新增資料源</p>
        <Input className="w-full min-w-0" placeholder="名稱" value={name} onChange={(ev) => setName(ev.target.value)} />
        {/* F2 (final review 3f): the old long placeholder measured 359.9px vs
            a 336px input at the 420px viewport -> visibly clipped. Keep the
            visible hint to the short form; the full example + 留空 semantics
            live on title (hover) and aria-label (AT). */}
        <Input className="w-full min-w-0" placeholder="https://…"
          title="endpoint（留空=同來源；例：http://localhost:8230）"
          aria-label="endpoint（留空=同來源；例：http://localhost:8230）"
          value={endpoint} onChange={(ev) => setEndpoint(ev.target.value)} />
        <Button variant="primary" className="self-start" onClick={onAdd} disabled={!name.trim()}>
          新增
        </Button>
      </div>
    </div>
  );
}
