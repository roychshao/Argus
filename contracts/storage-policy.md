# Argus Storage Policy — Raw Store / Canonical Store（v0.0.2 刀1b）

> 基準文件：`contracts/argus.openapi.yaml`（CanonicalEvent、RawEvent）、
> `argus/events.py`（物化 dataclass 與 `new_event_id()`）。
> Kickoff 2026-11-30 決議之保存策略條文；修改本檔需 Roy 確認。

## 1. Raw Event Store（append-only）

- **Append-only**：raw 列寫入後永不改寫、永不刪除（見 §4 retention）。
- 列格式 == OpenAPI `components/schemas.RawEvent`：
  `raw_id / received_at / dataset_id / runtime / native_id / payload`。
- **`raw_id = "raw://" + dataset_id + "/" + event_id`**。
  這裡的 `event_id` 與對應 canonical event 的 `event_id` 是**同一個 UUID**：
  canonical ↔ raw 一一配對，是整個系統的回溯命脈（debug 時由 canonical
  的 `source.raw_ref` 一跳直達 raw 原檔；reparse 時由 raw 一跳重建
  canonical）。`source.raw_ref` 必填即此規則的 contract 化（鐵律 3）。
- `payload` 為來源原樣位元組/JSON，**永不重寫、永不縮寫**——canonical
  裡的 excerpt/截斷只存在於 canonical 側。

## 2. dataset_id 規則

| 來源 | dataset_id |
|---|---|
| Live（`IngestRequest.origin = "live"`） | 常數 `live` |
| Historical Import（`origin = "historical_import"`） | 每次 import 由 **importer 產生一個 UUIDv7**（用 `argus.events.new_event_id()`），該批所有 raw 列共用 |

一個 historical import 批次 = 一個 dataset = 一個可獨立重放/作廢的單位。

## 3. Canonical Store = 可完整重建的衍生物

Canonical Store 是 Raw Store 的**衍生物（derived）**，不是事實來源：

- **parser/normalizer 升級 → 重放（replay）raw 即得新 canonical**，無需
  來源端重新送數據。這是 raw 必須「原樣、完整」保存的全部理由。
- 重建時的冪等/去重依據：**去重索引 = `event_id` 唯一**。同一
  `event_id` 重複抵達：內容相同 → `duplicate`；內容不同 → `rejected`
  + `reason: "id-conflict"`（見 `IngestResponse`）。
- Canonical 列格式 == `components/schemas.CanonicalEvent`，由
  `argus/events.py` 物化；三鐵律（status 閉合詞彙、缺席欄不造值、
  `raw_ref` 必填）在 `CanonicalEvent.from_dict()` 強制。

## 4. Retention

- **Raw：永久**（permanent）。任何情況不得回收——它是重建權的唯一抵押。
- **Canonical：可回收、可重建**（reclaimable）。儲存壓力下可丟棄任一
  dataset 的 canonical 列，之後由 raw 重放補回。

## 5. §投影：canonical 六值 status → trace.py 四值 status

Review Focus 2。canonical 詞彙（`EventStatus`／`argus.events.STATUSES`，
六值）投影到 `argus/trace.py` 的 `Stage/Worker.status`（四值
`done|failed|running|unknown`）規則如下，與 `sources.py`
`_mapping.status_map` 現行行為一致：

| canonical | trace.py 四值 |
|---|---|
| `done` | `done` |
| `failed` | `failed` |
| `interrupted` | `failed` |
| `timed_out` | `failed` |
| `running` | `running` |
| `unknown` | `unknown` |
| （詞彙外的未知來源值） | `unknown`（永不落成 `done`——鐵律 1） |

**v0.0.2 範圍：本節只記錄，不改 `trace.py`**；投影邏輯由後刀（normalizer/
server 刀）實作。
