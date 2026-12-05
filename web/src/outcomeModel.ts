// outcomeModel — v0.0.7.1 T4 pure read-model behind the Run Overview's
// FOUR badges (owner brief §6: 「Run Overview：呈現 Run 狀態、方法論辨識
// 狀態、Outcome 狀態、證據完整度；不可只用單一綠色成功 badge」; Review
// Focus 5: 四態徽章不互相覆蓋). The view renders EXACTLY what these
// functions return — node-only vitest discipline (runModel/stepsModel
// family; this module owns the outcome/completeness rollups the context
// pins as PURE, truth table nailed by outcomeModel.test.ts).
//
// Source-field law (each badge reads ONE disjoint source — mutate one,
// exactly that badge changes):
//  * run 狀態      <- stages[].status      (deriveRunStatus projection)
//  * 方法論辨識    <- recognition          (RECOGNITION_COPY five states)
//  * Outcome       <- verifications[].STATUS (deriveOutcome rollup)
//  * 證據完整度    <- rule hits + verifications evidence STRENGTH mix +
//                    artifacts/steps/relations presence (EC1-EC5; the
//                    strength sub-field is disjoint from the status field)
// Wording iron laws (Global Constraints): 只講觀察到/未觀察到；self-
// reported 永不升級 verified；unknown≠0；缺資料≠通過 — the empty arm of
// every rollup says so and never guesses. confidence 表達＝high|medium|
// low + rule-ID 清單（R12），禁百分比/機率字串.
import type { RunDetail, VerificationRecord } from "./api";
import { deriveRunStatus } from "./runModel";
import { RECOGNITION_COPY } from "./stepsModel";

// ------------------------------------------------------------ outcome
export type OutcomeState =
  | "evidenced-success" | "failed" | "partial" | "insufficient"
  | "no-records" | "claimed";

export const OUTCOME_LABELS: Record<OutcomeState, string> = {
  "evidenced-success": "Success with evidence",
  failed: "Failed with evidence",
  partial: "Partially verified",
  insufficient: "Not sufficiently verified",
  "no-records": "No verification records observed",
  claimed: "Claimed complete; verification evidence not observed",
};

export const OUTCOME_NOTES: Record<OutcomeState, string> = {
  "evidenced-success": "Every decidable check carries traceable success-outcome evidence",
  failed: "Traceable failure evidence exists — failure evidence outranks everything",
  partial: "Pass evidence coexists with not-observed / partial rows — not yet sufficient",
  insufficient: "No traceable pass evidence at all; missing evidence is never a pass",
  "no-records": "The source provided no derivable verification records — no outcome claim is made",
  claimed: "All records are agent self-reports — a claim never supports an outcome badge",
};

export type BadgeToneView =
  "success" | "error" | "running" | "neutral" | "warning" | "info";

export const OUTCOME_TONES: Record<OutcomeState, BadgeToneView> = {
  "evidenced-success": "success",
  failed: "error",
  partial: "info",
  insufficient: "neutral",
  "no-records": "neutral",
  claimed: "warning",
};

export interface OutcomeView {
  state: OutcomeState;
  label: string;
  note: string;
  tone: BadgeToneView;
}

/** The pinned truth table (plan Task-4 / context law):
 *    any failed                          -> 失敗 (failure evidence wins)
 *    passed>0 && failed==0 && no
 *      not_observed/partial rows         -> 成功有證據
 *    passed>0 mixed with not_observed/
 *      partial rows                      -> 部分驗證
 *    records but zero passed rows        -> 未充分驗證
 *    absent / empty (iron law 2 keeps []
 *      off the wire)                     -> 未觀察到驗證記錄
 *  Only .status feeds this rollup — strength/links flags never move it —
 *  PLUS the F-T4-R4 SYMMETRIC GUARD (controller ruling, v0.0.7.1 T5):
 *  self_reported is a STATUS-independent 宣稱 flag and now gates the
 *  rollup exactly like verificationTiers' tier-3 verdictOk does —
 *  「Agent 自述永不支撐 outcome 徽章」. A 宣稱 row contributes a GAP
 *  (never passed evidence, never failed evidence, mirroring the backend
 *  law that its status is not_observed); a run whose records are ALL
 *  宣稱 reads 「宣稱完成；未觀察到驗證證據」 (state claimed), never
 *  成功有證據. Pre-guard behavior for wire-legal payloads (self_reported
 *  rows always status not_observed) is value-identical — the guard only
 *  refuses wire-LIE combinations. */
export function deriveOutcome(
  verifications: readonly VerificationRecord[] | undefined | null,
): OutcomeView {
  const v = verifications ?? [];
  let state: OutcomeState;
  if (v.length === 0) {
    state = "no-records";
  } else if (v.every((r) => r.self_reported === true)) {
    state = "claimed";              // 宣稱-only run — the F-T4-R4 arm
  } else {
    const real = v.filter((r) => r.self_reported !== true);
    const count = (s: VerificationRecord["status"]) =>
      real.filter((r) => r.status === s).length;
    const passed = count("passed");
    const gaps = count("not_observed") + count("partial")
      + (v.length - real.length);   // 宣稱 rows count as EVIDENCE GAPS
    if (count("failed") > 0) state = "failed";
    else if (passed > 0 && gaps === 0) {
      state = "evidenced-success";
    } else if (passed > 0) state = "partial";
    else state = "insufficient";
  }
  return { state, label: OUTCOME_LABELS[state], note: OUTCOME_NOTES[state],
           tone: OUTCOME_TONES[state] };
}

// ------------------------------------------------- evidence completeness
export type CompletenessLevel = "high" | "medium" | "low";

// The EC rule inventory (R12 format: level + rule-ID list, never a
// percentage). Each rule names the ONE field it reads.
export const COMPLETENESS_RULES = {
  EC1: { id: "EC1", what: "Recognition rule hits — interpretation evidence rows" },
  EC2: { id: "EC2", what: "Verification records carry confirmed evidence" },
  EC3: { id: "EC3", what: "Artifact events observed" },
  EC4: { id: "EC4", what: "Evidence events observed at the step layer" },
  EC5: { id: "EC5", what: "Confirmed relation edges exist" },
} as const;

export interface CompletenessView {
  level: CompletenessLevel;
  /** rule-ID list (「EC1 …」 lines) — the ONLY confidence expression. */
  basis: string[];
}

/** ruleHits == the interpretation evidence count the view already
 *  fetches; undefined == not provided (never guessed, never counted as
 *  a hit). Strength-mix law: EC2 (confirmed evidence) is REQUIRED for
 *  high — an all-inferred mix caps at medium however many fields exist. */
export function deriveEvidenceCompleteness(
  detail: Pick<RunDetail, "steps" | "verifications" | "artifacts" | "relations">,
  ruleHits?: number,
): CompletenessView {
  const basis: string[] = [];
  if (typeof ruleHits === "number" && ruleHits > 0) basis.push(COMPLETENESS_RULES.EC1.id);
  const verifs = detail.verifications ?? [];
  const hasConfirmedEvidence = verifs.some((r) =>
    r.evidence.some((e) => e.strength === "confirmed"));
  if (hasConfirmedEvidence) basis.push(COMPLETENESS_RULES.EC2.id);
  if (detail.artifacts && detail.artifacts.length > 0) basis.push(COMPLETENESS_RULES.EC3.id);
  const steps = detail.steps?.phases ?? [];
  if (steps.some((p) => (p.steps ?? []).some((s) => s.evidence.length > 0))) {
    basis.push(COMPLETENESS_RULES.EC4.id);
  }
  if ((detail.relations ?? []).some((e) => e.strength === "confirmed")) {
    basis.push(COMPLETENESS_RULES.EC5.id);
  }
  const level: CompletenessLevel =
    hasConfirmedEvidence && basis.length >= 4 ? "high"
    : basis.length >= 2 ? "medium"
    : "low";
  return { level, basis };
}

// ------------------------------------------------ zone-6 verification TABLE
// v0.0.8 R4 (brief §6 zone 6): the five wire statuses as a COUNT TABLE —
// the rollup reads ONLY .status (the same field deriveOutcome ranks on;
// one tally, two faces, zero divergence). ABSENT/empty records -> null:
// the table must never render five zeroes for a run whose records were not
// observed (缺 != 0 law). Row ORDER is the fixed enum order below.
export const VERIFICATION_STATUS_ORDER: readonly VerificationRecord["status"][] =
  ["passed", "failed", "partial", "not_observed", "not_applicable"];

export function verificationStatusCounts(
  verifications: readonly VerificationRecord[] | undefined | null,
): Record<VerificationRecord["status"], number> | null {
  const v = verifications ?? [];
  if (v.length === 0) return null;
  const counts = Object.fromEntries(
    VERIFICATION_STATUS_ORDER.map((s) => [s, 0])) as Record<VerificationRecord["status"], number>;
  for (const r of v) {
    if (r.status in counts) counts[r.status] += 1;
  }
  return counts;
}

// ------------------------------------------------------------ the four
export interface BadgeView {
  key: "run-status" | "recognition" | "outcome" | "completeness";
  /** zone caption — the fixed slot name (brief §6 資訊架構). */
  caption: string;
  /** the displayed state word/enum VERBATIM where the contract speaks. */
  value: string;
  tone: BadgeToneView;
  /** the ONE source field this badge reads (documented, RF-5). */
  source: string;
  note?: string;
}

const RUN_STATUS_WORDS: Record<string, { value: string; tone: BadgeToneView }> = {
  done: { value: "Completed", tone: "success" },
  failed: { value: "Failed", tone: "error" },
  running: { value: "Running", tone: "running" },
  unknown: { value: "Unknown", tone: "neutral" },
};

const RECOGNITION_TONES: Record<string, BadgeToneView> = {
  recognized: "success",
  "insufficient-evidence": "neutral",
  unrecognized: "neutral",
  unknown: "neutral",
  ambiguous: "warning", // anomaly slot (dot only) — 衝突是異常，不是失敗宣稱
};

/** The zone-1 four-badge model. Order is FIXED (fixed-position
 *  information architecture, brief §6); each entry documents its ONE
 *  source field — no badge reads another badge's field. */
export function overviewBadges(
  detail: RunDetail,
  opts: { ruleHits?: number } = {},
): BadgeView[] {
  const run = deriveRunStatus(detail);
  const runView = RUN_STATUS_WORDS[run] ?? RUN_STATUS_WORDS.unknown;
  const rec = detail.recognition;
  let recBadge: { value: string; tone: BadgeToneView; note?: string };
  if (rec === undefined) {
    recBadge = { value: "Not provided by source", tone: "neutral",
                 note: "recognition field absent — older server" };
  } else if (rec === null) {
    recBadge = { value: "Not determined", tone: "neutral",
                 note: "legacy record with NULL column — the read path derives live" };
  } else {
    recBadge = { value: rec, tone: RECOGNITION_TONES[rec] ?? "neutral",
                 note: RECOGNITION_COPY[rec]?.note };
  }
  const outcome = deriveOutcome(detail.verifications);
  const completeness = deriveEvidenceCompleteness(detail, opts.ruleHits);
  return [
    { key: "run-status", caption: "Run Status", value: runView.value,
      tone: runView.tone, source: "stages[].status via deriveRunStatus — no status field at run level" },
    { key: "recognition", caption: "Methodology Recognition", value: recBadge.value,
      tone: recBadge.tone, note: recBadge.note,
      source: "recognition column — five states incl. ambiguous" },
    { key: "outcome", caption: "Outcome Status", value: outcome.label,
      tone: outcome.tone, note: outcome.note,
      source: "verifications[].status rollup — deriveOutcome truth table" },
    { key: "completeness", caption: "Evidence Completeness", value: completeness.level,
      tone: completeness.level === "high" ? "info" : "neutral",
      note: completeness.basis.length > 0 ? completeness.basis.join(", ") : "No rule hits — no conclusion drawn",
      source: "rule hits + verifications evidence strength + artifacts/steps/relations presence — EC1–EC5, R12" },
  ];
}
