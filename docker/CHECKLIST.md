# Docker deployment checklist — v0.0.3 blade 8 (PARTIAL by design)

**Why PARTIAL:** this sandbox has NO docker daemon (`docker` CLI absent —
`command -v docker` empty). `docker build` was never run. Every directive
below was verified by reading the official docs and/or first-principles arg
reasoning, per the plan's "hadolint 不可用則人工清單入 ledger" ruling.
`hadolint` is also unavailable (pip/apt image only) — this list is the
manual lint. Statuses: PASS = reasoned/doc-backed and safe; UNVERIFIED =
needs one `docker build` on Roy's host to confirm.

## Directive-by-directive (docker/Dockerfile)

| # | Directive | Verdict | Basis |
|---|-----------|---------|-------|
| 1 | `# syntax=docker/dockerfile:1` | PASS | Standard frontend pragma (docs.docker.com BuildKit); enables stable 1.x parsing incl. here-docs-free multi-stage. |
| 2 | `FROM node:24-alpine AS webbuild` | PASS | Tag live & multi-platform on Docker Hub (verified 2026-11-30 search results: `24-alpine` == 24.13.x, "krypton" LTS line). Node 24 is the toolchain vite 6 / vitest 2 / react 19 CI runs on (web/package.json). |
| 3 | `WORKDIR /build` | PASS | Auto-created; conventional non-root-safe path for a builder stage. |
| 4 | `COPY web/package.json web/package-lock.json ./` + `RUN npm ci` | PASS | npm ci requires BOTH files, lockfile present in repo (web/package-lock.json, git-tracked). Lockfile-first layer = documented caching pattern. UNVERIFIED (minor): a stale lock vs package.json would fail `npm ci` — lockfile was green in CI-equivalent local `npm run build` (vite output 248 kB). |
| 5 | `COPY web/ ./` + `RUN npm run build` | PASS | `build` == `tsc --noEmit && vite build` (package.json scripts); produces /build/dist (vite default outDir). web/.gitignore excludes dist/node_modules from the repo, so the layer is source-only. |
| 6 | `FROM python:3.13-slim` | PASS | Tag live, multi-arch (`3.13.18-slim`, trixie). Repo's whole test suite runs on 3.13 (tomllib needs 3.11+; pyproject declares >=3.13; sandbox baseline is 3.13.18). |
| 7 | `RUN useradd --system --create-home argus` | PASS | Adduser on debian-slim; system uid <1000 typically — see RISK R-D2 re bind-mount ownership. |
| 8 | `COPY pyproject.toml README.md ./ ; COPY argus/ ./argus/ ; RUN pip install --no-cache-dir .` | PASS (docs) — UNVERIFIED (build) | pyproject.toml exists (blade 8, NEW file: the repo had NO packaging before; plugin install is cp-r per README §Install). `packages.find include=["argus*"]` so setuptools doesn't auto-discover `web`/`tests`/`dashboard`; `argus.backend.normalizers` carries maps/*.toml via package-data (ingest.py opens MAPS_DIR via __file__ → resolves inside site-packages). README.md is NOT referenced by pyproject (no dynamic metadata) — the COPY is a harmless cache anchor for the pyproject layer. |
| 9 | `COPY --from=webbuild --chown=argus:argus /build/dist ./web/dist` | PASS | Multi-stage COPY; `--chown` supported by BuildKit classic COPY. Dist then lives at /app/web/dist, advertised to the app via `ARGUS_WEB_DIST` (argus/backend/app.py web_dist seam). |
| 10 | `ENV ARGUS_DB=/data/argus.db ARGUS_DATA=/data ARGUS_WEB_DIST=/app/web/dist` | PASS | Exactly the three env knobs the zero-arg factory reads (argus/backend/app.py build_app / web_dist; ingest.declared_with_warning for ARGUS_DATA). |
| 11 | `RUN mkdir -p /data && chown argus:argus /data` BEFORE `VOLUME /data` | PASS | Documented volume-init behaviour: an ANONYMOUS volume inherits the image path's contents+ownership; the chown must therefore run before VOLUME (done). Bind mounts do NOT (RISK R-D2). |
| 12 | `USER argus` after the installs | PASS | Least-privilege pattern (docker docs "Use a non-root user"); nothing after it needs root. |
| 13 | `EXPOSE 8230` | PASS | Cosmetic/contractual; matches CMD --port and the openapi example ports. |
| 14 | `CMD ["uvicorn","argus.backend.app:build_app","--factory","--host","0.0.0.0","--port","8230"]` | PASS | uvicorn docs: `--factory` treats APP as `() -> ASGI` callable, called with NO arguments — precisely CT1's build_app(); entry verified working LOCALLY (daemon-free) by the blade-8 smoke: `uvicorn argus.backend.app:build_app --factory --port <free>` served /api + dist + SSE (report task-8-report.md, evidence CT1/CT5). exec-form avoids shell; `0.0.0.0` binds in-container all-ifaces. |
| 15 | compose.yml `build.context: ..` `dockerfile: docker/Dockerfile` | PASS | Compose spec v2 schema; context must be repo root (COPY paths). One service, port 8230:8230, `./argus-data:/data`, `restart: unless-stopped`. UNVERIFIED: `docker compose config` never executed (no daemon/CLI). |
| 16 | `VOLUME /data` (capital) | PASS (accepted, lint warning) | hadolint DL3004 flags capital VOLUME as deprecated-style vs lowercase `volume` — still supported; kept because the plan's docker directive names it. |

## Risks / residual (to close on Roy's host)

- **R-D1 (UNVERIFIED):** `docker build -f docker/Dockerfile .` end-to-end
  (npm ci network, pip resolution fastapi/uvicorn wheels).
- **R-D2 (design):** bind-mount `./argus-data:/data` keeps HOST ownership.
  The container runs as a <1000 system uid; on hosts where ./argus-data is
  not world/group-writable for that uid, sqlite open fails. Mitigation
  options for the host test: `install -d -g <container-gid> -m 770
  argus-data`, or add `user: "0:0"` temporarily, or switch to a named volume
  (inherits image ownership). NOT silently "fixed" — documented here per
  honest-degradation policy; if Roy prefers root, deleting `USER argus` is
  the one-line change.
- **R-D3:** declared.toml is read from /data — dropping a file into
  ./argus-data at runtime reaches scan_run without rebuild (by design,
  §Declared).
- **R-D3-bind (v0.0.3.1, audit S2):** compose.yml `ports` default was
  tightened from `8230:8230` to `127.0.0.1:8230:8230` (loopback-only host
  publish; see README §部署信任邊界). The bind-default change LANDED but is
  NOT 實機驗證 — `docker compose config` / `ss -tlnp` checks require a
  daemon; **this version explicitly NOT RUN** any Docker runtime validation
  (GX10 or otherwise). Close on Roy's host together with R-D1.

## Host verification commands (for the approval round)

```sh
docker build -f docker/Dockerfile -t argus:0.0.3 .
mkdir -p argus-data && docker compose -f docker/compose.yml up
python -m argus.backend.importer ~/.hermes   # after `docker exec` OR via /ingest
open http://localhost:8230/                  # dashboard served by build_app
```

## v0.0.3.2 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本刀沙箱無 daemon：以下項目全部**準備好但沒跑**，於 Roy host（GX10）與
R-D1/R-D3-bind 一併 close。構建檔與 v0.0.3 相同（Dockerfile 本版零改動），
故第 1–3 項屬回歸性複核，非新配置驗證。

1. `docker build -f docker/Dockerfile -t argus:0.0.3.2 .` — 全新
   node:24-alpine `npm ci && npm run build`（vite 6/tailwind 3.4 config 已於
   T6 瘦身：七筆死色移除——確認 dist 產物無 alias utility 殘影）。
2. `docker compose -f docker/compose.yml up` → `ss -tlnp | grep 8230` 仍僅
   127.0.0.1（S2 綁定於 v0.0.3.1 定案，本版未再動 compose）。
3. 起容器後開 `http://localhost:8230/`：Warm Gruvbox 介面（深色 sidebar
   ≥1024px、768–1023px topnav）、Runs 表五欄、詳情五區。
4. **SQLite 併發修復實機確認（本版核心）**：同一 stack 下並發
   `python -m argus.backend.importer ~/.hermes` × 2 + 瀏覽器常開（SSE +
   列表輪詢）跑 5 分鐘——目標零 500、error log 無 "database is locked"。
   沙箱等價已證：8x200 併發 BASE 14.5%/4.6% → HEAD 0%/0%（README v0.0.3.2
   節 / task-1-report）。
5. SSE：匯入進行中列表應自動追加不閃爍（沙箱 e2e 步驟 11 已證同型為）。
6. 體積/啟動：`docker image ls argus` 層快取如常；`/api/v1/instance` 200。
7. GX10 專屬：arm64 上 chromium 截圖比對（可選，非阻斷）——沙箱無 GX10。

Status：**NOT RUN**（0/7）— 全項待 Roy host 執行；本清單即交付物之一。

## v0.0.4 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版沙箱無 daemon：以下項目**準備好但沒跑**，於 Roy host（GX10）與
v0.0.3.2 清單（含 R-D1/R-D3-bind）一併 close。Dockerfile/compose 本版
零改動，第 1–2 項為回歸性複核。

1. `docker build -f docker/Dockerfile -t argus:0.0.4 .` — 全新
   node:24-alpine `npm ci && npm run build`（本版 web/src 僅動
   theme.css 的 <768px td flex-wrap 一行——確認窄屏 runs 列換行
   不截斷即可）＋ python 3.13-slim `pip install .`（argus.demo 模組
   已入 package）。
2. `docker compose -f docker/compose.yml up` → `ss -tlnp | grep 8230`
   仍僅 127.0.0.1；`/api/v1/instance` 的 `version` 欄應為 **0.0.4**
   （sidebar 顯示 v0.0.4），`capabilities.contract_version` 仍 **0.0.3**
   ——這是 v0.0.4 的 release/contract 分流，不是漂移。
3. **`/api/v1/stats` 端點**：`curl localhost:8230/api/v1/stats` →
   200 JSON（totals/by_status 四桶且 sum==runs/duration 帶 count/
   synthetic_datasets）；任何 query string → 400 invalid-request。
4. **demo 產生器（本版核心新功能）**：容器內或 host 上
   `python -m argus.demo seed ./argus-data`（正門入庫）→ 重新整理
   dashboard：統計卡全為 API 數字、「示範資料（合成，經正常匯入管線）」
   橫幅在場；`python -m argus.demo verify` 表格與 GET /api/v1/stats
   逐欄一致。空庫時卡片顯示真實 0 / Not available、無橫幅——兩種
   狀態都已在沙箱 e2e_v004 步驟 14/15 驗證。
5. SSE/併發/匯入：同 v0.0.3.2 清單第 4–5 項（本版 iter_raw 改分塊，
   併發讀更不會卡住 reader——順帶複核 500 率 0% 不回歸）。
6. 體積/啟動：`docker image ls argus` 如常；啟動**不**自動 seed
   （Ruling F1——seed 是 operator 手動指令）。

Status：**NOT RUN**（0/6）— 全項待 Roy host 執行；本清單即交付物之一。

## v0.0.5 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

collector plugin 為 Hermes 側安裝物（repo 內 `collector/`）；後端本體
Dockerfile/compose 本版**零改動**。完整安裝步驟見 `docs/collector-install.md`；
本節是 GX10／沙箱 Hermes 首跑的核對面。**wal 確認掛第一項**（design §1
12/02 錨定修正：沙箱自證目標 journal=delete 已證游標等價，wal 假設僅
GX10 待確認）。

1. **state.db WAL 確認（第一項）**：GX10 上
   `sqlite3 ~/.hermes/state.db 'PRAGMA journal_mode;'` → 記錄實際值。
   wal → read-your-commits 假設如設計成立；delete → 沙箱等價論證適用
   （單寫者 append-only＋AUTOINCREMENT 游標，task-3-report 錨定表）。
2. **F-R3 寫序驗證**：Hermes 是否先 commit sessions 列、再寫該 session
   的 message 列（跑一組含 subagent 的會話，比對雙臂終態）。反序會造成
   子 session 事實永久錯根（run 分區發散）——沙箱寫序實測正確，真機待核。
3. **活檔併發節奏（U6）**：collector 常駐 + 真實 Hermes 持續寫 state.db
   ≥30 分鐘 → reconcile tick 無 error、dead-letter 無異常增長、游標單調。
4. **sessions 列 UPDATE 形態（R2/U7）**：ended_at/end_reason 落地時機
   （content-hash 列舉臂設計免疫，看一眼 grace/finalize 時序即可）。
5. **cron 排程匯入退場**：確認主機上 importer 的 cron/systemd timer 條目
   已移除（DEPRECATED，Roy 12/02 裁定）；一次性 onboarding 回填
   （`python -m argus.backend.importer ~/.hermes`）照跑於安裝步驟 0。
6. **day-1 conflict 浪潮判讀**：對舊家首啟 reconcile 時 dead-letter 出現
   一批 seq-conflict 屬預期（runbook §3/§5 邊界表），tick2 起歸靜；
   若第二個 tick 仍有新增 dead-letter＝非預期，回報。
7. **安裝驗證**：plugin 進 `~/.hermes/plugins/argus-collector/` 後跑一會話
   → `/api/v1/runs` 可見、`status()['spooled']` 回落 0。
8. **skeleton 檔次（選用）**：某 profile 設 `ARGUS_COLLECTOR_TIER=skeleton`
   → 該 run 的 dashboard 詳情：superpowers 標章與 fingerprint evidence
   仍在（args 通道存活）、訊息本文誠實缺席。

Status：**NOT RUN**（0/8）— 全項待 Roy host 執行；GX10 依 12/02 裁定轉
**選用**（驗證主場＝沙箱自有 Hermes，已於 task-3-report 錨定表結算）。

## v0.0.6 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版改動全部在讀取路徑＋解釋層＋web；`docker/` 部署檔零 diff、
collector／Event Protocol／事實流零 diff。本節收「只有真機（有 daemon／
有真實舊庫）才能關掉的項」：

1. **舊庫就地 ALTER（頭號項）**：拿一個 **v0.0.5 时代的 argus.db** 直接
   啟動 v0.0.6 映像 → 啟動日誌無錯、`PRAGMA table_info(interpretation)`
   見 `recognition` 欄、舊 run 詳情頁照常渲染（NULL→讀取期推導，不回填）。
   冪等性：同庫重複重啟 N 次仍綠（遷移測試已釘語意，host 上複核一次即可）。
2. **啟動＋版號**：`docker compose -f docker/compose.yml up --build` →
   側欄 InstanceInfo 顯示 **0.0.6**、`capabilities.contract_version`
   仍為 **0.0.3**（additive 不升約——ADR-0004）；啟動不自動 seed（R-F1）。
3. **seed 正門＋workflow 視圖**：容器內 `python -m argus.demo seed` 後開
   superpowers run → cockpit rail 渲染（節點/圖例/回收弧/抽屜），與沙箱
   e2e_v006 截圖對照零結構差異；plain run → 通用視圖＋事件流分頁。
4. **live 推→時效（跨版連動）**：host Hermes＋collector plugin 推一個
   進行中 superpowers 會話 → 中途開頁讀「未觀察到 run 結束事件…」，
   run 結束後**不重啟不回填**直接刷新即轉態；record 追加後才入庫的
   marker 仍看得到（#6 時效釘的 host 複核，沙箱已由 e2e 步驟 5 證過）。
5. **降譜雙向**：新 web dist 對舊 server（無 steps/recognition 欄）＝
   通用視圖零 JS 錯；舊 web dist 對新 server＝多餘欄位被忽略不 crash
   （向後相容鐵律的 host 面複核；沙箱由 vitest/e2e 釘）。

Status：**NOT RUN**（0/5）— 全項待 Roy host 執行；v0.0.5 清單（0/8）
未閉項照實掛賬，本版不宣稱解掉。


## v0.0.7 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版改動：normalizer／collector mapper 扇出＋importer 尾附＋query 讀取面
＋openapi **一處** additive（RunDetail `artifacts`）＋web 檔案軌道；
Event Protocol／Ingestion／事實流欄位、storage DDL、maps、skeleton 零
diff（collector 範圍性解除見設計 §7）。本節收只有真機才能關掉的項：

1. **舊庫重放取回 artifact（頭號項）**：拿一個 **v0.0.6 时代的 argus.db**
   （含寫入工具的 run）直接啟動 v0.0.7 映像 → 該 run 的檔案軌道出
   「寫入工具呼叫、未觀察到檔案事件」的 write-calls-silent 提示（含
   「以同 dataset-id 重跑可得」語）；依 `docs/collector-install.md` §3.1
   以**同一 dataset-id** 重跑 importer → `rejected=0`、既有事件零改寫、
   artifact 尾附，重新整理後軌道轉 data 態。（FB-07-1 修正：伺服器
   標籤不代理庫 Era——舊「本庫尚無檔案證據」arm 已退場。）
2. **版號＋契約**：`docker compose -f docker/compose.yml up --build` →
   側欄 InstanceInfo 顯示 **0.0.7**、`contract_version` 仍 **0.0.3**
   （additive 不升約——ADR-0004）；interpretation record 的
   `produced_by` 仍 `argus-backend/interpretation@0.0.6`（scan 邏輯
   未動，語意如實）。
3. **雙臂同庫**：host Hermes＋collector plugin 對同一 run 跑 live＋
   reconcile 兩臂 → artifact 與 importer 臂收斂（多重集合等值），
   drawer 四詞（path／worker／stage／結果）與 raw hop 在真庫資料上
   可達，與沙箱 e2e_v007 截圖對照零結構差異。
4. **截斷負例真機複核**：真 home 裡挑一個 args >200 字元、path 在 args
   深處的 write_file 列 → artifact 事件 path 完整（抽取在截斷前），
   lane 點位與 drawer 標題檔名可讀（F-T3-R1 修正後的兩行佈局）。

Status：**NOT RUN**（0/4）— 全項待 Roy host 執行；v0.0.6 清單（0/5）與
更早各段未閉項照實掛賬，本版不宣稱解掉。


## v0.0.7.1 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版改動：recognition 第 5 態（ambiguous，加態不改欄）＋verification
衍生 v2（exit_code/status 只在讀取面）＋分級 relations／巢狀 steps＋
四徽章 UI／步驟展開／VerificationPanel＋stats additive 欄＋
fullflow_home fixture 族；Event Protocol／Ingestion／storage DDL／
maps／skeleton／taxonomy／semantic-pipeline 零 diff，openapi 僅
additive（R7）。本節收只有真機才能關掉的項：

1. **舊庫五態相容（頭號項）**：拿一個 **v0.0.7 时代的 argus.db** 直接
   啟動 v0.0.7.1 映像 → 既有 run 的 stored recognition 永不變
   `ambiguous`（加態只准新增投影不改舊值——Review Focus 1）；重掃同
   判定 run → interpretation **零追記**（重放對釘的 host 面）。
2. **版號＋stamp**：`docker compose -f docker/compose.yml up --build` →
   側欄 InstanceInfo 顯示 **0.0.7.1**、`contract_version` 仍 **0.0.3**
   （additive 不升約——ADR-0004）；interpretation record 的
   `produced_by` ＝ **`argus-backend/interpretation@0.0.7.1`**（T1
   conflicts lift 動了 scan 判定——由來見 CHANGELOG v0.0.7.1 T5 節；
   非 release 號漂移）。
3. **真 Hermes terminal 失敗腿**：host 上跑一個**注定失敗**的
   `pytest`（工具層 ok=True、結構化 exit_code≠0）→ Verification 面板
   該記錄讀 `failed`（R14′ 第一層；F-T2-R1 在飛腿盲點的真機複核——
   沙箱已由 live_twin 釘）。
4. **全流程 fixture 真庫落地**：雙臂匯入 `fullflow_home` → rail 出
   Stage→Step→Activity、內部步驟行讀「內部步驟，來源原理上不記錄」、
   `ffh-claim-1` outcome 徽章讀「宣稱完成；未觀察到驗證證據」、
   `ffh-nochild-1` 讀「Worker 關聯未確認」——措辭與 e2e_v0071
   證據行逐字對照。
5. **Analytics 大庫面**：`/api/v1/stats` 對真庫（多 run）回 additive
   欄＋`missing` 分母；StatsCards 每卡（樣本 n｜缺 m）可讀；token/
   cost 卡恆顯「來源未提供」非 0。注意 /stats 為重聚合面——refetch
   走 list-invalidate 節拍，勿 poll。

Status：**NOT RUN**（0/5）— 全項待 Roy host 執行；v0.0.7 清單（0/4）與
更早各段未閉項照實掛賬，本版不宣稱解掉。


## v0.0.8 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版改動：Event Protocol additive（run_status +可選 `usage`，owner-1B
授權＋宣告 RE-PIN）＋stats 六面深化（讀取期純衍生，R-B）＋後端上屏字串
轉英（2A）＋前端文案全英文化＋括號解釋退場＋Analytics 視圖（tokens 卡/
trends SVG/failure facets/disclosure 收合）＋release trio 0.0.8；
storage／interpretation／ingest／sse／spool／maps 位元組零動，
semantic-pipeline 僅 §14 append。本節收只有真機才能關掉的項：

1. **usage-bearing run_status 重放（頭號項）**：host 真 Hermes home（
   state.db 含 `session_model_usage`）經正門匯入 → run_status 終態帶
   `usage`；**同 dataset-id 重跑** → `rejected=0`、全 duplicate、既有
   payload 位元組不動（冪等釘的 host 面）。注意 CHANGELOG §usage 語義：
   首到後 usage 列才長出的庫，重匯以 id-conflict 永拒（是衝突非回填），
   照實登記於工單，不是 bug。
2. **mixed-offset cohort 經 UI**：真庫事件時鐘混有 +08:00／Z 寫法 →
   Stats 頁 Trends 圖 sum(runs_n)==totals.runs、sum(failed_n)==
   by_status.failed（F-T2-R1 解析極值律的 host 面；沙箱釘
   `test_trends_mixed_offset_cohort_equality`）。
3. **stats 面展開誠實缺席**：六新面對真庫無 event_id/raw_ref 載體 →
   面板不提供點開展開（如實，非缺陷）；既有載體路徑（interpretation
   證據列展開到 canonical event、verification/artifact raw hop）在真
   資料上照舊可達。
4. **Token & Cost 卡**：真 home 有 usage → 第七卡大數＝伺服器正典總和
   （可＞四欄之和，cache_write 計入），`n runs with usage | missing m`
   可讀；無 usage 來源 → 單行 "Source provided no token or cost data."
   且計入 missing，**永不顯 0**。
5. **版號＋EN 文案抽審**：`docker compose -f docker/compose.yml up
   --build` → 側欄 InstanceInfo 顯示 **0.0.8**、`contract_version` 仍
   **0.0.3**、interpretation `produced_by` 仍
   `argus-backend/interpretation@0.0.7.1`（本版 scan 邏輯零動——由來見
   CHANGELOG v0.0.8 release-trio 節；非版號漂移）；Chrome（側欄/Runs/
   Stats/RunDetail/Interpretation）零 CJK、零括號解釋——與
   `.superpowers/sdd-v008/e2e_v008.py` 證據行＋`docs/copy-en.md` 對照
   逐字可驗（語料 demo 中文＝資料，3A，不在掃描面）。

**v0.0.8-REDESIGN 增補項（R1–R5 刀群，本節追加）：**

6. **路由走查**：真機 `#/`＝Dashboard（全幅四區＋KPI band，無 runs 表格）、
   `#/runs`＝Runs Explorer（≥1280 master-detail／≤1279 堆疊）、`#/run/:id`
   六區。stage 點擊過濾**只經 worker 承載**（`trace.worker_id ==`
   `worker.session_id` 相等，零時間推測）——無承載段必顯示 "the stream
   cannot be narrowed" 且列數不變；drill-to-events 互動契約（evidence
   ref→/events 落點）與改造前語義一致。
7. **響應式矩陣**：3 路由 × 1440/1280/1000/768/390 共 15 格真機截圖＋
   零水平 overflow 斷言（沙箱盤 `.superpowers/sdd-v008/shots/r5/
   r5-overflow.json`：15/15 offPageN=0、scrollW==vw）；768 band shell
   翻 topnav、390 全欄可達。
8. **timeline 碰撞復測＋零跨面孔**：RunDetail 於 root-width forced
   379/461＋natural 1440 下，子樹 leaf 文字 bbox 碰撞 pairs 必＝0（沙箱
   `r5_shots.py` 0/0/0，r4_overlap_probe 同款）；真庫秒級時鐘的
   zero-span stage（started==ended）必渲染**真位置 micro-tick**（title
   帶兩個原始時間戳），**不得**拉伸到窗尾——running-to-end 臉僅屬
   ended 缺席（F-R4-R1 修正律）。

Status：**NOT RUN**（0/8，其中 redesign 增補 3 項）— 全項待 Roy host 執行；v0.0.7.1 清單（0/5）與
更早各段未閉項照實掛賬，本版不宣稱解掉。


## v0.0.8.1 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版改動：純 READ 面——query-time SDD 證據衍生（`evidence_grammar`＋
`steps.derive_sdd_evidence`）＋RunDetail additive `sdd_evidence`（openapi
RE-PIN `041871c0…`，required 清單零動）＋semantic-pipeline §15 append＋
rail tier chips／drawer 證據清單＋sdd_home 合成語料＋release trio
0.0.8.1；events／collector／storage／interpretation／ingest／sse／
normalizers 位元組零動（對 lineage base `ea8ec66`）。本節收只有真機
才能關掉的項：

1. **版號抽審**：`docker compose -f docker/compose.yml up --build` →
   側欄 InstanceInfo 顯示 **0.0.8.1**、`contract_version` 仍 **0.0.3**
   （additive 不升約——ADR-0004）、interpretation `produced_by` 仍
   `argus-backend/interpretation@0.0.7.1`（本版 scan 邏輯零動——由來見
   CHANGELOG v0.0.8.1 release-trio 節；非版號漂移）。
2. **真 home 證據面**：host 真 Hermes home（含實際
   `.superpowers/sdd/<plan>/` ledger 的 superpowers run）經正門匯入 →
   rail chip 分級與 ledger 實態一致；drawer 每一證據行可展開到承載它的
   raw event 逐字行（本倉自己的 v0.0.8.1 ledger 就是現成語料）。沙箱
   語料為合成時鐘，真庫 offset／worker 差異的面只能在此項關。
3. **變裝命令真語料回歸**：host session 中凡有 `git commit -m
   '...task-done...'`／`grep -rn task-done` 字样的 run → 證據面
   mechanical 零升格（F-T1-R1 變裝法的真料防退釘；沙箱由 famB 釘）。
4. **重放冪等真機面**：同 dataset-id 重匯 → evidence face 逐位元組
   等值、canonical rows digest 穩定（沙箱 E 腿的真機同款）。
5. **UI 真渲染面**：drawer-open 於 1440/1280/1000/768/390 五視窗幾何
   復測（碰撞 0／overflow 0）＋touch law ≥40px＋三級 chip shape+word
   雙編碼肉眼覆核；非 superpowers run 與 recognized-零證據 run 的誠實
   空態各一屏截圖存證。

Status：**NOT RUN**（0/5）— 全項待 Roy host 執行；v0.0.8 清單（0/8）與
更早各段未閉項照實掛賬，本版不宣稱解掉。


## v0.0.9 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版改動：純 READ 面——read-time tasks 投影（`argus/tasks.py`，包含邊
＝session-FK only）＋rework 衍生（`argus/rework.py` 三決定性訊號）＋
RunDetail additive `tasks`／`rework` 鍵（openapi RE-PIN 鏈
`f2d3aaac…`→`bfea40b9…`，required 清單零動）＋workflow lanes／Task
Hierarchy／Rework 三個 UI 面＋§5.2 閱讀序＋release trio 0.0.9；
events／collector／storage／interpretation／ingest／sse／normalizers
對 `refs/tags/v0.0.8.1` 位元組零動。本節收只有真機才能關掉的項：

1. **版號抽審**：`docker compose -f docker/compose.yml up --build` →
   側欄 InstanceInfo 顯示 **0.0.9**、`contract_version` 仍 **0.0.3**
   （additive 不升約——ADR-0004）、interpretation `produced_by` 仍
   `argus-backend/interpretation@0.0.7.1`（本版新增＝讀取期衍生，
   scan 邏輯零動——裁決由來見 CHANGELOG v0.0.9 release-trio 節；
   非版號漂移）。
2. **真 home task 樹面**：host 真 Hermes home（含實際 `delegate_task`
   spawn 的 run）經正門匯入 → 包含邊與 session-FK 實態一致、依賴站立
   句在場、generic（非方法論）run 有 task 事實仍出樹面（fact 閘而非
   方法論閘——真機語料才能關此面）；無 task 事實 run＝誠實空態。
3. **rework 真語料回歸**：真 ledger 帶 `Task N: fix round R/5` 行的
   run → instance 計數與 ledger 行逐條對帳、attempt 序列可展開到 raw
   event 逐字；verification-retry 車道（kwarg 預 OFF）對既有呼叫位元組
   等值抽查（真庫同款 re-runs 不得因本版改臉）。
4. **重放冪等真機面**：同 dataset-id 重匯 → `tasks`／`rework` face
   逐位元組等值、canonical rows digest 穩定（沙箱 E 腿的真機同款）。
5. **UI 真渲染面**：lanes/fan 幾何於 1440/1024/768/390/360 五視窗復測
   （碰撞 0／overflow 0）＋40px touch 地板＋drawer 鍵盤開合；真資料
   RunDetail 閱讀序（§5.2）桌面＋手機截圖各一屏存證——§5.4 矩陣
   65 legs 是沙箱語料面，只能由此項在真語料上重現。
6. **A-1 豁免邊界真料面**：owner 12/07 裁決 A＝探針對
   `task-node`／`task-edges` 兩資料載體結構性豁免（沙箱
   e2e_v008_r5 已 44/44 全綠，`7d6df37`）。真機項＝以 host 真語料 run
   重跑同款 ②/⑦ 探針，確認豁免範疇不多不少——chrome 全幅仍零 CJK、
   僅語料資料面豁免（3A 血統邊界在此項關）。

Status：**NOT RUN**（0/6）— 全項待 Roy host 執行；v0.0.8.1 清單（0/5）、
v0.0.8 清單（0/8）與更早各段未閉項照實掛賬，本版不宣稱解掉。

## v0.0.10 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）

本版改動＝純架構面（MEP Phase 1）：`argus/profiles/` 封裝（六塊 typed
slots＋register-time validate＋freeze）＋registry 第 6 slice＋superpowers
移植成首個完整 Profile（derivator `methodology=` 參數化、單適配點
`steps._evidence_view`、§20 read/withdraw/freeze 三法）。**批准結算注
（12/07）**：刀群後段含 M3 止刀（零 commit）與 M4/M5 兩枚 web 微刀
（`8640720` Tree|List 誤導 affordance 移除、`18497f8` 事實閘錨點
chips）——「純架構面」宣稱自此限於 M1/M2 主體，web 面誠實有兩處變動
（vitest 971→972→988，pytest 1123 原封）。openapi／events／
collector／storage／interpretation／normalizers 對 v0.0.9 tip
`aca2438`（Roy 12/07 親批 v0.0.9；tag `v0.0.9` 由 controller 落地）
**位元組零動**；contracts 純
append §19/§20＝免 RE-PIN。金標準＝fixture 語料 44 端點 4-way byte-EQUAL
（`e4b868bc…084e9`，`docs/evidence/v010-m2/`）。本節收只有真機才能關掉的項：

1. **版號抽審**：側欄 InstanceInfo 顯示 **0.0.10**、`contract_version`
   仍 **0.0.3**、interpretation `produced_by` 仍
   `argus-backend/interpretation@0.0.7.1`——**刻意不 bump 之裁決**（本版
   未動 scan 邏輯，derivator 參數化＝讀取期適配點；由來見 CHANGELOG
   v0.0.10 release-trio 節），非版號漂移。
2. **真語料金標準同款**：host 真實 superpowers run（真 `.superpowers/sdd/`
   四件套＋ledger 行）經正門匯入 → sdd_evidence／workflow rail／lanes
   各面與移植前渲染**逐位元組一致**——沙箱 44 端點金標準只證 fixture
   語料面，真料覆蓋須由此項在 host 重現。
3. **註冊雙閘真機面**：hermes carrier register→unregister→re-register
   回放＋（若有）第二 runtime 掛載 → 單表同一性（兩閘寫入互見）、
   §20 withdraw 警告通道在真路徑**零誤發**；profile 凍結槽在真
   lifespan 下不可變。
4. **generic run 回歸**：非 superpowers／profile-less 方法論之真 run →
   `sdd_evidence` 鍵仍 **ABSENT**（無聲全域 grammar 繼承＝禁止項，
   真料實證）；unrecognized run 一般視圖如 v0.0.9 原樣。
5. **UI 面變動自證（批准結算刀更正）**：RunDetail 五視窗截圖對 v0.0.9
   基線 pixel 比對——除 M4（寬面 Tree|List 切換移除、窄容器 list 帶翻面）
   與 M5（Run Overview 下方事實閘錨點 chips 列）兩個登記面外，其餘應逐
   像素一致；任何**其他**差異＝移植洩入 wire 平面，立即上報。（原「本版
   web 零 diff」宣稱僅對 M1/M2 主體成立，M4/M5 後如實失效。）
6. **重放冪等真機面**：同 dataset-id 重匯 → 經 profile 表讀取的各衍生面
   逐位元組等值（金標準的真機同款腿）。

Status：**NOT RUN**（0/6）— 全項待 Roy host 執行；v0.0.9 清單（0/6）、
v0.0.8.1 清單（0/5）、v0.0.8 清單（0/8）與更早各段未閉項照實掛賬，
本版不宣稱解掉。


## v0.0.10.1 後續驗證清單（產出未執行 — Docker NOT RUN by directive；插版刀群沙箱面已全綠）

本版改動＝批准後插版（patch-insert，先例 v0.0.8.1）：trio 0.0.10→0.0.10.1
＋M6–M9 刀群＋P-093/P-094 閉刀。interpretation／storage／normalizers／
events／openapi／collector 對 v0.0.9 tip `aca2438` **位元組零動**（本刀
逐檔 `git diff` 復核＝0 行）；金標準 digest `1bfc11af…31f231d2` 全程
不變——本節只收只有真機才能關掉的項：

1. **版號抽審**：`docker compose -f docker/compose.yml up --build` →
   側欄 InstanceInfo 顯示 **0.0.10.1**、`contract_version` 仍 **0.0.3**
   （插版不升約——ADR-0004）、interpretation `produced_by` 仍
   `argus-backend/interpretation@0.0.7.1`（scan 邏輯零動——裁決由來見
   CHANGELOG v0.0.10.1 節＋query.py provenance 塊；非版號漂移）。
2. **M8 runner 真語料面**：host 真 run 帶 12 個新 runner（rspec／phpunit／
   dotnet／maven／gradle／gtest／ctest／prove／mix／unittest／nose2／
   mocha）之實際輸出 → 識別正確＋F-M8-1 失敗守衛（word-first colon
   詞彙）在真變體上零誤升格／零漏判（沙箱由 68 釘＋6 守衛釘證）。
3. **M9 fold 真渲染面**：Relations 摺疊／展開於 1440/1024/768/390/360
   五視窗幾何復測（碰撞 0／overflow 0）＋零邊 run 誠實摺疊態一屏存證；
   `u1r_*` 六面重拍已證沙箱語料面，真料差異只能由此項關。
4. **重放冪等真機面**：同 dataset-id 重匯 → 各衍生面逐位元組等值
   （金標準的真機同款腿）。

沙箱已閉面（如實記）：pytest 1212+1 skip、vitest 1003、tsc 0 錯、
e2e trio（v0081 30／v5 23／r5 44 legs）於本 tip 重跑全綠、金標準
digest 未變、CHECKLIST 指示表 #3/#5/#6/#7/#8 之構建等價腿於沙箱實跑
（見 v0101 release report NOT RUN 表）。

Status：**NOT RUN**（0/4）— 全項待 Roy host 執行；v0.0.10 清單（0/6）、
v0.0.9 清單（0/6）、v0.0.8.1 清單（0/5）、v0.0.8 清單（0/8）與更早各段
未閉項照實掛賬，本版不宣稱解掉。

## v0.0.11 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive；沙箱面已全綠含翻閘態）

本版改動＝定位轉向＋雙閘收官：skill_def 契約層／全文載體 B1／執行視窗／
偏差引擎／OpenAPI 附錄 A／Gate 2 點亮（Blade-A）。全部沙箱驗證已於
committed 態跑畢（板 1565+1X、golden 44/44 @dc2e08dd、trio、walkers、
sym14、全鏈 32 腿×2）；本節只收只有真機才能關掉的項：

1. **版號抽審**：compose up → InstanceInfo **0.0.11**、`contract_version`
   仍 **0.0.3**、`produced_by` 仍 **0.0.7.1**（本版直解掃描邏輯零動）。
2. **真實 Hermes writer → Argus `/ingest` 一跳**（明確 host acceptance 項）：
   本機 Hermes 執行一個真實技能 → collector 推送 → Argus 出現該 run。
3. **全文載體真料面**：真機 skill_view 事件經 B1 寫點 → wire `contract_sha256`
   與磁碟 SKILL.md `sha256sum` 逐字元相符（沙箱已證合成料三方對帳，真料差異由此關）。
4. **有答覆載入的 UI 鏈**：瀏覽器實看 contract chip 指紋＝wire＝檔案雜湊。
5. **偏差面真料驗證**：至少一個真實執行 → deviations 列 shape 經附錄 A
   結構驗證零違例、Unverified 徽章不越證。
6. **閘二线上完整性**：真機 store 直讀 RunDetail → `skill_contracts` 鍵在、
   逐載入列、無答覆列誠實無指紋（零編造復核）。
7. **重放冪等真機面**：同 run 重匯 → 衍生面逐位元組等值。
8. **雙載不坍縮真料面**：同技能載入兩次 → wire 恰兩列（值同、序異）。
9. **舊介面零回歸**：X7 超集投影面與 39 冻结腿對應面貌於真料零漂復核。
10. **SSE 即時性**：事件流入 → contract/deviation 面即時重繪（零手動刷新）。
11. **零契約如實態**：無技能載入 run → 鍵缺席＋誠實文字，零像素推論。

沙箱已閉面（如實記）：pytest 板 1565+1X nameset 1566、golden 44/44
（翻閘後聚合 dc2e08dd；標籤腿算法見 CHANGELOG v0.0.11 節）、e2e trio
78+1、walkers v0081 30／v5 23／r5 44 全綠、sym 14、vitest 1051、
tsc/build 乾淨、全鏈合成跑 32 腿×2 位元組等值、結構驗證 50/50。

Status：**NOT RUN**（0/11）— 全項待 Roy host 執行；v0.0.10.1 清單（0/4）、
v0.0.10 清單（0/6）、v0.0.9 清單（0/6）、v0.0.8.1 清單（0/5）、v0.0.8 清單
（0/8）與更早各段未閉項照實掛賬，本版不宣稱解掉。
