# Argus v0.0.8 — Advanced Observability ＋ 全英文化（設計書）

日期：2026-12-04｜基準：branch `v0.0.8` @ tag `v0.0.7.1`（HEAD `bed586d`，盤上 734+1 pytest／495 vitest 全綠，實跑復核）
依據：ROADMAP v0.0.8 節＋Roy 12/04 開工指令（口述）：v0.0.8 開工，**另加進行畫面文字改造——(1) 全英文；(2) 不得有過度括號解釋與小型解釋文字；解釋改由 UI 呈現承載，真需要時以後寫專門 doc**。

---

## 1. 技術評估（read-only 雙席審計原文摘要，file:line 已核）

### 1.1 v0.0.8 範圍既有能力分類（指令要求：不得重發明已有能力）

| v0.0.8 範圍項 | 現況 | 證據 |
|---|---|---|
| run duration | **已實作**（stats avg/p50＋per-run started/ended） | `argus/backend/query.py:1169-1177,1233-1235` |
| token usage（來源有提供時） | 部分＝誠實缺席已釘（`value:null, missing_n:runs, reason` 常數）；事件契約無 token 欄，collector 明確跳過 usage hooks | `query.py:68,1266-1269`；`collector/plugin_entry.py:60` |
| tool usage 統計 | 部分＝總數有、**跨 run 依工具名聚合缺** | `query.py:1182-1183,1250` |
| worker performance | 部分＝per-run worker 明細有、**stats 級聚合缺** | `query.py:156-166,226-258` |
| failure analysis | 部分＝by_status.failed／verification failed／rework 計數有；**原因歸屬依措辭鐵律刻意不做** | `query.py:1146,1152-1154,1132-1133`；`contracts/semantic-pipeline.md:236-238` |
| bottleneck 辨識 | **缺**（零命中） | grep `bottleneck` 0 hits |
| 歷史趨勢 | **缺**（僅 window since/until；跨 runtime 比較依 v0.0.4 改道延後＝本版亦不做） | `query.py:1220,1236`；ROADMAP:217 |

鐵律承接：全部新指標＝**讀取期純衍生**，不入 storage、不入 revision 比較元組（R-B，`semantic-pipeline.md:187-191,243-251`；實作釘 `interpretation.py:83-84,249-251`）。每項統計掛來源與可用性（n/missing_n），缺失不虛構。Acceptance＝每個數字可展開到產生它的 raw/canonical events（沿 `stats_view` 現行 provenance 路徑）。

### 1.2 英文化盤點（改造面計數）

**前端**（`web/src`，產出碼 26 檔）：**372 處／312 去重字串**（計數已排除註解）。兩個慣例並存＝(a) model 層 copy tables（`outcomeModel.ts:30-46`、`stepsModel.ts:46`、`artifactsModel.ts:378-424`、`datasourceView.ts:26-28`、`VerificationPanel.tsx:30-68`）＋(b) 視圖內聯 JSX 硬字串（多數）。跑表欄頭已是英文（`RunsList.tsx:34`）。`index.html:2` `lang="zh-Hant"` 要改。日期/數字格式化**無 zh 綁定**（`Intl.DateTimeFormat(undefined,…)` 系統語系，`shared.tsx:133`）——僅剩 `StatsCards.tsx:103-106` 秒/分/小時單位字。測試曝險：**18 檔 128 行 vitest** 釘死中文（86 精確＋42 包含）＋3 檔源碼掃描釘（`redact.test.ts:492`、`truncate.test.ts:90,93`、`viewsMigration.test.ts:52`）；e2e＝gitignored scratch 每刀重建，非門檻。

**後端經 API 上屏的字串**（要一起轉，否則面板仍吐中文）：
| 字串 | 產生處 | 契約位置 | 釘選 |
|---|---|---|---|
| 「命令正常結束，結果未觀察到」 | `check_grammars.py:51`→`steps.py:1120` | openapi:1203 **逐字引用** | 6 精確斷言 |
| 「來源未提供（事件契約無 token/cost 欄位）」 | `query.py:68` | openapi:1680 逐字引用 | 6 斷言（走常數 import＝單點改） |
| relations basis 內 zh 片段（時間接近/缺 child session/…） | `query.py:732-938` | RelationEdge.basis（必填欄） | 2 子串斷言 |
| **52 條 SKILL_STEPS 步驟標題**（「Step 1 驗證全套測試通過」…） | `adapters/superpowers.py:248-431` | openapi:1391-1407「**SKILL.md wording verbatim**」 | 全表凍結釘 `test_v0071_detection.py:374` |
| outcome/unrecognized 標籤 | 前端所屬（`outcomeModel.ts:36` 等） | `semantic-pipeline.md:167-170` 明文**顯示措辭非契約** | vitest，可自由改 |
| demo/synthetic 語料中文 | `argus/demo.py`、`fixtures/**/build.py` | **資料內容非 UI 文案**（run 標題/對話原文） | 建議不動（開放項 3） |

**紅線分析**：openapi 19 行 zh 全在 description 文字（零 example 鍵、零 schema/enum 形狀變動）→ 屬「非形狀」編輯，走**既准的 RE-PIN 協定**同刀宣告（`test_storage_migration_v006.py:31-33` UPDATE-owner 慣例）。`semantic-pipeline.md` §1–§9 有逐字lint 釘（`test_contracts.py:922-923`）→ 鐵律原文**不動**，英文化以**新增增補節（§14）**宣告「UI 產品文案語言＝英文；state→wording 映射法依然適用」＝每版批准的 additive 路線。collector／Event Protocol／storage／steps 演算法本版零 diff（除開放項 1 之 B 分支）。

⚠ 審計抓出的既存矛盾（顺手修，屬缺陷非新增範圍）：52 條 descriptor 標題現為中文**轉述**，與自身契約宣稱「SKILL.md verbatim」衝突（superpowers SKILL.md 原文是英文）→ 轉英文逐字＝同時修復 provenance 法（開放項 2，建議採行）。

---

## 2. 範圍與刀路（草案，批准後才動產品碼）

**刀數＝4＋收尾**（品質優先，逐刀 plan→implementer→reviewer→ledger，SDD 全流程）：

- **T1 Backend Analytics 深化**：`stats_view` additive——per-tool 聚合（呼叫數/成功率/耗時 p50）、worker performance 聚合、failure facets（依 status/verification/exit-code 分佈，**不做原因歸屬**）、bottleneck 辨識（純計時衍生：最慢 stage/step/tool、rework 熱點＝計數非宣稱）、trends 時間序列（read-time 分桶，粒度自動：≤7 天=hour、≤90 天=day；範圍僅同 store 歷史）。openapi additive＋分母誠實欄。驗收＝每數字展開到 events。
- **T2 前端全英文化**：312 字串轉英＋**括號解釋與小字解說全面退場**（含「（目前）」「事件流（Events）」類雙語殘留、說明句；語意改由 badge 形狀/位置/title 承載）；`lang="en"`；vitest 128 行釘同步翻新＋新增**源碼掃描釘**：rendered copy 零 CJK、零「（…）」解釋模式（防復發，沿用 `redact.test.ts` 源碼掃描先例）。
- **T3 後端上屏字串轉英**：basis/reason/relations 片段＋52 標題改 SKILL.md 英文逐字（解 provenance 矛盾）；openapi description 引用改寫＋宣告 RE-PIN；`semantic-pipeline.md` 增補 §14（UI 文案語言英文化裁決，additive）；pytest 6+6+2 斷言單點翻新。
- **T4 前端 Analytics 視圖**：StatsCards 延伸＋trends 圖（原創手繪 SVG，零圖庫依賴，依 vector-illustration 慣例）＋瓶頸/失敗分佈面板；五視口幾何閘照舊。
- **T5 收尾刀**：release trio 0.0.8、e2e DoD walker（本版 DoD：①stats 新欄位逐項可展開到 events ②全站 UI chrome 零 CJK（資料欄位免；自動掃描）③零括號解釋模式 ④基線零流失）、CHANGELOG/README/ROADMAP 翻 ✅、CHECKLIST 段（Docker/GX10 NOT RUN by convention）。

**紅線自證**（每刀 diff 覆核）：collector、argus/events.py、storage、normalizers、activity-map 零 diff；openapi 僅 additive＋已宣告之 description RE-PIN；interpretation 比較元組不動。
**基線**：734+1 pytest／495 vitest 只增不減。

## 3. 開放項（僅 owner 可裁，回代號即可）

1. **token usage**：要做成真的統計就得在事件契約加 token 欄＝動 Event Protocol 紅線＋collector 接 usage hooks（資料在 Hermes state.db 有，v0.0.5 明確排除）。A＝本版維持「來源未提供」誠實標不動（推薦，紅線乾淨）；B＝加 optional 欄（契約 additive，多兩工作面）。
2. **52 步驟標題**：A＝轉英文 SKILL.md 逐字（推薦——同時修復契約 provenance 矛盾）；B＝維持現狀。
3. **demo/合成語料**：A＝維持中文不動（推薦——那是 run 的「資料」不是介面文案；真實 hermes run 標題本來就有中文明亂）；B＝連語料一起英文化（工時 +，驗證意義低）。
4. **failure analysis 深度**：A＝計數/分佈 facets，原因永不歸屬（推薦——沿 v0.0.7.1 措辭鐵律）；B＝要歸屬就得重開鐵律討論，建議另版提案。

批准（例：「1A 2A 3A 4A」）後我開 T1 的 implementation plan 並動工；design doc 此刻已 docs-only 入 repo 待批。

---

## 4. 裁決（Roy 12/04：1B 2A 3A 4A）

- **1B（範圍擴大）**：事件契約加 **optional `usage` 鍵**（走 R7 紀律：挂 `run_status` 終態 payload，required 清單不動，9 kind 詞彙表不動）。資料源已盤上驗證：沙箱 Hermes `state.db` 有 `session_model_usage` 表（per model：input/output/cache_read/cache_write/reasoning_tokens、estimated/actual_cost_usd、cost_source）與 sessions 同名列。落點：import 臂＝`argus/backend/normalizers/hermes.py` run_status 發射處聚合 `SUM(session_model_usage)`；live 臂＝`collector/plugin_entry.py` 終態事件 enrich（spool.py 紅線檔零動）。absent≠0（無鍵→missing_n++）。stats 新增 token 聚合走讀取期衍生（R-B）。**紅線宣告**：本版 events.py／openapi Event Protocol 由「零 diff」改為「additive-only＋已宣告 RE-PIN」（owner 1B 授權，寫入 CHANGELOG＋RE-PIN 註解）。
- **2A**：52 條 descriptor 標題→SKILL.md 英文逐字（provenance 矛盾修復）。
- **3A**：demo/合成語料維持原樣（資料非文案）。
- **4A**：failure analysis＝計數/分佈面，原因歸屬不做（鐵律沿用）。

## 5. 指令增補（Roy 12/04，T4 在飛時 steer 注入）

**前端 UI 層次化**：除 Overview 頁豁免外，任何畫面不得一開始就呈現大量資訊——漸進揭露：主要資訊默認可見，次要細節收進既有交互載體（展開抽屜／分頁／row-expand／title／tier chip），不新增 UI 概念族。與 §4 括號退場同哲學：語意由呈現結構承載。落地分界：T4 對其正在轉譯之畫面順手層次化（不动版面拓撲）；超出文案面之重設計需求＝T4 report「Hierarchy conflicts」清單→ controller 路由 T5 或獨立 amendment 刀。

## 6. UI/UX Redesign 增補（Roy 12/04 指令書＝canonical；mockups 已批為 style/IA anchor）

**性質**：Layout＋Information Architecture 重組，非配色調整。色板教義不動（white-first、gruvbox、棕=重要互動、零 SaaS 藍）；新增設計系統刻度：Typography 六級（26 display / 19 h1 / 16 h2 / 13 body / 12 small / 10.5 caps-label，數字 tabular）；Spacing 4/8/16/26；Section 系統＝大寫微標籤＋髮絲分隔線＋Panel，**降低 Card 使用密度**（card 只承載真邊界語意）；狀態色雙載規則不動。
**Dashboard**＝四區 12-col：①連續不等寬 KPI 帶（Total+組成棒｜Success｜Failure｜P50/avg｜Tokens 誠實態）②Trends（座標/圖例/tooltip/空態）＋Methodology＋Run status ③Tool/Worker performance ④Failure analysis／Bottlenecks／Rework。禁同質小卡陣列。
**Runs Explorer**＝表格主介面（名稱/狀態/方法論/Runtime/Duration/Started）＋搜尋/篩選 chip；master-detail ≥1280，未選中＝指引面板非空白；窄屏分頁式。
**Run Detail**＝六區：Summary／Workflow 雙軌時間比例軌道（run 軌＋stage 段，可點擊過濾）／Events（按 kind 摺疊密度）／Event Inspector（行內展開、禁 modal、evidence 錨點可跳 canonical）／Artifacts 三態軌道／Methodology Analysis（右欄，verification 表格化）。
**鐵律承接**：後端/storage/事件契約/API schema 零動；指標定義零動；缺≠0 語義零動；EN only；既有行為測試保留（版面釘隨刀翻新须有理由）；三張 anchor 中數值為 demo 實取，實作接真 API。
**刀路 R1–R5（plan 已增補）**：R1 design-system 層（tokens/theme/共用元件）→ R2 Dashboard → R3 Runs → R4 Run Detail → R5 響應式矩陣＋一致性檢查＋收尾重驗。批准包重出（v0.0.8 含重設計一併批）。

## 7. Post-Review Refinement 增補（Roy 12/05 審查意見＝canonical，刀路 V1–V5）

批准包 v2 未批准；Roy 發六類審查意見，全部納入 v0.0.8 分支（不升版、不 tag、不 merge、不自批）。計畫＝`docs/superpowers/plans/2026-12-05-argus-v008-vcycle.md`。

**7.1 Duration Validity Law（後端，審查 §1）**：判讀層單一法則——雙端點可解析且 delta ≥ 0 ⇒ 有效；delta < 0 ⇒ INVALID（clock skew）；端點 missing/null ⇒ UNMEASURED（鍵缺席，絕不填 0）；**戳在但不可解析（malformed）⇒ INVALID**（controller 裁定 12/05，N-1：malformed 與「未完成」分流計數較不誤導——皆入 invalid_n）；zero ⇒ 有效實測。INVALID/UNMEASURED 永不進入任何聚合（duration facet、trends、worker_perf、by_tool、avg_step、list duration_ms、時間軸段寬）。**原始事件零覆寫**（全部修復住讀取衍生路徑，regression 釘＝stats 呼叫前後 canonical 列逐字節等值）；naive ISO 戳讀取期視同 UTC（收編 F-T2-R12）；malformed ⇒ 不造 span、誠實計數、不得 500。契約觸點＝openapi stats facet 純 additive optional 鍵（`duration.invalid_n` ⊆ missing_n——既有鍵語義不動），Event Protocol 零 diff、RE-PIN 慣例。missing ≠ 0 ≠ invalid 三帳分開呈現。

**7.2 Run Detail 資訊架構重排（審查 §2）**：新閱讀序六區＝Run Overview（任務/狀態/Duration/Model/Workers）→ Execution Timeline（雙軌＋碰撞處理保留）→ Methodology（方法論專屬 UI＝cockpit rail 轉為本區載體；階段/證據/符合程度）→ Artifacts（實際產出突顯）→ Verification（結果＋證據，原右欄區塊遷入）→ Raw Events（末位；搜尋＋kind/stage/worker 篩選＋可展開列＋行內 inspector）。主要內容欄 vs 次要 inspector 層級明確；首屏密度預算＝只展開區 1–2；觀測性零損失（徽章/五態/缺≠0/evidence drill 全保留）；**非配色改動**——區拓撲＋閱讀序＋密度為交付物，before/after 截圖證明。

**7.3 Responsive & Accessibility（審查 §3）**：五視口矩陣零溢出閘延續；主要互動控制項觸控高度 ≥40px（清結 M-B3 舊帳×2＋新面同標）；鍵盤全可操作（tab order、focus-visible、Enter/Space、aria-expanded、tooltip/摺疊區免滑鼠路徑）；欄位擠壓/截斷法（0.0.4.1）延續。

**7.4 Edge corpus（審查 §4）**：大量 events（10k 級，實測表現如實標）、長時間 run、多 worker 並行、tool failure/retry/rework、缺 usage/duration/verification、zero-duration、clock skew、malformed timestamps、empty/loading/error states。総則＝缺失不得產生誤導分析（分母＋n/missing_n/invalid_n 逐面誠實）。

**7.5a Trend 連接裁決（Roy 12/05 steer，V1/V2 在飛時）**：Trend 線必須視覺連續（「不連起來怎麼叫 Trend」）。count 系（runs_n/failed_n/tool_calls）＝資料窗內全桶實數，無事件桶為**真 0**（窗為全語料 cohort，`sum(runs_n)==totals.runs` 恆等式既成——0＝此庫此窗確實無啟動，非虛構；datasource 範圍誠實由頁首 datasource 身分承擔）；usage/token 系＝真未觀察維持 null，斷口以**虛線 bridge** 連接相鄰實點（bridge＝視覺連續、非資料連續，hover 標注 interpolated range；缺≠0 教義在此以虛線承載）。原 carrier-less gap-ring（count 系）與折斷釘退場，`trendModel.test.ts`／pytest trends 釘依裁決翻新並逐條記理由。落點＝V1b＋V2b。

**7.5 品質閘與交付（審查 §5–§6）**：Event contracts 保留；OpenAPI 僅 backward-compatible additive；pytest/vitest/e2e 全綠＋基線零流失；新增 regression tests；各視口實渲染檢查；交付包 v3 含改版前後截圖＋逐條審查意見完成狀態表＋diff/commit 清單＋未解問題如實列。
