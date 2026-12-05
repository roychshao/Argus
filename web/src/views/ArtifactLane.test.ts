// ArtifactLane.test.ts — v0.0.7 T3 DOM/wording structural pins (node-only,
// repo discipline: vitest env=node, no jsdom — the component's pure halves
// are exported and exercised directly; render-shape laws ride the same
// source-grep pattern stepsModel.test.ts established).
//
// Binding inputs:
//  * anchors: artifact-lane / artifact-drawer exactly once (e2e contract,
//    plan Task 3 Interfaces);
//  * both arms: RunDetail mounts ArtifactLane OUTSIDE the rail/generic
//    ternary and the static ARTIFACT_EMPTY card is GONE (design §3.4 —
//    the audit-named lying card path is eliminated);
//  * C5/F-T4-R1 law carried: zero href in the lane component (every jump
//    is a button or a real #/run/<id> route link, never an in-page
//    fragment, never href="#...");
//  * D3 (ledger ruling): the drawer stage line reads occurrence.stage —
//    per-occurrence, NOT entry-level.
import { describe, expect, it } from "vitest";
// node fs via the repo's dynamic-import discipline (no @types/node in the
// tsconfig — see stepsModel.test.ts for the same pattern).
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import {
  CROSS_RUN_SCAN_CAP, WRITE_CALLS_SILENT_TEXT, scanRunsLabel, stageLineText,
  type ArtifactEntry, type ArtifactOccurrence,
} from "../artifactsModel";
import { laneAriaLabel, laneHeading, runRouteLink, sectionKindCounts } from "./ArtifactLane";

const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

describe("DOM anchors (e2e contract)", () => {
  const lane = stripComments(readSrc("./ArtifactLane.tsx"));
  it("artifact-lane appears exactly once", () => {
    expect((lane.match(/data-testid="artifact-lane"/g) ?? []).length).toBe(1);
  });
  it("artifact-drawer appears exactly once", () => {
    expect((lane.match(/data-testid="artifact-drawer"/g) ?? []).length).toBe(1);
  });
  it("zero href attributes in the lane component (hash-router law, F-T4-R1)", () => {
    expect(lane).not.toMatch(/href=/);
  });
  it("the cross-run jump is a ROUTE link built by runRouteLink (#/run/<id> — existing route, never a fragment)", () => {
    expect(lane).toContain("runRouteLink(");
    expect(runRouteLink("r/1")).toBe("#/run/r%2F1");
  });
  it("drawer root reuses the sp-drawer shell", () => {
    expect(lane).toContain('"sp-drawer"');
  });
});

describe("RunDetail integration — static card replaced, both arms mount", () => {
  const rd = readSrc("./RunDetail.tsx");
  it("the static empty card is gone from RunDetail", () => {
    expect(rd).not.toContain("ARTIFACT_EMPTY_TEXT");
    expect(rd).not.toContain("本版尚無產出端");
  });
  it("ArtifactLane is imported and mounted exactly once, outside the ternary", () => {
    expect(rd).toMatch(/import ArtifactLane from/);
    expect((rd.match(/<ArtifactLane/g) ?? []).length).toBe(1);
  });
  it("mounts when ds[0] exists (generic AND rail arms share it)", () => {
    const m = rd.match(/\{ds\[0\] && <ArtifactLane[\s\S]*?\}?\s*\}/);
    expect(m, "ds-guarded single mount missing").toBeTruthy();
    // V2 pin-refresh (design §7.2): the R4 order (lane BEFORE
    // <InterpretationPanel) encoded the old flow-column topology. Review
    // §2 makes Artifacts its OWN zone AFTER the methodology zone, so the
    // lane's usage now sits BETWEEN the methodology-zone and
    // verification-zone hooks. The surviving law: single, ds-guarded,
    // outside any rail/generic branch.
    const mountAt = rd.indexOf("<ArtifactLane");
    expect(mountAt).toBeGreaterThan(0);
    expect(mountAt).toBeGreaterThan(rd.indexOf('data-testid="methodology-zone"'));
    expect(mountAt).toBeLessThan(rd.indexOf('data-testid="verification-zone"'));
  });
});

describe("lane copy table", () => {
  it("heading + aria label (section「本 run 產出的檔案」)", () => {
    expect(laneHeading()).toBe("Artifacts");
    expect(laneAriaLabel()).toBe("Artifacts");
  });
  it("write-calls-silent copy renders on its arm; NO release-label probe survives (FB-07-1)", () => {
    const lane = stripComments(readSrc("./ArtifactLane.tsx"));
    expect(lane).toContain("WRITE_CALLS_SILENT_TEXT");
    expect(WRITE_CALLS_SILENT_TEXT).toContain("same dataset-id");
    expect(WRITE_CALLS_SILENT_TEXT).toContain("event-level records stay queryable");
    // the lane performs zero /instance probe — the server label fed the
    // retired pre-v007 arm ONLY (mutation-proof: re-adding the fetch fails)
    expect(lane).not.toMatch(/getInstanceInfo|InstanceInfo|ARTIFACT_PRE_V007|pre-v007/);
  });
  it("empty arm reuses the v0.0.6 ARTIFACT_EMPTY_TEXT (verbatim carry)", () => {
    const lane = readSrc("./ArtifactLane.tsx");
    expect(lane).toContain("ARTIFACT_EMPTY_TEXT");
  });
});

describe("occurrence → drawer data plumbing (D3: stage is per-OCCURRENCE)", () => {
  const occ = (over: Partial<ArtifactOccurrence> = {}): ArtifactOccurrence => ({
    event_id: "e", seq: 1, occurred_at: "2026-12-03T01:00:00+00:00",
    worker_id: "w", ok: null, call_name: null, stage: null, ...over,
  });
  it("sectionKindCounts counts entries, not occurrences", () => {
    const es: ArtifactEntry[] = [
      { path: "/a", kind: "file", occurrences: [occ(), occ()] },
      { path: "/b", kind: "file", occurrences: [occ()] },
    ];
    expect(sectionKindCounts(es)).toEqual({ files: 2, occurrences: 3 });
  });
  it("the drawer stage line consumes occurrence.stage (grep pin)", () => {
    const lane = stripComments(readSrc("./ArtifactLane.tsx"));
    expect(lane).toMatch(/stageLineText\(\s*occ/);
  });
  it("stageLineText of an unpaired occurrence never claims success", () => {
    expect(stageLineText(occ(), { rootId: "r" })).toContain("Result: Not observed");
  });
  it("scan label caps at CROSS_RUN_SCAN_CAP=200", () => {
    expect(CROSS_RUN_SCAN_CAP).toBe(200);
    expect(scanRunsLabel(CROSS_RUN_SCAN_CAP, false)).toContain("not exhaustive");
  });
});

describe("T4 carried fixes (ledger F-T3-R1/R2/R3 + raw hop)", () => {
  const lane = stripComments(readSrc("./ArtifactLane.tsx"));
  const css = readSrc("../theme.css");
  it("F-T3-R1: the drawer header path wraps (al-dpath) — NO second CSS clip over pathDisplay", () => {
    // exactly one drawer-header span, carrying al-dpath and NOT truncate-1
    const heads = lane.match(/className="sp-pname[^"]*"/g) ?? [];
    expect(heads.length).toBe(1);
    expect(heads[0]).toContain("al-dpath");
    expect(heads[0]).not.toContain("truncate-1");
    // the wrap rule exists, token-only (hex-zero guard unaffected)
    expect(css).toMatch(/\.al-dpath \{ white-space: normal; overflow-wrap: break-word; \}/);
    // head…tail law + full value in title stay intact
    expect(lane).toContain("{pathDisplay(path)}");
    expect(lane).toMatch(/className="sp-pname[^"]*" title=\{path\}/);
  });
  it("F-T3-R2: the serial line draws from the points' min..max ONLY — no links consumption", () => {
    expect(lane).toContain("Math.min(...row.points.map((p) => p.xPct!))");
    expect(lane).not.toMatch(/\brow\.links\b|\bmodel\.links\b|from "\.\.\/artifactsModel".*links/s);
  });
  it("F-T3-R3: the scan count + exhaustion go through the pure helpers", () => {
    expect(lane).toContain("scanTally(scannedDetails.length, exhausted)");
    expect(lane).toContain("spineCapExhausted(");
    expect(lane).not.toContain("scannedDetails.length + 1");
  });
  it("the raw hop expander exists exactly once, on <details>, zero href", () => {
    expect((lane.match(/data-testid="artifact-rawhop"/g) ?? []).length).toBe(1);
    expect(lane).toMatch(/<details[^>]*artifact-rawhop/);
    expect(lane).not.toMatch(/href=/);
  });
});

// --------------------------------------------- v0.0.7.1 T4 three-tier pin
// Owner brief §6: the drawer distinguishes 「Called／File observed／結果已
// 驗證」; the THIRD lamp lights ONLY through confirmed verification
// evidence (verificationTiers purity + the self-reported NEGATIVE are
// pinned in artifactsModel.test.ts; here: the mount + single-source law).
describe("drawer three-tier mount (v0.0.7.1 T4)", () => {
  const lane = stripComments(readSrc("./ArtifactLane.tsx"));
  it("the tiers list mounts once via verificationTiers (labels single-sourced upstream)", () => {
    expect((lane.match(/data-testid="artifact-tiers"/g) ?? []).length).toBe(1);
    expect(lane).toContain("verificationTiers(");
    for (const word of ["Called", "File observed", "Result verified"]) {
      expect(lane).not.toContain(`"${word}"`); // literals live in artifactsModel only
    }
  });
  it("dark rides bg-neutral, lit rides bg-success — never error/warning on tier rows", () => {
    const m = lane.match(/ArtifactTiers[\s\S]*?data-testid="artifact-tiers"[\s\S]*?<\/ul>/);
    expect(m, "tiers block missing").toBeTruthy();
    expect(m![0]).toContain('"bg-success" : "bg-neutral"');
    expect(m![0]).not.toMatch(/bg-error|bg-warning/);
  });
});
