# Argus v0.0.11 接受報告（ACCEPTANCE REPORT）

- 日期：2026-12-09（CST 12-10）
- 底碼：branch `v0.0.10` tip `43b1411`（本報告隨證據 commit 前進一位，程式碼零動）
- 主幹狀態斷言（報告產出時實測）：`argus/skill_def.py:112` 的顯示旗標 **仍為 False**
  （翻旗刀＝執行包已備好、**尚未套用**）；`contracts/argus.openapi.yaml` 逐 byte
  == `bafec6703daec69b…f2c2447a`；`argus/deviations.py` 逐 byte == `522b190d…`；
  線金標準（golden）聚合 == `040c9591…`（暗態 CURRENT 釘）；無 tag、無版本字串變動。
- 閱讀物件：從未看過內部賬本的人。全文以平實語言寫成；證據錨點集中在 §6。

---

## §1 v0.0.11 交付了什麼

**一句話**：從這一版起，Argus 能回答「這個 run 有沒有把它的 skill 契約帶進來、
帶進來的是哪一份、執行跟契約差在哪裡」——而且每一個答案都有可獨立驗證的憑據。

這個能力不是憑空加欄位，而是一整條鏈：

1. **定位校正（positioning pivot）**——先前把 v0.0.11 排成「再接一個外部方法論
   profile」；經定位研究後改道：本版的價值主張是**技能契約可觀察度**（skill
   contract observability），資料源全是已經流過門口的既有事件，零新增載體、
   零 LLM 推斷。
2. **契約文字先行**——先立一份 schema 法檔案：`skill_contracts` 列形、執行窗
   口、偏差列、驗證三面、宣告段——59 個欄位逐行引用既有裁決，未決案明文置頂
   不得偷渡。
3. **第一階段的六把實現刀**——按依賴序：載入掃描面（profile 無關，閉集等值
   判據）、契約全文解析器、偏差判讀引擎、序列語法引擎、呈現面（UI 兩張新
   臉）、期末總閘（跨語料端到端驗收）。全程 44 腿金標準**逐 byte 不動**
   （計算照做、序列化受暗旗管——金標準物理不受驚）。
4. **全文載體修復**——發現載入結果的 raw 面被 400 字元截斷，導致契約 sha
   只能釘在截斷面上。修復＝skill_view 的結果全文照寫 raw 面（其餘工具維持
   舊路逐 byte 不變，並有差分腿釘住）。
5. **金標準換算（RE-PIN）五腿**——逐一複核五條受影響語料的基準摘要，五捕
   公證零漂移，44 腿繼任表定稿（聚合暗態 `040c9591` → 亮旗後期待 `dc2e08dd`）。
6. **API 契約附錄**——OpenAPI 增兩張新臉的元件（純附加 +98 行），其中
   「skill_id 不得為必填」的修正讓檔案永不造假的行形法與 schema 一致；
   整檔 sentinel 重釘到 `bafec670…` 並配「宣告修正」臂。
7. **null 通道修復**——偏差列的契約 sha 在一個從未落地的尾窗理論上可為 null；
   修復＝推導側回退到該 run 最後一個有契約的視窗，並加六條迴歸腿；實測對
   既有語料零面變化（dormancy：修復在現行所有語料上不改一字）。
8. **翻旗執行包（Blade-A）**——把「顯示旗標翻 True」所需的一切（旗標列、
   九條測試腿極性、五條新基準）重導至最新基底、在 scratch 裡以**提交態協議**
   完整驗證兩遍＋回滾一遍；**主幹未套用，等 owner 批准**。

## §2 解決過的問題與手法（平實版）

| # | 問題（白話） | 手法（白話） | 證據錨點 |
|---|---|---|---|
| 1 | 系統看得見「做了什麼」，看不見「原本說好要做什麼」 | 從事件流裡認出 skill 載入這一動作本身，與是否註冊過方法論**完全脫鉤** | §6 群 A（六刀群交付報告） |
| 2 | 認出的那份契約「是哪一版」無法自證 | 把載入結果的**完整原文**存進 raw 層，並在 wire 上釘它的 sha256——任何人可對該檔案獨立重算比對 | 本報告 §3 招牌實拍：`267f1d60…f7e5` 三方對帳 |
| 3 | 加了 wire 鍵，舊的 44 條基準會不會被驚動 | 「計算照做、序列化看旗」雙軌：暗態下 wire 一個 byte 不多；換算另立五腿逐條複核＋公證 | §6 RE-PIN 行 |
| 4 | 新鍵形的 API schema 與「檔案欄位不能根出 skill id 時寧可缺席」的鐵律衝突 | 附錄 A 的必填清単修正為 declared/detected 兩欄，skill_id 保持可選；草案會紅的 7 條腿全數列舉後一次治好 | §6 契約附錄行 |
| 5 | 「契約缺席」被誤畫成「契約為空」的風險 | 缺席=鍵整個不出現（wire 與畫素兩層都是）：無載體時偏差區塊**零畫素**；有鍵無列才畫那句「No deviations observed.」 | §3 S 腿＋元件 law 註釋 |
| 6 | 重複載入同一 skill 會不會被去重壓扁 | 逐載入列：兩次載入=兩列（值可同、出處不同），合併律只住在偏差面（行身分辨識元），互不侵擾 | §3 招牌實拍兩列＋famC 四列 |
| 7 | 尾窗未落地時偏差列可能掛 null sha | 推導側回退到最後一個有契約的視窗；六條迴歸腿＋在亮旗態證明既有語料零面變化 | §6 null 通道修復行 |
| 8 | 翻旗會不會讓某條測試「假綠」 | 九條腿逐一改釘（極性 4＋缺席重釘 4＋雙面 1），先以「只翻旗不改釘」跑板列舉恰好 9 紅，逐條處置歸零 | §6 翻旗包行 |
| 9 | UI 走查器在新「預設收起」法下點不到軌道節點 | 屬走查器期待過期（walker drift），非行為迴歸：在走查器內補一步開匣動作並註明裁決出處 | §3.2 縫報告＋§6 gap-fill 行 |

## §3 Stage-4：在「已照亮」狀態下把整條鏈跑活（本刀的驗證）

方法：tip 上另開 scratch worktree，套用翻旗包的重導 diff（旗標 True＋九腿
re-key＋五枚新基準＋賬面兩檔，**全部不 commit**），以該碼起真 uvicorn、
走真 /ingest 門、以現行 web 原始碼重建 dist、以 playwright 走查與截圖。
主幹同場以三點斷言保持全暗。

### 3.1 全鏈招牌實拍（fresh-synthetic answered load）

一把**全新手寫的合成 SKILL.md**（1,332 bytes，從未出現在任何語料/登錄檔，
`docs/evidence/v011-acceptance/s4-synthetic-SKILL.md`）經 collector mapper
寫路徑 → POST /ingest 真門 → 同一 run 內**載入兩次、兩次都有答**（famC 式
雙載入形）。結果（32 腿全綠，兩支獨立跑契約/偏差面逐 byte 相等）：

- wire 面首次出現**真實的 `contract_sha256 = 267f1d60239e…ecddf7e5`**，
  且與「對該檔案 bytes 獨立執行 sha256sum」**完全相等**；400 字元截斷假說
  被否證（截斷面 sha `282029e8…` ≠ 全斷面 sha）。兩列值同、各自獨立成列
  （逐載入律，零壓扁）。
- `steps_status = not_observed`：未註冊契約沒有步驟抽取器，如實呈現顯示態，
  不造假。
- 偏差面**亮**：一條 Unverified 行，sources 兩窗皆攜非 null 契約 sha
  （L2 法在活體亮面上直接成立），行身合併律成立。
- 附錄 A schema 校驗：6 條契約列＋1 條偏差行對 shipped `contracts/`
  （Draft2020-12）零違規。
- UI：該 run 的 skill 區塊渲染兩列、sha 徽章 title 掛**完整 64-hex**；
  famC（無載體語料）同場渲染四列＋「Contract hash not provided」，
  偏差區塊**零畫素**——缺席以缺席畫。
- 暗態對照：同一份 store 複製後以主幹（旗標 False）程式碼重讀——
  `skill_contracts` 鍵整個消失，**其餘每一面逐 byte 相等**（純插入律在
  新語料上也成立，不只是金標準 dump）。

### 3.2 縫與處置（本刀發現的全部不規則）

1. **e2e_v0081 走查器在翻旗態崩在抽屜腿**——同指令碼對主幹暗態**同樣崩**
   （先於翻旗存在，非本版行為）：抽絲剝繭後定位＝「Legacy 軌道預設收起」
   那把 UI 小刀改了行為法（`sp-hero` 常駐掛載 `hidden`），舊走查器未跟上。
   **處置**：屬走查器期待漂移，非產品裂縫——在 gitignored house walker
   就地補一步「先開匣再走查」並註明裁決出處（`walker-fix-v0081-open-run.txt`），
   修後翻旗態 **30 腿 ALL GREEN**。產品碼零動、金標準零動。
2. **本刀探針自身的 WAL 陷阱**：直接複製活 server 的 .db 會漏 -wal 側車
   導致假性面差；加 `wal_checkpoint(TRUNCATE)` 後消。記錄在案免得後人踩。
3. 其餘全部一次綠：pytest e2e trio **78 passed + 1 skipped**（主屋基線同值）、
   契約面/重釘腿 **51 passed**、e2e_v5 **23 腿 ALL GREEN**、e2e_r5 **44 腿
   ALL GREEN**、三語料 ingest 200、famC/famA 金身不動。

### 3.3 與先前各段的接縫宣告

先前的「鏈條冒煙」用 door 端 `_raw_twins` 注入形（歷史臂）搭橋，並如實登記
「collector 寫路徑 → 偏差亮面」一跳在沙箱不可達（風險冊 D4）。本刀的招牌實拍
走的是 **collector mapper B1 寫路徑本體**（`map_hook → POST /ingest`），該
登記項就此在沙箱可達範圍內閉合；仍留給 host 的只剩「真實 Hermes writer 在
門另一側」一項，已寫進 §7 清單的 host 段。

## §4 已知限制（誠實清單，全部在冊，無一阻塞本版）

1. **覆蓋面對映未決（最大的一個）**：宣告步驟與實際任務之間的對映載體形態
   尚未拍板（三個候選只列舉未選）。當前 shipped 的完成度判語因此只認
   run 終態一形；賬板上那條**唯一的 strict xfail** 就是這個洞的路標——
   它紅著才誠實。
2. **宣告段只到 dataset 粒度**：`[skill]` 宣告能以資料集為單位生效，run 級
   細分被載體問題阻塞，未做。
3. **CJK 真實語料仍薄**：解析器的中文宣告詞集是閉集，四型殘差如實登記
   （字首位漏配、部分詞形不在集內、區塊遮蔽形、日文為前瞻臂）。
4. **跨 runtime 載體 UNVERIFIED**：Hermes 之外的 runtime 會不會以同樣形狀
   送 skill 載入，目前只有宣告臂被證明；事實臂待真實第二 runtime 語料。
5. **SDD 家族「認識但沉默」**：六個真實 superpowers skill 裡五個的步驟住在
   圍欄/清單形，現行抽取器如實返回零宣告步驟——在文件格式裁決前，
   該家族的步驟面就是安靜的。
6. **Kanban 方法論臉**：profile 已註冊但**未上屏**（registered-not-surfaced），
   專屬看板 UI 與 SSE 實時重繪是 Phase-2，等真實本機 board 資料與五項設計
   裁決。
7. **偏差回退律的時間方向**：null 修復採「回看最後一個有契約的窗」——對
   未來的新載體形（多契約交錯流）這是**前瞻性定律**，語料尚未覆蓋那種形。
8. **金標準的 sha 面**：44 條基準語料按構造從不出 skill 載入結果，所以
   帶真 sha 的 wire 形不在日常金標準守護圈內——由本刀的活體招牌實拍＋腿二探針
   補位；若要讓金標準守全表面，需要一個帶 sha 的基準腿（v0.1 前的賬）。
9. **衛生項**：`web/tsconfig.tsbuildinfo` 未入 gitignore（隨任一 docs 刀收）。

## §5 殘留風險

1. **翻旗刀未套用**（狀態=等批）：套用日基底若已前進，執行包自含重驗指令
   （§7 步驟 1 附帶的五釘復_hit 條件即門禁）。
2. **翻旗與 null 修復的順序**：先落 null 修復再翻旗（已按此序：修復在
   tip 上、翻旗在其後）——若未來有人插刀改了視窗選取，須重跑本刀 §3 的
   活體 L2 腿。
3. **走查器與 UI 行為法的漂移面**：本版內已見一次（預設收起）；凡改
   可觀察性 affordance 的刀，須同場跑三個 house e2e 走查器。
4. **展示環境的 skip 面**：本板全跑 0 skip，同血其他刀的 capture 報 3 條
   環境性 skip（playwright/真語料/容量條件釘）——判「零流失」一律以
   nameset 1566 的 diff 為準，不以 P 數為準。
5. **host 驗證債**：Docker/GX10 段自 v0.0.3.2 起累計十一段 NOT RUN，
   全等 Roy 本機執行（§7 步驟 6）。

## §6 證據錨點

| 面 | 錨點（值即斷言） |
|---|---|
| 基底 | `v0.0.10` tip `43b1411`；本刀前序：契約附錄執行 `9299108`、null 修復 `c6e76a8`＋`f461bf8` |
| 板（暗態主幹） | **1565 passed + 1 xfailed, 0 failed**（本盤 133s 實跑），nameset **1566**；血統內其他刀的 capture 報 1562+3S+1X——3 條為環境條件 skip（playwright/400MB scratch guard skipif），零流失判準以 nameset-diff 為準 |
| 金標準（暗態） | 44/44 聚合 `040c9591ea148d9d…`（CURRENT 釘，本刀復跑命中） |
| 金標準（亮態期待） | 五釘 `578d9d33 / bf163778 / 84577cb0 / 59bdf4f6 / 70129682`，聚合 `dc2e08dd4b91…`（scratch 已四次獨立命中） |
| API 契約 | `contracts/argus.openapi.yaml` == `bafec6703dae…f2c2447a`（本刀零 byte 動） |
| 翻旗包 | `docs/superpowers/plans/2026-12-09-bladeA-execution-package.md` ＋ `docs/evidence/v011-bladeA/`（7 檔 diff 重導、九紅列舉、兩態板、回滾實跑） |
| 本刀鏈驗 | `docs/evidence/v011-acceptance/`（`s4_chain_under_flip.py` 32 腿 ×2、`money_run.wire.json`、`famc_lit.wire.json`、五張 PNG、三走查器日誌、`walker-fix-v0081-open-run.txt`） |
| 招牌實拍 sha | `s4-synthetic-SKILL.md` 的 sha256sum == wire `contract_sha256` == UI 徽章 title == `267f1d60239e488e…ecddf7e5` |
| 換算五腿 | `docs/superpowers/plans/2026-12-09-repin-leg1..5.md` ＋ `docs/evidence/v011-repin/`（五捕公證 manifest == `7a6934da…`） |
| 偏差/契約兩臉的形 | 附錄 A 元件 `SkillContractEntry`/`DeviationEntry`/`DeviationSource`（required 修正 baked-in） |

## §7 RELEASE CHECKLIST（批准後照此單跑，一步一閘，可逐字執行）

> 約定：以下所有命令在 repo 根執行；「閘」= 比對期望輸出，**任一不符即停**
> （HALT LAW），回報現場不自行調釘。scratch ≠ 授權；每一步都產生可複核的
> 命令輸出。

1. **套用翻旗包**（唯一產品程式碼步）：
   ```
   git rev-parse HEAD                    # 期待 43b1411 或其後已核 docs commit
   git apply --check docs/evidence/v011-bladeA/flip-diff-at-tip.txt   # 期待 exit 0 無輸出
   git apply docs/evidence/v011-bladeA/flip-diff-at-tip.txt
   sed -n 112p argus/skill_def.py        # 期待 SKILL_CONTRACTS_WIRE = True
   sha256sum contracts/argus.openapi.yaml # 期待 bafec6703dae…f2c2447a（Blade-A 零 openapi byte）
   ```
   若基底已前進：先在執行包 §2 矩陣重跑一遍再往下（該包自含重驗指令）。
2. **翻旗態全閘**（pre-commit）：
   ```
   TMPDIR=<ws> SQLITE_TMPDIR=<ws> python3 -m pytest tests -q
   # 期待 1562 passed + 3 skipped + 1 xfailed, 0 failed；nameset diff == 空
   python3 docs/evidence/v010-m2/golden_wire.py --root . --out <dir>
   # 期待 GOLDEN-SHA256 dc2e08dd4b916ba9… 且五釘對 docs/evidence/v011-repin/golden/manifest.json byte-hit
   ```
3. **單一 commit（翻旗）**：作者 `Roy <roych.shao@gmail.com>` ＋ trailer
   `Co-authored-by: Hermes Agent <noreply@nousresearch.com>`；message 引裁決鏈
   （原子計劃批准 → 契約附錄已執行 @9299108 → null 修復已落地 @c6e76a8 →
   五腿 5/5 REVIEW PASSED）。
4. **committed-state 復跑（強制，e407745 教訓）**：再跑一次全板＋金標準，
   期待與步驟 2 同值；回滾預案＝單一 `git revert` 該 commit → 三值全回
   （旗 False、賬面檔消失、板回 `040c9591`）。
5. **release trio 版本字串（0.0.10.1 → 0.0.11，同 commit 群）**：
   ```
   # 三處各一行：
   argus/backend/query.py:183        RELEASE_VERSION = "0.0.11"
   argus/backend/app.py:91           version="0.0.11"
   tests/test_backend_api.py:327     assert info["version"] == "0.0.11"
   # 然後（app.py 定稿後）重算：
   sha256sum argus/backend/app.py    # 寫入 tests/test_extensibility_fake_runtime.py 的 APP_BASE_SHA256
   python3 -m pytest tests/test_storage_migration_v006.py -q   # 期待零紅（紅=忘了重釘）
   ```
6. **文件三件套**：
   - `CHANGELOG.md` 頂部新增 `## v0.0.11` 節（繁中；列出：契約可觀察度
     定位、schema 法檔案、六刀群、全文載體修復、換算五腿＋繼任表、
     API 附錄（`bafec670…` 重釘）、null 通道修復、翻旗（`dc2e08dd…`
     聚合）；盤上數字 1566/32 腿招牌實拍）；
   - `README.md` 新增 EN feature 段（skill-contract observability）；
   - `docker/CHECKLIST.md` 追加 `## v0.0.11 後續驗證清單（產出未執行 — Docker/GX10 NOT RUN by directive）`
     段：host 項含 docker build/up、GX10 走查、**真實 Hermes collector 的
     live skill-載入全鏈一跳**（風險 §3.3 留白項）、舊十段照列 NOT RUN。
7. **ROADMAP/賬本 register-drift 修正列**（風險 D2 的清償）：
   - `docs/ROADMAP.md:38`「現行無待批主軸」段 → 更新為 v0.0.11 待批態；
   - `docs/ROADMAP.md:343` v0.0.11 節標題「未開工」→ 改「實作完成待批」並
     以定位校正說明取代原 Kanban 定義的適用範圍（Kanban 臉移列 Phase-2）；
   - v0.0.11 ledger 補上報告尾行（與並行 append 衝突時兩側都保留）。
8. **最終全閘（批准前交付態）**：板（含翻旗 commit 後）＋vitest/tsc/build＋
   三走查器（含本刀修過的 v0081）＋sym 14＋本報告 §3 鏈驗指令碼重跑（期待
   ALL GREEN 32 腿）——全綠才送批。
9. **批准後（owner 動作 + controller 落地）**：
   ```
   git -c user.name="Roy" -c user.email="roych.shao@gmail.com" \
       tag -a v0.0.11 <tip> -m "Argus v0.0.11 — skill-contract observability; Roy approved 12/XX"
   ```
   ROADMAP 節標 ✅＋tag 位；CHANGELOG 標「親批交付」；CHECKLIST 照實累計
   NOT RUN。**不 merge master**（master＝v0.0.3 後的Legacy 站點，釋出以
   branch＋tag 為形）。

## §8 交付判定

- 鏈在「已照亮」狀態下**活著**：載入→識別→觀察→偏差→wire→UI 六跳在本刀
  一次跑通，且以獨立可重算的 sha 錨定（§3.1）。
- 暗態契約**未被違反**：主幹旗 False、金標準聚合不變、openapi 未被本刀
  動過一個 byte。
- 縫有一道（走查器漂移），已按法修復並註明出處；產品程式碼本刀零動。
- 待 owner：翻旗包套用批准（§7 步驟 1–4）＋批准/tag。

*本報告與 §3 證據同 commit；繁中 PDF 版＝`artifacts/argus-delivery/argus-v0011-acceptance-report.pdf`。*
