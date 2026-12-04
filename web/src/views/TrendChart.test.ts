// TrendChart.test.ts — v0.0.8 T5 fix round (F-T5-R2): the VIEW-level
// granularity-word pin. trendModel.test.ts binds the word's SOURCE —
// "granularity passes through VERBATIM" kills a model-level hardcode
// (mutation M2a). But no test asserted the RENDERED header/aria word, so a
// view-level hardcode like `Trends — {n} days` (mutation M2b) survived the
// full suite. These pins render the REAL component (react-dom/server, the
// no-jsdom repo discipline — InterpretationPanel.test.ts precedent) over
// both granularity states and assert the words flow from the API field.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import type { TrendBucket, TrendsFace } from "../api";
import { TREND_GRANULARITY_WORD, TrendChart } from "./TrendChart";

const bucket = (ts: string, n: number): TrendBucket => ({
  ts, runs_n: n, failed_n: 0, tool_calls: n * 2,
  tokens_in: null, tokens_out: null,
});

/** hour corpus: `count` consecutive UTC hours starting 2026-12-01T00:00. */
const hourCorpus = (count: number): TrendsFace => ({
  granularity: "hour",
  buckets: Array.from({ length: count }, (_, i) => bucket(
    `2026-12-0${1 + Math.floor(i / 24)}T${String(i % 24).padStart(2, "0")}:00:00+00:00`,
    i + 1)),
});

/** day corpus: `count` consecutive UTC days starting 2026-12-01. */
const dayCorpus = (count: number): TrendsFace => ({
  granularity: "day",
  buckets: Array.from({ length: count }, (_, i) => bucket(
    `2026-12-${String(i + 1).padStart(2, "0")}T00:00:00+00:00`, i + 1)),
});

const render = (trends: TrendsFace) =>
  renderToStaticMarkup(createElement(TrendChart as never, { trends }));

describe("TrendChart — rendered granularity WORD rides the API field (F-T5-R2)", () => {
  it("hour corpus -> header reads '48 hours' + by-hour aria (the t5-8 state)", () => {
    const html = render(hourCorpus(48));
    expect(html).toContain("Trends — 48 hours");
    expect(html).toContain(`Trend chart — ${TREND_GRANULARITY_WORD.hour}`);
    expect(html).not.toContain("48 days");
  });

  it("day corpus -> header reads '27 days' + by-day aria (kills an hours-hardcode symmetrically)", () => {
    const html = render(dayCorpus(27));
    expect(html).toContain("Trends — 27 days");
    expect(html).toContain(`Trend chart — ${TREND_GRANULARITY_WORD.day}`);
    expect(html).not.toContain("27 hours");
  });

  it("anti-constant knife: SAME buckets, flipped field -> flipped words", () => {
    // The word is a function of the API field, not of the math: identical
    // corpora differing ONLY in `granularity` must render different words.
    const corpus = hourCorpus(48);
    const asHour = render(corpus);
    const asDay = renderToStaticMarkup(createElement(TrendChart as never, {
      trends: { ...corpus, granularity: "day" },
    }));
    expect(asHour).toContain("Trends — 48 hours");
    expect(asDay).toContain("Trends — 48 days");
    expect(asHour).not.toContain("48 days");
    expect(asDay).not.toContain("48 hours");
  });

  it("TREND_GRANULARITY_WORD is the exported map the aria-label consumes", () => {
    // The constant had zero exercises before this pin; the aria string must
    // come from the table, so editing the table visibly moves the markup.
    expect(TREND_GRANULARITY_WORD).toEqual({ hour: "by hour", day: "by day" });
  });
});
