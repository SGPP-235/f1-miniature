# 건물 높이 확정, 지붕·외벽 분류 → <rawdir>/bld.json
import sys, json, math, pickle, numpy as np, cv2
from PIL import Image
from shapely.geometry import Polygon, Point
from shapely.strtree import STRtree
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from geo import *
Image.MAX_IMAGE_PIXELS = None
raw = sys.argv[1]; M = Mosaic(raw + '/esri18.json'); out = pickle.load(open(raw + '/bld_stage.pkl', 'rb'))
im = np.array(Image.open(raw + '/esri18.png').convert('RGB')); TAN = 2.2
# 손으로 지정한 주요 건물 높이(m): [경도, 위도, 높이, 이름]
MAN = json.load(open(__file__.rsplit('/', 1)[0] + '/landmarks.json')) if len(sys.argv) > 2 else []
for o in out:
    g = o['g']; a = g.area; est = None
    if o.get('L') is not None: est = o['L'] * TAN + o.get('dz', 0)
    h = o['h']; c0 = g.centroid; core = math.hypot(c0.x - (-100), c0.y - 0) < 760
    o['_est'] = est; o['_core'] = core; o['_a'] = a
    # 지붕 색
    mask = np.zeros((1, 1), np.uint8); pts = np.array([M.w2px(x, z) for x, z in g.exterior.coords], np.int32)
    x0, y0 = pts.min(0); x1, y1 = pts.max(0); x0 = max(0, x0); y0 = max(0, y0)
    mk = np.zeros((y1 - y0 + 1, x1 - x0 + 1), np.uint8); cv2.fillPoly(mk, [pts - [x0, y0]], 1)
    sub = im[y0:y1 + 1, x0:x1 + 1]
    if sub.shape[:2] != mk.shape: mk = mk[:sub.shape[0], :sub.shape[1]]
    px = sub[mk > 0]
    if len(px) < 4: o['roof'] = 'flat'; o['rc'] = [150, 150, 150]; continue
    med = np.median(px, 0); r, gg, b = med; o['rc'] = [int(v) for v in med]
    red = ((px[:, 0].astype(int) - px[:, 2] > 38) & (px[:, 0].astype(int) > px[:, 1] + 14)).mean()
    o['roof'] = 'tile' if red > 0.42 else 'flat'
for i, o in enumerate(out):
    a = o['_a']; est = o['_est']; h = o['h']; tile = o['roof'] == 'tile'; core = o['_core']; hv = ((i * 2654435761) % 1000) / 1000
    prior = min(15, 8 + 0.25 * math.sqrt(a)) if tile else min(24, 10 + 0.3 * math.sqrt(a))
    if core: prior *= 1.3 if tile else 1.4
    prior *= 0.88 + 0.26 * hv
    if h is None: h = prior if est is None else max(est, prior * (0.8 if o.get('lb') else 0.72))
    elif est is not None and not o.get('lb') and est > h * 1.6 and est > 30: h = est
    cap = 14 if a < 45 else 26 if a < 90 else 44 if a < 160 else 190
    o['hh'] = float(min(max(h, 5), cap))
hs = np.array([o['hh'] for o in out]); print('heights pct', np.percentile(hs, [5, 25, 50, 75, 90, 97, 99.5]).round(1), 'tile', sum(o['roof'] == 'tile' for o in out))
tall = sorted(out, key=lambda o: -o['hh'])[:14]
for o in tall: c = o['g'].centroid; print(round(o['hh']), round(o['g'].area), [round(v, 5) for v in w2ll(c.x, c.y)], o['h'], o.get('lb'))
res = []
for o in out:
    g = o['g']; ring = list(g.exterior.coords)[:-1]
    if not g.exterior.is_ccw: ring = ring[::-1]
    # 안쪽 반지름(지붕 경사 깊이용)
    lo, hi = 0.0, 30.0
    for _ in range(12):
        m = (lo + hi) / 2
        if g.buffer(-m).is_empty: hi = m
        else: lo = m
    res.append({'p': [round(v, 1) for xy in ring for v in xy], 'h': round(o['hh'], 1), 'r': 1 if o['roof'] == 'tile' else 0, 'c': o['rc'], 'ir': round(lo, 1), 'a': round(g.area), 'o': 1 if o['over'] else 0, 'k': 1 if o['h'] else 0})
json.dump(res, open(raw + '/bld.json', 'w')); print(len(res), 'buildings')
