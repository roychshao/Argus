# docs/evidence/v011-bladeB — Blade-B FORMAL EXECUTION PACKAGE（產出未執行）

> **PREPARE-ONLY**：本目錄一切驗證皆在 **scratch worktree @ 1d059b2**（未 commit、
> 已復原、已移除）完成。**主張零套用**：主幹 `contracts/argus.openapi.yaml`
> sha256 == `bfea40b9…` == tip 逐 byte 恆等；`argus/skill_def.py:112` 仍 `False`
> （gate2-confirm.txt）；無 tag、無版本欄、無釘值變動。scratch ≠ 執行授權。

Blade-B ＝ OpenAPI 附錄 A 套用刀，依 owner 12/09 路徑 (ii) 裁決**排在翻旗刀
（Blade-A）之前**；含 required-list amendment（批准-in-principle：
`SkillContractEntry.required := [declared_via, detected_via]`，skill_id 非必填、
never-fabricate 律維持）。正身計畫檔＝
`docs/superpowers/plans/2026-12-09-bladeB-execution-package.md`。

| 檔 | 內容 |
|---|---|
| `final-diff.txt` | **完整渲染之最終 diff（REV2，§4a 後為正身）**：openapi 純插入 +98/-0（含 amendment 行 + 渲染更正一格空格）、sentinel 新值 `bafec670…`、test_contracts roster/鍵集、test_v010_m1 additive-only re-key、**R6 red-line sentinel DECLARED AMENDMENT 臂**（先例 80d3eb6 形制）。numstat 5 files +133/-7（rev1＝4 files +122/-6，其執行 e407745 已 revert，見計畫檔 §4a） |
| `sentinel-repin.txt` | 新 sentinel **實際計算值**（非 exemplar）＋全釘點 old→new（機能釘 1 處＝test_storage_migration_v006.py:308；其餘為歷史/註解性，逐條區分）＋中間值 f59fa918/7b803544 之來歷如實呈 |
| `hazard-sweep.md` | never-fabricate 全元件掃描：7 紅逐條（同一藥方＝amendment）＋8 元件×required 清單對照出貨塑形律＋**兩項本包新發現**（L1 渲染缺陷已更正、L2 DeviationSource.contract_sha latent 通道如實移交） |
| `scratch-verification.txt` | [B0]–[B10] 實跑 log：基線、套兩態、板 1556+3+1×4 次、腿 40/156 全綠、golden 零漂移、nameset、**rollback RUN（真跑非紙上）**、確定性復套 |
| `execution-rev2-verification.txt` | **REV2 [V0]–[V8] 實跑 log**：新增 COMMITTED 態腿（scratch 內提交→全板復跑＝封堵 e407745 之盲點）、R6 臂 differential＋liveness 雙證、revert 形 rollback 實跑、class sweep（`...HEAD` 審計全站）＝**修訂執行單之驗證正身** |
| `names-before.txt` / `names-after.txt` / `nameset-diff.txt` | 1560 恆等，恰 1 行異＝sentinel param ID（Blade-A interlock 實據，B7） |
| `gate2-confirm.txt` | skill_def.py:112 ＝ False 三點 grep（磁碟/tip blob/scratch-after）＋旗標列不在 diff 任何一字節之證明 |

## 批准後之執行（細節與 commit template＝計畫檔 §4）
```
git apply docs/evidence/v011-bladeB/final-diff.txt      # 唯一一筆改動
# sha256sum contracts/argus.openapi.yaml 須 == bafec6703daec69b27d3eb1c0494a04c09d4857d99463d92d2f933e7f2c2447a
# 板全綠 1556P+3S+1X ＋ golden 040c9591 byte-equal（flag 未動）
# 單 commit 落地（Roy 署名 + 兩項 owner 裁決 cite）；rollback ＝ git revert 該 commit
```
