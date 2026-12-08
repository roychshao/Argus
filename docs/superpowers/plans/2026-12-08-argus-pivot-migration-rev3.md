# Argus v0.0.11 — PIVOT 遷移設計刀 REV3（DESIGN ONLY，2026-12-08）

> **取代指針（2026-12-08 owner REV4 簡令）**：本檔之 §1（DONE_OK／
> success-only 措辭與 §1.2 表 b 行）、§2.2/§2.3（UNATTR/FAILATTR 坐標）、
> §4.2 表第 4 行＋§4.3 s2 列（全域 OBS 濾網讀法）、§4.4 DECIDE_absence、
> §5.2/§5.3（Notes×Changelog 不一致）、§7 TC-14/15/17/19、§8.1-1 X7、
> §9 之 `window` 單值欄 — 由 `2026-12-08-argus-pivot-migration-rev4.md`
> 取代；本檔其餘章節仍為有效前提（詳見 rev4 §0.1 取代清單）。

Status：**遷移設計修訂刀 #3**。owner 12/08 對 REV2（`2026-12-08-argus-
pivot-migration-rev2.md`，tip `7be9d69`）發六項強制簡令（F-A..F-F），本刀
逐項成文，每項附 **BEFORE/AFTER 判定表**（owner 指定交付形）。依本倉
house 慣例以新檔就地取代 REV2 指定段落；本刀另依 owner 簡令明載之
house pattern，於 **REV2 檔首加一行取代指针**（REV2 本檔其餘零觸——此為
「舊檔原封」原則在本次簡令下的唯一例外，pointer-only）。**取代清單**見
§0.1。REV2 其餘章節與 BASE、rev1、E-1 rev3 全部為本檔**有效前提，零觸
碰**。零代碼、零 contract/OpenAPI/web 套用、零 register 觸碰（git diff 全
docs：本檔＋REV2 一行指针＋`docs/evidence/v011-migration/rev3/`）。標記
紀律：**FACT**＝本盤 file:line 或實跑探針（`docs/evidence/v011-
migration/rev3/probes.txt`，P-S1..P-S6，續 BASE P1-P6、REV2 P-R1..R6 之
序）；**PROPOSAL**＝建議待 owner 裁；**UNVERIFIED**＝本沙箱不可達。輸入：
①REV2 全文；②BASE 全文；③E-1 rev3 語法（⊑ 全序、視窗律、關聯鍵）；
④定位研究書；⑤owner F-A..F-F 簡令逐字（本檔各節首行大意）。

基線（本刀新規實跑 @ tip `7be9d69`，P-S1）：golden **44/44**，aggregate
`040c9591ea14…`（與 rev2/rev3 基線同值＝零漂移實證）、對稱套件 **14
passed**、全盤 **1235 passed + 1 skipped**。

## 0. 結論先行

### 0.1 取代清單（supersession map）

| REV2 處 | REV3 取代 | 本檔 |
|---|---|---|
| §1.1 `DONE` 謂詞行（`run_status∈{done,failed}` 摺疊） | **作廢重定義**：`DONE_OK`（success-only）＋`ENDED`（完結但不合格）二分解 | §1 |
| §1.2 DECIDE [G3]（Missing 守衛） | 重寫（DONE→DONE_OK，新增 [G3-f] 失敗完結支） | §1 |
| §1.2 DECIDE [G6]（Unverified 守衛） | 重寫：加 FAIL-occurrence 與 unattributable 兩個**排除子** | §2 |
| §1.1 `FLOW` 謂詞行（全域 ∃OBS） | **作廢重定義**：`FLOW_W`（窗內量詞，跨窗不為證） | §4 |
| §1.5 交叉核對表 Missing/Skipped×全部列 | 依 §1/§4 重推（新增 G3-f/G2-W 互斥臂） | §1.5、§4.4 |
| §3.2「sha 漂移→以 L2 全文重解析為準」＋§3.3 末行（新載入覆寫全 run 契約） | **作廢**：per-load 綁定——窗 W_k 只以 sha(L_k) 契約求值，永不回溯 | §3 |
| §3.1 粒度表 Dataset-declared 行（及其「不得用於」欄） | 保留並**加列**：Run-declared(foreign runtime) 行；兩行互不升格律成文 | §6 |
| §4.2 規則 2（「任一 H2 下有序清單＝步驟；標題詞表不入判據」）與規則 4 | **作廢重寫**：封閉詞表 heading-gate ＋ `steps: not_established` 誠實面＋多候選如實呈 | §5 |
| §10 TC-2/TC-5n/TC-9 中涉 DONE/FLOW/sha 之斷言欄 | 按本檔 §1-§4 改讀；矩陣加 TC-14..TC-19 | §7 |
| §11 未決問題三條 | 前兩條**改列常態裁決**（連同 kanban、定位句共四條 standing rulings）；粒度問改標 non-blocking | §8 |

REV2 §2（四態放置裁決）、§1.3/§1.4、§3.2 視窗定義本體、§4.1、§5、§6、
§7、§8、§9 全部原樣有效。E-1 rev3 ⊑/L-T1..T3 律原樣引用為前提。

### 0.2 逐項判定速覽

| 項 | 判定 | 一句話 |
|---|---|---|
| F-A | **矛盾屬實，修復成文** | rev2 的 DONE 把 `failed` 帶進 Missing 守衛，違 BASE M2「failed/interrupted 永不判 Missing」——改為 success-only `DONE_OK`；失敗 run 的誠實降級面＝觀察全留、缺席型偏差閉嘴（not_observed＋註記） |
| F-B | **衝突屬實，排除子成文** | [G6] 的 ¬VPASS 會把 S4（FAIL 答覆）與不可歸屬 occurrence 收進 deviations[]，違本檔 §2.2 自家裁決——加兩個排除謂詞，發火域恰收斂為 S2∨S3 |
| F-C | **回溯評審廢止** | 每次載入自帶 sha(L)，窗 W_k 只按 sha(L_k) 契約求值；「以最後載入全文重解析為準」作廢；mid-run 改版走查例兩窗兩契約各掛版號 |
| F-D | **FLOW 加窗量詞** | 「流過步驟 k」只認同窗內證據；缺席型判定加全域存在濾網；交錯雙執行負控制零互借 |
| F-E | **解析器邊界重劃** | 編號清單≠預設步驟：封閉雙語 heading 詞表把關（兩隻真 skill 實形驗證）；歧義/多候選→`steps: not_established` 如實呈，parser 不猜 |
| F-F | **宣告面互不升格** | dataset-declared 永不產 run 級偵測身分；foreign runtime 之 run-declared 永不住 Detected/Verified——兩條否定律＋superpowers-corpus 例面 |

---

## §1 [F-A] Missing×DONE：完結限縮為 success-only（矛盾修復）

> owner F-A 逐字要點：REV2 文字把 Missing 判定系於一個**與 BASE M2 律相
> 矛盾**的「DONE」完結條件——failed/interrupted 之完結**必須不得**產生
> Missing（崩在 skill 中途的 run，其未執行步驟是「還沒輪到」不是
> 「跳過」的證據）；完結狀態限定詞對 Missing 必須 **success-only**；並
> 重新推導失敗 run 的處置＝觀察保留、偏差抑制，如實聲明降級面；補負控
> 制語料（run 崩/中斷於部分步驟後→Missing 零列）；與 §17 rework/interrupted
> 語義交叉核對（那邊已分類 interrupted——不得雙標）。

### 1.1 矛盾位置（FACT，P-S2）

REV2 §1.1 `DONE` ＝「`run_status∈{done,failed}` 摺疊 ∨ landed ledger
行」，其 [G3] 行以此發 Missing。BASE §C.2 M2 逐字：**「failed/interrupted
run 永不判 Missing」**，成立條件只收 `run_status == done`（加完成證據）
∪ landed `Task N: complete`。REV2 摺疊Arm（歷史臂把 interrupted 折成
failed，hermes.py:105）誤把**投影層值域**當成**法理層完結**——引用「M2
律照用」而實裝了 M2 明拒的支。此為文字級矛盾，兩檔必居其一。

### 1.2 BEFORE / AFTER 判定表（step 列 ¬OBS 支）

| # | 情境（¬OBS(S) ∧ DET(S) ∧ SCAN ∧ S 未在任何窗被觀察） | BEFORE（rev2 [G2]/[G3]） | AFTER（本刀 [G2′]/[G3′]/[G3-f]） | 根據 |
|---|---|---|---|---|
| a | run 最新 `run_status == done` ∧ 有正面完成證據（hermes.py:19-22, 466-470）∧ ¬FLOW_W 全窗 | **Missing** | **Missing**（不變，[G3′]） | M2 done 支原樣 |
| b | landed `Task N: complete` 行經 §15 歸屬涵蓋 S，run_status 卻為 failed | **Missing** | **Missing**（[G3′] ledger 支）——S 的完成被**正面宣告** | M2 ledger 支照用 |
| c | run 最新 `run_status == failed`（crash/graceful 不分）**且無 b 之 ledger 涵蓋** | **Missing**（[G3] 以 DONE⊇failed 發火） | **無列**＝`not_observed`＋「run 未見**成功**完結」註記（[G3-f] 顯示支） | M2 逐字「failed…永不判 Missing」 |
| d | run 最新 `run_status == interrupted / timed_out`（live 臂原生值） | **Missing** | 同 c：**無列**＋同註記 | M2；§11 :217-221「interrupted 不是完成」 |
| e | 無任何 run_status 事件（run 仍在跑/未見完結） | 無列（DONE 缺支） | 無列（不變）——「未觀察到完結」非負面判定 | §11 措辭律 :222-224 |
| f | 同 a-d 情境但某窗內 ∃ FLOW_W(S)（後序步驟被觀察） | Skipped | **Skipped**（不變，[G2′]，窗量詞見 §4） | Skipped 不需完結條件：FLOW 是**正面**證據，與「崩潰≠跳過」不相犯 |

### 1.3 失敗 run 的重新推導（降級面如實聲明）

`DONE` 一拆為二（取代 REV2 §1.1 行）：

| 謂詞 | 定義 | 載體 |
|---|---|---|
| `ENDED` | run 有**任一**終態事件（done/failed/interrupted/timed_out；歷史臂經 :105 摺疊） | `run_status` 事件；摺疊法 `runtimes/hermes.py:94-105` |
| `DONE_OK` | `ENDED ∧`（最新終態投影 == done ∧ 正面完成證據 `:466-470`）∨（landed `Task N: complete` 經 §15 歸屬涵蓋斷言列） | 同 REV2 減去 failed 支 |

**降級面（本刀明說，非掩蓋）**：failed/interrupted run 上，
- **保留**：一切正向觀察——步驟 OBS 面、產物 roll-up、驗證平面四態
  （S1..S4 判據全不需完結）、Out of Order（雙端 OBS 即在）、Modified
  （CC 需正向衝突證據即在）、Skipped（FLOW 正向證據即在，[G2′]）；
- **抑制**：僅 Missing 一型——它獨需要的「完結宣告涵蓋 S」不存在；未
  執行步驟在此語料下**法律上不可判**（可能還沒輪到），強發列即違反
  「偏離必須有載體」。
- 誠實代價：崩潰 run 中「崩潰點之後必然不會執行」的步驟也不發 Missing
  ——這是 M2 的**刻意取捨**（不可分辨 crash 位置與還沒輪到：`seq` 無
  「執行器計畫」載體），以 not_observed＋註記呈現，非藏。

### 1.4 與 §17 / interrupted 既有語義的交叉核對（無雙標證明）

| 平面 | 既有法 | 與本刀一致性 |
|---|---|---|
| rework §17 lane 3 resolution | 「sequence 之 **LAST ANSWERED** outcome」；key ABSENT＝never answered；禁「查無→負面」推論 | 同款沉默不判律——[G3-f] 用「無合格完結⇒不判」逐字同構 |
| phase 摺疊（§11 :217-221） | interrupted/timed_out/含糊 → **unknown**，「interrupted 不是完成」 | `DONE_OK` 只收 done∧證據 ∨ ledger——unknown 永不入完結宣告，同法 |
| recognition 四態（v0.0.6 §5.4） | running/interrupted/timed_out → insufficient-evidence（live 臂）/unrecognized（歷史折臂） | 本刀使 **arm 不對稱（#7）洩不进 Missing 面**：兩臂之 failed（含被折之 interrupted）同歸 ¬DONE_OK→同發零列——比 recognition 面更嚴（那表面雙讀法如實並存），此處單讀法可用因為我們只做「不放行」單向閘 |

### 1.5 互斥性再推（並 §4 之後的完整行集）

[G2′] Skipped、[G3′] Missing、[G3-f] 顯示態三者守衛：同一 ¬OBS∧DET∧
SCAN 前提，按 (∃W FLOW_W) / (¬∃W FLOW_W ∧ DONE_OK) / (¬∃W FLOW_W ∧
¬DONE_OK) 三分，恰好互斥且完備（DECIDE 序：G2′→G3′→G3-f）。∎

**PROPOSAL**（型錄五名、M1/M3/M4 律、[G3′] 之 ledger 支語義全部原樣；
變動只有：failed 支移出完結條件＋新增顯示註記文案「未見成功完結」。
措辭遵 §11 :222-224——該註記永不含「未執行/跳過」字樣。）

---

## §2 [F-B] G6×S1/S4：排除子形式化（驗證平面的雙閘）

> owner F-B 逐字要點：Unverified 現行判別會收進 (a) FAIL 結果之
> occurrence 與 (b) 不可歸屬任何產物之 occurrence（S1/S4 降級路徑）——
> G6 必須**排除**兩者（FAIL 屬 REV2 已裁之驗證不通過平面；不可歸屬屬
> S1 平面）；排除謂詞成文、更新 [G6] 判定表行、並**再證互斥**（無任何
> 情境同時發 G6 與他列）。

### 2.1 衝突位置（FACT，P-S3）

REV2 §1.2 [G6] 用 `¬VPASS(A,V)`（無 verdict==passed 之綁定 occurrence）
——verdict==failed 的 occurrence 使 ¬VPASS 真，呼叫跡象亦真 ⇒ G6 發列；
但 §2.2 自家裁決說 S4 住驗證狀態平面「**deviations[] 零列**」。同理，
全部 occurrence 皆綁定失敗時，命令呼叫跡象存在而 `links.artifacts` 為
空——依 [G6] 欄面文字仍可能發列（「ART(A) 由步驟面成立」支），與 S1
裁決相犯。兩處皆 REV2 內部 DECIDE↔placement 不同步。

### 2.2 排除謂詞（新增，全以既有欄位定義）

```
FAILATTR(A,V)  := ∃ O：O 為 V 之 runner 語法命中之 occurrence ∧
                  bound(O, A)（§3.2 token 綁定律，inferred 級照舊）
                  ∧ verdict(O) == failed          # = S4 之 occurrence 面重述
UNATTR(V, run) := observable(V) ≠ ∅ ∧ ∀ O ∈ observable(V)：
                  bound(O, ·) = ∅                 # 有呼叫、無任何產物歸屬
QUALLESS(O)    := verdict(O) == None ∨ carriers(O) == []
                  ∨ (completed ∧ 無 registered check-grammar 摘要命中)
                  # = REV2 §2.1 S3 三子形逐字（:578-611, :613-651 載體）
```

### 2.3 BEFORE / AFTER 判定表（verify 列 V，綁 S 或 A）

| # | 情境 | BEFORE（rev2 [G6]） | AFTER（本刀 [G6′]） | 落點 |
|---|---|---|---|---|
| a | 契約宣告 V ∧ DET(V) ∧ SCAN ∧ **零呼叫**（runner 語法於掃描域無 occurrence） | 走「§2 態分派」句（DECIDE 內無行） | **Unverified [S2, sub_state=not_executed]**——補進行內，分派句刪除 | deviations[] |
| b | ∃ 呼叫，全部可歸屬 occurrence **QUALLESS** | Unverified（若步驟 OBS 成立） | **Unverified [S3, sub_state=no_result]**（不變） | deviations[] |
| c | ∃ 可歸屬 occurrence **verdict==failed**（可另有 QUALLESS 同欄者） | **Unverified**（¬VPASS 真）＝與 §2.2 矛盾 | **無列**——FAILATTR 排除子命中→驗證平面 `verification_state: failed`（S4）；done×failed 走 §11 摺疊/CC 面 | 驗證狀態平面 |
| d | ∃ 呼叫、**全部綁定失敗**（UNATTR） | 步驟面 OBS 時**可能發列**＝與 S1 矛盾 | **無列**——UNATTR 排除子命中→`verification_state: unbound`（S1），關聯欄留空、措辭「未觀察到關聯」 | 驗證狀態平面 |
| e | ∃ 可歸屬 occurrence verdict==passed | 無列（VPASS） | 無列（不變） | Verified 平面 |
| f | 混合：一可歸屬 FAIL ∧ 一可歸屬 QUALLESS | Unverified＋S4 雙列風險（同事實兩發） | **無列**——FAILATTR 為存在量詞、優先於 QUALLESS 支（驗證已** spoke with an answer**，缺席的 only 是通過；發 Unverified 即雙報） | 驗證狀態平面（兩 occurrence 皆如實上欄） |

**[G6′] 正身**（取代 REV2 §1.2 verify 支）：

```
r = verify 列 V（綁 S 或 A）:
    (OBS(S) ∨ ART(A)) ∧ DET(V) ∧ SCAN
      ∧ ¬VPASS(A,V) ∧ ¬FAILATTR(A,V) ∧ ¬UNATTR(V)
      ∧ [ 零呼叫                          → Unverified [S2]
        | ∃ 可歸屬 occurrence，全 QUALLESS → Unverified [S3] ]       [G6′]
    （FAILATTR → S4 平面；UNATTR → S1 平面；VPASS → Verified——三者皆不發列）
```

### 2.4 互斥再證（G6′ 對全部他列/他平面）

| 對 | 判 | 依據 |
|---|---|---|
| G6′ vs S4 平面 | 排中 | 發火式含 ¬FAILATTR，S4 式＝FAILATTR——同一 occurrence 集上恰互斥 |
| G6′ vs S1 平面 | 排中 | 發火式含 ¬UNATTR，S1 式＝UNATTR |
| G6′ vs [G5] Modified | 不同列型別（verify 列 vs step/artifact 列），列層面零重號；同產物「FAIL 答覆＋形態衝突」⇒ Modified 發、G6′ 因 FAILATTR 閉——單列 | §1.2 REV2 正交律保留 |
| G6′ vs [G3′]/[G3-f] | 不同列型別（verify 列 vs step ¬OBS 支）；產物在步驟缺席時不發 G6′ 之前提 `(OBS∨ART)` 已隔開 | 前提層互斥 |
| 雙實例性（同 run 兩個 V  occurrence 群） | 每 verify 列各自求值，列＝(V,A) 座標——無同座標雙發 | DECIDE 按列求值律 |
∎ 任何情境至多一列/一平面落點。原「無呼叫者走 §2 態分派」括號**刪除**
——S2 已入行內，§2.2 放置裁決不變（住 deviations[] 的恰為 S2∨S3）。

---

## §3 [F-C] SHA-per-load：載入即定版，窗只讀自己那份契約

> owner F-C 逐字要點：每個 skill 載入 occurrence 自帶其**該次載入**之
> skill_def sha（取該 load tool_result raw——既設計之 raw:// 一跳）；
> 載入-L 之執行窗**只**以 sha(L) 契約求值；後續載入之新版**不得回溯**
> 評審先前窗；走查例：skill 於 run 中途被改（load v1 … edit … load v2）
> →兩窗兩契約，偏差逐窗發並掛契約版號出處；與 F-D 同一機構。

### 3.1 BEFORE / AFTER 判定表

| 命題 | BEFORE（rev2 §3.2 偵測面＋§3.3 末行） | AFTER（本刀） |
|---|---|---|
| run-level `declared_steps` 以何版為準 | sha 漂移 ⇒「**以 L2 全文重解析為準**＋契約版≠註冊版註記」＝最新版本贏者全拿，回溯覆蓋 W1 的觀察 | **無單一 run-level 正身**：契約正身＝逐載入列 `contracts[k] = parse(raw(L_k), sha(L_k))`；「以最後載入為準」句**作廢** |
| 窗 W_k 之偏差求值契約 | 全域最新版（經上一行） | **只** contract(sha(L_k))——行集、序、verify 綁定全依本窗版本；他版行在本窗恒 inert |
| 偏差列出處欄 | `observed_evidence`（事件） | ＋ `contract_version: {load_ordinal: k, sha: s_k}`（每列必掛；additive 欄，PROPOSAL 入 §C.1 v2→v3） |
| 「契約版≠註冊版」註記 | run 級一條 | **載入列級**逐條（famC 雙載＝兩條各判） |
| Detected 平面 | 每次載入一列（含各自 sha） | 不變（§3.2 REV2 偵測 per-occurrence 律原樣，本就正確——本刀把它**推到底**：偵測逐載入分列，審判卻曾合攏，現同構） |

### 3.2 走查例：run 中途改版（兩窗兩契約）

```
seq 事件（worker=root 單流；skill X）
  1  tool_call skill_view{name:X}   ─ L1；raw sha = s1；契約 v1 = {A,B,C}（宣告序 A≺B≺C）
  3  tool_call …                    ← 步驟 A 語法命中
  4  tool_call …                    ← 步驟 B 語法命中
  5  write_file ~/.hermes/skills/X/SKILL.md   ← 契約檔被改（宣告寫入如實上 Artifacts 面）
  7  tool_call skill_view{name:X}   ─ L2；raw sha = s2≠s1；契約 v2 = {A,B,D}（C 刪除、D 新增）
  9  tool_call …                    ← 步驟 D 語法命中
 12  run_status done（有完成證據）
W1 = [1,7) 以 v1 求值；W2 = [7,∞) 以 v2 求值（視窗定義＝§4.1）
```

| 判定 | 結果 | 說明 |
|---|---|---|
| W1：A、B | OBS | v1 行，窗內命中 |
| W1：C | ¬OBS_W1 ∧ ¬FLOW_W1（C 之後無行）∧ DONE_OK ∧ 全域 ¬OBS(C) → **Missing(C) @v1** | 第一次執行完結前跳過 v1 宣稱的收尾步——崩/改不是掩護；列掛 `{load_ordinal:1, sha:s1}` |
| W2：A、D | OBS | v2 行 |
| W2：B | v1 之行的**缺席不計入 W2**（v2 無 B 行）| 契約邊界：跨版不比「沒做 v1 的事」 |
| W2：v2 新增步 E（若 v2={A,B,D,E} 且 E≻D 未觀察） | E：¬OBS_W2(E) ∧ ¬FLOW_W2(E) ∧ DONE_OK → **Missing(E) @v2**（D 已 OBS 不發）——跨版行集各自求值，無一窗被兩契約同時審 | 證「新版只管新窗，舊版不定新債」對稱性 |
| BEFORE（rev2 法）同 corpus | declared_steps＝v2 全集重解析→**C 列不存在→零列**（v1 契約的偏離被最後一次載入抹掉）＋A/B 在 W2 被 v2 行集二次求值（幽靈重複面） | 這就是一直回溯評審的實際損失：**證據消失** |

版本漂移自身仍在 Detected 平面如實標（s1≠s2 兩列）——觀察事實，永不
入偏差型錄（BASE §C.3 律原樣）。**PROPOSAL**：契約文字入 §C.3 增補一
句「審判以載入定版（load-pinned adjudication）」。

---

## §4 [F-D] FLOW 窗界：流過證據不得跨窗借

> owner F-D 逐字要點：「flow 已流過步驟 k」（¬Skipped 析取支／FLOW 謂
> 詞）必須**同窗內**計算——跨窗事件（同 skill 之另一執行，無論前後）
> **不是**此處 flow 的證據；以窗量詞重述 FLOW 律（用 F-C 之窗定義——
> 兩者同一機構：窗＝[載入 occurrence ⊑ … 同 skill identity 下一載入
> occurrence ⊐)）；負控制：交錯雙執行語料證明兩者之 Skipped 證據互不
> 借用。

### 4.1 視窗定義（正身，取代 REV2 §1.1 FLOW 行＋§3.2 括號）

```
identity    := (skill_id, worker stream)      # 流不跨界律 steps.py:716-722；
                                                 # identity 無跨流聚合
W_k         := [ rank(L_k) , rank(L_{k+1}) )   # 同 identity 之第 k+1 個載入；
              末窗右開至 run 尾                 # rank 對 L 為純 seq（載入必
                                                 # 為 event 面），⊑ 全序 rev3 §1.2
                                                 # 保序；L-T2（tie-free windows）
                                                 # 使窗成員無邊界歧義
OBS_W(S)    := grammar-row 命中事件 e：seq(e) ∈ W ∧ S ∈ contract(sha(L_W)) 行集
FLOW_W(S)   := ∃ T：contract(sha(L_W)) 宣告 T≻S ∧ OBS_W(T)     # 量詞全在 W 內
OBS(S)      := ∃ W：OBS_W(S)                    # 存在命題＝全域析取（REV2
                                                 # 「步驟看存在」律保留）
```

### 4.2 BEFORE / AFTER 判定表（缺席型兩列之守衛）

| 列 | BEFORE（rev2 §1.2 讀法） | AFTER（本刀） |
|---|---|---|
| Skipped [G2→G2′] | `¬OBS(S) ∧ DET ∧ SCAN ∧ FLOW(S)`，FLOW 之 OBS(T) 無窗限定⇒**他窗/他執行**的後序事件可充當本窗 flow 證據 | `OBS(S)=假（全域）∧ DET ∧ SCAN ∧ ∃W：[¬OBS_W(S) ∧ FLOW_W(S)]`——每列發火證據**全在同一窗內**，掛 `contract_version`＋`window` 雙出處 |
| Missing [G3→G3′] | `¬OBS ∧ DET ∧ SCAN ∧ DONE ∧ ¬FLOW` | `¬OBS(S)（全域）∧ DET ∧ SCAN ∧ DONE_OK ∧ ¬∃W FLOW_W(S)`（＋[G3-f] 顯示支，§1.2） |
| 步驟在多窗**皆被執行** | 無列 | 無列（不變；觀測＝第 N 次觀察律照舊逐窗上屏） |
| 步驟在 W1 被執行、W2 缺席（v1＝v2 同版重載） | W2 無行可發（全域 OBS 救回）——但若 W2 有後序 OBS 則 BEFORE 的 FLOW 全域讀法可讓**W1 的缺席**配 **W2 的流過**發假 Skipped | 兩窗各自 FLOW_W 求值＋全域 ¬OBS 濾網 ⇒ **零列**，語料轉 not_observed（「另一窗已觀察到執行」註記） |

### 4.3 交錯雙執行走查（負控制藍本，P-S4 之 famC 雙載真倉形）

```
契約 v1 = {s1≺s2≺s3≺s4}；L1@1（W1=[1,6)）、L2@6（W2=[6,∞)）同 skill 同流
W1 內觀察：s1@2, s3@4        W2 內觀察：s2@7        run_status done@11（證據齊）
```

| 步驟 | 全域 OBS | 逐窗 | AFTER 判定 | BEFORE（全域 FLOW）判定 |
|---|---|---|---|---|
| s2 | ✓（W2@7） | W1：¬OBS_W1(s2) ∧ FLOW_W1(s2)（s3@4∈W1） | **無列**——全域 OBS 濾網：s2 執行過，缺席宣告為假。窗內 FLOW_W1 仍存在但**不足以**單方發列 | **Skipped(s2)**＝假陽性（拿別次執行的存在當此次的欠債——正是「互借」） |
| s4 | ✗ | W1：FLOW_W1(s4)? s4 無後序行→否；W2：¬OBS_W2(s4) ∧ ¬FLOW_W2(s4)；DONE_OK ✓ | **Missing(s4) @v1**，window 出處＝「全窗無流過」 | 同（此腿兩者同解，作正控制） |
| — | | 對稱腿：把 s2@7 拿掉、W2 只留空轉 | s2：全域 ¬OBS ∧ FLOW_W1(s2) ⇒ **Skipped(s2)**，證據（s3@4）全在 W1 內、出處掛 W1——**合法發火**，證明濾網非一刀切 | Skipped(s2)（同）——但出處混雜無窗標記 |

### 4.4 F-C×F-D 同一機構聲明

窗是 F-C 的審判域也是 F-D 的證據域：**一個量詞結構，兩處引用**——
sha(L_k) 契約給「宣告了什麼」，W_k 給「哪裡算數」。缺席型判定全式：

```
DECIDE_absence(S)：
  OBS(S)                                → 不發（存在命題，析取）
  ¬OBS(S) ∧ ¬(DET∧SCAN)                 → not_observed（M3/M4 律原樣）
  ¬OBS ∧ DET ∧ SCAN ∧ ∃W FLOW_W(S)      → Skipped  @窗 argmin_⊑W（唯一性：
                                            若多窗皆 FLOW_W 各發一列？——不：
                                            列座標＝(S) 唯一，多證據併入同列
                            observed_evidence，掛 window 欄列表）
  ¬OBS ∧ DET ∧ SCAN ∧ DONE_OK ∧ ¬∃W FLOW_W(S)  → Missing
  ¬OBS ∧ DET ∧ SCAN ∧ ¬DONE_OK          → not_observed＋「未見成功完結」
```

**互斥再補**（§1.5 之 F 面）：F-C 使不同版行集零交疊誤判（行身分＝
(contract sha, declared_step_id) 對），F-D 使同版窗間零互借；兩者合起來
修掉 REV2「偵測逐載入分列、審判合攏最新」的**分形不一致**。∎
（PROPOSAL——`window` 出處欄與 `contract_version` 出處欄皆 additive。）

---

## §5 [F-E] Generic 解析器邊界：編號清單≠步驟（REV2 F-4 细化）

> owner F-E 逐字要點：編號清單**不得預設**為步驟——(a) 非程序性有序清
> 單（排名選項、配置例、輸出樣本、changelog 條目）必須被分類隔開：
> 解析器只在**動詞-祈使語境**或**顯式小節名慣例**（'Steps'/'Workflow'/
> 'Procedure' 類——選最小慣例＋以兩隻真 skill 實形佐證）下識別 step-
> list；歧義→契約＝`steps: not_established` 誠實面，parser 不猜；
> (b) 一隻 skill 內**多個候選清單**（兩個小節都 step-shaped）→全部列為
> 候選掛出處，歧義**如實呈**不解析；UI 面「steps not established」；
> 測腿：procedural/ambiguous/multi-list/changelog-only 四 fixture。

### 5.1 兩隻真 skill 的實形（FACT，P-S5——本環境零註冊檔）

| 檔 | 程序性清單形 | 非程序性清單形 | 教訓 |
|---|---|---|---|
| `workspace-cleanup/SKILL.md` | :10 `## Procedure`＋:12-21 編號 1..6，逐條粗體**祈使開頭**（Inventory…/Verify…/Maintain…/Delete…/Verify after…） | :23-27 `## Pitfalls` 無序 bullet | heading 精確命中詞表；item 級動詞偵測在此**多餘可行** |
| `leetcode-coaching/SKILL.md` | :26 `## 教學循環（這是他的固定模式，逐題照走）`＋:28-33 編號 1..6——**開頭混合**：條 2「Roy 口述思路或答案」、條 6「他說『cron 都先停掉』→ pause…」為敘述/條件形 | :19-24「真寫 code 模式」、:45-50「System Design 口述題」、:52-57「排課規則」皆 bullet 非編號；:48 的循環是**單條 bullet 內**箭頭串（不是清單） | heading 經**子串**「循環」命中詞表；item 級祈使偵測在此**必誤判**（6 條錯 2 條）——故採 heading-gate 為主、拒 verb-lexicon 為主判據 |

### 5.2 最小慣例（PROPOSAL，取代 REV2 §4.2 規則 2/4）

```
候選     := 直接住 H2/H3 標題下之有序清單（行首 ^\d+[.)] ，fence 內不算——
            REV2 規則 5 保留）
step-list 資格 ⇔ 標題文本命中**封閉雙語詞表**（子串、小寫化比較）：
   { steps, workflow, procedure, process, playbook, loop, cycle,
     步驟, 流程, 程序, 循環, 手順 }                      # 閉集：加詞＝契約事件
祈使語境 := 不採為主判據——真證 5.1 右列：敘述開頭之合法程序清單會把
            祈使探測器撕碎；動詞表本身即推論（ADR-0005/0006 永久關門）
```

### 5.3 BEFORE / AFTER 判定表

| 語料形 | BEFORE（rev2 §4.2：任一 H2 有序清單＝步驟，標題詞表**不入判據**） | AFTER（本刀） |
|---|---|---|
| `## Procedure` 1..6 | steps ✓ | steps ✓（經詞表，同判） |
| `## 教學循環（…照走）` 1..6 | steps ✓ | steps ✓（子串「循環」命中——rev2「不進詞表」結論之**唯一正當形態**＝閉集子串匹配，非語義理解） |
| `## Changelog` 1..8（版本記錄） | **steps**＝誤判（owner 點名形） | 非步：詞表 miss→連 step 候選都不發（bullet 版 changelog 同理本非編號清單） |
| `## 排名選項` 1..3 / 配置例 1..n / 輸出樣本 `1) … 2) …` | **steps**＝誤判 | 非步（無命中小節名）；若住**任何**小節下但該小節標題命中詞表（例 `## Steps (sample output)`? ）→見 ambiguous 支 |
| 編號清單住非命中標題（`## Notes` 1..5） | steps（H2+清單即發） | **ambiguous**：不發 steps；登記為**候選**（heading 文本、行區間、條數、sha）＋`steps: not_established` |
| 兩個皆 step-shaped 小節（`## Steps` ∧ `## Workflow`，或 `## Procedure`×2） | **雙併發**＝清單串接（隱式裁決，未宣告的順序拼接） | **多候選**：全部列裝配欄（provenance 逐條）＋`steps: not_established`——歧義**如實呈**，不選邊、不串接 |
| 詞表命中 ∧ 清單但條目零動詞性（如 `## Loop` 下 1..3 全為名詞短語） | steps | steps（**同判**：結構即宣告，品質不判——「不抽不猜」對稱律） |

### 5.4 `steps: not_established` 誠實面

- 契約欄位：`skill_contracts[].declared_steps_shape ∈ { established:
  [候選行], candidates: […], not_established }`（additive，取代 REV2
  §4.2 規則 4 之「無序清單→無步驟宣稱」單形——細分為**有清單但資格不
  足**與**多候選**兩新態）。
- 法律後果：not_established 之 skill＝**M1 不成立同構面**（無宣告行＝
  無座標系）→ 該 skill 之 step 缺席型偏差（Missing/Skipped）**零列**，
  Detected/Verified 兩平面照常（載入與驗證不依賴步面）——降級是**局部**
  的，不連坐。
- UI 面：Step Timeline 區「**steps not established**（N 個候選清單如
  左）」＋逐候選展开（標題、行區間、首條文字），永不默默選一。
- 法源姿態：非新推論——「宣告了清單但結構不足以定序」是宣稱**缺席**
  之登記，與「查無≠未做」同紀律的镜像（此處＝「查有但形不清≠形清」）。

### 5.5 測腿矩陣（入 §7 TC-18a..d）

四 fixture：procedural（詞表命中+編號，綠＝steps established）／
ambiguous（`## Notes` 編號，綠＝candidates 有、deviations 零）／
multi-list（`## Steps`＋`## Workflow`，綠＝not_established＋兩候選）／
changelog-only（`## Changelog` 編號，綠＝非步＋**零候選登記**——純非
程序性不進 candidates，與 ambiguous 之分＝有無「意圖像步驟」的形：
**兩者判法同為 miss 詞表**，changelog 只證不误發）。

---

## §6 [F-F] Dataset-declared vs 跨 runtime run-declared：互不升格律

> owner F-F 要點：粒度表加行——DATASET 宣告（「此語料在 skill X 下產
> 出」）vs **他 runtime** 通道裡的 RUN-declared 條目——兩者**永不互相
> 升格**：dataset 級永不得產 run 級偵測身分；外 runtime 之 run-declared
> 永不得升 Detected/Verified 強度、恒住 Declared 平面；正式規則＋例面：
> superpowers run 匯入語料被 hermes-install 看見→方法論仍 declared 平面，
> 語料內 skill 執行逐 run 有載體才 Detected、無載體即 not_observed。

### 6.1 粒度表（取代 REV2 §3.1——原四行保留，第 1 行加註＋新增第 5 行）

| 平面 | 所答命題 | 載體 | 粒度 | 不得用於 |
|---|---|---|---|---|
| Dataset-declared | 「此**資料集**知道 skill X 契約存在」 | `declared.toml [skill]` 段 × `config://declared`（BASE §C.3） | dataset | 任何 run 級/occurrence 級命題——**加嚴成文**：亦永不構成他 runtime 中「run R 用了 X」的指涉（宣告無 run 指向力） |
| （新）Run-declared（foreign） | 「**另一 runtime** 宣告：run R（非其本體流）在 skill X 下執行」 | 同 `[skill]` 段之 run 級細分形（若 §8.2 粒度問採細分）；載體仍是 config://declared 證據條目＋run-id 指針 | run-**pointer**（他方陳述） | Detected/Verified 任何強度——**恒住 Declared 平面**；本 runtime 對 R 的三態欄各由**本流載體**自證 |
| Run-load / Execution-window / Verification-bound | （REV2 三行逐字保留） | 同 | 同 | 同＋「不得反向餵兩條 declared 行」 |

### 6.2 規則成文（PROPOSAL，入 §C.4 三態表加行「永不得由」欄之鏡像補集）

1. **存在≠發生**（dataset 面，M2 律之Declared 鏡）：dataset 宣告只定
   契約存在，不定任何 run 發生——既有律 :215-216 逐字延伸，本刀把
   「run 級偵測身分」明點為禁用項。
2. **他宣≠自證**（run-declared 面，新律）：偵測的**本體論單位是承載
   事件所在的那個 runtime**——X runtime 對 R 的 run_status 陳述，換到
   Y runtime 視角仍是一條 declared 記錄住 Y 的 config 平面，**不得**
   填 Y 裡 R 之 `detected_via`（該欄值域照舊 `event/not_observed`，
   由 Y 所見之 R 原始流的 skill_view 事件對決定）。
3. **互不升格**：1∧2 合成——宣告面兩粒度皆為**天花板**非地板；任何
   derive 碼以 declared 行計算 run 級三態值＝TC-11 源碼掃描釘紅（該釘
   掃描域隨本刀加 `declared→detected` 邊）。

### 6.3 例面（superpowers 語料 × hermes-install runtime）

```
imported dataset D：300 個 superpowers run（hermes 原生流，含 skill_view 事件）
   + [skill] 段：D = ["writing-plans","subagent-driven-development"]（dataset 級）
   + （若採細分形）run-declared：R#77 = "test-driven-development" —— 由 X
     runtime 的 config 寫入；R#77 本流無 skill_view TDD 事件（內嵌 system-prompt 假說）
hermes-install 視角求值：
| 命題 | 判定 |
| D 內 run R#77：Detected(writing-plans) | = event（R#77 流內有載入事件對，sha 照掛）——與 [skill] 段無關 |
| D 內 run R#77：Detected(TDD) | = not_observed（本流無載體）；declared_via=present（config 條目如實上欄）——**兩欄並列**，不互推（§6.2 規則 2 機械形） |
| D 內任一 run：Tracked/Verified from [skill] 段 alone | 零列（規則 1） |
| methodology 欄 | 凍結平面：語料標 superpowers 走既有指紋通道讀法——declared 段永不觸碰（Q-P2＋§C.5） |
```

**本刀無新載體發明年**：全部住既有 config://declared、skill_contracts[]、
三態欄——F-F 是**法律加行**，非新平面（紅線自證）。

---

## §7 測試矩陣增補（續 REV2 §10；新負控制六族）

| # | 腿 | 構造 | 斷言（失守即紅） |
|---|---|---|---|
| TC-14 | **crash-partial**（F-A） | skill 宣告 4 步；執行 1、2 後 `run_status=failed`（live 臂原生）與合成 `interrupted` 直插各一臂；**無** ledger complete | Missing/Skipped 對步驟 3、4 **零列**；步驟 1、2 OBS 如舊；驗證平面照常；not_observed＋「未見成功完結」註記；兩臂同解（arm-invariance 釘） |
| TC-14b | ledger-complete 覆蓋腿（F-A 正控制） | 同 corpus ∧ landed `Task 3: complete` 涵蓋步驟 3 位置 ∧ run_status failed | Missing(3) 恰一列（[G3′] b 支）；步驟 4 仍零列 |
| TC-15 | **FAIL-occurrence / unattributable**（F-B） | 臂一：check 綁定成功 verdict==failed；臂二：有呼叫、token 交集全空；臂三：fail+no_result 混合 | 三臂 deviations[] 對該 verify 列**皆零列**；verification_state 分別 failed/unbound/mixed-faithful（fail 優先呈現在欄）；mutant：刪 ¬FAILATTR 排除子 ⇒ 臂一/三紅 |
| TC-16 | **mid-run-version-bump**（F-C） | §3.2 走查例之 fake 事件表 | W1 偏差列只引 v1 行集＋sha s1 出處；W2 只引 v2；v2 新增行對 W1 事件**零回溯命中**；Detected 兩列 sha 漂移如實標 |
| TC-17 | **interleaved-windows**（F-D） | §4.3 交錯語料＋§4.2 對稱腿（去 s2@7） | 前者：Skipped(s2) **零列**（全域 OBS 濾網）＋Missing(s4) 一列；後者：Skipped(s2) 恰一列且 observed_evidence 全 ∈W1；mutant（FLOW 去窗量詞）⇒ 前者紅 |
| TC-18a..d | **ambiguous-lists 四形**（F-E） | §5.5 四 fixture | a established（2 步入列）；b candidates=1、declared_steps 面 not_established、step 偏差零列；c not_established＋candidates=2 逐條出處；d 非步零候選＋四 fixture 全過 `payload.name==skill_view` generic 偵測腿（承 REV2 §4.3） |
| TC-19 | **cross-runtime-declared**（F-F） | §6.3 例面之 fake：dataset [skill] 段＋foreign run-declared 條目＋本流無載體 run | detected_via=not_observed ∧ declared_via=present 並列渲染；derive 碼掃描釘（TC-11 域加 `declared→detected`、`dataset→run` 兩邊）；三態互推零通過 |
| TC-neg 基座 | 原 REV2 TC-1..13 原樣 | — | TC-2 斷言欄改讀 [G6′]；TC-9 之 flow 腿改讀 FLOW_W；TC-13 加 ¬DONE_OK 前置臂 |

---

## §8 常態裁決登記（standing rulings——四條逐字入冊，非問題）＋剩餘一問

### 8.1 Standing rulings（owner 既裁，本刀只登載不重開）

1. **X7**：**open · undecided**——超集投影 vs `b_scope` 依令仍待 owner；
   截止日 P1-刀3 開工前（REV2 §5 分析產物有效，不重複表態）。
2. **RE-PIN 五腿集**：**owner-pending**——{golden-trap, famA, famB,
   famC, famE} run-detail 腿逐腿審（REV2 §6 表為交付產物）；本刀對
   famC 雙載之 sha 判例（§3.2）若獲批准，屬該表刀 1 實裝語義，不改腿集。
3. **kanban**：**靜默註冊**（registered-not-surfaced 常態化，F-7 裁決
   原樣；下架撤案、S1-K1 欠帳如實留帳 open-unfunded——REV2 §7 全文有效）。
4. **定位句**：**期末換裝**（v0.0.11 期末統一，docs 一句版先行掛＝
   staged——REV2 §8 全文有效）。

### 8.2 剩餘開放問（唯一）

- `[skill]` declared 段粒度（dataset 直列 vs run 級細分）：BASE §G-4
  沿帳。**本刀加註：非阻塞**——§6.2 規則 1/2 對兩形同解（細分形多出
  Run-declared(foreign) 行、直列形該行恒空），P1-刀1 可先以直列形開
  工，細分屬載體到位後的 additive 換裝。X7/RE-PIN 兩問已移入 §8.1
  常態裁決冊，不再是「未決問題」。

## §9 契約/schema 增補摘要（對 REV2 §9 之 additive delta）

- deviations[] 列：＋optional `contract_version {load_ordinal, sha}`
  （[G2′]/[G3′] 必掛）、＋optional `window`（多窗語料的證據窗標記）；
  `sub_state` 不動。
- `skill_contracts[]`：每載入一列之既有律（REV2 §3.2）加註**審判同構**
  （§3.1）；＋`declared_steps_shape`（§5.4）。
- 驗證平面：`verification_state` 五值不動（§6.3 例面复用 unbound 值）；
  [G6′] 排除子不落新欄（純 derive 規則）。
- §C.2 四條件律 M2 條文以本檔 §1.2/§1.3 形態**取代表述**（法律內容
  ＝BASE 原律回位，非新律）。

## 附：本刀 diff 名冊（全 docs）

| 檔 | 動作 |
|---|---|
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration-rev3.md` | 新增（本檔） |
| `docs/superpowers/plans/2026-12-08-argus-pivot-migration-rev2.md` | **僅加一行取代指針**（owner 簡令指定之 house pattern 例外） |
| `docs/evidence/v011-migration/rev3/probes.txt` | 新增（P-S1..P-S6 實跑轉錄） |
| BASE（`…pivot-migration.md`）、REV2 其餘、`docs/ROADMAP.md`、`contracts/*`、`argus/**`、`web/**`、`collector/**`、`tests/**`、`docs/evidence/v011-positioning/*` | **零觸碰** |

— 本刀：DESIGN ONLY；探針全唯讀 throwaway（golden harness 跑 /tmp、skill
檔只讀）；opencc 新增內容零簡體；registers 由 controller 於 owner 審畢
後結算；F-A..F-F 全部判定＝**PROPOSAL 待 owner 裁**（矛盾修復屬回位
BASE 既有裁決，非新裁）。
