// touchLaw.test.ts — v0.0.8 V3 (review §3): the >=40px touch floor is a
// LAW, carried by the --touch-min token, not per-case magic numbers.
// These are source-structure pins: each asserts the shipped CSS/JSX
// carries the law at its control class. Shrinking any min-height back to
// a raw px (or dropping the token reference) kills exactly one pin here.
// Values are parsed FROM the shipped files — the 40px number is stated
// ONCE (tokens.css), never restated per control.
import { describe, expect, it } from "vitest";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const SRC_DIR = new URL(".", import.meta.url);
const readSrc = (rel: string): string =>
  fs.readFileSync(new URL(rel, SRC_DIR), "utf8");

const tokensCss = readSrc("tokens.css");
const themeCss = readSrc("theme.css");

/** The token floor the law rides (parsed, not restated). */
const touchMin = tokensCss.match(/--touch-min:\s*([^;]+);/)?.[1]?.trim();

/** One top-level rule block body for a selector (flat blocks only). */
function block(sel: string): string {
  const re = new RegExp(
    sel.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\s*\\{([^}]*)\\}",
  );
  const m = themeCss.match(re);
  expect(m, `theme.css must carry a "${sel}" block`).not.toBeNull();
  return m![1];
}

describe("V3 touch law — token is the single number", () => {
  it("--touch-min exists and equals 40px (the law value, stated once)", () => {
    expect(touchMin, "tokens.css must declare --touch-min").toBe("40px");
  });
  it("no sub-40 min-height magic survives in theme.css", () => {
    // the swept offenders must never come back as raw px floors
    for (const px of ["min-height: 30px", "min-height: 36px", "min-height: 35px"]) {
      expect(themeCss, `theme.css still carries "${px}"`).not.toContain(px);
    }
  });
});

describe("V3 touch law — per-control carriers", () => {
  it(".sidebar-item (brand link + nav, M-B3 #1) rides the token", () => {
    expect(block(".sidebar-item")).toMatch(/min-height:\s*var\(--touch-min\)/);
  });
  it("button.chip (Runs filter-chip dropdowns) rides the token", () => {
    expect(block("button.chip")).toMatch(/min-height:\s*var\(--touch-min\)/);
  });
  it(".field (the shared input/select primitive) rides the token", () => {
    expect(block(".field")).toMatch(/min-height:\s*var\(--touch-min\)/);
  });
  it(".ev-btn-dense (raw-event rows) rides the token", () => {
    expect(block(".ev-btn-dense")).toMatch(/min-height:\s*var\(--touch-min\)/);
  });
  it("the V2 interim .rd-filters .field shrink is retired (no override)", () => {
    expect(themeCss).not.toMatch(/\.rd-filters\s+\.field\s*\{[^}]*min-height/);
  });
});

describe("V3 touch law — timeline hit-area (geometry preserved)", () => {
  it(".wt-seg hit column is --touch-min tall (transparent ::after)", () => {
    expect(block(".wt-seg::after")).toMatch(/height:\s*var\(--touch-min\)/);
  });
  it(".wt-track keeps the painted bar at --bar-track (hit area is invisible)", () => {
    const b = block(".wt-track");
    expect(b).toMatch(/height:\s*var\(--bar-track\)/);
    // V3 ruling: the track must not CLIP — a clipping ancestor (hidden or
    // clip) cuts the segments' hit columns; Chromium additionally zeroes
    // overflow-clip-margin next to border-radius.
    expect(b).not.toMatch(/overflow:\s*(hidden|clip)/);
    // the DATA law: nothing may make the bar itself 40px tall
    expect(b).not.toMatch(/height:\s*var\(--touch-min\)/);
  });
});

describe("V3 touch law — JSX carriers", () => {
  it("SyntheticBanner disclosure carries the 40px floor class", () => {
    const src = readSrc("views/StatsCards.tsx");
    const banner = src.slice(src.indexOf("function SyntheticBanner"));
    expect(banner.slice(0, banner.indexOf("</button>"))).toContain("min-h-[40px]");
  });
  it("the fact-stream row toggle carries the floor (12/12 full-cut: VerificationPanel left with the cut)", () => {
    // the old pin rode <summary> faces + VerificationPanel; the shipped
    // fact-stream toggle is the EventRow head button — same 40px floor.
    expect(readSrc("views/RunDetail.tsx")).toMatch(
      /rd-event-head min-h-\[40px\]/);
  });
});

describe("v0.0.9 H2 touch law — task hierarchy carriers", () => {
  it(".th-btn (tree row + subtree toggle buttons) rides the token floor", () => {
    expect(block(".th-btn")).toMatch(/min-height:\s*var\(--touch-min\)/);
  });
  it("the TaskHierarchy buttons ride the shared .btn primitive face", () => {
    // M4 re-pin (owner ruling 2026-12-07): the Tree|List mode buttons are
    // GONE with the toggle affordance — the roster here is the subtree
    // toggle + row buttons only. No bespoke smaller floor in the
    // TaskHierarchy source: the buttons are Button primitives (.btn), the
    // 40px law lives in theme.css once.
    expect(readSrc("views/TaskHierarchy.tsx")).not.toMatch(/min-h-\[\d+px\]/);
  });
});

describe("v0.0.10 M5 touch law — the Raw Events fold toggle", () => {
  it(".rd-fold-btn (the fold toggle) rides the token floor", () => {
    expect(block(".rd-fold-btn")).toMatch(/min-height:\s*var\(--touch-min\)/);
  });
  it("the fold button JSX carries NO bespoke size override — the floor stays in CSS once", () => {
    const rd = readSrc("views/RunDetail.tsx");
    const btnAt = rd.indexOf('className="rd-fold-btn"');
    expect(btnAt).toBeGreaterThan(-1);
    const btn = rd.slice(btnAt, rd.indexOf("</button>", btnAt));
    expect(btn).not.toMatch(/min-h-\[|h-\[|style=\{\{/);
  });
});

describe("v0.0.10 M9 touch law — the fold toggle floor (re-pinned 12/12 full-cut)", () => {
  it("the EventRow fold toggle carries the 40px floor class", () => {
    // RelationsBlock/CompletenessBlock left with the identification cut;
    // the surviving fold face is the event-row toggle — same law, same
    // token floor, re-pinned at its new home.
    const src = readSrc("views/RunDetail.tsx");
    const fn = src.match(/function EventRow[\s\S]*?\n}/);
    expect(fn, "EventRow must ship").toBeTruthy();
    expect(fn![0].slice(0, fn![0].indexOf("</button>"))).toContain("min-h-[40px]");
  });
});
