// artifactsModel.test.ts — v0.0.7 T3 red-first pins for the artifact-lane
// pure layer (design §3.4, plan Task 3 Step 1). Node-only: the module is
// pure functions over the T2 RunDetail `artifacts` shape — no DOM.
//
// Wording laws pinned here (Global Constraints / design §2):
//  * stage-line exact copy 「於 {phase}（{span 時間}）由 {worker} 操作，
//    結果：成功／失敗／未觀察到」 with null == 未觀察到 (never a success
//    default, Review Focus 4);
//  * pre-v007 honest zero-state 「本庫尚無檔案證據（重放可得）」;
//  * cross-run scan cap 200 → 「已掃描 N runs」 + 「未窮盡」 when the scan
//    stopped at the cap (never a completeness claim).
import { describe, expect, it } from "vitest";
import {
  ARTIFACT_PRE_V007_TEXT, CROSS_RUN_SCAN_CAP, WRITE_CALL_TOOLS,
  artifactResultText, buildArtifactLane, hasWriteToolCalls, isPreV007Release,
  laneState, ordinalOccurrenceText, pathDisplay, rawHopOf, scanRunsLabel,
  scanTally, spineCapExhausted, stageLineText,
  type ArtifactEntry, type ArtifactOccurrence,
} from "./artifactsModel";

// ---------------------------------------------------------------- fixtures
const occ = (over: Partial<ArtifactOccurrence> = {}): ArtifactOccurrence => ({
  event_id: "e1", seq: 1, occurred_at: "2026-12-03T01:00:00+00:00",
  worker_id: "run-1", ok: null, call_name: "write_file", stage: null, ...over,
});
const entry = (path: string, occurrences: ArtifactOccurrence[]): ArtifactEntry =>
  ({ path, kind: "file", occurrences });
const timing = (started: string | null = "2026-12-03T00:00:00+00:00",
                ended: string | null = "2026-12-03T02:00:00+00:00") =>
  ({ started, ended });

// -------------------------------------------------------------- laneState
describe("laneState — four-way split (design §3.4 空態三分 + data)", () => {
  it("non-empty entries -> data (wins over every zero-state signal)", () => {
    expect(laneState([entry("/a.py", [occ()])], { version: "0.0.6", hasWriteCalls: true }))
      .toBe("data");
    expect(laneState([entry("/a.py", [occ()])], { version: null, hasWriteCalls: false }))
      .toBe("data");
  });
  it("zero artifacts + store release < 0.0.7 -> pre-v007 (even with write calls)", () => {
    expect(laneState(undefined, { version: "0.0.6", hasWriteCalls: false }))
      .toBe("pre-v007");
    // the replay-pending reality: an old store DOES carry write calls —
    // the release evidence still answers WHY first.
    expect(laneState(undefined, { version: "0.0.5", hasWriteCalls: true }))
      .toBe("pre-v007");
  });
  it("zero artifacts + release >= 0.0.7 + WRITE tool_calls -> write-calls-silent", () => {
    expect(laneState(undefined, { version: "0.0.7", hasWriteCalls: true }))
      .toBe("write-calls-silent");
    expect(laneState([], { version: "0.0.7", hasWriteCalls: true }))
      .toBe("write-calls-silent");
  });
  it("zero artifacts + version unknown -> no pre-v007 claim; fall to the tool-call evidence", () => {
    expect(laneState(undefined, { version: null, hasWriteCalls: true }))
      .toBe("write-calls-silent");
    expect(laneState(undefined, { version: undefined, hasWriteCalls: false }))
      .toBe("empty");
  });
  it("zero artifacts + release >= 0.0.7 + no WRITE calls -> empty", () => {
    expect(laneState(undefined, { version: "0.0.7", hasWriteCalls: false }))
      .toBe("empty");
    expect(laneState(undefined, { version: "0.1.0", hasWriteCalls: false }))
      .toBe("empty");
  });
  it("pre-v007 copy is the exact shipped sentence", () => {
    expect(ARTIFACT_PRE_V007_TEXT).toBe("本庫尚無檔案證據（重放可得）");
  });
});

// ------------------------------------------------------- release parsing
describe("isPreV007Release — numeric triple compare, garbage stays unknown", () => {
  const cases: Array<[string | null | undefined, boolean]> = [
    ["0.0.6", true],
    ["0.0.5", true],
    ["0.1.0", false],
    ["0.0.7", false],
    ["0.0.8", false],
    ["1.0.0", false],
    ["0.0.7.dev1", false],   // suffix ignored, triple decides
    ["0.0", false],          // not a full triple -> unknown, never claimed
    ["", false],
    [null, false],
    [undefined, false],
  ];
  for (const [v, want] of cases) {
    it(`${String(v)} -> ${want}`, () => expect(isPreV007Release(v)).toBe(want));
  }
});

// ------------------------------------------------- write-call detection
describe("hasWriteToolCalls — the grammar's declaring tools only", () => {
  const stageWith = (names: string[]) => ({
    worker: { tools: names.map((name) => ({ name, ok: true, ts: null, args: null })) },
  });
  it("write_file / patch / write / edit count; mirror of ARTIFACT_TOOLS keys", () => {
    expect([...WRITE_CALL_TOOLS].sort())
      .toEqual(["edit", "patch", "write", "write_file"]);
  });
  it("execute_code is the documented fileless negative — declares nothing", () => {
    expect(WRITE_CALL_TOOLS.has("execute_code")).toBe(false);
    const detail = { stages: [stageWith(["execute_code", "read_file"])] };
    const r = hasWriteToolCalls(detail);
    expect(r.has).toBe(false);
    expect(r.names).toEqual([]);
  });
  it("present write tool -> has=true, names deduped + sorted", () => {
    const detail = { stages: [stageWith(["read_file", "patch"]), stageWith(["write_file", "patch"])] };
    const r = hasWriteToolCalls(detail);
    expect(r.has).toBe(true);
    expect(r.names).toEqual(["patch", "write_file"]);
  });
  it("no workers/tools anywhere -> false (absence, not a claim)", () => {
    expect(hasWriteToolCalls({ stages: [{}, { worker: null }] }).has).toBe(false);
  });
});

// ------------------------------------------------------ buildArtifactLane
describe("buildArtifactLane — x=occurred_at rows + same-path serial lines", () => {
  it("one row per path in FIRST-SEEN order (entries passthrough)", () => {
    const entries = [
      entry("/b.py", [occ({ seq: 2, occurred_at: "2026-12-03T01:30:00+00:00" })]),
      entry("/a.py", [occ({ seq: 3, occurred_at: "2026-12-03T00:30:00+00:00" })]),
    ];
    const lane = buildArtifactLane(entries, timing());
    expect(lane.rows.map((r) => r.path)).toEqual(["/b.py", "/a.py"]);
  });
  it("xPct positions on the run span (0-2h): +30m -> 25, +1h -> 50", () => {
    const entries = [entry("/a.py", [
      occ({ seq: 1, occurred_at: "2026-12-03T00:30:00+00:00" }),
      occ({ seq: 2, occurred_at: "2026-12-03T01:00:00+00:00" }),
    ])];
    const lane = buildArtifactLane(entries, timing());
    expect(lane.rows[0].points.map((p) => p.xPct)).toEqual([25, 50]);
    expect(lane.timeMissing).toBe(false);
  });
  it("points sort chronologically, seq breaks ties (not array order)", () => {
    const entries = [entry("/a.py", [
      occ({ seq: 5, occurred_at: "2026-12-03T01:00:00+00:00" }),
      occ({ seq: 3, occurred_at: "2026-12-03T00:00:00+00:00" }),
      occ({ seq: 4, occurred_at: "2026-12-03T00:00:00+00:00" }), // same instant -> seq order
    ])];
    const lane = buildArtifactLane(entries, timing());
    expect(lane.rows[0].points.map((p) => p.seq)).toEqual([3, 4, 5]);
  });
  it("unusable run span (null/zero-length) -> null xPct + timeMissing, dots never fake positions", () => {
    const entries = [entry("/a.py", [occ()])];
    expect(buildArtifactLane(entries, timing(null, null)).timeMissing).toBe(true);
    expect(buildArtifactLane(entries, timing(null, null)).rows[0].points[0].xPct).toBeNull();
    expect(buildArtifactLane(entries, timing("t0", "t0")).timeMissing).toBe(true);
    expect(buildArtifactLane(entries, timing("not-a-date", null)).timeMissing).toBe(true);
  });
  it("occurred_at missing/unparseable -> xPct null, the node still rides the row", () => {
    const entries = [entry("/a.py", [occ({ occurred_at: "garbage" })])];
    const lane = buildArtifactLane(entries, timing());
    expect(lane.rows[0].points[0].xPct).toBeNull();
    expect(lane.timeMissing).toBe(true);
    expect(lane.totalOccurrences).toBe(1);
  });
  it("out-of-span stamps clamp to 0/100 and flag clamped (real ts stays on the point)", () => {
    const entries = [entry("/a.py", [
      occ({ seq: 1, occurred_at: "2026-12-02T23:00:00+00:00" }),
      occ({ seq: 2, occurred_at: "2026-12-03T05:00:00+00:00" }),
    ])];
    const lane = buildArtifactLane(entries, timing());
    expect(lane.rows[0].points.map((p) => p.xPct)).toEqual([0, 100]);
    expect(lane.rows[0].points.map((p) => p.clamped)).toEqual([true, true]);
  });
  it("same-path serial line: ONE truth source — points chronological, NO links field (F-T3-R2)", () => {
    const entries = [
      entry("/a.py", [occ({ event_id: "a1", seq: 1 }), occ({ event_id: "a2", seq: 2, occurred_at: "2026-12-03T01:30:00+00:00" })]),
      entry("/solo.py", [occ({ event_id: "s1", seq: 3, occurred_at: "2026-12-03T01:45:00+00:00" })]),
    ];
    const lane = buildArtifactLane(entries, timing());
    // the view draws the line across the row's min..max xPct — a parallel
    // edge list would be a second truth source to drift (ledger F-T3-R2).
    expect("links" in lane.rows[0]).toBe(false);
    expect(lane.rows[0].points.map((p) => p.event_id)).toEqual(["a1", "a2"]);
    expect(lane.rows[1].points.length).toBe(1); // single dot = no line to draw
  });
  it("absent/empty entries -> empty lane (the STATE layer owns the zero copy)", () => {
    for (const v of [undefined, null, []]) {
      const lane = buildArtifactLane(v as ArtifactEntry[] | undefined, timing());
      expect(lane.rows).toEqual([]);
      expect(lane.totalOccurrences).toBe(0);
    }
  });
  it("kind legend: dot+word pairs, verbatim kind values, occurrence counts", () => {
    const entries = [entry("/a.py", [occ(), occ({ seq: 2 })]), entry("/b.md", [occ({ seq: 3 })])];
    const lane = buildArtifactLane(entries, timing());
    expect(lane.kinds).toEqual([{ kind: "file", count: 3 }]);
  });
});

// ------------------------------------------------------ drawer copy
describe("artifactResultText — the three-state honest word", () => {
  it("true -> 成功 / false -> 失敗 / null -> 未觀察到", () => {
    expect(artifactResultText(true)).toBe("成功");
    expect(artifactResultText(false)).toBe("失敗");
    expect(artifactResultText(null)).toBe("未觀察到");
    expect(artifactResultText(undefined)).toBe("未觀察到");
  });
});

describe("stageLineText — 「於 {phase}（{span}）由 {worker} 操作，結果：…」", () => {
  const fmt = (iso: string) => iso; // span text is pre-formatted by the caller
  const spanText = (start: string | null, end: string | null) =>
    `${fmt(start ?? "?")} → ${fmt(end ?? "?")}`;
  it("full evidence: phase + span + delegated worker + success", () => {
    const line = stageLineText(
      occ({ stage: "implement", worker_id: "w-1234567890abcdef", ok: true }),
      { rootId: "run-1", spanText: "01:00 → 01:30" },
    );
    expect(line).toBe("於 implement（01:00 → 01:30）由 委派 worker w-123456…cdef 操作，結果：成功");
  });
  it("root worker renders the root label, not a delegation", () => {
    const line = stageLineText(occ({ stage: "plan", worker_id: "run-1", ok: false }),
                               { rootId: "run-1", spanText: "S→E" });
    expect(line).toContain("由 主 worker 操作，結果：失敗");
    expect(line).not.toContain("委派");
  });
  it("ok null -> 未觀察到 (never defaults to success)", () => {
    expect(stageLineText(occ({ stage: "plan", ok: null }), { rootId: "run-1" }))
      .toContain("結果：未觀察到");
  });
  it("stage null -> observed-absence wording, no invented phase", () => {
    const line = stageLineText(occ({ stage: null }), { rootId: "run-1" });
    expect(line).toContain("階段未觀察到");
    expect(line).not.toMatch(/於 .+（/);
  });
  it("phase known but span unknown -> 時間未提供 (no fake clocks)", () => {
    const line = stageLineText(occ({ stage: "setup", ok: true }), { rootId: "run-1" });
    expect(line).toContain("於 setup（時間未提供）");
    void spanText;
  });
});

describe("ordinalOccurrenceText — 第 N 筆 for N>1 (repeat = observed fact)", () => {
  it("first occurrence claims nothing, repeats number themselves", () => {
    expect(ordinalOccurrenceText(0)).toBeNull();
    expect(ordinalOccurrenceText(1)).toBeNull();
    expect(ordinalOccurrenceText(2)).toBe("第 2 筆");
  });
});

describe("pathDisplay — mono head…tail keeps both ends", () => {
  it("short paths pass through verbatim", () => {
    expect(pathDisplay("/a.py")).toBe("/a.py");
  });
  it("long paths show head…tail, both ends survive", () => {
    const p = "/workspace/artifacts/argus/very/deep/inner/dir/target_module.py";
    const d = pathDisplay(p);
    expect(d).toContain("…");
    expect(d.length).toBeLessThan(p.length);
    expect(p.startsWith(d.slice(0, 10))).toBe(true);
    expect(p.endsWith(d.slice(-10))).toBe(true);
  });
});

describe("cross-run scan honesty", () => {
  it("cap is 200 runs", () => {
    expect(CROSS_RUN_SCAN_CAP).toBe(200);
  });
  it("exhausted scan -> 「已掃描 N runs」", () => {
    expect(scanRunsLabel(37, true)).toBe("已掃描 37 runs");
    expect(scanRunsLabel(0, true)).toBe("已掃描 0 runs");
  });
  it("cap hit -> 「已掃描 200 runs，未窮盡」", () => {
    expect(scanRunsLabel(CROSS_RUN_SCAN_CAP, false))
      .toBe("已掃描 200 runs，未窮盡");
  });
  // F-T3-R3 (ledger): the two count edges, pinned as pure law —
  it("truncated walk does NOT +1 the drawer's own run (no 201/上限200 read)", () => {
    expect(scanTally(200, false)).toBe(200);   // at-cap: others only
    expect(scanTally(37, false)).toBe(37);
    expect(scanRunsLabel(scanTally(200, false), false))
      .toBe("已掃描 200 runs，未窮盡");        // never over the stated cap
  });
  it("exhausted walk counts this run by presence (+1) — it WAS scanned", () => {
    expect(scanTally(199, true)).toBe(200);
    expect(scanTally(0, true)).toBe(1);        // single-run store
    expect(scanRunsLabel(scanTally(199, true), true)).toBe("已掃描 200 runs");
  });
  it("spine walked exactly to the cap == exhausted; more spine left == not", () => {
    expect(spineCapExhausted(true, false)).toBe(true);   // cap landed last item
    expect(spineCapExhausted(true, true)).toBe(false);   // next page exists
    expect(spineCapExhausted(false, false)).toBe(false); // cap hit mid-page
  });
});

// ---------------------------------------------------------------- raw hop
describe("rawHopOf — the drawer's provenance hop (pure)", () => {
  const pages = [
    { items: [{ event_id: "e1", source: { raw_ref: "raw://d1/x", runtime: "hermes",
                native_id: "42", native_type: "message" } }] },
    { items: [{ event_id: "e2", source: { raw_ref: "raw://live/e2", runtime: "hermes",
                native_id: "s", native_type: "pre_tool_call" } }] },
  ];
  it("finds the event across pages and returns the source verbatim", () => {
    expect(rawHopOf(pages, "e2")).toEqual({
      raw_ref: "raw://live/e2", runtime: "hermes", native_id: "s",
      native_type: "pre_tool_call",
    });
  });
  it("absent event -> null (the view says 未見, never guesses a raw_ref)", () => {
    expect(rawHopOf(pages, "nope")).toBeNull();
    expect(rawHopOf([], "e1")).toBeNull();
  });
  it("found but source/raw_ref malformed -> null, not a broken link", () => {
    expect(rawHopOf([{ items: [{ event_id: "z", source: {} }] }], "z")).toBeNull();
    expect(rawHopOf([{ items: [{ event_id: "z" }] }], "z")).toBeNull();
  });
});
