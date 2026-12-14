// viewsMigration.test.ts — v0.0.3.2 T5 alias retirement regression guard.
// The transitional alias block is GONE from theme.css (design-system.md §5),
// so any alias-class re-introduction would silently render transparent/
// nothing. Two pins: (1) zero alias-class usages across all view/shell
// sources, (2) zero alias CSS vars in theme.css. Plus the Datasources
// four-state honesty labels (design spec §4 T6-3: registered/tested/connected/
// data-received stay distinguishable with dot+text, never fabricated).
import { describe, expect, it } from "vitest";

const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const read = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");

// tailwind utility NAMES that only existed through the retired aliases.
const ALIAS_CLASS =
  /(?:hover:|focus:)?(?:bg|text|border|ring|from|to|via|divide|accent|outline|decoration)-(?:bg|panel-alt|panel|line|primary-hover|primary|orange-accent)\b(?![-\w])/;
// (panel-alt before panel; negative lookahead keeps text-ink-soft etc. safe)

// 12/12 full-cut re-pin: the roster is the SHIPPED view set — the cut views
// (InterpretationPanel / FailureFacets / WorkflowLanes / ReworkSection /
// ArtifactLane / VerificationPanel) left the alias-retirement scan with
// the identification faces (DELETED — zero trace).
const FILES = [
  "views/RunDetail.tsx", "views/Datasources.tsx",
  "views/RunsList.tsx", "views/StatsCards.tsx", "views/shared.tsx", "App.tsx",
  // v0.0.10.3 K5: the PROJECTED carriers + the pure projector
  // (the alias scan must cover them too).
  "views/WorkflowDag.tsx", "views/WorkflowStrip.tsx", "views/WorkflowRail.tsx",
  "uiProjector.ts",
  // v0.0.8 T5: the analytics view joins the alias-retirement roster.
  "views/TrendChart.tsx",
  // v0.0.8 R3: the Dashboard route view.
  "views/Dashboard.tsx",
  // v0.0.9 H2: the fact-gated Task Hierarchy section.
  "views/TaskHierarchy.tsx",
  "views/OverviewBadges.tsx",
];

describe("alias retirement (v0.0.3.2 T5)", () => {
  for (const f of FILES) {
    it(`${f} uses zero alias classes`, () => {
      // comments don't render; strip them before matching (same policy as
      // the hex-zero guard in tokens.test.ts).
      const code = read(f)
        .replace(/\/\*[\s\S]*?\*\//g, "")
        .replace(/(^|[^:])\/\/[^\n]*/g, "$1");
      const m = code.match(new RegExp(ALIAS_CLASS.source, "g"));
      expect(m ?? [], `${f} reintroduced alias classes: ${m?.join(", ")}`).toEqual([]);
    });
  }

  it("theme.css no longer declares the transitional alias vars", () => {
    const css = read("theme.css");
    for (const n of ["bg", "panel", "panel-alt", "line", "primary", "primary-hover", "orange-accent"]) {
      expect(css, `--color-${n} alias survived the retirement`).not.toMatch(
        new RegExp(`--color-${n}(-rgb)?:`),
      );
    }
  });

  it("datasources page states the FOUR connection facts (dot+text badges)", () => {
    const src = read("views/Datasources.tsx");
    for (const label of ["Registered", "Checked", "Not checked yet", "Data received", "Test connection"]) {
      expect(src, `missing four-state label ${label}`).toContain(label);
    }
    // status words flow from the pure model (Online/Offline/Not tested), never reworded
    expect(src).toMatch(/<Badge tone=\{v\.statusTone[^>]*>\{v\.statusLabel\}<\/Badge>/);
    // honest last-received line survives verbatim from the model
    expect(src).toContain("{v.lastReceivedText}");
    expect(src).toContain("{v.datasetsText}");
  });
});
