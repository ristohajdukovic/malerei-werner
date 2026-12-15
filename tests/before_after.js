const C = require('../_build/calc_core.js'), orig = require('./orig_calc.js');
const b = { mode:'flat', area:'55', h:'3.2', col:'w', cond:'1', furn:'0', ceil:true, wp:false, ex:{} };
const rows = [['55 m² Altbau 3,2 m (Standard)', b], ['64 m², 2,6 m, bewohnt', {...b,area:'64',h:'2.6',furn:'1'}], ['65 m², 2,6 m, bewohnt', {...b,area:'65',h:'2.6',furn:'1'}], ['71 m² Altbau', {...b,area:'71'}], ['30 m² Altbau', {...b,area:'30'}], ['100 m² Altbau', {...b,area:'100'}], ['150 m² Neubau 2,6 m', {...b,area:'150',h:'2.6'}], ['300 m² Altbau', {...b,area:'300'}]];
console.log('| Fall | vorher (Original) | nachher (neu) | Änderung Mitte |\n|---|---|---|---|');
for (const [n, s] of rows) { const o = orig(s), r = C.compute(s); const mo = (o.lo+o.hi)/2, mn = (r.range[0]+r.range[1])/2;
  console.log(`| ${n} | ${o.lo}–${o.hi} € (${o.area.toFixed(0)} m² gestrichen) | ${r.range[0]}–${r.range[1]} € | ${((mn/mo-1)*100).toFixed(1)} % |`); }
