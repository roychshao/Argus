// vitest: evidence paging search (Task 7 requirement 5) — pure over a fake
// page fetcher, no network.

import { describe, it, expect, vi } from "vitest";
import {
  findEventByFingerprint, isDeclaredRef, shortId, payloadPreview,
  PAYLOAD_PREVIEW_LIMIT, MAX_EVIDENCE_PAGES,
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

// Final review F1: the 2000-char payload preview boundary must not be able
// to render a credential cut mid-token in the MASKED view. Confirmed RED at
// BASE cc3e2ec (slice-then-mask leaked 24 raw body chars at the cap).
describe("payloadPreview redact-before-slice (F1)", () => {
  // uppercase+digits body alphabet -> never collides with the JSON scaffolding
  const BODY = "QZ7XK4VN9RB2TF5JCH8MD3PGW6YL0S1EAU4K"; // 36 chars, ghp_ + 36 = real PAT
  const BLOB = "x".repeat(1950); // positions the token so the cap cuts inside it

  it("masked excerpt at the cap shows at most the mask policy's last-4 chars", () => {
    const payload = { blob: BLOB, key: `ghp_${BODY}` };
    const full = JSON.stringify(payload, null, 2);
    const tokAt = full.indexOf("ghp_");
    // setup guard: the 2000-char cap must genuinely land INSIDE the token
    expect(tokAt + 4).toBeLessThan(PAYLOAD_PREVIEW_LIMIT);
    expect(tokAt + 40).toBeGreaterThan(PAYLOAD_PREVIEW_LIMIT);

    const p = payloadPreview(payload);
    expect(p.truncated).toBe(true);
    expect(p.masked).toBe(true);
    const bodySet = new Set(BODY);
    const leaked = [...p.maskedText].filter((c) => bodySet.has(c));
    expect(leaked.length).toBeLessThanOrEqual(4); // only the policy last-4, never the cut middle
    expect(p.maskedText).not.toContain(BODY.slice(0, 20));
    expect(p.maskedText).toContain("***");
    // the RAW excerpt (opt-in toggle only) stays raw — masking is display-layer
    expect(p.text).toContain(BODY.slice(0, 10));
  });

  it("small payloads: maskedText is the full masked text, nothing truncated", () => {
    const p = payloadPreview({ pw: "password", user: "admin", token: "ghp_" + BODY });
    expect(p.truncated).toBe(false);
    expect(p.masked).toBe(true);
    expect(p.maskedText).toContain("ghp_***" + BODY.slice(-4));
    expect(p.maskedText).not.toContain(BODY);
    expect(p.text).toContain(BODY); // raw serialization kept for the opt-in view
  });

  it("clean payloads pass through untouched (both renderings identical)", () => {
    const p = payloadPreview({ a: 1, b: "hello" });
    expect(p).toMatchObject({ truncated: false, masked: false });
    expect(p.text).toBe(p.maskedText);
  });
});
