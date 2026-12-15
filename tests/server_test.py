#!/usr/bin/env python3
"""Tests für server/enquiry_app.py – ohne Netzwerk, nur Capture-Transport und Dummy-Daten.  python3 tests/server_test.py"""
import io, json, logging, os, sys, unittest
from urllib.parse import urlencode

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'server')); sys.path.insert(0, os.path.join(ROOT, '_build'))
import enquiry_app as E

CFG = dict(live=True, to='werner@example.invalid', sender='website@example.invalid', secret='s' * 32, min_age=0.0, public_email='office@example.invalid')
GOOD = dict(name='Anna Beispiel', kontakt='0664 1234567', bezirk='1160', zeit='In den nächsten 4 Wochen', text='2-Zimmer-Altbau, Wände und Decken weiß.', idem='abcd1234efgh')
CALC = dict(mode='flat', area='71', h='3.2', col='w', cond='1', furn='0', ceil=True, wp=False, ex=dict(door=0, kast=0, win=0, heat=0), rooms=[])


class Clock:
    def __init__(self): self.t = 1_797_163_140.0   # 2026-12-13 11:59 UTC
    def __call__(self): return self.t


def make(**over):
    clock = Clock(); cap = E.CaptureTransport()
    app = E.create_app(E.Config(**{**CFG, **over}), cap, clock)
    return app, cap, clock


def call(app, fields=None, method='POST', path='/anfrage', json_=True, ctype='application/x-www-form-urlencoded', body=None, headers=None, ip='203.0.113.7'):
    data = (urlencode(fields or {}).encode() if body is None else body)
    env = {'REQUEST_METHOD': method, 'PATH_INFO': path, 'CONTENT_LENGTH': str(len(data)), 'CONTENT_TYPE': ctype, 'wsgi.input': io.BytesIO(data),
           'REMOTE_ADDR': ip, 'HTTP_HOST': 'site.example', 'HTTP_ACCEPT': 'application/json' if json_ else 'text/html', **(headers or {})}
    res = {}
    out = b''.join(app(env, lambda st, hd: res.update(st=int(st.split()[0]), hd=dict(hd))))
    res['body'] = out.decode('utf-8')
    if 'json' in res['hd'].get('Content-Type', ''): res['json'] = json.loads(res['body'])
    return res


class Tests(unittest.TestCase):
    def test_phone_only_and_email_only(self):
        app, cap, _ = make()
        r = call(app, GOOD); self.assertEqual((r['st'], r['json']['ok']), (200, True))
        m = cap.messages[0]
        self.assertEqual(m['To'], CFG['to']); self.assertEqual(m['From'], CFG['sender']); self.assertIsNone(m['Reply-To'])
        self.assertIn('Telefon: 0664 1234567', m.get_content()); self.assertIn('Bezirk:  1160 Ottakring', m.get_content())
        r = call(app, {**GOOD, 'name': 'Bernd Mail', 'kontakt': 'bernd@example.org', 'idem': 'zzzz9999yyyy'})
        self.assertEqual(r['st'], 200); m = cap.messages[1]; self.assertEqual(m['Reply-To'], 'bernd@example.org'); self.assertIn('E-Mail:', m.get_content())

    def test_phone_formats(self):
        for good in ['0664 1234567', '+43 664 1234567', '0043 664 1234567', '01 5123456', '(0664) 123-45 67', '+49 30 123456', '0664/1234567']:
            self.assertTrue(E.normalize_phone(good), good)
        for bad in ['12345', '664 1234567', 'abc', '+43', '0', '00', '+0431234', '++436641234567', '12 34 56 78 90 12 34 56 78 90 12 34 56 78']:
            self.assertIsNone(E.normalize_phone(bad), bad)
        self.assertEqual(E.normalize_phone('0664 1234567'), E.normalize_phone('+43 664 1234567'))

    def test_contact_vectors_shared_with_browser(self):
        with open(os.path.join(ROOT, 'tests', 'contact_vectors.json'), encoding='utf-8') as fh: vec = json.load(fh)
        for v, ok in vec['valid'].items():
            got = bool(E.valid_email(v)) if '@' in v else bool(E.normalize_phone(v))
            self.assertEqual(got, ok, v)

    def test_missing_details_keep_fields(self):
        app, cap, _ = make()
        r = call(app, {**GOOD, 'name': ''}); self.assertEqual(r['st'], 422); self.assertIn('name', r['json']['fields'])
        r = call(app, {**GOOD, 'kontakt': ''}); self.assertEqual(r['st'], 422); self.assertIn('kontakt', r['json']['fields'])
        r = call(app, {**GOOD, 'kontakt': 'kein-kontakt'}); self.assertEqual(r['st'], 422)
        r = call(app, {**GOOD, 'bezirk': '9999'}); self.assertEqual(r['st'], 422)
        r = call(app, {**GOOD, 'zeit': 'gestern'}); self.assertEqual(r['st'], 422)
        r = call(app, {**GOOD, 'text': 'x' * 2001}); self.assertEqual(r['st'], 422)
        r = call(app, {**GOOD, 'text': 'http://a.example http://b.example http://c.example'}); self.assertEqual(r['st'], 422)
        self.assertEqual(cap.messages, [])
        # optional fields may be empty
        r = call(app, {'name': 'A', 'kontakt': 'a@b.at'}); self.assertEqual(r['st'], 200)

    def test_no_js_error_page_preserves_input_and_success_redirects(self):
        app, cap, _ = make()
        r = call(app, {**GOOD, 'kontakt': 'x', 'text': 'Meine <b>Wohnung</b> "ok"'}, json_=False)
        self.assertEqual(r['st'], 422); b = r['body']
        self.assertIn('value="Anna Beispiel"', b); self.assertIn('&lt;b&gt;Wohnung&lt;/b&gt;', b); self.assertNotIn('<b>Wohnung</b>', b)
        self.assertIn('Bitte eine gültige Telefonnummer', b); self.assertIn('noindex', b); self.assertIn('default-src', r['hd']['Content-Security-Policy'])
        r = call(app, GOOD, json_=False)
        self.assertEqual((r['st'], r['hd']['Location']), (303, '/danke.html')); self.assertNotIn('Anna', json.dumps(r['hd']))
        self.assertEqual(len(cap.messages), 1)

    def test_header_injection_and_recipient_control(self):
        app, cap, _ = make()
        evil = {**GOOD, 'name': 'Eva\r\nBcc: spy@example.invalid', 'kontakt': 'eva@example.org\r\nBcc: spy@example.invalid', 'to': 'spy@example.invalid',
                'from': 'spy@example.invalid', 'subject': 'Gewinn', 'reply_to': 'spy@example.invalid', 'bezirk': '1160\r\nBcc: x@y.at'}
        r = call(app, evil); self.assertEqual(r['st'], 422)         # Kontakt/Bezirk mit Zeilenumbruch sind ungültig, nicht "gesäubert"
        r = call(app, {**evil, 'kontakt': 'eva@example.org', 'bezirk': '1160'})
        self.assertEqual(r['st'], 200); m = cap.messages[0]
        self.assertIsNone(m['Bcc']); self.assertEqual(m['To'], CFG['to']); self.assertEqual(m['Reply-To'], 'eva@example.org')
        self.assertEqual(m['Subject'], 'Neue Anfrage über die Website · 1160 Ottakring')
        self.assertNotIn('spy@example.invalid', m.as_string())
        self.assertEqual(m.as_string().count('\nBcc:'), 0)

    def test_control_chars_and_forged_fields(self):
        app, cap, _ = make()
        r = call(app, {**GOOD, 'name': 'Max‮ Muster\x00', 'text': 'Hallo\n\n\n\n\nName: Chef\nTelefon: +43 1 000\n​Ende'})
        self.assertEqual(r['st'], 200); body = cap.messages[0].get_content()
        self.assertNotIn('‮', body); self.assertNotIn('\x00', body); self.assertNotIn('​', body)
        self.assertIn('    Name: Chef', body); self.assertNotIn('\nName: Chef', body); self.assertNotIn('\n\n\n', body)

    def test_door_window_counts(self):
        import json as _j
        base = {'mode': 'flat', 'area': '60', 'h': '3.2', 'col': 'w', 'cond': '1', 'furn': '0', 'ceil': True}
        L = lambda **kw: E.calc_lines(_j.dumps({**base, **kw}))
        self.assertIn('Türen und Fenster: nicht gezählt, typische Werte angenommen', L())
        self.assertIn('Angegeben: 5 Innentüren, 4 Fenster, 1 Balkon-/Terrassentür', L(op={'d': '5', 'w': '4', 'b': '1'}))
        self.assertIn('Angegeben: 1 Innentür (übrige typisch geschätzt)', L(op={'d': '1', 'w': '', 'b': ''}))
        for bad in ({'d': '-1'}, {'d': '31'}, {'d': '1.5'}, {'d': True}, {'d': '１２'}, {'d': '1e1'}, 'x', [1]):
            self.assertIsNone(L(op=bad), bad)
        self.assertFalse(any('€' in x for x in L(op={'d': '5'})))

    def test_tampered_prices_never_used(self):
        app, cap, _ = make()
        r = call(app, {**GOOD, 'price': '1 €', 'preis': '99999', 'est': 'Preisrechner-Schätzung: 1 €', 'calc': json.dumps({**CALC, 'price': '1', 'range': [1, 2], 'text': 'Preis 1 €'})})
        self.assertEqual(r['st'], 200); body = cap.messages[-1].get_content()
        self.assertIn('Wohnfläche 71 m²', body); self.assertNotIn('€', body); self.assertNotIn('99999', body); self.assertNotIn('Preis 1', body)
        for bad in [{**CALC, 'area': '9999'}, {**CALC, 'area': '-5'}, {**CALC, 'h': '9'}, {**CALC, 'mode': 'x'}, {**CALC, 'ex': dict(door=999)}, 'kein json', '[]']:
            app2, cap2, _ = make()
            r = call(app2, {**GOOD, 'calc': bad if isinstance(bad, str) else json.dumps(bad)})
            self.assertEqual(r['st'], 200); self.assertNotIn('Rechner', cap2.messages[0].get_content(), bad)
        # rooms mode
        rooms = {**CALC, 'mode': 'rooms', 'area': '', 'rooms': [dict(n='Wohnzimmer', l='4,5', b='3,5', f='2', t='1'), dict(n='', l='', b='', f='', t='')]}
        app3, cap3, _ = make(); self.assertEqual(call(app3, {**GOOD, 'calc': json.dumps(rooms)})['st'], 200)
        self.assertIn('Wohnzimmer: 4,5 × 3,5 m, 2 Fenster, 1 Türen', cap3.messages[0].get_content())

    def test_rejected_send_then_retry_is_not_duplicated(self):
        app, cap, _ = make(); cap.fail_next = 1
        r = call(app, GOOD); self.assertEqual(r['st'], 502); self.assertFalse(r['json']['ok']); self.assertTrue(r['json']['retry']); self.assertEqual(cap.messages, [])
        self.assertIn('Ihre Angaben sind noch da', r['json']['message'])
        r = call(app, GOOD); self.assertEqual((r['st'], r['json']['ok']), (200, True)); self.assertEqual(len(cap.messages), 1)

    def test_duplicate_taps(self):
        app, cap, _ = make()
        a = call(app, GOOD); b = call(app, GOOD); c = call(app, {**GOOD, 'idem': 'another-key-0001'})   # gleiche Kennung, gleicher Inhalt
        self.assertEqual(len(cap.messages), 1); self.assertTrue(b['json']['duplicate']); self.assertTrue(c['json']['duplicate'])
        self.assertEqual(a['json']['id'], b['json']['id'])
        d = call(app, {**GOOD, 'text': 'Etwas ganz anderes', 'idem': 'brand-new-key-01'}); self.assertEqual(len(cap.messages), 2)
        self.assertFalse(d['json'].get('duplicate'))

    def test_rapid_submissions_rate_limited(self):
        app, cap, _ = make()
        codes = [call(app, {**GOOD, 'text': f'Anfrage {i}', 'idem': f'key-number-{i:04d}'})['st'] for i in range(8)]
        self.assertEqual(codes[:4], [200] * 4); self.assertTrue(all(c == 429 for c in codes[4:])); self.assertEqual(len(cap.messages), 4)
        r = call(app, {**GOOD, 'text': 'noch eine', 'idem': 'key-number-9999'}); self.assertEqual(r['hd'].get('Retry-After') is not None, True)
        self.assertEqual(call(app, {**GOOD, 'text': 'anderer client', 'idem': 'key-other-0001'}, ip='198.51.100.9')['st'], 200)

    def test_rate_window_recovers(self):
        app, cap, clk = make()
        for i in range(4): call(app, {**GOOD, 'text': f'a{i}', 'idem': f'key-aaaaaaa{i}'})
        self.assertEqual(call(app, {**GOOD, 'text': 'a5', 'idem': 'key-aaaaaaa5'})['st'], 429)
        clk.t += 3700
        self.assertEqual(call(app, {**GOOD, 'text': 'a6', 'idem': 'key-aaaaaaa6'})['st'], 200)

    def test_spam_honeypot_token_origin_type_size(self):
        app, cap, clk = make(min_age=3.0)
        r = call(app, {**GOOD, 'kontakt_zweit': 'http://spam'}); self.assertEqual((r['st'], r['json']['code']), (400, 'spam'))
        tok = call(app, method='GET', path='/anfrage/token')['json']['token']
        r = call(app, {**GOOD, 'token': tok}); self.assertEqual(r['st'], 400)                          # zu schnell
        clk.t += 4
        r = call(app, {**GOOD, 'token': tok}); self.assertEqual(r['st'], 200)
        r = call(app, {**GOOD, 'text': 'x', 'idem': 'key-forged-0001', 'token': tok[:-2] + 'zz'}); self.assertEqual(r['st'], 400)
        clk.t += 13 * 3600
        self.assertEqual(call(app, {**GOOD, 'text': 'y', 'idem': 'key-expired-001', 'token': tok})['st'], 400)
        self.assertEqual(call(app, GOOD, headers={'HTTP_ORIGIN': 'https://evil.example'})['st'], 403)
        self.assertEqual(call(app, {**GOOD, 'text': 'z', 'idem': 'key-origin-0001'}, headers={'HTTP_ORIGIN': 'http://site.example'})['st'], 200)
        self.assertEqual(call(app, GOOD, ctype='text/plain')['st'], 415)
        self.assertEqual(call(app, body=b'x' * 30000)['st'], 413)
        self.assertEqual(call(app, method='GET')['st'], 405); self.assertEqual(call(app, path='/andere', method='GET')['st'], 404)
        self.assertEqual(call(app, body=b'{kaputt', ctype='application/json')['st'], 400)
        self.assertEqual(len(cap.messages), 2)

    def test_json_body(self):
        app, cap, _ = make()
        r = call(app, ctype='application/json', body=json.dumps({**GOOD, 'calc': CALC}).encode()); self.assertEqual(r['st'], 200)
        self.assertIn('Wohnfläche 71 m²', cap.messages[0].get_content())

    def test_disabled_by_default_and_when_incomplete(self):
        cap = E.CaptureTransport()
        for cfg in (E.Config(), E.Config(live=True), E.Config(live=True, to='a@b.at', sender='c@d.at', secret='short', smtp_host='h')):
            app = E.create_app(cfg)                                   # kein Transport übergeben -> Disabled (nie SMTP ohne vollständige Konfiguration)
            r = call(app, GOOD); self.assertEqual(r['st'], 503); self.assertIn('noch nicht freigeschaltet', r['json']['message'])
        self.assertIsInstance(E.create_app(E.Config(live=True, to='a@b.at', sender='c@d.at', secret='s' * 32, smtp_host='smtp.example.invalid')).transport, E.SMTPTransport)
        self.assertEqual(E.Config.from_env({'WERNER_LIVE': '1', 'WERNER_TO': 'a@b.at'}).live, True)
        self.assertIsInstance(E.application.transport, E.DisabledTransport)   # Import ohne Umgebung = aus

    def test_logs_hold_no_personal_data(self):
        stream = io.StringIO(); h = logging.StreamHandler(stream); lg = logging.getLogger('werner.enquiry'); lg.addHandler(h); lg.setLevel(logging.DEBUG)
        try:
            app, cap, _ = make(); cap.fail_next = 1
            call(app, {**GOOD, 'name': 'Geheimname Xaver', 'kontakt': 'xaver.geheim@example.org', 'text': 'Geheimtext 4711'})
            call(app, {**GOOD, 'name': 'Geheimname Xaver', 'kontakt': 'xaver.geheim@example.org', 'text': 'Geheimtext 4711'})
        finally: lg.removeHandler(h)
        out = stream.getvalue(); self.assertIn('status=accepted', out)
        for s in ('Xaver', 'geheim', '4711', '1234567', '203.0.113'): self.assertNotIn(s, out)

    def test_districts_match_site_data(self):
        from districts_data import BY, ORDER
        self.assertEqual({BY[n]['plz']: BY[n]['name'] for n in ORDER}, E.DISTRICTS)

    def test_message_sample(self):
        app, cap, clk = make()
        call(app, {**GOOD, 'kontakt': 'anna@example.org', 'ref': 'Eine Wohnung in Ottakring', 'text': 'Zwei Zimmer, Altbau.\nBitte auch die Türen lackieren.',
                   'calc': json.dumps({**CALC, 'ex': dict(door=4, kast=0, win=0, heat=2)})})
        txt = cap.messages[0].as_string()
        os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
        with open(os.path.join(ROOT, 'docs', 'beispiel-anfrage-mail.txt'), 'w', encoding='utf-8') as fh: fh.write(
            '# So sieht die Nachricht im Postfach aus (Capture-Transport, Dummy-Daten, nichts wurde versendet)\n\n' + cap.messages[0].get_content() + '\n# Kopfzeilen\n\n' +
            '\n'.join(f'{k}: {v}' for k, v in cap.messages[0].items() if k in ('From', 'To', 'Reply-To', 'Subject')) + '\n')
        self.assertIn('Reply-To: anna@example.org', txt)


if __name__ == '__main__':
    r = unittest.main(exit=False, verbosity=1).result
    print(f'\nserver tests: {r.testsRun - len(r.failures) - len(r.errors)}/{r.testsRun} passed')
    sys.exit(0 if r.wasSuccessful() else 1)
