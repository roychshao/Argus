// wfTerms — 12/12 全砍搬運站：K5 三個 carrier 與 uiProjector 所需的
// 純渲染詞彙（原住 stepsModel.ts 已隨舊渲染邏輯全砍）。純常數＋純
// 函式，零 I/O、零 React。
//
// Wording law (§2:84)：宣告面缺席渲染 `Unspecified` —  never 無/blank，
// 且永不借用 `Not observed`（那是觀測面的詞，兩词永不混用）。

/** 預留描述者群組標籤 — 前端字面群組的遷移目的地是 profile 宣告邊
 *  （wire `steps.reserved_groups`，K5 §4c）；这里只是 projector 的
 *  documented fallback（wire 未宣告時），永不作為來源。 */
export const BOOTSTRAP_GROUP = "bootstrap";
export const META_GROUP = "meta";

export const UNSPECIFIED_TEXT = "Unspecified";
export const PHASE_UNOBSERVED_TEXT = "Not observed";
export const PHASE_UNKNOWN_TEXT = "Status unconfirmed";

const STEP_STATUS_WORDS: Record<string, string> = {
  done: "Completed", failed: "Failed", running: "Running",
};

/** The five-vocab step/phase status word (off-vocabulary -> honest
 *  unknown, never a guess — same law as the carriers' phase copy). */
export function stepStatusWord(status: string | null): string {
  if (status === "unobserved") return PHASE_UNOBSERVED_TEXT;
  if (status === "unknown") return PHASE_UNKNOWN_TEXT;
  return STEP_STATUS_WORDS[status ?? ""] ?? PHASE_UNKNOWN_TEXT;
}
