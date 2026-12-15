#!/usr/bin/env python3
"""Lokale Vorführung: liefert dist/ aus und hängt den Anfrage-Handler an /anfrage – mit Capture-Transport.
Es wird nichts versendet. Mit --show erscheint jede eingegangene Test-Nachricht im Terminal."""
import argparse, os, sys, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from enquiry_app import CaptureTransport, Config, create_app


def make_server(dist, port=8000, host='127.0.0.1', show=False, cfg=None, transport=None):
    cap = transport or CaptureTransport()
    cfg = cfg or Config(live=True, to='werner@example.invalid', sender='website@example.invalid', secret='x' * 32,
                        public_email='office@malerei-werner.at', min_age=0.0, thanks_path='/production-draft/danke.html')
    app = create_app(cfg, cap)

    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=dist, **k)
        def log_message(self, *a): pass
        def _app(self):
            n = int(self.headers.get('Content-Length') or 0)
            body = self.rfile.read(n) if 0 <= n <= 1_000_000 else b''
            env = {'REQUEST_METHOD': self.command, 'PATH_INFO': self.path.split('?')[0], 'CONTENT_LENGTH': str(len(body)),
                   'CONTENT_TYPE': self.headers.get('Content-Type', ''), 'wsgi.input': BytesIO(body), 'REMOTE_ADDR': self.client_address[0],
                   'HTTP_HOST': self.headers.get('Host', ''), 'HTTP_ACCEPT': self.headers.get('Accept', '')}
            if self.headers.get('Origin'): env['HTTP_ORIGIN'] = self.headers['Origin']
            res = {}
            chunks = app(env, lambda st, hd: res.update(st=st, hd=hd))
            self.send_response(int(res['st'].split()[0]))
            for k, v in res['hd']: self.send_header(k, v)
            self.end_headers(); self.wfile.write(b''.join(chunks))
            if show and cap.messages and self.command == 'POST':
                print('\n=== Test-Nachricht (nicht versendet) ===\n' + cap.messages[-1].as_string() + '\n', flush=True)
        def do_POST(self):
            if self.path.split('?')[0].rstrip('/') == '/anfrage': return self._app()
            self.send_error(404)
        def do_GET(self):
            if self.path.split('?')[0].rstrip('/') == '/anfrage/token': return self._app()
            super().do_GET()
    srv = ThreadingHTTPServer((host, port), H)
    srv.capture, srv.app = cap, app
    return srv


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--dist', default='dist'); ap.add_argument('--port', type=int, default=8000); ap.add_argument('--show', action='store_true')
    a = ap.parse_args()
    s = make_server(os.path.abspath(a.dist), a.port, show=a.show)
    print(f'http://127.0.0.1:{a.port}/  (Capture-Transport: es wird nichts versendet)', flush=True)
    try: s.serve_forever()
    except KeyboardInterrupt: pass
