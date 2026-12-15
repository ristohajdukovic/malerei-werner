# Malerei der Werner – Website (Demo-Stand)

Static site for a Vienna painting business: district pages, price calculator, project page, flyer and QR tools.
Customer-facing text is Austrian German. This is a **demo build**: nothing is sent, nothing is indexed, prices are example values.

## Build
    python3 _build/build.py --target all     # demo, demo-details, production-draft, presentation
    # `production` refuses to build until the open facts are confirmed (see docs/werner-status.md)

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
- No deployment, live messages, analytics or account changes without explicit sign-off (`Werner-Claude-Code.md`, prompts 07 and 08 are not started).
- No invented prices, VAT status, photos, reviews or QR codes. Illustrations are labelled as such.
- Contact details and secrets are never committed. Open items: `docs/werner-status.md`, `docs/werner-freigabe.md`.
