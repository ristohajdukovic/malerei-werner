#!/bin/sh
# Baut alle privaten Ziele und startet sie lokal. Nichts wird versendet oder veröffentlicht.
# Das Formular im Prüfentwurf (/production-draft/) spricht mit dem lokalen Capture-Handler; Nachrichten erscheinen nur hier im Terminal.
cd "$(dirname "$0")" || exit 1
python3 _build/build.py || exit 1
echo "Vorführung:   http://localhost:8000/presentation/"
echo "Demo:         http://localhost:8000/demo/index.html   (ohne Preise: /demo-details/)"
echo "Prüfentwurf:  http://localhost:8000/production-draft/index.html#kontakt   (Test-Anfragen erscheinen unten)"
exec python3 server/dev_server.py --dist dist --port 8000 --show
