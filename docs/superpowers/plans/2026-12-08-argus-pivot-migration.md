# Argus v0.0.11 — PIVOT 遷移設計刀：方法論辨識 → Skill 執行可觀測性（DESIGN ONLY，2026-12-08）

> **取代指針（2026-12-08 owner REV4 簡令）**：本檔 §C.2 M2 行 parenthetical
> （「failed/interrupted run 永不判 Missing」）之**讀法**由
> `2026-12-08-argus-pivot-migration-rev4.md` §1 涵蓋律成文（法律本文不動）；
> 本檔其餘章節經 REV2/REV3 指針鏈仍為有效前提。

Status：**遷移影響設計刀**（pivot migration knife）。owner 12/08 八裁決
（Q-P1..Q-P8）已批轉向；本刀把裁決翻譯成**每個既有機制的去留判定、資料契約
遷移、roadmap 重排、遷移序與測試矩陣**。零代碼、零 contract/OpenAPI/web/
ROADMAP 套用（ROADMAP/vault 結算由 owner 審畢本設計後的 controller 刀執行）。
git diff 全 docs：`docs/superpowers/plans/` 本檔＋`docs/evidence/v011-migration/`。
標記紀律：**FACT**＝本盤 `file:line` 或實跑探針（`docs/evidence/v011-migration/probes.txt`，
tip `fb9732b`）；**PROPOSAL**＝建議待 owner 裁；**UNVERIFIED**＝本沙箱不可達。
輸入法源：①研究書 `docs/evidence/v011-positioning/argus-skill-observability-research.md`；
②owner 12/08 八裁決（controller 逐字轉述）：Q-P1 批轉向 Skill Execution
Observability；Q-P2 methodology 識別凍結（歷史保留、不再擴充辨識）；Q-P3
skill_def 走事件流直達（不讀 agent 檔案系統）；Q-P4 deviation 為可選契約欄，
型錄 **Missing / Skipped / Out of Order / Modified / Unverified**，未觀察到≠未執行；
Q-P5 Phase-1＝superpowers SDD 家族＋通用抽取器，約 4 刀；Q-P6 自建 skill
零註冊可觀察＝期末驗收；Q-P7 跨環境 declared 通道，Declared/Detected/Verified
三態不得互混；Q-P8 kanban 九態＝契約分類非方法論；③現倉資產（ADR-0002/0006、
contracts/semantic-pipeline.md §1–§21、profiles 機制、adapters、19-runner 表、
E-1 sequences 設計三刀、TDD 修訂刀）。

## 0. 結論先行

1. 本 pivot 是 **re-centering 不是 re-platforming**：事件協議、storage、
   collector、六段 profile 機制、19-runner 表、三平面憲法全部原樣存活；
   變動集中在**座標系**（methodology→skill_def）與**一个新的一級物件**
   （deviation）。研究書判定沿用：FACT(research §1.3)。
2. **八裁決中七條零衝突落地**；唯一需要正面設計的高難點是 **Missing 型錄的
   成立條件**（§C.2 四條件律）與 **kanban 九態的過帳程序**（§B.3）。
3. **意外紅利（本刀最重要發現）**：Q-P8 重分類使 §21.3 S1-K1 identity-feed
   欠帳**自動除帳**——hermes-kanban 現處 registered-not-surfaced
   （FACT probes P2：`contracts/semantic-pipeline.md:800`、
   `argus/profiles/hermes_kanban.py:46`），零 wire 消費者，遷移成本≈0；
   K2 那把要動 owner-frozen 對稱套件的橋刀整個不必存在。**視窗＝現在**，
   一旦 K2 落地就永遠關門。

---

## §A 定位聲明定稿（吸收八裁決）

### A.1 一句版（PROPOSAL，ROADMAP:10 替換句——套用屬結算刀）

> **Argus — Skill Execution Observability.** Argus 觀察 Agent 對**已載入
> skill 契約**的執行：偵測載入了哪些 skill、追蹤宣告的步驟哪些真的發生、
> 驗證宣告的產物哪些落地並通過驗收，並如實呈現宣告與觀察之間的每一筆偏離
> （deviation）——零推論。methodology 標註降為凍結的遺留決定性剖面，永不
> 作為服從性宣稱。

### A.2 一段版（PROPOSAL）

Argus 是一個 Standalone、Local-first、Runtime-Agnostic 的可觀測性平臺，
核心單元＝**skill 契約**（含顯式 Steps／Artifacts／Verification Criteria 的
SKILL.md）。契約的法律地位由載體決定：skill 檔是被 agent 實際載入的宣告
（`skill_view` tool_call/tool_result 事件對，sha256 定版），不是需要被「辨識」
的行為假說。Argus 因此能對**每一個** run 說三句有證據的話：Detected（載入了
什麼——指紋∪declared 決定性判定）、Tracked（哪些步驟被觀察到——註冊語法×
事件字節）、Verified（哪些產物通過了哪些檢查——三層律×occurrence verdict），
以及這三句之間的差＝deviation。三個平面永不相混（Q-P7）。
**明確非目標**（研究書 §2 原樣批准）：方法論辨識引擎（欄保留為圖鑑式標註，
`unrecognized` 是常態非缺陷——Q-P2 凍結）、skill 品質評分、意圖/信心推論
（ADR-0005/0006 永久關門）、執行器/控制面（ROADMAP 原則 6 read-only）、
對無契約 run 發 deviation（鐵律 2：欄整個缺席）。

前後對照：裁決前的定位句宣稱「辨識 Agent 用什麼方法論」，天花板被自己的
身分法鎖在兩個有 marker 的註冊者（FACT research §1.1(a)：ADR-0006 決策 1
`docs/adr/0006-identity-observation-inference.md:31-37`）；裁決後宣稱降回
證據撐得住的高度——每一句都有既有載體。

---

## §B 架構影響矩陣（逐機制判定）

> 判定詞：**保留**＝原樣；**簡化**＝縮小面；**凍結**＝讀取面存續、擴充面
> 停機；**移除**＝退役路徑明確；**改分類**＝資料不動、法律身份換冊。

### B.1 methodology adapters（含 `argus/adapters/superpowers.py`）——凍結（Q-P2）

- 裁決前世界：adapter/profile 註冊面是產品成長路徑（「加方法論不動 Core」
  ＝ROADMAP 主軸，v0.0.4/0.0.5 改道史 `docs/ROADMAP.md:156,168`）。
- 裁決後：**辨識停擴充、讀取面存續**。既有 superpowers adapter 的
  run→run rewriter（shim 保留的「身分平面代碼」，FACT
  `argus/adapters/superpowers.py:1-15`）繼續餵 `methodology` 欄與全部
  44 腿 golden——**零 wire 變動**（凍結＝additive 凍結，§C.4）。
- 凍結的機械形態（PROPOSAL）：註冊期 lint 增一條「methodology profile
  roster 於 freeze-date 後只減不增」——純 docs 先行（本刀定法律文字），
  代碼閘屬 P1-刀 1 副帶；fakeflow/fake-runtime 對稱套件**原樣保留**作
  接縫仍然成立的回歸證明（P-095 反插件律 `docs/ROADMAP.md:396` 不動）。
- 凍結≠刪除的證據：Q-P2 逐字「歷史保留、不再擴充辨識」；刪 rewriter 即
  改 wire 語義＝違反「改義必升 major」（`docs/architecture/methodology-evidence-profile.md`
  §2 引 ROADMAP 架構原則——研究書 §1.2(4) 點名的槍）。

### B.2 Declarative Profile 六段——一段不丟，四段換受眾（研究書 §4.1 沿裁）

| 段（FACT `argus/profiles/__init__.py:92-110` `_ROW_SLOTS`） | 裁決前客戶 | 裁決後客戶 | 判定 |
|---|---|---|---|
| `meta`（id/stability/labels） | 方法論圖鑑 | skill_def 中樞（同形） | **保留** |
| `identity.fingerprints` | 方法論身分證據 | **skill 載入偵測**——marker regex 本體就是 skill 名模式（FACT `argus/profiles/superpowers.py:74` `MARKER_PATTERN='superpowers:[A-Za-z0-9][A-Za-z0-9._-]*'`）；此層指紋「證明的命題＝證據力」（載入），無越權推論（研究書 §6） | **保留＋語義重標**；roster 隨 B.1 凍結（不再新增 profile 的 identity 行） |
| `grammar`（contract_paths/lines/scripts/claims/checks） | 方法論觀測傳感器 | **steps/artifacts/verification 的直接傳感器表**＋新增 `sequences` 槽（§B.5） | **保留，升級為核心** |
| `workflow`（phases/phase_order/skill_steps） | methodology rail | phase rail→skill-family rail；`SKILL_STEPS` 43 行（FACT `argus/profiles/superpowers.py:130-139`，52/52 verbatim MATCH 註記在同段 cite）＝**declared steps 的註冊態**；stage-direct 4 檔如實無項（`:375-378`） | **保留**；長期被 generic extractor 的 run-time 抽取取代註冊表（降為 override 面，研究書 §9 SIMPLIFY 行，P2） |
| `conformance`（pins/counterexamples） | 移植回歸釘 | **deviation 偵測的 TCK 骨架**（每語法行↔每 pin） | **保留，受眾變大** |
| `gating`（observation_gate） | 身分閘為主（§15 identity_scoped） | **反轉預設**：skill 面全走 `grammar_scoped`（§18，FACT `contracts/semantic-pipeline.md:515-557`）；`identity_scoped` 只剩 methodology 遺留欄 | **保留，反轉預設**（代碼面＝E-3 剩餘價值，併入 P1-刀 2） |

### B.3 hermes_kanban profile——**改分類**：methodology → contract-vocabulary（Q-P8；本刀核心過帳設計）

- 現況（FACT）：`argus/profiles/hermes_kanban.py:1-54` 六段齊、`gating:
  identity_scoped`（:52-53 自述）；經 registry 第六切片**已註冊**
  （`argus.backend.runtimes_registry` module-tail，§20 built-in carrier
  law `contracts/semantic-pipeline.md:660-666`；探針 P5b：
  `PROFILES == ['hermes-kanban','superpowers']`）；但 **not surfaced**：
  無 `hermes-kanban_*` wire 鍵、身分面 `not_observed`
  （`contracts/semantic-pipeline.md:800-803`；欠帳選項 (a)(b)(c) :792-799）。
- 裁決前世界：K2 計畫＝找一把「合法橋刀」把 kanban 指紋餵進身分平面，
  並要動 owner-frozen 對稱套件名冊釘（§21.3 trial patch 實測 2 RED 後回退，
  `contracts/semantic-pipeline.md:783-790`）。
- 裁決後：**九態不是方法論身分，是工作契約詞表**。Q-P8 逐字＋研究書 §7
  （kanban 無真實語料，host DB 0 rows）意味著：
  1. §21 詞表條文的**法律身份換冊**：§21 位元組級不動（additive-only 慣例），
     由**新append §22**（skill 執行法，P1-刀 1/2 的契約刀）第一節載過帳句：
     「§21 九態詞表自 12/08 起為 **contract-vocabulary**（kanban 契約的
     狀態詞表，供該契約的 deviation 求值引用），不再是 methodology
     resolution 的候選值域；§21.3 S1-K1 identity-feed 欠帳經 Q-P8 重分類
     **除帳**，K2 橋刀取消」（PROPOSAL——§21.2/21.3 文字照留為歷史記錄，
     以「recorded as superseded, not edited away」同款紀律，先例
     `contracts/semantic-pipeline.md:741-743`）。
  2. profile 本體**下架**（`unregister('hermes-kanban')` 路徑＝既有 withdraw
     定律，同物體比對＋誠實 warn，FACT `contracts/semantic-pipeline.md:668-673`；
     資料列原封留檔供 contract-vocab 重註冊）。九態若日後要餵 deviation，
     以**新 kind 的 contract 註冊面**（六段照用，`meta.labels` 標
     `contract-vocabulary`，gating 強制 `grammar_scoped`）重登記——
     這是「改分類」的機械形態：同一份資料，换一个法律門進入。
  3. ROADMAP v0.0.11「Kanban UI/board 視圖」scope 項（`docs/ROADMAP.md:346`）
     重歸檔為 kanban-contract 的執行視圖（Phase-2，待 host 使用數據——
     研究書 §7 誠實缺口 4 同判）。
- 回滾點：過帳前後皆可逆——下架＝一次 unregister（可重註冊）；若 owner
  收回 Q-P8，重新點燃的是 K2 橋刀（§21.3 三選項仍是現成菜单）。
  **遷移最廉價窗口＝現在（registered-not-surfaced 態，零消費者）**。

### B.4 19-runner 表與 checks——保留（verification 主力）

FACT `argus/check_grammars.py:159-163`（7 starter＋12 M8 cite-verified＝
registry total 19）。新定位下 `verification_result` 物件（研究書 §3.2 表行
4）的探測器就是這張表＋occurrence 三層律（`argus/steps.py:340-355`）。
**新增一個法律角色（PROPOSAL §C.2）**：checks 表同時是 deviation Missing/
Unverified 判定的**硬偵測手段清單**（hard-detectability inventory）——
宣告步驟綁定的 check 若無任何 runner 行覆蓋→永不得判偏差，歸 not_observed。
零擴充壓力：runner 表繼續按 M8 cite 法加行（這属 verification 面，不受
B.1 methodology 凍結約束——凍結的是**身分載體 roster**，不是傳感器表）。

### B.5 E-1 sequences 語法——**關鍵判定：保留設計、重排排程、換客戶**

- 裁決前世界：E-1 是「方法論承載測試」——P-092 零產物方法論（純 TDD）的
  可觀測路徑（`docs/ROADMAP.md:320`；REV1 `2026-12-08-argus-v0011-tdd-revision.md` §0 行 E-1：
  「把已運轉的律外部化為宣告式通用語法」）。
- 裁決後：sequences 語法＝**Out of Order（及部分 Modified）偏差的直接實作者**。
  逐槽對映（PROPOSAL，全部槽形取自 rev2/rev3 已裁契約文字）：

  | E-1 槽 | 新定位角色 | 法源 |
  |---|---|---|
  | `before/after` predicate 全序求值 | 步驟觀測的順序事實源 | rev2 §2-§3（`2026-12-08-argus-v0011-e1-sequences.md:113-209`） |
  | `between: {require}` 不滿足→**發列降解**（complete=false、strength 封頂 inferred） | 「未觀察≠未執行」在序列層的**現成編碼器**——降解宣稱不滅宣稱 | rev2 §3.4 表 `:321-326`；legacy 先例 `steps.py:1140-1149` |
  | `between: {forbid}` 命中→**零列（宣稱作偽）** | Modified/越序作偽的正向偵測 | rev2 `:326` |
  | occurrence 域（verdict×command×check） | Unverified 判定的「偵測跑了沒有」探針 | rev2 §2.1 `:127-144` |
  | `associate` 強度階梯＋rev3 binding/association 拆欄 | deviation `strength` 欄直接沿用（confirmed 永不可達 association 面——rev3 §2） | rev3 §2（`2026-12-08-argus-v0011-e1-sequences-rev3.md:72`） |
- **設計文檔本身沿用、實作排程重排**：E-1 從「TDD 刀群附屬」升為
  Phase-1 刀 3（deviation 引擎），其「第四方法論證明」功能（D1-D4 四域
  宣告）降為回歸測試面。**X7（超集投影 vs b_scope）自此緊急**——實作刀
  開工前 owner 必裁（rev3 §7 只給了對比表：`:381-391`）。
- 舊 tdd wire 欄（`contracts/argus.openapi.yaml:1512-1541` 面）＝同一引擎
  輸出在 per-group max-seq 投影下的像，詞彙經 alias map 凍結（rev3 裁決[2]）
  ——新定位下它是一個**遺留觀測欄**，不是身分欄（E-2 收緊三態法的原判定
  「三者全成立身分仍不成立」正好是 pivot 的論據，REV1 §0 行 E-2）。

### B.6 TDD profile/鏈律——保留為「觀察面驗證序列」，身分宣稱永久撤牌

研究書 §1.1(a) 已裁：TDD 身分**法律上無解**（marker-less、語法≠身分）。
新定位下 RED→GREEN 語料的歸宿（PROPOSAL）：
- `steps.py:1108-1160` 鏈律 → 併入 §B.5 引擎為內建列 `fix-chain-builtin`
  （rev2 §4.1 D1 已給行形 `:359-374`）——**機構保留**。
- §18 規範例 `check_sequences`（「同命令先敗後勝＝序列陳述，永不 TDD 服從
  宣稱」，FACT `contracts/semantic-pipeline.md:559-569`）→ 升格為 TDD 在
  新定位下的**唯一正面呈現**：一組觀察到的驗證序列，屬 Tracked/Verified
  平面，屬 deviation 引擎的 D1 域。
- `test-driven-development` skill（stage-direct 4 檔之一，
  `profiles/superpowers.py:375-378`）→ deviation 对它降到 artifact/check
  粒度（不杜撰步驟，現狀法律已同）。X1 釘書（pytest 四張事件表
  `tests/test_v0071_verification.py:257-335`＋golden 面全 cycle=none 探針 E）
  原樣保留為回歸釘。
- 判定：**保留（去身分化）**——去留表見 §D.2 E-2 行。

### B.7 三平面憲法（identity/observation/inference）——保留；Q-P7 三態直接挂靠

ADR-0006 三平面法不動（FACT `docs/adr/0006:29-51`）。Q-P7 的
Declared/Detected/Verified **不是新平面**，是平面在 skill 粒度上的投影欄：
`Declared`＝身分平面 declared 載體在 skill 座標系的延伸（§C.3 通道）；
`Detected`＝觀測平面的載入偵測（指紋∪declared）；`Verified`＝驗證面
（checks×verdict）。推論平面照樣永久關門。一行數據能不能上屏/能不能改
`methodology` 的裁線一句話（ADR-0006:48-51）逐字沿用——只是主語從
「方法論欄」扩為「skill 三態欄」：**三態各住各欄，永不互推**（§C.3 共存律）。

### B.8 四態 recognition label（§10）——保留不動

`recognized / insufficient-evidence / unrecognized / unknown`
（FACT `contracts/semantic-pipeline.md:153-185`）是 **run 級觀測完整性**欄，
與 Q-P7 三態（capability 級）**正交**；新定位不改其判據一字——它本來就是
「觀測完整度」而非「方法論宣稱」。arm 不對稱登記（builder-check #7，
`:172-178`）照留。唯一加註（PROPOSAL，docs 級）：`unrecognized` 措辭在
skill 定位下更不可能誤導——欄義早已是「未觀察到已登記方法論之決定性證據」，
與「skill 有沒有被執行」無涉。

### B.9 events/storage/SSE/query/web——保留零改（研究書 §9 行 1-2 沿裁）

9 kind 零新增（skill 載入已住 tool_call/tool_result）；SSE/query 面原樣；
`SuperpowersWorkflow.tsx` rail **DEMOTE** 為 Legacy 摺疊面板（純前端，
P1-刀 4 副帶）；RunDetail 新增 Step Timeline＋Deviation 區塊（additive）。

---

## §C 資料契約遷移（全部 PROPOSAL，套用屬各刀契約 append）

### C.1 deviation 物件 schema

```json
deviation = {"skill_id": "<string>",
             "kind": "Missing|Skipped|Out of Order|Modified|Unverified",
             "contract_ref_row": "<declared_step_id | check_ref | sequence_rule_id>",
             "observed_evidence": [{"event_id": "<uuid7>", "seq": <int>, "raw_ref": "raw://…"}],
             "strength": "confirmed|inferred",
             "not_observed_context": "<optional: 邻近觀察描述，永不含負面判定字樣>"}
```

- 承載：RunDetail **optional read key** `deviations[]`（Q-P4「可選契約欄」）。
  **缺席律（鐵律 2 直系）**：run 無 skill_def（未偵測到載入∧未 declared）→
  欄整個不出現——非 null、非空陣列。研究書 §2 非目標 6 逐字成文。
- 五型錄與研究書 §3.2 舊五名（step-absent/out-of-order/artifact-missing/
  verification-missing/claim-conflict）的**映射**（owner 名詞為準）：

  | Q-P4 型錄 | 觀察成立條件（**全部正面觀測為前提**） | 舊名归宿 | 機構（已建/在途） |
  |---|---|---|---|
  | **Out of Order** | 两端皆被觀察，seq 序違反契約宣告順序（E-1 rule 列或 phase_order rank） | step-out-of-order | `order_notes` §17 `:458-463`＋E-1 between（§B.5）——**唯一純觀察驱动型录，無需四條件律** |
  | **Modified** | 步驟被觀察 ∧ 落地實據與契約宣稱形態衝突（claim×ledger 雙軌相左＝conflict law 的偏差化） | claim-conflict | 4A 雙軌律（FACT `argus/evidence_grammar.py:165` 起 LEDGER_LINES＋research §1.1(c)）；E-1 forbid-作偽律 |
  | **Skipped** | 契约宣告有序步驟 B ∧ 後序步驟 C 已被觀察（流經 B 而過）∧ B 硬偵測存在 ∧ 全掃描無 B 命中 | step-absent（中段形） | E-1 require-miss 降解律的一般形 |
  | **Missing** | **§C.2 四條件律全成立**（見下） | step-absent（完結形）∪ artifact-missing | §15 三層律×checks 表 |
  | **Unverified** | 步驟/產物被觀察 ∧ 契約宣告驗收標準 ∧ 該標準有 runner 覆蓋 ∧ 完結掃描內無該 check 的有答覆 occurrence | verification-missing | occurrence 表 `steps.py:1061-1068`×19-runner 表 |

- 「未觀察到≠未執行」的**編碼**：`not_observed` **不是第六種 deviation**——
  它是 `step_observation.state` 的值（研究書 §3.2 step_observation 行：
  `observed|claimed|absent` 中 absent 只允許由四條件律支撐時才升級為
  Missing，否則渲染成 state=not_observed，措辭「未觀察到」，§11 措辭鐵律
  `:222-224` 同款）。deviations[] 內**永不出現** not_observed 型錄。

### C.2 Missing 判定四條件律（本設計最難一點，正面處理）

**律**：宣告步驟 S 判 `Missing`，當且僅當下列四項**同時**被觀察到：

| # | 條件 | 偵測法（全是既有事實流載體） | 不成立時 |
|---|---|---|---|
| M1 | 契約宣稱 S 存在 | skill_def.declared_steps（載入事件×sha-pin 版，§C.3）或註冊轉錄表（僅当 run 載體 sha == 註冊轉錄出處，否則以 run-load 版為準） | 無 deviation（連座標系都沒有） |
| M2 | run 有**完結證據**且完結宣稱涵蓋 S | `run_status.status == done`（§11 折叠律 `:217-221`：done 需 completion evidence，`runtimes/hermes.py:470` 同調）∪ landed `Task N: complete` ledger 行（§15 mechanical 層） | `not_observed`＋「run 未見完結」註記——**failed/interrupted run 永不判 Missing**（步驟可能只是還沒輪到；中斷不是「跳過」的證據） |
| M3 | S 有**硬偵測手段** | S 的 evidence class 映射到 ≥1 註冊語法行（grammar rows `evidence:[tool-call, artifact,…]` 欄，FACT `profiles/superpowers.py:141-198`）或 ≥1 runner 行（B.4） | `not_observed`＋「無偵測器」註記（如 stage-direct 4 檔的步驟粒度） |
| M4 | 偵測**跑了**且零命中 | 全掃描完成：S 的潛在載體事件存在於掃描域內且非退化——無 orphan-canonical 跳過（§11 `:225-228`）、無位元組型 raw 遮蔽（F-T2-R2 `:227`）、無 command 衍生失败（E-1 退化表 rev2 §3.6 `:341-351`）命中 S 的載體 | `unknown-coverage`→渲染 `not_observed`＋「偵測覆蓋不全」——**查無≠未做** |

**鐵律印證**：Q-P4 逐字「未觀察到≠未執行」；ADR-0002 不猜測鐵律；§11
「`unobserved` 是顯示態不是狀態態」。四條件缺一即不發 Missing 列——這條律
使 Missing 從「 weakest 型錄」變成**有正面觀察結構的型錄**（M2/M4 本身就是
觀察到的判斷，符合「偏離必須有載體」的研究書 §2 精神）。
**負控制釘**（§F）：逐一破壞 M1..M4 的四條語料腿，全部只准出 not_observed。

### C.3 skill_def 與 sha-pin（Q-P3 路徑）；declared 通道（Q-P7）

- **載體**：`tool_call{name:"skill_view", args:{name:<skill_id>}}` ↔
  `tool_result` 事件對；golden 原生形態 FACT（research §5.2 行 1：
  `evts-v0081-famA-00.json` seq1-3；本刀探針 P4：14 檔 golden evts 含
  skill_view）。**零新 event kind、零檔案系統讀取**（Q-P3 逐字：不讀 agent fs）。
- **sha-pin**：`content_sha256` 必取 **tool_result 的 raw 全文**——canonical
  側承載**不足**：live 臂 excerpt 截斷 200/400 字元（FACT
  `collector/mapper.py:12,14`），歷史臂 args excerpt 500 字元律同病（§4
  Full-Text 法已判 excerpt 為誤判源，FACT `contracts/semantic-pipeline.md:60-68`）。
  修正形態＝**既有 raw:// 指針法的原樣沿用**，非「excerpt 截斷律的例外」：
  `source.raw_ref = raw://<dataset_id>/<event_id>` 一跳直達、raw payload
  「永不重寫、永不縮寫」（FACT `contracts/storage-policy.md:12,17`）——
  sha 在 raw 面算，canonical 面只存 event_id；這是 §4 對 fingerprint 已採
  同款紀律的鏡像推廣。**UNVERIFIED 前置**（research §5.3 缺口 1）：
  collector 對 skill_view result 是否落 raw 全文——**P1-刀 1 第一條探針**，
  若否，屬 collector additive 載體修復（不違反 Q-P3——事件流直達語義不變）。
- **steps 抽取**：registered skill→`SKILL_STEPS` 43 行查表（轉錄法源）；
  未註冊 skill→編號標題解析器（P1-刀 4）。sha ≠ 註冊轉錄出處 →
  declared_steps 以 **run-load 全文重解析**為準＋「契約版≠註冊版」如實標註
  （版本漂移是觀測事實，不是偏差型錄）。
- **declared 通道（跨 runtime）**：無載入事件的 runtime（Claude Code 內嵌
  system-prompt 假說，research §1.2(2)＋§5.3 缺口 4＝UNVERIFIED）以
  `$ARGUS_DATA/declared.toml` 新增 `[skill]` 段落宣告（PROPOSAL）：
  `"<dataset_id>" = ["<skill_id>", …]`，值為 **skill 名**非方法論名——
  §5 通道形態（段＋dataset 優先序＋缺檔＝空集合＋`config://declared` 證據
  條目）逐字沿用；此為 Q-P7「declared 通道」的契約化，**永不**產生
  step 實例（§11 「declared 型證據不構成 step」律 `:215-216` 鏡像：
  declared skill 只定契約存在，不定步驟發生）。

### C.4 Declared/Detected/Verified ↔ 既有 label 體系映射（永不同欄共存律）

| Q-P7 態 | 住哪一欄（新欄全 additive） | 值域 | 決定性來源 | **永不**由何推得 |
|---|---|---|---|---|
| Declared | `skill_contracts[].declared_via`（`config://declared`） | present/absent | §5 通道∪C.3 [skill] 段 | Detected（宣告≠載入） |
| Detected | `skill_contracts[].detected_via` | `event`/`not_observed` | skill_view 事件對×marker | Verified（載入≠執行，ADR-0006 Alternatives `:76-79` 的原命題） |
| Verified | `deviations[]` 缺席∧checks/occurrence 全綠列 | 逐 check 三態 `passed/failed/not_observed` | 三層律 `steps.py:340-355` | Tracked 總和（綠≠步驟全發生） |
| （遺留）methodology 欄＋四態 recognition | 原欄原位（B.1/B.8） | 凍結值域 | fingerprint∪declared | 三態任何一態（**身分辨論永不餵偏差、偏差永不餵身分**——§18 紅線 `:533-539` 原樣） |

規則成文（PROPOSAL）：①三態各為獨立欄，同屏三欄並列渲染（裁決 5 措辭律
skill 粒度延伸）；②任何一欄的值**不得**由他欄在 derive 碼內計算（源碼掃描
釘選，`_evidence_view` 單點法 `:637-648` 同款紀律）；③研究書 §6 塌縮禁令
三例（detected-without-tracked / tracked-without-verified /
verification 全綠但無 contract→永不發 deviation）入契約文字。

### C.5 methodology 欄凍結的 wire 表示（additive 凍結法，openapi 不動）

欄**存續原義**（ADR-0003 開放字串、§3 值域語義零變動）；凍結體現在
**註冊面不收新值**＋契约 append 一句（PROPOSAL）：「自 2026-12-08 起
`methodology` 為 frozen annotation plane：已註冊值域 {superpowers,
hermes-kanban→§22 除帳後只剩 superpowers, unrecognized(∪宣告值)} 不變；
本欄語義永不作服從性宣稱」。openapi 零 diff（加欄不升 major 慣例反向也
成立：**不動欄免 renegotiation**）；capabilities 不表徵凍結（凍結是產品
宣稱不是協議能力）。

---

## §D Roadmap 遷移

### D.1 v0.0.11 節重寫草案（PROPOSAL——供 controller 結算刀套用；現行節 `docs/ROADMAP.md:343-348` 全文由新節取代，舊文以「Superseded 鏈」慣例記錄不改寫）

> ### v0.0.11 — Skill Execution Observability Phase-1（owner 12/08 八裁決，pivot 遷移刀群）
> - **Superseded 鏈**：本節取代「v0.0.11＝Hermes Kanban Methodology」（12/07 節——原文不改寫，以此節為準）。kanban 九態經 Q-P8 重分類為 contract-vocabulary（§22 append＋profile 除帳，design 刀 `2026-12-08-argus-pivot-migration.md` §B.3）；K2 橋刀取消，S1-K1 欠帳除帳。
> - **範圍＝Phase-1 四刀**（Q-P5；每刀 1-2 日紀律）：
>   **P1-刀1 skill_def 面**：skill_view 事件對抽取＋raw sha-pin＋`skill_contracts` optional read key＋[skill] declared 段＋collector raw 載體探針（C.3 UNVERIFIED 若中→additive 修復併本刀）。閘＝44/44 中無 skill 載體腿零動、famA/famC 腿 RE-PIN 表落檔（§E.2）。依賴＝無。
>   **P1-刀2 deviations 引擎**：declared×observed diff＋§C.2 四條件律＋`deviations[]` wire key＋§18 grammar_scoped 代碼閘（E-3 併入）。閘＝§F TC-1..4＋四條件負控制。依賴＝刀1。
>   **P1-刀3 sequences 引擎**（E-1 rev3 實作、**X7 先裁**）：`sequences` 槽＋規則求值器＋tdd 欄＝投影像（alias map 凍結）＋Out-of-Order/Modified/Skipped 型錄接引擎。閘＝rev2/rev3 自檢 12/12＋X1 雙面釘（golden cycle=none＋pytest 四表）。依賴＝刀2。
>   **P1-刀4 generic skill extractor＋Legacy rail 降格**（Q-P6 期末驗收）：frontmatter/編號標題解析器、零註冊可觀察端到端腿；前端 methodology rail→Legacy 摺疊。閘＝skill_manage 自建 skill 全鏈路＋對稱套件原結果。依賴＝刀1-3。
> - **紅線沿用**：events/storage/collector/normalizer 零 diff（刀1 探針若中除外的 additive 修復須單獨登記）；推論平面永久關門；kanban host DB 不直連律原樣。

### D.2 已裁設計去留表（E-1/E-2/E-3 × 本刀）

| 資產 | 裁決前用途 | 新定位去向 | 判定 |
|---|---|---|---|
| E-1 rev2/rev3 全語法＋12/12 自檢 | TDD 承載測試／第四方法論證明 | deviation Out-of-Order/Skipped/Modified 引擎（§B.5）；四域宣告降為回歸測試面 | **設計沿用、排程升格** |
| E-2 三態閘（declared 收緊法） | 方法論身分三條件閘 | Q-P7/C.3 declared 通道的**反例法源**（三態全成立身分仍不成立→正證明 declared 只能住在 skill 面不能住身分面） | **改分類**（法律文字轉入 §22） |
| E-3 grammar_scoped wire 分支 | 「觀測不需身分上屏」的剩餘代碼欠帳 | skill 面預設閘（B.2 gating 反轉）——**即 P1-刀2 的一部分** | **保留、併刀** |
| TDD 修訂刀 RED→GREEN 語料＋X1 釘 | tdd 欄回歸 | 觀察面驗證序列（§B.6）；釘書原樣 | **保留（去身分化）** |
| K1 kanban profile＋§21 詞表＋K2 菜單 | 第二方法論 | contract-vocabulary（§B.3） | **改分類** |
| P-091（unrecognized run 觀測欄拓寬） | identity-bridge 欠帳 | pivot 後自動降級（research §9 RECLASSIFY 行：skill detection 不需要 methodology 橋） | **除帳（owner 背書 Q-P1 即含）** |

### D.3 v1.0.0 criteria 凍結標注草案（PROPOSAL，`docs/ROADMAP.md:352` 句內加註，不改既有詞）

「**Runtime/Methodology 擴充接縫經測試證明**」後追加括注：「（12/08 pivot：
Methodology 辨識面凍結＝Q-P2；接縫證明改由 **Skill 載體面**（generic
extractor 零註冊腿）＋fakeflow/fake-runtime 對稱套件（原結果保持）繼續
背書；多方法論收錄競賽退場）」。v0.0.10.x 及其前歷史章節**零觸碰**。

---

## §E 遷移序與回滾點

### E.1 序（每步獨立可停駐、停駐不破約——ADR-0006 Consequences 慣例 `:86-88`）

1. **本刀**（docs-only）→ owner 審。零 runtime 狀態變動，回滾＝git revert。
2. **過帳刀（controller）**：ROADMAP D.1 重寫＋vault 結算＋`§22` 契約 append
   設計入冊（文字即 D.1/D.2 定稿物）。回滾＝revert；kanban unregister 尚未
   發生（純文件）。
3. **P1-刀1..4**：各自 commit，依賴鏈見 D.1。每刀回滾＝revert 該刀＝
   additive key 從 wire 消失（消費者容忍缺席是既有契約 §7/鐵律 2），
   金標準腿依 E.2 對應表逐腿還原。
4. **kanban profile 下架**：併入過帳刀後的**第一把代碼刀**（unregister
   一行＋§21.3 除帳註記）；回滾＝重 register（freeze 定律保證行資料單源
   仍在檔）。

### E.2 金標準 re-pin 計畫（新定位下）

- **deviation 缺席律護航**：無 skill_def 之 run→`deviations[]`、
  `skill_contracts[]` 欄整個不出現→既有 **44/44 腿中凡無 skill_view 載體者
  永遠位元組零動**（探針 P4 全盤：44 腿對應 run 中 famA/famC 系含載體）。
- **含 skill_view 載體的腿**（famA/famC 面）：刀1 起老實新增鍵→**一次預謀
  RE-PIN**（先例＝K1-fix1 aggregate 重釘＋ROADMAP v0.0.11 紅線「contracts
  additive＋RE-PIN」`docs/ROADMAP.md:348`）；驗收物＝逐腿 diff 表
  （舊 sha256→新 sha256，僅增鍵、舊鍵零漂移之逐欄斷言）存
  `docs/evidence/v011-migration/repin/`（刀1 產出）。
- 指紋通道路徑（interpretation aggregate）因 roster 凍結**永不再 re-pin**。

---

## §F 測試矩陣（三能力不坍潰釘＋型錄正反控制）

| # | 腿 | 構造 | 斷言（坍潰即紅） |
|---|---|---|---|
| TC-1 | detected-without-tracked | skill_view 載入腿＋零步驟語法命中事件流 | Detected=event；steps 全 not_observed；`deviations` 缺席或僅四條件律腿（M2 缺→not_observed）——**永無「未執行」字樣** |
| TC-2 | tracked-without-verified | 步驟語法命中＋declared check 無 occurrence 行（run done） | Unverified 列**允許且僅允許**在 M2..M4 全成立時；否則 not_observed |
| TC-3 | declared≠detected | declared [skill] 有 X∧流內無 skill_view X 事件 | declared_via present、detected_via not_observed 並列出屏；step 實例零發（C.3 declared 不構成 step 律） |
| TC-4 | detected≠methodology | 載入事件∧身分面零 fingerprint 命中（純 generic skill） | `methodology=unrecognized` ∧ skill_contracts 正常渲染——B.7「永不同欄」的端到端腿 |
| TC-5a..e | 五型錄正控制 | 每型錄一條構造語料（Out of Order＝E-1 序違反腿；Modified＝claim×ledger 相左腿；Skipped＝中段越過腿；Missing＝四條件全腿；Unverified＝TC-2 腿） | 各恰發一列，kind 正確 |
| TC-5n | 五型錄負控制 | 每型錄同構語料抽掉其**唯一正向觀察**（如缺 M2 的 not_observed 腿、缺 M4 的 orphan 腿、Out of Order 两端未齊腿） | deviations 零列（非降級列）＋not_observed 措辭——「條件不成立→無列」與 E-1 負控制矩陣（rev2 [4]）同軸 |
| TC-6 | 跨 runtime declared 腿 | fakeflow 事件體＋declared [skill] 段 | skill 面三態渲染∧身分面 unrecognized∧對稱套件原結果（凍結不加碼） |
| TC-7 | 重放確定性 | 全腿 shuffled-input 臂 | byte-identical（§16/§17 builder-check #6 同款釘） |
| TC-8 | 回歸鎖 | 44 腿（無載體腿零動）＋對稱 14＋全盤 1235+1 | 原結果保持（基線 FACT `docs/evidence/v011-e1-seq/baseline.txt` 序號續用） |

## §G 未決問題（本刀無法自決者）

1. **X7 實作前必裁**（E-1 超集投影 vs `b_scope` 鍵；rev3 §7 對比表）——pivot
   把它的截止日從「TDD 刀群前」提前到「P1-刀3 前」。
2. **famA/famC 腿 RE-PIN 批准**（E.2）：另一選択肢＝`skill_contracts` 掛
   capabilities 協商延後顯形——本研究不建議（會把產品核心宣稱藏在自己的
   golden 語料之外）。
3. **kanban 下架 vs 靜默保留註冊**：本刀建議下架（§B.3）；若 owner 要留
   inert 註冊態，K2 橋刀永懸，欠帳不除。
4. **`[skill]` declared 段的段形**（C.3）：dataset 鍵直列 vs run 級細分——
   §5 先例只有 dataset/runtime 二粒度，細分無載體證據。
5. **定位句（ROADMAP:10）換裝時點**：過帳刀即換，或 P1-刀4 期末驗收才換
   （先射箭後立靶之辯；本刀建議**期末換**，一句版先行掛 docs）。

無其他自決不了的事項。

---

## 附：本刀 diff 名冊（全 docs）

| 檔 | 動作 |
|---|---|
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration.md` | 新增（本檔） |
| `docs/evidence/v011-migration/probes.txt` | 新增（探針 P1-P6 實跑轉錄） |
| `docs/evidence/v011-migration/argus-pivot-migration-exec.pdf` | 新增（執行摘要 PDF） |
| `docs/ROADMAP.md`、`contracts/*`、`argus/**`、`web/**`、`docs/evidence/v011-positioning/*` | **零觸碰** |

— 本刀：DESIGN ONLY；開檔即結，registers（ROADMAP/vault）由 controller 於
owner 審畢本設計後結算。
