# v0.0.5 Collector Recon — Hermes 侧推送怎么做到零侵入

> **给 Roy 的白话版**：我们想在跑 Hermes 的那台机器（GX10）上装一个「Argus 采集器」，
> 让 Hermes 一有动静（开会话、跑工具、子代理结束…）就**主动推**给 Argus 的 `POST /ingest`，
> 而不是像现在这样定时去翻 Hermes 的数据库。调查结论：
> **不用改 Hermes 一行核心代码就能做到**——Hermes 本来就有插件钩子（事件回调）和
> 「outbound webhook」（配置文件里写个 URL 就推事件出来）两种现成的推送口。
> 推荐做法：**装一个 Hermes plugin 当 collector**（钩子收事件→转 Argus Event Protocol→
> 带 buffer/retry 推送），再留一个 **state.db 游标对账回路**兜底（断线期间发生的事，
> 重启后从数据库原位补齐，一条不丢）。OTLP 那条路这次不需要走。
> 需要你拍板的问题在文末「开放问题」。
>
> 性质：RECON（只读侦察），无 commit、无代码改动。日期 2026-12-02（CST）。

---

## 1. Hermes 侧事实（全部有出处，标注 VERIFIED 者为本次实测）

### 1.1 插件/钩子面（docs 查证）

Hermes 有 **四套 hook 系统**（[Event Hooks 页](https://hermes-agent.nousresearch.com/docs/user-guide/features/hooks)开头对照表）：

| 系统 | 注册方式 | 运行位置 | 对 Argus 的意义 |
|---|---|---|---|
| Gateway hooks | `~/.hermes/hooks/<name>/HOOK.yaml + handler.py`（放文件即生效，trusted-by-placement，无 enable 名单） | **仅 gateway**（CLI/TUI/cron 不加载） | 事件粒度粗（`session:*`、`agent:start/step/end`），且漏掉 CLI 会话 |
| Plugin hooks | `ctx.register_hook()`（[Plugins 指南](https://hermes-agent.nousresearch.com/docs/user-guide/features/plugins)：目录放 `~/.hermes/plugins/<name>/`，`plugin.yaml` + `__init__.py`） | **CLI + Gateway 都跑** | **主推荐面**。Observer 契约见 1.2 |
| Shell hooks | profile `config.yaml` 的 `hooks:` 块指 shell 脚本 | CLI+Gateway+Desktop/TUI | 每事件 spawn 进程，不适合常驻 buffer |
| **Outbound webhooks** | `hooks.outbound:` 列表写进 `~/.hermes/config.yaml`——**零代码** | CLI + Gateway | 见下 |

**Outbound webhooks 细节**（同页 #outbound-webhooks 节）：可订阅整个 plugin-hook 事件集（`post_tool_call`、`on_session_end`、`subagent_stop`…），Hermes POST 签名 JSON（HMAC-SHA256，GitHub 风格 `X-Hermes-Signature-256`），body 内含 `delivery_id`（重放保护/去重键）与 `timestamp`。**投递语义是 best-effort**：单后台线程、失败只重试 1 次、队列满**丢事件**并警告、4xx 不重试。→ 与 Argus reliability-spec **§Offline Buffer「断线不丢资料」直接冲突**（见 §3）。

**Observer hooks 契约**（[developer-guide/observer-hooks](https://hermes-agent.nousresearch.com/docs/developer-guide/observer-hooks)）：只读遥测面，payload 带 `telemetry_schema_version="hermes.observer.v1"`，fail-open（回调炸了只 log 不伤 agent），并**明文鼓励**「Offload network export or batch writes when practical」——即插件里开后台线程做网络推送是官方预期模式。相关族：

- Session：`on_session_start / open / end / finalize / reset / delete`、`post_compaction`
- Turn：`pre_llm_call / post_llm_call`（带完整 user_message / assistant_response）
- API attempt：`pre_api_request / post_api_request / api_request_error`（含 `usage`、`api_duration`、脱敏 `request`/`response`）
- Tool：`pre_tool_call / post_tool_call`（`tool_name`、`args`、`result`、`duration_ms`、`status ∈ ok|error|blocked|cancelled`）
- Subagent：`subagent_start / subagent_stop`（parent/child session、`child_status`、`duration_ms`、脱敏 `tool_call_history`）
- 关联 ID：`session_id / task_id / turn_id / api_request_id / tool_call_id / conversation_id`（压缩换 id 时 conversation_id 稳定——run 键就该用它）
- 流式：`on_stream_start / delta / end`（有界队列，掉帧只丢 delta）

插件还可用 `ctx.state` 持久化游标（[Build a Plugin 指南 Step 5](https://hermes-agent.nousresearch.com/docs/developer-guide/plugins)），且 public-api 白名单里有 `hermes_state.read_only_db_uri` / `get_hermes_home` 等（[Public plugin API](https://hermes-agent.nousresearch.com/docs/developer-guide/plugins/public-api)）——**插件内以只读方式回查 state.db 是被支持的合规 import**。

### 1.2 文件/数据库现实（实测）

- Hermes 会话数据**只住 `state.db`**（SQLite）；`sessions/*.jsonl` 读取路径在 Argus v0.0.1.1 已凭 2026-11-30 真实探针退役（`argus/runtimes/hermes.py` 头注 + `fixtures/real/probe-report.json`，VERIFIED@hermes main git.14c58b5）。
- 表结构关键事实（[Session Storage 文档](https://hermes-agent.nousresearch.com/docs/developer-guide/session-storage)）：`messages.id INTEGER PRIMARY KEY AUTOINCREMENT` → **天然单调游标**；`sessions.ended_at / end_reason / last_activity_at` 提供状态诚实性证据；设计明文「**WAL mode for concurrent readers + one writer**」。
- 本次实测①：真实探针库（fixtures/real + replay-home 两份拷贝）`journal_mode=delete` —— 这是 **backup/还原会改写 journal_mode 的已知假象**，live gateway 库以文档所述 WAL 为准；collector 两种模式都要能跑（轮询 `WHERE id > :cursor` 对两者都成立）。schema_version=33、39 张表，与 probe-report 一致。
- 本次实测②（WAL 机制验证）：在隔离 scratch 库上以 WAL 模式跑「写进程 1 行/秒 × 12 秒，同时 `mode=ro` URI 连接每 1.2s 轮询 max(id)」：**12 次提交全部在下一 tick 内可见，零锁冲突，读端从未失败**。→ 方案 A 的核心假设成立。
- 本 sandbox 容器内看不到 live 网关的 state.db（只读挂载了 skills/cache 等子目录），所以「观察自己会话的新增行」只能在机制层证明；GX10 宿主上跑 collector 时该假设由 WAL 文档 + 本 demo 共同背书。**（转成开放问题 Q1 的验证步骤。）**
- 已知坑（Argus `argus/probe.py:8` + `tests/test_probe.py:82` 已处理）：以 ro 打开 WAL 库若 `-wal/-shm` sidecar 缺失，sqlite 可能**创建 sidecar**；库本体绝不被改。collector 要沿用同一模式并容忍 sidecar 出现。
- `runtime_epoch` 是写者栅栏——**只读 collector 绝不触碰**（现有 mode=ro URI 纪律已保证）。

### 1.3 OTLP/telemetry（docs 查证）

Hermes 核心**不直接吐 OTLP**；路径是第一方集成 **NeMo Relay**（[integrations/nemo-relay](https://hermes-agent.nousresearch.com/docs/integrations/nemo-relay)）：写 `relay-plugins.toml` 即可导出 ATOF（增量 JSONL 事件流）/ ATIF / **OTLP spans**（可指 Phoenix 或任意 OTLP collector）。约束：Relay 绑定要 Python 3.14（Intel Mac/Termux 不支持），且 Argus 已定案「OTLP 暂不实作」（ROADMAP 已定案清单）。

## 2. Argus 侧既有义务（对照 collector 设计要求）

- `contracts/reliability-spec.md`：§ID event_id 产生端一次生成、重试不换 ID；§Ordering `(run_id, seq)`、乱序容忍、跳号显式 gap 不造假；§Retry 指数退避 base 1s/cap 60s/full jitter、无限重试、413 拆分；§5 **离线 buffer 是发送端义务**、排空按 `(occurred_at, event_id)`；§Assignment Matrix：live 路由 event_id 由 integrator 发号。
- `POST /ingest`（`argus/backend/ingest.py`，openapi `IngestRequest`）：单门批 ≤500 事件/≤4MB，`origin:"live"`；`importer.py` 保留为历史回填**双门**——collector 是第三件事件源，不改这两道门的实现（R-G 同门复用）。
- ROADMAP v0.0.5 原文即本任务：「把現行排程式 importer 升級為裝在 Hermes environment 的常駐 plugin——事件產生即轉 Event Protocol、POST /ingest 推送，帶離線 buffer＋retry；importer 保留為歷史回填路徑」。

## 3. 方案矩阵

| | **A. WAL tail（state.db 游标轮询）** | **B1. Outbound webhook（纯 config）** | **B2. Plugin observer hooks（推荐主体）** | **B3. Gateway hook 目录** | **C. NeMo Relay → OTLP/ATOF 桥** |
|---|---|---|---|---|---|
| 机制 | 独立进程 `mode=ro` 轮询 `messages.id/sessions` 游标 | config.yaml 写 URL，Hermes 推 HTTP | 插件 `register_hook` → 后台线程 POST /ingest | `~/.hermes/hooks/` 放 handler.py 推 HTTP | relay-plugins.toml 导 ATOF JSONL/OTLP → 小适配器转 |
| 延迟 | 轮询间隔（1–2s）；新行须等网关落库 | 亚秒（热路径外异步 POST） | **亚秒～秒**（回调即事件；工具 result 即时） | 秒级，仅 gateway 流量 | 秒级（batched exporter）＋OTEL 批窗 |
| 可靠性 | **最高**：库即真相，collector 挂了游标不丢一行；重启天然追补（buffer 义务自动满足） | **不达 §5**：队列满丢弃、只重试 1 次、无持久 buffer | 高：in-process 即收即写本地 append-only buffer 再排空 → 完整兑现 §4/§5 | 同 B1 语义，handler 自扛 buffer（等于自己写） | 依赖 Relay 安装；崩溃丢 buffered records（文档明示） |
| Hermes-core 侵入 | **0**（外部进程） | **0**（配置文件） | **0**（放目录+启用，官方扩展面） | **0**（放目录即生效，无 enable 名单——注意这既是优点也是审计点） | **0**（config），但多一个 NVIDIA 依赖面 |
| 完整性/粒度 | 只见**已持久化**行：无「running 中」态、无 blocked/cancelled、tool 无 duration_ms；message/run/stage 全覆盖 | 事件全集但 best-effort，payload 无 message body（`on_session_end` extra 只有 flags） | **最全**：tool 状态机（ok/error/blocked/cancelled）+ duration + usage + subagent 父子链 + 关联 ID；缺的正文可从 state.db 回查（白名单合规） | 粗：session:*/agent:* 且**漏 CLI 会话** | 有 turn/LLM/tool span，但 Argus 语义（worker/artifact）还得二次映射 |
| 部署位置 | GX10 上任意进程（须看得到 `~/.hermes/state.db`，含 `HERMES_HOME`/profiles 布局） | 就在 GX10 的 Hermes config | GX10 gateway 进程内（`~/.hermes/plugins/argus-collector/`；多 profile 各自装载） | GX10 gateway 内 | GX10 + Relay 绑定的 Python 环境 |
| 判定 | **兜底件**（reconciliation/gap 诚实） | ✗ 单用不合格（违 §5）；可作零代码**探针**先验证网络通 | ✅ **主件** | ✗（覆盖面不如 B2） | ✗ 本版不取（OTLP 已定案延后；依赖重） |

## 4. Recommendation

**B2 为主体 + A 为对账兜底（一个 plugin 里两件事都做，仍零核心侵入）：**

1. `~/.hermes/plugins/argus-collector/`：注册 `on_session_start/end/reset/finalize`、`pre/post_tool_call`、`post_llm_call`、`subagent_start/stop`、`api_*_request`（usage 可选）；回调只入内存队列（fail-open），**专职后台线程**（observer-hooks 文档背书的做法）做「Argus Event Protocol 映射 → 本地 append-only buffer → `POST /ingest origin:"live"`，指数退避 1s/60s/full jitter」。
2. 事件映射（对照 KINDS 九种）：`on_session_start→run_started`；`pre/post_tool_call→tool_call/tool_result`（status 词汇表按 STATUSES 诚实映射，blocked/cancelled 有原生值可用——比现在从 db 猜强得多，`# VERIFIED@probe` 可升 `@hooks-docs`）；`subagent_*→worker_spawned/worker_status`；`post_llm_call→message`。`event_id` 由 collector 以 `new_event_id()` 产生端发号（§ID），`(session/conversation_id, 本地 seq 提示)` 落进 payload。
3. **对账回路（借 A）**：`ctx.state` 记 `messages.id` 游标，每次 run 收尾或定时以 `read_only_db_uri` 扫增量——补两类诚实洞：(a) collector 挂掉/队列丢弃期间的事件（buffer 义务由「库还在」自动兑现）；(b) hooks 拿不到的 message 正文。与既有 importer 共用 `runtimes/hermes.py` reader 与 R1 manifest 纪律（native_key→event_id），缺口照 §Ordering 标 gap 不造假。
4. Outbound webhook（B1）留作**部署自检**：先配一条 `on_session_end` 指到 backend 验证网络/HMAC，再上正式 plugin。历史回填双门不动。

## 5. Open questions（只有 Roy 能答）

- **Q1 现场验证**：在 GX10 宿主上跑 `PRAGMA journal_mode` 读 live state.db，确认 WAL（本 sandbox 只能机制层证明；两份库拷贝都是 delete 模式的备份假象）。
- **Q2 网络拓扑**：Argus backend 跑在哪（GX10 本机 loopback？LAN？）——collector 的 `POST /ingest` base URL 与可达性决定 buffer 尺寸假设。
- **Q3 隐私档位**：hooks payload 含工具 args/result 与消息全文（catalog 的 Privacy 列）。live 流要全文、结构+摘要、还是仅骨架（status/duration/id）？建议 collector 配置里做成开关，默认最小。
- **Q4 profile 覆盖**：只采 default profile 还是 GX10 上所有 profile 的 gateway 都装？（plugin 每 profile home 各自启用；gateway hooks 不覆盖 CLI/cron 会话。）
- **Q5 现有排程 importer**：保留为纯历史回填（推荐，双门纪律），还是对账回路取代其 cron 角色？
- **Q6 CLI 会话**：Roy 在 GX10 直接开的 CLI/TUI 会话要不要进 Argus？（B2 覆盖；B3 不覆盖——这决定要不要接受 plugin 面而非更轻的 gateway hook。）

---

*证据链：docs 抓取缓存于本 agent web cache；WAL demo / state.db 探针输出见本文 §1.2 描述（scratch：`waldemo/`，12/12 VISIBLE）。repo 内引用：`argus/runtimes/hermes.py`、`argus/backend/importer.py`（R1/R4/R-G rulings）、`argus/backend/ingest.py`、`contracts/reliability-spec.md §1-6`、`contracts/argus.openapi.yaml`（IngestRequest/Response）、`docs/ROADMAP.md` v0.0.5 条目。无代码变更、无 commit。*
