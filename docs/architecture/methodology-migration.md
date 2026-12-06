# Methodology Evidence Profile — 遷移盤點與風險（migration inventory）

> 狀態：**設計基礎（未來版本）**——本檔不排入 v0.0.9 scope，僅登記「現在在哪、
> 要去哪、路上會踩到什麼」。規格本體見
> `docs/architecture/methodology-evidence-profile.md`；上位法律見
> `docs/adr/0006-identity-observation-inference.md`（Proposed）。
> 盤點基準：REPO branch 基準 commit `d4cddbf`（行號以此為準，遷移刀開工時須逐條複驗）。

## 1. 現況：一個方法論的詞彙分散在五個地方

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

`argus/check_grammars.py`（127 行）：:78 `CHECK_COMMAND_CLASSES`、
:98 `CHECK_SUMMARY_GRAMMARS`（8 行 pytest/…/tsc；R15(3)「加框架＝一行＋一 pin」）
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
| M-7 | **前端 hard-code 移除破渲染** | ⑤ | P3 才動 web/，且雙態文案驗收（unrecognized∧有觀測欄，Q4 裁決後實施） |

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

## 6. 開放問題（逐字同 ADR-0006，請 Roy 裁——本檔零自裁）

1. **Q1（契約）**：`evidence[].type` 兩型法是否明文凍結為身分平面專屬（拒絕 grammar 成為第三型）？——研究報告強烈建議「是」（§8 規則 1）。
2. **Q2（閘門）**：`observation_gate=grammar_scoped` 的 §18 amendment 是否批准立約？（不批則 Path B 全併入 Path A：外部方法論必先宣告才有觀測欄。）
3. **Q3（欠帳）**：ADR-0003 顯示剖面欄現仍零實現——是否以 profile `meta` 段作為其唯一合法形態，並登記「前端 hard-code 移除」為 P3 驗收項？
4. **Q4（措辭）**：`unrecognized`∧觀測欄在的雙態同屏，UI 主文案怎麼寫才不暗示「身分失敗＝資料失敗」？（§10「UI 措辭非契約」條文下這是呈現層決定，但值得先立慣例。）
5. **Q5（衝突法）**：兩個 grammar-only profile 命中同一位元組時，觀測面要不要類比 `ambiguous` 的彙總態，還是永遠僅靠出處並列？
6. **Q6（首發）**：P2 的第一個外部 profile 選誰——Kiro 式 SDD（研究報告示範）、GitHub Spec Kit（`.specify/` 語法）、還是 owner 自己工作流裡真實出現的某個？
