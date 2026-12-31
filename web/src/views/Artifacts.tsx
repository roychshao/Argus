// Artifacts.tsx — the worker/run artifacts page.
//
// ONE parameterized page component (Artifacts): a worker face when
// `workerId` is present, the run-level (main agent) face when it is
// absent. It CONSUMES the PURE MODEL (artifactsModel) — the
// summary grouping, the status words, the stats text, the notes, the
// toggle shape are all imported, never re-derived. The view adds only
// the mount + the fact-gates + the token colors (the mockup direction:
// pagehead, summary chips, file list, the Diff | Full pane, the
// binary/truncated notes, the honest empty state).
//
// The laws carried (binding):
// - ABSENCE LAW: the gated entries (RunDetail) hide when the count is
//   absent/0; an empty face renders the honest empty note, never a
//   placeholder. statsText gates on the diff's PRESENCE (F2 carry) — an
//   absent diff means "unknown", never a misleading "+0 -0".
// - TEXT-ONLY LAW: a binary (or truncated) file shows its note WITHOUT
//   the Diff | Full tabs and WITHOUT a diff table — contents are never
//   rendered.
// - COPY law: every string is an English word; no CJK; no " (...)"
//   explanatory suffixes.
// - No clock reads — the face is a pure function of the wire; colors
//   are tokens (no hex in TSX).
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CSSProperties, PointerEvent as ReactPointerEvent, ReactNode } from "react";
import {
  getRunArtifacts, getWorkerArtifacts,
} from "../api";
import { useDatasourceEntries } from "../endpointSync";
import {
  binaryNote, buildFileTree, changeLabel, fullNote, groupSummary, statsText,
  toggleState, truncatedNote,
  type ArtifactFile, type ArtifactFace, type ArtifactStageGroup,
  type FileTreeNode,
} from "../artifactsModel";
import { ErrorPanel, NO_DATASOURCE_TEXT } from "./shared";

/** The chip tint per display kind (the mockup's chip-add/mod/del/bin).
 *  Colors are tokens (semantic) — no hex here (the hex-zero law). */
const CHIP_CLASS: Record<string, string> = {
  Added: "ap-chip-add",
  Modified: "ap-chip-mod",
  Deleted: "ap-chip-del",
  Binary: "ap-chip-bin",
};

/** The stats text, split so the plus / minus sides carry their token
 *  colors (the mockup's .plus / .minus). The COUNTS come from the
 *  model's statsText; this only wraps each sign-token in a colored
 *  span (presentation, not re-derivation). */
function StatsSpan({ text }: { text: string }) {
  return (
    <span className="ap-fstats">
      {text.split(" ").map((part, i) => (
        <span key={i} className={part.startsWith("+") ? "ap-plus" : "ap-minus"}>
          {part}
        </span>
      ))}
    </span>
  );
}

/** The summary chips (the grouping): only the NON-ZERO groups
 *  ride — groupSummary OMITS zero keys (the absence law: a count-0
 *  group is an absent key, never a rendered "0"). An empty face renders
 *  NOTHING (honest absence). */
export function ArtifactSummary({ files }: { files: ArtifactFile[] }) {
  const summary = groupSummary(files);
  const chips: Array<{ key: string; text: string; cls: string }> = [];
  if (summary.added !== undefined) {
    chips.push({ key: "added", text: `${summary.added} added`, cls: "ap-chip-add" });
  }
  if (summary.modified !== undefined) {
    chips.push({ key: "modified", text: `${summary.modified} modified`, cls: "ap-chip-mod" });
  }
  if (summary.deleted !== undefined) {
    chips.push({ key: "deleted", text: `${summary.deleted} deleted`, cls: "ap-chip-del" });
  }
  if (summary.binary !== undefined) {
    chips.push({ key: "binary", text: `${summary.binary} binary`, cls: "ap-chip-bin" });
  }
  if (chips.length === 0) return null;
  return (
    <div className="ap-summary">
      {chips.map((c) => (
        <span key={c.key} className={`ap-chip ${c.cls}`}>{c.text}</span>
      ))}
    </div>
  );
}

/** A stage group's header label: the stage names that worker stated
 *  (the evidence — a name resolving to nothing is not a fact), else the
 *  worker's own id, else the main agent. NEVER a guess. */
function stageGroupLabel(g: ArtifactStageGroup): string {
  if (g.stage_names.length > 0) return g.stage_names.join(" · ");
  return g.worker_id ?? "main agent";
}

/** The file list: a DIRECTORY TREE — files grouped under
 *  their real folders instead of one flat path list. Directories are
 *  collapsible (default expanded, the VS Code shape); a file row shows the
 *  BASENAME (the folder context rides the tree), the full path on hover.
 *  The stats ride ONLY when statsText is defined (F2: an absent diff shows
 *  no stats — unknown, never "+0 -0"). The selected file carries the
 *  selected state (the accent rail + aria-current); selection still
 *  addresses the flat `files` array via the node's index. */
export function ArtifactFileList({ files, groups, selected, onSelect }: {
  files: ArtifactFile[];
  /** The STAGE GROUPING (the run route's additive carrier). When
   *  present the list renders ONE GROUP PER WORKER — a labelled header
   *  over that worker's file tree — so "which files did a given stage
   *  change" is readable without dumping every touched file at once.
   *  Each group's tree is built over its OWN files with the
   *  CONCATENATED flat indices, so `selected` keeps addressing
   *  `files[selected]` unchanged. */
  groups?: ArtifactStageGroup[];
  selected: number;
  onSelect: (index: number) => void;
}) {
  const [collapsed, setCollapsed] = useState<Set<string>>(() => new Set());
  // The staged trees: one per group, built with the running offset so
  // the node indices address the CONCATENATED array (the same array
  // `selected` indexes). null when the face carries no groups.
  const trees = useMemo(() => {
    if (!groups) return null;
    let offset = 0;
    return groups.map((g) => {
      const t = buildFileTree(g.files, offset);
      offset += g.files.length;
      return t;
    });
  }, [groups]);
  const tree = useMemo(
    () => (trees ? ([] as FileTreeNode[]) : buildFileTree(files)),
    [files, trees],
  );

  const toggleDir = (path: string) =>
    setCollapsed((prev) => {
      const next = new Set(prev);
      if (next.has(path)) next.delete(path);
      else next.add(path);
      return next;
    });

  const renderNodes = (nodes: FileTreeNode[], depth: number): ReactNode[] =>
    nodes.map((node) => {
      const indent = {
        paddingInlineStart: `calc(var(--space-3) + ${depth} * var(--space-4))`,
      };
      if (node.kind === "dir") {
        const isClosed = collapsed.has(node.path);
        return (
          <Fragment key={node.path}>
            <button
              type="button"
              className="ap-treedir"
              style={indent}
              aria-expanded={!isClosed}
              onClick={() => toggleDir(node.path)}
            >
              <span className="ap-chevron" aria-hidden="true">
                {isClosed ? "▸" : "▾"}
              </span>
              <span className="ap-treedir-name">{node.name}/</span>
            </button>
            {isClosed ? null : renderNodes(node.children, depth + 1)}
          </Fragment>
        );
      }
      const f = node.file;
      const stats = statsText(f);
      const label = changeLabel(f);
      const isSel = selected === node.index;
      return (
        <button
          key={node.path}
          type="button"
          className={`ap-fileitem${isSel ? " ap-fileitem-sel" : ""}`}
          style={indent}
          onClick={() => onSelect(node.index)}
          aria-current={isSel ? "true" : undefined}
          title={node.path}
        >
          <span className={`ap-chip ${CHIP_CLASS[label]}`}>{label}</span>
          <span className="ap-fpath">{node.name}</span>
          {stats !== undefined && <StatsSpan text={stats} />}
        </button>
      );
    });

  if (trees && groups) {
    const gs = groups;
    return (
      <div className="card ap-filelist" data-testid="ap-filelist-staged">
        <div className="ap-filelist-head">Files · {files.length}</div>
        {trees.map((t, gi) => (
          <Fragment key={gs[gi].worker_id ?? `group-${gi}`}>
            <div className="ap-stagegroup">
              <span className="ap-stagegroup-name">
                {stageGroupLabel(gs[gi])}
              </span>
              <span className="ap-stagegroup-n">{gs[gi].files.length}</span>
            </div>
            {renderNodes(t, 0)}
          </Fragment>
        ))}
      </div>
    );
  }

  return (
    <div className="card ap-filelist">
      <div className="ap-filelist-head">Files · {files.length}</div>
      {renderNodes(tree, 0)}
    </div>
  );
}

/** One diff row: the dual line numbers + the gutter glyph + the text.
 *  add rides the new side only, del the old side only, ctx both. The
 *  row tint + the glyph color are tokens (dual-coded: color + glyph). */
function DiffRow({ kind, oldLn, newLn, text }: {
  kind: "ctx" | "add" | "del";
  oldLn: number | null;
  newLn: number | null;
  text: string;
}) {
  const cls = kind === "add" ? "ap-diff-add" : kind === "del" ? "ap-diff-del" : "";
  const glyph = kind === "add" ? "+" : kind === "del" ? "\u2212" : "";
  return (
    <tr className={cls}>
      <td className="ap-ln">{oldLn ?? ""}</td>
      <td className="ap-ln">{newLn ?? ""}</td>
      <td className="ap-g">{glyph}</td>
      <td className="ap-c">{text}</td>
    </tr>
  );
}

/** The cumulative diff table: one tbody per hunk (the @@ header row +
 *  the rows). An empty / absent diff renders an honest note (never a
 *  fabricated table). */
function DiffTable({ file }: { file: ArtifactFile }) {
  const hunks = file.diff ?? [];
  if (hunks.length === 0) {
    return (
      <div className="ap-notab" data-testid="ap-diff-empty">
        No diff rows to show.
      </div>
    );
  }
  return (
    <table className="ap-diff">
      {hunks.map((h, hi) => (
        <tbody key={hi}>
          <tr className="ap-hunk">
            <td colSpan={4}>{`@@ -${h.old_start},${h.old_lines} +${h.new_start},${h.new_lines} @@`}</td>
          </tr>
          {h.rows.map((r, ri) => (
            <DiffRow key={ri} kind={r.kind} oldLn={r.old_ln} newLn={r.new_ln} text={r.text} />
          ))}
        </tbody>
      ))}
    </table>
  );
}

/** The full-file view: the note bar (the model's fullNote — pre-deletion
 *  vs final) + the line-numbered listing from `content`. An absent
 *  content renders an honest note (never a fabricated listing). */
function FullView({ file }: { file: ArtifactFile }) {
  const content = file.content;
  if (content === undefined) {
    return (
      <div className="ap-notab" data-testid="ap-full-empty">
        No content captured for this file.
      </div>
    );
  }
  const lines = content.split("\n");
  return (
    <div className="ap-fullview">
      <div className="ap-fullnote">{fullNote(file)}</div>
      <table>
        <tbody>
          {lines.map((t, i) => (
            <tr key={i}>
              <td className="ap-ln">{i + 1}</td>
              <td className="ap-c">{t}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** The diff pane: the head (path + chip + stats) + the body. A binary
 *  (or truncated) file shows its note WITHOUT the tabs / table (the
 *  text-only law); a text file shows the Diff | Full tabs + the pane
 *  (the view is CONTROLLED — the parent holds the toggle state). */
export function ArtifactDiffPane({ file, view, onView }: {
  file: ArtifactFile;
  view: "diff" | "full";
  onView: (view: "diff" | "full") => void;
}) {
  const label = changeLabel(file);
  const stats = statsText(file);
  const head = (
    <div className="ap-diffhead">
      <span className="ap-diffpath" title={file.path}>{file.path}</span>
      <span className={`ap-chip ${CHIP_CLASS[label]}`}>{label}</span>
      {stats !== undefined && <StatsSpan text={stats} />}
    </div>
  );

  // BINARY: the note, NO tabs, NO table (contents never rendered).
  if (!file.is_text) {
    return (
      <div className="card ap-diffpane">
        {head}
        <div className="ap-note">
          <div className="ap-notebox">{binaryNote}</div>
        </div>
      </div>
    );
  }
  // TRUNCATED: the capture-cap honesty, NO tabs, NO table.
  if (file.truncated) {
    return (
      <div className="card ap-diffpane">
        {head}
        <div className="ap-note">
          <div className="ap-notebox">{truncatedNote}</div>
        </div>
      </div>
    );
  }
  // TEXT: the Diff | Full tabs + the controlled pane.
  return (
    <div className="card ap-diffpane">
      {head}
      <div className="ap-vtabs" role="tablist" aria-label="File content view">
        <button type="button" role="tab" aria-selected={view === "diff"}
                className={`ap-vtab${view === "diff" ? " ap-vtab-active" : ""}`}
                onClick={() => onView("diff")}>Diff</button>
        <button type="button" role="tab" aria-selected={view === "full"}
                className={`ap-vtab${view === "full" ? " ap-vtab-active" : ""}`}
                onClick={() => onView("full")}>Full file</button>
      </div>
      {view === "diff" ? <DiffTable file={file} /> : <FullView file={file} />}
    </div>
  );
}

/** The honest empty state: a face with no files states the absence in
 *  plain words (never a placeholder, never a fabricated 0). */
export function ArtifactEmpty({ workerFace }: { workerFace: boolean }) {
  return (
    <div className="ap-empty" data-testid="ap-empty">
      {workerFace
        ? "No artifact observations for this worker."
        : "No artifact observations for this run."}
    </div>
  );
}

/** The page (ONE parameterized component): a worker face when
 *  `workerId` is present, the run-level face when it is absent. It
 *  fetches the face, holds the selected-file + Diff|Full state, and
 *  composes the pure units above. The fetch / state wiring is the thin
 *  mount; the rendering is the units (the house pattern). */
export default function Artifacts({ datasourceEndpoint, runId, workerId, invalidateSignal }: {
  datasourceEndpoint?: string;
  runId: string;
  workerId?: string;
  invalidateSignal?: number;
}) {
  const datasources = useDatasourceEntries(datasourceEndpoint);
  const ds = datasources[0];
  const [face, setFace] = useState<ArtifactFace | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState(0);
  const [view, setView] = useState<"diff" | "full">(toggleState().view);

  const load = useCallback(async () => {
    if (!ds) return;
    try {
      const next = workerId
        ? await getWorkerArtifacts(ds, runId, workerId)
        : await getRunArtifacts(ds, runId);
      setFace(next);
      setError(null);
      setSelected(0);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, [ds, runId, workerId]);

  // fetch on mount + refetch when the face's inputs change (ds/runId/
  // workerId via `load`) or the SSE tick bumps `invalidateSignal` (the
  // house live-refetch pattern; the artifacts face is a point-in-time
  // read, so a changed signal simply re-reads it).
  useEffect(() => { void load(); }, [load, invalidateSignal]);

  // Resizable split: the file list and the content pane share the
  // `.ap-layout` grid; the middle resizer drags the `--ap-left` column.
  const [leftWidth, setLeftWidth] = useState(340);
  const dragRef = useRef<{ startX: number; startWidth: number } | null>(null);
  const onResizerDown = useCallback((e: ReactPointerEvent) => {
    e.preventDefault();
    dragRef.current = { startX: e.clientX, startWidth: leftWidth };
    const onMove = (ev: PointerEvent) => {
      if (!dragRef.current) return;
      const next = dragRef.current.startWidth
        + (ev.clientX - dragRef.current.startX);
      setLeftWidth(Math.max(180, Math.min(720, next)));
    };
    const onUp = () => {
      dragRef.current = null;
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  }, [leftWidth]);

  if (!ds) {
    return <div className="p-4 text-ink-soft">{NO_DATASOURCE_TEXT}</div>;
  }
  if (error) {
    return <div className="p-4"><ErrorPanel message={error} onRetry={() => void load()} /></div>;
  }
  if (!face) {
    return <div className="p-4 text-ink-soft" data-testid="ap-loading">Loading…</div>;
  }

  const workerFace = workerId !== undefined;
  // The STAGE GROUPING (the run route's additive carrier): the flat
  // array `selected` indexes becomes the CONCATENATION of the groups'
  // files (in group order), so every group's tree keeps addressing the
  // same array. No groups -> the face's own `files` IS the flat array
  // (the worker face is one group by construction, so it never groups).
  const groups = workerFace ? undefined : face.stages;
  const files = groups ? groups.flatMap((g) => g.files) : face.files;
  const sel = files.length > 0 ? files[Math.min(selected, files.length - 1)] : undefined;

  return (
    <div className="ap-page p-4" data-testid="artifacts-page">
      <a href={`#/run/${encodeURIComponent(runId)}`} className="ap-backlink">
        ← Run detail
      </a>
      <div className="ap-pagehead">
        <h1>{workerFace ? "Worker artifacts" : "Run artifacts"}</h1>
        <span className="ap-chip ap-chip-id">
          <span className="font-mono">{workerFace ? workerId : runId}</span>
        </span>
        <div className="ap-sub">
          {workerFace ? `Run ${runId}` : "Main agent"}
        </div>
      </div>
      <ArtifactSummary files={files} />
      {files.length === 0 ? (
        <ArtifactEmpty workerFace={workerFace} />
      ) : (
        <div className="ap-layout" style={{ "--ap-left": `${leftWidth}px` } as CSSProperties}>
          <ArtifactFileList files={files} groups={groups}
                             selected={selected} onSelect={setSelected} />
          {sel && (
            <Fragment>
              <div
                className="ap-resizer"
                role="separator"
                aria-orientation="vertical"
                aria-label="Resize file list and content panes"
                onPointerDown={onResizerDown}
              />
              <ArtifactDiffPane file={sel} view={view} onView={setView} />
            </Fragment>
          )}
        </div>
      )}
    </div>
  );
}
