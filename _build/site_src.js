/* Malerei der Werner – page behaviour. Concatenated after calc_core.js (WernerCalc) into site.js. No external requests. */
{
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const still = matchMedia('(prefers-reduced-motion: reduce)');
const C = WernerCalc;
const DS = document.body.dataset;
const DEMO = DS.demo === '1', PRICED = DS.pricing === 'priced', SITE = DS.site || 'site';
let EXAMPLE = null;
if (DEMO) { const q = new URLSearchParams(location.search).get('beispiel'); if ((q === 'preise' && PRICED) || (q === 'details' && !PRICED)) EXAMPLE = q; }

/* ---------- storage: sessionStorage for the calculator (this tab only), memory fallback, nothing at all during an example ---------- */
const mem = {};
const store = {
  get(k) { if (EXAMPLE) return mem[k] ?? null; try { const v = sessionStorage.getItem(k); return v ? JSON.parse(v) : (mem[k] ?? null); } catch (e) { return mem[k] ?? null; } },
  set(k, v) { mem[k] = v; if (EXAMPLE) return; try { sessionStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
  del(k) { delete mem[k]; if (EXAMPLE) return; try { sessionStorage.removeItem(k); } catch (e) {} }
};
for (const k of ['werner-est', 'werner-calc-v1']) { try { localStorage.removeItem(k); } catch (e) {} try { sessionStorage.removeItem(k); } catch (e) {} }   // obsolete state from earlier versions

/* ---------- mobile menu ---------- */
{
  const btn = $('menu-btn'), panel = $('mnav');
  if (btn && panel) {
    const set = open => {
      btn.setAttribute('aria-expanded', String(open)); panel.hidden = !open;
      document.documentElement.classList.toggle('menu-open', open);
      if (open) panel.querySelector('a, button')?.focus();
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
    let paused = false; try { paused = JSON.parse(localStorage.getItem('werner-mq-paused')) === true; } catch (e) {}
    const paint = p => { b.setAttribute('aria-pressed', String(p)); b.textContent = p ? 'Laufband starten' : 'Laufband anhalten'; mq.classList.toggle('paused', p); };
    paint(paused);
    b.addEventListener('click', () => { const p = b.getAttribute('aria-pressed') !== 'true'; paint(p); try { localStorage.setItem('werner-mq-paused', JSON.stringify(p)); } catch (e) {} });
  }
}

/* ---------- demo: phone buttons explain, nothing is dialled ---------- */
{
  const t = $('toast'); let timer;
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-demo="call"]'); if (!b || !t) return;
    t.textContent = 'Vorschau: Hier würde Ihr Handy den Werner anrufen. Im Entwurf wird nichts gewählt.';
    t.hidden = false; clearTimeout(timer); timer = setTimeout(() => { t.hidden = true; }, 6000);
  });
}

/* ---------- state shared by calculator and enquiry form ---------- */
const EXAMPLES = {
  preise: { area: '71', h: '3.2', col: 'w', cond: '1', furn: '0', ceil: true },
  details: { area: '71', h: '3.2', col: 'w', cond: '1', furn: '0', ceil: true }
};
const KS = 'werner-calc-v2:' + SITE, KA = 'werner-attach-v2:' + SITE, KD = 'werner-decline-v2:' + SITE;
let st = C.clean(EXAMPLE ? EXAMPLES[EXAMPLE] : store.get(KS));
let attached = false;
{
  const fp = C.fingerprint(st), rec = store.get(KA);
  attached = !!(fp && ((rec && rec.fp === fp) || EXAMPLE));
  if (EXAMPLE && attached) store.set(KA, { fp });        // memory only
  else if (rec && !attached) store.del(KA);
}
const result = () => C.compute(st);
const detach = () => { attached = false; store.del(KA); };
/* A finished calculation goes along with the enquiry by itself (inputs only, never amounts). The visitor sees it in the form and can remove it;
   a removal holds for exactly those inputs and ends as soon as the inputs change. */
const declined = () => { const r = store.get(KD); return !!(r && r.fp === C.fingerprint(st)); };
const decline = () => { const fp = C.fingerprint(st); detach(); if (fp) store.set(KD, { fp }); };
const attach = () => { const fp = C.fingerprint(st); if (!fp) return false; attached = true; store.set(KA, { fp }); return true; };
const summary = res => C.summarize(res, PRICED);

/* ---------- enquiry form ---------- */
const form = $('anfrage');
let wzRefresh = () => {};
const renderForm = () => {
  if (!form) return;
  const res = attached ? result() : null, box = $('est');
  if (res && res.ok) {
    const s = summary(res);
    $('est-p').textContent = s.title; $('est-d').textContent = s.line; box.hidden = false; $('noest').hidden = true;
  } else { if (attached) detach(); box.hidden = true; $('noest').hidden = false; }
  wzRefresh();
};
/* contact check: same rules as server/enquiry_app.py (shared vectors in tests/contact_vectors.json) */
const EMAIL_RE = /^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*\.[A-Za-z]{2,}$/;
const validEmail = v => v.length <= 254 && EMAIL_RE.test(v) && !v.includes('..') && !v.startsWith('.') && !v.includes('.@');
const validPhone = v => {
  const s = v.trim();
  if (!/^\+?[()\d\s\/.-]{5,30}$/.test(s)) return false;
  let plus = s.startsWith('+'), d = s.replace(/\D/g, '');
  if (s.startsWith('00')) { plus = true; d = d.slice(2); }
  if (plus) { if (d.length < 8 || d.length > 15 || d.startsWith('0')) return false; return !(d.startsWith('43') && (d.length - 2 < 4 || d.length - 2 > 13)); }
  if (!d.startsWith('0') || d.startsWith('00')) return false;
  const n = d.length - 1; return n >= 6 && n <= 13;
};
const contactOk = v => (v.includes('@') ? validEmail(v) : validPhone(v));
if (typeof window !== 'undefined') window.__werner = { contactOk };
const ENDPOINT = form ? (form.dataset.endpoint || '') : '';
if (form) {
  const fld = id => $(id).value.trim();
  const status = (t, alert) => { const el = $('status'); el.setAttribute('role', alert ? 'alert' : 'status'); el.textContent = t; };
  const clearErr = () => { for (const id of ['e-name', 'e-kontakt']) $(id).textContent = ''; for (const id of ['f-name', 'f-kontakt']) $(id).removeAttribute('aria-invalid'); status(''); if ($('f-fallback')) $('f-fallback').hidden = true; };
  const fieldErr = (id, errId, t) => { $(errId).textContent = t; $(id).setAttribute('aria-invalid', 'true'); };
  const message = () => {
    const rows = [['Name', fld('f-name')], ['Kontakt', fld('f-kontakt')], ['Bezirk', $('f-bezirk').value ? $('f-bezirk').selectedOptions[0].textContent : ''], ['Wann', $('f-zeit').value],
      ['Bezug', $('f-ref') ? 'Projekt „' + $('f-ref').value + '“' : ''], ['Beschreibung', fld('f-text')]].filter(r => r[1]);
    const res = attached ? result() : null;
    if (res && res.ok) rows.push(['Angaben aus dem Rechner (ohne Preis)', C.summarize(res, false).text.split('\n').slice(1).join('\n')]);   // amounts never travel with an enquiry
    return rows;
  };
  const mailBody = () => message().map(([k, v]) => `${k}: ${v}`).join('\n');
  const openMail = () => {
    const to = form.dataset.mailto || '';
    location.href = `mailto:${encodeURIComponent(to).replace(/%40/g, '@')}?subject=${encodeURIComponent('Anfrage Malerarbeiten ' + ($('f-bezirk').value || 'Wien'))}&body=${encodeURIComponent(mailBody())}`;
    status(`Ihr E-Mail-Programm sollte sich jetzt mit der fertigen Anfrage öffnen. Falls nicht, schreiben Sie bitte direkt an ${to} oder rufen Sie an.`);
  };
  const validate = () => {
    clearErr(); let bad = null;
    if (!fld('f-name')) { fieldErr('f-name', 'e-name', 'Bitte Ihren Namen angeben.'); bad = bad || $('f-name'); }
    if (!EXAMPLE && !contactOk(fld('f-kontakt'))) { fieldErr('f-kontakt', 'e-kontakt', 'Bitte eine Telefonnummer (z. B. 0664 1234567 oder +43 664 1234567) oder E-Mail-Adresse angeben.'); bad = bad || $('f-kontakt'); }
    if (bad) { bad.focus(); return false; }
    return true;
  };

  /* --- live delivery (production builds with a configured endpoint) --- */
  let busy = false, idem = '', token = '', tokenAt = 0;
  const rnd = () => { const a = new Uint8Array(12); if (window.crypto && crypto.getRandomValues) crypto.getRandomValues(a); else for (let i = 0; i < 12; i++) a[i] = Math.floor(Math.random() * 256); return Array.from(a, b => b.toString(16).padStart(2, '0')).join(''); };
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const getToken = () => fetch(ENDPOINT.replace(/\/+$/, '') + '/token', { cache: 'no-store', credentials: 'same-origin' }).then(r => r.json()).then(j => { token = j.token || ''; tokenAt = Date.now(); }).catch(() => {});
  if (ENDPOINT) { getToken(); form.addEventListener('input', () => { idem = ''; }); window.addEventListener('online', () => { if ($('status').dataset.offline) { status('Wieder online. Sie können Ihre Anfrage jetzt senden.'); delete $('status').dataset.offline; } }); }
  const pending = on => { busy = on; const b = $('f-submit'); b.disabled = on; b.setAttribute('aria-busy', on ? 'true' : 'false'); form.setAttribute('aria-busy', on ? 'true' : 'false'); };
  const failure = (text, fields) => {
    pending(false); status(text, true);
    if (fields) { if (fields.name) fieldErr('f-name', 'e-name', fields.name); if (fields.kontakt) fieldErr('f-kontakt', 'e-kontakt', fields.kontakt); }
    if ($('f-fallback')) $('f-fallback').hidden = false;
    (fields && fields.name ? $('f-name') : fields && fields.kontakt ? $('f-kontakt') : $('f-submit')).focus();
  };
  const send = async () => {
    if (busy) return;                                    // double taps while a request is running
    pending(true); status('Wird gesendet …');
    if (navigator.onLine === false) { $('status').dataset.offline = '1'; return failure('Sie sind gerade offline. Ihre Angaben bleiben erhalten – bitte senden Sie die Anfrage, sobald Sie wieder verbunden sind.'); }
    if (!idem) idem = rnd();                              // same key for retries of the same content, new key after edits
    if (token) { const wait = 3300 - (Date.now() - tokenAt); if (wait > 0) await sleep(wait); }
    const body = new URLSearchParams();
    for (const k of ['name', 'kontakt', 'bezirk', 'zeit', 'text']) body.set(k, $('f-' + k).value.trim());
    if ($('f-ref')) body.set('ref', $('f-ref').value);
    body.set('kontakt_zweit', form.elements.kontakt_zweit ? form.elements.kontakt_zweit.value : '');
    body.set('idem', idem); if (token) body.set('token', token);
    const res = attached ? result() : null;
    if (res && res.ok) body.set('calc', JSON.stringify(C.clean(st)));          // inputs only, never an amount
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), 20000);
    let r, j = null;
    try {
      r = await fetch(ENDPOINT, { method: 'POST', body, headers: { Accept: 'application/json' }, credentials: 'same-origin', cache: 'no-store', signal: ctl.signal });
      try { j = await r.json(); } catch (_) {}
    } catch (_) {
      clearTimeout(timer);
      return failure('Die Verbindung ist abgebrochen oder zu langsam. Ihre Angaben sind noch da. Bitte senden Sie noch einmal. Falls die Anfrage schon angekommen ist, wird sie nicht doppelt gezählt.');
    }
    clearTimeout(timer);
    if (r.ok && j && j.ok) {
      pending(false); detach(); idem = ''; form.reset(); renderForm(); renderCalc();
      form.hidden = true; $('danke-t').textContent = j.message; $('danke').hidden = false; $('danke').scrollIntoView({ behavior: still.matches ? 'auto' : 'smooth', block: 'start' }); $('danke').focus({ preventScroll: true });
      return;
    }
    if (j && j.code === 'spam') { token = ''; getToken(); }
    failure((j && j.message) || 'Die Anfrage konnte nicht gesendet werden. Bitte versuchen Sie es noch einmal oder rufen Sie an.', j && j.fields);
  };


  /* --- step-by-step form: taps fill the same fields the plain form uses (f-bezirk, f-zeit, f-text) --- */
  const wz = $('wz');
  if (wz) {
    const steps = [...wz.querySelectorAll('.wz-step')], nav = $('wz-nav'), nextB = $('wz-next'), backB = $('wz-back');
    const pick = { was: [], groesse: '', bezirk: '', wann: '' };
    let cur = 'was';
    const sizeAsked = () => !(attached && (() => { const r = result(); return r && r.ok; })());
    const order = () => steps.map(x => x.dataset.s).filter(id => id !== 'groesse' || sizeAsked()).concat('kontakt');
    const compose = () => {                                            // the sentence the plain form's text box would hold
      const parts = [];
      if (pick.was.length) parts.push('Gewünscht: ' + pick.was.join(', ') + '.');
      if (pick.groesse) parts.push('Größe der Wohnung: ' + pick.groesse + '.');
      if (parts.length) $('f-text').value = parts.join(' ');
    };
    const paint = () => {
      const o = order(), i = o.indexOf(cur), last = cur === 'kontakt';
      form.dataset.step = cur;
      for (const x of steps) x.hidden = x.dataset.s !== cur;
      $('wz-count').textContent = last ? `Letzte Angabe · ${o.length} von ${o.length}` : `Frage ${i + 1} von ${o.length}`;
      $('wz-fill').style.width = Math.round(((i + 1) / o.length) * 100) + '%';
      backB.hidden = i === 0;
      const has = cur === 'was' ? pick.was.length > 0 : !!pick[cur];
      nextB.textContent = has ? 'Weiter' : 'Überspringen'; nextB.classList.toggle('ghost', !has);
    };
    const sync = () => {
      for (const b of wz.querySelectorAll('.wz-o')) {
        const k = b.closest('.wz-step').dataset.s, v = b.dataset.v;
        b.setAttribute('aria-pressed', String(k === 'was' ? pick.was.includes(v) : pick[k] === v));
      }
    };
    const go = (id, focus) => {
      cur = id; paint();
      if (focus) { const t = id === 'kontakt' ? form.querySelector('.wz-q') : wz.querySelector(`.wz-step[data-s="${id}"] legend`); if (t) { t.focus({ preventScroll: true }); t.scrollIntoView({ block: 'nearest', behavior: still.matches ? 'auto' : 'smooth' }); } }
    };
    const step = d => { const o = order(), i = Math.max(0, Math.min(o.length - 1, o.indexOf(cur) + d)); go(o[i], true); };
    const init = () => {
      pick.was = []; pick.groesse = ''; pick.bezirk = $('f-bezirk').value; pick.wann = $('f-zeit').value;
      cur = 'was'; sync(); paint();
    };
    wzRefresh = () => { if (!order().includes(cur)) cur = 'was'; paint(); };
    wz.addEventListener('click', e => {
      const b = e.target.closest('.wz-o'); if (!b) return;
      const k = b.closest('.wz-step').dataset.s, v = b.dataset.v;
      if (k === 'was') { const i = pick.was.indexOf(v); if (i < 0) pick.was.push(v); else pick.was.splice(i, 1); compose(); }
      else {
        pick[k] = v;
        if (k === 'bezirk') $('f-bezirk').value = v;
        if (k === 'wann') $('f-zeit').value = v;
        if (k === 'groesse') compose();
      }
      idem = '';
      sync(); paint();
      if (k !== 'was') setTimeout(() => { if (cur === k) step(1); }, still.matches ? 0 : 220);   // one tap answers a single-choice question
    });
    nextB.addEventListener('click', () => step(1));
    backB.addEventListener('click', () => step(-1));
    form.addEventListener('reset', () => setTimeout(init, 0));
    form.classList.add('is-wiz'); wz.hidden = false; nav.hidden = false;
    init();
  }

  form.addEventListener('submit', e => {
    if (!ENDPOINT && !DEMO && !form.dataset.mailto) return;
    e.preventDefault();
    if (!validate()) return;
    if (DEMO) {
      const rows = message(), res = attached ? result() : null;
      $('pv-list').innerHTML = rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v).replace(/\n/g, '<br>')}</dd></div>`).join('');
      if ($('pv-n')) $('pv-n').hidden = !(PRICED && res && res.ok);
      form.hidden = true; const pv = $('vorschau'); pv.hidden = false;
      pv.scrollIntoView({ behavior: still.matches ? 'auto' : 'smooth', block: 'start' }); pv.focus({ preventScroll: true });
      return;
    }
    if (ENDPOINT) send(); else openMail();
  });
  $('f-mail')?.addEventListener('click', () => { if (validate()) openMail(); });
  $('pv-back')?.addEventListener('click', () => { $('vorschau').hidden = true; form.hidden = false; $('f-name').focus(); });
  $('est-rm')?.addEventListener('click', () => { decline(); renderForm(); renderCalc(); });
  for (const id of ['f-name', 'f-kontakt']) $(id).addEventListener('input', () => { $(id).removeAttribute('aria-invalid'); $('e-' + (id === 'f-name' ? 'name' : 'kontakt')).textContent = ''; });
}

/* ---------- price calculator / project description ---------- */
const root = $('calc');
let renderCalc = () => {};
if (root) {
  const rooms = $('rooms'), ops = $('ops'), hint = $('r-hint'), ok = $('r-ok'), bad = $('r-bad');
  const de = C.de, mini = $('mini');
  const room = (r, i) => `<div class="room-row" data-i="${i}">
    <label class="rn">Raum<input data-f="n" value="${esc(r.n)}" maxlength="40" placeholder="z. B. Wohnzimmer" autocomplete="off" aria-label="Name von Raum ${i + 1}"></label>
    <label>Länge m<input data-f="l" type="text" inputmode="decimal" autocomplete="off" value="${esc(r.l)}" placeholder="4,5"></label>
    <label>Breite m<input data-f="b" type="text" inputmode="decimal" autocomplete="off" value="${esc(r.b)}" placeholder="3,5"></label>
    <label>Fenster<input data-f="f" type="text" inputmode="numeric" autocomplete="off" value="${esc(r.f)}" placeholder="0"></label>
    <label>Türen<input data-f="t" type="text" inputmode="numeric" autocomplete="off" value="${esc(r.t)}" placeholder="0"></label>
    <button type="button" class="del" aria-label="Raum ${i + 1} entfernen">×</button></div>`;
  const drawRooms = () => { rooms.innerHTML = st.rooms.map(room).join('') || '<p class="small">Noch kein Raum. Mit „Raum hinzufügen“ beginnen.</p>'; };
  /* typical counts and deducted area, shown live; nothing is sent from here */
  const flatArea = () => { const a = C.parse(st.area); return a >= C.LIMITS.areaMin && a <= C.LIMITS.areaMax ? a : 55; };
  const drawOps = () => {
    ops.innerHTML = C.OPEN.map(x => `<div class="step" data-o="${x.k}"><span>${x.n}<small id="o-e-${x.k}"></small></span>
      <button type="button" data-o="${x.k}" data-d="-1" aria-label="${x.n} weniger">−</button>
      <output id="o-${x.k}" aria-live="polite"></output>
      <button type="button" data-o="${x.k}" data-d="1" aria-label="${x.n} mehr">+</button></div>`).join('');
  };
  const paintOps = () => {
    const t = C.typical(flatArea()), hi = C.HIDX[st.h] ?? 1, given = C.OPEN.some(x => st.op[x.k] !== '');
    let open = 0;
    for (const x of C.OPEN) {
      const blankv = st.op[x.k] === '', n = blankv ? t[x.k] : +st.op[x.k];
      $('o-' + x.k).textContent = n; $('o-e-' + x.k).textContent = blankv ? (given ? 'typisch geschätzt' : 'typisch, wenn Sie nichts angeben') : '';
      $('o-' + x.k).closest('.step').classList.toggle('is-typ', blankv);
      open += n * x.s[hi];
    }
    const sz = C.OPEN.map(x => `${x.one} ca. ${de(x.s[hi], 1)} m²`).join(', ');
    $('op-note').textContent = given ? `Abgezogen werden ca. ${de(Math.round(open))} m² (${sz}).` : 'Ohne Angabe rechnen wir mit einem pauschalen Abzug für Türen, Fenster und verfliesten Flächen.';
    $('op-btn').textContent = given ? 'Zurück auf den pauschalen Abzug' : 'Typische Werte für meine Wohnung übernehmen';
  };
  const drawSizes = () => {
    const rows = [['Raumhöhe', ['ca. 2,6 m', 'ca. 3,2 m', 'ab 3,5 m']], ...C.OPEN.map(x => [x.one, x.s.map(v => de(v, 1))])];
    $('sizes').innerHTML += `<thead><tr><th scope="col"></th><th scope="col">Neubau</th><th scope="col">Altbau</th><th scope="col">Hoher Altbau</th></tr></thead><tbody>${rows.map(r => `<tr><th scope="row">${r[0]}</th>${r[1].map(v => `<td>${v}</td>`).join('')}</tr>`).join('')}</tbody>`;
  };
  const paintInputs = () => {
    for (const g of root.querySelectorAll('.seg')) for (const b of g.children) b.setAttribute('aria-pressed', String(String(st[g.dataset.k]) === b.dataset.v));
    $('m-flat').hidden = $('m-open').hidden = st.mode !== 'flat'; $('m-rooms').hidden = st.mode !== 'rooms';
    paintOps();
    { const room = $('measure').querySelector('svg.room'); if (room) room.toggleAttribute('hidden', st.mode === 'flat'); $('measure').querySelector('.m-body').classList.toggle('solo', st.mode === 'flat'); }
    $('c-area').value = st.area; $('c-ceil').checked = st.ceil; $('c-wp').checked = st.wp;
  };
  const mark = (el, on) => { if (!el) return; if (on) el.setAttribute('aria-invalid', 'true'); else el.removeAttribute('aria-invalid'); };
  const example = () => {
    const ex = C.compute({ ...C.defaults(), area: '55' }), box = $('c-ex');
    box.innerHTML = (PRICED ? `Zum Vergleich ein Beispiel, nicht Ihre Eingabe: 55 m² Altbau, Wände und Decken, kleine Löcher und Risse – ${C.eur(ex.range[0])} – ${C.eur(ex.range[1])} (Beispielpreise). `
                            : 'Zum Ausprobieren: 55 m² Altbau, Wände und Decken, kleine Löcher und Risse. ') + '<button type="button" class="linkbtn" id="ex-take">55 m² einsetzen</button>';
    box.hidden = false;
  };
  renderCalc = () => {
    const res = result();
    // field errors
    const errs = res.errors || [];
    mark($('c-area'), errs.some(e => e.field === 'area'));
    rooms.querySelectorAll('input').forEach(i => { const row = i.closest('.room-row'); mark(i, !!row && errs.some(e => e.field === `rooms.${row.dataset.i}.${i.dataset.f}`)); });
    $('c-area-err').textContent = errs.map(e => e.msg).join(' ');
    const live = $('live'), exb = $('c-ex');
    hint.hidden = ok.hidden = bad.hidden = true; exb.hidden = true; live.textContent = '';
    if (!res.ok) {
      // clear everything that could carry an old result
      for (const id of ['r-price', 'r-area', 'r-days', 'r-bars', 'r-sum']) { const el = $(id); if (el) el.textContent = el.id === 'r-area' || el.id === 'r-days' ? '–' : ''; }
      if (res.empty) { hint.hidden = false; if (st.mode === 'flat') example(); }
      else { bad.textContent = 'Mit diesen Angaben ist keine Berechnung möglich. ' + errs[0].msg; bad.hidden = false; }
      if (attached) detach();
      mini.hidden = true;
      renderForm(); return;
    }
    // an attachment only stays valid for exactly the inputs it was made from
    const fp = C.fingerprint(st), rec = store.get(KA);
    if (attached && !(rec && rec.fp === fp)) detach();
    if (!attached && !declined()) attach();                // goes along with the enquiry unless the visitor removed it for these inputs
    ok.hidden = false;
    $('r-area').textContent = C.m2(res.area);
    if (PRICED) {
      const range = `${C.eur(res.range[0])} – ${C.eur(res.range[1])}`;
      $('r-price').textContent = range;
      const [dl, dh] = res.days; $('r-days').textContent = 'ca. ' + (dl === dh ? `${dl} Arbeitstag${dl > 1 ? 'e' : ''}` : `${dl}–${dh} Arbeitstage`);
      const max = Math.max(...res.bars.map(b => b.r));
      $('r-bars').innerHTML = res.bars.map(b => `<div class="bar"><span>${esc(b.m2 != null && (b.key === 'w' || b.key === 'c') ? `${b.label} · ${C.m2(b.m2)}` : b.label)}</span><i style="width:${Math.max(3, b.r / max * 100)}%"></i><b>${C.eur(b.r)}</b></div>`).join('')
        + `<div class="bar total"><span>Mittelwert</span><i></i><b>${C.eur(res.bars.reduce((a, b) => a + b.r, 0))}</b></div>`;
      live.textContent = `Zwischenstand: ${range} (Beispielpreise)`;
    } else {
      $('r-sum').innerHTML = summary(res).text.split('\n').slice(1).map(l => `<li>${esc(l)}</li>`).join('');
      live.textContent = `Streichfläche ca. ${C.m2(res.area)}`;
    }
    $('r-send').hidden = false; $('r-att').hidden = !attached;
    mini.hidden = false; $('mini-t').textContent = PRICED ? `${C.eur(res.range[0])} – ${C.eur(res.range[1])}` : `ca. ${C.m2(res.area)} Streichfläche`;
    renderForm();
  };
  const update = () => { store.set(KS, st); paintOps(); renderCalc(); };

  root.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const g = b.closest('.seg');
    if (g) { st[g.dataset.k] = b.dataset.v; paintInputs(); update(); return; }
    if (b.dataset.o) {
      const k = b.dataset.o, cur = st.op[k] === '' ? C.typical(flatArea())[k] : +st.op[k];
      st.op[k] = String(Math.max(0, Math.min(C.LIMITS.flatOpenMax, cur + +b.dataset.d))); update(); return;
    }
    if (b.id === 'op-btn') {
      if (C.OPEN.some(x => st.op[x.k] !== '')) st.op = { d: '', w: '', b: '' };
      else { const t = C.typical(flatArea()); st.op = { d: String(t.d), w: String(t.w), b: String(t.b) }; }
      update(); return;
    }
    if (b.classList.contains('del')) { st.rooms.splice(+b.closest('.room-row').dataset.i, 1); drawRooms(); update(); return; }
    if (b.id === 'ex-take') { st = { ...st, mode: 'flat', area: '55' }; paintInputs(); update(); $('c-area').focus({ preventScroll: true }); return; }
    if (b.id === 'c-reset') { st = C.clean(null); detach(); store.del(KD); drawRooms(); paintInputs(); update(); return; }
    if (b.id === 'r-rm') { decline(); renderCalc(); return; }
    if (b.id === 'r-send') {
      store.del(KD); if (!attached && !attach()) return;
      renderCalc();
      const k = $('kontakt'); if (k) { k.scrollIntoView({ behavior: still.matches ? 'auto' : 'smooth' }); if (!matchMedia('(pointer: coarse)').matches) setTimeout(() => $('f-name')?.focus({ preventScroll: true }), 500); }
    }
  });
  rooms.addEventListener('input', e => {
    const row = e.target.closest('.room-row'); if (!row) return;
    st.rooms[+row.dataset.i][e.target.dataset.f] = e.target.value; update();
  });
  $('add-room').addEventListener('click', () => {
    if (st.rooms.length >= C.LIMITS.roomsMax) { $('c-area-err').textContent = `Mehr als ${C.LIMITS.roomsMax} Räume bitte direkt in der Anfrage beschreiben.`; return; }
    st.rooms.push(C.emptyRoom()); drawRooms(); update();
    rooms.lastElementChild?.querySelector('[data-f="l"]')?.focus();
  });
  $('c-area').addEventListener('input', e => { st.area = e.target.value; update(); });
  $('c-ceil').addEventListener('change', e => { st.ceil = e.target.checked; update(); });
  $('c-wp').addEventListener('change', e => { st.wp = e.target.checked; update(); });
  // "Wie messe ich richtig?" stays open on wide screens, folded on phones
  { const md = $('measure'), mq = matchMedia('(min-width: 960px)'); const s = () => { if (mq.matches) md.open = true; }; s(); mq.addEventListener('change', s); }
  // the sticky summary bar on phones steps aside while the full result or the enquiry form is on screen
  if ('IntersectionObserver' in window) {
    const seen = new Set();
    const io = new IntersectionObserver(es => { for (const e of es) { if (e.isIntersecting) seen.add(e.target.id); else seen.delete(e.target.id); } mini.classList.toggle('off', seen.size > 0); }, { rootMargin: '0px 0px -90px 0px' });
    for (const id of ['result', 'kontakt']) { const el = $(id); if (el) io.observe(el); }
  }
  drawRooms(); drawOps(); drawSizes(); paintInputs(); renderCalc();
  { const cr = $('c-rest'); if (cr && matchMedia('(max-width: 759px)').matches) cr.open = false; }   // optional details start closed on a phone
} else { renderForm(); }

/* ---------- private example path (presentation page only) ---------- */
if (EXAMPLE) {
  const bar = document.createElement('div');
  bar.className = 'ex-bar'; bar.setAttribute('role', 'note');
  bar.innerHTML = '<span>Beispielanfrage · erfundene Angaben, nichts wird gespeichert oder gesendet.</span><button type="button" class="linkbtn" id="ex-end">Beispiel beenden</button>';
  document.body.prepend(bar);
  $('ex-end').addEventListener('click', () => { location.assign(location.pathname); });
  if (form) {
    $('f-name').value = 'Beispiel-Anfrage (erfunden)';
    $('f-kontakt').value = 'Beispiel: hier stünde eine Telefonnummer oder E-Mail';
    $('f-bezirk').value = '1160'; $('f-zeit').value = 'In den nächsten 4 Wochen';
    $('f-text').value = 'Beispiel: 3-Zimmer-Altbau in Ottakring, Wände und Decken weiß. Erfundene Angaben für die Vorschau.';
  }
}

/* ---------- project photos: before/after toggle on phones (both versions are visible without JavaScript) ---------- */
for (const w of document.querySelectorAll('[data-ba]')) {
  const ctl = w.querySelector('.ba-ctl'); if (!ctl) continue;
  ctl.hidden = false;
  ctl.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    w.dataset.view = b.dataset.v;
    for (const x of ctl.querySelectorAll('button')) x.setAttribute('aria-pressed', String(x === b));
  });
}

/* ---------- hero: click to replay the CSS painting ---------- */
{
  const w = document.getElementById('paintwall');
  if (w) w.addEventListener('click', () => { w.classList.remove('go'); void w.getBoundingClientRect(); w.classList.add('go'); });
}

/* ---------- light / dark switch: the page gets painted over ---------- */
{
  const html = document.documentElement, KEY = 'werner-theme';
  const btns = document.querySelectorAll('.theme-btn');
  const cur = () => html.dataset.wtheme === 'dark' ? 'dark' : 'light';
  const label = () => {
    const d = cur() === 'dark';
    for (const b of btns) { b.setAttribute('aria-pressed', String(d)); b.setAttribute('aria-label', d ? 'Helles Design einschalten' : 'Dunkles Design einschalten'); b.title = d ? 'Hell streichen' : 'Dunkel streichen'; }
  };
  /* The host page (e.g. a preview frame) may set its own inline color-scheme on <html>; an explicit choice is
     therefore stored in data-wtheme + data-wset, and the stylesheet forces color-scheme from it. */
  const apply = t => { html.dataset.wtheme = t; html.dataset.wset = '1'; try { localStorage.setItem(KEY, JSON.stringify(t)); localStorage.setItem(KEY + '-until', String(wNextFlip(Date.now()))); } catch (e) {} label(); };
  /* default: follow the sun at the visitor's own clock (light from sunrise to sunset in Vienna); a manual choice holds until the next sunrise or sunset */
  const auto = () => (window.wDayAt && !window.wDayAt(Date.now())) ? 'dark' : 'light';
  const follow = () => {
    if (html.dataset.wset) {
      let u = 0; try { u = +localStorage.getItem(KEY + '-until') || 0; } catch (e) {}
      if (!u || Date.now() < u) return;
      delete html.dataset.wset; try { localStorage.removeItem(KEY); localStorage.removeItem(KEY + '-until'); } catch (e) {}
    }
    const t = auto(); if (html.dataset.wtheme !== t) html.dataset.wtheme = t; label();
  };
  follow(); addEventListener('load', follow); setInterval(follow, 30000); document.addEventListener('visibilitychange', () => { if (!document.hidden) follow(); });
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
}


/* ---------- before / during / after: dots follow the swipe ---------- */
for (const box of document.querySelectorAll('.pps')) {
  const dots = box.nextElementSibling && box.nextElementSibling.classList.contains('pps-dots') ? [...box.nextElementSibling.children] : [], cards = [...box.children];
  if (!dots.length || cards.length < 2) continue;
  const mark = () => {
    const step = cards[1].offsetLeft - cards[0].offsetLeft, end = box.scrollLeft + box.clientWidth >= box.scrollWidth - 2;
    const i = end ? cards.length - 1 : Math.max(0, Math.min(cards.length - 1, Math.round(box.scrollLeft / (step || 1))));
    dots.forEach((d, k) => d.classList.toggle('on', k === i));
  };
  box.addEventListener('scroll', () => requestAnimationFrame(mark), { passive: true });
  addEventListener('resize', mark); mark();
}
