# 2026-12-09 Blade-B formal execution package — OpenAPI 附錄 A 套用刀（PREPARED ONLY，零套用）

> **REV2（本 commit）**：rev1 依批准執行（e407745）後 post-commit 復跑 1 RED
> （R6 span 審計之 committed-state 盲點），經 owner 裁定已 revert（0e2d825）。
> **§4a 為批准正身**：5 檔 +133/−7（R6 增先例形 DECLARED AMENDMENT 臂），
> 驗證協議新增 COMMITTED 態全板復跑——兩態＋rollback 皆已 scratch 實跑
> （`docs/evidence/v011-bladeB/execution-rev2-verification.txt`）。零套用主張不變。

> **本 commit ＝ docs-of-package only，主張零執行**：主幹
> `contracts/argus.openapi.yaml` 與 tip 1d059b2 **逐 byte 恆等**（sha `bfea40b9…`
> ==釘值復核）；`argus/skill_def.py:112` 仍 `False`（gate-2 dark，三點 grep 見
> `docs/evidence/v011-bladeB/gate2-confirm.txt`）；sentinel 釘零動、無 tag、無
> 版本欄。一切驗證於 **scratch worktree @ 1d059b2**（未 commit，捕获後還原、
> 移除）完成——**scratch ≠ execution authorization**。
>
> 授權背景（owner 12/09 兩裁，皆如實標注狀態）：
> ① **路徑 (ii) 採納**——附錄 A 自成一刀（Blade-B），**排在翻旗刀（Blade-A）
>    之前**；其整檔-hash sentinel 重釘＝該刀自己的 RE-PIN 審查（既有協議，
>    `test_storage_migration_v006.py:307-308`）。
> ② **required-list amendment 批准-in-principle**——
>    `SkillContractEntry.required := [declared_via, detected_via]`，`skill_id`
>    降為可缺席欄（與 contract_sha256/declared_steps/candidates 同列），
>    never-fabricate 讀取律**維持不動**（改契約文字、不改讀取律）。
>    **尚未套用**——本包即為批准後一筆套用的正身。

Base：branch `v0.0.10` tip `1d059b2`（＝提案基底 `22cf642` 之 docs-only descendant，
`git diff --name-only 22cf642..HEAD` 於 docs/ 之外 **0 檔**，機械核）。openapi
pre-image blob `4907be3…` 與提案 diff 之 index line 相符。

---

## §1 FINAL DIFF（完整渲染——要套的就是 `docs/evidence/v011-bladeB/final-diff.txt`，**rev2＝5 檔 +133/−7**）

> 【一致性修訂注記】本表第 5 列為 rev2 新增（R6 臂）；REV1 渲染為 4 檔
> +122/−6（該 diff 已執行→已被 0e2d825 revert，屬歷史帳）。numstat 正身
> ＝rev2：openapi 純附加 +98/−0 不變，'-' content lines == 0 之純附加律照hold。

| 檔 | 落點（逐處） |
|---|---|
| `contracts/argus.openapi.yaml` | RunDetail.properties 插入 `skill_contracts`/`deviations` 兩 optional 讀取鍵（required 清單不動，R7）；EOF 八字元件（附錄 A），**amendment 烤入**：`SkillContractEntry: required: [declared_via, detected_via]`（:2979 新檔行）。其餘 7 元件 required/欄形與 staged draft 一字不動 |
| `tests/test_storage_migration_v006.py` | :308 sentinel `bfea40b9…`→`bafec6703daec69b27d3eb1c0494a04c09d4857d99463d92d2f933e7f2c2447a`（**實際重算值**；該 hash 亦在 parametrize ID→nameset 恰 1 行改名，§3） |
| `tests/test_contracts.py` | `V011_A0_NEW_COMPONENTS` 八字元 exclusion roster（+定義＋兩處用法行）；`test_run_detail_matches_run_to_dict_shape` additive 鍵集 +2（`skill_contracts`,`deviations`） |
| `tests/test_v010_m1_profiles.py` | `test_openapi_untouched_this_knife` zero-diff→**additive-only** 紀律 re-key（K1 steps.py 先例形制；pure-additive 守門腿不動天然綠） |
| `tests/test_v011_zcar_carrier.py` | **rev2 新增**：R6 紅線 span 審計補 `:(exclude)contracts/argus.openapi.yaml` DECLARED AMENDMENT 臂（+11/−1，先例 80d3eb6 形制；keeper＝v006:308 hash 釘；詳 §4a） |

### 與提案 diff（`v011-repin/atomic/diff-appendix-application-blade.txt`）之 delta —— 恰兩處，如實呈
1. **sentinel 值**：exemplar `7b803544…` → 重算真值 `bafec670…`（下 delta-2 之結果）。
   提案風險帳「sentinel 行是 exemplar 非真相，套用刀重算」——**兌現**。
2. **渲染更正一格空格**（staged draft 逐字搬入的 column-align 缺陷）：
   `not_observed_context:{ type: string }` → `not_observed_context: { type: string }`。
   無空格形為**非法 YAML 鍵**——幽靈屬性 `'not_observed_context:{ type'`，
   check_schema 直接拒（Draft2020-12 meta-schema），且 additionalProperties:false
   會反判未來合法列。提案 scratch 未察覺＝零列帶該鍵（盤面無感）。位元組級
   更正、零語意變動、不觸任何 required 清單。
除這兩處外，final-diff 與提案 diff **逐字相同**（amendment 行提案 diff 本已帶）。

## §2 SENTINEL RE-PIN（全釘點，一格不漏）
詳 `sentinel-repin.txt`。摘要：**機能釘 1 處**＝
`tests/test_storage_migration_v006.py:308`（`bfea40b9…`→`bafec670…`，含 param-ID
改名效應）；`query.py:131` 註解鏈、CHECKLIST/CHANGELOG/ROADMAP/舊批准包腳本、
歷史 names_*.txt 皆資訊性零觸碰；`grep 7b803544|f59fa918` 於盤上代碼 0 命中。

## §3 NEVER-FABRICATE 掃描（7 紅＋全元件）
詳 `hazard-sweep.md`。摘要：atomic 提案 7 紅同一 root cause（as-drafted
`skill_id` 必填 × `_load_row` 条件入鍵律），**amendment 一藥清七**（#1 markers-only
rail、#2–#5 t3_wire、#6/#7 v0071 雙腿——逐條見表）。全 8 元件+2 RunDetail 鍵逐一
對照出貨塑形：**final schema 全清**於盤面可達語料（兩態 board 皆綠實證）。
**L2 latent 移交項**（不修、不藏）：`DeviationSource.contract_sha` 之 null 通道
（Unverified 列取 run 尾窗，尾窗 result 未落地→`contract_sha: null`）現存語料
**不可觸發**（五腿 zero-sha 律），但屬同類 hazard——**Blade-A 照亮 deviations face
之前提請 owner 過目**；擴大 amendment 至該欄需另案裁決。

## §4 執行指示單【REV1・歷史——已被 §4a 取代，勿據此執行】
> （下含 REV1 舊單原文全保留：其 4 檔 +122/−6 與 [B*] 引用皆屬歷史帳）
前置：確認 tip 未漂移 `git rev-parse HEAD` == 1d059b2；若已漂移，須以
`git apply --check final-diff.txt` 之成敗為準，且套用前重跑 §5 矩陣（板一次＋
harness×2）。
```
cd /workspace/artifacts/argus
git apply docs/evidence/v011-bladeB/final-diff.txt
sha256sum contracts/argus.openapi.yaml
#   必須 == bafec6703daec69b27d3eb1c0494a04c09d4857d99463d92d2f933e7f2c2447a
SQLITE_TMPDIR=<ws-tmp> TMPDIR=<ws-tmp> python3 -m pytest tests/ -q        # 勿用 --basetemp
#   必須 == 1556 passed, 3 skipped, 1 xfailed（nameset 1560）
python3 docs/evidence/v010-m2/golden_wire.py --root . --out <harn>
#   必須 == 44 responses ＋ GOLDEN-SHA256 040c9591ea148d9d01e537185b3b18ceb664c5a5613a0182fe98b81c3ea9b7df
#   （旗標未動＝帳面零觸碰＝golden 零漂移，與本包 [B6] 同值）
git add contracts/argus.openapi.yaml tests/test_storage_migration_v006.py tests/test_contracts.py tests/test_v010_m1_profiles.py
git -c user.name="Roy" -c user.email="roych.shao@gmail.com" commit \
  --author="Roy <roych.shao@gmail.com>" \
  -m "feat(v011-BLADE-B): 附錄 A 套用（openapi 純附加 +98/−0）＋ sentinel 重釘 bfea40b9→bafec670 ＋ required amendment（owner 12/09 兩裁：路徑 (ii) 先於翻旗刀；SkillContractEntry.required＝[declared_via,detected_via]，skill_id 非必填、never-fabricate 律維持）＋ exclusion roster/鍵集/additive-only 紀律 4 檔 +122/−6；渲染更正一格空格如實呈；盤 1556+3+1 綠、golden 44/44 @040c9591 零漂移、nameset 恰 1 行（sentinel param）；旗標 :112 未觸=False；rollback＝單 commit revert（scratch 已實跑）" \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```
Post-exec 復驗（commit 後）：`git show --stat HEAD`（恰 4 檔）；
`git log -1 --format='%an %ae %B'`（Roy + trailer 小寫 `Co-authored-by:` 精確鍵）；
`sha256sum contracts/argus.openapi.yaml`（==新釘）；
`python3 -m pytest tests/test_storage_migration_v006.py -k redline_sentinels -q`
（綠，新 param 名）；`grep -n "SKILL_CONTRACTS_WIRE = " argus/skill_def.py`（False）；
`git diff HEAD --stat -- web/`（空）。**無 tag、無 ROADMAP ✅**（批准閘歸 owner）。
Rollback＝`git revert HEAD`（單一 commit 原子；[B8] 已真跑：板綠＋golden 逐 byte）。
**本 §4 單已為 REV1，被 §4a 取代（其 4 檔 diff 已執行→被 revert）；以 §4a 為批准正身。**

## §4a REV2 — post-mortem ＋ 修訂執行單（本節優於 §1 歷史渲染與 §4 REV1 舊單）

### 發生了什麼（e407745 → 0e2d825，全實帳）
owner 批准後依 §4 執行：單 commit e407745（4 檔 +122/−6，sentinel 重釘命中
`bafec670`，**pre-commit** 板 1556+3+1 綠、golden 44/44 @CURRENT digests）——
隨後 **post-commit** 復跑出現 1 RED：`tests/test_v011_zcar_carrier.py::test_r6`
（:503-519）。R6 是 span 審計（`git diff --name-only 32e8973...HEAD` 對
RED_LINE_PATHS＝`argus/events.py`、`contracts/`、`argus/backend/storage.py`），
Blade-B **經授權**的 `contracts/argus.openapi.yaml` 變動一落地就坐進 forever-
span → 該腿自 appendices 提交的瞬間起必紅。

### 盲點（class，非個案）
本包一切驗證在 **uncommitted scratch** 進行；span 型審計只讀 committed 狀態，
對未提交改動天生盲——scratch 全綠 ≠ 提交後全綠（owner 早語：「scratch ≠
authorization」）。修復＝協議升級：**驗證必含 scratch 內 COMMIT → 全板復跑**。

### 修復形制（先例 80d3eb6，非消音）
同形 `:(exclude)` DECLARED AMENDMENT 臂：R6 命令補 `--` pathspec ＋
`:(exclude)contracts/argus.openapi.yaml`＋註記，援引 owner 12/09 兩裁（路徑
(ii)＋Blade-B 執行批准）與 behaviour-grade keeper＝whole-file-hash 等值釘
`test_storage_migration_v006.py:308`（@`bafec670…`）——defense-in-depth 如實
呈：未來 unauthorized openapi 改動仍由 hash 釘紅臉攔截；臂只豁免這**一檔**，
紅線其餘路徑與 contracts/ 其他檔案律如故（v0081:915 / h1 / k1 兩條 sibling
臂之先例形逐點對標；80d3eb6 紀律之 differential（去臂必紅）＋liveness（trivial
touch `argus/events.py` 必紅）雙證已於 scratch 提交態親跑，見
`docs/evidence/v011-bladeB/execution-rev2-verification.txt` [V5]）。

### REVISED 變更清單（5 檔，+133/−7）
`contracts/argus.openapi.yaml`（+98/−0，§1 表列不變）；
`tests/test_storage_migration_v006.py`（:308 重釘）；`tests/test_contracts.py`
（roster/鍵集）；`tests/test_v010_m1_profiles.py`（additive-only re-key）；
**新增** `tests/test_v011_zcar_carrier.py`（R6 臂，+11/−1）。
正身＝已更新之 `final-diff.txt`（rev2）。nameset 效應**仍恰 1 行**（sentinel
param；R6 臂零名冊貢獻，[V2] 實核：rev2 after-nameset 與 rev1
`names-after.txt` 逐 byte 恆等，`nameset-diff.txt` 免改仍精確）。

### REVISED 驗證矩陣（兩態皆實跑 @ 0e2d825，[V0]–[V8]）
| 態 | 板 | golden | 四 sentinel 腿（v0081+h1+k1+R6） |
|---|---|---|---|
| PRE-COMMIT（未提交 scratch） | 1556+3+1 綠 0F | 44/44 @040c9591，diff -rq EMPTY | 4 綠（＋gate-diff×2、hash-param、v008_usage×2 皆綠） |
| POST-COMMIT（scratch 提交 529ba98） | **1556+3+1 綠 0F（同值）** | 提交態樹 bytes 相同（wire 面 [V3] 已捕） | **4 綠 — R6 靠臂綠（無臂必紅＝landmine 復現實捕）** |
| ROLLBACK（revert 提交） | 1556+3+1 綠 | byte-equal（diff -rq EMPTY） | 4 綠（bare span，contracts/ 命中 0） |

class sweep（[V8]）：全 repo `...HEAD`/rev-list 型審計恰 3 站——R6（已結清）
＋ q_p6 gate-diff ×2（只過濾 profiles/adapters，結構上不可咬，兩態實綠）。
其餘紅線 sentinel 皆 two-dot 且清單不含 contracts/。**CLASS CLOSED＝無第二地雷。**

### 修訂執行單（批准後那一筆 run；取代 §4 指令）
```
cd /workspace/artifacts/argus
git apply docs/evidence/v011-bladeB/final-diff.txt        # rev2，5 檔
sha256sum contracts/argus.openapi.yaml
#   == bafec6703daec69b27d3eb1c0494a04c09d4857d99463d92d2f933e7f2c2447a
SQLITE_TMPDIR=<ws-tmp> TMPDIR=<ws-tmp> python3 -m pytest tests/ -q
#   == 1556 passed, 3 skipped, 1 xfailed（nameset 1560）
#   【新增必經步驟】提交後必須復跑全板（[V4] 已證兩態同值＝本 rev 之協議修復）
git add contracts/argus.openapi.yaml tests/test_storage_migration_v006.py tests/test_contracts.py tests/test_v010_m1_profiles.py tests/test_v011_zcar_carrier.py
git -c user.name="Roy" -c user.email="roych.shao@gmail.com" commit \
  --author="Roy <roych.shao@gmail.com>" \
  -m "feat(v011-BLADE-B): 附錄 A 套用（openapi 純附加 +98/−0）＋ sentinel 重釘 bfea40b9→bafec670 ＋ required amendment（owner 12/09 兩裁：路徑 (ii) 先於翻旗刀；SkillContractEntry.required＝[declared_via,detected_via]，skill_id 非必填、never-fabricate 律維持）＋ R6 red-line sentinel DECLARED AMENDMENT 臂（先例 80d3eb6 形制；keeper＝hash 釘 :308；e407745→0e2d825 post-mortem 之 committed-state 修復）＋ exclusion roster/鍵集/additive-only 紀律 5 檔 +133/−7；pre/post-commit 兩態板 1556+3+1 綠、golden 零漂移、nameset 恰 1 行；旗標 :112 未觸=False；rollback＝單 commit revert（scratch 兩態已實跑）" \
  -m "Co-authored-by: Hermes Agent <noreply@nousresearch.com>"
```
Post-exec 復驗（commit 後）：`git show --stat HEAD`（恰 5 檔）；
`git log -1 --format='%an %ae %B'`（Roy＋小寫 `Co-authored-by:` 精確鍵）；
`sha256sum contracts/argus.openapi.yaml`（==新釘）；
**`python3 -m pytest tests/ -q` 全板 post-commit 復跑必須綠（[V4] 已證＝
本 rev 之協議修復；勿再以 pre-commit-only 驗證收官）**；sentinel family
`-k "redline or r6_"` 綠；`grep -n "SKILL_CONTRACTS_WIRE = " argus/skill_def.py`
（False）；`git diff HEAD --stat -- web/`（空）。無 tag、無 ROADMAP ✅。
Rollback＝`git revert HEAD`（[V6] 已真跑：openapi→bfea40b9、R6→bare span、板綠、golden byte-equal）。

## §5 測試矩陣（**rev2 正身＝[V0]–[V8] 三態實跑** @ 0e2d825；REV1 之 [B*] 單態
> 证据保留於 `scratch-verification.txt` 作歷史帳，**本表為批准依據**）

| 態 | 板 | golden | 紅線 sentinel family（v0081+h1+k1+R6） | 其他 |
|---|---|---|---|---|
| PRE-COMMIT（scratch 套用未提交） | 1556P+3S+1X **0F** [V1] | 44/44 @040c9591，diff -rq EMPTY [V3] | 4 綠（＋gate-diff×2、hash-param、v008_usage×2） | xfail strict 活；sym 14 含於板 |
| POST-COMMIT（scratch 提交 529ba98 復跑） | **1556P+3S+1X 0F（兩態同值＝盲區修復主證）** [V4] | 提交態樹 bytes 相同 [V3/V4] | **4 綠——R6 靠臂綠；拔臂探針復現 e407745 之紅；events.py touch 探針證哨兵仍活** [V5] | nameset 1560 恰 1 行異（param；臂零貢獻）[V2] |
| ROLLBACK（revert 後復跑） | 1556+3+1 綠 [V6] | byte-equal（diff -rq EMPTY） | 4 綠（bare span，contracts/ 命中 0） | 確定性：final-diff 重套 `bafec670` 兩度相符 [V7] |

class sweep [V8]：全 repo span 型審計 3 站，唯 R6 罩 contracts/（已結清），
q_p6 gate-diff×2 結構不可咬（兩態實綠），其餘 two-dot 不含 contracts/。
**CLASS CLOSED＝無第二地雷。** trio：web/ 零 diff → 免跑（standing gate law）。

Blade-A＝flip（`skill_def.py:112`）＋5 ledger digest 列＋9 re-keys＋4 flag-pin
asserts。本刀後 nameset 與 tip **恰差 sentinel param 一行**（[V2] 實捕
`nameset-diff.txt`）——Blade-A 的 9 腿 re-key 形制名稱皆不動、ledger 列屬
evidence-only（產品碼零讀取，grep 0 refs）、flag 列為 call-time 屬性：三者
與本刀 diff **零重疊**（本刀 5 檔＝contracts/×1＋tests/×4，無 argus/）。兩刀順序
(ii) 下任何停頓點（tip→Blade-B→Blade-A）皆為綠板——Blade-B-only 態即本包 [V1]/[V4]
兩態同值之證。

## §7 風險與止點
- 基底漂移：套用日 tip 若已進，套用刀以 `git apply --check`＋§5 板/harness
  重跑為準；hash 值 `bafec670` 與 tip 無關（只與 openapi **該檔**最終 bytes 有關）。
- L2（DeviationSource.contract_sha latent）：現盤不可觸發；**列入 Blade-A 前
  owner 備註**，非本刀修正範圍。
- golden 帳面（040c9591/dc2e08dd）本刀零觸碰——那是 Blade-A 的 §1.1。
- 本刀止於 package；**等 owner 批准 §4a（REV2）之執行**。
- 一致性修訂本（REV3 文件層，owner 12/09 末批）＝**未提交之工作樹改動**；批准執行時
  先以 docs-only commit 落地本檔＋evidence README 表列，再依 §4a 執行刀落地（兩筆
  commit 各自原子，順序固定）。

— 刀身索引：`docs/evidence/v011-bladeB/`（README＋final-diff＋sentinel-repin＋
hazard-sweep＋**execution-rev2-verification.txt [V0]–[V8]（正身）**＋
scratch-verification.txt [B0]–[B10]（REV1 歷史帳）＋nameset 三檔＋gate2-confirm；
final-diff.txt 現檔==rev2（5 檔 +133/−7）；REV1 四檔 diff 見 git 歷史 f219d63 blob）；
上游＝`2026-12-09-repin-atomic-application.md` §2 路徑 (ii) 與 §7 案 1/案 2；
五腿正身＝`2026-12-09-repin-leg1..5.md`；翻旗刀（Blade-A）依其 own package 另裁。
