// vitest: runModel — the pure derivation layer behind the v0.0.3.1 blade-4
// Run Detail redesign (Step-1 red tests). No DOM, no new API fields: every
// value derives from the frozen RunDetail shape (Review Focus 5) — run-level
// ended/duration/status are NOT in the API and are derived from `stages`,
// never invented (missing -> null -> the view renders the honest fallback).

import { describe, it, expect } from "vitest";
import { deriveRunTiming, deriveRunStatus, timelineRows } from "./runModel";
import { HONESTY_SENTENCE } from "./views/InterpretationPanel";
import { shortId } from "./evidence";
import type { RunDetail, RunStage, ToolCall } from "./api";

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
