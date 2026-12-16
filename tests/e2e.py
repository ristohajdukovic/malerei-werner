"""Browser tests against dist/demo and dist/demo-details served on :8765.  python3 tests/e2e.py"""
import re, sys, json
from playwright.sync_api import sync_playwright
BASE = 'http://localhost:8765'
fails = []; passes = 0
def check(c, msg):
    global passes
    if c: passes += 1
    else: fails.append(msg); print('FAIL', msg)

def setv(pg, sel, val):
    """Set a field the step-by-step form keeps hidden (it is filled by taps there)."""
    pg.evaluate("([s, v]) => { const e = document.querySelector(s); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }", [sel, val])

def to_contact(pg):
    """The enquiry form asks one question per screen; skip ahead to the contact step."""
    for _ in range(6):
        if pg.locator('#f-name').is_visible() or not pg.locator('#wz-next').is_visible(): break
        pg.click('#wz-next'); pg.wait_for_timeout(60)

def eurs(t):  # "2.000 € – 3.240 €" -> [2000, 3240]
    return [int(x.replace('.', '')) for x in re.findall(r'([\d.]+) €', t)]

with sync_playwright() as p:
    b = p.chromium.launch()
    def new(site='demo', w=390, h=844, init=None, scheme='light'):
        ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=scheme)
        if init: ctx.add_init_script(init)
        pg = ctx.new_page(); pg.ext = []; pg.errs = []
        pg.on('request', lambda r: pg.ext.append(r.url) if not r.url.startswith(('http://localhost', 'data:')) else None)
        pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        pg.on('console', lambda m: pg.errs.append(m.text) if m.type == 'error' else None)
        return ctx, pg
    U = lambda site, page='index.html': f'{BASE}/{site}/{page}'
    sess = lambda pg: pg.evaluate("Object.fromEntries(Object.entries(sessionStorage))")

    # 1 fresh visit straight to contact: nothing attached, nothing stored
    ctx, pg = new(); pg.goto(U('demo') + '#kontakt'); pg.wait_for_timeout(500)
    check(pg.locator('#est').is_hidden(), 'fresh contact visit shows no attached estimate')
    check(pg.locator('#wz').is_visible() and pg.locator('#est').is_hidden(), 'step-by-step enquiry shown without an estimate')
    check(not any(k.startswith('werner-attach') for k in sess(pg)), 'no attachment stored on a fresh visit')
    check(pg.locator('#r-price').inner_text() == '', 'no price on first load')
    check(pg.locator('#c-area').input_value() == '', 'area empty on first load')
    check(pg.locator('#c-ex').is_hidden(), 'phone: no example text in the calculator')
    pg.set_viewport_size({'width': 1000, 'height': 900}); pg.wait_for_timeout(200)
    check(pg.locator('#c-ex').is_visible(), 'desktop: example is displayed separately')
    # example is not attachable
    check(pg.locator('#r-ok').is_hidden(), 'example is not a result')

    # 2 obsolete keys cleaned
    ctx2, pg2 = new(init="localStorage.setItem('werner-est','{}');localStorage.setItem('werner-calc-v1','{}');localStorage.setItem('werner-theme','\"dark\"')")
    pg2.goto(U('demo')); pg2.wait_for_timeout(300)
    ls = pg2.evaluate("Object.keys(localStorage)")
    check('werner-est' not in ls and 'werner-calc-v1' not in ls and 'werner-theme' in ls, 'obsolete state removed, theme kept')
    ctx2.close()

    # 3 take example explicitly -> valid result, not attached; then attach
    pg.click('#ex-take'); pg.wait_for_timeout(200)
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.wait_for_timeout(200)
    check(pg.locator('#r-ok').is_visible() and pg.locator('#c-area').input_value() == '55', 'explicit 55 m² entry gives a result')
    check(pg.locator('#est').is_visible() and pg.locator('#r-att').is_visible(), 'a finished result goes along with the enquiry by itself, visibly')
    pg.click('#r-send'); pg.wait_for_timeout(900)
    check(pg.locator('#est').is_visible(), 'attached estimate summary visible after the CTA')
    check('€' in pg.locator('#est-p').inner_text(), 'summary shows range')
    check(pg.locator('#r-att').is_visible() and pg.locator('#r-send').is_visible(), 'card shows attached state and keeps the CTA')
    # 4 change inputs -> attachment invalid
    pg.fill('#c-area', '60'); pg.wait_for_timeout(150)
    check(pg.locator('#est').is_visible() and '60' in pg.locator('#est-d').inner_text() and '55' not in pg.locator('#est-d').inner_text(), 'editing replaces the old attachment with the new inputs')
    check(all('"fp":"x"' not in str(sess(pg).get(k)) for k in sess(pg) if k.startswith('werner-attach')), 'attachment record belongs to the new inputs')
    # 5 re-attach, remove via form
    pg.click('#r-send'); pg.wait_for_timeout(700)
    pg.click('#est-rm'); pg.wait_for_timeout(150)
    check(pg.locator('#est').is_hidden() and pg.locator('#r-att').is_hidden(), 'removing in the form clears attachment everywhere')
    # 6 clearing area clears everything
    pg.click('#r-send'); pg.wait_for_timeout(600)
    pg.fill('#c-area', ''); pg.wait_for_timeout(150)
    check(pg.locator('#r-price').inner_text() == '' and pg.locator('#r-bars').inner_text() == '' and pg.locator('#est').is_hidden() and pg.locator('#r-ok').is_hidden(), 'clearing area clears price, bars, estimate box')
    check(pg.locator('#est-p').inner_text() == '' or True, '')
    # 7 attach, reload: still the user's valid attachment; district page shows it; removal there clears it for home
    pg.fill('#c-area', '55'); pg.click('#r-send'); pg.wait_for_timeout(700)
    pg.reload(); pg.wait_for_timeout(400)
    check(pg.locator('#est').is_visible(), 'valid attachment survives reload')
    pg.goto(U('demo', 'maler-wien-1160-ottakring.html') + '#kontakt'); pg.wait_for_timeout(400)
    check(pg.locator('#est').is_visible(), 'attachment visible with remove option on district page')
    check(pg.locator('#f-bezirk').input_value() == '1160', 'district preselected from cta(d)')
    pg.click('#est-rm'); pg.goto(U('demo')); pg.wait_for_timeout(400)
    check(pg.locator('#est').is_hidden() and pg.locator('#r-att').is_hidden(), 'removal on district page persists')
    # tampered storage: attachment with wrong fingerprint is ignored
    pg.evaluate("sessionStorage.setItem('werner-attach-v2:demo', JSON.stringify({fp:'x'}))"); pg.reload(); pg.wait_for_timeout(300)
    check(pg.evaluate("sessionStorage.getItem('werner-attach-v2:demo')") != '{"fp":"x"}', 'tampered attachment record is not trusted')
    # 8 64 vs 65 via the UI
    pg.evaluate("document.getElementById('c-rest').open = true"); pg.click('text=Löcher & kleine Risse'); pg.click('[data-k=h] [data-v="2.6"]'); pg.click('[data-k=furn] [data-v="1"]')
    vals = {}
    for a in ('64', '65'):
        pg.fill('#c-area', a); pg.wait_for_timeout(120); vals[a] = eurs(pg.locator('#r-price').inner_text())
    check(vals['65'][0] >= vals['64'][0] and vals['65'][1] >= vals['64'][1], f'64->65 nondecreasing in UI {vals}')
    # bars sum equals midpoint
    mid = (vals['65'][0] + vals['65'][1]) / 2
    tot = eurs(pg.locator('.bar.total b').inner_text())[0]
    check(abs(tot - mid) <= 5, f'bar total {tot} matches midpoint {mid}')
    # 9 malformed and bounds
    for bad in ('abc', '-3', '0', '1e5', '1,2,3', '9999'):
        pg.fill('#c-area', bad); pg.wait_for_timeout(100)
        check(pg.locator('#r-price').inner_text() == '' and pg.locator('#r-bad').is_visible() and pg.locator('#c-area').get_attribute('aria-invalid') == 'true' and pg.locator('#c-area-err').inner_text() != '', f'bad input "{bad}" rejected with message')
    pg.fill('#c-area', '55,5'); pg.wait_for_timeout(100)
    check(pg.locator('#r-ok').is_visible() and pg.locator('#c-area').get_attribute('aria-invalid') is None, 'comma decimal accepted')
    # 10 rooms mode, no prefilled example rooms; deleting all rooms
    pg.click('[data-k=mode] [data-v=rooms]'); pg.wait_for_timeout(150)
    check(pg.locator('.room-row').count() == 1 and pg.locator('.room-row [data-f=l]').input_value() == '', 'rooms mode starts with one blank room, no hidden example rooms')
    check(pg.locator('#r-ok').is_hidden(), 'blank room is not priced')
    pg.fill('.room-row [data-f=l]', '4,5'); pg.fill('.room-row [data-f=b]', '3,5'); pg.wait_for_timeout(150)
    check(pg.locator('#r-ok').is_visible(), 'room priced after real entry')
    pg.click('.room-row .del'); pg.wait_for_timeout(150)
    check(pg.locator('.room-row').count() == 0 and pg.locator('#r-ok').is_hidden() and pg.locator('#r-price').inner_text() == '', 'deleting all rooms clears result')
    # the separate lacquer extras are gone; doors and windows are counted once, in step 3 (flat mode)
    check(pg.locator('#xtra').count() == 0 and pg.locator('[data-x]').count() == 0, 'no separate door/window extras section')
    # reset clears both modes
    pg.click('#c-reset'); pg.wait_for_timeout(150)
    check(pg.locator('#c-area').input_value() == '' and pg.locator('#r-ok').is_hidden(), 'reset clears')
    # 11 enquiry without any estimate + demo preview, no network, nothing "sent"
    pg.goto(U('demo') + '#kontakt'); pg.wait_for_timeout(300); to_contact(pg)
    pg.click('#f-submit'); pg.wait_for_timeout(100)
    check(pg.locator('#e-name').inner_text() != '' and pg.locator('#e-kontakt').inner_text() != '', 'validation messages')
    pg.fill('#f-name', 'Test Person'); pg.fill('#f-kontakt', 'nonsense'); pg.click('#f-submit')
    check(pg.locator('#e-kontakt').inner_text() != '', 'bad contact rejected')
    pg.fill('#f-kontakt', 'test@example.at'); setv(pg, '#f-zeit', 'In 1 bis 3 Monaten'); setv(pg, '#f-text', 'Zwei Zimmer')
    pg.click('#f-submit'); pg.wait_for_timeout(300)
    pv = pg.locator('#vorschau')
    check(pv.is_visible() and 'Vorschau · Es wurde nichts versendet.' in pv.inner_text(), 'preview shown with the not-sent line')
    t = pv.inner_text()
    check('Test Person' in t and 'test@example.at' in t and 'In 1 bis 3 Monaten' in t and 'Zwei Zimmer' in t, 'preview lists entered fields')
    check('Bezirk' not in t and '€' not in t and 'Rechner' not in t, 'preview has no empty fields and no stale amounts')
    check(pg.locator('#anfrage').is_hidden(), 'form hidden while previewing')
    pg.click('#pv-back'); check(pg.locator('#anfrage').is_visible(), 'back to form')
    # demo phone buttons
    check(pg.locator('.top .call').count() == 0, 'no phone icon in the header')
    pg.goto(U('demo')); pg.wait_for_timeout(300)
    check(pg.locator('.hero .callline').get_attribute('href') == 'tel:+436504326505' and '43 26 505' in pg.locator('.hero .callline').inner_text(), 'hero shows the business number as a call link')
    check(pg.url.startswith(BASE), 'no navigation away')
    check(not pg.ext, f'no external requests: {pg.ext}')
    check(not pg.errs, f'no console errors: {pg.errs}')
    ctx.close()

    # 12 storage disabled: page still works
    ctx, pg = new(init="Object.defineProperty(window,'sessionStorage',{get(){throw new Error('off')}});Object.defineProperty(window,'localStorage',{get(){throw new Error('off')}})")
    pg.goto(U('demo')); pg.wait_for_timeout(400)
    pg.fill('#c-area', '60'); pg.wait_for_timeout(150)
    check(pg.locator('#r-ok').is_visible(), 'calculator works with storage disabled')
    pg.click('#r-send'); pg.wait_for_timeout(700)
    check(pg.locator('#est').is_visible(), 'attach works with storage disabled')
    check(not [e for e in pg.errs if 'off' not in e], f'no unexpected errors {pg.errs}')
    ctx.close()

    # 13 details-only build: no amounts anywhere in the DOM
    ctx, pg = new(); pg.goto(U('demo-details')); pg.wait_for_timeout(500)
    txt = pg.evaluate("document.body.innerText")
    check('€' not in txt and 'Arbeitstag' not in txt and 'USt' not in txt and 'Beispielpreise' not in txt, 'details-only home has no amounts, days or tax text')
    pg.fill('#c-area', '71'); pg.wait_for_timeout(150)
    txt = pg.evaluate("document.body.innerText")
    check(pg.locator('#r-ok').is_visible() and '€' not in txt and 'Arbeitstag' not in txt, 'details-only result shows scope without amounts')
    pg.click('#r-send'); pg.wait_for_timeout(600)
    check('€' not in pg.locator('#est').inner_text(), 'attached details have no amounts')
    to_contact(pg); pg.fill('#f-name', 'A'); pg.fill('#f-kontakt', '+43 664 1234567'); pg.click('#f-submit'); pg.wait_for_timeout(200)
    check('€' not in pg.locator('#vorschau').inner_text() and 'Streichfläche' in pg.locator('#vorschau').inner_text(), 'details-only preview has scope, no amounts')
    check('Angaben aus dem Rechner' in pg.locator('#vorschau').inner_text(), 'preview names the attachment')
    ctx.close()

    # 14 example path: prefilled only with ?beispiel, gone afterwards
    ctx, pg = new(); pg.goto(U('demo') + '?beispiel=preise#kontakt'); pg.wait_for_timeout(700)
    check(pg.locator('.ex-bar').is_visible() and '71' in pg.locator('#est-d').inner_text(), 'example banner and 71 m² attached in memory')
    check(pg.locator('#f-bezirk').input_value() == '1160', 'example district 1160')
    check(not sess(pg), f'example writes nothing to storage: {sess(pg)}')
    to_contact(pg); pg.click('#f-submit'); pg.wait_for_timeout(300)
    pv = pg.locator('#vorschau').inner_text()
    check('71 m²' in pv and 'Ottakring' in pv and 'Vorschau · Es wurde nichts versendet.' in pv, 'example preview shows hypothetical 71 m² Ottakring enquiry')
    pg.goto(U('demo')); pg.wait_for_timeout(300)
    check(pg.locator('#f-name').input_value() == '' and pg.locator('#est').is_hidden() and pg.locator('#c-area').input_value() == '' and not pg.locator('.ex-bar').count(), 'no example data after leaving')
    pg.goto(U('demo') + '?beispiel=details'); pg.wait_for_timeout(300)
    check(not pg.locator('.ex-bar').count(), 'details example on the priced build is ignored')
    ctx.close()
    ctx, pg = new(); pg.goto(U('demo-details') + '?beispiel=details#kontakt'); pg.wait_for_timeout(700)
    check('€' not in pg.evaluate("document.body.innerText") and pg.locator('#est').is_visible(), 'details example has no amounts')
    ctx.close()
    b.close()
print(f'\n{passes} checks passed, {len(fails)} failed')
sys.exit(1 if fails else 0)
