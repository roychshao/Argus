// stepsModel.test.ts — v0.0.6 T4 pure-model guards (node-only vitest; no
// jsdom anywhere in this workspace). Pins:
//  * railRows THREE-WAY split keyed PURELY on the presence of the additive
//    `steps` key (Review Focus 4: absent == generic view; present == rail,
//    whatever the other fields say; malformed-without-phases degrades to
//    null honestly). Span-null rows PASS THROUGH (Time not provided rendering is
//    the view's job).
//  * order passthrough — railRows never re-sorts the backend rail.
//  * recognitionCopy: the four-state strings VERBATIM (Roy 12/02 修正 2),
//    recognized/absent -> null (no card / existing absent-path).
//  * hintRows association: ts inside a phase span -> that phase; else the
//    Unassociated group last; order within each group preserved.
//  * wording iron laws as source greps: 未遵循/違約/compliance ZERO across
//    web/src shipped sources; 「觀測完整」forbidden anywhere; the retired
//    hardcoded 「證據不足 (insufficient evidence)」never re-enters; unobserved
//    copy rides neutral, never a red/warning hue.
//  * DOM anchors for T5 e2e: sp-rail / events-page literals exist exactly once.
import { describe, expect, it } from "vitest";
import {
  ARTIFACT_EMPTY_TEXT, EMPTY_HINTS_TEXT, INTERNAL_STEP_NOTE, META_CAPTION, META_GROUP,
  PHASE_UNKNOWN_TEXT, PHASE_UNOBSERVED_TEXT, ZONE5_GENERIC_TEXT,
  RECOGNITION_COPY, BOOTSTRAP_NOTE, UNASSOCIATED_LABEL, delegationText,
  DELEGATE_TOOL_NAME, WORKER_LINK_UNCONFIRMED_TEXT, workerLinkUnconfirmed,
  hintRows, ordinalText, orderNoteText, railRows, recognitionCopy,
  stepRowDisplay, stepStatusWord, verificationLadderRows,
  type VerificationHint,
} from "./stepsModel";
import type { RelationEdge, RunDetail, RunStage, StepPhase, WorkflowSteps } from "./api";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
  readdirSync(dir: URL): string[];
  statSync(path: URL): { isDirectory(): boolean };
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
function listFiles(dirUrl: URL, out: URL[] = []): URL[] {
  for (const name of fs.readdirSync(dirUrl)) {
    const child = new URL(name, dirUrl);
    if (fs.statSync(child).isDirectory()) {
      if (name !== "node_modules") listFiles(new URL(name + "/", dirUrl), out);
    } else if (/\.tsx?$/.test(name)) out.push(child);
  }
  return out;
}

// ------------------------------------------------------------ fixtures
const inst = (over: Partial<StepPhase["instances"][number]> = {}) => ({
  marker: "superpowers:test-driven-development",
  skill: "test-driven-development",
  event_id: "0194f1c2-7a3d-7abc-8def-0123456789ab",
  seq: 1, ts: "2026-12-02T01:00:00+00:00",
  worker_id: "run-root", ordinal: 1, ...over,
});
const phase = (over: Partial<StepPhase> & { phase: string }): StepPhase => ({
  status: "done", span: { start: "2026-12-02T01:00:00+00:00", end: "2026-12-02T02:00:00+00:00" },
  instances: [], ...over,
});
const steps = (phases: StepPhase[], order_notes: WorkflowSteps["order_notes"] = []): WorkflowSteps =>
  ({ phases, order_notes });
const baseDetail = (extra: Partial<RunDetail> = {}): RunDetail => ({
  run_id: "run-root", title: null, started: null, methodology: "superpowers",
  stages: [], ...extra,
});

// ------------------------------------------------------------ railRows split
describe("railRows — split on the steps key (Review Focus 4) + the v0.0.7.1 ambiguous exception", () => {
  it("steps ABSENT (unrecognized / insufficient / unknown / no-descriptor) -> null", () => {
    expect(railRows(baseDetail())).toBeNull();
    expect(railRows(baseDetail({ recognition: "unrecognized" }))).toBeNull();
    expect(railRows(baseDetail({ recognition: "recognized" }))).toBeNull();
  });
  it("v0.0.7.1 T1 分流: recognition AMBIGUOUS forces null even when steps is PRESENT", () => {
    const rail = [phase({ phase: "implement", instances: [inst()] })];
    expect(railRows(baseDetail({
      steps: steps(rail), recognition: "ambiguous",
    }))).toBeNull();
    // the borrowed methodology's fake flow must never render; all four
    // pre-existing recognition values keep the steps-key law untouched:
    for (const r of ["recognized", "unrecognized", "insufficient-evidence", "unknown", null] as const) {
      expect(railRows(baseDetail({ steps: steps(rail), recognition: r }))).toHaveLength(1);
    }
  });
  it("steps PRESENT -> rows pass through VERBATIM, never re-sorted", () => {
    const rail = [
      phase({ phase: "bootstrap", status: "unobserved", span: null }),
      phase({ phase: "implement", instances: [inst()] }),
      phase({ phase: "design", status: "unknown", span: null }),
    ];
    const rows = railRows(baseDetail({ steps: steps(rail) }));
    expect(rows).not.toBeNull();
    expect(rows!.map((p) => p.phase)).toEqual(["bootstrap", "implement", "design"]);
    expect(rows![1].instances).toEqual(rail[1].instances);
  });
  it("null-span rows PASS THROUGH (malformed-free but clock-less: no invented times)", () => {
    const rows = railRows(baseDetail({ steps: steps([phase({ phase: "plan", span: null })]) }));
    expect(rows).toHaveLength(1);
    expect(rows![0].span).toBeNull();
  });
  it("defensive: steps present WITHOUT a phases array -> null (honest degrade, never an empty rail)", () => {
    expect(railRows(baseDetail({ steps: {} as unknown as WorkflowSteps }))).toBeNull();
    expect(railRows(baseDetail({ steps: { phases: "nope" } as unknown as WorkflowSteps }))).toBeNull();
  });
});

// ------------------------------------------------------------ recognitionCopy
describe("recognitionCopy — five-state strings (design §5.4 + v0.0.7.1 C4; Roy 修正 2 verbatim)", () => {
  it("unrecognized (exact string)", () => {
    expect(recognitionCopy("unrecognized")).toEqual({
      label: "unrecognized",
      note: "Run end observed; no decisive evidence of a registered methodology observed",
    });
    expect(RECOGNITION_COPY.unrecognized!.note).toBe(
      "Run end observed; no decisive evidence of a registered methodology observed",
    );
  });
  it("insufficient-evidence (exact string)", () => {
    expect(recognitionCopy("insufficient-evidence")).toEqual({
      label: "insufficient-evidence",
      note: "No run-end event observed and no methodology evidence observed — not yet decidable",
    });
  });
  it("unknown (exact string)", () => {
    expect(recognitionCopy("unknown")).toEqual({ label: "unknown", note: "Source state unknown" });
  });
  it("ambiguous (v0.0.7.1 T1 fifth state, brief verbatim copy)", () => {
    expect(recognitionCopy("ambiguous")).toEqual({
      label: "ambiguous",
      note: "Conflicting evidence — no single attribution",
    });
    expect(RECOGNITION_COPY.ambiguous!.note).toBe("Conflicting evidence — no single attribution");
  });
  it("R12: no percentage / probability strings anywhere in recognition copy", () => {
    for (const c of Object.values(RECOGNITION_COPY)) {
      expect(`${c?.label ?? ""} ${c?.note ?? ""}`).not.toMatch(/\d\s*[%％]|機率|概率|probability/i);
    }
  });
  it("recognized -> null (no card: the workflow view itself implies it)", () => {
    expect(recognitionCopy("recognized")).toBeNull();
  });
  it("absent field (old server) / null / off-vocabulary -> null (existing absent-path, no invented copy)", () => {
    expect(recognitionCopy(undefined)).toBeNull();
    expect(recognitionCopy(null)).toBeNull();
    expect(recognitionCopy("something-future")).toBeNull();
  });
  it("NONE of the shipped strings says 「觀測完整」 (forbidden)", () => {
    for (const c of Object.values(RECOGNITION_COPY)) {
      expect(c?.note ?? "").not.toContain("觀測完整");
    }
  });
});

// ------------------------------------------------------------ instance copy
describe("instance/phase wording helpers", () => {
  it("ordinalText: 第 N 次觀察 only when N>1 (a first occurrence claims nothing)", () => {
    expect(ordinalText(1)).toBeNull();
    expect(ordinalText(2)).toBe("Observation #2");
    expect(ordinalText(3)).toBe("Observation #3");
  });
  it("delegationText: worker != run root -> Delegated worker {shortId}; root -> null", () => {
    expect(delegationText("run-root", "run-root")).toBeNull();
    const t = delegationText("0194abcd-1234-7abc-8def-0123456789ff", "run-root");
    expect(t).toMatch(/^Delegated worker /);
    expect(t).toContain("0194abcd");
  });
  it("orderNoteText: 順序：{from}→{to}（回收觀察）— recovery, no cause claimed", () => {
    expect(orderNoteText({ from_phase: "finish", to_phase: "implement" }))
      .toBe("Sequence: finish→implement — sequence recovery");
  });
  it("reserved-label constants: bootstrap note / meta caption (design §5.1-§5.2)", () => {
    expect(BOOTSTRAP_NOTE).toBe("Usually not recorded by the source");
    expect(META_CAPTION).toBe("Non-workflow skills");
    expect(META_GROUP).toBe("meta");
  });
  it("hint result copy: ok true/false verbatim boolean, null == honest absence", () => {
    const hint = (over: Partial<VerificationHint> = {}): VerificationHint => ({
      hint: "test-observed", event_id: "e", ts: null, ok: null, ...over,
    });
    expect(hint).toBeTruthy(); // fixture sanity
    expect(EMPTY_HINTS_TEXT).toBe("No test or version-control activity observed");
    expect(ARTIFACT_EMPTY_TEXT).toBe("Contract exists; source provided none");
  });
});

// ------------------------------------------------------------ hintRows
describe("hintRows — phase-span association, Unassociated last", () => {
  const h = (over: Partial<VerificationHint>): VerificationHint => ({
    hint: "test-observed", event_id: "e", ts: null, ok: null, ...over,
  });
  const rail = [
    phase({ phase: "implement", instances: [], span: { start: "2026-12-02T01:00:00+00:00", end: "2026-12-02T02:00:00+00:00" } }),
    phase({ phase: "review", instances: [], span: { start: "2026-12-02T03:00:00+00:00", end: "2026-12-02T04:00:00+00:00" } }),
    phase({ phase: "finish", instances: [], span: null }),
  ];
  it("inside a span -> that phase; outside / ts-null / null-span -> Unassociated", () => {
    const rows = hintRows([
      h({ ts: "2026-12-02T01:30:00+00:00" }),                    // implement
      h({ ts: "2026-12-02T09:00:00+00:00" }),                    // none
      h({ ts: "2026-12-02T03:30:00+00:00" }),                    // review
      h({ ts: null }),                                           // no clock
      h({ ts: "2026-12-02T01:45:00+00:00" }),                    // implement (2nd)
    ], rail);
    expect(rows.map((r) => r.phase)).toEqual([
      "implement", "review", "implement", null, null,
    ]);
  });
  it("associated-first grouping keeps input (seq) order WITHIN each group; unassociated ride last", () => {
    const rows = hintRows([
      h({ event_id: "a", ts: "2026-12-02T09:00:00+00:00" }),
      h({ event_id: "b", ts: "2026-12-02T01:10:00+00:00" }),
      h({ event_id: "c", ts: "2026-12-02T09:30:00+00:00" }),
    ], rail);
    expect(rows.map((r) => r.hint.event_id)).toEqual(["b", "a", "c"]);
    expect(rows[2].phase).toBeNull();
  });
  it("hints absent (generic view) / empty array -> no rows; the empty-state TEXT is the view's", () => {
    expect(hintRows(undefined, rail)).toEqual([]);
    expect(hintRows([], rail)).toEqual([]);
    expect(UNASSOCIATED_LABEL).toBe("Unassociated");
  });
  it("phases null (rail absent) -> everything Unassociated, order kept", () => {
    const rows = hintRows([h({ event_id: "x" }), h({ event_id: "y" })], null);
    expect(rows.map((r) => [r.hint.event_id, r.phase])).toEqual([["x", null], ["y", null]]);
  });
  it("V-T N-3: a MIXED-OFFSET inverted span matches NOTHING — never a membership claim", () => {
    // steps.py ships the contract's RAW lexicographic min/max stamps;
    // with mixed UTC offsets span.end can be chronologically BEFORE
    // span.start on the wire (events "13:00:00+00:00" and "20:00:00+08:00"
    // == 12:00Z: the string MIN is 13:00Z, the string MAX is the
    // chronologically EARLIER 12:00Z — the span INVERTS). The §7.1 law
    // says INVALID spans never feed aggregates or ranges; containment
    // here is CHRONOLOGICAL (Date.parse), so an inverted window is
    // empty by construction — every hint rides Unassociated, honestly,
    // and NO ts can be claimed "inside" a broken measurement.
    const inverted = [phase({
      phase: "skew", instances: [],
      span: { start: "2026-12-02T13:00:00+00:00", end: "2026-12-02T20:00:00+08:00" },
    })];
    const rows = hintRows([
      h({ event_id: "a", ts: "2026-12-02T12:30:00+00:00" }), // before both
      h({ event_id: "b", ts: "2026-12-02T12:15:00+00:00" }), // inside the RAW, not the CHRONOLOGICAL
    ], inverted);
    expect(rows.map((r) => r.phase)).toEqual([null, null]);
  });
});

// ------------------------------------------------------------ wording greps
describe("wording iron laws (grep guards over shipped sources, tests excluded)", () => {
  const sources = listFiles(new URL("./", import.meta.url));
  it("zero 未遵循／違約／compliance wording in web/src", () => {
    const banned = ["未遵循", "違約", "compliance"];
    const offenders: string[] = [];
    for (const f of sources) {
      if (f.pathname.endsWith(".test.ts")) continue;
      const text = fs.readFileSync(f, "utf8");
      for (const b of banned) if (text.includes(b)) offenders.push(`${f.pathname}:${b}`);
    }
    expect(offenders).toEqual([]);
  });
  it("the banned completeness phrase (assembled here — never literal in shipped sources) appears nowhere", () => {
    const FORBIDDEN = "觀測" + "完整";
    const offenders = sources
      .filter((f) => !f.pathname.endsWith(".test.ts"))
      .filter((f) => fs.readFileSync(f, "utf8").includes(FORBIDDEN))
      .map((f) => f.pathname);
    expect(offenders).toEqual([]);
  });
  it("unobserved phase copy stays neutral — Not observed rows never carry error/warning hues (workflow view)", () => {
    const wf = readSrc("./views/SuperpowersWorkflow.tsx");
    const m = wf.match(/status === "unobserved"[\s\S]{0,240}/);
    expect(m, "unobserved branch missing from the workflow view").toBeTruthy();
    expect(m![0]).not.toMatch(/bg-error|tone="error"|bg-warning|tone="warning"/);
    // exact neutral copy pinned via the constants (values asserted below)
    expect(wf).toContain("PHASE_UNOBSERVED_TEXT");
    expect(wf).toContain("PHASE_UNKNOWN_TEXT");
  });
  it("phase-status display copy (unknown / unobserved) — exact strings", () => {
    expect(PHASE_UNKNOWN_TEXT).toBe("Status unconfirmed");
    expect(PHASE_UNOBSERVED_TEXT).toBe("Not observed");
  });
  it("InterpretationPanel: recognition-driven wording, the hardcoded 證據不足 line is retired", () => {
    const panel = readSrc("./views/InterpretationPanel.tsx");
    expect(panel).toContain("recognitionCopy(rec.recognition)");
    expect(panel).not.toContain("證據不足 (insufficient evidence)");
  });
});

// ------------------------------------------------------------ DOM anchors
// Comments are not markup: count the attribute ONLY in code (the header
// prose legitimately names the anchors for e2e authors).
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

describe("DOM anchors for T5 e2e structural split", () => {
  it("workflow rail root: data-testid=\"sp-rail\"", () => {
    const wf = stripComments(readSrc("./views/SuperpowersWorkflow.tsx"));
    expect((wf.match(/data-testid="sp-rail"/g) ?? []).length).toBe(1);
  });
  it("generic events section root: data-testid=\"events-page\" (RunDetail)", () => {
    const rd = stripComments(readSrc("./views/RunDetail.tsx"));
    expect((rd.match(/data-testid="events-page"/g) ?? []).length).toBe(1);
  });
  it("the rail gate in RunDetail routes through railRows only — the v0.0.7.1 ambiguous exception lives in stepsModel, never inline", () => {
    const rd = readSrc("./views/RunDetail.tsx");
    expect(rd).toMatch(/railRows\(detail\)/);
    expect(rd).not.toMatch(/detail\.recognition === "recognized" &&/);
    expect(rd).not.toMatch(/detail\.recognition === "ambiguous"/);
    // the ONE recognition-keyed branch is railRows itself (plan Task-1 分流):
    expect(readSrc("./stepsModel.ts")).toMatch(/=== "ambiguous"/);
  });
});

// ------------------------------------------- v0.0.6 T4f2 cockpit-rail pins
// Design §5.5 R6 (owner-approved mock + corrections C1–C5) as source greps
// (node-only discipline: structure is pinned on the SOURCE, live shape is
// proven by the T4f2 smoke shots + the T5 e2e).
describe("cockpit rail (R6) structural pins — C1–C5", () => {
  const wf = stripComments(readSrc("./views/SuperpowersWorkflow.tsx"));
  it("C5 / F-T4-R1: zero in-app href-hash jumps anywhere in web/src", () => {
    // href="#..." (string, template or expression start) EXCEPT real
    // routes href="#/...". Reintroducing the v1 `<a href="#fact-stream">`
    // matches here and goes RED.
    const offenders: string[] = [];
    for (const f of listFiles(new URL("./", import.meta.url))) {
      if (f.pathname.endsWith(".test.ts")) continue;
      const code = stripComments(fs.readFileSync(f, "utf8"));
      const m = code.match(/href=\{?\s*["'`]#(?!\/)/g);
      if (m) offenders.push(`${f.pathname.split("/").slice(-2).join("/")}: ${m.join(",")}`);
    }
    expect(offenders).toEqual([]);
  });
  it("hero rail: sp-rail anchor, legend row and the dimmed bootstrap pre-node all present", () => {
    expect((wf.match(/data-testid="sp-rail"/g) ?? []).length).toBe(1);
    expect(wf).toContain('aria-label="Status legend"');
    expect(wf).toContain('role="note"'); // bootstrap = note, never a drawer target
    expect(wf).toContain("BOOTSTRAP_NOTE");
  });
  it("C4: each status state renders its OWN shape glyph + a status word (never color-only)", () => {
    for (const cls of ["sp-glyph-done", "sp-glyph-failed", "sp-glyph-running", "sp-glyph-unobserved"]) {
      expect(wf, `glyph class ${cls} missing`).toContain(cls);
    }
    expect(wf).toContain("sp-pword"); // the WORD under every node
    expect(wf).not.toContain("sp-pstatus"); // v1's stacked dot+word chip is gone
  });
  it("C4 mutation bite: the running state carries a pulse RING (class + keyframes), not a hue", () => {
    expect(wf).toContain('className="sp-pulse"');
    const theme = readSrc("./theme.css");
    expect(theme).toMatch(/@keyframes\s+ringpulse/);
    expect(theme).toMatch(/\.sp-glyph-running\s+\.sp-pulse\s*{[^}]*ringpulse/);
  });
  it("C2: rework arc = dotted stroke + arrowhead marker; connector grammar solid/dashed both legend-listed", () => {
    expect(wf).toContain("sp-arc");
    expect(wf).toContain("sp-arc-arrow"); // arrowhead marker id (lands on node center)
    const theme = readSrc("./theme.css");
    // the arc's line grammar is DISTINCT from the dashed no-claim links
    expect(theme).toMatch(/\.sp-arc\s*{[^}]*stroke-dasharray:\s*1\.5\s+5/);
    expect(theme).toMatch(/\.sp-link-solid/);
    expect(theme).toMatch(/\.sp-link-dashed/);
    expect(wf).toContain("sp-link-solid");
    expect(wf).toContain("sp-link-dashed");
  });
  it("C3: drawer timestamp column is fixed-width mono, nowrap, full value on title (>=2 rows)", () => {
    const m = wf.match(/className="sp-it font-mono truncate-1" title=/g) ?? [];
    expect(m.length).toBeGreaterThanOrEqual(2); // instance rows + hint rows
    const theme = readSrc("./theme.css");
    expect(theme).toMatch(/\.sp-irow\s*{[^}]*grid-template-columns:\s*92px/); // the fixed column
  });
  it("C3+C5: worker attribution = BUTTON with the full id in title, driving details#fact-stream open", () => {
    expect(wf).toContain('getElementById("fact-stream")');
    expect(wf).toContain(".open = true");
    expect(wf).toContain("scrollIntoView");
    expect(wf).toContain('className="sp-wbtn"');
    expect(wf).toContain("inst.worker_id"); // the FULL id rides the title
    expect(wf).not.toMatch(/location\.hash/); // this view never mutates the route
  });
  it("查看全部證據 jumps to 方法論分析 via the id anchor (every InterpretationPanel arm carries it)", () => {
    expect(wf).toContain('getElementById("methodology-analysis")');
    const panel = readSrc("./views/InterpretationPanel.tsx");
    expect((panel.match(/id="methodology-analysis"/g) ?? []).length).toBeGreaterThanOrEqual(3);
  });
  it("C1: EMPTY_HINTS_TEXT keeps ONE literal source (stepsModel.ts) — views import, never restate", () => {
    const holders = listFiles(new URL("./", import.meta.url))
      .filter((f) => !f.pathname.endsWith(".test.ts"))
      .filter((f) => fs.readFileSync(f, "utf8").includes("No test or version-control activity observed"))
      .map((f) => f.pathname.split("/").slice(-2).join("/"));
    expect(holders).toEqual(["src/stepsModel.ts"]);
    expect(wf).toContain("EMPTY_HINTS_TEXT");
  });
  it("recognitionCopy §5.4 table untouched by the redesign (exact strings) + v0.0.7.1 ambiguous row", () => {
    expect(RECOGNITION_COPY.unrecognized!.note).toBe("Run end observed; no decisive evidence of a registered methodology observed");
    expect(RECOGNITION_COPY["insufficient-evidence"]!.note).toBe("No run-end event observed and no methodology evidence observed — not yet decidable");
    expect(RECOGNITION_COPY.unknown!.note).toBe("Source state unknown");
    expect(RECOGNITION_COPY.recognized).toBeNull();
    expect(RECOGNITION_COPY.ambiguous!.note).toBe("Conflicting evidence — no single attribution");
  });
  it("mobile = CSS vertical spine (media query) — the view has ZERO JS width branching", () => {
    const theme = readSrc("./theme.css");
    expect(theme).toMatch(/@media \(max-width: 639px\)/);
    expect(theme).toMatch(/\.sp-node-wrap-spine/);
    expect(wf).not.toMatch(/innerWidth|matchMedia|useViewportWidth/);
  });
  it("F-T5-R1 (T5 e2e finding): EDGE-node chip popovers clamped to node edges", () => {
    // the centered 210px .sp-skills popover once pushed
    // document.body.scrollWidth past the viewport at all desktop widths;
    // the fix is the two clamp rules — pinned here so a redesign cannot
    // silently reintroduce the h-overflow.
    const theme = readSrc("./theme.css");
    expect(theme).toMatch(/\.sp-node-wrap:first-child \.sp-skills\s*{/);
    expect(theme).toMatch(/\.sp-node-wrap:last-child \.sp-skills\s*{/);
  });
});

// zone-5 generic card — T5 carried fix CF2 (review F-T4-R2 mandatory).
// The pre-v0.0.6 static card blamed the SOURCE for hint absence; the wire
// truth (R5 descriptor gate) is a PRODUCT GATING decision of this version.
// Copy is the reviewer-proposed minimal truthful sentence, single-sourced
// as an exported literal; the stale collector-data-surface sentence must
// never re-enter web/src.
describe("zone-5 generic arm — CF2 carried fix (F-T4-R2)", () => {
  it("ZONE5_GENERIC_TEXT is the reviewer-mandated exact string", () => {
    expect(ZONE5_GENERIC_TEXT).toBe(
      "Unrecognized-methodology run: this version ships verification hints only for recognized methodology runs — the raw material rides the event stream.");
  });
  it("the stale 「需 v0.0.4+ 的 collector 資料面」 sentence is gone from web/src", () => {
    const retired = "需 v0.0.4+ 的 collector 資料面";
    const hits = listFiles(new URL("./", import.meta.url))
      .filter((f) => !f.pathname.endsWith(".test.ts"))
      .filter((f) => fs.readFileSync(f, "utf8").includes(retired))
      .map((f) => f.pathname.split("/").slice(-2).join("/"));
    expect(hits).toEqual([]);
  });
  it("the zone-5 sentence keeps ONE literal source; VerificationPanel imports, never restates", () => {
    const holders = listFiles(new URL("./", import.meta.url))
      .filter((f) => !f.pathname.endsWith(".test.ts"))
      .filter((f) => fs.readFileSync(f, "utf8").includes(ZONE5_GENERIC_TEXT))
      .map((f) => f.pathname.split("/").slice(-2).join("/"));
    expect(holders).toEqual(["src/stepsModel.ts"]);
    // v0.0.7.1 T4 mount move: the generic zone-5 static card is replaced
    // by the both-arms VerificationPanel, whose EMPTY arm carries the
    // sentence (via the import). RunDetail itself no longer restates it.
    const vp = stripComments(readSrc("./views/VerificationPanel.tsx"));
    expect(vp).toContain("ZONE5_GENERIC_TEXT"); // rendered via the import
    const rd = stripComments(readSrc("./views/RunDetail.tsx"));
    expect(rd).not.toContain("ZONE5_GENERIC_TEXT");
  });
});


// ------------------------------------------- v0.0.7.1 T4 step-layer copy
describe("step layer (T4): internal-step honesty row, single-source copy", () => {
  it("INTERNAL_STEP_NOTE is the exact brief-law string", () => {
    expect(INTERNAL_STEP_NOTE).toBe("internal step — the source does not record it by design");
  });
  it("the sentence keeps ONE literal source; the row copy moved to the model", () => {
    // F-T4-R2 (v0.0.7.1 T5): the branch moved OUT of the component into
    // stepRowDisplay (below) — the source scan now pins the MODEL file
    // for the observable-keyed branch, and the component for consuming
    // the model (renders d.internal / d.noteText, zero inline copy).
    const holders = listFiles(new URL("./", import.meta.url))
      .filter((f) => !f.pathname.endsWith(".test.ts"))
      .filter((f) => fs.readFileSync(f, "utf8").includes(INTERNAL_STEP_NOTE))
      .map((f) => f.pathname.split("/").slice(-2).join("/"));
    expect(holders).toEqual(["src/stepsModel.ts"]);
    const wf = stripComments(readSrc("./views/SuperpowersWorkflow.tsx"));
    expect(wf).toContain("stepRowDisplay");
    expect(wf).toContain("Steps — the Step layer");
  });
  it("internal rows key off observable === false, never off unobserved", () => {
    // the law lives in stepRowDisplay (stepsModel.ts) since F-T4-R2; the
    // behavior pins are the stepRowDisplay describe block below.
    const model = stripComments(readSrc("./stepsModel.ts"));
    expect(model).toContain("step.observable === false");
  });
  it("zero simplified glyphs across ALL shipped sources (T4 copy law)", () => {
    const banned = /[证观显来录说调运图页线实时为义书传离种强写学审设试读态处员际发变艺独顾预领]/;
    const offenders: string[] = [];
    for (const f of listFiles(new URL("./", import.meta.url))) {
      if (/\.test\.tsx?$/.test(f.pathname)) continue;
      if (banned.test(fs.readFileSync(f, "utf8"))) offenders.push(f.pathname);
    }
    expect(offenders).toEqual([]);
  });
});

// --------------------------------- v0.0.7.1 T5 stepRowDisplay (F-T4-R2)
// BEHAVIORAL arm of the internal-step honesty law: the copy decision is a
// PURE function; every mutation that deletes/inverts the observable-===
// -false branch must redden an assertion HERE (the T4 blade only had
// source-scan + e2e arms — the branch-removal mutation ran green).
describe("stepRowDisplay — step-row copy, behavior-pinned (F-T4-R2)", () => {
  const base = {
    step_id: "writing-plans:3",
    title: "執行計畫",
    status: "done" as const,
    evidence: ["e1", "e2"],
  };
  it("internal arm: descriptor fact, NO status word, no event carrier", () => {
    const d = stepRowDisplay({ ...base, observable: false });
    expect(d.internal).toBe(true);
    expect(d.noteText).toBe(INTERNAL_STEP_NOTE);
    expect(d.statusWord).toBeNull();          // never an unobserved-lookalike
    expect(d.evidenceText).toBe("No event carrier"); // never a 「0 evidence events」 shape
    expect(d.evidenceCount).toBe(0);
  });
  it("observable rows: absent key == observable, tally is the true count", () => {
    const d = stepRowDisplay({ ...base });
    expect(d.internal).toBe(false);
    expect(d.noteText).toBeNull();
    expect(d.statusWord).toBe("Completed");
    expect(d.evidenceText).toBe("2 evidence events");
    expect(d.evidenceCount).toBe(2);
    const t = stepRowDisplay({ ...base, observable: true });
    expect(t.internal).toBe(false);           // explicit true is a TRUTHY
    // trap for any `step.observable` truthiness mutation — only === false
    // is internal.
    const zero = stepRowDisplay({ ...base, evidence: [] });
    expect(zero.evidenceText).toBe("0 evidence events"); // TRUE zero for an
    expect(zero.internal).toBe(false);          // observable row (缺 != 內部)
  });
  it("status words ride the five-vocab law, off-vocabulary -> honest unknown", () => {
    expect(stepStatusWord("done")).toBe("Completed");
    expect(stepStatusWord("failed")).toBe("Failed");
    expect(stepStatusWord("running")).toBe("Running");
    expect(stepStatusWord("unknown")).toBe(PHASE_UNKNOWN_TEXT);
    expect(stepStatusWord("unobserved")).toBe(PHASE_UNOBSERVED_TEXT);
    expect(stepStatusWord("weird" as never)).toBe(PHASE_UNKNOWN_TEXT);
  });
});

// ------------------------- FB-v0071-R2: 「Worker linkage unconfirmed」 worker-area pin
// brief §1 (delegation 判斷 law): attribution needs a REAL carrier; a run
// with delegate_task activity and ZERO confirmed/inferred worker edges must
// state the brief's literal verbatim. Mutation law: the edge-present arm
// must NOT render the string (this is the arm the final review found dead).
describe("workerLinkUnconfirmed — brief §1 delegation honesty line (FB-v0071-R2)", () => {
  const stageWith = (names: string[]): RunStage => ({
    name: "main", kind: "other", status: "done", started: null, ended: null,
    worker: {
      session_id: null, model: null, goal: null, summary: null,
      tools: names.map((n) => ({ name: n, ok: true, ts: null, args: null })),
      status: "done", tools_total: names.length,
    },
  });
  const edge = (over: Partial<RelationEdge> = {}): RelationEdge => ({
    kind: "delegation", a_type: "run", a_id: "run-root",
    b_type: "worker", b_id: "w1", strength: "confirmed", basis: "carrier",
    ...over,
  });
  it("the brief string ships VERBATIM (single literal source: stepsModel)", () => {
    expect(WORKER_LINK_UNCONFIRMED_TEXT).toBe("Worker linkage unconfirmed");
    const sm = stripComments(readSrc("./stepsModel.ts"));
    expect((sm.match(/"Worker linkage unconfirmed"/g) ?? []).length).toBe(1);
    // the views never reword it — the literal appears in ZERO shipped
    // view sources; they only import the constant.
    for (const v of ["./views/RunDetail.tsx", "./views/SuperpowersWorkflow.tsx"]) {
      expect(stripComments(readSrc(v))).not.toMatch(/Worker linkage unconfirmed/);
      expect(readSrc(v)).toMatch(/WORKER_LINK_UNCONFIRMED_TEXT/);
    }
  });
  it("delegate activity + ZERO delegation edges -> true (the ffh-nochild-1 arm)", () => {
    expect(workerLinkUnconfirmed(baseDetail({
      stages: [stageWith(["skill_view", DELEGATE_TOOL_NAME])],
    }))).toBe(true);
    // relations ABSENT (iron law 2) is the same fact as [] — both arms show:
    expect(workerLinkUnconfirmed(baseDetail({
      stages: [stageWith([DELEGATE_TOOL_NAME])], relations: [],
    }))).toBe(true);
  });
  it("MUTATION ARM: delegate activity + a confirmed/inferred worker edge -> false (never shows)", () => {
    for (const strength of ["confirmed", "inferred"] as const) {
      expect(workerLinkUnconfirmed(baseDetail({
        stages: [stageWith([DELEGATE_TOOL_NAME])],
        relations: [edge({ strength })],
      }))).toBe(false);
    }
  });
  it("non-delegation edges do not count as attribution (kind filter law)", () => {
    expect(workerLinkUnconfirmed(baseDetail({
      stages: [stageWith([DELEGATE_TOOL_NAME])],
      relations: [edge({ kind: "produced", b_type: "artifact", basis: "lane1" })],
    }))).toBe(true);
  });
  it("no delegate activity -> false (generic runs never see the line)", () => {
    expect(workerLinkUnconfirmed(baseDetail({
      stages: [stageWith(["skill_view", "terminal"])],
    }))).toBe(false);
    expect(workerLinkUnconfirmed(baseDetail({ stages: [] }))).toBe(false);
    // worker absent (null) must not crash — optional chain discipline
    expect(workerLinkUnconfirmed(baseDetail({
      stages: [{ name: "x", kind: "other", status: "unknown",
                 started: null, ended: null, worker: null }],
    }))).toBe(false);
  });
  it("e2e/CHECKLIST anchor: data-testid=\"worker-link-note\" exactly once per view", () => {
    for (const v of ["./views/RunDetail.tsx", "./views/SuperpowersWorkflow.tsx"]) {
      const src = stripComments(readSrc(v));
      expect((src.match(/data-testid="worker-link-note"/g) ?? []).length).toBe(1);
      expect(src).toMatch(/workerLinkUnconfirmed\(detail\)/);  // single gate
    }
  });
});

// ============================= v0.0.8 R4 — zone-6 verification LADDER (pure)
// Four tiers, each answering from ONE carrier; the counts tier never
// promotes anything (「計數不是完成證據」 law rides its note verbatim).
describe("verificationLadderRows — the zone-6 ladder (R4)", () => {
  const fp = (i: number) => ({ type: "fingerprint", ref: `0194f1c2-7a3d-7abc-8def-00000000000${i}`, value: `marker-${i}` });
  it("four tiers in fixed order", () => {
    const rows = verificationLadderRows({ recognition: "recognized", methodology: "superpowers" }, []);
    expect(rows.map((r) => r.tier)).toEqual(["recognized", "fingerprint", "declared", "counts"]);
  });
  it("fingerprint vs declared split uses the SAME channel law as the drill (isDeclaredRef)", () => {
    const rows = verificationLadderRows(
      { recognition: "recognized", methodology: "superpowers" },
      [fp(1), { type: "declared", ref: "config://x", value: "declared-1" }]);
    expect(rows[1].values).toEqual(["marker-1"]);
    expect(rows[2].values).toEqual(["declared-1"]);
  });
  it("no evidence -> empty value rows + the counts row states the zero honestly (缺 wording intact)", () => {
    const rows = verificationLadderRows({ recognition: "unrecognized", methodology: "unrecognized" }, undefined);
    expect(rows[1].values).toEqual([]);
    expect(rows[2].values).toEqual([]);
    expect(rows[3].note).toBe("0 interpretation evidence lines — counts are never completion evidence");
  });
  it("absent recognition (old server) renders the honest Not-provided word, methodology unrecognized omits the name", () => {
    const rows = verificationLadderRows({ recognition: undefined, methodology: "unrecognized" }, []);
    expect(rows[0].values).toEqual(["Not provided by source"]);
    expect(rows[0].note).toBe("recognition field absent — older server");
  });
});
