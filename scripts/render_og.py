"""scripts/og.html을 1200x630 PNG(assets/og.png)로 렌더한다."""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path("/workspace/app-showcase-web")
SRC = ROOT / "scripts" / "og.html"
OUT = ROOT / "assets" / "og.png"

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(SRC.as_uri(), wait_until="load")
    page.wait_for_timeout(600)
    broken = page.evaluate(
        "() => Array.from(document.images).filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.src)"
    )
    page.screenshot(path=str(OUT), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
    browser.close()

print("saved", OUT)
print("console errors:", errors)
print("broken images:", broken)
