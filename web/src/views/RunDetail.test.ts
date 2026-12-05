// RunDetail.test.ts — v0.0.8 R4 six-zone structural pins (node-only repo
// discipline: vitest env=node, no jsdom; behavior of the pure models is
// pinned in runModel/stepsModel/outcomeModel.test.ts, the live geometry is
// measured by r4_overlap_probe.py and quoted in the blade report).
//
// Pins here:
//  * the six zones own their anchors (run-summary / workflow-timeline +
//    workflow-bar / events-page / artifact-lane (via ArtifactLane) /
//    methodology-rail + the zone-6 blocks);
//  * BOTH arms mount the paged event stream exactly once (the R4 single-
//    flow page replaces the v0.0.6 ternary bifurcation of the stream);
//  * the cockpit rail stays mounted — inside zone 2, BELOW the two-track
//    bar (keep-as-companion ruling: no parallel decoration, retired-nowhere);
//  * the collision law is a CSS face, not JS: labels clip to the segment
//    width (truncation stays single-layer), and the rail spine face exists
//    for narrow CONTAINERS in addition to the <640 viewport media rule;
//  * the view contains ZERO JS width branching and zero client-side event
//    derivation: the stage filter reads trace.worker_id only.
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const rd = stripComments(readSrc("./RunDetail.tsx"));
const theme = readSrc("../theme.css");

describe("six-zone anchors (R4 brief)", () => {
  it("zone 1 + zone 2 own their roots, once each", () => {
    expect((rd.match(/data-testid="run-summary"/g) ?? []).length).toBe(1);
    expect((rd.match(/data-testid="workflow-timeline"/g) ?? []).length).toBe(1);
    expect((rd.match(/data-testid="workflow-bar"/g) ?? []).length).toBe(1);
  });
  it("zone 3+4: ONE paged stream mount for BOTH arms (no rail-conditional event stream)", () => {
    expect((rd.match(/<EventsSection/g) ?? []).length).toBe(1);
    expect(rd).toMatch(/ds\[0\] && <EventsSection/);
    // the mount is NOT inside a rail ? : branch: the only ternary arms left
    // are recCard (generic-only card) and the rail companion.
    expect(rd).not.toMatch(/rail\s*\?[\s\S]{0,400}<EventsSection/);
  });
  it("zone 6: the methodology rail hosts the ladder, the verification TABLE, relations and completeness", () => {
    expect(rd).toContain('data-testid="methodology-rail"');
    expect(rd).toContain('data-testid="recognition-ladder"');
    expect(rd).toContain('data-testid="verification-table"');
    expect(rd).toContain('data-testid="relations-list"');
    expect(rd).toContain('data-testid="evidence-completeness"');
    expect(rd).toContain("verificationLadderRows(");
    expect(rd).toContain("verificationStatusCounts(");
  });
});

describe("the cockpit-rail disposition: keep-as-companion (R4 ruling)", () => {
  it("SuperpowersWorkflow stays mounted — exactly once, INSIDE zone 2, below the bar", () => {
    expect((rd.match(/<SuperpowersWorkflow/g) ?? []).length).toBe(1);
    const barAt = rd.indexOf('data-testid="workflow-bar"');
    const railAt = rd.indexOf("<SuperpowersWorkflow");
    const factAt = rd.indexOf('id="fact-stream"');
    expect(barAt).toBeGreaterThan(0);
    expect(railAt).toBeGreaterThan(barAt); // under the two-track timeline
    expect(railAt).toBeLessThan(factAt);  // above the collapsible fact stream
  });
  it("the rail gate still routes through railRows(detail) only (v0.0.6 law intact)", () => {
    expect(rd).toMatch(/railRows\(detail\)/);
  });
});

describe("collision-free shape laws (the MUST-fix <=400px pane, CSS faces)", () => {
  it("timeline labels clip to their segment box (single-layer truncation, never a nowrap spillover)", () => {
    const lab = theme.match(/\.wt-lab\s*{[^}]*}/)?.[0] ?? "";
    expect(lab).toMatch(/white-space:\s*nowrap/);
    expect(lab).toMatch(/overflow:\s*hidden/);
    expect(lab).toMatch(/text-overflow:\s*ellipsis/);
    expect(lab).toMatch(/position:\s*absolute/);
  });
  it("the bar geometry rides the shipped bar tokens (run 10px / track 22px)", () => {
    expect(theme).toMatch(/\.wt-run\s*{[^}]*var\(--bar-run\)/);
    expect(theme).toMatch(/\.wt-track\s*{[^}]*var\(--bar-track\)/);
  });
  it("narrow containers fold the companion rail into the spine (container clone of the 639px media law)", () => {
    expect(theme).toMatch(/@container\s+rundetail\s+\(max-width:\s*719px\)/);
    const block = theme.slice(theme.indexOf("@container rundetail (max-width: 719px)"));
    expect(block).toMatch(/\.sp-rail\s*{\s*flex-direction:\s*column/);
    // the ORIGINAL media rule stays the phone face (pin in stepsModel.test)
    expect(theme).toMatch(/@media\s*\(max-width:\s*639px\)/);
  });
  it("the flow/rail split is a container query, and the view has zero JS width branching", () => {
    expect(theme).toMatch(/@container\s+rundetail\s+\(min-width:\s*900px\)/);
    expect(rd).not.toMatch(/innerWidth|matchMedia|useViewportWidth/);
  });
});

describe("zone-3 filter discipline (backend fields only, no derivation)", () => {
  // F-R4-R2 hardening (R5): the review found arm C — hoisting
  // event.occurred_at to a local and comparing it inside the predicate —
  // SURVIVED the full suite behind the "cannot be narrowed" copy. The
  // pin is therefore STRUCTURAL: the filter expression itself is pinned
  // verbatim, eventMatchesStage has exactly ONE call site, occurred_at
  // occurs exactly ONCE in the whole file (the EventRow clock display),
  // and the view owns ZERO clock primitives. A silent time-window
  // narrowing can no longer hide behind any of them. The behavioral
  // half of the recipe (adjacent-timestamp corpus, no narrowing) lives in
  // runModel.test.ts — F-R4-R2 corpus.
  it("the filter expression is pinned verbatim — ONE structural call site of eventMatchesStage", () => {
    expect(rd).toMatch(
      /const shown = stage && canNarrow \? items\.filter\(\(e\) => eventMatchesStage\(e, stage\)\) : items;/);
    expect((rd.match(/eventMatchesStage\(/g) ?? []).length).toBe(1);
    expect((rd.match(/stageFilterTally\(/g) ?? []).length).toBe(1);
    expect(rd).toContain("eventMatchesStage(e, stage)");
  });
  it("occurred_at exists in the view exactly ONCE — as the EventRow clock display", () => {
    expect((rd.match(/occurred_at/g) ?? []).length).toBe(1);
    expect(rd).toContain("fmtTime(event.occurred_at)");
    expect(rd).not.toMatch(/Date\.parse|new Date|Date\.now/);
  });
  it("a stage without the worker carrier states the inability to narrow (no silent filter)", () => {
    expect(rd).toMatch(/data-testid="stage-filter-note"/);
    expect(rd).toContain("the stream cannot be narrowed");
    // the narrowing gate is the carrier boolean — nothing else branches it
    expect(rd).toContain("const canNarrow = Boolean(stage?.sessionId);");
  });
  it("the inspector is INLINE: an expanded row renders the selected face + the payload pre (zero modal/dialog)", () => {
    expect(rd).toContain("ds-row-selected");
    expect(rd).not.toMatch(/dialog|modal|<portal|createPortal/i);
  });
});
