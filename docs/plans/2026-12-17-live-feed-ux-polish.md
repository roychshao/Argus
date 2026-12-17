# v0.0.16 Live Feed + Raw Events Beautification + Empty-Card Suppression — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make raw events stream into the UI like a live feed (append, no full-page reset), give them kind-based visual hierarchy, and stop rendering token/cost empty placeholders when there's no data.

**Architecture:** Pure frontend (React+TS+Tailwind, vitest). F1 splits RunDetail's SSE-invalidation effect — events list uses existing `loadEvents(after)` append branch (no reset), run_detail continues refetching as before (R1a). F2 adds kind-family accent class + EventRow head hierarchy in theme.css. Hygiene makes StatsCards usage faces (metrics rows + KPI band cell) conditionally rendered. Feature 3 (token collector) deferred (gateway blocker).

**Tech Stack:** React 18 + TypeScript + Tailwind (`web/`); vitest + `react-dom/server` `renderToStaticMarkup` + `node:fs` source-pin.

**Spec:** `docs/superpowers/specs/2026-12-17-live-feed-ux-polish-design.md` (Roy approved; R1/R2 = (a)/(a)).

## Global Constraints

- Client agent only writes profile; observation facts all come from ingestion stream (iron law).
- Don't change frozen wire: KINDS closed (11 kinds); `StreamEvent` is `additionalProperties:false` (don't push payload); don't change openapi/contracts.
- Feature 3 deferred: don't patch hermes (gateway issue #4169, `post_llm_call` no usage) — token is given by upstream.
- Beautification only uses existing color tokens (`var()` only, no new colors) — `tokens.test.ts` census is a hard guard.
- Don't change raw events `<li>` structure, don't group, don't change fold/paged/search/filter behavior.
- Traditional Chinese, zero simplified; TDD (RED→GREEN); frequent commits; commit Author=Roy `<roych.shao@gmail.com>` + trailer `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`.
- Visual delivery: screenshot + vision self-check before sending to Roy (Never use Roy as QA).
- **Testing pattern (repo convention)**: pure logic → direct import test; component render → `renderToStaticMarkup` (**doesn't run useEffect**); source pin → `fs.readFileSync` + regex. **React effect cannot be unit tested → extract to pure helper + verify wiring with live-test harness.**

## Review Focus (spec suggests but no task tests, most likely failure modes)

1. **Offline gap**: SSE backoff reconnect opens new EventSource without `Last-Event-ID`, events missed during offline window won't self-heal under append-only → user sees stale feed. Expect: on status→"live" resync full refetch to fill gap. (Task 1 tests `needsResync`)
2. **Unbounded growth**: Long live sessions (agent runs emit thousands of events) append-only grows unbounded → memory/DOM bloat. Expect: cap at latest 500. (Task 1 tests `appendCappedEvents`)
3. **Census violation**: F2 kind-accent if it creates new colors or misuses restricted hues (accent=primary, warning=anomaly-only, muted-purple=RuntimeChip-only, running=dot-only single-use) → `tokens.test.ts` fails. Expect: only use existing tokens + census green. (Task 2 tests)
4. **touchLaw breakage**: F2 adds class to EventRow head, if it changes `rd-event-head min-h-[40px]` string → `touchLaw.test.ts:90` regex pin fails. Expect: adding class preserves the string substring. (Task 2 tests)
5. **Loading width-shift misjudgment**: stats loading `!tok` is true, KPI band Tokens cell hides then pops — R2a already accepted, but hygiene test cannot misjudge "hide during loading" as bug. Expect: absent (no data) → hide; with-data → render. (Task 3 tests)

---

## File Structure

- **Create** `web/src/eventsFeed.ts` — F1 pure helpers (`appendCappedEvents`, `needsResync`). RunDetail.tsx already 650+ lines (unwieldy), extract focused, unit-testable.
- **Create** `web/src/eventsFeed.test.ts` — F1 helpers TDD.
- **Modify** `web/src/views/RunDetail.tsx` — F1: `loadEvents`(~423-427) uses `appendCappedEvents`; invalidateSignal effect(~440-447) changes to append (no reset) + preserves `load()`; resync effect (liveStatus→"live"). F2: `EventRow`(~109-116) head applies accent class + hierarchy.
- **Modify** `web/src/live.ts` — F1: fix "gaps covered by invalidate pattern" invalid comment (no longer self-heals under append-only).
- **Modify** `web/src/theme.css` — F2: kind-family accent class (existing tokens).
- **Modify** `web/src/views/StatsCards.tsx` — Hygiene: `statsViewModel` metrics rows(~169-181) + `kpiBandModel` tokens cell(~320) conditional rendering.
- **Modify** `web/src/views/StatsCards.test.ts` — Hygiene: rewrite broken absent-face pins → not-rendered.
- **Guard (don't change, only run)** `web/src/tokens.test.ts` (census), `web/src/touchLaw.test.ts` (rd-event-head pin).

---

### Task 1: F1 — events live feed (append-only + cap + resync)

**Files:**
- Create: `web/src/eventsFeed.ts`
- Create: `web/src/eventsFeed.test.ts`
- Modify: `web/src/views/RunDetail.tsx` (`loadEvents` ~423-427, invalidateSignal effect ~440-447, add resync effect)
- Modify: `web/src/live.ts` (comments)

**Interfaces:**
- Produces: `appendCappedEvents(prev: CanonicalEvent[], incoming: CanonicalEvent[], cap: number): CanonicalEvent[]` (append `incoming` to `prev` tail, keep latest `cap` entries); `needsResync(prev: LiveStatus, next: LiveStatus): boolean` (`next === "live" && prev !== "live"`).
- Consumes: `CanonicalEvent` (`../api`), `LiveStatus` (`./live`), existing `loadEvents(after?: number)` (append branch `[...prev, ...page.items]` already exists).

- [ ] **Step 1: Write the failing test** `web/src/eventsFeed.test.ts`

```ts
import { describe, expect, it } from "vitest";
import { appendCappedEvents, needsResync } from "./eventsFeed";
import type { CanonicalEvent } from "../api";
const ev = (seq: number): CanonicalEvent => ({ seq } as CanonicalEvent);

describe("appendCappedEvents", () => {
  it("appends incoming after prev (does not reset)", () => {
    expect(appendCappedEvents([ev(1), ev(2)], [ev(3)], 500).map((e) => e.seq))
      .toEqual([1, 2, 3]);
  });
  it("caps at the latest N (drops oldest)", () => {
    const prev = Array.from({ length: 500 }, (_, i) => ev(i));
    const out = appendCappedEvents(prev, [ev(500), ev(501)], 500);
    expect(out).toHaveLength(500);
    expect(out[out.length - 1].seq).toBe(501);
    expect(out[0].seq).toBe(2); // oldest dropped
  });
});
describe("needsResync", () => {
  it("true only on transition into live", () => {
    expect(needsResync("connecting", "live")).toBe(true);
    expect(needsResync("live", "live")).toBe(false);
    expect(needsResync("live", "backoff")).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**
Run: `cd web && npx vitest run src/eventsFeed.test.ts`
Expected: FAIL — `appendCappedEvents`/`needsResync` don't exist (module not found / not a function).

- [ ] **Step 3: Implement `web/src/eventsFeed.ts`**

`appendCappedEvents`: `[...prev, ...incoming]` then `.slice(-cap)` (cap=500 passed by caller, aligns with existing page bound). `needsResync`: `next === "live" && prev !== "live"`. Both `export`, type-only import `CanonicalEvent`/`LiveStatus`.

- [ ] **Step 4: Run test to verify it passes**
Run: `cd web && npx vitest run src/eventsFeed.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Wire RunDetail (effect cannot be unit tested → verify with live-test)**

(a) `loadEvents`(~423-427) append branch uses `appendCappedEvents(prev, page.items, 500)` (replace bare `[...prev, ...page.items]`); initial/full branch (`after === undefined`) keeps `page.items` (replace).
(b) invalidateSignal effect(~440-447): remove `setEvents([])` + `setNextAfterSeq(null)` (no reset); change to `void load()` (preserve, R1a) + events go append — i.e. on tick call `loadEvents(<last seen seq>)` (use `nextAfterSeq` or `events.at(-1).seq`), **don't** clear.
(c) resync: add effect watching liveStatus (App.tsx holds `liveStatus` ~112-113; confirm consumption point — if RunDetail doesn't get liveStatus, then at App.tsx's `connectLive` onStatus, when `needsResync` is true bump a resync signal to pass to RunDetail, or directly pass liveStatus into RunDetail). When true, `void loadEvents()` (**no after** = full refetch) to fill offline gap.
(d) `live.ts`: fix "gaps covered by invalidate pattern" comment — append-only no longer self-heals, relies on (c) resync.

- [ ] **Step 6: Verify via live-test harness (manual, effect doesn't run in renderToStaticMarkup)**
Use existing live-test harness (`/workspace/artifacts/argus-livetest-20261217/`: backend 127.0.0.1:8230 + a real run). Verify: ① new event arrives → events list **appends** (no reset, scroll position doesn't jump); ② manually disconnect and reconnect (status→live) → full refetch fills offline gap; ③ feed >500 events → list caps at 500. Screenshot for evidence.

- [ ] **Step 7: Commit**

```bash
git add web/src/eventsFeed.ts web/src/eventsFeed.test.ts web/src/views/RunDetail.tsx web/src/live.ts
git commit --author="Roy <roych.shao@gmail.com>" \
  -m "feat(web): raw events live feed — append-only + cap 500 + resync-on-reconnect" \
  -m "Split invalidateSignal effect: events append via loadEvents(lastSeq) (no reset); run_detail keeps refetching (R1a). needsResync closes the offline gap. Feature 3 deferred." \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```

---

### Task 2: F2 — raw events beautification (kind-family accent + head/body hierarchy)

**Files:**
- Modify: `web/src/theme.css` (add kind-family accent class)
- Modify: `web/src/views/RunDetail.tsx` (`EventRow` ~109-116: head applies accent class + hierarchy)
- Test: `web/src/views/RunDetail.test.ts` (accent class applied + touchLaw preserved)
- Guard: `web/src/tokens.test.ts` (census, don't change only run)

**Interfaces:**
- Consumes: existing tokens (`--color-info` #45707a, `--color-ink-soft`, `--color-border`, `--color-*-soft` tints). **KINDS 11 kinds grouped into 5 families** (grouping is this task's decision):
  - `lifecycle` = run_started, run_status
  - `tool` = tool_call, tool_result
  - `worker` = worker_spawned, worker_status
  - `marker` = stage_marker, iteration_marker, profile_bound
  - `content` = message, artifact
- Produces: per-family accent class in theme.css (e.g. `.rd-ev-lifecycle` etc.) + EventRow head applies corresponding family class based on `ev.kind`.

- [ ] **Step 1: Write the failing test** (add to `RunDetail.test.ts`, use existing `renderToStaticMarkup` + `fs` pattern)

```ts
it("EventRow head carries a kind-family accent class (not a raw hue)", () => {
  // render EventRow for a lifecycle kind + a tool kind; assert the head
  // className contains the family accent class (e.g. "rd-ev-lifecycle").
});
it("keeps the touch target floor literal (touchLaw pin)", () => {
  expect(src).toMatch(/rd-event-head min-h-\[40px\]/); // existing pin, must still match after adding class
});
```
(accent class naming + which families use hue/non-hue determined in Step 3; test first pins "head has family class" + "min-h-[40px] string preserved".)

- [ ] **Step 2: Run test to verify it fails**
Run: `cd web && npx vitest run src/views/RunDetail.test.ts`
Expected: FAIL (head doesn't have family accent class yet).

- [ ] **Step 3: Implement theme.css + EventRow**

- theme.css: 5 family accent classes, **only use existing tokens**. **Census constraint**: distinct free hues scarce — `info`(#45707a) is the only obviously free hue (`accent`=primary/active/focus, `warning`=anomaly-only, `muted-purple`=RuntimeChip-only, `running`=dot-only, `error`=errors all restricted). **Proposed mapping** (finalize against `tokens.css`+`tokens.test.ts` within task, census is guard): `lifecycle`→info hue left-accent; `tool`/`worker`/`marker`/`content`→non-hue tonal (`ink-soft`/`border`/`*-soft` tint left-border or dot) for scannable hierarchy. Head vs body hierarchy separation (spacing/typography/contrast: head is scannable row, body is detail payload).
- EventRow head(~116): `className` adds family class (based on `ev.kind`) — **preserve `rd-event-head min-h-[40px]` string** (touchLaw pin), family class added after it.

- [ ] **Step 4: Run tests + census to verify they pass**
Run: `cd web && npx vitest run src/views/RunDetail.test.ts src/tokens.test.ts src/touchLaw.test.ts`
Expected: PASS (accent class test green; census green = no new colors; touchLaw pin green = string preserved).

- [ ] **Step 5: Vision self-check (12/13 visual delivery discipline)**
playwright + local chromium screenshot raw events section (a run with multiple kinds) → `vision_analyze` self-check (whether color/hierarchy looks better, layering clearer) → dispatch fixes if issues. **Never use Roy as QA** — check it yourself first before sending.

- [ ] **Step 6: Commit**

```bash
git add web/src/theme.css web/src/views/RunDetail.tsx web/src/views/RunDetail.test.ts
git commit --author="Roy <roych.shao@gmail.com>" \
  -m "feat(web): raw events visual hierarchy — kind-family accents + head/body layering" \
  -m "5 kind families (lifecycle/tool/worker/marker/content) accent-coded with existing tokens only (census-guarded); touch-target floor preserved." \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```

---

### Task 3: UI hygiene — usage faces without data not rendered (metrics rows + KPI band cell)

**Files:**
- Modify: `web/src/views/StatsCards.tsx` (`statsViewModel` metrics rows ~169-181, `kpiBandModel` tokens cell ~320)
- Test: `web/src/views/StatsCards.test.ts` (rewrite broken absent-face pins)

**Interfaces:**
- Consumes: `statsViewModel(data)` (pure, already exported), `kpiBandModel(data)` (pure, already exported), `tripValue("token"|"cost")` (returns absence reason when no value), `StatsResponse.tokens.n_runs_with_usage`.
- Produces: when no usage — metrics "Token"+"Cost" rows **not in** `metrics.rows`; KPI band `tokens` cell **not in** `cells`, other cells' `colClass` span redistribute (full width, no 2-col hole). Has usage (`n_runs_with_usage > 0`) → render as before.

- [ ] **Step 1: Rewrite the failing tests** (`StatsCards.test.ts` — change existing "absent face = TOKENS_ABSENT_LINE" pins to "not rendered")

```ts
// Existing line 86-100 "token/cost triplet absent-value face rides the backend
// reason verbatim" + line 102 "tokens card absent face" asserts empty placeholder —
// change to assert "not rendered":
it("metrics omits Token+Cost rows when usage absent", () => {
  const noUsage = { ...full, tokens: { ...full.tokens, n_runs_with_usage: 0 },
    missing: { ...full.missing,
      token: { value: null, n: 0, missing_n: 11, reason: TOKENS_ABSENT_LINE },
      cost:  { value: null, n: 0, missing_n: 11, reason: TOKENS_ABSENT_LINE } } };
  const rows = byKind(noUsage, "metrics")!.rows!.map((r) => r.label);
  expect(rows).not.toContain("Token");
  expect(rows).not.toContain("Cost");
});
it("KPI band omits the Tokens cell + stays full-width when usage absent", () => {
  const cells = kpiBandModel(noUsage).cells.map((c) => c.id);
  expect(cells).not.toContain("tokens");
  // other cells' colClass sum must fill 12 cols (redistribute, no hole)
});
it("renders Token/Cost rows + tokens cell when usage present", () => {
  // full (n_runs_with_usage=8) → rows contain Token/Cost, band cells contain tokens (existing logic unchanged)
});
```

- [ ] **Step 2: Run test to verify it fails**
Run: `cd web && npx vitest run src/views/StatsCards.test.ts`
Expected: FAIL (current still renders empty placeholder row/cell, new test expects not rendered).

- [ ] **Step 3: Implement StatsCards conditional render**

- `statsViewModel` metrics rows(~169-181): "Token" row (`tripValue("token")`) + "Cost" row (`tripValue("cost")`) — when value is absence reason (no value) → **don't push into rows** (hide both, consistency; has value→show).
- `kpiBandModel`(~320): `tokens` cell — when usage has no data (`!tok` or `n_runs_with_usage === 0`) → **don't put into cells**; other 4 cells' `colClass` span **redistribute** to fill 12 cols (e.g. total 4→maintain, others 2/2/2 recalculate to full width; specific span finalized within task, band maintains full width no hole). Has data → tokens cell as before (existing logic unchanged).
- **Note**: `!tok` is also true during loading (`data=null`) — R2a already accepted brief width-shift during loading; test only pins "hide only when no data, render with-data", don't treat loading behavior as bug.

- [ ] **Step 4: Run tests to verify they pass**
Run: `cd web && npx vitest run src/views/StatsCards.test.ts`
Expected: PASS (new hygiene tests green; with-data existing tests still green). Then run full suite `npx vitest run` to confirm no regression (`tokens.test.ts` census, other view tests).

- [ ] **Step 5: Commit**

```bash
git add web/src/views/StatsCards.tsx web/src/views/StatsCards.test.ts
git commit --author="Roy <roych.shao@gmail.com>" \
  -m "feat(web): hide empty usage surfaces — metrics Token/Cost rows + KPI band Tokens cell" \
  -m "No data → cells/rows not rendered (R2a: band spans redistribute, full-width, no hole). Rewrites the absent-face pins that asserted placeholders." \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```

---

## Self-Review (after writing plan, self-check, not subagent)

1. **Spec coverage**: F1 (live feed append + cap + resync) → Task 1 ✓; F2 (beautification kind-family + hierarchy) → Task 2 ✓; UI hygiene (metrics rows + band cell hide) → Task 3 ✓; F3 deferred (don't patch hermes) → Global Constraints documented, no task ✓; R1a (other refetch + events append) → Task 1 Step 5(b) ✓; R2a (hide cell + redistribute) → Task 3 Step 3 ✓. No gap.
2. **Step scan**: Each step has one action + checkable result (test steps have name+assertion as code; code steps have signature+file+spec value; verify steps have command+expected). No "TBD/handle edge cases" empty steps. F2's per-family token mapping marked "finalize against census within task" (census is guard, don't guess here) — this is an honest open (not a gap).
3. **Type consistency**: `appendCappedEvents(prev, incoming, cap)` / `needsResync(prev, next)` defined in Task 1 + used consistently in Task 1 Step 5; `byKind`/`statsViewModel`/`kpiBandModel` follow StatsCards.test.ts existing signature; `CanonicalEvent`/`LiveStatus` type-only import consistent.
4. **Review Focus**: 5 failure modes each pinned to owning task — offline gap→T1(`needsResync`), unbounded→T1(`appendCappedEvents` cap), census→T2(`tokens.test.ts`), touchLaw→T2(regex pin), loading width-shift→T3(test only pins hide when no data). ✓
