# Argus — Product Roadmap（v2,2026-11-30 Roy 重制版)

> 本檔是 Argus 未來開發計畫、任務拆解與架構決策的基準,取代 2026-11-30 上午的 v1 dictation。
> 調整版本順序或範圍前,必須先說明原因並取得 Roy 確認。
> ⚠️ 除標記「✅ 已完成」者外,以下皆為預定規劃,不代表已實作或核准。

## 產品定位

Argus 是一個 **Standalone、Local-first、Agent-Agnostic 的 Observability Platform**:讓使用者觀察、理解並回放 AI Agent 如何完成軟體工作,而不綁定單一 Agent Runtime 或單一開發方法論。

## 目標架構(五層)

| 層 | 職責 |
|---|---|
| **Standalone Dashboard** | Argus 自有獨立 Web UI,不依賴 Hermes UI |
| **Independent Core** | 資料模型、API、儲存、業務邏輯獨立於任何 Agent Runtime |
| **Runtime Collectors** | 從各 Runtime 收集/解析資料:Hermes、Claude Code、Codex(來源原生語義保留處) |
| **Methodology Adapters** | 識別並解讀工作方法:Superpowers、Hephaestus、未來 workflow |
| **Canonical Trace Model** | 統一呈現;核心物件 **Run → Stage → Worker → Artifact**;保留 source runtime、native ID、原始事件與 provenance |

**Runtime 與 Methodology 必須分離**(Collector ≠ Adapter),兩軸獨立擴充。

## 設計原則

1. 不可假設不同 Agent 的事件語義完全相同;_runtime_ 不具備的語義不強行映射。
2. 每個事件保留 provenance:source runtime、native ID、原始事件。
3. Argus 維持 **read-only observability**,不擅自控制 Agent(steer/stop/restart 待權限模型成熟後獨立設計)。
4. Argus **不是另一個 Mission Control**——觀測與回放為主,不做任務派工面板。
5. 先 Observability,再 Intelligence,最後 Control。
6. 無法識別方法論的 run,仍須以一般 Run/Event 視圖呈現,資料不可消失。
7. 新能力優先走 Collector/Adapter 擴充,不改核心模型。
8. 漸進式遷移,不為技術選型重寫已穩定程式碼。

## 目前階段

**v0.0.1 ✅ + v0.0.1.1 ✅(2026-11-30,tag `v0.0.1.1`,71 tests 綠)**。下一步 = v0.0.2 Core Separation(尚未開工,待 Roy 指示)。

遗留開放項(README § Still UNVERIFIED,四條:worker status 詞彙、pending 行級檢查、goal 500 字元 cap、WARNINGS/_CACHE 併發)→ 併入 v0.0.2 Hermes Collector 抽取時一處理解決。

## 版本路線

### v0.0.1 — Hermes Replay MVP ✅ 已完成

- **Goals**:證明 Replay 可視化價值,最小可用。
- **Scope(= 原設計文件核准範圍,未擴大)**:讀 Hermes state.db 與 sessions;Run→Stage→Worker→Artifact 模型;Superpowers Adapter;歷史 session 回放;Hermes Dashboard Plugin;基礎測試與文件。
- **Deliverables**:`argus/`(trace/probe/sources/adapters)、`dashboard/`(FastAPI router + dist)、tests、packaging。
- **Acceptance Criteria(已達成)**:合成 superpowers run 可回放渲染;唯讀安全(`mode=ro`,零寫入)。
- 實作備註:真實 Hermes 後來證明 transcript 權威在 DB `messages` 表,JSONL 僅 pending-cache——由 v0.0.1.1 修正,非 v0.0.1 範圍膨脹。

### v0.0.1.1 — Real Data Validation ✅ 已完成

- **Goals**:真實 Hermes 格式對帳,清除 v0.0.1 全部 schema 假設。
- **Scope**:以 2–3 個真實 sessions 驗證 Parser(於沙箱自建真 Hermes git.14c58b5 產生);驗證 delegate_task/child sessions/tool calls 重建;修正不符處;穩定 fixtures + 回歸測試;中斷/prune 資料仍正確呈現。
- **Deliverables**:DB-first reader、FK 親子連結、args 標記偵測、`fixtures/real/`、真格式 e2e(tag `v0.0.1.1`)。
- **Acceptance Criteria(已達成)**:真實格式 superpowers run 端到端渲染 + mutation 雙向證明;全測試綠。
- **遺留**:四條 Still UNVERIFIED(見上,→ v0.0.2);GX10 本機版本漂移核對(例行,README § When-you-have-a-computer)。

### v0.0.2 — Core Separation ⏭ 待開始

- **Goals**:把 Argus 從 Hermes Plugin 抽離成獨立 Core。
- **依賴**:v0.0.1.1 ✅。
- **Scope**:抽出 Argus Core;定義 **Runtime Collector Interface**;定義 Canonical Event/Trace Schema;Hermes 專屬解析→Hermes Collector;Superpowers 解析留 Methodology Adapter;獨立 Backend API;Dashboard 不再依賴 Hermes SDK/Web Server;保留 Hermes Plugin 作相容性入口。重點是**架構分離**,不求一次支援多 Runtime。
- **Deliverables**:`core/`(中性模型+API)、`collectors/hermes/`、Collector Interface 規範文件、相容 plugin shim。
- **Acceptance Criteria**:同一 run 經「plugin 入口」與「獨立入口」渲染一致;移除 Hermes plugin 依賴後測試全綠;四條遺留 UNVERIFIED 在 Collector 重構中結案。

### v0.0.3 — Standalone Dashboard(依賴 v0.0.2)

- **Goals**:Argus 成為可獨立啟動的應用。
- **Scope**:獨立 Web Dashboard;local-first 部署;**Docker Compose** 一鍵起;獨立 Backend+Frontend;Project/Run 瀏覽;Runtime filter;Hermes Plugin 降為 optional;mobile-friendly responsive。
- **技術選型(proposed,未定案)**:Backend FastAPI;Frontend React+TypeScript;UI Tailwind+shadcn/ui;Storage SQLite;Live updates 初期 SSE。
- **Acceptance Criteria**:未安裝 Hermes 的機器上 `docker compose up` 即可回放已匯入的 Hermes runs;手機瀏覽器可用。

### v0.0.4 — Multi-Runtime Support(依賴 v0.0.3 的 Collector Interface 穩定)

- **Goals**:Agent-Agnostic 落地。優先序:Hermes → **Claude Code** → **Codex**。
- **Scope**:每 Runtime 一個 Collector → Canonical Trace;處理 session/run identity、event ordering、worker/subagent 關係、tool calls、artifact references、runtime-specific metadata、部分/中斷 session、replay 一致性。
- **原則落地**:語義缺失如實標示(unknown ≠ done 紀律延伸),不強行映射。
- **Acceptance Criteria**:三種 runtime 的 run 在同一 Dashboard 可濾 view;各自 provenance 可查;無一方的假設滲透進另一方 Collector。

### v0.0.5 — Multi-Methodology Support(依賴 v0.0.4;Kanban 事件源在此)

- **Goals**:方法論軸擴充:Superpowers、Hephaestus、Kanban-based、native/未結構化 workflow。
- **Scope**:Adapter 擴充 + 自動偵測;未識別方法論走一般 Run/Event 視圖(資料不消失)。原 v1 路線中的 Kanban Event Source 併入此版。
- **Acceptance Criteria**:同一 run 可被正確標方法論或誠實標「未識別」;加新方法論不改 Core。

### v0.0.6 — Artifact Intelligence(依賴 v0.0.4)

- **Goals**:從「做了什麼」到「產出了什麼」。
- **Scope**:code changes、files created/modified、plans、reports、test results、build outputs、artifact 關係與 provenance。
- **Acceptance Criteria**:任一 run 可回答「這個檔案是哪個 worker 在哪個 stage 產的」。

### v0.0.7 — Advanced Observability(依賴 v0.0.6)

- **Goals**:進階分析。
- **Scope**:run duration、token usage(來源有提供時)、tool usage 統計、worker performance、failure analysis、瓶頸辨識、跨 runtime 比較、歷史趨勢。
- **鐵律**:所有統計標示資料來源與可用性,缺失數據不虛構。

### v1.0.0 — Production-Ready Platform

- **Criteria**:穩定獨立部署、多 Runtime、多 Methodology、完整 Trace/Replay、Artifact tracking、基本 Analytics、文件/測試/升級機制、Collector/Adapter extension interface 凍結。

## 與 v1 路線(當日上午 dictation)的差異

| v1 | v2 |
|---|---|
| v0.0.2 = Live Observability(即時串流+Kanban Event Source) | **v0.0.2 = Core Separation**;即時串流延到 v0.0.3(SSE);Kanban Event Source 移到 v0.0.5 |
| 定位 = 通用 Observability 系統(未明言獨立部署) | 定位 = Standalone/Local-first/Agent-Agnostic,五層架構明文化 |
| 僅 Methodology 一軸 | **Runtime × Methodology 兩軸分離**(Collector≠Adapter),新增 Claude Code/Codex |
| 無 Docker/部署 | v0.0.3 起 local-first + Docker Compose |
| 適配器為主要擴充單位 | Canonical Event Schema + provenance 規則入核心 |

## 開發管理要求

- 每個版本必須有明確 Scope / Implementation Tasks / Acceptance Criteria / Exit Criteria。
- 不得跳過前版驗收;依賴如各節標記,前置架構未完成時不提前實作後續功能。
- 技術選型皆標 **proposed**,定案需另行記錄。
- 本版更新只改產品規劃,**未動任何程式碼**。
