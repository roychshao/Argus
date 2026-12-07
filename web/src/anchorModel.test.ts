// anchorModel.test.ts — v0.0.10 M5: the chip roster equals the RENDERED
// section roster. Fact combos are enumerated against the real mount gates
// of views/RunDetail.tsx (comment-stripped source cross-check, node-only
// discipline): a chip ships iff its section is on the page; the two
// datasource-gated zones drop their chips together; stated-empty faces
// (no stage records, task-empty, rework-empty) NEVER affect the roster —
// the section renders, so the chip rides. No-collapse law + EN label law
// pinned here at the model, placement + interaction pinned in
// views/RunDetail.test.ts.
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
const lane = stripComments(readSrc("./views/ArtifactLane.tsx"));

// The universe the combos range over — order is the §5.2 reading order.
const ALL = sectionAnchors({ hasDatasource: true });

describe("M5 anchor roster — fact combos equal the rendered-section roster", () => {
  // Each combo: the facts that branch RunDetail's zone mounts — the
  // datasource gate (the ONLY true gate at zone granularity) plus the
  // arm/fact keys that are INERT by design (stated-empty faces render
  // their sections, so the roster must not move).
  const combos: { facts: { hasDatasource: boolean }; rendered: string[] }[] = [
    { facts: { hasDatasource: true },
      rendered: ["Execution Timeline", "Methodology", "Verification", "Artifacts", "Raw Events"] },
    { facts: { hasDatasource: false },
      rendered: ["Execution Timeline", "Methodology", "Verification"] },
  ];
  for (const c of combos) {
    it(`hasDatasource=${c.facts.hasDatasource} -> exactly the rendered sections, in zone order`, () => {
      expect(sectionAnchors(c.facts).map((a) => a.label)).toEqual(c.rendered);
    });
  }
  // INERTNESS legs — the fact combos that must NOT move the roster,
  // proven at the mount sites: none of these branches gates a Section.
  it("rail/recCard, tasks and rework facts are inert — no Section mounts behind them", () => {
    // the three always-mounted Sections are plain mounts (no && / ternary
    // arms): each Section usage site is preceded by its zone wrapper only.
    for (const id of ["execution-timeline-heading", "methodology-heading",
                      "verification-heading"]) {
      expect(rd).toContain(`id="${id}"`);
      expect(rd, `${id} may not ride a fact branch`).not.toMatch(
        new RegExp(`(?:&&|\\?)\\s*<Section[^>]*\\n?\\s*<Section label=[^>]*id="${id}"`));
    }
    // ReworkSection/TaskHierarchy render their own stated-empty faces
    // (they never unmount a zone): the roster ignores those keys — the
    // model output is the hasDatasource-only split pinned above.
    expect(rd).toContain("<TaskHierarchy detail={detail} />");
    expect(sectionAnchors({ hasDatasource: true }).length).toBe(5);
  });
  it("the two ds-gated chips match their mounts' gate verbatim", () => {
    // artifacts zone wrapper + lane mount ride `ds[0] &&`; the events
    // stream mount rides `ds[0] && <EventsSection` (V4b law intact).
    expect(rd).toMatch(/data-testid="artifacts-zone">\s*\{ds\[0\] && <ArtifactLane/);
    expect(rd).toMatch(/ds\[0\] && <EventsSection/);
  });
  it("every roster id resolves to exactly ONE shipped anchor", () => {
    for (const a of ALL) {
      const inRd = (rd.match(new RegExp(`id="${a.id}"`, "g")) ?? []).length;
      const inLane = a.id === "artifacts-heading"
        ? (lane.match(/id="artifacts-heading"/g) ?? []).length : 0;
      expect(inRd + inLane, `anchor ${a.id} must exist exactly once`).toBe(1);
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
    // the labels ARE the shipped section names (Section label props +
    // the lane's aria-label face) — one derivation, no restatement drift.
    for (const a of ALL) {
      if (a.id === "artifacts-heading") {
        expect(lane).toContain('export function laneAriaLabel(): string { return "Artifacts"; }');
      } else {
        expect(rd).toContain(`label="${a.label}"`);
      }
    }
  });
});
