import { chromium } from 'playwright-core';
import fs from 'fs';
// usage: node race.mjs <outdir> <t1,t2,...> [keys]   실제 추적 시점으로 경기 시각 t에서 촬영
const [out,ts,keys='']=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const b = await chromium.launch({ executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport:{width:1280,height:720} });
p.on('pageerror',e=>console.log('[err]',e.message));
const types={html:'text/html',js:'text/javascript',jpg:'image/jpeg',png:'image/png',svg:'image/svg+xml',json:'application/json',webp:'image/webp'};
await p.route('**/*',r=>{ const u=new URL(r.request().url()); let f;
  if(u.hostname==='cdn.jsdelivr.net') f='node_modules/three/'+u.pathname.replace(/^\/npm\/three@[^/]+\//,'');
  else if(u.hostname==='local.test') f='.'+u.pathname; else return r.abort();
  if(!fs.existsSync(f)) return r.fulfill({status:404,body:''});
  r.fulfill({path:f,contentType:types[f.split('.').pop()]||'application/octet-stream'}); });
await p.goto('http://local.test/'+(process.env.PAGE||'index.html')+(process.env.H?'#'+process.env.H:''));
await p.waitForTimeout(+(process.env.W||9000));
for(const k of keys.split('').filter(Boolean)){ await p.keyboard.press(k); await p.waitForTimeout(500); }
for(const t of ts.split(',')){ await p.evaluate(`(()=>{__RP.playing=false;__RP.t=${t};window.__snapN=3;return 1})()`); await p.waitForTimeout(25000);
  await p.screenshot({path:`${out}/t${String(t).padStart(5,'0')}.png`,timeout:120000}); console.log(t); }
await b.close();
