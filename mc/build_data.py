# 모나코 데이터 묶음 만들기: 보정 DEM, 먼 산 DEM, 부두(데크) 다각형, 배, 나무, 건물 → mc/monaco.json + 위성 텍스처
# usage: python3 mc/build_data.py <rawdir> <repo>
import sys, json, math, base64, numpy as np, cv2
from PIL import Image
from shapely.geometry import Polygon, LineString, Point
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from geo import *
Image.MAX_IMAGE_PIXELS = None
raw, repo = sys.argv[1], sys.argv[2]
M18 = Mosaic(raw + '/esri18.json'); M19 = Mosaic(raw + '/esri19.json'); MD = Mosaic(raw + '/dem15.json'); MF = Mosaic(raw + '/dem14.json')
trk = json.load(open(raw + '/trk1.json')); TP = np.array([ll2w(*c) for c in trk['coords']]); nT = len(TP)
im18 = np.array(Image.open(raw + '/esri18.png').convert('RGB'))
water = (np.array(Image.open(raw + '/m_water.png')) > 0).astype(np.uint8)
mpp = 0.43146
# 가는 항로선 같은 잡선 제거(먼 바다): 큰 물 덩어리에 붙은 얇은 육지 선은 물로
land = 1 - water
n, lab, st, _ = cv2.connectedComponentsWithStats(land, 4)
for k in range(1, n):
    if st[k, 4] * mpp * mpp < 60: water[lab == k] = 1
n, lab, st, _ = cv2.connectedComponentsWithStats(water, 4)
for k in range(1, n):
    if st[k, 4] * mpp * mpp < 2500: water[lab == k] = 0      # 수영장, 연못은 육지로 취급
land = 1 - water
dist_w = cv2.distanceTransform(land, cv2.DIST_L2, 5) * mpp      # 육지 픽셀: 물까지 거리
dist_l = cv2.distanceTransform(water, cv2.DIST_L2, 5) * mpp     # 물 픽셀: 육지까지 거리
out = {'lon0': LON0, 'lat0': LAT0}
# ── 트랙 높이(스플라인 대신 선형 보간 + 스무딩)
cum = np.concatenate([[0], np.cumsum(np.hypot(*(np.roll(TP, -1, 0) - TP).T))]); Ltot = cum[-1]
ek = sorted(trk['elev']); ed = [cum[k] for k, _ in ek] + [Ltot]; eh = [h for _, h in ek] + [ek[0][1]]
S = np.arange(0, Ltot, 6.0); TX = np.interp(S, cum, np.append(TP[:, 0], TP[0, 0])); TZ = np.interp(S, cum, np.append(TP[:, 1], TP[0, 1])); TY = np.interp(S, ed, eh)
for _ in range(3): TY = np.convolve(np.concatenate([TY[-4:], TY, TY[:4]]), np.ones(9) / 9, 'valid')
# ── 보정 DEM
dem = np.load(raw + '/dem15.npy'); demb = cv2.GaussianBlur(dem, (0, 0), 4)
SZ, NG = 3080.0, 386; xs = np.linspace(-SZ / 2, SZ / 2, NG); gx, gz = np.meshgrid(xs, xs)
def sample(arr, M, x, z, clampv=None):
    lon = LON0 + x / KX; lat = LAT0 - z / KZ
    px = ((lon + 180) / 360 * M.n - M.x0) * 256; py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * M.n - M.y0) * 256
    px = np.clip(px, 0, arr.shape[1] - 1.001); py = np.clip(py, 0, arr.shape[0] - 1.001)
    return cv2.remap(arr.astype(np.float32), px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR)
h0 = sample(demb, MD, gx, gz)
d2 = (gx[..., None] - TX) ** 2 + (gz[..., None] - TZ) ** 2
w = 1 / (d2 + 25) ** 2; delta = TY - sample(demb, MD, TX[None, :], TZ[None, :])[0]
c1 = (w * delta).sum(-1) / w.sum(-1); dmin = np.sqrt(d2.min(-1)); h1 = h0 + c1 * np.exp(-(dmin / 120) ** 2)
dw = sample(dist_w, M18, gx, gz); dl = sample(dist_l, M18, gx, gz); wat = sample(water.astype(np.float32), M18, gx, gz) > 0.5
cap = 1.5 + np.maximum(0, dw - 20) * 1.15
h2 = np.maximum(1.3, np.minimum(h1, cap))
near_trk = np.exp(-(dmin / 14) ** 2)                      # 트랙 바로 옆은 트랙 높이를 따름
h2 = h2 * (1 - near_trk) + np.maximum(1.3, h1) * near_trk
h2[wat] = np.maximum(-6, -1.2 - dl[wat] * 0.5)
out['dem'] = {'n': NG, 'S': SZ, 'b': base64.b64encode(np.clip((h2 + 60) * 20, 0, 65535).astype('<u2').tobytes()).decode()}
print('dem', h2.min(), h2.max())
np.save(raw + '/dem_fix.npy', h2)
# ── 먼 산(18 km 사방, 150 m 격자)
demF = np.load(raw + '/dem14.npy'); NF, SF_ = 121, 18000.0; xf = np.linspace(-SF_ / 2, SF_ / 2, NF); fx, fz = np.meshgrid(xf, xf)
hf = sample(cv2.GaussianBlur(demF, (0, 0), 2), MF, fx, fz)
out['far'] = {'n': NF, 'S': SF_, 'b': base64.b64encode(np.clip((hf + 60) * 20, 0, 65535).astype('<u2').tobytes()).decode()}
# ── 부두 데크: 물에서 18 m 안쪽 육지 띠(구멍 포함 다각형)
band = ((dist_w > 0) & (dist_w < 18)).astype(np.uint8)
band = cv2.morphologyEx(band, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
cs, hier = cv2.findContours(band, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE); decks = []
for i, c in enumerate(cs):
    if hier[0][i][3] != -1 or cv2.contourArea(c) * mpp * mpp < 120: continue
    ring = cv2.approxPolyDP(c, 1.6, True)[:, 0, :]
    if len(ring) < 3: continue
    holes = []; hh = hier[0][i][2]
    while hh != -1:
        if cv2.contourArea(cs[hh]) * mpp * mpp > 40:
            hr = cv2.approxPolyDP(cs[hh], 1.6, True)[:, 0, :]
            if len(hr) >= 3: holes.append([round(v, 1) for p in hr for v in M18.px2w(float(p[0]), float(p[1]))])
        hh = hier[0][hh][0]
    decks.append({'p': [round(v, 1) for p in ring for v in M18.px2w(float(p[0]), float(p[1]))], 'h': holes})
out['deck'] = decks; print('decks', len(decks), sum(len(d['p']) // 2 + sum(len(h) // 2 for h in d['h']) for d in decks), 'verts')
# ── 배
def boats_from(im, M, wmask, mp, minL):
    R, G, B = [im[..., k].astype(np.int16) for k in range(3)]; V = np.maximum(np.maximum(R, G), B); mn = np.minimum(np.minimum(R, G), B)
    k5 = max(3, int(round(1.1 / mp)) | 1)
    br = ((V > 120) & (V - mn < 70) & (wmask > 0)).astype(np.uint8); br = cv2.morphologyEx(br, cv2.MORPH_OPEN, np.ones((k5, k5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(br, 8); res = []
    for k in range(1, n):
        a = st[k, 4] * mp * mp
        if a < 10 or a > 9000: continue
        ys, xs2 = np.nonzero(lab[st[k, 1]:st[k, 1] + st[k, 3], st[k, 0]:st[k, 0] + st[k, 2]] == k)
        (cx, cy), (w_, h_), ang = cv2.minAreaRect(np.stack([xs2 + st[k, 0], ys + st[k, 1]], 1).astype(np.float32))
        if w_ < h_: w_, h_ = h_, w_; ang += 90
        L, Wd = w_ * mp, h_ * mp
        if L < minL or a / (L * Wd + 1e-6) < 0.5 or Wd < 1.6: continue
        ar = math.radians(ang); ux, uy = math.cos(ar), math.sin(ar)
        def emit(px, py, L2, W2, a2):
            x, z = M.px2w(px, py); res.append([round(x, 1), round(z, 1), round(L2, 1), round(W2, 1), round(a2 % math.pi, 3)])
        r = L / Wd
        if r >= 2.2: emit(cx, cy, L, Wd, ar)
        elif L > 28 and r >= 1.3:
            for s in (-0.25, 0.25): emit(cx - uy * Wd / mp * s, cy + ux * Wd / mp * s, L, Wd / 2 * 0.92, ar)
        else:
            kk = max(1, int(round(L / max(2.4, Wd / 3.2))))
            for j in range(kk):
                t = (j + 0.5) / kk - 0.5; emit(cx + ux * L / mp * t, cy + uy * L / mp * t, Wd, L / kk * 0.86, ar + math.pi / 2)
    return res
im19 = np.array(Image.open(raw + '/esri19.png').convert('RGB')); H19, W19 = im19.shape[:2]
x0, y0 = M18.ll2px(*M19.px2ll(0, 0)); x1, y1 = M18.ll2px(*M19.px2ll(W19, H19))
w19 = cv2.resize(water[int(y0):int(y1), int(x0):int(x1)], (W19, H19), interpolation=cv2.INTER_NEAREST); w19 = cv2.dilate(w19, np.ones((9, 9), np.uint8))
b19 = boats_from(im19, M19, w19, 0.2157, 5)
harb = cv2.dilate(water, np.ones((5, 5), np.uint8)) & (dist_l < 260).astype(np.uint8)
b18 = boats_from(im18, M18, harb, mpp, 7)
bx0, bz0 = M19.px2w(40, 40); bx1, bz1 = M19.px2w(W19 - 40, H19 - 40)
boats = b19 + [b for b in b18 if not (bx0 < b[0] < bx1 and bz0 < b[1] < bz1)]
out['boats'] = boats; print('boats', len(b19), len(boats))
def dmin_f(x, z): return float(np.sqrt(((TX - x) ** 2 + (TZ - z) ** 2).min()))
# ── 나무: 초록 마스크의 거리 변환 극대점
R, G, B = [im18[..., k].astype(np.int16) for k in range(3)]
green = ((G > R + 10) & (G > B + 14) & (G > 45)).astype(np.uint8)
bm = cv2.dilate((np.array(Image.open(raw + '/m_bld.png')) > 0).astype(np.uint8), np.ones((3, 3), np.uint8))
green[(bm > 0) | (water > 0)] = 0; green = cv2.morphologyEx(green, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
dt = cv2.distanceTransform(green, cv2.DIST_L2, 5); dts = cv2.GaussianBlur(dt, (0, 0), 2.0)
mx = cv2.dilate(dts, np.ones((15, 15), np.uint8)); ys, xs2 = np.nonzero((dts == mx) & (dt > 3.2))
trees = []
for y, x in zip(ys, xs2):
    wx, wz = M18.px2w(float(x), float(y)); r = min(7.0, dt[y, x] * mpp * 1.25 + 1.2); c = im18[y, x]
    trees.append([round(wx, 1), round(wz, 1), round(r, 1), int(c[1]) - int(c[0])])
# 넓은 숲은 격자로 채움
gbig = (dt * mpp > 6).astype(np.uint8); ys, xs2 = np.nonzero(gbig[::22, ::22])
rs = np.random.RandomState(5)
for y, x in zip(ys * 22, xs2 * 22):
    jx, jy = rs.randint(-8, 9, 2); wx, wz = M18.px2w(float(x + jx), float(y + jy)); trees.append([round(wx, 1), round(wz, 1), round(3.5 + rs.rand() * 2.5, 1), 30])
trees = [t for i, t in enumerate(trees) if dmin_f(t[0], t[1]) < 420 or (i * 7919) % 100 < (38 if dmin_f(t[0], t[1]) < 900 else 22)]
out['trees'] = trees; print('trees', len(trees))
# ── 건물
out['bld'] = json.load(open(raw + '/bld.json'))
out['coords'] = trk['coords']; out['elev'] = trk['elev']
import os; os.makedirs(repo + '/mc', exist_ok=True)
json.dump(out, open(repo + '/mc/monaco.json', 'w'), separators=(',', ':'), default=lambda o: round(float(o), 2)); print('json', os.path.getsize(repo + '/mc/monaco.json') // 1024, 'KB')
# ── 위성 텍스처: 바깥(3080 m, 2048px) + 중심(1040 m, 3072px)
def warp(im, M, half, N):
    g = np.linspace(-half, half, N); X, Z = np.meshgrid(g, g); lon = LON0 + X / KX; lat = LAT0 - Z / KZ
    px = ((lon + 180) / 360 * M.n - M.x0) * 256; py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * M.n - M.y0) * 256
    return cv2.remap(im, px.astype(np.float32), py.astype(np.float32), cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
o = warp(cv2.GaussianBlur(im18, (0, 0), 1.2), M18, 1540, 2048); Image.fromarray(o).save(repo + '/tex/monaco_sat.jpg', quality=80)
c = warp(im19, M19, 520, 3072); Image.fromarray(c).save(repo + '/tex/monaco_core.jpg', quality=82)
print('sat', os.path.getsize(repo + '/tex/monaco_sat.jpg') // 1024, os.path.getsize(repo + '/tex/monaco_core.jpg') // 1024, 'KB')
