import { chromium } from 'playwright-core';
import fs from 'fs';
const b = await chromium.launch({ executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport:{width:1280,height:720} });
p.on('console',m=>{ if(m.type()==='error'||m.type()==='warning') console.log('[c]',m.text().slice(0,300)); });
p.on('pageerror',e=>console.log('[err]',e.message));
const types={html:'text/html',js:'text/javascript',hdr:'application/octet-stream',jpg:'image/jpeg',png:'image/png',svg:'image/svg+xml',json:'application/json',webp:'image/webp'};
await p.route('**/*',r=>{ const u=new URL(r.request().url()); let f;
  if(u.hostname==='cdn.jsdelivr.net') f='node_modules/three/'+u.pathname.replace(/^\/npm\/three@[^/]+\//,'');
  else if(u.hostname==='local.test') f='.'+u.pathname; else return r.abort();
  if(!fs.existsSync(f)) return r.fulfill({status:404,body:''});
  r.fulfill({path:f,contentType:types[f.split('.').pop()]||'application/octet-stream'}); });
await p.goto('http://local.test/'+(process.env.PAGE||'index.html')+(process.env.H?'#'+process.env.H:''));
await p.waitForTimeout(7000);
let n=0;
for (const a of process.argv.slice(2)){
  const [k,ms]=a.split(':');
  if(k==='shot'){ await p.screenshot({path:`s${n++}.png`,timeout:120000}); }
  else if(k==='eval'){ console.log(await p.evaluate(a.slice(5))); }
  else if(k==='wait'){ await p.waitForTimeout(+ms); }
  else if(k==='press'){ await p.keyboard.press(ms); await p.waitForTimeout(1500); }
  else { await p.keyboard.down(k); await p.waitForTimeout(+ms); await p.keyboard.up(k); }
}
await b.close();
