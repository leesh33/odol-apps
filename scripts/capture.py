import json, os, sys
from playwright.sync_api import sync_playwright

OUT = "/workspace/app-showcase-web/assets/shots"
os.makedirs(OUT, exist_ok=True)

TARGETS = [
    ("life-turn", "https://life-turn-sim.vercel.app", 4.0),
    ("samguk", "https://dotsamguk.vercel.app", 6.0),
    ("reelpin", "https://reelpin.vercel.app", 7.0),
    ("deoco", "https://deoco.vercel.app", 4.0),
    ("takeone", "https://shorts-studio-navy.vercel.app", 4.0),
    ("ggoripin", "https://ggoripin.vercel.app", 6.0),
    ("sokboine", "https://sokboyne.vercel.app", 5.0),
]

report = {}
with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
        locale="ko-KR",
        timezone_id="Asia/Seoul",
        geolocation={"latitude": 37.5665, "longitude": 126.9780},
        permissions=["geolocation"],
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1",
    )
    for slug, url, wait in TARGETS:
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(int(wait * 1000))
            path = os.path.join(OUT, slug + ".png")
            page.screenshot(path=path)
            report[slug] = {"url": url, "title": page.title(), "ok": True, "errors": errors[:5]}
        except Exception as e:
            report[slug] = {"url": url, "ok": False, "error": str(e), "errors": errors[:5]}
        page.close()
    browser.close()

print(json.dumps(report, ensure_ascii=False, indent=1))
