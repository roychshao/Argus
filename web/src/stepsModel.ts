// stepsModel — v0.0.6 T4 pure read-model for the methodology-specific UI
// split (design §5.5). The view renders exactly what these functions return;
// keeping it a module makes the split, wording and grouping testable node-
// only (no jsdom in this workspace).
//
// Split law (Review Focus 4): the rail view is keyed PURELY on the PRESENCE
// of the additive `steps` key — steps appear together with the descriptor
// gate on the server, so there is no steps:null case. Absent/malformed ->
// null -> generic view with the events page (additive-field degradation,
// never a blank page). ONE named exception, v0.0.7.1 T1 (plan Task-1 分流):
// recognition === "ambiguous" forces null even when steps is present — the
// server's methodology projection stays deterministic (min() by adapter
// id, R13 semantics unchanged), so it STILL ships a steps object; the UI
// must not render a borrowed methodology's fake flow. The branch lives IN
// railRows so every consumer (RunDetail gate, the projected carriers) splits
// identically from one source of truth.
//
// Wording iron laws (design §5.2/§5.4, Roy 12/02 修正 2 — Global Constraints):
//  * skipped phases read 「未觀察到」 (observed-absence; neutral by law — the
//    absence of an observation is not a violation claim); repeats -> 「第 N
//    次觀察」; rework -> 「順序回收」 lines only, cause never named.
//  * stepsModel.test.ts greps every shipped source for the banned negative-
//    judgement phrases and the banned completeness phrase (the ladder is a
//    PARTIAL view — steps/hints never prove observation was complete), so do
//    NOT name those phrases in any comment below.
//  * recognition copy is the EXACT five-state table below (v0.0.7.1 adds
//    ambiguous); recognized and absent/null render NO card (the existing
//    view path already says it).
import type {
  Recognition, RunDetail, StepLayer, StepPhase, VerificationHint, WorkflowSteps,
} from "./api";
import { shortId, isDeclaredRef } from "./evidence";
import { methodologyState } from "./runRow";

export type { Recognition, StepInstance, StepLayer, StepPhase, VerificationHint, WorkflowSteps } from "./api";

/** Rail row == the contract StepPhase verbatim (order/span/ordinal passthrough). */
export type RailPhase = StepPhase;

// Reserved DESCRIPTOR GROUP LABELS — the runtime MIRROR (semantic-
// pipeline §Derivation / design §5.1): bootstrap rides the fixed first
// rail row with its「來源通常不記錄」suffix note; meta is NOT a
// workflow phase — it renders under its own caption, excluded from
// rail order semantics. steps.py declares the same two names reserved
// and stays UNTOUCHED (zero-diff redline). K5 §4c migration: the
// SOURCE of truth moved to the profile side (meta.reserved_groups —
// the wire carries the declared list as `steps.reserved_groups`);
// these constants remain the documented runtime mirror (ADR-0003
// class: runtime-face names live in the runtime map). Wire-first
// resolution is reservedGroupNames() below — the mirror is the
// fallback for runs whose profile declares nothing (the built-in v1
// pair — dark law), never the source.
export const BOOTSTRAP_GROUP = "bootstrap";
export const META_GROUP = "meta";
export const BOOTSTRAP_NOTE = "Usually not recorded by the source";
export const META_CAPTION = "Non-workflow skills";

/** §4c wire-first resolution: the DECLARED reserved group labels when
 *  the run's steps face carries them (K5 additive wire field), else
 *  the steps.py runtime mirror — the documented fallback, never the
 *  source. The first entry rides the fixed pre-row semantics; the
 *  rest are the split-out non-workflow caption groups. */
export function reservedGroupNames(
  detail: { steps?: { reserved_groups?: string[] } } | null | undefined,
): string[] {
  const declared = detail?.steps?.reserved_groups;
  if (Array.isArray(declared) && declared.length > 0) return [...declared];
  return [BOOTSTRAP_GROUP, META_GROUP];
}

// Honest empty-states / group labels (exact copy, design §5.3/§5.5).
export const UNASSOCIATED_LABEL = "Unassociated";
export const EMPTY_HINTS_TEXT = "No test or version-control activity observed";
export const ARTIFACT_EMPTY_TEXT = "Contract exists; source provided none";
export const TIME_MISSING_TEXT = "Time not provided"; // existing runModel discipline

// v0.0.6 T5 (carried fix CF2 / review F-T4-R2): the generic arm's zone-5
// card must state the PRODUCT GATING truth, not blame the source — hints
// are only produced for recognized methodology runs this version; the raw
// material rides the 事件流 on the same page. (Design §5.3 honesty rule.)
export const ZONE5_GENERIC_TEXT =
  "Unrecognized-methodology run: this version ships verification hints only for recognized methodology runs — the raw material rides the event stream.";

// Phase status copy: done/failed/running ride StatusChip unchanged; the two
// v0.0.6 additions are neutral by law (unknown == completion not judgeable,
// unobserved == observed-absence — neither is a failure claim).
export const PHASE_UNKNOWN_TEXT = "Status unconfirmed";
export const PHASE_UNOBSERVED_TEXT = "Not observed";

// v0.0.11 K5 (spec §2:84 UI RENDERING LAW) — the two absence words,
// NEVER mixed: declaration-face absence (the profile did not commit
// the slot) renders `Unspecified`; observation-face absence (no event
// observed) renders `Not observed` (PHASE_UNOBSERVED_TEXT above).
// Never 無/blank — a slot the UI renders must state its face.
export const UNSPECIFIED_TEXT = "Unspecified";

// v0.0.7.1 T4 (owner brief §1 Step layer + descriptor observable:False):
// an INTERNAL step can never be evidenced on any event surface — its row
// states the descriptor fact instead of an unobserved-lookalike, so an
// absent observation is never dressed as (nor confused with) a judgement.
export const INTERNAL_STEP_NOTE = "internal step — the source does not record it by design";

// v0.0.7.1 T5 (F-T4-R2 carry): the STEP-ROW copy resolution that used to
// live INLINE in the retired cockpit's StepLayerList. Source/e2e scans
// covered the honesty law, but the vitest BEHAVIORAL arm was missing —
// deleting the observable-branch mutations ran green. Now the branch is
// a pure function (stepsModel.test.ts pins every arm; the mutation dies
// there), and the component renders exactly what this returns.
// 措辭法: an internal row states the descriptor fact（內部步驟，來源
// 原理上不記錄）— never an unobserved-lookalike status word, never a
// 「證據 0 筆」 zero-shaped claim for a row no event surface can carry.
export interface StepRowDisplay {
  /** true == descriptor observable:False (absent/true == observable). */
  internal: boolean;
  /** internal rows render NO status word (null — the chip carries
   *  .noteText instead); observable rows get the five-vocab word. */
  statusWord: string | null;
  /** lead copy text of the row: INTERNAL_STEP_NOTE for internal rows. */
  noteText: string | null;
  /** evidence tally copy, exact rendered string (never a bare count —
   *  the 數量≠完成證據 footnote stays with the renderer). */
  evidenceText: string;
  evidenceCount: number;
}

const STEP_STATUS_WORDS: Record<string, string> = {
  done: "Completed", failed: "Failed", running: "Running",
};

/** The five-vocab step/phase status word (off-vocabulary -> honest
 *  unknown, never a guess — same law as the component's phase copy). */
export function stepStatusWord(status: StepLayer["status"]): string {
  if (status === "unobserved") return PHASE_UNOBSERVED_TEXT;
  if (status === "unknown") return PHASE_UNKNOWN_TEXT;
  return STEP_STATUS_WORDS[status] ?? PHASE_UNKNOWN_TEXT;
}

export function stepRowDisplay(step: StepLayer): StepRowDisplay {
  const internal = step.observable === false;
  if (internal) {
    return { internal: true, statusWord: null, noteText: INTERNAL_STEP_NOTE,
             evidenceText: "No event carrier", evidenceCount: 0 };
  }
  return { internal: false, statusWord: stepStatusWord(step.status),
           noteText: null,
           evidenceText: `${step.evidence.length} evidence events`,
           evidenceCount: step.evidence.length };
}

// Hint result copy — the `ok` boolean VERBATIM, null is honest absence.
export const HINT_OK_TEXT = "Returned success";
export const HINT_FAILED_TEXT = "Returned failure";
export const HINT_NO_RESULT_TEXT = "Outcome not observed";

export function hintResultText(ok: boolean | null): string {
  if (ok === true) return HINT_OK_TEXT;
  if (ok === false) return HINT_FAILED_TEXT;
  return HINT_NO_RESULT_TEXT;
}

// ------------------------------------------------------------- recognition
// The §5.4 UI copy table (Roy 修正 2 verbatim; label carries the verbatim
// enum word, note the exact zh-TW sentence — no invented synonyms).
// recognized -> null: the workflow view itself implies it, no card.
// absent/null/off-vocabulary -> null: NO card, NO claim (old servers keep
// the current view; InterpretationPanel's absent-path already states it).
// v0.0.7.1 T1 (design C4/R13): FIFTH value `ambiguous` — copy is the brief
// §Task1 verbatim 「證據衝突，無法單一歸屬」; confidence stays rule-ID based,
// never a percentage (R12).
export const RECOGNITION_COPY: Record<Recognition, { label: string; note: string } | null> = {
  recognized: null,
  unrecognized: {
    label: "unrecognized",
    note: "Run end observed; no decisive evidence of a registered methodology observed",
  },
  "insufficient-evidence": {
    label: "insufficient-evidence",
    note: "No run-end event observed and no methodology evidence observed — not yet decidable",
  },
  unknown: { label: "unknown", note: "Source state unknown" },
  ambiguous: { label: "ambiguous", note: "Conflicting evidence — no single attribution" },
};

export function recognitionCopy(
  rec: string | null | undefined,
): { label: string; note: string } | null {
  if (rec === undefined || rec === null) return null;
  const c = (RECOGNITION_COPY as Record<string, { label: string; note: string } | null>)[rec];
  return c ?? null; // off-vocabulary value: render nothing, never guess
}

// ---------------------------------------------------------------- railRows
/** View over the RunDetail read model — steps-shaped input only needs the
 *  phases/order_notes keys, so the gate below is the whole contract check. */
export function railRows(
  detail: Pick<RunDetail, "steps" | "recognition"> | { steps?: WorkflowSteps; recognition?: Recognition | null },
): RailPhase[] | null {
  // v0.0.7.1 T1 分流 (plan Task-1 step 3, the ONE exception to the
  // steps-key law): an ambiguous run rides the GENERIC view — steps must
  // never render a borrowed methodology's fake flow. Everything else
  // keeps the v0.0.6 behaviour byte-for-byte.
  if (detail.recognition === "ambiguous") return null;
  const steps = detail.steps as WorkflowSteps | undefined;
  // PRESENCE of the key is the split signal. Defensive shape check: a
  // steps object without a phases array would be a contract violation —
  // degrade honestly to the generic view instead of crashing or rendering
  // an empty rail (an empty rail would claim a rail exists).
  if (!steps || !Array.isArray(steps.phases)) return null;
  // Passthrough: NO re-sorting (steps.py's first-appearance order is the
  // rail grammar: bootstrap first, workflow phases in declaration order,
  // meta last), NO span/instance rewriting, NO status invention.
  return steps.phases;
}

/** Split the passed-through rows into the workflow rail and the
 *  reserved split-out groups (rendered under their own caption,
 *  outside order semantics). Order is preserved in both halves.
 *  `splitOut` defaults to the runtime mirror's caption group (the
 *  dark-compatible behaviour); the K5 wire-first caller passes the
 *  declared reserved list's tail (stepsModel.reservedGroupNames). */
export function splitRail(
  rows: RailPhase[],
  splitOut: readonly string[] = [META_GROUP],
): { workflow: RailPhase[]; meta: RailPhase[] } {
  return {
    workflow: rows.filter((p) => !splitOut.includes(p.phase)),
    meta: rows.filter((p) => splitOut.includes(p.phase)),
  };
}

// ------------------------------------------------------------- instance copy
/** 「第 N 次觀察」 only for N>1 — a first occurrence claims nothing. */
export function ordinalText(ordinal: number): string | null {
  return ordinal > 1 ? `Observation #${ordinal}` : null;
}

/** Delegation attribution: an owning worker != the run root (openapi:
 *  root worker == run_id) -> 「委派 worker {shortId}」; root -> null. */
export function delegationText(workerId: string, runRootId: string): string | null {
  return workerId !== runRootId ? `Delegated worker ${shortId(workerId)}` : null;
}

// --------------------------------------------------- worker linkage honesty
// Owner brief §1 (delegation 判斷) mandates: temporal proximity / same file
// / text similarity NEVER attribute a worker; when the run DID call the
// delegation tool but NO worker-attribution edge survived (missing child
// session — the ffh-nochild-1 face), the worker area states it verbatim.
// The string is the brief's literal — do not reword.
export const WORKER_LINK_UNCONFIRMED_TEXT = "Worker linkage unconfirmed";

/** Hermes runtime's delegation tool name — the SAME value the backend
 *  relation builder reads through the runtime bridge
 *  (argus/runtimes/hermes.py _mapping["delegate_tool_name"],
 *  VERIFIED@hermes main git.14c58b5). The activity plane only exists in
 *  tool-call names, so the honest presence test has to read one.
 *  v0.0.11 K5 §4c adjudication: KEEP (exempt) — a runtime-face fact,
 *  NOT a methodology-face hardcode; the backend runtime map stays the
 *  source (ADR-0003 ruling「名字住在 runtime 地圖」). Do not migrate
 *  it into a profile declaration: the profile side never carries
 *  runtime tool vocabulary. */
export const DELEGATE_TOOL_NAME = "delegate_task";

/** True == the run shows delegate_task activity yet carries ZERO worker
 *  attribution edges (kind "delegation" — every such edge ships
 *  confirmed|inferred, so absence of the kind is absence of attribution).
 *  False otherwise: edges present (attribution rides real carriers) or no
 *  delegation activity at all (nothing to question). */
export function workerLinkUnconfirmed(
  detail: Pick<RunDetail, "stages" | "relations">,
): boolean {
  const edges = (detail.relations ?? []).some(
    (e) => e.kind === "delegation" && e.b_type === "worker");
  if (edges) return false;
  return detail.stages.some((s) => (s.worker?.tools ?? []).some(
    (t) => t.name === DELEGATE_TOOL_NAME));
}

/** Rework as sequence recovery ONLY (§5.2): both instances stay listed, no
 *  cause is claimed — the note names the phases, nothing else. */
export function orderNoteText(note: { from_phase: string; to_phase: string }): string {
  return `Sequence: ${note.from_phase}→${note.to_phase} — sequence recovery`;
}

// ----------------------------------------------------- R4 zone-6 ladder
// The verification LADDER (brief zone 6: recognition state + the adapter
// evidence channels, tiered). Four TIERS, each answering its own question
// from ONE carrier — counts never promote a tier (the same law rides the
// fourth row's copy). Copy strings live HERE (single literal source
// discipline); the rail view renders these rows verbatim.
export interface LadderRow {
  tier: "recognized" | "fingerprint" | "declared" | "counts";
  label: string;
  note: string;
  /** evidence VALUES shown as chips (the view applies the display-layer
   *  masking); empty array == the row states its absence, never a
   *  fabricated list. */
  values: string[];
}

export function verificationLadderRows(
  detail: Pick<RunDetail, "recognition" | "methodology">,
  evidence: { type: string; ref: string; value: string }[] | undefined,
): LadderRow[] {
  const ev = evidence ?? [];
  const fps = ev.filter((e) => !isDeclaredRef(e)).map((e) => e.value);
  const dcl = ev.filter((e) => isDeclaredRef(e)).map((e) => e.value);
  const rec = detail.recognition;
  const recWord = rec === undefined || rec === null
    ? "Not provided by source"
    : String(rec);
  return [
    { tier: "recognized",
      label: "Methodology recognized",
      note: recognitionCopy(rec)?.note ?? "recognition field absent — older server",
      values: [recWord, ...(methodologyState(detail.methodology) === "recognized"
        ? [detail.methodology] : [])] },
    { tier: "fingerprint",
      label: "Event channel — fingerprint",
      note: "traceable to a canonical event; adapter markers observed on the event surface",
      values: fps },
    { tier: "declared",
      label: "Declared channel",
      note: "from declaration config, not event observation",
      values: dcl },
    { tier: "counts",
      label: "Evidence lines listed",
      note: `${ev.length} interpretation evidence lines — counts are never completion evidence`,
      values: [] },
  ];
}

// ----------------------------------------------------------------- hintRows
export interface HintRow {
  hint: VerificationHint;
  /** owning phase when the ts lands inside that phase's span; null == 未關聯 */
  phase: string | null;
}

function ms(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const v = Date.parse(iso);
  return Number.isNaN(v) ? null : v;
}

/** THE occurred_at window law (v0.0.8.1 T2 extraction, design §5.3 —
 *  the hint-lane law reused verbatim; CONTAINMENT ONLY, deliberately not
 *  the backend `_artifact_stage` equivalence: that one gates on span
 *  containment AND worker ownership (query.py), while evidence rows ship
 *  no worker_id on the wire, so no client carrier could apply the second
 *  gate — T2 review F3 wording ruling). the FIRST phase in RAIL order
 *  whose [start,end] contains ts claims it. V-T (N-3): spans are RAW
 *  lexicographic stamps — an inverted span e<s matches NOTHING, which IS
 *  the §7.1 law (INVALID never claims membership). null ts / null span /
 *  outside-every-span -> null == unassociated, never a guessed phase.
 *  hintRows and the SDD evidence rail read THIS one carrier — no second
 *  time-guessing implementation may exist. */
export function phaseForTs(
  ts: string | null | undefined,
  phases: RailPhase[] | null,
): string | null {
  const t = ms(ts);
  if (t === null || !phases) return null;
  for (const p of phases) {
    const s = ms(p.span?.start);
    const e = ms(p.span?.end);
    if (s !== null && e !== null && t >= s && t <= e) return p.phase;
  }
  return null;
}

/** Group verification hints by phase-span containment (design §5.3): a hint
 *  whose ts falls in [start,end] of a phase (first match in RAIL order —
 *  overlapping spans are the backend's fact, we do not arbitrate) rides that
 *  phase's group; ts-null / null-span / outside-every-span -> 未關聯, listed
 *  LAST. Order is preserved WITHIN each group (backend seq order passes
 *  through untouched). */
export function hintRows(
  hints: VerificationHint[] | undefined,
  phases: RailPhase[] | null,
): HintRow[] {
  if (!hints || hints.length === 0) return [];
  const associated: HintRow[] = [];
  const unassociated: HintRow[] = [];
  for (const hint of hints) {
    const phase = phaseForTs(hint.ts, phases);
    (phase !== null ? associated : unassociated).push({ hint, phase });
  }
  return [...associated, ...unassociated];
}
