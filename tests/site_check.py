"""Static checks of every generated page.  python3 tests/site_check.py [target ...]"""
import sys, json, re, os
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
ROOT = Path(__file__).resolve().parent.parent
targets = sys.argv[1:] or ['demo', 'demo-details', 'production-draft']
class P(HTMLParser):
    def __init__(s): super().__init__(); s.refs = []; s.ids = set(); s.ld = []; s._ld = False; s.meta = {}; s.title = ''; s._t = False; s.imgs = []
    def handle_starttag(s, tag, a):
        a = dict(a)
        if 'id' in a: s.ids.add(a['id'])
        for k in ('href', 'src'):
            if k in a and tag != 'image': s.refs.append((tag, k, a[k]))
        if tag == 'image' and 'href' in a: s.refs.append((tag, 'href', a['href']))
        if tag == 'script' and a.get('type') == 'application/ld+json': s._ld = True; s.ld.append('')
        if tag == 'meta' and 'name' in a: s.meta[a['name']] = a.get('content', '')
        if tag == 'title': s._t = True
        if tag == 'img': s.imgs.append(a)
    def handle_endtag(s, tag):
        if tag == 'script': s._ld = False
        if tag == 'title': s._t = False
    def handle_data(s, d):
        if s._ld: s.ld[-1] += d
        if s._t: s.title += d
bad = []; total = 0
for t in targets:
    d = Path(os.environ.get('WERNER_DIST') or ROOT / 'dist') / t
    pages = sorted(d.glob('*.html')); parsed = {}
    for f in pages:
        p = P(); p.feed(f.read_text(encoding='utf-8')); parsed[f.name] = p
    for f in pages:
        p = parsed[f.name]; txt = f.read_text(encoding='utf-8'); total += 1
        for tag, k, v in p.refs:
            if v.startswith(('http://', 'https://')):
                if t.startswith('demo') and tag in ('script', 'link', 'img', 'image') : bad.append(f'{t}/{f.name}: external resource {v}')
                continue
            if v.startswith(('tel:', 'mailto:', 'data:')):
                if t.startswith('demo') and v not in ('tel:+436504326505', 'mailto:office@malerei-derwerner.at') and not v.startswith('data:'): bad.append(f'{t}/{f.name}: {v} in demo (only the business phone and e-mail may appear)')
                continue
            u = urlsplit(v); path = unquote(u.path) or f.name
            tgt = d / path
            if not tgt.exists(): bad.append(f'{t}/{f.name}: missing target {v}'); continue
            if u.fragment and tgt.suffix == '.html' and u.fragment not in parsed.get(tgt.name, P()).ids: bad.append(f'{t}/{f.name}: missing fragment {v}')
        for i, raw in enumerate(p.ld):
            try: json.loads(raw)
            except Exception as e: bad.append(f'{t}/{f.name}: JSON-LD #{i} invalid: {e}')
        if 'googleapis' in txt or 'gstatic' in txt or 'wa.me' in txt or 'whatsapp' in txt.lower(): bad.append(f'{t}/{f.name}: external font/WhatsApp reference')
        if t.startswith('demo') and 'noindex' not in txt: bad.append(f'{t}/{f.name}: demo page without noindex')
        if t.startswith('demo') and 'keine veröffentlichte Website' not in txt: bad.append(f'{t}/{f.name}: demo notice missing')
        if t == 'demo-details' and re.search(r'€|(drei|fünf|\d)\s+(bis\s+\w+\s+)?Arbeitstag|Preisrechner|USt', txt): bad.append(f'{t}/{f.name}: price wording in details-only build')
        for im in p.imgs:
            if 'alt' not in im: bad.append(f'{t}/{f.name}: img without alt {im.get("src")}')
        if not p.title.strip(): bad.append(f'{t}/{f.name}: no title')
        if sum(1 for _ in re.finditer(r'<h1[ >]', txt)) != 1: bad.append(f'{t}/{f.name}: expected exactly one h1')
    css = (d / 'styles.css').read_text(encoding='utf-8')
    for m in re.findall(r'url\(([^)]+)\)', css):
        m = m.strip('"\'')
        if m.startswith('http'): bad.append(f'{t}/styles.css: external url {m}')
        elif not (d / m).exists(): bad.append(f'{t}/styles.css: missing {m}')
    for f in ('site.js',):
        if re.search(r'https?://', (d / f).read_text(encoding='utf-8').replace('http://www.w3.org', '')): bad.append(f'{t}/{f}: contains a URL')
    for f in d.glob('*.txt'):
        if t == 'demo-details' and '€' in f.read_text(encoding='utf-8'): bad.append(f'{t}/{f.name}: amounts in details-only text file')
    print(f'{t}: {len(pages)} pages checked')
print(f'{total} pages, {len(bad)} problems')
for b in bad[:40]: print(' -', b)
sys.exit(1 if bad else 0)
