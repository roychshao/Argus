# Argus v0.0.9 SDD Ledger (2026-12-05→06)
- Instruction: docs/instructions/2026-12-06-argus-v009-instruction.txt (owner, 12/06; canonical). Design/mapping: specs/2026-12-06-argus-v009-design.md. Roadmap section added.
- Base note: branch v0.0.9 from v0.0.8.1 tip 686cc89; v0.0.8/0.0.8.1 remain in human review (rebase-on-fixes).
- Data-source mapping done at dispatch (events.py:35-95, hermes.py:287-315, steps.py:189, evidence grammar ledger-line table). Dependency edges: NO source -> honest Not observed; instrumentation proposal NOT built (0-scope rule).
- N1 + H1 dispatched BASE=634afe6-lineage tip (this commit).
- H1 DONE `9d3ae07`→merged `5c028ac`-lineage（盤上 1008+1＝966+42 釘）。edges＝FK only、cycle/dup/conflict/missing-target 不修復只表態、tasks 鍵 **fact-gated**（presence＝task facts 存在 and 非方法論閘——對 Roy 12/06 generic-face 問題屬正確側；全文閘矩陣=audit knife 在飛）。RE-PIN f2d3aa…、§16 append-only、anti-inference 六式零邊實證。H2 待 N1/audit 結果路由（SuperpowersWorkflow 共用檔）。
- N1 DONE（5 刀 `a7aeef4..6b4d480`）→merged：register 三項除名（雙證據）＋新增 class-guard 防線（順帶如實浮出 ds-section/ds-tooltip 兩個 documented-negative，列 owner 可選項）；D 複審＝wt-seg 例外維持（拓寬會造成互竊命中）、zone-6 40px×20 無退步。盤上 1008+1／818。**owner 問題（generic-face 閘矩陣）改道**：H2 待 audit 結果定 generic 面設計；K1（rework 衍生）先行。
