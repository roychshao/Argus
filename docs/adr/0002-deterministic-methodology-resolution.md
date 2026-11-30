# ADR-0002 — 方法論辨識只用決定性證據；無命中＝unrecognized

Status: Accepted（Roy 2026-11-30 裁決：縮小範圍、單一 `unrecognized`）
Date: 2026-11-30

## Context

校準報告把 Workflow Resolution 評為「最小可用」，並預設需要 Confidence
Model 與 Behavioral Inference。Roy 在開放問題裁決時反向下調範圍：
「不該把 scope 放這麼大」——既然只有 N 個 adapter，辨識就該只靠
決定性證據；同時評估過「由 agent 向 user 提問」的互動辨識路。

## Decision

1. 一個 run 被標定方法論，**只有兩種證據**：
   - `fingerprint`：adapter 自訂的決定性標記（例：superpowers 的
     `superpowers:<name>` marker，`argus/adapters/superpowers.py:42`）。
   - `declared`：使用者宣告——在 integrator 設定層宣告所用方法論，
     由該 runtime 的 normalizer 隨事件帶入（宣告通道規格屬 v0.0.2.1 刀）。
2. 全部 miss → 單一值 **`unrecognized`**（不另設 `custom`，Roy 裁）。
   宣告了本安裝無 adapter 對應的方法論名，投影仍為 `unrecognized`，
   但宣告值與出處完整保留在解釋記錄 `evidence[]`（ADR-0001）——
   資料不丟、不誤標。
3. **不實作任何 confidence 分數**：規則加分制與統計模型皆排除。
   解釋記錄只帶證據類型與出處，「有幾分像」不是 Argus 該發明的語義。
4. **不採「agent 向 user 提問」**：違反 read-only 觀察界線（ROADMAP
   原則 6）、只對 live 有效（歷史回放無法倒返問）、且 Argus
   agent-agnostic，不持有各 runtime 的對話迴圈。其需求由 `declared`
   通道無互動達成。
5. 「載入/宣告 skill」與「遵循該方法論」分離：fingerprint/declared 證據
   支持的是 **Workflow Resolution（身分辨識）**，不構成任何
   compliance 判定；compliance 屬 Methodology Interpretation 的
   stage/transition 對照，另檔規格（v0.0.2.1 刀）。
6. **判測不得只依賴截斷文字**：fingerprint 匹配必須能取得完整文字
   （經 `source.raw_ref` 回查 raw store）。現行 goal 500 字元截斷
   （`argus/runtimes/hermes.py:470`）為已知誤判源（marker 落在 500 字後
   → 錯標 unrecognized），實作修正列 v0.0.3（integration-contract §4
   既有欠帳，本 ADR 升格其為契約規則）。

## Alternatives

- 規則加分 confidence（原報告建議 a）——Roy：仍是發明沒有證據支援的
  語義層，延後到有行為辨識需求實證時再重啟 ADR。
- 統計/模型推論——黑箱違反 Evidence-Based 原則，直接否決。
- `custom` 與 `unrecognized` 二分——多一個詞但無新增資訊（宣告值已在
  evidence 裡），Roy 裁單一值。

## Consequences

- v0.0.2.1 的 Detection/Resolution 契約薄化：無 signals 權重表、無狀態機，
  只剩證據類型與匹配紀律。
- 前端每方法論專屬呈現的依據＝解釋記錄的 `methodology` 值（profile 欄位
  見 ADR-0003）；`unrecognized` 一律走一般 Run/Event 視圖（原則 9 不變）。
- 「是不是軟體開發」（Workflow Detection）的判定邊界仍開放——本 ADR 只
  定「哪種方法論」；非開發 run 依 Roy 裁示：照常顯示＋標註「未觀察到
  開發活動」，標註機制屬 v0.0.2.1 契約範圍。
