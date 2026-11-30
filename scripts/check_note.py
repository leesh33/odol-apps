import json, sys
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://odol-apps.vercel.app/"
out = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    for name, w, h in (("m390", 390, 844), ("d1280", 1280, 800)):
        ctx = b.new_context(viewport={"width": w, "height": h}, locale="ko-KR")
        page = ctx.new_page()
        errs, failed = [], []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.on("requestfailed", lambda r: failed.append(r.url))
        resp = page.goto(URL, wait_until="load", timeout=60000)
        page.wait_for_timeout(1500)
        note = page.evaluate("""() => {
            const n = document.getElementById('statusNote');
            const r = n.getBoundingClientRect();
            return {hidden: n.hidden, visibleText: n.innerText.trim(), h: Math.round(r.height),
                    hasLead: !!n.querySelector('.note-lead'), hasFoot: !!n.querySelector('.note-foot'),
                    hasEyebrow: !!n.querySelector('.note-eyebrow'), title: n.querySelector('h3')?.innerText,
                    rows: Array.from(n.querySelectorAll('dt')).map(d => d.innerText + ' ' + d.nextElementSibling.innerText)};
        }""")
        page.click('button[data-filter="game"]')
        page.wait_for_timeout(300)
        hidden_on_filter = page.evaluate("() => document.getElementById('statusNote').hidden")
        page.click('button[data-filter="all"]')
        page.wait_for_timeout(300)
        shown_again = page.evaluate("() => !document.getElementById('statusNote').hidden")
        overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
        out[name] = {"status": resp.status if resp else None, "note": note,
                     "hidden_on_filter": hidden_on_filter, "shown_again": shown_again,
                     "overflow_px": overflow, "console_errors": errs, "failed_requests": failed,
                     "title": page.title()}
        ctx.close()
    b.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
