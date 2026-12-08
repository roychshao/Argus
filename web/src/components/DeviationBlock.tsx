// DeviationBlock — v0.0.11 A5 (plan §1-A5, schema-spec §4/§5): the FIVE
// CATALOG deviation rows (Missing | Skipped | Out of Order | Modified |
// Unverified — catalogue names FROZEN, BASE §C.1/REV4 §7) plus the
// verification AGGREGATE face (PLANE-2 occurrences / PLANE-3 aggregate).
// Reads the OPTIONAL `deviations[]` key and the nested additive PLANE-2/3
// fields (wire application pending option-(a) deferral — fixture-fed).
//
// Absence law (plan §1-A5 verbatim): NO KEY == the block renders NOTHING,
// zero pixels (dark pixel-identity). KEY PRESENT + EMPTY array == the
// stated zero face "No deviations observed." (defensive face — a
// conforming server never ships [], iron law 2; distinct copy so
// absent-vs-empty can never conflate).
//
// Structural laws carried:
//  * mixed aggregate NEVER renders as whole-panel success (REV5 §4.1
//    rendering ban): the mandated copy rides verbatim —
//    "Partial pass (N passed / M failed)" — with the parenthetical counts
//    as DATA (structural paren, owner-pinned string, see DeviationBlock
//    .test.ts copy pin), the tone is the WARNING anomaly slot, never the
//    success tone;
//  * failed occurrences are NEVER offset by passed ones (PLANE-2 full
//    multiset, §15 4A conflict law same-source: file tier never silences,
//    claim never erases) — every failed occurrence lists visibly;
//  * disclosure never collapses anomalies: deviation rows are ALWAYS in
//    the DOM; only each row's sources[] PROVENANCE detail folds one Enter
//    away (the house disclosure idiom, RelationsBlock pattern);
//  * contract_versions chips are the derived ⋃(sources.contract_sha)
//  (REV4 §2.6) — provenance per row, never hand-filled;
//  * not_observed_context renders verbatim and carries no negative
//    verdict words (§11 wording law — the face states, never judges);
//  * observed_evidence is NEVER a second rendered family (it is the
//    ⋃sources.evidence convenience projection — one fact family, one
//    rendering);
//  * EN-only copy, 40px touch floor on interactive rows, zero JS width
//    branching.
import { useState } from "react";
import type { DeviationEntry, DeviationKind, RunDetail as RunDetailData,
              VerificationAggregate } from "../api";
import { shortId } from "../evidence";
import { strengthWord } from "../views/VerificationPanel";

// The frozen five-name catalogue, render order fixed (BASE §C.1).
export const DEVIATION_KIND_ORDER: readonly DeviationKind[] =
  ["Missing", "Skipped", "Out of Order", "Modified", "Unverified"];

// Absence law copy (plan §1-A5 verbatim).
export const NO_DEVIATIONS_TEXT = "No deviations observed.";

// PLANE-3 aggregate WORDS (schema-spec §5). The mixed face is the
// REV5 §4.1 mandated copy — counts ride the parenthetical as DATA;
// `AGG=mixed` + a passed class may legally coexist (different objects),
// which is exactly why this line and NOT a success chip renders here.
export const AGGREGATE_WORD: Record<VerificationAggregate, string> = {
  passed: "All attempts passed",
  failed: "No attempt passed",
  mixed: "Partial pass",   // the counts are appended by aggregateCopy —
                           // the bare word never renders on its own
  "no-result": "No outcome observed",
};
const AGGREGATE_TONE: Record<VerificationAggregate, string> = {
  passed: "bg-success", failed: "bg-error",
  mixed: "bg-warning", "no-result": "bg-neutral",
};
// sub_state subdivision words (REV4 §4.3 TC-15c/f faces)
const SUB_STATE_WORD: Record<string, string> = {
  not_executed: "Not executed", no_result: "No result",
};

function aggregateCopy(agg: VerificationAggregate, passedN: number, failedN: number): string {
  if (agg !== "mixed") return AGGREGATE_WORD[agg];
  // the mandated wording (REV5 §4.1): 部分通過（N passed / M failed）
  return AGGREGATE_WORD.mixed + " (" + String(passedN) + " passed / " +
         String(failedN) + " failed)";
}

function SourceList({ row }: { row: DeviationEntry }) {
  return (
    <ul className="vp-steps list-none m-0 p-0 mt-1.5" data-testid="deviation-source-list">
      {(row.sources ?? []).map((s, i) => {
        const w = s.window;
        const seq = w && typeof w.seq_lo === "number"
          ? `seq ${w.seq_lo}${w.seq_hi === null || w.seq_hi === undefined ? " to end" : `-${w.seq_hi}`}`
          : "window not provided";
        return (
          <li key={`${w?.load_ordinal}:${i}`} className="sp-irow text-xs flex flex-wrap items-center gap-2 min-w-0"
              data-testid="deviation-source">
            <span className="font-semibold text-ink">Load {w?.load_ordinal ?? "—"}</span>
            <span className="text-ink-soft font-mono">{seq}</span>
            {typeof s.contract_sha === "string" && (
              <span className="chip font-mono max-w-full" title={`contract sha ${s.contract_sha}`}>
                <span className="truncate-1">{shortId(s.contract_sha)}</span>
              </span>
            )}
            {(s.evidence ?? []).length === 0 ? (
              <span className="text-ink-soft">Absence across the window is the claim</span>
            ) : (
              <span className="flex flex-wrap items-center gap-1.5 min-w-0">
                {(s.evidence ?? []).map((e, j) => (
                  <span key={`${e.event_id}:${j}`} className="chip font-mono max-w-full"
                        title={`${e.raw_ref ?? ""}`}>
                    <span className="truncate-1">#{e.seq ?? "—"} {shortId(e.event_id)}</span>
                  </span>
                ))}
              </span>
            )}
          </li>
        );
      })}
    </ul>
  );
}

function DeviationRow({ row, nExec }:
  { row: DeviationEntry; nExec: number }) {
  const [open, setOpen] = useState(false);
  const sources = row.sources ?? [];
  const versions = row.contract_versions ?? [];
  return (
    <li className="card p-2" data-testid="deviation-row" data-deviation-kind={row.kind}>
      <div className="flex flex-wrap items-center gap-2 min-w-0">
        {/* anomaly dual-code: WARNING dot + the frozen catalogue WORD —
            a deviation is a stated verdict, never an error-hue claim */}
        <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-warning" />
        <span className="font-semibold text-ink">{row.kind}</span>
        {row.sub_state && (
          <span className="chip" title={`sub_state: ${row.sub_state}`}>
            {SUB_STATE_WORD[row.sub_state] ?? row.sub_state}
          </span>
        )}
        <span className="chip font-mono max-w-full" title={row.assertion_row_key}>
          <span className="truncate-1">{row.assertion_row_key}</span>
        </span>
        {row.strength && (
          <span className="text-xs text-ink font-semibold">{strengthWord(row.strength)}</span>
        )}
        {versions.map((v, i) => (
          <span key={`${v.sha}:${i}`} className="chip font-mono max-w-full" title={v.sha}>
            <span className="truncate-1">v {shortId(v.sha)} · load {v.load_ordinal}</span>
          </span>
        ))}
        <button type="button" data-testid="deviation-sources-toggle"
                aria-expanded={open}
                onClick={() => setOpen((v) => !v)}
                onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}
                className="chip min-h-[40px] ml-auto max-w-full"
                title="execution windows this row was flagged in — provenance expands here">
          <span className="truncate-1">
            {`${Math.max(nExec, sources.length)} execution${Math.max(nExec, sources.length) === 1 ? "" : "s"}, ${sources.length} flagged`}
          </span>
        </button>
      </div>
      {row.not_observed_context && (
        <p className="ds-small mt-1" data-testid="deviation-context">{row.not_observed_context}</p>
      )}
      {open && <SourceList row={row} />}
    </li>
  );
}

// The three-plane aggregate face: one line per record that carries the
// PLANE-3 key (records without it — every shipped run today — contribute
// zero pixels; the nested additive keys stay dark exactly like §8).
function AggregateFace({ detail }: { detail: RunDetailData }) {
  const recs = (detail.verifications ?? []).filter(
    (r) => r.aggregate !== undefined);
  if (recs.length === 0) return null;
  return (
    <div className="mt-2" data-testid="deviation-aggregate">
      {recs.map((r) => {
        const occ = r.occurrences ?? [];
        const nPass = occ.filter((o) => o.verdict === "passed").length;
        const nFail = occ.filter((o) => o.verdict === "failed").length;
        const agg = r.aggregate as VerificationAggregate;
        return (
          <div key={r.id} className="text-xs flex flex-wrap items-center gap-2 py-1 min-w-0"
               data-testid="deviation-aggregate-row" data-aggregate={agg}>
            <span aria-hidden className={`w-2 h-2 shrink-0 rounded-full ${AGGREGATE_TONE[agg] ?? "bg-neutral"}`} />
            <span className="font-mono text-ink">{r.check}</span>
            <span className="text-ink font-semibold">{aggregateCopy(agg, nPass, nFail)}</span>
            {occ.length > 0 && (
              <span className="text-ink-soft">
                {`${occ.length} occurrences listed, failures never offset`}
              </span>
            )}
            <ul className="w-full list-none vp-steps" data-testid="deviation-occurrences">
              {occ.map((o, i) => (
                <li key={i} className="sp-irow text-xs flex flex-wrap items-center gap-2 min-w-0"
                    data-testid={o.verdict === "failed" ? "deviation-failed-occurrence" : "deviation-occurrence"}>
                  <span aria-hidden className={`w-2 h-2 shrink-0 rounded-full ${
                    o.verdict === "passed" ? "bg-success" : o.verdict === "failed" ? "bg-error" : "bg-neutral"}`} />
                  <span className="text-ink">{o.verdict === null ? "Outcome not observed" : o.verdict}</span>
                  {o.window && (
                    <span className="text-ink-soft font-mono">
                      {`load ${o.window.load_ordinal} · seq ${o.window.seq_lo}`}
                    </span>
                  )}
                  {typeof o.contract_sha === "string" && (
                    <span className="chip font-mono max-w-full" title={o.contract_sha}>
                      <span className="truncate-1">{shortId(o.contract_sha)}</span>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        );
      })}
    </div>
  );
}

export default function DeviationBlock({ detail }: { detail: RunDetailData }) {
  const rows = detail.deviations;
  const hasPlane = (detail.verifications ?? []).some((r) => r.aggregate !== undefined);
  // Absence law: with NEITHER key the block renders NOTHING (zero pixels).
  // The PLANE-2/3 aggregate face rides its own nested-additive gate
  // (schema-spec §5 承載紀律) — a run carrying plane keys but no
  // deviations rows still shows the mixed-never-green line.
  if (rows === undefined && !hasPlane) return null;
  const nExec = new Set((rows ?? []).flatMap(
    (d) => (d.sources ?? []).map((s) => s.window?.load_ordinal))).size;
  return (
    <section className="ds-panel" aria-label="Deviations" data-testid="deviation-block">
      <div className="flex flex-wrap items-baseline gap-2">
        <span className="ds-kpi-label">Deviations — declared against observed</span>
        <span className="ds-small ml-auto">five-name catalogue · one row per identity, sources merged across windows · an anomaly row never folds</span>
      </div>
      {rows !== undefined && rows.length === 0 && (
        <p className="ds-small mt-2" data-testid="deviation-block-empty">{NO_DEVIATIONS_TEXT}</p>
      )}
      <AggregateFace detail={detail} />
      {DEVIATION_KIND_ORDER.map((kind) => {
        const group = (rows ?? []).filter((d) => d.kind === kind);
        if (group.length === 0) return null;
        return (
          <div key={kind} className="mt-3" data-testid={`deviation-kind-${kind.replace(/ /g, "-").toLowerCase()}`}>
            <p className="ds-kpi-label">{kind}</p>
            <ul className="vp-steps list-none m-0 p-0">
              {group.map((d, i) => <DeviationRow key={`${d.skill_id}:${d.assertion_row_key}:${i}`}
                                                 row={d} nExec={nExec} />)}
            </ul>
          </div>
        );
      })}
    </section>
  );
}
