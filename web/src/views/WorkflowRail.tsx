// WorkflowRail — v0.0.10.3 K5 (§4b/§4c): the RAIL carrier — the GENERIC
// projected face. Renders the ui_plan's nodes in projection order (the
// descriptor's declaration order; observed-only phases trail) as an
// ordered rail with their joined status words, the declaration-slot
// chips (§2:84 Unspecified law), and the progress facts. NO face is
// keyed on a run's identity — the component reads the plan ONLY (the
// projector's structural enforcement: there is no name to branch on).
// The rail is the observation-face default: a run whose profile
// declares no layout lands here and renders from the declared data
// alone.
//
// Visual faces (graphics legs): the rail is an ordered LIST — the
// connector line under the node column is the ORDER semantics made
// visible (CSS), and every node carries a status DOT beside its status
// WORD (the dual-coding law; absence is a hollow ring, never a color
// claim). The progress face renders a BAR whose fill is the done COUNT
// ratio (never a clock), tinted by the declared tone via the
// rendering contract (toneClass).
import type { UiPlan } from "../uiProjector";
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

export default function WorkflowRail({ plan }: { plan: UiPlan }) {
  const tone = toneClass(plan.tone);
  const pct = progressPct(plan.progress);
  return (
    <div className={`wf-plan wf-plan-rail${tone ? ` ${tone}` : ""}`}
         data-testid="wf-rail">
      {/* declaration-face chips: the plan's unspecified list drives the
          Unspecified face (§2:84 — never a CJK "none"/blank, never the
          observation word) */}
      <div className="wf-plan-hints" data-testid="wf-rail-hints">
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
      {/* the rail: ordered by projection (order IS the edge semantics
          of the rail face — no arc layer needed) */}
      <ol className="wf-rail-nodes">
        {plan.nodes.map((n) => (
          <li key={n.id}
              className={n.emphasized ? "chip wf-plan-emph" : "chip"}
              data-declared={n.declared ? "true" : "false"}
              title={n.id}>
            <span className={`wf-dot ${phaseDotClass(n.status)}`}
                  aria-hidden="true" />
            <span className="font-mono">{n.label ?? n.id}</span>
            <span>{stepStatusWord(n.status ?? "unobserved")}</span>
          </li>
        ))}
      </ol>
      {plan.progress && pct !== null && (
        <div className="wf-plan-progress" data-testid="wf-rail-progress">
          <div className="wf-bar" aria-hidden="true">
            <div className="wf-bar-fill" style={{ width: `${pct}%` }} />
          </div>
          <span>{plan.progress.done}/{plan.progress.total} phases completed</span>
        </div>
      )}
    </div>
  );
}
