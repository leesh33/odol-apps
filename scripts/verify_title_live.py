"""오돌 앱스 타이틀 변경 라이브 검증 — 390x844 / 1280x800.

확인 항목: 콘솔 오류 0, 페이지 오류 0, 실패 요청 0, 4xx/5xx 응답 0,
가로 넘침 0px, title·og:title·og:site_name·헤더·푸터 브랜드가 '오돌 앱스'.
"""
import json
from playwright.sync_api import sync_playwright

URL = "https://odol-apps.vercel.app/"
OUT = "/workspace/browser"
VIEWPORTS = [
    ("m390", 390, 844, 2, True),
    ("d1280", 1280, 800, 1, False),
]
WANT = "오돌 앱스"

report = {}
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

        page.goto(URL, wait_until="load", timeout=60000)
        page.wait_for_timeout(800)
        page.evaluate("""async () => {
            window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 1500));
            window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 500));
        }""")

        imgs = page.evaluate("""() => Array.from(document.images).map(i => ({
            src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0}))""")
        broken = [i["src"] for i in imgs if not i["ok"]]
        meta = page.evaluate("""() => ({
            title: document.title,
            ogTitle: document.querySelector('meta[property="og:title"]')?.content || null,
            ogSite: document.querySelector('meta[property="og:site_name"]')?.content || null,
            brand: document.querySelector('.brand-name')?.textContent.trim() || null,
            foot: document.querySelector('.foot-brand')?.textContent.trim() || null,
            textContainsOld: document.body.innerText.includes('오돌 사이드 프로젝트'),
        })""")
        overflow = page.evaluate("""() => {
            const de = document.documentElement;
            const offenders = [];
            if (de.scrollWidth > de.clientWidth) {
                for (const el of document.querySelectorAll('body *')) {
                    const r = el.getBoundingClientRect();
                    if (r.right > de.clientWidth + 1) offenders.push(el.tagName + '.' + el.className + ' right=' + Math.round(r.right));
                    if (offenders.length > 5) break;
                }
            }
            return {scrollWidth: de.scrollWidth, clientWidth: de.clientWidth,
                    overflowPx: de.scrollWidth - de.clientWidth, offenders: offenders.slice(0, 5)};
        }""")

        shot = f"{OUT}/live-odol-apps-title-{name}.png"
        page.screenshot(path=shot, full_page=True)
        # 첫 화면(헤더·히어로)만 따로 한 장
        page.screenshot(path=f"{OUT}/live-odol-apps-title-{name}-top.png")

        report[name] = {
            "console_errors": console_errors,
            "page_errors": page_errors,
            "failed_requests": failed,
            "bad_responses": bad_responses,
            "images": f"{len(imgs) - len(broken)}/{len(imgs)} loaded",
            "broken_images": broken,
            "meta": meta,
            "overflow": overflow,
            "screenshot": shot,
        }
        ctx.close()
    browser.close()

print(json.dumps(report, ensure_ascii=False, indent=2))
ok = True
for name, r in report.items():
    checks = {
        "no_console_errors": not r["console_errors"],
        "no_page_errors": not r["page_errors"],
        "no_failed_requests": not r["failed_requests"],
        "no_bad_responses": not r["bad_responses"],
        "no_broken_images": not r["broken_images"],
        "no_horizontal_overflow": r["overflow"]["overflowPx"] <= 0,
        "title_ok": r["meta"]["title"] == WANT,
        "og_ok": r["meta"]["ogTitle"] == WANT and r["meta"]["ogSite"] == WANT,
        "brand_ok": r["meta"]["brand"] == WANT,
        "footer_ok": r["meta"]["foot"].endswith(WANT),
        "old_title_gone": r["meta"]["textContainsOld"] is False,
    }
    print(name, "PASS" if all(checks.values()) else "FAIL",
          {k: v for k, v in checks.items() if not v} or "")
    ok = ok and all(checks.values())
print("OVERALL", "PASS" if ok else "FAIL")
