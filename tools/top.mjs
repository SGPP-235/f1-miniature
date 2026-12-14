import { chromium } from 'playwright-core';
import fs from 'fs';
// usage: node top.mjs <outdir> <half> mode args...   mode: track <step>  |  pts "x,z;x,z"  | persp <az> <el> track <step>
const [out,half,...rest]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const b = await chromium.launch({ executablePath:'/usr/bin/google-chrome', args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport:{width:1100,height:1100} });
p.on('pageerror',e=>console.log('[err]',e.message));
const types={html:'text/html',js:'text/javascript',jpg:'image/jpeg',png:'image/png',svg:'image/svg+xml',json:'application/json',webp:'image/webp'};
await p.route('**/*',r=>{ const u=new URL(r.request().url()); let f;
  if(u.hostname==='cdn.jsdelivr.net') f='node_modules/three/'+u.pathname.replace(/^\/npm\/three@[^/]+\//,'');
  else if(u.hostname==='local.test') f='.'+u.pathname; else return r.abort();
  if(!fs.existsSync(f)) return r.fulfill({status:404,body:''});
  r.fulfill({path:f,contentType:types[f.split('.').pop()]||'application/octet-stream'}); });
await p.goto('http://local.test/'+(process.env.PAGE||'index.html')+(process.env.H?'#'+process.env.H:''));
await p.waitForTimeout(+(process.env.W||9000));
let ang='null', r=rest.slice();
if(r[0]==='persp'){ ang=`[${r[1]},${r[2]}]`; r=r.slice(3); }
let pts=[];
if(r[0]==='track'){ const st=+r[1]; pts=await p.evaluate(`(()=>{const d=__trk(),o=[];for(let i=0;i<d.N;i+=${st})o.push([d.X[i],d.Z[i],i]);return o})()`); }
else if(r[0]==='samples'){ pts=await p.evaluate(`(()=>{const d=__trk();return [${r[1]}].map(i=>[d.X[i],d.Z[i],i])})()`); }
else if(r[0]==='expr'){ pts=await p.evaluate(r[1]); } else pts=r[1].split(';').map((q,k)=>[...q.split(',').map(Number),k]);
for(const [x,z,i] of pts){ const u=await p.evaluate(`__top(${x},${z},${half},${ang})`); fs.writeFileSync(`${out}/${String(i).padStart(4,'0')}.jpg`,Buffer.from(u.split(',')[1],'base64')); console.log(i); }
await b.close();
