# Argus v0.0.10.1 交付報告（插版收口刀 — 2026-12-07）

owner 12/07 裁決：v0.0.10 批准後之刀群（M6–M9＋P-093/P-094＋ROADMAP
v0.0.11 開節）以 **patch-insert** 收口＝`v0.0.10.1`，慣例先例＝v0.0.8.1
（`24608ab`＋`4deaee4`）。本刀直接提交於 `v0.0.10` 分支（無 feature
branch＝無 merge，P-094 紀律不觸發），tag `v0.0.10.1` 落在本刀 tip。

## 1. 版本與提交資訊

- 分支 `v0.0.10`，tip（本刀前）`cadfbbd`；血統＝`v0.0.9`（`aca2438`，
  Roy 12/07 親批）→ v0.0.10 刀群 → `v0.0.10` tag（Roy 批准）→ 批准後
  M6–M9＋P-093/P-094。
- release trio：`query.RELEASE_VERSION`／`app.py FastAPI version`／
  `test_backend_api` 釘＝**0.0.10.1**；APP_BASE 復釘
  `e70d78ea…`→`91c8ba48d3a245be6580be7a75f46bfc4ba03c93b8eb445706d7b3082d8da8b9`
  （app.py 唯一 diff＝版本行＋註解）。
- `CONTRACT_VERSION` 留 **0.0.3**（免 RE-PIN：wire 面零動）；
  `PRODUCED_BY` 刻意留 **@0.0.7.1**（「戳記跟 scan 邏輯走」法則——
  interpretation／storage／normalizers／events／openapi／collector 對
  `aca2438` 逐檔 `git diff`＝**0 行**，全文見 query.py provenance 塊）。

## 2. 本版收的刀（歸屬表）

| 刀 | commit | 內容 | 平面 |
|---|---|---|---|
| M6 | `bab9956` | Methodology ladder 退場＋區內排序刷新 | web-only |
| M7 | `8676cc8` | evidence-gated debt knife（DEBT 帳 **5 landed＋8 REJECTED**：閘門 live-derived／skill_steps 橋退／Literal→str 零 wire 觸碰／TEST_OBSERVED 搬家 byte-ident／runRow roster） | backend＋tests |
| M8 | `418158f`→`002ffb3`（F-M8-1 修復 `64762d2`） | 全域 runner 表 **7→19 列**（rspec／phpunit／dotnet／maven／gradle／gtest／ctest／prove／mix／unittest／nose2／mocha，12/12 官方 cite）＋失敗守衛 word-first colon 詞彙 | backend＋wire golden 不變 |
| M9 | `086c49a`＋`0221206` | Relations fold（aria-expanded 房內揭露＋邊數摘要＋空態預設摺疊）＋報告六枚 v009-u1 era 面 `u1r_*` 重拍（原圖如實保留） | web＋docs |
| P-093 | `d19135b` | 衝突雙列 fixture 補口（dual task-kind parent conflict，model＋view 兩面；負控制＝h2-M2 突變恰死於這 2 釘） | web tests |
| P-094 | `41bc05d` | merge-trailer 紀律入法＋`scripts/settle_merge.sh`（盤點 30 筆缺 trailer merge 釘於 tag 血統＝零改寫，只前瞻） | scripts＋tests |
| 開節 | `cadfbbd` | ROADMAP v0.0.11＝Q6 改定義（Hermes Kanban 方法論，未開工） | docs |

## 3. 零漂移大標題（headline）

**對 v0.0.10 零 wire 漂移**：金標準 digest
`1bfc11afc2e2d65e067d052e72642ce277ff639d3d4c2a5d2a96865c31f231d2`
自 M2 起**每一刀之後復核都不變**（M6–M9＋P-093/P-094 全程；
`docs/evidence/v010-m8/GOLDEN.sha256`）。本刀並對最終 tip **實跑
golden_wire 佐證**（`docs/evidence/v010-101/golden-reverify.txt`）：
44 腿中 **43 腿逐 byte 等值**，唯一差腿＝`instance`（InstanceInfo）之
version 欄 **0.0.10→0.0.10.1**＝trio 標籤腿本身（先例 v0.0.8.1 同構）；
換腿重建 aggregate＝`1bfc11af` 完全吻合——零 wire 漂移之最強形態：
資料／衍生面全等，只動標籤。openapi sentinel `bfea40b9…` 原封；
contracts 零 diff。

## 4. 閘（本刀實測）

- pytest 全盤：**1212 passed ＋1 skipped**（trio 後重跑，零流失）。
- vitest：**1003 passed**（40 files）；tsc 0 錯；vite build 綠
  **422.09 kB**（＝M9 re-pin 後同尺寸）。
- e2e trio ×2（本刀對最終 tip 重跑，DoD＝green twice）：
  e2e_v0081 30 legs／e2e_v5 23 legs／e2e_v008_r5 44 legs——logs
  `.superpowers/sdd-v010/v0101-e2e-*-run{1,2}.txt`。
- golden_wire 對最終 tip 實跑×1：43/44 腿 byte-equal，唯一差腿＝
  `instance` version 標籤欄（換腿重建＝1bfc11af 吻合）——
  `docs/evidence/v010-101/golden-reverify.txt`。
- opencc：新增行 blacklist 掃描（`task-6-scan_simplified.py` 43-char
  名冊）＝**SIMP-LIKE HITS: none**（`批准／刀群` 之 准/群 為血統既有
  用字，非本次引入；per-char s2t 佐證同判）。
- docker CHECKLIST 指示表可於沙箱實跑之腿：**#3**（build 目錄腿＝
  `npm run build` 產 dist）、**#5**（`npm run build`＝
  `tsc --noEmit && vite build` 本刀綠）、**#6**（基準
  Python 3.13.18＝聲稱 range 內）、**#7**（`useradd --system
  --create-home` 實跑＝uid 999<1000 如所述，随即 `userdel` 清理）、
  **#8**（乾淨 venv `pip install --no-cache-dir .`→import 綠＋
  `RELEASE_VERSION 0.0.10.1`）。
  **NOT RUN（如實表）**：#1/#2/#9–#16 需 daemon（`docker build`／
  compose／multi-stage COPY／EXPOSE／CMD 腿）＝Roy host 項；
  `npm ci` 重解析腿（網路面）與 hadolint 未變（工具不在盤）。

## 5. 未解項

- docker host 面**原封**：v0.0.10 清單（0/6）＋v0.0.9（0/6）＋
  v0.0.8.1（0/5）＋v0.0.8（0/8）與更早未閉項照實掛賬；本刀新增
  v0.0.10.1 清單（0/4）見 `docker/CHECKLIST.md`。
- 合併報告 re-pin（u1r 後再釘一輪）＝下一刀；v0.0.11 未開工。

## 6. 變更檔案（本刀）

`argus/backend/query.py`＋`argus/backend/app.py`＋
`tests/test_backend_api.py`＋`tests/test_extensibility_fake_runtime.py`
（trio＋釘）、`CHANGELOG.md`＋`docker/CHECKLIST.md`（本節＋清單）、
`docs/evidence/argus-v0101-release-notes.md`（本檔）、
`docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md`（收口段）。
後端行為 diff＝零（僅標籤行）；collector／web／contracts／docs 其餘
檔案＝零動。
