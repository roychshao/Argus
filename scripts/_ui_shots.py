"""Capture Argus UI screenshots via playwright headless chromium.

Usage: .venv/bin/python scripts/_ui_shots.py
Opens the running backend (localhost:8230), captures the dashboard, and
dumps nav links + body text so the route structure is visible.
"""
import os
from playwright.sync_api import sync_playwright

OUT = "/workspace/artifacts/argus-ui-shots"
os.makedirs(OUT, exist_ok=True)
BASE = "http://localhost:8230"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1440, "height": 900},
                    device_scale_factor=2)
    pg.goto(BASE, wait_until="networkidle")
    pg.wait_for_timeout(2500)
    pg.screenshot(path=f"{OUT}/01-dashboard.png", full_page=True)
    print("URL:", pg.url, "| TITLE:", pg.title())
    print("=== NAV / LINKS ===")
    seen = set()
    for a in pg.query_selector_all("a, [role=tab], button, nav *"):
        try:
            href = a.get_attribute("href")
            txt = (a.inner_text() or "").strip()[:50]
        except Exception:
            continue
        key = (href, txt)
        if key in seen or not txt:
            continue
        seen.add(key)
        print(f"  href={href!r} text={txt!r}")
    print("=== BODY TEXT (first 1200) ===")
    print(pg.inner_text("body")[:1200])
    b.close()
print("DONE ->", OUT)