import json, os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "file:///workspace/app-showcase-web/index.html"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "local"

OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)

VIEWPORTS = [
    ("mobile", 390, 844, 2, True),
    ("desktop", 1280, 800, 1, False),
]

result = {}

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h, dsf, mobile in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf,
                                  is_mobile=mobile, has_touch=mobile, locale="ko-KR")
        page = ctx.new_page()
        console_errors, page_errors, failed = [], [], []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append(r.url + " :: " + str(r.failure)))
        resp = page.goto(URL, wait_until="load", timeout=60000)
        page.wait_for_timeout(2500)
        # trigger lazy images
        page.evaluate("""async () => {
            window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 900));
            window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 400));
        }""")
        imgs = page.evaluate("""() => Array.from(document.images).map(i => ({
            src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0, w: i.naturalWidth, h: i.naturalHeight}))""")
        broken = [i for i in imgs if not i["ok"]]
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")

        filters = {}
        for key in ["all", "game", "life", "creator"]:
            page.click('button[data-filter="%s"]' % key)
            page.wait_for_timeout(250)
            visible = page.evaluate("""() => Array.from(document.querySelectorAll('.card')).filter(c => !c.classList.contains('is-hidden')).map(c => c.querySelector('h3').textContent.trim())""")
            filters[key] = visible
        page.click('button[data-filter="all"]')
        page.wait_for_timeout(200)

        page.click(".card .shot")
        page.wait_for_timeout(500)
        dialog_open = page.evaluate("() => { const d = document.getElementById('lightbox'); return !!d && d.open; }")
        lb_ok = page.evaluate("() => { const i = document.getElementById('lbImg'); return i.complete && i.naturalWidth > 0; }")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        dialog_closed = page.evaluate("() => !document.getElementById('lightbox').open")

        page.screenshot(path=os.path.join(OUT, "showcase-%s-%s.png" % (PREFIX, name)))
        page.screenshot(path=os.path.join(OUT, "showcase-%s-%s-full.png" % (PREFIX, name)), full_page=True)

        result[name] = {
            "status": resp.status if resp else None,
            "title": page.title(),
            "console_errors": console_errors,
            "page_errors": page_errors,
            "failed_requests": failed,
            "images_total": len(imgs),
            "images_broken": broken,
            "horizontal_overflow_px": overflow,
            "filters": {k: len(v) for k, v in filters.items()},
            "filter_names": filters,
            "lightbox": {"opened": dialog_open, "image_loaded": lb_ok, "closed_on_esc": dialog_closed},
        }
        ctx.close()
    browser.close()

print(json.dumps(result, ensure_ascii=False, indent=1))
