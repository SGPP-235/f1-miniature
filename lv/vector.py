# 라스베이거스: OSM 래스터 타일(z18)에서 건물 윤곽, 물, 공원, 도로 마스크를 뽑아 벡터로 만듦
# usage: python3 lv/vector.py <rawdir>
import sys, json, math, numpy as np, cv2
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from geo import *
Image.MAX_IMAGE_PIXELS = None
raw = sys.argv[1]; M = Mosaic(raw + '/osm18.json')
im = np.array(Image.open(raw + '/osm18.png').convert('RGB')).astype(np.int16)
def near(c, tol): return (np.abs(im - np.array(c, np.int16)).sum(2) <= tol)
bld = near((217, 208, 201), 14).astype(np.uint8)
park2 = near((222, 246, 194), 10) | near((206, 234, 178), 10) | near((198, 250, 206), 10)
water = (near((170, 211, 223), 12) | near((152, 189, 226), 10)).astype(np.uint8)
park = (near((200, 250, 204), 12) | near((205, 235, 176), 12) | near((222, 252, 224), 10) | near((173, 209, 158), 12)).astype(np.uint8)
# 글자와 아이콘 구멍 메우기: 닫기 연산 + 작은 구멍 채움
k3 = np.ones((3, 3), np.uint8)
def fill_small(mask, maxarea):
    inv = (1 - mask).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 4)
    small = np.where(st[:, 4] < maxarea)[0]; out = mask.copy(); out[np.isin(lab, small)] = 1; return out
bld = fill_small(cv2.morphologyEx(bld, cv2.MORPH_CLOSE, k3), 220)
bld = cv2.morphologyEx(bld, cv2.MORPH_OPEN, k3)
water = fill_small(cv2.morphologyEx(water, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), 900)
water = cv2.morphologyEx(water, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
Image.fromarray(bld * 255).save(raw + '/m_bld.png'); Image.fromarray(water * 255).save(raw + '/m_water.png'); Image.fromarray(park * 255).save(raw + '/m_park.png')
mpp = (M.px2w(1000, 0)[0] - M.px2w(0, 0)[0]) / 1000
def polys(mask, minarea, eps):
    out = []; cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hier is None: return out
    for i, c in enumerate(cs):
        if hier[0][i][3] != -1: continue
        a = cv2.contourArea(c) * mpp * mpp
        if a < minarea: continue
        ring = cv2.approxPolyDP(c, eps, True)[:, 0, :]
        if len(ring) < 3: continue
        holes = []; h = hier[0][i][2]
        while h != -1:
            if cv2.contourArea(cs[h]) * mpp * mpp > 25:
                hr = cv2.approxPolyDP(cs[h], eps, True)[:, 0, :]
                if len(hr) >= 3: holes.append([[round(v, 1) for v in M.px2w(float(p[0]) + 0.5, float(p[1]) + 0.5)] for p in hr])
            h = hier[0][h][0]
        out.append({'a': round(a), 'p': [[round(v, 1) for v in M.px2w(float(p[0]) + 0.5, float(p[1]) + 0.5)] for p in ring], 'h': holes})
    return out
B = polys(bld, 14, 1.3)
print('buildings', len(B), 'mpp', mpp)
W = polys(water, 150, 1.5)
print('water', len(W))
json.dump({'bld': B, 'water': W}, open(raw + '/vec_bld.json', 'w'))
