// OverviewBadges.test.ts — 12/12 full-cut REWRITE: the badge strip is the
// FACT-only trio (status chip rides the header; the strip carries the
// tasks + declared-profile faces). The old recognition/outcome/evidence
// badge pins (overviewBadges() model, badge-${b.key} cells, source-field
// titles, recCard integration) are CUT with the identification faces.
// Pinned here: the two-state tasks badge, the two-state profile badge,
// the stated-absence faces (never blank), token-only/href-free code,
// and the RunDetail integration (single mount, both arms).
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

describe("OverviewBadges component surface — the fact-only trio", () => {
  const comp = stripComments(readSrc("./OverviewBadges.tsx"));
  it("root anchor data-testid=\"overview-badges\" exactly once", () => {
    expect((comp.match(/data-testid="overview-badges"/g) ?? []).length).toBe(1);
  });
  it("the tasks badge is TWO-STATE on the wire fact (observed / no task data)", () => {
    expect(comp).toContain("detail.tasks ?");
    expect(comp).toContain("Tasks observed");
    expect(comp).toContain("No task data");
    // stated absence: the null arm renders a WORD, never blank
    expect(comp).not.toMatch(/\?\s*""\s*:/);
  });
  it("the profile badge is TWO-STATE on the DECLARED face (id + display prose)", () => {
    expect(comp).toContain("detail.profile_meta ?");
    expect(comp).toContain("No declared profile");
    // K4/K5 minimal face: id + display prose ONLY — no grammar, no identity
    expect(comp).toContain("detail.profile_meta.display_name ?? detail.profile_meta.id");
    expect(comp).toContain("title={`profile: ${detail.profile_meta.id}`}");
  });
  it("every badge states its SOURCE field (title attr) — source field documented", () => {
    expect(comp).toContain('title="tasks: wire projection observed"');
    expect(comp).toContain('title="tasks: no task fact in this run\'s stream"');
    expect(comp).toContain('title="profile: no declared profile face on this run"');
  });
  it("zero href, zero hex colors (token-only law)", () => {
    expect(comp).not.toMatch(/href=/);
    expect(comp).not.toMatch(/#[0-9a-fA-F]{3,6}\b/);
  });
  it("12/12 full-cut: no identification token in the shipped code", () => {
    for (const bad of ["methodology", "Methodology", "recognition",
                       "outcomeModel", "deriveOutcome", "evidenceModel",
                       "fingerprint", "Sdd"]) {
      expect(comp, `badge strip must not carry ${bad}`).not.toContain(bad);
    }
  });
});

describe("RunDetail integration — zone 1 carries the badge strip", () => {
  const rd = stripComments(readSrc("./RunDetail.tsx"));
  it("Overview renders OverviewBadges (single mount, both arms — zone 1 is shared)", () => {
    expect((rd.match(/<OverviewBadges/g) ?? []).length).toBe(1);
    expect(rd).toContain("OverviewBadges detail={detail}");
  });
  it("the OLD recognition card left with the cut (zero trace)", () => {
    expect(rd).not.toContain("recCard");
    expect(rd).not.toContain("recognition");
  });
});
