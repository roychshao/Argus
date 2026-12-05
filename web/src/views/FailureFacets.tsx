// FailureFacets.tsx — v0.0.8 T5 failure-analysis + bottleneck model,
// REBUILT v0.0.8 R2 into the three Failure & Flow zone panels of the
// 12-col dashboard (anchor mock-dashboard.html: facets span 5 + bottleneck
// span 4 + rework hotspots span 3). The PURE model below is UNCHANGED —
// FailureFacets.test.ts pins ride it verbatim.
//
// Counts and distributions ONLY — ruling 4A forbids any cause vocabulary
// here, and the honest absence lines never fold a missing observation into
// a 0. The exit-code histogram's EMPTY state is a stated sentence
// ("No failed exit codes observed in corpus") — never a blank panel (R2
// brief directive).
//
// Expansion honesty: the payload carries NO event ids anywhere on this
// surface, so nothing here offers a click-to-events expansion — per the
// brief, a face without a carrier stays non-expandable (honest absence);
// the drill path lives where anchors exist (run detail, evidence rows).
import type { BottleneckFace, FailureFacetsFace } from "../api";
import { type BadgeTone } from "./shared";
import { StatusChip, type ChipTone } from "../components/StatusChip";
import { Tooltip } from "../components/Tooltip";
import type { StatsCardModel } from "./StatsCards";

const NOT_AVAILABLE = "Not available";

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

function chipTone(t: BadgeTone): ChipTone {
  return t === "muted-purple" ? "neutral" : t;
}

function CountRow({ row }: { row: FacetRow }) {
  return (
    <div className="flex items-center gap-1 text-xs min-w-0" data-testid={`facet-row-${row.key}`}>
      {row.tone ? (
        <StatusChip tone={chipTone(row.tone)}
                    label={`${row.label} ${row.count}`}
                    title={`${row.label}: ${row.count} observations`} />
      ) : (
        <span className="ds-mono truncate-1" title={row.label}>{row.label}</span>
      )}
      <span className="ds-small ml-auto shrink-0">{row.tone ? "" : row.count}</span>
    </div>
  );
}

/** the anchor headline: three data-derived numbers with word labels —
 *  every null half rides NOT_AVAILABLE (absent != 0, never a fake 0). */
function Headline({ items }: { items: Array<{ key: string; value: string; label: string }> }) {
  return (
    <div className="flex flex-wrap gap-x-6 gap-y-2 mt-2">
      {items.map((i) => (
        <div key={i.key}>
          <div className="ds-kpi-num">{i.value}</div>
          <div className="ds-small">{i.label}</div>
        </div>
      ))}
    </div>
  );
}

export default function FailureFacets({ facets, bottleneck, verification, runsFailed }:
{ facets?: FailureFacetsFace | null; bottleneck?: BottleneckFace | null;
  /** the v0.0.7.1 Verification Evidence card model (honesty face keeps a
   *  visible home in the failure panel — its cells ride the model). */
  verification?: StatsCardModel | null;
  /** totals.by_status.failed — the anchor headline's third number. */
  runsFailed?: number | null }) {
  const m = failureModel(facets, bottleneck);
  const ver = verification?.verifications;
  const notObserved = ver?.find((c) => c.status === "not_observed")?.count ?? null;
  if (!m && !ver) {
    return (
      <div className="ds-panel min-w-0 col-span-12" data-testid="failure-facets">
        <div className="ds-kpi-label">Failure facets</div>
        <p className="text-sm text-ink-soft mt-1">Not available — this server does not expose the failure faces.</p>
      </div>
    );
  }
  return (
    <>
      {(m || ver) && (
        <div className="ds-panel min-w-0 col-span-12 lg:col-span-5"
             data-testid={m ? "failure-facets" : "verification-evidence"}>
          <Tooltip text="Counts and distributions only — cause attribution is out of scope by design">
            <div className="ds-kpi-label">Failure analysis — counts only, no cause claims</div>
          </Tooltip>
          <Headline items={[
            { key: "ver-failed",
              value: m && m.failedVerifications !== null ? String(m.failedVerifications) : NOT_AVAILABLE,
              label: "verifications failed" },
            { key: "not-observed",
              value: notObserved === null ? NOT_AVAILABLE : String(notObserved),
              label: "not observed" },
            { key: "runs-failed",
              value: isNum(runsFailed) ? String(runsFailed) : NOT_AVAILABLE,
              label: "runs failed" },
          ]} />
          {verification && (
            <div className="mt-3 min-w-0" data-testid="stats-card-verification">
              <div className="ds-kpi-label">{verification.label}</div>
              <div className="ds-kpi-num mt-1">{verification.value}</div>
              {verification.hint && <div className="ds-small">{verification.hint}</div>}
              <div className="mt-1 flex flex-wrap gap-x-2 gap-y-1">
                {(verification.verifications ?? []).map((c) => (
                  <StatusChip key={c.status} tone={chipTone(c.tone)} size="sm"
                              label={`${c.label} ${c.count === null ? NOT_AVAILABLE : c.count}`}
                              title={`${c.status}: ${c.count ?? NOT_AVAILABLE}`} />
                ))}
              </div>
            </div>
          )}
          <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-2">
            <div className="min-w-0">
              <p className="text-xs font-semibold text-ink">Exit codes — result-event counts</p>
              {m && m.exitCodes.length === 0 && (
                <p className="ds-small mt-1" data-testid="histogram-empty">
                  No failed exit codes observed in corpus
                </p>
              )}
              {!m && (
                <p className="ds-small mt-1">Not available — this server does not expose the failure faces.</p>
              )}
              <div className="flex flex-col gap-1 mt-1">
                {m?.exitCodes.map((r) => <CountRow key={r.key} row={r} />)}
              </div>
            </div>
            <div className="min-w-0">
              <p className="text-xs font-semibold text-ink">Stage kinds — stage_marker counts</p>
              {m && m.stageKinds.length === 0 && (
                <p className="ds-small mt-1">No stage_marker facts observed.</p>
              )}
              <div className="flex flex-col gap-1 mt-1">
                {m?.stageKinds.map((r) => <CountRow key={r.key} row={r} />)}
              </div>
            </div>
          </div>
        </div>
      )}
      {m?.bottleneck && (
        <div className="ds-panel min-w-0 col-span-12 md:col-span-6 lg:col-span-4"
             data-testid="bottleneck-panel">
          <div className="ds-kpi-label">Bottlenecks — slowest by p50</div>
          <div className="mt-2 text-xs min-w-0" data-testid="bottleneck-slowest-stage">
            <span className="ds-small">Slowest step: </span>
            {m.bottleneck.slowestStage ? (
              <span className="ds-mono truncate-1 text-ink"
                    title={m.bottleneck.slowestStage.stepId}>
                {m.bottleneck.slowestStage.stepId}
              </span>
            ) : <span className="ds-small">Not available — no measurable step durations</span>}
            {m.bottleneck.slowestStage && (
              <span className="ds-small"> · p50 {m.bottleneck.slowestStage.p50Text}</span>
            )}
          </div>
          <div className="mt-1 text-xs min-w-0" data-testid="bottleneck-slowest-tool">
            <span className="ds-small">Slowest tool: </span>
            {m.bottleneck.slowestTool ? (
              <span className="ds-mono truncate-1 text-ink"
                    title={m.bottleneck.slowestTool.name}>
                {m.bottleneck.slowestTool.name}
              </span>
            ) : <span className="ds-small">Not available — no measurable tool latencies</span>}
            {m.bottleneck.slowestTool && (
              <span className="ds-small"> · p50 {m.bottleneck.slowestTool.p50Text}</span>
            )}
          </div>
        </div>
      )}
      {m?.bottleneck && (
        <div className="ds-panel min-w-0 col-span-12 md:col-span-6 lg:col-span-3"
             data-testid="rework-hotspots">
          <Tooltip text="Transitions counted from order notes — a count, cause never named">
            <div className="ds-kpi-label">Rework hotspots</div>
          </Tooltip>
          {m.bottleneck.hotspots.length === 0 && (
            <p className="ds-small mt-1">No phase-rank decreases observed.</p>
          )}
          <div className="mt-1 flex flex-col gap-1">
            {m.bottleneck.hotspots.map((h) => (
              <div key={`${h.from}>${h.to}`}
                   className="flex items-center gap-2 min-w-0"
                   title={`Sequence-recovery transitions ${h.from} to ${h.to} — a count, cause not named`}
                   data-testid={`hotspot-${h.from}-${h.to}`}>
                <StatusChip tone="neutral" size="sm" label={`${h.from} → ${h.to}`} />
                <span className="ds-kpi-num" style={{ fontSize: "16px" }}>×{h.n}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  );
}
