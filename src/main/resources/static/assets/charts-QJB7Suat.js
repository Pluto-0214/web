const v=["#2b6be8","#7fd9ee","#ff8a3d","#dce867","#ff9ec4","#9db8d8"];function b(e){return String(e??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")}function w(e,o=220,h=24){const p=(o-h)/2-6,d=o/2,a=o/2,x=e.reduce((s,n)=>s+n.value,0)||1,c=2*Math.PI*p;let y=0,r="";return e.forEach((s,n)=>{const l=s.value/x,i=l*c;r+=`<circle cx="${d}" cy="${a}" r="${p}" fill="none" stroke="${v[n%v.length]}"
      stroke-width="${h}" stroke-dasharray="${i.toFixed(2)} ${(c-i).toFixed(2)}"
      stroke-dashoffset="${(-y*c).toFixed(2)}" transform="rotate(-90 ${d} ${a})"/>`,y+=l}),`<svg viewBox="0 0 ${o} ${o}" width="${o}" height="${o}">
    <circle cx="${d}" cy="${a}" r="${p}" fill="none" stroke="#eef5fd" stroke-width="${h}"/>
    ${r}
    <text x="${d}" y="${a-2}" text-anchor="middle" font-size="30" font-weight="800" fill="#14345f">${x}</text>
    <text x="${d}" y="${a+20}" text-anchor="middle" font-size="11" fill="#8aa3c4" letter-spacing="2">STUDENTS</text>
  </svg>`}function k(e){const r=Math.max(...e.map($=>$.value),1)*1.18,s=294/e.length,n=Math.min(34,s*.52);let l="";[0,.25,.5,.75,1].forEach($=>{const f=170-154*$;l+=`<line x1="34" y1="${f}" x2="332" y2="${f}" stroke="#e8f1fb" stroke-dasharray="3 5"/>
      <text x="26" y="${f+3.5}" text-anchor="end" font-size="9.5" fill="#a9bcd4">${Math.round(r*$)}</text>`});let i="";return e.forEach(($,f)=>{const u=Math.max(2,154*($.value/r)),g=34+s*f+(s-n)/2,t=170-u;i+=`<rect x="${g}" y="${t}" width="${n}" height="${u}" rx="7" fill="url(#barGrad)"/>
      <text x="${g+n/2}" y="${t-6}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1b52c4">${$.value}</text>
      <text x="${g+n/2}" y="190" text-anchor="middle" font-size="10" fill="#8aa3c4">${b($.name)}</text>`}),`<svg viewBox="0 0 340 200">
    <defs><linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#6ea3ff"/><stop offset="100%" stop-color="#2b6be8"/>
    </linearGradient></defs>${l}${i}</svg>`}function H(e){const s=Math.max(...e.map(t=>t.value),1)*1.35,n=Math.max(e.length,1),l=n>1?292/(n-1):0,i=e.map((t,m)=>({x:34+l*m,y:162-144*(t.value/s),d:t}));let $="";[0,.5,1].forEach(t=>{const m=162-144*t;$+=`<line x1="34" y1="${m}" x2="326" y2="${m}" stroke="#e8f1fb" stroke-dasharray="3 5"/>`});const f=i.map((t,m)=>`${m===0?"M":"L"}${t.x} ${t.y}`).join(" "),u=`${f} L${i[n-1].x} 162 L${i[0].x} 162 Z`;let g="";return i.forEach(t=>{g+=`<circle cx="${t.x}" cy="${t.y}" r="3.6" fill="#fff" stroke="#2b6be8" stroke-width="2.2"/>
      <text x="${t.x}" y="${t.y-11}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1b52c4">${t.d.value}</text>
      <text x="${t.x}" y="181" text-anchor="middle" font-size="9.5" fill="#8aa3c4">${b(t.d.name)}</text>`}),`<svg viewBox="0 0 340 190">
    <defs><linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2b6be8" stop-opacity=".28"/>
      <stop offset="100%" stop-color="#2b6be8" stop-opacity="0"/>
    </linearGradient></defs>
    ${$}
    <path d="${u}" fill="url(#areaGrad)"/>
    <path d="${f}" fill="none" stroke="#2b6be8" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    ${g}</svg>`}function L(e){const a=Math.max(80,e.length*30+14),x=Math.max(...e.map(r=>r.value),1),c=202;let y="";return e.forEach((r,s)=>{const n=10+s*30,l=Math.max(4,c*(r.value/x)),i=s%2===0?"#2b6be8":"#7fd9ee";y+=`<text x="86" y="${n+13}" text-anchor="end" font-size="10.5" fill="#4a6b96">${b(r.name)}</text>
      <rect x="96" y="${n+3}" width="${c}" height="13" rx="7" fill="#f0f6fd"/>
      <rect x="96" y="${n+3}" width="${l.toFixed(1)}" height="13" rx="7" fill="${i}"/>
      <text x="${96+l+8}" y="${n+13.5}" font-size="10.5" font-weight="700" fill="#1b52c4">${r.value}</text>`}),`<svg viewBox="0 0 340 ${a}">${y}</svg>`}function W(e,o="#2b6be8"){const a=2*Math.PI*51,x=Math.max(0,Math.min(100,e)),c=a*x/100;return`<svg viewBox="0 0 116 116" width="116" height="116">
    <circle cx="${116/2}" cy="${116/2}" r="51" fill="none" stroke="#edf4fc" stroke-width="10"/>
    <circle cx="${116/2}" cy="${116/2}" r="51" fill="none" stroke="${o}" stroke-width="10"
      stroke-linecap="round" stroke-dasharray="${c.toFixed(1)} ${(a-c).toFixed(1)}"
      transform="rotate(-90 ${116/2} ${116/2})"/></svg>`}export{v as C,w as d,L as h,H as l,W as r,k as v};
