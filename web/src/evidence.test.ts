// vitest: evidence paging search (Task 7 requirement 5) — pure over a fake
// page fetcher, no network.

import { describe, it, expect, vi } from "vitest";
import {
  findEventByFingerprint, isDeclaredRef, shortId, MAX_EVIDENCE_PAGES,
  type EventPageFetcher,
} from "./evidence";
import type { CanonicalEvent, EventPage } from "./api";

const evt = (id: string, seq: number): CanonicalEvent => ({
  event_id: id,
  occurred_at: "2026-01-01T00:00:00+00:00",
  source: { runtime: "hermes", native_id: id, native_type: "message", raw_ref: `raw://d/${id}` },
  trace: { run_id: "r", stage_id: null, worker_id: null, parent_worker_id: null },
  seq,
  kind: "hermes.message",
  payload: {},
});

// Serves canned EventPages in order (like run_events_page's seq walk).
function pageFetcher(pagesList: EventPage[]): EventPageFetcher {
  let calls = 0;
  return async (afterSeq) => {
    const page = pagesList[calls];
    if (!page) throw new Error(`fake fetcher: page ${calls} past the end (after_seq=${afterSeq})`);
    calls++;
    return page;
  };
}

describe("findEventByFingerprint (paged evidence drill-down)", () => {
  const p1: EventPage = { items: [evt("a", 0), evt("b", 1)], next_after_seq: 1 };
  const p2: EventPage = { items: [evt("c", 2), evt("d", 3)], next_after_seq: null };

  it("finds on page 1 without extra fetches", async () => {
    const r = await findEventByFingerprint(pageFetcher([p1, p2]), "b");
    expect(r.event?.event_id).toBe("b");
    expect(r.pagesScanned).toBe(1);
    expect(r.truncated).toBe(false);
  });

  it("walks the after_seq cursor to a ref on a later page", async () => {
    const r = await findEventByFingerprint(pageFetcher([p1, p2]), "d");
    expect(r.event?.event_id).toBe("d");
    expect(r.pagesScanned).toBe(2);
    expect(r.truncated).toBe(false);
  });

  it("reports honest absence at stream end", async () => {
    const r = await findEventByFingerprint(pageFetcher([p1, p2]), "zzz");
    expect(r.event).toBeNull();
    expect(r.truncated).toBe(false);
    expect(r.pagesScanned).toBe(2);
  });

  it("caps at maxPages and flags truncated (...more pages)", async () => {
    const fetcher = vi.fn<EventPageFetcher>(async (afterSeq, limit) => {
      const start = (afterSeq ?? -1) + 1;
      return {
        items: Array.from({ length: limit }, (_, i) => evt(`e${start + i}`, start + i)),
        next_after_seq: start + limit - 1,
      };
    });
    const r = await findEventByFingerprint(fetcher, "nope", MAX_EVIDENCE_PAGES);
    expect(r.event).toBeNull();
    expect(r.truncated).toBe(true);
    expect(r.pagesScanned).toBe(MAX_EVIDENCE_PAGES);
    expect(fetcher).toHaveBeenCalledTimes(MAX_EVIDENCE_PAGES);
  });

  it("surfaces fetch errors to the caller (no swallow)", async () => {
    const f = vi.fn<EventPageFetcher>(async () => { throw new Error("offline"); });
    await expect(findEventByFingerprint(f, "x")).rejects.toThrow("offline");
  });
});

describe("evidence ref classification", () => {
  it("declared channel refs never trigger a lookup", () => {
    expect(isDeclaredRef({ type: "declared", ref: "config://declared", value: "x" })).toBe(true);
    expect(isDeclaredRef({ type: "fingerprint", ref: "config://runtime", value: "x" })).toBe(true);
    expect(isDeclaredRef({ type: "fingerprint", ref: "01a22dba-5e07", value: "superpowers:x" })).toBe(false);
  });

  it("shortId keeps head+tail", () => {
    expect(shortId("01a22dba-5e07-7002-b884-2778425a69c7")).toBe("01a22dba…69c7");
    expect(shortId("short")).toBe("short");
  });
});
