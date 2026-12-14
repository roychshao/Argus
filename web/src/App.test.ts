// App shell topology tests (v0.0.3.2 T4 Step 1 — red-first pure functions).
// The shell is decided by a pure breakpoint map so the viewport rules get
// vitest coverage without a DOM (vitest env=node, no jsdom in this repo).
// Binding rules (design spec §4 / task-4 brief; T6 CF-T6.1 re-band):
//   >=1024px  sidebar shell, 240px fixed dark nav column
//   768-1023px topnav (T6: the 240px rail left only 496px of content at
//              768px — below the runs table's 640px floor — so the band
//              flips to the collapsed top nav; task-4 review F-1)
//   <768px    top single-row nav; collapse control exists (aria-expanded)
import { describe, expect, it } from "vitest";
import { SIDEBAR_WIDTH_PX, shellMode, shellCollapseButton } from "./App";

describe("shellMode (viewport -> layout mode)", () => {
  const cases: Array<[number, "sidebar" | "topnav"]> = [
    [360, "topnav"],
    [420, "topnav"],
    [767, "topnav"],
    [768, "topnav"],   // CF-T6.1 band flip (task-4 review F-1)
    [900, "topnav"],   // CF-T6.1 band flip
    [1023, "topnav"],  // CF-T6.1 band flip
    [1024, "sidebar"],
    [1280, "sidebar"],
    [1440, "sidebar"],
  ];
  for (const [w, want] of cases) {
    it(`${w}px -> ${want}`, () => expect(shellMode(w)).toBe(want));
  }
});

describe("sidebar geometry", () => {
  it("sidebar column is 240px (spec §4, binding)", () => {
    expect(SIDEBAR_WIDTH_PX).toBe(240);
  });
});

describe("topnav collapse affordance", () => {
  it("topnav mode shows the collapse control (aria-expanded toggle)", () => {
    expect(shellCollapseButton(420)).toBe(true);
    expect(shellCollapseButton(900)).toBe(true); // CF-T6.1 band: 768-1023 topnav
  });
  it("sidebar mode has no collapse control (nav always visible)", () => {
    expect(shellCollapseButton(1440)).toBe(false);
    expect(shellCollapseButton(1024)).toBe(false);
  });
});

// ------------------- v0.0.8 R3 — the route map (IA surgery) ----------------
// Binding: nav = Dashboard | Runs | Datasources. Dashboard (#/) carries
// the four zones at 100% width and NO runs table; the Runs Explorer lives
// at #/runs; the run detail deep link #/run/:id is UNCHANGED (e2e +
// ArtifactLane runRouteLink ride it). Pinned here as pure maps + source
// greps (node env — the live shape is the shots-probe leg of the report).
import { parseRoute } from "./App";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as { readFileSync(path: URL, encoding: string): string };

describe("parseRoute (R3 route split)", () => {
  const cases: Array<[string, string, string | undefined]> = [
    ["", "dashboard", undefined],           // bare root -> Dashboard
    ["#/", "dashboard", undefined],         // root stays the Dashboard
    ["#/runs", "runs", undefined],          // the Explorer is its own route
    ["#/run/r-1", "run", "r-1"],            // deep link scheme UNCHANGED
    ["#/run/r%2F1", "run", "r/1"],          // encoded ids decode
    ["#/datasources", "datasources", undefined],
    ["#/anything-else", "dashboard", undefined], // honest default
  ];
  for (const [hash, view, param] of cases) {
    it(`${hash || "(empty)"} -> ${view}${param ? ` (${param})` : ""}`, () => {
      expect(parseRoute(hash)).toEqual(param === undefined ? { view } : { view, param });
    });
  }
});

describe("route ownership (source greps — the Dashboard must not host runs)", () => {
  const dash = fs.readFileSync(new URL("./views/Dashboard.tsx", import.meta.url), "utf8");
  const app = fs.readFileSync(new URL("./App.tsx", import.meta.url), "utf8");
  it("App renders Dashboard under the dashboard route ONLY", () => {
    expect(app).toMatch(/route\.view === "dashboard" && <Dashboard[^>]*datasourceEndpoint=/);
    expect(app).toMatch(/route\.view === "runs" && <RunsList[^>]*datasourceEndpoint=/);
  });
  it("the Dashboard view ships no runs table and no list fetch", () => {
    expect(dash).not.toMatch(/runs-table/);
    expect(dash).not.toMatch(/<table/);
    expect(dash).not.toMatch(/listRuns/);
    expect(dash).not.toMatch(/RunDetail/);
  });
  it("the Dashboard renders the zones at full width via StatsCards (no master-detail wrapper)", () => {
    expect(dash).toMatch(/import StatsCards from "\.\/StatsCards"/);
    // V4b state audit: the SAME single StatsCards render site, widened by
    // the loading + retry wiring (the no-wrapper / full-width laws below
    // are untouched). Pin renewal, not a law change.
    expect(dash).toMatch(/<StatsCards data=\{stats\} error=\{error\} loading=\{loading\} onRetry=\{\(\) => void load\(\)\} \/>/);
    expect(dash).not.toMatch(/w-\[60%\]|w-\[40%\]|col-span-8/);
  });
  it("nav is exactly Dashboard | Runs | Datasources | Workflow Demo | Themes (anchor L14)", () => {
    const labels = [...app.matchAll(/<NavLink href="([^"]+)"[^>]*>(\w+|Workflow Demo)<\/NavLink>/g)]
      .map((m) => [m[1], m[2]]);
    expect(labels).toEqual([
      ["#/", "Dashboard"], 
      ["#/runs", "Runs"], 
      ["#/datasources", "Datasources"],
      ["#/workflow-demo", "Workflow Demo"],
      ["#/themes", "Themes"]
    ]);
  });
});

it("R3 390 fix: the block-collapse band zeroes the hidden head cells", () => {
  const css = fs.readFileSync(new URL("./theme.css", import.meta.url), "utf8");
  // There are two `max-width: 767px` bands (the original collapse rule +
  // the R3 append) — pin the head-cell rule wherever its band lives.
  expect(css).toMatch(
    /@media \(max-width: 767px\)[\s\S]*?\.runs-table thead th\s*{[^}]*display:\s*block/,
  );
});
