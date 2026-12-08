# Argus v0.0.11 — Z-C CJK 分類器修正案（design knife，2026-12-08）

> 觸發：A1p 探針裁決 `CJK: counterexample found → Z-C required`（commit
> `d84b62d`，`docs/evidence/v011-migration/impl/cjk_probe_output.txt`）。
> 本刀＝實作計劃 §4 有條件刀 **Z-C**（LIMIT-3 失敗形態之正身）。
> 性質＝**設計級**（分類器代碼尚未存在——A2 依本檔實裝）；零代碼、
> 零 contracts/ 觸、零對既有 plans/ 檔之修改（僅本檔＋證據目錄＋
> ledger 附行）。

## §0 缺陷陳述（FACT，全引 A1p 實跑）

REV5 §3.2 匹配律 CJK 臂「連字 substring」產生四反例（誤 (i)＝把非程序
清單宣告成 steps，正是 F-E 要治的病）：

| # | 標題 | 誤發 entry | 位置 | 語意 |
|---|---|---|---|---|
| CE1 | `## 程序設計準則` | IN 程序 | run 前綴 | programming guidelines |
| CE2 | `## 惡性循環成因說明` | IN 循環 | run 中段 | vicious-cycle explanation |
| CE3 | `## 工作流程圖` | IN 流程 | run 中段 | flowchart（圖例） |
| CE4 | `## 安装程序` | IN 程序（共用字形） | run 後綴 | installer（成品名詞） |

＋兩條已登記歧義（F4 `安裝步驟（配置）`／F5 `Steps (configuration)`：
OUT 詞在括號定語內，REV5 R2 文字限定「同 hit on H_core」→ 規則文字判
(i)、owner 信號衝突律意圖 (ii)）＋簡體字面漏集合但安全落 candidates
（G1–G3，LIMIT-3 註記）。真陽性複合形必須維持 (i)：P1 安裝步驟、
P2 教學循環＋定語、P3 掃描流程（後綴位置的 IN 詞＝複合名詞中心詞）。

關鍵幾何：**中心詞律（endocentric law）**——中文複合名詞的語意中心在
**末位**；「安裝+步驟」（步驟為中心＝程序性）對「程序+設計準則／工作
流程+圖」（IN 詞非中心＝非程序性）。CE1–CE3 全是非中心位置（前綴／
中段），唯一的後綴位置反例 CE4 屬**同形詞詞彙化**（程序＝procedure 亦
＝program），中心詞律無法機械辨識，需封閉屏蔽集（§1 BLOCK）。

## §1 修正案匹配律全文（R0..R5'；取代 REV5 §3.2 CJK 臂，Latin 臂零動）

```
R0 結構前置（不變，逐字沿用 REV5）：候選＝編號條目 ≥2、行首 ^\d+[.)]、
   fence 外、直接宿主 H2/H3。
R1 （結構）不滿足 R0 → 非候選，不進分類。（不變）

匹配律（Z-C 修正）：
  Latin 條目 → 詞元全等（大小寫折疊）／詞組＝連續詞元序列全等；永不
    子串。——**逐字沿用 REV5，本修正案零觸碰**。
  CJK 條目 → **邊錨匹配（edge-anchored）**於 H_test 文本的最大 CJK 連串
    （run ＝ [\u4e00-\u9fff]+ 極大連續段；run 邊界＝CJK 的機械詞界：
    非 CJK 字元——空白、拉丁、數字、全形標點——皆定界）：
      IN 條目 w 命中 ⇔ ∃ run r：r == w（獨立詞形）或 r 以 w 結尾
        （**中心詞後綴錨**）。前綴／中段**永不命中**——此律一刀殺死
        CE1（前綴）、CE2/CE3（中段）。
      OUT／Q 條目 w 命中 ⇔ ∃ run r：r == w 或 r 以 w 開頭 或以 w 結尾
        （兩端邊錨；中段永不）。前綴錨保留 W5 `日誌輪轉機制`→(iii) 之
        owner OUT 意圖（主題名詞前置律）；誤傷風險由 R2' 衝突律兜底
        （W6/W7 腿）。
      BLOCK 條目 b 命中 ⇔ ∃ run r：r == b（**僅全等**，見下）。
  BLOCK ＝第四封閉集「成品名詞集」（Z-C 新增；加詞＝契約事件，紀律同
    IN/OUT/Q）：末位語素為 IN 詞、整體卻是成品名詞的詞彙化複合詞——
    初始列 {安裝程序/安装程序, 驅動程序/驱动程序, 執行程序/执行程序}。
    BLOCK 命中 → 廢止該標題之 IN 命中（CE4 及其中式雙生腿由此修正；
    真程序性清單永不以「安装程序」為整 run 標題，廢止無誤傷面）。
  雙字面律（Z-C③裁決，見 §3）：每條 CJK 條目以**繁＋簡兩個字面**
    明文列入封閉集；分類器執行期**零正規化器**（無 NFKC、無 opencc）。

H_core／H_qual 拆分律不變（括號定語剝除；全形括號同形括號皆定界）。

R2' IN 命中於 H_core ∧ OUT 命中於 **H_core ∪ H_qual（標題全文）** →
    class (ii)【衝突律擴至定語域——歧義①之機械裁決，§2】。
R3' OUT 命中 ∧ ¬IN(H_core) → class (iii)。
R4' IN(H_core)-only ∧ (Q 命中於標題全文 → class (ii)；否則 class (i))。
R5' 兩集皆 miss → class (ii)（誠實不確定；不確定永不入 steps——不變）。
彙總律不變：(i) 恰一→established；(i) ≥2→not_established＋全候選永不
    串接；(i)=0∧(ii)≥1→not_established＋candidates[]。
```

## §2 兩條歧義之機械裁決（mandate ②）

1. **定語域衝突律**：OUT 詞出現在括號定語（H_qual）內時＝與 H_core 的
   IN 命中同等的信號衝突 → (ii)。理據：REV5 已承認定語域信號有效——
   Q 詞在 H_qual 足以攔截 class (i)（R4-Q 腿 C7/F1）；同一對稱性下
   OUT 詞在 H_qual 不得被剝除後失音。F4 `安裝步驟（配置）`→ **(ii)**。
2. **跨文字種雙生律（文字種不變律）**：任何標題與其 opencc s2t/t2s 雙生
   必得**相同 class**。F5 `Steps (configuration)` 與 F4 同判 → **(ii)**
   （R2' 對 Latin 同碼路徑：OUT 全域測試）。此律由探針 (c) 節 26 條
   雙生腿實跑驗證，全綠。

### G1/G3 期望值 re-pin（歧義裁決之結果，非回歸）

| 腿 | A1p（繁字面集） | Z-C（雙字面） | 理據 |
|---|---|---|---|
| G1 `安装步骤` | (ii)（字面漏，candidates 安全） | **(i)** | 簡繁雙生 安裝步驟＝公認真程序 (i)；不變律強制同判 |
| G2 `循环依赖检查` | (ii) | (ii) 不變 | 循環 在 run 前綴 → 邊錨永不中 |
| G3 `版本记录` | (ii)（OUT 字面漏） | **(iii)** | 繁雙生 版本記錄 走 OUT 全等 → (iii)；排除域詞在兩文字種一致生效 |

re-pin 只朝「與繁字面同判」方向移動——即 LIMIT-3 註記所擔心的
"lands safe in candidates" 從消極安全升級為正確判定。

## §3 簡繁裁決：雙字面 vs 正規化器（mandate ③）

| 方案 | 機制 | 評估 |
|---|---|---|
| **A 雙字面封閉集（採納）** | IN/OUT/Q/BLOCK 每詞明文列繁簡兩形（共 25+15 詞形）；分類器零依賴 | 閉集紀律原樣（加詞＝契約事件）；lint 可機械查「每詞兩形俱在」（探針 (H) 節以 opencc 離線審計映射手工維護之pair表，t2s 逐詞核對——本刀實跑即抓到 設定 之簡形正體為 設定（非 設置）與 手順↔手顺 兩處人錯）；零執行期新依賴 |
| B 正規化步驟（否決） | 匹配前 NFKC＋opencc t2s | 新執行期依賴＋非閉轉換表（詞級 vs 字級轉換分歧，見 設置/设置 案）＋轉換即丟字面證據鏈；與「封閉機械律」家族相悖 |

裁決＝**A**。opencc 僅住證據刀（本探針）作離線雙生派生與 pair 表審計，
永不進產品路徑。

## §4 試跑表（mandate ①：每個候選律對全語料重跑，破任何 Latin 腿＝否決）

語料＝49 條計分腿（Latin 13 ＋ real 12 實掃 ＋ CE/W 8 ＋ P 4 ＋ BLOCK 3
＋ M 4 ＋ F 5 ＋ G 3）；探針 (T) 節實跑轉錄：

| variant | 規則 | PASS/49 | 失敗腿 → 裁決 |
|---|---|---|---|
| V0 | REV5 逐字（CJK substring） | 37/49 | W1–W4＋W4t＋B1–B3 誤 (i)、F4/F5 (i)≠(ii)、G1/G3 期望 re-pin 未達 → 現行法，即被修正之缺陷本身 |
| V1 | 僅 run 全等（naive「full-equality」） | 36/49 | 破 P1/P2/P3/掃描流程/教學循環 等真陽性→(ii)、W5→(ii)、G1 誤判——**否決**（中心詞複合形全滅，比缺陷更糟） |
| V2 | 邊錨（IN 後綴／OUT 兩端），繁字面，無 BLOCK／雙字面／定語域 | 40/49 | **W4/W4t/B1–B3 仍誤 (i)**（同形詞詞彙化幾何無解）＋F4/F5/G1/G3 → 不足 |
| V3 | V2 ＋ BLOCK ＋ 雙字面 | 47/49 | 僅剩 F4/F5（定語域歧義）→ 差一步 |
| **V4** | V3 ＋ R2' 定語域衝突律 | **49/49** | **採納**。Latin 13 腿五版皆零破（臂代碼恆等） |

採納律之全探針計分（含 26 雙生腿＋2 審計腿）＝**80/80 全綠，exit 0**，
裁決行 `CJK: ALL GREEN (Z-C V4 amendment)`。

## §5 正負控制矩陣（更新版，8 具名＋4 反例＋雙生＋BLOCK＋re-pin；探針逐腿釘值）

| 控制 | class | 法源（ amended） |
|---|---|---|
| `## Steps` | (i) R4' clean | Latin 臂不動 |
| `## Stepsize` / `## Preprocessing` | (ii) R5' | 詞界律不動——**Latin 13 腿全數原值綠（§4 表 V4 行，零回歸證明）** |
| `## Changelog` / `## Configuration` | (iii) R3' | 同前 |
| `## Workflow Configuration` / `## Process Changes` | (ii) R2' | 同前 |
| `## Steps (sample output)` | (ii) R4'-Q | Q 全域攔截不動 |
| `## Procedure` / `## 教學循環（定語）` | (i) R4' | 後者改走 run 全等→中心詞**後綴錨**路（循環＝末位中心詞）——同果換法源 |
| CE1 `程序設計準則` / CE2 `惡性循環成因說明` / CE3 `工作流程圖` | **(ii)** R5' | 前綴/中段永不中——邊錨律 |
| CE4 `安装程序`（＋繁雙生 `安裝程序`） | **(ii)** R5' | BLOCK 全等廢止 IN |
| P1 `安裝步驟` / P3 `掃描流程` / `流程` | (i) R4' | 中心詞後綴錨／獨立全等 |
| W5 `日誌輪轉機制` | (iii) R3' | OUT 前綴邊錨（原 substring 判定經邊錨化後**同值保留**） |
| F4 `安裝步驟（配置）` ＝ F5 `Steps (configuration)` | **(ii)** R2' | 定語域衝突律（歧義①②裁決，雙生同判） |
| B1–B3 `驱动程序`/`驅動程序`/`執行程序` | (ii) | BLOCK |
| G1 `安装步骤` (i)／G2 `循环依赖检查` (ii)／G3 `版本记录` (iii) | re-pin §2 | 文字種不變律 |
| 真語料 12 腿（live R0 掃） | 4×(i) body-verified／8×(ii) | 與 A1p 同值，零誤傷零新增 (iii) |
| 雙生 26 腿 | 各自母腿同值 | (c) 節實跑 |

## §6 取代地圖（supersession map——本修正案只蓋 REV5 §3.2 CJK 分支行）

| REV5 原文位置 | 狀態 |
|---|---|
| §3.2 匹配律「Latin 條目」段（永不子串） | **沿用，零觸** |
| §3.2 匹配律「CJK 條目 → 連字 substring…不對稱性如實聲明」段 | **SUPERSEDED** by 本檔 §1 邊錨律（A1p 已證其反例； substring 二字退場） |
| §3.2 R2「同 hit on H_core」限定 | **SUPERSEDED** by 本檔 R2'（定語域衝突律）；IN∧OUT→(ii) 之主旨與先發制人撤除**不變** |
| §3.2 R3／R4／R5、彙總律、H_core/H_qual 拆分、Q 全域（REV5 已擴） | 沿用（R3' 僅指 OUT 新匹配法） |
| §3.3 表 `教學循環` 行「(CJK substring 路)」法源註 | 改註＝中心詞後綴錨路（判定值 (i) 不變） |
| §3.4 探針輸出（Latin 13） | 逐值沿用，V4 重跑全綠（本刀 (0) 節） |
| 三封閉集 IN/OUT/Q 詞表 | 詞**零增刪**；每詞加明文簡體雙生形（§3 方案 A）＋新第四封閉集 BLOCK（初始 3 詞 6 形） |

## §7 給 A2 的實裝註記（本刀不寫碼）

- 落地件＝本檔 §1 全文轉錄：`hit()` CJK 臂換邊錨＋BLOCK 廢止；
  IN/OUT/Q/BLOCK 四表雙字面常數（探針檔頂即參考實作）；
  `classify()` 之 OUT 測試域改標題全文。Latin 臂與拆分律逐字不動。
- A2 驗收措辭（LIMIT-3）：仍禁宣稱 fully verified——Z-C 之後合規措辭
  ＝「Latin word-boundary corpus verified; CJK corpus verified at
  design-level by Z-C edge-anchor probe (re-runnable, all-green)」。
  產品代碼腿由 A2 自身的探針移植腿（TC-18 擴至本檔 §5 全矩陣）接手。
- 探針規則與期望同檔共生——改詞集（含 BLOCK）不破矩陣即紅（閉集 lint
  照 plan §A2 紀律）。

## §8 殘留與已知邊界（如實登記）

1. 中心詞後綴錨之已知漏判向（安全向）：`## 流程優化原則` 型（IN 詞居
   前綴之真程序標題）落 (ii) candidates——誠實不確定，不入 steps，
   與「不確定永不入 steps」律一致；修復需分詞＝超出閉集紀律，不追。
2. 設置/设置（OUT 候選詞）不在現行任何封閉集——雙生補詞屬未來契約
   事件，本刀零偷渡（(H) 節審計腿即因此抓正過 pair 表手誤）。
3. BLOCK 採納偏保守（寧漏宣告不誤宣告）：`執行程序` 之程序性讀法
   （「執行此程序」）被屏蔽為 (ii)——若真實語料出現該讀法之 R0 候選，
   移除對應詞＝契約事件。
4. 日文臂 `手順→手顺` 依 opencc 字圖對應入集；本語料無該族 R0 候選，
   純前瞻性雙生完備。

產物＝本檔＋`docs/evidence/v011-zc/`（zc_probe.py、zc_probe_output.txt：
80/80、trial 表 V0..V4、裁決行 `CJK: ALL GREEN (Z-C V4 amendment)`、
exit 0）。
