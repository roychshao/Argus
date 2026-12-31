// artifactsModel — the PURE display model for the worker/run artifact
// faces. It MIRRORS the backend's query-time wire face
// (argus/backend/artifacts.py + the openapi ArtifactFile / ArtifactHunk /
// ArtifactHunkRow schemas) and derives ONLY display facts from the wire
// objects: the summary grouping, the status words, the stats text, and
// the note strings. NO DOM, NO fetch, NO clock, NO React — colors are
// tokens applied at render (T7); this module carries words + glyphs only.
//
// The laws carried (binding):
// - ABSENCE: no files -> an EMPTY summary ({}); groupSummary OMITS zero
//   groups (a count-0 group is an absent key, never a rendered "0").
// - CARRY: the backend floors added/removed at 0/0 for
//   binary / truncated / unknown-pre-state files and the `diff` key is
//   ABSENT (honesty rides the flags). So statsText gates on the diff's
//   PRESENCE — an absent diff means "unknown", never a misleading
//   "+0 -0" as if it were a real no-change. The same honesty covers the
//   computed-empty diff (present but 0/0 — no line changes to show).
// - CHANGE LAW: !is_text is the BINARY group — the wire change_type is
//   only added/modified/deleted; binaryness rides the is_text flag.
// - COPY law: every string is an English word; no CJK; no " (...)"
//   explanatory suffixes (the mockup's "(added by this worker)" is
//   dropped for exactly this reason).

/** One row of the cumulative unified diff (mirrors the wire
 *  ArtifactHunkRow). `old_ln` null on adds, `new_ln` null on dels. */
export interface ArtifactHunkRow {
  kind: "ctx" | "add" | "del";
  old_ln: number | null;
  new_ln: number | null;
  text: string;
}

/** One hunk of the cumulative unified diff (mirrors the wire
 *  ArtifactHunk); the ---/+++ file headers ride nothing. */
export interface ArtifactHunk {
  old_start: number;
  old_lines: number;
  new_start: number;
  new_lines: number;
  rows: ArtifactHunkRow[];
}

/** One path's net-state file face (mirrors the wire ArtifactFile).
 *  `diff` / `content` ride ONLY when honestly derivable — an ABSENT key
 *  is absence (binary / truncated / unknown pre-state), never null. */
export interface ArtifactFile {
  path: string;
  change_type: "added" | "modified" | "deleted";
  added: number;
  removed: number;
  is_text: boolean;
  truncated: boolean;
  diff?: ArtifactHunk[];
  content?: string;
}

/** One worker's slice of the run's artifact files (mirrors the wire
 *  ArtifactStageGroup): the files that worker touched, labelled with
 *  the stages that worker stated. */
export interface ArtifactStageGroup {
  /** The emitting trace.worker_id; null == the MAIN agent. */
  worker_id: string | null;
  /** The stage names that worker stated; EMPTY when no resolvable fact. */
  stage_names: string[];
  files: ArtifactFile[];
}

/** The derived face for one run/worker (mirrors the wire
 *  ArtifactFileList): the files, ordered by first-observation seq. */
export interface ArtifactFace {
  files: ArtifactFile[];
  /** The STAGE GROUPING — one group per emitting worker, each carrying
   *  that worker's own files + the stage names it stated. RIDES the run
   *  route ONLY, and ONLY when a worker touched files (the absence
   *  law). Absent == the flat `files` face is the whole story. */
  stages?: ArtifactStageGroup[];
}

/** The summary-chip counts. ZERO groups are OMITTED (absent keys) — a
 *  group with no files never renders as "0" (the absence law). Keys are
 *  stated in the mockup chip order: added, modified, deleted, binary. */
export interface ArtifactGroupSummary {
  added?: number;
  modified?: number;
  deleted?: number;
  binary?: number;
}

/** The display kind: the wire change_type PLUS the binary group. The
 *  wire never carries "binary" as a change_type — binaryness rides the
 *  is_text flag — so this display vocabulary merges the two faces. */
type ChangeKind = "added" | "modified" | "deleted" | "binary";

/** The display classification of one file (the CHANGE LAW, kept in the
 *  pure model so the view never re-derives it): a non-text file is
 *  BINARY regardless of its change_type; a text file takes its net-state
 *  change_type. */
function changeKind(f: ArtifactFile): ChangeKind {
  return f.is_text ? f.change_type : "binary";
}

/** The summary-chip counts, in the mockup order (added, modified,
 *  deleted, binary). Only NON-ZERO groups ride — an empty face derives
 *  {} (honest absence, never a fabricated 0 per group). */
export function groupSummary(files: ArtifactFile[]): ArtifactGroupSummary {
  const counts: Record<ChangeKind, number> = {
    added: 0, modified: 0, deleted: 0, binary: 0,
  };
  for (const f of files) counts[changeKind(f)] += 1;
  // Build in the mockup order, emitting only the non-zero groups.
  const summary: ArtifactGroupSummary = {};
  if (counts.added > 0) summary.added = counts.added;
  if (counts.modified > 0) summary.modified = counts.modified;
  if (counts.deleted > 0) summary.deleted = counts.deleted;
  if (counts.binary > 0) summary.binary = counts.binary;
  return summary;
}

/** The dual-coded status WORD for one file (the color is applied at
 *  render, T7 — dual-coded state is color + word). A non-text file is
 *  "Binary" (the is_text law); otherwise the net-state word. All
 *  English, no parenthetical suffix (the copy law). */
export function changeLabel(
  f: ArtifactFile,
): "Added" | "Modified" | "Deleted" | "Binary" {
  switch (changeKind(f)) {
    case "added":
      return "Added";
    case "modified":
      return "Modified";
    case "deleted":
      return "Deleted";
    default:
      return "Binary";
  }
}

/** The stats text "+N -M" (sign glyphs; the dual-coded colors are
 *  applied at render, T7). F2 CARRY: gated on the diff's PRESENCE — an
 *  ABSENT `diff` (binary / truncated / unknown pre-state; the backend's
 *  0/0 int floor) returns undefined so the renderer NEVER shows a
 *  misleading "+0 -0". The same honesty covers the computed-empty diff
 *  (present but 0/0 — there are no line changes to show). A zero side
 *  is OMITTED (added -> "+N", deleted -> "-M"; the mockup file list).
 *  The minus glyph is U+2212 (the mockup's minus), not an ASCII hyphen. */
export function statsText(f: ArtifactFile): string | undefined {
  if (f.diff === undefined) return undefined; // F2: absent diff = unknown
  if (f.added === 0 && f.removed === 0) return undefined; // computed-empty
  const parts: string[] = [];
  if (f.added > 0) parts.push(`+${f.added}`);
  if (f.removed > 0) parts.push(`\u2212${f.removed}`);
  return parts.join(" ");
}

/** The full-view note bar text. A deleted file shows the PRE-DELETION
 *  version (the last observed state before removal); every other change
 *  shows the FINAL version (as of the last observed write). English
 *  words, no parenthetical suffix (the copy law). */
export function fullNote(f: ArtifactFile): string {
  return f.change_type === "deleted"
    ? "Pre-deletion version \u2014 last observed before removal"
    : "Final version \u2014 as of the last observed write";
}

/** The binary note: the text-only rule (a binary file is observed but
 *  its contents are NEVER rendered). The mockup's "(added by this
 *  worker)" parenthetical is DROPPED — the copy law bans " (...)"
 *  explanatory suffixes, and the attribution is context-dependent (the
 *  worker face vs the run face). */
export const binaryNote =
  "Binary file \u2014 not displayed. Argus shows text diffs only; "
  + "the file itself was observed but its contents are not rendered.";

/** The truncated note: the capture-cap honesty (an over-cap blob is not
 *  stored, so no diff / full view rides — the same honest-absence shape
 *  as the binary note). */
export const truncatedNote = "File exceeds the capture cap \u2014 diff not shown";

/** The Diff | Full toggle state. The DEFAULT tab is the diff view (the
 *  mockup's active tab); an absent or off-vocabulary initial normalizes
 *  to it. A pure state constructor — the actual pane switching is
 *  view-local (T7); this pins the shape, the vocabulary, and the default. */
export function toggleState(
  initial?: "diff" | "full",
): { view: "diff" | "full" } {
  return { view: initial === "full" ? "full" : "diff" };
}

/* ── the file tree: group the files under their REAL
 *    directory structure instead of one flat list. A pure builder —
 *    directories first, then files, each alphabetically (case-insensitive);
 *    every file node carries its flat index so selection and the diff
 *    viewer keep addressing `files[selected]` unchanged. The row shows the
 *    BASENAME (the directory context rides the tree, not the row). ── */

export interface FileTreeDir {
  kind: "dir";
  /** This path segment ("docs", "src"). */
  name: string;
  /** Full directory path ("web/src") — the collapse key. */
  path: string;
  children: FileTreeNode[];
}
export interface FileTreeFile {
  kind: "file";
  /** The basename — the directory is the tree's context. */
  name: string;
  /** Full path (the hover title + selection identity). */
  path: string;
  /** Index into the flat files array (selection + diff addressing). */
  index: number;
  file: ArtifactFile;
}
export type FileTreeNode = FileTreeDir | FileTreeFile;

/** Build the directory tree over `files`. Each file node carries its
 *  FLAT index so selection + the diff viewer keep addressing
 *  `files[selected]` unchanged. `indexOffset` lets a caller build a
 *  tree over a SLICE of a larger flat array (the stage groups: each
 *  group's tree is built over its own files, but the indices must keep
 *  addressing the CONCATENATED array) — the node indices become
 *  `index + indexOffset`. */
export function buildFileTree(
  files: ArtifactFile[], indexOffset = 0,
): FileTreeNode[] {
  const root: FileTreeNode[] = [];
  const dirs = new Map<string, FileTreeDir>();
  const dirFor = (path: string, name: string): FileTreeDir => {
    let d = dirs.get(path);
    if (!d) {
      d = { kind: "dir", name, path, children: [] };
      dirs.set(path, d);
    }
    return d;
  };
  files.forEach((file, index) => {
    const parts = file.path.split("/");
    const name = parts.pop() as string;
    let level = root;
    let walk = "";
    for (const seg of parts) {
      walk = walk ? `${walk}/${seg}` : seg;
      const d = dirFor(walk, seg);
      if (!level.includes(d)) level.push(d);
      level = d.children;
    }
    level.push({
      kind: "file", name, path: file.path,
      index: index + indexOffset, file,
    });
  });
  const sortLevel = (nodes: FileTreeNode[]): void => {
    nodes.sort((a, b) =>
      a.kind === b.kind
        ? a.name.localeCompare(b.name, undefined, { sensitivity: "base" })
        : a.kind === "dir"
          ? -1
          : 1,
    );
    for (const n of nodes) if (n.kind === "dir") sortLevel(n.children);
  };
  sortLevel(root);
  return root;
}
