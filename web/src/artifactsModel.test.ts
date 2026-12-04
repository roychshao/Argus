// artifactsModel.test.ts — v0.0.7 T3 red-first pins for the artifact-lane
// pure layer (design §3.4, plan Task 3 Step 1). Node-only: the module is
// pure functions over the T2 RunDetail `artifacts` shape — no DOM.
//
// Wording laws pinned here (Global Constraints / design §2):
//  * stage-line exact copy 「於 {phase}（{span 時間}）由 {worker} 操作，
//    Result: 成功／Failed／Not observed」 with null == Not observed (never a success
//    default, Review Focus 4);
//  * FB-07-1 (whole-branch review): laneState is THREE-way — the server
//    release-label arm (pre-v007) is gone; the write-calls-silent copy
//    carries the store-era truth in one sentence;
//  * cross-run scan cap 200 → 「已掃描 N runs」 + 「未窮盡」 when the scan
//    stopped at the cap (never a completeness claim).
import { describe, expect, it } from "vitest";
import {
  CROSS_RUN_SCAN_CAP, WRITE_CALLS_SILENT_TEXT, WRITE_CALL_TOOLS,
  artifactResultText, buildArtifactLane, hasWriteToolCalls,
  laneState, ordinalOccurrenceText, pathDisplay, rawHopOf, scanRunsLabel,
  scanTally, spineCapExhausted, stageLineText, verificationTiers,
  type ArtifactEntry, type ArtifactOccurrence,
} from "./artifactsModel";
import type { RelationEdge, VerificationRecord } from "./api";
// FB-07-1 grep pin reads the module's OWN source (node fs — same
// dynamic-import discipline as ArtifactLane.test.ts; no @types/node here).
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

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
describe("laneState — three-way split (design §3.4, FB-07-1 fix round)", () => {
  it("non-empty entries -> data (wins over the write-call signal)", () => {
    expect(laneState([entry("/a.py", [occ()])], { hasWriteCalls: true }))
      .toBe("data");
    expect(laneState([entry("/a.py", [occ()])], { hasWriteCalls: false }))
      .toBe("data");
  });
  it("zero artifacts + WRITE tool_calls -> write-calls-silent (no server label consulted)", () => {
    expect(laneState(undefined, { hasWriteCalls: true }))
      .toBe("write-calls-silent");
    expect(laneState([], { hasWriteCalls: true }))
      .toBe("write-calls-silent");
  });
  it("zero artifacts + no WRITE calls -> empty", () => {
    expect(laneState(undefined, { hasWriteCalls: false }))
      .toBe("empty");
    expect(laneState([], { hasWriteCalls: false }))
      .toBe("empty");
  });
  it("write-calls-silent copy is the exact shipped sentence (both truths, two clauses)", () => {
    expect(WRITE_CALLS_SILENT_TEXT).toBe(
      "Write tool calls observed in this run; no file events observed — possibly produced by "
      + "a pre-v0.0.7 import; rerun under the same dataset-id to recover file evidence, see "
      + "docs/collector-install.md; if unchanged after a rerun, event-level records stay queryable.");
    // wording laws: never claims observation completeness, never Claim
    expect(WRITE_CALLS_SILENT_TEXT).not.toContain("觀測完整");
    expect(WRITE_CALLS_SILENT_TEXT).not.toContain("Claim");
  });
  it("FB-07-1: NO server-version reference survives in the model source", () => {
    const src = stripComments(fs.readFileSync(new URL("./artifactsModel.ts", import.meta.url), "utf8"));
    expect(src).not.toMatch(/isPreV007Release|ARTIFACT_PRE_V007|InstanceInfo|RELEASE_VERSION|pre-v007|\bversion\b/i);
    // the LaneState union itself: three states, discriminator-free
    expect(src).toMatch(/export type LaneState = "data" \| "write-calls-silent" \| "empty";/);
  });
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
  it("true -> 成功 / false -> Failed / null -> Not observed", () => {
    expect(artifactResultText(true)).toBe("Success");
    expect(artifactResultText(false)).toBe("Failed");
    expect(artifactResultText(null)).toBe("Not observed");
    expect(artifactResultText(undefined)).toBe("Not observed");
  });
});

describe("stageLineText — 「於 {phase}（{span}）由 {worker} 操作，Result: …」", () => {
  const fmt = (iso: string) => iso; // span text is pre-formatted by the caller
  const spanText = (start: string | null, end: string | null) =>
    `${fmt(start ?? "?")} → ${fmt(end ?? "?")}`;
  it("full evidence: phase + span + delegated worker + success", () => {
    const line = stageLineText(
      occ({ stage: "implement", worker_id: "w-1234567890abcdef", ok: true }),
      { rootId: "run-1", spanText: "01:00 → 01:30" },
    );
    expect(line).toBe("At implement · 01:00 → 01:30 · operated by Delegated worker w-123456…cdef · Result: Success");
  });
  it("root worker renders the root label, not a delegation", () => {
    const line = stageLineText(occ({ stage: "plan", worker_id: "run-1", ok: false }),
                               { rootId: "run-1", spanText: "S→E" });
    expect(line).toContain("operated by Root worker · Result: Failed");
    expect(line).not.toContain("Delegated");
  });
  it("ok null -> Not observed (never defaults to success)", () => {
    expect(stageLineText(occ({ stage: "plan", ok: null }), { rootId: "run-1" }))
      .toContain("Result: Not observed");
  });
  it("stage null -> observed-absence wording, no invented phase", () => {
    const line = stageLineText(occ({ stage: null }), { rootId: "run-1" });
    expect(line).toContain("Stage not observed");
    expect(line).not.toMatch(/^At .+ ·/);
  });
  it("phase known but span unknown -> Time not provided (no fake clocks)", () => {
    const line = stageLineText(occ({ stage: "setup", ok: true }), { rootId: "run-1" });
    expect(line).toContain("At setup · Time not provided");
    void spanText;
  });
});

describe("ordinalOccurrenceText — 第 N 筆 for N>1 (repeat = observed fact)", () => {
  it("first occurrence claims nothing, repeats number themselves", () => {
    expect(ordinalOccurrenceText(0)).toBeNull();
    expect(ordinalOccurrenceText(1)).toBeNull();
    expect(ordinalOccurrenceText(2)).toBe("Occurrence #2");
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
    expect(scanRunsLabel(37, true)).toBe("Scanned 37 runs");
    expect(scanRunsLabel(0, true)).toBe("Scanned 0 runs");
  });
  it("cap hit -> 「Scanned 200 runs — not exhaustive」", () => {
    expect(scanRunsLabel(CROSS_RUN_SCAN_CAP, false))
      .toBe("Scanned 200 runs — not exhaustive");
  });
  // F-T3-R3 (ledger): the two count edges, pinned as pure law —
  it("truncated walk does NOT +1 the drawer's own run (no 201/上限200 read)", () => {
    expect(scanTally(200, false)).toBe(200);   // at-cap: others only
    expect(scanTally(37, false)).toBe(37);
    expect(scanRunsLabel(scanTally(200, false), false))
      .toBe("Scanned 200 runs — not exhaustive");        // never over the stated cap
  });
  it("exhausted walk counts this run by presence (+1) — it WAS scanned", () => {
    expect(scanTally(199, true)).toBe(200);
    expect(scanTally(0, true)).toBe(1);        // single-run store
    expect(scanRunsLabel(scanTally(199, true), true)).toBe("Scanned 200 runs");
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

// ------------------------------------------------- v0.0.7.1 T4 three tiers
// Owner brief §6 verbatim labels: 「Called / File observed / Result verified」.
// The THIRD tier lights ONLY on confirmed verification evidence linking
// THIS artifact occurrence (relations verified-by edges whose verification
// record is status passed) — a self-reported row is the pinned NEGATIVE.
describe("verificationTiers — drawer three-tier law (brief §6)", () => {
  const edge = (over: Partial<RelationEdge> = {}): RelationEdge => ({
    kind: "verified-by", a_type: "verification", a_id: "ver-1",
    b_type: "artifact", b_id: "e1", strength: "confirmed", basis: "chain", ...over,
  });
  const rec = (over: Partial<VerificationRecord> = {}): VerificationRecord => ({
    id: "ver-1", check: "test", status: "passed", self_reported: false,
    tool: "terminal", command: "pytest", basis: null,
    evidence: [{ event_id: "0194f1c2-7a3d-7abc-8def-0123456789b0",
                 source: "exit_code", exit_code: 0, strength: "confirmed",
                 raw_ref: "raw://h/ver", ts: null }],
    links: { step: null, artifacts: [] },
    tdd: { cycle: "none", red: null, green: null, strength: "confirmed" },
    ...over,
  });
  it("labels ride the brief verbatim", () => {
    const t = verificationTiers(occ(), {});
    expect([t.called.word, t.fileObserved.word, t.resultVerified.word])
      .toEqual(["Called", "File observed", "Result verified"]);
  });
  it("tier1: call_name observed -> lit; null -> dark with honest why", () => {
    expect(verificationTiers(occ({ call_name: "write_file" }), {}).called.state).toBe("lit");
    const dark = verificationTiers(occ({ call_name: null }), {}).called;
    expect(dark.state).toBe("dark");
    expect(dark.why).toContain("not observed");
  });
  it("tier2: the occurrence IS the artifact event -> always lit here", () => {
    expect(verificationTiers(occ(), {}).fileObserved.state).toBe("lit");
  });
  it("tier3 LIT only via a confirmed verified-by edge onto a PASSED record", () => {
    const lit = verificationTiers(occ(), {
      relations: [edge()], verifications: [rec()],
    }).resultVerified;
    expect(lit.state).toBe("lit");
    expect(lit.why).toContain("ver-1");
  });
  it("tier3 DARK on inferred edge, self-reported (not_observed) record, absent key", () => {
    const inferred = verificationTiers(occ(), {
      relations: [edge({ strength: "inferred" })], verifications: [rec()],
    }).resultVerified;
    expect(inferred.state).toBe("dark");
    expect(inferred.why).toContain("inferred");
    // positional-inferred chain WITHOUT an equality-confirmed red-green
    // cycle stays dark even beside a passed record (反時間猜測 RF-4):
    expect(verificationTiers(occ(), {
      relations: [edge({ strength: "inferred" })],
      verifications: [rec()],
    }).resultVerified.state).toBe("dark");
    // an equality-confirmed red-green chain (the T2 carrier) LIGHTS even
    // though the link itself shipped positional-inferred:
    expect(verificationTiers(occ(), {
      relations: [edge({ strength: "inferred" })],
      verifications: [rec({ tdd: { cycle: "red-green", red: "e0",
        green: "e9", strength: "confirmed" } })],
    }).resultVerified.state).toBe("lit");
    // ADVERSARIAL NAILS: (a) the edge exists but its record is a Claim row
    // (status not_observed by backend law); (b) even an IMPOSSIBLE lie on
    // the wire — self_reported AND passed — must never light tier3:
    const selfRep = verificationTiers(occ(), {
      relations: [edge()], verifications: [rec({ status: "not_observed", self_reported: true })],
    }).resultVerified;
    expect(selfRep.state).toBe("dark");
    expect(selfRep.why).toContain("self_reported");
    const liar = verificationTiers(occ(), {
      relations: [edge()], verifications: [rec({ self_reported: true })],
    }).resultVerified;
    expect(liar.state).toBe("dark");
    expect(liar.why).toContain("self_reported");
    // confirmed edge pointing at a FAILED record -> dark too (驗證結果不符)
    const fail = verificationTiers(occ(), {
      relations: [edge()], verifications: [rec({ status: "failed" })],
    }).resultVerified;
    expect(fail.state).toBe("dark");
    expect(fail.why).toContain("failed with evidence");
    expect(verificationTiers(occ(), {}).resultVerified.state).toBe("dark");
    expect(verificationTiers(occ(), { relations: undefined }).resultVerified.state).toBe("dark");
  });
  it("edge onto ANOTHER occurrence stays dark (per-occurrence targeting, D3)", () => {
    expect(verificationTiers(occ({ event_id: "e9" }), {
      relations: [edge()], verifications: [rec()],
    }).resultVerified.state).toBe("dark");
  });
  it("a_id↔record JOIN is by id, not by existence (F-T4-R3)", () => {
    // The join `recs.find((r) => r.id === e.a_id)` was UNPINNED (the
    // mutation `recs.find(()=>true)` ran green). Nail: a confirmed edge
    // pointing at a verification record that is ABSENT from the payload
    // reads DARK even when a stray PASSED record sits in the same
    // verifications list — an edge may never borrow someone else's
    // evidence (可追溯性優先於漂亮的成功率).
    const t = verificationTiers(occ(), {
      relations: [edge({ a_id: "ver-ABSENT" })],
      verifications: [rec({ id: "ver-stray" })],
    }).resultVerified;
    expect(t.state).toBe("dark");
    expect(t.why).toContain("No passing outcome observed");
    // self_reported-ONLY target: the edge points at a real record that is
    // a Claim row — dark via the self_reported why (join found it; the
    // VERDICT refuses it). The two dark whys stay distinguishable.
    const s = verificationTiers(occ(), {
      relations: [edge({ a_id: "ver-claim" })],
      verifications: [rec({ id: "ver-stray" }),
                      rec({ id: "ver-claim", status: "not_observed",
                            self_reported: true })],
    }).resultVerified;
    expect(s.state).toBe("dark");
    expect(s.why).toContain("self_reported");
  });
});
