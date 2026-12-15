"""Screenshots: python3 tests/views.py  -> tests/out/<name>-<w>-<scheme>.png"""
import sys
from playwright.sync_api import sync_playwright
jobs = [  # name, url, selector or None (None = top of page), widths
 ('home-top', '/demo/index.html', None), ('home-feat', '/demo/index.html', '#projekt'), ('home-calc', '/demo/index.html', '#preise'),
 ('home-contact', '/demo/index.html', '#kontakt'), ('d1160', '/demo/maler-wien-1160-ottakring.html', None), ('proj', '/demo/projekt-wohnung-ottakring.html', None),
 ('lack', '/demo/lackierer-wien.html', None), ('imp', '/demo/impressum.html', None)]
widths = [(320, 700), (390, 844), (768, 1000), (1440, 900)]
only = sys.argv[1:]
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ('light', 'dark'):
        for w, h in widths:
            ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=scheme); pg = ctx.new_page()
            for name, path, sel in jobs:
                if only and name not in only: continue
                pg.goto('http://localhost:8765' + path); pg.wait_for_timeout(300)
                pg.add_style_tag(content='*{animation-duration:0s!important;animation-delay:0s!important}')
                if sel: pg.evaluate(f"document.querySelector('{sel}').scrollIntoView()")
                pg.wait_for_timeout(200)
                ox = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
                if ox > 0: print('HORIZONTAL OVERFLOW', name, w, ox)
                pg.screenshot(path=f'tests/out/{name}-{w}-{scheme}.png')
            ctx.close()
    b.close()
