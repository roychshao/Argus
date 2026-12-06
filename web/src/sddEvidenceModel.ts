// sddEvidenceModel — v0.0.8.1 T2 pure read-model for the SDD EVIDENCE rail
// (design 2026-12-05-argus-v0081 §1/§2.4 + owner rulings 3A rail chip +
// drawer, 4A dual-render). The wire (RunDetail.sdd_evidence) ships
// per-task records already ordered run-level-first, tasks ascending —
// this module NEVER re-sorts, NEVER re-derives a timeline, and NEVER
// promotes a claim (ADR-0002 is a backend law; the UI just renders what
// the derivation graded).
//
// What lives here (node-only discipline, stepsModel doctrine):
//  * tier law: which observation rides which chip. mechanical == a
//    registered script run answered GREEN (owner ruling 1A — a red or
//    unanswered call is an observation WITHOUT a tier: it never earns a
//    chip, and the drawer row states its outcome honestly);
//    file-landed / claim-only come straight from line.strength.
//  * phase attribution: ONE carrier — stepsModel.phaseForTs fed the SAME
//    full rail rows (meta group INCLUDED) that hintRows receives (T2f F4:
//    the evidence and hint lanes attribute identically; chips still ride
//    workflow nodes ONLY because the rail queries byPhase per workflow
//    node). The window law is the hint lane's law reused verbatim.
//    Zero new time guessing.
//  * the exact copy table (EN-only law; the parenthetical ban and the
//    CJK ban make every string here a scanner-tested face).
//  * empty-state law: key ABSENT == recognized run, zero evidence
//    observations -> rail quiet, drawer states the honest line. An
//    EMPTY ARRAY NEVER SHIPS (iron law 2) — a present key always means
//    >= 1 observation; conflating absent with empty dies in
//    sddEvidenceModel.test.ts.
import type { RunDetail, SddTaskEvidence } from "./api";
import { phaseForTs, type RailPhase } from "./stepsModel";

export type { SddTaskEvidence, SddEvidenceLine, SddScriptRun } from "./api";

/** The three evidence tiers, plus null for a script run that answered
 *  NOT-green (an observation, but the mechanical tier is a PAIRING law —
 *  ruling 1A — so it earns no chip and no tier claim). */
export type SddTier = "mechanical" | "file-landed" | "claim-only";

// ---- copy table (single source; the view renders these verbatim) ----
export const SDD_SECTION_LABEL = "SDD evidence";
export const SDD_EMPTY_TEXT = "No SDD evidence recorded for this run";
// present-but-empty defensive face (a conforming server NEVER ships it —
// iron law 2): its OWN distinct string, so the absent-vs-empty conflation
// mutant can never route here and read like the honest quiet state.
export const SDD_EMPTY_LIST_TEXT = "The source shipped an empty evidence list — nothing was observed in it";
export const SDD_RUN_LEVEL_LABEL = "Run level";
export const SDD_UNATTRIBUTED_WORD = "No phase attribution";
// T2f F5(a): the +N overflow title folds into THIS table — the view renders
// it verbatim (single-source copy law; the header above already says the
// view never owns literals). The +N face: "{n} more: {words} — {tail}".
export const SDD_OVERFLOW_TAIL = "full list in the phase details";
export const SDD_NOT_GREEN_TEXT = "Answered not green";
export const SDD_OUTCOME_UNOBSERVED_TEXT = "Outcome not observed";

export const SDD_TIER_WORDS: Record<SddTier, string> = {
  mechanical: "Mechanical",
  "file-landed": "File-landed",
  "claim-only": "Claim-only",
};

/** Task-record status word: not_observed is the CLAIM face of the
 *  status law (claims alone / unanswered runs) — it rides the
 *  claim-only glyph shape with its OWN word, the observed-absence
 *  reading kept neutral per the wording iron law. */
export function sddStatusWord(status: SddTaskEvidence["status"]): string {
  if (status === "mechanical") return SDD_TIER_WORDS.mechanical;
  if (status === "file-landed") return SDD_TIER_WORDS["file-landed"];
  return "Not observed"; // PHASE_UNOBSERVED_TEXT semantics, status face
}
export function sddStatusTier(status: SddTaskEvidence["status"]): SddTier {
  if (status === "mechanical") return "mechanical";
  if (status === "file-landed") return "file-landed";
  return "claim-only"; // not_observed == claims alone: the warning shape
}

/** Rail overflow law: at most RAIL_CHIP_CAP chips ride a node — the rest
 *  are COUNTED, never dropped (the drawer lists every row; the +N face
 *  carries the tier words in its title). */
export const RAIL_CHIP_CAP = 4;

/** The +N overflow chip's FULL title (T2f F5(a)): tier WORDS of every
 *  overflow row — owned by the copy table above, rendered verbatim by the
 *  view, so the "single source" header claim holds. */
export function sddOverflowTitle(rows: SddRow[]): string {
  const words = rows.map((r) => (r.tier === null ? r.kind : SDD_TIER_WORDS[r.tier])).join(", ");
  return `${rows.length} more: ${words} — ${SDD_OVERFLOW_TAIL}`;
}

// ---- the flattened observation row ----
export interface SddRow {
  /** the owning record's task_n; null == run-level (strip member) */
  taskN: number | null;
  /** true == this row rode the run-level RECORD (task_n null), not an
   *  unattributed task row */
  runLevel: boolean;
  tier: SddTier | null;
  /** ledger kind ("task-complete" ...) or the script name for a run row */
  kind: string;
  /** display text: the VERBATIM ledger line, or the script name — the
   *  full-value title law keeps both reachable */
  text: string;
  path: string | null;
  eventId: string;
  rawRef: string | null;
  ts: string | null;
  /** script rows ONLY: the pairing answer (null == never observed) */
  green: boolean | null;
  /** window attribution result: phase name or null == unattributed */
  phase: string | null;
  /** the record-level status the row rode (drawer group context) */
  status: SddTaskEvidence["status"];
}

export interface SddView {
  /** false == the key is ABSENT on the wire. An empty array never
   *  ships; if a pre-amendment server ever sends one it reads as
   *  PRESENT-with-no-rows, which the list renders as its own honest
   *  nothing — never the absent line (absent vs empty stay distinct). */
  present: boolean;
  /** every row, wire order: run-level record first, tasks ascending */
  rows: SddRow[];
  /** rows attributed to a phase, per phase, wire order — the rail chips */
  byPhase: Map<string, SddRow[]>;
  /** rows that attribute NOWHERE (phase null) — they ride the drawer's
   *  run-level strip, counted up-front so nothing can silently drop */
  unattributed: SddRow[];
}

const EMPTY_VIEW: SddView = {
  present: false, rows: [], byPhase: new Map(), unattributed: [],
};

/** Script-run row tier law (ruling 1A): green true == mechanical;
 *  false/null == no tier — an outcome is reported, never dressed. */
export function sddScriptTier(green: boolean | null): SddTier | null {
  return green === true ? "mechanical" : null;
}

export function sddOutcomeWord(green: boolean | null): string | null {
  if (green === true) return null; // the tier chip says it all
  return green === false ? SDD_NOT_GREEN_TEXT : SDD_OUTCOME_UNOBSERVED_TEXT;
}

/** Flatten the wire records into display rows and run the ONE window
 *  attribution. Wire order passes through UNTOUCHED (the derivation
 *  ships deterministic seq order; re-sorting client-side would be a
 *  second timeline). */
export function sddEvidenceView(
  detail: Pick<RunDetail, "sdd_evidence">,
  phases: RailPhase[] | null,
): SddView {
  const records = detail.sdd_evidence;
  if (records === undefined) return EMPTY_VIEW;
  const rows: SddRow[] = [];
  for (const rec of records) {
    for (const run of rec.script_runs) {
      rows.push({
        taskN: rec.task_n, runLevel: rec.task_n === null,
        tier: sddScriptTier(run.green), kind: run.script,
        text: run.script, path: null,
        eventId: run.event_id, rawRef: run.raw_ref ?? null,
        ts: run.ts ?? null, green: run.green ?? null,
        phase: phaseForTs(run.ts ?? null, phases), status: rec.status,
      });
    }
    for (const line of rec.lines) {
      rows.push({
        taskN: rec.task_n, runLevel: rec.task_n === null,
        tier: line.strength, kind: line.kind, text: line.text,
        path: line.path ?? null,
        eventId: line.event_id, rawRef: line.raw_ref ?? null,
        ts: line.ts ?? null, green: null,
        phase: phaseForTs(line.ts ?? null, phases), status: rec.status,
      });
    }
  }
  const byPhase = new Map<string, SddRow[]>();
  const unattributed: SddRow[] = [];
  for (const row of rows) {
    if (row.phase === null) { unattributed.push(row); continue; }
    const bucket = byPhase.get(row.phase);
    if (bucket) bucket.push(row);
    else byPhase.set(row.phase, [row]);
  }
  return { present: true, rows, byPhase, unattributed };
}

/** Chip cap face: the visible slice + the overflow rows behind the +N
 *  (overflow is COUNTED and reachable, never silently truncated). */
export function railChipSlice(rows: SddRow[]): {
  shown: SddRow[]; overflow: SddRow[];
} {
  return {
    shown: rows.slice(0, RAIL_CHIP_CAP),
    overflow: rows.slice(RAIL_CHIP_CAP),
  };
}

/** A phase's rail chips: only TIER-BEARING rows chip (a not-green or
 *  unanswered script run is an observation WITHOUT a tier claim — it
 *  rides the drawer row and the count, never a glyph). */
export function chipsForPhase(rows: SddRow[]): {
  shown: SddRow[]; overflow: SddRow[];
} {
  return railChipSlice(rows.filter((r) => r.tier !== null));
}
