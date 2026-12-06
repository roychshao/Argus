// reworkModel.ts — v0.0.9 W1 pure read model for the run-level REWORK
// face (instruction 2026-12-06 §3.2/§3.3, re-aimed here per the H2-ledger
// F-2 routing: the run-level Rework section rides the K1 wire). NOTHING
// here derives a fact: argus/rework.py is the sole derivation (three
// deterministic signal lanes, semantic-pipeline §17) and its output ships
// verbatim on the additive `rework` key. This module only lays the shipped
// facts out — deterministically, in wire order, with zero re-sorting and
// zero counting arithmetic beyond displaying summary.face values.
//
// LAWS this file carries:
//  * A rework count is an OBSERVED RECURRENCE, never proof of why (§3.1):
//    the standing note is the brief's verbatim sentence —
//    REWORK_NOTE_TEXT — rendered with every summary, no exceptions.
//  * No rate, no denominator (§3.2): the wire ships counts only and no
//    derivation here may divide.
//  * Missing, invalid, unanswered and zero are distinct states (iron law
//    2): ABSENT `rework` key == "No rework observed." — the section
//    mounts on the KEY, never on the rail branch (fact gate, audit F-1
//    law: lane 3 rides the fact channel, so an unrecognized run with a
//    failed->re-run chain shows its rework exactly like a recognized one).
//  * Linkage grading is visible, never folded (§3.4): confirmed == the
//    link is an explicit recorded fact; inferred == the chain's
//    similarity/cross arms — rendered muted + dashed + a WORD, never
//    counted into the confirmed face.
//  * The attempt outcome is the four-state wire vocabulary
//    passed/failed/unanswered/not_observed; lanes whose fact states no
//    verdict carry NO outcome field — that renders "Not observed", never
//    a borrowed success (§3.3: missing timing or status == Not observed).
import type {
  ReworkInstance, ReworkLinkage, ReworkOutcome, ReworkProjection,
  ReworkSignal,
} from "./api";
import type { BadgeTone } from "./views/shared";

// ------------------------------------------------------------- stated copy
// §3.3 empty states — verbatim where the instruction quotes them. The
// "insufficient linkage" sentence is NOT shipped here on purpose: the
// wire never carries uncounted activity (unlinked repetition stays
// unlisted per §3.1's forbidden-inference list), so rendering that
// sentence would claim an observation the facts never made. Weakly
// linked sequences that DO ship ride linkage=inferred — stated by
// REWORK_LINKAGE_COPY.inferred beside every such instance instead.
export const REWORK_NO_DATA_TEXT = "No rework observed.";
export const REWORK_NOTE_TEXT = "Observed repetition; cause not inferred.";
export const REWORK_SECTION_LABEL = "Rework — observed repetition";
export const REWORK_ATTEMPTS_LABEL = "Attempt sequence";
export const REWORK_EVIDENCE_LABEL = "Provenance events";
export const REWORK_UNANSWERED_TEXT = "Called, never answered";
export const REWORK_TIME_ABSENT_TEXT = "Timing Not observed";

/** The three-signal display words — one deterministic phrase per wire
 *  enum value, observation words only (no cause vocabulary). */
export const REWORK_SIGNAL_WORDS: Record<ReworkSignal, string> = {
  phase_regression: "Phase regression",
  ledger_fix_round: "Ledger fix round",
  verification_retry: "Verification retry",
};

/** The linkage grades with their honest weight (§3.4): an inferred link
 *  stays VISIBLE and muted — never hidden, never promoted in wording. */
export const REWORK_LINKAGE_COPY: Record<ReworkLinkage, { label: string; tone: BadgeTone; solid: boolean }> = {
  confirmed: { label: "Linkage confirmed", tone: "success", solid: true },
  inferred: { label: "Linkage inferred", tone: "info", solid: false },
};

/** The four-state outcome face (§3.2). An ABSENT outcome field — the
 *  lanes whose fact records a round or an occurrence, never a verdict —
 *  renders the stated absence, never one of these four words. */
export interface OutcomeFace { tone: BadgeTone; label: string }
export function reworkOutcomeFace(outcome: ReworkOutcome | undefined): OutcomeFace {
  switch (outcome) {
    case "passed": return { tone: "success", label: "Passed" };
    case "failed": return { tone: "error", label: "Failed" };
    case "unanswered": return { tone: "neutral", label: REWORK_UNANSWERED_TEXT };
    case "not_observed": return { tone: "warning", label: "Outcome Not observed" };
    default: return { tone: "neutral", label: "Not observed" };
  }
}

/** Instance resolution — what a LATER observed fact said. Key absent ==
 *  the answer was never stated; that is its own honest face (§3.2's
 *  "repeated attempts that remain unresolved or unanswered" rides the
 *  summary id-lists, not a defaulted resolution word). */
export function reworkResolutionFace(resolution: string | undefined): OutcomeFace {
  switch (resolution) {
    case "resolved": return { tone: "success", label: "Later fact: resolved" };
    case "unresolved": return { tone: "error", label: "Later fact: unresolved" };
    default: return { tone: "neutral", label: "Outcome Not observed" };
  }
}

/** gap_ms -> "+5s since previous"; absent == the clock said nothing —
 *  stated absence, never 0 (v0.0.8 V1 validity law on the face side). */
export function fmtGap(gapMs: number | undefined): string {
  if (gapMs === undefined || gapMs === null) return REWORK_TIME_ABSENT_TEXT;
  if (gapMs < 1000) return `+${gapMs} ms since previous`;
  const s = Math.round(gapMs / 1000);
  if (s < 60) return `+${s}s since previous`;
  const m = Math.floor(s / 60);
  const rs = s % 60;
  if (m < 60) return rs ? `+${m}m ${rs}s since previous` : `+${m}m since previous`;
  const h = Math.floor(m / 60);
  return `+${h}h ${m % 60}m since previous`;
}

/** What was revisited — one target line per lane, built ONLY from the
 *  identity fields the wire shipped (no display prose is invented). */
export function reworkTargetText(inst: ReworkInstance): string {
  const t = inst.target;
  switch (inst.signal) {
    case "ledger_fix_round":
      return t.task_n !== undefined ? `Task ${t.task_n} — landed fix rounds` : "Fix rounds — task number Not observed";
    case "phase_regression":
      return t.phases ? `Phase ${t.phases.from} revisited at ${t.phases.to}` : "Phase revisit — phase names Not observed";
    case "verification_retry": {
      const check = t.check ?? "check";
      if (t.linked_from_command !== undefined) {
        return `${check}: re-run target — linked from another failed command`;
      }
      return t.command !== undefined ? `${check}: ${t.command}` : `${check} re-run — command Not observed`;
    }
  }
}

// ---------------------------------------------------------------- view
export interface ReworkSummaryRow {
  signal: ReworkSignal;
  word: string;
  n: number;
}

export interface ReworkView {
  /** false == the `rework` KEY is absent == "No rework observed." */
  observed: boolean;
  instances: ReworkInstance[];      // wire order, unchanged
  summaryRows: ReworkSummaryRow[];  // the three lanes, zeros stated
  confirmedN: number;
  inferredN: number;
  unresolvedIds: Set<string>;       // §3.2: repeated attempts unresolved
  unansweredIds: Set<string>;       // the fourth state, distinct
}

/** The whole face is ONE pass over the shipped projection: summary
 *  values pass through verbatim (the section never re-counts — the
 *  count-consistency law belongs to the derivation, §3.4). */
export function buildReworkView(rework: ReworkProjection | undefined | null): ReworkView {
  if (!rework || !Array.isArray(rework.instances) || rework.instances.length === 0) {
    // Defensive face for a malformed/empty payload; the WIRE never ships
    // an empty outer object (iron law 2) — the ABSENT key above is the
    // real "No rework observed." state and keeps its own copy below.
    return { observed: false, instances: [], summaryRows: [], confirmedN: 0,
             inferredN: 0, unresolvedIds: new Set(), unansweredIds: new Set() };
  }
  const s = rework.summary;
  return {
    observed: true,
    instances: rework.instances,
    summaryRows: (Object.keys(REWORK_SIGNAL_WORDS) as ReworkSignal[]).map((k) => ({
      signal: k, word: REWORK_SIGNAL_WORDS[k], n: s.by_signal?.[k] ?? 0,
    })),
    confirmedN: s.confirmed_n,
    inferredN: s.inferred_n,
    unresolvedIds: new Set(s.unresolved_instance_ids ?? []),
    unansweredIds: new Set(s.unanswered_instance_ids ?? []),
  };
}

/** The instance's linkage face — the muted/dashed-vs-solid grammar rides
 *  `solid`; the WORD is always rendered (shape + text dual coding). */
export function reworkLinkageFace(linkage: ReworkLinkage): { label: string; tone: BadgeTone; solid: boolean } {
  return REWORK_LINKAGE_COPY[linkage] ?? { label: "Linkage Not observed", tone: "neutral", solid: false };
}

/** Which phases a marker touches — lane 2 names its pair verbatim; the
 *  other lanes touch none on the rail (their attach lives in the
 *  workflowView window law, never guessed from layout order). */
export function markerPhaseNames(inst: ReworkInstance): { from: string; to: string } | null {
  if (inst.signal === "phase_regression" && inst.target.phases) return inst.target.phases;
  return null;
}
