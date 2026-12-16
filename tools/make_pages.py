"""Baut die öffentliche Vorschau für GitHub Pages in ./site (nur Demo, keine internen Dateien).
    python3 tools/make_pages.py https://<konto>.github.io/<repo>/
Ergebnis: site/ (Demo mit Preisen), site/ohne-preise/ (Demo ohne Preise)."""
import os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
base = (sys.argv[1] if len(sys.argv) > 1 else '').rstrip('/') + '/'
if not base.startswith('https://') or base == '/':
    sys.exit('Bitte die öffentliche Adresse angeben, z. B. https://konto.github.io/repo/')
out = ROOT / 'site'
if out.exists():
    shutil.rmtree(out)
for target, sub in (('demo', ''), ('demo-details', 'ohne-preise/')):
    env = dict(os.environ, WERNER_DEMO_URL=base + sub)
    subprocess.run([sys.executable, str(ROOT / '_build' / 'build.py'), '--target', target], check=True, env=env, cwd=ROOT)
    shutil.copytree(ROOT / 'dist' / target, out / sub.rstrip('/') if sub else out, dirs_exist_ok=True)
(out / '.nojekyll').write_text('')
(out / '404.html').write_text('<!DOCTYPE html><html lang="de-AT"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Seite nicht gefunden</title></head><body style="font:18px/1.5 system-ui,sans-serif;max-width:32rem;margin:15vh auto;padding:0 1.2rem"><h1>Seite nicht gefunden</h1><p>Diese Seite gibt es nicht. <a href="./">Zur Vorschau der Website</a></p></body></html>', encoding='utf-8')
print('fertig:', out, sum(1 for _ in out.rglob('*') if _.is_file()), 'Dateien')
