#!/usr/bin/env python3
"""Browser tests for the enquiry path (prompt 05): local dev server + capture transport, dummy data only. Nothing is sent.
python3 tests/enquiry_e2e.py"""
import json, os, re, shutil, subprocess, sys, tempfile, threading, time
from urllib.parse import parse_qs
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'server'))
import enquiry_app as E
from dev_server import make_server

fails = []; passes = 0
def check(c, msg):
    global passes
    if c: passes += 1
    else: fails.append(msg); print('FAIL', msg)

class Slow(E.CaptureTransport):
    delay = 0.0
    def send(self, m):
        if self.delay: time.sleep(self.delay)
        super().send(m)

def serve(dist, port, transport=None, **cfg):
    base = dict(live=True, to='werner@example.invalid', sender='website@example.invalid', secret='k' * 32, min_age=3.0, public_email='office@example.invalid', thanks_path='/production-draft/danke.html',
                rate_requests=500, rate_accepted=500, global_accepted=500)
    s = make_server(dist, port, cfg=E.Config(**{**base, **cfg}), transport=transport or Slow())
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s

def variant(target, facts):
    """Build a variant with other facts into a temp dist (never touches the real data or dist)."""
    tmp = tempfile.mkdtemp(prefix='werner-var-'); data = os.path.join(tmp, 'data'); shutil.copytree(os.path.join(ROOT, '_build', 'data'), data)
    f = json.load(open(os.path.join(data, 'facts.json'), encoding='utf-8')); f.update(facts)
    json.dump(f, open(os.path.join(data, 'facts.json'), 'w', encoding='utf-8'))
    env = {**os.environ, 'WERNER_DATA_DIR': data, 'WERNER_DIST': os.path.join(tmp, 'dist'), 'WERNER_BUILD_DATE': '2026-12-13'}
    r = subprocess.run([sys.executable, os.path.join(ROOT, '_build', 'build.py'), '--target', target], env=env, capture_output=True, text=True)
    return os.path.join(tmp, 'dist'), r

DIST = os.path.join(ROOT, 'dist')
main = serve(DIST, 8771)
slow_cap = main.capture
limited = serve(DIST, 8772, rate_accepted=2)
pdist, r1 = variant('production-draft', {'rates_approved': True, 'pricing_visible': True, 'whatsapp': '+436600000000', 'whatsapp_photos': True})
check(r1.returncode == 0, 'variant priced+whatsapp builds: ' + r1.stderr[-200:])
priced = serve(pdist, 8773)
FULL = {'domain': 'https://example.invalid', 'phone': '+43 660 0000000', 'phone_show': '0660 0000000', 'email': 'office@example.invalid', 'services_approved': ['ausmalen', 'altbau'], 'districts_approved': [16], 'identity_confirmed': True, 'site_visit': True, 'claims_reviewed': True}
ndist, r2 = variant('production', FULL)
check(r2.returncode == 0, 'variant production without endpoint builds: ' + r2.stdout[-200:] + r2.stderr[-200:])
noep = serve(ndist, 8774)

B = 'http://127.0.0.1'
SEQ = [0]
GOOD = dict(name='Anna Beispiel', kontakt='0664 1234567', text='Zwei Zimmer, Wände und Decken weiß.')

def setv(pg, sel, val):
    """Set a field the step-by-step form keeps hidden (it is filled by taps there)."""
    pg.evaluate("([s, v]) => { const e = document.querySelector(s); e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }", [sel, val])

def to_contact(pg):
    """The enquiry form asks one question per screen; skip ahead to the contact step."""
    for _ in range(6):
        if pg.locator('#f-name').is_visible() or not pg.locator('#wz-next').is_visible(): break
        pg.click('#wz-next'); pg.wait_for_timeout(60)

with sync_playwright() as p:
    br = p.chromium.launch()
    def page(port, path='production-draft/index.html', js=True, offline=False, w=390):
        ctx = br.new_context(viewport={'width': w, 'height': 900}, java_script_enabled=js)
        pg = ctx.new_page(); pg.ext = []; pg.errs = []; pg.posts = []
        pg.on('request', lambda r: (pg.ext.append(r.url) if not r.url.startswith((f'{B}:', 'data:')) else None, pg.posts.append(r) if r.method == 'POST' else None))
        pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        pg.on('console', lambda m: pg.errs.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        pg.ctx = ctx; pg.goto(f'{B}:{port}/{path}')
        if js: to_contact(pg)
        return pg
    def fill(pg, d=None):
        SEQ[0] += 1; to_contact(pg)
        d = {**GOOD, 'text': GOOD['text'] + f' (Test {SEQ[0]})', **(d or {})}      # content differs per test: identical content is deliberately treated as a duplicate
        pg.fill('#f-name', d['name']); pg.fill('#f-kontakt', d['kontakt'])
        if d.get('bezirk'): setv(pg, '#f-bezirk', d['bezirk'])
        if d.get('text') is not None: setv(pg, '#f-text', d['text'])
    def sent(pg, timeout=9000):
        pg.wait_for_selector('#danke:not([hidden])', timeout=timeout)
    def last(cap): return cap.messages[-1].get_content() if cap.messages else ''

    # 1 phone-only enquiry, success only after acceptance
    cap = main.capture; cap.messages.clear(); cap.delay = 1.2
    pg = page(8771); pg.wait_for_timeout(300); fill(pg, {'bezirk': '1160'}); pg.click('#f-submit'); pg.wait_for_timeout(500)
    check(pg.locator('#danke').is_hidden() and 'Wird gesendet' in pg.inner_text('#status') and pg.locator('#f-submit').is_disabled(), 'pending state shown, no success before acceptance')
    sent(pg); cap.delay = 0
    check(len(cap.messages) == 1, 'exactly one message captured'); m = cap.messages[0]
    check(m['Reply-To'] is None and m['To'] == 'werner@example.invalid' and 'Telefon: 0664 1234567' in m.get_content() and 'Bezirk:  1160 Ottakring' in m.get_content(), 'phone-only: no Reply-To, trusted recipient, fields in German message')
    check('Danke, Ihre Anfrage ist beim Werner angekommen' in pg.inner_text('#danke-t') and pg.locator('#anfrage').is_hidden(), 'German success state after acceptance')
    check(pg.evaluate('document.activeElement && document.activeElement.id') == 'danke', 'focus moves to the success message')
    check('?' not in pg.url and all('?' not in r.url for r in pg.posts), 'no data in URLs')
    stored = pg.evaluate("JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)])")
    check('Anna' not in stored and '1234567' not in stored, 'no contact details in browser storage')
    check(not pg.ext and not pg.errs, f'no external requests / console errors {pg.ext} {pg.errs}')
    pg.ctx.close()

    # 2 email-only, Reply-To
    cap.messages.clear(); pg = page(8771); fill(pg, {'name': 'Bernd Mail', 'kontakt': 'bernd@example.org', 'text': ''}); pg.click('#f-submit'); sent(pg)
    check(len(cap.messages) == 1 and cap.messages[0]['Reply-To'] == 'bernd@example.org' and 'Beschreibung' not in last(cap), 'email-only: Reply-To set, optional fields omitted'); pg.ctx.close()

    # 3 missing details are blocked in the browser, inputs preserved, nothing posted
    cap.messages.clear(); pg = page(8771); pg.fill('#f-kontakt', 'kein kontakt'); setv(pg, '#f-text', 'Mein Text bleibt'); pg.click('#f-submit'); pg.wait_for_timeout(300)
    check(len(pg.posts) == 0 and 'Namen' in pg.inner_text('#e-name') and 'Telefonnummer' in pg.inner_text('#e-kontakt'), 'missing name and bad contact stop at the client with German messages')
    check(pg.input_value('#f-text') == 'Mein Text bleibt' and pg.input_value('#f-kontakt') == 'kein kontakt', 'inputs preserved')
    check(pg.get_attribute('#f-name', 'aria-invalid') == 'true', 'aria-invalid set'); pg.ctx.close()

    # 4 rejected send: error, inputs kept, fallback label, retry works, no duplicate
    cap.messages.clear(); cap.fail_next = 1
    pg = page(8771); fill(pg); pg.click('#f-submit'); pg.wait_for_selector('#status[role=alert]:not(:empty)', timeout=9000)
    check('nicht zugestellt' in pg.inner_text('#status') and pg.locator('#danke').is_hidden(), 'rejected send shows an error, never success')
    check(pg.input_value('#f-name') == 'Anna Beispiel' and pg.input_value('#f-text') != '' and not pg.is_disabled('#f-submit'), 'inputs preserved and button usable again')
    check(pg.locator('#f-mail').is_visible() and pg.inner_text('#f-mail') == 'E-Mail-Programm öffnen', 'manual fallback labelled "E-Mail-Programm öffnen"')
    pg.click('#f-submit'); sent(pg); check(len(cap.messages) == 1, 'retry after rejection delivers exactly once'); pg.ctx.close()

    # 5 offline, then retry
    cap.messages.clear(); pg = page(8771); fill(pg); pg.wait_for_timeout(3500); pg.ctx.set_offline(True); pg.evaluate("window.dispatchEvent(new Event('offline'))")
    n0 = len(pg.posts); pg.click('#f-submit'); pg.wait_for_timeout(400)
    check('offline' in pg.inner_text('#status') and len(pg.posts) == n0 and pg.input_value('#f-name') == 'Anna Beispiel', 'offline: German message, nothing sent, inputs kept')
    pg.ctx.set_offline(False); pg.wait_for_timeout(300)
    check('Wieder online' in pg.inner_text('#status'), 'back online message')
    pg.click('#f-submit'); sent(pg); check(len(cap.messages) == 1, 'offline retry delivers once'); pg.ctx.close()

    # 6 duplicate taps while a request is running
    cap.messages.clear(); cap.delay = 1.5; pg = page(8771); fill(pg); pg.wait_for_timeout(300)
    pg.evaluate("document.getElementById('anfrage').requestSubmit(); document.getElementById('anfrage').requestSubmit(); document.getElementById('f-submit').click(); document.getElementById('f-submit').click()")
    pg.press('#f-kontakt', 'Enter'); sent(pg, 12000); cap.delay = 0
    check(len(pg.posts) == 1 and len(cap.messages) == 1, f'duplicate taps: one request, one message (requests={len(pg.posts)}, messages={len(cap.messages)})'); pg.ctx.close()

    # 7 response lost after the server accepted: retry is not counted twice
    cap.messages.clear(); pg = page(8771); fill(pg); pg.wait_for_timeout(3500); first = {'n': 0}
    def lose(route):
        first['n'] += 1
        if first['n'] == 1: route.fetch(); route.abort()
        else: route.continue_()
    pg.route('**/anfrage', lose); pg.click('#f-submit'); pg.wait_for_selector('#status[role=alert]:not(:empty)', timeout=9000)
    check('abgebrochen' in pg.inner_text('#status') and len(cap.messages) == 1, 'lost response: message explains, server did accept once')
    pg.click('#f-submit'); sent(pg); check(len(cap.messages) == 1 and 'bereits angekommen' in pg.inner_text('#danke-t'), 'retry after lost response is recognised as duplicate'); pg.ctx.close()

    # 8 tampered prices and calculator inputs never reach the message
    cap.messages.clear(); pg = page(8771, 'production-draft/index.html#preise'); pg.wait_for_timeout(300)
    pg.fill('#c-area', '71'); pg.click('#r-send'); pg.wait_for_timeout(400); fill(pg); pg.wait_for_timeout(3300)
    def tamper(route):
        body = route.request.post_data or ''
        q = parse_qs(body); q = {k: v[0] for k, v in q.items()}
        calc = json.loads(q['calc']); calc['range'] = [1, 2]; calc['price'] = '1 €'
        q.update(price='1', preis='999999', est='Preisrechner-Schätzung: 1 €', calc=json.dumps(calc), to='spy@example.invalid')
        from urllib.parse import urlencode
        route.continue_(post_data=urlencode(q))
    pg.route('**/anfrage', tamper); pg.click('#f-submit'); sent(pg); body = last(cap)
    check('Wohnfläche 71 m²' in body and '€' not in body and '999999' not in body and 'spy@' not in cap.messages[0].as_string(), 'tampered price fields ignored, inputs only, trusted recipient')
    pg.ctx.close()
    cap.messages.clear(); pg = page(8771, 'production-draft/index.html#preise'); pg.wait_for_timeout(300)
    pg.fill('#c-area', '71'); pg.click('#r-send'); pg.wait_for_timeout(400); fill(pg); pg.wait_for_timeout(3300)
    def bad(route):
        from urllib.parse import urlencode
        q = {k: v[0] for k, v in parse_qs(route.request.post_data).items()}; calc = json.loads(q['calc']); calc['area'] = '99999'; q['calc'] = json.dumps(calc)
        route.continue_(post_data=urlencode(q))
    pg.route('**/anfrage', bad); pg.click('#f-submit'); sent(pg)
    check('Rechner' not in last(cap) and len(cap.messages) == 1, 'out-of-range calculator data is dropped, enquiry still delivered'); pg.ctx.close()

    # 9 stale quote removal (priced variant): amounts shown to the visitor, never sent; edit removes the attachment
    pc = priced.capture; pc.messages.clear()
    pg = page(8773, 'production-draft/index.html#preise'); pg.wait_for_timeout(300); pg.fill('#c-area', '71'); pg.click('#r-send'); pg.wait_for_timeout(500)
    check('€' in pg.inner_text('#est-p') and 'kein Preis' in pg.inner_text('#est'), 'visitor sees the estimate and that no price is sent')
    check('ohne Preis' in pg.inner_text('#r-att'), 'attached label is truthful')
    fill(pg); pg.wait_for_timeout(3300); pg.click('#f-submit'); sent(pg)
    check('Wohnfläche 71 m²' in last(pc) and '€' not in last(pc) and 'Preisrechner' not in last(pc), 'priced build: message carries inputs without any amount'); pg.ctx.close()
    pc.messages.clear(); pg = page(8773, 'production-draft/index.html#preise'); pg.wait_for_timeout(300); pg.fill('#c-area', '71'); pg.click('#r-send'); pg.wait_for_timeout(300)
    pg.fill('#c-area', '60'); pg.wait_for_timeout(300)
    check(pg.locator('#est').is_visible() and '60' in pg.inner_text('#est-d') and '71' not in pg.inner_text('#est-d'), 'editing the calculator replaces the attached inputs with the new ones'); fill(pg); pg.wait_for_timeout(3300); pg.click('#f-submit'); sent(pg)
    check('Wohnfläche 60 m²' in last(pc) and '71' not in last(pc), 'stale quote is not sent: only the current inputs'); pg.ctx.close()
    # 14b the calculator result goes along by itself (no extra click), and the visitor can remove it
    pc.messages.clear(); pg = page(8773, 'production-draft/index.html#preise'); pg.wait_for_timeout(300); pg.fill('#c-area', '66'); pg.wait_for_timeout(400)
    check(pg.locator('#est').is_visible() and pg.locator('#r-att').is_visible(), 'filled calculator is attached without clicking anything')
    fill(pg); pg.wait_for_timeout(3300); pg.click('#f-submit'); sent(pg)
    check('Wohnfläche 66 m²' in last(pc) and '€' not in last(pc), 'enquiry carries the calculator inputs automatically, no amounts'); pg.ctx.close()
    pc.messages.clear(); pg = page(8773, 'production-draft/index.html#preise'); pg.wait_for_timeout(300); pg.fill('#c-area', '66'); pg.wait_for_timeout(300)
    pg.click('#est-rm'); pg.wait_for_timeout(200)
    check(pg.locator('#est').is_hidden() and pg.locator('#r-att').is_hidden(), 'visitor can remove the attachment in the form')
    pg.reload(); pg.wait_for_timeout(400); check(pg.locator('#est').is_hidden(), 'a removal holds for the same inputs after reload')
    fill(pg); pg.wait_for_timeout(3300); pg.click('#f-submit'); sent(pg)
    check('Rechner' not in last(pc) and 'Wohnfläche' not in last(pc), 'removed attachment is not sent'); pg.ctx.close()
    pg = page(8773, 'production-draft/index.html#preise'); pg.wait_for_timeout(300); pg.fill('#c-area', '66'); pg.wait_for_timeout(300); pg.click('#est-rm'); pg.fill('#c-area', '67'); pg.wait_for_timeout(300)
    check(pg.locator('#est').is_visible(), 'changing the inputs after a removal attaches the new result again'); pg.ctx.close()

    # 10 WhatsApp: hidden unless configured; click-only link with a generic greeting
    pg = page(8771); check(pg.locator('.wa').count() == 0 and 'wa.me' not in pg.content(), 'WhatsApp hidden when not configured'); pg.ctx.close()
    pg = page(8773); fill(pg, {'name': 'Geheim Name', 'kontakt': 'geheim@example.org', 'text': 'Meine Straße 5'})
    a = pg.locator('.wa a'); href = a.get_attribute('href')
    check(href == 'https://wa.me/436600000000?text=Hallo%2C%20ich%20m%C3%B6chte%20Fotos%20f%C3%BCr%20eine%20Anfrage%20schicken.', f'WhatsApp link is the confirmed number and a generic greeting: {href}')
    check('Geheim' not in href and 'Stra' not in href and 'noopener' in (a.get_attribute('rel') or '') and a.inner_text() == 'Fotos per WhatsApp schicken', 'no form data in the link; label correct')
    check('selbst an' in pg.inner_text('.wa') and len(pg.ctx.pages) == 1 and not any('wa.me' in r.url or 'whatsapp' in r.url for r in pg.posts), 'user attaches photos themselves; nothing opens automatically'); pg.ctx.close()

    # 11 production without an endpoint: honest fallback, no POST
    pg = page(8774, 'production/index.html'); check(pg.get_attribute('#anfrage', 'action') is None and pg.inner_text('#f-submit') == 'E-Mail-Programm öffnen', 'no endpoint: button is the mail fallback, no form action')
    fill(pg); pg.click('#f-submit'); pg.wait_for_timeout(300)
    check('E-Mail-Programm' in pg.inner_text('#status') and len(pg.posts) == 0, 'no endpoint: nothing posted'); pg.ctx.close()
    pg = page(8774, 'production/index.html', js=False); check('mailto:office@example.invalid' in pg.inner_html('#anfrage'), 'no endpoint and no JavaScript: mailto and phone are offered'); pg.ctx.close()

    # 12 no JavaScript: native POST, redirect, error page keeps inputs
    cap.messages.clear(); pg = page(8771, js=False); fill(pg); pg.click('#f-submit'); pg.wait_for_url('**/danke.html');
    check(len(cap.messages) == 1 and 'noindex' in pg.content() and '?' not in pg.url, 'no-JS success redirects to a neutral thank-you page'); pg.ctx.close()
    pg = page(8771, js=False); fill(pg, {'kontakt': 'x', 'text': 'Text <b>bleibt</b>'}); pg.click('#f-submit'); pg.wait_for_selector('form[action="/anfrage"]')
    check(pg.input_value('input[name=name]') == 'Anna Beispiel' and 'Telefonnummer' in pg.inner_text('body') and pg.input_value('textarea[name=text]') == 'Text <b>bleibt</b>', 'no-JS error page: German message, inputs preserved')
    check(pg.locator('b').count() == 0, 'no-JS error page escapes user text'); pg.ctx.close()

    # 13 rate limit at browser level
    lc = limited.capture; lc.messages.clear(); msgs = []
    for i in range(3):
        pg = page(8772); fill(pg, {'text': f'Anfrage Nummer {i}'}); pg.click('#f-submit')
        try: sent(pg, 8000); msgs.append('ok')
        except Exception: msgs.append(pg.inner_text('#status'))
        pg.ctx.close()
    check(msgs[:2] == ['ok', 'ok'] and 'zu viele Anfragen' in msgs[2] and len(lc.messages) == 2, f'rapid submissions are limited with a German message: {msgs}')

    # 14 demo builds keep the no-send contract
    for site, ctxp in (('demo', 'demo/index.html'), ('demo-details', 'demo-details/index.html')):
        pg = page(8771, ctxp); check(pg.get_attribute('#anfrage', 'action') is None and pg.locator('#f-token, #f-idem').count() == 0, f'{site}: no form action')
        fill(pg); pg.click('#f-submit'); pg.wait_for_selector('#vorschau:not([hidden])')
        check(len(pg.posts) == 0 and 'Es wurde nichts versendet' in pg.inner_text('#vorschau'), f'{site}: preview only, nothing posted'); pg.ctx.close()
    pg = page(8771, 'demo/index.html?beispiel=preise#preise'); pg.wait_for_timeout(300)
    check(pg.locator('#r-ok').is_visible(), 'example path still works')
    pg.goto(f'{B}:8771/demo/index.html?beispiel=preise#kontakt'); pg.wait_for_timeout(300); to_contact(pg); pg.fill('#f-name', 'Beispiel'); pg.fill('#f-kontakt', '0664 1234567'); pg.click('#f-submit'); pg.wait_for_selector('#vorschau:not([hidden])')
    txt = pg.inner_text('#pv-list'); check('€' not in txt and 'Angaben aus dem Rechner' in txt and 'nicht mitgeschickt' in pg.inner_text('#vorschau'), 'demo preview matches what the server sends: inputs, no amounts'); pg.ctx.close()

    # 15 contact rules identical in browser and server
    vec = json.load(open(os.path.join(ROOT, 'tests', 'contact_vectors.json'), encoding='utf-8'))['valid']
    pg = page(8771); got = pg.evaluate("v => Object.fromEntries(Object.keys(v).map(k => [k, window.__werner.contactOk(k)]))", vec)
    check(all(got[k] == v for k, v in vec.items()), 'browser and server agree on contact vectors: ' + str([k for k, v in vec.items() if got[k] != v])); pg.ctx.close()
    br.close()

for s in (main, limited, priced, noep): s.shutdown()
shutil.rmtree(os.path.dirname(pdist), ignore_errors=True); shutil.rmtree(os.path.dirname(ndist), ignore_errors=True)
print(f'\nenquiry e2e: {passes} checks passed, {len(fails)} failed')
sys.exit(1 if fails else 0)
