# Argus Activity Taxonomy — 標準活動詞彙 v1（v0.0.2.1 刀1）

> 基準文件：`contracts/argus.openapi.yaml`（`ToolCallPayload`、`CanonicalEvent`）、
> `contracts/storage-policy.md`（derived store 可重建定位）、`contracts/semantic-pipeline.md`
> §Dev-Activity（本檔詞彙是其 UNKNOWN 判定的輸入）；決策依據：
> `docs/adr/0003-open-methodology-field-and-taxonomy-placement.md` 裁決 4。
> 本檔是活動詞彙與 tool→活動映射規格的**唯一權威**——別檔只引用本檔章節錨
> （§Vocabulary、§Mapping、§Index、§Version），映射**資料**（哪個 tool 算哪類）是
> per-runtime 檔案，不在本檔維護。
> spec-only：activity_index 的實作歸 v0.0.3。

## 1. §Vocabulary — 十類詞表（v1）

標準化軟體開發活動詞彙 **MUST** 恰好為以下十類（大寫名詞為規範值）。
這是觀察面的活動分類法，**不是**方法論專有名詞——任何類別名不得來自單一
adapter 的階段詞彙（ADR-0001 規則 1 的延伸）：

| 類別 | 語義 |
|---|---|
| `READ` | 讀取既有內容：讀檔、grep、检索、看 transcript/diff |
| `WRITE` | 改變內容：建立/編輯/patch 檔、寫設定 |
| `EXECUTE` | 執行指令：shell 命令、build、腳本（非以驗證為目的） |
| `TEST` | 以驗證為目的的執行：跑測試、lint、型別檢查 |
| `VCS` | 版本控制操作：commit、branch、merge、PR/MR 生命週期 |
| `SPAWN` | 派出子代理/worker：delegate、subagent、worker spawn |
| `REVIEW` | 審查：code review、spec review、給/收審查回饋 |
| `COMMUNICATE` | 對人/對系統溝通：回使用者訊息、通知、發訊息 |
| `META` | 觀察與自我管理活動本身：排程、memo/skill 記錄、管線中轉 |
| `UNKNOWN` | 未分類——**預設值**，見 §Mapping 鐵律 |

- 十類是封閉詞表：新增類別＝版本升級（§Version `v2`），**MUST NOT** 就地擴充。
- `UNKNOWN` **MUST** 是映射失敗時唯一可能的值；`UNKNOWN` 不是活動類別的斷言，
  是「來源語義不足以分類」的誠實記錄。

## 2. §Mapping — tool→活動映射的存放位置與鐵律

- 映射規則 **MUST** 存為 **per-runtime 資料檔**，位置
  `argus/backend/normalizers/maps/<runtime>.toml`（例：`maps/hermes.toml`）。
  映射規則 **MUST NOT** 進 core schema 或本檔（ADR-0003 裁決 4：core 不收藏
  runtime/方法論專屬資料）。
- 檔內語法：`[tool]` 段，鍵＝runtime 原生 tool 名（原樣字串），值＝§Vocabulary
  類別名：

  ```toml
  [tool]
  read_file = "READ"
  patch = "WRITE"
  terminal = "EXECUTE"
  ```

- **UNKNOWN 鐵律：未列出的 tool 一律 `UNKNOWN`——MUST NOT 以名稱相似性、
  猜測或預設規則歸類。**缺席不造值（鐵律 2）在活動面的表述：一個沒見過的
  tool 叫什麼不重要，聲稱它做了什麼才重要。
- 映射輸入 **MUST** 只用 canonical 事件已有的事實（`ToolCallPayload.name`）；
  **MUST NOT** 因映射需要而給 CanonicalEvent 新增欄位。
- 映射失敗（缺檔、非法類別值）的處置等同未列出：該 event 記 `UNKNOWN`，
  服務 **MUST NOT** 中斷——分類是增強，不是前提。

## 3. §Index — activity_index 條目 shape

activity_index 是 canonical 的衍生物（可從 raw 重放重建，storage-policy §3/§4 同款
定位），每條列 **MUST** 恰好為：

| 欄 | 語義 |
|---|---|
| `event_id` | 被分類的 canonical 事件 id（冪等鍵，reliability-spec §ID 同源） |
| `category` | 十類之一（§Vocabulary）——本列的分類判定 |
| `activity` | 來源活動名，原樣保留（例：命中的 tool 名）；**MUST NOT** 因分類而被改寫或丟棄 |
| `mapping_version` | 產生本列時套用的映射表版本（§Version） |

- dev_activity 的推導（semantic-pipeline §Dev-Activity）**MUST** 只讀本索引的
  `category` 欄，不得回掃事件原文重猜。
- 同 `event_id` 重複指派 **MUST** 依冪等語義處理（同內容 = duplicate 零改寫）。

## 4. §Version — mapping_version 字串規則

- 值形如 `<runtime>-v<N>`（例：`hermes-v1`）；`N` 隨該 runtime 映射檔的內容變更遞增。
- 每條 activity_index 列 **MUST** 記錄當下的 `mapping_version`——重建後可判斷哪些列
  出自舊表。升版 **MUST** 由重放重建索引，**MUST NOT** 原地改寫已存的列。
- 詞表本體的破壞性變更（加/刪類別）另立 `v2` 詞表版本並在此檔登記，屬新 ADR 範圍
  （ADR-0004 裁決 4 的並存契約紀律）。

## 5. 交叉引用點

| 文件 / 位置 | 引用本檔章節 |
|---|---|
| `contracts/semantic-pipeline.md` §Dev-Activity | §Index（非 UNKNOWN 判定）、§Vocabulary（UNKNOWN 語義） |
| `argus/backend/normalizers/maps/hermes.toml`（v0.0.3 資料檔） | §Mapping |
| `argus/backend/normalizers/hermes.py` 的 canonicalize（v0.0.3） | §Index、§Version |
