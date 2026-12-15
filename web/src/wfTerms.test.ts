// wfTerms.test.ts — observation-face Task 8 (Q2 resolution): the
// EVIDENCE word + the lit dot for the `observed` status.
//
// The signed law (design Q2, #3 lifecycle truth): the run-level wire
// face emits `observed` (evidence-present) — NOT `done`. Reusing the
// `done` word ("Completed") would re-create the #3 overclaim confusion
// (a node-level observation is NOT workflow completion). So:
//  * stepStatusWord("observed") === "Observed" — a DISTINCT evidence
//    word, never "Completed";
//  * phaseDotClass("observed") === the lit dot class REUSING the done
//    hue (ds-dot ds-dot-success) — visual evidence-present, NO new CSS
//    claim (the same primitive the done face rides).
// The pre-cut vocabulary (done/failed/running/unknown/unobserved) is
// unchanged — regression-guarded here so the additive word never
// shadows an existing one.
import { describe, expect, it } from "vitest";
import {
  PHASE_UNOBSERVED_TEXT, PHASE_UNKNOWN_TEXT, phaseDotClass,
  stepStatusWord,
} from "./wfTerms";

describe("Task 8 (Q2) — stepStatusWord: `observed` is the EVIDENCE word", () => {
  it("observed -> \"Observed\" (a distinct word, never the done word)", () => {
    expect(stepStatusWord("observed")).toBe("Observed");
  });
  it("the observed word is NOT \"Completed\" (#3 lifecycle truth — no overclaim)", () => {
    // a node-level observation is evidence-present, NOT workflow
    // complete; reusing the done word would re-create the #3 confusion.
    expect(stepStatusWord("observed")).not.toBe(stepStatusWord("done"));
    expect(stepStatusWord("observed")).not.toBe("Completed");
  });
  it("the pre-cut vocabulary is unchanged (additive word shadows nothing)", () => {
    expect(stepStatusWord("done")).toBe("Completed");
    expect(stepStatusWord("failed")).toBe("Failed");
    expect(stepStatusWord("running")).toBe("Running");
    expect(stepStatusWord("unobserved")).toBe(PHASE_UNOBSERVED_TEXT);
    expect(stepStatusWord("unknown")).toBe(PHASE_UNKNOWN_TEXT);
    // off-vocabulary still degrades to the honest unknown word
    expect(stepStatusWord("bogus")).toBe(PHASE_UNKNOWN_TEXT);
  });
});

describe("Task 8 (Q2) — phaseDotClass: `observed` rides the LIT done hue", () => {
  it("observed -> the lit dot class reusing the done hue (no new CSS claim)", () => {
    expect(phaseDotClass("observed")).toBe("ds-dot ds-dot-success");
  });
  it("the observed dot IS the done dot (same class — evidence-present, no new hue)", () => {
    expect(phaseDotClass("observed")).toBe(phaseDotClass("done"));
  });
  it("the pre-cut dot vocabulary is unchanged (unobserved stays a hollow ring)", () => {
    expect(phaseDotClass("done")).toBe("ds-dot ds-dot-success");
    expect(phaseDotClass("failed")).toBe("ds-dot ds-dot-error");
    expect(phaseDotClass("running")).toBe("ds-dot ds-dot-running");
    expect(phaseDotClass("unknown")).toBe("ds-dot ds-dot-neutral");
    expect(phaseDotClass("unobserved")).toBe("ds-dot wf-dot-unobserved");
    // off-vocabulary / null still degrades to the neutral dot
    expect(phaseDotClass("bogus")).toBe("ds-dot ds-dot-neutral");
    expect(phaseDotClass(null)).toBe("ds-dot wf-dot-unobserved");
  });
});
