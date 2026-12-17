// wfTerms — the 12/12 full-cut relay station: the pure-rendering vocabulary
// the K5 three carriers and uiProjector need (the former resident
// stepsModel.ts was full-cut along with the old rendering logic). Pure
// constants + pure functions, zero I/O, zero React.
//
// Wording law (§2:84): the declaration face renders `Unspecified` when
// absent — never a CJK "none"/blank, and never borrows `No progress reported` (that
// is the observation plane's word; the two words never mix).

/** Reserved describer-group labels — the migration destination for the
 *  frontend literal groups is the profile declaration edge (wire
 *  `steps.reserved_groups`, K5 §4c); here it is only the projector's
 *  documented fallback (when the wire declares none), never a source. */
export const BOOTSTRAP_GROUP = "bootstrap";
export const META_GROUP = "meta";

export const UNSPECIFIED_TEXT = "Unspecified";
export const PHASE_UNOBSERVED_TEXT = "No progress reported";
export const PHASE_UNKNOWN_TEXT = "Status unconfirmed";

const STEP_STATUS_WORDS: Record<string, string> = {
  done: "Completed", failed: "Failed", running: "Running",
  // Task 8 (Q2 resolution): the EVIDENCE word — observed means
  // evidence-present, NEVER "Completed" (reusing the done word would
  // re-create the #3 overclaim confusion: a node-level observation is
  // not workflow completion).
  observed: "Observed",
};

/** The six-vocab step/phase status word (off-vocabulary -> honest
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

/** status -> dot classes (the six-vocab face; off-vocabulary degrades
 *  to the neutral dot — honest, never a guess). `observed` rides the
 *  LIT done hue (Task 8, Q2): the dot is the visual evidence-present
 *  channel — REUSING the done primitive, NO new CSS claim (the word
 *  above stays the distinct evidence channel). */
const PHASE_DOT_CLASSES: Record<string, string> = {
  done: "ds-dot ds-dot-success",
  observed: "ds-dot ds-dot-success",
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
