import json, os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8123/"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "local"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)
TARGETS = ["삼국 한 턴", "더코", "테이크원"]
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h, dsf, mob in [("m390", 390, 844, 2, True), ("d1280", 1280, 800, 1, False)]:
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf,
                            is_mobile=mob, has_touch=mob, locale="ko-KR", timezone_id="Asia/Seoul")
        pg = ctx.new_page()
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until="load", timeout=60000)
        pg.wait_for_timeout(1200)
        pg.evaluate("""async () => { window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 900)); window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 300)); }""")
        cards = pg.evaluate("""() => Array.from(document.querySelectorAll('.card')).map(c => {
            const d = c.querySelector('.desc');
            const cs = d ? getComputedStyle(d) : null;
            return {title: c.querySelector('h3')?.textContent, desc: d?.innerText,
                    desc_lines: d ? Math.round(d.getBoundingClientRect().height / parseFloat(cs.lineHeight)) : 0,
                    card_h: Math.round(c.getBoundingClientRect().height)};
        })""")
        overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        bad = pg.evaluate("""() => Array.from(document.querySelectorAll('body *')).filter(el => {
            const r = el.getBoundingClientRect();
            return r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1);
        }).map(el => el.tagName + '.' + String(el.className).slice(0, 30)).slice(0, 6)""")
        for t in TARGETS:
            el = pg.query_selector(".card:has(h3:text-is('%s'))" % t)
            if el:
                el.scroll_into_view_if_needed()
                pg.wait_for_timeout(250)
                el.screenshot(path=os.path.join(OUT, "card-%s-%s.png" % (PREFIX, t.replace(" ", ""))))
        pg.screenshot(path=os.path.join(OUT, "page-%s-%s.png" % (PREFIX, name)))
        res[name] = {"viewport": "%dx%d" % (w, h),
                     "cards": [c for c in cards if c["title"] in TARGETS],
                     "horizontal_overflow_px": overflow,
                     "out_of_viewport": bad,
                     "errors": errs}
        ctx.close()
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1))
