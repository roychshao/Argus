// ReworkSection — v0.0.9 W1 the run-level REWORK face (instruction §3.3,
// routed here by the H2-ledger F-2 note; the derivation itself is K1's
// argus/rework.py over the fact-gated `rework` key). Fact gate, not the
// rail branch: an unrecognized run whose failed→re-run chain linked on
// the verification lane renders here exactly like a recognized one.
//
// Compact summary FIRST (§3.3), expansion into per-attempt rows, every
// attempt linked to the Raw Events inspector through the existing
// EvidenceDrill hop — no second provenance channel. The standing note
// "Observed repetition; cause not inferred." rides the section, never a
// card of its own. Counts pass through from the wire verbatim; this file
// re-counts NOTHING (the count-consistency law is the derivation's).
//
// Honesty faces:
//  * ABSENT key          -> "No rework observed." (never null, never [])
//  * inferred linkage    -> muted + dashed + the word "inferred" — visible,
//                           never folded into the confirmed face (§3.4)
//  * unresolved / unanswered instances -> stated from the summary's
//                           id-lists, the fourth state kept distinct
//  * attempt outcome absent (lanes 1/2 record a round/occurrence, never
//                           a verdict) -> "Not observed", never success
//  * gap absent          -> "Timing Not observed", never 0.
import { useState } from "react";
import type { DataSourceEntry, RunDetail as RunDetailData, ReworkInstance } from "../api";
import {
  REWORK_ATTEMPTS_LABEL, REWORK_EVIDENCE_LABEL,
  REWORK_NO_DATA_TEXT, REWORK_NOTE_TEXT, REWORK_SECTION_LABEL,
  REWORK_SIGNAL_WORDS, buildReworkView, fmtGap, reworkLinkageFace,
  reworkOutcomeFace, reworkResolutionFace, reworkTargetText,
  type ReworkView,
} from "../reworkModel";
import { wfOutcomeGlyph } from "../workflowView";
import { WfStateGlyph } from "./WorkflowLanes";
import { redactString } from "../redact";
import { shortId } from "../evidence";
import { EvidenceDrill } from "./InterpretationPanel";
import { Badge, CopyButton, fmtTime } from "./shared";
import { TASK_TIME_ABSENT_TEXT } from "../tasksModel";

function AttemptRows({ inst, ds, runId }:
  { inst: ReworkInstance; ds: DataSourceEntry; runId: string }) {
  return (
    <table className="ds-table rw-attempts" data-testid={`rw-attempts-${inst.id}`}>
      <thead>
        <tr>
          <th>Sequence</th><th>Time</th><th>Outcome</th>
          <th>Worker / tool</th><th>Detail</th><th>Since previous</th>
        </tr>
      </thead>
      <tbody>
        {inst.attempts.map((a, i) => {
          const face = reworkOutcomeFace(a.outcome);
          const d = a.detail ?? {};
          const detailText = d.marker ?? d.command ?? d.path ?? d.check ?? null;
          // the drill hop carries the MASKED display text (CF-T5.3: the
          // value slot is a data chain — commands and paths can hold
          // credentials); the canonical lookup rides the ref, untouched.
          const drillEv = {
            type: "fingerprint" as const,
            ref: a.event_id,
            value: redactString(detailText ?? a.event_id).text,
          };
          return (
            <tr key={`${a.event_id}:${i}`} data-testid="rw-attempt-row">
              <td data-label="Sequence" className="ds-mono">#{a.seq}</td>
              <td data-label="Time" className="ds-mono">
                {typeof a.occurred_at === "string" ? fmtTime(a.occurred_at) : TASK_TIME_ABSENT_TEXT}
              </td>
              <td data-label="Outcome">
                <span className="rw-outcome" title={`outcome: ${a.outcome ?? "absent — the lane's fact states no verdict"}`}>
                  <WfStateGlyph glyph={wfOutcomeGlyph(a.outcome)} />
                  <Badge tone={face.tone} title={`outcome: ${a.outcome ?? "not stated by this lane"}`}>{face.label}</Badge>
                </span>
              </td>
              <td data-label="Worker / tool" className="text-xs min-w-0">
                {a.worker_id
                  ? <span className="chip font-mono max-w-full" title={a.worker_id}><span className="truncate-1">{shortId(a.worker_id)}</span></span>
                  : <span className="text-ink-soft">worker Not observed</span>}
                {(d.tool ?? d.skill) && (
                  <span className="font-mono text-ink truncate-1 block max-w-full" title={d.tool ?? d.skill ?? ""}>
                    {d.tool ?? d.skill}
                  </span>
                )}
              </td>
              <td data-label="Detail" className="text-xs min-w-0">
                {detailText && (
                  <span className="font-mono truncate-1 block max-w-full" title={redactString(detailText).text}>
                    {redactString(detailText).text}
                  </span>
                )}
                {d.round !== undefined && (
                  <span className="text-ink-soft">round {d.round} of {d.of}</span>
                )}
                {d.phase !== undefined && d.phase_status !== undefined && (
                  <span className="text-ink-soft">{d.phase} — phase status: {d.phase_status}</span>
                )}
                <span className="font-mono text-xs text-ink-soft truncate-1 block max-w-full" title={a.event_id}>
                  {shortId(a.event_id)}
                </span>
                <span className="flex items-center gap-1 min-w-0">
                  <EvidenceDrill ds={ds} runId={runId} showRaw={false} ev={drillEv} />
                </span>
              </td>
              <td data-label="Since previous" className="text-xs">
                {a.gap_ms !== undefined ? fmtGap(a.gap_ms) : fmtGap(undefined)}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function InstanceBlock({ inst, view, ds, runId }:
  { inst: ReworkInstance; view: ReworkView; ds: DataSourceEntry; runId: string }) {
  const [open, setOpen] = useState(false);
  const link = reworkLinkageFace(inst.linkage);
  const res = reworkResolutionFace(inst.resolution);
  const unresolved = view.unresolvedIds.has(inst.id);
  const unanswered = view.unansweredIds.has(inst.id);
  return (
    <li className="card rw-inst" data-testid={`rw-instance-${inst.id}`}>
      <button type="button" aria-expanded={open}
              className={`rw-btn w-full text-left px-3 py-2 flex flex-wrap items-center gap-2 min-w-0${!link.solid ? " rw-inferred" : ""}`}
              onClick={() => setOpen((v) => !v)}>
        <span className={`rw-dot${link.solid ? " rw-dot-confirmed" : " rw-dot-inferred"}`} aria-hidden />
        <span className="font-semibold text-ink">{REWORK_SIGNAL_WORDS[inst.signal]}</span>
        <span className="text-xs text-ink truncate-1 min-w-0" title={reworkTargetText(inst)}>{reworkTargetText(inst)}</span>
        <span className="chip font-mono max-w-full" title="observed recurrences — a count, never a rate">
          <span className="truncate-1">×{inst.attempt_count}</span>
        </span>
        <Badge tone={link.tone} title={`linkage: ${inst.linkage}`}>{link.label}</Badge>
        {unresolved && <Badge tone="error" title="the last observed outcome fact is a failure">{res.label}</Badge>}
        {unanswered && <Badge tone="neutral" title="the last attempt was called and never answered">Called, never answered</Badge>}
        {!unresolved && !unanswered && inst.resolution !== undefined && (
          <Badge tone={res.tone}>{res.label}</Badge>
        )}
        {!unresolved && !unanswered && inst.resolution === undefined && (
          <span className="text-xs text-ink-soft">Outcome Not observed</span>
        )}
        <span className="ml-auto text-xs text-ink-soft shrink-0" aria-hidden>{open ? "▾" : "▸"}</span>
      </button>
      {open && (
        <div className="px-3 pb-3 flex flex-col gap-2 pt-2 min-w-0"
             style={{ borderTop: "var(--border-1) solid var(--color-border)" }}>
          <h4 className="ds-kpi-label">{REWORK_ATTEMPTS_LABEL}</h4>
          <AttemptRows inst={inst} ds={ds} runId={runId} />
          <h4 className="ds-kpi-label">{REWORK_EVIDENCE_LABEL}</h4>
          <ul className="th-ev list-none m-0 p-0">
            {inst.evidence.map((h) => (
              <li key={`${h.event_id}:${h.seq}`} className="th-evrow">
                <span className="ds-mono shrink-0 min-w-[88px]">canonical #{h.seq}</span>
                <span className="font-mono text-ink truncate-1 min-w-0" title={h.event_id}>{shortId(h.event_id)}</span>
                <span className="text-ink-soft shrink-0">
                  {typeof h.occurred_at === "string" ? fmtTime(h.occurred_at) : "clock not provided"}
                </span>
                {h.raw_ref && (
                  <span className="flex items-center gap-1 min-w-0">
                    <code className="font-mono text-ink truncate-1 max-w-[220px]" title={h.raw_ref}>{h.raw_ref}</code>
                    <CopyButton text={h.raw_ref} />
                  </span>
                )}
                <EvidenceDrill ds={ds} runId={runId} showRaw={false}
                               ev={{ type: "fingerprint", ref: h.event_id, value: `rework evidence #${h.seq}` }} />
              </li>
            ))}
          </ul>
          <p className="text-xs text-ink-soft">
            {REWORK_NOTE_TEXT} The count lists observed attempts — it states no reason, and the phases and workers named here are where the attempts were recorded, not what caused them.
          </p>
        </div>
      )}
    </li>
  );
}

export default function ReworkSection({ ds, detail }:
  { ds: DataSourceEntry; detail: RunDetailData }) {
  const view = buildReworkView(detail.rework);
  return (
    <section className="ds-panel" aria-label="Rework" id="rework-section"
             data-testid="rework-section">
      <div className="flex flex-wrap items-baseline gap-2">
        <h3 className="ds-kpi-label">{REWORK_SECTION_LABEL}</h3>
        {view.observed && (
          <span className="ds-small ml-auto" data-testid="rw-summary">
            {view.summaryRows.map((r) => `${r.n} ${r.word.toLowerCase()}`).join(" · ")}
            {" — "}
            {view.confirmedN} confirmed · {view.inferredN} inferred
          </span>
        )}
      </div>
      {!view.observed ? (
        <p className="ds-small" data-testid="rework-empty">{REWORK_NO_DATA_TEXT}</p>
      ) : (
        <>
          <p className="ds-small" data-testid="rw-note">{REWORK_NOTE_TEXT}</p>
          {view.unresolvedIds.size > 0 && (
            <p className="text-xs text-ink" data-testid="rw-unresolved">
              <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-error mr-1.5" />
              Repeated attempts remain unresolved on {view.unresolvedIds.size} instance{view.unresolvedIds.size === 1 ? "" : "s"}.
            </p>
          )}
          {view.unansweredIds.size > 0 && (
            <p className="text-xs text-ink" data-testid="rw-unanswered">
              <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-neutral mr-1.5" />
              {view.unansweredIds.size} instance{view.unansweredIds.size === 1 ? "’s last attempt was" : "s’ last attempts were"} called and never answered.
            </p>
          )}
          <ul className="rw-list list-none m-0 p-0 flex flex-col gap-2">
            {view.instances.map((inst, i) => (
              <InstanceBlock key={`${inst.id}:${i}`} inst={inst} view={view} ds={ds} runId={detail.run_id} />
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
