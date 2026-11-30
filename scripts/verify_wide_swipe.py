import json, os, sys, time
from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://odol-apps.vercel.app/"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "live"
OUT = "/workspace/browser"
os.makedirs(OUT, exist_ok=True)

res = {}


def rect(pg, sel):
    return pg.evaluate(
        "(sel) => { const r = document.querySelector(sel).getBoundingClientRect();"
        " return [r.x, r.y, r.width, r.height]; }", sel)


def swipe(cdp, x0, y0, dx, dy=0.0, steps=12, hold=0.012):
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for k in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {
            "type": "touchMove",
            "touchPoints": [{"x": x0 + dx * k / steps, "y": y0 + dy * k / steps}],
        })
        time.sleep(hold)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def tap(cdp, x, y):
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    time.sleep(0.05)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})


def rail_state(pg):
    return pg.evaluate("""() => {
        const s = document.querySelector('.stage'); const rail = s.querySelector('.rail');
        const vis = s.closest('.visual');
        return {scroll: Math.round(rail.scrollLeft),
                active: Array.from(vis.querySelectorAll('.dot')).findIndex(d => d.classList.contains('is-active'))};
    }""")


def lb_state(pg):
    return pg.evaluate("""() => {
        const d = document.getElementById('lightbox');
        const prev = d.querySelector('[data-lbprev]'), next = d.querySelector('[data-lbnext]');
        const dots = d.querySelectorAll('#lbDots .dot');
        return {open: d.open, name: document.getElementById('lbName').textContent,
                count: document.getElementById('lbCount').textContent,
                hidden_prev: prev.hidden, hidden_next: next.hidden,
                dots: dots.length,
                active_dot: Array.from(dots).findIndex(x => x.classList.contains('is-active'))};
    }""")


def collect(pg, cerr, perr, failed, resp):
    imgs = pg.evaluate("""() => Array.from(document.images).map(i => ({src: i.currentSrc || i.src, ok: i.complete && i.naturalWidth > 0}))""")
    return {
        "status": resp.status if resp else None,
        "console_errors": cerr, "page_errors": perr, "failed_requests": failed,
        "images_total": len(imgs),
        "images_broken": [i["src"] for i in imgs if not i["ok"]],
        "horizontal_overflow_px": pg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth"),
        "out_of_viewport": pg.evaluate("""() => Array.from(document.querySelectorAll('body *')).filter(el => {
            const r = el.getBoundingClientRect();
            return r.width > 0 && (r.right > window.innerWidth + 1 || r.left < -1);
        }).map(el => el.tagName + '.' + String(el.className).slice(0, 30)).slice(0, 6)"""),
    }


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
        pg.add_style_tag(content="html { scroll-behavior: auto !important; }")
        pg.wait_for_timeout(1200)
        pg.evaluate("""async () => { window.scrollTo(0, document.body.scrollHeight);
            await new Promise(r => setTimeout(r, 1000)); window.scrollTo(0, 0);
            await new Promise(r => setTimeout(r, 300)); }""")
        pg.evaluate("() => document.getElementById('apps').scrollIntoView()")
        pg.wait_for_timeout(800)

        geo = pg.evaluate("""() => {
            const card = document.querySelector('.card');
            const vis = card.querySelector('.visual');
            const stage = vis.querySelector('.stage');
            const rail = stage.querySelector('.rail');
            const phone = rail.querySelector('.phone');
            const c = card.getBoundingClientRect(), v = vis.getBoundingClientRect(),
                  s = stage.getBoundingClientRect(), r = rail.getBoundingClientRect(),
                  ph = phone.getBoundingClientRect();
            return {
              card: [Math.round(c.x), Math.round(c.y), Math.round(c.width), Math.round(c.height)],
              visual: [Math.round(v.x), Math.round(v.y), Math.round(v.width), Math.round(v.height)],
              stage: [Math.round(s.x), Math.round(s.y), Math.round(s.width), Math.round(s.height)],
              rail: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
              phone: [Math.round(ph.x), Math.round(ph.y), Math.round(ph.width), Math.round(ph.height)],
              slides: rail.querySelectorAll('.slide').length,
              dots: vis.querySelectorAll('.dot').length,
              card_heights: Array.from(document.querySelectorAll('.card')).map(x => Math.round(x.getBoundingClientRect().height)),
              stage_share_of_visual: +(s.width / v.width).toFixed(3),
            };
        }""")

        cdp = ctx.new_cdp_session(pg)
        swipe_test = {}
        lb_swipe_test = {}

        if mob:
            # --- 실제 터치로 카드 여백에서 스와이프
            s = rect(pg, ".stage")
            x0, y0 = s[0] + 10, s[1] + s[3] / 2
            before = rail_state(pg)
            swipe(cdp, x0, y0, -round(s[2] * 0.72))
            pg.wait_for_timeout(1200)
            left = rail_state(pg)
            tap_lb_hit = pg.evaluate("""([x,y]) => { const el = document.elementFromPoint(x,y); return el ? el.tagName : null; }""", [x0, y0])

            s2 = rect(pg, ".stage")
            x1 = s2[0] + s2[2] - 10
            swipe(cdp, x1, y0, round(s2[2] * 0.72))
            pg.wait_for_timeout(1200)
            right = rail_state(pg)
            # 세로 스와이프는 페이지 스크롤로 넘어가야 한다(미리보기 영역이 페이지 스크롤을 막지 않는지)
            sy_before = pg.evaluate("() => Math.round(window.scrollY)")
            s4 = rect(pg, ".stage")
            swipe(cdp, s4[0] + s4[2] / 2, s4[1] + s4[3] - 30, 0, dy=-220)
            pg.wait_for_timeout(900)
            sy_after = pg.evaluate("() => Math.round(window.scrollY)")
            rail_after_vertical = rail_state(pg)

            # 폰 가운데를 탭해도 열리는지
            s5 = rect(pg, ".stage")
            ph = pg.evaluate("() => { const r = document.querySelector('.stage .phone').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }")
            tap(cdp, ph[0] + ph[2] / 2, ph[1] + ph[3] / 2)
            pg.wait_for_timeout(600)
            lb_by_phone_tap = lb_state(pg)
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(400)

            swipe_test = {"before": before, "after_swipe_from_left_margin": left,
                          "after_swipe_from_right_margin": right,
                          "touch_point_hits": tap_lb_hit,
                          "stage_rect": [round(v) for v in s],
                          "vertical_swipe": {"scrollY_before": sy_before, "scrollY_after": sy_after,
                                             "rail_index_after": rail_after_vertical},
                          "open_by_phone_tap": lb_by_phone_tap}

            # --- 라이트박스: 여백 탭으로 열기
            s3 = rect(pg, ".stage")
            tap(cdp, s3[0] + 10, s3[1] + s3[3] / 2)
            pg.wait_for_timeout(600)
            lb_open = lb_state(pg)
            pg.screenshot(path=os.path.join(OUT, "%s-lightbox-open-%s.png" % (PREFIX, name)))
            lv = rect(pg, "#lbView")
            swipe(cdp, lv[0] + lv[2] / 2 + 40, lv[1] + lv[3] / 2, -150)
            pg.wait_for_timeout(500)
            lb_swipe = lb_state(pg)
            swipe(cdp, lv[0] + lv[2] / 2 - 40, lv[1] + lv[3] / 2, 150)
            pg.wait_for_timeout(500)
            lb_swipe_back = lb_state(pg)
        else:
            s = rect(pg, ".stage")
            x0, y0 = s[0] + 10, s[1] + s[3] / 2
            pg.mouse.click(x0, y0)
            pg.wait_for_timeout(600)
            lb_open = lb_state(pg)
            pg.screenshot(path=os.path.join(OUT, "%s-lightbox-open-%s.png" % (PREFIX, name)))
            swipe_test = {"note": "터치 스와이프는 별도 터치 컨텍스트에서 검증", "stage_rect": [round(v) for v in s]}
            lb_swipe = lb_swipe_back = {}

        # 라이트박스 화살표·키보드
        pg.click("#lightbox [data-lbnext]")
        pg.wait_for_timeout(350)
        lb_next = lb_state(pg)
        pg.click("#lightbox [data-lbprev]")
        pg.wait_for_timeout(350)
        lb_prev = lb_state(pg)
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(300)
        lb_key = lb_state(pg)
        pg.screenshot(path=os.path.join(OUT, "%s-lightbox-next-%s.png" % (PREFIX, name)))
        pg.click("#lightbox [data-close]")
        pg.wait_for_timeout(400)
        lb_closed = pg.evaluate("() => !document.getElementById('lightbox').open")

        card_nav = None
        if not mob:
            pg.hover(".card .stage")
            pg.wait_for_timeout(350)
            card_nav = {"hover_prev_visible": pg.evaluate("() => { const n = document.querySelector('.stage .nav.prev'); return getComputedStyle(n).opacity; }")}
            pg.click(".card .stage .nav.next")
            pg.wait_for_timeout(800)
            card_nav["after_next"] = rail_state(pg)
            pg.screenshot(path=os.path.join(OUT, "%s-card1-hover-%s.png" % (PREFIX, name)))
            pg.click(".card .stage .nav.prev")
            pg.wait_for_timeout(800)
            card_nav["after_prev"] = rail_state(pg)
            vis = rect(pg, ".visual")
            pg.mouse.click(vis[0] + 12, vis[1] + vis[3] / 2)  # 왼쪽 여백 클릭으로도 현재 화면이 열리는지
            pg.wait_for_timeout(500)
            card_nav["open_by_margin_click"] = lb_state(pg)["open"]
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(300)

        # 카드 크롭 + 섹션 스크린샷(두 번째 화면으로 넘긴 상태)
        pg.evaluate("() => window.scrollTo(0, 0)")
        pg.wait_for_timeout(250)
        pg.click(".card .dots .dot:nth-child(2)")
        pg.wait_for_timeout(900)
        shot_state = pg.evaluate("""() => { const s = document.querySelector('.stage'); const v = s.closest('.visual');
            return {scroll: Math.round(s.querySelector('.rail').scrollLeft),
                    active: Array.from(v.querySelectorAll('.dot')).findIndex(d => d.classList.contains('is-active'))}; }""")
        pg.evaluate("""() => { const c = document.querySelector('.card');
            const top = c.getBoundingClientRect().top + window.scrollY;
            const f = document.querySelector('.filters');
            const extra = getComputedStyle(f).position === 'sticky'
                ? f.getBoundingClientRect().bottom
                : document.querySelector('.site-header').getBoundingClientRect().bottom;
            window.scrollTo(0, Math.max(0, top - extra - 20)); }""")
        pg.wait_for_timeout(400)
        for _ in range(3):
            fixed = pg.evaluate("""() => { const c = document.querySelector('.card').getBoundingClientRect();
                const f = document.querySelector('.filters');
                const need = (getComputedStyle(f).position === 'sticky'
                    ? f.getBoundingClientRect().bottom
                    : document.querySelector('.site-header').getBoundingClientRect().bottom) + 20;
                if (Math.abs(c.top - need) > 2) { window.scrollBy(0, c.top - need); return false; }
                return true; }""")
            pg.wait_for_timeout(250)
            if fixed:
                break
        print(name, "SHOT", shot_state, pg.evaluate("() => Math.round(window.scrollY)"),
              "card_top", pg.evaluate("() => Math.round(document.querySelector('.card').getBoundingClientRect().top)"), flush=True)
        pg.screenshot(path=os.path.join(OUT, "%s-wide-swipe-%s.png" % (PREFIX, name)))
        pg.query_selector(".card").screenshot(path=os.path.join(OUT, "%s-wide-card-%s.png" % (PREFIX, name)))

        out = collect(pg, cerr, perr, failed, resp)
        out.update({"geometry": geo, "swipe": swipe_test,
                    "lightbox_open": lb_open, "lightbox_swipe": lb_swipe,
                    "lightbox_swipe_back": lb_swipe_back,
                    "lightbox_after_next": lb_next, "lightbox_after_prev": lb_prev,
                    "lightbox_after_key": lb_key, "lightbox_closed": lb_closed,
                    "card_nav": card_nav})
        res[name] = out
        ctx.close()

        # 데스크톱은 터치 컨텍스트를 따로 열어 여백 스와이프를 실제로 확인
        if not mob:
            tctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                 is_mobile=False, has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
            tpg = tctx.new_page()
            tcerr, tperr, tfailed = [], [], []
            tpg.on("console", lambda m: tcerr.append(m.text) if m.type == "error" else None)
            tpg.on("pageerror", lambda e: tperr.append(str(e)))
            tpg.on("requestfailed", lambda r: tfailed.append(r.url + " :: " + str(r.failure)))
            tresp = tpg.goto(URL, wait_until="load", timeout=60000)
            tpg.add_style_tag(content="html { scroll-behavior: auto !important; }")
            tpg.wait_for_timeout(1000)
            tpg.evaluate("() => document.getElementById('apps').scrollIntoView()")
            tpg.wait_for_timeout(700)
            tcdp = tctx.new_cdp_session(tpg)
            s = rect(tpg, ".stage")
            x0, y0 = s[0] + 10, s[1] + s[3] / 2
            before = rail_state(tpg)
            swipe(tcdp, x0, y0, -round(s[2] * 0.72))
            tpg.wait_for_timeout(1200)
            left = rail_state(tpg)
            s2 = rect(tpg, ".stage")
            swipe(tcdp, s2[0] + s2[2] - 10, y0, round(s2[2] * 0.72))
            tpg.wait_for_timeout(1200)
            right = rail_state(tpg)
            tap(tcdp, x0, y0)
            tpg.wait_for_timeout(700)
            tlb = lb_state(tpg)
            lv = rect(tpg, "#lbView")
            swipe(tcdp, lv[0] + lv[2] / 2 + 40, lv[1] + lv[3] / 2, -150)
            tpg.wait_for_timeout(500)
            tlb_swipe = lb_state(tpg)
            res["d1280_touch"] = {
                "status": tresp.status if tresp else None,
                "before": before, "after_swipe_from_left_margin": left,
                "after_swipe_from_right_margin": right,
                "lightbox_open": tlb, "lightbox_swipe": tlb_swipe,
                "console_errors": tcerr, "page_errors": tperr, "failed_requests": tfailed,
                "horizontal_overflow_px": tpg.evaluate("() => document.documentElement.scrollWidth - window.innerWidth"),
            }
            tctx.close()
    b.close()

print(json.dumps(res, ensure_ascii=False, indent=1))
