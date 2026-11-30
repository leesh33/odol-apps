import json, os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8129/"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "local"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)
TARGETS = [("life", "인생 한 턴", "life"), ("samguk", "삼국 한 턴", "samguk"), ("reelpin", "릴스핀", "reelpin")]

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
        pg.on("requestfailed", lambda r: errs.append("REQFAIL " + r.url))
        pg.goto(URL, wait_until="load", timeout=60000)
        pg.wait_for_timeout(1000)
        pg.evaluate("""async () => { window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 800)); window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 300)); }""")

        cards = pg.evaluate("""() => Array.from(document.querySelectorAll('.card')).map(c => ({
            title: c.querySelector('h3')?.textContent,
            desc_lines: (() => { const d = c.querySelector('.desc'); if (!d) return 0;
                return Math.round(d.getBoundingClientRect().height / parseFloat(getComputedStyle(d).lineHeight)); })(),
            card_h: Math.round(c.getBoundingClientRect().height),
            desc: c.querySelector('.desc')?.innerText }))""")

        info = {}
        for key, title, attr in TARGETS:
            sel = ".card:has(h3:text-is('%s'))" % title
            card = pg.query_selector(sel)
            card.scroll_into_view_if_needed()
            pg.wait_for_timeout(200)
            card.screenshot(path=os.path.join(OUT, "card-%s-%s-%s.png" % (PREFIX, name, key)))
            before = pg.evaluate("() => document.getElementById('featuresDialog').open")
            pg.click(sel + " .more-link")
            pg.wait_for_timeout(450)
            dlg = pg.evaluate("""() => {
                const d = document.getElementById('featuresDialog');
                const items = Array.from(d.querySelectorAll('.feature-list li'));
                const r = d.getBoundingClientRect();
                return {open: d.open, trigger: document.activeElement?.className,
                        title: document.getElementById('featuresTitle').textContent,
                        kicker: document.getElementById('featuresKicker').textContent,
                        lead: document.getElementById('featuresLead').textContent,
                        count: items.length,
                        h: Math.round(r.height), w: Math.round(r.width),
                        top: Math.round(r.top), bottom_gap: Math.round(window.innerHeight - r.bottom),
                        scrollable: (() => { const l = d.querySelector('.feature-list'); return l.scrollHeight > l.clientHeight + 1; })(),
                        dialog_scroll: d.scrollHeight > d.clientHeight + 1,
                        titles: items.map(li => li.querySelector('.f-title').textContent)}; }""")
            pg.screenshot(path=os.path.join(OUT, "dialog-%s-%s-%s.png" % (PREFIX, name, key)))
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)
            closed = pg.evaluate("() => !document.getElementById('featuresDialog').open")
            focused = pg.evaluate("""(t) => { const b = Array.from(document.querySelectorAll('[data-features]')).find(x => x.getAttribute('data-features') === t);
                return document.activeElement === b; }""", attr)
            info[key] = {"dialog": dlg, "was_closed": (before is False), "esc_closed": closed, "focus_returned": focused}

        overflow = pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        bad = pg.evaluate("""() => Array.from(document.querySelectorAll('body *')).filter(el => {
            const r = el.getBoundingClientRect();
            return r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1);
        }).map(el => el.tagName + '.' + String(el.className).slice(0, 30)).slice(0, 6)""")
        pg.screenshot(path=os.path.join(OUT, "page-%s-%s.png" % (PREFIX, name)))
        pg.evaluate("() => window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=os.path.join(OUT, "page-top-%s-%s.png" % (PREFIX, name)))

        res[name] = {"viewport": "%dx%d" % (w, h), "cards": cards, "features": info,
                     "horizontal_overflow_px": overflow, "out_of_viewport": bad, "errors": errs}
        ctx.close()
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1))
