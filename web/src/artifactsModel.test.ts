// artifactsModel.test.ts — pins for the PURE artifact model (v0.0.19
// Task 6). The model MIRRORS the backend wire face (argus/backend/
// artifacts.py + the openapi ArtifactFile/ArtifactHunk/ArtifactHunkRow
// schemas) and derives ONLY display facts — no DOM, no fetch, no clock,
// no React. The binding laws pinned here:
//  - ABSENCE: no files -> an EMPTY summary ({}), never a fabricated 0;
//    the chips OMIT zero groups (a count-0 group is absent, never "0").
//  - F2 CARRY (T5 review): the backend floors added/removed at 0/0 for
//    binary / truncated / unknown-pre-state files and the diff key is
//    ABSENT (honesty rides the flags). So statsText is undefined when
//    `diff` is absent — never a misleading "+0 −0" claiming a real
//    no-change. The same honesty covers the computed-empty edge (a
//    reverted cumulative diff: present-but-empty, 0/0).
//  - dual-coded words: every label/note is an all-English WORD (the
//    color is applied at render, T7 — the model carries the word only).
//  - copy law: no CJK, no " (...)" explanatory suffix in any string.
import { describe, expect, it } from "vitest";
import {
  binaryNote,
  changeLabel,
  fullNote,
  groupSummary,
  statsText,
  toggleState,
  truncatedNote,
} from "./artifactsModel";
import type {
  ArtifactFile,
  ArtifactHunk,
  ArtifactHunkRow,
} from "./artifactsModel";

// --- fixtures (hand-written; the wire shape, not a rule output) -------

const row = (
  kind: ArtifactHunkRow["kind"],
  text: string,
  old_ln: number | null,
  new_ln: number | null,
): ArtifactHunkRow => ({ kind, old_ln, new_ln, text });

const hunk = (rows: ArtifactHunkRow[]): ArtifactHunk => ({
  old_start: 1,
  old_lines: rows.length,
  new_start: 1,
  new_lines: rows.length,
  rows,
});

// A one-line-add hunk (the smallest honest diff).
const addHunk = hunk([row("add", "x = 1", null, 1)]);

const file = (over: Partial<ArtifactFile> = {}): ArtifactFile => ({
  path: "src/engine/ledger.py",
  change_type: "modified",
  added: 0,
  removed: 0,
  is_text: true,
  truncated: false,
  ...over,
});

describe("groupSummary — the chip grouping (pure, absence law)", () => {
  it("no files -> an EMPTY summary (never a fabricated 0 per group)", () => {
    expect(groupSummary([])).toEqual({});
  });

  it("counts each group by its files (mockup order: added/modified/deleted/binary)", () => {
    const files = [
      file({ path: "a", change_type: "added", added: 3 }),
      file({ path: "b", change_type: "added", added: 2 }),
      file({ path: "c", change_type: "modified", added: 1, removed: 1 }),
      file({ path: "d", change_type: "deleted", removed: 4 }),
      file({ path: "e.png", change_type: "added", is_text: false }),
    ];
    expect(groupSummary(files)).toEqual({
      added: 2,
      modified: 1,
      deleted: 1,
      binary: 1,
    });
  });

  it("OMITS zero groups — a count-0 group is absent, never rendered as 0", () => {
    const files = [file({ change_type: "added", added: 5 })];
    const summary = groupSummary(files);
    // one file in the added group (the group counts FILES, not lines).
    expect(summary).toEqual({ added: 1 });
    // the absent groups are keys that are NOT present (absence, not 0).
    expect("modified" in summary).toBe(false);
    expect("deleted" in summary).toBe(false);
    expect("binary" in summary).toBe(false);
  });

  it("a binary file counts ONLY under binary (is_text false wins the group)", () => {
    // even though change_type says added, a non-text file is the binary
    // group (the mockup shows a Binary chip, never an Added chip).
    const files = [
      file({ path: "x.png", change_type: "added", is_text: false }),
      file({ path: "y.png", change_type: "modified", is_text: false }),
    ];
    expect(groupSummary(files)).toEqual({ binary: 2 });
  });

  it("a truncated TEXT file still counts under its change_type group", () => {
    // truncated is not binary — is_text stays true, so the group is the
    // change_type group (the truncated NOTE rides separately at render).
    const files = [
      file({ change_type: "modified", truncated: true }),
    ];
    expect(groupSummary(files)).toEqual({ modified: 1 });
  });
});

describe("changeLabel — the dual-coded status word (pure)", () => {
  it("maps each net-state to its word", () => {
    expect(changeLabel(file({ change_type: "added" }))).toBe("Added");
    expect(changeLabel(file({ change_type: "modified" }))).toBe("Modified");
    expect(changeLabel(file({ change_type: "deleted" }))).toBe("Deleted");
  });

  it("a non-text file is Binary (is_text false — the law, not change_type)", () => {
    expect(changeLabel(file({ change_type: "added", is_text: false })))
      .toBe("Binary");
    expect(changeLabel(file({ change_type: "deleted", is_text: false })))
      .toBe("Binary");
  });

  it("the labels carry no parenthetical suffix (copy law)", () => {
    for (const label of ["Added", "Modified", "Deleted", "Binary"]) {
      expect(label).not.toMatch(/ \(/);
    }
  });
});

describe("statsText — the +N −M stats (pure, F2 carry)", () => {
  it("modified with a real diff -> \"+N −M\" (both glyphs, U+2212 minus)", () => {
    const f = file({
      change_type: "modified",
      added: 10,
      removed: 3,
      diff: [hunk([row("ctx", "keep", 1, 1), row("del", "old", 2, null),
        row("add", "new", null, 2)])],
    });
    expect(statsText(f)).toBe("+10 \u22123");
  });

  it("added -> \"+N\" only (the zero removed side is omitted — mockup)", () => {
    const f = file({ change_type: "added", added: 28, removed: 0,
      diff: [addHunk] });
    expect(statsText(f)).toBe("+28");
  });

  it("deleted -> \"−M\" only (the zero added side is omitted — mockup)", () => {
    const f = file({ change_type: "deleted", added: 0, removed: 6,
      diff: [hunk([row("del", "gone", 1, null)])] });
    expect(statsText(f)).toBe("\u22126");
  });

  it("F2: an ABSENT diff -> undefined (never a misleading \"+0 −0\")", () => {
    // binary: is_text false, no diff, 0/0 int floor.
    const binary = file({ change_type: "added", is_text: false,
      added: 0, removed: 0 });
    expect(statsText(binary)).toBeUndefined();
    // truncated: over-cap, no diff, 0/0 int floor.
    const truncated = file({ change_type: "modified", truncated: true,
      added: 0, removed: 0 });
    expect(statsText(truncated)).toBeUndefined();
  });

  it("F2: a text file with an UNKNOWN pre-state (diff ABSENT) -> undefined", () => {
    // the T5 Concern-3 case: is_text true, truncated false, modified,
    // but the pre-state was never captured -> diff ABSENT, 0/0. The
    // ONLY honest render is no stats (never \"+0 −0\").
    const unknownPre = file({ change_type: "modified", is_text: true,
      truncated: false, added: 0, removed: 0 });
    expect(unknownPre.diff).toBeUndefined();
    expect(statsText(unknownPre)).toBeUndefined();
  });

  it("a computed-empty diff (present but 0/0) -> undefined (honesty)", () => {
    // a reverted cumulative diff computes to zero hunks: diff PRESENT
    // but empty, added/removed 0/0. There are no line changes to show,
    // so no stats ride (never \"+0 −0\").
    const reverted = file({ change_type: "modified", added: 0, removed: 0,
      diff: [] });
    expect(statsText(reverted)).toBeUndefined();
  });
});

describe("fullNote — the full-view note bar (pure)", () => {
  it("deleted -> the pre-deletion note", () => {
    expect(fullNote(file({ change_type: "deleted" })))
      .toBe("Pre-deletion version \u2014 last observed before removal");
  });

  it("added/modified -> the final-version note", () => {
    expect(fullNote(file({ change_type: "added" })))
      .toBe("Final version \u2014 as of the last observed write");
    expect(fullNote(file({ change_type: "modified" })))
      .toBe("Final version \u2014 as of the last observed write");
  });

  it("the notes carry no parenthetical suffix (copy law)", () => {
    for (const note of [fullNote(file({ change_type: "deleted" })),
      fullNote(file({ change_type: "added" }))]) {
      expect(note).not.toMatch(/ \(/);
    }
  });
});

describe("binaryNote / truncatedNote — the honest notes (pure strings)", () => {
  it("binaryNote is the text-only note (no parenthetical — copy law)", () => {
    expect(typeof binaryNote).toBe("string");
    expect(binaryNote).toBe(
      "Binary file \u2014 not displayed. Argus shows text diffs only; "
      + "the file itself was observed but its contents are not rendered.",
    );
    expect(binaryNote).not.toMatch(/ \(/);
  });

  it("truncatedNote is the capture-cap note (no parenthetical — copy law)", () => {
    expect(typeof truncatedNote).toBe("string");
    expect(truncatedNote)
      .toBe("File exceeds the capture cap \u2014 diff not shown");
    expect(truncatedNote).not.toMatch(/ \(/);
  });
});

describe("toggleState — the Diff | Full view state (pure)", () => {
  it("an explicit initial view rides through", () => {
    expect(toggleState("diff")).toEqual({ view: "diff" });
    expect(toggleState("full")).toEqual({ view: "full" });
  });

  it("an absent/invalid initial defaults to the diff view (the default tab)", () => {
    expect(toggleState()).toEqual({ view: "diff" });
    expect(toggleState("weird" as "diff" | "full")).toEqual({ view: "diff" });
  });
});
