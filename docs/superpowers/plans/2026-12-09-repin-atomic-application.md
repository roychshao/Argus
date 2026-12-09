# 2026-12-09 RE-PIN atomic-application 刀（提案刀 — plan ONLY, nothing executed）

> **NOT applied; awaiting owner approval.** 本刀為 RE-PIN 五腿逐腿審收官後之
> **atomic-application 提案**（owner 12/09：五腿 5/5 REVIEW PASSED、0/5
> applied）。本 commit＝docs-of-proposal only——**主張：零執行**——未改任何
> 主幹釘（`argus/skill_def.py:112` 仍 `False`）、無 gate-2 照亮 commit、無
> OpenAPI 套入、無 tag／版本欄。一切驗證存在於 **scratch worktree @
> 22cf642**（未 commit 之翻旗觀察，捕獲後全部還原、worktree 已移除）；
> 產物＝`docs/evidence/v011-repin/atomic/`。**本刀止於提案，等 owner 裁。**

Base：branch `v0.0.10` tip `22cf642`。程式碼面與五腿捕獲基底恆等（機械：
`git diff --name-only {61d2e80,70bdf2a,be54f0b,e35054e}..HEAD` 於 docs/ 之外
各＝**0 檔**；scratch-verification 冒頭）。五腿 digest／bytes／manifest／
red-inventory 全部承 `2026-12-09-repin-leg1..5.md` × `docs/evidence/
v011-repin/leg*/`，本刀**只套用與復驗，不重捕**。

---

## §1 CHANGE LIST（逐檔逐行）

### 1.1 帳面（ledger face）— canonical 44-腿 successor ledger（新增檔，rev2 不動）

`docs/evidence/v011-repin/golden/manifest.json`（44 列）＋
`docs/evidence/v011-repin/golden/GOLDEN.sha256`（aggregate 列）。五列變動
（old＝rev2 `leg_manifest.json` 現釘，new＝leg-5 §4 收官表＝五捕公證值）：

| leg（roster 列） | rev2 line | old（現釘） | new（提案） |
|---|---|---|---|
| `run-golden-trap` | :35 | `806559adbba6f1825f4210f916984937b5771c2918a01b76e6dd7573d5ec41ee` | `578d9d33ebbf535ead736421f26720ea1531fd5b272bee866ac19ae3bfb486fe` |
| `run-v0081-famA` | :36 | `d8e3bcf78d199939b8c1224da9d9bc349ab1bac6e30d74980443659acb4207be` | `bf163778c9cfd7d065988b416d16ddc118a6ce24cf5528c988d9433acc5550ee` |
| `run-v0081-famB` | :37 | `f52f480a6117830a7e0d825aeeef312aefdb7055e0dcce715c1d8473a87e6ead` | `84577cb0be9ccd65c324f8d901fe9ac1a9efbcdda93c8323e9bbe6a56d36f72c` |
| `run-v0081-famC` | :38 | `26bacce10c9783f6b8cdf5959ac3be91ffd4a7ec298f43dc42d210b3613a69b3` | `59bdf4f675d21144fde1878b18625bd49bd098d9d55c1df9325223e6984a8318` |
| `run-v0081-famE` | :40 | `fec887a5f492a26df172398137ebdbbc48381ae9aa5c7a1627da7b375046587d` | `701296822ec8b845f908eb9e44c07830f5feb64bb0a1f4a48706798c7d164c9c` |
| **aggregate** | `GOLDEN.sha256` | `040c9591ea148d9d01e537185b3b18ceb664c5a5613a0182fe98b81c3ea9b7df` | `dc2e08dd4b916ba9b9048fc2e8a00bd52565ee719406153e699323dd1ba7d027` |

其餘 39 列逐 byte 承 rev2（機械復核：本刀 [R0]）。新 ledger 檔 hash＝
`7a6934da0edf01fe…` ＝五捕 after-ledger 本體（byte-identical，[R0]/[R5]）。

### 1.2 旗標列（the flip）

`argus/skill_def.py:112`：`SKILL_CONTRACTS_WIRE = False` → `= True`
（單行、單檔、單常數——runtime read-path，`argus/backend/query.py:1269`
call-time 屬性讀取）。

### 1.3 flip-red inventory 25 腿全數 disposition（leg-1 表逐名）

**機械修正先行如實呈（承 §2）**：刀單分組 4+4+17 的「17 strict-openapi」
在 scratch 拆為**兩個不同清紅機制**——16 條附錄驅動＋1 條旗標預設驅動
（#21），且 #22（AT-7）實為**雙面腿**（旗標釘＋absence 面），re-key 面
共 **9 條腿**而非 8 條。nameset 25 條零增減，僅歸屬修正。

| # | leg | 處置 | 落點 |
|---|---|---|---|
| 1 | `test_backend_api.py::test_run_detail_superpowers_carries_steps` | 附錄 A（＋§2 amendment）清紅 | Blade-B |
| 2 | `test_contracts.py::test_real_wire_run_detail_validates_strict` | 同上 | Blade-B |
| 3 | `test_contracts.py::test_run_detail_rejects_undeclared_extra_key` | 同上 | Blade-B |
| 4 | `test_contracts.py::test_artifact_free_run_still_validates` | 同上 | Blade-B |
| 5 | `test_contracts.py::test_t3_step_layer_surfaces_and_legacy_shape_still_valid` | 同上 | Blade-B |
| 6 | `test_v0071_relations.py::test_links_step_lands_on_span_membership` | 同上（§2 amendment 必要——markers-only 流） | Blade-B |
| 7 | `test_v0071_verification.py::test_run_detail_verifications_superpowers_coexist_with_hints` | 同上 | Blade-B |
| 8–12 | `test_v0081_evidence.py::{test_run_detail_sdd_evidence_full_matrix, test_wire_absent_for_superpowers_run_without_carriers, test_superpowers_run_prose_claim_only_still_ships, test_wire_lines_trace_to_raw_twins, test_replay_stability}` | 附錄 A as-drafted 即清紅（[R3] 九條全綠） | Blade-B |
| 13–16 | `test_v009_k1_rework.py::{test_wire_ledger_lane_full_ladder_and_replay_idempotency, test_wire_prose_fix_round_never_counts, test_wire_phase_regression_matches_dashboard_count, test_wire_verification_lane_clean}` | 同上 | Blade-B |
| 17 | `test_v011_deviations.py::test_deviations_flag_ships_off` | **flag-pin**：:956 `is False`→`is True` | Blade-A |
| 18 | `test_v011_deviations.py::test_flag_off_wire_key_absent` | **absence re-key**（owner-ruling cite）：_mount_run 後 `monkeypatch.setattr(skill_def, "SKILL_CONTRACTS_WIRE", False)` ＝rollback 臂，nameset 名不動（Z-R stage-1 先例同款） | Blade-A |
| 19 | `test_v011_skilldef.py::test_dark_flag_ships_off` | **flag-pin**：:107 `is False`→`is True` | Blade-A |
| 20 | `test_v011_skilldef.py::test_famA_shape_run_flag_off_wire_key_absent` | **absence re-key**：簽名 +monkeypatch、in-process forced-dark（docstring 承 owner-ruling cite） | Blade-A |
| 21 | `test_v011_skilldef.py::test_flag_on_is_pure_insertion` | **re-key（非附錄！）**：dark 捕獲前 forced-False——旗標預設翻轉即紅，附錄**救不了它**（[R3] 實證：附錄入後仍紅） | Blade-A |
| 22 | `test_v011_zcar_carrier.py::test_at7_amendment_lands_while_zr_stays_dark` | **雙面 re-key**：:448 flag-pin→`is True` **且** :455 absence 面 forced-dark 臂（＋monkeypatch 簽名）——單翻 :448 該腿仍紅（[R2] 實證，如實呈） | Blade-A |
| 23 | `test_v011_zr_flip.py::test_gate1_ships_lit_single_surface_gate2_factory` | **flag-pin**：:87 `is False # stage 2`→`is True` | Blade-A |
| 24 | `test_v011_zr_flip.py::test_live_skill_run_lights_deviations_face` | **absence re-key**：stage-boundary `not in detail`→`in detail`＋非空列（lit 面＝五腿證據之純插入） | Blade-A |
| 25 | `test_v011_zr_flip.py::test_fidelity_boundary_excerpt_era_face_unchanged` | **absence re-key（era 界）**：era run 得 `skill_contracts`＝**純插入**（讀取面 era-neutral）；`deviations`/`sequences` 照舊誠實缺席（fidelity register 律**未動**——`skill_def.py:81-95` CARRIER_FIDELITY＋windows retro-eval）；byte-equal 斷言改為「扣除該鍵後逐 byte 相等」 | Blade-A |

### 1.4 附錄-application 面（Blade-B 的檔，見 §2 路徑裁決）

- `contracts/argus.openapi.yaml`：RunDetail.properties 純插入
  `skill_contracts`/`deviations` 兩鍵＋附錄 A 八字元件（EOF），＋**§2 裁決
  amendment**（`SkillContractEntry.required` 依 owner 裁）。純插入證明：
  scratch diff `+98/-0`。本 draft-text 下套用後整檔 hash＝
  `7b803544c810d446a948caf156567505b60c3582f18eda76d95c995d5c1524cf`
  （amendment 定稿後套用刀重算，如實）。
- `tests/test_storage_migration_v006.py:308`：sentinel
  `bfea40b9…`→新檔 hash（整檔 byte-hash 釘＝既有 RE-PIN 協議本身）。
- `tests/test_contracts.py`：`V011_A0_NEW_COMPONENTS` 八字元 exclusion
  roster（+definition :594 區、frozen-dict 與 sanity 兩處用法行）；
  `test_run_detail_matches_run_to_dict_shape` additive 鍵集 +2（:329-333，
  recognition→…→rework 先例链同款）。
- `tests/test_v010_m1_profiles.py:407`：`test_openapi_untouched_this_knife`
  zero-diff→**additive-only** 紀律（K1 steps.py 先例形制；:396 pure-additive
  守門腿不動、天然綠）。
- 此四檔 edits 在 flip 未入時自足綠（[R6] 實證：Blade-B 單獨落地＝
  1556+3+1 全綠、golden 逐 byte 等於 pinned）。

## §2 CRITICAL ASSUMPTION CHECK（先行機械裁決——本刀第一件事）

**問題**：owner 將 OpenAPI 附錄 A 排除於本刀之外——「翻旗＋五釘＋re-keys
而無附錄」可否全綠？

**答案＝(b) 不可。HARD DEPENDENCY，且比刀單更深一層**（全部 scratch 實跑，
scratch-verification [R2][R3][R4]）：

1. **無附錄**（flip+flag-pins+8 re-keys）：board **18F**——十六條 strict-
   schema 腿紅於 RunDetail `additionalProperties:false` × 未宣告鍵
   `skill_contracts`（另有 #21 #22，見上）。附錄排除與 board 全綠**不能
   兩立**。
2. **附錄原樣套用**（as-drafted）：仍 **7F**——附錄 A 之
   `SkillContractEntry.required:[skill_id,…]` 與**已出貨**讀取律正面衝突：
   `_skill_id_from_args`「無法塑形→None，never fabricated—iron law 2」
   （`argus/skill_def.py:123-143`）× `_load_row` 条件入鍵（:221-224）。
   觸發語料現成：markers-only／name-less-args skill_view 流
   （`tests/test_v0071_relations.py:117-121`、`test_backend_api.py:1254/
   :1461`、`test_contracts.py:966`）。逐字錯誤與實跑＝
   `skillid-required-asdrafted-failure.txt`。**兩條路都繞不過此文字缺陷；
   它需要一項 owner 裁決（附錄 A required 清單之 amendment），且因
   no-suppression/no-exemption 律，選項只有：改契約文字 或 改讀取律——
   後者違反 never-fabricate 釘，故唯一干淨形＝required 清單 amendment**
   （scratch 以 `required:[declared_via, detected_via]` 驗證：全綠）。
3. **無任何 workaround 入提案**：跳過、豁免、`additionalProperties:true`
   化、或測試端抑制——皆違既有釘（F-A1-R1/iron law 2/sentinel 協議），
   本刀零提議。

**兩條干淨路徑（owner 裁）：**

- **(i) 附錄入 atomic 單刀**：一 commit ＝ schema 節（含 §2 amendment）＋
  五 ledger 列＋aggregate＋翻旗＋9 re-keys＋[§1.4 全部]。機械可證（[R4]
  之組合態即此）。缺點：owner 一裁同時批「契約文字 amendment」與
  「照亮」兩件事；rollback 也一次全退。
- **(ii) 附錄自成一刀、排在翻旗刀之前**：Blade-B＝openapi＋sentinel 重釘
  ＋§2 required amendment（自帶 owner-ruling cite）＋§1.4 兩腿 re-key ＋
  exclusion roster——其整檔-hash sentinel 釘＝**該刀自己的 RE-PIN 審查**
  （既有協議，`test_storage_migration_v006.py:307-308`），落地後 board
  全綠、golden 零動（[R6] 實證）。Blade-A（flip 刀）＝§1.1＋§1.2＋§1.3
  之 Blade-A 行，單 commit，翻完全綠（[R4]）。
- **推薦＝(ii)**：保留 owner 逐步審查之精神——契約面（schema 文字＋
  hash 重釘＋amendment）一次裁，illumination 面（旗標＋帳面＋9 re-keys）
  一次裁；每刀 rollback＝單 commit revert（[R6] 雙向實證）；且與既有
  standing rule（「openapi 套用＝獨立刀」，schema-spec §8「套用暫緩」行、
  leg-5 §3）零衝突——(i) 反而要為例外重寫那行律。(ii) 下本刀之「附錄
  排除」裁決被**完整尊重**：排除的是本刀，不是遺留紅腿。

## §3 EXPECTED DIFF（真實行，出自 scratch 已驗態）

逐字 diff 已入帳：`diff-flip-blade.txt`（Blade-A：5 檔 +30/-14 級）＋
`diff-appendix-application-blade.txt`（Blade-B：4 檔）。Blade-A 語義核心：
`skill_def.py:112` 一行＋四 assert 極性＋五腿 re-key（#21 加 dark 臂、
#22 加 monkeypatch+dark 臂、#25 改純插入形）＋帳面新增檔。Blade-B 核心：
openapi `+98/-0` 純插入（含 required amendment 行）、sentinel hash 行、
roster +3 用法行、to_dict 鍵集 +2、knife-sentinel additive-only 形制。
（無 migration、無 DDL、無 web/、無 collector/、無 events.py——
`git diff --name-only` 9 檔清單為憑。）

## §4 TEST MATRIX（post-application；皆為本刀 scratch 實跑值）

| 項 | 期待 | scratch 實證 |
|---|---|---|
| board @ 兩刀全入（路徑 ii 後） | 全綠 nameset 1560 | **1556P+3S+1X**（[R4]，0F） |
| board @ Blade-B 先行（flip 未入） | 全綠（dark face） | **1556P+3S+1X**（[R6] rollback 態） |
| golden harness | 44/44 == 新帳面、aggregate `dc2e08dd…` | **命中**，fresh×2 逐 byte 相同（[R5]）；ledger 檔 sha256 == 五捕公證 `7a6934da…` |
| 其餘 39 腿 | 逐 byte 不動 | diff -rq == 恰 7 檔異（5 body+manifest+GOLDEN）（[R5]） |
| famD | 零載體鍵不出現 | 承 rev2 值 byte-equal（886→886，leg-5 §3） |
| trio（e2e） | N/A | web/ 零 diff → 既有 gate 律免跑（[R7]，如實不謊報執行） |
| sym | 14 original | **14 passed**（`test_extensibility_fake_{methodology,runtime}.py`，[R4]） |
| replay×3 | 逐 byte | harness after×2 相同＋before 態復跑（[R1][R5][R6]） |
| xfail | 恰 1、strict、偵測器活 | `test_tc14b` XFAIL 不動；`--runxfail`→FAIL（[R4]） |
| era-boundary | pre-B1 runs face 不獲 contract-grade 判定 | #25 re-key：`deviations`/`sequences` 誠實缺席如舊（fidelity register 律**未改一字**）；`skill_contracts` 純插入、扣鍵後逐 byte == forced-dark wire（[R2]→[R4] 綠） |
| rollback | 單 revert→舊釘全綠 | **已實跑**（[R6]）：翻 Blade-A 檔回 False→board 1556+3+1 綠、harness `040c9591…`、diff -rq vs before＝空 |
| 17「strict」假設 | （b）hard dependency | 見 §2——本表即其後果 |

## §5 ATOMICITY PROOF

- 每刀＝**單一 commit**＝git 原子性（all-or-nothing，無中間 observable
  state）。
- **無 migration**：9 檔皆 source/tests/evidence，零 DDL、零 storage.py、
  零 events.py（closed field set 凍結律）。
- **load-order 敏感＝零**：product code 對帳面零讀取（grep
  `GOLDEN|leg_manifest` 於 `argus/` 非註解＝**0 hits**，`web/` 0——帳面
  純 evidence）；旗標＝call-time 屬性讀取（`query.py:1269`），非 import-
  time 捕獲——這正是 in-process monkeypatch 合法、單行 revert 即完整
  runtime 回滾的機械根據。
- 部分狀態不可觀測：dark 態（Blade-B 已入、flip 未入）＝今日 wire＋可
  選 schema 節，全綠有證（[R6]）；lit 態（Blade-A 入）＝純插入 face，
  全綠有證（[R4]）。路徑 (ii) 的任何停頓點都是綠 board。

## §6 RISK REGISTER

| 風險 | 評估 | 證據 |
|---|---|---|
| 執行基底漂移 | 無期待：本刀基底 22cf642 與五腿基底程式碼面恆等（0 files outside docs/ ×4）；若套用日前進 tip，套用刀須重跑本矩陣（harness×2+board 一次即可復驗） | [冒頭]、[R1] |
| digest 漂移 | 零期待：五捕×4 檔 byte-identical＋本刀 fresh harness 再命中（第六次獨立復現）；aggregate `dc2e08dd…` 三度命中 preview | [R0][R5] |
| §2 amendment 定稿與 scratch 文字不一 | 高注記：整檔 hash（sentinel 行）隨最終文字**重算**——提案中 hash 僅為本 draft-text 之 exemplar，非第二真相源 | §1.4 |
| #22/#21 歸屬誤導（刀單 4+4+17） | 已如實呈（§1.3 冒頭）；nameset 25 條零增減，僅清紅機制修正——非新紅、非漏紅 | [R2][R3] |
| 附錄紅腿在兩刀之間「暫時不可見」 | 非風險：dark 態鍵不出現（presence 律），schema 節先入對 wire 零效應——[R6] 全綠實證 | [R6] |
| X7-A 面 | 零觸碰（sequences/grammar-data/openapi-b_scope 九檔名冊外；A4f 釘不動） | 名冊 |
| opencc | 本刀新增中文內容為提案本文＋本證據檔；引用_owner 裁定_用詞承五腿先例 | 手動走查 |

## §7 提請 owner 裁之三案（一併）

1. **路徑 (ii)**（附錄自成一刀、先於翻旗刀；推薦）vs (i)（單 mega-blade）。
2. **§2 required-list amendment**：`SkillContractEntry.required` 去
   `skill_id`（形＝`[declared_via, detected_via]`，scratch 已驗全綠）——
   附錄 A 為 A0 草稿，此為草稿與已出貨讀取律之首碰，屬契約文字更正、
   非語意擴張（§1 欄形表 `skill_id` 行語意「無法塑形→欄缺席」由
   never-fabricate 律承擔）。
3. 五腿 digest 釘＋`dc2e08dd…` aggregate＋翻旗行＝**批准入帳**（once 1+2
   定案，Blade-A 依 §1.1-1.3 單 commit 落地）。

— 刀身索引：`docs/evidence/v011-repin/atomic/`（README 表＋
`scratch-verification.txt` R0-R8、兩刀 expected-diff、新帳面兩檔、
as-drafted 失敗逐字）。五腿正身＝`2026-12-09-repin-leg1..5.md` ×
`docs/evidence/v011-repin/leg1..5/`；golden harness＝
`docs/evidence/v010-m2/golden_wire.py`；翻旗協議先例＝
`docs/evidence/v011-zr/stage1/flip_protocol_conformance.md` ×
`.superpowers/sdd-v011/a3-report.md`（two-gate dark law 節）。
