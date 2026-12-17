# 觀測層 check 證據＋進度訊號 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 讓 workflow DAG 的 current 隨真實進度往前移，並讓 `done_when` 含 `check:` 的節點能算 done。

**Architecture:** collector 在 `post_tool_call` 那一刻同时握有 tool args＋宿主 typed `status`，就地比對 args × check 的 `match` tokens；比中＋`status=="ok"` → 發一個 `stage_marker{stage_kind:"gate", stage_name:<check id>>`（复用既有 kind，零 wire 改動）。backend `run_detail` 加 done_when evaluator：節點「done」＝每個 `artifact:` ref 有 stored decl row **AND** 每個 `check:` ref 有對應 gate marker。`currentNodeId` 邏輯已正確（`status!=="done"`），backend 吐得出 done 即生效。

**Tech Stack:** Python（collector plugin＋backend）、TypeScript/React（web）、tomllib＋jsonschema。

**Spec:** `docs/superpowers/specs/2026-12-15-check-evidence-progress-design.md`

## Global Constraints
- Client agent 只寫 profile；執行事實全來自 ingestion stream（iron law）。
- 成敗用宿主 derivation 的 typed `status`（`_tool_result_observer_fields`），**不** parse exit code／測試輸出。
- 不動 frozen wire：KINDS 閉合，复用 `stage_marker` kind，不加新 kind、不改 openapi。
- Node-agnostic：無 hardcode 階段名（「verify」等）；任何節點靠自己的 `done_when` 算。
- 繁中、零簡體（每檔 opencc s2t 扫描）；TDD；每 task 過 review＋ledger。
- Profile schema 單來源＝`argus/profiles/domains.py` FIELD_DOMAINS，機器生成，绝不手寫 schema。

## Review Focus（spec  implied、no task tests 會咬人的failure modes）
1. **token 誤報**：args 含一般詞（如「test」「run」）但非該語言測試指令 → 不得點亮。錨點用「語言特定 token」，不用裸通用詞。→ Task 1＋3 的 negative 測試。
2. **done_when 半 satisfiable**：部分 artifact/check ref 有證據、部分沒有 → 節點不得 done。→ Task 4 測試。
3. **純 artifact 節點**（done_when 只含 artifact:）在沒有 check 機制下仍須正確 done。→ Task 4 測試。
4. **無 observation 時 currentNodeId 回 null**（不 fabrication，existing law）。→ Task 5 不破此law。
5. **stage_marker 語義延伸**（4a）：gate marker 的 stage_name 用 check id，不得與既有 stage_marker  consumers 冲突。→ Task 3＋4 測試。

---

### Task 1: `argus/check_tokens.py` — 單來源 token 詞彙表

**Files:**
- Create: `argus/check_tokens.py`
- Test: `tests/test_check_tokens.py`

**Interfaces:**
- Produces: `CHECK_TOKENS: dict[str, tuple[str, ...]]`（check family key → args token tuple）＋ `token_hits(args: str, family: str) -> bool`。

- [ ] **Step 1: Write the failing test** — `token_hits("python -m pytest tests/", "python-test") is True`；`token_hits("echo run the test", "python-test") is False`（general-word negative）。
- [ ] **Step 2: Run, verify fail** — `pytest tests/test_check_tokens.py -v` → FAIL（module 不存在）。
- [ ] **Step 3: Implement** — `CHECK_TOKENS` v1 covering 常見 runner：python-test（pytest/unittest）、js-test（jest/mocha/vitest）、go-test（`go test`）、rust-test（`cargo test`）、node-pkg（npm/pnpm/yarn test）、jvm-test（mvn/gradle test）、dotnet-test、php-test（phpunit）、ruby-test（rspec）。`token_hits` 做 word-boundary 比對，裸通用詞（test/run）不算。
- [ ] **Step 4: Run, verify pass** ＋ **Step 5: Commit** `feat(check): add single-source check-token vocabulary`。

---

### Task 2: Schema — `check:` 列加 `match` 錨點欄

**Files:**
- Modify: `argus/profiles/domains.py:229-232`（checks dict 加 `match`）
- Modify: `docs/schema/profile-spec-v1.json`（generator 產物）
- Modify: `tests/test_v00103_k6_schema.py`（equality pins）
- Test: `tests/test_profile_check_match.py`

**Interfaces:**
- Consumes: nothing（schema source）.
- Produces: `check:` 列可帶 `match = [str]`（optional，reference-only token 引用）；loader `_build_block` field-name-generic 自动映射。

- [ ] **Step 1: Write the failing test** — 一個含 `[[workflow.checks]] id="x" statement="…" match=["pytest"]` 的 profile 通過 `validate()`；缺 match 仍合法（optional）。
- [ ] **Step 2: Run, verify fail**（door 現拒 match 或 unknown-key L9）。
- [ ] **Step 3: Implement** — domains.py checks dict 加 `"match": _fs("list","optional",items="str",max_items=20)`；跑 `scripts/gen_profile_schema.py` 再生 schema；**consciously** 更新 K6 equality pins（schema 全集 projection）。
- [ ] **Step 4: Run pin test immediately**（byte-exactness oracle）＋ door probe。
- [ ] **Step 5: Commit** `feat(profile): check row carries optional match anchor`。

---

### Task 3: Collector — post_tool_call 就地比對＋發 gate marker

**Files:**
- Modify: `collector/hermes/mapper.py`（`_post_tool_call`＋新 helper）
- Test: `tests/test_collector_check_match.py`

**Interfaces:**
- Consumes: Task 1 `token_hits`；Task 2 `match` 欄；宿主 `post_tool_call` kwargs 的 `args`＋`status`。
- Produces: 比中＋ok 時，對该 run 發 `stage_marker` event，payload `{stage_name:<check id>, stage_kind:"gate"}`。

- [ ] **Step 1: Write the failing test** — 模擬 post_tool_call（args 含 pytest、status="ok"）→ mapper 產出 stage_marker gate；status="error" 或 args 不比中 → 不產。
- [ ] **Step 2: Run, verify fail**。
- [ ] **Step 3: Implement** — mapper 載入 run 綁定 profile 的 `checks[].match`；`_post_tool_call` 裡對每个 check 比 `token_hits(args, family)`＋讀 `status`；比中＋ok → `_event("stage_marker", …, payload={stage_name, stage_kind:"gate"})`。iron law：無 run → drop。
- [ ] **Step 4: Run, verify pass**＋ **Step 5: Commit** `feat(collector): observe check pass via typed status at post_tool_call`。

---

### Task 4: Backend — done_when evaluator（node-agnostic done）

**Files:**
- Modify: `argus/backend/observation.py`（`derive_phases` 或新函數）
- Modify: `argus/backend/query.py:685-693`（run_detail 接 check 證據）
- Test: `tests/test_done_when_evaluator.py`

**Interfaces:**
- Consumes: bound profile 的 `wf.nodes[].done_when`＋`wf.checks`；`store.artifact_decls_for_run`；canonical events（找 stage_marker gate）。
- Produces: 每節點一個 boolean「done」；run_detail 的 phases/node status 能吐 `"done"`。

- [ ] **Step 1: Write the failing test** — done_when=[artifact:a, check:b]，a 有 decl row＋b 有 gate marker → done；只 a → 不 done；純 artifact 節點 a 有 → done。
- [ ] **Step 2: Run, verify fail**。
- [ ] **Step 3: Implement** — evaluator：對每節點解析 done_when，artifact ref 查 decl rows、check ref 查 gate markers（stage_name==check id）；全 satisfiable → done。run_detail 把 done 吐進 node status 詞彙。
- [ ] **Step 4: Run, verify pass**＋ **Step 5: Commit** `feat(backend): done_when evaluator yields real done status`。

---

### Task 5: UI — currentNodeId 承接 done（verify， minimal）

**Files:**
- Verify: `web/src/views/WorkflowDag.tsx:152-157`（logic 已正確）
- Modify（若需）: `web/src/uiProjector.ts`（node status 流過 done）
- Test: `web/src/__tests__/workflow-dag.test.tsx`（或現有 test 檔）

**Interfaces:**
- Consumes: Task 4 的 done status。
- Produces: current＝第一個 declared-but-not-done 節點；無 observation 回 null（不破 absence law）。

- [ ] **Step 1: Write the failing test** — 前兩節點 done、第三 not → current＝第三；全 done → current＝null。
- [ ] **Step 2: Run, verify fail**（status 還不是 done）。
- [ ] **Step 3: Implement/verify** — 確認 done status 從 projector 流到 currentNodeId；必要時补 projector。
- [ ] **Step 4: Run, verify pass**＋ **Step 5: Commit** `feat(web): current advances on real done status`。

---

## Self-Review
- **Spec coverage**：6 件（token 表／match 錨／collector 比對／4a 記錄／done_when evaluator／currentNodeId）→ Task 1-5 全覆盖；4a 記錄 rides Task 3。
- **Type consistency**：`CHECK_TOKENS`/`token_hits`（T1）→ T3 用；`match` 欄（T2）→ T3 讀；done boolean（T4）→ T5 用。一致。
- **Review Focus**：5 條各自綁到 owning task 的測試（T1/T3 negative、T4 半 satisfiable＋純 artifact、T5 absence law、T3/T4 gate 語義）。
- **Proportion**：plan 與 spec 等長級，無 transcript。