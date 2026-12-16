#!/usr/bin/env python3
"""Tests für Prompt 06: bestätigte Angaben, Freigaben, Aussagen-Filter, Kontaktwerte, QR-Werkzeug.  python3 tests/facts_test.py"""
import json, os, re, shutil, subprocess, sys, tempfile, threading, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, '_build'))
import gate as G, claims_scan as CS
fails = []; passes = 0
def check(c, msg):
    global passes
    if c: passes += 1
    else: fails.append(msg); print('FAIL', msg)

def variant(target, facts, data_extra=None):
    tmp = tempfile.mkdtemp(prefix='werner-fact-'); data = os.path.join(tmp, 'data'); shutil.copytree(os.path.join(ROOT, '_build', 'data'), data)
    f = json.load(open(os.path.join(data, 'facts.json'), encoding='utf-8')); f.update(facts)
    json.dump(f, open(os.path.join(data, 'facts.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    env = {**os.environ, 'WERNER_DATA_DIR': data, 'WERNER_DIST': os.path.join(tmp, 'dist'), 'WERNER_BUILD_DATE': '2026-12-13'}
    r = subprocess.run([sys.executable, os.path.join(ROOT, '_build', 'build.py'), '--target', target], env=env, capture_output=True, text=True)
    return tmp, os.path.join(tmp, 'dist', target), r, env

def text_of(d):
    return {os.path.basename(p): open(p, encoding='utf-8').read() for p in glob.glob(os.path.join(d, '*.html')) + glob.glob(os.path.join(d, '*.txt')) + glob.glob(os.path.join(d, '*.xml'))}

BASE = dict(identity_confirmed=True, site_visit=True, claims_reviewed=True, domain='https://example.invalid', phone='+43 660 0000000', phone_show='0660 0000000',
            email='office@example.invalid', services_approved=['ausmalen', 'altbau', 'spachteln', 'schimmel'], districts_approved=[16, 17], claims_approved=[],
            customers_visit=False, hours=None, form_endpoint='/anfrage', short_url='https://example.invalid/start')
PLACEHOLDERS = ['malerei-werner.at', '0664 000', '+43 664 000', 'office@malerei-werner.at', 'Mo–Fr 7:00', '7:00–17:00']

# 1 the real project data: production refuses, lists every missing decision
r = subprocess.run([sys.executable, os.path.join(ROOT, '_build', 'build.py'), '--target', 'production'], capture_output=True, text=True)
check(r.returncode == 2 and all(k in r.stdout for k in ('domain', 'services_approved', 'districts_approved', 'identity_confirmed', 'site_visit', 'claims_reviewed')), 'production refuses and lists every missing decision')
check(not os.path.exists(os.path.join(ROOT, 'dist', 'production')), 'refused production build leaves no output folder')

# 2 subset approval: services, districts, hours, address, claims
tmp, d, r, env = variant('production', BASE)
check(r.returncode == 0, 'production builds with confirmed facts: ' + (r.stdout + r.stderr)[-300:])
T = text_of(d)
check(not any(ph in t for ph in PLACEHOLDERS for t in T.values()), 'no placeholder contact value anywhere in a confirmed build: ' + str([(n, ph) for n, t in T.items() for ph in PLACEHOLDERS if ph in t][:3]))
check('example.invalid' in T['index.html'] and 'rel="canonical" href="https://example.invalid/"' in T['index.html'] and 'og:url" content="https://example.invalid/"' in T['index.html'], 'canonical and social card use the confirmed domain')
check('tel:+436600000000' in T['index.html'] and 'mailto:office@example.invalid' in T['index.html'] and '"telephone": "+43 660 0000000"' in T['index.html'], 'phone and email come from facts (links and JSON-LD)')
check('https://example.invalid/' in T['sitemap.xml'] and 'https://example.invalid/' in T['llms.txt'], 'sitemap and llms use the confirmed domain')
for gone in ('lackierer-wien.html', 'tapezierer-wien.html', 'gelaender-lackieren-wien.html', 'vergolder-staffierer-wien.html', 'schilder-beschriftung-wien.html'):
    check(gone not in T and not any(gone in t for t in T.values()), f'unapproved service page {gone} is not built and nowhere linked, listed or in the sitemap')
check(sorted(n for n in T if n.startswith('maler-wien-')) == ['maler-wien-1160-ottakring.html', 'maler-wien-1170-hernals.html'], 'only approved districts are built')
check(not any(('maler-wien-1010' in t or 'maler-wien-1100' in t) for t in T.values()), 'no link to a district that is not built')
check(all('<option value="1010"' not in t for t in T.values()) and '<option value="1160"' in T['index.html'], 'form district list shows approved districts only')
check('Wohnungen' in T['index.html'] and 'allen 23' not in ''.join(T.values()) and 'ganz Wien' not in ''.join(T.values()), 'no "ganz Wien / alle 23 Bezirke" claim while only two districts are approved')
check('Erreichbar' not in T['index.html'] and 'Mo–Fr' not in ''.join(T.values()), 'hours are not shown unless confirmed')
check('maps/search' not in T['index.html'] and 'Route planen' not in T['index.html'], 'no directions link while customers do not visit the address')
check('Hasnerstraße 96/4' in T['impressum.html'] and 'Firmensitz' in T['maler-wien-1160-ottakring.html'] if 'Firmensitz' in T.get('maler-wien-1160-ottakring.html', '') else 'Hasnerstraße 96/4' in T['impressum.html'], 'legal address stays in the Impressum')
check('<li>Hasnerstraße' not in T['index.html'], 'address is not in the contact box when customers do not visit')
found = CS.scan(d, approved_claims=[], approved_services=BASE['services_approved'], all_districts=False)
check(not found, 'claims scan: no unapproved claim or service mention in the build: ' + str({k: {p: list(v)[:1] for p, v in list(pg.items())[:2]} for k, pg in found.items()})[:700])
check(all(k in T['start.html'] for k in ('Wohnung ausmalen lassen?', 'Projekt beschreiben')) and 'noindex' in T['start.html'], 'QR landing page: headline, actions for hidden prices, noindex')
check('start.html' not in T['sitemap.xml'] and 'start.html' not in T['llms.txt'], 'QR landing page is not in sitemap or llms')
check('"@type": "Offer"' in T['index.html'] and 'Lackier' not in re.search(r'application/ld\+json">(.*?)</script>', T['index.html'], re.S).group(1), 'structured data lists only approved services')
# static checker on the variant
rr = subprocess.run([sys.executable, os.path.join(ROOT, 'tests', 'site_check.py'), 'production'], env=env, capture_output=True, text=True)
check(rr.returncode == 0 and '0 problems' in rr.stdout, 'static checker passes on the confirmed variant: ' + rr.stdout[-300:])
shutil.rmtree(tmp, ignore_errors=True)

# 3 everything approved: claims and pages come back, so the switch really works
ALL = {**BASE, 'services_approved': list(G.SERVICES), 'districts_approved': 'all', 'claims_approved': list(G.CLAIMS), 'customers_visit': True, 'hours': 'Mo–Fr 8:00–16:00 (Test)', 'whatsapp': '+436600000000', 'whatsapp_photos': True}
tmp, d, r, env = variant('production', ALL); T = text_of(d)
check(r.returncode == 0, 'fully approved variant builds')
check(len([n for n in T if n.startswith('maler-wien-')]) == 23 and 'lackierer-wien.html' in T and 'vergolder-staffierer-wien.html' in T, 'all districts and trade pages return when approved')
check('schriftlichem Angebot' in T['index.html'] and 'ganz Wien' in T['index.html'] and 'allen 23 Wiener Bezirken' in T['index.html'], 'approved claims appear again')
check('abends oder am Wochenende' in ''.join(T.values()), 'approved evening/weekend claim appears again')
check('Mo–Fr 8:00–16:00 (Test)' in T['index.html'] and 'maps/search' in T['index.html'] and '<li>Hasnerstraße 96/4' in T['index.html'], 'confirmed hours, address in contact box and directions appear when customers visit')
check('wa.me/436600000000' in T['index.html'] and 'Fotos per WhatsApp schicken' in T['index.html'] and 'WhatsApp:' in T['impressum.html'], 'WhatsApp action and its privacy note appear only when configured')
check(not CS.scan(d, approved_claims=list(G.CLAIMS), approved_services=list(G.SERVICES), all_districts=True), 'scan with everything approved finds nothing to flag')
shutil.rmtree(tmp, ignore_errors=True)

# 4 draft keeps placeholders but never hides that they are placeholders; the scan accepts the draft (no approvals)
check(not CS.scan(os.path.join(ROOT, 'dist', 'production-draft')), 'real draft passes the claims scan with no approvals')
dr = text_of(os.path.join(ROOT, 'dist', 'production-draft'))
check('Prüfentwurf' in dr['index.html'] and 'noindex' in dr['index.html'] and 'Disallow: /' in dr['robots.txt'], 'draft is marked and noindex')
dm = text_of(os.path.join(ROOT, 'dist', 'demo'))
import re as _re
check(set(_re.findall(r'(?:tel|mailto):[^"]+', dm['index.html'])) <= {'tel:+436504326505', 'mailto:office@malerei-derwerner.at'} and 'maps/search' not in dm['index.html'] and 'wa.me' not in dm['index.html'], 'demo links only to the business phone and e-mail, no directions or WhatsApp link')

# 5 sentence splitter keeps ordinals and abbreviations together
check(G.split_sentences('Malerei der Werner malt im 1. Bezirk Wohnungen. Zweiter Satz z. B. mit Abkürzung.') == ['Malerei der Werner malt im 1. Bezirk Wohnungen.', 'Zweiter Satz z. B. mit Abkürzung.'], 'sentence splitter ignores ordinals and abbreviations')
g = G.Gate({'claims_approved': []}, True)
check(g.text('Das ist neutral. Wir arbeiten auch abends oder am Wochenende. Noch ein Satz.') == 'Das ist neutral. Noch ein Satz.', 'gate removes only the unapproved sentence')
check(g.listing('Altbauwohnungen mit Stuck, Büros, Kanzleien und Ordinationen') == 'Altbauwohnungen mit Stuck' and g.listing('Altbau- und Gemeindewohnungen, Geschäftslokale') == 'Altbau- und Gemeindewohnungen', 'gate filters commercial items from lists without breaking "Altbau- und …"')

# 6 QR tool: refuses without confirmed facts, refuses bad targets, produces and decodes a test code
def qr(*a): return subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'make_qr.py'), *a], capture_output=True, text=True)
out = tempfile.mkdtemp(prefix='werner-qr-')
r = qr('--url', 'https://example.invalid/start', '--out', out); check(r.returncode == 2 and 'Domain' in r.stderr and not os.listdir(out), 'QR tool refuses without a confirmed domain and writes nothing')
r = qr('--test', '--url', 'https://example.com/', '--out', out); check(r.returncode == 2 and not os.listdir(out), 'QR test mode accepts only local addresses')
import http.server
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=os.path.join(ROOT, 'dist'), **k)
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8781), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
r = qr('--test', '--url', 'http://127.0.0.1:8781/demo/start.html', '--out', out)
check(r.returncode == 0 and os.path.exists(os.path.join(out, 'qr-TEST-NICHT-DRUCKEN.svg')) and 'NICHT DRUCKEN' in open(os.path.join(out, 'qr-TEST-NICHT-DRUCKEN.txt'), encoding='utf-8').read(), 'QR test code is generated, decoded back to the URL and marked as test: ' + r.stdout + r.stderr)
r = qr('--test', '--url', 'http://127.0.0.1:8781/demo/gibt-es-nicht.html', '--out', out + '/x'); check(r.returncode == 2 and 'HTTP' in r.stderr or 'nicht erreichbar' in r.stderr, 'QR tool refuses an unreachable target')
r = qr('--test', '--url', 'http://127.0.0.1:8781/demo/index.html', '--expect', 'Text der nicht vorkommt', '--out', out + '/y'); check(r.returncode == 2 and 'erwartete' in r.stderr, 'QR tool refuses when the page does not say what it should')
srv.shutdown(); shutil.rmtree(out, ignore_errors=True)
# real mode with a confirmed domain on a temp copy of the facts is covered by the https/host checks:
tmp = tempfile.mkdtemp(); fx = open(os.path.join(ROOT, '_build', 'data', 'facts.json'), encoding='utf-8').read()
check('"short_url": null' in fx and '"domain": null' in fx, 'no domain is confirmed in the project data, so no print-ready QR can exist yet')
print(f'\nfacts/claims/QR tests: {passes} checks passed, {len(fails)} failed'); sys.exit(1 if fails else 0)
