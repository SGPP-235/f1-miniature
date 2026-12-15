# 건물 목록 만들기: OSM 벡터(옛 BLD) + OSM 래스터 윤곽 병합, 트랙 회랑 깎기, 그림자 길이로 높이 추정, 지붕 종류 분류
# usage: python3 mc/build_bld.py <rawdir>  -> <rawdir>/bld.json
import sys, json, math, numpy as np, cv2
from PIL import Image
from shapely.geometry import Polygon, LineString, MultiPolygon, Point
from shapely.strtree import STRtree
from shapely.ops import unary_union
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from geo import *
Image.MAX_IMAGE_PIXELS = None
raw = sys.argv[1]; M = Mosaic(raw + '/esri18.json')
old = json.load(open(raw + '/old_osm.json'))['bld']; vec = json.load(open(raw + '/vec_bld.json'))['bld']
trk = json.load(open(raw + '/trk1.json')); TP = [ll2w(*c) for c in trk['coords']]
def valid(p):
    if not p.is_valid: p = p.buffer(0)
    return p
A = []   # (polygon, levels height or None)
for lon, lat, h, fl, rc in old:
    cx, cz = ll2w(lon, lat); pts = [(cx + fl[k] / 1.00644, cz + fl[k + 1] / 1.00644) for k in range(0, len(fl), 2)]   # 옛 자료는 배율이 곱해진 오프셋
    if len(pts) >= 3:
        p = valid(Polygon(pts))
        if p.area > 12: A.append((p, None if h == 16 else float(h)))
tree = STRtree([a[0] for a in A]); U = unary_union([a[0] for a in A])
added = 0
for b in vec:
    p = valid(Polygon(b['p'], b['h']))
    if p.is_empty: continue
    q = p.difference(U.buffer(0.6)) if p.intersects(U) else p
    for g in (q.geoms if hasattr(q, 'geoms') else [q]):
        g = g.buffer(-0.7).buffer(0.7)
        for g2 in (g.geoms if hasattr(g, 'geoms') else [g]):
            if g2.area > 28: A.append((g2, None)); added += 1
print('old', len(old), 'raster-added', added, 'total', len(A))
# 트랙 회랑(터널 구간 제외)을 건물에서 깎아냄
cum = [0]
for i in range(1, len(TP) + 1): cum.append(cum[-1] + math.hypot(TP[i % len(TP)][0] - TP[i - 1][0], TP[i % len(TP)][1] - TP[i - 1][1]))
sc = 3337 / cum[-1]
def sub(a, b):   # 거리 구간 [a,b] m(공식 길이 기준)의 중심선
    pts = [TP[i % len(TP)] for i in range(len(TP) + 1) if a <= cum[i] * sc <= b]; return LineString(pts) if len(pts) > 1 else None
TUN = (1462, 1772)   # 터널(포르티에 이후 ~ 누벨 시케인 전)
open_line = unary_union([sub(0, TUN[0]), sub(TUN[1], 3337.1)]); corridor = open_line.buffer(8.8, cap_style=2)
pitc = sub(2917 + 0, 3337.1)   # 피트 구역은 JS에서 건물 제외(별도 처리)
tunnel = sub(TUN[0] - 5, TUN[1] + 5).buffer(8.5, cap_style=2)
out = []
for p, h in A:
    over = p.intersects(tunnel)
    q = p.difference(corridor) if p.intersects(corridor) else p
    for g in (q.geoms if hasattr(q, 'geoms') else [q]):
        if g.area < 22 or g.geom_type != 'Polygon': continue
        g = g.simplify(0.35)
        out.append({'g': g, 'h': h, 'over': bool(over and g.intersects(tunnel))})
print('after corridor', len(out))
# 그림자 길이 → 높이
im = np.array(Image.open(raw + '/esri18.png').convert('RGB')); shadow = np.load(raw + '/shadow.npy'); H, W = shadow.shape
dem = np.load(raw + '/dem15.npy'); MD = Mosaic(raw + '/dem15.json')
demb = cv2.GaussianBlur(dem, (0, 0), 6)
def demw(x, z):
    px, py = MD.w2px(x, z); return float(demb[min(dem.shape[0] - 1, max(0, int(py))), min(dem.shape[1] - 1, max(0, int(px)))])
AZ = 340; sx, sy = math.sin(math.radians(AZ)), -math.cos(math.radians(AZ)); mpp = 0.43146
lab = np.zeros((H, W), np.int32)
for k, o in enumerate(out):
    pts = np.array([M.w2px(x, z) for x, z in o['g'].exterior.coords], np.int32); cv2.fillPoly(lab, [pts], k + 1); o['px'] = pts
def rays(k, o):
    g = o['g']; ring = list(g.exterior.coords); ccw = g.exterior.is_ccw; Ls = []; trunc = []
    for a, b in zip(ring[:-1], ring[1:]):
        ax, ay = M.w2px(*a); bx, by = M.w2px(*b); ex, ey = bx - ax, by - ay; el = math.hypot(ex, ey)
        if el < 2: continue
        nx, ny = (ey / el, -ex / el)
        if (nx * (ax - o['cx']) + ny * (ay - o['cy'])) < 0: nx, ny = -nx, -ny
        if nx * sx + ny * sy < 0.35: continue
        for t in np.arange(1.5, el - 1, 3.0):
            x0, y0 = ax + ex / el * t + sx * 2.5, ay + ey / el * t + sy * 2.5; L = 0; gap = 0; hit = False; first = -1
            for s in range(0, 260):
                xi, yi = int(x0 + sx * s), int(y0 + sy * s)
                if xi < 0 or yi < 0 or xi >= W or yi >= H: break
                lb = lab[yi, xi]
                if lb and lb != k + 1 and s > 4: hit = True; break
                if shadow[yi, xi]:
                    if first < 0: first = s
                    L = s - first; gap = 0
                else:
                    gap += 1
                    if (first >= 0 and gap > 3) or (first < 0 and s > 12): break
            (trunc if hit else Ls).append(L)
    return Ls, trunc
est = 0
for k, o in enumerate(out):
    c = o['g'].centroid; o['cx'], o['cy'] = M.w2px(c.x, c.y)
    Ls, tr = rays(k, o); o['nL'] = len(Ls); L = None
    if len(Ls) >= 3: L = float(np.percentile(Ls, 80))
    elif len(Ls) + len(tr) >= 2: L = float(np.percentile(Ls + tr, 90)); o['lb'] = True
    if L is not None:
        tipx, tipz = c.x + sx * L * mpp, c.y + sy * L * mpp   # 월드 z는 남쪽이 +, 픽셀 y와 같은 방향
        o['L'] = L * mpp; o['dz'] = demw(tipx, tipz) - demw(c.x, c.y); est += 1
print('shadow-estimated', est)
cal = [(o['L'], o['dz'], o['h']) for o in out if o.get('L') and o['h'] and not o.get('lb') and o['L'] > 3]
if cal:
    Lm = np.array([c[0] for c in cal]); dz = np.array([c[1] for c in cal]); hh = np.array([c[2] for c in cal])
    for tanE in (1.6, 1.9, 2.2, 2.5, 2.8): print('tanE', tanE, 'median err', round(float(np.median(Lm * tanE + dz - hh)), 1), 'mad', round(float(np.median(np.abs(Lm * tanE + dz - hh))), 1), len(cal))
import pickle; pickle.dump([{k: v for k, v in o.items() if k != 'px'} for o in out], open(raw + '/bld_stage.pkl', 'wb'))
