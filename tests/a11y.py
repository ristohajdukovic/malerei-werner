import sys
from playwright.sync_api import sync_playwright
B = 'http://localhost:8765'
fails = []; n = 0
def check(c, m):
    global n; n += 1
    if not c: fails.append(m); print('FAIL', m)

LUM = """
(() => {
  const parse = c => { const m = c.match(/[\\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m.length > 3 ? m[3] : 1 }; };
  const lin = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
  const L = c => .2126 * lin(c.r) + .7152 * lin(c.g) + .0722 * lin(c.b);
  const bgOf = el => { while (el) { const c = parse(getComputedStyle(el).backgroundColor); if (c.a > .9) return c; el = el.parentElement; } return { r: 255, g: 255, b: 255, a: 1 }; };
  const out = [];
  const sel = ['.lead', '.small', '.btn', '.btn.ghost', '.chips a', '.faq summary', '.eyebrow', '.note', 'h1', '.rl', '.price', '.demo-bar span', '.est-p', 'label', '.badge', '.mq-track a'];
  for (const s of sel) for (const el of [...document.querySelectorAll(s)].slice(0, 3)) {
    if (!el.offsetParent) continue;
    const fg = parse(getComputedStyle(el).color), bg = bgOf(el);
    const a = L(fg) + .05, b = L(bg) + .05, ratio = Math.max(a, b) / Math.min(a, b);
    const size = parseFloat(getComputedStyle(el).fontSize), bold = +getComputedStyle(el).fontWeight >= 700;
    const need = (size >= 24 || (size >= 18.66 && bold)) ? 3 : 4.5;
    if (ratio < need) out.push(`${s} ${ratio.toFixed(2)} < ${need}`);
  }
  return out;
})()
"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ('light', 'dark'):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, color_scheme=scheme); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(B + '/demo/index.html'); pg.add_style_tag(content='*{animation-duration:0s!important;animation-delay:0s!important}'); pg.wait_for_timeout(400)
        low = pg.evaluate(LUM)
        check(not low, f'{scheme}: contrast problems {low}')
        # touch targets
        small = pg.evaluate("""[...document.querySelectorAll('button, .btn, summary, select, textarea, input:not([type=checkbox]), .chips a, .mnav a, .nav a, .mq-track a')].filter(e => e.offsetParent && !e.closest('[aria-hidden=true]')).map(e => { const r = e.getBoundingClientRect(); return [e.className || e.tagName, Math.round(r.width), Math.round(r.height)]; }).filter(x => x[2] < 44 || x[1] < 44).slice(0, 12)""")
        check(not small, f'{scheme}: touch targets under 44px: {small}')
        ctx.close()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}); pg = ctx.new_page(); pg.goto(B + '/demo/index.html'); pg.wait_for_timeout(300)
    # keyboard: skip link first, visible focus
    pg.keyboard.press('Tab'); f = pg.evaluate("document.activeElement.className")
    check(f == 'skip', f'first Tab lands on skip link ({f})')
    outline = pg.evaluate("getComputedStyle(document.activeElement).outlineStyle")
    check(outline != 'none', 'focus ring visible')
    # menu: Enter opens, focus moves in, Escape closes and returns
    pg.focus('#menu-btn'); pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
    check(pg.evaluate("document.activeElement.closest('#mnav') !== null") and pg.get_attribute('#menu-btn', 'aria-expanded') == 'true', 'menu opens, focus moves into it')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    check(pg.evaluate("document.activeElement.id") == 'menu-btn' and pg.get_attribute('#menu-btn', 'aria-expanded') == 'false', 'Escape closes menu and returns focus')
    # sticky header anchors
    pg.click('#menu-btn')
    for label, sel in (('Leistungen', '#leistungen'), ('Kontakt', '#kontakt')):
        pg.click('#menu-btn') if pg.get_attribute('#menu-btn', 'aria-expanded') == 'false' else None
        pg.click(f'#mnav a:text-is("{label}")'); pg.wait_for_timeout(1200)
        top = pg.evaluate(f"document.querySelector('{sel}').getBoundingClientRect().top"); hh = pg.evaluate("document.querySelector('.top').getBoundingClientRect().height")
        check(top >= hh - 2, f'{sel} not hidden under sticky header (top {top:.0f}, header {hh:.0f})')
    # back navigation keeps the user's input, no errors
    pg.goto(B + '/demo/index.html'); pg.fill('#c-area', '62'); pg.click('.f-dist a >> nth=0'); pg.wait_for_timeout(300)
    pg.go_back(); pg.wait_for_timeout(500)
    check(pg.locator('#c-area').input_value() in ('62',) and pg.locator('#r-ok').is_visible(), 'back navigation restores the calculator')
    ctx.close()
    # reduced motion
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce'); pg = ctx.new_page(); pg.goto(B + '/demo/index.html'); pg.wait_for_timeout(500)
    check(pg.evaluate("getComputedStyle(document.querySelector('.paintwall .wm')).opacity") == '1', 'reduced motion: Werner visible immediately')
    check(pg.evaluate("getComputedStyle(document.querySelector('.mq-track')).animationName") == 'none', 'reduced motion: ticker still')
    pg.click('.theme-btn'); pg.wait_for_timeout(100)
    check(pg.evaluate("document.documentElement.dataset.wtheme") in ('dark', 'light') and pg.locator('.paint-over').count() == 0, 'reduced motion: theme switches instantly')
    ctx.close()
    # theme persists
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, color_scheme='light'); pg = ctx.new_page(); pg.goto(B + '/demo/index.html'); pg.click('.theme-btn'); pg.wait_for_timeout(1500)
    t = pg.evaluate("document.documentElement.dataset.wtheme"); pg.reload(); pg.wait_for_timeout(300)
    check(t == 'dark' and pg.evaluate("document.documentElement.dataset.wtheme") == 'dark', 'theme choice persists across reload')
    # a host page that forces an inline color-scheme (preview frames do) must not stop the switch from working
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, color_scheme='dark'); pg2 = ctx2.new_page(); pg2.add_init_script("document.addEventListener('readystatechange',()=>{document.documentElement.style.colorScheme='dark';document.documentElement.setAttribute('data-theme','dark')})")
    pg2.goto(B + '/demo/index.html'); pg2.wait_for_timeout(300); check(pg2.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(17, 18, 20)', 'host-forced dark: starts dark')
    pg2.click('.theme-btn'); pg2.wait_for_timeout(1800)
    check(pg2.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(255, 255, 255)' and pg2.evaluate("getComputedStyle(document.querySelector('.brand .ink')).filter") == 'none', 'host-forced dark: switch to light really is light and the logo is not inverted')
    pg2.click('.theme-btn'); pg2.wait_for_timeout(1800)
    check(pg2.evaluate("getComputedStyle(document.body).backgroundColor") == 'rgb(17, 18, 20)' and 'invert' in pg2.evaluate("getComputedStyle(document.querySelector('.brand .ink')).filter"), 'host-forced dark: switching back is dark with the logo inverted'); ctx2.close()
    ctx.close(); b.close()
print(f'{n} checks, {len(fails)} failed'); sys.exit(1 if fails else 0)
