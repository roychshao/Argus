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

// ---- the visual faces: status dots + tone modifiers ------------------
// DUAL-CODING law: every state carries hue AND word — the dot is the
// hue channel, the word above is the text channel. Hue never rides
// text alone; running/warning hues are dot-only (the contrast law).
// The dot primitive is the ESTABLISHED ds-dot family (the same
// composition StatusChip rides — no parallel dot vocabulary): done ->
// success, failed -> error, running -> running (ring-fixed), unknown ->
// neutral. ABSENCE is a SHAPE: an unobserved node rides a hollow ring
// (wf-dot-unobserved, no hue), never a "not-observed" color claim.

/** status -> dot classes (the five-vocab face; off-vocabulary degrades
 *  to the neutral dot — honest, never a guess). */
const PHASE_DOT_CLASSES: Record<string, string> = {
  done: "ds-dot ds-dot-success",
  failed: "ds-dot ds-dot-error",
  running: "ds-dot ds-dot-running",
  unknown: "ds-dot ds-dot-neutral",
  unobserved: "ds-dot wf-dot-unobserved",
};

export function phaseDotClass(status: string | null): string {
  return PHASE_DOT_CLASSES[status ?? "unobserved"]
    ?? "ds-dot ds-dot-neutral";
}

/** The tone rendering contract: the plan's declared tone value is
 *  compared against the literals the faces handle (pass-through +
 *  safe fall-through — the same law as the carrier pick; the door owns
 *  the vocabulary). An undeclared/other tone rides NO modifier (the
 *  default palette), never a guessed one. */
export function toneClass(tone: string | null): string {
  if (tone === "ok-first") return "wf-tone-ok";
  if (tone === "risk-first") return "wf-tone-risk";
  return "";
}

/** The progress bar fill ratio (percent, 0-100) over the plan's
 *  progress facts — a COUNT ratio, never a clock derivation. null
 *  progress (nothing observed) renders no bar at all. */
export function progressPct(
  progress: { done: number; total: number } | null,
): number | null {
  if (!progress || progress.total <= 0) return null;
  return Math.round((progress.done / progress.total) * 100);
}
