# v0.0.16 — Live feed ＋ raw events 美化 ＋ 空卡不渲染 — Design

日期：2026-12-17 ・ 狀態：待 Roy 批准（builder check 已過；R1／R2 已裁 (a)/(a)）・ 分支：main（實作另开分支）

## 背景／問題（根因，已 empirical 定錨）

1. **前端不是 live feed**：`App.tsx` 已接 SSE（`connectLive` → 新 event → debounce 300ms → `liveTick` → `invalidateSignal`），但後果是 **refetch-on-event**——`RunDetail.tsx:442-450` 的 effect 把 `load()`（整頁 run_detail：overview/stages/workflow/tasks）+ `setEvents([])` + `loadEvents()`（events 全 reset+refetch）绑在一起。每 tick 整頁重 render ＋ events 全 reset。Roy 要 event 像 **live feed** 一样 stream 進 UI：新 event **append**、不整頁重渲染、不手動刷新。
2. **raw events「too ugly」**（Roy 12/12）：`EventRow`（`RunDetail.tsx:109`）是平面 `<li className="rd-event">` list——head 是 seq/kind/time/worker 四欄（無色彩階層）、可展開 body 看 payload。分層不明、不好看。
3. **空佔位**（builder check 校正）：token 在 DOM 里**不是獨立卡**——`statsViewModel` 产的 `tokens` model 由 view render 成 **KPI band 的「Tokens」cell**（grand total 当数字；Input/Output/Cache/Reasoning field rows 只藏在 cell 的 hover `title`）。band 是 binding anchor（`mock-dashboard.html`，hardcoded 12-col span `4/2/2/2/2`）。另：metrics 卡里有**「Token」row ＋「Cost」row** 两条 usage row。token 不收集（#4）→ 这些 cell/row 永远空佔位。
4. **Feature 3（token collector）DEFERRED — gateway 硬 blocker**：hermes issue #4169 白字写 `post_llm_call` hook 只收 `session_id / user_message / assistant_response / conversation_history / model / platform`、**没有 usage**；token 数有在 `run_agent.py` 内部 track 但**没 pass 给 hook**；「no workaround without patching `run_agent.py`」。patch hermes source 踩 Roy standing rule → **collector 拿不到 token，v0.0.16 不做、不塞 workaround**。

## 目標

- **Feature 1**：raw events 是 live feed——新 event 到了自动 append 显示，不用手动刷新、不整頁重 render。
- **Feature 2**：raw events 美化——配色/视觉层次，更好看、分层更清楚（**不动排版结构、不做分群**）。
- **UI hygiene**：没资料的 usage 面（KPI band「Tokens」cell、metrics 的 Token/Cost row）**不渲染空佔位**；有资料才显示（graceful，future upstream 给 usage 会自动长回来）。

## 非目标／anti-goals

- **不**做 token collector（Feature 3 deferred，等 upstream gateway，issue #4169）。
- **不** patch hermes source（踩 Roy standing rule）。
- **不**动 raw events 排版结构、**不**做 event 分群（美化只调配色/阶层）。
- **不**动 frozen wire（不新增 event kind、不改 openapi；`StreamEvent` 是 `additionalProperties: false`）。
- Client agent 只写 profile（iron law）——usage 未来若做，归 collector（观测层），**不**要求 client emit。

## 方案（三件）

### 1. Feature 1 — raw events live feed（append，不整页 refetch）

- **现况**：SSE frame＝`{event_id, run_id, seq, kind}`（**无 payload**，`live.ts` StreamFrame）；`invalidateSignal` 触发整页 run_detail refetch + events 全 reset。
- **设计（pull-incremental，定案）**：raw events 列表收到 SSE frame 时，**只 fetch 新 event**（`after_seq`＝最后已见 seq，重用既有 `loadEvents(afterSeq)`）→ **append** 到列表（不整页重 render、不 reset）。
- **✅ 机制定案（builder check 收）**：push（backend 把 event 塞进 frame）已被本 doc constraint 排除——`StreamEvent` 在 `contracts/argus.openapi.yaml` 是 `additionalProperties: false`，塞 payload 需改 contract、违反 anti-goal「不动 frozen wire」。→ **pull-incremental**（零 backend 改动、重用 `loadEvents`）。
- **✅ R1 定案（Roy 裁 (a)）**：live tick 时 RunDetail **其余部分**（overview/stages/workflow/tasks）**照旧 refetch**——workflow graph/stages 保持 live（每 ~300ms tick 整页 re-render 是 live view 应有、不是 bug）。**只 events list 改 append-only**（不 reset/flicker）。「不整页重渲染」＝events 别 reset、不是 graph 别更新。**effect 拆法**：run_detail `load()` 保留在 invalidateSignal（faces live）、events 从「全 reset+refetch」改成「只 fetch 新 seq + append」。
- **feed recovery（my call，builder Q5）**：`live.ts` backoff 重连开新 EventSource 无 `Last-Event-ID` → offline window 漏的 event 不会 stream；append-only 不会像现在 global-refetch 自愈。**解法**：status→"live"（重开）时做一次 resync refetch 补 gap；`live.ts`「gaps covered by invalidate pattern」注释在 append-only 下失效、要改。
- **unbounded 增长（my call，builder Q7）**：append-only 在长 live session 无界增长（agent run 发几千 event）。**解法**：cap append list 在 latest 500（丢最旧、对齐现有 page bound）。

### 2. Feature 2 — raw events 美化（配色/视觉层次）

- **现况**：`EventRow` 平面 list，head 四栏无色彩、head/body 阶层不明。
- **设计**：用**既有 design-system color token**（`var()` only、不新创色，守 `tokens.test.ts` census）做 **kind-based 色彩编码** → 视觉层次 by type。head（scannable row）vs body（detail payload）的**阶层拉开**（spacing / typography / contrast）。
- **kind→accent 映射（my call，builder Q4）**：KINDS 是 11 个闭合 set、tokens.css 只 8 个 semantic hue 且多个有 single-use 限制（accent 限 active/selected/focus/primary、warning 限 anomaly、muted-purple 限 RuntimeChip dot、running 限 dot-only）+ census pin 死 → **不能 1:1 distinct hue**。**我的 call**：把 11 kind 分组成 hue family（lifecycle／tool／marker／worker 各 family 共用一 hue）+ 其余用非 hue 的 ink/border/surface 处理；**实际 per-kind class table 在 plan 阶段产出、对着 `tokens.css`+`tokens.test.ts` verify**（不在此猜死、避免违反 census）。
- **不动**：`<li>` 结构、折叠/paged 行为、search/filter 全部照旧。
- **落地点**：`theme.css`（新增 kind-accent class，用既有 token）＋ `EventRow`（head 套 accent ＋ 阶层）。注意 `touchLaw.test.ts` source pin 期望字面 `rd-event-head min-h-[40px]`——加 class 要保留它或更新 pin。
- **验证**：截图 ＋ vision 自验（12/13 视觉交付纪律：自己先看过、有问题派工修、Never use Roy as QA）。

### 3. UI hygiene — 空佔位不渲染（graceful）

- **事实校正（builder check）**：token 面是 **KPI band「Tokens」cell**（非独立卡）；metrics 卡有 **「Token」row ＋「Cost」row** 两条 usage row。
- **metrics「Token」＋「Cost」row**（my call，builder Q3）：usage 无值（`tripValue("token")`／`tripValue("cost")` 回 absence reason）→ **两条 row 都不渲染**（一致性——设计本意就是消除空 usage 佔位；只藏一条留一条不一致）。有值 → 显示。
- **KPI band「Tokens」cell**（✅ R2 定案，Roy 裁 (a)）：token deferred → 无 data → **藏掉这格 + redistribute 其余 span**（band 维持满宽、无空佔位/无 2-col 洞）。代价：stats loading 时 `!tok` 为真会 brief width-shift——accept（loading 是一瞬、且符合「不要空佔位」）。**不另开新卡**（token 无 data、新卡也是空的）。
- **落地点**：`StatsCards.tsx`（conditional render）＋ band 布局（依 Roy 裁决）。
- **测试**：empty data → 该 cell/row 不在 DOM（`data-testid` 不存在）；with data → 在。TDD RED→GREEN。注意 `StatsCards.test.ts` 现有 pins（5-card roster、tokens absent face、KPI band five cells、`TOKENS_ABSENT_LINE` byte-equality against `query.py`）与新 hygiene 行为冲突，TDD 会逼重写这些 pin。

## Constraints（贯穿所有 task）

- Client agent 只写 profile；观测事实全来自 ingestion stream（iron law）。
- 不动 frozen wire（KINDS 闭合；`StreamEvent` additionalProperties:false；复用既有 kind）。
- Feature 3 deferred（gateway blocker、不 patch hermes）——token 是 upstream 给的，不是 argus 能补的。
- 美化只用既有 color token（`var()` only）、不新创色、不动结构。
- 繁中、零简体；所有改动走 SDD（TDD＋review＋ledger）。
- "the work is real, the bar is dark"——前端如实反映证据，没资料不显示空佔位。
- 视觉交付：截图 ＋ vision 自验才送 Roy（Never use Roy as QA）。

## Roy 裁定（builder check 的两个 open question，已裁 (a)/(a)）

- **R1 — live tick 时 RunDetail 其余部分**（builder Q1）：Roy 裁 **(a)** — 其余照旧 refetch（workflow graph/stages 保持 live、每 tick re-render 是 live view 应有）；**只 events list 改 append-only**（不 reset/flicker）。「不整页重渲染」＝events 别 reset、不是 graph 别更新。详见 §1。
- **R2 — KPI band 在 token 无 data 时**（builder Q2）：Roy 裁 **(a)** — 藏掉「Tokens」cell + redistribute 其余 span（band 满宽、无空佔位）；accept stats loading 时 brief width-shift。不另开新卡。详见 §3。

## Builder-check resolutions（my calls — 请 Roy 读 doc 时顺带 check，可推翻）

- **Q3 metrics 两条 usage row**：Token + Cost 都藏（无值时）——一致性，不藏一留一。
- **Q4 kind→accent 映射**：分组成 hue family + 非 hue 处理其余；per-kind table 在 plan 阶段对 census verify（不在此猜死）。
- **Q5 feed recovery**：status→"live" 重开时 resync refetch 补 offline gap；改 `live.ts` 失效注释。
- **Q7 unbounded append**：cap latest 500（丢最旧）。
- **机制 Q1**：pull-incremental 定案（push 违反 openapi additionalProperties:false）。
- **Minor pins**：`touchLaw.test.ts`（`rd-event-head min-h-[40px]` 字面）、`StatsCards.test.ts`（5-card/absent-face/band-five-cells/byte-equality）与新政冲突，TDD 逼重写——plan 阶段处理。