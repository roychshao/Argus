// RunsList.test.ts — 12/12 full-cut REWRITE: the explorer's pure faces.
// The old pins on the Methodology column / methodology filter /
// runRow model are CUT with the identification faces (Roy 12/12, zero
// backward compat). What remains pinned: the FIVE-column table
// topology, the server-only Duration law (ruling B), the client search
// over the loaded page, the filter/empty-state machine, and the
// master-detail layout maps.
import { describe, expect, it } from "vitest";
import {
  RUN_TABLE_COLUMNS, RUN_COL_WIDTHS, runsLayout,
  openRunAction, runTableCells, fmtDuration, durationCellText,
  DURATION_CELL_TITLE, visibleRuns, hasActiveNarrowing, NO_RUNS_COPY,
  NO_MATCH_COPY, emptyStateKind, inViewLabel,
} from "./RunsList";
import type { RunSummary } from "../api";

describe("table topology (12/12 full-cut: 6->5 columns, Methodology CUT)", () => {
  it("the column roster is exactly the five fact columns", () => {
    expect(RUN_TABLE_COLUMNS).toEqual(
      ["Run", "Status", "Runtime", "Duration", "Started"]);
  });
  it("one width per column, summing to 100 (fixed-layout law)", () => {
    expect(RUN_COL_WIDTHS).toHaveLength(RUN_TABLE_COLUMNS.length);
    expect(RUN_COL_WIDTHS.reduce((a, b) => a + b, 0)).toBe(100);
  });
  it("no identification column survives in the source (structural law)", async () => {
    const fsSpec = "node:fs";
    const fs = (await import(fsSpec)) as unknown as {
      readFileSync(path: URL, encoding: string): string;
    };
    const raw = fs.readFileSync(new URL("./RunsList.tsx", import.meta.url), "utf8");
    // comments document the cut; the LAW is about shipped code
    const src = raw.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");
    expect(src).not.toMatch(/[Mm]ethodology/);
    expect(src).not.toMatch(/runRow/);
  });
});

describe("runTableCells — the inline fact mapping (runRow model CUT)", () => {
  it("titled row: objective passthrough, runtime split verbatim, stages count", () => {
    const row: RunSummary = {
      run_id: "run-1", title: "  run with a title  ", started: "2026-12-01T04:00:00Z",
      stages_done: 3, stages_total: 4, status: "done",
      runtime: "hermes,zeta",
    };
    const cells = runTableCells(row);
    expect(cells.objective).toBe("  run with a title  ");
    expect(cells.status).toBe("done");
    expect(cells.runtimeIds).toEqual(["hermes", "zeta"]);
    expect(cells.started).toBe("2026-12-01T04:00:00Z");
    expect(cells.progressText).toBe("3/4");
    expect(cells.hasTitle).toBe(true);
  });
  it("untitled + no runtime field: honest fallbacks, no dashes invented", () => {
    const cells = runTableCells({
      run_id: "run-2", title: null, status: "running",
      stages_done: 0, stages_total: 0, started: null,
    });
    expect(cells.objective).toBe("Untitled");
    expect(cells.hasTitle).toBe(false);
    expect(cells.runtimeIds).toBeNull();
    expect(cells.started).toBeNull();
  });
  it("single runtime string -> one-element id list", () => {
    const cells = runTableCells({
      run_id: "r3", title: "t", status: "done", stages_done: 1,
      stages_total: 1, started: null, runtime: "hermes",
    });
    expect(cells.runtimeIds).toEqual(["hermes"]);
  });
});

describe("Duration column (ruling B: server value, honest dash)", () => {
  it("a list row's null duration renders the em-dash — the honest absent face", () => {
    expect(durationCellText(null)).toBe("—");
  });
  it("a server duration_ms renders the FORMATTED span through runTableCells", () => {
    const cells = runTableCells({
      run_id: "r-x", title: "x", started: "2026-12-01T00:00:00Z",
      stages_done: 2, stages_total: 2, status: "done", duration_ms: 210000,
    });
    expect(cells.durationText).toBe("3.5min");
    expect(durationCellText(cells.durationText)).toBe("3.5min");
  });
  it("no duration_ms on the row -> durationText stays null (never derived client-side)", () => {
    const cells = runTableCells({
      run_id: "r-y", title: null, started: "2026-12-01T00:00:00Z",
      stages_done: 0, stages_total: 0, status: "running",
    });
    expect(cells.durationText).toBeNull();
    expect(durationCellText(cells.durationText)).toBe("—");
  });
  it("the pointer wording is 'timing in run view' (brief §7, verbatim)", () => {
    expect(DURATION_CELL_TITLE).toBe("timing in run view");
  });
  it("fmtDuration is the ONE shared formatter (s/min/h faces)", () => {
    expect(fmtDuration(45_000)).toBe("45s");
    expect(fmtDuration(210_000)).toBe("3.5min");
    expect(fmtDuration(95_000)).toBe("1.6min");
    expect(fmtDuration(5_400_000)).toBe("1.5h");
  });
});

describe("search + narrowing pure models", () => {
  const rows: RunSummary[] = [
    { run_id: "a-1", title: "Alpha", status: "done", stages_done: 1, stages_total: 1, started: null },
    { run_id: "b-2", title: null, status: "failed", stages_done: 0, stages_total: 2, started: null },
  ];
  it("empty query is the identity", () => {
    expect(visibleRuns(rows, "")).toEqual(rows);
    expect(visibleRuns(rows, "   ")).toEqual(rows);
  });
  it("search matches title OR run_id, case-insensitive, over the LOADED page", () => {
    expect(visibleRuns(rows, "alpha").map((r) => r.run_id)).toEqual(["a-1"]);
    expect(visibleRuns(rows, "B-").map((r) => r.run_id)).toEqual(["b-2"]);
    expect(visibleRuns(rows, "zzz")).toEqual([]);
  });
  it("narrowing = runtime OR status OR search (methodology filter CUT)", () => {
    expect(hasActiveNarrowing({ runtime: "", status: "" }, "")).toBe(false);
    expect(hasActiveNarrowing({ runtime: "hermes", status: "" }, "")).toBe(true);
    expect(hasActiveNarrowing({ runtime: "", status: "done" }, "")).toBe(true);
    expect(hasActiveNarrowing({ runtime: "", status: "" }, "q")).toBe(true);
  });
  it("v0.0.13 Task 3: project joins the narrowing set (OPTIONAL key)", () => {
    expect(hasActiveNarrowing({ runtime: "", status: "", project: "argus" }, "")).toBe(true);
    expect(hasActiveNarrowing({ runtime: "", status: "", project: "" }, "")).toBe(false);
  });
});

describe("empty-state machine", () => {
  it("faces: skeleton -> no-runs/no-match -> rows; error wins", () => {
    expect(emptyStateKind({ error: true, loading: false, serverCount: 3, viewCount: 3, narrowing: false })).toBe("error");
    expect(emptyStateKind({ error: false, loading: true, serverCount: 0, viewCount: 0, narrowing: false })).toBe("skeleton");
    expect(emptyStateKind({ error: false, loading: false, serverCount: 0, viewCount: 0, narrowing: false })).toBe("no-runs");
    expect(emptyStateKind({ error: false, loading: false, serverCount: 0, viewCount: 0, narrowing: true })).toBe("no-match");
    expect(emptyStateKind({ error: false, loading: false, serverCount: 2, viewCount: 0, narrowing: false })).toBe("no-match");
    expect(emptyStateKind({ error: false, loading: false, serverCount: 2, viewCount: 2, narrowing: false })).toBe("rows");
  });
  it("copy constants stay verbatim", () => {
    expect(NO_RUNS_COPY).toContain("No runs yet");
    expect(NO_MATCH_COPY).toBe("No runs match the current filters");
  });
});

describe("run detail is a standalone page (v0.0.12 Q2: master-detail CUT)", () => {
  it("layout is always list-full (no inline detail panel at any width)", () => {
    expect(runsLayout(768)).toBe("list-full");
    expect(runsLayout(1279)).toBe("list-full");
    expect(runsLayout(1280)).toBe("list-full");
    expect(runsLayout(1920)).toBe("list-full");
  });
  it("row activation always navigates the deep link (encodeURIComponent kept)", () => {
    expect(openRunAction(false, "r 1")).toEqual({ kind: "navigate", hash: "#/run/r%201" });
    expect(openRunAction(true, "r-2")).toEqual({ kind: "navigate", hash: "#/run/r-2" });
  });
  it("in-view label counts the LOADED view, never the server total", () => {
    expect(inViewLabel(7)).toBe("7 in view");
  });
});
