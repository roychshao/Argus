# Argus v0.0.10 交付報告（收尾刀 T4 — 2026-12-07）

MEP Phase 1（Strategy+Specification+Registry）＝刀群 **M1**（profile 機制）
→**M2**（superpowers 全移植＋金標準）全部完成＋本收尾刀。不翻旗、不 tag、
不 merge——批准門在 Roy。**本報告＝緊湊版**：owner 12/07 令收尾交付＝
v0.0.9＋v0.0.10 **合併報告**一份（下一刀，格式循
`argus-v008-0081-combined-report` 先例）；本檔只承擔 T4 帳目。

## 1. 版本與提交資訊

- 分支 `v0.0.10`，自 v0.0.9 分支 tip `aca2438` 切出（v0.0.9 tag 未切—待批）。
- 本版 commit 12＋本刀收尾 commit（刀誌＝`docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md`）：
  - M1：`67313f7` →merged `b1bccd4`（review out `ec389f6`/settled `8b51f41`）
  - M2：`da80ee5`＋`864839b`（owner 中途法）＋`3173e1d`（閘證據）→merged `bc628de`（ledger `562f27b`）
  - M2-1 就地閉：`3e3a6e1`
- release trio：`query.RELEASE_VERSION`／`app.py FastAPI version`／
  `test_backend_api` 釘＝**0.0.10**；APP_BASE 復釘
  `d1d73847…`→`e70d78ea51d782244134aba802f52ed5aeb7c17b3b15d81c9779612c7b06375a`。

## 2. 實作範圍（owner 令五項對應）

| 範圍 | 落點 | 刀 |
|---|---|---|
| ① profile 機制（純 Python＋typed slots，零 schema 驗證器） | `argus/profiles/__init__.py`（六塊 dataclass-of-data＋validate＋freeze）＋registry 第 6 slice | M1 |
| ② superpowers＝首個完整 Profile＋**逐位元組金標準** | `argus/profiles/superpowers.py`（554 行）＋`argus/adapters/superpowers.py` 退資料留判斷（455→~190） | M2 |
| ③ grammar↔methodology 一等公民（derivator 參數化＝§1.1 雙向陷阱強制修復） | `steps._evidence_view` 單適配點＋`derive_sdd_evidence(methodology=)`＋`evidence_plane_open` 閘 | M2 |
| ④ P-092 sequences＝顯式宣告變異點（設計入冊） | ROADMAP v0.0.10 節④＋v-next P-092 進度行 | 入冊 |
| ⑤ 指紋註冊權限單點化 | profile `identity` 段權威＋`RuntimeSpec.fingerprints` 橋接（同物件） | M1/M2 |

## 3. 變更檔案／模組與原因

新增：`argus/profiles/`（`__init__.py`＋`superpowers.py`）、
`tests/test_import_direction.py`、`tests/test_v010_m1_profiles.py`（419）、
`tests/test_v010_m2_port.py`（710）、`docs/evidence/v010-m2/`（金標準＋REPORT）。
修改：`runtimes_registry.py`（第 6 slice＋§20 三法＋tail 裝配）、
`steps.py`（適配點＋derivator 參數化）、`evidence_grammar.py`（rows 參數化＋
相容性宣告）、`adapters/superpowers.py`（退場為 re-export＋rewriter）、
`query.py`（wire 閘改讀 profile 表）、contracts §19/§20 純 append、
`test_v0071_detection.py`/`test_v009_h1_tasks.py` 釘更新。
原因＝方法論層冊封資料化（migration §6-§8），零功能面變更。

## 4. 資料源

全部為**既有事實之重新承載**：profile rows 語意＝原 evidence_grammar／
adapter 常數逐條搬遷（金標準證明）；無新事件、無新 collector 面、無新
raw/canonical 欄位。金標準語料＝v0.0.9 fixture 族 44 端點回放。

## 5. 不支持案例（如實清單）

- `grammar_scoped` §7(a) wire 分支：本版**刻意不接**（§20 自宣告留 P-091
  後刀，需自備 wire additions＋RE-PIN）——現盤 unrecognized run 行為與
  v0.0.9 完全相同。
- 真實外部 Profile（Spec Kit／OpenSpec，Q6）：owner「不做」項——註冊雙軸
  驗證未起。
- P-092 `sequences` 槽：設計入冊、實作未起（觸發條件未成立）。
- profile-less 方法論無證據面（**禁止**全域 grammar 繼承＝法，非缺陷）。

## 6. API／事件契約變更

**零**。openapi／events／collector／storage／interpretation／ingest／sse／
normalizers 對 `aca2438` 位元組零動（T4 逐檔復核）；contracts 純 append
§19/§20→**免 RE-PIN**，sentinel 不動。`CONTRACT_VERSION` 留 0.0.3。
**PRODUCED_BY 裁定＝刻意留 @0.0.7.1 不 bump**——本版未動 scan 邏輯
（interpretation.py 0 行 diff；steps.py diff 全在查詢期視圖面，derivator
簽名＝適配點參數化，預設位元組等值），全文見 CHANGELOG v0.0.10
release-trio 節＋query.py provenance 塊。

## 7. 後端／前端測試、型別檢查、建置結果（本刀實測 ×2）

- pytest 全盤：run1 **1123 passed, 0 skipped**（194.80s）／run2 **1123
  passed, 0 skipped**（173.95s）——計數與基線（M2-1 後 1123）完全一致，
  零流失。
- vitest **971 passed**（39 files；web 對 v0.0.9 零 diff）；tsc **0 錯**；
  build 綠 **423.16 kB**（與 v0.0.9 同尺寸＝web 零 diff 之旁證）。
- e2e trio ×2（本刀復跑，留檔 `.superpowers/sdd-v010/t4-e2e-*`）：
  e2e_v0081 30 legs ×2 **逐位元組相同**；e2e_v5 23 legs ×2（唯一差＝每跑
  event-id digest 一行，正規化後逐位元組相同，沿用 v0.0.9 報告點 7
  caveat）；e2e_v008_r5 44 legs ×2 **ALL GREEN**（唯一差＝④腿內嵌 pytest
  執行秒數，正規化後逐位元組相同）。
- sentinel／REDLINE／APP_BASE 釘：全綠（含於 pytest 盤）。
- opencc 簡轉繁清掃：本版新增中文零簡體字。

## 8. 響應式／鍵盤驗證與截圖路徑

本版 UI 零變動（web 零 diff）；v0.0.9 §5.4 渲染矩陣 65 legs 即本版之
面渲染證據。合併報告（下一刀）承載兩版截圖鏈。

## 9. 已知缺陷與延後工作

- **M2-1＝已閉**（`3e3a6e1`：空釘 freeze pin→可變內槽行＋負控制，突變
  實測 RED→復綠）。除此之外 M1/M2 複核無未閉 MINOR。
- adapters re-export 八邊退場＝migration §8.5 正名刀（NOTE-1 入冊）。
- P-093／P-094 登記表開著（非本版範圍）；P-095 已 REJECTED 歸檔。
- e2e r5 之 wall-clock/uuid7 環境性行＝正規化比對（M2 先例同）。

## 10. Docker／GX10 驗證狀態

**NOT RUN**（by directive）——`docker/CHECKLIST.md` v0.0.10 段 0/6，
先前各版未閉項照實掛賬。

## 11. 更新之 ROADMAP／CHANGELOG 對照

- ROADMAP：v0.0.10 節轉【實作完成待批】＋進度行（盤上／紅線／未結）；
  v-next：P-091 進度行（機制併 M1/M2 commit refs，兩腿未閉＝不除名）、
  P-092 進度行（設計入冊、實作未起）；P-093/P-094 維持開、P-095 REJECTED
  原樣。
- CHANGELOG：新增 v0.0.10 節（法／紅線與契約／刀群與 review 結算／措辭
  更正／release trio／盤上）。
- README：新增「Methodology Evidence Profiles — architecture convergence,
  Phase 1 (v0.0.10)」段。
- 刀帳：本刀收尾行（append）。
