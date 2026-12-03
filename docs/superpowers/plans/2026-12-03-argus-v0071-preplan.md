# Argus v0.0.7.1 — 精簡 Implementation Plan（待 Roy 確認範圍）

基準：tag `v0.0.7`（`c6d9da9`）。指令書：`/tmp/v0071brief/brief.txt`（PDF 轉錄）。本檔＝指令書 §9 要求的先行計畫；**未確認前不動一行產品碼**。

## 0. 一個必須你裁的前提翻案
v0.0.6 裁決「不解析 exit-code——來源無穩定載體」。**實測反證**：真實 state.db 的 terminal tool_result 自帶結構化 `{"exit_code": N}`（稽核 cite：`argus/runtimes/hermes.py:335` 只讀 `success` 鍵 → pytest 經 terminal 失敗被歸一化成 ok=True——**RED 在 ok 平面不可見**）。
本計畫提議：**翻案其前提、保留其結構**——exit-code 只在 query-time 衍生層讀（不進 runtime 詞表、不進事件契約，`maps/hermes.toml` 照舊零 diff）。不批這案，TDD RED→GREEN 與 verification pass/fail 兩條驗收都只能停在 prose 級。

## 1. 現有架構對應（六項稽核結論）
| 指令書項 | 落點 | 可行性 |
|---|---|---|
| P0 Step-level | `argus/steps.py`（已有 phases/instances/spans）之上加 **Step 層**：descriptor 從 skill→phase 擴充為 skill→steps[]（依真實 skill 定義盤點，不杜撰）；Activity＝既有 tool_call/artifact/message 事件按 span∧worker 掛接 | 讀取面衍生，today |
| P0 Detection＋ambiguous | `classify_recognition` 加第 5 態分支（插入點＝interpretation.py:203 多 adapter collapse 處）；規則表住 descriptor（rule ID＋命中證據＋反例 fixture）；confidence＝high/medium/low＋規則清單，**非百分比** | today（零 migration：recognition 欄無 CHECK） |
| P1 Verification | **讀取面衍生**（v0.0.6 §Derivation 先例）：extends `derive_verification`——exit-code（歷史臂 raw hop）、`status`/`duration_ms`（live metadata）、RED→GREEN 鏈、self-reported≠verified 標注；**不新增 verification 事件 kind**（8 面契約觸點退場） | read-time，零門觸碰 |
| P1 Relations | 強＝既有鍵（raw_ref/parent_worker_id/manifest/path-occurrence）；弱＝同 path/時間接近→標 `inferred`；**Task/Project 實體不做**（5 張表無此概念、事件面無承載——憑空建表＝storage 紅線＋無源資料） | today（分級呈現） |
| P2 Analytics | 既成 `/api/v1/stats` additive 欄：duration/tool-call count/artifact occurrence/rework count/verification 三態計數；每項附樣本數＋缺失率；token/cost＝**如實資料不足**（事件面零承載，實證） | today |
| UI | Run Overview 四元徽章（run 態／辨識態／outcome／證據完整度——不再單一綠章）；Methodology 三層可展開；Verification 獨立面板；artifact drawer 三檔區分（呼叫過／檔案已觀察／結果已驗證）；unrecognized/ambiguous 走通用視圖＋解釋 | 全前端 |

## 2. 預計修改檔案（按刀）
- **T1 辨識層**：`argus/steps.py`（ladder＋規則評估器）、`argus/adapters/superpowers.py`（descriptor→rules/steps）、`argus/backend/interpretation.py:203`、`contracts/argus.openapi.yaml`（2 處 response enum +`ambiguous`）、`web/src/{api.ts,stepsModel.ts,views/RunDetail.tsx}`（新態文案＋分流）、rule 表測試＋反例 fixtures。
- **T2 驗證衍生**：`argus/steps.py`（derive_verification 重寫：exit-code 提取、RED→GREEN 鏈、metadata tool_call_id 配對取代 name-FIFO——live 臂確認級）、gate 放寬（hints 不再只給 recognized）、raw-sweep 復用零新 SQL；測試含 brief §7 全矩陣（亂序/重複/timeout/cancelled/舊資料）。
- **T3 Relations＋RunDetail**：`query.py`（verification[]、relations（confirmed/inferred 分級）、step 層投影——全 additive）、openapi 對應 properties、contract tests。
- **T4 UI**：Overview 四元徽章、Methodology 三層展開、Verification 面板、drawer 三檔、responsive 矩陣（長 path/長 worker 名/空料/大量 steps）；geometry gate 照跑。
- **T5 Analytics＋收尾**：`stats_view` additive 欄（含缺失率欄位）、ROADMAP/CHANGELOG/spec/CHECKLIST（Docker 段照標 NOT RUN＝指令書排除 host 驗收）、fixture 家族（完整 Superpowers 全流程 home＋TDD 正反例）、e2e_v0071。
依賴 T1→T2→T3→(T4∥T5)；基線 614+1／417 零流失。

## 3. 契約影響總表（全部 additive、回應面）
openapi：recognition enum ×2、RunDetail +verification/relations/steps 欄、StatsResponse +指標欄。Event Protocol／Ingestion／Collector 契約／storage DDL／maps：**零 diff**。重放語義沿用 v0.0.7（衍生面變更不動 stored bytes——R7 紀律）。

## 4. 測試策略
每條 detection rule＝正例＋反例＋回歸 fixture（brief §2 明令）；TDD 鏈測「只有 GREEN 無 RED→標示如實」；self-report 升 verified 的負例釘；exit-code 提取對 live 臂 status 的優先序釘；e2e＝指令書 DoD 10 條逐條對號。

## 5. 風險
1. exit-code 翻案若你不批 → T2 降為 prose 級，DoD 第 2/6 條只能部分兌現（誠實標）。
2. 歷史臂 name-FIFO 漂移無 id 承載 → 該臂 relations 多落 inferred（如實呈現，非缺陷）。
3. UI 四元徽章＋三層展開版面面積大 → geometry gate＋五視口全跑防回歸。
4. descriptor 從 phase 擴到 step 會動 v0.0.6 steps 測試面 → T1 內先加相容釘再擴。
