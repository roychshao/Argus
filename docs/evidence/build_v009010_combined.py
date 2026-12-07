#!/usr/bin/env python3
# Argus v0.0.9 + v0.0.10 合併報告刀 — HTML/PDF 產生器（自包含、可重跑位元組相同）
# 用法：python3 docs/evidence/build_v009010_combined.py
# 重跑條件：兩分支 tip 與全部截圖檔如本腳本宣稱；任何產品碼移動＝本檔作廢須重釘。
import base64, hashlib, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_HTML = os.path.join(ROOT, "docs/evidence/argus-v009-010-combined-report.html")

# ------------------------------------------------------------- pins ----
# 重釘刀四（12/07，v0.0.10.1 插版落地）：owner 12/07 歸屬裁決「歸屬0.0.10.1」——批准後
# 刀群 M6–M9＋P-093/P-094（＋P-094 閉刀 41bc05d＋docs 80b3b88、ROADMAP v0.0.11 開節
# cadfbbd、插版 trio 1a8e13a、收口 docs eb71cc3＋ledger ad32c34、golden 佐證 9f3cdaa）
# 以 patch-insert 入版＝tag v0.0.10.1（本地 annotated，peel＝9f3cdaa＝heads/v0.0.10 現
# tip）。四部表 owner-pending 列轉 CLOSED；刀三原文如實保留於 git 歷史。
# 重釘刀三（12/07，M9 Relations fold＋U1 六面figure重拍吸收）：於刀二基礎上新增
# untagged 批准後刀 M9（086c49a，web面 fold＋evidence面）；tip10 改釘 = M9 代碼刀
# tip（本刀自身 docs-only 落地由逃生門放行）。刀二原文如實保留於 git 歷史。
# tip 復核改 peel 形（分支與 tag 同名＝rev-parse 歧義會讀到 tag 物件 sha；
# v0.0.10.1 無同名分支，但照慣例統一 peel 形復核）。
PINS = dict(
    tip9="aca24385dfc56a6390bbfc10b0affd53915d6ba9",          # tag v0.0.9（peel）
    tag10="ec4c1b5bcc99b89ee50c58424e15e5a05c272401",          # tag v0.0.10（peel＝批准血統）
    tag101="9f3cdaadc195e683d43f214d63b04b3449174958",         # tag v0.0.10.1（peel＝插版收口 tip）
    tip10="9f3cdaadc195e683d43f214d63b04b3449174958",          # heads/v0.0.10 分支 tip（盤上現況＝v0.0.10.1 tip）
    openapi="bfea40b99ea4e57d8f5cb1df9742d2ddcacff69228f4a0ec216bf4f9a181ec3b",
    appbase9="d1d73847ae30ff4f230a712ac01f62f6af9c1d7135f1943a9679106e5cd19590",
    appbase10="e70d78ea51d782244134aba802f52ed5aeb7c17b3b15d81c9779612c7b06375a",
    appbase101="91c8ba48d3a245be6580be7a75f46bfc4ba03c93b8eb445706d7b3082d8da8b9",  # trio 1a8e13a 復釘
    golden="e4b868bc2fc46ba7d3cc7d2b4f39b399f046bf5f84524932deed5086826084e9",        # M2 4-way 證明名冊
    golden_now="1bfc11afc2e2d65e067d052e72642ce277ff639d3d4c2a5d2a96865c31f231d2",    # 批准後現釘（M7＝M8 各重跑不變；v0.0.10.1 tip 換腿重建吻合）
)
# 盤上實際復核（本盤、本刀）：peeled tags ＋ 分支 tip ＋ openapi sentinel ＋ GOLDEN×3＋佐證
for k, cmd in {
    "tip9": "git rev-parse v0.0.9^{commit}", "tag10": "git rev-parse v0.0.10^{commit}",
    "tag101": "git rev-parse v0.0.10.1^{commit}",
    "tip10": "git rev-parse heads/v0.0.10",
    "openapi": "sha256sum contracts/argus.openapi.yaml",
}.items():
    got = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True).stdout.split()[0]
    if k == "tip10" and got != PINS[k]:
        # 慣例：報告刀自身的 docs-only 落地會把分支 tip 往前推——放行的條件是
        # pinned tip 為現盤祖先 且 對 argus/web/contracts/tests 位元組零動。
        anc = subprocess.run(f"git merge-base --is-ancestor {PINS['tip10']} {got}",
                             shell=True, cwd=ROOT).returncode == 0
        zero = subprocess.run(f"git diff --stat {PINS['tip10']}..{got} -- argus web contracts tests",
                              shell=True, cwd=ROOT, capture_output=True, text=True).stdout.strip() == ""
        if not (anc and zero):
            sys.exit(f"tip10 moved WITHOUT docs-only guarantee (ancestor={anc}, zero-code-diff={not zero}) — 本檔須重釘，拒絕產出")
        continue
    if got != PINS[k]:
        sys.exit(f"PIN MISMATCH {k}: disk={got} != build-pin={PINS[k]} — 本檔須重釘，拒絕產出")
if open(os.path.join(ROOT, "docs/evidence/v010-m2/GOLDEN.sha256")).read().strip() != PINS["golden"]:
    sys.exit("GOLDEN manifest mismatch (M2 4-way 名冊) — refuse")
for m in ("v010-m7", "v010-m8"):   # 批准後刀群零 wire 漂移的實證錨：兩刀 GOLDEN 現釘必等
    if open(os.path.join(ROOT, f"docs/evidence/{m}/GOLDEN.sha256")).read().strip() != PINS["golden_now"]:
        sys.exit(f"GOLDEN.sha256 mismatch in {m} — 批准後金標準漂移宣稱不成立，拒絕產出")
# v0.0.10.1 收口復核佐證（9f3cdaa）：43/44 腿宣稱檔必含現釘 hash——缺席即拒產
_reverify = os.path.join(ROOT, "docs/evidence/v010-101/golden-reverify.txt")
if not (os.path.exists(_reverify) and PINS["golden_now"] in open(_reverify).read()):
    sys.exit("golden-reverify.txt 缺席或不含現釘 1bfc11af——43/44 label-leg 宣稱無佐證，拒絕產出")

# ------------------------------------------------------- screenshots ----
SHOTS = [  # (path, figid) — 每檔 sha 入名冊表
    ".superpowers/h2-probe/task-hierarchy-d1440.png",
    ".superpowers/h2-probe/task-hierarchy-drill.png",
    ".superpowers/h2-probe/task-hierarchy-list-m390.png",
    "docs/evidence/v010-m9/shots/u1r-03-task-provenance-1440.png",
    "docs/evidence/v009-w1/before_rework_run_1440.png",
    "docs/evidence/v009-w1/after_rework_expanded_1440.png",
    "docs/evidence/v009-w1/before_rail_1440.png",
    "docs/evidence/v009-w1/after_rail_lanes_1440.png",
    "docs/evidence/v010-m9/shots/u1r-05b-dense-fan-1440.png",
    "docs/evidence/v010-m9/shots/u1r-06-laneless-caption-1440.png",
    "docs/evidence/v010-m9/shots/u1r-01-dashboard-1440.png",
    "docs/evidence/v010-m9/shots/u1r-02-rundetail-1440.png",
    "docs/evidence/v010-m9/shots/u1r-07-empty-partial-1440.png",
    "docs/evidence/v009-n1/n1-01-mb4-rail-foot-1440.png",
    "docs/evidence/v009-n1/n1-03-wtseg-390-track.png",
    "docs/evidence/v010-m4/m4-before-task-1440.png",
    "docs/evidence/v010-m4/m4-after-task-1440.png",
    "docs/evidence/v010-m4/m4-before-task-390.png",
    "docs/evidence/v010-m4/m4-after-task-390.png",
    "docs/evidence/v010-m5/m5-before-rundetail-1440.png",
    "docs/evidence/v010-m5/m5-after-rundetail-1440.png",
    "docs/evidence/v010-m5/m5-after-click-raw-events-1440.png",
    "docs/evidence/v010-m5/m5-after-strip-390.png",
    "docs/evidence/v010-m6/m6-before-recognized-1440.png",
    "docs/evidence/v010-m6/m6-after-recognized-1440.png",
    "docs/evidence/v010-m6/m6-before-noprofile-1440.png",
    "docs/evidence/v010-m6/m6-after-noprofile-1440.png",
    "docs/evidence/v010-m6/tile-after-recognized-verification.png",
]
def img_tag(relpath, width=None):
    raw = open(os.path.join(ROOT, relpath), "rb").read()
    b64 = base64.b64encode(raw).decode()
    style = f' style="max-width:{width}cm"' if width else ""
    return f'<img src="data:image/png;base64,{b64}"{style}/>'
SHA = {}
for s in SHOTS:
    raw = open(os.path.join(ROOT, s), "rb").read()
    SHA[s] = (hashlib.sha256(raw).hexdigest()[:16], f"{len(raw):,} B")

def fig(relpath, caption, width=None):
    return (f'<figure><figcaption><b>圖｜{os.path.basename(relpath)}</b>（出處＝'
            f'<code>{os.path.dirname(relpath)}</code>）— {caption}</figcaption>'
            + img_tag(relpath, width) + "</figure>")

# ------------------------------------------------------------- body ----
CSS = """
@page { size: A4; margin: 12mm 12mm; }
* { box-sizing: border-box; }
body { font-family: "Noto Sans TC","PingFang TC","Microsoft JhengHei",
  -apple-system,sans-serif; font-size: 9.7pt; line-height: 1.42; color: #2d2a24;
  margin: 0; }
h1 { font-size: 19pt; margin: 0 0 4px; color: #3c3527; }
h2 { font-size: 13pt; margin: 16px 0 5px; color: #3c3527;
  border-bottom: 2px solid #b8ae97; padding-bottom: 3px; page-break-after: avoid; }
h3 { color: #504630; }
h4 { font-size: 9.8pt; margin: 8px 0 2px; page-break-after: avoid; }
p, li { margin: 4px 0; }
table { border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 5px 0; }
th, td { border: 1px solid #b8ae97; padding: 2px 5px; vertical-align: top;
  text-align: left; }
th { background: #efe8d4; }
code, .mono { font-family: "SF Mono",Consolas,monospace; font-size: 8.6pt;
  background: #f3efe2; padding: 0 3px; border-radius: 3px; overflow-wrap: anywhere; }
pre { font-family: "SF Mono",Consolas,monospace; font-size: 7.8pt; background: #f6f1e3;
  border: 1px solid #b8ae97; border-radius: 4px; padding: 6px 8px; margin: 5px 0;
  white-space: pre-wrap; overflow-wrap: anywhere; page-break-inside: avoid; }
figure { margin: 6px 0; page-break-inside: avoid; }
figure img { width: 100%; border: 1px solid #b8ae97; border-radius: 4px; }
figcaption { font-size: 8pt; color: #5c5242; margin-top: 3px; }
.meta { font-size: 9pt; color: #5c5242; }
.legend { background: #efe8d4; border-left: 4px solid #8a7a2a; padding: 6px 10px;
  font-size: 9pt; margin: 8px 0; }
.part { page-break-before: always; }
ul { padding-left: 18px; }
.ok { color: #4a5d23; font-weight: bold; }
.warn { color: #8a3324; font-weight: bold; }
blockquote { margin: 6px 0; padding: 6px 12px; border-left: 4px solid #7a6a3a;
  background: #f6f1e3; font-size: 9.6pt; }
"""

BUILD_PIN = (
    f"BUILD PIN: 批准血統＝annotated tags（controller 已落地）v0.0.9 <code>{PINS['tip9'][:7]}</code>"
    f"（peel 相符）＋ v0.0.10 <code>{PINS['tag10'][:7]}</code>（peel 相符）；插版 "
    f"v0.0.10.1 <code>{PINS['tag101'][:7]}</code>（peel 相符＝盤上 <code>heads/v0.0.10</code> 現 tip；"
    "歸屬裁決＝owner 12/07「歸屬0.0.10.1」，見四部表列 3）。"
    "Sentinels at build time: <code>contracts/argus.openapi.yaml</code> sha256 "
    f"<code>{PINS['openapi'][:8]}…</code>（RE-PIN 鏈 <code>041871c0…→f2d3aaac…(H1)→"
    "bfea40b9…(K1 現盤，本盤復算相符)</code>；v0.0.10 全鏈含批准後刀群＋插版對 openapi 位元組零動＝免 RE-PIN）；"
    f"APP_BASE <code>{PINS['appbase9'][:8]}…</code>（v0.0.9）→<code>{PINS['appbase10'][:8]}…</code>"
    f"（v0.0.10）→<code>{PINS['appbase101'][:8]}…</code>（v0.0.10.1 trio 1a8e13a 復釘，唯一 diff＝版本行）；"
    "金標準 M2 名冊 <code>docs/evidence/v010-m2/GOLDEN.sha256</code>＝"
    f"<code>{PINS['golden'][:12]}…{PINS['golden'][-4:]}</code>（4-way byte-EQUAL）；批准後現釘"
    f"<code>v010-m7/v010-m8 GOLDEN.sha256</code>＝<code>{PINS['golden_now'][:12]}…{PINS['golden_now'][-4:]}</code>"
    "（批准後刀群每一次重跑同值＝零 wire 漂移headline；v0.0.10.1 shipped tip 實跑復核＝"
    "43/44 腿逐 byte 等值、唯一差腿＝instance 版本標籤腿（trio 本身），換腿重建吻合現釘——"
    "<code>docs/evidence/v010-101/golden-reverify.txt</code>，本腳本已核該檔在冊）。"
    "<code>interpretation.PRODUCED_BY</code> 刻意留 <code>@0.0.7.1</code>"
    "（「stamp 跟 scan 邏輯走」先例——各版 scan 零變動，裁決全文見 CHANGELOG 各節）。"
    "REGEN RULE: 任何 tip 移動使本檔作廢，須以 <code>docs/evidence/build_v009010_combined.py</code>"
    " 重跑（盤上 pin 復核不符即拒產）＋chromium --print-to-pdf。No tag, no merge, "
    "no approval flag flipped — release approval belongs to the owner."
)

HTML = f"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<!-- BUILD PIN (machine): tags={PINS['tip9']}|{PINS['tag10']}|{PINS['tag101']} ; branch heads/v0.0.10={PINS['tip10']} ; openapi={PINS['openapi']} ; appbase9={PINS['appbase9']} ; appbase10={PINS['appbase10']} ; appbase101={PINS['appbase101']} ; golden={PINS['golden']} ; golden_now={PINS['golden_now']} -->
<title>Argus v0.0.9 ＋ v0.0.10 功能與機制完整報告</title>
<style>{CSS}</style></head><body>

<h1>Argus v0.0.9 ＋ v0.0.10 — 功能與機制完整報告</h1>
<p class="meta">基準＝批准血統 <code>aca2438</code>（tag <code>v0.0.9</code>）＋
<code>ec4c1b5</code>（tag <code>v0.0.10</code>＝批准結算 tip，M1–M5 血統）＋
插版 <code>9f3cdaa</code>（tag <code>v0.0.10.1</code>＝批准後刀群收口 tip，patch-insert
慣例先例 v0.0.8.1，owner 12/07 歸屬裁決「歸屬0.0.10.1」）·
盤上現況分支 tip <code>heads/v0.0.10 = 9f3cdaa</code>（＝tag v0.0.10.1 peel）·
產出日 2026-12-07 ·
依 owner 12/07 指令「0.0.10完成之後把0.0.9+0.0.10整成一份報告給我」（格式循
<code>argus-v008-0081-combined-report</code> 先例）。
<b>批准狀態（12/07 結算）：Roy「批准0.0.9, 0.0.10」——兩版皆已親批</b>：ROADMAP ✅
旗已翻、CHANGELOG 兩節標題轉「親批交付」；<b>annotated tags 現盤復核已在冊</b>
（controller 已落地）：<code>v0.0.9</code> peel＝<code>aca2438</code>、
<code>v0.0.10</code> peel＝<code>ec4c1b5</code>（tag 註明「post-approval rulings
ride as later versions」）、<code>v0.0.10.1</code> peel＝<code>9f3cdaa</code>（本地
annotated）——批准後的 M6/M7/M8＋P-093/P-094＋M9 諸刀<u>不在 v0.0.10 批准 tag 線內</u>，
<b>已依 owner 12/07 裁決以插版歸屬 <code>v0.0.10.1</code></b>（先例 v0.0.8.1，四部表列 3
CLOSED；release trio <code>1a8e13a</code>＝版本字串紅線例外協定內）。
血統：v0.0.8 <code>a5998ac</code> → v0.0.8.1 <code>686cc89</code>（Roy 12/06 親批，tag 在冊）→
v0.0.9 <code>aca2438</code>（64 commits：56 非 merge＋8 merge）→ v0.0.10
<code>ec4c1b5</code>（刀群 M1/M2＋M2-1＋收尾刀 T4＋合併報告刀＋M3 止刀＋M4
<code>8640720</code>／M5 <code>18497f8</code> 微刀＋批准結算刀）→ 批准後→插版
<code>9f3cdaa</code>（M6 <code>bab9956</code>／M7 <code>8676cc8</code>＋merge
<code>5f1775e</code>／M8 <code>002ffb3</code>＋merge <code>67b198c</code>＋F-M8-1
<code>64762d2</code>／P-093 閉刀 <code>d19135b</code>／M9 Relations fold <code>086c49a</code>
＋figure 重拍 <code>0221206</code>／P-094 閉刀 <code>41bc05d</code>＋登記表 <code>80b3b88</code>／
ROADMAP v0.0.11 開節 <code>cadfbbd</code>／插版 trio <code>1a8e13a</code>／收口 docs
<code>eb71cc3</code>＋ledger <code>ad32c34</code>／golden 佐證 <code>9f3cdaa</code>）。
本檔 HTML 源＝可重現產生（見末節「重建規則」）。</p>

<div class="legend">閱讀指引：第一部＝一頁總覽（兩版一句話＋盤上數字）；第二部＝v0.0.9
<b>功能章</b>（task hierarchy／rework 分析／workflow 視覺化／UI refinement／v-next 清帳／
runtime 中立與 MEP 架構收斂）；第三部＝v0.0.10 <b>機制章</b>（profile contract 六塊／
superpowers PROFILE 實碼／derivator 參數化與雙向陷阱／金標準 4-way EQUAL／雙臂可搬運性／
M1 洞閉合記錄／M4・M5 UI 誠實面微刀／批准後刀群 M6–M9＋P-093/P-094＝3.8，已釘 v0.0.10.1）；
第四部＝未結與風險表（如實列，無隱藏）；自查＝追溯表＋截圖名冊＋重建規則。
全部術語以<u>純讀取衍生</u>（R-B 鐵律）與<u>誠實律</u>（缺≠0、永不歸因）為共同底盤；
每個宣稱附 <code>file:line</code>、截圖號或測試名。UI 截圖為英文（全站英文化裁決 2A/3A），
圖說為繁中。</div>

<div class="part"></div>
<h2>第一部 · 一頁總覽</h2>
<p class="meta"><b>{BUILD_PIN}</b></p>

<h3>兩版一句話</h3>
<ul>
<li><b>v0.0.9（功能版）</b>——把「有哪些 task、返過幾輪工、流程長什麼樣」變成屏上可展開的
觀察面：task hierarchy（FK-only 包含邊）、rework 三決定性訊號、workflow lanes 視覺化、
§5 UI refinement、v-next register 清帳。<b>純 READ 面</b>：零新事件種、collector／Event
Protocol 零動，新增 <code>argus/tasks.py</code>＋<code>argus/rework.py</code> 兩個讀取期
純衍生模組＋RunDetail additive <code>tasks</code>／<code>rework</code> 鍵。</li>
<li><b>v0.0.10（機制版）</b>——把方法論層從散落碼變成<u>冊封資料</u>：Methodology Evidence
Profile（Strategy＋Specification＋Registry，SPL 變異紀律；「Hybrid」一詞退場）落地為
registry 第 6 slice，superpowers 移植成首個完整 Profile；驗收<u>不靠宣稱</u>，靠 44 端點
金標準 <b>4-way 逐位元組等值</b>。<b>零新功能面</b>：wire 零變動、contracts 純 append
§19/§20＝免 RE-PIN（web 面：M1–T4 零 diff；批准結算刀如實記——M4/M5 兩微刀另動
UI 誠實面，見 3.7）。批准後刀群 M6–M9＋P-093/P-094 已依 owner 12/07 歸屬裁決以插版
<u>釘為 v0.0.10.1</u>（3.8；tag 在冊＝<code>9f3cdaa</code>）。MEP 主體（3.1–3.6）<b>零 UI 變動</b>——功能面孔全部由第二部
v0.0.9 §5.4 矩陣 65 legs 承載（真機面＝CHECKLIST 第 5 項）。</li>
</ul>

<h3>盤上數字（各版收尾刀實測＋批准後刀群各刀留檔定讞——本報告不另跑盤，數值出處逐條引用）</h3>
<table>
<tr><th>閘</th><th>v0.0.8.1 基線（合併報告 R1 盤）</th><th>v0.0.9 T4（tag aca2438）</th><th>v0.0.10 tag 線（tip ec4c1b5＝T4＋M4/M5）</th><th>批准後盤上現況（heads tip 9f3cdaa＝tag v0.0.10.1：＋M6–M9＋P-093/P-094＋trio）</th></tr>
<tr><td>pytest 全盤</td><td class="mono">963 passed＋4 skipped（主樹對帳 966＋1）</td><td class="mono">1039 passed＋0 skipped</td><td class="mono">1123 passed＋0 skipped ×2 計數一致（M4/M5 原封——diff 全在 web）</td><td class="mono">1212 passed＋1 skipped（鏈 1123→1136（M7＋13）→1204（M8＋68）→＋6（F-M8-1）→1210＋1（P-093 閉刀實測）→<b>1212＋1</b>（P-094 merge-trailer 釘＋2）；M9／插版 trio＝pytest 原封＝收口刀復跑同值；environmental skips 計法各刀略有出入，如實引各刀留檔）</td></tr>
<tr><td>vitest</td><td class="mono">812</td><td class="mono">971／39 files（鏈 812→869→948→962→965→971，只增不減）</td><td class="mono">988／40 files（鏈 971→972（M4）→988（M5），零流失）</td><td class="mono">1003／40 files（鏈 988→991（M6）→992（M7）→992（M8 web 零 diff）→994（P-093）→1003（M9 fold 釘＋9），零流失；插版 trio 零 web 觸碰＝恆定）</td></tr>
<tr><td>金標準 digest（44 端點）</td><td class="mono">n/a</td><td class="mono">n/a</td><td class="mono">e4b868bc…084e9（M2 4-way EQUAL）</td><td class="mono"><b>1bfc11af…f231d2 全程不變</b>（M7 BEFORE@33f369d×2＝AFTER×2；M8 before×2＝after×2；P-093 與 M9 web-only 免重跑）——批准後刀群<u>零 wire 漂移</u>；v0.0.10.1 shipped tip 實跑復核＝<b>43/44 腿逐 byte 等值、唯一差腿＝<code>/api/v1/instance</code> 版本標籤腿（trio 0.0.10→0.0.10.1 本身），換腿重建吻合現釘 1bfc11af</b>（<code>docs/evidence/v010-101/golden-reverify.txt</code>）；與 M2 名冊之差＝同為 instance 版本標籤腿（T4 trio 合法移動）</td></tr>
<tr><td>e2e trio</td><td class="mono">30＋23 legs 全綠</td><td class="mono">30＋23＋44 legs ×2 全綠</td><td class="mono">30×2 raw byte-equal／23、44 ×2 正規化 byte-equal；M4/M5 各另跑一輪全綠</td><td class="mono">M6/M7/M8 各刀 ×2 全綠＋M9 ×1（v0081 30／v5 23／r5 44 legs＝97 legs）；v0.0.10.1 收口刀於 shipped tip ×2 全綠（正規化後 byte-equal；m6/m7/m8/m9 trio＋收口留檔）</td></tr>
<tr><td>tsc／build</td><td class="mono">0 錯／綠</td><td class="mono">0 錯／423.16 kB</td><td class="mono">0 錯／423.45 kB（＋0.29 kB＝M4/M5 web 面，「同尺寸」旁證如實失效）</td><td class="mono">0 錯／422.09 kB（M6 拆 ladder −1.9 kB 後恆定；M9 fold ＋0.56 kB web 面，如實記；插版 trio 零 web 觸碰＝恆定）</td></tr>
<tr><td>release trio</td><td class="mono">0.0.8.1</td><td class="mono">0.0.9</td><td class="mono">0.0.10</td><td class="mono">0.0.10.1（插版 trio <code>1a8e13a</code>——版本字串紅線例外協定內，先例 v0.0.8.1；APP_BASE 同刀復釘 e70d78ea…→91c8ba48…）</td></tr>
<tr><td>CONTRACT_VERSION／PRODUCED_BY</td><td class="mono">0.0.3／@0.0.7.1</td><td class="mono">0.0.3／@0.0.7.1（刻意）</td><td class="mono">0.0.3／@0.0.7.1（刻意）</td><td class="mono">0.0.3／@0.0.7.1（刻意——批准後刀群＋插版 scan 邏輯照樣零變動，golden 恆等即證據；插版不升約＝ADR-0004）</td></tr>
</table>
<p class="meta">出處＝<code>CHANGELOG.md</code>「盤上」兩節（v0.0.9／v0.0.10）＋
<code>CHANGELOG.md</code> §v0.0.10.1（插版收口節：盤面 1212＋1／1003 定讞）＋
批准後刀誌 <code>docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md</code> 各 DONE 行
＋各刀留檔 <code>docs/evidence/v010-m7/</code>／<code>v010-m8/</code>
（<code>gates-verdicts.txt</code>＋<code>pytest-run2/3.txt</code>＋<code>GOLDEN.sha256</code>）＋
<code>.superpowers/sdd-v010/m6-report.md</code>／<code>p093-report.md</code>／
<code>m9-report.md</code>／<code>p094-report.md</code>（vitest 991／994／1003、
pytest 1210＋1→1212＋1 定讞——M9／trio 復跑同值）。金標準現釘 1bfc11af 由本 build 腳本直接復核
<code>v010-m7/v010-m8 兩份 GOLDEN.sha256 等值相符</code>＋<code>v010-101/golden-reverify.txt
換腿重建宣稱在冊</code>方放行。</p>

<h3>一句話before→after</h3>
<p>盤上曲線：<b>966+1 → 1039 → 1123 → 1212+1</b>（pytest，零流失）；<b>812 → 971 → 988 → 994 → 1003</b>（vitest）；
功能面 v0.0.9 加三個觀察面＋清一筆舊帳，機制面 v0.0.10 把 <code>≈4.0k LOC</code> 的方法論散落碼
收斂成<u>一個可稽核的 Profile 模組＋一個單適配點</u>，屏上與 wire 一個位元組都沒變
——直至 owner 兩道改令（M4 移除誤導 affordance、M5 事實閘錨點導航）才動了<u>兩個
登記過的 UI 誠實面</u>（3.7）；批准後刀群（M6 拆 ladder＋區內順序、M7 證據閘重構、
M8 runner 表 7→19、P-093／P-094 閉帳、M9 Relations fold）再動過<u>三個 web 面＋一個全域辨認表</u>，wire 照樣
零漂移（3.8：shipped tip 復核＝43/44 腿等值、唯一差腿＝instance 版本標籤腿＝trio 本身）。
批准狀態：v0.0.9／v0.0.10 兩版 Roy 12/07 親批＝tag 在冊；批准後刀群已依 owner 12/07
歸屬裁決釘為 <b>v0.0.10.1</b>@<code>9f3cdaa</code>（插版，tag 在冊）。</p>

<div class="part"></div>
<h2>第二部 · v0.0.9 — 功能（刀群 N1/H1/H2/K1/W1/U1/F1＋設計刀 D1/D2）</h2>
<p class="meta">範圍 canonical＝<code>docs/instructions/2026-12-06-argus-v009-instruction.txt</code>
（owner 12/06 指令書五群組）；刀誌＝<code>docs/superpowers/plans/2026-12-06-argus-v009-ledger.md</code>；
批准包＝<code>docs/evidence/argus-v009-approval-package.&#123;html,pdf&#125;</code>。</p>

<h3>2.1 Task hierarchy（H1 後端＋H2 UI）</h3>
<p><b>做什麼</b>：每個 run 的 task 樹（身份＝<code>stage_marker(plan_task)</code>＋
<code>worker_spawned(goal_excerpt)</code>＋superpowers descriptor refs）＋包含邊＋drill-down
到證據。三條法則釘死觀測邊界（<code>CHANGELOG</code> v0.0.9「法」節＋
<code>contracts/semantic-pipeline.md</code> §16）：</p>
<ul>
<li><b>包含邊只認 FK</b>：parent 邊唯一來源＝<code>worker_spawned</code> trace 的
<code>worker_id</code>→<code>parent_worker_id</code>（normalizer session-FK walk，
<code>argus/adapters/hermes.py:287-315</code>）。名稱相似、時間相鄰、spawn 順序、同 run、
散文宣言<u>永不</u>生成邊＝反推論六式（突變實證，<code>tests/test_v009_h1_tasks.py</code>，
H1 四獨立突變如設計死）。</li>
<li><b>缺失目標不修復只表態</b>：環／重複 id／缺目標／衝突父邊照實渲染 unresolved＋
data-quality 警示，provenance 保留，不靜默重排成假階層。</li>
<li><b>fact 閘≠方法論閘</b>：<code>tasks</code> 鍵 presence＝該 run 有 task 事實——generic
（非方法論）run 有事實照出樹面；依賴邊在現行九 kind 詞表<u>零承載</u>＝恆「Not observed」
站立句（最小 additive instrumentation <code>depends_on[]</code> 提案已登記、本版<u>不做</u>）。</li>
</ul>
{fig(".superpowers/h2-probe/task-hierarchy-d1440.png", "Tree 面（1440px）：Task Hierarchy 以 demo-42-r01（recognized superpowers，tasks 5）渲染——實線邊＝FK 可證包含關係，無一筆由推論生成。H2 刀探针留檔（<code>drive.py</code> 同輪 DOM 幾何探針，分支 <code>v0.0.9-h2</code>@<code>8be7c85</code>）。", 16)}
{fig(".superpowers/h2-probe/task-hierarchy-drill.png", "drill-down：task 節點展開到證據列（mechanical／file-landed／claim-only 三級承接 v0.0.8.1 證據法——self-report 仍非證據）。")}
{fig(".superpowers/h2-probe/task-hierarchy-list-m390.png", "390px list fallback：窄屏走巢狀 list 面（H2 裁決——360px 同法），Tree|List 鍵盤開合＋可見 focus。", 8)}
{fig("docs/evidence/v010-m9/shots/u1r-03-task-provenance-1440.png", "task provenance 面（U1 §5.4 矩陣腿）。此面已於 <code>086c49a</code><b>重拍</b>（現 tip <code>9f3cdaa</code> web 面零 diff）（u1r_*，M4 affordance 移除＋M6 區內順序＋M9 Relations fold 皆反映；原圖如實保留 <code>docs/evidence/v009-u1/</code>，歷史不改寫）：每條邊的出處（session-FK 引用）屏上可稽。", 16)}

<h3>2.2 Rework 分析（K1＋ReworkSection）</h3>
<p><b>做什麼</b>：返工只認三條<u>決定性訊號</u>（其餘一律不計，§17 純 append）：
① ledger <code>Task N: fix round R/5</code> 行（v0.0.8.1 <code>LEDGER_LINES</code> 同表同源——
<code>FIX_ROUND_RE</code> 住 <code>argus/evidence_grammar.py</code>，下游零重_parse_，R15 延伸）；
② <code>order_notes</code> phase-rank 退位（<code>argus/steps.py:189</code>＝dashboard hotspot
同單位，等值釘）；③ verification failed→re-run 鏈（<code>derive_verifications</code>
kwarg <code>attempt_trace</code> 預 OFF＝既有呼叫位元組等值）。linkage 分級
confirmed／inferred；<b>無分母不造 rate、因由永不推論</b>——standing note 原文
「Observed repetition; cause not inferred.」</p>
{fig("docs/evidence/v009-w1/before_rework_run_1440.png", "before（v0.0.8.1 渲染基線）：rework 只在 dashboard hotspot 一個數字，run 面無承載。", 15)}
{fig("docs/evidence/v009-w1/after_rework_expanded_1440.png", "after（W1 刀，tip <code>94a85af</code>）：run-level ReworkSection 展開——三車道各自出處、attempt 序列可展開到 raw event 逐字。")}

<h3>2.3 Workflow 視覺化（W1 lanes＋碰撞修復後 u1 面）</h3>
<p><b>做什麼</b>：workflow phases（WORKFLOW descriptor）＋<code>_worker_groups</code>＋
<code>occurred_at</code> 區間重疊證據 → lanes 面＝steps 投影的<u>第二面</u>（rail 原樣不動）。
連接詞法：實線＝顯式事實；序列只走時間軸定位；<b>平行只在區間重疊可證處宣稱</b>；永不由
相鄰造因果邊。task 身份屬 lane1 不掛道→run-level 面承列。</p>
{fig("docs/evidence/v009-w1/before_rail_1440.png", "before：rail 線性列表——並行委派無視覺承載（v0.0.8.1 基線）。", 15)}
{fig("docs/evidence/v009-w1/after_rail_lanes_1440.png", "after：lanes——同窗重疊的 worker 掛平行道；「Parallelism not established」誠實句在區間不可證處如實表態（tip <code>94a85af</code>）。")}
<p><b>碰撞修復（U1 P2-1）</b>：dense fan 精確同邊分桶曾在 demo-42-r01 產生 <b>18 重疊框</b>；
修復＝<b>proximity 分桶</b>（閾值 34%＝<code>.wf-node-slot</code> max-width 律推論可證零碰撞，
F1 MAJOR-1 源釘 literal 34∪CSS 等值釘＋對抗幾何 fixture 6 測——突變 34→20 三面打紅＝牙在）。
demo 碰撞 <b>18→0</b>，碰撞 legs 改打 demo 本體入 §5.4 矩陣。</p>
{fig("docs/evidence/v010-m9/shots/u1r-05b-dense-fan-1440.png", "修復後 dense fan 面。此面已於 <code>086c49a</code><b>重拍</b>（現 tip <code>9f3cdaa</code> web 面零 diff）（u1r_*，M4 affordance 移除＋M6 區內順序＋M9 Relations fold 皆反映；原圖如實保留 <code>docs/evidence/v009-u1/</code>，歷史不改寫）：重疊框 0（碰撞腿於現行面重驗＝0）。")}
{fig("docs/evidence/v010-m9/shots/u1r-06-laneless-caption-1440.png", "laneless 誠實面：verification-retry 落在任何 lane 窗<u>之外</u>時以 caption 表態，不硬塞道（探針 run＝u1-laneless）。此面已於 <code>086c49a</code><b>重拍</b>（現 tip <code>9f3cdaa</code> web 面零 diff）（u1r_*，M4 affordance 移除＋M6 區內順序＋M9 Relations fold 皆反映；原圖如實保留 <code>docs/evidence/v009-u1/</code>，歷史不改寫）。")}

<h3>2.4 UI refinement（U1 §5——閱讀序＋渲染矩陣）</h3>
<p>§5.2 閱讀序落地：rework＋verification 移 artifacts 上（表頭 zone 編號改回真相：
Verification＝4、Artifacts＝5——閱讀序是<u>呈現順序不是區號</u>）；W1 P3 a–d 全閉；
§5.4 渲染矩陣 <b>65 legs 0 RED</b>（五視窗 1440/1024/768/390/360：水平溢位 0、標籤重疊 0、
chip 裁切 0；touch 地板 ≥40px；drawer／Tree|List 鍵盤開合；dense 面 5/5 真滑鼠開抽屜）。</p>
{fig("docs/evidence/v010-m9/shots/u1r-01-dashboard-1440.png", "dashboard（1440px）：rework hotspot 與 workflow 面在同源事實下並陳（等值釘：兩面同單位同數）。此面已於 <code>086c49a</code><b>重拍</b>（現 tip <code>9f3cdaa</code> web 面零 diff）（u1r_*，M4 affordance 移除＋M6 區內順序＋M9 Relations fold 皆反映；原圖如實保留 <code>docs/evidence/v009-u1/</code>，歷史不改寫）。")}
{fig("docs/evidence/v010-m9/shots/u1r-02-rundetail-1440.png", "RunDetail 閱讀序全景現行面：Timeline→Methodology（辨認卡→task 樹→facets 欄含 <b>Relations fold 揭露列</b>）→Verification→Artifacts→Raw Events 末位。此面已於 <code>086c49a</code><b>重拍</b>（現 tip <code>9f3cdaa</code> web 面零 diff）（u1r_*，M4 affordance 移除＋M6 區內順序＋M9 Relations fold 皆反映；原圖如實保留 <code>docs/evidence/v009-u1/</code>，歷史不改寫）。")}
{fig("docs/evidence/v010-m9/shots/u1r-07-empty-partial-1440.png", "誠實混合面：steps 在場而 rework 鍵缺席＝\"No rework observed.\"＋\"Parallelism not established\"——缺≠0 上屏（8KB 極簡＝真誠實空態不是崩面）。此面已於 <code>086c49a</code><b>重拍</b>（現 tip <code>9f3cdaa</code> web 面零 diff）（u1r_*，M4 affordance 移除＋M6 區內順序＋M9 Relations fold 皆反映；原圖如實保留 <code>docs/evidence/v009-u1/</code>，歷史不改寫）。", 12)}

<h3>2.5 v-next 清帳（N1）</h3>
<p>M-B4（JSX 折行冒號無縫相貼）、F-FIN-B1（<code>ds-chip-label</code> 幽靈 class——<u>刪除</u>＋
全域 class-guard 防線，順帶浮出 ds-section／ds-tooltip 兩個 documented-negative＝owner 可選項
未擅動）、F-FIN-B2（stale describe five→six）三案除名（commit＋test/渲染<u>雙證據</u>逐項核實，
<code>6b4d480</code>）；wt-seg ≤390 slivers 例外＋zone-6 +10px trade-off 複審<u>維持登記</u>
（不收編理由有渲染證據，非靜默）。</p>
{fig("docs/evidence/v009-n1/n1-01-mb4-rail-foot-1440.png", "M-B4 修復面：\"Non-workflow skills: Not observed\" 冒號後有空格（{\" \"} 載體＋渲染文字釘×2）。")}
{fig("docs/evidence/v009-n1/n1-03-wtseg-390-track.png", "wt-seg @390：22px 繪製＋40px 透明命中柱——例外帶照 v0.0.8 登記面如實渲染（複審維持，非除名）。", 10)}

<h3>2.6 runtime 中立與 MEP 架構收斂（D1/D2 設計刀＋評估雙冊）</h3>
<p>v0.0.9 期間 owner 另派<u>範圍外評估刀</u>（如實註明）：三架構（adapter／declarative MEP／
hybrid）重評估雙冊＝<code>docs/evidence/argus-mep-architecture-evaluation.pdf</code>
（<code>.superpowers/arch-eval-mep/report.md</code>＋對抗覆核 <code>report-review.md</code>
「SOUND——僅 3 項精度修正」）。評估核心發現：</p>
<ul>
<li><b>「Hybrid」塌縮成 Strategy＋Specification＋Registry</b>：live path 早已<u>只吃資料</u>
——<code>runtimes_registry.py:73</code> 只 import <code>SKILL_STEPS, WORKFLOW, _MARKER_RE</code>；
adapter 的 <i>behavior</i>（<code>classify</code>／<code>detect_superpowers</code>）不在生產路上
（grep：無 <code>.classify(</code> 呼叫出自 <code>argus/adapters/</code> 以外）。「adapter 名不副實，
實為 registry-dispatched 資料袋」——故「Hybrid」一詞退場，SPL 變異紀律定案（owner 12/07 裁可）。</li>
<li><b>microkernel 正式 REJECTED</b>：引 <code>argus/backend/runtimes_registry.py:31-33</code>
「What the registry is NOT——No template method, no plugin framework, no entry-point scanning」
＋反 plugin 裁決＋fakeflow 實證（81 行 test-only 模組、零 Core 編輯即接一家新方法論）。</li>
<li><b>設計刀 D1/D2（代碼 diff 0）</b>：ADR-0006／contracts §18／profile contract 落地 owner
<u>六裁決</u>（下表）；P-091/P-092 由凍結轉入 v0.0.10 治理。</li>
</ul>
<p><b>六裁決表（owner 12/06 設計預設＋12/07 MEP 定案；原文＝
<code>docs/instructions/2026-12-06-v009-owner-decisions.txt</code>）</b>：</p>
<table>
<tr><th>#</th><th>議題</th><th>裁決（英文逐字要旨）</th><th>落地</th></tr>
<tr><td>1</td><td>Identity</td><td>只認 Deterministic Fingerprint 或 Explicit Declaration</td><td>profile <code>identity</code> 段＝權威宣告面（v0.0.10 §3.2）</td></tr>
<tr><td>2</td><td>Observation</td><td>允許 <code>grammar_scoped</code>，不受 identity 是否確認限制</td><td><code>OBSERVATION_GATES</code> 二值（v0.0.10 wire 分支留 P-091 後刀）</td></tr>
<tr><td>3</td><td>Profile</td><td>統一註冊單位；blocks 模組化、optional、獨立版本</td><td>六塊 typed slots＋register-time validate（§19）</td></tr>
<tr><td>4</td><td>Grammar conflict</td><td>多 profile 可平行渲染；保留 provenance；<b>零自動仲裁</b></td><td>衝突雙列血統（v0.0.8.1 4A）延伸</td></tr>
<tr><td>5</td><td>UI</td><td>Methodology Identity 與 Observed Engineering Evidence 清楚分離；部分證據永不呈現為 conformant</td><td>rail／drawer 分面＋三級 shape+word 雙編碼</td></tr>
<tr><td>6</td><td>External profile</td><td>優先研究<u>可實際取得資料</u>的 SDD 方法論（Spec Kit／OpenSpec）；不虛構證據</td><td>Q6＝owner 12/07 令暫緩（「不做 open spec, spec kit」）＝資料決策，留 P-091 出口條件</td></tr>
</table>
<p><b>runtime 中立法（owner 12/07 中途令，原文「Profile 不能依賴於 runtime；同一個 profile
不能只有 hermes 能跑通」）</b>：Profile 只鑰在 runtime-neutral canonical 面（args 內容、路徑、
命令文字、ledger 行）；runtime 特定詞彙<u>只准</u>住 runtime slice／讀路徑映射（v0.0.6 詞彙律）。
執行面由 v0.0.10 §20＋雙臂金標準兌現（見 3.5）。</p>
<p><b>A-1 結算（12/07 owner 裁決 A，T4 刀間收編——steering 如實記）</b>：r5 走查器曾 41/44——
3 紅＝②/⑦ chrome 探針命中 5 個 demo 語料 <code>goal_excerpt</code> task 標題＝<u>源數據渲染，
非 UI 文案退化</u>。裁決＝探針對 <code>[data-testid="task-node"]</code>／<code>task-edges</code>
兩資料載體<u>結構性豁免</u>（3A 血統：run 標題＝語料資料），其餘 chrome/文案面照掃 →
現行 <code>e2e_v008_r5</code> <b>44/44 ALL GREEN ×2</b>（裁決原文入冊 <code>7d6df37</code>）。</p>

<div class="part"></div>
<h2>第三部 · v0.0.10 — 機制（MEP Phase 1：tag 線刀群 M1＋M2＋M2-1＋收尾刀 T4＋M3 止刀＋M4/M5 微刀 ＋ 批准後刀群 M6–M9／P-093/P-094＝插版 v0.0.10.1）</h2>
<p class="meta">範圍 canonical＝ROADMAP v0.0.10 節①–⑤＋<code>docs/architecture/
methodology-migration.md</code> §6-§8＋<code>docs/architecture/methodology-evidence-profile.md</code>；
刀誌＝<code>docs/superpowers/plans/2026-12-07-argus-v0010-ledger.md</code>；M2 交付報告＝
<code>docs/evidence/v010-m2/REPORT.md</code>。MEP 主體（3.1–3.6）<b>零 UI 變動</b>
（M1→T4 對 <code>web/</code> 位元組零 diff）——功能面孔全部由第二部 v0.0.9 §5.4 矩陣
65 legs 承載（真機面＝CHECKLIST 第 5 項）；批准結算前 owner 另下兩道 UI 誠實面
改令＝<b>M4/M5</b>（3.7，帶新截圖與留檔）；批准（tag <code>ec4c1b5</code>）之後
的 <b>M6/M7/M8＋P-093/P-094＋M9</b> 見 3.8——同屬本報告吸收範圍，已依 owner 12/07
歸屬裁決以插版釘為 tag <code>v0.0.10.1</code>@<code>9f3cdaa</code>（不在批准線
tag <code>v0.0.10</code> 內）。</p>

<h3>3.1 Profile contract 六塊</h3>
<p>一個 Methodology Evidence Profile＝<b>六塊 dataclass-of-data 的純 Python 模組</b>
（<code>argus/profiles/__init__.py</code>），列舉式宣告、<u>零 runtime schema 驗證器</u>
（載體由測不載由框架）：</p>
<table>
<tr><th>塊（block）</th><th>typed slots（節選）</th><th>職司／法源</th></tr>
<tr><td><code>meta</code></td><td>id／name／stability（development｜candidate｜stable）</td><td>身分註冊單；每塊自帶 <code>version</code>（獨立版本＝六裁決 3）</td></tr>
<tr><td><code>identity</code></td><td><code>fingerprints[]</code>（pattern＋cite）／<code>declared_ok</code></td><td>身分指紋權威面（單指紋單點化，§20）——Deterministic Fingerprint or Explicit Declaration（六裁決 1）</td></tr>
<tr><td><code>grammar</code></td><td>contract_paths／lines／scripts／claims／checks 五族 rows</td><td>證據語法＝哪些檔案路徑／行型／命令／散文／檢查承載證據</td></tr>
<tr><td><code>workflow</code></td><td>phases／phase_order／skill_steps／evidence_classes</td><td>skill→phase 映射＋抽象事件類角色（<code>delegation</code>／<code>artifact</code>／<code>tool-call</code>）——runtime 特定名<u>不得</u>入內</td></tr>
<tr><td><code>conformance</code></td><td>pins／counterexamples（test_id）＋provenance</td><td>該方法論「什麼算符合」的可稽核宣告，釘到盤上測試 id（存在性由 collection 釘）</td></tr>
<tr><td><code>gating</code></td><td><code>observation_gate</code>∈&#123;identity_scoped｜grammar_scoped&#125;</td><td>觀測閘（六裁決 2）；現盤只有 identity_scoped 在服務（grammar_scoped wire 分支＝P-091 留後刀）</td></tr>
</table>
<p>四法（§19/§20 契約法條化）：<b>單表法</b>——live table 唯一＝<code>argus.profiles.PROFILES</code>，
direct 閘與 runtime-slice 閘寫入<u>同一物件</u>（物件同一性由測證）；<b>validate-before-mutation</b>
——malformed profile 永不半落地；<b>過閘即 freeze</b>——<code>MappingProxyType</code> 視圖罩在
<u>同一批 dict</u> 上（無拷貝、無雙源）＝trust-after-register；<b>退帳法</b>——三 slice 退帳只
pop「表仍指向同物件且無 co-owner」之鍵，跨閘替換／共用物件時<u>保留＋警告</u>（誠實降格，
永不靜默 spec↔table 漂移）。</p>

<h3>3.2 superpowers PROFILE 實碼節選（身分指紋＋出處引用法）</h3>
<p>首個完整 Profile＝<code>argus/profiles/superpowers.py</code>（554 行）。身分塊節選（逐字）：</p>
<pre># ------------------------------------------------------------ identity ----
# The marker regex moved VERBATIM from argus/adapters/superpowers.py:42
# (contracts/semantic-pipeline.md §2 sentinel string; VERIFIED@hermes
# main git.14c58b5 probe of 2026-11-30). The compiled object below is
# the ONE object the registry fingerprint aggregate binds
# (interpretation.FINGERPRINTS["superpowers"] is _MARKER_RE — M-3 pin
# kept green through the shim re-export): profile identity.fingerprints
# is the authority, RuntimeSpec.fingerprints bridges to it (owner
# ruling 12/07, single-adaptation-point law M-6).
MARKER_PATTERN = 'superpowers:[A-Za-z0-9][A-Za-z0-9._-]*'
_MARKER_RE = re.compile(MARKER_PATTERN)
…
    identity=IdentityBlock(
        fingerprints=({{"pattern": MARKER_PATTERN,
                       "cite": "contracts/semantic-pipeline.md §Evidence"
                               " (identity-plane sentinel, verbatim); "
                               "VERIFIED@hermes git.14c58b5; moved from "
                               "argus/adapters/superpowers.py:42"}},),
        declared_ok=True),                       # SP-STRONG-02 path</pre>
<p><b>MARKER_PATTERN 是「身分指紋」不是分類器</b>：<code>superpowers:&lt;slug&gt;</code> 是
superpowers skill 落地時寫進<u>任何</u> raw 位元組（檔案、命令、ledger 行）的哨兵文字——
匹配＝「這段會話由 superpowers 編排」的決定性事實（六裁決 1 的 Deterministic Fingerprint 腿）。
它跨 runtime 成立：<b>同一 marker 文字在 foreign runtime 形態事件裡照樣命中</b>
（<code>test_identity_fingerprint_arm_agnostic…</code>＝身分臂無關證明）。正因為它是純文字指紋，
移植時<u>逐字元</u>搬遷（moved VERBATIM）＋同一編譯物件經 registry 橋接（
<code>interpretation.FINGERPRINTS["superpowers"] is _MARKER_RE</code> 由物件同一性釘守住——
若另起爐灶＝兩份指紋＝漂移，測即紅）。</p>
<p><b>出處引用法</b>：每個 block 的每個 row 帶 <code>cite</code> 字串，逐條註明「從哪個檔案
第幾行、依哪條契約、哪個 VERIFIED@ probe 搬來」（例上行：<code>contracts §2 sentinel;
VERIFIED@hermes git.14c58b5; moved from adapters/superpowers.py:42</code>）。grammar／
workflow／conformance／gating 各塊 rows 由<u>表達式衍生</u>自 <code>evidence_grammar.py</code>
表、<code>check_grammars.py</code> rows 與 descriptor 表（後者逐字搬遷、profile 現為業主）——
cite＝法律史，永不參照執行（§20：「cites are legal history, never matchers」），漂移由
derivation 表達式在結構上<u>不可能</u>。</p>

<h3>3.3 Derivator 參數化＋雙向陷阱回歸</h3>
<p><code>steps.derive_sdd_evidence(…, *, methodology=None)</code>＝keyword-only 參數化，預設
綁模組表<u>原物件</u>＝所有既有呼叫位元組等值；grammar matcher 家族
（<code>script_of_command</code>／<code>script_task_n</code>／<code>classify_append</code>／
<code>matched_ledger_lines</code>／<code>matched_claims</code>）加 optional rows 參數同法。
methodology→rows 的解析只發生在 <code>steps._evidence_view</code> <u>一處</u>（唯一適配點，
roster 釘死——<code>profiles.PROFILES</code> 在 registry 閘外的唯一出货讀取點由測守）。
「無 profile＝無證據面，禁止靜默繼承全域 rows」由一組<u>雙向陷阱</u>回歸鎖住
（<code>tests/test_v010_m2_port.py</code>）：</p>
<ul>
<li><code>test_trap_direction_foreign_tag_claims_nothing</code>——fakeflow 標籤的 run，位元組
<u>逐字是</u> superpowers contract 落地：零記錄、閘關死（防「全域 grammar 誤撈」方向）。</li>
<li><code>test_trap_direction_superpowers_claims_everything</code>——同一批位元組、superpowers
標籤：file-landed 記錄照出（防「過度收緊洩證據」方向）。</li>
<li><code>test_trap_mutation_silent_global_fallback_is_dead</code>——把 resolver 故意改成<u>被禁止的
樣子</u>（profile-absent→全域 legacy rows）→ foreign 腿立刻變非空＝雙向陷阱有牙，綠態非同義反覆。</li>
<li><code>test_wire_gone_without_profile</code>——runtime unregister → superpowers 標籤面也清空
（live table，無 snapshot）。</li>
</ul>

<h3>3.4 金標準 4-way EQUAL（44 端點＋scrub 說明）</h3>
<p>移植行為保持與否，不由宣稱背書：同一語料（sdd_home famA–famE 經真 <code>/ingest</code>
正門＋fakeflow 陷阱流）在新舊兩碼上跑<u>全 wire 端點</u>，逐回應 <code>json.dumps(sort_keys)</code>
＋SHA-256 → <code>before(8b51f41)×1 ＋ after×2 ＋ committed manifest</code> <b>4-way 等值</b>
＝<code>e4b868bc…084e9</code>（44/44 逐欄 manifest 相符，<code>docs/evidence/v010-m2/
golden/manifest.json</code>＋<code>golden_wire.py</code> 即比對器本身——無影子機制）：</p>
<table>
<tr><th>端點族</th><th>腿數</th><th>說明</th></tr>
<tr><td><code>/api/v1/instance</code>｜<code>/api/v1/stats</code></td><td>2</td><td>版本面＋六面統計</td></tr>
<tr><td><code>/api/v1/runs</code>（＋methodology=superpowers／=fakeflow／status=done 三過濾腿）</td><td>4</td><td>列表面（方法論過濾即身分平面）</td></tr>
<tr><td><code>/api/v1/runs?limit=1&amp;cursor=…</code> 分頁</td><td>6</td><td>游標分頁穩定性</td></tr>
<tr><td><code>/api/v1/runs/&#123;id&#125;</code> detail</td><td>6</td><td>RunDetail（tasks／rework／sdd_evidence 鍵全在載體內）</td></tr>
<tr><td><code>/api/v1/runs/&#123;id&#125;/interpretation</code></td><td>7</td><td>famA–E＋trap 每流一腿</td></tr>
<tr><td><code>/api/v1/runs/&#123;id&#125;/events?limit=5</code> 分頁</td><td>20</td><td>raw 面各流全頁</td></tr>
<tr><td><b>合計</b></td><td><b>44</b></td><td>＝ manifest 鍵數（本盤復核）</td></tr>
</table>
<p><b>scrub＝兩欄，且只刮<u>宣告欄</u></b>：<code>created_at</code>（wall clock at scan time）與
<code>interpretation_id</code>（uuid7）——對稱刮除，其餘一個位元組都不動。no-scrub 攻擊復核：
raw diff＝<u>恰 12×2 個宣告葉</u>、內容減 id 後逐位元組同（覆核席獨立重推）。金標準同時是
「全域回退」禁令的突變殺手：<b>MUT-1</b>——把讀取閘回退即金標準移位＋4 測紅。</p>

<h3>3.5 雙臂可搬運性金標準（runtime 中立法兌現）</h3>
<p><code>test_portability_dual_arm_identical_profile_observations</code>：<u>一份</u>邏輯
superpowers 語料（marker-bearing call、contract 路徑 ledger write、
<code>bash scripts/task-brief 2</code> 命令、assistant claim 散文）經<u>兩道門</u>落地——
(臂一) live <code>/ingest</code>（foreign runtime id <code>xrun</code>＋payload raw twins）、
(臂二) importer（真格式 state.db home＋sqlite-row raw twins）——profile 所供
<code>sdd_evidence</code> multiset（task_n／status／line-kind／text／strength／path×script/green，
零 id 欄）<b>逐筆相同且非空</b>。這是 v0.0.7/7.1 dual-arm multiset-equality 模式向證據面的延伸，
<u>首跑即過</u>——derivator 本就臂盲，因為它疊的每一 row 都鑰在 canonical 位元組上。
配套靜態面：matcher 欄反射式全六塊審計＋10-token runtime 詞彙名錄雙查證 <b>ZERO hits</b>
（僅存的 raw-grep 命中全是 PROVENANCE cite 裡的子串誤報——disPatch／authorized／
VERIFIED@hermes，無一是 matcher）；runtime 耦合面（<code>WRITE_CHANNELS</code> 工具名、
<code>_call_command</code> per-runtime arg keys）結構上<u>進不了</u> profile——grammar 塊在
§19 名冊根本沒有 channels 槽（<code>test_portability_runtime_coupling_lives_in_the_slice</code>）。
§20 RUNTIME-NEUTRALITY LAW 純 append 指名這些執行載體。</p>

<h3>3.6 M1 洞閉合記錄（複核五 MINOR＋M2-1 空釘）</h3>
<table>
<tr><th>洞（發現席）</th><th>內容</th><th>閉法（落點）</th></tr>
<tr><td><b>M-C</b> 跨主退帳洞</td><td>profile 註冊在 runtime A、退帳在 runtime B 時，無守衛的 pop 會把<u>他人</u>在表條目一起清掉</td><td>§20 退帳法：三 slice 一律「同物件且無 co-owner」守衛＋保留＋警告＝誠實降格（<code>_withdraw_slice</code>）</td></tr>
<tr><td><b>M-D</b> 跨閘 pop 洞（live 重現）</td><td>direct 閘退帳可能誤殺 runtime-slice 閘寫入的條目（兩閘同表但不同 owner 記錄）</td><td>同法收斂：ownership-record 在冊才 pop（雙閘寫入互見由單表同一性釘）</td></tr>
<tr><td><b>M-3</b> 淺不可變</td><td>凍結法落地前的過渡洞：register 後巢狀槽仍可變（頂層 frozen dataclass 罩不住 dict 內槽）</td><td><code>freeze()</code> 深罩：MappingProxyType／frozenset 視圖罩<u>同一批</u>容器＋可變內槽行測（拆 freeze→TypeError）</td></tr>
<tr><td><b>M-4</b> lint scope overclaim</td><td><code>test_import_direction.py</code> 宣稱範圍過寬（把非 profiles 檔也計入）</td><td>scope 改正＋§19 deferral 措辭同步（coverage-matrix 檢查歸移植刀＝M2 已實裝，讀 §19 與 spec §4.2 不再是兩副面孔）</td></tr>
<tr><td><b>M-5</b> cosmetic §19 標題 stray §</td><td>「## 19. §Profile-Registration」多一個 §——fix-BOTH 力學上不可能（會 mint <code>-</code> 行打自家 pure-additive 釘）</td><td><b>fix-NEITHER</b>（sentinel 與標題互consistent，M1 測原樣綠）＋<code>FIX_ROUND_RE</code> 留 evidence_grammar 模組＝第二資料源禁令（M2 宣告偏離③逐條核可）</td></tr>
<tr><td><b>M2-1</b> 空釘 freeze pin（T4 前唯一 MINOR）</td><td>registry 閘 freeze pin 槽位選了<u>既有</u> tuple＝斷言空轉（拆 freeze 全綠＝假牙）</td><td>就地閉 <code>3e3a6e1</code>：改帶可變內槽行（dict slot→TypeError）＋<b>負控制</b>（突變拆 freeze→該測必紅，實測 RED→復綠）——空釘由覆蓋轉為真釘</td></tr>
</table>

<h3>3.7 M4／M5 — UI 誠實面微刀（owner 12/07 改令，批准結算前落地）</h3>
<p><b>來龍</b>：M3「依賴面做真的」刀依 owner 令<b>止刀</b>（<code>b60a245</code>＝零
commit，只走 20 步勘查，worktree 與分支已清）；改令方向＝「依賴圖不做，
誤導源頭直接移除」。由此生出兩枚微刀，兩者皆<u>只動 web＋evidence</u>：
零 wire、零 contracts、後端零 diff、pytest 1123 原封。</p>
<p><b>M4（<code>8640720</code>）— 誤導 affordance 移除法</b>：TaskHierarchy 的
Tree|List 切換（原 <code>TaskHierarchy.tsx:304-312</code> 按鈕＋mode
<code>useState</code>）整組移除——<b>一個不改變事實面的選項不是選項</b>：兩個
face 同吃一組 FK 包含事實，切換只製造「用戶能挑看法＝兩種真相」的錯覺。
包含嵌套＝寬面唯一 face（F-1 事實層保留）；list face <b>永遠在 DOM</b>、
窄容器 ≤719px 以 lanes-face 模式 CSS <b>帶翻面</b>（零 JS 寬度分支）；
「Dependencies: Not observed」揭露行原樣（<b>揭露不是選項</b>）。新增回歸
釘：「M4 REGRESSION — toggle 去而嵌套列照渲染」（無命名按鈕、無
aria-pressed）。vitest 971→972。</p>
{fig("docs/evidence/v010-m4/m4-before-task-1440.png", "before（@1440，基線 <code>0243006</code> dist）：Tree／List 兩顆切換鈕＋aria-pressed 在場——M4 移除的誤導源頭。", 15)}
{fig("docs/evidence/v010-m4/m4-after-task-1440.png", "after（@1440）：切換鈕 0、命名元素 0、aria-pressed 0；嵌套列照渲染、companion face 在 DOM 但隱藏——事實層一個不少，選項一個不多。", 15)}
{fig("docs/evidence/v010-m4/m4-before-task-390.png", "before（@390）：舊窄面靠 JS 分支選 face。", 8)}
{fig("docs/evidence/v010-m4/m4-after-task-390.png", "after（@390）：CSS 帶翻面＝flat 堆疊列（companion ≥2 行）＋兩視窗水平溢位 0——窄屏誠實面由主題層承載，零 JS 寬度分支。", 8)}
<p><b>M5（<code>18497f8</code>）— 錨點導航事實閘法</b>：RunDetail 錨點 chips 列
（「Section anchors」）＝Run Overview 正下方獨立一列，名單由<u>純 derivation
<code>anchorModel</code></u> 產生、與區段 mount 同一顯示閘——<b>未觀察到的區段
不得在導航面暗示存在</b>：缺席 face 零 chip、空殼區段零 chip、表態-empty face
屬已渲染故照留。真按鈕＋<code>scrollIntoView</code>（絕非 href-hash，F-T4-R1）、
標籤＝區段無障礙名（EN 法、零括號）、觸控 40px token 地板、窄視口<b>換行</b>
不橫滾（@390/@360 overflow 0 實測）、<code>scroll-margin-top</code> 避開 sticky
表頭；IntersectionObserver 現視高亮<u>刻意不做</u>（零 JS 分支安全則整體省略——
裁決見 m5-report）。摺疊功能零引入（controller 裁決維持）。vitest 972→988。</p>
{fig("docs/evidence/v010-m5/m5-before-rundetail-1440.png", "before（@1440，基線 <code>bc2d5f4</code> dist）：無導航列——區段只能捲動尋找。", 15)}
{fig("docs/evidence/v010-m5/m5-after-rundetail-1440.png", "after（@1440）：5-chip 單列（distinct-tops==1）——名單＝該 run 事實閘後的已渲染區段，非硬編名冊。", 15)}
{fig("docs/evidence/v010-m5/m5-after-click-raw-events-1440.png", "點擊落點實證（@1440）：Raw Events chip→滾動落點乾淨（scroll-margin 不與 sticky 表頭打架）。", 15)}
{fig("docs/evidence/v010-m5/m5-after-strip-390.png", "after（@390）：chips 換行成 2 列、overflow 0——觸控地板與無橫滾律在窄視口照紀律。", 8)}
<p class="meta">兩刀盤上定讞：vitest <b>988</b>／40 files（971→972→988 零流失）／
tsc 0／build 423.45 kB／pytest 1123 原封／e2e trio 各一跑全綠
（<code>.superpowers/sdd-v010/m4-e2e-*</code>＋<code>m5-e2e-*</code> 留檔）／
opencc 清掃零簡體（M5 清掃時揪出一枚 U+786E 即改「確」——清掃在刀內，非刀後補）。</p>

<h3>3.8 批准後刀群 M6／M7／M8＋P-093/P-094＋M9 — 已依 owner 歸屬裁決釘為插版 v0.0.10.1</h3>
<p><b>定調（誠實律）</b>：Roy 12/07 批准的<u>是血統不是目錄</u>——tag
<code>v0.0.10</code> 打在 <code>ec4c1b5</code>（批准結算刀 tip，含 M1–M5），tag 註明
「post-approval rulings ride as later versions」。批准後 owner 續令的刀群（M6 拆
ladder、M7 重構、M8 辨認表擴充、P-093/P-094 閉帳、M9 Relations fold）全數落在<u>分支上、
v0.0.10 tag 外</u>——<u>不屬於</u>已批准的 v0.0.10 交付物；其版本歸屬已由 owner 12/07
裁決（「歸屬0.0.10.1」）以<u>插版</u>收口（慣例先例＝v0.0.8.1 <code>24608ab</code>）＝
release trio <code>1a8e13a</code>（版本字串紅線例外協定內）＋本地 annotated tag
<code>v0.0.10.1</code>@<code>9f3cdaa</code>（四部表列 3 CLOSED）。
 headline 誠實統計：這些刀<u>每一次金標準重跑都是同一 digest</u>
 <code>1bfc11af…f231d2</code>（M7 BEFORE@33f369d×2＝AFTER×2、覆核席獨立四重推；
 M8 before×2＝after×2；P-093／M9 web-only 免重跑）＝<b>批准後刀群零 wire 漂移</b>；
 且已由宣稱升級為 shipped tip 實測——<code>golden_wire.py</code> 對 <code>9f3cdaa</code>
 重跑＝<b>43/44 腿逐 byte 等值，唯一差腿＝<code>/api/v1/instance</code> 版本標籤腿
（trio 0.0.10→0.0.10.1 本身，先例 v0.0.8.1 同構），換腿重建 aggregate 與釘值
 <code>1bfc11af</code> 吻合</b>（<code>docs/evidence/v010-101/golden-reverify.txt</code>）。
 與 M2 證明名冊 <code>e4b868bc…084e9</code> 的唯一差腿＝同為 instance 版本標籤
 （T4 release-trio 0.0.9→0.0.10 的合法文字變動，43/44 端點逐 byte 同）。</p>
<p><b>M6（<code>bab9956</code>）— Methodology ladder 退場＋區內順序刷新</b>（owner 12/07 令）：
dashboard 的 Methodology ladder 元件＋掛點整組移除（derivator 與 8 支測留級——資料層不動，
退的是<u>無事實承載的呈現層</u>）；RunDetail 區內順序刷新＝certification 卡先於
task 樹、rework 移到 records 之後；chip roster 重推導（同 5 枚、序升冪——M5 事實閘
法原封）。前後證據 <code>docs/evidence/v010-m6</code>（recognized／noprofile 兩面
×before/after ＋ verification tile 順序腿）。盤上：vitest 988→991、pytest 1123 原封、
build 423.45→421.52 kB。零 wire、零 contracts。</p>
{fig("docs/evidence/v010-m6/m6-before-recognized-1440.png", "before（@1440，recognized run）：Methodology ladder 元件在場——M6 依 owner 令移除的呈現層。", 15)}
{fig("docs/evidence/v010-m6/m6-after-recognized-1440.png", "after（@1440）：ladder 0（facts：<code>ladder:0／ladderHead:0</code>）、區內順序＝certification→task 樹→…→rework 照新序渲染；overflowX 0。", 15)}
{fig("docs/evidence/v010-m6/m6-before-noprofile-1440.png", "before（@1440，noprofile run）：無方法論剖面 run 的 ladder 殘影面。", 15)}
{fig("docs/evidence/v010-m6/m6-after-noprofile-1440.png", "after（@1440，noprofile run）：ladder 0＋事實閘誠實面原樣（缺≠0 律不因退元件而鬆動）。", 15)}
{fig("docs/evidence/v010-m6/tile-after-recognized-verification.png", "順序刷新幾何腿（@1440）：verification tile 新 y 序（certification 先於 task 樹、rework 移到 records 後之渲染實證，facts JSON 留檔）。", 10)}
<p><b>M7（<code>8676cc8</code>，merge <code>5f1775e</code>）— 證據閘重構刀</b>（owner 令
「M6 完成自動接續」；karpathy 三律＋ADR-0005/0006）：<b>5 landed</b>——①grammar
閘改 profiles live-derived（註冊即出欄／除名即除欄釘，含 throwaway profile 端到端腿）、
②skill-steps 橋退場、③<code>trace</code> Literal 拓寬為 str（零 wire 觸碰——
FROZEN 列舉在 wire 層原封）、④全域 test-辨認搬家 <code>TEST_OBSERVED</code>
（byte-ident 搬遷＋redline 釘 DECLARED AMENDMENT 四行）、⑤<code>runRow</code> roster；
<b>8 REJECTED 全舉證入冊</b>（<code>docs/evidence/v010-m7/DEBT.md</code> journal——
「不順手美化」由拒絕列證明，非宣稱）。覆核 <b>ACCEPT</b>（金標準四跑獨立重推
同 hash；退橋實驗雙 HARD RED）；F1（閘只釘有面）由 controller 就地 absence 釘
＋負控制結清（<code>cbb033b</code>）。盤上：pytest 1120+3→1133+3（+13 釘）、
vitest 991→992、golden 現釘 <code>1bfc11af</code> 首見＝M6 之後恆定。</p>
<p><b>M8（<code>418158f</code>＋<code>002ffb3</code>，merge <code>67b198c</code>）—
全域 test-runner 辨認表 7→19 列</b>（owner 12/07 雙裁：辨認表<u>留全域、不進
profile</u>——方法論不得綁語言／框架，planes 法 <code>330a3e0</code>；但表要擴充）：
新增 12 列（rspec／phpunit／dotnet test／Maven-Surefire／Gradle（含 mvnw wrapper
臂）／GoogleTest／ctest／prove／mix／unittest／nose2／mocha），<b>12/12 目標全上、
0 拒 cite</b>——每列三件套＝正例輸出 cite 官方文檔＋負例（0 tests 假綠單向法）＋
近反例，禁憑印象寫 pattern（R15 註冊表法）。金標準 <b>byte-equal 不變</b>
（語料無新 runner 事件＝delta 空）、無 wire enum 變動＝免 RE-PIN；+68 三件套釘
（pytest 1201+3）。覆核揪出 <b>F-M8-1</b>（失敗守衛對 word-first colon 詞表失靈：
<code>Failed: N</code>／<code>Failures: N</code>／<code>"errors": N</code> 詞序）
就地閉 <code>64762d2</code>：詞序自由 vocab＋6 釘含 anti-over-guard 面；golden 照樣不動。
紀律沉澱成 skill（argus-runner-row-expansion）。</p>
<p><b>P-093 閉刀（<code>d19135b</code>＋docs <code>3d9f44a</code>）— 登記表覆蓋缺口收口</b>
（P-094 merge-trailer 政策照實仍開，見四部表）：雙 task-kind parent
衝突 fixture 補齊<u>模型＋渲染雙面</u>（<code>web/src/tasksModel.test.ts</code>：
branches=3、<code>edge</code> undefined、兩腿標註、conflict 在列不修復、§14 文案法；
<code>web/src/views/TaskHierarchy.test.ts</code>：三列可見、零 "Child tasks" 嵌套、
首屏雙 parent 標註＋conflict flag）；負控制＝把 <code>edges.length === 1</code> 突變
成 <code>&gt;= 1</code>（h2-review M2 本體）→<u>恰這兩支釘紅</u>、45 綠
（<code>docs/evidence/v010-p093/negative-control.txt</code>）。vitest 992→994 零流失、
pytest 1210+1 原封（web-only＝免 RE-PIN）。登記表 P-093 標閉（除名記錄留痕）；
<u>本節點沒有新截圖</u>——衝突面住在測試與既有 h2-probe tree 面（2.1），不另拍。</p>
<p><b>M9（<code>086c49a</code>）— Relations fold＋U1 六面 figure 重拍</b>（owner 12/07
令「Relations左邊也太空，把relations做成能fold起來」）：RunDetail 方法論 facets 欄的
Relations 面改成<u>房內揭露慣例</u>（TaskHierarchy/V3 系＝aria-expanded 鈕＋條件式
body，非藏而不毀）；摘要列＝「Relations — N edges observed」＋零態誠實字
「No relations observed」（EN、零括號，§14 文案法）。<b>預設律</b>：有邊＝展開（沒有
法律叫藏事實）、零邊＝摺疊（正是死白案情），一 Enter 之遙可展開全句。摺疊態
Relations 收攏成一列、Evidence completeness 接上 flow——五視窗（1440/1024/768/390/
360）實測零溢位、零碰撞、touch ≥40px、Tab/Enter/Escape 鍵盤腿全綠。純規則住
<code>runModel.relationsDisclosure</code>（折 Model law——view 只接 first-paint 規則）；
vitest 994→1003（+9 釘）、pytest <b>1210＋1 原封</b>（web-only＝免 RE-PIN）、golden 免重跑
（同 P-093 先例）、e2e trio 一跑全綠。<u>本刀另重拍</u>報告內六枚 v009-u1 era figure
（u1-01/02/03/05b/06/07——Tree|List affordance 已被 M4 移除，舊面過期）＝
<code>docs/evidence/v010-m9/shots/u1r-*</code>（同路線同 seed，現行 tip＋Part A 上機；
原圖如實保留 <code>docs/evidence/v009-u1/</code>，歷史不改寫）；m4-before/after 對照對
<u>不動</u>（那是刻意的 before）。決定論＝重跑×2，名冊四張面逐 byte 等值，含 uuid7
宣稱葉的三張（u1r-02/03＋fold 視窗）如實宣告輪轉（m6 先例），<code>determinism.txt</code>
逐檔判詞在冊。</p>
<p><b>P-094 閉刀（代碼 <code>41bc05d</code>＋登記表 <code>80b3b88</code>）— merge-trailer 紀律入法</b>
（final-review-B §3 MINOR-1 政策落地）：結算 merge 自此一律經
<code>scripts/settle_merge.sh</code>（精確 <code>Co-authored-by</code> trailer＋
<code>--no-ff</code>＋髒樹即拒）＋純字串釘×2（負控制＝拆 trailer／拆 flags 即死，
<code>docs/evidence/v010-p094/negative-control.txt</code>）。盤點如實：全血統 30 筆缺
trailer merge（名冊 <code>docs/evidence/v010-p094/inventory.txt</code>）釘於 tag 血統或
級聯後代＝<u>零改寫</u>，本刀只前瞻。pytest 1210→<b>1212＋1</b>（＋2 釘，零流失）、
後端零 diff、bash -n 綠。</p>
<p><b>插版收口（trio <code>1a8e13a</code>＋docs <code>eb71cc3</code>＋ledger
<code>ad32c34</code>＋golden 佐證 <code>9f3cdaa</code>）</b>：owner 12/07 歸屬裁決
「歸屬0.0.10.1」落地——release trio 0.0.10→0.0.10.1（<code>query.RELEASE_VERSION</code>＋
<code>app.py</code> FastAPI version＋<code>test_backend_api</code> 釘；APP_BASE 同刀復釘
<code>e70d78ea…</code>→<code>91c8ba48…</code>，唯一 diff＝版本行；<code>CONTRACT_VERSION</code>
留 0.0.3、<code>PRODUCED_BY</code> 刻意留 @0.0.7.1——scan 邏輯零動）；tag
<code>v0.0.10.1</code> 本地 annotated 落於收口 tip（批准前，如實）；收口刀另跑 e2e trio
97 legs×2 全綠＋pip-install 乾淨 venv 腿（import→0.0.10.1）。佐證刀（<code>9f3cdaa</code>）
對 shipped tip 實跑 <code>golden_wire.py</code>＝43/44 label-leg 復核（見本節 headline 段）。</p>
<p class="meta">批准後刀群盤上定讞：vitest <b>1003</b>／40 files（988→991→992→994→1003
零流失）／tsc 0／build 422.09 kB／pytest <b>1212 passed＋1 skipped</b>（P-094 閉刀實測＝
<code>.superpowers/sdd-v010/p094-report.md</code>，插版收口刀復跑同值；鏈上 P-093＝1210＋1）／golden
<b>1bfc11af 全程不變</b>（shipped tip 換腿重建吻合）／e2e trio 各刀 ×2 全綠（<code>docs/evidence/v010-m7/trio</code>／
<code>v010-m8/trio</code>＋<code>m6-e2e-*</code>＋<code>m9-e2e-*</code> 留檔）／opencc 各刀刀內清掃零簡體。</p>

<div class="part"></div>
<h2>第四部 · 未結與風險表（如實列，無隱藏）</h2>
<table>
<tr><th>#</th><th>項</th><th>狀態</th><th>指針／說明</th></tr>
<tr><td>1</td><td>v0.0.9 批准門</td><td class="ok">APPROVED — Roy 12/07 親批；tag 已落地</td><td>ROADMAP ✅ 旗已翻；annotated tag <code>v0.0.9</code> peel＝<code>aca2438</code>（controller 動作已完成，本刀盤上復核相符）</td></tr>
<tr><td>2</td><td>v0.0.10 批准門</td><td class="ok">APPROVED — Roy 12/07 親批；tag 已落地</td><td>tag <code>v0.0.10</code> peel＝<code>ec4c1b5</code>（批准結算刀 tip＝M1–M5＋結算血統）。批准後的 M6–M9＋P-093/P-094 <u>不在 tag 線內</u>（3.8）——批准判斷涵蓋的是該血統，不是分支現況；該批刀現已另行入版＝列 3/4</td></tr>
<tr><td>3</td><td>批准後刀群版本歸屬</td><td class="ok">CLOSED — owner 12/07 裁決「歸屬0.0.10.1」</td><td><code>bab9956</code>／<code>8676cc8</code>／<code>002ffb3</code>＋<code>64762d2</code>／<code>d19135b</code>／<code>086c49a</code>＋<code>41bc05d</code> 諸刀以<u>插版</u>收口（慣例先例 v0.0.8.1 <code>24608ab</code>，ROADMAP「插版位慣例」條）＝release trio <code>1a8e13a</code>＋tag <code>v0.0.10.1</code>@<code>9f3cdaa</code>（列 4）；證據＝CHANGELOG §v0.0.10.1＋ledger 收口段。本報告＝刀四復釘（原「一裁即定 trio＋血統列重釘」如約兌現）</td></tr>
<tr><td>4</td><td>v0.0.10.1 插版釘</td><td class="ok">APPROVED（歸屬裁決＝owner 12/07「歸屬0.0.10.1」）；release 批准門未翻</td><td>annotated tag <code>v0.0.10.1</code> peel＝<code>9f3cdaa</code>＝heads/v0.0.10 現 tip（本地，批准前如實標注）；盤面 1212＋1／vitest 1003／golden 換腿重建吻合（<code>docs/evidence/v010-101/golden-reverify.txt</code>）；docker host 面 0/4 見列 5</td></tr>
<tr><td>5</td><td>Docker／GX10 真機面</td><td class="warn">NOT RUN（各版段）</td><td><code>docker/CHECKLIST.md</code>：v0.0.9 段 <b>0/6</b>、v0.0.10 段 <b>0/6</b>、v0.0.10.1 段 <b>0/4</b>（沙箱面已全綠，只有真機能關的項）；v0.0.8.1（0/5）、v0.0.8（0/8）與更早各段未閉項照實掛賬（沙箱無 daemon——指令明示不得以本地測代替）</td></tr>
<tr><td>6</td><td>P-093</td><td class="ok">CLOSED — 12/07 閉刀</td><td>雙 task-kind parent 衝突 fixture 模型＋渲染雙面 shipped（<code>d19135b</code>，除名記錄 <code>3d9f44a</code>）；負控制＝h2-M2 突變恰紅這兩支釘（<code>docs/evidence/v010-p093/negative-control.txt</code>）；vitest 994 零流失。詳 3.8</td></tr>
<tr><td>7</td><td>P-094</td><td class="ok">CLOSED — 12/07 閉刀</td><td>merge-trailer 政策落地（<code>41bc05d</code>＋登記表除名記錄 <code>80b3b88</code>）：結算 merge 前瞻一律經 <code>scripts/settle_merge.sh</code>；血統 30 筆缺 trailer merge 名冊在冊（<code>docs/evidence/v010-p094/inventory.txt</code>）＝零改寫。v-next 表此時唯<u>P-091（機制腿已併兩腿未閉）／P-092（設計入冊實作未起）</u>仍在冊</td></tr>
<tr><td>8</td><td>P-091</td><td class="warn">機制已併，兩腿未閉＝不除名</td><td>①grammar_scoped wire 分支（本版刻意不接——現盤 unrecognized run 行為與 v0.0.9 完全相同，需自備 additions＋RE-PIN）；②Q6 真實外部 Profile 雙軸驗證</td></tr>
<tr><td>9</td><td>Q6（改定義＝Hermes Kanban 方法論）</td><td class="warn">設計刀進行中</td><td>owner 12/07 令改定義（ROADMAP v0.0.11 節 <code>cadfbbd</code> 開節＝Superseded 鏈取代 Spec Kit/OpenSpec 行）；範圍初稿開工前經設計刀定稿。如實報：ROADMAP 該節現標「未開工」＝cadfbbd 時點，設計刀並行進行中（本刀未讀其工作檔，僅 existence 復核）</td></tr>
<tr><td>10</td><td>C-1／C-2（D2 carry 文件刀）</td><td>待文件刀</td><td>C-1＝§18 PROPOSED 標記轉正；C-2＝OpenSpec 引用行重釘</td></tr>
<tr><td>11</td><td>M2 adapters re-export 八邊退場</td><td>入冊（NOTE-1）</td><td>migration §8.5 正名刀範圍：import 身分現由 <code>runtimes_registry.py:82</code> 單點＋FINGERPRINTS 物件釘×2＋五檔 adapter-path import 釘<u>承重</u>，本刀不可拆</td></tr>
<tr><td>12</td><td><code>depends_on[]</code> instrumentation</td><td>登記建議（非承諾）</td><td>task-bearing tool_call payload 加 <code>depends_on[]</code> 才能關依賴邊——指令 §0 禁令：無資料源可填＝假欄位，本版不做</td></tr>
<tr><td>13</td><td>owner 可選項（N1 浮出）</td><td>未擅動</td><td>ds-section／ds-tooltip documented-negative；「1 rework instance attach(s)…」語法（both-or-neither 律）</td></tr>
<tr><td>14</td><td>A-1</td><td class="ok">已閉</td><td>owner 12/07 裁決 A（結構性豁免）→ e2e_v008_r5 44/44 ×2；<b>非本版引入之缺陷</b></td></tr>
</table>
<p class="meta">登記表（v-next）散文與 ROADMAP「未結」段<u>本刀只讀比對相符</u>：
P-091 機制腿已併兩腿未閉／P-092 設計入冊／P-093 已閉（除名記錄）／P-094 已閉（除名記錄，
<code>80b3b88</code>）——ROADMAP 與本表逐條一致（<code>docs/ROADMAP.md</code> v0.0.10 節未結段＋v-next 表＋
v0.0.11 節；不符即報不改。本刀＝純報告重釘，除本 evidence 目錄外零 ROADMAP／CHANGELOG 編輯。</p>
<p class="meta">版本字串盤面（trio 例外協定，各版同案）：<code>query.RELEASE_VERSION</code>＝
0.0.9／0.0.10／0.0.10.1（插版 trio <code>1a8e13a</code>）三層齊動；<code>CONTRACT_VERSION</code> 留 0.0.3（v0.0.9 additive 不升約＝ADR-0004；
v0.0.10 連 additive 都沒有）；<code>interpretation.PRODUCED_BY</code> 刻意留
<code>@0.0.7.1</code>——「stamp 跟 scan 邏輯走，不跟 release label」先例（v0.0.6→v0.0.9 一脈）＋
表態裁決：derivator <u>簽名</u>動了（＝v0.0.10 範圍③本體），但戳跟的是產 interpretation record 的
<u>掃描邏輯</u>，重打戳＝對既有 record 宣誓謊言；「行為保持」由金標準 4-way EQUAL <u>實測</u>背書。
全文＝CHANGELOG 兩節 release-trio。</p>

<div class="part"></div>
<h2>自查 · 追溯表（Roy 指令 → 本報告章節 → 證據）</h2>
<table>
<tr><th>#</th><th>Owner 指令（日期・語境）</th><th>本報告落點</th><th>證據（截圖／測試／檔案）</th></tr>
<tr><td>1</td><td>12/06 v0.0.9 指令書五群組（v-next 清帳／task hierarchy／rework／workflow／UI refinement）</td><td>2.1–2.5</td><td>CHANGELOG v0.0.9 節；test_v009_h1_tasks.py／test_v009_k1_rework.py；§5.4 矩陣 65 legs</td></tr>
<tr><td>2</td><td>12/06 六裁決（設計預設）</td><td>2.6 表→3.1/3.2 落地</td><td>owner-decisions.txt 逐字；profiles/__init__.py；§19</td></tr>
<tr><td>3</td><td>12/07 MEP 定案「就用 strategy+specification+registry／把 superpowers 做出來再跟原版對照（不做 open spec, spec kit)／其他問題都選你建議的」</td><td>2.6＋第三部全部</td><td>ROADMAP v0.0.10 節；CHANGELOG 法七條；金標準 4-way EQUAL</td></tr>
<tr><td>4</td><td>12/07 A-1 裁決 A</td><td>2.6 A-1 結算</td><td><code>7d6df37</code>；e2e_v008_r5 44/44 ×2（v010-m2/e2e-r5-normalized-run&#123;1,2&#125;.txt 留檔）</td></tr>
<tr><td>5</td><td>12/07 runtime 中立法中途令</td><td>3.5＋2.6</td><td>test_portability_dual_arm…（首跑即過）；§20 純 append；REPORT.md A.1 審計表</td></tr>
<tr><td>6</td><td>12/07「0.0.9做完接著做」＋收尾交付＝合併報告一份（格式循 v008-0081 先例）</td><td>本文件全部</td><td>28 張截圖（清單＋sha 見下）；build 腳本人庫</td></tr>
<tr><td>7</td><td>12/07 改令：依賴圖不做（M3 止刀）、Tree 選項「直接拿掉」＋錨點導航（M4/M5）</td><td>3.7＋一頁總覽曲線</td><td><code>8640720</code>／<code>18497f8</code>；<code>docs/evidence/v010-m4/</code>＋<code>v010-m5/</code>（before/after 四對＋facts JSON）；m4/m5-report 留檔</td></tr>
<tr><td>8</td><td>12/07 批准令「批准0.0.9, 0.0.10」＝批准結算刀</td><td>首部批准狀態＋四部表 1/2 列</td><td>ROADMAP ✅（兩節）；CHANGELOG 標題轉親批交付；ledger 結算行；tag 現盤已在冊（controller 落地，本刀 peel 復核）</td></tr>
<tr><td>9</td><td>12/07 批准後續令：M6 拆 ladder＋區內順序、M7 債刀自動接續、M8 辨認表「留全域＋擴充」、P-093 收口</td><td>3.8＋四部表 3/6/7 列</td><td><code>bab9956</code>／<code>8676cc8</code>＋<code>5f1775e</code>／<code>418158f</code>＋<code>002ffb3</code>＋<code>64762d2</code>／<code>d19135b</code>；<code>docs/evidence/v010-m6</code>（5 面）＋<code>v010-m7/DEBT.md</code>（5 landed/8 rejected）＋<code>v010-m8/JOURNAL.md</code>＋<code>v010-p093/negative-control.txt</code>；刀誌各 DONE 行</td></tr>
<tr><td>10</td><td>12/07 批准後續令：「Relations左邊也太空，把relations做成能fold起來」</td><td>3.8（M9）＋2.1/2.3/2.4 六面重拍</td><td><code>086c49a</code>（vitest 1003＝+9 fold 釘）；<code>docs/evidence/v010-m9/</code>（u1r_shots.py 60 legs×2 跑＋facts＋determinism.txt＋11 面 u1r PNG）；<code>.superpowers/sdd-v010/m9-report.md</code>＋m9 trio 留檔；報告＝刀三重釘</td></tr>
<tr><td>11</td><td>12/07 歸屬裁決「歸屬0.0.10.1」＋P-094 閉刀＋v0.0.11 開節（Q6 改定義）</td><td>首部血統／3.8／四部表 3/4/7/9 列</td><td>trio <code>1a8e13a</code>＋tag <code>v0.0.10.1</code>@<code>9f3cdaa</code>（本刀 peel 盤上復核）；CHANGELOG §v0.0.10.1；ledger 收口段；<code>docs/evidence/v010-101/golden-reverify.txt</code>（43/44 label-leg）；<code>41bc05d</code>＋<code>80b3b88</code>＋<code>cadfbbd</code>；報告＝本刀（刀四）重釘</td></tr>
</table>

<h4>截圖清單（全部真 app＋真 <code>/ingest</code> 門渲染；出處目錄＋commit pin 逐檔標注）</h4>
<table><tr><th>檔（相對 repo 根）</th><th>sha256（前 16）</th><th>大小</th></tr>
""" + "\n".join(
    f"<tr><td><code>{s}</code></td><td class='mono'>{SHA[s][0]}…</td><td class='mono'>{SHA[s][1]}</td></tr>"
    for s in SHOTS) + """
</table>
<p class="meta"><b>重建規則</b>：①本 HTML 與 PDF＝<code>docs/evidence/build_v009010_combined.py</code>
產出——所有動態值釘三 tag（peel）＋分支 tip＋sentinel 盤上復核不符即<u>拒絕產出</u>（本檔跑時已核
<code>git rev-parse v0.0.9&#123;^commit&#125;</code>／<code>v0.0.10&#123;^commit&#125;</code>＝批准血統（tag 由
controller 落地，嚴核不豁免）＋<code>v0.0.10.1&#123;^commit&#125;</code>＝插版釘（刀四新增，peel 形照慣例）＋
<code>heads/v0.0.10</code>（允本刀自身 docs-only 推進：祖先銓＋
argus/web/contracts/tests 零 diff 方放行）＋<code>sha256sum openapi</code>＋<code>GOLDEN.sha256</code>×3
（M2 名冊＋M7/M8 現釘等值）＋<code>v010-101/golden-reverify.txt</code> 含現釘 hash（43/44 label-leg
宣稱佐證，缺席即拒產））；
圖片取自已入庫 PNG（本重釘刀例外如實記＝①b）；②截圖逐檔引自
v0.0.9 各刀<u>已入庫</u>渲染證據（<code>v009-n1</code>／<code>v009-w1</code>／<code>v009-u1</code>
目錄＋PROVENANCE/facts 檔）＋H2 探針留檔 <code>.superpowers/h2-probe</code>（drill 圖＝
<code>task-hierarchy-drill.png</code>）＋批准結算刀補入 M4/M5 微刀<u>已入庫</u>前後證據
（<code>v010-m4</code>／<code>v010-m5</code>）＋本重釘刀補入 M6 前後證據
（<code>v010-m6</code>，seed 42 語料＋facts JSON），其 sha 名冊如上，
改一個位元組即名冊不符；①b＝M9 重拍刀：六枚 <code>v009-u1</code> era 面（Tree|List
affordance 已不存在）以 <code>docs/evidence/v010-m9/u1r_shots.py</code> 對現行 tip
重拍為 <code>shots/u1r-*</code>（同路線同 seed，Part A fold 上機），原圖<u>不動</u>；
決定論重跑×2 逐檔判詞見 <code>docs/evidence/v010-m9/determinism.txt</code>；P-093 閉刀無新截圖（衝突面住在測試雙面＋
<code>negative-control.txt</code>，如實引路徑不補拍）；
③簡體字清掃＝opencc 慣例之沙箱等價（本盤無 opencc 裝載）＝常見簡體字元黑名單掃描＋繁簡
混排偵測，零命中（術語 EN 原詞與 owner 中文引文照 v008 包慣例 KEEP＋DECLARE：未來 zh→EN
清掃刀禁止轉換）。</p>

</body></html>"""

html = HTML
open(OUT_HTML, "w", encoding="utf-8").write(html)
print("HTML:", OUT_HTML, f"{os.path.getsize(OUT_HTML):,} B")

# 簡體黑名單掃描（沙箱 opencc 等價——僅收簡體獨有字形；命中→印上下文人工複核）
SIMP = set("与这为产对开关运轮汇报额预统规则谢让议艺术显单记设测验贝"
           "领国际别长门问阳场厂尘极级应术样机书"  # 估可域＝繁簡同字不列；余為簡体独有
           "众复离严导属历厉双变观词译诚话询该详误语说请读调谈谓赠赵赶跃态陈险难价"
           "众复级极应达离严导层属历厉双变观词译诚话询该详误语说请读调谈谓赠赵赶跃态陈险难价"
           "优伞体佣侣侦储们会网刚删杂刘协杀权则诊鉴银锁镜马驹驾骑鸟鸡鸣鸿鹏齐齿华厅"
           "发涂陆队证")
hits = sorted({c for c in html if c in SIMP})
print("SIMP-LIKE HITS:", hits if hits else "none")
for c in hits:
    i = html.index(c)
    print("  ctx", c, repr(html[max(0, i - 18):i + 18]))
if hits:
    sys.exit("SIMP hits need adjudication — fix wording or whitelist with note")

# PDF
out_pdf = OUT_HTML.replace(".html", ".pdf")
r = subprocess.run(["chromium", "--headless", "--disable-gpu", "--no-sandbox",
                    "--no-pdf-header-footer", f"--print-to-pdf={out_pdf}",
                    "file://" + OUT_HTML], capture_output=True, text=True, timeout=240)
if not os.path.exists(out_pdf):
    print(r.stderr[-2000:]); sys.exit("PDF FAILED")
import pypdf
n = len(pypdf.PdfReader(out_pdf).pages)
print("PDF:", out_pdf, f"{os.path.getsize(out_pdf):,} B", f"pages={n}")
