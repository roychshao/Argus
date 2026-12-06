# Argus v0.0.9 SDD Ledger (2026-12-05→06)
- Instruction: docs/instructions/2026-12-06-argus-v009-instruction.txt (owner, 12/06; canonical). Design/mapping: specs/2026-12-06-argus-v009-design.md. Roadmap section added.
- Base note: branch v0.0.9 from v0.0.8.1 tip 686cc89; v0.0.8/0.0.8.1 remain in human review (rebase-on-fixes).
- Data-source mapping done at dispatch (events.py:35-95, hermes.py:287-315, steps.py:189, evidence grammar ledger-line table). Dependency edges: NO source -> honest Not observed; instrumentation proposal NOT built (0-scope rule).
- N1 + H1 dispatched BASE=634afe6-lineage tip (this commit).
