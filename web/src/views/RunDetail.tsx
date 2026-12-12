// RunDetail — v0.0.8 V2 six-zone READING ORDER (design §7.2: Roy's 12/05
// review notes are canonical for the STRUCTURE and supersede §6's zone list;
// the mock-rundetail.html anchor stays canonical for STYLE only). This blade
// is an information-architecture reorder, not a repaint: the zone topology,
// the reading order and the first-screen density budget are the deliverable.
//   1. Run Overview      — task identity FIRST: title (single line, full
//      value on title), status chip (dual-coded) + methodology chip, the big
//      duration from deriveRunTiming's PROVEN window only (no carrier -> '—',
//      ruling A discipline: never client-fabricated math), Goal / Model /
//      Workers cells — all THREE ride wire fields via the pure runModel
//      facets (runLevelGoals / runLevelModels / runLevelWorkers); an absent
//      carrier renders the established honest-absent sentence, never 0 and
//      never a blank; the compact four-badge strip (OverviewBadges —
//      semantics untouched, one row).
//   2. Execution Timeline — the two-track proportional bar (top = run span,
//      bottom = stage segments) with the collision law (labels clip to the
//      segment box, pure assignLabelRows packing) and click-to-filter via
//      the worker carrier ONLY (trace.worker_id == stage worker.session_id,
//      F-R4-R2 structural pins intact). The zero-span honest tick face and
//      the open-ended law (ended == null only) are unchanged. The
//      collapsible fact-stream <details> (the stage NODE list with the
//      per-stage activity rows) stays folded under the bar — it is the
//      zone-2 disclosure face; the retired carrier's id-anchor drivers
//      are gone with it, and the no-href-hash law (F-T4-R1) still binds
//      every face that remains.
//   3. Methodology        — the methodology-specific UI, full width, INTRA-
//      ZONE order per the M6 owner ruling (12/07 「段落順序怪」): the
//      recognition status card (recCard + rule-hit evidence chips) FIRST —
//      the run's identity statement reads before its task tree — then
//      Task Hierarchy, then the facets column as-is. v0.0.11 K5 (Roy
//      12/12 — no backward compat): the methodology-specific carrier is
//      RETIRED; this zone's carrier is now the PROJECTED face — the pure
//      projector (uiProjector) picks rail/dag/strip from the run's
//      DECLARED profile data (workflow + view_hints + layout), and every
//      carrier renders the plan only (NO face is keyed on a run's
//      identity; the built-in example renders through the generic rail
//      arm like every other run). The recCard fact gate keeps it on the
//      generic arm only. The interpretation
//      panel (evidence drill, #methodology-analysis anchors) and the
//      rail's facets (Relations + Evidence completeness) relocate here —
//      the facet sub-column uses the SAME container-query split face
//      (>=900px flow | rail) the R4 page shipped. M9 (owner ruling 12/07
//      「Relations左邊也太空」): the Relations facet is a disclosure —
//      folded it collapses to its summary row (count / honest zero-state
//      word) and the facets column takes the flow, no left dead space.
//   4. Verification       — results + evidence together, INTRA-ZONE order
//      per the M6 owner ruling (12/07): the five-state rollup TABLE, then
//      the records loop (VerificationPanel), then the run-level rework
//      section LAST — repetition rides AFTER outcomes. The adapter-
//      evidence LADDER was REMOVED (12/07 「Methodology ladder收」): the
//      rollup table and records carry this zone's facts; the pure
//      model derivation stays in stepsModel, retired from this face only.
//      Every fact family keeps ONE derivation; the faces read the same
//      pinned models. U1 §5.2: this zone rides ABOVE the artifacts zone —
//      the ZONE-level order law is UNCHANGED by M6.
//   5. Artifacts          — the three-state ArtifactLane (data | write-
//      calls-silent | empty) is its OWN zone now (state machine UNTOUCHED,
//      its ds-sect heading IS the zone label — one heading carrier).
//   6. Raw Events         — LAST: the full paged fact stream with (a) a
//      client-side search box over the identity fields the row model
//      ALREADY surfaces (kind / payload.name / payload.status / seq /
//      raw_ref — occurred_at is deliberately NOT a search field, the
//      F-R4-R2 clock law extends to the search box; the filter is the pure
//      runModel.filterRawEvents, field equality and substring only), (b)
//      kind + worker selects and the zone-2 stage-click narrowing note
//      (integration kept: the pinned `shown` carrier line is byte-equal),
//      (c) the inline inspector as a clearly SECONDARY tier — the .rd-
//      secondary face rides the caption type step + soft ink + the accent
//      rule (typography hierarchy, not just spacing), never a modal.
// Density budget (review §2): the FIRST VIEWPORT is zones 1–2 only — the
// page is a single reading column of caps-labelled Sections; zones 3–6 are
// full-width sections below, each expanded only where its facts live (the
// fact stream and the evidence lists ride disclosures, as before).
// Honesty laws carried UNCHANGED: 'Tools (N)' via tools_total; stage kinds
// verbatim; null/absent fields render the stated fallback; 缺 != 0;
// unobserved is never a failure claim; the four badges are independent
// and never collapse into one green; search/filter
// counts are stated over the LOADED pages only — the cursor pagination
// walk is untouched and never claims to filter the whole stream.
// Narrow master-detail panes: EVERY responsive face here is CSS
// (container queries on .rd-root + the existing media rules) — the
// component has zero JS width-branching code.
import { useCallback, useEffect, useState } from "react";
import {
  getRunDetail as fetchRunDetail,
  getRunInterpretation,
  listRunEvents,
  type CanonicalEvent, type DataSourceEntry, type InterpretationResponse,
  type RunDetail as RunDetailData,
} from "../api";
import { useDatasourceEntries } from "../endpointSync";
import {
  assignLabelRows, deriveRunStatus, deriveRunTiming, distinctEventKinds,
  distinctEventWorkers, eventDensity, eventMatchesStage, filterRawEvents,
  queryLooksLikeClock,
  relationsDisclosure,
  runLevelGoals, runLevelModels, runLevelWorkers, stageFilterTally, timelineRows,
  timelineTrack,
  type RawEventFilter, type TimelineRow, type TrackSegment, type TimelineTrack,
} from "../runModel";
import { overviewBadges, VERIFICATION_STATUS_ORDER, verificationStatusCounts } from "../outcomeModel";
import { sectionAnchors } from "../anchorModel";
import { UNTITLED, methodologyState } from "../runRow";
import { shortId, findSkeletonTier, payloadPreview } from "../evidence";
import { redactedExcerpt, redactString } from "../redact";
import { fullValueTitle } from "../truncate";
import { recognitionCopy, railRows,
  workerLinkUnconfirmed, WORKER_LINK_UNCONFIRMED_TEXT } from "../stepsModel";
// v0.0.10.3 progress strip — the recognition dividend in one line.
import { progressFacts, stallSeconds, wallNow } from "../progressModel";
import InterpretationPanel from "./InterpretationPanel";
// v0.0.11 K5 (§4b/§4c; Roy 12/12 — no backward compat): the pure
// projector + the data-driven carriers the plan picks. The
// methodology-specific carrier is DELETED (zero trace): the dispatch on
// plan.carrier renders rail/dag/strip purely from the run's declared
// profile data — the rail arm is the generic observation-face default.
import { project } from "../uiProjector";
import WorkflowDag from "./WorkflowDag";
import WorkflowStrip from "./WorkflowStrip";
import WorkflowRail from "./WorkflowRail";
import ArtifactLane from "./ArtifactLane";
import TaskHierarchy from "./TaskHierarchy";
import ReworkSection from "./ReworkSection";
import OverviewBadges from "./OverviewBadges";
import VerificationPanel, { statusWordV, strengthWord } from "./VerificationPanel";
import { Section } from "../components/Section";
import {
  StatusChip, MethodologyBadge, NoDevActivityChip, Badge, CopyButton, fmtTime, ErrorPanel,
  Button, Input, Select, NO_DATASOURCE_TEXT,
} from "./shared";

// Long args render as an explicit excerpt with an expand-to-full control —
// the full string is ALREADY in the RunDetail response, so expanding reads
// from that one API object (no fabricated event↔tool association).
const ARGS_EXCERPT_LEN = 160;

function ActivityRow({ tool, index }: { tool: TimelineRow["activities"][number]; index: number }) {
  const [full, setFull] = useState(false);
  const args = tool.args ?? "";
  const needsExcerpt = args.length > ARGS_EXCERPT_LEN;
  // F1 redact-before-slice: redactedExcerpt masks the FULL string first and
  // only then applies the char window (see redact.ts for the length
  // behaviour). The window is now over the MASKED rendering; the banner's
  // char counts below stay anchored to the ORIGINAL args length.
  const red = redactedExcerpt(args, full ? args.length : ARGS_EXCERPT_LEN);
  return (
    <li key={`${tool.name}:${tool.ts ?? "-"}:${index}`}
        className="text-xs card band-muted p-2">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-ink truncate-1" title={tool.name}>{tool.name}</span>
        {/* color + text dual-coded; hues as dot only */}
        <span className="inline-flex items-center gap-1 text-ink">
          <span aria-hidden className={`w-2 h-2 rounded-full ${tool.ok === true ? "bg-success" : tool.ok === false ? "bg-error" : "bg-ink-soft"}`} />
          {tool.ok === true ? "Success" : tool.ok === false ? "Failed" : "Not observed"}
        </span>
        <span className="text-ink-soft">{tool.ts ? fmtTime(tool.ts) : "Time not provided"}</span>
        {needsExcerpt && (
          <Button
            variant="secondary"
            onClick={() => setFull((v) => !v)}
            aria-expanded={full}
            className="ml-auto px-2 text-xs"
          >
            {full ? "Collapse full content ▲" : "Expand full content ▼"}
          </Button>
        )}
      </div>
      {args && (
        <>
          <p className="text-xs text-ink-soft mt-1">
            {needsExcerpt && !full
              ? `Truncated excerpt — first ${ARGS_EXCERPT_LEN} of ${args.length} args characters`
              : "Full args field as returned by RunDetail"}
            {red.masked && " · display-layer credential masking applied"}
          </p>
          <pre className="whitespace-pre-wrap break-all text-ink mt-1 max-h-48 overflow-auto">{red.text}</pre>
        </>
      )}
    </li>
  );
}

function TimelineRowView({ row }: { row: TimelineRow }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="card">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="w-full text-left min-h-[44px] px-3 py-2 flex flex-wrap items-center gap-2"
      >
        <span className="font-semibold text-ink">{row.label}</span>
        <span className="chip font-mono max-w-full" title={row.kind}>
          <span className="truncate-1">{row.kind}</span>
        </span>
        <StatusChip status={row.status} />
        {row.timeMissing && (
          <span className="chip" title="stage.started is null or unparseable">Time not provided</span>
        )}
        <span className="text-xs text-ink-soft break-words min-w-0">
          Start {row.started ? fmtTime(row.started) : "—"} / End {row.ended ? fmtTime(row.ended) : "—"}
        </span>
        <span className="ml-auto text-xs text-ink-soft" aria-hidden>{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="px-3 pb-3 flex flex-col gap-2 pt-2" style={{ borderTop: "var(--border-1) solid var(--color-border)" }}>
          {(row.model || row.sessionId) && (
            <p className="text-xs text-ink-soft">
              {row.model && <>model: <code className="font-mono text-ink">{row.model}</code>{" · "}</>}
              {row.sessionId && <>worker session: <code className="font-mono text-ink truncate-1 inline-block align-bottom"
                            title={row.sessionId}>{shortId(row.sessionId)}</code></>}
            </p>
          )}
          {row.goalExcerpt && (
            <div>
              <p className="text-xs font-semibold text-ink-soft">Goal excerpt</p>
              <p className="text-sm text-ink whitespace-pre-wrap">{row.goalExcerpt}</p>
            </div>
          )}
          <div>
            {/* N is tools_total — the full count, not the capped array (blade-6 honesty) */}
            <p className="text-xs font-semibold text-ink-soft">
              Activity / tools — {row.activities.length} of {row.toolsTotal} returned
            </p>
            {row.activities.length === 0 ? (
              <p className="text-xs text-ink-soft mt-1">The current source does not provide activity-level data.</p>
            ) : (
              <ul className="flex flex-col gap-1 mt-1.5">
                {row.activities.map((t, i) => <ActivityRow key={i} tool={t} index={i} />)}
              </ul>
            )}
            {row.toolsTruncated && (
              <p className="text-xs text-ink mt-1">
                <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-warning mr-1.5" />
                Showing the first {row.activities.length} of {row.toolsTotal} — the rest exceed the return cap.
              </p>
            )}
          </div>
        </div>
      )}
    </li>
  );
}

// The timeline <ol> — the zone-2 fact-stream disclosure (structure and
// honesty copy preserved from v0.0.3.1; the id-anchor drivers that once
// opened THIS block are gone with the retired carrier — the block stays
// the zone-2 disclosure face, and the no-href-hash law (F-T4-R1) still
// binds every face that remains).
function TimelineList({ detail }: { detail: RunDetailData }) {
  const rows = timelineRows(detail);
  return (
    <ol className="flex flex-col gap-2">
      {rows.length === 0 && (
        <li className="card p-3 text-sm text-ink-soft">
          The current source does not provide this data — this run has no stage records.
        </li>
      )}
      {rows.map((r) => <TimelineRowView key={r.key} row={r} />)}
    </ol>
  );
}

// ------------------------------------------------- zone 2 — the two-track bar
// Segment faces: the SHAPE/CSS carries geometry, the tone table below is
// the StatusChip family's hues moved onto a bar face (done -> success …),
// unknown/neutral never borrows a failure hue. The 1.2% sliver floor is a
// VISUAL minimum for hit-ability; the elapsed fact stays in the title.
const SLIVER_MIN_PCT = 1.2;

// Segment TONES must be STATIC literals: Tailwind's content scan purges
// @layer-components rules whose class names it cannot find verbatim in the
// sources, so the R4 `wt-tone-${status}` template shipped UNSTYLED (V2
// found the built CSS carried zero .wt-tone-* rules — the tracks painted
// empty cream on BOTH the main tree and this worktree). The lookup keeps
// the exact same face mapping (done -> success …), now purge-safe; the
// unknown tone never borrows a failure hue.
const WT_TONE: Record<string, string> = {
  done: "wt-tone-done",
  failed: "wt-tone-failed",
  running: "wt-tone-running",
  unknown: "wt-tone-unknown",
};
function wtTone(status: string): string {
  return WT_TONE[status] ?? "wt-tone-unknown";
}

function segTitle(seg: TrackSegment): string {
  const times = seg.placeable
    ? seg.zeroSpan
      // zeroSpan implies ended != null (the model only sets it on a PARSED
      // end), so the end timestamp always rides the title — a MEASURED
      // zero, stated as such (the §7.1 invalid ledger is its own face).
      ? `${seg.started ? fmtTime(seg.started) : "start not provided"} → ${fmtTime(seg.ended!)} — the recorded end equals the start: zero elapsed span, shown as a tick`
      : seg.invalidSpan
        // V-T carry N-3 (§7.1): the end exists but precedes the start —
        // INVALID (clock skew / mixed-offset raw-lex span). The position
        // is the true start; NO duration is claimed and the zero face is
        // not borrowed (missing ≠ 0 ≠ invalid — three ledgers).
        ? `${seg.started ? fmtTime(seg.started) : "start not provided"} → ${fmtTime(seg.ended!)} — the recorded end is before the start: clock skew, span invalid, no duration claimed`
        : `${seg.started ? fmtTime(seg.started) : "start not provided"} → ${seg.ended ? fmtTime(seg.ended) : "end not provided"}`
    : "Time not provided — placed by sequence order";
  return `${seg.label} · ${seg.kind} · ${seg.status} · ${times}`;
}

function WorkflowBar({ track, runStatus, selectedKey, onSelect }:
  { track: TimelineTrack; runStatus: string; selectedKey: string | null; onSelect: (key: string) => void }) {
  const labelRows = assignLabelRows(track.segments);
  const maxLabelRow = labelRows.reduce((a, r) => (r > a ? r : a), 0);
  return (
    <div className="wt-wrap" data-testid="workflow-bar">
      <div className={`wt-run ${wtTone(["done", "failed", "running", "unknown"].includes(runStatus) ? runStatus : "unknown")}`}
           role="img"
           aria-label="Run span track"
           title={`run span · ${track.run.start ? fmtTime(track.run.start) : "start not provided"} → ${track.run.end ? fmtTime(track.run.end) : "end not proven by the source"}`} />
      <div className="wt-track" role="group" aria-label="Stage segments track">
        {track.segments.map((seg) => (
          <button key={seg.key} type="button"
                  className={`wt-seg ${wtTone(seg.status)}${seg.zeroSpan || seg.invalidSpan ? " wt-seg-tick" : ""}${selectedKey === seg.key ? " wt-seg-selected" : ""}`}
                  style={{ left: `${seg.leftPct}%`, width: `${Math.max(seg.widthPct, SLIVER_MIN_PCT)}%` }}
                  aria-pressed={selectedKey === seg.key}
                  aria-label={`Filter events by stage ${seg.label}`}
                  title={segTitle(seg)}
                  onClick={() => onSelect(seg.key)} />
        ))}
      </div>
      {/* labels ride the segment width — overflow-clipped, so text can
          never collide with a neighbour at any container width (the R4
          <=400px pane law; the full value rides the title). Overlapping
          stage spans (the root worker nesting the delegated ones — a
          backend fact) pack into label ROWS via the pure
          runModel.assignLabelRows interval coloring. */}
      <div className="wt-labels" aria-hidden
           style={{ height: `${16 + maxLabelRow * 14}px` }}>
        {track.segments.map((seg, i) => (
          <span key={`${seg.key}:lab`} className="wt-lab"
                style={{ left: `${seg.leftPct}%`, width: `${Math.max(seg.widthPct, SLIVER_MIN_PCT)}%`,
                         top: `${2 + labelRows[i] * 14}px` }}
                title={seg.label}>{seg.label}</span>
        ))}
      </div>
    </div>
  );
}

function trackCaption(track: TimelineTrack): string {
  const n = track.segments.length;
  if (n === 0) return "The current source provides no stage records for this run.";
  const tally: Record<string, number> = { done: 0, failed: 0, running: 0, unknown: 0 };
  for (const s of track.segments) tally[s.status] = (tally[s.status] ?? 0) + 1;
  const parts = Object.entries(tally).filter(([, c]) => c > 0).map(([k, c]) => `${c} ${k}`);
  const missing = track.segments.filter((s) => !s.placeable).length;
  return `${n} stages · ${parts.join(" · ")} — interrupted never folds into done`
    + (missing > 0 ? ` · ${missing} without usable timestamps placed in sequence order` : "")
    + (track.run.totalMs === null ? " · timestamps do not form a usable window — the bar shows sequence order, not elapsed time" : "");
}

// ------------------------------------------- zone 3 facets + zone 5 blocks
// (R4 shipped these in the right rail; V2 relocates them by FACT FAMILY:
// the relations + evidence-completeness facets are methodology analysis ->
// zone 3; the verification summary TABLE is verification -> zone 5. The
// adapter-evidence ladder face was REMOVED here — owner ruling 12/07
// 「Methodology ladder收」; M6.)
function VerificationTable({ detail }: { detail: RunDetailData }) {
  const counts = verificationStatusCounts(detail.verifications);
  return (
    <section className="ds-panel rd-rail-block" aria-label="Verification summary"
             data-testid="verification-table">
      <h3 className="ds-kpi-label">Verification</h3>
      {counts === null ? (
        <p className="ds-small">No verification records observed — a missing record is not a zero count.</p>
      ) : (
        <table className="ds-table">
          <tbody>
            {VERIFICATION_STATUS_ORDER.map((s) => (
              <tr key={s}>
                <td>
                  <span aria-hidden
                        className={`w-2 h-2 rounded-full mr-1.5 inline-block ${
                          s === "not_observed" ? "bg-warning"
                          : s === "passed" ? "bg-success"
                          : s === "failed" ? "bg-error" : "bg-neutral"}`} />
                  {statusWordV(s)}
                </td>
                <td className="vf-num">{counts[s]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

// v0.0.10.3 — the progress strip. One line, mounted at the head of the
// timeline zone, present IFF a declared phase list exists (recognition
// dividend; law: unobserved phases are the profile's declaration, never a
// future claim; failed never folds into done — statuses consumed verbatim).
export function ProgressStrip({ detail }: { detail: RunDetailData }) {
  const prog = progressFacts(railRows(detail));
  if (!prog) return null;
  const live = deriveRunStatus(detail) === "running";
  const idle = live ? stallSeconds(prog.lastActivity, wallNow()) : null;
  return (
    <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1 mt-1"
         data-testid="progress-strip">
      <b className="text-sm" data-testid="progress-count">
        {prog.done}/{prog.total} phases done
        {prog.failed > 0 && ` · ${prog.failed} failed`}
        {prog.unknown > 0 && ` · ${prog.unknown} unconfirmed`}
      </b>
      {prog.running.map((r) => (
        <span key={r.phase} className="chip" data-testid="progress-now">
          now: {r.phase}{r.workers.length > 0 && ` · ${r.workers.join(", ")}`}
        </span>
      ))}
      {prog.unobserved.length > 0 && (
        <span className="ds-small text-ink-soft" data-testid="progress-declared">
          {prog.unobserved.length} declared, not yet observed: {prog.unobserved.join(", ")}
        </span>
      )}
      {idle !== null && idle >= 300 && (
        <span className="ds-small text-warning" data-testid="progress-idle">
          no event for {idle >= 3600 ? `${Math.floor(idle / 3600)}h ` : ""}{Math.max(1, Math.round((idle % 3600) / 60))}m
        </span>
      )}
      {live && idle === null && (
        <span className="ds-small text-ink-soft">last activity: time not provided</span>
      )}
    </div>
  );
}

export function RelationsBlock({ detail }: { detail: RunDetailData }) {
  // v0.0.10 M9 (owner ruling 12/07 「把relations做成能fold起來」): the house
  // disclosure idiom (TaskHierarchy/V3 family — aria-expanded BUTTON, the
  // fact-gated body rides {open && …}, never a hidden-while-mounted
  // duplicate). First-paint rule is the PURE relationsDisclosure (model
  // law: facts are never folded away by default — empty is the folded
  // case, and it stays one Enter away). Keyboard: native Tab + Enter/Space
  // on the button; Escape folds (house a11y law). Touch floor: the
  // min-h-[40px] carrier class, same face the fact-stream summary ships.
  const edges = detail.relations ?? [];
  const fold = relationsDisclosure(edges.length);
  const [open, setOpen] = useState(fold.open);
  return (
    <section className="ds-panel rd-rail-block" aria-label="Relations"
             data-testid="relations-list">
      <button type="button" data-testid="relations-toggle"
              aria-expanded={open}
              onClick={() => setOpen((v) => !v)}
              onKeyDown={(e) => { if (e.key === "Escape") setOpen(false); }}
              className="w-full text-left min-h-[40px] px-3 py-1 flex flex-wrap items-center gap-2 cursor-pointer">
        <span className="ds-kpi-label">{fold.summary}</span>
        <span className="ml-auto text-xs text-ink-soft shrink-0" aria-hidden>{open ? "▾" : "▸"}</span>
      </button>
      {open && (
        edges.length === 0 ? (
          <p className="ds-small">No relations observed — the derivation carried no edges for this run.</p>
        ) : (
          <ul className="vp-steps list-none m-0 p-0">
            {edges.map((e, i) => (
              <li key={`${e.kind}:${e.a_id}:${e.b_id}:${i}`}
                  className="text-xs flex flex-wrap items-center gap-1.5 py-1 min-w-0">
                <span aria-hidden className={`w-2 h-2 shrink-0 rounded-full ${e.strength === "confirmed" ? "bg-success" : "bg-info"}`} />
                <span className="font-mono text-ink">{e.kind}</span>
                <span className="text-ink-soft truncate-1" title={`${e.a_type}: ${e.a_id}`}>{e.a_type} {shortId(e.a_id)}</span>
                <span aria-hidden className="text-ink-soft">→</span>
                <span className="text-ink-soft truncate-1" title={`${e.b_type}: ${e.b_id}`}>{e.b_type} {shortId(e.b_id)}</span>
                <span className="text-ink font-semibold">{strengthWord(e.strength)}</span>
                {e.basis && <span className="text-ink-soft truncate-1 max-w-full" title={e.basis}>· {e.basis}</span>}
              </li>
            ))}
          </ul>
        )
      )}
    </section>
  );
}

function CompletenessBlock({ detail, ruleHits }:
  { detail: RunDetailData; ruleHits?: number }) {
  // The SAME model output the zone-1 badge renders (single derivation,
  // two faces) — no new copy table, no restated wording law.
  const badge = overviewBadges(detail, { ruleHits })[3];
  return (
    <section className="ds-panel rd-rail-block" aria-label="Evidence completeness"
             data-testid="evidence-completeness">
      <h3 className="ds-kpi-label">Evidence completeness</h3>
      {/* The model's state WORD renders through redactString like every
          other channel face (CF-T5.1 discipline; masking is a no-op on
          the enum words). */}
      <p className="text-xs text-ink flex flex-wrap items-center gap-2">
        <Badge tone={badge.tone} title={badge.source}>
          <span className="font-mono truncate-1">{redactString(badge.value).text}</span>
        </Badge>
        {badge.note && <span className="text-ink-soft truncate-1 max-w-full" title={badge.note}>{badge.note}</span>}
      </p>
    </section>
  );
}

// ------------------------------------------------------------ zone 1 — overview
// The compact identity card: task first, then the derived-state strip. Goal
// / Model / Workers each read ONE wire field family through the pure
// runModel facets; no carrier => the established honest-absent sentence
// (缺 != 0; never a blank, never an invented value).
function RunOverview({ detail, evidenceCount }:
  { detail: RunDetailData; evidenceCount?: number }) {
  const timing = deriveRunTiming(detail);
  const models = runLevelModels(detail);
  const workers = runLevelWorkers(detail);
  const goals = runLevelGoals(detail);
  const hasTitle = Boolean(detail.title?.trim());
  const durTitle = timing.durationText
    ? "duration derives from proven stage terminal timestamps"
    : timing.partial
      ? "end time: source incomplete — stages are still open"
      : "no provable end timestamp on the source — duration stays unrendered";
  return (
    <section aria-label="Run overview" data-testid="run-summary" className="ds-panel">
      <div className="flex flex-wrap items-start gap-x-6 gap-y-2">
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold text-ink truncate-1 max-w-[560px]"
              title={fullValueTitle(hasTitle ? detail.title : null)}>
            {hasTitle ? detail.title : UNTITLED}
          </h1>
          <div className="flex flex-wrap items-center gap-2 mt-1.5">
            <StatusChip status={deriveRunStatus(detail)} />
            <MethodologyBadge methodology={detail.methodology} />
            <NoDevActivityChip devActivity={detail.dev_activity} />
          </div>
        </div>
        <div className="shrink-0 md:text-right ml-auto">
          <div className="ds-kpi-num wt-dur" title={durTitle}>{timing.durationText ?? "—"}</div>
          <p className="ds-small">{timing.started ? `started ${fmtTime(timing.started)}` : "started — not provided by the current source"}</p>
        </div>
      </div>
      <div className="rd-kv" data-testid="run-overview-facts">
        <div className="rd-kv-cell">
          <span className="ds-kpi-label">Model</span>
          {models.length > 0 ? (
            <code className="rd-kv-mono truncate-1 max-w-[320px]" title={models.join(", ")}>{models.join(", ")}</code>
          ) : (
            <span className="ds-small">Not provided by the current source</span>
          )}
        </div>
        <div className="rd-kv-cell">
          <span className="ds-kpi-label">Workers</span>
          {workers.ids.length > 0 ? (
            <span className="flex flex-wrap items-center gap-1.5 min-w-0">
              <span className="rd-kv-num" data-testid="run-worker-count">{workers.ids.length}</span>
              {workers.ids.map((id) => (
                <span key={id} className="chip font-mono max-w-full" title={id}>
                  <span className="truncate-1">{shortId(id)}</span>
                </span>
              ))}
              <span className="ds-small">worker session recorded on {workers.recordedOn}/{workers.totalStages} stages</span>
            </span>
          ) : (
            <span className="ds-small">Not provided by the current source</span>
          )}
        </div>
        <div className="rd-kv-cell">
          <span className="ds-kpi-label">Goal</span>
          {goals.length === 1 ? (
            <span className="rd-kv-text truncate-1 max-w-[420px]" title={redactString(goals[0]).text}>
              {redactString(goals[0]).text}
            </span>
          ) : goals.length > 1 ? (
            <span className="ds-small">{goals.length} stage goals — each stage lists its own in the timeline fact stream</span>
          ) : (
            <span className="ds-small">Not provided by the current source</span>
          )}
        </div>
        <div className="rd-kv-cell">
          <span className="ds-kpi-label">Window</span>
          <span className="rd-kv-text flex flex-wrap gap-x-3">
            <span>Start: {timing.started ? fmtTime(timing.started) : "Not provided by the current source"}</span>
            {timing.ended ? (
              <>
                <span>End: {fmtTime(timing.ended)}</span>
                {timing.durationText && <span>Duration: {timing.durationText}</span>}
              </>
            ) : timing.partial ? (
              <span>End time: source incomplete — stages are still open</span>
            ) : (
              <span>End: not provided by the current source</span>
            )}
          </span>
        </div>
      </div>
      {/* four independent badges (run / recognition / outcome / evidence) —
          law: never a single green; the strip is ONE compact row now (the
          cells stay the same model-driven faces). */}
      <div className="rd-badges mt-3">
        <OverviewBadges detail={detail} ruleHits={evidenceCount} />
      </div>
      <div className="flex items-center gap-2 min-w-0 mt-1">
        {/* run_id = identifier: one line + ellipsis; the FULL value rides
            title AND the CopyButton (v0.0.4.1 T1). */}
        <p className="text-xs text-ink-soft font-mono truncate-1" title={detail.run_id}>{detail.run_id}</p>
        <CopyButton text={detail.run_id} />
      </div>
    </section>
  );
}

// ---------------------------------------------- zone 6 — the raw event stream
// Paged GET /runs/{id}/events walk (existing api.ts listRunEvents), loaded
// on demand with a 「load next page」 cursor — no fabricated windowing.
// kind / 狀態 columns show the CANONICAL values verbatim; the row expands
// INLINE into the payload as the page's SECONDARY tier (zone-6 inspector:
// .ev-inspect + .rd-secondary ride the caption type step + soft ink + the
// accent rule), through the same payloadPreview masking discipline as the
// evidence drill (masked by default; raw ride the panel's toggle, not
// here). The V2 search + kind/worker selects are CLIENT-side passes over
// the LOADED pages, routed through the pure filterRawEvents (field text
// equality / substring ONLY — no clock, no derivation in the view).
const EVENTS_PAGE_SIZE = 50;

function eventStatusText(e: CanonicalEvent): string {
  const s = e.payload.status;
  return typeof s === "string" && s !== "" ? s : "—";
}
function eventNameText(e: CanonicalEvent): string | null {
  const s = e.payload.name;
  return typeof s === "string" && s !== "" ? s : null;
}

function EventRow({ event }: { event: CanonicalEvent }) {
  const [open, setOpen] = useState(false);
  const prev = payloadPreview(event.payload);
  const dense = eventDensity(event.kind) === "compact";
  const name = eventNameText(event);
  return (
    <li className="ev-row">
      <button type="button"
              onClick={() => setOpen((v) => !v)}
              aria-expanded={open}
              className={`ev-btn${dense ? " ev-btn-dense" : " ev-btn-full"}${open ? " ds-row-selected" : ""}`}
      >
        <span className="ds-mono shrink-0">{fmtTime(event.occurred_at)}</span>
        <span className="chip font-mono max-w-full shrink-0" title={event.kind}>
          <span className="truncate-1">{event.kind}</span>
        </span>
        {name && <span className="font-mono text-ink truncate-1 min-w-0" title={name}>{name}</span>}
        {!dense && <span className="font-mono text-xs text-ink-soft">seq {event.seq}</span>}
        <span className="text-xs text-ink truncate-1 min-w-0">{eventStatusText(event)}</span>
        <span className="ml-auto font-mono text-xs text-ink-soft truncate-1 max-w-[45%]"
              title={event.source.raw_ref}>{event.source.raw_ref}</span>
        <span className="text-xs text-ink-soft shrink-0" aria-hidden>{open ? "▾" : "▸"}</span>
      </button>
      {open && (
        <div className="ev-inspect rd-secondary mt-1 mb-2 flex flex-col gap-1" data-testid="event-inspector">
          <p className="text-xs text-ink card band-muted px-2 py-1">
            {prev.truncated ? "Truncated excerpt — get the full payload via the events endpoint pages" : "Full payload below"}
          </p>
          <p className="text-xs text-ink-soft">
            {prev.masked ? "Content masked by the display layer — credential patterns" : "No common credential pattern detected — showing raw text"}
          </p>
          <pre className="whitespace-pre-wrap break-all band-muted rounded p-2 max-h-64 overflow-auto text-ink">{prev.maskedText}</pre>
          {/* evidence line: canonical event anchor + raw pointer — the
              drill path to the /events pages stays the payloadPreview
              walk above; nothing new is claimed. */}
          <p className="text-xs flex flex-wrap items-center gap-2 min-w-0">
            <span className="ds-kpi-label">evidence</span>
            <span className="font-mono text-ink truncate-1" title={event.event_id}>
              canonical #{event.seq} · {shortId(event.event_id)}
            </span>
            <code className="font-mono text-ink truncate-1 max-w-[45%]" title={event.source.raw_ref}>{event.source.raw_ref}</code>
            <CopyButton text={event.source.raw_ref} />
          </p>
        </div>
      )}
    </li>
  );
}

function EventsSection({ ds, runId, stage, onClearStage }:
  { ds: DataSourceEntry; runId: string; stage: TimelineRow | null; onClearStage: () => void }) {
  const [items, setItems] = useState<CanonicalEvent[]>([]);
  const [nextAfterSeq, setNextAfterSeq] = useState<number | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // V2 zone-6 narrowing state — pure client-side passes over LOADED pages.
  const [query, setQuery] = useState("");
  const [kindFilter, setKindFilter] = useState("");
  const [workerFilter, setWorkerFilter] = useState("");

  const fetchPage = useCallback(async (after: number | undefined) => {
    setLoading(true);
    setError(null);
    try {
      const p = await listRunEvents(ds, runId, after, EVENTS_PAGE_SIZE);
      setItems((acc) => (after === undefined ? p.items : [...acc, ...p.items]));
      setNextAfterSeq(p.next_after_seq);
      setLoaded(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [ds, runId]);

  useEffect(() => { void fetchPage(undefined); }, [fetchPage]);

  const canNarrow = Boolean(stage?.sessionId);
  const shown = stage && canNarrow ? items.filter((e) => eventMatchesStage(e, stage)) : items;
  const tally = stage ? stageFilterTally(items, stage) : null;
  const v2: RawEventFilter = { query, kind: kindFilter, workerId: workerFilter };
  const visible = filterRawEvents(shown, v2);
  const filtersActive = query.trim() !== "" || kindFilter !== "" || workerFilter !== "";
  const clearV2 = () => { setQuery(""); setKindFilter(""); setWorkerFilter(""); };

  return (
    <section aria-label="Raw event stream" data-testid="events-page">
      <p className="text-xs text-ink-soft mb-2">
        The bottom-layer fact stream, paged — kind / status are canonical verbatim values; an expanded row is that event's payload after display-layer masking. Right column: raw_ref source pointers. Rows fold by kind: tool-plane rows ride one compact line, message / status rows breathe.
      </p>
      <div className="rd-filters" data-testid="raw-event-filters">
        <Input type="search" data-testid="v2-search" className="rd-search"
               value={query} onChange={(e) => setQuery(e.target.value)}
               placeholder="Search kind, name, status, raw_ref…"
               aria-label="Search loaded events by kind, name, status, raw_ref" />
        <Select data-testid="v2-filter-kind" value={kindFilter}
                onChange={(e) => setKindFilter(e.target.value)} aria-label="Filter by event kind">
          <option value="">All kinds</option>
          {distinctEventKinds(shown).map((k) => <option key={k} value={k}>{k}</option>)}
        </Select>
        <Select data-testid="v2-filter-worker" value={workerFilter}
                onChange={(e) => setWorkerFilter(e.target.value)} aria-label="Filter by worker">
          <option value="">All workers</option>
          {distinctEventWorkers(shown).map((w) => <option key={w} value={w}>{shortId(w)}</option>)}
        </Select>
        {filtersActive && (
          <Button variant="secondary" className="px-2 text-xs" data-testid="v2-clear-filters" onClick={clearV2}>
            Clear search / filters ✕
          </Button>
        )}
      </div>
      <p className="ds-small mb-2" data-testid="v2-filter-scope">
        {filtersActive
          ? `Showing ${visible.length} of ${shown.length} loaded events — search and filters are client-side passes over the loaded pages only; the Load-next-page walk still covers the full stream. The event clock is not a search field.`
          : `Search and the kind / worker selects are client-side passes over the loaded pages only; the Load-next-page walk still covers the full stream. The event clock is not a search field.`}
      </p>
      {stage && (
        <p className="text-xs text-ink mb-2 flex flex-wrap items-center gap-2" data-testid="stage-filter-note">
          <span aria-hidden className="w-2 h-2 rounded-full bg-info" />
          <span>Filtered by stage <span className="font-semibold">{stage.label}</span></span>
          {canNarrow && tally && (
            <span className="text-ink-soft">
              — {tally.matched} of {items.length} loaded events carry this worker id; {tally.otherWorker} belong to other workers, {tally.noCarrier} have no worker carrier. Pagination walks the full stream.
            </span>
          )}
          {!canNarrow && (
            <span className="text-ink-soft">— this stage carries no worker id: the stream cannot be narrowed.</span>
          )}
          <Button variant="secondary" className="px-2 text-xs" onClick={onClearStage}>Show all events ✕</Button>
        </p>
      )}
      {error && (
        // V4b state audit: a failed page walk is an ERROR panel with a
        // retry affordance (the shared ErrorPanel pattern), never a bare
        // sentence the reader cannot act on — and never a spinner forever.
        <ErrorPanel message={`Event load failed: ${error}`}
                    onRetry={() => void fetchPage(undefined)} />
      )}
      {loading && !loaded && <p className="text-sm text-ink-soft">Loading…</p>}
      {loaded && visible.length === 0 && (
        <p className="text-sm text-ink-soft">
          {stage && filtersActive
            ? "No loaded events match this stage AND the search / filters — the next pages may carry more."
            : stage
              ? "No loaded events match this stage — the next pages may carry more."
              : filtersActive
                ? "No loaded events match the search / filters — the next pages may carry more."
                : "No canonical events to list for this run yet."}
        </p>
      )}
      {loaded && visible.length === 0 && filtersActive &&
        queryLooksLikeClock(query) && (
          // v2-review MEDIUM-1: rows visibly carry timestamps, so the
          // natural query is the forbidden one — the zero-hit state says
          // so instead of reading as a broken search. No time-window is
          // added: F-R4-R2 stands.
          <p className="text-sm text-ink" role="note" data-testid="v2-clock-hint">
            Your search looks like a time. Rows display their clock, but the event clock is not a search field — the searchable text is kind, name, status, seq and raw_ref.
          </p>
      )}
      <ul className="ev-list">
        {visible.map((e) => <EventRow key={e.event_id} event={e} />)}
      </ul>
      {nextAfterSeq !== null && (
        <Button variant="secondary" className="self-start px-3 mt-2"
                disabled={loading} onClick={() => void fetchPage(nextAfterSeq)}>
          {loading ? "Loading…" : "Load next page ▼"}
        </Button>
      )}
    </section>
  );
}

// ------------------------------------------------------------------ zones
export default function RunDetail({ runId, invalidateSignal, datasourceEndpoint }:
  { runId: string; invalidateSignal?: number; datasourceEndpoint?: string }) {
  // v0.0.6.1: endpoint change -> fresh registry snapshot; `load`'s [ds] dep
  // turns that into exactly one refetch against the NEW instance.
  const ds = useDatasourceEntries(datasourceEndpoint);
  const [detail, setDetail] = useState<RunDetailData | null>(null);
  const [interp, setInterp] = useState<InterpretationResponse | null>(null);
  const [interpError, setInterpError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  // F-T4-R1: skeleton-tier honesty chip state — true only when the events
  // probe POSITIVELY saw metadata.tier == "skeleton" (see load below).
  const [skeletonRun, setSkeletonRun] = useState(false);
  const [loading, setLoading] = useState(true);
  // zone-2 stage selection (the only view-level filter state besides the
  // zone-6 search/selects): a key into timelineRows; zone 6 filters through
  // the worker carrier. Reset with the run identity.
  const [stageKey, setStageKey] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!ds[0]) return;
    setLoading(true);
    setError(null);
    try {
      // CT2: the interpretation fetch failure is KEPT, not swallowed —
      // the panel shows the load-failure face + retry instead of pretending
      // the run has no records. The run detail itself still renders.
      // F-T4-R1 tier probe: no chip == full tier is the STATED rule — the
      // live collector stamps metadata.tier ("full"|"skeleton") on every
      // event and the importer arm omits the key, so an unmarked run is
      // full. A failed events probe likewise renders no chip: the label
      // rides positive evidence only, never an inference from a broken
      // fetch (and never claims skeleton without seeing the marker).
      const [d, i, skeleton] = await Promise.all([
        fetchRunDetail(ds[0], runId),
        getRunInterpretation(ds[0], runId).then(
          (r) => ({ ok: true as const, r }),
          (e: unknown) => ({ ok: false as const,
                             message: e instanceof Error ? e.message : String(e) })),
        findSkeletonTier((afterSeq, limit) => listRunEvents(ds[0], runId, afterSeq, limit))
          .then((r) => r.skeleton, () => false),
      ]);
      setDetail(d);
      setSkeletonRun(skeleton);
      if (i.ok) { setInterp(i.r); setInterpError(null); }
      else { setInterp(null); setInterpError(i.message); }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [ds, runId]);

  useEffect(() => { void load(); }, [load]);
  // SSE frame -> refetch this detail (no fake rows)
  useEffect(() => {
    if (invalidateSignal) void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invalidateSignal]);
  // run switch -> drop a stale stage selection (the host keys this component
  // by runId, so this effect is the belt-and-braces half).
  useEffect(() => { setStageKey(null); }, [runId]);

  if (error) return <ErrorPanel message={error} onRetry={() => void load()} />;
  // V4b state audit: an empty registry would otherwise strand the page in
  // the loading face forever (load() cannot fire without a datasource).
  // Stated absence, with the route to the fix — never a spinner-forever.
  if (!ds[0] && !detail) {
    return (
      <p className="card p-6 text-center text-ink-soft" data-testid="no-datasource">
        {NO_DATASOURCE_TEXT}
      </p>
    );
  }
  if (loading && !detail) return <p className="text-sm text-ink-soft">Loading…</p>;
  if (!detail) return null;

  // THE split (Review Focus 4): keyed on the presence of the additive
  // steps key — with the ONE v0.0.7.1 exception inside railRows():
  // recognition "ambiguous" forces the generic view even when the server
  // ships steps (the methodology projection stays deterministic per R13).
  const rail = railRows(detail);
  // v0.0.11 K5 (§4b): the PURE projection — the ui_plan is generated
  // from the wire data (declared graph + observation face + declared
  // reserved groups); the carrier dispatch below reads the plan ONLY.
  // view_hints ride as the pure input: the wire carry is a RECORDED
  // gap (later knife) — until then the plan's hint slots are
  // unspecified and the carrier defaults to the observation-face rail
  // (the built-in example IS rail, §4c).
  const plan = project({
    graph: detail.steps?.graph ?? null,
    phases: detail.steps?.phases ?? null,
    orderNotes: detail.steps?.order_notes ?? null,
    reservedGroups: detail.steps?.reserved_groups ?? null,
  });
  // Generic arm only: the §5.4 wording card (recognized/absent/null render
  // nothing — the existing view already states what it observed). V2
  // relocates it from the timeline to zone 3: it is a METHODOLOGY fact,
  // not a geometry fact.
  const recCard = rail ? null : recognitionCopy(detail.recognition);

  const rows = timelineRows(detail);
  const track = timelineTrack(detail);
  const selectedRow = rows.find((r) => r.key === stageKey) ?? null;
  const evidenceCount = interp?.current?.evidence.length;
  // M5 (owner 12/07 「要」): the section-anchor roster is the ONE pure
  // derivation (anchorModel) over the same datasource gate the zones use
  // — a chip exists iff its section is on the page. The jump is a button
  // + getElementById + scrollIntoView, NEVER an href hash (F-T4-R1). The
  // in-view highlight is deliberately OMITTED: an IntersectionObserver
  // branch would be JS state the fact-gated chrome does not need (the
  // placement truth is the roster itself; 位置正確 > cleverness) — ruling
  // documented in .superpowers/sdd-v010/m5-report.md.
  const anchors = sectionAnchors({ hasDatasource: Boolean(ds[0]) });
  const jumpToSection = (id: string) => {
    document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return (
    <div className="flex flex-col gap-4 min-w-0 rd-root">
      <a href="#/runs" className="btn btn-secondary self-start">← Back to Runs</a>

      {/* zone 1 — Run Overview: the task identity card, first on screen */}
      <div data-testid="run-overview">
        <Section label="Run Overview" id="run-overview-heading">
          <RunOverview detail={detail} evidenceCount={evidenceCount} />
        </Section>
      </div>

      {/* M5 — section anchor chips (owner 12/07 「要」): the strip sits as
          its OWN row directly UNDER the Run Overview section and BEFORE
          the deeper zones. It lists ONLY the sections currently rendered
          (fact-gated roster above — no chip ever points at an absent
          face); labels are the sections' accessible names (EN law, zero
          parentheses); one real <button> per chip, in tab order, Enter
          activates natively; aria-current is deliberately ABSENT (this is
          a jump list, not a tablist). No collapse mechanism ships here —
          the chips only navigate (controller ruling 12/07). */}
      {anchors.length > 0 && (
        <nav className="rd-anchors" aria-label="Section anchors" data-testid="section-anchors">
          {anchors.map((a) => (
            <button key={a.id} type="button" className="rd-anchor"
                    onClick={() => jumpToSection(a.id)}>
              {a.label}
            </button>
          ))}
        </nav>
      )}

      {/* zone 2 — Execution Timeline: the two-track proportional bar stays
          the single horizontal geometry view for EVERY run. The cockpit rail
          MOVED to zone 3 (V2: methodology UI is a methodology fact family,
          not timeline geometry). The stage fact list stays folded under the
          bar (density budget: first viewport = zones 1-2). */}
      <div data-testid="execution-timeline">
        <Section label="Execution Timeline" id="execution-timeline-heading">
          <section aria-label="Workflow timeline" data-testid="workflow-timeline" className="ds-panel">
            <div className="flex flex-wrap items-baseline gap-2">
              <span className="ds-kpi-label">Workflow timeline</span>
              <span className="ds-small ml-auto">width = elapsed · top track: run · bottom: stages · click a stage to filter events</span>
            </div>
            <ProgressStrip detail={detail} />
            {!rail && workerLinkUnconfirmed(detail) && (
              <p className="text-xs text-ink" data-testid="worker-link-note">
                {WORKER_LINK_UNCONFIRMED_TEXT}
              </p>
            )}
            <WorkflowBar track={track} runStatus={deriveRunStatus(detail)} selectedKey={stageKey}
                         onSelect={(k) => setStageKey((cur) => (cur === k ? null : k))} />
            <p className="ds-small mt-4">{trackCaption(track)}</p>
            {methodologyState(detail.methodology) === "unrecognized" && !rail && (
              <p className="ds-small mt-1">methodology unrecognized — the timeline lists facts only</p>
            )}

            <details id="fact-stream" className="card p-3 mt-2">
              <summary className="min-h-[40px] font-semibold text-ink cursor-pointer">
                Factual stream — run timeline
              </summary>
              <p className="text-xs text-ink-soft mt-1 mb-2">
                Nodes = stages, sorted by start time; unparseable times sort last, tagged "Time not provided" — never a fabricated timestamp. Expand a node for that worker's activity rows.
              </p>
              <TimelineList detail={detail} />
            </details>
          </section>
        </Section>
      </div>

      {/* zone 3 — Methodology: the methodology-specific UI as a full-width
          zone. Recognized runs: the cockpit rail is THIS zone's carrier
          (phases, steps, evidence, drawer, recycle arcs — keep-mounted law
          intact). Unrecognized runs: the honest generic statement (the
          recognition card with its rule-hit evidence chips) plus the
          interpretation panel. Facet sub-column: relations (M9 — a
          disclosure: count on the summary row, folded collapses to it,
          evidence completeness takes the flow) + evidence
          completeness — the same rd-cols container-query split face the
          R4 page shipped (CSS only, zero JS width branching). */}
      <div data-testid="methodology-zone">
        <Section label="Methodology" id="methodology-heading">
          {/* M6 (owner ruling 12/07 「段落順序怪」): the recognition status
              card mounts FIRST in this zone — the run's identity
              statement reads before its task tree. Fact gate UNCHANGED
              (rail ? null : recognitionCopy — generic arm only); the
              block was lifted verbatim from below TaskHierarchy, zero
              other losses. */}
          {recCard && (
            <div className="ds-panel p-3 mb-3" aria-label="Recognition status" data-testid="recognition-status">
              <div className="flex flex-wrap items-center gap-2">
                <span aria-hidden className="w-2 h-2 rounded-full bg-neutral" />
                <span className="chip font-mono">
                  <span className="truncate-1">{recCard.label}</span>
                </span>
                <span className="text-sm text-ink">{recCard.note}</span>
              </div>
              {/* 辨識解釋＝陳列實際命中的證據（rule hits 列），不畫假
                  stage；證據為空時如實說未觀察到，不補猜。 */}
              <p className="text-xs text-ink-soft w-full mt-1">
                The observed evidence rows below explain why attribution is impossible — counts are never completion evidence:
              </p>
              <span className="flex flex-wrap gap-1.5" data-testid="recognition-evidence">
                {(interp?.current?.evidence ?? []).length === 0
                  ? <span className="text-xs text-ink-soft">No methodology evidence events observed</span>
                  : interp?.current?.evidence.map((e, i) => (
                      <span key={`${e.ref}:${i}`} className="chip font-mono max-w-full" title={e.value}>
                        <span className="truncate-1">{e.value}</span>
                      </span>
                    ))}
              </span>
            </div>
          )}
          {/* v0.0.9 H2 (audit amendment F-1): the Task Hierarchy section
              mounts on the fact-gated `tasks` KEY — OUTSIDE the rail
              branch, on BOTH arms — so an unrecognized run with task
              facts renders its tree exactly like a recognized one. The
              empty/partial states are the component's own honest faces.
              M6 (owner ruling 12/07): now rides SECOND in this zone,
              below the recognition status card — gate untouched. */}
          <div className="mb-3">
            <TaskHierarchy detail={detail} />
          </div>
          {rail && ds[0] && (
            <div className="wt-rail-companion">
              <span className="ds-kpi-label">Methodology workflow face — projected from the run's declared profile data</span>
              {/* v0.0.11 K5 (§4b/§4c; Roy 12/12 — no backward compat):
                  the carrier is PICKED BY THE PROJECTOR from the
                  declared layout slot. The methodology-specific carrier
                  is DELETED (zero trace): every run — the built-in
                  example included — renders through the generic
                  projected path (the rail arm is the observation-face
                  default). NO face is keyed on a run's identity — the
                  plan is generated from wire data only. The gate itself
                  is the Review-Focus-4 law, unchanged: the split keys
                  on presence of the additive steps key (railRows) +
                  the data source — NOT on any methodology name. */}
              {plan.carrier === "dag" ? (
                <WorkflowDag plan={plan} />
              ) : plan.carrier === "strip" ? (
                <WorkflowStrip plan={plan} />
              ) : (
                <WorkflowRail plan={plan} />
              )}
            </div>
          )}
          <div className="rd-cols">
            <div className="min-w-0 flex flex-col gap-4">
              {ds[0] && <InterpretationPanel ds={ds[0]} runId={runId} data={interp}
                                             error={interpError}
                                             skeletonRun={skeletonRun}
                                             onRetry={() => void load()} />}
            </div>
            <aside className="rd-rail" aria-label="Methodology facets" data-testid="methodology-rail">
              <RelationsBlock detail={detail} />
              <CompletenessBlock detail={detail} ruleHits={evidenceCount} />
            </aside>
          </div>
        </Section>
      </div>

      {/* zone 4 — Verification: v0.0.9 §5.2 reading order places the
          rework/verification outcome-evidence family BEFORE artifacts —
          the ZONE-level law is UNCHANGED by M6.
          M6 (owner ruling 12/07 「段落順序怪」): the INTRA-ZONE order is
          rollup TABLE → records loop → run-level REWORK LAST —
          repetition rides after outcomes (the observed oddity was rework
          mounted before the table/records). The adapter-evidence LADDER
          is REMOVED per the 12/07 「Methodology ladder收」 ruling; the
          pure verificationLadderRows derivation stays pinned in
          stepsModel (model law untouched), retired from this face only.
          Results + evidence stay ONE family — each face reads its own
          pinned model; no fact family renders twice.
          v0.0.9 W1 (§3.3, routed by the H2-ledger F-2 note): the run-level
          Rework section rides THIS family — verification and rework are
          one outcome-evidence story, and the section is fact-gated on the
          `rework` key, so it renders on both the recognized and generic
          arms. The dashboard keeps its hotspots; no metric is duplicated. */}
      <div data-testid="verification-zone">
        <Section label="Verification" id="verification-heading">
          <div className="flex flex-col gap-4">
            <VerificationTable detail={detail} />
            <VerificationPanel detail={detail} />
            {ds[0] && <ReworkSection ds={ds[0]} detail={detail} />}
          </div>
        </Section>
      </div>

      {/* zone 5 — Artifacts: its OWN zone (R4 shipped it as a sub-block
          of the events flow column — review §2: actual outputs get real
          prominence). The lane's ds-sect heading IS the zone label: one
          heading carrier, and the three-state machine is UNTOUCHED.
          v0.0.9 §5.2: the lane reads AFTER the rework/verification
          evidence — outputs are the detail layer, outcomes the story. */}
      <div data-testid="artifacts-zone">
        {ds[0] && <ArtifactLane ds={ds[0]} detail={detail} />}
      </div>

      {/* zone 6 — Raw Events LAST: the bottom-layer fact stream (paged
          walk unchanged) + the V2 search / kind / worker selects + the
          stage-click narrowing integration (zone-2 bar -> carrier filter,
          the pinned carrier line is byte-equal) + the inline inspector as
          the page's clearly secondary tier. */}
      <Section label="Raw Events" id="raw-events-heading">
        {ds[0] && <EventsSection ds={ds[0]} runId={runId} stage={selectedRow}
                                  onClearStage={() => setStageKey(null)} />}
      </Section>
    </div>
  );
}
