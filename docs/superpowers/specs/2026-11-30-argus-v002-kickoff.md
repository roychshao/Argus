# Argus v0.0.2 — Kickoff Note（工作契約,2026-11-30 定案）

> 給開 v0.0.2 的那個 session:先讀本檔 + `docs/ROADMAP.md` v3 的 v0.0.2 節。
> Roy 已確認:四刀任務切分、事件格式設計(下)、OpenAPI 選型。**未獲他確認前不 dispatch implementer 動刀 3(重構)。**

## 已拍板(2026-11-30,Roy + Hermes)

1. **不採 OTel resource/scope 三層包覆**。理由:Agent trace 是單一棵樹(run→stage→worker→event),不是多服務 span 圖;OTel 分層為「一堆 service 發出 telemetry」設計,我們的 tree-reference 欄位直接編碼同一資訊,包覆只加間接層。仍借鑑:append-only event 流、raw/canonical 兩段式管線、semconv 式的欄位命名紀律。
2. **API contract 格式 = OpenAPI**(Roy 定案)。Event payload 的 JSON Schema 以 OpenAPI `components/schemas` 內嵌,單一文件格式,不二分。
3. **四刀任務切分**:
   - 刀1:Canonical Event/Trace Schema + Raw/Canonical 保存策略(其餘契約的地基)
   - 刀2:Integration Contract + Ingestion API + Datasource/Backend API(三份 HTTP 面契約一起定,防互相矛盾)
   - 刀3:Normalizer/Adapter interfaces + `sources.py`(629行)代碼歸位重構(**本版風險最高,behavior 必須零變更,動刀前先跟 Roy 再確認一次**)
   - 刀4:Event ID/Idempotency/Ordering/Retry/Offline Buffer 規格 + README § Still UNVERIFIED 四條結帳 + contract tests + release `v0.0.2`
4. Exit Criteria 不變:Roy 親批 Event Protocol 與 Ingestion API 兩份契約才算 v0.0.2 收工。

## 事件格式草案(刀1 的輸入,Roy 已看過方向)

**一個 append-only 的 CanonicalEvent,扁平結構,tree-reference 內嵌:**

| 欄 | 語義 |
|---|---|
| `event_id` | UUIDv7,由Integration端產生(idempotency 鍵) |
| `occurred_at` | UTC 牆鐘(來源有則用來源的) |
| `source` | `{runtime, native_id, native_type, raw_ref}` — provenance 四件套;`raw_ref` 指向 Raw Event Store 的原樣事件 |
| `trace` | `{run_id, stage_id?, worker_id?, parent_worker_id?}` — 樹位置,可空(未分類事件先落 run 層) |
| `seq` | 每 run 單調序號(deterministic replay 的排序鍵;來源無序時由 Normalizer 依 occurred_at+event_id 指定) |
| `kind` | 枚舉:run_started/run_status/worker_spawned/worker_status/tool_call/tool_result/artifact/message/…(刀1 定稿) |
| `payload` | kind 專屬欄位(OpenAPI components/schemas 定義) |
| `metadata` | 自由 map,僅放來源原生欄位的鏡像,不承載新語義 |

**三條鐵律**(從 v0.0.1.1 教訓直接寫進 schema):
- status 值域封閉且含 `unknown`;**任何缺證據的狀態一律 unknown,永不預設 done**(sources.py 紀律的 schema 化)。
- 來源沒有的欄位=缺席,不造預設值(語義缺失不強行映射)。
- `raw_ref` 必填:每個 canonical event 可回溯原樣事件(重解析/debug 的命脈)。

**資料流:** Integration(薄)→ POST /ingest(events[])→ Ingestion(驗證/去重/存 RawEvent)→ Normalizer(存檔的或即時)→ CanonicalEvent Store → 投影 → Trace Model(Run/Stage/Worker/Artifact)→ Query API → Dashboard。Historical Import = 同一扇 /ingest,由 Hermes Importer 讀 state.db 批量灌入(帶 replay 標記),不走旁路。

## 現成資本
- `argus/trace.py` 已是最接近 Canonical Model 的代碼;刀1 把它升級為契約的物化,非從零。
- 四條 UNVERIFIED 的路主(README 11/30 已改掛 v3 里程碑)= 刀3/刀4 的驗收素材。
