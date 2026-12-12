// anchorModel.test.ts — 12/12 全砍 REWRITE: the chip roster equals the
// RENDERED section roster. The old 5-zone roster (Execution Timeline /
// Methodology / Verification / Artifacts / Raw Events) is CUT with the
// identification zones; the new roster is the fact-only four: Workflow /
// Tasks / Stages (always shipped — stated-empty faces are rendered
// content) + Raw Events (datasource-gated). Fact combos are enumerated
// against the real mount gates of views/RunDetail.tsx (comment-stripped
// source cross-check, node-only discipline): a chip ships iff its
// section is on the page. No-collapse law + EN label law pinned here at
// the model; placement + interaction pinned in views/RunDetail.test.ts.
import { describe, expect, it } from "vitest";
import { sectionAnchors } from "./anchorModel";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const rd = stripComments(readSrc("./views/RunDetail.tsx"));

// The universe the combos range over — order is the §5.2 reading order.
const ALL = sectionAnchors({ hasDatasource: true });

describe("M5 anchor roster — fact combos equal the rendered-section roster", () => {
  const combos: { facts: { hasDatasource: boolean }; rendered: string[] }[] = [
    { facts: { hasDatasource: true },
      rendered: ["Workflow", "Tasks", "Stages", "Raw Events"] },
    { facts: { hasDatasource: false },
      rendered: ["Workflow", "Tasks", "Stages"] },
  ];
  for (const c of combos) {
    it(`hasDatasource=${c.facts.hasDatasource} -> exactly the rendered sections, in zone order`, () => {
      expect(sectionAnchors(c.facts).map((a) => a.label)).toEqual(c.rendered);
    });
  }
  it("the three always-mounted Sections are plain mounts (no fact branch)", () => {
    for (const id of ["workflow-heading", "tasks-heading", "stages-heading"]) {
      expect(rd).toContain(`id="${id}"`);
      expect(rd, `${id} may not ride a fact branch`).not.toMatch(
        new RegExp(`(?:&&|\\?)\\s*<Section[^>]*\\n?\\s*<Section label=[^>]*id="${id}"`));
    }
  });
  it("the Raw Events chip matches its mount's gate verbatim (ds &&)", () => {
    expect(rd).toMatch(/\{ds && \(\s*<Section label="Raw Events" id="raw-events-heading">/);
  });
  it("every roster id resolves to exactly ONE shipped anchor", () => {
    for (const a of ALL) {
      const inRd = (rd.match(new RegExp(`id="${a.id}"`, "g")) ?? []).length;
      expect(inRd, `anchor ${a.id} must exist exactly once`).toBe(1);
    }
  });
  it("ids are unique across the roster (one button per section)", () => {
    const ids = ALL.map((a) => a.id);
    expect(new Set(ids).size).toBe(ids.length);
  });
});

describe("M5 label law — accessible section names, EN, no parentheses", () => {
  it("labels are non-empty, ASCII, paren-free and match the sections' names", () => {
    for (const a of ALL) {
      expect(a.label).toMatch(/^[A-Za-z][A-Za-z ]*$/);   // EN words only
      expect(a.label).not.toMatch(/[()（）]/);            // zero parentheses
    }
    for (const a of ALL) {
      expect(rd).toContain(`label="${a.label}"`);
    }
  });
});

describe("12/12 全砍 structural law — the anchor model carries no identification zones", () => {
  const src = stripComments(readSrc("./anchorModel.ts"));
  it("no methodology/verification/artifacts/timeline token in the model source", () => {
    for (const bad of ["methodology", "Methodology", "verification",
                       "Verification", "artifacts", "Artifacts",
                       "timeline", "Timeline", "rework", "Rework"]) {
      expect(src).not.toContain(bad);
    }
  });
  it("the roster is exactly the fact-only zones", () => {
    expect(ALL.map((a) => a.id)).toEqual(
      ["workflow-heading", "tasks-heading", "stages-heading", "raw-events-heading"]);
  });
});
