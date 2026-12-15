"""Private presentation page for showing Werner the flyer-to-website journey on a phone or laptop.
Lives in dist/presentation, outside every site build, linked from nowhere, noindex. No QR code (no real URL exists yet)."""
import shutil

PAGE = '''<!DOCTYPE html>
<html lang="de-AT"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Vorführung · Malerei der Werner (privat)</title>
<link rel="stylesheet" href="../demo/styles.css">
<style>
.pres{max-width:1100px;margin:0 auto;padding:28px var(--gut) 56px;display:grid;gap:36px}
.pres h1{font-size:clamp(28px,6vw,44px)}.pres h2{font-size:clamp(22px,4vw,30px)}
.pair{display:grid;gap:28px;align-items:start}
.pair figure{margin:0;display:grid;gap:10px;justify-items:center}.pair figcaption{font:800 20px "Archivo",sans-serif}
.pair .flyer{width:100%;max-width:380px;border-radius:14px;border:1px solid var(--line)}
.phone{width:min(100%,360px);border:10px solid var(--ink);border-radius:36px;overflow:hidden;background:var(--bg);aspect-ratio:390/760}
.phone iframe{width:390px;height:760px;border:0;transform-origin:0 0;display:block}
.paths{display:grid;gap:12px}.paths a{display:grid;gap:4px;padding:16px 18px;border:2px solid var(--line);border-radius:16px;text-decoration:none;color:var(--ink);min-height:64px}
.paths a:hover,.paths a:focus-visible{border-color:var(--paint)}.paths b{font-size:18px}.paths span{color:var(--mut);font-size:15px}
.walk{margin:0;padding-left:22px;display:grid;gap:8px}
.badge2{display:inline-block;padding:6px 14px;border-radius:999px;background:var(--ink);color:var(--bg);font-weight:700;font-size:14px}
@media(min-width:800px){.pair{grid-template-columns:1fr 1fr}.paths{grid-template-columns:repeat(3,1fr)}}
</style></head><body>
<main class="pres" id="main">
<header><p class="badge2">Privat · nicht verlinkt · nichts wird gesendet</p>
<h1>Vom Aushang zur Anfrage</h1>
<p class="lead">Jemand scannt den Aushang „Der freundliche Maler aus Ihrem Grätzl“ und landet auf der Website. Hier sehen Sie, was dann passiert, und was beim Werner ankommen würde.</p>
<p><a class="btn" href="../demo/index.html">Website-Demo öffnen</a></p></header>
<section class="pair" aria-label="Aushang und Website">
<figure><img class="flyer" src="flyer-graetzl.webp" alt="Der bisherige Aushang von Malerei der Werner: Der freundliche Maler aus Ihrem Grätzl" width="900" height="900"><figcaption>Ihr Aushang</figcaption></figure>
<figure><div class="phone"><iframe id="fr" title="Die Startseite der Website im Handy-Format" src="../demo/index.html" loading="lazy"></iframe></div><figcaption>Ihre Website</figcaption></figure>
</section>
<section aria-labelledby="w-h"><h2 id="w-h">In einer Minute durchklicken</h2>
<ol class="walk">
<li><b>Startseite:</b> Der Roller malt vier Bahnen, dann steht der Werner da. Oben: „Preis berechnen“ und „Besichtigung anfragen“.</li>
<li><b>Rechner:</b> Wohnfläche eingeben, der Rechner zeigt sofort eine Spanne. Wer keinen Preis sehen soll, bekommt stattdessen „Projekt beschreiben“.</li>
<li><b>Anfragen:</b> Mit „Mit dieser Schätzung anfragen“ wandern die Angaben ins Formular, auf Wunsch lässt sich alles wieder entfernen. Anfragen geht auch ohne Rechner.</li>
<li><b>Anfrage ansehen:</b> Zeigt, wie die Nachricht beim Werner ankäme: Name, Telefon oder E-Mail, Bezirk, Zeitraum, Beschreibung und die Rechner-Angaben. Es wird nichts versendet.</li>
</ol></section>
<section aria-labelledby="p-h"><h2 id="p-h">Beispiel ausprobieren</h2>
<p class="small">Erfundene Beispielanfrage: 71 m² Altbau in Ottakring, Wände und Decken. Sie wird nicht gespeichert und verschwindet beim Verlassen.</p>
<div class="paths">
<a href="../demo/index.html?beispiel=preise#kontakt"><b>Mit Beispielpreisen</b><span>Rechner mit Spanne, Anfrage mit angehängter Schätzung. Preise sind noch nicht vom Betrieb bestätigt.</span></a>
<a href="../demo-details/index.html?beispiel=details#kontakt"><b>Nur Angaben, ohne Preise</b><span>Dieselbe Anfrage ohne Beträge, Dauer oder Steuerhinweise.</span></a>
<a href="../demo/projekt-wohnung-ottakring.html"><b>Geplante Projektseite</b><span>„Eine Wohnung in Ottakring“: Projektidee mit Vorher-, Während- und Nachher-Illustrationen (keine Fotos), bis es echte Bilder gibt.</span></a>
</div></section>
</main>
<script>(function(){var f=document.getElementById('fr'),p=f.parentNode;function s(){f.style.transform='scale('+(p.clientWidth/390)+')'}s();addEventListener('resize',s)})()</script>
</body></html>
'''

def build(out, root, today):
    (out / 'index.html').write_text(PAGE, encoding='utf-8')
    shutil.copy(root / 'assets' / 'flyer-graetzl.webp', out / 'flyer-graetzl.webp')
    import flyer; flyer.build(out, root)
    (out / 'robots.txt').write_text('User-agent: *\nDisallow: /\n', encoding='utf-8')
