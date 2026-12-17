// eventsFeed.ts — F1 live feed: the pure events-list helpers (no React, no
// DOM). Extracted from RunDetail so the append/cap + resync logic is
// unit-testable: RunDetail's effects do not run under renderToStaticMarkup,
// so the testable core lives here and the component wires it (see plan T1).
import type { CanonicalEvent } from "./api";
import type { LiveStatus } from "./live";

/** Append `incoming` after `prev` (never reset), keeping only the latest
 *  `cap` events. Bounds a long live session — an agent run can emit
 *  thousands of events, and the old reset-and-refetch capped implicitly. */
export function appendCappedEvents(
  prev: CanonicalEvent[],
  incoming: CanonicalEvent[],
  cap: number,
): CanonicalEvent[] {
  return [...prev, ...incoming].slice(-cap);
}

/** True only on a transition INTO "live". After a fatal close the fresh
 *  EventSource carries no Last-Event-ID, so events missed during the offline
 *  window never streamed; append-only cannot self-heal them the way the old
 *  global-refetch did — so the caller bumps the invalidate tick (RunDetail then
 *  refetches the run faces + appends the missed events after the cursor). */
export function needsResync(prev: LiveStatus, next: LiveStatus): boolean {
  return next === "live" && prev !== "live";
}