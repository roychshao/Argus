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
| T1 | implementer done (`a4b66ec`; 582+1，紅線 diff 空，deviations D1 row-tail／D2 replay-scoping) | review 進行中 (deleg_be68798a) | — |
| T2 | pending | — | — | — |
| T3 | pending | — | — | — |
| T4 | pending | — | — | — |

## Findings log
（空）
