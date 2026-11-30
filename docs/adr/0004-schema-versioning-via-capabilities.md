# ADR-0004 — 契約版本用 capabilities 協商，不加 schema_version 欄

Status: Accepted（v0.0.2.1 刀1 已實施——capabilities 協商落地 openapi，2026-11-30）
Date: 2026-11-30

## Context

`CanonicalEvent` 無版本欄位（known-fields 組：`argus/events.py:195-196`），
版本資訊只在 openapi `info.version`。負載端 `from_dict(strict=False)`
會**靜默丟棄未知欄位**（events.py:198-201）——新舊互傳時資訊無痕蒸發，
不符回溯要求（校準指令 §3.5）。

## Decision

1. **不加 `schema_version` 欄**：v0.0.2 契約已獲 Roy 核准（11/30），
   往 CanonicalEvent 加必填欄屬不必要重寫。
2. `GET /api/v1/instance` 的 `capabilities` 擴一個 `contract_version`
   欄（沿用 `api_version` 已有概念的細化）；整合端與匯入器投遞前
   **MUST** 先讀 instance 並依宣告版本決定行為（v0.0.2 的
   `live_stream: const false` 同款判活紀律，openapi L590 先例）。
3. `strict=False` 路徑 **MUST** 回報被丟棄的欄位名（回傳值或 warnings
   清單，介面細部屬 v0.0.2.1 刀）——降級要誠實，不得無痕。
4. 未來需破壞性改事件模型時，以新 ADR＋新版本契約檔（`contracts/`
   並存）處理，不原地改寫已批契約。

## Alternatives

- 每事件帶 `schema_version`——最直觀，但改寫已批的 v0.0.2 schema 且加
  每列體積；協商式一次查詢覆蓋整批。否決（重寫成本 > 效益）。
- 永不版本化、靠 strict 模式擋——會把相容問題推給 400 錯誤雨。否決。

## Consequences

- InstanceInfo schema 增欄為「只增不改」，向後相容。
- v0.0.3 的 import pipeline 需先 ping instance 再投遞（多一次呼叫）。
