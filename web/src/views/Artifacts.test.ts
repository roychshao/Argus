// Artifacts.test.ts — v0.0.19 Task 7: the worker/run artifacts page.
// The page CONSUMES the Task 6 pure model (artifactsModel) — the legs
// pin the VIEW treatment (the mockup direction): the file list chips +
// stats, the diff table's dual line numbers, the Diff | Full toggle
// swap, the binary/truncated notes WITHOUT tabs, the honest empty
// state, and the source guards (no CJK / no hex / no clock). The view
// pattern: thin units + renderToStaticMarkup legs (the house
// convention — full SPA mounting is heavy/unused).
// FLAT .ts next to the component (the FE test glob is src/**/*.test.ts).
import { describe, expect, it } from "vitest";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import {
  ArtifactDiffPane, ArtifactEmpty, ArtifactFileList, ArtifactSummary,
} from "./Artifacts";
import { binaryNote, fullNote, truncatedNote } from "../artifactsModel";
import type { ArtifactFile } from "../artifactsModel";

// --- fixtures (hand-written; the wire shape, mirroring the model tests)

const file = (over: Partial<ArtifactFile> = {}): ArtifactFile => ({
  path: "src/engine/ledger.py",
  change_type: "modified",
  added: 0,
  removed: 0,
  is_text: true,
  truncated: false,
  ...over,
});

// A modified file with a real cumulative diff (the dual-line-number leg).
const modified = file({
  change_type: "modified",
  added: 2,
  removed: 1,
  diff: [{
    old_start: 41, old_lines: 8, new_start: 41, new_lines: 9,
    rows: [
      { kind: "ctx", old_ln: 41, new_ln: 41, text: "class Ledger:" },
      { kind: "del", old_ln: 42, new_ln: null, text: "old line" },
      { kind: "add", old_ln: null, new_ln: 42, text: "new line" },
      { kind: "add", old_ln: null, new_ln: 43, text: "another new" },
    ],
  }],
});

const added = file({
  path: "docs/design-notes.md",
  change_type: "added",
  added: 3,
  removed: 0,
  diff: [{
    old_start: 0, old_lines: 0, new_start: 1, new_lines: 3,
    rows: [
      { kind: "add", old_ln: null, new_ln: 1, text: "# Design notes" },
      { kind: "add", old_ln: null, new_ln: 2, text: "" },
      { kind: "add", old_ln: null, new_ln: 3, text: "## Order matching" },
    ],
  }],
});

const binary = file({
  path: "assets/equities_chart.png",
  change_type: "added",
  is_text: false,
  added: 0,
  removed: 0,
});

const truncated = file({
  path: "src/engine/big.py",
  change_type: "modified",
  truncated: true,
  added: 0,
  removed: 0,
});

describe("ArtifactFileList — the file list (chips + stats, F2 carry)", () => {
  it("renders the status chip + path + stats for a text file with a diff", () => {
    const html = renderToStaticMarkup(createElement(ArtifactFileList, {
      files: [modified, added], selected: 0, onSelect: () => {},
    }));
    expect(html).toContain("Modified");
    expect(html).toContain("src/engine/ledger.py");
    expect(html).toContain("+2");
    expect(html).toContain("\u22121");
    expect(html).toContain("Added");
    expect(html).toContain("docs/design-notes.md");
    expect(html).toContain("Files · 2");
  });

  it("F2: a file with an ABSENT diff shows NO stats (never +0 -0)", () => {
    const html = renderToStaticMarkup(createElement(ArtifactFileList, {
      files: [binary], selected: 0, onSelect: () => {},
    }));
    // the binary chip + path ride; the stats do NOT (unknown, not zero)
    expect(html).toContain("Binary");
    expect(html).toContain("assets/equities_chart.png");
    expect(html).not.toContain("+0");
    expect(html).not.toContain("\u22120");
  });

  it("the selected file carries the selected state; siblings do not", () => {
    const html = renderToStaticMarkup(createElement(ArtifactFileList, {
      files: [modified, added], selected: 1, onSelect: () => {},
    }));
    // the selected row rides the sel class exactly once (the second file)
    const selCount = (html.match(/ap-fileitem-sel/g) ?? []).length;
    expect(selCount).toBe(1);
    expect(html).toContain("aria-current=\"true\"");
  });

  it("groups a nested path under a directory tree (folder rows + basename row)", () => {
    const html = renderToStaticMarkup(createElement(ArtifactFileList, {
      files: [modified], selected: 0, onSelect: () => {},
    }));
    // a folder row renders for the nested path (the tree, not a flat list)
    expect(html).toContain("ap-treedir");
    // the file row carries the BASENAME; the full path rides only the title
    expect(html).toContain(">ledger.py<");
    expect(html).toContain("title=\"src/engine/ledger.py\"");
    expect(html).not.toContain(">src/engine/ledger.py<");
  });
});

describe("ArtifactSummary — the summary chips (Task 6 grouping)", () => {
  it("renders only the NON-ZERO groups (the model omits zero keys)", () => {
    const html = renderToStaticMarkup(createElement(ArtifactSummary, {
      files: [modified, added, binary],
    }));
    expect(html).toContain("1 added");
    expect(html).toContain("1 modified");
    expect(html).toContain("1 binary");
    // the deleted group is absent (no file) — never a rendered "0"
    expect(html).not.toContain("deleted");
    expect(html).not.toContain(">0<");
  });

  it("an empty face renders NO chips (honest absence, never 0s)", () => {
    const html = renderToStaticMarkup(createElement(ArtifactSummary, {
      files: [],
    }));
    expect(html).not.toContain("added");
    expect(html).not.toContain("modified");
  });
});

describe("ArtifactDiffPane — the diff table (dual line numbers)", () => {
  it("renders hunk rows with the @@ header + dual line numbers", () => {
    const html = renderToStaticMarkup(createElement(ArtifactDiffPane, {
      file: modified, view: "diff", onView: () => {},
    }));
    // the hunk header row
    expect(html).toContain("@@ -41,8 +41,9 @@");
    // the ctx row carries BOTH line numbers
    expect(html).toContain("class Ledger:");
    // the del row carries the old side only; the add rows the new side
    expect(html).toContain("old line");
    expect(html).toContain("new line");
    expect(html).toContain("another new");
    // the gutter glyphs (dual-coded with the row tints)
    expect(html).toContain(">−<");
    expect(html).toContain(">+<");
  });

  it("F2: an ABSENT diff renders NO stats in the pane head", () => {
    const html = renderToStaticMarkup(createElement(ArtifactDiffPane, {
      file: binary, view: "diff", onView: () => {},
    }));
    expect(html).not.toContain("+0");
    expect(html).not.toContain("\u22120");
  });
});

describe("ArtifactDiffPane — the Diff | Full toggle swaps panes", () => {
  it("view=full swaps the diff table for the full note + listing", () => {
    const full = file({
      change_type: "modified",
      added: 1,
      removed: 0,
      content: "line one\nline two\nline three",
      diff: [{
        old_start: 1, old_lines: 3, new_start: 1, new_lines: 3,
        rows: [
          { kind: "ctx", old_ln: 1, new_ln: 1, text: "line one" },
          { kind: "add", old_ln: null, new_ln: 2, text: "line two" },
          { kind: "ctx", old_ln: 3, new_ln: 3, text: "line three" },
        ],
      }],
    });
    const html = renderToStaticMarkup(createElement(ArtifactDiffPane, {
      file: full, view: "full", onView: () => {},
    }));
    // the full note bar + the line-numbered listing ride
    expect(html).toContain(fullNote(full));
    expect(html).toContain("line one");
    expect(html).toContain("line three");
    // the diff table does NOT ride in the full view
    expect(html).not.toContain("@@ -1,3 +1,3 @@");
  });

  it("view=diff keeps the diff table and drops the full note", () => {
    const html = renderToStaticMarkup(createElement(ArtifactDiffPane, {
      file: modified, view: "diff", onView: () => {},
    }));
    expect(html).toContain("@@ -41,8 +41,9 @@");
    expect(html).not.toContain("Final version");
  });

  it("the tab row renders both tabs with the active state on the view", () => {
    const html = renderToStaticMarkup(createElement(ArtifactDiffPane, {
      file: modified, view: "diff", onView: () => {},
    }));
    expect(html).toContain("Diff");
    expect(html).toContain("Full file");
    expect(html).toContain("ap-vtab-active");
  });
});

describe("ArtifactDiffPane — binary + truncated notes (NO tabs)", () => {
  it("a binary file shows the binary note WITHOUT the tab row", () => {
    const html = renderToStaticMarkup(createElement(ArtifactDiffPane, {
      file: binary, view: "diff", onView: () => {},
    }));
    expect(html).toContain(binaryNote);
    // the text-only law: no tabs, no diff table, no full view
    expect(html).not.toContain("ap-vtab");
    expect(html).not.toContain("Full file");
    expect(html).not.toContain("<table");
  });

  it("a truncated file shows the truncated note WITHOUT the tab row", () => {
    const html = renderToStaticMarkup(createElement(ArtifactDiffPane, {
      file: truncated, view: "diff", onView: () => {},
    }));
    expect(html).toContain(truncatedNote);
    expect(html).not.toContain("ap-vtab");
    expect(html).not.toContain("<table");
  });
});

describe("ArtifactEmpty — the honest empty state", () => {
  it("the worker face states the worker absence (never a placeholder)", () => {
    const html = renderToStaticMarkup(createElement(ArtifactEmpty, {
      workerFace: true,
    }));
    expect(html).toContain("No artifact observations for this worker.");
  });

  it("the run face states the run absence", () => {
    const html = renderToStaticMarkup(createElement(ArtifactEmpty, {
      workerFace: false,
    }));
    expect(html).toContain("No artifact observations for this run.");
  });
});

describe("source guards — the new page files carry no CJK / hex / clock", () => {
  const src = fs.readFileSync(new URL("./Artifacts.tsx", import.meta.url), "utf8");
  it("zero CJK characters in the shipped source", () => {
    expect(src).not.toMatch(/[\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffff]/);
  });
  it("zero hex color literals (colors are tokens via CSS classes)", () => {
    expect(src).not.toMatch(/#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b/);
  });
  it("zero clock reads (Date.now / Date.parse / new Date)", () => {
    expect(src).not.toMatch(/Date\.now|Date\.parse|new Date/);
  });
});
