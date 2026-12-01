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
