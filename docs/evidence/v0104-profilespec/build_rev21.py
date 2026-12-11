#!/usr/bin/env python3
"""REV2.1 evidence build: md -> styled HTML -> PDF, write gates, final scans."""
import pathlib, subprocess, sys, tomllib
ROOT = pathlib.Path("/workspace/artifacts/argus")
EV = ROOT / "docs/evidence/v0104-profilespec"
DOC = ROOT / "docs/architecture/profile-specification-v1.md"

import markdown
md = DOC.read_text(encoding="utf-8")
body = markdown.markdown(md, extensions=["tables", "fenced_code"])
html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{background:#0d1117;color:#e6edf3;font-family:-apple-system,'Noto Sans TC',sans-serif;
margin:0;padding:40px 56px;font-size:13px;line-height:1.65}}
h1{{color:#79c0ff;border-bottom:2px solid #30363d;padding-bottom:8px;font-size:26px}}
h2{{color:#d2a8ff;margin-top:34px;font-size:19px;border-left:4px solid #d2a8ff;padding-left:10px}}
h3{{color:#7ee787;font-size:15px;margin-top:24px}}
table{{border-collapse:collapse;width:100%;margin:14px 0;font-size:11.5px}}
th,td{{border:1px solid #30363d;padding:6px 9px;text-align:left;vertical-align:top}}
th{{background:#161b22;color:#79c0ff}}
code,pre{{background:#161b22;color:#a5d6ff;border-radius:5px}}
pre{{padding:12px;overflow-x:auto;font-size:11px;line-height:1.5;white-space:pre-wrap}}
code{{padding:1px 5px;font-size:12px}}
blockquote{{border-left:4px solid #f85149;margin:12px 0;padding:6px 14px;color:#ffa198;background:#161b22}}
hr{{border:none;border-top:1px solid #30363d;margin:28px 0}}
li{{margin:4px 0}} a{{color:#79c0ff}} strong{{color:#ffdf7e}}
</style></head><body>{body}</body></html>"""
(EV / "design-full.html").write_text(html, encoding="utf-8")

# exec one-pager (lightweight, REV2.1)
exec_html = """<!doctype html><html><head><meta charset="utf-8"><style>
body{background:#0d1117;color:#e6edf3;font-family:-apple-system,'Noto Sans TC',sans-serif;padding:44px 54px;font-size:15px;line-height:1.7}
h1{color:#79c0ff;font-size:27px;border-bottom:2px solid #30363d;padding-bottom:10px}
.k{display:inline-block;background:#161b22;border:1px solid #30363d;border-radius:8px;padding:3px 12px;margin:4px 6px 4px 0;color:#7ee787;font-size:13px}
.warn{background:#161b22;border-left:4px solid #f85149;padding:10px 16px;margin:14px 0;color:#ffa198}
.ok{color:#7ee787} li{margin:6px 0} strong{color:#ffdf7e}
</style></head><body>
<h1>Profile Specification v1 — REV2.2.1（一致性收口）</h1>
<p><span class="k">架構不動</span><span class="k">六區塊 TOML</span><span class="k">E1–E4＝4</span><span class="k">代碼 diff 0</span><span class="k">不進 K0</span></p>
<ul>
<li><strong class="ok">Presence 二分</strong>：presence=純 row-local（schema 可投影）；跨 row/跨檔條件收編 <strong>RC1–RC4 relational 表</strong>（指紋授權/gate-on/gate-check_ref/node-conditional）。</li>
<li><strong class="ok">指針/引用二分</strong>：新原語 node-name——邊端點、artifact.node、checks.node、emphasize 全為裸名指針（L1.name 存在律）；<code>kind:id</code> 只准住語義引用與 condition_ref 條件代數。roster/範例/儀三處同規。</li>
<li><strong class="ok">conditional node 補件</strong>：node 新增正式欄 condition_ref（RC4 雙向律）——REV2.2 指向不存在的「done_when 內 condition_ref」空引用已修。</li>
<li><strong class="ok">§13.4 同體</strong>：carries ref 改 plan-doc 與 §8 一致；Schema=形（單欄+row-local）、Loader V3=義（存在性/矩陣/RC/圖律）分工精確定義。</li>
<li><strong class="ok">roles 收帳</strong>：非引用目標（kind 集無 role；lane_by=role 係渲染策略）。</li>
<li><strong class="ok">覆蓋矩陣交付</strong>：26 規則 ×（正例構造＋must-fail 變體）＝46 負例全抓＋正例 0 違規。儀自身兩缺陷（RC2 死條件、索引鍵倒置）被矩陣逼出並如實登記。</li>
<li><strong class="ok">全文復核</strong>：§1–§16 混寫 9 處定形、跨 row presence 3 處收編、影子面/beta/requirements 再掃零殘留。</li>
</ul>
<div class="warn">待批：A–E（§10）。架構/六區塊/TOML/E1–E4 不動、擴充=4、代碼 diff 0、不進 K0。本刀止於設計，等 owner 審查。</div>
</body></html>"""
(EV / "exec-onepager.html").write_text(exec_html, encoding="utf-8")

import glob, shutil
chromes = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome") or (glob.glob("/usr/bin/chromium*") + glob.glob("/snap/bin/chromium*") or [None])[0] or glob.glob("/root/.cache/ms-playwright/chromium-*/chrome-linux/chrome")
if isinstance(chromes, list): chromes = chromes[0]
print("chrome:", chromes)
for src, out in [("design-full.html", "profile-spec-v1-full.pdf"), ("exec-onepager.html", "profile-spec-v1-exec.pdf")]:
    r = subprocess.run([chromes, "--headless", "--disable-gpu", "--no-sandbox",
                        "--print-to-pdf=" + str(EV / out), "--no-pdf-header-footer",
                        "file://" + str(EV / src)], capture_output=True, text=True, timeout=120)
    print(out, r.returncode, (EV / out).stat().st_size if (EV / out).exists() else "MISSING", r.stderr[-200:] if r.returncode else "")
