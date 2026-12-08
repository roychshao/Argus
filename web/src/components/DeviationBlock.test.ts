// v0.0.11 A5 — DeviationBlock face legs (plan §1-A5: five catalogue rows,
// mixed-never-green, absence laws; schema-spec §4/§5 附錄 A shapes — wire
// application pending the option-(a) deferral, fixture-fed payloads).
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import DeviationBlock, { DEVIATION_KIND_ORDER, NO_DEVIATIONS_TEXT } from "./DeviationBlock";
import type { DeviationEntry, RunDetail as RunDetailData,
              VerificationRecord } from "../api";

const shaA = "a".repeat(64);
const shaB = "b".repeat(64);

const detail = (extra: Partial<RunDetailData> = {}): RunDetailData => ({
  run_id: "run-a5", title: "A5", started: null, methodology: "superpowers",
  stages: [], ...extra,
} as unknown as RunDetailData);

const row = (over: Partial<DeviationEntry> = {}): DeviationEntry => ({
  skill_id: "tdd",
  kind: "Missing",
  assertion_row_key: "write the failing test",
  sources: [{ window: { load_ordinal: 1, seq_lo: 3, seq_hi: 40 },
              contract_sha: shaA,
              evidence: [{ event_id: "e".repeat(12), seq: 9, raw_ref: "raw://ds/ev-9" }] }],
  strength: "confirmed",
  ...over,
});

const vrec = (over: Partial<VerificationRecord> = {}): VerificationRecord => ({
  id: "v1", check: "test", status: "partial", self_reported: false,
  tool: "pytest", command: "pytest -q", evidence: [],
  links: { step: null, artifacts: [] },
  tdd: { cycle: "none", red: null, green: null, strength: "confirmed" },
  ...over,
} as VerificationRecord);

const render = (d: RunDetailData) =>
  renderToStaticMarkup(createElement(DeviationBlock, { detail: d }));

describe("A5 DeviationBlock — the absence laws", () => {
  it("NO KEY: renders NOTHING — zero pixels, the dark pixel-identity byte", () => {
    expect(render(detail())).toBe("");
  });
  it("KEY + EMPTY: the stated zero face, verbatim copy", () => {
    const html = render(detail({ deviations: [] }));
    expect(html).toContain(NO_DEVIATIONS_TEXT);
    expect(html).toContain("No deviations observed.");
    expect(html).toContain('data-testid="deviation-block-empty"');
  });
  it("absent vs empty can never conflate: distinct DOM roots", () => {
    expect(render(detail({ deviations: [] }))).not.toBe(render(detail()));
  });
});

describe("A5 DeviationBlock — the five-name catalogue", () => {
  it("the catalogue order is frozen (BASE §C.1 / REV4 §7)", () => {
    expect(DEVIATION_KIND_ORDER).toEqual(
      ["Missing", "Skipped", "Out of Order", "Modified", "Unverified"]);
  });
  it("one row per kind ships its name, identity key, strength word", () => {
    const html = render(detail({
      deviations: DEVIATION_KIND_ORDER.map((k) => row({ kind: k })),
    }));
    for (const k of DEVIATION_KIND_ORDER) {
      expect(html).toContain(`data-deviation-kind="${k}"`);
    }
    expect(html).toContain("write the failing test");
    expect(html).toContain("Confirmed");
    // anomaly dual-code: warning dot + word, never an error hue
    expect(html).not.toContain("bg-error");
  });
  it("sub_state renders its subdivision word (Unverified[not_executed])", () => {
    const html = render(detail({
      deviations: [row({ kind: "Unverified", sub_state: "not_executed" })],
    }));
    expect(html).toContain("Not executed");
    expect(html).toContain('data-deviation-kind="Unverified"');
  });
  it("not_observed_context renders verbatim and never gains a negative verdict", () => {
    const html = render(detail({
      deviations: [row({ kind: "Unverified", sub_state: "no_result",
                         not_observed_context: "ABSENCE VERDICT NOT YET DUE" })],
    }));
    expect(html).toContain("ABSENCE VERDICT NOT YET DUE");
    expect(html).toContain("No result");
    expect(html.toLowerCase()).not.toContain("never executed");
  });
  it("anomaly rows are NEVER folded away: every row ships in first paint", () => {
    const html = render(detail({
      deviations: [row({ kind: "Out of Order" }), row({ kind: "Missing" })],
    }));
    expect((html.match(/data-testid="deviation-row"/g) ?? []).length).toBe(2);
  });
  it("the coalescing row states N executions, M flagged; provenance is the fold, not the row", () => {
    const html = render(detail({
      deviations: [row({ sources: [
        { window: { load_ordinal: 1, seq_lo: 3, seq_hi: 40 }, contract_sha: shaA, evidence: [] },
        { window: { load_ordinal: 2, seq_lo: 41, seq_hi: null }, contract_sha: shaB, evidence: [] },
      ] }),
      row({ assertion_row_key: "run it green", sources: [
        { window: { load_ordinal: 2, seq_lo: 41, seq_hi: null }, contract_sha: shaB, evidence: [] },
      ] })],
    }));
    expect(html).toContain("2 executions, 2 flagged");
    expect(html).toContain("2 executions, 1 flagged");
    // sources[] bodies ride the disclosure branch — not first paint
    expect(html).not.toContain('data-testid="deviation-source-list"');
  });
  it("contract_versions chips ride the derived union, never a second family for observed_evidence", () => {
    const html = render(detail({
      deviations: [row({ contract_versions: [{ sha: shaA, load_ordinal: 1 }],
                         observed_evidence: [{ event_id: "z".repeat(12), seq: 1 }] })],
    }));
    expect(html).toContain("load 1");
    // the convenience projection NEVER renders as its own list (one fact
    // family, one rendering): the union's raw_ref cannot appear standalone
    expect((html.match(/raw:\/\/ds\/ev-9/g) ?? []).length)
      .toBeLessThanOrEqual(1);
  });
});

describe("A5 DeviationBlock — three-plane aggregate face (REV5 §4.1)", () => {
  it("mixed aggregate: the mandated copy renders, the tone is the anomaly slot, never whole-panel success", () => {
    const html = render(detail({
      deviations: [],
      verifications: [vrec({
        aggregate: "mixed",
        occurrences: [
          { verdict: "passed", window: { load_ordinal: 1, seq_lo: 3 }, contract_sha: shaA },
          { verdict: "failed", window: { load_ordinal: 2, seq_lo: 41 }, contract_sha: shaB },
          { verdict: "failed", window: { load_ordinal: 2, seq_lo: 44 }, contract_sha: shaB },
        ],
      })],
    }));
    expect(html).toContain("Partial pass (1 passed / 2 failed)");
    expect(html).toContain('data-aggregate="mixed"');
    // the failed occurrences are VISIBLE, never offset (PLANE-2 full list)
    expect((html.match(/data-testid="deviation-failed-occurrence"/g) ?? []).length).toBe(2);
    expect(html).toContain("bg-warning");
    // never-green law: the aggregate ROW's own tone slot is the warning
    // anomaly dot — the success hue may only appear inside the occurrence
    // rows (dual-coded per-occurrence truth), never as the row tone.
    const at = html.indexOf('data-aggregate="mixed"');
    const seg = html.slice(at, html.indexOf("<ul", at));
    expect(seg).toContain("bg-warning");
    expect(seg).not.toContain("bg-success");
    // the bare success word never renders on a mixed coordinate
    expect(html).not.toContain("All attempts passed");
  });
  it("class=S0 + aggregate=mixed is legal coexistence — this face never derives a class", () => {
    const html = render(detail({
      verifications: [vrec({ aggregate: "mixed",
                             occurrences: [{ verdict: "passed" }, { verdict: "failed" }] })],
    }));
    expect(html).toContain("Partial pass (1 passed / 1 failed)");
    expect(html).toContain("2 occurrences listed, failures never offset");
  });
  it("passed aggregate ships its own word; no-result stays neutral, never a failure hue", () => {
    const ok = render(detail({ verifications: [vrec({ aggregate: "passed",
      occurrences: [{ verdict: "passed" }] })] }));
    expect(ok).toContain("All attempts passed");
    const nr = render(detail({ verifications: [vrec({ aggregate: "no-result",
      occurrences: [{ verdict: null }] })] }));
    expect(nr).toContain("No outcome observed");
    expect(nr).toContain("Outcome not observed");
    expect(nr).not.toContain("bg-error");
  });
  it("PLANE keys absent on every record == zero pixels from this face (server today)", () => {
    const html = render(detail({ deviations: [row()], verifications: [vrec()] }));
    expect(html).not.toContain('data-testid="deviation-aggregate"');
  });
});
