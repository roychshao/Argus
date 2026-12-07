// TaskHierarchy — v0.0.9 H2 the fact-gated Task Hierarchy face (instruction
// 2026-12-06 §2.3; generic-face audit amendment F-1: this section mounts on
// the `tasks` KEY — a FACT gate that fires on EVERY methodology, recognized
// or unrecognized — never under the rail/steps branch).
//
// WHAT IT RENDERS, and only this:
//  * the containment TREE the wire recorded (parent rows, children indented,
//    a distinct "contained in" connector label + rail glyph — containment is
//    a separate concept from dependency, §2.2);
//  * a standing "Dependencies: Not observed" statement — the event model
//    carries no dependency carrier, so nothing here may ever draw one;
//  * per row: title (source-stated, wraps safely; absent == stated absence),
//    status (dot + WORD, existing vocabulary — interrupted/timed_out never
//    folded), worker chip (absent == "worker Not observed", never a guess),
//    timing over OBSERVED evidence stamps only (unmeasured == stated, not 0);
//  * unresolved parent references SHOWN with the verbatim recorded ref,
//    cycle/conflict rows kept visible with a restrained data-quality note —
//    §2.2: facts preserved, never silently repaired;
//  * expand a row -> the provenance piece set: every carrying event (seq,
//    canonical id, clock, raw:// pointer + copy) and each edge's basis line.
//
// Progressive disclosure keeps the density budget: the tree collapses per
// subtree and the visible face is chosen by CSS CONTAINER BANDS, never by
// state — v0.0.10 M4 (owner ruling 2026-12-07 "把tree選項直接拿掉就好了"):
// the Tree|List toggle was a MISLEADING AFFORDANCE and is removed; the
// nested containment rows are THE face on wide containers, and the compact
// TABLE (§2.3 "list/table alternative") stays permanently rendered as the
// narrow companion (the lanes-face pattern: both DOM faces always exist,
// theme.css bands flip visibility, zero JS width/state branching). The
// primary face IS the nested row list, so the narrow face is readable rows
// with zero horizontal overflow (§5.3: dense hierarchy degrades to flat
// labelled rows — no miniature graph is even attempted).
import { useState, type CSSProperties } from "react";
import type { RunDetail, TaskContainmentEdge, TaskNode } from "../api";
import type { TaskBranch, TaskTreeView } from "../tasksModel";
import {
  ANOMALY_COPY, CONTAINMENT_LABEL, TASK_CONFLICT_NOTE_TEXT,
  TASK_CYCLE_NOTE_TEXT, TASK_DEPENDENCY_TEXT, TASK_NO_DATA_TEXT,
  TASK_NO_HIERARCHY_TEXT, TASK_TITLE_ABSENT_TEXT, TASK_WORKER_ABSENT_TEXT,
  buildTaskTree, edgeTargetText, fmtDuration, isDuplicateNode,
  taskStatusView, taskTiming,
} from "../tasksModel";
import { shortId } from "../evidence";
import { fullValueTitle } from "../truncate";
import { Badge, Button, CopyButton, fmtTime } from "./shared";

// Evidence provenance block — the §2.2 piece set, verbatim fields only.
function ProvenanceList({ evidence, label }:
  { evidence: { event_id: string; seq: number; occurred_at?: string | null;
                worker_id?: string; raw_ref?: string }[]; label: string }) {
  return (
    <div className="mt-2" data-testid="task-provenance">
      <p className="ds-kpi-label">{label} — {evidence.length} {evidence.length === 1 ? "event" : "events"}</p>
      <ul className="th-ev list-none m-0 p-0">
        {evidence.map((e, i) => (
          <li key={`${e.event_id}:${i}`} className="th-evrow">
            <span className="ds-mono shrink-0 min-w-[88px]">canonical #{e.seq}</span>
            <span className="font-mono text-ink truncate-1 min-w-0" title={e.event_id}>
              {shortId(e.event_id)}
            </span>
            <span className="text-ink-soft shrink-0">
              {typeof e.occurred_at === "string" ? fmtTime(e.occurred_at) : "clock not provided"}
            </span>
            {e.raw_ref && (
              <span className="flex items-center gap-1 min-w-0">
                <code className="font-mono text-ink truncate-1 max-w-[220px]" title={e.raw_ref}>{e.raw_ref}</code>
                <CopyButton text={e.raw_ref} />
              </span>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

function EdgeLines({ edges, byId }:
  { edges: TaskContainmentEdge[]; byId: Map<string, TaskNode> }) {
  if (edges.length === 0) return null;
  return (
    <ul className="th-edges list-none m-0 p-0" data-testid="task-edges">
      {edges.map((e, i) => (
        <li key={`${e.child_task_id}:${e.parent_ref}:${i}`}
            className="th-edgerow text-xs min-w-0">
          <span aria-hidden className={`w-2 h-2 shrink-0 rounded-full ${e.parent_target_kind === "task" ? "bg-info" : "bg-warning"}`} />
          <span className="font-semibold text-ink">containment:</span>
          <span className="text-ink">{edgeTargetText(e, byId)}</span>
          <span className="text-ink-soft break-words min-w-0" title={e.basis}>· {e.basis}</span>
        </li>
      ))}
    </ul>
  );
}

function TaskBadge({ node }: { node: TaskNode }) {
  const s = taskStatusView(node.status);
  return (
    <Badge tone={s.tone} pulse={s.pulse} title={`task status: ${node.status}`}>
      {s.label}
    </Badge>
  );
}

function TaskRowMeta({ node }: { node: TaskNode }) {
  const t = taskTiming(node);
  return (
    <>
      {node.worker_id ? (
        <span className="chip font-mono max-w-full" title={`worker session: ${node.worker_id}`}>
          <span className="truncate-1">{shortId(node.worker_id)}</span>
        </span>
      ) : (
        <span className="text-xs text-ink-soft">{TASK_WORKER_ABSENT_TEXT}</span>
      )}
      <span className="text-xs text-ink-soft break-words min-w-0" data-testid="task-timing">
        {t.durationMs === null
          ? (t.start ? `start ${fmtTime(t.start)} · ${fmtDuration(null)}` : fmtDuration(null))
          : `${fmtTime(t.start)} → ${fmtTime(t.end)} · ${fmtDuration(t.durationMs)}`}
      </span>
    </>
  );
}

function TreeNode({ branch, tree, collapsed, onToggle }:
  { branch: TaskBranch; tree: TaskTreeView; collapsed: Set<string>;
    onToggle: (id: string) => void }) {
  const [open, setOpen] = useState(false);
  const hasKids = branch.children.length > 0;
  const kidsHidden = hasKids && collapsed.has(branch.node.task_id);
  const { node } = branch;
  const title = node.title?.trim() ? node.title : null;
  return (
    <li className="th-node min-w-0" data-testid="task-node"
        style={{ "--th-depth": String(branch.depth) } as CSSProperties}>
      <div className="th-line min-w-0">
        {branch.edge && (
          <span aria-hidden className="th-rail" title={CONTAINMENT_LABEL}>└</span>
        )}
        {hasKids && (
          <Button variant="ghost" className="th-btn th-toggle px-1 text-xs"
                  aria-expanded={!kidsHidden} data-testid="task-subtree-toggle"
                  onClick={() => onToggle(node.task_id)}
                  aria-label={`${kidsHidden ? "Expand" : "Collapse"} ${branch.children.length} child task rows`}>
            {kidsHidden ? "▸" : "▾"}
          </Button>
        )}
        <button type="button" onClick={() => setOpen((v) => !v)}
                aria-expanded={open} data-testid="task-row"
                className="th-btn th-row min-w-0 flex-1 text-left">
          <span className="th-title min-w-0 break-words">
            {title ?? <span className="text-ink-soft">{TASK_TITLE_ABSENT_TEXT}</span>}
          </span>
          <span className="font-mono text-xs text-ink-soft truncate-1 max-w-[45%]"
                title={fullValueTitle(node.task_id)}>{node.task_id}</span>
          <TaskBadge node={node} />
          {isDuplicateNode(node) && (
            <span className="text-xs text-ink" title={ANOMALY_COPY.duplicate_task_identifier}>
              <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-warning mr-1" />
              duplicate task fact
            </span>
          )}
          <TaskRowMeta node={node} />
          <span className="ml-auto text-xs text-ink-soft shrink-0" aria-hidden>{open ? "▾" : "▸"}</span>
        </button>
      </div>
      <div className="th-body min-w-0">
        {branch.cycle && (
          <p className="th-flag text-xs" data-testid="task-cycle-flag">
            <span aria-hidden className="w-2 h-2 rounded-full bg-warning inline-block mr-1.5" />
            {TASK_CYCLE_NOTE_TEXT}
          </p>
        )}
        {branch.edges.length > 1 && (
          <p className="th-flag text-xs" data-testid="task-conflict-flag">
            <span aria-hidden className="w-2 h-2 rounded-full bg-warning inline-block mr-1.5" />
            {TASK_CONFLICT_NOTE_TEXT}
          </p>
        )}
        {/* an edge the layout could NOT nest (run_root, unresolved, or a
            conflict pair) rides the row VISIBLE by default — the missing/
            ambiguous target is never hidden behind a disclosure (§2.3) */}
        {!branch.edge && <EdgeLines edges={branch.edges} byId={tree.byId} />}
        {open && (
          <>
            {branch.edge && <EdgeLines edges={branch.edges} byId={tree.byId} />}
            <ProvenanceList evidence={node.evidence} label="task evidence" />
          </>
        )}
        {hasKids && !kidsHidden && (
          <ul className="th-list list-none m-0 p-0" aria-label="Child tasks">
            {branch.children.map((c) => (
              <TreeNode key={c.node.task_id} branch={c} tree={tree}
                        collapsed={collapsed} onToggle={onToggle} />
            ))}
          </ul>
        )}
      </div>
    </li>
  );
}

function TaskTable({ tree }: { tree: TaskTreeView }) {
  // M4: this face is ALWAYS rendered — hidden on wide containers, it is the
  // narrow-band companion (see the .th-list-face bands in theme.css).
  return (
    <div className="th-list-face overflow-x-auto">
      <table className="ds-table th-table" data-testid="task-list-table">
        <thead>
          <tr>
            <th>Task</th><th>Status</th><th>Containment recorded</th>
            <th>Worker</th><th>Timing</th>
          </tr>
        </thead>
        <tbody>
          {tree.rows.map(({ node, edges, cycle }) => {
            const t = taskTiming(node);
            return (
              <tr key={node.task_id} data-testid="task-list-row">
                <td data-label="Task" className="min-w-0">
                  <span className="th-title break-words clamp-2">{node.title?.trim() ? node.title : TASK_TITLE_ABSENT_TEXT}</span>
                  <span className="font-mono text-xs text-ink-soft truncate-1 block" title={node.task_id}>{node.task_id}</span>
                </td>
                <td data-label="Status"><TaskBadge node={node} /></td>
                <td data-label="Containment" className="text-xs min-w-0">
                  {cycle && <span className="th-flag block">{TASK_CYCLE_NOTE_TEXT}</span>}
                  {edges.length === 0
                    ? <span className="text-ink-soft">Not observed — no parent recorded</span>
                    : edges.map((e, i) => (
                        <span key={`${e.parent_ref}:${i}`} className="block min-w-0 break-words" title={`${edgeTargetText(e, tree.byId)} · ${e.basis}`}>
                          {edgeTargetText(e, tree.byId)}
                        </span>
                      ))}
                </td>
                <td data-label="Worker" className="font-mono text-xs">
                  {node.worker_id ? <span title={node.worker_id}>{shortId(node.worker_id)}</span>
                    : <span className="text-ink-soft">Not observed</span>}
                </td>
                <td data-label="Timing" className="ds-mono text-xs">
                  {t.durationMs === null ? <span className="text-ink-soft">{fmtDuration(null)}</span>
                    : <span title={`${fmtTime(t.start)} → ${fmtTime(t.end)}`}>{fmtDuration(t.durationMs)}</span>}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export default function TaskHierarchy({ detail }: { detail: RunDetail }) {
  const tree = buildTaskTree(detail.tasks);
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());
  const toggle = (id: string) => setCollapsed((cur) => {
    const next = new Set(cur);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });

  return (
    <section className="ds-panel rd-rail-block" aria-label="Task hierarchy"
             data-testid="task-hierarchy">
      <div className="flex flex-wrap items-baseline gap-2">
        <h3 className="ds-kpi-label">Task hierarchy — source-recorded facts</h3>
        {tree.observed && (
          <span className="ds-small ml-auto" data-testid="task-counts">
            {tree.nodes.length} task{tree.nodes.length === 1 ? "" : "s"} · {" "}
            {tree.edges.length} containment edge{tree.edges.length === 1 ? "" : "s"} recorded
          </span>
        )}
      </div>

      {!tree.observed && (
        <p className="ds-small" data-testid="task-empty">{TASK_NO_DATA_TEXT}</p>
      )}

      {tree.observed && (
        <>
          {!tree.hierarchyObserved && (
            <p className="text-xs text-ink" data-testid="task-no-hierarchy">
              <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-neutral mr-1.5" />
              {TASK_NO_HIERARCHY_TEXT}
            </p>
          )}
          <p className="text-xs text-ink-soft" data-testid="task-dependency">
            {TASK_DEPENDENCY_TEXT}
          </p>

          {tree.anomalies.length > 0 && (
            <div className="th-anomalies" role="note" data-testid="task-anomalies">
              <p className="ds-kpi-label">Data quality observed in the recorded facts</p>
              <ul className="list-none m-0 p-0 flex flex-col gap-1">
                {tree.anomalies.map((a, i) => (
                  <li key={`${a.type}:${i}`} className="text-xs flex flex-wrap items-center gap-1.5 min-w-0">
                    <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-warning" />
                    <span className="font-mono text-ink truncate-1">{a.type}</span>
                    <span className="text-ink">{ANOMALY_COPY[a.type]}</span>
                    <span className="text-ink-soft break-words min-w-0" title={a.detail}>{a.detail}</span>
                    {a.task_ids.map((id) => (
                      <span key={id} className="chip font-mono max-w-full" title={id}>
                        <span className="truncate-1">{shortId(id)}</span>
                      </span>
                    ))}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* v0.0.10 M4 (owner ruling 2026-12-07): the Tree|List toggle
              group is REMOVED — a mode switch over the same recorded facts
              read as a claim that the two faces differ in content. They do
              not: one face per container band, both faces always in the
              DOM (lanes-face pattern), no interactive affordance. The
              scope sentence keeps its own disclosure line. */}
          <p className="ds-small" data-testid="task-scope-note">
            rows list recorded containment only — no edge is drawn from names, order or proximity
          </p>

          <ul className="th-list th-tree-face list-none m-0 p-0" data-testid="task-tree">
            {tree.branches.map((b) => (
              <TreeNode key={b.node.task_id} branch={b} tree={tree}
                        collapsed={collapsed} onToggle={toggle} />
            ))}
          </ul>
          <TaskTable tree={tree} />
        </>
      )}
    </section>
  );
}
