# v0104-profilespec design knife — gate log (2026-12-11)

- baseline tip `eaca53a`: golden_wire `ok: 44 responses`,
  GOLDEN-SHA256 `1f41b393728fe6c62f36d51d550623fb178e0e67df495fc1ac67124593e48e60`
  (current-state; supersedes skill-note 040c9591… which predates v0.0.10.2/3
  wire faces — drift recorded honestly, this knife changed nothing).
  raw outputs = ./golden-run/
- symmetry: 14 passed. full board: 1257 passed, 1 skipped (nameset 1258 tip).
- opencc-zero-simplified scan over ADDED content: 0 (群/准 class variant
  noise resolved by wording; 字面群→字面組 etc. — whole-file scan, new files).
- audits grounding the doc: two read-only subagent sweeps (contracts §1-§22
  + blocker register; frontend hardcoding inventory 11 sites + wire types),
  file:line cites carried into §6-§8 verbatim.
- code diff: NONE (docs/ only; see GATE-DIFF assertion in commit flow).

## REV1 (owner brief 12/11 REV1, design-only)
- baseline unchanged tip `02bdc47`+docs（REV1 純 docs，基線引用同 v0：
  golden 44 legs 1f41b393…、sym 14、full 1257+1S——REV1 刀未動碼，複用同盤）。
- opencc scan over REV1-added/edited content: 0（含 视图/可达/批准/干預/字節
  族修正；群/干 variant-noise 以改寫消解）。
- revision registry = design doc §12（5 項 verdicts：REFRAMED / TIGHTENED×3 /
  CONFIRMED+EXTERNALIZED）；擴充計數 4→4（無新增）；代碼 diff＝0。

## REV2 (owner brief 12/11 REV2, design-only)
- code probes this knife (read-only): profiles/__init__.py:85-114 (_ROW_SLOTS
  covers 3 blocks' row slots; enums ~:74-80; regex table separate) ·
  steps.py:1465-1471 (_evidence_view closed plane = grammar rows, never
  fingerprints) · test_extensibility_fake_runtime.py:178-181 (FINGERPRINTS
  roster; §21.3 bridge unwired) · events.py:44 · superpowers.py:88-109.
- boards reused from tip baseline (docs-only, zero code diff): golden 44 legs
  1f41b393…, sym 14, full 1257+1S.
- opencc zero-simplified scan on REV2 content: 0. Self-review caught and
  fixed: §3 edge example contradicted REV2-L4 (retry source not a gate) ->
  gate-anchored; ghost cite §7-A5 -> A4; 单调/来/经/准 family wording.
- extensions 4 -> 4. No code, no RE-PIN, K0 not entered. Awaiting owner.

## REV2.1 閘（12/11 最終輪，docs-only）
- 代碼 diff：**0**（git status 僅 docs/evidence 八檔；無 RE-PIN，sha 未動）
- 全量 pytest（pre-commit tree==本 commit tree）：**1257 passed, 1 skipped** (54.7s)
- golden/contract pin legs：20 passed
- `gen_example.py` → `tomllib` 解析 **OK**；`validate_example.py`：**PASS 134 checks**（roster+L1–L9+L7'+T1–T3+V 層）
- opencc 繁檢：残余仅「准」字（正体法律用法）；beta 誤記已全文更正/登記（§5.5、§15-M1）
- 實跑抓到的真錯（證明機器驗證非形式）：(1) 標頭同行內聯鍵=非法 TOML；(2) setup optional 的 requirements 槽雙源 → L7' 收斂

## REV2.2 閘（12/11，design-only）
- 代碼 diff：**0**（僅 docs/evidence；無 RE-PIN）
- 規則覆蓋儀 `validate_example.py`：**正例 0 違規＋負例 21/21 caught**（SPEC-CONSISTENCY PASS；每條 V/L/S 規則一 must-fail 變體，取代 REV2.1「134 checks」範例自查）
- tomllib：PASS（gen_example.py 再生成，§8 嵌入檔逐字同構）
- 實跑抓到的設計錯（證明負例儀非形式）：carries 點號形變體曾被 REV2.1 儀放過（rule id 混判）→ 本刀修正；artifact.node 裸名 vs kind:id 不一致→統一跨塊引用必帶 kind:
- opencc 繁檢：残余仅法律用法「准」與「下游」之游（正體）
- 全量 pytest：本 tree 無代碼改動，沿 used tip 1257P+1S（下腿於 commit 後復跑）
- committed-state 復跑：首跑 3F+27E 系 /tmp 剛被 chromium 繪圖填滿之抖動；**復跑 1258 passed（全綠）**，nameset 與基線相同

## REV2.2.1 閘（12/11，一致性收口）
- 代碼 diff：0（docs/evidence only；無 RE-PIN）
- 覆蓋儀重寫：規則 id 全表化 **26 條**×（正例構造＋must-fail 變體）＝
  **46 負例全抓＋正例 0 違規**（coverage-matrix.txt＝儀原始輸出）
- 儀自身缺陷被抓並修復（誠實登記）：RC2「gate 出邊缺 on=」死條件（負例
  曾由 L6.out 頂數＝假覆蓋）、allidx kind/slot 鍵倒置
- tomllib：PASS；§8/§13.4/roster 三處同體（指針裸名/引用 kind:id）
- opencc：残「准」（法律用法）「下游」之游（正體），他處零簡
- §1–§16 全文一致性復核：混寫 9 處定形、presence 跨 row 宣稱 3 處收編 RC、
  影子面/beta/requirements 再掃零殘留

## REV2.2.2 閘（12/11）
- 代碼 diff：0；無 RE-PIN
- 四層驗證全綠：tomllib｜**jsonschema 實庫 self-test PASS**（生成
  preview 對範例；當場抓到 workflow.version/grammar.version 兩處 presence
  漂移——roster 宣稱 required、範例與儀都漏；已補，儀加四塊 version 檢查）｜
  語義儀 POS 0 違規｜覆蓋矩陣 29 規則 × 56 負例，**每規則 target-only 負例
  在場**（揪出 REV2.2.1 四個假陽性負例並改造）
- §2 空清單律與範例 pins=[] 的自相矛盾：EMPTY-OK 表收口
- opencc：零簡殘留（准/游為正體合法用法）

## REV2.2.3 閘（12/11）
- 代碼 diff：0；無 RE-PIN
- 四層：tomllib｜jsonschema 正例 PASS＋**must-reject 三探針全 REJECTED**
  （修前 NOT CAUGHT 記錄在案——REV2.2.2 形層防堵原為虛工：雙重巢狀 bug＋
  if 空洞為真，兩者皆修）｜語義儀 POS 0｜28 規則×57 負例 target-only 全抓
- RC2.fail 過律自我撤回（L6 明文 fail 集≥0）；event: 出引用空間；
  (from,on) 唯一性錯誤主張撤回；stated= 口頭法刪除
- 三處 cross-check 掃零：event:/stated/裸正則 in roster

## REV2.2.4 閘（12/11，三點定點）
- 代碼 diff：0；無 RE-PIN
- Schema 層：正例 PASS＋must-reject 三探針全 REJECTED（實檔跑）；
  §13.4 正文節選自修正後 preview 重抽（破版滯留清除，檔文一致複驗：
  properties.properties 殘留 0、if+required 三處在場）
- 語義儀 28 規則×57 負例維持全抓；opencc 零簡殘留
