// CT2 classifier — one vitest case covering the whole three-state rule.

import { describe, expect, it } from "vitest";
import { classifyInterp } from "./interpState";
import type { InterpretationRecord, InterpretationResponse } from "./api";

const rec = (over: Partial<InterpretationRecord> = {}): InterpretationRecord => ({
  interpretation_id: "i1", run_id: "r1", methodology: "superpowers",
  dev_activity: true, evidence: [], supersedes: null,
  produced_by: "argus-backend/interpretation@0.0.3",
  created_at: "2026-01-01T00:00:00+00:00", ...over,
});
const resp = (current: InterpretationRecord | null, history: InterpretationRecord[]): InterpretationResponse =>
  ({ current, history });

describe("classifyInterp", () => {
  it("separates fetch error from genuine absence, never conflating them", () => {
    // an ERROR always wins over whatever data state we hold
    expect(classifyInterp("network down", resp(rec(), [rec()])).kind).toBe("error");
    expect(classifyInterp("network down", null).kind).toBe("error");
    // genuine {current:null, history:[]} (and a never-fetched null) = absent
    expect(classifyInterp(null, resp(null, [])).kind).toBe("absent");
    expect(classifyInterp(null, undefined).kind).toBe("absent");
    // chain with no current is readable history, NOT the empty state
    expect(classifyInterp(null, resp(null, [rec()])).kind).toBe("history-only");
    // the normal case
    expect(classifyInterp(null, resp(rec(), [rec()])).kind).toBe("current");
  });
});
