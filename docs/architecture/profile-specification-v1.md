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
| 2 Structure（階段/順序/依賴/分支/循環/回退） | `WorkflowBlock.phases/phase_order`（:157-159）＋觀測面 `order_notes`（steps.py:115）＝**只有線性序** | **extend workflow v2**：`nodes[]`（含 `requiredness` 欄——REV2.1 起 optionality 住節點，`requirements` 槽廢止）＋型別化 `edges[]`（§3）——本設計最大的新槽 |
| 3 Steps（目的/行為/輸入/輸出/完成條件） | `skill_steps` 描述符（StepLayer：step_id/title/status/evidence/observable，openapi :2261-2310） | **extend**：step 行 +`purpose?`、+`done_when`（引用 check/artifact 的 `kind:id`，不寫自由文字條件——REV1-R2 形） |
| 4 Artifacts（檔案/內容/用途/必要性） | 觀測面 `grammar.contract_paths`（路徑即認，§15 :341「未列路徑＝不認」）；期待面**無槽** | **add workflow.artifacts 槽**：行＝{id, node?, path→grammar.path id, purpose?, requiredness}——**引用 grammar path 行 id，不重複 pattern**（X1 反重複釘；REV1-R2 統一形） |
| 5 Verification（驗證方式/通過條件/證據） | `grammar.checks`（含 `requires_zero_failure`，:150）＋讀面 `verifications` | **extend checks 行**：+`id`、+`node?`（錨到節點）；**期待面不再另立 verification 槽**（REV1-R2：v0 的 workflow.verification 與 grammar.checks 是同物兩名，消歧收攏到 grammar 側） |
| 6 Quality Criteria | 無第一級槽；最接近＝checks＋claims 行 | **add（刻意最小）**：`quality[]` 行＝{statement（陳述）, enforced_by?→check/claim 行 id}；**無 enforced_by 者 UI 必須如實標 `unspecified`**——品質標準不許假裝有機械檢查 |
| 7 Roles & Tools | 觀測面 worker lanes（run stages）；宣告面**無槽** | **add workflow.roles**：{role, responsibility?, tools[]}——UI 泳道 `lane_by: role` 的依據；worker↔role 對應是**觀測**，永不反推 |
| 8 Exceptions（失敗/重試/替代路徑） | 觀測面 rework 三訊號道（§17）；宣告面**無槽** | **由 edges 型別承擔**（retry/rollback/branch 邊即替代路徑；`max_attempts?` 僅為陳述，不產生判定）——**不新造 block** |
| 9 Completion（整體完成條件） | `run_status.end_reason`（觀測）；宣告面**無槽** | **add workflow.completion**：{requires: ("check:|artifact:")id[], note?}；觀測端完成判定法律不動（§10 ladder、iron law 1） |
| 10 Provenance（來源/模型/版本/核可） | `ConformanceBlock.provenance`（str，:173） | **extend meta v2**：`provenance{generated_by?, model?, approved_by[]?, authored_from_run?}`——核可紀錄是**結構**，不再是一串 prose |

區塊集合**維持六個**（owner 11/28 裁決 3「blocks 模組化、可缺席、各自獨立版本化」原樣）。

## 2. 檔案格式評估與定案

| 候選 | 判定 |
|---|---|
| **TOML（stdlib tomllib）** | ✅ **定案**。與 `declared.toml`（§5，現行唯一資料檔通道，先例完整：檔缺＝空集、不報錯）同格式同族語法；tomllib 為 stdlib——後端（非 profiles 葉）import 不破 stdlib-only 釘（`test_v0081_evidence.py:659-665` 的 AST 帽只罩 `argus/profiles/__init__.py`，葉本身**不動**） |
| JSON Schema 當執行期驗證器 | ❌ 違反 §19:604-606「零 runtime schema validator」。但 **JSON Schema 保留為生成器契約面**（REV1-R5 定稿其出身：見下） |

**單一同源契約（REV2-R5 修正——REV1 的宣稱被代碼證偽，收回不護短）**：
REV1 寫「唯一源=`_ROW_SLOTS`（現存）」；實查（本刀，VERIFIED）：
`_ROW_SLOTS`（`argus/profiles/__init__.py:85-102`）**只涵蓋 identity/
grammar/conformance 三區塊的 ROW 槽**；meta/workflow/gating 三區塊的欄位
requiredness 散在 `validate()` 碼內（:277-325 的逐欄 if），型別在 dataclass
預設值，enum 另有出處（`STABILITIES`/`OBSERVATION_GATES` 常數，:74-80 區），
regex 標記在**第二張表** `_REGEX_SLOTS`（:105-114）。以現狀直接生成 schema
必然夾帶第二份手寫定義——違反本契約自己的精神。
- **修正**：E2 建立**一張新的顯式註冊表 `FIELD_DOMAINS`**（block→slot/key→
  {type, requiredness, enum?/values?, format?, bounds?, plane=semantics|
  display}），涵蓋全部六區塊（含 dataclass 標量欄）；`_ROW_SLOTS`/
  `_REGEX_SLOTS` 由它**派生**（K2 重構，lint 行為逐字不變＋等值釘）；
  schema 生成器與等值釘都只讀 `FIELD_DOMAINS`——同源宣稱自此**為真**，
  因為它是一張表而不是一句話。
- `scripts/gen_profile_schema.py`（K2 資產，docs/script 非紅線）從
  `_ROW_SLOTS`＋槽型註解**機器生成** `docs/schema/profile-spec-v1.json`
  （JSON Schema draft 2020-12；TOML↔JSON 映射表寫進 schema 頂部
  `x-toml-mapping`：array of tables→rows、缺席→unspecified）；
- forge 的 prompt 由該 schema 文件生成（人不手抄）；TOML 驗證=既有
  validate()（不動）。
- **等值釘**：一支 pytest leg 雙向比對 schema 的 required/optional 全集
  vs `_ROW_SLOTS`——兩邊漂移即紅。schema 是 docs 資產：**零 wire、零
  openapi、零 RE-PIN**（本刀與全部後續刀皆然）。
| 自創 DSL | ❌ 第二語法＝第二事實源（§19:591-592 禁第二 store 的同型罪）。 |
| YAML | ❌ 需 PyYAML 入後端執行期路徑，且語法歧視（tab/anchor）不利安全——放棄 |

**unspecified 紀律**（brief §一末句的機器形態）：宣告面上「未指明」只有兩種合法寫法——鍵**缺席**（推薦）或顯式 `stated = "unspecified"`；空字串、空清單在 lint 即紅（regex 非空律同族）。UI 對缺席槽一律渲染 `unspecified` chip，**不得渲染成「無」或留白**（那是把不知道裝成知道——v0.0.10.2 那批『裝知道』在宣告面的同型）。注意語義分層：鐵律 2 的「缺席不造值」管**觀測面**；宣告面的缺席＝「profile 未承諾」，兩者在 UI 上必須用不同詞（`Not observed` vs `Unspecified`）。

## 3. Workflow Representation——型別邊（本設計的核心新譜）

**§3.0 引用紀律（REV1-R2）**：凡可被引用的宣告行必須自帶 `id`
（`^[a-z][a-z0-9-]*$`，檔內唯一，lint 強制）；引用一律寫成
`<kind>:<id>`，kind 封閉集 = {node, edge, artifact, check, claim, path,
quality}（path=grammar.contract_paths 行）。grammar 各行新增可選 `id`
槽（屬 E2 的槽位細節，非新擴充）。**禁自動序號 id**：加行會平移序號、
默改引用——這是簽名/釘值系統的老教訓。任何指向無 id 行的引用在載入
期即紅。

`workflow.edges` 行（全部引用同檔節點 id，節點 id 在檔內唯一，lint 強制）：

```toml
[[workflow.nodes]]  id = "plan"        # 既有 phases 升格：名稱+描述照舊，+id
[[workflow.nodes]]  id = "review"
[[workflow.nodes]]  id = "gate"  kind = "gate"        # 節點型閉集：task|gate|join|fork
[[workflow.edges]]  from = "plan"   to = "implement"  kind = "sequential"
[[workflow.edges]]  from = "a"      to = "b"          kind = "parallel"    # 同組並行用 join/fork 節點表達，parallel 僅為同層標記
[[workflow.edges]]  from = "implement" to = "review"  kind = "branch"  condition_ref = "check:tests-green"   # 條件必須引用 check/quality 行 id，自由文字禁止（brief 二.末條；REV1-R2 引用形）
[[workflow.edges]]  from = "review-gate" to = "implement"  kind = "retry"  on = "fail"  max_attempts = 3?   # 循環的唯一合法形態：gate 發出的標記邊（REV2-L4）
[[workflow.edges]]  from = "deploy-gate"  to = "plan"       kind = "rollback" on = "fail"  # 源必須是 gate、目標在前向圖先於源
```

**註冊圖律**（lint 期，全在 loader→既有 validate() 門後加函數）。REV1-R3 把
G1-G5 展開為完備九律（原五律全部保留，標 L 系）：
- **L1（=G1）** 邊端點必須是已宣告 node id；引用不存在＝紅。
- **L2（=G2）** **前向圖**（sequential/branch/join/fork-out 邊集）必須是 DAG；
  retry/rollback 是唯一合法後向邊，且不計入可達性與環檢測的前向集。
- **L3** fork/join 配對律：`kind=fork` 節點 ≥2 條前向出邊；這些分支**必須**
  匯聚到同一 `kind=join` 節點（入邊≥2），分支間禁互連（cross-edge），每個
  fork 分支上除 join 外不得再有第二 join 提前匯聚（一 fork 一 join）。
  parallel 標記邊僅允許存在於同一 fork→join 組內。
- **L4（REV2 精確定義，取代 REV1「同層」模糊語）** 後向邊（retry/rollback）
  的**源必須是 `kind=gate` 節點**（回頭決定是閘門的語義職責，task 節點無權
  宣告回頭）；目標必須是**在前向圖中存在一條到源節點的路徑**的節點。
  retry 與 rollback 的區分不在拓撲而在**語義宣稱**：retry＝「再跑一次這段，
  先前觀察不作廢」；rollback＝「這段的工作作廢」（觀察面據此可把該段區間內
  的實例渲染為 superseded 分組——僅標注，不改寫任何狀態法律）。
  目標端不得是 gate（回退到閘門無「重新執行」語義）。
- **L5** branch 出邊每條帶 `condition_ref`，**同組至多一條 `default = true`**；
  全組無 default 合法（語義見終止律 T3）。
- **L6（REV2 精確定義）** gate 節點：≥1 條 `check_ref`（grammar.checks 行
  id，全部引用＝合取）；出邊**每條必帶 `on = "pass" | "fail"`**（pass 集
  ≥1、fail 集≥0），on 的判據恆為該節點自己的 check_ref 集合；fail 邊之
  kind ∈ {retry, rollback, branch}，pass 邊之 kind ∈ {sequential, branch
  進組}。**`on=` 僅允許出現在 gate 的出邊**——非 gate 節點不得借用 pass/fail
  語法（否則「跑過」被偷偷渲染成「通過過」）。有進無出、或 check_ref 為空
  的 gate＝紅。
- **L7** 可達性：恰一個 entry（無前向入邊的 node），所有 node 自 entry 可達
  且全部可達某 terminal（無前向出邊，後向邊不計）。孤島節點＝紅——寧可
  讓作者刪掉它，不允許留一張畫不出路徑的宣告圖。
- **L8** 引用完整（=G5 擴大）：completion/quality/artifact 的每個 ref 必須
  指向存在且帶 id 的行（§3.0）。
- **L9 宣告二值律**：邊與槽只有「宣告了/未宣告」兩態；無權重、無概率、
  無置信（§2:46-47 禁令的宣告面延伸，登記為 §7 A4 的條文本體）。

**終止語義**（T 律，宣告與觀測各守各的面）：
- **T1** 宣告面不宣稱終止性：`max_attempts` 是**上限宣告**不是收斂保證；
  觀測重複數 > 宣告上限 → 渲染分歧徽標（現行 ordinal ×N 面＋一句宣告超限，
  復用機制非新譜）。退避無限迴圈由 L2+L4 的結構律排除，不由宣告「保證」。
- **T2** run 的實際終止永遠由觀測面 `run_status`（iron law 1）說——
  completion 槽是「方法論宣稱完成所需條件」清單，逐條渲染 verified/
  unverified/unobserved 三臉，**絕不合成單一「完成」判定**。
- **T3** 觀測走到 branch 組而無邊被印證、亦無 default 邊 → 宣告面語言僅
  「no declared path forward observed」；不得推斷卡死或失敗（缺席不造值）。

### 3.5 Artifact 識別（REV2-R4）——產物、檢查、檔案、非檔案產物的四角關係
一個 artifact 期待行 = `{id, node?, requiredness, condition_ref?, carries}`，
其中 **`carries` 是唯一的內聯表形** `carries = { kind = "<六值>", ref = "<row id 或 artifact_kind>" }`
（REV2.1：§13.4 舊「`carries.path = ...`」點號形作廢——同一概念只准一種
TOML 寫法，roster 由 FIELD_DOMAINS 的 sub-fields 定義）；
`carries` 封閉列舉六值＝grammar 五個 observation 族＋canonical artifact
事件，每值綁定**一個既有承載**（零新語法源，VERIFIED：`_ROW_SLOTS` grammar
五槽 @ profiles/__init__.py:90-96；artifact 事件 @ events.py:44）：
| carries | 指向 | 觀測時等於 | 證據類 |
|---|---|---|---|
| `path:<id>` | grammar.contract_paths 行 | 該路徑有被事件見證 | artifact |
| `line:<id>` | grammar.lines 行 | 該行形在 ledger/contract 被觀察 | artifact |
| `script:<id>` | grammar.scripts 行 | 該腳本被呼應（執行觀察） | tool-call |
| `check:<id>` | grammar.checks 行 | 該驗證執行且結果印證 | test-run |
| `claim:<id>` | grammar.claims 行 | 該宣稱行為被觀察 | git-commit |
| `event:<artifact_kind>` | canonical artifact 事件（path/kind/summary） | run 帶該產物事件 | artifact |
四角分工的法律：**實體檔案**由 path/event 兩類承載；**非檔案產物**（測試
結果、commit、verdict）由 check/claim 承載——artifact 概念是「產出物的期待
」的**統一引用名**，不是第五種事件、不是第二份證據。永遠分離的兩條線：
存在 ≠ 合格（principle 4：合格與否只有 check 行能說）、產出 ≠ 執行序
（carries 永不產生順序判定）。`requiredness=conditional` 必帶 condition_ref
（同 L5 律）。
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

1. **觸發**（skill 側，default 政策＝待批項 §10-C）：run 結束且**零擬合**時提示一次「要不要把這次流程登記成 Profile？」。
2. **生成**：prompt 由 published JSON Schema 導出（元件目錄教訓同款：schema→prompt 自動生成，人不手抄）。模型必答四件事：命名＋目的＋相位切分＋每相位「做到時會看到什麼」；**其他一切欄位準缺席**（unspecified 合法）。幻覺高壓區（grammar pattern）**不要求模型發明天線**：優先引用既有語法行 id；無可引用者標 `unspecified`，留待 bootstrap 從真實事件長出。
3. **匯入之門**：`argus import-profile <file.toml>`（與 `python -m argus.backend.importer` 同族的離線工具；**不開 HTTP 端點**——端點名要進 PINNED_OPS 凍結表，成本無必要）。落點 `$ARGUS_DATA/profiles/<id>.toml`（目錄缺＝空集，§5 先例同語法）。
4. **位置法**（ADR-0006 Alternative rejected 條款）：profile 檔必須住**觀察者側**（Argus 資料目錄），永不隨事件/會話攜帶——本設計天然滿足。
5. **Candidate Evaluation ≠ Recognition：兩面分離**（REV2-R3 修正承載體）：
   REV1 宣稱影子評估可依附 §18 grammar_scoped 平行面——本刀實查代碼，
   **該宣稱證偽（VERIFIED，非推論）**：
   - 平行面的實際實現是 `_evidence_view`（`argus/steps.py:1465` 閘＋
     :1467-1471 closed-plane 註解：「no profile claims this id → this face
     renders NOTHING」）——它渲染的是 **grammar 行的觀察**（contract_paths/
     checks/claims 族），**從不讀 identity.fingerprints**；指紋的消費者是
     identity 面的 FINGERPRINTS 表（`test_extensibility_fake_runtime.py:178-181`
     roster），§21.3 明記該橋未接（owner-frozen）。
   - 指紋命中若渲染在 §18 面上，等於在「僅允許說 observed」的面做身分歸因——
     正踩 §18:535-539 紅線。grammar_scoped 閘值本身的代碼分支也未接線
     （methodology-migration §7(a)，P-091 系）。
   **REV2 承載體：離線評估工具**（屬 E1 的 CLI 族，非新擴充、零 wire）：
   `argus profile-evaluate <id> [--run <run-id>]`——離線套 candidate 檔的
   指紋/grammar 行於該 run 的 canonical bytes，輸出**評估報告檔**
   （$ARGUS_DATA/evaluations/*.json：命中行 id、匹配位元組摘錄、run id）。
   報告即 `--approve` 的簽核材料；**產品讀面在 promotion 前對 candidate
   全盲**（比 REV1 更嚴：連 shadow face 都不進 runtime）。
   **REV2.1 統一流程（三階段，全詞表對齊代碼現物 `STABILITIES =
   {candidate, development, stable}`，profiles/__init__.py:74-80，VERIFIED
   ——REV1/2 文中所有 beta 為誤記，本節起作廢）**：
   - **Candidate Evaluation**（stability=`candidate`）：離線 `argus
     profile-evaluate` 對任何 run（生成 run 之外）出評估報告檔；產品讀面
     對此檔**零可見**。評估報告的引用法律＝§18 紅線同源（observed /
     not observed 兩詞，永不歸因）——但承載是**報告檔**，不是 runtime 面。
   - **Recognition**（stability≥`development`→僅 `stable` 進辨識；
     `development` ＝已批准待觀察的過渡態，指紋可進 FINGERPRINTS 派生
     **但渲染帶 candidate 徽標**——若 owner 認為三態裡不需要過渡態，
     簡化為 candidate→stable 兩跳亦可，登記為 §10-E 待批項）。
   - **Promotion**：`candidate → development/stable` 由 `--approve` 執行，
     材料＝評估報告＋逐指紋 proof/reviewed_by（§5.6）；報告檔路徑寫入
     meta.provenance.approved_by。循環閉合：第一次驗證由離線工具完成，
     不依賴辨識面先接納。

### 5.6 Fingerprint 的來源、驗證與授權邊界（REV1-R4）
客戶端模型生成 profile 時，identity.fingerprints 是最危險的一格（假指紋
＝假辨識）。規則四條，全部機器可執：
- **S1 欄位統一（REV2）**：指紋行的來源語義由**三欄合力**定義，無第四形：
  `source ∈ {observed-bytes, human-provided}`（必標，缺＝載入紅）＋
  `cite`（必填非空：observed-bytes→canonical event id 或 artifact 路徑；
  human-provided→人給出處）＋ `reviewed_by`（**非 candidate 檔必填**，
  升級時逐條補齊，缺欄＝拒絕升級）。每條指紋行必帶 `source ∈ {observed-bytes,
  human-provided}` ＋ `cite`：observed-bytes 的 cite 必須指向生成 run 的
  canonical event id 或 artifact 路徑（loader 驗 cite 欄非空＋格式；抽樣
  核對屬簽核程序，見 S4）；human-provided 的 cite 記錄人給來源。**模型
  憑想像寫的 pattern 無合法 source 值可填——載入即紅**，從機制上不存在
  「未經核可的候選指紋」的合法出生路徑。
- **S2 影子隔離**：`stability=development` 檔的指紋只活在影子面（§5.5
  Candidate Evaluation），經 K1 橋的 stability 閘**結構性進不了** identity
  面與 §12 tuple——此為 roster 釘可鎖的性質（K1 刀加 no-identity-leak leg：
  development 檔存在時 FINGERPRINTS 派生集合現行釘完全相同）。
- **S3 升級逐條簽**：`--approve` 脫 candidate 時 CLI 必須列每條指紋的評估命中
  樣本（run id＋匹配位元組摘錄）供人判；簽核後 `reviewed_by` 逐條寫入
  provenance——指紋的授權鏈是**行級**不是檔案級。
- **S4 形態帽**：pattern 長度 ≤512、必過 `re.compile`（既有 lint）、
  cite 存在性——沿用 §4 rule 2 詞表，不加新 validator。
- **S5 既有檔遷移（REV2.1 重寫——S6 證據法則適用於一切行）**：
  本刀實查（VERIFIED）：superpowers 指紋行帶有**行級機械證據**——
  verbatim-move 標注＋源頭 file:line@commit（superpowers.py:12-13,42,67）
  且 M2 port 以 **44 條 wire golden 逐位相等**證明語義未動
  （docs/evidence/v010-m2/GOLDEN.sha256）。據此遷移形定案：
  `source="human-provided"`＋`cite`=行出處＋`proof`=[移動標注行,
  golden 檔路徑]＋`reviewed_by`=owner port 裁決句（12/07）。
  hermes_kanban 同查（其 identity 指紋來自於 §21 runtime 地圖——若行級
  證據不可得，該檔降為 development 待補證，**不得憑整體批准佔 stable**）。
- **S6 逐條證據法則（取代 REV1 的「批准即授權」假設）**：整體實作批准
  ≠逐條指紋授權。任何非 candidate 檔的每一條指紋行必須自帶行級證據：
  `proof[]`（機械證據引用：golden 檔/event id/sha 引用）**或**逐條
  `reviewed_by`（人對該行的明示判斷）。兩樣都沒有的行——不管檔的整體
  被批准過幾次——拒絕升級。此規則無過渡例外：hand-ported 檔靠 S5 的
  既有機械證據滿足它，不是豁免它。

## 6. 四項擴充（SUFFICIENT-WITH-**EXTENSION(4)** 的 n=4）

| # | 擴充 | 觸面 | 既有法律要求 |
|---|---|---|---|
| **E1** | TOML 檔承載：非葉 loader（`argus/backend/profile_files.py`）＋import-profile 工具；葉目錄**零改** | 新檔案×2 | §19 承載裁決需 owner 修訂（§7 A1）；import-direction/AST 釘自動滿足 |
| **E2** | workflow meta/edges/quality/roles/completion 槽（資料類延伸＋圖 lint G1–G5） | `argus/profiles/__init__.py`（**非紅線**，六區塊正主） | 註冊即 lint 語義不變；built-in 兩 Profile 以 block v1 原樣共存（版本化缺席律） |
| **E3** | wire 增鍵：`steps.graph`（節點/邊宣告投觀測）＋`profile_meta`（UI 投影所需最小集）——**additive、dark**（無 v2 profile 存在＝鍵缺席＝現行位元組） | openapi＋query.py steps_view | RE-PIN 程序（H4 先例雙側等值證明）；property-roster 釘追加；§12 tuple 絕不入（§11 law） |
| **E4** | 辨識橋：外部 profile 的指紋可達 identity 面——**既有債務**（§21.3，roster 釘 `set(FINGERPRINTS)=={"superpowers"}` owner-frozen，選項 a/b/c 已備） | `steps.py` 讀閘＋roster 釘 re-pin | 選項 b（registry→FINGERPRINTS 派生＋stability 閘）**是本設計的必選解**，否則 §5 候態無處擱置 |

## 6.1 FIELD_DOMAINS：唯一生成鏈與完整 Entry Roster（REV2.1）

**生成鏈（單源多投影，鏈外無定義）**：
```
FIELD_DOMAINS (argus/profiles/domains.py，新常數表，K2 落地)
   ├─→ _ROW_SLOTS / _REGEX_SLOTS   （派生視圖；lint 碼改讀派生，行為逐字不變）
   ├─→ JSON Schema docs/schema/profile-spec-v1.json（gen_profile_schema.py）
   ├─→ Client Agent Prompt（同 schema 文件渲染，人不手抄值域）
   └─→ 等值釘（pytest：四端對映一致，漂移即紅）
```
下游**禁止再維護任何形式的表**：任何手寫 dict/枚舉字面量出現於 loader/schema/
prompt 任一端＝違反單源，K2 的 grep 釘（`forbidden-literal` leg）機檢。

**六區塊完整 Entry Roster**（欄位=類型/必要/值域/格式/界/ref/plane；
`S`=semantics（可被匹配與圖律讀）`D`=display（只呈現，永不匹配））：

| block.slot | key | type | req | values/format | plane |
|---|---|---|---|---|---|
| meta | version | int | ✓ | ≥1 | S |
| meta | id | str | ✓ | `^[a-z][a-z0-9-]*$`（全域唯一鍵） | S |
| meta | stability | enum | ✓ | candidate\|development\|stable（VERIFIED STABILITIES） | S |
| meta | display_name / description / purpose | prose | – | ≤80/≤300/≤300 | D |
| meta | applicability | list[prose] | – | 每項≤120，≤8 項 | D |
| meta | groups | list[str] | – | 保留組名（bootstrap/meta 為內建保留例） | S |
| meta | view_hints[] | table | – | 鍵封閉：lane_by∈worker\|role、layout∈rail\|dag\|strip、tone∈ok-first\|risk-first、emphasize→node:*[] | D |
| meta.provenance | generated_by | enum | ✓ | hand-ported\|model-generated\|human-authored | S |
| meta.provenance | model / approved_by[] | prose / list[prose] | – | approved_by 每項帶日期形 | S |
| identity | version / declared_ok | int / bool | ✓/✓ | ≥1；declared≠executed 法不動 | S |
| identity.fingerprints[] | pattern | regex | ✓ | 編譯過、≤512 | S |
| identity.fingerprints[] | cite | prose-ref | ✓ | 非空；observed-bytes→event id/路徑 | S |
| identity.fingerprints[] | source | enum | ✓ | observed-bytes\|human-provided（S1） | S |
| identity.fingerprints[] | reviewed_by | prose | 條件 | 非 candidate 檔且無 proof[] 時必填（S6） | S |
| identity.fingerprints[] | proof[] | list[ref] | 條件 | 行級機械證據引用（golden 檔/event id/sha） | S |
| identity.fingerprints[] | event_scope | enum | – | 詞表＝EventKind 九值 | S |
| grammar.contract_paths[] | id/pattern/cite | str/regex/prose | ✓/✓/✓ | kebab；編譯；非空 | S |
| grammar.lines[] | id/kind/pattern/cite | str/enum/regex/prose | ✓/✓/✓/✓ | kind∈7 詞表（VERIFIED evidence_grammar:166-186） | S |
| grammar.scripts[] | id/name/invoke_pattern/task_arg/cite | str | ✓/✓/✓/–/✓ | name 唯一 | S |
| grammar.claims[] | id/kind/pattern/cite | str | ✓/✓/✓/✓ | kind∈CLAIMS 詞表 | S |
| grammar.checks[] | id/check/tool/pattern/requires_zero_failure/cite/node | str/enum/str/regex/bool/prose/node-ref | ✓/✓/✓/✓/–/✓/– | check∈{test,build,lint,review,contract,ledger}；node 若填必存在 | S |
| workflow.nodes[] | id/kind/label/check_ref[]/requiredness | str/enum/prose/list[check-ref]/enum | ✓/–/–/–/– | kind∈task\|gate\|fork\|join；requiredness∈required\|optional\|conditional\|unknown；gate⇒check_ref≥1（L6） | S |
| workflow.edges[] | id/from/to/kind/on/condition_ref/max_attempts | str×3+enum×3+int | –/✓/✓/✓/–/–/– | from/to∈nodes；kind∈sequential\|parallel\|branch\|retry\|rollback；on∈pass\|fail（僅 gate 出邊）；condition_ref∈{check,quality,node}:id；max_attempts≥2 | S |
| workflow.artifacts[] | id/node/requiredness/condition_ref/carries/purpose | str/node-ref/enum/cond-ref/table/prose | ✓/–/✓/條件/✓/– | carries={kind∈六值, ref}（§3.5）；conditional⇒condition_ref 必在值域 | S |
| workflow.quality[] | id/statement/enforced_by | str/prose/ref | ✓/✓/– | statement≤300（D）；enforced_by→check:/claim:（S，缺席=UI 標 Unspecified） | S/D |
| workflow.roles[] | role/responsibility/tools[] | prose/prose/list[str] | ✓/–/✓ | tools 為陳述（不產生匹配——角色歸因永遠在 worker 觀測面） | D/S分欄 |
| workflow.completion | requires[]/note | list[ref]/prose | ✓/– | 每 ref 存在（L8）；note 僅呈現 | S |
| conformance | version/pins[]/counterexamples[]/provenance | int/list/list/prose | ✓/–/–/– | pins{grammar_row→行 id,test_id}；counterexamples{rule,test_id}；test_id 存在律照舊 | S |
| gating | version/observation_gate | int/enum | ✓/✓ | identity_scoped\|grammar_scoped（VERIFIED §18 兩值） | S |

（`workflow.phases/phase_order/skill_steps/evidence_classes` 為 **v1 遺留槽**：
v2 檔准缺席、同檔禁與 nodes/edges 混寫（混寫=紅）；內建 Profile 在 K2 前繼續
以 v1 碼形存在——兩軌是遷移態不是永久形，退場點=K5 完工。）

## 7. 需要 OWNER 修訂的法律條款（逐字提案，核可前本設計全部擱置）

- **A1**（§19:582-586＋`profiles/__init__.py:35-36` docstring）：`「純 Python 承載」→「純 Python 承載為內建 Profile 之形態；外部作者存在後，資料檔經註冊門匯入——『註冊即 lint、零 runtime validator』語義原樣保持」`。§19 本體逐字不動（additive-append 律），修訂以 §23 新節登記（§22 先例形）。
- **A2**（§19:604-606）：確認 loader 住後端、葉目錄 stdlib-only 帽維持——**無文字改動，屬裁決確認**。
- **A3**（§21.3 bridge）：同意 E4 走選項 b，`test_extensibility_fake_runtime.py:181/:377` roster 釘依 re-pin 程序換形（`⊇ {"superpowers"}`＋stability 閘腿）。
- **A4**（新增紅線句）：宣告面同受 confidence 禁令（本設計 §3 已內建；登記為條文一句以防後續刀走樣）。
- 現行紅線**全數零動**：events/collector/storage/normalizers/ingest、contracts §1–§22 verbatim、golden digest（`1f41b393…` 在 E1–E3 dark 期間**可證明不變**：空目錄 digests byte-equal 腿）。

## 8. 完整範例——superpowers Profile（REV2.1：機器驗證版）

**本範例已通過 `tomllib` 解析＋134 項 schema/圖律機器檢查**（執行器＝`docs/evidence/v0104-profilespec/validate_example.py`，本檔逐字＝`superpowers-example.toml`，生成器＝`gen_example.py`——三檔都在證據目錄，K2 起由 FIELD_DOMAINS 單源再驗）。REV1/REV2 的人工圖律自查作廢：實跑立即抓到兩處真錯（標頭同行內聯鍵是非法 TOML；setup 的 optional 宣告原先靠 requirements 槽＋旁路邊雙重表達——REV2.1 收為 node.requiredness＋L7' 單源）。語義重點：`design→plan→(setup?)→implement→review-gate→verify-gate→finish`，兩個 gate 以 `on=pass/fail` 出邊，retry/rollback 源皆閘門（L4）；artifacts 全部經 `carries={kind,ref}` 綁定到既有 grammar 行（零重複 pattern）。UI 讀法：DAG 主臉＋rail 摘要＋worker 泳道，全部由本檔投影，零方法論字彙在碼。

```toml
# superpowers Profile — Profile-Spec v1 TOML, REV2.1 normative example.
# Machine-checked by validate_example.py (tomllib + roster + L1-L9/T1-T3).

[meta]
version = 2
id = "superpowers"
stability = "stable"
display_name = "Superpowers"
description = "Skill-driven development: design -> plan -> setup -> TDD -> review -> verification -> finish."
purpose = "把 agent 開發過程變成可審計的工程流程"
applicability = ["多步驟軟體開發", "需要 review/gate 的交付"]
groups = ["bootstrap", "meta"]
view_hints = [{ lane_by = "worker", layout = "dag", emphasize = ["implement", "review-gate"] }]

[meta.provenance]
generated_by = "hand-ported"
approved_by = ["owner「把 superpowers 做出來再跟原版對照」12/07"]

[identity]
version = 1
declared_ok = true

[[identity.fingerprints]]
pattern = '''(?i)skill_view\("superpowers:|superpowers:[a-z-]+'''
cite = "argus/adapters/superpowers.py:42@14c58b5"
source = "human-provided"
proof = ["docs/evidence/v010-m2/GOLDEN.sha256 (verbatim-move byte proof)", "argus/profiles/superpowers.py:13 (row provenance stamp)"]

[grammar]
[[grammar.contract_paths]]
id = "plan-doc"
pattern = "docs/superpowers/plans/"
cite = "argus/evidence_grammar.py:102 (SDD_PLAN_ROOT)"

[[grammar.lines]]
id = "ledger-lines"
kind = "task-complete"
pattern = '''Task\s+\d+:\s*complete\b'''
cite = "argus/evidence_grammar.py:166 (LEDGER_LINES task-complete)"

[[grammar.claims]]
id = "commit"
kind = "task-complete"
pattern = '''(?i)(git commit|[0-9a-f]{7})'''
cite = "argus/evidence_grammar.py:470 (CLAIMS)"

[[grammar.checks]]
id = "pytest-board"
check = "test"
tool = "terminal"
pattern = '''pytest( |$)'''
requires_zero_failure = true
cite = "argus/check_grammars.py:201 (CHECK_SUMMARY_GRAMMARS test rows)"

[[grammar.checks]]
id = "review-verdict"
check = "review"
tool = "ledger"
pattern = '''(?i)verdict: *(approved|changes)'''
requires_zero_failure = false
cite = "argus/evidence_grammar.py CLAIMS/R15(2) family"

[workflow]
[[workflow.nodes]]
id = "design"

[[workflow.nodes]]
id = "plan"

[[workflow.nodes]]
id = "setup"
requiredness = "optional"

[[workflow.nodes]]
id = "implement"

[[workflow.nodes]]
id = "review-gate"
kind = "gate"
check_ref = ["check:review-verdict"]

[[workflow.nodes]]
id = "verify-gate"
kind = "gate"
check_ref = ["check:pytest-board"]

[[workflow.nodes]]
id = "finish"

[[workflow.edges]]
from = "design"
to = "plan"
kind = "sequential"

[[workflow.edges]]
from = "plan"
to = "setup"
kind = "sequential"

[[workflow.edges]]
from = "plan"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "setup"
to = "implement"
kind = "sequential"

[[workflow.edges]]
from = "implement"
to = "review-gate"
kind = "sequential"

[[workflow.edges]]
from = "review-gate"
to = "verify-gate"
kind = "sequential"
on = "pass"

[[workflow.edges]]
from = "review-gate"
to = "implement"
kind = "retry"
on = "fail"

[[workflow.edges]]
from = "verify-gate"
to = "finish"
kind = "sequential"
on = "pass"

[[workflow.edges]]
from = "verify-gate"
to = "implement"
kind = "rollback"
on = "fail"

[[workflow.artifacts]]
id = "plan-doc"
node = "plan"
requiredness = "conditional"
condition_ref = "node:setup"
carries = { kind = "path", ref = "plan-doc" }

[[workflow.artifacts]]
id = "ledger"
node = "implement"
requiredness = "required"
carries = { kind = "line", ref = "ledger-lines" }

[[workflow.artifacts]]
id = "board-run"
node = "verify-gate"
requiredness = "required"
carries = { kind = "check", ref = "pytest-board" }

[[workflow.artifacts]]
id = "blade-commit"
node = "finish"
requiredness = "required"
carries = { kind = "claim", ref = "commit" }

[[workflow.quality]]
id = "gold-law"
statement = "gold 絕不規則自輸出"
enforced_by = "check:review-verdict"

[[workflow.quality]]
id = "rerun-law"
statement = "每刀 committed-state 復跑"

[[workflow.roles]]
role = "implementer"
tools = ["terminal", "patch", "write_file"]

[[workflow.roles]]
role = "reviewer"
tools = ["read_file"]

[workflow.completion]
requires = ["artifact:ledger", "artifact:board-run", "artifact:blade-commit"]

[conformance]
version = 1
pins = []
counterexamples = []
provenance = "M2 port: rows extracted with zero restated values (semantic-pipeline §20); register replayed byte-identical."

[gating]
version = 1
observation_gate = "identity_scoped"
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
- **E.（REV2.1 新增）stability 三態是否精簡為兩跳**：development 態保留
  （過渡观察＋candidate 徽標，§5.5）vs candidate→stable 直接升級。

## 11. 交付要求對賬（brief 四.1–7）

1 完整 Specification＝§1–§3＋§8 範例；2 Workflow Representation＝§3；3 UI 消費＝§4；
4 客戶端生成＝§5；5 相容性分析＝§6–§7（blocker×10 全部有歸宿：4 條轉為法律修訂提案、
6 條由設計順勢滿足）；6 Superpowers 範例＝§8（名稱/相位/grammar cite 均取自真實碼
`superpowers.py:88-109,42`，未發明明星）；7 分刀與遷移＝§9（高風險先行＋回退點：K1 revert
即全案 dark、K3 起有資料檔後回退需連同 `$ARGUS_DATA/profiles/` 一併歸零——reversible-step
順序備註）。

*本刀代碼 diff＝0。等待 owner 審查。*

---

## 12. REV1 修訂登記（owner brief 12/11 REV1）

| # | 問題 | 裁決 | 修法與位置 | 理由 |
|---|---|---|---|---|
| R1 | development 檔進不了辨識 →「非生成 run 命中」永不可得（循環） | **REFRAMED** | §5.5 重寫：Candidate Evaluation 依附 §18 grammar_scoped 平行面（影子面），Recognition 只讀 beta/stable（beta 為誤記，REV2.1-M1 更正）；升級=影子命中＋逐條簽 | 循環真實存在（v0 疏漏）。解法用**既有合法載體**（§18 已立法、K1 本就待接線），零新擴充——grep 先行發現現成引擎，符合反重複法 |
| R2 | verification 同物兩名（workflow.verification vs grammar.checks）、completion/artifact 引用格式三處不一致 | **TIGHTENED＋認錯** | 新增 §3.0 引用紀律（顯式 id、`kind:id`、禁自動序號）；§1 表 4/5/9 行與 §3 例、§8 例統一改形；workflow.verification 槽**刪除**（收攏進 grammar.checks 的 id/node 擴充） | v0 的 §8 違反了自己 §1 的表——設計書自我矛盾是實作期第一毒源；自動序號引用在加行時默改語義，簽名系統老教訓 |
| R3 | G1-G5 不足以判 DAG/parallel/fork-join/retry/rollback 合法性，終止語義空白 | **TIGHTENED（展開非改寫）** | §3 圖律展開 L1-L9＋終止律 T1-T3：一 fork 一 join、後向邊僅 retry/rollback 且不計可達、branch default 唯一、gate 必有進出、孤島即紅；宣告不保收斂、completion 不合成單一判定、無路可走觀測面緘默 | 原五律皆對但留縫：無 join 配對律的 parallel 畫不出圖；無 default 律的 branch 會誘導「卡死=失敗」推論——T 律把每條縫的**誠實出口**先寫死 |
| R4 | 模型生成指紋無來源/授權界 | **TIGHTENED** | 新增 §5.6 S1-S4：來源二類必標（無 source 即載入紅——想像指紋沒有合法出生路徑）、影子隔離由 stability 閘**結構性**保證（K1 加 no-identity-leak 釘）、升級逐條簽（行級授權鏈）、形態帽沿用既有 lint | 「先擋出生、再隔離存在、後逐條授權」——三層中僅第一層是新規則，其餘是把 R1/E4 既有機制的法律講到行級，最小介入 |
| R5 | Prompt/TOML/lint 三份契約無同源保證 | **CONFIRMED＋EXTERNALIZED** | §2 單一同源節：唯一源=`_ROW_SLOTS`（profiles/__init__.py:85 現存），schema 由 script 機器生成、prompt 由 schema 生成、等值釘 pytest leg；schema 為 docs 資產零 RE-PIN | _ROW_SLOTS 已是 lint 的事實源——第三份契約若手寫即第二事實源；生成鏈讓「同一份契約」從口號變結構 |

**未變清單**（原設計已成立、REV1 一字不動）：六區塊與可缺席/版本化律、TOML 定案、E1–E4 名與邊界、view_hints 外部化＋11 點硬編碼處置、命名雙規則＋結構簽名降格、風險排序 K0–K6、不做清單、§7 修訂案 A1–A4 全文。
**擴充計數**：仍＝4（R2 的 grammar id 槽與 R4 的 source 欄屬 E2 槽位細節；R1 是 E4 閘的第二讀分支；R5 是 K2 的 script 資產——無一新增 E）。本刀代碼 diff＝0。


## 13. Entry Value Constraints（REV2 新增節——owner brief 二.1–7）

**原則**：profile 檔每個 entry（欄位）的合法值域是**資料不是口頭法**；
Argus 永不補值，客戶端模型永不越界。落地為三個機制、零新擴充
（全部長在 E2 的 FIELD_DOMAINS 與 E1 的載入門上）。

**13.1 值域四元組**：`FIELD_DOMAINS` 每個 key 宣告
`{type, requiredness, values|bounds|format, plane}`：
- `type ∈ {str, int, bool, ref, enum, prose, table-row}`
- `requiredness ∈ {required, optional}`——**required 缺值＝載入紅**（brief 二.3）
- `enum` 必附封閉值集；`int` 必附界（如 `max_attempts ≥ 2`）；`str.format`
  走正則（id 欄=`^[a-z][a-z0-9-]*$`）；`ref` 欄必經 §3.0 kind:id＋存在性檢核
- `plane=semantics`（辨識/圖律/引用可讀）者**禁 prose**；`plane=display`
  （description/purpose/statement 族）允許自由文字＋長度帽——文字永不進匹配
  （§20 runtime-neutrality 的 profile 側對偶，VERIFIED 出處 :708-729）。

**13.2 unknown 語義（brief 二.5）**：三態明確——
`required`→必填（缺＝紅）；`optional`→**缺席即不確定**（合法）；
特定欄位（如 artifact.requiredness）值集含 `unknown` 顯式值。
**禁**以空字串、空清單、`null` 表達未知（lint 拒收）；模型「無法判定」時的
正確動作是**省略整個鍵**，不是發明值。

**13.3 生成器契約三句（brief 二.1/2/4）**：forge prompt 由 schema 生成時
自動帶入每欄值域（enum 列出全部合法值、ref 欄列出可引 id 清單）；模型越界
（自創 enum 值/超界整數/不存在 ref）在**載入期即拒**——錯誤訊息必須回顯
合法值集（錯誤要能被模型下一輪自我修正——這是給 forge 迴圈的回饋接口，
仍非 runtime validator：發生在 import-profile 一次性門）。

**13.4 範例三視圖**（同一 FIELD_DOMAINS 條目的三個投影）：
```python
# FIELD_DOMAINS 條目（源）
"workflow.artifacts": {
  "id":     {"type": "str", "required": True, "format": KEBAB, "plane": "semantics"},
  "node":   {"type": "ref", "required": False, "values": "node:*", "plane": "semantics"},
  "carries":{"type": "enum","required": True, "values": ["path","line","script","check","claim","event"], "plane": "semantics"},
  "requiredness": {"type": "enum", "required": True, "values": ["required","optional","conditional","unknown"], "plane": "semantics"},
  "purpose":{"type": "prose","required": False, "max_len": 200, "plane": "display"},
}
```
```toml
# TOML 書寫面（一鍵一行，標頭獨立——REv2.1 實測教訓：TOML 不接受
# 標頭同行內聯鍵；carries 內聯表形見 §3.5）
[[workflow.artifacts]]
id = "plan-doc"
requiredness = "conditional"
carries = { kind = "path", ref = "sdd-plan-root" }
```
```json
{"$comment": "JSON Schema 生成面（節選）",
 "properties": {"carries": {"oneOf": [{"properties":{"path":{"pattern":"^path:[a-z][a-z0-9-]*$"}}}, {"properties":{"line":{"...":}}}, "…六選一，additionalProperties:false"]},
  "requiredness": {"enum": ["required","optional","conditional","unknown"]}},
 "required": ["id","carries","requiredness"], "additionalProperties": false}
```
**驗證規則總表**（載入門執行順序）：V1 型別→V2 requiredness→V3 enum/format/
bounds→V4 ref 存在性（全檔掃完才查，報錯含建議集）→V5 圖律 L1-L9→
V6 provenance 閘（stability≠development 時 reviewed_by 齊備）。六層全過才
進 registry——「不合規不得接受」（二.6）＝V1-V6 任何一層紅即整檔拒絕，
**沒有部分接受**。

## 14. REV2 修訂登記（owner brief 12/11 REV2）

| # | 問題 | 裁決 | 位置 | 理由 | VERIFIED／INFERRED |
|---|---|---|---|---|---|
| N1 | §8 範例未全過 L1-L9/T1-T3；「同層」與 gate 結構含糊 | **TIGHTENED**（改範例不降律：review 改判 gate＝verdict 本是決策點） | §3 L4/L6 重寫；§8 全重構＋自查清單 | 圖律是契約，範例是課後習題——兩者衝突時永遠改習題 | VERIFIED（superpowers WORKFLOW:88-109 真名） |
| N2 | source/cite/reviewed_by 三欄無統一形；hand-ported 檔會被迫走例外 | **TIGHTENED** | §5.6 S1 三欄合力＋S5 回填遷移 | 回填＝陳述事實（port 確由人選 regex），例外＝法律有洞——選前者，規則保持零例外 | VERIFIED（superpowers.py:12-18 port 出處現成可用） |
| N3 | REV1「candidate 依附 §18 平行面」經代碼實查**證偽**：該面不讀指紋，指紋面未接橋，渲染指紋命中踩 §18 紅線 | **REFRAMED** | §5.5 重寫：承載體改為離線 `profile-evaluate` 工具（E1 族），產品面對 candidate 全盲 | 宣稱被代碼推翻就收回——影子證據的法律效力來自可簽核的報告檔，不來自 runtime 渲染；比 REV1 更嚴且少假設 | VERIFIED：steps.py:1465-1471 closed-plane、test_extensibility_fake_runtime.py:178-181 roster、§21.3 橋未接；grammar_scoped 分支未接線＝migration §7(a) 記載 |
| N4 | artifact 識別與 check/檔案/非檔案產物關係未定 | **TIGHTENED** | 新 §3.5：carries 六值封閉＝grammar 五族＋artifact 事件，零新語法源 | 統一「期待」的引用名，不統一「證據」的來源——存在≠合格、產出≠執行序兩條線寫死 | VERIFIED（_ROW_SLOTS:90-96 五槽、events.py:44） |
| N5 | `_ROW_SLOTS` 不足以生成完整 schema（三區塊缺席、enum/型別四散、正則在第二表）——REV1 同源宣稱過強 | **REFRAMED** | §2 R5 段改為 FIELD_DOMAINS 單一源設計；_ROW_SLOTS/_REGEX_SLOTS 降為其派生視圖 | 不能一邊宣稱單一源一邊靠四處讀碼拼 schema；新表讓宣稱「因是一張表而為真」 | VERIFIED：profiles/__init__.py:85-114 實讀＋validate() :277-325 標量欄散查 |
| — | 二.1–7 Entry Value Constraints | **ADDED（新節 13）** | 值域四元組/三態 unknown/生成器回饋接口/六層驗證序 | 七款要求全部折進既有 E1/E2 載體（FIELD_DOMAINS 就是第 7 款要的共同值域源），無新擴充 | 設計推論（待 K2 實證） |

**擴充計數**：4→4（N1-N5 全在 E1/E2 邊界內；profile-evaluate 是 E1 工具族第 2 支）。
**架構未動**：六區塊、TOML、EXTERNALIZE、K0-K6 刀序（K3 更動一格描述：載入門多掛 V1-V6 序）。代碼 diff＝0、未觸 RE-PIN、未進 K0。

---

## 15. REV2.1 修訂登記（owner brief 12/11 REV2.1，最終輪）

| # | 問題 | 裁決 | 位置 | 證據性質 |
|---|---|---|---|---|
| M1 | §5.5 殘留 REV1「依附 §18 平行面/UI candidate 卡」與離線方案同檔打架；beta 為不存在的詞表值 | **CLEANED** | §5.5 殘塊刪除；三階段統一流程；**beta→{candidate,development,stable} 全文更正** | VERIFIED：STABILITIES 實物三值 profiles/__init__.py:74-80（前兩輪「beta」系誤記，本刀認帳） |
| M2 | FIELD_DOMAINS 生成鏈無正文；roster 未列 | **ADDED** | 新 §6.1：鏈圖＋六區塊逐欄表＋下游手寫定義禁令（K2 grep 釘） | roster 逐欄出處=代碼現物（:85-114/:74-80/evidence_grammar:160-186）或標設計新增 |
| M3 | carries 三處三形（字符串/點號/內聯表） | **UNIFIED** | 唯一內聯表形 §3.5；§13.4 同步；§8 即證 | 設計整理 |
| M4 | requirements 槽與 node.requiredness 雙源；condition_ref 值域未定義；schema 缺範例欄 | **TIGHTENED** | requirements 槽**廢止**→L7'；condition_ref∈{check,quality,node}:id（node 義=該節點有實例觀察，二值）；§6.1 roster 為正式超集，範例欄位全數在表內 | VERIFIED（雙源=實跑發現）＋設計定案 |
| M5 | 範例只有人工自查 | **REPLACED BY MACHINE PROOF** | §8=生成器產出實檔，`validate_example.py` **tomllib 解析＋134 checks PASS**；實跑當場抓到兩個語法錯（標頭同行內聯鍵非法；割點問題） | VERIFIED（本刀執行輸出在 gates） |
| M6 | S5「續用整體裁決句」=把批量批准冒充逐條授權 | **REFRAMED** | S5 重寫＋**S6 逐條證據法則**：非 candidate 的每條指紋需行級 proof[] 或逐條 reviewed_by，缺＝拒絕升級；superpowers 行級證據實查存在（port 標注＋GOLDEN.sha256，VERIFIED）；kanban 若不可得→降 development，不佔 stable | VERIFIED：superpowers.py:12-13,42,67＋docs/evidence/v010-m2/ |

**架構零改**（六區塊/TOML/E1-E4/K 序不動）、**擴充仍＝4**（S6 與 L7' 是規則收緊；§6.1 是 E2 的正文化）。代碼 diff＝0、無 RE-PIN、不進 K0。
