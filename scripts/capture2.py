import os
from playwright.sync_api import sync_playwright

OUT = "/workspace/app-showcase-web/assets/shots"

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
    page = ctx.new_page()
    page.goto("https://ggoripin.vercel.app/places", wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(7000)
    page.screenshot(path=os.path.join(OUT, "ggoripin-places.png"))
    print("title:", page.title())

    # Reelspin detail: open the list layer for a richer shot
    page2 = ctx.new_page()
    page2.goto("https://reelpin.vercel.app", wait_until="domcontentloaded", timeout=45000)
    page2.wait_for_timeout(6000)
    try:
        page2.get_by_text("목록", exact=False).first.click(timeout=5000)
        page2.wait_for_timeout(2500)
    except Exception as e:
        print("list click skip:", str(e)[:120])
    page2.screenshot(path=os.path.join(OUT, "reelpin-list.png"))
    print("done")
    browser.close()
