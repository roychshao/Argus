# Argus v0.0.6 SDD Ledger

- Plan: `docs/superpowers/plans/2026-12-02-argus-v006.md`（BASE：branch `v0.0.6`，kickoff `9e05086`）
- Spec: `docs/superpowers/specs/2026-12-02-argus-v006-design.md`（含 Roy 12/02 開工三修正）
- 基線：437 pytest（+1 環境 skip）/ 289 vitest @ 9e05086 起算。
- R1: Roy 修正 1——phase 狀態只由 run_status/worker_status 事件判，marker 永不構態（已入 design §5.2 與 plan T1）。
- R2: Roy 修正 2——措辭禁用「觀測完整」；僅陳述「觀察到 X／未觀察到 X」（design §5.4 表＋plan T4/T5）。
- R3: Roy 修正 3——v0.0.7＝Artifact Intelligence 平移保留、Advanced Observability→v0.0.8（被迫最小挪動），Roadmap 其餘零重排；插版位 v0.0.5.1 預留。T5 照此改 ROADMAP。
- Model pin：delegate_task 無 model 參數，children 繼承 session model（慣例記錄，未假裝選過）。

## Task log

- T1 implementer dispatched→DONE commit `d0fa8a4`（494 綠、3 mutations RED）。
- T1 review（deleg_a2289481）：REQUEST_CHANGES—F-T1-R1 **CONFIRMED**（controller dispatch 規則本身缺陷：interrupted 被折成 done；reviewer /tmp fix-probe 證 honest gate 全綠無需改枚舉）＋R4(報告計數誤)/R5(fixture 形)/R6(折疊序釘)/R8(ok 語義)。
- R4: controller 裁決→amendment commit `b33bebc`（design §5.2 折疊序＋failed 入 phase 值域；plan T1 介面行同步），未派工刀 brief 全重抽。
- T1 fix round 1（deleg_ba14255c）：DONE commit `1e20264`（502+1 綠；M4 mutation 殺 3 pins；報告計數已訂正 M2=18/M3=7）。
- T1 結算（controller bounded close，依 reviewer 已 fix-probe 例外條款）：red-line diff=零（contracts/collector/storage/app/interpretation/query/web）✓；pin hashes==常數 ✓；全 pytest 502 passed+1 skip ✓；獨立 mutation 重跑（done-gate 退化）殺 interrupted 三釘 ✓；commit metadata Roy+trailer ✓。
- T1 CLOSED。R2/R3/R7 記錄為後續刀驗證項（R7：steps.py 不在 import-lint 掃描面→T2 紅線測試補 coverage）。

- T2 implementer（deleg_0fdb0796）：DONE commit `0c9ec76`（529+1 綠；三 mutations RED；pins re-釘 declaration 在 commit body；紅線 sentinel 新測試）。Deviations：(1) jsonschema 讓步（→見 review R1）(2)(3) 合法 (4) 基線數實為 502。
- T2 review（deleg_a31efaa3）：**APPROVE_WITH_MINORS**。F-T2-R1 Important：`_strip_additive` 讓步「T3 後自動失效」宣稱**為假**——T3 必須以真 openapi properties 取代並還原嚴格驗證（**T3 進場條件**）；undeclared nested-key 吞沒漏洞連帶修。R2(bytes marker 雙通道皆不可見，一致性可接受)/R3(報告措辭訂正)為 Minor。E 門證真實管線（/ingest 正門→RunDetail steps 實例 refs 全部回到 raw 孿生）——非循環 fixture。
- R5 裁定（T2 開放項結算，供 T3/T4）：RunDetail `recognition` schema 型別＝optional、enum 四值+null（wire 上新 server 恆有；欄缺席必須對新 client 合法以維持向後相容）；steps/hints 欄同 optional；instance 形 freeze＝{marker,skill,event_id,seq,ts,worker_id,ordinal}；T4 分流以 steps 鍵缺席為準（無 steps:null 案例）。
- T2 CLOSED。
- 訂正（T3 review gate C 裁決）：F-T2-R1 之「讓步」自始只存在 tests/test_backend_api.py（T2 報告原文即如此）；生產碼 argus/ 任何 commit 都無 jsonschema 依賴，server 無 runtime 驗證器——生產驗證從未被放寬。T2 dispatch 文「query.py 兩處」為 controller 引用誤導，結算照 reviewer 裁決定案。
- T3 implementer（deleg_3767ef54）：DONE commit `97f3392`（541+1 綠；契約 diff=僅兩檔；products zero-diff；sentinel re-pin 依檔頭慣例）。
- T3 review（deleg_30eb1b5b）：**APPROVE_WITH_MINORS**；additive-only 以獨立 YAML 深比對證明；steps schema 巢狀全 strict（additionalProperties:false+required 全套）。F-T3-R1/R2（§10 兩處文字）由 controller 直修（docs 微修條款，見下 commit）；F-T3-R3（巢狀 strictness 缺行為級釘，4 asserts 可關）→ **MANDATORY CARRIED FIX 進 T5**；F-T3-R4/R5 Info 記錄。RELEASE_VERSION 仍 0.0.5（mid-branch 側欄屬預期，T5 收刀配對處理）。
- T3 CLOSED。
