import { chromium } from 'playwright-core';
import fs from 'fs';
// usage: node sweep.mjs <outdir> <from> <to> <step> [bk] [up] [fov] [lat]
const [out,from,to,step,bk='62',up='40',fov='36',lat='0']=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const b = await chromium.launch({ executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport:{width:960,height:540} });
p.on('pageerror',e=>console.log('[err]',e.message));
const types={html:'text/html',js:'text/javascript',jpg:'image/jpeg',png:'image/png',svg:'image/svg+xml',json:'application/json',webp:'image/webp'};
await p.route('**/*',r=>{ const u=new URL(r.request().url()); let f;
  if(u.hostname==='cdn.jsdelivr.net') f='node_modules/three/'+u.pathname.replace(/^\/npm\/three@[^/]+\//,'');
  else if(u.hostname==='local.test') f='.'+u.pathname; else return r.abort();
  if(!fs.existsSync(f)) return r.fulfill({status:404,body:''});
  r.fulfill({path:f,contentType:types[f.split('.').pop()]||'application/octet-stream'}); });
await p.goto('http://local.test/index.html'+(process.env.H?'#'+process.env.H:''));
await p.waitForTimeout(7000);
await p.keyboard.press('m'); await p.waitForTimeout(800);
await p.addStyleTag({content:'#hud,.lbl,#tower,#bar,#mini,#info,header,nav,.panel{display:none!important}'});
for(let i=+from;i<+to;i+=+step){
  await p.evaluate(`(()=>{const d=__trk(),i=${i},o=${lat};window.__camT=__RP.cars[0].car.position.clone().set(d.X[i]+d.rx(i)*o,d.Y[i],d.Z[i]+d.rz(i)*o);window.__camO=[-d.TX[i]*${bk},${up},-d.TZ[i]*${bk},${fov}];return 1})()`);
  await p.waitForTimeout(600);
  await p.screenshot({path:`${out}/${String(i).padStart(4,'0')}.png`,timeout:120000});
  console.log(i);
}
await b.close();
