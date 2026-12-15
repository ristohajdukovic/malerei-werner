#!/usr/bin/env python3
"""QR-Werkzeug (tools/make_qr.py): läuft als Teil von tests/facts_test.py, hier als eigener Einstieg.  python3 tests/qr_test.py"""
import os, subprocess, sys
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'facts_test.py')], capture_output=True, text=True)
lines = [l for l in r.stdout.splitlines() if 'QR' in l and l.startswith('FAIL')]
print('\n'.join(lines) or 'QR checks (decode OK, no domain refused, local-only test mode, 404 refused, wrong page refused): OK' if r.returncode == 0 else r.stdout[-800:])
sys.exit(r.returncode)
