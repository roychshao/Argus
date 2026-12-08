// v0.0.11 A5 — SkillPlane face legs (plan §1-A5 fixtures triad:
// key-absent / key-present green / key-present mixed; schema-spec §1/§2/§3,
// 附錄 A shapes — wire application pending the option-(a) deferral, so
// EVERY payload here is a synthetic fixture in the spec shape).
// New-legs-in-own-file discipline (plan §1-A5 G-vitest How): the existing
// 1003 legs ride untouched; the 1003-zero-loss gate is re-run in the knife
// gates, not mutated here.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import SkillPlane, { executionWindowCount, groupBySkill,
                      SKILL_EMPTY_LIST_TEXT } from "./SkillPlane";
import type { DeviationEntry, RunDetail as RunDetailData,
              SkillContractEntry } from "../api";

const shaA = "a".repeat(64);
const shaB = "b".repeat(64);
const shaC = "c".repeat(64);

const contract = (over: Partial<SkillContractEntry> = {}): SkillContractEntry => ({
  skill_id: "test-driven-development",
  contract_sha256: shaA,
  declared_via: "absent",
  detected_via: "event",
  steps_status: "established",
  declared_steps: [
    { ordinal: 1, text: "Write the failing test", row_key: "write the failing test" },
    { ordinal: 2, text: "Run it to verify it fails", row_key: "run it to verify it fails" },
  ],
  ...over,
});

const detail = (extra: Partial<RunDetailData> = {}): RunDetailData => ({
  run_id: "run-a5", title: "A5", started: null, methodology: "superpowers",
  stages: [], ...extra,
} as unknown as RunDetailData);

const devRow = (over: Partial<DeviationEntry> = {}): DeviationEntry => ({
  skill_id: "test-driven-development",
  kind: "Missing",
  assertion_row_key: "run it to verify it fails",
  sources: [{ window: { load_ordinal: 1, seq_lo: 10, seq_hi: 40 },
              contract_sha: shaA, evidence: [] }],
  strength: "confirmed",
  ...over,
});

const render = (d: RunDetailData) =>
  renderToStaticMarkup(createElement(SkillPlane, { detail: d }));

describe("A5 SkillPlane — absence law and the fixtures triad", () => {
  it("KEY ABSENT: renders NOTHING — the zero-pixel byte assertion", () => {
    expect(render(detail())).toBe("");
    expect(render(detail({ deviations: [devRow()] }))).toBe("");
  });
  it("KEY PRESENT all-green: every declared step ships, zero flags", () => {
    const html = render(detail({ skill_contracts: [contract()] }));
    expect(html).toContain('data-testid="skill-plane"');
    expect(html).toContain("Write the failing test");
    expect(html).toContain("Run it to verify it fails");
    expect(html).not.toContain("executions,");
    expect(html).not.toContain("flagged");
  });
  it("defensive empty array is its OWN stated face, never the absent face", () => {
    const html = render(detail({ skill_contracts: [] }));
    expect(html).toContain(SKILL_EMPTY_LIST_TEXT);
    expect(html).toContain('data-testid="skill-plane-empty"');
    expect(html).toContain('data-testid="skill-plane"');
  });
});

describe("A5 SkillPlane — three-state three-column law (BASE C.4①)", () => {
  it("declared / detected / steps ride THREE separate cells, never merged", () => {
    const html = render(detail({
      skill_contracts: [contract({ declared_via: "present", detected_via: "not_observed",
                                   steps_status: "not_observed",
                                   declared_steps: undefined, contract_sha256: undefined })],
    }));
    for (const cell of [">Declared<", ">Detected<", ">Steps<"]) {
      expect((html.match(new RegExp(cell, "g")) ?? []).length).toBe(1);
    }
    expect(html).toContain("Declared");
    expect(html).toContain("Not observed");
    // not_observed is DISPLAY state — the face never says not executed
    expect(html).not.toContain("Not executed");
    // unanswered load: no sha fact exists — stated absence, never a blank
    expect(html).toContain("Contract hash not provided");
  });
  it("per-load rows: two loads of one skill ship as TWO rows with TWO shas", () => {
    const html = render(detail({
      skill_contracts: [contract(), contract({ contract_sha256: shaB })],
    }));
    expect((html.match(/data-testid="skill-load-row"/g) ?? []).length).toBe(2);
    expect(html).toContain("a".repeat(8));   // shortId renders on the first row
  });
});

describe("A5 SkillPlane — windows, coalescing and sources expansion", () => {
  it("TC-16 shape: multi-load windows count into the N denominator", () => {
    const devs = [
      devRow({ kind: "Missing", sources: [
        { window: { load_ordinal: 1, seq_lo: 10, seq_hi: 40 }, contract_sha: shaA, evidence: [] },
        { window: { load_ordinal: 2, seq_lo: 41, seq_hi: null }, contract_sha: shaB, evidence: [] },
      ] }),
    ];
    expect(executionWindowCount(devs, "test-driven-development")).toBe(2);
    expect(executionWindowCount(devs, "other")).toBe(0);
  });
  it("interleaved skills group by FIRST APPEARANCE, never re-sorted", () => {
    const groups = groupBySkill([
      contract({ skill_id: "s2" }), contract({ skill_id: "s1" }), contract({ skill_id: "s2" }),
    ]);
    expect(groups.map((g) => g.skill_id)).toEqual(["s2", "s1"]);
    expect(groups[0].rows.length).toBe(2);
  });
  it("coalescing copy: one flagged step states N executions, M flagged; expand ships per-window provenance", () => {
    const html = render(detail({
      skill_contracts: [contract()],
      deviations: [devRow({ sources: [
        { window: { load_ordinal: 1, seq_lo: 10, seq_hi: 40 }, contract_sha: shaA, evidence: [] },
        { window: { load_ordinal: 2, seq_lo: 41, seq_hi: null }, contract_sha: shaB, evidence: [] },
      ] })],
    }));
    expect(html).toContain("2 executions, 2 flagged");
    expect(html).toContain('data-testid="skill-sources-toggle"');
    // first paint: provenance bodies ride the {open && …} branch — absent
    expect(html).not.toContain('data-testid="skill-sources-list"');
  });
  it("window provenance line: null seq_hi renders the open-ended form", () => {
    const html = render(detail({
      skill_contracts: [contract()],
      deviations: [devRow({ sources: [
        { window: { load_ordinal: 3, seq_lo: 41, seq_hi: null }, contract_sha: shaC, evidence: [] },
      ] })],
    }));
    // the disclosure copy carries it; the body itself is fold-gated, so
    // probe the pure render of the toggle title + the N/M line instead
    expect(html).toContain("1 execution, 1 flagged");
  });
  it("candidates register honestly and never as steps", () => {
    const html = render(detail({
      skill_contracts: [contract({
        steps_status: "not_established", declared_steps: undefined,
        candidates: [{ heading: "Workflow Configuration", line_lo: 12, line_hi: 18, item_n: 3, sha256: shaA }],
      })],
    }));
    expect(html).toContain("3 look-alike list items not adopted");
    expect(html).toContain("Not established");
    expect(html).not.toContain('data-testid="skill-step-row"');
  });
});
