# Argus v0.0.9 交付報告（收尾刀 T4 — 2026-12-07）

依開發指令 `docs/instructions/2026-12-06-argus-v009-instruction.txt` §7
十一點逐條交付。**本報告不是批准文件**：不翻旗、不 tag、不 merge，
批准門在 Roy（指令 §0/§7）。SDD 全程紀錄＝
`docs/superpowers/plans/2026-12-06-argus-v009-ledger.md`；設計映射＝
`docs/superpowers/specs/2026-12-06-argus-v009-design.md`。

---

## 1. 版本與提交資訊

- 分支：`v0.0.9`，自 v0.0.8.1 tip `686cc89`（tag `v0.0.8.1`，Roy 12/06
  親批；v0.0.8 tag `a5998ac` 同在血統）切出。
- 本刀前 tip＝A-1 裁決入冊 `7d6df37`（前一站＝F1 結算刀 `f1f0d2b`）；
  `686cc89..HEAD` 共 **64 commits**（56 非 merge＋8 merge）。T4 收尾刀
  （本報告＋文件＋trio）另計一筆。
- **刀間 steering（如實記）**：T4 進行中 owner 對 A-1 裁決＝選項 A，
  walker 修正與裁決原文由 controller 入冊 `7d6df37`——本刀據以收編
  點 9／點 7 與全部文件措辭（RED→RESOLVED），未再動 walker。
- 版本 trio＝**0.0.9**（`query.RELEASE_VERSION` ＋ `app.py FastAPI
  version` ＋ `tests/test_backend_api.py` 釘，三層齊動）。
- `CONTRACT_VERSION` 留 **0.0.3**（additive 不升約——ADR-0004）；openapi
  `info.version` 留 0.0.2；**`interpretation.PRODUCED_BY` 刻意留
  `@0.0.7.1`**——本版為讀取期衍生（見點 6 裁定），scan 邏輯零變動。
- APP_BASE 防漂移雜湊同刀復釘
  `d1d73847ae30ff4f230a712ac01f62f6af9c1d7135f1943a9679106e5cd19590`
  （app.py 對 tag 全 diff＝version 行＋兩行註解）。

## 2. 實作範圍（指令五群組對應）

| 群組 | 刀 | Commits |
|---|---|---|
| 〇 開工（指令歸檔＋ROADMAP＋設計＋ledger） | — | `7952129` |
| ① v-next register 清帳 | **N1** | `a7aeef4`（M-B4）、`27c31b1`（F-FIN-B1）、`b9580f3`（F-FIN-B2）、`4aaca15`（1.D 複審）、`6b4d480`（除名登記）→ merge `43d5bc9` |
| ② Task hierarchy 後端 | **H1** | `9d3ae07` → merge `dbd3183` |
| ② Task hierarchy UI | **H2** | `8be7c85` → merge `aa5882a` |
| ③ Rework 分析 | **K1** | `1ac4f3f` → merge `66be429` |
| ④ Workflow visualization | **W1** | `7680e1c`、`f0b6fbe`、`032b137`、`94a85af` → merge `88842ac` |
| ⑤ UI refinement | **U1** | `53a3e7c` ＋修復刀 `4baea76` → merge `ddf565f` |
| 驗證＋雙席終審 | **F1** | `f1f0d2b` |
| 設計刀（ADR-0006／§18／profile contract，owner 六裁決落地） | **D1/D2** | `5c3c4a4`→`597fc81`、`53ae461`→`229a448`（代碼 diff 0） |

其餘 commits 為 ledger 進度行（28 筆）與治理登記（P-091/092 排程與
凍結、owner 裁決歸檔、v0.0.8/0.0.8.1 批准記錄、MEP 評估包——後者為
v0.0.9 範圍外之 owner 另派評估刀，如實註明）。

## 3. 變更檔案／模組與原因

- **後端衍生層（新）**：`argus/tasks.py`（read-time task 投影：身份／
  狀態／worker／FK 包含邊／malformed 表態）、`argus/rework.py`（三
  決定性訊號 attempt-sequence 衍生）。
- **後端（觸碰）**：`argus/steps.py`（`derive_verifications` 加
  keyword-only `attempt_trace`，預 False＝既有呼叫位元組等值）、
  `argus/evidence_grammar.py`（`FIX_ROUND_RE` 入語法表＝R15 下游零重
  _parse_）、`argus/backend/query.py`（RunDetail additive `tasks`／
  `rework` 鍵＋release label）。
- **前端**：`web/src/tasksModel.ts`＋`reworkModel.ts`＋
  `workflowView.ts`（純模型三層）、`views/TaskHierarchy.tsx`、
  `views/ReworkSection.tsx`、`views/WorkflowLanes.tsx`（lanes＋proximity
  fan）、`RunDetail.tsx`（§5.2 閱讀序）、`SuperpowersWorkflow.tsx`
  （M-B4 修復＋rail）、`StatusChip.tsx`（幽靈 class 移除）、
  `theme.css`、`api.ts`＋對應 `*.test.ts`（vitest 971）。
- **契約**：`contracts/argus.openapi.yaml`（純 additive RE-PIN）、
  `contracts/semantic-pipeline.md`（§16/§17 append-only）。
- **紅線檔零動**（對 `refs/tags/v0.0.8.1`）：`argus/events.py`、
  `collector/`、`storage.py`、`interpretation.py`、`ingest.py`、
  `sse.py`、`normalizers/`。
- **測試/佐證**：`tests/test_v009_h1_tasks.py`、
  `tests/test_v009_k1_rework.py`（新）、`test_contracts.py`／
  `test_storage_migration_v006.py`（RE-PIN 鏈）、
  `web/src/views/WorkflowLanesGeometry.test.ts`（F1 對抗幾何 6 測）、
  `docs/evidence/v009-{n1,w1,u1}/`（渲染證據＋facts.json）、
  `docs/instructions/`（指令與裁決歸檔）。

## 4. 資料源（task hierarchy／依賴／rework／workflow）

全部既有事實，零新事件種（勘測 file:line 見設計書 §0）：

- **Task 身份**：`stage_marker(stage_kind=plan_task)`＋
  `worker_spawned(goal_excerpt)`＋superpowers descriptor task refs。
- **包含邊（唯一決定性來源）**：`worker_spawned` trace `worker_id` →
  normalizer session-FK walk `parent_worker_id`（`hermes.py:287-315`）。
- **rework 三訊號**：① ledger `Task N: fix round R/5`（v0.0.8.1
  `LEDGER_LINES` 同表）；② `order_notes` phase-rank 退位
  （`steps.py:189`，＝dashboard hotspot 同單位）；③ verification
  failed→re-run 鏈（R9 分級現成）。
- **Workflow**：phases（WORKFLOW descriptor）＋`_worker_groups`＋
  `occurred_at` 區間重疊證據。
- **證據分級**：v0.0.8.1 三級（mechanical/file-landed/claim-only）原樣
  承接——self-report 仍非證據。

## 5. 不支持案例（恆「Not observed」，如實清單）

1. **Task-level 父邊**：Hermes `delegate_task` 呼叫參數不帶
   parent_task_id（只有 goal 文字）——只有 **worker-level** FK 可證。
2. **依賴邊（全部）**：九 kind 詞表零依賴承載、tool args 無
   `depends_on` 語料＝不畫連接線、站立句表態。最小 additive
   instrumentation 提議＝task-bearing tool_call payload 加
   `depends_on[]`——**本版不做**（指令 §0 禁令：無資料源可填＝假欄位）。
3. **Rework 因由**：永不推論（standing note 原文
   「Observed repetition; cause not inferred.」）；**rework rate** 無
   分母＝不做。
4. **平行宣稱**：僅在區間重疊可證處；無時鐘的 run＝sequence 定位聲明。
5. **task 級 cross-worker 執行**：僅經 FK 顯式鏈接處呈現。
6. 方法論歸屬**永不**由版面結構推論（指令 §4.1）。

## 6. API／事件契約變更

- **Event Protocol／collector／storage／interpretation：零變更**（純
  READ 面自證，位元組零動對 tag）。
- openapi＝RunDetail **兩個 additive 可選鍵** `tasks`（H1）＋`rework`
  （K1）＋新元件（TaskNode/TaskEdge/ReworkInstance/ReworkAttempt 系），
  required 清單位元組相同。RE-PIN 鏈：`041871c0…`（v0.0.8.1）→
  `f2d3aaac…`（H1）→ **`bfea40b9…`**（K1，現盤，釘值復算相符）；
  W1/U1/F1 零後端 diff＝零 RE-PIN。
- `semantic-pipeline.md` §16/§17 純 append（§1–§15 錨釘綠）。
- **PRODUCED_BY 裁定（本版點名問題）**：`interpretation.py`＋
  `storage.py` 對 `refs/tags/v0.0.8.1` 位元組零動；本版新增的
  tasks/rework 是 **query-time 純視圖**（不入 storage、不入 revision
  比較元組），與 v0.0.8.1 `derive_sdd_evidence` 完全同案；`steps.py`
  唯一 diff 是 `derive_verifications` kwarg（scan 路徑唯一 steps 入口
  `classify_recognition` 零動）。依「**stamp 跟 scan 邏輯走，不跟
  release label**」先例（v0.0.6/0.0.7.1/0.0.8/0.0.8.1）——
  **維持 `@0.0.7.1` 不 bump**；全文入 CHANGELOG v0.0.9 release-trio
  節＋`query.py` provenance 註解。

## 7. 後端／前端測試、型別檢查、建置結果

| 閘 | 結果 |
|---|---|
| pytest（全量） | **1039 passed ＋ 0 skipped**（本盤 scratch 充足；skip 分派環境差註記見 A-3） |
| vitest | **971 passed／39 files**（鏈：812→869→948→962→965→971，只增不減零流失） |
| tsc --noEmit | 0 錯誤 |
| vite build | 綠，423.16 kB js（與基線同尺寸） |
| `.superpowers/sdd-v0081/e2e_v0081.py` | **30 legs ALL GREEN ×2，run1==run2 位元組相同** |
| `.superpowers/sdd-v008/e2e_v5.py`（F1 重釘） | **23 legs ALL GREEN ×2**；兩跑唯一差＝每跑 event-id 雜湊一行（raw-plane 腿的 digest 值本質隨機）——**掩蓋該行後逐位元組相同**（digest caveat，如實記錄） |
| `.superpowers/sdd-v008/e2e_v008_r5.py`（A-1 裁決後） | **44 legs ALL GREEN ×2**（結構性豁免版探針，`7d6df37`；本刀復跑留檔） |
| sentinel 群（REDLINE_SENTINELS＋git 歷史釘 8 檔） | 綠（無 git 副本 8 skipped 0 error——F1 MINOR-2 守門） |
| APP_BASE 防漂移釘 | 復釘 `d1d73847…` 後 `test_zero_core_diff_promise` 綠 |
| §5.4 渲染矩陣（`docs/evidence/v009-u1/u1_shots.py`） | 65 legs 0 RED |

## 8. 響應式／鍵盤驗證與截圖路徑

- 五視窗 1440/1024/768/390/360：水平溢位 0、標籤重疊 0、chip 裁切 0；
  touch 地板 ≥40px（rail 例外帶照 v0.0.8 N1 登記）；drawer／Tree|List
  鍵盤開合＋可見 focus；dense 面 5/5 真滑鼠開抽屜、窄屏走巢狀 list
  fallback。
- 截圖（real rendered）：`docs/evidence/v009-n1/`（M-B4／wt-seg／
  zone-6，含 facts.json）、`docs/evidence/v009-w1/`（before/after＋
  五寬）、`docs/evidence/v009-u1/`（§5.4 七面矩陣＋PROVENANCE.txt＋
  facts_u1.json）、v0.0.8 基線 before 對照＝
  `.superpowers/sdd-v008/shots/v-before/`。

## 9. 已知缺陷與延後工作

- **A-1＝已閉（owner 12/07 裁決 A，T4 刀間收編；非本版引入）**：
  r5 走查器曾 41/44——3 紅＝②/⑦ chrome 探針命中 5 個 demo 語料
  `goal_excerpt` task 標題（button-scope CJK＝48、full-DOM
  CJK＝48/paren＝9、bracket-hits＝4）＝**源數據渲染，非 UI 文案退化**。
  裁決原文（`docs/instructions/2026-12-06-v009-owner-decisions.txt`
  末段，`7d6df37`）＝選項 A：探針加**結構性豁免**，範疇恰為 task 資料
  載體（`task-node`／`task-edges`；⑦ DATA 同款加寬），chrome/文案面
  照掃——裁決 3A（run 標題＝語料資料）血統延伸。現行
  **e2e_v008_r5 44/44 ALL GREEN ×2**（本刀復跑留檔）。
- **P-093**（登記表開著）：雙 **task-kind** parent 衝突 fixture 覆蓋
  缺口（代碼正確，`>=1` 突變綠）。
- **P-094**（登記表開著）：merge commit `Co-authored-by` trailer
  政策待 owner 一裁（7 筆 merge 缺，歷史不改寫）。
- **owner 可選項（未擅動）**：class-guard 浮出的 ds-section／
  ds-tooltip documented-negative；「1 rework instance attach(s)…」語法
  （both-or-neither 律）。
- **凍結（範圍外）**：P-091/P-092 待 MEP 架構評估裁決（
  `docs/evidence/argus-mep-architecture-evaluation.pdf`）；D2 carry
  C-1（§18 PROPOSED 標記轉正）／C-2（OpenSpec 引用行重釘）屬未來
  文件刀。
- **instrumentation 缺口登記**：`depends_on[]`（見點 5）——建議非承諾。

## 10. Docker／GX10 驗證狀態

**NOT RUN**（指令 §6 明示不入本版範圍，不得以本地測試代替）。
`docker/CHECKLIST.md` v0.0.9 段 **0/6**；v0.0.8.1（0/5）、v0.0.8
（0/8）與更早各段未閉項照實掛賬。

## 11. 更新之 ROADMAP／CHANGELOG 對照

- `docs/ROADMAP.md`：v0.0.9 節狀態行轉「**實作完成待批**」＋進度行
  （盤上數字／紅線／A-1 結算／未結項）；v-next 正式登記表 P-093/P-094
  維持開著；現況行 CHECKLIST 九段 NOT RUN。
- `CHANGELOG.md`：新增 `## v0.0.9` 節（法／紅線與契約／刀群與 review
  結算／review 措辭更正／release trio／盤上）。
- 批准套件：`docs/evidence/argus-v009-approval-package.{html,pdf}`
  （before/after 渲染對照；build pin 在本刀 tip）。

---

*完。本刀不翻旗、不 tag、不 merge——等 Roy。*
