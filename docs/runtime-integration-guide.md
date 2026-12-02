# Argus Runtime 整合指南（v0.0.4 T1）

> 本指南是**反向写成**的：先有 `tests/fixtures/fakeruntime/`（一支完整、
> 可丢的「第二 runtime」证明件），再把它的每个动作翻成规则。所有陈述都以
> 该 fixture 与其测试 `tests/test_extensibility_fake_runtime.py` 为准——
> 两者是本文件的事实来源，改 fixture 必须同步改这里。

## 0. 设计裁决（为什么是这个形状）

- 採 **Strategy + Registry**（design spec §1 明令）：`runtime_id →
  RuntimeSpec` 一张显式注册表。不用 template method（管線各段已由
  contracts/ 冻结，再多一层是负担），不用 plugin/entry-point 框架（显式
  `register()` 呼叫就是全部机制，可 grep、可 lint）。
- **加 runtime ＝ 加檔，核心零改動**——这不是口号，是 CI 证明：proof 测试
  以 sha256 断言 `argus/backend/storage.py` 与 `argus/backend/app.py` 与
  BASE 473cc66 逐字节相同（`test_zero_core_diff_promise`）。
- **import 方向鐵律**：`argus/backend/` 之下唯一准 import
  `argus.runtimes.*` / `argus.adapters.*` 的檔案是
  `argus/backend/runtimes_registry.py`（AST lint：
  `tests/test_import_direction.py`，相对 import、`from .. import x` 属性式、
  `importlib.import_module('…')` 字面量三种写法都查）。
  **Caveat（v0.0.4 T3 carry）**：lint 是静态的——**computed-string 间接**
  （如 `importlib.import_module("argus.runtimes." + name)`）会躲过 AST
  检查。今日没有任何注册者这样写；把这种写法纳入侦测的 runtime 级 CI
  tripwire 排入 v0.0.5，目前该面靠 code review 守。
- hermes 的注册走**和第三方完全相同的公开 API**：
  `argus/backend/normalizers/hermes.py` 在 module 尾端自调
  `runtimes_registry.register(RuntimeSpec(...))`。之所以选「自我注册」而非
  「registry 内显式 wiring」：wiring 会让 registry import 它的被注册者，
  反了 lint 要保护的依赖方向，且制造 registry↔normalizer import 循环。

## 1. 你要提供的四件套

以 `tests/fixtures/fakeruntime/runtime.py` 为模板，每一项都对照真实件
`argus/backend/normalizers/hermes.py`。

### ① Reader（历史读取器）→ `spec.read`

`read(home, dataset_id)` 是 generator，**逐列 yield RawEvent 形 dicts**：

```python
{"raw_id": f"raw://{dataset_id}/{events.new_event_id()}",  # 临时 id，
 #   importer 会按 ruling R1 用 manifest id 替换——保持语法即可
 "received_at": <ISO-8601 str>,
 "dataset_id": dataset_id,
 "runtime": RUNTIME_ID,          # 与 spec.runtime_id 一致，逐字进 raw 表
 "native_id": <str>,             # 你的源行稳定标识
 "payload": {…},                 # 源数据 VERBATIM，不许改写/摘要
}
```

纪律：payload 是全文（§Full-Text——指纹扫描只读 raw twin，canonical 侧的
excerpt 有截断上限，见 §4 gaps）；`home` 是不透明定位物（hermes 拿目录读
state.db；fakeruntime 忽略它）。没有 state 可读时 yield 零行、如实返回，
不造行。

### ② Normalizer → `spec.canonicalize`

`canonicalize(raw)` 每 raw 列返回 **0..n 个 CanonicalEvent dict**，
缺 `event_id` 与 `seq`（R1/R4 归 importer）。每事件形如：

```python
{"occurred_at": <ISO str>,
 "source": {"runtime": RUNTIME_ID, "native_id": …, "native_type": …,
            "raw_ref": raw["raw_id"]},        # raw:// 语法，iron law 3
 "trace": {"run_id": …},                      # worker_id/stage_id 可选
 "kind": "message" | "tool_call" | … ,        # contracts 冻结枚举
 "payload": {…}}                              # 每 kind 的 additionalProperties:false
```

过 `CanonicalEvent.from_dict` 铁律是**你的责任**（门的 400 会原样退回）。
没有稳定载体就**不发**该 kind（iron law 2：宁缺毋造）——fakeruntime 因此
不发 artifact；状态证据缺失时 `status: "unknown"`，绝不默认 `done`。
截断（text 2000/args 200/…）是 canonical 侧纪律，全文永远经 raw_ref 回跳。

### ③ Activity map → `spec.maps_dir` + `spec.mapping_version`

资料档 `maps_dir/<runtime_id>.toml`（**数据，不是代码**）：

```toml
mapping_version = "fakeruntime-v1"   # §Version：词汇表变动要 bump

[tool]
fake_read = "READ"                   # 封闭词汇十字：READ WRITE EXECUTE
                                     # TEST VCS SPAWN REVIEW COMMUNICATE
                                     # META UNKNOWN
```

规则（§Mapping，已收进 registry 通用加载）：**未列名一律 UNKNOWN**，
不做名字相似度猜测；表外类别值视同未列。工具 kind 判断走 canonical 词汇
（`tool_call`/`tool_result`，registry `TOOL_ACTIVITY_KINDS`），任何 runtime
注册了 map 就自动获得 activity 索引——这正是收攏前 `if runtime !=
"hermes"` 分支挡掉的东西。

### ④ Fingerprint slice → `spec.fingerprints`

`{adapter_id: 已编译 regex}`。扫描对**每个事件的 raw twin 全文**做
`findall`（§Evidence/§Full-Text）；命中 → 该方法论成为 run 的
methodology（多命中按 id 字典序，确定性）。声明式通道（declared.toml）
只在名字**已注册**于 FINGERPRINTS 时才 corroborate。

```python
fingerprints={"fakeruntime": re.compile(r"fakeruntime:[a-z]+")}
```

adapter_id 命名空间是**全局的**：注册与别人不同 pattern 的同名 id 会被
`register()` 掷 ValueError 拒绝（先验证后变更，不留半个状态）。

### 附：import 门需要的三个辅助函数 + warn

| 字段 | 作用 | 缺席（None）时 |
|---|---|---|
| `native_type_of(payload)` | manifest key `<type>:<id>`（R1 幂等重 import） | 该 runtime 的历史 import 被 `import_home` 掷 ValueError 拒绝 |
| `context_from_raws(raws)` | 只用 raw 表重建跨列事实（RF3 replay 等式） | 以 `{}` 重放——你的 canonicalize 须容忍 |
| `row_order(raw)` | R4 seq 决胜，**必须** `(int, float, str)` 形 | 该 runtime 的行诚实排在所有已注册行之后 |
| `warn(message)` | 拒绝/降级的如实账本 | 落 module logger.warning |

## 2. 注册点

```python
from argus.backend import runtimes_registry

runtimes_registry.register(runtimes_registry.RuntimeSpec(
    runtime_id="myruntime", canonicalize=…, read=…, …))
```

- built-in（hermes）＝被注册档自我注册在 module 尾；`runtimes_registry.py`
  尾端 import `.normalizers` 保证任何 import 顺序都注册完成（七种入口
  顺序全测过，状态收敛一致）。
- 第三方 = 你的包（在 `argus/` 树**外**，如 plugin 或独立 pip 包）import
  `argus.backend.runtimes_registry` 并呼叫 `register()`。注册要发生在
  该 runtime 的数据**进门前**；没赶上也不要紧——见 §3。
- 没有自动发现扫描，也不会有：显式一行，grep 得到。
- **CLI 現實（v0.0.4 T3 carry，修正 T1 report 的措辞）**：importer CLI
  （`python -m argus.backend.importer <home> [--dataset-id X] [--store P]`）
  **没有 `--runtime` 旗标**，走的是 `import_home` 的 `runtime="hermes"`
  default——CLI 面是 hermes-only。注册你的 runtime＝**in-process**：你的
  包 import `runtimes_registry.register()` 落一行动作后，程式呼叫
  `import_home(store, home, runtime="你的id")` 才走得进門。要 CLI 化是
  v0.0.5 的 additive 项目，今天的文件别假装它有。
- **註冊生命週期（v0.0.4 T3 carry）**：把注册想成**在 app build 之前**
  完成——`create_app`/`build_app` 起來-serving 之後才 hot-add（或
  unregister）一個 runtime，管線各段「下一次查表就會看到你」，但這個
  mid-flight 狀態**沒有任何測試覆蓋，不在設計內**（import 門與 per-call
  lookup 恰好逐次查 registry，所以行为是「未规划但通常可用」——别依赖）。
  对称地，unregister 之後進行中的讀取也不會炸（§3 降级表）。
- **map 快取 staleness（v0.0.4 T3 carry）**：`maps/<runtime>.toml` 是
  **每 process 每 runtime 讀一次**（v0.0.3 語義原樣搬進 registry 的
  `_TOOL_MAP_CACHE`，design §1 cache = by design）。跑服務時改檔**不會**
  生效——除非 `register()` 同 runtime_id 重注册一次（替換流程會 drop 該
  runtime 的快取條目）或重啟程序。這是特性不是 bug：map 是版本化資料
  （§Version bump mapping_version），熱重讀屬 v0.0.5+。

### reader_hint 的消費點（T3 裁定：暫 N/A，理由入檔）

`RuntimeSpec.reader_hint` 目前**沒有產品消費點**——T3 是它自然的候選
（「/stats 或 instance 面列 registry 註冊的 runtime ids」），但 design §3
pin 死的 StatsResponse 沒有 runtime roster 欄，而往 InstanceInfo 加欄**抵觸
本修正案「既有 schema 零變動」的约束**（capabilities touch 需 owner 另批）。
所以 reader_hint 維持「provenance/debug字串-only、永不 dispatch」語義
（registry dataclass 註解即此意）；消費點（例如未來 instance 面
`registered_runtimes: [{id, reader_hint}…]`）列為 v0.0.5 的 additive 候选，
到時連同 capabilities 表述一起送 owner。

## 3. 語義缺席时会发生什么（如实清单）

| 情况 | 系统的行为 | 系统的**不**行为 |
|---|---|---|
| runtime id 完全未注册，事件走 live `/ingest` | canonical + raw 两面照收（事实在契约词汇内，与 runtime 无关）；API 可查、列得、读得到 | 不建 activity 行（无 map）；methodology → `unrecognized`；绝不因未知 id 400/500 |
| 未注册 runtime 的存量 raw 行 | `derive_all` 跳列并 log warning——fact 面原样在库 | 不猜 normalizer、不产 canonical |
| 未注册 runtime 走 `import_home` | **掷 ValueError（响亮）**——import 不能为没读器的源造行 | 不静默空转 |
| 注册了但 `fingerprints={}` | 事件照索引；methodology 除非 declared 命中别的已注册 id，否则 `unrecognized` | 不做名字推断 |
| map 缺档 / 坏 TOML / 表外值 | 整表视同空 → 全部 UNKNOWN（§Mapping：map 失败＝未列）；ingest 不中斷 | 不 raise、不重试 |
| hermes 被 `unregister()`（mutation 证明） | 系统降级：runs 仍列得读得（事实在库），interpretation 只出 `unrecognized`；import 门拒 hermes | 不 crash、不伪造归因。证据：`test_hermes_deregistration_degrades_honestly` |

## 4. fakeruntime 的已知缺口（诚实样板）

- 无 worker 面：不发 `worker_spawned`/`worker_status` → query 面永远单
  root stage。你的 runtime 要子 worker 就照 hermes normalizer 的 FK-walk
  方式提供 trace 字段。
- 无 artifact / stage_marker：源格式无稳定载体——iron law 2，宁缺毋造。
- `context_from_raws` 返回 `{}`：事实全在行内，replay 等式平凡成立。跨列
  事实多的 runtime（如 hermes）才需要真实现。
- 不截断：corpus 全短文。canonical 侧 caps 是你的 duty，全文经 raw_ref
  回跳是 §Full-Text 的保证，不是你丢数据的许可证。

## 5. 测你自己的 runtime

照 `tests/test_extensibility_fake_runtime.py` 抄骨架，最少这五条：

1. **注册可逆**：`register()` 后 `spec_ids()`/`FINGERPRINTS` 有你；
   `unregister()` 后进程恢复原状（registry 与 FINGERPRINTS 是 process-
   global——teardown 不干净会污染别人的断言集，如
   `test_backend_interpretation` 钉死 built-in 指纹集合）。
2. **全管線**：`import_home(store, home, runtime=你的id)` → accepted
   计数、canonical 形状与 seq 连续、activity 类别（含一个未列名的 UNKNOWN
   路径）、`latest_interpretation` 的 methodology/evidence 指到
   **canonical event_id**（R-A）。
3. **API 面**：`/api/v1/runs`（含 `runtime=` 过滤）、detail（tools 配对）、
   `/api/v1/runs/{run_id}/events`、`/interpretation`、`/instance.dataset_ids`。
- canonical payload 欄位級形態（免走 400 迴圈）：`tool_call`=`ToolCallPayload{name, args_excerpt}`；`message`=MessagePayload{role, text…}；其餘九 kind 見 `contracts/argus-event-protocol.md` 欄位表（此處刻意不複製——單一事實源）。
4. **replay 等式**：`derive_all(store, dataset_id=…)` 与库内 canonical 相
   等（RF3）——这逼你的 `context_from_raws` 真正只用 raw 表。
5. **降级**：拿掉注册后重放 §3 表的行为（直接断言，别靠 log 目测）。

跑法：`python -m pytest tests/test_extensibility_fake_runtime.py -q`。
你的 integration 若需要动 `storage.py`/`app.py` 任何一行才绿——停，那说明
registry 介面缺了你要的一个槽位：开 issue 补 spec，而不是在核心塞
`if runtime_id == …` 分支（方向 lint 与 hash proof 会把这种写法当场打红，
两案都已在 CI 演过 mutation）。

## 附錄：Collector plugin 面（v0.0.5 T1，`collector/`）

Argus 自帶的第一方 push 集成：裝進 Hermes 的 plugin（`~/.hermes/plugins/argus-collector/`，
分發 runbook 於 T4），經**官方 observer hooks** 收事件 → `collector/mapper.py` 轉
Event Protocol → `POST /ingest`（`origin:"live"`，正門，契約零改動）；失敗落
`collector/spool.py`（本機 append-only JSONL，§5 發送端義務，T2 硬化）。

對映表（单一事實源＝`collector/mapper.py` 模組 docstring；鉤子欄位出處
[developer-guide/observer-hooks](https://hermes-agent.nousresearch.com/docs/developer-guide/observer-hooks)，2026-12-02 抓取查證）：

| hook | 產出 |
|---|---|
| `on_session_start` | `run_started`（child 身份改由 `subagent_start` 承擔——與 importer 臂 `_session_events` 同規則） |
| `pre_tool_call` / `post_tool_call` | `tool_call` / `tool_result` 成對（同 `tool_call_id`，承載於 metadata——payload 欄位集契約凍結）；`status∈ok\|error\|blocked\|cancelled` → `ok:bool` + metadata 鏡像 |
| `post_llm_call` | `message`×2（user/assistant；空側省略）——契約 kind 正好忠實，無需 UNKNOWN 規則 |
| `subagent_start` / `subagent_stop` | `worker_spawned` / `worker_status`（child_status 走 importer 同款 `status_map`，語義跨臂一致） |
| `on_session_end` | `run_status`（status 永在：completed→done、interrupted→interrupted、fail marker→failed、無證據→**unknown**，絕不默認 done） |
| `on_session_reset` | T1 不產事件，只記 FK 連結供 run_id 根走（對帳由 T3 接管） |

身份決定性：`run_id` ＝ root session id（`derive_run_id` ＝ importer 臂
`_root_of` 的同規則雙生；交叉驗證測試
`tests/test_collector_live_loop.py::test_same_session_same_run_id_across_arms`，
mutation 紅線：改成每事件隨機 uuid 該測試即紅）。`event_id` 源頭 mint
（`argus.events.new_event_id`，§ID/§Assignment Matrix live 列）；`raw_ref`
＝ `raw://live/<event_id>`。

F2 裁定（ledger 12/02）：`origin:"live"` 與隱私檔次 `tier` 放進既有
`CanonicalEvent.metadata`——openapi 該欄 `type: object,
additionalProperties: {}` 為**既有自由欄**，非 schema 凍結面；批次層
`origin` 欄（IngestRequest required）不變。contracts/ 零 diff。

fail-open 紀律：`plugin_entry.Collector.handle()` 包全部鉤子回呼——任何
collector 內部異常：宿主零傳播（測試注入八鉤子各炸一次）、事件落 spool
（`_undelivered_hook` 記錄，不靜默丟棄）、log 只名 hook＋exception 類別，
**絕不帶 payload 內容**。

### UNVERIFIED（GX10／沙箱 Hermes 首跑待核對——皆收斂於 `plugin_entry.py` 適配層）

- **U1** `register(ctx)` 是否傳設定面（plugin.yaml `config_schema` → ctx）；現行以 env/顯式 config 注入。
- **U2** child session 是否亦觸發 `on_session_start/end` 及其與 `subagent_*` 的順序（mapper 規則：已註冊為 child 者不產 run 事件）。
- **U3** `on_session_*`/`subagent_*` 欄位在不同 host build 的可得性（docs 措辭 "where available"／"role/status fields"）。
- **U4** `plugin_data_dir()`/`ctx.state` 持久面——spool 路徑現預設 `~/.hermes/plugin-data/argus-collector/spool.jsonl`。
- **U5** `on_session_reset` 後 state.db 是否以 parent FK 連結新舊 id（影響 run_id 根走與 importer 臂收斂點；T3 對帳定案）。

背景執行緒＝官方預期的 offload 模式（observer-hooks §Performance）；測試以
`background=False` ＋顯式 `pump()` 取決定性。

### T4 收尾追加（12/02）：分發、檔次、對帳面與實測延遲

- **分發 runbook 已在檔**：`docs/collector-install.md`（安裝步驟、env 設定面、
  GX10 驗證清單、cron 排程匯入 **DEPRECATED** 宣告＋一次性 onboarding
  回填保留、day-1 conflict 浪潮與 fact-sig 邊界表）。
- **隱私檔次 seam**：`collector/skeleton.py`。`CollectorConfig.tier`
  （env `ARGUS_COLLECTOR_TIER`，per-profile）＝ `full`（預設）|
  `skeleton`；mapper 與 reconciler **兩臂同一轉換**（否則跨臂 fact-sig
  永不相遇）。skeleton 只留結構欄＋指紋白名單（tool name、args 內
  marker 經 registry 即時指紋表抽取——未來方法論註冊即自動存活，本
  模組零改動）。誠實鏈：`metadata.tier` 標記＋既有 evidence 文字路徑，
  **後端/UI 零 diff**（`tests/test_collector_skeleton.py` 經真實門與真實
  掃描器驗證）。
- **對帳臂的 wire 形態**（消費方需知）：reconcile 推送走
  `origin="historical_import"`＋dataset `reconcile`（既有 enum＋dataset
  語法，零契約改動），事件層 `metadata.origin="reconcile"` 承載 provenance；
  `metadata.tier`/`profile` 兩臂同規。
- **delivered-ledger 有界化（C2）**：`delivered_ledger.jsonl`（spool 同目錄）
  未結束 run 全留（F-R1 讓位證據）、已結束 run 留尾 8 行、>5000 行觸發
  原子重寫——knob 在 `collector/config.py`；收斂真相由游標/清單/哈希腿
  守護，trim 永不丟失既有事實（`tests/test_collector_ledger_trim.py`）。
- **live e2e 延遲（同機環路，全速 hook 流＋真 uvicorn）**：
  hook→SSE 可見 **p50 13–28ms / p95 18–38ms**（120 事件×兩輪；
  `.superpowers/sdd-v005/latency.json`＋`e2e_v005.py` 可重跑）。
