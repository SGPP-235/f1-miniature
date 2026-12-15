import { chromium } from 'playwright-core';
import fs from 'fs';
// usage: node tools/view.mjs <outdir> name:px,py,pz,tx,ty,tz[,fov] ... | top:name:cx,cz,half | eval:<js>   검사용 직접 렌더(후처리 없음)
const [out,...views]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const b = await chromium.launch({ executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport:{width:+(process.env.VW||1280),height:+(process.env.VH||800)} });
p.on('pageerror',e=>console.log('[err]',e.message));
p.on('console',m=>{ if(m.type()==='error'||(process.env.LOG&&m.type()!=='warning')) console.log('[c]',m.text().slice(0,400)); });
const types={html:'text/html',js:'text/javascript',jpg:'image/jpeg',png:'image/png',svg:'image/svg+xml',json:'application/json',webp:'image/webp'};
await p.route('**/*',r=>{ const u=new URL(r.request().url()); let f;
  if(u.hostname==='cdn.jsdelivr.net') f='node_modules/three/'+u.pathname.replace(/^\/npm\/three@[^/]+\//,'');
  else if(u.hostname==='local.test') f='.'+u.pathname; else return r.abort();
  if(!fs.existsSync(f)) return r.fulfill({status:404,body:''});
  r.fulfill({path:f,contentType:types[f.split('.').pop()]||'application/octet-stream'}); });
await p.goto('http://local.test/'+(process.env.PAGE||'index.html')+(process.env.H?'#'+process.env.H:''));
await p.waitForFunction('window.__trk&&window.__trk()&&document.getElementById("load").style.display==="none"',null,{timeout:180000});
await p.waitForTimeout(+(process.env.W||6000));
for(const v of views){
  if(v.startsWith('eval:')){ console.log(JSON.stringify(await p.evaluate(v.slice(5)))); continue; }
  let u, name;
  if(v.startsWith('data:')){ const k=v.indexOf(':',5); name=v.slice(5,k); u=await p.evaluate(v.slice(k+1)); fs.writeFileSync(`${out}/${name}.jpg`,Buffer.from(u.split(',')[1],'base64')); console.log(name); continue; }
  if(v.startsWith('top:')){ const [,nm,a]=v.split(':'); name=nm; u=await p.evaluate(`__top(${a})`); }
  else { const k=v.indexOf(':'); name=v.slice(0,k); u=await p.evaluate(`__persp(${v.slice(k+1)})`); }
  fs.writeFileSync(`${out}/${name}.jpg`,Buffer.from(u.split(',')[1],'base64')); console.log(name);
}
await b.close();
