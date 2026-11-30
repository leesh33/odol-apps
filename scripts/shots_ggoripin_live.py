import os, sys
from playwright.sync_api import sync_playwright
from PIL import Image

URL = sys.argv[1] if len(sys.argv) > 1 else "https://odol-apps.vercel.app/"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)
APP = "꼬리핀"


def stitch(parts, out_path):
    w = max(p.width for p in parts)
    gap = 14
    h = sum(p.height for p in parts) + gap * (len(parts) - 1)
    canvas = Image.new("RGB", (w, h), (240, 240, 238))
    y = 0
    for p in parts:
        canvas.paste(p.convert("RGB"), (0, y))
        y += p.height + gap
    canvas.save(out_path)


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])

    # ---- mobile 390x844 @2x ----
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.goto(URL, wait_until="load", timeout=60000)
    page.wait_for_timeout(1200)
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(400)
    stats_bottom = page.evaluate("() => document.querySelector('.stats').getBoundingClientRect().bottom + window.scrollY")
    hero_png = os.path.join(OUT, ".ggoripin-m-hero.png")
    page.screenshot(path=hero_png)
    m_card = os.path.join(OUT, "live-ggoripin-m390-card.png")
    page.locator("article.card", has=page.locator("h3", has_text=APP)).first.screenshot(path=m_card)
    m_view = os.path.join(OUT, "live-ggoripin-m390-viewport.png")
    page.locator("article.card", has=page.locator("h3", has_text=APP)).first.scroll_into_view_if_needed()
    page.wait_for_timeout(600)
    page.screenshot(path=m_view)
    ctx.close()

    # ---- desktop 1280x800 ----
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.goto(URL, wait_until="load", timeout=60000)
    page.wait_for_timeout(1200)
    page.evaluate("""() => {
        const s = document.querySelector('.stats').getBoundingClientRect();
        window.scrollTo(0, window.scrollY + s.bottom - window.innerHeight + 120);
    }""")
    page.wait_for_timeout(600)
    d_hero_png = os.path.join(OUT, ".ggoripin-d-hero.png")
    page.screenshot(path=d_hero_png)
    band = page.evaluate("""() => {
        const r = document.querySelector('.stats').getBoundingClientRect();
        return [r.top, r.bottom, window.innerHeight];
    }""")
    page.locator("article.card", has=page.locator("h3", has_text=APP)).first.scroll_into_view_if_needed()
    page.wait_for_timeout(700)
    page.evaluate("() => window.scrollBy(0, -70)")
    page.wait_for_timeout(400)
    d_view = os.path.join(OUT, "live-ggoripin-d1280-viewport.png")
    page.screenshot(path=d_view)
    ctx.close()
    browser.close()

# ---- mobile composite: hero down to stats bottom + card ----
hero = Image.open(hero_png)
cut = int(stats_bottom * 2) + 24
hero_crop = hero.crop((0, 0, hero.width, min(cut, hero.height)))
card = Image.open(m_card)
stitch([hero_crop, card], os.path.join(OUT, "live-ggoripin-m390.png"))
os.remove(hero_png)
os.remove(m_card)

# ---- desktop composite: band around stats + viewport with card ----
dh = Image.open(d_hero_png)
top, bottom, vh = band
crop_top = max(0, int(top) - 90)
crop_bottom = min(dh.height, int(bottom) + 40)
band_crop = dh.crop((0, crop_top, dh.width, crop_bottom))
dview = Image.open(d_view)
stitch([band_crop, dview], os.path.join(OUT, "live-ggoripin-d1280.png"))
os.remove(d_hero_png)
os.remove(d_view)

for f in ("live-ggoripin-m390.png", "live-ggoripin-d1280.png", "live-ggoripin-m390-viewport.png"):
    im = Image.open(os.path.join(OUT, f))
    print(f, im.size)
