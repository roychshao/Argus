"""Capture the rest of the Argus UI: Runs list, a RunDetail (K5 workflow
views), Datasources. Dumps DOM text per page to verify English + structure.
"""
import os
from playwright.sync_api import sync_playwright

OUT = "/workspace/artifacts/argus-ui-shots"
os.makedirs(OUT, exist_ok=True)
BASE = "http://localhost:8230"

def dump(pg, label, limit=1400):
    print(f"\n===== {label} | url={pg.url} =====")
    print(pg.inner_text("body")[:limit])

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900},
                    device_scale_factor=2)

    # Runs list
    pg.goto(f"{BASE}/#/runs", wait_until="networkidle")
    pg.wait_for_timeout(2000)
    pg.screenshot(path=f"{OUT}/02-runs.png", full_page=True)
    dump(pg, "RUNS LIST")

    # click the first run row to open RunDetail
    rows = pg.query_selector_all("a[href*='#/runs/'], [role=button], tr, li, .run-row, [class*=run]")
    clicked = False
    for r in rows:
        try:
            href = r.get_attribute("href")
        except Exception:
            href = None
        if href and "#/runs/" in href and len(href) > len(BASE + "/#/runs/"):
            r.click(); clicked = True; break
    if not clicked:
        # fallback: click first run-like row by text
        for r in rows:
            try:
                t = (r.inner_text() or "")
            except Exception:
                t = ""
            if "Refactor" in t or "Spike" in t or "pipeline" in t.lower():
                r.click(); clicked = True; break
    pg.wait_for_timeout(2500)
    pg.screenshot(path=f"{OUT}/03-rundetail.png", full_page=True)
    dump(pg, "RUN DETAIL (workflow views)")

    # Datasources
    pg.goto(f"{BASE}/#/datasources", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{OUT}/04-datasources.png", full_page=True)
    dump(pg, "DATASOURCES")

    b.close()
print("\nDONE ->", OUT, os.listdir(OUT))