{
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const still = matchMedia('(prefers-reduced-motion: reduce)');
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
};

/* ---------- mobile menu ---------- */
{
  const btn = $('menu-btn'), panel = $('mnav');
  if (btn && panel) {
    const set = open => {
      btn.setAttribute('aria-expanded', String(open)); panel.hidden = !open;
      document.documentElement.classList.toggle('menu-open', open);
      if (open) panel.querySelector('a')?.focus();
    };
    btn.addEventListener('click', () => set(btn.getAttribute('aria-expanded') !== 'true'));
    panel.addEventListener('click', e => { if (e.target.closest('a')) set(false); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !panel.hidden) { set(false); btn.focus(); } });
    matchMedia('(min-width: 960px)').addEventListener('change', e => { if (e.matches) set(false); });
  }
}

/* ---------- district ticker: pause button ---------- */
{
  const b = $('mq-btn'), mq = b?.closest('.mq');
  if (b) {
    const paint = p => { b.setAttribute('aria-pressed', String(p)); b.textContent = p ? 'Laufband starten' : 'Laufband anhalten'; mq.classList.toggle('paused', p); };
    paint(!!store.get('werner-mq-paused'));
    b.addEventListener('click', () => { const p = b.getAttribute('aria-pressed') !== 'true'; paint(p); store.set('werner-mq-paused', p); });
  }
}

/* ---------- inquiry form + saved estimate ---------- */
const showEstimate = est => {
  const box = $('est'); if (!box) return;
  if (!est || !est.price) { box.hidden = true; return; }
  box.hidden = false; $('est-p').textContent = est.price; $('est-d').textContent = est.line;
  if (location.pathname.endsWith('index.html') || location.pathname.endsWith('/')) box.querySelector('.est-edit').setAttribute('href', '#preise');
};
showEstimate(store.get('werner-est'));
{
  const f = $('anfrage'), s = $('status');
  if (f) f.addEventListener('submit', e => {
    e.preventDefault();
    const v = id => $(id).value.trim();
    if (!v('f-name') || !v('f-kontakt')) { s.textContent = 'Bitte Name und Telefon oder E-Mail angeben.'; return; }
    const est = store.get('werner-est');
    const withEst = est && $('f-est') && $('f-est').checked && !$('est').hidden;
    const body = `Name: ${v('f-name')}\nKontakt: ${v('f-kontakt')}\nBezirk: ${v('f-bezirk') || '–'}\n\n${v('f-text')}` + (withEst ? `\n\n${est.text}` : '');
    location.href = `mailto:office@malerei-werner.at?subject=${encodeURIComponent('Anfrage Malerarbeiten ' + (v('f-bezirk') || 'Wien'))}&body=${encodeURIComponent(body)}`;
    s.textContent = 'Ihr E-Mail-Programm sollte sich jetzt mit der fertigen Anfrage öffnen. Falls nicht, schreiben Sie bitte direkt an office@malerei-werner.at oder rufen Sie an.';
  });
}

/* ---------- price calculator (Vienna, incl. 20 % USt.; [low, high]) ---------- */
const root = $('calc');
if (root) {
  const R = {
    wall: [8, 12], ceil: [9.5, 14],                    // €/m² painted surface, 2 coats incl. material
    col: { w: 1, l: 1.1, s: 1.3 },                     // wall colour factor
    cond: [[0, 0], [1, 2.5], [3, 6]],                  // prep on walls, €/m²
    furn: [.8, 1.6], wp: [4, 9], base: [60, 120],      // furniture covering per m², wallpaper removal per wall m², travel + covering material
    min: [250, 350]
  };
  const bulk = a => a > 200 ? .88 : a > 120 ? .94 : a < 40 ? 1.15 : 1;   // big jobs cost less per m²
  const EX = [
    { k: 'door', n: 'Türen mit Türstock', p: [140, 260], d: .35 },
    { k: 'kast', n: 'Kastenfenster', p: [180, 350], d: .5 },
    { k: 'win', n: 'Fenster', p: [70, 140], d: .25 },
    { k: 'heat', n: 'Heizkörper', p: [60, 130], d: .2 }
  ];
  const KEY = 'werner-calc-v1';
  let st = { mode: 'flat', area: 55, h: '3.2', col: 'w', cond: '1', furn: '0', ceil: true, wp: false,
    ex: { door: 0, kast: 0, win: 0, heat: 0 },
    rooms: [{ n: 'Wohnzimmer', l: 5, b: 4, f: 2, t: 1 }, { n: 'Schlafzimmer', l: 4, b: 3.5, f: 1, t: 1 }] };
  const saved = store.get(KEY);
  if (saved && typeof saved === 'object') st = { ...st, ...saved, ex: { ...st.ex, ...(saved.ex || {}) } };
  const num = v => { const x = parseFloat(String(v).replace(',', '.')); return isFinite(x) && x > 0 ? x : 0; };
  const eur = x => (Math.round(x / 10) * 10).toLocaleString('de-DE') + ' €';
  const m2 = x => Math.round(x).toLocaleString('de-DE') + ' m²';
  const nf = (x, d = 1) => num(x).toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d });
  const pl = (n, a, b) => `${num(n).toLocaleString('de-DE')} ${num(n) === 1 ? a : b}`;

  const rooms = $('rooms'), extras = $('extras');
  const drawRooms = () => {
    rooms.innerHTML = st.rooms.map((r, i) => `<div class="room-row" data-i="${i}">
      <label class="rn">Raum<input data-f="n" value="${esc(r.n)}" aria-label="Name von Raum ${i + 1}"></label>
      <label>Länge m<input data-f="l" type="number" inputmode="decimal" min="0" step="0.1" value="${esc(r.l)}"></label>
      <label>Breite m<input data-f="b" type="number" inputmode="decimal" min="0" step="0.1" value="${esc(r.b)}"></label>
      <label>Fenster<input data-f="f" type="number" inputmode="numeric" min="0" step="1" value="${esc(r.f)}"></label>
      <label>Türen<input data-f="t" type="number" inputmode="numeric" min="0" step="1" value="${esc(r.t)}"></label>
      <button type="button" class="del" aria-label="Raum ${i + 1} entfernen">×</button></div>`).join('');
  };
  const drawExtras = () => {
    extras.innerHTML = EX.map(x => `<div class="step"><span>${x.n}</span>
      <button type="button" data-x="${x.k}" data-d="-1" aria-label="${x.n} weniger">−</button>
      <output id="x-${x.k}">${st.ex[x.k]}</output>
      <button type="button" data-x="${x.k}" data-d="1" aria-label="${x.n} mehr">+</button></div>`).join('');
  };
  const syncUI = () => {
    for (const g of root.querySelectorAll('.seg')) for (const b of g.children) b.setAttribute('aria-pressed', String(st[g.dataset.k] === b.dataset.v));
    $('m-flat').hidden = st.mode !== 'flat'; $('m-rooms').hidden = st.mode !== 'rooms';
    $('c-area').value = st.area; $('c-ceil').checked = st.ceil; $('c-wp').checked = st.wp;
  };
  const labels = () => {   // live values in the measuring drawing
    const r = st.mode === 'rooms' ? st.rooms[0] : null;
    const t = (id, s) => { const el = $(id); if (el) el.textContent = s; };
    t('ml-l', r && num(r.l) ? `Länge ${nf(r.l)} m` : 'Länge');
    t('ml-b', r && num(r.b) ? `Breite ${nf(r.b)} m` : 'Breite');
    t('ml-h', `Höhe ${nf(st.h)} m`);
    t('ml-f', r ? pl(r.f, 'Fenster', 'Fenster') : 'Fenster');
    t('ml-t', r ? pl(r.t, 'Tür', 'Türen') : 'Tür');
  };

  let est = null;
  const calc = () => {
    labels();
    const H = num(st.h) || 2.6;
    let wall = 0, ceil = 0;
    if (st.mode === 'flat') { const A = num(st.area); wall = A * H * .85; ceil = A * .9; }   // tiles in bath/kitchen, openings, wall thickness
    else for (const r of st.rooms) { const l = num(r.l), b = num(r.b); wall += Math.max(0, 2 * (l + b) * H - num(r.f) * 1.6 - num(r.t) * 1.9); ceil += l * b; }
    if (!st.ceil) ceil = 0;
    const area = wall + ceil, k = bulk(area) * (H >= 3.4 ? 1.1 : 1);
    const cf = R.col[st.col] || 1, cd = R.cond[+st.cond] || R.cond[0];
    const part = i => {
      const w = wall * R.wall[i] * cf * k, c = ceil * R.ceil[i] * k;
      const prep = wall * cd[i] + (st.wp ? wall * R.wp[i] : 0);
      const cover = (st.furn === '1' ? area * R.furn[i] : 0) + R.base[i];
      const lack = EX.reduce((a, x) => a + st.ex[x.k] * x.p[i], 0);
      return { w, c, prep, cover, lack, sum: Math.max(R.min[i], w + c + prep + cover + lack) };
    };
    const lo = part(0), hi = part(1), price = $('r-price'), bars = $('r-bars');
    if (area < 1 && !EX.some(x => st.ex[x.k])) {
      price.textContent = '–'; $('r-area').textContent = 'Bitte Fläche eingeben'; $('r-days').textContent = '–'; bars.innerHTML = ''; est = null; return;
    }
    const range = `${eur(lo.sum)} – ${eur(hi.sum)}`;
    price.textContent = range;
    $('r-area').textContent = m2(area);
    const prod = [55, 45, 32][+st.cond] * (st.col === 's' ? .8 : 1) * (st.furn === '1' ? .9 : 1) * (H >= 3.4 ? .9 : 1);
    const d = area / prod + (st.wp ? wall / 45 : 0) + EX.reduce((a, x) => a + st.ex[x.k] * x.d, 0);
    const dl = Math.max(1, Math.round(d * .85)), dh = Math.max(dl, Math.ceil(d * 1.1));
    const days = dl === dh ? `ca. ${dl} Arbeitstag${dl > 1 ? 'e' : ''}` : `ca. ${dl}–${dh} Arbeitstage`;
    $('r-days').textContent = days;
    const mid = key => (lo[key] + hi[key]) / 2;
    const rows = [[`Wände · ${m2(wall)}`, mid('w')], [`Decken · ${m2(ceil)}`, mid('c')], ['Vorarbeit', mid('prep')], ['Lackieren', mid('lack')], ['Abdecken & Anfahrt', mid('cover')]].filter(r => r[1] > 0);
    const max = Math.max(...rows.map(r => r[1]));
    bars.innerHTML = rows.map(([n, v]) => `<div class="bar"><span>${n}</span><i style="width:${Math.max(3, v / max * 100)}%"></i><b>${eur(v)}</b></div>`).join('');
    const lab = q => root.querySelector(`[data-k="${q}"] [aria-pressed="true"]`)?.textContent || '';
    const what = st.mode === 'flat' ? `${num(st.area).toLocaleString('de-DE')} m² Wohnfläche` : `${pl(st.rooms.length, 'Raum', 'Räume')}`;
    est = {
      price: range,
      line: `${what} · ${lab('h')} · ${lab('col')} · ${m2(area)} Streichfläche · ${days}`,
      text: `Preisrechner-Schätzung: ${range}, ${days}\n` +
        (st.mode === 'flat' ? `Wohnfläche ${num(st.area).toLocaleString('de-DE')} m²` : st.rooms.map(r => `${r.n}: ${nf(r.l)} × ${nf(r.b)} m, ${pl(r.f, 'Fenster', 'Fenster')}, ${pl(r.t, 'Tür', 'Türen')}`).join('\n')) +
        `\nRaumhöhe ${lab('h')}, Farbe ${lab('col')}, Zustand ${lab('cond')}, ${lab('furn')}` +
        `${st.ceil ? ', Decken mitstreichen' : ''}${st.wp ? ', Tapeten entfernen' : ''}` +
        EX.filter(x => st.ex[x.k]).map(x => `\n${st.ex[x.k]} × ${x.n} lackieren`).join('')
    };
    store.set('werner-est', est); showEstimate(est);
  };
  const save = () => store.set(KEY, st);
  const update = () => { syncUI(); calc(); save(); };

  root.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const g = b.closest('.seg');
    if (g) { st[g.dataset.k] = b.dataset.v; update(); return; }
    if (b.dataset.x) { const k = b.dataset.x; st.ex[k] = Math.max(0, Math.min(40, st.ex[k] + +b.dataset.d)); $('x-' + k).textContent = st.ex[k]; update(); return; }
    if (b.classList.contains('del')) { st.rooms.splice(+b.closest('.room-row').dataset.i, 1); drawRooms(); update(); }
  });
  rooms.addEventListener('input', e => {
    const row = e.target.closest('.room-row'); if (!row) return;
    st.rooms[+row.dataset.i][e.target.dataset.f] = e.target.value; calc(); save();
  });
  $('add-room').addEventListener('click', () => {
    const names = ['Küche', 'Kinderzimmer', 'Vorzimmer', 'Arbeitszimmer', 'Bad'];
    st.rooms.push({ n: names[st.rooms.length % names.length], l: 3.5, b: 3, f: 1, t: 1 }); drawRooms(); update();
    rooms.lastElementChild?.querySelector('[data-f="l"]')?.focus();
  });
  $('c-area').addEventListener('input', e => { st.area = e.target.value; calc(); save(); });
  $('c-ceil').addEventListener('change', e => { st.ceil = e.target.checked; update(); });
  $('c-wp').addEventListener('change', e => { st.wp = e.target.checked; update(); });
  $('r-send').addEventListener('click', () => {
    if ($('f-est')) $('f-est').checked = true;
    $('kontakt').scrollIntoView({ behavior: still.matches ? 'auto' : 'smooth' });
    setTimeout(() => $('f-name')?.focus({ preventScroll: true }), 500);
  });
  drawRooms(); drawExtras(); update();
}
}

/* ---------- hero: click to replay the CSS painting ---------- */
{
  const w = document.getElementById('paintwall');
  if (w) w.addEventListener('click', () => { w.classList.remove('go'); void w.getBoundingClientRect(); w.classList.add('go'); });
}

/* ---------- light / dark switch: the page gets painted over ---------- */
{
  const root = document.documentElement, KEY = 'werner-theme';
  const dark = matchMedia('(prefers-color-scheme: dark)'), still = matchMedia('(prefers-reduced-motion: reduce)');
  const btns = document.querySelectorAll('.theme-btn');
  const cur = () => root.dataset.theme === 'dark' || root.dataset.theme === 'light' ? root.dataset.theme : (dark.matches ? 'dark' : 'light');
  const label = () => {
    const d = cur() === 'dark';
    for (const b of btns) { b.setAttribute('aria-pressed', String(d)); b.setAttribute('aria-label', d ? 'Helles Design einschalten' : 'Dunkles Design einschalten'); b.title = d ? 'Hell streichen' : 'Dunkel streichen'; }
  };
  const apply = t => { root.dataset.theme = t; try { localStorage.setItem(KEY, JSON.stringify(t)); } catch (e) {} label(); };
  label(); dark.addEventListener('change', label);
  // keep the visitor's own choice if the host page resets the theme while loading
  addEventListener('load', () => { try { const t = JSON.parse(localStorage.getItem(KEY)); if ((t === 'light' || t === 'dark') && root.dataset.theme !== t) apply(t); } catch (e) {} });
  new MutationObserver(label).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  let busy = false;
  for (const b of btns) b.addEventListener('click', () => {
    if (busy) return;
    const next = cur() === 'dark' ? 'light' : 'dark';
    b.classList.remove('roll'); void b.offsetWidth; b.classList.add('roll');
    if (still.matches) { apply(next); return; }
    busy = true;
    const o = document.createElement('div');
    o.className = 'paint-over to-' + next; o.setAttribute('aria-hidden', 'true');
    o.innerHTML = '<i></i>'.repeat(innerWidth < 640 ? 4 : 6);
    document.body.append(o);
    setTimeout(() => { apply(next); o.classList.add('done'); }, 820);
    setTimeout(() => { o.remove(); busy = false; }, 1250);
  });
}
