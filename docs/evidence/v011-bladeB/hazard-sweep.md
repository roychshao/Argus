# Blade-B never-fabricate 危害掃描 — 附錄 A 全元件 × 已出貨塑形律

方法：逐 appendage 元件之 `required` 清單 × 讀取面實際 row-shaping 程式碼
（`argus/skill_def.py` `_load_row`/`_skill_id_from_args`、`argus/deviations.py`
firings/`_source`/`_coalesce`/`unverified_rows`、`argus/windows.py`、`argus/events.py`
iron law 3）靜態對照，加盤面實證（dark 態 board 全綠；[R4] lit 態全綠）。

## 1. ATOMIC 提案實證之 7 紅（逐條：需要什麼）

單一 root cause ＝ staged `SkillContractEntry.required:[skill_id,…]` × 出貨律
`_load_row` 条件入鍵（skill_def.py:221-224 `if skill_id is not None`）×
`_skill_id_from_args`「無法塑形→None，never fabricated」（:123-143，iron law 2）。

| # | 腿 | 觸發語料 | 需要 |
|---|---|---|---|
| 1 | test_backend_api.py::test_run_detail_superpowers_carries_steps | markers-only rail（:1254/:1461 旗標流）— 列面 `{declared_via, detected_via, steps_status}` 無 skill_id | amendment ✓ |
| 2 | test_contracts.py::test_real_wire_run_detail_validates_strict | t3_wire（:966）3 列 name-less args → `$.skill_contracts[0..2]: 'skill_id' is a required property` | amendment ✓ |
| 3 | test_contracts.py::test_run_detail_rejects_undeclared_extra_key | 同 t3_wire | amendment ✓ |
| 4 | test_contracts.py::test_artifact_free_run_still_validates | 同 t3_wire | amendment ✓ |
| 5 | test_contracts.py::test_t3_step_layer_surfaces_and_legacy_shape_still_valid | 同 t3_wire | amendment ✓ |
| 6 | test_v0071_relations.py::test_links_step_lands_on_span_membership | markers-only rail（:117-121） | amendment ✓ |
| 7 | test_v0071_verification.py::test_run_detail_verifications_superpowers_coexist_with_hints | 同機制 | amendment ✓ |

7 條同一藥方＝owner 已核准-in-principle 之 amendment
`SkillContractEntry.required := [declared_via, detected_via]`
（skill_id 降為可缺席欄，與 contract_sha256/declared_steps/candidates 同列）。
零新增、零抑制、零放寬 additionalProperties — 契約文字更正，非語意擴張。
兩條無條件欄（declared_via/detected_via）在任何出貨列都恒定在場
（_load_row :214-219 無条件入鍵），amendment 不弱化任何可證偽性。

## 2. 全 8 新元件 + 2 RunDetail 鍵逐一掃描

| 元件 | required | 出貨塑形對照 | 判定 |
|---|---|---|---|
| SkillContractEntry | [declared_via, detected_via]（amended） | 兩欄無条件；skill_id/contract_sha256 条件；steps_status 無条件 enum | **CLEARED**（amendment＝唯一必要更正；B5 七腿綠實證） |
| DeviationEntry | [skill_id, kind, assertion_row_key, sources] | `_coalesce` 無条件四鍵（:538-541）；skill_id 值=None 之通道全部不可達：observe 臂 `win.get("skill_id")` truthy 閘（:347）、Modified 臂＝TableObserver.contradictions 恆 `[]`（:296-298，A3；sequences.py:991 臂未接 production mount）、Unverified 臂 `k is not None` 過濾（:720）；sources minItems≥1（每 firing 必帶一 src） | **CLEARS**（盤面兩態綠；無可達 null 通道） |
| DeviationSource | [window, contract_sha, evidence] | window/evidence 恒在；`contract_sha = win.get(...)`（:500）— windows.py:88「result 未落地之 load 無 contract_sha」合法。**潛在同類通道**：Unverified 列取 run 尾窗 `_source(tail,…)`（:695），若尾窗 result 未落地而早前窗有 sha（gate2 仍亮）→ `contract_sha: null` 進 wire。程式自我承認該值可假：`if s["contract_sha"]` 過濾（:557）、`if tail.get("contract_sha") else []`（:697）。現有語料零觸發（五腿 corpus 全 zero-sha；leg-2 real-sha 面不產 Unverified 列） | **LATENT（本刀不修）** — 詳見 §3-L2 |
| ContractWindow | [load_ordinal, seq_lo] | `_source` 無条件三鍵（:498-500）；seq_hi 合法 null，型 [integer,"null"] 已容 | **CLEARS** |
| ContractVersionRef | [sha, load_ordinal] | 僅由 non-falsy sha 對构造（:557-559） | **CLEARS** |
| DeclaredStepRow | （無） | ordinal/text/row_key 皆可選 | **CLEARS** |
| CandidateList | （無） | class-(ii) 如實登記，永不進 absent 判定 | **CLEARS** |
| EvidenceEventRef | [event_id] | event_id 直接索引恒在；raw_ref 可经 `.get` 鏈置 None — 但 iron law 3（events.py:266/:286-288）保證每個 canonical event 帶 `source.raw_ref` 且 `^raw://` → None 不可達 | **CLEARS** |
| RunDetail.skill_contracts（鍵） | optional | dark-by-absence（query.py:1269 旗標 × `if _skill_rows`）—「never empty array/null」與 schema 相容 | **CLEARS** |
| RunDetail.deviations（鍵） | optional | `if _dev_rows`（query.py:1293-1299）鍵僅在非空列時出現 | **CLEARS** |

## 3. 掃描發現（本包新增，如實呈）

- **L1（已在 final render 更正）渲染缺陷**：提案 diff 逐字搬入附錄 A 之
  `not_observed_context:{ type: string }`（spec 內 column-align 排版）為**非法 YAML
  鍵**——解析成幽靈屬性 `'not_observed_context:{ type': 'string }'`，DeviationEntry
  喪失該欄宣告且檔無法過 Draft202012 check_schema（`check_schema` 实跑抓到）。
  盤面未察覺＝零列帶該鍵（notes 面之 `context` 不上 wire）。final render 加一格
  空格更正（位元組級、零語意變動），sentinel 隨之由 exemplar `7b803544…`
  重算為 `bafec670…` — 即 atomic 提案風險帳「sentinel 行是 exemplar 非真相」
  的預言**如實兌現**。此更正不觸 required 清單、不觸任何既有元件位元組。
- **L2（LATENT，未修，移交注意）**：DeviationSource.contract_sha 之 null 通道
  （§2 表列）在**任何現有語料不可觸發**（需「某窗有 contract + 更晚窗 result
  未落地 + 該 skill 有 S2/S3 verification firing」三事同盤）。本刀無權限也無
  必要修它：amendment 授權範圍＝SkillContractEntry.required（owner 12/09 裁）；
  擴大到 DeviationSource 需另案 owner 裁決（選項形如 contract_sha 型別
  [string,"null"] 或 required 除名，屬契約文字變更）。**Blade-A 照亮 deviations
  face 前應先經 owner 過目此條**；若屆時以測試語料觸發，即同類 7 紅之重演路徑。
- 錨點核對：final-diff 相對 tip 純附加（`git diff` 之 '-' content lines ＝ 0，
  B5 實跑）；`test_openapi_required_lists_zero_diff_vs_base`（v0.0.7.1 required
  零動律）與 `test_openapi_diff_vs_base_is_pure_additive` 兩腿綠——附錄 A 未
  觸動任何 base-era required 清單（新元件 absent at BASE，經
  V011_A0_NEW_COMPONENTS exclusion roster 入帳，aggregate 不重釘，R7 紀律）。

## 4. 結語

7 紅全清（amendment）；八元件兩鍵最終 schema 於「盤面可達語料」全綠且有據；
一項渲染性缺陷已在本包更正；一項同類 latent 通道（L2）不存在於任何現有 corpus、
如實登記移交，不藏、不修、不擴大授權。
