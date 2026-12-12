// WorkflowRail — v0.0.11 K5 (§4b/§4c): the RAIL carrier — the GENERIC
// projected face. Renders the ui_plan's nodes in projection order (the
// descriptor's declaration order; observed-only phases trail) as an
// ordered rail of chips with their joined status words, the
// declaration-slot chips (§2:84 Unspecified law), and the progress
// facts. NO face is keyed on a run's identity — the component reads
// the plan ONLY (the projector's structural enforcement: there is no
// name to branch on). The rail is the observation-face default: a run
// whose profile declares no layout lands here and renders from the
// declared data alone.
import type { UiPlan } from "../uiProjector";
import { UNSPECIFIED_TEXT, stepStatusWord } from "../stepsModel";

/** The four declaration slots in render order (the plan's shape). */
const SLOT_ORDER = ["layout", "lane_by", "tone", "emphasize"] as const;

function slotValue(plan: UiPlan, slot: string): string {
  if (slot === "layout") return plan.layout ?? "";
  if (slot === "lane_by") return plan.laneBy ?? "";
  if (slot === "tone") return plan.tone ?? "";
  return plan.emphasize.join(", ");
}

export default function WorkflowRail({ plan }: { plan: UiPlan }) {
  return (
    <div className="wf-plan wf-plan-rail" data-testid="wf-rail">
      {/* declaration-face chips: the plan's unspecified list drives the
          Unspecified face (§2:84 — never 無/blank, never the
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
              data-declared={n.declared ? "true" : "false"}>
            <span className="font-mono">{n.id}</span>{" "}
            {stepStatusWord(n.status ?? "unobserved")}
          </li>
        ))}
      </ol>
      {plan.progress && (
        <div className="wf-plan-progress" data-testid="wf-rail-progress">
          {plan.progress.done}/{plan.progress.total} phases completed
        </div>
      )}
    </div>
  );
}
