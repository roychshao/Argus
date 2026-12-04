// Runs list table/topology tests (v0.0.3.2 T4 Step 2 — red-first pure parts).
// Design spec §4 rulings (binding):
//   * table columns exactly: Run / Methodology / Status / Runtime / Started
//   * >=1280px viewport: master-detail (list 60% + RunDetail component 40%,
//     SAME component — no second implementation); <1280px: route pages
//     unchanged (#/run/:id deep links keep working).
//   * selected row gets the .row-selected utility (accent-soft band, NOT a
//     saturated full-row highlight).
import { describe, expect, it } from "vitest";
import {
  RUN_TABLE_COLUMNS,
  RUN_COL_WIDTHS,
  runsLayout,
  selectedRowClass,
  openRunAction,
  runTableCells,
} from "./RunsList";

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

describe("table columns (brief Step 2, binding)", () => {
  it("exactly Run/Methodology/Status/Runtime/Started", () => {
    expect([...RUN_TABLE_COLUMNS]).toEqual([
      "Run", "Methodology", "Status", "Runtime", "Started",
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
