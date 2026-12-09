#!/usr/bin/env python3
"""Stage-4 knife: REPORT.md -> styled HTML (house pattern) -> A4 PDF.

Build-pin comment cites the exact tip/pins the report describes. Figures:
the four face shots from this knife's evidence dir, base64-embedded.
Output PDF rides the sibling delivery dir (ASCII filename law).

  python3 build_v011_acceptance_report.py
"""
import base64
import hashlib
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT_HTML = HERE / "argus-v011-acceptance-report.html"
OUT_PDF = pathlib.Path("/workspace/artifacts/argus-delivery/"
                       "argus-v0011-acceptance-report.pdf")

md_text = (HERE / "REPORT.md").read_text("utf-8")

tip = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                     capture_output=True, text=True).stdout.strip()
openapi = hashlib.sha256(
    (ROOT / "contracts/argus.openapi.yaml").read_bytes()).hexdigest()
skill_md_sha = hashlib.sha256(
    (HERE / "s4-synthetic-SKILL.md").read_bytes()).hexdigest()


def fig(path, caption):
    b64 = base64.b64encode((HERE / path).read_bytes()).decode()
    return (f'<figure><img src="data:image/png;base64,{b64}"/>'
            f'<figcaption>{caption}</figcaption></figure>')


import markdown as mdlib
body = mdlib.markdown(md_text, extensions=["tables", "fenced_code"])

# graft the face shots right before the seams section
shots = "".join([
    fig("s4-01-skillplane-money-1440.png",
        "FIG 1 — skill_contracts face, money run（兩列載入、真 sha 徽章、"
        "Declared Absent / Detected Load observed / Steps Not observed）。"),
    fig("s4-02-deviation-face-money-1440.png",
        "FIG 2 — deviations face 照亮：Unverified 行，sources 攜真 contract_sha"
        "（v 267f1d60…、load 2）。"),
    fig("s4-04-skillplane-famC-doubleload-1440.png",
        "FIG 3 — famC 式雙載入（無載體語料）：四列、零 sha 徽章——「Contract "
        "hash not provided」以缺席畫缺席。"),
])
body = body.replace("<h3>3.2", shots + "<h3>3.2", 1)

CSS = """
@page { size: A4; margin: 12mm 12mm; }
* { box-sizing: border-box; }
body { font-family: "Noto Sans TC","PingFang TC","Microsoft JhengHei",
  -apple-system,sans-serif; font-size: 9.7pt; line-height: 1.42; color: #2d2a24;
  margin: 0; }
h1 { font-size: 19pt; margin: 0 0 4px; color: #3c3527; }
h2 { font-size: 13pt; margin: 16px 0 5px; color: #3c3527;
  border-bottom: 2px solid #b8ae97; padding-bottom: 3px; page-break-after: avoid; }
h3 { font-size: 11pt; color: #504630; page-break-after: avoid; }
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
blockquote { margin: 6px 0; padding: 6px 12px; border-left: 4px solid #7a6a3a;
  background: #f6f1e3; font-size: 9.6pt; }
hr { border: none; border-top: 1px solid #b8ae97; margin: 10px 0; }
"""

html = f"""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"/>
<!-- BUILD PIN (machine): tip={tip} ; openapi={openapi} ;
  money-sha={skill_md_sha} ; gate2=False (Blade-A package prepared, NOT applied) -->
<title>Argus v0.0.11 接受報告</title>
<style>{CSS}</style></head><body>
{body}
</body></html>
"""
OUT_HTML.write_text(html, "utf-8")

from playwright.sync_api import sync_playwright
OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.goto("file://" + str(OUT_HTML.resolve()))
    pg.pdf(path=str(OUT_PDF), format="A4", print_background=True,
           margin={"top": "8mm", "bottom": "8mm", "left": "8mm", "right": "8mm"})
    b.close()
print("PDF:", OUT_PDF, OUT_PDF.stat().st_size, "bytes")
