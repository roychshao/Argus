# Z-CAR-IMPL (option B1) — 實作刀證據（2026-12-09）

Knife: v0.0.11 Z-CAR B1 full-text-carrier amendment — the two skill_view
collector write points emit the VERBATIM result text (`_norm` bypass,
no cap slice); every other event is byte-identical (differential machine
proof). Spec of record = `docs/superpowers/plans/2026-12-09-argus-zcar-carrier.md`
(§3 B1, §6 fail-closed table, §7.1 fidelity/epoch register, §7.2 _norm law).

## 修改面（surgical diff，git diff --stat）

| 檔 | 性質 |
|---|---|
| collector/mapper.py | write point 1（live 臂 `_post_tool_call`）+ 共享 literal import（紅線檔，owner 裁定採 B1，見 commit body） |
| argus/backend/normalizers/hermes.py | write point 2（history 臂 `role_tool` 分支）＋ import（同上紅線先例，經 DECLARED AMENDMENT 登記） |
| argus/skill_def.py | 共享單一事實源：FULL_TEXT_CARRIER_TOOLS + CARRIER_FIDELITY（紀元登記，§7.1 minimal form）+ is_full_text_carrier |
| tests/test_v011_zcar_carrier.py | NEW — AT-1..8 + R2/R3/R4/R5/R6 legs（18） |
| tests/test_v011_zcar_differential.py | NEW — R1 machine proof + AT-3/3b + 閉集判準釘（17） |
| tests/test_v009_h1_tasks.py / test_v009_k1_rework.py | 舊紅線釘 `test_redline_files_zero_diff_vs_base`：DECLARED AMENDMENT（K1 maps/ 先例同形），範疇縮至「兩寫點以外零漂移」——行為面由 differential 機件證明取代、且更強 |

## 設計刀探針之取代關係（誠實登記）

`../carrier_probe.py`（12/09 DESIGN knife）是 **pre-B1 帳面**：LEG 1/4 斷言
「DEBT CONFIRMED（live pin＝截斷臉）」。B1 落地後該探針如實會轉紅（它的
宣稱已被本刀反轉），故**不再重跑**；其全部腿已 pytest 化於本目錄上層 tree
的 `tests/test_v011_zcar_carrier.py`（LEG 1＝AT-1 **反轉釘**：同構造斷言
全文；LEG 2/3/4/6 同段對應），輸出＝`zcar_legs_verbose.txt`（35 腿全綠）。

## 閘實跑（全部本刀親跑，disk-TMPDIR）

| 閘 | 結果 | 檔 |
|---|---|---|
| G-board | 1546 passed + 3 skipped + 1 xfailed（134s）；collect 1515→1550：丟腿 0／新腿恰 35 | board_run_tail.txt, nameset_comm.txt |
| G-golden | 44/44；`GOLDEN-SHA256 040c9591ea148d9d…9b7df` BEFORE＝AFTER 逐 byte；`diff -r` 兩 dump 目錄全空＝dark payloads 逐位元組同值 | golden_before.txt, golden_after_run.txt, golden_diff_r.txt |
| G-sym | 14 passed ORIGINAL（fakeflow/fake-runtime） | g_sym.txt |
| e2e trio 全量單跑 | 78 passed + 1 skipped（pre-existing）＝collector live-path 腿含 new twin shape 綠 | e2e_trio.txt |
| replay×3 | TC-7 shuffled replay 3 seeds 位元組同（AT-8 legs 綠） | zcar_legs_verbose.txt |
| opencc | 刀 span 全部新增行：簡體字元命中 0 | opencc_scan.txt |
| R6 git-diff audit | events.py / contracts/ / storage.py / ingest.py / sse.py / windows.py / deviations.py / skill_parser.py / dashboard/ / web/ ＝ 零 diff | r6_zero_diff.txt, r6_status.txt |
| board 面孔復普查 | fullflow skill_view result faces 13 個、最長 67B、as-is==normed（B1 零位移宣稱 re-verified） | board_face_recheck.txt |

## 失效形態表（§6）→ 腿對應

| 失效形態 | 釘 |
|---|---|
| twin 缺文字面／結果列未至 | test_fail_closed_result_row_missing_gate_stays_honest（無 sha 鍵、閘 2 False） |
| 截斷殘留／紀元不可區辨 | test_r4_excerpt_era_row_never_gains_fake_full_text（pin≠全文 sha 永不假升；retro-eval guard 親跑＝contract_of→None）＋ CARRIER_FIDELITY 登記 |
| 遲到載體／重放 | test_at4_late_carrier_id_conflict_replay_no_retro_flip（id-conflict、全 duplicate、窗體逐值同、twin 位元組同） |
| twin 私鍵上 HTTP 門 | test_leg3a（400 invalid-request、零寫入） |
| skeleton tier 誤配全文旁路 | test_at3b（tier cost 律無條件成立） |
| 非 skill kind 400 態變動 | differential 全套＋AT-3 兩臂釘＝零位移 |

## Z-R readiness（判定）

post-B1 的 live run pin＝全文 sha（AT-1 構造命題化），閘 2 的
contract-grade 宣稱名實相符；兩旗仍暗（AT-7 腿：dark 不驚動，run_detail
無新鍵）。F-A1-R1 序約束解除＝Z-R 刀前件成立。紀元區辨依 §7.1 以部署
紀元＋telemetry_schema_version mirror 登記（列上無標記欄，誠實態）。
