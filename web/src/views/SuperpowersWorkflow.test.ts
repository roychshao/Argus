// SuperpowersWorkflow.test.ts — v0.0.8 V-T pins for the rail's duration
// faces (carry N-3, design §7.1): steps.py delivers the phase span as
// the contract's RAW lexicographic min/max, so a mixed-offset corpus can
// put span.end chronologically BEFORE span.start on the wire. The rail
// must never paint a negative elapsed (the old spanMs face did —
// fmtDur(-3600000) == "-60:00" garbage); the skewed measurement rides
// its OWN invalid ledger word, distinct from the missing face (three
// ledgers: missing ≠ 0 ≠ invalid). Helpers are exported component-
// internal law (TREND_GRANULARITY_WORD precedent).
import { describe, expect, it } from "vitest";
import type { RailPhase } from "../stepsModel";
import { pdurBadge, SPAN_INVALID_WORD, spanLedger } from "./SuperpowersWorkflow";

const span = (start: string, end: string): RailPhase["span"] => ({ start, end });

describe("spanLedger / pdurBadge — V-T N-3 duration-validity law, client side", () => {
  it("valid span: the real ms and its formatted face (control)", () => {
    const l = spanLedger(span("2026-12-02T01:00:00+00:00", "2026-12-02T02:00:00+00:00"));
    expect(l).toEqual({ ms: 3600000, invalid: false });
    expect(pdurBadge(span("2026-12-02T01:00:00+00:00", "2026-12-02T02:00:00+00:00")))
      .toBe("1:00:00");
  });
  it("zero span stays a MEASURED zero: 0:00, not the invalid word", () => {
    const z = span("2026-12-02T01:00:00+00:00", "2026-12-02T01:00:00+00:00");
    expect(spanLedger(z)).toEqual({ ms: 0, invalid: false });
    expect(pdurBadge(z)).toBe("0:00");
  });
  it("mixed-offset INVERTED raw-lex span: INVALID — never a negative string", () => {
    // events "13:00+00:00" and "20:00+08:00" (== 12:00Z): string min/max
    // hands us start 13:00Z / end 12:00Z — chronologically NEGATIVE.
    const s = span("2026-12-02T13:00:00+00:00", "2026-12-02T20:00:00+08:00");
    expect(spanLedger(s)).toEqual({ ms: null, invalid: true });
    const badge = pdurBadge(s);
    expect(badge).toBe(SPAN_INVALID_WORD);
    expect(badge).not.toContain("-");   // no negative elapsed on any face
  });
  it("missing endpoint / unparseable stamp: the MISSING face (not invalid)", () => {
    expect(spanLedger(null)).toEqual({ ms: null, invalid: false });
    expect(spanLedger({ start: "2026-12-02T01:00:00+00:00", end: null }))
      .toEqual({ ms: null, invalid: false });
    expect(spanLedger(span("garbage", "2026-12-02T02:00:00+00:00")))
      .toEqual({ ms: null, invalid: false });
    expect(pdurBadge(null)).toBe("Time not provided");
  });
});
