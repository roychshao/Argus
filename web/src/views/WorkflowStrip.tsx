// WorkflowStrip — v0.0.10.3 K5 (§4b/§4c): the strip carrier. The
// compact horizontal face: the plan's nodes in projection order (the
// declared graph order, observed-only phases trailing) as a strip of
// chips. Renders the plan ONLY — NO face is keyed on a run's identity
// (the projector's structural enforcement: there is no name to branch
// on). Wording law (§2:84): observation-face absence renders
// `No progress reported`; declaration slots the profile did not commit render
// `Unspecified` — the two words are never mixed (the hint row rides
// the same law as the DAG carrier's).
//
// Visual faces (graphics legs): every node carries a status DOT
// beside its status WORD (the dual-coding law; absence is a hollow
// ring, never a color claim) — NO arrow separators: the strip's order
// is the projection order, not a pairwise edge claim (the edge-fact
// faces live in the DAG carrier's edge list). The progress face
// renders a BAR whose fill is the done COUNT ratio (never a clock),
// tinted by the declared tone via the rendering contract (toneClass).
import type { UiPlan } from "../uiProjector";
import {
  UNSPECIFIED_TEXT, phaseDotClass, progressPct, stepStatusWord,
  toneClass,
} from "../wfTerms";

/** The four declaration slots in render order (the plan's shape). */
const SLOT_ORDER = ["layout", "lane_by", "tone", "emphasize"] as const;

export default function WorkflowStrip({ plan }: { plan: UiPlan }) {
  const tone = toneClass(plan.tone);
  const pct = progressPct(plan.progress);
  return (
    <div className={`wf-plan wf-plan-strip${tone ? ` ${tone}` : ""}`}
         data-testid="wf-strip">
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
                data-declared={n.declared ? "true" : "false"}
                title={n.id}>
            <span className={`wf-dot ${phaseDotClass(n.status)}`}
                  aria-hidden="true" />
            <span className="font-mono">{n.label ?? n.id}</span>
            <span>{stepStatusWord(n.status ?? "unobserved")}</span>
          </span>
        ))}
      </div>
      {plan.progress && pct !== null && (
        <div className="wf-plan-progress" data-testid="wf-strip-progress">
          <div className="wf-bar" aria-hidden="true">
            <div className="wf-bar-fill" style={{ width: `${pct}%` }} />
          </div>
          <span>{plan.progress.done}/{plan.progress.total} phases completed</span>
        </div>
      )}
    </div>
  );
}
