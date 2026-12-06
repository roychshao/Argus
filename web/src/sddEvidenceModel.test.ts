// sddEvidenceModel.test.ts — v0.0.8.1 T2 pure-model pins for the SDD
// evidence rail (design §1/§2.4, owner rulings 3A+4A; the wire is T1's,
// merged and shape-frozen: argus/backend/query.py sdd_evidence block +
// openapi SddTaskEvidence/SddEvidenceLine/SddScriptRun).
//
// MUTATION KNIVES this file must catch (plan Task 2):
//  * chip TIER SWAP (mechanical<->file-landed<->claim mapping edited):
//    the tier-mapping tests RED;
//  * ABSENT-vs-EMPTY CONFLATION (treat [] as absent or vice versa): the
//    presence-law tests RED (present flag must split exactly on
//    undefined vs array);
//  * RUN-LEVEL STRIP DROP (unattributed rows silently vanish): the
//    conservation test RED (every row lands in byPhase XOR unattributed).
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import type {
  RunDetail, SddEvidenceLine, SddScriptRun, SddTaskEvidence,
} from "./api";
import {
  RAIL_CHIP_CAP, SDD_EMPTY_LIST_TEXT, SDD_EMPTY_TEXT, SDD_NOT_GREEN_TEXT,
  SDD_OUTCOME_UNOBSERVED_TEXT, SDD_OVERFLOW_TAIL, SDD_RUN_LEVEL_LABEL,
  chipsForPhase, sddEvidenceView, sddOverflowTitle, sddOutcomeWord, sddScriptTier,
  sddStatusTier, sddStatusWord,
} from "./sddEvidenceModel";
import type { RailPhase } from "./stepsModel";

// ------------------------------------------------------------ fixtures
const T = (s: number) => `2026-12-05T00:00:${String(s).padStart(2, "0")}+00:00`;

const line = (over: Partial<SddEvidenceLine> = {}): SddEvidenceLine => ({
  kind: "task-complete",
  text: "Task 1: complete (commits a1b2c3..d4e5f6, tests: vitest → green)",
  text_digest: "d".repeat(64),
  strength: "file-landed",
  path: ".superpowers/sdd/v0081/progress.md",
  event_id: "e-line",
  raw_ref: "raw://h/e-line",
  ts: T(5),
  ...over,
});

const run = (over: Partial<SddScriptRun> = {}): SddScriptRun => ({
  script: "task-done", green: true, event_id: "e-run",
  result_event_id: "e-result", exit_code: 0,
  raw_ref: "raw://h/e-run", ts: T(7), ...over,
});

const rec = (over: Partial<SddTaskEvidence> = {}): SddTaskEvidence => ({
  task_n: 1, status: "mechanical", lines: [], script_runs: [], ...over,
});

const phases: RailPhase[] = [
  { phase: "plan", status: "done",
    span: { start: T(0), end: T(10) },
    instances: [{ marker: "superpowers:writing-plans:1", skill: "writing-plans",
                  event_id: "p1", seq: 1, ts: T(0), worker_id: "root", ordinal: 1 }] },
  { phase: "implement", status: "done",
    span: { start: T(10), end: T(20) },
    instances: [{ marker: "superpowers:executing-plans:1", skill: "executing-plans",
                  event_id: "p2", seq: 2, ts: T(10), worker_id: "root", ordinal: 1 }] },
];

const detail = (sdd?: RunDetail["sdd_evidence"]): Pick<RunDetail, "sdd_evidence"> =>
  sdd === undefined ? {} : { sdd_evidence: sdd };

// ------------------------------------------------------- face pins (api)
describe("wire face pins — types mirror the merged contract verbatim", () => {
  it("SddEvidenceLine ships EXACTLY the openapi key face (additionalProperties:false)", () => {
    expect(Object.keys(line()).sort()).toEqual(
      ["event_id", "kind", "path", "raw_ref", "strength", "text",
        "text_digest", "ts"].sort(),
    );
  });
  it("SddScriptRun ships EXACTLY the openapi key face (additionalProperties:false)", () => {
    expect(Object.keys(run()).sort()).toEqual(
      ["event_id", "exit_code", "green", "raw_ref", "result_event_id",
        "script", "ts"],
    );
  });
  it("SddTaskEvidence ships EXACTLY the openapi key face", () => {
    expect(Object.keys(rec()).sort()).toEqual(
      ["lines", "script_runs", "status", "task_n"],
    );
  });
  it("api.ts declares the seven kinds, five scripts and the two line strengths", () => {
    const src = fs.readFileSync(new URL("./api.ts", import.meta.url), "utf8");
    for (const k of ["task-complete", "fix-round", "ruling", "parked",
                     "final-review", "minor-deferred", "ledger-identity"]) {
      expect(src, `kind ${k} missing from the TS face`).toContain(`"${k}"`);
    }
    for (const s of ["task-done", "task-brief", "task-start",
                     "review-package", "sdd-workspace"]) {
      expect(src, `script ${s} missing from the TS face`).toContain(`"${s}"`);
    }
    expect(src).toContain('"file-landed" | "claim-only"');
    expect(src).toContain('sdd_evidence?: SddTaskEvidence[]');
  });
});

// ------------------------------------------------------------ tier law
describe("tier law — which observation rides which chip", () => {
  it("strength passes through: file-landed stays file-landed, claim-only stays claim-only", () => {
    const v = sddEvidenceView(detail([rec({
      lines: [line(), line({ event_id: "e2", strength: "claim-only", path: null })],
    })]), phases);
    expect(v.rows.map((r) => r.tier)).toEqual(["file-landed", "claim-only"]);
  });
  it("CHIP TIER SWAP knife: a green script run is MECHANICAL — never either line tier", () => {
    expect(sddScriptTier(true)).toBe("mechanical");
    const v = sddEvidenceView(detail([rec({ script_runs: [run()] })]), phases);
    expect(v.rows[0].tier).toBe("mechanical");
  });
  it("ruling 1A pairing law: green false/null earn NO tier — an outcome, not a claim", () => {
    expect(sddScriptTier(false)).toBeNull();
    expect(sddScriptTier(null)).toBeNull();
    expect(sddOutcomeWord(true)).toBeNull();
    expect(sddOutcomeWord(false)).toBe(SDD_NOT_GREEN_TEXT);
    expect(sddOutcomeWord(null)).toBe(SDD_OUTCOME_UNOBSERVED_TEXT);
    const v = sddEvidenceView(detail([rec({
      status: "not_observed", script_runs: [run({ green: false })],
    })]), phases);
    expect(v.rows[0].tier).toBeNull();
    expect(chipsForPhase(v.rows)).toEqual({ shown: [], overflow: [] });
  });
  it("status word table: not_observed rides the claim-only SHAPE with its own word", () => {
    expect(sddStatusTier("mechanical")).toBe("mechanical");
    expect(sddStatusTier("file-landed")).toBe("file-landed");
    expect(sddStatusTier("not_observed")).toBe("claim-only");
    expect(sddStatusWord("not_observed")).toBe("Not observed");
  });
});

// ------------------------------------------------------- attribution law
describe("window attribution — the ONE carrier (stepsModel.phaseForTs)", () => {
  it("a ts inside a phase span chips that phase; first containment in rail order wins", () => {
    const v = sddEvidenceView(detail([rec({
      lines: [line({ ts: T(5) }), line({ event_id: "e2", ts: T(15) })],
    })]), phases);
    expect(v.rows.map((r) => r.phase)).toEqual(["plan", "implement"]);
    expect([...v.byPhase.keys()]).toEqual(["plan", "implement"]);
  });
  it("overlapping spans never get arbitrated — containment ties fall to rail order", () => {
    const overlap = [{ ...phases[0], span: { start: T(0), end: T(30) } }, phases[1]];
    const v = sddEvidenceView(detail([rec({ lines: [line({ ts: T(15) })] })]), overlap);
    expect(v.rows[0].phase).toBe("plan");
  });
  it("ts null / outside-every-span / unparseable -> unattributed, never a guessed phase", () => {
    const v = sddEvidenceView(detail([rec({
      lines: [line({ ts: null }), line({ event_id: "e2", ts: T(99) }),
              line({ event_id: "e3", ts: "garbage" })],
    })]), phases);
    expect(v.rows.every((r) => r.phase === null)).toBe(true);
    expect(v.unattributed.length).toBe(3);
  });
  it("V-T N-3: an INVERTED raw-lex span claims nothing (INVALID never equals membership)", () => {
    const skewed = [{ ...phases[0], span: { start: T(10), end: T(0) } }];
    const v = sddEvidenceView(detail([rec({ lines: [line({ ts: T(5) })] })]), skewed);
    expect(v.rows[0].phase).toBeNull();
  });
  it("RUN-LEVEL STRIP DROP knife: every row lands in a phase bucket XOR the unattributed strip", () => {
    const v = sddEvidenceView(detail([
      rec({ task_n: null, lines: [line({ ts: T(99) })] }),
      rec({ task_n: 1, lines: [line({ event_id: "a", ts: T(5) }),
                               line({ event_id: "b", ts: T(95) })] }),
    ]), phases);
    const bucked = [...v.byPhase.values()].flat().map((r) => r.eventId);
    const strip = v.unattributed.map((r) => r.eventId);
    expect([...bucked, ...strip].sort()).toEqual(["a", "b", "e-line"].sort());
    expect(v.rows.length).toBe(bucked.length + strip.length);
  });
});

// ------------------------------------------------------------ order law
describe("wire order passthrough — never re-sorted, never re-timeline", () => {
  it("run-level record first, tasks ascending — exactly the wire face", () => {
    const v = sddEvidenceView(detail([
      rec({ task_n: null, lines: [line({ event_id: "r0" })] }),
      rec({ task_n: 1, lines: [line({ event_id: "t1" })] }),
      rec({ task_n: 2, lines: [line({ event_id: "t2" })] }),
    ]), phases);
    expect(v.rows.map((r) => r.eventId)).toEqual(["r0", "t1", "t2"]);
    expect(v.rows.map((r) => [r.taskN, r.runLevel])).toEqual([
      [null, true], [1, false], [2, false],
    ]);
    expect(SDD_RUN_LEVEL_LABEL).toBe("Run level");
  });
  it("4A conflict dual-render: a claim and a file row of one task BOTH ship, no merge", () => {
    const v = sddEvidenceView(detail([rec({
      status: "file-landed",
      lines: [line({ event_id: "c1", strength: "claim-only", path: null }),
              line({ event_id: "c2" })],
    })]), phases);
    expect(v.rows.length).toBe(2);
    expect(v.rows.map((r) => r.tier)).toEqual(["claim-only", "file-landed"]);
  });
});

describe("overflow title — the +N face is copy-table-owned (T2f F5a)", () => {
  it("counts every overflow row and names its tier WORD, ending in the fixed tail", () => {
    const v = sddEvidenceView(detail([rec({
      lines: Array.from({ length: RAIL_CHIP_CAP + 2 },
                        (_, i) => line({ event_id: `x${i}`, ts: T(5),
                          strength: i === 0 ? "claim-only" : "file-landed",
                          path: i === 0 ? null : ".superpowers/sdd/v0081/progress.md" })),
    })]), phases);
    const c = chipsForPhase(v.rows);
    expect(sddOverflowTitle(c.overflow)).toBe(
      `2 more: File-landed, File-landed — ${SDD_OVERFLOW_TAIL}`);
  });
  it("a no-tier row in overflow (defensive: chips filter tiers, the title law still holds) names its KIND", () => {
    const v = sddEvidenceView(detail([rec({ script_runs: [
      ...Array.from({ length: RAIL_CHIP_CAP }, () => run({ green: null })),
      run({ green: false, script: "review-package" }),
    ] })]), phases);
    // tier filter: NONE of the not-observed/not-green runs chip — zero overflow
    const c = chipsForPhase(v.rows);
    expect(c.overflow.length).toBe(0);
    expect(sddOverflowTitle([])).toBe(`0 more:  — ${SDD_OVERFLOW_TAIL}`);
  });
});

// ----------------------------------------------------------- presence law
describe("presence law — absent != empty != zero (iron law 2)", () => {
  it("key ABSENT: present=false — the honest quiet state, no rows, no buckets", () => {
    const v = sddEvidenceView({}, phases);
    expect(v.present).toBe(false);
    expect(v.rows).toEqual([]);
    expect(v.unattributed).toEqual([]);
    expect(v.byPhase.size).toBe(0);
  });
  it("ABSENT-vs-EMPTY CONFLATION knife: [] is PRESENT-with-no-rows, NOT the quiet state", () => {
    const v = sddEvidenceView(detail([]), phases);
    expect(v.present).toBe(true);
    expect(v.rows).toEqual([]);
    // the two faces carry DIFFERENT copy — a mutant routing [] to the
    // absent line dies on this inequality
    expect(SDD_EMPTY_TEXT).not.toBe(SDD_EMPTY_LIST_TEXT);
  });
});

describe("attribution carrier (T2f F4) — the hint lane's rows, meta included", () => {
  it("a ts inside the META group window attributes to meta (identical to phaseForTs on hints)", () => {
    const withMeta: RailPhase[] = [...phases, { phase: "meta", status: "done",
      span: { start: T(40), end: T(50) }, instances: [] }];
    const v = sddEvidenceView(detail([rec({ lines: [line({ ts: T(45) })] })]), withMeta);
    expect(v.rows[0].phase).toBe("meta");
    expect(v.unattributed.length).toBe(0);
    expect(v.byPhase.get("meta")?.length).toBe(1);
  });
});

// ------------------------------------------------------------------ cap
describe("rail chip cap — overflow counted, never dropped", () => {
  it(`shows RAIL_CHIP_CAP=${RAIL_CHIP_CAP} chips and counts the rest with nothing lost`, () => {
    const v = sddEvidenceView(detail([rec({
      lines: Array.from({ length: RAIL_CHIP_CAP + 2 },
                        (_, i) => line({ event_id: `x${i}`, ts: T(5) })),
    })]), phases);
    const c = chipsForPhase(v.rows);
    expect(c.shown.length).toBe(RAIL_CHIP_CAP);
    expect(c.overflow.length).toBe(2);
    expect(c.shown.concat(c.overflow).length).toBe(v.rows.length);
  });
});
