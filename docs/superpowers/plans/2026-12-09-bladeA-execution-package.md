# 2026-12-09 Blade-A FINAL EXECUTION-PACKAGE 刀（翻旗刀＝gate-2 illumination）— 僅準備，零套用

> **NOT applied; awaiting owner's final approval（owner 12/09 令：package
> complete + formal execution sheet；application awaits owner）。** 本刀＝
> docs-of-package only——主張：**零執行**——`argus/skill_def.py:112` 仍
> `False`（Gate 2 未照亮）、`contracts/argus.openapi.yaml` 逐 byte 不動
> （bafec670…，Blade-A 零 openapi 位元組）、`argus/deviations.py` 承
> c6e76a8 態逐 byte 不動、無 tag／版本欄。一切驗證在 **scratch worktree
> @ tip f461bf8** 進行（含 scratch 內的驗證用 commit 與 revert——皆非
> 主幹套用授權）。

## §0 BASE（基底已移動——本刀第一件事＝重導）

- 執行基底＝branch `v0.0.10` tip `f461bf8`（含 `9299108` Blade-B 已執行
  ＋ `c6e76a8` L2 已落地；f461bf8 為 docs-only post-commit gate log）。
- 原 atomic 提案（`1d059b2`）捕獲於 `22cf642`——**base 已移動**。
  `22cf642..f461bf8` 於 flip 五檔觸及面之漂移：僅
  `tests/test_v011_zcar_carrier.py`（L2 刀給 R6 sentinel 的
  DECLARED-AMENDMENT 臂，位於 :507 區）——**不在** flip 的任何 hunk
  （:436-:455）內。機械證據：`git apply --check` CLEAN @ tip；重導
  diff（`docs/evidence/v011-bladeA/flip-diff-at-tip.txt`）與
  `atomic/diff-flip-blade.txt` 逐 hunk 內容**位元組恆等**，唯一差＝
  zcar 段的 pre-image blob hash（a82fb6a→21fffe4，L2 所致，內容零差）。
- 基底板面（scratch 實跑）：collect-only nameset **1566**；golden
  harness `040c9591ea148d9d…`（44/44 CURRENT pin 復現）；板
  1562P+3S+1X（owner 環境先例報 1565P+1X——3 條 skip＝
  playwright/real-fixture skipif，環境性，nameset 1566 恆等）。

## §1 CHANGE LIST（Blade-A 全部＝1 檔旗標列 + 4 檔 9 腿 re-key + 2 檔新帳面）

逐字 diff＝`docs/evidence/v011-bladeA/flip-diff-at-tip.txt`（7 檔，
+81/−15 級，套用態 commit stat 實測）。

1. `argus/skill_def.py:112`：`SKILL_CONTRACTS_WIRE = False` → `True`
   （單行；runtime call-time 讀取 `query.py:1269`，零 import-order 耦合）。
2. 帳面新增檔（**新路徑**，非改既有檔——v010-m2 舊 manifest 不動）：
   - `docs/evidence/v011-repin/golden/manifest.json`（44 列；檔內 sha
     == `7a6934da0edf01fe…` == 五捕公證 after-ledger 本體；
     本刀 scratch commit 後檔 hash 復核一致）
   - `docs/evidence/v011-repin/golden/GOLDEN.sha256`：
     `dc2e08dd4b916ba9b9048fc2e8a00bd52565ee719406153e699323dd1ba7d027`
   五列變動（rev2 `leg_manifest` :35/:36/:37/:38/:40）：
   trap→`578d9d33ebbf535e…`、famA→`bf163778c9cfd7d0…`、
   famB→`84577cb0be9ccd65…`、famC→`59bdf4f675d21144…`、
   famE→`701296822ec8b845…`（全 64-hex 承 leg-5 §4 收官表）。
   **其餘 39 列逐 byte 承 rev2**（含 famD `7dbbe58f…` 零差）。
3. 9 腿 re-key（nameset 名**全部 byte-stable**，零增減）：
   flag-pin 極性 ×4（deviations :956、skilldef :107、zcar :448、
   zr_flip :87）、absence re-key ×4（deviations #18 forced-dark rollback
   臂、skilldef #20/#21 dark 捕獲臂、zr_flip #24 lit 面、#25 純插入形）、
   #22 雙面（:448 極性 **且** :455 forced-dark 臂＋monkeypatch 簽名）。
4. **零觸碰**：`contracts/`（openapi bafec670 不動）、`argus/deviations.py`
   （L2 態不動）、storage/DDL/events.py、web/、collector/、v006 sentinel
   釘列——`git diff --name-only` 7 檔清單為憑。

## §2 SCRATCH VERDICTS @ tip（本刀全部實跑，证据 `docs/evidence/v011-bladeA/`）

- **[A] 五釘 byte-hit（OWNER-REVIEWED PINS 全命中，零漂移）**：翻旗態
  harness ×2（逐 byte 互等）→ trap/famA/famB/famC/famE 五條 digest 與
  五腿收官值**逐 byte 命中**；aggregate == `dc2e08dd…`（preview 第四次
  獨立命中）。**無任一釘需要調整。**
- **[B] L2 dormancy UNDER FLIP（proved, not assumed）**：39 條 untouched
  （`diff -rq golden-before↔golden-after1` == 恰 7 檔：5 body + manifest
  + GOLDEN）；5 條 changed body 逐檔「扣除 `skill_contracts` 鍵後與
  dark 態**逐 byte 相等**」＝changes 全部由 flip 純插入解釋，step-back
  （deviations.py `unverified_rows`）在 lit 面上零貢獻；44 dumps 全數
  對照 applied schema：6 條 RunDetail 型 0 violation、lit 面
  `DeviationSource.contract_sha` 零 null。
- **[C] 板（committed-state protocol，Blade-B 學來之律）**：
  pre-commit 全板 **1562P+3S+1X 0F**、nameset diff == 空（1566 恆等）；
  **scratch COMMIT → post-commit 復跑全板 1562P+3S+1X 0F**；
  R6 sentinel 於 committed flip 態**綠且零新增 amendment**（red-line＝
  events.py/contracts//storage.py，旗標與帳面皆在冊外）；tc14b XFAIL
  不動＋`--runxfail`→FAIL；sym 14 passed；x7/zr_flip `--runxfail` 綠。
- **[D] FLIP-RED INVENTORY（重捕）**：旗標獨翻（無 re-keys、無帳面）＝
  板 **9 紅**（names == `red-names.txt`，恰為 §1.3 刀單 #17–#25 九腿——
  原 25 紅 − 16 條附錄驅動已由 Blade-B `9299108` 清紅）。九腿全數
  disposition：#17/#19/#23 flag-pin、#22 雙面、#18/#20/#24/#25 absence
  re-key、#21 pure-insertion dark-arm。**新紅＝零**；L2 六腿
  （`test_v011_l2_null_channel.py`）於 flag-only 態與 flip 態**零漂移**
  （1553P 含之，且 nameset 恆等）——step-back dormancy 的第二獨立證據。
- **[E] 舊介面相容**：X7-A 面位元組等值（sequences/grammar-data 名冊外
  ＋ [B] 之扣鍵 byte-equal 直接覆蓋所有 changed dumps）；famD 零差
  （[A]）；declared/detected 通道律在每條 lit 插入列上俱在（[B]
  assert）；#24/#25 lit-face 律由板綠承。
- **[F] ROLLBACK RUN（scratch commit 之後）**：`git revert` 單一
  revert → `git diff f461bf8..HEAD` 於 argus/tests/docs == 空、旗標回
  `False`、帳面檔消失、openapi/deviations.py 全程未動（bafec670/
  522b190d 兩點復核）；**revert 態全板 1562P+3S+1X 0F**、harness
  `040c9591…` 且 44 dumps 與 before 態 `diff -rq` **空**（逐 byte）。
- **[G] 確定性**：tip→flip diff 於本刀以 `git apply` 重跑 ×2（red-
  inventory 後 checkout 復用）→ 內容恆等（§0）。

## §3 EXPECTED POST-EXECUTION（套用後期待值）

| 項 | 期待 | 本刀 scratch 實測 |
|---|---|---|
| 板（committed） | 1562P+3S+1X（nameset 1566），0F | 命中（[C]） |
| nameset | 與 tip 逐 byte 恆等（零 re-name） | 命中（[C]） |
| golden harness | 44/44，五釘 byte-hit，aggregate `dc2e08dd…` | 命中 ×2（[A]） |
| 39 腿 | 逐 byte 不動 | 命中（[B]） |
| xfail | tc14b 恰 1，strict，偵測器活 | 命中（[C]） |
| R6/v006 sentinel | 綠、零 amendment、bafec670 釘不動 | 命中（[C][§4]） |
| 紅腿 | 0 | 命中 |

## §4 EXECUTION INSTRUCTION SHEET（owner 批准後照此單跑，一步一閘）

1. 確認基底：`git rev-parse HEAD` == 套用日 tip（期待 `f461bf8`；若
   已前進，重跑 §2 全矩陣＋§3 板即可復驗——flip hunks 與帳面自足）。
2. 套用 `docs/evidence/v011-bladeA/flip-diff-at-tip.txt`：
   `git apply` 需 `--check` CLEAN。
3. 閘1：`sha256sum contracts/argus.openapi.yaml` == `bafec670…`
   （Blade-A 零 openapi 位元組）；`sed -n 112p argus/skill_def.py` ==
   `SKILL_CONTRACTS_WIRE = True`；`sha256sum argus/deviations.py` ==
   `522b190d…`（L2 態不動）。
4. 閘2（pre-commit 全板）：`TMPDIR`/`SQLITE_TMPDIR` 指乾淨暫存，
   `python3 -m pytest tests -q` → 1562P+3S+1X 0F。
5. 閘3（golden ×1 即可，本刀已 ×2）：`python3
   docs/evidence/v010-m2/golden_wire.py --root . --out <dir>` →
   `GOLDEN-SHA256 dc2e08dd…`；五釘 byte-hit 比對 `
   docs/evidence/v011-repin/golden/manifest.json`。
6. **單一 commit**（閘1-3 全綠後才 commit）：
   `git commit`（作者 `Roy <roych.shao@gmail.com>` ＋
   `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`），
   message 引完整裁決鏈：atomic-plan §4（owner 12/09 批准路徑 (ii)）、
   REV3/§4a Blade-B 已執行 @ 9299108（openapi bafec670）、L2 已落地 @
   c6e76a8（dormant 證明 [B]）、五腿 5/5 REVIEW PASSED（釘值＝leg-5
   §4 收官表）。
7. 閘4（**committed-state 復跑，強制**——Blade-B e407745 教訓）：commit
   後全板再跑一次 → 1562P+3S+1X 0F；R6 綠（零 amendment，[C]）。
8. 回滾＝單一 `git revert` 該 commit → 閘1 三值全回（旗標 False、帳面
   檔消失、其餘檔逐 byte == tip）；板＋golden 依 [F] 復綠復 `040c9591`。
9. 主幹斷言（本刀前後皆核）：本刀 commit 只含 `docs/` 兩檔群
   （plan＋evidence），argus/tests/contracts 零位元組。

## §5 v0.0.11 CLOSEOUT-READINESS ANNEX（Blade-A 之後所需——全部**僅列單未執行**）

- **release-trio 版本字串**：`argus/backend/query.py:183
  RELEASE_VERSION = "0.0.10.1"`、`argus/backend/app.py:91
  version="0.0.10.1"`、`tests/test_backend_api.py:327` pin——三處
  0.0.11 重釘（先例：v0.0.10.1 knife 三點同釘律）。
- **CHANGELOG**：新增 `[v0.0.11]` 條目大綱＝Blade-B（附錄 A＋required
  amendment＋sentinel bafec670）、L2（null-channel step-back）、
  Blade-A（gate-2 照亮＋五釘帳面 dc2e08dd＋9 re-keys）、五腿 RE-PIN
  收官表引用。
- **ROADMAP**：v0.0.11 節 ✅＋**register-drift 修正列**——
  `docs/ROADMAP.md:38` 現行段（「現行無待批主軸」）需隨交付更新；
  CHECKLIST 未結段（docker host NOT RUN 十條＋v0.0.11 段）照列。
- **tag**：`v0.0.11`（owner 親批後由 controller 落地，先例律）。
- **release 前鐵律**：翻旗刀之後 board/golden/trio/e2e 全綠＋
  post-commit 復跑（§4 閘4 已內建）。

## §6 停機點（任一命中即 STOP，回報不調整釘）

- 五釘任一 byte 漂移（L2 或任何後續刀所致的意外面變化）——本刀實測
  **零漂移**（[A]）。
- aggregate ≠ `dc2e08dd…`：如實呈 actual（本刀實測**命中**）。
- flip-only 紅腿 ≠ 9 名冊（[D]）或 nameset ≠ 1566。
- committed-state 板紅而 pre-commit 板綠（span 審計類地雷，e407745 形
  狀）——本刀已按 committed-state 協議實跑通過（[C]）。

— 刀身索引：`docs/evidence/v011-bladeA/`（README＋flip-diff-at-tip＋
red-names＋四態 board 全錄＋successor-table＋names-tip）。上游：
atomic-plan `2026-12-09-repin-atomic-application.md`（五腿收官
`2026-12-09-repin-leg1..5.md`）、Blade-B package
`2026-12-09-bladeB-execution-package.md`、L2 `docs/evidence/v011-l2/`。
