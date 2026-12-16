# Malerei der Werner – Website (Entwurf, Demo-Stand)

Static site for a Vienna painting business: district pages, price calculator, project page, flyer and QR tools.
Customer-facing text is Austrian German. This is a **demo build**: nothing is sent, nothing is indexed, prices are example values.

## Vorschau online (GitHub Pages)
Nur die Demo wird veröffentlicht, nichts aus `_build`, `tests` oder internen Unterlagen:

1. Repository > Settings > Pages > Source: **GitHub Actions**.
2. Actions > "Vorschau veröffentlichen" > **Run workflow**.
3. Die Adresse erscheint im Lauf, meist `https://<konto>.github.io/<repo>/` (mit Preisen) und `.../ohne-preise/`.

Lokal prüfen: `python3 tools/make_pages.py https://<konto>.github.io/<repo>/` baut den Ordner `site/`. Alle Seiten sind `noindex`, das Formular sendet nichts, Preise sind Beispielwerte.

## Build
    python3 _build/build.py --target all     # demo, demo-details, production-draft, presentation
    # `production` refuses to build until the open facts are confirmed (see the internal notes)

## View locally
    python3 -m http.server 8765 --directory dist
    # then open http://127.0.0.1:8765/demo/  (with example prices) or /demo-details/ (without prices)

## Tests (need the server above on :8765)
    node tests/calc.test.js
    python3 tests/site_check.py
    python3 tests/calc_ui.py
    python3 tests/a11y.py
    python3 tests/e2e.py
    python3 tests/project_test.py
    python3 tests/server_test.py
    python3 tests/enquiry_e2e.py
    python3 tests/facts_test.py
    python3 tests/form_wizard.py

## Rules that stay in force
- Only the demo preview is published. No live messages, analytics or account changes without sign-off from the business owner.
- No invented prices, VAT status, photos, reviews or QR codes. Illustrations are labelled as such.
- Only the business's own phone and e-mail (supplied by the owner) appear; no customer data, secrets or tokens are committed. Open legal items are kept in the internal notes, not in this repository.
