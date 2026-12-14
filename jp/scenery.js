/* ───────── 스즈카 주변 풍경 ───────── */
// 박공 지붕(삼각기둥): 폭 1, 높이 1, 길이 1
const GABLE=(()=>{ const g=new THREE.BufferGeometry(), v=[], a=[-0.5,0,-0.5], b=[0.5,0,-0.5], c=[0,1,-0.5], A=[-0.5,0,0.5], Bq=[0.5,0,0.5], C=[0,1,0.5];
  for(const t of [[a,c,b],[A,Bq,C],[a,A,C],[a,C,c],[b,c,C],[b,C,Bq],[a,b,Bq],[a,Bq,A]]) for(const p of t) v.push(...p);
  g.setAttribute('position',new THREE.Float32BufferAttribute(v,3)); g.computeVertexNormals(); g.setAttribute('uv',new THREE.Float32BufferAttribute(new Array(v.length/3*2).fill(0.004),2)); return g; })();
function animMesh(B2,opt){ return B2.mesh(new THREE.MeshStandardMaterial(Object.assign({vertexColors:true,roughness:0.45,metalness:0.25,envMapIntensity:0.9},opt||{}))); }
function suzukaScenery(d,B,R){ const N=d.N, hw=d.T.halfW, X=d.X, Z=d.Z, Y=d.Y, G=d.groundY;
  const outSg=i=>d.K[i]>0?-1:1;
  const EX=[];   // 나무를 두지 않을 구역 [x,z,반경] 또는 다각형
  const exc=(x,z)=>{ for(const e of EX){ if(e.P){ if(inPoly(e.P,x,z)) return true; } else if((e[0]-x)**2+(e[1]-z)**2<e[2]*e[2]) return true; } for(const k of KEEP) if((k[0]-x)**2+(k[1]-z)**2<k[2]*k[2]) return true; return false; };
  const shirts=['#c8102e','#f1f1ee','#1f3f8f','#f2c230','#222','#ff8000','#00594f','#e6e2da','#0c1c3f','#d40000','#5a5f66','#ff87bc'];

  // ── 입체 교차 다리: 위쪽 도로 아래 상판과 거더, 아래쪽 도로 양옆 옹벽, 다리 옆면 현수막
  const BAN=canvasTex(1024,64,(g,w,h)=>{ g.fillStyle='#10306b'; g.fillRect(0,0,w,h); g.fillStyle='#ffffff'; g.font='900 44px system-ui,sans-serif'; g.textAlign='center'; g.textBaseline='middle'; for(let k=0;k<2;k++) g.fillText('SUZUKA CIRCUIT',w*(k+0.5)/2,h/2+2); g.fillStyle='#d8262c'; g.fillRect(0,h-6,w,6); g.fillRect(0,0,w,6); });
  const BANP={p:[],u:[]};
  for(const c of d.cross){ const lo=c.lo, up=c.up; let k0=99,k1=-99;
    for(let k=-16;k<=16;k++){ const i=(up+k+N)%N, j=(i+1)%N, mx=(X[i]+X[j])/2, mz=(Z[i]+Z[j])/2; let dm=1e9, ql=lo; for(let q=-30;q<=30;q++){ const s=(lo+q+N)%N, dd=Math.hypot(X[s]-mx,Z[s]-mz); if(dd<dm){ dm=dd; ql=s; } }
      if(dm>Math.max(d.OL[ql],d.OR[ql])+6.5) continue; k0=Math.min(k0,k); k1=Math.max(k1,k);
      const th=Math.atan2(d.TX[i],d.TZ[i]), yy=(Y[i]+Y[j])/2, W=2*(Math.max(d.OL[i],d.OR[i])+2.0);
      B.box('#bdb9b0',mx,yy-0.85,mz,W,1.6,d.ds+0.3,th); B.box('#a19d95',mx,yy-2.0,mz,W*0.78,0.8,d.ds+0.3,th); }
    for(const sg of [-1,1]){ const i0=(up+k0+N)%N, i1=(up+k1+1+N)%N, o=sg*(Math.max(d.OL[i0],d.OR[i0])+2.06);   // 현수막
      const a=[X[i0]+d.rx(i0)*o,Y[i0]-1.55,Z[i0]+d.rz(i0)*o], b=[X[i1]+d.rx(i1)*o,Y[i1]-1.55,Z[i1]+d.rz(i1)*o], h=1.4, L=Math.hypot(b[0]-a[0],b[2]-a[2]);
      BANP.p.push(...a,...b,a[0],a[1]+h,a[2], ...b,b[0],b[1]+h,b[2],a[0],a[1]+h,a[2]); BANP.u.push(0,0,L/22,0,0,1,L/22,0,L/22,1,0,1); }
    for(const sg of [-1,1]) for(let k=-22;k<22;k++){ const i=(lo+k+N)%N, j=(i+1)%N, L=Math.max(d.OL[i],d.OR[i])+2.7, xm=(X[i]+X[j])/2+d.rx(i)*sg*L, zm=(Z[i]+Z[j])/2+d.rz(i)*sg*L;
      const gt=G(X[i]+d.rx(i)*sg*(L+4),Z[i]+d.rz(i)*sg*(L+4)), y0=Y[i]-0.8, h=gt+0.5-y0; if(h<1.0) continue;
      B.box('#cbc7bc',xm,y0+h/2,zm,0.9,h,d.ds+0.15,Math.atan2(d.TX[i],d.TZ[i])); B.box('#b4b0a6',xm,y0+h+0.12,zm,1.3,0.25,d.ds+0.15,Math.atan2(d.TX[i],d.TZ[i])); } }
  if(BANP.p.length){ const g=new THREE.BufferGeometry(); g.setAttribute('position',new THREE.Float32BufferAttribute(BANP.p,3)); g.setAttribute('uv',new THREE.Float32BufferAttribute(BANP.u,2)); g.computeVertexNormals(); BAN.wrapS=THREE.RepeatWrapping;
    scene.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({map:BAN,side:THREE.DoubleSide,roughness:0.6,polygonOffset:true,polygonOffsetFactor:-2}))); }

  // ── 피트 빌딩(경사를 따라 구간별로), 피트 월, 패독
  const TC=TEAMS.map(t=>t.body);
  for(let k=0;k<12;k++){ const z0=-150+k*27.5, pl=d.place(0,25,50+z0); B.at(pl); TX.garage.at(pl); TX.glass.at(pl);
    B.box('#f2f2ee',-0.4,0.11,0,0.25,0.02,27.6); B.box('#e4e5e6',-2.9,0.1,0,0.7,2.2,27.6); B.box('#2b2f35',-2.9,1.25,0,0.75,0.12,27.6);
    B.box(k%2?'#f2f2ee':'#ffd54a',7,0.11,0,5,0.02,0.25);
    B.box('#eceae4',20,3.6,0,18,12.2,27.6); TX.garage.box(20,1.8,0,18.2,4.5,27.7,13.64,4.5); TX.glass.box(20,8.3,0,18.3,5.4,27.7,8,5.4); B.box('#d9dadc',19,11.9,0,24,0.6,28.2); B.box('#c4c6c9',10.5,11.4,0,2,1.4,27.6);
    const tc=TC[k%TC.length]; for(let q=0;q<6;q++) person(B,6.2+R()*3.6,0.1,(R()-0.5)*20,tc); B.box('#2a2c30',9.6,0.9,6,0.9,1.6,1.4); B.box(tc,9.6,1.9,6,1.0,0.4,1.5);
    for(let q=0;q<4;q++) person(B,-4.2,0.6,(R()-0.5)*26,'#f57c1f');
    B.box('#585a5e',32.5,-0.3,0,7,0.8,27.6);   // 패독 거리
    B.box('#efe9dc',44,1.5,0,15,7.5,20); B.add(GABLE,'#e8e4da',44,5.25,0,0,15.6,2.2,20.6); TX.wall.at(pl).box(44,1.8,0,15.1,4.5,20.1,9,4.5);   // 팀 호스피탈리티
    B.box('#f1f1ee',63,1.6,-4,2.7,3.4,12.5); B.box(tc,63,1.0,3.7,2.6,2.6,2.6); B.box('#17181b',63,-0.2,-4,2.9,0.8,11); for(let q=0;q<4;q++) person(B,30+R()*5,0.12,(R()-0.5)*24,shirts[Math.floor(R()*shirts.length)]);
    { const sx=pl.x+Math.cos(pl.rot)*55, sz=pl.z-Math.sin(pl.rot)*55; SAKURA.push([sx,G(sx,sz)-0.1,sz,R()*6.28,2.6+R()*0.8]); } }
  { const pl=d.place(0,25,50+190); B.at(pl); B.box('#eceae4',22,9,0,14,24,16); TX.glass.at(pl).box(22,20,0,14.2,6,16.2,8,6); B.box('#c8102e',22,24.5,0,14.6,1.2,16.6); B.base.identity(); }   // 관제탑
  { const p=d.T.pit, i0=(d.N+Math.round(p.wallFrom/d.ds))%d.N; d.fence(i0,Math.round((p.wallTo-p.wallFrom)/d.ds),22,1.1,3.6); }
  EX.push({P:[[-6,-200],[96,-200],[96,250],[-6,250]].map(([lx,lz])=>{ const pl=d.place(0,25,50); return [pl.x+lx*Math.cos(pl.rot)+lz*Math.sin(pl.rot),pl.z-lx*Math.sin(pl.rot)+lz*Math.cos(pl.rot)]; })});

  // ── 마샬 포스트와 회수 크레인
  for(let i=0;i<N;i+=45){ const o=d.OR[i]+2.6; if(d.under[i]) continue; if(d.T.pit&&d.along(i)>d.T.pit.from&&d.along(i)<d.T.pit.to) continue; B.base.identity(); const px=X[i]+d.rx(i)*o, pz=Z[i]+d.rz(i)*o, py=G(px,pz);
    person(B,px,py,pz,'#f57c1f'); B.box('#f4f4f0',X[i]+d.rx(i)*(o+1.5),py+1.2,Z[i]+d.rz(i)*(o+1.5),1.6,2.4,1.6); B.box('#1f6fd1',X[i]+d.rx(i)*(o+1.5),py+2.5,Z[i]+d.rz(i)*(o+1.5),1.9,0.2,1.9); }

  // ── 관중석: 메인(지붕), 1~2번(B), S자(D), 던롭(E), 헤어핀(H, I), 130R(G), 카시오 시케인(Q), 마지막 코너(R)
  standArc(d,B,N-24,330,-1,22,R,false,7);
  for(const [ic,len,rows,tent,sg] of [[152,150,16,true,-1],[214,90,12,false,-1],[372,110,12,false,1],[585,90,11,false,1],[892,130,16,true,1],[864,90,12,false,-1],[1592,120,13,false,1],[1722,110,13,true,-1],[1776,100,12,false,-1]])
    standArc(d,B,ic,len,sg,rows,R,tent);
  // ── 잔디 언덕 자유석: 사람들과 파란 돗자리
  for(const [a,b,sg] of [[1170,1290,1],[1290,1420,-1],[430,520,-1],[960,1010,-1],[1540,1580,1],[1640,1700,-1],[300,360,-1],[680,720,-1]])
    for(let i=a;i<b;i+=2){ const k=i%N, lim=sg<0?d.OL[k]:d.OR[k]; for(let r=lim+7;r<lim+30;r+=1.6){ if(R()<0.55) continue; const x=X[k]+d.rx(k)*sg*r+(R()-0.5)*1.5, z=Z[k]+d.rz(k)*sg*r+(R()-0.5)*1.5; if(clearance(d,x,z)<6||exc(x,z)) continue;
      const y=G(x,z); if(R()<0.07){ B.base.identity(); B.box(R()<0.7?'#2f68c9':'#d9d4c4',x,y+0.03,z,2.4+R()*1.5,0.04,1.8+R(),R()*3); }
      CROWD.push([x,y-0.25,z,Math.atan2(-d.rx(k)*sg,-d.rz(k)*sg),Math.floor(R()*12)]); } }

  // ── 모토피아(놀이공원): 메인 스탠드 뒤편
  const o=d.place(0,-125,-60), c0=Math.cos(o.rot), s0=Math.sin(o.rot), W=(lx,lz)=>[o.x+lx*c0+lz*s0,o.z-lx*s0+lz*c0], WG=(lx,lz)=>{ const [x,z]=W(lx,lz); return [x,G(x,z),z]; };
  EX.push({P:[[-5,-300],[440,-300],[440,270],[-5,270]].map(p=>W(...p))});
  B.base.identity();
  // 광장과 길(밝은 포장)
  const pave=(lx,lz,w,l,col)=>{ const [x,y,z]=WG(lx,lz); B.box(col||'#d8d0c0',x,y-0.25,z,w,0.7,l,o.rot); };
  pave(110,-10,190,26); pave(110,-10,26,500); pave(40,120,70,40,'#d2cab9'); pave(200,120,26,250); pave(250,-60,70,20); pave(70,-200,26,150);
  for(let q=0;q<520;q++){ const lx=10+R()*300, lz=-280+R()*520; const [x,y,z]=WG(lx,lz); CROWD.push([x,y+0.05,z,R()*6.28,Math.floor(R()*12)]); }
  // 매점과 파라솔
  for(let q=0;q<28;q++){ const lx=20+R()*270, lz=-250+R()*480, [x,y,z]=WG(lx,lz), ry=o.rot+(R()<0.5?0:Math.PI/2); if(R()<0.5){ B.box('#f4f1ea',x,y+1.4,z,4,2.8,3,ry); B.add(Builder.PYR,['#d8262c','#1f6fd1','#f2c230','#1aa36b','#ff87bc'][q%5],x,y+3.6,z,ry+Math.PI/4,3.6,1.6,3.6); }
    else for(let e=0;e<4;e++){ const ux=x+(R()-0.5)*8, uz=z+(R()-0.5)*8; B.cyl('#e9e6dc',ux,y+1.2,uz,0.05,2.4); B.add(Builder.CONE,['#f4f4f0','#d8262c','#2f68c9','#f2c230'][e],ux,y+2.45,uz,0,1.5,0.5,1.5); B.box('#f4f4f0',ux,y+0.75,uz,1.0,0.06,1.0); } }

  // 관람차(지름 50 m): 바퀴는 돌고 곤돌라는 늘 아래로
  { const [x,y,z]=WG(70,150), R0=25, HY=y+30, n=32, ax=o.rot;   // 바퀴 면이 트랙을 향함
    const rim=new THREE.Group(); { const pts=[]; for(let k=0;k<96;k++){ const a=k/96*6.283; pts.push(new THREE.Vector3(Math.cos(a)*R0,Math.sin(a)*R0,0)); }
      const tg=new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts,true),192,0.32,6,true), m=new THREE.MeshStandardMaterial({color:'#f6f6f3',roughness:0.35,metalness:0.4});
      for(const zz of [-1.5,1.5]){ const t=new THREE.Mesh(tg,m); t.position.z=zz; t.castShadow=true; rim.add(t); }
      const t2=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p=>p.clone().multiplyScalar(0.86)),true),192,0.2,5,true),m); rim.add(t2);
      const sp=new THREE.CylinderGeometry(0.09,0.09,R0,4); sp.translate(0,R0/2,0); const spm=new THREE.MeshStandardMaterial({color:'#dfe3e6',roughness:0.4,metalness:0.5});
      for(let k=0;k<n;k++){ for(const zz of [-1.5,1.5]){ const s=new THREE.Mesh(sp,spm); s.rotation.z=k/n*6.283+(zz>0?0.1:0); s.position.z=zz*0.2; rim.add(s); } }
      const hub=new THREE.Mesh(new THREE.CylinderGeometry(1.6,1.6,4.4,16),new THREE.MeshStandardMaterial({color:'#c9ced3',metalness:0.6,roughness:0.3})); hub.rotation.x=Math.PI/2; rim.add(hub); }
    rim.position.set(x,HY,z); rim.rotation.y=ax+Math.PI/2; scene.add(rim);
    // 다리(A자 기둥)와 승강장
    for(const side of [-1,1]){ for(const f of [-1,1]){ const bx=W(70+side*4.5,150+f*14); const gy=G(bx[0],bx[1]);
        const top=[x+Math.cos(ax)*side*2.6,HY,z-Math.sin(ax)*side*2.6], L=Math.hypot(top[0]-bx[0],top[1]-gy,top[2]-bx[1]); const mid=[(top[0]+bx[0])/2,(top[1]+gy)/2,(top[2]+bx[1])/2];
        const leg=new THREE.Mesh(new THREE.CylinderGeometry(0.45,0.7,L,10),new THREE.MeshStandardMaterial({color:'#e9ecee',roughness:0.4,metalness:0.5})); leg.position.set(...mid); leg.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),new THREE.Vector3(top[0]-bx[0],top[1]-gy,top[2]-bx[1]).normalize()); leg.castShadow=true; scene.add(leg); } }
    { const [bx,by,bz]=WG(70,150); B.box('#efece4',bx,by+1.6,bz,16,3.2,12,o.rot); B.box('#d8262c',bx,by+3.4,bz,17,0.5,13,o.rot); }
    const gg=new THREE.CylinderGeometry(1.25,1.25,2.2,10); gg.rotateX(0); const gm=new THREE.InstancedMesh(gg,new THREE.MeshStandardMaterial({roughness:0.35,metalness:0.2,envMapIntensity:1}),n), C=new THREE.Color(), GC=['#e8473c','#f29a2e','#f6c343','#3cc28a','#2f8fd6','#7a4fd0','#ff87bc','#f4f4f2'];
    for(let k=0;k<n;k++) gm.setColorAt(k,C.set(GC[k%GC.length])); gm.castShadow=true; gm.frustumCulled=false; scene.add(gm);
    const M4=new THREE.Matrix4(), V=new THREE.Vector3(), Q=new THREE.Quaternion(), S1=new THREE.Vector3(1,1,1), ex=Math.cos(ax+Math.PI/2), ez=-Math.sin(ax+Math.PI/2); let th=0;
    const upd=(dt)=>{ th+=dt*0.035; rim.rotation.z=th; for(let k=0;k<n;k++){ const a=th+k/n*6.283, u=Math.cos(a)*R0, v=Math.sin(a)*R0; V.set(x+ex*u,HY+v-1.7,z+ez*u); M4.compose(V,Q,S1); gm.setMatrixAt(k,M4); } gm.instanceMatrix.needsUpdate=true; };
    upd(0); ANIM.push(upd); LAMPS.push([x,z,40,'rgb(120,90,140)',HY+R0,'#ff9ad0',30]); }

  // 롤러코스터 2개: 레일, 침목, 지지대, 달리는 열차
  const coaster=(ctrl,col,spd,carCol,nCar)=>{ const P3=ctrl.map(([lx,lz,h])=>{ const [x,y,z]=WG(lx,lz); return new THREE.Vector3(x,y+h,z); }); const cv=new THREE.CatmullRomCurve3(P3,true,'centripetal'); cv.arcLengthDivisions=4000;
    const L=cv.getLength(), n=Math.round(L/1.2), up=new THREE.Vector3(0,1,0), rl=[[],[]], hTop=Math.max(...P3.map(p=>p.y));
    const BC=new Builder(); for(let k=0;k<n;k++){ const u=k/n, p=cv.getPointAt(u), t=cv.getTangentAt(u), sd=new THREE.Vector3().crossVectors(t,up).normalize();
      rl[0].push(p.clone().addScaledVector(sd,0.55)); rl[1].push(p.clone().addScaledVector(sd,-0.55)); BC.add(Builder.BOX,'#3a3d42',p.x,p.y-0.12,p.z,Math.atan2(t.x,t.z),1.4,0.12,0.25);
      if(k%5===0){ const gy=G(p.x,p.z); if(p.y-gy>1.2){ BC.add(Builder.CYL,col,p.x,(p.y-0.4+gy)/2,p.z,0,0.28,p.y-0.4-gy,0.28); if(p.y-gy>14&&k%10===0) BC.add(Builder.BOX,col,p.x,(p.y+gy)/2,p.z,Math.atan2(t.x,t.z),3.6,0.25,0.25); } } }
    const rm=new THREE.MeshStandardMaterial({color:col,roughness:0.35,metalness:0.55}); for(const r of rl){ const t=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(r,true),n*2,0.16,6,true),rm); t.castShadow=true; scene.add(t); }
    const spine=new THREE.Mesh(new THREE.TubeGeometry(cv,n*2,0.32,6,true),rm); spine.position.y=-0.45; spine.castShadow=true; scene.add(spine);
    const sm=animMesh(BC); sm.castShadow=true; sm.receiveShadow=true; scene.add(sm);
    const cg=new THREE.BoxGeometry(1.5,0.9,2.3); cg.translate(0,0.55,0); const im=new THREE.InstancedMesh(cg,new THREE.MeshStandardMaterial({color:carCol,roughness:0.3,metalness:0.4}),nCar);
    const hg=new THREE.SphereGeometry(0.2,6,5), hm=new THREE.InstancedMesh(hg,new THREE.MeshStandardMaterial({color:'#e0b090',roughness:0.8}),nCar*4); im.castShadow=true; im.frustumCulled=hm.frustumCulled=false; scene.add(im,hm);
    let s=R()*L; const ob=new THREE.Object3D(), hb=new THREE.Object3D();
    const upd=dt=>{ const p0=cv.getPointAt(((s/L)%1+1)%1), v=Math.max(spd,Math.sqrt(Math.max(0,2*9.8*(hTop+0.5-p0.y)))); const tt=cv.getTangentAt(((s/L)%1+1)%1); s+=(tt.y>0.12?Math.min(v,4.5):v)*dt;
      for(let c=0;c<nCar;c++){ const u=(((s-c*2.6)/L)%1+1)%1, p=cv.getPointAt(u), t=cv.getTangentAt(u); ob.position.copy(p); ob.lookAt(p.x+t.x,p.y+t.y,p.z+t.z); ob.updateMatrix(); im.setMatrixAt(c,ob.matrix);
        for(let q=0;q<4;q++){ hb.position.set(q%2?0.4:-0.4,1.25,q<2?0.5:-0.5); hb.updateMatrix(); hm.setMatrixAt(c*4+q,ob.matrix.clone().multiply(hb.matrix)); } }
      im.instanceMatrix.needsUpdate=true; hm.instanceMatrix.needsUpdate=true; };
    upd(0); ANIM.push(upd); };
  coaster([[150,-275,3],[150,-235,3],[150,-200,12],[152,-160,30],[160,-125,40],[185,-100,37],[225,-100,26],[248,-125,5],[252,-160,22],[250,-190,7],[246,-222,17],[236,-255,6],[205,-284,9],[170,-288,4]],'#d8262c',5,'#f4f4f2',6);
  coaster([[50,-250,2],[50,-205,2],[54,-170,15],[75,-140,18],[105,-148,9],[118,-175,4],[112,-205,14],[95,-232,7],[78,-258,10],[60,-270,3]],'#1f6fd1',7,'#f2c230',5);

  // 회전목마
  { const [x,y,z]=WG(40,120), BM=new Builder(); BM.cyl('#e9e2cf',0,0.35,0,9,0.7); BM.cyl('#c9a646',0,3.4,0,0.6,6.8); BM.add(Builder.CONE,'#d8262c',0,7.6,0,0,10,2.6,10); BM.cyl('#f4f1ea',0,6.1,0,10,0.6);
    for(let k=0;k<24;k++){ const a=k/24*6.283, r=k%2?6.8:4.6; BM.cyl('#e8d38a',Math.cos(a)*r,3.4,Math.sin(a)*r,0.05,5.4); BM.box(['#f4f4f2','#f2c4d0','#c9e0f2','#f6e2a6'][k%4],Math.cos(a)*r,1.9+(k%3)*0.25,Math.sin(a)*r,0.45,0.75,1.5,-a); }
    const m=animMesh(BM,{roughness:0.5}); m.position.set(x,y,z); m.castShadow=true; scene.add(m); ANIM.push(dt=>{ m.rotation.y+=dt*0.45; }); LAMPS.push([x,z,22,'rgb(140,110,60)',y+7,'#ffd58a',12]); }
  // 자이로 드롭 타워(45 m)
  { const [x,y,z]=WG(205,60); B.cyl('#e9ecee',x,y+24,z,1.3,48); B.cyl('#d8262c',x,y+48.8,z,2.2,1.6); B.cyl('#2f68c9',x,y+0.6,z,5,1.2);
    const BR=new Builder(); BR.cyl('#2f68c9',0,0,0,3.4,1.2); for(let k=0;k<12;k++){ const a=k/12*6.283; BR.box('#f2c230',Math.cos(a)*3.8,-0.5,Math.sin(a)*3.8,0.8,1.2,0.8,-a); }
    const ring=animMesh(BR); ring.castShadow=true; ring.position.set(x,y+3,z); scene.add(ring); let t=R()*20;
    ANIM.push(dt=>{ t=(t+dt)%22; const h=t<12?3+38*(t/12):t<14?41:t<16?41-38*Math.pow((t-14)/2,2):3; ring.position.y=y+h; }); }
  // 회전 그네
  { const [x,y,z]=WG(135,75); B.cyl('#f4f1ea',x,y+6,z,0.7,12); B.cyl('#c9a646',x,y+0.4,z,7,0.8);
    const BS=new Builder(); BS.add(Builder.CONE,'#2f8fd6',0,1.2,0,0,7.5,2.4,7.5); BS.cyl('#f4f1ea',0,0,0,7.5,0.5);
    for(let k=0;k<16;k++){ const a=k/16*6.283, r0=6.6, ang=0.62, L=6, r1=r0+Math.sin(ang)*L, yy=-Math.cos(ang)*L; BS.box('#c9cdd2',Math.cos(a)*(r0+r1)/2,yy/2,Math.sin(a)*(r0+r1)/2,0.05,L,0.05,0); BS.box(['#d8262c','#f2c230','#1aa36b','#f4f4f2'][k%4],Math.cos(a)*r1,yy,Math.sin(a)*r1,0.6,0.5,0.6,-a); }
    const top=animMesh(BS); top.position.set(x,y+11.5,z); top.castShadow=true; scene.add(top); ANIM.push(dt=>{ top.rotation.y+=dt*1.1; }); }
  // 카트장
  { const P=densify(chaikin([[180,130],[300,130],[300,175],[250,180],[245,205],[300,215],[300,255],[180,255],[180,220],[225,210],[220,190],[180,185]].map(p=>W(...p)),3,true),2,true);
    const km=new THREE.MeshStandardMaterial({map:LT('tex/road_d.jpg',1,1,true),roughness:0.9,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-2}); for(const g of [stripGeo(P,-3.2,3.2,0.12,8,7)]){ const m=new THREE.Mesh(g,km); m.receiveShadow=true; scene.add(m); }
    for(const sg of [-1,1]){ const m=new THREE.Mesh(stripGeo(P,sg*3.2,sg*4.0,0.14,2),new THREE.MeshStandardMaterial({map:canvasTex(8,64,(g,w,h)=>{ g.fillStyle='#d8262c'; g.fillRect(0,0,w,h); g.fillStyle='#f4f4f2'; g.fillRect(0,0,w,h/2); }),side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-3})); scene.add(m); }
    const cum=[0]; for(let k=1;k<P.length;k++) cum.push(cum[k-1]+Math.hypot(P[k][0]-P[k-1][0],P[k][1]-P[k-1][1])); const L=cum[cum.length-1];
    const kg=new THREE.BoxGeometry(1.1,0.45,1.8); kg.translate(0,0.3,0); const nk=9, im=new THREE.InstancedMesh(kg,new THREE.MeshStandardMaterial({roughness:0.4}),nk), C=new THREE.Color(); for(let k=0;k<nk;k++) im.setColorAt(k,C.set(['#d8262c','#f2c230','#1f6fd1','#1aa36b','#ff8000','#f4f4f2','#7a4fd0','#ff87bc','#111'][k])); im.castShadow=true; im.frustumCulled=false; scene.add(im);
    const ks=Array.from({length:nk},(_,k)=>({s:k*L/nk,v:8+R()*3,o:(R()-0.5)*3})), ob=new THREE.Object3D();
    ANIM.push(dt=>{ for(let k=0;k<nk;k++){ const c=ks[k]; c.s=(c.s+c.v*dt)%L; let lo=0,hi=cum.length-1; while(hi-lo>1){ const m=(lo+hi)>>1; if(cum[m]<=c.s) lo=m; else hi=m; } const a=P[lo], b=P[hi], t=(c.s-cum[lo])/Math.max(1e-6,cum[hi]-cum[lo]); let tx=b[0]-a[0], tz=b[1]-a[1]; const l=Math.hypot(tx,tz)||1; tx/=l; tz/=l;
      const x=a[0]+(b[0]-a[0])*t-tz*c.o, z=a[1]+(b[1]-a[1])*t+tx*c.o; ob.position.set(x,G(x,z)+0.12,z); ob.rotation.set(0,Math.atan2(tx,tz),0); ob.updateMatrix(); im.setMatrixAt(k,ob.matrix); } im.instanceMatrix.needsUpdate=true; });
    const [tx,ty,tz]=WG(240,120); B.box('#f4f1ea',tx,ty+1.5,tz,20,3,6,o.rot); B.box('#1f6fd1',tx,ty+3.2,tz,21,0.4,7,o.rot); }
  // 모노레일: 기둥 위 빔을 따라 도는 열차
  { const P=densify(chaikin(Array.from({length:14},(_,k)=>{ const a=k/14*6.283; return W(120+Math.cos(a)*(78+10*Math.sin(3*a)),-20+Math.sin(a)*(150+8*Math.cos(2*a))); }),3,true),3,true), H=7.5;
    for(let k=0;k<P.length;k++){ const a=P[k], b=P[(k+1)%P.length], xm=(a[0]+b[0])/2, zm=(a[1]+b[1])/2, gy=G(xm,zm); B.box('#e4e6e8',xm,gy+H,zm,0.9,1.1,Math.hypot(b[0]-a[0],b[1]-a[1])+0.1,Math.atan2(b[0]-a[0],b[1]-a[1])); if(k%5===0) B.box('#cfd3d7',a[0],gy+H/2,a[1],0.8,H,0.8); }
    const cum=[0]; for(let k=1;k<=P.length;k++) cum.push(cum[k-1]+Math.hypot(P[k%P.length][0]-P[k-1][0],P[k%P.length][1]-P[k-1][1])); const L=cum[cum.length-1];
    const tg=new THREE.BoxGeometry(2.4,2.2,7.2); tg.translate(0,1.6,0); const im=new THREE.InstancedMesh(tg,new THREE.MeshStandardMaterial({color:'#f2f0ea',roughness:0.3,metalness:0.3}),4), wg=new THREE.BoxGeometry(2.45,0.7,6.6); wg.translate(0,2.0,0); const iw=new THREE.InstancedMesh(wg,new THREE.MeshStandardMaterial({color:'#1b2a38',roughness:0.1,metalness:0.6}),4), sg=new THREE.BoxGeometry(2.46,0.35,7.22); sg.translate(0,0.9,0); const is=new THREE.InstancedMesh(sg,new THREE.MeshStandardMaterial({color:'#ff8000',roughness:0.4}),4);
    for(const m of [im,iw,is]){ m.castShadow=true; m.frustumCulled=false; scene.add(m); } let s=0; const ob=new THREE.Object3D();
    ANIM.push(dt=>{ s=(s+dt*6)%L; for(let c=0;c<4;c++){ const ss=((s-c*7.6)%L+L)%L; let lo=0,hi=cum.length-1; while(hi-lo>1){ const m=(lo+hi)>>1; if(cum[m]<=ss) lo=m; else hi=m; } const a=P[lo%P.length], b=P[hi%P.length], t=(ss-cum[lo])/Math.max(1e-6,cum[hi]-cum[lo]);
      const x=a[0]+(b[0]-a[0])*t, z=a[1]+(b[1]-a[1])*t; ob.position.set(x,G(x,z)+H,z); ob.rotation.set(0,Math.atan2(b[0]-a[0],b[1]-a[1]),0); ob.updateMatrix(); for(const m of [im,iw,is]) m.setMatrixAt(c,ob.matrix); } for(const m of [im,iw,is]) m.instanceMatrix.needsUpdate=true; }); }
  // 수영장과 워터 슬라이드
  { const [x,y,z]=WG(275,-50); const wm=new THREE.Mesh(new THREE.BoxGeometry(60,0.4,34),new THREE.MeshStandardMaterial({color:'#38b6dd',roughness:0.05,metalness:0.1,envMapIntensity:1.4})); wm.position.set(x,y+0.05,z); wm.rotation.y=o.rot; wm.receiveShadow=true; scene.add(wm);
    B.box('#e9e4d6',x,y-0.2,z,66,0.6,40,o.rot); B.box('#f4f1ea',...WG(300,-80).map((v,k)=>k===1?v+7:v),5,14,5,o.rot);
    for(const [cl,ph] of [['#f2c230',0],['#d8262c',2.2]]){ const [tx2,ty2,tz2]=WG(300,-80), pts=[]; for(let k=0;k<=40;k++){ const t=k/40, a=ph+t*9; pts.push(new THREE.Vector3(tx2+Math.cos(a)*(5+t*6)-c0*t*14,ty2+13.5-t*13,tz2+Math.sin(a)*(5+t*6)+s0*t*14)); }
      const tm=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts),120,0.8,8,false),new THREE.MeshStandardMaterial({color:cl,roughness:0.3,side:THREE.DoubleSide})); tm.castShadow=true; scene.add(tm); } }
  // 호텔(숲속 저층)과 주차장
  { const [x,y,z]=WG(330,150); B.fx=1; B.box('#ece8de',x,y+6,z,22,12,110,o.rot); B.fx=0; B.add(GABLE,'#5a5f66',x,y+12,z,o.rot,23,3,111); const [x2,y2,z2]=WG(365,110); B.fx=1; B.box('#ece8de',x2,y2+6,z2,50,12,18,o.rot); B.fx=0; B.add(GABLE,'#5a5f66',x2,y2+12,z2,o.rot+Math.PI/2,19,3,51); }
  { const p1=WG(320,-260); parkedCars(B,{x:p1[0],y:p1[1],z:p1[2],rot:o.rot},95,170,R); B.base.identity(); }
  // 공원 벚꽃
  for(let q=0;q<240;q++){ const lx=R()*300, lz=-290+R()*560, [x,y,z]=WG(lx,lz); if(Math.abs(lx-110)<16||Math.abs(lz+10)<16) { if(R()<0.6) continue; } else if(R()<0.55) continue; SAKURA.push([x,y-0.1,z,R()*6.28,2.4+R()*1.1]); }
  for(let lz=-280;lz<260;lz+=9){ for(const lx of [94,126]){ const [x,y,z]=WG(lx,lz); SAKURA.push([x,y-0.1,z,R()*6.28,2.6+R()*0.6]); } }   // 벚꽃 가로수 길

  // ── 숲: 활엽수 숲, 삼나무 군락, 트랙 주변과 관중석 뒤 벚꽃
  let mnx=1e9,mxx=-1e9,mnz=1e9,mxz=-1e9; for(let i=0;i<N;i++){ mnx=Math.min(mnx,X[i]); mxx=Math.max(mxx,X[i]); mnz=Math.min(mnz,Z[i]); mxz=Math.max(mxz,Z[i]); }
  const M=600, TOWN={x0:(mnx+mxx)/2-520,x1:(mnx+mxx)/2+520,z0:mnz-M-360,z1:mnz-M-30}, RICE={x0:mnx-M+40,x1:mxx+M-40,z0:mxz+M+30,z1:mxz+M+420};
  const inR=(r,x,z,m=0)=>x>r.x0-m&&x<r.x1+m&&z>r.z0-m&&z<r.z1+m;
  const cxw=(mnx+mxx)/2, czw=(mnz+mxz)/2;
  for(let q=0;q<26000&&TREES.length+CEDAR.length<6800;q++){ const x=cxw+(R()-0.5)*3600, z=czw+(R()-0.5)*3000; if(inR(TOWN,x,z,10)||inR(RICE,x,z,10)) continue;
    const den=noise2(x*1.7+31,z*1.7-12); if(den<-0.25) continue; const cl=clearance(d,x,z); if(cl<14+R()*10||exc(x,z)) continue;
    const y=G(x,z); if(noise2(x*0.9-200,z*0.9+77)>0.1||TREES.length>3600) CEDAR.push([x,y-0.2,z,R()*6.28,4.2+R()*2.8]); else TREES.push([x,y-0.15,z,R()*6.28,2.8+R()*2.2]);
    if(cl<60&&R()<0.07) SAKURA.push([x+(R()-0.5)*8,y-0.1,z+(R()-0.5)*8,R()*6.28,2.6+R()*1]); }
  for(let i=0;i<N;i+=4){ if(R()<0.45) continue; const sg=R()<0.5?-1:1, lim=sg<0?d.OL[i]:d.OR[i], r=lim+10+R()*14, x=X[i]+d.rx(i)*sg*r, z=Z[i]+d.rz(i)*sg*r; if(clearance(d,x,z)<9||exc(x,z)) continue; SAKURA.push([x,G(x,z)-0.1,z,R()*6.28,2.4+R()*1.2]); }

  // ── 바깥: 마을(박공 지붕 집, 아파트, 신사), 논
  surround(d,B,R,Object.assign(ctx=>{ const {addRoad}=ctx; const BL=58, nx=Math.floor((TOWN.x1-TOWN.x0)/BL), nz=Math.floor((TOWN.z1-TOWN.z0)/BL);
    for(let a=0;a<=nx;a++) addRoad(densify([[TOWN.x0+a*BL,TOWN.z0],[TOWN.x0+a*BL,TOWN.z1]],6,false),6,false,a%4===0);
    for(let b=0;b<=nz;b++) addRoad(densify([[TOWN.x0,TOWN.z0+b*BL],[TOWN.x0+nx*BL,TOWN.z0+b*BL]],6,false),6,false,b%3===0);
    const ROOF=['#3b4250','#454b57','#2f343d','#5a5f66','#6d4a3a','#3e4a5c'], WALL=['#efeae0','#e6dfd2','#f4f1ea','#d9d2c4','#c9c2b4','#ece6da'];
    for(let a=0;a<nx;a++) for(let b=0;b<nz;b++){ const bx=TOWN.x0+a*BL+BL/2, bz=TOWN.z0+b*BL+BL/2;
      if(a===2&&b===2){ const y=G(bx,bz); B.box('#c8102e',bx-6,y+3,bz,0.6,6,0.6); B.box('#c8102e',bx+6,y+3,bz,0.6,6,0.6); B.box('#c8102e',bx,y+6.2,bz,15,0.6,0.8); B.box('#1c1c1e',bx,y+6.7,bz,16,0.4,1.0); B.box('#c8102e',bx,y+5,bz,13,0.4,0.5);
        B.box('#e2d6bf',bx,y+2.2,bz-16,12,4.4,9); B.add(GABLE,'#2f343d',bx,y+4.4,bz-16,0,14,3.4,11); for(let k=0;k<10;k++) CEDAR.push([bx+(R()-0.5)*44,G(bx,bz)-0.2,bz-18+(R()-0.5)*20,R()*6,5+R()*2]); continue; }
      if(R()<0.12){ const y=G(bx,bz); B.fx=1; B.box('#ece8e0',bx,y+7.5,bz,30,15,14,0); B.fx=0; B.box('#d4cfc5',bx,y+15.2,bz,30.4,0.4,14.4); continue; }
      for(let q=0;q<6;q++){ const hx=bx+((q%3)-1)*17, hz=bz+(q<3?-12:12); if(R()<0.1) continue; const y=G(hx,hz)-0.3, w=8+R()*3, dp=7+R()*2, fl=R()<0.75?2:1, h=fl*2.9+0.4, ry=R()<0.5?0:Math.PI/2;
        B.box(WALL[Math.floor(R()*WALL.length)],hx,y+h/2,hz,w,h,dp,ry); B.add(GABLE,ROOF[Math.floor(R()*ROOF.length)],hx,y+h,hz,ry+Math.PI/2,dp+1.2,2.3,w+1.2);
        if(R()<0.5){ B.add(PCAR[0],['#f2f2ef','#b9bcc0','#1c1c1e','#8f1d22'][Math.floor(R()*4)],hx+w/2+2,y+0.3,hz,0); B.add(PCAR[1],'#1d232a',hx+w/2+2,y+0.3,hz,0); }
        if(R()<0.35) SAKURA.push([hx+(R()-0.5)*14,G(hx,hz)-0.1,hz+(R()-0.5)*14,R()*6,2+R()*0.8]); else if(R()<0.5) TREES.push([hx+(R()-0.5)*14,G(hx,hz)-0.1,hz+(R()-0.5)*14,R()*6,1.6+R()*0.8]); } }
    // 논: 물 댄 논, 갈아엎은 흙, 보리밭
    const PC=['#7f9aa3','#8aa3aa','#8b7b62','#7c6d55','#8fae5c','#9bb86a'];
    for(let x=RICE.x0;x<RICE.x1;x+=34) for(let z=RICE.z0;z<RICE.z1;z+=24){ if(noise2(x*0.7,z*0.7)<-0.55) continue; const y=G(x+15,z+10); B.box(PC[Math.floor((noise2(x*0.3+5,z*0.3)*0.5+0.5)*5.99)],x+16,y-0.35,z+11,31,0.8,21); }
    for(let k=0;k<30;k++){ const x=RICE.x0+R()*(RICE.x1-RICE.x0), z=RICE.z0+R()*(RICE.z1-RICE.z0), y=G(x,z)-0.3; B.box('#efeae0',x,y+2.6,z,10,5.2,8); B.add(GABLE,'#3b4250',x,y+5.2,z,Math.PI/2,9.2,2.6,11.2); for(let q=0;q<4;q++) TREES.push([x+(R()-0.5)*24,G(x,z)-0.1,z+(R()-0.5)*24,R()*6,2.2+R()]); }
    for(let x=RICE.x0;x<RICE.x1;x+=170) addRoad(densify([[x,RICE.z0],[x,RICE.z1]],6,false),5,false,false);
  },{M,entry:-430}));
}
