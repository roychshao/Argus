// App shell topology tests (v0.0.3.2 T4 Step 1 — red-first pure functions).
// The shell is decided by a pure breakpoint map so the viewport rules get
// vitest coverage without a DOM (vitest env=node, no jsdom in this repo).
// Binding rules (design spec §4 / task-4 brief):
//   >=1024px  sidebar shell, 240px fixed dark nav column
//   768-1023px sidebar shell still (topnav is the <768 collapse only —
//              the 900px reference row in the breakpoint table)
//   <768px    top single-row nav; collapse control exists (aria-expanded)
import { describe, expect, it } from "vitest";
import { SIDEBAR_WIDTH_PX, shellMode, shellCollapseButton } from "./App";

describe("shellMode (viewport -> layout mode)", () => {
  const cases: Array<[number, "sidebar" | "topnav"]> = [
    [360, "topnav"],
    [420, "topnav"],
    [767, "topnav"],
    [768, "sidebar"],
    [900, "sidebar"],
    [1023, "sidebar"],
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
  });
  it("sidebar mode has no collapse control (nav always visible)", () => {
    expect(shellCollapseButton(1440)).toBe(false);
    expect(shellCollapseButton(900)).toBe(false);
  });
});
