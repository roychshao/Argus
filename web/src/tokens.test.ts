// tokens.test.ts — v0.0.3.2 T2 design-token contract tests.
// Pure WCAG math + assertions on the SOLE table parsed FROM tokens.css
// (values are never restated from memory: the shipped file is the source).
//
// Why this file and tokens.css are exempt from the hex-zero guard:
//  * tokens.css is the single source (Global Constraints), by definition;
//  * this test embeds the spec-§3 reference table + WHITE as math constants
//    to check the shipped file against — they never reach a stylesheet.
// Loading uses node fs (vitest runs in node; no @types/node dependency is
// introduced — the specifier is non-literal so tsc leaves it dynamic, and
// vite's ?raw must not be used: vitest stubs CSS to an empty string).
import { describe, expect, it } from "vitest";

interface FsLike {
  readFileSync(path: URL, encoding: string): string;
  readdirSync(dir: URL): string[];
  statSync(p: URL): { isDirectory(): boolean };
}
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as FsLike;
const SRC_DIR = new URL(".", import.meta.url);

function readSrc(rel: string): string {
  return fs.readFileSync(new URL(rel, SRC_DIR), "utf8");
}

// ---------------------------------------------------------------- token parse
const tokensCss = readSrc("tokens.css");
const themeCss = readSrc("theme.css");

/** --color-<name>: #rrggbb declarations in tokens.css (the SOLE source). */
function parseHexTokens(css: string): Map<string, string> {
  const map = new Map<string, string>();
  for (const m of css.matchAll(/--color-([a-z0-9-]+):\s*(#[0-9a-f]{6})\s*;/g)) {
    map.set(m[1], m[2]);
  }
  return map;
}

/** --color-<name>-rgb: "R G B" triplet declarations. */
function parseTriplets(css: string): Map<string, string> {
  const map = new Map<string, string>();
  for (const m of css.matchAll(/--color-([a-z0-9-]+)-rgb:\s*(\d+ \d+ \d+)\s*;/g)) {
    map.set(m[1], m[2]);
  }
  return map;
}

/** --color-<old>: var(--color-<new>) transitional aliases in theme.css. */
function parseAliases(css: string): Map<string, string> {
  const map = new Map<string, string>();
  for (const m of css.matchAll(/--color-([a-z0-9-]+):\s*var\(--color-([a-z0-9-]+)\)\s*;/g)) {
    map.set(m[1], m[2]);
  }
  return map;
}

const HEX = parseHexTokens(tokensCss);
const RGB = parseTriplets(tokensCss);

// ---------------------------------------------------------------- WCAG math
function channelLinear(byte: number): number {
  const c = byte / 255;
  return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

function relativeLuminance(hex: string): number {
  const h = hex.replace("#", "");
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return (
    0.2126 * channelLinear(r) + 0.7152 * channelLinear(g) + 0.0722 * channelLinear(b)
  );
}

export function contrastRatio(hexA: string, hexB: string): number {
  const la = relativeLuminance(hexA);
  const lb = relativeLuminance(hexB);
  const [hi, lo] = la >= lb ? [la, lb] : [lb, la];
  return (hi + 0.05) / (lo + 0.05);
}

const WHITE = "#ffffff";
const TEXT = 4.5; // Global Constraints: text contrast floor

// ------------------------------------------------------ SOLE table (spec §3)
// Reference values from docs/superpowers/specs/2026-12-01-argus-v0032-design.md
// §3 — the pixel-calibrated Warm Gruvbox table (supersedes v0.0.3.1).
const SOLE: Record<string, string> = {
  canvas: "#f9f3ea",
  surface: "#fbf7f0",
  "surface-muted": "#f6efe6",
  border: "#d8ccbc",
  ink: "#282522",
  "ink-soft": "#6f675d",
  sidebar: "#282522",
  "sidebar-surface": "#332f2b",
  "sidebar-text": "#f5f0e8",
  accent: "#a65e36",
  "accent-hover": "#8f4f2e",
  "accent-soft": "#eed8c5",
  success: "#687442",
  "success-soft": "#e5e9d4",
  error: "#b04a35",
  "error-soft": "#f3ded5",
  running: "#d18b32",
  "running-soft": "#f6e6c8",
  info: "#45707a",
  neutral: "#8a8378",
  // carried-over slots (documented in tokens.css header, not spec §3):
  warning: "#a07826",
  "muted-purple": "#7f589a",
};

describe("SOLE palette table (tokens.css == design spec §3)", () => {
  it("ships exactly the token set spec §3 + documented carry-overs", () => {
    expect([...HEX.keys()].sort()).toEqual(Object.keys(SOLE).sort());
  });

  for (const [name, value] of Object.entries(SOLE)) {
    it(`${name} is ${value} (no drift from the calibrated table)`, () => {
      expect(HEX.get(name)).toBe(value);
    });
  }

  it("every hex token ships a consistent -rgb triplet (tailwind alpha maps)", () => {
    for (const name of Object.keys(SOLE)) {
      const hex = HEX.get(name)!;
      const expected = [0, 2, 4]
        .map((i) => parseInt(hex.slice(1 + i, 3 + i), 16))
        .join(" ");
      expect(RGB.get(name), `${name}-rgb must match ${hex}`).toBe(expected);
    }
  });

  it("F2 stays closed: accent needs no fallback — WHITE on accent >= 4.5", () => {
    // spec §3 flagged #a65e36 as borderline; computed it passes, so the
    // pre-approved F2 fallback (#9a5730) is NOT applied. If this test ever
    // goes red because accent was lightened, the F2 value applies to BOTH
    // token and table.
    expect(HEX.get("accent")).toBe("#a65e36");
    expect(contrastRatio(WHITE, HEX.get("accent")!)).toBeGreaterThanOrEqual(TEXT);
    expect(contrastRatio(HEX.get("surface")!, HEX.get("accent")!)).toBeGreaterThanOrEqual(TEXT); // button text (text-panel alias)
    expect(contrastRatio(WHITE, HEX.get("accent-hover")!)).toBeGreaterThanOrEqual(TEXT);
  });
});

describe("text contrast >= 4.5:1 (Global Constraints)", () => {
  const pairs: Array<[string, string, string]> = [
    ["ink", "canvas", "primary text on the field"],
    ["ink", "surface", "primary text on cards"],
    ["ink", "surface-muted", "primary text on bands/heads"],
    ["ink-soft", "canvas", "secondary text on the field"],
    ["ink-soft", "surface", "secondary text on cards"],
    ["ink", "accent-soft", "selected-row text"],
    ["sidebar-text", "sidebar", "nav text"],
    ["sidebar-text", "sidebar-surface", "nav text on hover band"],
    // soft-bg/its-text pairings: by the dual-coding rule every status tint
    // carries INK text (hue lives in the dot, not the text):
    ["ink", "success-soft", "success chip text"],
    ["ink", "error-soft", "error chip text"],
    ["ink", "running-soft", "running chip text"],
    // hues that pass as TEXT on the fields (success/error/info may carry
    // meaning in text; running may not — see the guard below):
    ["success", "canvas", "success hue as text (dots otherwise)"],
    ["error", "canvas", "error hue as text"],
    ["info", "canvas", "info hue as text"],
  ];
  for (const [fg, bg, why] of pairs) {
    it(`${fg} on ${bg} (${why})`, () => {
      expect(contrastRatio(HEX.get(fg)!, HEX.get(bg)!)).toBeGreaterThanOrEqual(TEXT);
    });
  }

  it("running stays DOT-ONLY: its hue on its own soft fails 4.5 (rule guard)", () => {
    // If this flips >= 4.5 the value changed and docs/design-system.md's
    // "running must never be text" rule needs revisiting — fail loudly.
    expect(contrastRatio(HEX.get("running")!, HEX.get("running-soft")!)).toBeLessThan(TEXT);
  });

  it("non-text marks (dots) keep >= 3:1 on the fields they sit on", () => {
    // WCAG 1.4.11 floor for the aria-hidden-but-meaningful status dots.
    for (const hue of ["success", "error", "neutral", "info", "warning"]) {
      expect(contrastRatio(HEX.get(hue)!, HEX.get("surface")!)).toBeGreaterThanOrEqual(3);
    }
  });
});

describe("hex discipline: tokens.css is the only color source", () => {
  function walk(dir: URL): URL[] {
    const out: URL[] = [];
    for (const e of fs.readdirSync(dir)) {
      const child = new URL(e, dir);
      if (fs.statSync(child).isDirectory()) out.push(...walk(new URL(e + "/", dir)));
      else if (/\.(ts|tsx|css)$/.test(e)) out.push(child);
    }
    return out;
  }

  it("zero hex literals anywhere in web/src outside tokens.css (and tests)", () => {
    const offenders: string[] = [];
    let scanned = 0;
    for (const file of walk(SRC_DIR)) {
      const name = file.pathname.replace(SRC_DIR.pathname, "");
      if (name === "tokens.css" || name.endsWith(".test.ts")) continue;
      scanned++;
      const code = fs
        .readFileSync(file, "utf8")
        .replace(/\/\*[\s\S]*?\*\//g, "") // block comments
        .replace(/(^|[^:])\/\/[^\n]*/g, "$1"); // line comments (keep "http://" intact)
      const hits = code.match(/#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b/g);
      if (hits) offenders.push(`${name}: ${hits.join(", ")}`);
    }
    expect(scanned, "guard must actually scan the source files").toBeGreaterThan(15);
    expect(offenders, `hard-coded colors bypass the SOLE table -> ${offenders.join(" | ")}`).toEqual([]);
  });

  it("theme.css transitional aliases point at NEW tokens, never at hex", () => {
    const aliases = parseAliases(themeCss);
    // Names tailwind.config.js consumes today; views are mid-chain on these.
    for (const old of [
      "bg", "panel", "panel-alt", "line", "primary", "primary-hover", "orange-accent",
    ]) {
      expect(aliases.has(old), `missing transitional alias --color-${old}`).toBe(true);
      expect(HEX.has(aliases.get(old)!), `--color-${old} must alias onto a real token`).toBe(true);
    }
    // aliases must not redeclare hexes of their own:
    const aliasHexBlock = themeCss.match(/:root\s*\{[^}]*\}/g) ?? [];
    for (const block of aliasHexBlock) {
      expect(block).not.toMatch(/#[0-9a-fA-F]{3,8}/);
    }
  });

  it("prefers-reduced-motion zeroes transitions/animations globally", () => {
    expect(themeCss).toMatch(/@media\s*\(prefers-reduced-motion:\s*reduce\)/);
    expect(themeCss).toMatch(/animation-duration:\s*0\.01ms\s*!important/);
    expect(themeCss).toMatch(/transition-duration:\s*0\.01ms\s*!important/);
  });
});
