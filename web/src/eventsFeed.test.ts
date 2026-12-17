// eventsFeed.test.ts — F1 live feed: the pure events-list helpers.
// appendCappedEvents: append incoming after prev (no reset), cap at latest N.
// needsResync: true only on transition INTO "live" (closes the offline gap,
// since append-only does not self-heal a missed window the way the old
// global-refetch did — see live.ts note).
import { describe, expect, it } from "vitest";
import { appendCappedEvents, needsResync } from "./eventsFeed";
import type { CanonicalEvent } from "./api";

const ev = (seq: number): CanonicalEvent => ({ seq } as CanonicalEvent);

describe("appendCappedEvents", () => {
  it("appends incoming after prev (does not reset)", () => {
    expect(appendCappedEvents([ev(1), ev(2)], [ev(3)], 500).map((e) => e.seq))
      .toEqual([1, 2, 3]);
  });

  it("caps at the latest N (drops oldest)", () => {
    const prev = Array.from({ length: 500 }, (_, i) => ev(i)); // seq 0..499
    const out = appendCappedEvents(prev, [ev(500), ev(501)], 500);
    expect(out).toHaveLength(500);
    expect(out[out.length - 1].seq).toBe(501);
    expect(out[0].seq).toBe(2); // seq 0,1 dropped — oldest goes first
  });
});

describe("needsResync", () => {
  it("true only on transition into live", () => {
    // LiveStatus = "connecting" | "live" | "offline" (live.ts) — a manual
    // reconnect goes live->offline->live (or connecting->live), never
    // through a "backoff" status.
    expect(needsResync("connecting", "live")).toBe(true);
    expect(needsResync("offline", "live")).toBe(true);
    expect(needsResync("live", "live")).toBe(false);
    expect(needsResync("live", "offline")).toBe(false);
    expect(needsResync("connecting", "offline")).toBe(false);
  });
});