// runModel — the pure derivation layer behind the v0.0.3.1 blade-4 Run
// Detail redesign. The view renders exactly what these functions return so
// the timeline/timing semantics get vitest coverage without a DOM.
//
// Honesty rules baked in (Global Constraints / Review Focus 5):
//  * No new API fields. RunDetail carries no run-level `ended`, `duration`
//    or `status` — they are DERIVED from `stages` and only when the stage
//    data actually supports it (missing/garbage timestamps -> null, never a
//    guessed clock value).
//  * deriveRunTiming: `ended` exists ONLY when every stage is terminal
//    (done/failed) AND every stage carries a parseable `ended`; a partially
//    finished run gets `partial: true` so the view can say
//    「結束時間：來源未齊全」instead of implying the run never ended.
//  * timelineRows: rows order by parseable stage `started` ascending;
//    stages without a usable `started` append at the end IN STAGE-ARRAY
//    (seq) ORDER, tagged timeMissing — never fake timestamps.

import type { RunDetail, RunStatus, ToolCall } from "./api";
import { shortId } from "./evidence";
import { redactedExcerpt } from "./redact";

export const UNTITLED_STAGE = "Untitled stage";

const TERMINAL: ReadonlySet<RunStatus> = new Set(["done", "failed"]);

function parseMs(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const ms = Date.parse(iso);
  return Number.isNaN(ms) ? null : ms;
}

function fmtDuration(ms: number): string {
  const s = Math.floor(ms / 1000);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m ${s % 60}s`;
  return `${s}s`;
}

export interface RunTiming {
  /** raw ISO passthrough — formatting is the view's job (fmtTime). */
  started: string | null;
  /** derived end: ONLY when all stages terminal AND all stage endeds parse. */
  ended: string | null;
  /** formatted duration, ONLY when both ends exist and ended >= started. */
  durationText: string | null;
  /** stages exist and every stage status is done/failed. */
  allTerminal: boolean;
  /** stages exist and at least one is not terminal -> 來源未齊全 banner. */
  partial: boolean;
}

export function deriveRunTiming(detail: RunDetail): RunTiming {
  const stages = detail.stages;

  // started: run-level value when parseable, else the earliest parseable
  // stage start — always as the ORIGINAL ISO string (no Date laundering).
  let started: string | null = null;
  let startedMs = parseMs(detail.started);
  if (startedMs !== null) {
    started = detail.started;
  } else {
    let best: number | null = null;
    for (const s of stages) {
      const ms = parseMs(s.started);
      if (ms !== null && (best === null || ms < best)) {
        best = ms;
        started = s.started;
      }
    }
    startedMs = best;
  }

  const hasStages = stages.length > 0;
  const allTerminal = hasStages && stages.every((s) => TERMINAL.has(s.status));
  // ended = latest stage ended, but ONLY if the derivation is complete
  const endedMs = allTerminal && stages.every((s) => parseMs(s.ended) !== null)
    ? Math.max(...stages.map((s) => parseMs(s.ended)!))
    : null;

  return {
    started,
    ended: endedMs !== null ? rawOf(stages, endedMs) : null,
    durationText:
      startedMs !== null && endedMs !== null && endedMs >= startedMs
        ? fmtDuration(endedMs - startedMs)
        : null,
    allTerminal,
    partial: hasStages && !allTerminal,
  };
}

// raw passthrough helper: keep the ORIGINAL ISO string of the stage holding
// the max-ended moment (no Date round-trip normalization).
function rawOf(stages: RunDetail["stages"], ms: number): string | null {
  for (let i = stages.length - 1; i >= 0; i--) {
    if (parseMs(stages[i].ended) === ms) return stages[i].ended;
  }
  return null;
}

/** run-level status projected from stage statuses (no API field exists). */
export function deriveRunStatus(detail: RunDetail): RunStatus {
  const stages = detail.stages;
  if (stages.length === 0) return "unknown";
  if (stages.some((s) => s.status === "failed")) return "failed";
  if (stages.some((s) => s.status === "running")) return "running";
  if (stages.every((s) => s.status === "done")) return "done";
  return "unknown";
}

export interface TimelineRow {
  /** stable React key (stage index + name). */
  key: string;
  /** original position in detail.stages (seq order for the missing-time bucket). */
  seq: number;
  /** stage name verbatim; fallback: worker short session id; else （未命名階段）. */
  label: string;
  kind: string; // stage.kind verbatim — the backend labels, we don't rename
  status: RunStatus;
  started: string | null; // raw passthrough (garbage stays visible)
  ended: string | null;
  /** true when `started` is missing/unparseable -> view tags 時間未提供. */
  timeMissing: boolean;
  model: string | null;
  sessionId: string | null;
  goalExcerpt: string | null;
  /** worker tool calls (the activity layer of the timeline) — may be empty. */
  activities: ToolCall[];
  toolsTotal: number;
  /** true when the returned array is shorter than tools_total (capped). */
  toolsTruncated: boolean;
}

const GOAL_EXCERPT_LEN = 80;

export function timelineRows(detail: RunDetail): TimelineRow[] {
  const rows: TimelineRow[] = detail.stages.map((s, i) => {
    const w = s.worker;
    const label = s.name?.trim()
      || (w?.session_id ? `worker ${shortId(w.session_id)}` : UNTITLED_STAGE);
    const goal = w?.goal?.trim();
    // CF-T4.1 (v0.0.3.2 T3 carry): redact-BEFORE-slice — the old raw
    // `goal.slice(0, GOAL_EXCERPT_LEN)` let the 80-char cut land mid-token
    // and render the credential remnant unmasked. Ellipsis semantics keep
    // the ORIGINAL-length `truncated` flag (redact.ts rule).
    const excerpt = goal ? redactedExcerpt(goal, GOAL_EXCERPT_LEN) : null;
    return {
      key: `${i}:${s.name}`,
      seq: i,
      label,
      kind: s.kind,
      status: s.status,
      started: s.started,
      ended: s.ended,
      timeMissing: parseMs(s.started) === null,
      model: w?.model ?? null,
      sessionId: w?.session_id ?? null,
      goalExcerpt: excerpt ? excerpt.text + (excerpt.truncated ? "…" : "") : null,
      activities: w?.tools ?? [],
      toolsTotal: w?.tools_total ?? 0,
      toolsTruncated: Boolean(w) && (w!.tools.length < w!.tools_total),
    };
  });

  const timed = rows.filter((r) => parseMs(r.started) !== null);
  const untimed = rows.filter((r) => parseMs(r.started) === null); // filter keeps seq order
  timed.sort((a, b) => {
    const d = parseMs(a.started)! - parseMs(b.started)!;
    return d !== 0 ? d : a.seq - b.seq; // same instant -> stage order wins
  });
  return [...timed, ...untimed];
}

// ============================ v0.0.8 R4 — zone-2 two-track timeline (pure)
// The geometry view renders EXACTLY this model. The two iron laws the model
// carries (brief §6 zone 2 / ruling A discipline):
//  * width = elapsed — percentages derive ONLY from the stage `started` /
//    `ended` values already on the wire (and the deriveRunTiming window).
//    Nothing is interpolated, no duration is invented;
//  * a stage whose start cannot be parsed is NOT placed on the time axis —
//    it lands in the sequence-ordered even-spread bucket, tagged
//    timeMissing (same discipline as timelineRows' missing-time bucket and
//    artifactsModel's even spread). A stage with a start but NO end rides
//    open-ended to the window end — the segment says so in its title.
//    F-R4-R1 fix (v0.0.8 R5): open-ended means ended == null ONLY. A stage
//    whose end is PRESENT but not after its start is a measured fact
//    about the span, not an absent end: end == start is a MEASURED ZERO,
//    end BEFORE start is INVALID (§7.1 three-ledger law, V-T carry N-3) —
//    both land as a tick at the TRUE left (the view's sliver floor makes
//    them paintable), never "to the window end" — that face belongs solely
//    to still-running stages and a zero-span bar must not impersonate it
//    (the bar's own caption law: width = elapsed).

export interface TrackSegment {
  key: string;        // TimelineRow key (stable React key + filter identity)
  label: string;      // TimelineRow label verbatim
  kind: string;       // stage.kind verbatim
  status: RunStatus;
  sessionId: string | null; // worker.session_id == the events' trace.worker_id carrier
  started: string | null;   // raw ISO passthrough
  ended: string | null;
  leftPct: number;    // 0..100 (open-ended segments may run to the window edge)
  widthPct: number;   // >= 0; the VIEW applies the visual sliver floor, the model keeps the fact
  placeable: boolean; // false == position comes from ORDER, not timestamps
  timeMissing: boolean;
  openEnded: boolean; // start parsed, ended NULL -> extends to window end
  zeroSpan: boolean;  // F-R4-R1 + V-T (N-3): ended PRESENT and EXACTLY on
                      // the start — a MEASURED zero: a TICK at leftPct,
                      // widthPct 0, never open-ended, never negative.
  invalidSpan: boolean; // V-T §7.1 law (carry N-3): ended PRESENT but
                      // chronologically BEFORE the start (clock skew, or a
                      // mixed-offset raw-lex span) — INVALID: no span is
                      // claimed. It holds the TRUE start position as a
                      // tick like the zero face, but is a SEPARATE ledger
                      // (missing ≠ 0 ≠ invalid) and the title says why.
}

export interface RunTrack {
  /** run window from deriveRunTiming (started) + the max parseable stage end.
   *  null == no usable window: every segment falls into the even-spread face. */
  totalMs: number | null;
  start: string | null; // raw ISO passthrough
  end: string | null;   // raw ISO passthrough (window edge used for placement)
  endProven: boolean;   // true == deriveRunTiming could prove a terminal end
}

export interface TimelineTrack {
  run: RunTrack;
  segments: TrackSegment[];
}

export function timelineTrack(detail: RunDetail): TimelineTrack {
  const timing = deriveRunTiming(detail);
  const rows = timelineRows(detail);
  const winStart = parseMs(timing.started);
  // window end for PLACEMENT: the proven terminal end when deriveRunTiming
  // can name it, else the max parseable stage end (still a real timestamp,
  // just not a "the run ended" claim). Never a guessed clock value.
  let winEnd = parseMs(timing.ended);
  if (winEnd === null) {
    for (const s of detail.stages) {
      const e = parseMs(s.ended);
      if (e !== null && (winEnd === null || e > winEnd)) winEnd = e;
    }
  }
  // include starts too: a stage may have ended later than any `ended`… no:
  // winEnd must cover every segment start, or a 0..negative width would
  // silently clip a fact — widen honestly to the latest start when needed.
  for (const s of detail.stages) {
    const t = parseMs(s.started);
    if (t !== null && (winEnd === null || t > winEnd)) winEnd = t;
  }
  const totalMs = winStart !== null && winEnd !== null && winEnd > winStart
    ? winEnd - winStart
    : null;

  const unplaceable = rows.filter((r) => parseMs(r.started) === null);
  let unIdx = 0;
  let seqIdx = 0; // no-window face: order-based slot over ALL rows
  const segments: TrackSegment[] = rows.map((r) => {
    const s = parseMs(r.started);
    const e = parseMs(r.ended);
    const base = {
      key: r.key, label: r.label, kind: r.kind, status: r.status,
      sessionId: r.sessionId, started: r.started, ended: r.ended,
    };
    if (s === null || totalMs === null) {
      // no parseable start (or no usable window at all): sequence spread.
      const n = totalMs === null ? Math.max(rows.length, 1) : Math.max(unplaceable.length, 1);
      const i = totalMs === null ? seqIdx++ : unIdx++;
      const slot = (100 / n) * 0.92;
      return {
        ...base,
        leftPct: i * (100 / n),
        widthPct: slot,
        placeable: false,
        timeMissing: totalMs === null ? r.timeMissing : true,
        openEnded: false,
        zeroSpan: false,
        invalidSpan: false,
      };
    }
    const left = ((s - winStart!) / totalMs) * 100;
    // F-R4-R1 (R5 fix) + v0.0.8 V-T (N-3, design §7.1): open-ended ==
    // ended NULL, full stop. A present end that does not clear the start
    // never stretches to the window end (that would claim "still running
    // to here") and never carries a width. The §7.1 three-ledger law
    // splits the two faces: end == start is a MEASURED ZERO (a real
    // observation at clock resolution); end BEFORE start is INVALID
    // (clock skew / mixed-offset raw-lex spans — steps.py carries the
    // contract's raw stamps) — position from the true start, NO span
    // claim, and the title says which ledger it rides.
    const openEnded = e === null;
    const zeroSpan = e !== null && e === s;
    const invalidSpan = e !== null && e < s;
    const right = openEnded
      ? 100
      : zeroSpan || invalidSpan
        ? left
        : Math.min(((e! - winStart!) / totalMs) * 100, 100);
    return {
      ...base,
      leftPct: clamp0(left),
      widthPct: clamp0(right - left),
      placeable: true,
      timeMissing: false,
      openEnded,
      zeroSpan,
      invalidSpan,
    };
  });
  return {
    run: {
      totalMs,
      start: timing.started,
      end: timing.ended,
      endProven: timing.ended !== null,
    },
    segments,
  };
}

// index helpers kept local: even-spread slots are counters, geometry math is
// done once in timelineTrack above.
function clamp0(v: number): number { return v < 0 ? 0 : v > 100 ? 100 : v; }

// ------------------------------------------------- label-row packing (pure)
// Stage spans may OVERLAP in time (the root worker spans the whole run; the
// delegated workers nest inside it — a backend FACT, never smoothed away).
// Labels under the track therefore pack into ROWS: labels are processed in
// LEFT-ASCENDING order (timelineRows' ordering) and each takes the first
// row whose current right edge clears the new box's left edge by the 3%
// gutter. Pure and deterministic — the collision-free guarantee is
// model-computable (vitest), and the view places top = row * 14px.
export function assignLabelRows(segments: TrackSegment[]): number[] {
  const GUTTER = 1.5; // percent shaved off each label box's right edge — the
  //                     whitespace rhythm; also what makes touching spans
  //                     pack on the SAME row instead of stacking.
  const rightEdges: number[] = []; // per-row current right extent
  return segments.map((seg) => {
    const left = seg.leftPct;
    const right = left + Math.max(Math.max(seg.widthPct, 1.2) - GUTTER, 0.6);
    for (let i = 0; i < rightEdges.length; i++) {
      if (left >= rightEdges[i]) {
        rightEdges[i] = right;
        return i;
      }
    }
    rightEdges.push(right);
    return rightEdges.length - 1;
  });
}

// ------------------------------------------------- zone-3 kind density law
// tool-plane kinds ride ONE compact line (the mock's dense rows); message /
// status / milestone kinds BREATHE (two-line face). A prefix test on the
// canonical kind string — kinds render VERBATIM regardless of density.
export type EventDensity = "compact" | "full";
export function eventDensity(kind: string): EventDensity {
  return kind.startsWith("tool") ? "compact" : "full";
}

// ------------------------------------------------ zone-2 -> zone-3 filter
// The ONLY honest stage->event carrier on the wire is the worker id: the
// backend builds RunStage.worker.session_id from the SAME trace.worker_id
// that stamps every canonical event (query.py stage projection: "the
// contract's one session_id", root worker == run_id). No client-side time
// guessing, no text similarity: a stage without a session id CANNOT narrow
// the stream and the view says so.
export function eventMatchesStage(
  e: { trace?: { worker_id?: string | null } },
  row: Pick<TimelineRow, "sessionId">,
): boolean {
  return Boolean(row.sessionId) && e.trace?.worker_id === row.sessionId;
}

export interface StageFilterTally {
  matched: number;
  otherWorker: number;   // loaded events carrying a DIFFERENT worker
  noCarrier: number;     // loaded events without any worker carrier
}
/** Honesty tally for the filter banner: counts the LOADED pages only — the
 *  pagination walk is unchanged, so the copy must never claim the whole
 *  stream is shaped this way. */
export function stageFilterTally(
  events: { trace?: { worker_id?: string | null } }[],
  row: Pick<TimelineRow, "sessionId">,
): StageFilterTally {
  const t: StageFilterTally = { matched: 0, otherWorker: 0, noCarrier: 0 };
  for (const e of events) {
    if (!e.trace?.worker_id) t.noCarrier += 1;
    else if (e.trace.worker_id === row.sessionId) t.matched += 1;
    else t.otherWorker += 1;
  }
  return t;
}

// ============== v0.0.8 V2 — zone-6 raw-event filters + zone-1 facets (pure)
// The Raw Events zone narrows the LOADED pages client-side (the cursor
// pagination walk is untouched). The search text covers ONLY the identity
// fields the row face already surfaces: kind verbatim, payload.name,
// payload.status (verbatim when present), seq as digits, source.raw_ref.
// occurred_at is deliberately NOT searched: the F-R4-R2 discipline extends
// to the search box — a filter that can quietly read the clock could hide
// a time-window narrowing behind free text. No text similarity, no
// derivation: substring / equality over shipped fields.
export interface RawEventFilter {
  query: string;     // case-insensitive substring; "" disables the text pass
  kind: string;      // verbatim equality; "" == all kinds
  workerId: string;  // exact trace.worker_id equality; "" == all workers
}

export function eventSearchText(
  e: { seq: number; kind: string; payload: Record<string, unknown>;
       source: { raw_ref: string } },
): string {
  const name = typeof e.payload.name === "string" ? e.payload.name : "";
  const status = typeof e.payload.status === "string" ? e.payload.status : "";
  return `${e.kind} ${name} ${status} seq ${e.seq} ${e.source.raw_ref}`.toLowerCase();
}

export function filterRawEvents<
  T extends { seq: number; kind: string; payload: Record<string, unknown>;
              source: { raw_ref: string }; trace?: { worker_id?: string | null } },
>(events: T[], f: RawEventFilter): T[] {
  const q = f.query.trim().toLowerCase();
  return events.filter((e) => {
    if (f.kind !== "" && e.kind !== f.kind) return false;
    if (f.workerId !== "" && e.trace?.worker_id !== f.workerId) return false;
    if (q !== "" && !eventSearchText(e).includes(q)) return false;
    return true;
  });
}

/** v2-review MEDIUM-1: the rows VISIBLY carry timestamps but F-R4-R2 keeps
 *  the clock out of the searchable fields — a clock-shaped query therefore
 *  lands on a zero-hit state that reads like a broken search. This pure
 *  string probe (no time parsing, no clock arithmetic — a regex over the
 *  typed text only) lets the zero-hit copy say so explicitly. */
export function queryLooksLikeClock(query: string): boolean {
  return /\d{1,2}:\d{2}/.test(query);
}

/** Dropdown option set: the DISTINCT kinds of the loaded events, verbatim,
 *  sorted for a stable list (a display convention, not a derivation). */
export function distinctEventKinds(events: readonly { kind: string }[]): string[] {
  return [...new Set(events.map((e) => e.kind))].sort();
}
/** DISTINCT worker ids carried by the loaded events (events without the
 *  carrier simply never match a worker selection — no attribution is
 *  invented for them, the same iron law as eventMatchesStage). */
export function distinctEventWorkers(
  events: readonly { trace?: { worker_id?: string | null } }[],
): string[] {
  const ids = new Set<string>();
  for (const e of events) if (e.trace?.worker_id) ids.add(e.trace.worker_id);
  return [...ids];
}

// Zone-1 overview facets: direct reads of shipped fields, de-duplicated by
// insertion order — no arithmetic, no inference. An EMPTY result is the
// honest-absent signal the view renders with the established wording.
export function runLevelModels(detail: RunDetail): string[] {
  return [...new Set(
    detail.stages.map((s) => s.worker?.model).filter((m): m is string => Boolean(m)),
  )];
}
export interface RunWorkerRoster {
  ids: string[];         // distinct worker session ids on the wire
  recordedOn: number;    // stages that carry a session id
  totalStages: number;   // all stages — the honesty denominator (缺 on stages)
}
export function runLevelWorkers(detail: RunDetail): RunWorkerRoster {
  const ids = new Set<string>();
  let recordedOn = 0;
  for (const s of detail.stages) {
    const id = s.worker?.session_id;
    if (id) { ids.add(id); recordedOn += 1; }
  }
  return { ids: [...ids], recordedOn, totalStages: detail.stages.length };
}
/** Distinct non-empty worker goals (wire field). 0 == absent -> honest
 *  line; 1 == the run's task goal; >1 == per-stage goals, never collapsed
 *  into one "the goal" claim. */
export function runLevelGoals(detail: RunDetail): string[] {
  return [...new Set(
    detail.stages.map((s) => s.worker?.goal?.trim()).filter((g): g is string => Boolean(g)),
  )];
}

// v0.0.10 M9 (owner ruling 2026-12-07 「Relations左邊也太空，把relations做成
// 能fold起來」): the Relations facet's disclosure rule, pure. An EMPTY
// relations face defaults FOLDED — that is exactly the dead-space case the
// ruling targets; a face WITH facts defaults OPEN (no law says hide
// facts). The summary line is the house TASK-style copy law: EN, no
// parentheses, the established honest zero-state word rides when empty —
// the full explanatory sentence stays with the expanded body, one Enter
// away. The view owns the folded/expanded STATE (user-controlled); this
// function states only the FIRST-PAINT rule.
export interface RelationsDisclosure { open: boolean; summary: string }
export function relationsDisclosure(edgeCount: number): RelationsDisclosure {
  return edgeCount === 0
    ? { open: false, summary: "Relations — No relations observed" }
    : {
        open: true,
        summary: `Relations — ${edgeCount} edge${edgeCount === 1 ? "" : "s"} observed`,
      };
}
