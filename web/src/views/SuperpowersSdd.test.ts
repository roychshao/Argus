// SuperpowersSdd.test.ts — v0.0.8.1 T2 DOM pins (renderToStaticMarkup,
// the repo's no-jsdom DOM discipline — InterpretationPanel.test.ts
// pattern). Synthetic payloads cover every TIER x ATTRIBUTION combo and
// every empty state; the named mutants (chip tier swap, absent-vs-empty
// conflation, run-level strip drop) each die on a testid/class/word
// inequality here or in sddEvidenceModel.test.ts.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import SuperpowersWorkflow, { SddEvidenceList } from "./SuperpowersWorkflow";
import {
  SDD_EMPTY_LIST_TEXT, SDD_EMPTY_TEXT, SDD_NOT_GREEN_TEXT,
  SDD_UNATTRIBUTED_WORD, chipsForPhase, sddEvidenceView, sddOverflowTitle,
} from "../sddEvidenceModel";
import type { SddView } from "../sddEvidenceModel";
import { hintRows, railRows, splitRail } from "../stepsModel";
import type {
  DataSourceEntry, RunDetail, SddEvidenceLine, SddScriptRun, SddTaskEvidence,
} from "../api";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const ds: DataSourceEntry = {
  name: "Local", endpoint: "", connection_type: "http",
  auth: null, status: "unknown", last_checked: null,
};

const T = (s: number) => `2026-12-05T00:00:${String(s).padStart(2, "0")}+00:00`;

const phases = [
  { phase: "plan", status: "done" as const, span: { start: T(0), end: T(10) },
    instances: [{ marker: "superpowers:writing-plans:1", skill: "writing-plans",
                  event_id: "p1", seq: 1, ts: T(0), worker_id: "root", ordinal: 1 }] },
  { phase: "implement", status: "done" as const, span: { start: T(10), end: T(20) },
    instances: [{ marker: "superpowers:executing-plans:1", skill: "executing-plans",
                  event_id: "p2", seq: 2, ts: T(10), worker_id: "root", ordinal: 1 }] },
];

const line = (over: Partial<SddEvidenceLine> = {}): SddEvidenceLine => ({
  kind: "task-complete", text: "Task 1: complete — ledger line",
  text_digest: "a".repeat(64), strength: "file-landed",
  path: ".superpowers/sdd/v0081/progress.md", event_id: "e-l1",
  raw_ref: "raw://h/e-l1", ts: T(5), ...over,
});
const run = (over: Partial<SddScriptRun> = {}): SddScriptRun => ({
  script: "task-done", green: true, event_id: "e-r1",
  raw_ref: "raw://h/e-r1", ts: T(6), ...over,
});
const rec = (over: Partial<SddTaskEvidence> = {}): SddTaskEvidence => ({
  task_n: 1, status: "mechanical", lines: [], script_runs: [], ...over,
});

const detail = (sdd?: RunDetail["sdd_evidence"]): RunDetail => ({
  run_id: "root", title: null, started: T(0), methodology: "superpowers",
  recognition: "recognized", stages: [], steps: { phases, order_notes: [] },
  ...(sdd === undefined ? {} : { sdd_evidence: sdd }),
}) as RunDetail;

const renderRail = (d: RunDetail) =>
  renderToStaticMarkup(createElement(SuperpowersWorkflow, { ds, detail: d }));
const renderList = (d: RunDetail, view: SddView) =>
  renderToStaticMarkup(createElement(SddEvidenceList, { ds, detail: d, view }));

// ------------------------------------------------- rail: chip + legend
describe("rail tier chips — attribution drives placement", () => {
  it("one green script run + one file-landed line inside plan chip the plan node, mechanical+file glyphs and words ship", () => {
    const html = renderRail(detail([
      rec({ script_runs: [run()], lines: [line()] }),
    ]));
    const planAt = html.indexOf('data-phase="plan"');
    const implAt = html.indexOf('data-phase="implement"');
    const chipAt = html.indexOf('data-testid="sdd-rail-chips-plan"');
    expect(planAt).toBeGreaterThan(-1);
    expect(chipAt).toBeGreaterThan(planAt);
    expect(chipAt).toBeLessThan(implAt); // the chips sit on the PLAN node
    expect(html).toContain("sdd-tier-mechanical");
    expect(html).toContain("sdd-tier-file");
    expect(html).toContain("Mechanical");
    expect(html).toContain("File-landed");
  });
  it("e2e hooks (T2f): per-phase chips testid + data-sdd-tier on every rail chip", () => {
    const html = renderRail(detail([
      rec({ script_runs: [run({ green: false })], lines: [line()] }),
    ]));
    const at = html.indexOf('data-testid="sdd-rail-chips-plan"');
    expect(at).toBeGreaterThan(-1);
    const chips = html.slice(at, html.indexOf("</button>", at));
    // ONLY the tier-bearing row chips (ruling 1A) — and it carries the attr
    expect((chips.match(/data-sdd-tier="/g) ?? []).length).toBe(1);
    expect(chips).toContain('data-sdd-tier="file-landed"');
  });
  it("a claim-only line chips the warning-outline face with its word (dual encoding, never color-only)", () => {
    const html = renderRail(detail([
      rec({ status: "not_observed", lines: [line({ strength: "claim-only", path: null })] }),
    ]));
    expect(html).toContain("sdd-tier-claim");
    expect(html).toContain("Claim-only");
    expect(html).toContain('class="sdd-tier-glyph sdd-tier-claim"');
  });
  it("unattributed evidence stays rail-QUIET — the chips only ride window-claimed phases", () => {
    const html = renderRail(detail([rec({ lines: [line({ ts: T(99) })] })]));
    expect(html).not.toMatch(/data-testid="sdd-rail-chips/);
  });
  it("F4 unified attribution: a ts in the META window reads the SAME phase on both lanes", () => {
    const withMeta = [...phases, { phase: "meta", status: "done" as const,
      span: { start: T(40), end: T(50) }, instances: [] }];
    const records = [rec({ lines: [line({ event_id: "mm", ts: T(45) })] })];
    const v = sddEvidenceView({ sdd_evidence: records }, withMeta);
    expect(v.rows[0].phase).toBe("meta"); // attributed, like the hint lane
    const h = renderList(detail(records), v);
    expect(h).toContain("· meta");
    expect(h).not.toContain(SDD_UNATTRIBUTED_WORD);
    // chips still ride WORKFLOW nodes only — the rail is quiet for meta
    const rail = renderRail({ ...detail(records),
      steps: { phases: withMeta, order_notes: [] } } as RunDetail);
    expect(rail).not.toMatch(/data-testid="sdd-rail-chips/);
  });
  it("T2g carrier pin: a meta-window ts rides the REAL rows path (railRows) into BOTH lanes and the drawer", () => {
    // The F4 test above feeds sddEvidenceView a HAND-BUILT phases array —
    // a mutant could pass it while the COMPONENT passed the meta-stripped
    // pool. This pin forbids that lie: the phases come from railRows() on
    // a WIRE-SHAPED detail (the component's own rows construction,
    // stepsModel.ts railRows = steps.phases passthrough), and the ONE
    // returned `rows` value is fed to BOTH sddEvidenceView and hintRows,
    // exactly as SuperpowersWorkflow.tsx does. A synthesized ts inside
    // the meta span must therefore say '· meta' in the rendered drawer.
    const wire = {
      ...detail(),
      steps: {
        phases: [...phases, { phase: "meta", status: "done" as const,
          span: { start: T(40), end: T(50) }, instances: [] }],
        order_notes: [],
      },
      sdd_evidence: [rec({ task_n: 5, status: "not_observed",
        lines: [line({ event_id: "g-meta", ts: T(45), strength: "claim-only",
                       path: null, text: "Task 5 done — meta session note." })] })],
    } as RunDetail;
    const rows = railRows(wire);
    expect(rows).not.toBeNull();
    expect(rows!.some((p) => p.phase === "meta")).toBe(true); // passthrough keeps meta
    const v = sddEvidenceView(wire, rows);                    // evidence lane
    expect(v.rows[0].phase).toBe("meta");
    const h = hintRows([{ hint: "git log", event_id: "g-hint", ts: T(45), ok: true }], rows);
    expect(h[0].phase).toBe("meta");                         // hints lane, SAME value
    // The pre-T2f gap, kept as the semantic witness: the meta-stripped
    // half alone answers NULL for this ts — that pool must reach neither lane.
    expect(sddEvidenceView(wire, splitRail(rows!).workflow).rows[0].phase).toBeNull();
    const html = renderList(wire, v);
    expect(html).toContain("· meta");
    expect(html).not.toContain(SDD_UNATTRIBUTED_WORD);
  });
  it("CHIP TIER SWAP knife: a file-landed row never paints the mechanical class", () => {
    const html = renderRail(detail([rec({ lines: [line()], status: "file-landed" })]));
    const at = html.indexOf('data-testid="sdd-rail-chips-plan"');
    const chips = html.slice(at, html.indexOf("</button>", at));
    expect(chips).toContain("sdd-tier-file");
    expect(chips).not.toContain("sdd-tier-mechanical");
  });
  it("cap face: >4 attributed rows show four chips + a counted +N overflow — nothing silently dropped", () => {
    const html = renderRail(detail([rec({
      lines: Array.from({ length: 6 }, (_, i) => line({ event_id: `x${i}` })),
    })]));
    expect(html).toContain("sdd-tier-more");
    expect(html).toContain("+2");
    expect(html).toContain("full list in the phase details");
    // F5(a): the +N title is the MODEL's copy-table face, rendered verbatim
    const m = html.match(/title="([^"]*full list in the phase details)"/);
    expect(m?.[1]).toBe(sddOverflowTitle(chipsForPhase(
      sddEvidenceView({ sdd_evidence: [rec({
        lines: Array.from({ length: 6 }, (_, i) => line({ event_id: `x${i}` })),
      })] }, phases).rows).overflow));
  });
});

describe("legend law — tiers advertised only when they can be shown", () => {
  it("present key: the three tier legend entries ride the legend row", () => {
    const html = renderRail(detail([rec({ script_runs: [run()] })]));
    for (const t of ["mechanical", "file", "claim"]) {
      expect(html).toContain(`sdd-legend-${t === "file" ? "file-landed" : t === "claim" ? "claim-only" : t}`);
    }
    expect(html).toContain('data-testid="sdd-legend-file-landed"');
    expect(html).toContain('data-testid="sdd-legend-claim-only"');
  });
  it("absent key: the rail is quiet AND the legend says nothing about evidence", () => {
    const html = renderRail(detail());
    expect(html).not.toContain("sdd-legend-");
    expect(html).not.toContain("sdd-rail-chips");
  });
});

describe("structure law — the generic arm is UNTOUCHED", () => {
  it("no steps key: the view renders nothing at all (zero DOM delta for non-superpowers runs)", () => {
    const d = { ...detail(), steps: undefined } as RunDetail;
    expect(renderRail(d)).toBe("");
  });
});

// ---------------------------------------------------------------- drawer
describe("drawer empty states — absent and empty are DIFFERENT faces", () => {
  it("recognized run, key ABSENT: the honest quiet line, no error styling", () => {
    const html = renderList(detail(), sddEvidenceView({}, phases));
    expect(html).toContain('data-testid="sdd-empty"');
    expect(html).toContain(SDD_EMPTY_TEXT);
    expect(html).toContain("No SDD evidence recorded for this run");
    expect(html).not.toContain('role="alert"');
    expect(html).not.toContain(SDD_EMPTY_LIST_TEXT);
  });
  it("ABSENT-vs-EMPTY CONFLATION knife: [] renders its OWN defensive line, never the quiet one", () => {
    const html = renderList(detail([]), sddEvidenceView({ sdd_evidence: [] }, phases));
    expect(html).toContain('data-testid="sdd-empty-list"');
    expect(html).toContain(SDD_EMPTY_LIST_TEXT);
    expect(html).not.toContain('data-testid="sdd-empty"');
  });
});

describe("drawer evidence list — every tier x attribution combo", () => {
  const full: SddTaskEvidence[] = [
    rec({ task_n: null, status: "file-landed", lines: [line({ event_id: "r0", ts: null, kind: "ledger-identity" })] }),
    rec({ task_n: 1, status: "mechanical",
          script_runs: [run({ event_id: "m1", ts: T(6) })],
          lines: [line({ event_id: "f1", ts: T(5) }),
                  line({ event_id: "f2", ts: T(99), strength: "claim-only", path: null, kind: "ruling" })] }),
    rec({ task_n: 2, status: "not_observed",
          script_runs: [run({ event_id: "m2", green: false, ts: T(15) })],
          lines: [line({ event_id: "c1", ts: T(16), strength: "claim-only", path: null })] }),
  ];
  const html = renderList(detail(full), sddEvidenceView({ sdd_evidence: full }, phases));

  it("run-level strip FIRST, then tasks in wire order (RUN-LEVEL STRIP DROP knife)", () => {
    expect(html).toContain('data-testid="sdd-runlevel-strip"');
    expect(html.indexOf('data-testid="sdd-runlevel-strip"'))
      .toBeLessThan(html.indexOf('data-testid="sdd-task-1"'));
    expect(html.indexOf('data-testid="sdd-task-1"'))
      .toBeLessThan(html.indexOf('data-testid="sdd-task-2"'));
  });
  it("every row is a row: kind label, timestamp face, drill hop — 6 rows total", () => {
    expect((html.match(/data-testid="sdd-row"/g) ?? []).length).toBe(6);
    expect((html.match(/View events ▼/g) ?? []).length).toBe(6); // the existing drill carrier
    expect(html).toContain("task-complete");
    expect(html).toContain("task-done");
    expect(html).toContain("ledger-identity");
  });
  it("script rows name the script ONCE (F5b): kind === text collapses to one chip", () => {
    // two script rows (m1 + m2): ONE name chip per row (was two before the
    // F5(b) fold) — the drill hop below still echoes the value by design
    expect((html.match(
      /class="sp-marker chip font-mono max-w-full" title="task-done"/g,
    ) ?? []).length).toBe(2);
    // a ledger line keeps BOTH kind and text faces (they are different values)
    expect(html).toContain(">task-complete<");
    expect(html).toContain(">Task 1: complete — ledger line<");
  });
  it("tier chips render per row with strength data (chip tier swap dies on the attr)", () => {
    expect(html).toContain('data-sdd-strength="mechanical"');
    expect(html).toContain('data-sdd-strength="file-landed"');
    expect(html).toContain('data-sdd-strength="claim-only"');
    expect(html).toContain('data-sdd-strength="none"'); // the not-green run row
    expect(html).toContain(SDD_NOT_GREEN_TEXT);
  });
  it("4A dual-render: the claim row and the file row of Task 1 BOTH ship, no merge, no winner", () => {
    const task1 = html.slice(html.indexOf('data-testid="sdd-task-1"'),
                             html.indexOf('data-testid="sdd-task-2"'));
    expect((task1.match(/data-testid="sdd-row"/g) ?? []).length).toBe(3);
    expect(task1).toContain('data-sdd-strength="file-landed"');
    expect(task1).toContain('data-sdd-strength="claim-only"');
  });
  it("unattributed rows ride the honest label, never a guessed phase", () => {
    expect(html).toContain(SDD_UNATTRIBUTED_WORD);
    expect(html).toContain("No phase attribution");
  });
  it("attributed rows state their phase word", () => {
    expect(html).toContain("· plan");
    expect(html).toContain("· implement");
  });
  it("the verbatim ledger line is reachable whole (truncate-1 law: title carries FULL text)", () => {
    expect(html).toContain('title="Task 1: complete — ledger line"');
  });
});

// ------------------------------------------------------------ source laws
describe("source laws on the shipped file", () => {
  const src = stripComments(readSrc("./SuperpowersWorkflow.tsx"));
  it("zero href anywhere — the hash-router law (F-T4-R1) survives the evidence UI", () => {
    expect(src).not.toMatch(/href=/);
  });
  it("the window law is NOT re-implemented here — attribution reads sddEvidenceView only", () => {
    expect(src).not.toMatch(/phaseForTs/);
    expect(src).toContain("sddEvidenceView(");
  });
  it("no new <button> control joins the SDD faces (the drill hop is the ONLY control; touch law rides .ev-btn-dense)", () => {
    const start = src.indexOf("function SddEvidenceList");
    const end = src.indexOf("function PhaseDrawer");
    expect(src.slice(start, end)).not.toMatch(/<button|createElement\(\s*Button/);
  });
  it("four-badge independence (F2 pin): the SDD carriers never borrow .sp-glyph / StatusChip faces", () => {
    const glyph = src.slice(src.indexOf("export function TierGlyph"),
                            src.indexOf("function PhaseStatusChip"));
    expect(glyph.length).toBeGreaterThan(0); // anchor guard: slice must be non-empty
    expect(glyph).not.toMatch(/sp-glyph|StatusChip/);
    const list = src.slice(src.indexOf("export function SddEvidenceList"),
                           src.indexOf("function PhaseDrawer"));
    expect(list).not.toMatch(/sp-glyph|StatusChip|<StatusGlyph/);
    const css = stripComments(readSrc("../theme.css"));
    for (const rule of css.match(/\.sdd[^{}]*\{[^}]*\}/g) ?? []) {
      expect(rule).not.toMatch(/sp-glyph/);
    }
    expect(css).toMatch(/\.sdd-tier\s*\{/); // the SDD face exists as its OWN selector
  });
  it("F4: BOTH lanes read ONE attribution carrier — the full rail rows, never the meta-stripped half", () => {
    expect(src).toMatch(/hintRows\(detail\.verification_hints, rows\)/);
    expect(src).toMatch(/sddEvidenceView\(detail, rows\)/);
    expect(src).not.toMatch(/sddEvidenceView\([^)]*workflow/);
  });
  it("F5(c): splitRail is memoized on rows — the sdd useMemo deps are stable references", () => {
    expect(src).toMatch(/const \{ workflow, meta \} = useMemo\(/);
    expect(src).not.toMatch(/const workflow = rows \? splitRail/);
  });
  it("F5(a): the +N overflow copy is NOT a view literal — the model owns it (copy-table law)", () => {
    expect(src).not.toContain("full list in the phase details");
    expect(src).toContain("sddOverflowTitle(chips.overflow)");
  });
});
