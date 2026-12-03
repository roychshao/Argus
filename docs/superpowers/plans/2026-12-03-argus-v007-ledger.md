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
| T2 | pending | — | — | — |
| T3 | pending | — | — | — |
| T4 | pending | — | — | — |

## Findings log
- F-T1-R1 (MINOR, →T2/T3)：多 call 行 artifact↔call 不相鄰——配對必走 raw_ref＋行內語法表命中序，禁 seq 鄰接假設。
- F-T1-R2 (MINOR, →T4)：同 dataset 亂序補匯現走尾附而非 seq-conflict 誠實拒收——無測試釘，T4 補釘。
- F-T1-R3 (INFO, →T2)：存量 artifact payload `summary` 為 absent 非 null（契約合法）；T2 讀取面 absent-as-null。
- F-T1-R4 (INFO, →T4)：`file_path` 別名僅 `write`/`edit` 兩工具；fixture 編寫注意。
