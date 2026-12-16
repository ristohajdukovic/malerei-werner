# Freigabe-Checkliste für Werner (Stand: Prüfentwurf)

Zweck: Nichts, was Werner nicht bestätigt hat, darf auf der Seite stehen. Diese Liste wird mit ihm durchgegangen. Die Antworten kommen in `_build/data/facts.json`; danach `python3 _build/build.py --target production` (verweigert den Bau, solange Pflichtangaben fehlen).

**Wichtig:** Der Prüfentwurf (`production-draft`) zeigt Platzhalter ausdrücklich als Platzhalter und ist für Suchmaschinen gesperrt. Er ist nicht zur Veröffentlichung gedacht. Nichts wurde gesendet, veröffentlicht oder angemeldet.

## 1. Angaben (Pflicht für `production`)

| Thema | Schlüssel in `facts.json` | Frage an Werner | Entscheidung |
|---|---|---|---|
| Name und Inhaber | `identity_confirmed` | Firmenname „Malerei der Werner“, Inhaber, Anschrift und GISA-Zahl stimmen (Impressum). | ☐ bestätigt  ☐ offen |
| Qualifikation | `identity_confirmed` | Welche Berufsbezeichnungen darf der Betrieb nach außen führen (Maler und Tapezierer, verbundene Gewerbe)? Nur bestätigte Wörter werden verwendet. | ☐ bestätigt  ☐ offen |
| Leistungen | `services_approved` | Welche der 11 Leistungen bietet er an (Liste unten)? | ☐ bestätigt  ☐ offen |
| Bezirke | `districts_approved` | In welche Bezirke fährt er? „all“ oder eine Liste wie [16, 17]. | ☐ bestätigt  ☐ offen |
| Zeiten | `hours` | Telefonzeiten / Arbeitszeiten, so wie sie öffentlich stehen dürfen. Leer lassen = nichts anzeigen. | ☐ bestätigt  ☐ offen |
| Kundschaft kommt zur Adresse? | `customers_visit` | Nur wenn ja, erscheinen Adresse im Kontaktfeld und „Route planen“. | ☐ bestätigt  ☐ offen |
| Telefon | `phone / phone_show` | Nummer international (+43 …) und so, wie sie angezeigt werden soll. | ☐ bestätigt  ☐ offen |
| WhatsApp | `whatsapp / whatsapp_photos` | Nur wenn er WhatsApp tatsächlich nutzt und Fotos dort annehmen will. | ☐ bestätigt  ☐ offen |
| Postfach für Anfragen | `email / form_endpoint` | An welche Adresse gehen Anfragen? Zugang nur auf dem Server (siehe server/README.md). | ☐ bestätigt  ☐ offen |
| Domain | `domain` | Welche Adresse ist bestätigt? Erst dann gibt es Canonical, Sitemap und QR-Code. | ☐ bestätigt  ☐ offen |
| Preise | `rates_approved / pricing_visible` | Eigene Sätze (€/m², Zuschläge) bestätigt? Erst dann darf der Preisrechner sichtbar sein. | ☐ bestätigt  ☐ offen |
| Umsatzsteuer | `vat_note` | Wortlaut zu Brutto/Netto/USt. Nicht ableiten, ausdrücklich bestätigen. | ☐ bestätigt  ☐ offen |
| Mindestauftrag | `min_job` | Gibt es einen Mindestauftrag? Betrag oder „keiner“. | ☐ bestätigt  ☐ offen |
| Besichtigung | `site_visit` | Ist Besichtigung vor Ort kostenlos/zu Bedingungen? Wortlaut für die Seite. | ☐ bestätigt  ☐ offen |
| Verfügbarkeit | `—` | Ab wann ist er frei, wie lange ist die Wartezeit? Kommt nur als bestätigter Satz auf die Seite, nie als Zusage. | ☐ bestätigt  ☐ offen |

## 2. Leistungen (`services_approved`)

Nicht freigegebene Leistungen erscheinen nirgends: nicht auf Seiten, in Menüs, Sitemap, `llms.txt`, Formular, Strukturdaten. Aus der Gewerbeberechtigung allein wird keine Leistung abgeleitet.

| Schlüssel | Leistung | Vorkommen in der Demo | Entscheidung |
|---|---|---|---|
| `ausmalen` | Wohnung ausmalen | Menüpunkt / Seite / Formularwahl (nicht per Textsuche gezählt) | ☐ bietet er an  ☐ nicht anbieten |
| `altbau` | Altbau & Stuck | Menüpunkt / Seite / Formularwahl (nicht per Textsuche gezählt) | ☐ bietet er an  ☐ nicht anbieten |
| `spachteln` | Spachteln & Risse | Menüpunkt / Seite / Formularwahl (nicht per Textsuche gezählt) | ☐ bietet er an  ☐ nicht anbieten |
| `lackieren` | Lackieren (Türen, Fenster, Heizkörper) | Menüpunkt / Seite / Formularwahl (nicht per Textsuche gezählt) | ☐ bietet er an  ☐ nicht anbieten |
| `tapezieren` | Tapezieren & Tapeten entfernen | Menüpunkt / Seite / Formularwahl (nicht per Textsuche gezählt) | ☐ bietet er an  ☐ nicht anbieten |
| `schimmel` | Flecken & Schimmel | 68 Textstellen auf 31 Seiten | ☐ bietet er an  ☐ nicht anbieten |
| `uebergabe` | Übergabe & Auszug (Mietwohnung) | 1 Textstellen auf 1 Seiten | ☐ bietet er an  ☐ nicht anbieten |
| `stiegenhaus` | Stiegenhäuser für Hausverwaltungen | 13 Textstellen auf 7 Seiten | ☐ bietet er an  ☐ nicht anbieten |
| `gelaender` | Balkon- und Stiegengeländer lackieren | Menüpunkt / Seite / Formularwahl (nicht per Textsuche gezählt) | ☐ bietet er an  ☐ nicht anbieten |
| `vergolden` | Vergolden & Staffieren | 126 Textstellen auf 31 Seiten | ☐ bietet er an  ☐ nicht anbieten |
| `schilder` | Schilder & Beschriftung | 91 Textstellen auf 31 Seiten | ☐ bietet er an  ☐ nicht anbieten |

## 3. Aussagen (`claims_approved`)

Jede Aussage steht nur auf der Seite, wenn Werner sie ausdrücklich bestätigt. Gezählt in der ungefilterten Demo. Ohne Freigabe werden Sätze, Satzteile und Aufzählungspunkte entfernt (nicht ersetzt).

| Schlüssel | Frage an Werner | Vorkommen | Beispiel | Entscheidung |
|---|---|---|---|---|
| `gewerbe` | Arbeitet der Werner auch für Büros, Kanzleien, Ordinationen und Geschäftslokale? | 10 Stellen auf 7 Seiten | „Im 1. Bezirk malen wir vor allem Altbauwohnungen mit Stuck, Büros, Kanzleien und Ordinationen.“ | ☐ freigeben  ☐ streichen |
| `abends_wochenende` | Arbeitet er für Betriebe abends oder am Wochenende (nach Absprache)? | 4 Stellen auf 4 Seiten | „Gestrichen wird abends oder am Wochenende, damit der Betrieb am nächsten Arbeitstag normal weiterläuft.“ | ☐ freigeben  ☐ streichen |
| `parken` | Kümmert sich der Betrieb selbst um Parken und Anfahrt in den inneren Bezirken? | 40 Stellen auf 10 Seiten | „Muss ich mich ums Parken kümmern?“ | ☐ freigeben  ☐ streichen |
| `schriftliches_angebot` | Bekommen Kundinnen und Kunden nach der Besichtigung immer ein schriftliches Angebot, bevor gearbeitet wird? | 26 Stellen auf 24 Seiten | „Mit dem Preisrechner auf dieser Seite bekommen Sie in einer Minute eine Schätzung (Beispielwerte), nach der Be“ | ☐ freigeben  ☐ streichen |
| `dauer` | Stimmen Zeitangaben wie „drei bis fünf Arbeitstage“, „ein Zimmer an einem Arbeitstag“, „schnell vor Ort“, „Reihenhaus in wenigen Tagen“? | 35 Stellen auf 20 Seiten | „Eine 2- bis 3-Zimmer-Wohnung dauert mit einem Maler in der Regel drei bis fünf Arbeitstage, je nachdem, wie vi“ | ☐ freigeben  ☐ streichen |
| `ganz_wien` | Fährt der Werner wirklich in alle 23 Bezirke („ganz Wien“)? | 68 Stellen auf 31 Seiten | „Maler in allen 23 Wiener Bezirken“ | ☐ freigeben  ☐ streichen |
| `stuckateur` | Gibt es einen Stuckateur, mit dem er bei fehlenden Profilen zusammenarbeitet? | 8 Stellen auf 4 Seiten | „Für komplett fehlende Profile arbeiten wir mit einem Stuckateur zusammen.“ | ☐ freigeben  ☐ streichen |
| `fassade_geruest` | Übernimmt er Außenarbeiten, bei denen Gerüst oder Hubsteiger nötig sind? | 2 Stellen auf 1 Seiten | „Für Außenarbeiten an der Fassade braucht es oft Gerüst oder Hubsteiger – das klären wir bei der Besichtigung.“ | ☐ freigeben  ☐ streichen |
| `abgeben` | Dürfen Kunden Gegenstände (z. B. Bilderrahmen) zum Betrieb bringen? | 2 Stellen auf 1 Seiten | „Kann ich einen alten Rahmen vorbeibringen?“ | ☐ freigeben  ☐ streichen |
| `marktpreise` | Dürfen allgemeine Preisrichtwerte („üblich 8–16 € pro m²“) auf der Seite stehen? | 2 Stellen auf 2 Seiten | „In Österreich liegen die üblichen Preise bei etwa 8 bis 16 € pro m², in Wien etwas darüber.“ | ☐ freigeben  ☐ streichen |
| `material` | Besorgt der Betrieb Materialien wie Tapeten selbst? | 4 Stellen auf 1 Seiten | „Wir besorgen sie gern.“ | ☐ freigeben  ☐ streichen |

## 4. Eintragen

```json
{
  "identity_confirmed": true,
  "services_approved": ["ausmalen", "altbau"],
  "districts_approved": [16, 17],
  "claims_approved": ["schriftliches_angebot"],
  "claims_reviewed": true,
  "site_visit": true
}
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

## Rechtliche Seiten (Impressum, Datenschutz, Barrierefreiheit)

Die Seite `impressum.html` ist ausformuliert (ECG, GewO § 63, MedienG § 25, DSGVO Art. 13, § 165 TKG 2021). Vor der Veröffentlichung muss der Betrieb bestätigen oder ergänzen. Erst danach ist sie vollständig:

| Angabe | Wo | Stand |
|---|---|---|
| Telefon und E-Mail (Pflicht, ECG § 5) | `facts.json` phone, phone_show, email | eingetragen nach Etikett (Foto von Risto, 16.12.2026) ☐ Werner bestätigt |
| UID-Nummer, falls vorhanden | `facts.json` uid | ☐ offen |
| Rechtsform: Einzelunternehmen, nicht im Firmenbuch? (sonst Firmenbuchnummer und -gericht statt GewO § 63) | Impressum, Zeile „Medieninhaber“ | ☐ offen |
| Gewerbebehörde: Magistratisches Bezirksamt für den 16. Bezirk | Impressum | ☐ bitte prüfen |
| Fachgruppe/Landesinnung bei der WK Wien, genaue Bezeichnung | Impressum, Zeile „Kammer“ | ☐ bitte prüfen |
| Hosting-Anbieter (Name, Sitz, Land) | `facts.json` hosting | ☐ offen |
| E-Mail-Anbieter für Anfragen | Datenschutz, Abschnitt Kontaktaufnahme | ☐ offen |
| Aufbewahrung: Vorschlag 12 Monate für Anfragen ohne Auftrag, gesetzliche Frist (7 Jahre, § 132 BAO) bei Aufträgen | Datenschutz | ☐ bestätigen |
| Antwortzeit bei Barrierefreiheits-Meldungen: Vorschlag 2 Wochen | Barrierefreiheit | ☐ bestätigen |

Hinweise: Ein Cookie-Banner ist nicht nötig, solange die Website keine Cookies und keine Analyse- oder Werbedienste nutzt. Das Barrierefreiheitsgesetz (BaFG) nimmt Kleinstunternehmen (unter 10 Beschäftigte, höchstens 2 Mio. € Umsatz) bei Dienstleistungen aus; eine Pflichterklärung braucht diese Website nicht. Die Barrierefreiheits-Seite ist freiwillig und behauptet keine geprüfte Konformität. Ein Rechtsanwalt oder die WKO-Rechtsberatung sollte den Text einmal gegenlesen. Wird die Website bei GitHub Pages gehostet, muss der Hosting-Anbieter (GitHub, USA) im Datenschutz genannt sein: GitHub speichert die IP-Adressen der Besucher.

Domain: Die E-Mail-Adresse auf dem Etikett endet auf `malerei-derwerner.at`. Ob das auch die Adresse der Website wird, ist offen (`facts.json` domain bleibt leer, bis Werner es bestätigt; die frühere Annahme `malerei-werner.at` ist falsch).
