import os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "file:///workspace/app-showcase-web/index.html"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "local"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)

VIEWPORTS = [("m390", 390, 844, 2, True), ("t768", 768, 1024, 1, False), ("d1280", 1280, 800, 1, False)]
out = {}

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h, dsf, mobile in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf,
                                  is_mobile=mobile, has_touch=mobile, locale="ko-KR")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(URL, wait_until="load", timeout=60000)
        page.evaluate("""async () => {
            window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 900));
            window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 400));
        }""")
        note = page.locator("#statusNote")
        note.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        crop = os.path.join(OUT, "%s-note-%s.png" % (PREFIX, name))
        note.screenshot(path=crop)
        full = os.path.join(OUT, "%s-view-%s.png" % (PREFIX, name))
        page.screenshot(path=full)
        info = page.evaluate("""() => {
            const n = document.getElementById('statusNote');
            const r = n.getBoundingClientRect();
            const cs = getComputedStyle(n);
            const texts = Array.from(n.querySelectorAll('p,h3,dt,dd')).map(e => e.tagName + ':' + e.textContent.trim());
            return {w: Math.round(r.width), h: Math.round(r.height), pad: cs.padding, gap: cs.gap,
                    display: cs.display, justify: cs.justifyContent, texts,
                    noteTop: Math.round(r.top + window.scrollY)};
        }""")
        out[name] = {"crop": crop, "full": full, "note": info, "errors": errs}
        ctx.close()
    browser.close()

for k, v in out.items():
    print(k, v["note"]["w"], "x", v["note"]["h"], "| texts:", v["note"]["texts"], "| errors:", v["errors"])
    print("  crop:", v["crop"])
