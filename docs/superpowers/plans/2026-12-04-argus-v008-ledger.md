# Argus v0.0.8 SDD Ledger (2026-12-04)
- Plan: docs/superpowers/plans/2026-12-04-argus-v008.md @ 76b8b6c. Design+ruings: specs/2026-12-04-argus-v008-design.md (§4: Roy 1B 2A 3A 4A 12/04).
- R0: model pin unavailable in delegate_task (children inherit session model) — noted, not chosen.
- T1 dispatched (implementer) <now>. BASE=76b8b6c.
- T1 implementer **DONE** `e2a410f`（BASE 02623dc；767+1 pytest 復跑合宣稱；紅線復算空；author/trailer 盤上核驗 OK）。deviations：runtimes/hermes.py mapping +7 usage 鍵（非紅線檔，normalizer 教律要求）；cost_source 聚合=單一值否則缺席（brief 未釘→implementer 決，釘選測試在）。**→T2 承載**：live-first run 的 run_status 可無 usage（sig 橋接），missing_n 要含此形態；derive_all raw-only replay 無 usage＝設計內；遲到 usage 行不重推＝importer 重跑為全量回填正門。reviewer dispatched。
