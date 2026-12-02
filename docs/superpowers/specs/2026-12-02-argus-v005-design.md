# Argus v0.0.5 設計 — Hermes Collector Plugin（push）＋對帳臂

日期 2026-12-02｜BASE `1773769`（v0.0.4.1）｜前哨：`docs/superpowers/specs/2026-12-02-v005-collector-recon.md`（選項矩陣＋實測引用）

## 0. 主軸（OWNER 12/02 指令）
把 Argus 的 Hermes 接法從「排程拉」升級為「事件推」：裝在 Hermes 環境的 collector plugin，經**官方 observer hooks**（fail-open、零核心改動）即時轉 Event Protocol、`POST /ingest` 推送；離線 buffer＋retry 兌現 reliability-spec §5 的 integrator 義務。importer 原樣保留＝**一次性 onboarding 回填**（雙門紀律不動）。
- **cron 排程匯入退場（Roy 12/02）**：plugin 對帳臂比排程拉「更準也更即時」——對帳臂以事件級游標補 gap，cron 排程只是同一資料的粗糙重複掃描。v0.0.5 上線後：排程匯入器停用（保留手動指令與既有 cron 檔的停用步驟），歷史回填靠安裝時跑一次 importer。多資料源聚合**不在本版**（縮小範圍，planning-only 留 ROADMAP ⏭）。

## 1. 拓撲與元件
```
Hermes (GX10, per-profile)
 └─ ~/.hermes/plugins/argus-collector/          # 分發目錄（install runbook）
     ├─ plugin entry  → register observer hooks: on_session_*, pre/post_tool_call,
     │                  post_llm_call, subagent_*, api_request
     ├─ mapper        → Argus Event Protocol events（event_id 於源頭 mint，UUIDv7）
     ├─ spool         → 本地 append-only buffer（JSONL，含 backoff queue）
     └─ reconciler    → state.db messages.id 游標補漏（WAL read-your-commits 實測於沙箱成立；
                        GX10 活檔 wal 確認＝CHECKLIST 首項）
                        【T3 錨定修正 12/02：沙箱自證目標 /root/replay-home/state.db 實測
                        journal=delete 非 wal——單寫者 append-only + AUTOINCREMENT 單調 id +
                        連續 frontier 推进規則仍給游標同價的「不漏」保證（read-your-commits
                        in-process 雙連接實證，task-3-report）；wal 假設僅 GX10 待確認。】
                        ＋ sessions 表列舉臂（12/02 F-4 補）：每輪掃 sessions 表找「游標之後新出現
                        的 session id」——zero-message 子 session（無訊息列、messages.id 游標看不見）
                        由此臂兜住；兩臂合稱完整補漏。
                        【T3 fix-round F-R1 12/02：「讓位 hooks arm」自此是機制保證而非 Grace 註解——
                        running（未 finalize）列的快照，只要 delivered-ledger 有該 run 任一 live-origin
                        紀錄就無限期遞延（不推 tail-rank status 事件，杜絕 grace 到期搶走 live 臂下一
                        seq 槽的 slot poisoning）；僅 hooks 臂從未觸及的 run 到期後才推快照，finalize
                        走 content-hash 路徑補齊。】
          │ POST /ingest (origin:'live') 失敗→spool 滯留、指數退避、重啟續傳
          ▼
Argus Backend（現況，不改契約）
```
- **run/session identity**：hook correlation IDs + Hermes session id → run_id 決定性 derivation（同 importer 語意；兩臂對同一 run 產出 must 冪等合流）。
- **雙臂合流**：plugin 即時流＋reconciler 補漏流都經正門 → backend 去重（既有 idempotency）收斂；「plugin 掛掉期間的 session」由 reconciler 下一輪補齊，gap 由 manifest 誠實標（§Ordering）。

## 2. R-COL-1：隱私檔次裁定（設計裁決，Roy 可否決）
recon 的 Q3「summary 檔次」與 v0.0.2.1「偵測禁截斷」有**真實衝突**：指紋掃描讀 raw 全文，摘要化=重新引入假陰性。定案：
- **full（預設）**：內容原樣推送（args/result/text 不摘要）。適用 Q2 預設＝同機部署（GX10→GX10 localhost，無網路出口）——隱私風險等於零，管線保真。
- **skeleton（opt-in）**：只推結構欄（kind/ids/狀態/时长）＋指紋白名單欄（tool name＋args 內 `skill_view` 標記抽取），message/result 本體省略。代價如實標：該 run 的文字可搜尋性與部分 evidence 消失；指紋通道仍成立。供未來跨網路部署。
- 設定於 plugin config（per-profile），backend 端由 provenance metadata 顯示该 run 來源檔次（誠實，不假裝 full）。

## 3. 刀序
T1 plugin 骨架＋hooks→protocol 對映＋同機 push 整合測試（真後端）→ T2 spool/buffer/retry 可靠性面（故障注入：後端宕機中續推、重啟補傳、背壓）→ T3 reconciler 對帳臂＋雙臂合流冪等 → T4 分發/設定 runbook＋檔次開關＋live e2e（SSE 延遲量測）＋收尾 tag v0.0.5。
方法論軸（原 v0.0.5 標題）：superpowers adapter 不動；「加方法論不動 Core」的假 fixture 證明測試 **T4 內順帶補一條**（小）。

## 4. 紅線
contracts/、openapi、storage schema 零 diff（/ingest 現況就夠用）；backend 程式碼預期零 diff（除 prove 需要之測試）；Hermes 核心零改動（僅官方 plugin API）；dashboard 零改動（live 感由既有 SSE 天然呈現）。

## 5. Open flags（Roy 過目）
F1 預設全走 recon 建議（同機、full 檔次、全 profile、CLI 收、cron 不動）——任一不服請點名。（superseded 12/02 by §0 cron retirement）
F2 `origin:'live'` 屬 metadata 值域新增（非 schema 變更）——若你視其為契約觸碰，T1 改用既有欄位承載。
F3 **驗證場域改沙箱（Roy 12/02 指令）**：本沙箱即執行中的 Hermes（`/root/replay-home/state.db`，真格式，journal=delete；會話為 local-* 轉錄形态——reader 現況回 0 runs，T3 需先盤「live 沙箱 Hermes 的落盤形態 vs reader 假設」再定對帳 target，如實記錄差異）。GX10 部署轉為**選用**（checklist 保留，不再是驗收門檻）。
   【T3 錨定實測 12/02：該 0-runs 前提**過期**——現況 reader 對同一檔回 5 runs（local-* 頂層 session 符合 parent NULL 規則）；「轉錄形态」實為 state.db 兩表（sessions/ 目錄僅 gateway mirror，符合 reader 退役註記）。對帳 target 據此定為 state.db 行級游標，沙箱快照上 e2e 收斂已證（task-3-report 錨定表）。】
