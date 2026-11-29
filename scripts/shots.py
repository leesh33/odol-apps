import os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "file:///workspace/app-showcase-web/index.html"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "local"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h, dsf, mobile in [("mobile", 390, 844, 2, True), ("desktop", 1280, 800, 1, False)]:
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf, is_mobile=mobile, has_touch=mobile, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL, wait_until="load", timeout=60000)
        pg.wait_for_timeout(1200)
        pg.evaluate("async () => { window.scrollTo(0, document.body.scrollHeight); await new Promise(r=>setTimeout(r,1200)); window.scrollTo(0,0); await new Promise(r=>setTimeout(r,500)); }")
        pg.wait_for_timeout(600)
        pg.screenshot(path=f"{OUT}/showcase-{PREFIX}-{name}.png")
        pg.screenshot(path=f"{OUT}/showcase-{PREFIX}-{name}-full.png", full_page=True)
        print(name, "shot ok")
        ctx.close()
    b.close()
