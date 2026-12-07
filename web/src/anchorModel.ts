// anchorModel.ts — v0.0.10 M5 (owner 12/07 「要」): the ONE pure derivation
// of the RunDetail section-anchor roster. The chip strip under Run Overview
// renders EXACTLY this list, and the list mirrors the zones' real mount
// conditions in views/RunDetail.tsx — so a chip can never point at a
// section that is not on the page (fact gate: absent face = no chip;
// a STATED-empty face is rendered content, so its chip ships).
//   * Execution Timeline / Methodology / Verification — the zone Sections
//     mount whenever the detail page renders; each carries its Section h2
//     id (V2 shipped the hooks — nothing to add).
//   * Artifacts + Raw Events — their fact families mount behind
//     `ds[0] &&` (the lane, the paged stream); with no loaded datasource
//     the zones are empty shells, so BOTH chips drop.
// Labels are the sections' ACCESSIBLE NAMES (Section label text / the
// lane's aria-label) — EN copy law, zero parentheses, title-attribute
// nothing (the label IS the full value). Ids are scroll anchors only —
// never hrefs (F-T4-R1: this app routes on location.hash).
export type SectionAnchor = { id: string; label: string };

/** The facts the zone mounts branch on (same booleans RunDetail computes
 *  at its usage sites — the model derives NOTHING from them beyond the
 *  documented datasource gate). */
export type AnchorZoneFacts = { hasDatasource: boolean };

/** Roster in §5.2 reading order, zone 2 first (zone 1 is the strip's
 *  anchor point — the Run Overview it sits directly under). */
export function sectionAnchors(facts: AnchorZoneFacts): SectionAnchor[] {
  const anchors: SectionAnchor[] = [
    { id: "execution-timeline-heading", label: "Execution Timeline" },
    { id: "methodology-heading", label: "Methodology" },
    { id: "verification-heading", label: "Verification" },
  ];
  if (facts.hasDatasource) {
    anchors.push(
      { id: "artifacts-heading", label: "Artifacts" },
      { id: "raw-events-heading", label: "Raw Events" },
    );
  }
  return anchors;
}
