// TaskHierarchy — 12/12 full-cut REWRITE: the fact-gated TASK face, driven
// by the WIRE projection alone (detail.tasks — argus/tasks.py, pure
// fact derivation). The old tasksModel derivation layer (which keyed
// on the evidence grammar / recognition faces) is CUT; this component
// renders the shipped items + containment edges verbatim:
//   * the tree: roots (no parent_ref) with their contained children
//     (containment_edges), each node showing task_id / source_kind /
//     status word / evidence count — the count is the fact, the rows
//     are the drill (folded by default, absent != 0);
//   * anomalies: the wire's data-quality rows verbatim (type + task_ids
//     + detail) — never re-judged here;
//   * NO methodology/fingerprint/evidence-grammar branch exists: the
//     projection is gated by FACTS, not by identification (the audit
//     amendment F-1 law, carried).
import { useState, type ReactNode } from "react";
import type { TaskProjection, TaskNode } from "../api";
import { Badge, fmtTime } from "./shared";

const STATUS_TONE: Record<string, "success" | "error" | "running" | "neutral"> = {
  done: "success", failed: "error", running: "running",
  interrupted: "error", timed_out: "error",
};

function statusTone(status: string): "success" | "error" | "running" | "neutral" {
  return STATUS_TONE[status] ?? "neutral";
}

function TaskRow({ node, depth }: { node: TaskNode; depth: number }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="task-node" style={{ marginLeft: depth * 16 }}
        data-testid={`task-node-${node.task_id}`}>
      <button type="button" className="th-btn th-row w-full"
              onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="font-mono truncate-1" title={node.task_id}>
          {node.task_id}
        </span>
        <Badge tone={statusTone(node.status)} title={`status: ${node.status}`}>
          {node.status}
        </Badge>
        <span className="text-sm text-ink-soft">{node.source_kind}</span>
        <span className="text-sm text-ink-soft">
          {node.evidence.length} evidence
        </span>
      </button>
      {open && (
        <ul className="mt-1 flex flex-col gap-1 text-sm text-ink-soft">
          {node.evidence.map((e) => (
            <li key={e.event_id} className="font-mono truncate-1"
                title={`${e.event_id} @ ${e.occurred_at ?? "—"}`}>
              seq {e.seq} · {e.occurred_at ? fmtTime(e.occurred_at) : "—"} · {e.event_id}
            </li>
          ))}
          {node.evidence.length === 0 && (
            <li>No evidence rows shipped for this node.</li>
          )}
        </ul>
      )}
    </li>
  );
}

export default function TaskHierarchy({ detail }: { detail: TaskProjection }) {
  // children grouped by the edge's parent_task_id (the ONE containment
  // source is the explicit FK carrier — grouping rides the shipped edge,
  // never an inferred name/id join). Edges WITHOUT parent_task_id
  // (run_root / unresolved) leave their child a tree root.
  const childrenOf = new Map<string, TaskNode[]>();
  const byId = new Map(detail.items.map((n) => [n.task_id, n]));
  for (const edge of detail.containment_edges) {
    if (edge.parent_task_id === undefined) continue;
    const child = byId.get(edge.child_task_id);
    if (!child) continue;
    const list = childrenOf.get(edge.parent_task_id) ?? [];
    list.push(child);
    childrenOf.set(edge.parent_task_id, list);
  }
  // roots = nodes no edge claims as a TASK child
  const claimed = new Set(detail.containment_edges
    .filter((e) => e.parent_task_id !== undefined)
    .map((e) => e.child_task_id));
  const roots = detail.items.filter((n) => !claimed.has(n.task_id));
  const render = (node: TaskNode, depth: number): ReactNode => (
    <TaskRow key={node.task_id} node={node} depth={depth} />
  );
  return (
    <div data-testid="task-hierarchy">
      <ul className="flex flex-col gap-1">
        {roots.map((n) => (
          <li key={n.task_id}>
            {render(n, 0)}
            {(childrenOf.get(n.task_id) ?? []).map((c) => (
              <ul key={c.task_id}>{render(c, 1)}</ul>
            ))}
          </li>
        ))}
        {detail.items.length === 0 && (
          <li className="text-ink-soft">No task nodes shipped (empty list never
            renders as a tree).</li>
        )}
      </ul>
      {detail.anomalies && detail.anomalies.length > 0 && (
        <div className="mt-2" data-testid="task-anomalies">
          <p className="text-sm font-semibold">Data-quality anomalies</p>
          <ul className="flex flex-col gap-1 text-sm">
            {detail.anomalies.map((a, i) => (
              <li key={`${a.type}-${i}`} className="font-mono truncate-1"
                  title={`${a.type}: ${a.task_ids.join(", ")}${a.detail ? ` — ${a.detail}` : ""}`}>
                {a.type} · {a.task_ids.join(", ")}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
