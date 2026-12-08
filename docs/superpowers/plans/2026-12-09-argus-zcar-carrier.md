# Argus v0.11 Z-CAR — 全文載體修正案技術評估刀（DESIGN ONLY，2026-12-09）

> 性質＝技術方案評估刀：零產品代碼、零 contracts/、零 web、零 OpenAPI。
> 產物＝本檔＋`docs/evidence/v011-zcar/`（探針＋實跑輸出＋盤面普查）。
> 觸發＝F-A1-R1 序約束（Z-R 翻旗不得先於 Z-CAR）與帳 A1/SF-A1-1 登記
> （`2026-12-07-argus-v0011-ledger.md` §A1：「live 臂全文載體修正案＝未來
> Z-CAR 刀提案」）。本刀只裁「修正案採哪條路」，實裝屬後續 Z-CAR-IMPL 刀。

tip 基線＝`c1cd0d6`（branch v0.0.10，clean）。探針＝
`carrier_probe.py`（全綠 exit 0，輸出 `carrier_probe_output.txt`）＋
`board_face_census.txt`。

---

## §1 現況回查（FACT，逐條 file:line＋探針佐證）

### 1.1 400 截斷住在哪裡 — **寫入端選擇，不是 schema 限制，不是儲存設計**

| 面 | 事實 | 出處 |
|---|---|---|
| live 臂 mapper | `post_tool_call` 的 `result` 在**發出前**即被 `TOOL_RESULT_CAP=400` 截斷；完整文字在 emit 時曾「在手」（同檔 :223-228 artifact 支線已享 RAW 全量豁免先例） | collector/mapper.py:75, :236-246 |
| helper 同一物件 | mapper `_excerpt` **is** normalizer `_excerpt`（同一函數物件，雙臂對稱由構造保證）；`_excerpt = _norm(text)[:limit]`，`_norm` 空白摺疊（無損性另有暗帳，見 §4.3） | collector/mapper.py:66-68；argus/runtimes/hermes.py:228-235；探針 LEG 6 綠 |
| history 臂 normalizer | `role_tool` 分支：`text_excerpt = _excerpt(content, 400)`，但 raw twin＝來源列 verbatim（含全 `content`） | argus/backend/normalizers/hermes.py:93, :387-395 |
| **事件 schema** | `ToolResultPayload.text_excerpt` ＝ plain string，**無 maxLength**；`CanonicalEvent.from_dict` 閉集欄位組 `{name, ok, text_excerpt}` 亦無長度律 | contracts/argus.openapi.yaml:555-556；argus/events.py:83 |
| **儲存** | raw 表 `payload TEXT`（SQLite，無行長上限）；唯一數字閘＝批次 wire 4 MB（`MAX_BODY_BYTES`） | argus/backend/storage.py:130-138；argus/backend/ingest.py:84 |
| 探針實證 | 3,646 字元 `text_excerpt` 經真 HTTP 門 **200 accepted**，canonical＋raw 兩面皆全量保留 → 400 純為**寫家手筆** | carrier_probe LEG 3(d) 綠 |

**判定＝world-cheapest 的前提「兩臂寫同一 store」不成立於 live 臂**：
door 對 HTTP 列的 raw twin 定義＝「所收到的事件本體」
（ingest.py:253-256 `payload: ev`），而收到的事件已被寫家截斷——截斷
發生在**進門之前**。importer 臂寫 verbatim 源列（含全文）進同一 raw 表
（importer.py:155-178 → ingest `_raw_twins` 支 :253）。同一張表、
兩種忠度，差異只在 twin 的**取材點**。

### 1.2 skill_def raw-hop 解析與 sha 計算

* sha 只對 raw 面計算（§1 律：never over canonical excerpts 之「二手」
  ——但它讀的就是 twin 裡那張臉）：`_load_row` →
  `result_text_from_raw_text(twin)` → `sha256(face)`。
  argus/skill_def.py:190-201。
* twin 形判別＝結構式（canonical 形 → `payload.text_excerpt`；
  native 形 → `content`），零詞彙查詢：skill_def.py:110-133。
* 降介面：**載體缺席**（結果列未至／twin 無文字面）→ 列上無
  `contract_sha256` 鍵＝誠實缺席（skill_def.py:189-194；
  windows.py:86-90）；**載體截斷**→ **無任何標記面**——sha 看著
  和全文 pin 同形（A1-REVIEW 已判：「列上無截斷標記欄」；探針
  LEG 1 以 7626a0ba… ≠ 2befe7fc… 實證其存在）。
* 模組 docstring 已如實登記本欠帳與 F-A1-R1 序：skill_def.py:20-30。

### 1.3 windows / deviations 消費

* 每載入一窗、窗綁自己那次 load 的 sha（`contract(sha(L_k))`）：
  windows.py:78-118；per-sha parse cache＋**retro-eval guard**
  （raw 面 hash ≠ pin → 該窗降解 None，永不拿現檔追判 v1 窗）：
  windows.py:162-202。
* 閘 2（載體可用性探針）＝`any(w.contract_sha)`（結構式、逐 run、
  零 config）：deviations.py:141-147；F-A1-R1 序宣示：
  deviations.py:55-60。
* query.py 雙閘mount＝`_skill_rows and SKILL_CONTRACTS_WIRE`
  （非空載體列 ∧ 旗標）：argus/backend/query.py:1266-1270。
  **探針真值條件現況**：live 臂 run 有 skill_view 配對 → 探針即
  True——它驗「有 pin」，不驗「pin 是全文」；此即 Z-CAR 必須先行
  的機械理由。

### 1.4 events.py 閉集欄位與「全文載體」需滿足的律

* 全文載體要過的律＝ storage-policy §1：`raw_id =
  raw://<dataset_id>/<event_id>`、canonical↔raw 同 UUID 一一配對、
  `payload` ＝**來源原樣位元組/JSON，永不重寫、永不縮寫——
  canonical 裡的 excerpt/截斷只存在於 canonical 側**；
  semantic-pipeline §4 判測全文律：fingerprint 匹配 MUST 能經
  raw:// 一跳取得完整文字、MUST NOT 只依賴截斷 excerpt、raw 側
  MUST NOT 有任何承載於 canonical excerpt 的替代判測捷徑。
  contracts/storage-policy.md:10-18；contracts/semantic-pipeline.md:61-68。
* live 臂現狀在**字面上**不違 §1（wire 進來的位元組確實 verbatim
  入庫），違的是 §4 的**本旨**（全文已於wire 之前蒸發）＋F-A1-R1
  登記的誠實降級。任何修正案若把「加長 text_excerpt」塞進 canonical
  欄位，§1「截斷只存在於 canonical 側」句需同步 re-word（列
  RE-PIN/條文 amend register）。

### 1.5 雙臂持久態實跑（探針 LEG 1/2，直接讀 SQLite）

| 面 | live 臂 | history 臂 |
|---|---|---|
| canonical text_excerpt | 400 | 400 |
| raw twin 文字面長度 | **400**（twin≡received event，實證 `twin == ev`） | **3,598**（native `content` 全量） |
| skill_def sha | 7626a0ba…（＝截斷臉 sha） | 2befe7fc… ＝ sha256(全文) ✓ |

OBS-Z1（普查副產）：conftest 家園builder 的 tool 列 ts=None 使
history 臂 seq 序把 result 排在 call 前 → name-FIFO 配對落空（載體
誠實缺席面）。真 state.db 有 ts，非管線缺陷；探針已改顯式 ts 腿。

---

## §2 需求（owner brief 逐字對齊）

live 臂的 skill 載入須取得**完整 SKILL.md**，內容**原樣保留**，
SHA-256 pin 為**全文 sha**（非截斷視圖之 sha）。
可偵測降解（截斷/缺席）必須仍是可偵測的誠實態；非 skill_view 的一切
行為零變動；LLM 全面禁用（規則保持機械）。

---

## §3 方案比較（僅存活選項入表；structurally-violating 者就地處決＋法源）

### 4 路 dataflow（現況＋三修正形）

```
現況（live 臂欠帳形）：
  hook result (3.6KB 在手)
     └─ mapper._excerpt(…,400) ──► canonical wire ──► door: raw twin := event
        (writer choice, mapper.py:245)                  (ingest.py:253-256)
                                                        └► raw.payload.text_excerpt = 400 ← sha 钉在截斷臉

現況（history 臂已對形）：
  state.db tool row (content 全文) ─► importer: raw twin := 源列 verbatim ─► raw.content = 全文 ← sha 钉全文
                                   └► normalizer 截 400 → canonical（兩面分工＝律 §1 本意）

B1（推薦）：
  兩臂寫家 for name==skill_view: text_excerpt := 原文（無 _norm、無 slice）
     live:  wire → twin(=event) 自動全文 ✓      history: twin 本已全文 ✓；canonical 同步升全文
  讀徑 result_text_from_raw / windows / deviations：零觸

C1（備選）：
  live: POST events(400) + 新 wire 鍵 raw_twin{content 全文}
     door: twin := raw_twin 而非 event 本體
  觸＝openapi＋R-G＋events 閉集旁路 ⇒ 契約事件，重
```

### 3.1 判定表

| 選項 | 內容 | 死刑/存活 | 被violated 的法（處決用） |
|---|---|---|---|
| **A** 讀時 fs 直讀 SKILL.md | backend derive 時 open() 原檔 | **處決** | ① storage-policy §1 位元組權威律（raw store 不再是判測來源）；② replay-determinism（TC-7 位元組同律：檔會變會刪，同 corpus 二次 derive 不同果）；③ windows retro-eval guard 語意被反轉（現：窗守「載入當下 sha 的契約」，fs 讀＝拿現檔追判＝該 guard 明文禁止的形態 windows.py:195-202）；④ standalone-observer：A6 實證沙箱 FS 不可達 agent plugins 路徑（docs/evidence/v011-a6/sdd/PROVENANCE.md——六檔是被**轉錄**進 evidence 才走通管線的）；⑤ 檔案刪除＝歷史 face 永久消失（§4.5 相反）。import 讀 state.db＝sanctioned source channel（semantic-pipeline §5 同級），讀 run-content 檔無此先例。 |
| **B2** 全域調高 cap | 兩臂 400→N 不分 tool kind | **處決** | 比例律：所有 terminal/檔案讀回傳進 wire＝骨架層存在理由被拆（skeleton tier 的「prose bodies are the tier's cost」collector/skeleton.py:13）；4 MB batch 頻繁 413；違反「修正案須 narrow-scope」non-destruction 律（§5.1）。保留其**機件**於 B1。 |
| **B1** tool-kind 全文規則（雙臂寫家） | 兩臂：`tool_result` 且 `payload.name == SKILL_VIEW` → `text_excerpt` ＝原文全量；其餘一切 byte-同舊 | **存活（推薦）** | 無紅線觸碰：閉集欄位不變（無新鍵）、R-G 不變（無新 top-level 鍵）、openapi 零觸（無 maxLength 可犯——LEG 3(d) 實證現 schema 已容 3.6KB）、storage 設計零改。代價＝**wire 面孔變動**：live run 的 GET events/RunDetail 對 skill 載入回全文（可見面變大）＋§1.4 的 storage-policy 措辭 amend 一行（「截斷只存在於 canonical 側」對該 kind 不再 applicable）。tool-kind 分支的誠實性：這是**工具類別的資料忠度規則**，非方法論分支——同表先例現成：ARTIFACT_TOOLS 文法表就是按 tool name 條件化的雙臂規則（artifacts_grammar／mapper.py:229／normalizer 同形）；判準 literal 已住讀側（skill_def.SKILL_VIEW 等值式），寫讀同源。 |
| **C1** 事件攜全文 twin（新 wire 鍵） | collector 在批次加 `raw_twins` 形鍵（或 tool_result 加 optional `raw_text`），door 以它取代 event 本體作 twin | **存活（備選）** | 紅線＝**契約事件**：HTTP 門現狀明文 400 拒 private 鍵（app.py:193-203「NOT wire fields (R-G)」——LEG 3(a) 實證）、openapi 群 roster＋file-hash sentinel 重釘＝LIMIT-4 RE-PIN register 連動。機件端全在：twin 通道、寫庫、讀徑 `content` 分支已被 importer 走熟（LEG 3(b) 實跑＝同一條 pipe，換上 wire 而已）。 |
| **C2** 共享 store 直接寫 | collector 程序直寫 backend SQLite/檔案 sidecar | **處決** | 進程隔離＋沙箱隔離（collector 住 agent host，backend 可異機）；同 store 假設被 plugin 架構否定（base_url HTTP only，plugin_entry.py:38-45）。 |
| **C3/E** reconcile twin 救濟（讀側 join `raw://reconcile/…`） | 讀徑 fallback：以 native_id/tool_call_id 找 reconciler 已入庫的全文 twin | **處決（本體）** | storage-policy §1 canonical↔raw 同 UUID 一一配對律（一 canonical 掛兩 raw 列）＋一跳直達律變二跳 join；且依賴 state.db 在場＋reconcile 腿曾跑。機件事實登記：reconciler 臂**本來就寫全文 twin**（reconciler.py:103,330）——此為 C1 可行性的旁證，非本體的資格。 |
| **D** declared 全內容 | declared.toml 帶 SKILL.md 正文 | **處決（作為載體）**；身份通道現狀沿用 | schema-spec §7 明文：values are SKILL names, never payloads（skill_def.py:267-288 docstring）；declared-only 列**無 contract_sha256**（merge_declared :242-250）→ `carrier_available()` 永 False（deviations.py:141-147）→ Detected/Verified 面點不亮＝不滿足需求 [2] 的 fingerprint 半句。作為 identity 降級 fallback 它已是最終形態，不動。 |

**兩段式順序（若 owner 否 B1 的 wire 面孔）**：C1 為 Z-CAR-IMPL 刀的
契約包（含 openapi amend＋sentinel re-pin＋§1.4 措辭同步）；單刀即可，
不需 B→C 兩段。推薦仍是 **B1 先**：改 2 檔寫家、零契約、全部律自動守。

---

## §4 耐久性矩陣

| 情景 | 律／機件 | B1 下的狀態（探針腿） |
|---|---|---|
| 同 skill 重複載入 | 每次載入獨立窗＋獨立 event pair（windows.py:78-118「每次載入 L_k 開獨立窗」） | 兩列兩窗；同內容→同 sha→cache 去重解析（windows.py:163-166），載體鍵為 event-scoped **零碰撞**（LEG 4 綠：refs 數＝tool_result 數） |
| 版本變更（兩載入間檔被改） | per-load sha 綁定；retro-eval guard 禁現檔追判 | 兩 sha 並存，各自全文（LEG 4 綠）。raw:// 命名＝**event-keyed**（非 path-keyed、非 content-keyed）：天然免覆蓋危；版本共存取「兩列並存」形，dedupe 是 cache 面的事，store 面永遠冗余（SKILL.md 量級 ≤10KB，可忽略；本倉 SDD 六檔最大 10,335B 普查） |
| 截斷殘留可偵測 | 需求 [2]＋[5] | B1 使該 kind 的 carrier **by construction 全文**→「截斷載體」態在 post-amendment run 不存在；**amendment 前**的 live run 其 pin 與全文 pin 形態無法區辨（A1-REVIEW 判語），以**部署紀元**登記（collector 版本／`telemetry_schema_version` mirror 現成欄位 plugin docs 已列）；非 skill kind 的 400 截斷態零變動（AT-3 釘）。carrier-absent 態現存且誠實（無 sha 鍵），B1 不動它 |
| 載體遲到（async late carrier） | first-arrival-is-the-fact（storage §3；write_raw duplicate/id-conflict 語意 storage.py:322-340） | B1 下全文與 canonical 同 batch 同時到→**無遲到窗**；一般律仍由 LEG 3(c1) 守：遲到覆寫＝`id-conflict` 拒絕，視窗在**門寫入那一刻**關閉（replay：3(c2) 全 duplicate、twin 位元組不變） |
| 檔案消失（run 後 SKILL.md 被刪） | raw 永存（storage §1/§4） | history 臂本不受影響；B1 使 live 臂也**入庫即永存**（emit 時全文已進 twin）→ 刪除不滅 face。（這是處決 A 的對偶證：fs-read 形下刪檔＝face 永亡） |
| run 隔離 | raw_id 末段＝本事件 UUIDv7（events.py:253,287；storage.py:301-312） | 鍵含 per-event UUID，路徑/雜湊皆無法跨 run 泄漏（LEG 4 綠）；dataset 常數 `live` 由 origin 律把關（ingest.py:241-245） |
| wire 尺寸 | 4 MB/批（ingest.py:84）＋pump 依 reliability-spec 切批 | 10KB 級語料＝每批 ≥380 載入；現行最長批（board 117 列）遠低於 cap |

---

## §5 非破壞律

1. **非 skill_view 行為零變**：規則以 `payload.name == SKILL_VIEW`
   等值式閂住（與讀側 `_is_skill_view_call` skill_def.py:79-84 同一
   literal、同一 closed-set 判準，零正則）。這是 **tool-kind 資料忠度
   規則**非方法論分支——先例＝ARTIFACT_TOOLS 文法表（按 tool name
   條件化的既有雙臂規則；mapper.py:229＝normalizer 同形）。skeleton
   層交會：TEXT_KEYS 含 `text_excerpt`（skeleton.py:49）→
   skeleton-profile collector **照樣被 tier 剝掉全文**＝該 tier 的
   cost 律無條件成立，其 run 自然落入 carrier-absent（閘 2 關，誠實）。
   修正案 MUST NOT 讓 skill_view 繞過 `apply_tier`。
2. **未經驗證的內容不得過分類器閘**：sha 永遠對「解析器實際看到的
   臉」計算（skill_def._load_row 單一計算點），face 與 pin 不符時
   windows.contract_of 回 None（降級非誤判）。B1 把「看到的臉＝全文」
   從僞命題變構造命題；無新增旁路。
3. **LLM 全面禁用**：本案全鏈路機械（字串等值＋slice＋hash），
   與 Z-C/A2 判準零變動。
4. **golden 44/44 不動**：golden 語料經 live 門但**事件由 fixture
   直書**（golden_wire.py 不 import collector.mapper——LEG 5 綠），
   sdd_home 83 列中 skill_view **call 10／result 0**、excerpts>400＝0
   ＋trap 列短→ B1 對其 wire 面孔**零位移**（digest `040c9591…`
   預期逐 byte 同）；board 家園 13 個 skill_view result face 最長
   67 字元（census 檔）→ G-board 零位移。若採 C1，sentinel/
   openapi 重釘＝RE-PIN register 連動（X7 注記）。

---

## §6 FAIL-CLOSED 失效形態表＋驗收清單（可重跑）

| 失效形態 | 構造性後果 | 錨 |
|---|---|---|
| twin 缺文字面／結果列未至 | 列無 contract_sha256 → 閘 2 False → 面全暗（不亮錯 face） | skill_def.py:189-194；windows.py:86-90；deviations.py:141-147 |
| twin 形誤判路徑（雙形皆不像） | result_text→None＝上述同一誠實缺席態（F-A1-R2 已知 MINOR，不擴大） | skill_def.py:110-133 |
| pin 與現 raw 面 hash 不符 | contract_of→None，窗守原 contract，絕不拿別版充數 | windows.py:195-202 |
| 遲到/重放載體 | write_raw→`id-conflict`/`duplicate`，first arrival 是事實 | LEG 3(c)；storage.py:322-340 |
| wire 攜 twin 私鍵 | 門 400 `invalid-request`，**零寫入** | LEG 3(a)；app.py:193-203 |
| 超 4 MB 批 | 413 零寫入→pump 切批重試 | ingest.py:84,150-156 |
| 非法 event（schema-invalid） | 整批 400 零寫入（既有門律，修正案不新開面） | ingest.py:218-233 |
| skeleton 層誤配全文旁路（實裝手誤） | tier 標記先於 transform 落 metadata（mapper.py:330-335）→ run 如實標 skeleton，閘 2 該 run 關；AT-3b 紅燈擋實裝 | LEG/代碼錨 |

**驗收清單（Z-CAR-IMPL 刀必須全綠；探針腿即其雛形）**：

* AT-1 live 形端到端 ingest（真 mapper→真 HTTP 門→磁盤 raw 行）：
  twin 文字面長度＝原文長度、`contract_sha256`＝sha256(原文)。
  （＝carrier_probe LEG 1 反轉釘。）
* AT-2 history 臂逐 byte 同舊：LEG 2 全綠基準（本刀已綠＝基準面）。
* AT-3 範疇釘：非 skill_view 的 >400 result 兩臂仍出 400 excerpt；
  AT-3b skeleton tier：skill_view 全量在 skeleton run 被 tier 剝除
  且 metadata.tier 如實標。
* AT-4 遲到載體＝`id-conflict`、重放＝全 duplicate＋twin 位元組同
  （LEG 3(c1)/(c2)）。
* AT-5 重複/版本載入：兩列、兩 sha 並存、窗各自綁 own-face sha
  （LEG 4）；同內容雙載入 sha 相等且 cache 去重。
* AT-6 G-golden 44/44 `040c9591…` 逐 byte（預期天然不動）＋
  G-board 全跑零回退＋G-sym 14＋e2e trio 78+1。
* AT-7 雙閘交互：amendment 落地而 Z-R 未翻 → `skill_contracts` 鍵
  仍全面缺席（dark 不驚動，本刀自證）；閘 2 探針對 post-amendment
  live run 轉「全文-grade」（未來 Z-R 刀的前件）。
* AT-8 TC-7 重放 determinism：修訂後雙臂 derive 3 seeds 位元組同。

**修改面估計（實裝刀用）**：

| 選項 | 檔 | 行數量級 | 風險 |
|---|---|---|---|
| **B1（推薦）** | collector/mapper.py（post_tool_call 分支）＋argus/backend/normalizers/hermes.py（role_tool 分支）＋1 共享 literal 常數（住 argus/skill_def.py 導出或 events 級常量，避免雙份）＋contract 措辭 amend 1 句（storage-policy §1 括注）＋新板腿 ~8 | ~30-40 行 | 低：零契約、零新鍵；唯一面孔變數＝skill_view run 的 text_excerpt 變長（讀側/面板已按字串處理，dashboard 截斷屬呈現層非資料層） |
| C1 | 上表 minus normalizer 觸 ＋ contracts/argus.openapi.yaml ＋ argus/events.py 或 ingest 門 twin 路 ＋ app.py R-G 語意 ＋ sentinel re-pin ＋ collector push path | ~120-180 行＋RE-PIN 註冊 | 中高：契約事件（X7/RE-PIN register、openapi sha 釘重算、雙側 file-hash） |
| A/C2/C3 | — | — | 處決，不估 |
| D | — | — | 作為載體處決；現通道零動 |

**裁決建議**：**採 B1，單刀（Z-CAR-IMPL）**；其後 Z-R（翻旗＋re-pin
table）依序啟動。F-A1-R1 序約束由本案解除：post-B1 的 live pin
是全文 sha，閘 2 的「contract-grade」宣稱恢復名實相符。
若 owner 否「全文走 canonical wire 面孔」→ 退 C1（契約包），
A/B2/C2/C3/D-as-carrier 無第二方案價值。

---

## §7 殘留與如實登記

1. **紀元不可區辨**：B1 部署前的 live run，其 pin 仍是截斷臉 sha，
   與全文 pin 同形（探針 LEG 1/3(b) 對照可證 sha 值不同但形状同）——
   以部署日期＋collector `telemetry_schema_version` mirror 登記紀元；
   Z-R 前若需追判舊 live run，其偏差判定標 epoch-pre-amendment。
2. **`_norm` 空白摺疊**：現行非全文腿的 excerpt 臉是摺疊後的
   （LEG 4 綁定檢查即因此寫）；B1 的 skill_view 腿必須**繞過 _norm**
   （原文 as-is），否則 sha 仍非「原樣 content」之 sha——實裝红线，
   AT-1 以 byte 長度釘死。
3. history 臂 retro 列（同 run 早於 amendment 導入者）face 為全文、
   pin 為舊截斷值→contract_of guard 降解 None：誠實、不誤判，
   但該 skill 的偏差列在重導後永暗——登記為「重導＝重生」語意，
   與 storage §3 first-arrival 律一致，不追救。
4. 本刀為 DESIGN ONLY：以上一切變更均未發生；c1cd0d6 樹上代碼
   零觸（`git status` 見 commit），探針只寫 temp store。

產物＝本檔＋`docs/evidence/v011-zcar/`：`carrier_probe.py`、
`carrier_probe_output.txt`（VERDICT: ALL GREEN, exit 0）、
`board_face_census.txt`、`argus-zcar-exec.pdf`（exec.html 同檔）。
