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
- T3 CLOSED（wording 微修 commit `a881eea`；541+1 續綠）。
- CARRIED FIX → T5（MANDATORY）：F-T3-R3 補 openapi 巢狀 strictness 行為級釘（4 asserts：instance/phase/hint/recognition 各塞未宣告鍵→REJECT）。
- T4 implementer（deleg_6a026dcc）：DONE commit `2e4a95c`（vitest 289→317、tsc/build 綠、argus/contracts/collector 零 diff、兩 mutation RED）。
- T4 controller live smoke PASS（seed 正門 11 runs；superpowers run：steps 20 實例、phase 態含 unobserved、finish→review 回收釘；plain：steps 缺席；DOM 錨 sp-rail 1/0 vs events-page 0/1；截圖 vision 覆核 t4-smoke-{sp-run,plain-run}.png 乾淨）。
- SUSPECT 交 reviewer：plain-run zone-5 仍是舊靜態卡文案（「來源未提供」語義未錯但脈絡過時——§5.3 要求換 hints 表＋空態）。
- T4 review dispatched（deleg_d3d5b40f）。
- R6（OWNER 直令 12/02，經 controller 注入）：Roy 看 t4-smoke-sp-run 截圖判「一條一條列出來沒人想看」→ workflow 必須**畫出來**：橫向 pipeline rail hero（節點圖形編碼狀態、回收弧線、節點抽屜），列表降為次要摺疊。處置：throwaway mock（deleg_350041f6）給 Roy 核方向→核准後 design §5.5 amendment＋T4 fix round 2 重寫 SuperpowersWorkflow 視覺層（stepsModel 純層與測試保留）；T4 review 照常跑完（機械面發現仍有效）。
- T4 review（deleg_d3d5b40f）：**APPROVE_WITH_MANDATORY_FIXES**。gate2/3/5/6/7 全 PASS（copy 逐字元比對、防禦性降級、遮罩鏈、守衛覆蓋、舊 server 容忍）；**F-T4-R1 MAJOR**：委派 anchor 用 href="#fact-stream" 撞上 hash router→整頁跳回 Runs 列表（playwright 實證；報告宣稱「瀏覽器自動展開」為假）。修復歸屬：併入 T4 fix round 2＝R6 redesign 重寫刀（節點抽屜取代錨跳，規則：任何站內跳轉不得用 href hash）；probe 腳本 /tmp/t4_anchor_probe.py 轉 T5 e2e 斷言素材。F-T4-R3 Minor（去遮罩計數正則）→fix round 2 順帶。Zone-5 舊文案 **T5-carry（mandatory）**＋glyph 漂移 F-T4-R4 Info。T4 機械層結算保留；視覺層待 R6 mock→Roy 核→amendment→fix round 2。
- R6 定案：Roy 12/02 回「對」核准 mock 方向→design §5.5 amendment 落地（cockpit rail＋右抽屜＋hairline 摺疊列＋五點執行修正清單：減框、弧線型獨占、抽屜欄寬、雙重編碼、跳轉禁 href）。T4 fix round 2 派工中；藍圖＝mock-sp-v2.html。
- T4 fix2（deleg_a62c58db）：DONE commit `244942e`（vitest 328 綠、tsc/build 綠、stepsModel 純層零 diff、紅線空、三 mutations RED；F-T4-R1 殺死：href-hash 全站 0、worker 點擊後頁面掛載+details.open 實證）。
- Controller 結算核驗：vision_analyze 兩次逾時（記錄降級），改 DOM 幾何轉存證：六節點同 y=432 橫排、hero 364/900=40%、點弧回收 path、bootstrap 前節點含「來源通常不記錄」、時間戳 0 換行、cardish 僅 3 大卡＋hairline——結構合規。截圖 t4f2-*.png。
- T4 CLOSED（含 R6 redesign 全落地）。carry 至 T5：F-T3-R3 行為釘、zone-5 文案、t4_anchor_probe 素材轉 e2e 斷言。

## T5（e2e＋verification 收尾＋版本文書）

- T5 implementer 派工：carried mandatory fixes CF1/CF2/CF3 全落＋e2e_v006＋文書刀。commits `4f6d2af`（test/CF1）、`fc2fa7b`（fix/CF2）、`956c637`（chore/CF3）、`6f88ef7`（fix/F-T5-R1 e2e 新發現）、`9c2be9f`（docs 收尾）。紅線 `244942e..HEAD -- collector/ contracts/` 空；`docker/` 僅 CHECKLIST.md。
- **CF1（F-T3-R3）**：`tests/test_contracts.py` 加 4 站點行為釘（真 `t3_wire` payload×真 validator 路徑，ghost_key 注入必 REJECT＋錯誤可歸因）；**mutation 驗收 4/4 一比一**：逐站翻 `additionalProperties` →恰好該站 pin RED（working copy 測畢還原，contracts/ 零 diff 覆核）。
- **CF2（F-T4-R2）**：zone-5 通用視圖換 reviewer 逐字文案（export `ZONE5_GENERIC_TEXT`，one-literal-source 釘）、退役句「需 v0.0.4+ 的 collector 資料面」grep 釘除、e2e 步驟 3 -live 斷言頁面文字；**EMPTY_HINTS_TEXT 不動**（F-T4-R4 裁決：R6 核准 mock 帶全形斜線原文，改字＝無通道下擅動 owner-approved 文案——保守不變更註冊為 deviation 1）。vitest 328→331→332。
- **CF3**：慣例先行查證（`f7711b3`＋`fcd4199` 前例、`git log -S` 證 openapi info.version 非 release 面）：RELEASE_VERSION/app.version/test pin 三處齊動 0.0.6、contract_version 0.0.3 不動、**APP_BASE_SHA256 同 commit 依 UPDATE 慣例重釘**（storage 釘不動；查證無任何 pin hash query.py——fake-runtime 釘 storage+app、fake-methodology 釘 interpretation+storage）；live `/instance` 斷言 0.0.6/0.0.3 雙欄。
- **e2e_v006.py**：連續兩輪全綠（含 ARGUS_E2E_DEAD=1 loud death 實證）。覆蓋＝brief 步驟 1–8：seed 掃描盤點（11/11 經 ingest 正門）、結構分流 DOM 斷言（rail 1/0 vs events-page 0/1、節點 6、glyph↔wire 狀態逐節點對照）、抽屜時間戳單行幾何釘（92px 欄 ellipsis 屬設計內，改以 offsetHeight/scrollHeight 判行）、**F-T4-R1 點擊回歸**、**live 時效釘**：同 run insufficient→(終態)unrecognized→(marker)recognized→(追加後 marker)instances 1→3 ∧ **interpretation_id 恆等**＝query-time 派生反證成功、空庫對照、五視口×兩視圖零 h-overflow、latency N=20：p50 **1.4–2.8ms**/p95 2.4–3.6ms（plain 參照 0.4–0.8ms；v0.0.5 基線為 hook→SSE 異量如實標，>10× 未觸發）→ `latency-v006.json`。
- **F-T5-R1（e2e 新發現，本刀內殺）**：rail 邊節點 `.sp-skills` popover 於所有桌面視口撐爆 scroll box（1298>1280；opacity:0 仍擴充滾動盒）——T4 僅驗過 390 脊線視口故漏。theme.css first/last clamp 兩規則（純 CSS、JS 寬度分支零枚釘續綠）＋CSS 來源釘；斷言方向＝修產品非放寬閘門（步驟 7 零 h-overflow 屬 brief 條文）。
- 文書刀：ROADMAP 新增 v0.0.6「Methodology Observability Deepening」節（逐刀✅＋❌誠實清單：GX10/Docker NOT RUN 0/5、v0.0.5 0/8 照實未結、TEST/VCS 詞彙映射如實空缺、arm 不對稱登記觀察事實）；**僅 Artifact Intelligence/Advanced Observability 兩節動標題與依賴編號（→v0.0.7/v0.0.8，Roy 修正 3），其餘章節零字元變動（diff 覆核＝兩行標題）**；插版位 v0.0.5.1 寫入「開發管理要求」。CHANGELOG＝T3 amendment 刀歸屬（F-T2-R1 落點）＋R6＋Roy 三修正全記錄；README＝workflow 視圖使用說明半頁＋基線鏈補至 v0.0.6（順帶 fixes v0.0.5 漏登）；docker/CHECKLIST.md＝v0.0.6 清單 0/5 NOT RUN（舊庫 ALTER 第一項）。
- Gates：pytest **545+1**（541+1 基線＋4 CF1，零流失）、vitest **332**、tsc/build 綠、e2e ×2 綠、簡繁 sweep 零、commit metadata Roy+trailer ×5。
- Concerns（供 review）：①步驟 5(b) `rid_b != rid_a` 是把 recognition 在比較元組內的契約行為釘——未來裁決改元組需同步重讀該釘；②「隱形但渲染」溢出族（本類 F-T5-R1）CSS 名釘會隨重命名失效，持久防線＝五視口 scrollWidth 腿，後續刀不得裁；③若未來版讓 unrecognized run 也帶 hints，ZONE5_GENERIC_TEXT 即成新過時文案（同款失效模式已如實註冊）。
- T5 DONE，待 review。tag `v0.0.6` 俟 Roy 核准後由 controller 打。

- T5 implementer（deleg_ecfb7769）：DONE 5 commits `4f6d2af fc2fa7b 956c637 6f88ef7 9c2be9f`（pytest 545+1、vitest 332、e2e 8 步×2 連綠＋dead-gate loud、F-T5-R1 邊緣節點溢出實裝修復）。
- Final review（deleg_64957f79 雙席）：**Seat A APPROVE（零修項）／Seat B APPROVE**。FB-02 Minor（app.py 一行 version bump 在 plan 字面 allowlist 外——v0.0.4/0.0.5 先例正當，下版 plan 明列）。
- Controller 版本論證考古結案：R-T4-1「三層」= query RELEASE／FastAPI-openapi(app.py)／test pin；contracts 靜態 yaml info.version 0.0.2＝契約身分非 release 層（git show fcd4199 證其改動面為 app.py+pin）——Seat B 反駁成立，無缺陷。
- 驗收報告 PDF 落 docs/evidence/argus-v006-acceptance-report.pdf（簡繁 sweep 修正 1 處「構態」）。
- **v0.0.6 RELEASE-PENDING-OWNER：全部刀結算、終審 clean；待 Roy 親批 → tag v0.0.6。**

- Owner 視覺直令（Roy 12/03）：側欄深色帶未及頁底→修復 commit `0989a8f`（flex 全高＋sticky brand；直播指示移至帶底）；e2e 步驟 7a 加幾何斷言（修復前 RED：gap 975px 實證）。vision 覆核三項全過；「19/20 列」疑問經 DOM 探針駁回（fingerprint chips=20，截圖視錯）。e2e 斷言與腳本依 v0.0.5 先例留在 .superpowers（gitignored，closeout 歸檔）。
- 驗收報告 PDF 重製（8 頁，含畫面記錄 4 張＋側欄修復註記），簡繁 sweep clean。

- Controller metadata 修正：child 修復刀 author email/trailer 形制錯誤（roy@argus.local＋Co-Authored-By: Hermes <agent@>）→ commit-tree 重寫為 c34bc2c（fix）＋042191b（docs），author/committer＝Roy/roych.shao@gmail.com、trailer 正字；舊 hash 0989a8f/bf41d06/41e747d 成 dangling 屬預期非篡改。重寫後 pytest 545+1／vitest 332 複綠、樹 clean。

- **RELEASE 12/03：Roy 親批「批准」→ ROADMAP v0.0.6 翻 ✅、tag v0.0.6 打於本 commit（本地倉庫無 remote）。** 遺留（非本版缺陷）：Docker/GX10 CHECKLIST v0.0.5 0/8＋v0.0.6 0/5 待 Roy host 執行；ROADMAP「目前階段」段為 v0.0.3.x 時期舊摘要（早於本版的歷史不齊，本版按零重排紀律未動，登记待未來整併）。工作區 .superpowers/sdd-v006/ 依先例留盤不刪。
