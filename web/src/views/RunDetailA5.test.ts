// v0.0.11 A5 — RunDetail mount legs + the DARK-PIXEL identity + the
// Legacy fold (plan §1-A5: 鍵存在才渲染, dark 態＝現狀畫面零像素變動;
// SUPERPOWERSWORKFLOW DEMOTE per BASE B.9 — 摺疊 not 刪除, Q-P2).
// The snapshot pattern follows the v0.0.8-V4b / v0.0.10-M5 discipline:
// renderToStaticMarkup first-paint bytes + source-structure pins (the
// suite runs in the node environment — no jsdom, no event loop).
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import SkillPlane from "../components/SkillPlane";
import DeviationBlock from "../components/DeviationBlock";
import SuperpowersWorkflow from "./SuperpowersWorkflow";
import type { DeviationEntry, RunDetail as RunDetailData,
              SkillContractEntry } from "../api";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const rd = stripComments(readSrc("./RunDetail.tsx"));
const sp = stripComments(readSrc("./SuperpowersWorkflow.tsx"));

const detail = (extra: Partial<RunDetailData> = {}): RunDetailData => ({
  run_id: "run-a5", title: "A5", started: null, methodology: "superpowers",
  stages: [], ...extra,
} as unknown as RunDetailData);

// ------------------------------------------------------- DARK-PIXEL legs
describe("A5 DARK-PIXEL — absent keys render zero pixels", () => {
  it("SkillPlane with no skill_contracts key is the empty byte string", () => {
    expect(renderToStaticMarkup(createElement(SkillPlane, { detail: detail() }))).toBe("");
  });
  it("DeviationBlock with no deviations key is the empty byte string", () => {
    expect(renderToStaticMarkup(createElement(DeviationBlock, { detail: detail() }))).toBe("");
  });
  it("DeviationBlock with deviations absent and no PLANE keys either: still zero pixels", () => {
    expect(renderToStaticMarkup(createElement(DeviationBlock, {
      detail: detail({ verifications: [{ id: "v", check: "test", status: "passed",
        self_reported: false, tool: null, command: null, evidence: [],
        links: { step: null, artifacts: [] },
        tdd: { cycle: "none", red: null, green: null, strength: "confirmed" } }] }),
    }))).toBe("");
  });
  it("RunDetail source: each block is mounted EXACTLY once, in its zone", () => {
    expect((rd.match(/<SkillPlane /g) ?? []).length).toBe(1);
    expect((rd.match(/<DeviationBlock /g) ?? []).length).toBe(1);
    // SkillPlane rides zone 3 (Methodology) — after the cockpit rail,
    // before the facet columns; the new blocks never touch zones 1/2/5/6.
    const plane = rd.indexOf("<SkillPlane ");
    expect(plane).toBeGreaterThan(rd.indexOf("<SuperpowersWorkflow"));
    expect(plane).toBeLessThan(rd.indexOf('data-testid="methodology-rail"'));
    // DeviationBlock rides zone 4 BEFORE the rollup table (deviations are
    // the declared-verdict family; the table -> records -> rework intra-
    // zone law of the existing faces is untouched).
    const dev = rd.indexOf("<DeviationBlock ");
    expect(dev).toBeGreaterThan(rd.indexOf('data-testid="verification-zone"'));
    expect(dev).toBeLessThan(rd.indexOf("<VerificationTable"));
    // the M9 no-collapse pin still holds through the A5 diff: one details
    // primitive on the whole page (the zone-2 fact-stream).
    expect((rd.match(/<details/g) ?? []).length).toBe(1);
  });
});

// -------------------------------------------- Legacy fold (B.9 DEMOTE)
describe("A5 SuperpowersWorkflow — the Legacy disclosure fold", () => {
  const ds = { id: "d", endpoint: "http://x/api/v1", kind: "local" } as unknown as
    import("../api").DataSourceEntry;
  const railDetail = {
    run_id: "run-1", title: "T", started: "2026-12-01T00:00:00+00:00",
    methodology: "superpowers", recognition: "recognized",
    stages: [],
    steps: {
      phases: [
        { phase: "bootstrap", status: "done", span: null, instances: [] },
        { phase: "plan", status: "done",
          span: { start: "2026-12-01T00:01:00+00:00", end: "2026-12-01T00:02:00+00:00" },
          instances: [{ marker: "superpowers:brainstorming", skill: "brainstorming",
            event_id: "e1", seq: 3, ts: "2026-12-01T00:01:30+00:00", worker_id: "run-1", ordinal: 1 }] },
        { phase: "implement", status: "running",
          span: { start: "2026-12-01T00:03:00+00:00", end: null },
          instances: [{ marker: "superpowers:executing-plans", skill: "executing-plans",
            event_id: "e2", seq: 9, ts: null, worker_id: "w-a", ordinal: 2 }] },
        { phase: "review", status: "unobserved", span: null, instances: [] },
      ],
      order_notes: [],
    },
  } as unknown as RunDetailData;
  const render = () => renderToStaticMarkup(
    createElement(SuperpowersWorkflow, { ds, detail: railDetail, evidenceTotal: 2 }));

  // FOLD re-pin (owner ruling 2026-12-09:「Legacy 抽屜維持預設收起」) —
  // A5 shipped the disclosure EXPANDED with a stated one-line re-pin if
  // ruled; the ruling arrived. The three legs below are re-keyed V3-honest:
  // DOM MEMBERSHIP + COLLAPSED STATE + EXPAND-REVEALS, never innerText
  // visibility claims on what is now hidden-by-default.
  it("first paint COLLAPSED by owner ruling: every rail node is in the DOM, hidden — never absent", () => {
    // Owner ruling 12/09 (collapse) re-key: collapsed STATE pins the
    // toggle's aria-expanded="false" + the fold caret; DOM membership pins
    // the full rail body as DOCUMENT bytes (hidden ≠ absent — the
    // disclosure-never-hides-facts law in its hidden-mount form).
    const html = render();
    expect(html).toContain('aria-expanded="false"');
    expect(html).toContain(">▸</span>"); // folded caret on the toggle face
    expect(html).toContain('data-testid="sp-legacy-toggle"');
    expect(html).toContain("Legacy methodology rail");
    expect(html).toContain('<div class="sp-hero" hidden="">'); // body mounted, hidden
    expect(html).toContain("sp-node");                          // DOM membership
    expect(html).toContain('data-phase="plan"');                // rail facts in the document
  });
  it("DARK-PIXEL + expand-reveals: removing the toggle button AND the fold's two hidden attrs byte-restores the base-tip snapshot", () => {
    // the committed golden captured at base tip f52bfff with this exact
    // fixture (views/goldens/sp-rail-base.html): the fold is the ONE
    // declared DOM addition on the rail. The FOLD re-pin (owner ruling
    // 12/09) adds exactly TWO MORE tokens to that delta — the two
    // `hidden=""` attributes on the body's root sections. Strip toggle +
    // the two fold attrs and the bytes are the base tip again: the rail's
    // DOM content is BYTE-PRESERVED behind the disclosure — unfolding
    // removes `hidden` and nothing else (the expand-reveals proof). The
    // sp-drawer's own pre-existing hidden attribute is NOT touched here.
    const golden = readSrc("./goldens/sp-rail-base.html");
    const html = render();
    const stripped = html
      .replace(/<button type="button" data-testid="sp-legacy-toggle"[\s\S]*?<\/button>/, "")
      .replace('<div class="sp-hero" hidden="">', '<div class="sp-hero">')
      .replace('<div class="mt-3" hidden="">', '<div class="mt-3">');
    expect(stripped).toBe(golden);
  });
  it("keyboard leg: native button, first tab stop of the section, collapsed; Enter expands (real-browser leg in fold_shots.py)", () => {
    // Owner ruling 12/09 re-key: the collapsed body is `hidden` while
    // folded, so its nodes leave the FOCUS ORDER (display:none) while
    // staying in the DOCUMENT — the toggle is therefore the section's
    // first (and, folded, only visible) tab stop; Enter activates the
    // native button click, which flips the single state open.
    const html = render();
    const toggleAt = html.indexOf('data-testid="sp-legacy-toggle"');
    const nodeAt = html.indexOf("sp-node");
    expect(toggleAt).toBeGreaterThan(-1);
    expect(toggleAt, "the toggle must precede the rail nodes in DOM/focus order")
      .toBeLessThan(nodeAt);
    expect(html).toMatch(/<button type="button" data-testid="sp-legacy-toggle"/);
    expect(sp).not.toMatch(/sp-legacy-toggle[^>]*tabIndex/);
    // touch floor + Escape fold ride the house disclosure idiom verbatim
    const fold = sp.slice(sp.indexOf("sp-legacy-toggle"),
                          sp.indexOf('<div className="sp-hero" hidden={!legacyOpen}>'));
    expect(fold).toContain("min-h-[40px]");
    expect(fold).toContain('onKeyDown={(e) => { if (e.key === "Escape") setLegacyOpen(false); }}');
    expect(fold).toContain("aria-expanded={legacyOpen}");
    // Enter == click == the one-state inversion (native button, no key hack)
    expect(fold).toContain("onClick={() => setLegacyOpen((v) => !v)}");
    // FOLD knife idiom (owner ruling 12/09): the body is NEVER behind a
    // conditional branch — hidden-mount only: exactly TWO `hidden` attrs,
    // zero {legacyOpen && …} renders (hidden-by-default OK, absent NOT).
    expect((sp.match(/\{legacyOpen &&/g) ?? []).length).toBe(0);
    expect((sp.match(/hidden=\{!legacyOpen\}/g) ?? []).length).toBe(2);
    // zero JS width branching in the fold
    expect(sp).not.toMatch(/innerWidth|matchMedia/);
  });
});

// --------------------------------------- key-set face-pins vs 附錄 A
// schema-spec §9 drift discipline, mechanical form: the fixture key sets
// the faces consume are pinned AGAINST the spec text itself (the
// authoritative draft; wire application pending the option-(a) deferral).
describe("A5 key-set face-pins (schema-spec 附錄 A, parsed from the spec text)", () => {
  const SPEC = "../../../docs/superpowers/plans/2026-12-08-argus-schema-spec.md";
  const spec = fs.readFileSync(new URL(SPEC, import.meta.url), "utf8");

  /** properties roster of one 附錄 A component block */
  function propsOf(component: string): string[] {
    const at = spec.indexOf(`    ${component}:`);
    expect(at, `附錄 A must define ${component}`).toBeGreaterThan(-1);
    const rest = spec.slice(at);
    const next = rest.slice(1).search(/\n    [A-Z][A-Za-z]+:/);
    const blockText = next === -1 ? rest : rest.slice(0, next + 1);
    return [...blockText.matchAll(/^        ([a-z_][a-z_0-9]*):/gm)].map((m) => m[1]);
  }

  const FROZEN: Record<string, string[]> = {
    SkillContractEntry: ["skill_id", "contract_sha256", "declared_via", "detected_via",
                         "steps_status", "declared_steps", "candidates"],
    DeviationEntry: ["skill_id", "kind", "assertion_row_key", "contract_versions",
                     "sources", "strength", "sub_state", "not_observed_context",
                     "observed_evidence"],
    DeviationSource: ["window", "contract_sha", "evidence"],
    ContractWindow: ["load_ordinal", "seq_lo", "seq_hi"],
    ContractVersionRef: ["sha", "load_ordinal"],
    DeclaredStepRow: ["ordinal", "text", "row_key"],
    CandidateList: ["heading", "line_lo", "line_hi", "item_n", "sha256"],
    EvidenceEventRef: ["event_id", "seq", "raw_ref"],
  };

  for (const [name, keys] of Object.entries(FROZEN)) {
    it(`${name}: the spec draft and the pinned roster agree`, () => {
      expect(propsOf(name).sort()).toEqual([...keys].sort());
    });
  }

  // ---- requiredness face-pins (F-A5-R1 closeout): the key-set roster
  // above does NOT pin optionality — a field the spec lists under
  // `required:` but the TS declares with `?:` passes the key-set legs
  // while contradicting 附錄 A. Parse the spec's required arrays and
  // the TS interfaces' optional markers and assert per-field agreement.
  const apiSrc = fs.readFileSync(new URL("../api.ts", import.meta.url), "utf8");

  /** 附錄 A component -> its `required:` list ([] when the block omits it) */
  function requiredOf(component: string): string[] {
    const at = spec.indexOf(`    ${component}:`);
    expect(at, `附錄 A must define ${component}`).toBeGreaterThan(-1);
    const rest = spec.slice(at);
    const next = rest.slice(1).search(/\n    [A-Z][A-Za-z]+:/);
    const blockText = next === -1 ? rest : rest.slice(0, next + 1);
    const m = blockText.match(/^\s+required: \[([^\]]*)\]/m);
    return m ? m[1].split(",").map((s) => s.trim()).filter(Boolean) : [];
  }

  /** TS interface -> {field -> optional?} */
  function tsFieldsOf(component: string): Record<string, boolean> {
    const at = apiSrc.indexOf(`export interface ${component} {`);
    expect(at, `api.ts must declare ${component}`).toBeGreaterThan(-1);
    const block = apiSrc.slice(at, apiSrc.indexOf("\n}", at));
    const out: Record<string, boolean> = {};
    for (const m of block.matchAll(/^ {2}([a-z_][a-z_0-9]*)(\??):/gm)) {
      out[m[1]] = m[2] === "?";
    }
    return out;
  }

  for (const name of Object.keys(FROZEN)) {
    it(`${name}: requiredness matches 附錄 A (F-A5-R1)`, () => {
      const req = requiredOf(name);
      const ts = tsFieldsOf(name);
      expect(Object.keys(ts).sort()).toEqual([...FROZEN[name]].sort());
      for (const field of req) {
        expect(ts[field],
               `spec-required ${name}.${field} must NOT be optional in api.ts`
        ).toBe(false);
      }
      for (const [field, optional] of Object.entries(ts)) {
        if (!req.includes(field)) {
          expect(optional,
                 `non-required ${name}.${field} must stay optional in api.ts`
          ).toBe(true);
        }
      }
    });
  }

  it("fixtures ship ONLY spec keys (no invented wire fields)", () => {
    const contract = {
      skill_id: "s", contract_sha256: "a".repeat(64), declared_via: "absent",
      detected_via: "event", steps_status: "established",
      declared_steps: [{ ordinal: 1, text: "t", row_key: "k" }],
      candidates: [{ heading: "h", line_lo: 1, line_hi: 2, item_n: 3, sha256: "b".repeat(64) }],
    } as unknown as SkillContractEntry;
    expect(Object.keys(contract).sort()).toEqual(FROZEN.SkillContractEntry.slice().sort());
    const dev = {
      skill_id: "s", kind: "Missing", assertion_row_key: "k",
      contract_versions: [{ sha: "a".repeat(64), load_ordinal: 1 }],
      sources: [{ window: { load_ordinal: 1, seq_lo: 2, seq_hi: null },
                  contract_sha: "a".repeat(64), evidence: [] }],
      strength: "confirmed", sub_state: "not_executed",
      not_observed_context: "CONTEXT", observed_evidence: [],
    } as unknown as DeviationEntry;
    expect(Object.keys(dev).sort()).toEqual(FROZEN.DeviationEntry.slice().sort());
  });
});
