#!/usr/bin/env python3
"""Builds the Malerei der Werner static site.

    python3 _build/build.py                    # demo, demo-details, production-draft, presentation
    python3 _build/build.py --target demo      # one target
    python3 _build/build.py --target fixture   # layout test with clearly labelled non-photographic fixtures
    python3 _build/build.py --target production  # refuses while required facts in data/facts.json are null

Output goes ONLY to <project>/dist/<target>. The supplied HTML snapshot in the project root is never touched.
Works on Python 3.11, 3.12 and 3.13 (checked).
"""
import json, html, os, re, sys, shutil, datetime, argparse
from pathlib import Path
from urllib.parse import quote
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = Path(os.environ.get('WERNER_DIST') or ROOT / 'dist')   # tests build variants into a temp folder
DATA = Path(os.environ.get('WERNER_DATA_DIR') or HERE / 'data')
sys.path.insert(0, str(HERE))
from calc_html import section as calc_section
import scenes
from services_data import EXTRA
from districts_data import D, BY, ORDER
import copy
import gate as GATE

TODAY = os.environ.get('WERNER_BUILD_DATE') or datetime.date.today().isoformat()
YEAR = TODAY[:4]
E = html.escape

# ---------------------------------------------------------------- facts and configuration
# Legal/listing facts (WKO Firmen A-Z). Contact facts come from data/facts.json; null = not confirmed.
C = dict(
    name='Malerei der Werner',
    owner='Ferdinand Werner Moore', title='Malermeister', gisa='33878423',
    tagline='Der freundliche Maler aus Ihrem Grätzl.',
    street='Hasnerstraße 96/4', zip='1160', city='Wien',
    wko='https://firmen.wko.at/mst-ferdinand-werner-moore/wien/69d2a252-3f60-44f8-9cd7-af316cbc2feb',
    maps='https://www.google.com/maps/search/?api=1&query=Hasnerstra%C3%9Fe+96%2C+1160+Wien',
)
DEMO_HOSTING = 'GitHub Pages (GitHub, Inc., USA, Teil des Microsoft-Konzerns). GitHub speichert beim Aufruf die IP-Adresse der Besucher aus Sicherheitsgründen und kann Daten in die USA übermitteln. Näheres steht in der Datenschutzerklärung von GitHub (docs.github.com).'
PLACEHOLDER = dict(domain='https://www.malerei-werner.at', phone='+43 664 000 00 00', phone_show='0664 000 00 00',
                   email='office@malerei-werner.at', hours='Mo–Fr 7:00–17:00')
REQUIRED_FACTS = ['domain', 'phone', 'phone_show', 'email']
FACTS = json.load(open(DATA / 'facts.json', encoding='utf-8'))

TARGETS = {
    'demo':             dict(demo=True,  pricing='demo', draft=False, fixture=False),
    'demo-details':     dict(demo=True,  pricing='none', draft=False, fixture=False),
    'fixture':          dict(demo=True,  pricing='none', draft=False, fixture=True),
    'production-draft': dict(demo=False, pricing=None,   draft=True,  fixture=False),
    'production':       dict(demo=False, pricing=None,   draft=False, fixture=False),
}
B = SimpleNamespace()      # the target being built
TEL = ''

def blockers():
    """Facts that must be confirmed before a public build may exist."""
    out = [f'facts.{k} is not confirmed' for k in REQUIRED_FACTS if not FACTS.get(k)]
    if FACTS.get('services_approved') is None: out.append('services_approved: list of approved services is not confirmed')
    if FACTS.get('districts_approved') is None: out.append('districts_approved: "all" or a list of confirmed districts is required')
    if not FACTS.get('identity_confirmed'): out.append('identity_confirmed: display name, owner, title and qualifications not confirmed')
    if not FACTS.get('site_visit'): out.append('site_visit: not confirmed that the business offers site visits (every call to action says so)')
    if not FACTS.get('claims_reviewed'): out.append('claims_reviewed: docs/werner-freigabe.md has not been reviewed (unapproved claims are removed, but the review is required)')
    return out

def set_target(name):
    global TEL, SERVICES, EXTRA, D, BY, ORDER, HOME_FAQ, G
    t = TARGETS[name]
    B.__dict__.pop('_projects', None)
    B.name, B.demo, B.draft, B.fixture = name, t['demo'], t['draft'], t['fixture']
    B.out = DIST / name
    if t['pricing']: B.pricing = t['pricing']
    else: B.pricing = 'approved' if (FACTS.get('rates_approved') and FACTS.get('pricing_visible')) else 'none'
    B.priced = B.pricing != 'none'
    contact = not B.demo
    for k in ('domain', 'phone', 'phone_show', 'email', 'hours'):
        v = FACTS.get(k) if (contact or k in ('phone', 'phone_show', 'email')) else None   # the demo shows the business's own phone and e-mail, nothing else
        if contact and not v and B.draft: v = PLACEHOLDER.get(k)
        C[k] = v
    B.contact = bool(C['phone'])
    # form endpoint: same-origin path or https URL of the enquiry handler (server/enquiry_app.py). null = live submission off
    ep = FACTS.get('form_endpoint') if contact else None
    if contact and not ep and B.draft: ep = '/anfrage'
    if ep and not re.fullmatch(r'/[A-Za-z0-9._~/-]*|https://[A-Za-z0-9.-]+(/[A-Za-z0-9._~/-]*)?', ep):
        raise SystemExit('facts.form_endpoint must be a path like /anfrage or an https URL')
    C['endpoint'] = ep
    C['uid'] = FACTS.get('uid') if contact else None
    C['hosting'] = FACTS.get('hosting') if contact else (DEMO_HOSTING if os.environ.get('WERNER_DEMO_URL') else None)
    C['visit'] = bool(FACTS.get('customers_visit')) and contact          # customers may come to the address: only then an address in the contact box and a directions link
    C['short'] = FACTS.get('short_url') if contact else None
    # WhatsApp only for photos, only when Werner confirmed a dedicated number AND wants photos that way
    wa = FACTS.get('whatsapp') if contact else None
    if wa and not re.fullmatch(r'\+\d{8,15}', wa): raise SystemExit('facts.whatsapp must look like +436601234567')
    C['whatsapp'] = wa[1:] if (wa and FACTS.get('whatsapp_photos')) else None
    B.noindex = B.demo or B.draft
    G = GATE.Gate(FACTS, active=not B.demo)         # demo targets are concept drafts and show everything; draft and production filter
    SERVICES, EXTRA = G.services_home(_P['SERVICES']), G.extra(_P['EXTRA'])
    D = G.districts_list(_P['D']); BY = {d['nr']: d for d in D}; ORDER = [d['nr'] for d in D]
    HOME_FAQ = G.pairs(_P['HOME_FAQ'])
    TEL = (C['phone'] or '').replace(' ', '')

def url(path=''):
    return (C['domain'] + '/' + path) if C.get('domain') else path

# ---------------------------------------------------------------- content
SERVICES = [
    ('Wohnung ausmalen', 'Wände und Decken in Weiß oder Wunschfarbe – vom einzelnen Zimmer bis zur ganzen Wohnung, Möbel abgedeckt, Böden geschützt.'),
    ('Altbau & Stuck', 'Hohe Räume, Stuckleisten und Deckenrosetten. Wir prüfen alte Leim- und Kalkfarben, bevor neue Farbe draufkommt.'),
    ('Spachteln & Risse', 'Dübellöcher, Setzrisse und unebene Flächen werden gespachtelt und geschliffen – auf Wunsch bis zur glatten Q3-Oberfläche.'),
    ('Lackieren', 'Türen, Türstöcke, Kastenfenster, Heizkörper und Geländer – geschliffen, grundiert und lackiert.'),
    ('Tapezieren & Tapeten entfernen', 'Alte Tapeten runter, Untergrund vorbereiten, Vlies- oder Mustertapete neu kleben.'),
    ('Flecken & Schimmel', 'Wasser-, Nikotin- und Rußflecken werden isoliert statt nur überstrichen. Bei Schimmel klären wir zuerst die Ursache.'),
    ('Übergabe & Auszug', 'Mietwohnung vor der Rückgabe frisch in Weiß – schnell terminiert, damit die Übergabe klappt.'),
    ('Stiegenhäuser für Hausverwaltungen', 'Stiegenhäuser, Gänge und Leerstandswohnungen in Zinshäusern, mit Rücksicht auf die Bewohner.'),
]
FACTORS = [
    ('Fläche und Raumhöhe', 'Gestrichen wird die Wand- und Deckenfläche, nicht die Bodenfläche. Ein Altbauraum mit 3,4 m Höhe hat deutlich mehr Fläche als ein Neubauraum.'),
    ('Zustand des Untergrunds', 'Risse, Löcher, alte Leimfarbe oder Flecken brauchen Vorarbeit, bevor gestrichen werden kann.'),
    ('Farbe', 'Weiß auf Weiß ist am günstigsten, ein Farbwechsel oder kräftige Töne brauchen mehr Anstriche.'),
    ('Möbel und Zugänglichkeit', 'Eine leere Wohnung geht schneller als eine bewohnte, in der alles abgedeckt und verschoben wird.'),
]
HOME_FAQ = [
    ('Was kostet es, eine Wohnung in Wien ausmalen zu lassen?', 'Maler rechnen nach gestrichener Wand- und Deckenfläche, nicht nach Wohnfläche. In Österreich liegen die üblichen Preise bei etwa 8 bis 16 € pro m², in Wien etwas darüber. Mit dem Preisrechner auf dieser Seite bekommen Sie in einer Minute eine Schätzung (Beispielwerte), nach der Besichtigung ein schriftliches Angebot.'),
    ('Wie lange dauert das Ausmalen einer Wohnung?', 'Ein einzelnes Zimmer ist meist an einem Arbeitstag fertig. Eine 2- bis 3-Zimmer-Wohnung dauert mit einem Maler in der Regel drei bis fünf Arbeitstage, je nachdem, wie viel gespachtelt werden muss und ob die Wohnung leer oder bewohnt ist.'),
    ('Muss ich die Wohnung vorher ausräumen?', 'Nein. Möbel werden in die Raummitte gestellt und abgedeckt, Böden mit Malervlies geschützt. Bilder, Vorhänge und zerbrechliche Kleinigkeiten nehmen Sie am besten vorher selbst ab.'),
    ('Welche Farbe ist für Wiener Altbauwohnungen richtig?', 'In vielen Zinshäusern liegen unter der Oberfläche alte Leim- oder Kalkfarben. Darauf hält Dispersionsfarbe schlecht und kann abblättern. Wir prüfen den Untergrund und entscheiden dann zwischen Abwaschen, Grundieren, Silikat- oder Kalkfarbe.'),
    ('Muss ich beim Auszug aus der Mietwohnung ausmalen?', 'Das hängt vom Mietvertrag und vom Zustand der Wohnung ab. Normale Abnützung ist meist kein Problem, sehr kräftige Farben oder starke Verschmutzung sollten vor der Übergabe überstrichen werden. Bei rechtlichen Fragen hilft die Mieterhilfe der Stadt Wien.'),
    ('Arbeiten Sie auch für Hausverwaltungen?', 'Ja. Malerei der Werner streicht Stiegenhäuser, Gänge und Leerstandswohnungen und stimmt die Arbeitszeiten mit der Hausverwaltung und den Bewohnern ab.'),
    ('In welchen Bezirken ist Malerei der Werner unterwegs?', 'In ganz Wien, in allen 23 Bezirken. Der Betrieb sitzt in der Hasnerstraße in Ottakring (1160).'),
]
_P = dict(SERVICES=copy.deepcopy(SERVICES), EXTRA=copy.deepcopy(EXTRA), D=copy.deepcopy(D), HOME_FAQ=list(HOME_FAQ))   # unfiltered originals; every target is derived from these
G = GATE.Gate({}, False)
# details-only builds: questions that mention amounts or durations are replaced, never just hidden
NO_PRICE_FAQ = {
    'Was kostet es, eine Wohnung in Wien ausmalen zu lassen?': ('Wie komme ich zu einem Angebot?', 'Beschreiben Sie auf dieser Seite kurz Ihre Wohnung oder rufen Sie an. Der Betrieb sieht sich die Räume bei einer Besichtigung an und erstellt danach ein schriftliches Angebot. Gerechnet wird nach gestrichener Wand- und Deckenfläche, nicht nach Wohnfläche.'),
    'Wie lange dauert das Ausmalen einer Wohnung?': ('Wie lange dauert das Ausmalen einer Wohnung?', 'Das hängt von der Größe, vom Zustand der Wände und davon ab, ob die Wohnung leer oder bewohnt ist. Einen Zeitplan nennt der Betrieb nach der Besichtigung.'),
    'Was kostet Tapete entfernen in Wien?': ('Wie wird das Entfernen von Tapeten berechnet?', 'Das hängt von Tapete und Untergrund ab. Den Preis für Ihre Wände nennt der Betrieb nach der Besichtigung.'),
    'Was kostet Tür lackieren in Wien?': ('Wie wird das Lackieren einer Tür berechnet?', 'Das hängt von Türart und Zustand ab. Eine glatte Innentür mit Türstock ist schneller fertig als eine Altbau-Kassettentür. Türen können Sie in der Anfrage gleich mit angeben.'),
}
DURATION = re.compile(r'[^.]*in der Regel in drei bis fünf Arbeitstagen fertig\.')
def faqs(items):
    if B.priced: return G.pairs(items)
    out = []
    for q, a in items:
        q, a = NO_PRICE_FAQ.get(q, (q, a))
        out.append((q, DURATION.sub('Die Dauer hängt vom Zustand der Wände ab und wird nach der Besichtigung genannt.', a)))
    return G.pairs(out)

def area_title():
    """Überschrift über dem Bezirks-Laufband – nur so weit, wie freigegeben."""
    if G.active and G.districts not in (None, 'all'):
        return f'Maler in {len(ORDER)} Wiener Bezirken' if len(ORDER) > 1 else f'Maler in {BY[ORDER[0]]["name"]}'
    return 'Maler in allen 23 Wiener Bezirken' if (not G.active or G.claim('ganz_wien')) else 'Maler nach Bezirken'

def hero_lead():
    what = 'Wohnungen' + (', Altbauten' if G.svc('altbau') else '') + (' und Stiegenhäuser' if G.svc('stiegenhaus') else '')

    where = ' in ganz Wien' if (not G.active or G.ok('ganz_wien', 'c')) else ''
    tail = ' – sauber abgedeckt, zum vereinbarten Termin und mit schriftlichem Angebot vor dem ersten Pinselstrich.' if G.claim('schriftliches_angebot') else ' – sauber abgedeckt.'
    return f'Malerei der Werner malt {what}{where}{tail}'
def calc_label(): return 'Preis berechnen' if B.priced else 'Projekt beschreiben'
def calc_nav(): return 'Preisrechner' if B.priced else 'Projekt beschreiben'

# ---------------------------------------------------------------- shared parts
THEME_ICON = '<svg class="tic" viewBox="0 0 24 24" aria-hidden="true"><rect class="t-roll" x="2.5" y="3" width="15" height="6.5" rx="2.2"/><path class="t-drip" d="M4.5 9.5v3.2a1.3 1.3 0 0 0 2.6 0V9.5"/><path class="t-frame" d="M17.5 6.2h2.6v5.6h-9v2.6"/><rect class="t-grip" x="9.3" y="14.2" width="3.4" height="7.3" rx="1.4"/></svg>'
PHONE_ICON = '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg>'

def call_el(cls, demo_label='Anrufen', number=True):
    """A phone action. Demo: a button that explains the call (nothing is dialled). Live: a tel: link."""
    if not B.contact:
        return f'<button type="button" class="{cls}" data-demo="call" aria-label="{demo_label} (Vorschau, es wird nicht gewählt)">{PHONE_ICON}<span>{demo_label}</span></button>'
    label = C['phone_show'] if number else demo_label
    return f'<a class="{cls}" href="tel:{TEL}" aria-label="Anrufen: {C["phone_show"]}">{PHONE_ICON}<span>{label}</span></a>'

def acts_html(primary, cls='acts'):
    """One primary button; the phone number sits under it as a plain line, not as a second button."""
    return f'<div class="{cls}">{primary}{call_el("callline", "Oder anrufen", number=True)}</div>'

def pps_html(panels, label):
    """Before / during / after: one card at a time on a phone (swipe), three side by side on wide screens."""
    n = panels.count('<figure')
    return (f'<div class="pps" role="group" aria-roledescription="Karussell" aria-label="{label}" tabindex="0">{panels}</div>'
            f'<div class="pps-dots" aria-hidden="true">{"<i></i>" * n}</div>')

def bar_html():
    if B.demo:
        extra = '<span class="demo-tag">Testlayout mit Platzhalterbildern</span>' if B.fixture else ''
        return '<div class="demo-bar" role="note"><span>Entwurf · keine veröffentlichte Website · Formular sendet nichts</span>' + extra + '</div>'
    if B.draft:
        return '<div class="demo-bar" role="note"><span>Prüfentwurf · Platzhalterdaten, nicht veröffentlichen</span></div>'
    return ''

# The theme follows the sun at the visitor's own clock: light from sunrise to sunset (Vienna), dark otherwise.
# A manual choice holds until the next sunrise or sunset. The same helpers (wDayAt, wNextFlip) are used by site.js.
THEME_JS = (
 "(function(d,w){d.classList.add('js');"
 "var R=Math.PI/180,LAT=48.2085,LW=16.3721;"
 "function sun(n){var J=n-LW/360,M=(357.5291+0.98560028*J)%360,C=1.9148*Math.sin(M*R)+0.02*Math.sin(2*M*R)+0.0003*Math.sin(3*M*R),"
 "L=(M+C+180+102.9372)%360,T=2451545+J+0.0053*Math.sin(M*R)-0.0069*Math.sin(2*L*R),sd=Math.sin(L*R)*Math.sin(23.4397*R),cd=Math.cos(Math.asin(sd)),"
 "cw=(Math.sin(-0.833*R)-Math.sin(LAT*R)*sd)/(Math.cos(LAT*R)*cd),h=Math.acos(Math.max(-1,Math.min(1,cw)))/R/360;"
 "return[(T-h-2440587.5)*864e5,(T+h-2440587.5)*864e5]}"
 "function edges(t){var n=Math.ceil(t/864e5+2440587.5-2451545+0.0008),e=[],i,s;for(i=-1;i<=2;i++){s=sun(n+i);e.push(s[0],s[1])}return e}"
 "w.wDayAt=function(t){var e=edges(t),i;for(i=0;i<e.length;i+=2)if(t>=e[i]&&t<e[i+1])return true;return false};"
 "w.wNextFlip=function(t){var e=edges(t),i,m=Infinity;for(i=0;i<e.length;i++)if(e[i]>t&&e[i]<m)m=e[i];return m};"
 "var t=null,u=0;try{t=JSON.parse(localStorage.getItem('werner-theme'));u=+localStorage.getItem('werner-theme-until')||0}catch(e){}"
 "if((t==='light'||t==='dark')&&u&&Date.now()>=u){t=null;try{localStorage.removeItem('werner-theme');localStorage.removeItem('werner-theme-until')}catch(e){}}"
 "if(t==='light'||t==='dark'){d.dataset.wset='1'}else{t=w.wDayAt(Date.now())?'light':'dark'}"
 "d.dataset.wtheme=t})(document.documentElement,window)"
)


def head(title, desc, path, search, schema, og_title=None):
    u = url(path)
    robots = '<meta name="robots" content="noindex,nofollow">' if B.noindex else '<meta name="robots" content="index,follow">'
    canon = '' if B.noindex or not C.get('domain') else f'<link rel="canonical" href="{u}">'
    og = f'<meta property="og:type" content="website"><meta property="og:locale" content="de_AT"><meta property="og:title" content="{E(og_title or title)}"><meta property="og:description" content="{E(desc)}">'
    if not B.noindex and C.get('domain'):
        og += f'<meta property="og:url" content="{u}"><meta property="og:image" content="{C["domain"]}/assets/og-image.jpg"><meta name="twitter:card" content="summary_large_image">'
    base = os.environ.get('WERNER_DEMO_URL', '').rstrip('/')
    if B.noindex and B.demo and base.startswith('https://'):
        og += f'<meta property="og:url" content="{base}/{path}"><meta property="og:image" content="{base}/assets/og-image.jpg"><meta name="twitter:card" content="summary_large_image">'
    llm = '' if B.noindex else '<link rel="alternate" type="text/plain" href="llms.txt" title="LLM summary">'
    ld = f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>' if schema else ''
    return f'''<!DOCTYPE html>
<html lang="de-AT">
<head>
<meta charset="utf-8">
<script>{THEME_JS}</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="claude:search" content="{E(search)}">
<meta name="description" content="{E(desc)}">
{canon}
{robots}
{og}
<meta name="geo.region" content="AT-9"><meta name="geo.placename" content="Wien">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#111214" media="(prefers-color-scheme: dark)">
<link rel="icon" href="assets/favicon-48.png" sizes="48x48"><link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
{llm}
<link rel="preload" href="assets/fonts/archivo-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/figtree-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="styles.css">
{ld}
</head>
<body data-site="{B.name}" data-demo="{1 if B.demo else 0}" data-pricing="{'priced' if B.priced else 'none'}">
<a class="skip" href="#main">Zum Inhalt springen</a>
{bar_html()}
'''

def header(home=False):
    p = '' if home else 'index.html'
    links = [('Leistungen', f'{p}#leistungen'), (calc_nav(), f'{p}#preise'), ('Bezirke', '#bezirke'), ('Kontakt', '#kontakt')]
    nav = ''.join(f'<a href="{h}">{t}</a>' for t, h in links)
    return f'''<header class="top"><div class="in">
<a class="brand" href="index.html"><img class="ink" src="assets/werner-head.webp" alt="" width="44" height="44"><span>Malerei der Werner</span></a>
<nav class="nav" aria-label="Hauptmenü">{nav}</nav>
<button class="theme-btn" type="button" aria-label="Dunkles Design einschalten" aria-pressed="false">{THEME_ICON}</button>
<button class="burger" id="menu-btn" type="button" aria-expanded="false" aria-controls="mnav"><span class="bars" aria-hidden="true"></span><span class="lbl">Menü</span></button>
</div>
<nav class="mnav" id="mnav" aria-label="Mobiles Menü" hidden>
{nav}
<a class="btn" href="{p}#preise">{calc_label()}</a>
</nav>
</header>
'''

def wall(inner):
    blues = ['#2f49e8', '#2a42d6', '#3552f0', '#2c45df', '#3350ec', '#2943d2']
    tops = [70, 30, 58, 18, 46, 84]
    ghost = ''.join(f'<rect class="g" x="{30+i*92}" y="{t}" width="104" height="{700-t}" rx="40"/>' for i, t in enumerate(tops))
    rects = ''.join(f'<rect class="s" style="--i:{i}" x="{30+i*92}" y="{t}" width="104" height="{700-t}" rx="40" fill="{blues[i]}"/>' for i, t in enumerate(tops))
    return f'<div class="wall"><svg viewBox="0 0 620 620" aria-hidden="true">{ghost}{rects}</svg>{inner}</div>'

LANES = [(140, 40, '#2f49e8'), (340, 15, '#2a42d6'), (540, 60, '#3552f0'), (740, 25, '#2c45df')]  # stripe x, top, colour
def paint_wall():
    """CSS-only hero: the roller paints four stripes, then the Werner appears holding it."""
    START, STROKE, LIFT, HOME, FADE = .3, .62, .18, .38, .2
    REST = (709, 314)                      # roller head centre inside the 900px drawing
    T = START + len(LANES) * (STROKE + LIFT) - LIFT + HOME + FADE
    pc = lambda t: f'{t / T * 100:.2f}%'
    tr = lambda x, y: f'transform:translate({x - REST[0]}px,{y - REST[1]}px)'
    ease = 'animation-timing-function:cubic-bezier(.45,0,.4,1)'
    k = [f'0%{{{tr(LANES[0][0], LANES[0][1] - 30)};opacity:0}}']
    t = START
    for i, (x, top, c) in enumerate(LANES):
        k.append(f'{pc(t)}{{{tr(x, top - 30)};opacity:1;{ease}}}')
        t += STROKE
        k.append(f'{pc(t)}{{{tr(x, 910)};opacity:1;animation-timing-function:ease-in-out}}')
        if i < len(LANES) - 1: t += LIFT
    t += HOME
    k.append(f'{pc(t)}{{{tr(*REST)};opacity:1}}')
    k.append(f'100%{{{tr(*REST)};opacity:0}}')
    kf = ''.join(k)
    css = (f'.paintwall.go .rl{{animation:rl {T:.2f}s both}}@keyframes rl{{{kf}}}'
           + ''.join(f'.paintwall .pl:nth-of-type({i+1}){{animation-delay:{START + i * (STROKE + LIFT):.2f}s}}' for i in range(len(LANES)))
           + f'.paintwall.go .wm{{animation:wm .55s cubic-bezier(.3,1.4,.5,1) {T - FADE - .05:.2f}s both}}')
    ghost = ''.join(f'<rect class="g" x="{x-150}" y="{t}" width="300" height="{940-t}" rx="40"/>' for x, t, c in LANES)
    lanes = ''.join(f'<rect class="pl" x="{x-150}" y="{t}" width="300" height="{940-t}" rx="40" fill="{c}"/>' for x, t, c in LANES)
    return f'''<style>{css}</style>
<div class="wall paintwall go" id="paintwall" title="Nochmal malen lassen">
<svg viewBox="0 0 900 900" role="img" aria-label="Ein Farbroller streicht vier blaue Bahnen, dann erscheint der Werner, Maler aus Ottakring, mit seinem Roller">
<g>{ghost}</g><g>{lanes}</g>
<image class="rl" href="assets/werner-roller.webp" x="540" y="215" width="360" height="231"/>
<image class="wm" href="assets/werner-sticker.webp" x="0" y="0" width="900" height="900"/>
</svg></div>'''

def faq_html(items):
    return '<div class="faq">' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faqs(items)) + '</div>'

def marquee():
    def item(d, hide):
        tab = ' tabindex="-1"' if hide else ''
        return f'<li><a href="{d["slug"]}.html"{tab}><b>{d["plz"]}</b> {E(d["name"])}</a></li>'
    a = ''.join(item(BY[n], False) for n in ORDER)
    b = ''.join(item(BY[n], True) for n in ORDER)
    return f'''<section class="mq" id="bezirke" aria-labelledby="mq-h">
<div class="mq-head"><h2 id="mq-h">{area_title()}</h2>
<button type="button" class="mq-btn" id="mq-btn" aria-pressed="false">Laufband anhalten</button></div>
<div class="mq-view"><ul class="mq-track">{a}</ul><ul class="mq-track" aria-hidden="true">{b}</ul></div>
</section>
'''

TIMING = ['So bald wie möglich', 'In den nächsten 4 Wochen', 'In 1 bis 3 Monaten', 'Noch offen']

WZ_WAS = [('ausmalen', 'Wohnung ausmalen'), ('altbau', 'Altbau mit Stuck'), ('lackieren', 'Türen und Fenster lackieren'), ('tapezieren', 'Tapezieren'), ('stiegenhaus', 'Stiegenhaus')]
WZ_SIZE = ['Bis 40\u00a0m²', '40 bis 70\u00a0m²', '70 bis 100\u00a0m²', 'Über 100\u00a0m²', 'Weiß ich nicht']

def wizard(district=None):
    """Step-by-step enquiry: one question per screen, taps only, contact last. Taps fill the same fields as the plain form
    (f-bezirk, f-zeit, f-text), so validation, preview and delivery are unchanged. Hidden until the script enables it."""
    def opts(items, cls='', multi=False):
        return f'<div class="wz-opts {cls}"' + (' data-multi="1"' if multi else '') + '>' + ''.join(f'<button type="button" class="wz-o" data-v="{E(v)}" aria-pressed="false">{lab}</button>' for v, lab in items) + '</div>'
    was = [(lab, E(lab)) for k, lab in WZ_WAS if G.svc(k)] + [('Etwas anderes', 'Etwas anderes')]
    size = [(x, E(x)) for x in WZ_SIZE]
    bez = [(BY[nr]['plz'], f'<b>{BY[nr]["plz"]}</b><small>{E(BY[nr]["name"])}</small>') for nr in ORDER]
    when = [(t, E(t)) for t in TIMING]
    def step(sid, q, hint, body):
        return f'<fieldset class="wz-step" data-s="{sid}" hidden><legend tabindex="-1">{q}</legend><p class="wz-hint">{hint}</p>{body}</fieldset>'
    return ('<div class="wz" id="wz" hidden><div class="wz-top"><p class="wz-count" id="wz-count" aria-live="polite"></p><div class="wz-bar" aria-hidden="true"><i id="wz-fill"></i></div></div>'
            + step('was', 'Was soll gestrichen werden?', 'Mehrere Antworten sind möglich.', opts(was, '', True))
            + step('groesse', 'Wie groß ist die Wohnung?', 'Ungefähr reicht.', opts(size))
            + step('bezirk', 'In welchem Bezirk?', 'Nur der Bezirk, keine Adresse.', opts(bez, 'cols'))
            + step('wann', 'Wann soll es losgehen?', 'Das ist ein Wunsch, keine Zusage.', opts(when))
            + '</div>')

def cta(district=None, ref=None):
    """The one enquiry form shared by every page. district preselects the Bezirk, ref passes a neutral project reference only."""
    opts = ''.join('<option value="%s"%s>%s %s</option>' % (BY[nr]['plz'], ' selected' if district and nr == district['nr'] else '', BY[nr]['plz'], E(BY[nr]['name'])) for nr in ORDER)
    timing = ''.join(f'<option>{t}</option>' for t in TIMING)
    where = f' in {E(district["name"])}' if district else ''
    h2 = 'Ähnliches Projekt anfragen' if ref else f'Besichtigung{where} anfragen'
    info = [f'<li>{E(C["street"])}, {C["zip"]} Wien</li>'] if (C.get('visit') or B.demo) else []
    if B.contact:
        info = [f'<li><a href="mailto:{C["email"]}">{C["email"]}</a></li>'] + ([f'<li>{C["hours"]}</li>'] if C.get('hours') else []) + info
    note = '' if B.contact and not B.draft and not B.demo else ('<p class="note">In dieser Vorschau sendet das Formular nichts. Öffnungszeiten trägt der Betrieb nach der Freigabe ein.</p>' if B.demo else '<p class="note">Entwurf: Telefon, E-Mail und Zeiten trägt der Betrieb nach der Freigabe ein.</p>')
    refhtml = ''
    if ref:
        refhtml = f'<p class="ref" id="f-ref-t">Bezug: Projekt „{E(ref["title"])}“</p><input type="hidden" id="f-ref" name="ref" value="{E(ref["title"])}">'
    live = bool(C.get('endpoint')) and not B.demo
    mailto = '' if B.demo else f' data-mailto="{E(C["email"] or "")}"'
    action = f' action="{E(C["endpoint"])}" method="post" data-endpoint="{E(C["endpoint"])}"' if live else ''
    submit = 'Anfrage ansehen' if B.demo else ('Anfrage senden' if live else 'E-Mail-Programm öffnen')
    hidden = ('<div class="hp" aria-hidden="true"><label>Bitte leer lassen<input name="kontakt_zweit" tabindex="-1" autocomplete="off"></label></div>'
              '<input type="hidden" name="idem" id="f-idem"><input type="hidden" name="token" id="f-token"><input type="hidden" name="calc" id="f-calc">') if live else ''
    nopr = '<p class="est-n">Mitgeschickt werden nur Ihre Angaben, kein Preis.</p>' if B.priced else ''
    fallback = '<p id="f-fallback" class="f-fallback" hidden><button type="button" class="btn ghost" id="f-mail">E-Mail-Programm öffnen</button></p>' if (live and C.get('email')) else ''
    nojs = ('<noscript><p class="note">Ohne JavaScript: Schreiben Sie dem Werner an <a href="mailto:%s">%s</a>%s.</p></noscript>' % (C['email'], C['email'], f' oder rufen Sie an: <a href="tel:{TEL}">{C["phone_show"]}</a>' if C.get('phone_show') else '')) if (not B.demo and not live and C.get('email')) else ''
    wa = ''
    if C.get('whatsapp') and not B.demo:
        greet = 'Hallo, ich möchte Fotos für eine Anfrage schicken.'
        wa = (f'<div class="wa"><a class="btn ghost" href="https://wa.me/{C["whatsapp"]}?text={quote(greet)}" rel="noopener" target="_blank">Fotos per WhatsApp schicken</a>'
              '<p class="small">WhatsApp öffnet sich erst nach Ihrem Klick. Die Fotos hängen Sie dort selbst an. Name, Adresse und Rechnerangaben werden nicht übertragen.</p></div>')
    lead = 'Kurz beschreiben, was gestrichen werden soll – der Werner meldet sich und sieht sich die Räume vor Ort an.'
    return f'''<section class="band cta" id="kontakt" aria-labelledby="cta-h"><div class="in">
<div class="cta-text">
<h2 id="cta-h">{h2}</h2>
<p>{lead}</p>
{call_el('big', 'Anrufen', number=True)}
<ul class="cinfo">{''.join(info)}</ul>
{note}
</div>
<div class="enq">
<form id="anfrage" novalidate{action}{mailto}>
<div class="est" id="est" hidden>
<p class="est-h"><span>Aus dem Rechner · wird mitgeschickt</span><button type="button" class="est-rm" id="est-rm">Entfernen</button></p>
<p class="est-p" id="est-p"></p>
<p class="est-d" id="est-d"></p>
{nopr}<a class="est-edit" href="index.html#preise">Im Rechner ändern</a>
</div>
<p class="noest" id="noest">Sie können auch ohne Rechner direkt anfragen.</p>
{refhtml}
{wizard(district)}
<div class="cstep"><h3 class="wz-q" tabindex="-1">Wie erreichen wir Sie?</h3><p class="wz-hint wz-q2">Name und Telefonnummer oder E-Mail-Adresse.</p>
<div class="row2"><label for="f-name">Name<input id="f-name" name="name" autocomplete="name" maxlength="100" required aria-describedby="e-name"></label>
<label for="f-kontakt">Telefon oder E-Mail<input id="f-kontakt" name="kontakt" autocomplete="off" inputmode="email" maxlength="120" required aria-describedby="e-kontakt"></label></div>
<p class="field-err" id="e-name" role="alert"></p><p class="field-err" id="e-kontakt" role="alert"></p></div>
<div class="classic"><div class="row2"><label for="f-bezirk">Bezirk (optional)<select id="f-bezirk" name="bezirk"><option value="">Bitte wählen</option>{opts}</select></label>
<label for="f-zeit">Wann? (optional)<select id="f-zeit" name="zeit"><option value="">Noch offen</option>{timing}</select></label></div>
<label for="f-text">Was soll gemacht werden?<textarea id="f-text" name="text" maxlength="2000" placeholder="z. B. 2-Zimmer-Altbau, Wände und Decken weiß, Einzug Anfang März"></textarea></label></div>
{hidden}<p class="small wz-priv">Ihre Angaben werden nur für diese Anfrage verwendet. <a href="impressum.html#datenschutz">Datenschutz</a></p><button class="btn" type="submit" id="f-submit">{submit}</button>
<div class="wz-nav" id="wz-nav" hidden><button type="button" class="linkbtn wz-back" id="wz-back">Zurück</button><button type="button" class="btn ghost wz-next" id="wz-next">Überspringen</button></div>
<p id="status" role="status" aria-live="polite"></p>{fallback}{nojs}
</form>
<section class="sent" id="danke" hidden tabindex="-1" aria-labelledby="danke-h"><h3 id="danke-h">Danke, Ihre Anfrage ist angekommen</h3><p id="danke-t"></p><a class="btn ghost" href="index.html">Zur Startseite</a></section>
{wa}
<section class="preview" id="vorschau" hidden tabindex="-1" aria-labelledby="pv-h">
<h3 id="pv-h">So käme Ihre Anfrage beim Werner an</h3>
<p class="pv-flag">Vorschau · Es wurde nichts versendet.</p>
<dl class="pv" id="pv-list"></dl>
<p class="small" id="pv-n" hidden>Die Preisspanne aus dem Rechner würde nicht mitgeschickt, nur Ihre Angaben.</p>
<button type="button" class="btn ghost" id="pv-back">Angaben ändern</button>
</section>
</div>
</div></section>
'''

def footer(prefix=''):
    dl = ''.join(f'<li><a href="{BY[n]["slug"]}.html">{BY[n]["plz"]} {E(BY[n]["name"])}</a></li>' for n in ORDER)
    pre = (f'<li><a href="index.html#preise">{calc_nav()}</a></li>')
    sv = ('<li><a href="index.html#leistungen">Wohnung ausmalen</a></li><li><a href="index.html#leistungen">Altbau &amp; Stuck</a></li>' + pre
          + ''.join(f'<li><a href="{x["slug"]}.html">{E(x["menu"])}</a></li>' for x in EXTRA))
    for p in exported_projects():
        sv += f'<li><a href="{p["slug"]}.html">{E(p["title"])}</a></li>'
    lines = [f'<strong>Malerei der Werner</strong><br>{C["title"]} {E(C["owner"])}<br>', f'{E(C["street"])}<br>{C["zip"]} {C["city"]}, Österreich']
    if B.contact:
        lines.append(f'<br><a href="tel:{TEL}">{C["phone_show"]}</a><br><a href="mailto:{C["email"]}">{C["email"]}</a>')
    hours = f'<p class="f-hours">Erreichbar {C["hours"]}</p>' if B.contact and C.get('hours') else ''
    links = f'<a href="{C["maps"]}" rel="noopener">Route planen</a> · ' if (C.get('visit') and not B.demo) else ''
    legal = '<a href="impressum.html">Impressum</a> · <a href="impressum.html#datenschutz">Datenschutz</a> · <a href="impressum.html#barrierefreiheit">Barrierefreiheit</a>'
    if not B.noindex: legal += ' · <a href="sitemap.xml">Sitemap</a> · <a href="llms.txt">llms.txt</a>'
    return f'''{marquee()}<footer class="foot"><div class="in">
<div class="f-nap">
<a class="brand" href="index.html"><img class="ink" src="assets/werner-head.webp" alt="" width="44" height="44"><span>Malerei der Werner</span></a>
<address>
{''.join(lines)}
</address>
{hours}
<p class="f-links">{links}<a href="{C['wko']}" rel="noopener">WKO Firmen A–Z</a></p>
<p class="f-small">{'Maler und Tapezierer, Lackierer, Vergolder und Staffierer' if (not G.active or (G.svc('lackieren') and G.svc('vergolden'))) else 'Maler und Tapezierer'} · GISA {C['gisa']}</p>
</div>
<nav class="f-col" aria-label="Leistungen"><h3>Leistungen</h3><ul>{sv}</ul></nav>
<nav class="f-col f-dist" aria-label="Bezirke"><h3>Maler in Wien – alle Bezirke</h3><ul>{dl}</ul></nav>
<div class="base"><span>© {YEAR} Malerei der Werner, Wien</span><span>{legal}</span></div>
</div></footer>
<div class="toast" id="toast" role="status" aria-live="polite" hidden></div>
<script src="site.js" defer></script>
</body></html>'''

def business():
    d = {'@type': 'HousePainter', '@id': url() + '#business' if C.get('domain') else '#business', 'name': C['name'],
         'address': {'@type': 'PostalAddress', 'streetAddress': C['street'], 'postalCode': C['zip'], 'addressLocality': 'Wien', 'addressRegion': 'Wien', 'addressCountry': 'AT'},
         'sameAs': [C['wko']],
         'areaServed': [{'@type': 'City', 'name': 'Wien'}] + [{'@type': 'AdministrativeArea', 'name': f'Wien {BY[n]["nr"]}. Bezirk – {BY[n]["name"]}', 'postalCode': BY[n]['plz']} for n in ORDER],
         'knowsLanguage': ['de'], 'slogan': C['tagline'],
         'founder': {'@type': 'Person', 'name': C['owner'], 'jobTitle': C['title']},
         'identifier': {'@type': 'PropertyValue', 'propertyID': 'GISA-Zahl', 'value': C['gisa']},
         'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Malerarbeiten', 'itemListElement':
             [{'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': n, 'description': t}} for n, t in SERVICES] +
             [{'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': x['h1'], **({'url': url(x['slug'] + '.html')} if C.get('domain') else {})}} for x in EXTRA]}}
    if C.get('domain'):
        d.update(url=url(), logo=url('assets/icon-512.png'), image=url('assets/og-image.jpg'))
    if B.contact:
        d.update(telephone=C['phone'], email=C['email'])
        if B.priced: d.update(priceRange='€€', currenciesAccepted='EUR')
    return d

def tip_block(t, btn):
    if not t: return ''
    return f'<section class="band pt0"><div class="in"><div class="tip"><h2>{E(t[0])}</h2><p>{E(t[1])}</p>' + (f'<a class="btn light" href="index.html#preise">{btn}</a>' if btn else '') + '</div></div></section>'

def faq_schema(items):
    return {'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs(items)]}

def crumbs_schema(name, u):
    return {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': C['name'], 'item': url()}, {'@type': 'ListItem', 'position': 2, 'name': name, 'item': u}]}

# ---------------------------------------------------------------- projects, introduction, process (data driven, hidden when empty)
def read_json(p): return json.load(open(p, encoding='utf-8'))

def is_approved(p):
    c = p.get('consent') or {}
    return p.get('status') == 'approved' and bool(c.get('photos')) and bool(c.get('text')) and bool(c.get('approved_by_both'))

def exported_projects():
    if not hasattr(B, '_projects'):
        path = DATA / 'fixtures' / 'projects.fixture.json' if B.fixture else DATA / 'projects.json'
        B._projects = [p for p in read_json(path)['projects'] if is_approved(p) or (B.demo and p.get('status') == 'planned')] if path.exists() else []
    return B._projects

def exported_statements(p):
    if not is_approved(p): return []
    path = DATA / 'fixtures' / 'statements.fixture.json' if B.fixture else DATA / 'statements.json'
    s = read_json(path) if path.exists() else {'statements': [], 'disclosure': ''}
    items = [x for x in s.get('statements', []) if x.get('status') == 'approved' and x.get('project') == p['id'] and x.get('text')]
    return [(x, s.get('disclosure', '')) for x in items]

def room_panel(key, label, note):
    """An illustration (not a photo) of the planned view; labelled as such in the picture and in the text."""
    return (f'<figure class="pp">{scenes.scene(key)}'
            f'<figcaption><b>{E(label)}</b><span>{E(note)}</span></figcaption></figure>')

def featured(p):
    """Just below the hero: one project, honestly labelled."""
    if is_approved(p) and p.get('pairs'):
        pr = p['pairs'][0]
        return f'''<section class="band feat" id="projekt" aria-labelledby="feat-h"><div class="in">
<p class="eyebrow">Ein Projekt aus der Nähe</p>
<h2 id="feat-h">{E(p["title"])}</h2>
{ba_figure(pr)}
<p class="tl"><a class="tlink" href="{p["slug"]}.html">Ganzes Projekt ansehen</a></p>
</div></section>'''
    panels = ''.join(room_panel(s['key'], s['label'], s['note']) for s in p['plan'])
    return f'''<section class="band feat" id="projekt" aria-labelledby="feat-h"><div class="in">
<p class="eyebrow">{E(p["idea_label"])}</p>
<h2 id="feat-h">{E(p["title"])}</h2>
<p class="lead">{E(p["teaser"])}</p>
<p class="small illus">Die drei Bilder sind Illustrationen, keine Fotos. Echte Fotos folgen mit dem ersten freigegebenen Auftrag.</p>
{pps_html(panels, "Beispiel-Illustrationen: vorher, während, nachher")}
<p class="tl"><a class="tlink" href="{p["slug"]}.html">Geplanten Ablauf ansehen</a></p>
</div></section>'''

def ba_figure(pr):
    b, a = pr['before'], pr['after']
    if (b['w'], b['h']) != (a['w'], a['h']):
        raise SystemExit(f'before/after pair "{pr.get("room")}" must have identical dimensions (same crop and aspect ratio)')
    def img(x, cls):
        return (f'<figure class="{cls}"><img src="{E(x["src"])}" width="{x["w"]}" height="{x["h"]}" alt="{E(x["alt"])}" loading="lazy" decoding="async">'
                f'<figcaption>{E(x["label"])}</figcaption></figure>')
    return (f'<div class="ba" data-ba data-view="vorher"><div class="ba-ctl" hidden role="group" aria-label="Ansicht wählen">'
            f'<button type="button" data-v="vorher" aria-pressed="true">Vorher</button><button type="button" data-v="nachher" aria-pressed="false">Nachher</button></div>'
            f'<div class="ba-views">{img(pr["before"], "ba-before")}{img(pr["after"], "ba-after")}</div>'
            + (f'<p class="ba-cap">{E(pr["room"])}</p>' if pr.get('room') else '') + '</div>')

def werner_section():
    w = read_json(DATA / 'werner.json')
    facts = w.get('facts') or []
    if B.fixture and not facts: facts = ['TESTTEXT · keine echte Angabe über den Werner']
    if B.fixture or (w.get('approved') and facts):
        ok = True
    elif B.demo: ok = False
    else: return ''
    if not ok:     # private demo only: marked placeholder, never shown in production
        return '''<section class="band werner" id="werner" aria-labelledby="w-h"><div class="in w-in">
<img class="ink wh" src="assets/werner-head.webp" alt="" width="120" height="120" loading="lazy">
<div><p class="eyebrow">Entwurf · Angaben fehlen noch</p><h2 id="w-h">Wer ist der Werner?</h2>
<p class="lead">Hier stehen später ein bestätigtes Porträt und ein, zwei geprüfte Angaben zu seiner Arbeit. Bis dahin zeigt die Seite nur die Illustration.</p></div></div></section>'''
    port = w.get('portrait')
    img = (f'<img class="wp" src="{E(port["src"])}" width="{port["w"]}" height="{port["h"]}" alt="{E(port["alt"])}" loading="lazy">' if port else
           '<img class="ink wh" src="assets/werner-head.webp" alt="" width="120" height="120" loading="lazy">')
    lis = ''.join(f'<li>{E(f)}</li>' for f in facts)
    return f'''<section class="band werner" id="werner" aria-labelledby="w-h"><div class="in w-in">{img}
<div><h2 id="w-h">Wer ist der Werner?</h2><ul class="wf">{lis}</ul></div></div></section>'''

def process_section():
    pr = read_json(DATA / 'process.json')
    if not pr.get('approved'): return ''   # shown only once the business has confirmed the steps; no draft box in the demo
    flag = ''
    steps = ''.join(f'<li><b>{E(s["label"])}</b><span>{E(s["text"])}</span></li>' for s in pr['steps'])
    return f'''<section class="band proc" id="ablauf" aria-labelledby="pr-h"><div class="in">{flag}<h2 id="pr-h">So läuft’s ab</h2><ol class="steps">{steps}</ol></div></section>'''

# ---------------------------------------------------------------- pages
def write(name, text):
    (B.out / name).write_text(text, encoding='utf-8')

def home():
    hf = faqs(HOME_FAQ)
    WIEN = 'für ganz Wien' if (not G.active or G.ok('ganz_wien', 'c')) else 'in Wien'
    DESC_SERV = ', '.join(n for n, k in (('Wohnung ausmalen', 'ausmalen'), ('Altbau', 'altbau'), ('Lackieren', 'lackieren'), ('Tapezieren', 'tapezieren')) if G.svc(k))
    schema = {'@context': 'https://schema.org', '@graph': [business(), {'@type': 'WebSite', 'name': C['name'], 'inLanguage': 'de-AT', **({'@id': url() + '#website', 'url': url()} if C.get('domain') else {})}, faq_schema(HOME_FAQ)]}
    if B.priced:
        desc = 'Malerei der Werner aus Ottakring: Maler & Anstreicher {WIEN}. {DESC_SERV}. Preis online schätzen und Besichtigung anfragen.'
        sch = 'Website of a Vienna house-painting business with a hand-drawn mascot of a bearded painter who paints a blue wall with his roller. Visitors read about services, estimate the price with a room calculator, browse all city districts and send an inquiry. Bold blue paint strokes on white, like a friendly local tradesman site.'
    else:
        desc = 'Malerei der Werner aus Ottakring: Maler & Anstreicher {WIEN}. {DESC_SERV}. Projekt beschreiben und Besichtigung anfragen.'
        sch = 'Website of a Vienna house-painting business with a hand-drawn mascot of a bearded painter who paints a blue wall with his roller. Visitors read about services, describe their apartment in a short form, browse all city districts and send an inquiry. Bold blue paint strokes on white, like a friendly local tradesman site.'
    h = head('Malerei der Werner – Maler & Anstreicher in Wien', desc, '', sch, schema)
    serv = ''.join(f'<div><h3>{E(n)}</h3><p>{E(t)}</p></div>' for n, t in SERVICES)
    more = ''.join(f'<li><a href="{x["slug"]}.html">{E(x["menu"])}</a></li>' for x in EXTRA)
    feat = ''.join(featured(p) for p in exported_projects()[:1])
    calc = calc_section(B.priced, '')
    body = f'''{header(True)}
<main id="main">
<section class="band hero"><div class="in">
<div class="hero-text">
<h1>Der freundliche Maler aus Ihrem Grätzl.</h1>
<p class="lead">{hero_lead()}</p>
{acts_html(f'<a class="btn" href="#preise">{calc_label()}</a>')}
</div>
{paint_wall()}
</div></section>
{feat}
<section class="band soft" id="leistungen"><div class="in">
<div class="head2"><h2>Was der Werner für Sie streicht</h2><p class="lead">Innenarbeiten für Mieter, Eigentümer{' und Hausverwaltungen' if G.svc('stiegenhaus') else ''}.</p></div>
<div class="grid">{serv}</div>
</div></section>
{werner_section()}
{calc}
<section class="band soft" id="faq"><div class="in split">
<div><h2>Häufige Fragen zum Ausmalen</h2><p>Kurze Antworten auf das, was Kundinnen und Kunden vor dem ersten Termin am häufigsten fragen.</p></div>
{faq_html(HOME_FAQ)}
</div></section>
{process_section()}
</main>
{cta()}
{footer()}'''
    write('index.html', h + body)

def district(d):
    u = url(d['slug'] + '.html')
    title = f'Maler {d["plz"]} Wien-{d["name"]} – Malerei der Werner'
    desc = f'Maler & Anstreicher in {d["plz"]} Wien-{d["name"]}: Wohnung ausmalen, Altbau, Lackieren. Malerei der Werner – {", ".join(d["graetzl"][:3])} und ganzer {d["nr"]}. Bezirk.'
    schema = {'@context': 'https://schema.org', '@graph': [business(),
        {'@type': 'Service', 'name': f'Malerarbeiten in {d["plz"]} Wien-{d["name"]}', 'serviceType': 'Maler- und Anstreicherarbeiten',
         'provider': {'@id': (url() + '#business') if C.get('domain') else '#business'}, 'description': d['answer'],
         'areaServed': {'@type': 'AdministrativeArea', 'name': f'Wien {d["nr"]}. Bezirk – {d["name"]}', 'postalCode': d['plz'], 'containedInPlace': {'@type': 'City', 'name': 'Wien'}}},
        crumbs_schema(f'Maler {d["plz"]} {d["name"]}', u), faq_schema(d['faq'])]}
    h = head(title, desc, d['slug'] + '.html',
             'Local landing page of a Vienna house-painting business for one city district, with the district number painted large in blue roller strokes. Visitors read which neighbourhoods are covered, typical painting jobs, a local tip and FAQs, and send an inquiry. A tradesman location page.', schema)
    jobs = ''.join(f'<div><h3>{E(a)}</h3><p>{E(b)}</p></div>' for a, b in d['jobs'])
    gz = ''.join(f'<li><span>{E(g)}</span></li>' for g in d['graetzl'])
    near = ''.join(f'<li><a href="{BY[n]["slug"]}.html">Maler {BY[n]["plz"]} {E(BY[n]["name"])}</a></li>' for n in d['near'])
    parts = f'<div><dt>Bezirksteile</dt><dd>{E(", ".join(d["parts"]))}</dd></div>' if d['parts'] else ''
    tipbtn = 'Preis für Ihre Wohnung berechnen' if B.priced else 'Ihre Wohnung beschreiben'
    body = f'''{header()}
<main id="main">
<section class="band hero"><div class="in">
<div class="hero-text">
<nav class="crumbs" aria-label="Brotkrumen"><a href="index.html">Malerei der Werner</a> › Maler {d["plz"]} {E(d["name"])}</nav>
<h1>Maler in {d["plz"]} Wien – {E(d["name"])}</h1>
<p class="lead">{E(d["intro"])}</p>
{acts_html(f'<a class="btn" href="index.html#preise">{calc_label()}</a>')}
<dl class="facts">
<div><dt>Bezirk</dt><dd>{d["plz"]} Wien, {d["nr"]}. Bezirk</dd></div>
{parts}
<div><dt>Typische Gebäude</dt><dd>{E(d["buildings"])}</dd></div>
</dl>
</div>
{wall(f'<div class="num">{d["nr"]}.<small>{E(d["name"])}</small></div>')}
</div></section>

<section class="band soft"><div class="in split">
<div><h2>Kurz gesagt</h2></div>
<div><p class="lead strong">{E(d["answer"])}</p>
<p>Unterwegs in ganz {E(d["name"])}, unter anderem hier:</p>
<ul class="chips">{gz}</ul></div>
</div></section>

<section class="band"><div class="in">
<h2>Typische Aufträge in {E(d["name"])}</h2>
<div class="jobs">{jobs}</div>
</div></section>

{tip_block(d["tip"], tipbtn)}

<section class="band soft"><div class="in split">
<div><h2>Fragen aus {E(d["name"])}</h2>
<p>Auch in der Nähe:</p><ul class="chips">{near}</ul></div>
{faq_html(d["faq"])}
</div></section>
</main>
{cta(d)}
{footer()}'''
    write(d['slug'] + '.html', h + body)

def landing(p):
    u = url(p['slug'] + '.html')
    schema = {'@context': 'https://schema.org', '@graph': [business(),
        {'@type': 'Service', 'name': p['h1'], 'description': p['answer'], 'provider': {'@id': (url() + '#business') if C.get('domain') else '#business'},
         'areaServed': {'@type': 'City', 'name': 'Wien'}},
        crumbs_schema(p['menu'], u), faq_schema(p['faq'])]}
    h = head(p['title'] + ' | Malerei der Werner', p['desc'], p['slug'] + '.html',
             'Service landing page of a Vienna painting business for one craft, with the craft name painted large in blue roller strokes. Visitors read what the service covers, a practical tip and FAQs, and send an inquiry. A tradesman service page.', schema)
    items = ''.join(f'<div><h3>{E(a)}</h3><p>{E(b)}</p></div>' for a, b in p['items'])
    others = ''.join(f'<li><a href="{x["slug"]}.html">{E(x["menu"])}</a></li>' for x in EXTRA if x is not p)
    color = f' style="color:{p["color"]}"' if p.get('color') else ''
    home_link = 'zur Startseite mit Preisrechner' if B.priced else 'zur Startseite'
    body = f'''{header()}
<main id="main">
<section class="band hero"><div class="in">
<div class="hero-text">
<nav class="crumbs" aria-label="Brotkrumen"><a href="index.html">Malerei der Werner</a> › {E(p["menu"])}</nav>
<h1>{E(p["h1"])}</h1>
<p class="lead">{E(p["intro"])}</p>
{acts_html(f'<a class="btn" href="index.html#preise">{calc_label()}</a>')}
<dl class="facts">
<div><dt>Firmensitz</dt><dd>{E(C["street"])}, {C["zip"]} Wien</dd></div>
{('<div><dt>Gewerbe</dt><dd>Maler und Tapezierer, Lackierer, Vergolder und Staffierer, Schilderherstellung</dd></div>') if (not G.active or (G.svc('vergolden') and G.svc('schilder'))) else ''}
</dl>
</div>
{wall(f'<div class="num word"{color}>{E(p["word"])}</div>')}
</div></section>
<section class="band soft"><div class="in split">
<div><h2>Kurz gesagt</h2></div>
<div><p class="lead strong">{E(p["answer"])}</p></div>
</div></section>
<section class="band"><div class="in">
<h2>Was dazugehört</h2>
<div class="jobs">{items}</div>
</div></section>
{tip_block(p["tip"], "")}
<section class="band soft"><div class="in split">
<div><h2>Häufige Fragen</h2>
<p>Hauptsächlich malt der Werner Wohnungen aus – <a href="index.html">{home_link}</a>.</p>
<p>Auch noch im Angebot:</p><ul class="chips">{others}</ul></div>
{faq_html(p["faq"])}
</div></section>
</main>
{cta()}
{footer()}'''
    write(p['slug'] + '.html', h + body)

def project_page(p):
    u = url(p['slug'] + '.html')
    planned = not is_approved(p)
    title = p['title'] + ' – Malerei der Werner'
    desc = (p['teaser'] if planned else (p['story'][0] if p.get('story') else p['title']))[:155]
    schema = {'@context': 'https://schema.org', '@graph': [business(), crumbs_schema(p['title'], u)]}
    h = head(title, desc, p['slug'] + '.html', 'Project page of a Vienna painting business showing one apartment: before and after photos in matching views, preparation details and a short account. A tradesman case study.' if not planned else 'Project idea page of a Vienna painting business: three planned views (before, during, after) shown as clearly labelled illustrations of an example room, not photos. Clearly labelled as an idea that has not been carried out yet.', schema)
    ref = {'title': p['title']}
    if planned:
        panels = ''.join(room_panel(s['key'], s['label'], s['note']) for s in p['plan'])
        lis = ''.join(f'<li><b>{E(s["label"])}</b> – {E(s["note"])}</li>' for s in p['plan'])
        main = f'''<section class="band hero"><div class="in">
<div class="hero-text">
<nav class="crumbs" aria-label="Brotkrumen"><a href="index.html">Malerei der Werner</a> › Projekt</nav>
<p class="eyebrow">{E(p["idea_label"])}</p>
<h1>{E(p["title"])}</h1>
<p class="lead">{E(p["teaser"])}</p>
{acts_html(f'<a class="btn" href="index.html#preise">{calc_label()}</a>')}
</div>
{wall('<div class="num word">Idee</div>')}
</div></section>
<section class="band soft" id="ablauf-plan"><div class="in">
<h2>So soll das Projekt gezeigt werden</h2>
<p class="lead">Es gibt noch keine Fotos und keinen ausgeführten Auftrag. Die Bilder hier sind Illustrationen eines Beispiel-Zimmers, keine Fotos der Arbeit. Sie zeigen, in welchen drei Ansichten später das echte Projekt stehen wird.</p>
{pps_html(panels, "Beispiel-Illustrationen: vorher, während, nachher")}
<ul class="plan">{lis}</ul>
</div></section>'''
    else:
        pairs = ''.join(ba_figure(x) for x in p['pairs'])
        det = ''.join(f'<figure><img src="{E(x["src"])}" width="{x["w"]}" height="{x["h"]}" alt="{E(x["alt"])}" loading="lazy" decoding="async"><figcaption>{E(x["caption"])}</figcaption></figure>' for x in p.get('details', []))
        story = ''.join(f'<p>{E(t)}</p>' for t in p.get('story', []))
        acc = ''
        for s, disc in exported_statements(p):
            acc += (f'<section class="band soft account" aria-labelledby="acc-h"><div class="in narrow"><h2 id="acc-h">Persönlicher Bericht</h2>'
                    f'<p class="disc"><b>Hinweis:</b> {E(disc)}</p><blockquote>{E(s["text"])}</blockquote>'
                    f'<p class="who">{E(s.get("author", ""))}{", " + E(s["date"]) if s.get("date") else ""}</p></div></section>')
        main = f'''<section class="band hero proj"><div class="in">
<div class="hero-text">
<nav class="crumbs" aria-label="Brotkrumen"><a href="index.html">Malerei der Werner</a> › Projekt</nav>
<h1>{E(p["title"])}</h1>
{('<p class="small">' + E(p["date"]) + '</p>') if p.get("date") else ''}
</div></div></section>
<section class="band pt0"><div class="in">{pairs}</div></section>
{('<section class="band pt0"><div class="in"><h2>Vorbereitung und Details</h2><div class="dets">' + det + '</div></div></section>') if det else ''}
<section class="band soft"><div class="in narrow"><h2>Der Auftrag</h2>{story}</div></section>
{acc}'''
    body = f'''{header()}
<main id="main">
{main}
</main>
{cta(None, ref)}
{footer()}'''
    write(p['slug'] + '.html', h + body)

def privacy_extra():
    parts = []
    if C.get('endpoint') and not B.demo:
        parts.append('<p>Formular: Name, Telefonnummer oder E-Mail-Adresse und Ihre Beschreibung werden über unseren Server per E-Mail an den Betrieb zugestellt und dort nur zur Bearbeitung Ihrer Anfrage verwendet. Der Server speichert die Anfrage nicht und schreibt keine Inhalte in Protokolle.</p>')
    if C.get('whatsapp') and not B.demo:
        parts.append('<p>WhatsApp: Der Link „Fotos per WhatsApp schicken“ öffnet WhatsApp erst nach Ihrem Klick. Es werden dabei keine Angaben aus dem Formular übertragen; Ihre Nachricht unterliegt den Bedingungen von WhatsApp.</p>')
    return ''.join(parts)

def impressum():
    h = head('Impressum und Datenschutz – Malerei der Werner', 'Impressum, Datenschutzerklärung und Hinweise zur Barrierefreiheit von Malerei der Werner, Maler und Anstreicher in Wien.', 'impressum.html',
             'Legal notice, privacy policy and accessibility statement of a Vienna painting business. A plain text page; blanks are marked and are filled in by the business.', {'@context': 'https://schema.org', '@type': 'WebPage', 'name': 'Impressum'})
    blank = '<span class="mut">– noch eintragen –</span>'
    tel = E(C['phone_show'] or C['phone']) if B.contact else blank
    mail = E(C['email']) if B.contact else blank
    uid = E(C['uid']) if C.get('uid') else blank
    host = E(C['hosting']) if C.get('hosting') else blank
    adr = f"{E(C['street'])}, {C['zip']} {C['city']}, Österreich"
    rows = [('Medieninhaber und Diensteanbieter', f"{C['title']} {E(C['owner'])}, Einzelunternehmen"), ('Unternehmensname', 'Malerei der Werner'), ('Anschrift', adr), ('Telefon', tel), ('E-Mail', mail),
            ('Unternehmensgegenstand', 'Maler und Tapezierer, verbunden mit Lackierer, Vergolder und Staffierer; Schilderherstellung (verbundenes Gewerbe)'),
            ('GISA-Zahl', C['gisa']), ('UID-Nummer', uid), ('Berufsbezeichnung', 'Malermeister (verliehen in Österreich)'),
            ('Gewerbebehörde', 'Magistratisches Bezirksamt für den 16. Bezirk, Wien'), ('Kammer', 'Wirtschaftskammer Wien, Landesinnung Maler und Tapezierer'),
            ('Berufsrecht', 'Gewerbeordnung (www.ris.bka.gv.at)')]
    tbl = ''.join(f'<tr><th>{a}</th><td>{b}</td></tr>' for a, b in rows)
    ctrl = f"{C['title']} {E(C['owner'])}, {adr}" + (f", Telefon {tel}, E-Mail {mail}" if B.contact else f", Telefon {blank}, E-Mail {blank}")
    body = f"""{header()}
<main id="main" class="band"><div class="in narrow legal">
<h1>Impressum</h1>
<p>Angaben gemäß § 5 E-Commerce-Gesetz (ECG), § 63 Gewerbeordnung (GewO) und § 25 Mediengesetz.</p>
<table class="imp">{tbl}</table>
<p><strong>Offenlegung nach § 25 Mediengesetz:</strong> Medieninhaber ist {C['title']} {E(C['owner'])}, Sitz in Wien. Grundlegende Richtung der Website: Information über die Leistungen von Malerei der Werner und Möglichkeit zur Kontaktaufnahme.</p>
<p>Die Illustrationen auf dieser Website sind gezeichnet und keine Fotos ausgeführter Arbeiten. Die Schriften Archivo und Figtree stehen unter der SIL Open Font License und werden von dieser Website selbst ausgeliefert.</p>

<h2 id="datenschutz">Datenschutzerklärung</h2>
<p>Wir verarbeiten personenbezogene Daten nur, soweit das für diese Website und die Bearbeitung Ihrer Anfrage nötig ist, und nach der Datenschutz-Grundverordnung (DSGVO), dem Datenschutzgesetz (DSG) und § 165 Telekommunikationsgesetz 2021 (TKG 2021).</p>
<h3>Verantwortlicher</h3>
<p>{ctrl}</p>
<h3>Kein Tracking, keine Cookies, keine fremden Server</h3>
<p>Diese Website verwendet keine Analyse- und Werbedienste, keine Social-Media-Plugins, keine eingebetteten Karten oder Videos und keine Cookies. Schriften, Bilder und Skripte kommen von dieser Website selbst. Ein Einwilligungsbanner ist daher nicht nötig.</p>
<h3>Hosting und Server-Protokolle</h3>
<p>Beim Aufruf der Website verarbeitet der Hosting-Anbieter technisch notwendige Daten, insbesondere Ihre IP-Adresse, Datum und Uhrzeit, die aufgerufene Seite, die übertragene Datenmenge und Angaben zu Ihrem Browser. Das ist nötig, um die Seite auszuliefern und sicher zu betreiben (berechtigtes Interesse, Art. 6 Abs. 1 lit. f DSGVO). Die Speicherdauer bestimmt der Anbieter. Hosting-Anbieter: {host}</p>
<h3>Rechner und Browser-Speicher</h3>
<p>Der Rechner arbeitet in Ihrem Browser. Ihre Eingaben bleiben im Sitzungsspeicher Ihres Browsers (sessionStorage) und werden gelöscht, wenn Sie den Tab schließen. Sie verlassen Ihr Gerät nur, wenn Sie eine Anfrage senden; dann werden Ihre Angaben aus dem Rechner (ohne Preis) mitgeschickt, was Sie im Formular sehen und entfernen können. Das Design richtet sich nach der Uhrzeit auf Ihrem Gerät: hell von Sonnenaufgang bis Sonnenuntergang in Wien, danach dunkel. Dafür wird nichts übertragen. Wenn Sie selbst umschalten, merkt sich Ihr Browser diese Wahl im lokalen Speicher (localStorage) bis zum nächsten Sonnenauf- oder -untergang. Beides dient ausschließlich der von Ihnen gewünschten Funktion und ist nach § 165 Abs. 3 TKG 2021 ohne Einwilligung zulässig. Sie können den Speicher jederzeit in den Browser-Einstellungen löschen.</p>
<h3>Kontaktaufnahme und Anfragen</h3>
<p>Wenn Sie das Formular verwenden, anrufen oder schreiben, verarbeiten wir Ihren Namen, Ihre Telefonnummer oder E-Mail-Adresse und Ihre Angaben zum Projekt (z. B. Bezirk, Art der Arbeiten, Zeitraum, Größe), um Ihre Anfrage zu beantworten und ein Angebot zu erstellen (Art. 6 Abs. 1 lit. b DSGVO, bei Anfragen ohne späteren Auftrag lit. f). Die Angaben im Formular sind freiwillig; ohne Kontaktmöglichkeit können wir nicht antworten. Wir geben Ihre Daten nicht weiter, außer an Dienstleister, die wir für Telefonie und E-Mail brauchen und die an unsere Weisungen gebunden sind. Wir löschen Anfragen, die zu keinem Auftrag führen, spätestens nach 12 Monaten. Bei einem Auftrag bewahren wir Unterlagen so lange auf, wie das Gesetz es verlangt (derzeit bis zu 7 Jahre, § 132 BAO).</p>
{privacy_extra()}
<h3>Externe Links</h3>
<p>Links zu anderen Seiten (zum Beispiel zur Wirtschaftskammer) öffnen erst nach Ihrem Klick. Für deren Datenverarbeitung sind die jeweiligen Betreiber verantwortlich.</p>
<h3>Ihre Rechte</h3>
<p>Sie haben das Recht auf Auskunft (Art. 15), Berichtigung (Art. 16), Löschung (Art. 17), Einschränkung der Verarbeitung (Art. 18), Datenübertragbarkeit (Art. 20) und Widerspruch (Art. 21 DSGVO). Wenden Sie sich dazu an die oben genannten Kontaktdaten. Eine automatisierte Entscheidungsfindung findet nicht statt. Wenn Sie meinen, dass die Verarbeitung Ihrer Daten gegen das Datenschutzrecht verstößt, können Sie sich bei der Datenschutzbehörde beschweren: Barichgasse 40–42, 1030 Wien, <a href="https://www.dsb.gv.at" rel="noopener">www.dsb.gv.at</a>, dsb@dsb.gv.at.</p>

<h2 id="barrierefreiheit">Barrierefreiheit</h2>
<p>Wir wollen, dass diese Website für alle gut benutzbar ist, und orientieren uns an den Web Content Accessibility Guidelines (WCAG) 2.2, Stufe AA. Dazu gehören: Bedienung mit der Tastatur und mit Touch, ausreichende Farbkontraste in hellem und dunklem Design, Textalternativen für Bilder, beschriftete Formularfelder mit Fehlermeldungen, Rücksicht auf die Einstellung „Bewegung reduzieren“ und Text, der sich vergrößern lässt. Die Illustrationen sind als solche beschriftet.</p>
<p>Eine vollständige Prüfung nach WCAG durch Dritte liegt nicht vor. Wenn Ihnen eine Barriere auffällt oder Sie Inhalte in anderer Form brauchen, schreiben Sie oder rufen Sie an: {mail}, Telefon {tel}. Wir antworten möglichst innerhalb von zwei Wochen und suchen eine Lösung.</p>
<p class="note">{'Stand: ' + ['Jänner','Februar','März','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'][datetime.date.today().month - 1] + ' ' + str(datetime.date.today().year) + '. ' + ('' if B.contact else 'Felder mit „noch eintragen“ ergänzt der Betrieb mit seinen bestätigten Angaben, bevor die Website veröffentlicht wird.')}</p>
</div></main>
{cta()}
{footer()}"""
    write('impressum.html', h + body)

def start_page():
    """Landing page for the flyer QR code (start.html; serve it as /start). Mobile first, one decision per screen, correct for both pricing modes."""
    h = head('Wohnung ausmalen lassen? – Malerei der Werner', 'Wohnung ausmalen lassen? Hier geht es direkt zur Anfrage bei Malerei der Werner in Wien.', 'start.html',
             'Short landing page for the flyer QR code of a Vienna painting business: one headline and big buttons to describe the project or call.', {'@context': 'https://schema.org', '@graph': [business()]})
    h = h.replace('content="index,follow"', 'content="noindex,follow"')          # campaign entry, the home page is the indexed page
    first = f'<a class="btn" href="index.html#preise">{calc_label()}</a>' if B.priced else '<a class="btn" href="index.html#preise">Projekt beschreiben</a>'
    body = f'''{header()}
<main id="main" class="band start"><div class="in narrow">
<h1>Wohnung ausmalen lassen?</h1>
<p class="lead">{'In einer Minute eine Preisschätzung bekommen oder gleich die Besichtigung anfragen.' if B.priced else 'Kurz beschreiben, was gestrichen werden soll. Der Werner meldet sich.'}</p>
{acts_html(first, 'acts stack')}
{('<p class="small">Fotos schicken geht auch per WhatsApp – siehe unten.</p>') if C.get('whatsapp') and not B.demo else ''}
</div></main>
{cta()}
{footer()}'''
    write('start.html', h + body)

def thanks():
    """Landing page after a form POST without JavaScript (POST-redirect-GET): no personal data in the URL, never indexed."""
    h = head('Danke für Ihre Anfrage – Malerei der Werner', 'Ihre Anfrage ist beim Werner angekommen.', 'danke.html', 'Confirmation page after an enquiry was sent.', {'@context': 'https://schema.org', '@type': 'WebPage', 'name': 'Danke'})
    h = h.replace('content="index,follow"', 'content="noindex,nofollow"')
    body = f'''{header()}
<main id="main" class="band"><div class="in narrow">
<h1>Danke, Ihre Anfrage ist angekommen</h1>
<p>Das ist eine Anfrage, noch kein Angebot. Der Werner meldet sich bei Ihnen.</p>
<p><a class="btn ghost" href="index.html">Zur Startseite</a></p>
<div id="kontakt"><p>Wenn es eilt, rufen Sie am besten an:</p>{call_el('big', 'Anrufen', number=True)}</div>
</div></main>
{footer()}'''
    write('danke.html', h + body)

# ---------------------------------------------------------------- llms + seo files (public builds only)
def llms_area():
    if not G.active or (G.ok('ganz_wien', 'c')): return ' und arbeitet in allen 23 Wiener Bezirken' 
    if G.districts not in (None, 'all'): return ' und arbeitet in ' + ', '.join(f'{BY[n]["plz"]} {BY[n]["name"]}' for n in ORDER)
    return ''

def llms_gebiet():
    if not G.active or G.ok('ganz_wien', 'c'): return 'Einsatzgebiet: ganz Wien, alle 23 Bezirke'
    if G.districts not in (None, 'all'): return 'Einsatzgebiet: ' + ', '.join(f'{BY[n]["plz"]} {BY[n]["name"]}' for n in ORDER)
    return 'Einsatzgebiet: wird vom Betrieb noch bestätigt'

def llms_services():
    names = [('Wohnungen ausmalen', 'ausmalen'), ('Altbau mit Stuck', 'altbau'), ('Lackierarbeiten (Türen, Türstöcke, Kastenfenster)', 'lackieren'), ('Tapezieren', 'tapezieren'), ('Stiegenhäuser', 'stiegenhaus')]
    return ', '.join(n for n, k in names if G.svc(k))

def llms():
    price_line = ' Auf der Startseite gibt es einen Preisrechner für eine unverbindliche Schätzung (Beispielwerte).' if B.priced else ' Auf der Startseite können Interessenten ihre Wohnung kurz beschreiben und eine Besichtigung anfragen.'
    contact = f'Telefon {C["phone"]}, E-Mail {C["email"]}. ' if B.contact else ''
    L = ['# Malerei der Werner', '',
         f'> Malerei der Werner ist ein Maler- und Anstreicherbetrieb aus Wien-Ottakring{llms_area()}: {llms_services()}. Motto: {C["tagline"]}', '',
         f'Inhaber: {C["title"]} {C["owner"]}. Adresse: {C["street"]}, {C["zip"]} {C["city"]}. GISA-Zahl {C["gisa"]}. {contact}{'Ablauf: Anfrage, Besichtigung vor Ort, schriftliches Angebot, Ausführung, Abnahme.' if G.claim('schriftliches_angebot') else ''}{price_line}', '',
         '## Seiten', f'- [Startseite]({url()}): Leistungen, ' + ('Preisrechner, ' if B.priced else 'Projekt beschreiben, ') + 'häufige Fragen, Kontakt']
    L += ['', '## Bezirksseiten']
    L += [f'- [Maler {BY[n]["plz"]} Wien-{BY[n]["name"]}]({url(BY[n]["slug"] + ".html")}): {BY[n]["summary"]}' for n in ORDER]
    L += ['', '## Leistungen'] + [f'- {n}: {t}' for n, t in SERVICES]
    L += ['', '## Weitere Gewerbe'] + [f'- [{x["h1"]}]({url(x["slug"] + ".html")}): {x["short"]}' for x in EXTRA]
    pj = exported_projects()
    if pj: L += ['', '## Projekte'] + [f'- [{p["title"]}]({url(p["slug"] + ".html")})' for p in pj]
    L += ['', '## Optional', f'- [Ausführliche Fassung für Sprachmodelle]({url("llms-full.txt")})', f'- [Impressum]({url("impressum.html")})', '']
    write('llms.txt', '\n'.join(L))
    F = ['# Malerei der Werner – Maler und Anstreicher in Wien', '', f'> {C["tagline"]}', '', f'Website: {url()}  ', f'Inhaber: {C["title"]} {C["owner"]}  ', f'Adresse: {C["street"]}, {C["zip"]} {C["city"]}  ', f'GISA-Zahl: {C["gisa"]}  ']
    if B.contact: F += [f'Telefon: {C["phone"]}  ', f'E-Mail: {C["email"]}  '] + ([f'Erreichbar: {C["hours"]}  '] if C.get('hours') else [])
    F += [llms_gebiet(), '',
          f'Malerei der Werner ist ein Maler- und Anstreicherbetrieb aus Wien-Ottakring für Innenarbeiten{llms_area()}. Kunden sind Mieterinnen und Mieter, Eigentümer{" und Hausverwaltungen" if G.svc("stiegenhaus") else ""}.', '',
          '## Leistungen'] + [f'- **{n}**: {t}' for n, t in SERVICES]
    F += ['', '## Wovon der Preis abhängt' if B.priced else '## Was den Aufwand bestimmt'] + [f'- **{a}**: {b}' for a, b in FACTORS]
    if B.priced:
        F += ['', 'Übliche Preise in Österreich (öffentliche Richtwerte, keine Preisliste des Betriebs): etwa 8 bis 16 € pro m² gestrichener Wand- und Deckenfläche, in Wien etwas darüber. Wandfläche ist etwa das 2,5- bis 3-Fache der Wohnfläche.']
    F += ['', '## Häufige Fragen'] + sum([[f'### {q}', a, ''] for q, a in faqs(HOME_FAQ)], [])
    for n in ORDER:
        d = BY[n]
        F += [f'## Maler in {d["plz"]} Wien – {d["name"]} ({d["nr"]}. Bezirk)', f'URL: {url(d["slug"] + ".html")}', '', d['answer'], '', d['intro'], '']
        if d['parts']: F.append(f'- Bezirksteile: {", ".join(d["parts"])}')
        F += [f'- Grätzl: {", ".join(d["graetzl"])}', f'- Typische Gebäude: {d["buildings"]}', '', '### Typische Aufträge']
        F += [f'- **{a}**: {b}' for a, b in d['jobs']]
        F += ['', f'### Tipp: {d["tip"][0]}', d['tip'][1], '']
        F += sum([[f'### {q}', a, ''] for q, a in faqs(d['faq'])], [])
    for x in EXTRA:
        F += [f'## {x["h1"]}', f'URL: {url(x["slug"] + ".html")}', '', x['answer'], ''] + [f'- **{a}**: {b}' for a, b in x['items']] + ['', f'### Tipp: {x["tip"][0]}', x['tip'][1], ''] + sum([[f'### {q}', a, ''] for q, a in faqs(x['faq'])], [])
    write('llms-full.txt', '\n'.join(F))
    pages = [''] + [BY[n]['slug'] + '.html' for n in ORDER] + [x['slug'] + '.html' for x in EXTRA] + [p['slug'] + '.html' for p in pj] + ['impressum.html']
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        f'  <url><loc>{url(p)}</loc><lastmod>{TODAY}</lastmod><priority>{"1.0" if p == "" else "0.3" if "impressum" in p else "0.8"}</priority></url>\n' for p in pages) + '</urlset>\n'
    write('sitemap.xml', sm)
    write('robots.txt', f'User-agent: *\nAllow: /\n\n# AI crawlers welcome\nUser-agent: GPTBot\nAllow: /\nUser-agent: ClaudeBot\nAllow: /\nUser-agent: PerplexityBot\nAllow: /\nUser-agent: Google-Extended\nAllow: /\n\nSitemap: {url("sitemap.xml")}\n')

# ---------------------------------------------------------------- fixtures (layout tests only, clearly not photographs)
def fixture_images():
    d = B.out / 'assets' / 'projects'
    d.mkdir(parents=True, exist_ok=True)
    def svg(name, label, fill):
        (d / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1200" width="1600" height="1200"><rect width="1600" height="1200" fill="{fill}"/>'
            '<path d="M0 820h1600M300 820V260l500-120 500 120v560" fill="none" stroke="#2f49e8" stroke-width="6" stroke-dasharray="22 16"/>'
            f'<text x="800" y="1000" font-family="sans-serif" font-size="64" font-weight="700" text-anchor="middle" fill="#151515">TESTBILD · kein Foto · {label}</text></svg>', encoding='utf-8')
    for n, l, f in [('fx-v1.svg', 'Vorher', '#d8d3c8'), ('fx-n1.svg', 'Nachher', '#c9d3ff'), ('fx-v2.svg', 'Vorher 2', '#d8d3c8'), ('fx-n2.svg', 'Nachher 2', '#c9d3ff'), ('fx-d1.svg', 'Detail', '#ece4d6'), ('fx-d2.svg', 'Detail 2', '#ece4d6')]:
        svg(n, l, f)

# ---------------------------------------------------------------- orchestration
def copy_static():
    shutil.copy(HERE / 'static' / 'styles.css', B.out / 'styles.css')
    shutil.copytree(ROOT / 'assets', B.out / 'assets', ignore=shutil.ignore_patterns('flyer-graetzl.webp'))
    core = (HERE / 'calc_core.js').read_text(encoding='utf-8')
    src = (HERE / 'site_src.js').read_text(encoding='utf-8')
    (B.out / 'site.js').write_text(core + '\n' + src, encoding='utf-8')

def safe_clean(out):
    out = out.resolve()
    if DIST.resolve() not in out.parents or (out.name not in TARGETS and out.name != 'presentation'):
        raise SystemExit(f'refusing to delete {out}: not a build directory inside {DIST}')
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)

def build(name):
    set_target(name)
    safe_clean(B.out)
    copy_static()
    home()
    for d in D: district(d)
    for p in EXTRA: landing(p)
    for p in exported_projects(): project_page(p)
    impressum()
    start_page()
    if not B.demo: thanks()
    if B.fixture and exported_projects(): fixture_images()
    if not B.demo: llms()                      # sitemap, llms.txt, llms-full.txt (draft too, to test them)
    if B.noindex: write('robots.txt', 'User-agent: *\nDisallow: /\n')
    n = len(list(B.out.glob('*.html')))
    print(f'{name:17} {n} html pages, pricing={B.pricing}, projects={len(exported_projects())} -> {B.out}')

def build_presentation():
    import presentation
    safe_clean(DIST / 'presentation')
    presentation.build(DIST / 'presentation', ROOT, TODAY)
    print('presentation      -> dist/presentation (private, unlinked)')

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--target', default='all', choices=['all', 'presentation'] + list(TARGETS))
    a = ap.parse_args()
    DIST.mkdir(exist_ok=True)
    if a.target == 'production':
        b = blockers()
        if b:
            print('production build refused – missing confirmed facts:\n  - ' + '\n  - '.join(b)); sys.exit(2)
    names = ['demo', 'demo-details', 'production-draft'] if a.target == 'all' else ([] if a.target == 'presentation' else [a.target])
    for n in names: build(n)
    if a.target in ('all', 'presentation'): build_presentation()
    if a.target == 'all':
        b = blockers()
        print(f'production: BLOCKED ({len(b)} facts missing) – see docs/werner-status.md' if b else 'production: ready to build')
