# ADR-0003 — methodology 欄位開放化、stage_marker 事實流角色退場、Activity Taxonomy 定位

Status: Accepted（v0.0.2.1 刀1 已實施——openapi 修訂與 contracts/ 兩新檔落地，2026-11-30）
Date: 2026-11-30

## Context

- openapi 查詢面把 `methodology` 鎖成封閉枚舉 `[superpowers, unrecognized]`
  （`contracts/argus.openapi.yaml` L610、L652），`trace.py:66` 同——直接
  讓 v0.0.5 自己的驗收「新增方法論不改 Core」不可能成立。
- 核心 Stage 詞彙 `plan_task/review/gate`（`trace.py:51`、openapi
  `StageMarkerPayload.stage_kind` L380、`RunDetail.stages[].kind` L664）
  是 superpowers 專有名詞，且 `gate` 全 repo 無人賦值
  （reader 恆 `kind="other"`，`argus/runtimes/hermes.py:375,482`）。
- Activity Taxonomy（標準化軟體開發活動）在 v0.0.2 契約中零承載：
  `tool_call`/`tool_result` 只有 `name/args_excerpt/ok`。

## Decision

1. `methodology` 投影欄位改為**開放字串**：值域＝已註冊 adapter id ∪
   `unrecognized`；既有兩個值語義不變（向後相容，僅放寬不收緊）。
2. `stage_marker` **kind 保留在 EventKind 枚舉**（append-only 契約不動欄位
   清單；v0.0.2 examples/tests 零破壞），但**事實流用途退場**：此 kind
   只可由來源/runtime 明確發出的階段邊界使用；方法論注入的階段邊界改由
   解釋記錄承載（ADR-0001）。description 按此重寫。
3. 核心模型不再新增任何方法論專用階段名；`trace.py Stage.kind` 的
   superpowers 詞彙遷移屬實作改造，排 v0.0.3（本 ADR 只定方向，
   遷移需附相容說明）。
4. **Activity Taxonomy 放 contracts 新檔**（`contracts/activity-taxonomy.md`，
   v0.0.2.1 產出）：標準活動詞彙＋tool_call→活動映射的**存放位置**；映射
   規則是 per-adapter 資料，不進 core schema。
5. Adapter 註冊表新增**顯示剖面（presentation profile）**宣告欄：階段詞彙、
   標籤、視圖提示；`unrecognized` 固定走一般 Run/Event 視圖。本 ADR 只
   定義欄位存在，UI 實分叉排 v0.0.3/v0.0.5。

## Alternatives

- 每新增方法論就改 schema 枚舉——違反 Extensible/Methodology-Agnostic，否決。
- 直接刪除 `stage_marker` kind——破壞 v0.0.2 已批契約的 append-only 承諾
  （不移除既有欄位/值，校準指令 §6），否決。

## Consequences

- v0.0.2.1 需更新 `tests/test_contracts.py` lint（methodology 開放值、
  stage_marker description）；142 測試基線其餘不動。
- Dashboard 可據 profile 欄渲染，不需讀 core 以外的 runtime 資訊。
