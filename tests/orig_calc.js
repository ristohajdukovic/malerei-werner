// Verbatim port of the calculator in the supplied site.js (flat + rooms), used only to report before/after numbers.
const R = { wall:[8,12], ceil:[9.5,14], col:{w:1,l:1.1,s:1.3}, cond:[[0,0],[1,2.5],[3,6]], furn:[.8,1.6], wp:[4,9], base:[60,120], min:[250,350] };
const bulk = a => a>200?.88 : a>120?.94 : a<40?1.15 : 1;
const EX = [{k:'door',p:[140,260]},{k:'kast',p:[180,350]},{k:'win',p:[70,140]},{k:'heat',p:[60,130]}];
const num = v => { const x = parseFloat(String(v).replace(',', '.')); return isFinite(x) && x > 0 ? x : 0; };
const eur = x => Math.round(x/10)*10;
module.exports = function orig(st){
  const H = num(st.h) || 2.6; let wall=0, ceil=0;
  if (st.mode==='flat'){ const A=num(st.area); wall=A*H*.85; ceil=A*.9; }
  else for (const r of st.rooms){ const l=num(r.l), b=num(r.b); wall+=Math.max(0,2*(l+b)*H-num(r.f)*1.6-num(r.t)*1.9); ceil+=l*b; }
  if(!st.ceil) ceil=0;
  const area=wall+ceil, k=bulk(area)*(H>=3.4?1.1:1), cf=R.col[st.col]||1, cd=R.cond[+st.cond]||R.cond[0];
  const part=i=>{const w=wall*R.wall[i]*cf*k,c=ceil*R.ceil[i]*k,prep=wall*cd[i]+(st.wp?wall*R.wp[i]:0),cover=(st.furn==='1'?area*R.furn[i]:0)+R.base[i],lack=EX.reduce((a,x)=>a+(st.ex?.[x.k]||0)*x.p[i],0);return Math.max(R.min[i],w+c+prep+cover+lack)};
  return { area, lo: eur(part(0)), hi: eur(part(1)) };
};
