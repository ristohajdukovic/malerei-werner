"""Freigabe-Filter (Prompt 06): Inhalte erscheinen nur, wenn der Betrieb sie bestätigt hat.

Die Entscheidungen stehen an EINER Stelle: _build/data/facts.json (siehe docs/werner-freigabe.md).
  services_approved   Liste der freigegebenen Leistungen (Schlüssel unten); null = noch nicht entschieden
  districts_approved  "all" oder Liste von Bezirksnummern (1–23); null = noch nicht entschieden
  claims_approved     Liste freigegebener Aussagen (Schlüssel in CLAIMS); alles andere wird NICHT ausgegeben
Demo-Ziele sind Konzeptentwürfe und zeigen alles. Prüfentwurf und Produktion filtern. Im Prüfentwurf bedeutet "null" bei
Leistungen/Bezirken "noch offen, alles zeigen" – die Produktion verweigert den Bau, solange sie null sind.
"""
import re

SERVICES = {   # Schlüssel -> Bezeichnung (Reihenfolge wie auf der Startseite)
    'ausmalen': 'Wohnung ausmalen', 'altbau': 'Altbau & Stuck', 'spachteln': 'Spachteln & Risse', 'lackieren': 'Lackieren (Türen, Fenster, Heizkörper)',
    'tapezieren': 'Tapezieren & Tapeten entfernen', 'schimmel': 'Flecken & Schimmel', 'uebergabe': 'Übergabe & Auszug (Mietwohnung)',
    'stiegenhaus': 'Stiegenhäuser für Hausverwaltungen', 'gelaender': 'Balkon- und Stiegengeländer lackieren',
    'vergolden': 'Vergolden & Staffieren', 'schilder': 'Schilder & Beschriftung',
}
HOME_SERVICE = {'Wohnung ausmalen': 'ausmalen', 'Altbau & Stuck': 'altbau', 'Spachteln & Risse': 'spachteln', 'Lackieren': 'lackieren',
                'Tapezieren & Tapeten entfernen': 'tapezieren', 'Flecken & Schimmel': 'schimmel', 'Übergabe & Auszug': 'uebergabe',
                'Stiegenhäuser für Hausverwaltungen': 'stiegenhaus'}
EXTRA_SERVICE = {'tapezierer-wien': 'tapezieren', 'lackierer-wien': 'lackieren', 'gelaender-lackieren-wien': 'gelaender',
                 'vergolder-staffierer-wien': 'vergolden', 'schilder-beschriftung-wien': 'schilder'}
JOB_KEY = {'altbau': 'ausmalen', 'stuck': 'altbau', 'biedermeier': 'ausmalen', 'gemeindebau': 'ausmalen', 'neubau': 'ausmalen', 'haus': 'ausmalen',
           'villa': 'ausmalen', 'reihenhaus': 'ausmalen', 'stiege': 'stiegenhaus', 'uebergabe': 'uebergabe', 'kasten': 'lackieren',
           'buero': '@gewerbe', 'lokal': '@gewerbe', 'loft': '@gewerbe'}
FAQ_SERVICE = {'In welchen Bezirken ist Malerei der Werner unterwegs?': '@ganz_wien', 'Arbeiten Sie auch für Hausverwaltungen?': 'stiegenhaus', 'Muss ich beim Auszug aus der Mietwohnung ausmalen?': 'uebergabe',
               'Machen Sie das auch für Hausverwaltungen?': 'stiegenhaus'}

CLAIMS = {   # Aussagen, die der Betrieb bestätigen muss: Schlüssel -> (Frage an Werner, Hinweis)
    'gewerbe': ('Arbeitet der Werner auch für Büros, Kanzleien, Ordinationen und Geschäftslokale?', 'Aus der Gewerbeberechtigung allein lässt sich das nicht ableiten.'),
    'abends_wochenende': ('Arbeitet er für Betriebe abends oder am Wochenende (nach Absprache)?', 'Stand auf der Seite für 1160 und in mehreren Bezirken.'),
    'parken': ('Kümmert sich der Betrieb selbst um Parken und Anfahrt in den inneren Bezirken?', 'Versprechen auf den Seiten der Bezirke 1–9.'),
    'schriftliches_angebot': ('Bekommen Kundinnen und Kunden nach der Besichtigung immer ein schriftliches Angebot, bevor gearbeitet wird?', 'Steht auf der Startseite, in jedem Bezirk und in llms.txt.'),
    'dauer': ('Stimmen Zeitangaben wie „drei bis fünf Arbeitstage“, „ein Zimmer an einem Arbeitstag“, „schnell vor Ort“, „Reihenhaus in wenigen Tagen“?', 'Nur der Betrieb kann sie bestätigen; sie hängen von Auslastung und Auftrag ab.'),
    'ganz_wien': ('Fährt der Werner wirklich in alle 23 Bezirke („ganz Wien“)?', 'Sonst nur freigegebene Bezirke in districts_approved eintragen.'),
    'stuckateur': ('Gibt es einen Stuckateur, mit dem er bei fehlenden Profilen zusammenarbeitet?', 'Behauptete Zusammenarbeit mit einem Partnerbetrieb.'),
    'fassade_geruest': ('Übernimmt er Außenarbeiten, bei denen Gerüst oder Hubsteiger nötig sind?', 'Nur klären, wenn Fassaden/Außenarbeiten angeboten werden.'),
    'abgeben': ('Dürfen Kunden Gegenstände (z. B. Bilderrahmen) zum Betrieb bringen?', 'Hängt davon ab, ob Kundschaft zur Adresse kommen darf.'),
    'marktpreise': ('Dürfen allgemeine Preisrichtwerte („üblich 8–16 € pro m²“) auf der Seite stehen?', 'Nur öffentliche Richtwerte, keine Preise des Betriebs. Besser: eigene bestätigte Sätze verwenden.'),
    'material': ('Besorgt der Betrieb Materialien wie Tapeten selbst?', 'Antwort auf eine FAQ der Tapezierer-Seite.'),
}
WE = re.compile(r'\bwir\b|Malerei der Werner|\bWerner\b|\bstreich\w*|\bmal(?:en|t)\b|\blackier\w*|\bbereiten?\b', re.I)
COMM = re.compile(r'Büro|Kanzlei|Ordination|Geschäft|Lokale?\b|Praxis|Atelier', re.I)
PRICE_DUR = r'(?:\b(?:ein|zwei|drei|vier|fünf|acht)\b(?:\s+bis\s+\w+)?\s+(?:Arbeitstag\w*|Wochen?|Tage\w*)|\bmeist in wenigen Tagen|schnell vor Ort|schnell in beiden|Termin schneller|am nächsten Arbeitstag|kurzfristig|Schließzeiten|knappe bis zwei Wochen)'

# (Schlüssel, 'c' = Aussage / 's' = Leistung, Test über einen Satz)
SENTENCE_RULES = [
    ('schriftliches_angebot', 'c', lambda s: re.search(r'schriftlich\w*\s+Angebot', s)),
    ('abends_wochenende', 'c', lambda s: re.search(r'abends|Wochenend', s)),
    ('parken', 'c', lambda s: re.search(r'Kurzparkzone|Parken und Anfahrt|ums Parken', s)),
    ('dauer', 'c', lambda s: re.search(PRICE_DUR, s)),
    ('ganz_wien', 'c', lambda s: re.search(r'\b(?:ganz Wien|allen 23|alle 23)\b', s)),
    ('stuckateur', 'c', lambda s: re.search(r'Stuckateur', s)),
    ('fassade_geruest', 'c', lambda s: re.search(r'Gerüst|Hubsteiger', s)),
    ('abgeben', 'c', lambda s: re.search(r'vorbeibring', s)),
    ('marktpreise', 'c', lambda s: re.search(r'üblichen Preise|etwa \d+ bis \d+ €|Richtwert', s)),
    ('material', 'c', lambda s: re.search(r'besorgen sie|Bringen Sie die Tapete', s)),
    ('gewerbe', 'c', lambda s: COMM.search(s) and WE.search(s)),
    ('schilder', 's', lambda s: re.search(r'Schild|Schriftzug|Schriftzüge|Beschrift', s)),
    ('vergolden', 's', lambda s: re.search(r'[Vv]ergold|Blattgold|Schlagmetall|Staffier', s)),
    ('schimmel', 's', lambda s: re.search(r'Schimmel', s)),
    ('stiegenhaus', 's', lambda s: re.search(r'Hausverwaltung|Stiegenhäus|Stiegenhaus', s) and WE.search(s)),
    ('uebergabe', 's', lambda s: re.search(r'Übergabe|Rückgabe', s) and WE.search(s)),
]
CLAUSES = [   # Satzteile, die nur eine Leistung betreffen (Leistungsschlüssel, Muster)
    ('stiegenhaus', r',?\s+und streichen Stiegenhäuser für Hausverwaltungen'),
    ('uebergabe', r',?\s+und bereiten Mietwohnungen für die Übergabe vor'),
    ('lackieren', r',\s+lackieren (?:Holzfenster und Türen|Türen und Kastenfenster)'),
    ('ganz_wien', r'\s+in ganz Wien'),
]


_SPLIT = re.compile(r'(?<=[^\d][.!?])(?<!\bz\.)(?<!\bB\.)(?<!\bbzw\.)(?<!\bca\.)(?<!\bu\.)(?<!\bÖ\.)\s+(?=[A-ZÄÖÜ„"(])')

def split_sentences(t):
    """Satzgrenzen, aber nicht nach Ordnungszahlen („im 1. Bezirk“) und Abkürzungen („z. B.“)."""
    return _SPLIT.split(t)


class Gate:
    def __init__(self, facts, active):
        self.active = active
        sa, da = facts.get('services_approved'), facts.get('districts_approved')
        self.services = None if sa is None else set(sa)
        self.claims = set(facts.get('claims_approved') or [])
        self.districts = None if da is None else ('all' if da == 'all' else {int(x) for x in da})

    # --- decisions
    def svc(self, key): return (not self.active) or self.services is None or key in self.services
    def claim(self, key): return (not self.active) or key in self.claims
    def dist(self, nr): return (not self.active) or self.districts is None or self.districts == 'all' or nr in self.districts
    def all_districts(self, n_total=23):
        return (not self.active) or self.districts is None or self.districts == 'all'
    def ok(self, key, kind):
        if key == 'ganz_wien': return self.claim(key) and self.all_districts()
        return self.claim(key) if kind == 'c' else self.svc(key)

    # --- text
    def blocked(self, s):
        if not self.active: return None
        for key, kind, test in SENTENCE_RULES:
            if not self.ok(key, kind) and test(s):
                # ganz_wien ist auch dann erfüllt, wenn alle Bezirke freigegeben sind UND die Aussage bestätigt wurde
                return key
        return None

    def text(self, t):
        """Entfernt nicht freigegebene Satzteile und Sätze."""
        if not self.active or not t: return t
        for key, rx in CLAUSES:
            if not self.ok(key, 'c' if key == 'ganz_wien' else 's'): t = re.sub(rx, '', t)
        return ' '.join(s for s in split_sentences(t) if not self.blocked(s)).strip()

    def pairs(self, items):
        """Liste von (Titel, Text)/(Frage, Antwort): Einträge entfernen, die ganz nicht freigegeben sind, sonst Text säubern."""
        out = []
        for a, b in items:
            if not self.active: out.append((a, b)); continue
            key = FAQ_SERVICE.get(a)
            if key and not (self.ok(key[1:], 'c') if key.startswith('@') else self.svc(key)): continue
            if self.blocked(a): continue
            nb = self.text(b)
            if not nb: continue
            out.append((a, nb))
        return out

    def listing(self, s):
        """„A, B und C“ – Aufzählung der Leistungen: nicht freigegebene Einträge entfernen."""
        if not self.active or not s: return s
        items = [x.strip() for x in re.split(r',\s+|(?<!-)\s+und\s+', s) if x.strip()]
        keep = []
        for it in items:
            if COMM.search(it) and not self.claim('gewerbe'): continue
            if re.search(r'Stiegenhäus|Stiegenhaus|Hausverwaltung', it) and not self.svc('stiegenhaus'): continue
            keep.append(it)
        if not keep: return ''
        return keep[0] if len(keep) == 1 else ', '.join(keep[:-1]) + ' und ' + keep[-1]

    # --- structures
    def services_home(self, items):
        return [(n, self.text(t)) for n, t in items if self.svc(HOME_SERVICE.get(n, 'ausmalen'))]

    def extra(self, pages):
        out = []
        for p in pages:
            if not self.svc(EXTRA_SERVICE.get(p['slug'], 'ausmalen')): continue
            q = dict(p)
            for k in ('intro', 'answer', 'short'): q[k] = self.text(p[k])
            q['items'] = self.pairs(p['items']); q['faq'] = self.pairs(p['faq'])
            t = self.text(p['tip'][1]); q['tip'] = (p['tip'][0], t) if t else None
            out.append(q)
        return out

    def districts_list(self, D):
        keep = [d for d in D if self.dist(d['nr'])]
        ok = {d['nr'] for d in keep}
        out = []
        for d in keep:
            q = dict(d)
            summ = self.listing(d['summary'])
            ans = d['answer']
            if summ != d['summary']:
                ans = ans.replace(d['summary'], summ) if summ else re.sub(r'[^.]*vor allem [^.]*\.\s*', '', ans)
            q['summary'], q['answer'] = summ, self.text(ans)
            q['intro'] = self.text(d['intro'])
            q['jobs'] = self.pairs([(a, b) for (a, b), k in zip(d['jobs'], d.get('job_keys') or [None] * len(d['jobs'])) if self._job_ok(k)])
            q['faq'] = self.pairs(d['faq'])
            t = self.text(d['tip'][1]); q['tip'] = (d['tip'][0], t) if t else None
            q['near'] = [n for n in d['near'] if n in ok]
            out.append(q)
        return out

    def _job_ok(self, key):
        need = JOB_KEY.get(key, 'ausmalen') if key else 'ausmalen'
        return self.claim(need[1:]) if need.startswith('@') else self.svc(need)
