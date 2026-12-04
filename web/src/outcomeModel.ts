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
  "evidenced-success": "成功有證據",
  failed: "失敗（有失敗證據）",
  partial: "部分驗證",
  insufficient: "未充分驗證",
  "no-records": "未觀察到驗證記錄",
  claimed: "宣稱完成；未觀察到驗證證據",
};

export const OUTCOME_NOTES: Record<OutcomeState, string> = {
  "evidenced-success": "所有可判定檢查均有可追溯的成功結果證據",
  failed: "存在可追溯的失敗結果證據——失敗證據優先於一切",
  partial: "通過證據與未觀察到／部分完成並存——尚非充分",
  insufficient: "無任何可追溯的通過證據；缺證據不等同通過",
  "no-records": "來源未提供可衍生的驗證記錄——不作任何結果宣稱",
  claimed: "記錄全部為 Agent 自述（self_reported）——宣稱永不支撐 outcome 徽章",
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
  EC1: { id: "EC1", what: "辨識規則命中（interpretation 證據列）" },
  EC2: { id: "EC2", what: "驗證記錄含 confirmed 證據承載" },
  EC3: { id: "EC3", what: "產物（artifact）事件已觀察" },
  EC4: { id: "EC4", what: "步驟層觀察到證據事件" },
  EC5: { id: "EC5", what: "存在 confirmed 關係邊" },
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
  done: { value: "完成", tone: "success" },
  failed: { value: "失敗", tone: "error" },
  running: { value: "進行中", tone: "running" },
  unknown: { value: "未知", tone: "neutral" },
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
    recBadge = { value: "來源未提供", tone: "neutral",
                 note: "recognition 欄 absent（舊伺服器）" };
  } else if (rec === null) {
    recBadge = { value: "未判定", tone: "neutral",
                 note: "舊記錄（NULL 欄位）——讀取面 derives live" };
  } else {
    recBadge = { value: rec, tone: RECOGNITION_TONES[rec] ?? "neutral",
                 note: RECOGNITION_COPY[rec]?.note };
  }
  const outcome = deriveOutcome(detail.verifications);
  const completeness = deriveEvidenceCompleteness(detail, opts.ruleHits);
  return [
    { key: "run-status", caption: "Run 狀態", value: runView.value,
      tone: runView.tone, source: "stages[].status 經 deriveRunStatus 投影（run 層無 status 欄位）" },
    { key: "recognition", caption: "方法論辨識", value: recBadge.value,
      tone: recBadge.tone, note: recBadge.note,
      source: "recognition 欄（五態含 ambiguous）" },
    { key: "outcome", caption: "Outcome 狀態", value: outcome.label,
      tone: outcome.tone, note: outcome.note,
      source: "verifications[].status rollup（deriveOutcome 真值表）" },
    { key: "completeness", caption: "證據完整度", value: completeness.level,
      tone: completeness.level === "high" ? "info" : "neutral",
      note: completeness.basis.length > 0 ? completeness.basis.join("、") : "無任何規則命中——不下結論",
      source: "rule hits + verifications evidence strength + artifacts/steps/relations presence（EC1–EC5，R12）" },
  ];
}
