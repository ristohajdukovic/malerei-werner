"""Malerei der Werner – Anfrage-Handler.

Kleiner, eigenständiger WSGI-Handler (nur Python-Standardbibliothek, keine Pflichtabhängigkeit).
Er nimmt die Anfrage des Formulars entgegen, prüft sie serverseitig und übergibt sie an einen Transport:

  * CaptureTransport  – nur für Tests/lokale Vorführung, hält Nachrichten im Arbeitsspeicher
  * SMTPTransport     – echter Versand, nur wenn WERNER_LIVE=1 und alle Pflichtwerte gesetzt sind
  * ohne Konfiguration bleibt der Versand ausgeschaltet (HTTP 503, deutsche Meldung)

Empfänger und Absender kommen ausschließlich aus der Server-Konfiguration (Umgebungsvariablen), nie aus dem Formular.
Es werden keine Preise aus dem Browser übernommen: Rechnerangaben werden geprüft und ohne Beträge weitergegeben.
Im Log stehen nur Ereignis-ID und Status, keine Namen, Telefonnummern, E-Mail-Adressen oder Texte.

Einbindung: siehe server/README.md.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import logging
import os
import re
import secrets
import smtplib
import ssl
import threading
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from email.message import EmailMessage
from email.policy import SMTP as SMTP_POLICY
from email.utils import formatdate, make_msgid
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

log = logging.getLogger('werner.enquiry')

DISTRICTS = {  # PLZ -> Name (muss mit _build/districts_data.py übereinstimmen, siehe tests/server_test.py)
    '1010': 'Innere Stadt', '1020': 'Leopoldstadt', '1030': 'Landstraße', '1040': 'Wieden', '1050': 'Margareten',
    '1060': 'Mariahilf', '1070': 'Neubau', '1080': 'Josefstadt', '1090': 'Alsergrund', '1100': 'Favoriten',
    '1110': 'Simmering', '1120': 'Meidling', '1130': 'Hietzing', '1140': 'Penzing', '1150': 'Rudolfsheim-Fünfhaus',
    '1160': 'Ottakring', '1170': 'Hernals', '1180': 'Währing', '1190': 'Döbling', '1200': 'Brigittenau',
    '1210': 'Floridsdorf', '1220': 'Donaustadt', '1230': 'Liesing',
}
TIMING = ['So bald wie möglich', 'In den nächsten 4 Wochen', 'In 1 bis 3 Monaten', 'Noch offen']

MSG = {  # alle Texte für Besucher, Österreichisches Deutsch
    'disabled': 'Das Formular ist noch nicht freigeschaltet. Bitte rufen Sie an oder schreiben Sie dem Werner direkt eine E-Mail.',
    'name': 'Bitte Ihren Namen angeben.',
    'name_long': 'Der Name ist zu lang (höchstens 100 Zeichen).',
    'kontakt': 'Bitte eine gültige Telefonnummer (z. B. 0664 1234567 oder +43 664 1234567) oder E-Mail-Adresse angeben.',
    'bezirk': 'Bitte einen Bezirk aus der Liste wählen oder das Feld leer lassen.',
    'zeit': 'Bitte einen Zeitraum aus der Liste wählen oder das Feld leer lassen.',
    'text_long': 'Der Text ist zu lang (höchstens 2000 Zeichen). Bitte kürzen Sie ihn.',
    'text_links': 'Bitte höchstens zwei Links in den Text schreiben.',
    'invalid': 'Bitte prüfen Sie die markierten Felder.',
    'rate': 'Es sind gerade zu viele Anfragen eingegangen. Bitte versuchen Sie es in ein paar Minuten noch einmal oder rufen Sie an.',
    'transport': 'Ihre Anfrage konnte gerade nicht zugestellt werden. Ihre Angaben sind noch da. Bitte versuchen Sie es gleich noch einmal oder rufen Sie an.',
    'spam': 'Die Anfrage konnte nicht verarbeitet werden. Bitte rufen Sie an oder schreiben Sie eine E-Mail.',
    'toolarge': 'Die Anfrage ist zu groß. Bitte kürzen Sie den Text.',
    'origin': 'Die Anfrage kam nicht von dieser Website und wurde nicht angenommen.',
    'type': 'Die Anfrage hatte ein unerwartetes Format.',
    'busy': 'Ihre Anfrage wird gerade verarbeitet. Bitte einen Moment warten.',
    'ok': 'Danke, Ihre Anfrage ist beim Werner angekommen. Das ist eine Anfrage, noch kein Angebot. Er meldet sich bei Ihnen.',
    'dup': 'Diese Anfrage ist bereits angekommen. Sie müssen nichts noch einmal senden.',
}


# ------------------------------------------------------------------ configuration
@dataclass
class Config:
    live: bool = False                      # echter Versand erlaubt (WERNER_LIVE=1)
    to: str = ''                            # Empfänger, nur Server
    sender: str = ''                        # Absender, nur Server
    secret: str = ''                        # Schlüssel für Formular-Tokens und IP-Hashes
    allowed_origins: tuple = ()             # leer = Origin-Host muss zum Host-Header passen
    trust_proxy: bool = False               # X-Forwarded-For (letzter Eintrag) verwenden
    site_name: str = 'Malerei der Werner'
    thanks_path: str = '/danke.html'
    public_email: str = ''                  # nur für den "E-Mail-Programm öffnen"-Link auf der Fehlerseite
    smtp_host: str = ''
    smtp_port: int = 587
    smtp_user: str = ''
    smtp_password: str = ''
    smtp_ssl: bool = False                  # True = SMTPS (465), sonst STARTTLS
    min_age: float = 3.0                    # Sekunden zwischen Token und Absenden
    max_age: float = 12 * 3600
    rate_window: float = 600.0              # Fenster für Anfragen je Client
    rate_requests: int = 12                 # alle POSTs je Fenster
    rate_accepted: int = 4                  # angenommene Anfragen je Stunde und Client
    global_accepted: int = 60               # angenommene Anfragen je Stunde insgesamt
    dup_window: float = 600.0
    idem_ttl: float = 3600.0
    max_body: int = 24_000

    @classmethod
    def from_env(cls, env=None):
        e = os.environ if env is None else env
        g = lambda k, d='': (e.get(k) or d).strip()
        return cls(
            live=g('WERNER_LIVE') == '1', to=g('WERNER_TO'), sender=g('WERNER_FROM'), secret=g('WERNER_SECRET'),
            allowed_origins=tuple(x.strip() for x in g('WERNER_ALLOWED_ORIGINS').split(',') if x.strip()),
            trust_proxy=g('WERNER_TRUST_PROXY') == '1', public_email=g('WERNER_PUBLIC_EMAIL'),
            thanks_path=g('WERNER_THANKS_PATH', '/danke.html'),
            smtp_host=g('WERNER_SMTP_HOST'), smtp_port=int(g('WERNER_SMTP_PORT', '587') or 587),
            smtp_user=g('WERNER_SMTP_USER'), smtp_password=e.get('WERNER_SMTP_PASSWORD') or '',
            smtp_ssl=g('WERNER_SMTP_SSL') == '1')

    def problems(self):
        out = []
        if not valid_email(self.to): out.append('WERNER_TO fehlt oder ist keine gültige E-Mail-Adresse')
        if not valid_email(self.sender): out.append('WERNER_FROM fehlt oder ist keine gültige E-Mail-Adresse')
        if len(self.secret) < 24: out.append('WERNER_SECRET fehlt oder ist kürzer als 24 Zeichen')
        if not self.smtp_host: out.append('WERNER_SMTP_HOST fehlt')
        return out


# ------------------------------------------------------------------ transports
class TransportError(Exception):
    pass


class Transport:
    def send(self, msg: EmailMessage) -> None:
        raise NotImplementedError


class DisabledTransport(Transport):
    def send(self, msg):
        raise TransportError('disabled')


class CaptureTransport(Transport):
    """Nur für Tests und die lokale Vorführung: die Nachricht bleibt im Arbeitsspeicher dieses Prozesses."""
    def __init__(self):
        self.messages: list[EmailMessage] = []
        self.fail_next = 0

    def send(self, msg):
        if self.fail_next:
            self.fail_next -= 1
            raise TransportError('capture: simulated rejection')
        self.messages.append(msg)


class SMTPTransport(Transport):
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def send(self, msg):
        c = self.cfg
        try:
            ctx = ssl.create_default_context()
            if c.smtp_ssl:
                s = smtplib.SMTP_SSL(c.smtp_host, c.smtp_port, timeout=10, context=ctx)
            else:
                s = smtplib.SMTP(c.smtp_host, c.smtp_port, timeout=10)
                s.starttls(context=ctx)
            with s:
                if c.smtp_user: s.login(c.smtp_user, c.smtp_password)
                s.send_message(msg)
        except (smtplib.SMTPException, OSError) as exc:
            raise TransportError(type(exc).__name__) from None   # keine Details (können Adressen enthalten)


# ------------------------------------------------------------------ validation
_EMAIL = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*\.[A-Za-z]{2,}$")


def valid_email(v: str) -> bool:
    return bool(v) and len(v) <= 254 and bool(_EMAIL.match(v)) and '..' not in v and not v.startswith('.') and '.@' not in v


def normalize_phone(v: str):
    """+43 und lokale Nummern. Gibt (angezeigte Nummer) oder None zurück."""
    s = (v or '').strip()
    if not re.fullmatch(r'\+?[()\d\s/.-]{5,30}', s, re.ASCII): return None
    plus = s.startswith('+')
    digits = re.sub(r'\D', '', s, flags=re.ASCII)
    if s.startswith('00'): plus, digits = True, digits[2:]
    if plus:
        if not (8 <= len(digits) <= 15) or digits.startswith('0'): return None
        if digits.startswith('43') and not (4 <= len(digits) - 2 <= 13): return None
        return '+' + digits
    if not digits.startswith('0') or digits.startswith('00'): return None
    nat = digits[1:]
    if not (6 <= len(nat) <= 13): return None
    return '+43' + nat


def clean_text(v, maxlen, multiline=False):
    """Steuer- und Formatzeichen (auch Richtungsumschalter) entfernen, Zeilenumbrüche vereinheitlichen."""
    v = unicodedata.normalize('NFC', str(v or '')).replace('\r\n', '\n').replace('\r', '\n')
    out = []
    for ch in v:
        cat = unicodedata.category(ch)
        if ch == '\n' and multiline: out.append(ch)
        elif ch in '\t' or cat == 'Zs': out.append(' ')
        elif cat[0] in 'CZ': continue                    # Cc, Cf, Co, Cs, Zl, Zp
        else: out.append(ch)
    s = ''.join(out)
    if multiline: s = re.sub(r'\n{3,}', '\n\n', re.sub(r'[ ]+\n', '\n', s))
    else: s = re.sub(r' {2,}', ' ', s)
    return s.strip()[:maxlen]


def _num(v, lo, hi, integer=False):
    s = str(v if v is not None else '').strip()
    if not re.fullmatch(r'(\d+([.,]\d+)?|[.,]\d+)', s): return None
    x = float(s.replace(',', '.'))
    if not (lo <= x <= hi): return None
    if integer and x != int(x): return None
    return int(x) if integer else x


def _de(x, d=1):
    s = f'{x:.{d}f}'.replace('.', ',')
    return s[:-2] if s.endswith(',0') else s


H = {'2.6': '2,6 m Neubau', '3.2': '3,2 m Altbau', '3.6': '3,6 m hoher Altbau'}
COL = {'w': 'weiß', 'l': 'helle Farbe', 's': 'kräftige Farbe'}
COND = {'0': 'Wände in gutem Zustand', '1': 'Löcher und kleine Risse', '2': 'viele Risse, alte Farbe'}
FURN = {'0': 'leer', '1': 'bewohnt, mit Möbeln'}
OPEN = {'d': ('Innentür', 'Innentüren'), 'w': ('Fenster', 'Fenster'), 'b': ('Balkon-/Terrassentür', 'Balkon-/Terrassentüren')}
EXTRAS = {'door': 'Türen mit Türstock', 'kast': 'Kastenfenster', 'win': 'Fenster', 'heat': 'Heizkörper'}


def calc_lines(raw):
    """Rechner-Eingaben prüfen und als deutsche Zeilen zurückgeben – OHNE Beträge. Ungültig/manipuliert -> None."""
    try:
        r = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return None
    if not isinstance(r, dict): return None
    mode = str(r.get('mode'))
    if mode not in ('flat', 'rooms'): return None
    if str(r.get('h')) not in H or str(r.get('col')) not in COL or str(r.get('cond')) not in COND or str(r.get('furn')) not in FURN: return None
    lines = []
    if mode == 'flat':
        a = _num(r.get('area'), 5, 500)
        if a is None: return None
        lines.append(f'Wohnfläche {_de(a)} m²')
        op = r.get('op')
        if op is not None and not isinstance(op, dict): return None
        given = []
        for k, (one, many) in OPEN.items():
            v = (op or {}).get(k, '')
            if v is None or (isinstance(v, str) and v.strip() == ''): continue
            if isinstance(v, bool) or not isinstance(v, (int, float, str)): return None
            if isinstance(v, str) and not (v.strip().isascii() and v.strip().isdigit() and len(v.strip()) <= 2): return None
            n = int(float(v)) if not isinstance(v, str) else int(v.strip())
            if isinstance(v, float) and v != n: return None
            if not 0 <= n <= 30: return None
            given.append(f'{n} {one if n == 1 else many}')
        lines.append(('Angegeben: ' + ', '.join(given) + (' (übrige typisch geschätzt)' if len(given) < len(OPEN) else ''))
                     if given else 'Türen und Fenster: nicht gezählt, typische Werte angenommen')
    else:
        rooms = r.get('rooms')
        if not isinstance(rooms, list) or len(rooms) > 30: return None
        for q in rooms:
            if not isinstance(q, dict): return None
            vals = [q.get(k) for k in 'lbft']
            if all(str(v or '').strip() == '' for v in vals): continue
            l, b = _num(q.get('l'), .5, 30), _num(q.get('b'), .5, 30)
            f = 0 if str(q.get('f') or '').strip() == '' else _num(q.get('f'), 0, 20, True)
            t = 0 if str(q.get('t') or '').strip() == '' else _num(q.get('t'), 0, 20, True)
            if None in (l, b, f, t): return None
            nm = clean_text(q.get('n'), 40) or 'Raum'
            lines.append(f'{nm}: {_de(l)} × {_de(b)} m, {f} Fenster, {t} Türen')
    ex = r.get('ex') if isinstance(r.get('ex'), dict) else {}
    extras = []
    for k, label in EXTRAS.items():
        n = ex.get(k, 0)
        if isinstance(n, bool) or not isinstance(n, (int, float)) or n != int(n) or not (0 <= n <= 40): return None
        if n: extras.append(f'{int(n)} × {label} lackieren')
    if mode == 'rooms' and not lines and not extras: return None
    scope = [f'Raumhöhe {H[str(r["h"])]}', f'Wände {COL[str(r["col"])]}', COND[str(r['cond'])], f'Wohnung {FURN[str(r["furn"])]}',
             'Decken mitstreichen' if r.get('ceil') is not False else 'Decken nicht streichen']
    if r.get('wp') is True: scope.append('Tapeten entfernen')
    return lines + [', '.join(scope)] + extras


@dataclass
class Enquiry:
    name: str
    kontakt: str            # normalisiert (E-Mail oder +E.164)
    is_email: bool
    shown: str = ''         # so, wie die Person es eingegeben hat (für die Anzeige im Postfach)
    bezirk: str = ''
    zeit: str = ''
    ref: str = ''
    text: str = ''
    calc: list | None = None
    idem: str = ''
    token: str = ''
    errors: dict = field(default_factory=dict)


def parse_enquiry(f: dict):
    """f: Formularfelder (Strings). Unbekannte Felder – auch Preise – werden nie gelesen."""
    g = lambda k: f.get(k, '') if isinstance(f.get(k, ''), str) else ''
    err = {}
    name = clean_text(g('name'), 400)
    if not name: err['name'] = MSG['name']
    elif len(name) > 100: err['name'] = MSG['name_long']
    raw = clean_text(g('kontakt'), 300)
    is_email = '@' in raw
    kontakt = ''
    if is_email:
        kontakt = raw if valid_email(raw) else ''
    else:
        kontakt = normalize_phone(raw) or ''
    if not kontakt: err['kontakt'] = MSG['kontakt']
    bezirk = clean_text(g('bezirk'), 10)
    if bezirk and bezirk not in DISTRICTS: err['bezirk'] = MSG['bezirk']
    zeit = clean_text(g('zeit'), 60)
    if zeit and zeit not in TIMING: err['zeit'] = MSG['zeit']
    text = clean_text(g('text'), 6000, multiline=True)
    if len(text) > 2000: err['text'] = MSG['text_long']
    elif len(re.findall(r'(?i)(?:https?://|www\.)\S+', text)) > 2: err['text'] = MSG['text_links']
    ref = clean_text(g('ref'), 120)
    calc = calc_lines(g('calc')) if g('calc') else None      # ungültig -> weglassen, nie Preise
    idem = g('idem') if re.fullmatch(r'[A-Za-z0-9_-]{8,64}', g('idem')) else ''
    return Enquiry(name=name[:100], kontakt=kontakt, shown=raw, is_email=is_email and bool(kontakt), bezirk=bezirk, zeit=zeit, ref=ref,
                   text=text[:2000], calc=calc, idem=idem, token=g('token')[:200], errors=err)


# ------------------------------------------------------------------ message
def build_message(q: Enquiry, cfg: Config, enq_id: str, now=None) -> EmailMessage:
    now = now or time.time()
    when = datetime.fromtimestamp(now, ZoneInfo('Europe/Vienna')).strftime('%d.%m.%Y %H:%M')
    where = f'{q.bezirk} {DISTRICTS[q.bezirk]}' if q.bezirk else 'Wien'
    ind = lambda s: '\n'.join('    ' + ln if ln else '' for ln in s.split('\n'))   # eingerückt: Kundentext kann keine Felder vortäuschen
    rows = [('Name', q.name), ('Telefon' if not q.is_email else 'E-Mail', q.shown)]
    if q.bezirk: rows.append(('Bezirk', where))
    if q.zeit: rows.append(('Wann', q.zeit))
    if q.ref: rows.append(('Bezug', f'Projekt „{q.ref}“'))
    body = [f'Neue Anfrage über die Website {cfg.site_name}', '']
    body += [f'{k + ":":<9}{v}' for k, v in rows]
    if q.text: body += ['', 'Beschreibung:', ind(q.text)]
    if q.calc:
        body += ['', 'Angaben aus dem Rechner (Kundenangaben, ohne Preis, kein Angebot):', ind('\n'.join(q.calc))]
    body += ['', '-' * 48,
             f'Eingegangen: {when} · Kennung {enq_id}',
             'Das ist eine Anfrage über das Formular, noch kein Auftrag und kein Angebot.',
             ('Zum Antworten einfach auf diese E-Mail antworten.' if q.is_email else 'Bitte die Nummer zurückrufen; die E-Mail enthält keine Antwortadresse.')]
    m = EmailMessage(policy=SMTP_POLICY)
    m['From'] = cfg.sender
    m['To'] = cfg.to
    if q.is_email and valid_email(q.kontakt): m['Reply-To'] = q.kontakt
    m['Subject'] = f'Neue Anfrage über die Website · {where}'
    m['Date'] = formatdate(now, localtime=False)
    m['Message-ID'] = make_msgid(idstring=enq_id, domain=cfg.sender.rsplit('@', 1)[-1] or 'localhost')
    m['X-Werner-Kennung'] = enq_id
    m.set_content('\n'.join(body) + '\n', charset='utf-8')
    return m


# ------------------------------------------------------------------ the app
class App:
    def __init__(self, cfg: Config, transport: Transport | None = None, clock=time.time):
        self.cfg, self.clock = cfg, clock
        if transport is None:
            if cfg.live and not cfg.problems(): transport = SMTPTransport(cfg)
            else:
                transport = DisabledTransport()
                if cfg.live: log.warning('WERNER_LIVE=1, aber Konfiguration unvollständig: %s', '; '.join(cfg.problems()))
        self.transport = transport
        self.secret = (cfg.secret or secrets.token_hex(32)).encode()
        self.lock = threading.Lock()
        self.hits: dict[str, list[float]] = {}        # client-hash -> alle POST-Zeitpunkte
        self.accepted: dict[str, list[float]] = {}     # client-hash -> angenommene Anfragen
        self.accepted_all: list[float] = []
        self.idem: dict[str, tuple] = {}               # idem -> (status, expires, payload)
        self.content: dict[str, tuple] = {}            # inhalts-hash -> (expires, id)

    # -- helpers
    def _client(self, env):
        ip = env.get('REMOTE_ADDR', '') or '?'
        if self.cfg.trust_proxy:
            xf = env.get('HTTP_X_FORWARDED_FOR', '')
            if xf: ip = xf.split(',')[-1].strip() or ip
        return hmac.new(self.secret, ip.encode(), hashlib.sha256).hexdigest()[:20]      # nur ein Hash, nie die Adresse

    def make_token(self):
        ts = str(int(self.clock())); nonce = secrets.token_hex(6)
        sig = hmac.new(self.secret, f'{ts}.{nonce}'.encode(), hashlib.sha256).hexdigest()[:32]
        return f'{ts}.{nonce}.{sig}'

    def check_token(self, tok):
        """None = kein Token (zulässig, aber nur mit Honeypot/Rate-Limit geschützt), True = gültig, False = ungültig/zu schnell/abgelaufen."""
        if not tok: return None
        try: ts, nonce, sig = tok.split('.')
        except ValueError: return False
        exp = hmac.new(self.secret, f'{ts}.{nonce}'.encode(), hashlib.sha256).hexdigest()[:32]
        if not hmac.compare_digest(exp, sig) or not ts.isdigit(): return False
        age = self.clock() - int(ts)
        return self.cfg.min_age <= age <= self.cfg.max_age

    def _prune(self, now):
        w = now - self.cfg.rate_window
        for d, horizon in ((self.hits, w), (self.accepted, now - 3600)):
            for k in list(d):
                d[k] = [t for t in d[k] if t > horizon]
                if not d[k]: del d[k]
        self.accepted_all = [t for t in self.accepted_all if t > now - 3600]
        for d in (self.idem, self.content):
            for k in list(d):
                if d[k][1 if d is self.idem else 0] < now: del d[k]

    def _origin_ok(self, env):
        o = env.get('HTTP_ORIGIN')
        if not o: return True                                   # ältere Browser/No-JS senden ggf. keinen Origin
        if self.cfg.allowed_origins: return o in self.cfg.allowed_origins
        host = env.get('HTTP_HOST', '')
        return urlsplit(o).netloc == host

    # -- WSGI
    def __call__(self, env, start):
        path, method = env.get('PATH_INFO', ''), env.get('REQUEST_METHOD', 'GET')
        if path.rstrip('/') == '/anfrage/token':
            if method != 'GET': return self._plain(start, 405, 'Method Not Allowed', [('Allow', 'GET')])
            return self._json(start, 200, {'token': self.make_token(), 'min_age': self.cfg.min_age})
        if path.rstrip('/') == '/anfrage':
            if method != 'POST': return self._plain(start, 405, 'Method Not Allowed', [('Allow', 'POST')])
            return self._post(env, start)
        return self._plain(start, 404, 'Not Found')

    def _post(self, env, start):
        wants_json = 'application/json' in env.get('HTTP_ACCEPT', '')
        out = lambda status, code, extra=None, fields=None, form=None, headers=None: self._respond(start, wants_json, status, code, extra or {}, fields or {}, form, headers or [])
        try: n = int(env.get('CONTENT_LENGTH') or 0)
        except ValueError: n = -1
        if n < 0 or n > self.cfg.max_body: return out(413, 'toolarge')
        ctype = (env.get('CONTENT_TYPE') or '').split(';')[0].strip().lower()
        if ctype not in ('application/x-www-form-urlencoded', 'application/json'): return out(415, 'type')
        if not self._origin_ok(env): return out(403, 'origin')
        now = self.clock(); client = self._client(env)
        with self.lock:
            self._prune(now)
            h = self.hits.setdefault(client, []); h.append(now)
            if len(h) > self.cfg.rate_requests: return out(429, 'rate', headers=[('Retry-After', str(int(self.cfg.rate_window)))])
        body = env['wsgi.input'].read(n) if n else b''
        try:
            if ctype == 'application/json':
                data = json.loads(body.decode('utf-8'))
                if not isinstance(data, dict): raise ValueError
                f = {k: v if isinstance(v, str) else (json.dumps(v) if k == 'calc' else '') for k, v in data.items()}
            else:
                f = {k: v[0] for k, v in parse_qs(body.decode('utf-8'), keep_blank_values=True).items()}
        except (ValueError, UnicodeDecodeError):
            return out(400, 'type')
        form_back = {k: f.get(k, '') for k in ('name', 'kontakt', 'bezirk', 'zeit', 'text', 'ref')}
        if f.get('kontakt_zweit', ''): return out(400, 'spam', form=form_back)         # Honeypot (kein Fake-Erfolg)
        q = parse_enquiry(f)
        tk = self.check_token(q.token)
        if tk is False: return out(400, 'spam', form=form_back)
        if q.errors: return out(422, 'invalid', fields=q.errors, form=form_back)
        if not self._transport_ready(): return out(503, 'disabled', form=form_back)
        ck = hashlib.sha256('|'.join([client, q.name, q.kontakt, q.bezirk, q.zeit, q.ref, q.text, '\n'.join(q.calc or [])]).encode()).hexdigest()
        with self.lock:
            # Doppelte Absendungen: gleiche Idempotenz-Kennung oder gleicher Inhalt
            if q.idem and q.idem in self.idem:
                st, _, eid = self.idem[q.idem]
                if st == 'pending': return out(409, 'busy', form=form_back)
                if st == 'done': return out(200, 'dup', {'id': eid, 'duplicate': True})
            if ck in self.content: return out(200, 'dup', {'id': self.content[ck][1], 'duplicate': True})
            a = self.accepted.setdefault(client, [])
            if len(a) >= self.cfg.rate_accepted or len(self.accepted_all) >= self.cfg.global_accepted:
                return out(429, 'rate', headers=[('Retry-After', '600')], form=form_back)
            eid = secrets.token_hex(3).upper()
            if q.idem: self.idem[q.idem] = ('pending', now + self.cfg.idem_ttl, eid)
            self.content[ck] = (now + self.cfg.dup_window, eid)
        try:
            self.transport.send(build_message(q, self.cfg, eid, now))
        except Exception:                                                              # TransportError oder Unerwartetes
            with self.lock:
                self.idem.pop(q.idem, None); self.content.pop(ck, None)                # erneuter Versuch bleibt möglich
            log.warning('enquiry %s status=transport_failed', eid)
            return out(502, 'transport', {'retry': True}, form=form_back)
        with self.lock:
            self.accepted.setdefault(client, []).append(now); self.accepted_all.append(now)
            if q.idem: self.idem[q.idem] = ('done', now + self.cfg.idem_ttl, eid)
        log.info('enquiry %s status=accepted', eid)
        return out(200, 'ok', {'id': eid})

    def _transport_ready(self):
        return not isinstance(self.transport, DisabledTransport)

    # -- responses
    def _headers(self, ctype, extra=()):
        return [('Content-Type', ctype), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                ('Referrer-Policy', 'no-referrer'), ('X-Robots-Tag', 'noindex'), *extra]

    def _plain(self, start, status, text, extra=()):
        b = text.encode(); start(f'{status} {text}', self._headers('text/plain; charset=utf-8', extra) + [('Content-Length', str(len(b)))]); return [b]

    def _json(self, start, status, obj, extra=()):
        b = json.dumps(obj, ensure_ascii=False).encode()
        start(f'{status} {_REASON.get(status, "OK")}', self._headers('application/json; charset=utf-8', extra) + [('Content-Length', str(len(b)))]); return [b]

    def _respond(self, start, wants_json, status, code, extra, fields, form, headers):
        ok = code in ('ok', 'dup')
        msg = MSG[code]
        if wants_json:
            payload = {'ok': ok, 'code': code, 'message': msg, **extra}
            if fields: payload['fields'] = fields
            return self._json(start, status, payload, headers)
        if ok:                                                   # POST-Redirect-GET: Seite ohne persönliche Daten in der URL
            start('303 See Other', self._headers('text/plain; charset=utf-8', [('Location', self.cfg.thanks_path)] + headers) + [('Content-Length', '0')]); return [b'']
        b = self._error_page(status, msg, fields, form or {}).encode('utf-8')
        start(f'{status} {_REASON.get(status, "Error")}', self._headers('text/html; charset=utf-8', [
            ('Content-Security-Policy', "default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; form-action 'self'; base-uri 'none'")] + headers) + [('Content-Length', str(len(b)))])
        return [b]

    def _error_page(self, status, msg, fields, form):
        e = html.escape
        sel = lambda k, opts: ''.join(f'<option value="{e(v)}"{" selected" if form.get(k) == v else ""}>{e(lbl)}</option>' for v, lbl in opts)
        mail = (f'<p><a href="mailto:{e(self.cfg.public_email)}">E-Mail-Programm öffnen</a></p>') if valid_email(self.cfg.public_email) else ''
        fe = lambda k: f'<p class="err" role="alert">{e(fields[k])}</p>' if k in fields else ''
        can_retry = status != 503
        return f'''<!doctype html><html lang="de-AT"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>Anfrage · {e(self.cfg.site_name)}</title><link rel="stylesheet" href="/styles.css">
<style>body{{max-width:40rem;margin:0 auto;padding:1.25rem;font-family:system-ui,sans-serif}}label{{display:block;margin:.75rem 0}}input,select,textarea{{display:block;width:100%;font:inherit;padding:.6rem;margin-top:.25rem}}.err{{color:#b00020;margin:.25rem 0 0}}.hp{{position:absolute;left:-9999px}}</style></head>
<body><main><h1>Anfrage nicht abgeschickt</h1><p role="alert"><strong>{e(msg)}</strong></p>
{('<form method="post" action="/anfrage"><label>Name<input name="name" maxlength="100" required value="' + e(form.get('name', '')) + '">' + fe('name') + '</label>'
  '<label>Telefon oder E-Mail<input name="kontakt" maxlength="120" required value="' + e(form.get('kontakt', '')) + '">' + fe('kontakt') + '</label>'
  '<label>Bezirk (optional)<select name="bezirk"><option value="">Bitte wählen</option>' + sel('bezirk', [(k, f'{k} {v}') for k, v in DISTRICTS.items()]) + '</select>' + fe('bezirk') + '</label>'
  '<label>Wann? (optional)<select name="zeit"><option value="">Noch offen</option>' + sel('zeit', [(t, t) for t in TIMING]) + '</select>' + fe('zeit') + '</label>'
  '<label>Was soll gemacht werden?<textarea name="text" rows="5" maxlength="2000">' + e(form.get('text', '')) + '</textarea>' + fe('text') + '</label>'
  '<input type="hidden" name="ref" value="' + e(form.get('ref', '')) + '">'
  '<div class="hp" aria-hidden="true"><label>Bitte leer lassen<input name="kontakt_zweit" tabindex="-1" autocomplete="off"></label></div>'
  '<button type="submit">Anfrage senden</button></form>') if can_retry else ''}
{mail}<p><a href="/">Zur Startseite</a></p></main></body></html>'''


_REASON = {200: 'OK', 303: 'See Other', 400: 'Bad Request', 403: 'Forbidden', 404: 'Not Found', 405: 'Method Not Allowed', 409: 'Conflict',
           413: 'Payload Too Large', 415: 'Unsupported Media Type', 422: 'Unprocessable Entity', 429: 'Too Many Requests', 502: 'Bad Gateway', 503: 'Service Unavailable'}


def create_app(cfg: Config | None = None, transport: Transport | None = None, clock=time.time) -> App:
    return App(cfg or Config.from_env(), transport, clock)


# Für WSGI-Hosts (Passenger, gunicorn, uWSGI): `application`. Ohne Umgebungsvariablen bleibt der Versand ausgeschaltet.
application = create_app()
