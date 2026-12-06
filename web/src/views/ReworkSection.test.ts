// ReworkSection.test.ts — v0.0.9 W1 rendered pins for the run-level
// Rework face (instruction §3.3/§3.4; H2-ledger F-2 routing). node-only
// discipline: react-dom/server first-paint, like TaskHierarchy.test.ts.
// The fact-gate law is the reason this file exists: the section mounts
// on the `rework` KEY — methodology never reaches it, so the ledger
// lane's run-level sentence and the verification lane's chain render on
// BOTH arms identically.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import ReworkSection from "./ReworkSection";
import type {
  DataSourceEntry, ReworkAttempt, ReworkInstance, RunDetail,
} from "../api";

const T = (s: number) => `2026-12-06T00:0${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}+00:00`;

const ds: DataSourceEntry = {
  name: "test", endpoint: "http://example.test", connection_type: "http",
  auth: null, status: "online", last_checked: null,
};

const at = (over: Partial<ReworkAttempt> = {}): ReworkAttempt => ({
  seq: 1, event_id: "bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb", ...over,
});

const inst = (over: Partial<ReworkInstance> & { id: string }): ReworkInstance => ({
  signal: "verification_retry", linkage: "confirmed", target: { check: "test", command: "pytest -q" },
  attempt_count: 2, first_seq: 1, last_seq: 5,
  attempts: [at({ seq: 1, outcome: "failed", worker_id: "run-1", occurred_at: T(10), detail: { check: "test", command: "pytest -q", tool: "terminal" } }),
             at({ seq: 5, event_id: "cccccccc-cccc-7ccc-8ccc-cccccccccccc", outcome: "passed", worker_id: "run-1", occurred_at: T(40), gap_ms: 30000, detail: { check: "test", command: "pytest -q", tool: "terminal", result_event_id: "dddddddd-dddd-7ddd-8ddd-dddddddddddd" } })],
  evidence: [{ event_id: "bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb", seq: 1, occurred_at: T(10), raw_ref: "raw://h/1" }],
  ...over,
});

const detail = (over: Partial<RunDetail>): RunDetail => ({
  run_id: "run-1", title: "R", started: T(0), methodology: "superpowers",
  recognition: "recognized", stages: [], ...over,
});

const render = (d: RunDetail) =>
  renderToStaticMarkup(createElement(ReworkSection, { ds, detail: d }));

// ------------------------------------------------------------ empty face
describe("the honest empty face — fact-gated, both arms", () => {
  for (const arm of [
    { name: "recognized", methodology: "superpowers", recognition: "recognized" as const },
    { name: "generic", methodology: "unrecognized", recognition: "unrecognized" as const },
  ]) {
    it(`absent rework key -> the verbatim sentence (${arm.name} arm)`, () => {
      const html = render(detail({ methodology: arm.methodology, recognition: arm.recognition }));
      expect(html).toContain("No rework observed.");
      expect(html).not.toMatch(/rw-instance|rw-summary/);
    });
  }
});

// ----------------------------------------------------------- summary face
describe("compact summary first (§3.3) — counts, never a rate", () => {
  const html = render(detail({
    rework: {
      instances: [inst({ id: "rw-1" })],
      summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 1, inferred_n: 0 },
    },
  }));
  it("states the by-signal counts and the linkage split", () => {
    expect(html).toContain("0 phase regression");
    expect(html).toContain("0 ledger fix round");
    expect(html).toContain("1 verification retry");
    expect(html).toContain("1 confirmed · 0 inferred");
  });
  it("carries the standing no-blame note verbatim", () => {
    expect(html).toContain("Observed repetition; cause not inferred.");
  });
  it("expansion ships closed on first paint (§3.3 compact summary first)", () => {
    expect(html).not.toContain("rw-attempt-row");
    expect(html).toContain("rw-instance-rw-1");
  });
  it("the target line names the check and command the wire shipped", () => {
    expect(html).toContain("test: pytest -q");
  });
  it("linkage rides shape + word", () => {
    expect(html).toContain("Linkage confirmed");
    expect(html).toContain("rw-dot-confirmed");
  });
});

// ------------------------------------------------------------- grading
describe("linkage grading is visible, never folded (§3.4)", () => {
  const html = render(detail({
    rework: {
      instances: [inst({ id: "rw-i", linkage: "inferred" })],
      summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 0, inferred_n: 1 },
    },
  }));
  it("an inferred instance carries the muted grammar and the word", () => {
    expect(html).toContain("Linkage inferred");
    expect(html).toContain("rw-dot-inferred");
    expect(html).toContain("rw-inferred");
  });
  it("and never claims the confirmed face", () => {
    expect(html).not.toContain("Linkage confirmed");
  });
});

// --------------------------------------------------------- fourth state
describe("unresolved / unanswered (§3.2) stay distinct faces", () => {
  it("unresolved ids render the unresolved line", () => {
    const html = render(detail({
      rework: {
        instances: [inst({ id: "rw-u", resolution: "unresolved",
                           attempts: [at({ outcome: "failed", worker_id: "run-1" })] })],
        summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 1, inferred_n: 0, unresolved_instance_ids: ["rw-u"] },
      },
    }));
    expect(html).toContain("Repeated attempts remain unresolved on 1 instance");
    expect(html).toContain("Later fact: unresolved");
  });
  it("unanswered ids render the fourth-state line", () => {
    const html = render(detail({
      rework: {
        instances: [inst({ id: "rw-n", attempts: [at({ outcome: "unanswered", worker_id: "run-1" })] })],
        summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 0, verification_retry: 1 }, confirmed_n: 1, inferred_n: 0, unanswered_instance_ids: ["rw-n"] },
      },
    }));
    expect(html).toContain("called and never answered");
    expect(html).toContain("Called, never answered");
  });
  it("an instance whose outcome was never stated says Not observed — no default", () => {
    const html = render(detail({
      rework: {
        instances: [inst({ id: "rw-x", signal: "ledger_fix_round",
                           target: { task_n: 2 },
                           attempts: [at({ detail: { path: "docs/LEDGER.md", text_digest: "ab", strength: "file-landed", round: 1, of: 5 } })] })],
        summary: { instances: 1, by_signal: { phase_regression: 0, ledger_fix_round: 1, verification_retry: 0 }, confirmed_n: 1, inferred_n: 0 },
      },
    }));
    expect(html).toContain("Task 2");
    expect(html).toContain("Ledger fix round");
    expect(html).toContain("Outcome Not observed");
  });
});
