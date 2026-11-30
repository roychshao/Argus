# Argus — Product Roadmap（長期產品方向）

> 本檔是 Argus 未來開發計畫、任務拆解與架構決策的基準。
> 調整版本順序或範圍前，必須先說明原因並取得 Roy 確認。
> 記錄日期:2026-11-30(dictated by Roy)。
> ⚠️ 以上為預定 Roadmap,不代表所有功能已實作,亦不代表各版本已正式核准或完成。

## 產品定位

Argus 是一套通用的 **Agent Observability 系統**,核心目標是將不同 Agent Framework 與 Workflow 的執行過程,轉換成統一、具有語意且可視化的 Trace。

- 核心資料模型:**Run → Stage → Worker → Artifact**
- 架構必須維持 **Sources / Adapters / Neutral Trace Model / Presentation** 的分層設計,避免將特定 Workflow 的邏輯耦合進核心。

## 版本開發順序

| 版本 | 名稱 | 範圍 | 狀態 |
|---|---|---|---|
| v0.0.1 | Replay MVP | 核心 Trace Model、Hermes SQLite/JSONL 解析、Superpowers Adapter、FastAPI Backend、Dashboard Frontend、測試與 Plugin Packaging;支援歷史 Session Replay | ✅ 已完成 |
| v0.0.1.1 | Real Data Validation | 在 GX10 真實 Hermes 環境驗證 Parser:SQLite Schema、Session JSONL 格式、Parent/Child Session 關聯、Delegate Task Mapping;修正所有 UNVERIFIED 欄位,確保真實資料能正確回放 | ✅ 已完成(本發行,tag `v0.0.1.1`;真實格式為 state.db sessions+messages,JSONL 路徑退役;遺留項見 README § Still UNVERIFIED) |
| v0.0.2 | Live Observability | Live Event Bridge 與 Streaming,Dashboard 即時顯示 Run/Stage/Worker 狀態變化;加入 Kanban Event Source | ⏭ 下一版 |
| v0.0.3 | Multi-Methodology Support | 擴充 Hephaestus、Kanban、Single-agent 等 Workflow Adapter,不同工作方法統一經 Neutral Trace Model 呈現 | 待開發 |
| v0.0.4 | Artifact Intelligence | Artifact 升級為一級資料物件:檔案變更追蹤、Git Commit 關聯、Worker/Stage/Artifact 關聯、Review 與產出物對應 | 待開發 |
| v0.0.5 | Advanced Observability | Worker Timeline、Stage Duration、Agent Execution Metrics、Failure Analysis、Worker Dependency Visualization、歷史 Run 比較 | 待開發 |
| v1.0.0 | Production Release | 穩定 API、安裝與升級機制、Adapter Extension Architecture、文件、權限與安全性設計、版本相容性政策、正式發佈 | 待開發 |

## 長期設計原則

1. Neutral Trace Model 是整個系統的核心,不應依賴任何特定 Agent Workflow。
2. 新增工作方法應優先透過 **Adapter 擴充**,不應修改核心資料模型。
3. Read-only Replay 必須保持安全,不能破壞 Hermes 原始資料。
4. 優先完成 **Observability**,再發展 **Intelligence**,最後才考慮 **Control**。
5. Steer、Stop、Restart 等控制功能不應過早加入,待觀測架構成熟及權限模型完善後獨立設計。
6. Desktop App Pane 與 Marketplace Packaging 暫非近期必要工作,核心產品成熟後再評估。

## 開發管理要求

- 每個版本必須有明確的 **Scope、Implementation Tasks、Acceptance Criteria、Exit Criteria**。
- 不得為了功能數量跳過前一版本的驗收。
- **v0.0.1.1 的真實環境驗證不可省略**——Synthetic Fixtures 測試通過不代表真實 Hermes 相容性已確認。
