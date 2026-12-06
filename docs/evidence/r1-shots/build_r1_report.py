# Argus R1 knife — combined v0.0.8 + v0.0.8.1 feature/mechanism report builder.
# Generates Traditional-Chinese HTML (EN UI screenshots + zh captions) with
# ALL 14 fresh screenshots base64-embedded (self-contained source), then
# chromium headless -> A4 PDF at docs/evidence/argus-v008-0081-combined-report.pdf.
# Byte-reproducibility rule: every dynamic value is PINNED to the base commit
# 634afe6 (branch v0.0.8.1-r1) — images come from the committed shot set, git
# numbers are computed with explicit rev refs at that base, no build-time
# timestamps.  Regenerate:  python build_r1_report.py   (must reproduce both
# HTML and PDF byte-for-byte at the same base; screenshots regenerate via
# .superpowers/r1_shots.py copied into docs/evidence/r1-shots/r1_shots.py).
# Sweep: zero simplified chars via opencc s2t round-trip equality (precedent
# = .superpowers/sdd-v008/build_pkg_v3.py).
import base64
import hashlib
import io
import subprocess
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]                        # .../wt-r1
SHOTS = WT / "docs" / "evidence" / "r1-shots"
OUT_HTML = WT / "docs" / "evidence" / "argus-v008-0081-combined-report.html"
OUT_PDF = WT / "docs" / "evidence" / "argus-v008-0081-combined-report.pdf"
BASE = "634afe6"                                  # pinned product tip (docs commit rides on top)


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True,
                          check=True, cwd=str(WT)).stdout.strip()


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fig(shot, cap, top=1150, width=None):
    """Embed a committed screenshot; optionally crop the top N px (tall
    full-page faces would otherwise tile across many PDF pages — the crop is
    stated honestly in the caption, the raw full PNG rides in the repo).
    Auto-caps rendered height at 22 cm so no face spills across a page."""
    p = SHOTS / shot
    data = p.read_bytes()
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    h = min(top or im.height, im.height)
    if h < im.height:                    # crop default keeps big faces 1-page
        buf = io.BytesIO()
        im.crop((0, 0, im.width, h)).save(buf, format="PNG")
        data = buf.getvalue()
        cap += f"（整頁截圖之頂部 {h}px；完整原檔＝docs/evidence/r1-shots/{shot}）"
    iw, ih = im.width, h
    w_cm = 17 if width is None else min(17, width)
    w_cm = min(w_cm, round(11.5 * iw / ih, 1))
    b64 = base64.b64encode(data).decode()
    return (f'<figure style="max-width:{w_cm}cm"><img '
            f'src="data:image/png;base64,{b64}"/>'
            f'<figcaption>{cap}</figcaption></figure>')


def fig_pair(shot_a, shot_b, cap, top=900, gap=12):
    """Side-by-side composite of two mobile-width full-page faces (pair()
    precedent from build_pkg_v3): top crop of both, stitched."""
    from PIL import Image
    ia = Image.open(SHOTS / shot_a).convert("RGB")
    ib = Image.open(SHOTS / shot_b).convert("RGB")
    h = min(top, ia.height, ib.height)
    canvas = Image.new("RGB", (ia.width + ib.width + gap, h), (255, 255, 255))
    canvas.paste(ia.crop((0, 0, ia.width, h)), (0, 0))
    canvas.paste(ib.crop((0, 0, ib.width, h)), (ia.width + gap, 0))
    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f'<figure style="max-width:17cm"><img '
            f'src="data:image/png;base64,{b64}"/>'
            f'<figcaption>{cap}（各取整頁頂部 {h}px；完整原檔見截圖清單）'
            f'</figcaption></figure>')


# ---------------------------------------------------------------- shots
S = {f.name: f for f in SHOTS.glob("*.png")}
assert len(S) == 14, f"expected 14 fresh shots, found {len(S)}"

FACTS = __import__("json").loads((SHOTS / "r1-facts.json").read_text())
IDENT = FACTS["identities"]
assert FACTS["red"] == [], "shot matrix carried RED legs"

SHOT_ROWS = "".join(
    f"<tr><td><code>{n}</code></td><td class='mono'>{sha256(p)[:16]}…</td>"
    f"<td class='mono'>{p.stat().st_size:,} B</td></tr>"
    for n, p in sorted(S.items()))

# live-computed identities (this tip, this corpus, through the real app)
IDENT_ROWS = "".join(
    f"<tr><td><code>{k}</code></td><td>{'✅ 實測為真' if v else '❌'}</td></tr>"
    for k, v in sorted(IDENT.items()))

# ---------------------------------------------------------------- citations
C = {
    "changelog8": "CHANGELOG.md:150-440（v0.0.8 節）",
    "changelog81": "CHANGELOG.md:7-148（v0.0.8.1 節）",
    "design8": "docs/superpowers/specs/2026-12-04-argus-v008-design.md §1–§7.5",
    "design81": "docs/superpowers/specs/2026-12-05-argus-v0081-design.md §1–§5",
    "ledger8": "docs/superpowers/plans/2026-12-04-argus-v008-ledger.md",
    "ledger81": "docs/superpowers/plans/2026-12-05-argus-v0081-ledger.md",
    "dur_law": "argus/backend/query.py:1194-1224（_duration_state 四態）",
    "dur_facet": "argus/backend/query.py:1835-1847（invalid_n⊆missing_n 註解＋facet 鍵）",
    "dur_ms": "argus/backend/query.py:362（_run_duration_ms 單一定義點）",
    "stats": "argus/backend/query.py:1367（stats_view 讀取期純衍生）",
    "usage_fact": "argus/backend/query.py:1307（_usage_fact 雙子律）",
    "events": "argus/events.py:36（KINDS 9 值詞彙表）、:77（run_status payload 鍵）",
    "mask": "argus/evidence_grammar.py:211（_mask_shell_text 語法視圖遮罩）",
    "grammar": "argus/evidence_grammar.py:144/:319/:354/:380/:460（LEDGER_LINES／SDD_SCRIPTS／WRITE_CHANNELS／APPEND_CHANNELS／CLAIMS）",
    "derive": "argus/steps.py:1296（derive_sdd_evidence，query-time 純衍生）",
    "runmodel": "web/src/runModel.ts:297（zeroSpan／invalidSpan 判別）",
    "trend": "web/src/trendModel.ts:203（bridges）＋ web/src/views/TrendChart.tsx:146（trend-bridge）",
    "pill": "web/src/views/StatsCards.tsx:169/:345/:395（invalid pill 三渲染面）",
    "rd": "web/src/views/RunDetail.tsx:844/:855/:895/:951/:959＋events-page :659（六區）",
    "rail": "web/src/views/SuperpowersWorkflow.tsx:460/:542/:615+（rail／drawer／證據段）",
    "copy_en": "docs/copy-en.md（zh→EN 對照 245 對＝231 T4＋14 T5）",
    "skill_inv": "docs/evidence/skill-step-inventory-2026-12-04.md",
    "steps52": "argus/adapters/superpowers.py:255（SKILL_STEPS，英文逐字）",
    "basis": "argus/check_grammars.py:51（NOT_OBSERVED_BASIS）／argus/backend/query.py:72（TOKEN_COST_ABSENT_REASON）",
    "pipe15": "contracts/semantic-pipeline.md:284（§15 純 append）",
    "checklist": "docker/CHECKLIST.md（v0.0.8 段 0/8；v0.0.8.1 段 0/5）",
    "roadmap": "docs/ROADMAP.md:216/:223（v0.0.8／v0.0.8.1 節，✅ 旗均未翻）",
    "vnext": "docs/ROADMAP.md:231-235（v-next 正式登記節）",
    "trio": "argus/backend/query.py:124（RELEASE_VERSION=0.0.8.1）／:81（CONTRACT_VERSION=0.0.3）／argus/backend/interpretation.py:90（PRODUCED_BY @0.0.7.1）",
}

def cite(**kw):
    return "；".join(f"{v}" for v in kw.values())

# ---------------------------------------------------------------- HTML
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

TRENDS_SVG = """
<svg viewBox="0 0 820 120" role="img" aria-label="六段管線">
 <defs><marker id="ar" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
 <path d="M0,0 L7,3.5 L0,7 z" fill="#5c5242"/></marker></defs>
 <g font-size="11" font-family="sans-serif" fill="#2d2a24">
  <rect x="4"   y="30" width="118" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="63"  y="49" text-anchor="middle">Agent 活動</text>
  <text x="63"  y="63" text-anchor="middle" font-size="9">Hermes state.db</text>
  <rect x="146" y="30" width="118" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="205" y="49" text-anchor="middle">Collector System</text>
  <text x="205" y="63" text-anchor="middle" font-size="9">Integration＋Ingestion</text>
  <rect x="288" y="30" width="118" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="347" y="49" text-anchor="middle">Normalizer</text>
  <text x="347" y="63" text-anchor="middle" font-size="9">原生→統一 9-kind</text>
  <rect x="430" y="30" width="150" height="44" rx="6" fill="#efe8d4" stroke="#8a7f66" stroke-width="2"/>
  <text x="505" y="49" text-anchor="middle">儲存三庫（分離）</text>
  <text x="505" y="63" text-anchor="middle" font-size="9">Raw 只增｜Canonical 事實｜解讀 revision</text>
  <rect x="604" y="30" width="96" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="652" y="49" text-anchor="middle">Query</text>
  <text x="652" y="63" text-anchor="middle" font-size="9">讀取期純衍生</text>
  <rect x="724" y="30" width="92" height="44" rx="6" fill="#f6f1e3" stroke="#a89e86"/>
  <text x="770" y="49" text-anchor="middle">Dashboard</text>
  <text x="770" y="63" text-anchor="middle" font-size="9">四視圖 EN</text>
  <line x1="122" y1="52" x2="146" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="264" y1="52" x2="288" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="406" y1="52" x2="430" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="580" y1="52" x2="604" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <line x1="700" y1="52" x2="724" y2="52" stroke="#5c5242" marker-end="url(#ar)"/>
  <text x="347" y="16" text-anchor="middle" font-size="10" fill="#6b5f49">Event Protocol＝唯一跨層契約（HTTP /ingest 與 CLI 匯入＝同一道門模型）</text>
  <text x="505" y="100" text-anchor="middle" font-size="9" fill="#6b5f49">ADR-0001 解釋層分離／ADR-0002 決定性辨識／ADR-0004 capabilities 協商版本</text>
 </g>
</svg>"""


def main():
    n8 = len(git("log", "--oneline", "--no-merges", "v0.0.7.1..634afe6").splitlines())
    n81 = len(git("log", "--oneline", "--no-merges", "a5998ac..634afe6").splitlines())

    html = f"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<title>Argus v0.0.8 ＋ v0.0.8.1 功能與機制完整報告</title>
<style>
@page {{ size: A4; margin: 12mm 12mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Noto Sans TC","PingFang TC","Microsoft JhengHei",
  -apple-system,sans-serif; font-size: 9.7pt; line-height: 1.42; color: #2d2a24;
  margin: 0; }}
h1 {{ font-size: 19pt; margin: 0 0 4px; color: #3c3527; }}
h2 {{ font-size: 13pt; margin: 16px 0 5px; color: #3c3527;
  border-bottom: 2px solid #b8ae97; padding-bottom: 3px; page-break-after: avoid; }}
h3 {{ color: #504630; }}
h4 {{ font-size: 9.8pt; margin: 8px 0 2px; page-break-after: avoid; }}
p, li {{ margin: 4px 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 5px 0; }}
th, td {{ border: 1px solid #b8ae97; padding: 2px 5px; vertical-align: top;
  text-align: left; }}
th {{ background: #efe8d4; }}
code, .mono {{ font-family: "SF Mono",Consolas,monospace; font-size: 8.6pt;
  background: #f3efe2; padding: 0 3px; border-radius: 3px; overflow-wrap: anywhere; }}
figure {{ margin: 6px 0; page-break-inside: avoid; }}
figure img {{ width: 100%; border: 1px solid #b8ae97; border-radius: 4px; }}
figcaption {{ font-size: 8pt; color: #5c5242; margin-top: 3px; }}
.meta {{ font-size: 9pt; color: #5c5242; }}
.legend {{ background: #efe8d4; border-left: 4px solid #8a7a2a; padding: 6px 10px;
  font-size: 9pt; margin: 8px 0; }}
.part {{ page-break-before: always; }}
.kv {{ font-size: 9pt; }}
ul {{ padding-left: 18px; }}
.ok {{ color: #4a5d23; font-weight: bold; }}
.warn {{ color: #8a3324; font-weight: bold; }}
blockquote {{ margin: 6px 0; padding: 6px 12px; border-left: 4px solid #7a6a3a;
  background: #f6f1e3; font-size: 9.6pt; }}
</style></head><body>

<h1>Argus v0.0.8 ＋ v0.0.8.1 — 功能與機制完整報告</h1>
<p class="meta">基準 commit＝<code>{BASE}</code>（分支 <code>v0.0.8.1-r1</code>，
產品碼與 v0.0.8.1 tip 位元組相同）· 產出日 2026-12-06 ·
依 owner 12/06 指令「把 0.0.8 和 0.0.8.1 版的功能和機制都完整寫入報告裡，要帶有截圖」。
本版<u>皆待 Roy 批准</u>：無 tag、ROADMAP ✅ 旗未翻（git tag 現盤最新＝v0.0.7.1）。
全部 {n8} 個非 merge commits（v0.0.7.1..{BASE}），其中 v0.0.8.1 鏈 {n81} 個。
本檔 HTML 源＝可重現產生（見末節「重建規則」）。</p>

<div class="legend">閱讀指引：第一部＝產品全景（六段管線＋三庫分離）；第二部＝v0.0.8
Advanced Observability 功能清單＋機制法則；第三部＝v0.0.8.1 證據落地；第四部＝極端與
誠實面實測；第五部＝未結與指針；末頁＝追溯自查表。UI 截圖為英文（全站英文化裁決
2A/3A），圖說為繁中；每個宣稱附 <code>file:line</code>、截圖號或測試名。</div>

<h2>第一部 · 產品全景</h2>
<p>Argus 是本地端、read-only 的 agent 會話重播與方法論觀察平台：永不寫 agent 來源
（<code>state.db</code> 僅以 sqlite <code>mode=ro</code> URI 開啟），全部觀察走
「接收→正規化→三庫→讀取期衍生→面板」的單向管線。六段管線職責分工已定案
（<code>docs/ROADMAP.md:250</code>、<code>docs/architecture.md</code> §0–§2）：</p>
{TRENDS_SVG}

<h3>Raw／Canonical／解讀 三分離（本報告兩版共同的架構底盤）</h3>
<ul>
<li><b>Raw＝只增原始留檔</b>；<b>Canonical＝純事實事件流</b>（9 kind 詞彙表永不動，
{C['events']}）；<b>解讀（Interpretation）＝可 revision、不覆寫</b>（ADR-0001）。
一句話原則：「Activity＝發生了什麼；Workflow＝活動如何組成流程；Methodology＝該流程
符合哪種開發方法論。證據不足不得過度推論。」（docs/architecture.md §2）</li>
<li><b>R-B 鐵律</b>：兩版所有新統計與新證據衍生一律＝<u>讀取期純衍生</u>——不入
storage、不入 revision 比較元組（{C['stats']}；{C['derive']}）。教訓來源＝v0.0.6
「讀 record 必失真」。</li>
<li><b>誠實律</b>：只陳述觀察，缺失不虛構——缺≠0（absent≠not-asserted）、永不歸因
（4A）、宣稱不等於證據（ADR-0002）。這條律在 v0.0.8 長成 stats 的
n/missing_n/invalid_n 三帳，在 v0.0.8.1 長成三級證據法。</li>
</ul>

<h2>第二部 · v0.0.8 — Advanced Observability ＋ 全站英文化</h2>
<p class="meta">範圍裁決＝design §4（Roy 12/04：<b>1B 2A 3A 4A</b>）；刀路＝T1–T6＋
重設計 R1–R5＋批准後精修 V1–V5（{C['changelog8']}；{C['design8']}）。
統計＝<code>GET /api/v1/stats</code> 讀取期六面深化（{C['stats']}）。</p>

<h3>2.1 功能清單（逐項：做什麼 → 截圖 → 數據出處可展開性）</h3>

<h4>① Run duration（每 run 與聚合）</h4>
<p>做什麼：run-list 的 Duration 欄、RunDetail zone-1、stats avg/p50 全部出自<u>單一
定義點</u> <code>_run_duration_ms</code>（decoy 釘證明各面同移，{C['dur_ms']}；
R3b owner 裁決 B）。截圖：<b>S03</b>（KPI「17 runs counted · invalid 1」）、
<b>S04/S05</b>（表格欄）、<b>S06</b>（zone-1）。出處可展開：每 run 的起訖＝canonical
<code>run_started</code>／<code>run_status</code> 事件對帳——面板數字可經 RunDetail
zone-6 展開到承載事件的 <code>event_id</code> 與 <code>raw_ref</code>。</p>

<h4>② Token usage（來源有提供時；owner-1B 加寬契約）</h4>
<p>做什麼：<code>run_status</code> 終態 payload 可選 <code>usage</code> 八子欄
（{C['events']}）；無資料＝鍵<u>整體缺席</u>，不發空物件。StatsCards 第七卡
「Token &amp; Cost」大數＝<u>伺服器正典總和</u>（可＞四欄之和——cache_write 亦計入，
禁止前端自行加總——F-T5-R1 判別釘）；全缺席＝單行 "Source provided no token or cost
data."（{C['basis']}，只在 n_runs_with_usage==0 腿渲染＝雙腿釘）。截圖：<b>S01</b>
TOKENS 320・「2 runs with usage · missing 18」、<b>S03</b>。出處：usage 隨終態事件入
canonical，展開路徑同 ①。三條使用語義宣告（首到事實＝重匯是衝突不是回填；雙子事實＝
讀<u>最後一條帶非空 usage</u> 的 run_status（{C['usage_fact']}）；live-first 臂＝
push 端永不帶 usage，誠實計 missing_n）——{C['changelog8']} 「usage 使用語義」節。</p>

<h4>③ Tool usage 統計（by_tool）</h4>
<p>做什麼：跨 run 依工具名聚合：calls/ok/failed/<b>unanswered 誠實第三欄</b>＋p50；
呼叫-結果以 name-FIFO 配對（反時間猜測律），pending 第三態。截圖：<b>S01</b>
「TOOL PERFORMANCE — 11 TOOLS」表（含「pairing keys on tool name, FIFO — never
sequence adjacency」註）。出處：每列由 canonical tool_call/tool_result 配對衍生，
pending＝有呼叫無結果＝照實第三欄而非 0。</p>

<h4>④ Worker performance（僅委派流）</h4>
<p>做什麼：worker fold 卡（completed/failed/…）＋p50/avg；狀態 fold 走既有
<code>_project_status</code>——<b>interrupted 永不折入 done</b>。截圖：<b>S01</b>
「WORKER PERFORMANCE — 11 STREAMS」。出處：worker 事件流（spawned/status），計數只
認狀態事件。</p>

<h4>⑤ Failure analysis（計數分佈，零原因詞彙＝裁決 4A）</h4>
<p>做什麼：failure_facets＝exit_code 直方圖（按結果事件去重）＋by_stage_kind＋
verification 五態計數——<u>刻意不做原因歸屬</u>（措辭鐵律 semantic-pipeline）。
截圖：<b>S01</b>「FAILURE ANALYSIS — COUNTS ONLY, NO CAUSE CLAIMS」。</p>

<h4>⑥ Bottleneck 辨識</h4>
<p>做什麼：同族群 nearest-rank p50 最慢 step／tool＋rework hotspots（<b>計數不
歸因</b>）。截圖：<b>S01</b>「BOTTLENECKS — SLOWEST BY P50」＋「REWORK HOTSPOTS」。</p>

<h4>⑦ Trends（歷史趨勢）＋ Stats 面</h4>
<p>做什麼：read-time 分桶（≤7 天=hour、＞7 天=day，兩端閉區間釘），區間內每桶必出；
count 系無事件桶＝<b>真 0</b>，token 系未觀察＝null 以<b>虛線 bridge</b> 連接
（§7.5a owner 裁決，見 2.2）。截圖：<b>S02</b>（bridge＋圖例「Dashed bridge — nothing
observed in between, visual continuity only」）、<b>S01</b>（35 DAYS 全圖）。出處：
每桶由解析後事件時鐘計數；缺席載體的面以 <code>missing</code> 帳（{C['changelog8']}
T2 節）＋unbucketed ledger 條（S02 下緣「N of M runs … outside dated buckets」）如實
標記。</p>
{fig("r1-01-dashboard-1440.png", "<b>S01 Dashboard @1440</b>——四區重設計（design §6）＋V 週期面孔：KPI 帶（含 invalid pill、Tokens 誠實態）、Trends＋Methodology 分佈、Tool/Worker performance、Failure/Bottlenecks/Rework。語料＝demo:42 種子＋sdd_home 五 run＋3 條即時注入（本 tip 實跑）。", top=1420)}
{fig("r1-04-runs-1440.png", "<b>S04 Runs Explorer @1440</b>——表格主視圖＋master-detail（≥1280）；六欄含 R3b Duration 欄（absent＝鍵不出現＝誠實）。")}

{fig_pair("r1-05-runs-390.png", "r1-14-rundetail-390-full.png", "<b>S05＋S14 @390 並列</b>——Runs Explorer 窄屏分頁式＋RunDetail @390 全欄可達，零水平溢出（V3 觸控法則＋結算刀 N-3 腿）。")}

<h3>2.2 機制（v0.0.8 的六條法則，逐條：法則 → 載體 → 證據）</h3>

<h4>M1 Duration validity law（四態單法則）</h4>
<p>雙端點可解析且 delta≥0 ⇒ <b>VALID</b>；delta&lt;0 ⇒ <b>INVALID</b>（clock skew，
永不進聚合）；端點缺失 ⇒ <b>UNMEASURED</b>（鍵缺席絕不填 0）；戳在但不可解析
⇒ <b>INVALID</b>（controller 12/05 裁定與「未完成」分流計數）；<b>zero ⇒ 有效實測</b>。
naive ISO 戳讀取期視同 UTC＝F-T2-R12 正式收編（A/B 500→200 實證）。契約觸點＝facet
additive optional <code>invalid_n</code>（&gt;0 才發；<b>invalid ⊆ missing</b>：
missing_n 仍＝runs−count 語義不動，{C['dur_facet']}；渲染三面 {C['pill']}）。
<b>原始事件零覆寫</b>＝stats 呼叫前後 canonical 列 sha256 逐位元組等值釘。
載體：{C['dur_law']}、前端 {C['runmodel']}。證據：
<code>tests/test_v008_v1_duration.py</code>（突變 a–f 全殲：191/203/219/240/342/358
各腿）、<code>tests/test_v008_v1_naive_utc.py</code>、截圖 <b>S03</b>（invalid pill
「17 runs counted · invalid 1」live 實拍）、<b>S07</b>（零跨度真位置 micro-tick）。</p>
{fig("r1-03-stats-invalid-pill-1440.png", "<b>S03 KPI 帶 @1440</b>——缺席面孔＋invalid pill：P50 duration 註記「avg 29min · 17 runs counted · invalid 1」；Tokens 卡「2 runs with usage · missing 18」（missing≠0 教義上屏）。")}
{fig("r1-07-timeline-zero-tick-1440.png", "<b>S07 雙軌時間軸＋零跨度 micro-tick @1440</b>——語料注入 <code>r1-zero</code>：worker 段 started==ended（秒級時鐘常態）畫成<b>真位置 tick</b>而非拉長到窗尾（F-R4-R1 修正律；running-to-end 臉僅屬 ended 缺席）。")}

<h4>M2 Trend-connect 裁決（§7.5a owner steer）</h4>
<blockquote>「不連起來怎麼叫 Trend」——Roy 12/05。</blockquote>
<p>裁決：count 系（runs_n/failed_n/tool_calls）窗內無事件桶改<u>真 0</u>（窗＝全語料
cohort，恆等式既成——0＝此庫此窗確實無啟動，非虛構）；usage/token 系真未觀察維持
null，斷口以<u>虛線 bridge</u> 連接相鄰實點（edge gap 不跨接＝不畫未見之宣稱；hover
標注 interpolated range）。此為 <b>metrics definition change＝owner 明文授權</b>，非
實作走樣；原 gap-ring 載體退場並逐條記理由（<code>trendModel.test.ts</code> 翻新增
解）。載體：{C['trend']}。證據：截圖 <b>S02</b>（bridge≥1 DOM 斷言＋真 0 於桶值）、
e2e_v5 leg A（live）。</p>
{fig("r1-02-trends-bridge-1440.png", "<b>S02 Trends 特寫 @1440</b>——35 天 day 桶：count 系真 0 貼基線（實心點）；Tokens out 系兩實點（12-03／12-05 即時注入）間以虛線 bridge 跨越 null 斷口；下緣 unbucketed ledger 條。")}

<h4>M3 三語料通道英文化（全站 EN 的通道劃分）</h4>
<p>三條通道、三種法：<b>(1) 前端文案</b>——26 檔 3,523 CJK 字元→0，語言律釘
<code>copy.test.ts</code>（零 CJK、零全形、零 " (...)" 解釋尾語；括號掃描走 RAW 段集
＋逐命中內容抑制 F-T4-R7）；語意改由徽章形狀／面板位置／分層 chips／title＋
truncate 承載。<b>(2) 後端經 API 上屏字串</b>——常數單點（{C['basis']}）＋relations
basis 片段＋52 條 SKILL_STEPS 改 SKILL.md <u>英文逐字</u>（{C['steps52']}；證據錨點
{C['skill_inv']}——順帶修復契約自稱 verbatim 而內容為中文轉述的既有矛盾）＋openapi
zh description 語種行（零 shape 行）。雙掃防復發＝源碼 AST 零 Han 掃＋五條 wire 渲染
腿真值探針（<code>tests/test_v008_wire_language.py</code>，F-T3-R2 突變雙殺）。
<b>(3) demo／合成語料</b>＝資料內容不是介面文案（裁決 3A，維持原樣）——S01 頂部
「Demo data — synthetic」旗正是這一條的屏上面孔。zh→EN 對照全表＝{C['copy_en']}，
兩側不得意譯。</p>

<h4>M4 RunDetail 六區資訊架構（§7.2 閱讀序）</h4>
<p>Run Overview → Execution Timeline → Methodology（cockpit rail 轉本區載體）→
Artifacts → Verification → <b>Raw Events 末位</b>（搜尋＋kind/worker 篩選＋行內
inspector 降二級）。首屏密度預算＝只展開區 1–2；觀測性零損失（四徽章/五態/缺≠0/
evidence drill 全保留）。載體：{C['rd']}（六區 testid 錨：run-overview :844／
execution-timeline :855／methodology-zone :895／artifacts-zone :951／
verification-zone :959／events-page :659）。證據：S06＋vitest 六區全序釘
（f041bcc）＋e2e_v5 leg D DOM 序。<b>purge 教訓（同刀自現修復）</b>：R4 起
<code>wt-tone-${{status}}</code> 模板字串被 Tailwind purge 殺光全部 tone 規則＝線上
時間軌一直畫空奶油色——靜態 tone 表＋<u>雙向 purge 釘</u>修復（V2 fix <code>f041bcc</code>）。
教訓：動態拼出的 class 必須有字面量錨，且閘要釘「注入→被殺」兩個方向。</p>
{fig("r1-06-rundetail-sixzones-1440.png", "<b>S06 RunDetail 六區頂部 @1440</b>（demo-42-r01：superpowers 認可 run，6 stages）——區 1 摘要＋四徽章、區 2 雙軌時間軸先入首屏；區 3–6 依閱讀序往下。")}

<h4>M5 觸控／鍵盤法則（§7.3）</h4>
<p>主要互動控制項 ≥40px 觸控高度（M-B3 舊帳兩案結清）；<code>.wt-seg</code> 繪製
22px＋透明命中柱 40px；鍵盤 57 stops 零無環、51 disclosures 全可翻；矩陣 20/20 格
零溢出零碰撞。<u>登記例外（非靜默）</u>：≤390px wt-seg slivers raw tab_tiny 4 枚＝
唯一具名登記面（結算刀補 RunDetail@390 腿如實報數）。證據：<code>e2e_v5.py</code>
觸控腿（23 證據行 ×2）＋S05/S14。</p>

<h4>M6 漸進揭露指令落地（Roy 12/04 §5 steer）</h4>
<p>「任何畫面不得一開始就呈現大量資訊」→ InterpretationPanel 證據清單收進預設收合
disclosure（量測 236px→1142px，+906px 次要細節退後一擊）；展開誠實＝六新面零
event_id/raw_ref 載體→<u>不提供點開展開</u>（誠實缺席），既有載體路徑（interpretation
證據列、verification/artifact raw hop）展開照舊。證據：S11/S12（hop 展開面）＋
<code>InterpretationPanel.test.ts</code>。</p>
{fig("r1-11-artifacts-lane-1440.png", "<b>S11 Artifacts 三態軌 @1440</b>（demo-42-r10）——每點＝一個 artifact 事件、x 軸＝發生時刻；圖例三態＝Success 實心✓／Failed ✕／Not observed 虛線環（呼叫寫入工具≠檔案建立成功）。")}
{fig("r1-12-verification-zone-1440.png", "<b>S12 Verification 區 @1440</b>——五態（passed/failed/partial/not_observed/n-a）＋「running a test command does not mean the tests passed」措辭律＋raw hop 展開載體。")}
{fig("r1-13-raw-events-search-inspector-1440.png", "<b>S13 Raw Events 搜尋＋行內 inspector @1440</b>——zone 6：搜尋「tool」收窄＋列展開行內 inspector（零 modal）＋evidence 錨（canonical #seq · event_id · raw_ref）。時鐘形查詢詞走誠實零命中文案（F-R4-R2：clock 不在可搜尋欄位）。")}

<div class="part"></div>
<h2>第三部 · v0.0.8.1 — Superpowers 證據落地（純 READ 面）</h2>
<blockquote>核心法則（owner 12/05 裁決＝canonical）：<b>「agent 自己講的不算證據——
superpowers skill 落地在 contract 檔案裡的才算。」</b>（{C['changelog81']}:9；
design §1 措辭：「agent 自己講的不算；按 superpowers skill 落地到檔案的才算證據」）
</blockquote>
<p class="meta">範圍裁決＝design §4 全 A（1A script+綠配對、2A per-run 歸屬、3A rail
chip＋drawer、4A 衝突雙列）；刀路＝T1–T3＋微刀 T2f/T2g＋收尾刀 T4＋變裝收尾刀
T5/T5b（{C['ledger81']}）。紅線自證：events／collector／storage／interpretation／
ingest／sse／normalizers 對 lineage base <code>ea8ec66</code> <b>位元組零動</b>
（<code>test_redline_files_zero_diff_vs_base</code>）；openapi 純 additive RE-PIN
<code>041871c0…</code>；§15 純 append（{C['pipe15']}）。</p>

<h3>3.1 三級證據法（＋衝突＋去重）</h3>
<table>
<tr><th>級</th><th>判準（全部出自事實流可查事件）</th><th>語義／紅線</th></tr>
<tr><td><b>mechanical</b></td><td>命令面 tool_call 以<b>調用位置</b>調用註冊 script
（SDD_SCRIPTS 五名：task-done／task-brief／task-start／review-package／sdd-workspace）
且配對 tool_result 為綠（結構 <code>exit_code==0</code>，否則 live-arm status）</td>
<td>task-done 只在測試全綠才寫完成行＝最強訊號；<b>紅／未答（green=false／null）
永不升格——缺資料 != 通過</b></td></tr>
<tr><td><b>file-landed</b></td><td>雙通道（controller 裁決）：(1) 寫語意工具
WRITE_CHANNELS——路徑命中 contract grammar 且<u>內容</u>帶 ledger 行；(2) append
命令（cat/tee/printf/echo <code>&gt;&gt;</code> 或 <code>tee -a</code> contract 路徑）
的<u>逐字節</u>帶 ledger 行</td><td>落地可稽核；非 contract 路徑重導向＝零宣告</td></tr>
<tr><td><b>claim-only</b></td><td>同一行型只出現在 assistant 散文（message 事件）</td>
<td>status 恆 <code>not_observed</code>，<b>永不升格</b>（ADR-0002）</td></tr>
</table>
<p><b>衝突法（4A）</b>：宣稱與 ledger 分歧→雙列並陳＋分級、不做原因歸屬。<b>最強
去重</b>：同行多通道取最強、平手取最早 seq。<b>歸屬法（2A）</b>：證據行計在實際寫入
它的 run（跨 run 指針不雙計）。語法表單源＝{C['grammar']}（stdlib＋hashlib、零 I/O；
衍生碼零方法論詞彙——源碼掃描釘）。承載與渲染：{C['derive']}、{C['rail']}。</p>

<h3>3.2 變裝法則（costume law）——本版最硬的攻防面</h3>
<p>「名字／符號<u>穿命令外衣</u>」不算宣告。三個通道逐層封死（owner 12/06 三裁決
T5＋addendum T5b）：</p>
<ul>
<li><b>F-T1-R1 調用位置法</b>：script 名只有站在<b>段首</b>才是調用；
<code>git commit -m '...task-done...'</code>、<code>grep -rn task-done</code>、
<code>cat scripts/task-done.sh</code>＝<u>零宣告</u>；<code>make task-done</code>＝
可接受的低宣告；trailing-<code>\\b</code> 釘防 <code>task-doneX</code> 誤配。</li>
<li><b>F-A1＋F-A2 語法視圖遮罩</b>（T5）：命令先過 <code>_mask_shell_text</code>
同長度遮罩（深度 0 引號區與 heredoc 本檔空白化，引號字元與行結構保留）——引號／
heredoc 內的 <code>;</code>、<code>&amp;&amp;</code>、<code>&gt;&gt;</code> 不再是段首
或重導向：真語法逐字照舊、變裝全數零宣告（引用路徑 <code>&gt;&gt; "$F"</code> 連帶
降為低宣告＝安全方向，已註明）。</li>
<li><b>F-B5 註解通道</b>（T5b）：深度 0、詞首 <code>#</code> 起空白化至行末（bash
於詞首 # 後不執行任何事）——<code>echo done # x; task-done 5</code> 整行零宣告；
詞中 <code>a#b</code> 照舊是語法、引號內 <code>#</code> 不開註解、真語法在 # 前／
下一行照舊宣告（雙向 control 釘）。載體：{C['mask']}。</li>
<li><b>F-A3＝裁決 A（owner 12/06）：落地確認面</b>——寫入／append 之<u>配對結果
結構性紅</u>（exit_code≠0 或 live-arm status 裁決字彙）→<b>零宣告</b>（行直接丟棄，
不降格 claim-only，與 1A 對稱）；綠或未答→file-landed 照舊。<code>_pair_stream</code>
是唯一配對載體（複用不另起律）；wire 形狀零變動（openapi 未動、無 RE-PIN）。
<b>F-A4 不變</b>：file-landed 證明可稽核的<u>落地</u>，不證明內容為真。</li>
</ul>
<p>攻防結算（{C['ledger81']}:16-22）：雙席終審——Seat A 攻擊矩陣 18 條 probe（7 BREACHED
→T5 全翻零宣告／11 controls 逐條如昔）→ 整批永久釘進
<code>tests/test_v0081_attacks.py</code>（25＋6＝<b>31 釘</b>，本盤實跑 31 passed）；
Seat B addendum 復驗先 REOPEN（F-B5 註解通道）→ T5b 落地即 CLOSED＝雙席互證閉合。
代表性釘名：<code>test_d1_commit_msg_costume_never_mechanical</code>、
<code>test_heredoc_narration_body_costume</code>、<code>test_b5_comment_lead_declares_nothing</code>、
<code>test_fa3_red_append_corpus_zero_evidence_lines</code>、<code>test_d7_prose_claim_never_promotes</code>。</p>

<h3>3.3 UI 承載：rail chips 語義＋drawer 三級＋誠實空態</h3>
<p>三級各一形態、shape+word <u>雙編碼</u>（色覺不受信）：機械＝實心錨、落地＝空心
錨、宣稱＝警示描邊（design §2.4）。drawer 證據清單 per-task（行本體＋跳 Raw Events
錨點）；非綠永不 chip（紅/未答 script run＝結果詞非階級章，1A 正確解讀）。<b>誠實
空態兩面</b>：非 superpowers run（famD）＝<code>sdd_evidence</code> 鍵<u>缺席</u>
（absent≠空陣＝未觀察到方法論承載，閘在 EVIDENCE_METHODOLOGIES 住 wire 層）＋無 rail
無 chips；認可但零證據（famE）＝quiet line "No SDD evidence recorded for this run"，
非錯誤非猜測。meta-window 歸屬收斂（F4→T2f/T2g）：證據道與 hints 道共用<u>同一
rows 源</u>——教訓登記：「指控宣稱造假前先證偽探針本身」（T2g 翻案，
{C['changelog81']}:76-80）。</p>
{fig("r1-08-methodology-rail-chips-1440.png", "<b>S08 Methodology rail＋證據 chips @1440</b>（famA 全機械語料）——phase 節點下掛 tier chip 簇（實心錨＝mechanical；本 run 五個註冊 script 全綠配對）。")}
{fig("r1-09-evidence-drawer-tiers-1440.png", "<b>S09 證據 drawer 三級＋claim-only 陷阱 @1440</b>（famC）——Task 3「prose 說 done、ledger 無承載」＝status <b>Not observed</b>、宣稱行照騎 claim-only 分級可見（≥3 行 DOM 斷言）；Task 2 衝突對＝claim-only＋file-landed <b>雙列並陳</b>（4A），檔案級持有 status。", top=1450)}

{fig("r1-10-evidence-empty-famE-1440.png", "<b>S10 誠實空態 @1440</b>（famE 認可但零證據）——drawer 只出 quiet line，不虛構、不報錯。")}

<div class="part"></div>
<h2>第四部 · 極端與誠實面（兩版共用的證據盤）</h2>

<h3>4.1 邊界語料 a–h（V4a 設計 §7.4→測試面）</h3>
<p>全部釘在 <code>tests/test_v008_v4a_edge_corpus.py</code>，本報告另以<u>即時注入
真 app</u> 複驗關鍵面孔（S03/S07＋下表 live 欄）。總則＝缺失不得產生誤導分析：
分母＋n/missing_n/invalid_n 逐面誠實，「no crash」不算過。</p>
<table>
<tr><th>面孔</th><th>測試腿（file:測試名節選）</th><th>實測語義</th></tr>
<tr><td>bulk ≥10k events</td><td>test_bulk_10k_events_all_faces_exact_under_ceiling:269</td>
<td>手算點值全對（p50/avg/cohort==total 5400）；實測 stats <b>330ms</b>／list
<b>83ms</b>／detail <b>373ms</b>（覆測 376/97/421ms 同量級）——<b>NOT an SLO</b>，
30s＝防 O(n²) 復歸的誠實上限守門</td></tr>
<tr><td>長時間 run</td><td>test_long_running_multiday…:381</td><td>run 只進 <b>START-day</b> cohort；p50 nearest-rank 精確</td></tr>
<tr><td>多 worker 並行</td><td>test_multi_worker_interleaved…:423</td><td>name-FIFO 配對<u>不跨流</u>（K4 突變釘）</td></tr>
<tr><td>tool failure/retry/rework</td><td>test_tool_failure_retry_rework…:480</td><td>紅綠不全的驗證面讀 <b>PARTIAL</b>，不靜默 pass</td></tr>
<tr><td>缺失組合</td><td>test_missing_combo_faces…:575</td><td>usage/duration/verification 缺組合一律 n/missing_n 如實（absent≠0）</td></tr>
<tr><td>zero-duration</td><td>test_zero_duration_run…:643</td><td>0＝有效實測：duration_ms:0 <b>在場</b>、計入 count、無 ledger（K6 突變釘）；時間軸真位置 tick（S07）</td></tr>
<tr><td>clock skew</td><td>test_clock_skew_single_corpus_sweeps_every_face:669</td><td>一語料同掃 worker/tool/trends/bottleneck/list 各面＝預期字面值；負數在 stats JSON <b>零容許</b>（test_no_negative_number_anywhere:219）；原始事件零覆寫（:342）</td></tr>
<tr><td>malformed</td><td>test_malformed_requests_answer_honest_4xx_never_500:770＋run_detail 端點腿:358</td><td>戳在但不可解析＝INVALID 分流（controller 裁定）；detail 誠實 4xx、不得 500</td></tr>
<tr><td>空庫</td><td>test_empty_store_true_zeros…:738＋test_empty_corpus_stats_shape(v1):321</td><td>真 0 有依據措辭、無 ledger 條；抓取態＝Loading＋Retry／zone-6 ErrorPanel＋Retry（V4b：stats-loading/stats-retry、no-datasource 不誤宣「no runs」）</td></tr>
</table>

<h3>4.2 恆等式清單（本 tip、本語料 <u>live 實算為真</u>）</h3>
<table><tr><th>恆等式／斷言</th><th>R1 即時盤（demo:42＋sdd_home 83 事件＋3 注入 run＝20 runs）</th></tr>
{IDENT_ROWS}</table>
<p class="meta">來源＝<code>docs/evidence/r1-shots/r1-facts.json</code>（本報告截圖
同輪產物）；測試面出處＝<code>test_vtn2_failed_cohort_identity…:152/:202/:243</code>
（store 門＋/ingest 門雙語料）＋<code>test_v008_stats.py</code>（sum(runs_n)／
sum(failed_n) 基形）。invalid⊆missing 的帳面關係：<b>missing_n ≡ runs − count，
語義未動</b>（{C['dur_facet']}）。</p>

<h3>4.3 replay 冪等＋no-poison（誠實的底盤證據）</h3>
<ul>
<li><b>正門律</b>：全部語料只經 <code>POST /ingest</code>（origin=live，每事件有自己
的 raw twin）——無密鑰捷徑（T3 design；fam 五流 83 事件）。</li>
<li><b>重放</b>：同批事件重送→全 duplicate；evidence face <u>位元組等值</u>；canonical
rows digest 穩定（e2e_v0081 leg E：28 duplicate／83 rows）。本盤即時複驗＝上表
replay 三列（252 rows 全庫位元組穩定）。<b>首到事實</b>例外如實宣告：usage 列後長出
的庫，重匯以 id-conflict 永拒＝是衝突不是回填（R1 正門律，CHANGELOG v0.0.8）。</li>
<li><b>讀面 no-poison</b>：全部 stats/evidence 修復住讀取衍生路徑——canonical 列
sha256 前後等值釘 ×兩版（v0.0.8 V1、v0.0.8.1 leg E）。</li>
</ul>
<div class="part"></div>
<h2>第五部 · 未結與指針（如實列，無隱藏）</h2>

<h3>5.1 Docker／GX10 NOT RUN 全名冊（沙箱無 daemon／無 GX10——非本週期新增缺口）</h3>
<table>
<tr><th>版本段</th><th>狀態</th><th>項名（逐條）</th></tr>
<tr><td><b>v0.0.8</b>（{C['checklist']}）</td><td class="warn">NOT RUN 0/8</td>
<td>1 usage-bearing 重放（同 dataset-id rejected=0）｜2 mixed-offset cohort 經 UI｜
3 stats 面展開誠實缺席｜4 Token &amp; Cost 卡真數據｜5 版號＋EN 文案抽審｜
6 路由走查（stage 過濾只經 worker 承載）｜7 響應式矩陣真機 15 格｜8 timeline 碰撞
復測＋零跨面孔</td></tr>
<tr><td><b>v0.0.8.1</b></td><td class="warn">NOT RUN 0/5</td>
<td>1 版號抽審（0.0.8.1／contract 0.0.3／produced_by @0.0.7.1）｜2 真 home 證據面
（本倉自己的 v0.0.8.1 ledger 就是現成語料）｜3 變裝命令真語料回歸｜4 重放冪等真機面｜
5 UI 真渲染面（drawer-open 五視窗＋三級 chip 肉眼覆核＋空態各一屏）</td></tr>
<tr><td><b>v0.0.3.2／0.0.4／0.0.5／0.0.6／0.0.7／0.0.7.1</b></td><td class="warn">NOT RUN 各段照實掛賬</td><td>先前各版未閉項（docs/ROADMAP.md:38）——兩版均未宣稱解掉</td></tr>
</table>

<h3>5.2 v-next 正式登記（{C['vnext']}，唯一登記處）</h3>
<ul>
<li><b>M-B4</b>：JSX 折行使冒號與值無縫相貼（"Non-workflow skills:Not observed"）＝
<code>web/src/views/SuperpowersWorkflow.tsx:436</code></li>
<li><b>F-FIN-B1</b>：<code>ds-chip-label</code> 幽靈類（JSX 渲染、CSS 零宣告）＝
<code>web/src/components/StatusChip.tsx:54</code></li>
<li><b>F-FIN-B2</b>：stale describe（five columns→六欄）＝
<code>web/src/views/RunsList.test.ts:90</code></li>
</ul>
<p class="meta">另：≤390px wt-seg slivers＝<u>觸控法則具名註冊例外</u>（非 v-next，
見 M5）；zone-6 行高 +10px 取捨＝V3 記錄。兩版 v-next 面刀開工前必查該節。</p>

<h3>5.3 批准狀態與指針</h3>
<ul>
<li><b>兩版皆待 Roy 批准</b>：ROADMAP v0.0.8 ✅ 旗與 v0.0.8.1 ✅ 旗<u>均未翻</u>；
<u>無 tag</u>（本地 tag 最新＝v0.0.7.1，<code>git tag -l</code> 復核）；本報告刀亦
不代翻、不 tag、不 merge（批准門慣例）。</li>
<li>批准包指針：<code>docs/evidence/argus-v008-approval-package-v3.pdf</code>（v0.0.8
含 R+V 週期，v2 未批准之回應）；<code>docs/evidence/argus-v0081-approval-package.pdf</code>
／<code>.html</code>（雙席 CLOSED 後重釘）。</li>
<li>版本字串盤面（trio 例外協定）：{C['trio']}——PRODUCED_BY 刻意留 @0.0.7.1＝
「stamp 跟 scan 邏輯走」先例（本版 scan 零變動），非漂移。</li>
<li>openapi 內兩處 owner 逐字 CJK 引文＝契約正典引用（<b>KEEP＋DECLARE</b>：未來
zh→EN 清掃刀禁止轉換）。</li>
<li>sentinel／復釘現盤：v0.0.8 鏈終值 <code>1a370048…</code>；v0.0.8.1
<code>041871c0…</code>（純 additive RE-PIN）；APP_BASE <code>1c6d4c99…</code>。</li>
<li>本盤閘（docs-only 復跑，tip {BASE}）：pytest <b>963 passed＋4 skipped</b>（主樹
盤面等值 966＋1＝TMPDIR-conditional 對帳慣例，CHANGELOG v0.0.8.1 盤上節；零流失）／
vitest <b>812 passed</b>／tsc＋vite build 綠。</li>
<li>基線曲線（只增不減）：pytest 734+1（v0.0.7.1 交付）→ 810+1（T6）→ 855（V 結算）→
935+1（v0.0.8.1 T4）→ <b>966+1</b>（T5b＝現 tip）；vitest 495 → 544 → 763 →
<b>812</b>。</li>
</ul>

<div class="part"></div>
<h2>自查 · 追溯表（Roy 指令 → 本報告章節 → 證據）</h2>
<table>
<tr><th>#</th><th>Owner 指令（日期・語境）</th><th>本報告落點</th><th>證據（截圖／測試／檔案）</th></tr>
<tr><td>1</td><td>12/04「v0.0.8 開工＋進行畫面文字改造：全英文、不得有過度括號解釋與小型解釋文字」</td><td>2.2-M3、2.1 全部</td><td>{C['changelog8']} T3/T4；copy.test.ts；test_v008_wire_language.py；{C['copy_en']}</td></tr>
<tr><td>2</td><td>12/04 範圍裁決「1B 2A 3A 4A」</td><td>2.1-②⑤、2.2-M3(3)</td><td>design §4；events.py:77 usage；CHANGELOG T1 節；test_v008_usage.py</td></tr>
<tr><td>3</td><td>12/04 漸進揭露 steer</td><td>2.2-M6</td><td>design §5；236px→1142px 量測（CHANGELOG T5）</td></tr>
<tr><td>4</td><td>12/04 UI/UX 重設計指令書（canonical）</td><td>2.1-⑦、2.2-M4、S01/S04/S06</td><td>design §6；R1–R5 刀群（CHANGELOG 增補節）；r5 矩陣 15 格＋碰撞 0/0/0</td></tr>
<tr><td>5</td><td>12/05 批准包 v2 審查意見六類（§1–§6）</td><td>2.2-M1/M4/M5、第四部全部</td><td>design §7；V1–V5 刀（CHANGELOG V 節）；test_v008_v1_*/v4a/v4b</td></tr>
<tr><td>6</td><td>12/05「不連起來怎麼叫 Trend」</td><td>2.2-M2、S02</td><td>design §7.5a；trendModel.ts:203；e2e_v5 leg A；V-T 刀 631e0fa</td></tr>
<tr><td>7</td><td>12/05 證據法則「agent 自己講的不算…」＋「列到 v0.0.8.1」</td><td>第三部全部、S08/S09/S10</td><td>design v0081 §1–§2；§15 append；derive_sdd_evidence；e2e_v0081 A–G 腿 30 行 ×2</td></tr>
<tr><td>8</td><td>12/05 範圍裁決「1A 2A 3A 4A」（v0.0.8.1）</td><td>3.1 表＋衝突/去重/歸屬段</td><td>design v0081 §4；test_v0081_evidence.py；CHANGELOG :33-37</td></tr>
<tr><td>9</td><td>12/06 三裁決同刀（F-A1＋F-A2 遮罩／F-A3＝A／F-A4 不變）</td><td>3.2 變裝法則</td><td>evidence_grammar.py:211；test_v0081_attacks.py 31 釘（本盤實跑 31 passed）；ledger :16-17</td></tr>
<tr><td>10</td><td>12/06 T5b 收尾（F-B5 註解通道）</td><td>3.2 第三條</td><td>b5_* 6 釘；gate 963＋4（本盤）；ledger :18＝雙席 CLOSED</td></tr>
<tr><td>11</td><td>12/06 R1 指令「把 0.0.8 和 0.0.8.1 版的功能和機制都完整寫入報告裡，要帶有截圖」</td><td>本文件全部</td><td>14 張本 tip 全新截圖（清單＋sha 見下）；r1_shots.py 重建腳本人庫</td></tr>
</table>

<h4>截圖清單（本 tip 全新拍攝，全部經真實 app＋真實 /ingest 門）</h4>
<table><tr><th>檔</th><th>sha256（前 16）</th><th>大小</th></tr>{SHOT_ROWS}</table>
<p class="meta"><b>重建規則</b>：①截圖＝<code>docs/evidence/r1-shots/r1_shots.py</code>
（本 tip uvicorn＋demo:42＋sdd_home＋3 注入，14 面孔逐腿斷言、RED=0）；②本 HTML 與
PDF＝<code>build_r1_report.py</code> 同 base 重跑＝位元組相同（所有動態值釘
{BASE}、圖片取自已入庫 PNG、零時間戳）；③簡體字掃＝opencc s2t 往復恆等（名冊「才・台・著・裏」＋詞組級例外，沿 v3 包慣例）。</p>

</body></html>"""

    OUT_HTML.write_text(html, encoding="utf-8")

    # sweep: zero simplified characters
    from opencc import OpenCC
    import re
    cc = OpenCC("s2t")
    text_only = re.sub(r"<[^>]+>", "", html)
    # strip base64 payloads from the sweep surface (image data, not prose)
    text_only = re.sub(r"data:image/png;base64,[A-Za-z0-9+/=]+", " ", text_only)
    text_only = re.sub(r"&[a-z]+;", " ", text_only)
    conv = cc.convert(text_only)
    SWEEP_EXEMPT = set("才台著裏核群")
    def legit(i, a, b):
        prev = text_only[i - 1] if i else ""
        if a == "制":            # 機制/製作 face: legal ONLY in 機制
            return prev == "機"
        if a == "准":            # v3 roster: 准 passes ONLY inside 批准
            return prev == "批"
        return False
    diffs = sorted({(a, b) for i, (a, b) in enumerate(zip(text_only, conv))
                    if a != b and ord(a) > 0x2000 and a not in SWEEP_EXEMPT
                    and not legit(i, a, b)})
    if diffs:
        print("SIMPLIFIED-CHAR HITS:", diffs)
        sys.exit(1)
    print("sweep: zero simplified chars OK; unique CJK =",
          len({ch for ch in text_only if "\u3400" <= ch <= "\u9fff"}))

    subprocess.run(["chromium", "--headless", "--disable-gpu", "--no-sandbox",
                    f"--print-to-pdf={OUT_PDF}", "--no-pdf-header-footer",
                    str(OUT_HTML)], check=True, capture_output=True)
    from pypdf import PdfReader
    print("PDF:", OUT_PDF, OUT_PDF.stat().st_size, "bytes,",
          len(PdfReader(str(OUT_PDF)).pages), "pages")


if __name__ == "__main__":
    main()
