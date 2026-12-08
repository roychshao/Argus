# Argus v0.0.11 — PIVOT 遷移設計刀 REV4（DESIGN ONLY，2026-12-08）

> **取代指針（2026-12-08 owner REV5 簡令）**：本檔之 §1.2 `COMPLETE_COVER(S)`
> 定義式（含「§15 歸屬 ∋ 契約座標」支與「done…全域形態」措辭）、§1.3 表
> b 行、§1.4/§1.5 TC-14 族、§3.2 R1..R3 子串匹配規則、§3.3
> `Workflow Configuration`→(iii) 行、§4.2 S0∧S4「並呈」措辭與 §4.3 TC-15d、
> §6 對應行、§7 `COMPLETE_COVER` 命名 — 由
> `2026-12-08-argus-pivot-migration-rev5.md` 取代；本檔 Model B 主體
> （§2.5 三律、§2.6 sources[]、§3 分類器三閉集本體、§4.1 定義式）與
> §5 standing notes 仍為有效前提（詳見 rev5 §0.1 取代清單）。

Status：**遷移設計修訂刀 #4**。owner 12/08 對 REV3（tip `28a14c0`）發五項
強制簡令（ISSUE 1..5），並令**回查 BASE、REV2、REV3 原文及相關程式碼證據，
不得只依指令摘要推論**——本刀照令逐字回查（引用見各節 FACT 行錨與
`docs/evidence/v011-migration/rev4/probes.txt` P-S7..P-S12）。依 house
pattern 以新檔就地取代，並對 **BASE／REV2／REV3 三檔各加取代指針一行**
（pointer-only，三檔其餘內容零觸）。**取代清單**見 §0.1。標記紀律：
**FACT**＝本盤 file:line 或實跑探針；**PROPOSAL**＝建議待 owner 裁；
**UNVERIFIED**＝本沙箱不可達。零代碼、零 contract/OpenAPI/web/collector
套用、零 register 觸碰（git diff 全 docs）。輸入：①BASE 全文；②REV2 全文；
③REV3 全文；④E-1 rev2/rev3 語法；⑤現碼回查（hermes.py、evidence_grammar.py、
steps.py、interpretation.py、ingest.py）；⑥兩隻本環境自建 skill 原文
（skill_view 直讀）；⑦owner ISSUE 1..5 簡令逐字（本檔各節首行引用）。

基線（本刀新規實跑 @ tip `28a14c0`，P-S7）：golden **44/44**，aggregate
`040c9591ea14…`（與 BASE/REV2/REV3 同值＝零漂移實證）、對稱套件 **14
passed**、全盤 **1235 passed + 1 skipped**（與 K1-fix1 ledger 基線同值，
**無 delta**）。

## 0. 結論先行

### 0.1 取代清單（supersession map）

| 前檔處 | REV4 處置 | 本檔 |
|---|---|---|
| BASE §C.2 M2 行「不成立時」欄的 parenthetical（「failed/interrupted run 永不判 Missing」）的**讀法** | 法律本文不動，讀法成文為**涵蓋律**（coverage law）：該句修飾「無正面完結涵蓋」之情境，與同欄 `Task N: complete` ledger 析取支不衝突 | §1 |
| REV3 §1 標題「success-only」措辭＋§1.1/§1.2 b 行/§1.3 DONE_OK 定義的**表述不一致** | 作廢重寫：`DONE_OK`→`COMPLETE_COVER(S)`（命題主詞從 run 換成斷言列）；§1.2 b 行**改判**——ledger 若就是 S 自身觀察載體則 S 住 claimed 態**不發缺席列** | §1 |
| REV3 §1.5/§4.4 DECIDE_absence 之完結支 | 依 §1 涵蓋律重推（四臂負控制 TC-14a..e） | §1.4 |
| REV2 §1.1 `DONE` 行（REV3 §1 已取代）→ REV3 §1.3 `DONE_OK` 行 | 由本檔 §1.3 `COMPLETE_COVER` 再取代 | §1 |
| REV3 §4.2 表第 4 行、§4.3 s2 列的「**全域 OBS 濾網**」壓列讀法 | **作廢**：改純窗級判定＋併發列律（§2.4/§2.5）；s2 在 REV4 判 **Skipped@W1 一列**（證據全在 W1 內），非零列 | §2 |
| REV3 §4.4 「列座標＝(S) 唯一，多證據併入同列」之缺規格句 | 補全：行身分＝(skill_id, assertion_row_key, kind)；複源出處 schema `sources[]`；同 version 多窗/跨 version 同名之併表與比較律成文 | §2.5、§2.6 |
| REV2 §9 C.1 v2 deviation 列形（`contract_ref_row`＋`observed_evidence`） | additive delta：＋`sources[]`（逐窗×逐 contract_version 出處）、＋`window`；`contract_version` 欄由 REV3 §9「每列必掛單一值」改為**列內集合**（由 sources 導出） | §2.6 |
| REV3 §2.2 UNATTR/FAILATTR/QUALLESS 三謂詞＋§2.3 表 | 以 owner F-B 基線四類（S1..S4）為法律本文**重寫為完備分割**：加 S0(Verified) 優先支、坐標改 (V, **A**) per-artifact | §4 |
| REV3 §5.2 最小慣例、§5.3 判定表（Notes=候選／Changelog=零候選之**二分不一致**） | 作廢重寫：**封閉三類機械分類器**（class i/ii/iii，三個封閉字集＋結構判據，零語義零動詞表） | §3 |
| REV3 §7 TC-19 | 改標 **blocked-on-carrier / follow-up**（本盤 FACT：run-declared 目在碼內無載體） | §5(a) |
| REV3 §8.1-1 X7 standing ruling | 更新登載：owner 傾向＝**候補 A**（proposal 待準，決定仍 open），證據保存論證為由 | §5(b) |

REV3 §4.1 視窗定義本體、§3（F-C per-load 綁定，**且為本刀 Model B 的
第一根柱**）、§6.2 規則 1/2、§5.4 `not_established` 誠實面、REV2 §1.3/§1.4/
§2.2 放置裁決、§3.2 配對律、BASE 全部 §A/§B/§C.3-§F 為本檔**有效前提，
零觸碰**。

### 0.2 逐項判定速覽

| 項 | 判定 | 一句話 |
|---|---|---|
| ISSUE 1 F-A | **矛盾屬實（文字級），源頭在 BASE 欄位分工被讀混** | M2 律保的是「完結宣告涵蓋 S」；ledger `Task N: complete` 就是**逐範圍**的正面完結宣告——可以覆蓋 failed 狀態，但只對**被歸屬涵蓋的那一列**；law 改寫為 `COMPLETE_COVER(S)` 涵蓋律，五條負控制列使 crash-partial 語料判定全決定性 |
| ISSUE 2 F-C×F-D | **推薦 Model B（視窗級），非混合** | A/B 兩制在共享語料 CR-4 上並排兩張判定表：A 丟兩列證據完整的偏差（B skipped@W1、C skipped@W3）且 Out-of-Order 需任取代表列才決定性；B 配**併發列律**（行身分含 kind 與 assertion_row_key，sources[] 承多窗多版出處）＋**空窗抑制律**（零命中之窗非執行 attempt，永不發缺席列）後無重複行問題 |
| ISSUE 3 F-E | **REV3 二分確屬語義偷渡，三類機械分類器成文** | 命中集（12 詞雙語）／排除集（10 詞雙語）／限定詞封鎖集（8 詞）三個封閉字集＋結構判據（fence、行首、直接宿主標題）機械分流：清楚程序性→steps；清楚非程序性（Changelog/Configuration 類）→零候選；其餘一律 uncertain→candidates＋`steps: not_established`，永不由條目文本猜 |
| ISSUE 4 F-B | **owner 基線四類即法律本文，互斥性可證** | 以 R（呼叫集）與 A（可歸屬子集）＋verdict 三層量詞寫成完備分割，優先鏈 S0>S4>S3>S1>S2 每 (V,A) 恰落一類；混合 occurrence 語料逐產物判；G 表 [G6′] 於此基上重推（發火域＝S2∨S3 不變） |
| ISSUE 5 | 兩條 standing notes 成文 | (a) TC-19 **blocked-on-carrier**（FACT：declared.toml 在碼只有 dataset 粒度，[skill] 段未實裝）；(b) X7＝**owner 傾向 A，待準**，證據保存論證入standing note，決定仍 open |

---

## §1 [ISSUE 1 / F-A] ledger-complete 能否覆蓋 failed/interrupted：回 BASE 推導

> owner ISSUE 1 要點：REV3 §1.1 說 failed/interrupted 永不判 Missing，
> §1.2 表卻允許 failed run 經 `Task N: complete` ledger 行列發 Missing——
> 矛盾。回 BASE M2 原始定義與證據（M2 到底在防什麼，逐字引用）；裁決
> ledger-complete **可否**覆蓋 failed/interrupted（真問題：ledger 說
> Task 3 complete 的中斷 run——該 ledger 行是不是「這一步發生了」的證據？
> 對該步的觀察大概是的；但 Missing 講的是**其他未執行步驟**——規則要從
> BASE 本文推導，不得挑方便的）；修措辭＋決策表＋負控制，crash-partial
> 語料須給決定性判定。

### 1.1 BASE M2 原文回查（FACT，P-S8）

BASE §C.2 M2 行（`plans/2026-12-08-argus-pivot-migration.md:257`）逐字：

> 成立條件欄：「`run_status.status == done`（§11 折叠律：done 需
> completion evidence，`runtimes/hermes.py:470` 同調）**∪ landed
> `Task N: complete` ledger 行**（§15 mechanical 層）」
> 不成立時欄：「`not_observed`＋『run 未見完結』註記——**failed/
> interrupted run 永不判 Missing**（步驟可能只是還沒輪到；中斷不是
> 『跳過』的證據）」

M2 在防的命題，由括號理由子句自己說出：**「還沒輪到」不是「確認缺席」
的證據**。它要擋的推論是「run 沒跑完 ⇒ 沒觀察到的步驟＝Missing」。
成立條件欄給的是**兩種完結宣告載體**：(i) 全域的（done ∧ 正面完成證據
——hermes.py:19-22「never a fabricated done」、:466-470 done 需證據非只
一個字）；(ii) **局部的**（landed ledger 行經 §15 mechanical 層——
`evidence_grammar.py:166-171` `Task\s+\d+:\s*complete\b` 認行形不讀心）。
兩欄同一行內：**「永不判 Missing」修飾的是 M2 不成立之情境**，即「只有
負面狀態詞、無任何完結涵蓋」之時。把該句讀成「status∈{failed,
interrupted} 時任何載體都不準發 Missing」會使成立欄的 ledger 析取支
**永無發火日**（ledger 支存在的意義正是 done 缺失時還算數）——那是讓
BASE 自己的一欄癱瘓另一欄的讀法，非 BASE 本文。

### 1.2 裁決（derived，非選方便）：涵蓋律（coverage law）

ledger 行是**逐任務範圍**的正面完結宣告。對「ledger 說 Task 3 complete
的中斷 run」：

1. **對 Task 3 覆蓋內、其觀察載體就是該 ledger 行的步驟**：ledger 行
   本身即該步驟的**正面觀察**（step_observation.state=`claimed`，研究書
   §3.2 三態）——它**不是缺席命題的對象**，永不發 Missing/Skipped；
   若另有宣告×實據形態衝突，走 Modified/CC 軸（REV2 §1.1 CC 正身）。
2. **對同被 Task N 完結宣告涵蓋、但自身語法零命中的其他步驟**：Task N
   宣告「該範圍收口完成」＝該範圍內各步驟**都已輪到**的正面證據——
   「還沒輪到」防禦失敗，Missing **可以發**，出處＝該 ledger 事件。
3. **對不被任何完結宣告涵蓋的步驟**（crash 點之後、Task N 範圍之外）：
   M2 不成立→`not_observed`＋「未見成功完結」——**failed/interrupted
   run 永不判 Missing 逐字成立於此**。

規則正身——把 REV3 以 run 為主的 `DONE_OK` 改為以**斷言列**為主：

```
COMPLETE_COVER(S) :=
    [ ENDED ∧ 最新終態投影 == done ∧ 正面完成證據（hermes.py:466-470）]
  ∨ [ ∃ landed `Task N: complete` 行 r：§15 歸屬(r) ∋ S 之契約座標
      ∧ r 非 S 之唯一命中載體 ]        # r 若是 S 自身載體→S 住 claimed，出缺席域
缺失即 ¬COMPLETE_COVER(S)，run_status 為何皆同。
```

**一致性宣告**：「failed/interrupted run 永不判 Missing」在**單一 law
句**下重新成文為：「*無 COMPLETE_COVER 涵蓋的步驟，在 failed/interrupted
（或任何狀態）下永不判 Missing*」——status 不是閘門，**涵蓋才是**；
done 只是涵蓋的一種全域形態。REV3 的「success-only」措辭**作廢**（它
把涵蓋律誤寫成狀態律，與自家 §1.2 b 行相犯）。

### 1.3 BEFORE / AFTER 判定表（¬OBS(S) ∧ DET ∧ SCAN 前提）

| # | 情境 | BEFORE（REV3 §1.2/§1.3） | AFTER（本刀 §1.2） | 根據 |
|---|---|---|---|---|
| a | 終態 done ∧ 完成證據 ∧ ¬FLOW（全域/窗級見 §2） | Missing | Missing（不變） | M2 全域支 |
| b | 終態 failed ∧ landed `Task N: complete` 經歸屬涵蓋 S ∧ S 自身載體**未**命中 | Missing（[G3′] ledger 支） | **Missing @ledger-出處**（律不變，出處欄指名 carrier event） | 涵蓋律支 2 |
| b′ | 終態 failed ∧ ledger 行就是 S 的觀察載體（S 有 §15 claimed 命中） | **Missing**＝誤（S 明明被宣稱完成過，缺席命題為假） | **無缺席列**——S state=claimed 上屏；CC/Modified 軸另有列與否各自求值 | 涵蓋律支 1（本刀新增判別） |
| c | 終態 failed/interrupted ∧ **無**任何涵蓋 S 的 ledger ∧ ¬FLOW | 無列＋「未見成功完結」 | 同（不變） | M2 括號逐字 |
| c′ | 終態 failed ∧ ledger 存在但 §15 歸屬為空（行對不上任何契約座標） | 未表（[G3′] 文字「經 §15 歸屬涵蓋」有但 DECIDE 碼未列該排除） | **無列**（歸屬空＝非涵蓋載體） | 涵蓋律否定形，負控制 TC-14c |
| d | 終態 interrupted/timed_out（live 臂原生）無涵蓋 | 無列 | 無列（不變）；歷史臂摺疊（hermes.py:105）同落 ¬COVER→**arm-invariant** | M2＋§11 |
| e | 無終態事件（run 仍在跑），ledger 已涵蓋 S | 無列（DONE 缺） | **無列**——缺席型判定要求 ENDED（窗/列的收口未至，M4 域） | §11 措辭律 |
| f | 同 a-d 但某窗內 ∃ FLOW_W(S) | Skipped | Skipped（不變；§2 純窗級讀法） | FLOW 正面證據 |

### 1.4 crash-partial 決定性負控制族（可重跑，期望輸出全列出）

| # | 語料 | 期望輸出 |
|---|---|---|
| TC-14a | 宣告 4 步；執行 1、2 後 `run_status=failed`；零 ledger | 步驟 3、4：Missing/Skipped **零列**＋「未見成功完結」；1、2 OBS 如舊；驗證平面照常；live/歷史兩臂同解 |
| TC-14b | 同 14a ∧ landed `Task 3: complete`（§15 歸屬→步驟 3） | Missing(3) **恰一列**，`observed_evidence=[ledger 事件]`；步驟 4 **零列**（範圍外）＋同註記 |
| TC-14c | 同 14a ∧ ledger 行 `Task 3: complete` 但歸屬掃描為空（無契約座標匹配） | 全步驟 **零 Missing**——歸屬空＝非涵蓋 |
| TC-14d | `run_status=interrupted` ∧ ledger 涵蓋步驟 3 ∧ 步驟 3 自身語法零命中 | Missing(3) **一列**（status 不擋涵蓋）；其餘零列 |
| TC-14e | ledger 行＝步驟 3 之註冊觀察載體 ∧ 其餘同 14b | 步驟 3：**聲缺席列**、state=claimed 上屏；步驟 4 零列 |

**PROPOSAL**：型錄五名、M1/M3/M4 律不變；變動只有（i）`DONE_OK`→
`COMPLETE_COVER(S)`（主詞換到斷言列）、（ii）b′/c′ 兩新判別入表、
（iii）「success-only」措辭退場，替為「涵蓋（coverage）」措辭。註記
文案遵 §11 措辭律（永不含「未執行/跳過」字樣）。

---

## §2 [ISSUE 2 / F-C×F-D] 審判座標系：Model A（run 級）vs Model B（視窗級）全對比

> owner ISSUE 2 要點：現行設計混用 per-load 契約綁定、窗級 FLOW、全域
> `OBS(S)`、一列一步語義——unconsistent。完整對比兩模型：(A) run 級＝
> 步驟在 run 內**任何處**被觀察即算完成，窗不重審；(B) 視窗級＝每次載入
> 開一個獨立的契約執行窗，偏差逐窗判。兩者都要過：重複載入、不同 SHA、
> Skipped、Missing、Out-of-Order、Modified、Verification binding。**明確
> 推薦其一，不許混合**。若推 A：說明明細 per-load SHA 如何在不跨版誤判下
> 存活；若推 B：解重複載入之偏差重複問題（同一未執行步驟在 3 個窗＝3 列？
> UI 收斂律？）＋呈現。另修：contract_version×window 之單列/複源歸屬
> （一條偏差列引用 N 窗/2 契約版——schema 解答）；多窗發火同一條件的
> 併表律；同一步驟跨不同 SHA 的行身分與比較律（**行集本身會因版而異**）。
> 共享語料上兩模型各走一遍，並排兩張判定表＝對比證據本身。

### 2.1 現行不一致的三個源頭（FACT，P-S9）

REV3 之後系統同時含：(i) **per-load 契約綁定**（REV3 §3，正確且為本刀
Model B 第一根柱）；(ii) **窗級 FLOW**（REV3 §4.1）；(iii) **全域 OBS 析取
＋一列一步**（REV3 §4.1/§4.2 第 4 行/§4.4）——(iii) 與 (i)(ii) 不同構：
偵測逐載入分列、宣告逐載入定版、證據逐窗量詞，唯獨「做過沒有」這一路
把窗抹平。§4.3 s2 列正是縫合處：全域濾網把**窗內證據完整**的 Skipped
宣告壓零（「他次做過」蓋掉「此次流過未做」）。

### 2.2 兩模型定義

- **Model A（run 級）**：`OBS_run(S) := ∃ 事件 e ∈ run：語法行(S) 命中 e`；
  步驟在任何處觀察到即算完成；偏差每列至多一個 run 級判定；窗只服務
  sha-pin（Detected 面），不重審缺席命題。
- **Model B（視窗級）**：每次載入 L_k 開窗 W_k（REV3 §4.1 定義照用），
  **所有偏差命題逐 (row, W_k) 求值**，宣告域＝contract(sha(L_k))；窗是
  唯一審判座標，run 只是窗的容器。

### 2.3 七軸全對比表

| 軸 | Model A（run 級） | Model B（視窗級） | 判 |
|---|---|---|---|
| 重複載入（同 sha ×3） | 天然單列；但「每次執行」語義丟失——第 1、3 次跳過、第 2 次做了 ⇒ 零列（存在蓋過歷程） | 逐窗判定＋**併發列律**（§2.5）：一行、sources=[W1,W3]、UI「3 次執行中 2 次未觀察到執行」 | B 保留事實，A 抹平；重複問題由併表律解，非缺陷 |
| 不同 SHA（v1≠v2） | 契約取「最新版」＝REV3 §3.2 已證**證據消失**（v1 偏差被覆蓋）；取「並集＋出處」則每列的「在此版下算不算做過」又必須引用該版適用時段＝**窗在實作裡自行復活的** | 行集逐版、審判逐窗——REV3 F-C「不得回溯」裁決的直譯 | A 若要誠實存 per-load SHA，只剩「並集＋出處」一支，而那支落地即 B——**A 無獨立穩定形態**（這是對「如何在不跨版誤判下存活」的正面回答：存活不了，除非變成 B） |
| Skipped | 需 FLOW，而 FLOW 的「宣告序其後被觀察」不錨窗→跨執行借證據（REV3 §4.3 假陽性形）或加全域濾網（真陽性被壓）——兩敗 | `FLOW_W(S)` 量詞全在窗內（owner F-D 逐字「跨窗事件不是此處 flow 的證據」）；濾網不再需要 | B |
| Missing | 完結涵蓋是 run 級（§1 全域支），對「最後一次重載之後才結束的尾窗」語義正好；對**非尾窗**的尾部未執行步驟則無「該窗收口」載體 | 尾窗：COMPLETE_COVER ∧ ¬FLOW_W；**非尾窗**尾部：重載事件只定位不證收口→`not_observed`（「此窗之後有重載，窗尾未見完結宣告」） | 平手偏 B：兩者都不得跨窗猜收口；B 把不可判**如實標**在窗粒度 |
| Out-of-Order | 需為每個步驟選**代表 occurrence**（first? last? 全域序如何配對？）——§2.4 語料 CR-4 中 first 規則與 last 規則給**相反判定**（A,C 對）：無決定性律可選而不成為偽規則 | 對兒（S,T）只在**同窗**配對，兩端 OBS_W 齊即判——無代表列問題 | B（A 在此軸**不可決定性修復**） |
| Modified | CC 按 occurrence 局部即可（產物×宣稱衝突本就錨在事件上）——但「步驟被觀察」要挑哪次的實據？同產物兩寫（一次乾淨一次衝突）全域讀法互相抵銷 | 逐 occurrence、出處=(window, sha)——衝突證據零抵銷 | B |
| Verification binding | occurrence×token 綁定若全 run 池化：`pytest /out/a.md` 可綁進**另一次執行**的產物——正是「永不猜」紅線 | REV2 §3.2 現行律已是逐窗（token∧窗包含）——A 若池化即**回退**已裁法律 | B（且 B＝現行已裁形態的連貫化） |

### 2.4 共享語料 CR-4（同一事件流，兩張判定表並排）

```
v1 = {A≺B≺C≺D}（sha s1）    v2 = {A≺C≺D≺E}（sha s2）  # B 刪、E 增：行集因版而異
seq  事件
 1   tool_call skill_view{name:X}      ← L1（sha s1）    W1=[1,5)
 2   step-C 語法命中                    (W1)
 3   step-A 語法命中                    (W1)             ← A≺C 宣告序違反
 5   tool_call skill_view{name:X}      ← L2（sha s1）    W2=[5,11) 重複載入同版
 6   step-A 命中  7  step-B 命中  8  step-C 命中  9  step-D 命中（W2 全淨執行）
11   tool_call skill_view{name:X}      ← L3（sha s2）    W3=[11,∞)
12   step-A 命中
13   step-D 命中 ∧ 落地產物形態與 v2 宣稱相左（W3）
15   run_status done（正面完成證據齊）
```

| 斷言列 | **Model A 判定**（run 級；契約＝並集＋出處；代表 occurrence＝first-observed） | **Model B 判定**（視窗級；§2.5 併表律後的最終列） |
|---|---|---|
| A | 無列（OBS） | 無列（三窗皆 OBS_W） |
| B | 無列（OBS@7 全域存在） | **Skipped(B)** @v1，sources=[W1]（證據 s3 命中@2∈W1；W2 的 OBS 是**另一列來源的反證**，呈現掛「第 2 次執行已觀察」） |
| C | Out-of-Order(A,C) **判定不安定**：first 代表（A@3 vs C@2）→ 違；若規則改 last 代表（A@12 vs C@8）→ 不違——同一語料兩讀相反，A 需外加任取律才有輸出＝偽規則 | **Out-of-Order(A,C)** @v1，sources=[W1]（兩端命中同窗、窗內序違）；W2 對兒（6,8）淨；W3（v2）C 未被觀察→見下行 |
| C @v2 | （並集下 C 全域 OBS→無列） | **Skipped(C)** @v2，sources=[W3]（D@13∈W3 流過 C）——**跨版行集各自求值** |
| D | 無缺席列（OBS@9）；Modified：D 兩寫，@13 衝突被 @9 乾淨寫**全域抵銷**→無列（或看衝突軸取末次——又一處任取） | W1：¬OBS_W1(D) ∧ ¬FLOW_W1(D) ∧ W1 非尾窗 ∧ 無 ledger → **無列**＋「窗尾未見完結宣告」；W2 OBS；**Modified(D)** @v2 sources=[W3]（逐 occurrence 實據，零抵銷） |
| E | Missing(E) @v2（全域 ¬OBS ∧ done ∧ ¬FLOW） | Missing(E) @v2，sources=[W3]（尾窗 ∧ COMPLETE_COVER ∧ ¬FLOW_W3）——**與 A 同判**（本軸無差） |
| 驗證列 | 綁定池＝全 run occurrence（跨窗 token 撞車即誤綁風險） | 綁定池＝窗內（現行律），出處 (window, sha) |

**並排表結論（即對比證據）**：A 在 B、C@v2、Out-of-Order、Modified 四軸
**丟失或不安定**，全因把「做過一次」當成「每次都做了」；B 在重複載入軸
付出「列數膨脹」風險，由 §2.5 兩律封死。

### 2.5 推薦：**Model B（視窗級）**，配兩條結構律（明確單一模型，零混合）

1. **併發列律（coalescing law）**：deviation **列身分** ＝
   `(skill_id, assertion_row_key, kind)`。同一身分在多窗各自發火 ⇒
   **恰一列**，窗證據併入 `sources[]`（見 §2.6 schema）——「同一步驟
   在 3 個窗未執行」**不是 3 列，是 1 列 3 源**。同一 assertion_row_key
   在不同窗發出**不同 kind**（例：Skipped@W1＋Modified@W3）⇒ 兩列
   （kind 列於身分＝每列答一個契約問題，REV2 §1.2 正交律在窗粒度之延伸）。
2. **空窗抑制律（inert-window law）**：`attempted(W_k) := W_k 內 ≥1 條
   語法行命中`。零命中之窗（重載只為重讀契約、context 續跑等）不發
   **任何**缺席型列（Missing/Skipped），只在呈現面標「窗未見執行跡象」
   ——機械判據（命中計數），零意圖推測；無此律則重複載入把同一欠債
   乘以「重載次數」＝簡令點名的 3 列問題之另一形。
3. **Out-of-Order 同窗律**（自 §2.3 軸 5）：序對（S,T）之兩端命中必須
   同屬一窗；跨窗配對**永不發火**（A@3→C@2 型假陽性與真陽性在 run 級
   不可分）。

**呈現律（UI 收斂，PROPOSAL）**：列收合態顯示「步驟 B：N 次執行中 M 次
未觀察到執行（Skipped）」＋逐源展開（窗號、契約版 sha、證據事件連結）；
同一步驟名跨版並排（§2.6 比較律），永不分身成重複列、也永不默默取或。

### 2.6 contract_version×window 複源歸屬——schema 解答

```
deviation := {
  skill_id, kind ∈ 五型錄, assertion_row_key,
  contract_versions : [ {sha, load_ordinal} ]     # = ⋃(sources.contract_sha) 導出，非手填
  sources : [ { window: {load_ordinal, seq_lo, seq_hi}, contract_sha,
                evidence: [ {event_id, seq, raw_ref} ] } ]   # 一源＝一窗之發火證據
  strength, sub_state?, not_observed_context? }
```

- **一條列引用 N 窗 2 版**如何可能：`assertion_row_key` 在步面
  ＝**條目規範化文本鍵**（lowercase、空白折疊、剝 markdown 裝飾——純
  字面常式，**非 ordinal**：v1 的第 2 條與 v2 的第 2 條若文本不同即
  不同步驟，見比較律）。步驟 X 在 s1 版與 s2 版**文本相同**且兩窗各自
  發火 ⇒ 一列、sources 兩條、contract_versions 兩值。文本不同 ⇒ 兩列
  （它們是**兩個不同宣稱**，合併即虛構）。
- **比較律**：跨版「同一步驟」只由規範化文本判，ordinal 不參與；
  比較結果**只影響併表**，不影響判定（每源仍逐窗逐版各自求值）。
- **artifact 面** row_key＝宣告路徑 token；**verify 面** row_key＝
  check_ref（綁定另含 (V,A) 坐標，§4.2）；**order 面** row_key＝
  (sha, S≺T 對)（序對天然 version-local——兩版宣告的同名序對是兩個
  規則，永不合併）。
- additive：`sources[]`/`window` 新欄，缺席＝未細分前語義（REV2 sub_state
  同款慣例）；`observed_evidence` 保留為 ⋃sources.evidence 之便利投影
  （舊讀者零動）。

### 2.7 對 REV3 兩處之取代如實登記（本刀最重要改判）

REV3 §4.2 表第 4 行與 §4.3 s2 列的「全域 OBS 濾網⇒零列」讀法**作廢**：
CR-4 之 B 列即同形——REV4 判 **Skipped(B)@W1 一列**（宣稱「此次執行流過
B 而過」有 W1 內完整正面證據），W2 的執行是**另一命題**（存在式），由
呈現律並排，不得反向蓋消。owner F-D 令「互不借用證據」在 REV4 下**更嚴**
地成立：REV3 靠借「他窗已做」來**免罪**，REV4 讓每列的**定罪證據**與
**免罪證據**都住在自己的窗裡。REV3 §4.4 DECIDE_absence 由 §1.3/§2.5 聯手
重述（完結支換 COMPLETE_COVER，缺席命題逐窗，全域支只餘 ENDED 判定的
run 級終態事件本身）。

---

## §3 [ISSUE 3 / F-E] 封閉三類機械分類器（無 LLM、無語義、無動詞表）

> owner ISSUE 3 要點：REV3 Notes 與 Changelog 的處置不一致。成**可驗的
> 三類 taxonomy**：(i) 清楚程序性清單 (ii) 不確定 (iii) 清楚非程序性。
> 必須處理：`## Steps (sample output)` 標題陷阱、Changelog、Notes、排名
> 選項、配置例、多個候選清單。**禁 LLM/語義/動詞猜測**——規則須機械可判
> （結構/位置/同胞脈絡：標題關鍵詞集＋清單在節內位置＋fenced-code 包含），
> 以兩隻自建 skill 真形＋owner 點名的 trap 例佐證。不確定→
> `steps: not_established` 面，永不選邊或串接清單。

### 3.1 REV3 不一致的確認（FACT，P-S10）

REV3 §5.3：`## Changelog` 1..8 ⇒「非步：連 step 候選都不發」；`## Notes`
1..5 ⇒「ambiguous：登記候選＋not_established」。兩者同為「非命中標題下
的編號清單」，結構判據全同——差別只能是「changelog 一看就不是步驟」
＝**語義判斷**，正犯自家「parser 不猜」律。修復方向不是把兩者拉回同一
機械檔次（如一律候選或一律零候選），而是把「清楚非程序性」給出**機械
判據**：命名慣例本身（Changelog/Release Notes 是文檔世界的路標詞）——
用**封閉排除字集**承載，加詞＝契約事件，與 REV3 命中集的閉集紀律對稱。

### 3.2 分類器正身（PROPOSAL，全部機械可判）

對 SKILL.md（tool_result raw 全文）中每一條**候選有序清單**
（≥2 條目、行首 `^\d+[.)] `、**位於任何 fenced code block 之外**、
直接宿主為 H2/H3 標題）依序求值：

```
命中集 IN  = { steps, workflow, procedure, process, playbook, loop, cycle,
              步驟, 流程, 程序, 循環, 手順 }          # REV3 原集，逐字不動
排除集 OUT = { changelog, release notes, version history, changes,
              configuration, config, settings,
              變更記錄, 版本記錄, 日誌, 設定, 配置 }   # 新封閉集；加詞＝契約事件
限定封鎖集 Q = { sample, output, example, demo, screenshot,
              範例, 樣本, 輸出, 示例 }                 # 新封閉集
H_core   := 標題文本剝去括號內全部定語後 lower/trim
H_qual   := 被剝去的定語文本（可空）

R1  H_core 命中 OUT（子串）            → class (iii) 清楚非程序性：零候選、零登記
R2  H_core 命中 IN 且 H_qual 零命中 Q  → class (i)  程序性：declared steps
R3  其餘（未命中任一集，或命中 IN 但 H_qual 撞 Q）→ class (ii) 不確定：
    登記 candidate（標題、行區間、條數、sha）＋該清單不入 steps
```

彙總律（結構完備）：class (i) 清單**恰一** ⇒ `steps: established`（行集
＝該清單）；class (i) ≥2 ⇒ `not_established` ＋全部候選如實掛出處，
**永不串接**（REV3 §5.3 多候選行逐字沿用）；class (i) =0 ∧ class (ii) ≥1
⇒ `not_established` ＋ candidates[]；三類全空 ⇒ 無步宣稱（M1 座標系缺失，
照常不發偏差）。class (ii) 與 class (i) 並存時：steps 由 (i) 定案，
(ii) 清單仍入 candidates[] 供呈現（「另有 N 條形似清單未採」）。

### 3.3 必處理形 × 真形對照（BEFORE/AFTER）

| 語料形 | BEFORE（REV3） | AFTER（本刀） | 機械軌跡 |
|---|---|---|---|
| workspace-cleanup「## Procedure」1..6 | steps ✓ | class (i) steps ✓ | IN 精確命中，無定語 |
| leetcode-coaching「## 教學循環（這是他的固定模式，逐題照走）」1..6 | steps ✓ | class (i) steps ✓ | H_core「教學循環」子串命中「循環」；H_qual 零命中 Q——**真 skill 不受定語規則誤傷**（P-S10） |
| `## Steps (sample output)`（owner 點名 trap） | REV3 未表（H_core 命中即 steps） | class (ii) → not_established＋candidate | IN 命中但 H_qual「sample output」撞 Q |
| `## Changelog` 1..8 | 非步、零候選（判據＝語義） | class (iii) 非步、零候選（判據＝OUT） | **同結果，不同法**——判據機械化 |
| `## Notes` 1..5 | 候選＋not_established | class (ii) 候選＋not_established | 兩集皆 miss——與 Changelog 的分別**由字集載體明說**，不再靠「看樣子」 |
| `## 排名選項` 1..3 / `## Options` 1..3 | 非步（語義） | class (ii) 候選＋not_established | 結構無路標者一律 honest-uncertain，寧登記不否定 |
| 配置例（fence 內 `1) … 2)`） | fence 內不算（REV3 規則 5） | 同（R0 結構前置） | 包含判據在分類器之前 |
| `## Configuration` 下編號直列 | 非步（語義） | class (iii) | OUT 命中 |
| 兩個 step-shaped 小節（`## Steps`＋`## Workflow`） | not_established＋兩候選 | class (i)×2 → not_established＋全候選（**彙總律重述，同判**） | 計數律 |
| IN 命中但條目全名詞短語（`## Loop` 1..3） | steps（結構即宣告） | class (i) steps（**同判**：不抽不猜對稱律，品質不判） | — |

### 3.4 可驗性

三集合皆**封閉字面集**（本檔成文＝契約文字；改集＝契約事件），判定的
全部輸入＝(標題字串, 清單行首形, fence 包含, 清單宿主)——四樣皆字面，
零語義零 LLM 零動詞表（動詞表被 P-S5/P-S10 雙重否決：leetcode-coaching
6 條裡 2 條敘述開頭屬合法程序，逐條動詞探測必誤判）。負控制測腿
TC-18a..e（§6）：五 fixture（procedural／Notes-ambiguous／multi-list／
changelog-only／**trap-`## Steps (sample output)`**）各自的 class、
candidates 數、deviations 數全列於期望欄。

---

## §4 [ISSUE 4 / F-B] S1..S4 owner 基線為法律本文：完備分割證明

> owner ISSUE 4 要點：S1「有 occurrence 不可歸屬」與 S2「零 runner 呼叫」
> 的邊界重定——採 owner 給定基線**作為要驗證的法律**（非要重新解釋的）：
> S1＝occurrence 存在但不可歸屬產物；S2＝宣告了驗證項、完整掃描、零
> runner occurrence；S3＝可歸屬 occurrence、無可辨識結果；S4＝可歸屬
> occurrence、結果 FAIL。產出互斥性證明（每事件情境落 ≤1 類）＋混合
> occurrence 負控制（同 corpus 有可歸屬＋不可歸屬→**逐產物**判定）。
> G 表在此基上重推。

### 4.1 形式化（坐標 = (V, A)，per-artifact；全以既有欄定義）

```
R(V)      := V 之 runner 語法於掃描域（SCAN 完備）之全部呼叫 occurrence
BOUND(A)  := { O ∈ R(V) : bound(O,A) }        # §3.2 token 綁定律，窗內（§2 純 B 後自然逐窗）
QUALLESS(O) := verdict(O)=None ∨ carriers(O)=[] ∨ (completed ∧ 零註冊 grammar 摘要命中)   # REV3 §2.2 逐字沿用
S0 存在⇔ ∃O∈BOUND(A): verdict=passed
S4 存在⇔ ∃O∈BOUND(A): verdict=failed
S3 存在⇔ BOUND≠∅ ∧ ¬S4 ∧ ∀O∈BOUND: QUALLESS(O)
S1 存在⇔ R≠∅ ∧ BOUND(A)=∅
S2 存在⇔ R=∅        （∧ DET(V) ∧ SCAN）
```

### 4.2 互斥性證明（優先鏈）

每 (V,A) 坐標以鏈 **S0 ▸ S4 ▸ S3 ▸ S1 ▸ S2** 求值，落點唯一：

- S0∧S4 可同真（一綠一紅）→ 鏈取 S0：有合格答覆即住 Verified 面，
  fail 由驗證平面 status:failed **如實並呈**（S0 是平面歸屬不是否證）；
- S4∧S3 同真（一紅一無結果）→ 取 S4：域已「with an answer」，紅就是
  紅，缺席的只是通過——再發 Unverified＝同事實雙列（REV2 §1.5 唯一性
  鏡像）；
- S3∧S1 由 BOUND 空/非空排中；S1∧S2 由 R 空/非空排中；S2 為全鏈末項
  ＝ R 空之唯一定義。四類＋S0 對 (R, BOUND, verdict) 之所有指派**完備**
  （R 空→S2；R 非空∧BOUND 空→S1；BOUND 非空→S0/S4/S3 三岔）。∎
  每情境恰落一類 ⇒ 互斥且完備。**deviations[] 發火 ⇔ S2∨S3**（REV3
  放置裁決逐字沿用：S0→Verified 面、S1→`verification_state: unbound`、
  S4→`verification_state: failed`）。

### 4.3 混合 occurrence 負控制（可重跑，期望輸出）

| # | 語料（單 run，契約 V 綁 A） | 期望（逐產物判定） |
|---|---|---|
| TC-15a | `pytest`（綁 A）verdict=failed | S4：verification_state=failed；deviations 零列 |
| TC-15b | 一筆呼叫與 A token 交集全空、別無他筆 | S1：unbound；零列 |
| TC-15c | 一筆綁 A 無結果（QUALLESS）＋一筆不可歸屬 | **(V,A)=S3**→ Unverified[no_result] 一列；不可歸屬那筆**如實上欄不連坐**（S1 判準被 BOUND≠∅ 擋下） |
| TC-15d | 一筆綁 A passed ＋一筆綁 A failed | (V,A)=S0：Verified＋驗證平面 failed 並呈；deviations 零列（鏈優先序機械驗證） |
| TC-15e | 同一 V 綁 A 與 A′ 兩產物：A 面 passed、A′ 面零綁定呼叫 | **逐產物兩判定**：(V,A)=S0、(V,A′)=S1——owner 基線 per-artifact 語義之正控制 |
| TC-15f | 零呼叫（R=∅）∧宣告 V | S2：Unverified[not_executed] 一列 |
| TC-15g | 同 15a ∧ 刪 ¬FAILATTR 排除子之 mutant | 15a/15d 臂紅（REV3 TC-15 mutant 沿用） |

### 4.4 G 表重推結果

[G6′]（REV3 §2.3）在此基上**形不變、義加嚴**：發火式
`(OBS(S)∨ART(A)) ∧ DET(V) ∧ SCAN ∧ ¬VPASS ∧ ¬FAILATTR ∧ ¬UNATTR ∧ [零呼叫→S2 | 全 QUALLESS→S3]`
中三謂詞現為 §4.1 之 per-artifact 定義（UNATTR(V)→BOUND(A)=∅ 寫法，
修 REV3 把 S1 定義在 V 全域、呈現卻掛 (V,A) 的坐標滑移）。**PROPOSAL**：
此為回位非新律——REV3 §2.3 a–f 六行情境表全部同解（f 行「FAILATTR 存在
量詞優先」＝§4.2 鏈之 S4▸S3 支重述）。

---

## §5 [ISSUE 5] 常態事項

### 5.1 (a) F-F／TC-19：改標 **blocked-on-carrier / follow-up**

方向（REV3 §6 互不升格律兩條否定規則）**接受**；但 foreign **run-declared**
條目的承載在碼內**不存在**（FACT P-S11：`interpretation.py:26` declared
映射只走 `dataset_id`；`ingest.py:111` 單檔段形，無 run 目；`[skill]` 段
本身屬 BASE §C.3 PROPOSAL 未實裝）。故 **TC-19 自本檔起標
`blocked-on-carrier`**：其 fake run-declared 臂在 P1-刀1 落 `[skill]` 段
＋run 目載體（或 owner 改採細分另案）**之前不可執行**，任何「已可驗」
表述一律撤除；§6.2 法律條文照樣成文先行（法律先於載體是本倉慣例）。
源碼掃描釘（declared→detected、dataset→run 兩邊）屬刀 1 實裝件，登記為
follow-up。

### 5.2 (b) X7：standing note 更新——**owner 傾向＝候補 A（proposal 待準）**

依令登載：owner 於本輪表明**傾向 A**（超集投影：規則求值發**全量**
occurrence 列、可追溯；legacy tdd 欄＝`π_groupmax` 純投影函式之像），
其理據＝**證據保存**（REV2 §5.4 錯誤代償不對稱：選錯 A＝UI 噪音、列俱在
事手可撿；選錯 B＝中間列**不曾存在**、不可事後）——與本刀 §2.3「A 制
丟證據」指陳同軸（視窗問題上證據保存指向 B，X7 問題上指向 A：**同一
原則，兩個正交軸**，非矛盾）。本刀把此**作為待準之建議答案**入 standing
note：**決定仍 open**，截止日 P1-刀3 開工前；準則 REV2 §5.1/§5.3 規格即
實裝藍圖，TC-12 參數腿按 A 臂定釘（2 列 ∧ π 單列）。

### 5.3 既有 standing rulings 複登（不重開）

kanban＝靜默註冊（F-7）；定位句＝期末換裝（F-8）；RE-PIN 五腿集＝
owner-pending——三條 REV3 §8.1 原樣，本刀零變動。

---

## §6 測試矩陣增補/改判（續 REV3 §7）

| # | 腿 | 狀態 | 斷言 |
|---|---|---|---|
| TC-14a..e | crash-partial 族 | **重制**（取代 REV3 TC-14/14b 兩腿） | §1.4 期望欄逐字 |
| TC-15a..g | 驗證分割族 | 重制（取代 REV3 TC-15） | §4.3 期望欄逐字（含 per-artifact 兩判定腿） |
| TC-16 | mid-run-version-bump | 保留＋加嚴 | CR-4 全形入 fake 表；兩版行集各自求值、Detected 漂移列如實 |
| TC-17 | interleaved-windows | **重寫**（取代 REV3 版） | 語料 CR-4：B 列**恰一列** Skipped@W1 sources=[W1]（非零列）；mutant（FLOW 去窗量詞）紅；空窗抑制臂：W2 換成零命中重載 → 全窗零缺席列 |
| TC-18a..e | 分類器五形 | +1 腿（trap 形） | §3.3/§3.4：class、candidates、deviations 三元組逐 fixture 期望值全列 |
| TC-20（新） | coalescing 正控制 | 同版重載 ×3、步驟 U 僅 W2 執行、W1/W3 各有流過證據 | **一列** sources=2；UI 計數「3 中 2」；mutant（無併表律）⇒ 3 列紅 |
| TC-21（新） | 跨版同名比較律 | v1/v2 同 ordinal 文本不同、兩窗各發火 | **兩列**（row_key 不同）；若文本同 → 一列 contract_versions=2 |
| TC-19 | cross-runtime-declared | **blocked-on-carrier**（§5.1） | 現行不可跑；載體刀後按 REV3 文執行 |
| 原 REV2/REV3 其餘腿 | — | 有效 | TC-2 讀 §4；TC-9 讀純 B（濾網撤除後以 sources 並排讀） |

---

## §7 契約/schema delta 摘要（對 REV3 §9 之 additive）

- deviation 列：`sources[]`（§2.6）、`contract_versions` 由 sources 導出；
  `window` 單值欄**廢止**（REV3 §9 加回來源），併入 sources.window。
- `COMPLETE_COVER` 入 DECIDE 文字（取代 DONE_OK 命名；law 內容見 §1.2）。
- 三集合 IN/OUT/Q（§3.2）＋彙總律入解析器契約節（§C.6 延伸）。
- 驗證面：§4.1 定義集替換 REV3 §2.2 謂詞文字（per-artifact 坐標成文）。
- 其餘面（型錄五名、三態欄、Detected 逐載入、raw sha）零變動。

## §8 未決/等待清單（本刀後）

1. X7：**待 owner 準 A**（§5.2 standing note）。
2. RE-PIN 五腿集：owner-pending（零變動）。
3. `sources[]`/`window` schema 形＋併表/比較律：本刀 PROPOSAL 呈裁。
4. `[skill]` 段粒度：沿帳 non-blocking（REV3 §8.2）＋§5.1 blocked-on-carrier 登記。

## 附：本刀 diff 名冊（全 docs）

| 檔 | 動作 |
|---|---|
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration-rev4.md` | 新增（本檔） |
| `docs/evidence/v011-migration/rev4/probes.txt` | 新增（P-S7..P-S12 實跑轉錄） |
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration.md`（BASE） | **僅加一行取代指針**（house pattern） |
| `…-rev2.md` | **僅加指針一行**（指向 REV4，原 REV3 指針行不觸） |
| `…-rev3.md` | **僅加一行取代指針**（本刀取代範圍見 §0.1） |
| `docs/ROADMAP.md`、`contracts/*`、`argus/**`、`web/**`、`collector/**`、`tests/**`、`docs/evidence/v011-positioning/*`、`docs/evidence/v011-migration/{probes.txt,rev2/,rev3/}` | **零觸碰** |

— 本刀：DESIGN ONLY；探針全唯讀 throwaway（golden harness 跑 /tmp、
skill 檔經 skill_view 只讀）；registers 由 controller 於 owner 審畢後
結算；全部判定 **PROPOSAL 待 owner 裁**（F-A/F-B 屬回位既有裁決之
措辭與邊界修復，F-C×F-D 之 Model B 為**結構裁決呈請**——REV3 混合態
斂為單一模型）。
