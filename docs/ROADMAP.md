# Argus — Product Roadmap（v3,2026-11-30 Roy 第二次重制)

> 本檔是 Argus 開發計畫、任務拆解與架構決策的基準,取代同日 v2。
> 調整版本順序或範圍前,必須先說明原因並取得 Roy 確認。
> ⚠️ 除「✅ 已完成」標記外皆為規劃中,不代表已實作或核准。
> 規則:本指示與 v0.0.1 原始 Design 文件衝突時,v0.0.1/v0.0.1.1 以原始核准範圍為準;新架構方向適用於 v0.0.2 之後。

## 產品定位

Argus 是一個 **Standalone、Local-first、Agent-Agnostic 的 Observability Platform**:觀察、理解並回放 AI Agent 如何完成軟體工作;不綁定單一 Agent Runtime,也不綁定單一開發方法論。Argus 不是 Mission Control,也不是 Agent Control Plane。

## 產品組成與責任分工

| 元件 | 責任 | 明確不做 |
|---|---|---|
| **1. Agent Integrations** | 裝在 Agent 環境的 Plugin/Hook/Adapter:擷取事件→轉成 Argus Event Protocol→送到 Ingestion Endpoint;必要時 Offline Buffer+Retry | Collector System 的一半(與 2 合稱,見原則 1);不做儲存與正規化 |
| **2. Ingestion Layer**(Backend 內) | 接收/驗證事件、Event ID 與 Idempotency、緩衝與可靠寫入、ordering metadata、**保存 Raw Events** | 不解釋方法論 |
| **3. Processing & Semantic Layer** | Runtime Normalization(Hermes/Claude Code/Codex 原生語義→Canonical)+ Methodology Interpretation(Superpowers/Kanban/…→Stage 語義;解釋產物入 Interpretation Store,不進事實流——ADR-0001) | 不虛構來源沒有的語義 |
| **4. Argus Core** | Canonical Trace Model(Run→Stage→Worker→Event/Activity→Artifact)、Storage、Query API;保留 source_runtime/native_id/native_type/timestamp/raw_reference/metadata/provenance | 不抹除 runtime-specific metadata |
| **5. Datasource-driven Dashboard** | 透過 **Datasource Registry** 連 Argus Backend(Name/Endpoint/Connection type/Auth/Status);一個 Dashboard 可連多個 Argus Instance(本機/LAN/遠端) | **不直接讀任何 Agent Runtime 原始資料** |

**Integration Contract 是統一的,安裝機制不强求一致**——各 Runtime 可用 Plugin、Hook、Session Log 或其他途徑。

## 架構原則

1. **Collector System = Integration + Ingestion 的總稱**(12/01 術語定案,不新增第三元件):兩者職責仍分明——Integration 擷取與傳送(裝在 Agent 側),Ingestion 接收與處理(HTTP `POST /ingest`＝**Argus Server 提供的接收端點**,或 CLI 批次,同入庫模型)。
2. Runtime 與 Methodology 兩軸分離(Normalizer ≠ Adapter);語義缺失不強行映射。
3. **Raw Events 與 Canonical Data 分開保存**:Parser 升級可重解析歷史、debug、replay、遷移相容。
4. **Historical Import 與 Live Ingestion 共存**,兩路徑匯入同一 Canonical Trace Model 與 Query API。
5. Local-first 與可靠性:Offline Buffer、Retry with Backoff、Idempotency、ordering metadata;Backend 無需 Dashboard 即可獨立收集。
6. Read-only observability;steer/stop/restart 不在路線內。
7. 借鑑 OpenTelemetry 的分層與管線概念,**但不實作 OTLP**——先定 Argus 語義的 Event Protocol,OTLP 相容性未來再評估;不為仿 OTel 引入複雜度。
8. 漸進遷移,不為新技術重寫已穩定程式碼。
9. 未識別方法論仍走一般 Run/Event 視圖,資料不消失、不誤分類。

## 目前階段

**目前＝v0.0.1→v0.0.10 全部 ✅（12/06 批 0.8／8.1；12/07 批 0.9／0.10——tag 由 controller 落地；此前 v0.0.6/6.1 12/03、v0.0.7/7.1 12/04 親批）**（v0.0.7 盤上 614 pytest＋1 skip／417 vitest、e2e_v006（翻轉後）＋e2e_v007 全綠。v0.0.6＝方法論可觀察度深化：step-level／三態／cockpit-rail／驗證線索；v0.0.6.1＝datasource 快捷切換＋讀端窄 CORS；v0.0.7.1＝Superpowers 可觀察度深化：ambiguous 第 5 態／verification 衍生 v2／分級 relations／四徽章 UI／analytics＋e2e_v0071（DoD 10 條）全綠，盤上 734 pytest＋1 skip／495 vitest）。歷版細目見下方版本路線各節（v0.0.1→v0.0.7 全部 ✅）。（細目見「開發管理要求」插版條目）；v0.0.9／v0.0.10 均已批准交付（交付報告＋合併報告在 `docs/evidence/argus-v009-010-combined-report.pdf`）——現行無待批主軸，下一版由 Roy 定。**未結（非沙箱）**：`docker/CHECKLIST.md` v0.0.3.2／v0.0.4／v0.0.5／v0.0.6／v0.0.7／v0.0.7.1／v0.0.8／v0.0.8.1／v0.0.9／v0.0.10 十段全部 NOT RUN＝Roy host 動作。

## 版本路線

### v0.0.1 — Hermes Replay MVP ✅ 已完成

- **Goals**:最小可用的 Hermes 歷史回放。
- **Scope**(原始核准範圍,未擴大):讀 Hermes state.db+sessions JSONL;Run→Stage→Worker→Artifact 模型;Superpowers Adapter;Replay;Hermes Dashboard Plugin;基礎測試文件。
- **Deliverables**:`argus/`(trace/probe/sources/adapters)、`dashboard/`、tests、packaging。
- **Dependencies**:無。
- **Acceptance(已達成)**:合成 superpowers run 端到端渲染;唯讀安全。
- 備註:實證後 transcripts 權威在 DB `messages` 表(JSONL 僅 cache)——v0.0.1.1 已修正,不回頭改寫本版範圍。

### v0.0.1.1 — Real Data Validation ✅ 已完成

- **Goals**:真實格式對帳,清除 schema 假設。
- **Scope**:2–3 個真實 sessions 驗證 Parser(沙箱自建真 Hermes 達成);delegate/child/tool-call 重建驗證;修正常量;穩定 fixtures+回歸測試;不完整/prune/中斷資料的呈現;確認 Historical Import 資料邊界(= README § Still UNVERIFIED 四條 + 截斷/隔離紀律,已在 ledger 記錄)。
- **Acceptance(已達成)**:真格式 e2e + mutation 雙向證明;71 綠。
- **遺留**:四條 UNVERIFIED 開放項 → 於 v0.0.2/v0.0.3 的契约與儲存設計中結案。

### v0.0.2 — Core & Integration Architecture ✅ 已完成(2026-11-30,Roy 批 Event Protocol＋Ingestion API)

- **Goals**:把「六段管線」的介面與資料契約**先定案**,不要求實作所有 Runtime。
- **Dependencies**:v0.0.1.1 ✅。
- **Scope**:
  - Argus Core 邊界抽離(現存 sources/adapters 代碼歸位,行為不變)。
  - 定義:**Agent Integration Contract、Argus Event Protocol、Ingestion API Contract、Runtime Normalizer Interface、Methodology Adapter Interface、Canonical Event/Trace Schema、Raw/Canonical 保存策略、Historical+Live 共存方式、Datasource/Backend API Contract**。
  - Event ID、Idempotency、Ordering、Retry、Offline Buffer 的**規格**(實作在 v0.0.3)。
  - Hermes 專屬解析與方法論解讀在架構上分離(Normalizer vs Adapter)。
  - 現有 Hermes Plugin 保留為相容性入口。
- **Deliverables**:架構設計文件、Event Schema 文件、Integration/Normalizer/Adapter interfaces 程式碼骨架、API contract(格式=OpenAPI,Roy 11/30 定案;event schema 內嵌 components/schemas)、資料流與元件責任圖、contract tests。
- **Acceptance Criteria**:
  1. 一份文件能讓不熟悉 Argus 的人正確實作一個新 Runtime Integration。
  2. Contract tests:現有 Hermes replay 資料經新 Event Protocol 往返(raw→canonical→query)語義不丟失。
  3. 全部既有測試綠(重構僅搬家,零行為變更)。
  4. 四條遺留 UNVERIFIED 各自歸檔到明確契約條目(解決或標記為 v0.0.3 前提)。
- **Exit Criteria**:Roy 核准 Event Protocol 與 Ingestion API 兩份契約。

### v0.0.2.1 — Semantic-Pipeline Contracts Addendum(依賴 v0.0.2 ✅;插入理由見 docs/adr/0001–0004)

- **Goals**:補上 v0.0.2 未涵蓋的語義管線契約——Activity Taxonomy、Workflow Detection/Resolution、Methodology Interpretation 與解釋記錄;修掉校準報告 C1–C3 三個契約衝突。**spec-only,零行為變更,不動 contracts/ 現有四檔**(修改既有契約屬本版刀內工作)。
- **Scope**:
  - 新增 `contracts/semantic-pipeline.md`:證據模型(fingerprint|declared,無 confidence 分數)、解釋記錄 schema(ADR-0001 欄位表)、判測全文規則(ADR-0002 §6)。
  - 新增 `contracts/activity-taxonomy.md`:標準活動詞彙與 tool_call→活動映射的存放位置(ADR-0003 §4;core schema 不收方法論專有名詞)。
  - openapi 最小修訂:`methodology` 枚舉開放化、`stage_marker` description 改寫、`InstanceInfo.capabilities.contract_version`(ADR-0003/0004)。
  - ADR-0003 §5 顯示剖面欄位定義(UI 實作不在本版)。
- **Deliverables**:兩份新契約、openapi 修訂 diff、更新版 Contract Gap Matrix(3.2/3.3 無 Missing 殘留)、contract tests 更新。
- **Acceptance**:既有 142+ 測試綠;Gap Matrix 複驗;向後相容(已批值語義不變,只放寬不收緊)。
- **Exit Criteria**:Roy 批 `semantic-pipeline.md` 與 `activity-taxonomy.md`。

### v0.0.3 — Standalone Argus Backend & Dashboard(依賴 v0.0.2.1)

- **Goals**:Argus 可獨立啟動,不再依賴 Hermes Web Server/SDK。
- **Backend**:獨立 Ingestion API(收 v0.0.2 契約的實作:驗證/去重/錯誤處理)、Raw Event Storage、Canonical Trace Storage、**Interpretation Store(解釋記錄+revision 鏈,ADR-0001)**、Query API、Historical Import pipeline(**含判測全文規則實作**:fingerprint 匹配經 raw_ref 回查全文,清掉 goal 500 字元截斷欠帳——ADR-0002 §6)。
- **Dashboard**:獨立 Web UI;**Datasource Registry**(新增/編輯/移除/測試連線);Project/Run 瀏覽;Runtime filter;Trace/Worker/Artifact 檢視;mobile-friendly responsive。
- **Deployment**:Local-first;Docker Compose;Backend 無 Dashboard 亦獨立收集;Hermes Plugin 降為 optional 相容入口。
- **Proposed 技術選型(未定案)**:FastAPI / React+TS / Tailwind+shadcn-ui / SQLite / SSE。
- **Acceptance**:未裝 Hermes 的機器 `docker compose up` → 透過 Hermes Historical Import 匯入的 run 可完整回放;透過 Ingestion API 收的事件可即時看(SSE);Datasource 断線時 UI 誠實降級;**先判 unrecognized 的 run 其後取得明確證據時,可重放且辨識歷程可見(revision 鏈,ADR-0001)**。

### v0.0.3.1 — Audit 修正 + UI 資訊架構升級(依賴 v0.0.3 ✅;2026-12-01)

- **Goals**:修掉 v0.0.3 audit 的 confirmed 項(分頁游標正確性、405 錯誤語意、error message 不回貼輸入、display redaction),以 design tokens 為基座完成三頁 UI 資訊架構改版(Runs list / Run detail / **Datasources 頁**),並落地 Docker 綁定預設收斂(S2)。
- **範圍修正案(OWNER-approved 之契約觸碰,唯一一處)**:`RunSummary` 新增**可選** `runtime` 欄位(additive、wire-compatible,Roy 12/01「加」→ T6a `f81879f`);其餘契約四檔+semantic-pipeline+activity-taxonomy+openapi 其他部分零字元改動。
- **UI**:三頁皆走「色＋文字雙編碼／無大面積藍或奶油黃／缺資料如實 Not available」紀律;時間格式跟隨使用者系統 locale(Roy 12/01 steer,國際使用者);導覽列 「資料源」;runtime chip 置於 list 第二行最前(逗號清單逐字顯示)。
- **Docker 實機 NOT RUN**:本版沙箱無 daemon——S2(`127.0.0.1:8230:8230` 綁定)與 CHECKLIST 加註皆為 config/人工審閱產物,**未做 GX10 實機驗證**;連同 R-D1 於 Roy host 一併 close。
- **Acceptance**:286 pytest + 80 vitest 綠;舊 `o:` offset 游標 HTTP 走查相容(解得開、會終止、不重不漏);未觸及 contract/plugin 血統測試(零波瀾);截圖 vision 檢查(1280/420)通過。
- **Exit Criteria**:Roy 核准本版交付(tag `v0.0.3.1`)。

### v0.0.3.2 — Blade:T1–T6 併發修復 + Masking 語料 + Warm Gruvbox(依賴 v0.0.3.1;2026-12-01)

- **Goals**:SQLite 讀路徑併發安全落地(解掉 v0.0.4 前置債)、masking 回歸語料雙向固定、UI 全面改上 Warm Gruvbox 設計系統(design spec §3 為唯一色表)、Adapter 命名定案。
- **✅ 已完成**:
  - 併發修復(`a9daafc`/`6e31a4a`):所有 `_con` 讀點入鎖 + busy_timeout + busy 時鎖內 rollback 再重試;BASE 8x200 併發壓力重現 500 率 http 14.5%/raw 4.6% → 修復後 **0%/0%**(跨行程真實競態測試在案);pytest 基線 286→299。
  - Masking 回歸語料(`034db35`):正/負雙向 corpus + 顯示路徑靜態審計(allow-list 逐運算式匹配,T6 收緊);先遮後截 args/evidence 兩面成立。
  - Warm Gruvbox tokens(`8b629b4`)+ `docs/design-system.md`;T4 shell(深色 sidebar + runs 表 + master-detail ≥1280px)、T5 詳情/資料源適配 + v0.0.3.1 過渡別名全退。
  - T6 收尾:chip 適配(td 右緣裁切修復,base-vs-head 像素佐證)、768–1023 band 改走 topnav(內容欄 ≥640px 實測)、tailwind config 7 筆死色移除、指令 §7 全流程 1–12 E2E 腳本化(`.superpowers/sdd-v0032/e2e_v0032.py`,live app + chromium)。
  - 五視口(1280/1024/768/420/360)零水平溢出(逐視口 scrollWidth 斷言 + 截圖存證);256 vitest / 299 pytest / tsc / build 全綠。
  - **命名定案**:方法論解讀元件＝**Methodology Adapter**(定案於 `docs/architecture.md`,12/01 Roy)。
- **❌ 未完成(本版如實聲明)**:
  - **Docker/GX10 實機 NOT RUN**:沙箱無 daemon——`docker/CHECKLIST.md` v0.0.3.2 後續驗證清單僅**產出不執行**,於 Roy host 一併 close(延續 v0.0.3.1 R-D 系列)。
  - 截圖之肉眼 vision 覆核僅於 T5 輪端點降級(以 element-sweep + PIL 量測替代並如實聲明);T6 輪端點回復,7/7 截圖皆經真實 vision 覆核。
- **⏭ 延後**:
  - 統計卡/聚合端點(Roy F1 拍定:v0.0.4 有真資料再做)。
  - `iter_raw` 鎖下快照的分頁化(鎖持有時間有界化)→ v0.0.4。
  - Methodology Adapter 第二家(12/01 定名的實作屬 v0.0.5)。
- **Acceptance**:e2e_v0032.py 12/12 PASS;offset 游標相容走查不回歸;contracts/ 對 v0.0.3.1 支線(`19b9a13`)零 diff。
- **Exit Criteria**:Roy 核准本版交付(tag `v0.0.3.2`)。

### v0.0.4 — Extensibility Hardening(依賴 v0.0.3)【OWNER 12/01 改道:原 Multi-Runtime 實作延後】

- **進度(12/02)**:T1–T5 全數完成——**實作完成待批**(tag `v0.0.4`;339 pytest + 1 環境性 skip(340 collected)+ 270 vitest;tsc/build 綠;**Docker/GX10 實機 NOT RUN**)。demo 用法見 README「Demo dataset generator (v0.0.4 T4)」節。
- **改道理由(OWNER 指令)**:先不加入 Claude Code／Codex／其他 agents;本版只**確保現有 code 易擴充**(接縫存在且經測試證明),真實多 runtime 對接往後另排。原 Scope 逐項保留於下方「延後」,未刪除。
- **本版 Goals**:把「接新 runtime 不該動核心」從宣稱變成**可測試保證**;維持 Hermes runtime + superpowers／unrecognized 為唯一在運作的現況。
- **✅ 已交付(T1–T5,12/02)**:
  - **T1 RuntimeRegistry 收攏**:單一 dispatch 點＋import 方向 lint(AST 6 測,含 positive control);throwaway 假 runtime 走完整條管線,**零核心 diff 以 storage.py/app.py 的 BASE-hash pin 實證**(mutation 刀全 RED;pin 的後續合法更新依其評論由觸碰任務自行重釘——T3=/stats 路由、T5=release-label 敘述行)。CLI 無 `--runtime` 旗標(hermes-only)之實情已入文件。
  - **T2 `iter_raw` 分塊**:鎖持有有界化——250k 基線單口氣讀 reader-wait 1.4–2.1s → 分塊 max 13.5ms;order-identity byte-proof + 40 組合 mutation。raw_id keyset(非 rowid)之 deviation 有量測正當化。
  - **T3 `GET /api/v1/stats`**:additive 契約修正案(OWNER 12/01;contracts/ diff 僅 /stats 端點＋StatsResponse schema,required 欄位/Event Protocol/SSE 事件零變動);by_status 四桶 + **sum==runs 誠實律**(R-T3-1 已腳註);interpretation 鏈只取 latest。
  - **T4 demo 產生器＋統計卡**:`python -m argus.demo seed` 經**正門**入庫(重放全 duplicate、零改寫);每事件 provenance 可查證到產生檔;橫幅由 `synthetic_datasets` 欄**單獨驅動**;UI 統計卡零寫死計數(anti-constant pin);產品從不自動 seed(F1 裁定 12/02;Roy-facing 截圖一律手動 seed + 空庫誠實對照)。
  - **T5 release 標記(F4 收刀)**:sidebar 顯示**產品版本 `v0.0.4`**(Dashboard 讀 `InstanceInfo.version`——query.py 之 RELEASE/CONTRACT 常數已分流);`capabilities.contract_version` 維持**契約身分 `0.0.3`**——additive /stats 由客戶以 404 feature-probe 發現(ADR-0004 §Decision.4 + openapi /stats 節之 OWNER 裁定),不需也不該 bump 契約鍵。
- **本版 Acceptance**:✅ 假第二-runtime fixture 走完管線、零 Core diff 即通過(已達成,見上);e2e_v004.py **16/16 PASS**(v0.0.3.2 流程 1–12 原樣保留 + 步驟 13 release 標記/14 stats 真相表(DOM==API,demo-seeded)/15 空庫真 0 對照/16 五視口重拍)。「三 Runtime 同 Dashboard 可濾看」連同中斷 session 多源驗收移入延後項。
- **❌ Docker/GX10 實機 NOT RUN**:沙箱無 daemon——`docker/CHECKLIST.md` v0.0.4 清單**產出不執行**,於 Roy host 一併 close。
- **⏭ 延後(原 v0.0.4 Scope,OWNER 12/01 改道,未刪除)**:Claude Code／Codex 的真實 Integration、跨源 run/session identity 對映、worker/subagent 跨 runtime 關係、artifact refs 多源、各 Runtime 安裝/升級文件——**啟動條件已備好**:接縫經 T1 假 runtime 實證存在,`docs/runtime-integration-guide.md` runbook 在檔,待對接的只是源本身;依優先序 Hermes → Claude Code → Codex。
- **原則**:Runtime 沒有的語義如實缺失,不強行映射成相同概念(本版以假 fixture 先驗證此原則可被接住)。
- **基礎修正**:SQLite 讀路徑併發安全——**已於 v0.0.3.2 完成**(讀取全數入鎖 + busy 重試;BASE 8x200 併發 500 率 14.5%→0%,見 v0.0.3.2 節),v0.0.4 直接受益,不再是前置債;T2 再將鎖持有時間有界化。
- **Exit Criteria**:Roy 核准本版交付(tag `v0.0.4`,打在本地倉庫——無 remote)。

### v0.0.4.1 — 文字換行排版修正(依賴 v0.0.4;2026-12-02)【Roy 12/02 裁定:識別詞被自動換行很醜,太長要截斷＋...】

- **進度(12/02)**:T1–T2 完成——**實作完成待批**(tag `v0.0.4.1`;pytest **339+1 環境性 skip 不變——零 backend/contracts diff** 由 git diff 實證;283 vitest;tsc/build 綠)。只動 `web/src/**`＋收尾 docs。
- **✅ 已交付**:
  - **全站截斷系統(T1)**:`.truncate-1`/`.clamp-2` 工具類進 theme.css(食譜見 `docs/design-system.md` §2);runtime/methodology/declared 名稱、run_id、worker session、端點 URL、列內 chip、legend、卡片標題(clamp-2)一律**單行截斷＋省略號**,全值由 `title` 帶回(run_id 另保 CopyButton 40px 觸控目標);狀態 dot 永不縮。**盤點實證:識別詞斷行列 51→0**(live 探針逐視口);靜態掃描測雙向釘死「識別詞容器禁 break-words/all」(塞回 RED、刪除內容豁免也 RED);`e2e_v0041_t1.py` 六視口(360–1600)×四流程 PASS——零水平溢出錨點不滅、零多行識別詞、零缺 title;前後對照截圖經 vision 覆核。
  - **邊界修正(T2,審核 F-1 Roy裁定)**:截斷/換行的邊界以**值形狀**(無空白 token→截斷;自由文字→換行)為準,**不再隨證據通道**——InterpretationPanel fingerprint 證據值改採與 declared 值同款 `.truncate-1`+title,換行僅保留於展開後 payload `pre`(allowlist 同步收緊);單行 ellipsis 經 DOM＋像素(右緣 14px 帶內 diffs、帶外 0)+vision 三重實證。
- **❌ 未完成**:無(本刀無延後項)。
- **⏭ Docker/GX10**:**NOT RUN**——純 web 排版刀,部署面零變動,驗證**沿用 `docker/CHECKLIST.md` v0.0.4 清單**,不重列。
- **Exit Criteria**:Roy 核准本版交付(tag `v0.0.4.1`,打在本地倉庫——無 remote)。

### v0.0.5 — Methodology Extensibility(依賴 v0.0.4)【OWNER 12/01 改道:不新增方法論,只固化現況＋擴充縫】

- **改道理由(OWNER 指令)**:到 v1.0.0 都以 **hermes runtime + superpowers／unrecognized** 為準,不實作 Kanban-based 等第二方法論;本版確保「加方法論不動 Core」的接縫成立即可。
- **本版 Scope（12/02 OWNER 加碼，主軸）**:
  - **Hermes Collector Plugin（push）**：把現行排程式 importer 升級為裝在 Hermes environment 的常駐 plugin——事件產生即轉 Event Protocol、POST /ingest 推送，帶離線 buffer＋retry（reliability-spec 既有義務，第一次被真正兌現）；importer 保留為歷史回填路徑（雙門紀律不動）。
  - 方法論擴充縫（原 12/01 改道內容）：superpowers adapter 維持現況（唯一在運作的 Methodology Adapter）;無決定性證據一律 `unrecognized`（ADR-0002,已達）。以 throwaway「假第二方法論」adapter fixture 證明新增方法論只需新增 adapter＋指紋表條目、零 Core diff（驗後移除）。方法論各自的剖面呈現機制（剖面欄=ADR-0003 §5）保留在碼、不接新方法論即不啟用。
- **進度（12/02）— T1–T4 全數完成，實作完成待批**（tag `v0.0.5`；437 pytest + 1 環境性 skip（438 collected）+ 283 vitest；tsc/build 綠；**contracts/、backend 產品碼、web/、dashboard/ 全程零 diff**）。✅ 明細：
  - **T1** plugin 骨架＋8 hooks→Event Protocol 對映＋同機 push 迴路（真後端）＋fail-open 八鉤子注入——`collector/`（新目錄，repo 頂層）。
  - **T2** spool 硬化：reliability-spec §5 逐條兌現——dead-letter、repair-on-open、指數退避 1s→60s＋**full jitter 契約 MUST 為產品預設**（R-T2-1）、重啟續傳、413/count/bytes 三元切批、磁碟滿回滾。
  - **T3** reconciler 對帳臂：messages.id 游標＋sessions content-hash 列舉雙腿（F-4 零訊息子 session 補漏）、fact-sig 跨臂去重（不用 event_id 相等——Q4）、SIGKILL 崩潰收斂恆等式（48=42+6+0，slot-exact == importer 終態）、F-R1 讓位規則（ledger live-origin 證據無限期遞延未結束快照）。驗證主場＝沙箱自有 Hermes（錨定表於 task-3-report；design「0 runs」前提已被盤上實測推翻）。
  - **T4** 分發 runbook（`docs/collector-install.md`：wal 掛 CHECKLIST 第一項、day-1 conflict 浪潮＋邊界表、F-R3 寫序、cron 排程匯入 **DEPRECATED**＋一次性 onboarding 保留）、隱私檔次開關（`collector/skeleton.py`，full 預設 per-profile；**指紋通道存活 e2e 已證**——skeleton run 的 superpowers 標章與 fingerprint evidence 照常入面板，文字誠實缺席，後端零改動）、delivered-ledger 有界化（C2：未結束 run 全留／已結束留尾 8）、live e2e 延遲量測（同機環路 hook→SSE **p50≈13–28ms / p95≈18–38ms**，兩輪實測；`latency.json` 落盤）、方法論對稱補測（`tests/test_extensibility_fake_methodology.py`＋`fixtures/fakemethodology/`——「加方法論不動 Core」的 v0.0.4 T-symmetry 對照項，Core 檔 hash 釘選實證）。
- **❌ 未完成（誠實清單）**：**GX10／Docker 全部 NOT RUN**——`docker/CHECKLIST.md` v0.0.5 清單 **0/8**（wal 第一項、F-R3 寫序、活檔併發 U6、sessions UPDATE 形態 U7…）待 Roy host 執行；**U6 沙箱 live 併發未證**（本機無正在寫 state.db 的 Hermes，以凍結快照＋合成同格式 home＋in-process 雙連接覆蓋語意）；U1–U4/U5 插件面 on-host 對照未結；多資料源聚合未啟動（下條）。
- **⏭ 延後(原 v0.0.5 Scope,未刪除)**:Kanban-based 工作流語義、native/未結構化自動呈現——待 OWNER 決定納入第二方法論時啟動。
- **⏭ 仍規劃（未刪除）**：Multi-Datasource / Multi-Instance 聚合——見下條，v0.0.5 範圍已明確不含它（12/02 OWNER 加碼主軸為 collector plugin）。
- **Acceptance**:superpowers run 正確標註、其餘 unrecognized 走一般 Run/Event 視圖且資料完整;假 fixture 證明新增方法論不改 Core——**已達**（`test_extensibility_fake_methodology.py`）；collector 端 Acceptance（buffer 誠實鏈、雙臂冪等合流、fail-open 宿主無感、skeleton 指紋存活、延遲有數）以故障注入＋chaos＋live e2e 逐條實證（reports T1–T4）。
- **Multi-Datasource / Multi-Instance（12/01 補記）**:跨 Argus Instance 聚合瀏覽規劃（Registry 已支援多條目註冊與切換——v0.0.3；聚合視圖本節才開始「實作」，現況如實標 Planned，不假設已存在）。
- **Exit Criteria**:Roy 核准本版交付（tag `v0.0.5`，打在本地倉庫——無 remote；GX10 清單於 host close 與否不阻斷本 tag，依 12/02「GX10 轉選用」裁定）。

### v0.0.6 — Methodology Observability Deepening(依賴 v0.0.5)【✅ 已完成 — Roy 12/03 親批，tag `v0.0.6`】

- **版本編序(Roy 12/02 修正 3)**:本版＝「方法論可觀察度深化」;原 v0.0.6 **Artifact Intelligence 原樣平移為 v0.0.7**(內容零變動,僅動節標題與引用編號);**Advanced Observability 因被擠一洞順延 v0.0.8**(同只動標題)——Roadmap 其餘章節零重排。
- **本版 Scope(Roy 書面指令四重點,design §2)**:①superpowers **step-level 觀察**——15 skills 工作流描述子、phases 狀態/時間/實例/證據、跳過＝**未觀察到**(observed-absence)、重試＝**第 N 次觀察**、返工＝**順序回收**、Subagent Delegation 歸屬;**階段完成宣稱只由 run/worker 狀態事件支撐,skill 名稱永不構成完成證據**;②**三態誠實區分** unrecognized／insufficient-evidence／unknown(全部出自事實流可查事件,不猜測、無 confidence——ADR-0002);③**方法論專屬 UI 分流**——superpowers run 走 cockpit-rail 工作流圖(R6:「畫出來,不是列出來」),其餘走通用 Trace/Events/artifact 誠實空態——**結構級差異**,e2e DOM 斷言;④**Outcome/Verification 線索**——raw 全文確定性正則(test-observed/vcs-observed)歸屬 phase span,成敗只引用事件 `ok` 原值,不解析 exit-code。
- **進度(12/02–12/03)— T1–T5 全數完成**:基線 437 → **545 pytest + 1 環境 skip**;vitest 289 → **332**;tsc/build 綠;**collector/、Event Protocol、Ingestion、Raw/Canonical DDL、 contracts 四檔＋reliability＋storage-policy＋activity-taxonomy 全程零 diff**(紅線測試釘選)——契約觸點僅 semantic-pipeline §10–§13 增補節＋openapi 讀取模型 additive 欄(全 optional、既有 required 零變動,Roy 12/02 已批)。✅ 明細:
  - **T1** `adapters/superpowers.py` WORKFLOW descriptor(15 skills↔phases 表釘)＋`argus/steps.py` 純推導(steps/recognition/hints query-time)＋F-T1-R1 amendment:折疊序 **interrupted/timed_out/含糊→unknown——interrupted 不是完成**(設計 §5.2 鐵律)。
  - **T2** interpretation 表 ＋`recognition` 欄(最小 ALTER 遷移,冪等釘)＋scan_run 判別＋RunDetail additive 接線;E 門＝`/ingest` 正門 → wire steps 實例全部回溯 raw 孿生(非循環 fixture);Core pin 重釘宣告於 commit body。
  - **T3** 契約增補定稿(語義往返零改判;frozen 表面 aggregate+per-component hash 釘);F-T2-R1 讓步退役——wire 改走真 schema 驗證。
  - **T4＋R6** web 雙視圖分流→**cockpit rail 重設計**(Roy 12/02 看 t4 截圖直令;mock 核准→§5.5 amendment):橫向軌道 hero(6 phase 節點＋bootstrap 虛線前節點)、狀態雙重編碼、點弧回收線、右側節點抽屜、hairline 摺疊;**F-T4-R1 MAJOR**(href-hash 撞 router 整頁跳走)playwright 實證後以 button＋details.open＋scrollIntoView 根除,站內 href-hash 跳轉零枚(正則釘死)。
  - **T5** e2e_v006 全套(本刀,連續兩輪全綠)：結構分流(sp-rail 1/0 vs events-page 0/1)、glyph 與 wire 狀態逐節點對照、抽屜時間戳單行(幾何釘)、**F-T4-R1 worker 歸因點擊回歸**(hash 不變＋軌道仍掛＋事實流展開)、**live 時效釘(#6)：同 run 內 insufficient→unrecognized→recognized 時序對照＋record 最後追加之後 marker 入庫 instances 1→3 而 interpretation_id 恆等——證 query-time 派生非讀 record**、空庫對照、五視口×兩視圖零 h-overflow;carried fixes 全落:**CF1**(F-T3-R3 巢狀 strictness 行為級釘 4 站點,逐站 additionalProperties mutation 1:1 RED 實證)、**CF2**(zone-5 通用視圖換文案——「本版驗證線索僅對已識別方法論 run 產出」,退役句「需 v0.0.4+ 的 collector 資料面」grep 釘除)、**CF3**(release label 0.0.6 三處齊動＋APP hash pin 依慣例同 commit 重釘;contract_version 不動——ADR-0004);e2e 新發現 **F-T5-R1**:edge 節點 skill-chip popover 於所有桌面視口溢出視窗(1298>1280),theme.css 兩端 clamp 修＋CSS 釘。延遲:RunDetail-with-steps GET **p50 2.8ms / p95 3.6ms**(N=20,seeded store,`latency-v006.json`;v0.0.5 基線為 hook→SSE 不同量——如實標,無 >10× 觸發)。
- **❌ 未完成(誠實清單)**:**GX10／Docker 全部 NOT RUN**——`docker/CHECKLIST.md` v0.0.6 清單 **0/5**(舊庫就地 ALTER 於 host 複核為頭號項);v0.0.5 清單 0/8 照實未結,本版不宣稱解掉;TEST/VCS **詞彙映射進 dev_activity 仍如實空缺**(§5.3 裁決:命令文本解析不得進 runtime 詞表——契約形狀所限,線索只活在讀取路徑,故 dev_activity 推導路徑零變動);Artifact **producer** 未做(owner 平移 v0.0.7);arm 不對稱(同一中斷 run 歷史匯入讀 unrecognized、live 讀 insufficient——STATUS_MAP 折疊語義僅適 run/worker 層)**登記為觀察事實非 bug**,normalizer 零動;stage_marker 事實流事件不產生(steps/hints 皆派生視圖,重放恆等——ADR-0001 兌現)。
- **⏭ 平移**:原 v0.0.6 Artifact Intelligence → **v0.0.7**(原樣);Advanced Observability → **v0.0.8**(僅動節標題與依賴編號,Roy 修正 3)。
- **Acceptance**:design §9 五條逐條可測已實證(節點/實例 drill 至 raw、負例不落格、三類措辭 grep 釘、recognition 四態矩陣＋「預設改 unrecognized 必須 RED」mutation、兩視圖 DOM 結構差 e2e 斷言)——**已達**;實證細節 `.superpowers/sdd-v006/task-1..5-report.md`＋ledger。
- **Exit Criteria**:Roy 核准本版交付(tag `v0.0.6`,打在本地倉庫——無 remote)。

### v0.0.7 — Artifact Intelligence(依賴 v0.0.6)【✅ 已完成 — 12/03 結算＋tag】

- **Scope**:code changes、files created/modified、plans、reports、test results、build outputs、artifact 關係與 provenance。
- **Acceptance**:任一 run 可回答「這檔案是哪個 worker 在哪個 stage 產的」;來源無此資訊時如實標示。
- **交付摘要(路 A,設計 `2026-12-03-argus-v007-design.md` 核准)**:
  - **T1** `argus/artifacts_grammar.py`(純語法表,雙臂單源)+ normalizer/collector 兩端扇出(完整 args 抽取,先於 200 字元摘錄;`execute_code` 空 key 組＝documented negative)+ importer stored-seq 保留＋尾附(builder-check #2 缺陷終結;R8)。
  - **T2** RunDetail `artifacts[]`(契約唯一 additive 觸點;三泳道配對 evidence→raw_ref 命中序→live 邻接;stage 於 occurrence 層,D3;`ok` 三態含未觀察到)。
  - **T3** UI 檔案軌道取代靜態空卡(laneState 四態、x=occurred_at、drawer 四詞＋跨 run 有界掃描;五視口幾何閘)。
  - **T4** `fixtures/synthetic/artifact_home/`(雙臂素材族)+ `e2e_v007.py`(驗收題＋重放證明,連續兩輪全綠)+ 文件收尾 + release trio **0.0.7**(`interpretation.PRODUCED_BY` 依契約語意**留 @0.0.6**——scan 邏輯本刀零變動)。
  - **盤上**:pytest 614+1／vitest 429 零流失;紅線自檢 `git diff df17faf..HEAD`:contracts=artifacts 區 additive only;events/ingest/semantic-pipeline/taxonomy/maps/skeleton **零 diff**;collector 僅 mapper.py(範圍性解除,設計 §7)。
  - **未結(非沙箱)**:docker/CHECKLIST.md v0.0.7 段 **NOT RUN 0/4**——與歷版未結項同列 Roy host 動作。

### v0.0.7.1 — Superpowers Observability Deepening(依賴 v0.0.7)【✅ Roy 12/04 親批交付】

- **Scope**:ambiguous 第 5 態＋證據分級偵測、Verification 衍生 v2（exit-code 感知，R9）、分級 relations＋巢狀 steps（R14′/R15）、UI 四徽章／步驟展開／驗證面板、Analytics additive＋全流程 fixture 族。
- **Acceptance**:指令書 §8 DoD 10 條（逐條證據＝`.superpowers/sdd-v0071/e2e_v0071.py`，連續兩輪全綠）。
- **交付摘要**（設計 `2026-12-03-argus-v0071-design.md` 核准；五刀）:
  - **T1** `9bc992c` 證據分級偵測＋`ambiguous` 第 5 態（R-C conflicts lift：≥2 DISTINCT STRONG adapter 同場→ambiguity 不再被 `min()` 静默 collapse；舊 stored 值域向後相容，v0.0.6 逐值回歸釘）＋SKILL_STEPS descriptor 凍結（Provenance 標注）。
  - **T2** `55d8680` verification 衍生 v2：RunDetail additive `verifications`；exit_code/status 只在讀取面衍生（`ok` 平面位元組不動）；RED→GREEN 反偽（無 RED→「測試通過；未觀察到 RED」永不宣稱完整 cycle）；自述≠驗證（`self_reported` status 恆 not_observed）。
  - **T3** `0432459` relations 分級（confirmed/inferred＋basis，零時間猜測升格）＋steps 巢狀 additive（v0.0.6 形狀位元組相容）＋R14′ 三層訊號法落地＋R15 註冊表 `argus/check_grammars.py`（衍生碼零工具名）。
  - **T4** `64f947e` 四徽章總覽（run 態≠辨識態≠outcome≠證據完整度，各自獨立來源，單一綠章不存在）、步驟展開 drawer、VerificationPanel；五視口幾何閘＋視覺複核合格。
  - **T5** 本刀 `query.stats_view` additive（verification/rework/tool_calls/avg_step_duration＋每指標 n/missing_n；token/cost＝「來源未提供」恆標）、`fixtures/synthetic/fullflow_home/` 雙臂全流程 fixture 族、九筆承載修復（F-T3-R1…R5／F-T4-R1…R4）、e2e DoD walker、release trio **0.0.7.1**＋文件收尾。
  - **盤上**:pytest **734+1 skip**／vitest **489** 零流失（基線 614+1／417 只增不減）；紅線自證 vs `refs/tags/v0.0.7^{commit}`：events/ingest/semantic-pipeline/taxonomy/maps/skeleton/storage **零 diff**；openapi 僅 additive（enum append ×2＋RunDetail/Stats 欄）；interpretation `PRODUCED_BY` 依 scan 邏輯實際變動（T1）升 `@0.0.7.1`——由來記 CHANGELOG（storage 零 diff 不動）。
  - **未結(非沙箱)**:docker/CHECKLIST.md v0.0.7.1 段 **NOT RUN**——與歷版未結項同列 Roy host 動作。

### v0.0.7.1.1 — System-One 決策模型評估（依賴 v0.0.7.1；docs-only）【✅ 評估版 — 無產品碼】

Owner brief v0.0.7.1.1 評估 Kev-0.8B/4B 能否取代決定性規則做證據判讀。全 360 題（`eval/v00711/` @ `111ffcb`，law-aligned 修訂盤）實測：**RULES 360/360 = 1.000；Kev-0.8B 138/360 = 0.383**，且分歧矩陣 `kev✓rules✗` **= 0**（模型答對集是規則答對集的嚴格子集——零加分），p≥0.8 的自信答 40.6% 錯（不可閾值化），8 題 fabric eslint/tsc banner 全被 prose 騙答 `passed`（reward-hacking 實證）。Kev-4B 本沙箱 INFEASIBLE（bf16 8.3GB>5GB；Q4 投影 ~273h）**未測**，公開發表 .817/.756 亦低於 .90 標竿（引用非實測）。依 brief §3 整合規則落「兩者未達」分支。**裁決＝維持 Deterministic Rules；Kev 不整合；4B 未測登記**——成文化於 ADR-0005（含三條再評估觸發條件）。授權面非阻因：kev repo／權重／Qwen3.5 基座皆 Apache-2.0（已驗）。細目＝`docs/adr/0005-system-one-decision-model-evaluation.md` ＋ `.superpowers/kev-eval/FINAL-REPORT.md`。

### v0.0.8 — Advanced Observability(依賴 v0.0.7)【✅ 已完成 — Roy 12/06 親批，tag `v0.0.8`】

- **Scope**:run duration、token usage(來源有提供時)、tool usage 統計、worker performance、failure analysis、瓶頸辨識、歷史趨勢（跨 runtime 比較連同多 runtime 本體一併延後,見 v0.0.4 改道）。
- **鐵律**:每項統計標示資料來源與可用性,缺失不虛構。
- **Acceptance**:所有數字可展開到產生它的 raw/canonical events。
- **增補(Roy 12/04 開工指令)**:本版另含**進行畫面文字改造**——(1) 全站 UI 文案**全英文**(含後端經 API 上屏之衍生字串);(2) **退場過度括號解釋與小型解釋文字**,語意改由 UI 呈現承載,必要之解釋以後以專門文件承接。既有 version 承諾零重排,本條為附加範疇非替換。設計＝`docs/superpowers/specs/2026-12-04-argus-v008-design.md`(待批)。

### v0.0.8.1 — Superpowers 證據落地（依賴 v0.0.8；插版位=.1 慣例）【✅ 已完成 — Roy 12/06 親批，tag `v0.0.8.1`】

- **動機（Roy 12/05 證據原則）**:「agent 自己講的不算；按 superpowers skill 落地到檔案的才算證據」。verdict/進度宣稱若只存在於聊天文字＝self-reported(恆 not_observed)；存在於 skill 契約產物者＝可對帳之觀察事實。
- **Scope**:superpowers 兩執行模式（`subagent-driven-development` ∥ `executing-plans`）之 workspace 語法——`.superpowers/sdd/<plan>/` 四件套（brief／report＋fix append／review package／留檔測試輸出）＋ ledger 行語法（`Task N: complete`／`fix round R/5`／`Ruling:`／`parked`／`Final review: self-review`／`minor (deferred)`）；`task-done` 機械完成行（指令＋結果內嵌，失敗不記錄＝最強訊號）辨識；per-phase 證據徽章落 cockpit rail／Methodology 區；每枚章可展開至 raw（寫入事件＋ledger 行本體）。衍生＝決定性語法規則（R15 註冊表紀律，零模型、零工具名硬碼於衍生碼）。
- **鐵律承接**:self-report 永不升格（ADR-0002/§10-§13 四態不動）；inline 模式 per-task review＝observed-absence 非猜測；宣稱與檔案內容不符時以檔案為準、分歧如實呈現在檔 evidence entry。
- **Acceptance**:任一 superpowers run 可回答「Task N 號稱完成——支撐它的是哪個檔案的哪一行、由哪個事件觀察到」；無檔案承載處必標 not_observed；mutation 釘（抽樣改 ledger 語法→對應徽章 RED）。
- **Exit Criteria**:Roy 核准交付（tag 本地，無 remote）。開工前先交設計＋implementation plan 經 Roy 確認（§9 慣例）；本版範圍動 superpowers adapter 描述子＋讀取衍生層，collector/Event Protocol 紅線不動。

### v0.0.10 — Methodology Architecture Convergence（MEP Phase 1：Strategy+Specification+Registry）【✅ 已完成 — Roy 12/07 親批，tag `v0.0.10`】

- **依賴**：v0.0.9 收口（批准與否不阻塞規劃；修復期 rebase-on-fixes）。**設計基底**＝Strategy + Specification + Registry（SPL 變異紀律；「Hybrid」一詞退場）；canonical 判準與觸碰清單＝`docs/architecture/methodology-migration.md` §6-§8＋評估雙冊（`docs/evidence/argus-mep-architecture-evaluation.pdf`）。
- **範圍（owner 令）**：①profile 機制落地（純 Python 模組＋列舉式 typed slots，無 runtime schema 驗證器）；②**superpowers 移植成首個完整 Profile**，驗收＝同語料新舊 wire JSON **逐位元組等值金標準**（原版實測對照，非宣稱）；③grammar↔methodology 綁定一等公民（derivator 方法論參數化——§1.1 雙向陷阱的強制修復）；④P-092 sequences＝顯式宣告变异點（設計入冊、實作待零產物方法論需求）；⑤指紋註冊權限單點化（profile identity 段為权威，RuntimeSpec.fingerprints 橋接）。
- **不做**：OpenSpec／Spec Kit 註冊（Q6＝資料決策，暫緩）；YAML/TOML loader；任何外部作者介面。
- **紅線**：Event Protocol／collector／storage DDL 零動；contracts additive＋RE-PIN；v0.0.9 全部釘零流失；三平面法（ADR-0006）為憲法位階。
- **Exit Criteria**：金標準等值證據＋雙席覆核＋交付報告，等 Roy——不翻旗、不 tag、不 merge。**收尾交付（owner 12/07 令）＝v0.0.9＋v0.0.10 合併報告一份（含兩版功能/機制/截圖，格式循 argus-v008-0081-combined-report 先例，PDF）。**
- **進度（12/07，T4 收尾刀＋M4/M5 微刀）— 刀群 M1→M2（＋M3 止刀、M4/M5）全數完成，Roy 12/07 親批**：
  M1 `67313f7`→merged `b1bccd4`（profile 機制：六塊 typed slots＋register-time
  lint＋registry 第 6 片＋§19 純 append）；M2 `da80ee5`+`864839b`+`3173e1d`→
  merged `bc628de`（superpowers 全移植＋金標準 4-way byte-EQUAL
  `e4b868bc…084e9`＋derivator 參數化＋§20＋runtime 中立雙臂實證）；M2 覆核
  **PASS**，唯一 MINOR（M2-1 空釘 freeze pin）就地閉 `3e3a6e1`（可變內槽行＋
  負控制）。覆核結算：M1 **APPROVE WITH MINORS**（M-C/M-D 雙閘 withdraw 兩洞、
  凍結淺不可變、lint scope——全數併 M2 閉）。盤上 pytest **1123 passed＋0
  skipped** ×2 定讞／vitest **971**／tsc 0／build 綠 423.16 kB（web 零 diff）；
  e2e trio v0081 30／v5 23／r5 44 legs 各 ×2（本刀復跑留檔
  `.superpowers/sdd-v010/`）。紅線＝openapi/events/collector/storage/
  interpretation/ingest/sse/normalizers 對 v0.0.9 分支 tip `aca2438` 位元組
  零動；contracts 純 append §19/§20＝免 RE-PIN；**PRODUCED_BY 刻意留
  @0.0.7.1**（scan 邏輯零動——derivator 簽名＝讀取期適配點參數化，預設
  位元組等值；裁決全文見 CHANGELOG v0.0.10 release-trio 節）。
  **未結**：Docker/GX10（CHECKLIST v0.0.10 段 0/6 NOT RUN）；
  P-091 grammar_scoped wire 分支（§20 自宣告留待後刀）；P-092 `sequences`
  槽實作（設計已入冊）；P-093／P-094 皆已閉 12/07（見 v-next 除名記錄）。交付報告＝
  `docs/evidence/argus-v010-delivery-report.md`；收尾交付（合併報告）為
  下一刀。
- **批准結算（12/07，本刀）**：Roy「批准0.0.9, 0.0.10」。M3 止刀
  （`b60a245`，零 commit）＋M4 `8640720`（Tree|List 誤導 affordance 移除，
  owner 裁決）＋M5 `18497f8`（事實閘錨點 chips）併入本版刀群——最終盤
  vitest **988**（971→972→988 零流失）／pytest **1123 原封**／build
  423.45 kB。合併報告重釘重產（tip10＝`d433328` 血統）。tag `v0.0.10`
  由 controller 落地（本刀不切 tag、不 merge）。

### v-next — Carry-forward 觀察正式登記（formal register）

- **本節地位（V 週期終審結算刀，12/05 落）**：先前 carry-forward 項只
  以 ledger 散文行存在（Seat B F-B3／Seat A N-2 點名＝「跨週期脆弱」）。
  自本節起，v-next 觀察以本節為唯一正式登記處；後續刀開工前必查本節。
- **P-091（owner 12/07 裁決：併入 **v0.0.10**＝Strategy+Specification+Registry 移植刀群；本節原凍結令解除、改由 v0.0.10 節治理）**：grammar_scoped 閘拓寬＋Profile loader 代碼階段——實裝 ADR-0006/§18 裁決2（unrecognized run 依註冊 grammar 呈現觀測欄），細目=`docs/architecture/methodology-migration.md` §7(a)/§8。排程＝v0.0.9 結算（W1→U1→F1）之後的插版（.1 慣例，版本號定案待 owner）；Q6 已由 owner 12/06 定向＝要註冊真實外部 Profile（非僅 fixture），且明示**不在 v0.0.9 範圍**——收編為 P-091 出口條件（loader 需一份真實 profile 走通雙軸才算驗證）；人選（Spec Kit／OpenSpec）待 owner 以其工作流實際載體定案。

  結案標準同 v0.0.8 紀律：每項收編時以 commit＋test 雙證據從本節除名。

- **P-091 進度（v0.0.10 T4，12/07）**：**機制部分已併入 v0.0.10**——profile
  loader／typed slots／register 校驗＝M1（`67313f7`→merged `b1bccd4`，§19），
  讀取面單適配點＋§20 read/withdraw/freeze 三法＝M2（`bc628de`）。**未閉**：
  ①`grammar_scoped` §7(a) wire 分支——§20 明文自宣告「belongs to the P-091
  knife with its own wire additions and RE-PIN」，本版刻意不接（金標準＝wire
  零動）；②Q6 真實外部 Profile 註冊雙軸驗證——v0.0.10「不做」項（owner 暫緩，
  人選待定）。本項**除名待** ①②兩腿以 commit＋test 雙證據落地。

| 編號 | 觀察項 | 現盤落點（已復核存在） | 來源 | 收編方向 |
|---|---|---|---|---|
| P-093 | **✅ 已閉（12/07，本表除名記錄見下）** H2-M2：雙 **task-kind** parent 衝突 fixture 未補（代碼正確；現行衝突 fixture 只配 unresolved 類邊，`length===1`→`>=1` 突變全綠＝覆蓋缺口） | `web/src/tasksModel.test.ts`＋`web/src/views/TaskHierarchy.test.ts` 雙 task-kind 衝突 fixture（閉刀 `d19135b`）；`tests/test_v009_h1_tasks.py::test_conflicting_parent_references_surfaced_both_edges_ship`（task+unresolved 腿保留） | h2-review.md 發現1；final-review-A A-4/G-5；final-review-B MINOR-3（本刀入表＝散文化 carry 正式化） | 加一 fixture（兩條已解析 spawn 互衝突）＋突變重跑綠；零代碼改動——**已如數兌現** |
| P-094 | **✅ 已閉（12/07，本表除名記錄見下）** merge commit 之 `Co-authored-by` trailer 政策：v0.0.9 61 commits 中 54 筆精確在冊、7 筆 merge commit 缺（ddf565f、229a448、aa5882a、597fc81、66be429、43d5bc9、dbd3183）——既定事實不改寫歷史；全盤盤點（較本行原宣稱更大）見名冊 | `docs/evidence/v010-p094/inventory.txt`＋`scripts/settle_merge.sh`＋`tests/test_v010_p094_merge_trailer.py`（閉刀 `41bc05d`） | final-review-B §3 MINOR-1 | 裁決沉澱＝不改寫既定事實＋**前瞻統一經 `scripts/settle_merge.sh`**（merge 必帶精確 trailer）——**已如數兌現** |

- **除名記錄（P-094 閉刀，12/07，branch `v0.0.10`）**：**P-094 除名（行保留標閉）**：
  裁決＝**不改寫既定事實＋前瞻統一**。盤點（`41bc05d`，名冊
  `docs/evidence/v010-p094/inventory.txt`）：分支 tip `0221206` 血統 merge commit
  共 31，缺 trailer 者 **30**（登記表原行只數 v0.0.9 刀段 7 筆，全貌如實如左：
  tag `v0.0.8` 段 8、`v0.0.8.1` 段 19、`v0.0.9` 段 26、`v0.0.10` tag 段 28，
  tag 後 M7/M8 結算 merge 再 +2）；唯 `88842ac`（W1）帶 trailer＝`-m` 模板
  給了就有效之實證。缺 trailer 者全部為 ≥1 tag 之祖先，或改寫必級聯波及後代
  （M7/M8 兩筆）＝歷史釘死，**零改寫**（honest ledger：如實入冊不改）。
  永久的修正＝結算 merge 一律 `scripts/settle_merge.sh <branch> "<subject>"`，
  內部精確執行
  `git -c user.name=Roy -c user.email=roych.shao@gmail.com merge --no-ff <branch> -m "<subject>`＋空行＋
  `Co-authored-by: Hermes Agent <noreply@nousresearch.com>"`，髒樹即拒。
  釘＝`tests/test_v010_p094_merge_trailer.py`（純字串斷言，不執行 git；負控制＝
  抽掉 trailer/author 旗標釘即死，`docs/evidence/v010-p094/negative-control.txt`）。
  閘：pytest 1210→**1212 passed＋1 skip** 零流失、`bash -n` 綠（本盤無
  shellcheck，如實記）、opencc 零簡體、後端零 diff。無 tag、無 merge。
- **除名記錄（P-093 閉刀，12/07，branch `v0.0.10`）**：**P-093 除名（行保留標閉）**：
  雙 task-kind parent 衝突 fixture 兩面上 shipped——`web/src/tasksModel.test.ts`
  （§2.4 tree-layout describe，模型面：child 不嵌於任何一腿、branches=3、`edge`
  undefined、兩條 task 類邊 verbatim 帶 raw_ref 出處、anomaly 在列）＋
  `web/src/views/TaskHierarchy.test.ts`（渲染面：三列全可見、零 "Child tasks" 嵌套、
  conflict flag＋兩條 parent 標註首屏都在）。payload＝wire 形狀 projection dict
  （detail 字串逐字取自 derive_tasks，零後端動）。負控制＝scratch worktree 翻
  `edges.length === 1`→`>= 1`（h2-review 突變 M2 本體），僅兩支新釘變紅、其餘 45
  綠＝突變確死（`docs/evidence/v010-p093/negative-control.txt`）。閘：vitest
  992→994 零流失、tsc/build 綠、pytest 1210+1 skip 原封（web-only diff）。
- **除名記錄（v0.0.9 結算刀 F1，12/07，branch `v0.0.9`）**：
  - **Seat B MINOR-2（git 歷史 sentinel 8 測在無 git 检出 ERROR 非 skip）除名**：全部 git 依賴 sentinel 測加
    `pytest.mark.skipif(not (ROOT/".git").exists())` 守門（tests/test_v009_h1_tasks.py ×3、
    test_v009_k1_rework.py ×1、test_v0081_evidence.py ×2、test_v008_usage.py ×2；Seat B 報 7，實查 8——
    第八筆 test_openapi_run_status_payload_additive_shape 同走 `_base_doc()` 之 git show）；有 git 處法律照樣執行。
  - **Seat B MINOR-3（登記紀律：散文 carry 未入表）結案**＝P-093 入表本身（見上）。

- **P-092（owner 12/07：併入 v0.0.10＝顯式宣告的 variability point，移植刀群內設計，不留無名 DSL 洞）**：grammar 段增 `sequences` 槽（事件類偏序規則，載體＝Canonical Event Protocol）——零標準產物方法論（純 TDD）的可觀測路徑；範圍＝profile contract 規格 rev（文件）＋loader 校驗（代碼，併 P-091）＋§18 措辭核對；明細=`docs/architecture/methodology-migration.md` Q7。
  **進度（v0.0.10 T4，12/07）＝設計已入冊**（v0.0.10 節範圍④＋§19 六塊
  grammar 段無 sequences 槽之現狀如實承載——零產物方法論目前仍走
  Canonical Event 一般視圖）；**實作未起**，觸發條件（零產物方法論需求
  出現）未成立，本項維持開放。

- **除名記錄（v0.0.9 刀 N1，12/06，branch `v0.0.9-n1`）**——結案標準 commit＋test/渲染雙證據逐項核實後除名：
  - **M-B4** 除名：修復 `a7aeef4`（`{" "}` 載體＋註解）；測試 `web/src/views/SuperpowersWorkflow.test.ts`
    （renderToStaticMarkup 渲染文字釘×2，抽掉 `{" "}` 即 RED＝實測）；渲染實證
    `docs/evidence/v009-n1/n1-01-mb4-rail-foot-1440.png`（innerText 逐字＝"…skills: Not observed…"）。
  - **F-FIN-B1** 除名：裁決＝幽靈類**不需要**→移除 class（未補無意義 CSS，指令 B 紅條）`27c31b1`；
    測試 `web/src/components/components.test.ts` F-FIN-B1 段：primitives 全 ds-* token 掃描（theme.css
    宣告或缺引 allowlist，ds-section/ds-tooltip＝R1 在案無樣式 hook 引註豁免）＋幽靈復歸即 RED（實測 3 釘斃）；
    全 chip 變體（6 tone×sm/md+disabled）雙編碼釘綠；evidence-tier chips 走 `.sdd-tier`，零觸碰。
  - **F-FIN-B2** 除名：`b9580f3`（describe 措辭 five→six，`RUN_TABLE_COLUMNS`=6 核對）；鄰近斷言復核＝
    Duration 面已由同檔 R3b 重釘段覆蓋，無殘留 stale，未擴大戰區（指令 C）。
  - **1.D wt-seg ≤390 slivers 例外＝複審後維持登記（非除名、非靜默）**：`4aaca15`＋
    `docs/evidence/v009-n1/`（facts.json＝0 紅：盤上 6 枚 <24px slivers 重現、≥24px 段 40px 命中柱
    elementFromPoint 零失、鍵盤聚焦＋Enter 翻 aria-pressed 實測）。不收編理由＝無靶修可加寬命中而不致
    段間互搶（後 DOM 兄弟勝重疊）＝破無碰撞保證；例外文本存 `.superpowers/sdd-v008/v3-exceptions.json`。
  - **1.D zone-6 行高 +10px 決策＝複審後維持原 trade-off（非除名）**：同 commit 實測 dense 列
    min=max=40px×20、390/360 hscroll=0、可聚焦——V3 密度註記無回歸證據，維持不動。

### v0.0.11 — Hermes Kanban Methodology（Q6 改定義，owner 12/07 令；**未開工**）

- **Superseded 鏈**：本節取代「Q6＝Spec Kit／OpenSpec 外部 profile」（v0.0.10「不做」項、P-091 出口條件②、MEP 研究報告 Q6 行——原文不改寫，以此節為準）。Kanban 是 Hermes **自有**載體＝脫離「外部方法論證據取得不確定」的風險，符合「不製造虛構證據」律（資料源為本機 kanban DB＋kanban 工具事件，皆實際可取）。
- **範圍（初稿，開工前經設計刀定稿）**：①**kanban 方法論 declarative profile**（identity：kanban 事件/DB 指紋；grammar：task 生命週期 kol—triage/todo/running/blocked/review/done＋comment/attachment 證據語法；workflow lanes＝kanban 狀態機映射）；②**專屬 Kanban UI**（board 視圖：欄＝狀態、卡＝task、父子依賴邊呈現，事實層鐵律沿用：只畫已觀察到的欄位，缺失如實 not_observed）；③**live 更新**（SSE 既有通道，kanban 事件流入→看板即時重繪；零新 transport）。
- **紅線**：kanban DB 為 Hermes 主機資產——Argus 讀取路徑走既有 normalizer/importer 接縫，**不直連 host sqlite**（沙箱隔離實情）；Event Protocol/collector/storage DDL 零動；contracts additive＋RE-PIN。
- **程序**：大版本慣例＝superpowers SDD 全流程（設計刀→plan→刀群→覆核→ledger→交付報告等批）。Q6 雙軸驗證（真實 profile 走通 identity/observation）由本刀群承接，P-091 出口條件②至此有解。

### v1.0.0 — Production-ready Agent Observability Platform

- **Criteria**:穩定獨立部署、**Runtime/Methodology 擴充接縫經測試證明**（至 v1.0.0 現況＝Hermes + superpowers/unrecognized,多源為接縫驗證通過後的擴充,見 v0.0.4/0.0.5 改道）、完整 Trace/Replay、Raw/Canonical 管理、Artifact tracking、Datasource management、基本 Analytics、文件/測試/升級/備份、Integration/Normalizer/Adapter 介面凍結、**Agent→Backend authentication 與權限邊界**。

## 已定案 vs 待驗證

**已定案(本文件)**:六段管線職責分工;Collector System=Integration+Ingestion 總稱(12/01 改名,職責劃分同前);Datasource=對 Backend 不是對 Runtime;Raw/Canonical 分離;雙匯入路徑同模型;read-only;OTLP 暫不實作。
**已定案(11/30 補記)**:API contract 格式=OpenAPI;事件採**扁平 CanonicalEvent+tree-reference**,不採 OTel 三層包覆(設計=docs/superpowers/specs/2026-11-30-argus-v002-kickoff.md)。
**已定案(11/30 補記 2,架構校準;Roy 裁決)**:解釋層與事實流分離、改判走 revision 鏈不覆蓋(ADR-0001);方法論辨識只用決定性證據 fingerprint/declared、無命中一律 unrecognized、不做 confidence 分數與行為推論(ADR-0002);methodology 欄開放化與 stage_marker 退場的方向(ADR-0003);契約版本走 capabilities 協商(ADR-0004);hephaestus 自路線圖除名;非開發 run 照常顯示＋標註。
**已定案(v0.0.2 收口)**:Event Protocol 欄位級細節(9 kind 定稿)、Idempotency/ordering 機制(reliability-spec 刀4)、Ingestion API 形態(HTTP POST 批)。
**待 v0.0.3 定案**:技術選型全部(React/SSE/Docker 等皆 proposed)。
**待未來驗證**:OTLP 相容性、多 Argus Instance  federated 查詢、Claude Code/Codex 實際可攔的資料面。

## 開發管理要求

- 每版必須有 Goals / Scope / Deliverables / Dependencies / Acceptance Criteria / Exit Criteria;依賴如各節標記,前置未完成不實作後續。
- 插版位慣例（Roy 12/02 修正 3＋12/03 啟用）：兩條主軸版本之間需修訂時用 **.1 位**（v0.0.5.1、v0.0.6.1…）；v0.0.6.1＝datasource 快捷切換（✅ 12/03 交付）。v0.0.6.1 修訂輪：跨 origin 讀取**依設計啟用**（principles 表第 5 條＝一個 Dashboard 連多 Instance；backend 掛 GET/HEAD-only 窄 CORS、無 credentials，e2e 已改以純產品 app 驗證）；認證仍是未結項（v1.0.0 authentication-boundary）。
- 版本字串紅線例外（v0.0.5 R-T4-1／v0.0.6 FB-02 成文化）：release label 三層（query.py RELEASE_VERSION、app.py FastAPI version、釘選測試）隨版 bump 屬**允許觸碰**，受 hash-pin 之檔在當刀 commit 內按其 UPDATE 慣例重釘；除該三行外紅線仍零 diff。
- 不得跳過前版驗收;未實作的功能不得標示為已完成。
- 本版(ROADMAP v3)僅更新規劃,未動任何功能程式碼。

### v0.0.9 — Task Hierarchy · Rework Analysis · Workflow Visualization · UI Refinement(依賴 v0.0.8.1)【✅ 已完成 — Roy 12/07 親批，tag `v0.0.9`；指令書 `docs/instructions/2026-12-06-argus-v009-instruction.txt`＝範圍 canonical】

- **Scope(指令五群組,逐字映射=設計 `2026-12-06-argus-v009-design.md`)**:①v-next register 清帳(M-B4/F-FIN-B1/B2＋wt-seg/zone-6 複審條款);②Task Hierarchy——read-time 投影,包含邊**只認 session-FK**(worker_spawned.parent_worker_id),task-level 父邊/依賴邊無顯式事件＝**Not observed**(缺口如實登記,不做假欄位);③Rework——三決定性訊號(ledger `fix round` 語法 v0.0.8.1／order_notes 退位／failed→re-run 鏈),attempt-sequence 可展開、禁同名單純重複計數、無分母不造 rate;④Workflow visualization——lane/平行/序列/依賴連接詞法(實線=顯式、虛線=不可證、永不由順序造因果);⑤UI refinement——閱讀序 §5.2、360px、渲染截圖覆核。
- **紅線**:collector/Event Protocol 零動(全憑既有事實)、openapi additive＋RE-PIN、三分離/缺失四態/三級證據/無 LLM/視覺身分全部承接、既有 v0.0.8/0.0.8.1 釘零流失。
- **Acceptance**:指令 §1-§5 各 Acceptance 小節逐條＋§6 驗證矩陣＋§7 交付報告十一點。
- **刀路**:N1∥H1→H2∥K1→W1→U1→F1(雙席)。Docker/GX10 照指令 NOT RUN。
- **Exit Criteria**:交付報告產出、等 Roy——不翻旗、不 tag、不 merge。
- **進度（12/07，T4 收尾刀；批准結算 12/07）— 刀群 N1∥H1→K1∥H2→W1→U1(+修復刀)→F1(雙席) 全數完成，Roy 12/07 親批（tag `v0.0.9`@`aca2438` 由 controller 落地；本節正文結算刀零修訂必要——M4/M5 屬 v0.0.10 刀群，本版交付面未動）**：
  盤上 pytest **1039 passed＋0 skipped**（本盤定讞）／vitest **971**（812→869→948→962→965→971 只增不減）／
  tsc 0／build 綠 423.16 kB；e2e_v0081 30 legs ×2＋e2e_v5 23 legs ×2 全綠位元組等值（event-id 雜湊
  caveat 見交付報告點 7）；§5.4 渲染矩陣 65 legs 0 RED（`docs/evidence/v009-u1/`）。
  紅線＝events/collector/storage/interpretation 對 tag 位元組零動；openapi 純 additive RE-PIN
  `bfea40b9…`；**PRODUCED_BY 刻意留 @0.0.7.1**（讀取期衍生不動 scan 邏輯——裁決見 CHANGELOG
  v0.0.9 release-trio 節）。**A-1 已閉（12/07 owner 裁決 A，T4 刀間 steering 收編）**：r5 走查器 3 紅
  （48 CJK＝5 demo 語料 task 標題＝源數據渲染，非本版引入）經**結構性豁免**（探針 scope 恰排除
  task-node／task-edges 資料載體＝3A 血統，chrome 面照掃）→ e2e_v008_r5 **44/44 ALL GREEN**
  （裁決原文＋walker 改動 `7d6df37`；三走查器 30＋23＋44 全綠）。**未結**：Docker/GX10（CHECKLIST
  v0.0.9 段 0/6 NOT RUN）；P-093（雙 task-kind parent 衝突 fixture）已閉 12/07
  （v-next 除名記錄），P-094（merge trailer 政策）已閉 12/07——全血統 30 筆
  缺 trailer merge 如實入冊不改寫，前瞻經 `scripts/settle_merge.sh`（v-next 除名記錄）；
  P-091/P-092 維持凍結待 MEP 裁決。交付報告＝`docs/evidence/argus-v009-delivery-report.md`；
  批准套件＝`docs/evidence/argus-v009-approval-package.pdf`。

<!-- ledger-insert v-next P-091 2026-12-06 -->

- **P-095（架構裁決歸檔，12/07）**：Microkernel（插件總線）正式列為 **REJECTED**——依 `argus/runtimes_registry.py:31-33` 反插件裁決＋fakeflow 零-Core 擴充實證（tests/test_extensibility_fake_methodology.py），本倉任何刀不得重啟此議。

<!-- ledger-insert v0.0.10.2 2026-12-10 -->

- **v0.0.10.2（誠實性插版，12/10）**：v0.0.11 回退後 v0.0.10.x 線行為修正——H1 未登記 end_reason 措辭→unknown、H2 goal-less delegate 不再虛構 plan_task、U1 honest-unknown census（/census，ADR-0005 觸發條件 1 量測軌）；契約 §22 純附加（H6/H7 登記）。H3/H4 屬紅線檔，另刀待批。plan+ledger＝`docs/superpowers/plans/2026-12-10-v00102-honesty.md`。

- **H4 tool_result 三態化＝已閉（12/10，owner「H4做」批准即 RE-PIN 授權）**：
  `ok ∈ {true,false,absent}`，寫面兩臂＋openapi 放寬＋sentinel 全套
  re-key 完成；ledger＝`plans/2026-12-10-v00102-h4-tristate.md`。
- **除名記錄（12/10 owner 裁決「P-091，92 都不做，可刪」）**：**P-091 與
  P-092 自 v-next register 除名**——非完成結案，係 **owner 主動裁撤**
  （Profile 移植 wire 分支＋sequences 槽方向不再走；已完成之機制部分
  M1/M2 照常留在 v0.0.10 血統，不動）。此二項不再作為開放項計入。
