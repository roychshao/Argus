// OverviewBadges.test.ts — v0.0.7.1 T4 structural pins (node-only, repo
// no-jsdom discipline). The independence LAW is pinned purely in
// outcomeModel.test.ts (four sources, mutate-one-changes-one); this file
// pins the render surface: anchors, no single green badge, RunDetail
// integration, and the token-only/href-free code rules.
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

describe("OverviewBadges component surface", () => {
  const comp = stripComments(readSrc("./OverviewBadges.tsx"));
  it("root anchor data-testid=\"overview-badges\" exactly once + one cell per key", () => {
    expect((comp.match(/data-testid="overview-badges"/g) ?? []).length).toBe(1);
    expect(comp).toContain("badge-${b.key}");
  });
  it("the component renders overviewBadges() output ONLY — zero derivation inside", () => {
    expect(comp).toContain("overviewBadges(");
    // no status arithmetic or rollup branches live in the component:
    expect(comp).not.toMatch(/\.filter\(|reduce\(/);
    expect(comp).not.toContain("\"passed\"");
    expect(comp).not.toContain("deriveOutcome");
  });
  it("zero href, zero hex colors (token-only law)", () => {
    expect(comp).not.toMatch(/href=/);
    expect(comp).not.toMatch(/#[0-9a-fA-F]{3,6}\b/);
  });
  it("every cell states its SOURCE field (title attr) — 來源欄位 documented", () => {
    expect(comp).toContain("title={b.source}");
    expect(comp).toContain("b.source");
  });
});

describe("RunDetail integration — zone 1 carries the four badges", () => {
  const rd = stripComments(readSrc("./RunDetail.tsx"));
  it("Overview renders OverviewBadges (single mount, both arms — zone 1 is shared)", () => {
    expect((rd.match(/<OverviewBadges/g) ?? []).length).toBe(1);
    expect(rd).toContain("OverviewBadges detail={detail}");
  });
  it("the recognition explanation card lists the rule-hit evidence (不畫假 stage)", () => {
    expect(rd).toContain("recCard");
    expect(rd).toContain("recognitionCopy");
    expect(rd).toContain("data-testid=\"recognition-evidence\"");
  });
  it("RunDetail itself ships zero hex colors and no simplified glyphs in copy", () => {
    expect(rd).not.toMatch(/#[0-9a-fA-F]{3,6}\b/);
    expect(rd).not.toMatch(/[证观显来录说调运图页线实时为义书传离种强写学审设试读态处员际发变艺独顾预领]/);
  });
});
