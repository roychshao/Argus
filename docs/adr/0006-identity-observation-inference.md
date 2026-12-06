# ADR-0006 — 三平面法：Identity／Observation／Inference 成文分界

Status: Proposed（待 Roy 裁決——本檔為未來版本的設計基礎，未佔任何已承諾版本 scope；開放問題如實列於文末，本刀零自裁）
Date: 2026-12-06
Depends: ADR-0001（解釋層與事實流分離）、ADR-0002（辨識只用決定性證據）、ADR-0003（methodology 開放字串＋顯示剖面欄欠帳）、ADR-0005（維持 Deterministic Rules）
Source: `.superpowers/research-methodology-profiles/report-draft.md`（owner 已採納其骨幹；本 ADR 取其 §§3、4、8 成文）；`contracts/semantic-pipeline.md` §10／§15／§16／§17；`docs/architecture.md` §2 管線表。

## Context

Argus 的法律事實上已然長出三個平面，但分界從未成文：

1. **身分平面**（ADR-0002）：`methodology` 欄的賦值只出自 `fingerprint ∪ declared`
   兩種決定性證據；全部 miss → 單一值 `unrecognized`；不實作任何 confidence。
2. **觀測平面**（§Derivation／§Evidence-Grounding／§Task-Hierarchy／§Rework）：
   steps、verification_hints、sdd_evidence、tasks、rework、recognition 全是
   讀取期衍生欄——與 `methodology` 正交、不入 storage、不入 revision 比較元組。
3. **推論平面**：confidence、行為分類、「像不像 TDD」——ADR-0002 裁決 3 與
   ADR-0005 已實證否決（rules 360/360、kev 矩陣 `✓✗`=0：規則語料內模型無增量）。

張力由「**沒有專屬 skill／plugin／artifact 的方法論**」撐開：它們的 runtime 不打
指紋、integrator 通常也不宣告，所以**永遠進不了身分平面**（這是正確的判定）；
但若觀測面也綁在身分上（§15 現行閘門「methodology 解析到註冊名才掃」），
它們等於完全進不來——而 §11／§15／§16 證明觀測面本來就該是獨立的門。
另有一筆欠帳：ADR-0003 裁決 5 宣告的「顯示剖面欄」至今零實現，新增一個方法論
實際要動五處分散的資料（見 `docs/architecture/methodology-migration.md`）。

## Decision

本 ADR 提出「三平面法」作為成文分界（一經採納，為契約與代碼的共同上位）：

1. **身分平面（Identity）**——一個 run「是什麼方法論」的唯一答案：
   - `methodology` 欄的賦值載體**只有** `fingerprint ∪ declared`（ADR-0002 不動）；
     `evidence[].type` 值域**保持兩型**。
   - **語法命中（grammar hit）永不構成身分證據；行為相似性（behavioral
     similarity）永不構成身分證據。**兩者想被「順手」接進身分欄，即違反本法
     （紅線，R-9 釘選見研究報告 §7.2）。
   - 解不開就誠實留在 `unrecognized`——不猜測、不誤標、資料不丟。
2. **觀測平面（Observation）**——「事實流裡觀察到了什麼」的呈現：
   - 註冊語法 × 事件字節的 verbatim 命中即得上屏，**與身分解析狀態解耦**
     （`observation_gate: grammar_scoped`，條文見 `contracts/semantic-pipeline.md` §18）。
   - 既有 superpowers 系欄位採 `identity_scoped`——現狀凍結不動，本法純 additive。
   - 承載仍為讀取期衍生欄家族：不入 storage、不入 revision 比較元組、
     重放確定性、缺席＝欄整個缺席（鐵律 2）。
3. **推論平面（Inference）**——永久關門：
   - 任何「多訊號加權 → 像 TDD／像 SDD」的機制，在 ADR-0005 觸發條件成立前不得重啟。
   - revision 鏈是**解釋的歷史**（哪一版依據何種證據改判），**永不反饋給身分判定**
     ——它是記錄面，不是證據來源。
4. **裁線一句話**（研究報告 §8 原文採納）：*辨識不推論，呈現不發身分。一行數據
   能不能上屏，取決於它是不是「註冊語法 × 觀測字節」的 verbatim 命中；一行數據
   能不能改變 `methodology`，取決於它是不是 fingerprint/declared。兩個問題永遠
   用不同的欄、不同的閘門回答。*
5. **Methodology Evidence Profile** 為一個方法論全部描述性資料的單一註冊單元
   （純資料＋純 matcher；它不做判定，判定者讀它）——規格見
   `docs/architecture/methodology-evidence-profile.md`，現況盤點與遷移路徑見
   `docs/architecture/methodology-migration.md`。

## Alternatives（否決選項＋原因）

- **把 grammar 升為第三種身分證據**（grammar-resolved recognition）——否決，三重理由：
  1. **語義錯誤**：「有 spec 檔」≠「在用 SDD」。觀測到 `.kiro/specs/` 式的落盤
     檔案，事實流上無法區分「刻意 SDD」與「剛好有檔」；把它讀成身分正是
     ADR-0002 裁決 5 禁止的那一步（「載入/宣告 skill」≠「遵循該方法論」的同一條線）。
  2. **連鎖破壞**：`ambiguous` 判定要重寫（語法重疊比 marker 重疊常見得多）；
     declared 通道「宣告即身分」的雙通道對稱性破裂。
  3. **法律退化**：身分欄一旦承載這種資訊，原則 9（不誤標）與鐵律 2（缺席不造值）
     就開始漏。解耦方案裡這個歧義不需要被解決——觀測欄只陳述「有檔」，
     讀者自己知道那是什麼意思。
- **規則加分 confidence／統計模型**——ADR-0002 裁決 3、ADR-0005 已兩度否決，不再重啟。
- **觀測平面維持身分閘門不放手**（現狀延長線）——外部方法論語法白註冊、
  全併入「必先宣告才有觀測」一途；把 §11/§15/§16 已證明的「兩個門本來就分開」
  重新焊死，否決（是否改閘門屬 Q2，留待 owner 裁）。
- **被觀察方自持 manifest**（A2A Agent Card 式自我宣稱）——宣稱不構成判定
  （ADR-0002 裁決 5、§15 owner law）；profile 必須是**觀察方的註冊表資料**
  （同 `EVIDENCE_METHODOLOGIES` seam 的定位），否決由 agent 側持有。
- **一個大 adapter 類別統攏所有判定**——違反純資料＋決定性法律的可審性
  （R15 placement law 的既證紀律）；profile 是資料，判定者讀它、不遷入它。

## Consequences

- 本刀 docs-only：不動任何 .py/.ts/.tsx/.json/.yaml，不佔 v0.0.9 scope；
  §18 為 contracts/semantic-pipeline.md 的**純 append**（§§1–17 位元組級不動，
  錨點測試為證）。
- 三平面法若獲採納，ADR-0003 裁決 5 的顯示剖面欄以 profile `meta` 段收攏實現
  （欠帳清法屬 Q3）；分散五處的詞彙依
  `docs/architecture/methodology-migration.md` 分階段收攏，任何階段可獨立停駐、
  停駐不破約（欄位全 optional、profile 缺席＝舊行為）。
- 「沒有專屬 skill/plugin 的方法論」的誠實形態定型：身分照樣 `unrecognized`
  （正確），觀測面依註冊語法如實上屏——**這是誠實，不是矛盾**。
- 推論平面再次確認永久缺席直到 ADR-0005 觸發條件成立；grammar_scoped 觀測
  恰恰是「把 law 寫盡」的持續動作，與觸發條件 3（資料長出 law 覆蓋之外）同向。

## 開放問題（請 Roy 裁——本 ADR 零自裁，逐字承自研究報告 §10）

1. **Q1（契約）**：`evidence[].type` 兩型法是否明文凍結為身分平面專屬（拒絕 grammar 成為第三型）？——研究報告強烈建議「是」（§8 規則 1）。
2. **Q2（閘門）**：`observation_gate=grammar_scoped` 的 §18 amendment 是否批准立約？（不批則 Path B 全併入 Path A：外部方法論必先宣告才有觀測欄。）
3. **Q3（欠帳）**：ADR-0003 顯示剖面欄現仍零實現——是否以 profile `meta` 段作為其唯一合法形態，並登記「前端 hard-code 移除」為 P3 驗收項？
4. **Q4（措辭）**：`unrecognized`∧觀測欄在的雙態同屏，UI 主文案怎麼寫才不暗示「身分失敗＝資料失敗」？（§10「UI 措辭非契約」條文下這是呈現層決定，但值得先立慣例。）
5. **Q5（衝突法）**：兩個 grammar-only profile 命中同一位元組時，觀測面要不要類比 `ambiguous` 的彙總態，還是永遠僅靠出處並列？
6. **Q6（首發）**：P2 的第一個外部 profile 選誰——Kiro 式 SDD（研究報告示範）、GitHub Spec Kit（`.specify/` 語法）、還是 owner 自己工作流裡真實出現的某個？

## Links

- 研究報告（本 ADR 的 source material）：`.superpowers/research-methodology-profiles/report-draft.md`（工作區檔，不入 git）
- 契約 append：`contracts/semantic-pipeline.md` §18（proposed）
- 規格：`docs/architecture/methodology-evidence-profile.md`；盤點：`docs/architecture/methodology-migration.md`
- 前序：ADR-0002（決定性證據）、ADR-0003 裁決 1+5、ADR-0005（推論平面實證邊界）
