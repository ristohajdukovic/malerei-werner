"""Price calculator section with an isometric measuring drawing."""

def _room_svg():
    O = (226, 24 + 120)
    L = (-168, 97)          # length axis (back-left wall)
    W = (132, 76)           # width axis (back-right wall)
    H = 120                 # height
    def P(l, w, h=0): return (O[0] + L[0] * l + W[0] * w, O[1] + L[1] * l + W[1] * w - H * h)
    def pts(*ps): return ' '.join(f'{x:.1f},{y:.1f}' for x, y in ps)
    B, Lc, Rc, F = P(0, 0), P(1, 0), P(0, 1), P(1, 1)
    Bt, Lt, Rt = P(0, 0, 1), P(1, 0, 1), P(0, 1, 1)
    s = []
    s.append(f'<polygon class="fl" points="{pts(B, Lc, F, Rc)}"/>')
    for i in range(1, 8):  # parquet planks
        a, b = P(0, i / 8), P(1, i / 8)
        s.append(f'<line class="pk" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>')
    s.append(f'<polygon class="wl" points="{pts(Bt, Lt, Lc, B)}"/>')
    s.append(f'<polygon class="wr" points="{pts(Bt, Rt, Rc, B)}"/>')
    # skirting lines
    s.append(f'<polyline class="sk" points="{pts(P(1,0,.05), P(0,0,.05), P(0,1,.05))}"/>')
    # window on left wall
    w1, w2, h1, h2 = .3, .64, .36, .84
    s.append(f'<polygon class="win" points="{pts(P(w1,0,h1), P(w2,0,h1), P(w2,0,h2), P(w1,0,h2))}"/>')
    m = (w1 + w2) / 2
    a, b = P(m, 0, h1), P(m, 0, h2); s.append(f'<line class="fr" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>')
    a, b = P(w1, 0, .62), P(w2, 0, .62); s.append(f'<line class="fr" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>')
    # door on right wall
    d1, d2 = .48, .76
    s.append(f'<polygon class="door" points="{pts(P(0,d1,0), P(0,d2,0), P(0,d2,.74), P(0,d1,.74))}"/>')
    k = P(0, d1 + .04, .36); s.append(f'<circle class="kn" cx="{k[0]:.1f}" cy="{k[1]:.1f}" r="3.5"/>')
    def dim(a, b, off):
        a2 = (a[0] + off[0], a[1] + off[1]); b2 = (b[0] + off[0], b[1] + off[1])
        return (f'<line class="dl" x1="{a2[0]:.1f}" y1="{a2[1]:.1f}" x2="{b2[0]:.1f}" y2="{b2[1]:.1f}" marker-start="url(#ar)" marker-end="url(#ar)"/>'
                f'<line class="ex" x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{a2[0]:.1f}" y2="{a2[1]:.1f}"/><line class="ex" x1="{b[0]:.1f}" y1="{b[1]:.1f}" x2="{b2[0]:.1f}" y2="{b2[1]:.1f}"/>'), ((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2)

    def badge(cx, cy, n, txt, id_, w=112, cls='bd'):
        return (f'<g class="{cls}"><rect x="{cx-w/2:.1f}" y="{cy-15:.1f}" width="{w}" height="30" rx="15"/>'
                f'<circle cx="{cx-w/2+15:.1f}" cy="{cy:.1f}" r="10"/><text class="n" x="{cx-w/2+15:.1f}" y="{cy+4.5:.1f}">{n}</text>'
                f'<text id="{id_}" x="{cx-w/2+31:.1f}" y="{cy+5:.1f}">{txt}</text></g>')

    lu = (-.866 * 20, .5 * 20); wu = (.866 * 20, .5 * 20)
    d, mid = dim(Lc, F, lu); s.append(d); s.append(badge(mid[0] - 40, mid[1] + 28, 1, 'Breite', 'ml-b', w=128))
    d, mid = dim(F, Rc, wu); s.append(d); s.append(badge(mid[0] + 40, mid[1] + 28, 1, 'Länge', 'ml-l', w=128))
    d, mid = dim(Rc, Rt, (26, 0)); s.append(d); s.append(badge(mid[0] + 8, mid[1], 2, 'Höhe', 'ml-h', w=118))
    wc = P(m, 0, .18); s.append(badge(wc[0], wc[1], 3, 'Fenster', 'ml-f', w=108, cls='bd ink'))
    dc = P(0, (d1 + d2) / 2, .4); s.append(badge(dc[0], dc[1], 3, 'Tür', 'ml-t', w=92, cls='bd ink'))
    defs = '<defs><marker id="ar" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 1 L9 5 L0 9 z" fill="#2f49e8"/></marker></defs>'
    return (f'<svg class="room" viewBox="0 0 470 350" role="img" aria-label="Zimmer-Skizze: 1 Länge und Breite am Boden messen, 2 Raumhöhe in einer Ecke, 3 Fenster und Türen zählen">'
            f'{defs}{"".join(s)}</svg>')


_IC = {
    'area': '<svg class="ic" viewBox="0 0 56 44" aria-hidden="true"><rect x="6" y="6" width="38" height="26" rx="2"/><path class="a" d="M6 39h38M6 36v6M44 36v6M49 6v26M46 9l3-3 3 3M46 29l3 3 3-3"/></svg>',
    'bldg': '<svg class="ic" viewBox="0 0 56 44" aria-hidden="true"><path d="M4 40h48"/><rect x="7" y="17" width="12" height="23"/><rect x="22" y="11" width="12" height="29"/><rect x="37" y="6" width="12" height="34"/><path class="a" d="M7 12h12M22 6h12M37 2h12" stroke-dasharray="2 3"/></svg>',
    'open': '<svg class="ic" viewBox="0 0 56 44" aria-hidden="true"><rect x="4" y="8" width="13" height="32"/><circle class="f" cx="14" cy="25" r="1.5"/><rect x="21" y="12" width="15" height="15"/><path d="M28.5 12v15M21 19.5h15"/><rect x="40" y="6" width="12" height="34"/><path d="M40 28h12"/></svg>',
}


def _step(n, key, title, hint, icon):
    return (f'<div class="cs-h"><span class="num" aria-hidden="true">{n}</span>{_IC[icon]}'
            f'<div><h3 id="{key}-h">{title}</h3><p class="small">{hint}</p></div></div>')


def section(priced, call_html):
    """Calculator section. priced=False renders a details-only form: no amounts, days or tax statements anywhere."""
    if priced:
        h2, lead = 'Was kostet Ausmalen? Rechnen Sie selbst.', 'Unverbindliche Schätzung in einer Minute. Den Preis legt der Betrieb nach der Besichtigung fest.'
        badge = '<p class="badge">Beispielpreise · noch nicht vom Betrieb bestätigt</p>'
        rl = 'Geschätzter Preis'
        btn = 'Mit dieser Schätzung anfragen'
        att = 'Ihre Angaben (ohne Preis) werden mit Ihrer Anfrage mitgeschickt.'
        okbox = ('<p class="price" id="r-price"></p><p class="small">Beispielpreise · noch nicht vom Betrieb bestätigt. Inklusive Material, Abdecken und Anfahrt.</p>'
                 '<dl class="rf"><div><dt>Streichfläche</dt><dd id="r-area">–</dd></div><div><dt>Dauer, ein Maler</dt><dd id="r-days">–</dd></div></dl>'
                 '<div class="bars" id="r-bars"></div>')
        hint = 'Wohnfläche eingeben, dann erscheint hier Ihre Schätzung.'
        note = ('Grundlage der Beispielwerte: In Österreich verlangen Maler im Schnitt 8 bis 16 € pro m² gestrichener Fläche, in Wien rund 2 € mehr (Herold). '
                'Große Flächen werden pro m² günstiger: der Abschlag gilt nur für die Fläche über 120 m² und über 200 m². '
                'Wände in Bad und Küche, die meist verfliest sind, rechnen wir nicht voll mit. Der Preis gilt für Wände und Decken; Türen, Fenster und Heizkörper sind nicht enthalten. Die Schätzung ist unverbindlich und ersetzt kein Angebot.')
    else:
        h2, lead = 'Ihre Wohnung beschreiben', 'In einer Minute zusammenstellen, was gestrichen werden soll. Der Werner meldet sich nach Ihrer Anfrage.'
        badge = ''
        rl = 'Ihre Angaben'
        btn = 'Mit diesen Angaben anfragen'
        att = 'Ihre Angaben werden mit Ihrer Anfrage mitgeschickt.'
        okbox = ('<dl class="rf"><div><dt>Streichfläche</dt><dd id="r-area">–</dd></div></dl><ul class="sum" id="r-sum"></ul>')
        hint = 'Fläche eingeben, dann erscheint hier die Zusammenfassung Ihrer Angaben.'
        note = 'Gestrichen wird die Wand- und Deckenfläche, nicht die Bodenfläche. Wände in Bad und Küche, die meist verfliest sind, rechnen wir nicht voll mit. Türen, Fenster und Heizkörper sind nicht eingerechnet. Für die Anfrage reichen ungefähre Maße.'
    short = 'Unverbindliche Schätzung, ersetzt kein Angebot.' if priced else 'Für die Anfrage reichen ungefähre Maße.'
    note_html = f'<p class="note short">{short}</p><details class="basis"><summary>So wird gerechnet</summary><p class="note">{note}</p></details>'
    return f"""<section class="band" id="preise" aria-labelledby="calc-h"><div class="in">
<div class="head2"><h2 id="calc-h">{h2}</h2><p class="lead">{lead}</p></div>
{badge}
<div class="calc" id="calc">
<div class="c-top">
<fieldset class="modes"><legend>Wie wollen Sie rechnen?</legend>
<div class="seg" data-k="mode"><button type="button" data-v="flat">Einfach, nach Fläche</button><button type="button" data-v="rooms">Raum für Raum</button></div></fieldset>
<div class="cs" id="m-flat" role="group" aria-labelledby="s1-h">
{_step(1, 's1', 'Wohnfläche', 'In m², steht im Miet- oder Kaufvertrag. Ungefähr reicht.', 'area')}
<label class="big" for="c-area"><span class="sr">Wohnfläche in m²</span><input id="c-area" type="text" inputmode="decimal" autocomplete="off" placeholder="z. B. 55" aria-describedby="c-area-err c-hint"><em aria-hidden="true">m²</em></label>
<p class="small" id="c-hint">Möglich sind 5 bis 500 m².</p></div>
<div id="m-rooms" hidden>
<div class="cs-h"><span class="num" aria-hidden="true">1</span>{_IC['area']}<div><h3>Räume messen</h3><p class="small">Pro Raum Länge und Breite am Boden, dazu die Fenster und Türen zählen.</p></div></div>
<div id="rooms"></div>
<button type="button" class="add" id="add-room">+ Raum hinzufügen</button>
</div>
<p class="field-err" id="c-area-err" role="alert"></p>
<div class="cs" role="group" aria-labelledby="s2-h">
{_step(2, 's2', 'Gebäude', 'Neubau, Altbau oder hoher Altbau? Das bestimmt die Raumhöhe und damit die Wandfläche.', 'bldg')}
<div class="seg cards" data-k="h">
<button type="button" data-v="2.6"><b>Neubau</b><span>ca. 2,6 m hoch</span><small>Neubau, Gemeindebau</small></button>
<button type="button" data-v="3.2"><b>Altbau</b><span>ca. 3,2 m hoch</span><small>Gründerzeit, vor 1918</small></button>
<button type="button" data-v="3.6"><b>Hoher Altbau</b><span>ab 3,5 m hoch</span><small>Stuck, Kastenfenster</small></button></div></div>
<div class="cs" id="m-open" role="group" aria-labelledby="s3-h">
{_step(3, 's3', 'Türen und Fenster', 'Nur zählen, nicht messen. Ihre Fläche ziehen wir von den Wänden ab.', 'open')}
<div class="ops" id="ops"></div>
<p class="small" id="op-note"></p>
<button type="button" class="linkbtn" id="op-btn"></button></div>
<p class="live" id="live" aria-live="polite"></p>
<div class="exbox" id="c-ex" hidden></div>
</div>
<details class="measure" id="measure"><summary>Was muss ich messen?</summary><div class="m-body">
{_room_svg()}
<div><h3>Das brauchen wir von Ihnen</h3>
<ol class="how">
<li><b>Wohnfläche in m².</b> Steht im Vertrag. Maßband oder Laser nur, wenn Sie Raum für Raum rechnen: Länge und Breite am Boden, auf 10 cm genau.</li>
<li><b>Neubau, Altbau oder hoher Altbau.</b> Neubau hat meist 2,6 m Raumhöhe, Wiener Altbau 3 bis 3,6 m. Im Zweifel hilft ein Blick auf die Tür: Altbautüren sind deutlich höher.</li>
<li><b>Türen und Fenster zählen.</b> Innentüren, Fenster, Balkon- oder Terrassentür. Messen müssen Sie nichts: Wir ziehen typische Größen ab.</li>
</ol>
<div class="tblw"><table class="sizes" id="sizes"><caption>Abgezogene Fläche pro Stück, in m²</caption></table></div>
<p class="small">Kein Maßband zur Hand? Kein Problem: Fläche und Gebäudeart reichen für eine erste Schätzung.</p></div>
</div></details>
<details class="c-rest" id="c-rest" open><summary class="more-h">Genauer rechnen · freiwillig</summary>
<div class="c-more">
<fieldset><legend>Farbe an den Wänden</legend>
<div class="seg" data-k="col"><button type="button" data-v="w">Weiß</button><button type="button" data-v="l">Helle Farbe</button><button type="button" data-v="s">Kräftige Farbe</button></div></fieldset>
<fieldset><legend>Zustand der Wände</legend>
<div class="seg" data-k="cond"><button type="button" data-v="0">Gut</button><button type="button" data-v="1">Löcher &amp; kleine Risse</button><button type="button" data-v="2">Viele Risse, alte Farbe</button></div></fieldset>
<fieldset><legend>Die Wohnung ist</legend>
<div class="seg" data-k="furn"><button type="button" data-v="0">Leer</button><button type="button" data-v="1">Bewohnt, mit Möbeln</button></div></fieldset>
<div class="checks">
<label class="chk" for="c-ceil"><input id="c-ceil" type="checkbox" checked> Decken mitstreichen</label>
<label class="chk" for="c-wp"><input id="c-wp" type="checkbox"> Alte Tapeten entfernen</label>
</div>
<button type="button" class="linkbtn" id="c-reset">Eingaben zurücksetzen</button>
</div></details>
<aside class="result" id="result" aria-labelledby="r-h">
<p class="rl" id="r-h">{rl}</p>
<p class="r-hint" id="r-hint">{hint}</p>
<div id="r-ok" hidden>
{okbox}
<button type="button" class="btn" id="r-send">{btn}</button>
<p class="att" id="r-att" hidden><span>✓ {att}</span> <button type="button" class="linkbtn" id="r-rm">Entfernen</button></p>
</div>
<p class="r-bad" id="r-bad" role="alert" hidden></p>
{call_html}
</aside>
</div>
<div class="mini" id="mini" hidden><span id="mini-t"></span><a class="btn" href="#result">Ansehen</a></div>
{note_html}
</div></section>
"""
