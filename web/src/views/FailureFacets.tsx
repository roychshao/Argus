// FailureFacets.tsx — v0.0.8 T5 failure-analysis + bottleneck panel over the
// T2 faces. Counts and distributions ONLY — ruling 4A forbids any cause
// vocabulary here, and the honest absence lines never fold a missing
// observation into a 0. Pure model exported for vitest (views stay thin).
//
// Expansion honesty: the payload carries NO event ids anywhere on this
// surface, so nothing here offers a click-to-events expansion — per the
// brief, a face without a carrier stays non-expandable (honest absence);
// the drill path lives where anchors exist (run detail, evidence rows).
import type { BottleneckFace, FailureFacetsFace } from "../api";
import { Badge, type BadgeTone } from "./shared";

export interface FacetRow {
  key: string;
  label: string;
  count: number;
  tone?: BadgeTone;
}

export interface BottleneckModel {
  slowestStage: { stepId: string; p50Text: string } | null;
  slowestTool: { name: string; p50Text: string } | null;
  hotspots: { from: string; to: string; n: number }[];
}

export interface FailureModel {
  exitCodes: FacetRow[];
  failedVerifications: number | null;
  stageKinds: FacetRow[];
  bottleneck: BottleneckModel | null;
}

function isNum(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}

/** avg/p50 ms -> the same readable span shape as statsCards.fmtDuration. */
export function fmtSpanMs(ms: number): string {
  const s = ms / 1000;
  if (s < 90) return `${Math.max(1, Math.round(s))}s`;
  const m = s / 60;
  if (m < 90) return `${m.toFixed(m < 10 ? 1 : 0)}min`;
  return `${(m / 60).toFixed(1)}h`;
}

/** exit-code keys sort NUMERIC ascending (string sort would put 10 < 2);
 *  a non-object map (degenerate server payload) is treated as EMPTY —
 *  honestly absent, never iterated blindly. */
const numericKeys = (m: Record<string, number> | undefined): string[] =>
  m && typeof m === "object" ? Object.keys(m).sort((a, b) => (isNum(Number(a)) && isNum(Number(b))
    ? Number(a) - Number(b)
    : a < b ? -1 : a > b ? 1 : 0)) : [];

export function failureModel(
  facets?: FailureFacetsFace | null,
  bottleneck?: BottleneckFace | null,
): FailureModel | null {
  if (!facets && !bottleneck) return null; // field absent -> Not available
  const exitCodes: FacetRow[] = facets
    ? numericKeys(facets.exit_code_hist).map((code) => ({
        key: code, label: `exit ${code}`, count: facets.exit_code_hist![code],
        tone: Number(code) === 0 ? "success" : "error",
      }))
    : [];
  const stageKinds: FacetRow[] = facets
    ? numericKeys(facets.by_stage_kind).map((k) => ({
        key: k, label: k, count: facets.by_stage_kind![k],
      }))
    : [];
  let bn: BottleneckModel | null = null;
  if (bottleneck) {
    bn = {
      slowestStage: bottleneck.slowest_stage_p50
        ? { stepId: bottleneck.slowest_stage_p50.step_id,
            p50Text: fmtSpanMs(bottleneck.slowest_stage_p50.p50_ms) }
        : null,
      slowestTool: bottleneck.slowest_tool
        ? { name: bottleneck.slowest_tool.name,
            p50Text: fmtSpanMs(bottleneck.slowest_tool.p50_ms) }
        : null,
      hotspots: bottleneck.rework_hotspots.map((h) => ({
        from: h.from_phase, to: h.to_phase, n: h.rework_n,
      })),
    };
  }
  return {
    exitCodes,
    failedVerifications: facets && isNum(facets.failed_verifications)
      ? facets.failed_verifications : null,
    stageKinds,
    bottleneck: bn,
  };
}

// ------------------------------------------------------------------- face
function CountRow({ row }: { row: FacetRow }) {
  return (
    <div className="flex items-center gap-1 text-xs min-w-0" data-testid={`facet-row-${row.key}`}>
      {row.tone ? (
        <Badge tone={row.tone} title={`${row.label}: ${row.count} observations`}>
          <span className="min-w-0 whitespace-normal">{row.label}</span>
        </Badge>
      ) : (
        <span className="font-mono truncate-1" title={row.label}>{row.label}</span>
      )}
      <span className="text-ink-soft ml-auto shrink-0">{row.count}</span>
    </div>
  );
}

export default function FailureFacets({ facets, bottleneck }:
{ facets?: FailureFacetsFace | null; bottleneck?: BottleneckFace | null }) {
  const m = failureModel(facets, bottleneck);
  if (!m) {
    return (
      <div className="card p-4" data-testid="failure-facets">
        <div className="text-xs text-ink-soft">Failure facets</div>
        <p className="text-sm text-ink-soft mt-1">Not available — this server does not expose the failure faces.</p>
      </div>
    );
  }
  return (
    <div className="card p-4 min-w-0" data-testid="failure-facets">
      <div className="text-xs text-ink-soft"
           title="Counts and distributions only — cause attribution is out of scope by design">
        Failure facets
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-x-6 gap-y-2 mt-2">
        <div>
          <p className="text-xs font-semibold text-ink">Exit codes — result-event counts</p>
          {m.exitCodes.length === 0 && (
            <p className="text-xs text-ink-soft mt-1">No structured exit codes observed.</p>
          )}
          <div className="flex flex-col gap-1 mt-1">
            {m.exitCodes.map((r) => <CountRow key={r.key} row={r} />)}
          </div>
        </div>
        <div>
          <p className="text-xs font-semibold text-ink">Stage kinds — stage_marker counts</p>
          {m.stageKinds.length === 0 && (
            <p className="text-xs text-ink-soft mt-1">No stage_marker facts observed.</p>
          )}
          <div className="flex flex-col gap-1 mt-1">
            {m.stageKinds.map((r) => <CountRow key={r.key} row={r} />)}
          </div>
        </div>
        <div>
          <p className="text-xs font-semibold text-ink">Failed verification records</p>
          <p className="text-sm font-semibold text-ink mt-1"
             data-testid="facet-failed-verifications">
            {m.failedVerifications === null ? "Not available" : m.failedVerifications}
          </p>
        </div>
      </div>
      {m.bottleneck && (
        <div className="mt-3 flex flex-col gap-1" data-testid="bottleneck-panel">
          <p className="text-xs font-semibold text-ink">Bottleneck — slowest by p50</p>
          <div className="text-xs min-w-0" data-testid="bottleneck-slowest-stage">
            <span className="text-ink-soft">Slowest step: </span>
            {m.bottleneck.slowestStage ? (
              <span className="font-mono truncate-1 text-ink"
                    title={m.bottleneck.slowestStage.stepId}>
                {m.bottleneck.slowestStage.stepId}
              </span>
            ) : <span className="text-ink-soft">Not available — no measurable step durations</span>}
            {m.bottleneck.slowestStage && (
              <span className="text-ink-soft"> · p50 {m.bottleneck.slowestStage.p50Text}</span>
            )}
          </div>
          <div className="text-xs min-w-0" data-testid="bottleneck-slowest-tool">
            <span className="text-ink-soft">Slowest tool: </span>
            {m.bottleneck.slowestTool ? (
              <span className="font-mono truncate-1 text-ink"
                    title={m.bottleneck.slowestTool.name}>
                {m.bottleneck.slowestTool.name}
              </span>
            ) : <span className="text-ink-soft">Not available — no measurable tool latencies</span>}
            {m.bottleneck.slowestTool && (
              <span className="text-ink-soft"> · p50 {m.bottleneck.slowestTool.p50Text}</span>
            )}
          </div>
          <p className="text-xs font-semibold text-ink mt-1">Rework hotspots — sequence-recovery counts</p>
          {m.bottleneck.hotspots.length === 0 && (
            <p className="text-xs text-ink-soft">No phase-rank decreases observed.</p>
          )}
          <div className="flex flex-col gap-1">
            {m.bottleneck.hotspots.map((h) => (
              <div key={`${h.from}>${h.to}`} className="text-xs min-w-0"
                   title={`Sequence-recovery transitions ${h.from} to ${h.to} — a count, cause not named`}
                   data-testid={`hotspot-${h.from}-${h.to}`}>
                <span className="text-ink">
                  Sequence recovery {h.from}→{h.to}
                </span>
                <span className="text-ink-soft"> · {h.n} observations</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
