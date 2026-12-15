import sys, asyncio
from playwright.sync_api import sync_playwright
url, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
scheme = sys.argv[5] if len(sys.argv) > 5 else 'light'
full = (sys.argv[6] == 'full') if len(sys.argv) > 6 else False
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=scheme, device_scale_factor=1)
    pg = ctx.new_page()
    errs = []; ext = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('request', lambda r: ext.append(r.url) if not r.url.startswith(('http://localhost', 'data:')) else None)
    pg.goto(url); pg.wait_for_timeout(2500)
    pg.screenshot(path=out, full_page=full)
    print('errors:', errs, 'external:', ext)
    b.close()
