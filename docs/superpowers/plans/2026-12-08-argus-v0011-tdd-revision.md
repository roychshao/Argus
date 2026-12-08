# Argus v0.0.11 — TDD 設計**修訂**刀（DESIGN ONLY，2026-12-08）

Status: **修訂刀**——owner 12/08 對 12/07 設計刀（`2026-12-07-argus-v0011-tdd-design.md`，
下稱 BASE）發修訂簡（E-1/E-2/E-3 三案逐條追問），本刀**修訂**該設計，不重述。
零代碼、零 profile 註冊、零 contracts/openapi/web 觸碰（git diff 全 docs，名冊 §6）。
形制＝BASE 設計刀先例。標記紀律：**FACT**＝本盤 file:line／實跑輸出
（基線與探針轉錄＝`docs/evidence/v011-tdd-rev/`）；**PROPOSAL**＝建議待裁；
**UNVERIFIED**＝本沙箱不可達。

## 0. 修訂摘要（先講結論）

| 案 | BASE 判定 | **本刀修訂判定** |
|---|---|---|
| **E-1** | 需新建通用 `sequences` 槽（P-092 零實作） | **改框**：序列引擎**今天已在核心運行**（`steps.py:1108-1160` red→green 鏈律，FACT P3）——E-1＝把該律**外部化為宣告式通用語法**，非發明新機制；legacy `tdd` wire 欄凍結不動 |
| **E-2** | declared_ok 讀側零消費者，推廣 `:225` 值域即可 | **收緊成三態法**：實證 P1 顯示真實缺口更深——(a)註冊＋(b)declared_ok＋(c)真實 §5 宣告**三者全成立，身分仍不成立**（讀碼把三態化約成一個 FINGERPRINTS 會員測試）；修訂後的閘必須以 (c) 為驅動、(a)(b) 為消歧 |
| **E-3** | 需 P-091 grammar_scoped wire 分支 | **確認＋如實降值**：「觀測不需身分即可上屏」命題**已部分由 legacy verifications 面成立**（FACT P4：unrecognized run 今天就出 `tdd.cycle` 欄）；E-3 剩餘價值＝讓**宣告式**語法行（非硬編碼鏈律）獲得同款獨立性——仍要接，但不是從零到一 |
| **新發現** | — | **BASE 兩處實證宣稱需更正**：(i)「derivator 若寫序就是方法論專用分支」——核心**早已寫序且方法論命名**（FACT P3）；(ii) BASE T9（steps 零 tdd 字彙掃描）按現碼**直接紅**（7 處既有字彙），測試書寫有誤 |

**對 owner 核心問題**（「這三項擴充是否真的能讓未來不同形態的方法論共用，
而非只是讓 TDD 通過」）的答案見 §4.5：四種不同形態的序列表例全部落在
同一引擎的宣告參數上＋第四方法論（Trunk-Based）零核心 diff 走查——**但附
一個誠實前提**：共用性的機械保證來自「唯一引擎、詞彙住宣告列」這條紅線，
而 core 裡已經站著一個**硬編碼先例**（tdd 欄）；若 E-1 實作另起爐竈而非
generalize 它，就是對稱性破口（§4.2 風險帳 X1）。

---

## 1. 基線（owner 簡令：修訂時實跑留證，不得沿用 12/07 腿）

FACT（`docs/evidence/v011-tdd-rev/baseline.txt`，tip `b9e4348` 全新規）：

- wire golden **44/44**，aggregate `040c9591…`（== K1-fix1 現態釘，零漂移）；
- fakeflow/fake-runtime 對稱套件 **14 passed**；
- 全盤 **1235 passed, 1 skipped**（零損失）。
- 探針 P1–P5（`probes.txt`）：三態邊界、declared_ok 零消費者複測、
  方法論分支盤查、閘門真值表、負控制名冊。

---

## 2. R-1 修訂：E-1 ＝ 通用事件關係語法（sequences 作為宣告式槽）

### 2.1 中心事實（修訂 BASE §1.1/§2-GRAMMAR 的實證基礎）

BASE 說「五族皆單事件判子，derivator 寫序即方法論分支」。**半真**：

- **真**：`GrammarBlock` 無 `sequences` 槽（FACT 12/07 E4＋本刀 P1 複測；
  五族 contract_paths/lines/scripts/claims/checks＝`profiles/__init__.py:95-107`），
  宣告面承載不了跨事件規則——P-092（ROADMAP:254/§234 觸發段）仍是零實作。
- **假**：「derivator 寫序＝會發明的新方法論分支」。核心讀側**今天就有**一個
  跨事件序列引擎：`derive_verifications` 的 red→green 鏈律
  （`steps.py:1108-1160`，FACT P3）——same-worker 回溯、最近前筆綁定、
  between 視窗、cross-worker 降級——且以 `tdd` 欄名住在 OpenAPI
  （`contracts/argus.openapi.yaml:1512-1541`），出處 v0.0.7.1（commit
  `55d8680`）**早於** profile 制（§19）與三平面法（ADR-0006）。
  **修訂含義：E-1 不是發明序列語法，是把已運轉的律外部化成Neutral宣告列，
  讓第二、第三個住戶不必再造一個 tdd 欄。**

### 2.2 通用語法定義（PROPOSAL——contracts 修訂文見 §5.1）

**Canonical Event Protocol 實現基礎**（owner 簡令要求以此解釋實作）：9 kind
事件（`events.py:36-45`）、自證 `seq`、`trace.worker_id`、`source.raw_ref`
一跳全文（§4）——序列規則的**全部原料已在流內**（BASE §2-EVENT PROTOCOL 🟢
結論沿用，FACT 複核不動）。

`sequences` 槽行形（新 `_ROW_SLOTS["grammar"]["sequences"]`，註冊即 lint 同款）：

```
{rule: <id>,                      # 規則名（profile 命名空間，決定性）
 before: <predicate>,             # A 事件條件
 after:  <predicate>,             # B 事件條件
 associate: same_command | same_target | same_context | unscoped,
 between: require_mutation | forbid | ignore,     # 中間事件政策
 repeat: nearest_preceding,       # 重複事件綁定律（本版唯一值）
 cite: <法律/教義出處>}
```

**predicate**（事件條件/匹配規則）不發新語言——只準引用既有判定面：
`{kind: check_pass|check_fail, row: <checks 表引用>}`（命令文本×全域
runner 表×result twin exit_code 三層律 `steps.py:333-355`）、
`{kind: artifact_write, pattern: <path regex>}`（`artifacts_grammar.ARTIFACT_TOOLS`
＋§20 內容鍵）、`{kind: line, row: <lines 族>}`、`{kind: event, kind_name:
worker_spawned|tool_call|…}`（9 kind 凍結值域）。→ **語法行零方法論字彙**：
引擎讀 predicate 結構，不讀「tdd」「test」「red」任何字（R-9 lint 對象擴至
sequences 詞表，見 §4.4）。

**(i) A precedes B ＝ seq 偏序，永不時鐘**：判準 `seq(A) < seq(B)`
（`_seq_sorted`，`steps.py:96-97`）。先例律逐字：先筆綁定
`max(..., key=seq)`＝最近前筆（:1133）。**排序≠因果**（owner 簡令紅線）：
輸出行只陳述「A 先於 B 被觀察到」；鏈「完成」額外要求**結構證據**
（between 視窗內有變更事件，:1147）否則降 incomplete＋inferred（:1145-1148）
——這正是既有碼把「時間序」與「因果」拉開的機制，修訂案把它升格為
**所有** sequences 行的通則，tdd 欄成為此通則的第一個（凍結的）特例。
UI 措辭法沿用 §18（主語＝observation，禁歸因句）。

**(ii) 關聯＝同命令/同執行情境，四檔強度全有碼內先例**（FACT P3 行內注釋
:359-362 逐字）：`same_command` 位元組相等＝confirmed（先例：鏈律「by
command EQUALITY」）；`same_target` token 相似＝inferred（先例
`_target_tokens`，:783）；`same_context` worker_id 相等（先例 :1114，
trace 欄 :779）；`unscoped` 僅鄰接＝broken/incomplete（先例 :1140-1148）。
**方法論只在列裡選檔，引擎不選。**

**(iii) 中間事件**：`between` 三政策（先例＝:1147 的 `red.seq < a.seq <
green.seq` 視窗掃描）。require_mutation＝視窗需≥1筆變更證據（修復鏈形）；
forbid＝視窗須空（「直接發布無中間手改」類宣稱）；ignore＝純排序陳述。

**(iv) 重複事件**：同條件多筆 → 最近前筆貪婪綁定，一個 occurrence 對一條
規則至多綁一次（決定性；先例＝same_w 集合取 max :1133）。失敗跑三次修好
再綠＝綁第三次失敗，前兩筆仍各自成 verifications occurrence 行（不吞事實）。

**(v) 缺序／亂序／重放決定性**：輸入先 `_seq_sorted` → 亂序輸入 byte-identical
輸出（MEP §4-5 亂序重放通則，升格為 sequences -law 直用）；同流重放＝同
行（行內容只帶 event_id/ts 等流內既有欄，零 volatiles——presence law
§18 尾段同款）。

**(vi) 條件不成立＝零觀測列，欄缺席**（owner 簡令「NO observation when
condition unmet」）：永不輸出「未匹配」負判定行——§11「unobserved 非負面
判定」律＋鐵律 2 的直接推論；BASE T7(c) 反例設計原樣沿用。

### 2.3 ≥3 種不同形態序列例（全部只用本倉既有能力，零 TDD 字彙）

| # | 形態 | 規則列（宣告面） | 引擎件（全現成） | 證明點 |
|---|---|---|---|---|
| **SQ-1 修復鏈**（edit→test-check） | `before:check_fail(same cmd)` `after:check_pass(same cmd)` `associate:same_command` `between:require_mutation` | = red→green 鏈律本體 | 通用化後與 legacy `tdd` 欄**同引擎同輸出**（tdd 欄凍結為 rule 的第一個內建對照例） | 測試域非專屬——任何「失敗→改→成功」皆此形（CI 修復、文檔 linkcheck 修復同列） |
| **SQ-2 發布→驗證**（publish→fetch-verify） | `before:tool_call(cmd≈publish/deploy 文本行)` `after:check_pass(不同命令)` `associate:same_target`（版本/包名 token）`between:ignore` | _target_tokens 相似律（:783）＋checks 三層律 | **兩端不同命令**也能關聯→證明語法≠「同命令重跑」的 TDD 專形 |
| **SQ-3 落盤→引用**（write-doc→link-check） | `before:artifact_write(path regex)` `after:line(check summary 含該 path)` `associate:same_target` | ARTIFACT_TOOLS＋checks summary（§18 grammar placement 法） | **跨族關聯**（artifacts×checks）——單族判子載不了、又與測試零關 |
| **SQ-4 孵化→執行**（spawn→work） | `before:event(worker_spawned)` `after:tool_call` `associate:same_context`（worker_id） | trace.worker_id（:779）＋9 kind 凍結值 | 端點可以是**事件 kind 本身**而非內容匹配——第四種形態軸 |

四例=四種形態組合（同命令/跨命令、單族/跨族、內容/結構端點），全部由
**同一 predicate 詞表＋同一 associate 值域＋同一綁定/視窗律**表達——
grammar 與 TDD 的耦合面＝零列內字彙（機械可釘，§4.4 X3）。

---

## 3. R-2 修訂：E-2 ＝ 宣告身分三態分離法

### 3.1 三態定義（owner 簡令逐條，FACT 錨點）

| 態 | 內容 | 載體（FACT） | 現讀碼誰在消費 |
|---|---|---|---|
| **(a) profile 已註冊** | `pid ∈ PROFILES` | `runtimes_registry` 第六片（§19；accessor `:475`；live 表 `profiles/__init__.py`） | grammar/workflow 面在消費；**identity 面不消費**（P1/P2） |
| **(b) profile 允許宣告** | `identity.declared_ok=True` | `profiles/__init__.py:138` | **僅 lint**（:290-293）——讀側零消費者（FACT P2） |
| **(c) 用戶實際宣告** | §5 TOML 命中 | 源＝`$ARGUS_DATA/declared.toml`（§5，`contracts/semantic-pipeline.md:70-88`）→ `load_declared`（`interpretation.py:104`）→ `_declared_name` dataset≻runtime 優先序（:168-186）→ **canonical 記錄**＝`evidence[]` 條目 `{type:"declared", ref:"config://declared", value:<name>}`（:210-213；DECLARED_REF :91）→ **identity 平面**＝該 name 過 :225 閘後賦 `methodology` | 唯一有事實效力的通道（缺檔＝空集合不報錯，§5） |

### 3.2 三態定律（PROPOSAL 契約文 §5.2）

1. **身分只由 (c) 成立**：無 TOML 命中 → 永不 `declared` 賦值。(a) alone、
   (b) alone、(a)∧(b) **皆不觸碰 methodology**（P1 實測：三者全成立今天的
   答案仍是 `unrecognized`——修訂前這是 bug 面；修訂後這是**定律**：
   (a)(b) 只回答「這個**已被宣告的名字**指的是誰」，永不自己走進身分）。
2. 修訂後的閘（`interpretation.py:225` 的 elif，含 :231 衝突集同步）：
   `name is not None`（= (c) 已成立，分支入口天然保證）
   **∧**（`name ∈ FINGERPRINTS` ∨（`name ∈ PROFILES` ∧ 該 profile `declared_ok`））
   → `methodology = name`；否則 `None`＝`unrecognized`。
3. **未註冊者行為不變**（owner 簡令明確要求保留）：declared "ghost" →
   維持 `None`＋declared evidence 行——現有釘 `demo.py:82`（名 `kanban`，
   未註冊 id）與 `test_backend_demo.py:194`、`test_backend_api.py:594` 全數
   列為 E-2 刀的**必綠負控制**（FACT P5）。注意 hermes-kanban 現態
   `declared_ok=False`（`hermes_kanban.py:330`，§21 Q2 走指紋不走宣告）——
   E-2 落地後宣告 "hermes-kanban" 仍不賦身分，直到其 owner 裁 b 態翻值；
   三態各走各的，正是要驗的獨立性。
4. **指紋表不動**：E-2 改的是 declared 判子的**值域**，`FINGERPRINTS` roster
   仍 `{"superpowers"}`（hermes-kanban 靠 §21.3 S1 橋另案）→
   fake-runtime 釘 `:181/:377` 不觸（BASE T3 結論沿用，FACT：§21.3 兩案正交）。

### 3.3 (c) 證據落點走查（owner 簡令「design WHERE the (c) evidence lives」）

源（declared.toml，§5 決定性 stdlib tomllib 讀）→ canonical 記錄
（`interpretation.py:212` evidence 條目，進 §1 欄位表記錄、進 §6 revision 鏈
可重放）→ 身分平面（同檔 :225-227 分支賦值）——**三站全是既有碼**，
E-2 只擰 :225/:231 一個判子（純 additive 值域推廣）。BASE 措辭
「把 `name in FINGERPRINTS` 推廣為『指紋 ids ∪ 註冊 declared_ok ids』」
**機制正確、法律有歧義**（可能被讀成 (a)(b) 並集即身分）——本刀以三態表
釘死：並集只在 `name is not None` **之後**才參與判斷。

---

## 4. R-3＋R-4：閘門確認與架構驗證

### 4.1 R-3 grammar-scoped 閘——現態真值（FACT P4，讀 query.py/sse.py 成文）

`sse.py` 零閘代碼（grep `observation_gate|identity_scoped` 零命中——事件推流
不讀 profile 閘）；讀面閘全部住 `query.py` 組裝層，三支：

| 欄 | 今天 | 代碼 |
|---|---|---|
| `verifications` | **FACT 閘**：每 run 無條件衍生，有結果事件即出欄——unrecognized run **已經**獨立看到序列形觀測（含 `tdd.cycle`） | `query.py:1158-1166`（零 methodology 輸入） |
| `sdd_evidence`（→`<id>_evidence` 族） | **identity-scoped 單支**：`evidence_plane_open(f["methodology"])`，None→False「ABSENT methodology is CLOSED」 | `query.py:1188` → `steps.py:1326-1338` |
| `tasks`/`rework` | FACT 閘先例族（「Gated by FACTS, not methodology」） | `query.py:1200` 註解段 |

**確認**：R-3 命題「identity 未辨識時觀測可獨立上屏」＝**部分已真**
（verifications 腿）、**部分待接**（宣告式語法腿＝P-091/E-3）。E-3 落地形
（PROPOSAL）：在 :1188 同款位置加平行支——`profile.grammar 命中字節 ∧
gating.observation_gate=="grammar_scoped" ∧ profile ∈ PROFILES` → 出
`<id>_evidence` 欄，**不寫 methodology、不入 §12 比較元組、不新增
evidence type**（§18 紅線逐字沿用）；既有 identity-scoped 欄**零觸碰**
（superpowers/kanban 行為位元組不變，golden 44/44 自證）。BASE 對 E-3 的
「TDD 主用法＝身分未解析也出觀測欄」判定**修訂**：TDD 的序列觀測今天就上屏
（經 legacy 面），E-3 對本 pivot 是**加分項非前提**——優先序因此挪後（§5.5）。

### 4.2 架構驗證四件套（R-4，逐案）

| 維度 | E-1（宣告式 sequences） | E-2（三態宣告閘） | E-3（grammar_scoped 分支） |
|---|---|---|---|
| 核心影響面 | `profiles/__init__`（槽+lint+詞表）、新純 derivator（generalize `steps.py:1108-1160` 律）、`query.py` 出欄支、openapi 新 key 族 | `interpretation.py:225/:231` 一判子（hash-pin 檔→UPDATE 慣例重釘） | `query.py` 一支＋`evidence_plane_open` 姊妹函式（不動原函式） |
| 向後相容 | tdd legacy 欄**原樣凍結**不動（金標準護）；新欄 additive absent-by-default | **現存碼零行為差**（FACT：僅兩常駐 profile——kanban `declared_ok=False`（`hermes_kanban.py:330`）閘結果不變；superpowers `declared_ok=True`（`superpowers.py:520`，SP-STRONG-02 路）但其名**本已在指紋表**，:225 析取式短路於第一項→同結果） | 現存無 grammar_scoped 註冊者（兩支皆 identity_scoped，`superpowers.py:553`、`hermes_kanban.py:366`）→接線即惰，負控制護 |
| 負控制設計 | 亂序重放同解（MEP §4-5）；條件不成立零行；shuffle 臂 | demo「kanban」未註冊名腿；hermes-kanban declared_ok=False 腿；無 TOML 腿（P5 全列） | 未註冊 profile 的 grammar_scoped 面 renders nowhere（§19 明文腿） |
| golden | 44/44 `040c9591` 零漂移為**驗收前置**（本刀已複跑 FACT §1） | 同 | 同 |

### 4.3 對稱性（R6 案沿 BASE §4.1，修訂加一腿）

faketdd 三態對照表照 BASE（fakeflow／hermes-kanban／faketdd）。**新增
PROPOSAL**：第 4 fixture `fakeci`＝**sequences-only profile**（lines=[]、
SQ-2 形發布鏈、declared_ok=True）——它不屬於 TDD 家族任何一員，專門殺
「E-1 只為 TDD 開」的假設（若 fakeci 需改一行核心才能出欄，即證僞）。
BASE G8（fakeflow 住 RuntimeSpec 門）帳沿用。

### 4.4 方法論專用分支盤查（R-4 明令）——完整答案

**FACT 盤查結果（本倉首個全倉盤查，P3）**：核心讀側**恰一個**方法論命名
分支＝`tdd` 欄家族（`steps.py` 7 處引用＋OpenAPI `:1512-1541`），出處
v0.0.7.1 早於三平面法，屬**既有豁免先例**非新病。除此之外
query/interpretation/sse/rework/storage 零方法論 if 分支（grep FACT：
`argus/backend/*.py` 無 tdd/test-runner 字彙；R15 runner 詞彙全部住
`check_grammars` 資料表）。三案落地**不新增**任何方法論分支——且需兩條
新釘防回潮：

- **X3 釘**（修訂 BASE T9）：`tdd` 字彙**既有名冊 allow-list**（P3 七處＋
  openapi 兩處，逐行釘死）＋「名單外新增零容忍」掃描（steps/query/
  interpretation/app/collector/storage）。BASE T9 原文「steps 零 tdd 字彙」
  **按現碼會紅**——本刀更正其書寫。
- **X1 釘**：E-1 的通用引擎實作**必須 generalize** `steps.py:1108-1160`
  既有律（同一 occurrence 表、同一強度語彙 confirmed/inferred），legacy
  `tdd` 欄由引擎的第一條內建規則複寫出**位元組相同**的輸出（金標準護）；
  **禁止**另起第二個序列引擎（雙引擎＝對稱性破口，PROPOSAL 待裁）。

### 4.5 owner 問題正面回答：「共用機制，還是只是讓 TDD 通過？」

**答案：結構上是共用——且本刀給出可證僞形式**：

1. §2.3 四例（SQ-1..4）= 四種形態，零 TDD 詞彙，全部由 §2.2 單一規則形
   表達；TDD 紅綠鏈只是 `associate:same_command`×`between:require_mutation`
   的一格。
2. **第四方法論走查（假設案，PROPOSAL 標記）**：Trunk-Based Development—
   `contract_paths`：`(^|/)BRANCHING\.md$` 宣告行；`sequences` 兩條：
   ①`check_pass(ci-main)` after `tool_call(merge 命令文本)`，
   `associate:same_context`（同 worker）`between:forbid`（合併到主線前不得有
   直接源碼寫入——用**視窗政策**表達「禁止」形，SQ 表四例未用過此檔）；
   ②發佈鏈＝SQ-2 逐字引用（跨方法論共用規則列形）。`identity`：
   `fingerprints=[]`＋`declared_ok=true` 走三態法（E-2）；`gating`：
   grammar_scoped（E-3）。**核心 diff＝零行**（三案落地後）。若走查中任何
   一格需要 tdd 沒碰過的**代碼**路徑，即答「否」——本刀的預測是零，
   且 fakeci fixture（§4.3）就是把這預測釘成 test 的載體。
3. **誠實保留**：共用性的**弱點不在詞表設計，在既有先例的引力**——core 裡
   站著一個寫死的名欄；團隊（含未來的本倉刀）遇新序列需求時，「照 tdd 欄
   再刻一個」比「加一條宣告列」路徑更短。X1/X3 兩釘是把引力關進籠子的
   機制，缺它們 E-1 會腐化。

### 4.6 未決/風險帳（X 帳，續 G 帳序）

| # | 項 | 性質 |
|---|---|---|
| X1 | 雙引擎風險：E-1 若不複用鏈律而是新寫序列器→tdd 欄與 sequences 欄同源不同解 | 以§4.4 X1 釘＋golden 反寫驗證預防 |
| X2 | `tdd` 欄**命名**與三平面法張力（方法論詞做通用中性面欄名，§18 措辭法管 UI 不管 wire key） | 既有豁免，**不在本輪改**（改=wire 漂移＝golden 違反）；登 DEBT：未來大版本 rename 走 RE-PIN 程序 |
| X3 | between 視窗對「重複命令」的語義（同命令跑 N 次，require_mutation 查哪個子視窗） | 本刀定：逐綁定對查各自子視窗（先例 :1147 即 per-pair）；寫入 §5.1 契約文 |
| X4 | `same_context`/worker_id 在非 hermes runtime 的可用性（collector 面未核） | **UNVERIFIED**（本沙箱無第二 carrier 事件源）；實作刀須先盤 fake-runtime 臂可否造出 worker 欄，不可→該檔降級為「該臂欄缺席」（§20 雙臂不對稱登記法 MEP §4-6） |
| X5 | §5 declared.toml 住安裝組態面→身分可重現性跨機依賴 config（R4「可重現」的邊界） | 既有設計如此（§6 revision 鏈＋重放只重算同 TOML）；如實記，非新病 |
| X6 | G7（BASE）沿用：CLAUDE.md/AGENTS.md 宣告行形在本倉無真實樣本，UNVERIFIED→實作刀補 cite 律不動 | 實作刀 T7 前置 |

---

## 5. R-5：修訂契約文（PROPOSED，不套用）、測試矩陣修訂、實作順序

### 5.1 Grammar 契約增修（擬 §22.1，PROPOSAL——本刀零套用）

> §19 六段不動；`grammar` 段增設第七槽 `sequences`（可缺席＝現態逐字保持）。
> 規則列語義＝§2.2 (i)–(vi) 全句（seq 偏序、四檔關聯、三檔視窗政策、
> 最近前筆綁定、亂序重放同解、條件不成立零行）。紅線重申：sequences 命中
> **永不**餵 `methodology`、永不入 §12 比較元組（＝把 BASE T8 釘升為契約句）。

### 5.2 Identity 契約增修（擬 §22.2）

> 三態法＝§3.1 表＋§3.2 律 1–4 原文。`declared_ok` 語義定案：
> 「本 profile 承認§5 TOML 宣告為其**合法身分載體**」——能力旗標，非身分本身；
> 賦值前置條件 `(c) ∧ ((a) ∧ (b) ∨ 指紋表傳統值域)`。

### 5.3 Gating 契約增修（§18 補句，擬）

> `grammar_scoped` 分支落地時，同 run 的 `methodology=unrecognized` 欄與
> 觀測欄**同屏**為合規態（非矛盾態）——BASE 已引的 §18 關鍵 case 成文；
> 新句僅一句：既有 FACT 閘欄（verifications/tasks/rework）**不受本分支
> 管轄**，兩制並存，各自出處（防未來有人「順路」把 verifications 收編進
> gate 系統＝X2 的另一半）。

### 5.4 測試矩陣修訂（BASE T1–T10 → 修訂版；改 3、增 3、餘沿用）

| # | 修訂 | 基線錨 |
|---|---|---|
| T9→**T9′** | 改：tdd 字彙**allow-list** 釘（X3 七＋兩處逐行）＋名單外新增零容忍（原句「零字彙」按現碼直接紅，FACT P3） | probes P3 |
| T6→**T6′** | 加：重複命令×require_mutation 子視窗斷言（X3 定案腿）＋ shuffle 重放 byte-identical | §2.2(v)、MEP §4-5 |
| **新增 T11** | **E-1 反雙引擎釘**：legacy `tdd` 欄輸出 == 通用引擎以 SQ-1 內建規則複寫之輸出（同語料逐欄 byte-equal） | steps.py:1108-1160 vs 新 derivator |
| **新增 T12** | **fakeci fixture 對稱腿**（§4.3）：sequences-only、零 lines、declared_ok——六段 lint 綠＋SQ-2 形出欄＋T8 同款紅線掃描 | BASE 4.1 表擴列 |
| **新增 T13** | **三態真值表測試**（§3.2 律 1）：(a)(b)(c) 八組合窮舉（2³）→ 只有含 (c)∧(b∨指紋) 的組合出身分；其餘全 `unrecognized` 且 evidence 行為各如表 | probes P1/P5 |
| T1–T5, T7, T8, T10 | 沿用 BASE（T3 roster 釘本刀實跑仍綠——FACT §1） | BASE §4.2 |

### 5.5 實作順序建議（依賴圖推理，非假設）

**E-2 → E-3 → E-1**。理由（邊＝依賴，全部有上文 FACT 錨）：

1. **E-2 先行**：一判子、零 wire、零 openapi；現存碼零行為差（§4.2——兩
   註冊者皆不吃）→ 風險最低且**先讓 Path A「零自帶載體方法論」的既有契約
   宣稱（MEP §6:150）在碼上為真**——這是三案裡唯一「宣稱已存在、實作缺席」
   的欠帳，越早閉越小假訊息存量。T13 即其驗收。
2. **E-3 次之**：依賴 E-2 **為否**（正交），但排在 E-1 前因為 E-1 的完整
   價值（unrecognized run 也出宣告式序列觀測欄）以 grammar_scoped wire 支
   為承載面；且現存無 grammar_scoped 住戶→接線即惰、負控制全現成。
3. **E-1 最後**：最大面（新槽＋引擎 generalize＋openapi 新 key 族 RE-PIN）；
   其唯一真依賴是 **X1 工程前置**：先寫 T11 的「同解驗證」骨架（先複寫
   legacy 輸出再參數化），把 P3 發現的引力風險在代碼落土前關籠。E-1 不依賴
   E-2（declared 腿獨立）也不依賴 E-3（identity-scoped 臂先可行——
   declared run 的序列欄今天就可出），**順序是風險排序不是拓撲必需**——
   此句即 owner 要的「依賴圖而非假設」的正面回答。

### 5.6 判定（verdict freedom 行使記錄）

三案**修訂後皆 sound**；無一改判「不成立」。兩案**改框**（E-1 由「新建」
改「外部化既有律」；E-3 由「TDD 觀測前提」降為「宣告面加分項」），一案
**收緊**（E-2 三態法）。BASE 的 VERDICT 行
`SUFFICIENT-WITH-EXTENSION(3)` **維持**，但其 B 節 E-1/E-3 句須以本檔
§2/§4.1 為準；「TDD 留任 vs BDD 換將」的保留帳（BASE §5-C）不受修訂影響
—— sequences 落地則 TDD 留任論據更硬（它現在有**引擎級**客戶，不只是
槽級）。

---

## 6. 本刀紅線自證（docs-only）

- 觸碰檔全集（＝git diff 名冊）：本檔、`docs/evidence/v011-tdd-rev/`
  （baseline.txt、probes.txt、golden 腿轉錄）、
  `docs/superpowers/plans/2026-12-07-argus-v0011-ledger.md`（本刀行）。
  **代碼/contracts/openapi/web 零觸**；探針 throwaway 進程（P1 `finally`
  退訂自證）；repo 無殘留（git status docs-only）。
- 基線（owner 簡令 R-4）：本刀**新規實跑** 44/44 `040c9591`、14、1235+1
  （§1；12/07 腿僅作對照引用）。
- opencc：新增內容零簡體；契約引文逐字照檔。
- 批准邊界：§5.1–5.3 三節契約文＝**PROPOSED 不套用**；E-1/E-2/E-3 修訂形
  ＋實作順序＋X2/X4 去向屬 owner 裁——本刀不翻旗、不實作、不註冊。
