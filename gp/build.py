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
if C.get('rev'): P = P[::-1]   # 공개 중심선이 실제 진행 방향과 반대인 서킷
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
oz = C['osmz']; MO = Mosaic(RAW + f'/osm{oz}.json'); om = np.array(Image.open(RAW + f'/osm{oz}.png').convert('RGB')).astype(np.int16)
WM = None
if C.get('water'):   # 바다·운하·마리나: 지도 그림의 물 색
    WM = (np.abs(om - np.array((170, 211, 223), np.int16)).sum(2) <= 20).astype(np.uint8)
    lab = ((om[..., 2] - om[..., 0] >= 12) & (om[..., 2] >= om[..., 1]) & (om[..., 0] > 150)) | ((om[..., 2] - om[..., 0] > 60) & (om[..., 2] > 180))   # 물 위에 쓰인 지명 글자(파란 글씨와 흰 테두리)는 땅이 아님
    WM = (WM | (lab & (cv2.dilate(WM, np.ones((25, 25), np.uint8)) > 0)).astype(np.uint8)); WM = cv2.morphologyEx(WM, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); WM = cv2.morphologyEx(WM, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(np.float32)   # 잔교·폰툰(좁은 땅)은 물로: 사진이 수면 위에 그대로 보임
    for poly in C.get('dry', []): cv2.fillPoly(WM, [np.array([MO.w2px(x, z) for x, z in poly], np.int32)], 0)   # 지도에는 물이지만 사진에서는 덱·부지인 곳(조정 경기장 위에 지은 패독)
    IN = np.ones_like(WM); IN[0, :] = IN[-1, :] = IN[:, 0] = IN[:, -1] = 0   # 지도 그림 범위 밖(가장자리 화소가 늘어나는 곳)은 물로 보지 않음
    ins = sample(IN, MO, gx, gz) > 0.99; wd = ((sample(WM, MO, gx, gz) > 0.5) & ins) | (~ins & (sample(D15, MD, gx, gz) < 0.5))   # 지도 범위 밖은 해발 고도로
    if C.get('via'):   # 고가도로 밑은 양옆이 물이면 물로(지도 그림의 다리가 둑처럼 솟지 않게)
        vm = np.zeros((NG, NG), np.uint8); cs = SZ / (NG - 1)
        for v in C['via']:
            pts = np.array([[(p[0] + SZ / 2) / cs, (p[1] + SZ / 2) / cs] for p in v['p']]); cv2.polylines(vm, [np.round(pts).astype(np.int32)], False, 1, max(1, int(round((v['w'] + 12) / cs))))
        near = cv2.dilate((wd & (vm == 0)).astype(np.uint8), np.ones((9, 9), np.uint8)); wd = wd | ((vm > 0) & (near > 0))
    h = np.where(wd, -5.0, np.maximum(h, 0.6)); print('water cells', int(wd.sum()))   # 물은 깊게: 해안 경사면이 수면 위로 거의 안 보이게
out = {'lon0': LON0, 'lat0': LAT0, 'H0': H0, 'coords': coords}
out['dem'] = {'n': NG, 'S': SZ, 'b': base64.b64encode(np.clip((h + 60) * 20, 0, 65535).astype('<u2').tobytes()).decode()}
NF, SF = 121, C['far'] * 2.0; xf = np.linspace(-SF / 2, SF / 2, NF); fx, fz = np.meshgrid(xf, xf)
hf = sample(D11, MF, fx, fz) - H0
if C.get('farSea') is not None: hf = np.where(hf + H0 < C['farSea'], -6.0, np.maximum(hf, 0.8))   # 먼 지형: 해발 0 근처는 바다, 낮은 매립지는 수면 위로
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
    holes = []
    if C.get('bsplit') and a > C['bsplit']:   # 큰 건물은 안마당(구멍)도 살림
        j = hier[0][k][2]
        while j != -1:
            if cv2.contourArea(cs[j]) * mpp * mpp > 150:
                hr = cv2.approxPolyDP(cs[j], 0.8, True)[:, 0, :]
                if len(hr) >= 3: holes.append([MO.px2w(float(q[0]) + 0.5, float(q[1]) + 0.5) for q in hr])
            j = hier[0][j][0]
    p = Polygon([MO.px2w(float(q[0]) + 0.5, float(q[1]) + 0.5) for q in ring], holes)
    if not p.is_valid: p = p.buffer(0)
    for g in (p.geoms if hasattr(p, 'geoms') else [p]):
        if g.geom_type == 'Polygon' and g.area > 18: polys.append(g)
corridor = line.buffer(14, cap_style=2); IMG = lambda n: next(f for f in (RAW + '/' + n.replace('esri', 'wb') + '.png', RAW + f'/{n}_dc.png', RAW + f'/{n}.png') if os.path.exists(f))   # 구름 없는 과거판(wb), 구름을 지운 사진(_dc), 원본 순
im18 = np.array(Image.open(IMG('esri18')).convert('RGB'))
res = []; ST = C.get('style', {})
def split_big(g):   # 큰 건물 덩어리(전시장 단지처럼 여러 동이 붙은 윤곽): 트랙 둘레를 잘라 내고, 구멍이 없고 작아질 때까지 반으로 나눔
    from shapely.geometry import box
    done, stack = [], [g]
    while stack:
        q = stack.pop()
        if q.is_empty: continue
        if q.geom_type != 'Polygon': stack.extend(x for x in getattr(q, 'geoms', []) if x.geom_type == 'Polygon'); continue
        if q.area < 30: continue
        if len(q.interiors) == 0 and q.area < C.get('bsplitMax', 3600): done.append(q); continue
        x0, y0, x1, y1 = q.bounds
        if x1 - x0 > y1 - y0: m_ = (x0 + x1) / 2; stack += [q.intersection(box(x0 - 1, y0 - 1, m_, y1 + 1)), q.intersection(box(m_, y0 - 1, x1 + 1, y1 + 1))]
        else: m_ = (y0 + y1) / 2; stack += [q.intersection(box(x0 - 1, y0 - 1, x1 + 1, m_)), q.intersection(box(x0 - 1, m_, x1 + 1, y1 + 1))]
    return done
work = []
for k, g in enumerate(polys):
    if C.get('bsplit') and g.area > C['bsplit']: work += [(k, q, g.area) for q in split_big(g.difference(line.buffer(C.get('bcut', 22), cap_style=2)))]
    else: work.append((k, g, None))
for k, g, pa in work:
    if g.intersects(corridor):
        g = g.difference(corridor)
        if g.is_empty or g.geom_type != 'Polygon' or g.area < 25: continue
    g = g.simplify(0.5)
    if C.get('bfar') and line.distance(g) > C['bfar'][0]:   # 트랙에서 먼 건물: 작은 것은 빼고 윤곽도 굵게만(멀리서는 사진과 덩어리만 보임)
        if g.area < C['bfar'][1]: continue
        g2 = g.simplify(C['bfar'][2]); g = g2 if g2.geom_type == 'Polygon' and not g2.is_empty and g2.is_valid else g
    pts = np.array([M18.w2px(x, z) for x, z in g.exterior.coords], np.int32); x0, y0 = np.maximum(pts.min(0), 0); x1, y1 = pts.max(0)
    if x1 <= x0 or y1 <= y0 or x0 >= im18.shape[1] - 1 or y0 >= im18.shape[0] - 1: continue   # 사진 범위 밖
    mk = np.zeros((max(1, y1 - y0 + 1), max(1, x1 - x0 + 1)), np.uint8); cv2.fillPoly(mk, [pts - [x0, y0]], 1); sub = im18[y0:y1 + 1, x0:x1 + 1]; mk = mk[:sub.shape[0], :sub.shape[1]]
    px = sub[mk > 0]; med = np.median(px, 0) if len(px) > 3 else np.array([150, 150, 150])
    red = ((px[:, 0].astype(int) - px[:, 2] > 28) & (px[:, 0].astype(int) > px[:, 1] + 8)).mean() if len(px) > 3 else 0
    if C.get('bgreen') and len(px) > 3 and ((px[:, 1].astype(int) > px[:, 0] + 5) & (px[:, 1].astype(int) > px[:, 2] + 5)).mean() > C['bgreen']: continue   # 지도에는 있지만 사진에서는 풀밭인 윤곽(사진보다 나중에 지은 건물)은 뺌
    a = pa or g.area; hv = ((k * 2654435761) % 1000) / 1000; tile = red > 0.35 and a < 1200
    h = (5.5 + 2.5 * hv) if a < 140 else (6.5 + 3.5 * hv) if a < 450 else (8 + 5 * hv) if a < 2500 else (10 + 6 * hv)
    h *= ST.get('hmul', 1.0)
    ring = list(g.exterior.coords)[:-1]
    if not g.exterior.is_ccw: ring = ring[::-1]
    lo, hi = 0.0, 40.0
    for _ in range(12):
        mm = (lo + hi) / 2
        if g.buffer(-mm).is_empty: hi = mm
        else: lo = mm
    res.append({'p': [round(v, 1) for xy in ring for v in xy], 'h': round(h, 1), 'r': 1 if tile else 0, 'c': [int(v) for v in med], 'ir': round(lo, 1), 'a': round(a), 'o': 0, 'k': 1}); 
    if pa: res[-1]['g'] = k
if C.get('shadow'):   # 고층 도시: 항공사진 그림자 길이로 높이(그림자 쪽 변에서 해 반대 방향 광선의 어두운 구간)
    SH = C['shadow']; az = math.radians(SH['az']); sx_, sy_ = math.sin(az), -math.cos(az); dark = im18.max(2) < SH.get('dark', 55); Hh, Wh = dark.shape
    lab = np.zeros((Hh, Wh), np.int32); rings = []
    for k, r in enumerate(res):
        p = r['p']; pts = np.array([M18.w2px(p[i], p[i + 1]) for i in range(0, len(p), 2)], np.int32); cv2.fillPoly(lab, [pts], k + 1); rings.append(pts.astype(float))
    m18 = M18.px2w(1, 0)[0] - M18.px2w(0, 0)[0]; nest = 0
    for k, r in enumerate(res):
        if r['a'] < 300 or r['r']: continue
        ring = rings[k]; cx, cy = ring.mean(0); Ls = []
        for a, c in zip(ring, np.roll(ring, -1, 0)):
            ex, ey = c - a; el = math.hypot(ex, ey)
            if el < 3: continue
            nx, ny = ey / el, -ex / el
            if nx * ((a[0] + c[0]) / 2 - cx) + ny * ((a[1] + c[1]) / 2 - cy) < 0: nx, ny = -nx, -ny
            if nx * sx_ + ny * sy_ < 0.3: continue
            for t in np.arange(1.5, el - 1, 3.0):
                x0, y0 = a[0] + ex / el * t + sx_ * 2, a[1] + ey / el * t + sy_ * 2; first = -1; L = 0; gap = 0
                for s_ in range(0, 700):
                    xi, yi = int(x0 + sx_ * s_), int(y0 + sy_ * s_)
                    if xi < 0 or yi < 0 or xi >= Wh or yi >= Hh: break
                    if lab[yi, xi] == k + 1: continue
                    if dark[yi, xi]:
                        if first < 0: first = s_
                        L = s_ - first + (first if first < 6 else 0); gap = 0
                    else:
                        gap += 1
                        if (first >= 0 and gap > 4) or (first < 0 and s_ > 8): break
                Ls.append(L)
        if len(Ls) < 3: continue
        est = SH['k'] * m18 * (0.35 * np.percentile(Ls, 75) + 0.65 * np.percentile(Ls, 90))
        if est > r['h'] + 8: r['h'] = round(min(SH['cap'], est), 1); nest += 1
    # 넓은 윤곽(포디엄 + 탑): 큰 단지 전체를 탑 높이로 세우면 거대한 벽이 되므로 가운데만 탑, 나머지는 낮은 포디엄
    extra = []
    for r in res:
        if r['a'] < 6000 or r['h'] < 60: continue
        p = r['p']; g = Polygon([(p[i], p[i + 1]) for i in range(0, len(p), 2)]); tgt = min(2600.0, r['a'] * 0.3); lo_, hi_ = 0.0, r['ir']
        for _ in range(14):
            m = (lo_ + hi_) / 2; t = g.buffer(-m, join_style=2)
            if t.is_empty or t.area < tgt: hi_ = m
            else: lo_ = m
        t = g.buffer(-lo_, join_style=2)
        if t.geom_type != 'Polygon' or t.is_empty: continue
        t = t.simplify(0.8); ring = list(t.exterior.coords)[:-1]
        if not t.exterior.is_ccw: ring = ring[::-1]
        extra.append({**r, 'p': [round(v, 1) for xy in ring for v in xy], 'a': round(t.area), 'ir': round(min(r['ir'], 12), 1)}); r['h'] = round(18 + 10 * (r['a'] % 7) / 7, 1)
    res += extra; print('podium+tower', len(extra))
    print('shadow heights', nest, 'over 100 m', sum(1 for r in res if r['h'] > 100))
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
for sf in C.get('soften', []):   # 다듬은 부지에는 사진에 나무가 없으므로 작은 숲을 흩어 심음(트랙에서 22 m 이상)
    pg = Polygon(sf['poly']); bx0, bz0, bx1, bz1 = pg.bounds; rt = np.random.default_rng(23); nt = 0
    for _ in range(sf.get('groves', 0)):
        cx_, cz_ = rt.uniform(bx0, bx1), rt.uniform(bz0, bz1)
        for _ in range(int(rt.integers(5, 16))):
            x, z = cx_ + rt.normal(0, 14), cz_ + rt.normal(0, 14)
            if pg.contains(Point(x, z)) and line.distance(Point(x, z)) > 22: trees.append([round(x, 1), round(z, 1), round(2.2 + rt.random() * 1.4, 1), 0]); nt += 1
    print('planted', nt)
print('tree candidates', len(trees))
if len(trees) > C.get('tcap', 16000):
    pw = None
    if C.get('tnear'):   # 숲속 서킷: 트랙 가까운 나무를 먼저 남김(멀수록 성기게)
        dl = np.array([line.distance(Point(t[0], t[1])) for t in trees]); pw = np.clip(1.0 - (dl - C['tnear']) / (C.get('tmax', 900) - C['tnear']) * 0.75, 0.25, 1.0); pw /= pw.sum()
    idx = rng.choice(len(trees), C.get('tcap', 16000), replace=False, p=pw); trees = [trees[i] for i in sorted(idx)]
print('trees', len(trees))
out['bld'] = res; out['trees'] = trees
if WM is not None:   # 배: 물 위의 밝은 덩어리(모나코와 같은 방식)
    Hh, Ww = im18.shape[:2]; lon_c = (np.arange(Ww) / 256 + M18.x0) / M18.n * 360 - 180; lat_r = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * (np.arange(Hh) / 256 + M18.y0) / M18.n))))
    mxp = ((lon_c + 180) / 360 * MO.n - MO.x0) * 256; myp = ((1 - np.arcsinh(np.tan(np.radians(lat_r))) / np.pi) / 2 * MO.n - MO.y0) * 256
    w18 = cv2.remap(WM, np.broadcast_to(mxp[None, :], (Hh, Ww)).astype(np.float32), np.broadcast_to(myp[:, None], (Hh, Ww)).astype(np.float32), cv2.INTER_NEAREST)
    w18 = cv2.dilate((w18 > 0.5).astype(np.uint8), np.ones((7, 7), np.uint8))
    nw_, lw_, sw_, _ = cv2.connectedComponentsWithStats(w18, 8); wbig = (sw_[:, 4] * mpp18 * mpp18 > 60000)[lw_]; wbig[lw_ == 0] = False
    def boats_from(im, M, wmask, mp, minL):
        R_, G_, B_ = [im[..., k].astype(np.int16) for k in range(3)]; V = np.maximum(np.maximum(R_, G_), B_); mn = np.minimum(np.minimum(R_, G_), B_)
        k5 = max(3, int(round(1.1 / mp)) | 1)
        br = ((V > 120) & (V - mn < 70) & (wmask > 0)).astype(np.uint8); br = cv2.morphologyEx(br, cv2.MORPH_OPEN, np.ones((k5, k5), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(br, 8); rs = []
        for k in range(1, n):
            a = st[k, 4] * mp * mp
            if a < 10 or a > 9000: continue
            ys, xs2 = np.nonzero(lab[st[k, 1]:st[k, 1] + st[k, 3], st[k, 0]:st[k, 0] + st[k, 2]] == k)
            (cx, cy), (w_, h_), ang = cv2.minAreaRect(np.stack([xs2 + st[k, 0], ys + st[k, 1]], 1).astype(np.float32))
            if w_ < h_: w_, h_ = h_, w_; ang += 90
            L, Wd = w_ * mp, h_ * mp
            if L < minL or a / (L * Wd + 1e-6) < 0.5 or Wd < 1.6 or L / Wd < 1.8 or L / Wd > 9: continue   # 길쭉하기만 한 것은 잔교
            if wbig is not None and not wbig[min(Hh - 1, int(cy)), min(Ww - 1, int(cx))]: continue   # 연못·수로처럼 작은 물 위의 밝은 덩어리는 배가 아님
            x, z = M.px2w(cx, cy); rs.append([round(x, 1), round(z, 1), round(L, 1), round(Wd, 1), round(math.radians(ang) % math.pi, 3)])
        return rs
    out['boats'] = boats_from(im18, M18, w18, mpp18, 6); print('boats', len(out['boats']))
if C.get('lamps'):   # 가로등: 지도 그림의 도로 색(간선·일반 도로) 가운데를 약 30 m 간격으로. 밤 풍경의 도시 불빛과 바닥 조명에 씀
    rc = lambda c, t: (np.abs(om - np.array(c, np.int16)).sum(2) <= t)
    big = rc((232, 146, 162), 24) | rc((249, 178, 156), 22) | rc((252, 214, 164), 22); small = rc((247, 250, 191), 18) | rc((255, 255, 255), 6)
    road = cv2.morphologyEx((big | small).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); dt = cv2.distanceTransform(road, cv2.DIST_L2, 3) * mpp
    cell = max(4, int(round(C.get('lampStep', 30) / mpp))); Hh, Ww = road.shape; lamps = []; R2 = C.get('lampR', 2600)
    for y0 in range(0, Hh - cell, cell):
        blk = dt[y0:y0 + cell]
        for x0 in range(0, Ww - cell, cell):
            sub = blk[:, x0:x0 + cell]; k = int(sub.argmax()); v = float(sub.flat[k])
            if v < 2.6: continue
            py, px = y0 + k // cell, x0 + k % cell; x, z = MO.px2w(px + 0.5, py + 0.5)
            if x * x + z * z > R2 * R2 or line.distance(Point(x, z)) < 30: continue
            lamps.append([round(x, 1), round(z, 1), 2 if big[py, px] else 1])
    out['lamps'] = lamps; print('lamps', len(lamps), 'highway', sum(1 for l in lamps if l[2] == 2))
if C.get('via'): out['via'] = [{'w': v['w'], 'p': [list(p) for p in v['p']]} for v in C['via']]
if C.get('mirror'):   # 거울 서킷(피트가 진행 방향 왼쪽): 자료 전체를 좌우로 뒤집어 저장. 페이지가 마지막 화면을 다시 뒤집어 보여 줌
    out['mir'] = 1; out['coords'] = [[round(2 * LON0 - c[0], 6), c[1]] for c in out['coords']]
    for key in ('dem', 'far'):
        n_ = out[key]['n']; a_ = np.frombuffer(base64.b64decode(out[key]['b']), '<u2').reshape(n_, n_)[:, ::-1]; out[key]['b'] = base64.b64encode(np.ascontiguousarray(a_).tobytes()).decode()
    for r in out['bld']:
        q = r['p']; ring = [(-q[i], q[i + 1]) for i in range(0, len(q), 2)][::-1]; r['p'] = [round(v, 1) for xy in ring for v in xy]
    out['trees'] = [[-t[0]] + t[1:] for t in out['trees']]
    if 'boats' in out: out['boats'] = [[-b[0], b[1], b[2], b[3], round((math.pi - b[4]) % math.pi, 3)] for b in out['boats']]
    if 'lamps' in out: out['lamps'] = [[-l[0]] + l[1:] for l in out['lamps']]
    if 'via' in out: out['via'] = [{'w': v['w'], 'p': [[-p[0], p[1], p[2]] for p in v['p']]} for v in out['via']]
if os.path.exists(f'{repo}/gp/extra_{TRK}.json'): out.update(json.load(open(f'{repo}/gp/extra_{TRK}.json')))   # 손으로 만든 추가 자료(랜드마크 윤곽 등)
json.dump(out, open(f'{repo}/gp/{TRK}.json', 'w'), separators=(',', ':'))
# ── 텍스처: 핵심(esri18), 중간(esri16), 먼 곳(esri13)
def tex(M, img, half, size, path, q):
    xs = np.linspace(-half, half, size); gx, gz = np.meshgrid(xs, xs); ch = [sample(img[..., k], M, gx, gz) for k in range(3)]
    a_ = np.clip(np.stack(ch, -1), 0, 255).astype(np.uint8)
    for sf in C.get('soften', []):   # 항공사진이 공사 중일 때 찍힌 곳: 중장비 길과 흙더미를 뭉개고 마른 풀밭 색으로 눌러 줌
        mpp = 2 * half / (size - 1); pts = np.array([[(x + half) / mpp, (z + half) / mpp] for x, z in sf['poly']], np.int32)
        m = np.zeros((size, size), np.float32); cv2.fillPoly(m, [pts], 1.0); m = cv2.GaussianBlur(m, (0, 0), max(0.6, 10 / mpp))[..., None]
        if m.max() < 0.01: continue
        bl = cv2.GaussianBlur(a_, (0, 0), max(0.5, sf.get('sig', 9) / mpp)).astype(np.float32); rs = np.random.default_rng(11)
        lo = cv2.resize(rs.normal(0, 1, (size // 24 + 2, size // 24 + 2)).astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC)[..., None]
        mid = cv2.resize(rs.normal(0, 1, (size // 7 + 2, size // 7 + 2)).astype(np.float32), (size, size), interpolation=cv2.INTER_CUBIC)[..., None]
        soft = bl * (1 - sf.get('k', 0.4)) + np.array(sf.get('tone', (150, 146, 104)), np.float32) * sf.get('k', 0.4) + lo * np.array((13, 11, 7), np.float32) + mid * np.array((6, 6, 4), np.float32) + rs.normal(0, 2.6, (size, size, 1)).astype(np.float32)
        a_ = np.clip(a_ * (1 - m) + soft * m, 0, 255).astype(np.uint8)
    if C.get('mirror'): a_ = np.ascontiguousarray(a_[:, ::-1])
    Image.fromarray(a_).save(path, quality=q)
pre = {'silverstone': 'gb', 'mexico': 'mx', 'austria': 'at', 'spa': 'be', 'abudhabi': 'ad', 'singapore': 'sg', 'monza': 'it', 'austin': 'us', 'madrid': 'es', 'shanghai': 'cn', 'montreal': 'ca', 'lusail': 'qa'}[TRK]
tex(M18, im18, C['core'], 4096, f'{repo}/tex/{pre}_core.jpg', 86)
tex(M16, np.array(Image.open(IMG('esri16')).convert('RGB')), C['mid'], 2048, f'{repo}/tex/{pre}_sat.jpg', 86)
tex(M13, np.array(Image.open(IMG('esri13')).convert('RGB')), C['far'], 1024, f'{repo}/tex/{pre}_far.jpg', 86)
mppo = abs(MO.px2w(1000, 0)[0] - MO.px2w(0, 0)[0]) / 1000
if C.get('roads'):   # 도로 덮개: 지도 그림의 도로 색 → 도로 가장자리까지의 부호 있는 거리(±16 m, 8비트). 페이지가 흐린 항공사진 위에 또렷한 아스팔트와 가장자리 선으로 덧그림
    RH = C['roads']; rc = lambda c, t: (np.abs(om - np.array(c, np.int16)).sum(2) <= t)
    rd = (rc((232, 146, 162), 24) | rc((249, 178, 156), 22) | rc((252, 214, 164), 22) | rc((247, 250, 191), 18) | rc((255, 255, 255), 6)).astype(np.uint8)
    rd = cv2.morphologyEx(cv2.morphologyEx(rd, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n_, lab, st, _ = cv2.connectedComponentsWithStats(rd); dtp = cv2.distanceTransform(rd, cv2.DIST_L2, 3); mxd = np.zeros(n_, np.float32); np.maximum.at(mxd, lab.ravel(), dtp.ravel())
    keep = (st[:, 4] >= 260) & (st[:, 4] / (mxd * mxd + 1) > 36); keep[0] = False; rd = keep[lab].astype(np.uint8)   # 글자 테두리처럼 짧고 뭉툭한 흰 얼룩은 버림
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(1 - rd); fill = st2[:, 4] < 700; fill[0] = False if st2[0, 4] >= 700 else fill[0]; rd = (rd | fill[lab2]).astype(np.uint8)   # 공사 중 도로의 점선 무늬처럼 도로 안에 난 작은 구멍은 메움
    trk = np.ones(rd.shape, np.uint8); cv2.polylines(trk, [np.array([MO.w2px(x, z) for x, z in TP], np.int32)], True, 0, 1)
    sd = np.minimum((cv2.distanceTransform(rd, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - rd, cv2.DIST_L2, 5)) * mppo, cv2.distanceTransform(trk, cv2.DIST_L2, 5) * mppo - C.get('roadGap', 15)).astype(np.float32)
    SZ = 2048; (xa, ya), (xb, yb) = MO.w2px(-RH, -RH), MO.w2px(RH, RH); px_, py_ = np.meshgrid(np.linspace(xa, xb, SZ), np.linspace(ya, yb, SZ))
    g_ = cv2.remap(sd, px_.astype(np.float32), py_.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=-16)
    q_ = np.clip(np.round(128 + g_ * 8), 0, 255).astype(np.uint8)
    if C.get('mirror'): q_ = np.ascontiguousarray(q_[:, ::-1])
    Image.fromarray(q_).save(f'{repo}/tex/{pre}_road.png'); print('roads', round(float((q_ > 128).mean()) * 100, 1), '% of', 2 * RH, 'm square')
print('done')
