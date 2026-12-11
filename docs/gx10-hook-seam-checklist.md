# GX10 collector hook-seam 驗證清單（v0.0.10.3，2026-12-11 夜）

> 目的：把 `collector/plugin_entry.py` docstring 裡的 **U0–U4** 未驗證縫一次收掉。
> 每項記「實際行為」欄；任何一條與預期不同 → 只改 plugin_entry.py（適配器法則），
> 其他模組不動。做完把結果貼我，或 commit 前在 docs/evidence/ 留本檔副本。

## 0. 前置（5 分鐘）
```sh
cd ~/homelab && git -C services/hermes-agent pull || true   # 拿最新 Argus HEAD
mkdir -p ~/.hermes/plugins/argus-collector
cp -r <argus>/collector/* ~/.hermes/plugins/argus-collector/
# 後端先起（另一終端；ARGUS_DB 指到 demo 庫避免污染正式資料）
cd <argus> && ARGUS_DB=/tmp/gx10-hook.db python -m uvicorn argus.backend.app:build_app --factory --port 8230
# 插件設定（env 腿）
export ARGUS_COLLECTOR_BASE_URL=http://127.0.0.1:8230
```
注意：後端跑在 **GX10 本機**（同機部署 F1 裁定，localhost 就夠）。

## 驗證表

| # | 縫 | 動作 | 預期（若不同＝記實際） | 實際 |
|---|---|---|---|---|
| **U0** | register 符號位置 | 起 Hermes，看 log | 插件載入無 ImportError；register 由包 `__init__` 暴露（本次已修） | |
| **U1** | register 參數形狀 | 若 log 有 `register() got unexpected kwarg` 或 config 注入痕跡 | `register(ctx)` 單參可用；config_schema 是否被宿主轉交 env/config 都要記 | |
| **U2** | child session 鉤序 | 跑一個會派 subagent 的任務（leeetcode/argus 任一把刀） | 看 run 計數：child 的 on_session_* 若也觸發，mapper 規則「已註冊為 child 的 session 不再發 run 事件」必須壓住重複 run | |
| **U3** | 欄位可得性 | 跑一般任務＋一次工具失敗 | on_session_end 的 completed/reason；subagent_stop 的 status；post_tool_call 的 status ∈ ok/error（H4 三態：其他值→欄位缺席，不猜） | |
| **U4** | spool 落點 | 斷掉後端（kill）→ 跑任務 → 重啟後端 | 事件先進 spool（`~/.hermes/plugin-data/argus-collector/` 或 config 指定路徑），後端回來後補送成功、**不重複計數**（idempotency: event_id） | |

## 快速判讀（每項 30 秒）
```sh
curl -s http://127.0.0.1:8230/api/v1/runs | python3 -m json.tool | grep -c run_id   # run 數
curl -s "http://127.0.0.1:8230/api/v1/runs/<最新session_id>/events?limit=5" | head  # 事件到了嗎
ls ~/.hermes/plugin-data/argus-collector/ 2>/dev/null                                # spool 位置實證
grep -ri "argus-collector" ~/.hermes/logs/ | tail -5                               # 載入/fail-open 痕跡
```

## 收尾
- 全部相符 → commit 一筆把 plugin_entry docstring 的 UNVERIFIED 區塊改成
  VERIFIED（引本表＋日期），U 債清帳，catalog 條目（第 3 步）才有意義。
- 有偏差 → 別改 mapper/spool/config——偏差全部吸收在 plugin_entry 適配層，
  記進本表「實際」欄交我開刀。
- 驗完關後端、清 /tmp/gx10-hook.db。

> 已知邊界：今晚驗的是 **push 路徑**；回填路徑（`python3 -m argus.backend.importer ~/.hermes`）
> 已多次真機跑過，不在本表。
