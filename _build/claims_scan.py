"""Sucht in gebauten Seiten nach Aussagen, die der Betrieb noch nicht freigegeben hat (Prompt 06).
Nutzung: python3 _build/claims_scan.py dist/production-draft   (Exit 1 bei Funden)"""
import glob, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate as G

EXCLUDE = {'impressum.html', 'danke.html'}       # rechtliche Pflichtangaben, nicht als Werbeaussagen geprüft

def units(raw):
    """Textstücke einer HTML-Seite (inkl. JSON-LD), je Block und Satz getrennt."""
    t = re.sub(r'<script(?![^>]*ld\+json)[^>]*>.*?</script>|<style.*?</style>|<svg.*?</svg>', ' ', raw, flags=re.S)
    t = re.sub(r'</(?:p|h\d|li|div|section|dd|dt|summary|details|blockquote|figcaption|td|th|a|button|span)>|<br\s*/?>', '\n', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    out = []
    for line in html.unescape(t).split('\n'):
        for chunk in re.split(r'"\s*,\s*"|"(?:text|name|description)"\s*:\s*"', re.sub(r'\s+', ' ', line).strip()):
            for s in G.split_sentences(chunk):
                if len(s) > 12: out.append(s)
    return out

def scan(dist, approved_claims=(), approved_services=None, all_districts=False):
    gate = G.Gate({'claims_approved': list(approved_claims), 'services_approved': approved_services, 'districts_approved': 'all' if all_districts else None}, True)
    found = {}
    files = sorted(glob.glob(os.path.join(dist, '*.html')) + glob.glob(os.path.join(dist, 'llms*.txt')))
    for f in files:
        name = os.path.basename(f)
        if name in EXCLUDE: continue
        raw = open(f, encoding='utf-8').read()
        for s in (units(raw) if name.endswith('.html') else [x for ln in raw.split('\n') for x in G.split_sentences(ln) if len(x) > 12]):
            for key, kind, test in G.SENTENCE_RULES:
                if not gate.ok(key, kind) and test(s): found.setdefault(key, {}).setdefault(name, set()).add(s[:150])
    return found

if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else 'dist/production-draft'
    res = scan(d)
    for k, pages in res.items():
        print(f'## {k}: {sum(len(v) for v in pages.values())} Stellen auf {len(pages)} Seiten')
        for p, ss in list(pages.items())[:4]:
            for s in list(ss)[:2]: print(f'   {p}: {s}')
    print('OK: keine nicht freigegebenen Aussagen' if not res else f'{len(res)} Aussagearten gefunden'); sys.exit(1 if res else 0)
