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
| 3 Steps（目的/行為/輸入/輸出/完成條件） | **宣告面**：`WorkflowBlock.skill_steps`（v1 碼現物，dict step_id→descriptor）；**觀測面**：StepLayer（openapi :2261-2310） | **REV2.2 承載裁決**：Step 的正式宣告承載 = **`workflow.nodes[kind=task]`**（+`purpose?` prose≤300 D-plane、+`done_when[]` 引用 `artifact:*`/`check:*`——不寫自由文字條件）。輸入/輸出**不設欄位**：輸入=入邊與上游 artifacts、輸出=該節點的 `workflow.artifacts[].node` 反向鍵——另設欄位即第二事實源。`skill_steps` 降為 **v1 遺留槽**（v2 檔禁用，§6.1 括注）；觀測面 StepLayer **一字不動**（它是 run 的投影，不是宣告）。§1/§6.1 roster/§8 範例/UI 投影四處自此同一個 step 概念 |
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
- `scripts/gen_profile_schema.py`（K2 資產，docs/script 非紅線）**只讀
  FIELD_DOMAINS** 機器生成 `docs/schema/profile-spec-v1.json`（JSON Schema
  draft 2020-12；TOML↔JSON 映射表寫進 schema 頂部 `x-toml-mapping`：
  array of tables→rows、缺席→unspecified）。**REV2.2：生成鏈的每個下游
  （lint、schema、prompt）的唯一輸入都是 FIELD_DOMAINS 本體**——
  `_ROW_SLOTS`/`_REGEX_SLOTS` 是它的派生視圖（K2 起由表長出，不再是源）；
  任何「schema 從 _ROW_SLOTS＋註解生成」的舊表述自本節起作廢。
- forge 的 prompt 由該 schema 文件生成（人不手抄）；TOML 驗證=既有
  validate()（不動）。
- **等值釘（三腿，REV2.2 定稿）**：(a) 派生 `_ROW_SLOTS`/`_REGEX_SLOTS` ==
  現行手寫表（K2 重構前後逐字等）；(b) 生成 schema 的 required/enum/format
  全集 == FIELD_DOMAINS 逐條投影；(c) 生成 prompt 的值域字串 == schema 同欄。
  任何一腿漂移即紅。schema 是 docs 資產：**零 wire、零 openapi、零 RE-PIN**。
| 自創 DSL | ❌ 第二語法＝第二事實源（§19:591-592 禁第二 store 的同型罪）。 |
| YAML | ❌ 需 PyYAML 入後端執行期路徑，且語法歧視（tab/anchor）不利安全——放棄 |

**unspecified 紀律**（REV2.2.2 精確化）：宣告面上「未指明」**只有一種合法寫法——鍵缺席**。REV2.2.3 刪除舊「顯式
`stated = "unspecified"`」第二形：它沒有 Schema 承載（roster 無此欄、生成
鏈投影不出它），屬口頭法。（空字串紅律不變。）空字串一律紅。**空清單分槽裁定**（不再一句話全禁）：預設**禁空**（空清單=意圖不明，紅 V2.empty）；下表 EMPTY-OK 槽允許 `[]`＝「宣告了該欄、內容為零」的正經形：

| EMPTY-OK（`[]` 合法） | 禁空（`[]`=紅） |
|---|---|
| identity.fingerprints（grammar-only 辨識合法）| meta.applicability, meta.groups, provenance.approved_by |
| grammar 五槽（無該族觀察=正經空集）| fp.proof, fp.reviewed_by |
| conformance.pins / counterexamples（無釘=如實陳述）| node.done_when, node.check_ref |
| meta.view_hints、workflow.artifacts/quality/roles 等純宣告列表 | roles.tools, completion.requires, edges/nodes（空圖由 L7 管，非 presence）|UI 對缺席槽一律渲染 `unspecified` chip，**不得渲染成「無」或留白**（那是把不知道裝成知道——v0.0.10.2 那批『裝知道』在宣告面的同型）。注意語義分層：鐵律 2 的「缺席不造值」管**觀測面**；宣告面的缺席＝「profile 未承諾」，兩者在 UI 上必須用不同詞（`Not observed` vs `Unspecified`）。

## 3. Workflow Representation——型別邊（本設計的核心新譜）

**§3.0 引用紀律（REV2.2 定稿——取代 REV1-R2）**：

- **可引用行必帶必填 `id`**（ID，檔內全域唯一——跨槽
  共一個命名空間？否：**槽內唯一＋kind 前綴消歧**）。**禁自動序號 id**
  （加行平移序號＝默改引用）。v2 TOML 檔中「可被引用但 id 缺席」＝載入紅。
- **引用文法** `<kind>:<id>`，kind 封閉集 = **{node, artifact, check,
  claim, path, line, script, quality, fingerprint, event}**（REV2.1 缺
  line/script/fingerprint，REV2.2 補齊；`edge` **移除**——沒有任何引用
  以 edge 為目標，故 edge 不設 id 欄——**理由到此為止：不是引用目標就不需要
  全域名**（REV2.2.3 撤回「(from,on) 唯一標識」的錯誤主張：兩條 gate 出邊
  可同 on 值，(from,on) 根本不唯一；圖律也不靠它標識邊）。此即
  brief 八.的裁決：edge id 不必要，其餘可引用行 id 全數必填）。
- path=grammar.contract_paths、line=grammar.lines、script=grammar.scripts、
  claim=grammar.claims、check=grammar.checks、fingerprint=identity.
  fingerprints。
  **兩套 event 詞的分工（REV2.2.3 定案，VERIFIED）**：
  - **EventKind**＝canonical 事件的**型別**，封閉九值
    {run_started, run_status, stage_marker, worker_spawned, worker_status,
    tool_call, tool_result, artifact, message}（events.py:36-46 碼現物）——
    只當指紋欄 `event_scope` 的值域用。
  - **ArtifactKind**＝`artifact` 事件 **payload.kind 的產物類型名**——碼現物
    為開放字串（ArtifactPayload.kind 無 enum，openapi 實查），v2 給它的是
    **命名格式**（ID 形）不是封閉集；其存在性在觀測面由事件印證。
  - `carries={kind="event", ref=X}` 的 X=**ArtifactKind 名**（不是 EventKind
    九值、不是行 id）；觀測語義=「run 中存在 payload.kind=X 的 artifact
    事件」。`event:` 引用形已從 kind 集移除——carries 的 event 分支由
    carries 自己的 table 規則管，不佔引用空間（避免第二條通往同物的路）。
- **引用矩陣**（誰能引什麼——Schema/roster/圖律三者同表的三個投影）：

| 引用槽位 | 允許 kind | 目標存在性律 |
|---|---|---|
| node.check_ref[] | check | L6：gate ≥1；行必存在 |
| edge.condition_ref（branch） | check \| quality \| node | L5：值域三元，node: 義=該節點有實例觀察（二值） |
| artifact.condition_ref（conditional） | check \| quality \| node | 同上（與 branch 同一條件代數，不另造語法） |
| artifact.carries | {kind=path\|line\|script\|check\|claim\|event, ref} | ref∈該 kind 行 id；event 的 ref∈九值 |
| completion.requires[] | artifact \| check | L8：行必存在 |
| quality.enforced_by | check \| claim | 存在即可；無=不強制 |
| conformance.pins[].grammar_row | path\|line\|script\|check\|claim:<id> | v2 形；v1 碼形 `slot[index]` 見 §6.1 遺留條 |
| fingerprint.proof[] | 自由字串引用（golden 檔/event id/sha） | 不作圖律檢查，S6 材料 |
| **節點指針**（edge.from/to、artifact.node、checks.node、emphasize） | —（**node-name 原語：裸名，不進 kind:id 空間**） | L1.name：目標必為已宣告節點 |

**指針與引用的二分（REV2.2.1）**：`kind:id` 引用只用於**語義點名**（條件、
完成、強制、承載——被引物可以住在任何區塊任何槽）；**節點指針**是圖的
adjacency 鍵，住 node-name 型（裸名）。兩套空間不得互竄：`node:` 前綴只准
出現在 condition_ref 的條件代數裡，不准出現在邊端點。**roles 不是引用
目標**（kind 集無 role——lane_by=role 是渲染策略；任何企圖引 role 的 ref
在 V3 即紅）。

**一般 reference 與條件 reference 的分別由此矩陣定義**：條件形只有
`condition_ref` 一種（branch 與 artifact conditional 共用同一 kind 值域
{check,quality,node}）；一般 reference 不得冒充條件欄，條件欄不得存自由文字。

`workflow.edges` 行（全部引用同檔節點 id，節點 id 在檔內唯一，lint 強制）：

```toml
# REV2.2：本塊改寫為**合法 TOML**（REV2.1 教訓：標頭同行內聯鍵非法——
# 舊塊是示意僭越成偽法，作廢）。語義註解移到行上註釋。
[[workflow.nodes]]
id = "plan"            # 既有 phases 升格：名稱+描述照舊，+id；kind 預設 task
[[workflow.nodes]]
id = "review"
kind = "gate"          # 節點型閉集：task|gate|join|fork；gate 必帶 check_ref（L6）
check_ref = ["check:tests-green"]
[[workflow.edges]]
from = "plan"
to = "implement"
kind = "sequential"
[[workflow.edges]]
from = "a"
to = "b"
kind = "parallel"      # 同組並行用 fork/join 節點表達（L3），parallel 僅同層標記
[[workflow.edges]]
from = "implement"
to = "review"
kind = "branch"
condition_ref = "check:tests-green"   # 條件必引矩陣值域，自由文字禁止（§3.0）
[[workflow.edges]]
from = "review"
to = "implement"
kind = "retry"
on = "fail"            # 循環唯一合法形態：gate 出邊＋on=（L4/L6）
max_attempts = 3       # 界：>=2（1 次重試無意義，寫 1 意圖在別處）
[[workflow.edges]]
from = "review"
to = "plan"
kind = "rollback"      # 源=gate、目標在前向圖先於源；目標不得是 gate（L4）
on = "fail"
```

**註冊圖律**（lint 期，全在 loader→既有 validate() 門後加函數）。REV1-R3 把
G1-G5 展開為完備九律（原五律全部保留，標 L 系）；REV2.2.2 增補 L10（出邊形態）與 T4（跳過語義）：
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
  的 gate＝紅。（L6 的跨 row 面已收編為 RC2/RC3——presence 欄不再宣稱跨 row 條件。）
- **L7** 可達性：恰一個 entry（無前向入邊的 node），所有 node 自 entry 可達
  且全部可達某 terminal（無前向出邊，後向邊不計）。孤島節點＝紅——寧可
  讓作者刪掉它，不允許留一張畫不出路徑的宣告圖。
- **L8** 引用完整（=G5 擴大）：completion/quality/artifact 的每個 ref 必須
  指向存在且帶 id 的行（§3.0）。
- **L9 宣告二值律**：邊與槽只有「宣告了/未宣告」兩態；無權重、無概率、
  無置信（§2:46-47 禁令的宣告面延伸，登記為 §7 A4 的條文本體）。
- **L10 出邊形態律（REV2.2.2）**：非 gate/fork 節點的前向出邊只准四形之一：
  (a) 恰一條 sequential；(b) ≥1 條全 branch（選擇性分岔，條件代數 L5 管）；
  (c) **跳過菱形 D(u,m,t)**（REV2.2.3 完整局部拓撲）——恰兩條 u 前向出邊
  （皆 sequential）＝u→m 與 u→t；**m 必須**：kind=task、requiredness=optional、
  恰一條前向入邊（=u 來的）、恰一條前向出邊（=m→t 的無標記 sequential）；
  t∉{u,m}。全部紅形：m 多入/多出、m→m2 串接第二 optional、m 為 gate/fork/
  join、菱形三邊出現 on=/condition_ref、u 有第三條出邊混入。跳過語義見 T4；
  其他多出邊形態（隱式分岔/AND 匯聚混淆形）=紅。fork 節點走 L3，gate 走 L6。
  **立律理由**：UI 投影器與差異引擎都不得猜「兩條邊是同跑、擇一、還是可跳」
  ——語義必須由圖形本身無歧義地說出（流程圖不需要 UI 猜測）。

**跳過與並行的觀測語義（T4，REV2.2.2）**：
| 構造 | 執行語義 | 未觀察到時的渲染 | 對 completion 的影響 |
|---|---|---|---|
| sequential 邊 | 前序完成→後序可開始（and-then） | 灰實線（宣告未走） | 經過節點按自身 requiredness 計 |
| optional 節點（跳過菱形） | 可走 A→B→C 或 A→C；兩路皆合規格 | 未觀察且**後序已觀察**→`skipped` chip（第五態，非 failed 非 unobserved 斷言）；後序也未觀察→Not observed | optional 不進 completion.requires 的必經集 |
| parallel（fork→…→join） | 分支同時有效；join=全分支 complete∨skipped | 各分支獨立軌；join 前渲染分支計數 | 分支節點各自 requiredness 判 |
| branch 組（L5） | 觀測到哪條 condition_ref 印證即哪條；全無且無 default→T3 緘默 | 未印證分支=灰虛線 | 未選分支=不適用（非失敗） |
| retry/rollback | L4/T1 現行法律不動 | 現行 recovery-arc 面不動 | — |
`skipped` 是**渲染詞**不是新狀態欄位：由「optional＋後序印證」推得，
純函數、零模型、不改 canonical 面（誠實律：這是宣告與觀測的合成陳述，
句子兩半都得有出處）。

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
| `{kind="event", ref=X}` | artifact 事件的 payload.kind=X（X=ArtifactKind 名，開放命名域＋ID 格式） | 存在 payload.kind=X 的 artifact 事件 | artifact |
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
  human-provided→人給出處）＋ **授權欄二選一（S6，REV2.2 同步）**：
  `proof[]`（行級機械證據引用，封閉四形見 §6.1）或 `reviewed_by`（人對該行的明示判斷）——本律的執行點=**RC1**（presence 欄不再重複宣稱）——
  非 candidate 檔每條指紋至少其一，兩者全缺＝拒絕升級（不是缺欄即紅那麼
  簡單：是「該行無授權證據」，報錯回顯缺的是哪幾行）。每條指紋行必帶
  `id`（§3.0 可引用性——評估報告按行 id 點名）＋ `source ∈ {observed-bytes,
  human-provided}` ＋ `cite`：observed-bytes 的 cite 必須指向生成 run 的
  canonical event id 或 artifact 路徑（loader 驗 cite 欄非空＋格式；抽樣
  核對屬簽核程序，見 S4）；human-provided 的 cite 記錄人給來源。**模型
  憑想像寫的 pattern 無合法 source 值可填——載入即紅**，從機制上不存在
  「未經核可的候選指紋」的合法出生路徑。
- **S2 隔離（REV2.2——影子面一詞作廢）**：candidate 檔指紋只被離線
  `profile-evaluate` 讀（§5.5），經 K1 橋的 stability 閘**結構性進不了**
  identity 面與 §12 tuple——roster 釘可鎖（K1 刀加 no-identity-leak leg：
  candidate 檔存在時 FINGERPRINTS 派生集合與現行釘完全相同）。development
  檔（若保留，§10-E）指紋可進辨識但渲染帶過渡徽標。
- **S3 升級逐條簽**：`--approve` 脫 candidate 時 CLI 必須**逐條列出示數**：
  該行評估命中樣本（run id＋匹配位元組摘錄，取自評估報告檔）＋該行當前的
  授權滿足形（`proof[]` 或 `reviewed_by`，S6 二選一）；人判通過後新行的
  `reviewed_by` 寫入——授權鏈是**行級**不是檔案級。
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

## 6.1 FIELD_DOMAINS：唯一生成鏈與完整 Entry Roster（REV2.2）

**生成鏈（單源多投影，鏈外無定義）**：
```
FIELD_DOMAINS (argus/profiles/domains.py，新常數表，K2 落地)
   ├─→ lint（validate() 讀表驅動；_ROW_SLOTS/_REGEX_SLOTS 由表派生）
   ├─→ JSON Schema docs/schema/profile-spec-v1.json（gen_profile_schema.py，只讀表）
   ├─→ Client Agent Prompt（同 schema 文件渲染，人不手抄值域）
   └─→ 等值釘三腿（§2：派生視圖==現行表 / schema==表投影 / prompt==schema）
```
下游**禁止再維護任何形式的表**。roster 每欄標注**出身**：
`碼現物`＝本刀代碼實查存在（VERIFIED）；`v2新`＝設計新增（未實作，K2 生效）。

**型別系統（正式定義——presence 規則與 value_domain 規則分離）**：

| primitive | 語義 | value_domain 承載形 |
|---|---|---|
| `str` | 機器名（id/name/family） | `format`（正則必填）＋`max_len` |
| `regex` | Python re 形 | 必過 `re.compile`＋`max_len=512` |
| `int` | 整數 | `bounds [min,max]`（必填，含 version=1..N） |
| `bool` | 布林 | —（無第三態：unknown 用鍵缺席） |
| `enum` | 封閉值集 | `values`（**必逐值列舉，禁引外部表名**） |
| `ref` | 語義引用 `<kind>:<id>`（跨槽/跨檔點名） | `targets`（§3.0 矩陣列允許 kind＋存在性律） |
| `node-name` | **節點指針**（adjacency 語法，非 ref） | 詞形=`NAME64`（`^[a-z][a-z0-9-]{0,63}$`）；值域=**動態**（本檔 workflow.nodes 已宣告 id 集合，存在律 L1.name 由 loader 查）；**永不帶 `node:` 前綴**——邊端點、artifact.node、checks.node、emphasize 全用此型。Schema 面只投影詞形（pattern），指針解析屬 V3 |
| `ref` 之 event 分支 | （REV2.2.3：不佔引用 kind 空間——見 §3.0 兩套 event 詞） | ArtifactKind=產物類型名：ID 格式、開放集、觀測面印證存在性（與 checks.check 同「如實標開放」）；EventKind=九值封閉 enum，只住 fp.event_scope |
| `prose` | 人讀文字（永不進匹配） | `max_len`（必填）＋plane=display |
| `list<T>` | 同型列表 | `T`＋`max_items`；空表＝`[]` 合法僅當條目註明 |
| `table<T>` | 內聯子表 | `fields`＝同規則遞迴（鍵封閉 `additionalProperties:false`） |

**presence 修飾（與值域正交，REV2.2.1 只准 row-local）**：`required`
（缺＝紅）／`optional`（缺席=unspecified，合法）／`conditional-on:<pred>`
（**pred 只准引用本 row 其他欄**，如 `conditional-on: requiredness=conditional`）。
值域只在鍵存在時檢查。**依賴跨 row／跨檔狀態的條件不進 presence**——那些是
relational constraints，獨立編號住下方 RC 表（roster 的 presence 欄以
`RC-n` 引用之）。區分的理由：presence 是單欄可判的語法規則（schema 面可完整
投影），relational 是全域邏輯（只有 loader V3/L 層能查）——混寫會讓
schema 宣稱它管不了的條件。**RC 表（本設計全部 relational 律，逐條可測）**：
| RC | 律 | 測試 |
|---|---|---|
| RC1 | 檔 stability≠candidate ⇒ 每條指紋行 proof[]∨reviewed_by（S6） | 正例 fp 帶 proof；負例刪 proof |
| RC2 | gate 出邊每條必帶 on=；非 gate 出邊禁現 on= | 正例兩 gate 全標；負例各一變體 |
| RC3 | node.kind=gate ⇒ check_ref≥1（L6 的跨 row 面：節點欄位間聯立） | 正例；負例刪 check_ref |
| RC4 | node.requiredness=conditional ⇔ condition_ref 在（雙向） | 負例專驗（本例無 conditional node） |

**巢狀結構規範**：block → slot → row（可引用行必帶 `id`）→ field；
array-of-tables=rows、inline table=sub-fields、scalar slot=直接鍵。

**正式格式別名表（REV2.2.3——roster 的格式/長度欄只准用別名，禁止散落正則）**：
| 別名 | 定義 | 用處 |
|---|---|---|
| `ID` | `^[a-z][a-z0-9-]{0,63}$`（≤64） | 所有行 id、groups、meta.id、指針值 |
| `REF(kind…)` | `^(kind1\|kind2…):ID$` | condition_ref/check_ref/done_when/requires/enforced_by（targets 由 §3.0 矩陣定） |
| `RE` | 可 `re.compile` 之正則，長度 ≤512 | pattern/invoke_pattern/task_arg |
| `TOOLNAME` | `^[a-z][a-z0-9._-]{0,39}$` | checks.tool、roles.tools[] |
| `FAMILY` | `ID`（動態開放集＋cite 必填） | checks.check |
| `PROOFREF` | `file:<路徑>[#L開[-L收]]` \| `sha256:<64hex>` \| `git:<7-40hex>` \| `event:<8-64hex/id>` | fp.proof[] |
| `DPROSE` | `^\d{4}-\d{2}-\d{2}: .{1,180}$` | provenance.approved_by[] |
| `PROSE(n)` | 任意字串 ≤n（plane=display） | 陳述/描述族 |
| `PATHIDX` | `^[a-z_]+(\[[0-9]+\]\|:ID)$` | conformance.pins.grammar_row（v1 碼形\|v2 引用形） |
| `TESTID` | `.+::.+`（pytest node id 形） | pins/counterexamples.test_id |
| `ENUM{…}` | 值集逐列（前文各表） | enum 欄 |
巢狀欄位一律遞迴引用本表：`list<X>`=項 X、`table{鍵:X}`=鍵封閉＋值 X。

**正式格式別名表（REV2.2.3——roster 的格式/長度欄只准用別名，禁止散落正則）**：

| 別名 | 定義 | 用處 |
|---|---|---|
| `ID` | `^[a-z][a-z0-9-]{0,63}$`（≤64） | 所有行 id、groups、meta.id、指針值 |
| `REF(kind…)` | `^(kind1\|kind2…):ID$` | condition_ref/check_ref/done_when/requires/enforced_by（targets=§3.0 矩陣） |
| `RE` | 可 `re.compile`，≤512 | pattern/invoke_pattern/task_arg |
| `TOOLNAME` | `^[a-z][a-z0-9._-]{0,39}$` | checks.tool、roles.tools[] |
| `FAMILY` | `ID`（動態開放集＋cite 必填） | checks.check |
| `PROOFREF` | `file:<路徑>[#L開[-L收]]` \| `sha256:<64hex>` \| `git:<7-40hex>` \| `event:<8-64 [0-9a-f-]>` | fp.proof[] |
| `DPROSE` | `^\d{4}-\d{2}-\d{2}: .{1,180}$` | provenance.approved_by[] |
| `PROSE(n)` | 字串 ≤n（plane=display） | 陳述/描述族 |
| `PATHIDX` | `^[a-z_]+(\[[0-9]+\]\|:ID)$` | pins.grammar_row（v1 碼形\|v2 引用形） |
| `TESTID` | `.+::.+` | pins/counterexamples.test_id |
| `ENUM{…}` | 值集逐列（各表見前文） | enum 欄 |

巢狀欄位一律遞迴引用本表：`list<X>`=每項 X；`table{鍵:X}`=鍵封閉＋值 X。

**完整 Roster（六區塊，碼現物/v2新 如標）**：

| block.slot.field | type | presence | value_domain | plane | 出身 |
|---|---|---|---|---|---|
| meta.version | int | required | bounds [1,∞) | S | 碼現物 |
| meta.id | str | required | ID，全域唯一 | S | 碼現物 |
| meta.stability | enum | required | {candidate, development, stable} | S | 碼現物 |
| meta.display_name | prose | optional | ≤80 | D | 碼現物 |
| meta.labels | table[str→str] | — | **v2 檔禁現**（鍵出現即紅 V1.legacy-key；承載已全部遷入具名欄） | D | 碼現物·v1 遺留 |
| meta.view_hints[] | table | optional | 鍵封閉：lane_by∈{worker,role}、layout∈{rail,dag,strip}、tone∈{ok-first,risk-first}、emphasize=list<node-name>（各≤16 項） | D | 碼現物（死欄激活，§4a） |
| meta.description / purpose | prose | optional | ≤300 / ≤300 | D | v2新 |
| meta.applicability[] | list[prose] | optional | 每項≤120、≤8 項 | D | v2新 |
| meta.groups[] | list[str] | optional | `^[a-z][a-z0-9-]*$`（保留組例：bootstrap/meta——steps.py 現物詞表，profile 側僅陳述） | S | v2新 |
| meta.provenance.generated_by | enum | required | {hand-ported, model-generated, human-authored} | S | v2新 |
| meta.provenance.model | prose | optional | ≤120（生成器自述） | S | v2新 |
| meta.provenance.approved_by[] | list[prose] | optional（鍵在則≥1 項） | `^\d{4}-\d{2}-\d{2}: <裁決文>` ≤200/項 | S | v2新·REV2.2.2 定形 |
| identity.version | int | required | [1,∞) | S | 碼現物 |
| identity.declared_ok | bool | required | — | S | 碼現物 |
| identity.fingerprints[].id | str | **required（REV2.2）** | ID，槽內唯一（§3.0 引用目標） | S | v2新 |
| identity.fingerprints[].pattern | regex | required | ≤512，compile 過 | S | 碼現物 |
| identity.fingerprints[].cite | str | required | 非空；observed-bytes→event id/路徑形，human-provided→人給出處 | S | 碼現物 |
| identity.fingerprints[].source | enum | required | {observed-bytes, human-provided} | S | v2新（S1） |
| identity.fingerprints[].reviewed_by | list[prose] | optional（存在義務**不由 presence 表達**——RC1 統一執行 OR；鍵在則每項 ≤200、≥1 項） | 每項≤200 | S | v2新 |
| identity.fingerprints[].proof[] | list[str] | optional（同 RC1） | 每項機械引用形：`file:<路徑>[#L{n}]` \| `sha256:<64hex>` \| `git:<7-40hex>` \| `event:<id>`（封閉四形，REV2.2.2 定案） | S | v2新（S6） |
| identity.fingerprints[].event_scope | enum | optional | {run_started, run_status, stage_marker, worker_spawned, worker_status, tool_call, tool_result, artifact, message}（VERIFIED：events.py KINDS 九值逐列） | S | v2新 |
| grammar.version | int | required | [1,∞) | S | 碼現物 |
| grammar.contract_paths[].id | str | required | ID | S | v2新 |
| grammar.contract_paths[].pattern | regex | required | ≤512 | S | 碼現物 |
| grammar.contract_paths[].cite | str | required | 非空 | S | 碼現物 |
| grammar.lines[].id | str | required | ID | S | v2新 |
| grammar.lines[].kind | enum | required | ENUM{task-complete, fix-round, ruling, parked, final-review, minor-deferred, ledger-identity}（VERIFIED：LEDGER_LINES 七值逐列；claims.kind 同表） | S | 碼現物 |
| grammar.lines[].pattern / cite | regex / str | required / required | ≤512 / 非空 | S | 碼現物 |
| grammar.scripts[].id | str | required | ID | S | v2新 |
| grammar.scripts[].name | str | required | ID，檔內唯一 | S | 碼現物 |
| grammar.scripts[].invoke_pattern / task_arg | regex | required / optional | ≤512 | S | 碼現物 |
| grammar.scripts[].cite | str | required | 非空 | S | 碼現物 |
| grammar.claims[].id | str | required | ID | S | v2新 |
| grammar.claims[].kind | enum | required | 同 lines.kind 七值表（碼現物子集：task-complete；共用詞表=一個 enum 定義兩處引用，非第二張表） | S | 碼現物 |
| grammar.claims[].pattern / cite | regex / str | required / required | ≤512 / 非空 | S | 碼現物 |
| grammar.checks[].id | str | required | ID | S | v2新 |
| grammar.checks[].check | str | required | `^[a-z][a-z0-9-]*$`（**工具家族名非封閉 enum**——碼現物詞表 {build,lint,test} 不閉合，強列舉=假封閉；封閉性由格式＋cite 承擔） | S | 碼現物·REV2.2 更正 |
| grammar.checks[].tool | str | required | `^[a-z][a-z0-9._-]*$` ≤40（碼現物 12+ 值家族同款命名法） | S | 碼現物 |
| grammar.checks[].pattern | regex | required | ≤512 | S | 碼現物 |
| grammar.checks[].requires_zero_failure | bool | optional | 預設 false | S | 碼現物 |
| grammar.checks[].node | node-name | optional | 裸名指向存在節點（綁定驗證所屬步驟，L1.name） | S | v2新·REV2.2.1 定形 |
| grammar.checks[].cite | str | required | 非空 | S | 碼現物（_ROW_SLOTS 列 optional→v2 升必填，§7-A2 案） |
| workflow.version | int | required | [1,∞)；v2 檔=2 | S | 碼現物 |
| workflow.nodes[].id | str | required | ID，槽內唯一 | S | v2新 |
| workflow.nodes[].kind | enum | optional | {task, gate, fork, join}；預設 task | S | v2新 |
| workflow.nodes[].label | prose | optional | ≤80 | D | v2新 |
| workflow.nodes[].purpose | prose | optional | ≤300（brief 一.3「步驟目的」的正式落點——§1 row3 裁決） | D | v2新 |
| workflow.nodes[].done_when[] | list[ref] | optional | targets={artifact, check}（完成條件引用形，禁自由文字） | S | v2新 |
| workflow.nodes[].check_ref[] | list[ref] | optional＋RC3（kind=gate⇒≥1） | targets={check} | S | v2新 |
| workflow.nodes[].requiredness | enum | optional | {required, optional, conditional, unknown} | S | v2新 |
| workflow.nodes[].condition_ref | ref | conditional-on: 本 row requiredness=conditional（RC4 雙向） | targets={check, quality, node}；語義=「本節點只在該條件成立時在序列中」 | S | v2新·REV2.2.1 新增 |
| workflow.edges[].from / to | node-name | required | 端點必存在（L1.name）；裸名，禁 kind: 前綴 | S | v2新·REV2.2.1 定形 |
| workflow.edges[].kind | enum | required | {sequential, parallel, branch, retry, rollback} | S | v2新 |
| workflow.edges[].on | enum | optional（存在與否由 **RC2**（跨 row：看源節點 kind）裁定，非 presence） | {pass, fail} | S | v2新 |
| workflow.edges[].condition_ref | ref | conditional-on: 本 row kind=branch | targets={check, quality, node}（§3.0 條件代數） | S | v2新 |
| workflow.edges[].max_attempts | int | optional | bounds [2,∞) | S | v2新 |
| workflow.artifacts[].id | str | required | ID | S | v2新 |
| workflow.artifacts[].node | node-name | optional | 裸名指向存在節點（L1.name） | S | v2新·REV2.2.1 定形 |
| workflow.artifacts[].requiredness | enum | required | {required, optional, conditional, unknown} | S | v2新 |
| workflow.artifacts[].condition_ref | ref | conditional-on: requiredness=conditional | targets={check, quality, node} | S | v2新 |
| workflow.artifacts[].carries | table | required | `fields: {kind: enum{path,line,script,check,claim,event}; ref: 依 kind 判——行類→該 kind 槽存在 id；event→ArtifactKind 名（ID 格式、開放集——碼現物 ArtifactPayload.kind 非 enum，VERIFIED）}`；鍵封閉 | S | v2新 |
| workflow.artifacts[].purpose | prose | optional | ≤200 | D | v2新 |
| workflow.quality[].id | str | required | ID | S | v2新 |
| workflow.quality[].statement | prose | required | ≤300（呈現文本；強制語義全住 enforced_by） | D | v2新 |
| workflow.quality[].enforced_by | ref | optional | targets={check, claim}（L8；缺席=不強制，UI 標 Unspecified） | S | v2新 |
| workflow.roles[].role | str | required | ID，槽內唯一。**roles 非引用目標**（REV2.2.1 裁決：kind 集無 role；lane_by=role 是渲染策略不是引用） | S | v2新 |
| workflow.roles[].responsibility | prose | optional | ≤200 | D | v2新 |
| workflow.roles[].tools[] | list[str] | required | 每項 `^[a-z][a-z0-9._-]*$` ≤40、≤20 項；陳述性（不產生匹配——歸因永遠住 worker 觀測面，§4c 豁免條同族） | S | v2新 |
| workflow.completion.requires[] | list[ref] | required（≥1） | targets={artifact, check}；L8 | S | v2新 |
| workflow.completion.note | prose | optional | ≤200 | D | v2新 |
| workflow.phases / phase_order / skill_steps / evidence_classes | v1 槽 | v2 檔禁現（混寫=紅） | phases: table[str→str]；phase_order: list[str]；skill_steps: table（碼現物 StepLayer 宣告側）；evidence_classes: list enum{skill-marker, declared, tool-call, tool-result, test-run, git-commit, artifact, message, delegation, status}（10 值逐列，VERIFIED profiles/superpowers.py） | 混 | 碼現物·遺留 |
| conformance.version | int | required | [1,∞) | S | 碼現物 |
| conformance.pins[].grammar_row | ref | required | v2 形 targets={path,line,script,check,claim}；v1 碼形 `slot[index]` 僅 v1 檔合法（派生規則見 §6.1 生成鏈註） | S | 碼現物+v2 形 |
| conformance.pins[].test_id | str | required | `::` 分隔 pytest node id 形；測試必存在（既有釘律照舊） | S | 碼現物 |
| conformance.counterexamples[].rule | str | required | `^[A-Z0-9-]+$`（規則 id 名） | S | 碼現物 |
| conformance.counterexamples[].test_id | str | required | 同上 | S | 碼現物 |
| conformance.provenance | prose | optional | ≤2000（**prose-in-S 唯一例外登記**：審計文本，永不進匹配/呈現邏輯） | S* | 碼現物 |
| gating.version | int | required | [1,∞) | S | 碼現物 |
| gating.observation_gate | enum | required | {grammar_scoped, identity_scoped} | S | 碼現物 |

## 7. 需要 OWNER 修訂的法律條款（逐字提案，核可前本設計全部擱置）

- **A1**（§19:582-586＋`profiles/__init__.py:35-36` docstring）：`「純 Python 承載」→「純 Python 承載為內建 Profile 之形態；外部作者存在後，資料檔經註冊門匯入——『註冊即 lint、零 runtime validator』語義原樣保持」`。§19 本體逐字不動（additive-append 律），修訂以 §23 新節登記（§22 先例形）。
- **A2**（§19:604-606）：確認 loader 住後端、葉目錄 stdlib-only 帽維持——**無文字改動，屬裁決確認**。
- **A3**（§21.3 bridge）：同意 E4 走選項 b，`test_extensibility_fake_runtime.py:181/:377` roster 釘依 re-pin 程序換形（`⊇ {"superpowers"}`＋stability 閘腿）。
- **A4**（新增紅線句）：宣告面同受 confidence 禁令（本設計 §3 已內建；登記為條文一句以防後續刀走樣）。
- 現行紅線**全數零動**：events/collector/storage/normalizers/ingest、contracts §1–§22 verbatim、golden digest（`1f41b393…` 在 E1–E3 dark 期間**可證明不變**：空目錄 digests byte-equal 腿）。

## 8. 完整範例——superpowers Profile（REV2.2.2）

**本範例通過四層機器驗證**：tomllib 解析｜jsonschema（生成 schema 實庫驗證 PASS）｜語義儀（V/L/RC/T 全表）｜覆蓋矩陣 **29 規則 × 56 負例，每規則有 target-only 負例**（抗攔截審查——不靠別條規則先抓充數）。與前輪差異：`workflow.version/grammar.version` 補齊（schema 自測抓到的 presence 漂移）；proof/approved_by 改封閉引用形；`[conformance]` 空清單以缺席表達；emphasize/邊端點全裸形。語義重點同 REV2.2.1（指針/引用二分、RC1–RC4、跳過菱形 plan→(setup?)→implement 即 L10(c)＋T4）。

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
approved_by = ["2026-12-07: owner port 裁決「把 superpowers 做出來再跟原版對照」"]

[identity]
version = 1
declared_ok = true

[[identity.fingerprints]]
id = "skill-view-hit"
pattern = '''(?i)skill_view\("superpowers:|superpowers:[a-z-]+'''
cite = "argus/adapters/superpowers.py:42@14c58b5"
source = "human-provided"
proof = ["file:docs/evidence/v010-m2/GOLDEN.sha256", "git:1be1da6"]

[grammar]
version = 1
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

[[grammar.scripts]]
id = "task-done"
name = "task-done"
invoke_pattern = '''(?:^|[;&|]\s*)(?:(?:bash|sh|zsh|python3?|uv run)\s+)?(?:[\w./-]*/)?task\-done(?:\.sh)?\b'''
cite = "argus/profiles/superpowers.py _SCRIPT_ROWS（verbatim row）"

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
version = 2
[[workflow.nodes]]
id = "design"
purpose = "拿出可被否決的形態"

[[workflow.nodes]]
id = "plan"
purpose = "切成可執行的刀"

[[workflow.nodes]]
id = "setup"
requiredness = "optional"
purpose = "把可重復的環境步驟固化"

[[workflow.nodes]]
id = "implement"
done_when = ["artifact:ledger"]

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
done_when = ["artifact:blade-commit"]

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

[[workflow.artifacts]]
id = "run-report"
node = "finish"
requiredness = "optional"
carries = { kind = "event", ref = "report" }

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
  （過渡觀察＋candidate 徽標，§5.5）vs candidate→stable 直接升級。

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


## 13. Entry Value Constraints（REV2.2 重整——presence 與 value_domain 分離）

**原則**：profile 檔每個 entry 的合法值是**資料不是口頭法**；Argus 永不
補值，客戶端模型永不越界。全部規則住在 §6.1 型別系統＋FIELD_DOMAINS 一張
表；本節只定驗證次序與錯誤接口。

**13.1 兩組獨立規則（REV2.2 結構重整）**：
- **Presence 規則（row-local only，REV2.2.1）**：`required` 缺鍵＝紅；
  `optional` 缺鍵＝unspecified（合法，UI 渲染 chip）；`conditional-on:<pred>`
  ——**pred 只准引用本 row 其他鍵**。跨 row／跨檔狀態的存在義務不進 presence，
  住 §6.1 RC 表（RC1 指紋授權、RC2 gate-on、RC3 gate-check_ref、
  RC4 node-conditional）：fp.reviewed_by 的存在由 RC1 裁、edges.on 由 RC2 裁。
  presence 層因此純語法、schema 可完整投影——這是它與 relational 的分界。
- **Value_domain 規則**（鍵在時值合不合法）：type → enum values → format
  regex → bounds → ref targets（存在性另立 V3 層）。presence 通過才有
  value_domain 檢查——**兩組規則永不分離於任何一個欄位，但各自單源**。
- 型別與巢狀結構的正式定義見 §6.1 型別系統表（原 REV2.1「四元組」並入：
  type∈九 primitive；requiredness→presence；values/bounds/format/ref-targets
  →value_domain；plane 不變）。

**13.2 unknown 語義（不變）**：三態——required 缺＝紅；optional 缺席＝
unspecified（合法）；特定 enum 欄（requiredness 族）值集內含顯式 `unknown`。
**禁**空字串/空清單/null 表達未知；模型無法判定的正確動作=**省略整個鍵**。

**13.3 生成器契約三句（不變＋補一）**：forge prompt 由 schema 生成自動帶
值域；越界在載入期拒，錯誤回顯合法值集；**（REV2.2 補）載入器內部規則
必須從 FIELD_DOMAINS 讀取——validate()/schema/prompt 三者的值域字串若
不同源，等值釘腿 (b)(c) 紅**。

**13.4 範例三視圖（同一 FIELD_DOMAINS 條目的三個投影——carries 結構三處全同）**：
```python
# 源（FIELD_DOMAINS 條目）
"workflow.artifacts": {
  "id":            {"type": "str",  "presence": "required", "format": KEBAB, "plane": "S"},
  "node":          {"type": "node-name", "presence": "optional", "plane": "S"},   # 裸名指針，非 ref
  "requiredness":  {"type": "enum", "presence": "required", "values": ["required","optional","conditional","unknown"], "plane": "S"},
  "condition_ref": {"type": "ref",  "presence": "conditional-on: requiredness=conditional", "targets": ["check","quality","node"], "plane": "S"},
  "carries":       {"type": "table","presence": "required", "fields": {
      "kind": {"type": "enum", "presence": "required", "values": ["path","line","script","check","claim","event"]},
      "ref":  {"type": "str",  "presence": "required", "format": "ID；語義依 kind：行類→該 kind 槽必存在此 id（V3 層查），event→ArtifactKind 名（開放集，觀測面印證）"}},
      "plane": "S"},
  "purpose":       {"type": "prose","presence": "optional", "max_len": 200, "plane": "D"},
}
```
```toml
# TOML 面（與 §8 範例、§3.5 定義逐字同構）
[[workflow.artifacts]]
id = "plan-doc"
requiredness = "conditional"
condition_ref = "node:setup"
carries = { kind = "path", ref = "plan-doc" }   # ref=grammar.contract_paths 行 id（與 §8 同體）
```
```json
// REV2.2.2 實產物：`gen_schema_preview.py` 機械生成 → `profile-spec-v1-preview.json`（9.9KB，全檔）。此處節選 workflow 三槽投影。
// self-test：`jsonschema.validate(superpowers-example.toml→dict, 本schema)` = **PASS**（form 層真跑，非展示品）。**REV2.2.3 must-reject 三探針**（self-test 實跑）：branch 缺 condition_ref→REJECTED｜conditional node→REJECTED｜conditional artifact→REJECTED。**本刀最重要的更正**：REV2.2.2 的 if/then 投影在形層其實全失能——雙重巢狀 bug ＋ jsonschema 的 `if` 對缺鍵物件空洞為真（修法：if 必帶 `required:[trigger欄]`，已入生成器註解）。當時宣稱的 PASS 只證明正例通過、未證明防堵——「以 PASS 數代替契約審查」正是 owner 警告的模式，教訓登記 §19-A4。另曾抓到兩個 presence 漂移（workflow/grammar.version）——已補。
{
 "$schema": "https://json-schema.org/draft/2020-12/schema",
 "x-toml-mapping": "array-of-tables=rows; 鍵缺席=unspecified; 空清單僅 EMPTY-OK 槽（§6.1）",
 "x-loader-only": [
  "RC1–RC4 relational constraints",
  "L1–L10/T graph laws",
  "ref 存在性（V3）",
  "node-name 指針解析（L1.name）"
 ],
 "properties.workflow.items": {
  "$comment": "(便覽節選) workflow 行投影",
  "properties": {
   "edges": {
    "items": {
     "type": "object",
     "properties": {
      "from": {
       "type": "string",
       "pattern": "^[a-z][a-z0-9-]{0,63}$"
      },
      "to": {
       "type": "string",
       "pattern": "^[a-z][a-z0-9-]{0,63}$"
      },
      "kind": {
       "enum": [
        "sequential",
        "parallel",
        "branch",
        "retry",
        "rollback"
       ]
      },
      "on": {
       "enum": [
        "pass",
        "fail"
       ]
      },
      "condition_ref": {
       "type": "string",
       "pattern": "^(check|quality|node):[a-z][a-z0-9-]{0,63}$"
      },
      "max_attempts": {
       "type": "integer",
       "minimum": 2
      }
     },
     "required": [
      "from",
      "to",
      "kind"
     ],
     "additionalProperties": false,
     "allOf": [
      {
       "if": {
        "properties": {
         "properties": {
          "kind": {
           "const": "branch"
          }
         }
        },
        "const": "branch"
       },
       "then": {
        "required": [
         "condition_ref"
        ]
       }
      }
     ]
    }
   },
   "artifacts": {
    "items": {
     "type": "object",
     "properties": {
      "id": {
       "type": "string",
       "pattern": "^[a-z][a-z0-9-]{0,63}$"
      },
      "node": {
       "type": "string",
       "pattern": "^[a-z][a-z0-9-]{0,63}$"
      },
      "requiredness": {
       "enum": [
        "required",
        "optional",
        "conditional",
        "unknown"
       ]
      },
      "condition_ref": {
       "type": "string",
       "pattern": "^(check|quality|node):[a-z][a-z0-9-]{0,63}$"
      },
      "carries": {
       "type": "object",
       "properties": {
        "kind": {
         "enum": [
          "path",
          "line",
          "script",
          "check",
          "claim",
          "event"
         ]
        },
        "ref": {
         "type": "string",
         "pattern": "^[a-z][a-z0-9-]*$"
        }
       },
       "required": [
        "kind",
        "ref"
       ],
       "additionalProperties": false
      },
      "purpose": {
       "type": "string",
       "maxLength": 200
      }
     },
     "required": [
      "id",
      "requiredness",
      "carries"
     ],
     "additionalProperties": false,
     "allOf": [
      {
       "if": {
        "properties": {
         "properties": {
          "requiredness": {
           "const": "conditional"
          }
         }
        },
        "const": "conditional"
       },
       "then": {
        "required": [
         "condition_ref"
        ]
       }
      }
     ]
    }
   },
   "nodes": {
    "items": {
     "type": "object",
     "properties": {
      "id": {
       "type": "string",
       "pattern": "^[a-z][a-z0-9-]{0,63}$"
      },
      "kind": {
       "enum": [
        "task",
        "gate",
        "fork",
        "join"
       ]
      },
      "label": {
       "type": "string",
       "maxLength": 80
      },
      "purpose": {
       "type": "string",
       "maxLength": 300
      },
      "done_when": {
       "type": "array",
       "items": {
        "type": "string",
        "pattern": "^(artifact|check):[a-z][a-z0-9-]{0,63}$"
       },
       "minItems": 1,
       "maxItems": 16
      },
      "check_ref": {
       "type": "array",
       "items": {
        "type": "string",
        "pattern": "^check:[a-z][a-z0-9-]{0,63}$"
       },
       "minItems": 1,
       "maxItems": 16
      },
      "requiredness": {
       "enum": [
        "required",
        "optional",
        "conditional",
        "unknown"
       ]
      },
      "condition_ref": {
       "type": "string",
       "pattern": "^(check|quality|node):[a-z][a-z0-9-]{0,63}$"
      }
     },
     "required": [
      "id"
     ],
     "additionalProperties": false,
     "allOf": [
      {
       "if": {
        "properties": {
         "properties": {
          "requiredness": {
           "const": "conditional"
          }
         }
        },
        "const": "conditional"
       },
       "then": {
        "required": [
         "condition_ref"
        ]
       }
      }
     ]
    }
   }
  }
 }
}
```
（**分工精確定義（REV2.2.1）**：JSON Schema 面管**形**——type/presence/
enum/format/bounds/max_len（單欄與同 row 可判者，含 row-local
conditional-on）；Loader V3 管**義**——ref 目標存在性、§3.0 引用矩陣、
node-name 指針解析、RC1–RC4 全域律、L/T 圖律。schema 不得宣稱跨 row 條件
（那是 RC 表的工作）；loader 不得內嵌第二份形規則（它讀 FIELD_DOMAINS
派生的同一張表）。此為 §2「JSON Schema 不當執行期驗證器」原語的精確化，
本體未動。）

**驗證次序（載入門）**：V1 型別＋presence → V2 value_domain（enum/format/
bounds）→ V3 ref 存在性＋§3.0 矩陣（全檔掃完才查，報錯含建議集）→
V4 圖律 L1–L10＋L7′＋T1–T4 → V5 plane 紀律（D-plane 文字現蹤 S 邏輯=紅；
唯一例外 conformance.provenance 已登記）→ V6 授權閘（非 candidate 檔逐條
proof[]∨reviewed_by，S6）。六層全過才進 registry；任何一層紅＝整檔拒絕，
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

---

## 16. REV2.2 修訂登記（owner brief 12/11 REV2.2，design-only）

| # | 問題 | 裁決 | 位置 | 證據性質 |
|---|---|---|---|---|
| P1 | §2 仍寫「schema 從 `_ROW_SLOTS`＋槽型註解生成」——與 §6.1 FIELD_DOMAINS 單源鏈同檔打架 | **CLEANED** | §2 生成鏈改「lint/schema/prompt 唯一輸入=FIELD_DOMAINS」；等值釘定稿三腿 (a)(b)(c) | 文本矛盾實查（REV2.1 殘留） |
| P2 | presence 與 value_domain 混寫在「四元組」裡；型別無正式定義 | **RESTRUCTURED** | §13 重整：型別系統 9 primitives（str/regex/int/bool/enum/ref/prose/list/table）＋presence 三修飾（required/optional/conditional-on）＋值域檢查僅鍵在時跑；巢狀規範 block>slot>row>field | 設計定案（roster 全欄按此重排） |
| P3 | 引用 kind 缺 line/script/fingerprint；branch/artifact 條件與一般引用無分別 | **COMPLETED** | §3.0 引用矩陣：kind 封閉集 10 值；`edge` 從可引用集**移除**；條件代數統一 condition_ref∈{check,quality,node}（branch 與 artifact conditional 共用）；完成/強制/承載各槽值域逐列 | 設計定案＋VERIFIED（events.py KINDS 九值、ArtifactPayload.kind 非 enum） |
| P4 | S1 寫「非 candidate 必填 reviewed_by」與 S6「proof∨reviewed_by」矛盾；S2/S3 殘「影子面」 | **UNIFIED** | S1 改二選一＋報錯點名缺證行；S2 影子面一詞作廢（candidate=離線評估、development=過渡徽標）；S3 逐條出示 proof/ reviewed_by 滿足形；roster/範例同步（fp +id +proof[]） | 文本矛盾實查＋VERIFIED（superpowers wire golden 行級證據在案） |
| P5 | carries 三視圖不同構（13.4 JSON 面還是 oneOf 手寫形） | **UNIFIED** | 三視圖全同 `{kind, ref}`；JSON 面改為**機械投影示例**（type:object/required/pattern——由表生成，非手寫） | 設計定案（§13.4 重寫） |
| P6 | 「134 checks」只是範例自查——規則無 must-fail 覆蓋 | **UPGRADED** | 規則覆蓋儀：正例 0 違規＋21 負例（每規則一變體）**21/21 caught**；覆蓋矩陣即 gates 輸出 | VERIFIED（本刀實跑） |
| P7 | Step 承載位置未裁決（§1 row3 說 skill_steps、roster 說 nodes——同檔兩源） | **ADJUDICATED** | **Step 正式宣告承載 = workflow.nodes[kind=task]**（+purpose ≤300 D、+done_when[] refs）；輸入/輸出=邊與 artifacts 的反向鍵，不設欄；skill_steps=v1 遺留槽禁混寫；觀測面 StepLayer 一字不動 | 設計裁決＋VERIFIED（StepLayer 欄位實查 step_id/title/status/evidence/observable） |
| P8 | edge id 必要性未裁；可引用行 id 必填與否散落 | **ADJUDICATED** | edge **不設 id**（唯一正當理由=非引用目標——REV2.2.3 更正：先前「(from,on) 唯一標識」為錯誤主張，該對不唯一）；所有可被引用槽（fingerprints/grammar 五行/nodes/artifacts/quality）在 v2 檔 **id 必填**，指向無 id 行=紅；v1 碼形 `slot[index]`（pins）僅限 v1 檔（roles 可否被引用＝懸而未決→REV2.2.1-Q5 裁決：不可） | 設計裁決＋VERIFIED（碼行無 id 欄、pins 用 slot[index] 形） |

**更正登記（誠實欄）**：REV2.1 roster 宣稱 checks.check 封閉六值——實查碼現物
只有 {build,lint,test} 三值且非 loader enum（開放命名域）。REV2.2 改判：
`check`=格式封閉（kebab）＋cite 必填的**名**欄，不冒充 enum（issue 6「不得
引用未列出的外部詞表」的正確解是**如實宣告開放性**，不是偽造封閉）。
tool/event-ref 同理按格式封閉。

架構六區塊/TOML/E1–E4 不動；擴充計數仍 4；代碼 diff 0；無 RE-PIN；不進 K0。

---

## 17. REV2.2.1 修訂登記（owner brief 12/11 REV2.2.1，一致性收口）

| # | 問題 | 裁決 | 位置 | 證據性質 |
|---|---|---|---|---|
| Q1 | presence 的 conditional-on 只准 row-local 謂詞，fp.reviewed_by／edges.on 卻依賴跨 row 狀態 | **SPLIT** | presence=純 row-local（schema 可投影）；跨 row/跨檔條件收編 **RC1–RC4 relational 表**（§6.1），roster 以 RC-n 引用；§13.1 同步 | 設計矛盾實查（§1–§16 全檢產物） |
| Q2 | edges.from/to 宣告 ref(node) 卻寫裸名，與 §3.0 kind:id 文法撞車 | **ADJUDICATED** | 新原語 **node-name**（裸名指針，存在性=L1.name）：邊端點/artifact.node/checks.node/emphasize 全改此型；`node:` 前綴只准住 condition_ref。指針/引用二分入 §3.0 | 實查：roster 說 ref、範例寫裸名、儀查 `^node:`——三處三份法 |
| Q3 | nodes.requiredness=conditional 指向「done_when 內 condition_ref」——該欄不存在 | **FIXED** | node 新增正式欄 `condition_ref`（targets={check,quality,node}；RC4 雙向律）；done_when 回本職（完成條件，非存在條件） | 空引用實查 |
| Q4 | §13.4 carries ref=sdd-plan-root 與 §8 行 id plan-doc 不同體；schema/loader 分工含糊 | **UNIFIED** | 改 ref="plan-doc"；13.4 尾段精確分工：Schema=形（單欄+row-local）、Loader V3=義（存在性+矩陣+RC+圖律） | 文本不一致實查 |
| Q5 | roles 是否引用目標未裁 | **CLOSED** | roles 非引用目標：kind 集無 role、無 id 欄、role 名槽內唯一；企圖引 role=V3 紅 | 設計裁決（全檔無欄引用 role；lane_by=role 係渲染策略） |
| Q6 | 規則覆蓋有假陽性（RC2 負例實際由 L6.out 頂數） | **CLOSED** | 覆蓋儀重寫為 26 規則 id×(正例構造+must-fail 變體)，**46 負例全抓**；矩陣輸出進 gates；過程中儀自身被抓兩缺陷（RC2 死條件、allidx 鍵倒置）——如實登記 | VERIFIED（本刀實跑：POS 0＋COVERAGE 全綠） |

**§1–§16 全文一致性復核記錄（本刀）**：kind:id/裸名混寫 9 處定形（Q2）；
presence 跨 row 宣稱 3 處收編 RC（Q1）；§13.4↔§8 同體（Q4）；「影子面」再掃=0；
beta 再掃=0；requirements 再掃=僅存廢止登記條文；emphasize/checks.node 型別
與儀一致；§16-P8 懸帳註記（Q5）。架構不動、擴充仍 4、代碼 diff 0、無 RE-PIN、
不進 K0。

---

## 18. REV2.2.2 修訂登記（owner brief 12/11 REV2.2.2）

| # | 問題 | 裁決 | 位置 | 證據性質 |
|---|---|---|---|---|
| R1 | node-name 無正式值域；§13.4 JSON 面仍投影 `^node:` 前綴形 | **FIXED** | node-name=詞形 NAME64（動態目標集，存在律 L1.name 住 loader）；JSON 面裸形 pattern；全檔 id 欄統一 NAME64 | 型別定義補全 |
| R2 | fp.reviewed_by/proof 用「conditional-on 跨檔」描述 presence——RC1 又管同一事（雙源） | **UNIFIED** | 兩欄 presence=**optional**（鍵在則 ≥1 項＋格式律）；存在義務**唯 RC1 執行**；S6 標注執行點；presence 表再無跨檔宣稱 | 契約矛盾實查（REV2.2.1-Q1 收尾未淨處） |
| R3 | conditional-on 的 schema 投影只有口頭法，無實產物 | **REALIZED** | `gen_schema_preview.py`→`profile-spec-v1-preview.json`（draft 2020-12，if/then 投影 row-local conditional-on；x-loader-only 宣告 RC/L 不入形層）＋**jsonschema 庫實庫自測 PASS**。自測當場抓到兩個 presence 漂移（workflow.version／grammar.version 範例缺席）——roster 宣稱 required 而範例與儀都漏了：儀補 `grammar.version` 等四塊 presence 檢查、範例補欄 | VERIFIED（本刀實跑輸出） |
| R4 | 空清單一律紅（§2）與範例 pins=[] 直接打架；EMPTY-OK 無表 | **TABLED** | §2 空清單分槽裁定表（EMPTY-OK：fingerprints/grammar 五槽/pins/counterexamples/view_hints 族；禁空：applicability/groups/approved_by/proof/reviewed_by/done_when/check_ref/tools/requires）；儀 V2.empty＋負例；範例空清單改缺席 | 文本自相矛盾實查 |
| R5 | str/proof[]/approved_by[]/emphasize[]/table[str→str] 值域未淨 | **CLOSED** | proof=機械引用封閉四形（file:/sha256:/git:/event:）；approved_by=`^YYYY-MM-DD: 文` 形；emphasize=NAME64 裸形＋存在；labels=**v2 檔禁現**（V1.legacy-key）；所有 id=NAME64 | 值域封閉（偽開放=假誠實，全閉或如實標動態集） |
| R6 | 多出邊/跳過/並行語義空白——UI 被迫猜「兩條邊是同跑還是擇一」 | **LEGISLATED** | 新律 **L10 出邊形態**（四形：單 sequential／全 branch／跳過菱形／terminal）＋**T4 語義表**（skipped=渲染詞，由 optional＋後序印證合成推得，零模型零新狀態欄位）；儀 L10 檢查＋target-only 負例；正例 plan→(setup?)→implement 即菱形合法形 | 設計空白補全（流程圖無歧義原則） |
| R7 | §2/§3/§6.1/§8/§13 契約一致性復核 | **AUDITED** | 混寫源掃零（emphasize/端點裸形統一）；§13.4=實產物節選；九律→十律＋T4 全文引用同步；§5.5/§5.6/§16/§17 條文與新表無衝突復查 | 本刀全文重讀（非僅新增段） |

**覆蓋誠實登記**：本刀負例從 46→56，但**增數非重點**——重點是 target-only
審計（每規則一負例「只抓本條」）揪出 REV2.2.1 的 4 個假陽性負例（L1.uniq/L2/
L5/L6.out 的變體實際被 L7/RC2/L10 先攔）——已全部改造成單規則命中形。
規則總數 26→29（V2.empty／V1.legacy-key／L10）。架構不動、擴充仍 4、
代碼 diff 0、無 RE-PIN、不進 K0。

---

## 19. REV2.2.3 修訂登記（owner brief 12/11 REV2.2.3）

| # | 問題 | 裁決 | 位置 | 證據性質 |
|---|---|---|---|---|
| A1 | EventKind/ArtifactKind 兩詞混用；carries.event 引用目標三處三種說法 | **SPLIT** | §3.0/§3.5/§6.1 定案：EventKind=九值封閉（只住 fp.event_scope，events.py:36-46 碼現物）；ArtifactKind=payload.kind 產物類型名（**開放集＋ID 格式**，openapi 實查無 enum——如實標開放）；`event:` 從引用 kind 空間**移除**（carries 的 event 分支由自身 table 規則管，不開第二條路） | VERIFIED（代碼實查） |
| A2 | 「(from,on) 唯一標識」是錯誤主張（同 gate 兩條 pass 邊即反例） | **RETRACTED** | edge 無 id 的唯一正當理由=非引用目標；兩處原文更正並登記撤回 | 本刀反證構造 |
| A3 | `stated = "unspecified"` 無 Schema 承載（roster 無欄、投影不出）＝口頭法 | **DELETED** | unspecified 唯一形=鍵缺席；§2 定稿 | 契約-實裝落差實查 |
| A4 | §13.4 if/then 宣稱能防堵，實測**三探針全不防** | **FIXED＋LESSON** | 兩層根因：生成器雙重巢狀 bug；jsonschema `if` 對缺鍵物件**空洞為真**（修正：if 必帶 required:[trigger]）。must-reject 三探針入 self-test：branch／node／artifact 全 REJECTED。**教訓**：REV2.2.2 的「jsonschema PASS」只驗正例，形層的防堵從未被證明——PASS 數≠契約審查，本刀的交付標准改為「每個 must-reject 有實跑輸出」 | VERIFIED（本刀實跑，修前 NOT CAUGHT 記錄在案） |
| A5 | L10 跳過菱形只寫了「經恰一個 optional 中間節」——m 的入出邊、串接、gate/fork/join、旁路標記全未定 | **COMPLETE** | 局部拓撲定稿（§3 L10(c) 註）：D(u,m,t) 五元組條件＋六種紅形枚舉；儀實現完整判別＋新負例×3（m 多出邊／串接 m2／m 是 gate）全部 target-only。**連帶撤銷 RC2.fail**：L6 明文 fail 集≥0，「gate 必有 fail 邊」是我早先私自加嚴——規則總數 29→28，如實登記 | 設計空白補全＋過律自查撤回 |
| A6 | 格式宣稱散落（kebab/NAME64/`^[a-z]…`/≤512 各寫各的） | **ALIASED** | §6.1 格式別名表 11 別名（ID/REF/RE/TOOLNAME/FAMILY/PROOFREF/DPROSE/PROSE(n)/PATHIDX/TESTID/ENUM）；roster 全欄改用別名；巢狀欄位遞迴引用格式定稿 | 契約文體統一（機檢友好） |

**五項復核（owner 指定）**：
- §2/§3/§6.1/§8/§13：carries.event 引用、unspecified 形、格式別名、version presence、EMPTY-OK——五處交叉比對一致（A1/A3/A6 落地後再掃：`event:` 作為 ref 出現 0 次、`stated` 0 次、roster 內裸正則 0 處）。
- 引用 kind 目標值域：9 kind 各有唯一值域定義（行槽/常數集），無一欄同時被兩種規則管。
- 可引用行 id：fingerprints/grammar 五行/nodes/artifacts/quality 必填 id 全在場（儀 V2.format×全槽）；edge/roles 如實非引用。
- 空集合：EMPTY-OK 表↔schema minItems↔儀 V2.empty 三者逐槽一致（比對記錄在 coverage-matrix 附註）。
- target-only：57 負例每規則至少一條「只命中本規則」；A4/A5 新增負例均為單發。

架構不動、擴充仍 4、代碼 diff 0、無 RE-PIN、不進 K0。
