# 라스베이거스 데이터 묶음: 건물(옛 지도 높이 + 지도 그림 윤곽), 물, 나무·야자수, 상대 고도 DEM, 먼 지형 → lv/lasvegas.json + 항공사진 텍스처 3장
# usage: python3 lv/build_lv.py <rawdir> <repo>
import sys, json, math, base64, numpy as np, cv2
from PIL import Image
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from geo import *
Image.MAX_IMAGE_PIXELS = None
raw, repo = sys.argv[1], sys.argv[2]
M18 = Mosaic(raw + '/esri18.json'); M16 = Mosaic(raw + '/esri16.json'); M13 = Mosaic(raw + '/esri13.json'); MD = Mosaic(raw + '/dem15.json'); MF = Mosaic(raw + '/dem12.json')
SC = 0.9984534480047642          # 페이지 d.geo.sc (옛 건물 오프셋에 곱해져 있음)
TRK = json.load(open(raw + '/trk.json')); TP = [ll2w(*c) for c in TRK['coords']]
def valid(p): return p if p.is_valid else p.buffer(0)
# ── 건물: 옛 지도 목록(높이 있음) 먼저, 지도 그림 윤곽은 겹치지 않는 부분만
old = json.load(open(raw + '/old_osm.json'))['bld']; vec = json.load(open(raw + '/vec_bld.json'))
A = []
for lon, lat, h, fl, rc in old:
    cx, cz = ll2w(lon, lat); pts = [(cx + fl[k] / SC, cz + fl[k + 1] / SC) for k in range(0, len(fl), 2)]
    if len(pts) >= 3:
        p = valid(Polygon(pts))
        for g in (p.geoms if hasattr(p, 'geoms') else [p]):
            if g.area > 12: A.append((g, None if h == 18 else float(h)))
U = unary_union([a[0] for a in A]); added = 0
for b in vec['bld']:
    p = valid(Polygon(b['p'], b['h']))
    if p.is_empty: continue
    q = p.difference(U.buffer(0.8)) if p.intersects(U) else p
    for g in (q.geoms if hasattr(q, 'geoms') else [q]):
        g = g.buffer(-0.8).buffer(0.8)
        for g2 in (g.geoms if hasattr(g, 'geoms') else [g]):
            if g2.area > 30: A.append((g2, None)); added += 1
print('old', len(old), 'raster-added', added, 'total', len(A))
# 트랙 회랑 깎기
line = LineString(TP + [TP[0]]); corridor = line.buffer(11.5, cap_style=2)
out = []
for p, h in A:
    q = p.difference(corridor) if p.intersects(corridor) else p
    for g in (q.geoms if hasattr(q, 'geoms') else [q]):
        if g.area < 25 or g.geom_type != 'Polygon': continue
        out.append((g.simplify(0.4), h))
print('after corridor', len(out))
im = np.array(Image.open(raw + '/esri18.png').convert('RGB'))
MAN = json.load(open(__file__.rsplit('/', 1)[0] + '/landmarks.json'))
res = []
for i, (g, h) in enumerate(out):
    pts = np.array([M18.w2px(x, z) for x, z in g.exterior.coords], np.int32); x0, y0 = np.maximum(pts.min(0), 0); x1, y1 = pts.max(0)
    mk = np.zeros((y1 - y0 + 1, x1 - x0 + 1), np.uint8); cv2.fillPoly(mk, [pts - [x0, y0]], 1); sub = im[y0:y1 + 1, x0:x1 + 1]; mk = mk[:sub.shape[0], :sub.shape[1]]
    px = sub[mk > 0]; med = np.median(px, 0) if len(px) > 3 else np.array([150, 150, 150])
    red = ((px[:, 0].astype(int) - px[:, 2] > 30) & (px[:, 0].astype(int) > px[:, 1] + 10)).mean() if len(px) > 3 else 0
    a = g.area; hv = ((i * 2654435761) % 1000) / 1000; tile = red > 0.4 and a < 1500
    c = g.centroid; lon, lat = w2ll(c.x, c.y)
    for m in MAN:
        if g.contains(Point(*ll2w(m[0], m[1]))): h = float(m[2])
    if h is None:   # 높이 정보가 없는 건물: 면적으로 추정(라스베이거스는 저층 + 큰 포디엄)
        h = (5.5 + 2.5 * hv) if tile else (6 + 4 * hv) if a < 400 else (9 + 6 * hv) if a < 3000 else (14 + 8 * hv)
    ring = list(g.exterior.coords)[:-1]
    if not g.exterior.is_ccw: ring = ring[::-1]
    lo, hi = 0.0, 40.0
    for _ in range(12):
        mm = (lo + hi) / 2
        if g.buffer(-mm).is_empty: hi = mm
        else: lo = mm
    res.append({'p': [round(v, 1) for xy in ring for v in xy], 'h': round(h, 1), 'r': 1 if tile else 0, 'c': [int(v) for v in med], 'ir': round(lo, 1), 'a': round(a), 'o': 0, 'k': 1})
hs = np.array([r['h'] for r in res]); print('heights', np.percentile(hs, [25, 50, 75, 90, 97, 99.5]).round(1), 'max', hs.max(), 'tile', sum(r['r'] for r in res))
# ── 물(벨라지오 호수, 수영장): 지도 물 다각형
water = []
for w in vec['water']:
    p = valid(Polygon(w['p'], w['h']))
    for g in (p.geoms if hasattr(p, 'geoms') else [p]):
        if g.area > 150: water.append([round(v, 1) for xy in list(g.exterior.coords)[:-1] for v in xy])
print('water', len(water), sorted([round(Polygon(np.reshape(w, (-1, 2))).area) for w in water])[-5:])
# ── 나무·야자수: 항공사진 초록 덩어리(트랙과 건물 위 제외)
r_, g_, b_ = [im[..., k].astype(np.int16) for k in range(3)]
veg = ((g_ > r_ + 12) & (g_ > b_ + 6) & (g_ < 140) & (r_ < 115)).astype(np.uint8)
veg = cv2.morphologyEx(veg, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
n, lab, st, cen = cv2.connectedComponentsWithStats(veg, 8); mpp = 0.4824
bm = np.zeros(veg.shape, np.uint8)
for r in res:
    pts = np.array([M18.w2px(r['p'][k], r['p'][k + 1]) for k in range(0, len(r['p']), 2)], np.int32); cv2.fillPoly(bm, [pts], 1)
trees = []
for k in range(1, n):
    ar = st[k, 4] * mpp * mpp
    if ar < 2.5 or ar > 260: continue
    cx, cy = cen[k]
    if bm[int(cy), int(cx)]: continue
    x, z = M18.px2w(cx, cy)
    dl = line.distance(Point(x, z))
    if dl < 12 or dl > 420: continue
    rad = math.sqrt(ar / math.pi)
    if ar > 60:   # 큰 덩어리는 여러 그루로
        ys, xs = np.where(lab[st[k, 1]:st[k, 1] + st[k, 3], st[k, 0]:st[k, 0] + st[k, 2]] == k)
        for _ in range(int(ar // 30)):
            j = np.random.randint(len(xs)); x, z = M18.px2w(st[k, 0] + xs[j], st[k, 1] + ys[j]); trees.append([round(x, 1), round(z, 1), 2.8, 0])
        continue
    trees.append([round(x, 1), round(z, 1), round(rad, 1), 1 if rad < 2.6 else 0])
print('trees', len(trees), 'palms', sum(t[3] for t in trees))
# ── 고도: 출발선 기준 상대 높이
dem = np.load(raw + '/dem15.npy'); H0 = None
def sample(arr, M, x, z):
    lon = LON0 + x / KX; lat = LAT0 - z / KZ
    px = ((lon + 180) / 360 * M.n - M.x0) * 256; py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * M.n - M.y0) * 256
    px = np.clip(px, 0, arr.shape[1] - 1.001); py = np.clip(py, 0, arr.shape[0] - 1.001)
    return cv2.remap(arr.astype(np.float32), px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR)
demb = cv2.GaussianBlur(dem, (0, 0), 3)
x0_, z0_ = TP[0]; H0 = float(sample(demb, MD, np.array([[x0_]]), np.array([[z0_]]))[0, 0]) - 2.0
SZ, NG = 4200.0, 421; xs = np.linspace(-SZ / 2, SZ / 2, NG); gx, gz = np.meshgrid(xs, xs)
h = sample(demb, MD, gx, gz) - H0
out = {'lon0': LON0, 'lat0': LAT0, 'H0': H0}
out['dem'] = {'n': NG, 'S': SZ, 'b': base64.b64encode(np.clip((h + 60) * 20, 0, 65535).astype('<u2').tobytes()).decode()}
NF, SF = 121, 26000.0; xf = np.linspace(-SF / 2, SF / 2, NF); fx, fz = np.meshgrid(xf, xf)
hf = sample(cv2.GaussianBlur(np.load(raw + '/dem12.npy'), (0, 0), 1.5), MF, fx, fz) - H0
out['far'] = {'n': NF, 'S': SF, 'b': base64.b64encode(np.clip((hf + 60) * 20, 0, 65535).astype('<u2').tobytes()).decode()}
print('dem rel', h.min(), h.max(), 'far', hf.min(), hf.max())
# 트랙 고저 키(좌표 번호, m)
ty = sample(demb, MD, np.array([[p[0] for p in TP]]), np.array([[p[1] for p in TP]]))[0] - H0
el = [[k, round(float(ty[k]), 1)] for k in range(0, len(TP), 3)]
out['elev'] = el; out['bld'] = res; out['water'] = water; out['trees'] = trees
json.dump(out, open(repo + '/lv/lasvegas.json', 'w'), separators=(',', ':'))
# ── 텍스처: 핵심 ±1100 m(4096), 중간 ±2600 m(2048), 먼 곳 ±13000 m(1024)
def tex(M, img, half, size, path, q):
    xs = np.linspace(-half, half, size); gx, gz = np.meshgrid(xs, xs); ch = [sample(img[..., k], M, gx, gz) for k in range(3)]
    Image.fromarray(np.clip(np.stack(ch, -1), 0, 255).astype(np.uint8)).save(path, quality=q)
tex(M18, im, 1100, 4096, repo + '/tex/lv_core.jpg', 86)
tex(M16, np.array(Image.open(raw + '/esri16.png').convert('RGB')), 2600, 2048, repo + '/tex/lv_sat.jpg', 86)
tex(M13, np.array(Image.open(raw + '/esri13.png').convert('RGB')), 13000, 1024, repo + '/tex/lv_far.jpg', 86)
print('done')
