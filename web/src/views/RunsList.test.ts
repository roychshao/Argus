// Runs EXPLORER table/topology tests (v0.0.3.2 T4 lineage; RE-PINNED by
// v0.0.8 R3 per the pin-edit protocol — reasons in r3-report.md).
// Design spec §6 rulings (binding, R3):
//   * table columns exactly: Run / Status / Methodology / Runtime /
//     Duration / Started (six — the anchor mock-runs.html row order; the
//     old five-column binding listed the DOM-shape ledger records).
//   * >=1280px viewport: master-detail on the anchor 12-col grid (list
//     span 8 + RunDetail span 4, SAME component — no second
//     implementation); <1280px: route pages unchanged (#/run/:id deep
//     links keep working). Unselected span-4 = guidance panel, never a
//     blank column.
//   * selected row gets the .row-selected utility (accent-soft band +
//     inset rail, NOT a saturated full-row highlight).
//   * Duration (RE-PINNED v0.0.8 R3b — owner ruling B, ledger 12/05): the
//     server's OPTIONAL duration_ms renders via the SHARED
//     runRow.fmtDuration; a row WITHOUT the key (unmeasured run) keeps
//     ruling A's honest em-dash + "timing in run view" pointer. Duration
//     is still NEVER derived client-side from partial fields.
import { describe, expect, it } from "vitest";
import {
  RUN_TABLE_COLUMNS,
  RUN_COL_WIDTHS,
  runsLayout,
  selectedRowClass,
  openRunAction,
  runTableCells,
  durationCellText,
  DURATION_CELL_TITLE,
  visibleRuns,
  hasActiveNarrowing,
  emptyStateKind,
  NO_RUNS_COPY,
  NO_MATCH_COPY,
  detailPaneMode,
  inViewLabel,
} from "./RunsList";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as { readFileSync(path: URL, encoding: string): string };

describe("runsLayout (viewport -> list topology)", () => {
  const cases: Array<[number, "master-detail" | "list-full"]> = [
    [420, "list-full"],
    [767, "list-full"],
    [900, "list-full"],
    [1279, "list-full"],
    [1280, "master-detail"],
    [1440, "master-detail"],
  ];
  for (const [w, want] of cases) {
    it(`${w}px -> ${want}`, () => expect(runsLayout(w)).toBe(want));
  }
});

describe("table columns (R3 brief §7, binding — re-pinned from the v0.0.3.2 five)", () => {
  it("exactly Run/Status/Methodology/Runtime/Duration/Started", () => {
    expect([...RUN_TABLE_COLUMNS]).toEqual([
      "Run", "Status", "Methodology", "Runtime", "Duration", "Started",
    ]);
  });
  it("fixed-layout column widths: one % per column, sum 100", () => {
    expect(RUN_COL_WIDTHS).toHaveLength(RUN_TABLE_COLUMNS.length);
    expect(RUN_COL_WIDTHS.reduce((a, b) => a + b, 0)).toBe(100);
  });
});

describe("selected row state", () => {
  it("master-detail: only the selected run row carries .row-selected", () => {
    expect(selectedRowClass("r-2", "r-2", true)).toBe(" row-selected");
    expect(selectedRowClass("r-2", "r-1", true)).toBe("");
    expect(selectedRowClass(null, "r-1", true)).toBe("");
  });
  it("below master-detail no row is ever 'selected' (rows navigate)", () => {
    expect(selectedRowClass("r-2", "r-2", false)).toBe("");
  });
});

describe("row activation (click/Enter)", () => {
  it("master-detail selects in place", () => {
    expect(openRunAction(true, "a b/c")).toEqual({ kind: "select" });
  });
  it("route mode navigates to the existing deep link (#/run/:id, encoded)", () => {
    expect(openRunAction(false, "a b/c")).toEqual({
      kind: "navigate",
      hash: `#/run/${encodeURIComponent("a b/c")}`,
    });
  });
});

describe("runTableCells (RunSummary -> the five columns)", () => {
  it("amendment row: runtime ids verbatim; started raw ISO passthrough", () => {
    const cells = runTableCells({
      run_id: "run-1",
      title: "  带 title 的 run  ",
      methodology: "superpowers",
      status: "done",
      stages_done: 3,
      stages_total: 4,
      started: "2026-12-01T04:00:00Z",
      dev_activity: true,
      runtime: "hermes,zeta",
    } as never);
    expect(cells.objective).toBe("  带 title 的 run  "); // model passthrough (trim is display's)
    expect(cells.objective.trim()).toBe("带 title 的 run");
    expect(cells.methodology).toBe("superpowers");
    expect(cells.status).toBe("done");
    expect(cells.runtimeIds).toEqual(["hermes", "zeta"]);
    expect(cells.started).toBe("2026-12-01T04:00:00Z");
    expect(cells.progressText).toBe("3/4");
    expect(cells.hasTitle).toBe(true);
  });
  it("untitled + no runtime field: honest fallbacks, no dashes invented", () => {
    const cells = runTableCells({
      run_id: "run-2",
      methodology: "",
      status: "running",
      stages_done: 0,
      stages_total: 0,
      started: null,
    } as never);
    expect(cells.objective).toBe("Untitled run");
    expect(cells.hasTitle).toBe(false);
    expect(cells.methodology).toBe("unrecognized");
    expect(cells.runtimeIds).toBeNull();
    expect(cells.started).toBeNull();
  });
});

// ---------------- Duration column (R3b: server value + honest absence) ----
describe("Duration column (v0.0.8 R3b — RE-PINNED: owner ruling B, ledger 12/05)", () => {
  // Reason for the re-pin: ruling A froze the API and made the em-dash the
  // ONLY face; B adds the OPTIONAL server duration_ms. The em-dash +
  // pointer stay the honest ABSENT face; measured runs render the server
  // number through the SHARED runRow.fmtDuration (display ruling 12/05 —
  // never raw ms digits).
  it("a list row's null duration renders the em-dash — the honest absent face", () => {
    expect(durationCellText(null)).toBe("—");
  });
  it("a server duration_ms renders the FORMATTED span through runTableCells", () => {
    const cells = runTableCells({
      run_id: "r-x", title: "x", started: "2026-12-01T00:00:00Z",
      methodology: "superpowers", stages_done: 2, stages_total: 2,
      status: "done", duration_ms: 210000,
    });
    expect(cells.durationText).toBe("3m 30s");
    expect(durationCellText(cells.durationText)).toBe("3m 30s");
  });
  it("no duration_ms on the row -> durationText stays null (never derived client-side)", () => {
    const cells = runTableCells({
      run_id: "r-y", title: null, started: "2026-12-01T00:00:00Z",
      methodology: "unrecognized", stages_done: 0, stages_total: 0,
      status: "running",
    });
    expect(cells.durationText).toBeNull();
    expect(durationCellText(cells.durationText)).toBe("—");
  });
  it("the pointer wording is 'timing in run view' (brief §7, verbatim)", () => {
    expect(DURATION_CELL_TITLE).toBe("timing in run view");
  });
});

describe("visibleRuns — client-side search over the loaded page", () => {
  const rows = [
    { run_id: "demo-42-r01", title: "重构导入管线" },
    { run_id: "DEMO-42-R02", title: "Fix flaky concurrency test" },
    { run_id: "demo-42-r03", title: null },
  ] as never;
  it("empty/whitespace query is the identity (never filters out)", () => {
    expect(visibleRuns(rows, "")).toHaveLength(3);
    expect(visibleRuns(rows, "   ")).toHaveLength(3);
  });
  it("matches title OR run_id, case-insensitive", () => {
    expect(visibleRuns(rows, "concurrency").map((r) => r.run_id)).toEqual(["DEMO-42-R02"]); // id case preserved in output, matched case-insensitively
    expect(visibleRuns(rows, "DEMO-42-R0").length).toBe(3); // ids lowercased
  });
  it("null title never throws — the id still answers", () => {
    expect(visibleRuns(rows, "r03").map((r) => r.run_id)).toEqual(["demo-42-r03"]);
  });
});

describe("hasActiveNarrowing + empty-state kind (brief §5, honest copy)", () => {
  const f0 = { runtime: "", methodology: "", status: "" };
  it("no filters, no query: nothing is narrowing", () => {
    expect(hasActiveNarrowing(f0, "")).toBe(false);
    expect(hasActiveNarrowing(f0, "  ")).toBe(false);
  });
  it("any server filter OR a non-blank query narrows", () => {
    expect(hasActiveNarrowing({ ...f0, status: "failed" }, "")).toBe(true);
    expect(hasActiveNarrowing(f0, "fix")).toBe(true);
  });
  it("zero rows without narrowing -> the existing 'no runs' copy", () => {
    expect(emptyStateKind({ error: false, loading: false, serverCount: 0, viewCount: 0, narrowing: false }))
      .toBe("no-runs");
  });
  it("filters exclude all -> 'No runs match the current filters' (verbatim)", () => {
    expect(emptyStateKind({ error: false, loading: false, serverCount: 0, viewCount: 0, narrowing: true }))
      .toBe("no-match");
    expect(emptyStateKind({ error: false, loading: false, serverCount: 5, viewCount: 0, narrowing: true }))
      .toBe("no-match");
    expect(NO_MATCH_COPY).toBe("No runs match the current filters");
  });
  it("the empty datasource keeps NO_RUNS_COPY verbatim (no new copy war)", () => {
    expect(NO_RUNS_COPY).toContain("No runs yet");
  });
  it("V4b: an EMPTY REGISTRY is its own stated face — never the no-runs claim", () => {
    // source pin (no-jsdom discipline): the no-runs branch switches on
    // datasources.length, so a deleted-last-datasource store says "no
    // datasource", not "this datasource has no execution records".
    const fsMod = "node:fs";
    return import(fsMod).then((fs) => {
      const txt = (fs as unknown as { readFileSync(p: URL, e: string): string })
        .readFileSync(new URL("./RunsList.tsx", import.meta.url), "utf8");
      expect(txt).toMatch(/datasources\.length === 0 \? NO_DATASOURCE_TEXT : NO_RUNS_COPY/);
    });
  });
  it("error beats skeleton beats rows", () => {
    expect(emptyStateKind({ error: true, loading: true, serverCount: 0, viewCount: 0, narrowing: false })).toBe("error");
    expect(emptyStateKind({ error: false, loading: true, serverCount: 0, viewCount: 0, narrowing: false })).toBe("skeleton");
    expect(emptyStateKind({ error: false, loading: false, serverCount: 3, viewCount: 3, narrowing: false })).toBe("rows");
  });
});

describe("detailPaneMode + inViewLabel (right pane honesty, brief §3)", () => {
  it("unselected shows the guidance panel — the column is NEVER blank", () => {
    expect(detailPaneMode(null)).toBe("guidance");
    expect(detailPaneMode("r-1")).toBe("detail");
  });
  it("the counter states the VIEWED rows, after the search", () => {
    expect(inViewLabel(11)).toBe("11 in view");
    expect(inViewLabel(0)).toBe("0 in view");
  });
});

describe("explorer wiring (source greps — DOM-free pinning)", () => {
  const src = fs.readFileSync(new URL("./RunsList.tsx", import.meta.url), "utf8");
  it("the zones moved out: no StatsCards import (Dashboard route owns them)", () => {
    expect(src).not.toMatch(/import\s+\w+\s+from\s+"\.\/StatsCards"/);
    expect(src).not.toMatch(/<StatsCards/);
  });
  it("the master-detail pair is the anchor grid (span 8 + span 4, 12-col)", () => {
    expect(src).toMatch(/className="ds-grid items-start"/);
    expect(src).toMatch(/col-span-8 min-w-0/);
    expect(src).toMatch(/className="card card-raised detail-panel col-span-4/);
  });
  it("the dev-activity chip sits on its OWN flex-col line above Stages (V3 collision law)", () => {
    const cell = src.match(/<td data-label="Status">[\s\S]*?<\/td>/);
    expect(cell, "Status cell missing").toBeTruthy();
    expect(cell![0]).toMatch(/flex flex-col/);
    const chip = cell![0].match(/<NoDevActivityChip[^>]*\/>/);
    const stages = cell![0].match(/Stages \{m\.progressText\}/);
    expect(chip && stages && chip.index! < stages.index!, "chip must not share/precede into the Stages line").toBe(true);
    // the chip is a direct child of the column — never inside the Stages span
    expect(cell![0].indexOf("flex flex-col") < chip!.index!).toBe(true);
  });
  it("the Duration cell keeps the honest title pointer for the ABSENT face only (R3b re-pin: ruling B renders measured values — the pointer must not claim 'go to the detail' when the number is already here)", () => {
    expect(src).toMatch(/<td data-label="Duration" title=\{m\.durationText \? undefined : DURATION_CELL_TITLE\}/);
    // the measured face renders monospace + tabular-nums (ds-scale numerals)
    expect(src).toMatch(/className="font-mono tabular-nums text-ink-soft"/);
  });
  it("keyboard Enter-to-open retained on the row (focusable tr + Enter)", () => {
    expect(src).toMatch(/tabIndex=\{0\}/);
    expect(src).toMatch(/if \(e\.key === "Enter"\) \{ e\.preventDefault\(\); onOpen\(m\.runId\); \}/);
  });
});
