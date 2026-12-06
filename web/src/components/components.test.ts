// components.test.ts — v0.0.8 R1 pins for the shared primitives + the
// anchor-derived scale. vitest runs in node (no jsdom, no new deps — the
// repo pattern: model-level pins via react-dom/server static markup and
// CSS parsed FROM the shipped files, never restated from memory).
//
// Mutation-proof contract (brief item 3): StatusChip NEVER renders color
// without text — the extracted text content of every chip MUST equal its
// label. Delete the text branch in StatusChip.tsx and these go red.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Section } from "./Section";
import { StatusChip, type ChipTone } from "./StatusChip";
import { Tooltip } from "./Tooltip";

interface FsLike {
  readFileSync(path: URL, encoding: string): string;
}
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as FsLike;
const themeCss = fs.readFileSync(new URL("../theme.css", import.meta.url), "utf8");
const tokensCss = fs.readFileSync(new URL("../tokens.css", import.meta.url), "utf8");

const render = (el: Parameters<typeof renderToStaticMarkup>[0]) =>
  renderToStaticMarkup(el);
/** Everything the browser would SHOW as text (attributes stripped). */
const textOf = (html: string) =>
  html
    .replace(/<[^>]*>/g, "")
    .replace(/&amp;/g, "&")
    .trim();

const TONES: ChipTone[] = ["success", "error", "running", "info", "neutral", "warning"];

describe("Section — caps label + hairline rule (anchor L23-L24)", () => {
  it("renders the label text inside a .ds-sect heading", () => {
    const html = render(createElement(Section, { label: "Execution events" }));
    expect(html).toContain('class="ds-sect"');
    expect(textOf(html)).toBe("Execution events");
  });
  it("the hairline is the .ds-sect::after flex-fill rule in theme.css", () => {
    const rule = themeCss.match(/\.ds-sect::after\s*\{[^}]*\}/s);
    expect(rule, ".ds-sect::after must exist").not.toBeNull();
    expect(rule![0]).toMatch(/content:\s*""/);
    expect(rule![0]).toMatch(/flex:\s*1/);
    expect(rule![0]).toMatch(/var\(--color-border\)/);
  });
  it("keeps children in the section", () => {
    const html = render(
      createElement(Section, { label: "Artifacts" }, createElement("p", null, "body")),
    );
    expect(html).toContain("<p>body</p>");
  });
});

describe("StatusChip — dual-coding is structural, not a convention", () => {
  for (const tone of TONES) {
    it(`${tone}: color ships WITH text, never alone`, () => {
      const html = render(
        createElement(StatusChip, { tone, label: `word:${tone}` }),
      );
      // the hue side: a tone-carrying dot element exists...
      expect(html).toMatch(new RegExp(`class="ds-dot ds-dot-${tone}"`));
      // ...and the word side: the ENTIRE rendered text equals the label.
      // Remove the text branch -> textOf === "" -> this pin goes red.
      expect(textOf(html)).toBe(`word:${tone}`);
    });
  }
  it("sizes: md is the anchor chip, sm the 10.5px scale step", () => {
    expect(render(createElement(StatusChip, { tone: "success", label: "done" })))
      .toContain("ds-chip-md");
    expect(render(createElement(StatusChip, { tone: "success", label: "done", size: "sm" })))
      .toContain("ds-chip-sm");
  });
  it("disabled carries .ds-disabled + aria-disabled and keeps its text", () => {
    const html = render(
      createElement(StatusChip, { tone: "error", label: "failed", disabled: true }),
    );
    expect(html).toContain("ds-disabled");
    expect(html).toContain('aria-disabled="true"');
    expect(textOf(html)).toBe("failed"); // disabled never drops the word
  });
});

describe("theme.css state classes (R1 brief item 2)", () => {
  const block = (sel: string) => {
    const m = themeCss.match(new RegExp(`\\${sel}\\s*(?::\\w+[^(]*)?\\s*\\{[^}]*\\}`, "s"));
    expect(m, `${sel} must be declared in theme.css`).not.toBeNull();
    return m![0];
  };
  it("hover / active / focus / disabled classes exist", () => {
    for (const sel of [".ds-hover", ".ds-active", ".ds-focus", ".ds-disabled"]) {
      block(sel);
    }
  });
  it("focus ring = the accent token (--focus-ring -> --color-accent)", () => {
    expect(block(".ds-focus")).toContain("var(--focus-ring)");
    const ring = tokensCss.match(/--focus-ring:\s*([^;]+);/);
    expect(ring, "--focus-ring declared").not.toBeNull();
    expect(ring![1]).toContain("var(--color-accent)");
  });
  it("disabled = neutral treatment, ZERO accent reference", () => {
    const disabled = block(".ds-disabled");
    expect(disabled).not.toMatch(/--color-accent/);
    expect(disabled).toMatch(/var\(--color-ink-soft\)/); // readable, never washed out
    expect(disabled).toMatch(/cursor:\s*not-allowed/);
    // the dot desaturates too (brief: neutral + no accent):
    expect(themeCss).toMatch(
      /\.ds-disabled \.ds-dot\s*\{[^}]*var\(--color-neutral\)/s,
    );
  });
});

describe("Tooltip — title-based passthrough (no new lib)", () => {
  it("mirrors the text into the title attribute and keeps children visible", () => {
    const html = render(
      createElement(Tooltip, { text: "demo-42-r01" }, createElement("code", null, "demo-42…")),
    );
    expect(html).toContain('title="demo-42-r01"');
    expect(textOf(html)).toBe("demo-42…");
  });
});

describe("R1 anchor scale is pinned to the approved values", () => {
  const decl = (name: string): string | null =>
    tokensCss.match(new RegExp(`--${name}:\\s*([^;]+);`))?.[1].trim() ?? null;
  const table: Array<[string, string, string]> = [
    ["text-pagehead", "19px", "mock L20 pagehead h1"],
    ["text-kpi", "26px", "mock L27 kpi-num"],
    ["text-table", "12.5px", "mock L30 table"],
    ["text-caption", "11.5px", "mock L29/38/39"],
    ["text-caps", "11px", "mock L23/28/35"],
    ["text-th", "10.5px", "mock L31 th"],
    ["tracking-caps", "0.8px", "mock L23"],
    ["tracking-kpi-label", "0.7px", "mock L28"],
    ["tracking-th", "0.6px", "mock L31"],
    ["tracking-num", "-0.5px", "mock L27"],
    ["space-panel-y", "14px", "mock L25"],
    ["space-panel-x", "16px", "mock L25"],
    ["space-grid", "16px", "mock L22"],
    ["space-pagehead-mb", "18px", "mock L19"],
    ["space-sect-mt", "26px", "mock L23"],
    ["space-cell-y", "7px", "mock L31-32"],
    ["space-cell-x", "9px", "mock L31-32"],
    ["radius-panel", "8px", "mock L25"],
    ["radius-pill", "999px", "mock L35"],
    ["border-emph", "1.5px", "mock L31"],
    ["dot-size", "8px", "mock L34"],
    ["rail-select", "3px", "mock-rundetail selected row"],
    ["bar-comp", "10px", "mock-dashboard composite bar"],
    ["bar-track", "22px", "mock-rundetail stage track"],
  ];
  for (const [name, value, source] of table) {
    it(`--${name} === ${value} (${source})`, () => {
      expect(decl(name)).toBe(value);
    });
  }
  it("the scale adds ZERO color tokens (census stays the v0.0.3.2 table)", () => {
    const addedColorDecls = table.map(([n]) => n).filter((n) => n.startsWith("color-"));
    expect(addedColorDecls).toEqual([]);
    // The R1 :root block must not declare any --color-* token:
    const r1 = tokensCss.slice(tokensCss.indexOf("R1 — anchor-derived scale"));
    expect(r1.match(/^\s*--color-[a-z-]+:/gm) ?? []).toEqual([]);
  });
});

// ------------------------------------------------- F-FIN-B1 (v-next close)
// v0.0.9 N1 (register item F-FIN-B1): StatusChip emitted the class token
// `ds-chip-label` with ZERO CSS declarations — a ghost. Decision: the
// label span needs no hook (.truncate-1 alone owns the ellipsis law), so
// the class is REMOVED, not styled — a meaningless rule would only pay
// off the finding's letter. This guard closes the CLASS of findings for
// the shared primitives: every literal `ds-*` token shipped by
// web/src/components/*.tsx must be declared in theme.css or sit on the
// cited no-style-hook allowlist below. Re-adding the ghost (or any new
// undeclared ds-* token) goes RED here.
describe("F-FIN-B1 — no ghost ds-* classes in the shared primitives", () => {
  type FsExtra = { readdirSync(dir: URL): string[] };
  const fsx = fs as FsLike & FsExtra;
  const stripComments = (s: string) => s.replace(/\/\*[\s\S]*?\*\//g, "");
  const declaredCss = stripComments(themeCss);

  // Cited exceptions: intentional style-free semantic hooks, documented
  // since v0.0.8 R1 ("ds-section/ds-tooltip hooks remain CSS-less", R2
  // report §R2). Adding to this list requires the same citation bar.
  const allowlist = new Set(["ds-section", "ds-tooltip"]);

  const files = fsx
    .readdirSync(new URL(".", import.meta.url))
    .filter((n) => n.endsWith(".tsx"));
  const tokens = new Set<string>();
  for (const f of files) {
    const src = stripComments(fs.readFileSync(new URL(f, import.meta.url), "utf8"));
    for (const m of src.matchAll(/\bds-[a-z0-9-]+/g)) tokens.add(m[0]);
  }
  it("scans real sources (a vacuous set is itself a failure)", () => {
    expect(tokens.size).toBeGreaterThan(5);
  });
  it("every emitted ds-* token is declared in theme.css or cited-allowlisted", () => {
    const ghosts = [...tokens]
      .filter((t) => !allowlist.has(t))
      .filter((t) => !new RegExp(`\\.${t}(?![\\w-])`).test(declaredCss));
    expect(ghosts, `undeclared ds-* classes: ${ghosts.join(", ")}`).toEqual([]);
  });
  it("the closed register item stays closed: no ds-chip-label on any chip", () => {
    for (const tone of TONES) {
      expect(render(createElement(StatusChip, { tone, label: "x" })))
        .not.toContain("ds-chip-label");
    }
    expect(tokens).not.toContain("ds-chip-label");
  });
  it("chip variants unchanged: dot + word still ship on every tone", () => {
    // the F-FIN-B1 edit must not disturb the dual-coding law re-asserted
    // above; this pins the label span still carries the truncate layer.
    const html = render(createElement(StatusChip, { tone: "info", label: "pending" }));
    expect(html).toMatch(/<span class="truncate-1">pending<\/span>/);
    expect(html).toMatch(/class="ds-dot ds-dot-info"/);
  });
});
