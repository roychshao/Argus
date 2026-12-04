// vitest: evidence paging search (Task 7 requirement 5) — pure over a fake
// page fetcher, no network.

import { describe, it, expect, vi } from "vitest";
import {
  findEventByFingerprint, isDeclaredRef, shortId, payloadPreview,
  PAYLOAD_PREVIEW_LIMIT, MAX_EVIDENCE_PAGES,
  carriesSkeletonTier, findSkeletonTier, tierChip,
  TIER_CHIP_LABEL, TIER_CHIP_TITLE,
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

// v0.0.5 fix round F-T4-R1: the evidence panel's skeleton-tier chip must
// appear IFF some event of the run carries metadata.tier == "skeleton"
// (chip condition is the pure tierChip/carriesSkeletonTier map the panel
// renders — node-env vitest, no jsdom, same pattern as shellMode/HONESTY).
// Event shapes below are the REAL wire shape from collector/mapper._event:
// metadata {origin, tier, profile, hook} on every live-arm event; skeleton
// tool_call keeps name + args_excerpt (fingerprint channel) and drops text.
describe("skeleton tier marker + honesty chip (F-T4-R1)", () => {
  const liveMeta = (tier: string) => ({
    origin: "live", tier, profile: "default", hook: "post_tool_call",
  });
  // A canonical event exactly as GET /runs/{id}/events serves a live push.
  const liveEvt = (id: string, seq: number, meta: Record<string, unknown> | undefined): CanonicalEvent => ({
    event_id: id,
    occurred_at: "2026-12-02T04:00:00+00:00",
    source: { runtime: "hermes", native_id: "v005-skeleton-demo",
              native_type: "pre_tool_call", raw_ref: `raw://live/${id}` },
    trace: { run_id: "v005-skeleton-demo" },
    seq,
    kind: "tool_call",
    payload: { name: "skill_view", ok: true, ts: "2026-12-02T04:00:00+00:00",
               args_excerpt: "superpowers:systematic-debugging" },
    ...(meta ? { metadata: meta } : {}),
  });

  it("marker present on ANY event -> skeleton detected (positive direction)", () => {
    expect(carriesSkeletonTier([liveEvt("a", 0, liveMeta("skeleton"))])).toBe(true);
    // mix of full + skeleton events still proves the marker is present
    expect(carriesSkeletonTier([
      liveEvt("a", 0, liveMeta("full")),
      liveEvt("b", 1, liveMeta("skeleton")),
    ])).toBe(true);
  });

  it("no marker -> NOT skeleton (negative direction, all wire states)", () => {
    expect(carriesSkeletonTier([])).toBe(false);
    // live-arm full tier: key present with value "full" -> never matches
    expect(carriesSkeletonTier([liveEvt("a", 0, liveMeta("full"))])).toBe(false);
    // importer-era events: metadata without a tier key at all
    expect(carriesSkeletonTier([liveEvt("a", 0, { origin: "import", profile: "default" })])).toBe(false);
    expect(carriesSkeletonTier([liveEvt("a", 0, undefined)])).toBe(false);
  });

  it("findSkeletonTier short-circuits on the hit page and walks clean pages", async () => {
    const p1: EventPage = { items: [liveEvt("a", 0, liveMeta("full"))], next_after_seq: 0 };
    const p2: EventPage = { items: [liveEvt("b", 1, liveMeta("skeleton"))], next_after_seq: null };
    const hit = pageFetcher([p1, p2]);
    expect(await findSkeletonTier(hit)).toEqual({ skeleton: true, pagesScanned: 2 });
    const clean = pageFetcher([p1, { items: [liveEvt("c", 2, liveMeta("full"))], next_after_seq: null }]);
    expect(await findSkeletonTier(clean)).toEqual({ skeleton: false, pagesScanned: 2 });
    // a hit on page 1 must not fetch page 2
    let calls = 0;
    const first: EventPageFetcher = async () => { calls++; return p2; };
    expect(await findSkeletonTier(first)).toEqual({ skeleton: true, pagesScanned: 1 });
    expect(calls).toBe(1);
  });

  it("the chip map is iff: props exactly when skeleton, null otherwise", () => {
    expect(tierChip(true)).toEqual({ label: TIER_CHIP_LABEL, title: TIER_CHIP_TITLE });
    expect(tierChip(false)).toBeNull();
  });

  it("chip copy pinned (EN label + fixed honesty sentence, do not 'correct')", () => {
    expect(TIER_CHIP_LABEL).toBe("source tier: skeleton — text evidence not captured");
    expect(TIER_CHIP_TITLE).toBe(
      "This run was collected at skeleton tier: only structural fields and fingerprint markers are derived — message/result/goal text evidence not captured — a tier setting, not a gap; args-side fingerprints still hold — every event's metadata.tier is checkable.");
  });

  it("surfaced fetch errors propagate to the caller (view degrades to no-chip)", async () => {
    const f = vi.fn<EventPageFetcher>(async () => { throw new Error("offline"); });
    await expect(findSkeletonTier(f)).rejects.toThrow("offline");
  });
});
