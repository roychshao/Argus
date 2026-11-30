// InterpretationPanel — the read face of the revision chain on a run detail.
//   current: latest record (null + empty history -> honest '尚未辨識';
//     a FAILED fetch -> '解讀記錄載入失敗' + retry — CT2, never conflated)
//   evidence: each row drill-downable — fingerprint refs locate the canonical
//     event via paged /events (cap MAX_EVIDENCE_PAGES, truncated shown '...more
//     pages'), declared refs render as a static provenance line.
//   history: records asc, rendered oldest -> newest with supersedes arrows.

import { useState } from "react";
import {
  listRunEvents,
  type DataSourceEntry, type Evidence, type InterpretationRecord,
  type InterpretationResponse, type CanonicalEvent,
} from "../api";
import {
  findEventByFingerprint, isDeclaredRef, shortId, MAX_EVIDENCE_PAGES,
} from "../evidence";
import { MethodologyBadge, NoDevActivityChip, fmtTime } from "./shared";

function EvidenceDrill({ ds, runId, ev }:
  { ds: DataSourceEntry; runId: string; ev: Evidence }) {
  const [open, setOpen] = useState(false);
  const [state, setState] = useState<
    { phase: "idle" } | { phase: "loading" } |
    { phase: "found"; event: CanonicalEvent; pages: number } |
    { phase: "missing"; pages: number; truncated: boolean } |
    { phase: "error"; message: string }
  >({ phase: "idle" });

  const declared = isDeclaredRef(ev);

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (!next || declared || state.phase === "found" || state.phase === "loading") return;
    setState({ phase: "loading" });
    try {
      const r = await findEventByFingerprint(
        (afterSeq, limit) => listRunEvents(ds, runId, afterSeq, limit),
        ev.ref,
      );
      setState(r.event
        ? { phase: "found", event: r.event, pages: r.pagesScanned }
        : { phase: "missing", pages: r.pagesScanned, truncated: r.truncated });
    } catch (e) {
      setState({ phase: "error", message: e instanceof Error ? e.message : String(e) });
    }
  };

  if (declared) {
    // Static provenance line: the value came from declared config, not events.
    return (
      <li className="text-sm bg-bg rounded p-2 border border-ink/10">
        <span className="font-mono text-xs text-accent">declared</span>{" "}
        <code className="font-mono break-all">{ev.ref}</code> → {ev.value}
      </li>
    );
  }

  return (
    <li className="text-sm">
      <button
        onClick={() => void toggle()}
        aria-expanded={open}
        className="w-full text-left min-h-[40px] px-2 py-1 rounded border border-ink/10 bg-bg hover:border-accent/40 flex flex-wrap items-center gap-2"
      >
        <span className="font-mono text-xs text-accent">fingerprint</span>
        <span>{ev.value}</span>
        <span className="font-mono text-xs text-ink/50 ml-auto break-all">{shortId(ev.ref)}</span>
        <span className="text-xs text-ink/50">{open ? "收起 ▲" : "查看事件 ▼"}</span>
      </button>
      {open && (
        <div className="mt-1 ml-2 pl-2 border-l-2 border-accent/30">
          {state.phase === "loading" && <p className="text-xs text-ink/60">查證中…</p>}
          {state.phase === "error" && (
            <p className="text-xs text-alert" role="alert">查證失敗：{state.message}</p>
          )}
          {state.phase === "missing" && (
            <p className="text-xs text-warn">
               scanned {state.pages} 頁找不到該 event
              {state.truncated ? `（超過 ${MAX_EVIDENCE_PAGES} 頁上限，...more pages）` : "（可能已被清理）"}
            </p>
          )}
          {state.phase === "found" && (
            <div className="bg-panel rounded p-2 border border-ink/10 text-xs flex flex-col gap-1">
              <div className="flex flex-wrap gap-2">
                <span className="font-semibold">{state.event.kind}</span>
                <span className="font-mono text-ink/60">seq {state.event.seq}</span>
                <span className="text-ink/60">{fmtTime(state.event.occurred_at)}</span>
                <span className="text-ink/60">runtime: {state.event.source.runtime}</span>
              </div>
              <div className="font-mono break-all text-ink/70">{state.event.event_id}</div>
              <pre className="whitespace-pre-wrap break-all bg-bg rounded p-2 max-h-48 overflow-auto">
                {JSON.stringify(state.event.payload, null, 2).slice(0, 2000)}
              </pre>
            </div>
          )}
        </div>
      )}
    </li>
  );
}

function RecordBody({ ds, runId, rec }:
  { ds: DataSourceEntry; runId: string; rec: InterpretationRecord }) {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <MethodologyBadge methodology={rec.methodology ?? "unrecognized"} />
        <NoDevActivityChip devActivity={rec.dev_activity} />
        <span className="text-xs text-ink/60">{fmtTime(rec.created_at)}</span>
        <span className="text-xs font-mono text-ink/50 ml-auto">{shortId(rec.interpretation_id)}</span>
      </div>
      {rec.methodology === null && (
        <p className="text-xs text-ink/60">methodology 欄為 null——以 unrecognized 顯示（後端未指認）。</p>
      )}
      <p className="text-xs text-ink/60">produced_by: {rec.produced_by}</p>
      <ul className="flex flex-col gap-1">
        {rec.evidence.length === 0 && (
          <li className="text-xs text-ink/60">無決定性證據。</li>
        )}
        {rec.evidence.map((ev, i) => (
          <EvidenceDrill key={`${ev.type}:${ev.ref}:${i}`} ds={ds} runId={runId} ev={ev} />
        ))}
      </ul>
    </div>
  );
}

export default function InterpretationPanel({ ds, data, runId, error, onRetry }:
  { ds: DataSourceEntry; data: InterpretationResponse | null; runId: string;
    error?: string | null; onRetry?: () => void }) {
  const [showHistory, setShowHistory] = useState(false);

  // CT2 (blade-7 review w1): a FAILED fetch is its own honest state —
  // '解讀記錄載入失敗' + retry — never collapsed into '尚未辨識'. A genuine
  // {current:null, history:[]} still reads as 尚未辨識 (classifier:
  // interpState.ts, pinned by interpState.test.ts).
  if (error != null) {
    return (
      <section className="bg-panel rounded-lg p-4 border border-alert/40">
        <h2 className="font-semibold">辨識解讀</h2>
        <p className="text-sm text-alert mt-1" role="alert">
          解讀記錄載入失敗：{error}
        </p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="mt-2 min-h-[40px] px-3 rounded border border-ink/20 text-sm hover:border-accent/40"
          >
            重試載入
          </button>
        )}
      </section>
    );
  }

  if (!data || (data.current === null && data.history.length === 0)) {
    return (
      <section className="bg-panel rounded-lg p-4 border border-ink/10">
        <h2 className="font-semibold">辨識解讀</h2>
        <p className="text-sm text-ink/60 mt-1">尚未辨識——此 run 尚無解讀記錄。</p>
      </section>
    );
  }

  // history is contractually ascending; sort defensively by created_at anyway
  const chain = [...data.history].sort((a, b) =>
    a.created_at === b.created_at
      ? 0
      : a.created_at < b.created_at ? -1 : 1);

  return (
    <section className="bg-panel rounded-lg p-4 border border-ink/10 flex flex-col gap-3">
      <h2 className="font-semibold">辨識解讀</h2>
      {data.current ? (
        <RecordBody ds={ds} runId={runId} rec={data.current} />
      ) : (
        <p className="text-sm text-ink/60">current 為 null——僅有歷史版本可查。</p>
      )}

      {chain.length > 1 && (
        <div>
          <button
            onClick={() => setShowHistory((v) => !v)}
            aria-expanded={showHistory}
            className="min-h-[40px] px-3 rounded border border-ink/20 text-sm hover:border-accent/40"
          >
            改判歷史（{chain.length} 版）{showHistory ? " ▲" : " ▼"}
          </button>
          {showHistory && (
            <ol className="mt-2 flex flex-col">
              {chain.map((rec, i) => (
                <li key={rec.interpretation_id}>
                  {i > 0 && (
                    <div className="text-xs text-ink/50 py-1 pl-2" aria-hidden>
                      ↓ supersedes {shortId(rec.supersedes ?? chain[i - 1].interpretation_id)}
                      {rec.supersedes === null && "（此版未帶 supersedes 欄）"}
                    </div>
                  )}
                  <div className={`rounded p-3 ${i === chain.length - 1 ? "border border-accent/40" : "border border-ink/10 opacity-80"}`}>
                    <p className="text-xs text-ink/60 mb-1">
                      第 {i + 1}/{chain.length} 版（{fmtTime(rec.created_at)}）
                    </p>
                    <RecordBody ds={ds} runId={runId} rec={rec} />
                  </div>
                </li>
              ))}
            </ol>
          )}
        </div>
      )}
    </section>
  );
}
