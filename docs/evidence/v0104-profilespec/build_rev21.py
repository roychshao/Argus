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
<h1>Profile Specification v1 — REV2.1（最終輪）</h1>
<p><span class="k">架構不動</span><span class="k">六區塊 TOML</span><span class="k">E1–E4＝4</span><span class="k">代碼 diff 0</span><span class="k">不進 K0</span></p>
<ul>
<li><strong class="ok">§5.5 矛盾清除</strong>：REV1 影子面/UI candidate 卡殘塊刪除；三階段統一（評估報告→辨識→promotion），詞表更正 <code>beta</code>→<code>candidate/development/stable</code>（代碼實物）。</li>
<li><strong class="ok">FIELD_DOMAINS 單源成文</strong>：新 §6.1 生成鏈（→_ROW_SLOTS/_REGEX_SLOTS/JSON Schema/Prompt＋等值釘）與六區塊逐欄 roster；下游手寫值域＝違反單源，機檢。</li>
<li><strong class="ok">carries 一種表形</strong> <code>{kind, ref}</code>；requirements 槽廢止 → node.requiredness＋新律 L7'（optional 非割點）。</li>
<li><strong class="ok">範例機器驗證</strong>：tomllib＋134 項 schema/L1–L9/T1–T3 檢查 PASS（實跑抓到兩個靜語法錯——人工自查作廢是正確要求）。</li>
<li><strong class="ok">指紋授權改行級證據（S6）</strong>：批量批准≠逐條授權；superpowers 行級機械證據實查存在（port 標注＋wire golden）；kanban 拿不出同款證據就降 development，不佔 stable。</li>
</ul>
<div class="warn">待批 E（新）：development 過渡態保留與否（三態 vs 兩跳）。其餘＝A–D（§10）。本刀止於設計，等 owner 審查後才排 K0。</div>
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
