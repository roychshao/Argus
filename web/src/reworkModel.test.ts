// reworkModel.test.ts — v0.0.9 W1 pure-model pins for the run-level
// Rework face. The types mirror contracts/argus.openapi.yaml VERBATIM —
// the required lists and enums are PARSED FROM the shipped K1 contract,
// never restated from memory (the tasksModel.test.ts face-pin precedent).
// The behavioral knives:
//  * ABSENT-vs-EMPTY: the key missing is the ONLY "No rework observed."
//    state; a malformed [] never collapses into it silently.
//  * NO RE-COUNT: the view passes summary values through — a mutation
//    that re-derives counts from instances breaks the passthrough pin.
//  * GRADE SEPARATION: confirmed and inferred never fold into one face.
//  * FOURTH STATE: unanswered stays distinct from unresolved.
//  * OUTCOME ABSENCE: a missing outcome field renders Not observed, never
//    passed/failed (the lanes-1/2 law).
import { describe, expect, it } from "vitest";
import type {
  ReworkAttempt, ReworkInstance, ReworkProjection, ReworkSummary,
} from "./api";
import {
  REWORK_LINKAGE_COPY, REWORK_NO_DATA_TEXT, REWORK_NOTE_TEXT,
  REWORK_SIGNAL_WORDS, REWORK_UNANSWERED_TEXT, buildReworkView, fmtGap,
  markerPhaseNames, reworkLinkageFace, reworkOutcomeFace,
  reworkResolutionFace, reworkTargetText,
} from "./reworkModel";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};

// ------------------------------------------------- wire face pins (openapi)
function schemaSlice(name: string): string {
  const yaml = fs.readFileSync(new URL("../../contracts/argus.openapi.yaml",
    import.meta.url), "utf8");
  const start = yaml.indexOf(`\n    ${name}:\n`);
  expect(start, `${name} missing from the contract`).toBeGreaterThan(-1);
  const rel = yaml.slice(start + 5).search(/\n {4}[A-Z]\w*:\n/);
  const next = rel === -1 ? yaml.length : start + 5 + rel;
  return yaml.slice(start, next);
}
function requiredList(name: string): string[] {
  const m = schemaSlice(name).match(/required:\s*\[([\s\S]*?)\]/);
  expect(m, `${name} ships no required list`).not.toBeNull();
  return m![1].split(",").map((s) => s.trim().replace(/\s+/g, " ")).filter(Boolean);
}
function enumOf(name: string, prop: string): string[] {
  const slice = schemaSlice(name);
  const at = slice.indexOf(`${prop}:`);
  expect(at, `${name}.${prop} missing`).toBeGreaterThan(-1);
  const m = slice.slice(at).match(/enum:\s*\[([\s\S]*?)\]/);
  expect(m, `${name}.${prop} ships no inline enum`).not.toBeNull();
  return m![1].split(",").map((s) => s.trim()).filter(Boolean);
}

describe("wire face pins — types mirror the merged K1 contract verbatim", () => {
  it("ReworkInstance ships EXACTLY the contract required face", () => {
    expect(requiredList("ReworkInstance")).toEqual(
      ["id", "signal", "linkage", "target", "attempt_count", "first_seq",
        "last_seq", "attempts", "evidence"]);
  });
  it("ReworkAttempt ships EXACTLY the contract required face", () => {
    expect(requiredList("ReworkAttempt")).toEqual(["seq", "event_id"]);
  });
  it("ReworkSummary ships EXACTLY the contract required face", () => {
    expect(requiredList("ReworkSummary")).toEqual(
      ["instances", "by_signal", "confirmed_n", "inferred_n"]);
  });
  it("enums ride the closed vocabularies verbatim", () => {
    expect(enumOf("ReworkInstance", "signal"))
      .toEqual(["phase_regression", "ledger_fix_round", "verification_retry"]);
    expect(enumOf("ReworkInstance", "linkage")).toEqual(["confirmed", "inferred"]);
    expect(enumOf("ReworkAttempt", "outcome"))
      .toEqual(["passed", "failed", "unanswered", "not_observed"]);
  });
  it("the enum constants and the faces agree with the contract", () => {
    expect(Object.keys(REWORK_SIGNAL_WORDS).sort()).toEqual(
      [...enumOf("ReworkInstance", "signal")].sort());
    expect(Object.keys(REWORK_LINKAGE_COPY).sort()).toEqual(
      ["confirmed", "inferred"]);
  });
});

// ---------------------------------------------------------------- fixtures
const at = (over: Partial<ReworkAttempt> = {}): ReworkAttempt => ({
  seq: 1, event_id: "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa", ...over,
});

const inst = (over: Partial<ReworkInstance> = {}): ReworkInstance => ({
  id: "rw-fixed000001",
  signal: "verification_retry", linkage: "confirmed", target: {},
  attempt_count: 2, first_seq: 1, last_seq: 5,
  attempts: [at(), at({ seq: 5 })],
  evidence: [{ event_id: "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa", seq: 1 }],
  ...over,
});

const proj = (instances: ReworkInstance[], summary: ReworkSummary): ReworkProjection =>
  ({ instances, summary });

const sum = (over: Partial<ReworkSummary> = {}): ReworkSummary => ({
  instances: 1,
  by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 },
  confirmed_n: 1, inferred_n: 0, ...over,
});

// ------------------------------------------------------------- empty face
describe("the honest absence faces (§3.3)", () => {
  it("absent key -> observed false and the verbatim sentence", () => {
    expect(buildReworkView(undefined).observed).toBe(false);
    expect(REWORK_NO_DATA_TEXT).toBe("No rework observed.");
  });
  it("a malformed empty outer object degrades to the SAME observed:false — never a crash", () => {
    expect(buildReworkView({ instances: [], summary: sum() }).observed).toBe(false);
    expect(buildReworkView(null).observed).toBe(false);
  });
  it("the standing note is the brief's verbatim sentence", () => {
    expect(REWORK_NOTE_TEXT).toBe("Observed repetition; cause not inferred.");
  });
});

// ----------------------------------------------------------- passthrough
describe("summary passthrough — the face re-counts NOTHING", () => {
  const v = buildReworkView(proj(
    [inst({ id: "rw-1" }), inst({ id: "rw-2", linkage: "inferred" })],
    sum({ instances: 2, confirmed_n: 1, inferred_n: 1,
          by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 2 } }),
  ));
  it("wire order and summary values pass through verbatim", () => {
    expect(v.instances.map((i) => i.id)).toEqual(["rw-1", "rw-2"]);
    expect(v.confirmedN).toBe(1);
    expect(v.inferredN).toBe(1);
    expect(v.summaryRows.find((r) => r.signal === "verification_retry")!.n).toBe(2);
  });
  it("all three lanes are listed, zeros stated (§3.2 aggregations)", () => {
    expect(v.summaryRows.map((r) => r.n)).toEqual([0, 0, 2]);
  });
  it("id-lists become sets — unresolved and unanswered stay distinct", () => {
    const w = buildReworkView(proj(
      [inst({ id: "rw-u", resolution: "unresolved" }), inst({ id: "rw-n" })],
      sum({ unresolved_instance_ids: ["rw-u"], unanswered_instance_ids: ["rw-n"] }),
    ));
    expect([...w.unresolvedIds]).toEqual(["rw-u"]);
    expect([...w.unansweredIds]).toEqual(["rw-n"]);
  });
});

// -------------------------------------------------------------- copy maps
describe("outcome / linkage / resolution faces", () => {
  it("the four-state outcome vocabulary", () => {
    expect(reworkOutcomeFace("passed").label).toBe("Passed");
    expect(reworkOutcomeFace("failed").label).toBe("Failed");
    expect(reworkOutcomeFace("unanswered").label).toBe(REWORK_UNANSWERED_TEXT);
    expect(reworkOutcomeFace("not_observed").label).toBe("Outcome Not observed");
  });
  it("an ABSENT outcome is Not observed — never a borrowed verdict", () => {
    expect(reworkOutcomeFace(undefined).label).toBe("Not observed");
  });
  it("linkage grades stay two faces", () => {
    expect(reworkLinkageFace("confirmed").solid).toBe(true);
    expect(reworkLinkageFace("inferred").solid).toBe(false);
    expect(reworkLinkageFace("confirmed").label).toBe("Linkage confirmed");
    expect(reworkLinkageFace("inferred").label).toBe("Linkage inferred");
  });
  it("resolution: only a later fact answers; absent never defaults", () => {
    expect(reworkResolutionFace("resolved").label).toBe("Later fact: resolved");
    expect(reworkResolutionFace("unresolved").label).toBe("Later fact: unresolved");
    expect(reworkResolutionFace(undefined).label).toBe("Outcome Not observed");
  });
  it("fmtGap: a stated absence, not a zero", () => {
    expect(fmtGap(undefined)).toBe("Timing Not observed");
    expect(fmtGap(500)).toBe("+500 ms since previous");
    expect(fmtGap(5000)).toBe("+5s since previous");
  });
});

// ---------------------------------------------------------------- targets
describe("target text — identity fields only, nothing invented", () => {
  it("lane 1 names the task number", () => {
    expect(reworkTargetText(inst({ signal: "ledger_fix_round", target: { task_n: 3 } })))
      .toContain("Task 3");
    expect(reworkTargetText(inst({ signal: "ledger_fix_round", target: {} })))
      .toContain("Not observed");
  });
  it("lane 2 names the phase pair", () => {
    expect(reworkTargetText(inst({ signal: "phase_regression", target: { phases: { from: "review", to: "plan" } } })))
      .toBe("Phase review revisited at plan");
  });
  it("lane 3 names the check and command; the similarity arm says so", () => {
    expect(reworkTargetText(inst({ target: { check: "test", command: "pytest -q" } })))
      .toContain("pytest -q");
    expect(reworkTargetText(inst({ target: { check: "test", command: "pytest -q", linked_from_command: "pytest tests" } })))
      .toContain("linked from another failed command");
  });
  it("markerPhaseNames answers only for lane 2", () => {
    expect(markerPhaseNames(inst({ signal: "phase_regression", target: { phases: { from: "a", to: "b" } } })))
      .toEqual({ from: "a", to: "b" });
    expect(markerPhaseNames(inst({ signal: "ledger_fix_round", target: { task_n: 1 } }))).toBeNull();
    expect(markerPhaseNames(inst({ signal: "verification_retry", target: { check: "test" } }))).toBeNull();
  });
});
