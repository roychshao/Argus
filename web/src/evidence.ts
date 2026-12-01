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
