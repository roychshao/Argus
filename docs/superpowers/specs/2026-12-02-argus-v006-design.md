# Argus v0.0.6 — Methodology Observability Deepening（設計）

- 日期：2026-12-02（Roy 書面指令，四重點原文見 §2）
- 基準：v0.0.5（tag `v0.0.5`，HEAD `fcd4199`；437 pytest（+1 環境 skip）/ 289 vitest 實測綠）
- 狀態：**設計已核准（Roy 12/02：編序准＋契約觸點准，限定向後相容）**；實作依 plan `2026-12-02-argus-v006.md`。
- 版本編序（Roy 12/02 修正 3 定案）：本版＝v0.0.6；**v0.0.7 維持 Artifact Intelligence 原樣**（自原 v0.0.6 平移，內容不動）；Advanced Observability 因被擠一個洞而順延 v0.0.8——除這三節外 Roadmap 零重排。未來若需插版用 v0.0.5.1 位，現不需要。

## 1. Intent and the why

v0.0.5 已證明「加方法論不動 Core」的擴充縫成立，但可觀察度仍停在 **run 級「這是 superpowers」與 worker 級「有幾個 subagent」**。Roy 要的下一階是：一個 superpowers run 打开來能看到**每個階段做了什麼、何時、證據是什麼、哪些階段沒被觀察到、哪裡重試/返工**；認不出方法論時要**誠實区分三種「認不出」**，不猜測；UI 要按方法論的**資訊架構**分流，不是換標籤。

## 2. Goals / Non-goals / Anti-goals

### Goals（Roy 12/02 指令四點，逐條對應）

1. **Superpowers Step-level Observability**：盤點 15 個 skill 的工作流程結構；每階段呈現實行狀態、時間、操作、產物與證據；可識別跳過（觀察缺失）、重試、返工、Subagent Delegation；**階段完成宣稱必須由事件證據支撐**，skill 名稱不構成完成證據。
2. **Unrecognized Methodology**：區分 `unrecognized`／`unknown`／`insufficient-evidence` 三態（判別表 §5.4），全部由确定性事實推出，不猜測、不強制歸類。
3. **Methodology-specific UI**：superpowers run 走專屬 Workflow 視圖（phases／instances／delegation tree／verification 線索／證據 drill-down）；unrecognized／insufficient／unknown 走通用 Execution Trace／Events／Artifacts(誠實空態) 視圖。兩者**結構級差異**，e2e 以 DOM 斷言。
4. **Outcome / Verification**：補 TEST／VCS 活動映射（詞彙已存在、映射欠帳），把驗證線索歸屬到 phases；成果證據與 Run/階段的關聯以「事件級關聯＋如實缺失」呈現，不虛構 pass/fail 語義。

### Non-goals（本版明確不做）

- 新 Runtime（Claude Code／Codex） integration、第二方法論（Kanban 語義）、Multi-Datasource 聚合、OTLP。
- **collector/ 與事實流（Event Protocol／Ingestion／Raw/Canonical 表）零 diff**——本版全部語義活在解釋層與讀取路徑。
- Artifact **producer**（本版只做 artifact 的 UI 誠實空態與事件流檢視；產出端屬挪後之 Artifact Intelligence 版）。
- Compliance 評分、confidence 分數、行為推論（ADR-0002 鐵律）。

### Anti-goals（做了就算失敗）

- 只換標籤的「方法論专属視圖」。
- 把來源沒有的階段（例如沒發生過的 review）補畫成灰色虛設「跳過＝違約」。
- 從 tool 使用順序「推論」方法論。

## 3. Constraints

1. ADR-0001：解釋產物入 Interpretation Store，不進事實流；改判走 revision 鏈。
2. ADR-0002：證據只有 fingerprint／declared 兩型；「載入/宣告 skill」≠「遵循方法論」，證據 MUST NOT 構成 compliance 判定——本版的「跳過」一律以 **observed-absence（未觀察到）** 措辭與機制實作。
3. contracts/ 四檔＋reliability/storage 契約本版**零字元改動**。兩處契約觸點（皆 additive，依 `RunSummary.runtime` 12/01 先例走 OWNER 裁定）：
   - (a) `contracts/semantic-pipeline.md` 增補：`recognition` 欄、steps 推導規則、revision 比較元組擴展。
   - (b) `contracts/argus.openapi.yaml` 中 InterpretationRecord／RunDetail 讀取模型之 additive 欄位（不動任何既有 required 欄、Event Protocol 零變動）。
4. `storage.py`/`app.py` 的 Core hash-pin（v0.0.4 T1 紀律）：本版允許的 Core 改動僅 (i) `query.py` 讀取投影、(ii) `interpretation.py`、(iii) `storage.py` interpretation 表的 additive 遷移、(iv) `normalizers/hermes.py` 的 RuntimeSpec 構造處（僅加 workflow slice，事件輸出行零動）——**storage.py／interpretation.py 觸碰需像 v0.0.3.2 一樣在 plan 中 declare 並重釘 pin**（fake-methodology/fake-runtime 兩測試的 BASE-pin 同步重釘，diff 只允許 spec slice 一行）；事實流表零改動。
5. 既有 437 pytest + 289 vitest（builder check 12/02 HEAD 實測；CHANGELOG/ROADMAP 記載之 283 為過時數）全綠；`test_extensibility_fake_methodology.py` 必須在「新方法論只需 descriptor 一條」下繼續通過（descriptor 進 adapter 縫，不進 Core）。
6. 設計系統：Gruvbox tokens 單一色彩來源（tokens.test.ts grep 釘）、`methodologyTone` 唯一映射表、chip/truncate 食譜、40px 觸控底、state 永不只靠顏色。

## 4. Approaches（三選一，已選 A）

| | A. Interpretation 派生（選） | B. 事實流 stage_marker producer | C. 前端派生 |
|---|---|---|---|
| 做法 | adapter 帶 workflow descriptor；**steps/hints 為 query-time 純衍生**（同趟 raw sweep，與指紋掃描共用機制）；record 只加判定欄 recognition | collector/importer 發真 `stage_marker` 事件 | 後端不動，web 對 evidence[] 做 regex 組階段 |
| 代價 | query-time 派生（成本=既有 ingest 同型掃描之重複，有界；builder-check #6 已證「讀 record」方案必失真，故探此形） | 動 collector＋normalizer，違反本版穩定約束；階段語義進事實流與 ADR-0001 衝突；歷史 run 全部要 re-ingest | 方法論知識漏進 UI，破「adapter=唯一真相源」；三態判別做不了（前端無事實流終態資訊） |
| 結論 | ✅ 契約 §Store 本來就指定 stage boundaries 活在這層——v0.0.6 是**兌現既有契約欠帳**，不是新架構 | ✘ | ✘ |

## 5. Design

### 5.1 Superpowers Workflow Descriptor（產品內容盤點）

權威源＝superpowers plugin 現況 15 skills（本 session 可核對之清單）。`argus/adapters/superpowers.py` 新增 `WORKFLOW` 常數（與 `_MARKER_RE` 同款「單一真相源＋測試釘選」紀律）：

| skill | phase | 語義 |
|---|---|---|
| using-superpowers | bootstrap | 每個 session 注入（非 tool call 事件，見 §5.2 註） |
| brainstorming | design | 實作前流程錨點；gate=設計文件獲准 |
| writing-plans | plan | 產 plan/ledger；gate=plan 完成 |
| using-git-worktrees | setup | 隔離工作區 |
| executing-plans / subagent-driven-development | implement | 實作主迴圈 |
| dispatching-parallel-agents | implement | 平行分派（delegation 證據面） |
| test-driven-development | implement | red-green 節律（驗證線索主要挂這裡） |
| systematic-debugging | implement | 跨切；出現計為 implement 組實例 |
| requesting-code-review / receiving-code-review | review | reviewer→返工環（delegation 證據面） |
| finishing-a-development-branch | finish | merge/PR；gate=驗收 |
| verification-before-completion | finish | 「宣稱前有證據」的錨點；**其本身出現≠驗證通過**，驗證以 TEST/VCS 事件為準 |
| writing-skills / diagnosing-superpowers | meta | 不入工作流 phases，單列 |

`RuntimeSpec` 增加可選 `workflow` slice（鏡像 v0.0.4 fingerprints 註冊模式）；registry 暴露 `workflows()`。無 descriptor 的方法論（含 fake）→ 不產 steps，走 marker 平鋪時序（誠實降級）。

### 5.2 Steps 推導（純函數，**query-time 派生**，builder-check #6 修正）

**關鍵裁決（原稿漏洞）**：steps 的輸入**不是** interpretation record 的 evidence[]——record 只在 `(methodology, dev_activity)` 翻轉時追加（R-B），live run 的後續階段實例永遠進不了 record，讀 record 做 steps 必失真（builder check 實證 `interpretation.py:209-212`＋`ingest.py:291`）。改為：

- **執行拓撲**：query 層（RunDetail 組裝時）呼叫新純模組 `argus/steps.py`（Core 外、無 I/O；輸入由 query.py 餵）：該 run 的 canonical events `(seq, ts)`（`occurred_at` 於 canonical 表 NOT NULL，可得）＋**同趟 raw 全文 sweep 的指紋命中集**（與 `interpretation._fingerprint_hits` 共用掃描純函數；此掃描成本 ingest 每批本已支付一次，query-side 同操作有界——本地 SQLite、單 run 數百事件量級）＋ descriptor。**不用 record、不落地儲存**：steps 與 verification hints 皆衍生視圖，重放不變、revision 鏈零污染。
- record 只保留**判定**：`methodology`、`dev_activity`、本版新增 `recognition`。declared 型 evidence（`ref="config://declared"`）不構成 step——推導只取 `type=="fingerprint"` 項。
- **instance**＝(marker, event_id, ts, phase)。同一 skill 多次出現＝多 instance 依 seq 排列（=重試/返工的**觀察事實**；措辭「第 N 次觀察」，不判成因）。
- **返工（rework）** 的確定性定義：phase 序列出現 a<b 而實例 ts 順序相反（例如 finish 實例之後又見 implement 實例）→ 兩實例都照列，UI 以「順序：finish→implement（回收）」標註；**不宣稱原因**。
- **跳過（observed-absence）**＝descriptor 中該 phase 零實例 → phase 列顯示「未觀察到」。注意：`using-superpowers` bootstrap 由 harness 注入、常不落 tool_call 事件——零實例≠未執行，措辭需按 phase 分級（bootstrap 預設「來源通常不記錄」）。
- **delegation**：API 路徑用 `trace.parent_worker_id` 分組（`query.py:119-129`，後端權威關聯；plugin  replay 路的 FK+goal 匹配屬另一視圖，不混用）＋live `subagent_start/stop` hooks（`collector/mapper.py:235-257`）→ child worker 掛到含 delegation 證據的 instance 下；child 事件與 parent 同 `run_id`（`normalizers/hermes.py:358-359`），sweep 天然涵蓋，child 內 marker 歸 child。
- 時間：instance 用事件 `occurred_at`；phase 的 span＝其實例 ts 的 min/max；無 ts → `時間未提供`（既有紀律，不造時計）。
- **完成判定（Roy 12/02 修正 1＋T1 review F-T1-R1 amendment）**：phase 狀態**只由事件判**，marker 只定位不出證據。令 owners＝phase 實例所屬 worker 的最新 `worker_status`（root worker 讀最新 `run_status`），折疊序：全等 done ∧ run 最新 `run_status` ∈ {done,failed} → `done`；任一 failed → `failed`；任一 running → `running`；interrupted／timed_out／狀態缺失／含糊 → `unknown`——**interrupted 不是完成**（unknown-never-done 紀律延伸；本倉庫 STATUS_MAP 把 interrupted/timed_out 折疊為 failed 的既有語義僅適用 worker/run 投影層，phase 折疊採本條四值形）。零實例 → `unobserved`（顯示態，非狀態態）。multi-worker phase＝owners 聯集按上序折疊；重複 phase 與 rework 各實例獨立列。

### 5.3 驗證線索（Outcome/Verification 本版刀）

- **不動 `argus/backend/normalizers/maps/hermes.toml`**：activity-taxonomy §Mapping 鐵律＝鍵為 verbatim tool 名、無命令文本解析（改形狀＝碰契約四檔，違反本版穩定約束）。`terminal` 維持 EXECUTE；`TEST`/`VCS` 類別本版在 hermes 映射中**繼續如實空缺**（dev_activity 推導路徑零變動，仍只讀索引）。
- 驗證線索與 steps **同址同趟**（`argus/steps.py` 衍生，query-time）：raw sweep 本已逐行全文，同趟套第二組確定性正則——`pytest|npm (run )?test|cargo test|vitest|jest` → `test-observed`、`git commit|push|merge|rebase` → `vcs-observed`。掃 **raw 全文非 excerpt**（200 字元截斷不構成漏判面，與指紋通道同款紀律）。**record/storage 不存 hints**（衍生量；§6 表 interpretation 欄僅 +recognition）。措辭只到「觀察到測試/版本控制**活動**」；成敗仍只引用事件 `ok` 布林原值，**不解析 exit-code、不宣稱通過**（來源無穩定載體，如實標）。
- RunDetail 加 `verification_hints[]`：線索按 ts 落入 phase span 者歸屬該 phase；無歸屬者列「未關聯」。
- zone 5「結果與驗證」由靜態「來源未提供」卡換成本表＋誠實空態（有映射無命中→「本 run 未觀察到測試/版本控制活動」）。
- artifact 本版仍零 producer：events 視圖對 `artifact` kind 顯示結構化空態「契約存在、來源未提供」，不刪 schema。

### 5.4 Recognition 三態判別（新增 record 欄 `recognition`；builder-check #7/#12 修正）

`methodology` 欄值語義**不變**（識別→adapter id；其餘→投影 `unrecognized`）；三態是正交的「觀測完整性」欄。判據一律引用**事實流可查事件**，不按 status 值猜測子狀態：

| recognition | 條件（全部為 canonical 事件級事實，依序判） | UI 措辭 |
|---|---|---|
| `recognized` | 指紋命中或 registered-declared 命中（現況路徑） | 照方法論流程 |
| `insufficient-evidence` | 零命中 ∧（無任何 `run_status` 事件 ∨ 最新 `run_status` ∈ {running, interrupted, timed_out}） | 「未觀察到 run 結束事件，未觀察到方法論證據——暫無法判定」 |
| `unrecognized` | 零命中 ∧ 最新 `run_status` ∈ {done, failed} | 「已觀察到 run 結束；未觀察到已登記方法論之決定性證據」（Roy 修正 2：不寫「觀測完整」，不暗示資料齊全） |
| `unknown` | 該 run 零 canonical 事件（僅 store 級可達——API 列舉出自 canonical，正常路徑不存在此 run；保留為防守格） | 「來源狀態未知」 |

- **Arm 對稱性如實標**（builder-check #7）：歷史匯入路徑把 interrupted/timed_out **折疊為 failed**（`runtimes/hermes.py:94-95`），live 臂才保留 interrupted（`mapper.py:272-273`）→ 同一「中斷」的 run 走歷史匯入讀作 `unrecognized`、走 live 讀作 `insufficient-evidence`。這是事實流本身的差異，**不是 bug 要修**（修=動 normalizer=違穩定約束）；UI 在 record 標註 import 來源，判別表文件同步登記此 asymmetry。real data 從未出現 interrupted/timed_out（reliability-spec:96）→ 測試一律合成事件 store 級直插，fixture 標 synthetic。
- **NULL backfill**（#12）：舊 record 無 recognition 欄（ALTER 後 NULL）且不再觸發掃描。規則：query 讀到 NULL → 按本表從事實流**就地推導呈現**（衍生不落盤）；任何後續 scan_run 追加新 record 時一併寫入欄值。零 re-ingest、零批次回填。
- revision 比較元組扩為 `(methodology, dev_activity, recognition)`（steps/hints 為讀取期衍生，**不在**比較內——R-B 同則延伸）。前端現在寫死的「證據不足 (insufficient evidence)」字串改由本欄驅動（現況是把 unrecognized 誤唸成證據不足，本版順帶修掉這個不誠實標）。

### 5.5 UI 資訊架構分流（R6 amendment，Roy 12/02 核 mock：「workflow 要畫出來，不是列出來」）

**視覺方向＝cockpit instrument，不是卡片拼貼**（approved mock：`.superpowers/sdd-v006/mock-sp-v2.html`）：
- Hero＝單條橫向 workflow 軌道（7 節點：dimmed dashed bootstrap 前節點＋6 phases，mono 標籤），節點狀態**雙重編碼**（圖形：✓實心/虛線−/脈動環/✕ ＋ 狀態文字；不做三重疊加），節點間連線語法入圖例（done→done 實線、其餘虛線＝不宣稱）；×N 重試 badge 與委派 worker 點在節點上，語義在軌道底部一行圖例說清；**回收弧線用獨有線型（點弧）且避開連線交叉**，落點＝節點圓心。
- 點節點（mouse/keyboard Enter，可 focus）開**右側抽屜**（<1280px 轉軌道下方）：實例時間列（欄寬固定不換行；委派 worker 完整可展開非死截斷）、驗證線索列（空＝誠實一句）、證據計數＋一個「查看全部證據」跳轉。站內跳轉**不得用 href hash**（hash router 教訓 F-T4-R1）——一律 button＋scrollIntoView/details.open。
- 其餘全部降為**留白分區的單行 hairline 摺疊列**（指紋 N 筆／事件 N 筆／產出 N 筆），meta＝軌道下一句 footnote。禁止：整頁同質圓角卡、大寫 eyebrow、漸層裝飾。手機 <640px＝直立脊線時間軸，圖形不變。
- DOM 錨點不变（`sp-rail`/`events-page`）；stepsModel 純層與其測試保留，僅視覺重組。design-system 紀律（截斷/圓點+文字/tokens 單源）全部沿用。

- **通用 Trace 視圖**（其餘三態，v1 形保留）：既有 worker 時間軸＋「事件流」列表（分頁拉 `/events`，kind/status/raw_ref 展開）＋ artifacts 誠實空態＋三態措辭卡置頂。
- 兩視圖 DOM 結構不同（workflow rail 有無為斷言錨），e2e 各跑一個 superpowers run 與一個 plain run 證分流。
- 全部遵 §3.6 design-system 紀律；新方法論值若未來進 registry，`methodologyTone` 表是唯一擴充點。

## 6. 架構調整清單（刀 ↔ 檔）

| 元件 | 改動 | 性質 |
|---|---|---|
| `argus/adapters/superpowers.py` | +`WORKFLOW` descriptor（純資料，與 `_MARKER_RE` 同處同紀律） | 新增 |
| `argus/steps.py`（新，Core 外純函數） | steps/hints 推導（輸入由 query 餵） | 新增 |
| `argus/backend/runtimes_registry.py` | +optional `workflow` slice（鏡像 fingerprints） | additive |
| `argus/backend/normalizers/hermes.py` | RuntimeSpec 構造處掛 workflow slice（事件輸出行零動） | additive |
| `argus/backend/interpretation.py` | +`recognition` 判別（record 欄；比較元組第三員） | 擴充既有掃描（pin 重釘 declare） |
| `argus/backend/storage.py` | interpretation 表 +1 欄（recognition；additive ALTER 遷移——現庫無遷移機制，本版建最小 ALTER-then-ensure 一處，冪等測試釘選）；事實流表零動 | 觸 Core，pin 重釘需在 plan declare |
| `argus/backend/query.py` | RunDetail +`steps/recognition/verification_hints`（additive；無 descriptor→欄缺席） | 讀取投影 |
| `contracts/semantic-pipeline.md` | 增補 recognition＋steps 推導規則（§4-約束 3a） | OWNER 待批 |
| `contracts/argus.openapi.yaml` | record/RunDetail 讀取模型 additive 欄（§4-約束 3b） | OWNER 待批 |
| `argus/backend/normalizers/maps/hermes.toml` | **零 diff**（§5.3：命令文本解析不得進 runtime 詞表——契約形狀所限） | — |
| `collector/`、Event Protocol、Ingestion | **零 diff（測試釘選）** | — |
| `web/src/views/{SuperpowersWorkflow,GenericTrace 分區}.tsx`, `stepsModel.ts` | 新視圖＋純函數 | 新增 |

## 7. 測試計畫（刀刀有 RED→GREEN）

後端（pytest）：
1. descriptor 盤點釘選（15 skills ↔ phase 全表，防單方漂移）。
2. steps 推導表驅動：單實例、多重複（retry 觀察）、順序反轉（rework 觀察）、phase 零實例（observed-absence）、ts 缺失（時間未提供）、child marker 歸屬、無 descriptor→不產 steps。
3. recognition 判別矩陣（§5.4 四態 × 輸入案例：run_status done/failed、running、interrupted/timed_out 直插（合成，store 級）、無 run_status、零事件（防守格，store 級）、NULL-recognition 舊 record 讀取回落）含「不得猜測」負例；arm asymmetry 對照案例（同一中斷情境：歷史折終態 vs live interrupted）釘死如實呈現。
4. revision：recognition 翻轉追加 record；steps/instance 數變動**不**追加（R-B 延伸釘）。
5. 驗證線索正則表驅動（test-observed/vcs-observed/無命中/ok 布林透傳不造語義）＋hint 歸屬 phase；raw 全文掃描（截斷負例：命令置 200 字元後仍命中）；steps/hints 不落盤、不進 revision（重放恆等釘）。
6. `test_extensibility_fake_methodology` 更新：fake 只加 descriptor（或不加→平鋪時序），Core hash-pin 續綠；collector 零 diff pin。
7. storage 遷移測試（舊庫 ALTER 冪等）。

前端（vitest，node-only 紀律不動）：`stepsModel`（phases 排序/實例分組/返工標記/三態措辭表）、`methodologyTone` 表零變動釘、grep 守衛自動覆蓋新檔（tokens/truncate/viewsMigration）。

e2e（`.superpowers/sdd-v006/e2e_v006.py`，沿用 v0.0.5 live uvicorn+vite preview 紀律，獨立流程編號）：superpowers run 開 workflow rail 且每 phase 證據可 drill 至 raw；plain run 無 rail、有 events 分頁；live-ingested 進行中 run 顯示 insufficient-evidence 措辭、終態後轉 unrecognized（同 run 時序對照）；DOM diff 斷言結構分流；空庫對照。

## 8. 實作計畫（SDD 全流程；每刀 plan→implementer→reviewer→ledger）

- **T1 Descriptor＋steps＋recognition（純後端，無 I/O 先）**：`adapters/superpowers.py`＋單元表驅動。產出 steps/recognition 之參考實裝與固定向量。
- **T2 Interpretation/Storage/Query 接線**：record 欄＋遷移＋RunDetail additive＋API 測試。
- **T3 契約增補定稿**：semantic-pipeline 兩節＋openapi additive＋contract tests（含語義往返：既有 run 重解析零改判）。**依賴 Roy 對 §10 開放項 2 之核准。**
- **T4 Web 雙視圖**：SuperpowersWorkflow＋GenericTrace events 分頁＋stepsModel 測試＋design-system 守衛。
- **T5 Verification hints＋e2e＋closeout**：maps 列、zone-5 換卡、e2e_v006、ROADMAP/CHANGELOG/README/checklist、ledger 歸檔。

順序：T1→(T2∥T3)→T4→T5。T3 若 Roy 否掉契約觸點，降級為 record 內部欄位（不進 openapi）並請 Roy 裁 UI 措辭來源。

## 9. Acceptance Criteria（逐條可測）

1. 真實 superpowers run（demo fixture＋沙箱真 run 各一）：7 phases 狀態/時間/實例/證據可展開，每個「完成」宣稱點到 raw 事件。
2. 負例釘選：只有 skill 名稱出現、無對應事件結構（截斷/幽靈行）→ phase 不定態（unknown-never-done 紀律延伸）。
3. 跳過/重試/返工以 observed-absence／第 N 次／回收順序三類措辭呈現，全文無「未遵循/違約」字樣（grep 釘）。
4. recognition 四態矩陣測試全綠；任何 run 的 methodology 欄值仍只出自 fingerprint/declared（無推論路徑，mutation test 證伪）。
5. UI：兩視圖 DOM 結構差由 e2e 斷言（rail 存在性＋events 分頁存在性）；非僅文字。
6. 穩定性：collector/、Event Protocol、Ingestion、reliability/storage/activity-taxonomy 契約與 maps 資料檔 git diff 為零；437+289 基線全綠＋新增測試。
7. TEST/VCS 線索在 demo run 可歸屬 phase；來源無命令文本時誠實「未關聯」。
8. `docker/CHECKLIST.md` v0.0.6 清單產出（沙箱 NOT RUN 照標）。

**Exit Criteria**：Roy 核准本設計＋§10 兩開放項 → writing-plans → T1–T5 SDD 交付 → Roy 核准 tag `v0.0.6`。

## 10. 開放項（Roy 裁決，其餘都已就地裁決）

1. **版本編序**：Roy 12/02 准＋修正定案——本版佔 v0.0.6；v0.0.7＝Artifact Intelligence（內容保留，僅平移）；Advanced Observability 順延 v0.0.8（被迫的最小挪動，其餘不動）；插版預留 v0.0.5.1 位。
2. **契約觸點**：✅ Roy 12/02 准——additive 為限，不得破壞既有 Consumer、Event Protocol 與 Collector 契約（此限定已入 plan Global Constraints 紅線）。

## 11. 已裁決事項（本設計內，不再問；含 builder-check 修正裁決）

- **steps/hints 一律 query-time 派生、不落地**（#6：讀 record 必失真；record 僅承判定）。
- **interrupted/timed_out 的 arm 不對稱保留如實**（#7：修 normalizer 違穩定約束；以判別表文件登記＋UI 標 import 來源處理）。
- **舊 record NULL recognition 走讀取期回落**（#12：不批次回填、不 re-ingest）。
- 驗證線索**不進 runtime 詞表**（#3/#8：activity-taxonomy §Mapping 鐵律；落 `argus/steps.py`）。
- 前端維持 node-only vitest＋e2e 補 DOM 斷言，不引入 jsdom。
- Skeleton 隱私檔下 steps 仍工作（marker+ts 存活，v0.0.5 T4 已證），文字證據缺席沿用既有 chip。
- 長命 session 跨多輪方法論循環：不推斷「循環」，instance 照 seq 全列。
- 方法論 descriptor 知識只住 adapter 縫（`adapters/superpowers.py`）；`argus/steps.py` 不收藏方法論專有名詞（ADR-0003 core 中立）。
