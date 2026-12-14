import { chromium } from 'playwright-core';
import fs from 'fs';
const svg=fs.readFileSync('/tmp/bh/Bahrain_International_Circuit--Grand_Prix_Layout.svg','utf8');
const b = await chromium.launch({ executablePath:'/usr/bin/google-chrome', args:['--no-sandbox'] });
const p = await b.newPage({ viewport:{width:1300,height:920} });
await p.setContent('<html><body style="margin:0;background:#fff">'+svg.replace(/<\?xml[^>]*\?>/,'')+'</body></html>');
const out=await p.evaluate(()=>{ const r={}; const root=document.querySelector('svg'); const inv=root.getScreenCTM().inverse();
  for(const el of document.querySelectorAll('#layer1 > path')){ const L=el.getTotalLength(), n=Math.max(2,Math.ceil(L/1.5)), m=el.getScreenCTM(), pts=[];
    for(let k=0;k<=n;k++){ const q=el.getPointAtLength(L*k/n); const s=new DOMPoint(q.x,q.y).matrixTransform(m); pts.push([+s.x.toFixed(2),+s.y.toFixed(2)]); }
    r[el.id]={len:L,style:el.getAttribute('style'),pts}; } return r; });
fs.writeFileSync('work/svgpaths.json',JSON.stringify(out));
for(const k in out) console.log(k,out[k].len.toFixed(0),out[k].pts.length,out[k].style.slice(0,120));
await p.screenshot({path:'work/svg.png'});
await b.close();
