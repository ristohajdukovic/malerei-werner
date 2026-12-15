# Übergabe-Checkliste (nichts davon wurde ausgeführt)

Alles hier sind Schritte für **Werner oder Risto mit Werners Zustimmung**. Es wurde kein Konto angelegt, nichts veröffentlicht, verifiziert oder verändert.

## 1. Domain, E-Mail, Hosting

| Schritt | Wer | Hinweis |
|---|---|---|
| ☐ Domain festlegen und auf Werners Namen registrieren | Werner | Erst danach `domain` und `short_url` in `facts.json` |
| ☐ Eigene E-Mail-Adresse für Anfragen | Werner | Zugangsdaten nie in den Code, nur als Umgebungsvariablen auf dem Server |
| ☐ Hosting wählen (statisch + kleiner Python-Dienst für `/anfrage`) | Risto | siehe `server/README.md` |
| ☐ HTTPS, Weiterleitung von `www`, `/start` auf `start.html` | Risto | |
| ☐ Autorisierter Livetest: Werner löst eine Anfrage aus und bestätigt den Eingang | Werner + Risto | bisher nur Test mit Capture-Transport |

## 2. Google Search Console

| Schritt | Hinweis |
|---|---|
| ☐ Eigentum der Domain nachweisen | Werners Konto; nicht in seinem Namen anmelden |
| ☐ Sitemap erst nach Veröffentlichung einreichen | Der Prüfentwurf ist `noindex` |

## 3. Google-Unternehmensprofil

| Schritt | Hinweis |
|---|---|
| ☐ Zuerst prüfen, ob es schon ein Profil für den Betrieb gibt | **Kein zweites Profil anlegen**; vorhandenes beanspruchen/Zugang klären |
| ☐ Inhaberzugang für Werner sicherstellen | Verifizierung macht Werner selbst; wird von uns nicht angestoßen |
| ☐ Einsatzgebiet statt öffentlicher Adresse, wenn Kundschaft nicht zur Adresse kommt | Zur Freigabe `customers_visit` |
| ☐ Nur freigegebene Fotos echter Arbeiten | Keine Beispielfotos als echte Aufträge |
| ☐ Neutraler Bewertungslink, nur für echte, unabhängige Kundschaft | Keine Bewertung für den Tausch (Risto), keine Anreize, keine Platzierungsversprechen |

## 4. Aushang

| Schritt | Hinweis |
|---|---|
| ☐ Adresse bestätigt, Seite veröffentlicht und erreichbar | |
| ☐ `python3 tools/make_qr.py --url https://<domain>/start --out print/` | verweigert sonst; prüft Erreichbarkeit und liest den Code zurück |
| ☐ Scan mit zwei Handys, Probedruck im echten Format, Scan des Probedrucks | |
| ☐ `dist/presentation/flyer-layout.html` ist nur ein Raster und **nicht scannbar** | Rosa Fläche ist ein Platzhalter |

## 5. Offen bei Risto

* Nachname und Kontaktdaten neben „Von:“ in den beiden Angebots-PDFs.
