import os, re, shutil, subprocess, sys, tempfile, json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent
fails = []; n = 0
def check(c, m):
    global n
    n += 1
    if not c: fails.append(m); print('FAIL', m)
U = 'http://localhost:8765/fixture/'
with sync_playwright() as p:
    b = p.chromium.launch()
    # mobile: toggle
    ctx = b.new_context(viewport={'width': 390, 'height': 844}); pg = ctx.new_page(); pg.goto(U + 'projekt-wohnung-ottakring.html'); pg.wait_for_timeout(400)
    ba = pg.locator('[data-ba]').first
    check(ba.locator('.ba-ctl').is_visible(), 'mobile toggle visible with JS')
    check(ba.locator('.ba-before').is_visible() and ba.locator('.ba-after').is_hidden(), 'mobile starts on Vorher only')
    ba.get_by_role('button', name='Nachher').click()
    check(ba.locator('.ba-after').is_visible() and ba.locator('.ba-before').is_hidden() and ba.get_by_role('button', name='Nachher').get_attribute('aria-pressed') == 'true', 'toggle switches view and aria-pressed')
    ba.get_by_role('button', name='Vorher').focus(); pg.keyboard.press('Enter')
    check(ba.locator('.ba-before').is_visible(), 'toggle operable by keyboard')
    check(pg.locator('img[loading=lazy]').count() >= 4 and all(pg.locator('img').nth(i).get_attribute('width') for i in range(pg.locator('img[width]').count())), 'lazy images with dimensions')
    sb = pg.locator('.account'); check(sb.count() == 1 and 'Im Gegenzug hat der Betrieb' in sb.inner_text() and sb.inner_text().index('Hinweis') < sb.inner_text().index('TESTTEXT'), 'disclosure sits before the account')
    check('Ähnliches Projekt anfragen' in pg.locator('#kontakt h2').inner_text() and 'Bezug: Projekt' in pg.locator('.ref').inner_text(), 'ends with Ähnliches Projekt anfragen with neutral reference')
    for _ in range(5):
        if pg.locator('#f-name').is_visible() or not pg.locator('#wz-next').is_visible(): break
        pg.click('#wz-next'); pg.wait_for_timeout(60)
    pg.fill('#f-name', 'T'); pg.fill('#f-kontakt', '+43 1 2345678'); pg.click('#f-submit'); pg.wait_for_timeout(200)
    t = pg.locator('#vorschau').inner_text()
    check('Bezug' in t and 'Projekt „' in t and '€' not in t and 'Streichfläche' not in t, 'reference passed, no price or dimensions attached')
    ctx.close()
    # no JS: both versions visible
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, java_script_enabled=False); pg = ctx.new_page(); pg.goto(U + 'projekt-wohnung-ottakring.html')
    check(pg.locator('.ba-before').first.is_visible() and pg.locator('.ba-after').first.is_visible() and pg.locator('.ba-ctl').first.is_hidden(), 'without JavaScript both versions are shown')
    ctx.close()
    # desktop: side by side
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}); pg = ctx.new_page(); pg.goto(U + 'projekt-wohnung-ottakring.html'); pg.wait_for_timeout(300)
    a = pg.locator('.ba-before').first.bounding_box(); c = pg.locator('.ba-after').first.bounding_box()
    check(abs(a['y'] - c['y']) < 2 and c['x'] > a['x'] + a['width'] - 2 and abs(a['height'] - c['height']) < 2 and pg.locator('.ba-ctl').first.is_hidden(), 'desktop shows labelled pair side by side, same size')
    check('Vorher' in pg.locator('.ba-before figcaption').first.inner_text() and 'Nachher' in pg.locator('.ba-after figcaption').first.inner_text(), 'explicit labels')
    pg.goto(U + 'index.html'); pg.wait_for_timeout(300)
    check(pg.locator('#projekt .ba').count() == 1 and pg.locator('#projekt a', has_text='Ganzes Projekt').count() == 1 and pg.locator('#werner').count() == 1, 'home: one matched pair, link to full project, Werner section (fixture)')
    pg.screenshot(path=str(ROOT / 'tests/out/fixture-home-1440.png'))
    ctx.close(); b.close()

# approval off => nothing leaks
tmp = Path(tempfile.mkdtemp()); shutil.copytree(ROOT / '_build/data', tmp / 'data')
fx = tmp / 'data/fixtures/projects.fixture.json'; j = json.loads(fx.read_text()); j['projects'][0]['consent']['approved_by_both'] = False; fx.write_text(json.dumps(j))
env = dict(os.environ, WERNER_DATA_DIR=str(tmp / 'data'))
subprocess.run([sys.executable, str(ROOT / '_build/build.py'), '--target', 'fixture'], env=env, check=True, capture_output=True)
out = ROOT / 'dist/fixture'
blob = ''.join(f.read_text(errors='ignore') for f in out.glob('*') if f.is_file() and f.suffix in ('.html', '.txt', '.xml', '.js'))
check(not (out / 'projekt-wohnung-ottakring.html').exists() and not (out / 'assets/projects').exists(), 'approval off: no project page, no fixture images')
check('TESTBILD' not in blob and 'TESTTEXT:' not in blob and 'Persönlicher Bericht' not in blob and 'projekt-wohnung' not in blob, 'approval off: no text, links, cards or statements remain')
check('id="projekt"' not in blob, 'approval off: featured section and spacing gone')
shutil.rmtree(tmp)
subprocess.run([sys.executable, str(ROOT / '_build/build.py'), '--target', 'fixture'], check=True, capture_output=True)

# production-like empty state
d = ROOT / 'dist/production-draft'
blob = ''.join(f.read_text(errors='ignore') for f in d.glob('*') if f.is_file() and f.suffix in ('.html', '.txt', '.xml'))
for needle in ['id="projekt"', 'id="werner"', 'id="ablauf"', 'Projektidee', 'Wer ist der Werner', 'So läuft', 'projekt-wohnung', 'Entwurf · Angaben fehlen', 'Beispielpreise']:
    check(needle not in blob, f'production empty state: "{needle}" absent')
check(not (d / 'projekt-wohnung-ottakring.html').exists(), 'production: no planned project page')
print(f'{n} checks, {len(fails)} failed'); sys.exit(1 if fails else 0)
