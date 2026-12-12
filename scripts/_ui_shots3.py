"""Re-capture RunDetail by clicking a run row (SPA hash-nav alone falls back
to Dashboard). Dumps full body to confirm the K5 workflow views render.
"""
import os
from playwright.sync_api import sync_playwright

OUT = "/workspace/artifacts/argus-ui-shots"
BASE = "http://localhost:8230"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900},
                    device_scale_factor=2)
    pg.goto(f"{BASE}/#/runs", wait_until="networkidle")
    pg.wait_for_timeout(2000)

    # find a clickable run row linking to a run detail
    target = None
    for sel in ["a[href*='#/runs/']", "[class*=run] a", "tbody tr", "li", "[role=row]"]:
        for el in pg.query_selector_all(sel):
            try:
                h = el.get_attribute("href") or ""
            except Exception:
                h = ""
            if "#/runs/" in h and h.rstrip("/").count("/") >= 3:
                target = el
                break
        if target:
            break
    if target is None:
        # fallback: any element whose text looks like a run title
        for el in pg.query_selector_all("a,button,[role=button],tr,li,div"):
            try:
                t = el.inner_text() or ""
            except Exception:
                t = ""
            if "Refactor import pipeline" in t and len(t) < 200:
                target = el
                break
    print("clicked target found:", target is not None)
    if target:
        target.click()
    pg.wait_for_timeout(3000)
    print("URL after click:", pg.url)
    pg.screenshot(path=f"{OUT}/03-rundetail.png", full_page=True)
    txt = pg.inner_text("body")
    print("body len:", len(txt))
    print("=== RUN DETAIL BODY (full, first 3000) ===")
    print(txt[:3000])
    b.close()
print("DONE")