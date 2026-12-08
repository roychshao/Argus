# Argus v0.0.11 — E-1 sequences 通用語法：設計修訂 #2（DESIGN ONLY，2026-12-08）

Status：**E-1 序列語法正式化刀**。owner 12/08 對 12/08 修訂刀
（`2026-12-08-argus-v0011-tdd-revision.md`，下稱 REV1）之 §2.2 再發簡
（[1] predicate 完整契約、[2] between 由固定列舉改為可表達語法、[3]
association/pairing 語義＋證據強度＋決定性、[4] 四域通用性證明＋負控制、
[5] 交付物）。本檔**就地取代（supersede-in-place）** REV1 §2.2 與 §2.3
的槽行形與縮寫——REV1 其餘章節（§0-§1、§3 E-2、§4、§5）法律不變；
**E-2/E-3 原樣沿用本刀不重設計**（owner 明令）。零代碼、零 contract
套用、零 profile 註冊（git diff 全 docs，§8 名冊）。
標記紀律：**FACT**＝本盤 file:line 或實跑探針（`docs/evidence/v011-e1-seq/`）；
**PROPOSAL**＝建議待裁；**UNVERIFIED**＝本沙箱不可達。

## 0. 結論先行（sufficiency verdict）

1. **REV1 §2.2 的槽行形「大方向可用、三處不可形式化」**——本刀逐縮寫
   審查後發現：(i) `between` 固定列舉載不了「forbid 特定形態 ∧ 同時
   require 某形態」的組合（Trunk-Based 衛生律需要），須改為
   `{require?, forbid?}` 可選鍵語法；(ii) `associate` 四值**名稱**列舉
   載不了 D3（doc 路徑 × link-check 命令）的**非對稱鍵**（一端是
   `payload.path` 欄位、一端是命令 token 集），四檔須降為一個
   clause 形的語法糖；(iii) `repeat: nearest_preceding` 槽在形式化後
   **是殭屍鍵**——引擎只有一條綁定律，此鍵無第二值可選，刪除、
   定律寫進綁定算法。語言**不需要**新增計數、巢狀否定或遞移綁定
   （§5.5 逐項評估，全部有簡單替代或不適用四域）。
2. **充分性判定：修訂後語言（§1-§3）可形式化表達四域全部 8 條規則
   （SQ-1..4 正例＋每域負控制）且零方法論核心分支——SUFFICIENT，
   附兩處如實降值**：`same_context` 作為**唯一**關聯鍵時證據強度
   只有「位置正確」不證「同一件事」（REV1 §2.3 SQ-4 標為第四形態軸
   仍然成立，但證據欄措辭須如實）；`occurred_at` 可匹配、**不可**
   參與排序判準（§2.4 決定性論證）。
3. **新實證發現（本刀探針，改動 REV1 敘事細節，不動其判定）**：
   wire golden 44 腿中含 `tdd` 欄者**全部 cycle=none**（§1.3）——
   紅綠鏈語義的真正釘書是 `tests/test_v0071_verification.py` 四張
   事件表（:257-335，轉錄 `docs/evidence/v011-e1-seq/baseline.txt` §4），
   X1「tdd 欄位元組複寫」驗證的 corpus 載體在 pytest 面不在 golden 面；
   實作刀 T11 須以**兩者**為釘（§5.4 第 3 步）。

---

## 1. 基線與探針（owner 簡令：實跑留證）

### 1.1 基線（`docs/evidence/v011-e1-seq/baseline.txt`，tip `490c93d` 全新規）

- wire golden **44/44**，aggregate `040c9591ea14…3b18ceb664c5a5613a0182fe98b81c3ea9b7df`
  之首 8 位 `040c9591`（== K1-fix1 現態釘；本刀 docs-only，零漂移如預期，
  重跑目的是**證明**零漂移非假設）。
- fakeflow/fake-runtime 對稱套件 14 passed；全盤 **1235 passed, 1 skipped**。

### 1.2 事件 schema 探針（FACT，`probes.txt`）

**探針 A（真實流形體）**：`docs/evidence/v011-tdd-rev/golden/evts-*.json`
20 檔共 **87 條 canonical 事件**逐條走訪，實際欄位集：

- 包絡：`event_id, occurred_at, seq, kind, payload, source, trace` 7 欄
  ×60 條；**`metadata` 為選有** ×27 條（== `events.py:187` 「metadata
  選填」之流形體）。
- 實際出現的 kind 與 payload 鍵（全部 ⊆ `events.py:76-86` 宣告值域）：
  `tool_call{name,args_excerpt}` ×40、`tool_result{name,ok,text_excerpt}`
  ×27、`message{role,text}` ×8、`run_started{title}` ×6、`run_status{status}` ×6。
- `artifact / worker_spawned / stage_marker / worker_status` 四 kind 於
  本盤探針語料**未出現**——其欄形改由 dataclass 宣告＋真實 builder 釘
  （FACT：`tests/test_backend_api.py:483-495` 造 `worker_spawned
  {goal_excerpt, model}`＋`worker_status {status}`；`tests/
  test_collector_skeleton.py:169` 造 `artifact`；`artifacts_grammar.py:40-47`
  ARTIFACT_TOOLS 表定義 artifact 的生產面）。

**探針 B（seq 決定性三件套）**：`storage.py:141-152`——canonical 表
`seq INTEGER NOT NULL` ＋ **`CREATE UNIQUE INDEX canonical_run_seq`
(run_id, seq)**；佔用重試路徑明文回 `seq-conflict`（`storage.py:448`）；
`importer.py:251 _assign_seq`「assigned here per run_id over ALL of the
run's events」（R4 裁決，`importer.py:46`）。→ **run 內 seq 是全序＋無
並列**，§3.3 決定性算法的地基。

**探針 C（command 不是 schema 欄位）**：`tool_call` payload 只有
`{name, args_excerpt}`；「命令文本」是**衍生欄**——`_call_command`
（`steps.py:438-476`）twin-first（row twin `tool_calls[].function.arguments`
→ event-shape twin `payload` → canonical `args_excerpt` 三-hop）取
`command` 鍵，取不到＝**該 call 永遠不是候選**（:1045-1046「不抽不猜」）。
predicate 詞表據此把 `command` 列為 first-class **衍生可匹配欄**，
並把其不可判狀態定為退化態（§3.6），不假裝它是 schema 欄。

**探針 D（spawn 事件的 worker 身分住 trace 不住 payload）**：
`collector/mapper.py:255` worker_spawned 以 **child session_id** 為
`_event` 的 session 參數出廠，`_event` 內 `trace["worker_id"] = session_id`
（:310-314）→ **spawn 事件的 `trace.worker_id` ＝ 被孵化者 id**，與其後
子流事件同鍵可關。歷史臂同形（`normalizers/hermes.py:454`，經
`_owner_ctx` trace）。→ SQ-4 的 `same_context` 有碼內實據，非宣稱。

**探針 E（golden 的 tdd 腿）**：44 腿中含 `verifications[].tdd` 者＝
`run-v0081-famB.json` `/verifications[0]`（cmd `make task-done`，check
build，status not_observed，tdd `{cycle:"none", red:null, green:null,
strength:"confirmed"}`）與 `run-v0081-famC.json` `/verifications[0]`
（cmd `pytest tests/test_sdd.py`，check test，status not_observed，同款
cycle none）。→ **golden 面從未演練紅綠鏈**；鏈的四態輸出釘在 pytest
語料表（`docs/evidence/v011-e1-seq/baseline.txt` §4），T11 複寫驗證兩面都要引用。

### 1.3 legacy 鏈律逐行重讀結論（prior art，`steps.py:1080-1160`）

red→green 律的**五件機構**全數讀過原文，本刀語法必須全部吸收而非
重新發明（行號引 REV1 P3 盤查，本刀逐行複核無異議）：

| 機構 | 碼 | 本刀去向 |
|---|---|---|
| 群組＝(check, command)，B 端點＝群內**最後有答覆** occurrence | :1070-1073, :1102-1104 | §3.4 求值域定律（per-B 發射＋投影） |
| 分層遞補 `same_w or similar or cross` | :1131 | §3.2 clause ladder（語法化） |
| 層內最近前筆 `max(..., key=seq)` | :1131-1132 | §3.3 綁定算法（唯一值） |
| between 視窗 `red.seq < a.seq < green.seq` | :1138-1139 | §3.4 require 形＋開區間 |
| 跨流斷鏈降級（`between and same_stream` 才有 completed 宣稱） | :1140-1149 | §2.2 require-miss 降解律＋§3.1 context_gate |

---

## 2. §P — Event-Predicate 完整契約

### 2.1 兩個端點域（endpoints live in two planes, not one）

形式化 REV1 縮寫 `check_pass/check_fail/line(...)` 後確定：序列端點
**不可能只住 raw event 面**——鏈律的 red/green 是「**有裁決的觀察**」
（verdict 由 R14' 三層律衍生，`steps.py:340-355`），不是單一事件欄位。
故 predicate 分二域：

```
<endpoint> ::= { event:      <event-predicate> }      # 單事件，raw canonical 流
             | { occurrence: <occurrence-predicate> } # 帶裁決的 call↔result 觀察
```

**occurrence 域＝X1 律的載體**：engine 消費 `derive_verifications`
**同一張** occurrence 表（`steps.py:1061-1068` 構造；每列
`{check, command, worker, call, result, carriers, strength, seq,
verdict, basis, summary, verdict_event}`）——不另建第二個掃描器。
occurrence-predicate 可匹配欄（全部 FACT 自該構造）：

| 欄 | 值域/型 | 出處 |
|---|---|---|
| `command` | 字串（衍生，探針 C） | :438-476, :1044 |
| `check` | `build\|lint\|review\|test`（群組鍵，資料決定非代碼決定 :364-379） | :1047-1048 |
| `verdict` | `passed\|failed\|not_observed\|None`（三層律＋summary 升級律） | :340-355, :1052-1060 |
| `worker` | 字串（root fallback，§3.6） | :1036, :1062 |
| `seq` | 群內 call 的 seq | :1064 |
| `strength` | call↔result 綁定強度（`confirmed`＝tool_call_id、`inferred`＝name-FIFO） | :749-764, :358-362 |

`check_row` 引用（REV1 `row: <checks 表引用>` 的形式化）＝可選鍵，語義
「該 occurrence 之命令命中 profile `checks` 族第 N 列」**且**命中全域
`CHECK_SUMMARY_GRAMMARS` 的 passed 律；缺席＝只按上表欄位匹配。

### 2.2 event-predicate：可匹配欄全表（自真實 schema，非宣稱）

包絡欄（所有 kind 通用；`events.py:149-199`）：

| 欄 | 匹配性 | 出處 |
|---|---|---|
| `kind` | ∈ 9 值凍結集 ∪ {any}（跨 kind 匹配由 `any`/列表承擔） | events.py:36-46 |
| `seq` | 整數（比較算子僅 `lt/gt`，由引擎視窗算法使用；**不開放給宣告列**） | events.py:224-225；storage UNIQUE 探針 B |
| `trace.run_id` | 字串等值（run 內求值＝預設隱含，跨 run 永不） | events.py:167 |
| `trace.worker_id / stage_id / parent_worker_id` | 字串等值；**可缺席**（null≡absent） | events.py:168-170 |
| `source.runtime / source.native_type` | 字串等值（執行體維度） | events.py:153-155 |
| `occurred_at` | 可匹配（eq/prefix 字串），**禁止參與任何排序或視窗判準**（§2.4） | events.py:181 |
| `metadata.*` | 鍵路徑等值（鏡像欄，如 `tool_call_id`、`status`）；「no new semantics」律沿用 | events.py:187；steps.py:733,743 |
| `command`（衍生） | 正則／等值（tool_call 端點；探針 C 三-hop 衍生） | steps.py:438-476 |

payload 欄（**閉集＝該 kind 存在**，`additionalProperties:false`，
`events.py:72-86`；「欄不存在」是 lint 錯誤不是零命中——防 typo 靜默失配，
`profiles/__init__.py:82-83` 名冊律同款）：

| kind | 可匹配欄 |
|---|---|
| run_started | `payload.title, model, runtime_version` |
| run_status | `payload.status ∈ 6 值, end_reason, usage.*` |
| stage_marker | `payload.stage_name, stage_kind ∈ {plan_task,review,gate,other}` |
| worker_spawned | `payload.goal_excerpt, model`（**worker 身分在 trace**，探針 D） |
| worker_status | `payload.status` |
| tool_call | `payload.name, args_excerpt`；衍生 `command` |
| tool_result | `payload.name, ok, text_excerpt`；結構孿生 `exit_code/success/status` 經 `_twin_facts` schema 探針（steps.py:514+，讀鍵不讀產品名） |
| artifact | `payload.path, artifact_kind(="file"), summary` |
| message | `payload.role, text` |

### 2.3 布林語義（多條件 AND/OR；無嵌套）

```
<predicate> ::= { kind: <k|any|[k…]>?,
                  where: [ <field-match>, … ],        # 隱式 AND（全過才命中）
                  any_of: [ <predicate>, … ]? }        # 一層 OR（不得再嵌 any_of）
<field-match> ::= { field: <表 2.2 路徑|衍生欄>, op: match|eq|in|present,
                    pattern: <regex>? , value: <str>? , cite: <法源> }
```

- **AND**＝`where` 列表逐項；**OR**＝同欄 regex alternation（首選）、
  跨欄一層 `any_of`。legacy :1128-1130 的 `(o.cmd == cmd or tokens∩)`
  在clause 形（§3.1）中由 ladder 第二層承接，**不需要** predicate 內 OR。
- **跨事件 kind 匹配**：`kind` 欄即可；端點 before/after 允許不同 kind
  （D3＝artifact × occurrence）；`between` 掃描天然跨 kind（視窗內全流）。
- `match` 一律 `re.search`（先例：checks 族 `pattern` 對 corpus 的用法，
  check_grammars docstring「command + CORPUS_SEAM + twin 全文」）；
  regex 必須註冊期編譯（`_REGEX_SLOTS` 律，`profiles/__init__.py:105-114`）。

### 2.4 排序 vs 時間：seq 序準，時鐘永久排除在判準外

- **判準**：`seq(A) < seq(B)`；視窗＝`(seq(A), seq(B))` 開區間（§3.4）。
- **論證（決定性）**：(1) seq 於 run 內**全序無並列**（探針 B：UNIQUE
  index；`occurred_at` 無此保證——同 ms 可並存、時鐘可回撥、跨源
  rebase 可整批平移）；(2) 亂序重放通則 MEP §4-5 的實作基礎是
  `_seq_sorted`（`steps.py:96-97`）先排序後求值——若判準引用時間戳，
  同一流重放仍決定但**shuffled 視窗**會翻轉（時間戳與流序可分歧）；
  (3) golden 語料本身 `occurred_at` 精度至秒而 seq 至事件（探針 A），
  引用時間戳會讓「同一秒的兩事件」無定義。
- 折衷如實記錄：UI **顯示**時間戳（`ts` 欄沿用），**判定**只用 seq。
  `occurred_at` 僅允許作為 eq/match 的**內容欄**（例：跨夜班次匹配），
  lint 禁止 `seq`/`occurred_at` 出現在排序語義位——由引擎算法結構保證
  （無參數可開）。

---

## 3. §A/§B — 規則行完整形式（supersede REV1 §2.2 槽行形）

### 3.1 槽行形（`_ROW_SLOTS["grammar"]["sequences"]` 擬增；PROPOSAL）

```
sequences: (
  { rule:     <kebab-id>,                    # 必填；profile 命名空間內唯一
    before:   <endpoint-predicate>,          # 必填
    after:    <endpoint-predicate>,          # 必填
    associate: [ <clause>, … ],              # 必填；有序強度階梯（§3.2）
    between:  { require: <predicate>|absent, # ≥1 命中（證據條件）
                forbid:  <predicate>|absent }? , # ≥1 命中＝宣稱作偽
    cite:     <法源>,                        # 必填（spec §4 rule 2 同款）
  }, …)
```

- **刪除** REV1 的 `repeat: nearest_preceding` 鍵——形式化證明它是
  殭屍參數（綁定律全域唯一，§3.3；先例 :1131-1132；「多值才設槽」，
  單值開槽＝未來 Someone 假裝有第二選擇的懸空點）。定律進算法，
  宣告列不重複它。
- `between` **不説** `require_mutation|forbid|ignore` 三值列舉（REV1）：
  三檔＝本語法的三個取態（`{require:P}`／`{forbid:P}`／鍵缺席），
  第四、五組合（`require∧forbid` 併用＝「須有 X 且不得有 Y」）免費。
  舊檔映射：require_mutation ≡ `{require: <artifact-code-write 內建列>}`、
  forbid ≡ `{forbid: <P>}`、ignore ≡ 鍵缺席——**列舉是語法的糖，本刀
  以語法為正身**（owner 簡令 [2]）。

### 3.2 clause 形（association 的四檔＝一個鍵匹配語法的糖）

```
<clause> ::= { match:  equality | overlap,          # 鍵集交非空＝overlap
               a_key:  <keyexpr>, b_key: <keyexpr>, # 端點側鍵表達式
               context: same_stream | any }?        # 位置閘（§3.5）
<keyexpr> ::= command                                # 衍生命令字串（§2.2）
            | tokens( <regex>, from: command | field:<payload/trace 路徑> )
            | field: <表 2.2 路徑>
            | const( <str> )                         # 保留：本刀無域使用，先不發（§5.5）
```

四檔糖（REV1 名稱全部保留、語義在此定案）＝上表的具名展開：

| 檔 | 展開 | 證據強度（本刀定案） | 碼內先例 FACT |
|---|---|---|---|
| `same_command` | equality, a_key=b_key=command | **confirmed**——位元組相等證「同一意圖重試」 | :1128、註解 :361「by command EQUALITY」 |
| `same_target` | overlap, keys=tokens(target_re) 兩側命令 | **inferred**——token 重疊似同目的 | `_target_tokens`/`_TARGET_RE` :406-410,783-787；:1118-1124 |
| `same_context` | equality, a_key=b_key=field:trace.worker_id（stage 變體：trace.stage_id） | **inferred（位置證據）**——同執行情境≠同一件事；作鏈宣稱唯一鍵時永久 incomplete | :1114（worker 為 filter）、探針 D |
| `unscoped` | 無鍵（任意前後即配） | **inferred＋complete=false**——僅鄰接，永不結構宣稱 | :1140-1148 斷鏈降級先例 |

強度排序律（**由證明了什麼**推導，非任意）：內容同一 > 內容相似 >
位置同一 > 鄰接。`context` 欄獨立於 strength，參與 **complete** 判定：
`context_gate: same_stream` 且兩端 worker 不同 → 該配對
complete=false（＝legacy「chain broken→red-green-incomplete+inferred」
的一般形，:1140-1149）。

**target_re 的通用化（形式化洩露的必要擴充 #1）**：legacy token 提取
regex（:406-409）本質是**測試路徑形**（test_/tests//spec_/conftest）——
D2 的版本號/package token、D3 的 doc 路徑 token 都不在它值域內。
故 `tokens()` 的提取 regex 為**宣告欄**（每列自帶 cite）；`same_command`
糖的隱式 default 才是 legacy `_TARGET_RE`（僅為複寫兼容，凍結）。
非測試域要用 same_target＝自己宣告 token 律，**不偷渡 tdd 形**。

### 3.3 配對算法（決定性全文；PROPOSAL 為碼，定律為文）

```
對每條規則（彼此獨立）：
  E ← _seq_sorted(全流事件 ∪ occurrence 表)         # 先排序，MEP §4-5
  依 seq 升序遍歷每個命中 after 的候選 B：
    cand ← seq(B) 之前、命中 before 的全部 A
    tier ← associate 階梯中第一個「存在相容 A」的 clause
           （相容＝鍵條件 ∧ context 條件；無任何 tier → B 不發射）
    A*   ← tier 內 seq 最大者（nearest_preceding；seq 無並列→唯一，探針 B）
    發射 row(B, A*)
```

- **決定性**：輸出只依賴 (流多重集, seq, 宣告列)——與輸入順序、
  worker 枚舉順序無關；同流重放＝逐欄同列（presence law §18 同款，
  行內只帶 event_id/seq/列內容，零 volatiles）。亂序 shuffle 臂＝
  byte-identical（T6′ 沿用）。
- **scope of nearest_preceding（owner 追問）**：最近前筆之「候選池」
  ＝**僅該 tier clause 鍵相容者**，非全域——先有鍵過濾再取最近，
  與 legacy `max(same_w or similar or cross, key=seq)` 逐字同構（:1131）。
- **一事件可被多規則引用？YES**。規則互為獨立視圖，無全域配額；
  同一規則內 **B→A* 單值、A 可重複入列**（不消耗——配對不是消費）。
  FACT 雙證：`test_v0071_verification.py:328-335` 同一 failed 事件 e2
  同時是兩筆 record 的 red（:1119 `similar` 池排除「本群 own occs」
  :1122，但群外引用不受限）＋ :1159-1160 failed 群自帶 red 欄。
  一對多（同一 A 對多 B）與多對一（多 B 搶同一 A）**皆合法**——
  證據意涵：每列自帶雙端 event_id，重複引用在上屏面可見、可追溯，
  不是被演算法藏起來的事實。重複事件：失敗跑三次再綠→綠綁**第三次**
  （最近），前兩次仍以各自 occurrence 行存在（不吞事實）；此即
  REV1 §2.2(iv) 之**措辭更正**（「至多綁一次」限 B 側，非 A 側）。
- **求值域（形式化洩露的必要擴充 #2）**：legacy 每 (check,command)
  群只發一筆 tdd 宣稱（B＝群內最後有答覆者，:1102-1104,1111）。
  通用引擎發**每個** 命中 B 的配對列；tdd 欄 ＝ 該引擎輸出在
  「per-group 取 max-seq 列」投影下的像。→ 引擎輸出是 legacy 宣稱的
  **超集**（中間 green 的配對多顯示），X1 位元組同解釘（§5.4）以
  「投影後等」定式，比「等」誠實。此處需 owner 裁：**接受超集投影**
  （建議）或給規則加 `b_scope: latest_answered_per_group` 鍵（多一
  個 methodology 形參數，不建議）。

### 3.4 between 語義（取代 REV1 三值 enum 的完整律）

視窗：**開區間** `(seq(A*), seq(B))`，端點**雙開**——FACT 逐字先例
`red["seq"] < a["seq"] < green["seq"]`（:1139）。錨 seq 律：event 端點
用自身 `seq`；occurrence 端點用 `call.seq`（:1064——即使 verdict_event
引用的是 result 事件 id，:1066-1067，視窗幾何仍錨在 call 位，防
「結果延後落地把視窗撐大」的時鐘偽影）。

失敗語義**不對稱**（本刀核心新律，PROPOSAL）：

| 子句 | 不滿足時 | 正當性 |
|---|---|---|
| `require: P` 視窗內無命中 | **發射列，complete=false、strength 封頂 inferred**（降解宣稱不滅宣稱） | 兩端事實已觀察到；缺的是中間因果證據——legacy :1141-1149 對「無變更證據」正是出 `red-green-incomplete` 而非沉默 |
| `forbid: P` 視窗內有命中 | **零列（整條規則對此配對作偽）** | 被宣告的命題**本身就是**「窗內無 X」；X 出現＝命題為假，非弱化——與 owner 簡令 [4] 負控制「條件不成立→無列」同軸 |

（a) forbid-ALL＝`{forbid:{kind:any}}`（空窗律）；(b) forbid-P＝`{forbid:P}`；
(c) require-P＝`{require:P}`；(d) ignore＝鍵缺席。四態全覆蓋，且
require 的「具體形態」在 D1 是 artifact-code-write、在假想域可以是
message-ack——**政策是語法不是列舉**（owner 簡令 [2](a)-(d) 逐條應驗）。

### 3.5 配對競爭的裁決（owner：多候選並存）

同一 B 的多候選由 §3.3 全序演算法裁決（tier → nearest → seq 唯一）。
多個**規則**命中重疊事件：互不干涉（各自出行），`conformance.pins`
逐列管。無「全局匹配最大化」需求——四域皆不需要（如實記錄：若未來
某域要「每 A 至多被一 B 選」的單射律，語言需加 `injective` 鍵，
本刀**不預發**，§5.5）。

### 3.6 退化表（欄位缺失＝不猜；owner 簡令 [3] 末段）

| 缺失 | 行為 | 上屏列形貌 | FACT |
|---|---|---|---|
| command 衍生不出（args/twin 無結構 command） | 該 call/occurrence **永不成為端點或鍵**（不抽不猜） | 無列（非降級列——該事實不存在） | :444, :1045-1046 |
| `trace.worker_id` 缺席 | root(run_id) fallback 後才進 same_stream 判 | 列照發；context 判定退化為 run 內恆真（單流常態） | :779, :863, :1036 |
| token 提取＝兩側任一空集 | 該 clause 不相容 → 落下一 tier 或不發射 | 列或降 tier 或無列 | :1123 `g_tokens and` 真值閘 |
| artifact `path` 缺/非字串 | 不成為變更證據候選（require 掃描跳過） | require 可因此 miss→降解 | :775-776 isinstance 濾 |
| occurrence `verdict` None（無 carrier） | passed/failed matcher 皆不發火 | 無列（not_observed 非裁決） | :1052-1060、三層律 :340-355 |
| payload 欄在本該 kind 閉集外 | **註冊期 ValueError**（非執行期零命中） | n/a（上不了線） | :82-83, :231-236 |
| 降解原因本身可觀察時 | 列加 `degraded: [欄名…]`，永不 null 假裝匹配 | 有列＋降級行內註記（iron law 2：缺≠空值） | events.py:142-144 先例語法 |

---

## 4. §G — 四域宣告（全形式語法；一語法、零核心分支）

### 4.1 四域八律（D1-D4 正例；語法特徵向量證明互為不同形態）

**D1 TDD fix-cycle（SQ-1；同時＝內建複寫列 `fix-chain-builtin`）**

```yaml
- rule: fix-chain
  before: { occurrence: { verdict: failed, command: { match: "(?i)pytest|jest|rspec", cite: checks族 } } }
  #   （實際內建列 by construction 用 checks 族引用，不用 regex——
  #    pattern 欄寫法僅示形；內建列 cite: steps.py:1108-1160）
  after:  { occurrence: { verdict: passed, command: 同上 } }
  associate: [ {match: equality, a_key: command, b_key: command, context: same_stream},   # same_command 糖
               {match: overlap,  a_key: tokens(default=_TARGET_RE), b_key: 同, context: same_stream},
               {match: overlap,  a_key: tokens(_TARGET_RE), b_key: 同, context: any} ]
  between: { require: { event: { kind: artifact,
             where: [ {field: payload.path, op: match,
                       pattern: <_CODE_EXT_RE 逐字>, cite: "steps.py:399-401（docs/markdown 刻意排除）" } ] } } }
  cite: "steps.py:1108-1160 red→green 鏈律（v0.0.7.1 55d8680）"
```

**D2 CI/CD publish→verify（SQ-2）**

```yaml
- rule: publish-then-verify
  before: { event: { kind: tool_call,
            where: [ {field: command, op: match,
                      pattern: "(?:npm publish|docker push|twine upload|helm push)",
                      cite: "<owner 提供的發布命令詞表法源>"} ] } }
  after:  { occurrence: { verdict: passed,
            command: {match: "(?:npm view|docker manifest inspect|pip index versions|helm show)"},
            cite: "<驗證命令詞表法源>" } }
  associate: [ {match: overlap,
                a_key: tokens("[@\\w./-]+@?\\d+\\.\\d+\\.\\d+[-\\w.]*", from: command),
                b_key: tokens(同), context: any} ]      # 版本/package token 律自宣告
  between: { forbid: { event: { kind: artifact,
             where: [ {field: payload.path, op: match, pattern: <發佈物路徑>, cite: …} ] } } }
  #   ^ 額外表達力展示：「發佈後到驗證前不得再改發佈物」——REV1 三值 enum 無法表達
  cite: "REV1 §2.3 SQ-2（_target_tokens 律 :783 的跨命令先例）"
```

**D3 doc-generation→link-check（SQ-3）**

```yaml
- rule: write-doc-then-linkcheck
  before: { event: { kind: artifact,
            where: [ {field: payload.path, op: match, pattern: "\\.(md|rst)$", cite: "<文檔域法源>"} ] } }
  after:  { occurrence: { verdict: passed,
            command: {match: "link-?check|markdown-link-check|lychee"}, cite: "<runner 法源>"} } }
  associate: [ {match: overlap,
                a_key: field: payload.path,                      # ← 非對稱鍵：欄位側
                b_key: tokens("(?:\\S+\\.(?:md|rst))", from: command),  # ← 命令側路徑 token
                context: any} ]
  between: { require: { event: { kind: tool_call,
             where: [ {field: command, op: match, pattern: "git (add|commit)", cite: "<版本化法源>"} ] } },
             forbid:  { event: { kind: artifact,
             where: [ {field: payload.path, op: match, pattern: "\\.(py|ts|go)$", cite: "<源碼域=非文檔域>"} ] } } }
  #   ^ require∧forbid 併用——D3 用「寫完後須提交、且中間不得動源碼」
  #     證明 3.1 between 語法比 REV1 三值 enum 更必要
  cite: "REV1 §2.3 SQ-3（跨族 artifacts×checks；ARTIFACT_TOOLS artifacts_grammar.py:40-47）"
```

**D4 Trunk-Based（REV1 §4.5 假設案落地為宣告；SQ-4 = spawn→work 為附錄例）**

```yaml
- rule: merge-clean-to-main
  before: { event: { kind: tool_call,
            where: [ {field: command, op: match, pattern: "git (merge|rebase).*main", cite: "<分支法源>"} ] } }
  after:  { occurrence: { verdict: passed, command: {match: <ci-main 命令>}, cite: … } }
  associate: [ {match: equality, a_key: field: trace.worker_id, b_key: field: trace.worker_id,
                context: any} ]                          # same_context 糖＝此展開
  between: { forbid: { event: { kind: artifact,
             where: [ {field: payload.path, op: match, pattern: <_CODE_EXT_RE>, cite: "steps.py:399-401 借用（同法源非同碼）"} ] } } }
  #   ^ 「合併→主線綠，中間零直接源碼改動」——forbid-only 律：violated 即零列（負控制主場）
- rule: trunk-release
  # ＝D2 publish-then-verify **逐字 reuse**（跨方法論共用規則列形——
  #   REV1 §4.5 宣稱在此以碼形自證）
  ref: publish-then-verify
```

**附錄 SQ-4 spawn→work（端點＝事件 kind 本身，第四形態軸）**：

```yaml
- rule: spawn-then-work
  before: { event: { kind: worker_spawned } }
  after:  { event: { kind: tool_call } }
  associate: [ {match: equality, a_key: field: trace.worker_id, b_key: field: trace.worker_id,
                context: any} ]                          # 探針 D：spawn 事件 trace.worker_id＝child id
  between: absent                                          # 純排序陳述
  cite: "collector/mapper.py:255,310-314"
```

### 4.2 形態覆蓋自證（同引擎、參數互異）

| 維度 | D1 | D2 | D3 | D4 | SQ-4 |
|---|---|---|---|---|---|
| 端點域 | occ×occ | event×occ | event×occ | event×occ | event×event |
| 命令同異 | 同/相似 | **跨**命令 | **跨**命令 | 跨命令 | 無關內容 |
| 鍵形 | command／tokens 對稱 | tokens 對稱 | **非對稱**（path 欄×命令 token） | 欄位等值 | 欄位等值 |
| between | require | forbid | **require∧forbid** | forbid-only | 缺席 |
| 失敗語義 | 降解列 | 零列 | 兩式並存 | 零列 | 零列 |

五規則 × 五種特徵組合，**全部落在 §2-§3 同一套 predicate/clause/
between 詞匯**；核心引擎讀結構不讀詞彙（R-9 lint 沿 REV1 §4.4）。

### 4.3 負控制語料（owner：每域 ≥1「條件不成立→無列」語料形）

| # | 語料（事件表，seq 序） | 規則 | 預期 | 殺什麼假設 |
|---|---|---|---|---|
| N1 | `pytest`→fail；edit `a.py`；`pytest -x`→pass（**無**先前同群失敗列於該群 worker） | D1 tier-3 之外：同群內無 failed | 配對落 similar tier 的對照由 :317-335 正控制把關；此臂＝失敗在前**他**群→complete=true 但 strength=inferred | 「只有同字串命令才算鏈」 |
| N2 | `pytest`→pass（從無失敗） | D1 | **零列**（無 before 命中）；tdd 欄仍 green-only（投影相容） | 「綠必帶紅」 |
| N3 | publish v1.2.3；verify `npm view pkg@1.9.9` | D2 | **零列**（token overlap 空集） | 「時間近就算同物」 |
| N4 | publish；**中間 artifact 改發佈物**；verify | D2 | 零列（forbid violated＝作偽） | 「forbid miss 也只是降級」 |
| N5 | write `docs/x.md`；link-check 只提 `docs/y.md` | D3 | 零列（非對稱鍵 miss） | 「同流就算關聯」 |
| N6 | write x.md；git commit；**artifact src/a.py**；linkcheck pass | D3 | 零列（forbid 命中源碼寫） | require∧forbid 的 conjunction 獨立性 |
| N7 | merge；**artifact src/z.py（窗內）**；ci pass | D4 | 零列（hygiene 律作偽）——但**ci occurrence 仍上 verifications 面**（FACT 閘，兩制並存 §5.3 句） | 「斷言失敗連事實都抹掉」 |
| N8 | spawn w1；w2 先工作 | SQ-4 | w1 的首個 work 才成列；w2 工作不配對 w1 之 spawn | 「同 run 即同情境」 |

正控制對應物＝baseline.txt §4 四張 pytest 表（既有）＋ D2-D4 各一列最小綠例
（實作刀 T12/T13 fixture 載體）。**「條件不成立＝零列永不輸出負判定
行」** 定律沿 REV1 §2.2(vi)（§11 unobserved 非負面＋鐵律 2），N1-N8
即其機械化。

### 4.4 通用性核心承諾與反證設計

- **零方法論核心分支**：引擎代碼路徑由 (端點域, clause 形, between
  鍵) 決定，不由任何字串值決定；X3 allow-list 釘（REV1 §4.4）擴至
  sequences 詞表——方法論詞只準住在**宣告列的 pattern/cite 資料位**。
- **fakeci 反 TDD 專形 fixture**（REV1 §4.3 沿案）：sequences-only、
  lines=[]——若其出欄需改一行核心，§4.2 表作廢（證偽裝置）。

---

## 5. 交付物細節

### 5.1 dataclass 草形（PROPOSAL——實作刀落碼時受此約束）

```python
# argus/profiles/__init__.py 增補（擬）：
_ROW_SLOTS["grammar"]["sequences"] = (
    ("rule", "before", "after", "associate", "cite"), ("between",))
# associate 元素＝dict{match, a_key, b_key, context}，註冊期遞歸 lint：
#   keyexpr 路徑 ∈ §2.2 表（閉集）、regex 可編譯（_REGEX_SLOTS 擴一行
#   "associate": 深路徑）、clause list 非空、tier 單調（同檔只準一次）。
@dataclass(frozen=True)
class SequenceObservation:      # 引擎輸出行（上屏前純資料）
    rule: str; before_event_id: str; after_event_id: str
    seq_from: int; seq_to: int
    strength: str               # confirmed|inferred（closed）
    complete: bool              # require ∧ context 全過
    between_evidence: tuple     # require 命中者 event_id（可空）
    degraded: tuple             # §3.6 原因碼，可空；欄缺席≠[] （iron law 2）
    cite: str
```

上屏欄形（wire）＝`<id>_evidence.sequences: [SequenceObservation]`，
additive、absent-by-default；openapi 新 key 族 RE-PIN 屬實作刀，本刀
不碰 contracts（§8）。

### 5.2 綁定/視窗 worked example（假事件表→裁決）

**例 A（重複失敗，D1）**——seq 列：`call₁ pytest→fail(e2), call₃ pytest→fail(e4), edit src/calc.py(a), call₆ pytest→pass(e8 twin ec=0)`：

| B | tier | A* | window require | row |
|---|---|---|---|---|
| occ₁(failed) | — | — | — | 不發（B 須命中 after=passed） |
| occ₃(failed) | — | — | — | 同上 |
| occ₆(passed) | 1（同命令∧同流） | occ₃（max seq） | {a} ∋ (seq₃,seq₆) | confirmed∧complete，red 引 e4；e2/e4 的事實仍在 verifications occurrence 行（不吞，§3.3） |

**例 B（跨命令同物，D2）**——`push app@1.2.3(seq₅), edit 發佈物(seq₆), verify app@1.2.3 pass(seq₈)`：
tier 1 相容（token∋1.2.3）→ 配對 (₅,₈)；forbid 命中 seq₆ → **零列**
（§3.4 不對稱律；同 corpus 若無 seq₆ → 列 emit，inferred∧complete=true）。

**例 C（tier 遞補，legacy :317-335 逐字）**——同流、命令 `-x` 尾差：
tier1 空（字串不等）→ tier2 命中（token `tests/test_a.py` 重疊）→
A*=e2，strength **inferred**、complete **true**——與釘 `tdd=={red-green,
inferred}` 同解（X1 複寫例）。

### 5.3 邊界條件＋負控制測試矩陣（實作刀 T 序補列）

| 測 | 內容 | 釘 |
|---|---|---|
| M1 | 視窗端點雙開：A 窗內自身重放事件（同命令二次 fail 恰在 A* 前）不誤計 | :1139 逐字 |
| M2 | require-miss→降解列 ∧ forbid-hit→零列（§3.4 表兩臂） | N4/N7 |
| M3 | shuffle 重放：任意輸入序 → row 集 byte-identical | 探針 B、MEP §4-5 |
| M4 | occurrence 錨＝call.seq 而 verdict_event＝result id | :1064/:1066 |
| M5 | context_gate root-fallback：單流（無 worker 欄）語料 → same_stream 恆真，與 legacy 輸出同解 | :1036 |
| M6 | N1-N8 全臂零列斷言 | §4.3 |
| M7 | payload 欄名 typo → register() ValueError（非零命中） | :231-236 |
| M8 | `occurred_at` 於排序位引用 → lint 拒（§2.4 無語義位＝結構保證，此測釘「無法開此口」） | §2.4 |

（M 矩陣併入 REV1 §5.4：T6′ 吸收 M3，T11 吸收 §5.4 第 3 步雙面釘，T12/T13 不變。）

### 5.4 legacy 引擎 generalization 路線（subsume-not-compete；X1 滿足路徑）

1. **抽骨架**：`steps.py` 內把 :1034-1068（occurrence 表構造）保留原位；
   :1108-1159 鏈段參數化為 `_chain_walk(green_occ, pool, clauses,
   window_pred, context_gate)`——**函式即引擎**，宣告列是其參數。
2. **內建列**：`fix-chain-builtin` ＝ §4.1 D1 之碼化預設（不進任何
   profile；是引擎的 legacy 兼容錨，cite 凍結 :1108-1160）。
3. **X1 釘滿足路徑（雙面）**：(a) pytest 四表
   `test_v0071_verification.py:257-335`（green-only/紅綠完鏈/跨 worker
   斷鏈/相似命令，探針 E 證實真釘書在此）跑 `_chain_walk` 輸出 ==
   現態 `tdd` dict 逐欄等；(b) golden 44 腿（含 famB/famC 兩 `cycle:
   "none"` 腿，探針 E）aggregate `040c9591` 零漂移——tdd 欄由
   「per-group max-seq 投影」（§3.3 求值域）複寫，**非第二引擎**。
4. **順序**：先 refactor（行為零差，全套 1235 綠）→ 再參數化內建列
   → 再開 `sequences` 槽＋lint → 再 fakeci/D2-D4 fixture。每步獨立可
   bisect。
5. 若 owner 採 §3.3「超集投影」：tdd 欄組裝碼（:1108-1160）刪除，由
   引擎輸出投影而成——同 commit 必附 (a)(b) 雙釘，否則退回等價內建
   列方案（PROPOSAL，待裁）。

### 5.5 表達力擴張的誠實評估（owner：語言若不足要算帳）

| 候選擴展 | 需求檢查 | 判定 |
|---|---|---|
| 計數（≥N，如「兩次 approve」） | 四域無一需要；require≥1 已覆蓋「有」 | **不發**；escape hatch＝declare-then-intersect（宣告兩條規則＋conformance 釘其交集語義），成本 0 核心行，未來加 `min_count` 鍵向後兼容 |
| 窗層否定（NOT(exists A→B)） | N4/N7 的 forbid 已是其正形 | 不發（forbid＝否定的存在量詞，語義完整） |
| 遞移綁定（A→B→C 鏈） | 四域皆二元律；鏈可拆兩列規則＋共享端點 occurrence | 不發；真需求時加 `chain_of: <rule>` 鍵（引用已發列端點），**現在加＝為不存在的需求付決定性複雜度**（§3.3 演算法會多收一層） |
| 單射配額（每 A 至多一 B） | 無域要求；FACT :1122/測例 e2 雙引反證 legacy 特意**不做**消費 | 不發，§3.5 記錄 |
| `const()` 鍵表達式 | 無域使用 | 保留字不實作（§3.2 已標） |
| worker 欄跨 carrier 可用性 | — | **UNVERIFIED**（X4 沿帳：本沙箱無第二 carrier 事件源；fake-runtime 臂可否造 worker 欄＝實作刀盤點項，不可則該域該檔欄缺席，§20 雙臂不對稱登記法） |

## 6. 與 REV1 的差異清單（就地取代聲明）

| REV1 段 | 本刀處理 |
|---|---|
| §2.2 槽行形（associate enum、between enum、repeat 鍵） | **取代**：§3.1-3.2（repeat 刪除；二者降為糖） |
| §2.2 predicate 縮寫（check_pass/row:/cmd≈） | **形式化**：§2.1-2.3 全表，零縮寫殘留 |
| §2.2 (iv)「一個 occurrence 對一條規則至多綁一次」 | **更正**：單值在 B 側，A 可重用（§3.3，FACT e2 雙引） |
| §2.2 (vi)「條件不成立零列」 | **細化**：pair-miss/require-miss/forbid-hit 三態（§3.4），require-miss 是降解列非零列——與 legacy `red-green-incomplete` 同解所需的必要修正 |
| §2.3 SQ 表 | 保留為例，形式全文移至 §4.1（含 D3 非對稱鍵、D2/D4 between 新形） |
| §4.4 X1 釘 | **加嚴**：§5.3 雙面釘（golden legs 只 pin `none` 態——探針 E 的新實證） |
| §3 (E-2)、§4.1 (E-3)、§5.4 T 矩陣 | **原樣沿用**，本刀零觸碰（owner 明令） |

## 7. 未決/開放問題（如實帳，續 X 帳序）

| # | 項 | 去向 |
|---|---|---|
| X7 | §3.3 求值域「超集投影 vs b_scope 鍵」需 owner 裁 | 本刀 PROPOSAL＝超集；實作刀前裁決 |
| X8 | D3 `a_key: field(payload.path)` × `b_key: tokens(command)` 的非對稱鍵使 lint 面加倍（鍵形×2） | 實作刀以 `_check_rows` 遞歸承接，成本已計 |
| X9 | `any_of` 一層巢狀與 tier ladder 的表達力重疊（可互相模擬） | 保留兩者：any_of 為欄內邏輯、ladder 為強度語義——合併會丟強度；如實登記張力 |
| X10 | Trunk-Based/CI/文檔域的詞表 pattern 皆為示形佔位，**無真實 cite 樣本**（本倉無此類 run） | 沿 X6 律：實作刀補 cite 律不動——D2-D4 以 fakeci 合成語料先行 |
| X11 | 規則列間共享 occurrence 表→未來若 occurrence 構造改動（如 R15 表擴容）會同時改所有 sequences 規則語義 | 此為 X1 單一引擎律的**代價面**，誠實入帳非 bug |

## 8. 本刀紅線自證（docs-only）

- 觸碰檔全集（＝git diff 名冊）：本檔、`docs/evidence/v011-e1-seq/`
  （baseline.txt、probes.txt、golden 兩 tdd 腿轉錄）、
  `2026-12-07-argus-v0011-ledger.md`（本刀行）。**代碼/contracts/
  openapi/web 零觸**；探針全為 throwaway 進程（只讀 fixtures＋golden
  harness 輸出到 /tmp），repo 無殘留。
- 基線：tip 490c93d 新規實跑 44/44 `040c9591`、14、1235+1（§1.1；
  12/08 修訂刀腿僅作對照）。
- opencc：新增內容零簡體（s2t 反查核對附於 report）。
- 批准邊界：§3 槽形/§5.4 路線/§3.3 求值域/X7-X11 屬 owner 裁——本刀
  不翻旗、不實作、不註冊；REV1 的 E-1「外部化既有律」中心判定**維持**，
  本刀是其形式化完工，非再改框。
