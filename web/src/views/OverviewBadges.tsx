// OverviewBadges — 12/12 full-cut REWRITE: the compact badge strip under the
// Run Overview. The post-full-cut badge set is the FACT-only trio:
//   * status   — the run's fold status (dual-coded, shared StatusChip);
//   * tasks    — the fact-gated wire projection observed / not observed
//                (stated absence, never a 0-claim);
//   * profile  — the DECLARED profile chip (id + display prose; K4/K5
//                minimal face). ABSENT == nothing declared -> the chip
//                renders the stated "no declaration" face, never blank.
// The old recognition/outcome/evidence-completeness badges (outcomeModel)
// are CUT with the identification faces — no badge keys on a run's
// identity anymore (Roy 12/12 structural law).
import type { RunDetail } from "../api";
import { Badge } from "./shared";

export default function OverviewBadges({ detail }: { detail: RunDetail }) {
  return (
    <div className="flex flex-wrap gap-2 mt-2" data-testid="overview-badges">
      {detail.tasks ? (
        <Badge tone="info" title="tasks: wire projection observed">
          Tasks observed
        </Badge>
      ) : (
        <Badge tone="neutral" title="tasks: no task fact in this run's stream">
          No task data
        </Badge>
      )}
      {detail.profile_meta ? (
        <Badge tone="muted-purple"
               title={`profile: ${detail.profile_meta.id}`}>
          <span className="font-mono truncate-1">
            {detail.profile_meta.display_name ?? detail.profile_meta.id}
          </span>
        </Badge>
      ) : (
        <Badge tone="neutral" title="profile: no declared profile face on this run">
          No declared profile
        </Badge>
      )}
    </div>
  );
}
