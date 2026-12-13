# Changelog

All versions ship as annotated tags on the branch history (pushed to
`roychshao/Argus`); per-blade detail lives in [`docs/ROADMAP.md`](docs/ROADMAP.md).

## v0.0.11 — collector 重組＋repo 清理＋client skill 入 repo — 2026-12-13

- **collector 重組（Route B）**：全砍挖空的 Hermes live collector 以 standalone
  最小版重組進 `collector/hermes/`（8 observer hooks → CanonicalEvent →
  `POST /ingest`；stdlib-only、不 import `argus`，host 端免裝 Argus）。其他
  runtime collector 當 sibling 目錄留位。
- **client skill 入 repo**：`skills/argus-profile-forge/`（forge＋匯入 profile）。
- **README 重寫**：新增 Docker 啟動 backend+dashboard、各 runtime 裝 collector
  plugin（目前只有 hermes）、client 端裝 skill＋匯入 profile 三節。
- **清理**：砍 SDD 過程文件 `docs/superpowers/`（35 plans＋15 specs；結論已於
  vault／本 CHANGELOG／ROADMAP 記錄）＋過時 `docs/collector-install.md`
  （引用已砍舊 collector 檔、新 README 已涵蓋安裝）。
- backend API 版本不變（`0.0.10.3`）——bump 會動 `/api/v1/instance` → golden
  digest（紅線，待 Roy 簽核＋全 harness re-pin 才跳）。
- 驗證：全套 413 passed/0F、`hermes plugins validate`＋`doctor collector/hermes/`
  綠（8 hooks registered）、E2E 真跑通（事件落地＋`/api/v1/runs` 可查）。

## v0.0.10.2 — 誠實性插版（Stage-0 honesty blade）— 2026-12-10

owner 12/10「開」批准（System 1 pivot 路線圖階段 0）。v0.0.11 回退
（`f7b0341`）後 v0.0.10.x 線上的行為修正插版，慣例先例 v0.0.8.1/
v0.0.10.1。三處「把不知道當成已知」的靜默預設改為誠實輸出：

- **H1** `runtimes/hermes.py`：`end_reason` 為映射外未登記措辭 →
  `unknown`（原借用 `done`）。已知語料 0 觸發（census 見 plan 檔）
  ＝golden 中性。
- **H2** `adapters/superpowers.py`：無 goal／無 child title 的委派 stage
  保留出廠 `kind="other"`（原虛構 `plan_task` 入任務平面）。
  既有行為釘 `test_unlinked_delegate_defaults_to_plan_task` →
  re-key `test_unlinked_delegate_stays_unlabeled`（nameset diff＝該行，
  於此披露）。
- **U1** `dashboard/plugin_api.py`：新增 honest-unknown census
  （`GET /census`，純函數 `census_from_runs`）——ADR-0005 觸發條件 1 的
  量測軌。零 wire 面觸碰。
- 契約：**§22 純附加**（H6 400 截斷登記、H7 recognition 第五態追碼補記；
  §1–§21 verbatim 紀律遵守——行內插入觸犯 §15/16/19 加性守衛後改走
  append 節，教訓入 ledger）。
- **H3** `collector/skeleton.py`：指紋掃描 fail-open **轉為有聲**（warnings.warn；
  回傳值與全部 wire 位元組不動）——指紋通道故障不再冒充「合法未識別」。
  紅線採 DECLARED AMENDMENT 慣例（三份 sentinel 腿 h1/k1/v0081 補 arm＋
  授權引用，行為級 keeper＝本刀 2 條 differential 腿）。
- **H4（Knife-3，owner「H4做」12/10）tool_result `ok` 三態化**：歷史臂
  （normalizers role_tool／analyzer）與 live 臂（collector mapper）統一
  為「讀到才說」——可讀無失敗標記＝true、讀到失敗＝false、**讀不懂／
  blocked／cancelled／status 缺席＝欄位整個不寫**（iron law 2 absence，
  不發 null 也不猜）。讀取面零改動（`steps._ok_of`/carrier gate 本來就
  None-safe——本刀由既有代碼自證）。契約面＝ToolResultPayload
  `required:[ok]`→optional（純放寬，非破壞，CONTRACT_VERSION 留 0.0.3）；
  openapi 全檔釘 RE-PIN `bfea40b9→6cab6c70`＋frozen-aggregate 雙側等值證明
  `ddf7264b`（BASE/current minus roster 逐位相同＝羅之外零漂）＋h1/m1
  openapi 守衛腿宣告修訂臂＋required-list 腿登记豁免；紅線 normalizers/
  collector 兩檔走 DECLARED AMENDMENT×3 腿。行為釘 re-key×2
  （test_sources malformed 腿 True→None、mapper blocked/cancelled 參數
  False→absent，均引 owner 裁決）。
- H5（min() tie-break）實讀代碼＝v0.0.7.1 T1 已修，結案不重複做。

release trio 0.0.10.1→0.0.10.2（APP_BASE 復釘 `91c8ba48…`→`5028bcf4…`，
唯一 diff＝版本行＋註解）；STORAGE 釘 byte-zero 不動（本版存儲零觸）。
閘：板 **1251P+1S 0F** nameset 1252（H1/H2/U1 七腿＋H3 兩腿＋H4 七腿）、
golden 零漂移（含 bulk-10k／m2 port 面）、vitest 1004（+1 chip 源钉）、
tsc/build 淨、openapi schema legs 綠。
plan=`docs/superpowers/plans/2026-12-10-v00102-honesty.md`＋
`2026-12-10-v00102-h4-tristate.md`。

## v0.0.10.1 — 批准後插版（patch-insert：M6–M9＋P-093/P-094）— 2026-12-07

owner 12/07 裁決：v0.0.10 批准之後的刀群（M6–M9＋P-093/P-094＋ROADMAP
v0.0.11 開節）以**插版**方式收口＝`v0.0.10.1`，慣例先例＝v0.0.8.1
（`24608ab`/`4deaee4`）。release trio 0.0.10→0.0.10.1
（`query.RELEASE_VERSION`＋`app.py FastAPI version`＋`test_backend_api`
釘；APP_BASE 復釘 `e70d78ea…`→`91c8ba48…`，唯一 diff＝版本行＋註解）；
`CONTRACT_VERSION` 留 **0.0.3**、`PRODUCED_BY` 刻意留 **@0.0.7.1**
（scan 邏輯零動——見下）。

### 本版收的刀（逐條歸屬）

- **M6**（`bab9956`）Methodology ladder 退場＋區內排序刷新——純 web 面
  （RunDetail），ladder 過時敘事移除、zone 內 order 重排。
- **M7**（`8676cc8`）evidence-gated debt knife——證據閘 live-derived、
  skill_steps 橋退、Literal→str（零 wire 觸碰）、TEST_OBSERVED 搬家
  byte-ident、全域 test-recognition 家＋web roster；DEBT 帳＝**5 landed
  ＋8 REJECTED**（舉證列，覆核派獨立重推金標準四跑同 hash）。
- **M8**（`418158f`→`002ffb3`，修復 `64762d2`＝F-M8-1）全域 runner 表
  **7→19 列**（rspec/phpunit/dotnet/maven/gradle/gtest/ctest/prove/mix/
  unittest/nose2/mocha，全官方 cite）；wire golden ×4 byte-equal；
  F-M8-1＝失敗守衛 word-first colon 詞彙（order-free）。
- **M9**（`086c49a`＋figure 重拍 `0221206`）Relations fold——房內揭露
  慣例（aria-expanded＋邊數摘要＋空態預設摺疊）、純規則
  `runModel.relationsDisclosure`；報告六枚 v009-u1 era 面以 `u1r_*`
  對現行 tip 重拍（原圖如實保留，歷史不改寫）。
- **P-093**（`d19135b`）衝突雙列 fixture 補口——dual task-kind parent
  conflict 出 model＋view 兩面、wire-shaped payload 原樣 refs；負控制
  ＝h2-M2 突變（`===1`→`>=1`）恰死於這 2 釘。
- **P-094**（`41bc05d`）merge-trailer 紀律入法——結算 merge 一律經
  `scripts/settle_merge.sh`（精確 trailer＋髒樹即拒）；盤點 30 筆缺
  trailer merge 釘於 tag 血統＝**零改寫**，只前瞻。
- **ROADMAP v0.0.11 開節**（`cadfbbd`）——Q6 改定義＝Hermes Kanban
  方法論（未開工）。

### 對 v0.0.10 的影響

**零 wire 漂移**＝本收口大標題：interpretation／storage／normalizers／
events／openapi／collector 對 `v0.0.9` tip `aca2438` 逐檔 `git diff`
＝**0 行**；金標準 digest `1bfc11af…31f231d2` 自 M2 起**每一刀之後
都不變**（M6–M9＋P-093/P-094 全程復核；本刀對最終 tip 實跑
golden_wire＝43/44 腿逐 byte 等值，唯一差腿＝`instance` 之 version
標籤欄 0.0.10→0.0.10.1＝trio 本身，換腿重建吻合原 hash，
`docs/evidence/v010-101/golden-reverify.txt`）。盤面：pytest **1212 passed
＋1 skip**、vitest **1003**、tsc 0 錯。

### 未解項

docker host 面**原封**——`docker/CHECKLIST.md` v0.0.10 清單（0/6）與
更早各段未閉項照實掛賬，本插版不宣稱解掉；v0.0.10.1 段新增項見該檔。

## v0.0.10 — Methodology Architecture Convergence（MEP Phase 1：Strategy+Specification+Registry）— ✅ Roy 12/07 親批交付（刀群 M1/M2＋M2-1＋收尾刀 T4＋合併報告刀＋M3 止刀＋M4/M5 微刀）

owner 12/07 MEP 裁決定案（`docs/instructions/2026-12-06-v009-owner-decisions.txt`
＋ROADMAP v0.0.10 節＝範圍 canonical）。分支自 v0.0.9 tip `aca2438` 切出
（v0.0.9 亦獲 Roy 12/07 親批——tag `v0.0.9` 由 controller 落地，血統即
v0.0.8.1→v0.0.9 全鏈）。本版**零新功能面**（M4/M5 兩微刀＝UI 誠實面
修正，非功能擴充——見刀群結算節）：把方法論層從散落碼變成**冊封資料**
——Methodology Evidence Profile
（strategy+specification+registry，SPL 變異紀律；「Hybrid」一詞退場）落地為
registry 第 6 slice，superpowers 移植成首個完整 Profile，驗收靠**金標準實測
逐位元組等值**而非宣稱。

### 法（本版新立，逐條）

- **Profile＝六塊 typed slots 的純 Python 模組**（`meta／identity／grammar／
  workflow／conformance／gating`），列舉式宣告，**零 runtime schema 驗證器**；
  register-time validate-before-mutation（malformed profile 永不半落地）＋
  過閘即 freeze（trust-after-register，§19/§20 凍結法）。
- **單表法（§19）**：live table 唯一＝`argus.profiles.PROFILES`；direct 閘與
  runtime-slice 閘寫入**同一物件**（物件同一性由測證），registry `profiles()`
  即該物件——無第二資料源、無漂移。
- **退帳法（§20 withdraw law）**：三 slice（fingerprints/workflows/profiles）
  退帳只 pop「表仍指向**同物件**且無 co-owner」之鍵——跨閘替換或共用物件
  時**保留＋警告**（誠實降格，永不靜默 spec↔table 漂移）；M1 複核揪出的
  M-C／M-D 兩洞即此法所閉。
- **單適配點＋讀取法（§20）**：methodology→grammar rows 之解析只發生在
  `steps._evidence_view` **一處**；derivator `methodology=` 為 keyword-only
  參數，預設 `None`＝綁模組表原物件＝**所有既有呼叫位元組等值**；
  **無 profile 者無證據面——禁止靜默繼承全域 rows**（M1 review risk item，
  已閉；§15 安全方向法原樣）。`EVIDENCE_METHODOLOGIES` 降為相容性資料。
- **runtime 中立法（owner 12/07 中途令，§20）**：Profile 不得依賴 runtime
  ——matcher 欄零 runtime token（反射式全六塊審計＋10-token 名錄雙查證），
  身分指紋跨 runtime **雙臂 portability golden** 首跑即過。
- **金標準驗收法**：移植行為保持與否＝同語料新舊 wire JSON（44 端點）
  SHA-256 **4-way 等值**（before×1＋after×2＋committed manifest，
  `e4b868bc2fc4…084e9`）；scrub 僅 `created_at`＋`interpretation_id` 兩
  宣告欄，**no-scrub 攻擊**復核 raw diff＝恰 12×2 宣告葉、內容減 id 後
  逐位元組同——金標準本身即是「全域回退」禁令的突變殺手（MUT-1：回退
  即金標準移位＋4 測紅）。
- **指紋註冊權限單點化**：profile identity 段為權威宣告面，
  `RuntimeSpec.fingerprints` 為橋接載體（同一 regex 物件，非第二來源）。

### 紅線與契約

`contracts/argus.openapi.yaml`、`argus/events.py`、`collector/`、
`storage.py`、`interpretation.py`、`ingest.py`、`sse.py`、`normalizers/`
對 v0.0.9 分支 tip `aca2438` **位元組零動**（本刀逐檔 `git diff --stat`
復核＝0 行；normalizers/ 為 permanent pure-read-plane 紅線，內建 profile
裝配住 `runtimes_registry` 模組尾＝§7.4 紅條合規）。contracts
`semantic-pipeline.md`＝**§19＋§20 純 append**（minus 行 0，§1–§18 verbatim
不動）→ **免 RE-PIN**，sentinel 釘值不動。import 方向 lint 新檔
`tests/test_import_direction.py`：`argus/profiles/`＝純資料葉，永不 import
backend（反向由測守）。v0.0.9 紅線名冊 1→15 條（宣告偏離②：逐條等值清單
化，其餘六檔仍硬零 diff）。

### 刀群與 review 結算

- **M1**（`67313f7`→merged `b1bccd4`）：profile 機制＋registry 第 6 片＋§19；
  盤上 1093 綠、fakeflow 承載資產零 diff。複核 **APPROVE WITH MINORS**：
  M-C 跨主退帳洞、M-D 跨閘 pop 洞（重現於 live）、M-3 淺不可變（凍結法
  前的過渡洞）、M-4 lint scope overclaim、M-5 cosmetic（§19 標題 stray §＝
  fix-neither，sentinel 釘同字）——**全數併 M2 閉**，退帳帳目在 §20 三法。
- **M2**（`da80ee5`+`864839b`+`3173e1d`→merged `bc628de`）：superpowers 全
  Profile 移植（adapter 455→~190 行：資料＝re-export 單塊，留駐者＝決定性
  rewriter＝身分平面代碼，profile 不載判斷，spec §3）＋derivator 參數化＋
  §20＋雙向陷阱 RED→GREEN 對。複核 **PASS**（覆核席自建 worktree 重推
  before tip 獨立復現金標準 4-way EQUAL、scrub 攻擊、四突變、1123=1120+3
  計數復現）。宣告偏離三筆逐條核可（§20 追加、K1 名冊 1→15、
  `FIX_ROUND_RE` 留模組＝第二資料源禁令，列 M-5）。
- **M2-1（唯一 MINOR，test-strength）**：registry 閘 freeze pin 槽位為既有
  tuple＝斷言空轉（拆 freeze 全綠）。已就地閉 `3e3a6e1`（review-minor 快刀，
  先於本收尾刀）：改帶**可變內槽
  行**（dict slot→TypeError）＋**負控制**（突變拆 freeze→該測必紅，實測
  RED 後復綠）——空釘由覆蓋轉為真釘。
- **M3（止刀，`644e072`→`b60a245`）**：owner 12/07 令「有就要做」開依賴面
  刀，繼依令**止刀**——零 commit（只走 20 步勘查），worktree＋分支已清。
  方向由 owner 改令為「移除誤導源頭」＝M4。
- **M4（`8640720`，基線 `0243006`）— 誤導 affordance 移除法（owner 裁決
  「把tree選項直接拿掉就好了」）**：TaskHierarchy 的 Tree|List 切換整組
  移除（按鈕＋aria-pressed 名冊）——**一個不改變事實面的選項不是選項**，
  保留＝誤導用戶以為有選擇。包含嵌套（F-1 事實層）保留為寬面唯一 face；
  list face **永遠在 DOM**、窄容器帶翻面（lanes-face 模式、零 JS 寬度
  分支）；`Dependencies: Not observed` 揭露行原樣。pin 就地重釘＋1 新
  回歸釘：vitest **971→972** 全綠零流失、pytest 1123 原封（diff 全在
  web）。前後證據 `docs/evidence/v010-m4/`（seed 42，@1440/@390）。
- **M5（`18497f8`，基線 `bc2d5f4`）— 錨點導航事實閘法**：RunDetail 錨點
  chips 列＝Run Overview 正下方，名單由**純 derivation `anchorModel`**
  產生、與區段 mount 同一 ds 閘——**未觀察到的區段不得在導航面暗示存在**
  （缺席 face 零 chip、空殼區段零 chip、表態-empty face 屬已渲染故保留）；
  標籤＝區段無障礙名、真按鈕＋scrollIntoView 絕非 href-hash（F-T4-R1）、
  窄視口換行不橫滾（@390/@360 overflow 0 實測）。IntersectionObserver
  現視高亮**刻意不做**（零 JS 分支安全則整體省略，裁決見 m5-report）。
  vitest **972→988**（40 files）全綠零流失、pytest 範圍證明＝diff 全在
  web＋evidence。前後證據 `docs/evidence/v010-m5/`（@1440 strip＋點擊
  落點＋@390 換行面）。
- **deferred 入冊（散文零遺漏）**：adapters re-export 退場八邊＝migration
  §8.5 正名刀範圍；`test_interfaces.py:43` import 面屬 rewriter 側留駐——
  NOTES-1 已在其 §3 名冊腳註。

### review 措辭更正

- M1 帳「deferral 文件未 scoped」→ §19 補一句宣告 coverage-matrix 檢查
  歸移植刀（M2 已實裝該檢查），docstring「留實作刀」指稱同步更正——
  讀 §19 與讀 spec §4.2 不再是「遺漏需求 vs 延期需求」兩副面孔。

### release trio 0.0.10（版本字串紅線例外協定，同刀）

`query.RELEASE_VERSION`＋`app.py FastAPI version`＋`test_backend_api`
釘三層齊動；`tests/test_extensibility_fake_runtime.py` APP_BASE hash
同刀復釘 `d1d73847…`→
`e70d78ea51d782244134aba802f52ed5aeb7c17b3b15d81c9779612c7b06375a`
（app.py 全 diff vs v0.0.9 分支 tip＝version 行＋兩行註解）。
`CONTRACT_VERSION` 留 **0.0.3**（本版 openapi 位元組零動——連 additive
都沒有）、openapi info.version 留 0.0.2。
**`interpretation.PRODUCED_BY` 刻意留 `@0.0.7.1`**：v0.0.10 未動任何
**scan 邏輯**——`interpretation.py` 對 v0.0.9 分支 tip **0 行 diff**（其
唯一 steps 入口 `classify_recognition` 所在的掃描路徑原樣）；`steps.py`
之 diff 全數限於**查詢期視圖面**：`derive_sdd_evidence` 的 keyword-only
`methodology=None`（預設綁**同一批模組表物件**＝位元組等值 by
construction）＋讀取閘 `evidence_plane_open`——兩者**永不入 storage、
永不入 revision 比較元組**，與 v0.0.8.1（derive_sdd_evidence 首航）、
v0.0.9（tasks/rework 純視圖）完全同案。表態裁決：derivator **簽名**確實
動了（§20 適配點參數化＝本版範圍③之本體），但戳記跟的是**產出
interpretation record 的掃描邏輯**，非讀取期衍生簽名——重打戳等於對既有
record 宣誓謊言（舊 record 並非由不同邏輯產出）；「行為保持」由金標準
4-way byte-EQUAL **實測**而非由戳背書。「stamp 跟 scan 邏輯走，不跟
release label」先例（v0.0.6/0.0.7.1/0.0.8/0.0.8.1/0.0.9）逐字照用，
**不 bump**。UI 顯示層無第四版本常數（側欄讀 `/api/v1/instance`）。

### 盤上（T4 收尾刀實測）

- pytest 全盤 **1123 passed＋0 skipped ×2**（run1 194.80s／run2 173.95s，
  計數一致＝M2-1 後基線 1123 定讞，零流失）；sentinel／REDLINE／APP_BASE
  釘同盤全綠。
- vitest **971 passed** ×2／tsc **0**／build 綠 **423.16 kB**（與 v0.0.9
  同尺寸——本版 web 位元組零 diff 之旁證）。
- e2e trio ×2（本刀復跑，留檔 `.superpowers/sdd-v010/t4-e2e-*`）：
  `e2e_v0081.py` **30 legs ×2 逐位元組相同**；`e2e_v5.py` **23 legs ×2**
  （唯一差＝每跑 event-id digest 一行，正規化後逐位元組相同——v0.0.9
  報告點 7 caveat 沿用）；`e2e_v008_r5.py` **44 legs ×2 ALL GREEN**
  （唯一差＝④腿內嵌 pytest 執行秒數，正規化後逐位元組相同；該腿復證
  1123 passed）。
- **M4/M5 盤上定讞（批准結算刀重測——本節最終數字；上列 971／423.16 kB
  為 T4 時刻盤，如實保留）**：
  vitest **988 ×2**（鏈 971→972（M4）→988（M5），40 files，零流失）／
  tsc **0**／build 綠 **423.45 kB**（＋0.29 kB＝錨點 chips＋band 翻面
  CSS——「同尺寸」旁證至此如實失效，web diff 屬兩微刀本體）。pytest
  **1123 passed＋0 skipped 原封**（M4/M5 與本結算刀對 argus/contracts/
  tests 位元組零動——結算刀復核一次全綠）。e2e trio 各一跑全綠（留檔
  `.superpowers/sdd-v010/m4-e2e-*`／`m5-e2e-*`；r5 內嵌 pytest 1122+1
  skip＝環境性分派同 A-3 案）。
- opencc 簡轉繁清掃：本版新增中文零簡體字（群/准為 s2t 逐字誤報，詞例
  正確）。
- Docker/GX10 **NOT RUN**——`docker/CHECKLIST.md` v0.0.10 段 0/6，先前
  各版未閉項照實掛賬。
- ROADMAP v0.0.10 節轉「實作完成待批」＋**不翻旗、不 tag、不 merge**
  ——批准門在 Roy。v-next register：P-091 機制腿已併 M1/M2（commit refs
  入行，grammar_scoped wire 分支＋Q6 雙腿仍開＝不除名）；P-092 設計入冊
  （實作未起）；P-093/P-094 登記表開著；P-095 REJECTED 歸檔原樣。
- 交付報告＝`docs/evidence/argus-v010-delivery-report.md`（緊湊版，十一
  節）；**收尾交付（合併 v0.0.9＋v0.0.10 報告，owner 12/07 令）＝
  `docs/evidence/argus-v009-010-combined-report.pdf`（本刀，12/07；
  HTML 源＋build 腳本同庫，格式循 argus-v008-0081-combined-report 先例）**。
- **批准結算（本刀，12/07）**：Roy 令「批准0.0.9, 0.0.10」——ROADMAP 兩節
  轉 ✅、本節與 v0.0.9 節標題轉「親批交付」；合併報告以
  `docs/evidence/build_v009010_combined.py` 重釘重產（tip10＝`d433328`
  血統，pin 防呆本刀過閘）。tag `v0.0.9`／`v0.0.10` 由 controller
  落地——本刀不切 tag、不 merge（house＝分支＋tag 交付）。

## v0.0.9 — Task Hierarchy · Rework Analysis · Workflow Visualization · UI Refinement — ✅ Roy 12/07 親批交付（刀群 N1/H1/H2/K1/W1/U1/F1＋設計刀 D1/D2；本節＝收尾刀 T4）

owner 12/06 指令書（`docs/instructions/2026-12-06-argus-v009-instruction.txt`
＝範圍 canonical）五群組：v-next register 清帳、Task hierarchy、Rework
analysis、Workflow visualization、UI refinement。分支自 v0.0.8.1 tip
`686cc89` 切出（該兩版 Roy 12/06 親批 tag 在血統內）。**純 READ 面**：
新增資料全部為讀取期純衍生（`argus/tasks.py`、`argus/rework.py` 兩個新
模組＋`steps.derive_verifications` 的 keyword-only `attempt_trace`），
不入 storage、不入 revision 比較元組（R-B 鐵律沿用 v0.0.6「讀 record
必失真」教訓）；零新事件種、collector/Event Protocol 零動——全憑既有
事實衍生。

### 法（本版新立，逐條）

- **包含邊只認 FK**：task 樹的 parent 邊唯一來源＝`worker_spawned` 的
  trace worker→parent_worker_id（normalizer session-FK walk，決定性
  引用非推論）；task-level 父邊與**一切依賴邊**在現行事件模型無承載
  ＝恆 `Not observed`（站立句，非缺席）。名稱相似、時間相鄰、spawn
  順序、同 run、散文宣言**永不**生成邊（反推論六式突變實證）。
- **缺失目標不修復只表態**：環／重複 id／缺目標／衝突父邊照實渲染
  unresolved＋data-quality 警示，provenance 保留，不靜默重排成假階層。
- **rework 三決定性訊號**（其餘一律不計）：①ledger `Task N: fix round
  R/5` 行語法（v0.0.8.1 LEDGER_LINES 同表同源——`FIX_ROUND_RE` 住
  `evidence_grammar`，下游零重_parse_，R15 延伸）；②`order_notes`
  phase-rank 退位（＝dashboard hotspot 同單位，等值釘）；③failed→
  re-run 鏈（kwarg 預 OFF，既有呼叫位元組等值）。linkage 分級
  confirmed/inferred；無分母不造 rate、因由永不推（「Observed
  repetition; cause not inferred.」standing note）。
- **連接詞法**：實線＝顯式事實；序列只走時間軸定位；平行只在區間
  重疊可證處宣稱；永不由相鄰造因果邊。lanes 面＝steps 投影的第二面
  （rail 原樣）；task 身份屬 lane1 不掛道→run-level 面承列。
- **fact 閘**：`tasks` 鍵 presence＝該 run 有 task 事實（非方法論閘）；
  rail/evidence/order_notes 屬方法論語意層維持方法論閘——generic-face
  audit（16 shots/DOM dumps）逐欄定讞。

### 紅線與契約

`argus/events.py`、`collector/`、`storage.py`、`interpretation.py`、
`ingest.py`、`sse.py`、`normalizers/` 對 `refs/tags/v0.0.8.1` 位元組零動
（純 READ 面自證；本版 diff 97 檔全在 read/web/docs 面）。
openapi＝**純 additive RE-PIN** 鏈 `041871c0…`(v0.0.8.1)→
`f2d3aaac…`(H1 `tasks` 面)→**`bfea40b9…`**(K1 `rework` 面，現盤；
REDLINE_SENTINELS 釘值復算相符）——required 清單零動、'-' 內容行
逐刀為 0（W1/U1/F1 零後端 diff＝零 RE-PIN）。`semantic-pipeline.md`
§16（task 衍生法）§17（rework 三車道法）純 append。

### 刀群與 review 結算

- **N1**（register 清帳刀 `a7aeef4`+`27c31b1`+`b9580f3`+`4aaca15`+
  `6b4d480`）：M-B4（`{" "}` 載體＋渲染文字釘×2）、F-FIN-B1（幽靈
  class **刪除**＋全域 class-guard 防線——順帶浮出 ds-section／
  ds-tooltip 兩個 documented-negative，列 owner 可選項未擅動）、
  F-FIN-B2（describe five→six）除名（commit＋test/渲染雙證據）；
  wt-seg ≤390 slivers 例外＋zone-6 +10px trade-off 複審**維持登記**
  （不收編理由有渲染證據，非靜默）。review PASS。
- **H1** `9d3ae07`：read-time tasks 投影＋RunDetail additive `tasks`＋
  fixture 矩陣（單父多子／嵌套／依賴無包含／獨立／缺目標／重 id／
  環／四態／跨 worker）。review PASS（4 獨立突變如設計死）。
- **K1** `1ac4f3f`：rework 衍生三車道＋additive `rework` wire＋
  sentinel `bfea40b9`。review PASS（四態結局、gap_ms 走 V1 法、
  dashboard 等值釘、4 突變死）。
- **H2** `8be7c85`：Task Hierarchy UI（Tree|List、360px list 面、
  dependency 恆 Not observed 站立句、fact 鍵掛樹 F-1 法）。review
  PASS；M2 發現（雙 **task-kind** parent 衝突 fixture 覆蓋缺口）＝
  **P-093 入 ROADMAP 正式登記表**（代碼正確，`>=1` 突變綠屬 fixture 面）。
- **W1** `7680e1c`＋fixups→`94a85af`：workflow lanes＋run-level
  Rework 區（§3.3 掛 Verification 家族 fact 閘＝F-2 路由）＋node
  drawer 加 rework/tasks 行。review PASS（47 legs 雙臂綠、10 法律
  突變全死、vitest 對帳 0 失）；4 筆 P3 路由 U1。
- **U1** `53a3e7c`＋修復刀 `4baea76`：§5.2 閱讀序落地（rework＋
  verification 移 artifacts 上、六-zone 釘出處註）＋W1 P3 全閉。
  覆核 **PASS WITH FOLLOW-UP**：P2-1（dense fan 精確同邊分桶→
  demo-42-r01 上 18 重疊框）修復＝**proximity 分桶**（閾 34%＝
  .wf-node-slot max-width 律推論可證零碰撞），demo 碰撞 18→0、
  碰撞 legs 改打 demo 本體入矩陣；§5.4 矩陣 65 legs 0 RED。
- **F1** `f1f0d2b`（結算刀）：雙席終審 Seat B 0B/1MAJ/1MED/3MIN——
  MAJOR-1（fan 閾值無源釘）閉＝源釘 literal 34∪CSS 等值釘＋對抗
  幾何 fixture 6 測入冊（突變 34→20 三面打紅＝牙在）；A-2（e2e_v5
  死 wt-v5 pin）閉＝root 回退鏈重釘 23 legs ×2；A-4/MINOR-3＝
  **P-093/P-094 入正式登記表**；MINOR-2＝git 歷史 sentinel 加
  `.git` skip 守門（實查 8 檔非 7，無 git 副本 8 skipped 0 error）。
  **A-1 照紅留案＝owner 待裁**（嗣後 12/07 owner 裁決 A 閉——見下
  「A-1 結算」條與交付報告點 9）。
- **A-1 結算（owner 12/07 裁決 A，T4 在刀間收編——steering 如實記）**：
  chrome 探針加**結構性豁免**，範疇恰為 task 資料載體
  （`[data-testid="task-node"]`／`[data-testid="task-edges"]`；⑦ DATA
  清單同款加寬）＝裁決 3A（run 標題＝語料資料）血統延伸，**非逐字串
  豁免**；其餘 chrome/文案面照掃。`e2e_v008_r5` 現行 **44 legs ALL
  GREEN**（walker 改動＋裁決原文入冊 `7d6df37`，
  `docs/instructions/2026-12-06-v009-owner-decisions.txt` 末段逐字）。

### review 措辭更正

- **sentinel 定義澄清（K1 review）**：REDLINE_SENTINELS 釘的是**檔案
  內容雜湊**非 commit 指針——「RE-PIN 生效」的宣稱自此一律以
  `sha256sum` 復算相符為準（本節鏈值即按此復算）。
- **pytest 計數基準漂移歸 F1 如實報（H1/H2 review）**：途中各刀回報
  「1008+1」「812+57」等計法不一（describe 改名、skip 環境差）；
  F1 定讞＝**1039 passed＋0 skipped**（本盤 scratch 充足），
  `test_backend_storage.py` 掛 skip 分派環境差註記一行（A-3）。
- **「1035+4」非代碼紅（W1）**：三跑皆 /tmp 512M tmpfs 殘渣（profile-
  lock 共用車間＋basetemp 吃滿），單檔重跑即綠——定讞由 reviewer
  代跑留檔，不以環境說結案（教訓已入 ledger）。
- **ledger 句語法保留（U1 修復刀）**：「1 rework instance attach(s)…」
  原樣不動——reviewer 明文 both-or-neither＋wire byte-identity 律，
  本刀無修訂授權（理由入 u1-fix-report.md，非疏漏）。
- **RunDetail 表頭 zone 編號改回真相（U1 修復刀 P3）**：Verification
  ＝4、Artifacts＝5（§5.2 閱讀序為呈現順序不是區號）。
- **ROADMAP v0.0.9 Scope 條兩字簡轉修正（T4 opencc 清掃）**：「複審
  条款」→「複審條款」、「禁同名单」→「禁同名單」——12/06 開工行
  殘留，非語義改動，依零簡轉律就地修正並如實登記。

### release trio 0.0.9（版本字串紅線例外協定，同刀）

`query.RELEASE_VERSION`＋`app.py FastAPI version`＋`test_backend_api`
釘三層齊動；`tests/test_extensibility_fake_runtime.py` APP_BASE hash
同刀復釘 `1c6d4c99…`→
`d1d73847ae30ff4f230a712ac01f62f6af9c1d7135f1943a9679106e5cd19590`
（app.py 全 diff vs tag＝version 行＋兩行註解）。`CONTRACT_VERSION` 留
**0.0.3**（additive 不升約——ADR-0004）、openapi info.version 留 0.0.2、
**`interpretation.PRODUCED_BY` 刻意留 `@0.0.7.1`**：v0.0.9 新增的是
**讀取期衍生**（tasks 投影 H1、rework K1），interpretation **scan
邏輯零變動**——`interpretation.py`/`storage.py` 對 tag 位元組零動、
`steps.py` 唯一 diff 是 `derive_verifications` 的 keyword-only
`attempt_trace`（預 False＝既有呼叫位元組等值；且 scan 路徑唯一
steps 入口 `classify_recognition` 零動）。與 v0.0.8.1
`derive_sdd_evidence` 完全同案——「stamp 跟 scan 邏輯走，不跟 release label」先例逐字照用（v0.0.7/0.0.8/0.0.8.1），**不 bump**。UI 顯示層
無第四版本常數（側欄讀 `/api/v1/instance`）。

### 盤上（T4 收尾刀實測）

- pytest **1039 passed＋0 skipped**（本盤定讞；vitest 鏈
  812→869（H2 +51 對帳 0 失）→948（W1 +79）→962（U1 +14）→965
  （修復 +3）→**971**（F1 +6 對抗幾何）——只增不減零流失）／tsc 0
  ／build 綠 **423.16 kB**（F1 前後同尺寸）。
- e2e＝`.superpowers/sdd-v0081/e2e_v0081.py` **30 legs ×2 全綠位元組
  等值**＋`.superpowers/sdd-v008/e2e_v5.py`（F1 重釘後）**23 legs
  ×2 全綠**（run1==run2；唯一差＝每跑 event-id 雜湊，掩蓋後逐字
  同——digest caveat 見交付報告點 7）。
- §5.4 渲染矩陣（`docs/evidence/v009-u1/`）65 legs 0 RED；
  before/after 截圖鏈＝`v008-redesign`→`v-before`→`v009-w1`→
  `v009-u1`。
- **A-1＝已閉（owner 12/07 裁決 A，非本版引入之缺陷）**：
  `.superpowers/sdd-v008/e2e_v008_r5.py` 曾 41/44——3 紅皆 ②/⑦ chrome
  探針命中 5 個 demo 語料 `goal_excerpt` task 標題＝**源數據渲染**。
  owner 裁 A＝探針對 task-node／task-edges 兩資料載體結構性豁免
  （3A 血統）→ **44/44 ALL GREEN ×2**（`7d6df37`；T4 本刀復跑留檔）。
- Docker/GX10 **NOT RUN**——`docker/CHECKLIST.md` v0.0.9 段 0/6，
  先前各版未閉項照實掛賬。
- ROADMAP v0.0.9 節轉「實作完成待批」＋**不翻旗、不 tag、不 merge**
  ——批准門在 Roy（指令 §0/§7）。P-091/P-092 維持凍結待 MEP 裁決；
  P-093/P-094 登記表開著。
- 功能面孔另見 v0.0.9＋v0.0.10 合併報告
  `docs/evidence/argus-v009-010-combined-report.pdf`（12/07，第二部全部；
  批准包＝`docs/evidence/argus-v009-approval-package.pdf`）。

## v0.0.8.1 — Superpowers Evidence Grounding — ✅ Roy 12/06 親批交付（刀群 T1–T3＋微刀 T2f/T2g＋收尾刀 T4）

owner 12/05 核心法則：**agent 自己講的不算證據——superpowers skill 落地在
contract 檔案裡的才算**。本版＝純 READ 面：query-time 三級證據衍生
（`argus/steps.derive_sdd_evidence`＋語法表 `argus/evidence_grammar.py`）
＋RunDetail additive `sdd_evidence`＋cockpit-rail tier chips／drawer 證據
清單＋合成語料 `fixtures/synthetic/sdd_home/`＋DoD 走查器
`.superpowers/sdd-v0081/e2e_v0081.py`。分支自 v0.0.8 tip `a5998ac` 切出
（v0.0.8 仍在人審——rebase-on-fixes 規則）。範圍裁決＝設計書 §4 全 A
（1A script+綠配對、2A per-run 歸屬、3A rail chip＋drawer、4A 衝突雙列）。

### 證據法（三級＋衝突＋去重，逐條）

- **mechanical**——命令面 tool_call 以**調用位置**調用註冊 script
  （`SDD_SCRIPTS` 五名：task-done／task-brief／task-start／review-package／
  sdd-workspace）且配對 tool_result 為綠（結構 `exit_code==0`，否則
  live-arm status）。F-T1-R1 變裝法：名字被單引號包在別的命令引數裡
  （`git commit -m '...task-done...'`、`grep -rn task-done`、
  `cat scripts/task-done.sh`）＝agent 的話穿命令外衣——**零宣告**；
  `make task-done` 不匹配＝可接受的低宣告。紅／未答（green=false／null）
  永不升格——缺資料 != 通過。
- **file-landed**——雙通道（controller 裁決 v0081-T1）：(1) 寫語意工具
  （`WRITE_CHANNELS`，路徑命中 contract grammar 且**內容**帶 ledger 行）；
  (2) append 命令（cat/tee/printf/echo `>>` 或 `tee -a` contract 路徑）的
  **逐字節**帶 ledger 行。非 contract 路徑重導向＝零宣告。
- **claim-only**——同一行型只出現在 assistant 散文（message 事件）：
  status＝`not_observed`，**永不升格**（ADR-0002）。
- **衝突法（4A）**：宣稱與 ledger 分歧→雙列並陳＋分級，不做原因歸屬。
  **最強去重**：同行多通道取最強、平手取最早 seq。**歸屬法（2A）**：證據
  行計在**實際寫入它的 run**（per-run 流，跨run指針不雙計——§15 措辭已按
  R4 裁決收斂為此句）。
- **語法表單源**（R15 純度律延伸到證據面）：路徑表 5 行（逐行 SKILL.md
  provenance）＋ledger 行型 7 類（含第 7 型 identity header）＋script 表
  ＋雙通道表＋CLAIMS 完成式窄形——全部住 `argus/evidence_grammar.py`
  （stdlib＋hashlib，零 I/O）；衍生碼零方法論詞彙（源碼掃描釘）。
- **Non-goals（設計 §3，本版零越界）**：不做檔案系統 I/O 驗證；不解析
  verdict 內容語義（認行形、不讀心）；不為非 superpowers 方法論建證據
  語法（接縫＝descriptor，擴充留 v0.0.9＋）；不接 chat NLP——claim-only
  只靠「有宣稱無承載」負判。

### 紅線與契約

`argus/events.py`、`collector/`、`storage.py`、`interpretation.py`、
`ingest.py`、`sse.py`、`normalizers/`（含 maps/hermes.toml）對 lineage
base `ea8ec66` 位元組零動（純 READ 面自證釘
`test_redline_files_zero_diff_vs_base`）；`steps.py` 僅 append
derive_sdd_evidence（query-time 純視圖——不入 storage、不入 revision
比較元組，v0.0.6「讀 record 必失真」教訓）。openapi＝**純 additive
RE-PIN** `041871c093e7f4c82f473af0125e0c68f931b842b177fd868fd08d5f96c27854`
（'-' 內容行＝0；required 清單零動——R7；三新元件
SddTaskEvidence/SddEvidenceLine/SddScriptRun 進 `V0081_T1_NEW_COMPONENTS`
排除名單、aggregate 釘**不**重摺）。`semantic-pipeline.md` §15 純 append。

**KEEP＋DECLARE（F-T1-R5 裁決，慣例防誤殺）**：`contracts/argus.openapi.yaml`
自本版起含**兩處 owner 逐字 CJK 引文**（「Task N 號稱完成——…」與
「缺資料 != 通過」，出自設計 §1/§4）——契約正典引用，非 UI 文案；12/04
全英文化指令管上屏面，不适用此檔。**未來 zh→EN 清掃刀禁止轉換這兩行**：
轉換會斷掉 canon 引用且觸發 sentinel re-PIN；如要改寫須 owner 另行批准
並同刀宣告 provenance。

### 刀群與 review 結算

- **T1** `41286b8`＋fix `f8ded41`（reviewer own recipe＋controller 獨立
  探針復放 7/7）：F-T1-R1 變裝法＋反例翻新＋trailing-`\b` 釘；R2
  `contract_paths` whole-path 修正；R4 §15 一句成真。盤上 935+1。
- **T2** `fee0681`（review **PASS**，0 mandatory）：sddEvidenceModel 純層
  ＋三級 chip（shape＋word 雙編碼）＋drawer per-task＋雙誠實空態。
- **T2f** `3a0aa80`＋**T2g** `d87ad7f`：F2 四徽章獨立性源碼釘補齊、F4
  meta-window 兩道共用同一 rows 源、F5 nits（copy 表收編＋script 名去
  雙顯＋useMemo dep）。**更正登記**：controller 曾依 DOM 探針指控
  T2f「源統一」在渲染層說謊——**證偽撤銷**：產品碼自 T2f 起即正確，紅
  的是探針的 `" · meta"` 空格匹配器（innerText 以換行分隔 inline spans）。
  教訓：指控宣稱造假前先證偽探針本身；組件路徑釘（railRows 真徑）＋NULL
  旁證已補，自建 fixture phases 掩護缺口的路就此堵上。
- **T3** `0373d8b`：sdd_home 五家族（full-mechanical／file-landed-only＋
  變裝陷阱／claim-only 陷阱＋衝突對／兩個誠實空態）83 事件，**僅經正門**
  `/ingest origin=live`（無密鑰捷徑）；replay 位元組等值。
  F-T3-R1（`.*review.*` path row 缺正例面）由 **T4 本刀收口**：famB 新增
  `printf 'Task 8: minor (deferred): review notes attached' >>
  …/task-8-review.md`＋streams 重建（決定性復算位元組等值）＋走查器
  door-side leg——grammar 行 25/25 全有正例面。
- **review 措辭更正（F1/F2/F3 文字刀，本節即承載面）**：T2 報告
  tier-swap 突變「9 RED」更正為實測 **5 RED**（kill 屬實、計數錯誤）；
  「四徽章獨立性釘」在 T2 當時只有 CSS 論證——T2f 已補源碼釘，措辭與
  實態現一致；「後端 `_artifact_stage` 孿生」降格為誠實措辭＝**hint-lane
  律逐字重用（僅 containment）**——evidence rows 在線上無 worker_id 載體，
  client 端套不了第二道 ownership 閘（`web/src/stepsModel.ts` 註解已改）。
- **T5 變裝收尾刀（final-A 審計，owner 12/06 三裁決同刀）**：
  **F-A1＋F-A2**——命令面改在 `_mask_shell_text` 語法視圖上匹配（同長度
  遮罩：深度 0 引號區與 heredoc 本檔空白化，引號字元與行結構保留）：
  引號／heredoc 內的 `;`、`&&`、`>>` 是 agent 的話穿 shell 外衣，不再是
  段首或重導向——`git commit -m '…; task-done 5 …'`、heredoc 教條本檔、
  `echo "…>> ledger …" > /dev/null` 全部**零宣告**；真語法（`a; bash
  scripts/task-done 2`、`true && task-done 2`、`cat >> ledger <<'EOF'`）
  逐字照舊。引用路徑（`>> "$F"`）連帶降為低宣告＝安全方向，已註明。
  **F-A3＝裁決 A**：file-landed 補「落地確認」面——寫入／append 之**配對
  結果結構性紅**（exit_code≠0，或 live-arm status 裁決字彙）→**零宣告**
  （行直接丟棄，不降格 claim-only；與 1A 對稱），**綠或未答（無第三資料
  來源）→ file-landed 照舊**。_pair_stream 是唯一配對載體（複用不另起
  律）；寫面自「只掃 tool_call」升級為帶配對結果的 slot 迴掃——wire
  形狀零變動（無新欄位、無新枚舉，openapi 未動、無 RE-PIN）。
  **F-A4 不变**：file-landed 證明可稽核的落地，不證明內容為真。
  Seat A 攻擊矩陣 18 條 probe 全收斂（7 條 BREACHED 行翻為 no-evidence／
  claim-only，11 controls 逐條如昔），並整批永久釘進
  `tests/test_v0081_attacks.py`（新增 25 釘，含 F-A3 三態：紅→零行、
  未答→保留、綠→保留）。
- **T5b 註解變裝微刀（seat-B addendum F-B5）**：`_mask_shell_text` 補第三
  變裝通道——深度 0、詞首（行首／空白／`;`&`|` 後）之 `#` 起空白化至行末
  （bash 於詞首 `#` 後不執行任何事）；詞中 `#`（`a#b`）照舊是語法、引號內
  `#` 不開註解、真語法在 `#` 前／下一行照舊宣告。B-N1／B-N2 兩條 breaches
  翻為零宣告，`tests/test_v0081_attacks.py` 新增 6 釘（3 攻擊＋3 雙向
  control），gate 963＋4 skipped。

### release trio 0.0.8.1（版本字串紅線例外協定，同刀）

`query.RELEASE_VERSION`＋`app.py FastAPI version`＋`test_backend_api` 釘
三層齊動；`tests/test_extensibility_fake_runtime.py` APP_BASE hash 同刀
復釘 `0aedc7d7…`→
`1c6d4c990cc4887b89f5bf56c5a39530c2f036ed799ed64ba1753a84ca745e97`
（app.py 全 diff＝version 行＋註解）。`CONTRACT_VERSION` 留 **0.0.3**
（additive 不升約——ADR-0004）、openapi info.version 留 0.0.2、
**`interpretation.PRODUCED_BY` 刻意留 `@0.0.7.1`**：本版 interpretation
scan 邏輯零變動（derive_sdd_evidence＝query-time 純視圖，不觸 record
平面）——「stamp 跟 scan 邏輯走」先例（v0.0.7/v0.0.8）照用。UI 顯示層
無第四版本常數（側欄讀 `/api/v1/instance`）。

### 盤上（T4 收尾刀實測）

- pytest **935 passed＋1 skipped**（worktree 932+4＝TMPDIR-conditional
  差，對帳一致；基線 855→只增不減，零流失；本版 +72 釘＋fix round +8）
  ／vitest **812 passed**（801→811（T2f +10）→812（T2g +1），只增不減）
  ／tsc＋build 綠。
- e2e＝`.superpowers/sdd-v0081/e2e_v0081.py`（A 正門 83 事件／B **27
  證據格**展開到 raw twin 逐字／C 三級法＋七行型＋五 script＋變裝零宣告
  ／D 雙空態鍵缺席／E 重放冪等（28 duplicate、face 位元組等值、raw 平面
  83 rows digest 穩定）／F UI 面／G meta-window 收斂）——**連續兩輪全綠
  30 evidence lines ×2**、輸出位元組等值
  （`.superpowers/sdd-v0081/e2e-v0081-run{1,2}.txt`）。
- Docker/GX10 **NOT RUN**——`docker/CHECKLIST.md` v0.0.8.1 段 0/5，
  先前各版未閉項照實掛賬。
- ROADMAP v0.0.8 **＋** v0.0.8.1 ✅ 旗**均未翻**——皆待 Roy 批准
  （批准門，本刀不代翻、不 tag、不 merge）。

## v0.0.8 — Advanced Observability ＋ 全站英文化 — ✅ Roy 12/06 親批交付（五刀 T1–T5＋收尾刀 T6）

統計深化（T2 範圍項逐一補齊）＋全站 UI 文案英文化（前端＋後端上屏字串，
零括號解釋）；範圍裁決見設計書 §4（Roy 12/04：**1B 2A 3A 4A**）。全部新
統計＝`query.py stats_view` 讀取期純衍生（R-B 鐵律：不入 storage、不入
revision 比較元組——釘選復跑證明）；token 資料走 Event Protocol additive。

### 紅線宣告改寫（本版生效，owner-1B 授權）

`collector/spool.py`、`normalizers/maps/hermes.toml`、`storage.py`、
`interpretation.py`、`ingest.py`、`sse.py` 位元組零動（T6 收尾刀復算
`git diff --quiet refs/tags/v0.0.7.1^{commit}` 六檔全 ZERO）。
`argus/events.py` 與 `contracts/argus.openapi.yaml` 自本版起由「零 diff」
改為 **additive-only＋同刀宣告 RE-PIN**（REDLINE_SENTINELS 註解協定，逐刀
登記）：sentinel 鏈 `5257dbde…`(v0.0.7.1) → `e0f49291…`(T1 usage) →
`2902ac3c…`(T2 StatsResponse) → `7aba9420…`(T3 語種) → `68f4c86f…`
（T3 fix）→ `a7565444…`(R3b duration additive) → `eceb2dca…`(R5 docs
措辭) → `d2f0ecfe…`(V1 invalid_n) → `8aefca27…`(V-T trends 措辭) →
`442e1343…`（V4a unbucketed_failed_n）→ **`1a370048…`**（V 週期終審結算
刀 F-B1：`trends.unbucketed_runs` 描述之可達性括號撤謊改正——僅
DESCRIPTION 文字 2 行，結構零動；現盤；釘值見
`tests/test_storage_migration_v006.py` REDLINE_SENTINELS，sha256sum
復算相符）。Event Kind 詞彙表（9 值）永不動；openapi required 清單
對 `refs/tags/v0.0.7.1^{commit}` 逐元件位元組相同
（`test_openapi_required_lists_zero_diff_vs_base`）。events.py 對 tag 的
全部 diff 僅一行 '-'＝run_status frozenset 加 `usage` 的宣告面。

### T1 — `run_status` 終態 payload 可選 `usage`（`e2a410f`＋`5b3b91b`）

八個 optional 子欄（input/output/cache_read/cache_write/reasoning_tokens、
estimated/actual_cost_usd、cost_source）；無資料＝`usage` 鍵**整體缺席**
（`_drop_absent`，不發空物件）。匯入臂自 state.db `session_model_usage`
以顯式 `(session_id, model, billing_provider)` 排序累加＝浮點 SUM 順序
位元確定性（兩庫相反插入排列釘 `5b3b91b`）；cost_source 單一非 NULL 值
才出、否則缺席（不虛構標籤）。對帳臂經 `fact_sig` 對 run_status 排除
usage 鍵＝live 鏡像永不因 usage 死信。derive_all 純 raw 重放如實回報
usage 缺席（raw 平面列映現不動）——偏離登記，非設計遺漏。

### T2 — stats_view 六面深化（`4d4756f`＋`09d45d5`）

`GET /api/v1/stats` additive 六面：`by_tool`（name-FIFO 配對，pending
第三態）、`worker_perf`（僅委派流，fold 走既有 `_project_status`——
interrupted 永不進 done）、`failure_facets`（exit_code 直方圖按結果事件
去重、by_stage_kind、零原因詞彙＝裁決 4A）、`bottleneck`（同族群
nearest-rank p50、rework hotspots＝計數不歸因）、`trends`（≤7 天=hour、
>7 天=day 兩端閉區間釘；區間內每桶必出，無載體桶全 null——0 是宣稱）、
`tokens`（欄位和僅在有該鍵的事實上；absent≠0）。cohort 律
sum(runs_n)==totals.runs、sum(failed_n)==by_status.failed 以**解析後事件
時鐘極值**定範圍（F-T2-R1 修正：mixed-offset 庫不再漏算 run；
`window.since` 顯示面語法照舊）。誠實缺席逐面：missing{n/missing_n}。

### T3 — 後端上屏字串轉英（裁決 2A；`a5bd887`＋`af93316`）

常數單點：`check_grammars.NOT_OBSERVED_BASIS` =
"Command finished normally; outcome not observed."；
`query.TOKEN_COST_ABSENT_REASON` = **"Source provided no token or cost
data."**（來源層措辭——1B 之後契約可帶 usage，契約層否定句在有新資料時
即成謊，故 T3 fix 刀依裁決改寫；該原因字串只在 n_runs_with_usage==0 腿
渲染，資料在場時永不出現——雙腿釘
`test_absence_reason_renders_only_when_usage_absent`）。relations basis
片段、52 條 SKILL_STEPS 標題（SKILL.md 逐字英文＋證據錨點
`docs/evidence/skill-step-inventory-2026-12-04.md`＋provenance 抽查腿）、
openapi 22+2 條 zh description 語種行（零 shape 行）。
`semantic-pipeline.md` §14 純 append：state→wording 映射法零修訂，只換
語種。語言律雙掃：源碼 AST 零 Han 字面值掃＋五條 wire 渲染腿真值探針
（F-T3-R2，突變 M1 雙殺）。

### T4 — 前端文案全英文化＋括號解釋退場（`ab6611d`＋`01d2e58`＋`933538a`）

`web/src/**` 26 檔上屏字串 3523 CJK 字元→0；`copy.test.ts` 語言律：
零 CJK、零全形（…）、零 " (...)" 解釋尾語——括號掃瞄走 RAW 段集＋逐命中
內容抑制（F-T4-R7：含代碼語法的括號本體才抑制，散文不再自我豁免）；
語意改由徽章形狀／面板位置／分層 chips／title＋truncate 單行系統承載。
`index.html` lang→en。zh→EN 對照全表見 `docs/copy-en.md`（245 對＝231 T4
＋14 T5，e2e／T5／T6 引用此表，兩側不得意譯）。

### T5 — Analytics 視圖（`9bd80e6`＋`d5e5132`）

StatsCards 第七卡 **Token & Cost**：大數＝伺服器正典總和
（`missing.token.value`，可大於四欄之和——cache_write 亦計入，openapi
宣告在案；禁止前端自行加總捏造——F-T5-R1 判別釘 `d5e5132`）；全缺席＝單行
`TOKENS_ABSENT_LINE`，與後端常數位元相同（跨層源碼釘）。by_tool 表
（Unanswered＝誠實第三欄）、worker_perf fold 卡、FailureFacets、
TrendChart 純手算 SVG（零圖表庫；無載體桶＝折線斷點＋空心環，觀察到 0＝
實心點——null≠0 可見化）。InterpretationPanel 證據清單收進**預設收合**
的既有 disclosure 模式（Roy 12/04 漸進揭露指示；量測 236px→1142px，
+906px 次要細節退後一擊）。展開誠實：六新面零 event_id/raw_ref 載體→
不提供點開展開（誠實缺席）；既有載體路徑（interpretation 證據列、
verification raw hop、artifact raw hop）展開照舊。

### usage 使用語義（F-T1-R2 宣告義務，逐條如實）

1. **首到事實**（import-first＋usage 列後長出）：同庫重匯對該 run_status
   以 id-conflict 永拒（rejected=1 恆存），庫內位元組永不覆寫（R1 正門
   律）——**重匯在此情形是衝突，不是回填**；庫保留首到（可能過時）值，
   讀取面如實計為「在場」。此為文書義務宣告，非缺陷掩蓋。
2. **雙子事實**：一個 run 可同持兩條 run_status（live seq 與 import seq
   並存）。stats 解析律（`_usage_fact`＋openapi 宣告＋雙釘）：run 狀態
   走既有 last-by-seq run_status 律；run usage 讀**最後一條帶非空
   usage 的** run_status——雙子只計一次，既不重複也非被無-usage 孿生抹
   零（雙在場腿另釘 last-by-seq 取勝）。
3. **live-first 臂**：push 端（mapper.py 零動）永不帶 usage；對帳臂以
   fact_sig 排除鍵把 db 側 usage 鏡像判 COVERED 跳過——該 run 保留
   usage-less 終態、誠實計入 missing_n（非 0）；從未 live 過的 run 由
   匯入腿帶 usage 入庫（最終一致）。

### release trio 0.0.8（版本字串紅線例外協定，同刀）

`query.RELEASE_VERSION`＋`app.py FastAPI version`＋`test_backend_api` 釘
三層齊動（`2cd3b7b`）；`tests/test_extensibility_fake_runtime.py`
APP_BASE hash 同刀復釘
`a86be898…`→`0aedc7d794ee6651980cfaf4edd6ae8d3e2191c024d52e9ae84b2f7412be0ea2`。
`CONTRACT_VERSION` 留 **0.0.3**（additive 不升約——ADR-0004）、openapi
info.version 留 0.0.2。**`interpretation.PRODUCED_BY` 刻意留
`@0.0.7.1`**：本版 scan 邏輯零變動（interpretation.py＋storage.py 對
tag 零 diff），「stamp 跟 scan 邏輯走」先例（v0.0.7）照用。UI 顯示層
查無版本常數——側欄 runtime 讀 `/api/v1/instance`（v0.0.5「漏層」教訓
復盤：grep 全鏈無第四層）。

### 術語表（T3 提案＋終審覆核；前端面全表見 `docs/copy-en.md`）

後端上屏字串轉英（裁決 2A）所採術語，一詞一譯、以常數/片段為單點：

| 原中文（上屏片段） | 英文（本版生效） | 落點 |
|---|---|---|
| 「命令正常結束，結果未觀察到」 | "Command finished normally; outcome not observed." | `check_grammars.NOT_OBSERVED_BASIS` |
| 「來源未提供（事件契約無 token/cost 欄位）」 | "Source provided no token or cost data." | `query.TOKEN_COST_ABSENT_REASON` |
| 時間接近 | temporal proximity | relations basis（produced lane 3／candidate proximity） |
| 缺 child session | missing child session | relations basis（worker-identity 臂） |
| 明確 delegation event | explicit delegation event | relations basis（spawn 臂） |
| 反時間猜測 | anti-temporal-guessing | relations basis（name-FIFO／candidate） |
| 同 path／名稱相似 | same path / similar name | relations basis（candidate similarity） |
| 驗證 | verification | 通則（openapi description 全文） |
| 未觀察到 | not observed | 通則 |
| 載體 | carrier | 通則（C3 confirmed carrier 等） |
| 宣稱（不等於驗證證據） | claim (!= verification evidence) | 通則（措辭法） |
| 自述 | self-report | 通則 |
| 數量 != 完成數 | marker count != completion count | StepLayer/StatsResponse desc |
| 「內部步驟，來源原理上不記錄」 | "internal step — the source does not record it by design" | StepLayer.observable desc（前端 copy 屬 T4） |
| 「測試通過；未觀察到 RED」 | "tests passed; RED not observed" | VerificationRecord desc（前端 copy 屬 T4） |
| 「執行 test 命令不代表測試通過」 | "running a test command does not mean the tests passed" | VerificationEvidence desc |
| 呼叫了寫入工具 ≠ 檔案建立成功 | calling a write tool != the file was created | ArtifactEntry/Occurrence desc |
| 分子/分母/缺失 | numerator/denominator/missing | StatsResponse.missing desc |
| 52 條 SKILL_STEPS 步驟標題 | SKILL.md 逐字英文（原表為準） | `adapters/superpowers.SKILL_STEPS`（證據錨點：`docs/evidence/skill-step-inventory-2026-12-04.md`） |

state→wording 映射法零修訂（`contracts/semantic-pipeline.md` §14）；
demo／語料中文＝資料內容，不在轉譯面（裁決 3A）。

### 盤上（T6 收尾刀實測）

- pytest **810 passed＋1 skipped**（811 collected；基線 734+1→現盤
  只增不減，零流失；final settlement M-B1 +1）／vitest **544 passed**
  （基線 495→499→536→543→544，只增不減；M-B1 render 釘 +1）；
  tsc＋build 綠（settlement 重跑）。
- e2e＝`.superpowers/sdd-v008/e2e_v008.py`：DoD 五條逐條證據行
  （①stats 六面展開／誠實缺席——載體探針＋證據 ref→/events 落點＋
  手算 walk 對帳 ②全站 chrome 零 CJK：源碼釘＋真 DOM 雙層 ③零括號
  解釋掃描 ④基線零流失 ⑤同 DB 重放 usage 冪等 rejected=0），
  **連續兩輪全綠**（34 evidence lines ×2）。
- 紅線總自證見上「紅線宣告改寫」節；Docker/GX10 **NOT RUN**——
  `docker/CHECKLIST.md` v0.0.8 清單 0/5，先前各版未閉項照實掛賬。
- ROADMAP v0.0.8 ✅ 旗**未翻**——待 Roy 批准（批准門，本刀不代翻）。

### UI/UX 重設計刀群 R1–R5（增補 12/04，設計＝design 檔 §6＋`docs/evidence/v008-redesign/` anchors）

五刀＝R1 設計系統層／R2 Dashboard 四區重建／R3 路由分裂／R3b run-list
duration additive／R4 Run Detail 六區重建／R5 收尾（本節）。全部前端
derive 經純模型（誠實律：只陳述觀察，缺失不虛構），紅線檔位元組零動。

- **路由**（R3）：`#/`＝Dashboard（全幅四區，無表格）、`#/runs`＝Runs
  Explorer（表格主視圖＋≥1280 master-detail）、`#/run/:id`＝RunDetail
  深鏈（scheme 不動）、`#/datasources` 不動。導航＝Dashboard|Runs|
  Datasources 三項。
- **設計系統層**（R1）：tokens.css 新增 typography/spacing/radius/state
  刻度（anchor 衍生，色值零動——tokens.test.ts 釘）＋theme.css utilities
  （`.ds-strip/.ds-grid/.ds-panel/.ds-kpi-*/.chip/.tooltip-system` 等）＋
  Badges/Section/Tooltip 共用元件（focus/disabled 態統一）。
- **六區 Run Detail**（R4）：zone1 摘要列＋四徽章（restyle-only，
  OverviewBadges 語義釘復跑）；zone2 雙軌比例時間軸（純模型
  `runModel.timelineTrack`＋`assignLabelRows` 區間 packing——≤400px Pane
  零碰撞律由 0/10 實測背書），cockpit rail 留任 companion（keep-as-
  companion 裁決）；zone3 kind-fold 密度流＋**單承載過濾律**——stage 點
  擊只經 `trace.worker_id == worker.session_id` 相等（零時間推測，無承載
  者如實說 cannot be narrowed）；zone4 行內 inspector（零 modal/portal）；
  zone5 Artifacts 三態軌不動；zone6 右欄 ladder/verification 表/relations/
  completeness。
- **誠實面孔**：open-ended＝ended 缺席 ONLY；零持續（started==ended，秒
  級時鐘常態）渲染為**真位置 micro-tick**（R5 F-R4-R1 修正——R4 盤點時
  發現零跨段被畫成「到窗尾」，與 running 臉無法區分，違反 bar 自身的
  width=elapsed 說明）；負跨（skew end<start）同走 tick＋clamp0，title
  帶兩個原始時間戳。時間不可解析→序數均布桶（timeMissing），不插值。
- **R3b amendment＋owner ruling B 引用**：run-list item 新增 OPTIONAL
  `duration_ms`，與 `GET /api/v1/stats` duration **同一衍生路徑**（query.
  `_run_duration_ms` 單一定義點，decoy 釘證明兩面同移）；absent＝鍵不出
  現＝誠實（never null/0）。ledger 12/05 ruling B。R5 收尾把契約描述中
  「BASE seven-property face」誤字改nine（凍結 digest 覆蓋九個 BASE 屬
  性，required 仍七——docs-only 一行，同刀 RE-PIN
  `eceb2dca…`）。
- **響應式矩陣**（R5）：3 路由 × 1440/1280/1000/768/390 共 15 格截圖＋
  overflow 零斷言（`.superpowers/sdd-v008/shots/r5/r5-overflow.json`——
  15/15 offPageN=0、scrollW==vw）；timeline 碰撞復測 0 pairs
  （natural/379/461 root-width forced）。
- **一致性盤點**（R5 腳本 `r5_consistency.py`）：hex literals＝僅 2 處
  theme.css 註解內對比度算式（非 declarations，守門釘綠）；raw px＝斷點
  與 anchor 尺寸（639/719/767/900/1280/379/461、touch 44px、dense 30px、
  h1 560px、spine 縮排 39px、popover 180/200px）逐一正當化或登記見
  `r5-report.md`；theme.css R1–R5 append  blocks 跨塊重複 selector＝
  **0**（無需 merge）。
- **e2e DoD 重跑**：`.superpowers/sdd-v008/e2e_v008_r5.py`＝原五條更新
  至新路由＋⑥anchor-parity 幾何表＋⑦三路由零括號/零CJK DOM 全探針，
  連續兩輪全綠（輸出見 `r5-report.md`）。
- 基線：pytest **819 passed＋1 skipped**（R3b 後盤不減）／vitest
  **693 passed**（688+5 adds：零跨 tick×2、負跨×1、F-R4-R2 行為語料×1、
  R3b floor 律×1）／tsc＋build 綠。

### 批准後精修刀群 V1–V5（增補 12/05，設計＝design 檔 §7；批准包 v2
**未批准**，Roy 六類審查意見逐條納入本分支——不升版、不 tag、不 merge、
不自批，待人審）

- **V1 時間有效性法則（審查 §1）**：判讀層單一法則 `query._duration_state`
  （`82c7199`）——雙端點可解析且 delta ≥ 0 ⇒ 有效；delta < 0 ⇒ INVALID
  （clock skew，永不進聚合）；端點缺失/不可解析 ⇒ 前者 UNMEASURED
  （鍵缺席絕不填 0）、後者 INVALID（controller 12/05 裁定：malformed 與
  「未完成」分流計數較不誤導，design §7.1 措辭已同步）；zero ⇒ 有效實測。
  全部修復住讀取/衍生路徑——**原始事件零覆寫**（stats 呼叫前後 canonical
  列 sha256 逐位元組等值釘）。naive ISO 戳讀取期視同 UTC＝
  **F-T2-R12 正式收編**（BASE 500／HEAD 200 A/B 實證）。契約觸點＝
  stats duration facet additive optional 鍵 `invalid_n`（⊆ missing_n，
  >0 才發，absent 紀律同 R3b）。先前登記 v-next 的「負跨度無守門」
  （R3b-R3）由 OWNER 指示解阻，本刀修復＝執行非漂移。
- **V-T trend 連接裁決（§7.5a，owner ruling）**：「不連起來怎麼叫
  Trend」——count 系（runs_n/failed_n/tool_calls）資料窗內無事件桶改
  **真 0**（窗為全語料 cohort，sum(runs_n)==totals.runs 恆等式既成——
  0＝此庫此窗確實無啟動，非虛構）；usage/token 系真未觀察維持 null，
  斷口以**虛線 bridge** 連接相鄰實點（hover 標注 interpolated range；
  bridge＝視覺連續非資料連續，edge gap 不跨接）。**此為 metrics
  definition change——owner 明文授權（Roy 12/05 steer），非實作走樣**；
  gap-ring 載體與折斷釘依裁決退場/翻新並逐條記理由。恆等式補全＝
  `unbucketed_runs`＋`unbucketed_failed_n`（VT-N-2，additive optional）。
- **V2 RunDetail 資訊架構重排（審查 §2）**：閱讀序改六區＝Run Overview
  （任務/狀態/Duration/Model/Workers）→ Execution Timeline →
  Methodology（cockpit rail 轉本區載體）→ Artifacts → Verification →
  **Raw Events 末位**（搜尋＋kind/stage/worker 篩選＋可展開列＋行內
  inspector 降二級）；首屏密度預算＝區 1–2；觀測性零損失（徽章/五態/
  缺≠0/evidence drill 全保留）——區拓撲＋閱讀序改變，非粉刷。
  同刀自現修復：R4 起 `wt-tone-${status}` 模板字串被 Tailwind purge
  殺光全部 tone 規則＝線上時間軌一直畫空奶油色——靜態 tone 表＋雙向
  purge 釘修復（V2 fix round `f041bcc`）。
- **V3 觸控法則＋響應（審查 §3）**：主要互動控制項 ≥40px 觸控高度
  （M-B3 舊帳兩案結清＋全新高掃）、.wt-seg 透明命中柱（繪製 22px/命中
  40px）、鍵盤 57 stops 零無環、51 disclosures 全可翻；矩陣 20/20 格
  零溢出零碰撞。**登記例外（非靜默）**：≤390px wt-seg slivers raw
  tab_tiny 4 枚（hit-adjusted 閉，鍵盤＋zone-6 篩選覆蓋論證成立）。
- **V4 邊界語料（審查 §4）**：10k-event bulk（實測 stats 330ms／list
  83ms／detail 373ms——**NOT an SLO**，覆測 376/97/421ms 同量級如實
  標）、長時間 run、多 worker fan-out、tool failure/retry/rework、
  clock skew＋malformed 全面孔 sweep、zero-duration、空語料；缺失
  不得誤導＝分母＋n/missing_n/invalid_n 逐面誠實。V4b 抓取態審計＝
  stats Loading+Retry／zone-6 ErrorPanel+Retry／空 registry 不再誤宣
  「no runs」（absence faces 全表見 `docs/copy-en.md` V-cycle 節）。
- **usage 使用語義**：首到事實／雙子事實／live-first 三條宣告義務見上
  「usage 使用語義」節——V 週期零變動，如實沿用。
- **紅線復述（V 週期全程）**：`argus/events.py`、`collector/`、
  `storage.py` DDL、`interpretation.py`、`ingest.py`、`sse.py`、toml 圖——
  全部 V 刀對 **V 週期 BASE `d50fb73`** 位元組零動（各刀 reviewer 獨立
  復算；對 `refs/tags/v0.0.7.1^{commit}` 的 events.py 單行 '-'＝T1 已
  宣告 usage 聲明面）。openapi＝additive-only＋同刀 RE-PIN，鏈見上
  「紅線宣告改寫」節（現盤 **`1a370048…`**）；V 週期對 BASE 的 openapi
  diff 之全部 '-' 行（10）均為 trends **DESCRIPTION 文字**一段按 §7.5a
  owner 裁決改寫（owner-authorized metrics definition change 的契約措辭面——
  type/enum/required 零動，required-list zero-diff 釘照綠），其餘全為
  '+' 鍵/段；終審結算刀 F-B1 之可達性括號 truth-fix 在此累加視圖
  全走 '+' 面（該括號本生於週期內，對 BASE 無 '-' 可示）。
- **e2e_v008.py 退役（終審 SEAT A 裁決 M-1／SEAT B F-B2）**：R 週期路由
  分裂使 T6 舊走查器的 dashboard 選擇子過時＝再跑必給假 RED 閘；
  裁決＝**退役不翻新**（翻新模式與 e2e_v008_r5.py＋e2e_v5.py 覆蓋重複，
  DoD ①–⑤ 腿＝歷史刀產物）。原檔本體零改動，僅頭部加 RETIRED 標註塊，
  如實保留作歷史——不是閘。
- **盤上（V5 閘刀實測，連續兩輪）**：pytest **854 passed＋1 skipped**
  ／vitest **763 passed**／tsc＋build 綠／e2e `.superpowers/sdd-v008/`
  DoD walker 兩輪全綠；v-before vs v-after 截圖矩陣
  `.superpowers/sdd-v008/shots/v-after/`（15 格零溢出＋碰撞 0/0/0）。
  Docker/GX10 檢查表 **NOT RUN**（照實掛賬，見 docker/CHECKLIST.md）。
- **盤上（終審結算刀復跑，連續兩輪）**：pytest **855 passed／0 skipped**
  （該 1 skipped＝~400MB scratch 上限測試之環境依賴面，本盤 TMPDIR 寬裕
  故如實通過＝F-B5 較強數；歷史 854+1 宣告不撤回）／vitest **763 passed**
  ／tsc＋build 綠；`e2e_v008_r5.py` 44 證據行 ×2、`e2e_v5.py` **23** 證據行
  ×2 全綠——結算刀為觸控矩陣補 **RunDetail@390** 腿（N-3：raw under-40
  命中僅得經具名登記面除名＝wt-seg 註冊例外＋label 有效目標，腿內
  如實報數），非例外路徑為零。觸控法則的例外登記處自此唯一化。

## v0.0.7.1 — Superpowers Observability Deepening — ✅ Roy 12/04 親批交付（五刀 T1–T5）

- **裁決登記**（本版生效）：**R14′**（Roy 12/03 修訂三層訊號法——exit≠0 必
  failed（含 pytest 5）；`status==error` 最高；exit==0∧ok 只證明**跑完**，
  `passed` 需結果摘要證據（≥1 執行∧0 失敗），無摘要→not_observed＋basis
  「命令正常結束，結果未觀察到」；原話『失敗要看測試的結果，而非工具執行
  情況』）；**R15**（衍生碼零工具名——結構欄位走通用 schema 探測，prose
  摘要升級走註冊表 `argus/check_grammars.py`，加框架＝加一列＋一釘）；
  **R16**（v0.0.7.1.1：RAM 不足時 4B 不硬撐，0.8B 全量為底盤，缺跑照實
  登記不影響 benchmark 合法性）；**R17**（benchmark 的 rules 臂一律讀
  commit `0432459` 之 T3 法——原 stash@{0} 引用因 stash  dropped 改永久
  位址，cite sha 入檔；F-T3-R5 復點同）。措辭法增補（F-T4-R4 裁決）：
  **Agent 自述永不支撐 outcome 徽章**——self_reported 記錄在 UI rollup 計
  為證據缺口，全自述 run 讀「宣稱完成；未觀察到驗證證據」。

### T1 — 證據分級偵測＋ambiguous 第 5 態（`9bc992c`）

- recognition 值域擴充 `ambiguous`（R13 加態不改欄）；`interpretation.scan_run`
  的 R-C `min()` collapse 翻正：≥2 個 DISTINCT STRONG adapter 同場→conflicts
  上梯子→第 5 態投影（呼叫端以 sorted set 建構＝F-T1-R1 dedup；纯列表重複
  非衝突另有釘）。舊 run 五態相容：v0.0.7 前 stored 值永不 ambiguous、新梯
  子對舊事件流輸出與 v0.0.6 逐值相同（golden 回歸釘 18 臂）。
- `SKILL_STEPS` descriptor 凍結（design C9；Provenance＝controller 12/03 經
  plugin 原生載體盤點＋T1 對沙箱可達實檔逐字校對 15/15；T5 F-T1-R4 複驗
  腿：skill_view 通道抽驗 brainstorming／using-git-worktrees 兩檔，顯式
  編號步驟與釘表逐字一致，零衝突→descriptor 零修訂）。

### v0.0.7.1.1 — System-One 決策模型評估（docs-only，無產品碼）— 2026-12-04

- 全 360 題 law-aligned 盤（`eval/v00711/` @ `111ffcb`）：**RULES 1.000
  （360/360）／Kev-0.8B 0.383（138/360）**，分歧矩陣 `kev✓rules✗`＝0
  （模型正確集為規則正確集之嚴格子集）；abstention kev 2/16＋過度 8/24、
  rules 16/16；FCR @0.8＝28/360（p≥0.8 之答 40.6% 錯，不可閾值化）；
  8 題 fabric eslint/tsc banner kev 全答 `passed`（prose reward-hacking）。
- Kev-4B：沙箱 INFEASIBLE（bf16 8.3GB＞5GB／Q4 投影 ~273h）**未測**；
  發表數字 .817/.756 仍低於 .90 標竿（引用非實測）。
- **裁決（owner brief §3 規則）＝維持 Deterministic Rules；Kev 不整合；
  4B 未測登記** → `docs/adr/0005-system-one-decision-model-evaluation.md`
  （含再評估觸發條件三條）；ROADMAP v0.0.7.1.1 節；報告
  `.superpowers/kev-eval/FINAL-REPORT.md`。

### T2 — Verification 衍生 v2（R9 落地）（`55d8680`）

- RunDetail additive：`verifications`（components `VerificationRecord`/
  `VerificationEvidence`，全 optional，required 零動）。來源優先序
  `status(live metadata) > exit_code(raw twin) > ok(payload) > prose`，
  exit_code/status **只在讀取面衍生**（payload `ok` 平面位元組不動——
  runtimes/hermes.py:335 只讀 `success` 鍵的盲點由 raw twin 的結構化
  `{"exit_code": N}` 翻正，12/03 fixtures/real/state.db 實證）。
- gate C7：verification 衍生對**全 run** 可算（unrecognized 也有
  Verification 面板資料）；steps/hints 面 gate 原樣；復用既有單一
  raw sweep（零第二趟 raw 讀，read-call-count 釘測）。
- **DEPRECATION**：`verification_hints` 自本版本起標記 deprecated，
  與 `verifications` **並存恰好一個版本**（plan 內顯式裁決——避免同一
  刀搬移消費者；下一刀退場）。Shape 原形不動。
- TDD 鏈反偽（review focus 3）：只有 GREEN → `green-only`（UI copy
  「測試通過；未觀察到 RED」隨 T4）；red-green 需 RED+變更 artifact+
  同 worker 同 target 全觀察，命令恆等＝confirmed、相似/跨 worker/
  僅時間近＝inferred/鏈斷。自述 ≠ 驗證：`self_reported` 獨立旗，
  status 恆 `not_observed`，永不升級。

### T3 — 分級 relations＋巢狀 steps＋R14′/R15 法落地（`0432459`）

- RunDetail `relations` 分級：confirmed（raw_ref／parent_worker_id／
  manifest／path-occurrence 載體）vs inferred（同 path／時間接近／
  名稱相似，附 basis 字串）——delegation 歸屬只認 parent/child session、
  metadata `tool_call_id`、worker identity（Review Focus 4，零時間猜測
  升格）。
- `steps` 巢狀 additive（Stage→Step→Activity 三層，`observable:false`
  內部步驟如實render）；v0.0.6 平面形狀位元組相容釘。
- **R14′ 三層訊號法**落地（`derive_verifications`）：exit_code 與
  status==error 壓過 ok（F-T2-R1 在飛腿盲點由 owner 裁決修復——同雙子
  有結構化 exit_code 時 exit_code 優先於 status==ok）；結果摘要證據
  決定 passed，無摘要→not_observed。
- **R15** 註冊表 `argus/check_grammars.py`：CHECK_SUMMARY_GRAMMARS 七列
  ＋FAILURE_SUMMARY_RE；衍生碼（steps.py）源碼掃瞄零框架名釘
  （`test_grammar_law_code_holds_no_tool_names`）；查無語法→not_observed
  恆誠實。
- openapi：RunDetail +`verification`/+`steps` 子欄/`relations`——全
  optional，required 零動（R7 慣例）。

### T4 — 四徽章總覽＋步驟展開＋VerificationPanel（`64f947e`）

- 總覽徽章四源獨立：run 態≠辨識態≠outcome≠證據完整度，各自獨立來源，
  **單一綠章不存在**（四格各自渲染，突變釘 m1 逐格紅）。
- 步驟展開 drawer（Step 層 rows＋內部步驟誠實行「內部步驟，來源原理上
  不記錄」＋rework 弧）；VerificationPanel（check/status/strength/
  source/ts＋raw hop 展開＋宣稱 chip 無 success dot）；artifact drawer
  三態（lit/暗）。五視口 1280/1024/768/420/360 幾何閘零溢出＋視覺
  複核 4 圖合格（`e2e_v0071_ui.py`）。

### T5 — Analytics＋fullflow fixture 族＋承載九筆＋e2e DoD＋收尾（`805266c`＋本刀）

- `GET /api/v1/stats` additive（全 optional）：`runs_with_verification`、
  `verification{passed/failed/partial/not_observed/not_applicable +
  records_total + self_reported}`、`rework_count`、`tool_calls_total`、
  `avg_step_duration_ms|null`、`missing{每指標 value/n/missing_n}`；
  token/cost＝value null＋原因「來源未提供（事件契約無 token/cost 欄位）」
  恆標，缺資料≠0。StatsCards 每卡帶（樣本 n｜缺 m）；單 run 不宣趨勢。
- `fixtures/synthetic/fullflow_home/`：雙臂（importer state.db 生成器＋
  collector live_twin.json）全流程 fixture 族，覆蓋 Superpowers 全流程／
  TDD 正反例／自述 run／混方法論衝突／缺 child session／亂序舊料六面；
  釘＝`tests/test_v0071_fullflow_fixture.py`（雙臂多重集合等值＋DoD 腿）。
- 承載九筆修復（逐條含突變自證，see `.superpowers/sdd-v0071/
  task-5-report.md`）：F-T3-R1 conflicts 重複非衝突釘、F-T3-R2 分類器詞
  彙入註冊表（`CHECK_COMMAND_CLASSES`）、F-T3-R3 RE-PIN 基準改述、
  F-T3-R4 links.step 描述＋過時註解、F-T3-R5 eval 引用改指 `0432459`、
  F-T4-R1 chip 截斷 truncate-1、F-T4-R2 步驟列文案抽純＋行為釘、
  F-T4-R3 a_id↔record join 釘、F-T4-R4 outcomeModel 對稱守門（宣稱-only
  →`claimed`「宣稱完成；未觀察到驗證證據」）。
- **release trio 0.0.7.1**（`query.RELEASE_VERSION`＋`app.py version`＋
  `test_backend_api` 釘；`CONTRACT_VERSION` 留 0.0.3——additive 不升約，
  ADR-0004）。
- **interpretation PRODUCED_BY 由來**（brief §Task5-3 提問的盤上答案）：
  本版動 scan 面的**不是 T2** 而是 **T1**（`git log refs/tags/v0.0.7^{commit}..HEAD --
  interpretation.py` 判定邏輯改動＝獨 T1（另 T5 自身 stamp bump 一筆，純標注）；
  conflicts lift 改變判定——run 可投影第
  5 態）→依「stamp 跟 scan 邏輯走」先例**升** `@0.0.6`→`@0.0.7.1`
  （brief「不動」預設之**偏離登記**，理由＝預設前提「verification 不入
  interpretation」仍真，但 T1 另動了同檔判定）。重放穩定不受影響：
  revision 比較 tuple 無 produced_by，同判定重掃仍零追記。storage plane
  對 v0.0.7 **零 diff**→無 stamp 可動，不搬。
- e2e＝`.superpowers/sdd-v0071/e2e_v0071.py`：指令書 §8 DoD 10 條逐條
  證據行，連續兩輪全綠（port 8910+ curl 探空＋flock）。
- **終審修復刀（12/04 雙席 minors 收口）**：FB-v0071-R1 fullflow fixture
  綠臂對話兩句簡中→繁中（`build.py` 原文＋`live_twin.json` 以 README
  指令**重建鏡像**，雙臂相等＋drift 釘隨之復綠）；FB-v0071-R2 brief §1
  「Worker 關聯未確認」出貨——run 有 delegate_task 活動而 worker 歸屬邊
  ＝零時，RunDetail 通用時間軸與 SuperpowersWorkflow 軌道 worker 區
  逐字顯示（`stepsModel.workerLinkUnconfirmed` 純閘；vitest 雙臂釘：
  有邊臂**必須不顯示**＝突變已紅、e2e 加 DoD3 DOM/API 證據行，
  CHECKLIST §4 措辭逐字對照如原樣可驗）；F-T5-R1 上段 PRODUCED_BY
  計數句重寫＋全稱 ref（改於上方那條）；F-T5-R2 e2e stale-server
  腿 pidfile 讀取＋按 PID 殺前移至 WORK 清空之前（socket-scan
  fallback 保留）；R5 `.gitignore` += `node_modules/`。
- 盤上：pytest **734 passed＋1 skip**／vitest **495**（基線 614+1/417
  只增不減）；紅線總自證 vs `refs/tags/v0.0.7^{commit}`：events/ingest/
  semantic-pipeline/taxonomy/maps/skeleton/storage 零 diff、openapi 僅
  additive、sentinel sha256 比對通過。

## v0.0.7 — Artifact Intelligence — 2026-12-03

任何含檔案操作的 run（兩臂皆然）可回答「這檔案是哪個 worker 在哪個
stage 產的」；無證據處如實「未觀察到」。Implementation complete,
awaiting owner approval（待 tag）。路 A（owner 核准 12/03）：`artifact`
事件由正規化端從完整 args 產出入事實流，讀取面 query-time 衍生，重放
冪等靠 stored-seq 保留＋尾附。

- **Grammar**（`argus/artifacts_grammar.py`，純模組鏡像 steps.py 紀律）：
  `ARTIFACT_TOOLS = {write_file:(path,), patch:(path,), write:(path,
  file_path), edit:(path, file_path), execute_code:()}` — 只列寫語義工具；
  `execute_code` 以**空 key 組留在表內**作 documented negative（terminal
  命令 `echo > f`／redirect 不抽不猜）；read 類不在表＝零產出。path
  照原值（絕對/相對不正規化）、非空字串才收、canonical 抽取發生在
  **200 字元摘錄截斷之前**（Review Focus 2）。kind 恆為 generic `"file"`
  （ADR-0001：零方法論字詞）。
- **雙臂產出端**：normalizer `_message_events` 於命中列的 tool_call 後
  扇出 artifact（列尾、call 序——保持 positional manifest ids 穩定）；
  collector `_pre_tool_call` 以同一 grammar 回 `[tool_call, *artifacts]`。
  同一 session 兩臂 artifact 多重集合（path×kind×worker）相等——
  chaos 釘（test_collector_reconcile）＋ fixture 資料面實證
  （tests/test_v007_artifact_fixture.py × `fixtures/synthetic/artifact_home/`）。
- **重放尾附**（builder-check #2 缺陷的解）：importer `_plan` 段先讀各
  run `storage.stored_event_seqs`——既有 event_id 保留 stored seq 且 seq
  欄以存量位元組為準（hash 恆等、零 id-conflict），新事件（normalizer
  長出的增量、同 dataset 亂序補匯列）一律尾附 `max(stored)+1..`，
  chronology 由 occurred_at 承載（R8；正門 R1/R4 語意零變動）。
  同 dataset-id 重跑指令與邊界見 docs/collector-install.md §3.1。
- **讀取面**：RunDetail +`artifacts`（契約唯一 additive 觸點：
  optional＋`ArtifactEntry`/`ArtifactOccurrence` components，required
  數組零變動）；`_artifacts_view` 三泳道配對（evidence→同列 raw_ref
  語法命中序→live 邻接），stage 在 **occurrence** 層（D3 裁定）由同趟
  steps_view span∧worker 判定；`ok` ∈ {True, False, null}——無結果可配
  ＝未觀察到，絕不預設成功（Review Focus 4）。
- **UI 檔案軌道**（取代 v0.0.6 靜態空卡——「契約存在、來源未提供」卡
  退場）：`web/src/artifactsModel.ts`（laneState 三態 data/
  write-calls-silent/empty——FB-07-1 修正，原四態 pre-v007 退場、
  buildArtifactLane x=occurred_at、
  stageLineText、CROSS_RUN_SCAN_CAP=200）＋ `views/ArtifactLane.tsx`
  （dots+word 三編碼、同 path 細線（單真相源＝points min..max）、
  drawer＝path/worker/stage/結果＋同 run 序列＋跨 run 有界手動掃描＋
  raw hop 可展開回溯 raw_ref）；兩臂皆掛、零新路由、零 href。
- **release trio 0.0.7**：query.RELEASE_VERSION、app FastAPI version、
  test_backend_api pin 三處齊動（「版本字串紅線例外」；app.py hash pin
  同刀重釘）。**`interpretation.PRODUCED_BY` 刻意留在 `@0.0.6`**——本刀
  scan 邏輯零變動（artifact 事件永不進 interpretation/recognition/
  revision 判定，ADR-0001），label 語意是「產生該 record 的程式碼
  版本」；先例＝v0.0.6 出貨時 storage/produced_by 依實際變動走位。
  版本一致性釘測試对此容忍（`test_backend_interpretation` 釘 @0.0.6
  恆綠）。
- **計數**：pytest **614 passed + 1 skipped**（基線 606+1，零流失；
  +5 artifact fixture、+2 artifacts_read（F-T2-R1/F-T1-R4）、+1 replay
  backfill（F-T1-R2））；vitest **429 passed**（基線 419，零流失；+6
  model（F-T3-R2/R3＋rawHopOf）、+4 ArtifactLane grep 釘）；e2e_v007
  連續兩輪全綠（驗收題＋重放證明）、e2e_v006 依翻轉規格更新後全綠。
- **誠實邊界**：「呼叫了寫入工具」≠「檔案建立成功」；有寫入呼叫、
  無檔案事件的 run 如實出 write-calls-silent 提示（含「以同 dataset-id
  重跑可得」）；跨 run 掃描措辭只宣稱已掃描數，
  不宣稱完整（F-T3-R3：cap 截斷時不把本 run 加進計數、spine 恰止於
  cap＝窮盡）；**GX10/Docker 全部 NOT RUN**——`docker/CHECKLIST.md`
  v0.0.7 清單 0/4，v0.0.3.2/0.0.4/0.0.5/0.0.6 未結項照實掛賬。
- **修正（whole-branch review，出貨前）**：FB-07-1——laneState 的
  pre-v007 態以伺服器 `InstanceInfo.version`（RELEASE_VERSION）判庫
  Era，發佈後永不觸發＝死碼；且庫 Era 無法由伺服器標籤代理。
  退場該態＋`isPreV007Release`，收斂為三態（data／write-calls-silent／
  empty），重放可得的真相以兩子句併入 write-calls-silent 文案；
  軌道不再探 /instance。連帶 F-T4-R1（build.py 預設輸出改
  tempfile.mkdtemp，不落版控路徑）與設計 §3.4／README／CHECKLIST
  同步行實。計數：vitest 417（429−12：isPreV007Release 釘 11 退場、
  laneState 四→三態併釘 −1、新增 model 零版本引用 grep 釘 +1）；
  pytest 614+1 零變動（純前端刀）。

## v0.0.6 — Methodology Observability Deepening — 2026-12-03

Superpowers runs open as a drawn workflow (cockpit rail: phase nodes,
status dual-coding, rework arcs, delegation dots, per-node evidence
drawer); unrecognized runs are honestly SPLIT into
`unrecognized` / `insufficient-evidence` / `unknown` — all four
recognition states derived from canonical events only (no guessing, no
confidence — ADR-0002). Implementation complete, awaiting owner
approval. Version plan (Roy amendment 3, 12/02): Artifact Intelligence
moved intact to **v0.0.7**, Advanced Observability deferred to
**v0.0.8**; roadmap otherwise unreordered.

- **Steps derivation** (`argus/adapters/superpowers.py` WORKFLOW
  descriptor — the 15-skill inventory table-pinned — plus new pure
  module `argus/steps.py`): phases/instances/spans/order-notes derived
  **query-time** from the run's canonical events and the same-pass raw
  full-text fingerprint sweep — never read from the interpretation
  record, so markers arriving AFTER the last record append stay visible
  (builder-check #6; e2e-proven: instances grow while
  interpretation_id stays identical). Phase status is judged ONLY by
  run/worker status events — a marker locates, never completes
  (Roy correction 1); the fold order sends interrupted/timed_out/
  ambiguous to `unknown`: **interrupted is not done** (review
  F-T1-R1). Skipped phases read 「未觀察到」 (observed-absence),
  repeats 「第 N 次觀察」, rework 「順序回收」 — no compliance, no
  cause claimed (ADR-0002).
- **Contract amendment 2026-12-02 (ledger-R5 freeze, OWNER-approved
  additive)** — landed by the T3 blade, ratified here: (a)
  `contracts/semantic-pipeline.md` append-only §§10–13 (§Recognition
  four-state ladder, UI wording explicitly non-contractual per Roy
  amendment 2, import/live arm asymmetry registered as observed fact,
  legacy-NULL read-time fallback never a rewrite; §Derivation —
  steps/hints are query-time views, not stored, not revision-compared,
  the ledger-R5 output shape frozen verbatim, declared evidence never
  a step, markers locate but never establish status, `unobserved` is a
  display state; §Revision amendment — comparison tuple now
  `(methodology, dev_activity, recognition)`, original §§1–9
  untouched); (b) `contracts/argus.openapi.yaml` RunDetail gains
  OPTIONAL `recognition`/`steps`/`verification_hints`,
  InterpretationRecord gains OPTIONAL `recognition` — both `required`
  lists byte-identical vs BASE, every other component hash-pinned in
  `tests/test_contracts.py` (aggregate digest + protocol/ingest trio
  pins). The T2 test-only validation accommodation (F-T2-R1) is
  RETIRED at this landing point: wire responses validate against the
  REAL schema, and nested strictness is pinned BEHAVIOURALLY at all
  four frozen sites (F-T3-R3 carried fix — each site's
  `additionalProperties` flip mutation kills exactly its own test,
  1:1 proven).
- **Verification hints** (§5.3): deterministic raw-text regexes
  (`test-observed` / `vcs-observed`) ride the same sweep, associate
  into phase spans by ts, and cite only the events' verbatim `ok`
  booleans — no exit-code parsing, no pass/fail claims. The TEST/VCS
  activity-taxonomy mapping stays honestly vacant in the hermes map
  (command-text parsing must not enter runtime vocabularies);
  `hermes.toml`, the four contract files, collector/ and the
  fact-stream DDL are ZERO diff (red-line pinned).
- **`recognition` column**: interpretation table +1 (idempotent
  ALTER-then-ensure migration; legacy-NULL rows surface via read-time
  derivation, never a rewrite). The import/live arm asymmetry (an
  interrupted run reads `unrecognized` via the folded history door,
  `insufficient-evidence` via live) is registered in the contract
  addendum, not a bug to fix.
- **Web: methodology-specific split (R6 redesign)**: recognized
  superpowers runs render the owner-approved cockpit rail ("draw the
  workflow, not list it") — horizontal phase rail with shape-coded
  glyphs + status words, dotted rework arc, bootstrap dashed
  pre-node, connector-grammar legend, right drawer (instance timeline,
  verification strip, evidence drill to raw), everything else demoted
  to hairline fold rows; <640px becomes a vertical spine, drawer
  below-rail <1280px (pure CSS, zero JS width branching). All other
  runs keep the generic view + paged 事件流 + honest artifact
  empty-state. In-app href-hash jumps are extinct (F-T4-R1: the hash
  router proved to unmount the view — worker attribution is now a
  button driving `details.open` + `scrollIntoView`, e2e
  regression-pinned). The generic zone-5 card tells the version-gating
  truth instead of blaming the source (F-T4-R2 carried copy).
  Design-system discipline preserved: tokens single-source,
  `methodologyTone` sole table, state never color-only, 40px floors.
- **Release label**: product version 0.0.6 (sidebar InstanceInfo +
  FastAPI app.version + test pin; `contract_version` stays "0.0.3" —
  additive read-model amendment, feature-probe discovery per ADR-0004;
  openapi info.version untouched at "0.0.2" — three-for-three check,
  R-T4-1 lesson).
- **e2e**: `.superpowers/sdd-v006/e2e_v006.py` — seed-door inventory,
  wire/DOM structural split (sp-rail 1/0 vs events-page 0/1), node
  glyph↔wire-status per-node comparison, drawer single-line timestamp
  geometry, anchor regression, the live
  insufficient→unrecognized→recognized transition with the
  record-staleness nail, empty-db companion shot, five viewports ×
  both arms zero h-overflow (one real find fixed en route: edge-node
  skill-chip popover spilled the scroll box at all desktop widths —
  clamped in CSS, F-T5-R1). Two consecutive green rounds.
  RunDetail-with-steps GET latency: **p50 1.4–2.8 ms / p95 2.4–3.6 ms**
  (N=20, seeded store; `.superpowers/sdd-v006/latency-v006.json` —
  v0.0.5's latency.json measured the hook→SSE pipe, a different
  quantity; no >10× flag).
- Tests: **545 pytest + 1 environmental skip**, **332 vitest**,
  tsc/build green, e2e green ×2. Docker/GX10 **NOT RUN** (sandbox has
  no daemon; checklist `docker/CHECKLIST.md` v0.0.6 section, 0/5 —
  the v0.0.5 0/8 list remains open and is not claimed closed here).

## v0.0.5 — Hermes Collector Plugin (push) — 2026-12-02

Real-time event push replaces scheduled pulling as the primary Hermes
integration. Implementation complete, awaiting owner approval;
**contracts/, backend product code, web/ and dashboard/ are zero-diff.**

- **Collector plugin** (`collector/`, repo top level, install runbook:
  [`docs/collector-install.md`](docs/collector-install.md)): official
  observer hooks → Event Protocol → `POST /ingest` (origin `live`),
  fail-open wrapper (host never sees a collector exception), dedicated
  push thread, run_id derivation identical to the importer arm.
- **Offline buffer (reliability-spec §5 honored for the first time)**:
  append-only JSONL spool with write-ahead ordering, dead-letter file
  for every non-retryable outcome (incl. rejected-inside-a-200),
  repair-on-open for torn tails, exponential backoff 1s→60s with full
  jitter as the contract-mandated default, restart-resume with seq
  reseed from buffer + db high-water.
- **Reconciler arm (對帳臂)**: `state.db` messages-id cursor +
  sessions content-hash enumeration (catches zero-message child
  sessions); cross-arm dedup via time-free fact signatures (never
  event_id equality); SIGKILL crash convergence proven slot-for-slot
  against the importer terminal; unended-snapshot defer rule keeps the
  live arm's sequence slots (review F-R1).
- **Privacy tiers (R-COL-1)**: `full` (default, same-machine) and
  `skeleton` (opt-in, per-profile) — skeleton pushes structure + the
  fingerprint whitelist channel (tool name + methodology markers
  extracted from args); message/result prose is honestly absent and the
  tier rides every event's `metadata.tier`. Fingerprint survival is
  e2e-proven through the unchanged backend/UI evidence path.
- **Delivered-ledger trim (C2)**: bounded growth — open runs keep every
  line (F-R1 evidence), closed runs keep their last 8, compaction past
  a line trigger; convergence is guarded by cursor+manifest+hash legs,
  so trimming never loses truth.
- **Live e2e latency** (same-machine loop, full-speed hook flow against
  real uvicorn): hook→SSE-visible p50 ≈ 13–28 ms, p95 ≈ 18–38 ms
  (two measured rounds; artifact `.superpowers/sdd-v005/latency.json`).
- **Methodology seam twin**: fake second methodology adapter
  (`tests/fixtures/fakemethodology/`) proves "adding a methodology
  touches no Core" with hash-pinned `interpretation.py`/`storage.py`.
- **Cron-scheduled importer DEPRECATED** (owner ruling 12/02): the
  reconciler arm wins on precision and latency; the one-shot onboarding
  import command remains (runbook §3).
- Tests: 437 pytest + 1 environmental skip (438 collected), 283 vitest,
  tsc/build green. Docker/GX10 **NOT RUN** (sandbox has no daemon;
  checklist `docker/CHECKLIST.md` v0.0.5 section, 0/8, GX10 optional by
  owner ruling).

## Earlier releases

| Tag | Date | Headline |
|---|---|---|
| v0.0.4.1 | 2026-12-01 | typography: identifier truncation system (web-only) |
| v0.0.4 | 2026-12-01 | extensibility hardening: registry seams, `/stats`, demo generator |
| v0.0.3.2 | 2026-12-01 | SQLite read-path concurrency, Warm Gruvbox design system |
| v0.0.3.1 | 2026-12-01 | audit-driven fixes (S2 loopback bind, masking) |
| v0.0.3 | 2026-11-30 | standalone backend + dashboard, SSE, docker |
| v0.0.2 | 2026-11-30 | contracts layer (no runtime change) |
| v0.0.1.1 / v0.0.1 | 2026-11-30 | Hermes plugin: real-format replay |

(v0.0.2.1 was a reconciliation release without its own tag — see the
`2026-11-30-argus-v0021-v003` plan/ledger pair.)

See `docs/ROADMAP.md` for the full per-version narrative.
