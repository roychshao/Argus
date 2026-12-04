// OverviewBadges — v0.0.7.1 T4 zone-1 four-badge strip (owner brief §6:
// Run Overview must show Run 狀態／方法論辨識狀態／Outcome 狀態／證據
// 完整度 and NEVER a single green success badge; Review Focus 5: the four
// states are independent, mutually non-overwriting). All derivation is
// PURE (../outcomeModel.ts) — this component renders the four cells
// verbatim: zero rollup logic lives here (pin-tested), each cell titles
// the ONE source field it reads, and the completeness cell lists its
// rule IDs (R12 — words + IDs, never a percentage).
//
// Layout: a 4-column grid >=768px, 2x2 below (theme.css .ov-badges, CSS
// media query only — zero JS width branching); cells are static, touch
// law applies to the interactive parts elsewhere. Truncation: single
// layer (.truncate-1 + full value on title — 截斷只准一層 law).
import type { RunDetail as RunDetailData } from "../api";
import { overviewBadges } from "../outcomeModel";
import { Badge } from "./shared";

export default function OverviewBadges({ detail, ruleHits }:
  { detail: RunDetailData; ruleHits?: number }) {
  const badges = overviewBadges(detail, { ruleHits });
  return (
    <div data-testid="overview-badges" className="ov-badges" aria-label="Four-badge overview status">
      {badges.map((b) => (
        <div key={b.key} data-testid={`badge-${b.key}`} className="ov-cell" title={b.source}>
          <p className="ov-cap">{b.caption}</p>
          <Badge tone={b.tone} title={`${b.source}${b.note ? ` · ${b.note}` : ""}`}>
            <span className="font-mono truncate-1">{b.value}</span>
          </Badge>
          {b.note && (
            <p className="ov-note truncate-1" title={b.note}>{b.note}</p>
          )}
        </div>
      ))}
    </div>
  );
}
