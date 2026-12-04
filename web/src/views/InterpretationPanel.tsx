// InterpretationPanel — Methodology Analysis + Evidence Drill-down on a run
// detail (v0.0.3.1 blade-4 information architecture, zones 3–4).
//   status: the FOUR states come from the existing pure classifier
//     (interpState.ts): error -> 解讀記錄載入失敗+retry | absent -> 尚未辨識 |
//     history-only / current -> the record body. A failed fetch is never
//     collapsed into '尚未辨識' (CT2).
//   methodology: recognized values render their word; the observational-
//     completeness line is recognition-DRIVEN (v0.0.6 §5.4 — the previously
//     hardcoded evidence-lacking line mislabelled every unrecognized run;
//     absent/null recognition renders NO line at all).
//   honesty sentence (fixed copy, brief Step 2): observing a Skill or event
//     does not prove the methodology was followed in full.
//   evidence: grouped by source channel (fingerprint / declared); each
//     fingerprint row drills into the canonical event via paged /events
//     (CF-T5.1: both evidence VALUE sinks render through redactString —
//     values can carry credential shapes just like payloads/args)
//     (capped-pages honesty from evidence.ts stays). Raw payloads display
//     through payloadPreview's redact-before-slice masking (F1) with a
//     per-run in-memory 「顯示未遮罩原文」toggle,
//     and a banner states excerpt-vs-complete via payloadPreview.truncated —
//     never silent truncation.
//   history: records by created_at asc, supersedes arrows, with aria order
//     text so the chain reads correctly to assistive tech.
import { useState } from "react";
import {
  listRunEvents,
  type DataSourceEntry, type Evidence, type InterpretationRecord,
  type InterpretationResponse, type CanonicalEvent,
} from "../api";
import {
  findEventByFingerprint, isDeclaredRef, shortId, payloadPreview, tierChip,
  MAX_EVIDENCE_PAGES,
} from "../evidence";
import { classifyInterp } from "../interpState";
import { recognitionCopy } from "../stepsModel";
import { redactString } from "../redact";
import { UNRECOGNIZED as UNRECOGNIZED_FALLBACK } from "../runRow";
import { MethodologyBadge, NoDevActivityChip, fmtTime, Button, Badge } from "./shared";

// Exported for the literal/glyph pin in runModel.test.ts (fix round F1+F3):
// brief-verbatim copy, traditional 觀, NO trailing 。 — do not "correct".
export const HONESTY_SENTENCE = "Observing a skill or an event does not prove full adherence to the methodology";

// F-T4-R1 tier honesty chip (v0.0.5 fix round): a small persistent label in
// the evidence area, shown IFF some event of the viewed run carries
// metadata.tier == "skeleton" (condition + copy ride the pure tierChip map
// in evidence.ts — vitest-pinned both directions). Absence of the chip ==
// full tier: the live collector stamps metadata.tier on EVERY event it
// pushes, so no marker anywhere is proof of full, not silence.
// C-T4.1 recipe: .chip fill + ink text, the warning hue lives in the 8px
// dot (anomaly-notice slot, same as the dev_activity chip).
function TierHonestyChip({ skeleton }: { skeleton?: boolean }) {
  const chip = tierChip(skeleton === true);
  if (!chip) return null;
  return (
    <Badge tone="warning" title={chip.title} className="border-warning/50">
      <span className="min-w-0 whitespace-normal">{chip.label}</span>
    </Badge>
  );
}

// Exported for the v0.0.6 T4 workflow rail: an instance's event_id is the
// same canonical-event lookup a fingerprint ref is, so SuperpowersWorkflow
// reuses this drill verbatim (single-event fetch via paged /events, redact
// respected). Declared refs keep their static provenance line.
export function EvidenceDrill({ ds, runId, ev, showRaw }:
  { ds: DataSourceEntry; runId: string; ev: Evidence; showRaw: boolean }) {
  const [open, setOpen] = useState(false);
  const [state, setState] = useState<
    { phase: "idle" } | { phase: "loading" } |
    { phase: "found"; event: CanonicalEvent; pages: number } |
    { phase: "missing"; pages: number; truncated: boolean } |
    { phase: "error"; message: string }
  >({ phase: "idle" });

  const declared = isDeclaredRef(ev);

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (!next || declared || state.phase === "found" || state.phase === "loading") return;
    setState({ phase: "loading" });
    try {
      const r = await findEventByFingerprint(
        (afterSeq, limit) => listRunEvents(ds, runId, afterSeq, limit),
        ev.ref,
      );
      setState(r.event
        ? { phase: "found", event: r.event, pages: r.pagesScanned }
        : { phase: "missing", pages: r.pagesScanned, truncated: r.truncated });
    } catch (e) {
      setState({ phase: "error", message: e instanceof Error ? e.message : String(e) });
    }
  };

  if (declared) {
    // Static provenance line: the value came from declared config, not events.
    // v0.0.4.1 T1: ref + value are identifiers -> single-line truncate-1,
    // full values on title (value stays MASKED — title never de-redacts).
    return (
      <li className="text-sm card band-muted p-2 flex flex-wrap items-center gap-1 min-w-0">
        <span className="chip font-mono shrink-0">declared</span>
        <code className="font-mono truncate-1 text-ink" title={ev.ref}>{ev.ref}</code>
        <span className="text-ink-soft shrink-0"> → </span>
        <span className="text-ink truncate-1" title={redactString(ev.value).text}>{redactString(ev.value).text}</span>
      </li>
    );
  }

  return (
    <li className="text-sm">
      <Button
        variant="secondary"
        onClick={() => void toggle()}
        aria-expanded={open}
        className="w-full justify-start min-h-[40px] px-2 py-1 flex-wrap"
      >
        <span className="chip font-mono">fingerprint</span>
        {/* v0.0.4.1 T2 F-1 (Roy ruling): the truncate boundary is value-SHAPE,
            not evidence-type — a whitespace-free identifier truncates in the
            fingerprint channel too (mirror the declared value above; title
            keeps the FULL masked value). Wrapping stays ONLY in the pre. */}
        <span className="truncate-1" title={redactString(ev.value).text}>{redactString(ev.value).text}</span>
        <span className="font-mono text-xs text-ink-soft ml-auto truncate-1">{shortId(ev.ref)}</span>
        <span className="text-xs text-ink-soft">{open ? "Collapse ▲" : "View events ▼"}</span>
      </Button>
      {open && (
        <div className="mt-1 ml-2 pl-3" style={{ borderLeft: "2px solid var(--color-border)" }}>
          {state.phase === "loading" && <p className="text-xs text-ink-soft">Fetching…</p>}
          {state.phase === "error" && (
            <p className="text-xs text-error" role="alert">Verification fetch failed: {state.message}</p>
          )}
          {state.phase === "missing" && (
            <p className="text-xs text-ink">
              <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-warning mr-1.5" />
              Event not found after scanning {state.pages} pages
              {state.truncated ? ` — beyond the ${MAX_EVIDENCE_PAGES}-page cap, more pages exist` : " — it may have been pruned"}
            </p>
          )}
          {state.phase === "found" && (() => {
            // excerpt-vs-complete is DECIDED by payloadPreview, then stated.
            // F1: payloadPreview.maskedText redacts the FULL payload before
            // applying the 2000-char cap — the masked default view can never
            // render a credential cut mid-token at the boundary.
            const prev = payloadPreview(state.event.payload);
            return (
              <div className="card p-2 text-xs flex flex-col gap-1">
                <div className="flex flex-wrap gap-2 items-center">
                  <span className="font-semibold text-ink">{state.event.kind}</span>
                  <span className="font-mono text-ink-soft">seq {state.event.seq}</span>
                  <span className="text-ink-soft">{fmtTime(state.event.occurred_at)}</span>
                  <span className="text-ink-soft truncate-1" title={`runtime: ${state.event.source.runtime}`}>runtime: {state.event.source.runtime}</span>
                </div>
                <div className="font-mono truncate-1 text-ink-soft"
                     title={state.event.event_id}>{state.event.event_id}</div>
                {/* truncation banner — never a silent cut */}
                <p className="text-xs text-ink card band-muted px-2 py-1">
                  {prev.truncated ? "Truncated excerpt — get the full payload via the events endpoint pages" : "Full payload below"}
                </p>
                {/* masking banner + per-run in-memory raw toggle (state lives in the panel) */}
                <p className="text-xs text-ink-soft">
                  {prev.masked ? "Content masked by the display layer — credential patterns" : "No common credential pattern detected — showing raw text"}
                  {" · "}
                  {showRaw ? "Now showing: unmasked raw text" : "Now showing: masked text"}
                </p>
                <pre className="whitespace-pre-wrap break-all band-muted rounded p-2 max-h-64 overflow-auto text-ink">
                  {showRaw ? prev.text : prev.maskedText}
                </pre>
              </div>
            );
          })()}
        </div>
      )}
    </li>
  );
}

function RecordBody({ ds, runId, rec, showRaw }:
  { ds: DataSourceEntry; runId: string; rec: InterpretationRecord; showRaw: boolean }) {
  const fingerprints = rec.evidence.filter((e) => !isDeclaredRef(e));
  const declareds = rec.evidence.filter((e) => isDeclaredRef(e));
  // v0.0.8 T5 (design §5 progressive disclosure; the logged T4 hierarchy
  // conflict): the evidence LIST was fully open at first paint — 20 rows of
  // secondary detail front-loaded on every run page. Minimal redesign = the
  // panel's OWN disclosure-button pattern (the reinterpretation-history
  // button): collapsed by DEFAULT, count visible in the header, rows render
  // only when opened. No new affordance class; the per-row truncate+title
  // law and the existing 「View events」 drill are unchanged inside.
  const [evOpen, setEvOpen] = useState(false);
  // v0.0.6 §5.4: the completeness line rides the record's recognition field
  // (exact table strings). Absent/null (pre-v0.0.6 server or legacy NULL row)
  // -> NO line — the methodology badge above already states unrecognized honestly;
  // recognized -> NO line (the workflow view implies it).
  const recCopy = recognitionCopy(rec.recognition);
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <MethodologyBadge methodology={rec.methodology ?? UNRECOGNIZED_FALLBACK} />
        <NoDevActivityChip devActivity={rec.dev_activity} />
        <span className="text-xs text-ink-soft">{fmtTime(rec.created_at)}</span>
        <span className="text-xs font-mono text-ink-soft ml-auto">{shortId(rec.interpretation_id)}</span>
      </div>
      {/* the four methodology states, each in words — no fabricated reasons */}
      {rec.methodology === null && (
        <p className="text-xs text-ink-soft">methodology is null — the backend named nothing; shown as unrecognized.</p>
      )}
      {recCopy && (
        <p className="text-sm text-ink">
          <span aria-hidden className="inline-block w-2 h-2 rounded-full bg-neutral mr-1.5" />
          <span className="chip font-mono mr-1.5">
            <span className="truncate-1">{recCopy.label}</span>
          </span>
          {recCopy.note}
        </p>
      )}
      <p className="text-xs text-ink-soft">produced_by: {rec.produced_by}</p>

      <div>
        <Button
          variant="secondary"
          onClick={() => setEvOpen((v) => !v)}
          aria-expanded={evOpen}
          className="px-3"
          data-testid="evidence-disclosure"
        >
          Evidence — {rec.evidence.length} items{evOpen ? " ▲" : " ▼"}
        </Button>
        <p className="text-xs text-ink-soft mt-0.5">{HONESTY_SENTENCE}</p>
        {evOpen && (
          <ul className="flex flex-col gap-1 mt-1.5">
            {rec.evidence.length === 0 && (
              <li className="text-xs text-ink-soft">No decisive evidence.</li>
            )}
            {fingerprints.length > 0 && (
              <li className="text-xs font-semibold text-ink-soft pt-1">Event channel — fingerprint, traceable to a canonical event</li>
            )}
            {fingerprints.map((ev, i) => (
              <EvidenceDrill key={`fp:${ev.ref}:${i}`} ds={ds} runId={runId} ev={ev} showRaw={showRaw} />
            ))}
            {declareds.length > 0 && (
              <li className="text-xs font-semibold text-ink-soft pt-1">Declared channel — from declaration config, not event observation</li>
            )}
            {declareds.map((ev, i) => (
              <EvidenceDrill key={`dc:${ev.ref}:${i}`} ds={ds} runId={runId} ev={ev} showRaw={showRaw} />
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

export default function InterpretationPanel({ ds, data, runId, error, onRetry,
  skeletonRun }:
  { ds: DataSourceEntry; data: InterpretationResponse | null; runId: string;
    error?: string | null; onRetry?: () => void; skeletonRun?: boolean }) {
  const [showHistory, setShowHistory] = useState(false);
  // per-run, in-memory only (component instance is run-scoped): NEVER persisted.
  const [showRaw, setShowRaw] = useState(false);

  const kind = classifyInterp(error, data).kind;

  if (kind === "error") {
    return (
      <section id="methodology-analysis" aria-label="Methodology analysis" className="card rail-error p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="font-semibold text-ink">Methodology analysis</h2>
          <TierHonestyChip skeleton={skeletonRun} />
        </div>
        <p className="text-sm text-error mt-1" role="alert">
          Interpretation record failed to load: {error}
        </p>
        {onRetry && (
          <Button variant="primary" onClick={onRetry} className="mt-2 px-4">
            Retry load
          </Button>
        )}
      </section>
    );
  }

  if (kind === "absent") {
    return (
      <section id="methodology-analysis" aria-label="Methodology analysis" className="card p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="font-semibold text-ink">Methodology analysis</h2>
          <TierHonestyChip skeleton={skeletonRun} />
        </div>
        <p className="text-sm text-ink-soft mt-1">Not interpreted yet — this run has no interpretation record.</p>
        <p className="text-xs text-ink-soft mt-1">{HONESTY_SENTENCE}</p>
      </section>
    );
  }

  // history is contractually ascending; sort defensively by created_at anyway
  const chain = data ? [...data.history].sort((a, b) =>
    a.created_at === b.created_at
      ? 0
      : a.created_at < b.created_at ? -1 : 1) : [];

  return (
    <section id="methodology-analysis" aria-label="Methodology analysis and evidence" className="card p-4 flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="font-semibold text-ink">Methodology analysis</h2>
        {/* the tier chip stays visible in EVERY panel state — a skeleton run
            with thin (or absent) evidence is exactly where it matters */}
        <TierHonestyChip skeleton={skeletonRun} />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        {/* evidence raw-display toggle: text + dot dual-coded, in-memory only */}
        <label className="inline-flex items-center gap-2 text-xs text-ink min-h-[40px] cursor-pointer">
          <input
            type="checkbox"
            checked={showRaw}
            onChange={(e) => setShowRaw(e.target.checked)}
            className="w-4 h-4"
            style={{ accentColor: "var(--color-accent)" }}
          />
          Show unmasked raw text
          <span aria-hidden className={`w-2 h-2 rounded-full ${showRaw ? "bg-warning" : "bg-success"}`} />
          <span className="text-ink-soft">{showRaw ? "Now showing raw text" : "Now showing masked text"}</span>
        </label>
      </div>

      {data?.current ? (
        <RecordBody ds={ds} runId={runId} rec={data.current} showRaw={showRaw} />
      ) : (
        <p className="text-sm text-ink-soft">current is null — only history versions exist; no latest version to point at.</p>
      )}

      {chain.length > 1 && (
        <div>
          <Button
            variant="secondary"
            onClick={() => setShowHistory((v) => !v)}
            aria-expanded={showHistory}
            className="px-3"
          >
            Reinterpretation history — {chain.length} versions{showHistory ? " ▲" : " ▼"}
          </Button>
          {showHistory && (
            <ol className="mt-2 flex flex-col" aria-label={`Reinterpretation history: oldest to newest, ${chain.length} versions, version 1 is the oldest`}>
              {chain.map((rec, i) => (
                <li key={rec.interpretation_id}>
                  {i > 0 && (
                    <div className="text-xs text-ink-soft py-1 pl-2">
                      ↓ supersedes {shortId(rec.supersedes ?? chain[i - 1].interpretation_id)}
                      {rec.supersedes === null && "This version carries no supersedes field"}
                    </div>
                  )}
                  <div className={`card p-3${i === chain.length - 1 ? " border-ink-soft" : ""}`}>
                    <p className="text-xs text-ink-soft mb-1" aria-live="off">
                      Version {i + 1}/{chain.length} · {fmtTime(rec.created_at)} · sorted oldest to newest
                    </p>
                    <RecordBody ds={ds} runId={runId} rec={rec} showRaw={showRaw} />
                  </div>
                </li>
              ))}
            </ol>
          )}
        </div>
      )}
    </section>
  );
}
