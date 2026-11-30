# ADR-0000 — 既有架構決策成文化（索引）

Status: Accepted（追認；各條原始核准出處見下）
Date: 2026-11-30（架構校準時建立）

## Context

v0.0.2 之前的架構決策散在 kickoff 筆記、ROADMAP「已定案」節與 SDD
ledgers，無法單點檢索。校準報告（docs/evidence/ 外的 artifacts 區，
2026-11-30）第 6 節建議補 ADR 制度，本檔為追認索引。

## Decision（追認清單）

1. **不採 OTel resource/scope 三層包覆**——單樹模型直接以 tree-reference
   欄位編碼；仍借鑑 append-only 流與 raw/canonical 兩段式管線。
   出處：`docs/superpowers/specs/2026-11-30-argus-v002-kickoff.md` §1。
2. **API contract 格式 = OpenAPI 單檔**，event schema 內嵌
   `components/schemas`（Roy 裁定，禁止外部 $ref）。
   出處：kickoff §2、`contracts/argus.openapi.yaml` 頭註。
3. **扁平 CanonicalEvent**（非三層包覆），三鐵律（閉合 status、
   缺席不造值、raw_ref 必填）由 `argus/events.py::from_dict` 執行。
   出處：kickoff §事件格式、ROADMAP「已定案(11/30 補記)」。
4. **六段管線職責分工**（Integrations/Ingestion/Processing/Core/
   Datasource/Dashboard）與 Raw/Canonical 分離。
   出處：ROADMAP v3「產品組成與責任分工」。

## Consequences

之後的新決策一律開新 ADR，本檔不再擴寫；修改既有決策用取代型 ADR。
