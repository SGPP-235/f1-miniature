import numpy as np, json
from PIL import Image, ImageDraw
im=np.asarray(Image.open('tex/bahrain_sat.jpg')).astype(float)/255
cx,cz,S=-72.59,31.0,4200; O=im.shape[0]; C=4; Hn=O//C; cs=S/Hn
m=im.reshape(Hn,C,Hn,C,3).mean((1,3)); L=m@[0.3,0.59,0.11]; mx=m.max(-1); mn=m.min(-1); sat=(mx-mn)/np.maximum(mx,1e-3)
bld=((sat<0.14)&(L>0.3)&(L<0.82))|(L<0.2)
def P(px,py): return cx-S/2+px*S/1024, cz-S/2+py*S/1024
Z=[((845,20,1024,620),(5,11)),((805,25,905,75),(9,13)),((370,0,640,160),(5,10)),((0,575,110,720),(5,8)),((30,860,140,1024),(4,7)),((380,950,520,1024),(4,7)),((780,975,880,1024),(5,8)),((555,245,612,305),(4,7)),((215,290,295,335),(4,6)),((285,85,400,185),(5,9)),((130,0,170,50),(4,6))]
d=json.load(open('jp/bh_trk.json')); T=np.array(d['t'])
def clear(x,z): return (np.hypot(T[::2,0]-x,T[::2,1]-z)-T[::2,3]).min()
rng=np.random.default_rng(5); bigs=[]; cid=0
for (a,b,c2,e),(h0,h1) in Z:
  cid+=1; h=float(rng.uniform(h0,h1))
  for i in range(Hn):
    for j in range(Hn):
      px=(j+0.5)*C/2; py=(i+0.5)*C/2
      if not(a<=px<c2 and b<=py<e) or not bld[i,j]: continue
      x,z=P(px,py)
      if clear(x,z)<45: continue
      bigs.append([int(x),int(z),round(h+float(rng.uniform(-1,1)),1),cid*100+int(rng.integers(0,1)),'%02x%02x%02x'%tuple(int(v*255) for v in m[i,j])])
blocks=[]
RECT=[((858,35,905,175),9),((860,180,905,295),8),((925,115,970,270),7),((935,448,970,490),6),((920,318,955,360),7),((810,30,860,70),12),((570,255,600,300),5),((385,60,420,150),6),((435,60,470,140),6)]
for (a,b,c2,e),h in RECT:
  x0,z0=P(a,b); x1,z1=P(c2,e); col=m[int((b+e)/2*2/C),int((a+c2)/2*2/C)]
  blocks.append([round((x0+x1)/2),round((z0+z1)/2),round(x1-x0),round(z1-z0),h,'%02x%02x%02x'%tuple(int(v*255) for v in col)])
shades=[]
for (a,b,c2,e) in [(310,352,384,404),(310,433,384,578)]:
  x0,z0=P(a,b); x1,z1=P(c2,e); shades.append([round(x0),round(z0),round(x1),round(z1)])
vil=list(map(round,P(48,150)))
D=json.load(open('jp/bahrain.json')); D['bigs']=bigs; D['shades']=shades; D['blocks']=blocks; D['village']=vil; D.pop('cs',None)
json.dump(D,open('jp/bahrain.json','w'),separators=(',',':'))
print(len(bigs),len(blocks),shades,vil)
v=Image.open('/tmp/bsat.jpg').convert('RGB'); g=ImageDraw.Draw(v)
for bx,bz,*_ in bigs: px=(bx-cx+S/2)*1024/S; py=(bz-cz+S/2)*1024/S; g.rectangle([px-1,py-1,px+1,py+1],fill=(255,0,0))
v.save('/tmp/bbld.jpg')
