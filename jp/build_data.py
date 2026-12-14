import numpy as np, json, base64, math
from PIL import Image
H=np.load('jp/dem.npy'); t=json.load(open('jp/trk_xz.json')); N=len(t)
cx,cz,S,O=24.69,27.27,4200,H.shape[0]; OFF=38.0
def dem(x,z):
    fx=(x-cx+S/2)/S*(O-1); fz=(z-cz+S/2)/S*(O-1); i,j=int(fz),int(fx); a,b=fz-i,fx-j
    return H[i,j]*(1-a)*(1-b)+H[i,j+1]*(1-a)*b+H[i+1,j]*a*(1-b)+H[i+1,j+1]*a*b
# along-track profile: median of a 5 m cross-section, then crossover fix and smoothing
y=np.array([np.median([dem(p[0]+o*0,p[1]) for o in [0]]) for p in t])
X=np.array([p[0] for p in t]); Z=np.array([p[1] for p in t])
up,lo=1564,773
a,b=up-45,up+45; y[a:b+1]=np.linspace(y[a],y[b],b-a+1)
for _ in range(3):
    k=np.ones(17)/17; y=np.convolve(np.r_[y[-8:],y,y[:8]],k,'valid')
y-=OFF
print('lo',y[lo],'up',y[up],'min',y.min(),'max',y.max(),'start',y[0])
# dem grid 20 m for terrain
D=H[::2,::2]; n=D.shape[0]
q=np.clip(np.round((D-OFF+60)*20),0,65535).astype('<u2')
demb=base64.b64encode(q.tobytes()).decode()
# features
cls=np.load('jp/cls.npy'); col=np.load('jp/cellcol.npy'); C=cls.shape[0]; cs=S/C
from numpy.lib.stride_tricks import sliding_window_view
lim=np.array([p[3] for p in t])
def clear(x,z):
    d=np.hypot(X[::2]-x,Z[::2]-z)-lim[::2]; return d.min()
rng=np.random.default_rng(5)
# structure orientation from photo for building alignment
img=np.asarray(Image.open('jp/sat_full.png').convert('L')).astype(float)/255
gy,gx=np.gradient(img)
def orient(px,py):
    w=24; sx=gx[max(0,py-w):py+w,max(0,px-w):px+w]; sy=gy[max(0,py-w):py+w,max(0,px-w):px+w]
    jxx=(sx*sx).sum(); jyy=(sy*sy).sum(); jxy=(sx*sy).sum(); return 0.5*math.atan2(2*jxy,jxx-jyy)
P=img.shape[0]/S
trees=[]; far=[]; houses=[]; bigs=[]
# connected components for big roofs
lab=np.zeros_like(cls,dtype=np.int32); cur=0; comps={}
for i in range(C):
    for j in range(C):
        if cls[i,j]==3 and lab[i,j]==0:
            cur+=1; st=[(i,j)]; lab[i,j]=cur; cells=[]
            while st:
                a,b=st.pop(); cells.append((a,b))
                for da,db in ((1,0),(-1,0),(0,1),(0,-1)):
                    u,v=a+da,b+db
                    if 0<=u<C and 0<=v<C and cls[u,v]==3 and lab[u,v]==0: lab[u,v]=cur; st.append((u,v))
            comps[cur]=cells
for k,cells in comps.items():
    if len(cells)<3: continue
    m=np.mean([col[a,b] for a,b in cells],0); h=round(float(rng.uniform(7,15)),1)
    hexc='%02x%02x%02x'%tuple(int(min(255,v*255)) for v in m)
    for a,b in cells:
        x=cx-S/2+(b+0.5)*cs; z=cz-S/2+(a+0.5)*cs
        if clear(x,z)<20: continue
        bigs.append([round(x,1),round(z,1),h,k%997,hexc])
for i in range(C):
    for j in range(C):
        x=cx-S/2+(j+0.5)*cs; z=cz-S/2+(i+0.5)*cs; c=cls[i,j]
        if c==1:
            cl=None
            for q in range(2 if rng.random()<0.5 else 1):
                xx=x+rng.uniform(-3.5,3.5); zz=z+rng.uniform(-3.5,3.5)
                if cl is None: cl=clear(xx,zz)
                if cl<16: continue
                if cl<700: trees.append([round(xx,1),round(zz,1)])
                elif rng.random()<0.75: far.append([round(xx,1),round(zz,1)])
        elif c==2:
            if clear(x,z)<22: continue
            m=col[i,j]; px,py=int((j+0.5)*cs*P),int((i+0.5)*cs*P)
            houses.append([round(x,1),round(z,1),round(orient(px,py),2),'%02x%02x%02x'%tuple(int(min(255,v*255)) for v in m)])
print(len(trees),len(far),len(houses),len(bigs))
json.dump({'elevS':[round(float(v),2) for v in y],'dem':{'n':n,'b':demb,'S':S,'cx':cx,'cz':cz},'trees':trees,'far':far,'houses':houses,'bigs':bigs},open('jp/suz_data.json','w'),separators=(',',':'))
