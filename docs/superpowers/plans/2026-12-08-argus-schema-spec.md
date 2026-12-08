# Argus v0.0.11 — A0 Schema 法刀：契約文字草稿（2026-12-08，docs/contract-text only，零代碼）

> **Status 宣告（檔頭正身，逐字 force）**：本檔＝**contract-text draft;
> dev knives follow REV5 text; conflicts resolve to this file
> post-owner-review**（contract-text 草稿；開發刀依 REV5 本文實作；
> owner 審查後衝突以本檔為準）。依 owner 12/08 令逐字：**A0 只能凍結
> 已裁定的語意**——每一欄位右側 cite `REV4 §x.y`／`REV5 §x.y`／plan §x；
> **無裁定依據者一律標 TBD，不為「schema 完整」補定義任何語意**。
> 未決三案（coverage-mapping／X7／RE-PIN）之**欄位不得經本檔偷渡**：
> 凡語意取決於該三案者＝TBD 列（§0），非本檔定義。
> 正身來源＝REV5（現行 BASE，`2026-12-08-argus-pivot-migration-rev5.md`）
> ＋REV4 §2.5/§2.6（`2026-12-08-argus-pivot-migration-rev4.md`）＋
> 實作分解刀（`2026-12-08-argus-v0011-implementation-plan.md` §1-A0，
> 本刀任務書）。標記紀律沿用：**FACT**＝盤上 file:line／實跑探針；
> **PROPOSAL**＝待 owner 裁。LIMIT-1..4（plan 卷首）為不可協商底線。

## §0 TBD register（未決語意登記——本檔唯一的「不補造」清單）

| # | 項 | 本檔中受影響欄位 | 狀態與父依賴 | 依據 |
|---|---|---|---|---|
| TBD-1 | **coverage-mapping**（task_n→step 斷言列映射之契約形制：登記表／範圍宣告語法／混合——只開列不選邊） | `COMPLETION_COVER` 形態 2 全支；任何以 ledger 完結事件為出處之 `sources[]` 條目 | **UNDECIDED (owner-pending)**；形態 2 於代碼內＝**常量假（dark by law）**，發火時如實降 `not_observed`＋「無完結涵蓋」註記；點亮＝獨立未來刀 Z-L | REV5 §1.3-B/C、§7-1；plan §1-A3、§6-3、§4-Z-L（LIMIT-1） |
| TBD-2 | **X7**（同群多 green occurrence 之投影／過濾律：超集投影 vs `b_scope`） | Out-of-Order（及部分 Modified）群列之 `sources[]` 併列語意在 flaky 語料上 | **UNDECIDED (owner-pending)**；決定性腿依已裁同窗律（REV4 §2.5-3），flaky 子腿＝A4f 擱於叉後，兩臂皆未實裝 | REV5 §7-2；plan §6-1、§0-3、§4（LIMIT-4） |
| TBD-3 | **RE-PIN／顯形**（`skill_contracts[]`/`deviations[]` 兩 wire 鍵之翻旗時點＋famA/famC 金標準腿 re-pin 表） | 兩鍵在 wire 面之 **presence 時點**（欄位語意本檔已凍結，顯形與否非語意） | **OWNER-PENDING**；旗標預設 off＝鍵缺席，golden 44/44 逐位元組不動；翻旗＝Z-R | plan §0-2、§6-2（LIMIT-4） |
| TBD-4 | **`[skill]` 段 run 級細分**（dataset 粒度之正身已裁，見 §7） | run 級 declared 目之欄位形 | **TBD — blocked-on-carrier**（FACT：declared 映射碼內只走 dataset_id；run 目載體不存在）；本刀只凍結 dataset 直列形 | REV4 §5.1；REV5 §7-5；plan §6-4、§1-A1（TC-19 自 A1 脫 blocked-on-carrier） |
| TBD-5 | **CJK 誤例面**（連字 substring 匹配之未知反例） | 分類器 §6 之 CJK 匹配律適用域 | **UNVERIFIED**——驗收措辭四處統一定為「**verified for Latin word-boundary corpus; CJK pending**」；反例＝Z-C 觸發器 | plan LIMIT-3 逐字、§1-A1p；REV5 §7-6 |
| TBD-6 | **collector raw 載體**（skill_view tool_result 是否落 raw 全文） | §1 `content_sha256` 之**載體可得性**（其語意已裁：raw 面計算） | **UNVERIFIED**；A1 第一條探針，若中→additive 修復單獨登記 | BASE §C.3（`collector/mapper.py:12,14` 截斷 FACT）；plan §1-A1 |

**紀律**：上述以外之任何欄位，本檔皆給 REV4/REV5/plan 節號 cite；
自查表（零無源欄位）見 `.superpowers/sdd-v011/a0-report.md`。

## §1 `skill_def`／`skill_contracts[]` 讀取鍵形

承載＝RunDetail **optional read key** `skill_contracts[]`（BASE §C.4 欄位
表正身；plan §1-A1「只做 wire 鍵 presence 面」）。presence 律見 §8
（dark-by-absence；顯形時點＝TBD-3）。

| 欄 | 形／值域 | 語意 | cite |
|---|---|---|---|
| `skill_id` | string | skill 名（載入∪declared 之座標主體） | BASE §C.3（frontmatter `name:`）；plan §1-A1（`payload.name == "skill_view"` 閉集等值判據） |
| `contract_sha256` | string（64 hex） | tool_result **raw 全文**之 sha——必取 raw 面經 `raw://<dataset_id>/<event_id>` 指針，canonical 側 excerpt 截斷（200/400）承載**不足**；sha 在 raw 面算、canonical 只存 event_id | BASE §C.3（sha-pin 正身，§4 Full-Text 法之鏡像推廣）；TBD-6（載體可得性） |
| `declared_via` | `present` / `absent` | 用戶宣告態——§5 TOML 通道 ∪ `[skill]` 段（§7）；**宣告≠載入**，永不由此欄推得 `detected_via` | BASE §C.4 行 1（決定性來源＋「永不由何推得」欄逐字） |
| `detected_via` | `event` / `not_observed` | 載入偵測態——skill_view 事件對（∪ marker）；**載入≠執行**，永不推得 Verified | BASE §C.4 行 2；plan §1-A1（平行新掃描面，零正則／零指紋／零 profile 查詢——與 methodology 閘**旁生非拆除**，遺留 rail 依 BASE B.1 凍結） |
| `declared_steps[]` | 列之有序集（每列＝宣告條目） | **僅 class-(i) 清單產出**＝斷言列＝偏差座標；class-(ii) candidates **永不進 absent 判定**（無宣稱即無缺席命題） | REV4 §3.2（彙總律）；REV5 §5-6（同構宣告） |
| `steps_status` | `established` / `not_established` / `not_observed` | class (i) 恰一→established；≥2→not_established＋全候選**永不串接**；(i)=0∧(ii)≥1→not_established＋`candidates[]`；三類全空（載入有而步宣稱無從觀察——含未註冊 skill 且 generic 抽取器未落地之 A1 時態）→**不發否定判定**，呈 `not_observed`＝**顯示態非狀態態**（§11 律；Q-P4 逐字「未觀察到≠未執行」）。與 `not_established` 之界：前者無可分類宣稱可呈、後者有候選而彙總不成；兩者皆**照常不發偏差**（M1 座標系缺失），永不產生 step 實例。**`not_observed` 面之 cite（F-2 補 cite，依 12/08 A0 審查刀硬性前置）**＝BASE §F TC-1 逐字「Detected=event；steps 全 not_observed」（`plans/2026-12-08-argus-pivot-migration.md:395`）＋BASE §C.2 四條件律表「不成立時」欄之 not_observed 家族（M2 缺→「未見完結」、M3 缺→「無偵測器」；本欄為 M1 面之同款顯示態延伸）＋REV5 §1.2-3/§1.3（「否定形如實降 not_observed」）。 | REV4 §3.2 彙總律；REV5 §3.2（彙總律不變條）；BASE §C.2＋§F TC-1（F-2 補 cite＝本行，A0-review 12/08 前置解除） |
| `candidates[]` | 條目＝{標題, 行區間, 條數, sha} | class (ii) 如實登記（「另有 N 條形似清單未採」），僅呈現面，永不入 steps | REV4 §3.2 R3；REV4 §3.3（並存律） |
| 逐載入列 | Detected 面逐載入分列 | 每次 skill_view 載入各自成列（sha-pin 版），per-load 綁定為 Model B 第一根柱 | REV4 §2.1-(i)（REV3 §3 有效前提）；REV4 §7（「Detected 逐載入」零變動條） |
| `version_drift_note` | 註記欄 | run 載體 sha ≠ 註冊轉錄出處→declared_steps 以 **run-load 全文重解析**為準＋「契約版≠註冊版」如實標註（版本漂移＝觀測事實，非偏差型錄） | BASE §C.3 steps 抽取條 |

三態共存律（正身）：Declared／Detected／Verified **各住各欄、同屏並列、
永不互推**；任何一欄之值不得由他欄在 derive 碼內計算（源碼掃描釘）。
推論平面永久關門；`methodology` 欄與四態 recognition 欄**凍結不動**
（BASE §B.1/§B.8 經 REV4 §7「三態欄零變動」承載）。cite：BASE §C.4
規則 ①②③；plan §1-A5（三態三欄並列＋永不同欄律）。

## §2 window 形：`{load_ordinal, seq_lo, seq_hi}`

| 欄 | 形 | 語意 | cite |
|---|---|---|---|
| `load_ordinal` | int（第 k 次載入） | 窗序號；`W_k = [rank(L_k), rank(L_{k+1}))` 之 k | REV5 §5-5（window_id 命名統一：REV3 §4.1 ≡ REV4 §2.6 欄形，**同一物件兩張名片，實作物件名以欄形為準**） |
| `seq_lo` | int | `rank(L_k)`＝該載入事件之 seq（窗左界，閉） | REV5 §5-5；REV4 §2.6 |
| `seq_hi` | int / **null** | `rank(L_{k+1})`；**null ⇒ run 尾開窗**——「最後一個有效窗」測試之右界載體 | REV5 §5-4；REV4 §2.6 |
| `attempted(W)` | 機械布林 | W 內 ≥1 條語法行命中＝「有效窗」判據（零意圖推測）；全窗 inert 之 done run ⇒ 完結無標的 ⇒ 零 Missing | REV4 §2.5 律 2；REV5 §5-8 |

窗是**唯一審判座標**：所有偏差命題逐 (row, W_k) 求值，宣告域＝
contract(sha(L_k))；run 只是窗的容器。cite：REV4 §2.2（Model B 定義，
REV5 §0.1「全數保留」條＋REV5 §2.3 末「Model B 主體零變動」條）。
event→window 歸屬 `window(e) := 含 seq(e) 之唯一窗`＝本欄形之**成員
測試**（機械且唯一，分區＋tie-free），零新欄位。cite：REV5 §2.1 形態 2
括注、§5-4。

**核心原則（簡令逐字入文）**：「**window 結束不等於 window 完成；沒有
證據就不判 Missing。**」cite：REV5 §2.2。

## §3 `sources[]` 形（一源＝一窗之發火證據）

```
source := { window : {load_ordinal, seq_lo, seq_hi},     # §2，cite REV4 §2.6 / REV5 §5-5
            contract_sha : <sha>,                        # 該窗宣告域之契約版，cite REV4 §2.6
            evidence : [ {event_id, seq, raw_ref} ] }    # 逐事件出處；raw_ref 乘既有 raw:// 指針法（零新載體），cite BASE §C.3、REV4 §2.6
```

| 律 | 本文 | cite |
|---|---|---|
| 複源歸屬 | 同一行身分在多窗各自發火 ⇒ **恰一列**，窗證據併入 `sources[]`——「同一步驟在 3 個窗未執行」不是 3 列，是 1 列 3 源 | REV4 §2.5 律 1（併發列律）；REV5 §0.1 保留條 |
| 跨版兩值 | `assertion_row_key` 跨版文本相同且兩窗各發火 ⇒ 一列、sources 兩條、`contract_versions` 兩值；文本不同 ⇒ 兩列（兩個不同宣稱，合併即虛構） | REV4 §2.6 第一條 |
| 便利投影 | `observed_evidence` 保留為 ⋃`sources.evidence` 之投影（舊讀者零動） | REV4 §2.6 additive 條 |
| ledger 出處 | 形態 2 之出處欄指名 carrier event——**現狀 not_derivable**（mapping 缺，TBD-1）；dark 態下不得有任何發火列以 ledger 事件為完結出處 | REV4 §1.3 b 行（已被 REV5 §1.4 b 行改判 design-gap-pending）；REV5 §1.3-C |

## §4 deviation 列形（五型錄）

```
deviation := {
  skill_id,                                   # cite REV4 §2.6
  kind ∈ {Missing, Skipped, Out of Order, Modified, Unverified},   # 型錄五名凍結——cite BASE §C.1；REV4 §7「型錄五名零變動」承載
  assertion_row_key,                          # 行身分鍵（原 contract_ref_row——cite REV4 §0.1 行、§2.6）
  contract_versions : [ {sha, load_ordinal} ],# ＝⋃(sources.contract_sha) 導出，非手填——cite REV4 §2.6
  sources : [ §3 ],                           # 複源出處——cite REV4 §2.6；REV5 §7-4（PROPOSAL 地位經本檔凍結呈裁）
  strength ∈ {confirmed, inferred},           # E-1 強度階梯沿用——cite BASE §B.5 表行（rev3 §2）；REV5 §0.1「BASE 全部有效前提」承載
  sub_state?,                                 # 型錄內細分（如 Unverified[not_executed]/[no_result]）——cite REV4 §2.6、§4.3（TC-15c/f 欄形）
  not_observed_context?                       # 鄰近觀察描述，**永不含負面判定字樣**（§11 措辭律同款）——cite BASE §C.1
}
```

`not_observed` **不是第六種 deviation**——它是 `step_observation.state`
之值（`observed|claimed|absent`；absent 只允許由四條件律支撐時升級為
Missing，否則渲染 `state=not_observed`，措辭「未觀察到」）；
deviations[] 內永不出現 not_observed 型錄。cite：BASE §C.1 末條
（經 REV4 §0.1「型錄五名…零變動」承載）；REV4 §1.4 PROPOSAL 行。

### §4.1 Missing 四條件合取（當且僅當**同時**成立）

| # | 條件 | cite |
|---|---|---|
| 1 | `¬OBS_W(S)`——S 在該 window 無 OBS（歸屬面零命中；窗座標 §2） | REV5 §1.2-1 |
| 2 | `DET ∧ SCAN`——detector 存在且掃描完整（BASE M3/M4 原樣） | REV5 §1.2-2（M3/M4 律不動＝BASE §C.2 承載） |
| 3 | `∃ COMPLETION_COVER(S, W)`——明確涵蓋本斷言列之完結證據（§4.2 三形態之一） | REV5 §1.2-3 |
| 4 | S **非**該 completion event 自身之觀察載體（ATTRIBUTION(S,e) 成立 ⇒ S 住 claimed、退出缺席域——REV4 b′ 判別升格為法律本文） | REV5 §1.2-4 |

status **不是閘門、涵蓋才是**；「failed/interrupted run 永不判 Missing」
在 REV5 下成文為：凡無 `COMPLETION_COVER(S,W)` 涵蓋之列，在任何 status
下永不判 Missing——且**現階段 ledger 路徑下逐字為真**（連一個
contract-defined mapping 都不存在）。cite：REV5 §1.4 一致性宣告；
REV4 §1.2 判語（「涵蓋才是」保留條）。

### §4.2 `COMPLETE_COVER(S, W)` 三形態（單一定義點）

| 形態 | 本文 | cite |
|---|---|---|
| 1 Run-terminal | `W == 最後一個 attempted 窗 ∧ ENDED ∧ 最新終態 == done ∧ 正面完成證據`——只關閉該窗；對更早窗**永不回頭**發 Missing | REV5 §2.1 形態 1、§2.2-1（hermes.py:19-22、466-470 載體 FACT 錨在 REV5 本文） |
| 2 Ledger | `∃ landed 完結事件 e：window(e) == W ∧ 契約 mapping(e) ∋ S ∧ S 非 e 自身載體`——**現狀 mapping 不存在 ⇒ not_derivable**；代碼形＝**常量假**（LIMIT-1：無 task_n→step 映射表、無 mapping 載體；非 if-status 偷渡）；發火意圖一律如實降 `not_observed`＋「無完結涵蓋」。**TBD marker: `coverage-mapping: UNDECIDED (owner-pending)`** | REV5 §2.1 形態 2、§1.3-C、§2.2-2；plan §1-A3（常量假編碼＋源碼釘 `grep -rn "task_n\|Task N" argus/deviations.py argus/windows.py` 命中＝零）、§4 Z-L |
| 3 Ended-not-done | **無此形態**——「W 被下一次載入結束」不是完結形態，只定義右界：`¬COMPLETE_COVER ⇒ 該窗 ¬OBS 列如實 not_observed`＋「此窗之後有重載，窗尾未見完結宣告」註記 | REV5 §2.1 形態 3、§2.2-3（CR-4 D 行措辭沿用＝REV4 §2.4） |

缺失即 `¬COMPLETE_COVER(S,W)`，run_status 為何皆同。cite：REV5 §2.1 末。
六行視窗決策表（R1..R6：done 只關尾窗、ledger 需 mapping＋不跨窗借、
下次 load 只結束不完成、未 ENDED 未到期）**逐格引用，不在本檔重寫**
——cite：REV5 §2.3 表本體；plan §1-A0「六行 window decision table」入冊令。

### §4.3 行身分與併表／比較律

| 律 | 本文 | cite |
|---|---|---|
| 行身分 | deviation 列身分＝`(skill_id, assertion_row_key, kind)`；同身分別窗發火→一列多源（§3）；同 row_key 不同 kind→兩列（每列答一個契約問題——正交律在窗粒度之延伸） | REV4 §2.5 律 1 |
| row_key 各面 | 步面＝條目**規範化文本鍵**（lowercase、空白折疊、剝 markdown 裝飾——純字面常式，非 ordinal）；artifact 面＝宣告路徑 token；verify 面＝check_ref（綁定另含 (V,A) 座標）；order 面＝(sha, S≺T) 對（序對天然 version-local，兩版同名序對是兩個規則，永不合併） | REV4 §2.6 條 1／條 3 |
| 比較律 | 跨版「同一步驟」只由規範化文本判，ordinal 不參與；比較結果**只影響併表、不影響判定**（每源仍逐窗逐版各自求值） | REV4 §2.6 條 2；TC-21（REV4 §6） |
| 空窗抑制 | 零命中之窗不發**任何**缺席型列，只在呈現面標「窗未見執行跡象」 | REV4 §2.5 律 2 |
| 同窗律 | Out-of-Order 序對兩端命中必須同屬一窗；跨窗配對永不發火 | REV4 §2.5 律 3；plan §1-A4（flaky 多 green 投影＝TBD-2 叉點） |
| Skipped 律 | `Skipped := ¬OBS_W(S) ∧ FLOW_W(S)`——量詞全在同窗（「跨窗事件不是此處 flow 的證據」）；正面證據、不跨窗借 | REV4 §2.3 Skipped 軸；REV5 §2.3 末「Skipped 律原樣保留」條；REV5 §5-9 |

## §5 verification 三平面欄（(V,A) 面，RunDetail checks 之 additive 派生視圖）

| 平面 | 欄 | 形／值域 | 語意 | cite |
|---|---|---|---|---|
| PLANE-1 | `class(V,A)` | ∈ {S0, S1, S2, S3, S4}，per-(V,A) **恰一值** | 鏈 `S0 ▸ S4 ▸ S3 ▸ S1 ▸ S2`（定義式與互斥性證明零變動）；S0 語意自此明定＝「**至少一次有效 passed**」，不含「全部 passed」 | REV4 §4.1/§4.2（定義與證明）；REV5 §4.1（PLANE-1 條）＋§0.1「零變動」令 |
| PLANE-1→放置 | （投影，非新欄） | S0→Verified 面；S1→`verification_state: unbound`；S4→`verification_state: failed`；deviations[] 發火 ⇔ **S2∨S3** | 放置裁決沿用逐字 | REV4 §4.2 末段；REV5 §4.1 |
| PLANE-2 | `occurrences[]` | 綁定該 (V,A) 之**全部** occurrence 列之多重集；每列含 verdict＋出處 (window, sha) | **永不由 passed 抵銷 failed**——FAIL 列與 PASS 列同列可見；即 §15 conflict law 4A「file tier 不靜音、claim 永不抹除」之驗證面投影（**同一法源，非兩條律**） | REV5 §4.1 PLANE-2、§5-7（同法源宣告） |
| PLANE-3 | `aggregate` | ∈ {`passed`, `failed`, `mixed`, `no-result`}，derived 展示物件 | passed 若 OCC 全綠且非空；failed 若無 passed ∧ ∃failed；**mixed 若 ∃passed ∧ ∃failed**；no-result 若 OCC 非空 ∧ 全 QUALLESS | REV5 §4.1 PLANE-3 |
| PLANE-3 律 | （渲染禁令） | `AGG=mixed ⇒ UI 不得將該面渲染為整體驗證成功`；文案「部分通過（N passed / M failed）」；`AGG=mixed ∧ class=S0` 合法並存（不同物件，無矛盾） | — | REV5 §4.1 律條＋§4.2（鏈不讓步之說明）；plan §1-A5（禁整版全綠＋文案） |
| 承載紀律 | （presence） | PLANE-2/3 ＝ **讀取期衍生** additive 視圖——record 面零動、存量 digest 物理不可能變（§11 discipline） | — | REV5 §6（additive 派生視圖條）；plan §1-A3（「PLANE-2/3 純 derive」） |

`(V,A)` 座標、`R(V)`/`BOUND(A)`/`QUALLESS(O)` 定義式本檔**不重寫**——
cite：REV4 §4.1（定義集）；REV5 §4.1（逐字沿用條）。

## §6 分類器輸出欄（A2 產物 ↔ §1 `declared_steps[]`/`candidates[]` 之座標系）

| 律 | 本文 | cite |
|---|---|---|
| 候選前置 R0 | 編號條目 ≥2、行首 `^\d+[.)] `、fence 外、直接宿主 H2/H3——四樣皆字面，零語義零 LLM 零動詞表 | REV4 §3.2 R0／§3.4；REV5 §3.2 R0（不變條） |
| 匹配律 | Latin＝詞元全等（大小寫折疊）／詞組＝連續詞元序列全等、**永不子串**；CJK＝連字 substring（不對稱性如實聲明）；**驗收措辭（LIMIT-3 逐字）＝「verified for Latin word-boundary corpus; CJK pending」**（TBD-5） | REV5 §3.2 匹配律；plan §0-4、§1-A2 |
| 三閉集 | IN／OUT／Q＝封閉字面集，**逐字沿用 REV4 §3.2、零增刪**；加詞＝契約事件（lint 釘） | REV4 §3.2；REV5 §3.2 卷首、§6「三閉集零增刪」條 |
| 分流 R1..R5 | 結構不滿足→不進分類；IN∧OUT→(ii)（先發制人撤除）；OUT-only→(iii)（零候選、零登記）；IN-only∧(H_qual **或** H_core 命中 Q)→(ii)，否則 (i)；兩集皆 miss→(ii)。Q 域＝標題全文（保守化） | REV5 §3.2 R2..R5（含 `Workflow Configuration`→(ii) 改判＝§3.3 C6 探針腿） |
| 產物面 | class (i)→`declared_steps`；class (ii)→`candidates[]`＋`steps: not_established`；class (iii)→零候選零登記；(ii) **永不進 absent 判定** | REV4 §3.2；REV5 §5-6 |

三閉集字面表本檔不重複貼——正身＝REV4 §3.2 集定義（REV5 §3.2 逐字
沿用令）；改集＝契約事件（REV4 §3.4；plan §1-A2 G-nobranch 條）。

## §7 `[skill]` declared 段形（dataset 粒度 only）

```toml
# $ARGUS_DATA/declared.toml
[skill]
"<dataset_id>" = ["<skill_id>", …]
```

| 律 | 本文 | cite |
|---|---|---|
| 粒度 | **僅 dataset 直列形**——FACT：declared 映射在碼只走 `dataset_id` 粒度（`interpretation.py:26`），`ingest.py:111` 單檔段形無 run 目；run 級細分＝**TBD-4 blocked-on-carrier**，無載體證據不杜撰 | REV4 §5.1（P-S11 FACT）；REV5 §7-5；plan §6-4（「A1 先裝 dataset 直列形」）、§1-A1（`argus/ingest.py` declared.toml `[skill]` 段＝run 目載體解 blocked-on-carrier） |
| 通道形制 | §5 通道形態**逐字沿用**：段＋dataset 優先序＋缺檔＝空集合＋`config://declared` 證據條目；值為 **skill 名**非方法論名 | BASE §C.3 declared 通道條（經 REV5 §0.1「BASE 全部 §A/§B/§C.3-§F 有效前提」承載） |
| 效力界 | declared skill **只定契約存在，不定步驟發生**——永不產生 step 實例（§11「declared 型證據不構成 step」律之鏡像）；TC-19 之 run-declared 臂在 A1 落段之前不可執行（dataset 臂依現行可跑） | BASE §C.3；REV4 §5.1（blocked-on-carrier 改判本體）；plan §1-A1（TC-19「自本刀脫 blocked-on-carrier」） |
| 共存律 | `declared_via=present ∧ detected_via=not_observed` 為合規並列態（TC-3：declared≠detected，step 實例零發） | BASE §C.4；plan §3-A1（TC-3 腿） |

## §8 wire presence 律＋openapi 節（staged，套用暫緩）

| 律 | 本文 | cite |
|---|---|---|
| dark-by-absence | `skill_contracts[]`／`deviations[]`＝RunDetail **optional read keys**；顯形旗標**預設 off**＝鍵整個不出現（非 null、非空陣列）——無載體 run 鍵不出現（鐵律 2／缺席律直系）；famA/famC 金標準 payload 逐位元組同值 | plan §0-2（本設計正身）；BASE §C.1 presence 條；§15 鐵律 2 同款（contracts/semantic-pipeline.md:331-336 慣例） |
| derive 面 | 旗標 off 時組裝器只在 derive 層計算、**不進 wire serializer** | plan §3-A1（golden 不驚動 How 條） |
| RE-PIN 隔離 | 翻旗＋re-pin 表＝**Z-R**（owner 批准 RE-PIN 5 腿後才存在）；本刀／本檔零觸碰 | plan §6-2、§4-Z-R（LIMIT-4） |
| **openapi 套用暫緩** | `contracts/argus.openapi.yaml` 之 schema 節（附錄 A）**凍結為 staged 草稿**——本刀**不套用**。機械理由（如實）：該檔在 `tests/test_storage_migration_v006.py::test_redline_sentinels_unchanged_vs_base` 受**整檔 byte-hash 釘**（`sha256sum` of file），任何新增（縱屬純 additive）皆改檔 hash→該腿紅→須改釘＝RE-PIN-adjacent、超出本刀授權；分解刀已把「openapi 套用 A0 草稿鍵」排入 **A1**（其純 additive＋RE-PIN-not-in-scope 紀律同 plan §1-A1 閘欄）。**schema text in this file (附錄 A) is the authoritative draft**；套用與否 owner 裁。 | plan §1-A0 範圍檔案欄（「本刀 diff＝草稿，套用與否 owner 裁」）＋§1-A1；tests/test_storage_migration_v006.py:307-308（sentinel 本體） |

### 附錄 A — staged openapi 節（供 A1／套用刀原樣搬入；本刀零套入 `contracts/argus.openapi.yaml`）

```yaml
# —— RunDetail.properties 新增兩個 OPTIONAL 讀取鍵（required 清單不動，R7 紀律）——
    skill_contracts:
      type: array
      description: >-
        ADDITIVE (v0.0.11 A0 draft; application owned by the A1 knife under
        the dark-by-absence flag law — plan §1-A0/§8): declared×detected
        contract rows per skill load. Absent == no skill carrier observed
        and none declared (iron law 2 — NEVER an empty array or null).
      items: { $ref: "#/components/schemas/SkillContractEntry" }
    deviations:
      type: array
      description: >-
        ADDITIVE (v0.0.11 A0 draft; read-time derived over the fact stream,
        §11/§15 derivation discipline; the ledger completion arm is
        constant-false dark by law — LIMIT-1/REV5 §1.3). Absent == run
        carries no skill_def (not detected AND not declared) — NEVER an
        empty array or null.
      items: { $ref: "#/components/schemas/DeviationEntry" }

# —— 新命名元件（join the frozen-aggregate exclusion roster as
#    V011_A0_NEW_COMPONENTS — additive defs, absent at BASE, digest NOT
#    re-pinned; same R7 discipline as the v0.0.8.1/v0.0.9 rosters）——
    SkillContractEntry:
      type: object
      additionalProperties: false
      description: skill 契約列（§1）；declared/detected 兩欄正交、永不互推（BASE C.4）。
      required: [skill_id, declared_via, detected_via]
      properties:
        skill_id:       { type: string }
        contract_sha256:{ type: string, pattern: "^[0-9a-f]{64}$" }   # raw 面計算（§1；TBD-6 載體探針先行）
        declared_via:   { type: string, enum: [present, absent] }
        detected_via:   { type: string, enum: [event, not_observed] }
        steps_status:   { type: string, enum: [established, not_established, not_observed] }   # not_observed 面＝步宣稱未觀察到（顯示態非狀態態）——F-2 補 cite（A0-review 12/08 硬性前置，本刀首 commit）：BASE §F TC-1「steps 全 not_observed」＋§C.2「不成立時」欄家族＋REV5 §1.2-3/§1.3；語意正身見本檔 §1 steps_status 行
        declared_steps: { type: array, items: { $ref: "#/components/schemas/DeclaredStepRow" } }
        candidates:     { type: array, items: { $ref: "#/components/schemas/CandidateList" } }
    DeviationEntry:
      type: object
      additionalProperties: false
      description: deviation 列（§4）；行身分＝(skill_id, assertion_row_key, kind)（REV4 §2.5）。
      required: [skill_id, kind, assertion_row_key, sources]
      properties:
        skill_id:            { type: string }
        kind:                { type: string, enum: [Missing, Skipped, "Out of Order", Modified, Unverified] }
        assertion_row_key:   { type: string }
        contract_versions:   { type: array, items: { $ref: "#/components/schemas/ContractVersionRef" } }
        sources:             { type: array, minItems: 1, items: { $ref: "#/components/schemas/DeviationSource" } }
        strength:            { type: string, enum: [confirmed, inferred] }
        sub_state:           { type: string }        # e.g. not_executed / no_result（REV4 §4.3）
        not_observed_context:{ type: string }         # 永不含負面判定字樣（§11 措辭律；BASE C.1）
        observed_evidence:   { type: array, items: { $ref: "#/components/schemas/EvidenceEventRef" } }  # ⋃sources.evidence 便利投影（REV4 §2.6）
    DeviationSource:
      type: object
      additionalProperties: false
      required: [window, contract_sha, evidence]
      properties:
        window:       { $ref: "#/components/schemas/ContractWindow" }
        contract_sha: { type: string, pattern: "^[0-9a-f]{64}$" }
        evidence:     { type: array, items: { $ref: "#/components/schemas/EvidenceEventRef" } }
    ContractWindow:
      type: object
      additionalProperties: false
      required: [load_ordinal, seq_lo]
      description: 'W_k = [rank(L_k), rank(L_{k+1})) ≡ 本欄形——同一物件兩張名片（REV5 §5-5）；seq_hi null ⇒ run 尾開窗（REV5 §5-4）。'
      properties:
        load_ordinal: { type: integer, minimum: 1 }
        seq_lo:       { type: integer, minimum: 1 }
        seq_hi:       { type: [integer, "null"], minimum: 1 }
    ContractVersionRef:
      type: object
      additionalProperties: false
      required: [sha, load_ordinal]
      properties:
        sha:          { type: string, pattern: "^[0-9a-f]{64}$" }
        load_ordinal: { type: integer, minimum: 1 }
    DeclaredStepRow:
      type: object
      additionalProperties: false
      description: class-(i) 條目＝斷言列（REV4 §3.2／REV5 §5-6）；row_key＝規範化文本鍵（REV4 §2.6）。
      properties:
        ordinal:   { type: integer, minimum: 1 }     # 顯示用，永不參與跨版比較（REV4 §2.6 比較律）
        text:      { type: string }                    # 宣告條目原文
        row_key:   { type: string }
    CandidateList:
      type: object
      additionalProperties: false
      description: class-(ii) 如實登記（REV4 §3.2 R3）；永不進 absent 判定（REV5 §5-6）。
      properties:
        heading:   { type: string }
        line_lo:   { type: integer }
        line_hi:   { type: integer }
        item_n:    { type: integer, minimum: 0 }
        sha256:    { type: string, pattern: "^[0-9a-f]{64}$" }
    EvidenceEventRef:
      type: object
      additionalProperties: false
      required: [event_id]
      description: 既有 raw:// 指針法原樣沿用——零新載體（BASE §C.3）。
      properties:
        event_id: { type: string, format: uuid }
        seq:      { type: integer, minimum: 1 }
        raw_ref:  { type: string, pattern: "^raw://" }
```

§5 之 PLANE-2/3 additive 欄（`occurrences[]`、
`aggregate`）屬 **RunDetail 既有 verifications 元件之 nested additive**
——依 REV5 §6「additive 派生視圖」令，其欄形以 §5 為準；openapi nested
節與 §1 之 `steps_status` 細分欄形（三閉集產物）＝**A3/A5 套用刀依
LIMIT-2「本檔欄位清單」為唯一來源**，本刀不自造第二份 draft。

## §9 schema-drift 紀律（A0 凍結判據之機械形）

- 本檔為 owner 可見**單一真相源**：此後任何開發刀 diff 若新增本檔未列
  欄位＝**閘紅**（LIMIT-2 凍結判據，plan §3-A0「LIMIT 對帳」條）。
- 開發刀引用欄位語意時**僅限 cite 本檔節號**，不得在代碼註解／測試文
  重述法律本文（防第二定義點漂移——`_evidence_view` 單點法同款紀律，
  BASE §C.4 規則 ② 之 schema 面延伸）。
- 形態 2（ledger 完結）在本檔之**唯一合法表示**＝常量假＋TBD-1 marker；
  任何刀若使其可發火而無 owner mapping amendment 在檔＝閘紅（LIMIT-1；
  plan §1-A3 源碼釘）。
- coverage 二字在本檔一切文字中自此必須指到**成文映射**，不得指到語感
  （REV5 §1.4 一致性宣告末句）。

## 附：本刀 diff 名冊

| 檔 | 動作 |
|---|---|
| `docs/superpowers/plans/2026-12-08-argus-schema-spec.md` | 新增（本檔——語意正身） |
| `contracts/semantic-pipeline.md` | **僅 EOF append §22**（skill 執行法法律本文，含 E-2 轉入；§15/§18 交叉引用以「pointer lives here」形制入 §22.9，§1–§21 位元組零動） |
| `contracts/argus.openapi.yaml` | **零觸碰**（staged 草稿在本檔附錄 A；機械理由＝整檔 hash sentinel＋plan 把套用排 A1——§8 末條） |
| `docs/superpowers/plans/2026-12-07-argus-v0011-ledger.md` | append 一行刀目 |
| `.superpowers/sdd-v011/a0-report.md` | 新增（回報：what-changed-vs-ruling 表＋TBD register＋sentinel 機械裁決＋provenance 自查表） |
| `argus/**`、`web/**`、`collector/**`、`tests/**`、`docs/ROADMAP.md`、REV4/REV5/BASE 三檔 | **零觸碰** |

— 本刀：A0 Schema 法（docs/contract-text only）；零代碼、零測試執行變更、
零 sentinel 觸碰、零金標準驚動（G-golden 天然 44/44）；LIMIT-1..4 全對帳；
本檔以外無第二定義點。
