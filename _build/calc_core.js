/* Pure calculation logic for the price estimate. No DOM, no storage – used by site.js (concatenated) and by tests/calc.test.js.
   All amounts are EXAMPLE rates until the business confirms them (see docs/werner-status.md, "Sätze zur Bestätigung"). */
const WernerCalc = (() => {
  const RATES = {
    wall: [8, 12], ceil: [9.5, 14],                     // €/m² painted surface incl. material (low, high)
    col: { w: 1, l: 1.1, s: 1.3 },                      // wall colour factor
    cond: [[0, 0], [1, 2.5], [3, 6]],                   // prep per wall m² (good / holes+cracks / many cracks)
    furn: [.8, 1.6], wp: [4, 9], base: [60, 120],       // furniture cover per m², wallpaper removal per wall m², travel + covering material
    min: [250, 350],                                    // minimum charge
    // Marginal volume tiers on painted area: the factor applies only to the surface inside each tier.
    tiers: [{ upto: 120, f: 1 }, { upto: 200, f: .94 }, { upto: Infinity, f: .88 }],
    tallFactor: 1.1                                     // room height >= 3.4 m
  };
  const EXTRAS = [
    { k: 'door', n: 'Türen mit Türstock', p: [140, 260], d: .35 },
    { k: 'kast', n: 'Kastenfenster', p: [180, 350], d: .5 },
    { k: 'win', n: 'Fenster', p: [70, 140], d: .25 },
    { k: 'heat', n: 'Heizkörper', p: [60, 130], d: .2 }
  ];
  /* Openings deducted from the wall area in "nach Wohnfläche" mode when the customer counts them. m² per piece by building type
     (index 0 Neubau 2,6 m, 1 Altbau 3,2 m, 2 hoher Altbau 3,6 m): old buildings have taller doors, windows and Kastenfenster. */
  const OPEN = [
    { k: 'd', n: 'Innentüren', one: 'Innentür', s: [1.9, 2.3, 2.6] },
    { k: 'w', n: 'Fenster', one: 'Fenster', s: [1.7, 2.6, 3.1] },
    { k: 'b', n: 'Balkon-/Terrassentüren', one: 'Balkon-/Terrassentür', s: [2.2, 3.0, 3.4] }
  ];
  const HIDX = { '2.6': 0, '3.2': 1, '3.6': 2 };
  /* what a typical flat has, from the floor area: used for every count the customer leaves open */
  const typical = a => ({ d: Math.max(2, Math.round(a / 13)), w: Math.max(2, Math.round(a / 15)), b: a >= 45 ? 1 : 0 });
  const LIMITS = { areaMin: 5, areaMax: 500, dimMin: .5, dimMax: 30, openMax: 20, flatOpenMax: 30, roomsMax: 30, extraMax: 40, paintedMax: 2500 };
  const LABELS = {
    h: { '2.6': '2,6 m Neubau', '3.2': '3,2 m Altbau', '3.6': '3,6 m hoher Altbau' },
    col: { w: 'Weiß', l: 'Helle Farbe', s: 'Kräftige Farbe' },
    cond: { 0: 'Wände in gutem Zustand', 1: 'Löcher und kleine Risse', 2: 'Viele Risse, alte Farbe' },
    furn: { 0: 'leer', 1: 'bewohnt, mit Möbeln' }
  };

  const emptyRoom = () => ({ n: '', l: '', b: '', f: '', t: '' });
  const defaults = () => ({
    mode: 'flat', area: '', h: '3.2', col: 'w', cond: '1', furn: '0', ceil: true, wp: false,
    ex: { door: 0, kast: 0, win: 0, heat: 0 }, op: { d: '', w: '', b: '' }, rooms: [emptyRoom()]
  });

  /* "5", "5,5", "5.5" -> number; anything else (empty, negative, "1,2,3", "1e3", "5 m") -> NaN */
  const parse = v => {
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    const s = String(v ?? '').trim();
    if (!/^(\d+([.,]\d+)?|[.,]\d+)$/.test(s)) return NaN;
    return parseFloat(s.replace(',', '.'));
  };
  const blank = v => String(v ?? '').trim() === '';

  /* tidy a state object coming from storage or a URL: only known keys, right types */
  const clean = raw => {
    const d = defaults(), r = raw && typeof raw === 'object' ? raw : {};
    const pick = (v, ok, dflt) => (ok.includes(String(v)) ? String(v) : dflt);
    const s = {
      mode: pick(r.mode, ['flat', 'rooms'], d.mode), area: blank(r.area) ? '' : String(r.area).slice(0, 8),
      h: pick(r.h, ['2.6', '3.2', '3.6'], d.h), col: pick(r.col, ['w', 'l', 's'], d.col),
      cond: pick(r.cond, ['0', '1', '2'], d.cond), furn: pick(r.furn, ['0', '1'], d.furn),
      ceil: r.ceil !== false, wp: r.wp === true, ex: { ...d.ex }, op: { ...d.op }, rooms: []
    };
    for (const x of OPEN) {   // '' = not given (typical is assumed); otherwise a whole number
      const v = r.op && r.op[x.k], n = typeof v === 'number' || (typeof v === 'string' && /^\d{1,2}$/.test(v.trim())) ? Number(v) : NaN;
      s.op = s.op || { ...d.op }; s.op[x.k] = Number.isInteger(n) && n >= 0 && n <= LIMITS.flatOpenMax ? String(n) : '';
    }
    for (const x of EXTRAS) { const n = Math.round(Number(r.ex && r.ex[x.k])); s.ex[x.k] = n >= 0 && n <= LIMITS.extraMax ? n : 0; }
    if (Array.isArray(r.rooms)) for (const q of r.rooms.slice(0, LIMITS.roomsMax))
      s.rooms.push({ n: String(q?.n ?? '').slice(0, 40), l: String(q?.l ?? '').slice(0, 8), b: String(q?.b ?? '').slice(0, 8), f: String(q?.f ?? '').slice(0, 3), t: String(q?.t ?? '').slice(0, 3) });
    else s.rooms = d.rooms;
    return s;
  };

  const surfaceFactor = area => {            // F(area)/area: average of the marginal tier factors
    let prev = 0, tot = 0;
    for (const t of RATES.tiers) { const seg = Math.min(area, t.upto) - prev; if (seg > 0) tot += seg * t.f; prev = t.upto; if (area <= t.upto) break; }
    return area > 0 ? tot / area : 1;
  };

  const round10 = x => Math.round(x / 10) * 10;
  /* split a total over parts so that rounded parts add up to the rounded total (largest remainder) */
  const apportion = (vals, total) => {
    const base = vals.map(v => Math.floor(v / 10) * 10);
    let rest = Math.round((total - base.reduce((a, b) => a + b, 0)) / 10);
    const order = vals.map((v, i) => [v - base[i], i]).sort((a, b) => b[0] - a[0]);
    for (let j = 0; rest > 0 && order.length; j = (j + 1) % order.length, rest--) base[order[j][1]] += 10;
    return base;
  };

  /* validate inputs. Returns { errors: [{field, msg}], empty: bool } */
  const validate = s => {
    const errors = [], L = LIMITS, hasExtras = EXTRAS.some(x => s.ex[x.k] > 0);
    const f2 = x => String(x).replace('.', ',');
    if (s.mode === 'flat') {
      if (blank(s.area)) return { errors, empty: !hasExtras };
      const a = parse(s.area);
      if (isNaN(a)) errors.push({ field: 'area', msg: 'Bitte die Wohnfläche als Zahl eingeben, z. B. 55 oder 55,5.' });
      else if (a < L.areaMin || a > L.areaMax) errors.push({ field: 'area', msg: `Bitte eine Wohnfläche zwischen ${L.areaMin} und ${L.areaMax} m² eingeben.` });
    } else {
      let any = false;
      s.rooms.forEach((r, i) => {
        const touched = !(blank(r.l) && blank(r.b) && blank(r.f) && blank(r.t));
        if (!touched) return;
        any = true;
        const l = parse(r.l), b = parse(r.b), f = blank(r.f) ? 0 : parse(r.f), t = blank(r.t) ? 0 : parse(r.t);
        for (const [key, v, nm] of [['l', l, 'Länge'], ['b', b, 'Breite']])
          if (isNaN(v) || v < L.dimMin || v > L.dimMax) errors.push({ field: `rooms.${i}.${key}`, msg: `Raum ${i + 1}: ${nm} zwischen ${f2(L.dimMin)} und ${L.dimMax} m eingeben.` });
        for (const [key, v, nm] of [['f', f, 'Fenster'], ['t', t, 'Türen']])
          if (isNaN(v) || v < 0 || v > L.openMax || v !== Math.floor(v)) errors.push({ field: `rooms.${i}.${key}`, msg: `Raum ${i + 1}: ${nm} als ganze Zahl von 0 bis ${L.openMax} eingeben.` });
      });
      if (!any) return { errors, empty: !hasExtras };
    }
    return { errors, empty: false };
  };

  /* the estimate. Returns { ok:false, empty, errors } or { ok:true, ... } */
  const compute = (raw, opts = {}) => {
    const s = clean(raw), v = validate(s);
    if (v.errors.length) return { ok: false, empty: false, errors: v.errors };
    if (v.empty) return { ok: false, empty: true, errors: [] };
    const H = parse(s.h) || 2.6, R = RATES;
    let wall = 0, ceil = 0, A = 0, openings = null;
    if (s.mode === 'flat') {
      if (!blank(s.area)) {
        A = parse(s.area); ceil = A * .9;                                              // .9: ceilings
        const given = OPEN.some(x => s.op[x.k] !== '');
        if (!given) wall = A * H * .85;                                                // .85: tiled bath/kitchen and openings, flat rate
        else {                                                                         // counted openings: .95 gross wall, minus typical sizes per piece
          const t = typical(A), hi = HIDX[s.h] ?? 1, counts = {}, typed = {};
          let open = 0;
          for (const x of OPEN) { typed[x.k] = s.op[x.k] === ''; counts[x.k] = typed[x.k] ? t[x.k] : +s.op[x.k]; open += counts[x.k] * x.s[hi]; }
          const gross = A * H * .95;
          open = Math.min(open, gross * .5);                                           // never more than half of the wall (absurd counts)
          wall = gross - open; openings = { counts, typed, m2: open };
        }
      }
    }
    else for (const r of s.rooms) {
      if (blank(r.l) && blank(r.b) && blank(r.f) && blank(r.t)) continue;
      const l = parse(r.l), b = parse(r.b), f = blank(r.f) ? 0 : parse(r.f), t = blank(r.t) ? 0 : parse(r.t);
      const w = 2 * (l + b) * H - f * 1.6 - t * 1.9;
      if (w <= 0) return { ok: false, empty: false, errors: [{ field: 'rooms', msg: 'Fenster und Türen sind größer als die Wandfläche. Bitte die Anzahl prüfen.' }] };
      wall += w; ceil += l * b;
    }
    if (!s.ceil) ceil = 0;
    const area = wall + ceil;
    if (area > LIMITS.paintedMax) return { ok: false, empty: false, errors: [{ field: 'rooms', msg: 'Das ist ein sehr großer Auftrag. Bitte beschreiben Sie ihn direkt in der Anfrage.' }] };
    const extrasOnly = area <= 0;
    const k = (extrasOnly ? 1 : surfaceFactor(area)) * (H >= 3.4 ? R.tallFactor : 1);
    const cf = R.col[s.col] || 1, cd = R.cond[+s.cond] || R.cond[0];
    const part = i => {
      const w = wall * R.wall[i] * cf * k, c = ceil * R.ceil[i] * k;
      const prep = wall * cd[i] + (s.wp ? wall * R.wp[i] : 0);
      const cover = (s.furn === '1' ? area * R.furn[i] : 0) + R.base[i];
      const lack = EXTRAS.reduce((a, x) => a + s.ex[x.k] * x.p[i], 0);
      const parts = { w, c, prep, lack, cover };
      const sum = w + c + prep + lack + cover;
      return { ...parts, raw: sum, sum: Math.max(R.min[i], sum) };
    };
    const lo = part(0), hi = part(1);
    const rlo = round10(lo.sum), rhi = round10(hi.sum);
    // days (one painter)
    const prod = [55, 45, 32][+s.cond] * (s.col === 's' ? .8 : 1) * (s.furn === '1' ? .9 : 1) * (H >= 3.4 ? .9 : 1);
    const dd = (area / prod) + (s.wp ? wall / 45 : 0) + EXTRAS.reduce((a, x) => a + s.ex[x.k] * x.d, 0);
    const dl = Math.max(1, Math.round(dd * .85)), dh = Math.max(dl, Math.ceil(dd * 1.1));
    // bars: component midpoints; a minimum charge shows up as its own row so the bars add up to the midpoint
    const mid = (lo.sum + hi.sum) / 2, rmid = (rlo + rhi) / 2;
    const comp = key => (lo[key] + hi[key]) / 2;
    const rows = [['w', 'Wände', wall], ['c', 'Decken', ceil], ['prep', 'Vorarbeit'], ['lack', 'Lackieren'], ['cover', 'Abdecken & Anfahrt']].map(([key, label, m2]) => ({ key, label, m2, v: comp(key) }));
    const sumC = rows.reduce((a, r) => a + r.v, 0);
    if (mid - sumC > 1) rows.push({ key: 'min', label: 'Mindestauftrag (Ausgleich)', v: mid - sumC });
    const shown = rows.filter(r => r.v > 0.5);
    const rounded = apportion(shown.map(r => r.v), round10(rmid));
    shown.forEach((r, i) => { r.r = rounded[i]; });
    return {
      ok: true, input: s, H, wall, ceil, area, extrasOnly, openings, factor: k, lo, hi,
      range: [rlo, rhi], mid: rmid, days: [dl, dh], bars: shown, minApplied: lo.raw < R.min[0] || hi.raw < R.min[1]
    };
  };

  /* stable text key of the inputs that matter; changes whenever the estimate would change */
  const fingerprint = raw => {
    const s = clean(raw), v = validate(s);
    if (v.errors.length || v.empty) return '';
    const o = s.mode === 'flat' ? { m: 'f', a: parse(s.area) || 0 } : { m: 'r', r: s.rooms.filter(r => !(blank(r.l) && blank(r.b) && blank(r.f) && blank(r.t))).map(r => [parse(r.l), parse(r.b), blank(r.f) ? 0 : parse(r.f), blank(r.t) ? 0 : parse(r.t), String(r.n).trim()]) };
    return JSON.stringify({ ...o, op: s.mode === 'flat' ? OPEN.map(x => s.op[x.k]) : 0, h: s.h, c: s.col, d: s.cond, f: s.furn, ce: s.ceil, w: s.wp, x: EXTRAS.map(x => s.ex[x.k]) });
  };

  const de = (n, d = 0) => Number(n).toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d });
  const eur = x => de(x) + ' €';
  const m2 = x => de(Math.round(x)) + ' m²';

  /* text for the enquiry. `priced` false => no amounts, no days anywhere */
  const summarize = (res, priced) => {
    const s = res.input, ex = EXTRAS.filter(x => s.ex[x.k] > 0);
    const cnt = s.rooms.filter(r => !(blank(r.l) && blank(r.b) && blank(r.f) && blank(r.t))).length;
    const what = s.mode === 'flat' ? `${de(parse(s.area), parse(s.area) % 1 ? 1 : 0)} m² Wohnfläche` : (res.extrasOnly ? 'Nur Lackierarbeiten' : `${cnt} ${cnt === 1 ? 'Raum' : 'Räume'}`);
    const scope = [LABELS.h[s.h] && `Raumhöhe ${LABELS.h[s.h]}`, `Wände ${LABELS.col[s.col].toLowerCase()}`, LABELS.cond[s.cond], `Wohnung ${LABELS.furn[s.furn]}`, s.ceil ? 'Decken mitstreichen' : 'Decken nicht streichen', s.wp && 'Tapeten entfernen'].filter(Boolean);
    const lines = [];
    if (s.mode === 'flat') lines.push(`Wohnfläche ${de(parse(s.area), parse(s.area) % 1 ? 1 : 0)} m²`);
    else for (const r of s.rooms) { if (blank(r.l) && blank(r.b) && blank(r.f) && blank(r.t)) continue; lines.push(`${String(r.n).trim() || 'Raum'}: ${de(parse(r.l), 1)} × ${de(parse(r.b), 1)} m, ${blank(r.f) ? 0 : parse(r.f)} Fenster, ${blank(r.t) ? 0 : parse(r.t)} Türen`); }
    if (s.mode === 'flat') {
      const g = OPEN.filter(x => s.op[x.k] !== '');
      if (g.length) lines.push('Angegeben: ' + g.map(x => `${s.op[x.k]} ${+s.op[x.k] === 1 ? x.one : x.n}`).join(', ') + (g.length < OPEN.length ? ' (übrige typisch geschätzt)' : ''));
      else lines.push('Türen und Fenster: nicht gezählt, typische Werte angenommen');
    }
    lines.push(scope.join(', '));
    for (const x of ex) lines.push(`${s.ex[x.k]} × ${x.n} lackieren`);
    lines.push(`Streichfläche ca. ${m2(res.area)}`);
    const head = priced ? `Preisrechner-Schätzung (Beispielwerte): ${eur(res.range[0])} – ${eur(res.range[1])}, ca. ${res.days[0] === res.days[1] ? res.days[0] : res.days[0] + '–' + res.days[1]} Arbeitstage` : 'Angaben aus dem Rechner (ohne Preis)';
    return {
      title: priced ? `${eur(res.range[0])} – ${eur(res.range[1])}` : `${what} · ca. ${m2(res.area)} Streichfläche`,
      line: priced ? `${what} · ca. ${m2(res.area)} Streichfläche · ca. ${res.days[0] === res.days[1] ? res.days[0] : res.days[0] + '–' + res.days[1]} Arbeitstage` : scope.slice(0, 3).join(' · '),
      text: head + '\n' + lines.join('\n')
    };
  };

  return { RATES, EXTRAS, OPEN, HIDX, typical, LIMITS, LABELS, defaults, emptyRoom, clean, parse, validate, compute, fingerprint, summarize, surfaceFactor, round10, eur, m2, de };
})();
if (typeof module !== 'undefined') module.exports = WernerCalc;
