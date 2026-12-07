// vitest: runModel — the pure derivation layer behind the v0.0.3.1 blade-4
// Run Detail redesign (Step-1 red tests). No DOM, no new API fields: every
// value derives from the frozen RunDetail shape (Review Focus 5) — run-level
// ended/duration/status are NOT in the API and are derived from `stages`,
// never invented (missing -> null -> the view renders the honest fallback).

import { describe, it, expect } from "vitest";
import { deriveRunTiming, deriveRunStatus, distinctEventKinds,
  distinctEventWorkers, eventSearchText, filterRawEvents, queryLooksLikeClock,
  relationsDisclosure, runLevelGoals,
  runLevelModels, runLevelWorkers, timelineRows } from "./runModel";
import { HONESTY_SENTENCE } from "./views/InterpretationPanel";
import { shortId } from "./evidence";
import type { RunDetail, RunStage, RunWorker, ToolCall } from "./api";

const tool = (over: Partial<ToolCall> = {}): ToolCall => ({
  name: "read_file",
  ok: true,
  ts: "2026-12-01T02:05:00Z",
  args: '{"path":"a.py"}',
  ...over,
});

const stage = (over: Partial<RunStage> = {}): RunStage => ({
  name: "main",
  kind: "other",
  status: "done",
  started: "2026-12-01T02:00:00Z",
  ended: "2026-12-01T02:10:00Z",
  worker: null,
  ...over,
});

const detail = (over: Partial<RunDetail> = {}): RunDetail => ({
  run_id: "run-abc-123",
  title: "重构支付模块",
  started: "2026-12-01T02:00:00Z",
  methodology: "superpowers",
  stages: [stage()],
  ...over,
});

describe("deriveRunTiming — ended only when ALL stages are terminal", () => {
  it("all stages done: ended = latest stage ended, duration derived", () => {
    const t = deriveRunTiming(detail({
      stages: [
        stage({ started: "2026-12-01T02:00:00Z", ended: "2026-12-01T02:04:00Z" }),
        stage({ started: "2026-12-01T02:04:00Z", ended: "2026-12-01T02:06:05Z" }),
      ],
    }));
    expect(t.started).toBe("2026-12-01T02:00:00Z");
    expect(t.ended).toBe("2026-12-01T02:06:05Z"); // max, not first
    expect(t.durationText).toBe("6m 5s");
    expect(t.allTerminal).toBe(true);
    expect(t.partial).toBe(false);
  });

  it("one stage running -> no ended, partial flag (view shows 來源未齊全)", () => {
    const t = deriveRunTiming(detail({
      stages: [
        stage(),
        stage({ status: "running", ended: null }),
      ],
    }));
    expect(t.ended).toBeNull();
    expect(t.durationText).toBeNull();
    expect(t.allTerminal).toBe(false);
    expect(t.partial).toBe(true);
  });

  it("failed is terminal (run can end honestly on a failure)", () => {
    const t = deriveRunTiming(detail({
      stages: [stage(), stage({ status: "failed", ended: "2026-12-01T02:20:00Z" })],
    }));
    expect(t.ended).toBe("2026-12-01T02:20:00Z");
    expect(t.allTerminal).toBe(true);
  });

  it("terminal stage WITHOUT an ended timestamp -> ended null, not a guess", () => {
    const t = deriveRunTiming(detail({
      stages: [stage({ ended: null })],
    }));
    expect(t.ended).toBeNull();
    expect(t.durationText).toBeNull();
    expect(t.allTerminal).toBe(true); // statuses ARE all terminal
    expect(t.partial).toBe(false);
  });

  it("garbage timestamps never produce a fake duration", () => {
    const t = deriveRunTiming(detail({
      started: "not-a-date",
      stages: [stage({ started: "garbage", ended: "2026-12-01T02:10:00Z" })],
    }));
    // run-level started unparseable -> fall back to stage starts; garbage too -> null
    expect(t.started).toBeNull();
    expect(t.durationText).toBeNull();
    expect(t.ended).toBe("2026-12-01T02:10:00Z"); // stage ended is valid, all terminal
  });

  it("clock-skew (ended before started) -> duration suppressed", () => {
    const t = deriveRunTiming(detail({
      started: "2026-12-01T05:00:00Z",
      stages: [stage({ started: "2026-12-01T02:00:00Z", ended: "2026-12-01T02:10:00Z" })],
    }));
    expect(t.durationText).toBeNull();
  });

  it("no stages at all -> everything null, no partial claim", () => {
    const t = deriveRunTiming(detail({ stages: [] }));
    expect(t.started).toBe("2026-12-01T02:00:00Z"); // run-level still passes through
    expect(t.ended).toBeNull();
    expect(t.durationText).toBeNull();
    expect(t.allTerminal).toBe(false);
    expect(t.partial).toBe(false);
  });
});

describe("deriveRunStatus — run status projected from stages only", () => {
  it("all done -> done; any failed -> failed; any running -> running", () => {
    expect(deriveRunStatus(detail({ stages: [stage(), stage()] }))).toBe("done");
    expect(deriveRunStatus(detail({ stages: [stage(), stage({ status: "failed", ended: null })] }))).toBe("failed");
    expect(deriveRunStatus(detail({ stages: [stage({ status: "running", ended: null }), stage({ status: "failed", ended: null })] }))).toBe("failed");
    expect(deriveRunStatus(detail({ stages: [stage(), stage({ status: "running", ended: null })] }))).toBe("running");
  });

  it("no stages or only-unknown stages -> unknown (never invented)", () => {
    expect(deriveRunStatus(detail({ stages: [] }))).toBe("unknown");
    expect(deriveRunStatus(detail({ stages: [stage({ status: "unknown" })] }))).toBe("unknown");
  });
});

describe("timelineRows — ordering, missing-time bucket, stage/activity layers", () => {
  it("orders rows by parseable started ascending", () => {
    const rows = timelineRows(detail({
      stages: [
        stage({ name: "c", started: "2026-12-01T03:00:00Z" }),
        stage({ name: "a", started: "2026-12-01T01:00:00Z" }),
        stage({ name: "b", started: "2026-12-01T02:00:00Z" }),
      ],
    }));
    expect(rows.map((r) => r.label)).toEqual(["a", "b", "c"]);
    expect(rows.every((r) => !r.timeMissing)).toBe(true);
  });

  it("stages without started (null or garbage) append at the end IN SEQ order, tagged Time not provided", () => {
    const rows = timelineRows(detail({
      stages: [
        stage({ name: "late1", started: null }),
        stage({ name: "first", started: "2026-12-01T01:00:00Z" }),
        stage({ name: "late2", started: "garbage" }),
        stage({ name: "late0", started: null }),
      ],
    }));
    // missing/garbage-started rows append AT THE END, in stage-array (seq) order
    expect(rows.map((r) => r.label)).toEqual(["first", "late1", "late2", "late0"]);
    expect(rows[0].timeMissing).toBe(false);
    expect(rows.slice(1).map((r) => r.timeMissing)).toEqual([true, true, true]);
    expect(rows.slice(1).map((r) => r.seq)).toEqual([0, 2, 3]);
    // started passes the raw value through (garbage stays visible, not laundered)
    expect(rows[2].started).toBe("garbage");
  });

  it("separates stage rows from worker activity rows", () => {
    const rows = timelineRows(detail({
      stages: [
        stage({
          name: "review",
          worker: {
            session_id: "sess-9f8e7d6c5b4a",
            model: "claude-x",
            goal: "逐行審查支付重構 diff，找出金額計算與併發風險",
            summary: null,
            tools: [tool(), tool({ name: "patch", ok: false })],
            status: "done",
            tools_total: 12,
          },
        }),
        stage({ name: "main", worker: null }),
      ],
    }));
    const review = rows.find((r) => r.label === "review")!;
    expect(review.activities).toHaveLength(2);          // stage row != activity rows
    expect(review.toolsTotal).toBe(12);                  // full count, not array length
    expect(review.toolsTruncated).toBe(true);            // honesty flag for the view
    expect(review.model).toBe("claude-x");
    expect(review.goalExcerpt).toContain("逐行審查");
    expect(review.sessionId).toBe("sess-9f8e7d6c5b4a");
    const main = rows.find((r) => r.label === "main")!;
    expect(main.activities).toEqual([]);
    expect(main.toolsTruncated).toBe(false);
  });

  it("unnamed stage falls back to the worker short session id — never a fabricated name", () => {
    const rows = timelineRows(detail({
      stages: [stage({
        name: "",
        worker: { session_id: "sess-abcdef0123456789", model: null, goal: null, summary: null, tools: [], status: "running", tools_total: 0 },
      })],
    }));
    expect(rows[0].label).toBe("worker " + shortId("sess-abcdef0123456789")); // shortId form, no invented stage word
    expect(rows[0].goalExcerpt).toBeNull();
    expect(rows[0].model).toBeNull();
  });

  it("stage with neither name nor worker renders the untitled-stage fallback", () => {
    const rows = timelineRows(detail({ stages: [stage({ name: "", worker: null })] }));
    expect(rows[0].label).toBe("Untitled stage");
  });

  it("row count always equals stage count (append-only bucket adds nothing)", () => {
    const d = detail({
      stages: [stage({ started: null }), stage({ started: "2026-12-01T01:00:00Z" })],
    });
    expect(timelineRows(d)).toHaveLength(2);
  });
});

// Fix round (task-4-review F1+F3): the pinned honesty sentence is customer-fixed
// brief-verbatim copy. Pin the literal AND its script so a reintroduced
// simplified glyph (证/观/显/来/录) fails loudly, not in review. The class lists
// ONLY simplified-only chars — 察/源 are shared with traditional (觀察/來源)
// and would false-positive.
describe("HONESTY_SENTENCE (pinned brief copy)", () => {
  it("matches the brief verbatim and carries no simplified glyphs", () => {
    expect(HONESTY_SENTENCE).toBe("Observing a skill or an event does not prove full adherence to the methodology");
    expect(HONESTY_SENTENCE).not.toMatch(/[证观显来录]/);
  });
});

// CF-T4.1 (v0.0.3.2 T3 carry): goalExcerpt must be redact-BEFORE-slice
// (redactedExcerpt(goal, GOAL_EXCERPT_LEN)) — the old raw slice let the
// 80-char cut land mid-token and render the credential remnant unmasked.
describe("CF-T4.1 timelineRows.goalExcerpt masks before slicing", () => {
  const MID = "Kj3mZq8WrT5nBv7X"; // 16 chars of unmistakable token body
  // EXACTLY ghp_ + 36 alphanumerics (the github-pat rule shape).
  const TOKEN = "ghp_" + ("Ab1" + MID + "Cd9Ef2Gh3Ij4Kl5Mn6Op7Q").slice(0, 36);
  if (TOKEN.length !== 40) throw new Error("test fixture must be ghp_+36");

  it("token crossing the 80-char cut leaks ZERO body chars (red-first)", () => {
    const goal = "x".repeat(56) + " " + TOKEN + " tail prose after the cut window";
    const rows = timelineRows(detail({
      stages: [stage({ worker: { session_id: "s1", model: null, goal, summary: null, tools: [], status: "done", tools_total: 0 } })],
    }));
    const excerpt = rows[0].goalExcerpt!;
    expect(excerpt).not.toContain(MID);
    // slice(0,80) of the RAW string exposes token body chars 4..19 —
    // this exact assertion is RED before the redactedExcerpt fix:
    expect(excerpt).not.toContain(TOKEN.slice(4, 14));
    expect(excerpt).not.toContain(TOKEN.slice(9));
  });

  it("token starting at char 79: excerpt body shows zero of it", () => {
    const goal = "y".repeat(78) + " " + TOKEN;
    const rows = timelineRows(detail({
      stages: [stage({ worker: { session_id: "s1", model: null, goal, summary: null, tools: [], status: "done", tools_total: 0 } })],
    }));
    const excerpt = rows[0].goalExcerpt!;
    expect(excerpt).not.toContain(MID);
    expect(excerpt).not.toContain(TOKEN.slice(4, 36));
  });

  it("plain prose goal is untouched apart from the window (no over-mask)", () => {
    const goal = "重構支付模組，拆出金流服務層。".repeat(6); // 96 chars
    const rows = timelineRows(detail({
      stages: [stage({ worker: { session_id: "s1", model: null, goal, summary: null, tools: [], status: "done", tools_total: 0 } })],
    }));
    expect(rows[0].goalExcerpt).toBe(goal.slice(0, 80) + "…");
  });
});

// ====================================================== v0.0.8 R4 — zone 2/3
// The two-track geometry model, the kind-density law and the stage->event
// filter carrier (brief §6 zone 2: 'stage click filters zone-3 events';
// the ONLY honest carrier on the wire is the worker id: query.py builds
// RunStage.worker.session_id from the same _worker_groups wid that stamps
// every canonical event's trace.worker_id — no stage_id, no time bucket,
// no text similarity).
import { assignLabelRows, timelineTrack, eventDensity, eventMatchesStage, stageFilterTally, type TrackSegment } from "./runModel";

describe("timelineTrack — proportional geometry, timestamps-only derivation", () => {
  const ISO = "2026-12-01T";
  const at = (hhmmss: string) => `${ISO}${hhmmss}Z`;

  it("done stages map start/end to left/width percentages over the run window", () => {
    const t = timelineTrack(detail({
      started: at("02:00:00"),
      stages: [
        stage({ started: at("02:00:00"), ended: at("02:04:00") }),
        stage({ started: at("02:04:00"), ended: at("02:06:05") }),
      ],
    }));
    expect(t.run.totalMs).toBe(365_000);
    expect(t.run.endProven).toBe(true);
    expect(t.segments[0].leftPct).toBeCloseTo(0, 6);
    expect(t.segments[0].widthPct).toBeCloseTo(240_000 / 365_000 * 100, 6);
    expect(t.segments[1].leftPct).toBeCloseTo(240_000 / 365_000 * 100, 6);
    expect(t.segments[1].widthPct).toBeCloseTo(125_000 / 365_000 * 100, 6);
    for (const s of t.segments) {
      expect(s.placeable).toBe(true);
      expect(s.leftPct).toBeGreaterThanOrEqual(0);
      expect(s.leftPct + s.widthPct).toBeLessThanOrEqual(100 + 1e-9);
    }
  });

  it("MUTATION ARM: a stage started at 50% of the window lands at 50%", () => {
    const t = timelineTrack(detail({
      started: at("02:00:00"),
      stages: [stage({ started: at("02:05:00"), ended: at("02:10:00") })],
    }));
    expect(t.segments[0].leftPct).toBeCloseTo(50, 6);
    expect(t.segments[0].widthPct).toBeCloseTo(50, 6);
  });

  it("unparseable start -> NOT placed by time: sequence-even spread + timeMissing", () => {
    const t = timelineTrack(detail({
      stages: [
        stage({ started: "not-a-time", ended: null }),
        stage({ started: at("02:00:00"), ended: at("02:10:00") }),
      ],
    }));
    const junk = t.segments.find((s) => s.timeMissing)!;
    expect(junk.placeable).toBe(false);
    expect(junk.leftPct).toBeGreaterThanOrEqual(0);
    expect(junk.leftPct + junk.widthPct).toBeLessThanOrEqual(100 + 1e-9);
    expect(junk.label).toBeTruthy(); // the label/tooltip carrier survives the unplaced face
  });

  it("started without an end rides OPEN-ENDED to the window edge, never a fake end", () => {
    const t = timelineTrack(detail({
      started: at("02:00:00"),
      stages: [
        stage({ started: at("02:00:00"), ended: at("02:10:00") }),
        stage({ status: "running", started: at("02:05:00"), ended: null }),
      ],
    }));
    const open = t.segments.find((s) => s.openEnded)!;
    expect(open.leftPct).toBeCloseTo(50, 6);
    expect(open.leftPct + open.widthPct).toBeCloseTo(100, 6);
    expect(open.ended).toBeNull(); // the absence rides through untouched
  });

  it("no usable window at all: sequence-order spread, flagged, nothing invented", () => {
    const t = timelineTrack(detail({
      started: null,
      stages: [
        stage({ started: "junk", ended: null }),
        stage({ started: "junk2", ended: null }),
      ],
    }));
    expect(t.run.totalMs).toBeNull();
    expect(t.segments.every((s) => !s.placeable)).toBe(true);
    expect(t.segments[1].leftPct).toBeGreaterThan(t.segments[0].leftPct);
  });

  it("zero-span stage (started == ended) is a TICK at the true left, never open-ended (F-R4-R1)", () => {
    // The F-R4-R1 face: a PROVEN zero duration must not render "to the
    // window end" — that claim belongs to ended == null. MUTATION ARM:
    // restoring `openEnded = e === null || e <= s` makes BOTH segments
    // below stretch to the edge (leftPct+widthPct == 100, openEnded true)
    // and this test reddens.
    const t = timelineTrack(detail({
      started: at("02:00:00"),
      stages: [
        stage({ started: at("02:00:00"), ended: at("02:10:00") }),
        stage({ started: at("02:05:00"), ended: at("02:05:00") }), // mid-window tick
        stage({ status: "running", started: at("02:07:00"), ended: null }), // the ONLY open-ended one
      ],
    }));
    expect(t.segments.filter((s) => s.openEnded).map((s) => s.label)).toHaveLength(1);
    const open = t.segments.find((s) => s.openEnded)!;
    expect(open.ended).toBeNull();
    const tick = t.segments.find((s) => s.zeroSpan)!;
    expect(tick.openEnded).toBe(false);
    expect(tick.placeable).toBe(true);
    expect(tick.leftPct).toBeCloseTo(50, 6);
    expect(tick.widthPct).toBe(0); // the model keeps the fact; the view floors it
    // start-of-window zero span: the stretch-to-edge mutation is UNMASKED
    // here (left 0 + width 100 == the old face), so the tick must hold
    // width 0 at left 0 — visually distinct from a running-to-end bar.
    const t2 = timelineTrack(detail({
      started: at("02:00:00"),
      stages: [
        stage({ started: at("02:00:00"), ended: at("02:00:00") }),
        stage({ started: at("02:00:00"), ended: at("02:10:00") }),
      ],
    }));
    const tick2 = t2.segments.find((s) => s.zeroSpan)!;
    expect(tick2.openEnded).toBe(false);
    expect(tick2.leftPct).toBeCloseTo(0, 6);
    expect(tick2.widthPct).toBe(0);
  });

  it("negative span (skewed end before start): INVALID tick, never zero, never open-ended (V-T N-3)", () => {
    // RENEWED (was "a zero tick ... zeroSpan"): §7.1 three-ledger law —
    // missing ≠ 0 ≠ INVALID. The R4 face drew a skew as a measured zero;
    // the owner law (V1 §7.1, N-3 hand-off executed by V-T) splits the
    // ledgers: a skewed end is its OWN face (invalidSpan) at the TRUE
    // start position, claiming NO duration. Geometry stays a zero-width
    // tick (clamp law: no negative width rides the wire of the view);
    // what changed is the ASSERTION — the segment no longer says "this
    // span measured zero".
    const t = timelineTrack(detail({
      started: at("02:00:00"),
      stages: [
        stage({ started: at("02:00:00"), ended: at("02:10:00") }),
        stage({ started: at("02:05:00"), ended: at("02:03:00") }), // clock skew
      ],
    }));
    const skew = t.segments.find((s) => s.invalidSpan)!;
    expect(skew.zeroSpan).toBe(false);   // the zero ledger is NOT borrowed
    expect(skew.openEnded).toBe(false);
    expect(skew.widthPct).toBe(0);       // clamp law: negative never rides
    expect(skew.leftPct).toBeCloseTo(50, 6); // the TRUE start holds the position
    expect(skew.ended).not.toBeNull();   // the raw fact passes through to the title
    // zero stays zero (control — the OTHER ledger):
    const t0 = timelineTrack(detail({
      started: at("02:00:00"),
      stages: [
        stage({ started: at("02:00:00"), ended: at("02:10:00") }),
        stage({ started: at("02:05:00"), ended: at("02:05:00") }), // exact zero
      ],
    }));
    const zero = t0.segments.find((s) => s.zeroSpan)!;
    expect(zero.invalidSpan).toBe(false);
    expect(zero.widthPct).toBe(0);
  });

  it("the run span carries the RAW ISO passthroughs (no Date laundering)", () => {
    const t = timelineTrack(detail({ started: at("02:00:00"), stages: [stage()] }));
    expect(t.run.start).toBe(at("02:00:00"));
    expect(t.run.end).toBe(at("02:10:00"));
  });
});

describe("eventDensity — kind-fold law (zone 3)", () => {
  it("tool-plane kinds ride the compact single line", () => {
    expect(eventDensity("tool_call")).toBe("compact");
    expect(eventDensity("tool_result")).toBe("compact");
  });
  it("message / status / milestone kinds breathe", () => {
    for (const k of ["message", "run_started", "run_status", "worker_spawned", "worker_status", "weird-kind"]) {
      expect(eventDensity(k)).toBe("full");
    }
  });
});

describe("stage filter — the worker-id carrier ONLY (zone 2 -> zone 3)", () => {
  const ev = (wid: string | null | undefined) => ({ trace: { worker_id: wid } });
  const row = (sessionId: string | null) => ({ sessionId });

  it("eventMatchesStage: equality on the contract carrier", () => {
    expect(eventMatchesStage(ev("w-1"), row("w-1"))).toBe(true);
    expect(eventMatchesStage(ev("w-2"), row("w-1"))).toBe(false);
    expect(eventMatchesStage(ev("w-1"), row(null))).toBe(false); // unattributed stage filters nothing
    expect(eventMatchesStage(ev(null), row("w-1"))).toBe(false); // run-level event
    expect(eventMatchesStage(ev(undefined), row("w-1"))).toBe(false);
  });

  it("stageFilterTally: the three buckets always sum to the loaded count", () => {
    const events = [ev("w-1"), ev("w-1"), ev("w-2"), ev(null)];
    const t = stageFilterTally(events, row("w-1"));
    expect(t).toEqual({ matched: 2, otherWorker: 1, noCarrier: 1 });
    expect(t.matched + t.otherWorker + t.noCarrier).toBe(events.length);
    const noSid = stageFilterTally(events, row(null));
    expect(noSid.matched + noSid.otherWorker + noSid.noCarrier).toBe(events.length);
  });

  it("F-R4-R2 behavioral corpus: timestamps ADJACENT to a worker-less stage never open a time channel", () => {
    // The review recipe: events from OTHER workers whose occurred_at sits
    // inside / abutting the worker-less stage's window. The carrier law
    // must reject every one of them (and ACCEPT nothing by time), so the
    // view's Boolean(sessionId) gate renders the stream UNFILTERED — any
    // ts-proximity fallback (arm A) or hoisted-occurred_at comparison
    // (arm C, see the RunDetail.test.ts single-call-site pin) reddens.
    const at = (hhmmss: string) => `2026-12-01T${hhmmss}Z`;
    const stageNoWorker = { sessionId: null };
    const adjacent = [
      { trace: { worker_id: "w-1" }, occurred_at: at("02:00:01") }, // inside the span
      { trace: { worker_id: "w-1" }, occurred_at: at("02:05:00") }, // mid span
      { trace: { worker_id: "w-2" }, occurred_at: at("02:04:59") }, // abutting end
      { trace: { worker_id: "w-2" }, occurred_at: at("02:00:00") }, // abutting start
      { trace: {}, occurred_at: at("02:03:00") },                   // no carrier at all
    ];
    expect(adjacent.every((e) => !eventMatchesStage(e, stageNoWorker))).toBe(true);
    // a session-carrying stage: matches follow carrier equality ONLY —
    // the temporal-adjacent w-2 rows stay OUT even though they sit inside
    // the stage's [02:00, 02:05] window, and every w-1 row is IN whenever
    // it occurred (out-of-window included).
    const stageW1 = { sessionId: "w-1" };
    const lateW1 = { trace: { worker_id: "w-1" }, occurred_at: at("03:00:00") };
    expect(eventMatchesStage(lateW1, stageW1)).toBe(true); // out-of-window still IN (carrier only)
    expect(adjacent.filter((e) => eventMatchesStage(e, stageW1))).toHaveLength(2);
    const tally = stageFilterTally(adjacent, stageNoWorker);
    expect(tally.matched).toBe(0); // nothing is "matched" without a carrier
    expect(tally.matched + tally.otherWorker + tally.noCarrier).toBe(adjacent.length);
  });
});

describe("assignLabelRows — collision-free label packing (the R4 pane law)", () => {
  const seg = (leftPct: number, widthPct: number) =>
    ({ leftPct, widthPct } as TrackSegment);
  it("the nested root span does NOT share a label row with its children", () => {
    // demo-42-r01 shape: main covers the whole window, workers nest inside.
    const rows = assignLabelRows([
      seg(0, 100), seg(17.2, 13.1), seg(34.4, 2.2), seg(51.6, 6.1),
      seg(68.8, 16.3), seg(86.0, 14.0),
    ]);
    expect(rows[0]).toBe(0);
    expect(new Set(rows.slice(1)).size).toBe(1); // workers land on ONE shared second row
    expect(rows[1]).toBe(1);
  });
  it("sequential stages pack on a single row", () => {
    const rows = assignLabelRows([seg(0, 25), seg(25, 25), seg(50, 25), seg(75, 25)]);
    expect(rows).toEqual([0, 0, 0, 0]);
  });
  it("zero-width slivers keep the 1.2% floor so touching-at-a-point still packs", () => {
    const rows = assignLabelRows([seg(10, 0), seg(10, 0)]);
    expect(rows).toEqual([0, 1]);
  });
});

// ===================== v0.0.8 V2 — zone-6 filters + zone-1 facets (pure) ===
// The Raw Events search/filter law: substring / equality over SHIPPED
// fields ONLY — never the clock (the F-R4-R2 no-time-window discipline
// extends to free text), never similarity heuristics.
const v2ev = (over: object = {}) => ({
  seq: 1,
  kind: "tool_use",
  payload: { name: "read_file", status: "ok" },
  source: { runtime: "hermes", native_id: "n1", native_type: "tool_use",
            raw_ref: "runs/2026-12/t-call-1.json" },
  trace: { run_id: "run-abc-123", worker_id: "w-1" },
  occurred_at: "2026-12-01T03:04:05Z",
  ...over,
} as any);

describe("filterRawEvents — search + kind + worker passes over loaded pages", () => {
  const evs = [
    v2ev({ seq: 1, kind: "tool_use", payload: { name: "read_file", status: "ok" },
           source: { ...v2ev().source, raw_ref: "runs/dec/a.json" }, trace: { run_id: "r", worker_id: "w-1" } }),
    v2ev({ seq: 2, kind: "message", payload: { name: "assistant", status: "sent" },
           source: { ...v2ev().source, raw_ref: "runs/dec/b.json" }, trace: { run_id: "r", worker_id: "w-2" } }),
    v2ev({ seq: 3, kind: "tool_use", payload: { name: "grep", status: "error" },
           source: { ...v2ev().source, raw_ref: "runs/dec/c.json" }, trace: { run_id: "r", worker_id: null } }),
  ];
  it("empty filter is the identity pass (nothing dropped)", () => {
    expect(filterRawEvents(evs, { query: "", kind: "", workerId: "" })).toHaveLength(3);
  });
  it("query matches kind / name / status / seq / raw_ref, case-insensitive", () => {
    expect(filterRawEvents(evs, { query: "MESSAGE", kind: "", workerId: "" }).map((e) => e.seq)).toEqual([2]);
    expect(filterRawEvents(evs, { query: "assistant", kind: "", workerId: "" }).map((e) => e.seq)).toEqual([2]);
    expect(filterRawEvents(evs, { query: "error", kind: "", workerId: "" }).map((e) => e.seq)).toEqual([3]);
    expect(filterRawEvents(evs, { query: "b.json", kind: "", workerId: "" }).map((e) => e.seq)).toEqual([2]);
    expect(filterRawEvents(evs, { query: "seq 3", kind: "", workerId: "" }).map((e) => e.seq)).toEqual([3]);
  });
  it("THE CLOCK IS NOT SEARCHABLE: an occurred_at-only substring matches NOTHING", () => {
    // 03:04:05 exists only in occurred_at on this corpus — F-R4-R2 law.
    expect(filterRawEvents(evs, { query: "03:04", kind: "", workerId: "" })).toEqual([]);
    expect(evs.some((e) => eventSearchText(e).includes("03:04"))).toBe(false);
  });
  it("kind / worker are VERBATIM exact equality; a null carrier never matches a worker pick", () => {
    expect(filterRawEvents(evs, { query: "", kind: "tool_use", workerId: "" }).map((e) => e.seq)).toEqual([1, 3]);
    expect(filterRawEvents(evs, { query: "", kind: "tool", workerId: "" })).toEqual([]); // not a prefix match
    expect(filterRawEvents(evs, { query: "", kind: "", workerId: "w-2" }).map((e) => e.seq)).toEqual([2]);
    expect(filterRawEvents(evs, { query: "", kind: "", workerId: "nope" })).toEqual([]);
  });
  it("passes compose (query AND kind AND worker)", () => {
    expect(filterRawEvents(evs, { query: "read", kind: "tool_use", workerId: "w-1" }).map((e) => e.seq)).toEqual([1]);
    expect(filterRawEvents(evs, { query: "read", kind: "message", workerId: "w-1" })).toEqual([]);
  });
  it("option sets: kinds sorted-distinct, workers distinct WITHOUT inventing a carrier", () => {
    expect(distinctEventKinds(evs)).toEqual(["message", "tool_use"]);
    expect(distinctEventWorkers(evs)).toEqual(["w-1", "w-2"]); // null carrier absent
    expect(distinctEventWorkers([])).toEqual([]);
  });
});

describe("queryLooksLikeClock — the zero-hit clock probe (v2-review MEDIUM-1)", () => {
  it("clock-shaped text probes TRUE", () => {
    expect(queryLooksLikeClock("06:00")).toBe(true);
    expect(queryLooksLikeClock("6:04")).toBe(true);
    expect(queryLooksLikeClock("T03:04:05")).toBe(true);
    expect(queryLooksLikeClock("ran at 12:30 ok")).toBe(true);
  });
  it("ordinary field searches probe FALSE (no false alarm)", () => {
    expect(queryLooksLikeClock("")).toBe(false);
    expect(queryLooksLikeClock("delegate")).toBe(false);
    expect(queryLooksLikeClock("seq 3")).toBe(false);
    expect(queryLooksLikeClock("b.json")).toBe(false);
    expect(queryLooksLikeClock("w-2")).toBe(false);
  });
  it("it CHANGES NO FILTERING — a clock query still matches by searchable text", () => {
    // The probe is disclosure-only: filterRawEvents stays the single gate.
    const evs = [v2ev({ seq: 7, kind: "tool_use", payload: { name: "12:30" } })];
    expect(queryLooksLikeClock("12:30")).toBe(true);
    expect(filterRawEvents(evs, { query: "12:30", kind: "", workerId: "" })).toHaveLength(1);
  });
});

describe("zone-1 overview facets — direct wire reads, de-duplicated, never fabricated", () => {
  const worker = (over: Partial<RunWorker> = {}): RunWorker => ({
    session_id: "sess-1", model: "claude-x", goal: "ship it", summary: null,
    tools: [], status: "done", tools_total: 0, ...over,
  });
  const st = (over: Partial<RunStage> = {}): RunStage =>
    stage({ worker: worker(), ...over });
  it("models: distinct, first-seen order; NO carrier -> [] (view shows the honest line)", () => {
    expect(runLevelModels(detail({ stages: [
      st({ worker: worker({ model: "a" }) }), st({ worker: worker({ model: "b" }) }),
      st({ worker: worker({ model: "a" }) })] }))).toEqual(["a", "b"]);
    expect(runLevelModels(detail({ stages: [st({ worker: null }), st({ worker: worker({ model: null }) })] }))).toEqual([]);
  });
  it("workers: distinct session ids + the honesty denominator (recordedOn/totalStages, 缺 != 0)", () => {
    const r = runLevelWorkers(detail({ stages: [
      st({ worker: worker({ session_id: "s1" }) }), st({ worker: worker({ session_id: "s2" }) }),
      st({ worker: worker({ session_id: "s1" }) }), stage(), // no worker at all
    ] }));
    expect(r.ids).toEqual(["s1", "s2"]);
    expect(r.recordedOn).toBe(3);
    expect(r.totalStages).toBe(4);
    const empty = runLevelWorkers(detail({ stages: [stage(), stage()] }));
    expect(empty.ids).toEqual([]);
    expect(empty.recordedOn).toBe(0); // the ABSENCE arm: view renders the sentence, never "0 workers"
    expect(empty.totalStages).toBe(2);
  });
  it("goals: 0 distinct -> absent; 1 -> the task line; >1 -> never collapsed into one claim", () => {
    expect(runLevelGoals(detail({ stages: [stage(), st({ worker: worker({ goal: "  " }) })] }))).toEqual([]);
    expect(runLevelGoals(detail({ stages: [st(), st({ worker: worker({ goal: " ship it " }) })] }))).toEqual(["ship it"]);
    expect(runLevelGoals(detail({ stages: [st(), st({ worker: worker({ goal: "other" }) })] }))).toEqual(["ship it", "other"]);
  });
});

// --------------------------------------------------- v0.0.10 M9 fold law
// The Relations disclosure rule (owner ruling 12/07 「把relations做成能fold
// 起來」): facts are never folded away by default; the EMPTY case — the
// left dead space the ruling targets — defaults folded and states the
// honest zero word. Summary copy rides the TASK-style law: EN, no
// parentheses, the established "No relations observed" wording.
describe("relationsDisclosure — the M9 first-paint fold rule (pure)", () => {
  it("edges present: default OPEN — no law says hide facts", () => {
    expect(relationsDisclosure(1)).toEqual({ open: true, summary: "Relations — 1 edge observed" });
    expect(relationsDisclosure(2)).toEqual({ open: true, summary: "Relations — 2 edges observed" });
    expect(relationsDisclosure(17)).toEqual({ open: true, summary: "Relations — 17 edges observed" });
  });
  it("zero edges: default FOLDED with the honest zero-state word", () => {
    expect(relationsDisclosure(0)).toEqual({ open: false, summary: "Relations — No relations observed" });
  });
  it("copy law: the summary never carries a parenthesis and stays English", () => {
    for (const n of [0, 1, 2]) {
      const { summary } = relationsDisclosure(n);
      expect(summary).not.toMatch(/[()（）]/);
      expect(summary.startsWith("Relations — ")).toBe(true);
    }
  });
});
