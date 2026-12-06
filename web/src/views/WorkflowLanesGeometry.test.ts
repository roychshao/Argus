// WorkflowLanesGeometry — v0.0.9 F1 settlement knife MAJOR-1 pin set.
// Landed (renamed) from .superpowers/sdd-v009/seatb-adversarial-geometry.test.ts
// — Seat B's adversarial fixture that KILLS the F2 mutation (NODE_FAN_NEAR_PCT
// 34→20 escaped the blade corpus: its P2-1 legs use shapes whose first-fit
// fans identically at thresholds 10–34, so the 8-collision mutant face stayed
// GREEN). Re-measures the collision law on shapes the blade corpus never
// tried: 20 nodes one lane (uniform ~5.26% deltas), delta-10/12 mid-cluster
// pairs, long names, zero timestamps. Plus the SOURCE PIN: the placement
// constant and the CSS slot cap it derives from may never drift apart.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import WorkflowLanes from "./WorkflowLanes";
import type { RunDetail, StepInstance, StepPhase, WorkflowSteps } from "../api";

const T = (s: number) => `2026-12-06T00:${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}+00:00`;
const inst = (over: Partial<StepInstance> = {}): StepInstance => ({
  marker: "superpowers:x", skill: "x", event_id: `ev-${over.seq ?? 1}`, seq: 1,
  ts: T(10), worker_id: "run-1", ordinal: 1, ...over });
const phase = (p: string, st: StepPhase["status"], is: StepInstance[]): StepPhase => ({ phase: p, status: st, span: null, instances: is });
const steps = (ph: StepPhase[]): WorkflowSteps => ({ phases: ph, order_notes: [] });
const detail = (over: Partial<RunDetail>): RunDetail => ({
  run_id: "run-1", title: "R", started: T(0), methodology: "superpowers",
  recognition: "recognized", stages: [], steps: steps([phase("plan", "done", [])]), ...over });
const render = (d: RunDetail) =>
  renderToStaticMarkup(createElement(WorkflowLanes, { detail: d, selectedPhase: null, onSelect: () => undefined }));

const slots = (html: string) => [...html.matchAll(/class="wf-node-slot" style="left:(\d+(?:\.\d+)?)%(?:;top:calc\(50% ([+-]) (\d+)px\))?"/g)]
  .map((m) => ({ left: Number(m[1]), dy: m[2] ? Number(m[3]) * (m[2] === "-" ? -1 : 1) : 0 }));

// The numeric collision law at ANY viewport: chip box <= FOOTPRINT% of the
// track (max-width cap) so same-row pairs need |Δleft| >= FOOTPRINT, else
// the vertical row step 46px. FOOTPRINT is parsed from the shipped CSS.
// (node fs via the house dynamic-import discipline — no @types/node here.)
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as { readFileSync(path: URL, encoding: string): string };
const css = fs.readFileSync(new URL("../theme.css", import.meta.url), "utf8");
const FOOTPRINT = Number(/\.wf-node-slot[^}]*max-width:\s*(\d+(?:\.\d+)?)%/.exec(css)?.[1] ?? -1);
const ROW = 46;
const WIDTHS = [1440, 1024, 768, 390, 360];

function collide(sl: { left: number; dy: number }[], trackPx: number, chipNaturalPx = 400): number {
  // worst-case: every chip renders min(natural, footprint% of track) wide
  const w = Math.min(chipNaturalPx, (FOOTPRINT / 100) * trackPx);
  let n = 0;
  for (let i = 0; i < sl.length; i++) for (let j = i + 1; j < sl.length; j++) {
    if (sl[i].dy !== sl[j].dy) continue;                       // different rows never touch (46px step > chip h)
    if (Math.abs(sl[i].left - sl[j].left) * trackPx / 100 < w) n++;
  }
  return n;
}

describe("Seat-B adversarial geometry", () => {
  it("the footprint cap is a real 34% (the law's only width-independent anchor)", () => {
    expect(FOOTPRINT).toBe(34);
  });

  it("F1 MAJOR-1 source pin: NODE_FAN_NEAR_PCT equals the slot-cap it derives from", () => {
    // u1-fix-report.md "Why 34": NODE_FAN_NEAR_PCT is the .wf-node-slot
    // max-width CSS cap (theme.css) RESTATED as the placement law — a chip
    // reaches at most 17% either side of its centre, so centres >= the cap
    // apart cannot overlap at ANY viewport (and zero JS width branching).
    // Pin the shipped SOURCE, not just the rendered face: if the constant
    // and the CSS cap ever drift apart, the fan law silently loses its
    // width-independent anchor (Seat B mutation F2: 34→20).
    const src = fs.readFileSync(new URL("./WorkflowLanes.tsx", import.meta.url), "utf8");
    const m = /const NODE_FAN_NEAR_PCT\s*=\s*(\d+)/.exec(src);
    expect(m, "NODE_FAN_NEAR_PCT must exist as a literal in the shipped source").not.toBeNull();
    expect(Number(m![1])).toBe(FOOTPRINT);  // equality to the CSS cap IS the derivation
    expect(Number(m![1])).toBe(34);
    void ROW;  // the row-step law lives in the collide() geometry above
  });

  it("20 nodes in ONE lane: pairwise collision-free at all five widths", () => {
    const html = render(detail({
      steps: steps([phase("plan", "done",
        Array.from({ length: 20 }, (_, k) => inst({ seq: k + 1, event_id: `e${k}`, ts: T(k * 3) })))]),
    }));
    const sl = slots(html);
    expect(sl.length).toBe(20);
    for (const W of WIDTHS) expect(collide(sl, W), `track ${W}px`).toBe(0);
  });

  it("mid-delta cluster (10/12% gaps) never shares a row", () => {
    // seq chosen so clamped lefts land ~10-12 apart — the shape the
    // blade's demo-42 legs (deltas 8/2/3 and a 58 outlier) skip.
    const seqs = [1, 4, 6, 8, 11]; // pct 0/23/36/50/73 -> some ~10-14 gaps after clamp
    const html = render(detail({ steps: steps([phase("plan", "done",
      seqs.map((s, i) => inst({ seq: s, event_id: `m${i}`, ts: T(s * 5) })))]), }));
    const sl = slots(html);
    expect(sl.length).toBe(seqs.length);
    for (const W of WIDTHS) expect(collide(sl, W), `track ${W}px`).toBe(0);
  });

  it("long names keep the truncate carrier (never an unbounded inline text)", () => {
    const long = "superpowers:" + "u".repeat(200);
    const html = render(detail({ steps: steps([phase("plan", "done",
      [inst({ seq: 1, event_id: "L1", skill: long, marker: long })])]), }));
    expect(html).toContain("truncate-1");   // the CSS ellipsis carrier rides the chip label
    const m = html.match(/class="[^"]*truncate-1[^"]*"[^>]*>([^<]*)</);
    expect(m).not.toBeNull();
    expect(m![1].length).toBeLessThanOrEqual(64); // display label stays bounded (title attr carries the rest)
  });

  it("zero timestamps: sequence-only placement, geometry law still holds", () => {
    const html = render(detail({
      steps: steps([phase("plan", "done",
        Array.from({ length: 12 }, (_, k) => inst({ seq: k + 1, event_id: `z${k}`, ts: null as unknown as string })))]),
    }));
    expect(html).toContain("wf-sequence-only");
    const sl = slots(html);
    expect(sl.length).toBe(12);
    for (const W of WIDTHS) expect(collide(sl, W), `track ${W}px`).toBe(0);
  });
});
