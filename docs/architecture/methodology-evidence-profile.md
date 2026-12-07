# Methodology Evidence Profile — 契約規格（formal spec）

> 狀態：**設計基礎（未來版本）**——本檔不佔 v0.0.9 scope、不排定版本；
> 上位法律＝`docs/adr/0006-identity-observation-inference.md`（**Accepted**，
> owner 2026-12-06 六裁決：`docs/instructions/2026-12-06-v009-owner-decisions.txt`）；
> 閘門條文＝`contracts/semantic-pipeline.md` §18（條文內容已由裁決 2 批准立約；
> 檔頭 PROPOSED 標注轉正屬後續契約刀）。
> 來源：研究報告 §3、§4（owner 已採納其骨幹）。現況盤點見
> `docs/architecture/methodology-migration.md`。

## 1. 定義與定位

**Methodology Evidence Profile（方法論證據剖面）**＝一個方法論在 Argus 的
**全部描述性資料**的單一註冊單元：身分載體（指紋 regex／無）、觀測語法
（contract paths、ledger lines、scripts、claims、check rows）、工作流描述子
（phases、skill steps、evidence classes）、呈現提示（標籤、視圖、詞彙）、
一致性釘（pin tests、反例、出處引用）、觀測閘門宣告。

一句話法律：**它是純資料＋純 matcher；它不做判定，判定者讀它。**

對齊三份既有法律：

| 既有法律 | profile 的關係 |
|---|---|
| ADR-0002 | profile 是「fingerprint 表＋declared 值域」的超集容器——身分層只讀它的 `identity` 段 |
| ADR-0003 裁決 1＋5 | profile 就是「開放字串值域的註冊錨點＋顯示剖面欄」的遲到實現（Q3 主問已裁＝裁決 3「統一註冊單元；blocks 模組化、可缺席、各自獨立版本化」；驗收項登記殘留見 migration §6 Q3） |
| R15 placement law | profile 把散在 `evidence_grammar.py`／`check_grammars.py`／`superpowers.py` 的註冊資料表收攏成 per-methodology 一本檔冊——「擴充縫＝一列」升級為「擴充＝一份 profile」 |

**不是 Agent Card**：A2A 式 self-describing manifest 由被觀察方持有、屬自我
宣稱；Argus 法律（ADR-0002 裁決 5、§15 owner law）規定宣稱不構成判定。
profile 一律是**觀察方（本安裝）的註冊表資料**，同 `EVIDENCE_METHODOLOGIES`
seam 的定位。

## 2. 承載形態（shape 規範、載體自由）

normative shape 為**六段可缺席的 YAML-shaped 資料**；每個模組**各自獨立
版本化**（自帶 `version` 整數，read 端按自己理解的版本寬容讀取——加欄不升
major、改義必升 major）。實作載體建議先走純 Python 模組
（`argus/profiles/<id>.py`：stdlib-only、零 I/O、零 backend import——三個現存
grammar 模組的同一紀律；regex 與 cite 字串在 TOML 裡會醜，且 pin 測試要
import）；`profiles/<id>.toml`＋loader 留給外部作者貢獻的未來階段。

```yaml
# 範例 shape（僅示意結構，非任何真實 profile）
meta:
  version: 1
  id: <kebab-string>              # = ADR-0003 值域的註冊 id
  stability: development|candidate|stable   # OTel 三級標記（研究報告 §2.1）
  display_name: <string>
  labels: {<key>: <string>}
  view_hints: [<string>]          # ADR-0003 裁決 5 顯示剖面欄的合法形態（Q3 已裁——裁決 3）
identity:
  version: 1
  fingerprints:                   # 空陣列＝無指紋方法論（合法常態）
    - pattern: <regex>
      cite: <string>              # 法律出處（contract 章節/官方 docs URL）
      event_scope: <string>
  declared_ok: <bool>             # id ∈ declared 值域（SP-STRONG-02 路徑）
grammar:
  version: 1
  contract_paths: [{pattern, cite}]        # 未列路徑＝不認
  lines: [{kind, pattern, cite}]           # 認行形不讀心
  scripts: [{name, invoke_pattern, task_arg?, cite}]
  claims: [{kind, pattern, cite}]          # prose 只是宣稱（claim-only）
  checks: [{check, tool, pattern, requires_zero_failure}]
workflow:
  version: 1
  phases: {<name>: <desc>}
  phase_order: [<name>]                    # bootstrap/meta 為保留組
  skill_steps: {<skill>: [{step_id, title, observable, evidence[]}]}
                                           # 無編號步驟者如實 stage-direct，不杜撰
  evidence_classes: [<string>]             # 閉合觀測詞表（非 per-run 宣稱）
conformance:
  version: 1
  pins: [{grammar_row, test_id}]           # 每語法行 ↔ 每 pin test（TCK 式coverage）
  counterexamples: [{rule, test_id}]       # 每規則 ≥1 條近反例
  provenance: <string>                     # 逐字抽取紀錄＋drift check 慣例
gating:
  version: 1
  observation_gate: identity_scoped|grammar_scoped   # §18 兩值，預設 identity_scoped
```

**六段全部 optional；缺席＝該平面/該面關閉**（對應 UI 欄整個缺席，非 null、
非空陣列——鐵律 2）。`meta` 缺席則整個 profile 無 id，不得註冊。

## 3. 負空間條款（Must 系列，全沿用既有句法）

- profile **MUST NOT** 承載任何 compliance／confidence／意圖推論欄
  （推論平面紅線，ADR-0002 裁決 3、ADR-0005、ADR-0006 決策 3）。
- `identity.fingerprints` 以外的任何段**永不**作為 `methodology` 欄的輸入
  （grammar hit 不是第三種證據——ADR-0006 決策 1；紅線由契約明文＋
  `test_contracts` lint 雙釘，R-9）。
- 衍生碼 **MUST** 迭代 profile 行且源碼零方法論字彙（R15 掃描釘選照舊，
  對象改成 `argus/profiles/`）。
- grammar 列 **MUST** 與既有同族法律相容：path 需 contract root（R-2 檔名
  碰撞緩解）、command 匹配需經 `_mask_shell_text` 式語法視圖（R-1 costume
  位元組）、判測以 raw 全文為準、不取 excerpt（§Full-Text、R-6）。
- 一個 run 命中 ≥2 個 profile 的 **identity** 強載體 → `ambiguous`（C4 法
  照搬，身分平面）；命中 ≥2 個 **grammar-only** profile → 兩份觀測欄並列出、
  皆如實標註、零仲裁（§18 co-occurrence law；Q5 已裁＝裁決 4，逐字一致）。
- **純 matcher**：profile 模組內的函數只能是「字節/事件 → 命中列」的決定性
  純函數；任何跨段合成判定（例如「語法命中數 ≥3 就宣稱方法論」）皆為對
  三平面法的違反。

## 4. 註冊與驗證規則

1. **註冊縫**：`runtimes_registry.RuntimeSpec` 增第六片 `profile`
   （adapter id → frozen dict）；`profiles()` accessor 與
   `fingerprints()`/`workflows()` 同款橋接；import-direction lint 不動。
   註冊衝突規則沿用（同 id 不同 pattern → ValueError，shadowing 即歸因 bug 的出生地）。
2. **註冊即 lint**：註冊時結構驗證——id kebab 且全域唯一；stability ∈ 三值；
   regex 可 compile；cite 非空；`gating.observation_gate` ∈ §18 兩值；
   conformance 段的每個 `test_id` 必須在 pytest 收集時存在（coverage 矩陣
   缺一列＝未就緒，拒絕註冊或標記 degraded——細則留實作刀）。
3. **驗證即金剛**：任何「收攏既有散落資料進 profile」的重構，驗收＝重構
   前後 RunDetail 各欄 byte-identical（golden pin），`classify_recognition`
   舊呼叫點金剛沿用。
4. **降級矩陣**：每個「段缺席」組合一條 test——descriptor 缺席→欄缺席（§11）、
   profile 缺席→兩欄同進同出、`grammar_scoped` 命中但身份未解析→觀測欄在
   而 `methodology=unrecognized`（§18 新閘門的關鍵 case）。
5. **亂序重放**：事件亂序輸入 → 輸出 byte-identical（§16 已釘性質，升為
   profile 通則）。
6. **雙臂不對稱照登記不抹平**（builder-check #7）：任何新衍生的 import/live
   臂差異如實成文，不得以「修正」normalizer 的方式抹平。

## 5. 與現有 superpowers adapter descriptor 的關係（profile-vs-descriptor）

- `argus/adapters/superpowers.py` 的 `WORKFLOW`（:127）＋`PHASE_ORDER`（:149）
  ＋`SKILL_STEPS`（:255）＋`STAGE_DIRECT_SKILLS`（:450）＝今日 `workflow` 段的
  **事實原型**：`RuntimeSpec.workflows` 片餵給 `steps()` 讀取期衍生。
- **descriptor ≠ profile**：descriptor 只覆蓋六段中的 workflow 一段
  （外加 `fingerprints` 片＝identity 段的一欄）；profile 是超集——
  `argus/evidence_grammar.py` 全表＝grammar 段、`argus/check_grammars.py`
  ＝grammar.checks、RULES 表的 counterexample 慣例＝conformance 段、
  §15 閘門＝gating 段、ADR-0003 欠的顯示剖面＝meta 段。
- **遷移姿態（不加新機制）**：Path C（full adapter）在 profile 化之後＝
  「一份 profile 的六段全填」；superpowers adapter 平移為第一份完整 profile
  （byte-identical-behavior golden 為驗收，見 migration 檔）。
  過渡期 adapter 保留原樣繼續服務（legacy 至遷移完成），讀取端以
  「profile 優先、descriptor 兜底」或反向兜底的**單一適配點**銜接——
  適配點本身屬實作刀決定，本檔只釘「不得出現第二份事實來源」。
- **新 profile 的觀測欄命名族**：`<profile_id>_evidence`（RunDetail optional
  READ key，additive）；superpowers 的 `sdd_evidence` 保持原名以免破約。
  presence 法律逐字沿用 §15／§18。

## 6. 三條整合路徑與 profile 段的對應（研究報告 §5 採納）

| 路徑 | 適用 | 填哪些段 | methodology 欄 | 觀測欄 |
|---|---|---|---|---|
| **Path A** declared-only | 零自帶載體（如 TDD） | meta（＋display） | declared 才有值，否則 `unrecognized` | 只有通用 hints 級 |
| **Path B** grammar-profile | 無 runtime marker、有落盤慣例（如 Kiro 式 SDD、Spec Kit） | meta＋grammar（＋workflow/conformance 可選）＋gating=grammar_scoped | 同上（指紋空） | `grammar_scoped`：語法命中即出欄 |
| **Path C** full adapter | 有指紋載體（現況唯一 resident：superpowers） | 六段全填 | fingerprint ∪ declared | identity_scoped（凍結） |

選擇準則取決於「該方法論**有什麼載體**」，與本檔 §3 紅線合讀：三條路徑的
差別只在「身分從哪來」，觀測面共用同一套 profile 機制。

## 7. 紅線摘要（本規格不可協商面）

1. 身分平面零變動：`evidence[].type` 兩型；比較元組
   `(methodology, dev_activity, recognition)`；語法命中不是第三型。
2. 觀測只陳述不評行為：本檔與 §18 均不含任何服從判定字樣；
   「宣稱≠驗證」上屏（措辭法 §11/§14 語種無關沿用）。
3. 推論平面永久關門：ADR-0005 觸發條件成立前，「多訊號加權→像 Y」不得重啟。
4. 純讀取平面：events／collector／storage DDL／ingest／normalizer 零 diff。

## 8. 外部 SDD 資料可用性評估——GitHub Spec Kit vs OpenSpec（裁決 6 要求的評估，2026-12-06）

> 法律地位：本節是 **Q6 殘留項（首發定案）的輸入材料**，不是註冊動作——依 §6 選擇
> 準則與 migration §4.3「名氣不換覆蓋」，兩家在此都**尚未註冊**；本節只回答
> 裁決 6 的問題：「which of these has actually obtainable data」。
> 全部結構陳述取自下列真實來源（2026-12-06 線上擷取）；未親見者逐行標
> UNVERIFIED，零杜撰。

**來源清單（全部實際抓取成功）**：

| # | URL | 用於 |
|---|---|---|
| S1 | https://github.com/github/spec-kit （README） | 命令族、流程表 |
| S2 | https://github.github.io/spec-kit/overview/artifacts.html | `.specify/` 結構、`.specify/` 專案判據、`speckit.<stem>` 命名 |
| S3 | https://github.com/github/spec-kit/blob/main/spec-driven.md | `specs/NNN-*/` 產物樹、`memory/constitution.md` |
| O1 | https://github.com/Fission-AI/OpenSpec （README） | `openspec/` 形狀、Requirement/Scenario 行語法 |
| O2 | https://github.com/Fission-AI/OpenSpec/tree/main/openspec | 自食倉庫實際目錄（changes/explorations/initiatives/specs/work/config.yaml） |
| O3 | https://github.com/Fission-AI/OpenSpec/blob/main/openspec/specs/cli-init/spec.md | `openspec init` 規範產物樹（canonical） |
| O4 | https://openspec.dev/docs/setup | `openspec/config.yaml`、skills 落點（`.agents/skills/`、`openspec-*`） |
| O5 | https://openspec.dev/docs/installation | `specs/`＋`changes/archive/` 存續語義、`.openspec-target` |
| O6 | https://github.com/Fission-AI/OpenSpec/tree/main/openspec/changes/add-tool-command-surface-capabilities | 單一 change 資料夾實際檔案清單 |

### 8.1 GitHub Spec Kit（S1–S3）

**盤面資料（已驗證）**：
- `.specify/` 目錄＝初始化判據本體——官方錯誤字串：「not a Spec Kit project: no
  `.specify/` directory found」（S2）；子結構：`.specify/templates/overrides/`、
  `.specify/presets/<id>/preset.yml`、`.specify/extensions.yml`（S2）。
- 產物樹：`specs/<NNN-feature>/` 內 `spec.md`、`plan.md`、`research.md`、
  `data-model.md`、`contracts/`、`quickstart.md`、`tasks.md`（S3 實例
  `specs/003-chat-system/…`）。
- 憲法：`memory/constitution.md`（S3 明文）。
- 命令面：`/speckit-constitution`、`/speckit-specify`、`/speckit-plan`、
  `/speckit-tasks`、`/speckit-implement`、`/speckit-converge`（S1）； artefact
  id 拼法 `speckit.<stem>` 與技能路徑 `.github/skills/speckit-specify/SKILL.md`
  （S2）——**兩種分隔符（`-` 與 `.`）都出現在官方來源**，語法行須釘實際
  觀察到的變體，不得合併推定。
- `specify` CLI（`specify extension search` 等，S1）。

**git 可收集性**：全部為倉內純文字檔＋路徑——在 run 內被寫即入事件流、可收集。
**決定性身分載體**：`.specify/` 路徑存在性（官方自證判據）與 `speckit` 命令
token 均為高決定性；declared_ok 亦真（Path B＋可宣告）。
**行級語法**：templates 內容（checklist 行形等）**UNVERIFIED**——本刀未抓
`templates/` 正文，故行語法僅能由官方 docs 的引用片段支撐。
**觀測下限**：constitution/specs 檔常在 run 外建立——受 §7(c)（migration）
run 內寫入限制，同上盤不算可見。

**profile 塊草圖（僅示意，非註冊）**：

| 段 | 行 |
|---|---|
| meta | id `spec-kit`；display_name「GitHub Spec Kit」；stability development |
| identity | fingerprints：path `(^\|/)\.specify/`（cite S2）＋command token `speckit[-.](constitution\|specify\|plan\|tasks\|implement\|analyze\|converge)`（cite S1/S2，拼法變體如實並列）；declared_ok true |
| grammar | contract_paths：`specs/\d{3}-[\w-]+/(spec\|plan\|research\|data-model\|quickstart\|tasks)\.md`、`…/contracts/`、`memory/constitution\.md`（均 cite S3；R-2 緩解：須與 `.specify/` 同 run 共載或路徑含 `specs/\d{3}-` 編號根）；checks：UNVERIFIED（模板級行語法未親見） |
| workflow | phases 依 S1 命令族如實羅列（README 自註「independent entry points, not mandatory phases」——`phase_order` 不得把它們寫成強制序）；skill_steps 不適用→如實 stage-direct，不杜撰 |
| gating | observation_gate: grammar_scoped（裁決 2） |

### 8.2 OpenSpec（O1–O6）

**盤面資料（已驗證）**：
- `openspec init` 的規範產物樹（O3，OpenSpec 自己的 spec 檔逐字）：
  `openspec/├── config.yaml ├── specs/ └── changes/ └── archive/`。
- 每個 change＝一個資料夾 `openspec/changes/<kebab-id>/`；實際抓取一例
  （O6）內含 `proposal.md`、`tasks.md`、`openspec.yaml`；README（O1）以散文
  宣稱「proposal, specs, design, and tasks」——其中 `design.md` 在該例資料夾
  **未觀察到**，標 UNVERIFIED（且按 §3 分層法律，README 散文本身對 Argus
  只是 claim-only 承載）。
- 能力規格：`openspec/specs/<capability>/spec.md`（O2 目錄清單＋O3 實檔）。
- 行語法決定性極高（O1/O3 雙源親見）：`### Requirement: <name>`、
  `#### Scenario: <name>`、`- **WHEN** …`／`- **THEN** …`、正文字法 `SHALL`。
- 工具面 markers（O4/O5）：專案級 skills `.agents/skills/openspec-*`＋
  `.openspec-target`＋工具資料夾連結（如 `.claude/skills/`）；舊版殘留
  `AGENTS.md`/`CLAUDE.md` marker 區塊與 `openspec/project.md`（O4 遷移節）。
- CLI token：`openspec`（O3/O4/O5 全篇）。

**git 可收集性**：同 Spec Kit——純 Markdown/YAML 進 repo；機器層 skills
（`~/.agents/skills/`）在 repo 外，Argus 兩臂都觀察不到（登記為殘差面，不抹平）。
**決定性身分載體**：`openspec/config.yaml` 路徑（init 必產，O3/O4）與 change
資料夾內 `openspec.yaml`（O6 親見）為強路徑指紋；`openspec` 命令 token 次之
（散文碰撞風險→須落 command 承載，經 `_mask_shell_text` 式語法視圖，§3）。
**觀測下限**：同 §7(c)——先於 run 存在的 `openspec/` 樹對事件流不可見。

**profile 塊草圖（僅示意，非註冊）**：

| 段 | 行 |
|---|---|
| meta | id `openspec`；display_name「OpenSpec」；stability development |
| identity | fingerprints：path `(^\|/)openspec/(config\.yaml\|changes/\|specs/)`（cite O3/O6）；declared_ok true |
| grammar | scripts：command token `\bopenspec\b`（cite O3–O5）；contract_paths：`openspec/config\.yaml`、`openspec/(specs/[\w-]+/)?spec\.md` 形（按 O2/O3 如實：`specs/<capability>/spec.md`）、`openspec/changes/[^/]+/(proposal\.md\|tasks\.md\|openspec\.yaml)`（cite O6）、`openspec/changes/archive/`（cite O5）、`.openspec-target`（cite O5）；lines：`^### Requirement: `、`^#### Scenario: `、`^## (ADDED\|MODIFIED\|REMOVED) Requirements`（後三 delta 詞中僅 `ADDED` 親見於 O1，MODIFIED/REMOVED 變體標 UNVERIFIED）、`^\- \*\*(WHEN\|THEN)\*\*`（cite O1/O3）；claims：README/plan 散文行→claim-only 分層 |
| workflow | phases：`propose（create change）→ apply → archive`（cite O4「creation, apply, and archive」＋O5 archive 目錄）；skill_steps 不適用→stage-direct，不杜撰 |
| conformance | pins：每條 lines 行釘一條 verbatim golden（來源檔＋URL 進 cite） |
| gating | observation_gate: grammar_scoped（裁決 2） |

### 8.3 對比結論（供 Q6 定案，非自裁）

| 維度 | Spec Kit | OpenSpec |
|---|---|---|
| 盤上決定性 marker | 強（`.specify/` 官方判據，S2） | 強（`openspec/config.yaml`＋change 內 `openspec.yaml`，O3/O6） |
| 行級語法密度 | 弱—中（行語法 UNVERIFIED，僅路徑/命令強） | **強**（Requirement/Scenario/WHEN/THEN 行形雙源親見，O1/O3） |
| 命令級語法 | 強（`speckit-*` 族，惟拼法變體待實測） | 中（單一 `openspec` token，散文碰撞風險高→須 command 承載） |
| run 內觀察命中率 | 受 §7(c) 限制（init 產物多於 run 外） | 同左；惟 change 檔（proposal/tasks）在 apply run 中被改寫的機率較高（archive 動作本身即 run 內檔案搬移） |
| git 可收集性 | 全純文字，可 | 全純文字，可 |
| 官方可引用性（cite 品質） | 高（docs 站逐檔） | 高（自食倉＋docs 雙源） |

**評估裁語**（依裁決 6「do not fabricate evidence」＋§4.3 名氣不換覆蓋）：兩家
皆「有真實可取得資料」，均具 Path B 註冊資格；就**行級決定性語法**這一維，
OpenSpec 證據密度明顯較高（同一位元組可被 path＋line 兩軸 pin）；Spec Kit 的
強軸在路徑/命令軸。**首發定案仍屬 owner**（Q6 殘留）：由其在真實工作流中
先觀察到誰的載體，誰先註冊——本節只供料，不排序註冊序。兩家草圖的每個
UNVERIFIED 行在實作刀須先以 owner 工作流實際字節補 cite 才可上線。

## 9. 平面歸屬法（owner 12/07 裁）

「這是測試執行嗎」屬 **Activity 平面的全域詞表**（語言/框架軸），**不是** Methodology 平面——方法論剖面**不得**攜帶 test-runner 辨認表，否則觀測會與技術棧互相綁定（同一 pytest 事實須在所有方法論下同義）。剖面只准透過 `conformance.pins` **引用**全域語法列，不准复制或覆寫其辨認語意。全域表本身持續擴充（越多語言/框架越好），擴充住 `check_grammars` 註冊族（R15 法沿用）。

> **INVENTORY（M8，12/07 擴充）**：`argus/check_grammars.CHECK_SUMMARY_GRAMMARS`
> ＝ **19 列**（R15(2) starter 7 列＋M8 cite-verified 12 列：rspec、phpunit、
> dotnet、maven-surefire、gradle、gtest、ctest、prove、mix、unittest、nose2、
> mocha）。M8 起每列必帶 `cite`（官方文件 URL＋擷取日）——**引證不到輸出格式
> 的 runner 不上線**（誠實缺口勝於捏造語法）；每 runner 三件套 pin（positive
> cite／false-green 零測試負例／costume 近失負例）住
> `tests/test_v010_m8_runners.py`＋R15(3) 參數化 pin；引證品質盤＝
> `docs/evidence/v010-m8/JOURNAL.md`。
