// SkillPlane — v0.0.11 A5 (plan §1-A5, schema-spec §1/§2/§3): the STEP
// TIMELINE per execution window. Pure presentation face over the
// OPTIONAL read key `skill_contracts[]` (wire application pending the
// option-(a) deferral — the backend ships the key DARK today; the shapes
// this face reads are the 附錄 A drafts, fixture-fed).
//
// Absence law (§8 dark-by-absence, iron law 2): NO KEY == this component
// renders NOTHING — zero pixels, zero markup (the dark-mode pixel-identity
// acceptance, vitest DARK-PIXEL leg in views/RunDetailA5.test.ts). A
// defensive present-but-empty array is its OWN stated face, never the
// absent face (the SDD EMPTY vs EMPTY_LIST precedent).
//
// Structural laws carried:
//  * 三態三欄並列 (BASE C.4①, plan §1-A5): Declared / Detected / Steps
//    ride THREE separate labeled cells — never one merged chip, never a
//    column derived from another column (推論平面永久關門);
//  * per-load contract sha (§1 逐載入列): every skill_view load is its own
//    row with its own raw-plane sha — per-load binding is Model B's first
//    pillar (REV4 §2.1-(i));
//  * contract_version provenance per step row (§4.3 row_key faces): each
//    declared-step row cites the contract version its window was judged
//    under — ordinal is display-only and NEVER a comparison key (REV4 §2.6);
//  * sources expansion (coalescing law, REV4 §2.5 law 1): N executions,
//    M flagged — one row per row-identity, its sources[] expanded on
//    demand, per-window provenance visible; the timeline rows themselves
//    NEVER fold (disclosure never collapses facts — anomalies ride the
//    DeviationBlock law same-source);
//  * candidates[] (class-(ii) registration) rides an honest "not adopted"
//    line and NEVER enters the absent-verdict domain (REV5 §5-6);
//  * steps_status not_observed renders 「未觀察到」-family copy — a display
//    state, never "not executed" (Q-P4 verbatim wording law);
//  * EN-only copy (§14 law), zero explanatory parens, truncate-1 with the
//    full value on title, touch floor min-h-[40px], CSS-band faces only —
//    zero JS width branching in this file.
import { useMemo, useState } from "react";
import type { DeviationEntry, DeviationSource, RunDetail as RunDetailData,
              SkillContractEntry } from "../api";
import { shortId } from "../evidence";
import { PHASE_UNOBSERVED_TEXT } from "../stepsModel";

// Three-state WORD tables — declared/detected/steps each answer their own
// contract question; no value here is ever computed from another column.
const DECLARED_WORD: Record<SkillContractEntry["declared_via"], string> = {
  present: "Present", absent: "Absent",
};
const DETECTED_WORD: Record<SkillContractEntry["detected_via"], string> = {
  event: "Load observed", not_observed: PHASE_UNOBSERVED_TEXT,
};
const STEPS_STATUS_WORD: Record<NonNullable<SkillContractEntry["steps_status"]>, string> = {
  established: "Established",
  not_established: "Not established",
  not_observed: PHASE_UNOBSERVED_TEXT,
};
// Defensive empty face — distinct copy so absent-vs-empty can never
// conflate (iron law 2 says a conforming server never ships []).
export const SKILL_EMPTY_LIST_TEXT = "No skill contract rows were observed for this run.";

// One entry per distinct skill, in FIRST-APPEARANCE wire order — the
// passthrough law the rail already obeys for phases; no sorting here.
export function groupBySkill(rows: SkillContractEntry[]): { skill_id: string; rows: SkillContractEntry[] }[] {
  const out: { skill_id: string; rows: SkillContractEntry[] }[] = [];
  const idx = new Map<string, number>();
  rows.forEach((r) => {
    const id = r.skill_id ?? "";
    const at = idx.get(id);
    if (at === undefined) { idx.set(id, out.length); out.push({ skill_id: id, rows: [r] }); }
    else out[at].rows.push(r);
  });
  return out;
}

// Distinct execution windows this skill's deviations fired in — the
// denominator N of the coalescing copy (mechanical: read off sources[],
// never guessed). Returns 0 when the run ships no deviation facts.
export function executionWindowCount(devs: DeviationEntry[] | undefined, skillId: string): number {
  const ords = new Set<number>();
  for (const d of devs ?? []) {
    if ((d.skill_id ?? "") !== skillId) continue;
    for (const s of d.sources ?? []) ords.add(s.window?.load_ordinal);
  }
  return ords.size;
}

function WindowLine({ source }: { source: DeviationSource }) {
  const w = source.window;
  const seq = w && typeof w.seq_lo === "number"
    ? `seq ${w.seq_lo}${w.seq_hi === null || w.seq_hi === undefined ? " to end" : `-${w.seq_hi}`}`
    : "window not provided";
  return (
    <li className="sp-irow text-xs flex flex-wrap items-center gap-2 min-w-0"
        data-testid="skill-source-line">
      <span className="font-semibold text-ink">Load {w?.load_ordinal ?? "—"}</span>
      <span className="text-ink-soft font-mono">{seq}</span>
      {typeof source.contract_sha === "string" && (
        <span className="chip font-mono max-w-full" title={`contract sha ${source.contract_sha}`}>
          <span className="truncate-1">{shortId(source.contract_sha)}</span>
        </span>
      )}
      <span className="text-ink-soft">
        {source.evidence?.length ?? 0} evidence events
      </span>
    </li>
  );
}

function StepRow({ step, sha, deviations, skillId }:
  { step: NonNullable<SkillContractEntry["declared_steps"]>[number];
    sha?: string; deviations?: DeviationEntry[]; skillId: string }) {
  const [open, setOpen] = useState(false);
  // the row's coalesced deviation fact (identity (skill_id, row_key, kind)
  // — one row, N window sources merged; the disclosure here is PROVENANCE
  // expansion, the step line itself never folds)
  const matches = (deviations ?? []).filter(
    (d) => (d.skill_id ?? "") === skillId && d.assertion_row_key === step.row_key);
  const nExec = executionWindowCount(deviations, skillId);
  const nFlag = matches.reduce((a, d) =>
    a + new Set((d.sources ?? []).map((s) => s.window?.load_ordinal)).size, 0);
  return (
    <li className="card band-muted p-2" data-testid="skill-step-row">
      <div className="flex flex-wrap items-center gap-2 min-w-0">
        {typeof step.ordinal === "number" && (
          <span className="font-mono text-ink-soft" title="display ordinal — never a comparison key">
            {step.ordinal}
          </span>
        )}
        <span className="text-sm text-ink truncate-1 min-w-0 max-w-full" title={step.text ?? ""}>
          {step.text ?? "Step text not provided"}
        </span>
        {typeof sha === "string" && (
          <span className="chip font-mono shrink-0" title={`contract version ${sha}`}>
            <span className="truncate-1">v {shortId(sha)}</span>
          </span>
        )}
        {matches.length > 0 && (
          <button type="button" data-testid="skill-sources-toggle"
                  aria-expanded={open}
                  onClick={() => setOpen((v) => !v)}
                  onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}
                  className="chip min-h-[40px] ml-auto max-w-full"
                  title={matches.map((d) => d.kind).join(" · ")}>
            <span className="truncate-1">
              {`${nExec || nFlag} execution${(nExec || nFlag) === 1 ? "" : "s"}, ${nFlag} flagged`}
            </span>
          </button>
        )}
      </div>
      {open && matches.length > 0 && (
        <ul className="vp-steps list-none m-0 p-0 mt-1.5" data-testid="skill-sources-list">
          {matches.flatMap((d) => (d.sources ?? []).map((s, i) =>
            <WindowLine key={`${d.kind}:${d.assertion_row_key}:${i}`} source={s} />))}
        </ul>
      )}
    </li>
  );
}

export default function SkillPlane({ detail }: { detail: RunDetailData }) {
  const contracts = detail.skill_contracts;
  const groups = useMemo(() => (contracts ? groupBySkill(contracts) : []), [contracts]);
  if (contracts === undefined) return null; // absence law: zero pixels
  return (
    <section className="ds-panel" aria-label="Skill contract timeline" data-testid="skill-plane">
      <div className="flex flex-wrap items-baseline gap-2">
        <span className="ds-kpi-label">Skill contracts — step timeline per execution window</span>
        <span className="ds-small ml-auto">one row per skill load · contract sha pinned on the raw plane · declared / detected / steps never derive each other</span>
      </div>
      {contracts.length === 0 && (
        <p className="ds-small mt-2" data-testid="skill-plane-empty">{SKILL_EMPTY_LIST_TEXT}</p>
      )}
      {groups.map((g) => (
        <div key={g.skill_id} className="mt-3" data-testid="skill-contract-group">
          <div className="flex flex-wrap items-center gap-2 min-w-0">
            <span className="chip font-mono max-w-full" title={g.skill_id}>
              <span className="truncate-1">{g.skill_id}</span>
            </span>
          </div>
          <ul className="vp-steps list-none m-0 p-0">
            {g.rows.map((row, i) => (
              <li key={`${row.skill_id}:${i}`} className="card p-2 mt-2" data-testid="skill-load-row">
                <div className="flex flex-wrap items-center gap-x-4 gap-y-2 min-w-0">
                  <span className="rd-kv-cell">
                    <span className="ds-kpi-label">Declared</span>
                    <span className="text-sm text-ink">{DECLARED_WORD[row.declared_via] ?? row.declared_via}</span>
                  </span>
                  <span className="rd-kv-cell">
                    <span className="ds-kpi-label">Detected</span>
                    <span className="text-sm text-ink">{DETECTED_WORD[row.detected_via] ?? row.detected_via}</span>
                  </span>
                  <span className="rd-kv-cell">
                    <span className="ds-kpi-label">Steps</span>
                    <span className="text-sm text-ink">
                      {row.steps_status ? STEPS_STATUS_WORD[row.steps_status] ?? row.steps_status : PHASE_UNOBSERVED_TEXT}
                    </span>
                  </span>
                  {typeof row.contract_sha256 === "string" ? (
                    <span className="chip font-mono max-w-full" title={row.contract_sha256}>
                      <span className="truncate-1">{shortId(row.contract_sha256)}</span>
                    </span>
                  ) : (
                    <span className="ds-small">Contract hash not provided</span>
                  )}
                </div>
                {(row.declared_steps ?? []).length > 0 && (
                  <ol className="vp-steps list-none m-0 p-0 mt-2">
                    {(row.declared_steps ?? []).map((s, j) => (
                      <StepRow key={`${s.row_key ?? s.text ?? j}`} step={s}
                               sha={row.contract_sha256} deviations={detail.deviations}
                               skillId={g.skill_id} />
                    ))}
                  </ol>
                )}
                {(row.candidates ?? []).map((c, j) => (
                  <p key={j} className="ds-small mt-1.5" data-testid="skill-candidate-row"
                     title={typeof c.line_lo === "number"
                       ? `lines ${c.line_lo}-${c.line_hi ?? c.line_lo}${typeof c.sha256 === "string" ? ` · sha ${c.sha256}` : ""} — class-(ii) registration, never an absent verdict`
                       : undefined}>
                    {`${c.item_n ?? 0} look-alike list items not adopted`}
                    {c.heading ? ` — under heading ${c.heading}` : ""}
                  </p>
                ))}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}
