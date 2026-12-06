# Methodology Evidence Profile — 契約規格（formal spec）

> 狀態：**設計基礎（未來版本）**——本檔不佔 v0.0.9 scope、不排定版本；
> 上位法律＝`docs/adr/0006-identity-observation-inference.md`（Proposed）；
> 閘門條文＝`contracts/semantic-pipeline.md` §18（proposed，待 Q2 裁決）。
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
| ADR-0003 裁決 1＋5 | profile 就是「開放字串值域的註冊錨點＋顯示剖面欄」的遲到實現（欠帳清法屬 Q3） |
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
  view_hints: [<string>]          # ADR-0003 裁決 5 顯示剖面欄的合法形態（Q3）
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
  皆如實標註、零仲裁（§18 co-occurrence law，Q5 前哨）。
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
