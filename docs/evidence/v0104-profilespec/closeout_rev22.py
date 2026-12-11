#!/usr/bin/env python3
"""REV2.2 doc closeout: re-embed §8 toml, §8 prose, §15 annotations, §16 ledger."""
import pathlib
P = pathlib.Path("/workspace/artifacts/argus/docs/architecture/profile-specification-v1.md")
doc = P.read_text(encoding="utf-8")
toml = pathlib.Path("/workspace/artifacts/argus/docs/evidence/v0104-profilespec/superpowers-example.toml").read_text(encoding="utf-8")

i0 = doc.index("## 8. 完整範例")
i1 = doc.index("## 9. 分刀建議")
new8 = ("## 8. 完整範例——superpowers Profile（REV2.2：規則覆蓋版）\n\n"
 "**本範例通過 `tomllib` 解析＋規則覆蓋儀**（`validate_example.py`：正例 0 違規＋"
 "21 條負例全部被抓——每條 FIELD_DOMAINS/L 律/引用矩陣規則都有 must-fail 變體，"
 "覆蓋的是**規則**不是範例本身）。三檔在證據目錄：生成器 `gen_example.py`、"
 "儀 `validate_example.py`、本檔逐字 `superpowers-example.toml`。K2 起本節 TOML "
 "由 FIELD_DOMAINS 單源再驗。要點：fingerprint 帶 `id`（§3.0 可引用）＋"
 "`proof[]`（S6 行級證據）；step=task 節點（`purpose`/`done_when` 引用形）；"
 "跨塊引用全 `kind:id`（`node:plan`、`node:implement`），邊端點裸名；"
 "`carries` 內聯表形三處同構；retry/rollback 源皆 gate（L4）；artifacts 經 "
 "carries 綁 grammar 行（path/line/check/claim/event 五種都上場，script 行以 "
 "`grammar.scripts` 現物在場）。UI 讀法：DAG 主臉＋rail 摘要＋worker 泳道，"
 "全部由本檔投影，零方法論字彙在碼。\n\n```toml\n" + toml + "```\n\n")
doc = doc[:i0] + new8 + doc[i1:]

# §15 M5 annotate
doc = doc.replace(
 "**REPLACED BY MACHINE PROOF** | §8=生成器產出實檔，`validate_example.py` **134 checks PASS**",
 "**REPLACED BY MACHINE PROOF → REV2.2 再升規則覆蓋儀** | §8=生成器產出實檔，`validate_example.py`「134 checks」形已被 §16-P6 取代")

doc += '''
---

## 16. REV2.2 修訂登記（owner brief 12/11 REV2.2，design-only）

| # | 問題 | 裁決 | 位置 | 證據性質 |
|---|---|---|---|---|
| P1 | §2 仍寫「schema 從 `_ROW_SLOTS`＋槽型註解生成」——與 §6.1 FIELD_DOMAINS 單源鏈同檔打架 | **CLEANED** | §2 生成鏈改「lint/schema/prompt 唯一輸入=FIELD_DOMAINS」；等值釘定稿三腿 (a)(b)(c) | 文本矛盾實查（REV2.1 殘留） |
| P2 | presence 與 value_domain 混寫在「四元組」裡；型別無正式定義 | **RESTRUCTURED** | §13 重整：型別系統 9 primitives（str/regex/int/bool/enum/ref/prose/list/table）＋presence 三修飾（required/optional/conditional-on）＋值域檢查僅鍵在時跑；巢狀規範 block>slot>row>field | 設計定案（roster 全欄按此重排） |
| P3 | 引用 kind 缺 line/script/fingerprint；branch/artifact 條件與一般引用無分別 | **COMPLETED** | §3.0 引用矩陣：kind 封閉集 10 值；`edge` 從可引用集**移除**；條件代數統一 condition_ref∈{check,quality,node}（branch 與 artifact conditional 共用）；完成/強制/承載各槽值域逐列 | 設計定案＋VERIFIED（events.py KINDS 九值、ArtifactPayload.kind 非 enum） |
| P4 | S1 寫「非 candidate 必填 reviewed_by」與 S6「proof∨reviewed_by」矛盾；S2/S3 殘「影子面」 | **UNIFIED** | S1 改二選一＋報錯點名缺證行；S2 影子面一詞作廢（candidate=離線評估、development=過渡徽標）；S3 逐條出示 proof/ reviewed_by 滿足形；roster/範例同步（fp +id +proof[]） | 文本矛盾實查＋VERIFIED（superpowers wire golden 行級證據在案） |
| P5 | carries 三視圖不同構（13.4 JSON 面还是 oneOf 手寫形） | **UNIFIED** | 三視圖全同 `{kind, ref}`；JSON 面改為**機械投影示例**（type:object/required/pattern——由表生成，非手寫） | 設計定案（§13.4 重寫） |
| P6 | 「134 checks」只是範例自查——規則無 must-fail 覆蓋 | **UPGRADED** | 規則覆蓋儀：正例 0 違規＋21 負例（每規則一變體）**21/21 caught**；覆蓋矩陣即 gates 輸出 | VERIFIED（本刀實跑） |
| P7 | Step 承載位置未裁決（§1 row3 說 skill_steps、roster 說 nodes——同檔兩源） | **ADJUDICATED** | **Step 正式宣告承載 = workflow.nodes[kind=task]**（+purpose ≤300 D、+done_when[] refs）；輸入/輸出=邊與 artifacts 的反向鍵，不設欄；skill_steps=v1 遺留槽禁混寫；觀測面 StepLayer 一字不動 | 設計裁決＋VERIFIED（StepLayer 欄位實查 step_id/title/status/evidence/observable） |
| P8 | edge id 必要性未裁；可引用行 id 必填與否散落 | **ADJUDICATED** | edge **不設 id**（無引用目標；(from,on) 唯一標識，L5/L6 已保證組內無歧義）；所有可被引用槽（fingerprints/grammar 五行/nodes/artifacts/quality/roles? 名即 id）在 v2 檔 **id 必填**，指向無 id 行=紅；v1 碼形 `slot[index]`（pins）僅限 v1 檔 | 設計裁決＋VERIFIED（碼行無 id 欄、pins 用 slot[index] 形） |

**更正登記（誠實欄）**：REV2.1 roster 宣稱 checks.check 封閉六值——實查碼現物
只有 {build,lint,test} 三值且非 loader enum（開放命名域）。REV2.2 改判：
`check`=格式封閉（kebab）＋cite 必填的**名**欄，不冒充 enum（issue 6「不得
引用未列出的外部詞表」的正確解是**如實宣告開放性**，不是偽造封閉）。
tool/event-ref 同理按格式封閉。

架構六區塊/TOML/E1–E4 不動；擴充計數仍 4；代碼 diff 0；無 RE-PIN；不進 K0。
'''
P.write_text(doc, encoding="utf-8")
from opencc import OpenCC
t2s = OpenCC('t2s'); s2t = OpenCC('s2t')
bad = sorted({(n, c) for n, line in enumerate(doc.splitlines(), 1) for c in line
              if '\u4e00' <= c <= '\u9fff' and t2s.convert(c) == c and s2t.convert(c) != c})
print("scan:", bad, "| lines:", doc.count("\n"))
