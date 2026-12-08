# Argus 產品定位研究 — 從「方法論辨識」到「Skill 執行可觀測性」

Status：**PRODUCT POSITIONING RESEARCH — DESIGN ONLY**（零代碼、零 contract 套用、零 profile 註冊；本檔為 owner pivot 簡令之研究交付，含 kill authority 判定）。
Date：2026-12-08。Branch tip 基線：`d6613f6`（v0.0.11-E1-seq-rev2）。
標記紀律：**FACT**＝本盤 `file:line` 或實跑探針；**PROPOSAL**＝建議待 owner 裁；**UNVERIFIED**＝本沙箱不可達。

## 0. 授權（owner 簡令逐字引用）

> core direction may move from 「Software Development Methodology Recognition」 to
> 「Skill Execution Observability」— 觀察 Agent 如何執行具有明確 Steps、Artifacts 和
> Verification Criteria 的 Skills，呈現完整執行歷程、產物、驗證結果及偏離情況。

現行定位基準（待本研究所評估之標的）：「Argus 是一個 Standalone、Local-first、
Agent-Agnostic 的 Observability Platform：觀察、理解並回放 AI Agent 如何完成軟體工作；
不綁定單一 Agent Runtime，也不綁定單一開發方法論。」——FACT(`docs/ROADMAP.md:10`)。

---

## 1. R1 — 新定位是否比方法論辨識更合理（雙向論證）

### 1.1 支持 pivot 的論證

**（a）方法論身分問題在本法律體系內不可解，且已被兩次實證否決。**
- ADR-0006 決策 1 凍結：`methodology` 欄賦值載體**只有** `fingerprint ∪ declared`；
  「語法命中永不構成身分證據；行為相似性永不構成身分證據」——FACT(`docs/adr/0006-identity-observation-inference.md:38-44`)。
- ADR-0006 Alternatives 明文：「『有 spec 檔』≠『在用 SDD』……『載入/宣告 skill』≠
  『遵循該方法論』」——FACT(`docs/adr/0006:76-79`)。即：**身分平面對「沒有專屬 marker 的方法論」永遠只能回 `unrecognized`**，這不是實作欠帳，是法律結論。
- TDD 修訂刀（12/08 REV1）再度實證：red→green 行為鏈可在事件流上確定性推導，
  但「像 TDD」仍不得升格為方法論身分——行為≠身分。FACT(`docs/superpowers/plans/2026-12-08-argus-v0011-tdd-revision.md`；鏈律五件機構 `argus/steps.py:1070-1160`；golden tdd 腿全 cycle=none 探針 E，`2026-12-08-argus-v0011-e1-sequences.md:88-95`)。
- 推論平面（confidence／加權）已被 ADR-0002 裁決 3 ＋ ADR-0005 兩度否決——FACT(`docs/adr/0006:46-48`)。
→ 結論：以方法論「辨識」為核心，產品天花板被自己的法律鎖死在**有 marker 的兩個註冊方法論**（superpowers、hermes-kanban）；其餘 corpus 誠實地留在 `unrecognized`。

**（b）skill 執行可觀測性把「宣稱」從推測變成載體。**
skill 的 Steps／Artifacts／Verification Criteria **存在於 skill 檔案本身**——它是一份
agent 實際載入的契約（contract），不是一組需要被「辨識」的行為假說。
- 實據 1（skill 檔形體）：`superpowers:executing-plans` SKILL.md 經本環境 skill_view 通道
  原樣取回：frontmatter（name/description）＋ 四個編號步驟（"1. Take the task" …
  "4. Complete the task"）＋ artifact 契約（`<repo>/.superpowers/sdd/<plan-basename>/`
  workspace、ledger `progress.md`、brief、review package）＋ 驗證契約（completion
  contract 四條；`task-done` 僅在測試綠時才寫 `Task <N>: complete (commits <base7>..<head7>, tests: <command> → <result>)`）＋ 偏離律（"Unledgered deviation is a decision made in secret."）。**FACT（skill_view 通道，2026-12-08 實取；盤上路徑 `/home/royshao/.hermes/plugins/superpowers/skills/executing-plans` 在本沙箱不可達＝UNVERIFIED）**。
- 實據 2（Argus 早已把這件事做了 80%）：15 個 superpowers skill 的顯式步驟已由
  controller 逐字轉錄進 profile——「43 numbered rows + honest stage-direct absences」、
  「15/15 SKILL.md through the Hermes skill carrier … 52/52 verbatim MATCH」——
  FACT(`argus/profiles/superpowers.py:130-139`；無編號步驟者如實 stage-direct：`STAGE_DIRECT_SKILLS` 4 檔 `:375-378`）。
- 實據 3（載入即決定性事件）：skill 載入在事件流上是 `tool_call{name:"skill_view", args_excerpt:"{\"name\": \"superpowers:writing-plans\"}"}`——golden corpus 原生形態。FACT(`docs/evidence/v011-tdd-rev/golden/evts-v0081-famA-00.json` seq 1-3；`evts-v0081-famC-00.json` seq 1-2、famC-01 seq 8、famC-02 seq 12；marker regex `argus/profiles/superpowers.py:74`）。
→ 「Did the agent load skill X」是**決定性可判定**的（fingerprint 本體就是 skill marker，`superpowers:[A-Za-z0-9][A-Za-z0-9._-]*`）；pivot 不新增任何推論，只是把產品宣稱**降到證據本來就撐得住的高度**。

**（c）deviation 從方法論的 weakest spot 變成 skill 的 strongest 物件。**
- 現況 FACT：全部 contracts 與 architecture 文件（`contracts/*.md` 五檔＋`docs/architecture/*.md` 兩檔）中「deviation」零命中——偏離從來沒有一級物件（`grep -rn deviation contracts/ docs/architecture/` → 0 命中，本刀探針）。方法論層面的「偏離 SDD」在 ADR-0006 下**不可宣稱**（沒有契約就沒有偏離）。
- skill 層面：契約就是 skill 檔 → 「declared steps × observed execution」的 diff 是純語法的兩側對照，恰為 §15 三層證據律（file-landed / tool-observed / claim-only）、§17 rework（順序回收）、與 E-1 sequences 語法（between require/forbid、complete=false 降解） Already-built 機構的新讀者。
- conflict law 已在：宣稱與 ledger 不符 → 雙軌並列渲染（owner 裁決 4A）——FACT(`argus/evidence_grammar.py:165` 起 LEDGER_LINES 律塊)。

**（d）既有資產在 skill 定位下全部保留價值；在方法論定位下部分資產無家可歸。**
19 個 runner 行（`argus/check_grammars.py:161-163`）、paths/lines/scripts/claims 四族語法
（`argus/evidence_grammar.py:102,134,165,349,490`）、sequences 形式語法（E-1 rev2， predicate/clause/between 全契約 `2026-12-08-argus-v0011-e1-sequences.md:96-330`）——這些在「辨識方法論」下是輔助欄，在「skill 執行可觀測」下是**核心傳感器**。

### 1.2 反對 pivot 的論證（如實列出）

1. **單位碎裂**：方法論回答「這個團隊如何工作」（跨 skill 的敘事：PHASE_ORDER design→plan→setup→implement→review→finish，FACT `superpowers.py:113`），skill 回答「這張清單有沒有被照做」。後者價值密度較低、較像 audit 而非 insight。——**部分反駁**：skill family 的 phase rail 與 order_notes 重推導（§17）已承載跨 skill 順序，敘事層不消失，只是從「辨識結論」降為「觀測時序」。
2. **可觀測面變窄的風險**：方法論軸宣稱 agent-agnostic；skill 載入事件在 Hermes 上是 skill_view tool_call，其他 runtime（把 skill 內容直接內嵌 system prompt、無載入事件的）可能**連 detection 都沒有**——屆時三平面中第一平面空置。——UNVERIFIED（本盤無他 runtime skill 載入語料）；減緩：declared 通道（§5 `config://declared`）保留為第二載體。
3. **產品市場位移**：「辨識你用的是什麼方法論」對工程主管是新奇敘事；「核對 checklist 是否被遵守」易被讀成合規工具（policing），與 ROADMAP「Read-only observability，非 Mission Control」原則（`docs/ROADMAP.md` 架構原則 6）需重新措辭。
4. **契約 churn**：`methodology` 欄及其 wire 面、Run Detail rail、四徽章已Owner批准多版；重定位若改 wire 語義即違反「加欄不升 major、改義必升 major」（`docs/architecture/methodology-evidence-profile.md` §2）。——本研究的建議避開此槍（§7）。

### 1.3 判定（kill authority 行使結果）

**PRO — 支持 pivot，形態為「重新定心」（re-centering）而非「替換殺除」**：
核心宣稱改為「Argus 觀察 Agent 對已載入 skill 契約的執行：detected → tracked → verified，偏離如實上屏」。
方法論辨識**不下架**（欄位、golden、law 全部原樣存留），降為**遺留呈現面**；理由：它對
superpowers/kanban 兩個註冊者仍然正確、仍然決定性，只是它不再是產品對**所有** run 能說的唯一一句話——而 skill 執行可觀測性說的每一句，證據層都已經存在。
若 owner 否決 re-centering、要求全量保留方法論辨識為核心：**本研究無異議維持現狀亦屬自洽**（天花板是法律不是 bug）；但 1.1(a) 的實證事實意味著那條路的增量只剩「湊更多有 marker 的方法論註冊」，是收錄競賽不是產品成長。

---

## 2. R2 — 核心產品邊界與非目標（reframe statement）

**Argus（重定位後）是**：skill 執行可觀測性平臺——對「被載入的 skill 契約」呈現其
Steps 的執行歷程、Artifacts 的落地實據、Verification 的裁決結果，以及 declared-contract 與
observed-execution 之間的 **deviation**。Standalone／Local-first／重放確定性三性不變。

**Argus 不再是**（明確非目標）：
- ❌ 方法論辨識引擎——不再宣稱「辨識一個 run 用的是什麼方法論」為核心能力（methodology 欄保留為圖鑑式標註，unrecognized 是常態非缺陷）；
- ❌ skill 品質評分器——只陳述「這個 skill 被載入後被如何執行」，永不評「這個 skill 寫得好不好」；
- ❌ 意圖／信心推論面——任何「像不像在遵循 X」加權機制仍被 ADR-0005／ADR-0006 決策 3 永久關門；
- ❌ skill 執行器／編排器／控制面（ROADMAP 原則 6：read-only）；
- ❌ 對未載入契約的 run 發「偏離」宣稱——沒有 skill_def 就沒有 deviation（該欄整個缺席，鐵律 2 精神）；一般 run 照常走事件／artifact／check 通用視圖。

---

## 3. R3 — 資料模型：Skill／Step／Artifact／Verification／Deviation

### 3.1 承載法律（不動的上位）

所有新物件一律為**讀取期衍生欄家族**：不入 storage、不入 revision 比較元組、重放確定性、
缺席＝欄整個缺席——§11／§15／§16／§17 同一法律（FACT `contracts/semantic-pipeline.md:187-217,357,432`）。唯一例外是 skill_def 的**載體**必須在事實流上：`skill_view` 的 tool_call＋tool_result 事件對（raw_ref 一跳直達法律 `semantic-pipeline.md §4`，`:60-68`）。

### 3.2 五個物件（最小模型）

| 物件 | 形體（PROPOSAL） | 證據載體（FACT 現況） |
|---|---|---|
| **skill_def** | `{skill_id, display, source_seq, declared_steps:[{step_id,title,artifact_refs,check_refs}], content_sha256}` | 載入事件 `tool_call{name:skill_view,args_excerpt:{name:skill_id}}`（golden 原生）＋ tool_result 全文（skill 檔逐字全文）→ sha256 即契約版號，零檔案系統依賴。步驟轉錄已有註冊態：SKILL_STEPS 43 行（`superpowers.py:137+`） |
| **step_observation** | `{skill_id, step_id, state: observed|claimed|absent, evidence:[event_id…], seq}` | 由 profile grammar × canonical events 匹配（§11 machinery 現成）；目前 steps 是 fingerprint marker 驅動的**phase 標籤**（`semantic-pipeline.md:200-216` instances 只有 marker/skill/phase 座標）——Step 升為一等鍵即本 pivot 的核心結構變動 |
| **artifact_binding** | `{step_id?, contract_path, landing: file-landed|tool-observed|claim-only|absent, event_ids}` | §15 三層律 Already-built（`semantic-pipeline.md:284+`；SDD_CONTRACT_FILES `evidence_grammar.py:134`「未列路徑＝不認」） |
| **verification_result** | `{step_id?, occurrence{check,command,verdict,strength}, passed}` | occurrence 表原樣（`steps.py:1061-1068`，欄位集已被 E-1 rev2 探針釘死 `2026-12-08-…-e1-sequences.md:100-125`）；checks 族 19 runner（`check_grammars.py:161-163`） |
| **deviation** | declared-vs-observed diff：`{skill_id, kind: step-absent|step-out-of-order|artifact-missing|verification-missing|claim-conflict, contract_ref_row, evidence:[…], strength: confirmed|inferred}` | 零件全部存在：require-miss 降解律／forbid-作偽律（E-1 rev2 §3.4，`:300-315`）、rework order_notes（§17）、conflict 雙軌（owner 裁決 4A）。**缺的只是把它們投影到 skill_def 座標系**——本模型唯一真正的新物件 |

### 3.3 關係圖（文字版）

```
skill_def ──declares──▶ declared_step ×N ──binds──▶ contract_path / check_ref
   ▲ (load event, sha-pinned)                        │ observed via
   │ run.trace                                      ▼
 events(9 kinds) ──▶ step_observation ──▶ artifact_binding, verification_result
                        └──────── deviation = declared ⊖ observed ────────┘
```

## 4. R4 — 現有架構去留盤點

### 4.1 Declarative Profile 六塊機制的映射（FACT `argus/profiles/__init__.py:21-22,120-184`）

| 現塊（方法論視角） | skill 視角去向 | 判定 |
|---|---|---|
| meta（id/stability/labels/view_hints） | skill_def 中樞，同形 | **KEEP** |
| identity（fingerprints） | 從「方法論身分」降為「skill 載入指紋」——marker regex 本體就是 skill 名模式（`superpowers.py:74`），這一步**比方法論辨識更容易更誠實**（載入事件是可全判定命題） | **KEEP，語義重標** |
| grammar（paths/lines/scripts/claims/checks） | 直接＝step/artifact/verification 的傳感器表 | **KEEP（升級為核心）** |
| workflow（phases/phase_order/skill_steps） | phase rail → skill-family rail；skill_steps 43 行即 declared steps 註冊態 | **KEEP** |
| conformance（pins/counterexamples） | 恰是 deviation 偵測的 TCK 骨架（每語法行↔每 pin、每規則↔每反例） | **KEEP，受眾變大** |
| gating（observation_gate） | grammar_scoped 成為預設常態（skill 欄本該不受身分限制）；identity_scoped 僅剩 methodology 遺留欄 | **KEEP，反轉預設** |

### 4.2 Adapters 與 contracts

- `argus/adapters/superpowers.py`：已是 re-export shim（FACT `profiles/superpowers.py:69-73`）→ **REMOVE（自然退役）**，profile 為單一家（§19/§20 read-law 已鋪路 `semantic-pipeline.md:578,623`）。
- 7 份契約面（`contracts/`：integration / reliability / storage-policy / activity-taxonomy / semantic-pipeline / openapi + examples）：**全部 KEEP**；semantic-pipeline 以純 append §22（skill 執行法）加裝，§1-21 位元組級不動（既定 amendment 慣例）。openapi 加 optional read keys（steps 形狀加 skill/step 座標、deviation 新欄）——加欄不升 major。
- hermes-kanban profile（`profiles/hermes_kanban.py:148-218` grammar rows）：kanban「方法論」在 skill 定位下變成**另一種契約載體**（board 九態＝workflow contract）——KEEP 註冊、呈現降欄。

### 4.3 Runner 表與事實流面

- 19-runner 檢查表（7 starter＋12 M8 cite-verified，`check_grammars.py:159-163`）：verification_result 探測的**純資產，原樣 KEEP**。
- 9 種 canonical event kinds（`argus/events.py:36-46`）：本 pivot **零新增 kind**（skill 載入已住 tool_call/tool_result）——事件協議不動，這是 re-centering 相對於 re-platforming 的最大成本優勢。
- SSE（`/api/v1/stream`）＋ query 面（`/runs`、`/runs/{id}`、`/events`、`/interpretation`、`/stats`；openapi `:29-280`）：**KEEP**；Run Detail 視圖（`web/src/views/RunDetail.tsx`）大致原樣存活，新增 Step Timeline 與 Deviation 區塊；`SuperpowersWorkflow.tsx`（methodology rail）**DEMOTE** 為遺留折疊面板。

### 4.4 正在路上的 E-1 sequences 語法

E-1（predicate/clause/between 全契約，rev2 `2026-12-08-argus-v0011-e1-sequences.md:96-330`）在新定位下**價值上升**：它就是 step-order 約束的宣告語言（require＝該發生的發生了嗎；forbid＝該缺席的出現了嗎）。X7（超集投影）裁決與本 pivot 正交，照常待裁。

---

## 5. R5 — Superpowers-as-Skills 可觀測性實測（真實語料探針）

### 5.1 探針方法

走訪本盤全部真實／golden 事件語料＋本環境 skill_view 實取＋repo 自身 SDD ledger 實物。

### 5.2 今日已可觀測的 SDD 執行結構（逐項 FACT）

| skill 契約要素 | 事件載體 | 實據 | 覆蓋 |
|---|---|---|---|
| 載入 skill X | `tool_call{name:"skill_view", args.name:"superpowers:X"}` | `docs/evidence/v011-tdd-rev/golden/evts-v0081-famA-00.json`（seq1-3：writing-plans / subagent-driven-development / test-driven-development）；famC 含 verification-before-completion、writing-skills×2 | **FULL**（決定性） |
| 腳本呼叫（task-start / task-done / review-package / sdd-workspace / task-brief） | `tool_call` command 半邊 × SDD_SCRIPTS 5 rows | 表 `argus/evidence_grammar.py:349-375`；golden `evts-v0081-famA-00.json` seq4（`bash scripts/sdd-workspace`）、famB seq2（commit msg 內 task-done＝costume 面，由 masking 律排除） | **FULL**（語法命中） |
| 每任務 step：dispatch / report / review / complete | ledger 行語法 LEDGER_LINES × append-channel（heredoc `cat >> .superpowers/sdd/<plan>/progress.md`） | 探針 A：golden 20 檔 87 事件中 tool_call×40 / tool_result×27 / message×8 / run_started×6 / run_status×6（`2026-12-08-…-e1-sequences.md` §1.2）；famC-00 seq4 即原生 heredoc append 樣本；real ledger 六版 progress.md 為 channel reality 證據（本 repo `.superpowers/sdd*/progress.md`，first-line plan identity＋`Task N: complete (commits a..b, review clean)` 行形） | **FULL**（行形）；task↔skill-step 對映＝PROPOSAL |
| 委派（fresh-context 子執行者） | `worker_spawned`（身分在 trace.worker_id，探針 D `:90-94`）＋ delegate_task 呼叫 | builder 釘 `tests/test_backend_api.py:483-495`；**全盤 golden evts 40 檔 174 事件（含探針 A 之 20 檔 87 事件）中該 kind 未出現**（本刀全語料計數探針） | **PARTIAL**——協議有、本語料無實例 |
| artifact 落地（brief/pkg/report/review 四件套＋plan） | artifact kind ＋ write-channel 雙律（structured args / masked append） | `artifacts_grammar.py:40-47` ARTIFACT_TOOLS；`evts-golden-trap-00.json` seq2（write_file → `.superpowers/sdd/t1/progress.md`）；四件套實物 `.superpowers/sdd/`（task-1-brief/pkg/report/review.md 俱在） | **FULL**（路徑族）；artifact↔step 綁定未建（新物件） |
| 驗證裁決（completion contract 的 test run） | occurrence（check×19 runners×verdict 三層律 `steps.py:340-355`） | `evts-v0081-famC-01.json` seq9（`pytest tests/test_sdd.py`）＋ famC-02 seq10 twin；X1 釘書＝`tests/test_v0071_verification.py:257-335` 四張事件表 | **FULL** |
| 宣稱 vs 落地對照（claim-only trap） | message × 語法行雙軌（4A conflict law） | `evts-v0081-famC-00.json` seq3＋02 seq6（"Task 3 done — …" prose）vs heredoc 本體 | **FULL**（雙軌渲染已在） |
| 順序偏離（該先 RED 卻先實作） | §17 rework order_notes ＋ E-1 between/forbid | order_notes 形 `semantic-pipeline.md:206`；red→green 律 `steps.py:1108-1160` | **PARTIAL**（僅 TDD 鏈一域落地） |

### 5.3 誠實缺口

1. **skill 內容版本**：sha-pin 所需的 skill_view tool_result 全文在 golden 合成語料中未出現（探針 A 列 tool_result×27 為 terminal 面）；collector 對 skill_view 結果是否落 raw 全文——UNVERIFIED，實作刀第一條探針。
2. **SKILL_STEPS 的步驟實例觀測**：43 行 declared steps 現為 UI 標籤；把它們綁到事件（step_observation）需要新增語法行（每步驟的 observable evidence 欄已有座標——`evidence:[tool-call, artifact, …]`，FACT `superpowers.py:141-198`），這是**資料工作不是機制工作**。
3. **stage-direct 4 檔 skill**（writing-plans／test-driven-development／…）無編號步驟——deviation 對它們只能降到 artifact/check 粒度（現狀法律已要求「不杜撰」`superpowers.py:29`）。
4. **跨 runtime**：僅 Hermes skill_view 載入面有實據；Claude Code / Codex 的 skill 載入無承載語料——UNVERIFIED。

## 6. R6 — 三概念分離法（不得塌縮）

| 平面 | 問題 | 判定法 | 決定性來源 | 目前狀態 |
|---|---|---|---|---|
| **Skill Detection** | 「agent 載入／選擇了 skill X 嗎？」 | marker × skill_view 事件（∪ declared 通道） | ADR-0002 兩型法原樣適用——此層的 fingerprint **證明的命題恰好等於它的證據力**（載入），不再有「載入≠遵循」的越權推論 | 已存在（身分平面語義換軌） |
| **Execution Tracking** | 「契約的哪些步驟發生了、順序如何？」 | 註冊語法 × verbatim 命中＋E-1 sequences＋§17 rework | grammar_scoped（§18），與 Detection 狀態**解耦**（裁決 2 原句適用） | 零件在，座標系未換 |
| **Artifact Verification** | 「宣告的產物存在且通過其驗收標準嗎？」 | 路徑族 × 三層落地律 × occurrence verdict | §15＋checks 族，純事實 | 已存在（sdd_evidence 面） |

**塌縮禁令（PROPOSAL 入契約）**：三個平面三個獨立欄／三個 UI 面板；任何一欄不得由另兩欄
推得（「detected but not tracked」與「tracked but not verified」皆為合法渲染態；「verification 全綠但無 contract」永不得發 deviation）。 Detection 永不渲染為 conformance——裁決 5 措辭律在 skill 粒度的原樣延伸。

## 7. R7 — Phase-1 Skill 範圍建議

選拔準則（三條全過才入列）：①SKILL.md 含顯式步驟或顯式 artifact 契約；②步驟證據在此環境的事件流可落地；③有真實執行語料。

| 候選 | ① | ② | ③ | 工作量（本盤 knife 紀律） |
|---|---|---|---|---|
| `superpowers:subagent-driven-development` | 4 steps＋四件套契約 | ledger/scripts/artifact 全有語料 | 本 repo 20+ 版 SDD 實跑（`.superpowers/sdd*/progress.md`） | **1 刀**：grammar rows 已存在，純綁 step 座標 |
| `superpowers:executing-plans` | 4 steps＋completion contract | scripts 5 rows＋ledger 行 | inline 臂語料（golden famB） | 1 刀（與上共享） |
| `superpowers:verification-before-completion` | 宣稱驗證律 | claims×三層律現成 | famC 語料 | 0.5 刀（純複用） |
| `superpowers:test-driven-development` | stage-direct（行為律非步驟） | red→green 鏈律已建 | X1 釘書語料 | 0.5 刀（deviation＝鏈規則，E-1 直接覆蓋） |
| `superpowers:writing-plans`＋`brainstorming` | design→plan artifact | contract_paths 現成 | `docs/superpowers/plans/` 40 檔計畫與 ledger 實物 | 0.5 刀 |
| 使用者自建 skill（`skill_manage` 產物） | 依檔 | skill_view 載入面通用化：自動 skill_def（frontmatter＋編號標題解析），零註冊 | 本環境 skills 豐富（30+） | **1 刀**：generic extractor＋sha-pin；此為「不只 superpowers」的關鍵一步 |
| systematic-debugging／worktrees／review 族 | 有 | 部分 | 薄 | Phase-2 |
| hermes-kanban（九態即 contract） | 轉形 | rows 現成 | host kanban.db 0 rows（`hermes_kanban.py:88`）——**無真實語料** | Phase-2（待 host 使用數據） |

**Phase-1 建議＝前六列（superpowers SDD 家族＋generic 自建 skill extractor），約 4 刀（每刀 1-2 日紀律）。**

## 8. 推薦定位聲明（本研究主建議）

> **Argus — Skill Execution Observability.**
> Argus is a standalone, local-first observability platform for *loaded contracts*:
> it detects which Skills (explicit Steps, Artifacts, and Verification Criteria)
> an agent loaded, tracks which declared steps actually occurred in the event
> stream, verifies which declared artifacts landed and passed their checks, and
> surfaces every deviation between declared contract and observed execution —
> with zero inference. Methodology labels ride along as a legacy, deterministic
> annotation plane and are never a conformance claim.

（若 owner 選保守版：保留現 ROADMAP 句、追加第二句「核心單元＝skill 契約執行」。）

## 9. 架構調整計畫（去／留／除）

| 元件 | 動作 | 刀次 |
|---|---|---|
| events 協議（9 kinds）／storage／ingest／normalizers／SSE | **KEEP 零改** | — |
| Profile 六塊＋registration 機制（§19/§20） | **KEEP**（承載 skill grammar） | — |
| 19-runner checks／§15 三層律／§17 rework／E-1 sequences 語法 | **KEEP**，接新座標系 | P1-刀 1-2 |
| methodology 欄＋adapters shim＋SuperpowersWorkflow rail | **FREEZE＋DEMOTE**（wire 欄原樣、UI 折疊為 Legacy） | P1-刀 4（純前端） |
| SKILL_STEPS 43 行註冊表 | **SIMPLIFY 路徑**：長期由 generic skill_def extractor 取代（檔在→表自動產生→註冊表退役為 override 面） | P2 |
| 「未註冊方法論→無處安放」的 identity-bridge 欠帳（§21.3 / K2 options） | **RECLASSIFY**：pivot 後此欠帳降級（skill detection 不需要 methodology 橋） | 除帳，owner 確認 |
| deviation 一級欄（RunDetail optional `deviations[]`） | **ADD**（唯一新 wire 物件） | P1-刀 2-3 |

## 10. Owner 決策問題清單

1. **Q-P1**：批准 §8 定位聲明？（或採保守追加版／否決 pivot——三擇一；本研究的建議＝批准）
2. **Q-P2**：methodology 欄去向＝「凍結＋Legacy 呈現」（建議）還是重標為 skill-family 欄（改義＝major，不建議）。
3. **Q-P3**：skill_def sha-pin 的取文＝tool_result raw 全文一跳直達（建議，純事實流）還是 ingest 期讀 agent 檔案系統（違反 standalone，不建議）。
4. **Q-P4**：deviation 作為 RunDetail 新 optional read key 立約（鐵律 2：無契約→欄缺席，永不 null 陣列）——批准？
5. **Q-P5**：Phase-1 範圍與刀次（§7 表）背書與預算。
6. **Q-P6**：generic 自建-skill extractor（零註冊觀測）排 P1 還是 P2（建議 P1 末刀，它是對「不只 superpowers」的可信度槓桿）。
7. **Q-P7**：跨 runtime skill 載入面（Claude Code/Codex 無載入事件假設屬實時）→ declared 通道是否升為這些 runtime 的 skill 宣告法源（§5 declared 通道原形即夠用）。
8. **Q-P8**：kanban「方法論」重分類（九態即契約）承認與否——影響 §21.3 欠帳除帳。

— 本研究刀：docs-only；開檔即結（registers 由 controller 結算）。
