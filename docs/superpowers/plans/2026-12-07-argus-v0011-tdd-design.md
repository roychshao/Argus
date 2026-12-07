# Argus v0.0.11 — TDD Pivot：方法論可擴展性設計刀（DESIGN ONLY，2026-12-07）

Status: **設計刀**——owner 12/07 轉向令（R1–R8 見 §0）將 v0.0.11 的第二方法論
由 Hermes Kanban **pivot 至 TDD**，目的＝驗證 Profile 機制的承載通用性。
本刀零代碼改動：git diff 全為 docs（清單見 §6）。證據包＝
`docs/evidence/v011-tdd/`（基線跑檔＋live-code 探針轉錄＋外部教義引用檔）。
形制＝K2 設計刀先例（`2026-12-07-argus-v0011-k2-design.md`）。
標記紀律：**FACT**＝本盤 file:line／實跑輸出；**PROPOSAL**＝建議待裁；
**UNVERIFIED**＝本沙箱不可達。

---

## 0. 令狀（owner 12/07 pivot directive，逐條編號引用）

| # | 令（摘要） |
|---|---|
| R1 | 轉向：第二方法論＝**TDD**（非 Kanban），作為 Profile 機制的方法論壓力測試 |
| R2 | 證明目標（verbatim）：「證明現有 Profile 機制能在不修改核心架構、不引入方法論專用分支的前提下，承載與 Superpowers 不同的方法論」 |
| R3 | 反偏置令（verbatim）：「不要為了完成任務而預設答案是可以。如果 TDD 不適合，也請提出證據及替代方案」 |
| R4 | 身分定律：身分＝**顯式、可重現**的證據載體 |
| R5 | 觀測≠身分：觀察到 fail→edit→pass 序列**不得**成立 TDD 身分（ADR-0006 決策 1/3 之鏡）；未辨識者誠實留 `unrecognized`；行為相似性只準以 grammar_scoped 觀測陳述 |
| R6 | 對稱性：設計（非代碼）第三個 fake 方法論，其 grammar/identity/workflow **形態皆不同**，證明機制非 bespoke |
| R7 | 範圍：單 Run 平面——無 Cross-Run／Project／Board |
| R8 | 基線：superpowers golden 44/44＋fakeflow/fake-runtime 對稱套件在設計時實跑留證＝`docs/evidence/v011-tdd/baseline-golden.txt` |

既有法律已把 TDD 釘成「不可宣稱」的典範案例——本刀壓測的正是「究竟還能說
什麼」：**FACT** `contracts/semantic-pipeline.md` §18 規範例（:557-566）已
明文以 TDD 為例：序列「MAY surface as methodology-neutral observed
activity SEQUENCE rows… NEVER a TDD-conformance claim」且「The only honest
identity route for TDD remains `declared` (Path A)」；`docs/adr/0006-...md`
決策 3（:50-53）以「像 TDD」為推論平面永久關門的具名例；
`docs/architecture/methodology-evidence-profile.md` §6（:150）以 TDD 為
Path A「零自帶載體」例。**先例不是空白，本刀是第一次把該例走成真註冊路徑。**

---

## 1. TDD 研究：形式方法論 × agent 會話可觀測性

### 1.1 方法論本體（外部教義，逐字引用見 `docs/evidence/v011-tdd/BECK-LAWS.txt`）

- **Beck 循環（2002）**：RED（寫一個會失敗的測試）→ GREEN（剛好讓它過的代碼）
  → REFACTOR（消重複、測試仍綠）；金律「Never write a line of code without
  a failing test」。
- **Martin 三律**：①無失敗測試不得寫生產代碼；②測試只寫到「剛好失敗」為
  止（編譯失敗＝失敗）；③代碼只寫到「剛好通過當前失敗測試」為止。

**結構判讀（FACT→分析）**：三律全是**跨事件排序約束**（「存在一筆早於且觸發
本筆代碼寫的失敗測試」）——沒有任何一族既有 grammar（5 族皆單事件
byte→hit 判子，`profiles/__init__.py:95-107`）能承載此形態。這是本刀的
中心實證發現（§2-GRAMMAR 行）。

### 1.2 載體盤點：agent 會話事件流裡 TDD「有什麼」與「沒有什麼」

| 候選載體 | 事件流內形態 | 強度 | Argus 法律歸屬 |
|---|---|---|---|
| C1 fail→edit→pass 序列 | tool_call（測試命令）＋ result twin exit_code（`steps.py:333-355`）＋ artifact 寫（`artifacts_grammar.py:ARTIFACT_TOOLS`）＋ canonical seq 序 | **行為**載體 | **不得**成身分（R5＝ADR-0006 決策 1/3）；只準 sequences 觀測列（§18 規範例原文） |
| C2 「測試檔 mtime 早於源碼檔」 | mtime **不在** canonical 事件流（流帶自證 seq/ts/ISO）；檔案系統時鐘序≠因果序 | **弱**（且非事實流成員） | 不用——時鐘推論屬推論平面變體，關門（ADR-0005） |
| C3 commit 慣例（`test: …` 前綴、tiny-commit 序） | 若 commit 在 run 內執行→command text 可見（§20 neutral surface）；run 外 commit 不可見（migration §(c) 下限） | 外掛式（repo-plane 旁證） | 僅能作 claims/lines 觀測行；歸因＝activity 面（MEP §9），**永不**成身分 |
| C4 工作流宣告檔（CLAUDE.md/AGENTS.md/SKILL.md 內「先寫失敗測試」散文） | artifact path（檔名語法）＋ file content line（`^Never write a line of code…` 行形）——雙軸可 pin 的**落盤顯式文字** | **最強候選** | 與 superpowers 自己的載體**同構**（FACT：superpowers 身分＝marker TEXT regex `superpowers:[A-Za-z0-9]...`，`profiles/superpowers.py:74,515`＋skill 落盤語法族）——宣告≠遵守（§11 declared 型證據不構成 step）；成身分唯一路＝declared 通道（Path A） |
| C5 declared.toml 人工宣告 | 組態面（contracts §5） | 顯式、可重現（決定性讀 TOML） | 唯一合法身分路（§18 原文「remains declared」）；**但現行讀代碼走不通——見 §2-IDENTITY 與實證 E2** |

**與 superpowers 對照的結論**：superpowers 有**方法論原生的可指紋文字**
（marker token）；TDD 作為「觀念」沒有強制 token——它的 C4 載體取決於該
團隊是否把教義**逐字落盤**於指示檔。故 TDD 的 profile 必為
**identity 幾近全空、observation 面（若 sequences 落地）Rich** 的形態——
恰好是 MEP spec §4-4 降級矩陣中「grammar 命中但身份未解析→觀測欄在而
`methodology=unrecognized`」那一條關鍵 case 的真實人選。

---

## 2. 七平面能力審計（逐平面：現承載 → TDD 要求 → 複用/需通用擴充）

圖例：🟢 原樣可複用｜🟡 可複用但有如實下限｜🔴 需**通用**擴充（非方法論分支——
「記錄缺口不繞過」律；擴充本身必須方法論中立）。

| 平面 | 現承載（FACT 錨點） | TDD 要求 | 判定 |
|---|---|---|---|
| **EVENT PROTOCOL** | 9 kind 凍結（`argus/events.py:36-45`）；tool_call/tool_result/artifact 已攜帶測試執行、exit_code 雙生、檔寫事件與 seq | 序列事實的全部原料**已在流內** | 🟢 零擴充——R7 單 run 內無新事件需求（設計 §0 盤點同款結論）；紅線（§7.4 純讀取面）不動 |
| **RUNTIME** | activity maps（kanban 先例：名稱住 `maps/hermes.toml`，§21.2）；`check_grammars.CHECK_SUMMARY_GRAMMARS` **19 列全域 runner 表**（MEP §9 INVENTORY）已認 pytest/jest/rspec… 輸出形 | 「這是不是一次測試執行」＝**Activity 平面全域詞表**問題（MEP §9 owner 12/07 成文），TDD profile **不得**自帶 runner 辨認表 | 🟢 原樣——TDD 零 runtime 詞彙（無專屬工具名）；比 kanban 更中立（kanban 至少還撞 map bump，TDD 連這都不需要）；擴充 runner 表住 check_grammars 註冊族，與本 profile 正交 |
| **GRAMMAR** | 5 族單事件判子 contract_paths/lines/scripts/claims/checks（`profiles/__init__.py:95-107`、`GrammarBlock` :142-151）；實證 E4：**無 `sequences` 槽** | C4 落盤宣告行＝lines＋contract_paths **今天就能承載**（本刀 sketch 註冊綠，E1）；C1 循環排序＝**跨事件偏序**，5 族形態表達不了；derivator 若寫序就是方法論專用分支（R2 直接違反＋R15 源碼零字彙掃描） | 🔴 **需通用擴充 E-1＝P-092 `sequences` 槽**——ROADMAP:320 早已 owner 12/07 明文為「顯式宣告的 variability point（設計入冊、實作待零產物方法論需求）」，其存檔理據逐字＝「零標準產物方法論（**純 TDD**）的可觀測路徑」。**誠實發現：P-092 的第一個真實客戶就是本次 TDD pivot**（實證 E4＋ROADMAP:320「觸發條件…未成立」→本令使其成立） |
| **IDENTITY** | `fingerprint ∪ declared`（ADR-0002）；declared 支＝`interpretation.py:225` `elif name in FINGERPRINTS`——**FINGERPRINTS＝RuntimeSpec.fingerprints 聚合**（:75）；`identity.declared_ok` 旗標讀取代碼**零消費者**（實證 E2＋grep：僅 lint `profiles/__init__.py:290`） | TDD＝零指紋方法論：Path A 要成立，「declared_ok 且已註冊的 profile id」必須能餵 declared 判定 | 🔴 **需通用擴充 E-2＝declared_ok 讀側接線**：把 `name in FINGERPRINTS` 推廣為 `name ∈ (fingerprints ∪ registered declared_ok ids)`——方法論中立（不認識 tdd 三個字）、純 additive、有 demo 反例做負控制（`demo.py:82` 刻意用**未註冊**名 `kanban` 走 unrecognized，本刀後該行為必須不變）。注意：此缺口**不同於** S1 橋（§21.3，餵的是 fingerprints 表）；S1 對 TDD 反而**不需要**（零指紋者無可餵入）——K2 設計刀的橋不服務本 pivot，兩案正交，如實分帳 |
| **WORKFLOW** | `phases`＋`phase_order`（declared 詞表，kanban 九態先例 §21.1）；`skill_steps` 可空→如實 stage-direct（spec §2:71）；evidence_classes 閉合詞表 | red/green/refactor 三相宣告＋循環 order_notes 走既有 §11 形；TDD 無編號 skill→`skill_steps={}` **合法缺席** | 🟢 原樣——「空 block 合法」有 kanban 前例（claims/checks 誠實空，`hermes_kanban.py:330`）；本刀 sketch 六段全過 lint（E1） |
| **CONFORMANCE** | pins 行↔test_id＋反例（`ConformanceBlock` :165-173；收集期存在性律 §20）；MEP §9：profile 只準**引用**全域 runner 列不得複製 | TDD 每行（宣告檔路徑、教義行形、序列規則）各需 pin＋近反例（例：「讀過測試檔但沒跑」不成 RED；「先 code 後 test 也綠」不成循環）；序列規則的反例要能釘「順序不匹配→零命中」 | 🟢 原樣——慣例全沿用；唯 sequences 的 pin 語法要在 E-1 落地同刀定義（coverage 矩陣不能留空槽） |
| **GATING** | 閘值域兩值 lint 綠（實證 E1 以 grammar_scoped 註冊成功）；但 wire 只有 identity_scoped 一支——`evidence_plane_open(None)=False`（實證 E3；`steps.py:1326-1338` docstring 明文「ABSENT methodology is CLOSED」）；§18 grammar_scoped 分支＝**P-091 未接線**（design §S3＋§20 自宣告「belongs to the P-091 knife」） | TDD 的主用法恰是「身分未解析也要出觀測欄」（§18 那句話：「身分未辨識，但這些落盤被觀察到了」） | 🔴 **需通用擴充 E-3＝P-091 grammar_scoped wire 分支**—— ROADMAP P-091 節自認未閉腿①；非 TDD 專屬：任何 Path B/identity-empty profile 共用此支。無 E-3 時 TDD 觀測欄**全惰**（kanban K1「registered-not-surfaced」同款下限，§21.3 結尾判例） |

**審計總結**：7 平面中 3🟢＋1🟢(event)＋3🔴——三個 🔴 全部是**已立帳的
通用變異點**（P-092 sequences、declared_ok 讀側＝新登帳缺口、P-091 grammar
_scoped 接線），**零個**需要方法論專用分支。這正是 R2 想要的結構答案：
機制不缺「TDD 支援」，缺的是三個早已成文的中立插槽落地。

---

## 3. TDD Profile 提案（六段全宣告；PROPOSAL，非註冊動作）

> 載體＝`argus/profiles/tdd.py`（未來刀）。以下為完整宣告內容——**空段合法**
> （缺席≠零，spec §2:83）；每行帶 cite；本刀已在 live 碼上驗證該形態
> register() 綠（實證 E1，轉錄 `tdd-profile-probe.txt`）。

```yaml
meta:   {version: 1, id: tdd, stability: candidate, display_name: "Test-Driven Development",
         labels: {…EN 文案住 copy-en 法…}, view_hints: []}        # S4：hints 無系統，如實空
identity:
  version: 1
  fingerprints: []            # 零指紋＝Path A 本體（MEP §6:150 以 TDD 為名的原文案例）
  declared_ok: true           # 現行讀側無消費者（§2-IDENTITY 缺口）——E-2 前如實惰
grammar:
  version: 1
  contract_paths:
    - {pattern: '(^|/)(CLAUDE|AGENTS)\.md$', cite: "C4 載體＝本安裝 skill 檔形（FACT: ~/.hermes/skills/**/SKILL.md 實存；CLAUDE.md/AGENTS.md 形=本倉無此檔，G7 如實標 UNVERIFIED）"}
  lines:
    - {kind: doctrine, pattern: '(?i)^(never write a (line of )?code without a failing test|…three laws 逐字變體…)',
       cite: BECK-LAWS.txt S1/S2}
  scripts: []                 # 無 TDD 專屬 CLI——誠實空（負決定性宣告，artifacts_grammar 同款紀律）
  claims:
    - {kind: workflow-declaration, pattern: '(?i)\b(write a failing test (first|before)|red[- ]green[- ]refactor)\b',
       cite: "Beck 2002／Martin 三律（claim-only：宣稱不是驗證，§2:64）"}
  checks: []                  # 全域 runner 表住 check_grammars（MEP §9 平面歸屬法）——profile 不得自帶
  # sequences: (E-1 落地後) 同 command 失敗→源碼寫→同 command 成功，偏序規則，
  #   載體＝Canonical Event Protocol（ROADMAP:320 原文），逐列 cite §18 規範例
workflow:
  version: 1
  phases: {red: "law 2", green: "law 3", refactor: "Beck step 3"}
  phase_order: [red, green, refactor]     # declared 詞表——非每 run 宣稱（§2:72 同款法律）
  skill_steps: {}                          # 無編號步驟→stage-direct，不杜撰
  evidence_classes: [test-run, source-edit]
conformance:
  version: 1
  pins:  # 每語法行↔1 test；sequences 的 pin 與反例同刀（§2-CONFORMANCE）
    - {grammar_row: "lines[0]", test_id: "tests/test_v011_tdd.py::test_doctrine_line_positive"}
    - {…claims[0]／paths[0]／每序列規則各一…}
  counterexamples:
    - {rule: TDD-IDENT-01, test_id: "…::test_sequence_never_ids"}     # R5 機械化：循環形跡全命中 run 的 methodology 仍=tdd-declared 或 unrecognized，永不因行為變 tdd
    - {rule: TDD-INERT-01, test_id: "…::test_zero_drift_golden"}        # 註冊 tdd 對既有 44 腿零觀測字節（kanban registered-not-surfaced 判例同款）
gating: {version: 1, observation_gate: grammar_scoped}   # 正確宣告（lint 綠＝實證 E1）；wire 分支待 P-091（E-3）
```

### 四個特別檢查問題（owner pivot 令內嵌要求，逐條正面回答）

1. **身分載體顯式且可重現嗎（R4）？**——在**目前碼**上：否。declared 通道
   存在且決定性（§5 TOML、`load_declared`），但 corroboration 判子
   `name in FINGERPRINTS`（`interpretation.py:225`）把零指紋註冊者擋在門外
   （實證 E2）。`fingerprints=[]` 的「指紋位元組決定性」問題本身不存在
   （空表＝零掃描，無假陽性面）；declared 來源「存在嗎」——存在且有契約
   （§5）有測試（fake_methodology SP-STRONG-02 反例路徑），唯其值域今天＝
   「有指紋者」。**結論：可重現性已具備，顯式性卡在 E-2 一條線。**
2. **fail→edit→pass 能否建立身分？**——**不能，且這是設計正確的**：R5＝
   ADR-0006 決策 1（行為相似性永不成身分）＋§18 規範例對 TDD 逐字禁止。
   它**應該**以 grammar_scoped 觀測列 surfaced（E-1＋E-3 後），措辭受
   §18「observed/not observed」主語法約束。本刀把它釘成反例 pin
   （TDD-IDENT-01）而非宣稱。
3. **identity 空但 observation 富的 profile 合規嗎？**——**是**：spec §2:83
   「六段全部 optional」、§4-4 降級矩陣明文該組合（「grammar_scoped 命中
   但身份未解析→觀測欄在而 methodology=unrecognized＝§18 新閘門的關鍵
   case」）。TDD 是此矩陣條目的**第一個真實（非 fixture）住戶**——這也
   正面回補了 P-091 出口條件「loader 需一份真實 profile 走通雙軸才算驗證」
   的未閉腿。
4. **「未辨識」時用戶看到什麼？**——`methodology=unrecognized`（§3 單一名詞）
   ＋一般 Run/Event 視圖（ROADMAP 原則 9）＋（E-1/E-3 後）標著
   「observed TDD-shaped sequence facts, identity not established」的
   grammar_scoped 欄；宣告命中（C4）時多一條 `declared` evidence 行——
   **資料不丟、不誤標**（§3 明文）。

---

## 4. 測試與驗收計畫（含 R6 假方法論對稱性設計——本刀只設計，零代碼）

### 4.1 第三個 fake：`faketdd`（test-only fixture，住 `tests/fixtures/faketdd/`）

對稱性證明（R6）＝同一機制承載**三種形態**而核心零分支：

| | fakeflow（現存） | hermes-kanban（現存註冊） | **faketdd（新，本設計）** |
|---|---|---|---|
| Path | C（marker 指紋） | C（mutating-args 指紋） | **A/B（零指紋＋declared_ok）** |
| identity | fingerprints regex | tool_call event_scope regex | `fingerprints=()` |
| grammar 主力 | scripts/lines | lines(args 內容) | **lines＋(sequences, E-1 後)** |
| gating | identity_scoped | identity_scoped | **grammar_scoped** |
| workflow | stage-direct | phases 九態 | phases 三相循環 |
| wire key | 無 | `<id>_evidence`（K2 後） | `faketdd_evidence`（同鍵族） |

### 4.2 測試矩陣（實作刀 T1–T10；每條先錨本刀基線）

| # | 斷言 | 基線錨 |
|---|---|---|
| T1 | faketdd 六段（sequences 除外）register() lint 綠→已在本刀 live 碼實跑綠（E1） | probe |
| T2 | 對既有語料**零字節漂移**：golden 44 腿 byte-equal、aggregate 不動 | `040c9591` pin＋kanban INERT 判例 |
| T3 | 註冊 faketdd 後 `FINGERPRINTS` roster 仍 `{"superpowers"}`（E-2 屬 declared 集合非指紋表→**不觸** §21.3 凍結釘 :181/:377——兩案正交的機械證明） | 實證 E2＋fake-runtime 14 綠 |
| T4 | 降級矩陣（spec §4-4 逐條）：declared "faketdd"＋E-2 前→unrecognized＋declared evidence；E-2 後→methodology=faketdd；grammar 段缺席→欄缺席非空 | §4 rule 4 |
| T5 | inertness 雙臂：同 faketdd profile 在 fake-runtime 臂（產同 canonical 形態 tool_call/artifact/result）觀測多重集**逐位元組相等**（portability golden 先例 `test_v010_m2_port.py`） | §20 中立法 |
| T6 | 亂序重放：含 RED→edit→GREEN 形跡的事件流 shuffle→sequences 觀測列**同解**（偏序規則決定性，§4-5 升格例） | spec §4-5 |
| T7 | 反例釘：(a) 只宣告檔無循環形跡→觀測欄有 declaration 零 sequence 列；(b) code→test 逆序→零 RED 列；(c) 全程綠無失敗→零列（「觀測缺席＝欄缺席」非「判定服從」——§11 unobserved 非負面判定律） | R5 機械化 |
| T8 | **R5 紅線釘**：任何 grammar×事件命中組合（含全序列命中）→ `methodology` ∉ {"tdd"} 除非 declared；比較元組零 grammar 輸入（§3 紅線＋R-9 lint 對象擴至 profiles/ 照舊） | ADR-0006 |
| T9 | source 掃描：steps/query/interpretation/app/collector/storage 零 "tdd"/"red-green" 字彙（R15 擴展名冊，kanban 字彙掃描判例同款）；`argus/profiles/tdd.py` 是唯一 tdd 字彙家 | K1 diff-audit 判例 |
| T10 | web：名冊平面化自動出 faketdd 列（M7 pool-5 FACT）＋`tdd` 名若註冊，stats by_methodology 免代碼新增 | design C10 |

驗收＝R8 基線三項全綠（本刀已跑：44/44、14、1235+1）＋ T1–T10 全落地。

---

## 5. 判定與缺口/風險帳（A/B/C 三問，逐條有據）

**A. 現有 Profile 機制對 TDD「足夠」嗎？——部分：註冊面足夠，判讀面三處不足。**
足之處（實跑）：六段 lint 全綠、五族中 3 族直接承載 TDD 的落盤宣告語法、
workflow/gating/conformance 零改動可填（E1/E3/E5）。不足之處全在**判讀側
三條既有帳**（見 B）。

**B. 最小通用擴充＝3 條，全為已立帳的中立變異點，零方法論分支：**
- **E-1｜P-092 `sequences` 槽**（ROADMAP:320 已入冊設計； loader 校驗併
  P-091 代碼段；本 pivot＝其觸發條件首次成立）。
- **E-2｜declared_ok 讀側接線**（`interpretation.py:225/231` 值域由
  FINGERPRINTS-key 推廣為「指紋 ids ∪ 註冊 declared_ok profile ids」；
  interpretation.py 有 hash-pin→依檔案內 UPDATE 慣例重釘＋論證——v0.0.6
  「F-DECLARED-CARRIED-RULINGS」同類觸碰判例在檔）。**本刀新發現**——
  不在既有 S1/K2 選項書內，應入 §21 後續契約節或新 §22。
- **E-3｜P-091 grammar_scoped wire 分支**（§20 自宣告歸 P-091 刀；§18
  隨刀轉 OWNER-approved）。
  三條互不重疊、合起來仍無一行為 TDD 寫（T3/T9 釘）。

**C. TDD 是否「正確的測試」？——是，且是三個假設裡唯一能殺死 bespoke 的那個；附如實保留。**
- 論據一：Kanban 型（檔案/args 載體）第二方法論只重複 superpowers 的形狀
  （marker→identity_scoped 欄）——通過它證明的「可擴展」可以是假的。TDD
  強迫機制回答**最難的組合**：identity 空＋跨事件序＋閘 grammar_scoped＋
  runner 辨認被 MEP §9 明文趕回 activity 面——六段裡四段走非預設分支。
- 論據二：三條缺口全是**舊帳非新病**（P-092/P-091 早已成文；E-2 是舊
  Path A 宣稱 `MEP §6:150` 與讀碼的落差）——機制骨架（註冊/lint/凍結/退訂/
  雙門同表/降級）對第四方法論**零痛**（E1/E5）。
- 如實保留（R3 反面功課）：若 owner 不批 E-1/E-3，純 TDD 只剩「宣告檔
  lines 觀測欄」一軸，循環面永不可說——此時**更好的第二方法論＝BDD/
  Gherkin**（`.feature` 檔 path＋`Given/When/Then` 行形＋`@tag` 慣例＝五族
  全走得過、零新槽；外部決定性語法密度證據與 Spec Kit/OpenSpec 同級
  MEP §8.3 表形）；次選＝Spec Kit/OpenSpec（Q6 原案，MEP §8 兩塊草圖現成）。
  三者本質是「同一個 marker 形狀的第四第五例」——證明機制**加載體**能力，
  不證明**加形態**能力。此即「TDD 不適合時的替代方案」的誠實邊界：替代
  案能過 R2 的字面，過不了 R2 的精神。
- **VERDICT：`SUFFICIENT-WITH-EXTENSION(3)`**（B 之 E-1/E-2/E-3；若只準
  做一條→E-2 最小、E-3 價值最高、E-1 已有設計書最不怕拖）。

### 缺口/風險帳（G 帳，續 K1/K2 序）

| # | 項 | 狀態 | 去向 |
|---|---|---|---|
| G1 | P-092 sequences 零實作，**TDD＝第一個真實客戶**（觸發條件自本令成立） | 開放→本刀正面引用 | 併 E-1 刀 |
| G2 | P-091 grammar_scoped wire 未接（§20 自宣告） | 開放 | 併 E-3 刀 |
| G3 | declared_ok 零讀側消費者（Path A「declared 才有值」宣稱在碼上不成立）——**本刀新發現，實證 E2** | 新登帳 | contracts 契約節＋E-2 刀；先例法＝「記錄缺口不繞過」 |
| G4 | S1 橋 roster 釘（§21.3）——對 TDD **正交不需要**（實證 T3），但 hermes-kanban 的 surfacing 仍卡它 | 開放（K2 屬案） | K2a，與本刀不相依 |
| G5 | MEP §9 誘惑帳：TDD 天然想往 profile 塞 runner 表——**法律違規高發區** | 以反例釘預防（T7c＋R-9 lint） | 實作刀 conformance |
| G6 | excerpt 截斷對 C4 長散文行的誤判（§4 Full-Text 律）：判測須走 raw 一跳 | 既有法律已覆蓋 | 實作照 §4 做，無新帳 |
| G7 | 「宣告檔＝業界 convention」的 cite 品質：CLAUDE.md/AGENTS.md 在本倉**不存在**（實測 ls 零命中；本安裝的 SKILL.md 檔形實存＝近親載體），其行形 regex 在真實語料未親測（本倉 fixtures 無此形態） | UNVERIFIED→實作刀須先收真實樣本補 cite（M8「引證不到不上線」律） | 實作刀 T7 前置盤查 |
| G8 | fakeflow 現住 RuntimeSpec 門非 Profile 門（fixture 文檔自陳）——對稱性表 4.1 的 fakeflow 行是形態對照非同門對照 | FACT 如實記 | 可選收編 faketdd 走純 Profile 門＝機制新覆蓋，非必需 |

---

## 6. 本刀紅線自證（docs-only）

- 觸碰檔全集（＝git diff 名冊）：本檔、`docs/evidence/v011-tdd/*`（基線跑檔、
  probe 轉錄、BECK-LAWS.txt、golden 44 legs＋manifest、PDF）、
  `docs/superpowers/plans/2026-12-07-argus-v0011-ledger.md`（本刀行）。
  **代碼/contracts/openapi/web 零觸**——探針以 throwaway 進程跑（E 帳
  轉錄檔自證），repo 無殘留。
- 基線（R8）：golden 44/44 aggregate `040c9591…`（==K1 現態釘）、
  對稱套件 14 passed、全盤 1235+1（`baseline-golden.txt` §1-3 實跑轉錄）。
- opencc：本刀新增內容零簡體；契約引文逐字照檔。
- 批準邊界：E-1/E-2/E-3 三案＋「TDD 留任 vs BDD 換將」屬 owner 裁——本刀
  不翻旗、不實作、不註冊。
