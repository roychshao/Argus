// Evidence drill-down helpers (Task 7). Pure over an injected page fetcher so
// the paging search is unit-testable without a network (vitest).
//
// A fingerprint evidence record's `ref` is the canonical event_id that
// carried the methodology marker. Events are paged by seq via
// GET /runs/{id}/events (limit<=500, after_seq cursor), so an old ref can sit
// beyond page 1: we walk pages up to a sane cap and report honestly when the
// cap truncates the hunt ("...more pages") instead of pretending absence.

import type { CanonicalEvent, EventPage } from "./api";
import { redactString } from "./redact";

export const MAX_EVIDENCE_PAGES = 10;
export const EVIDENCE_PAGE_LIMIT = 500; // backend max page size

export type EventPageFetcher = (
  afterSeq: number | undefined,
  limit: number,
) => Promise<EventPage>;

export interface FingerprintSearch {
  event: CanonicalEvent | null;
  pagesScanned: number;
  truncated: boolean; // cap hit while next_after_seq was still non-null
}

export async function findEventByFingerprint(
  fetchPage: EventPageFetcher,
  eventId: string,
  maxPages: number = MAX_EVIDENCE_PAGES,
): Promise<FingerprintSearch> {
  let afterSeq: number | undefined = undefined;
  let pages = 0;
  for (let i = 0; i < maxPages; i++) {
    const page = await fetchPage(afterSeq, EVIDENCE_PAGE_LIMIT);
    pages++;
    const hit = page.items.find((e) => e.event_id === eventId);
    if (hit) return { event: hit, pagesScanned: pages, truncated: false };
    if (page.next_after_seq === null || page.next_after_seq === undefined) {
      return { event: null, pagesScanned: pages, truncated: false };
    }
    afterSeq = page.next_after_seq;
    const more = i === maxPages - 1;
    if (more) return { event: null, pagesScanned: pages, truncated: true };
  }
  return { event: null, pagesScanned: pages, truncated: true };
}

// Declared-channel evidence renders as static provenance, never a lookup.
export const isDeclaredRef = (ev: { type: string; ref: string; value?: string }): boolean =>
  ev.type === "declared" || ev.ref.startsWith("config://");

export const shortId = (id: string, head = 8, tail = 4): string =>
  id.length <= head + tail + 1 ? id : `${id.slice(0, head)}…${id.slice(-tail)}`;

// Raw-payload display cap (blade-4 zone 4: NO silent truncation). The view
// shows text and MUST surface `truncated` so the reader always knows whether
// they are looking at a JSON excerpt or the complete payload (same honesty
// contract as the capped-pages search above).
//
// F1 (final review): maskedText applies redact-BEFORE-slice — redactString
// runs over the FULL serialization, then the cap cuts it. The old
// slice-then-mask order let the cap land inside a credential, leaving a
// truncated token remnant the whole-token regexes can never match.
// `text` stays the RAW excerpt for the opt-in 「顯示未遮罩原文」toggle
// (raw-by-user-request, never the default view); `truncated` is measured on
// the ORIGINAL length, so the banner is honest even though masking usually
// SHORTENS the text (maskSecret collapses middles to '***').
export const PAYLOAD_PREVIEW_LIMIT = 2000;

export interface PayloadPreview {
  text: string;
  truncated: boolean;
  maskedText: string;
  masked: boolean;
}

// ---------------------------------------------------------------- tier probe
// v0.0.5 fix round (review F-T4-R1): skeleton-tier honesty must be VISIBLE on
// the evidence panel, not only machine-readable. Wire facts (collector/mapper
// .py `_event()`): the live arm stamps `metadata.tier` on EVERY event it
// pushes ("full" or "skeleton"); the importer arm's events carry no `tier`
// key at all. So `tier === "skeleton"` anywhere in the run's events proves
// the run was collected in skeleton mode, and its ABSENCE means full — the
// rule the RunDetail chip follows: no chip == full tier, stated in the view.
export const TIER_METADATA_KEY = "tier";
export const SKELETON_TIER = "skeleton";

export const carriesSkeletonTier = (
  items: Pick<CanonicalEvent, "metadata">[],
): boolean =>
  items.some((e) => e.metadata?.[TIER_METADATA_KEY] === SKELETON_TIER);

export interface TierScan {
  skeleton: boolean;
  pagesScanned: number;
}

// Walk the run's event pages until a skeleton marker appears (short circuit)
// or the stream ends — same paged /events contract as the fingerprint hunt
// above. Page 1 is already decisive in practice (the marker rides every
// event of a uniform-tier deployment, runbook §4 single-knob guarantee), but
// the walk keeps the claim literally true for any pasted-in event mix.
export async function findSkeletonTier(
  fetchPage: EventPageFetcher,
  maxPages: number = MAX_EVIDENCE_PAGES,
): Promise<TierScan> {
  let afterSeq: number | undefined = undefined;
  let pages = 0;
  for (let i = 0; i < maxPages; i++) {
    const page = await fetchPage(afterSeq, EVIDENCE_PAGE_LIMIT);
    pages++;
    if (carriesSkeletonTier(page.items)) return { skeleton: true, pagesScanned: pages };
    if (page.next_after_seq === null || page.next_after_seq === undefined) {
      return { skeleton: false, pagesScanned: pages };
    }
    afterSeq = page.next_after_seq;
  }
  return { skeleton: false, pagesScanned: pages };
}

// The chip's visibility condition is a pure map so the iff gets vitest
// coverage (this repo's vitest is node-env — no jsdom): the panel renders
// exactly what tierChip returns, null -> no DOM at all. Copy conventions per
// docs/design-system.md (C-T4.1 chip recipe; warning hue rides the dot only).
export const TIER_CHIP_LABEL = "source tier: skeleton — text evidence not captured";
export const TIER_CHIP_TITLE =
  "This run was collected at skeleton tier: only structural fields and fingerprint markers are derived — message/result/goal text evidence not captured — a tier setting, not a gap; args-side fingerprints still hold — every event's metadata.tier is checkable.";

export const tierChip = (skeleton: boolean): { label: string; title: string } | null =>
  skeleton ? { label: TIER_CHIP_LABEL, title: TIER_CHIP_TITLE } : null;

export function payloadPreview(
  payload: unknown,
  limit: number = PAYLOAD_PREVIEW_LIMIT,
): PayloadPreview {
  const full = JSON.stringify(payload, null, 2) ?? String(payload);
  const red = redactString(full);
  const truncated = full.length > limit;
  return {
    text: truncated ? full.slice(0, limit) : full,
    truncated,
    maskedText: truncated ? red.text.slice(0, limit) : red.text,
    masked: red.masked,
  };
}
