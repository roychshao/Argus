# v0.0.16 — Live feed + raw events beautification + empty-card suppression — Design

Date: 2026-12-17 · Status: Awaiting Roy approval (builder check passed; R1/R2 ruled (a)/(a)) · Branch: main (implementation on separate branch)

## Background/Problem (root causes, empirically anchored)

1. **Frontend is not a live feed**: `App.tsx` already connects SSE (`connectLive` → new event → debounce 300ms → `liveTick` → `invalidateSignal`), but the consequence is **refetch-on-event** — the effect in `RunDetail.tsx:442-450` ties together `load()` (full-page run_detail: overview/stages/workflow/tasks) + `setEvents([])` + `loadEvents()` (events full reset+refetch). Every tick re-renders the entire page + resets all events. Roy wants events to **stream** into the UI like a **live feed**: new events **append**, no full-page re-render, no manual refresh.

2. **Raw events "too ugly"** (Roy 12/12): `EventRow` (`RunDetail.tsx:109`) is a flat `<li className="rd-event">` list — head has four columns (seq/kind/time/worker, no color hierarchy), expandable body shows payload. Hierarchy unclear, not aesthetically pleasing.

3. **Empty placeholders** (builder check correction): token in DOM is **not a standalone card** — the `tokens` model produced by `statsViewModel` is rendered by the view as the **"Tokens" cell in the KPI band** (grand total as number; Input/Output/Cache/Reasoning field rows hidden in cell's hover `title`). Band is a binding anchor (`mock-dashboard.html`, hardcoded 12-col span `4/2/2/2/2`). Additionally: metrics card has **"Token" row + "Cost" row** — two usage rows. Token not collected (#4) → these cells/rows remain empty placeholders forever.

4. **Feature 3 (token collector) DEFERRED — gateway hard blocker**: hermes issue #4169 explicitly states `post_llm_call` hook only receives `session_id / user_message / assistant_response / conversation_history / model / platform`, **no usage**; token counts are tracked internally in `run_agent.py` but **not passed to hook**; "no workaround without patching `run_agent.py`". Patching hermes source violates Roy's standing rule → **collector cannot get token, v0.0.16 does not do it, no workaround**.

## Goals

- **Feature 1**: Raw events as live feed — new events auto-append when received, no manual refresh, no full-page re-render.
- **Feature 2**: Raw events beautification — color/visual hierarchy, better looking, clearer layering (**no layout structure changes, no event grouping**).
- **UI hygiene**: Usage faces without data (KPI band "Tokens" cell, metrics Token/Cost rows) **do not render empty placeholders**; only display when data is available (graceful, future upstream providing usage will automatically restore).

## Non-goals / anti-goals

- **Do not** implement token collector (Feature 3 deferred, waiting for upstream gateway, issue #4169).
- **Do not** patch hermes source (violates Roy's standing rule).
- **Do not** change raw events layout structure, **do not** group events (beautification only adjusts color/hierarchy).
- **Do not** change frozen wire (no new event kinds, no openapi changes; `StreamEvent` is `additionalProperties: false`).
- Client agent only writes profile (iron law) — if usage is implemented in future, it belongs to collector (observation layer), **do not** require client emit.

## Solution (three parts)

### 1. Feature 1 — raw events live feed (append, no full-page refetch)

- **Current state**: SSE frame = `{event_id, run_id, seq, kind}` (**no payload**, `live.ts` StreamFrame); `invalidateSignal` triggers full-page run_detail refetch + events full reset.
- **Design (pull-incremental, confirmed)**: When raw events list receives SSE frame, **fetch only new events** (`after_seq` = last seen seq, reuse existing `loadEvents(afterSeq)`) → **append** to list (no full-page re-render, no reset).
- **✅ Mechanism confirmed (builder check accepted)**: push (backend putting event into frame) excluded by this doc constraint — `StreamEvent` in `contracts/argus.openapi.yaml` is `additionalProperties: false`, adding payload requires contract change, violates anti-goal "don't change frozen wire". → **pull-incremental** (zero backend changes, reuse `loadEvents`).
- **✅ R1 confirmed (Roy ruled (a))**: On live tick, RunDetail **other parts** (overview/stages/workflow/tasks) **continue refetching as before** — workflow graph/stages remain live (full-page re-render every ~300ms tick is expected for live view, not a bug). **Only events list changes to append-only** (no reset/flicker). "No full-page re-render" = events don't reset, not that graph shouldn't update. **Effect split**: run_detail `load()` stays on invalidateSignal (faces live), events change from "full reset+refetch" to "fetch only new seq + append".
- **Feed recovery (my call, builder Q5)**: `live.ts` backoff reconnect opens new EventSource without `Last-Event-ID` → events missed during offline window won't stream; append-only won't self-heal like current global-refetch. **Solution**: On status→"live" (reopen), do one resync refetch to fill gap; `live.ts` "gaps covered by invalidate pattern" comment becomes invalid under append-only, needs update.
- **Unbounded growth (my call, builder Q7)**: Append-only grows unbounded in long live sessions (agent runs emit thousands of events). **Solution**: Cap append list at latest 500 (discard oldest, align with existing page bound).

### 2. Feature 2 — raw events beautification (color/visual hierarchy)

- **Current state**: `EventRow` flat list, head four columns without color, head/body hierarchy unclear.
- **Design**: Use **existing design-system color tokens** (`var()` only, no new colors, respect `tokens.test.ts` census) for **kind-based color coding** → visual hierarchy by type. Head (scannable row) vs body (detail payload) **hierarchy separation** (spacing / typography / contrast).
- **kind→accent mapping (my call, builder Q4)**: KINDS is a closed set of 11, tokens.css has only 8 semantic hues and many have single-use restrictions (accent limited to active/selected/focus/primary, warning limited to anomaly, muted-purple limited to RuntimeChip dot, running limited to dot-only) + census pin → **cannot do 1:1 distinct hue**. **My call**: Group 11 kinds into hue families (lifecycle/tool/marker/worker each family shares one hue) + use non-hue ink/border/surface for the rest; **actual per-kind class table produced at plan phase, verified against `tokens.css`+`tokens.test.ts`** (don't guess here, avoid violating census).
- **No changes**: `<li>` structure, fold/paged behavior, search/filter all remain as-is.
- **Implementation points**: `theme.css` (add kind-accent class, use existing tokens) + `EventRow` (head applies accent + hierarchy). Note `touchLaw.test.ts` source pin expects literal `rd-event-head min-h-[40px]` — adding class must preserve it or update pin.
- **Verification**: Screenshot + vision self-check (12/13 visual delivery discipline: check it yourself first, dispatch fixes if issues, Never use Roy as QA).

### 3. UI hygiene — empty placeholders not rendered (graceful)

- **Fact correction (builder check)**: Token face is **KPI band "Tokens" cell** (not standalone card); metrics card has **"Token" row + "Cost" row** — two usage rows.
- **Metrics "Token" + "Cost" rows** (my call, builder Q3): usage has no value (`tripValue("token")`/`tripValue("cost")` returns absence reason) → **both rows not rendered** (consistency — design intent is to eliminate empty usage placeholders; hiding one but keeping one is inconsistent). Has value → display.
- **KPI band "Tokens" cell** (✅ R2 confirmed, Roy ruled (a)): token deferred → no data → **hide this cell + redistribute remaining span** (band maintains full width, no empty placeholder/no 2-col hole). Cost: stats loading `!tok` is true causing brief width-shift — accept (loading is momentary, and aligns with "no empty placeholders"). **Do not open new card** (token has no data, new card would also be empty).
- **Implementation points**: `StatsCards.tsx` (conditional render) + band layout (per Roy's ruling).
- **Testing**: empty data → cell/row not in DOM (`data-testid` doesn't exist); with data → exists. TDD RED→GREEN. Note `StatsCards.test.ts` existing pins (5-card roster, tokens absent face, KPI band five cells, `TOKENS_ABSENT_LINE` byte-equality against `query.py`) conflict with new hygiene behavior, TDD will force rewriting these pins.

## Constraints (throughout all tasks)

- Client agent only writes profile; observation facts all come from ingestion stream (iron law).
- Don't change frozen wire (KINDS closed; `StreamEvent` additionalProperties:false; reuse existing kinds).
- Feature 3 deferred (gateway blocker, don't patch hermes) — token is given by upstream, not something argus can supplement.
- Beautification only uses existing color tokens (`var()` only), no new colors, don't change structure.
- Traditional Chinese, zero simplified; all changes go through SDD (TDD + review + ledger).
- "the work is real, the bar is dark" — frontend faithfully reflects evidence, no data means no empty placeholders.
- Visual delivery: screenshot + vision self-check before sending to Roy (Never use Roy as QA).

## Roy's rulings (builder check's two open questions, ruled (a)/(a))

- **R1 — RunDetail other parts on live tick** (builder Q1): Roy ruled **(a)** — other parts continue refetching as before (workflow graph/stages remain live, re-render every tick is expected for live view); **only events list changes to append-only** (no reset/flicker). "No full-page re-render" = events don't reset, not that graph shouldn't update. See §1 for details.
- **R2 — KPI band when token has no data** (builder Q2): Roy ruled **(a)** — hide "Tokens" cell + redistribute remaining span (band full width, no empty placeholder); accept stats loading brief width-shift. Don't open new card. See §3 for details.

## Builder-check resolutions (my calls — please Roy check when reading doc, can override)

- **Q3 metrics two usage rows**: Token + Cost both hidden (when no value) — consistency, don't hide one keep one.
- **Q4 kind→accent mapping**: Group into hue families + use non-hue for the rest; per-kind table verified against census at plan phase (don't guess here).
- **Q5 feed recovery**: On status→"live" reopen, resync refetch to fill offline gap; update `live.ts` invalid comment.
- **Q7 unbounded append**: Cap latest 500 (discard oldest).
- **Mechanism Q1**: Pull-incremental confirmed (push violates openapi additionalProperties:false).
- **Minor pins**: `touchLaw.test.ts` (`rd-event-head min-h-[40px]` literal), `StatsCards.test.ts` (5-card/absent-face/band-five-cells/byte-equality) conflict with new policy, TDD forces rewrite — handle at plan phase.
