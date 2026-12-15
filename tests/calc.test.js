// node tests/calc.test.js  – pure calculation checks (no browser)
const C = require('../_build/calc_core.js'), assert = require('assert');
let n = 0; const ok = (c, m) => { n++; assert.ok(c, m); };
const base = () => ({ ...C.defaults(), area: '55' });
const combos = [];
for (const h of ['2.6', '3.2', '3.6']) for (const col of ['w', 's']) for (const cond of ['0', '2']) for (const furn of ['0', '1']) for (const ceil of [true, false]) for (const wp of [false, true])
  combos.push({ h, col, cond, furn, ceil, wp });
combos.push({ h: '3.2', col: 'w', cond: '1', furn: '0', ceil: true, wp: false, ex: { door: 3, kast: 2, win: 1, heat: 4 } });

/* 1. every whole apartment area 5..500 m², all option combinations */
let checked = 0;
for (const c of combos) {
  let prev = null;
  for (let a = 5; a <= 500; a++) {
    const r = C.compute({ ...base(), ...c, area: String(a) });
    ok(r.ok, `area ${a} valid`);
    ok(Number.isFinite(r.range[0]) && Number.isFinite(r.range[1]) && Number.isFinite(r.mid), `finite at ${a}`);
    ok(r.range[0] <= r.range[1], `low<=high at ${a}`);
    if (prev) { ok(r.range[0] >= prev.range[0] && r.range[1] >= prev.range[1], `nondecreasing ${a} ${JSON.stringify(c)}`); }
    const sum = r.bars.reduce((s, b) => s + b.r, 0);
    ok(sum === C.round10(r.mid), `bars ${sum} = midpoint ${r.mid} at ${a}`);
    ok(Math.abs(sum - r.mid) <= 5, 'bars within rounding of midpoint');
    ok(r.days[0] >= 1 && r.days[0] <= r.days[1], 'days sane');
    prev = r; checked++;
  }
}
console.log(`ok  1 whole areas 5-500 m² × ${combos.length} option sets (${checked} estimates)`);

/* 2. around 40 / 120 / 200 m² of PAINTED surface – fine steps, continuous and nondecreasing */
for (const target of [40, 120, 200]) {
  const per = 3.2 * .85 + .9;                    // painted m² per m² of floor (flat mode, Altbau)
  let prev = null, maxJump = 0;
  for (let i = -400; i <= 400; i++) {            // painted target-20 .. target+20 in 0.05 m² steps
    const a = (target + i * .05) / per;
    const r = C.compute({ ...base(), area: a.toFixed(3) });
    if (a < 5) continue;                         // below validity (only for the 40 case)
    ok(r.ok, 'valid');
    if (prev) { ok(r.range[1] >= prev.range[1] && r.range[0] >= prev.range[0], `nondecreasing at painted ${r.area.toFixed(2)}`); maxJump = Math.max(maxJump, r.range[1] - prev.range[1]); }
    prev = r;
  }
  console.log(`ok  2 painted ${target} m²: no jump larger than ${maxJump} € per 0.05 m²`);
  ok(maxJump <= 10, 'no cliff at tier edge');
}
// continuous exact tier maths: the discount applies only to surface inside the tier
const F = a => C.surfaceFactor(a) * a;
ok(Math.abs(F(120) - 120) < 1e-9 && Math.abs(F(200) - (120 + 80 * .94)) < 1e-9 && Math.abs(F(250) - (120 + 80 * .94 + 50 * .88)) < 1e-9, 'marginal tiers');
ok(F(201) - F(200) > 0 && F(121) - F(120) > 0, 'positive incremental price');
console.log('ok  2b marginal tier arithmetic');

/* 3. the 64/65 m² case from the audit */
const mk = a => C.compute({ ...base(), area: String(a), h: '2.6', col: 'w', cond: '1', furn: '1', ceil: true, wp: false });
const r64 = mk(64), r65 = mk(65);
ok(r65.range[0] >= r64.range[0] && r65.range[1] >= r64.range[1], '65 m² >= 64 m²');
console.log(`ok  3 64 m² ${r64.range.join('–')} €, 65 m² ${r65.range.join('–')} € (before: 1940–3150 / 1870–3040)`);

/* 4. rooms mode: bigger room is never cheaper */
let p = null;
for (let s = 2; s <= 30; s += .5) {
  const r = C.compute({ ...base(), mode: 'rooms', rooms: [{ n: 'X', l: String(s), b: String(Math.min(30, s * .8 + 1)), f: '1', t: '1' }] });
  ok(r.ok, `room ${s}`); if (p) ok(r.range[1] >= p.range[1] && r.range[0] >= p.range[0], `rooms monotone at ${s}`); p = r;
}
console.log('ok  4 rooms mode: growing a room never lowers either end');

/* 5. input validation */
const bad = (area, why) => { const r = C.compute({ ...base(), area }); ok(!r.ok && !r.errors.length === !!r.empty, why); return r; };
ok(C.compute({ ...base(), area: '' }).empty, 'empty area -> empty (no price)');
for (const [a, w] of [['-5', 'negative'], ['0', 'zero'], ['4', 'below min'], ['501', 'above max'], ['1e9', 'extreme'], ['1e3', 'exp'], ['abc', 'text'], ['5 m', 'unit'], ['1,2,3', 'two separators'], ['--5', 'double sign'], ['Infinity', 'infinity'], ['NaN', 'nan']]) {
  const r = C.compute({ ...base(), area: a }); ok(!r.ok && r.errors.length === 1, `${w}: "${a}" rejected`);
}
ok(C.compute({ ...base(), area: '55,5' }).ok && C.compute({ ...base(), area: '55.5' }).ok, 'comma and point decimals');
ok(C.compute({ ...base(), area: '55,5' }).range[0] === C.compute({ ...base(), area: '55.5' }).range[0], 'same value for comma and point');
ok(C.compute({ ...base(), area: ' 60 ' }).ok, 'whitespace ok');
const rm = (r) => C.compute({ ...base(), mode: 'rooms', rooms: [r] });
ok(rm({ n: '', l: '4,5', b: '3,5', f: '', t: '' }).ok, 'rooms: comma decimals, blank openings = 0');
for (const r of [{ l: '0', b: '3' }, { l: '-4', b: '3' }, { l: '4', b: '' }, { l: '31', b: '3' }, { l: '4', b: '3', f: '-1' }, { l: '4', b: '3', f: '2.5' }, { l: '4', b: '3', t: '99' }, { l: 'x', b: '3' }, { l: '4', b: '3e2' }])
  ok(!rm({ n: '', f: '', t: '', ...r }).ok, `room rejected ${JSON.stringify(r)}`);
ok(!rm({ l: '2', b: '1', f: '20', t: '20' }).ok, 'openings bigger than walls rejected');
ok(C.compute({ ...base(), mode: 'rooms', rooms: [] }).empty, 'deleting all rooms -> empty');
ok(C.compute({ ...base(), mode: 'rooms', rooms: [C.emptyRoom()] }).empty, 'untouched blank room -> empty, example rooms are not silently used');
const ex = C.compute({ ...base(), area: '', ex: { door: 2, kast: 0, win: 0, heat: 0 } });
ok(ex.ok && ex.extrasOnly && ex.range[0] >= 250, 'extras-only job is priced with minimum charge');
ok(C.compute({ ...base(), mode: 'rooms', rooms: [], ex: { door: 1 } }).extrasOnly, 'extras-only in rooms mode');
ok(!C.compute({ ...base(), mode: 'rooms', rooms: [{ l: '40', b: '3', f: '', t: '' }, ...Array(29).fill({ l: '30', b: '30', f: '', t: '' })] }).ok, 'too many/too large rejected');
ok(C.compute({ ...base(), area: '55', ex: { door: 999 } }).input.ex.door === 0, 'absurd extra counts are dropped');
ok(C.clean({ area: { a: 1 }, mode: 'x', rooms: 'x', ex: 5 }).mode === 'flat', 'garbage state cleaned');
console.log('ok  5 validation: empty, negative, zero, extreme, malformed, comma decimals, no rooms, extras only');

/* 6. fingerprint = what the attached estimate depends on */
const f0 = C.fingerprint(base());
ok(f0 && f0 === C.fingerprint({ ...base() }), 'stable');
ok(f0 !== C.fingerprint({ ...base(), area: '56' }) && f0 !== C.fingerprint({ ...base(), h: '2.6' }) && f0 !== C.fingerprint({ ...base(), ceil: false }) && f0 !== C.fingerprint({ ...base(), ex: { door: 1 } }), 'changes with inputs');
ok(C.fingerprint({ ...base(), area: '' }) === '' && C.fingerprint({ ...base(), area: 'x' }) === '', 'no fingerprint for invalid input');
ok(C.fingerprint({ ...base(), area: '55', mode: 'rooms', rooms: [{ n: 'a', l: '4', b: '3', f: '', t: '' }] }) !== f0, 'mode matters');
console.log('ok  6 fingerprint invalidates attachments');

/* 7. details-only text never contains an amount, day count or tax statement */
const res = C.compute({ ...base(), area: '71', ex: { door: 2 } });
const sd = C.summarize(res, false), sp = C.summarize(res, true);
const money = /€|EUR|Arbeitstag|USt|MwSt|Euro|\d+\s?–\s?\d+/i;
ok(!money.test(sd.title + sd.line + sd.text), `details-only text has no amounts: ${sd.text}`);
ok(/€/.test(sp.text) && /Beispielwerte/.test(sp.text), 'priced text is labelled as example values');
console.log('ok  7 summaries: no amounts without prices');


/* 8. counted doors, windows and balcony doors (flat mode) */
{
  const flat = (o = {}) => C.compute({ ...base(), area: '60', ...o });
  const none = flat();
  ok(none.openings === null && none.wall === 60 * 3.2 * .85, 'nothing counted -> flat-rate deduction as before');
  for (const h of ['2.6', '3.2', '3.6']) {
    const typ = C.typical(60), idx = C.HIDX[h];
    const full = flat({ h, op: { d: String(typ.d), w: String(typ.w), b: String(typ.b) } }), flatRate = flat({ h });
    ok(full.ok && full.openings && !full.openings.typed.d, `counted openings used at ${h}`);
    ok(Math.abs(full.wall / flatRate.wall - 1) < .06, `typical counts stay within 6 % of the flat rate at ${h}: ${full.wall} vs ${flatRate.wall}`);
    const m2 = typ.d * C.OPEN[0].s[idx] + typ.w * C.OPEN[1].s[idx] + typ.b * C.OPEN[2].s[idx];
    ok(Math.abs(full.openings.m2 - m2) < 1e-9, `deducted area = counts × typical size at ${h}`);
    // more openings -> less wall -> never more expensive; fewer -> never cheaper
    let prev = null;
    for (let d = 0; d <= 30; d++) { const r = flat({ h, op: { d: String(d), w: '', b: '' } }); ok(r.ok, 'valid'); if (prev) ok(r.range[1] <= prev.range[1] && r.range[0] <= prev.range[0] && r.wall <= prev.wall, `more doors never raise the price (${d}, ${h})`); prev = r; }
  }
  const half = flat({ op: { d: '', w: '', b: '0' } });
  ok(half.openings && half.openings.typed.d && half.openings.typed.w && !half.openings.typed.b && half.openings.counts.b === 0, 'blank counts fall back to typical, an explicit 0 stays 0');
  const absurd = flat({ op: { d: '30', w: '30', b: '30' } });
  ok(absurd.ok && absurd.wall >= 60 * 3.2 * .95 * .5 - 1e-9, 'absurd counts never remove more than half of the wall');
  ok(C.clean({ op: { d: '-1', w: '1.5', b: ' 2 ' } }).op.d === '' && C.clean({ op: { d: '-1', w: '1.5', b: ' 2 ' } }).op.w === '' && C.clean({ op: { b: ' 2 ' } }).op.b === '2', 'op values are cleaned');
  ok(C.clean({ op: 'x' }).op.d === '' && C.clean(null).op.w === '', 'garbage op -> not given');
  const f1 = C.fingerprint({ ...base(), op: { d: '4', w: '', b: '' } });
  ok(f1 !== C.fingerprint(base()) && f1 !== C.fingerprint({ ...base(), op: { d: '5', w: '', b: '' } }), 'fingerprint follows counts');
  ok(C.fingerprint({ ...base(), mode: 'rooms', rooms: [{ n: '', l: '4', b: '3', f: '', t: '' }], op: { d: '4', w: '', b: '' } }) === C.fingerprint({ ...base(), mode: 'rooms', rooms: [{ n: '', l: '4', b: '3', f: '', t: '' }] }), 'counts do not matter in room mode');
  const sd = C.summarize(flat({ op: { d: '5', w: '4', b: '1' } }), false).text, sd2 = C.summarize(flat({ op: { d: '1' } }), false).text;
  ok(/Angegeben: 5 Innentüren, 4 Fenster, 1 Balkon-\/Terrassentür/.test(sd) && !/typisch/.test(sd), 'summary lists all counts');
  ok(/1 Innentür\b/.test(sd2) && /übrige typisch geschätzt/.test(sd2) && /nicht gezählt/.test(C.summarize(none, false).text), 'summary: singular, partial, none');
  ok(!money.test(sd + sd2), 'counts add no amounts to the details-only text');
  ok(typeof C.typical(5).d === 'number' && C.typical(5).d >= 2 && C.typical(500).b === 1 && C.typical(30).b === 0, 'typical counts');
  console.log('ok  8 counted doors/windows/balcony doors: deduction, fallbacks, caps, text');
}

console.log(`\nall ${n} assertions passed`);
