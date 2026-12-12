// WorkflowStrip — v0.0.11 K5 (§4b/§4c): the strip carrier. The
// compact horizontal face: the plan's nodes in projection order (the
// declared graph order, observed-only phases trailing) as a strip of
// chips. Renders the plan ONLY — NO face is keyed on a run's identity
// (the projector's structural enforcement: there is no name to branch
// on). Wording law (§2:84): observation-face absence renders
// `Not observed`; declaration slots the profile did not commit render
// `Unspecified` — the two words are never mixed (the hint row rides
// the same law as the DAG carrier's).
import type { UiPlan } from "../uiProjector";
import { UNSPECIFIED_TEXT, stepStatusWord } from "../stepsModel";

/** The four declaration slots in render order (the plan's shape). */
const SLOT_ORDER = ["layout", "lane_by", "tone", "emphasize"] as const;

export default function WorkflowStrip({ plan }: { plan: UiPlan }) {
  return (
    <div className="wf-plan wf-plan-strip" data-testid="wf-strip">
      <div className="wf-plan-hints" data-testid="wf-strip-hints">
        {SLOT_ORDER.map((slot) => {
          const isUnspecified = plan.unspecified.includes(slot);
          const value = slot === "layout" ? plan.layout
            : slot === "lane_by" ? plan.laneBy
            : slot === "tone" ? plan.tone
            : plan.emphasize.join(", ");
          return (
            <span key={slot}
                  className={isUnspecified ? "chip wf-plan-unspecified" : "chip"}
                  title={slot}>
              {slot}: {isUnspecified ? UNSPECIFIED_TEXT : value}
            </span>
          );
        })}
      </div>
      <div className="wf-strip-nodes">
        {plan.nodes.map((n) => (
          <span key={n.id}
                className={n.emphasized ? "chip wf-plan-emph" : "chip"}
                data-declared={n.declared ? "true" : "false"}>
            <span className="font-mono">{n.id}</span>{" "}
            {stepStatusWord(n.status ?? "unobserved")}
          </span>
        ))}
      </div>
      {plan.progress && (
        <div className="wf-plan-progress" data-testid="wf-strip-progress">
          {plan.progress.done}/{plan.progress.total} phases completed
        </div>
      )}
    </div>
  );
}
