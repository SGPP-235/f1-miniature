import math,os,subprocess
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
lat0,lon0,kx,kz,sc=34.84458887134502,136.53277674853803,91360.8603750675,110540,1.0003117971693156
cx,cz,S,OUT,z=24.69,27.27,4200,421,15
def tile(lon,lat):
    n=2**z; return (lon+180)/360*n, (1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*n
ll=lambda x,zz:(lon0+x/(kx*sc), lat0-zz/(kz*sc))
xa,ya=tile(*ll(cx-S/2,cz-S/2)); xb,yb=tile(*ll(cx+S/2,cz+S/2))
X0,X1,Y0,Y1=int(xa),int(xb),int(ya),int(yb)
jobs=[(x,y) for x in range(X0,X1+1) for y in range(Y0,Y1+1)]
def get(j):
    x,y=j
    for kind in ['dem5a_png','dem10b_png']:
        f=f'/tmp/gsi/dem/{kind}_{x}_{y}.png'
        if not os.path.exists(f): subprocess.run(['curl','-s','--max-time','20','-o',f,f'https://cyberjapandata.gsi.go.jp/xyz/{kind}/{z}/{x}/{y}.png'])
with ThreadPoolExecutor(8) as ex: list(ex.map(get,jobs))
def dec(f):
    try: a=np.asarray(Image.open(f).convert('RGB')).astype(np.int64)
    except Exception: return np.full((256,256),np.nan)
    v=a[...,0]*65536+a[...,1]*256+a[...,2]; h=np.where(v<2**23,v,v-2**24)*0.01; h=h.astype(float); h[v==2**23]=np.nan; return h
big=np.full(((Y1-Y0+1)*256,(X1-X0+1)*256),np.nan)
for x,y in jobs:
    h5=dec(f'/tmp/gsi/dem/dem5a_png_{x}_{y}.png'); h10=dec(f'/tmp/gsi/dem/dem10b_png_{x}_{y}.png')
    h=np.where(np.isnan(h5),h10,h5); big[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256]=h
u=(np.arange(OUT))/(OUT-1)
wx=cx-S/2+u*S; wz=cz-S/2+u*S
lon=lon0+wx/(kx*sc); lat=lat0-wz/(kz*sc); n=2**z
px=((lon+180)/360*n-X0)*256; py=((1-np.log(np.tan(np.radians(lat))+1/np.cos(np.radians(lat)))/math.pi)/2*n-Y0)*256
H=big[np.clip(py.astype(int),0,big.shape[0]-1)[:,None],np.clip(px.astype(int),0,big.shape[1]-1)[None,:]]
print('nan',np.isnan(H).mean(), np.nanmin(H),np.nanmax(H))
# fill nan by nearest valid mean
if np.isnan(H).any():
    for it in range(50):
        m=np.isnan(H)
        if not m.any(): break
        P=np.pad(H,1,mode='edge'); nb=np.stack([P[:-2,1:-1],P[2:,1:-1],P[1:-1,:-2],P[1:-1,2:]]); H=np.where(m,np.nanmean(nb,0),H)
np.save('jp/dem.npy',H)
