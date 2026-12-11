# Argus Profile Specification v1 — 設計書（DESIGN ONLY）

**刀型**：docs-only design knife（零代碼 diff；本檔為唯一設計交付）
**基線**：tip `eaca53a`（v0.0.10.3 knife-2）。golden wire `ok: 44 responses`、
`GOLDEN-SHA256 1f41b393728fe6c6…`（現行態——skill 舊文記 040c9591 屬 v0.0.10.1
時代常數，本刀如實記錄已合法的刀間漂移）；symmetry 14P；full **1257P+1S**。
原始輸出＝`docs/evidence/v0104-profilespec/golden-run/`。
**裁決集**（依 owner 反偏見法，先枚舉再選）：SUFFICIENT / SUFFICIENT-WITH-EXTENSION(n) / UNSUITABLE-ALTERNATIVE-PROPOSED
**本案裁決**：**SUFFICIENT-WITH-EXTENSION(4)**——既有 Profile 六區塊系統已能承載
brief 十項中的絕大部分；需要且只需要四個擴充（§6 E1–E4），不需要新架構。

---

## 0. 一句話

**客戶端模型負責 Understand, Name & Author；Argus 負責 Validate, Match, Observe, Verify。**
界面就是一張**封閉 schema 的 TOML 檔**——而這張檔的物件形狀在
`argus/profiles/__init__.py:119-194` 已經存在並且已被 lint。本設計的主調是
**EXTERNALIZE（把已設計好的內部結構外部化），不是 INVENT**。

## 1. 十項 ↔ 既有區塊：keep / extend / add 對照

| brief 項 | 既有承載（file:line） | 處置 |
|---|---|---|
| 1 Identity（名稱/描述/目的/適用情境） | `MetaBlock.display_name/labels`（:126-127）；名字語義在 §3 open-string methodology＋§21.1「names live in runtime map」 | **extend meta v2**：+`description, purpose, applicability[]`（純陳述欄，永不進 matcher——§20 runtime-neutrality law :708-729） |
| 2 Structure（階段/順序/依賴/分支/循環/回退） | `WorkflowBlock.phases/phase_order`（:157-159）＋觀測面 `order_notes`（steps.py:115）＝**只有線性序** | **extend workflow v2**：新增 `edges[]`（型別化，§3）——這是本設計最大的新槽 |
| 3 Steps（目的/行為/輸入/輸出/完成條件） | `skill_steps` 描述符（StepLayer：step_id/title/status/evidence/observable，openapi :2261-2310） | **extend**：step 行 +`purpose?`、+`done_when`（引用 verification/artifact 行 id，不寫自由文字條件） |
| 4 Artifacts（檔案/內容/用途/必要性） | 觀測面 `grammar.contract_paths`（路徑即認，§15 :341「未列路徑＝不認」）；期待面**無槽** | **add workflow.artifacts 槽**：行＝{phase_ref?, cite→grammar 行 id, purpose?, requiredness}——**引用 grammar 行，不重複 pattern**（X1 反重複釘） |
| 5 Verification（驗證方式/通過條件/證據） | `grammar.checks`（含 `requires_zero_failure`，:150）＋讀面 `verifications` | **extend checks 行**：+`phase_ref?`（錨到步驟）；通過條件已由行語義表達，不新造語言 |
| 6 Quality Criteria | 無第一級槽；最接近＝checks＋claims 行 | **add（刻意最小）**：`quality[]` 行＝{statement（陳述）, enforced_by?→check/claim 行 id}；**無 enforced_by 者 UI 必須如實標 `unspecified`**——品質標準不許假裝有機械檢查 |
| 7 Roles & Tools | 觀測面 worker lanes（run stages）；宣告面**無槽** | **add workflow.roles**：{role, responsibility?, tools[]}——UI 泳道 `lane_by: role` 的依據；worker↔role 對應是**觀測**，永不反推 |
| 8 Exceptions（失敗/重試/替代路徑） | 觀測面 rework 三訊號道（§17）；宣告面**無槽** | **由 edges 型別承擔**（retry/rollback/branch 邊即替代路徑；`max_attempts?` 僅為陳述，不產生判定）——**不新造 block** |
| 9 Completion（整體完成條件） | `run_status.end_reason`（觀測）；宣告面**無槽** | **add workflow.completion**：{requires: verification/artifact 行 id[], note?}；觀測端完成判定法律不動（§10 ladder、iron law 1） |
| 10 Provenance（來源/模型/版本/核可） | `ConformanceBlock.provenance`（str，:173） | **extend meta v2**：`provenance{generated_by?, model?, approved_by[]?, authored_from_run?}`——核可紀錄是**結構**，不再是一串 prose |

區塊集合**維持六個**（owner 11/28 裁決 3「blocks 模組化、可缺席、各自獨立版本化」原樣）。

## 2. 檔案格式評估與定案

| 候選 | 判定 |
|---|---|
| **TOML（stdlib tomllib）** | ✅ **定案**。與 `declared.toml`（§5，現行唯一資料檔通道，先例完整：檔缺＝空集、不報錯）同格式同族語法；tomllib 為 stdlib——後端（非 profiles 葉）import 不破 stdlib-only 釘（`test_v0081_evidence.py:659-665` 的 AST 帽只罩 `argus/profiles/__init__.py`，葉本身**不動**） |
| JSON Schema 當執行期驗證器 | ❌ 違反 §19:604-606「零 runtime schema validator」。但 **JSON Schema 保留為生成器契約面**：一份Published schema＝客戶端模型的 prompt 源與離線 lint 依據（註冊期 lint 仍是唯一法律執行點） |
| 自創 DSL | ❌ 第二語法＝第二事實源（§19:591-592 禁第二 store 的同型罪）。 |
| YAML | ❌ 需 PyYAML 入後端執行期路徑，且語法歧視（tab/anchor）不利安全——放棄 |

**unspecified 紀律**（brief §一末句的機器形態）：宣告面上「未指明」只有兩種合法寫法——鍵**缺席**（推薦）或顯式 `stated = "unspecified"`；空字串、空清單在 lint 即紅（regex 非空律同族）。UI 對缺席槽一律渲染 `unspecified` chip，**不得渲染成「無」或留白**（那是把不知道裝成知道——v0.0.10.2 那批『裝知道』在宣告面的同型）。注意語義分層：鐵律 2 的「缺席不造值」管**觀測面**；宣告面的缺席＝「profile 未承諾」，兩者在 UI 上必須用不同詞（`Not observed` vs `Unspecified`）。

## 3. Workflow Representation——型別邊（本設計的核心新譜）

`workflow.edges` 行（全部引用同檔節點 id，節點 id 在檔內唯一，lint 強制）：

```toml
[[workflow.nodes]]  id = "plan"        # 既有 phases 升格：名稱+描述照舊，+id
[[workflow.nodes]]  id = "review"
[[workflow.nodes]]  id = "gate"  kind = "gate"        # 節點型閉集：task|gate|join|fork
[[workflow.edges]]  from = "plan"   to = "implement"  kind = "sequential"
[[workflow.edges]]  from = "a"      to = "b"          kind = "parallel"    # 同組並行用 join/fork 節點表達，parallel 僅為同層標記
[[workflow.edges]]  from = "implement" to = "review"  kind = "branch"  condition_ref = "quality:2"   # 條件必須引用 verification/quality 行 id，自由文字禁止（brief 二.末條）
[[workflow.edges]]  from = "review" to = "implement"  kind = "retry"     max_attempts = 3?   # 循環的唯一合法形態：標記邊
[[workflow.edges]]  from = "gate"  to = "plan"        kind = "rollback"
```

**註冊圖律**（lint 期，全在 loader→既有 validate() 門後加函數）：
G1 邊端點必須存在；G2 `sequential+branch+join/fork+gate` 子圖必須是 DAG（循環僅以 retry/rollback 標記邊存在——可判定「設計意圖循環 vs 宣告錯誤」）；G3 rollback 目標必須在 DAG 序中先行；G4 每個 gate 至少一條 verification_ref；G5 completion 引用只準指向已宣告行。
**邊只有二值語義（宣告了/沒有）**；不引入權重、概率、置信（§2:46-47 confidence 禁令延伸到宣告面——這是新紅線句，§7 A5）。

## 4. UI 消費設計——語義面與呈現面分離

**a. view_hints 外部化（激活死欄位）**：`MetaBlock.view_hints`（:128）**現存零消費者**（唯一引用是 `web/src/runRow.ts:33` 的註解「P3 owns that lane——do NOT grow a…」）——本設計把 P3 驗收項落地為封閉詞彙表：
```
lane_by = "worker" | "role"          layout = "rail" | "dag" | "strip"
tone = "ok-first" | "risk-first"     emphasize = [node-id…]
```
**b. 投影函數（純、確定、無模型）**：`ui_plan = project(profile.workflow + view_hints, steps 觀測)`——流程圖/DAG/進度/泳道全由資料生成；「不得以方法論名稱硬編碼 UI」由此成為**結構性事實**而非紀律口號。
**c. 硬編碼點遷移清單**（前端 audit 實查 11 處，逐處裁決）：

| 現況（file:line 摘） | 裁決 |
|---|---|
| `runRow.ts:36 SUCCESS_TONE_METHODOLOGIES=["superpowers"]` 名字色調表 | **remove**→profile meta tone 槽 |
| `RunDetail.tsx:1019-1028` 唯一承載插槽掛死 SuperpowersWorkflow | **replace**→投影器按 layout 槽選承載（superpowers 例＝rail） |
| `stepsModel.ts:45-48` BOOTSTRAP/META 字面組 | **move**→profile `reserved_groups`（後端 steps.py 現行保留名**不動**，wire 增組名清單欄位） |
| `theme.css:333 .sp-*` 命名空間 | **rename** `.wf-*`（superpowers 假髮一版 alias） |
| `SuperpowersWorkflow.tsx` 整檔 | **freeze-then-retire**：過渡期保留為 superpowers 專屬 legacy arm，K5 投影器上線後轉適配殼 |
| `stepsModel.ts:222 delegate_task` 工具名字面 | **keep（豁免）**：這是 runtime 面事實非方法論面——遷入 runtime 地圖常數（ADR-0003 ruling「names live in runtime map」） |
| `sddEvidenceModel.ts:39-40` SDD 區塊常駐 | **replace**→`<profile_id>_evidence` 鍵族（§5:142-144 已預命名） |
| 狀態詞表/五詞彙/divergence 面（audit 二.4 全部 8 面） | **keep verbatim**——誠實呈現面是資產，本設計一字不改 |

**d. 預期 vs 實際差異面**：五態詞（Completed/Failed/Running/Status unconfirmed/Not observed）＋progressModel `declared, not yet observed` 全部照用；新增只有：DAG 上**未走過的宣告邊＝灰實線**、**retry/rollback 邊被觀測走過＝現行 recovery-arc 機構按邊渲染**（機制複用，非新譜）。

## 5. 客戶端生成契約（Author）

1. **觸發**（skill 側，default 政策＝待批項 §9-C）：run 結束且**零擬合**時提示一次「要不要把這次流程登記成 Profile？」。
2. **生成**：prompt 由 published JSON Schema 導出（元件目錄教訓同款：schema→prompt 自動生成，人不手抄）。模型必答四件事：命名＋目的＋相位切分＋每相位「做到時會看到什麼」；**其他一切欄位準缺席**（unspecified 合法）。幻覺高壓區（grammar pattern）**不要求模型發明天線**：優先引用既有語法行 id；無可引用者標 `unspecified`，留待 bootstrap 從真實事件長出。
3. **匯入之門**：`argus import-profile <file.toml>`（與 `python -m argus.backend.importer` 同族的離線工具；**不開 HTTP 端點**——端點名要進 PINNED_OPS 凍結表，成本無必要）。落點 `$ARGUS_DATA/profiles/<id>.toml`（目錄缺＝空集，§5 先例同語法）。
4. **位置法**（ADR-0006 Alternative rejected 條款）：profile 檔必須住**觀察者側**（Argus 資料目錄），永不隨事件/會話攜帶——本設計天然滿足。
5. **候選態與自我驗證隔離**（brief 三.7）：
   - 匯入預設 `meta.stability = "development"`（OTel 三級既有詞表!）——**development 檔的 fingerprints/edges 由門加載但不進辨識讀路**（K2 bridge 的讀閘：僅 `beta|stable` 參與辨識）；
   - `authored_from_run` 必錄：該 run 的 preview **永遠標注「生成自本次 run」**，不計入印證次數；
   - 升級 `beta` 需 ≥1 次**非生成 run** 的擬合命中（升級由人下 `--approve`，核可紀錄入 provenance——「no self-approval」形態）。

## 6. 四項擴充（SUFFICIENT-WITH-**EXTENSION(4)** 的 n=4）

| # | 擴充 | 觸面 | 既有法律要求 |
|---|---|---|---|
| **E1** | TOML 檔承載：非葉 loader（`argus/backend/profile_files.py`）＋import-profile 工具；葉目錄**零改** | 新檔案×2 | §19 承載裁決需 owner 修訂（§7 A1）；import-direction/AST 釘自動滿足 |
| **E2** | workflow meta/edges/quality/roles/completion 槽（資料類延伸＋圖 lint G1–G5） | `argus/profiles/__init__.py`（**非紅線**，六區塊正主） | 註冊即 lint 語義不變；built-in 兩 Profile 以 block v1 原樣共存（版本化缺席律） |
| **E3** | wire 增鍵：`steps.graph`（節點/邊宣告投觀測）＋`profile_meta`（UI 投影所需最小集）——**additive、dark**（無 v2 profile 存在＝鍵缺席＝現行位元組） | openapi＋query.py steps_view | RE-PIN 程序（H4 先例雙側等值證明）；property-roster 釘追加；§12 tuple 絕不入（§11 law） |
| **E4** | 辨識橋：外部 profile 的指紋可達 identity 面——**既有債務**（§21.3，roster 釘 `set(FINGERPRINTS)=={"superpowers"}` owner-frozen，選項 a/b/c 已備） | `steps.py` 讀閘＋roster 釘 re-pin | 選項 b（registry→FINGERPRINTS 派生＋stability 閘）**是本設計的必選解**，否則 §5 候態無處擱置 |

## 7. 需要 OWNER 修訂的法律條款（逐字提案，核可前本設計全部擱置）

- **A1**（§19:582-586＋`profiles/__init__.py:35-36` docstring）：`「純 Python 承載」→「純 Python 承載為內建 Profile 之形態；外部作者存在後，資料檔經註冊門匯入——『註冊即 lint、零 runtime validator』語義原樣保持」`。§19 本體逐字不動（additive-append 律），修訂以 §23 新節登記（§22 先例形）。
- **A2**（§19:604-606）：確認 loader 住後端、葉目錄 stdlib-only 帽維持——**無文字改動，屬裁決確認**。
- **A3**（§21.3 bridge）：同意 E4 走選項 b，`test_extensibility_fake_runtime.py:181/:377` roster 釘依 re-pin 程序換形（`⊇ {"superpowers"}`＋stability 閘腿）。
- **A4**（新增紅線句）：宣告面同受 confidence 禁令（本設計 §3 已內建；登記為條文一句以防後續刀走樣）。
- 現行紅線**全數零動**：events/collector/storage/normalizers/ingest、contracts §1–§22 verbatim、golden digest（`1f41b393…` 在 E1–E3 dark 期間**可證明不變**：空目錄 digests byte-equal 腿）。

## 8. 完整範例——superpowers Profile（資料檔形態）

```toml
[meta]                      # 現行值 1:1 外部化（WORKFLOW/PHASE_ORDER @superpowers.py:88-109）
version = 2                 # v2 = 本設計槽位集
id = "superpowers"
stability = "stable"
display_name = "Superpowers"
description = "Skill-driven development: brainstorm → plan → TDD → review → verification."
purpose = "把 agent 開發過程變成可審計的工程流程"
applicability = ["多步驟軟體開發", "需要 review/gate 的交付"]
view_hints = [{ lane_by = "worker", layout = "rail", emphasize = ["implement", "review"] }]
groups = ["bootstrap", "meta"]              # 保留組外部化（E2）
[meta.provenance]
generated_by = "hand-ported"                # M2 port，非模型生成
approved_by = ["owner 12/07「把 superpowers 做出來再跟原版對照」"]

[[identity.fingerprints]]
pattern = '(?i)skill_view\("superpowers:|superpowers:[a-z-]+'   # :42 _MARKER_RE verbatim
cite = "argus/adapters/superpowers.py:42@8b51f41"
declared_ok = true

[workflow]                                  # 六相位真實值（design/plan/setup/implement/review/finish）
[[workflow.nodes]] id = "design"     label = "Brainstorm & design"
[[workflow.nodes]] id = "plan"
[[workflow.nodes]] id = "setup"
[[workflow.nodes]] id = "implement"
[[workflow.nodes]] id = "review"
[[workflow.nodes]] id = "finish"
[[workflow.nodes]] id = "ship-gate" kind = "gate"
[[workflow.edges]] from = "design"  to = "plan"       kind = "sequential"
[[workflow.edges]] from = "plan"    to = "setup"      kind = "sequential"
[[workflow.edges]] from = "setup"   to = "implement"  kind = "sequential"
[[workflow.edges]] from = "implement" to = "review"   kind = "sequential"
[[workflow.edges]] from = "review"  to = "implement"  kind = "retry"      # rework 迴圈的宣告面
[[workflow.edges]] from = "review"  to = "ship-gate"  kind = "branch"  condition_ref = "verification:ledger-check"
[[workflow.edges]] from = "ship-gate" to = "finish"   kind = "sequential"
[[workflow.requirements]] node = "setup" requirement = "optional"          # worktree 非必經
[[workflow.artifacts]] node = "plan" grammar_ref = "contract_paths:0" requiredness = "required"   # SDD_PLAN_ROOT 引用不重複
[[workflow.artifacts]] node = "implement" kind = "test-run" requiredness = "required"
[[workflow.verification]] id = "ledger-check" grammar_ref = "checks:0"     # CHECK_SUMMARY_GRAMMARS R15(2)
[[workflow.quality]] statement = "gold 絕不規則自輸出" enforced_by = "verification:ledger-check"
[[workflow.quality]] statement = "每刀 committed-state 復跑"                # 無 enforced_by → UI 標 unspecified
[[workflow.roles]] role = "planner"  tools = ["skill_view:writing-plans"]
[[workflow.roles]] role = "implementer" tools = ["terminal", "patch"]
[[workflow.roles]] role = "reviewer" tools = ["delegate_task"]
[[workflow.completion]] requires = ["verification:ledger-check", "artifact:plan"]
[grammar]  # contract_paths/lines/scripts/claims/checks——行內容與 M2 抽取源逐字同（cite 逐行，§20 zero-restated 法）
[conformance] version = 1   # pins/counterexamples 維持測試釘對賬

```
UI 讀法（同檔資料的三種動態面孔）：DAG 流程圖（nodes+edges 渲染，retry 邊
虛線迴弧＝現行 recovery-arc 機構按邊畫）；進度條（v0.0.10.3 strip 換食
project() 輸出——計數法律原樣）；泳道（lane_by=worker 時＝現行 WorkflowLanes，
lane_by=role 時按 roles 槽分組）。**三張臉零方法論字彙**，全部由本檔驅動。
```

## 9. 分刀建議（**按風險排序**，非依賴拓撲——熱/凍表面先動、Diff 最小）

| 刀 | 內容 | 風險面 | 依賴 |
|---|---|---|---|
| **K0** | Owner 批 A1–A4＋本檔入 contracts §23 附錄節（純 append） | 零代碼 | — |
| **K1** | E4 辨識橋（steps.py 讀閘＋roster 釘換形 DECLARED AMENDMENT）——最凍的表面、最小 diff，先做先爆 | **高**（redline-adjacent＋owner-frozen pin） | K0 |
| **K2** | E2 workflow/meta v2 槽＋圖 lint G1–G5（`profiles/__init__.py` 純擴充；內建 Profile 以 v1 缺席律共存） | 中（非紅線，但讀面三-site 釘要跑） | K0 |
| **K3** | E1 TOML loader＋import-profile CLI＋候選態門（development 檔加載不進辨識）；dark 證明腿＝空目錄 golden digest byte-equal | 中（後端新模組×2） | K2 |
| **K4** | E3 wire additive（steps.graph / profile_meta，dark）＋**RE-PIN 決定點** | 中（openapi 雙釘） | K2；批覆見 §10-B |
| **K5** | UI 投影器＋§4c 遷移清單逐點執行（P3 驗收項結案；SuperpowersWorkflow 轉 legacy 殼） | 低（web，golden 無涉） | K4 |
| **K6** | `argus-profile-forge` skill（prompt＝schema 導出＋TOML 範本＋匯入指引） | 低（倉庫外側） | K3（schema 定稿） |

並行軌：K2 ∥ 不可能（K3 需 K2 槽）；K5 設計可與 K4 並行起草。
**明確不在本案**（反範圍蠕變）：runtime schema validator；profile marketplace/簽名分發；
confidence/擬合分數；UI 主題引擎；自動 learning/自動改檔；`/api/v1/profiles` 端點。

## 10. OWNER 待批登記（僅真未決項）

- **A. A1–A4 法律修訂**逐條簽（本設計全部前置於此）。
- **B. K4 的 RE-PIN 授權**（可提前給「簽可即 RE-PIN」形如 H4 先例，免得刀間卡等）。
- **C. forge 觸發預設**：「零擬合時問一次」（推薦）vs「每次開發任務都可手動觸發」。
- **D. 內建 superpowers 名稱顯示**：維持（推薦，§1 表第 1 行）vs 純簽名化。

## 11. 交付要求對賬（brief 四.1–7）

1 完整 Specification＝§1–§3＋§8 範例；2 Workflow Representation＝§3；3 UI 消費＝§4；
4 客戶端生成＝§5；5 相容性分析＝§6–§7（blocker×10 全部有歸宿：4 條轉為法律修訂提案、
6 條由設計順勢滿足）；6 Superpowers 範例＝§8（名稱/相位/grammar cite 均取自真實碼
`superpowers.py:88-109,42`，未發明明星）；7 分刀與遷移＝§9（高風險先行＋回退點：K1 revert
即全案 dark、K3 起有資料檔後回退需連同 `$ARGUS_DATA/profiles/` 一併歸零——reversible-step
順序備註）。

*本刀代碼 diff＝0。等待 owner 審查。*
