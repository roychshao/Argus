// WorkflowDag — the DAG carrier: a real GRAPH face (the directive:
// "make it into a graph, not a list laid out one by one"). Nodes are boxes positioned
// by longest-path level over the DECLARED edges; edges are drawn as
// ARROWS — the dependency structure is SEEN, not listed. The plan is
// read ONLY (no identity field; the projector's structural
// enforcement).
//
// Faces:
//   - node box: status dot (hue channel) + label + status word (text
//     channel) — dual-coding law; absence is a SHAPE (hollow ring for
//     `No progress reported`), never a color claim.
//   - current node: the first declared node (projection order) whose
//     status is not done — a heavier ring shows "how far it has come". Only
//     rendered when observations exist (never a fabricated current).
//   - edges: walked (e.on) = accent solid; untraversed = neutral
//     solid; recovery (exact pair join) = warning dashed; BACKWARD
//     (retry/rollback) = the rework face — a distinct arc under the
//     node row, ACTIVE (solid warning + 'rework' marker) when the
//     source node's observed status is failed, subdued dashed
//     otherwise. Arrowhead marker rides the path end. When the plan
//     carries a reworkCount (the observed marker count − 1, claimed
//     only when >= 1 — a real firing), the marker reads 'rework ×N':
//     warning ink on the active face, quiet ink on the subdued face;
//     no count claim (null) renders exactly today's face — never a
//     fake 0 (the count rides the EXISTING wire channels; see
//     uiProjector's reworkCount law).
//   - progress: done COUNT ratio bar + "X/Y steps done" + current
//     step name (count law: never a clock derivation).
//   - hint chips: rendered ONLY when at least one slot is declared
//     (today's wire carries none -> the face stays clean; the
//     Unspecified law still binds the carriers that render them).
//
// Wording law: a node with no observation renders `Not
// observed`; the two vocabularies never mix.
import type { UiPlan } from "../uiProjector";
import {
  UNSPECIFIED_TEXT, progressPct, stepStatusWord, toneClass,
} from "../wfTerms";

/** Node face geometry (SVG user units) — the node IS a
 *  BALL (circle, status hue fill), NOT a box; the label + status word
 *  are pulled OUT below the ball and wrap (no frame, no clipping).
 *  NODE_W stays the column pitch; the ball is centred in it. */
const NODE_W = 150;
/** Ball radius — the node glyph face (the mock's 46px ball). */
const BALL_R = 22;
/** Vertical pitch: ball row + the pulled-out text block (label wraps to
 *  ~2-3 lines at NODE_W, then the status word). Generous so the longest
 *  declared label never clips; the viewBox hugs this. */
const NODE_H = 118;
const GAP_X = 40;
const GAP_Y = 26;
const PAD = 20;
/** Label block (foreignObject) geometry: centred under the ball, wraps. */
const LABEL_W = 140;
const LABEL_Y = 2 * BALL_R + 12;   // just below the ball
const LABEL_H = 52;                // room for ~3 wrapped lines
/** Status word baseline (SVG text, centred) — below the label block. */
const STATUS_Y = LABEL_Y + LABEL_H + 14;
/** The subagent bridge chip: a QUIET corner badge — small,
 *  neutral ink, no loud border, no glow (it must not compete with the
 *  stage nodes; status rides the dots + words, the chip is NOT a
 *  status). CHIP_W grows with the label ("w"/"w×N"); the height is
 *  a fixed pill. */
const CHIP_H = 15;
const chipWidth = (label: string): number =>
  Math.max(16, label.length * 6 + 10);
/** The backward (retry/rollback) edge kinds — the ONLY legal backward
 *  edges (the graph laws). They NEVER drive the positioning graph: a
 *  backward edge would close a cycle, so the longest-path levels ride
 *  the FORWARD edges only (sequential/parallel/branch). The rework
 *  face draws them as a distinct arc under the node row. */
const BACKWARD_EDGE_KINDS = new Set(["retry", "rollback"]);
/** Vertical headroom (SVG units) the rework arc dips below the lowest
 *  node row — the viewBox grows so the arc never clips. */
const REWORK_DIP = 44;

/** Longest-path layering over the declared edges (forward DAG only —
 *  a cycle is impossible at the register door; the fallback append
 *  keeps the render honest if one ever arrives). BACKWARD edges
 *  (retry/rollback) are EXCLUDED from the positioning graph — they
 *  would create a cycle; only forward edges drive levels. The node
 *  face is read for its ID only (the honest minimum type). */
export function levelRows(nodes: { id: string }[], edges: { from: string; to: string; kind?: string }[]): string[][] {
  const ids = nodes.map((n) => n.id);
  const forward = edges.filter((e) => !BACKWARD_EDGE_KINDS.has(e.kind ?? ""));
  const preds = new Map<string, string[]>(ids.map((id) => [id, []]));
  for (const e of forward) {
    if (preds.has(e.to)) preds.get(e.to)!.push(e.from);
  }
  const level = new Map<string, number>(ids.map((id) => [id, 0]));
  const indeg = new Map<string, number>(ids.map((id) => [id, 0]));
  for (const e of forward) {
    if (indeg.has(e.to)) indeg.set(e.to, indeg.get(e.to)! + 1);
  }
  const queue = ids.filter((id) => (indeg.get(id) ?? 0) === 0);
  const order: string[] = [];
  const done = new Set<string>();
  while (queue.length > 0) {
    const n = queue.shift()!;
    if (done.has(n)) continue;
    done.add(n);
    order.push(n);
    for (const [id, ps] of preds) {
      if (!ps.includes(n)) continue;
      level.set(id, Math.max(level.get(id) ?? 0, (level.get(n) ?? 0) + 1));
      indeg.set(id, (indeg.get(id) ?? 1) - 1);
      if ((indeg.get(id) ?? 0) === 0 && !done.has(id)) queue.push(id);
    }
  }
  for (const id of ids) if (!done.has(id)) order.push(id);
  const maxLevel = order.reduce((m, id) => Math.max(m, level.get(id) ?? 0), 0);
  const rows: string[][] = Array.from({ length: maxLevel + 1 }, () => []);
  for (const id of order) rows[level.get(id) ?? 0].push(id);
  return rows;
}

interface Pos { x: number; y: number; }

/** Left-to-right directed workflow layout.
 *  The graph shows the DECLARED structure only (observed-only phases are
 *  not part of the declared workflow). Level = column (execution order,
 *  left→right); index within a level = vertical stack. A linear flow
 *  keeps every node on ONE horizontal line. The viewBox hugs the content
 *  — no dead whitespace; the retry arc's headroom is added only when a
 *  backward edge actually exists. */
function layoutNodes(plan: UiPlan): { pos: Map<string, Pos>; width: number; height: number } {
  const declared = plan.nodes.filter((n) => n.declared);
  const rows = levelRows(declared, plan.edges);
  const pos = new Map<string, Pos>();
  rows.forEach((row, level) => {
    row.forEach((id, idx) => {
      pos.set(id, { x: PAD + level * (NODE_W + GAP_X), y: PAD + idx * (NODE_H + GAP_Y) });
    });
  });

  const numLevels = Math.max(rows.length, 1);
  const maxPerLevel = Math.max(1, ...rows.map((r) => r.length));
  const hasBackward = plan.edges.some((e) => BACKWARD_EDGE_KINDS.has(e.kind));

  const width = PAD * 2 + numLevels * NODE_W + (numLevels - 1) * GAP_X;
  const height = PAD * 2 + maxPerLevel * NODE_H + (maxPerLevel - 1) * GAP_Y
    + (hasBackward ? REWORK_DIP + 26 : 0);
  return { pos, width, height };
}

/** The node's status class (the five-vocab face; off-vocabulary
 *  degrades to unknown — honest, never a guess). */
function nodeStatusClass(status: string | null): string {
  if (status === "done") return "wf-node-done";
  if (status === "failed") return "wf-node-failed";
  if (status === "running") return "wf-node-running";
  if (status === "unknown") return "wf-node-unknown";
  // observed -> LIT done class (LIT = done OR observed — the
  // Rail/Strip dots + progress count already follow this); the word
  // channel still reads "Observed", so only the node hue unifies.
  if (status === "observed") return "wf-node-done";
  return "wf-node-unobserved";
}

/** The current node: the first declared node (projection order) whose
 *  status is not done — ONLY when observations exist (a claimed
 *  current without any observation would be fabrication). null ==
 *  nothing to claim (no observations, or all done). The guard is
 *  `!= null`: UiPlanNode.status is `T | null` (REQUIRED field, the
 *  projector fills `?? null`), so it is NEVER undefined — a declared
 *  graph with zero observation (every status null) must NOT light the
 *  first node. */
function currentNodeId(plan: UiPlan): string | null {
  const hasObservation = plan.nodes.some((n) => n.declared && n.status != null);
  if (!hasObservation) return null;
  const cur = plan.nodes.find((n) => n.declared && n.status !== "done");
  return cur?.id ?? null;
}

const SLOT_ORDER = ["layout", "lane_by", "tone", "emphasize"] as const;

function slotValue(plan: UiPlan, slot: string): string {
  if (slot === "layout") return plan.layout ?? "";
  if (slot === "lane_by") return plan.laneBy ?? "";
  if (slot === "tone") return plan.tone ?? "";
  return plan.emphasize.join(", ");
}

export default function WorkflowDag({ plan, onNodeSelect, expandedId, expansionReserve }: {
  plan: UiPlan;
  /** The chip-node expansion wiring: called with the node id
   *  when a CHIP-BEARING node is activated (click / Enter / Space).
   *  Nodes WITHOUT subagents never carry the handler — the gate
   *  `n.workers.length > 0` drives BOTH the chip face and the
   *  interactive face (one gate, no drift): a main-only phase opens
   *  nothing (the interaction law). */
  onNodeSelect?: (id: string) => void;
  /** The id of the node whose expansion panel is OPEN (the anchor
   *  fix): that node is ring-marked so the anchored panel reads as
   *  unfolding FROM it. Pure presentation — the panel itself is
   *  rendered by the parent; this only marks the source node. While
   *  it is set, the backward (rework) arcs YIELD to the panel (see
   *  the edge map): the anchored panel sits in exactly the region
   *  those arcs dip into, and an opaque panel cutting a dashed arc
   *  would leave stray stubs beside the non-expanded nodes. */
  expandedId?: string | null;
  /** The expansion reserve (px, measured by the parent): the vertical
   *  space reserved between the graph and the progress row while the
   *  anchored panel is open, so the panel never covers the progress
   *  face or the sections below it. A MEASURED fact passed in — never
   *  a layout constant here. Absent/0 -> nothing renders (the face is
   *  exactly today's). */
  expansionReserve?: number;
}) {
  const { pos, width, height } = layoutNodes(plan);
  const byId = new Map(plan.nodes.map((n) => [n.id, n]));
  const tone = toneClass(plan.tone);
  const pct = progressPct(plan.progress);
  const currentId = currentNodeId(plan);
  const currentNode = currentId ? byId.get(currentId) : null;
  // hint chips ONLY when something is declared (clean face today)
  const anyDeclared = plan.unspecified.length < SLOT_ORDER.length;

  return (
    <div className={`wf-plan${tone ? ` ${tone}` : ""}`} data-testid="wf-dag">
      {anyDeclared && (
        <div className="wf-plan-hints" data-testid="wf-dag-hints">
          {SLOT_ORDER.map((slot) => {
            const isUnspecified = plan.unspecified.includes(slot);
            return (
              <span key={slot}
                    className={isUnspecified ? "chip wf-plan-unspecified" : "chip"}
                    title={slot}>
                {slot}: {isUnspecified ? UNSPECIFIED_TEXT : slotValue(plan, slot)}
              </span>
            );
          })}
        </div>
      )}

      {/* the graph: nodes as boxes, edges as arrows. width/height ride
          the viewBox so the graph renders at its NATURAL size and never
          scales UP to fill the column (the "DAG too big" complaint);
          max-width:100% still shrinks it on a narrow container. */}
      <svg className="wf-graph" viewBox={`0 0 ${width} ${height}`}
           width={width} height={height}
           role="img" aria-label="Workflow dependency graph"
           data-testid="wf-graph-svg">
        <defs>
          <marker id="wf-arrow" viewBox="0 0 10 10" refX="9" refY="5"
                  markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" className="wf-arrow-head" />
          </marker>
          <marker id="wf-arrow-walked" viewBox="0 0 10 10" refX="9" refY="5"
                  markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" className="wf-arrow-head-walked" />
          </marker>
          <marker id="wf-arrow-rework" viewBox="0 0 10 10" refX="9" refY="5"
                  markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" className="wf-arrow-head-rework" />
          </marker>
        </defs>

        {/* edges first (under the nodes): bezier from source right
            edge to target left edge; arrowhead rides the end.
            BACKWARD edges (retry/rollback) get their OWN face: a
            distinct arc dipping UNDER the node row — ACTIVE (solid
            warning + a 'rework' marker) when the SOURCE node's
            observed status is failed, subdued (dashed) otherwise. */}
        {plan.edges.map((e, i) => {
          const s = pos.get(e.from);
          const t = pos.get(e.to);
          if (!s || !t) return null;
          if (BACKWARD_EDGE_KINDS.has(e.kind)) {
            // While the chip-node expansion is OPEN the backward arcs
            // YIELD: the anchored panel is seated in exactly this
            // region (beneath the node row), and the opaque panel
            // cutting the dashed arc would leave stray dashed stubs
            // poking out beside the NON-expanded nodes). The arc — marker
            // + label included —
            // returns in full when the panel closes. The inner face
            // inside the panel carries no expandedId, so its own
            // rework arcs are unaffected.
            if (expandedId != null) return null;
            const active = byId.get(e.from)?.status === "failed";
            // the arc rises from each ball's BOTTOM (2*BALL_R) and dips
            // under the whole node face (text included) — REWORK_DIP below
            // NODE_H so it never strikes the pulled-out label.
            const sx = s.x + NODE_W / 2;
            const sy = s.y + 2 * BALL_R;
            const tx = t.x + NODE_W / 2;
            const ty = t.y + 2 * BALL_R;
            const dip = Math.max(s.y + NODE_H, t.y + NODE_H) + REWORK_DIP;
            const d = `M ${sx} ${sy} C ${sx} ${dip}, ${tx} ${dip}, ${tx} ${ty}`;
            const cls = active
              ? "wf-edge wf-edge-rework wf-edge-rework-active"
              : "wf-edge wf-edge-rework";
            return (
              <g key={i} data-testid={`wf-edge-rework-${e.from}-${e.to}`}
                 data-active={active ? "true" : "false"}>
                <path d={d} className={cls}
                      markerEnd={active ? "url(#wf-arrow-rework)"
                                        : "url(#wf-arrow)"}
                      fill="none">
                  <title>{`rework: ${e.kind} ${e.from} -> ${e.to}`}</title>
                </path>
                {e.reworkCount !== null ? (
                  <text x={(sx + tx) / 2} y={dip - 8} textAnchor="middle"
                        className={active ? "wf-rework-marker"
                                          : "wf-rework-marker-quiet"}>
                    rework ×{e.reworkCount}
                  </text>
                ) : active ? (
                  <text x={(sx + tx) / 2} y={dip - 8} textAnchor="middle"
                        className="wf-rework-marker">rework</text>
                ) : null}
                {e.on === "fail" && (
                  <text x={(sx + tx) / 2} y={dip + 16} textAnchor="middle"
                        className="wf-edge-label wf-edge-label-fail">FAIL</text>
                )}
              </g>
            );
          }
          const sx = s.x + NODE_W / 2 + BALL_R;
          const sy = s.y + BALL_R;
          const tx = t.x + NODE_W / 2 - BALL_R;
          const ty = t.y + BALL_R;
          const mx = (sx + tx) / 2;
          const d = `M ${sx} ${sy} C ${mx} ${sy}, ${mx} ${ty}, ${tx} ${ty}`;
          const cls = e.recovery ? "wf-edge wf-edge-recovery"
            : e.on ? "wf-edge wf-edge-walked"
            : "wf-edge";
          const marker = e.on ? "url(#wf-arrow-walked)" : "url(#wf-arrow)";
          const label = e.on === "pass" ? "PASS"
            : e.on === "fail" ? "FAIL" : null;
          return (
            <g key={i}>
              <path d={d} className={cls} markerEnd={marker} fill="none">
                {e.recovery
                  ? <title>recovery observed</title>
                  : e.on && <title>{`on: ${e.on}`}</title>}
              </path>
              {label && (
                <text x={mx} y={sy - 8} textAnchor="middle"
                      className={`wf-edge-label ${e.on === "pass" ? "wf-edge-label-pass" : "wf-edge-label-fail"}`}>
                  {label}
                </text>
              )}
            </g>
          );
        })}

        {/* nodes: a BALL (circle, status hue) + a shape glyph + the label
            and status word PULLED OUT below (wrapping, no frame) —
            "nodes as balls + color, no boxes; pull the text out,
            wrap when too wide". The ball carries the hue channel; the glyph carries
            the SHAPE channel (✓ done/observed, ✕ failed, ring running, ?
            unknown, hollow unobserved) so the five statuses never ride on
            color alone. The label wraps in a foreignObject (never clips);
            the status word is SVG text (the distinct evidence face). The
            subagent bridge chip rides the ball corner ONLY when
            the phase carries >=1 subagent worker — a QUIET neutral pill,
            "w"/"w×N", never a status claim, never a glow. The SAME gate
            drives the interactive face. */}
        {plan.nodes.filter(n => n.declared).map((n) => {
          const p = pos.get(n.id);
          if (!p) return null;
          const isCurrent = n.id === currentId;
          const status = n.status ?? null;
          const chip = n.workers.length > 0;
          const interactive = chip && onNodeSelect !== undefined;
          const chipLabel = n.workers.length > 1
            ? `w×${n.workers.length}` : "w";
          const chipW = chipWidth(chipLabel);
          const cx = NODE_W / 2;          // ball centre x (node-local)
          const cy = BALL_R;              // ball centre y
          // chip corner: top-right of the BALL (the label/status live
          // below it now, so the top-right is free — the chip never
          // competes with a face for room or ink).
          const chipX = cx + BALL_R - 6;
          const chipY = cy - BALL_R - 2;
          // the fix-loop rework badge: a quiet corner
          // pill at the TOP-LEFT (mirroring the worker chip's top-right).
          // It rides ONLY when the node carries a rework fact
          // (reworkCount >= 1, the query-time iteration law); it is
          // NON-interactive — the expansion face is gated on workers,
          // never on rework (a rework fact opens NOTHING). The rework
          // mark is a VECTOR circular-arrow (like the ✓/✕ glyphs): the
          // ↻ font glyph is tofu in the mono face, so the icon is drawn,
          // never typed.
          const rework = n.reworkCount != null && n.reworkCount >= 1;
          const reworkCountText = `×${n.reworkCount ?? 0}`;
          const REWORK_ICON_W = 9;           // the vector icon's px width
          const reworkW = chipWidth(reworkCountText) + REWORK_ICON_W + 9;
          const reworkX = cx - BALL_R + 6 - reworkW;
          const cls = `wf-node ${nodeStatusClass(status)}`
            + (isCurrent ? " wf-node-current" : "")
            + (n.emphasized ? " wf-node-emph" : "")
            + (interactive ? " wf-node-chipbtn" : "")
            + (expandedId === n.id ? " wf-node-expanded" : "");
          const subagentWord = `executed by ${n.workers.length} subagent${n.workers.length > 1 ? "s" : ""}`;
          return (
            <g key={n.id} className={cls}
               transform={`translate(${p.x},${p.y})`}
               data-declared={n.declared ? "true" : "false"}
               data-testid={`wf-node-${n.id}`}
               onClick={interactive ? () => onNodeSelect!(n.id) : undefined}
               role={interactive ? "button" : undefined}
               tabIndex={interactive ? 0 : undefined}
               onKeyDown={interactive ? (e) => {
                 if (e.key === "Enter" || e.key === " ") {
                   e.preventDefault();
                   onNodeSelect!(n.id);
                 }
               } : undefined}
               aria-label={interactive
                 ? `${n.label ?? n.id} — ${subagentWord}: ${n.workers.join(", ")}; activate to expand`
                 : undefined}>
              {/* the ball: the node IS a circle, filled with the status hue */}
              <circle cx={cx} cy={cy} r={BALL_R} className="wf-node-ball" />
              {/* SHAPE channel glyphs (dual-coding law) */}
              {(status === "done" || status === "observed") && (
                <path d={`M ${cx - 8} ${cy} L ${cx - 2} ${cy + 6} L ${cx + 9} ${cy - 7}`}
                      className="wf-node-glyph-check" />
              )}
              {status === "failed" && (
                <path d={`M ${cx - 7} ${cy - 7} L ${cx + 7} ${cy + 7} M ${cx + 7} ${cy - 7} L ${cx - 7} ${cy + 7}`}
                      className="wf-node-glyph-cross" />
              )}
              {status === "running" && (
                <circle cx={cx} cy={cy} r={BALL_R + 5} className="wf-node-glyph-ring" />
              )}
              {status === "unknown" && (
                <text x={cx} y={cy + 5} textAnchor="middle"
                      className="wf-node-glyph-q">?</text>
              )}
              {/* the label: PULLED OUT below the ball, wraps (foreignObject) */}
              <foreignObject x={cx - LABEL_W / 2} y={LABEL_Y}
                             width={LABEL_W} height={LABEL_H}>
                <div className="wf-node-label">
                  {n.label ?? n.id}
                </div>
              </foreignObject>
              {/* the status word: SVG text (the distinct evidence face) */}
              <text x={cx} y={STATUS_Y} textAnchor="middle"
                    className="wf-node-status">
                {stepStatusWord(status ?? "unobserved")}
              </text>
              {chip && (
                <g data-testid={`wf-chip-${n.id}`} className="wf-node-chip-g">
                  <title>{`${subagentWord}: ${n.workers.join(", ")}`}</title>
                  <rect className="wf-node-chip"
                        x={chipX} y={chipY}
                        width={chipW} height={CHIP_H} rx={CHIP_H / 2} />
                  <text className="wf-node-chip-t"
                        x={chipX + chipW / 2} y={chipY + 11}
                        textAnchor="middle">
                    {chipLabel}
                  </text>
                </g>
              )}
              {rework && (
                <g data-testid={`wf-rework-${n.id}`} className="wf-node-rework-g">
                  <title>{`rework ×${n.reworkCount ?? 0} — the fix loop iterated this node`}</title>
                  <rect className="wf-rework-chip"
                        x={reworkX} y={chipY}
                        width={reworkW} height={CHIP_H} rx={CHIP_H / 2} />
                  {/* the rework mark: a VECTOR circular-arrow (a font ↻
                      glyph is tofu in the mono face, so it is drawn the
                      same way the ✓/✕ node glyphs are — strokes, no
                      font). It sits at the pill's left; the count rides
                      beside it. Geometry: a ~300° clockwise arc + a
                      chevron arrowhead at the top (pointing the way the
                      loop turns), in a ~9x9 icon-local box. */}
                  <g transform={`translate(${reworkX + 2}, ${chipY + 2.5})`}
                     className="wf-rework-chip-icon">
                    <path className="wf-rework-icon-arc"
                          d="M 9.1 5.5 A 3.6 3.6 0 1 1 5.5 1.9" />
                    <path className="wf-rework-icon-head"
                          d="M 7.7 1.9 L 5.5 0.7 L 5.5 3.1 Z" />
                  </g>
                  <text className="wf-rework-chip-t"
                        x={reworkX + REWORK_ICON_W + 8 + (reworkW - REWORK_ICON_W - 8) / 2}
                        y={chipY + 11} textAnchor="middle">
                    {reworkCountText}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </svg>

      {/* the expansion reserve: while the anchored panel is open the
          parent measures how far it reaches below the graph and
          reserves exactly that space HERE — between the graph and the
          progress row — so the opened panel pushes the progress face
          and the sections below it clear instead of covering them.
          Absent/0 -> nothing renders (the face is exactly today's). */}
      {expansionReserve !== undefined && expansionReserve > 0 && (
        <div aria-hidden="true" style={{ height: `${expansionReserve}px` }} />
      )}

      {/* progress face: done COUNT ratio + current step ("how far it has come") */}
      {plan.progress && pct !== null && (
        <div className="wf-plan-progress" data-testid="wf-dag-progress">
          <div className="wf-bar" aria-hidden="true">
            <div className="wf-bar-fill" style={{ width: `${pct}%` }} />
          </div>
          <span>
            {plan.progress.done}/{plan.progress.total} steps done
            {currentNode && (
              <> · current: <span className="font-mono">{currentNode.label ?? currentNode.id}</span></>
            )}
          </span>
        </div>
      )}
    </div>
  );
}
