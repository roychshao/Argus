# Argus Semantic Pipeline — 解釋記錄 / 證據 / revision 鏈（v0.0.2.1 刀1）

> 基準文件：`contracts/argus.openapi.yaml`（`CanonicalEvent`、`EventSource.raw_ref`、
> `InterpretationRecord`/`InterpretationResponse`）、`contracts/storage-policy.md`
> （§1 raw↔canonical 同 UUID 配對、§3 derived 定位）、`contracts/reliability-spec.md`
> （§Idempotency 的重算等價性前提）；決策依據：`docs/adr/0001-interpretation-layer-separation.md`、
> `docs/adr/0002-deterministic-methodology-resolution.md`、`docs/adr/0003-open-methodology-field-and-taxonomy-placement.md`。
> 本檔是解釋管線（Detection / Resolution / 解釋記錄 / revision / dev_activity / declared 通道）
> 條文的**唯一權威**——別檔只引用本檔章節錨（§Record、§Evidence、§Resolution、§Full-Text、
> §Declared、§Revision、§Dev-Activity、§Store），不另立條款。
> spec-only：實作歸 v0.0.3（ROADMAP v3；本刀零程式碼）。

## 1. §Record — 解釋記錄的欄位表

Interpretation Store 的每條記錄 **MUST** 恰好帶下列欄位（ADR-0001 欄位表，v0.0.2.1
定稿其持久形態）：

| 欄 | 語義 |
|---|---|
| `interpretation_id` | 記錄主鍵——UUIDv7（`argus/events.py::new_event_id()` 同款佈局，reliability-spec §ID） |
| `run_id` | 被解釋的 run |
| `methodology` | adapter id 或 `null`（→ 投影為 `unrecognized`） |
| `dev_activity` | `boolean \| null`——本 run 是否觀察到開發活動（§Dev-Activity 的定義） |
| `evidence[]` | `{type, ref, value}`——type ∈ `fingerprint \| declared`（ADR-0002）；ref 指回 canonical event 或宣告來源 |
| `supersedes` | 上一版解釋記錄 id——辨識歷程鏈 |
| `produced_by` | 產生本記錄的 component（normalizer / adapter / user-declaration） |
| `created_at` | UTC wall clock，記錄產生的時刻 |

- 解釋記錄 **MUST NOT** 帶表外欄位（`additionalProperties: false`，openapi
  `InterpretationRecord`）。
- 解釋記錄是**衍生物**：可從 canonical（必要時經 `raw_ref` 取全文，§Full-Text）重算，
  與 Canonical Store 同享 storage-policy §4 的「可回收、可重建」定位（ADR-0001 規則 2）。
- CanonicalEvent 事實流 **MUST** 保持零解釋內涵：事件欄位與枚舉 **MUST NOT** 新增
  方法論專有名詞（ADR-0001 規則 1）。

## 2. §Evidence — 證據只有兩種型別

一個 run 被標定方法論，**MUST** 只有以下兩種決定性證據（ADR-0002 裁決 1），每條
`evidence[]` 條目為 `{type, ref, value}`：

| type | ref | value | 語義 |
|---|---|---|---|
| `fingerprint` | 命中所在的 canonical `event_id` | 命中的 marker 字串 | adapter 自訂的決定性標記；目前指紋表唯一條目 `superpowers`，regex `superpowers:[A-Za-z0-9][A-Za-z0-9._-]*`（與 `argus/adapters/superpowers.py` 同字串） |
| `declared` | `config://declared` | 使用者宣告的方法論名 | integrator 設定層的宣告（§Declared） |

- **MUST NOT** 實作任何 confidence 分數——規則加分制與統計模型皆排除（ADR-0002 裁決 3）：
  解釋記錄只帶證據類型與出處，「有幾分像」不是 Argus 該發明的語義。
- 證據 **MUST** 支持 Workflow Resolution（身分辨識），**MUST NOT** 構成任何 compliance
  判定（ADR-0002 裁決 5）；「載入/宣告 skill」≠「遵循該方法論」。

## 3. §Resolution — 投影值域與無命中語義

- `methodology` 投影欄為**開放字串**（ADR-0003 裁決 1）：值域＝已註冊 adapter id ∪
  `unrecognized`；既有兩個值語義不變（向後相容，僅放寬不收緊）。
- 全部證據 miss → 單一值 **`unrecognized`**（單一名詞，不另設 `custom`——ADR-0002 裁決 2）。
- 宣告了本安裝無 adapter 對應的方法論名：投影仍 **MUST** 為 `unrecognized`，但宣告值
  與出處 **MUST** 完整保留在解釋記錄 `evidence[]`——資料不丟、不誤標。
- `unrecognized` 的 run **MUST** 走一般 Run/Event 視圖（ROADMAP 原則 9）。

## 4. §Full-Text — 判測不得只依賴截斷文字

- fingerprint 匹配 **MUST** 能取得完整文字：經 canonical 事件 `source.raw_ref` 回查
  raw store（storage-policy §1 的一跳直達）。
- fingerprint 掃描 **MUST NOT** 只依賴 canonical 側截斷 excerpt——現行 goal 500 字元
  截斷（`argus/runtimes/hermes.py:470`，integration-contract §4 已登記）為已知誤判源：
  marker 落在第 500 字元之後即錯標 `unrecognized`。實作修正列 v0.0.3（同一欠帳）。
- raw 側 **MUST NOT** 有任何承載於 canonical excerpt 的替代判測捷徑：能回答「為何這般
  判定」的只有 raw 全文與證據條目。

## 5. §Declared — 宣告通道

- 宣告通道為 `$ARGUS_DATA/declared.toml`，語法（TOML，stdlib `tomllib` 可讀）：

  ```toml
  [runtime]
  hermes = "superpowers"        # 鍵 = runtime id，值 = 方法論名

  [dataset]
  "<dataset_id>" = "superpowers" # 鍵 = storage-policy §2 的 dataset_id，值 = 方法論名
  ```

- 段 `[runtime]` / `[dataset]`，值一律為方法論名字串；`[dataset]` 命中 **MUST** 優先於
  `[runtime]`（較精確的宣告覆蓋較广的宣告）。
- 一個 run 對應到 `[dataset]` 鍵的方式：取其 raw／canonical 列所帶的 `dataset_id`
  （canonical 經 `source.raw_ref` 配對，storage-policy §1/§2）。
- 缺檔／缺段 = 無宣告（空集合），**MUST NOT** 因缺檔報錯——宣告是可選增強，不是前提。
- 命中宣告時 **MUST** 產出 evidence `{type: "declared", ref: "config://declared", value: <name>}`
  （§Evidence 表）。

## 6. §Revision — 改判只 append，永不原地改

- 改判 **MUST** ＝ append 新記錄＋`supersedes` 指向上一版記錄 id，**MUST NOT** 原地覆蓋
  （ADR-0001 規則 3）；首版記錄 `supersedes` 為 `null`。
- 一個 `run_id` 的 `latest`（`supersedes` 鏈末端）**MUST** 恰好一條；全部歷史版本
  **MUST** 可查（`GET /api/v1/runs/{run_id}/interpretation` 的 `{current, history}`，
  `history` 依 `created_at` 升序）。
- 重放整條事件流 **MUST** 可復現每一次判定及其依據——先判 `unrecognized`、後取得明確
  證據改判，兩版本都在鏈上（ADR-0001 Context 的要求，v0.0.3 驗收同款）。
- 冪等：以相同輸入重跑判測，若結果與 latest 記錄的 `methodology` 與 `dev_activity`
  皆相同 → **MUST NOT** append（識別性重算不是改判）。

## 7. §Dev-Activity — 非開發 run 的標註

- 每條解釋記錄帶 `dev_activity: boolean | null`，語義：

  | 條件 | 值 | 呈現 |
  |---|---|---|
  | activity_index 有 ≥1 個非 UNKNOWN 活動（`category ≠ UNKNOWN`） | `true` | 如常 |
  | activity_index 有列但全為 UNKNOWN | `false` | UI 標「未觀察到開發活動」 |
  | activity_index 無任何列（資料不足） | `null` | 不標（缺席不造值，鐵律 2） |

- `dev_activity` 在 `RunSummary` / `RunDetail` 為 **optional 新增欄**——已存回應可無此欄，
  消費者 **MUST** 容忍缺席。
- 標註是呈現資訊不是分類判定：非開發 run **MUST** 照常顯示，資料不消失、不誤分類
  （ADR-0002 Consequences，Roy 裁示）。活動詞表與索引條目 shape 見
  `contracts/activity-taxonomy.md`。

## 8. §Store — Interpretation Store 的定位

- v0.0.3 backend 儲存 **MUST** 將 Interpretation Store 與 Canonical Store 分離存放
  （ADR-0001 Decision），條目即 §Record 的欄位表。
- 方法論注入的階段邊界 **MUST** 由解釋記錄承載，**MUST NOT** 寫回事實流——
  `stage_marker` kind 僅供來源/runtime 明確發出的事實性階段邊界使用
  （ADR-0003 裁決 2；openapi `StageMarkerPayload` description 同調）。
- adapter 職責 **MUST** 收窄為「canonical events（必要時經 raw 全文）→ 解釋記錄」的純函數；
  **MUST NOT** 回寫事實流事件或 run 欄位（ADR-0001 規則 4）。
- 契約版本協商：消費端投遞/解讀前 **MUST** 先讀 `GET /api/v1/instance` 的
  `capabilities`，依 `contract_version` 決定行為（ADR-0004 裁決 2）。

## 9. 交叉引用點

| 文件 / 位置 | 引用本檔章節 |
|---|---|
| openapi `InterpretationRecord` description | §Record |
| openapi `RunSummary.methodology` / `RunDetail.methodology`（開放字串） | §Resolution |
| openapi `RunSummary.dev_activity` / `RunDetail.dev_activity` | §Dev-Activity |
| openapi `StageMarkerPayload` description | §Store（stage_marker 事實流退場） |
| openapi `GET /api/v1/runs/{run_id}/interpretation` | §Record、§Revision |
| `contracts/activity-taxonomy.md` | §Dev-Activity（UNKNOWN 判定輸入） |
| `argus/backend/interpretation.py`（v0.0.3 實作） | 本檔全文為驗收基準 |
