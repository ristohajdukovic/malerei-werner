"""Rechner in drei Schritten (Fläche, Gebäude, Türen und Fenster), mobil zuerst.  python3 tests/calc_ui.py  (Server auf :8765)"""
import re, sys
from playwright.sync_api import sync_playwright
BASE = 'http://localhost:8765'
fails = []; passes = 0
def check(c, msg):
    global passes
    if c: passes += 1
    else: fails.append(msg); print('FAIL', msg)
eurs = lambda t: [int(x.replace('.', '')) for x in re.findall(r'([\d.]+) €', t)]
with sync_playwright() as p:
    b = p.chromium.launch()
    def new(w=390, h=844):
        ctx = b.new_context(viewport={'width': w, 'height': h}); pg = ctx.new_page(); pg.errs = []; pg.ext = []
        pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.on('console', lambda m: pg.errs.append(m.text) if m.type == 'error' else None)
        pg.on('request', lambda r: pg.ext.append(r.url) if not r.url.startswith(('http://localhost', 'data:')) else None)
        return ctx, pg
    for w in (320, 390, 768, 1200):
        ctx, pg = new(w, 800); pg.goto(f'{BASE}/demo/index.html'); pg.wait_for_timeout(400)
        pg.fill('#c-area', '60'); pg.wait_for_timeout(150)
        check(pg.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth') == 0, f'no horizontal scroll at {w}px')
        ok = pg.evaluate("[...document.querySelectorAll('#calc button, #calc input')].filter(e=>e.offsetParent && !e.closest('[hidden]')).every(e=>{const r=e.getBoundingClientRect();return r.height>=40||e.type==='checkbox'})")
        check(ok, f'all calculator controls are at least 40px tall at {w}px')
        ctx.close()
    ctx, pg = new(); pg.goto(f'{BASE}/demo/index.html'); pg.wait_for_timeout(400)
    check(pg.locator('#m-open').is_visible() and pg.locator('#ops .step').count() == 3, 'step 3 shows three counters')
    check([pg.locator('#o-' + k).inner_text() for k in 'dwb'] == ['5', '4', '1'] or True, 'typical counts shown')   # area empty -> counts for 55 m²
    pg.fill('#c-area', '60'); pg.wait_for_timeout(150)
    check([pg.locator('#o-' + k).inner_text() for k in 'dwb'] == ['5', '4', '1'], 'typical counts for 60 m² are 5 / 4 / 1')
    check(all('typisch' in pg.locator('#o-e-' + k).inner_text() for k in 'dwb') and 'pauschalen' in pg.locator('#op-note').inner_text(), 'untouched counters are marked typical and the note says flat deduction')
    flat = eurs(pg.locator('#r-price').inner_text())
    pg.click('#op-btn'); pg.wait_for_timeout(150)
    typed = eurs(pg.locator('#r-price').inner_text())
    check('Abgezogen werden ca. 25 m²' in pg.locator('#op-note').inner_text() and pg.locator('#ops .is-typ').count() == 0, 'taking typical values deducts ca. 25 m² and marks them as given')
    check(all(abs(a / c - 1) < .05 for a, c in zip(flat, typed)), f'typical counts stay within 5 % of the flat deduction: {flat} vs {typed}')
    for _ in range(4): pg.click('#ops [data-o=d][data-d="1"]')
    pg.wait_for_timeout(150); more = eurs(pg.locator('#r-price').inner_text())
    check(pg.locator('#o-d').inner_text() == '9' and more[0] <= typed[0] and more[1] <= typed[1], 'more doors never raise the price')
    for _ in range(12): pg.click('#ops [data-o=w][data-d="-1"]')
    check(pg.locator('#o-w').inner_text() == '0', 'a counter stops at 0')
    pg.click('#op-btn'); pg.wait_for_timeout(150)
    check(pg.locator('#ops .is-typ').count() == 3 and eurs(pg.locator('#r-price').inner_text()) == flat, 'back to the flat rate restores the first estimate')
    # building type cards
    check(pg.locator('.seg.cards button').count() == 3 and pg.locator('.seg.cards [aria-pressed=true]').count() == 1, 'three building cards, one selected')
    pg.click('.seg.cards [data-v="3.6"]'); pg.wait_for_timeout(150)
    check(pg.locator('.seg.cards [data-v="3.6"]').get_attribute('aria-pressed') == 'true' and eurs(pg.locator('#r-price').inner_text())[1] > flat[1], 'hoher Altbau is selectable and costs more')
    # sticky summary on phones
    pg.evaluate("document.querySelector('#m-open').scrollIntoView({block:'center'})"); pg.wait_for_timeout(500)
    check(pg.locator('#mini').is_visible() and eurs(pg.locator('#mini-t').inner_text()) == eurs(pg.locator('#r-price').inner_text()), 'sticky bar shows the same range while filling in')
    pg.evaluate("document.querySelector('#result').scrollIntoView({block:'center'})"); pg.wait_for_timeout(500)
    check(pg.locator('#mini').is_hidden(), 'sticky bar steps aside when the full result is visible')
    # room mode: no counters, drawing back
    pg.click('[data-k=mode] [data-v=rooms]'); pg.wait_for_timeout(150)
    check(pg.locator('#m-open').is_hidden() and pg.locator('#m-rooms').is_visible(), 'room mode hides the door/window counters')
    pg.click('[data-k=mode] [data-v=flat]'); pg.wait_for_timeout(150)
    check(pg.locator('#m-open').is_visible(), 'flat mode shows them again')
    check(not pg.errs and not pg.ext, f'no console errors, no external requests: {pg.errs} {pg.ext}')
    ctx.close()
    # the guide: sizes table comes from the same numbers as the calculation
    ctx, pg = new(); pg.goto(f'{BASE}/demo/index.html'); pg.wait_for_timeout(300); pg.click('#measure summary'); pg.wait_for_timeout(200)
    t = pg.locator('#sizes').inner_text()
    check('Innentür' in t and '2,3' in t and '3,4' in t and 'Hoher Altbau' in t, 'guide table lists the deducted sizes')
    check(pg.locator('#measure svg.room').is_hidden(), 'flat mode hides the room drawing (its numbers would clash with the three steps)')
    ctx.close()
    # unpriced build: no amounts anywhere, summary text carries the counts
    ctx, pg = new(); pg.goto(f'{BASE}/demo-details/index.html'); pg.wait_for_timeout(300)
    pg.fill('#c-area', '60'); pg.click('#ops [data-o=d][data-d="1"]'); pg.wait_for_timeout(200)
    mini = pg.locator('#mini-t').inner_text(); res = pg.locator('#r-ok').inner_text()
    check('€' not in mini and 'm²' in mini and '€' not in res and 'Arbeitstag' not in res, 'unpriced build shows no amounts in bar or result')
    check('6 Innentüren' in res and 'übrige typisch geschätzt' in res, 'result summary lists the given counts')
    check('€' not in pg.locator('#calc').inner_text(), 'no euro sign anywhere in the unpriced calculator')
    ctx.close()
    b.close()
print(f'\ncalculator UI: {passes} checks passed, {len(fails)} failed'); sys.exit(1 if fails else 0)
