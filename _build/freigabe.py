#!/usr/bin/env python3
"""Erzeugt docs/werner-freigabe.md (Freigabe-Checkliste für Werner) und docs/werner-uebergabe.md (Übergabe-Checkliste)
aus dem Code: Anzahl und Fundstellen der Aussagen werden aus der ungefilterten Demo gezählt, nicht von Hand geschrieben.
  python3 _build/build.py --target demo && python3 _build/freigabe.py"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gate as G, claims_scan as CS

def counts():
    """Alle Fundstellen jeder Aussage/Leistung in der ungefilterten Demo (Gate inaktiv zählt alles)."""
    res = CS.scan(os.path.join(ROOT, 'dist', 'demo'), approved_claims=(), approved_services=[], all_districts=False)
    return res

def block_facts():
    rows = [
        ('Name und Inhaber', 'identity_confirmed', 'Firmenname „Malerei der Werner“, Inhaber, Anschrift und GISA-Zahl stimmen (Impressum).'),
        ('Qualifikation', 'identity_confirmed', 'Welche Berufsbezeichnungen darf der Betrieb nach außen führen (Maler und Tapezierer, verbundene Gewerbe)? Nur bestätigte Wörter werden verwendet.'),
        ('Leistungen', 'services_approved', 'Welche der 11 Leistungen bietet er an (Liste unten)?'),
        ('Bezirke', 'districts_approved', 'In welche Bezirke fährt er? „all“ oder eine Liste wie [16, 17].'),
        ('Zeiten', 'hours', 'Telefonzeiten / Arbeitszeiten, so wie sie öffentlich stehen dürfen. Leer lassen = nichts anzeigen.'),
        ('Kundschaft kommt zur Adresse?', 'customers_visit', 'Nur wenn ja, erscheinen Adresse im Kontaktfeld und „Route planen“.'),
        ('Telefon', 'phone / phone_show', 'Nummer international (+43 …) und so, wie sie angezeigt werden soll.'),
        ('WhatsApp', 'whatsapp / whatsapp_photos', 'Nur wenn er WhatsApp tatsächlich nutzt und Fotos dort annehmen will.'),
        ('Postfach für Anfragen', 'email / form_endpoint', 'An welche Adresse gehen Anfragen? Zugang nur auf dem Server (siehe server/README.md).'),
        ('Domain', 'domain', 'Welche Adresse ist bestätigt? Erst dann gibt es Canonical, Sitemap und QR-Code.'),
        ('Preise', 'rates_approved / pricing_visible', 'Eigene Sätze (€/m², Zuschläge) bestätigt? Erst dann darf der Preisrechner sichtbar sein.'),
        ('Umsatzsteuer', 'vat_note', 'Wortlaut zu Brutto/Netto/USt. Nicht ableiten, ausdrücklich bestätigen.'),
        ('Mindestauftrag', 'min_job', 'Gibt es einen Mindestauftrag? Betrag oder „keiner“.'),
        ('Besichtigung', 'site_visit', 'Ist Besichtigung vor Ort kostenlos/zu Bedingungen? Wortlaut für die Seite.'),
        ('Verfügbarkeit', '—', 'Ab wann ist er frei, wie lange ist die Wartezeit? Kommt nur als bestätigter Satz auf die Seite, nie als Zusage.'),
    ]
    return '\n'.join(f'| {a} | `{k}` | {b} | ☐ bestätigt  ☐ offen |' for a, k, b in rows)

def main():
    found = counts()
    claim_rows = []
    for key, (frage, hinweis) in G.CLAIMS.items():
        pages = found.get(key, {}); n = sum(len(v) for v in pages.values())
        sample = re.sub(r'["{}\[\]]+', '', next((s for ss in pages.values() for s in sorted(ss, key=len)), '')).strip()
        claim_rows.append(f'| `{key}` | {frage} | {n} Stellen auf {len(pages)} Seiten | „{sample[:110]}“ | ☐ freigeben  ☐ streichen |')
    svc_rows = []
    for key, name in G.SERVICES.items():
        pages = found.get(key, {}); n = sum(len(v) for v in pages.values())
        cnt = f'{n} Textstellen auf {len(pages)} Seiten' if n else 'Menüpunkt / Seite / Formularwahl (nicht per Textsuche gezählt)'
        svc_rows.append(f'| `{key}` | {name} | {cnt} | ☐ bietet er an  ☐ nicht anbieten |')
    md = f'''# Freigabe-Checkliste für Werner (Stand: Prüfentwurf)

Zweck: Nichts, was Werner nicht bestätigt hat, darf auf der Seite stehen. Diese Liste wird mit ihm durchgegangen. Die Antworten kommen in `_build/data/facts.json`; danach `python3 _build/build.py --target production` (verweigert den Bau, solange Pflichtangaben fehlen).

**Wichtig:** Der Prüfentwurf (`production-draft`) zeigt Platzhalter ausdrücklich als Platzhalter und ist für Suchmaschinen gesperrt. Er ist nicht zur Veröffentlichung gedacht. Nichts wurde gesendet, veröffentlicht oder angemeldet.

## 1. Angaben (Pflicht für `production`)

| Thema | Schlüssel in `facts.json` | Frage an Werner | Entscheidung |
|---|---|---|---|
{block_facts()}

## 2. Leistungen (`services_approved`)

Nicht freigegebene Leistungen erscheinen nirgends: nicht auf Seiten, in Menüs, Sitemap, `llms.txt`, Formular, Strukturdaten. Aus der Gewerbeberechtigung allein wird keine Leistung abgeleitet.

| Schlüssel | Leistung | Vorkommen in der Demo | Entscheidung |
|---|---|---|---|
{chr(10).join(svc_rows)}

## 3. Aussagen (`claims_approved`)

Jede Aussage steht nur auf der Seite, wenn Werner sie ausdrücklich bestätigt. Gezählt in der ungefilterten Demo. Ohne Freigabe werden Sätze, Satzteile und Aufzählungspunkte entfernt (nicht ersetzt).

| Schlüssel | Frage an Werner | Vorkommen | Beispiel | Entscheidung |
|---|---|---|---|---|
{chr(10).join(claim_rows)}

## 4. Eintragen

```json
{{
  "identity_confirmed": true,
  "services_approved": ["ausmalen", "altbau"],
  "districts_approved": [16, 17],
  "claims_approved": ["schriftliches_angebot"],
  "claims_reviewed": true,
  "site_visit": true
}}
```

* `claims_reviewed: true` heißt: **alle** Aussagen in Abschnitt 3 wurden gefragt (auch die, die gestrichen bleiben).
* Zahlen und Zeiträume („drei bis fünf Arbeitstage“) nur freigeben, wenn Werner sie auch einhalten will.
* Danach: `python3 _build/build.py --target production`, `python3 _build/claims_scan.py dist/production`, `python3 tests/site_check.py production`.

## 5. Nicht bestätigte Aussagen und was deshalb ausgeschaltet ist

| Offen | Folge im Prüfentwurf / in der Produktion |
|---|---|
| Domain nicht bestätigt | Kein Canonical, keine Sitemap-URLs, **kein druckfertiger QR-Code** (`tools/make_qr.py` verweigert) |
| Telefon/E-Mail nicht bestätigt | Produktion verweigert den Bau; Prüfentwurf zeigt gekennzeichnete Platzhalter |
| Eigene Preissätze nicht bestätigt | Preisrechner und Beispielpreise aus; Seiten sagen „Besichtigung/Projekt anfragen“ |
| Kundschaft kommt nicht zur Adresse (oder unbekannt) | Keine Adresse im Kontaktfeld, kein „Route planen“-Link; Adresse nur im Impressum |
| Bezirke/Leistungen nicht entschieden | Prüfentwurf zeigt alles; Produktion verweigert |
| WhatsApp nicht bestätigt | Kein WhatsApp-Knopf |
| Postfach/Endpunkt nicht eingerichtet | Formular fällt auf E-Mail-Programm/Telefon zurück; nichts wird gesendet |
| Wirksame Rezensionen | Keine; keine erfundenen Bewertungen, keine Fotos, die nicht echte Aufträge sind |

## 6. Rechtstexte unvollständig

Impressum und Datenschutz sind **nicht vollständig**, bis Werner liefert: UID-Nummer, zuständige Gewerbebehörde, Hosting-Anbieter, Art der Anfrageübertragung (Postfach/Server), Speicherdauer, Schriftarten (lokal eingebunden), Messaging-Links (WhatsApp). Der Entwurf kennzeichnet diese Stellen sichtbar. Vor Veröffentlichung von einer fachkundigen Stelle prüfen lassen.
'''
    open(os.path.join(ROOT, 'docs', 'werner-freigabe.md'), 'w', encoding='utf-8').write(md)

    handover = '''# Übergabe-Checkliste (nichts davon wurde ausgeführt)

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
'''
    open(os.path.join(ROOT, 'docs', 'werner-uebergabe.md'), 'w', encoding='utf-8').write(handover)
    print('docs/werner-freigabe.md, docs/werner-uebergabe.md')

if __name__ == '__main__': main()
