import json, os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

URL = sys.argv[1]
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "live-ggoripin"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)

APP = "꼬리핀"
APP_ID = "6840921341"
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
        console_errors, page_errors, failed, bad_responses = [], [], [], []
        page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append(r.url + " :: " + str(r.failure)))
        page.on("response", lambda r: bad_responses.append(f"{r.status} {r.url}") if r.status >= 400 else None)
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

        info = page.evaluate("""(APP) => {
            const cards = Array.from(document.querySelectorAll('article.card'));
            const card = cards.find(c => c.querySelector('h3') && c.querySelector('h3').textContent.trim() === APP);
            const hero = Array.from(document.querySelectorAll('.stats div')).map(d => [d.querySelector('dt').textContent.trim(), d.querySelector('dd').textContent.trim()]);
            const note = Array.from(document.querySelectorAll('.note-list div')).map(d => [d.querySelector('dt').textContent.trim(), d.querySelector('dd').textContent.trim()]);
            const bands = cards.map(c => {
                const b = c.querySelector('.badge'); const s = c.querySelector('a.btn.store');
                return [c.querySelector('h3').textContent.trim(), b ? b.textContent.trim() : null, s ? s.getAttribute('href') : null];
            });
            if (!card) return {found: false, heroStats: hero, noteList: note, bands: bands};
            const badge = card.querySelector('.badge');
            const store = card.querySelector('a.btn.store');
            const r = store ? store.getBoundingClientRect() : null;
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
                cardButtons: Array.from(card.querySelectorAll('.actions > *')).map(el => el.tagName + ':' + (el.getAttribute('aria-label') || el.textContent.trim().slice(0, 20))),
                heroStats: hero,
                noteList: note,
                bands: bands,
            };
        }""", APP)

        card = page.locator("article.card", has=page.locator("h3", has_text=APP)).first

        # 1) hero shot (stats visible)
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(500)
        hero_path = os.path.join(OUT, f".{PREFIX}-{name}-hero.png")
        page.screenshot(path=hero_path)

        # 2) 꼬리핀 card shot
        card.scroll_into_view_if_needed()
        page.wait_for_timeout(600)
        page.evaluate("() => window.scrollBy(0, -60)")
        page.wait_for_timeout(400)
        shot_path = os.path.join(OUT, f"{PREFIX}-{name}.png")
        page.screenshot(path=shot_path)
        card_path = os.path.join(OUT, f"{PREFIX}-{name}-card.png")
        card.screenshot(path=card_path)

        badge_visible = page.evaluate("""(APP) => {
            const cards = Array.from(document.querySelectorAll('article.card'));
            const card = cards.find(c => c.querySelector('h3') && c.querySelector('h3').textContent.trim() === APP);
            const b = card.querySelector('.badge');
            const r = b.getBoundingClientRect();
            const el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return {rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
                    hit: el ? (el.className && el.className.toString().slice(0, 40)) || el.tagName : null};
        }""", APP)
        info["badge_visibility"] = badge_visible

        # 3) composite: hero stats + card in one file (named as the deliverable shot)
        hero_img = Image.open(hero_path)
        card_img = Image.open(card_path)
        hero_crop = hero_img.crop((0, 0, hero_img.width, min(hero_img.height, int(hero_img.height * 0.62))))
        gap = 12
        comp = Image.new("RGB", (max(hero_img.width, card_img.width), hero_crop.height + gap + card_img.height), (255, 255, 255))
        comp.paste(hero_crop.convert("RGB"), (0, 0))
        comp.paste(card_img.convert("RGB"), (0, hero_crop.height + gap))
        comp.save(os.path.join(OUT, f"{PREFIX}-{name}-stats-card.png"))
        os.remove(hero_path)

        result[name] = {
            "viewport": f"{w}x{h}",
            "status": resp.status if resp else None,
            "title": page.title(),
            "console_errors": console_errors,
            "page_errors": page_errors,
            "failed_requests": failed,
            "http_errors": bad_responses,
            "images_total": len(imgs),
            "images_broken": broken,
            "horizontal_overflow_px": overflow,
            **info,
        }
        ctx.close()
    browser.close()

print(json.dumps(result, ensure_ascii=False, indent=1))
