from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, color_scheme='light')
    pg = ctx.new_page()
    pg.goto('http://localhost:8765/demo/index.html'); pg.wait_for_timeout(2600)
    pg.screenshot(path='tests/out/m-hero.png')
    pg.click('text=Preis berechnen'); pg.wait_for_timeout(1500)
    box = pg.locator('#c-area').bounding_box()
    print('area box', box, 'visible in viewport:', box['y'] >= 64 and box['y'] + box['height'] <= 844)
    pg.screenshot(path='tests/out/m-calc.png')
    b.close()
