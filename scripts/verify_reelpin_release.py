import json, os, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1]
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "live-reelpin-released"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)

VIEWPORTS = [
    ("m390", 390, 844, 2, True),
    ("d1280", 1280, 800, 1, False),
]

result = {}
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h, dsf, mobile in VIEWPORTS:
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf,
                                  is_mobile=mobile, has_touch=mobile, locale="ko-KR",
                                  timezone_id="Asia/Seoul")
        page = ctx.new_page()
        console_errors, page_errors, failed = [], [], []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append(r.url + " :: " + str(r.failure)))
        resp = page.goto(URL, wait_until="load", timeout=60000)
        page.wait_for_timeout(800)
        page.evaluate("""async () => {
            window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 1200));
            window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 400));
        }""")

        imgs = page.evaluate("""() => Array.from(document.images).map(i => ({
            src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0}))""")
        broken = [i["src"] for i in imgs if not i["ok"]]
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")

        card = page.locator("article.card", has=page.locator("h3", has_text="릴스핀")).first
        card.scroll_into_view_if_needed()
        page.wait_for_timeout(500)

        info = page.evaluate("""() => {
            const cards = Array.from(document.querySelectorAll('article.card'));
            const card = cards.find(c => c.querySelector('h3') && c.querySelector('h3').textContent.trim() === '릴스핀');
            if (!card) return {found: false};
            const badge = card.querySelector('.badge');
            const store = card.querySelector('a.btn.store');
            const r = store ? store.getBoundingClientRect() : null;
            const hero = Array.from(document.querySelectorAll('.stats div')).map(d => [d.querySelector('dt').textContent.trim(), d.querySelector('dd').textContent.trim()]);
            const note = Array.from(document.querySelectorAll('.note-list div')).map(d => [d.querySelector('dt').textContent.trim(), d.querySelector('dd').textContent.trim()]);
            const bands = Array.from(document.querySelectorAll('article.card')).map(c => {
                const b = c.querySelector('.badge'); const s = c.querySelector('a.btn.store');
                return [c.querySelector('h3').textContent.trim(), b ? b.textContent.trim() : null, s ? s.getAttribute('href') : null];
            });
            return {
                found: true,
                badge: badge ? {text: badge.textContent.trim(), cls: badge.className} : null,
                store: store ? {
                    href: store.getAttribute('href'),
                    ariaLabel: store.getAttribute('aria-label'),
                    target: store.getAttribute('target'),
                    rel: store.getAttribute('rel'),
                    title: store.getAttribute('title'),
                    hasAppleSvg: !!store.querySelector('svg.store-icon path'),
                    size: r ? [Math.round(r.width), Math.round(r.height)] : null,
                } : null,
                legacyReviewSpan: !!card.querySelector('.btn.ghost.is-muted'),
                cardButtons: Array.from(card.querySelectorAll('.actions > *')).map(el => el.tagName + ':' + (el.getAttribute('aria-label') || el.textContent.trim().slice(0, 20))),
                heroStats: hero,
                noteList: note,
                bands: bands,
            };
        }""")

        page.evaluate("() => window.scrollBy(0, -190)")
        page.wait_for_timeout(400)
        badge_visible = page.evaluate("""() => {
            const cards = Array.from(document.querySelectorAll('article.card'));
            const card = cards.find(c => c.querySelector('h3') && c.querySelector('h3').textContent.trim() === '릴스핀');
            const b = card.querySelector('.badge');
            const r = b.getBoundingClientRect();
            const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return {rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
                    hit: el ? (el.className && el.className.toString().slice(0, 40)) || el.tagName : null};
        }""")
        info["badge_visibility"] = badge_visible

        page.screenshot(path=os.path.join(OUT, f"{PREFIX}-{name}.png"))
        card.screenshot(path=os.path.join(OUT, f"{PREFIX}-{name}-card.png"))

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
            **info,
        }
        ctx.close()
    browser.close()

print(json.dumps(result, ensure_ascii=False, indent=1))
