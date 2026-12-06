# Argus — Architecture Decision Records（ADR）

一決策一檔。格式：Context（問題與約束）→ Decision（拍了什麼）→
Alternatives（否決的選項＋原因）→ Consequences（後續影響與相容性）。
Status：`Accepted`（Roy 核准）／`Proposed`（待批）。

| # | 決策 | Status |
|---|---|---|
| [0000](0000-codify-historical-decisions.md) | 既有散裝決策成文化（索引） | Accepted（追認） |
| [0001](0001-interpretation-layer-separation.md) | 解釋層與事實流分離 | Accepted（Roy 2026-11-30 裁決 A） |
| [0002](0002-deterministic-methodology-resolution.md) | 方法論辨識只用決定性證據；無命中＝unrecognized | Accepted（Roy 2026-11-30） |
| [0003](0003-open-methodology-field-and-taxonomy-placement.md) | methodology 欄位開放化＋stage_marker 退場＋Activity Taxonomy 定位 | Proposed（v0.0.2.1 刀內實施） |
| [0004](0004-schema-versioning-via-capabilities.md) | 契約版本用 capabilities 協商，不加 schema_version 欄 | Proposed（v0.0.2.1 刀內實施） |
| [0005](0005-system-one-decision-model-evaluation.md) | System-One 決策模型評估：維持 Deterministic Rules，Kev 暫不整合 | Rejected-for-now（Kev 整合）／決策＝keep rules，待 Roy 批 |
| [0006](0006-identity-observation-inference.md) | 三平面法：Identity／Observation／Inference 成文分界 | Proposed（待 Roy 裁決，開放問題 Q1–Q6） |
