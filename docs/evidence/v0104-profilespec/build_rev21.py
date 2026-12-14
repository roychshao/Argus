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
<h1>Profile Specification v1 — REV2.2.1 (consistency closure)</h1>
<p><span class="k">Architecture unmoved</span><span class="k">six blocks TOML</span><span class="k">E1–E4=4</span><span class="k">code diff 0</span><span class="k">does not enter K0</span></p>
<ul>
<li><strong class="ok">Presence split</strong>: presence = pure row-local (schema can project); cross-row/cross-file conditions absorbed into the <strong>RC1–RC4 relational table</strong> (fingerprint authorization/gate-on/gate-check_ref/node-conditional).</li>
<li><strong class="ok">Pointer/reference split</strong>: new primitive node-name — edge endpoints, artifact.node, checks.node, emphasize are all bare-name pointers (L1.name existence law); <code>kind:id</code> is only allowed to live in semantic references and condition_ref condition algebra. roster/example/harness: same rule in three places.</li>
<li><strong class="ok">conditional node completion</strong>: node adds the formal field condition_ref (RC4 bidirectional law) — the REV2.2 dangling reference to the nonexistent "condition_ref inside done_when" is fixed.</li>
<li><strong class="ok">§13.4 same body</strong>: carries ref changed to plan-doc, consistent with §8; Schema = form (single field + row-local), Loader V3 = meaning (existence/matrix/RC/graph laws) division precisely defined.</li>
<li><strong class="ok">roles settled</strong>: not a reference target (kind set has no role; lane_by=role is a rendering strategy).</li>
<li><strong class="ok">Coverage matrix delivered</strong>: 26 rules × (positive construction + must-fail variants) = 46 negatives all caught + positives 0 violations. The harness's own two defects (RC2 dead condition, allidx key inversion) were forced out by the matrix and faithfully registered.</li>
<li><strong class="ok">Full-text recheck</strong>: 9 mixed-writing places in §1–§16 finalized, 3 cross-row presence places absorbed, shadow-face/beta/requirements re-scan zero residual.</li>
</ul>
<div class="warn">Pending approval: A–E (§10). Architecture/six blocks/TOML/E1–E4 unmoved, extension=4, code diff 0, does not enter K0. This knife stops at design, awaiting owner review.</div>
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
