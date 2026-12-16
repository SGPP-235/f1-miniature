# 새 서킷 데이터 묶음: 출발선 기준으로 돌린 중심선, 건물(지도 그림 윤곽 + 면적별 높이), 숲·나무(항공사진),
# 상대 고도 DEM, 먼 지형, 고저 키 → gp/<id>.json + 항공사진 텍스처 3장(tex/<id>_core|sat|far.jpg)
# usage: TRK=<id> python3 gp/build.py <repo>
import sys, os, json, math, base64, numpy as np, cv2
from PIL import Image
from shapely.geometry import Polygon, LineString, Point
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import *; from cfg import TR
Image.MAX_IMAGE_PIXELS = None
repo = sys.argv[1]; C = TR[TRK]; S = json.load(open(os.path.join(HERE := os.path.dirname(os.path.abspath(__file__)), 'start.json')))[TRK]
M18 = Mosaic(RAW + '/esri18.json'); M16 = Mosaic(RAW + '/esri16.json'); M13 = Mosaic(RAW + '/esri13.json'); MD = Mosaic(RAW + '/dem15.json'); MF = Mosaic(RAW + '/dem11.json')
# ── 중심선: 출발선 위치로 돌림(진행 방향 유지)
P = [ll2w(*c) for c in COORDS[:-1]]; sx, sz = M18.px2w(*S['px'])
best = (1e18, 0, 0)
for i in range(len(P)):
    a, b = P[i], P[(i + 1) % len(P)]; dx, dz = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dz * dz
    t = max(0, min(1, ((sx - a[0]) * dx + (sz - a[1]) * dz) / L2)); q = (a[0] + dx * t - sx) ** 2 + (a[1] + dz * t - sz) ** 2
    if q < best[0]: best = (q, i, t)
_, i, t = best; a, b = P[i], P[(i + 1) % len(P)]; st = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
R = [st] + [P[(i + 1 + k) % len(P)] for k in range(len(P))]
R = [p for k, p in enumerate(R) if k == 0 or math.hypot(p[0] - R[0][0], p[1] - R[0][1]) > 3 or k < len(R) - 1]
coords = [[round(v, 6) for v in w2ll(*p)] for p in R]
TP = R; line = LineString(TP + [TP[0]]); print('start offset m', round(math.sqrt(best[0]), 1), 'pts', len(coords), 'len', round(line.length))
# ── 고도(출발선 기준 상대 높이, 출발선 = 2 m)
def sample(arr, M, x, z):
    lon = LON0 + x / KX; lat = LAT0 - z / KZ
    px = ((lon + 180) / 360 * M.n - M.x0) * 256; py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * M.n - M.y0) * 256
    px = np.clip(px, 0, arr.shape[1] - 1.001); py = np.clip(py, 0, arr.shape[0] - 1.001)
    return cv2.remap(arr.astype(np.float32), px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR)
def dem(name):
    a = np.array(Image.open(RAW + f'/{name}.png').convert('RGB')).astype(np.float64); return (a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768).astype(np.float32)
D15 = cv2.GaussianBlur(dem('dem15'), (0, 0), 2.5); D11 = cv2.GaussianBlur(dem('dem11'), (0, 0), 1.2)
H0 = float(sample(D15, MD, np.array([[TP[0][0]]]), np.array([[TP[0][1]]]))[0, 0]) - 2.0
SZ = C['core'] * 2.6; NG = 421; xs = np.linspace(-SZ / 2, SZ / 2, NG); gx, gz = np.meshgrid(xs, xs)
h = sample(D15, MD, gx, gz) - H0
if C.get('dflat'): h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), C['dflat']) * C.get('escale', 1.0)   # 평지 도시(DEM의 나무·건물 높이를 지움)
out = {'lon0': LON0, 'lat0': LAT0, 'H0': H0, 'coords': coords}
out['dem'] = {'n': NG, 'S': SZ, 'b': base64.b64encode(np.clip((h + 60) * 20, 0, 65535).astype('<u2').tobytes()).decode()}
NF, SF = 121, C['far'] * 2.0; xf = np.linspace(-SF / 2, SF / 2, NF); fx, fz = np.meshgrid(xf, xf)
hf = sample(D11, MF, fx, fz) - H0
out['far'] = {'n': NF, 'S': SF, 'b': base64.b64encode(np.clip((hf + 60) * 20, 0, 65535).astype('<u2').tobytes()).decode()}
ty = sample(D15, MD, np.array([[p[0] for p in TP]]), np.array([[p[1] for p in TP]]))[0] - H0
# 트랙 고도는 길이 기준 가우시안으로 다듬음(DEM의 나무·건물 높이, 점 간격이 넓은 곳의 급경사 제거)
cum = np.concatenate([[0], np.cumsum([math.hypot(TP[(k + 1) % len(TP)][0] - TP[k][0], TP[(k + 1) % len(TP)][1] - TP[k][1]) for k in range(len(TP))])]); Ltot = cum[-1]
ss = np.arange(0, Ltot, 5.0); sx_ = np.interp(ss, cum, [p[0] for p in TP] + [TP[0][0]]); sz_ = np.interp(ss, cum, [p[1] for p in TP] + [TP[0][1]])
sh_ = sample(D15, MD, sx_[None, :], sz_[None, :])[0] - H0; sg = C.get('esig', 40) / 5.0; kk = np.arange(-int(4 * sg), int(4 * sg) + 1); kern = np.exp(-kk ** 2 / (2 * sg * sg)); kern /= kern.sum()
sm = np.array([np.dot(np.take(sh_, np.arange(j - kk[-1], j + kk[-1] + 1), mode='wrap'), kern) for j in range(len(ss))])
sm = (sm - sm[0]) * C.get('escale', 1.0) + 2.0; ty = np.interp(cum[:-1], ss, sm)
out['elev'] = [[k, round(float(ty[k]), 1)] for k in range(len(TP))]
print('dem rel', round(float(h.min()), 1), round(float(h.max()), 1), 'track', round(float(ty.min()), 1), round(float(ty.max()), 1), 'far', round(float(hf.min())), round(float(hf.max())))
# ── 건물: OSM 지도 그림(z17/18)의 건물 색 → 윤곽
oz = C['osmz']; MO = Mosaic(RAW + f'/osm{oz}.json'); om = np.array(Image.open(RAW + f'/osm{oz}.png').convert('RGB')).astype(np.int16)
near = lambda c, tol: (np.abs(om - np.array(c, np.int16)).sum(2) <= tol)
bld = near((217, 208, 201), 14).astype(np.uint8); k3 = np.ones((3, 3), np.uint8)
def fill_small(mask, maxarea):
    inv = (1 - mask).astype(np.uint8); n, lab, st_, _ = cv2.connectedComponentsWithStats(inv, 4)
    small = np.where(st_[:, 4] < maxarea)[0]; o = mask.copy(); o[np.isin(lab, small)] = 1; return o
bld = cv2.morphologyEx(fill_small(cv2.morphologyEx(bld, cv2.MORPH_CLOSE, k3), 160), cv2.MORPH_OPEN, k3)
mpp = (MO.px2w(1000, 0)[0] - MO.px2w(0, 0)[0]) / 1000
cs, hier = cv2.findContours(bld, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE); polys = []
for k, c in enumerate(cs):
    if hier[0][k][3] != -1: continue
    a = cv2.contourArea(c) * mpp * mpp
    if a < 18: continue
    ring = cv2.approxPolyDP(c, 1.1 if oz >= 18 else 0.8, True)[:, 0, :]
    if len(ring) < 3: continue
    p = Polygon([MO.px2w(float(q[0]) + 0.5, float(q[1]) + 0.5) for q in ring])
    if not p.is_valid: p = p.buffer(0)
    for g in (p.geoms if hasattr(p, 'geoms') else [p]):
        if g.geom_type == 'Polygon' and g.area > 18: polys.append(g)
corridor = line.buffer(14, cap_style=2); IMG = lambda n: next(f for f in (RAW + '/' + n.replace('esri', 'wb') + '.png', RAW + f'/{n}_dc.png', RAW + f'/{n}.png') if os.path.exists(f))   # 구름 없는 과거판(wb), 구름을 지운 사진(_dc), 원본 순
im18 = np.array(Image.open(IMG('esri18')).convert('RGB'))
res = []; ST = C.get('style', {})
for k, g in enumerate(polys):
    if g.intersects(corridor):
        g = g.difference(corridor)
        if g.is_empty or g.geom_type != 'Polygon' or g.area < 25: continue
    g = g.simplify(0.5)
    pts = np.array([M18.w2px(x, z) for x, z in g.exterior.coords], np.int32); x0, y0 = np.maximum(pts.min(0), 0); x1, y1 = pts.max(0)
    if x1 <= x0 or y1 <= y0 or x0 >= im18.shape[1] - 1 or y0 >= im18.shape[0] - 1: continue   # 사진 범위 밖
    mk = np.zeros((max(1, y1 - y0 + 1), max(1, x1 - x0 + 1)), np.uint8); cv2.fillPoly(mk, [pts - [x0, y0]], 1); sub = im18[y0:y1 + 1, x0:x1 + 1]; mk = mk[:sub.shape[0], :sub.shape[1]]
    px = sub[mk > 0]; med = np.median(px, 0) if len(px) > 3 else np.array([150, 150, 150])
    red = ((px[:, 0].astype(int) - px[:, 2] > 28) & (px[:, 0].astype(int) > px[:, 1] + 8)).mean() if len(px) > 3 else 0
    a = g.area; hv = ((k * 2654435761) % 1000) / 1000; tile = red > 0.35 and a < 1200
    h = (5.5 + 2.5 * hv) if a < 140 else (6.5 + 3.5 * hv) if a < 450 else (8 + 5 * hv) if a < 2500 else (10 + 6 * hv)
    h *= ST.get('hmul', 1.0)
    ring = list(g.exterior.coords)[:-1]
    if not g.exterior.is_ccw: ring = ring[::-1]
    lo, hi = 0.0, 40.0
    for _ in range(12):
        mm = (lo + hi) / 2
        if g.buffer(-mm).is_empty: hi = mm
        else: lo = mm
    res.append({'p': [round(v, 1) for xy in ring for v in xy], 'h': round(h, 1), 'r': 1 if tile else 0, 'c': [int(v) for v in med], 'ir': round(lo, 1), 'a': round(a), 'o': 0, 'k': 1})
print('buildings', len(res), 'tile', sum(r['r'] for r in res))
# ── 숲·나무: 항공사진의 짙은 초록(밭·잔디보다 어둡고 거친 곳)
r_, g_, b_ = [im18[..., k].astype(np.int16) for k in range(3)]
lum = (r_ + g_ + b_) / 3; gray = cv2.cvtColor(im18, cv2.COLOR_RGB2GRAY).astype(np.float32)
var = cv2.GaussianBlur(gray * gray, (0, 0), 2.5) - cv2.GaussianBlur(gray, (0, 0), 2.5) ** 2
veg = ((g_ > r_ + 4) & (g_ >= b_) & (lum < C.get('vlum', 92)) & (var > C.get('vvar', 60))).astype(np.uint8)
veg = cv2.morphologyEx(veg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); veg = cv2.morphologyEx(veg, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
bm = np.zeros(veg.shape, np.uint8)
for r in res:
    pts = np.array([M18.w2px(r['p'][k], r['p'][k + 1]) for k in range(0, len(r['p']), 2)], np.int32); cv2.fillPoly(bm, [pts], 1)
veg[bm > 0] = 0
mpp18 = (M18.px2w(1000, 0)[0] - M18.px2w(0, 0)[0]) / 1000; step = max(1, int(round(C.get('tstep', 6.5) / mpp18)))
ys, xs_ = np.mgrid[step // 2:veg.shape[0]:step, step // 2:veg.shape[1]:step]; rng = np.random.default_rng(7)
jx = np.clip(xs_ + rng.integers(-step // 2, step // 2 + 1, xs_.shape), 0, veg.shape[1] - 1); jy = np.clip(ys + rng.integers(-step // 2, step // 2 + 1, ys.shape), 0, veg.shape[0] - 1)
sel = veg[jy, jx] > 0; trees = []
from shapely.prepared import prep
for py, px_ in zip(jy[sel], jx[sel]):
    x, z = M18.px2w(float(px_), float(py)); dl = line.distance(Point(x, z))
    if dl < 13 or dl > C.get('tmax', 900): continue
    trees.append([round(x, 1), round(z, 1), round(2.6 + rng.random() * 1.6, 1), 0])
if len(trees) > C.get('tcap', 16000):
    idx = rng.choice(len(trees), C.get('tcap', 16000), replace=False); trees = [trees[i] for i in sorted(idx)]
print('trees', len(trees))
out['bld'] = res; out['trees'] = trees
json.dump(out, open(f'{repo}/gp/{TRK}.json', 'w'), separators=(',', ':'))
# ── 텍스처: 핵심(esri18), 중간(esri16), 먼 곳(esri13)
def tex(M, img, half, size, path, q):
    xs = np.linspace(-half, half, size); gx, gz = np.meshgrid(xs, xs); ch = [sample(img[..., k], M, gx, gz) for k in range(3)]
    Image.fromarray(np.clip(np.stack(ch, -1), 0, 255).astype(np.uint8)).save(path, quality=q)
pre = {'silverstone': 'gb', 'mexico': 'mx', 'austria': 'at'}[TRK]
tex(M18, im18, C['core'], 4096, f'{repo}/tex/{pre}_core.jpg', 86)
tex(M16, np.array(Image.open(IMG('esri16')).convert('RGB')), C['mid'], 2048, f'{repo}/tex/{pre}_sat.jpg', 86)
tex(M13, np.array(Image.open(IMG('esri13')).convert('RGB')), C['far'], 1024, f'{repo}/tex/{pre}_far.jpg', 86)
print('done')
