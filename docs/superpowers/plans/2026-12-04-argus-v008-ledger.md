# Argus v0.0.8 SDD Ledger (2026-12-04)
- Plan: docs/superpowers/plans/2026-12-04-argus-v008.md @ 76b8b6c. Design+ruings: specs/2026-12-04-argus-v008-design.md (§4: Roy 1B 2A 3A 4A 12/04).
- R0: model pin unavailable in delegate_task (children inherit session model) — noted, not chosen.
- T1 dispatched (implementer) <now>. BASE=76b8b6c.
- T1 implementer **DONE** `e2a410f`（BASE 02623dc；767+1 pytest 復跑合宣稱；紅線復算空；author/trailer 盤上核驗 OK）。deviations：runtimes/hermes.py mapping +7 usage 鍵（非紅線檔，normalizer 教律要求）；cost_source 聚合=單一值否則缺席（brief 未釘→implementer 決，釘選測試在）。**→T2 承載**：live-first run 的 run_status 可無 usage（sig 橋接），missing_n 要含此形態；derive_all raw-only replay 無 usage＝設計內；遲到 usage 行不重推＝importer 重跑為全量回填正門。reviewer dispatched。
- T1 review 103f1a7? 否——reviewer verdict **APPROVE_WITH_MINORS**（F-T1-R1/R2 MINOR、R3–R8 INFO、零 MANDATORY）。盤上：紅線四檔 byte-zero、openapi 純 additive（'-'=0）、RE-PIN hash 對 e2a410f 複算等值、events.py 恰 1 '-' 行（frozenset 延伸）。
- F-T1-R1（determinism 釘屬觀察面、sort 可繞全suite綠）→ micro-fixer dispatched（兩 home 反插入序測試；reviewer 已證 clean=DIVERGE 配方）。bounded 結案由 controller 跑 gate＋突變抽驗，不燒 re-review（配方即 reviewer 之 /tmp 實證）。
- F-T1-R2（usage 漂移語義）三探針要點**更正 implementer 宣稱**：「importer 重跑＝全量回填正門」在 import-first-漂移情態不成立（會永久 id-conflict、留 stale 值）；live-first＋import 重跑＝**同 run 兩筆 run_status facts**（有/無 usage 並存）。→ 承載：**T2 必讀**——stats_view 要定義 terminal run_status 取哪筆（禁雙計、usage-vs-missing 一致性）＋stale-but-present 歸屬規則；CHANGELOG（T6）要按誠實法寫明「usage=首到事實，事後漂移不覆寫」。R1 first-arrival 教義下行為可接受、文件義務 MANDATORY。
- T1 結算路徑：fixer 綠＋controller 突變抽驗後＝settled，T2 開。
