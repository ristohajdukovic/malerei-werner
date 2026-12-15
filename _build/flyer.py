"""Privates Layout-Raster für den Aushang (Prompt 06) – ausdrücklich NICHT druckbereit und NICHT scannbar.
Dieses Raster zeigt nur Platz und Reihenfolge: Kopf, Maskottchen, Aufruf, QR-Fläche, Kurz-URL, Abreißzettel.
Es enthält keine erfundene Adresse, Telefonnummer oder URL. Das echte QR-Bild entsteht erst mit tools/make_qr.py,
nachdem Werner die Adresse bestätigt hat und das Ziel erreichbar ist."""

TAB = '<div class="tab"><span>⟦TELEFON⟧</span></div>'
PAGE = '''<!DOCTYPE html>
<html lang="de-AT"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Aushang-Layout (privat, nicht druckbereit) · Malerei der Werner</title>
<style>
@font-face{font-family:Archivo;font-weight:800;src:url(fonts/archivo-latin-800-normal.woff2) format("woff2")}
@font-face{font-family:Figtree;font-weight:600;src:url(fonts/figtree-latin-600-normal.woff2) format("woff2")}
@font-face{font-family:Figtree;font-weight:400;src:url(fonts/figtree-latin-400-normal.woff2) format("woff2")}
*{box-sizing:border-box}body{margin:0;background:#d9d9d9;font-family:Figtree,Arial,sans-serif;color:#000}
.note{max-width:210mm;margin:12px auto;padding:12px 16px;background:#fff;border:3px solid #c00;font-weight:600}
.page{position:relative;width:210mm;height:297mm;margin:12px auto;background:#fff;overflow:hidden;page-break-after:always;display:grid;grid-template-rows:auto auto auto auto auto 1fr auto;justify-items:center;padding:12mm 16mm 0;gap:5mm}
.t1{font:800 30pt/1 Archivo,Arial,sans-serif}.rule{width:100%;border-top:2px solid #000}
.frame{border:3px solid #000;padding:2mm;width:120mm}.frame img{display:block;width:100%;height:auto}
.t2{font:400 28pt/1 Figtree,Arial,sans-serif;letter-spacing:.35em;margin-right:-.35em}
.tag{font:800 14pt/1.2 Archivo,Arial,sans-serif;text-align:center}
.cta{display:grid;grid-template-columns:44mm 1fr;gap:8mm;align-items:center;width:100%;margin-top:2mm}
.qr{width:44mm;height:44mm;border:2px dashed #c00;background:repeating-linear-gradient(45deg,#fff 0 3mm,#fbd 3mm 6mm);display:grid;place-items:center;text-align:center;font:800 9pt/1.2 Archivo,Arial,sans-serif;color:#900;padding:2mm}
.hd{font:800 22pt/1.1 Archivo,Arial,sans-serif}.sub{font:600 13pt/1.3 Figtree,Arial,sans-serif;margin-top:2mm}
.url{margin-top:3mm;font:600 12pt/1.3 Figtree,Arial,sans-serif;border:1.5px dashed #c00;display:inline-block;padding:1.5mm 3mm;color:#900}
.tabs{display:grid;grid-template-columns:repeat(8,1fr);width:calc(100% + 32mm);margin:0 -16mm;height:52mm;border-top:2px dashed #000}
.tab{border-left:1.5px dashed #000;display:grid;place-items:center}.tab:first-child{border-left:0}.tab span{writing-mode:vertical-rl;transform:rotate(180deg);font:600 10pt/1 Figtree,Arial,sans-serif;color:#900}
.wm{position:absolute;inset:0;display:grid;place-items:center;pointer-events:none}.wm b{transform:rotate(-32deg);font:800 40pt/1.1 Archivo,Arial,sans-serif;color:rgba(204,0,0,.28);text-align:center;border:5px solid rgba(204,0,0,.28);padding:6mm 10mm}
.var{position:absolute;top:4mm;right:6mm;font:600 9pt Figtree,Arial,sans-serif;color:#900}
@media print{body{background:#fff}.note{display:none}.page{margin:0}}
@page{size:A4;margin:0}
</style></head><body>
<p class="note">Privates Layout-Raster · nicht druckbereit · die rosa Fläche ist <u>kein</u> QR-Code und lässt sich nicht scannen. ⟦…⟧ sind Platzhalter für Angaben, die der Betrieb noch bestätigen muss. Zwei Varianten: mit Preisrechner (Seite 1) und ohne Preise (Seite 2).</p>
{pages}
</body></html>'''

def _page(variant, sub):
    return f'''<section class="page" aria-label="Aushang, Variante {variant}">
<span class="var">Variante: {variant}</span>
<div class="t1">Malerei</div><div class="rule"></div>
<div class="frame"><img src="werner-sticker.webp" width="900" height="900" alt="Der Werner, gezeichnet: Mann mit Mütze und Bart hält eine Malerrolle"></div>
<div class="t2">der Werner</div>
<div class="tag">Der freundliche Maler aus Ihrem Grätzl.</div>
<div class="cta"><div class="qr">QR-PLATZHALTER<br>NICHT SCANNBAR<br>⟦erst nach bestätigter Adresse⟧</div>
<div><div class="hd">Wohnung ausmalen lassen?</div><div class="sub">{sub}</div><div class="url">Oder im Browser: ⟦KURZ-URL⟧</div></div></div>
<div></div>
<div class="tabs" aria-hidden="true">{TAB * 8}</div>
<div class="wm" aria-hidden="true"><b>ENTWURF<br>NICHT SCANNBAR<br>NICHT DRUCKEN</b></div></section>'''

def build(out, root):
    pages = _page('mit Preisrechner', 'QR scannen, Wohnung beschreiben und in einer Minute den Preis schätzen.') + _page('ohne Preise', 'QR scannen und Projekt anfragen.')
    (out / 'flyer-layout.html').write_text(PAGE.replace('{pages}', pages), encoding='utf-8')
    shutil.copy(root / 'assets' / 'werner-sticker.webp', out / 'werner-sticker.webp')
    (out / 'fonts').mkdir(exist_ok=True)
    for f in ('archivo-latin-800-normal.woff2', 'figtree-latin-600-normal.woff2', 'figtree-latin-400-normal.woff2'):
        shutil.copy(root / 'assets' / 'fonts' / f, out / 'fonts' / f)

import shutil
