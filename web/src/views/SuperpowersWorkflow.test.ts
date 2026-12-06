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

// ------------------------------------------------- M-B4 (v-next close)
// v0.0.9 N1 (register item M-B4, FINAL §B6): the meta footnote rendered
// "Non-workflow skills:Not observed" — JSX folds the newline between the
// caption's ':' text and the value expression into NOTHING. Fix: an
// explicit {" "} carrier. Pin: the RENDERED text (renderToStaticMarkup,
// the repo's no-jsdom DOM discipline) keeps the separation. Drop the
// {" "} and the first assertion goes red on the glued colon.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import SuperpowersWorkflow from "./SuperpowersWorkflow";
import { META_CAPTION, META_GROUP } from "../stepsModel";
import type { DataSourceEntry, RunDetail } from "../api";

describe("M-B4 — meta footnote label/value spacing (rendered text)", () => {
  const ds: DataSourceEntry = {
    name: "Local", endpoint: "", connection_type: "http",
    auth: null, status: "unknown", last_checked: null,
  };
  const T = (s: number) => `2026-12-06T00:00:${String(s).padStart(2, "0")}+00:00`;
  const detail = {
    run_id: "root", title: null, started: T(0), methodology: "superpowers",
    recognition: "recognized", stages: [],
    steps: {
      phases: [
        { phase: "plan", status: "done", span: { start: T(0), end: T(10) },
          instances: [{ marker: "superpowers:writing-plans:1", skill: "writing-plans",
                        event_id: "p1", seq: 1, ts: T(0), worker_id: "root", ordinal: 1 }] },
        { phase: META_GROUP, status: "unobserved", span: null, instances: [] },
      ],
      order_notes: [],
    },
  } as unknown as RunDetail;
  const visible = (html: string) => html.replace(/<[^>]*>/g, "");

  it("colon and value keep one intentional space in the rendered text", () => {
    const text = visible(renderToStaticMarkup(
      createElement(SuperpowersWorkflow, { ds, detail })));
    expect(text).toContain(`${META_CAPTION}: Not observed`);
    expect(text).not.toMatch(new RegExp(`${META_CAPTION}:N`)); // glued = M-B4 relapse
  });
  it("the separator law holds for multiple values too", () => {
    const many = {
      ...detail,
      steps: {
        phases: [
          ...(detail as never as { steps: { phases: unknown[] } }).steps.phases,
          { phase: META_GROUP, status: "done", span: null, instances: [] },
        ],
        order_notes: [],
      },
    } as unknown as RunDetail;
    const text = visible(renderToStaticMarkup(
      createElement(SuperpowersWorkflow, { ds, detail: many })));
    expect(text).toContain(`${META_CAPTION}: Not observed; Completed —`);
  });
});
