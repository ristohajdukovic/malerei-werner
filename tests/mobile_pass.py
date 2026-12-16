"""Mobile-first pass: calm header, one primary action, swipeable before/after, lean calculator.
python3 tests/mobile_pass.py   (needs dist/ served on :8765)"""
from playwright.sync_api import sync_playwright
B = 'http://localhost:8765'
fails = []; passes = 0
def check(c, m):
    global passes
    if c: passes += 1
    else: fails.append(m); print('FAIL', m)

PAGES = {'demo': ['index.html', 'start.html', 'maler-wien-1160-ottakring.html', 'projekt-wohnung-ottakring.html'],
         'demo-details': ['index.html', 'start.html']}
with sync_playwright() as p:
    br = p.chromium.launch()
    def new(path, w=390, h=844):
        ctx = br.new_context(viewport={'width': w, 'height': h}, has_touch=w < 720, is_mobile=w < 720)
        pg = ctx.new_page(); pg.errs = []
        pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        pg.on('console', lambda m: pg.errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'{B}/{path}'); pg.wait_for_timeout(350); return pg
    vis = lambda pg, sel: pg.locator(sel).evaluate_all("els => els.filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 2 && r.height > 2 && s.visibility !== 'hidden' && s.display !== 'none'; }).length")

    for site, pages in PAGES.items():
        for page in pages:
            for w in (320, 390):
                pg = new(f'{site}/{page}', w)
                check(pg.evaluate("document.documentElement.scrollWidth") <= w, f'{site}/{page} @{w}: no horizontal scroll')
                check(pg.locator('.top .call').count() == 0, f'{site}/{page}: no phone icon in the header')
                pg.ctx = None; pg.context.close()

    # header: logo and menu only on a phone, brand text kept for screen readers
    pg = new('demo/index.html')
    check(pg.evaluate("(() => { const s = document.querySelector('.top .brand > span'); const r = s.getBoundingClientRect(); return r.width <= 2 && r.height <= 2; })()"), 'phone header: brand text is not visible')
    check(vis(pg, '.top .brand img, .top .brand svg') >= 1, 'phone header: logo visible')
    check('Werner' in pg.locator('.top .brand').inner_text(), 'brand name still readable by assistive tech')
    # one primary action in the hero, phone as a text line
    check(vis(pg, '.hero .btn') == 1, 'hero: exactly one button')
    check(vis(pg, '.hero .callline') == 1 and '650' in pg.locator('.hero .callline').inner_text(), 'hero: the phone number sits under the button')
    check(pg.locator('.hero .btn').evaluate("e => !e.classList.contains('ghost')"), 'hero button is the primary style')
    check(vis(pg, '.mnav .btn') <= 1, 'mobile menu: at most one button')
    pg.click('.burger'); pg.wait_for_timeout(300)
    check(vis(pg, '.mnav .btn') == 1, 'menu open: one button only')
    pg.click('.burger'); pg.wait_for_timeout(200)
    # tags are gone
    check(pg.locator('.chips').count() == 0 or vis(pg, '.chips') == 0, 'no tag chips under the services')
    # carousel
    box = pg.locator('#projekt .pps').first
    box.scroll_into_view_if_needed()
    n = box.evaluate("e => e.children.length")
    check(n == 3, 'three before/during/after cards')
    check(box.evaluate("e => getComputedStyle(e).scrollSnapType") .startswith('x'), 'carousel snaps horizontally')
    w0 = pg.evaluate("document.querySelector('#projekt .pps .pp').getBoundingClientRect().width")
    check(300 <= w0 <= 360, f'one card dominates the screen (width {w0:.0f})')
    check(box.evaluate("e => e.scrollWidth > e.clientWidth + 100"), 'more cards wait to the right')
    d0 = pg.locator('.pps-dots i.on').evaluate_all("e => e.map(x => [...x.parentNode.children].indexOf(x))")
    box.evaluate("e => e.scrollTo({left: e.children[1].offsetLeft - e.children[0].offsetLeft, behavior: 'instant'})"); pg.wait_for_timeout(350)
    d1 = pg.locator('.pps-dots i.on').evaluate_all("e => e.map(x => [...x.parentNode.children].indexOf(x))")
    box.evaluate("e => e.scrollTo({left: e.scrollWidth, behavior: 'instant'})"); pg.wait_for_timeout(350)
    d2 = pg.locator('.pps-dots i.on').evaluate_all("e => e.map(x => [...x.parentNode.children].indexOf(x))")
    check(d0[:1] == [0] and d1[:1] == [1] and d2[:1] == [2], f'dots follow the swipe {d0} {d1} {d2}')
    check(box.get_attribute('tabindex') == '0', 'carousel is keyboard-focusable')
    # lean calculator on a phone
    pg.evaluate("document.getElementById('preise').scrollIntoView()"); pg.wait_for_timeout(200)
    check(vis(pg, '#preise .head2 .lead') == 0 and vis(pg, '#preise .badge') == 0, 'calculator: no intro text or badge on a phone')
    check(vis(pg, '.cs-h .small') == 0 and vis(pg, '#c-ex') == 0, 'calculator: no step hints or example box')
    check(pg.evaluate("document.getElementById('c-rest').open") is False, 'calculator: optional details start closed')
    check(vis(pg, '.note.short') == 1 and pg.evaluate("document.querySelector('.basis').open") is False, 'calculator: one short disclaimer, method note collapsed')
    pg.fill('#c-area', '55'); pg.click('[data-k=h] [data-v="3.2"]'); pg.wait_for_timeout(300)
    check(pg.locator('#r-ok').is_visible() and '€' in pg.locator('#r-price').inner_text(), 'calculator still works with the lean layout')
    check(pg.evaluate("document.documentElement.scrollWidth") <= 390, 'calculator result: no horizontal scroll')
    check(not pg.errs, f'no console errors {pg.errs}')
    h = pg.evaluate("document.documentElement.scrollHeight")
    pg.context.close()
    pg = new('demo/index.html'); h = pg.evaluate("document.documentElement.scrollHeight")
    check(h < 8800, f'page is much shorter on a phone ({h}px)'); pg.context.close()

    # tap targets in the new elements
    pg = new('demo/index.html')
    small = pg.evaluate("""() => [...document.querySelectorAll('.hero .btn, .hero .callline, .burger, .c-rest > summary, .basis > summary')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).map(e => e.className)""")
    check(not small, f'tap targets at least 44px high: {small}'); pg.context.close()

    # every district page: big number sits inside the painted wall, nothing overflows
    import glob, os
    dpages = sorted(os.path.basename(f) for f in glob.glob('dist/demo/maler-wien-1*.html'))
    for w in (320, 390):
        ctx = br.new_context(viewport={'width': w, 'height': 800}, is_mobile=True, has_touch=True, reduced_motion='reduce'); pg = ctx.new_page()
        for f in dpages:
            pg.goto(f'{B}/demo/{f}'); pg.wait_for_timeout(120)
            r = pg.evaluate("""() => { const W = innerWidth, wl = document.querySelector('.wall'), n = wl.querySelector('.num'), a = n.getBoundingClientRect(), b = wl.getBoundingClientRect(), sm = n.querySelector('small').getBoundingClientRect();
              const over = [...document.querySelectorAll('main *')].filter(e => { if (e.closest('.mq-track,.pps')) return false; const r = e.getBoundingClientRect(); return r.width && (r.right > W + 0.5 || r.left < -0.5); }).length;
              return { sw: document.documentElement.scrollWidth, over, inside: a.top >= b.top && sm.bottom <= b.bottom + 1 && a.left >= b.left - 1 && a.right <= b.right + 1, big: a.width > 150 }; }""")
            check(r['sw'] <= w and r['over'] == 0 and r['inside'] and r['big'], f'{f} @{w}: district number inside the wall, no overflow {r}')
        ctx.close()
    # desktop keeps its layout
    pg = new('demo/index.html', 1280, 900)
    check(pg.locator('.top .brand > span').evaluate("e => e.getBoundingClientRect().width > 40"), 'desktop: brand name visible')
    check(vis(pg, '.top .nav a') >= 3 and vis(pg, '.burger') == 0, 'desktop: nav links, no burger')
    check(vis(pg, '.top .btn') <= 1, 'desktop header: at most one button')
    check(vis(pg, '.hero .btn') == 1, 'desktop hero: exactly one button')
    cols = pg.evaluate("[...document.querySelectorAll('#projekt .pps .pp')].map(e => Math.round(e.getBoundingClientRect().top))")
    check(len(set(cols)) == 1, f'desktop: three cards side by side {cols}')
    check(vis(pg, '.pps-dots') == 0, 'desktop: no dots')
    check(pg.evaluate("document.documentElement.scrollWidth") <= 1280, 'desktop: no horizontal scroll')
    pg.context.close(); br.close()
print(f'\nmobile pass: {passes} checks passed, {len(fails)} failed')
raise SystemExit(1 if fails else 0)
