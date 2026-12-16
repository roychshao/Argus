# 觀測層 check 證據＋進度訊號 — Design

日期：2026-12-15 ・ 狀態：待 Roy 批准 ・ 分支：main（實作另开分支）

## 背景／問題（根因，已 empirical 定錨）

1. **current 卡住**：`WorkflowDag.tsx` 的 `currentNodeId` 用「第一個 `status!=="done"` 的節點」找 current。但 run 級 phase status 詞彙只有 `{observed, unobserved}`——`"done"` 在 run 級**永不出現**（只在 tasks-derived worker inner face）。所以 `status!=="done"` 永真 → current 永远＝第一格（brainstorm），不隨進度移動。
2. **check 不可觀測**：觀測層（`observation.py`／collector）根本没有「check」概念。`CHECK_SUMMARY_GRAMMARS` 那條 grammar face 已被全砍。所以 `done_when` 含 `check:` 的節點（如 verify）**永遠無法 done**——没有訊號可綁。
3. **artifact 偵測已是 mechanism-agnostic**（磁碟扫描、verbatim path），但那只給「存在」訊號，不給「進度」。

## 目標

- current 反映**真實進度**：隨一個階段真的做完，current 往前移。
- check **可觀測**：`done_when` 含 `check:` 的節點能算 done。
- **Node-agnostic**：不假設「最後一定有個叫 verify 的節點」；任何節點靠自己的 `done_when` 算。

## 非目標／anti-goals

- **不** parse 測試輸出、**不**比對 exit code（宿主已給 typed status）。
- **不**要求 client agent 發出任何執行事件（iron law：client 只寫 profile）。
- **不**動 frozen wire（不新增 event kind、不改 openapi）。
- 不辨方法論（Argus 只驗證＋解析 profile＋照 Declared 條件呈現）。

## 方案（六件，依序）

### 1. Token 詞彙表 `argus/check_tokens.py`（單來源）
 law §9 平面歸屬法：runner vocabulary 是 language-axis GLOBAL，只住一個 module，profiles reference-only。
- 形狀：`{check_family → [args tokens]}`，按語言/框架/工具分組。
- v1 scope（Roy 裁「常見 runner」）：pytest/unittest、jest/mocha/vitest、go test、cargo test、npm/pnpm/yarn test、mvn/gradle test、dotnet test、phpunit、rspec…（一個 covering 多語言的表，不是一次掃盡宇宙）。
- **純 args-token 比對庫**——不是被砍那條 output-parsing grammar 的復活；沒有輸出解析、沒有 exit code。

### 2. Check 錨點：`check:` 列掛 `match = [tokens]`
- profile 的 `[[workflow.checks]]` 列加一個 `match` 欄（reference-only：token 本體住 check_tokens.py，列只引用）。
- 這是 machine-matchable 的錨：沒有錨，typed status 無從綁到「哪次 tool call 是這個 check」。

### 3. Collector 比對（`post_tool_call` 就地）
- grounding：`post_tool_call` hook 同时遞 `args`＋typed `status`（`model_tools.py:712`）；`tool_call` 事件帶 `args_excerpt`、`tool_result` 帶 `ok`，但**兩者無共同 correlation key**（只有 per-run `seq`，mid 會插 artifact-scan）→ 查詢時 join 不可靠。
- 所以比對**必须在 post_tool_call 那一刻**：collector 拿 tool args × check 的 `match` tokens，比中＋`status=="ok"` → 這個 check 通過。
- 用宿主derivation 的 typed `status`（`_tool_result_observer_fields`），**不**自己碰指令字串/exit code。

### 4. Check 證據記錄 — ⚠️ Flagged decision（請 Roy 點頭）
比中＋ok 後，這個「check 通過」事實要落地給 done_when evaluator 讀。選項：
- **4a（我提）—collector 發 `stage_marker`（`stage_kind="gate"`, `stage_name=<check id>`）**：复用既有 kind、零 wire 改動。語義延伸：stage_marker 本意是階段轉場，此處借它承載「某個 gate/check 通過」。
- **4b—查詢時由 seq 相鄰性 derivation**（tool_call 紧接 tool_result）：零 emit，但仰賴发射順序、較脆弱。
- **我選 4a**：collector 在 post_tool_call 同時握有 args＋status，就地記證最穩；代價是 stage_marker 的語義延伸（若錯，cost＝重做記錄機制，不动 wire）。

### 5. done_when evaluator（node-agnostic）
- 一個節點「**done**」＝它 `done_when` 裡每個 `artifact:<id>` 都有 stored decl row **AND** 每個 `check:<id>` 都有對應的通過證據（4a 的 gate marker）。
- 落地點：`query.py run_detail` 已載入 bound profile（節點 `done_when`＋`check_ref`）＋`artifact_decls_for_run`；此處加 check 證據比對。

### 6. currentNodeId 改用 done
- `currentNodeId`＝第一個「已聲明但还没 done」的節點。done 由 #5 算出。current 隨真實進度往前移。

## Constraints（貫穿所有 task）
- Client agent 只寫 profile；執行事實全來自 ingestion stream。
- 成敗用宿主 typed `status`，不 parse exit code／輸出。
- 不動 frozen wire（KINDS 閉合；复用既有 kind）。
- Node-agnostic；無 hardcode 階段名。
- 繁中、零簡體；所有改动走 SDD（TDD＋review＋ledger）。

## 留给 builder 的
- check_tokens.py 的完整 token 表（v1 常見 runner，逐語言）。
- `match` 欄的 schema 落點（domains.py 單來源 → 生成器；參照 K6 equality pins）。
- done_when evaluator 的 artifact/check 兩腿比對實作＋測試。