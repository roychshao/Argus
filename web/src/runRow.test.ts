// vitest: runRowModel — the pure information-hierarchy layer behind the
// v0.0.3.1 runs list (Task 3 Step 1 red tests). No DOM, no new API fields:
// everything derives from the frozen RunSummary shape (Review Focus 5).

import { describe, it, expect } from "vitest";
import { runRowModel, methodologyState, methodologyTone, fmtDuration, UNTITLED, SUCCESS_TONE_METHODOLOGIES } from "./runRow";
import type { RunSummary } from "./api";

const row = (over: Partial<RunSummary> = {}): RunSummary => ({
  run_id: "r-1",
  title: "重构支付模块",
  started: "2026-12-01T02:00:00Z",
  methodology: "superpowers",
  stages_done: 3,
  stages_total: 5,
  status: "running",
  ...over,
});

describe("runRowModel — objective line", () => {
  it("uses the title as the objective when present", () => {
    const m = runRowModel(row());
    expect(m.objective).toBe("重构支付模块");
    expect(m.hasTitle).toBe(true);
  });

  it("falls back to Untitled run when title is null or blank", () => {
    expect(runRowModel(row({ title: null })).objective).toBe(UNTITLED);
    expect(runRowModel(row({ title: null })).hasTitle).toBe(false);
    expect(runRowModel(row({ title: "   " })).objective).toBe(UNTITLED);
    // run_id stays available as the secondary line either way
    expect(runRowModel(row({ title: null })).runId).toBe("r-1");
  });
});

describe("runRowModel — methodology state + sole-mapping tone", () => {
  // v0.0.10 M7 (DEBT.md pool 5): the tone slot is driven from the roster
  // constant carrying the SAME law-pinned string of the tokens.css sole
  // mapping table — behavior must be identical to the retired ternary.
  it("M7: the success tone rides the roster, not a per-id fork", () => {
    expect(SUCCESS_TONE_METHODOLOGIES).toContain("superpowers");
    expect(SUCCESS_TONE_METHODOLOGIES).not.toContain("unrecognized");
    for (const id of SUCCESS_TONE_METHODOLOGIES) {
      expect(methodologyTone(id)).toBe("success");
    }
    // every OTHER recognized id still lands the declared-corroborated
    // info slot (roster membership is the only fork; no full view-hint
    // system — that lane is P3's, profile view_hints).
    expect(methodologyTone("any-registered-id")).toBe("info");
  });

  it("recognized values carry their word (superpowers -> success)", () => {
    const m = runRowModel(row({ methodology: "superpowers" }));
    expect(m.methodologyState).toBe("recognized");
    expect(m.methodologyTone).toBe("success");
    expect(m.source).toBe("superpowers");
  });

  it("declared (non-fingerprint) names map onto the info slot", () => {
    const m = runRowModel(row({ methodology: "team-flow-v2" }));
    expect(m.methodologyState).toBe("recognized");
    expect(m.methodologyTone).toBe("info");
    expect(m.source).toBe("team-flow-v2");
  });

  it("the literal 'unrecognized' projects as unrecognized + neutral", () => {
    const m = runRowModel(row({ methodology: "unrecognized" }));
    expect(m.methodologyState).toBe("unrecognized");
    expect(m.methodologyTone).toBe("neutral");
    expect(methodologyState("unrecognized")).toBe("unrecognized");
    expect(methodologyTone("unrecognized")).toBe("neutral");
    // empty string is never asserted knowledge -> unrecognized slot
    expect(methodologyState("")).toBe("unrecognized");
    expect(methodologyTone("")).toBe("neutral");
  });
});

describe("runRowModel — status, progress, dev_activity", () => {
  it("passes the 4-value status through untouched", () => {
    for (const s of ["done", "failed", "running", "unknown"] as const) {
      expect(runRowModel(row({ status: s })).status).toBe(s);
    }
  });

  it("progress is stages_done/stages_total with display text", () => {
    const m = runRowModel(row({ stages_done: 3, stages_total: 5 }));
    expect(m.progress).toEqual({ done: 3, total: 5, text: "3/5" });
  });

  it("marks only an explicit dev_activity===false as Not observed開發活動", () => {
    expect(runRowModel(row({ dev_activity: false })).noDevActivity).toBe(true);
    expect(runRowModel(row({ dev_activity: true })).noDevActivity).toBe(false);
    expect(runRowModel(row({ dev_activity: null })).noDevActivity).toBe(false);
    // absent == not asserted -> no chip
    expect(runRowModel(row()).noDevActivity).toBe(false);
  });
});

describe("runRowModel — runtime chip (contract amendment 2026-12-01)", () => {
  it("a single runtime id becomes a one-element verbatim list", () => {
    expect(runRowModel(row({ runtime: "hermes" })).runtimeIds).toEqual(["hermes"]);
  });

  it("comma list splits verbatim; null/absent/empty -> no chip (current fallback)", () => {
    expect(runRowModel(row({ runtime: "alpha,zeta" })).runtimeIds).toEqual(["alpha", "zeta"]);
    expect(runRowModel(row({ runtime: null })).runtimeIds).toBeNull();
    expect(runRowModel(row({ runtime: "" })).runtimeIds).toBeNull();
    // absent == old v0.0.3 server: no chip, no dash — methodology-only line
    expect(runRowModel(row()).runtimeIds).toBeNull();
  });
});

describe("runRowModel — timing", () => {
  it("started passes through; a RunSummary row yields NO duration", () => {
    const m = runRowModel(row());
    expect(m.timing.started).toBe("2026-12-01T02:00:00Z");
    // RunSummary has no end field -> duration cannot be derived -> render nothing
    expect(m.timing.durationText).toBeNull();
  });

  it("null started renders nothing, not a fake timestamp", () => {
    expect(runRowModel(row({ started: null })).timing.started).toBeNull();
    expect(runRowModel(row({ started: null })).timing.durationText).toBeNull();
  });

  it("duration appears ONLY when both ends exist and parse", () => {
    const both = runRowModel(
      row({ started: "2026-12-01T02:00:00Z", ended: "2026-12-01T03:04:05Z" } as never),
    );
    expect(both.timing.durationText).toBe("1h 4m");
    const openEnd = runRowModel(
      row({ started: "2026-12-01T02:00:00Z", ended: null } as never),
    );
    expect(openEnd.timing.durationText).toBeNull();
    const garbage = runRowModel(
      row({ started: "2026-12-01T02:00:00Z", ended: "not-a-date" } as never),
    );
    expect(garbage.timing.durationText).toBeNull();
    const backwards = runRowModel(
      row({ started: "2026-12-01T02:00:00Z", ended: "2026-12-01T01:00:00Z" } as never),
    );
    expect(backwards.timing.durationText).toBeNull(); // clock skew -> not shown
    const secs = runRowModel(
      row({ started: "2026-12-01T02:00:00Z", ended: "2026-12-01T02:00:38Z" } as never),
    );
    expect(secs.timing.durationText).toBe("38s");
  });

  it("the legacy both-ends path rides the SAME nonzero floor doctrine (R3b carry, one line)", () => {
    expect(runRowModel(row({ started: "2026-12-01T02:00:00Z", ended: "2026-12-01T02:00:00.500Z" } as never)).timing.durationText).toBe("1s"); // nonzero never renders 0s — no per-path floor dialect
  });
});

describe("runRowModel — duration_ms, the server's ONE law (v0.0.8 R3b, owner ruling B)", () => {
  it("duration_ms renders through the SHARED fmtDuration, never raw ms", () => {
    expect(runRowModel(row({ duration_ms: 45000 })).timing.durationText).toBe("45s");
    expect(runRowModel(row({ duration_ms: 1260000 })).timing.durationText).toBe("21m 0s");
  });
  it("duration_ms WINS over the client both-ends derivation (anti-second-law)", () => {
    const m = runRowModel(
      row({ duration_ms: 45000, ended: "2026-12-01T09:00:00Z" } as never),
    );
    expect(m.timing.durationText).toBe("45s"); // 7h clock math never rides
  });
  it("absent/null duration_ms falls back honestly (never 0-fills, never derives)", () => {
    expect(runRowModel(row()).timing.durationText).toBeNull();
    expect(runRowModel(row({ duration_ms: null } as never)).timing.durationText).toBeNull();
    expect(runRowModel(row({ duration_ms: NaN })).timing.durationText).toBeNull();
  });
});

describe("fmtDuration — THE shared ms->span formatter (controller display ruling 12/05)", () => {
  // Pins the controller's two exact-output cases against the reused
  // runRow.fmtDuration (no second formatter forked): the nonzero floor
  // (Math.max(1, round), StatsCards.tsx:123-129 precedent) and the
  // minute-scale render.
  it("500ms floors to a nonzero SECOND render — never '0s' for nonzero ms", () => {
    expect(fmtDuration(500)).toBe("1s");
  });
  it("210000ms renders on the MINUTE scale", () => {
    expect(fmtDuration(210000)).toBe("3m 30s");
  });
  it("honest zero and hour scale stay in the established family shape", () => {
    expect(fmtDuration(0)).toBe("0s");        // 0 ms == zero, not nonzero
    expect(fmtDuration(3724000)).toBe("1h 2m");
  });
});
