# Anfrage-Handler (Prompt 05)

`enquiry_app.py` ist ein kleiner WSGI-Handler nur mit der Python-Standardbibliothek (Python 3.11+). Er nimmt `POST /anfrage` entgegen, prüft serverseitig und übergibt die Nachricht an einen Transport. **Im Repository ist nichts live geschaltet**: ohne Konfiguration antwortet er mit 503 und einer deutschen Meldung, und die Website zeigt dann den Weg „E-Mail-Programm öffnen“.

## Lokal ausprobieren (nichts wird versendet)
```
python3 _build/build.py
python3 server/dev_server.py --dist dist --port 8000 --show     # Capture-Transport, Nachrichten nur im Terminal
# http://localhost:8000/production-draft/index.html#kontakt
python3 tests/server_test.py && python3 tests/enquiry_e2e.py
```

## Was der Handler macht
| Thema | Umsetzung |
|---|---|
| Pflichtfelder | Name; Telefon **oder** E-Mail. Telefon: `+43 …`, `0043 …`, lokale `0…`-Nummern (werden zu +43 normalisiert), andere Länder mit `+`. Bezirk, Zeit, Beschreibung optional |
| Empfänger/Absender | nur aus Umgebungsvariablen, nie aus dem Formular. `Reply-To` nur bei gültiger E-Mail des Besuchers. Betreff nur aus Whitelist (Bezirk) |
| Grenzen | Body ≤ 24 KB, Name ≤ 100, Text ≤ 2000 Zeichen, höchstens zwei Links, Steuer-/Richtungszeichen werden entfernt, Kundentext wird in der Mail eingerückt |
| Spam | Honeypot (`kontakt_zweit`, Antwort ist ein Fehler, kein Schein-Erfolg), signiertes Token mit Mindestalter 3 s (nur wenn JavaScript es abholt), Origin-Prüfung |
| Rate-Limit | 12 POSTs je 10 min und Client, 4 angenommene je Stunde und Client, 60 je Stunde gesamt; Client nur als HMAC-Hash im Speicher |
| Doppelte Absendung | Idempotenz-Kennung je Formularinhalt und Inhalts-Hash (10 min): zweiter Versuch gibt „bereits angekommen“ zurück, ohne erneut zu senden |
| Preise | Der Browser sendet **nur Eingaben** des Rechners. Der Server prüft sie (Grenzen wie im Rechner) und schreibt sie ohne Beträge in die Mail. Unbekannte Felder wie `price`, `est` werden nie gelesen. Beträge erst, wenn die Sätze bestätigt sind und der Server sie aus den geprüften Eingaben selbst rechnet (Port von `calc_core.js` mit Gleichheitstest) |
| Erfolg | „Danke“ erst nach Annahme durch den Transport. Fehler: 422 (Felder), 429 (Limit), 502 (Transport abgelehnt, erneut versuchbar), 503 (nicht freigeschaltet) |
| Logs | nur Kennung und Status, keine Namen, Nummern, E-Mail-Adressen, Texte oder IPs |
| Ohne JavaScript | `<form action method=post>` funktioniert: Erfolg → 303 auf `/danke.html`, Fehler → Seite mit erhaltenen Eingaben |

## Anschließen (noch offen, braucht Angaben von Werner/Hosting)
1. Hosting klären (nur statisch? Python/WSGI möglich? Mail-Versand über Hoster-SMTP?). Ist kein Python verfügbar, ist die Alternative ein Formular-Dienst eines EU-Anbieters mit Auftragsverarbeitungsvertrag; dann bleibt nur `facts.form_endpoint` anzupassen und die Serverprüfung dort nachzubauen.
2. Als WSGI-App starten (`server.enquiry_app:application`), `/anfrage` und `/anfrage/token` auf derselben Domain wie die Seite (Reverse Proxy), HTTPS.
3. Umgebungsvariablen **nur auf dem Server** setzen: `WERNER_LIVE=1`, `WERNER_TO`, `WERNER_FROM` (Adresse der eigenen Domain, SPF/DKIM beim Mail-Anbieter), `WERNER_SECRET` (≥ 24 Zeichen, zufällig), `WERNER_SMTP_HOST/PORT/USER/PASSWORD`, optional `WERNER_SMTP_SSL=1`, `WERNER_ALLOWED_ORIGINS=https://<domain>`, `WERNER_TRUST_PROXY=1` hinter einem Proxy, `WERNER_PUBLIC_EMAIL`.
4. In `_build/data/facts.json` `form_endpoint` auf `/anfrage` setzen und neu bauen. Ohne `form_endpoint` bleibt die Live-Übermittlung aus und der Button heißt „E-Mail-Programm öffnen“.
5. **Autorisierter Live-Test** durch Werner: eine echte Anfrage von einem Handy, prüfen ob die Mail im Postfach ankommt (nicht im Spam), Reply-To funktioniert, Absenderdomain besteht SPF/DKIM. Das wurde nicht gemacht.
6. Datenschutztext an Hoster, Mail-Versand und (falls aktiv) WhatsApp-Link anpassen; Aufbewahrung: Anfragen liegen nur im Postfach, der Server speichert nichts.

## WhatsApp (optional, standardmäßig aus)
Nur wenn `facts.whatsapp` (z. B. `+436601234567`, eigene Nummer für den Betrieb) **und** `facts.whatsapp_photos: true` gesetzt sind. Dann erscheint „Fotos per WhatsApp schicken“ als zweite Aktion: ein Klick-Link `https://wa.me/<Nummer>?text=<kurzer allgemeiner Gruß>`, ohne Widget, Tracker oder automatisches Öffnen. Name, Adresse, Fotos und Rechnerangaben werden nie in die URL kopiert; die Fotos hängt die Person in WhatsApp selbst an.
