// VerificationPanel.test.ts — v0.0.7.1 T4 DOM/wording structural pins
// (node-only vitest, repo no-jsdom discipline; pure exported copy tables
// are exercised directly, render-shape laws ride the source-grep pattern
// established by stepsModel.test.ts / ArtifactLane.test.ts).
//
// Pins (owner brief §3/§6, plan Task-4 step 1):
//  * the FIVE verification status words and the confirmed/inferred
//    strength words ride ONE literal source (this file's exported table);
//  * self_reported rows render the 「Claim」 chip and NEVER a success hue
//    (source grep of the branch — the adversarial visual nail);
//  * the green-only TDD copy is the brief verbatim 「測試通過；Not observed
//    RED」 — a 完整 cycle is only claimed for red-green + confirmed;
//  * panel root anchor data-testid="verification-panel" exactly once,
//    zero href, zero fetch (raw hops render from the record's raw_ref);
//  * RunDetail mounts it OUTSIDE the rail/generic ternary (both arms).
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import {
  CHECK_WORDS, EXIT_CODE_TEXT, GREEN_ONLY_TDD_TEXT, INFERRED_SUFFIX_TEXT,
  SELF_REPORTED_CHIP_TEXT, SELF_REPORTED_NOTE_TEXT, SOURCE_CARRIER_WORDS,
  STATUS_WORDS_V, STRENGTH_WORDS, TDD_CYCLE_WORDS, VERIF_EMPTY_TEXT,
  VERIF_HOPS_LABEL, VERIF_NOT_APPLICABLE_NOTE, checkWord, hopStrengthWord,
  sourceCarrierWords, statusWordV, strengthWord, tddCycleText,
} from "./VerificationPanel";

const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");
const panel = stripComments(readSrc("./VerificationPanel.tsx"));

describe("verification copy tables (single literal source, EN)", () => {
  it("status words: the five brief §3 states", () => {
    expect(statusWordV("passed")).toBe("Passed with evidence");
    expect(statusWordV("failed")).toBe("Failed with evidence");
    expect(statusWordV("partial")).toBe("Partially passed");
    expect(statusWordV("not_observed")).toBe("Outcome not observed");
    expect(statusWordV("not_applicable")).toBe("Not applicable");
    expect(Object.keys(STATUS_WORDS_V).sort()).toEqual(
      ["failed", "not_applicable", "not_observed", "partial", "passed"]);
  });
  it("strength words: confirmed/inferred (雙態，不升級)", () => {
    expect(strengthWord("confirmed")).toBe("Confirmed");
    expect(strengthWord("inferred")).toBe("Inferred");
    expect(hopStrengthWord("confirmed")).toBe("Traceable");
    expect(hopStrengthWord("inferred")).toBe("Inferred");
  });
  it("source carriers verbatim on the wire enum", () => {
    expect(sourceCarrierWords("exit_code")).toBe("exit_code");
    for (const s of ["ok", "exit_code", "status", "prose"] as const) {
      expect(SOURCE_CARRIER_WORDS).toHaveProperty(s);
      expect(sourceCarrierWords(s)).toBe(SOURCE_CARRIER_WORDS[s]);
    }
  });
  it("check words", () => {
    for (const c of ["test", "build", "lint", "review"] as const) {
      expect(checkWord(c)).toBe(CHECK_WORDS[c]);
    }
    expect(checkWord("future-check" as never)).toBe("future-check");
  });
  it("no simplified glyphs in ANY copy-table value", () => {
    const tables = [STATUS_WORDS_V, STRENGTH_WORDS, SOURCE_CARRIER_WORDS,
      CHECK_WORDS, TDD_CYCLE_WORDS] as Record<string, string>[];
    for (const t of tables) for (const v of Object.values(t)) {
      expect(v).not.toMatch(/[证观显来录说调运图页线实时为义书传离种强写学审设试读态处员际发变艺独顾预领]/);
    }
    for (const v of [GREEN_ONLY_TDD_TEXT, SELF_REPORTED_CHIP_TEXT,
      SELF_REPORTED_NOTE_TEXT, VERIF_EMPTY_TEXT, VERIF_NOT_APPLICABLE_NOTE,
      INFERRED_SUFFIX_TEXT, EXIT_CODE_TEXT, VERIF_HOPS_LABEL]) {
      expect(v).not.toMatch(/[证观显来录说调运图页线实时为义书传离种强写学审设试读态处员际发变艺独顾预领]/);
    }
  });
});

describe("TDD cycle copy law (brief §1 + RF-3)", () => {
  it("green-only rides the brief VERBATIM 「tests passed; RED not observed」", () => {
    expect(tddCycleText("green-only", "confirmed")).toBe(GREEN_ONLY_TDD_TEXT);
    expect(GREEN_ONLY_TDD_TEXT).toBe("tests passed; RED not observed");
  });
  it("a COMPLETE cycle is claimed only for red-green + confirmed strength", () => {
    expect(tddCycleText("red-green", "confirmed")).toBe(TDD_CYCLE_WORDS["red-green"]);
    // inferred pairing never claims completeness silently:
    expect(tddCycleText("red-green", "inferred"))
      .toBe(`${TDD_CYCLE_WORDS["red-green"]}${INFERRED_SUFFIX_TEXT}`);
    expect(tddCycleText("red-green-incomplete", "confirmed"))
      .toBe(TDD_CYCLE_WORDS["red-green-incomplete"]);
  });
  it("none -> empty string (the row renders no cycle line)", () => {
    expect(tddCycleText("none", "confirmed")).toBe("");
  });
});

describe("self-reported law (adversarial nail)", () => {
  it("chip is the 2-char 「Claim」; note says never upgraded", () => {
    expect(SELF_REPORTED_CHIP_TEXT).toBe("Claim");
    expect(SELF_REPORTED_NOTE_TEXT).toContain("self_reported");
    expect(SELF_REPORTED_NOTE_TEXT).toContain("never promoted");
  });
  it("the self_reported branch of the source NEVER cites a success hue", () => {
    const m = panel.match(/rec\.self_reported[\s\S]{0,500}/);
    expect(m, "self_reported render branch missing").toBeTruthy();
    expect(m![0]).not.toMatch(/success|bg-success/);
    expect(panel).toContain("vp-claim");
    expect(panel).toContain("SELF_REPORTED_CHIP_TEXT");
  });
});

describe("structure / DOM anchors", () => {
  it("root anchor data-testid=\"verification-panel\" exactly once", () => {
    expect((panel.match(/data-testid="verification-panel"/g) ?? []).length).toBe(1);
  });
  it("zero href, zero fetch (raw hops ride the record's raw_ref, expand-only)", () => {
    expect(panel).not.toMatch(/href=/);
    expect(panel).not.toMatch(/fetch\(|listRunEvents|getRunDetail/);
    expect(panel).toContain("raw_ref");
  });
  it("raw hop rows show event/source/exit_code/strength/raw_ref/ts columns", () => {
    expect(panel).toContain("data-testid=\"verification-hops\"");
    expect((panel.match(/data-testid=\{`verification-row-/g) ?? []).length).toBe(1);
    expect(panel).toContain("EXIT_CODE_TEXT");
    expect(panel).toContain("fmtTime");
  });
  it("empty arm states absence honestly (缺資料≠通過 wording)", () => {
    expect(VERIF_EMPTY_TEXT).toContain("No verification records observed");
    expect(VERIF_EMPTY_TEXT).toContain("neither mean");
    expect(panel).toContain("VERIF_EMPTY_TEXT");
  });
  it("RunDetail mounts the panel OUTSIDE the rail/generic ternary (both arms)", () => {
    const code = stripComments(readSrc("../views/RunDetail.tsx"));
    expect((code.match(/<VerificationPanel detail=\{detail\} \/>/g) ?? []).length).toBe(1);
    // v0.0.9 §5.2 pin-refresh: the mount sits BEFORE the ArtifactLane
    // mount (outcome evidence reads above the outputs lane; both stay
    // below/outside the ternary) and is never conditioned on `rail`:
    expect(code.indexOf("<VerificationPanel")).toBeLessThan(
      code.indexOf("<ArtifactLane"));
    expect(code).not.toMatch(/rail && <VerificationPanel|!rail && <VerificationPanel/);
    // the retired static zone-5 card is GONE (the panel replaces it):
    expect(code).not.toMatch(/ZONE5_GENERIC_TEXT/);
  });
  it("theme.css carries .vp-* rules with ZERO hex (token-only law)", () => {
    const theme = readSrc("../theme.css");
    const vpBlock = theme.slice(theme.indexOf(".vp-note"));
    expect(theme).toMatch(/\.vp-claim\s*{/);
    const vpRules = theme.match(/\.vp-[a-z-]+[^}]*}/g) ?? [];
    expect(vpRules.length).toBeGreaterThan(5);
    for (const rule of vpRules) expect(rule).not.toMatch(/#[0-9a-fA-F]{3,6}/);
    void vpBlock;
  });
  it("no percentage/probability strings in the shipped copy (R12)", () => {
    // COPY values only (a max-w-[45%] css utility is geometry, not copy):
    const tables = [STATUS_WORDS_V, STRENGTH_WORDS, SOURCE_CARRIER_WORDS,
      CHECK_WORDS, TDD_CYCLE_WORDS] as Record<string, string>[];
    const copy = tables.flatMap((t) => Object.values(t)).join(" ")
      + " " + [GREEN_ONLY_TDD_TEXT, INFERRED_SUFFIX_TEXT, SELF_REPORTED_CHIP_TEXT,
        SELF_REPORTED_NOTE_TEXT, VERIF_EMPTY_TEXT, VERIF_NOT_APPLICABLE_NOTE,
        EXIT_CODE_TEXT, VERIF_HOPS_LABEL].join(" ");
    expect(copy).not.toMatch(/\d\s*[%％]|機率|概率|probability/i);
  });
});
