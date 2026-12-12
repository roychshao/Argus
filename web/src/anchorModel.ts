// anchorModel.ts — 12/12 全砍 REWRITE: the ONE pure derivation of the
// RunDetail section-anchor roster. The chip strip under Run Overview
// renders EXACTLY this list, and the list mirrors the zones' real mount
// conditions in views/RunDetail.tsx — so a chip can never point at a
// section that is not on the page (fact gate: absent face = no chip;
// a STATED-empty face is rendered content, so its chip ships).
//   * Workflow / Tasks / Stages — the DECLARED + fact-gated zones: each
//     renders its honest empty sentence when the face is absent, so
//     their chips ALWAYS ship (stated-empty == rendered content).
//   * Raw Events — the paged fact stream mounts behind the datasource
//     gate (`ds[0] &&`); with no loaded datasource the zone is an empty
//     shell, so its chip drops.
// Labels are the sections' ACCESSIBLE NAMES (Section label text) — EN
// copy law, zero parentheses, title-attribute nothing (the label IS the
// full value). Ids are scroll anchors only — never hrefs (F-T4-R1: this
// app routes on location.hash).
export type SectionAnchor = { id: string; label: string };

/** The facts the zone mounts branch on (same booleans RunDetail computes
 *  at its usage sites — the model derives NOTHING from them beyond the
 *  documented datasource gate). */
export type AnchorZoneFacts = { hasDatasource: boolean };

/** Roster in reading order, zone 2 first (zone 1 is the strip's anchor
 *  point — the Run Overview it sits directly under). */
export function sectionAnchors(facts: AnchorZoneFacts): SectionAnchor[] {
  const anchors: SectionAnchor[] = [
    { id: "workflow-heading", label: "Workflow" },
    { id: "tasks-heading", label: "Tasks" },
    { id: "stages-heading", label: "Stages" },
  ];
  if (facts.hasDatasource) {
    anchors.push({ id: "raw-events-heading", label: "Raw Events" });
  }
  return anchors;
}
