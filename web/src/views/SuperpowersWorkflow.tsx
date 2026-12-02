// SuperpowersWorkflow — v0.0.6 T4 methodology-specific rail view
// (design §5.5). Rendered by RunDetail IFF the RunDetail response carries
// the additive `steps` key (railRows() non-null — the ONLY gate; Review
// Focus 4). Structure-level different from the generic trace view: phase
// rail + instance rows + verification-hint table, asserted in e2e via the
// stable anchor data-testid="sp-rail".
//
// Presentation laws (wording iron law — Global Constraints):
//  * phase order passes through VERBATIM (steps.py first-appearance order:
//    bootstrap first, workflow phases in declaration order, meta last);
//  * unobserved == observed-absence -> neutral text+dot, NEVER a
//    red/warning hue; unknown -> 「狀態未確認」 neutral chip;
//  * repeats -> 「第 N 次觀察」 (observation, no cause); rework ->
//    「順序：a→b（回收觀察）」 lines; no timestamp -> 「時間未提供」;
//  * delegation is the trace fact worker_id != run root (openapi: root
//    worker == run_id) -> 「委派 worker {shortId}」 linking to the 事實流
//    anchor (the timeline rows are the worker table — no second tree).
//  * Evidence: every instance/hint row drills through the SAME
//    InterpretationPanel event lookup (single-event fetch over paged
//    /events, redact-before-slice respected — masked-only here).
// Colors: tokens via utilities/classes only; StatusChip keeps the SOLE tone
// table for done/failed/running (design-system §1-2).
import { useState } from "react";
import type { DataSourceEntry, RunDetail as RunDetailData } from "../api";
import type { RunStatus } from "../api";
import {
  BOOTSTRAP_GROUP, BOOTSTRAP_NOTE, EMPTY_HINTS_TEXT, META_CAPTION,
  PHASE_UNKNOWN_TEXT, PHASE_UNOBSERVED_TEXT, TIME_MISSING_TEXT,
  UNASSOCIATED_LABEL,
  delegationText, hintResultText, hintRows, orderNoteText, ordinalText,
  railRows, splitRail, type HintRow, type RailPhase,
} from "../stepsModel";
import { EvidenceDrill } from "./InterpretationPanel";
import { StatusChip, fmtTime } from "./shared";

function PhaseStatusChip({ status }: { status: RailPhase["status"] }) {
  // done/failed/running ride the existing StatusChip unchanged (same
  // STATUS_STYLE table, same hues); the two v0.0.6 display states are
  // neutral BY LAW — neither is a failure claim.
  if (status === "done" || status === "failed" || status === "running") {
    return <StatusChip status={status as RunStatus} />;
  }
  if (status === "unknown") {
    return (
      <span className="chip max-w-full" title="status: unknown">
        <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-neutral" />
        {PHASE_UNKNOWN_TEXT}
      </span>
    );
  }
  if (status === "unobserved") {
    // observed-absence renders as NEUTRAL text + dot: the absence of an
    // observation is not a failure claim (wording iron law).
    return (
      <span className="inline-flex items-center gap-1 text-xs text-ink-soft"
            title="status: unobserved（observed-absence，非失敗宣稱）">
        <span aria-hidden className="w-2 h-2 rounded-full bg-neutral" />
        {PHASE_UNOBSERVED_TEXT}
      </span>
    );
  }
  // off-vocabulary status (future-proofing): honest unknown, never a guess.
  return (
    <span className="chip max-w-full" title={`status: ${status}`}>
      <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-neutral" />
      {PHASE_UNKNOWN_TEXT}
    </span>
  );
}

function InstanceRow({ ds, detail, inst }:
  { ds: DataSourceEntry; detail: RunDetailData; inst: RailPhase["instances"][number] }) {
  const ordinal = ordinalText(inst.ordinal);
  const delegation = delegationText(inst.worker_id, detail.run_id);
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs card band-muted p-2 min-w-0">
      <span className="chip font-mono max-w-full" title={inst.skill}>{inst.skill}</span>
      {ordinal && <span className="chip" title="重複出現為觀察事實（第 N 次觀察），不判成因">{ordinal}</span>}
      <span className="text-ink-soft">{inst.ts ? fmtTime(inst.ts) : TIME_MISSING_TEXT}</span>
      {delegation && (
        // worker attribution -> the fact-stream anchor (the timeline carries
        // the worker rows; one page, no second tree component).
        <a href="#fact-stream" className="chip font-mono max-w-full min-h-[40px] inline-flex items-center"
           title={`${delegation}——到事實流檢視該 worker 的事件`}>{delegation}</a>
      )}
      <span className="ml-auto font-mono text-ink-soft truncate-1" title={`seq ${inst.seq}`}>seq {inst.seq}</span>
      <ul className="w-full list-none">
        <EvidenceDrill ds={ds} runId={detail.run_id} showRaw={false}
                       ev={{ type: "fingerprint", ref: inst.event_id, value: inst.marker }} />
      </ul>
    </div>
  );
}

function PhaseRow({ ds, detail, row }: { ds: DataSourceEntry; detail: RunDetailData; row: RailPhase }) {
  const [open, setOpen] = useState(false);
  const spanText = row.span
    ? `起 ${row.span.start ? fmtTime(row.span.start) : TIME_MISSING_TEXT} ／ 迄 ${row.span.end ? fmtTime(row.span.end) : TIME_MISSING_TEXT}`
    : `期間：${TIME_MISSING_TEXT}`;
  return (
    <li className="card">
      <button onClick={() => setOpen((v) => !v)} aria-expanded={open}
              className="w-full text-left min-h-[44px] px-3 py-2 flex flex-wrap items-center gap-2">
        <span className="font-semibold text-ink">{row.phase}</span>
        {row.phase === BOOTSTRAP_GROUP && (
          <span className="chip text-ink-soft" title="using-superpowers 由 harness 注入，常不落 tool_call 事件（design §5.2）">
            {BOOTSTRAP_NOTE}
          </span>
        )}
        <PhaseStatusChip status={row.status} />
        <span className="text-xs text-ink-soft">{spanText}</span>
        <span className="text-xs text-ink-soft">{row.instances.length} 個實例</span>
        <span className="ml-auto text-xs text-ink-soft" aria-hidden>{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="px-3 pb-3 pt-2 flex flex-col gap-1.5"
             style={{ borderTop: "var(--border-1) solid var(--color-border)" }}>
          {row.instances.length === 0 ? (
            <p className="text-xs text-ink-soft">{PHASE_UNOBSERVED_TEXT}——此階段零事件實例（observed-absence，非失敗宣稱）。</p>
          ) : (
            row.instances.map((inst, i) => <InstanceRow key={`${inst.event_id}:${i}`} ds={ds} detail={detail} inst={inst} />)
          )}
        </div>
      )}
    </li>
  );
}

// Verification hints live in a REAL table (design-system §2 masking scan
// covers table cells and pre blocks). Rows are grouped: associated phases
// first (hintRows order = backend seq order preserved), the 未關聯 block
// rides last.
function HintGroup({ title, rows, ds, detail }:
  { title: string; rows: HintRow[]; ds: DataSourceEntry; detail: RunDetailData }) {
  // The drill renders (masked) inside EvidenceDrill; building the ev object
  // OUTSIDE the table cell keeps the CF-T5.3 sink scan honest (the props
  // object never interpolates raw data at a scanned cell site).
  const evOf = (h: HintRow["hint"]) =>
    ({ type: "fingerprint" as const, ref: h.event_id, value: h.hint });
  return (
    <>
      <tr>
        <td colSpan={4} className="text-xs font-semibold text-ink-soft pt-2">{title}</td>
      </tr>
      {rows.map((r, i) => (
        <tr key={`${r.hint.event_id}:${i}`} className="align-top">
          <td className="py-1">
            <span className="chip font-mono max-w-full" title={r.hint.hint}>{r.hint.hint}</span>
          </td>
          <td className="text-xs text-ink-soft py-1">
            {r.hint.ts ? fmtTime(r.hint.ts) : TIME_MISSING_TEXT}
          </td>
          {/* ok is the paired tool_result boolean VERBATIM — no exit-code
              reading, no pass claims; null is honest absence (neutral). */}
          <td className="text-xs text-ink py-1">
            <span className="inline-flex items-center gap-1">
              <span aria-hidden
                    className={`w-2 h-2 rounded-full ${r.hint.ok === true ? "bg-success" : r.hint.ok === false ? "bg-error" : "bg-neutral"}`} />
              {hintResultText(r.hint.ok)}
            </span>
          </td>
          <td className="py-1">
            <ul className="list-none">
              <EvidenceDrill ds={ds} runId={detail.run_id} showRaw={false} ev={evOf(r.hint)} />
            </ul>
          </td>
        </tr>
      ))}
    </>
  );
}

export default function SuperpowersWorkflow({ ds, detail }: { ds: DataSourceEntry; detail: RunDetailData }) {
  const rows = railRows(detail);
  if (!rows) return null; // gate lives in RunDetail; defensive double-check
  const { workflow, meta } = splitRail(rows);
  const notes = detail.steps?.order_notes ?? [];
  const hints = hintRows(detail.verification_hints, rows);
  const associated = hints.filter((h) => h.phase !== null);
  const unassociated = hints.filter((h) => h.phase === null);
  const phasesWith = [...new Set(associated.map((h) => h.phase as string))];

  return (
    <section aria-label="方法論工作流程" data-testid="sp-rail" className="flex flex-col gap-3">
      <div>
        <h2 className="font-semibold text-ink">工作流程（phase rail）</h2>
        <p className="text-xs text-ink-soft mt-1">
          階段順序照方法論描述子宣告序透傳；實例＝事件級觀察（marker 定位階段，不構成完成證據——完成態只由 run／worker 狀態事件判）。
        </p>
      </div>
      <ol className="flex flex-col gap-2">
        {workflow.map((p, i) => <PhaseRow key={`${p.phase}:${i}`} ds={ds} detail={detail} row={p} />)}
      </ol>

      {notes.length > 0 && (
        <div className="card p-3">
          <h3 className="text-sm font-semibold text-ink">順序回收觀察</h3>
          <ul className="text-xs text-ink-soft mt-1 flex flex-col gap-0.5 list-none">
            {notes.map((n, i) => <li key={i}>{orderNoteText(n)}</li>)}
          </ul>
        </div>
      )}

      {meta.length > 0 && (
        <div className="card p-3">
          <h3 className="text-sm font-semibold text-ink">{META_CAPTION}</h3>
          <p className="text-xs text-ink-soft mt-1">
            此群為描述子保留群組標籤，不入工作流 phase 序、不参与順序回收比較（design §5.1）。
          </p>
          <ul className="mt-1.5 flex flex-col gap-1.5 list-none">
            {meta.map((p, i) => (
              <li key={`${p.phase}:${i}`} className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-mono text-ink truncate-1" title={p.phase}>{p.phase}</span>
                <PhaseStatusChip status={p.status} />
                <span className="text-ink-soft">{p.instances.length} 個實例</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="card p-3">
        <h3 className="text-sm font-semibold text-ink">驗證線索（Verification hints）</h3>
        <p className="text-xs text-ink-soft mt-1">
          活動觀察，非成果宣稱——結果欄只引用配對 tool_result 的 ok 原值，不解析 exit code。
        </p>
        {hints.length === 0 ? (
          <p className="text-sm text-ink mt-2">
            <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-neutral mr-1.5" />
            {EMPTY_HINTS_TEXT}
          </p>
        ) : (
          <table className="w-full text-sm mt-2">
            <thead>
              <tr className="text-left text-xs text-ink-soft">
                <th className="font-medium">活動</th>
                <th className="font-medium">時間</th>
                <th className="font-medium">結果</th>
                <th className="font-medium">證據</th>
              </tr>
            </thead>
            <tbody>
              {phasesWith.map((ph) => (
                <HintGroup key={ph} title={`階段：${ph}`} rows={associated.filter((h) => h.phase === ph)} ds={ds} detail={detail} />
              ))}
              {unassociated.length > 0 && (
                <HintGroup title={UNASSOCIATED_LABEL} rows={unassociated} ds={ds} detail={detail} />
              )}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
