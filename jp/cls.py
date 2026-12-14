import numpy as np, json
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view
im=np.asarray(Image.open('jp/sat_full.png')).astype(float)/255
O=im.shape[0]; C=8; H=O//C
lum=im@[0.3,0.59,0.11]
lap=np.abs(4*lum[1:-1,1:-1]-lum[:-2,1:-1]-lum[2:,1:-1]-lum[1:-1,:-2]-lum[1:-1,2:]); lap=np.pad(lap,1)
cell=lambda A:A[:H*C,:H*C].reshape(H,C,H,C).mean((1,3))
L=cell(lum); E=cell(lap); sd=np.sqrt(np.maximum(cell(lum**2)-L**2,0))
m=im[:H*C,:H*C].reshape(H,C,H,C,3).mean((1,3))
r,g,b=m[...,0],m[...,1],m[...,2]
forest=(L<0.40)&(E>0.035)
water=(L<0.42)&(E<0.02)&(b>=r)
big=(L>0.86)&(sd<0.06)
house=(sd>0.15)&(E>0.05)&~forest
pad=np.pad(house.astype(float),3); dens=sliding_window_view(pad,(7,7)).mean((-1,-2)); house&=dens>0.25
cls=np.zeros((H,H),np.uint8); cls[forest]=1; cls[house]=2; cls[big]=3; cls[water]=5
np.save('jp/cls.npy',cls); np.save('jp/cellcol.npy',m)
pal=np.array([[0,0,0,0],[0,255,0,150],[255,110,0,170],[255,0,255,170],[0,0,0,0],[0,200,255,170]],np.uint8)
ov=Image.fromarray(pal[cls]).resize((O,O),0)
base=Image.open('jp/sat_full.png').convert('RGBA'); base.alpha_composite(ov)
base.crop((900,1100,3200,3000)).resize((1150,950)).convert('RGB').save('/tmp/cls_ov.jpg')
print([(k,(cls==k).sum()) for k in range(6)], np.percentile(E,[10,50,90]))
