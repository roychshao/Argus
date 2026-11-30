# Argus Integration Contract（v0.0.2 刀2）

> 基準文件：`contracts/argus.openapi.yaml`（paths 與全部 schema component）、
> `contracts/storage-policy.md`（raw/canonical 保存）、
> `contracts/reliability-spec.md`（ID/冪等/順序/重試/buffer 的 SHOULD→MUST 條文，刀4 定稿）。
> 本檔管「Integrator 側的職責」——HTTP 面本身以 openapi.yaml 為準，
> 兩檔衝突時以 `argus.openapi.yaml` 為單一定義源（Roy 單一檔案裁定）；
> 本檔只加裝配義務，不加欄位。

## 1. 職責邊界（薄擷取，ROADMAP 架構原則 1）

Integrator（装在 Agent 環境的 Plugin / Hook / Adapter）的全部職責是：

```
捕（來源原生事件） → 轉（CanonicalEvent 形狀） → POST /ingest
```

- **不做儲存**：不落地 raw、不維護 canonical store、不碰 dataset——
  Raw Store / Canonical Store 全在 Ingestion Layer（Backend）一側。
- **不做正規化**：不解釋方法論、不補語義、不抹除 runtime 欄位；
  來源沒有的欄位就**缺席**（鐵律 2），不造預設值。
- 一個 integrator 只負責一個 runtime 的原生捕獲（Hermes integrator、
  Claude Code integrator……），跨 runtime 的匯流發生在 Backend，不在客户端。

`event_id` 由產生端發號——Live 由 integrator 發、Historical Import 由
importer 自產（規範路徑見 reliability-spec §Assignment Matrix）；ingestion
補發缺席的 `event_id` 是**寬容條款**，僅留給確實無力發號的發送端，非常規路徑。
一旦生成即終身不變（reliability-spec §ID）。`seq` 由 normalizer 在入
canonical store 時指派，integrator 有來源序列時才帶。

## 2. MUST 一致性清單

- integrator **MUST** 以「重發不變 `event_id`」達成 idempotency（reliability-spec §Idempotency）：重試永不換 ID；
  同 ID 同內容 → `duplicate`（200 內回報，非錯誤）；同 ID 不同內容 →
  `rejected` + `reason: "id-conflict"`，integrator **MUST** 停止重發該事件並
  記錄 dead-letter（無限重試 id-conflict = bug）。
- integrator **MUST** 把 per-event 成敗只讀自 `IngestResponse.results[]`，
  **MUST NOT** 把 `rejected` 當傳輸層失敗處理（4xx/5xx 才是，見 openapi
  `POST /ingest` description）。
- 離線時 integrator **MUST** 進 append-only offline buffer，按
  `contracts/reliability-spec.md` §Offline Buffer 排空（順序
  `occurred_at, event_id`）；at-least-once × ingestion idempotency
  = exactly-once 效果。buffer 存在與否不影響 `GET /api/v1/instance` 可達性。
- 重試 **MUST** 依 reliability-spec §Retry：指數退避 base 1s、cap 60s、
  full jitter；429/5xx/超時必重試，4xx（除 408/429）不重試。
- 批次上限 **MUST** 在客户側自律：單批 ≤500 events 且 ≤4 MB；超限整批被
  413 `batch-too-large` 打回（整批拒絕、無部分寫入），**MUST** 拆分重送，
  **MUST NOT** 丟棄任何事件。
- replay / 歷史導入 **MUST** 走同一條 `POST /ingest`，以
  `IngestRequest.origin = "historical_import"` 標記批次層來源——不設旁路、
  不直接塞 store；每批由 importer 產生一個 UUIDv7 `dataset_id`
  （storage-policy §2）。
- integrator 產出的每個 canonical event，其 `source.raw_ref` **MUST** 為
  `raw://<dataset_id>/<event_id>`（storage-policy §1 的 contract 化；
  `tests/test_contracts.py` 對所有 canonical examples 常駐 lint）。

## 3. Datasource Registry 的所在地

Registry（Name / Endpoint / Connection type / Auth / Status）是
Datasource-driven Dashboard 的**本地狀態**，**不是** backend endpoint；
backend 只暴露 `GET /api/v1/instance` 作為 Registry「測試連線」的端點。
一個 Dashboard 可連多個 Argus Instance（本機/LAN/遠端），每個連線的判活
依該 endpoint 回應的 `api_version` 與 `capabilities`。

本版 `capabilities.live_stream` 釘死 `false`：SSE `/api/v1/stream` 在
v0.0.2 **不定義**（游標分頁讀 `/api/v1/runs/{run_id}/events` 是唯一
incremental 讀法），v0.0.3 啟用時才翻 true。

## 4. Known limitations（結清 README §Still UNVERIFIED 遺留兩條）

以下兩條自 v0.0.1.1 遺留，本版裁定歸屬：登記為 **Hermes Normalizer 已知
限制，v0.0.3 對帳時處理**，不是本版契約缺口：

1. **pending 行級檢查**：assistant-branch 的 pending 判斷目前只看
   **當行**的 calls（`argus/runtimes/hermes.py:343`，v0.0.2 刀3 自 `sources.py`
   遷入）——真實 transcripts 出現 mid-session
   掉 result 行的樣本後，由 Hermes Normalizer 升級演算法結案。
2. **goal 500 字元截斷**：`argus/runtimes/hermes.py:470` 的 goal excerpt 截在 500 字元（v0.0.2 刀3 自 `sources.py:468`
   遷入），
   超過第 500 字元的方法論 marker 會逃過偵測。canonical 側承載
   `WorkerSpawnedPayload.goal_excerpt`，截斷策略在此明文登記；
   由 Hermes Normalizer 於 v0.0.3 決定是否改為 schema 級 truncation policy。

## 5. 交叉索引

| 議題 | 權威文件 |
|---|---|
| HTTP 面（paths、request/response schema、錯誤碼） | `contracts/argus.openapi.yaml` |
| raw/canonical 保存、`raw_id`/`dataset_id` 規則、status 投影 | `contracts/storage-policy.md` |
| ID/冪等/順序/重試/offline buffer | `contracts/reliability-spec.md`（刀4） |
| integrator 職責、MUST 清單、已知限制歸屬 | 本檔 |
