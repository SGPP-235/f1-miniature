import math,os,subprocess,sys
from PIL import Image
import numpy as np
from concurrent.futures import ThreadPoolExecutor
lat0,lon0,kx,kz,sc=26.032225881720436,50.514157720430084,100026.29025455346,110540,1.000663960276756
cx,cz,S,OUT,z=-72.59,31.0,4200,2048,15
URL='https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2020_3857/default/g/{z}/{y}/{x}.jpg'
def ll(x,zz): return lon0+x/(kx*sc), lat0-zz/(kz*sc)
def tile(lon,lat):
    n=2**z; return (lon+180)/360*n, (1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*n
xa,ya=tile(*ll(cx-S/2,cz-S/2)); xb,yb=tile(*ll(cx+S/2,cz+S/2))
X0,X1,Y0,Y1=int(xa),int(xb),int(ya),int(yb)
jobs=[(x,y) for x in range(X0,X1+1) for y in range(Y0,Y1+1)]
def get(j):
    x,y=j; f=f'/tmp/eox/{z}_{x}_{y}.jpg'
    if not os.path.exists(f) or os.path.getsize(f)<100: subprocess.run(['curl','-s','--max-time','20','-o',f,URL.format(z=z,x=x,y=y)])
with ThreadPoolExecutor(6) as ex: list(ex.map(get,jobs))
big=Image.new('RGB',((X1-X0+1)*256,(Y1-Y0+1)*256))
for x,y in jobs:
    try: big.paste(Image.open(f'/tmp/eox/{z}_{x}_{y}.jpg').convert('RGB'),((x-X0)*256,(y-Y0)*256))
    except Exception as e: print('bad',x,y)
B=np.asarray(big)
u=(np.arange(OUT)+0.5)/OUT; wx=cx-S/2+u*S; wz=cz-S/2+u*S
lon=lon0+wx/(kx*sc); lat=lat0-wz/(kz*sc); n=2**z
px=((lon+180)/360*n-X0)*256; py=((1-np.log(np.tan(np.radians(lat))+1/np.cos(np.radians(lat)))/math.pi)/2*n-Y0)*256
# bilinear
x0=np.clip(np.floor(px).astype(int),0,B.shape[1]-2); y0=np.clip(np.floor(py).astype(int),0,B.shape[0]-2); fx=(px-x0)[None,:,None]; fy=(py-y0)[:,None,None]
Bf=B.astype(float)
img=(Bf[y0[:,None],x0[None,:]]*(1-fx)*(1-fy)+Bf[y0[:,None],x0[None,:]+1]*fx*(1-fy)+Bf[y0[:,None]+1,x0[None,:]]*(1-fx)*fy+Bf[y0[:,None]+1,x0[None,:]+1]*fx*fy)
Image.fromarray(img.astype(np.uint8)).save('jp/bh_sat_full.png'); print(len(jobs))
