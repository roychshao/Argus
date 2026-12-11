#!/usr/bin/env python3
"""Splice REV2.2 §6.1 and §13 into the design doc (full-section replacement)."""
import pathlib
P = pathlib.Path("/workspace/artifacts/argus/docs/architecture/profile-specification-v1.md")
doc = P.read_text(encoding="utf-8")

SEC61 = '''## 6.1 FIELD_DOMAINS：唯一生成鏈與完整 Entry Roster（REV2.2）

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
| `ref` | 引用 `<kind>:<id>` | `targets`（§3.0 矩陣列允許 kind＋存在性律） |
| `prose` | 人讀文字（永不進匹配） | `max_len`（必填）＋plane=display |
| `list<T>` | 同型列表 | `T`＋`max_items`；空表＝`[]` 合法僅當條目註明 |
| `table<T>` | 內聯子表 | `fields`＝同規則遞迴（鍵封閉 `additionalProperties:false`） |

**presence 修飾（與值域正交）**：`required`（缺＝紅）／`optional`（缺席=
unspecified，合法）／`conditional-on:<pred>`（谓詞由本表其他欄判定，如
`conditional-on: requiredness=conditional`）。**值域只在鍵存在時檢查**。

**巢狀結構規範**：block → slot → row（可引用行必帶 `id`）→ field；
array-of-tables=rows、inline table=sub-fields、scalar slot=直接鍵。

**完整 Roster（六區塊，碼現物/v2新 如標）**：

| block.slot.field | type | presence | value_domain | plane | 出身 |
|---|---|---|---|---|---|
| meta.version | int | required | bounds [1,∞) | S | 碼現物 |
| meta.id | str | required | `^[a-z][a-z0-9-]*$`，全域唯一 | S | 碼現物 |
| meta.stability | enum | required | {candidate, development, stable} | S | 碼現物 |
| meta.display_name | prose | optional | ≤80 | D | 碼現物 |
| meta.labels | table[str→str] | optional | 值≤120；v2 檔禁新 key（承載遷入具名欄） | D | 碼現物·v1 遺留 |
| meta.view_hints[] | table | optional | 鍵封閉：lane_by∈{worker,role}、layout∈{rail,dag,strip}、tone∈{ok-first,risk-first}、emphasize=list<ref node>（各≤16 項） | D | 碼現物（死欄激活，§4a） |
| meta.description / purpose | prose | optional | ≤300 / ≤300 | D | v2新 |
| meta.applicability[] | list[prose] | optional | 每項≤120、≤8 項 | D | v2新 |
| meta.groups[] | list[str] | optional | `^[a-z][a-z0-9-]*$`（保留組例：bootstrap/meta——steps.py 現物詞表，profile 側僅陳述） | S | v2新 |
| meta.provenance.generated_by | enum | required | {hand-ported, model-generated, human-authored} | S | v2新 |
| meta.provenance.model | prose | optional | ≤120（生成器自述） | S | v2新 |
| meta.provenance.approved_by[] | list[prose] | optional | 每項≤200，帶日期形 | S | v2新 |
| identity.version | int | required | [1,∞) | S | 碼現物 |
| identity.declared_ok | bool | required | — | S | 碼現物 |
| identity.fingerprints[].id | str | **required（REV2.2）** | kebab，槽內唯一（§3.0 引用目標） | S | v2新 |
| identity.fingerprints[].pattern | regex | required | ≤512，compile 過 | S | 碼現物 |
| identity.fingerprints[].cite | str | required | 非空；observed-bytes→event id/路徑形，human-provided→人給出處 | S | 碼現物 |
| identity.fingerprints[].source | enum | required | {observed-bytes, human-provided} | S | v2新（S1） |
| identity.fingerprints[].reviewed_by | list[prose] | conditional-on: 非 candidate 檔且無 proof[]（S6 二選一） | 每項≤200 帶日期 | S | v2新 |
| identity.fingerprints[].proof[] | list[str] | conditional-on: 同上二選一的 alternate | 每項為機械證據引用（golden 檔路徑/event id/sha 形） | S | v2新（S6） |
| identity.fingerprints[].event_scope | enum | optional | {run_started, run_status, stage_marker, worker_spawned, worker_status, tool_call, tool_result, artifact, message}（VERIFIED：events.py KINDS 九值逐列） | S | v2新 |
| grammar.version | int | required | [1,∞) | S | 碼現物 |
| grammar.contract_paths[].id | str | required | kebab | S | v2新 |
| grammar.contract_paths[].pattern | regex | required | ≤512 | S | 碼現物 |
| grammar.contract_paths[].cite | str | required | 非空 | S | 碼現物 |
| grammar.lines[].id | str | required | kebab | S | v2新 |
| grammar.lines[].kind | enum | required | {task-complete, fix-round, ruling, parked, final-review, minor-deferred, ledger-identity}（VERIFIED：LEDGER_LINES 七值逐列） | S | 碼現物 |
| grammar.lines[].pattern / cite | regex / str | required / required | ≤512 / 非空 | S | 碼現物 |
| grammar.scripts[].id | str | required | kebab | S | v2新 |
| grammar.scripts[].name | str | required | `^[a-z][a-z0-9-]*$`，檔內唯一 | S | 碼現物 |
| grammar.scripts[].invoke_pattern / task_arg | regex | required / optional | ≤512 | S | 碼現物 |
| grammar.scripts[].cite | str | required | 非空 | S | 碼現物 |
| grammar.claims[].id | str | required | kebab | S | v2新 |
| grammar.claims[].kind | enum | required | 同 lines.kind 七值表（碼現物子集：task-complete；共用詞表=一個 enum 定義兩處引用，非第二張表） | S | 碼現物 |
| grammar.claims[].pattern / cite | regex / str | required / required | ≤512 / 非空 | S | 碼現物 |
| grammar.checks[].id | str | required | kebab | S | v2新 |
| grammar.checks[].check | str | required | `^[a-z][a-z0-9-]*$`（**工具家族名非封閉 enum**——碼現物詞表 {build,lint,test} 不閉合，強列舉=假封閉；封閉性由格式＋cite 承擔） | S | 碼現物·REV2.2 更正 |
| grammar.checks[].tool | str | required | `^[a-z][a-z0-9._-]*$` ≤40（碼現物 12+ 值家族同款命名法） | S | 碼現物 |
| grammar.checks[].pattern | regex | required | ≤512 | S | 碼現物 |
| grammar.checks[].requires_zero_failure | bool | optional | 預設 false | S | 碼現物 |
| grammar.checks[].node | ref | optional | targets={node}（綁定驗證所屬步驟） | S | v2新 |
| grammar.checks[].cite | str | required | 非空 | S | 碼現物（_ROW_SLOTS 列 optional→v2 升必填，§7-A2 案） |
| workflow.version | int | required | [1,∞)；v2 檔=2 | S | 碼現物 |
| workflow.nodes[].id | str | required | kebab，槽內唯一 | S | v2新 |
| workflow.nodes[].kind | enum | optional | {task, gate, fork, join}；預設 task | S | v2新 |
| workflow.nodes[].label | prose | optional | ≤80 | D | v2新 |
| workflow.nodes[].purpose | prose | optional | ≤300（brief 一.3「步驟目的」的正式落點——§1 row3 裁決） | D | v2新 |
| workflow.nodes[].done_when[] | list[ref] | optional | targets={artifact, check}（完成條件引用形，禁自由文字） | S | v2新 |
| workflow.nodes[].check_ref[] | list[ref] | conditional-on: kind=gate（≥1） | targets={check}；L6 | S | v2新 |
| workflow.nodes[].requiredness | enum | optional | {required, optional, conditional, unknown}；conditional⇒done_when 內 condition_ref 同規則 | S | v2新 |
| workflow.edges[].from / to | ref(node) | required | 端點必存在（L1） | S | v2新 |
| workflow.edges[].kind | enum | required | {sequential, parallel, branch, retry, rollback} | S | v2新 |
| workflow.edges[].on | enum | conditional-on: 源節點 kind=gate 的出邊（L6：每條必帶）；非 gate 出邊禁現 | {pass, fail} | S | v2新 |
| workflow.edges[].condition_ref | ref | conditional-on: kind=branch | targets={check, quality, node}（§3.0 條件代數） | S | v2新 |
| workflow.edges[].max_attempts | int | optional | bounds [2,∞) | S | v2新 |
| workflow.artifacts[].id | str | required | kebab | S | v2新 |
| workflow.artifacts[].node | ref | optional | targets={node} | S | v2新 |
| workflow.artifacts[].requiredness | enum | required | {required, optional, conditional, unknown} | S | v2新 |
| workflow.artifacts[].condition_ref | ref | conditional-on: requiredness=conditional | targets={check, quality, node} | S | v2新 |
| workflow.artifacts[].carries | table | required | `fields: {kind: enum{path,line,script,check,claim,event}; ref: 依 kind 判——行類→該 kind 槽存在 id；event→kebab 產物類型名（格式封閉，碼現物 ArtifactPayload.kind 非 enum，VERIFIED）}`；鍵封閉 | S | v2新 |
| workflow.artifacts[].purpose | prose | optional | ≤200 | D | v2新 |
| workflow.quality[].id | str | required | kebab | S | v2新 |
| workflow.quality[].statement | prose | required | ≤300（呈現文本；強制語義全住 enforced_by） | D | v2新 |
| workflow.quality[].enforced_by | ref | optional | targets={check, claim}（L8；缺席=不強制，UI 標 Unspecified） | S | v2新 |
| workflow.roles[].role | str | required | `^[a-z][a-z0-9-]*$`（角色名；UI 顯示名=陳述於 responsibility） | S | v2新 |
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

'''

SEC13 = '''## 13. Entry Value Constraints（REV2.2 重整——presence 與 value_domain 分離）

**原則**：profile 檔每個 entry 的合法值是**資料不是口頭法**；Argus 永不
補值，客戶端模型永不越界。全部規則住在 §6.1 型別系統＋FIELD_DOMAINS 一張
表；本節只定驗證次序與錯誤接口。

**13.1 兩組獨立規則（REV2.2 結構重整）**：
- **Presence 規則**（鍵在不在）：`required` 缺鍵＝紅；`optional` 缺鍵＝
  unspecified（合法，UI 渲染 chip）；`conditional-on:<pred>` 由 pred 欄
  （同 row 其他鍵）決定——predicate 只准引用本表欄位值，不准引用外部狀態。
- **Value_domain 規則**（鍵在時值合不合法）：type → enum values → format
  regex → bounds → ref targets（存在性另立 V3 層）。presence 通過才有
  value_domain 檢查——**兩組規則永不分離於任何一個欄位，但各自單源**。
- 型別與巢狀結構的正式定義見 §6.1 型別系統表（原 REV2.1「四元組」并入：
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
  "node":          {"type": "ref",  "presence": "optional", "targets": ["node"], "plane": "S"},
  "requiredness":  {"type": "enum", "presence": "required", "values": ["required","optional","conditional","unknown"], "plane": "S"},
  "condition_ref": {"type": "ref",  "presence": "conditional-on: requiredness=conditional", "targets": ["check","quality","node"], "plane": "S"},
  "carries":       {"type": "table","presence": "required", "fields": {
      "kind": {"type": "enum", "presence": "required", "values": ["path","line","script","check","claim","event"]},
      "ref":  {"type": "str",  "presence": "required", "format": "依 kind 選槽：行類=KEBAB 且該 kind 槽存在此 id；event=KEBAB 產物類型名"}},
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
carries = { kind = "path", ref = "sdd-plan-root" }
```
```json
{"$comment": "JSON Schema 面——由 gen_profile_schema.py 對上條目的機械投影（非手寫）",
 "workflow.artifacts": {"items": {"properties": {
   "id": {"type": "string", "pattern": "^[a-z][a-z0-9-]*$"},
   "node": {"type": "string", "pattern": "^node:[a-z][a-z0-9-]*$"},
   "requiredness": {"enum": ["required","optional","conditional","unknown"]},
   "condition_ref": {"type": "string", "pattern": "^(check|quality|node):[a-z][a-z0-9-]*$"},
   "carries": {"type": "object", "properties": {
       "kind": {"enum": ["path","line","script","check","claim","event"]},
       "ref":  {"type": "string", "pattern": "^[a-z][a-z0-9-]*$"}},
     "required": ["kind","ref"], "additionalProperties": false},
   "purpose": {"type": "string", "maxLength": 200}},
 "required": ["id","requiredness","carries"], "additionalProperties": false}}}
```
（存在性核對（ref 目標行存在）超出 JSON Schema 表達力，住 V3 層——
schema 管形，loader 管義，這是 §2「JSON Schema 不當執行期驗證器」的
原語，未動。）

**驗證次序（載入門）**：V1 型別＋presence → V2 value_domain（enum/format/
bounds）→ V3 ref 存在性＋§3.0 矩陣（全檔掃完才查，報錯含建議集）→
V4 圖律 L1–L9＋L7′＋T 律 → V5 plane 紀律（D-plane 文字現蹤 S 邏輯=紅；
唯一例外 conformance.provenance 已登記）→ V6 授權閘（非 candidate 檔逐條
proof[]∨reviewed_by，S6）。六層全過才進 registry；任何一層紅＝整檔拒絕，
**沒有部分接受**。

'''

i0 = doc.index("## 6.1 FIELD_DOMAINS")
i1 = doc.index("## 7. 需要 OWNER 修訂的法律條款")
doc = doc[:i0] + SEC61 + doc[i1:]
j0 = doc.index("## 13. Entry Value Constraints")
j1 = doc.index("## 14. REV2 修訂登記")
doc = doc[:j0] + SEC13 + doc[j1:]
P.write_text(doc, encoding="utf-8")
print("spliced; lines:", doc.count("\n"))
print("sec61 len:", len(SEC61), "sec13 len:", len(SEC13))
