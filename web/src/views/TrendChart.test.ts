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

// ------------------------------- v0.0.8 R2: axis/legend/tooltip face pins
// The upgrade adds RENDERING only (y-tick gridlines, solid axis lines, the
// area under the runs line, the dashed failed series, combined per-point
// tooltips, the hover-grow class). Every coordinate still comes from
// trendModel — these pins prove the face, not the math.
describe("TrendChart — R2 axis face, styles and per-point tooltips", () => {
  const mixed: TrendsFace = {
    granularity: "day",
    buckets: [
      { ts: "2026-12-01T00:00:00+00:00", runs_n: 2, failed_n: 1, tool_calls: 5, tokens_in: null, tokens_out: null },
      { ts: "2026-12-02T00:00:00+00:00", runs_n: null, failed_n: null, tool_calls: null, tokens_in: null, tokens_out: null },
      { ts: "2026-12-03T00:00:00+00:00", runs_n: 0, failed_n: 0, tool_calls: 2, tokens_in: null, tokens_out: null },
    ],
  };
  const html = render(mixed);

  it("y gridlines are DASHED and the axis lines SOLID ink-soft", () => {
    expect(html).toContain('stroke-dasharray="3 3"');           // gridlines
    expect(html).toContain('stroke="var(--color-ink-soft)"');   // axis lines + labels
  });
  it("runs series = solid line + the ONE area fill; failed series = dashed", () => {
    // an area fill needs >= 2 consecutive points — on the ALL-DATA corpus:
    const solid = render(dayCorpus(3));
    expect(solid).toContain("<polygon");
    expect(solid).toContain('opacity="0.12"');
    const series = html.split('data-testid="trend-series-');
    const failed = series.find((s) => s.startsWith('failed_n"'));
    const runs = series.find((s) => s.startsWith('runs_n"'));
    expect(failed, "failed series renders").toBeDefined();
    expect(failed).toContain('stroke-dasharray="5 4"');
    expect(runs).not.toContain('stroke-dasharray="5 4"');
    // the mixed corpus's null break means NO polygon may span it:
    expect(html.match(/<polygon/g) ?? []).toHaveLength(0);
  });
  it("per-point native title tooltips: ts + BOTH run counts; null buckets said out loud", () => {
    expect(html).toContain("12-01 · 2 runs · 1 failed");
    expect(html).toContain("12-02 — no events observed in this bucket");
    // an OBSERVED ZERO keeps a filled point + a real "0 runs" tooltip:
    expect(html).toContain("12-03 · 0 runs · 0 failed");
    const zero = /<circle[^>]*cy="[^"]*"[^>]*><title>12-03/.test(html);
    expect(zero, "zero point is a real circle").toBe(true);
    expect(html).toContain('data-testid="trend-gap-marker"');
  });
  it("legend row carries the line styles (solid runs / dashed failed) + swatch words", () => {
    expect(html).toContain('data-testid="trend-legend"');
    expect(html).toContain("border-top:2px dashed var(--color-error)");
    expect(html).toContain("Runs started");
    expect(html).toContain("Failed");
    // all-null token series: absent WITH the stated reason, never hidden
    expect(html).toContain("Tokens in — no events observed in range");
  });
  it("points are hover-grow-able via the ds chart-dot class (theme.css utility)", () => {
    expect(html).toContain('class="ds-chart-dot"');
  });
  it("empty corpus keeps the honest line, chrome-free (the panel wraps it)", () => {
    const e = renderToStaticMarkup(createElement(TrendChart as never, { trends: null }));
    expect(e).toContain("No events yet — nothing to plot.");
    expect(e).toContain('data-testid="trend-chart"');
  });
});

// --------------------- v0.0.8 R2b: honesty-face mutation killers (F-R2-2)
// The R2 review's mutation trials found two surviving faces: M1 — flipping
// the gap-ring FILL from var(--color-surface) to the series color passed
// all 608 pins (the ring then reads IDENTICAL to an observed-zero dot,
// collapsing the null-vs-zero law); M5 — folding a null failed half into
// "0 failed" in the combined tooltip also passed (an absent fact dressed as
// a zero). These pins bind both FACES, not just testids/titles.
describe("TrendChart — v0.0.8 R2b honesty faces (F-R2-2)", () => {
  const corpus: TrendsFace = {
    granularity: "day",
    buckets: [
      { ts: "2026-12-01T00:00:00+00:00", runs_n: 2, failed_n: 1, tool_calls: 5, tokens_in: null, tokens_out: null },
      { ts: "2026-12-02T00:00:00+00:00", runs_n: null, failed_n: null, tool_calls: null, tokens_in: null, tokens_out: null },
      // the half-null bucket F-R2-2b demands: runs OBSERVED, failed carrier ABSENT
      { ts: "2026-12-03T00:00:00+00:00", runs_n: 3, failed_n: null, tool_calls: 6, tokens_in: null, tokens_out: null },
    ],
  };
  const html = render(corpus);

  it("gap rings are SURFACE-filled, never series-filled — null stays distinct from zero (kills M1)", () => {
    const rings = [...html.matchAll(/<circle[^>]*data-testid="trend-gap-marker"[^>]*>/g)];
    expect(rings.length, "the all-null + half-null corpus paints gap rings").toBeGreaterThan(0);
    for (const tag of rings.map((r) => r[0])) {
      expect(tag).toMatch(/fill="var\(--color-surface\)"/);
      const fill = /fill="([^"]+)"/.exec(tag)![1];
      const stroke = /stroke="([^"]+)"/.exec(tag)![1];
      // a series-filled ring is pixel-indistinguishable from a filled zero dot:
      expect(fill, "gap-ring fill must differ from its stroke").not.toBe(stroke);
    }
  });

  it("the tooltip's null half says 'no carrier failed' — never a dressed '0 failed' (kills M5)", () => {
    expect(html).toContain("12-03 · 3 runs · no carrier failed");
    expect(html).not.toContain("3 runs · 0 failed");
    // the OBSERVED zero keeps its honest face (control — not everything is null):
    expect(html).toContain("12-01 · 2 runs · 1 failed");
  });
});
