#!/usr/bin/env python3
"""Druckfertigen QR-Code für den Aushang erzeugen – erst NACH bestätigter Adresse und geprüftem Ziel (Prompt 06).

  python3 tools/make_qr.py --url https://<domain>/start --out print/
  python3 tools/make_qr.py --test --url http://127.0.0.1:8000/demo/start.html --out /tmp/qr-test     # nur Funktionstest, nie drucken

Echter Modus verweigert, wenn
  * facts.json keine bestätigte Domain (oder short_url) enthält oder die URL nicht auf genau dieser Domain liegt,
  * die URL nicht mit https:// beginnt,
  * das Ziel nicht erreichbar ist (HTTP 200) oder die erwartete Überschrift fehlt,
  * der erzeugte Code beim Dekodieren (auch verkleinert und leicht unscharf) nicht exakt die URL ergibt.
Danach bleibt Pflicht: auf zwei Handys scannen, Probedruck im echten Format, Foto davon prüfen.
Benötigt:  pip install segno   (Dekodieren: opencv-python)"""
import argparse, json, os, re, sys, urllib.request
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def fail(msg):
    print('ABBRUCH:', msg, file=sys.stderr); sys.exit(2)

def facts():
    with open(os.path.join(ROOT, '_build', 'data', 'facts.json'), encoding='utf-8') as fh: return json.load(fh)

def check_target(url, expect, test):
    u = urlsplit(url)
    if test:
        if u.hostname not in ('127.0.0.1', 'localhost'): fail('--test erlaubt nur 127.0.0.1/localhost')
    else:
        f = facts(); allowed = {urlsplit(x).hostname for x in (f.get('domain'), f.get('short_url')) if x}
        if not allowed: fail('facts.json enthält noch keine bestätigte Domain (domain/short_url). Erst mit Werner klären.')
        if u.scheme != 'https': fail('Die Adresse muss mit https:// beginnen.')
        if u.hostname not in allowed: fail(f'Die Adresse liegt nicht auf der bestätigten Domain ({", ".join(sorted(allowed))}).')
        if u.query or u.fragment or 'localhost' in url: fail('Keine Parameter, Fragmente oder lokalen Adressen in einer gedruckten Adresse.')
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            body = r.read(400_000).decode('utf-8', 'replace'); status = r.status; final = r.geturl()
    except Exception as e:
        fail(f'Das Ziel ist nicht erreichbar ({type(e).__name__}). Erst veröffentlichen/prüfen, dann den Code erzeugen.')
    if status != 200: fail(f'Das Ziel antwortet mit HTTP {status}.')
    if urlsplit(final).hostname != u.hostname: fail(f'Das Ziel leitet auf einen anderen Host weiter ({urlsplit(final).hostname}).')
    if expect and expect not in body: fail(f'Auf der Zielseite fehlt der erwartete Text „{expect}“.')
    return final

def decode_png(path, shrink=None, blur=False):
    import cv2
    img = cv2.imread(path)
    if shrink: img = cv2.resize(img, None, fx=shrink, fy=shrink, interpolation=cv2.INTER_AREA)
    if blur: img = cv2.GaussianBlur(img, (3, 3), 0)
    val, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return val

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--url', required=True); ap.add_argument('--out', default='print'); ap.add_argument('--test', action='store_true')
    ap.add_argument('--expect', default='Wohnung ausmalen lassen?', help='Text, der auf der Zielseite stehen muss')
    a = ap.parse_args()
    try: import segno
    except ImportError: fail('segno fehlt: pip install segno')
    check_target(a.url, a.expect, a.test)
    qr = segno.make(a.url, error='q', boost_error=False)
    os.makedirs(a.out, exist_ok=True)
    tag = 'TEST-NICHT-DRUCKEN' if a.test else 'druckfertig'
    base = os.path.join(a.out, f'qr-{tag}')
    qr.save(base + '.svg', scale=10, border=4, dark='#000000', light='#ffffff', xmldecl=True, svgns=True, title='QR-Code Malerei der Werner', desc=a.url)
    qr.save(base + '.png', scale=12, border=4)
    for label, kw in (('Original', {}), ('verkleinert auf 40 %', {'shrink': .4}), ('verkleinert und unscharf', {'shrink': .35, 'blur': True})):
        got = decode_png(base + '.png', **kw)
        if got != a.url:
            for ext in ('svg', 'png'): os.remove(f'{base}.{ext}')
            fail(f'Dekodieren fehlgeschlagen ({label}): erhalten {got!r}, erwartet {a.url!r}. Es wurde nichts ausgegeben.')
    mods = qr.symbol_size(border=0)[0]
    min_mm = max(25, round(mods * 0.5 + 2 * 4 * 0.5))
    with open(base + '.txt', 'w', encoding='utf-8') as fh:
        fh.write(f'URL: {a.url}\nModule: {mods}x{mods}, Fehlerkorrektur Q, Ruhezone 4 Module\nMindestgröße im Druck: {min_mm} mm Kantenlänge inkl. Ruhezone, besser 30–35 mm\n'
                 f'Maschinell geprüft: Ziel erreichbar (HTTP 200), Dekodierung Original/verkleinert/unscharf = URL\n'
                 + ('NUR FUNKTIONSTEST – NICHT DRUCKEN.\n' if a.test else 'Noch offen: Scan mit zwei Handys, Probedruck im echten Format, Scan des Probedrucks.\n'))
    print(f'OK {base}.svg / .png / .txt  ({mods}x{mods} Module, mindestens {min_mm} mm)')

if __name__ == '__main__': main()
