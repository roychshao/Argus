# Argus v0.0.4 設計 — Extensibility Hardening（OWNER 改道版）＋統計面

日期 2026-12-02（版本日 12/01 指令）｜基線 branch `v0.0.4` 自 `9775bc7`（v0.0.3.2 已交，299/256 綠）
指令：Roy「開始實作 v0.0.4；只有 hermes 但用好的 design pattern 易擴充；欠帳收掉；統計卡要有，沒資料用假資料（建完整假資料庫）」

## 1. 擴充設計模式（T1）— 現況盤點後的最小正確形狀

現況已是「註冊表友善」的雛形：normalizers 目錄逐 runtime 一檔、`maps/*.toml` 逐 runtime 一表、`FINGERPRINTS` 是 dict、`adapters/` 逐方法論一檔。**缺的是把它們收進顯式的 Registry 介面＋用測試把「加 runtime＝加檔不改核心」釘成契約。**

採用的 pattern（全部保守、現況可容納）：
- **Strategy＋Registry（顯名化）**：`RuntimeRegistry`＝runtime_id → {integration reader, normalizer fn, activity map, fingerprints} 的單一註冊點；今日註冊表內容只有一條 `hermes`（行為零變）。散在各模組的「查 runtime 名字」分支全部收攏到 registry lookup。
- **Template Method 不用**（管線各段職責已由 contracts 凍結，registry 就夠，別多一層）。
- **依賴方向鐵律**（既有）：core 只認 registry 介面；runtime 模組只准 import core 的 protocol，不准反向。加一支 lint test 掃 import 方向。
- **擴充證明（ Definition of Done 級）**：throwaway fixture `demo_runtime`（僅測試目錄，不入 src/產品）走完整條：ingest→normalize→classify→detect→resolve→API 可查；此測試 GREEN 的同時 `git diff argus/backend/storage.py argus/backend/app.py` 必須為空——「加 runtime 零核心 diff」由 CI 證明而非文件承諾。runbook `docs/runtime-integration-guide.md` 同步產出。

## 2. 欠帳：iter_raw 鎖持有有界化（T2）

v0.0.3.2 遺留：大庫 import 時 raw 掃描在鎖下一口氣快照。改：游標分塊（keyset on rowid，chunk=2000），每塊取鎖→快照→放鎖→處理；正確性靠「同一事务內 rowid 單調＋import 冪等」不靠長鎖。併發測試加一條「大 import 期間讀取延遲 < 閾值」的界（量測斷言，非 sleep 猜）。

## 3. 統計端點（T3）— 真實聚合

`GET /api/v1/stats`（契約 **additive** 修正案，依 capabilities 協商 ADR-0004，schema 入 openapi）：
```
totals: {runs: n, by_status: {done|running|failed: n}}      ← canonical+run 狀態投影
by_methodology: {superpowers: n, declared:<id>: n, unrecognized: n}  ← interpretation latest 鏈
duration: {avg_ms, p50_ms, count}                            ← 僅有始有終的 run 計入；count 露出分母
window: {since, until}                                        ← 全時段=当前快照；未來才加 filter 參數
synthetic_datasets: [dataset_id…]                             ← 本庫含合成來源的清單（誠實欄位，非必須欄：有就列）
```
聚合純讀投影（經既有鎖路徑），不新增表——避免 schema 變動（本版本 NOT 動 storage schema）。
> **§3 修正案（R-T3-1，覆核裁決 12/02）**：`by_status` 實際為**四桶** done/running/failed/**unknown**——trace 狀態投影本有第四值，三桶寫法是速記；四桶才守住 sum==runs 誠實律。openapi description 已自declare。
Contract 變更分析：新端點＋新 schema = additive、舊客戶端無感；照 T6a 先例走「OWNER 已批准」註記。

## 4. 示範資料庫（T4）＋統計卡 UI

- `python -m argus.demo seed <dir>`：產生結構合法的**假 Hermes home**（多 run、含 superpowers 指紋事件、成功/失敗/進行中/非開發/跨方法論宣告各形態、時間戳遍歷 30 天）→ 經 CLI 正門 import 入庫。每事件 provenance 指向 demo 檔路徑——**資料可展開查到它是合成的**（誠實底線）。
- Demo run 的 dataset_id 以 `demo:` 前綴；stats 的 `synthetic_datasets` 欄位＋UI「示範資料」橫幅由**端點資料驅動**（不是硬編）。
- Runs 頁統計卡（v0.0.3.2 F1 解禁）：Total／各狀態計數／平均時長（含分母露出）／方法論分布——全部由 /stats 支撐；API 缺欄→卡顯示 Not available（沿用紀律）。
- 窄屏摺疊：卡排兩列；1280 單列四張。

## 5. 收尾（T5）

responsive/回歸（沿用 e2e 腳本扩 stats 步）、ROADMAP 翻牌、CHANGELOG、tag v0.0.4。GX10/Docker 仍 NOT RUN（除 Roy host 跑了 checklist）。

## 6. 風險與開放旗

- F1：真後端在「只有真資料」時 stats 全 0 → 卡顯示 0 是誠實結果；「示範資料」橫幅只在 synthetic_datasets 非空時出現。**若你要「開箱即有漂亮數字」＝預設 seed demo（改預設啟動行為），需你明確點頭——預設：不自動 seed，用一行指令手動。**
- F2：`demo:` 前綴的 dataset_id 是否進 Event Protocol 保留字域——屬新契約語意，T3 以 metadata 欄承載不動 schema。
- F3：T1 重構範圍若掃出 app.py 內散落 runtime 分支超出預期 → 該處保留、記债 v0.0.5，不強行收（防過度工程）。
