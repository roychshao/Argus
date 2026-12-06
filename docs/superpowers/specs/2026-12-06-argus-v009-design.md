# Argus v0.0.9 — Task Hierarchy · Rework Analysis · Workflow Visualization · UI Refinement（設計＝指令書映射書）

Status: **development per owner instruction 12/06**（指令書＝canonical；本檔只做資料源映射＋刀路，
不重複指令內容）。Base＝v0.0.8.1 tip `686cc89`（兩版皆仍在人審——本分支掛尖點，rebase-on-fixes 慣例同 v0.0.8.1）。

## 0. 資料源映射（指令 §0「map each feature to existing event/data sources」——勘測實證，file:line）

| 功能 | 現有事實源 | 可衍生？ | 缺口（如實登記） |
|---|---|---|---|
| Task 身份 | `stage_marker(stage_kind=plan_task)`（events.py:79）＋`worker_spawned(goal_excerpt)`（:80）＋superpowers descriptor SKILL_STEPS task refs | 是（read-time 投影，身份＝marker step_id／worker_id 複合，顯示名分離） | 無通用「Task」事件——身份只語料可證處成立；非方法論 run＝no task facts 空態 |
| Parent-child | `worker_spawned` 的 trace.worker_id＋normalizer session-FK walk `parent_worker_id`（hermes.py:287-315；trace tree 引用） | **是——唯一決定性包含邊**（FK 非推論） | Hermes `delegate_task` 呼叫參數未帶 parent_task_id（只有 goal 文字）；task-level（非 worker-level）父邊＝**Not observed** |
| Dependency | —（九 kind 詞表零依賴承載；tool args 無 depends_on 語料） | 否 | 事件模型無显式依賴記錄＝全部 not_observed；最小 additive instrumentation 需求：**建議 `depends_on[]` on task-bearing tool_call payload——本版不做**（§0 禁令：需正當化＋測試；無資料源可填＝假欄位）。如實呈現在交付報告 |
| Rework（升級） | v0.0.8.1 **ledger 行語法**（`Task N: fix round R/5`＝skill 契約記錄之顯式重複！）＋ order_notes phase-rank 退位（steps.py:189）＋ verification failed→re-run linkage（R9 chain，confirmed/inferred 分級現成） | 是——三訊號皆決定性、皆有 provenance | 「同 tool name 兩次」≠rework（指令紅線）；rate 無分母＝不做 |
| Workflow lanes | phases（WORKFLOW descriptor）＋worker 分組（_worker_groups）＋時間戳（occurred_at）＋explicit span overlap | 是（並行只在區間重疊可證處畫；序列＝seq/時間） | 因果邊永不自順序生成（釘） |

**鐵律承接**（指令 §0 全部現行法已存在，零弛化）：三分離、read-time 衍生優先、缺失四態、
self-report≠proof（三級證據不动）、無 LLM、無新框架、gruvbox 視覺身分、40px/鍵盤/零溢出法。

## 1. 刀路（指令五群組→刀；SDD 全程）

- **N1** v-next 清帳（M-B4/F-FIN-B1/B2 ＋ wt-seg 例外與 zone-6 密度「複審不抹除」条款）→ register 行除名（commit＋test 雙證據）。
- **H1** Task hierarchy 後端：read-time `tasks` 投影（身份/狀態/worker/邊＝僅 FK）＋RunDetail additive wire＋fixture 矩陣（含環/重 id/缺目標）。
- **H2** Task Hierarchy UI（樹＋依賴指示分離＋collapse＋窄屏 list fallback＋空/partial/未解析態）。
- **K1** Rework 分析：attempt-sequence 衍生（三訊號源、linkage 分級）＋wire＋run 級 Rework 區（摘要→展開→跳 raw；「Observed repetition; cause not inferred.」）。
- **W1** Workflow visualization：rail/軌道升級（stage lanes＋worker lanes（可證處）＋實線/虛線連接詞法＋rework 標記掛 task/step＋node drawer）。
- **U1** UI refinement：RunDetail 閱讀序微調（指令 §5.2 六層序 vs 現六區=對照表，只改有據處）、5 視口含 360px、截圖覆核。
- **F1** 驗證＋交付報告（指令 §7 十一點）＋雙席終審。

並行規則：H1∥N1（argus/ vs web/+docs）；K1 derivation∥H2；W1 需 H2＋K1 併合後（同檔 SuperpowersWorkflow）。

## 2. 紅線／契約觸點預估

- events/collector/storage：零動（無新事件種——本版全靠既有事實）。
- openapi：僅 additive 可選欄位（RunDetail tasks/rework 投影）＋RE-PIN 慣例。
- semantic-pipeline：僅 append 新節（§16 task/rework 衍生法）。
- ROADMAP：v0.0.9 節（範圍＝指令書五群組逐字映射＋驗收）；v-next register＝唯一登記處照舊。

## 3. 批准邊界（指令 §0/§7 重述）

不翻旗、不 tag、不 merge、不自批。完成＝交付報告＋等 Roy。
