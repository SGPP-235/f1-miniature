import math,os,subprocess,sys
from PIL import Image
import numpy as np
from concurrent.futures import ThreadPoolExecutor
lat0,lon0,kx,kz,sc=34.84458887134502,136.53277674853803,91360.8603750675,110540,1.0003117971693156
cx,cz,S,OUT,z=24.69,27.27,4200,4096,17
def ll(x,zz): return lon0+x/(kx*sc), lat0-zz/(kz*sc)
def tile(lon,lat):
    n=2**z; return (lon+180)/360*n, (1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*n
lonA,latA=ll(cx-S/2,cz-S/2); lonB,latB=ll(cx+S/2,cz+S/2)
xa,ya=tile(lonA,latA); xb,yb=tile(lonB,latB)
X0,X1,Y0,Y1=int(xa),int(xb),int(ya),int(yb)
jobs=[(x,y) for x in range(X0,X1+1) for y in range(Y0,Y1+1)]
def get(j):
    x,y=j; f=f't17/{x}_{y}.jpg'
    if not os.path.exists(f) or os.path.getsize(f)<100: subprocess.run(['curl','-s','--max-time','20','-o',f,f'https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg'])
with ThreadPoolExecutor(8) as ex: list(ex.map(get,jobs))
big=Image.new('RGB',((X1-X0+1)*256,(Y1-Y0+1)*256),(120,120,100))
for x,y in jobs:
    try: big.paste(Image.open(f't17/{x}_{y}.jpg').convert('RGB'),((x-X0)*256,(y-Y0)*256))
    except Exception as e: pass
B=np.asarray(big)
# resample to world square
u=(np.arange(OUT)+0.5)/OUT
wx=cx-S/2+u*S; wz=cz-S/2+u*S
lon=lon0+wx/(kx*sc); lat=lat0-wz/(kz*sc)
n=2**z
px=((lon+180)/360*n-X0)*256
py=((1-np.log(np.tan(np.radians(lat))+1/np.cos(np.radians(lat)))/math.pi)/2*n-Y0)*256
PX=np.clip(px.astype(int),0,B.shape[1]-1); PY=np.clip(py.astype(int),0,B.shape[0]-1)
img=B[PY[:,None],PX[None,:]]
Image.fromarray(img).save('/home/user/f1/jp/sat_full.png')
print(len(jobs),img.shape)
