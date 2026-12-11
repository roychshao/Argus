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
<h1>Profile Specification v1 — REV2.2（規則覆蓋定稿）</h1>
<p><span class="k">架構不動</span><span class="k">六區塊 TOML</span><span class="k">E1–E4＝4</span><span class="k">代碼 diff 0</span><span class="k">不進 K0</span></p>
<ul>
<li><strong class="ok">生成鏈清汙</strong>：§2「_ROW_SLOTS＋註解生成 schema」舊述刪除——lint/schema/prompt 唯一輸入=FIELD_DOMAINS；等值釘三腿定稿。</li>
<li><strong class="ok">值域契約重整</strong>：presence（鍵在否）與 value_domain（值合法否）正式分離；9 個型別原語＋巢狀規範；roster 每欄標<strong>碼現物 / v2新</strong>出身。</li>
<li><strong class="ok">引用文法補齊</strong>：kind 集 10 值（+line/script/fingerprint，edge 移除）；branch/artifact 條件共用同一條件代數；引用矩陣成文（Schema=L 律=roster 三投影）。</li>
<li><strong class="ok">指紋授權單一規則</strong>：S6 proof[]∨reviewed_by 行級二選一統一 S1/S3/roster/範例；「影子面」一詞從文件消滅。</li>
<li><strong class="ok">Step 承載裁決</strong>：Step = workflow.nodes[kind=task]（purpose/done_when 引用形）；輸入/輸出=邊與 artifacts 反向鍵，不設欄；v1 skill_steps 遺留禁混寫。</li>
<li><strong class="ok">驗證升級</strong>：134-check 自查作廢 → <strong>規則覆蓋儀</strong>：正例 0 違規＋21 條 must-fail 變體 21/21 被抓（每條規則有負例，覆蓋的是規則不是範例）。</li>
<li><strong class="ok">誠實更正</strong>：checks.check 六值 enum 係偽封閉——碼現物 {build,lint,test} 非閉集，改判「格式封閉＋cite 必填」的名欄。</li>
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
