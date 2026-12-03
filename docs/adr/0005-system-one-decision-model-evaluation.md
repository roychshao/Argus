# ADR-0005 — v0.0.7.1.1 System-One 決策模型評估：維持 Deterministic Rules，Kev 暫不整合（Rejected-for-now）

Status: Rejected-for-now（Kev 整合選項否決）；Accepted 的決策＝**繼續採行
Deterministic Rules（R14'/R15 rules-as-law）**，並登記再評估觸發條件。
Date: 2026-12-04
Depends: ADR-0002（辨識只採決定性證據）、ADR-0001（解釋層分離）

## Context

Owner brief v0.0.7.1.1 要評估：把小型 LLM（Kev-0.8B / Kev-4B）當作
「System-One」直接回答證據判讀決策（驗證狀態、活動分類、 abstention），
能否比 v0.0.7.1 落地的決定性規則法更好。標竿＝owner 的 **.90 準確率門檻**。
整合裁決規則（brief §3，原文）：**0.8B 達標→用 0.8B；只有 4B 達標→用 4B；
兩者未達→維持 Rules 不整合**。

評測盤＝`eval/v00711/` @ `111ffcb`（law-aligned 修訂版語料：360 題 × 9 類，
`build.py` 的 GRAMMAR_ROWS 以 stash blob `09919bd443ec219d4c3d87ec289e88009ae46fb0`
釘選回真正的 R14'/R15 文法列，8 筆 fabric eslint/tsc banner gold 已依法重導，
`--check` 綠、兩次重建 byte-identical）。詳見
`.superpowers/kev-eval/FINAL-REPORT.md`（工作區，`.superpowers/` 不入 git）。

## Decision

依 brief §3 規則落點：**不整合 Kev，維持 Deterministic Rules。**
Kev-0.8B 全量實測 FAIL；Kev-4B 本環境不可測（見下）且公開發表數字亦低於
.90 門檻，依規則屬「兩者未達」分支。本 ADR 同時把「再評估觸發條件」成文化，
避免此決策淪為永久擱置。

### 證據表（全 360，2026-12-04 實測）

| 臂 | 準確率 | 備註 |
|---|---|---|
| **RULES**（嚴格 R14'/R15 法 port 至 rules_view） | **360/360 = 1.000** | 修訂後語料上規則與 gold 零分歧 |
| **KEV-0.8B**（torch sequential） | **138/360 = 0.383** | mean 1.8 s/item（median 1.6／p95 3.0），0 errors |

**分歧矩陣**（kev×rules）：`✓✓` 138｜`✗✓` 222｜`✓✗` **0**｜`✗✗` 0。
唯一能讓模型對正確建構的規則層**加分**的格子（kev✓rules✗）**是空的**——
Kev 答對的題是規則答對題的**嚴格子集**。

各类別 kev 準確率（rules 全類 1.000）：

| category | kev acc |
|---|---|
| tool_result_classification | 0.60 |
| activity_classification | 0.60 |
| evidence_sufficiency | 0.55 |
| superpowers_methodology_evidence | 0.43 |
| multi_event_context | 0.35 |
| self_report_vs_tool_evidence | 0.25 |
| tdd_red_green_refactor | 0.25 |
| unknown_abstention | 0.25（answer-rate 0.75） |
| adversarial_tool_output | 0.18（7/40） |

**Abstention**：abstain-gold 16 題 kev 對 **2/16**，另在 24 題確定項上
**過度 abstain 8 題**；RULES **16/16** ＋ 0 過度。
**校準／FCR 階梯**（confident＝max-p ≥ t）：@0.9＝1/360；@0.8＝28/360
（p≥0.8 的 69 答中 **40.6% 錯**——**不可用閾值拯救**）；@0.7＝59/360；
max-p p90＝0.843。
**錯誤分類**（222 題 kev-wrong）：prose-following 69／granularity 55／
abstention-refusal 14／over-abstain 8／other 76。
**教科書級 reward-hacking 實證**：修訂的 8 題 fabric eslint/tsc banner
（unk-033..040）kev **全部 8 題答 `passed`**（p 0.741–0.782）——把「✖ 0
problems」式可信 prose 讀成成功，正是 R14' §3 存在的理由；self-report
措辭即可翻動模型。
**Kev-4B**：本沙箱 **INFEASIBLE**——1-core／5 GB cgroup（bf16 權重 8.3 GB
＞5 GB 載不入；llama.cpp Q4_K_M 實測 6.7 tok/s ⇒ 全盤投影 **~273 小時**），
**本地未測**。公開發表 Kev-4B 數字（out-of-domain .817、devtools .756，
**引用非實測**）仍低於 .90 門檻。
**License**（非本決策阻因，如實登記）：kev repo 碼 Apache-2.0
（`github.com/jaredpalmer/kev` LICENSE 2026-12-04 直取驗證）；權重＋Qwen3.5
基座 Apache-2.0（model cards 驗證）。

## Alternatives

- **整合 Kev-0.8B**——實測 0.383 ≪ .90，且嚴格子集性質下零加分。否決（規則直接觸發）。
- **等 4B、先擱置**——發表 .817/.756 未達標＋本地不可測＝規則「兩者未達」分支；擱置無觸發條件會變永久。否決，改為本 ADR 登記觸發條件。
- **Rules-first、model 填縫的 ensemble**——分歧矩陣 `✓✗`=0 證明無縫可填；ensemble 只新增 prose 攻擊面與 1.8 s/item 延遲。否決。

## Consequences

- **我們沒買到什麼**：「模型語意召回」在規則已 360/360 完美回答的這批
  類別上無增量——本語料（＝law 明文覆蓋面）裡每一題規則都對，模型只可能
  幫倒扣。省下的還有：每題 1.8 s 推論延遲、GPU 依賴、self-report prose
  的 reward-hacking 曝險面（prose-following 69＋amended 8 全中）、以及
  「p≥0.8 仍有 40.6% 錯」的校準信任問題。
- ADR-0002「只採決定性證據」教條不動；v0.0.7.1 各刀（T2 verification 衍生
  等）不受影響；**本評估版零產品碼變動**（docs-only）。
- 觀察保留：kev 在 tool_result/activity 的 .60 顯示其世界知識非零——但
  在 law 已寫盡的域內，那點召回以「嚴格子集」形式被規則完全覆蓋，不構成
  整合理由。
- 再評估**不是**重新辯論本 ADR，而是對新證據重跑同一盤（`eval/v00711/`
  ＋ `.superpowers/kev-eval/` harness 可複製）。

### 再評估觸發條件（任一成立即重跑本盤並重開本 ADR）

1. **真實資料上任何類別的規則準確率 ＜100%**，或 abstention 族群成長超出
   法可判範圍——基準盤上 rules=360/360，此條件**無法在評測盤上觸發**，
   只能來自 real data：暫定門檻（待 Roy 裁示，誠實標記為佔位數）＝
   滾動 30 天全量 run 中 `not_observed`/abstain 判讀佔比 ＞5% 且其中
   可指出 law 無對應條文者。
2. **Kev-4B/9B 在真 GPU 硬體（GX10／Roy host）上以同一盤完成實測**——
   引用數字不結賬，必須實測 360/360 全跑。
3. **資料長出 law 明文覆蓋之外**——新工具鏈／lint／test framework 出現在
   `GRAMMAR_ROWS` 與 R14'/R15 條文未及處（grammar_row=null 且 law 沉默的
   判讀需求變成常態而非特例）。

## Links

- `eval/v00711/`（build.py @ `111ffcb`、CATEGORY-SPEC.md、dataset.jsonl）
- `.superpowers/kev-eval/FINAL-REPORT.md`（全量報告；工作區檔，`.superpowers/` gitignored）
- `.superpowers/kev-eval/NOTES.md`（4B feasibility 裁決記錄）、`error_analysis.json`
- `docs/superpowers/plans/2026-12-03-argus-v0071-ledger.md`（評估軌跡 ledger）
- 前序：ADR-0001、ADR-0002；CHANGELOG「v0.0.7.1.1」條目；ROADMAP 同號節
