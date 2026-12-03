// artifactsModel — v0.0.7 T3 pure read-model behind the artifact lane
// (design §3.4, plan Task 3). Node-testable: the view renders exactly what
// these functions return (stepsModel.ts discipline — mirrors argus/steps.py
// on the backend: pure module, zero DOM, zero fetch).
//
// Honesty laws baked in (Global Constraints / design §2):
//  * an artifact is the SOURCE'S CLAIM that a call operated on a path —
//    success is ONLY the paired tool_result verdict; no pairing ==
//    「未觀察到」, never a success default (Review Focus 4);
//  * zero artifact events splits THREE ways (spec §3.4 空態三分):
//      pre-v007            store release label < 0.0.7 -> 「本庫尚無檔案
//                          證據（重放可得）」 (the store predates the
//                          producer, the truth is about the store);
//      write-calls-silent  WRITE tool_calls exist but no artifact events
//                          on a >= 0.0.7 store -> event-level honest note
//                          (the anomaly arm — NOT the retired 「來源未提
//                          供」 claim);
//      empty               nothing observed at all -> the existing
//                          ARTIFACT_EMPTY_TEXT verbatim carry-over;
//  * the release label is POSITIVE evidence only: an unreachable/unknown
//    version never triggers the pre-v007 sentence (no inference from a
//    broken fetch — same discipline as the F-T4-R1 skeleton probe);
//  * x positions come ONLY from real timestamps inside a real run span;
//    unusable clocks null the position (the view then lays dots evenly and
//    says 時間未提供 — no faked chronology).
import type { ArtifactEntry, ArtifactOccurrence, ToolCall } from "./api";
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

/** The exact §3.4 pre-v007 sentence (replay recovers the evidence). */
export const ARTIFACT_PRE_V007_TEXT = "本庫尚無檔案證據（重放可得）";

/** Drawer result words — shorter than the hint trio by design: the lane
 *  row IS about the operation result (成功／失敗／未觀察到, null honest). */
export function artifactResultText(ok: boolean | null | undefined): string {
  if (ok === true) return "成功";
  if (ok === false) return "失敗";
  return "未觀察到";
}

// ------------------------------------------------------------------ state
export type LaneState = "data" | "pre-v007" | "write-calls-silent" | "empty";

export interface LaneMeta {
  /** InstanceInfo.version verbatim; null/undefined == unknown (never
   *  inferred from a failed probe — the probe itself stays honest). */
  version: string | null | undefined;
  /** >=1 worker tool row names a declaring WRITE tool (positive evidence
   *  only; the capped tools array can never PROVE absence — absence just
   *  falls through to the empty arm). */
  hasWriteCalls: boolean;
}

/** Numeric-triple compare against 0.0.7. Garbage/short versions are
 *  UNKNOWN -> false (the pre-v007 sentence is a claim about the store,
 *  it never rides a guess). */
export function isPreV007Release(version: string | null | undefined): boolean {
  if (!version) return false;
  const m = /^(\d+)\.(\d+)\.(\d+)/.exec(version.trim());
  if (!m) return false;
  const triple = [Number(m[1]), Number(m[2]), Number(m[3])];
  const floor = [0, 0, 7];
  for (let i = 0; i < 3; i++) {
    if (triple[i] !== floor[i]) return triple[i] < floor[i];
  }
  return false; // equal -> the artifact producer ships in this release
}

export function laneState(
  entries: ArtifactEntry[] | undefined | null,
  meta: LaneMeta,
): LaneState {
  if (entries && entries.length > 0) return "data";
  if (isPreV007Release(meta.version)) return "pre-v007";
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
  return index1 > 1 ? `第 ${index1} 筆` : null;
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
    ? "主 worker"
    : `委派 worker ${shortId(occ.worker_id)}`;
  const result = `結果：${artifactResultText(occ.ok)}`;
  if (occ.stage === null || occ.stage === undefined) {
    return `階段未觀察到；由 ${worker} 操作，${result}`;
  }
  const span = opts.spanText && opts.spanText.trim() ? opts.spanText : TIME_MISSING_TEXT;
  return `於 ${occ.stage}（${span}）由 ${worker} 操作，${result}`;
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
  return exhausted ? `已掃描 ${scanned} runs` : `已掃描 ${scanned} runs，未窮盡`;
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
