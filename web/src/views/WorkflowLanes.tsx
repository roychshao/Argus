// WorkflowLanes — v0.0.9 W1 the stage-lane view over the SAME rail the
// cockpit already renders (instruction §4.2). The rail stays the hero and
// UNTOUCHED (keep-mounted law, every v0.0.6-v0.0.8.1 pin intact); this
// section is the second face of the identical steps projection:
//  * one row per phase lane, in rail passthrough order (§4.2);
//  * the horizontal axis is canonical SEQ — the fact-stream order every
//    plane trusts; clocks LABEL nodes where carried, and with no
//    parseable clock the view states "placed by sequence order" instead
//    of inventing a chronology;
//  * sequence continuation rides a thin plain line and is labelled
//    sequence — the ONLY connectors drawn; a dependency connector needs
//    an explicit dependency the data never records, so the section
//    states the standing Not-observed sentence and draws none (§4.1);
//  * worker bars form the worker strip; two workers appear parallel ONLY
//    when their OBSERVED stage intervals overlap (parallelism law §4.1)
//    — otherwise the strip is order, no parallel lanes;
//  * rework markers attach through the wire's own facts (phase pairs /
//    attempt windows), graded confirmed (solid) / inferred (dashed,
//    muted, worded) — never a cause claim (§3.1);
//  * node select highlights the lane row and feeds the phase drawer,
//    which answers status / timing / worker / tool / evidence / source
//    links. Keyboard: every node and row is a real button. Narrow and
//    dense layouts degrade through CSS — the zero-JS-width-branch rule
//    holds; nothing here measures the viewport.
import { useMemo, type CSSProperties } from "react";
import type { RunDetail as RunDetailData } from "../api";
import type { WorkflowView, WfGlyph, WfLane, WfNode } from "../workflowView";
import { buildWorkflowView, seqPct, wfPhaseGlyph } from "../workflowView";
import { TASK_DEPENDENCY_TEXT } from "../tasksModel";
import { REWORK_LINKAGE_COPY, REWORK_NOTE_TEXT, REWORK_SIGNAL_WORDS } from "../reworkModel";
import {
  BOOTSTRAP_NOTE, META_CAPTION, PHASE_UNOBSERVED_TEXT, TIME_MISSING_TEXT,
  ordinalText, railRows,
} from "../stepsModel";
import { StatusChip } from "./shared";
import { shortId } from "../evidence";

// One stacked fan row, in px: the node chip floor is --touch-min (40px)
// plus 6px breathing room so siblings sharing space never share a box.
const NODE_FAN_STEP = 46;
// The fan threshold in placement units (track %): .wf-node-slot is capped
// at max-width 34% (theme.css), so a chip reaches at most 17% on either
// side of its centre — two centres at least this far apart CANNOT overlap
// at ANY viewport. Proximity, not exact edge equality: demo-42-r01 (U1
// review P2-1) showed near-edge clusters 2-12% apart colliding on one
// row. Zero JS width branching: the law is the CSS cap, never a measure.
const NODE_FAN_NEAR_PCT = 34;

// The §4.2 states as SHAPES (shape + the existing WORD — color is never
// the sole channel; interrupted / timed-out / unanswered never fold into
// the other faces, §5.3 wording law).
export function WfStateGlyph({ glyph }: { glyph: WfGlyph }) {
  const cls = `wf-glyph wf-glyph-${glyph}`;
  if (glyph === "success") {
    return (
      <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8.6" fill="var(--color-success)" />
        <path d="M6.4 10.4l2.6 2.6 4.6-5.6" stroke="var(--color-surface)" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    );
  }
  if (glyph === "failure") {
    return (
      <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8.6" fill="var(--color-error)" />
        <path d="M6.8 6.8l6.4 6.4M13.2 6.8l-6.4 6.4" stroke="var(--color-surface)" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }
  if (glyph === "pending") {
    return (
      <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
        <circle className="sp-pulse" cx="10" cy="10" r="7" fill="var(--color-running-soft)" stroke="var(--color-running)" strokeWidth="2.4" />
        <circle cx="10" cy="10" r="2.4" fill="var(--color-running)" />
      </svg>
    );
  }
  if (glyph === "interrupted") {
    return (
      <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8" fill="var(--color-surface-muted)" stroke="var(--color-warning)" strokeWidth="2" />
        <path d="M5.5 14.5l9-9" stroke="var(--color-warning)" strokeWidth="2" strokeLinecap="round" />
      </svg>
    );
  }
  if (glyph === "timed-out") {
    return (
      <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8" fill="var(--color-surface-muted)" stroke="var(--color-warning)" strokeWidth="2" />
        <path d="M10 5.6v5l3 1.8" stroke="var(--color-warning)" strokeWidth="1.8" fill="none" strokeLinecap="round" />
      </svg>
    );
  }
  if (glyph === "unanswered") {
    return (
      <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8" fill="var(--color-canvas)" stroke="var(--color-neutral)" strokeWidth="1.6" strokeDasharray="3.4 3" />
        <text x="10" y="14" textAnchor="middle" fontSize="10" fill="var(--color-ink-soft)">?</text>
      </svg>
    );
  }
  if (glyph === "status-unconfirmed") {
    return (
      <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
        <circle cx="10" cy="10" r="8.6" fill="var(--color-surface-muted)" stroke="var(--color-neutral)" strokeWidth="1.4" />
        <text x="10" y="14" textAnchor="middle" fontSize="10" fill="var(--color-ink-soft)">?</text>
      </svg>
    );
  }
  // not-observed: observed-absence — dashed minus, neutral BY LAW.
  return (
    <svg className={cls} viewBox="0 0 20 20" aria-hidden="true">
      <circle cx="10" cy="10" r="8" fill="var(--color-canvas)" stroke="var(--color-neutral)" strokeWidth="1.5" strokeDasharray="3 2.6" />
      <path d="M6.8 10h6.4" stroke="var(--color-ink-soft)" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function NodeChip({ node, selected, onSelect }:
  { node: WfNode; selected: boolean; onSelect: (phase: string) => void }) {
  const ord = ordinalText(node.ordinal);
  return (
    <button type="button"
            className={`wf-node${node.reworkN > 0 ? " wf-node-rework" : ""}${node.reworkLinkage === "inferred" ? " wf-node-inferred" : ""}${selected ? " ds-row-selected" : ""}`}
            data-phase={node.phase}
            data-seq={node.seq}
            aria-pressed={selected}
            title={`${node.marker} · seq ${node.seq}${node.ts ? ` · ${node.ts}` : ""} · worker ${node.worker}${ord ? ` · ${ord}` : ""}${node.reworkN > 0 ? ` · ${node.reworkN} rework attempts observed here` : ""}`}
            onClick={() => onSelect(node.phase)}>
      <WfStateGlyph glyph={wfPhaseGlyph(node.status)} />
      <span className="wf-node-skill truncate-1" title={node.skill}>{node.skill}</span>
      {ord && <span className="wf-node-ord">#{node.ordinal}</span>}
    </button>
  );
}

function LaneRow({ lane, view, selectedPhase, onSelect }:
  { lane: WfLane; view: WorkflowView; selectedPhase: string | null; onSelect: (p: string) => void }) {
  const laneMarkers = view.markers.filter((m) => m.phases.includes(lane.phase));
  const min = view.minSeq; const max = view.maxSeq;
  // U1 fix round (review P2-1): the W1 fan bucketed on EXACT equal
  // clamped edges, so demo-42-r01's near-edge clusters (plan 22/30/32/35)
  // still collided 18 boxes deep. The bucket law is now PROXIMITY: a node
  // chains into its seq-neighbour's cluster while the left delta is under
  // one chip footprint (NODE_FAN_NEAR_PCT), and inside a cluster a greedy
  // first-fit keeps every chip's box to itself. Positions on the sequence
  // axis stay exactly the truth (the clamp is untouched); only crowded
  // siblings fan out. The track grows to hold the fan; pairwise node-box
  // collision stays 0 — now measured on the flagship run itself.
  const placed = lane.nodes.map((n) => ({
    n, left: Math.min(Math.max(seqPct(n.seq, min, max), 17), 83),
  }));
  const fan = placed.map((p) => ({ ...p, dy: 0 }));
  let fanTallest = 1;
  {
    // proximity clusters over seq-adjacent deltas (lane.nodes is seq-ordered)
    const clusters: number[][] = placed.length ? [[0]] : [];
    for (let i = 1; i < placed.length; i++) {
      const c = clusters[clusters.length - 1];
      if (placed[i].left - placed[c[c.length - 1]].left >= NODE_FAN_NEAR_PCT) clusters.push([i]);
      else c.push(i);
    }
    for (const c of clusters) {
      const rows: number[][] = [];
      const rowOf: number[] = [];
      for (const i of c) {
        let r = 0;
        while (r < rows.length
               && rows[r].some((L) => Math.abs(placed[i].left - L) < NODE_FAN_NEAR_PCT)) r++;
        (rows[r] ??= []).push(placed[i].left);
        rowOf[i] = r;
      }
      fanTallest = Math.max(fanTallest, rows.length);
      if (rows.length > 1) // a lone node keeps its seat at 50%
        for (const i of c) fan[i].dy = (rowOf[i] - (rows.length - 1) / 2) * NODE_FAN_STEP;
    }
  }
  return (
    <div className={`wf-lane${selectedPhase === lane.phase ? " wf-lane-selected" : ""}${lane.isBootstrap ? " wf-lane-dim" : ""}`}
         data-testid={`wf-lane-${lane.phase}`} role="group" aria-label={`Phase lane ${lane.phase}`}>
      <div className="wf-lane-key">
        <WfStateGlyph glyph={wfPhaseGlyph(lane.status)} />
        <span className="wf-lane-name truncate-1" title={lane.phase}>{lane.phase}</span>
        {lane.status === "unobserved" && <span className="wf-lane-word">{PHASE_UNOBSERVED_TEXT}</span>}
      </div>
      <div className={`wf-lane-track${fanTallest > 1 ? " wf-lane-track-fan" : ""}`}
           style={fanTallest > 1 ? ({ "--wf-fan-rows": String(fanTallest) } as CSSProperties) : undefined}>
        <span aria-hidden className="wf-seq-line" />
        {fan.map(({ n, left, dy }) => (
          <span key={n.event_id} className="wf-node-slot"
                style={{ left: `${left}%`,
                         ...(dy !== 0 ? { top: `calc(50% ${dy > 0 ? "+" : "-"} ${Math.abs(dy)}px)` } : {}) }}>
            <NodeChip node={n} selected={selectedPhase === n.phase} onSelect={onSelect} />
          </span>
        ))}
        {lane.nodes.length === 0 && (
          <span className="wf-lane-none" data-testid={`wf-lane-empty-${lane.phase}`}>
            {lane.isBootstrap ? BOOTSTRAP_NOTE : "No marker observations on this lane"}
          </span>
        )}
      </div>
      <div className="wf-lane-meta">
        {lane.workers.length > 0 ? (
          <span className="wf-lane-workers" title={lane.workers.join(", ")}>
            {lane.workers.map((w) => (
              <span key={w} className="chip font-mono wf-wchip max-w-full"><span className="truncate-1">{shortId(w)}</span></span>
            ))}
          </span>
        ) : (
          <span className="wf-lane-word">worker Not observed</span>
        )}
        {laneMarkers.map((m) => (
          <span key={m.id} className={`wf-marker${m.linkage === "inferred" ? " wf-marker-inferred" : ""}`}
                data-testid={`wf-marker-${m.id}`}
                title={`${REWORK_SIGNAL_WORDS[m.signal]} — ${REWORK_LINKAGE_COPY[m.linkage].label}`}>
            <span aria-hidden className="wf-marker-g" />
            {REWORK_SIGNAL_WORDS[m.signal]} ×{m.attemptCount} — {REWORK_LINKAGE_COPY[m.linkage].label.toLowerCase()}
          </span>
        ))}
        {!lane.timingObserved && (
          <span className="wf-lane-word">{TIME_MISSING_TEXT}</span>
        )}
      </div>
    </div>
  );
}

export default function WorkflowLanes({ detail, selectedPhase, onSelect }:
  { detail: RunDetailData; selectedPhase: string | null; onSelect: (phase: string) => void }) {
  const view = useMemo(() => buildWorkflowView(detail), [detail]);
  if (!view.observed || !railRows(detail)) return null; // honest: no flow fabricated

  const timedWorkers = view.workerLanes.filter((l) => l.timed);
  // U1 (W1 review P3-c): the RUN stream overlaps every worker stream
  // that ran during it — factual, but "parallel work observed: root and
  // worker" reads like containment or a false parallel claim. Root-side
  // pairs therefore state the interval overlap only; two NON-root
  // workers keep the parallel sentence (their streams are peers).
  const rootWorkers = new Set(view.workerLanes.filter((l) => l.isRoot).map((l) => l.worker));
  const spanStarts = timedWorkers.flatMap((l) => l.bars.map((b) => b.started).filter(Boolean) as string[]);
  const spanEnds = timedWorkers.flatMap((l) => l.bars.map((b) => b.ended ?? b.started).filter(Boolean) as string[]);
  const t0 = spanStarts.length ? Math.min(...spanStarts.map((s) => Date.parse(s))) : null;
  const t1 = spanEnds.length ? Math.max(...spanEnds.map((s) => Date.parse(s))) : null;
  const barPct = (iso: string | null): number | null => {
    if (iso === null || t0 === null || t1 === null || t1 <= t0) return null;
    const v = Date.parse(iso);
    if (Number.isNaN(v)) return null;
    return Math.round(((v - t0) / (t1 - t0)) * 100);
  };

  return (
    <section aria-label="Workflow lanes" data-testid="wf-lanes" className="wf-lanes">
      <div className="flex flex-wrap items-baseline gap-2">
        <h3 className="ds-kpi-label">Workflow lanes — stage lanes over sequence</h3>
        <span className="ds-small ml-auto">
          rows = phases in rail order · horizontal = canonical sequence number · lines = sequence only, never cause
        </span>
      </div>
      <p className="wf-cap">
        Nodes are marker observations of the SAME stage projection the rail renders — a node never proves completion, completion states come only from run / worker status events. Selecting a node opens its phase drawer and highlights its lane.
      </p>
      {view.sequenceOnly && (
        <p className="wf-cap" data-testid="wf-sequence-only">
          No usable timestamps observed on this rail — nodes are placed by sequence order, not elapsed time.
        </p>
      )}

      {/* dependency grammar: the connector class exists in the legend,
          and ZERO is ever drawn — the wire records no dependency. */}
      <p className="wf-cap" data-testid="wf-dependency">{TASK_DEPENDENCY_TEXT}</p>

      <div className="wf-axis" aria-hidden>
        {view.minSeq !== null && view.maxSeq !== null && (
          <span className="wf-axis-ends font-mono">seq {view.minSeq} → {view.maxSeq}</span>
        )}
      </div>
      <div className="wf-lanes-body" role="list" aria-label="Phase lanes">
        {view.lanes.map((lane) => (
          <LaneRow key={lane.phase} lane={lane} view={view}
                   selectedPhase={selectedPhase} onSelect={onSelect} />
        ))}
      </div>

      {/* §4.2 dense/narrow fallback face: the SAME view.rows, rendered
          once as a plain seq-ordered list. It sits in the DOM always —
          narrow container bands hide the lane band and show this (zero
          JS width branches); when the lane band is readable this row
          strip is the dense-workflow companion under the lanes. */}
      <div className="wf-list" role="list" aria-label="Workflow observations by sequence">
        {view.rows.map((n) => {
          const ord = ordinalText(n.ordinal);
          return (
            <div key={`${n.event_id}:${n.seq}`} className="wf-list-row" role="listitem"
                 data-phase={n.phase} data-seq={n.seq}>
              <WfStateGlyph glyph={wfPhaseGlyph(n.status)} />
              <button type="button" className="wf-list-btn" aria-pressed={selectedPhase === n.phase}
                      title={`${n.marker} · seq ${n.seq} · worker ${n.worker}${ord ? ` · ${ord}` : ""}`}
                      onClick={() => onSelect(n.phase)}>
                <span className="wf-list-id">
                  <span className="wf-list-seq font-mono">seq {n.seq}</span>
                  <span className="wf-list-phase">{n.phase}</span>
                  <span className="wf-list-skill truncate-1" title={n.skill}>{n.skill}</span>
                  {ord && <span className="wf-list-ord">{ord}</span>}
                </span>
                <span className="wf-list-meta">
                  {n.reworkN > 0 && (
                    <span className="wf-list-rework" title={`${n.reworkN} rework attempts observed on this carrier`}>
                      rework ×{n.reworkN}
                    </span>
                  )}
                  <span className="wf-list-worker truncate-1 font-mono" title={n.worker}>{shortId(n.worker)}</span>
                </span>
              </button>
            </div>
          );
        })}
      </div>
      {view.meta.length > 0 && (
        <p className="wf-cap" data-testid="wf-meta-note">
          <span className="font-mono">meta</span> — {META_CAPTION}: kept out of the lane band — excluded from rail order semantics.
        </p>
      )}

      <h4 className="wf-sub">Worker lanes — observed intervals</h4>
      {view.workerLanes.length === 0 && (
        <p className="wf-cap">Worker attribution: Not observed — the stages carry no worker id.</p>
      )}
      {view.workerLanes.length > 0 && view.parallelPairs.length === 0 && (
        <p className="wf-cap" data-testid="wf-no-parallel">
          Parallelism not established — worker rows are listed in chronological order without parallel lanes.
        </p>
      )}
      {view.parallelPairs.map((p) => {
        const withRoot = rootWorkers.has(p.a) || rootWorkers.has(p.b);
        return withRoot ? (
          <p className="wf-cap" key={`${p.a}:${p.b}`} data-testid="wf-overlap-run-note">
            Recorded intervals overlap between the run stream and {shortId(rootWorkers.has(p.a) ? p.b : p.a)} — stated as interval overlap, not as parallel workers.
          </p>
        ) : (
          <p className="wf-cap" key={`${p.a}:${p.b}`} data-testid="wf-parallel-note">
            Parallel work observed: {shortId(p.a)} and {shortId(p.b)} — their recorded intervals overlap.
          </p>
        );
      })}
      <div className="wf-workers">
        {view.workerLanes.map((l) => (
          <div className="wf-wo-lane" key={l.worker} data-testid={`wf-worker-${l.worker}`}>
            <span className="wf-wo-key" title={l.worker}>
              {l.isRoot ? <StatusChip status={l.status} /> : <span className="chip font-mono max-w-full"><span className="truncate-1">{shortId(l.worker)}</span></span>}
              {l.model && <span className="wf-wo-model truncate-1" title={l.model}>{l.model}</span>}
            </span>
            <span className="wf-wo-track">
              {l.bars.map((b, i) => {
                const left = b.timed ? barPct(b.started) : null;
                const right = b.timed ? barPct(b.ended ?? b.started) : null;
                return left !== null && right !== null ? (
                  <span key={`${b.label}:${i}`} className={`wf-wo-bar${b.status === "failed" ? " wf-wo-bar-failed" : ""}`}
                        style={{ left: `${left}%`, width: `${Math.max(right - left, 1.2)}%` }}
                        title={`${b.label} · ${b.started} → ${b.ended ?? "end not provided"}`} />
                ) : (
                  <span key={`${b.label}:${i}`} className="wf-wo-seq" title={`${b.label} — ${TIME_MISSING_TEXT}`}>
                    {b.label}
                  </span>
                );
              })}
              {!l.timed && <span className="wf-lane-word">{TIME_MISSING_TEXT} — placed by sequence order</span>}
            </span>
          </div>
        ))}
      </div>

      {/* the run-level markers the lanes cannot place — stated, never
          hidden. U1 (W1 review P3-b) splits the truth by WHY they are
          laneless: ledger fix rounds name a task identity; every other
          laneless marker records no attempt window inside any lane. */}
      {(() => {
        const byId = new Map(view.markers.map((m) => [m.id, m]));
        const ledgerN = view.unattachedMarkerIds.filter(
          (id) => byId.get(id)?.signal === "ledger_fix_round").length;
        const otherN = view.unattachedMarkerIds.length - ledgerN;
        const plural = (n: number) => `${n} rework instance${n === 1 ? "" : "s"}`;
        return (
          <>
            {ledgerN > 0 && (
              <p className="wf-cap" data-testid="wf-marker-runlevel">
                {plural(ledgerN)} attach to task identity, not to a phase lane — listed in the Rework section below.
              </p>
            )}
            {otherN > 0 && (
              <p className="wf-cap" data-testid="wf-marker-laneless">
                {plural(otherN)} {otherN === 1 ? "does" : "do"} not land on a phase lane from their recorded facts — listed in the Rework section below.
              </p>
            )}
          </>
        );
      })()}

      <div className="wf-legend" aria-label="Workflow lanes legend">
        <span className="sp-legend-item"><span aria-hidden className="wf-seq-line wf-legend-line" />Sequence continuation — order only</span>
        <span className="sp-legend-item"><span aria-hidden className="wf-marker-g" />Rework marker — confirmed linkage</span>
        <span className="sp-legend-item"><span aria-hidden className="wf-marker-g wf-marker-g-inferred" />Rework marker — inferred linkage, weak evidence</span>
        {(["success", "failure", "pending", "interrupted", "not-observed"] as WfGlyph[]).map((g) => (
          <span key={g} className="sp-legend-item">
            <WfStateGlyph glyph={g} />
            {g === "success" ? "Completed" : g === "failure" ? "Failed" : g === "pending" ? "Running" : g === "interrupted" ? "Interrupted" : PHASE_UNOBSERVED_TEXT}
          </span>
        ))}
      </div>
      <p className="wf-cap" data-testid="wf-note">{REWORK_NOTE_TEXT}</p>
    </section>
  );
}
