# v0.0.16 Live Feed ＋ Raw Events 美化 ＋ 空卡不渲染 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 raw events 像 live feed 一样 stream 进 UI（append、不整页 reset）、给它们按 kind 的视觉层次、并在没数据时不再渲染 token/cost 空佔位。

**Architecture:** 纯前端（React+TS+Tailwind，vitest）。F1 拆 RunDetail 的 SSE-invalidation effect——events list 改用既有 `loadEvents(after)` 的 append 分支（不 reset），run_detail 其余照旧 refetch（R1a）。F2 在 theme.css 加 kind-family accent class + EventRow head 阶层。Hygiene 让 StatsCards 的 usage 面（metrics rows + KPI band cell）条件渲染。Feature 3（token collector）deferred（gateway blocker）。

**Tech Stack:** React 18 + TypeScript + Tailwind（`web/`）；vitest + `react-dom/server` 的 `renderToStaticMarkup` + `node:fs` source-pin。

**Spec:** `docs/superpowers/specs/2026-12-17-live-feed-ux-polish-design.md`（Roy approved；R1/R2 = (a)/(a)）。

## Global Constraints

- Client agent 只写 profile；观测事实全来自 ingestion stream（iron law）。
- 不动 frozen wire：KINDS 闭合（11 种）；`StreamEvent` 是 `additionalProperties:false`（不 push payload）；不改 openapi/contracts。
- Feature 3 deferred：不 patch hermes（gateway issue #4169，`post_llm_call` 无 usage）——token 是 upstream 给的。
- 美化只用既有 color token（`var()` only、不新创色）——`tokens.test.ts` census 是硬 guard。
- 不动 raw events `<li>` 结构、不分群、不动折叠/paged/search/filter 行为。
- 繁中、零简体；TDD（RED→GREEN）；frequent commits；commit Author=Roy `<roych.shao@gmail.com>` + trailer `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`。
- 视觉交付：截图 + vision 自验才送 Roy（Never use Roy as QA）。
- **测试 pattern（repo 惯例）**：pure logic → 直接 import 测；component render → `renderToStaticMarkup`（**不跑 useEffect**）；source pin → `fs.readFileSync` + regex。**React effect 不可单元测 → 抽成 pure helper 测 + wiring 用 live-test harness 验证。**

## Review Focus（spec 暗示但没 task 测到、最可能咬人的 failure mode）

1. **Offline gap**：SSE backoff 重连开新 EventSource 无 `Last-Event-ID`，offline window 漏的 event 在 append-only 下不会自愈 → 用户看 stale feed。Expect：status→"live" 时 resync 全量 refetch 补 gap。（Task 1 测 `needsResync`）
2. **Unbounded growth**：长 live session（agent run 发几千 event）append-only 无界增长 → 内存/DOM 膨胀。Expect：cap 在 latest 500。（Task 1 测 `appendCappedEvents`）
3. **Census 违反**：F2 kind-accent 若新创色或误用 restricted hue（accent=primary、warning=anomaly-only、muted-purple=RuntimeChip-only、running=dot-only 的 single-use）→ `tokens.test.ts` 失败。Expect：只用既有 token + census 绿。（Task 2 测）
4. **touchLaw 破坏**：F2 给 EventRow head 加 class 若动了 `rd-event-head min-h-[40px]` 字串 → `touchLaw.test.ts:90` regex pin 失败。Expect：加 class 保留该字串子串。（Task 2 测）
5. **Loading width-shift 误判**：stats loading 时 `!tok` 为真，KPI band Tokens cell 先藏后 pop——R2a 已 accept，但 hygiene test 不能把「loading 时藏」误改成 bug。Expect：absent（无 data）才藏；with-data 渲染。（Task 3 测）

---

## File Structure

- **Create** `web/src/eventsFeed.ts` — F1 pure helpers（`appendCappedEvents`、`needsResync`）。RunDetail.tsx 已 650+ 行（unwieldy），抽出 focused、可单元测。
- **Create** `web/src/eventsFeed.test.ts` — F1 helpers 的 TDD。
- **Modify** `web/src/views/RunDetail.tsx` — F1：`loadEvents`(~423-427) 用 `appendCappedEvents`；invalidateSignal effect(~440-447) 改 append（不 reset）+ 保留 `load()`；resync effect（liveStatus→"live"）。F2：`EventRow`(~109-116) head 套 accent class + 阶层。
- **Modify** `web/src/live.ts` — F1：修「gaps covered by invalidate pattern」失效注释（append-only 下不再自愈）。
- **Modify** `web/src/theme.css` — F2：kind-family accent class（既有 token）。
- **Modify** `web/src/views/StatsCards.tsx` — Hygiene：`statsViewModel` metrics rows(~169-181) + `kpiBandModel` tokens cell(~320) 条件渲染。
- **Modify** `web/src/views/StatsCards.test.ts` — Hygiene：rewrite 破掉的 absent-face pins → not-rendered。
- **Guard（不改、只跑）** `web/src/tokens.test.ts`（census）、`web/src/touchLaw.test.ts`（rd-event-head pin）。

---

### Task 1: F1 — events live feed（append-only + cap + resync）

**Files:**
- Create: `web/src/eventsFeed.ts`
- Create: `web/src/eventsFeed.test.ts`
- Modify: `web/src/views/RunDetail.tsx`（`loadEvents` ~423-427、invalidateSignal effect ~440-447、加 resync effect）
- Modify: `web/src/live.ts`（注释）

**Interfaces:**
- Produces: `appendCappedEvents(prev: CanonicalEvent[], incoming: CanonicalEvent[], cap: number): CanonicalEvent[]`（append `incoming` 到 `prev` 尾、保留最新 `cap` 笔）；`needsResync(prev: LiveStatus, next: LiveStatus): boolean`（`next === "live" && prev !== "live"`）。
- Consumes: `CanonicalEvent`（`../api`）、`LiveStatus`（`./live`）、既有 `loadEvents(after?: number)`（append 分支 `[...prev, ...page.items]` 已存在）。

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
Expected: FAIL — `appendCappedEvents`/`needsResync` 不存在（module not found / not a function）。

- [ ] **Step 3: Implement `web/src/eventsFeed.ts`**

`appendCappedEvents`：`[...prev, ...incoming]` 再 `.slice(-cap)`（cap=500 由 caller 传，对齐现有 page bound）。`needsResync`：`next === "live" && prev !== "live"`。两个都 `export`，type-only import `CanonicalEvent`/`LiveStatus`。

- [ ] **Step 4: Run test to verify it passes**
Run: `cd web && npx vitest run src/eventsFeed.test.ts`
Expected: PASS（4 tests）。

- [ ] **Step 5: Wire RunDetail（effect 不可单元测 → 这步用 live-test 验证）**

(a) `loadEvents`(~423-427) 的 append 分支改用 `appendCappedEvents(prev, page.items, 500)`（替换裸 `[...prev, ...page.items]`）；initial/full 分支（`after === undefined`）保持 `page.items`（replace）。
(b) invalidateSignal effect(~440-447)：拿掉 `setEvents([])` + `setNextAfterSeq(null)`（不再 reset）；改成 `void load()`（保留，R1a）+ events 走 append——即 tick 时 call `loadEvents(<最后已见 seq>)`（用 `nextAfterSeq` 或 `events.at(-1).seq`），**不**清空。
(c) resync：加一个 effect watch liveStatus（App.tsx 持有 `liveStatus` ~112-113；确认 consumption point——若 RunDetail 没拿到 liveStatus，则在 App.tsx 的 `connectLive` onStatus 处、`needsResync` true 时 bump 一个 resync signal 传给 RunDetail，或直接传 liveStatus 进 RunDetail）。true 时 `void loadEvents()`（**无 after**＝全量 refetch）补 offline gap。
(d) `live.ts`：修「gaps covered by invalidate pattern」注释——append-only 下不再自愈、靠 (c) 的 resync。

- [ ] **Step 6: Verify via live-test harness（manual，effect 不跑在 renderToStaticMarkup）**
用既有 live-test harness（`/workspace/artifacts/argus-livetest-20261217/` 那套：backend 127.0.0.1:8230 + 一个真 run）。验：① 新 event 进来 → events list **append**（不 reset、scroll 位置不跳）；② 手动断网重连（status→live）→ 全量 refetch 补齐 offline gap；③ 灌 >500 event → list cap 在 500。截图存证。

- [ ] **Step 7: Commit**

```bash
git add web/src/eventsFeed.ts web/src/eventsFeed.test.ts web/src/views/RunDetail.tsx web/src/live.ts
git commit --author="Roy <roych.shao@gmail.com>" \
  -m "feat(web): raw events live feed — append-only + cap 500 + resync-on-reconnect" \
  -m "Split invalidateSignal effect: events append via loadEvents(lastSeq) (no reset); run_detail keeps refetching (R1a). needsResync closes the offline gap. Feature 3 deferred." \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```

---

### Task 2: F2 — raw events 美化（kind-family accent + head/body 阶层）

**Files:**
- Modify: `web/src/theme.css`（新增 kind-family accent class）
- Modify: `web/src/views/RunDetail.tsx`（`EventRow` ~109-116：head 套 accent class + 阶层）
- Test: `web/src/views/RunDetail.test.ts`（accent class applied + touchLaw 保留）
- Guard: `web/src/tokens.test.ts`（census，不改只跑）

**Interfaces:**
- Consumes: 既有 token（`--color-info` #45707a、`--color-ink-soft`、`--color-border`、`--color-*-soft` tints）。**KINDS 11 种分 5 family**（grouping 是 this task 的 decision）：
  - `lifecycle` = run_started, run_status
  - `tool` = tool_call, tool_result
  - `worker` = worker_spawned, worker_status
  - `marker` = stage_marker, iteration_marker, profile_bound
  - `content` = message, artifact
- Produces: theme.css 里 per-family accent class（如 `.rd-ev-lifecycle` 等）+ EventRow head 依 `ev.kind` 套对应 family class。

- [ ] **Step 1: Write the failing test**（加进 `RunDetail.test.ts`，用既有 `renderToStaticMarkup` + `fs` pattern）

```ts
it("EventRow head carries a kind-family accent class (not a raw hue)", () => {
  // render EventRow for a lifecycle kind + a tool kind; assert the head
  // className contains the family accent class (e.g. "rd-ev-lifecycle").
});
it("keeps the touch target floor literal (touchLaw pin)", () => {
  expect(src).toMatch(/rd-event-head min-h-\[40px\]/); // 既有 pin，加 class 后仍须匹配
});
```
（accent class 命名 + 哪些 family 用 hue/非 hue 在 Step 3 定；test 先 pin「head 有 family class」+「min-h-[40px] 字串保留」。）

- [ ] **Step 2: Run test to verify it fails**
Run: `cd web && npx vitest run src/views/RunDetail.test.ts`
Expected: FAIL（head 还没有 family accent class）。

- [ ] **Step 3: Implement theme.css + EventRow**

- theme.css：5 个 family accent class，**只用既有 token**。**census 约束**：distinct free hue 稀缺——`info`(#45707a) 是唯一明显 free 的 hue（`accent`=primary/active/focus、`warning`=anomaly-only、`muted-purple`=RuntimeChip-only、`running`=dot-only、`error`=errors 都 restricted）。**提议映射**（在 task 内对 `tokens.css`+`tokens.test.ts` 最终敲定、census 是 guard）：`lifecycle`→info hue left-accent；`tool`/`worker`/`marker`/`content`→非 hue tonal（`ink-soft`/`border`/`*-soft` tint 的 left-border 或 dot）做可扫读的层次。Head vs body 阶层拉开（spacing/typography/contrast：head 是 scannable row、body 是 detail payload）。
- EventRow head(~116)：`className` 加 family class（依 `ev.kind`）——**保留 `rd-event-head min-h-[40px]` 字串**（touchLaw pin），family class 加在其后。

- [ ] **Step 4: Run tests + census to verify they pass**
Run: `cd web && npx vitest run src/views/RunDetail.test.ts src/tokens.test.ts src/touchLaw.test.ts`
Expected: PASS（accent class test 绿；census 绿＝没新创色；touchLaw pin 绿＝字串保留）。

- [ ] **Step 5: Vision 自验（12/13 视觉交付纪律）**
playwright + 本地 chromium 截 raw events section 图（一个含多 kind 的 run）→ `vision_analyze` 自验（配色/层次是否更好看、分层更清楚）→ 有问题派工修。**Never use Roy as QA**——自己先看过才送。

- [ ] **Step 6: Commit**

```bash
git add web/src/theme.css web/src/views/RunDetail.tsx web/src/views/RunDetail.test.ts
git commit --author="Roy <roych.shao@gmail.com>" \
  -m "feat(web): raw events visual hierarchy — kind-family accents + head/body layering" \
  -m "5 kind families (lifecycle/tool/worker/marker/content) accent-coded with existing tokens only (census-guarded); touch-target floor preserved." \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```

---

### Task 3: UI hygiene — 没数据的 usage 面不渲染（metrics rows + KPI band cell）

**Files:**
- Modify: `web/src/views/StatsCards.tsx`（`statsViewModel` metrics rows ~169-181、`kpiBandModel` tokens cell ~320）
- Test: `web/src/views/StatsCards.test.ts`（rewrite 破掉的 absent-face pins）

**Interfaces:**
- Consumes: `statsViewModel(data)`（pure，已 export）、`kpiBandModel(data)`（pure，已 export）、`tripValue("token"|"cost")`（回 absence reason when 无值）、`StatsResponse.tokens.n_runs_with_usage`。
- Produces: 无 usage 时——metrics 的「Token」+「Cost」row **不在** `metrics.rows`；KPI band 的 `tokens` cell **不在** `cells`、其余 cell 的 `colClass` span redistribute（满宽、无 2-col 洞）。有 usage（`n_runs_with_usage > 0`）→ 照旧渲染。

- [ ] **Step 1: Rewrite the failing tests**（`StatsCards.test.ts`——把现有「absent face = TOKENS_ABSENT_LINE」pins 改成「not rendered」）

```ts
// 现有 line 86-100「token/cost triplet absent-value face rides the backend
// reason verbatim」+ line 102「tokens card absent face」断言的是空佔位——
// 改成断言「不渲染」：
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
  // 其余 cell 的 colClass 加总须填满 12 col（redistribute、无洞）
});
it("renders Token/Cost rows + tokens cell when usage present", () => {
  // full（n_runs_with_usage=8）→ rows 含 Token/Cost、band cells 含 tokens（现有逻辑不动）
});
```

- [ ] **Step 2: Run test to verify it fails**
Run: `cd web && npx vitest run src/views/StatsCards.test.ts`
Expected: FAIL（现况仍渲染空佔位 row/cell，新 test 期望不渲染）。

- [ ] **Step 3: Implement StatsCards conditional render**

- `statsViewModel` metrics rows(~169-181)：「Token」row（`tripValue("token")`）+「Cost」row（`tripValue("cost")`）——当 value 是 absence reason（无值）→ **不 push 进 rows**（两条都藏，一致性；有值→显示）。
- `kpiBandModel`(~320)：`tokens` cell——当 usage 无 data（`!tok` 或 `n_runs_with_usage === 0`）→ **不放进 cells**；其余 4 cell 的 `colClass` span **redistribute** 填满 12 col（如 total 4→维持、其余 2/2/2 重算到满宽；具体 span 在 task 内敲定、band 维持满宽无洞）。有 data → tokens cell 照旧（现有逻辑不动）。
- **注意**：`!tok` 在 loading（`data=null`）也为真——R2a 已 accept loading 时 brief width-shift；test 只 pin「无 data 才藏、with-data 渲染」，不要把 loading 行为当 bug。

- [ ] **Step 4: Run tests to verify they pass**
Run: `cd web && npx vitest run src/views/StatsCards.test.ts`
Expected: PASS（新 hygiene tests 绿；with-data 的现有 tests 仍绿）。然后跑全套 `npx vitest run` 确认没回归（`tokens.test.ts` census、其他 view test）。

- [ ] **Step 5: Commit**

```bash
git add web/src/views/StatsCards.tsx web/src/views/StatsCards.test.ts
git commit --author="Roy <roych.shao@gmail.com>" \
  -m "feat(web): hide empty usage surfaces — metrics Token/Cost rows + KPI band Tokens cell" \
  -m "No data → cells/rows not rendered (R2a: band spans redistribute, full-width, no hole). Rewrites the absent-face pins that asserted placeholders." \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```

---

## Self-Review（写完 plan 后 self-check，非 subagent）

1. **Spec coverage**：F1（live feed append + cap + resync）→ Task 1 ✓；F2（美化 kind-family + 阶层）→ Task 2 ✓；UI hygiene（metrics rows + band cell 隐藏）→ Task 3 ✓；F3 deferred（不 patch hermes）→ Global Constraints 载明、无 task ✓；R1a（其余 refetch + events append）→ Task 1 Step 5(b) ✓；R2a（藏 cell + redistribute）→ Task 3 Step 3 ✓。无 gap。
2. **Step scan**：每步一个 action + checkable result（test 步骤有 name+assertion as code；code 步骤有 signature+file+spec 值；verify 步骤有 command+expected）。无「TBD/handle edge cases」空步。F2 的 per-family token 映射标「task 内对 census 敲定」（census 是 guard，不在此猜死）——这是 honest 的 open（不是 gap）。
3. **Type consistency**：`appendCappedEvents(prev, incoming, cap)` / `needsResync(prev, next)` 在 Task 1 定义 + Task 1 Step 5 使用一致；`byKind`/`statsViewModel`/`kpiBandModel` 沿用 StatsCards.test.ts 既有 signature；`CanonicalEvent`/`LiveStatus` type-only import 一致。
4. **Review Focus**：5 个 failure mode 各 pin 到 owning task——offline gap→T1(`needsResync`)、unbounded→T1(`appendCappedEvents` cap)、census→T2(`tokens.test.ts`)、touchLaw→T2(regex pin)、loading width-shift→T3(test 只 pin 无 data 才藏)。✓
5. **Proportion**：plan ~3 tasks，每 task 6-7 step，concrete（signature+test name+assertion），无 transcript（不贴完整 body）。design doc 76 行、plan 适中。✓