# Argus v0.0.11 — 實作分解刀（IMPLEMENTATION-PREP，2026-12-08，PLAN ONLY＝零代碼）

Status：**實作準備刀**。owner 12/08 gate 1 逐字 force：「**REV5 原則上通過、
進入實作準備**」＋**四條約束 Limits**（本檔全文服從，逐條落點見各節標註）：

- **[LIMIT-1]** Ledger completion 永不發 Missing——coverage-mapping 契約
  amendment 落地前，該臂**全域 not_observed（dark by law）**；「點亮」＝
  **獨立未來刀**，明文在 Phase-1 範圍**之外**（§4），父依賴＝mapping 契約。
- **[LIMIT-2]** Model B 實作**必須以 sources[]＋window schema 先成文**——
  **schema 刀（A0）先於任何 Model B 開發刀**；語意在 A0 凍結為契約文字
  草稿（owner 可見），開發刀**零發明的語意**。
- **[LIMIT-3]** CJK 反例**維持 UNVERIFIED**——任何刀/報告**不得宣稱
  F-E fully verified**；含一條**早期、廉價、設計級 CJK 探針任務（A1p）**，
  其失敗形態＝分類器修正案（另刀）；驗收措辭四處統一定為
  「**verified for Latin word-boundary corpus; CJK pending**」。
- **[LIMIT-4]** X7＋RE-PIN（5 腿）＝**OWNER-PENDING**——任何計劃刀**不得
  納入其範圍或自我批准**；凡開發刀會需要 X7 答案處（rev3 §7 比對表：
  **唯 D1-flaky Out-of-Order 腿**；原截止日＝P1-刀3），**如實開叉點、
  在『X7 unapproved』前提下規劃**——該子腿擱置於叉後（A4f）或以閘門
  分段，不偷選邊。

標記紀律：**FACT**＝本盤 file:line 或既有設計刀已實跑探針；**PROPOSAL**＝
本刀建議待 owner 裁；**UNVERIFIED**＝本沙箱不可達。本檔自身＝docs-only
（git diff 零代碼、零 contract 套用）。輸入：REV5 全文（現行 BASE，
`plans/2026-12-08-argus-pivot-migration-rev5.md`，tip `3ad4f39`）＋REV4
（§2.5/§2.6 結構律與 sources[] schema 正身）＋REV3（法律本文：§4.1 視窗
定義、§4.4 DECIDE_absence）＋BASE §D（去留表 E-1/E-2/E-3、D.1 四刀草圖、
E.2 RE-PIN 計畫）＋放置研究 §7（Phase-1 六候選≈4 刀）＋現碼回查
（`argus/backend/query.py:545-556` 註冊閘 FACT、`argus/steps.py:1108-1160`
legacy tdd 鏈 FACT、`argus/profiles/__init__.py:92-110` 六段 `_ROW_SLOTS`
FACT、`argus/backend/interpretation.py:225` declared↔registered 收緊閘
FACT、`contracts/semantic-pipeline.md:515` §18 grammar_scoped 條文 FACT、
`collector/mapper.py:12-14` excerpt 200/400 截斷 FACT）。

基線（本刀新規實跑 @ tip `3ad4f39`，§5）：golden **44/44** aggregate
`040c9591ea14…`（與 REV5/REV4/REV3/BASE 同值＝零漂移）、對稱套件 **14
passed**、全盤 pytest **1235 passed + 1 skipped**、web **vitest 1003
passed (40 files)**（本刀實跑確認）。

## 0. 結論先行

1. **七把開發刀＋一條探針任務**：A0（schema 法－LIMIT-2 父刀）→
   A1（skill_def 面－註冊閘移除的正身刀）∥ A1p（CJK 探針－LIMIT-3）→
   A2（F-E 分類器）→ A3（deviation 讀取面引擎，ledger 臂 dark）→
   A4（E-1 sequences 泛化，X7 叉點在此）→ A5（呈現面）→ A6（Q-P6 期末
   閘）。**對映 BASE D.1**：P1-刀1＝A1、P1-刀2＝A3、P1-刀3＝A4、
   P1-刀4＝A2＋A5＋A6 之分形；A0 為 LIMIT-2 新生、A1p 為 LIMIT-3 新生。
2. **最重要的如實登記（對 BASE D.1 的偏離，非偷渡）**：BASE D.1 把
   「famA/famC 腿 **RE-PIN 表落檔**」寫進 P1-刀1 的**閘**——但 RE-PIN 在
   LIMIT-4 下＝owner-pending、任何刀不得納入範圍。故本分解將
   `skill_contracts[]`/`deviations[]` 兩條新 wire 鍵一律設計為
   **dark-by-default（預設鍵缺席）**：鐵律 2/缺席律（無載體 run 鍵整個
   不出現）＋**顯形旗標預設 off** 雙重保證 golden 44/44 在 A1..A6 全程
   **逐位元組可證不動**；「翻旗＋re-pin 表」獨立成未來刀 **Z-R**（§4）。
   此為 LIMIT-4 對排程的**實質改寫**，非措辭。
3. **X7 唯一觸點**：A4 的 Out-of-Order **D1-flaky 腿**（同群
   `fail→修→綠1→又壞→修→綠2` 之多 green 投影）需要「超集投影 vs
   `b_scope`」答案（rev3 §7 對比表 FACT）。本计划在 **X7 unapproved**
   前提下：A4 交付決定性腿（同窗對照、require-miss 降解、forbid 零列）
   ＋legacy tdd 欄**逐位元組等值**釘書（X1 雙面釘）；flaky 子腿**擱於
   叉後**＝A4f（§4），A4 閘內含「X7 兩臂皆未實裝」的源碼掃描釘。
4. **零意外紅線全部沿用**：events/storage/normalizer 零 diff（A1 collector
   raw 探針若中→additive 修復單獨登記）、推論平面關門、kanban host DB
   不直連、反推論紅線（§18）不動。

---

## §1 刀表（七刀＋一探針任務）

> 閘門記法：**G-golden**＝golden 44/44（`docs/evidence/v010-m2/
> golden_wire.py`＋`GOLDEN.sha256`，經 `tests/test_v010_m2_port.py`）
> aggregate 仍 `040c9591…`；**G-board**＝pytest 全盤既有 1235+1 零回退
> （新增測試＝宣告性 delta 數）；**G-sym**＝對稱套件 14 腿原結果
> （fakeflow/fake-runtime，接縫仍成立的回歸證明）；**G-vitest**＝web
> 1003 腿零回退；**G-nobranch**＝零核心分支 grep（見 §3 逐刀命令形）；
> **G-gate**＝dark-gate 實證（旗標 off 狀態跑 G-golden 逐位元組同值）。

| # | A0 |
|---|---|
| 刀名 | **Schema 法刀**（LIMIT-2 父刀；docs/contracts-text only，零代碼） |
| 目標 | 把 REV4 §2.6 `sources[]`/`window {load_ordinal,seq_lo,seq_hi}`/deviation 列形（含 REV5 §2.1 `COMPLETE_COVER(S,W)`、§1.2 四條件本文、§6 additive 欄）**凍結為契約文字草稿**，owner 可見呈裁；§22 skill 執行法 append 同刀入冊（含 E-2 法律文字轉入——去留表「改分類」的機械落點） |
| 範圍檔案 | `contracts/semantic-pipeline.md`（§22 append＋§15/§18 交叉引用行）、`contracts/argus.openapi.yaml`（**只有** optional read keys `skill_contracts[]`/`deviations[]` 之 schema 節；本刀 diff＝草稿，套用與否 owner 裁）、`docs/superpowers/plans/2026-12-08-argus-schema-spec.md`（新，語意正身） |
| 閘 | G-board（契約測試 `tests/test_contracts.py` 綠）；G-golden（零代碼→天然不動）；**無語意新增**自查：schema 檔每一句可回溯 REV4/REV5 節號（行內 cite） |
| 依賴 | 無（**必須先於 A3/A4**——LIMIT-2） |
| 可平行 | 否（排頭）；與 A1p 可同日 |
| 風險 | 低——純文字凍結；風險點＝把 PROPOSAL 誤寫成已准（防呆：檔頭標「contract-text draft，owner 批准前各開發刀依 REV5 本文實作，衝突以本檔為準」） |

| # | A1 |
|---|---|
| 刀名 | **skill_def 面刀**（＝BASE P1-刀1；**F-4 註冊閘移除的正身刀**） |
| 目標 | skill_view 事件對抽取＋raw sha-pin＋`[skill]` declared 段＋**profile-agnostic 載入掃描面**。註冊閘現狀 FACT：`query.py:549-551` methodology=None→(None,None)、:554-556 僅註冊指紋——**不註冊＝現行碼不偵測 skill_view**（rev2 §4.1 P-R3）。修正案（rev2 §4.1 PROPOSAL 照裝）：新掃描面判據＝`payload.name == "skill_view"` 閉集等值，**零正則/零指紋/零 profile 查詢**，與既有 methodology 閘**平行**（非拆除——遺留 rail 依 B.1 凍結原樣）。collector raw 載體探針先行（C.3 UNVERIFIED：`collector/mapper.py` excerpt 200/400 截斷 FACT——若 raw 全文未落盤→additive 修復併本刀單獨登記）。E-3 去留＝「保留、併刀」→ 本刀只做 wire 鍵 presence 面，grammar_scoped 代碼閘正身在 A3 |
| 範圍檔案 | `argus/backend/query.py`（平行新面）、`argus/skill_def.py`（新）、`argus/ingest.py`（declared.toml `[skill]` 段——run 目載體，解 rev4 §5.1 blocked-on-carrier）、`collector/mapper.py`（僅探針命中時 additive）、`contracts/argus.openapi.yaml`（套用 A0 草稿鍵）、`tests/test_v011_skilldef.py`（新） |
| 閘 | G-golden＋**G-gate**（`skill_contracts[]` 顯形旗標 off＝鍵缺席→famA/famC digest 逐位元組同值——RE-PIN **不在本刀範圍**，LIMIT-4）；G-board；G-sym；G-nobranch（新面零 `superpowers` 字面量、零指紋表查詢） |
| 依賴 | A0 |
| 可平行 | 與 A1p、A2（解析器本體）平行；A3 等它 |
| 風險 | 中——collector raw 探針若中，修復跨臂（live/歷史）須雙臂對稱釘；TC-19 run-declared 臂自本刀起脫離 blocked-on-carrier |

| # | A1p |
|---|---|
| 刀名 | **CJK 探針任務**（LIMIT-3；設計級、廉價、非產品刀——純 evidence 檔） |
| 目標 | 以真 CJK SKILL.md 語料（本環境 `leetcode-coaching` 等＋合成 CJK 變體族：同形詞、連寫混排、全形標點定語）跑 REV5 §3.2 規則探針（`rev5/classifier_probe.py` 擴腿），登記（i）已知真陽性零誤傷复核、（ii）**反例搜索**——找到誤判例即觸發「分類器修正案」Future knife **Z-C**（§4，有條件存在） |
| 範圍檔案 | `docs/evidence/v011-migration/impl/cjk_probe.py`＋`cjk_probe_output.txt`（throwaway、唯讀） |
| 閘 | 無代碼閘（零 diff 於 `argus/**`）；輸出契約＝一句話裁決行：`CJK: clean` 或 `CJK: counterexample found → Z-C required` |
| 依賴 | 無（**開工即跑，先於 A2 收刀**——A2 的「可平行」正以此為條件） |
| 可平行 | 是（全綠 lanes 之首） |
| 風險 | 無——失敗形態本身即產出（amendment 觸發器）；**本任務永不改變 LIMIT-3 措辭** |

| # | A2 |
|---|---|
| 刀名 | **F-E 分類器刀**（封閉三類機械解析器） |
| 目標 | SKILL.md raw 全文→結構抽取：frontmatter `name:`、編號清單候選、**R0..R5 詞界匹配**（REV5 §3.2：Latin 詞元全等／CJK 連字 substring／IN∧OUT→(ii)／Q 域擴至標題全文）、彙總律（(i)≥2→not_established 永不串接）、declared_steps 產物＋candidates[]。驗證提及 token 面（rev2 §4.2 階 3）。**驗收措辭（LIMIT-3 逐字）**：「verified for Latin word-boundary corpus; CJK pending」 |
| 範圍檔案 | `argus/skill_parser.py`（新）、`tests/test_v011_classifier.py`（TC-18 十三腿 pytest 化）、`tests/fixtures/skills/*`（新 fake 檔） |
| 閘 | G-board；G-golden（**天然不動**：分類器住模組層，尚無 wire 消費者——上屏在 A3/A5）；G-sym；G-nobranch（字集＝模組內封閉 tuple 常式，加詞＝契約事件 lint）；探針 `classifier_probe.py` 13/13 重跑綠＝共生控制 |
| 依賴 | 無（結構上與 A1 平行；若 A1p 觸發 Z-C 則本刀**等 Z-C**——叉點如實） |
| 可平行 | 是 |
| 風險 | 低中——字集凍結紀律靠 lint；A1p 反例＝唯一可升級路徑 |

| # | A3 |
|---|---|
| 刀名 | **deviation 讀取面引擎刀**（＝BASE P1-刀2；Model B 審判正身） |
| 目標 | declared×observed diff：窗機構（REV3 §4.1 `W_k=[rank(L_k),rank(L_{k+1}))` 落地）＋`OBS_W`/`FLOW_W` 同窗量詞＋**Missing 四條件合取**（REV5 §1.2：¬OBS_W∧DET∧SCAN∧COVER∧非自身載體）＋**形態 2（ledger）結構性 dark**（LIMIT-1：碼內**無** task_n→step 映射表、無 mapping 載體——`COMPLETION_COVER` 形態 2 支編碼為**常量假**，如實降 not_observed＋「無完結涵蓋」註記；**非** if-status 偷渡）＋Skipped/Unverified 型錄＋併發列律/空窗抑制律（REV4 §2.5）＋`sources[]` 複源（依 A0 schema，零新語意）＋驗證面三平面（REV5 §4：PLANE-1 鏈沿用、PLANE-2 occurrences[] 全列、PLANE-3 aggregate∈{passed,failed,mixed,no-result} 讀取期衍生——record 面零動，§11 discipline）＋E-3 grammar_scoped 代碼閘併入（去留表「保留、併刀」正身）。deviations[] 全住**讀取期 derive**，wire 鍵 presence 依顯形旗標 off |
| 範圍檔案 | `argus/deviations.py`（新）、`argus/windows.py`（新）、`argus/backend/query.py`（掛點）、`argus/steps.py`（derive 副帶）、`tests/test_v011_deviations.py` |
| 閘 | G-golden＋G-gate（旗標 off：famA/famC 逐位元組同值）；G-board；G-sym；G-nobranch；**LIMIT-1 源碼釘**：`grep -rn "task_n\|Task N" argus/deviations.py argus/windows.py` 命中＝零（或僅否定形註記）——mapping 不存在即無從借道 |
| 依賴 | A0（LIMIT-2 硬性）、A1、A2 |
| 可平行 | 否（臨界路徑主幹） |
| 風險 | 高——本刀＝全部結構律的會師點；TC-14b xfail 標記纪律（blocked-on-mapping 非 skipped-silently） |

| # | A4 |
|---|---|
| 刀名 | **sequences 引擎刀**（＝BASE P1-刀3；E-1 rev3 實作＋**legacy tdd 泛化**） |
| 目標 | E-1 語法引擎（EBNF＋C1-C10＋12/12 自檢 pytest 化 `test_v011_e1_grammar_selfcheck`）＋**X1 無第二引擎律**：`steps.py:1108-1160` 鏈律**退役為內建列 `fix-chain-builtin`**（rev2 §4.1 D1 行形），舊 tdd wire 欄＝引擎輸出經 **alias-map 投影**之像（rev3 裁決[2] 別名表凍結）→ 逐位元組等值。Out-of-Order＝同窗律（REV4 §2.5-3）；Modified＝forbid-作偽律；Skipped＝require-miss 降解律一般形。**X7 叉點（LIMIT-4 正身）**：唯 **D1-flaky 腿**（同群多 green 之投影/過濾差）需 owner 裁——本刀在 **X7 unapproved** 前提下交付：flaky 語料的發列行為**兩臂皆不實裝**（源碼釘：無 `b_scope` 鍵、無超集多列常量——`grep -rn "b_scope" argus/` 命中＝零），該子腿＝A4f（§4）。原截止日「P1-刀3 開工前」自此生效為**owner 催辦項**（§6） |
| 範圍檔案 | `argus/sequences.py`（新）、`argus/e1_grammar.ebnf`＋`grammar_examples.yaml`（入倉單一真相源）、`argus/steps.py`（鏈律→內建列改寫）、`tests/test_v011_e1_*.py` |
| 閘 | G-golden＋**X1 雙面釘**（golden 面全 cycle=none 探針 E＋`tests/test_v0071_verification.py:257-335` 四表綠）；G-board；G-sym；**自檢 12/12**；TC-5 Out-of-Order/Modified/Skipped 正負腿；flaky 腿**不存在於名冊**（叉後登記） |
| 依賴 | A3（型錄接引擎、窗座標已建）；A0 |
| 可平行 | 否 |
| 風險 | 高——退役 legacy 鏈＝digest 敏感區；緩衝＝投影純函式同 commit 雙面釘（X7-A 臂形態在 tdd 欄**本已被裁**，與 flaky 腿的 X7 未裁**正交**——如實區分，勿混稱「X7 已入碼」） |

| # | A5 |
|---|---|
| 刀名 | **呈現面刀**（RunDetail 新區塊＋Legacy 降格，前後端副帶） |
| 目標 | Step Timeline＋Deviation 區塊（鍵存在才渲染——dark 態＝現狀畫面**零像素變動**，可證：新元件對缺席鍵回退舊視圖）；三態三欄並列＋永不同欄律（BASE C.4①）；**AGG=mixed 禁整版全綠**（REV5 §4.1 律＋文案「部分通過（N passed / M failed）」）；failed occurrence 永不抵銷（PLANE-2 全列可見）；sources 展開（「N 次執行中 M 次」＋逐窗出處）；`SuperpowersWorkflow.tsx` methodology rail→**Legacy 摺疊**（純前端，B.9 DEMOTE 照裝） |
| 範圍檔案 | `web/src/components/SkillPlane.tsx`（新）、`web/src/components/DeviationBlock.tsx`（新）、`web/src/components/SuperpowersWorkflow.tsx`（降格改寫）、`web/src/api/*`、`web/tests/*` |
| 閘 | G-vitest（1003 零回退＋新增腿）；G-golden/G-board 天然不動（零後端 diff）；G-sym 不動；**dark 態快照腿**：旗標 off fixture 渲染＝改前快照逐像素同 |
| 依賴 | A0（欄形）、A3（deviations Shape 凍結後）；可先於 A3 完成 Timeline 舊鍵面——分段并行 |
| 可平行 | 部分（前端 lane，後端鍵凍結即動） |
| 風險 | 低——純 additive；風險點＝誤把 rail 刪除當降格（Q-P2 凍結≠刪除，B.1 證據律反彈） |

| # | A6 |
|---|---|
| 刀名 | **期末閘刀**（Q-P6＝BASE P1-刀4：零註冊可觀察端到端） |
| 目標 | ①**superpowers SDD 家族 contract 映射**（研究書 §7 前六列：sdd/executing-plans/verification-before-completion/tdd/writing-plans＋brainstorming——grammar rows 已在，純綁 step 座標＋SKILL_STEPS 43 行轉錄降 override 面）；②**generic 自建 skill 零註冊 fixture 全鏈路**（rev2 §4.3 正身：fake 自建 SKILL.md（零 profile/零 adapter/零 check_grammars 行）→真 normalizer→ingest→storage→RunDetail→**ASSERT-1..4**＋**GATE-DIFF 機械斷言**）；③shuffled-input 重放位元組同（TC-7）；④期末驗收清單落檔 |
| 範圍檔案 | `tests/test_v011_q_p6_e2e.py`（新）、`tests/fixtures/skills/fake-user-skill/`、`argus/profiles/superpowers.py`（僅 override 面降格註記）、`docs/evidence/v011-migration/impl/endgate.txt` |
| 閘 | **GATE-DIFF**：該 commit `git diff --name-only` 對 `argus/profiles/**`＋`argus/adapters/**` **恆空**（機械斷言非散文）；G-golden＋G-sym（14 腿**原結果**——反插件律 P-095 的回歸證明）；G-board；TC-2/TC-6 姊妹腿 |
| 依賴 | A1..A5 全部（期末閘語義） |
| 可平行 | 否（收刀位） |
| 風險 | 低中——前序刀如實則本刀只釘；GATE-DIFF 違例＝設計性失敗的信號，照實上呈不硬湊 |

**去留表落點複核（rev5/BASE §D.2 逐行）**：E-1→A4（設計沿用、排程升格）；
E-2→A0（改分類：法律文字轉入 §22 append）；E-3→A3（保留、併刀：
grammar_scoped 代碼閘）；TDD 修訂刀 RED→GREEN 語料＋X1 釘→A4（保留、
去身分化：雙面釘原樣）；K1 kanban/§21→**Z-K**（§4，Phase-2）；P-091→
除帳（owner Q-P1 已背書，無刀）。

---

## §2 依賴圖＋平行泳道

```
        ┌─[LIMIT-2]─┐
        A0 schema法 ═╪══════════════════════╗
        （契約文字凍結）║                      ║
                      ║                      ▼
   A1p CJK探針 ─┬─clean→│          ┌───────── A3 deviation引擎 ◄──┐
                └─反例→ Z-C(另刀)  │          （ledger臂dark）    │ A2 分類器
                                  A1 skill_def面 ────────────────┤  （詞界R0..R5）
                                  （載入掃描＋raw探針＋[skill]段）│
                                        │                        │
                                        └────────► A5 呈現面 ◄──┘（A3 shape凍結後）
                                                     │
   X7 ✗(owner-pending) ┄┄叉┄┄► A4f flaky子腿        │
                                        A4 sequences引擎 ──► A6 期末閘刀（Q-P6）
                                        （X7唯一觸點在D1-flaky腿）
   Z-R 顯形/RE-PIN刀（owner准後才存在）⇐ 全部金標準腿的翻旗點

  泳道α: A0 ──────────────► A3 ──► A4 ──► A6
  泳道β: A1 ──────────────►─┤
  泳道γ: A1p → A2 ─────────►─┤      （A5 掛γ尾∥A4）
  （γ 匯入 α 於 A3；A1p/A2/A1 可三人並行）
  臨界路徑: A0 → A1 → A3 → A4 → A6（5 站；A2 併行不加長）
```

停駐律（§E.1 沿用）：每刀獨立可停駐，停駐不破約——回滾＝revert 該刀＝
additive 鍵從 wire 消失（消費者容忍缺席既有契約 §7/鐵律 2）。

---

## §3 逐刀驗收條件（owner 令「回報各項實作的驗收條件」正身）

### A0 — Schema 法刀
- **產物驗收**：`docs/superpowers/plans/2026-12-08-argus-schema-spec.md`
  ＝sources[]/window/deviation 列形＋五型錄欄＋PLANE-2/3 欄的**契約文字
  草稿**；每條欄位右側 cite REV4/REV5 節號（零無源欄位）。
- **TC 族**：無可跑測試（零代碼）；`test_contracts.py`/openapi lint 綠。
- **golden**：天然 44/44；**How**＝diff 內零 `argus/**` `web/**` 檔案。
- **LIMIT 對帳**：LIMIT-2 的「凍結」判據＝此檔為 owner 可見單一真相源；
  此後任何開發刀 diff 若新增本檔未列欄位＝**閘紅**（schema-drift lint）。

### A1 — skill_def 面刀
- **fixtures**：golden famA 原生 skill_view 事件對形（`evts-v0081-famA-00.json`
  seq1-3 同構）＋declared.toml `[skill]` 段 fake＋零載體對照 run。
- **rev5/BASE TC 轉綠**：TC-3（declared≠detected：declared_via=present ∧
  detected_via=not_observed 並列、step 實例零發）、TC-4（detected≠
  methodology：generic skill 載入∧methodology=unrecognized∧三態不坍）、
  TC-19（**自本刀脫 blocked-on-carrier**，fake run-declared 臂可跑）、
  TC-1（detected-without-tracked：steps 全 not_observed＋永無「未執行」
  字樣措辭腿）。
- **collector raw 探針**：先跑先報（P-S 序號續用）；若 UNVERIFIED 中→
  additive 修復腿同刀，雙臂（live/歷史）各一載體釘。
- **UI 面**：無（讀徑先住後端）。
- **golden 44/44 不驚動 How**：顯形旗標 off→`skill_contracts` 組裝器只在
  derive 層計算、**不進 wire serializer**；famA/famC run 的 payload 與
  `GOLDEN.sha256` 逐位元組同值＝本刀第一條 pytest 釘。
- **LIMIT 對帳**：LIMIT-4（RE-PIN 零觸碰）；F-4 修正案正身（本刀＝註冊閘
  移除的**答案刀**：不拆 methodology 閘，**旁生通用掃描面**）。

### A1p — CJK 探針任務
- **產物驗收**：探針輸出轉錄＋裁決一行（clean / counterexample→Z-C）。
- **驗收措辭**（無條件進本檔一切文字，LIMIT-3 逐字）：「verified for
  Latin word-boundary corpus; CJK pending」。
- **golden**：n/a（evidence-only）。

### A2 — F-E 分類器刀
- **fixtures**：TC-18 十三腿語料 pytest 化——C1..C8（`Steps`/`Stepsize`/
  `Preprocessing`/`Changelog`/`Configuration`/`Workflow Configuration`/
  `Steps (sample output)`/`Process Changes`）＋T1/T2（真 skill）＋A1..A3
  （彙總律）；期望值＝(class, candidates 數, deviations 數) 三元組，
  REV5 §3.3/§3.4 逐字。
- **rev5 TC 轉綠**：TC-18 全族；`## Workflow Configuration`→(ii)、
  `Stepsize`/`Preprocessing` 零命中＝負控制主軸。
- **UI 面**：無（candidates[] 上屏在 A5）。
- **golden 不驚動 How**：模組零 wire 消費者（import-graph 釘：
  `skill_parser` 僅被 `deviations.py`/測試引用）。
- **LIMIT 對帳**：LIMIT-3（檔頭驗收措辭行＋探針 13/13 共生控制：改詞集
  必紅）；A1p 若中反例→本刀**不開工**等 Z-C（叉點如實）。

### A3 — deviation 讀取面引擎刀
- **fixtures**：CR-4 共享語料（REV4 §2.4 全形入 fake 表）＋crash-partial
  族 TC-14a..e＋交錯雙執行（REV3 §4.3 形）＋S0..S4 混合 occurrence 族。
- **rev5 TC 轉綠**：TC-5n 全部負控制（M1..M4 逐一破壞→只准 not_observed）；
  TC-5a Missing/Unverified 正腿；TC-14a（步驟4 claimed 零缺席列）、
  TC-14c（歸屬掃描空＝零 Missing，**今日可決的負控制主腿**）、
  TC-14d（status 不閘門＋摺疊臂 invariant）、TC-14e（done 只關尾窗，
  W1 不回頭）、**TC-14b＝xfail(blocked-on-mapping) 如實標**（LIMIT-1：
  mapping 落地前不可發 Missing——標記形＝pytest xfail strict＋原因欄
  cite REV5 §1.3）；TC-17（sources=[W1] 恰一列＋mutant「FLOW 去窗量詞」
  紅＋空窗抑制臂）、TC-20（coalescing 一列二源；mutant 無併表律⇒3列紅）、
  TC-21（跨版同名比較律）、TC-15a..g（三平面：15d 期望＝分類 S0＋聚合
  mixed＋failed occurrence 可見；mutant M1 class推聚合紅、M2 過濾抵銷紅、
  M3 沿用 REV4 鏡像）。
- **UI 面**：deviations/occurrences[] 讀取期 derive 完備（渲染住 A5）。
- **golden 不驚動 How**：deviations[] wire 鍵同 A1 旗標 off＝缺席；
  PLANE-2/3 純 derive（record 面零動→存量 digest 物理不可能變）。
- **LIMIT 對帳**：LIMIT-1 **源碼釘**（mapping 表不存在於碼內）＋LIMIT-2
  （全部欄位引用 A0 檔，零自造）。

### A4 — sequences 引擎刀
- **fixtures**：E-1 rev3 `grammar_examples.yaml`（文件範例＝宣告正身）＋
  12/12 自檢＋D1 flaky 反例語料（**只入檔不合入判定路徑**）。
- **rev5 TC 轉綠**：TC-5 Out-of-Order 正負腿（同窗律）、Modified
  （claim×ledger 相左＝forbid 零列律）、Skipped（require-miss 降解）；
  TC-16 mid-run-version-bump 加嚴腿。
- **X1 無第二引擎**：`steps.py:1108-1160` 鏈律改寫為引擎內建列＋投影
  alias map；**雙面釘**＝golden 面全 cycle=none 探針＋pytest 四表
  （:257-335）逐位元組同值——tdd wire 欄**零漂移**。
- **X7 叉點呈現（LIMIT-4）**：本刀 README 段＋驗收行逐字：「flaky
  Out-of-Order 腿擱置於 X7 owner 裁決之後（A4f）；X7 unapproved 下本刀
  兩臂皆不實裝」＋源碼釘 `grep -rn "b_scope" argus/` 空。
- **golden 不驚動 How**：投影等值釘（改寫前後 tdd 欄 digest 同）＋G-gate
  照跑。
- **風險緩衝**：本刀是全部刀中唯一**動既有鏈碼**者——先跑 golden 全腿
  前/後對拍腳本入 evidence，紅即 revert（停駐律）。

### A5 — 呈現面刀
- **fixtures**：vitest 合成 payload 三態（鍵缺席／鍵存在全綠／鍵存在
  mixed）＋flag-off 快照。
- **rev5 TC 轉綠**：TC-15d 的 UI 面腿（mixed 文案＋綠牌禁令機械斷言）、
  TC-4 姊妹腿（三態三欄並列、永不同欄）、sources 展開「N 中 M」。
- **golden**：n/a（零後端 diff）；**G-vitest How**：1003 存量腿逐檔
  unchanged＋新腿獨立檔。
- **LIMIT 對帳**：dark 態渲染＝現狀逐像素（absence-law 的可見形態證明）。

### A6 — 期末閘刀
- **fixtures**：fake 自建 skill（僅一檔 SKILL.md：frontmatter＋「## Steps」
  兩條＋步驟2 pytest token）走**真管線**。
- **rev5/BASE TC 轉綠**：ASSERT-1..4（skill_contracts 純 generic 腿／
  steps 2 列＋Unverified 發列／methodology 恆 unrecognized／全鏈路＋
  shuffled 重放位元組同＝TC-7）、TC-6（跨 runtime declared 腿）、
  SDD 家族六候選各一條綁定腿（research §7 ①②③ 全過者）。
- **GATE-DIFF**：機械斷言（非散文宣稱）——本刀 commit 內
  `argus/profiles/**`、`argus/adapters/**` 零變動。
- **golden 不驚動 How**：期末閘在旗標 off 世界全綠＝Q-P6「零註冊可觀察」
  的**存在性證明不依賴顯形**；翻旗屬 Z-R。
- **LIMIT 對帳**：四 LIMIT 全鏈收驗（期末閘含「ledger 臂 dark、schema
  零自造、CJK pending 措辭、X7/RE-PIN 零觸」四條 grep/檔存在性斷言）。

---

## §4 Phase-1 明文**不含**（out-of-scope register——每條給父依賴）

| # | 項 | 父依賴／觸發 | 形態 |
|---|---|---|---|
| Z-L | **ledger-coverage 點亮**（形態 2 脫 dark） | owner 出資 **coverage-mapping 契約 amendment**（§6-3 形制三選一裁決）——LIMIT-1 逐字：點亮＝**獨立未來刀** | amendment 落地後另立刀表 |
| Z-R | **顯形／RE-PIN 刀**（famA/famC 翻旗＋逐腿 diff 表落 `repin/`） | owner 批准 RE-PIN 5 腿（§6-2）——LIMIT-4 | 一刀：flag 常開＋GOLDEN.sha256 重釘＋表檔 |
| — | **X7 依賴子腿**（D1-flaky Out-of-Order 投影/過濾） | owner 裁 X7（§6-1）——LIMIT-4「不得納入計劃刀」 | A4f（准後併入 A4 驗收增補或另刀） |
| Z-C | CJK 分類器修正案 | A1p 探針找到反例 | 有條件存在（LIMIT-3 失敗形態） |
| — | kanban surfacing／contract-vocabulary 重註冊 | host 使用數據（研究書 §7 誠實缺口：board DB 0 rows） | Phase-2 |
| — | methodology 辨識擴充 | **永不做**（Q-P2 凍結令） | 關門 |
| — | 定位句換裝（ROADMAP:10）、ROADMAP D.1 套用、vault 結算 | 過帳刀（controller）＋F-8 期末時點 | docs 結算面 |
| — | methodology rail **刪除** | 非本版範圍——降格＝摺疊（B.1/B.9） | A5 內已含 |

## §5 基線登記（for the record）

- golden aggregate **`040c9591ea148d9d01e537185b3b18ceb664c5a5613a0182fe98b81c3ea9b7df`**
  ＠tip `3ad4f39` 本刀實跑（44/44；與 BASE/REV2/REV3/REV4/REV5 五刀同值＝
  零漂移鏈）；harness＝`docs/evidence/v010-m2/golden_wire.py`＋
  `GOLDEN.sha256`。
- board：**1235 passed + 1 skipped**（@tip 實跑，同 REV5 P-S13 值）。
- web：**vitest 1003 passed（40 files）**（本刀 3ad4f39 新規實跑）。
- 對稱套件：**14 passed**。
- 四值實跑轉錄＝`docs/evidence/v011-migration/impl/baselines.txt`（本刀）。
- 各開發刀 G-board 語言：「既有 1235+1 零回退＋宣告性新增腿 N」——
  總數**允許單調上升**，回退與無宣告變動＝紅。

## §6 Owner-pending register（本計劃**不**自決者）

| # | 項 | 狀態／形制 | 對計劃的剛性影響 |
|---|---|---|---|
| 1 | **X7**（超集投影 vs `b_scope` 鍵） | owner 傾向 A 待準（REV4 §5.2 standing note；rev3 §7 對比表 FACT 原樣）；**原截止日 P1-刀3＝A4 開工前——今日到期催辦** | A4 交付決定性腿、flaky 子腿擱叉後（A4f）；LIMIT-4 |
| 2 | **RE-PIN ×5 腿**（famA/famC 面） | owner-pending；本分解已把顯形**移出**全部開發刀範圍（§0-2 對 BASE D.1 的偏離登記） | 全部刀 dark-gate 設計；Z-R 待批 |
| 3 | **coverage-mapping amendment 形制** | 三候選**只開列不選邊**（REV5 §7-1）：(a) task_n↔step_id 登記表／(b) 宣告範圍語法／(c) 混合 | Z-L 父；A3 形態 2 常量假直到落地 |
| 4 | `[skill]` 段粒度 | 沿帳 **non-blocking**（dataset 鍵直列 vs run 級細分；REV4 §5.1） | A1 先裝 dataset 直列形（細分無載體證據不杜撰） |

## 附：本刀 diff 名冊（全 docs）

| 檔 | 動作 |
|---|---|
| `docs/superpowers/plans/2026-12-08-argus-v0011-implementation-plan.md` | 新增（本檔） |
| `docs/evidence/v011-migration/impl/baselines.txt` | 新增（tip 3ad4f39 四套基線實跑轉錄） |
| `docs/superpowers/plans/2026-12-07-argus-v0011-ledger.md` | **僅 append 一行刀目** |
| `.superpowers/sdd-v011/impl-plan-report.md` | 新增（回報） |
| `contracts/*`、`argus/**`、`web/**`、`collector/**`、`tests/**`、`docs/ROADMAP.md`、REV5/REV4/REV3/BASE 四檔 | **零觸碰** |

— 本刀：PLAN ONLY；零代碼、零 contract 套用、零測試執行變更；
全部新增文字皆 FACT/PROPOSAL 如實標記；開發刀開工時**以本檔＋REV5 為
法律**，LIMIT-1..4 為不可协商底線。
