import json, os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://odol-apps.vercel.app/"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "live"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)
CARDS = [("life", "인생 한 턴"), ("samguk", "삼국 한 턴"), ("reelpin", "릴스핀")]

res = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h, dsf, mob in [("m390", 390, 844, 2, True), ("d1280", 1280, 800, 1, False)]:
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf,
                            is_mobile=mob, has_touch=mob, locale="ko-KR", timezone_id="Asia/Seoul")
        pg = ctx.new_page()
        cerr, perr, failed = [], [], []
        pg.on("console", lambda m: cerr.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: perr.append(str(e)))
        pg.on("requestfailed", lambda r: failed.append(r.url + " :: " + str(r.failure)))
        resp = pg.goto(URL, wait_until="load", timeout=60000)
        pg.wait_for_timeout(1500)
        pg.evaluate("""async () => { window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 1200)); window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 400)); }""")

        imgs = pg.evaluate("() => Array.from(document.images).map(i => ({src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0}))")
        broken = [i["src"] for i in imgs if not i["ok"]]
        overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        bad = pg.evaluate("""() => Array.from(document.querySelectorAll('body *')).filter(el => {
            const r = el.getBoundingClientRect();
            return r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1);
        }).map(el => el.tagName + '.' + String(el.className).slice(0, 30)).slice(0, 6)""")
        html = pg.content()

        cards = pg.evaluate("""() => Array.from(document.querySelectorAll('.card')).map(c => ({
            title: c.querySelector('h3')?.textContent,
            card_h: Math.round(c.getBoundingClientRect().height),
            desc: c.querySelector('.desc')?.innerText,
            chips: Array.from(c.querySelectorAll('.chips li')).map(li => li.textContent)}))""")

        features = {}
        for key, title in CARDS:
            sel = ".card:has(h3:text-is('%s'))" % title
            card = pg.query_selector(sel)
            card.scroll_into_view_if_needed()
            pg.wait_for_timeout(250)
            card.screenshot(path=os.path.join(OUT, "%s-card-%s-%s.png" % (PREFIX, key, name)))
            pg.click(sel + " .more-link")
            pg.wait_for_timeout(450)
            dlg = pg.evaluate("""() => {
                const d = document.getElementById('featuresDialog');
                const items = Array.from(d.querySelectorAll('.feature-list li'));
                return {open: d.open,
                        title: document.getElementById('featuresTitle').textContent,
                        kicker: document.getElementById('featuresKicker').textContent,
                        count: items.length,
                        titles: items.map(li => li.querySelector('.f-title').textContent),
                        body_overflow: document.body.style.overflow}; }""")
            pg.screenshot(path=os.path.join(OUT, "%s-dialog-%s-%s.png" % (PREFIX, key, name)))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            dlg["closed"] = pg.evaluate("() => !document.getElementById('featuresDialog').open")
            features[key] = dlg
            pg.evaluate("() => { if (document.activeElement) document.activeElement.blur(); }")

        # required shots: 릴스핀 card centred in the viewport
        pg.evaluate("() => window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        card = pg.query_selector(".card:has(h3:text-is('릴스핀'))")
        card.scroll_into_view_if_needed()
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, "%s-reelpin-%s.png" % (PREFIX, name)))
        pg.evaluate("() => window.scrollTo(0, 0)")
        pg.wait_for_timeout(300)
        pg.screenshot(path=os.path.join(OUT, "%s-page-%s.png" % (PREFIX, name)))

        res[name] = {
            "viewport": "%dx%d" % (w, h),
            "status": resp.status if resp else None,
            "title": pg.title(),
            "console_errors": cerr, "page_errors": perr, "failed_requests": failed,
            "images_total": len(imgs), "images_broken": broken,
            "horizontal_overflow_px": overflow,
            "out_of_viewport": bad,
            "has_email": ("andy.leesh33" in html or "@gmail" in html),
            "cards": cards,
            "features": features,
        }
        ctx.close()
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1))
