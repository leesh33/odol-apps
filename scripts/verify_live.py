import json, os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1]
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "live"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)

VIEWPORTS = [
    ("mobile", 390, 844, 2, True, "showcase-mobile.png"),
    ("mobile-375", 375, 667, 2, True, "showcase-mobile-375.png"),
    ("desktop", 1280, 800, 1, False, "showcase-desktop.png"),
    ("desktop-1440", 1440, 900, 1, False, "showcase-desktop-1440.png"),
]

result = {}
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h, dsf, mobile, shot in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf,
                                  is_mobile=mobile, has_touch=mobile, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        console_errors, page_errors, failed = [], [], []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append(r.url + " :: " + str(r.failure)))
        resp = page.goto(URL, wait_until="load", timeout=60000)
        page.wait_for_timeout(1500)
        page.evaluate("""async () => {
            window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 1200));
            window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 400));
        }""")
        imgs = page.evaluate("""() => Array.from(document.images).map(i => ({
            src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0, w: i.naturalWidth}))""")
        broken = [i for i in imgs if not i["ok"]]
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        tiny_overflow = page.evaluate("""() => {
            const bad = [];
            document.querySelectorAll('body *').forEach(el => {
                const r = el.getBoundingClientRect();
                if (r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1)) {
                    bad.push({tag: el.tagName, cls: el.className && el.className.toString().slice(0,40), right: Math.round(r.right), left: Math.round(r.left)});
                }
            });
            return bad.slice(0, 8);
        }""")

        filters = {}
        for key in ["all", "game", "life", "creator"]:
            page.click('button[data-filter="%s"]' % key)
            page.wait_for_timeout(220)
            filters[key] = page.evaluate("""() => Array.from(document.querySelectorAll('.card')).filter(c => !c.classList.contains('is-hidden')).length""")
            note_hidden = page.evaluate("() => document.getElementById('statusNote').hidden")
            filters[key + "_note_hidden"] = note_hidden
        page.click('button[data-filter="all"]')
        page.wait_for_timeout(200)

        page.click(".card .shot")
        page.wait_for_timeout(600)
        lb = page.evaluate("""() => { const d = document.getElementById('lightbox'), i = document.getElementById('lbImg');
            return {open: d.open, img: i.complete && i.naturalWidth > 0}; }""")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        lb_closed = page.evaluate("() => !document.getElementById('lightbox').open")

        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(400)
        page.screenshot(path=os.path.join(OUT, shot))
        page.screenshot(path=os.path.join(OUT, shot.replace(".png", "-full.png")), full_page=True)

        result[name] = {
            "viewport": f"{w}x{h}",
            "status": resp.status if resp else None,
            "title": page.title(),
            "console_errors": console_errors,
            "page_errors": page_errors,
            "failed_requests": failed,
            "images_total": len(imgs),
            "images_broken": broken,
            "horizontal_overflow_px": overflow,
            "out_of_viewport_elements": tiny_overflow,
            "filters": filters,
            "lightbox": {"opened": lb["open"], "image_loaded": lb["img"], "closed_on_esc": lb_closed},
        }
        ctx.close()
    browser.close()

print(json.dumps(result, ensure_ascii=False, indent=1))
