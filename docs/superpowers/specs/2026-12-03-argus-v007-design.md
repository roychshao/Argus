# Argus v0.0.7 — Artifact Intelligence（設計）

- 日期：2026-12-03。基準：`v0.0.6.1`（tag → `df17faf`；549+1 pytest／362 vitest 綠）。
- 狀態：**已核准**（Roy 12/03：設計＋兩個可否點全過，「都同意，開工」）→ 執行計畫 `docs/superpowers/plans/2026-12-03-argus-v007.md`。
- Owner 已定：骨幹走 **路 A**（artifact 事件由正規化端產出、入事實流）——Roy 12/03 親選。
- 依据：12/03 雙路稽核（資料面矩陣：門開、雙臂零產出端、WRITE 事件在全部 fixture 實測＝0；介面面矩陣：artifact 面唯一致空卡、trace 欄位在線零渲染）。

## 1. Intent and the why

v0.0.6 讓人看見「流程怎麼走的」；v0.0.7 回答**「這檔案是哪個 worker 在哪個 stage 產的」**（ROADMAP 釘死的驗收題），並把 run 的產出（檔案、plan/report 文件、修改序列）變成可視、可溯源的物件。目前這題無任何一臂能答——契約門開了五版，貨沒送。

## 2. Goals / Non-goals / Anti-goals

### Goals
1. **雙臂 artifact 產出端**：歷史 normalizer 與 live mapper 從**完整 args**（非摘錄）抽檔案宣告，產 `artifact` 事件入正門；Hermes 語法表（tool→path 鍵＋artifact_kind）住 runtime 程式碼常數（`_MARKER_RE` 同紀律：單一真相源＋測試釘），**不新增契約形狀**。
2. **重放語義（builder-check #2/#3 修正）**：不發新 manifest 鍵形——**沿用既有 row→event-ids 位置清單**（`importer.py:161-167` derive_all 重放語義：該行 canonicalize 產出變多時 id 表自然延長）。落點政策＝**importer 端 tail-seq append**：重放時既有事件保持原 seq 原位元組不動，新增 artifact 事件排到 run 尾（chronology 由 `occurred_at` 承擔）；**門的 R1/R4「先到的為準、重編號拒收」語義零變動**（屬已定案裁決，改之＝owner 級）。runbook 加一條同 dataset-id 重跑指令（`--replay` 旗不存在，如實寫）。
3. **歸屬鏈**：worker＝`trace.worker_id` 直讀（已有）；stage＝一個純 helper 把 artifact ts 落進 v0.0.6 `derive_steps` 的 phase span ∧ worker ∈ owners；無方法論證據的 run 如實 `unknown`（驗收條文明許）。
4. **讀取面**：RunDetail additive `artifacts[]`（path、出現序列、worker、stage 歸屬、kind）；跨 run「這檔案的歷史」只在 drawer 動作時 query-time 掃描（附「已掃描 N runs」誠實標），**不建 path 索引、不動 storage DDL**。
5. **UI 檔案軌道**（cockpit 語言）：時間為 x 軸的檔案軌道＋節點→drawer 答那條問題；雙臂都有；空態由**事件驅動**（有 artifact 事件絕不再顯示「來源未提供」——稽核點名的謊言卡）。

### Non-goals
- typed 關係欄位（relations graph）→ 關係＝同 run 內同 path 的**時序序列**（衍生，零契約觸點）；真語意關係待有源生載體再議。
- by-path 索引／新表、全域檔案總覽（聚合越界，屬 v0.0.8＋）、多 runtime。
- test results／build outputs 當 artifact：源無結構載體（v0.0.6 裁決沿用），由 verification hints 如實承擔。
- `contracts/` 四檔＋semantic-pipeline＋activity-taxonomy＋openapi **本設計僅一處 additive 觸點**：RunDetail 讀取模型 +`artifacts`（optional，依 v0.0.6 已批先例形制；**仍需 Roy 點名批准**）。

### Anti-goals
- 把「呼叫了 write_file」說成「檔案成功建立」——artifact 語義只到**源宣稱對該 path 做了該類操作**；成功與否引用 tool_result `ok` 原值，無結果＝未觀察到。
- 從終端命令重定向猜檔案（`echo > f` 類）——不抽、不猜、如實缺。
- 為舊資料庫悄悄假裝有檔案史——未重放的庫就是「本庫產生於 v0.0.7 前，重放可得」一句實話。

## 3. 設計（ Roy 已決＋builder 自決標注）

### 3.1 產出端（路 A 落地）
- `argus/backend/normalizers/hermes.py`：`_message_events` 扇出 tool_call/tool_result 後，對命中語法表的 call 追加 artifact 事件（同 ts、seq 緊跟該行；`source.raw_ref` 指同一源行＝既有 hop 可證）。語法表：`write_file/patch/write/edit → path/file_path 鍵`；`artifact_kind` 規則＝首次見 path→`file`、同 run 再見→仍 `file`（序列語意在 UI 由 occurrences 呈現，事件欄不說謊）；`read_file→不產`。**plan/report 類標注退場**（builder-check #7：steps 現況無 per-phase 文件清單可對映——不憑空造；文件「是哪個階段的產出」已由 stage 歸屬回答，kind 保持源生 generic）。
- `collector/mapper.py`：`_pre_tool_call` 同表（**共用同一常數**，住 `argus/runtimes/hermes.py` 探針常數區或新 `argus/artifacts_grammar.py`——取後者，鏡像 steps.py 紀律）產 tool_call＋artifact 兩事件；live raw 孿生＝收到的事件本身（現況；完整 args 嵌入一說已由 #4 否決，見下）。
- **skeleton 檔次（零碼即成立）**：`collector/skeleton.py` 的 TEXT_KEYS 本已剝 `summary`、放行 `path`/`artifact_kind`＝上述政策由現況兌現；仍列 Roy 可否點。
- 截斷負例治理：抽取一律在**完整 args JSON**（歷史臂 normalize 時本就在手 `hermes.py:297-299`；live 臂 `_json_args` 串化處 `mapper.py:217`）。**live 臂的保證＝emit 當時**：artifact 事件自身攜帶 path 即證據，**不將完整 args 嵌入 summary**（write_file args 含檔案內容，嵌入＝內容持久化面擴大，否決；builder-check #4）。AC-5 raw-hop 條僅-history 臂適用。
- **ok 關聯（#6 補）**：artifact 事件無 status 欄；結果三態在讀取面按 name-FIFO 紀律配對該 worker 流的 tool_result（query/steps 先例），無配對＝未觀察到。

### 3.2 重放與對帳
- manifest：無新鍵形（#1/#3 修正：`_map_native_ref` 與 `:art:` 皆虛構，退場）——重放冪等由既有 row→event-ids 位置清單承載（`_native_key`/`manifest_get/put` 現況），新 artifact 走 §Goal-2 的 tail-append；runbook（docs/collector-install.md）加「同 dataset-id 重跑」指令。〔builder 自決〕
- 雙臂收斂對帳（v0.0.5 chaos 慣例延伸，`test_collector_reconcile.py:726-820` 形制）：同 session 走 importer 臂 vs collector 臂 → artifact 集合收斂同一終態（path/kind/多重集合相等；id 與 seq 位置允許路徑差異——tail-append 語義）。
- **第三條臂如實入觸摸清單（#8）**：reconciler 對帳臂共用 `spec.canonicalize`（`collector/reconciler.py:312`）→ artifact 自動流入，其 dead-letter/conflict 面（該檔 :140-150 警告）列進 T1 測試面。

### 3.3 讀取面
- `query.py`：RunDetail 組裝時對 kind==artifact 事件走 `canonical_by_run` 既有分頁過濾（無新端點；**不加 SQL**）+`artifacts[]`＝{path, occurrences:[{event_id,seq,ts,worker_id,ok|null}], stage|null, kind}；stage 由 §3.1 helper（steps 在同次組裝已算出者複用，不加第二趟 raw sweep）。
- 跨 run 歷史：新純端點免於契約——**不做**；drawer 的歷史動作＝前端對 `/runs`×`/events` 有界掃描（cap＝最近 200 runs，逾則「已掃描 200，未窮盡」如實標）。〔builder 自決：零契約、零新端點〕

### 3.4 UI（檔案軌道）
- `artifactsModel.ts` 純層（events→軌道列：path 首見/再見序列、worker、stage、ok 態；passthrough 序紀律）。
- RunDetail 新 section「本 run 產出的檔案」（雙臂共用，取代靜態卡）：橫向時間軌道（x=run span，复用 deriveRunTiming）＋每 artifact 事件一個點（同 path 的點以細線串成序列線＝「關係」的視覺答案）；kind 圖例（dot+word）；點→右側抽屜（sp-drawer 殼 reused）：path mono head…tail＋CopyButton、worker（root/委派 shortId）、**stage 行**「於 {phase}（{span 時間}）由 {worker} 操作，結果：成功／失敗／未觀察到」、同 run 出現序列、跨 run 歷史按鈕（掃描＋「已掃描 N runs」標）。
- 空態三分：無 artifact 事件且庫為 v0.0.7 前→「本庫尚無檔案證據（重放可得）」；有 tool_call WRITE 但無 artifact（異常形）→事件級如實羅列；純空→現行 ARTIFACT_EMPTY 文。e2e 空卡斷言改**條件式**（稽核點名的翻轉紀律）。
- 〔12/03 whole-branch review FB-07-1 修正〕**三態**（data／write-calls-silent／empty）：庫 Era 無法由伺服器標籤代理，pre-v007 態退場、語併入 write-calls-silent——「此 run 有寫入工具的呼叫、未觀察到檔案事件——可能產生於 v0.0.7 前的匯入，以同 dataset-id 重跑可得（見 docs/collector-install.md）；若重跑後未變，事件級記錄照常可查。」
- 零新路由（# 教訓）、零側欄導航項、觸控/截斷/tokens 全守則照 v0.0.6.1 盤上慣例。

## 4. Approaches（已裁）
A（選）：產出端正規化入事實流——語義最純（源宣稱＝事實）、可索引可重放、門是為它建的；代價＝觸 normalizer＋collector（本版範圍合法觸碰，非 v0.0.6 式零 diff 約束）＋舊庫需重放。
B（否）：讀取路徑衍生——與 steps 同構但 `artifact` kind 永空、無跨 run 錨點、重放無意義。
C（否）：新表／索引——storage DDL 紅線，量級不需要。

## 5. 實作計畫（SDD，四刀）
- **T1 語法表＋雙臂產出端**（`argus/artifacts_grammar.py`＋normalizer＋mapper＋importer tail-append＋混沌對帳測試；觸碰面最廣，先紅後綠）。
- **T2 讀取面**（query artifacts[]＋stage helper＋openapi additive 修正案〔Roy 批准後〕＋contract tests）。
- **T3 UI**（artifactsModel＋檔案軌道＋空態翻轉＋vitest 守衛延伸）。
- **T4 素材＋e2e＋收尾**（write_file/patch/跳過截斷負例/redirect 不抽 全形 fixture 雙臂版；e2e 驗收題端到端＋重放增量實證；ROADMAP/CHANGELOG/README/runbook/CHECKLIST）。
依賴：T1→T2→(T3∥T4 素材先行段)→T4。

## 6. Acceptance Criteria
1. 任一含檔案操作的 run（兩臂各一）：drawer 行答出 path／worker／stage／結果態，每詞可展開到 raw 事件；無證據欄位如實「未觀察到」。
2. 重放舊匯入庫：既有事件序與內容**零變動**（hash 集恆等釘）、artifact 以尾附增量落地、零 id-conflict 噪音（builder-check 實測的 0/2 落第＋6 筆翻轉缺陷即此條的反例釘）。
3. 雙臂收斂：同 session 兩路徑 artifact 集合相等。
4. `contracts/` diff＝僅 RunDetail artifacts additive 一處（optional、required 零動）；Event Protocol／Ingestion／storage DDL 零 diff（紅線釘）。
5. 截斷負例（path 過 200）在 artifact 面不成立（raw 抽取證）＋redirect 命令不產 artifact（負例釘）。
6. UI：空卡謊言路徑消滅（e2e 條件式斷言）；五視口零溢出；關係序列線在同 path 時可見。
7. 基線 549+1／362 零流失＋新增全綠。

**Exit Criteria**：Roy 核准本設計＋兩個可否點（①skeleton 保留 path＝現況零碼 ②RunDetail artifacts 之 openapi additive 觸點）→ writing-plans→T1 SDD；交付後 Roy 批 tag `v0.0.7`。

**builder-check 修正紀錄（12/03）**：#1 `_map_native_ref` 虛構名→實名 `_native_key`/`manifest_get/put`；#2 replay 落點缺陷→tail-append 政策（門零動）；#3 `:art:` 鍵形退場（位置清單語義承載）；#4 live summary 嵌入完整 args 否決（隱私）；#5 `--replay` 旗不存在→同 id 重跑；#6 ok＝name-FIFO 讀取面；#7 plan/report kind 標注退場；#8 reconciler 入觸摸清單。

## 7. 風險
- collector 觸碰破 v0.0.6「零 diff」慣例——本版**範圍性解除**（design 白紙黑字，reviewer 紅線清單隨刀改）；
- 舊庫體驗（重放前如實空）——runbook 一條指令＋空態文案自己說明；
- 跨 run 掃描成本（200 runs×events 分頁）——限 drawer 手動動作觸發＋cap 標記，不動主頁延遲基線。
