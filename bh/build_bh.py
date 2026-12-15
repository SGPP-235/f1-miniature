# 바레인 도시 자료: 지도 그림 윤곽 건물(높이 추정), 항공사진 나무·야자수 → jp/bahrain.json 의 city 항목 + 항공사진 텍스처 3장
# usage: python3 bh/build_bh.py <rawdir> <repo>
import sys, json, math, numpy as np, cv2
from PIL import Image
from shapely.geometry import Polygon, LineString, Point
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from geo import *
Image.MAX_IMAGE_PIXELS = None
raw, repo = sys.argv[1], sys.argv[2]
M18 = Mosaic(raw + '/esri18.json'); M16 = Mosaic(raw + '/esri16.json'); M13 = Mosaic(raw + '/esri13.json')
TP = [ll2w(*c) for c in json.load(open(raw + '/trk.json'))['coords']]; line = LineString(TP + [TP[0]])
def valid(p): return p if p.is_valid else p.buffer(0)
vec = json.load(open(raw + '/vec_bld.json')); im = np.array(Image.open(raw + '/esri18.png').convert('RGB'))
res = []
for i, b in enumerate(vec['bld']):
    p = valid(Polygon(b['p'], b['h']))
    for g in (p.geoms if hasattr(p, 'geoms') else [p]):
        g = g.buffer(-0.6).buffer(0.6)
        for g in (g.geoms if hasattr(g, 'geoms') else [g]):
            if g.area < 30 or g.geom_type != 'Polygon' or line.distance(g) < 14: continue
            g = g.simplify(0.4); pts = np.array([M18.w2px(x, z) for x, z in g.exterior.coords], np.int32); x0, y0 = np.maximum(pts.min(0), 0); x1, y1 = pts.max(0)
            mk = np.zeros((y1 - y0 + 1, x1 - x0 + 1), np.uint8); cv2.fillPoly(mk, [pts - [x0, y0]], 1); sub = im[y0:y1 + 1, x0:x1 + 1]; mk = mk[:sub.shape[0], :sub.shape[1]]
            px = sub[mk > 0]; med = np.median(px, 0) if len(px) > 3 else np.array([180, 170, 150]); a = g.area; hv = ((len(res) * 2654435761) % 1000) / 1000
            h = (4.5 + 3 * hv) if a < 300 else (7 + 5 * hv) if a < 2000 else (11 + 7 * hv)
            ring = list(g.exterior.coords)[:-1]
            if not g.exterior.is_ccw: ring = ring[::-1]
            lo, hi = 0.0, 40.0
            for _ in range(12):
                mm = (lo + hi) / 2
                if g.buffer(-mm).is_empty: hi = mm
                else: lo = mm
            res.append({'p': [round(v, 1) for xy in ring for v in xy], 'h': round(h, 1), 'r': 0, 'c': [int(v) for v in med], 'ir': round(lo, 1), 'a': round(a), 'o': 0, 'k': 0})
print('buildings', len(res))
r_, g_, b_ = [im[..., k].astype(np.int16) for k in range(3)]
veg = ((g_ > r_ + 4) & (g_ > b_ + 6) & (g_ < 150) & (r_ < 120)).astype(np.uint8)
veg = cv2.morphologyEx(veg, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)); n, lab, st, cen = cv2.connectedComponentsWithStats(veg, 8); mpp = abs(M18.px2w(1000, 0)[0] - M18.px2w(0, 0)[0]) / 1000
trees = []; rs = np.random.RandomState(3)
for k in range(1, n):
    ar = st[k, 4] * mpp * mpp
    if ar < 3 or ar > 400: continue
    x, z = M18.px2w(*cen[k]); dl = line.distance(Point(x, z))
    if dl < 14 or dl > 1100: continue
    if ar > 70:
        ys, xs = np.where(lab[st[k, 1]:st[k, 1] + st[k, 3], st[k, 0]:st[k, 0] + st[k, 2]] == k)
        for _ in range(int(ar // 35)):
            j = rs.randint(len(xs)); x, z = M18.px2w(st[k, 0] + xs[j], st[k, 1] + ys[j]); trees.append([round(x, 1), round(z, 1), 2.6, 0])
        continue
    rad = math.sqrt(ar / math.pi); trees.append([round(x, 1), round(z, 1), round(rad, 1), 1 if rad < 2.8 else 0])
print('trees', len(trees), 'palms', sum(t[3] for t in trees))
D = json.load(open(repo + '/jp/bahrain.json')); D['city'] = {'lon0': LON0, 'lat0': LAT0, 'bld': res, 'trees': trees}
json.dump(D, open(repo + '/jp/bahrain.json', 'w'), separators=(',', ':'))
def sample(arr, M, x, z):
    lon = LON0 + x / KX; lat = LAT0 - z / KZ
    px = ((lon + 180) / 360 * M.n - M.x0) * 256; py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2 * M.n - M.y0) * 256
    return cv2.remap(arr.astype(np.float32), np.clip(px, 0, arr.shape[1] - 1.001).astype(np.float32), np.clip(py, 0, arr.shape[0] - 1.001).astype(np.float32), cv2.INTER_LINEAR)
def tex(M, img, half, size, path):
    xs = np.linspace(-half, half, size); gx, gz = np.meshgrid(xs, xs)
    Image.fromarray(np.clip(np.stack([sample(img[..., k], M, gx, gz) for k in range(3)], -1), 0, 255).astype(np.uint8)).save(path, quality=86)
tex(M18, im, 1600, 4096, repo + '/tex/bh_core.jpg')
tex(M16, np.array(Image.open(raw + '/esri16.png').convert('RGB')), 4200, 2048, repo + '/tex/bh_sat.jpg')
tex(M13, np.array(Image.open(raw + '/esri13.png').convert('RGB')), 13000, 1024, repo + '/tex/bh_far.jpg')
print('done')
