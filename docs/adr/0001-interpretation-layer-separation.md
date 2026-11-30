# ADR-0001 — 解釋層（Interpretation Layer）與事實流分離

Status: Accepted（Roy 2026-11-30 裁決：方案 A）
Date: 2026-11-30

## Context

校準報告判定「事實層 vs 解讀層未分離」，三個證據點：

- superpowers 階段名嵌在核心模型：`argus/trace.py:51`（`Stage.kind`
  Literal）、`contracts/argus.openapi.yaml` `StageMarkerPayload.stage_kind`
  enum——違反「不得把特定方法論的 Stage 名當通用分類法」。
- `StageMarkerPayload` 現行 description 把解釋產物定義成「injected by a
  methodology adapter」的事實流事件——與 `contracts/storage-policy.md` §3
  「canonical = raw 的衍生物、replay 重導出」矛盾：重放會重複注入，
  並與 append-only 衝突。
- `argus/interfaces.py::MethodologyAdapter.classify` 一個函數同時做
  detection + resolution + interpretation，並回寫 `run.methodology`
  （`argus/adapters/superpowers.py:101-113`）。

任務要求（校準指令 §3.5）：run 先判 unrecognized、之後取得明確證據時，
系統要保留辨識歷程而非無痕覆蓋。

## Decision

新增 **Interpretation Store**（與 Canonical Store 分離的儲存層），承載
版本化的**解釋記錄**：

| 欄 | 語義 |
|---|---|
| `run_id` | 被解釋的 run |
| `methodology` | adapter id 或 `null`（→ 投影為 `unrecognized`） |
| `evidence[]` | `{type, ref, value}`——type ∈ `fingerprint | declared`（ADR-0002）；ref 指回 canonical event 或宣告來源 |
| `supersedes` | 上一版解釋記錄 id——辨識歷程鏈 |
| `produced_by` | 產生本記錄的 component（normalizer / adapter / user-declaration） |

規則：

1. CanonicalEvent 事實流**零解釋內涵**；事件欄位與枚舉不新增方法論專有名詞。
2. 解釋記錄是衍生物：可從 canonical（必要時經 `raw_ref` 取全文）重算，
   與 Canonical Store 同享 storage-policy §4 的「可回收、可重建」定位。
3. 改判 = append 新記錄＋`supersedes` 鏈，**永不原地覆蓋**；重放整條
   事件流可復現每一次判定及其依據。
4. Adapter 職責收窄為「canonical events → 解釋記錄」的純函數；
   不寫事實流。Methodology Adapter Interface 的簽名修訂屬 v0.0.2.1 刀內。

## Alternatives

- **B：判斷當作事件混入單一 append-only 流**（新增 resolution/stage_marker
  類事件 kind）——省一個儲存層，但重放時解釋事件被重複寫入，事實與意見
  同流，违背 storage-policy §3 的 derived 定位。Roy 否決。
- **純讀時重算、不持久化**（現 v0.0.1 形態）——無辨識歷程可存，直接不滿足
  §3.5 要求。否決。

## Consequences

- v0.0.3 Backend 儲存設計多一個 Interpretation Store（schema 於 v0.0.2.1 定）。
- `stage_marker` 的事實流承載角色退場（細部相容處理見 ADR-0003）。
- Dashboard 的「方法論 badge ＋判定依據」檢視改讀解釋記錄，可展開 evidence[]
  到原始事件——驗收問題「How was it identified?」自此有資料可答。
