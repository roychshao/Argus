# Argus Reliability Spec — ID / 冪等 / 順序 / 重試 / Offline Buffer（v0.0.2 刀4）

> 基準文件：`contracts/argus.openapi.yaml`（`event_id`、`seq`、`IngestRequest`/`IngestResponse`）、
> `contracts/storage-policy.md`（`raw_id`/`dataset_id` 規則）、`contracts/integration-contract.md`
> （Integrator 側義務）。本檔是可靠性條文的**唯一權威**——別檔只引用本檔章节锚
> （§ID、§Idempotency、§Ordering、§Retry、§Offline Buffer、§Assignment Matrix），不另立條款。
> 實作歸 v0.0.3（ROADMAP v3：本版只有規格，零程式碼）；到時以本檔為驗收基準。

## 1. §ID — event_id 的生命週期

- `event_id` **MUST** 是 UUIDv7，佈局以 `argus/events.py::new_event_id()` 實作為準，逐字引用：
  「stdlib UUIDv7 (RFC 9562 layout: 48-bit unix_ts_ms | 4-bit ver=7 | 12-bit rand_a |
  2-bit var=10 | 62-bit rand_b), uuid6-style assembly」；rand_a 承載 per-process
  sub-sequence，同毫秒連發仍保字典序單調。理由：去重索引與 buffer 排空順序都
  依賴 id 的時間可排序性。
- `event_id` **MUST** 由產生端（見 §Assignment Matrix）一次生成、終身不變——跨重試、
  跨 offline buffer 駐留、跨拆分重送，同一事件永遠同一個 id。
- 重試 **MUST NOT** 換 ID。換 ID 等於把同一事實當兩條新事件存入，冪等鍵（§Idempotency）
  的存在前提即此條。

## 2. §Idempotency — 去重發生在 Raw Store

- Raw Store **MUST** 對 `event_id` 維護唯一索引（storage-policy §3）。理由：transport
  層的 at-least-once（§Offline Buffer）不可避免，「重複抵達」唯一誠實的歸處是冪等鍵，
  不是假裝它不會發生。
- 重複投遞（同 id、同內容）**MUST** 在 200 的 `IngestResponse.results[]` 內報
  `disposition: "duplicate"`——不是錯誤，canonical 不得因此改寫。
- 同 id、不同內容 **MUST** 報 `rejected` + `reason: "id-conflict"`，且已存的 canonical
  事件 **MUST NOT** 變動（先到的為事實）；integrator **MUST** 停止重發該事件並記錄
  dead-letter（§Retry）。無限重發 id-conflict 是 bug，不是策略。

## 3. §Ordering — seq 與 gap 誠實條

- 排序鍵為 `(run_id, seq)`；同一 run 內 `seq`（integer ≥ 0）**MUST** 單調且唯一——
  它是 deterministic replay 讀法（`GET /api/v1/runs/{run_id}/events` 依 seq 升序）的
  唯一排序依據。
- `seq` **MUST** 由 Normalizer 在事件入 canonical store 時指派；integrator 只在來源
  自带序列時才帶 seq。來源無序時依 `occurred_at` 指派，同毫秒以 `event_id` 字典序
  决胜（kickoff 鐵律原樣引用：「來源無序時由 Normalizer 依 occurred_at+event_id 指定」）。
- 亂序到達 **MUST** 被容忍：寫入順序不約束讀取順序，投影端永遠按 `seq` 讀。
- `seq` 跳號（洞）**MUST** 由投影顯式標記 gap，**MUST NOT** 補造假事件填洞——
  造事件即鐵律 2（缺席欄不造值）的變相違反，誠實的洞勝過假的完整。

## 4. §Retry — 退避與 dead-letter

- integrator 重試 **MUST** 用指數退避：base 1s、cap 60s、full jitter；**MUST** 無限
  重試（在 buffer 排空語義下，事件只經 dead-letter 而死，不因 attempts 耗盡而死）。
  理由：jitter 防大批 integrator 同時恢復、齊步轟炸 backend 的同步化失敗。
- 429、5xx、逾時 **MUST** 重試；其餘 4xx（408/429 除外）**MUST NOT** 重試——4xx 的
  語義是「相同內容重送必然同樣下場」，**MUST** 進 dead-letter 記錄留待人處理。
- 超批次上限（413 `batch-too-large`，≤500 events / ≤4 MB，integration-contract §2）
  **MUST** 拆分重送，**MUST NOT** 丟棄任何事件。

## 5. §Offline Buffer — 斷線時的發送端自救

- 連不上 backend 時 integrator **MUST** 寫入本地 append-only buffer（路徑由
  integrator 自管，backend **MUST NOT** 知悉其存在）。理由：「斷線不丟資料」是發送端
  義務（ROADMAP 原則 5），不是後端的儲存責任。
- 排空順序 **MUST** 為 `occurred_at, event_id`（升序）——與 §Ordering 的决胜規則一致，
  保證離線補送的時序與線上旁觀者看到的時序相同。
- 效果 **MUST** 按「at-least-once（buffer + §Retry）× ingestion idempotency（§Idempotency）
  = exactly-once」理解：兩層各守一半，任何一層 **MUST NOT** 假設另一層代勞。
- buffer 存在與否 **MUST NOT** 影響 `GET /api/v1/instance` 可達性：判活測的是
  backend 自身健康，不是發送端的佇列深度。

## 6. §Assignment Matrix — 兩條路各自誰產生什麼

| 路徑 | `event_id` | `seq` | `dataset_id` | `raw_id` |
|---|---|---|---|---|
| Live（`origin: "live"`） | integrator（產生端）以 `new_event_id()` 發號 | Normalizer 入庫時指派（§Ordering） | 常數 `live`（storage-policy §2） | ingestion 派生：`raw://live/<event_id>` |
| Historical Import（`origin: "historical_import"`） | **importer 產生**（每事件一個 UUIDv7） | Normalizer 入庫時指派（§Ordering） | **importer 每次 import 產生一個 UUIDv7**（storage-policy §2） | ingestion 派生：`raw://<dataset_id>/<event_id>` |

- importer **MUST** 自產 `event_id`（矩陣列為準）；ingestion 端補發（openapi
  `POST /ingest` description 的 leniency 路徑）僅留給確實無力發號的發送端——
  這是**寬容條款不是常規路徑**，id 一旦偏離產生當下，§ID 的時間可排序性即告失效。
- `dataset_id` 與 `raw_id` 兩列的**規則與派生** **MUST** 由 ingestion 側定稿：canonical ↔ raw 以
  **同一個 UUID** 一一配對（storage-policy §1，回溯命脈），`raw_id` 一律由 ingestion 依
  `raw://<dataset_id>/<event_id>` 派生；`dataset_id` 的**值**則由 importer 依
  storage-policy §2 定義的語法產生（每次 import 一個 UUIDv7）——「由 ingestion 側定稿」指的是
  語法與派生規則，不是值本身。發送端 **MUST NOT** 自創語法，亦 **MUST NOT** 在請求裡直接
  攜帶這兩個欄位。
- **status 完備性（Task 2 review 結清，綁所有含 status 的 payload 與投影）**：
  Normalizer 輸出的 canonical event，其 `RunStatusPayload` / `WorkerStatusPayload`
  **MUST** 恒帶 `status` 欄——證據缺失時 **MUST** 輸出 `unknown`，
  **MUST NOT** 省略該欄，**MUST NOT** 預設 `done`（鐵律 1 的投影端表述：
  缺席的 status 欄比 `unknown` 更壞，因為它邀請下游自造預設值）。

### 驗證依據（README「§ Still UNVERIFIED — closed in v0.0.2」及其後的 Deferred to v0.0.3 條）

- **Live 列是 contract-only**：live 路徑本版無實作（`CanonicalEventNormalizer` 的
  live 實作在 v0.0.3；SSE 未定義、`capabilities.live_stream` 釘死 false），矩陣的
  live 發號分工尚無任何真實執行可背书。
- **Historical 列是唯一跑過真實資料的方向**：v0.0.1 的 Hermes reader 直讀 state.db
  屬旁路讀取，未經 /ingest——「importer 產生 event_id + dataset_id」是對 v0.0.3
  導入器的設計前瞻，不是現況描述。
- status 詞彙中 `failed` / `interrupted` / `timed_out` 從未在真實資料出現過
  （README 條 1）；本檔的 status 完備性條款（§Assignment Matrix 末條）即針對
  該空白設防，v0.0.3 對帳時以真實 transcripts 驗收。
- pending 行級檢查與 goal 500 字元截斷（README 條 2/3）屬 Hermes Normalizer
  已知限制，歸 integration-contract §4，不在本檔設條款。

## 7. 交叉引用點

| openapi / md 位置 | 引用本檔章節 |
|---|---|
| `POST /ingest` 400 description | §ID（event_id 結構必填裁定）＋ integration-contract §1 |
| `POST /ingest` 500 description | §Retry |
| `CanonicalEvent.event_id` description | §ID |
| `CanonicalEvent.seq` description | §Ordering |
| `RunStatusPayload` / `WorkerStatusPayload` description | §Assignment Matrix（status 完備性） |
| integration-contract §2 MUST 清單 | §Idempotency、§Retry、§Offline Buffer |
