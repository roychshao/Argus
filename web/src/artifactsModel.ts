// artifactsModel — v0.0.7 T3 pure read-model behind the artifact lane
// (design §3.4, plan Task 3). Node-testable: the view renders exactly what
// these functions return (stepsModel.ts discipline — mirrors argus/steps.py
// on the backend: pure module, zero DOM, zero fetch).
//
// Honesty laws baked in (Global Constraints / design §2):
//  * an artifact is the SOURCE'S CLAIM that a call operated on a path —
//    success is ONLY the paired tool_result verdict; no pairing ==
//    「未觀察到」, never a success default (Review Focus 4);
//  * zero artifact events splits THREE ways (spec §3.4, FB-07-1 fix round
//      12/03 whole-branch review — the pre-v007 arm retired, its truth
//      folded into write-calls-silent: a SERVER release label can never
//      proxy the STORE era, and the old arm keyed off it was
//      permanently unreachable post-release):
//      write-calls-silent  WRITE tool_calls exist but no artifact events
//                          -> honest two-clause note: likely pre-v0.0.7
//                          import (rerun under the same dataset-id
//                          recovers file evidence) AND, if unchanged, the
//                          event-level records stay queryable;
//      empty               nothing observed at all -> the existing
//                          ARTIFACT_EMPTY_TEXT verbatim carry-over;
//  * x positions come ONLY from real timestamps inside a real run span;
//    unusable clocks null the position (the view then lays dots evenly and
//    says 時間未提供 — no faked chronology).
import type { ArtifactEntry, ArtifactOccurrence, RelationEdge, ToolCall, VerificationRecord } from "./api";
import type { RunTiming } from "./runModel";
import { shortId } from "./evidence";
import { TIME_MISSING_TEXT } from "./stepsModel";

export type { ArtifactEntry, ArtifactOccurrence } from "./api";

/** Frontend mirror of argus/artifacts_grammar.ARTIFACT_TOOLS — ONLY the
 *  tools whose key tuples are non-empty (declaring tools). execute_code
 *  is the table's documented fileless negative and must NOT read as a
 *  silent-write signal. Keep in lockstep with the grammar (tests on the
 *  backend pin the table; drift here only softens the write-calls-silent
 *  hint, never the data path). */
export const WRITE_CALL_TOOLS: ReadonlySet<string> = new Set([
  "write_file", "patch", "write", "edit",
]);

/** The FB-071 three-state sentence: write tool_calls seen, no file events.
 *  Two clauses, both honest: possible pre-v0.0.7 import + rerun recovers,
 *  else event-level records stay queryable. Carries no completeness claim
 *  (stepsModel wording-law guard) and no 宣稱 anywhere. */
export const WRITE_CALLS_SILENT_TEXT =
  "Write tool calls observed in this run; no file events observed — possibly produced by " +
  "a pre-v0.0.7 import; rerun under the same dataset-id to recover file evidence, see " +
  "docs/collector-install.md; if unchanged after a rerun, event-level records stay queryable.";

/** Drawer result words — shorter than the hint trio by design: the lane
 *  row IS about the operation result (成功／失敗／未觀察到, null honest). */
export function artifactResultText(ok: boolean | null | undefined): string {
  if (ok === true) return "Success";
  if (ok === false) return "Failed";
  return "Not observed";
}

// ------------------------------------------------------------------ state
export type LaneState = "data" | "write-calls-silent" | "empty";

export interface LaneMeta {
  /** >=1 worker tool row names a declaring WRITE tool (positive evidence
   *  only; the capped tools array can never PROVE absence — absence just
   *  falls through to the empty arm). The server release label is GONE
   *  here — it never evidenced the store era (FB-07-1). */
  hasWriteCalls: boolean;
}

export function laneState(
  entries: ArtifactEntry[] | undefined | null,
  meta: LaneMeta,
): LaneState {
  if (entries && entries.length > 0) return "data";
  if (meta.hasWriteCalls) return "write-calls-silent";
  return "empty";
}

/** Positive WRITE-tool scan over the run's worker tool rows (the only
 *  tool-call surface RunDetail carries; names verbatim, dedup + sort for
 *  a stable honest list). Structural input: only worker.tools[].name is
 *  read, so partial fixtures stay honest to the shape. */
export function hasWriteToolCalls(
  detail: { stages: readonly { worker?: { tools?: readonly ToolCall[] } | null }[] },
): { has: boolean; names: string[] } {
  const names = new Set<string>();
  for (const s of detail.stages) {
    const tools: readonly ToolCall[] | undefined = s.worker?.tools;
    for (const t of tools ?? []) {
      if (WRITE_CALL_TOOLS.has(t.name)) names.add(t.name);
    }
  }
  return { has: names.size > 0, names: [...names].sort() };
}

// -------------------------------------------------------------------- lane
export interface ArtifactPoint {
  /** stable React key. */
  key: string;
  event_id: string;
  seq: number;
  /** raw ISO passthrough (garbage stays visible, never laundered). */
  occurred_at: string | null;
  /** parsed ms or null (unparseable/missing). */
  ms: number | null;
  /** 0-100 on the run span; null == NOT PLACEABLE (view falls back to
   *  even spacing + 時間未提供 honesty note). */
  xPct: number | null;
  /** true when the stamp lies outside [start,end] and was clamped. */
  clamped: boolean;
  /** index into the entry's occurrences (drawer selection target). */
  occIndex: number;
  occ: ArtifactOccurrence;
}

export interface ArtifactRow {
  path: string;
  kind: string;
  entryIndex: number;
  points: ArtifactPoint[];
}

export interface ArtifactLaneModel {
  rows: ArtifactRow[];
  kinds: { kind: string; count: number }[];
  totalOccurrences: number;
  /** any dot without a usable x -> the view labels the axis honestly. */
  timeMissing: boolean;
  /** run-span boundaries actually used (view's axis labels). */
  span: { start: string | null; end: string | null } | null;
}

function ms(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const v = Date.parse(iso);
  return Number.isNaN(v) ? null : v;
}

/** entries -> lane rows. Row order == entries order (backend first-seen
 *  path order — passthrough discipline, NO re-sorting). Points sort by
 *  real time (seq tiebreak), NOT by array order: a rework pair can
 *  arrive seq-ascending but the lane is a timeline. */
export function buildArtifactLane(
  entries: ArtifactEntry[] | undefined | null,
  timing: Pick<RunTiming, "started" | "ended">,
): ArtifactLaneModel {
  const startMs = ms(timing.started);
  const endMs = ms(timing.ended);
  const usableSpan = startMs !== null && endMs !== null && endMs > startMs;
  let rows: ArtifactRow[] = [];
  let total = 0;
  let timeMissing = false;
  for (let ei = 0; ei < (entries ?? []).length; ei++) {
    const e = (entries as ArtifactEntry[])[ei];
    const points: ArtifactPoint[] = e.occurrences.map((occ, oi) => {
      const t = ms(occ.occurred_at);
      let xPct: number | null = null;
      let clamped = false;
      if (t === null || !usableSpan) {
        timeMissing = true;
      } else {
        const raw = ((t - startMs!) / (endMs! - startMs!)) * 100;
        xPct = raw < 0 || raw > 100 ? (raw < 0 ? 0 : 100) : raw;
        clamped = raw < 0 || raw > 100;
      }
      total += 1;
      return {
        key: `${ei}:${oi}:${occ.event_id}`,
        event_id: occ.event_id,
        seq: occ.seq,
        occurred_at: occ.occurred_at ?? null,
        ms: t,
        xPct,
        clamped,
        occIndex: oi,
        occ,
      };
    });
    points.sort((a, b) =>
      a.ms !== null && b.ms !== null ? a.ms - b.ms || a.seq - b.seq
      : a.ms === null && b.ms === null ? a.seq - b.seq
      : a.ms === null ? 1 : -1, // unplaceable dots land at the row end
    );
    // F-T3-R2 (ledger): NO parallel `links` structure — the serial line
    // the view draws between same-path dots has ONE truth source: the
    // chronological `points` themselves (the view spans the line across
    // the row's min..max xPct). A second edge list computed here was
    // tested but never consumed — a dead field with its own invariants
    // to drift. Sorted points + the drawn extent say the same fact.
    rows.push({ path: e.path, kind: e.kind, entryIndex: ei, points });
  }
  const kindCount = new Map<string, number>();
  for (const r of rows) {
    kindCount.set(r.kind, (kindCount.get(r.kind) ?? 0) + r.points.length);
  }
  if (!usableSpan) timeMissing = rows.length > 0 ? true : timeMissing;
  return {
    rows,
    kinds: [...kindCount.entries()].map(([kind, count]) => ({ kind, count })),
    totalOccurrences: total,
    timeMissing,
    span: usableSpan ? { start: timing.started, end: timing.ended } : null,
  };
}

// ---------------------------------------------------------------- drawer
/** 「第 N 筆」 for repeats only — a first occurrence claims nothing
 *  (stepsModel.ordinalText grammar, renamed for file occurrences). */
export function ordinalOccurrenceText(index1: number): string | null {
  return index1 > 1 ? `Occurrence #${index1}` : null;
}

export interface StageLineOpts {
  /** run root worker id (openapi: root worker == run_id) — the label
   *  distinguishes root from delegation without lying about either. */
  rootId: string;
  /** pre-formatted phase span text from the run's steps (the caller
   *  formats the phase's span via fmtTime — the model stays clock-free);
   *  omit == span not provable -> 時間未提供. */
  spanText?: string | null;
}

/** The §3.4 drawer stage line, D3-correct: EVERYTHING reads the ONE
 *  occurrence (stage is per-occurrence, not per-entry):
 *    於 {phase}（{span 時間}）由 {worker} 操作，結果：成功／失敗／未觀察到
 *  stage null -> 「階段未觀察到」 lead-in (no invented phase); worker:
 *  delegated -> 委派 worker shortId (full id rides the title in the view),
 *  root -> 主 worker. */
export function stageLineText(occ: ArtifactOccurrence, opts: StageLineOpts): string {
  const worker = occ.worker_id === opts.rootId
    ? "Root worker"
    : `Delegated worker ${shortId(occ.worker_id)}`;
  const result = `Result: ${artifactResultText(occ.ok)}`;
  if (occ.stage === null || occ.stage === undefined) {
    return `Stage not observed; operated by ${worker} · ${result}`;
  }
  const span = opts.spanText && opts.spanText.trim() ? opts.spanText : TIME_MISSING_TEXT;
  return `At ${occ.stage} · ${span} · operated by ${worker} · ${result}`;
}

// ------------------------------------------------------- path rendering
/** mono head…tail for long paths (truncate.ts ruling: the FULL value
 *  always rides title + CopyButton in the view; this is only the label).
 *  Both ends survive the cut so the filename is never lost. */
const PATH_MAX = 48;
const PATH_HEAD = 16;
const PATH_TAIL = 31;
export function pathDisplay(path: string): string {
  if (path.length <= PATH_MAX) return path;
  return `${path.slice(0, PATH_HEAD)}…${path.slice(-PATH_TAIL)}`;
}

// ----------------------------------------------------- cross-run history
export const CROSS_RUN_SCAN_CAP = 200;

/** Honest scan footnote: the walk is bounded at the cap, so the label
 *  counts what was scanned and — when the walk STOPPED at the cap —
 *  says so（未窮盡）. Never a completeness claim either way. */
export function scanRunsLabel(scanned: number, exhausted: boolean): string {
  return exhausted ? `Scanned ${scanned} runs` : `Scanned ${scanned} runs — not exhaustive`;
}

/** F-T3-R3 (ledger): the scanned COUNT — the run whose drawer shows it
 *  was read by presence, not by the spine walk, so it joins the tally
 *  ONLY when the walk actually saw the whole spine. At a truncated walk
 *  the +1 would read 「201／上限 200」 — a number the cap statement
 *  cannot support — so it stays out (undercount is the safe direction). */
export function scanTally(otherRunsRead: number, walkExhausted: boolean): number {
  return otherRunsRead + (walkExhausted ? 1 : 0);
}

/** F-T3-R3 (ledger): the walk STOPPED at the cap — was the spine
 *  actually exhausted by then? Only when the cap landed on the FINAL
 *  item of the FINAL page (nothing consumed early, no next cursor): the
 *  spine walked exactly to the cap counts as 窮盡. */
export function spineCapExhausted(capHitOnLastSpineItem: boolean,
                                 hasNextCursor: boolean): boolean {
  return capHitOnLastSpineItem && !hasNextCursor;
}

export interface CrossRunHit {
  run_id: string;
  occurred_at: string | null;
  seq: number;
  worker_id: string;
  ok: boolean | null;
  stage: string | null;
  /** occurrences of OTHER paths in the same run were also seen (context
   *  line, not this path's hit) — kept out of the rows by the filter. */
}

/** Filter scanned run details down to THIS path's occurrences, sorted by
 *  real time (nulls last, run order stable). Pure — the fetch loop lives
 *  in the view. */
export function crossRunHits(
  scanned: { run_id: string; artifacts?: ArtifactEntry[] | undefined }[],
  path: string,
): CrossRunHit[] {
  const hits: CrossRunHit[] = [];
  for (const r of scanned) {
    for (const e of r.artifacts ?? []) {
      if (e.path !== path) continue;
      for (const o of e.occurrences) {
        hits.push({
          run_id: r.run_id, occurred_at: o.occurred_at ?? null, seq: o.seq,
          worker_id: o.worker_id, ok: o.ok, stage: o.stage,
        });
      }
    }
  }
  hits.sort((a, b) => {
    const ta = ms(a.occurred_at);
    const tb = ms(b.occurred_at);
    if (ta === null && tb === null) return 0;
    if (ta === null) return 1;
    if (tb === null) return -1;
    return ta - tb;
  });
  return hits;
}

// ------------------------------------------------------------- raw hop
/** The drawer's RAW-HOP answer (v0.0.7 T4 — the acceptance question's
 *  provenance leg): resolve the artifact's OWN event from the run's
 *  events pages and hand back its source pointers verbatim — the same
 *  fields the fact stream shows. `null` == not found in the fetched
 *  pages: the view says so honestly, it never guesses a raw_ref.
 *  Pure — the bounded fetch loop lives in the view (one hop per open). */
export interface RawHop {
  raw_ref: string;
  runtime: string | null;
  native_id: string | null;
  native_type: string | null;
}

export function rawHopOf(
  pages: { items: { event_id: string; source?: Record<string, string> }[] }[],
  eventId: string,
): RawHop | null {
  for (const p of pages) {
    for (const e of p.items) {
      if (e.event_id !== eventId) continue;
      const s = e.source;
      if (!s || typeof s.raw_ref !== "string" || !s.raw_ref) return null;
      return {
        raw_ref: s.raw_ref,
        runtime: s.runtime ?? null,
        native_id: s.native_id ?? null,
        native_type: s.native_type ?? null,
      };
    }
  }
  return null;
}

// ------------------------------------------------- v0.0.7.1 T4 three tiers
// Owner brief §6 verbatim drawer labels: 「呼叫過 / 檔案已觀察 /
// 結果已驗證」. The THREE lamps are independent evidence tiers — the
// THIRD lights ONLY on a confirmed verified-by relation edge whose
// verification record actually PASSED (a self-reported row is the pinned
// negative; an inferred edge never upgrades — R11/措辭法). Pure over the
// RunDetail keys the run already ships; absent relations/verifications ==
// nothing observed, never a guess.

export interface ArtifactTier {
  state: "lit" | "dark";
  /** the brief's tier label, verbatim. */
  word: string;
  /** honest why-line for the lamp (both states state their evidence). */
  why: string;
}

export interface VerificationTiers {
  called: ArtifactTier;
  fileObserved: ArtifactTier;
  resultVerified: ArtifactTier;
}

export function verificationTiers(
  occ: ArtifactOccurrence,
  opts: { relations?: RelationEdge[] | undefined;
          verifications?: VerificationRecord[] | undefined },
): VerificationTiers {
  const called: ArtifactTier = occ.call_name
    ? { state: "lit", word: "Called", why: `Declared call ${occ.call_name} — tool_call observed` }
    : { state: "dark", word: "Called", why: "Call tool name not observed — this file event carries no declaration" };
  const fileObserved: ArtifactTier = {
    state: "lit", word: "File observed",
    why: "artifact event = the file operation was observed — presence rides the event, not a live re-check",
  };
  const edges = (opts.relations ?? []).filter(
    (e) => e.kind === "verified-by" && e.b_type === "artifact" && e.b_id === occ.event_id);
  let resultVerified: ArtifactTier;
  if (edges.length === 0) {
    resultVerified = { state: "dark", word: "Result verified",
                       why: "No verification evidence observed pointing at this file operation" };
  } else {
    const recs = opts.verifications ?? [];
    // LIT demands BOTH halves of the claim proven: the RESULT carries
    // confirmed evidence and passed (a 宣稱 row never), AND the LINK is
    // established — a confirmed edge or an equality-confirmed red-green
    // chain (positional-inferred chains stay dark: 反時間猜測 RF-4).
    const verdictOk = (rec: VerificationRecord) =>
      rec.status === "passed" && !rec.self_reported
      && rec.evidence.some((x) => x.strength === "confirmed");
    const litEdge = edges.find((e) => {
      const rec = recs.find((r) => r.id === e.a_id);
      return !!rec && verdictOk(rec)
        && (e.strength === "confirmed"
            || (rec.tdd.cycle === "red-green" && rec.tdd.strength === "confirmed"));
    });
    if (litEdge) {
      resultVerified = { state: "lit", word: "Result verified",
                         why: `Passed via the confirmed evidence chain of verification record ${litEdge.a_id}` };
    } else {
      const okButInferred = edges.find((e) => {
        const rec = recs.find((r) => r.id === e.a_id);
        return !!rec && verdictOk(rec);
      });
      const selfRep = edges.some((e) =>
        recs.some((r) => r.id === e.a_id && r.self_reported));
      const failedLink = edges.find((e) =>
        recs.some((r) => r.id === e.a_id && r.status === "failed"));
      const why = failedLink
        ? `Linked record ${failedLink.a_id} reads failed with evidence — verification did not pass`
        : selfRep
        ? "Linked record is self_reported only — a claim — never promoted to verified"
        : okButInferred
        ? "Pass evidence exists for the result, but the link is inferred — no verified mark"
        : "No passing outcome observed on the linked records";
      resultVerified = { state: "dark", word: "Result verified", why };
    }
  }
  return { called, fileObserved, resultVerified };
}
