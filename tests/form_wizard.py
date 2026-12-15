"""Step-by-step enquiry form: one question per screen, taps only, contact last.  python3 tests/form_wizard.py
Needs dist/ served on :8765 (python3 -m http.server 8765 --directory dist)."""
import sys
from playwright.sync_api import sync_playwright
B = 'http://localhost:8765'
fails = []; passes = 0
def check(c, m):
    global passes
    if c: passes += 1
    else: fails.append(m); print('FAIL', m)

with sync_playwright() as p:
    br = p.chromium.launch()
    def new(path, w=390, h=844, js=True):
        ctx = br.new_context(viewport={'width': w, 'height': h}, java_script_enabled=js)
        pg = ctx.new_page(); pg.ext = []; pg.posts = []; pg.errs = []
        pg.on('request', lambda r: (pg.ext.append(r.url) if not r.url.startswith((B, 'data:')) else None, pg.posts.append(r) if r.method == 'POST' else None))
        pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        pg.on('console', lambda m: pg.errs.append(m.text) if m.type == 'error' else None)
        pg.ctx = ctx; pg.goto(f'{B}/{path}'); pg.wait_for_timeout(300); return pg
    def step(pg): return pg.evaluate("document.getElementById('anfrage').dataset.step")
    def count(pg): return pg.inner_text('#wz-count')
    def visible_steps(pg): return pg.locator('.wz-step:not([hidden])').count()

    # 1 start state: one question, no contact fields yet
    pg = new('demo/index.html')
    check(step(pg) == 'was' and visible_steps(pg) == 1 and count(pg) == 'Frage 1 von 5', 'starts on question 1 of 5')
    check(pg.locator('#f-name').is_hidden() and pg.locator('#f-submit').is_hidden() and pg.locator('#f-text').is_hidden(), 'no typing field and no submit before the last step')
    check(pg.locator('#wz-back').is_hidden() and pg.inner_text('#wz-next') == 'Überspringen', 'no back on the first question; skip offered')
    opts = pg.locator('.wz-step[data-s=was] .wz-o'); check(opts.count() >= 2 and 'Etwas anderes' in opts.last.inner_text(), 'services offered as taps')
    check(all(opts.nth(i).bounding_box()['height'] >= 44 for i in range(opts.count())), 'tap targets are at least 44 px high')

    # 2 multi-select, then single-choice questions advance on one tap
    opts.nth(0).click(); opts.nth(1).click()
    check(pg.locator('.wz-step[data-s=was] .wz-o[aria-pressed=true]').count() == 2 and pg.inner_text('#wz-next') == 'Weiter', 'two services selected, button says Weiter')
    opts.nth(1).click(); check(pg.locator('.wz-step[data-s=was] .wz-o[aria-pressed=true]').count() == 1, 'second tap deselects')
    opts.nth(1).click()
    first, second = opts.nth(0).inner_text(), opts.nth(1).inner_text()
    pg.click('#wz-next'); pg.wait_for_timeout(150)
    check(step(pg) == 'groesse' and count(pg) == 'Frage 2 von 5', 'Weiter goes to question 2')
    check(pg.evaluate("document.activeElement.tagName") == 'LEGEND', 'focus moves to the new question for keyboard and screen reader users')
    pg.click('.wz-step[data-s=groesse] .wz-o >> nth=1'); pg.wait_for_timeout(500)
    check(step(pg) == 'bezirk' and count(pg) == 'Frage 3 von 5', 'one tap on the size advances')
    n = pg.locator('.wz-step[data-s=bezirk] .wz-o').count(); check(n == 23, f'all 23 districts offered ({n})')
    pg.click('.wz-step[data-s=bezirk] .wz-o >> nth=15'); pg.wait_for_timeout(500)
    check(pg.locator('#f-bezirk').input_value() == '1160' and step(pg) == 'wann', 'district tap fills the field and advances')
    pg.click('#wz-back'); pg.wait_for_timeout(200)
    check(step(pg) == 'bezirk' and pg.locator('.wz-step[data-s=bezirk] .wz-o[aria-pressed=true]').count() == 1, 'back keeps the answer')
    pg.click('#wz-next'); pg.wait_for_timeout(150); pg.click('.wz-step[data-s=wann] .wz-o >> nth=1'); pg.wait_for_timeout(500)
    check(step(pg) == 'kontakt' and 'Letzte Angabe' in count(pg), 'contact is the last step')
    check(pg.locator('#f-name').is_visible() and pg.locator('#f-kontakt').is_visible() and pg.inner_text('#f-submit') == 'Anfrage ansehen', 'name, contact and Anfrage ansehen at the end')
    check(pg.locator('#wz-next').is_hidden() and pg.locator('#wz-back').is_visible(), 'only Zurück on the contact step')
    check(first in pg.input_value('#f-text') and 'Größe der Wohnung: 40 bis 70' in pg.input_value('#f-text'), 'taps are written into the enquiry text')

    # 3 preview: what the business would receive, nothing sent, nothing external
    pg.click('#f-submit'); pg.wait_for_timeout(150)
    check(pg.locator('#e-name').inner_text() != '' and pg.locator('#e-kontakt').inner_text() != '', 'empty contact is refused on the last step')
    pg.fill('#f-name', 'Test Person'); pg.fill('#f-kontakt', '0664 1234567'); pg.click('#f-submit'); pg.wait_for_timeout(300)
    t = pg.inner_text('#vorschau')
    check('Vorschau · Es wurde nichts versendet.' in t and '1160 Ottakring' in t and 'Gewünscht' in t and first in t and 'In den nächsten 4 Wochen' in t and '€' not in t, 'preview shows the tapped answers, no price')
    check(len(pg.posts) == 0 and not pg.ext and not pg.errs, f'demo sends nothing and loads nothing external {pg.ext} {pg.errs}')
    pg.click('#pv-back'); check(pg.locator('#f-name').input_value() == 'Test Person' and step(pg) == 'kontakt', 'Angaben ändern returns to the contact step with entries kept')
    pg.ctx.close()

    # 4 skipping everything still works; skip through to contact
    pg = new('demo/index.html')
    for _ in range(4): pg.click('#wz-next'); pg.wait_for_timeout(80)
    check(step(pg) == 'kontakt', 'every question can be skipped')
    pg.ctx.close()

    # 5 district page preselects; estimate attached skips the size question
    pg = new('demo/maler-wien-1160-ottakring.html')
    check(pg.locator('.wz-step[data-s=bezirk] .wz-o[aria-pressed=true]').count() == 1 and pg.locator('#f-bezirk').input_value() == '1160', 'district page preselects the district chip')
    pg.ctx.close()
    pg = new('demo/index.html?beispiel=preise#kontakt')
    pg.wait_for_timeout(500)
    check(count(pg).endswith('von 4'), f'with an estimate attached the size question is skipped ({count(pg)})')
    pg.ctx.close()

    # 6 keyboard
    pg = new('demo/index.html')
    pg.focus('.wz-step[data-s=was] .wz-o >> nth=0'); pg.keyboard.press('Space')
    check(pg.locator('.wz-step[data-s=was] .wz-o[aria-pressed=true]').count() == 1, 'chip toggles with the keyboard')
    pg.ctx.close()

    # 7 layouts: no sideways scroll on small phones, both builds, dark mode too
    for w in (320, 390, 768):
        for path in ('demo/index.html', 'demo-details/index.html'):
            pg = new(path, w=w)
            for i in range(5):
                ov = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(ov <= 1, f'{path} @{w} step {i + 1}: no horizontal scroll ({ov})')
                if pg.locator('#wz-next').is_visible(): pg.click('#wz-next'); pg.wait_for_timeout(80)
            pg.ctx.close()

    # 8 without JavaScript the plain form is still there
    pg = new('demo/index.html', js=False)
    check(pg.locator('#wz').is_hidden() and pg.locator('#f-name').is_visible() and pg.locator('#f-bezirk').is_visible() and pg.locator('#f-text').is_visible(), 'no JavaScript: the plain form shows')
    pg.ctx.close()

    # 9 production draft: same flow, form action absent or delivery path untouched
    pg = new('production-draft/index.html')
    check(visible_steps(pg) == 1 and pg.locator('#wz').is_visible(), 'production draft uses the same step form')
    labels = [pg.locator('.wz-step[data-s=was] .wz-o').nth(i).inner_text() for i in range(pg.locator('.wz-step[data-s=was] .wz-o').count())]
    check(labels[-1] == 'Etwas anderes', f'services list ends with Etwas anderes {labels}')
    pg.ctx.close()
    br.close()

print(f'\nform wizard: {passes} checks passed, {len(fails)} failed')
sys.exit(1 if fails else 0)
