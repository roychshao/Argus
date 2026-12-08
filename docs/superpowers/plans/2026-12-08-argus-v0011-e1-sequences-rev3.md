# Argus v0.0.11 — E-1 sequences 設計修訂 #3（DESIGN ONLY，2026-12-08）

Status：**E-1 序列語法 rev3 刀**。owner 12/08 對 REV2
（`2026-12-08-argus-v0011-e1-sequences.md`，tip `d6613f6`）發五項簡令＋
X7 掛帳。本檔依本倉 house 慣例以**新檔就地取代（supersede-in-place）**
REV2 之指定段落——先例＝BASE（`2026-12-07-argus-v0011-tdd-design.md`）→
REV1（`2026-12-08-argus-v0011-tdd-revision.md`）皆為新檔自我宣告取代、
舊檔原封不動。**取代清單（本檔全文取代 REV2 對應段）**：REV2 §3.3
配對算法全節（本檔 §1）、§3.2 強度欄＋§5.1 `strength` 欄（本檔 §2）、
§2.3/§3.1/§3.2 的一切縮寫形與 §4.1 全部規則列（本檔 §3 正身形）、
§4.1 D4 案例定性與 REV1 §4.5 走查宣稱（本檔 §4）、§3.6 artifact 列＋
§4.1 D2-D4 的 artifact 語義＋§4.3 負控制矩陣（本檔 §5）。REV2 其餘
章節（§1 探針、§2.1/2.2 schema 表、§2.4、§3.1/3.2/3.4/3.5 骨架、§5.2-5.5、
§6-§7）為本檔**有效前提**，僅受上述修正。**E-2/E-3 原樣沿用，本刀
零觸碰**（owner 明令）。零代碼、零 contract 套用、零 profile 註冊
（git diff 全 docs，§8.3）。標記紀律：**FACT**＝本盤 file:line 或實跑
探針（`docs/evidence/v011-e1-seq/rev3/`，續 REV2 探針序 P-G..P-L）；
**PROPOSAL**＝建議待裁；**UNVERIFIED**＝本沙箱不可達。

## 0. 結論先行（五項逐裁）

| 項 | owner 判定輸入 | 本刀裁決 |
|---|---|---|
| [1] 合併池 seq 並列 | REV2「UNIQUE⇒全序無並列」在 merged pool 下作廢 | **確認作廢並修**：碰撞源＝occurrence.seq==其 call.seq（FACT P-H，非假想——複合命令實際 1 call→2+ occ）；定 ⊑ 全序＋三律（§1），pairing/視窗維持**嚴格整數 seq**（逐字 legacy），並列只影響 A* 擇一與掃描序（§1.3） |
| [2] 綁定 vs 關聯強度 | `same_command` 不得宣稱 confirmed | **降值成立**：拆 `binding_strength`／`association_strength` 二欄（碼內先例本已混詞，FACT P-J）；純序列語法關聯強度**永不到 confirmed**——same_command 至多 supported；legacy tdd 欄詞彙以別名表凍結（§2.4） |
| [3] 單一可解析語法 | §2 定義與 §4 案例須同形、縮寫清零 | **成立**：grammar.ebnf＋C1-C10 約束（PROPOSAL）；七條正身範例＋五條反例**已在本刀實跑自檢 12/12 綠**（FACT P-L，`selfcheck_validate.py`）；REV2 §4.1 的全部行已重寫為正身形（§3.3） |
| [4] D4 Trunk-Based | 證據只支援「合併後驗證序列」 | **降格＝誠實判定**：更名 `post-merge-verify`，明標 grammar demo、非方法論驗證；四要件缺三又半（§4.2）；倉內無真實 TBT run（P-K），「找到真證據」路徑不存在 |
| [5] artifact 語義 | 先查明再修 D2-D4 | **FACT 定案**：artifact＝**呼叫發出時的寫意圖宣告**（path 級、非寫成功、非內容觀察、無雜湊、無登記表；P-G/P-I）；D2-D4 的 forbid/require 文義全部改「宣告之寫入」，負控制矩陣 3 格改列（§5.4） |
| [X7] | 仍開放 | 本刀**只加對比表不裁**（§7） |

基線（新規實跑 @ `d6613f6`，`baseline.txt`）：golden **44/44**
aggregate `040c9591`（零漂移實證）、對稱 **14**、全盤 **1235+1**；
golden canonical 87 事件 artifact kind 再確認 **0 筆**（§4 第 4 節）。

---

## 1. [1] 合併候選池的 seq 並列——全序重定義與決定性證明

### 1.1 碰撞是什麼（FACT，P-G/P-H）

- canonical 表 `UNIQUE(run_id, seq)` 屬實（`storage.py:141-152`）——但
  其管轄域**只有 canonical 平面**。全庫 DDL 只有五張表
  （raw/canonical/interpretation/activity_index/import_manifest，
  `storage.py:130-182`）：**無 occurrence 表、無 artifact 表**——
  occurrence 列是 `derive_verifications` 的**純記憶體產物**
  （`steps.py:1033-1068`）。owner 簡令「derived records 住不同表？」
  的答案：**不住表，住記憶體，無自己的序**——其 `seq` 欄逐字抄自
  call 事件（`steps.py:1064 "seq": call["seq"]`）。
- 故 REV2 §3.3 的池 `E ← 全流事件 ∪ occurrence 表` 中，並列群
  **結構性地恰好等於** {某個 call 事件} ∪ {該 call 的 0..4 筆
  occurrence}：(i) 兩個不同 canonical 事件永不並列（UNIQUE index）；
  (ii) 不同 call 的 occurrence 永不並列；(iii) 一個 call 可生多筆
  occurrence——`(check, command)` 群迴圈 `steps.py:1047-1049` 對
  每命中 check 各發一列，複合命令真實存在：探針
  `npm run lint && npm test`→**{lint, test} 二列同 seq**、
  `cargo build; cargo test`→{build, test}（P-H 實跑）。
- **REV2 探針 B 的「無並列」宣稱在合併池層級作廢**；REV2 §3.3
  「A*←tier 內 seq 最大者（seq 無並列→唯一）」為本刀必修破口。
  作廢範圍僅此一句——canonical 平面內的全序律原樣有效。

### 1.2 池的全序 ⊑（PROPOSAL）

池成員的排序鍵（tuple 字典序）：

```
rank(p) = ( seq(p) ,                # 整數，canonical 平面內無並列
            plane(p) ,              # event＝0 ＜ occurrence＝1
            idx(p) )                # event 恆 0；occurrence＝在
                                    # occurrence 表構造序中的下標
⊑ ＝ rank 的字典序（全序）          # REV2「先排序後求值」(_seq_sorted,
                                    # steps.py:96-97) 升格為池序
```

- **plane 序律（event＜occurrence，同位置）**：occurrence 是對該
  call 的**裁決註解**——註解住在被註解者之後。先例方向：legacy
  鏈律掃的 pool 是 occurrence 群＋artifact 事件群各自序內取 max，
  兩平面幾何位置本就同點（call 即 occurrence 之錨）。
- **idx 的決定性**：occurrence 表構造序＝
  `sorted(streams, key=流首 seq)`（:1041，流首 seq 互異→全序）×
  流內 seq 升序 × 每 call 依固定元組 `("build","lint","review","test")`
  出列（:1047）——三者全是「存庫事件多重集」的純函數，與輸入
  list 順序無關（twin/meta 查表以 event_id 為鍵，無序敏感）。
  ⊑ 之為全序：同 (seq, plane) 的池成員 idx 互異，同 seq 跨 plane
  各一（每 call ≤1 event＋其自有 occs），故 rank 單射。∎

### 1.3 三律：pairing、視窗、A* 擇一（PROPOSAL 定案文）

- **L-T1（端點判準＝嚴格整數 seq，永不 ⊑）**：可成對 ⟺
  `seq(A) < seq(B)`（整數比較）。逐字 legacy：
  `o["seq"] < green["seq"]`（:1114/:1117）、
  `red["seq"] < a["seq"] < green["seq"]`（:1139）。**推論（新文）**：
  occurrence 與其 own call 事件、或同 call 的兄弟 occurrence 之間
  **永不構成配對**（同 seq）——「A 與 B 同 seq＝同一呼叫的兩面」
  在語法上不可表達，這是特性非缺陷：自己先於自己不事實。
- **L-T2（視窗成員不受並列影響）**：require/forbid 掃描判準
  `seq(A) < seq(C) < seq(B)` 純整數。並列進無窗口的可能性為零：
  端點若是 occurrence，其 seq＝call.seq，窗內掃描的 canonical
  事件（artifact/tool_call/message…）要撞該 seq 即違反 UNIQUE；
  端點若是 canonical 事件同理。故 **⊑ 在視窗語義中無角色**——
  tie 從這裡被結構性排除，不是被規則壓制。
- **L-T3（A* 擇一）**：tier 內 `argmax_⊑ {A : A 命中 before ∧
  clause 相容 ∧ seq(A) < seq(B)}`。tie 群（≤5 成員，§1.1）內
  occurrence 優於其 call 事件（plane 1＞0：更具體的裁決視圖勝出，
  與 X1「同一張表」律同向），兄弟 occurrence 取 idx 最大（構造序
  最後＝該 call 之 check 名冊字母序末位，固定）。池非空時 argmax
  唯一（⊑ 全序）∎ REV2「無並列→唯一」的證明了無條件改寫為
  「全序→唯一」。

### 1.4 重放決定性（含亂序 ingest 邊界，owner 明令證明）

- **導出面（本語法的領域）**：同一存庫 canonical 集合 → 池、⊑、
  三律輸出**逐欄同列**；把餵給 deriver 的 input list 任意洗亂 →
  byte-identical（_seq_sorted 正規化＋§1.2 idx 論證）。測：M3′/M10。
- ** ingest 面（邊界如實）**：seq 是**入庫序**非因果序——importer
  R4 依 (occurred_at, 原生列序, 列內位) 賦值（`importer.py:46-48`），
  live 臂依 hook 到達計數器（`collector/mapper.py:295-297`）。遲到
  ingest 讓 seq 偏離「事件實際發生序」——**所有平面共用同一座時鐘
  （入庫序），故本律不新增分歧**；序列規則的每條宣稱都讀作
  「A 先於 B **被觀察到**」。宣稱強度因此天花板＝§2 階梯，永不因
  排序而升。
- **複合命令的 tie 群重放**：同一 call 的多 occurrence 在重放中
  成組移動（idx 由構造序決定，構造序由存庫決定）——無「重放後
  兩兄弟交換位置」狀態。測：M9。

### 1.5 REV2 演算法文之取代（對照，PROPOSAL）

```
REV2 §3.3（作廢行）：  A* ← tier 內 seq 最大者（seq 無並列→唯一，探針 B）
REV3 §1.3（正身）：    A* ← tier 內 ⊑-最大者（⊑ 全序→唯一，§1.2；
                              並列群只可能＝{call ∪ 其 occs}，P-H）
REV2 §3.3 第 278 行（E ← _seq_sorted(全流 ∪ occurrence 表)）保留，
其中 _seq_sorted 讀作「以 ⊑ 排序」。
```

---

## 2. [2] 綁定強度 vs 關聯強度——拆欄與誠實階梯

### 2.1 現碼已在同一詞下住兩義（FACT P-J）

| 詞 | 路徑 | 語義 | 碼 |
|---|---|---|---|
| `evidence[].strength` | wire | **綁定**：這條 result 是不是那條 call 的回答 | :729/:756/:1091/:1099 |
| `tdd.strength` | wire | **關聯**：這兩個端點是不是同一件事的兩段 | :1136/:1144-1149/:1156 |

同一個 "confirmed" 一處有據（id 級）、一處無據（內容相同≠因果）
——REV2 強度欄表把後者標 confirmed 屬**過度宣稱**，本刀廢止。

### 2.2 binding_strength（call↔result 孿生強度；語義不動）

| 值 | 取得條件 | 語義 | FACT |
|---|---|---|---|
| `confirmed` | tool_call_id 相同（live metadata 或 twin 列 id） | 「這條結果**屬於**那條呼叫」有 id 級身分證據 | :719-720, :733-736, :743-756 |
| `inferred` | name-FIFO 遞補配對 | 同工具先出先配的候選歸屬 | :758-764 |

id 是流內**顯式交叉引用**——確認的是事件圖的邊，不是意圖。此欄
`confirmed` 保留正當性，不需降值。

### 2.3 association_strength（before↔after 配對強度；新階梯）

| 階 | 取得條件（純序列語法內） | 語義陳述 |
|---|---|---|
| `candidate` | 任何鍵相容配對（ladder 任一 tier 命中）——**無窗內內容證據也到此階** | 「先後順序＋鍵形相容，值得同欄呈現」 |
| `supported` | (equality-on-command ∧ `between.require` 命中 ∧ context 過閘) ∨ (tokens/欄位等值鍵 ∧ require 命中 ∧ context 過閘) | 「內容同一或內容重疊，**且**視窗內有宣告變更證據」 |
| `confirmed` | **純序列語法不可達**。取得條件＝端點間存在**非衍生之顯式交叉引用**（任一端 metadata 帶對方 event_id／共享 correlation id，且該欄為來源原生非推導）。四域無一有此欄（FACT：metadata 鏡像欄集 `steps.py:733/:743`、events.py:187 無此物） | （保留定義，本刀**不發語法**——見 §8.2 拒增清單） |

**REV2 四檔糖降值對照**（§3.2 欄表之取代）：

| 檔 | REV2 標 | REV3 標 | 理由 |
|---|---|---|---|
| `same_command` | confirmed | **supported（須 require 命中）／candidate（無 require 或 require miss）** | 命令位元組相同證「同一意圖被重發」——**不證**兩端構成因果鏈；legacy 拿它換 confirmed 是把 binding 語氣借給 association（:358-362 混詞，P-J） |
| `same_target` | inferred | candidate | token 重疊＝相似候選，已是下界；require 命中可升 supported |
| `same_context` | inferred | candidate | REV2 自標「位置證據不證同一件事」，詞卻掛 inferred——併入 candidate 與 :1140-1148「斷鏈降級」語氣一致 |
| `unscoped` | inferred＋complete=false | candidate＋complete=false | 同上 |

**complete 旗標與 strength 分離不動**（REV2 §3.4 不對稱律原樣：
require-miss→降解列不滅列；forbid-hit→零列）。strength 描述的
是「為何相信這是同一件事」，complete 描述「因果中間件齊不齊」
——兩軸正交，欄也照兩欄發。

### 2.4 legacy 詞彙別名表（X1 複寫釘的橋；凍結）

引擎新欄 `association_strength` 投影到舊 wire 詞的唯一映射：

| association_strength | legacy `tdd.strength` 詞 |
|---|---|
| supported | "confirmed" |
| candidate | "inferred" |

`tdd.strength`、`evidence[].strength` 兩條 wire 路徑**位元組凍結**
（golden `040c9591` 自證）；新 `sequences` 欄只用新詞。X1 雙面釘
（REV2 §5.4 第 3 步）加一條斷言：投影函數單射且全像於上表，
任何「在 tdd 欄改用新詞」的提議＝RE-PIN 事件，不屬於實作刀。

`SequenceObservation`（REV2 §5.1 修訂）：`strength` 欄一拆為二
——`binding_strength`（端點若含 occurrence 才有值，否則欄缺席）
＋`association_strength ∈ {candidate, supported}`（closed，本刀
不發 `confirmed` 值入型別，值域註釋引 §2.3 保留階）。

---

## 3. [3] 統一語法——單一 EBNF、零縮寫、可自檢

### 3.1 縮寫肅清清單（FACT：REV2 內文逐一點名）

| REV2 處 | 縮寫 | REV3 歸宿 |
|---|---|---|
| §4.1 各行 occurrence 端點 | `{ occurrence: { verdict: failed, command: {match:…} } }` 欄即鍵 | 改 predicate 正身 `{occurrence: {where:[{field,op,value/pattern}]}}`；列為反例 `neg-shorthand-sugar`（必拒） |
| §4.1 D1 tier 列 | `b_key: 同` | 全文重寫（字面 regex 重複）；「同」是散文不是語法 |
| §3.2/§4.1 | `tokens(default=_TARGET_RE)` | 語法**無 named-regex 常量**：legacy 律以字面 pattern＋cite 入列（§3.2 C5）；anti 走私＝cite 釘出處 |
| §4.1 各行 | `pattern: <_CODE_EXT_RE 逐字>` 佔位 | 全部展開為字面 regex（examples 檔） |
| §3.1/SQ-4 | `between: <predicate>` 而 §4.1 用 `{event:{…}}` | require/forbid 取 `<endpoint>`（雙平面皆可，C6）；兩處統一 |
| §2.1 | `row: <checks 表引用>` | 正身 `{field: row_hit, op: eq, value: <row-id>}`（僅 occurrence 面，C4） |
| §4.1 D4 | `ref: publish-then-verify`（未定義） | 正式產生式 `<ref-rule>`＋C7 展開律（DAG、改名深拷貝） |
| §3.2 | `const(<str>)` 保留字 | 產生式存在、註冊期拒絕（C8）——「保留」從散文變 lint 可驗 |
| §3.1 | `between: {require?, forbid?}` 的缺鍵與 `absent` 二形並存 | C9：規範形＝鍵缺席；`absent` 字面值為手寫列的可讀同義形，lint 歸一 |

### 3.2 語法本體

EBNF 全文＝`docs/evidence/v011-e1-seq/rev3/grammar.ebnf`（PROPOSAL
標記於檔內；產生式＋約束 C1-C10 逐條編號）。設計要點（正身於檔，
此處只列法律）：

- **規則列閉集**（C1）＝rule/before/after/associate[/between]/cite
  ——REV2 的殭屍鍵 `repeat` 由閉集機械拒收（反例 `neg-unknown-key`
  已跑綠），「定律進算法不進宣告」的律**升格為 lint 事實**。
- **雙平面欄位閘**（C3/C4）＝§2.2 表（REV2）的代碼形：event 面禁
  `verdict/row_hit`，occurrence 面禁 `kind/payload.*`；反例
  `neg-key-in-event-payload-path` 已跑綠。
- **排序欄無產生式**（C3）＝REV2 §2.4「occurred_at 不可進排序位」
  的結構履行：語法裡**沒有**能放時間判準的槽——lint 不再需要
  主動封鎖，無位可堵（M8 測的不再是「封鎖存在」而是「槽位不存在」）。
- `seq` 僅可 eq/in 內容匹配、禁作配對鍵（反例
  `neg-seq-in-ordering-slot`）——§1 的 L-T1 由演算法承擔，不洩入
  宣告面。

### 3.3 四域＋附錄規則列之正身（全部 ≡ examples 檔條目）

`grammar_examples.yaml` 七條正身列（D1 內建列 row_hit 形、D2、D3、
D4 `post-merge-verify`、ref 列、SQ-4、**occurrence-in-window 新例**）
——**檔內容即宣告面全文**，本檔不再重複貼 YAML 以免雙源漂移；
REV2 §4.1 的六個代碼塊以該檔為唯一正身，其與 REV2 內文的語義差異
只有：D1 的 confirmed→supported 措辭（§2）、D4 更名（§4）、
artifact 子句註釋（§5）。新增的 `occurrence-window-between` 例
演示 C6（視窗端點可 occurrence）並作為 §1 tie 測試語料的規則。

### 3.4 自檢設計（grammar-then-example；實作刀驗收件）

- **設計時已跑**：`selfcheck_validate.py`（同目錄）＝ grammar 產生式
  ＋ C1-C8 約束的結構驗證器；對 examples 檔 12 條（7 正 5 反）
  **實跑 12/12 綠**（FACT P-L）。此腳本＝驗證器草形，律的權威
  在 grammar.ebnf，腳本若有出入以 EBNF 為準（漂移由下方驗收件殺）。
- **實作刀驗收件（ acceptance test 全文為設計約束）**：
  `tests/test_v011_e1_grammar_selfcheck.py`——

  ```python
  # 消費兩檔（docs/evidence/v011-e1-seq/rev3/），無內嵌資料：
  # 1) load grammar_examples.yaml；逐條 value 餵 registration lint
  #    （lint 由 grammar 產生式表驅動，即 selfcheck_validate.py 的
  #    正式化移植，函式名錨 _check_rows 遞歸）
  # 2) expect: pass 的條目必須 register() 綠；expect: fail 的條目
  #    必須 ValueError 且訊息含約束號（C1…C8）
  # 3) 錨定律：profile 宣告檔（fakeci fixture, REV1 §4.3）裡的
  #    每條 sequences 規則列，須能在本 examples 檔找到同構正身
  #    （形＝結構同，regex 字串可不同）——防「文件範例過、真檔掛」。
  ```

- **單一真相源律**：設計文件引用規則列時**只準連結/指名 examples
  檔條目名**，不準在散文中重寫 YAML——REV2 §4.1 的漂移教訓
  （散文縮寫與形式槽欄各長各的）由本律根除。

---

## 4. [4] D4 降格——「合併後驗證序列」，不是 Trunk-Based 驗證

### 4.1 判定（PROPOSAL 定案文）

REV2 §4.1 的 `merge-clean-to-main` 宣稱承自 REV1 §4.5「第四方法論
走查」。**降格**：規則列更名 **`post-merge-verify`**（examples 檔
已釘），其 `cite` 欄宣告自身＝「語法形態展示：合併→主線變綠的
序列陳述」，**不是** Trunk-Based Development 作為方法論的驗證。

### 4.2 為什麼誠實答案只有降格（要件事實表）

Trunk-Based Development 的方法論內涵（文獻通說四要件）vs 本事件
流形／本語法可證性：

| TBT 要件 | 序列語法能不能說 | 缺口 |
|---|---|---|
| 無分支（或存活期極短的分支）直接推 trunk | **不能** | 「不存在分支事件」是全 run（乃至跨 run）的**全稱否定**；本語法每條規則＝單 run 內**存在式**陳述（REV2 §3.3 求值域），且 absence 無證據面（鐵律 2 反方向：沉默非宣稱） |
| 小步、高頻合併 | **不能** | 需要計數＋頻率：語法無 `min_count`/跨 run 聚合（REV2 §5.5 已評估不發；跨 run 更屬另一平面） |
| main 恆綠**政策** | **不能** | 政策＝跨 run 不變式，sequences 欄逐 run 求值，無全稱量詞 |
| 合併後立即主線 CI＋禁中間直改 | **能**——本規則列恰好說這個 | 中間直改還受 §5 的「僅宣告面可見」限制 |

倉內真實證據：無（P-K：87 條 golden 事件零 artifact、零 merge
run；X10 已帳「本倉無此類 run」）。找證據路的產出＝「找不到」
屬實錄。**故降格是唯一誠實裁決**；把「通用語法表達得出這個形」
當成「方法論被驗證」正是 REV1 §0 紀律自我警告的錯誤形態——
本刀如實自我點名（能力面≠證據面）。

### 4.3 相干修正

- REV1 §4.5「第四方法論走查」句**重讀為**：展示通用語法可表達
  他法論形態之**一個序列片段**（grammar 普適性演示），不構成
  該方法論之驗證；X1 零核心 diff 走查的共用性論證**不受損**
  （其對象從來是「引擎不需改行」非「TBT 為真」）。
- `trunk-release`（D2 列之 ref  reuse）更名 `release-reuse-demo`
  並保留——其宣稱「跨規則列形複用」仍是語法事實（C7 正身）。
- 負控制 N7 措辭改（矩陣見 §5.4）。

---

## 5. [5] artifact 語義稽核與 D2-D4 再裁決

### 5.1 FACT 稽核結論（P-I/P-G 全文，此處定案文）

artifact 事件＝**「某呼叫宣告它要對該路徑作寫入」之來源主張**，
發出時機＝呼叫**發出時**（live 臂：`pre_tool_call`，工具尚未執行
`collector/mapper.py:212-233`；歷史臂：assistant 列 tool_calls 展開，
列尾附著 `backend/normalizers/hermes.py:358-381`）。組成律：

| 假設語義 | 稽核判定 | 據 |
|---|---|---|
| 檔案寫入**成功**被觀察到 | **否** | artifacts_grammar.py:20-24 明文「never a claim the file was created successfully」；成功判定住 tool_result 配對 |
| 內容雜湊／內容觀察 | **否** | payload 實產＝{path, artifact_kind:"file"}（:101-106）；`summary` 欄**宣告有、發出站點無**（grep 兩臂零發出，events.py:84 閉集內幽靈欄→新增帳 X12） |
| 登記／意圖之外的機制 | **否** | 無 artifacts 表（P-G）；無 registration hook |
| 覆蓋面 | **僅 ARTIFACT_TOOLS 表內寫語義工具**（write_file/patch/write/edit）；`execute_code: ()` ＝**表內明文負例**（:40-47）——經 execute_code/redirect 落盤的檔案**在 artifact 平面永不可見**（不抽不猜律的代價面，先例註解已在案） | FACT |

### 5.2 D1-D4 逐列再裁決（修文義、不修機械）

| 規則 | 子句 | REV2 讀法（默認） | REV3 正字讀法 | 機械變了嗎 |
|---|---|---|---|---|
| D1 fix-chain | require artifact∈窗 | 「窗內檔案變過」 | 「窗內有**宣告之**程式碼寫入」——與 legacy 一致（links.artifacts 詞標本就 inferred，:1151-1154；X1 複寫**無感**） | 否 |
| D2 publish-then-verify | forbid artifact@發佈物 | 「發佈物沒被改」 | 「發佈物無**宣告改動**」＋殘留假設登記：不可見寫入（execute_code 臂）逃過 forbid→**假綠面**存在，列為該規則前提而非隱含事實 | 否（文＋cite 欄改） |
| D3 write-doc-then-linkcheck | require git ∧ forbid artifact@源碼 | 「中間動過碼就作偽」 | 「中間有**宣告之**源碼寫入即作偽」 | 否 |
| D4 post-merge-verify | forbid artifact@源碼 | 「合併後直改碼被抓」 | 「合併後直改碼**且經宣告面寫入工具**才被抓」；疊加 §4 降格＝雙重收窄，本列語義最終讀作「合併→主線綠→中間零宣告寫入」三段序列形 | 否 |

### 5.3 D1 補強事實（對 X1 有利）

legacy red→green 的「變更證據」在碼內**本來**就是 artifact
宣告掃描（`_code_artifacts` :768-779，path 過 `_CODE_EXT_RE`）——
本刀沒有改變任何被複寫行為，只是把既有事實**寫進規則列的
cite 欄**（examples 檔已釘）。幽靈欄 `summary` 匹配性：grammar
可引用（閉集內）但**永不命中**（無發出者）——lint 期 WARN 註記
入實作刀帳，不封欄（封欄＝新語法特徵，§8.2 拒）。

### 5.4 負控制矩陣（rev3 版；變更格標 Δ）

| # | 語料 | 規則 | 預期 | 殺什麼假設 | rev3 態 |
|---|---|---|---|---|---|
| N1 | 失敗在**他**群，相似命令 | D1 tier-2 | complete=true∧candidate（原「inferred」併入 candidate 詞，§2.3） | 「只有同字串命令才算鏈」 | Δ（措辭） |
| N2 | 從無失敗直接綠 | D1 | 零列＋projection 相容 green-only | 「綠必帶紅」 | 不變 |
| N3 | publish v1.2.3 ∧ verify @1.9.9 | D2 | 零列（token overlap 空） | 「時間近就算同物」 | 不變 |
| N4 | publish；**宣告改發佈物**；verify | D2 | 零列（forbid-hit＝作偽） | 「forbid miss 也只是降級」 | Δ（「改」→「宣告改」；殘留假設見 §5.2 行 2） |
| N5 | write x.md；linkcheck 只提 y.md | D3 | 零列（非對稱鍵 miss） | 「同流就算關聯」 | 不變 |
| N6 | write x.md；commit；**宣告寫 src/a.py**；linkcheck | D3 | 零列 | require∧forbid 獨立性 | Δ（同 N4 措辭軸） |
| N7 | merge；**宣告寫 src/z.py**∈窗；ci pass | post-merge-verify | 零列——ci occurrence 仍上 verifications 面（FACT 閘不受規則作偽波及） | 「斷言失敗連事實都抹掉」＋「**方法論宣稱＝語法能力**」（新，§4） | Δ（更名＋語義軸雙殺） |
| N8 | spawn w1；w2 先工作 | SQ-4 | w1 首個 work 才成列 | 「同 run 即同情境」 | 不變 |
| **N9（新）** | 單一 call `npm run lint && npm test` 生二 occurrence 同 seq；規則 before 匹配 event 面 tool_call、after 匹配其一 occurrence | tie 規則（examples `occurrence-window-between`） | **無配對**（L-T1 同 seq 拒配）＋A* 若涉及則 ⊑ 擇 occurrence——零列、不零亂 | 「合併池並列時輸出靠運氣」 | 新（§1 測試軸） |
| **M9-M11（正測試）** | M9＝tie 群重放（call 生 2+ occ）行集恆等；M10＝shuffle 後 A* 恆同（⊑ 論證）；M11＝跨平面同 seq 端點拒配（L-T1 機械腿） | — | — | §1.4 三臂 | 新增入 REV2 §5.3 表尾 |

矩陣變更摘要：**變 5 格**（N1/N4/N6/N7 措辭或語義軸＋N9 新增），
**未變 4 格**（N2/N3/N5/N8）；M 表加 3 行。§1 與 §5 各自推動的
變更在此合流——每格可回指本檔段號。

---

## 6. before/after 差異摘要（對 REV2；逐項）

| REV2 段 | 改動 | 本檔 |
|---|---|---|
| §3.3 配對算法＋「無並列」證明 | 作廢並重定義：⊑ 全序、L-T1..3、決定性證明重釘（含 ingest 面邊界） | §1 |
| §2.1 表 `strength` 欄＝binding、§3.2 表強度欄＝association 混用 confirmed | 拆欄＋階梯（confirmed 於關聯面撤發）＋legacy 別名表 | §2 |
| §2.3/§3.1/§3.2/§4.1 縮寫語法 | 單一 EBNF（C1-C10）；全部行重寫正身；12 例自檢已綠；驗收件設計定案 | §3 |
| §4.1 D4 案例＋REV1 §4.5 走查定性 | 降格 `post-merge-verify`；要件表；能力面≠證據面自我點名 | §4 |
| §3.6 artifact 退化列＋D2-D4 語義 | 寫入→**宣告**定案；四列再裁決；幽靈欄 summary 入帳；N 矩陣 Δ5 格 | §5 |
| §5.1 SequenceObservation | strength→binding_strength＋association_strength（值域封 {candidate,supported}） | §2.4 |
| §4.3 負控制表 | 見 §5.4（唯一機械新增：N9/M9-M11 屬 §1 證明臂） | §5.4 |
| §1 探針、§2.2 schema 表、§2.4、§3.1-3.2/3.4-3.5 骨架、§5.2-5.5、§6-§7 | **不動**（前提有效） | — |

## 7. X7 對比表（僅比較，不裁——owner 明令）

| 維度 | 超集投影（REV2 §3.3 建議） | `b_scope: latest_answered_per_group` 鍵 |
|---|---|---|
| 表達 | 引擎對**每個**命中 B 發列；tdd 欄＝輸出在 per-group max-seq 投影下的像 | 規則列自帶參數，引擎**只在**每 (check,command) 群取最後有答覆者發列 |
| 行為差 | 中間 green 的配對列**存在且可追溯**（多行上屏） | 中間 green 列**從不存在**（不可追溯，非「被藏」） |
| 兩制可分辨案例 | 同群 `fail→修→綠1→又壞→修→綠2`：超集出 2 列（綠1 行讓「修好又壞」軌跡可見——flaky/regression 偵測面）；b_scope 出 1 列 | 同 corpus 二者對 legacy tdd 欄**同解**（投影/過濾皆複寫單列宣稱） |
| 遷移成本 | 引擎零參數；tdd 組裝碼(:1108-1160)→投影純函式，同 commit 雙面釘 | 新槽鍵＋lint＋每 profile 要選值；X1 釘需加「b_scope 選 none 即退化為超集」腿 |
| 複雜度面 | +1 純函式（投影）；輸出行集變大 | +1 methodology 形參數進宣告面——**核心讀它即方法論分支**，與零核心分支律相抵，除非群定義(check,command)搬進宣告資料位（多兩處遷移） |
| 錯誤代償不對稱 | 選錯→UI 噪音（多行，事實在） | 選錯→**證據消失**（列不曾存在，無法事後撿） |
| 本刀立場 | 維持 REV2「建議超集」**不變且不推進**；X7 仍 open，待實作刀前 owner 裁 | |

## 8. 開放、拒增、紅線

### 8.1 開放帳（續 X 序）

| # | 項 | 去向 |
|---|---|---|
| X7 | §7 對比表（本刀僅比較） | 實作刀前 owner 裁 |
| X12 | `artifact.summary` 宣告於閉集、零發出者——幽靈欄 | 實作刀盤點：或補發出站點（新 emit＝新事件語義，須 owner 批）或 RE-PIN 清欄（觸 contracts）；本刀只登記 |
| X13 | D1 內建列 `row_hit` 的 row-id 存在性需與 `check_grammars` 登記表對查（自檢器以 stub 略過） | 實作刀 registration lint 補腿 |
| X14 | examples 檔 `test-observed` 係引 `VERIFICATION_PATTERNS` 鍵名作示形 row-id——真名冊由實作刀釘 | X6/X10 律沿用（補 cite 律不動） |
| X4/X10/X11 | REV2/REV1 沿帳（跨 carrier worker 欄、域詞表無真樣本、共享 occurrence 表面代價） | 原樣掛帳 |

### 8.2 誘人擴充之拒增清單（owner 明令逐項記錄）

| 想加的 | 為什麼不加 |
|---|---|
| correlation-id 匹配欄（升 confirmed 的那把鑰匙） | 四域無載體（§2.3）；加欄＝先於需求的語法開口；**定義其 earn 條件即可**，產生式等真住戶 |
| `min_count`／計數視窗 | TBT 高頻要件暴露其誘人（§4.2）——正因如此才不能順手加：跨 run 聚合非本平面 |
| 具名 regex 常量表（`legacy_target` 之類） | 雙源漂移＋走私 tdd 形進他域路徑；字面＋cite 已足（C5） |
| `kind` 匹配欄位（禁後想開「可開」口） | §2.4 無排序槽＝結構保證的兌現形式；開口即自毀 |
| artifact `summary` 欄發出/封鎖 | 幽靈欄修復屬實作刀+owner（X12），設計刀只登記 |
| occurrence 持久化表 | §1.1 判定＝不需要；引入第二張表反而**製造**真並列序難題（與簡令 [1] 修好的東西同款） |
| injective/單射配額、`chain_of` 遞移鍵 | REV2 §5.5 判定原樣維持 |
| tie-break 可選策略參數（plane-precedence 開關） | 開關＝決定性之敵；§1.2 律全域唯一，無值可選（殭屍鍵同款死法，REV2 對 repeat 的判例自我適用） |

### 8.3 紅線自證（docs-only）

- 觸碰檔全集（＝git diff 名冊）：本檔、
  `docs/evidence/v011-e1-seq/rev3/`（baseline.txt、probes.txt、
  grammar.ebnf、grammar_examples.yaml、selfcheck_validate.py）、
  `docs/superpowers/plans/2026-12-07-argus-v0011-ledger.md`（本刀行）。
  **代碼/contracts/openapi/web 零觸**；REV2/REV1/BASE 檔零觸（取代宣告
  住新檔，house 慣例）；探針全為唯讀 throwaway（P-H 匯入
  `argus.steps` 於記憶，P-L 自檢器只讀 evidence 檔），repo 無殘留。
- 基線：tip d6613f6 新規實跑 golden 44/44 `040c9591`、對稱 14、
  全盤 1235+1（baseline.txt）。
- opencc：新增內容零簡體（s2t 反查記錄附 report）。
- 批准邊界：§1 三律/§2 階梯與別名表/§3 全部產生式/§4 降格/§5 正字
  讀法＝**PROPOSAL 待 owner 裁**；X7 依令只表態對比；本刀不翻旗、
  不實作、不註冊。

---

## 9. 複合命令扇出律（L-T4／C11）— A4 修正輪 1/5（12/08，F-A4-R1）

獨立審刀（`sdd-v011/a4-review.md`）以構造語料證明：舊 ladder 的
tier-0（legacy `same_w`）由 deriver 逐 (check,command) 群迭代而**天然
帶有的群範疇**，在宣告式行列中遺失——同一條命令宣告 ≥2 個 check 時，
無 check 閘的 command-equality 池會以兄弟群的紅壓過本群的紅（E7 翻
red id；E8 翻 cycle/links/status）。**舊行為必須有新家**（col-1 判則
字面），本節即該新家，且以**通用序列語義**落地，非鏈法專用分支。

### 9.1 律文（L-T4，定案文）

- **複合身份鍵扇出**：一條命令宣告多個 check 時，配對評估**逐 check
  扇出**。群範疇住在**宣告資料**裡——`<clause>` 的 `a_key`/`b_key`
  可為 `<keyexpr-list>`（語法修訂：新增產生式＋C11：兩側同元數、
  巢狀非法、純量＝元數 1）；clause 對 list 的判準＝**各元件判準的
  合取**（equality：逐元件集合相等；overlap：逐元件交集非空）。
  引擎內部**零群狀態**：配對算法仍是那一套 ⊑/tier/窗（X1 無第二
  引擎；X3 方法論詞零進核心——扇出由資料說話）。
- **正身落點**：`fix-chain-builtin` tier-0 鍵＝
  `[command, {field: check}]`∧`context: same_stream`（舊 `same_w` 的
  逐群迭代即此鍵的像）；兄弟 check 照舊落 tier-1（`similar` 正身，
  overlap/same_stream），跨流照舊 tier-2/3——**四層階梯與舊 ladder
  逐臂對映不變**，本輪只補 tier-0 缺的那個閘。
- **驗證面**：雙路徑探針（old ladder 逐字抽出 vs 引擎）E0–E8 **全數
  OLD==NEW**；E7/E8/E2 語料已 **pytest 化入冊**為永久回歸腿
  （`tests/test_v011_e1_sequences.py` L-T4 家族＋X1 泛用性腿＋C11
  註冊拒收腿）。revert-mutant（tier-0 退回純 command equality）→
  E7/E8 腿**紅**＝釘真身（賬面 FIX ROUND 1/5 行）。
- **同步面**：EBNF（`<keyexpr-list>`＋C11）、`grammar_examples.yaml`
  d1 條目 tier-0 鏡像、selfcheck 12 例冊**不動**（d1 仍 expect:pass，
  等形釘 `_shape` 對帳綠）。

### 9.2 union-max 邊之更正（取代原報告的方向錯誤宣稱；INFO）

原刀報告（`sdd-v011/a4-report.md` equivalence-scope 第 1 條）把
union-max/cross-tier 發散形的方向**陳述相反**。實情＝該邊**可證明不可
達**：與 green 命令相等的候選，其 target-token 集**恆等於** green 的
——tokens 非空時它必然同時命中 tier-2（overlap/any），而舊 cross 臂
的並集池與 tier-2 集合相同、擇大同值；tokens 為空時兩個 overlap tier
恆空，判準落 tier-3＝舊 cross 的命令相等面。兩形下
「first-satisfied-tier vs 並集單 max」皆**產出同一 RED**——無行為差、
無披露債。本節以本段文字取代該宣稱（原報告檔不改，錯誤以本更正為準）。

原報告「compound pairs 落 tier-0、僅強度詞之差」一條亦由本輪**升級為
完全等價**：E2/E4 雙路徑實跑逐欄同值（強度詞發散隨 tier-0 補閘而
消失——它本來就是缺閘的症狀，非階梯語義差）。
