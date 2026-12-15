# Malerei der Werner · status log

Date of this run: 2026-12-13. Prompts 01–06 done locally (05 and 06 with placeholders, as instructed). **Nothing was sent, published, registered, verified or deployed.** Prompts 07 and 08 are not started and not authorised.

## Run it
```
./run-demo.sh                      # builds everything, serves http://localhost:8000
python3 _build/build.py            # demo, demo-details, production-draft, presentation  (→ dist/)
python3 _build/build.py --target fixture      # layout test with clearly labelled non-photo fixtures
python3 _build/build.py --target production   # refuses (exit 2) until data/facts.json is confirmed
```
Entry points: `/presentation/` (private, unlinked), `/demo/` (with example prices), `/demo-details/` (no amounts anywhere).

## Layout
- Supplied snapshot (root `*.html`, `llms*.txt`, `sitemap.xml`, `site.js`, `styles.css`) is **untouched**; the original zip is intact.
- Sources: `_build/` (`build.py`, `calc_core.js`, `site_src.js`, `calc_html.py`, `presentation.py`, `data/*.json`, `static/styles.css`), `assets/` (now incl. `assets/fonts/`, OFL files alongside).
- Output only in `dist/<target>`; the build deletes nothing else (guard tested). `site.js` = `calc_core.js` + `site_src.js`; the old `EMAIL` string replacement is gone (mailto address is an escaped `data-mailto` attribute, production only).

## Baseline (prompt 01)
- Original: 30 HTML files (home, 23 districts, 5 trades, Impressum). The old generator reproduced the supplied output byte for byte, except the sitemap `lastmod` date.
- Build is identical on Python 3.11, 3.12, 3.13 (same hash with `WERNER_BUILD_DATE` fixed).
- Rebuilt demo has 31 pages (30 + project idea page). Visual comparison original vs rebuilt (home, 1160, Lackierer, Impressum at 390 and 1440): same structure, hero and look. Differences: demo notice bar, local fonts (original called Google Fonts), hero secondary action is "Besichtigung anfragen" instead of the number, phone buttons explain instead of dial, calculator layout (below).
- Demo mode: `noindex,nofollow`, `robots.txt` disallow, no sitemap/llms, no tel/mailto/WhatsApp/Maps links, no canonical/og to the assumed domain, no analytics. Notice "Entwurf · keine Übermittlung".
- Fonts local (Figtree 400–700, Archivo 800, latin subset, OFL). Zero external requests in all browser tests.

## Calculator (prompt 02)
Reproduced first: stored sample attached on first visit; cleared area left the old quote; 64 m² → 1.940–3.150 € but 65 m² → 1.870–3.040 € (discount applied to the whole area at 200 m² painted).
Fixed: pure `calc_core.js`; **marginal** tiers (first 120 m² of painted surface ×1.00, 120–200 ×0.94, above 200 ×0.88, discount only on the surface inside the tier); explicit flow *input → result → "Mit dieser Schätzung anfragen" → attached summary with "Entfernen"*; an attachment is bound to a fingerprint of the inputs and dies on any change, clear, reset or tampering; state in `sessionStorage` (per site, tab only, memory fallback when storage is off), old `werner-est` / `werner-calc-v1` deleted on load, theme kept, no contact details stored; validation independent of the browser (5–500 m², rooms 0,5–30 m, openings 0–20, comma decimals, blank room = nothing priced, extras-only allowed, openings larger than walls rejected); bars add up to the midpoint (largest-remainder rounding, minimum charge shown as its own row).
Mobile: mode and area first; measuring drawing and steps folded under "Wie messe ich richtig?" (open on ≥960 px); extras under "Zusätzliche Lackierarbeiten"; live range line in the flow, no sticky bar. At 390×844 tapping "Preis berechnen" shows the area field at y=466 px without another scroll (tested).
Modes: example prices (`demo`, label "Beispielpreise · noch nicht vom Betrieb bestätigt") and details-only (`demo-details`): no amounts, days, savings or tax wording anywhere (DOM, HTML, JSON-LD, llms, FAQs checked).

Before / after (node tests/before_after.js):

| Fall | vorher | nachher | Mitte |
|---|---|---|---|
| 55 m² Altbau 3,2 m | 1780–2830 € | 1840–2920 € | +3,3 % |
| 64 m², 2,6 m, bewohnt | 1940–3150 € | 2000–3240 € | +2,9 % |
| 65 m², 2,6 m, bewohnt | 1870–3040 € | 2030–3280 € | +8,1 % |
| 71 m² Altbau | 2150–3430 € | 2310–3670 € | +7,2 % |
| 30 m² Altbau | 1050–1680 € | 1050–1680 € | 0 % |
| 100 m² Altbau | 3000–4780 € | 3160–5020 € | +5,1 % |
| 300 m² Altbau | 8880–14100 € | 9040–14340 € | +1,7 % |

**Why numbers went up:** removing the cliff means the old discount (applied to the whole area) is now earned only on the surface above 120/200 m². The old small-job surcharge (×1.15 under 40 m² painted) was removed because it is not a volume discount and made the curve jump; small jobs are covered by travel/covering 60–120 € and the minimum 250–350 €. If you want typical jobs lower again, lower `wall`/`ceil` rates or the tier factors in `RATES` (top of `_build/calc_core.js`); no other code changes.
Also removed: the "inkl. 20 % USt." statement (VAT status is not known).

**Rate choices Werner must confirm** (all are example values from public ranges, not his prices): wall 8–12 €/m², ceiling 9,5–14 €/m², colour factors 1 / 1,1 / 1,3, prep per m² (0 / 1–2,5 / 3–6 €), wallpaper removal 4–9 €/m², furniture covering 0,8–1,6 €/m², travel + covering 60–120 €, minimum 250–350 €, tiers (120 / 200 m²), height surcharge ×1,1 from 3,4 m, extras (door 140–260, Kastenfenster 180–350, window 70–140, radiator 60–130), working-day model (55 / 45 / 32 m² per day), whether prices include materials and VAT, whether prices are shown at all.

Tests: `node tests/calc.test.js` — every whole area 5–500 m² × 97 option sets (48.112 estimates: finite, low ≤ high, nondecreasing, bars = midpoint), fine sweeps around 40/120/200 m² painted (no jump > 10 €), the 64/65 case, rooms mode, validation. `python3 tests/e2e.py` — 64 browser checks (fresh contact visit, explicit attach, change/clear/reset/reload/district page/tampered storage invalidation, 64→65, malformed inputs, rooms, extras only, storage disabled, details-only, example isolation, no external requests, no console errors).

## Project gallery, introduction, process (prompt 03)
- Data-driven: `_build/data/projects.json` (status `planned` / `draft` / `approved`), `statements.json`, `werner.json`, `process.json`. Only `approved` + photo consent + text consent + both-sides approval reaches a public build; drafts are never exported. Sections, links, nav entries, sitemap and llms entries disappear when empty (tested with approval switched off and in the production-like empty state).
- Demo: "Projektidee · noch nicht ausgeführt" / "Eine Wohnung in Ottakring" right under the hero, three flat illustrations (before / during / after of one example Altbau room, badge "Illustration", stated in the text as not photos), own page `projekt-wohnung-ottakring.html` ending with the shared form ("Bezug: Projekt …" is the only thing passed, never price or dimensions).
- Template for real projects: matched before/after pairs (build fails if dimensions differ), side by side on desktop, keyboard-operable toggle on phones, both stacked without JavaScript, lazy images with dimensions and alt text, detail photos, story, optional personal account with the barter disclosure placed before it (text from `statements.json`, currently empty; no ratings, no review schema).
- "Wer ist der Werner?" and "So läuft's ab": marked drafts in the demo, hidden in production until approved. No facts, years of experience or promises were invented.
- Fixture build (`--target fixture`) uses TESTBILD drawings only for layout checks.
- Screenshots: `docs/screenshots/` (hero, project, contact, calculator at 320/390/768/1440, light and dark; production-empty at 390/1440).

## Phone demonstration (prompt 04)
- `dist/presentation/index.html`: "Ihr Aushang" (flyer) beside "Ihre Website" (phone frame with the live demo), button "Website-Demo öffnen", one-minute German walkthrough, three example paths (with example prices, details-only, planned project page). No QR code (no real URL exists).
- Header phone action stays; hero has two actions only ("Preis berechnen"/"Projekt beschreiben", "Besichtigung anfragen"). Demo phone buttons show a toast, nothing is dialled.
- One shared form on every page: name, phone-or-email (client check), optional district (preselected on district pages), optional timing, description; "Anfrage ansehen" opens a preview "Vorschau · Es wurde nichts versendet." listing only filled fields; no stale amounts. Example path (`?beispiel=preise|details`, demo only): 71 m² Ottakring, held in memory only, banner with "Beispiel beenden", nothing stored, gone after leaving.
- Checks (`python3 tests/a11y.py`, 15): contrast (light/dark), touch targets ≥ 44 px, skip link, focus ring, menu Escape/focus, sticky-header anchors, back navigation, reduced motion, theme persistence.

## Inbox delivery (prompt 05)
- `server/enquiry_app.py`: stdlib WSGI handler. Transports: capture (tests only), SMTP (only with `WERNER_LIVE=1` and complete env config), disabled (default, answers 503). Config comes from environment variables only; nothing secret is in the repo.
- Validation on the server (name, phone or email with shared test vectors, whitelisted district and timing, text length, link count, control and bidi characters), subject built from whitelists, `Reply-To` only for a valid email, customer text indented in the mail.
- Spam: honeypot (error, not fake success), signed token (3 s–12 h), origin check, rate limits (12 POST / 10 min per client hash, 4 accepted / h, 60 / h global; hashed IP in memory only), duplicate protection (idempotency key + content hash).
- The calculator travels as inputs only. Client-supplied prices are never read, the mail contains no amounts.
- Browser form: pending, success (only after the server accepted), error with inputs kept and a "E-Mail-Programm öffnen" fallback, offline, retry after a lost response with the same key. No-JS works (303 to `danke.html` or an error page with kept inputs).
- WhatsApp is hidden unless a number and photo use are confirmed; click-only `wa.me` link with a generic greeting, no form data in the URL.
- Logs hold only id and status. Sample mail: `docs/beispiel-anfrage-mail.txt`. Run and connect: `server/README.md`.
- **Not done and needs Werner:** an authorised live delivery check on real hosting. SMTP was not run.

## Business facts, claims, handover (prompt 06)
- Decisions live in `_build/data/facts.json` (all unconfirmed). `_build/gate.py` filters services, districts and unapproved claims in `production-draft` and `production`; demo targets show everything as a concept.
- `production` refuses to build (exit 2) until: contact facts, services, districts, identity, site visit terms and the claims review are confirmed.
- Unapproved sentences, clauses and list items are removed, not rephrased. Unapproved services disappear from pages, menus, sitemap, llms, form options, structured data. The licence wording in the footer shrinks to "Maler und Tapezierer" until the trades are approved.
- Address appears in the contact box and "Route planen" only if `customers_visit` is true; the legal address stays in the Impressum.
- `_build/claims_scan.py` checks built pages for unapproved claims (draft: clean).
- `start.html` is the flyer destination (noindex, no external requests, both pricing modes, checked at 320–768 px).
- Flyer: `dist/presentation/flyer-layout.html` is a layout grid with hatched "QR-PLATZHALTER · NICHT SCANNBAR" and a watermark. No QR was produced.
- `tools/make_qr.py` refuses without a confirmed domain, non-https, other host, non-200 or wrong page, and verifies by decoding (original, shrunk, blurred). `--test` works on local addresses only and marks its output as a test.
- Checklists generated from code: `docs/werner-freigabe.md` (facts, services, claims with counts and the question to ask Werner, how to record answers, what is off if unanswered) and `docs/werner-uebergabe.md` (domain, email, hosting, Search Console, Google Business Profile without creating or verifying anything, flyer). Regenerate: `python3 _build/freigabe.py`.
- Impressum/Datenschutz remain drafts: UID, Gewerbebehörde, hosting provider, retention and the exact form transport are blank.

## Results at a glance (this run)
calc unit 341.649 assertions · site_check 96 pages 0 problems · e2e 64 · project 25 · a11y 15 · server 18 · enquiry e2e 49 · facts/claims/QR 44 · claims scan on the draft clean.

## Open decisions / not verified
- All business facts are null in `facts.json`; see `docs/werner-freigabe.md`. Rates, VAT wording, minimum job, hours, availability, WhatsApp: unconfirmed.
- Unverified claims are listed with counts in `docs/werner-freigabe.md`; in the draft they are removed.
- The mail fallback in the demo still points at placeholders; the draft shows placeholders labelled as such.
- Risto's surname and contact details for the offer PDFs ("Von:") are still missing.
- Not tested: real phones, Safari/Firefox (Chromium only), screen reader, SMTP, live delivery, a printed and scanned QR.

## Next: prompt 07 (not started, not authorised).

## Kurzer Ablauf (Deutsch, für das Gespräch)
1. `./run-demo.sh`, dann `/presentation/` öffnen. Links der Aushang, rechts die Website im Handy.
2. „Website-Demo öffnen“: Der Roller malt vier Bahnen, dann steht der Werner da.
3. „Preis berechnen“: Wohnfläche eingeben (z. B. 71), die Spanne erscheint. „Mit dieser Schätzung anfragen“ übernimmt sie ins Formular, „Entfernen“ nimmt sie wieder raus.
4. Name und Telefon oder E-Mail eintragen, „Anfrage ansehen“: so käme die Nachricht beim Werner an. Es wird nichts versendet.
5. Zum Vergleich „Nur Angaben, ohne Preise“ und die Projektidee „Eine Wohnung in Ottakring“ zeigen.


## Update 2026-12-15
- Calculator: three steps (Wohnfläche, Gebäudetyp, Türen/Fenster zählen); the separate "Zusätzliche Lackierarbeiten" section was removed from the UI. The price now covers walls and ceilings only, and the note under the calculator says so. The extras logic remains in `calc_core.js` and the server validation but is not reachable from the page.
- Theme: own attribute `data-wtheme` / `data-wset` so the artifact viewer's forced dark mode cannot override the light switch.
