// InterpretationPanel.test.ts — v0.0.8 T5 hierarchy pins (design §5, the
// logged T4 conflict: the evidence list rendered FULLY OPEN at first paint).
// No jsdom in this repo (vitest env=node), so the render assert rides
// react-dom/server's renderToStaticMarkup — it exercises the real component
// with its real initial useState, which is exactly the FIRST-PAINT state the
// directive rules on. Pins: (1) the disclosure button is collapsed by
// DEFAULT (aria-expanded="false"), (2) the count is visible in the header,
// (3) no evidence ROW renders at first paint (identity values absent from
// the markup), (4) the honesty sentence — a primary claim, not detail —
// stays visible regardless.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import InterpretationPanel from "./InterpretationPanel";
import type { DataSourceEntry, InterpretationResponse } from "../api";

const ds: DataSourceEntry = {
  name: "Local", endpoint: "", connection_type: "http",
  auth: null, status: "unknown", last_checked: null,
};

const mkEvidence = (n: number) =>
  Array.from({ length: n }, (_, i) => ({
    type: "fingerprint" as const,
    ref: `ev-${i}-${"x".repeat(32)}`,
    value: `EVIDENCE_ROW_MARKER_${i}`,
  }));

const resp = (n: number): InterpretationResponse => ({
  current: {
    interpretation_id: "int-1",
    run_id: "run-1",
    methodology: "superpowers",
    dev_activity: true,
    recognition: "recognized",
    evidence: mkEvidence(n),
    supersedes: null,
    produced_by: "rule-classifier",
    created_at: "2026-12-01T00:00:00+00:00",
  },
  history: [],
});

const render = (data: InterpretationResponse) =>
  renderToStaticMarkup(
    createElement(InterpretationPanel, { ds, data, runId: "run-1" }),
  );

describe("InterpretationPanel evidence list — default-collapsed (design §5)", () => {
  it("first paint: disclosure collapsed, count visible, ZERO rows rendered", () => {
    const html = render(resp(20));
    // (1) the button exists with the panel's OWN disclosure pattern
    expect(html).toMatch(/aria-expanded="false"/);
    // (2) the count rides the header text
    expect(html).toContain("Evidence — 20 items");
    // (3) no evidence row is in the DOM at first paint
    expect(html).not.toContain("EVIDENCE_ROW_MARKER_0");
    expect(html).not.toContain("EVIDENCE_ROW_MARKER_19");
    expect(html).not.toContain("fingerprint");
    // (4) the honesty sentence — a primary claim — is NOT hidden by the fix
    expect(html).toContain("Observing a skill or an event does not prove");
  });

  it("zero-evidence record: header still shows the count, collapsed by default", () => {
    const html = render(resp(0));
    expect(html).toContain("Evidence — 0 items");
    expect(html).toMatch(/aria-expanded="false"/);
    // nothing else to hide — the empty line only ever exists inside the list
    expect(html).not.toContain("No decisive evidence.");
  });

  it("the old front-loaded affordance is gone: no always-open row list", () => {
    // Regression tripwire for the exact conflict text routed from T4:
    // the list header must be a disclosure BUTTON, not a bare <p> + <ul>.
    const html = render(resp(3));
    const ul = html.indexOf("<ul");
    expect(ul, "evidence <ul> must not render at first paint").toBe(-1);
    expect(html).toContain("Evidence — 3 items");
  });
});
