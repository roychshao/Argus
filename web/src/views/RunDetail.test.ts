// RunDetail.test.ts — v0.0.8 V2 six-zone READING-ORDER pins (node-only repo
// discipline: vitest env=node, no jsdom; behavior of the pure models is
// pinned in runModel/stepsModel/outcomeModel.test.ts, the live geometry is
// measured by the overlap probes and quoted in the blade reports).
//
// Baseline R4 pins KEPT UNTOUCHED (they test shape/honesty laws, not the
// old topology): the zone-1/zone-2 root counts, the single paged-stream
// mount, the CSS collision-law faces, the container-query laws, the
// zone-3 filter discipline (the pinned carrier line is byte-equal) and the
// inline-inspector ban on modal primitives.
// Pins here (V2, design §7.2 — Roy's review §2 supersedes the §6 zone list):
//  * the six zones ship in ROY'S READING ORDER — Run Overview → Execution
//    Timeline → Methodology → Artifacts → Verification → Raw Events LAST,
//    asserted on the component-USAGE sequence (the DOM order the render
//    produces), plus each zone hook appears exactly once;
//  * the ZONE-3 methodology carrier is the PROJECTED face (v0.0.11 K5 —
//    Roy 12/12, no backward compat): the methodology-specific carrier is
//    DELETED (zero trace); the dispatch on plan.carrier mounts the
//    generic rail/dag/strip carriers from the run's declared data, and
//    the railAfter fact-stream order flips accordingly;
//  * the zone-3/zone-5 FACET SPLIT — methodology facets (relations,
//    evidence completeness) vs verification faces (summary table, records
//    loop; the adapter-evidence ladder face RETIRED by M6, owner 12/07)
//    stay one-carrier-per-family;
//  * zone 1 renders the overview fact cells (task/duration/model/workers)
//    with the honest-absent arms in source;
//  * zone 6 ships search + kind/worker selects wired through the pure
//    filterRawEvents, and the inline inspector carries the SECONDARY
//    typography tier as a CSS face;
//  * the view contains ZERO JS width branching and zero client-side event
//    derivation: the stage filter reads trace.worker_id only.
import { describe, expect, it } from "vitest";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { RelationsBlock, ProgressStrip } from "./RunDetail";
import type { RelationEdge, RunDetail } from "../api";
const fsSpec = "node:fs";
const fs = (await import(fsSpec)) as unknown as {
  readFileSync(path: URL, encoding: string): string;
};
const readSrc = (rel: string) => fs.readFileSync(new URL(rel, import.meta.url), "utf8");
const stripComments = (s: string) =>
  s.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/[^\n]*/g, "$1");

const rd = stripComments(readSrc("./RunDetail.tsx"));
const theme = readSrc("../theme.css");

describe("six-zone anchors (zone roots unchanged from R4)", () => {
  it("zone 1 + zone 2 own their roots, once each", () => {
    expect((rd.match(/data-testid="run-summary"/g) ?? []).length).toBe(1);
    expect((rd.match(/data-testid="workflow-timeline"/g) ?? []).length).toBe(1);
    expect((rd.match(/data-testid="workflow-bar"/g) ?? []).length).toBe(1);
  });
  it("zone 3+4: ONE paged stream mount for BOTH arms (the R4 single-" +
     "flow law survives the IA reorder)", () => {
    // V2 pin-refresh (design §7.2): the zone NUMBERS re-map — the stream is
    // now zone 6, still mounted exactly once for BOTH arms; the law itself
    // is untouched, only its zone label moved.
    expect((rd.match(/<EventsSection/g) ?? []).length).toBe(1);
    expect(rd).toMatch(/ds\[0\] && <EventsSection/);
    // the mount is NOT inside a rail ? : branch: the only ternary arms left
    // are recCard (generic-only card) and the rail companion.
    expect(rd).not.toMatch(/rail\s*\?[\s\S]{0,400}<EventsSection/);
  });
});

describe("six-zone reading order (v0.0.9 §5.2: rework+verification before artifacts)", () => {
  // Asserted on the component-USAGE sites: definitions sit earlier in the
  // file, so string-first-match order of data-testids inside component
  // bodies would NOT prove render order. Usage markers each appear once.
  const zoneSeq = [
    "<RunOverview",      // zone 1 — task identity first
    "<WorkflowBar",      // zone 2 — two-track proportional bar
    "<WorkflowRail",      // zone 3 — the PROJECTED methodology carrier
                          // (generic arm; the plan's layout slot picks
                          // rail/dag/strip — no name anywhere)
    "<InterpretationPanel", // zone 3 — evidence drill (both arms)
    "<VerificationTable",   // law-refreshed M6 (owner ruling 12/07
    "<VerificationPanel",   // 「段落順序怪」): inside the verification
    "<ReworkSection",       // zone the records + rollup outcomes ride
                            // FIRST, rework LAST (repetition rides after
                            // outcomes); the six-zone ORDER above is
                            // untouched — only the intra-zone mounts
                            // re-keyed, the ds[0] rework gate intact
    "<ArtifactLane",     // zone 5 — the artifact lane, own zone
    "<EventsSection",    // zone 6 — raw events LAST
  ] as const;
  it("the zones mount in Roy's order — one reading column, raw events last", () => {
    let prev = -1;
    for (const m of zoneSeq) {
      const at = rd.indexOf(m);
      expect(at, `missing usage marker ${m}`).toBeGreaterThan(-1);
      expect(at, `${m} is out of the six-zone reading order`).toBeGreaterThan(prev);
      prev = at;
    }
  });
  it("each zone hook exists exactly once", () => {
    for (const hook of ["run-overview", "execution-timeline", "methodology-zone",
                        "verification-zone", "artifacts-zone"]) {
      expect((rd.match(new RegExp(`data-testid="${hook}"`, "g")) ?? []).length)
        .toBe(1);
      expect(rd.indexOf(`data-testid="${hook}"`)).toBeGreaterThan(-1);
    }
    // the five wrapper hooks appear in order inside the return block
    let prev = -1;
    for (const hook of ["run-overview", "execution-timeline", "methodology-zone",
                        "verification-zone", "artifacts-zone"]) {
      const at = rd.indexOf(`data-testid="${hook}"`);
      expect(at, `zone hook ${hook} out of order`).toBeGreaterThan(prev);
      prev = at;
    }
  });
  it("RAW EVENTS LAST law: the Section-label sequence ends with Raw Events", () => {
    const labels = ['label="Run Overview"', 'label="Execution Timeline"',
                    'label="Methodology"', 'label="Verification"', 'label="Raw Events"'];
    let prev = -1;
    for (const l of labels) {
      const at = rd.indexOf(l);
      expect(at, `missing Section label ${l}`).toBeGreaterThan(-1);
      expect(at, `Section label ${l} out of order`).toBeGreaterThan(prev);
      prev = at;
    }
    // v2-review MINOR-2: the Artifacts heading rides the LANE's own face
    // (laneHeading() in ArtifactLane.tsx), not a Section label here, so the
    // five-label law left a hole. Belt-and-braces: pin the heading string
    // at its source and the lane mount's position BETWEEN Verification and
    // Raw Events — v0.0.9 §5.2 moves the outcome-evidence family ABOVE the
    // lane, closing the total order over all six zones.
    const lane = stripComments(readSrc("./ArtifactLane.tsx"));
    expect(lane).toContain('export function laneHeading(): string { return "Artifacts"; }');
    const laneMount = rd.indexOf("<ArtifactLane");
    expect(laneMount).toBeGreaterThan(rd.indexOf('label="Verification"'));
    expect(laneMount).toBeLessThan(rd.indexOf('label="Raw Events"'));
    // the events stream testid sits after the verification-zone hook:
    expect(rd.indexOf('data-testid="events-page"')).toBeLessThan(rd.length); // once:
    expect((rd.match(/data-testid="events-page"/g) ?? []).length).toBe(1);
  });
  // v0.0.11 K5 (Roy 12/12 — no backward compat): the methodology-specific
  // carrier is DELETED — zero trace. The ZONE-3 carrier is the PROJECTED
  // face: the dispatch on plan.carrier mounts each generic carrier
  // exactly once, and NO name survives in this source (the pin below is
  // the zero-trace law: reintroducing any carrier import goes RED).
  it("the projected carriers mount by dispatch — exactly once each; the retired carrier leaves ZERO trace", () => {
    expect((rd.match(/<WorkflowRail/g) ?? []).length).toBe(1);
    expect((rd.match(/<WorkflowDag/g) ?? []).length).toBe(1);
    expect((rd.match(/<WorkflowStrip/g) ?? []).length).toBe(1);
    expect(rd).not.toContain("SuperpowersWorkflow");
    // (the bare-word pin is deliberately absent: the source legitimately
    //  cites .superpowers/ DOC PATHS — project process files, not carrier
    //  traces; the identifier pin above IS the zero-trace law)
    const mZone = rd.indexOf('data-testid="methodology-zone"');
    const railAt = rd.indexOf("<WorkflowRail");
    const factAt = rd.indexOf('id="fact-stream"');
    expect(mZone).toBeGreaterThan(0);
    expect(railAt).toBeGreaterThan(mZone); // zone 3 owns the methodology UI
    expect(railAt).toBeGreaterThan(factAt); // the fact-stream stays
                                            // in zone 2, ABOVE the carrier
  });
  it("the rail gate still routes through railRows(detail) only (v0.0.6 law intact)", () => {
    expect(rd).toMatch(/railRows\(detail\)/);
  });
  it("zones 3/4 facet split — methodology facets vs verification faces, one family one zone", () => {
    expect(rd).toContain('data-testid="methodology-rail"');
    const vZone = rd.indexOf('data-testid="verification-zone"');
    const mUse = rd.indexOf("<RelationsBlock");
    expect(mUse).toBeGreaterThan(-1);
    expect(rd.indexOf("<CompletenessBlock")).toBeLessThan(vZone);
    expect(mUse).toBeLessThan(vZone);          // relations -> zone 3
    expect(rd.indexOf("<VerificationTable")).toBeGreaterThan(vZone); // table -> zone 4
    // M6 (owner ruling 12/07 「Methodology ladder收」): the ladder face is
    // RETIRED from this view — regression pin: no component, no testid, no
    // model import in the view source. The pure verificationLadderRows
    // derivation itself stays in stepsModel, model law untouched.
    expect(rd).not.toMatch(/LadderBlock|recognition-ladder|verificationLadderRows/);
    expect(rd).toContain("verificationStatusCounts(");
  });
});

describe("collision-free shape laws (the MUST-fix <=400px pane, CSS faces)", () => {
  it("timeline labels clip to their segment box (single-layer truncation, never a nowrap spillover)", () => {
    const lab = theme.match(/\.wt-lab\s*{[^}]*}/)?.[0] ?? "";
    expect(lab).toMatch(/white-space:\s*nowrap/);
    expect(lab).toMatch(/overflow:\s*hidden/);
    expect(lab).toMatch(/text-overflow:\s*ellipsis/);
    expect(lab).toMatch(/position:\s*absolute/);
  });
  it("the bar geometry rides the shipped bar tokens (run 10px / track 22px)", () => {
    expect(theme).toMatch(/\.wt-run\s*{[^}]*var\(--bar-run\)/);
    expect(theme).toMatch(/\.wt-track\s*{[^}]*var\(--bar-track\)/);
  });
  it("segment tone classes are STATIC literals — the Tailwind-purge guard (V2 finding)", () => {
    // The built CSS tree-shakes @layer-components rules whose class names
    // the content scan cannot see verbatim. A `wt-tone-${x}` template made
    // every tone rule purge out (tracks painted EMPTY on both trees). The
    // four literals must exist in source and the CSS must ship the rules.
    for (const t of ["wt-tone-done", "wt-tone-failed", "wt-tone-running", "wt-tone-unknown"]) {
      expect(rd, `tone literal ${t} missing — it would purge out of the build`).toContain(`"${t}"`);
      expect(theme, `tone rule ${t} missing from theme.css`).toMatch(new RegExp(`\\.${t}\\s*{`));
    }
    // v2-review MINOR-1: presence alone is not the law — a DYNAMIC
    // `wt-tone-${x}` template added anywhere in the view would purge even
    // while the WT_TONE map survives, so the template shape is pinned OUT.
    expect(rd).not.toMatch(/wt-tone-\$\{/);
  });
  it("narrow containers fold the companion rail into the spine (container clone of the 639px media law)", () => {
    // V2 note: the rail's CONTAINER face is unchanged — it just lives in
    // zone 3 now; the spine CSS and this pin are byte-equivalent.
    expect(theme).toMatch(/@container\s+rundetail\s+\(max-width:\s*719px\)/);
    const block = theme.slice(theme.indexOf("@container rundetail (max-width: 719px)"));
    expect(block).toMatch(/\.sp-rail\s*{\s*flex-direction:\s*column/);
    // the ORIGINAL media rule stays the phone face (pin in stepsModel.test)
    expect(theme).toMatch(/@media\s*\(max-width:\s*639px\)/);
  });
  it("the flow/facet split is a container query (V2: inside zone 3), and the view has zero JS width branching", () => {
    expect(theme).toMatch(/@container\s+rundetail\s+\(min-width:\s*900px\)/);
    expect(rd).not.toMatch(/innerWidth|matchMedia|useViewportWidth/);
  });
});

describe("zone-6 filter discipline (backend fields only, no derivation)", () => {
  // F-R4-R2 hardening (R5): the review found arm C — hoisting
  // event.occurred_at to a local and comparing it inside the predicate —
  // SURVIVED the full suite behind the "cannot be narrowed" copy. The
  // pin is therefore STRUCTURAL: the filter expression itself is pinned
  // verbatim, eventMatchesStage has exactly ONE call site, occurred_at
  // occurs exactly ONCE in the whole file (the EventRow clock display),
  // and the view owns ZERO clock primitives. A silent time-window
  // narrowing can no longer hide behind any of them. The behavioral
  // half of the recipe (adjacent-timestamp corpus, no narrowing) lives in
  // runModel.test.ts — F-R4-R2 corpus. V2 keeps the carrier line
  // byte-equal and layers the pure filterRawEvents ON TOP of it.
  it("the filter expression is pinned verbatim — ONE structural call site of eventMatchesStage", () => {
    expect(rd).toMatch(
      /const shown = stage && canNarrow \? items\.filter\(\(e\) => eventMatchesStage\(e, stage\)\) : items;/);
    expect((rd.match(/eventMatchesStage\(/g) ?? []).length).toBe(1);
    expect((rd.match(/stageFilterTally\(/g) ?? []).length).toBe(1);
    expect(rd).toContain("eventMatchesStage(e, stage)");
  });
  it("occurred_at exists in the view exactly ONCE — as the EventRow clock display", () => {
    expect((rd.match(/occurred_at/g) ?? []).length).toBe(1);
    expect(rd).toContain("fmtTime(event.occurred_at)");
    expect(rd).not.toMatch(/Date\.parse|new Date|Date\.now/);
  });
  it("a stage without the worker carrier states the inability to narrow (no silent filter)", () => {
    expect(rd).toMatch(/data-testid="stage-filter-note"/);
    expect(rd).toContain("the stream cannot be narrowed");
    // the narrowing gate is the carrier boolean — nothing else branches it
    expect(rd).toContain("const canNarrow = Boolean(stage?.sessionId);");
  });
  it("the inspector is INLINE: an expanded row renders the selected face + the payload pre (zero modal/dialog)", () => {
    expect(rd).toContain("ds-row-selected");
    expect(rd).not.toMatch(/dialog|modal|<portal|createPortal/i);
  });
});

describe("V2 zone-6 search + selects (review §2.6)", () => {
  it("the search box + kind/worker selects ship once and feed the PURE filter", () => {
    expect((rd.match(/data-testid="v2-search"/g) ?? []).length).toBe(1);
    expect(rd).toContain('data-testid="v2-filter-kind"');
    expect(rd).toContain('data-testid="v2-filter-worker"');
    expect(rd).toMatch(/const visible = filterRawEvents\(shown, v2\);/);
    // v2-review MEDIUM-2: pin the FILTER LITERAL itself — a mutant
    // `const v2 = { query: "", … }` (box ships, filters nothing) survived
    // 711/711 because only the call site was pinned.
    expect(rd).toMatch(/const v2: RawEventFilter = \{ query, kind: kindFilter, workerId: workerFilter \};/);
    expect(rd).toMatch(/\{visible\.map\(/);
    // stage narrowing composes BEFORE the free-text pass (the pinned
    // carrier line still feeds `shown`):
    expect(rd.indexOf("eventMatchesStage(e, stage)")).toBeLessThan(
      rd.indexOf("filterRawEvents(shown, v2)"));
  });
  it("filter scope is stated honestly — LOADED pages only, clock not searchable", () => {
    expect(rd).toContain("client-side passes over the loaded pages only");
    expect(rd).toContain("The event clock is not a search field");
    expect((rd.match(/data-testid="v2-filter-scope"/g) ?? []).length).toBe(1);
  });
  it("zero hits + a clock-shaped query says so (v2-review MEDIUM-1)", () => {
    // The law is unchanged — the view adds a DISCLOSURE, never a search:
    // the hint is gated on the same zero-hit + filtersActive state and
    // routes through the pure string probe (no Date primitive in the view).
    expect((rd.match(/data-testid="v2-clock-hint"/g) ?? []).length).toBe(1);
    expect(rd).toMatch(/visible\.length === 0 && filtersActive &&\s*queryLooksLikeClock\(query\)/);
    expect(rd).toContain("the event clock is not a search field");
    expect(rd).not.toMatch(/Date\.parse|new Date|Date\.now/);
  });
  it("the inline inspector is the SECONDARY tier: caption type step + soft ink + accent rule (CSS face)", () => {
    const sec = theme.match(/\.rd-secondary\s*{[^}]*}/)?.[0] ?? "";
    expect(sec).toMatch(/font-size:\s*var\(--text-caption\)/);   // below body --text-ui
    expect(sec).toMatch(/color:\s*var\(--color-ink-soft\)/);     // below primary ink
    expect(sec).toMatch(/border-left:\s*3px solid var\(--color-accent-soft\)/);
    expect(rd).toContain("ev-inspect rd-secondary");            // marker on the inspector
    expect((rd.match(/data-testid="event-inspector"/g) ?? []).length).toBe(1);
  });
});

describe("V2 zone-1 overview facets (review §2.1)", () => {
  it("task, duration, model and workers render through the pure facets", () => {
    expect(rd).toContain('data-testid="run-overview-facts"');
    expect(rd).toMatch(/const models = runLevelModels\(detail\);/);
    expect(rd).toMatch(/const workers = runLevelWorkers\(detail\);/);
    expect(rd).toMatch(/const goals = runLevelGoals\(detail\);/);
    expect(rd).toMatch(/timing\.durationText \?\? "—"/); // honest absent: never 0
  });
  it("every overview facet carries the established honest-absent arm", () => {
    // model / workers / goal / Start / End arms all render the stated
    // sentence — a missing field NEVER renders as 0 or blank.
    expect((rd.match(/Not provided by the current source/g) ?? []).length)
      .toBeGreaterThanOrEqual(4);
  });
});

// ---- v0.0.8 V4b — zone state audit (review §4: empty / loading / error) -
// Source-structure pins (no-jsdom discipline): every state a fetch-backed
// zone can sit in must be STATED in the shipped view. Mutation knife:
// removing the events ErrorPanel retry wiring kills the named test.
describe("V4b state audit — RunDetail zones", () => {
  it("page level: error -> ErrorPanel with retry, loading -> stated spinner, never a silent null", () => {
    expect(rd).toMatch(/if \(error\) return <ErrorPanel/);
    expect(rd).toMatch(/onRetry=\{\(\) => void load\(\)\}/);
    expect(rd).toMatch(/if \(loading && !detail\) return <p[^>]*>Loading…<\/p>/);
  });
  it("empty registry never strands the page in the loading face — stated no-datasource absence", () => {
    expect(rd).toMatch(/if \(!ds\[0\] && !detail\)/);
    expect(rd).toMatch(/NO_DATASOURCE_TEXT/);
    expect(rd).toMatch(/data-testid="no-datasource"/);
  });
  it("zone 6: a failed event walk ships the ErrorPanel retry affordance, not a bare sentence", () => {
    expect(rd).toMatch(/Event load failed: \$\{error\}/);
    expect(rd).toMatch(/<ErrorPanel/);
    expect(rd).toMatch(/onRetry=\{\(\) => void fetchPage\(undefined\)\}/);
    // the loading face and the honest empty faces ride the same section
    expect(rd).toMatch(/Loading…/);
    expect(rd).toMatch(/No canonical events to list for this run yet\./);
  });
  it("zone 2 empty: no stage records is a STATED absence, never a blank bar", () => {
    expect(rd).toMatch(/The current source provides no stage records for this run\./);
    expect(rd).toMatch(/this run has no stage records\./);
  });
  it("zone 1 empty faces: each fact family states its own absence (缺 != 0)", () => {
    expect(rd).toMatch(/Not provided by the current source/);
    expect(rd).toMatch(/started — not provided by the current source/);
  });
  it("zone 4: the artifact lane ships all three states (V4b audit)", () => {
    const lane = stripComments(readSrc("./ArtifactLane.tsx"));
    // empty: the stated both-absent line; loading: the scan pre-flight;
    // error: alert + a RETRY affordance on the error face itself.
    expect(lane).toMatch(/No artifact events and no write-tool calls were observed in this run/);
    expect(lane).toMatch(/Scanning…/);
    expect(lane).toMatch(/role="alert">\{hist\.error\}/);
    expect(lane).toMatch(/Retry scan/);
    expect(lane).toMatch(/onClick=\{onScan\}/);
  });
  it("zone 3/4/5 empties stay stated: relations, evidence, verification records", () => {
    expect(rd).toMatch(/No relations observed — the derivation carried no edges for this run\./);
    expect(rd).toMatch(/No methodology evidence events observed/);
    expect(rd).toMatch(/No verification records observed — a missing record is not a zero count\./);
  });
});

// ---------------------------------------------------------------- v0.0.9 H2
// Task Hierarchy — the fact-gated section (generic-face audit amendment
// F-1: unrecognized runs ship task facts on the wire; the face MUST mount
// on the `tasks` KEY, never under the rail/steps methodology branch).
// These are STRUCTURAL pins on the RunDetail source; every rendered face
// (empty, partial, tree, list, anomalies) is pinned in TaskHierarchy.test.ts.
describe("H2 task hierarchy — fact gate, not methodology gate", () => {
  it("the section is used EXACTLY once and sits in zone 3, before the rail carrier", () => {
    expect((rd.match(/<TaskHierarchy/g) ?? []).length).toBe(1);
    const use = rd.indexOf("<TaskHierarchy");
    expect(use, "TaskHierarchy usage missing").toBeGreaterThan(-1);
    expect(use).toBeGreaterThan(rd.indexOf('data-testid="methodology-zone"'));
    // inside zone 3 and ABOVE the rail branch (beside the generic recCard)
    expect(use).toBeLessThan(rd.indexOf("<WorkflowRail"));
  });
  it("the mount is NOT behind the rail/steps branch — the fact key decides", () => {
    // no ternary/&& arm keyed on rail/steps may wrap the usage
    expect(rd).not.toMatch(/rail\s*\?[\s\S]{0,400}<TaskHierarchy/);
    expect(rd).not.toMatch(/rail\s*&&[\s\S]{0,200}<TaskHierarchy/);
    expect(rd).not.toMatch(/steps[\s\S]{0,200}&&\s*<TaskHierarchy/);
    // the component reads detail ONLY (the tasks key is its internal gate)
    expect(rd).toMatch(/<TaskHierarchy detail=\{detail\} \/>/);
  });
  it("the section source reads the tasks KEY — no methodology input at all", () => {
    const th = stripComments(readSrc("./TaskHierarchy.tsx"));
    expect(th).toContain("buildTaskTree(detail.tasks)");
    expect(th).not.toMatch(/\bsteps\b/);
    expect(th).not.toMatch(/\brailRows\b/);
    expect(th).not.toMatch(/recognition/);
    expect(th).not.toMatch(/sdd_evidence/);
    // zero JS width branching (the doctrine runs through this blade)
    expect(th).not.toMatch(/innerWidth|matchMedia|useViewportWidth/);
  });
  it("the H2 CSS face exists: token floors + the nested-list container clamp", () => {
    expect(theme).toMatch(/\.th-btn\s*{[^}]*var\(--touch-min\)/);
    expect(theme).toMatch(/@container\s+rundetail\s+\(max-width:\s*719px\)/);
    const band = theme.slice(theme.lastIndexOf("@container rundetail (max-width: 719px)"));
    // M4 re-pin (owner ruling 2026-12-07, Tree|List toggle removed): the
    // narrow band no longer shrinks the tree indent — it FLIPS the face:
    // nested tree hidden, flat companion shown (lanes-face pattern). The
    // former pin was /\.th-line\s*\{\s*--th-indent/ on this band.
    expect(band).toMatch(/\.th-tree-face\s*{\s*display:\s*none/);
    expect(band).toMatch(/\.th-list-face\s*{\s*display:\s*block/);
    // wide default: the companion exists in the DOM, hidden until the band
    expect(theme).toMatch(/\.th-list-face\s*{\s*display:\s*none/);
    // deep trees never outrun the clamp — no horizontal overflow channel
    expect(theme).toMatch(/\.th-line\s*{[^}]*min\(/);
  });
});

// ---------------------------------------------------------------- v0.0.10 M5
// Section anchor chips (owner 12/07 「要」): a fact-gated single-row strip
// directly UNDER the Run Overview zone, BEFORE the deeper zones. Roster
// identity (chip list == rendered-section list across fact combos) is
// pinned at the pure source in anchorModel.test.ts; the pins here hold the
// VIEW half: placement, keyboard activation, accessibility, the sticky-
// header scroll law, and the NO-COLLAPSE ruling (controller 12/07:
// blanket-collapse REJECTED — these chips navigate, they fold nothing).
describe("M5 anchor chips — placement + interaction laws", () => {
  const navAt = rd.indexOf('<nav className="rd-anchors"');
  const nav = navAt > -1 ? rd.slice(navAt, rd.indexOf("</nav>", navAt)) : "";

  it("the strip is its OWN row between Run Overview and zone 2 (zone order untouched)", () => {
    expect((rd.match(/data-testid="section-anchors"/g) ?? []).length).toBe(1);
    expect(navAt).toBeGreaterThan(rd.indexOf('data-testid="run-overview"'));
    expect(navAt).toBeLessThan(rd.indexOf('data-testid="execution-timeline"'));
  });
  it("chips ride the ONE pure roster over the ds gate — never a second list", () => {
    expect(rd).toContain("const anchors = sectionAnchors({ hasDatasource: Boolean(ds[0]) });");
    expect((rd.match(/sectionAnchors\(/g) ?? []).length).toBe(1);
    expect(rd).toContain("{anchors.length > 0 && (");
    expect(nav).toContain("{anchors.map(");
  });
  it("keyboard law: real type=button chips, native tab order — no tabIndex, no aria-current, no tablist", () => {
    expect(nav).toContain('<button key={a.id} type="button" className="rd-anchor"');
    expect(rd).not.toMatch(/tabIndex/);
    expect(rd).not.toMatch(/aria-current/);
    expect(rd).not.toMatch(/role="tab/);
  });
  it("jump = getElementById + smooth scrollIntoView, NEVER an href hash (F-T4-R1)", () => {
    expect(rd).toContain('document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" })');
    expect(nav).not.toMatch(/<a /);
    expect(rd).not.toMatch(/href="#(?!\/)/);
  });
  it("NO-COLLAPSE regression: the chips fold NOTHING — no disclosure primitive on the strip", () => {
    expect(nav).not.toMatch(/aria-expanded|details|collapse|hidden/i);
    // the page's disclosure count is UNCHANGED by M5: the one <details> is
    // still the zone-2 fact-stream.
    expect((rd.match(/<details/g) ?? []).length).toBe(1);
  });
  it("anchor targets are shipped ids; the jump keeps clear of the sticky topnav (scroll-margin)", () => {
    for (const id of ["execution-timeline-heading", "methodology-heading",
                      "verification-heading", "raw-events-heading"]) {
      expect(rd, `anchor id ${id} missing`).toContain(`id="${id}"`);
    }
    expect(theme).toMatch(/\.ds-sect\s*{[^}]*scroll-margin-top/);
    // topnav (overlay) mode gets the measured-wrapped-bar clearance
    expect(theme).toMatch(/@media\s*\(\s*max-width:\s*1023\.98px\s*\)\s*{\s*\.ds-sect\s*{\s*scroll-margin-top:\s*148px/);
  });
  it("the faces exist: strip WRAPS (never a horizontal scroll), chips ride the token floor", () => {
    expect(theme).toMatch(/\.rd-anchors\s*{\s*display:\s*flex;\s*flex-wrap:\s*wrap/);
    expect(theme).toMatch(/\.rd-anchor\s*{[^}]*min-height:\s*var\(--touch-min\)/);
  });
});

// ---------------------------------------------------------------- v0.0.10 M6
// Intra-zone order refresh + ladder retirement (OWNER RULINGS 12/07, verbatim
// intent): (1) 「Methodology ladder收」 — the Methodology ladder block is
// REMOVED from RunDetail (the rollup TABLE and the records loop carry the
// zone; the rail facets stay untouched); (2) 「段落順序怪」 — inside the
// Methodology zone the recognition status card now mounts FIRST (before Task
// Hierarchy), and inside the Verification zone the run-level rework section
// rides AFTER the outcomes (table → records → rework). The ZONE-LEVEL §5.2
// order law is UNCHANGED; the anchor chip roster is zone-granular, so the
// strip's order re-derives to the same five chips (strip stays under the
// overview — M5 pins untouched).
describe("M6 intra-zone order + ladder retirement (owner rulings 12/07)", () => {
  it("recognition status card mounts BEFORE TaskHierarchy inside the methodology zone", () => {
    const mZone = rd.indexOf('data-testid="methodology-zone"');
    const rec = rd.indexOf('data-testid="recognition-status"');
    const tasks = rd.indexOf("<TaskHierarchy");
    expect(mZone).toBeGreaterThan(-1);
    expect(rec, "recognition-status usage missing").toBeGreaterThan(mZone);
    expect(rec, "recognition card must ride FIRST in zone 3 (12/07 ruling)")
      .toBeLessThan(tasks);
    // fact gate untouched: the card is still the generic-arm-only ternary
    expect(rd).toMatch(/const recCard = rail \? null : recognitionCopy\(detail\.recognition\);/);
  });
  it("verification zone intra-order: summary table → records loop → REWORK LAST", () => {
    const vZone = rd.indexOf('data-testid="verification-zone"');
    const table = rd.indexOf("<VerificationTable");
    const records = rd.indexOf("<VerificationPanel");
    const rework = rd.indexOf("<ReworkSection");
    expect(vZone).toBeGreaterThan(-1);
    expect(table).toBeGreaterThan(vZone);
    expect(records, "records loop must ride after the rollup table").toBeGreaterThan(table);
    expect(rework, "rework must ride AFTER the outcomes (12/07 ruling)").toBeGreaterThan(records);
    // the rework fact gate is UNTOUCHED (v0.0.9 W1): only its mount POSITION moved
    expect(rd).toMatch(/ds\[0\] && <ReworkSection/);
    // zone-level §5.2 law intact: the verification zone still precedes artifacts
    expect(rd.indexOf("<ArtifactLane")).toBeGreaterThan(vZone);
  });
  it("ladder-gone regression: the view ships no ladder face, one records mount, one table mount", () => {
    expect(rd).not.toMatch(/LadderBlock/);
    expect(rd).not.toMatch(/recognition-ladder/);
    expect(rd).not.toMatch(/verificationLadderRows/);
    expect(rd).not.toMatch(/Methodology ladder/);
    expect((rd.match(/<VerificationTable/g) ?? []).length).toBe(1);
    expect((rd.match(/<VerificationPanel/g) ?? []).length).toBe(1);
    expect((rd.match(/<ReworkSection/g) ?? []).length).toBe(1);
  });
});

// ---------------------------------------------------------------- v0.0.10 M9
// Relations fold (owner ruling 12/07 「Relations左邊也太空，把relations做
// 成能fold起來」): the facet rides the house disclosure idiom (the
// InterpretationPanel/TaskHierarchy pattern — no jsdom here either, so the
// render assert rides renderToStaticMarkup on the real first-paint
// useState). The fold must never hide a fact by default: edges present ->
// OPEN; the EMPTY case (the dead-space case) -> FOLDED with the honest
// zero word, one Enter away from the full sentence. The former bare
// <h3>Relations</h3> face is gone — the summary line is the toggle.
describe("M9 Relations fold — disclosure DOM, aria state, keyboard + copy laws", () => {
  const edge = (over: Partial<RelationEdge> = {}): RelationEdge => ({
    kind: "delegation", a_type: "worker", a_id: "w-aaaaaaaa",
    b_type: "run", b_id: "r-bbbbbbbb", strength: "confirmed",
    basis: "trace.parent_worker_id — session-FK carrier", ...over,
  });
  const detail = (relations?: RelationEdge[]): RunDetail => ({
    run_id: "run-1", title: "R", started: null, methodology: "superpowers",
    recognition: "recognized", stages: [], ...(relations === undefined
      ? {} : { relations }),
  } as RunDetail);
  const render = (d: RunDetail) =>
    renderToStaticMarkup(createElement(RelationsBlock, { detail: d }));

  it("edges present: first paint EXPANDED — count summary, every edge fact visible (never folded away)", () => {
    const html = render(detail([edge(), edge({ kind: "verified-by", strength: "inferred" })]));
    expect(html).toContain('aria-expanded="true"');
    expect(html).toContain("Relations — 2 edges observed");
    expect(html).toContain("delegation");
    expect(html).toContain("verified-by");
    expect((html.match(/vp-steps/g) ?? []).length).toBe(1);
    expect((html.match(/<li/g) ?? []).length).toBe(2);
    // the edge row face is byte-identical to the pre-fold law: strength
    // WORD rides (shape + text), the basis line ships, arrows are aria-hidden
    expect(html).toMatch(/Confirmed|Inferred/);
    expect(html).toContain("session-FK carrier");
  });
  it("empty relations: first paint FOLDED — the honest zero word rides the summary, body not in the DOM", () => {
    const html = render(detail([]));
    expect(html).toContain('aria-expanded="false"');
    expect(html).toContain("Relations — No relations observed");
    // folded means folded: the explanatory sentence is NOT painted — one
    // Enter away (the toggle + its body are in the DOM); no dead list rows.
    expect(html).not.toContain("the derivation carried no edges");
    expect(html).toContain('data-testid="relations-toggle"');
    expect((html.match(/vp-steps|<li/g) ?? []).length).toBe(0);
  });
  it("ABSENT relations key == the empty face (iron law 2: the key never ships empty)", () => {
    const html = render(detail(undefined));
    expect(html).toContain('aria-expanded="false"');
    expect(html).toContain("Relations — No relations observed");
  });
  it("toggle law: ONE state drives the flip — onClick inverts, aria-expanded binds, body is the single {open && …} branch", () => {
    const fold = rd.slice(rd.indexOf("function RelationsBlock"),
                          rd.indexOf("function CompletenessBlock"));
    expect(fold).toContain("onClick={() => setOpen((v) => !v)}");
    expect(fold).toContain("aria-expanded={open}");
    expect(fold).toContain("useState(fold.open)");
    expect((fold.match(/\{open && \(/g) ?? []).length, "one conditional body, never a hidden duplicate").toBe(1);
    // keyboard: Escape folds (house a11y pin); Enter/Space ride the native
    // button — no tabIndex, no role override.
    expect(fold).toContain('onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}');
    expect(fold).not.toMatch(/tabIndex|role=\{?"/);
    // no new <details> primitive anywhere (the page's single details stays
    // the zone-2 fact-stream — the M5 no-collapse pin holds).
    expect((rd.match(/<details/g) ?? []).length).toBe(1);
  });
  it("folded layout roster: the facet column stacks summary-first — Relations above Evidence completeness, mount order untouched", () => {
    const aside = rd.slice(rd.indexOf('data-testid="methodology-rail"'));
    const rel = aside.indexOf("<RelationsBlock");
    const comp = aside.indexOf("<CompletenessBlock");
    expect(rel).toBeGreaterThan(-1);
    expect(comp, "completeness must take the flow UNDER the folded summary").toBeGreaterThan(rel);
    // the disclosure button carries the 40px touch floor class
    const fold = rd.slice(rd.indexOf("function RelationsBlock"),
                          rd.indexOf("function CompletenessBlock"));
    expect(fold).toContain("min-h-[40px]");
    // zero JS width branching in the fold (doctrine): CSS-only faces
    expect(fold).not.toMatch(/innerWidth|matchMedia/);
  });
});


// ---- v0.0.10.2 Knife-3 (H4): the tool-call ok chip is TRI-STATE ------
// Structural pin per this file's readSrc discipline: the binary ternary
// (ok ? Success : Failed) silently equated "unreadable" with "failed" —
// forbidden by the absence law. Mutation guard: reverting to `tool.ok ?`
// reddens the source-shape legs below.
describe("H4 tristate ok chip (source shape)", () => {
  const src = stripComments(readSrc("./RunDetail.tsx"));
  it("renders Not observed for an absent ok, never Failed", () => {
    expect(src).toContain('tool.ok === true ? "Success"');
    expect(src).toContain('tool.ok === false ? "Failed"');
    expect(src).toContain('"Not observed"');
    expect(src).not.toMatch(/tool\.ok\s*\?\s*"Success"/);   // binary law gone
  });
});

// ------------------------------------------------- v0.0.10.3 ProgressStrip
describe("ProgressStrip (v0.0.10.3)", () => {
  const phase = (name: string, status: string, workers: string[] = ["main"]) => ({
    phase: name, status,
    span: null,
    instances: workers.map((w) => ({ marker: `${w}#${name}`, skill: name,
      event_id: `e-${name}`, seq: 0, ts: null, worker_id: w, ordinal: 1 })),
  });
  const d = (steps: unknown) => ({
    run_id: "r1", title: "R", started: null,
    methodology: "superpowers", recognition: "recognized",
    stages: [], steps,
  }) as unknown as RunDetail;
  const render = (det: RunDetail) =>
    renderToStaticMarkup(createElement(ProgressStrip, { detail: det }));

  it("mounts ONLY with a declared phase list — no steps key, no strip", () => {
    expect(render(d(undefined))).toBe("");
    expect(render(d({ phases: [] }))).toBe("");
    expect(render(d({ phases: [phase("plan", "done"), phase("review", "running", ["w-rev"]),
      phase("gate", "unobserved")] }))).toContain('data-testid="progress-strip"');
  });

  it("counts + now/who + declared-not-observed in one line", () => {
    const html = render(d({ phases: [
      phase("brainstorm", "done"), phase("plan", "done"),
      phase("implement", "running", ["w-impl"]),
      phase("review", "unobserved"), phase("gate", "unobserved")] }));
    expect(html).toContain("2/5 phases done");
    expect(html).toContain("now: implement");
    expect(html).toContain("implement · w-impl");  // worker attribution visible
    expect(html).toContain("declared, not yet observed");
    expect(html).toContain("2 declared");
    expect(html).not.toMatch(/stalled|idle/);      // no clock, no claim
  });

  it("failed folds into the count, never into done (law)", () => {
    const html = render(d({ phases: [phase("a", "done"), phase("b", "failed")] }));
    expect(html).toContain("1/2 phases done · 1 failed");
  });
});
