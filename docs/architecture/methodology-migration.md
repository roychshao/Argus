# Methodology Evidence Profile — 遷移盤點與風險（migration inventory）

> 狀態：**設計基礎（未來版本）**——本檔不排入 v0.0.9 scope，僅登記「現在在哪、
> 要去哪、路上會踩到什麼」。規格本體見
> `docs/architecture/methodology-evidence-profile.md`；上位法律見
> `docs/adr/0006-identity-observation-inference.md`（**Accepted**——owner 2026-12-06
> 六裁決，逐字檔 `docs/instructions/2026-12-06-v009-owner-decisions.txt`）。
> 盤點基準：REPO branch 基準 commit `d4cddbf`（行號以此為準，遷移刀開工時須逐條複驗）。

## 1. 現況：一個方法論的詞彙分散在五個地方

> **術語注記（12/06 controller 裁決）**：本節沿用「Adapter descriptor」等現行
> 源碼詞彙作**歷史盤點**；「methodology adapter」為誤稱，正名＝Methodology
> Evidence Profile（ADR-0006＋裁決 3），詳 §7(d)——本刀僅成文，零代碼改名。

「新增一個方法論」今天實際要動的描述面——同一份方法論知識被切成五處，
沒有一個「profile」把它們收攏（研究報告 §1.3 盤點所獲）：

### ① Adapter descriptor（身分＋工作流段）

`argus/adapters/superpowers.py`（455 行，純資料＋決定性純函數）：

| 位置 | 內容 | 目標歸屬（profile 段） |
|---|---|---|
| :42 `_MARKER_RE` | 指紋 regex `superpowers:[A-Za-z0-9][A-Za-z0-9._-]*` | `identity.fingerprints[]` |
| :127 `WORKFLOW` / :149 `PHASE_ORDER` | 15 skills→6 phases 拓撲 | `workflow.phases` / `phase_order` |
| :170 `RULES` | 偵測規則表（含 `counterexample_fixture` 欄，:175/:180 引用 test 名） | `conformance.counterexamples[]` |
| :235 `EVIDENCE_CLASSES` | 10 類閉合觀測詞表 | `workflow.evidence_classes[]` |
| :255 `SKILL_STEPS` | 11 skills 步驟表（逐字英文標題） | `workflow.skill_steps{}` |
| :450 `STAGE_DIRECT_SKILLS` | 4 個 stage-direct skill | `workflow.skill_steps{}`（如實不杜撰面） |

### ② evidence_grammar tables（語法段）

`argus/evidence_grammar.py`（525 行；R15 placement law 宿主）：

| 位置 | 內容 | 目標歸屬 |
|---|---|---|
| :102 `SDD_PLAN_ROOT` / :114 `SDD_CONTRACT_FILES`（compile 出 `SDD_CONTRACT_PATH_RE`） | contract path 根 | `grammar.contract_paths[]` |
| :145 `LEDGER_LINES` / :190 `FIX_ROUND_RE` | 7 型 ledger 行形 | `grammar.lines[]` |
| :329 `SDD_SCRIPTS` | 5 scripts（mechanical 層） | `grammar.scripts[]` |
| :364 `WRITE_CHANNELS` / :390 `APPEND_CHANNELS` | 兩條 file-landed 承載通道 | `grammar`（通道語法，matcher 同模組留存） |
| :470 `CLAIMS` | prose 宣稱行（claim-only 層） | `grammar.claims[]` |
| :211 `_mask_shell_text` | costume 防護語法視圖 | 跨 profile 強制機制（R-1，留共用函數庫） |

### ③ check_grammars（驗證摘要語法）

`argus/check_grammars.py`：`TEST_OBSERVED_PATTERN`＋`CHECK_COMMAND_CLASSES`＋
`CHECK_SUMMARY_GRAMMARS`（v0.0.10 M8 起 **19 行**＝7 行 starter
pytest/…/tsc ＋ 12 行 cite-verified runner 擴充 rspec/phpunit/dotnet/
maven-surefire/gradle/gtest/ctest/prove/mix/unittest/nose2/mocha，每行
帶 `cite`（URL＋擷取日，JOURNAL＝docs/evidence/v010-m8/JOURNAL.md）；
R15(3)「加框架＝一行＋一 pin」＋M8「無 cite 不上線」）
→ 目標 `grammar.checks[]`（框架中立面亦可留全域表——細則屬實作刀，
本檔只釘「同一知識不許有第二份事實來源」）。

### ④ Query gates（閘門段——§15 現行 identity_scoped 的代碼形態）

`argus/backend/query.py`：:44 `from ..evidence_grammar import
EVIDENCE_METHODOLOGIES`、:1129 `if f["methodology"] in EVIDENCE_METHODOLOGIES`
（`evidence_grammar.py:109` 註冊表 `frozenset({"superpowers"})`）。
→ 目標：閘門判定讀 `gating.observation_gate`（per-profile），
`EVIDENCE_METHODOLOGIES` 遷為 profile 屬性（研究報告 §9 P2）；
`argus/steps.py:1467` 的註解所指 caller 側套用點同步改讀 profile 迭代。

### ⑤ Web copy tables（呈現段——ADR-0003 裁決 5 欠帳的前端形態）

- `web/src/stepsModel.ts:156` `recognitionCopy`（四態＋ambiguous 文案表）
- `web/src/views/RunDetail.tsx:90,:832`（import＋methodology 字串 hard-code 分叉點）
- `web/src/views/SuperpowersWorkflow.tsx`（專屬視圖：:632 `SddEvidenceList` 家族）
- `web/src/evidence.ts:27` `findEventByFingerprint`、:50 `isDeclaredRef`
  （指紋 drill-down 靜態出處）

→ 目標：`meta.labels`/`view_hints` 驅動的 profile registry（P3），
取代 import 特定 methodology 字串的 hard-code；drill-down 家族沿用。

**註冊縫現況**：`argus/backend/runtimes_registry.py` `RuntimeSpec` 五片
（:207-208 fingerprints/workflows 欄）——目標加第六片 `profile`。

## 2. 目標態對照（一句話版）

五處散落 → `argus/profiles/<id>.py` 六段一本檔冊＋registry 第六片橋接；
衍生碼改迭代 profile 行（源碼零方法論字彙的 R15 掃描對象順帶擴到 profiles/）；
前端分叉由 `meta.view_hints` 驅動。三平面語義零變動（ADR-0006）。

## 3. 相容性風險與緩解（遷移刀必讀）

| # | 風險 | 觸發面 | 緩解（既有慣例升格） |
|---|---|---|---|
| M-1 | **Byte-compat goldens**：收攏重構動到 RunDetail 任何欄的字節 | wire 全家（steps/sdd_evidence/tasks/rework/recognition） | 重構前後 golden 逐欄 byte-identical 為**驗收定義**（「翻案只准加態不准改舊態」同款紀律）；`classify_recognition` 舊呼叫點金剛沿用 |
| M-2 | **RE-PIN 協議**：`tests/test_storage_migration_v006.py` 的 hash-pin 表（檔案合法觸碰者須在檔內 RE-PIN＋理由） | 任何遷移刀觸碰被 pin 的 Core 檔案 | profile 平移**應零觸碰**被 pin 檔；若確需觸碰，依該檔頭「owner: whichever blade legitimately edits these files re-pins inside」協議照走，禁靜默改 pin |
| M-3 | **契約文字釘**：`contracts/semantic-pipeline.md` §2 同字串釘選指紋 regex（:43）；anchor tests（`tests/test_backend_interpretation.py`、`tests/test_contracts.py`） | identity 段平移 | regex 字串**逐字搬運**，契約行不動；錨點測試必須保持綠（本 docs 刀已以 pytest 證明 append-only 未觸及） |
| M-4 | **API shapes**：`sdd_evidence` 等既有 READ key 更名／挪位 | web＋openapi | 名稱凍結（破約紅線，profile 規格 §5）；新 profile 走 `<id>_evidence` 新名族；required lists 位元組凍結（R7/ADR-0004 feature-probe） |
| M-5 | **Grammar rows 漂移**：平移時「順手修語法」 | ②③ 全部表 | 平移 commit 禁語義改動（diff 只準 move）；drift check（SKILL_STEPS 52/52 慣例）與 provenance 欄跟隨 |
| M-6 | **雙寫**：profile 與舊表並存期間內容分叉 | 過渡期 | 單一適配點（profile 優先、舊表兜底，或反之一——定一個、寫進遷移刀計畫）；禁止兩處各自演化 |
| M-7 | **前端 hard-code 移除破渲染** | ⑤ | P3 才動 web/，且雙態文案驗收（unrecognized∧有觀測欄；Q4 已裁——裁決 5 定原則，字串於 P3 定案） |

## 4. 順序與取捨（owner 已裁的部分照錄，未裁的留 §6）

1. **Superpowers ＝ 第一份完整 profile（Path C 基準）**：六段全填的容器壓力測試；
   **驗收＝行為 byte-identical golden**（§3 M-1）——價值不在新能力，
   在證明 profile 放得下最重現狀。
2. **SDD 家族（Kiro 式／Spec Kit）為下一梯（Path B 原型）——但只在真實使用脈絡出現時**：
   語法行必須來自 owner 工作流**實際出現**的落盤慣例或官方 docs（出處釘 cite），
   不得憑規格想像先建空剖面（研究報告 §6.3、Q6）。
3. **「名氣不換覆蓋」明文規則（no credibility-for-coverage trade）**：
   一個方法論「有名」**不構成**註冊理由；每個 profile 段只能被「已被觀察的
   載體」或「可引用的官方語法」餵養。沒有真實語法的 profile ＝不註冊
   （寧可留在 `unrecognized`＋一般視圖——ADR-0002 Consequences 的正確形態）。
4. **分階段（每階段獨立可停、全部 additive，研究報告 §9 採納）**：
   P0 docs（本刀）→ P1 Registry 收攏（superpowers 平移＋golden）→
   P2 grammar_scoped 閘門＋第一個 Path B profile → P3 呈現分叉（view_hints
   驅動）→ P4 一致性套件出廠（coverage/assertion 矩陣＋challenge 慣例）。
   任何階段停駐不破約（欄全 optional、profile 缺席＝舊行為）。
   **各階段的目標版本歸屬由 owner 排程，本檔不定版本號。**

## 5. 誤判風險清單（研究報告 §7.2 全表有效）

R-1 costume 位元組／R-2 檔名碰撞／R-3 跨 run 污染／R-4 宣告 typo／
R-5 雙語法衝突／R-6 截斷誤判／R-7 binary 殘差／R-8 觀測讀成 compliance／
R-9 grammar 誤接回 identity（**ADR 級紅線**，ADR-0006 決策 1＋§18 red line）／
R-10 雙臂語法漂移——遷移每一刀開工前重讀該表；profile 文件如實列殘差面。

## 6. 開放問題 → 裁決狀態（owner 2026-12-06 六裁決，逐字檔 `docs/instructions/2026-12-06-v009-owner-decisions.txt`；Q→裁決映射：Q1→1、Q2→2、Q3→3、Q5→4、Q4→5、Q6→6——映射非單調，審計回溯以 ADR-0006 文末映射表為準）

1. **Q1（契約）**：`evidence[].type` 兩型法是否明文凍結為身分平面專屬（拒絕 grammar 成為第三型）？——研究報告強烈建議「是」（§8 規則 1）。**→ 已裁（裁決 1）**：「Identity: accept only Deterministic Fingerprint or Explicit Declaration.」兩型法凍結為身分平面專屬，grammar 永不入身分。
2. **Q2（閘門）**：`observation_gate=grammar_scoped` 的 §18 amendment 是否批准立約？（不批則 Path B 全併入 Path A：外部方法論必先宣告才有觀測欄。）**→ 已裁（裁決 2）**：「Observation: allow "grammar_scoped", not restricted by whether Identity is confirmed.」批准立約且明文解除身分綁定；代碼閘門拓寬的落地衝擊見 §7(a)。
3. **Q3（欠帳）**：ADR-0003 顯示剖面欄現仍零實現——是否以 profile `meta` 段作為其唯一合法形態，並登記「前端 hard-code 移除」為 P3 驗收項？**→ 主問已裁（裁決 3）**：統一註冊單元採納，「blocks modular, optional, independently versioned」——profile `meta` 段即顯示剖面欄唯一合法形態。**殘留已裁（owner 12/06「Q3可動」）**：「前端 hard-code 移除」升格為 P3（profile 化階段）驗收項，登記載體依 CHECKLIST 慣例（每驗收項＝commit＋test 雙證據，從本節除名）；本檔 §1⑤ 與 M-7 盤點的分散點即驗收清單來源。**→ 已結（2026-12-12，K5 刀）**：「前端 hard-code 移除」驗收完成——純投影器 `ui_plan = project(workflow + view_hints, steps observation)` 上線（結構性無方法論名分支，原始碼釘約束）；view_hints 封閉詞彙啟動（lane_by/layout/tone/emphasize，各 ≤16）；§4c 遷移清單執行（runRow 名→色表移除改狀態驅動、RunDetail 載兵改由投影器依 layout slot 揀選、stepsModel 預留組 wire-first 解析、方法論專屬載兵全刪——Roy 12/12「不用保留向後相容」裁決，web/src 零殘留）；reserved_groups additive+dark wire（schema 側 RE-PIN bc1c7a42→3df540ba，執行期 golden 1f41b393… 位元組等值）。雙證據：K5 commit＋test（前端 vitest 981 全綠含零殘留/無名釘；後端 pytest 1369 passed/9 skipped 含 wire dark leg）。
4. **Q4（措辭）**：`unrecognized`∧觀測欄在的雙態同屏，UI 主文案怎麼寫才不暗示「身分失敗＝資料失敗」？（§10「UI 措辭非契約」條文下這是呈現層決定，但值得先立慣例。）**→ 已裁原則（裁決 5）**：身分與觀測證據明確分欄、部分證據永不得呈現為方法論服從成功；慣例句法已有（§18「身分未辨識，但這些落盤被觀察到了」），逐字文案屬 P3 呈現層，受裁決 5 約束定案。現行文案審計結果見 §7(b)（乾淨）。
5. **Q5（衝突法）**：兩個 grammar-only profile 命中同一位元組時，觀測面要不要類比 `ambiguous` 的彙總態，還是永遠僅靠出處並列？**→ 已裁（裁決 4）**：「multiple profiles may render in parallel; keep provenance; no automatic arbitration」——出處並列、零自動仲裁、不引入觀測面彙總態；與 §18 co-occurrence law 逐字一致。
6. **Q6（首發）**：P2 的第一個外部 profile 選誰——Kiro 式 SDD（研究報告示範）、GitHub Spec Kit（`.specify/` 語法）、還是 owner 自己工作流裡真實出現的某個？**→ 已裁方法（裁決 6）**：「prioritize researching SDD methodologies with actually obtainable data; evaluate Spec Kit and OpenSpec; do not fabricate evidence」——首發改採資料驅動評估，Spec Kit 與 OpenSpec 評估初版見 `docs/architecture/methodology-evidence-profile.md` §8；**仍開放（殘留）**：「P2 首發選誰」的最終定案待 owner 對該評估背書（本刀依「名氣不換覆蓋」規則 §4.3 不自裁）。

## 7. owner 裁決 vs 既有架構衝突清單（裁決附帶法律：「Where implementation or existing architecture conflicts, list the problem and its impact; do not alter these principles.」）

### (a) 裁決 2（grammar_scoped）vs 現行代碼閘門——最實質的一條衝突

**現狀代碼**：觀測面閘門是**身分全等縫**（identity-membership seam），不是 §18 批准的 per-profile `observation_gate` 屬性——

- `argus/evidence_grammar.py:109`：`EVIDENCE_METHODOLOGIES = frozenset({"superpowers"})`，檔頭註解（:103-108）明言「The RunDetail wire derives sdd_evidence ONLY for a run whose methodology resolves to one of these ids」；
- `argus/backend/query.py:44` import 該縫、`:1129` `if f["methodology"] in EVIDENCE_METHODOLOGIES:` 才呼叫 `steps.derive_sdd_evidence`；
- `argus/steps.py:1465-1470` 註解確認閘門在 **caller 側**套用：「The methodology gate (EVIDENCE_METHODOLOGIES, applied by the caller) is what keeps a run outside the evidence-grammar roster from ever paying this face」。

**行為後果**：今天一個 `methodology == unrecognized`（或註冊名之外）的 run，即使其事件流裡布滿已註冊外部語法的 verbatim 命中（例如 `openspec/changes/*/proposal.md` 落盤），**零個 sdd 式證據面會渲染**——wire key 直接缺席。裁決 2「not restricted by whether Identity is confirmed」在契約層已生效，在代碼層是**未兌現的承諾**：閘門的輸入域（身分字串 ∈ 常集合）與裁決 2 要求的輸入域（profile 註冊 ∧ 語法命中）不同構。

**兌現所需（未來代碼刀，見 §8）**：把單一全等測試拓寬為「`methodology ∈ identity_scoped 名單` ∨ `∃ profile: gating.observation_gate == grammar_scoped ∧ 該 profile 語法在本 run 事件流 ≥1 命中`」；superpowers 系既有欄位走 identity_scoped 分支**行為零變動**（§18「changes NOTHING for them」＋本檔 M-1 golden 法律）。

**會改變的測試**：`tests/test_v0081_evidence.py::test_wire_absent_for_non_superpowers_run`（:708）——其「ordinary run carries NO sdd_evidence key」的斷言在外部 grammar-only profile 註冊後必須改述為「**無任何已註冊剖面命中**的 ordinary run 仍零證據欄」，並新增「命中已註冊 grammar_scoped 剖面 → `<profile_id>_evidence` 在欄而 `methodology=unrecognized`」的正向降級矩陣 case（profile 規格 §4.4 已預書該關鍵 case）。既有 superpowers 金剛與 byte-golden 全數不動（M-1）。

### (b) 裁決 5 vs 現行前端文案——審計結論：乾淨，但有一條命名紅線要記帳

逐檔審計（現行渲染字樣）：

- `web/src/stepsModel.ts:146` 「Run end observed; no decisive evidence of a registered methodology observed」、:149-150 「not yet decidable」、:288 「counts are never completion evidence」——觀測主語，無服從斷言；
- `web/src/views/RunDetail.tsx:61` 「unobserved is never a failure claim」、:370 「Methodology ladder — adapter evidence」＋:375 recognized tier 以 success 色渲染——**識別分層**（recognition tier）的上色，非 conformance 判定；裁決 5 在未來 grammar_scoped 欄同屏時要求此色譜不得延伸成「方法論合格」語義（實作刀驗收項）；
- `web/src/views/SuperpowersWorkflow.tsx:577` 「no event surface can evidence it」、:593 「step evidence = event-level observation — count is never completion evidence」；
- `web/src/sddEvidenceModel.ts:67` 「Not observed」、:72 claim-only「claims alone: the warning shape」。

無任何現行文案把部分證據讀成方法論服從成功——裁決 5 對**現狀**零衝突；衝突面只在**未來**：新增 `<profile_id>_evidence` 欄時，標題動詞必須是 observed/not observed（§18 red line），禁出「conforms / 遵循 X」句式。

### (c) 裁決 6 vs 檔案觀察限制——外部剖面可觀察性的結構下限

兩臂的檔案事實都來自 **run 內的工具呼叫承載**（v0.0.7 設計「雙臂 artifact 產出端」：`docs/superpowers/specs/2026-12-03-argus-v007-design.md` §1——normalizer 與 live mapper 從完整 args 抽檔案宣告成 `artifact` 事件；§15 grammar placement law 讀的是事件流，不是工作目錄）。因此：**run 開始前就存在於 repo 的 Spec Kit／OpenSpec 產物（先前 `openspec init` 出的 `openspec/config.yaml`、早已提交的 `.specify/` 與 `specs/` 樹）對觀測面不可見**——一個 run 若只「讀」這些檔而沒在 run 內寫，事件流零承載 → grammar_scoped 欄依鐵律 2 整個缺席（這是誠實的缺席，不是漏報）。對照 superpowers 之所以全綠：其載體（marker、ledger 寫入）本來就發生在 run 內。評估含義（計入 `methodology-evidence-profile.md` §8 資料可用性）：Path B 剖面的**命中率上限受制於「方法論使用是否恰發生在被觀察的 run 內」**；若 owner 需要「repo 級靜態掃描」當補充資料源，那是新的觀察平面擴充（現行契約 events/collector 零 diff 紅線之內不可行），須 owner 另開指令——本清單如實登記，不代裁。

### (d) 「methodology adapters」術語誤稱（owner 命名問題 12/06，controller 裁決；非六裁決之一，登記於此供審計）

**裁決**：`argus/adapters/` 的「adapter」一詞是誤稱——該包內的代碼**不是 GoF Adapter**（不包物件、不做介面轉換適配），而是**決定性 run→解釋欄位的 Translator／Mapper**，經 registry 分派。真正的 Ports & Adapters 邊界住在 **collector／normalizers**（raw payload→canonical event 的適配層）。

**證據（現行代碼，逐檔引）**：

- `argus/adapters/superpowers.py:73` `detect_superpowers(run, children=None)` 與 `:101` `classify(run, children=None)`＝模組級純函數；`classify` 的返回是 `dataclasses.replace(run, methodology="superpowers", stages=stages)`（:113，另 :98 同款 `replace(stage, kind=…, name=…)`）——**資料重寫，非介面適配**；
- 包內零共享 Protocol／ABC：`argus/adapters/__init__.py`＋`superpowers.py` 以 `class|Protocol|ABC` 掃描＝0 命中（無類宣告、無繼承）；唯一的同名 nominal Protocol 是 `argus/interfaces.py:60` `MethodologyAdapter`（structural typing），但其文件字串自證「a pure neutral-Run -> methodology-shaped-Run **rewriter**」，且只被 `tests/test_interfaces.py:46` 的 isinstance 結構檢查使用——生產路徑不經它；
- 分派是**資料驅動經 registry**：`argus/backend/runtimes_registry.py:73` 直接 import `_MARKER_RE/SKILL_STEPS/WORKFLOW`，`argus/backend/interpretation.py:149-165,:216-217`（`_fingerprint_hits` → `min(fp_adapters)`）——新增方法論＝註冊一列資料，非實作一個 adapter 類；
- 真 Ports&Adapters 邊界對照：`argus/interfaces.py:55` `canonicalize(raw: RawEvent) -> CanonicalEvent | None`（事件層 port）＋ `argus/backend/normalizers/hermes.py`、`collector/mapper.py`（hooks→canonical 對映表）——raw→canonical 的適配在**那裡**，不在 `argus/adapters/`。

**術語退場**：per ADR-0006（三平面法）＋裁決 3（統一註冊單元），「methodology adapter」一詞退場，正名＝**Methodology Evidence Profile**；本檔 §1① 的「Adapter descriptor」標題即該誤稱的現存書面痕跡（保留作歷史盤點，不rewrite）。「目錄改名」（`argus/adapters/` → profile 形制落點）**明確遞延至未來代碼刀**（見 §8 第 5 項）——本刀 docs-only，零代碼移動。

## 8. 後續階段（待 owner 另開指令；**不屬 v0.0.9 scope**，本檔對版本歸屬零自裁）

裁決落地需要的代碼刀工作，依依賴序羅列（僅登記，不排程）：

1. **profile loader＋第六片**：`argus/profiles/` 模組慣例（stdlib-only、零 I/O）＋ `runtimes_registry.RuntimeSpec` 加 `profile` 片＋註冊即 lint（profile 規格 §4.1-4.2）。
2. **閘門拓寬**：§7(a) 的 grammar_scoped 分支進 `query.py` 呼叫側＋`test_wire_absent_for_non_superpowers_run` 改述＋降級矩陣新 case（§18 條文轉正的契約刀同步）。
3. **superpowers 平移基準**（Path C）：五處散落 → 一本六段 profile，驗收＝wire byte-identical（§3 M-1/M-3 金剛全部沿用）。
4. **第一個 Path B 剖面**：依 `methodology-evidence-profile.md` §8 評估結果由 owner 定案（Q6 殘留）＋前端 `meta.view_hints` 分叉（P3，hard-code 移除驗收登記已裁 12/06）。
5. **術語／目錄正名**（§7(d) 裁決的代碼面）：`argus/adapters/` 之名與其實（registry 分派的決定性 Translator）不符——改名或併入 `argus/profiles/` 形制屬**未來代碼刀**，須伴 goldens；docs-only 階段零代碼移動。

**Q7（新增，owner 12/06 追問暴露）**：grammar 模組五槽（contract_paths/lines/scripts/claims/checks）全以「標準載體」為前提——零標準產物的方法論只剩 Canonical Event 序列可觀測，但 sequence 規則目前無槽位。是否在 grammar 段增 `sequences`（事件類偏序規則，載體＝我們自己的事件協定）？影響面：profile contract rev＋§18 措辭＋loader 校驗器；不影響身分平面法律。
