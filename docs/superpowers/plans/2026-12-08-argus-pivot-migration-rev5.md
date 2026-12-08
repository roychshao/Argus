# Argus v0.0.11 — PIVOT 遷移設計刀 REV5（DESIGN ONLY，2026-12-08，最終設計輪）

Status：**遷移設計修訂刀 #5（最後一輪）**。owner 12/08 REV5 簡令（167 行，
§1..§5 四項範圍＝F-A、Model B window closure、F-E、F-B，外加一致性總檢）
命以 REV4（tip `97fd5f7` 現行 tip）為基礎，**範圍僅限此四項**，並令
「回查既有契約是否真的定義 coverage mapping——若沒有，明確標示設計缺口，
**不得自行補造語意**」（簡令 §1 逐字）。本刀照令逐字回查（引用見各節 FACT
錨與 `docs/evidence/v011-migration/rev5/probes.txt` P-S13..P-S18；分類器
BEFORE/AFTER 判定以**可重跑探針** `rev5/classifier_probe.py` 實跑佐證，
輸出全文轉錄於 §3.4）。依 house pattern 以新檔就地取代，對 **REV4 檔加
取代指針一行**（pointer-only；BASE/REV2/REV3 三檔本刀零觸，其既有指針鏈
原樣）。**取代清單**見 §0.1。標記紀律：**FACT**＝本盤 file:line 或實跑
探針；**PROPOSAL**＝建議待 owner 裁；**UNVERIFIED**＝本沙箱不可達。
**PROPOSAL 一律不以任何「已驗證」口吻陳述**（簡令 §5.3）。零代碼、零
contract/OpenAPI/web/collector/register 套用（git diff 全 docs）。輸入：
①REV4 全文；②BASE §C.2-M2（`plans/2026-12-08-argus-pivot-migration.md:262`）
＋放置研究（經 REV2 §1.3/§1.4 鏈，零觸）；③REV3/REV2（指針地位）；
④`contracts/semantic-pipeline.md` §15/§11 全文；⑤現碼回查
（steps.py、evidence_grammar.py、runtimes/hermes.py、profiles/superpowers.py、
backend/storage.py）。

基線（本刀新規實跑 @ tip `97fd5f7`，P-S13，`rev5/baselines.txt`）：golden
**44/44**，aggregate `040c9591ea14…`（與 BASE/REV2/REV3/REV4 同值＝零漂移
實證）、對稱套件 **14 passed**、全盤 **1235 passed + 1 skipped**（同值，
**無 delta**）。

## 0. 結論先行

### 0.1 取代清單（supersession map：REV4 → REV5）

| REV4 處 | REV5 處置 | 本檔 |
|---|---|---|
| §1.2 `COMPLETE_COVER(S)` 定義式（run 級全域支＋「§15 歸屬(r) ∋ S 之契約座標」支） | **作廢重寫**：拆成 `OBSERVATION_ATTRIBUTION` × `COMPLETION_COVER(S, W)` 兩個證明函式；**FACT：既有契約未定義 ledger 範圍完成→斷言列 的 coverage mapping（§15 歸屬只有 line→task_n 桶與 event→run 兩邊，見 §1.2）→ ledger 涵蓋支標 **DESIGN GAP / not_derivable**，本刀不補造 | §1 |
| §1.3 判定表 b 行「Missing @ledger-出處」 | **改判**：design-gap-pending——mapping 未定義前該臂**不發 Missing**（如實降 `not_observed`）；b′ 行升格為歸屬座標正身（條件 4） | §1.4 |
| §1.4 TC-14a..e 族 | **重制**為五條真不同測試（14b/14e 現文同形異果——依「歸屬×涵蓋」座標軸逐列標明差別） | §1.5 |
| §2（Model B 主體、併發列律、空窗抑制律、Out-of-Order 同窗律、sources[] schema） | **全數保留**（簡令 §2 逐字：保留 REV4 Model B，不重開 Model A 比較）；唯完結判定**加窗座標** `COMPLETE_COVER(S, W)` 三形態成文＋六行決策表 | §2 |
| §1.2「一致性宣告」句「done 只是涵蓋的一種**全域**形態」 | **措辭作廢**：done 是「run **最後一個有效窗**」的完結形態（「全域」二字即本刀 §5 總檢找出的 REV4 內部矛盾源——與自家 §2.3 Missing 軸、§2.4 D 行相犯） | §2.1、§5 |
| §3.2 R1..R3 規則（子串匹配、OUT 先發制人） | **重寫為 R0..R5 詞界匹配**：Latin 詞元全等、CJK 連 substring（不對稱性如實聲明）；IN∧OUT 同時命中→(ii)（先發制人撤除）；Q 擴大至標題全文 | §3 |
| §3.3 表 `Workflow Configuration`→class (iii) 行 | **改判 (ii)**（探針實跑：REV4 規則下誤判 iii，REV5 修正——`classifier_probe.py` C6 腿＋BEFORE 模擬腿） | §3.3 |
| §4.1/§4.2 S0..S4 定義與優先鏈 | **零變動**（簡令 §4 逐字保留 (V,A) 坐標與證據定義）；§4.2 S0∧S4 條「如實並呈」由措辭升格為**三平面成文**（classification／occurrence results／aggregate status），TC-15d＋mutants 重制 | §4 |
| §6 TC-15d 行 | 期望欄改三平面形（分類 S0＋聚合 mixed＋failed occurrence 可見） | §4.4 |
| §7 契約 delta 摘要 | additive：`COMPLETE_COVER(S,W)` 取代 `COMPLETE_COVER(S)` 命名；其餘照舊 | §6 |

BASE 全部 §A/§B/§C.3-§F、REV3 §4.1 視窗定義、REV3 §3（F-C per-load 綁定）、
REV4 §2 全部結構律、coalescing／inert-window／per-load SHA／sources[]／
Model B——**本刀有效前提，零觸**（簡令 §5.8 保留令）。

### 0.2 逐項判定速覽

| 項 | 判定 | 一句話 |
|---|---|---|
| §1 F-A | **兩種證明力確認不同源；REV4 涵蓋支無契約地基** | `OBSERVATION_ATTRIBUTION`（事件證明哪列被宣稱/觀察——現行 grammar 命中機制即可判，FACT 有載體）與 `COMPLETION_COVERAGE`（事件涵蓋哪些列可進缺席域——§15 只定義 line→task_n 與 event→run，**沒有** task_n→skill-step 映射，profiles 步驟 carrier 八類亦無 'ledger'，FACT）正式拆開；Missing 改四條件合取；ledger-涵蓋臂 **not_derivable**，待 owner 出 mapping 契約 amendment |
| §2 Model B | **完結判定窗化：`COMPLETE_COVER(S, W)` 三形態＋六行決策表** | done＋正面證據只關閉最後一個有效窗（不回頭補 Missing）；ledger 完成需 mapping＋event→window 歸屬（seq ∈ 窗区间，機械可判）且不跨窗借用；下次 skill load 只結束窗不完成窗；核心原則「window 結束不等於 window 完成；沒有證據就不判 Missing」成文 |
| §3 F-E | **子串缺陷修正，13 腿探針全綠可重跑** | 詞界/詞組匹配：`Stepsize`、`Preprocessing` 不再誤命中；`Workflow Configuration` IN∧OUT 同時→(ii) 不再被 OUT 先發制人；(iii) 只由 OUT 明確命中；class (i) ≥2 仍 `not_established` 永不串接；Q 擴大至標題全文（保守化，`教學循環（…）` 真陽性不受損——探針 T2 腿） |
| §4 F-B | **鏈仍成立；歧義由「三平面」消解，非改鏈** | 分類鏈 per-(V,A) 單值性與 occurrence 多重集是**不同物件**：S0 語意明定「∃至少一次有效 passed」；同座標有 failed → 聚合態 `mixed`，UI 不得渲染整版全綠；failed occurrence 永不抵銷（§15 4A 雙軌律同款紀律延伸） |
| §5 總檢 | **十處統一如實登記** | 最大一條：REV4 §1.2 公式之「全域」窗口無限定支與其 §2.3/§2.4 自表相犯——REV5 §2.1 統一為窗式定義單一定義點 |

---

## §1 [F-A] OBSERVATION_ATTRIBUTION 與 COMPLETION_COVERAGE：拆分與設計缺口

> REV5 簡令 §1 要點：REV4 的 `Task N: complete` 同時被用來表達「某步驟
> 確實發生」與「某範圍已完成、可判其他步驟 Missing」——兩種證明能力不得
> 共用同一歸屬結果。Missing 必須**四條件同時成立**。TC-14 重做（14b/14e
> 同形異果必拆）。回查 BASE §C.2 M2、§15 及相關程式碼；**既有契約若未定義
> coverage mapping，明確標示設計缺口，不得自行補造語意**。

### 1.1 兩個證明函式（本刀正身）

```
OBSERVATION_ATTRIBUTION(S, e)
    := 事件 e（含 landed ledger 行）依**該步驟自身註冊語法行**命中 S——
       e 是 S 的觀察載體。成立 ⇒ S 呈 `claimed`（研究書 §3.2 三態之宣稱
       態；§15 mechanical 層 `Task N: complete` 行形為既有載體形之一），
       S **退出缺席域**——永不對 S 發 Missing/Skipped。
       機械性：純 grammar-row 匹配，现行derive面即可判（FACT 錨 §1.3-A）。

COMPLETION_COVERAGE(S, W)
    := 存在**明確宣告完成範圍**的完結證據，且該範圍經**契約定義的
       coverage mapping** 涵蓋斷言列 S 於窗 W。
       只有 BASE §15 或其他既有契約明確定義的映射才能證明涵蓋；
       不得從 `Task N: complete` 自行推導「同範圍內所有其他步驟都輪到」；
       沒有 mapping ⇒ 一律**不推定涵蓋**（否定形如實降 not_observed）。
```

`Task N: complete` 一條事件因此有**兩問兩答**：「S 本身發生了嗎」走
ATTRIBUTION（行形命中即 claimed）；「別的列能被判 Missing 嗎」走
COVERAGE（需 mapping，現無）。REV4 把兩問塞進同一個 `COMPLETE_COVER(S)`
真值——本刀拆開。

### 1.2 Missing 四條件合取（簡令 §1 逐字對應）

宣告步驟 S 判 `Missing`，當且僅當**同時**：

1. **¬OBS_W(S)**——S 在該 window 無 OBS（歸屬面零命中；窗座標見 §2）；
2. **DET ∧ SCAN**——detector 存在且掃描完整（BASE M3/M4 原樣）；
3. **∃ 明確涵蓋本斷言列的 completion evidence**——`COMPLETION_COVER(S, W)`
   （§2 三形態之一成立）；
4. **S 非該 completion event 自身的觀察載體**——若 ATTRIBUTION(S, e) 對
   同一事件成立，S 住 claimed 態、退出缺席域（即 REV4 b′ 判別升格為
   法律本文第 4 合取支）。

### 1.3 coverage mapping 回查結果（FACT——本刀最重要實證）

**(A) 歸屬現有語義**：§15 的「attribution」只有兩條，皆非斷言列映射——
(i) **ruling 2A per-run attribution**：證據計入「承載該寫入/執行事件」的
run（`contracts/semantic-pipeline.md:325-329`）；(ii) **line→task_n 桶**：
`steps.py:1412-1425 _task_of`——行內自名 Task N 者依其字面、否則契約路徑
名 N、否則 run 級 None，「**Never a positional guess**」。落點是 ledger
自己的分組鍵，與 skill 宣告步驟**無已登記連結**。

**(B) 載體側亦無通路**：`profiles/superpowers.py` 步驟行 evidence 類別全集
＝ {tool-call, tool-result, message, delegation, artifact, test-run,
git-commit, skill-marker}——**無 'ledger' 類**（實跑計數 P-S14）；
`evidence_grammar.py:166-171` task-complete 行形是 §15 sdd_evidence 面的
seven kinds 之一，現行從其到 steps-assertion 行的任何欄位連結為零。

**(C) 裁決**：**DESIGN GAP——coverage-mapping undefined**。BASE §C.2-M2
（`plans/2026-12-08-argus-pivot-migration.md:262`）的 ledger 析取支在
「涵蓋其他斷言列」讀法下**缺乏契約地基**；REV4 §1.2 第 2 析取支
「§15 歸屬(r) ∋ S 之契約座標」是**把不存在的映射寫成存在**——本刀依簡令
不補造：**COMPLETION_COVER 的 ledger 支 = not_derivable**，直至 owner
出資成文 mapping（amendment 形制見 §7 未決 1，例如 task_n↔step_id 的
登記表或宣告範圍語法——**本刀只開列形制選項，不選邊、不造規則**）。
done 支不受此缺口影響（其地基＝BASE M2 done 析取支＋§11 折叠律 `:217-221`
＋`hermes.py:19-22、466-470` 正面證據律，均現行有效契約/碼；唯其**範圍**
由 §2 收窄至最後一個有效窗）。

### 1.4 BEFORE / AFTER 判定表（對 REV4 §1.3；前提 ¬OBS_W ∧ DET ∧ SCAN）

| # | 情境 | BEFORE（REV4 §1.3/§1.2） | AFTER（本刀） | 座標差別 |
|---|---|---|---|---|
| a | 終態 done ∧ 正面證據 ∧ S 在**最後一個有效窗** ∧ ¬FLOW | Missing | Missing（經 §2 形態 1；done 授予其契約明確涵蓋域＝尾窗，**不自動擴張**） | COVER=run-terminal |
| b | 終態 failed ∧ landed `Task N: complete` ∧（假設 mapping 涵蓋）T 非該行載體 ∧ T 零 OBS | **Missing @ledger-出處** | **design-gap-pending**：mapping 未定義 ⇒ 不推定涵蓋 ⇒ T 降 `not_observed`＋「無完結涵蓋」——待 owner 出資 mapping 後方回 Missing | COVER 臂＝缺口主體 |
| b′ | ledger 行**就是** S 自身觀察載體（grammar 命中） | 無缺席列（S=claimed） | **同判**——但法源改寫：四條件之 **4**（ATTRIBUTION 座標），不再借道 COVER 否定式 | ATTR 臂（獨立可判，FACT (A)(B) 不擋它：命中＝既有 grammar-row 匹配） |
| c | 終態 failed/interrupted ∧ **無**任何完結涵蓋 ∧ ¬FLOW | 無列＋「未見成功完結」 | 同（不變） | ¬COVER |
| c′ | ledger 有事件但歸屬掃描空（行對不上任何座標） | 無列（歸屬空＝非涵蓋） | 同判（不變）——此腿**不依賴缺口**，mapping 定不定義都零 Missing | ¬ATTR ∧ ¬COVER（負控制主腿） |
| d | 終態 interrupted/timed_out（live 臂原生；歷史臂摺疊 `hermes.py:105-106`→failed）無涵蓋 | 無列 | 無列（不變；arm-invariant 複核照舊） | ¬COVER ∧ 狀態不閘門 |
| e | **非尾窗**內 ¬OBS ∧ run 最終 done | 未表（REV4 §1.2 公式第 1 支窗口無限定→**可讀成 Missing**，與其 §2.3 自家「非尾窗…not_observed」相犯） | **無列**＋「窗尾未見完結宣告」——done 只關尾窗，不回頭補（§5 統一個 #1 的正身） | COVER 範圍軸 |

### 1.5 TC-14 族重制（五腿＝簡令五情境，逐腿標「歸屬×涵蓋」座標）

| # | 語料 | 期望輸出 | 座標 |
|---|---|---|---|
| TC-14a | 4 步宣告；步驟 4（「完成該任務」形）自身語法命中 task-done 呼叫／ledger 行；run failed | 步驟 4：**claimed**、零缺席列（條件 4 擋下）；步驟 1..3 OBS 如舊 | ATTR=成立；COVER 不求值 |
| TC-14b | 同 crash 語料 ∧ landed `Task 3: complete` ∧（ hypothetical mapping 表宣稱涵蓋斷言列 T，T 零 OBS、T 非該行載體） | **design-gap-pending**：mapping 不存在於任何契約（FACT §1.3-B/C）⇒ T 如實 `not_observed`；本腿在 mapping amendment 落地**之前不可發 Missing**（leg 標 blocked-on-mapping） | ATTR=零；COVER=缺口主體（與 14e 的差別：此腿測**映射存在與否**，14e 測 done 的**範圍邊界**） |
| TC-14c | ledger 有行但 §15 歸屬掃描空（`_task_of`→None 且無任何 line→座標連結） | 全步驟**零 Missing**（不推定涵蓋） | ATTR=零；COVER=負形成立——此腿**今日即可決定**，不受缺口阻塞（負控制主腿） |
| TC-14d | run failed/interrupted ∧ 完全無完結證據 | 零缺席列＋「未見成功完結」；歷史臂摺疊同解 | ¬COVER ∧ ¬ATTR |
| TC-14e | run done ∧ 正面證據 ∧ 兩窗 W1（有流過證據之外全執行）W2（尾窗）；某步驟 S* 兩窗皆 ¬OBS | 尾窗域：S* Missing @W2（done 授權內）；**W1 的 ¬OBS 列不回頭改判**（W1 各自求值：有 FLOW→Skipped 或無涵蓋→not_observed） | COVER=done 形，測其**明確授權範圍**（簡令情境 5） |

**一致性宣告（取代 REV4 §1.2 同節句）**：「failed/interrupted run 永不判
Missing」在 REV5 下成文為——「*凡無 `COMPLETION_COVER(S, W)` 涵蓋之列，
在任何 status 下永不判 Missing；而當前行之 COVERS 連一個 contract-defined
mapping 都不存在*」——故**現階段 ledger 路徑下逐字為真**；done 路徑則以
尾窗為界（§2）。status 不是閘門、涵蓋才是（REV4 判語保留），但「涵蓋」
二字自此必須指到**成文映射**，不得指到語感。

---

## §2 [Model B] `COMPLETE_COVER(S, W)`：窗級完結的三種形態與決策表

> REV5 簡令 §2 要點：保留 REV4 Model B（不重開 Model A 比較）；完結判定
> 改為窗座標。三情況成文（run terminal 只關最後有效窗、不回頭補 Missing；
> ledger 需 mapping＋event→window 歸屬、不跨窗借；下次 load 只結束不完成）。
> 六行情境決策表。核心原則逐字入文。**Skipped 仍 FLOW_W 同窗正證據。**

### 2.1 定義（本刀單一定義點；§1 引用於此）

```
COMPLETE_COVER(S, W) :=
    (形態1·Run-terminal)  W == 本 run 最後一個「有效窗」(attempted(W)，
         非空律 REV4 §2.5-2) ∧ ENDED ∧ 最新終態 == done
         ∧ 正面完成證據（hermes.py:19-22、466-470）
         —— 只關閉該窗；對更早窗**永不**回頭發 Missing；
    (形態2·Ledger)        ∃ landed 完結事件 e：window(e) == W
         ∧ 契約 mapping(e) ∋ S ∧ S 非 e 自身載體
         —— window(e) := 含 seq(e) 之唯一窗（REV3 §4.1 分區＋L-T2
            tie-free ⇒ 歸屬機械且唯一；即 REV4 §2.6 sources[].window 欄
            {load_ordinal, seq_lo, seq_hi} 的成員判定）；
         —— **現狀：mapping 不存在（§1.3 缺口）⇒ 本形態 not_derivable**；
    (形態3·Ended-not-done) 無——「W 被下一次載入結束」不是完結形態，
         只定義右界（見 2.2-3）；
缺失即 ¬COMPLETE_COVER(S, W)，run_status 為何皆同。
§1 條件 3 讀作 ∃W：COMPLETE_COVER(S, W) ∧ W 為 S 之宣告窗（S ∈
contract(sha(L_W)) 行集，REV3 §4.1 座標照用）。
```

### 2.2 三情況法律本文

1. **Run terminal completion**：done＋正面證據 ⇒ 完結涵蓋僅注入 run 的
   **最後一個有效窗**。先前窗的任何 ¬OBS 列不因 run 收口而改判 Missing
   （REV4 §1.2 全域支之窗口無限定讀法在此作廢；CR-4 走查核對：§2.4 D 行
   「W1 非尾窗→無列」自此由**定律推出**而非表態，E 行@W3 尾窗判 Missing
   不變）。
2. **Ledger completion**：僅當 (i) 明確 coverage mapping 成立**且** (ii)
   event→window 歸屬成立（seq(e) ∈ W）時涵蓋 W 內指定斷言列；**不得跨窗
   借用** completion evidence（e ∈ W2 永遠不救 W1 之欠債——「互不借用」
   自缺席命題推廣至完結命題）。現 (i) 缺（§1.3），故本形態全盤癱瘓為
   not_derivable——這是**誠實狀態**，非實作偷懶。
3. **Window ended by next skill load**：L_{k+1} 落地 ⇒ W_k 右界收口
   （窗**結束**），僅此而已——結束**不證完結**；W_k 內 ¬COMPLETE_COVER
   ⇒ W_k 之 ¬OBS 列如實 `not_observed`＋「此窗之後有重載，窗尾未見完結
   宣告」（REV4 CR-4 D 行措辭沿用）。

**核心原則（簡令逐字入文）**：「**window 結束不等於 window 完成；沒有
證據就不判 Missing。**」

### 2.3 六行情境決策表

| # | 情境 | W1 判定 | W2 判定 | 根據 |
|---|---|---|---|---|
| R1 | W1 被載入 L2 結束；全 run 無完結證據；run 未結束 | ¬COVER → ¬OBS 列零缺席（not_observed＋重載註記） | 未收口，無任何缺席判定 | 形態 3＋§1.2 條件 3 |
| R2 | W1 有 ledger 完成行；W2 無 | 形態 2 = design-gap-pending → **不發 Missing**（待 mapping）；若 owner 出資後方按 mapping 範圍逐列判 | W2 無涵蓋 → not_observed | §1.3 / 形態 2 |
| R3 | run 最終 done ∧ 正面證據（最後有效窗＝W2） | **不回頭**：W1 缺席列維持 not_observed | 形態 1 成立 → ¬OBS_W2(S*) ∧ ¬FLOW_W2 → Missing 可判 | 形態 1 範圍律 |
| R4 | run failed / interrupted | 形態 1 假（非 done）；形態 2 缺；→ 全域零 Missing | 同 | 簡令情境 4＋摺疊 arm-invariant（hermes.py:105-106） |
| R5 | ledger 事件發生於 W2，求其涵蓋 W1 之斷言列 | **不可跨窗借用** → W1 不受該事件任何證明力 | W2 內亦因 mapping 缺 → not_derivable | 形態 2 (ii)＋(i) |
| R6 | run 尚未結束（無 ENDED） | 全窗缺席判定未到期（M4 域，REV4 §1.3 e 行律沿用） | 同 | 「缺席型判定要求 ENDED」 |

**Skipped 律原樣保留**：`FLOW_W(S)` 之量詞全在同一窗內（REV4 §2.5 律 3
＋REV3 §4.1 逐字），正面證據、不跨窗借——本刀**未**動此律。Model B 主體
（§2.5 併發列律、空窗抑制律、sources[] schema、比較律）**零變動**。

---

## §3 [F-E] 封閉三類分類器：詞界匹配修正

> REV5 簡令 §3 要點：保留三類方向；IN/OUT/Q 改**完整詞/完整詞組**匹配
> （`Steps` 命中、`Stepsize` 不、`Preprocessing` 不因 'process' 命中）；
> class (iii) 只允許標題明確符合排除規則——`Workflow Configuration` 不得
> 直接排除、應入 (ii)（IN∧OUT 同時命中）；Q 仍有效（`Steps (sample output)`
> →(ii)）；不確定永不入 steps；class (i) 多清單仍不串接；八個具名控制
> 全數正負對照。

### 3.1 缺陷定位（FACT：REV4 §3.2 規則以**子串**匹配）

REV4 R1「H_core 命中 OUT（**子串**）」＋R2「H_core 命中 IN」皆子串語義；
以 REV4 規則原文跑八控制字串（BEFORE 模擬腿，P-S15 實跑轉錄）：
`## Stepsize`→**(i)**（'steps'⊂'stepsize'）、`## Preprocessing`→**(i)**
（'process'⊂'preprocessing'）、`## Workflow Configuration`→**(iii)**
（R1 OUT 'configuration' 先發制人）、`## Process Changes`→**(iii)**
（'changes' 子串）——四誤。owner 簡令點名者全數命中。

### 3.2 規則重寫（R0..R5；IN/OUT/Q 三封閉集**逐字沿用 REV4 §3.2**，零增刪）

```
R0 結構前置（不變）：候選＝編號條目 ≥2、行首 ^\d+[.)] 、fence 外、
   直接宿主 H2/H3。
匹配律（本刀新增，取代「子串」二字）：
   Latin 條目 → 詞元全等（大小寫折疊）；詞組條目（'release notes'）→
   連續詞元序列全等；**永不子串**（'steps'≠'stepsize'、'process'≠
   'preprocessing'）。
   CJK 條目 → 連字 substring（中文無空分詞，raw text 無詞界可取；
   P-S10 真陽性 `教學循環 ⊃ 循環` 依賴此路——不對稱性如實聲明，
   非雙標：控制集八例全 Latin，CJK 面無已知誤例，加詞＝契約事件之
   閉集紀律同側）。
H_core/H_qual 拆分律不變（括號定語剝除）。

R1 （結構）不滿足 R0 → 非候選，不進分類。
R2 IN∧OUT（同 hit on H_core）→ class (ii)【先發制人撤除：IN 與 OUT 同時
   命中＝信號冲突＝不確定，簡令逐字】。
R3 OUT-only hit → class (iii)（清楚非程序性：零候選、零登記）。
R4 IN-only hit：H_qual **或** H_core 命中 Q → class (ii)；否則 class (i)。
   （Q 域自 REV4「僅 H_qual」**擴大至標題全文**——保守化修正：
   `## Example Workflow` 型（Q 詞在 core 內）REV4 無規則、REV5 入 (ii)；
   真陽性 `教學循環（這是他的固定模式…）` 定語零 Q 詞，不受損——探針 T2。）
R5 兩集皆 miss → class (ii)。
彙總律不變：(i) 恰一→established；(i) ≥2→not_established＋全候選
   **永不串接**；(i)=0∧(ii)≥1→not_established＋candidates[]。
```

### 3.3 BEFORE / AFTER 對照（八具名＋兩真形；期望值＝探針實跑）

| 控制字串 | BEFORE（REV4 規則實跑） | AFTER（REV5 規則實跑） | 判 |
|---|---|---|---|
| `## Steps` | (i) R2 | (i) R4 | 不變（正控制） |
| `## Stepsize` | **(i)** 子串誤命中 | **(ii)** | **修正**（負控制） |
| `## Preprocessing` | **(i)** 子串誤命中 | **(ii)** | **修正**（負控制） |
| `## Changelog` | (iii) R1 | (iii) R3 | 同果同法（詞界下 'changelog' 全等命中） |
| `## Configuration` | (iii) | (iii) R3 | 不變（明確排除正控制） |
| `## Workflow Configuration` | **(iii)** R1 先發制人 | **(ii)** R2 | **修正**（IN∧OUT） |
| `## Steps (sample output)` | (ii) R3 | (ii) R4-Q | 同果，法源改寫（Q 攔截） |
| `## Process Changes` | **(iii)** | **(ii)** R2 | **修正**（IN∧OUT 另一形） |
| `## Procedure`（真 skill） | (i) | (i) | 零誤傷（FACT P-S10） |
| `## 教學循環（定語）`（真 skill） | (i) | (i) R4（CJK substring 路） | 零誤傷（FACT P-S10） |
| 多個程序性清單（`## Steps`＋`## Workflow`） | not_established 不串接 | 同（彙總律 A1 腿） | 不變 |

### 3.4 可重跑探針（正負控制全列；實跑輸出逐字轉錄）

`docs/evidence/v011-migration/rev5/classifier_probe.py`（純 stdlib、唯讀；
退出碼＝好腿計）。本盤實跑（P-S15）：

```
# REV5 F-E classifier probe — verdicts (heading fixtures)
  [OK ] C1 Steps hits (positive)               heading='## Steps'                 class=(i)   (want (i)) via R4 clean IN hit -> declared steps
  [OK ] C2 Stepsize must NOT hit (neg)         heading='## Stepsize'              class=(ii)  (want (ii)) via R5 no closed-set signal -> honest uncertain
  [OK ] C3 Preprocessing must NOT hit (neg)    heading='## Preprocessing'         class=(ii)  (want (ii)) via R5 no closed-set signal -> honest uncertain
  [OK ] C4 Changelog -> iii (neg-excl)         heading='## Changelog'             class=(iii) (want (iii)) via R3 OUT-only exclusion hit
  [OK ] C5 Configuration -> iii (neg-excl)     heading='## Configuration'         class=(iii) (want (iii)) via R3 OUT-only exclusion hit
  [OK ] C6 Workflow Configuration -> ii        heading='## Workflow Configuration' class=(ii) (want (ii)) via R2 IN∧OUT simultaneous (no preemptive exclusion)
  [OK ] C7 Steps (sample output) -> ii trap    heading='## Steps (sample output)' class=(ii)  (want (ii)) via R4 IN hit blocked by Q qualifier (trap)
  [OK ] C8 IN/OUT simultaneous -> ii           heading='## Process Changes'       class=(ii)  (want (ii)) via R2 IN∧OUT simultaneous (no preemptive exclusion)
  [OK ] T1 true skill: ## Procedure            heading='## Procedure'             class=(i)   (want (i)) via R4 clean IN hit -> declared steps
  [OK ] T2 true skill: 教學循環＋定語           heading='## 教學循環（這是他的固定模式，逐題照走）' class=(i) via R4（CJK substring）
# REV5 F-E aggregate-law probe (class-count summary)
  [OK ] A1 two class-(i) lists                 classes=['(i)', '(i)'] -> steps: not_established (no concat)
  [OK ] A2 one (i) + one (iii)                 classes=['(i)', '(iii)'] -> steps: established
  [OK ] A3 zero (i) + one (ii)                 classes=['(ii)'] -> steps: not_established + candidates[]
```

測試矩陣：TC-18 腿組廣至 13 腿（C1..C8、T1/T2、A1..A3），class／
candidates 數／deviations 數三元組期望值＝上表逐字；此為 **re-runnable
control**——規則與期望同檔共生，改詞集必紅。

---

## §4 [F-B] 三平面：Verification classification ／ occurrence results ／ aggregate status

> REV5 簡令 §4 要點：保留 (V,A) 坐標與 S0..S4 證據定義（零變動）；修正
> S0 優先權造成的**呈現歧義**——Verified 語意明定「至少存在一次有效
> passed」；同座標存在 failed 時必呈 `mixed` 等價態；UI 不得渲染整版全綠；
> failed occurrence 不得被抵銷；S0 ≠ 所有驗證都成功。重檢 S0>S4>S3>S1>S2
> 鏈是否仍成立；更新 TC-15d 與 mutants。

### 4.1 三平面成文（PROPOSAL——新物件，非新分類）

```
PLANE-1  classification（分類平面，per-(V,A) 恰一值）
    class(V,A) := S0 ▸ S4 ▸ S3 ▸ S1 ▸ S2 鏈——REV4 §4.1 定義式與 §4.2
    互斥性證明**逐字沿用，零變動**；S0 存在 ⇔ ∃O∈BOUND(A): verdict=passed
    ——自此明定其語意為「**至少一次有效 passed**」，不含「全部 passed」。
    deviations[] 發火 ⇔ S2∨S3 不變；S1→unbound、S4→failed 放置裁決不變。

PLANE-2  occurrence results（實據平面，多重集，全量保留）
    OCC(V,A) := 綁定該座標之全部 occurrence 列（含每列 verdict 與出處
    (window, sha)）——**永不由 passed 抵銷 failed**：FAIL 列與 PASS 列
    同列可見（§15 conflict law 4A「file tier 不靜音、claim 永不抹除」
    同款紀律之驗證面延伸，FACT 錨 :322-325）。

PLANE-3  aggregate status（聚合平面，derived 展示物件）
    AGG(V,A) := passed  若 OCC 全綠且非空；
                failed  若無 passed ∧ ∃ failed；
                mixed   若 ∃passed ∧ ∃failed（同座標混合語料之正身）；
                no-result 若 OCC 非空 ∧ 全 QUALLESS。
    律：**AGG=mixed ⇒ UI 不得將該面渲染為整體驗證成功**；
        AGG=mixed ∧ class=S0 合法並存（不同物件，無矛盾——見 4.2）。
```

### 4.2 優先鏈重檢：**仍成立**（簡令問題之正面回答）

鏈 S0>S4>S3>S1>S2 是 **PLANE-1 每座標單值分類律**——其完备互斥證明
（REV4 §4.2，按 (R, BOUND, verdict) 指派窮舉）不需重推。REV4 的歧義不在
鏈，在於**拿分類單值冒充結果多重集**：一綠一紅同座標時，鏈取 S0 是對
「有沒有合格答覆」答是，不是對「是否全部通過」答是。三平面拆分後，
S0∧∃failed 的情境**不需要**鏈讓步：分類=S0、聚合=mixed、實據=兩列俱在。
既有 TC-15a/b/c/e/f 各腿（純紅／純不可歸屬／無結果混不可歸屬／跨產物
分判／零呼叫）三平面取值皆單平面退化形，**判定零變動**——僅 15d 重制。

### 4.3 BEFORE / AFTER（對 REV4 §4.2 S0∧S4 條＋§4.3 TC-15d）

| 面 | BEFORE（REV4） | AFTER（REV5） |
|---|---|---|
| 分類 | S0，「fail 由驗證平面 status:failed 如實並呈」（措辭性） | S0（同）——並呈由**措辭升格為物件**（PLANE-2/3） |
| 實據 | 未成文何者並呈、能否過濾 | OCC 全列表，FAIL 行永在，抵銷＝mutant 紅 |
| 聚合 | 未表（歧義源：可讀成 Verified 綠牌） | `mixed` 必呈；「整版成功」渲染明令禁止 |

### 4.4 TC-15d 重制＋mutants（期望輸出全列）

- **TC-15d（重制）**：單 run，綁 (V,A)：O1=passed ∧ O2=failed。
  PLANE-1＝S0（deviations 零列）；PLANE-2＝兩列俱呈（出處各自 (window,sha)）；
  PLANE-3＝**mixed**，文案「部分通過（1 passed / 1 failed）」，綠牌禁止。
- **mutants（新）**：
  - TC-15d-M1：realization 以 class 推聚合（S0→全綠）→ 15d PLANE-3 紅；
  - TC-15d-M2：OCC 過濾規則「存在 passed 即隱藏 failed」→ PLANE-2 紅；
  - TC-15d-M3（沿用 REV4 §4.3 15g 鏡像）：刪 ¬FAILATTR 排除子 → 15a/15d
    PLANE-1 紅——鏈本體由 M3 守，非 M1/M2。
- 矩陣其餘：TC-15a..c/e..g **不變**；TC-16/17/20/21 **不變**；TC-18 廣至
  13 腿（§3.4）；TC-14a..e 以本檔 §1.5 定義為準（取代 REV4 §6 行）。

---

## §5 一致性總檢（cross-section sweep——統一如實登記）

1. **`COMPLETE_COVER(S)` §1 式 vs `COMPLETE_COVER(S,W)` §2 式**：統一到
   **W 式**為單一定義點（§2.1）；run-terminal 即「S 之宣告窗恰為最後有效
   窗」之特例。此舉同時治 REV4 內部矛盾：REV4 §1.2 公式第 1 支窗口無
   限定（可判**任何窗**）vs REV4 §2.3 Missing 軸＋§2.4 D 行（**非尾窗不可
   判**）——REV5 依簡令 §2.1 採後者成文，前者作廢；CR-4 全表走查零改判
   （D/E 行本就同讀）。
2. **「done 是涵蓋的一種全域形態」**（REV4 §1.2 一致性宣告句）：「全域」
   退場，改「done 是最後一個有效窗之完結形態」——§1.4 e 行同步。
3. **§1 四條件 vs §2 決策表**：§2 每格 = §1 合取式逐代入（條件 3 的三個
   真值源即 §2.1 三形態；表無新律）。
4. **sources[] schema vs event→window 歸屬**：§2.1 形態 2 之 window(e)
   判定**即** REV4 §2.6 `sources[].window {load_ordinal, seq_lo, seq_hi}`
   之成員測試——零新欄位；seq_hi=null ⇒ run 尾開窗 ⇒ 該窗為「最後有效窗」
   測試之右界載體。
5. **window_id 命名**：REV3 §4.1 `W_k=[rank(L_k), rank(L_{k+1}))` ≡ REV4
   §2.6 `{load_ordinal:k, seq_lo:rank(L_k), seq_hi:rank(L_{k+1})|null}`
   ——本刀聲明為同一物件兩張名片，實作物件名以 §2.6 欄形為準。
6. **F-E 分類器輸出 vs F-A 條件 M1**：唯 class (i) 清單產 declared_steps
   ＝斷言列＝偏差座標；class (ii) candidates **永不進 absent 判定**
   （無宣稱即無缺席命題）——「不確定不得納入 steps」與 M1 同構，零矛盾。
7. **F-B PLANE-2 vs §15 4A 雙軌律**：「永不为 passed 抵銷」＝「claim 永不
   抹除」之驗證面投影——引用同法源，非兩條律。
8. **「有效窗」定义 vs 空窗抑制律**：§2.1「最後一個**有效**（attempted）
   窗」沿用 REV4 §2.5 律 2 機械判據（命中計數 ≥1）；全窗 inert 的 done run
   ⇒ 完結無標的 ⇒ 零 Missing——與抑制律同讀，無縫。
9. **Skipped=FLOW_W** 於 §1.2（缺席域邊界）、§2.3（表註）、REV4 §2.5 律 3
   三處引用同一量詞定義（REV3 §4.1），本刀未增改其一字。
10. **TC 編號空間**：TC-14a..e（重制）、TC-15d（重制）＋M1/M2、TC-16..21
    沿用——與 REV4 §6 名冊無撞號；REV4 §6「TC-14 族」行由本檔 §1.5 取代。

---

## §6 契約/schema delta 摘要（對 REV4 §7，additive/命名）

- `COMPLETE_COVER(S)` → `COMPLETE_COVER(S, W)`（§2.1 單一定義點；DECIDE
  文字同批改）。
- Missing 規則本文改**四條件合取**形（§1.2），`OBSERVATION_ATTRIBUTION`
  / `COMPLETION_COVERAGE` 兩詞入 DECIDE 註記文字。
- 分類器匹配律：「子串」二字退場，詞界/連字律（§3.2）成文——三閉集本身
  **零增刪**。
- 驗證面：PLANE-2 `occurrences[]`（全列表）與 PLANE-3 `aggregate ∈
  {passed, failed, mixed, no-result}` 為 RunDetail checks 面 **additive
  派生視圖**（讀取期衍生，§11 discipline；record 面零動）；(V,A) 坐標與
  S0..S4 定義零變動。
- **未動**：deviations 列形、sources[]、coalescing/inert-window 律、型錄
  五名、三態欄。

## §7 未決/等待清單（REV5 後）

1. **[新] coverage-mapping amendment**——owner 出資件：task_n↔step 斷言列
   映射的契約形制（候選形制：登記表 / 範圍宣告語法 / 混合）；落地前
   `COMPLETION_COVER` 形態 2 = not_derivable、TC-14b 腿標
   blocked-on-mapping。**本刀按簡令不選邊。**
2. X7：owner 傾向 A 待準（REV4 §5.2 原樣，本刀零重開）。
3. RE-PIN 五腿集：owner-pending（零變動）。
4. `sources[]`/window schema 形：REV4 原 PROPOSAL 地位不變（§5-4/5 統一只
   改敘述，未准）。
5. `[skill]` 段粒度：沿帳 non-blocking ＋ TC-19 blocked-on-carrier（REV4
   §5.1 原樣）。
6. CJK substring 匹配之未知誤例面：無反例≠無風險（UNVERIFIED）；閉集紀律
   （加詞＝契約事件）為唯一守門。

## 附：本刀 diff 名冊（全 docs）

| 檔 | 動作 |
|---|---|
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration-rev5.md` | 新增（本檔） |
| `docs/evidence/v011-migration/rev5/probes.txt` | 新增（P-S13..P-S18 實跑轉錄） |
| `docs/evidence/v011-migration/rev5/classifier_probe.py` | 新增（可重跑控制探針） |
| `docs/evidence/v011-migration/rev5/classifier_probe_output.txt` | 新增（實跑轉錄） |
| `docs/evidence/v011-migration/rev5/baselines.txt` | 新增（tip 97fd5f7 三套基線） |
| `…-rev4.md` | **僅加一行取代指針**（house pattern；其餘檔零觸） |
| `docs/ROADMAP.md`、`contracts/*`、`argus/**`、`web/**`、`collector/**`、`tests/**`、registers/X7/kanban/positioning 面 | **零觸碰** |

— 本刀：DESIGN ONLY；探針全唯讀 throwaway（golden harness 跑 /tmp）；
F-A 缺口為**調查結論非裁決**——mapping 之有無由 file:line 證之；全部
新增語意皆 **PROPOSAL 待 owner 裁**，其中 §1.3 設計缺口與 §2.1 三形態為
本刀兩處最重要的如實登記。
