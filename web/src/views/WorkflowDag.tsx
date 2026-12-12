// WorkflowDag — v0.0.11 K5 (§4b/§4c): the DAG carrier. Renders the
// ui_plan generated from data (declared graph + observation join +
// declared hint slots); NO face is keyed on a run's identity — the
// component reads the plan ONLY (the projector's structural
// enforcement: there is no name to branch on).
//
// Layout: layered rows = longest-path levels over the DECLARED edges
// (a forward DAG by the L2 register law — no cycles); observed-only
// phases (no declared node) ride a trailing row — declared structure
// first, extra observed facts after, never interleaved by guesswork.
//
// Visual faces (graphics legs): every node carries a status DOT (the
// hue channel) beside its status WORD (the text channel) — the
// dual-coding law; absence is a SHAPE (a hollow ring for `Not
// observed`), never a color claim. Between level rows a connector
// chrome renders the forward flow of the layered layout (a layout
// affordance — the edge list below remains the only edge-fact face).
// The progress face renders a BAR whose fill is the done COUNT ratio
// (never a clock derivation), tinted by the declared tone via the
// rendering contract (toneClass: ok-first/risk-first literals, safe
// fall-through to the default palette).
//
// Wording law (§2:84 + stepsModel): a node with no observation
// renders `Not observed` (the OBSERVATION face's word); a declaration
// slot the profile did not commit renders `Unspecified` (the
// declaration face's word) — the two words are never mixed.
//
// Edges (§4d): an untraversed declared edge is gray-solid; the
// recovery-arc styling rides ONLY an exact (from,to) pair match
// against the order notes (the plan's recovery join — traversal is
// never inferred).
import { Fragment } from "react";
import type { UiPlan, UiPlanNode } from "../uiProjector";
import {
  UNSPECIFIED_TEXT, phaseDotClass, progressPct, stepStatusWord,
  toneClass,
} from "../wfTerms";

/** The four declaration slots in render order (the plan's shape). */
const SLOT_ORDER = ["layout", "lane_by", "tone", "emphasize"] as const;

function slotValue(plan: UiPlan, slot: string): string {
  if (slot === "layout") return plan.layout ?? "";
  if (slot === "lane_by") return plan.laneBy ?? "";
  if (slot === "tone") return plan.tone ?? "";
  return plan.emphasize.join(", ");
}

/** Longest-path layering over the declared edges (forward DAG by L2 —
 *  a cycle is impossible at the register door; the fallback append
 *  keeps the render honest if one ever arrives). */
export function levelRows(nodes: UiPlanNode[], edges: { from: string; to: string }[]): string[][] {
  const ids = nodes.map((n) => n.id);
  const preds = new Map<string, string[]>(ids.map((id) => [id, []]));
  for (const e of edges) {
    if (preds.has(e.to)) preds.get(e.to)!.push(e.from);
  }
  const level = new Map<string, number>(ids.map((id) => [id, 0]));
  // Kahn order over in-degree; relax longest-path levels.
  const indeg = new Map<string, number>(ids.map((id) => [id, 0]));
  for (const e of edges) {
    if (indeg.has(e.to)) indeg.set(e.to, indeg.get(e.to)! + 1);
  }
  const queue = ids.filter((id) => (indeg.get(id) ?? 0) === 0);
  const order: string[] = [];
  const done = new Set<string>();
  while (queue.length > 0) {
    const n = queue.shift()!;
    if (done.has(n)) continue;
    done.add(n);
    order.push(n);
    for (const [id, ps] of preds) {
      if (!ps.includes(n)) continue;
      level.set(id, Math.max(level.get(id) ?? 0, (level.get(n) ?? 0) + 1));
      indeg.set(id, (indeg.get(id) ?? 1) - 1);
      if ((indeg.get(id) ?? 0) === 0 && !done.has(id)) queue.push(id);
    }
  }
  for (const id of ids) if (!done.has(id)) order.push(id);
  const maxLevel = order.reduce((m, id) => Math.max(m, level.get(id) ?? 0), 0);
  const rows: string[][] = Array.from({ length: maxLevel + 1 }, () => []);
  for (const id of order) rows[level.get(id) ?? 0].push(id);
  return rows;
}

export default function WorkflowDag({ plan }: { plan: UiPlan }) {
  const observedOnly = plan.nodes.filter((n) => !n.declared);
  const rows = levelRows(plan.nodes, plan.edges);
  const byId = new Map(plan.nodes.map((n) => [n.id, n]));
  const tone = toneClass(plan.tone);
  const pct = progressPct(plan.progress);
  return (
    <div className={`wf-plan${tone ? ` ${tone}` : ""}`} data-testid="wf-dag">
      {/* declaration-face chips: the plan's unspecified list drives
          the Unspecified face (§2:84 — never 無/blank, never the
          observation word); declared slots render their values */}
      <div className="wf-plan-hints" data-testid="wf-plan-hints">
        {SLOT_ORDER.map((slot) => {
          const isUnspecified = plan.unspecified.includes(slot);
          return (
            <span key={slot}
                  className={isUnspecified ? "chip wf-plan-unspecified" : "chip"}
                  title={slot}>
              {slot}: {isUnspecified ? UNSPECIFIED_TEXT : slotValue(plan, slot)}
            </span>
          );
        })}
      </div>
      {/* layered declared structure + trailing observed facts */}
      <div className="wf-plan-levels">
        {rows.map((row, i) => (
          <Fragment key={i}>
            {i > 0 && <div className="wf-plan-conn" aria-hidden="true" />}
            <div className="wf-plan-level">
              {row.map((id) => {
                const n = byId.get(id)!;
                return (
                  <span key={id}
                        className={n.emphasized ? "chip wf-plan-emph" : "chip"}
                        data-declared={n.declared ? "true" : "false"}
                        title={n.id}>
                    <span className={`wf-dot ${phaseDotClass(n.status)}`}
                          aria-hidden="true" />
                    <span className="font-mono">{n.label ?? n.id}</span>
                    <span>{stepStatusWord(n.status ?? "unobserved")}</span>
                  </span>
                );
              })}
            </div>
          </Fragment>
        ))}
        {observedOnly.length > 0 && (
          <div className="wf-plan-level wf-plan-observed" data-testid="wf-plan-observed">
            {observedOnly.map((n) => (
              <span key={n.id} className="chip" data-declared="false"
                    title={n.id}>
                <span className={`wf-dot ${phaseDotClass(n.status)}`}
                      aria-hidden="true" />
                <span className="font-mono">{n.label ?? n.id}</span>
                <span>{stepStatusWord(n.status ?? "unobserved")}</span>
              </span>
            ))}
          </div>
        )}
      </div>
      {/* declared edges: gray-solid untraversed; recovery rides the
          exact pair join ONLY (§4d) */}
      {plan.edges.length > 0 && (
        <div className="wf-plan-edges">
          {plan.edges.map((e, i) => (
            <span key={i}
                  className={e.recovery ? "wf-plan-edge wf-plan-edge-recovery" : "wf-plan-edge"}
                  title={e.on ? `on: ${e.on}` : undefined}>
              <span className="font-mono">{e.from}</span> → <span className="font-mono">{e.to}</span>
              {" "}({e.kind}{e.recovery ? ", recovery observed" : ""})
            </span>
          ))}
        </div>
      )}
      {/* the progress face: the done COUNT ratio as a bar fill (a count
          ratio, never a duration) + the stated facts; null progress
          (nothing observed) renders no bar — absence is stated */}
      {plan.progress && pct !== null && (
        <div className="wf-plan-progress" data-testid="wf-plan-progress">
          <div className="wf-bar" aria-hidden="true">
            <div className="wf-bar-fill" style={{ width: `${pct}%` }} />
          </div>
          <span>{plan.progress.done}/{plan.progress.total} phases completed</span>
        </div>
      )}
    </div>
  );
}
