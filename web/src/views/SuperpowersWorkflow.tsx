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
import type { KeyboardEvent as ReactKeyboardEvent } from "react";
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
function RailNode({ p, active, onSelect, rootId, isPre }:
  { p: RailPhase; active: boolean; onSelect: (phase: string) => void; rootId: string; isPre: boolean }) {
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
      {skillChips}
    </button>
  );
}

export default function SuperpowersWorkflow({ ds, detail, evidenceTotal }:
  { ds: DataSourceEntry; detail: RunDetailData; evidenceTotal?: number }) {
  const rows = useMemo(() => railRows(detail), [detail]);
  const [openPhase, setOpenPhase] = useState<string | null>(null);
  const shellRef = useRef<HTMLDivElement | null>(null);
  const [arcs, setArcs] = useState<ArcGeom[]>([]);

  const workflow = rows ? splitRail(rows).workflow : [];
  const meta = rows ? splitRail(rows).meta : [];
  const notes = detail.steps?.order_notes ?? [];
  const hints: HintRow[] = useMemo(() => hintRows(detail.verification_hints, rows), [detail, rows]);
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
  }, [measure, openPhase]);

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
      <div className="sp-hero">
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
                                rootId={detail.run_id} isPre={p.phase === BOOTSTRAP_GROUP} />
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
              </span>
              {meta.length > 0 && (
                <span className="sp-metafoot">
                  <span className="font-mono">{META_GROUP}</span> — {META_CAPTION}:
                  {meta.map((p) => statusWord(p.status)).join("; ")} — excluded from rail order semantics.
                </span>
              )}
            </div>
          </div>

          <aside className="sp-drawer" aria-label="Phase details" hidden={openRow === null} key={openPhase ?? "closed"}>
            {openRow && <PhaseDrawer ds={ds} detail={detail} row={openRow} hints={hints}
                                      evidenceTotal={evidenceTotal}
                                      onClose={() => close(true)}
                                      onJumpEvidence={jumpToEvidence}
                                      onJumpFactStream={jumpToFactStream} />}
          </aside>
        </div>
      </div>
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
function PhaseDrawer({ ds, detail, row, hints, evidenceTotal, onClose, onJumpEvidence, onJumpFactStream }:
  { ds: DataSourceEntry; detail: RunDetailData; row: RailPhase; hints: HintRow[];
    evidenceTotal?: number; onClose: () => void; onJumpEvidence: () => void; onJumpFactStream: () => void }) {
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
