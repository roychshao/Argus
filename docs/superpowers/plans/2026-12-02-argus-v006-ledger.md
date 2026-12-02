# Argus v0.0.6 SDD Ledger

- Plan: `docs/superpowers/plans/2026-12-02-argus-v006.md`（BASE：branch `v0.0.6`，kickoff `9e05086`）
- Spec: `docs/superpowers/specs/2026-12-02-argus-v006-design.md`（含 Roy 12/02 開工三修正）
- 基線：437 pytest（+1 環境 skip）/ 289 vitest @ 9e05086 起算。
- R1: Roy 修正 1——phase 狀態只由 run_status/worker_status 事件判，marker 永不構態（已入 design §5.2 與 plan T1）。
- R2: Roy 修正 2——措辭禁用「觀測完整」；僅陳述「觀察到 X／未觀察到 X」（design §5.4 表＋plan T4/T5）。
- R3: Roy 修正 3——v0.0.7＝Artifact Intelligence 平移保留、Advanced Observability→v0.0.8（被迫最小挪動），Roadmap 其餘零重排；插版位 v0.0.5.1 預留。T5 照此改 ROADMAP。
- Model pin：delegate_task 無 model 參數，children 繼承 session model（慣例記錄，未假裝選過）。

## Task log

- T1 implementer dispatched 12/02（deleg_ab10fbdb；branch HEAD 38fbc2d→ledger commit ef5c841）。Briefs 全數含 Global Constraints＋Review Focus（task-N-brief.md）。Pin 盤點確認：T1 不觸四 Core pin 檔（storage/app/interpretation）；re-pin 責任歸 T2（兩測試檔頭已載明 update-owner 慣例）。
