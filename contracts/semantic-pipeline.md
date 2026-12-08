# Argus Semantic Pipeline — 解釋記錄 / 證據 / revision 鏈（v0.0.2.1 刀1）

> 基準文件：`contracts/argus.openapi.yaml`（`CanonicalEvent`、`EventSource.raw_ref`、
> `InterpretationRecord`/`InterpretationResponse`）、`contracts/storage-policy.md`
> （§1 raw↔canonical 同 UUID 配對、§3 derived 定位）、`contracts/reliability-spec.md`
> （§Idempotency 的重算等價性前提）；決策依據：`docs/adr/0001-interpretation-layer-separation.md`、
> `docs/adr/0002-deterministic-methodology-resolution.md`、`docs/adr/0003-open-methodology-field-and-taxonomy-placement.md`。
> 本檔是解釋管線（Detection / Resolution / 解釋記錄 / revision / dev_activity / declared 通道）
> 條文的**唯一權威**——別檔只引用本檔章節錨（§Record、§Evidence、§Resolution、§Full-Text、
> §Declared、§Revision、§Dev-Activity、§Store），不另立條款。
> spec-only：實作歸 v0.0.3（ROADMAP v3；本刀零程式碼）。

## 1. §Record — 解釋記錄的欄位表

Interpretation Store 的每條記錄 **MUST** 恰好帶下列欄位（ADR-0001 欄位表，v0.0.2.1
定稿其持久形態）：

| 欄 | 語義 |
|---|---|
| `interpretation_id` | 記錄主鍵——UUIDv7（`argus/events.py::new_event_id()` 同款佈局，reliability-spec §ID） |
| `run_id` | 被解釋的 run |
| `methodology` | adapter id 或 `null`（→ 投影為 `unrecognized`） |
| `dev_activity` | `boolean \| null`——本 run 是否觀察到開發活動（§Dev-Activity 的定義） |
| `evidence[]` | `{type, ref, value}`——type ∈ `fingerprint \| declared`（ADR-0002）；ref 指回 canonical event 或宣告來源 |
| `supersedes` | 上一版解釋記錄 id——辨識歷程鏈 |
| `produced_by` | 產生本記錄的 component（normalizer / adapter / user-declaration） |
| `created_at` | UTC wall clock，記錄產生的時刻 |

- 解釋記錄 **MUST NOT** 帶表外欄位（`additionalProperties: false`，openapi
  `InterpretationRecord`）。
- 解釋記錄是**衍生物**：可從 canonical（必要時經 `raw_ref` 取全文，§Full-Text）重算，
  與 Canonical Store 同享 storage-policy §4 的「可回收、可重建」定位（ADR-0001 規則 2）。
- CanonicalEvent 事實流 **MUST** 保持零解釋內涵：事件欄位與枚舉 **MUST NOT** 新增
  方法論專有名詞（ADR-0001 規則 1）。

## 2. §Evidence — 證據只有兩種型別

一個 run 被標定方法論，**MUST** 只有以下兩種決定性證據（ADR-0002 裁決 1），每條
`evidence[]` 條目為 `{type, ref, value}`：

| type | ref | value | 語義 |
|---|---|---|---|
| `fingerprint` | 命中所在的 canonical `event_id` | 命中的 marker 字串 | adapter 自訂的決定性標記；目前指紋表唯一條目 `superpowers`，regex `superpowers:[A-Za-z0-9][A-Za-z0-9._-]*`（與 `argus/adapters/superpowers.py` 同字串） |
| `declared` | `config://declared` | 使用者宣告的方法論名 | integrator 設定層的宣告（§Declared） |

- **MUST NOT** 實作任何 confidence 分數——規則加分制與統計模型皆排除（ADR-0002 裁決 3）：
  解釋記錄只帶證據類型與出處，「有幾分像」不是 Argus 該發明的語義。
- 證據 **MUST** 支持 Workflow Resolution（身分辨識），**MUST NOT** 構成任何 compliance
  判定（ADR-0002 裁決 5）；「載入/宣告 skill」≠「遵循該方法論」。

## 3. §Resolution — 投影值域與無命中語義

- `methodology` 投影欄為**開放字串**（ADR-0003 裁決 1）：值域＝已註冊 adapter id ∪
  `unrecognized`；既有兩個值語義不變（向後相容，僅放寬不收緊）。
- 全部證據 miss → 單一值 **`unrecognized`**（單一名詞，不另設 `custom`——ADR-0002 裁決 2）。
- 宣告了本安裝無 adapter 對應的方法論名：投影仍 **MUST** 為 `unrecognized`，但宣告值
  與出處 **MUST** 完整保留在解釋記錄 `evidence[]`——資料不丟、不誤標。
- `unrecognized` 的 run **MUST** 走一般 Run/Event 視圖（ROADMAP 原則 9）。

## 4. §Full-Text — 判測不得只依賴截斷文字

- fingerprint 匹配 **MUST** 能取得完整文字：經 canonical 事件 `source.raw_ref` 回查
  raw store（storage-policy §1 的一跳直達）。
- fingerprint 掃描 **MUST NOT** 只依賴 canonical 側截斷 excerpt——現行 goal 500 字元
  截斷（`argus/runtimes/hermes.py:470`，integration-contract §4 已登記）為已知誤判源：
  marker 落在第 500 字元之後即錯標 `unrecognized`。實作修正列 v0.0.3（同一欠帳）。
- raw 側 **MUST NOT** 有任何承載於 canonical excerpt 的替代判測捷徑：能回答「為何這般
  判定」的只有 raw 全文與證據條目。

## 5. §Declared — 宣告通道

- 宣告通道為 `$ARGUS_DATA/declared.toml`，語法（TOML，stdlib `tomllib` 可讀）：

  ```toml
  [runtime]
  hermes = "superpowers"        # 鍵 = runtime id，值 = 方法論名

  [dataset]
  "<dataset_id>" = "superpowers" # 鍵 = storage-policy §2 的 dataset_id，值 = 方法論名
  ```

- 段 `[runtime]` / `[dataset]`，值一律為方法論名字串；`[dataset]` 命中 **MUST** 優先於
  `[runtime]`（較精確的宣告覆蓋較广的宣告）。
- 一個 run 對應到 `[dataset]` 鍵的方式：取其 raw／canonical 列所帶的 `dataset_id`
  （canonical 經 `source.raw_ref` 配對，storage-policy §1/§2）。
- 缺檔／缺段 = 無宣告（空集合），**MUST NOT** 因缺檔報錯——宣告是可選增強，不是前提。
- 命中宣告時 **MUST** 產出 evidence `{type: "declared", ref: "config://declared", value: <name>}`
  （§Evidence 表）。

## 6. §Revision — 改判只 append，永不原地改

- 改判 **MUST** ＝ append 新記錄＋`supersedes` 指向上一版記錄 id，**MUST NOT** 原地覆蓋
  （ADR-0001 規則 3）；首版記錄 `supersedes` 為 `null`。
- 一個 `run_id` 的 `latest`（`supersedes` 鏈末端）**MUST** 恰好一條；全部歷史版本
  **MUST** 可查（`GET /api/v1/runs/{run_id}/interpretation` 的 `{current, history}`，
  `history` 依 `created_at` 升序）。
- 重放整條事件流 **MUST** 可復現每一次判定及其依據——先判 `unrecognized`、後取得明確
  證據改判，兩版本都在鏈上（ADR-0001 Context 的要求，v0.0.3 驗收同款）。
- 冪等：以相同輸入重跑判測，若結果與 latest 記錄的 `methodology` 與 `dev_activity`
  皆相同 → **MUST NOT** append（識別性重算不是改判）。

## 7. §Dev-Activity — 非開發 run 的標註

- 每條解釋記錄帶 `dev_activity: boolean | null`，語義：

  | 條件 | 值 | 呈現 |
  |---|---|---|
  | activity_index 有 ≥1 個非 UNKNOWN 活動（`category ≠ UNKNOWN`） | `true` | 如常 |
  | activity_index 有列但全為 UNKNOWN | `false` | UI 標「未觀察到開發活動」 |
  | activity_index 無任何列（資料不足） | `null` | 不標（缺席不造值，鐵律 2） |

- `dev_activity` 在 `RunSummary` / `RunDetail` 為 **optional 新增欄**——已存回應可無此欄，
  消費者 **MUST** 容忍缺席。
- 標註是呈現資訊不是分類判定：非開發 run **MUST** 照常顯示，資料不消失、不誤分類
  （ADR-0002 Consequences，Roy 裁示）。活動詞表與索引條目 shape 見
  `contracts/activity-taxonomy.md`。

## 8. §Store — Interpretation Store 的定位

- v0.0.3 backend 儲存 **MUST** 將 Interpretation Store 與 Canonical Store 分離存放
  （ADR-0001 Decision），條目即 §Record 的欄位表。
- 方法論注入的階段邊界 **MUST** 由解釋記錄承載，**MUST NOT** 寫回事實流——
  `stage_marker` kind 僅供來源/runtime 明確發出的事實性階段邊界使用
  （ADR-0003 裁決 2；openapi `StageMarkerPayload` description 同調）。
- adapter 職責 **MUST** 收窄為「canonical events（必要時經 raw 全文）→ 解釋記錄」的純函數；
  **MUST NOT** 回寫事實流事件或 run 欄位（ADR-0001 規則 4）。
- 契約版本協商：消費端投遞/解讀前 **MUST** 先讀 `GET /api/v1/instance` 的
  `capabilities`，依 `contract_version` 決定行為（ADR-0004 裁決 2）。

## 9. 交叉引用點

| 文件 / 位置 | 引用本檔章節 |
|---|---|
| openapi `InterpretationRecord` description | §Record |
| openapi `RunSummary.methodology` / `RunDetail.methodology`（開放字串） | §Resolution |
| openapi `RunSummary.dev_activity` / `RunDetail.dev_activity` | §Dev-Activity |
| openapi `StageMarkerPayload` description | §Store（stage_marker 事實流退場） |
| openapi `GET /api/v1/runs/{run_id}/interpretation` | §Record、§Revision |
| `contracts/activity-taxonomy.md` | §Dev-Activity（UNKNOWN 判定輸入） |
| `argus/backend/interpretation.py`（v0.0.3 實作） | 本檔全文為驗收基準 |

---

# 增補（amendment）— 2026-12-02，v0.0.6 契約元組扩張

> **amendment 2026-12-02（v0.0.6），OWNER-approved additive**（Roy 12/02 批准
> 契約觸點：additive 為限，向後相容——既有 required 欄零變動、本節新欄全
> optional，Event Protocol 與 Collector 契約零 diff，由 `tests/test_contracts.py`
> hash-pin 釘選）。上方 §1–§9 原文**逐字保留**；以下三節為追加條文，編號
> §10–§12。先碼後約紀律：本節文字照 Task 2 已交付的 wire 形狀追認
> （`argus/backend/query.py` / `argus/steps.py` / openapi），非新設計。

## 10. §Recognition — 觀測完整性欄（正交於 methodology）

- `methodology` 欄值語義**不變**（§Resolution／ADR-0002：識別只出自
  fingerprint／declared 證據）；本節新增一個正交的「觀測完整性」判別
  `recognition`，值域四態，判據一律引用**事實流可查事件**，不按 status
  值猜測子狀態（ADR-0002 不猜測鐵律的延伸）：

| recognition | 條件（全部為 canonical 事件級事實）；求值順序：零 canonical 事件之防守格（`unknown`）**先於**其餘各判——無事件即無 `run_status` 可言，不得落入 insufficient 格——其餘依表列順序先命中先得 |
|---|---|
| `recognized` | 指紋命中或 registered-declared 命中（現況 §Evidence 路徑） |
| `insufficient-evidence` | 零命中 ∧（無任何 `run_status` 事件 ∨ 最新 `run_status` ∈ {running, interrupted, timed_out, unknown}） |
| `unrecognized` | 零命中 ∧ 最新 `run_status` ∈ {done, failed} |
| `unknown` | 該 run 零 canonical 事件（僅 store 級可達的防守格——API 列舉出自 canonical，正常路徑不存在此 run） |

- **UI 措辭非契約**（Roy 修正 2）：本表只釘「條件 → 欄值」；前端展示文案
  （含「未觀察到 run 結束事件，未觀察到方法論證據——暫無法判定」／
  「已觀察到 run 結束；未觀察到已登記方法論之決定性證據」等）屬呈現層，
  **不構成契約條款**，改措辭不需動本檔。`unrecognized` 的措辭不得暗示
  「觀測完整／資料齊全」。
- **Arm 不對稱登記為事實**（builder-check #7）：歷史匯入路徑把
  interrupted/timed_out 折疊為 failed（`argus/runtimes/hermes.py` STATUS_MAP），
  live collector 臂保留 interrupted（`collector/mapper.py`）→ 同一「中斷」的
  run 走歷史匯入讀作 `unrecognized`、走 live 讀作 `insufficient-evidence`。
  這是事實流本身的差異，**不是 bug**：本契約**不**要求兩臂對稱，實作者
  **MUST NOT** 以「修正」normalizer 的方式抹平它（穩定約束）；UI 對 import
  來源加註。
- **承載**：record 欄 `recognition`（storage 增欄，NULL＝pre-v0.0.6 舊列）＋
  RunDetail 欄 `recognition`。舊列 **MUST NOT** 批次回填／re-ingest：query
  讀到 NULL → 按本表從事實流**就地推導呈現**，**MUST NOT** 回寫記錄
  （衍生不落盤，§Derivation 同則）；任何後續 scan_run 追加新記錄時一併
  寫入欄值。
- **有事件但無 run_status 事件 → `insufficient-evidence`**，永不默默歸
  `unrecognized`（不猜測落格，review focus 2）。

## 11. §Derivation — steps / verification_hints 為 query-time 衍生視圖

**定位**：`steps` 與 `verification_hints`（RunDetail optional 欄，openapi
AMENDED 面）是**讀取期衍生**——**不入 storage、不入 revision 比較元組、
重放不變**（builder-check #6：steps 的輸入**不是** record 的 evidence[]；
record 只承判定，live run 的後續階段實例永遠讀 record 必失真）。執行拓撲
歸 `argus/steps.py` 純函數＋`query.py` 單點餵料（canonical events＋同趟
raw 全文 sweep 命中集＋descriptor）。

**規範形狀（normative derivation-output shape，ledger-R5 freeze，openapi
`RunDetail.steps` 逐字鏡像）**：

```json
{"phases":[{"phase":"<string>","status":"done|failed|running|unknown|unobserved",
            "span":{"start":"<ISO|null>","end":"<ISO>"} | null,
            "instances":[{"marker":"<string>","skill":"<string>",
                          "event_id":"<uuid7>","seq":<int>,
                          "ts":"<ISO|null>","worker_id":"<string>",
                          "ordinal":<int>}]}],
 "order_notes":[{"from_phase":"<string>","to_phase":"<string>"}]}
```

`verification_hints` 為 `{"hint": string, "event_id": uuid7, "ts": ISO|null,
"ok": boolean|null}` 陣列；線索按 ts 落入 phase span 者歸屬該 phase，無歸屬
者列「未關聯」（歸屬為呈現層，非欄位契約）。

**推導規則**：

- **declared 型證據不構成 step**：推導只取 `type=="fingerprint"` 命中；
  `ref=="config://declared"` 的宣告只決定方法論歸屬，不产生實例。
- **marker 只定位、不出證據**：phase `status` **只由事件判**（F-T1-R1 折疊，
  順序束縛）：全等 done ∧ run 最新 `run_status` ∈ {done,failed} → `done`；
  任一 failed → `failed`；任一 running → `running`；interrupted／timed_out／
  狀態缺失／含糊 → `unknown`——**interrupted 不是完成**；零實例 →
  `unobserved`。
- **`unobserved` 是顯示態不是狀態態**：觀測缺席（observed-absence），
  **MUST NOT** 渲染為失敗或任何負面判定；措辭「未觀察到」（bootstrap 類 phase 按
  phase 分級預設「來源通常不記錄」）。
- **orphan-canonical 跳過**：canonical 列在 raw 側無配對雙生 → 該事件對兩條
  衍生通道（markers／hints）**如實缺席**，與 interpretation §Full-Text 的
  孤兒跳過紀律同則；字節型 raw payload 對衍生通道不可見（F-T2-R2 登記為
  已知 false-negative 面，與指紋通道同款紀律，不另立法）。
- **重複＝第 N 次觀察**（`ordinal` 1 起算）；**返工＝順序回收**
  （`order_notes`：phase-rank 對 seq 序出現下降；兩實例照列，**不宣稱原因**）。
- **驗證線索只到「觀察到測試/版本控制活動」**：成敗僅引用事件 `ok` 布林
  原值，不解析 exit-code、不宣稱通過；掃描对象是 raw 全文非 excerpt。
- **descriptor 缺席＝欄整個缺席**：run 的 methodology 無對應 workflow
  descriptor 時 `steps`/`verification_hints` 兩欄**不出現**（非 null、非空
  陣列），消費者降級到通用視圖；兩欄**MUST** 同進同出。
- 措辭鐵律沿用 plan Global Constraints：跳過=「未觀察到」、重試=「第 N 次
  觀察」、返工=「順序回收」；本增補章節（§10–§13）不含任何對 run 的服從性
  判定字樣（衍生只陳述觀測，不評行為）。

## 12. §Revision — 比較元組 amendment（追加，原文不動）

§6 原文（v0.0.2.1）照留；**amendment 2026-12-02（v0.0.6），OWNER-approved
additive**：R-B「latest 翻轉才追加」之比較元組由 `(methodology, dev_activity)`
扩為：

```
(methodology, dev_activity, recognition)
```

- `steps`／`verification_hints` **不在**比較元組內——讀取期衍生，revision 鏈
  零污染（§Derivation；builder-check #6 同則延伸）。
- 冪等條款照舊：相同輸入重跑，三元組全同 → **MUST NOT** append。
- 本節為 §Revision 條文之一部分；§6 原文與本追加衝突時，以本追加為準
  （比較元組條目數）。

## 13. 交叉引用點（增補）

| 文件 / 位置 | 引用本增補章節 |
|---|---|
| openapi `RunDetail.recognition` / `InterpretationRecord.recognition` | §10（§Recognition） |
| openapi `RunDetail.steps` / `RunDetail.verification_hints` | §11（§Derivation） |
| `argus/steps.py`（derive_steps / derive_verification / classify_recognition） | §10、§11 為驗收基準 |
| `argus/backend/query.py`（`_steps_projection` / `run_detail`） | §11（query-time 定位） |
| `argus/backend/interpretation.py`（R-B 三元組） | §12（amendment 後之 §Revision） |

## 14. §Wording — UI 文案語言增補（追加，原文不動）

**amendment 2026-12-04（v0.0.8 T3，Roy 12/04 裁決 2A）**：全站 UI 產品文案
（前端 copy tables＋後端讀取期衍生之上屏字串）之語言為**英文**；§3/§11 之
state→wording 映射法與措辭鐵律（跳過=未觀察到、重試=第 N 次觀察、返工=
順序回收、缺席≠0、宣稱≠驗證證據）**語種無關、零修訂**——本節只換渲染字串
之語種，映射表本身不動。

- demo／synthetic 語料之中文（run 標題、對話原文）屬**資料內容**非 UI 文案
  （裁決 3A），不在本節約束之掃描面。
- `SKILL_STEPS` descriptor 標題自本版起為 SKILL.md 之**逐字英文**（裁決 2A），
  與 openapi `StepLayer.title` 之「SKILL.md wording verbatim」宣稱一致，修復
  舊中文轉述與契約宣稱相牴觸之既存矛盾。
- §1–§9 原文逐字不動（additive-only）；本節為語言增補條款，與 §1–§9 衝突時
  以「法律不變、語種為英文」為準。

---

## 15. §Evidence-Grounding — three-tier evidence law for landed methodology artifacts (v0.0.8.1 T1 amendment, OWNER-approved 12/05; §1–§14 verbatim untouched, this section is pure addition)

**The law (owner 12/05, canonical): what an agent says is not evidence —
what a superpowers skill LANDS in a contract file is.** The query-time
derivation `argus.steps.derive_sdd_evidence` (fed the SAME single raw-twin
sweep as every other read face — zero new raw reads) grades each
observation into exactly one of three strengths, reusing the existing
confirmed/inferred vocabulary family and inventing no new concept族
(§Derivation discipline):

- **mechanical** — a registered SDD script (`argus.evidence_grammar.
  SDD_SCRIPTS`: task-done / task-brief / task-start / review-package /
  sdd-workspace) invoked in a command-bearing tool_call, PAIRED with a
  GREEN result (structured `exit_code == 0`, else the live-arm status
  "ok"). A `task-done` writes its ledger line only when the tests are
  green — the strongest signal. Owner ruling 1A: the script call + green
  result pairing IS the carrier; the ledger append happens INSIDE the
  script and never surfaces as a separate write event — the derivation
  invents no observation plane the sources cannot show.
- **file-landed** — TWO observation channels, per the controller ruling
  (v0081-T1, ledger 12/05): (1) a WRITE-SEMANTIC tool event
  (`WRITE_CHANNELS` rows — the same tool set as §Declared artifacts, plus
  the content keys) whose declared path matches the contract-path grammar
  and whose payload CONTENT carries a ledger-line hit; (2) an APPEND
  COMMAND (`cat`/`tee`/`printf`/`echo` redirecting `>>` to, or `tee -a`,
  a contract path) whose VERBATIM command bytes carry a ledger-line hit —
  SDD convention appends ledgers by terminal heredoc (this repo's own
  V-cycle ledger is the existence proof of the channel). This is NOT the
  v0.0.7 anti-guessing plane: the ARTIFACT multiset (this section's
  sibling law) stays zero-diff; evidence reads OBSERVED event bytes and
  invents nothing. Counterexamples are law, not advice: a redirect to a
  NON-contract path declares NOTHING; prose quoting a ledger line in
  chat is claim-only, NEVER file-landed.
- **claim-only** — the same line grammar present ONLY in assistant prose.
  `self_reported` rides status `not_observed` and NEVER promotes
  (ADR-0002, §5 ladder untouched). No chat NLP: the judgment is purely
  the negative 「宣稱有、承載無」against the two carrier channels.

**Conflict law (owner ruling 4A): a claim and the ledger that disagree
are rendered DUAL** — both ship inside `sdd_evidence[].lines[]`, each
graded with its own strength; the file tier decides nothing silently and
the claim is never erased (4A doctrine: no cause attribution). **Per-run
attribution (ruling 2A): evidence counts in the run whose events carried
the write/execution**; lines another run appended to the same file never
appear in this run's records — they count for the run that actually
carried the write (計入實際寫入它的 run; no pointer affordance ships).

**The wire (RunDetail, additive):** OPTIONAL READ key `sdd_evidence` —
array of per-task records `{task_n, status ∈ {mechanical, file-landed,
not_observed}, lines[], script_runs[]}`, appearing ONLY for a run whose
methodology resolves to an evidence-grammar registered methodology AND
whose stream carries at least one observation — absent == no methodology
carrier observed, NEVER an empty array or null (iron law 2, §Derivation).
`text` entries are VERBATIM lines with a sha256 `text_digest` and the
observing `event_id`/`raw_ref` — the acceptance answer to 「Task N 號稱
完成——支撐它的是哪個檔案哪一行、由哪個事件觀察到」 is one field walk.

**Grammar placement law (R15, extended):** every path, line, script and
claim pattern lives in `argus/evidence_grammar.py` (pure data + pure
matchers, stdlib-only, zero I/O, zero backend imports — the
artifacts_grammar discipline). The derivation code carries ZERO
methodology vocabulary (pinned by source scan); an UNLISTED path is not
recognized (未列路徑＝不認); the extension seam for a future methodology
is one `EVIDENCE_METHODOLOGIES` row + its grammar rows + its pins.

**Red line (this version's architecture selling point):** pure READ
plane — `argus/events.py`, `collector/`, storage DDL, ingest, normalizer
carry ZERO diff; no new event kind is observed, the evidence rides the
events the fact stream ALREADY ships. The record plane never stores this
view (v0.0.6 lesson 「讀 record 必失真」): replay-stable derivation over
the fact stream, builder-check #6 family.


## 16. §Task-Hierarchy — read-time task identity and containment law (v0.0.9 H1 amendment, OWNER-approved 12/06; §1–§15 verbatim untouched, this section is pure addition)

**The projection.** RunDetail gains the OPTIONAL READ key `tasks`: a
query-time projection over the run's OWN canonical event stream
(`argus/tasks.py:derive_tasks`, pure stdlib, zero I/O — the steps/
verifications/sdd_evidence builder-check #6 family). NEVER stored in the
Interpretation Store, NEVER part of a revision tuple, replay-deterministic
(shuffled input order yields byte-identical output — pinned). Zero new
SQL, zero raw sweeps: every field rides the canonical events the fact
stream already ships.

**Identity (separate from display, §2.2).** A task exists ONLY where the
source stated it: `worker:<session_id>` from an explicit `worker_spawned`
event, or `marker:<event_id>` from an explicit `stage_marker` whose
`payload.stage_kind == plan_task`. `title` (goal_excerpt / stage_name) is
a DISPLAY field — it never takes part in identity or in any edge
decision. The run's root worker is NOT a task: no root task is ever
invented (a child whose recorded parent is the root session rides
`parent_target_kind == run_root`).

**Containment edges — the FK-only law (§2.1).** An edge is created ONLY
where the source explicitly recorded the relationship, i.e. the
session-FK carrier `trace.parent_worker_id` written by the normalizer's
parent-session walk (`normalizers/hermes.py:_owner_ctx`). This is the
ONE deterministic containment source in the current instrumentation.
NEVER an edge from: similar task names, temporal proximity, worker spawn
order, shared run ids, prose ("I will split this into three tasks"),
file/branch names (mutation-knife pinned in tests/test_v009_h1_tasks.py
— adjacency + identical-name corpora provably ship zero edges).
Task-level (non-worker-level) parent references are NOT observed in
Hermes payloads — honest gap, surfaced as such, no fabrication in the
collector or backend.

**Dependencies — not observed (separate concepts, §2.2).** Containment
and dependency are DIFFERENT relations. The event model carries NO
carrier for an explicit dependency (no kind, no payload field, no
structured artifact records one), so the projection emits NO dependency
field at all: absence of dependency data == dependency not observed,
rendered "Not observed", NEVER a guess. Smallest additive
instrumentation requirement (v-next candidate, deliberately NOT
implemented in this version per design §0 — an unfilled fake field would
violate the no-invention law): a `depends_on[]` reference on a
task-bearing `tool_call` payload, plus its normalizer carrier.

**Status.** The task's status is the LAST `worker_status` on the task's
OWN stream, surfaced in the closed EventStatus vocabulary verbatim
(done/failed/running/interrupted/timed_out/unknown). `unknown` ==
unanswered (the stream never said — never defaulted to done, absence is
not zero and not success); `interrupted` stays `interrupted` and is
never folded into completed. A `run_status` is a RUN fact, never a task
status, and is never used to fill one.

**Malformed handling — surface, never repair (§2.2).**
duplicate_task_identifier (several spawn facts, one identity),
cyclic_containment (FK walk re-enters), conflicting_parent_reference
(one stream, distinct parent values) ship in `anomalies` with their
task ids and evidence pointers while ALL underlying facts stay listed
unchanged; a missing FK target rides its edge as
`parent_target_kind == unresolved` (shown with provenance, never
hidden). The derivation never crashes and never repairs a cycle into a
false hierarchy.

**Empty-state distinction (§2.2).** No task fact at all == the key is
ABSENT ("No task data observed for this run." — never null, never an
empty outer object, iron law 2). Tasks observed with no hierarchy fact
== key PRESENT with `containment_edges: []`. These two states are
different sentences and different UI states; the inner empty array is
the honest zero-record statement, not a degradation.

**Red line (this blade's architecture invariant).** Pure READ plane:
`argus/events.py`, `collector/`, storage DDL, ingest, normalizer carry
ZERO diff; no new event kind; the wire change is ADDITIVE-optional on
RunDetail with the required list byte-frozen (R7/ADR-0004 feature-probe
discipline).

## 17. §Rework — three-signal attempt-sequence derivation law (v0.0.9 K1 amendment, OWNER-approved 12/06; §1–§16 verbatim untouched, this section is pure addition)

**The projection.** RunDetail gains the OPTIONAL READ key `rework`: a
query-time attempt-sequence projection over the run's OWN canonical
event stream (`argus/rework.py:derive_rework`, pure stdlib, zero I/O —
the steps/verifications/sdd_evidence/tasks builder-check #6 family).
NEVER stored, NEVER part of a revision tuple, replay-deterministic
(shuffled input order and PYTHONHASHSEED flips yield byte-identical
output — pinned). Zero new SQL, zero second raw sweep: lane 3 rides the
SAME caller sweep through `derive_verifications(..., attempt_trace=True)`.
Appears ONLY when at least one instance was observed — ABSENT == "No
rework observed." (never null, never an empty outer object, iron law 2).

**The count law (§3.1). A rework INSTANCE is counted ONLY on one of
three deterministic signal lanes** — each an observable, recorded
recurrence with per-attempt provenance; NOTHING else:

1. `ledger_fix_round` — the §15 evidence grammar's LANDED `fix-round`
   ledger lines (`Task N: fix round R/5`: the skill contract explicitly
   recording a repeat round). Reuse, not re-parse: lines arrive through
   `derive_sdd_evidence` (classified, deduped, task-attributed); the
   round NUMBER is read via `evidence_grammar.FIX_ROUND_RE` (grammar
   plane, R15 placement law extended). Only LANDED lines count — a
   fix-round sentence in agent prose is claim-only and NEVER forms an
   instance (§15 tier law + instruction §3.1: 「I will retry」is a claim,
   not proof; mutation-pinned wire-side too).
2. `phase_regression` — the §Derivation rail law's `order_notes` (a
   phase-rank decrease in seq order; 「兩實例照列」). One instance per
   note: `by_signal.phase_regression` per run SUMS to the dashboard
   `rework_count`/`rework_hotspots` — the SAME notes counted, the COUNT
   law byte-compatible, this face the per-run INSPECTION layer, never a
   second competing metric (§3.3).
3. `verification_retry` — a FAILED check observation followed by a NEW
   execution of the SAME identifiable target. The R9 chain's linkage law
   RE-AIMED at attempt sequences: command equality on one worker stream
   == linkage `confirmed`; the chain's similarity arm (same-worker
   target-token overlap) and cross arm (cross-stream command equality)
   == linkage `inferred`. Nearest-predecessor selection mirrors the
   chain's max-seq law. The verdicts, pairing, and token grammar are
   the chain's OWN machinery (attempt_trace surfaces the occurrence
   rows — zero re-derivation, zero second implementation).

**FORBIDDEN inferences (mutation-pinned, §3.1):** same TOOL NAME twice
is not rework; temporal proximity links nothing; the same file touched
without a recorded relationship counts nothing; an agent SAYING it
retried counts nothing; a later success UNLINKABLE to a failure is not
a rework instance; passed→passed repetition has no failed→re-run signal
and stays uncounted.

**Linkage grading is first-class data (§3.2/§3.4).** Weakly linked
sequences ride `linkage: inferred` — VISIBLE, never folded into a
confirmed count, never hidden. `resolution` states ONLY what a later
fact said (lane 1: landed task-complete for the SAME Task N after the
last round; lane 2: the to-phase's EXISTING status fold via
REWORK_PHASE_LAW; lane 3: the sequence's LAST ANSWERED outcome). Key
ABSENT == never answered; the unanswered fourth state rides
`summary.unanswered_instance_ids` — missing, invalid, unanswered, and
zero stay four distinct states.

**Per-attempt surface (§3.2).** seq + carrier event + clock and worker
WHERE CARRIED + lane-specific `detail` verbatim from the fact it rides;
`gap_ms` between consecutive clocks only when BOTH parse and the delta
is non-negative (the v0.0.8 V1 duration-validity law mirrored — absent
== timing not observed, never zero-filled, never negative). `evidence`
is the provenance hop union (event_id + seq + raw_ref where the carrier
exposes one) — the Raw Events inspector jump anchors (§3.3).

**No rate, no cause (§3.2 + ruling 4A wording law).** The event model
offers no defensible denominator — this face ships COUNTS only; a
rework count is an observed recurrence, never proof of why. No cause,
reason, blame, or rate field can exist on `rework`
(additionalProperties false; a shape-scan test forbids the vocabulary).

**Red line (this blade's architecture invariant).** Pure READ plane:
`argus/events.py`, `collector/`, storage DDL, ingest, sse, normalizers
carry ZERO diff; no new event kind; openapi ADDITIVE-optional (required
lists byte-frozen; ReworkInstance/ReworkAttempt/ReworkSummary join the
frozen-aggregate exclusion roster as additive defs). `argus/steps.py`
carries a DECLARED additive-only touch — one keyword-only parameter
(`attempt_trace`, default OFF: every pre-existing call site
byte-identical, the §10 `conflicts` precedent; the removed signature
line is allowed EXACTLY by the red-line test).

## 18. §Observation-Gating — grammar_scoped surfacing decoupled from identity (PROPOSED amendment, 2026-12-06, docs-only design basis — NOT yet OWNER-approved; decision pending open question Q2 in docs/adr/0006; §1–§17 verbatim untouched, this section is pure addition)

**The gate law.** A read-time derived observation face may declare exactly
one `observation_gate` value:

- `identity_scoped` — today's §15 law, byte-frozen: the face renders only
  where the run's `methodology` resolves (fingerprint ∪ declared, §Evidence)
  to a registered evidence-grammar methodology AND the stream carries at
  least one observation. Every existing face (steps, verification_hints,
  sdd_evidence) stays here. This amendment changes NOTHING for them.
- `grammar_scoped` — NEW: the face renders iff (1) its methodology evidence
  profile is REGISTERED in this install, AND (2) the run's own canonical
  event stream carries at least ONE verbatim hit of a registered grammar row
  of that profile (path/line/script/claim/check grammar — the §15 grammar
  placement law unchanged). Identity resolution is NOT an input: a run whose
  `methodology == unrecognized` renders the face honestly — 「身分未辨識，
  但這些落盤被觀察到了」 is a true sentence, not a contradiction.

**The red line (ADR-0006 decision 1).** A grammar hit NEVER writes the
`methodology` field, NEVER enters the §12 revision comparison tuple, NEVER
becomes a third `evidence[].type`, and NEVER forms an identity claim. UI
wording of a grammar_scoped face takes OBSERVATION as its only subject
(「observed / not observed 〈construct〉」); a methodology-attribution
sentence MUST NOT appear in it. Surfacing without this decoupling is the
forbidden inference 「有 spec 檔 ≠ 在用 SDD」 restated.

**Dedup law — profiles are VIEWS over facts.** A grammar_scoped hit creates
NO canonical fact duplication: the same event bytes are the SAME fact no
matter how many profiles' grammars match them. Observation faces consume
the ONE existing raw-twin sweep (zero new raw reads, zero new event kinds,
zero storage DDL diff — the builder-check #6 red line family); a byte range
matched by two profiles is STORED once, DERIVED-INTO-TWO-VIEWS, each with
its own provenance (event_id + raw_ref). Re-ingest to "materialize" a
profile is forbidden.

**Co-occurrence / conflict law.** When ≥2 grammar-only profiles hit the
same bytes (e.g. two SDD-family profiles sharing a `Task N: complete`
line grammar): BOTH faces render IN PARALLEL, each labeled with its own
profile provenance and citations. There is NO auto-arbitration and NO
aggregate state in the observation plane — arbitration (cf. `ambiguous`,
§10) is the IDENTITY plane's duty and its absence up here is deliberate
(pending Q5; this section states the parallel-render rule the owner
brief prescribes, not a ranking law).

**Normative illustration (non-binding example, TDD).** The behavioral
signature of TDD — the SAME test command observed RED, then a source-edit
observation, then GREEN (a composition of §11 verification facts, exit
codes already carried) — MAY surface as methodology-neutral observed
activity SEQUENCE rows, e.g. `check_sequences`: 「observation 1: command X
failed (event …); observation 2: command X passed (event …)」. This is a
statement of sequence, NEVER a TDD-conformance claim, NEVER a
`methodology` assignment (ADR-0002 ruling 3, ADR-0005: inferring TDD from
test frequency or commit interleaving is the inference plane and stays
permanently shut). The only honest identity route for TDD remains
`declared` (Path A).

**Presence law (unchanged, iron law 2).** grammar_scoped faces follow §15
verbatim: absent == no carrier observed, NEVER an empty array or null;
every field rides the events the fact stream already ships; replay of the
same stream yields byte-identical output.



## 19. §Profile-Registration — the Methodology Evidence Profile as the sixth registry slice (v0.0.10 M1 amendment, OWNER-ruled 2026-12-07: "strategy+specification+registry", pure-Python carrier; §1–§18 verbatim untouched, this section is pure addition)

**The registration law.** A Methodology Evidence Profile (formal spec:
`docs/architecture/methodology-evidence-profile.md`; design basis: ADR-0006
owner rulings 2026-12-06/07) is registered data, not code paths: six
optionally-absent blocks (`meta`, `identity`, `grammar`, `workflow`,
`conformance`, `gating`), each independently versioned, carried as pure
stdlib-only Python (`argus/profiles/`). Registration rides the EXISTING
`runtimes_registry` seam as its sixth slice (`RuntimeSpec.profiles`,
profile-id -> Profile), keyed by the profile's own `meta.id`, with the
same merge/conflict/withdraw mechanics and the same object-identity
shadowing refusal as the fingerprint and workflow slices. The live table
is `argus.profiles.PROFILES` — the direct door and the runtime-slice door
land in that ONE table; a second profile store is forbidden (§4.2
single-adaptation-point law). An unregistered profile id degrades exactly
as §18 prescribes: its grammar_scoped face renders nowhere; lookup returns
None, never raises, never guesses.

**Validation law — 註冊即 lint, 零 runtime schema validator.** All
structural validation runs at register time and raises ValueError before
anything is stored: id kebab and globally unique; stability in the
three-value roster; every present block carries an integer `version >= 1`;
every regex slot compiles; every cite-bearing grammar row carries a
non-empty cite; observation_gate in §18's two values; row slot names in
the closed per-family roster (an unknown slot name is a typo that silently
never matches — it must fail at registration, not at observation). After
a successful registration the read faces TRUST the table: no query-time
schema validation exists or may be added while the pure-Python carrier
ruling holds.

**Dedup law (restated, unchanged).** Same bytes are the same fact: profile
registration NEVER duplicates, re-stamps, or re-derives canonical events.
Profiles remain VIEWS over the one event stream (§18 dedup law verbatim);
this amendment adds no event kinds, no storage DDL, no collector or ingest
diff, and — this knife — no wire change at all: `contracts/argus.openapi.yaml`
is untouched and un-pinned here, because no new READ key ships until a
profile is actually ported (the `<id>_evidence` key family is a later
knife, with its own RE-PIN per protocol).

**Import-direction law.** `argus/profiles/` is a pure-data leaf: it imports
stdlib only and MUST NOT import `argus.backend.*`, `argus.runtimes.*`, or
`argus.adapters.*` — enforced AST-wise by `tests/test_import_direction.py`
(the existing lint family, extended, not replaced). The registry's crossing
into the package is the single legal edge in that direction.

## 20. §Profile-Read-Law — the superpowers port: read faces through the profile table (v0.0.10 M2 amendment, pure addition; §1–§19 verbatim untouched)

**The port fact.** The superpowers methodology is now carried as one
complete Methodology Evidence Profile (`argus/profiles/superpowers.py`,
six blocks, every row EXTRACTED from the scattered sources of §1's
inventory of `docs/architecture/methodology-migration.md` — derivation
expressions over `argus/evidence_grammar.py` / `argus/check_grammars.py`
tables, verbatim moves for the descriptor tables; zero restated values).
`argus/adapters/superpowers.py` RETIRES to a compatibility shim: its
descriptive DATA is re-exported from the profile (import identity across
the registry crossing — the M-1/M-3 pin law — is exactly what a plain
re-export preserves); the module keeps ONLY the deterministic run->run
rewriter FUNCTIONS, which are identity-plane code, not profile data.

**The single adaptation point (M-6).** Methodology-keyed evidence rows
enter the derivation at exactly ONE place: `argus/steps.py::_evidence_view`
(resolving a methodology id to its profile's grammar rows, or None).
`derive_sdd_evidence` and the `steps.py:1327` matcher family take an
explicit `methodology` parameter; the DEFAULT (`None`) preserves the
pre-port module-table byte behavior exactly — every existing call site
keeps its contract. The wire path (`query.run_detail`) passes the run's
resolved methodology. A methodology with NO registered profile, or with
a profile whose `grammar` block is absent, gets NO evidence face at all
— there is NO silent global fallback to the legacy rows (the M1 review
risk item, closed; §15's safe-direction law stands unchanged for
profile-less methodologies).

**The gate successor.** `EVIDENCE_METHODOLOGIES` (the §15 identity-
membership seam) becomes COMPATIBILITY data only: the wire seam is now
`steps.evidence_plane_open(methodology)` — true exactly when a
registered profile with a grammar block claims that id. For superpowers
this is behavior-preserving (`gating.observation_gate = identity_scoped`,
§18: "changes NOTHING" for identity-carried methodologies — proven by
the byte-golden of this knife, `docs/evidence/v010-m2/`). The
`grammar_scoped` branch of §7(a) (migration doc) is NOT wired here — it
belongs to the P-091 knife with its own wire additions and RE-PIN.

**Built-in carrier wiring.** normalizers/ stays byte-zero (spec §7.4 red
line): the built-in profile rides the hermes carrier's 6th slice with
the wiring executed at the runtimes_registry module tail — the same
door register() replays for a runtime-declared slice (lint, id match,
ownership recorded on the spec slice, freeze, store into
`argus.profiles.PROFILES`), so unregistering the carrier withdraws the
profile exactly like the fingerprint and workflow slices.

**Withdraw law (M1 review minors 1–2, closed).** All three registry
slice withdrawals (`_withdraw_fingerprints`, `_withdraw_workflows`,
`_withdraw_profiles`) pop a key ONLY while the live table still maps it
to the SAME OBJECT the withdrawing spec carries; an entry a different
door replaced stays registered to its current owner and the withdraw
warns (honest degradation — never a silent spec-slice↔table drift).

**Freeze law (M1 review minor 3, closed).** Trust-after-register
presumes immutability: BOTH doors run `argus.profiles.freeze()` right
after the lint passes — every block slot becomes a read-only VIEW of
the same data (`MappingProxyType` over the ORIGINAL dicts: rows seen
through a registered Profile are literally the rows extracted, single
source preserved); lists in tuple slots convert to tuples. Row mutation
through a registered Profile raises. The module-level grammar tables
the rows derive from remain governed by their own verbatim pin tests.

**Deferral, scoped (M1 review minor 1).** The conformance block's
test_id EXISTENCE check (profile spec §4 rule 2's last clause) runs at
PYTEST COLLECTION time in the conformance suite
(`tests/test_v010_m2_port.py::test_conformance_test_ids_exist`), not
inside `register()` — register-time I/O would break the pure-carrier
ruling. The coverage-matrix law itself is NOT deferred: every grammar
row names its pin test in `conformance.pins`, and the matrix's
completeness (one pin per row, one counterexample per detection rule)
is asserted by that suite on every run.

**Extraction edges (the §19 import law, read exactly).** §19's
"imports stdlib only" sentence is about the package's DEFENSIVE edge —
profiles MUST NOT import `argus.backend`/`argus.runtimes`/`argus.adapters`
(the lint roster, unchanged, plus the docstring's stricter prose).
Ported profiles MAY import the pure grammar leaves (`evidence_grammar`,
`check_grammars`) because extraction over those tables IS the single
source — the owner ruling 12/07「抽取而非複製」; and the shim re-export
(`adapters -> profiles`) plus the registry's bridges are the only other
edges INTO `argus/profiles/`. Shipped-code reads of
`argus.profiles.PROFILES` live at exactly three sites: this table's
registration doors (runtimes_registry), the adaptation point
(steps._evidence_view), and the profiles package's own accessors — a
test enforces the roster.

**Runtime-neutrality law (owner 2026-12-07, mid-M2): a Profile must not
depend on a runtime.** Every matcher-bearing profile field keys on
RUNTIME-NEUTRAL canonical surfaces only — marker TEXT, file paths,
ledger-line shapes, COMMAND text, prose forms, abstract evidence-class
roles. A per-runtime tool name (`write_file`, `skill_view`,
`execute_code`, the sqlite row shapes) may never gate a profile
observation: the runtime coupling lives EXCLUSIVELY in (a) the runtime
slice (the registry carrier contract — which runtime's reader feeds the
stream) and (b) the read-path vocabulary mapping the §15/§16 derivation
already owns (`WRITE_CHANNELS` tool rows, `_call_command`'s arg keys —
v0.0.6 law). Cite/provenance strings are legal history, not matchers.
One profile must serve EVERY runtime that produces the canonical
shapes. Enforcement artifact: the dual-arm portability golden —
`tests/test_v010_m2_port.py::test_portability_dual_arm_identical_
profile_observations` (same corpus through the live /ingest arm and the
importer/state.db arm → IDENTICAL profile-observation multisets, the
fullflow dual-arm precedent extended to the evidence plane) plus
`test_portability_identity_marker_is_runtime_arm_agnostic` (identity
hit under a foreign-shaped runtime event) and the static matcher-field
audit `test_portability_audit_zero_runtime_tokens_in_matcher_fields`.
Portability is a CONFORMANCE-VERIFIED property of the profile data,
never a carrier-specific code path.

## 21. §Kanban-Vocabulary — Hermes Kanban methodology finalization + the S1-K1 identity-feed gap note (v0.0.11 K1 amendment, OWNER-ruling basis 2026-12-07 §8 Q1/Q2/Q6; §1–§20 verbatim untouched, this section is pure addition)

### 21.1 Final status vocabulary (Q6 — "K1 real-schema audit finalizes,
§21 carries the finalization line")

The Hermes kanban task lifecycle has EXACTLY NINE states, verbatim, in
board order, `archived` last as the reserved restore state:

    triage, todo, scheduled, ready, running, blocked, review, done, archived

FINAL BASIS (schema audit 2026-12-07, superseding the design brief's
8-state guess and ROADMAP's 6-state guess — recorded as superseded, not
edited away):

* tool contract: `tools/kanban_tools_schemas.py:79` — the
  `kanban_list.status` filter enum is `[*DEFAULT_WORKFLOW.keys(),
  ARCHIVED]`;
* workflow module: `hermes_cli/kanban_workflow.py:114-139` —
  DEFAULT_WORKFLOW columns (triage/todo/scheduled/ready/running/blocked/
  review/done, :115-124) + `:28 ARCHIVED = "archived"`; `:98-99` —
  ARCHIVED is RESERVED and can never be a column (hence 8 columns,
  9 states: `phase_order` = the columns; `archived` rides `phases`
  only);
* host board DB probe: `~/.hermes/kanban.db` exists with 0 task rows
  today (recorded honestly — the vocabulary therefore finalizes from
  the CONTRACT + workflow module, corroborated by the live scratch-board
  pipeline probe of 2026-12-07 which produced real
  `created/commented/blocked/unblocked/completed` task_events and a
  terminal `done`);
* VERIFIED@hermes-src git.14c58b59 (source tree readable in-sandbox;
  the design knife's UNVERIFIED flag on §0's DB row is CLEARED here).

### 21.2 Name placement (Q1) and identity law (Q2)

`kanban_*` tool NAMES are RUNTIME vocabulary: their lawful home is the
hermes activity map `argus/backend/normalizers/maps/hermes.toml`
(`mapping_version` `hermes-v1`→`hermes-v2`, the 15 rostered tools;
UNKNOWN iron rule intact for every other name). The profile grammar
keys ONLY neutral surfaces — args content, artifact paths, command text
(§20 portability law); NO grammar row name-matches (pinned by
`tests/test_v011_k1_profile.py::test_grammar_lines_key_content_not_names`).
Identity is MUTATING-ONLY (Q2): read-only `kanban_list`/`kanban_show`/
`kanban_attachments` never fingerprint — "checked the board ≠ uses the
kanban methodology" (§18 wording law's mirror).

### 21.3 S1-K1 annex — the identity-feed gap (RECORDED, not bypassed)

K1 ATTEMPTED the lawful registry-side derivation (profile
identity.fingerprints → compiled → `_FINGERPRINTS` aggregate at the
built-in seam; `interpretation.py` zero-touch — mechanically it works:
`sorted(FINGERPRINTS)` gains `hermes-kanban` with zero attribution
drift on the golden fixture corpus and the replay home, both grep-clean
of `kanban_*` name strings). It is NOT shipped because the OWNER-FROZEN
fake-runtime symmetry suite pins the built-ins roster verbatim
(`test_extensibility_fake_runtime.py:181/:377`
`set(FINGERPRINTS) == {"superpowers"}`) and the acceptance law demands
those suites keep their original results UNTOUCHED — a registration-
only knife may not edit them. Measured, not theorised: the trial patch
turned exactly that assertion RED (2 failed — the roster pins at
`:181` AND `:377` both flip), then reverted.

RESOLUTION OPTIONS for K2 (the lawful bridge knife), in preference order:
  (a) amend the symmetry-suite roster pins to derive from the registry
      built-ins (`set(FINGERPRINTS) == set(built-in ids)`) — R1's "the
      4th slice pays for the fold" tax, folded once, methodology-free;
  (b) a profile-fingerprint bridge that registers through the SAME
      RuntimeSpec.fingerprints door with an identity pin per profile;
  (c) fold `_ADAPTER_MARKERS`/`_WORKFLOWS`/`_PROFILES` accessor
      triplets while adding the slice (DEBT pool-2 continuation).
Until then `hermes-kanban` is REGISTERED-NOT-SURFACED: the identity
plane answers `not_observed` (ADR-0002 honest state) and the wire
carries no `hermes-kanban_evidence` key (absence ≠ empty, §15; C6/C7 =
K2). `freshness` of any future board face is `event-derived` (Q3 — T-b
declined).
## 22. §Skill-Execution Law — windowed adjudication, completion coverage, deviation rows and the declared channel (v0.0.11 A0 schema knife, 2026-12-08 — CONTRACT-TEXT DRAFT, pending OWNER review; every clause is a restatement of ruled REV4/REV5 text with section cites, ZERO new semantics; §1–§21 verbatim untouched, this section is pure addition)

**Status law.** Dev knives implement against the REV5 text
(`plans/2026-12-08-argus-pivot-migration-rev5.md`, the current BASE) plus
this section; field-level shape is governed by
`plans/2026-12-08-argus-schema-spec.md` (the A0 schema home) and
conflicts resolve to that file post-owner-review. Undecided matters are
named UNDECIDED below and NEVER completed by inference here (owner
12/08: "A0 may only freeze adjudicated semantics"; LIMIT-1..4 of the
implementation plan are non-negotiable floors).

**22.1 Judgment coordinate — the window.** Every deviation proposition
is evaluated per `(assertion_row, W_k)`; the window is the ONE judgment
coordinate and the run is only its container (REV4 §2.2 Model B, kept
whole by REV5 §0.1 and the §2.3 closing note "Model B 主體零變動").
`W_k = [rank(L_k), rank(L_{k+1}))` ≡ the field shape
`{load_ordinal: k, seq_lo, seq_hi}` — one object, two business cards,
implementation names follow the field shape (REV5 §5-5); `seq_hi == null`
means the run-tail open window (REV5 §5-4). `attempted(W)` := at least
ONE grammar-row hit inside W — the mechanical "effective window" test
(REV4 §2.5 law 2; REV5 §5-8). Event-to-window attribution
`window(e) := the unique W containing seq(e)` is a membership test over
this shape, zero new fields (REV5 §2.1 form-2 parenthetical, §5-4).
**Core principle, owner wording verbatim: 「window 結束不等於 window
完成；沒有證據就不判 Missing」** — window end is not window completion;
absence of evidence never rules Missing (REV5 §2.2).

**22.2 Two proof powers, split — and the coverage gap.**
`OBSERVATION_ATTRIBUTION(S, e)` (event e is S's own observation carrier
via S's registered grammar row ⇒ S rides `claimed`, exits the absence
domain) and `COMPLETION_COVERAGE(S, W)` (a scope-explicit completion
assertion covers assertion row S in window W **only through a
contract-defined coverage mapping**) are DIFFERENT proof powers and
never share one attribution result (REV5 §1.1). FACT of record: no
existing contract defines a ledger-scope→skill-step mapping — §15
carries only line→task_n buckets (`steps.py:1412-1425 _task_of`, "Never
a positional guess") and per-run attribution (ruling 2A,
`:325-329`), and no step carrier class is 'ledger' (REV5 §1.3-A/B).
Therefore `COMPLETION_COVER` form 2 (ledger) is **not_derivable**
(REV5 §1.3-C): until an owner-funded mapping amendment lands, the arm
is encoded **constant-false** — dark by law, every would-be firing
degrades honestly to `not_observed` + 「無完結涵蓋」; surfacing it is an
independent future knife whose parent is that amendment (LIMIT-1, plan
§1-A3/§4-Z-L). `coverage-mapping: UNDECIDED (owner-pending)` — this
section defines no mapping and selects no candidate form (REV5 §7-1).

**22.3 Missing law — four-condition conjunction.** Missing(S, W) fires
iff ALL of, simultaneously (REV5 §1.2): (1) `¬OBS_W(S)`; (2) `DET ∧
SCAN` (BASE M3/M4 untouched); (3) `∃ COMPLETION_COVER(S, W)` per §22.4;
(4) S is not the completion event's own observation carrier (the REV4
b′ discriminator promoted to law text). Status is not the gate,
coverage is (REV4 §1.2 ruling kept): under no `COMPLETION_COVER` does
any status ever rule Missing — and at present the ledger path has not
one contract-defined mapping, so the sentence 「failed/interrupted run
永不判 Missing」 holds verbatim today (REV5 §1.4 consistency
declaration). "coverage" henceforth points ONLY to written mapping,
never to vibes (REV5 §1.4 last clause).

**22.4 Completion forms (single definition point, REV5 §2.1).**
Form 1 (run-terminal): `W == last attempted window ∧ ENDED ∧ latest
terminal == done ∧ positive completion evidence` — closes THAT window
only, NEVER retro-fires Missing on earlier windows (REV5 §2.2-1, §1.4
row e). Form 2 (ledger): per §22.2 — constant-false until the mapping
amendment; requires BOTH mapping(e) ∋ S AND `window(e) == W`;
completion evidence is never borrowed across windows (REV5 §2.2-2,
R5). Form 3 does not exist: a next skill load ENDS W_k (right bound)
without COMPLETING it (REV5 §2.1/§2.2-3). The six-row window decision
table R1..R6 governs all cases (REV5 §2.3). Skipped law untouched:
`FLOW_W(S)` quantifies wholly inside its window, positive evidence,
never borrowed (REV4 §2.3/§2.5 law 3; REV5 §2.3 closing).

**22.5 Row identity, coalescing, inert windows.** Deviation row
identity = `(skill_id, assertion_row_key, kind)`; same identity firing
in multiple windows ⇒ EXACTLY ONE row with window evidence merged into
`sources[]` (three windows ≠ three rows — one row, three sources); same
row_key with different kinds ⇒ two rows, each answers one contract
question (REV4 §2.5 law 1). Inert-window law: a window with zero
grammar hits emits NO absence-type row at all, only a presentation
note「窗未見執行跡象」(REV4 §2.5 law 2). Out-of-Order same-window law:
both pair endpoints must hit in one window; cross-window pairing never
fires (REV4 §2.5 law 3). `assertion_row_key` per surface — step: the
NORMALIZED TEXT key of the entry (lowercase, whitespace-folded, markdown
stripped — never an ordinal); artifact: the declared-path token;
verify: `check_ref` with the `(V, A)` binding coordinate; order:
`(sha, S≺T)` pair, version-local by nature, never merged across
versions; the cross-version comparison law keys sameness on normalized
text ONLY and its result affects merging, never judgment (REV4 §2.6).
Multi-green flaky-group projection semantics = **UNDECIDED (X7,
owner-pending; REV5 §7-2, plan §6-1)** — decisive legs follow the
same-window law above; the flaky sub-leg (A4f) ships on neither arm.

**22.6 Deviation rows and presence.** The five-kind catalogue
`{Missing, Skipped, Out of Order, Modified, Unverified}` is frozen
(BASE §C.1 kept whole by REV4 §7 "型錄五名…零變動"); `not_observed` is
NEVER a sixth deviation — it is a `step_observation.state` value and
deviations[] never carries it (BASE §C.1). Row shape, `sources[]` and
derived `contract_versions` = the A0 schema home (§4, §3; REV4 §2.6);
`observed_evidence` survives as the ⋃`sources.evidence` convenience
projection for old readers (REV4 §2.6). Wire surface:
`skill_contracts[]` and `deviations[]` are RunDetail OPTIONAL read keys
under the dark-by-absence law — flag default OFF means the key is
ABSENT entirely (never null, never empty array — iron law 2 lineage,
§15 presence law), and the derive assembler computes without touching
the wire serializer (plan §0-2, §3-A1). Flag flip plus the famA/famC
re-pin table is a separate knife (Z-R, RE-PIN owner-pending — LIMIT-4).
The OpenAPI schema nodes are STAGED text in the schema home's 附錄 A;
application to `contracts/argus.openapi.yaml` belongs to the A1 knife —
this blade touches the file zero (whole-file hash sentinel; see the A0
report).

**22.7 Verification — three planes, one chain.** PLANE-1
classification: `class(V,A)` is exactly one of S0..S4 under the
priority chain `S0 ▸ S4 ▸ S3 ▸ S1 ▸ S2` whose definitions and
completeness/mutual-exclusion proof are carried verbatim (REV4 §4.1/
§4.2; REV5 §4.1 "零變動"); S0 means "at least one valid passed", never
"all passed" (REV5 §4.1). Placement rulings unchanged: deviations fire
iff S2∨S3; S1→`verification_state: unbound`; S4→`verification_state:
failed` (REV4 §4.2). PLANE-2 occurrence results: the FULL multiset
`occurrences[]` bound to (V,A), each with verdict and provenance
`(window, sha)`; passed NEVER offsets failed — FAIL and PASS rows
ship together; this is the §15 conflict-law ruling 4A discipline
projected onto verification — same law source, not a second law
(REV5 §4.1, §5-7). PLANE-3 aggregate (read-time derived display
object): `passed` iff OCC all-green and nonempty; `failed` iff no
passed ∧ ∃failed; `mixed` iff ∃passed ∧ ∃failed; `no-result` iff OCC
nonempty ∧ all QUALLESS; law: `AGG == mixed ⇒ the face MUST NOT render
as overall verification success` (wording「部分通過（N passed / M
failed）」), and `AGG=mixed ∧ class=S0` is a legal coexistence —
different objects, no contradiction (REV5 §4.1/§4.2, plan §1-A5).
All three planes are query-time derivations; the record plane ships
zero diff (§11/§15 derivation discipline; REV5 §6 additive view).

**22.8 E-2 transfer — the declared channel, skill plane only (reclassified law).**
The three-state gate (declared-tightening law, `interpretation.py:225`
declared branch; the tdd-revision knife §3.1/§3.2 body) is
RECLASSIFIED, not repealed (BASE §D.2 row E-2: 「改分類——法律文字轉入
§22」): its proof lives here as the skill-plane **counter-law** —
「(a)(b)(c) 三者全成立，身分仍不成立」 precisely establishes that
declared may live ONLY on the skill face, never on the identity face.
Consequently: a `[skill]` declared entry establishes contract EXISTENCE
only and never generates step instances (mirror of the §11
declared-evidence law; BASE §C.3); `declared_via` never feeds
`detected_via` or Verified, and no skill-plane value ever writes the
`methodology` field or enters the §12 revision comparison tuple — the
§18 red line restated, unchanged (BASE §C.4 row 4, §18 :533-539);
Declared/Detected/Verified occupy three independent columns rendered
side by side, never computed from each other inside derive code
(source-scan pin, single-site discipline; BASE §C.4 rules ①②③, kept
whole by REV4 §7 "三態欄零變動"). The identity-side wiring the old
design contemplated (`declared_ok` read-side extension) is RETIRED by
this reclassification — the methodology identification face stays
frozen (plan §4: 「永不做（Q-P2 凍結令）」). The `grammar_scoped` gate
the E-3 ruling keeps rides §18 (code gate lands with the A3 knife;
plan §1-A3).

**22.9 Cross-reference points (addition; §15/§18 receive NO edit — the pointers live here, §9/§13 convention).**
- §15 conflict law (ruling 4A, `:322-325`) — shares its law source
  with PLANE-2 non-offset (22.7; REV5 §5-7).
- §15 per-run attribution (ruling 2A, `:325-329`) — an event→RUN
  containment, NOT an event→assertion-row mapping; neither 2A nor the
  line→task_n bucket defines coverage mapping — see the 22.2 gap
  record (REV5 §1.3-A).
- §18 `grammar_scoped` (`:525-531`) — becomes the DEFAULT gate for
  skill-plane faces (E-3 kept, merged into the A3 knife); §18 red
  line (`:533-539`) untouched and restated by 22.8.
- §11 wording law — `not_observed_context` and every 22.x note never
  carries 「未執行/跳過」-style negative wording (BASE §C.1/§1.4 note
  discipline; REV4 §1.4 final sentence).
- §5 declared channel (`config://declared`, dataset-granular map) —
  the `[skill]` segment extends this form verbatim; run-level
  granularity is UNDECIDED/blocked-on-carrier (REV4 §5.1; plan §6-4)
  and this section states no fields for it.
- §16/§17 read-plane red lines (family) — every face here is
  read-time derived over existing canonical events: zero new event
  kinds, zero storage DDL diff, zero collector/normalizer touch;
  replay of the same stream yields byte-identical output.
