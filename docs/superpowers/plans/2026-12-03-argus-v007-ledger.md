# Argus v0.0.7 SDD Ledger

- Plan: `docs/superpowers/plans/2026-12-03-argus-v007.md`／Spec: `docs/superpowers/specs/2026-12-03-argus-v007-design.md`（核准 12/03）
- Branch: `v0.0.7`（base tag `v0.0.6.1` → `df17faf`）
- 執行法：subagent-driven（本 repo 慣例）；每刀 implementer→reviewer→settlement。

## Rulings（承 v0.0.6 全案有效＋本版新增）
- R7（owner 12/03）：路 A 核准；skeleton 保留 path 核准；openapi 僅 RunDetail artifacts 一處 additive 核准；collector/normalizer 本版範圍性解除零 diff。
- R8（builder-check #2）：重放門政策不動（R1/R4 先到的為準）→ 落點＝importer stored-seq 保留＋尾附。

## Tasks
| # | 狀態 | implementer | reviewer | settlement |
|---|------|-------------|----------|------------|
| T1 | **settled** `a4b66ec` | APPROVE_WITH_MINORS（5 記突變全殺；D1 row-tail＝ACCEPT（位置 id 論證為真）；D2 scoping＝ACCEPT（m5 反記精確）） | 582+1；紅線 per-path 位元組等證 |
| T2 | **settled** `94624b7` | APPROVE_WITH_MINORS（m1-m5；D3 occurrence-stage＝ACCEPT、D4 digest 排除規則＝沿用 97f3392 先例、D5 sentinel＝CLEAN） | 605+1；無第二趟 raw sweep（讀法計數對帳）；契約 diff＝3 hunk artifacts 區 |
| T3 | **settled** `e86e238` | APPROVE_WITH_MINORS（6 記突變全紅（含 q1 保守性×5）、八圖視覺审查 1 假陽性駁回、pre-v007 保守／1-based／誠實 negative 皆釘） | vitest 419、pytest 606+1、tsc clean、theme.css 零 hex |
| T4 | **settled** `82229bd`+`99c5cae`+`c0d2217`(fix) | Seat A **APPROVE**；Seat B whole-branch **APPROVE**（FB-07-1 由修正刀閉，控制者親跑三態鏡像＋API 全形體 smoke：返工序列/雙截斷行序/委派 worker/redirect 缺席一一對號） | 614+1／417（−11 幽靈釘如實交代）；e2e_v007 四連綠、e2e_v006 翻轉綠 |

## Findings log
- F-T1-R1 (MINOR, →T2/T3)：多 call 行 artifact↔call 不相鄰——配對必走 raw_ref＋行內語法表命中序，禁 seq 鄰接假設。
- F-T1-R2 (MINOR, →T4)：同 dataset 亂序補匯現走尾附而非 seq-conflict 誠實拒收——無測試釘，T4 補釘。
- F-T1-R3 (INFO, →T2)：存量 artifact payload `summary` 為 absent 非 null（契約合法）；T2 讀取面 absent-as-null。
- F-T1-R4 (INFO, →T4)：`file_path` 別名僅 `write`/`edit` 兩工具；fixture 編寫注意。
- F-T2-R1 (MINOR, →T4)：lane-2 行內語法表命中序在「同行兩筆 >200 字元 args 寫入」形體無測試綁（[::-1] 全綠但配對翻錯）。T4 補一筆雙截斷 call fixture。
- F-T2-R2 (MINOR, →T3 捎帶)：讀取面 lane-3「只向後配對」無負例釘（實流不可達，發射端不变式已由 T1 釘）；T3 blade 捎帶一筆後端負例（artifact＋更晚 grammar-hit call→不得 forward 配對）。
- D3 裁定：stage 在 **occurrence** 層（非 entry）——T3 drawer 讀 `occurrence.stage`。
- F-T3-R1 (MINOR, →T4)：drawer 標頭雙重截斷（pathDisplay head…tail 後 CSS 再 clip）→檔名不可讀；解法＝drawer 寬度內撤 second truncate 或改二行佈局。
- F-T3-R2 (MINOR, →T4)：`model.links` 算了、測了、但視圖未消費（實線走 min/max-xPct）——雙真相源；改畫 links 或如實註記並刪死欄。
- FB-07-1 (MAJOR→fix round)：pre-v007 態以**伺服器版本標籤**代理庫時代——發布後永不觸發（幽靈路徑）。修正收斂三態：write-calls-silent 語併入「可能在 v0.0.7 前匯入、同 dataset-id 重跑可得」，isPreV007Release 退場；README/CHECKLIST/spec §3.4 同步實話。
- FB-07-2 (MINOR→fix round)：T3 scratch e2e PREV_RUN 腿因上條過時，一併修復。
- F-T4-R1 (MINOR→fix round)：build.py 預設 OUT_DIR 會髒工作區→mkdtemp 預設。
- F-T4-R2 (INFO)：沙箱首次 pytest 偶發 port-8899 競爭誤紅，兩度複跑乾淨——記錄環境性，非刀責。
- F-T3-R3 (MINOR, →T4)：跨 run `scanned` 含本 run 可讀成「201/上限200」、spine 恰止於 cap 時誤宣未窮盡——語義朝低估安全但措辭需校；連同 F-T2-R1（lane-2 雙截斷 call fixture）、F-T1-R2（亂序補匯尾附釘）、F-T1-R4（fixture 別名注意）、e2e_v006 step-3 翻轉規格，全部入 T4 清單。
