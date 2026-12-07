#!/usr/bin/env python3
# Argus v0.0.11 設計刀 — 2 頁 exec PDF 產生器（自包含、可重跑位元組相同）
# 用法：python3 docs/evidence/v011-design/build_v011_plan.py
# 血統：本檔是 docs/superpowers/plans/2026-12-07-argus-v0011-design.md 的
# 手機閱讀摘要版；任何計畫書正文改動＝本檔須同步重釘（exec 摘要版無 tip 釘，
# 因 docs-only 設計刀無可釘代碼 tip——誠實標註於頁腳）。
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))  # 4 up: v011-design→evidence→docs→repo
OUT_HTML = os.path.join(ROOT, "docs/evidence/v011-design/argus-v011-plan.html")
OUT_PDF = os.path.join(ROOT, "docs/evidence/v011-design/argus-v011-plan.pdf")

CSS = """
@page { size: A4; margin: 13mm 12mm; }
* { box-sizing: border-box; }
body { font-family: 'Noto Sans CJK TC','PingFang TC',sans-serif;
  font-size: 10.4px; line-height: 1.5; color: #17202a; margin: 0; }
h1 { font-size: 17px; margin: 0 0 2px; }
h2 { font-size: 12.5px; margin: 9px 0 3px; border-bottom: 1.4px solid #17202a;
  padding-bottom: 1px; }
.kicker { color:#5f6c7b; font-size:8.4px; margin-bottom:6px; }
table { width:100%; border-collapse: collapse; margin: 2px 0 4px; }
th, td { border: 0.6px solid #aeb8c2; padding: 2px 4px; text-align:left;
  vertical-align: top; }
th { background:#eef2f6; font-size:9.6px; }
.rec { background:#e7f4ea; } .no { background:#fbeaea; }
.pill { display:inline-block; border:0.8px solid #17202a; border-radius:8px;
  padding:0 5px; font-size:8px; margin-right:3px; }
.page { page-break-after: always; }
.page:last-child { page-break-after: auto; }
.foot { margin-top:8px; border-top:0.6px solid #aeb8c2; padding-top:2px;
  color:#5f6c7b; font-size:7.6px; }
b.q { color:#7a3d00; }
"""

P1 = """
<h1>Argus v0.0.11 — Hermes Kanban 方法論・設計計畫書（exec，2 頁）</h1>
<div class="kicker">設計刀產出 2026-12-07 · 零代碼 · 正式版＝docs/superpowers/plans/2026-12-07-argus-v0011-design.md ·  FACT/PROPOSAL/UNVERIFIED 標記制</div>

<h2>1｜現在新增一個方法論要加哪些東西（post-M7 實路徑盤點）</h2>
<table>
<tr><th>步驟</th><th>內容</th><th>成本</th><th>會咬人的點</th></tr>
<tr><td>C1 profile 模組</td><td>argus/profiles/&lt;id&gt;.py 六段純資料（identity/grammar/workflow/conformance/gating/meta），逐行帶 cite</td><td>2–4d</td><td>引證不到語料的語法列不得上線（M8 律）</td></tr>
<tr><td>C2 conformance</td><td>每語法行↔pin test、每規則↔反例；pytest 收集期強制存在</td><td>2–3d</td><td>測試必先於註冊同刀落地</td></tr>
<tr><td>C3 註冊接線</td><td>registry tail（內建）或 profiles.register()（第三者）；normalizers/ 紅線不得碰</td><td>0.5d</td><td>—</td></tr>
<tr class="no"><td>C4 身分餵入 ★縫</td><td>identity 平面今天只讀 RuntimeSpec.fingerprints 的編譯物件；profile.identity 是宣示權威但無乾淨注册-only 路</td><td>1–2d</td><td>interpretation.py+storage.py 有 hash-pin；紅線檔不可改</td></tr>
<tr><td>C5 derivator</td><td>證據面「形狀」仍是 steps.py 代碼（sdd 形）；kanban 的新形狀要進 _evidence_view 單點</td><td>2–3d</td><td>R15：衍生碼源碼禁方法論字彙</td></tr>
<tr><td>C6 wire</td><td>&lt;id&gt;_evidence additive key＋openapi RE-PIN；methodology 欄禁 enum</td><td>1d</td><td>contracts 純 append（§21）</td></tr>
<tr><td>C7 board 端點</td><td>跨 run 全域視圖無既有面→新 GET /api/v1/board（純讀、read-time 衍生）</td><td>1.5–2d</td><td>新 golden 腿＝aggregate 依慣例刀內重釘</td></tr>
<tr><td>C8 活動詞表</td><td>maps/hermes.toml 加 kanban_* 行＋mapping_version bump（現況 kanban 事件進表判 UNKNOWN）</td><td>0.5d</td><td>此＝runtime 面，正是解耦法要的安放處</td></tr>
<tr><td>C9–C10 測試+UI</td><td>降級矩陣/亂序重放/雙臂 portability；方法論名自動自 wire 平面化（零前端名冊）；板視圖另計</td><td>2d＋K3</td><td>view_hints 機制仍缺（P3 帳）</td></tr>
</table>
<b>合計 ≈12–18 人日</b>（Path A declared-only ≈0.5–1d）；必留綠燈：fakeflow/fake-runtime 對稱套件零 diff、superpowers 金標準 1bfc11af 不變（kanban 對既有語料零新事件→44 腿逐 byte 等值）。

<h2>2｜「綁 Hermes runtime」怎麼過 owner 自己的解耦法</h2>
<table>
<tr><th>軸</th><th>判定</th></tr>
<tr><td>身分軸</td><td><b>不違規。</b>kanban 證據只存在於 kanban 跑過處 ＝ superpowers marker 只存在於 superpowers 跑過處，同構＝方法論原生載體。法管「機制不硬編 runtime 呼叫」，不管「事實住在哪個世界」（markers ride the runtime＝本倉 slice-4 明文先例）。</td></tr>
<tr><td>觀測軸</td><td>誠實承認：kanban_* 是 Hermes 詞彙。解法：<b>名稱 regex 住 identity 行（event_scope=tool_call，槽已存在）＋語義 grammar 鍵 args 內容/路徑/命令文本</b>（法列 neutral surfaces）；工具→category 住 runtime map。fake-runtime 雙臂構造驗證「不只 hermes 跑得通」。<b class="q">→Q1 請 owner 定詞彙歸屬。</b></td></tr>
<tr><td>資料軸</td><td>真耦合是 transport：kanban DB 住主機、沙箱不可達（實證）。T-a events 摄入（零新通道，主軸，但帶外改動不可見）／T-b export→importer 臂（全域真值＋快照語義要立約，+3–4d）／T-c 直連 DB＝違反紅線，除名。<b class="q">→Q3 帶外真值要不要。</b></td></tr>
</table>

<h2>3｜UIUX（board）</h2>
頂層路由 <b>#/board</b>（板＝跨 run 全域態，per-run tab 破語義）。欄＝profile 宣告的狀態詞表（declared columns＋fact-filled cells＋零觀察欄標「no tasks observed」＋最右 <b>Unplaced</b> 收盤＝「存在已觀察、狀態無觀察」）；卡＝task，依賴邊顯式事實→實線（v0.0.9 因果律沿用）；卡→Task 抽屜→既有 RunDetail（漸進披露）。Live＝既有 SSE 幀只當觸發器→refetch（live.ts「永不假插列」）＋watermark「as of seq N」角標（instance version-label 判例同款）。≥1280 全欄板／768–1023 scroll-snap 欄頁／&lt;768 堆疊欄組（40px 觸控、EN 文案、截斷+title 家法全沿用）。
"""

P2 = """
<h2>4｜難點研究（各題已選路）</h2>
<table>
<tr><th>難點</th><th>裁決建議</th></tr>
<tr><td>(a) 狀態轉換事件不存在</td><td>不新增 event kind（紅線）。read-time 現值衍生（最後觀察 status＋observed_at＋來源 event_id）；帶外差異至多陳述「兩次觀察間變了」。教訓同 v0.0.9/10 依賴面。</td></tr>
<tr><td>(b) 新鲜度 vs 重放決定論</td><td>board＝同事件集合的純函數（亂序重放釘自動覆蓋）；固定 corpus 走 golden，live 差僅 watermark 欄（列名豁免腿，禁蔓延）。</td></tr>
<tr><td>(c) 身分指紋內涵</td><td>mutating 呼叫（complete/create/move/block/comment/attach）才觸發身分；「查過看板≠在用 kanban」＝「有 spec 檔≠在用 SDD」同構。<b class="q">→Q2 確認。</b></td></tr>
<tr><td>(d) 多板</td><td>board 維度＝泳道；無 board 值→not_observed 預設道。單板世界零成本。schema 盤查＝K1 先行項（UNVERIFIED 清零）。</td></tr>
<tr><td>(e) 狀態未觀察</td><td>Unplaced 收盤，不默認 triage（「no evidence≠done」鏡面律）。</td></tr>
</table>

<h2>5｜刀群（K1→K2→K3∥K4→K5）</h2>
<table>
<tr><th>刀</th><th>範圍</th><th>風險</th></tr>
<tr><td>K1</td><td>本機 kanban 盤查＋profile＋conformance/降級/雙臂測試（註冊但 inert，零 wire）</td><td>低</td></tr>
<tr class="no"><td>K2</td><td>board wire＋<b>S1 身分餵入縫解法</b>＋openapi additive/RE-PIN＋§21 立約</td><td><b>最高</b>（觸歸因機器）</td></tr>
<tr><td>K3</td><td>Board UI 三斷點＋Task 抽屜＋e2e 視口探針</td><td>中</td></tr>
<tr><td>K4</td><td>live watermark＋refetch＋即時 e2e（零新 transport）</td><td>低-中</td></tr>
<tr><td>K5</td><td>真實 kanban 卡流水線端到端（本 session 卡＝正統語料）＋交付收口</td><td>低</td></tr>
</table>

<h2>6｜開放問題（等 owner）</h2>
<div><span class="pill">Q1</span>kanban_* 名稱歸屬：runtime 詞彙（建議）or 方法論原生詞彙？
<span class="pill">Q2</span>read-only kanban run 不給身分 — 確認？
<span class="pill">Q3</span>帶外真值 export 臂（T-b）要不要？
<span class="pill">Q4</span>P-091 grammar_scoped 分支併入本版？（kanban read-only 出欄的唯一堵點）
<span class="pill">Q5</span>#/board rail 恆可見＋空態（建議）？
<span class="pill">Q6</span>狀態詞表 6 態（ROADMAP 現文）vs 8 態（brief）— K1 盤查後定稿入 §21。</div>

<h2>7｜紅線與不做</h2>
kanban <b>寫回＝不做</b>（read-only 觀察，ADR-0002）；新 event kind＝不做；host DB 直連＝除名；完整 view_hints（P3）、grammar_scoped 接線（P-091）＝未併入則如實帳。collector/Event Protocol/storage DDL 零動；contracts additive＋RE-PIN；Roadmap §v0.0.11 三紅線全守。

<div class="foot">設計刀 2026-12-07 · docs-only · 本檔由 build_v011_plan.py 產生（重跑位元組相同）· 無代碼 tip 可釘＝如實標註 · 批准邊界：Q1–Q6 表態後 K1 開工</div>
"""

def main():
    html = ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<style>{CSS}</style></head><body>"
            f"<div class='page'>{P1}</div><div class='page'>{P2}</div>"
            "</body></html>")
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    r = subprocess.run(
        ["chromium", "--headless", "--disable-gpu", "--no-sandbox",
         "--no-pdf-header-footer", f"--print-to-pdf={OUT_PDF}", OUT_HTML],
        capture_output=True, text=True)
    if not os.path.exists(OUT_PDF):
        print("PDF FAILED:", r.stderr[-800:], file=sys.stderr)
        sys.exit(1)
    data = open(OUT_PDF, "rb").read()
    import re as _re
    n = len(_re.findall(rb"/Type\s*/Page[^s]", data))
    print(f"wrote {OUT_PDF} {len(data)} bytes, pages~{n}")
    if n != 2:
        print(f"PAGE COUNT MISMATCH: expected 2, got {n}", file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()
