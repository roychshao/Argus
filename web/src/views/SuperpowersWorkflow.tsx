// SuperpowersWorkflow — v0.0.6 T4f2 COCKPIT-RAIL view (design §5.5 R6
// amendment; owner-approved mock .superpowers/sdd-v006/mock-sp-v2.html plus
// the five controller vision-audit corrections C1–C5). Rendered by RunDetail
// IFF the RunDetail response carries the additive `steps` key (railRows()
// non-null — the ONLY gate; Review Focus 4). Replaces the v1 stacked-list
// layout (2e4a95c) — the pure layer (stepsModel.ts) and its tests are
// UNCHANGED; only the visual structure moved here.
//
// R6 structure laws:
//  * hero = ONE horizontal workflow rail (<=40% of the first screen): the
//    dimmed dashed bootstrap PRE-node + the declared phases in passthrough
//    order; meta is a footnote SENTENCE under the rail, never a row;
//  * each node = ONE status glyph — the SHAPE encodes the state (check-disc
//    done / dashed-minus unobserved / pulse-ring running / cross failed)
//    plus label + status WORD under the node (C4 — no stacked extra dots);
//    a legend row under the rail covers the four glyphs AND the connector
//    grammar (C2: solid done→done, dashed else, dotted arc = 回收觀察);
//  * click / Enter / arrow-key on a node opens the RIGHT sticky drawer
//    (>=1280px) or the below-rail drawer: header glyph + phase + status chip
//    + close, span + 實例觀察 N 次, fixed-width mono timestamp instance rows
//    (C3), the verification strip (EMPTY_HINTS_TEXT reused), evidence count
//    + 查看全部證據;
//  * C5 / F-T4-R1: in-app jumps are NEVER href hashes (the hash router
//    unmounts this view on one) — every jump is a <button> driving
//    details.open + scrollIntoView. No `href="#x"` exists in this file.
//  * C1: whitespace + hairline partitions, NOT nested rounded cards — the
//    drawer is the one floated bordered surface; the rail band rides
//    border-block hairlines only.
//  * <640px the rail becomes a vertical spine (CSS media query, same
//    glyphs, zero JS width-branching).
// Presentation laws (wording iron law — Global Constraints), carried:
//  * phase order passes through VERBATIM (steps.py first-appearance order);
//  * unobserved == observed-absence -> neutral, NEVER a red/warning hue;
//    unknown -> 「狀態未確認」; repeats -> 「第 N 次觀察」; rework ->
//    「順序：a→b（回收觀察）」 only, cause never named; no timestamp ->
//    「時間未提供」; delegation == worker_id != run root (openapi).
// Colors: var(--color-*) / token-backed utilities only; StatusChip keeps the
// SOLE tone table for done/failed/running chips (design-system §1-2).
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { KeyboardEvent as ReactKeyboardEvent, ReactElement } from "react";
import type { DataSourceEntry, RunDetail as RunDetailData } from "../api";
import type { RunStatus } from "../api";
import {
  BOOTSTRAP_GROUP, BOOTSTRAP_NOTE, EMPTY_HINTS_TEXT,
  META_CAPTION, META_GROUP,
  PHASE_UNKNOWN_TEXT, PHASE_UNOBSERVED_TEXT, TIME_MISSING_TEXT,
  UNASSOCIATED_LABEL,
  delegationText, hintResultText, hintRows, orderNoteText, ordinalText,
  railRows, splitRail, stepRowDisplay, workerLinkUnconfirmed,
  WORKER_LINK_UNCONFIRMED_TEXT, type HintRow, type RailPhase,
} from "../stepsModel";
import { shortId } from "../evidence";
import { EvidenceDrill } from "./InterpretationPanel";
import { StatusChip, fmtTime } from "./shared";
import WorkflowLanes from "./WorkflowLanes";
import { buildWorkflowView, type WorkflowView, type WfMarker } from "../workflowView";
import { REWORK_LINKAGE_COPY, REWORK_SIGNAL_WORDS } from "../reworkModel";
import { TASK_TIME_ABSENT_TEXT, fmtDuration, taskStatusView, taskTiming } from "../tasksModel";
import {
  SDD_EMPTY_LIST_TEXT, SDD_EMPTY_TEXT, SDD_RUN_LEVEL_LABEL,
  SDD_SECTION_LABEL, SDD_TIER_WORDS, SDD_UNATTRIBUTED_WORD,
  chipsForPhase, sddEvidenceView, sddOverflowTitle, sddOutcomeWord, sddStatusTier,
  sddStatusWord, type SddRow, type SddTier, type SddView,
} from "../sddEvidenceModel";

// Node/legend status WORDS (the dual-coding half of C4). done/failed/running
// mirror the STATUS_STYLE labels inside shared.tsx's StatusChip (the sole
// tone table stays there — this map is words-only, no hues); unknown /
// unobserved ride the stepsModel constants verbatim.
function statusWord(status: RailPhase["status"]): string {
  if (status === "unobserved") return PHASE_UNOBSERVED_TEXT;
  if (status === "unknown") return PHASE_UNKNOWN_TEXT;
  const w: Record<string, string> = { done: "Completed", failed: "Failed", running: "Running" };
  return w[status] ?? PHASE_UNKNOWN_TEXT; // off-vocabulary: honest unknown, never a guess
}

// C4 — one glyph per state, the SHAPE is the primary code (color secondary,
// the status word below completes the dual coding). The running ring pulses
// via .sp-pulse (theme.css ringpulse; prefers-reduced-motion is zeroed
// globally), so a color-only substitution would fail the status-glyph pin.
function StatusGlyph({ status }: { status: RailPhase["status"] }) {
  if (status === "done") {
    return (
      <svg className="sp-glyph sp-glyph-done" viewBox="0 0 30 30" aria-hidden="true">
        <circle cx="15" cy="15" r="13" fill="var(--color-success)" />
        <path d="M9.5 15.5l4 4 7-8.5" stroke="var(--color-surface)" strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (status === "failed") {
    return (
      <svg className="sp-glyph sp-glyph-failed" viewBox="0 0 30 30" aria-hidden="true">
        <circle cx="15" cy="15" r="13" fill="var(--color-error)" />
        <path d="M10 10l10 10M20 10l-10 10" stroke="var(--color-surface)" strokeWidth="2.6" strokeLinecap="round" />
      </svg>
    );
  }
  if (status === "running") {
    return (
      <svg className="sp-glyph sp-glyph-running" viewBox="0 0 30 30" aria-hidden="true">
        <circle className="sp-pulse" cx="15" cy="15" r="10.5" fill="var(--color-running-soft)" stroke="var(--color-running)" strokeWidth="3" />
        <circle cx="15" cy="15" r="3.4" fill="var(--color-running)" />
      </svg>
    );
  }
  if (status === "unobserved") {
    // observed-absence: dashed circle + minus. Neutral BY LAW — neither a
    // red nor a warning hue may enter this branch (wording iron law pin).
    return (
      <svg className="sp-glyph sp-glyph-unobserved" viewBox="0 0 30 30" aria-hidden="true">
        <circle cx="15" cy="15" r="12" fill="var(--color-canvas)" stroke="var(--color-neutral)" strokeWidth="1.6" strokeDasharray="3.6 3.2" />
        <path d="M10 15h10" stroke="var(--color-ink-soft)" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }
  return (
    <svg className="sp-glyph sp-glyph-unknown" viewBox="0 0 30 30" aria-hidden="true">
      <circle cx="15" cy="15" r="13" fill="var(--color-surface-muted)" stroke="var(--color-neutral)" strokeWidth="1.6" />
      <text x="15" y="20" textAnchor="middle" fontSize="13" fill="var(--color-ink-soft)">?</text>
    </svg>
  );
}

// v0.0.8.1 T2 — the EVIDENCE tier glyph (design §2.4, owner ruling 3A):
// one shape per tier, DUAL-CODED (shape is the primary code — solid vs
// hollow vs triangle survives any color table; the chip/legend WORD is
// the second channel). This glyph NEVER doubles as a phase/step status
// badge (four-badge independence law): it lives in its own .sdd-tier
// carrier, never inside .sp-glyph or StatusChip.
export function TierGlyph({ tier }: { tier: SddTier }) {
  if (tier === "mechanical") {
    // SOLID anchor: filled ring, heavy stroke — a script answered green.
    return (
      <svg className="sdd-tier-glyph sdd-tier-mechanical" viewBox="0 0 16 16" aria-hidden="true">
        <circle cx="8" cy="2.9" r="1.9" fill="var(--color-success)" />
        <path d="M8 4.6v9.2" stroke="var(--color-success)" strokeWidth="2.2" strokeLinecap="round" />
        <path d="M3.4 8H1.9a6.1 6.1 0 0 0 12.2 0h-1.5" stroke="var(--color-success)" strokeWidth="2.2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (tier === "file-landed") {
    // HOLLOW anchor: same geometry, unfilled — content landed on a
    // contract path, observable but not a mechanical completion act.
    return (
      <svg className="sdd-tier-glyph sdd-tier-file" viewBox="0 0 16 16" aria-hidden="true">
        <circle cx="8" cy="2.9" r="1.9" fill="none" stroke="var(--color-info)" strokeWidth="1.4" />
        <path d="M8 4.6v9.2" stroke="var(--color-info)" strokeWidth="1.4" strokeLinecap="round" />
        <path d="M3.4 8H1.9a6.1 6.1 0 0 0 12.2 0h-1.5" stroke="var(--color-info)" strokeWidth="1.4" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  // CLAIM-ONLY: warning OUTLINE triangle (anomaly slot per the token
  // table) — a prose claim with no carrier; outline shape + warning hue
  // + the word, never hue alone.
  return (
    <svg className="sdd-tier-glyph sdd-tier-claim" viewBox="0 0 16 16" aria-hidden="true">
      <path d="M8 1.6L15 14H1Z" fill="none" stroke="var(--color-warning)" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M8 6v4" stroke="var(--color-warning)" strokeWidth="1.6" strokeLinecap="round" />
      <circle cx="8" cy="12" r="0.9" fill="var(--color-warning)" />
    </svg>
  );
}

// Drawer header chip: done/failed/running ride StatusChip unchanged (same
// sole tone table); the two v0.0.6 display states stay neutral BY LAW.
function PhaseStatusChip({ status }: { status: RailPhase["status"] }) {
  if (status === "done" || status === "failed" || status === "running") {
    return <StatusChip status={status as RunStatus} />;
  }
  if (status === "unknown") {
    return (
      <span className="chip max-w-full" title="status: unknown">
        <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-neutral" />
        {PHASE_UNKNOWN_TEXT}
      </span>
    );
  }
  if (status === "unobserved") {
    // observed-absence renders as neutral text + dot: the absence of an
    // observation is not a failure claim (wording iron law).
    return (
      <span className="inline-flex items-center gap-1 text-xs text-ink-soft"
            title="status: unobserved — observed absence, not a failure claim">
        <span aria-hidden className="w-2 h-2 rounded-full bg-neutral" />
        {PHASE_UNOBSERVED_TEXT}
      </span>
    );
  }
  // off-vocabulary status (future-proofing): honest unknown, never a guess.
  return (
    <span className="chip max-w-full" title={`status: ${status}`}>
      <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-neutral" />
      {PHASE_UNKNOWN_TEXT}
    </span>
  );
}

// V-T carry N-3 (design §7.1): the rail's phase span PASSES THROUGH the
// contract's RAW lexicographic min/max stamps (steps.py is red-line zero-
// diff) — with MIXED-OFFSET corpora span.end can be chronologically
// BEFORE span.start. Any duration derived CLIENT-SIDE obeys the same
// classification law as the backend helper: a NEGATIVE delta is INVALID
// — never formatted as a negative number, never borrowed as the missing
// or the zero face (three ledgers: missing ≠ 0 ≠ invalid).
const SPAN_INVALID_TEXT = "clock skew";
// exported for V-T pins (component-internal law, same repo pattern as
// TREND_GRANULARITY_WORD): the rail's duration faces must be testable
// without rendering the full workflow view.
export function spanLedger(span: RailPhase["span"]): { ms: number | null; invalid: boolean } {
  if (!span || !span.start || !span.end) return { ms: null, invalid: false };
  const a = Date.parse(span.start);
  const b = Date.parse(span.end);
  if (Number.isNaN(a) || Number.isNaN(b)) return { ms: null, invalid: false };
  return b < a ? { ms: null, invalid: true } : { ms: b - a, invalid: false };
}

export function pdurBadge(span: RailPhase["span"]): string {
  const l = spanLedger(span);
  return l.invalid ? SPAN_INVALID_TEXT : fmtDur(l.ms);
}

export const SPAN_INVALID_WORD = SPAN_INVALID_TEXT; // pin-visible ledger word

function fmtDur(ms: number | null): string {
  if (ms === null) return TIME_MISSING_TEXT;
  const s = Math.round(ms / 1000);
  const m = Math.floor(s / 60);
  const r = s % 60;
  return m >= 60
    ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}:${String(r).padStart(2, "0")}`
    : `${m}:${String(r).padStart(2, "0")}`;
}

// Connector grammar (C2 legend below rail): ONLY done→done rides the solid
// success line; every other junction (unobserved/unknown/failed sides,
// incl. bootstrap→first) is dashed == no claim. Same grammar drives the
// <640px spine segments.
function linkClass(prev: RailPhase | null, cur: RailPhase): "sp-link-solid" | "sp-link-dashed" {
  return prev && prev.status === "done" && cur.status === "done" ? "sp-link-solid" : "sp-link-dashed";
}

interface ArcGeom { key: string; d: string; labelX: number; labelY: number; text: string }

function drawArcs(shell: HTMLDivElement, notes: { from_phase: string; to_phase: string }[], apexShift: number): ArcGeom[] {
  const sb = shell.getBoundingClientRect();
  const out: ArcGeom[] = [];
  notes.forEach((n, i) => {
    const from = shell.querySelector(`.sp-node[data-phase="${CSS.escape(n.from_phase)}"] .sp-glyph`);
    const to = shell.querySelector(`.sp-node[data-phase="${CSS.escape(n.to_phase)}"] .sp-glyph`);
    if (!from || !to) return;
    const f = from.getBoundingClientRect();
    const t = to.getBoundingClientRect();
    const x1 = f.left + f.width / 2 - sb.left;
    const y1 = f.top + f.height / 2 - sb.top;
    const x2 = t.left + t.width / 2 - sb.left;
    const y2 = t.top + t.height / 2 - sb.top;
    const apex = Math.min(y1, y2) - 54 - i * apexShift;
    const cx1 = x1 + (x2 - x1) * 0.25;
    const cx2 = x1 + (x2 - x1) * 0.75;
    out.push({
      key: `${n.from_phase}->${n.to_phase}:${i}`,
      // C2: the curve rides the reserved band ABOVE the rail (never crosses
      // the connectors) and the arrowhead LANDS ON THE NODE CENTER.
      d: `M ${x1} ${y1 - 14} C ${cx1} ${apex} ${cx2} ${apex} ${x2} ${y2 - 2}`,
      labelX: (x1 + x2) / 2,
      labelY: Math.max(apex + 14, 12),
      text: `Sequence recovery ${n.from_phase}→${n.to_phase}`,
    });
  });
  return out;
}

// One rail node (C4: glyph + label + word; NO stacked extra status dot).
// v0.0.8.1 T2: the node ALSO carries the evidence chips the window law
// attributes to it — a SEPARATE .sp-ev band under the status word, never
// inside the status glyph box (four-badge independence: an evidence chip
// must not double as a status badge). Non-interactive spans: the tier
// WORD rides alongside the shape (dual encoding), the verbatim line and
// the drawer detail ride title/aria.
function RailNode({ p, active, onSelect, rootId, isPre, chips }:
  { p: RailPhase; active: boolean; onSelect: (phase: string) => void
    rootId: string; isPre: boolean; chips?: { shown: SddRow[]; overflow: SddRow[] } }) {
  const n = p.instances.length;
  const workers = [...new Set(p.instances.map((i) => i.worker_id))];
  const skills = [...new Set(p.instances.map((i) => i.skill))];
  const maxOrd = p.instances.reduce((a, i) => Math.max(a, i.ordinal), 0);
  const badges = (
    <span className="sp-badges">
      {n > 1 && (
        <span className="sp-retry" title={`This phase holds ${n} observations, up to #${maxOrd} — repeats are observed facts, cause not named`}>×{n}</span>
      )}
      {workers.length > 1 && (
        <span className="sp-wdots"
              title={`Delegated workers: ${workers.filter((w) => w !== rootId).map((w) => shortId(w)).join(", ")} — full ids on the drawer node rows`}>
          {workers.slice(0, 4).map((w) => (
            <span key={w} aria-hidden className={w === rootId ? "sp-wdot sp-wdot-root" : "sp-wdot"} />
          ))}
          {workers.length > 4 && <span className="sp-pdur">+{workers.length - 4}</span>}
        </span>
      )}
    </span>
  );
  const glyph = (
    <span className="sp-glyphbox">
      <StatusGlyph status={p.status} />
      {badges}
    </span>
  );
  const skillChips = (
    <span className="sp-skills">
      {skills.map((s) => (
        <span key={s} className="chip font-mono max-w-full" title={s}>
          <span className="truncate-1">{s}</span>
        </span>
      ))}
    </span>
  );
  const evChips = chips && chips.shown.length > 0 ? (
    <span className="sp-ev" data-testid={`sdd-rail-chips-${p.phase}`}>
      {chips.shown.map((r, i) => {
        const word = r.tier === null ? r.kind : SDD_TIER_WORDS[r.tier];
        return (
          <span key={`${r.eventId}:${i}`} className="sdd-tier" role="img"
                data-sdd-tier={r.tier ?? "none"}
                aria-label={`SDD evidence: ${word}`}
                title={`${word} — ${r.kind}: ${r.text}`}>
            {r.tier !== null && <TierGlyph tier={r.tier} />}
            <span className="sdd-tier-word">{word}</span>
          </span>
        );
      })}
      {chips.overflow.length > 0 && (
        <span className="sp-pdur sdd-tier-more" title={sddOverflowTitle(chips.overflow)}>
          +{chips.overflow.length}
        </span>
      )}
    </span>
  ) : null;
  if (isPre) {
    // bootstrap = pre-node, dimmed + dashed: the methodology's launch
    // source, not a judgeable phase (design §5.1/§5.2) -> role=note, never
    // a drawer target.
    return (
      <span className="sp-node sp-node-pre" role="note" data-phase={p.phase}
            title="bootstrap — the methodology launch source, not a decidable phase">
        {glyph}
        <span className="sp-col">
          <span className="sp-pname">{p.phase}</span>
          <span className="sp-pnote">{BOOTSTRAP_NOTE}</span>
        </span>
        {evChips}
        {skillChips}
      </span>
    );
  }
  return (
    <button type="button" className="sp-node" data-phase={p.phase}
            aria-current={active ? "true" : "false"} aria-expanded={active ? "true" : "false"}
            title={`${p.phase} · ${statusWord(p.status)}${n ? ` · ${n} observations` : ""}`}
            onClick={() => onSelect(p.phase)}>
      {glyph}
      <span className="sp-col">
        <span className="sp-pname" title={p.phase}>{p.phase}</span>
        <span className="sp-pdur">{p.phase === BOOTSTRAP_GROUP ? "" : pdurBadge(p.span)}</span>
        <span className="sp-pword">{statusWord(p.status)}</span>
      </span>
      {evChips}
      {skillChips}
    </button>
  );
}

export default function SuperpowersWorkflow({ ds, detail, evidenceTotal }:
  { ds: DataSourceEntry; detail: RunDetailData; evidenceTotal?: number }) {
  const rows = useMemo(() => railRows(detail), [detail]);
  const [openPhase, setOpenPhase] = useState<string | null>(null);
  // v0.0.11 A5 (plan §1-A5 / BASE B.9 + §4-降格行) re-pinned by the FOLD
  // knife (owner ruling 2026-12-09:「Legacy 抽屜維持預設收起」): the cockpit
  // rail is DEMOTED to a Legacy disclosure panel — 摺疊, never 刪除 (Q-P2
  // frozen ≠ deleted; B.1 evidence law). First paint is COLLAPSED. The
  // disclosure-never-hides-facts law holds in its hidden-mounted form:
  // the rail body is ALWAYS in the DOM and rides `hidden` while folded —
  // hidden-by-default is legal, absent is not. Collapse keeps the body
  // out of the paint and the focus order, never out of the document; the
  // facts are one Enter away on the toggle. Mount count stays 1; the
  // keep-mounted law is intact. Pure presentation: no wire key, no flag,
  // zero backend surface.
  const [legacyOpen, setLegacyOpen] = useState(false);
  const shellRef = useRef<HTMLDivElement | null>(null);
  const [arcs, setArcs] = useState<ArcGeom[]>([]);

  // T2f F5(c): splitRail rides a useMemo on `rows` — without it,
  // workflow/meta are fresh arrays every render and any downstream
  // useMemo listing them in its deps (the sdd line) re-runs per render.
  const { workflow, meta } = useMemo(
    () => (rows ? splitRail(rows) : { workflow: [] as RailPhase[], meta: [] as RailPhase[] }),
    [rows],
  );
  const notes = detail.steps?.order_notes ?? [];
  // v0.0.9 W1: the lanes face reads the SAME projection (one derivation,
  // two faces — the dashboard law mirrored at section scale). The drawer
  // answers rework markers + related tasks from it.
  const wfView: WorkflowView = useMemo(() => buildWorkflowView(detail), [detail]);
  const hints: HintRow[] = useMemo(() => hintRows(detail.verification_hints, rows), [detail, rows]);
  // v0.0.8.1 T2 (T2f F4): the SDD evidence view attributes through the
  // SAME carrier the hint lane reads — the FULL rail rows `rows` (meta
  // group included), never the META-stripped `workflow`: a ts landing in
  // a meta window must not say "No phase attribution" on one lane while
  // the hint lane names it. Chips still ride workflow nodes only — the
  // rail queries byPhase per rendered node. Window law =
  // stepsModel.phaseForTs, one implementation, zero new time guessing.
  const sdd: SddView = useMemo(() => sddEvidenceView(detail, rows), [detail, rows]);
  const openRow = workflow.find((p) => p.phase === openPhase) ?? null;

  const close = useCallback((returnFocus: boolean) => {
    setOpenPhase(null);
    if (returnFocus) {
      const first = shellRef.current?.querySelector("button.sp-node");
      (first as HTMLElement | null)?.focus();
    }
  }, []);

  const select = useCallback((phase: string) => {
    setOpenPhase((cur) => (cur === phase ? null : phase));
  }, []);

  // rework arcs (C2): geometry is MEASURED from the DOM (the rail is a
  // flex layout — no hard-coded x positions); redraw on layout-affecting
  // changes (drawer open/close, resize) — never on a JS width branch.
  // FOLD knife: the disclosure STATE joins the deps — while folded the
  // body is hidden (zero-width measurement); expanding re-measures so the
  // recovery arcs never anchor to a hidden layout (the A5 conditional-mount
  // idiom measured this on mount alone — hidden-mounting changes that).
  const measure = useCallback(() => {
    const shell = shellRef.current;
    if (!shell || notes.length === 0 || typeof window === "undefined") { setArcs([]); return; }
    setArcs(drawArcs(shell, notes, 18));
  }, [notes]);
  useEffect(() => {
    measure();
    const onResize = () => measure();
    window.addEventListener("resize", onResize);
    // late font metrics shift node positions — redraw once fonts settle
    if (document.fonts?.ready) void document.fonts.ready.then(() => measure());
    return () => window.removeEventListener("resize", onResize);
  }, [measure, openPhase, legacyOpen]);

  // Escape closes the drawer from anywhere (the rail itself also routes
  // ArrowLeft/ArrowRight between nodes).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(true); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [close]);

  // C5 / F-T4-R1: NEVER an href hash — this app routes on location.hash and
  // an in-page fragment jump unmounts the view. Both jumps below are
  // buttons: details.open + scrollIntoView against the stable ids.
  const jumpToFactStream = useCallback(() => {
    const d = document.getElementById("fact-stream");
    if (d) {
      (d as HTMLDetailsElement).open = true;
      d.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, []);
  const jumpToEvidence = useCallback(() => {
    const s = document.getElementById("methodology-analysis");
    s?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, []);
  // v0.0.9 W1: the drawer's rework rows jump to the run-level Rework
  // section — a button-driven scroll (the hash-router law F-T4-R1: an
  // href would unmount this view mid-read).
  const jumpToRework = useCallback(() => {
    const s = document.getElementById("rework-section");
    if (s) {
      s.scrollIntoView({ behavior: "smooth", block: "start" });
      s.querySelector<HTMLButtonElement>(".rw-btn")?.focus();
    }
  }, []);

  if (!rows) return null; // gate lives in RunDetail; defensive double-check

  const onRailKeyDown = (e: ReactKeyboardEvent<HTMLDivElement>) => {
    const nodes = Array.from(e.currentTarget.querySelectorAll<HTMLButtonElement>("button.sp-node"));
    const i = nodes.indexOf(document.activeElement as HTMLButtonElement); // null -> -1 (no match)
    if (i < 0) return;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      nodes[(i + (e.key === "ArrowRight" ? 1 : nodes.length - 1)) % nodes.length].focus();
    }
  };

  return (
    <section aria-label="Methodology workflow" data-testid="sp-rail">
      {/* the Legacy disclosure row (B.9 DEMOTE carrier, FOLD re-pin per the
          owner ruling 2026-12-09:「Legacy 抽屜維持預設收起」): a native
          button, first in this section's tab order; the whole rail body
          is ALWAYS mounted and rides `hidden={!legacyOpen}` on each of
          its two root sections (the RelationsBlock hidden-mount idiom) —
          collapsed == the body is out of the paint and the focus order
          but never out of the DOM (disclosure-never-hides-facts: hidden
          by default OK, absent NOT; content byte-preserved). */}
      <button type="button" data-testid="sp-legacy-toggle"
              aria-expanded={legacyOpen}
              onClick={() => setLegacyOpen((v) => !v)}
              onKeyDown={(e) => { if (e.key === "Escape") setLegacyOpen(false); }}
              className="w-full text-left min-h-[40px] px-3 py-1 flex flex-wrap items-center gap-2 cursor-pointer">
        <span className="ds-kpi-label">Legacy methodology rail</span>
        <span className="ml-auto text-xs text-ink-soft shrink-0" aria-hidden>{legacyOpen ? "▾" : "▸"}</span>
      </button>
      <div className="sp-hero" hidden={!legacyOpen}>
        <p className="sp-cap">
          Workflow rail — {workflow.filter((p) => p.phase !== BOOTSTRAP_GROUP).length} declared phases, passed through in descriptor declaration order; each node is one phase, click to open details. Instances are event-level observations: a marker locates a phase but never proves completion — completion states come only from run / worker status events. Nodes of a running run show a pulsing ring.
        </p>
        {/* brief §1 (delegation 判斷): the rail's worker area owes this
            verbatim line when delegate_task activity exists but ZERO
            worker-attribution edges were derived (missing child session). */}
        {workerLinkUnconfirmed(detail) && (
          <p className="sp-cap" data-testid="worker-link-note">
            {WORKER_LINK_UNCONFIRMED_TEXT}
          </p>
        )}
        <div className={openRow ? "sp-cols sp-cols-open" : "sp-cols"}>
          <div className="min-w-0">
            <div className="sp-rail-shell" ref={shellRef}>
              <svg className="sp-arcs" aria-hidden="true">
                <defs>
                  <marker id="sp-arc-arrow" viewBox="0 0 8 8" refX="6.5" refY="4" markerWidth="7" markerHeight="7" orient="auto">
                    <path d="M0 0L8 4L0 8Z" fill="var(--color-ink-soft)" />
                  </marker>
                </defs>
                {arcs.map((a) => (
                  <g key={a.key}>
                    <path className="sp-arc" markerEnd="url(#sp-arc-arrow)" d={a.d} />
                    <text className="sp-arc-label" x={a.labelX} y={a.labelY} textAnchor="middle">{a.text}</text>
                  </g>
                ))}
              </svg>
              <div className="sp-rail" role="group" aria-label="Phase rail" onKeyDown={onRailKeyDown}>
                {workflow.map((p, i) => (
                  <Fragment key={`${p.phase}:${i}`}>
                    {i > 0 && <span className={`sp-link ${linkClass(workflow[i - 1], p)}`} aria-hidden="true" />}
                    <div className={`sp-node-wrap${i < workflow.length - 1 ? (p.status === "done" && workflow[i + 1].status === "done" ? " sp-node-wrap-spine" : " sp-node-wrap-spine sp-node-wrap-spine-dashed") : ""}`}>
                      <RailNode p={p} active={openPhase === p.phase} onSelect={select}
                                rootId={detail.run_id} isPre={p.phase === BOOTSTRAP_GROUP}
                                chips={sdd.present ? chipsForPhase(sdd.byPhase.get(p.phase) ?? []) : undefined} />
                    </div>
                  </Fragment>
                ))}
              </div>
            </div>
            {notes.length > 0 && (
              <p className="sp-order-note">
                {notes.map((n, i) => (
                  <span key={i}>
                    {i > 0 && "; "}
                    <span className="font-mono text-ink">{n.from_phase}→{n.to_phase}</span>
                    {" — marked by the recovery arcs above — "}
                    {orderNoteText(n)}
                    {"; related instances are listed in each phase's details."}
                  </span>
                ))}
              </p>
            )}
            <div className="sp-rail-foot">
              <span className="sp-legend" aria-label="Status legend">
                {(["done", "running", "unobserved", "failed"] as const).map((s) => (
                  <span key={s} className="sp-legend-item"><StatusGlyph status={s} />{statusWord(s)}</span>
                ))}
                <span className="sp-legend-item"><span aria-hidden className="sp-link sp-link-solid sp-legend-line" />Completed→Completed — solid</span>
                <span className="sp-legend-item"><span aria-hidden className="sp-link sp-link-dashed sp-legend-line" />Any other continuation — dashed, claims nothing</span>
                <span className="sp-legend-item"><span aria-hidden className="sp-arc-dot" />Dotted arc = sequence recovery</span>
                {/* v0.0.8.1 T2 (ruling 3A): the evidence-tier legend rides
                    the SAME legend row, shown ONLY when the wire carries
                    sdd_evidence — a quiet rail never advertises a concept
                    it cannot show. */}
                {sdd.present && (["mechanical", "file-landed", "claim-only"] as const).map((t) => (
                  <span key={t} className="sp-legend-item" data-testid={`sdd-legend-${t}`}>
                    <TierGlyph tier={t} />{SDD_TIER_WORDS[t]}
                  </span>
                ))}
              </span>
              {meta.length > 0 && (
                <span className="sp-metafoot">
                  {/* M-B4: {" "} is load-bearing — JSX folds a newline between
                      the ':' text and the value expression into NOTHING,
                      which rendered "Non-workflow skills:Not observed". */}
                  <span className="font-mono">{META_GROUP}</span> — {META_CAPTION}:{" "}
                  {meta.map((p) => statusWord(p.status)).join("; ")} — excluded from rail order semantics.
                </span>
              )}
            </div>
          </div>

          <aside className="sp-drawer" aria-label="Phase details" hidden={openRow === null} key={openPhase ?? "closed"}>
            {openRow && <PhaseDrawer ds={ds} detail={detail} row={openRow} hints={hints}
                                      sdd={sdd}
                                      wf={wfView}
                                      evidenceTotal={evidenceTotal}
                                      onClose={() => close(true)}
                                      onJumpEvidence={jumpToEvidence}
                                      onJumpFactStream={jumpToFactStream}
                                      onJumpRework={jumpToRework} />}
          </aside>
        </div>
      </div>
      {/* v0.0.9 W1 §4.2: the stage-lane face of the SAME steps projection,
          mounted under the rail hero — the rail itself is untouched
          (keep-mounted law); this is the second readable face. The FOLD
          knife rides it behind the SAME disclosure state, hidden-mounted
          like the hero (one state, two root sections, zero branches). */}
      {wfView.observed && (
        <div className="mt-3" hidden={!legacyOpen}>
          <WorkflowLanes detail={detail} selectedPhase={openPhase} onSelect={select} />
        </div>
      )}
    </section>
  );
}

// ------------------------------------------------------- step layer (T4)
function StepLayerList({ row, ds, detail }:
  { row: RailPhase; ds: DataSourceEntry; detail: RunDetailData }) {
  if (row.steps === undefined) {
    return <p className="sp-hintline">Step layer: not provided by the source — a pre-v0.0.7.1 record</p>;
  }
  if (row.steps.length === 0) {
    return <p className="sp-hintline">The skills of this phase declare no numbered steps — the phase runs directly</p>;
  }
  return (
    <ol className="vp-steps list-none m-0 p-0" aria-label="Step rows">
      {row.steps.map((st) => {
        const d = stepRowDisplay(st);
        return (
        <li key={st.step_id} className="sp-irow" data-testid={`step-${st.step_id}`}>
          <span className="sp-iv">
            {d.internal ? (
              <span className="chip vp-internal max-w-full"
                    title="descriptor: an internal step — no event surface can evidence it">
                <span aria-hidden className="w-2 h-2 shrink-0 rounded-full bg-neutral" />
                <span className="truncate-1">{d.noteText}</span>
              </span>
            ) : (
              <>
                <StatusGlyph status={st.status} />
                <span className="text-xs text-ink">{d.statusWord}</span>
              </>
            )}
            <span className="sp-marker chip max-w-full" title={st.step_id}>
              <span className="truncate-1">{st.title}</span>
            </span>
            {/* F-T4-R2 (v0.0.7.1 T5): row copy resolved in the PURE model
                (stepRowDisplay) — the branch is vitest behavior-pinned;
                the view renders d.* verbatim. */}
            <span className="sp-ord" title="step evidence = event-level observation — count is never completion evidence">
              {d.evidenceText}
            </span>
          </span>
          {!d.internal && d.evidenceCount > 0 && (
            <ul className="w-full list-none mt-1">
              {st.evidence.slice(0, 3).map((eid) => (
                <EvidenceDrill key={eid} ds={ds} runId={detail.run_id} showRaw={false}
                               ev={{ type: "fingerprint", ref: eid, value: `${row.phase}/${st.step_id} evidence event` }} />
              ))}
              {st.evidence.length > 3 && (
                <li className="text-xs text-ink-soft">
                  First 3 of {st.evidence.length} listed — the rest arrive via the event stream pages.
                </li>
              )}
            </ul>
          )}
        </li>
        );
      })}
    </ol>
  );
}

// ------------------------------------------------------------------ drawer
// v0.0.9 W1 drawer blocks. PhaseReworkRow lists ONLY the markers the K1
// wire attached to this lane (phase pair named / attempt window hit) —
// never a marker inferred from rail adjacency. PhaseTasksRow lists the
// task identities whose evidence events land inside this phase's own
// worker-stream windows — the SAME window law argus/steps.py uses for
// step evidence, stated in words as placement, never as a dependency or
// a containment edge (§2.1/§4.1 red lines; the tasksModel tree stays the
// sole containment face).
// exported for U1 DOM pins (closing W1 review P3-a; SddEvidenceList /
// pdurBadge precedent): the drawer's rendered copy — the rework rows,
// the disclaimer sentence and the honest empties — is component law,
// pinned here directly because drawer-open state is unreachable
// through renderToStaticMarkup (no event loop).
export function PhaseReworkRow({ markers, onJumpRework }:
  { markers: WfMarker[]; onJumpRework: () => void }) {
  if (markers.length === 0) {
    return <p className="sp-hintline">No rework instance observed on this phase.</p>;
  }
  return (
    <ul className="vp-steps list-none m-0 p-0" aria-label="Rework markers on this phase">
      {markers.map((m) => (
        <li key={m.id} className="sp-irow" data-testid={`sp-rework-${m.id}`}>
          <span className="sp-iv">
            <span className={`chip max-w-full${m.linkage === "inferred" ? " rw-inferred" : ""}`}
                  title={`${REWORK_LINKAGE_COPY[m.linkage].label} — observed repetition, cause not inferred`}>
              <span aria-hidden className={`w-2 h-2 shrink-0 rounded-full ${m.linkage === "inferred" ? "bg-info" : "bg-success"}`} />
              <span className="truncate-1">{REWORK_SIGNAL_WORDS[m.signal]} ×{m.attemptCount}</span>
            </span>
            <span className="sp-ord">{m.targetText ? `${m.targetText.from}→${m.targetText.to}` : "run-level target"}</span>
            <span className="sp-ord">{REWORK_LINKAGE_COPY[m.linkage].label}</span>
            <button type="button" className="sp-linkbtn" onClick={onJumpRework}>
              Open the Rework section
            </button>
          </span>
        </li>
      ))}
    </ul>
  );
}

export function PhaseTasksRow({ detail, wf, phase }:
  { detail: RunDetailData; wf: WorkflowView; phase: string }) {
  const lane = [...wf.lanes, ...wf.meta].find((l) => l.phase === phase);
  if (!detail.tasks) {
    return <p className="sp-hintline">No task data observed for this run.</p>;
  }
  const ids = lane?.relatedTaskIds ?? [];
  if (ids.length === 0) {
    return (
      <p className="sp-hintline" data-testid="sp-phase-tasks-empty">
        No task facts observed inside this phase&apos;s worker windows.
      </p>
    );
  }
  const byId = new Map(detail.tasks.items.map((t) => [t.task_id, t]));
  return (
    <>
      <ul className="vp-steps list-none m-0 p-0" aria-label="Tasks observed in this phase window">
        {ids.map((id) => {
          const t = byId.get(id);
          if (!t) return null;
          const s = taskStatusView(t.status);
          const timing = taskTiming(t);
          return (
            <li key={id} className="sp-irow" data-testid={`sp-phase-task-${id}`}>
              <span className="sp-iv">
                <span className="chip max-w-full" title={`task status: ${t.status}`}>
                  <span aria-hidden className={`w-2 h-2 shrink-0 rounded-full ${s.tone === "success" ? "bg-success" : s.tone === "error" ? "bg-error" : s.tone === "warning" ? "bg-warning" : "bg-neutral"}`} />
                  <span className="truncate-1">{s.label}</span>
                </span>
                <span className="sp-marker chip max-w-full" title={t.task_id}>
                  <span className="truncate-1">{t.title?.trim() ? t.title : id}</span>
                </span>
                <span className="sp-ord">{timing.durationMs === null ? TASK_TIME_ABSENT_TEXT : fmtDuration(timing.durationMs)}</span>
              </span>
            </li>
          );
        })}
      </ul>
      <p className="sp-hintline">
        Placement reads the recorded evidence windows — it is not a dependency, and hierarchy comes only from the Task hierarchy section.
      </p>
    </>
  );
}
// v0.0.8.1 T2 (owner ruling 3A chip+drawer, 4A dual-render): the SDD
// evidence section of the phase drawer. The WIRE order passes through
// untouched — run-level record first, tasks ascending, each stream in
// derivation seq order; this component groups ONLY on task transitions,
// it NEVER re-sorts. Conflict law 4A: claim-only and file-landed rows of
// the same task ship DUAL side by side — the list renders every row it
// receives, no merge, no dedup, no cause attribution. Every row jumps to
// the raw event through the EXISTING carrier (EvidenceDrill, fingerprint
// by event_id — the same hop the instance/hint/step rows ride), as a
// button, never an href hash (F-T4-R1).
// exported for V-T-style DOM pins (component-internal law, same repo
// precedent as pdurBadge/stepRowDisplay): SuperpowersSdd.test.ts renders
// this directly with synthetic views — drawer-open state is unreachable
// through renderToStaticMarkup (no event loop), the law lives here.
export function SddEvidenceList({ ds, detail, view }:
  { ds: DataSourceEntry; detail: RunDetailData; view: SddView }) {
  if (!view.present) {
    // recognized run, ZERO evidence observations (key absent on the
    // wire): the honest quiet line — never an error, never a guess.
    return <p className="sp-hintline" data-testid="sdd-empty">{SDD_EMPTY_TEXT}</p>;
  }
  if (view.rows.length === 0) {
    // defensive face ONLY (iron law 2 says a conforming server never
    // ships []): distinct copy so absent-vs-empty can never conflate.
    return <p className="sp-hintline" data-testid="sdd-empty-list">{SDD_EMPTY_LIST_TEXT}</p>;
  }
  const out: ReactElement[] = [];
  let prevKey: string | null = null;
  view.rows.forEach((r, i) => {
    const key = `${r.runLevel ? "run" : `task:${r.taskN}`}`;
    if (key !== prevKey) {
      prevKey = key;
      out.push(
        <div className="sp-irow sdd-group" key={`g:${key}`}
             data-testid={r.runLevel ? "sdd-runlevel-strip" : `sdd-task-${r.taskN}`}>
          <span className="sp-pname">{r.runLevel ? SDD_RUN_LEVEL_LABEL : `Task ${r.taskN}`}</span>
          <span className="sdd-tier" data-sdd-tier={sddStatusTier(r.status)}>
            <TierGlyph tier={sddStatusTier(r.status)} />
            <span className="sdd-tier-word">{sddStatusWord(r.status)}</span>
          </span>
          {r.runLevel && (
            <span className="sp-ord">— evidence without a task number, listed first and never dropped</span>
          )}
        </div>,
      );
    }
    const outcome = r.tier === null ? sddOutcomeWord(r.green) : null;
    out.push(
      <div className="sp-irow" key={`r:${r.eventId}:${i}`} data-testid="sdd-row"
           data-sdd-strength={r.tier ?? "none"}>
        <span className="sp-it font-mono truncate-1" title={r.ts ?? TIME_MISSING_TEXT}>
          {r.ts ? fmtTime(r.ts) : TIME_MISSING_TEXT}
        </span>
        <span className="sp-iv">
          {r.tier !== null && (
            <span className="sdd-tier" data-sdd-tier={r.tier}>
              <TierGlyph tier={r.tier} />
              <span className="sdd-tier-word">{SDD_TIER_WORDS[r.tier]}</span>
            </span>
          )}
          {/* T2f F5(b): a script row's kind == its text (the script name)
              — ONE chip, not the same word twice. A ledger line carries a
              distinct kind + verbatim text, so both chips still ship. */}
          {r.kind !== r.text && (
            <span className="sp-marker chip font-mono max-w-full" title={r.kind}>
              <span className="truncate-1">{r.kind}</span>
            </span>
          )}
          <span className="sp-marker chip font-mono max-w-full" title={r.text}>
            <span className="truncate-1">{r.text}</span>
          </span>
          {r.path !== null && (
            <span className="sp-marker chip font-mono max-w-full sdd-path" title={r.path}>
              <span className="truncate-1">{r.path}</span>
            </span>
          )}
          {outcome !== null && <span className="sp-ord">{outcome}</span>}
          <span className="sp-ord">· {r.phase ?? SDD_UNATTRIBUTED_WORD}</span>
          <ul className="w-full list-none mt-1">
            <EvidenceDrill ds={ds} runId={detail.run_id} showRaw={false}
                           ev={{ type: "fingerprint", ref: r.eventId, value: r.text }} />
          </ul>
        </span>
      </div>,
    );
  });
  return <>{out}</>;
}

function PhaseDrawer({ ds, detail, row, hints, sdd, wf, evidenceTotal, onClose, onJumpEvidence, onJumpFactStream, onJumpRework }:
  { ds: DataSourceEntry; detail: RunDetailData; row: RailPhase; hints: HintRow[];
    sdd: SddView;
    wf: WorkflowView;
    evidenceTotal?: number; onClose: () => void; onJumpEvidence: () => void; onJumpFactStream: () => void; onJumpRework: () => void }) {
  const n = row.instances.length;
  const evCount = row.instances.filter((i) => Boolean(i.event_id)).length;
  const spanFace = spanLedger(row.span);
  return (
    <>
      <div className="sp-dhead">
        <StatusGlyph status={row.status} />
        <span className="sp-pname text-sm font-bold">{row.phase}</span>
        <PhaseStatusChip status={row.status} />
        <button type="button" className="sp-x" aria-label="Close phase details" onClick={onClose}>✕</button>
      </div>
      <p className="sp-dsub">
        {spanFace.ms !== null
          ? <>Span: {row.span?.start ? fmtTime(row.span.start) : TIME_MISSING_TEXT} → {row.span?.end ? fmtTime(row.span.end) : TIME_MISSING_TEXT} · elapsed {fmtDur(spanFace.ms)}</>
          : spanFace.invalid
            // V-T N-3: the raw-lex span INVERTS chronologically (mixed
            // offsets) — the stamps are real, the MEASUREMENT is not:
            // its own honest ledger line, never the missing face.
            ? <>Span: {fmtTime(row.span!.start)} → {fmtTime(row.span!.end)} — the recorded end precedes the start: clock skew, duration invalid (not measured)</>
            : <>Duration: {TIME_MISSING_TEXT}</>}
        {n > 0 && ` · ${n} instances observed`}
      </p>
      <h3 className="sp-h3">Instance timeline</h3>
      {n === 0 ? (
        <p className="sp-hintline">{statusWord(row.status)} — no instances observed</p>
      ) : (
        row.instances.map((inst, i) => {
          const ordinal = ordinalText(inst.ordinal);
          const delegation = delegationText(inst.worker_id, detail.run_id);
          return (
            <div className="sp-irow" key={`${inst.event_id}:${i}`}>
              {/* C3: fixed-width mono timestamp column, nowrap-truncated, the
                  FULL value rides the title — never a mid-word break. */}
              <span className="sp-it font-mono truncate-1" title={inst.ts ?? TIME_MISSING_TEXT}>
                {inst.ts ? fmtTime(inst.ts) : TIME_MISSING_TEXT}
              </span>
              <span className="sp-iv">
                {/* F-T4-R1 (v0.0.7.1 T5): identifier value carries the
                    single-layer truncate pattern — .chip CLIPS (nowrap +
                    overflow hidden), the INNER .truncate-1 renders the
                    ellipsis (截斷只准一層; static-scan pin in
                    truncate.test.ts forbids bare overflow chips). */}
                <span className="sp-marker chip font-mono max-w-full" title={inst.marker}>
                  <span className="truncate-1">{inst.marker}</span>
                </span>
                <span className="sp-ord">seq {inst.seq}</span>
                {ordinal && <span className="sp-ord" title="repeated occurrences are observed facts, cause not named">· {ordinal}</span>}
                {delegation && (
                  /* C3+C5: worker id chip — full value in the title, click
                     jumps to the fact stream via a button (details.open +
                     scrollIntoView), NEVER an href hash (F-T4-R1). */
                  <button type="button" className="sp-wbtn"
                          title={`${delegation} — full id: ${inst.worker_id} — open the factual stream for this worker`}
                          onClick={onJumpFactStream}>
                    <span className="truncate-1">{delegation}</span>
                  </button>
                )}
                <ul className="w-full list-none mt-1">
                  <EvidenceDrill ds={ds} runId={detail.run_id} showRaw={false}
                                 ev={{ type: "fingerprint", ref: inst.event_id, value: inst.marker }} />
                </ul>
              </span>
            </div>
          );
        })
      )}
      {/* v0.0.7.1 T4 (brief §1 Stage→Step→Activity): the descriptor's
          step rows ride BETWEEN the phase and its activities — status
          dot+word uses the SAME five-vocab law as phases; an internal
          (observable:False) row states the descriptor fact, never an
          unobserved-lookalike; EMPTY steps array == stage-direct (the
          skills declare no numbered steps — nothing invented); absent
          key == pre-amendment server row（來源未提供）. */}
      {/* v0.0.9 W1 §4.2 interaction law: the lane facts touching THIS
          phase — rework markers with their linkage grade, and the task
          identities whose evidence lands in the phase's own worker
          windows (placement by evidence, stated as NOT a dependency). */}
      <h3 className="sp-h3">Rework on this phase</h3>
      <PhaseReworkRow markers={wf.markers.filter((m) => m.phases.includes(row.phase))}
                      onJumpRework={onJumpRework} />
      <h3 className="sp-h3">Related tasks — observed window</h3>
      <PhaseTasksRow detail={detail} wf={wf} phase={row.phase} />
      <h3 className="sp-h3">Steps — the Step layer</h3>
      <StepLayerList row={row} ds={ds} detail={detail} />
      <h3 className="sp-h3">Verification hints</h3>
      {hints.length === 0 ? (
        <p className="sp-hintline">{EMPTY_HINTS_TEXT}</p>
      ) : (
        hints.map((h, i) => (
          <div className="sp-irow" key={`${h.hint.event_id}:${i}`}>
            <span className="sp-it font-mono truncate-1" title={h.hint.ts ?? TIME_MISSING_TEXT}>
              {h.hint.ts ? fmtTime(h.hint.ts) : TIME_MISSING_TEXT}
            </span>
            <span className="sp-iv">
              {/* F-T4-R1 class fix: hint text is a long-value carrier
                  (command strings) — single-layer truncate-1 child, the
                  .chip only clips (截斷只准一層). */}
              <span className="sp-marker chip font-mono max-w-full" title={h.hint.hint}>
                <span className="truncate-1">{h.hint.hint}</span>
              </span>
              <span className="sp-ord">· {h.phase ?? UNASSOCIATED_LABEL}</span>
              <span className="inline-flex items-center gap-1">
                <span aria-hidden
                      className={`w-2 h-2 rounded-full ${h.hint.ok === true ? "bg-success" : h.hint.ok === false ? "bg-error" : "bg-neutral"}`} />
                {hintResultText(h.hint.ok)}
              </span>
              <ul className="w-full list-none mt-1">
                <EvidenceDrill ds={ds} runId={detail.run_id} showRaw={false}
                               ev={{ type: "fingerprint", ref: h.hint.event_id, value: h.hint.hint }} />
              </ul>
            </span>
          </div>
        ))
      )}
      {/* v0.0.8.1 T2 (design §2.4, rulings 3A+4A): the SDD evidence
          detail — per-task rows in wire order, run-level strip first,
          each carrying kind + tier chip + timestamp + the raw-event
          drill hop. Absent key renders the honest quiet line ONLY. */}
      <h3 className="sp-h3">{SDD_SECTION_LABEL}</h3>
      <div data-testid="sdd-evidence">
        <SddEvidenceList ds={ds} detail={detail} view={sdd} />
      </div>
      <h3 className="sp-h3">Evidence</h3>
      <p className="sp-dsub">
        This phase holds {evCount} event-level evidence items — marker to canonical event, traceable.
        {" "}
        <button type="button" className="sp-linkbtn" onClick={onJumpEvidence}>
          View all evidence{typeof evidenceTotal === "number" ? ` — ${evidenceTotal} items` : ""}
        </button>
      </p>
    </>
  );
}
