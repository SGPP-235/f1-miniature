import numpy as np, json
from PIL import Image
im=np.asarray(Image.open('jp/bh_sat_full.png')).astype(float)/255
out=np.empty_like(im)
for c in range(3):
    lo,hi=np.percentile(im[...,c],[0.5,99.7]); out[...,c]=np.clip((im[...,c]-lo)/(hi-lo),0,1)
out=out**1.15; l=out@[0.3,0.59,0.11]; out=np.clip(l[...,None]+(out-l[...,None])*0.95,0,1)
Image.fromarray((out*255).astype(np.uint8)).save('tex/bahrain_sat.jpg',quality=80)
Image.fromarray((out*255).astype(np.uint8)).resize((1024,1024)).save('/tmp/bh2.jpg')
cx,cz,S=-72.59,31.0,4200; O=out.shape[0]; C=2; Hn=O//C; cs=S/Hn
m=out[:Hn*C,:Hn*C].reshape(Hn,C,Hn,C,3).mean((1,3)); r,g,b=m[...,0],m[...,1],m[...,2]
L=m@[0.3,0.59,0.11]; mx=m.max(-1); mn=m.min(-1); sat=(mx-mn)/np.maximum(mx,1e-3)
green=(g>r+0.01)&(g>b)&(L<0.6)
grey=(sat<0.13)&(L>0.3)&(L<0.92)
def erode(A):
    P=np.pad(A,1); return P[1:-1,1:-1]&P[:-2,1:-1]&P[2:,1:-1]&P[1:-1,:-2]&P[1:-1,2:]
blk=erode(erode(grey))
d=json.load(open('jp/bh_trk.json')); T=np.array(d['t']); A=[np.array(a) for a in d['a']]
def clear(x,z):
    c=(np.hypot(T[::2,0]-x,T[::2,1]-z)-T[::2,3]).min()
    for a in A:
        if len(a): c=min(c,(np.hypot(a[:,0]-x,a[:,1]-z)-a[:,2]).min()+0)
    return c
rng=np.random.default_rng(2); palms=[]; blds=[]
for i in range(Hn):
    for j in range(Hn):
        x=cx-S/2+(j+0.5)*cs; z=cz-S/2+(i+0.5)*cs
        if green[i,j] and rng.random()<0.8:
            if clear(x,z)>30: palms.append([int(x+rng.uniform(-3,3)),int(z+rng.uniform(-3,3))])
        elif blk[i,j]:
            if clear(x,z)>40: blds.append([int(x),int(z),'%02x%02x%02x'%tuple(int(v*255) for v in m[i,j])])
print(len(palms),len(blds),cs)
json.dump({'palms':[v for p in palms for v in p],'bigs':blds,'cs':cs},open('jp/bahrain.json','w'),separators=(',',':'))
