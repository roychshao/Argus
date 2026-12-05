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
import { trendChartModel } from "../trendModel";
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
    // V-T renewal: the ring tooltip ("12-02 — no events observed in
    // this bucket") died with the gap-ring face; the null stretch now
    // says itself on the BRIDGE title (range + "nothing observed").
    expect(html).toContain("12-01 · 2 runs · 1 failed");
    expect(html).toContain("interpolated bridge, nothing observed between");
    expect(html).toContain("12-01 → 12-03");
    // an OBSERVED ZERO keeps a filled point + a real "0 runs" tooltip:
    expect(html).toContain("12-03 · 0 runs · 0 failed");
    const zero = /<circle[^>]*cy="[^"]*"[^>]*><title>12-03/.test(html);
    expect(zero, "zero point is a real circle").toBe(true);
    expect(html).not.toContain('data-testid="trend-gap-marker"');
    expect(html).toContain('data-testid="trend-bridge"');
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

// --------------------- v0.0.8 R2b honesty faces — V-T renewal (§7.5a)
// The R2b pins bound the gap-ring face against mutants M1 (ring painted
// like a zero dot) and M5 (null folded into "0 failed"). V-T RETIRES the
// ring for the count series, so the M1 pin is RENEWED onto its successor
// face: a null draws NOTHING (re-adding any baseline marker at a null x
// reddens the circle census) and continuity is the dashed bridge's job;
// the null-vs-zero distinction now lives in "no dot + bridge" vs "dot ON
// the baseline". M5 survives UNCHANGED in doctrine: the tooltip's null
// half is still said out loud, only the retired-carrier wording moved.
describe("TrendChart — v0.0.8 R2b honesty faces (F-R2-2, V-T renewed)", () => {
  const corpus: TrendsFace = {
    granularity: "day",
    buckets: [
      { ts: "2026-12-01T00:00:00+00:00", runs_n: 2, failed_n: 1, tool_calls: 5, tokens_in: null, tokens_out: null },
      { ts: "2026-12-02T00:00:00+00:00", runs_n: null, failed_n: null, tool_calls: null, tokens_in: null, tokens_out: null },
      // the half-null bucket F-R2-2b demands: runs OBSERVED, failed value ABSENT
      { ts: "2026-12-03T00:00:00+00:00", runs_n: 3, failed_n: null, tool_calls: 6, tokens_in: null, tokens_out: null },
    ],
  };
  const html = render(corpus);

  it("a null bucket draws NO point — the bridge alone carries the gap (renewed M1)", () => {
    // RENEWED (was the surface-fill ring census): with the ring retired,
    // the ONLY circles that may exist are real-value points. The runs
    // series has values at x0 and x2 — so across the whole chart there
    // must be NO circle sitting at the null bucket's x with a baseline
    // cy. Re-introducing an impostor marker at a null position reddens
    // this census (the old M1 collapse: null reading like a zero dot).
    expect(html).not.toContain('data-testid="trend-gap-marker"');
    const model = trendChartModel(corpus);
    const parts = html.split('data-testid="trend-series-');
    for (const s of model.series) {
      const nullXs = s.points.filter((p) => p.y === null).map((p) => p.x);
      if (!nullXs.length) continue;
      const part = parts.find((p) => p.startsWith(`${String(s.key)}"`));
      if (!part) continue;   // hasData false -> the whole group is absent
      for (const tag of part.matchAll(/<circle[^>]*>/g)) {
        const cx = Number(/cx="([^"]+)"/.exec(tag[0])![1]);
        expect(nullXs.some((x) => Math.abs(x - cx) < 0.01),
          `no ${s.key} circle may sit at a null bucket's x`).toBe(false);
      }
    }
    // and the gap IS connected — the bridge endpoints are the real dots:
    const runs = model.series.find((s) => s.key === "runs_n")!;
    expect(runs.bridges).toHaveLength(1);
    expect(html).toContain('data-testid="trend-bridge"');
  });

  it("the tooltip's null half says 'failed not observed' — never a dressed '0 failed' (M5)", () => {
    expect(html).toContain("12-03 · 3 runs · failed not observed");
    expect(html).not.toContain("3 runs · 0 failed");
    // the OBSERVED value keeps its honest face (control):
    expect(html).toContain("12-01 · 2 runs · 1 failed");
  });
});

// ---- v0.0.8 V4b — VT-I-1: the unbucketed_runs face ---------------------
// The runs cohort line carries the server's ledger when the key is
// present, in the established "n | missing m" triplet shape. MUTATION
// KNIFE: dropping the ledger line from the view kills the named test;
// hardcoding the bucket-side sum dies to the anti-constant knife.
describe("V4b TrendChart — runs-cohort ledger line (VT-I-1)", () => {
  const ledgerCorpus = (u?: number): TrendsFace => {
    const c = dayCorpus(3);                     // runs 1 + 2 + 3 == 6 in buckets
    if (u !== undefined) (c as { unbucketed_runs?: number }).unbucketed_runs = u;
    return c;
  };
  it("unbucketed_runs present -> the ledger line states both halves", () => {
    const html = render(ledgerCorpus(2));
    expect(html).toContain('data-testid="trend-run-ledger"');
    expect(html).toContain("6 runs in buckets | unbucketed 2");
  });
  it("key absent -> NO ledger line at all (absence == not asserted)", () => {
    const html = render(ledgerCorpus());
    expect(html).not.toContain("trend-run-ledger");
    expect(html).not.toContain("unbucketed");
  });
  it("anti-constant knife: flipped server count -> flipped rendered count", () => {
    expect(render(ledgerCorpus(5))).toContain("unbucketed 5");
    const shifted = ledgerCorpus(2);            // more buckets, same ledger key
    (shifted as { buckets: TrendBucket[] }).buckets = dayCorpus(4).buckets;
    expect(render(shifted)).toContain("10 runs in buckets | unbucketed 2");
  });
  it("legacy null bucket -> only the server's own number is claimed", () => {
    const corpus = ledgerCorpus(1);
    corpus.buckets[1] = { ...corpus.buckets[1], runs_n: null };
    const html = render(corpus);
    expect(html).toContain("unbucketed 1");
    expect(html).not.toContain("runs in buckets");
  });
  it("empty buckets + asserted ledger -> the count still surfaces", () => {
    const html = renderToStaticMarkup(createElement(TrendChart as never, {
      trends: { granularity: "day", buckets: [], unbucketed_runs: 3 },
    }));
    expect(html).toContain("unbucketed 3");
  });
});

// ---- v0.0.8 V4b carry (V4a-N-2): the failed-side ledger segment ----------
describe("V4b carry V4a-N-2 — TrendChart failed-cohort ledger segment", () => {
  it("both ledgers -> two · segments in the same triplet language", () => {
    const c = dayCorpus(3);
    c.buckets = c.buckets.map((bk, i) => ({ ...bk, failed_n: i }));  // 0+1+2 == 3
    (c as { unbucketed_runs?: number }).unbucketed_runs = 2;
    (c as { unbucketed_failed_n?: number }).unbucketed_failed_n = 1;
    const html = render(c);
    expect(html).toContain(
      "6 runs in buckets | unbucketed 2 · 3 failed in buckets | unbucketed failed 1");
  });
  it("failed key absent -> NO failed segment (runs line unchanged)", () => {
    const c = dayCorpus(3);
    (c as { unbucketed_runs?: number }).unbucketed_runs = 2;
    expect(render(c)).not.toContain("unbucketed failed");
    expect(render(c)).toContain("6 runs in buckets | unbucketed 2");
  });
  it("anti-constant knife: flipped failed ledger -> flipped rendered count", () => {
    const c = dayCorpus(2);
    (c as { unbucketed_runs?: number }).unbucketed_runs = 1;
    (c as { unbucketed_failed_n?: number }).unbucketed_failed_n = 4;
    // dayCorpus failed_n are all 0 -> the bucket side says the TRUE zero.
    expect(render(c)).toContain("0 failed in buckets | unbucketed failed 4");
    (c as { unbucketed_failed_n?: number }).unbucketed_failed_n = 5;
    expect(render(c)).toContain("0 failed in buckets | unbucketed failed 5");
  });
});
