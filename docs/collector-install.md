# Argus Collector 安裝 runbook（v0.0.5 T4）

`collector/` 是裝在 **Hermes 環境內**的第一方 push 插件事件流經官方 observer
hooks → Event Protocol → `POST /ingest` 正門（contracts/ 零改動）；後端與
dashboard 完全不需要動。設計藍圖：
`docs/superpowers/specs/2026-12-02-argus-v005-design.md` §1–§2；對映表與
fail-open 紀律的單一事實源是 `collector/mapper.py` / `collector/plugin_entry.py`
的模組 docstring（本文件只講「怎麼裝、裝完看什麼」）。

> **部署預設（F1 裁定）**：同機部署（GX10→GX10 localhost），tier=`full`，
> 全部 profile 收，run_id＝root session id。Skeleton 檔次見 §4。

---

## 1. 安裝步驟（per-profile）

```sh
# 0) 先跑一次性歷史回填（見 §3——安裝順序！）
python3 -m argus.backend.importer ~/.hermes

# 1) 把 collector/ 放進 Hermes 插件目錄（該 profile 的 HERMES_HOME 之下）
mkdir -p ~/.hermes/plugins/argus-collector
cp -r <argus-repo>/collector/* ~/.hermes/plugins/argus-collector/

# 2) plugin 清單（Hermes 插件面；register(ctx) 由 plugin_entry 提供）
cat > ~/.hermes/plugins/argus-collector/plugin.yaml <<'EOF'
name: argus-collector
description: Argus push collector (observer hooks -> POST /ingest)
version: 0.0.5
EOF

# 3) 後端要在跑（預設 port 8230）；起 Hermes——插件自動載入並開始推播
```

設定一律走環境變數（免改碼）；每個 profile 一組值＝per-profile 開關：

| 變數 | 預設 | 意義 |
|---|---|---|
| `ARGUS_COLLECTOR_BASE_URL` | `http://127.0.0.1:8230` | Argus 後端（同機 localhost） |
| `ARGUS_COLLECTOR_PROFILE` | `default` | 本實例服務的 profile id（寫進 metadata） |
| `ARGUS_COLLECTOR_TIER` | `full` | 隱私檔次 `full` \| `skeleton`（§4） |
| `ARGUS_COLLECTOR_SPOOL` | `~/.hermes/plugin-data/argus-collector/spool.jsonl` | buffer 檔 |
| `ARGUS_COLLECTOR_HOME` | `$HERMES_HOME` | 對帳臂讀的 state.db 家目錄 |
| `ARGUS_COLLECTOR_RECONCILE` | 開 | `0/off/false`＝退匯入器單臂模式（v0.0.4.x 行為） |

**GX10 必核第一項**：state.db 的 `journal_mode` 是否為 `wal`——列在
`docker/CHECKLIST.md` v0.0.5 清單第 1 項（沙箱實測 `/root/replay-home` 為
`delete`，游標語意在 delete 模式下已另證等價；wal 假設僅 GX10 待確認）。

驗證安裝生效：跑一個 Hermes 會話後
`curl -s localhost:8230/api/v1/runs | head` 應看到該 run；`status()` 面
（`python -c` 載入插件或看 log）中 `spooled` 應回落至 0。

## 2. 故障面怎么看（fail-open 紀律）

collector 的任何例外**永不**讓宿主可見（`Collector.handle()` 全包）；
事後核對三處：
- `spool.jsonl` — 後端不可達時事件滯留於此，重啟自動續傳（順序保持）；
- `dead_letter.jsonl`（同目錄）— 每個「不可重試」結局一條，含原因；
  **溢出與拒絕都走這裡，不會靜默丟**（reliability-spec §5 誠實鏈）；
- log 行只含 hook 名＋例外類別名，絕無 payload 內容（不洩正文）。

## 3. cron 排程匯入退場（DEPRECATED）+ 安裝順序

> ### ⚠️ DEPRECATED — cron 排程匯入器（Roy 12/02 裁定）
> 排程式 `argus.backend.importer` 週期執行（cron/systemd timer 之類）**停用**：
> 插件對帳臂以事件級游標補漏，比排程全檔重掃「更準也更即時」——排程只是
> 同一資料的粗糙重複掃描。請移除你主機上的 importer 排程條目。
> **保留**的是安裝時的一次性 onboarding 回填指令（下面那行照跑）與
> `reconcile_enabled=False` 的單臂退路。

對舊家（跑過排程匯入、或有歷史 import dataset）首次啟用對帳臂時，
**day-1 會出現一次性 conflict 浪潮**：reconciler 把 db 列推給已被舊 import
佔過的槽 → seq-conflict → 全部以 dead-letter 誠實終態落盤（可見、計數、
**一次性的**；游標推進後下一 tick 起歸靜）。要壓掉這波，照 §1 步驟 0 順序：
**先 importer 回填、再開插件**（新列不再撞舊槽）。判讀邊界看 §5 表——
「SPLIT → conflict terminal」那三列就是這一波的構成形態。

### 3.1 同 dataset-id 重跑（v0.0.7 起的重放語意）

重放同一個家目錄（同一個 `dataset_id`）是**安全且冪等**的——v0.0.7 起
importer 走 **stored-seq 保留＋尾附**（設計 §Goal-2、裁決 R8）：

```sh
# 首次匯入會印出 dataset_id；重跑時帶上同一個 id：
python3 -m argus.backend.importer ~/.hermes
#   → {"dataset_id": "0198xxxx-…", "accepted": N, "duplicate": 0, "rejected": 0, …}
python3 -m argus.backend.importer ~/.hermes --dataset-id 0198xxxx-…
#   → 全部 duplicate、rejected=0；若程式碼在兩跑之間升級過（例如 0.0.7
#     的 artifact 語法表多了產出），**新增的事件以尾附落帳**（seq > 該
#     run 原 max），既有事件位元組與 seq 恆等、零改寫。
```

要點（全部有測試釘，`tests/test_importer_replay_tail.py`）：

| 形態 | 結局 |
|---|---|
| 同 id 重跑（程式碼未變） | 全 `duplicate`，`accepted=0`、`rejected=0`、零改寫（第三次跑仍如此＝基線冪等） |
| 同 id 重跑（normalizer 長出新事件，如 artifact 扇出） | 既有事件保留 stored seq/bytes；增量**尾附**於 max(stored)+1 |
| 同 id 重跑＋**亂序補匯列**（晚落地、早時間戳的列） | 同樣 `rejected=0`——新列的事件走尾附（F-T1-R2 釘）；時間線由 `occurred_at` 還原，seq 只當到帳簿記 |
| 同一個家、**不同** dataset-id | 依 R1 另鑄 id、走第二投影——誠實 `seq-conflict` 拒收，**不會**無聲合併（這不是重跑，是第二次匯入） |

時序承載：seq 是**確定性重放讀取契約**，不是時鐘；尾附之後 timeline 照
`occurred_at` 排序還原原序。POST /ingest 正門（live 臂）的「先到先得、
拒改寫」語意（R1/R4）**不變**——尾附只住在 import 面。

## 4. 隱私檔次：full / skeleton（R-COL-1）

- `full`（預設）：內容原樣推送。同機部署隱私風險＝零，管線保真。
- `skeleton`（opt-in，`ARGUS_COLLECTOR_TIER=skeleton` per-profile）：只推
  結構欄（kind/ids/狀態/時長）＋**指紋白名單通道**——tool `name` 與
  `tool_call` args 內的方法論 marker 抽取（經 registry 的即時指紋表，
  新註冊的方法論自動存活）。message/result/goal 本文省略。
  代價如實標（UI 看得見，不假裝 full）：該 run 的文字可搜尋性與
  落在本文/goal 上的指紋面（例如 delegate goal 引用
  `superpowers:<name>`）**消失**；args 面指紋仍成立——e2e 已證
  skeleton run 的 superpowers 標章與 fingerprint evidence 在
  dashboard 照常出現（`tests/test_collector_skeleton.py` +
  `.superpowers/sdd-v005/e2e_v005.py`）。
- 判別來源：每個事件 `metadata.tier`（既有自由欄承載——F2 裁定），
  skeleton run 的 evidence 面板走既有文字路徑＋**檔次標籤**
  「來源檔次：skeleton（文字證據未擷取）」（T4 fix round 落地；
  無標籤＝full——live 臂每事件都打 tier 標記、importer 臂無此鍵），
  後端契約零改動。
- **單一檔次旋鈕**：一個安裝（一 `CollectorConfig`）只有一個 `tier`
  值、同時餵 live 與對帳兩臂——config 面上混檔次不可達；若改碼強迫
  混用，衝突有界且可見（結構事實照常合流、帶散文的事實以
  seq-conflict dead-letter 落地、tick2 歸靜——task-4 review Q2(b) 實證）。
- **兩臂一致**：skeleton profile 的 reconciler 對 db 侧事件做同一轉換
  （否則雙臂 fact-sig 永不相遇、conflict 風暴）；跨臂收斂由
  `test_skeleton_cross_arm_sig_convergence` 釘住。

## 5. 跨臂 fact-sig 邊界表（task-3-review Q4 實測）

一列＝「只有該欄不同」時雙臂合流的結局（探針：
`.superpowers/sdd-v005/probes-t3/q4_*`）：

| 漂移形態（單欄差） | 結局 |
|---|---|
| event_id / occurred_at / seq / raw_ref / dataset | **MERGED**（sig 不含時間與 id） |
| 任何 metadata 差異（含 live vs reconcile 的 origin 標記本身） | **MERGED**——真正的跨臂常態 |
| payload 外層 key 順序 | **MERGED**（sort_keys） |
| 文字 >2000 字（兩臂經同一 `_text` 截斷） | **MERGED** |
| tool result 散文含 fail-marker 字（非 JSON，兩臂同走 parse-fail） | **MERGED** |
| payload 值漂移：首尾空白、大小寫、文字有/無 | **SPLIT → 推 → seq-conflict rejected + dead-letter，終態**（tick2 歸靜，無重試風暴） |
| args_excerpt 為 JSON 字串時 key 序漂移（host 序列化 vs hook） | **SPLIT → conflict 終態**（sort_keys 進不了字串內部） |
| tool_result `ok` 語意不一致（hook status vs db success:false 標記） | **SPLIT → conflict 終態** |
| 多出 payload key | 觸不到——門直接 400（additionalProperties:false） |

另：skeleton 檔次的 marker 抽取以「排序後去重集合」輸出，實測會
**收斂** args JSON 序列化順序漂移（§3 那列的衝突面在 skeleton 下變窄）。

## 6. GX10 驗證清單（並列於 docker/CHECKLIST.md v0.0.5 節）

1. **wal 確認＝CHECKLIST 第一項**（`PRAGMA journal_mode;` on state.db）。
2. **F-R3 寫序驗證**：Hermes 是否**先 commit sessions 列、後寫該 session
   的 message 列**。若某 build 反序（messages 先可見、sessions 列還沒落地），
   子 session 的事實會永久錯根到 child 自己的 run_id（與 importer 臂
   分區發散，之後僅部分可見）。沙箱實測寫序正確；GX10 上跑一次
   含 subagent 的會話、比對兩臂終態即可 close。
3. 活檔併發節奏（U6）：collector 常駐期間真實 Hermes 持續寫 state.db 的
   併發形態——沙箱無活寫者，本機未證，GX10 補核。
4. sessions 列 UPDATE 形態（R2/U7）：ended_at/end_reason 何時落地——
   content-hash 列舉臂對時序免疫，但 grace/finalize 間的可見性值得看一眼。

## 7. 運轉檔案與 ledger 有界化（C2）

插件資料目錄（`spool.jsonl` 同目錄）：
`dead_letter.jsonl`、`reconcile_state.json`（游標＋manifest＋session 哈希）、
`delivered_ledger.jsonl`。

**delivered-ledger trim 政策**（T4 落地）：ledger 只在「加速器」角色裡被讀
（跨臂 sig 跳過＋F-R1 讓位證據）；收斂的真相由游標/清單/哈希腿守護。
有界化規則＝**未結束的 run 全留**（F-R1 證據，剪一條就重新打開
grace-poison 視窗——mutation gate ii 釘死），**已結束的 run 只留最後 8 行**
（close 判據是該 run 有一條 accepted 的 live `run_status` 行，該行必在其
尾部→分類為不動點）。超過 5,000 行觸發重寫（原子 tmp+replace；破行順帶
  修復，同 spool 政策）。兩個 knob 在 `collector/config.py`：
 `ledger_compact_trigger_lines`、`ledger_closed_tail_lines`。
 若你把 `reconcile_enabled` 關掉，ledger 仍會寫但無消費方——照舊留空即可。
 邊界如實講（review F-T4-R2 實測）：觸發線 5,000 行意味正常 churn（~2.4 KB/run）
 在跨過觸發線前**不會**觸發壓縮——「每 closed run ≤8 行」的上限要等第一次
 重寫才生效（在此之前檔案線性增長）、而永不結束的 open run 按設計線性
 增長（F-R1 讓位證據的代價，非缺陷）。

## 8. 退路矩陣

| 狀況 | 行為 |
|---|---|
| 後端宕機 | 指數退避 1s→60s（§Retry，full jitter 契約 MUST）、事件入 spool 零遺失、恢復續傳順序保持 |
| state.db 不可達 | 對帳臂降 `db-unreachable`，hooks 鏈照跑（單臂語意＝v0.0.4.x） |
| 插件掛掉的時段 | 下一 tick 由對帳臂補推（origin=reconcile，provenance 可見） |
| 溢出/不可重試 | dead-letter＋計數，誠實 gap 鏈，絕不靜默 |

## 9. 卸載

刪 `~/.hermes/plugins/argus-collector/` ＋ 插件資料目錄即可；後端不需任何
變更（事件已入 canonical 者本該留下，importer 臂可隨時重跑對帳）。
排程匯入器條目**不要**加回去（§3）。
