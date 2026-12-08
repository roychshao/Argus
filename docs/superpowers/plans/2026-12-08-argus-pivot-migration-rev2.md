# Argus v0.0.11 — PIVOT 遷移設計刀 REV2（DESIGN ONLY，2026-12-08）

> **取代指針（2026-12-08 owner REV4 簡令，續下條 REV3 指針）**：本檔之
> §1.1 謂詞表（DONE/FLOW 行，經 REV3 後由 REV4 §1/§2 定稿）、§5 X7 分析之
> standing 狀態（REV4 §5.2 登 owner 傾向 A 待準）、§9 C.1 v2 deviation 列形
> （REV4 §2.6 `sources[]` 為 additive delta）— 另由
> `2026-12-08-argus-pivot-migration-rev4.md` 接棒取代；其餘前提地位不變。

> **取代指針（2026-12-08 owner REV3 簡令）**：本檔之 §1.1 DONE/FLOW 行、
> §1.2 [G3]/[G6]、§3.1 Dataset-declared 行、§3.2/§3.3 sha 漂移句、§4.2
> 規則 2/4、§11 — 由 `2026-12-08-argus-pivot-migration-rev3.md` 取代；
> 本檔其餘章節仍為有效前提（詳見 rev3 §0.1 取代清單）。

Status：**遷移設計修訂刀 #2**。owner 12/08 對 BASE
（`2026-12-08-argus-pivot-migration.md`，tip `74e3c52`）發七項跟進簡令
（F-1..F-7）＋兩項裁決記錄令（F-7/F-8 併條），本刀逐項成文。依本倉
house 慣例以**新檔就地取代（supersede-in-place）**BASE 指定段落——先例
＝E-1 REV1/REV2/REV3 皆新檔自我宣告取代、舊檔原封不動。**取代清單**：
BASE §C.1 五型錄映射表＋§C.2（本檔 §1 判定表取代其邊界部分，四條件律
本體沿用為子程式）；BASE §C.4（本檔 §3 粒度表取代）；BASE §B.3 判定
「下架＋除帳」（本檔 §7 按 owner F-7 裁決改寫）；BASE §E.2「famA/famC
系含載體」句（本檔 §6 實跑修正）；BASE §G（本檔 §11 縮減）。BASE 其餘
章節（§A、§B.1/2/4/5/6/7/8/9、§C.3、§C.5、§D、§E.1、§F 原有腿）為本檔
**有效前提，零觸碰**。零代碼、零 contract/OpenAPI/web 套用、零 register
觸碰（git diff 全 docs：本檔＋`docs/evidence/v011-migration/rev2/`）。
標記紀律：**FACT**＝本盤 file:line 或實跑探針
（`docs/evidence/v011-migration/rev2/probes.txt`，tip `74e3c52`，續 BASE
P1-P6 之序為 P-R1..P-R6）；**PROPOSAL**＝建議待 owner 裁；
**UNVERIFIED**＝本沙箱不可達。輸入：①BASE 全文；②研究書
`docs/evidence/v011-positioning/argus-skill-observability-research.md`；
③E-1 rev2/rev3；④owner F-1..F-8 簡令逐字（本檔各節首行引用）。

## 0. 結論先行＋前後對照（BASE → REV2）

| # | BASE 原文（句義） | REV2 判定 | 本檔 |
|---|---|---|---|
| 1 | §C.1 五型錄映射表以散文條件界邊 | **重制為正式判定表**：每個 contract 斷言列→恰一種類（或不發），守衛互斥且完備；發現並修 **Missing×Skipped 重疊矛盾**（BASE 兩行在「run 已完結∧後序步驟已被觀察」同時成立——加 ¬FLOW 析取互斥化）；**Extra artifact 裁定＝不在偏差型錄**（載體論證，§1.4） | §1 |
| 2 | §C.1 Unverified 單態（「完結掃描內無有答覆 occurrence」） | **四態細分成文**：未驗證/驗證未執行/驗證無結果/驗證不通過——各配既有機構 file:line；**放置裁決（本刀自決＋理由）**：型錄仍五名（Q-P4 逐字不動），Unverified 住 deviations[] 的只有態 2/3（加 `sub_state` 欄），態 1/4 歸**驗證狀態平面**（非偏差） | §2 |
| 3 | §C.4 三態映射表（欄位級） | **升級為粒度表**：平面×所答命題×載體；dataset 級 declared **永不得**充當 run/occurrence 級證據（正面成文）；**多執行配對律**＝最近前置載入（既有 window 機構原樣實裝，實倉 famC 雙載 writing-skills 為證）；不可歸屬時降態＝§2 態 1，永不猜 | §3 |
| 4 | §B.2/D.1「自建 skill 零註冊可觀察＝期末驗收」（一句話） | **形式化閘**：(a) FACT 核驗——現行偵測路徑**確屬註冊相依**（query.py:551 閘＋指紋掃描雙通道，P-R3），故提 generic 載體修正（`payload.name=="skill_view"` 閉集欄判定，零指紋零 profile）；(b) 最小可用解析器範圍（兩隻本環境自建 skill 實形引證，標題詞表不入判據）；(c) 期末閘測案（自建 fixture 全鏈路＋git-diff 零 profile 機械斷言） | §4 |
| 5 | §B.5/G-1「X7 轉緊急、實作前必裁」 | **影響分析完成、不代裁**：兩候選各以 rev3 語法全文規格化，四域走查、行為差表、複雜度/相容數字、可分辨腿＝**既有腿零條**（兩制在全部已發腿觀察等價）；截止日 P1-刀3 如令登記；「owner decides」 | §5 |
| 6 | §E.2「famA/famC 系含載體→預謀 RE-PIN」 | **實跑修正**：tip 74e3c52 全盤掃描——載體腿＝{golden-trap, famA, famB, famC, famE} run-detail 腿（famD 零載體可證零動）；逐腿 digest 表＋BEFORE 文字落檔；RE-PIN 維持待 owner 逐腿審 | §6 |
| 7 | §B.3「kanban profile 下架＋K2 橋刀取消＋S1-K1 欠帳除帳」 | **owner F-7 裁決覆蓋**：kanban＝**靜默註冊**（registered-not-surfaced 常態化）——下架撤案；**除帳宣告改為欠帳如實留帳（open、不排程）**：K2 取消＝不再實作，≠債已清；contract-vocabulary 重分類若另日落地，屆時才除帳（條件句登記） | §7 |
| 8 | §G-5「建議期末換裝」 | **owner F-8 裁決＝定案**：v0.0.11 期末統一換裝；docs 一句版得先行掛（§A.1 態樣改標 staged）；ROADMAP:10 換行＝期末、連證據 | §8 |
| — | §G 五問 | 縮為三問（X7、RE-PIN 批准、[skill] 段粒度）；F-5/F-6 從「問題」轉「本檔附表產物」 | §11 |

基線（本刀新規實跑 @ tip `74e3c52`，P-R1）：golden **44/44**，aggregate
`040c9591ea148d9d…`（與 rev3 基線同值＝零漂移實證）、對稱 **14 passed**、
全盤 **1235 passed + 1 skipped**。

---

## §1 [F-1] Modified / Missing / Skipped / Out-of-order / Extra 邊界正式化

> owner F-1 逐字要點：Modified vs Missing vs Extra Artifact 邊界明定，
> deviation 不准重複或互相矛盾——給定觀察到的步驟/產物情境，恰一種偏差
> 分類發火（或不發）。

### 1.1 正式謂詞（全部以既有載體定義，零新造事實）

對契約斷言列 r（型別 ∈ {step 列、artifact 列、verify 列、order 規則列}）：

| 謂詞 | 定義 | 載體（既有） |
|---|---|---|
| `OBS(S)` | 步驟 S 在其執行窗內被語法行命中（第 N 次觀察亦真值） | grammar rows × window（`steps.py:873-881`，§11「重複＝第 N 次觀察」律） |
| `FLOW(S)` | ∃ 同契約、宣告序在 S 之後之步驟 T：`OBS(T)` | 同上（序事實＝序號比較，非推論） |
| `DONE` | run 完結證據（`run_status∈{done,failed}` 摺疊 ∨ landed ledger 行） | BASE §C.2 M2 律照用（`runtimes/hermes.py:470`、§15 mechanical 層） |
| `DET(x)` | x 有硬偵測手段（≥1 語法行或 ≥1 runner 行） | BASE §C.2 M3 律照用（checks 表 `check_grammars.py:159-163`） |
| `SCAN` | 掃描域非退化（無 orphan 跳過/字節遮蔽/衍生失敗命中 x 載體） | BASE §C.2 M4 律照用 |
| `ART(A)` | 產物 A 之宣告寫入事件被觀察 | artifact 事件＝寫意圖宣告（rev3 §5.1 定案讀法） |
| `CC(S/A)` | **形態衝突**：`OBS(S)` ∧ 落地實據與契約宣稱形態相左（claim×ledger 雙軌相左 ∨ E-1 forbid 命中＝作偽） | 4A 雙軌律（`evidence_grammar.py:165` 起）＋ rev3 §5 作偽律 |
| `VPASS(A,V)` | ∃ 綁定至 A 之 verify-V occurrence 其 verdict==passed | occurrence 表（`steps.py:1061-1069`）× tier 律（:613-651）× links.artifacts（:783） |

### 1.2 判定函式（每斷言列恰一值；發火即一列 deviations[]）

```
DECIDE(r):
  r = order 規則列（宣告 S1≺S2）:
      OBS(S1) ∧ OBS(S2) ∧ observed-order(S1,S2)=違反      → Out of Order   [G1]
  r = step 列 S（¬OBS 支）:
      ¬OBS(S) ∧ DET(S) ∧ SCAN ∧ FLOW(S)                    → Skipped        [G2]
      ¬OBS(S) ∧ DET(S) ∧ SCAN ∧ DONE ∧ ¬FLOW(S)           → Missing        [G3]
      （DET/SCAN/DONE 任一缺）                              → 無列（not_observed 顯示態）[G4]
  r = step/artifact 列（OBS 支）:
      OBS(S) ∧ CC(S/A)                                    → Modified       [G5]
  r = verify 列 V（宣告驗收標準，綁 S 或 A）:
      (OBS(S) ∨ ART(A)) ∧ DET(V) ∧ SCAN ∧ ¬VPASS(A,V)
        ∧ ∃ 呼叫跡象（tool_call 命中 V 之 runner 語法）     → Unverified     [G6]
      （無呼叫跡象者走 §2 態分派——G6 只收「有觀察、無合格驗證結果」）
  產物事件 e 不被任何 artifact 列宣告（extra）:            → 無列（§1.4）   [G7]
```

守衛 [G1]..[G7] 作用域互斥：order 列只答「位置」、step ¬OBS 支只答「缺席」、
OBS∧CC 支只答「形態」、verify 列只答「驗證結果有無」、extra 不在域內。
**同一步驟可在不同列各發一種**（例：S 被觀察且產物形態衝突→step 列
Modified；其宣告驗收 C 跑了無答覆→verify 列 Unverified）——這是**正交
非重複**：每列答不同契約問題，deviations[] 列層面無重號。

### 1.3 Modified 的正身定義（owner 指定形）

`Modified` ＝ **步驟被執行（或產物被宣告產出）∧ 其落地實據（產物形態/
驗證斷言/ledger 宣稱）與契約宣稱形態相左**——必須有**正向衝突證據**
（雙軌相左或 forbid 命中），「做了但不一樣」；
vs `Out of Order`＝**位置**命題（做了、形態無事、順序違宣告）；
vs `Missing`＝**缺席**命題（無被執行證據）；
vs `Unverified`＝**驗證狀態**命題（做了、產物在、驗證無合格結果）。
四者命題軸各異：內容/位置/存在/驗證——軸分離即無互相矛盾之結構基礎。

### 1.4 Extra artifact：裁定＝**不在偏差型錄**（本刀裁＋理由）

1. **載體論證**：偏差的法律定義＝「宣稱 vs 觀察之差」（§A.2），extra
   產物不被任何宣稱否定——契約是**存在式**宣告，無處宣告「僅此等產物」；
   全稱否定（「契約未宣告之物必不發生」）在語法上不可表達（rev3 §4.2
   absence 無證據面律同款），發列即違反「偏離必須有載體」。
2. **型錄紀律**：Q-P4 型錄五名 owner 逐字凍結，加第六名「Unplanned」
   ＝型錄變動，屬 owner 權限，非設計刀可代。
3. **它有誠實的家**：extra 產物走既有 **Artifacts roll-up 平面**
   （v0.0.7 T2 `artifacts` 欄）如實呈現——「被觀察到、未被宣告」是
   觀測陳述，不是偏差陳述。
4. **earn 條件登記**：若日後契約形態出現**閉世界條款**（declared
   artifacts := exactly {...}，需新契約欄＋載體），屆時 extra 命中該條款
   ＝該條款的 `Modified`（宣稱「僅此」被正面違犯），型錄不必擴充。

### 1.5 重疊/矛盾交叉核對表（全對）

| | Missing | Skipped | Out of Order | Modified | Unverified |
|---|---|---|---|---|---|
| **Missing** | — | 同為 ¬OBS；**由 FLOW 析取互斥**（修 BASE 隱患：M2 完結支與「後序已被觀察」支原可同發——G3 加 ¬FLOW） | ¬OBS vs 雙端 OBS——互斥 | ¬OBS vs OBS——互斥 | (¬OBS)∧OBS——互斥（同列）；異列正交 |
| **Skipped** | 見上 | — | 同上 | 同上 | 同上 |
| **Out of Order** | OBS 前提互斥 | OBS 前提互斥 | — | 位置軸 vs 內容軸；同列不同問（order 列 vs step 列），**無重號** | 位置軸 vs 驗證軸，異列正交 |
| **Modified** | OBS 互斥 | OBS 互斥 | 列型別分離 | — | CC 需正向衝突證據，Unverified 需「無合格結果」；驗證跑了且 FAIL＝驗證平面態（§2 態 4），**兩型錄皆不發**——以 §2 規則消解表面重疊 |
| **Extra** | 不在偏差域——與全部型錄零交集（[G7] 恆不發列） | | | | |

**唯一性證明**：DECIDE 每列取首條成立守衛、守衛按 1.2 排序且 1.5 全對
無同列雙真值；「或無列」是完備之餘集。∎（PROPOSAL——型錄五名、四條件律、
「未觀察到≠未執行」鐵律全部原樣，僅邊界形式化，無一宣稱改名。）

---

## §2 [F-2] Unverified 四態細分＋機構映射＋放置裁決

> owner F-2 要點：細分四態＝未驗證（verification never occurred for this
> artifact）/驗證未執行（check exists in contract but runner never ran）/
> 驗證無結果（runner ran, output unparsable or exit-code absent）/驗證不
> 通過（ran, parsed, result FAIL）；各配既有機制（checks 族、exit-code
> 語法、occurrence 表——file:line）；並裁定哪些是偏差、哪些是驗證狀態。

### 2.1 四態定義 × 既有機構映射（全 FACT 行錨）

| 態 | 正式定義（謂詞形） | 既有機構映射 | 載體欄位 |
|---|---|---|---|
| **S1 未驗證**（never occurred **for this artifact**） | verify 列綁定 A 之 occurrence **不存在或不可歸屬**（跨執行綁定失敗——§3 降態面）——連「嘗試」都無從指認 | occurrence 表按 (check,command) 群無綁定列（`steps.py:1061-1072`）；artifact↔check 綁定＝command token 重疊，**本為 inferred 級**（`steps.py:783-789`、:1151-1154 註） | `verification_state: unbound` |
| **S2 驗證未執行**（contract has check, runner never ran） | 契約宣告 V ∧ `DET(V)` ∧ `SCAN` ∧ V 之 runner 語法於掃描域**零呼叫**（無 occurrence 行） | checks 族（`check_grammars.py:159-163` 19-runner 表 × `steps.py:364 CHECK_PATTERNS` 分類器）；「命令未出現⇒列不存在」＝record-absence 本體 | `verification_state: not_executed` |
| **S3 驗證無結果**（ran; unparsable or no exit code） | ∃ 呼叫 occurrence ∧（(i) call 無答覆 result==None→verdict None；(ii) twin 無 exit_code/status/ok 任何載體→`_occurrence_carriers`==[]；(iii) exit==0/status ok 但**無已註冊 check-grammar 摘要命中**） | (i)(ii) `steps.py:578-611`——碼內明文「缺資料 != pass AND != fail」；(iii) tier-3 律 `steps.py:613-651`：completed≠passed，`not_observed`＋basis「命令正常結束，結果未觀察到」（`NOT_OBSERVED_BASIS` :649）；三層律源法 `:340-355`（R14'） | `verification_state: no_result` |
| **S4 驗證不通過**（ran, parsed, result FAIL） | ∃ occurrence verdict==failed（tier1 結構化 exit_code≠0 `:634-635`；tier2 status error/ok False `:644-645`） | Verification record `status:failed`（語彙表 `steps.py:1008-1018`：passed/failed 需可追溯實據）——**今日已存在的欄位值**，零新造 | `verification_state: failed` |

### 2.2 放置裁決（本刀裁＋理由；PROPOSAL 待 owner 追認）

**型錄不動（五名照舊），平面分離**：

- **住 deviations[] 的**：僅 **S2、S3**。kind=`Unverified`，新增 optional
  欄 `sub_state: not_executed | no_result`（additive，缺席＝未細分前語義）。
  兩者同構：有宣稱（契約 verify 列）＋有偵測器＋掃描全跑，而**合格的
  驗證結果不存在**——「驗證未被觀察到達」正是 Unverified 的原命題。
- **住驗證狀態平面的**：**S1、S4**——非偏差：
  - **S4 不是偏差**：契約要求「對產物跑驗證」，驗證**跑了並給出 FAIL 答
    覆**＝步驟被忠實執行；fail 是**產品事實**（Verified 平面，現有
    status:failed 欄零變動呈現）。deviations[] 永不宣稱「你的程式壞了」，
    只宣稱「契約的驗證沒有答案」。**聯動律（編碼既有鐵律）**：若 run 在
    S4 在場時宣稱完成（done/ledger complete），衝突發於 §11 摺疊律/claim
    雙軌面（done 需 completion evidence）或 §1 `Modified` 之 CC 軸——由
    完結法處置，不重複發 Unverified 列（防同事實雙列＝F-1 唯一性的鏡像）。
  - **S1 不是偏差**：綁定失敗時「驗證有沒有對**這個**產物發生過」是**未
    知**，不是觀察到的偏離——發列即違反不猜測鐵律（ADR-0002）與「查無
    ≠未做」（M4 精神）。渲染 `verification_state: unbound` ＋措辭「未觀
    察到關聯」，永不進 deviations[]。
- **為什麼不把 Unverified 整個移出型錄**：S2/S3 有正向載體結構（宣稱列
  ∧呼叫或缺呼之**掃描完結**實據），符合「偏離必須有載體」；整個移出會
  使「宣告了驗收標準卻從未收口」無處呈現＝研究書 §3.2 verification-
  missing 客戶丟失。owner 要「區分」，區分由 sub_state＋平面放置完成，
  不必碎型錄。

### 2.3 BASE 句之修訂（取代 §C.1 Unverified 行）

BASE 成立條件「契約宣告驗收標準 ∧ runner 覆蓋 ∧ 完結掃描內無該 check 的
有答覆 occurrence」收 **S3(i) 但漏 S3(iii)（跑了、有答覆、答覆不可判讀）
與 S2/S1 之分**。正身＝§2.2 規則：`Unverified ⇔ (S2 ∨ S3)`，各帶
sub_state；S1/S4 走驗證狀態平面。TC-2/TC-5a..e 腿的斷言同步改寫（§10）。

---

## §3 [F-3] Declared / Detected / Verified 資料粒度＋多執行配對

> owner F-3 要點：dataset 級宣告不得充當 run/occurrence 級證據；同一
> skill 多次執行——偵測 per-occurrence、追蹤 per-execution-window（如何
> 關聯？用 E-1 rev3 ⊑ 序＋skill identity＋context 之association keys）、
> 驗證綁到**哪次**執行的產物（配對律；不可歸屬＝S1 降態，永不猜）；
> 產出粒度表（平面×命題×載體）＋多執行走查例。

### 3.1 粒度表（PROPOSAL 定案文）

| 平面 | 所答命題 | 載體（全既有） | 粒度 | 不得用於 |
|---|---|---|---|---|
| **Dataset-declared** | 「此資料集**知道** skill X 的契約存在嗎？」 | `declared.toml [skill]` 段×`config://declared` 證據條目（§C.3） | dataset | **任何** run 級/occurrence 級命題（§11「declared 型證據不構成 step」律 :215-216 之 skill 面鏡像，正面成文：**宣告存在≠本 run 發生**） |
| **Run-load（Detected）** | 「本 run 載入了 X 嗎？第幾次？哪個版本（sha）？」 | skill_view tool_call/tool_result 事件對×raw sha（§C.3）——**每一次載入＝一列 occurrence 記錄**（重複＝第 N 次觀察律） | load-occurrence（run 內可多筆） | Verified 命題（載入≠執行≠驗證） |
| **Execution-window（Tracked）** | 「宣告步驟 S 在第 k 次執行視窗 W_k 內被觀察到了嗎？」 | grammar-row 命中 × 視窗歸屬（`steps.py:873-881`＋⊑ 全序 rev3 §1.2） | occurrence-in-window | 身分辨論（三態永不互推律照舊） |
| **Verification-bound（Verified）** | 「check C 的結果是**哪個執行視窗**的產物的驗證？」 | occurrence 行×`links.artifacts` token 綁定（:783/:1151）＋視窗包含判準 | binding（per-window） | 跨 run 聚合（本平面無全稱量詞——rev3 §4.2 律） |

三平面對 Q-P7 三態的投射：Detected 由 **Run-load** 行證、Tracked 由
**Execution-window** 證、Verified 由 **Verification-bound** 證——「三態
各住各欄」（BASE §C.4）自此加註「欄內再分粒度行」，互推禁令原樣。

### 3.2 同一 skill 多次執行：配對律（PROPOSAL）

**偵測 per-occurrence**：每次 `skill_view{name:X}` 事件對各發一列
Detected 記錄（含各自 sha——版本漂移是觀測事實，§C.3 律照用）。
**追蹤 per-execution-window**：第 k 次執行視窗
`W_k = [seq(L_k), seq(L_{k+1}))`（L_k＝第 k 個載入 call 之 seq；末窗
右開至 run 尾），worker stream 內、嚴格大於錨（L-T1 整數序；同流內
UNIQUE(run_id,seq) 使「最近前置載入」唯一確定——無並列、無擲骰）。
**關聯鍵**＝(skill_id, worker stream, ⊑-區間)——三者全是既有物
（marker/事件欄位＋rev3 §1.2 全序＋`steps.py:716-722` 流不跨界律）。

**驗證綁定**：occurrence O 綁至產物 A ⇔ `O.seq ∈ W_k ∧ token(O.command)∩
path(A)≠∅`，A∈W_k——綁定強度沿用 inferred（不升 confirmed：無顯式交叉
引用，rev3 §2.3 earn 條件照舊）。**步面存亡命題**（Missing/Skipped 判定）
按**各窗析取**（任一窗 OBS 即 OBS——步驟執行是存在式），**驗證/產物命題**
按**逐窗合取**（每窗各自收口）——一句話：**步驟看存在、收口看每窗**。

**降態律**：事件早於本流任何載入（collector 中途掛載）或 token 綁定全
空→該驗證觀察**不可歸屬**＝§2 態 **S1（unbound）**——渲染驗證事實、
關聯欄留空、偏差零發；**永不猜最近窗**（ADR-0002；「查關聯無」≠「未驗
證此產物」，措辭鐵律同款）。
**跨 run 的同一 skill 多執行**：逐 run 獨立求值，無跨 run 聚合欄（§4.2
律）；declared 通道只補「契約存在」的 dataset 級格，**不**產 run 級列。

### 3.3 多執行走查例（fake 事件表→逐命題判定）

```
seq  kind/payload（皆 tool_* 於 worker=root 單流）
 0   run_started
 1   tool_call  skill_view{name:"X"}          ← 載入 L1（sha s1）
 3   tool_call  pytest tests/test_x.py
 4   tool_result {exit_code:0,"5 passed"}      ← occurrence P1 [passed]
 5   tool_call  skill_view{name:"X"}          ← 載入 L2（sha s2≠s1，重載）
 7   tool_call  write_file /out/report.md      ← artifact A2（宣告寫入）
 9   tool_call  pytest tests/test_y.py
10   tool_result {exit_code:1,"2 failed"}      ← occurrence P2 [failed]
12   run_status done
契約宣告：X.steps=[Step1「實作並 pytest test_x」, Step2「產出 report.md
並 pytest 驗證」]；X.artifacts=[report.md]；X.verifies=[V1↔Step1, V2↔Step2]
W1=[1,5)、W2=[5,∞)
```

| 命題 | 判定 | 依據 |
|---|---|---|
| Detected | 2 列（L1 s1、L2 s2；版本漂移如實標） | §3.2 偵測 per-occurrence |
| Step1 ∈ W1 | OBS（seq3 命中） | 窗口歸屬 |
| Step2 ∈ W2 | OBS（seq7 ART 命中宣告產物） | 同上 |
| Step 存亡（run 級） | 全 OBS→Missing/Skipped 零列 | 析取律 |
| V1↔A? | P1 passed，窗 W1，綁定至 W1 產物面 | binding |
| V2↔report.md | **S4 failed**（綁定成功、結果 FAIL）→驗證平面 status:failed；**deviations[] 零列** | §2.2；done∧failed 之衝突走 §11/CC 面另論 |
| 若 seq9 命令為 `pytest --version`（零 token 交集）且別無他列 | V2 綁定失敗→**S1 unbound**→狀態欄呈現、偏差零發 | §3.2 降態律 |
| 若另有 write_file /extra.md 未被宣告 | extra→Artifacts roll-up 平面如實列、deviations[] 零列 | §1.4 |
| sha 漂移 s2≠s1 | declared_steps 以 **L2 全文重解析**為準＋「契約版≠註冊版」註記 | §C.3 版本漂移律 |

---

## §4 [F-4] Q-P6 零註冊可觀察：驗收條件形式化（期末閘設計）

> owner F-4 要點：自建 skill（使用者寫 SKILL.md，零 profile 註冊、零代碼
> 改動）必須 (a) 經 generic skill_view 指紋被偵測——核驗現行路徑是否需要
> 註冊（需要＝核心分支違約→設計 generic 機制修正案）；(b) steps 能由
> SKILL.md 結構 generic 解析（最小可用解析器範圍，引環境內真檔形）；
> (c) 全程零 superpowers-specific 邏輯——測案＝新 fake 自建 skill 走真
> 管線，偏差/觀察出現，git-diff 證零 profile 新增。此即期末閘。

### 4.1 (a) 宣稱核驗：現行路徑**確屬註冊相依**（FACT→修正案）

- **FACT（P-R3）**：`argus/backend/query.py:549-551`——`_steps_projection`
  先讀 interpretation、`methodology is None → return (None, None)`；
  :556/:565-567 指針掃描僅套**已註冊指紋正則**；`collector/skeleton.py:
  60-71` 同律。**結論：不註冊＝現行碼不偵測 skill_view**——宣稱「generic
  skill_view 指紋已可偵測」**不成立**，屬 core-branch 違約點（若照 BASE
  §B.2「marker regex 本體就是 skill 名模式」直接沿用，零註冊腿必掛）。
- **但事件本身早已全域可用（FACT）**：`tool_call` canonical 閉集欄
  `{name, args_excerpt}`（`argus/events.py:82`）由 normalizer 原樣產出，
  **與 profile 無關**——承載已在，缺的只是讀徑。
- **修正案（PROPOSAL，P1-刀1 範圍）**：新增 **profile-agnostic skill-load
  掃描面**——判據＝`payload.name == "skill_view"`（閉集欄等值比較，**零
  正則、零指紋、零 profile 查詢**），於 RunDetail 組裝處平行既有
  methodology 閘發 `skill_contracts[]`（欄位語義照 BASE §C.4：
  detected_via=event）。法源對齊：此即 B.2「指紋→載入偵測」語義重標的
  機械形態，但住**通用載體**不住註冊表——「已登記語法×事件字節」換成
  「協議閉集×事件欄」，反推論紅線不動（name 等值是決定性比對，非推論）。
  sha-pin 仍走 raw:// 一跳（§C.3）；`args.name` 若帶 `ns:slug` 形，
  冒號切分**僅作欄位整形**（skill_of 律 `steps.py:90-94` 鏡像），永不
  用作註冊表查鍵之外的身份宣稱。

### 4.2 (b) 最小可用 skill-contract 解析器範圍（PROPOSAL）

輸入＝載入 tool_result 之 **raw 全文**（Q-P3 事件流直達，零檔案系統讀）。
文法階（由寬到窄，只宣告結構不宣告內容品質）：

1. **frontmatter `name:`** → skill_id（決定性，YAML 頭閉形）。
2. **宣告步驟** ＝任一 H2 小節下的**有序清單**（行首 `^\d+[.)] `），
   序號即宣告序——**小節標題詞表不入判據**（實形引證，本環境真檔：
   `workspace-cleanup/SKILL.md`「## Procedure」1..6＝英文形；
   `leetcode-coaching/SKILL.md`「## 教學循環（這是他的固定模式，逐題照走）」
   1..6＝**非英文標題形**——只認「## Procedure」的解析器會漏第二隻。
   兩檔皆**零 Argus 註冊**（P-R6）＝零註冊腿之實倉原型）。
3. **驗證提及** ＝步驟項文字含驗證載體 token（`verify|驗證|check|expect|
   pytest|npm test|grep|ls` 族，字面 regex 入列——C5 律同款，無具名常量）
   → 產生該步驟的 verify 列候選（標 `declared_shape: prose-mention`，
   粒度只到 token 級，**不推論通過條件**——執行/test 通過之別照 §2 S3/S4
   律）。
4. 無序清單可解析→無步驟宣稱→§C.2 M3 降態（「無偵測器」註記，非偏差）。
5. **明拒項**：本體敘事、條件句、代碼塊內註解——不抽（不抽不猜律）。

### 4.3 (c) 期末閘測案設計（接受測試＝phase-end gate）

```
FIXTURE   ：新建 fake 自建 skill（僅 SKILL.md 一檔：frontmatter name +
            「## Steps」兩條編號步驟 + 步驟2 含「pytest 驗證」token）。
            零 profile、零 adapters/、零 check_grammars 行、零宣告檔。
PIPELINE  ：以真 normalizer→ingest→storage→RunDetail 管線餵合成事件流
            （skill_view 對＋步驟語法事件，fake-runtime 門，同對稱套件法）。
ASSERT-1  ：skill_contracts[] 出現且 detected_via=event、declared_via=absent
            （純 generic 腿）。
ASSERT-2  ：steps 自 SKILL.md 結構出現（2 列）；步驟1 有觀察、步驟2 產物
            被驗證器判 sub_state∈{not_executed,no_result}→Unverified 列發。
ASSERT-3  ：methodology 欄保持 unrecognized——三態不坍潰腿（TC-4 姊妹）。
ASSERT-4  ：deviations[]/觀察全鏈路可見；重放 shuffled-input 逐位元組同
            （TC-7 同款）。
GATE-DIFF ：git diff --name-only 對照基線 = 該腿 commit 內
            `argus/profiles/**` 與 `argus/adapters/**` **零檔案變動**
            （機械斷言，非散文宣稱）——「零 superpowers-specific 邏輯
            在路徑上」的可證形式。
```

判定：**現狀 SUFFICIENT-WITH-EXTENSION(1)**——事件承載現成（FACT 4.1），
缺 4.1 修正案一個讀徑；(b)(c) 無需新平面、新 event kind、新註冊面。

---

## §5 [F-5] X7 影響分析（僅分析，不裁——owner decides）

> owner F-5 要點：兩候補各寫**完整規格**（以 rev3 正式語法表達），四域
> 例子全走，產出行為差表＋複雜度/相容數字（各自對解析面加什麼、哪條
> 既有腿能分辨兩者），推薦「無」或逕標 owner decides；截止日 P1-刀3。

### 5.1 候補 A＝超集投影（rev2 §3.3 建議形，全文）

- **語法面**：`<full-rule>` 閉集**零變動**（C1 原樣：rule/before/after/
  associate[/between]/cite）。
- **引擎律**：規則求值對**每個**命中 B（每 tier 的 A* 依 L-T3）各發一列
  SequenceObservation——行集全量、可追溯。
- **legacy 面**：tdd 欄＝全量行集在投影函式 `π_groupmax = per
  (check,command)群 取 max-seq 端點列` 下的像——`steps.py:1108-1160` 組
  裝碼→投影純函式（同 commit X1 雙面釘：golden cycle=none 面＋pytest 四
  事件表面）。
- 新增件：+1 純函式；0 語法鍵；0 lint 約束；0 per-profile 選擇。

### 5.2 候補 B＝`b_scope` 鍵，全文

- **語法面**：`<full-rule>` 增 optional 鍵
  `"b_scope": { "group_by": [ <field-path> {,} ], "pick": "latest_answered" }`
  （群定義**以資料欄路徑表達**——`check`/`command` 全是既有 occurrence
  欄（`steps.py:1062`），把「(check,command) 群」搬進宣告槽位正是 rev3 §7
  「核心讀它即方法論分支」的解毒劑）；C1 閉集隨之 +1 鍵；新增約束 **C11**
  （b_scope 值域 closed：pick ∈ {latest_answered}；group_by 全為
  occurrence-plane 欄路徑，C4 閘同款；缺鍵≡none≡超集）。
- **引擎律**：B 候選池在配對前依 group_by 群取「最後有答覆者」過濾，
  其餘行為同 A——中間 green 列**從不存在**（不可追溯，非「被藏」）。
- 新增件：+1 槽鍵、+1 lint 約束、per-profile 要選值（superpowers 表＋
  fake profile 表各一）、X1 釘需加「b_scope 缺鍵≡超集退化」腿。

### 5.3 四域走查（rev3 grammar_examples 正身列 × 兩制）

| 域 | 語料形 | A 行為 | B 行為 | 差 |
|---|---|---|---|---|
| D1 fix-chain（含 flaky 腿：`fail→修→綠1→又壞→修→綠2` 同群） | occurrence 端點 require-artifact | 2 列（r1→g1、r2→g2 全上屏；「修好又壞」軌跡可見） | 1 列（僅 g2；g1 列不曾存在） | **唯一有差域** |
| D2 publish-then-verify | tool_call∧occurrence＋forbid-manifest | 1 列（每 publish-verify 對單 green） | 同 1 列 | 無 |
| D3 write-doc-then-linkcheck | 非對稱鍵 require∧forbid | 1 列 | 同 | 無 |
| D4 post-merge-verify | require/forbid 窗 | 1 列 | 同 | 無 |

### 5.4 行為差表＋數字

- **可分辨性（FACT 實跑面）**：既有 44 腿 golden canonical 87 事件**零
  artifact、無 double-green 群**（P-K＋本刀 P-R1 複核）；rev3 自檢 12 例
  （N9/M9 測 tie 群、不測同群雙綠）——**現存任何腿不能分辨 A/B**；分辨
  需新語料腿（§10 TC-12）。
- **複雜度數字**：A＝解析面 Δ0、引擎 Δ1 純函式、相容Δ0（tdd 欄同解）；
  B＝解析面 Δ1 鍵＋Δ1 約束、宣告面 Δ2 profile 值、X1 釘 Δ1 退化腿；
  兩制對 legacy tdd 欄**同解**（投影像==過濾像）。
- **錯誤代償不對稱**（沿 rev3 §7）：選錯 A＝UI 噪音（多行，事實俱在，
  事後可撿）；選錯 B＝**證據消失**（列不曾存在，不可事後的）。
- **本刀立場**：**不推薦**——兩制正當性對等（A 貼「零宣告面擴充」保守
  律、B 貼「宣告決定行為」資料驅動態），取捨＝可追溯性 vs 輸出抑制的
  產品哲學，**owner decides**。截止日：**P1-刀3 開工前**（本檔 §11-1
  掛日）。

---

## §6 [F-6] famA/famC 腿 per-leg DIFF 表（實跑產物，非提問）

**方法**：design-time 唯讀探針——於 tip `74e3c52` 實跑 golden harness
（`python3 docs/evidence/v010-m2/golden_wire.py --root .`），44 腿全 dump，
manifest 存 `docs/evidence/v011-migration/rev2/leg_manifest.json`，載體
掃描存 `carriers.txt`（P-R1/R2）。repo 零變動。

**載體歸屬修正（BASE 句的實跑覆核）**：BASE §E.2「famA/famC 系含載體」
**不完整**——含 skill_view tool_call 之 run＝
**{golden-trap(fakeflow:plan), famA(×3), famB(×1), famC(×4), famE(×2)}**；
famD 零載體。P4 的「14 檔」系跨 evidence 目錄計檔（同 corpus 多副本）；
本盤按 canonical 事件語義重掃＝7 檔（去重後 5 runs）。**RE-PIN 候選集
據此更正擴大**。

### 6.1 逐腿表（RunDetail 腿＝skill_contracts 顯形面；events/interp 腿不沾）

| leg id | 現 digest（sha256 前 12） | 載體事件（seq→skill） | presence of skill_contracts 會變什麼 | byte-diff |
|---|---|---|---|---|
| `run-v0081-famA` | `d8e3bcf78d19` | 1→writing-plans；2→sdd；3→tdd | 頂層增 `skill_contracts[]`（3 載入列＋各自 raw sha＋steps 行形）；`steps/verification_hints/sdd_evidence/rework` 原鍵**零漂移**（additive） | 不可產（引擎未建，屬刀1）——結構＝純插入鍵 |
| `run-v0081-famC` | `26bacce10c97` | 1→writing-plans；2→vbc；8→writing-skills；12→writing-skills（同 skill 雙載＝§3 走查例之真倉證） | 同上（4 載入列；writing-skills 兩列 ordinal 1/2） | 同上 |
| `run-v0081-famB` | `f52f480a6117` | 1→executing-plans | 同上（1 列）——**BASE 未列之新增候選腿** | 同上 |
| `run-v0081-famE` | `fec887a5f492` | 1→using-superpowers；2→sdd | 同上（2 列） | 同上 |
| `run-golden-trap` | `806559adbba6` | 1→fakeflow:plan | 同上（1 列；fakeflow **非** frozen roster 之 skill 面——generic 載體腿 4.1 恰好在此有真 corpus 證） | 同上 |
| `run-v0081-famD` | `7dbbe58f6439` | （無） | **鍵整個不出現（鐵律 2）⇒位元組可證零動** | 0 |
| `evts-*`（20 腿）/`interp-*`（6）/`listpage-*`(6)/`runs*`(5)/`stats`/`instance` | （manifest 各值） | — | events 平面零新鍵（承載本已在 tool_call 事件內）、list/stats 不載衍生欄、interpretation 不動 | 0 |
| aggregate `GOLDEN.sha256` | `040c9591ea14…` | — | 一次重釘（刀1 驗收＝逐腿 diff 表「僅增鍵、舊鍵零漂移」逐欄斷言，BASE §E.2 形式照用） | — |

### 6.2 BEFORE 文字（各 RE-PIN 候選腿頂層鍵名冊，實跑取得）

trap/famD：`[dev_activity, methodology, recognition, run_id, stages,
started, title]`；famA：`＋rework, sdd_evidence, steps,
verification_hints`；famB：`＋sdd_evidence, steps, verification_hints,
verifications`；famC：`＋rework, sdd_evidence, steps, verification_hints,
verifications`；famE：`＋sdd_evidence, steps,
verification_hints`。新鍵 `skill_contracts` 依 wire 欄序入列——**僅增、
舊鍵零動**之逐欄斷言即刀 1 驗收件。
**狀態**：RE-PIN 維持 **PENDING owner 逐腿審**；本表即交付物（§11-2）。

---

## §7 [F-7] owner 裁決記錄（逐字）：kanban＝靜默註冊；欠帳帳務誠實化

**owner 12/08 逐字（F-7）**：「kanban＝靜默註冊」——hermes-kanban profile
**保持註冊（registered-not-surfaced）為常態**，除非（until）contract-
vocabulary 重分類方案正式落地，不再另作處置。

本刀據此**修訂 BASE §B.3/§0.3**（取代其判定）：

1. **下架撤案**：§B.3 第 2 點 `unregister('hermes-kanban')` 路徑**不執行
   不排程**；profile 原樣留在 registry 第六切片（FACT 複核 P2：
   `contracts/semantic-pipeline.md:800` registered-not-surfaced 雙證照舊
   成立）。§E.1 步序 4（「kanban 下架併第一把代碼刀」）**刪除**。
2. **除帳宣告改為留帳**：BASE §0.3/§B.3宣稱「S1-K1 identity-feed 欠帳
   自動除帳、K2 橋刀整個不必存在」——在 F-7 下**過度**，誠實形態＝
   - K2 橋刀：**取消實作**（不再排刀）；
   - §21.3 S1-K1 identity-feed 欠帳：**維持 open 登記、標記
     `unfunded—superseded by pivot`**——「靜默註冊」語義下債未被清償也
     未被追償，只是**永久擱置**；帳務上以「recorded as superseded, not
     discharged」同款紀律改寫該欠帳條目狀態字（先例
     `semantic-pipeline.md:741-743`）；
   - 「視窗＝現在」論證**改述**：cheapest-migration-window 依然為真
     （零消費者），但其紅利是「**不動**的成本為零」，不是「除帳」——
     BASE 把「不動≈除帳」混淆了，本刀拆分如實。
3. **contract-vocab 條件句**：若日後 Q-P8 重分類以**新 kind 契約註冊面**
   （六段照用、meta.labels=contract-vocabulary、gating 強制
   grammar_scoped）正式落地，屆時 §22 過帳句補「S1-K1 經重分類除帳」
   半句——**除帳從「自動」降為「有條件的未來事件」**。
4. §A.2/§D.1 中「除帳」措辭一律替換為本節形態（staged docs 用語由結算
   刀照本節套用）。

## §8 [F-8] owner 裁決記錄（逐字）：定位句換裝＝期末統一

**owner 12/08 逐字（F-8）**：「v0.0.11 期末統一」——docs 一句版得先行掛
（BASE §G-5 已許之），ROADMAP 定位行（`docs/ROADMAP.md:10`）於**期末**
連同驗收證據一併換裝。

- §A.1 一句版狀態改標：**STAGED（先行掛 docs，非過帳刀即換）**。
- §D.1 過帳刀說明修訂：v0.0.11 節重寫照常早期進行（範圍/刀群敘述），
  但**定位行本身不動**至 P1-刀4 期末閘通過——先射箭後立靶之辯由裁決
  終結：立靶（閘測案）先行、換箭（換行）後行。
- §G-5 自未決清單移除（裁決完成）。

---

## §9 契約/schema 更新摘要（併入 §C 之增補，PROPOSAL）

- **C.1 v2**（deviation 列）：`kind` 值域不變（五名）；新增 optional
  `sub_state`（Unverified 僅有：`not_executed|no_result`）；
  `contract_ref_row` 加型別註（step|artifact|verify|sequence-rule——§1
  判定列座標）；發火規則正身＝§1.2 DECIDE（取代 BASE §C.1 表之成立條件
  欄）。
- **C.4 v2**（三態欄）：`skill_contracts[]` 每載入一列（ordinal），
  `detected_via=event` 由 §4.1 generic 判據填；`verification_state ∈
  {unbound, not_executed, no_result, failed, passed}` 為驗證平面新
  optional 欄——**住在 verification 面不住 deviations 面**（§2.2），
  collapse-law 三例釘原樣並加第四例（S4≠偏差）。
- **新增 C.6**：generic skill-contract 解析器範圍＝§4.2 五階（契約文字
  屬 §22 append 之一節）。

## §10 測試矩陣增補（對 BASE §F 的 additive 腿）

| # | 腿 | 構造 | 斷言 |
|---|---|---|---|
| TC-9 | 多執行配對（F-3） | 單 run 同 skill 兩載（§3.3 形，真倉 famC 語料變體） | Detected 2 列 ordinal；步驟存亡按析取、驗證收口按逐窗；綁定失敗腿→S1 unbound、deviations 零列 |
| TC-10 | 零註冊期末閘（F-4） | §4.3 fixture+管線+GATE-DIFF 機械斷言 | 全部 ASSERT-1..4＋`git diff --name-only` 對 profiles/adapters 為空 |
| TC-11 | 不坍潰再驗（F-3 粒度面） | declared-only run（有 [skill] 段、零載入事件）＋source-code 掃描釘 | dataset declared 不得單獨產生任何 step/deviation；derive 碼掃描＝三態欄互讀為零（加第四態 verification_state 入掃描域） |
| TC-12 | X7 分辨腿（F-5） | 同群 double-green 語料（`fail→修→綠1→壞→修→綠2`） | 按 X7 裁決選釘：A 制斷言 2 列∧π 投影單列；B 制斷言 1 列∧`b_scope 缺鍵≡A` 退化腿——**X7 未裁前此腿以參數形入冊，兩臂皆綠其一同義** |
| TC-5n+ | 負控制加格 | (n1) extra 產物腿：未宣告 artifact 出現→deviations 零列＋roll-up 有列；(n2) S4 腿：check 跑了 FAIL＋run 未宣稱 done→deviations 零列、verification status:failed；(n3) S4+done 宣稱腿→衝突發於 §11/CC 面**至多一列**（禁 Unverified 重複發） | 「條件不成立→無列」同軸 |
| TC-13 | Missing×Skipped 互斥釘（F-1） | DONE∧FLOW∧¬OBS 語料 | 恰發 Skipped、禁 Missing（§1.5 修 BASE 重疊之機械證） |

原 TC-1..8 不變；TC-2 斷言改讀 §2.3 形。

## §11 未決問題（縮減後——僅剩 owner 未裁者）

1. **X7**：owner decides（截止 P1-刀3 開工前；分析產物＝本檔 §5）。
2. **RE-PIN 批准**：owner 逐腿審（產物＝本檔 §6 表；候選集已由 famA/famC
   兩腿修正為五腿——**更大**，非縮小，審批時注意）。
3. **`[skill]` declared 段粒度**（BASE §G-4 原樣：dataset 直列 vs run 級
   細分，細分無載體證據）。

BASE §G-3（kanban 下架 vs 靜默）＝F-7 已裁（靜默）；BASE §G-5（換裝時
點）＝F-8 已裁（期末）。F-1 Extra 放置、F-2 平面放置、F-4 修正案均為本
刀 PROPOSAL 判定，隨本檔呈裁。

---

## 附：本刀 diff 名冊（全 docs）

| 檔 | 動作 |
|---|---|
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration-rev2.md` | 新增（本檔） |
| `docs/evidence/v011-migration/rev2/probes.txt` | 新增（P-R1..P-R6 實跑轉錄） |
| `docs/evidence/v011-migration/rev2/leg_manifest.json` | 新增（44 腿 digest 實跑表） |
| `docs/evidence/v011-migration/rev2/carriers.txt` | 新增（載體逐事件掃描） |
| `docs/evidence/v011-migration/rev2/exec.html` | 新增（執行摘要 HTML 源） |
| `docs/evidence/v011-migration/rev2/argus-pivot-migration-rev2-exec.pdf` | 新增（執行摘要 PDF） |
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration.md`（BASE） | **零觸碰**（取代宣告住本檔，house 慣例） |
| `docs/ROADMAP.md`、`contracts/*`、`argus/**`、`web/**`、`collector/**`、`tests/**`、`docs/evidence/v011-positioning/*` | **零觸碰** |

— 本刀：DESIGN ONLY；探針全唯讀 throwaway（golden harness 跑 /tmp、
skill 檔只讀）；registers 由 controller 於 owner 審畢後結算。
