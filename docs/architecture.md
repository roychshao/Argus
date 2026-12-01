# Argus 架構文件（Architecture）

> 狀態標記：**Implemented** ✅ ／ **In Progress** 🔄（=v0.0.3.2 進行中）／ **Planned** ⏳
> 本文件與程式碼同步於 2026-12-01（v0.0.3.2 期間）。圖檔：`docs/architecture.html`（同目錄 SVG 來源）。

## 0. 三層責任一分界（先讀這個）

```
Agent 活動 ──(Collector System 的兩個成員)──> Argus Backend ──(讀取路徑)──> Dashboard
              ├─ Integration / Adapters：對接 agent framework、擷取活動
              ├─ Event Protocol：統一事件格式與識別（跨層契約，不是元件）
              └─ Delivery / Ingestion：HTTP POST /ingest 或 CLI 送進來
Dashboard 的 Datasource ＝ 「面板要從哪個 Argus Instance 讀」——與 Collector 完全無關。
```

- **Event Protocol 只有一份**：Integration 輸出、`POST /ingest` 驗證、CLI 匯入轉換—三個接觸點共用 `contracts/` 同一契約（v0.0.2 定稿的 9-kind 欄位級細節）。
- **Collector System 不是新的一層**：它就是既有 Integration（agent 側擷取/轉換/傳送）＋ Ingestion（server 側接收/驗證/入庫）兩個已實作元件的總稱。本 repo 不會、也不該新增名叫 "Collector" 的第三個元件。（術語定案 2026-12-01，取代 ROADMAP 舊句「Integration ≠ Collector」——旧句要點仍在：兩者職責不同，只是現在給它們的合取名稱叫 Collector System。）
- **HTTP `/ingest` 是 Argus Server 提供的接收端點**（契約：`contracts/argus.openapi.yaml` → `POST /ingest`）。Agent 側不持有端點；兩道門（HTTP 即時／CLI 批次）進同一個驗證與入庫模型（已定案）。
- **Datasource**：Dashboard 端的註冊表（localStorage registry + ping），決定「讀哪個 Argus Instance」與即時連線目標。多 Datasource／多 Instance 的聚合瀏覽＝**Planned（v0.0.5）**；現況 Implemented 的是「單一資料源註冊＋切換與 ping」（v0.0.3）。

## 1. Agent 側 — Integration / Adapters

| 元件 | 狀態 | 實作位置 |
|---|---|---|
| Hermes Integration（讀 session log、轉 Event Protocol、推送） | ✅ Implemented | `argus/runtimes/hermes.py`（reader body）＋ `argus/plugin_api`（推送端）；`argus/sources.py`＝相容門面，非架構層 |
| Claude Code / Codex Integration | ⏳ v0.0.4 | 適插頭式擴充架構（見下） |
| Adapter 擴充架構（每 runtime 一個 normalizer，核心零改動） | ✅ 介面已凍結於契約 | `argus/interfaces.py` `CanonicalEventNormalizer`（模組級函數，非類別——契約如此） |
| Collector Event Protocol（跨層格式契約） | ✅ Implemented（v0.0.2 定案） | `contracts/event-protocol`（語意）＋ `contracts/argus.openapi.yaml` `POST /ingest` 欄位 |

## 2. 處理管線（Processing Pipeline）

一句話原則：**Activity＝發生了什麼；Workflow＝活動如何組成流程；Methodology＝該流程符合哪種開發方法論。證據不足不得過度推論。**

| # | 階段 | 責任 | 狀態 | 位置 |
|---|---|---|---|---|
| ① | 接收驗證（Event Protocol） | schema 驗證、去重冪等、id 策略 | ✅ | `argus/backend/ingest.py` |
| ② | Runtime Normalization | 原生事件→統一格式 | ✅ Hermes 一本；🔄 翻譯器為 v0.0.4 主場 | `argus/backend/normalizers/` |
| ③ | Canonical 事件流 | 純事實、可重播 | ✅ | `storage.canonical` |
| ④ | Activity Classification | 辨識**單一活動**（讀/改/測/commit） | ✅ 詞表入契約 | normalizers＋`contracts/activity-taxonomy.md` |
| ⑤ | Workflow Detection | 辨識**多個活動組成的工作流程**（是開發活動嗎） | ✅ | `interpretation.py` scan |
| ⑥ | Workflow Resolution | 可靠辨識失敗時的誠實出口（miss→`unrecognized`，只認指紋/宣告） | ✅ ADR-0002 | `interpretation.py` |
| ⑦ | Methodology Interpretation（元件名：**Methodology Adapter**，12/01 定案與程式碼統一） | 活動↔方法論階段/轉換/合規證據 | ✅ superpowers；⏳ 其他 v0.0.5 | `adapters/superpowers.py`＋ADR-0003 |

## 3. 儲存與查詢層

- **儲存**：單檔 SQLite（WAL＋全域讀寫鎖——v0.0.3.2 T1 加固）✅ 保留，非本次範圍更動。三庫：Raw（只增）、Canonical（事實）、Interpretation（解讀，supersedes 鏈）——ADR-0001。
- **Query / Projection 層**：**已存在**＝`argus/backend/query.py`（模組級函數：run_exists/instance_info/_facts/游標編解碼…，routes 全部經它，不直接碰 SQL）。現況足夠；若未來出現「多用例共享寫入事務」再抽 class 化 Application Service——**本項只是建議，非本代工作**。

## 4. 讀取面（Dashboard 視角）

```
Browser(Dashboard) ── REST/SSE ──> Argus Instance（backend）
      │                                ^
      └─ Datasource Registry ──「讀哪個 instance」─┘（ping/capabilities 驗證契约版本）
```
Implemented：端點註冊、ping、capability 比對、單 instance 瀏覽＋切換。Planned（v0.0.5）：跨 instance 聚合檢視（Multi-Datasource）。本版本不假設已實作。

## 5. 與 ROADMAP 版本對應

v0.0.3.2 🔄（UI/併發/遮罩，範圍以 Roy 指令為準）→ v0.0.4 ⏳ 共用 Event Protocol 對新 Runtime 的驗證＋Integration Adapter 擴充架構落地（Claude Code/Codex）→ v0.0.5 ⏳ Methodology Adapter 強化＋Multi-Datasource/Multi-Instance 規劃 → v0.0.6+ ⏳ Artifact Tracking 等既有承諾不動。

## 6. 文件與現況不一致清單（本輪盤點所獲）

1. 舊術語「Integration ≠ Ingestion Collector」易誤讀成存在第三元件 Collector——已改寫為「Collector System＝兩者總稱」（本檔 §0）。
2. `argus/sources.py` 檔名暗示「source 抽象層」，實際是 v0.0.2 搬移後的相容門面（檔頭已註明；README 不提它）。
3. ROADMAP v0.0.4 段落原以「Runtime Integrations」為名，新術語叫「Adapter 擴充架構」——同義，已於 §5 對齊，承諾內容未變。
4. 術語 Methodology Adapter：12/01 曾短暫定名 Interpreter，Roy 同日裁決**統一回 Adapter**（與程式碼 `MethodologyAdapter` 協定名一致）——本輪即最終定名，無殘留不一致。
5. Dashboard 的「Datasources」頁名在 UI 上容易被理解成「agent 資料源」，語意實為「Argus instance 清單」——v0.0.5 規劃文件將明確標註，本版 UI 文案已含隔離說明一行。

## 7. 終局部署拓撲（12/02 OWNER 定調； Implemented/Planned 如實）
```
[各 Agent Framework 內]  Collector Plugin（push，帶離線 buffer）   ⏳ Hermes 版=v0.0.5；其餘 runtime 待接縫啟動
        │ POST /ingest（同一份 Event Protocol——現況 Implemented 的是 CLI 拉式 import，push 為空缺）
[container A] Argus Backend：Ingestion（留在 backend，單一寫者模型——不拉出）＋管線＋儲存＋API/SSE   ✅（compose 現況 A+B 同體伺服）
[container B] Dashboard 靜態容器（nginx 反代 /api 或利用既有 Datasource endpoint 設定）              ⏳ deployment 層，無契約衝突
```
- **裁定記錄**：Ingestion 拆出 backend＝破壞 SQLite 單一寫者與冪等契約的兩半，**不做**；要拆的是 Agent 側 Collector（plugin 化）與面板（container 化），兩者與既有定案（Integration 裝 agent 側、Datasource=對 Backend）零衝突。
