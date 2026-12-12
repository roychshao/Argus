// RunDetail.test.ts — 12/12 全砍 REWRITE: the fact-only detail page.
// The old six-zone pins (Methodology recognition card, Relations,
// Progress strip, evidence drill, artifacts lane, rework section) are
// CUT with the identification faces. What remains pinned: the pure
// event-search predicate (clock law: occurred_at is NOT a search
// field), the stage-fold status law, the carrier dispatch on the
// plan, and the structural no-identification law on the source.
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import { eventMatches } from "./RunDetail";
import type { CanonicalEvent } from "../api";

const rawSrc = fs.readFileSync(new URL("./RunDetail.tsx", import.meta.url), "utf8");
// comments document the cut (the header names what left); the structural
// law is about the SHIPPED CODE — strip comments before scanning.
const src = rawSrc.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const ev = (over: Partial<CanonicalEvent> = {}): CanonicalEvent => ({
  event_id: "e1", occurred_at: "2026-12-01T00:00:00Z",
  source: { runtime: "hermes", native_id: "n1", native_type: "x",
            raw_ref: "raw://live/e1" },
  trace: { run_id: "r1" }, seq: 7, kind: "tool_call",
  payload: {}, ...over,
});

describe("eventMatches — the client search predicate", () => {
  it("an empty query is the identity — never a filter of nothing", () => {
    expect(eventMatches(ev(), "")).toBe(true);
    expect(eventMatches(ev(), "   ")).toBe(true);
  });
  it("matches kind / seq / raw_ref substrings, case-insensitive", () => {
    expect(eventMatches(ev(), "TOOL_CALL")).toBe(true);
    expect(eventMatches(ev(), "7")).toBe(true);
    expect(eventMatches(ev(), "RAW://LIVE")).toBe(true);
    expect(eventMatches(ev(), "zzz")).toBe(false);
  });
  it("matches payload.name / payload.status when the strings are there", () => {
    expect(eventMatches(ev({ payload: { name: "Bash" } }), "bash")).toBe(true);
    expect(eventMatches(ev({ payload: { status: "done" } }), "done")).toBe(true);
    // a non-string payload field never String()-coerces into the haystack
    expect(eventMatches(ev({ payload: { name: 42 } }), "42")).toBe(false);
  });
  it("CLOCK LAW: occurred_at is deliberately NOT a search field", () => {
    const e = ev({ occurred_at: "2026-12-25T08:00:00Z" });
    expect(eventMatches(e, "2026-12-25")).toBe(false);
  });
});

describe("carrier dispatch — the projected face (K5, structural)", () => {
  it("the source dispatches on plan.carrier into the three carriers", () => {
    expect(src).toContain('plan.carrier === "dag"');
    expect(src).toContain('plan.carrier === "strip"');
    expect(src).toContain("<WorkflowRail");
    expect(src).toContain("<WorkflowDag");
    expect(src).toContain("<WorkflowStrip");
  });
  it("the projector input carries NO identity field (the structural law)", () => {
    expect(src).toContain("project({");
    const projCall = src.slice(src.indexOf("project({"), src.indexOf("}), [detail]"));
    expect(projCall).toContain("graph:");
    expect(projCall).toContain("reservedGroups:");
    expect(projCall).not.toMatch(/methodology|identity|recognition/);
  });
  it("the plan type is the projector's inferred face (no separate alias)", () => {
    // RunDetail consumes project()'s return directly — there is no
    // hand-rolled plan type to drift from the projector contract.
    expect(src).not.toMatch(/interface\s+\w*Plan\w*\s*\{/);
  });
  it("the observation face rides the wire's TASKS projection (stage_marker join)", () => {
    // the phases input is derived by the pure model from detail.tasks
    // (marker task titles ARE the stated stage names) — never a
    // stand-in, never an identity field.
    expect(src).toContain('from "../phaseModel"');
    expect(src).toMatch(/phases: observedPhases\(detail\?\.tasks\)/);
  });
  it("the stage rows carry a status rail (wire statuses only, visual)", () => {
    expect(src).toContain("stage-rail");
    expect(src).toMatch(/STAGE_RAIL_CLASS\[s\.status\]/);
  });
  it("the absent-declaration face states the absence (never blank, never 無)", () => {
    expect(src).toContain("No declared workflow profile");
    expect(src).not.toMatch(/無/);
  });
});

describe("12/12 全砍 structural law — the source carries no identification tokens", () => {
  it("no methodology/fingerprint/recognition/evidence-grammar/Sdd token", () => {
    for (const bad of ["methodology", "fingerprint", "recognition",
                       "evidence_grammar", "Sdd", "runModel", "outcomeModel",
                       "progressModel", "stepsModel", "tasksModel",
                       "InterpretationPanel", "VerificationPanel",
                       "ArtifactLane", "ReworkSection"]) {
      expect(src).not.toContain(bad);
    }
  });
  it("the workflow zone reads the plan ONLY (projector-driven, K5)", () => {
    expect(src).toContain('from "../uiProjector"');
    expect(src).toContain("plan.carrier");
  });
  it("the tasks face feeds the workflow graph (observedPhases), never a separate zone", () => {
    // Roy 12/12: the tasks zone is REMOVED — the wire's tasks projection
    // now rides the WORKFLOW graph as the observation face (the pure
    // phaseModel derivation); there is no standalone Tasks section.
    expect(src).toContain("detail?.tasks");
    expect(src).toContain("observedPhases");
    expect(src).not.toContain("No task data observed for this run.");
  });
});
