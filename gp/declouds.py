# 항공사진(Esri)의 구름과 구름 그림자를 Sentinel-2 구름 없는 합성(EOX s2cloudless, 10 m)으로 메움
# 그림자는 저주파 밝기 비율로 밝혀 원래 질감을 살리고, 두꺼운 구름은 색을 맞춘 Sentinel-2로 바꿈
# usage: TRK=<id> python3 gp/declouds.py esri18 esri16  → RAW/<name>_dc.png
import sys, os, json, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from geo import RAW
Image.MAX_IMAGE_PIXELS = None
S = json.load(open(RAW + '/eox15.json')); s2 = np.array(Image.open(RAW + '/eox15.png').convert('RGB'))
for name in sys.argv[1:]:
    E = json.load(open(RAW + f'/{name}.json')); f = 2 ** (E['z'] - 15); img = np.array(Image.open(RAW + f'/{name}.png').convert('RGB'))
    H, W = img.shape[:2]; h, w = H // f, W // f
    ox = (E['x0'] * 256) / f - S['x0'] * 256; oy = (E['y0'] * 256) / f - S['y0'] * 256   # S2 좌표에서 이 사진의 시작점
    e15 = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    M = np.float32([[1, 0, ox], [0, 1, oy]]); s15 = cv2.warpAffine(s2, M, (w, h), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    lum = lambda a: a @ np.float32([0.299, 0.587, 0.114])
    # 색 맞춤: 밝기 비율이 비슷한(구름 없는) 화소로 채널별 선형 맞춤, 두 번 반복
    ok = np.ones((h, w), bool); sm = s15.copy()
    for it in range(3):
        for c in range(3):
            A = np.stack([s15[..., c][ok], np.ones(ok.sum(), np.float32)], 1); k, *_ = np.linalg.lstsq(A, e15[..., c][ok], rcond=None); sm[..., c] = s15[..., c] * k[0] + k[1]
        r = cv2.GaussianBlur(lum(e15), (0, 0), 1.5) / np.maximum(cv2.GaussianBlur(lum(sm), (0, 0), 1.5), 4)
        ok = (r > 0.82) & (r < 1.22)
    sat = (e15.max(2) - e15.min(2)) / np.maximum(e15.max(2), 1)
    cloud = ((r > 1.28) & (sat < 0.32) & (lum(e15) > 120)).astype(np.float32); shade = (r < 0.79).astype(np.float32)
    k5 = np.ones((5, 5), np.uint8)
    cloud = cv2.dilate(cv2.morphologyEx(cloud, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), k5, iterations=2); shade = cv2.dilate(cv2.morphologyEx(shade, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), k5, iterations=1)
    cloud = cv2.GaussianBlur(cloud, (0, 0), 2.0); shade = cv2.GaussianBlur(shade, (0, 0), 2.5) * (1 - np.clip(cloud * 1.5, 0, 1))
    print(name, 'cloud %', round(float((cloud > 0.5).mean() * 100), 2), 'shadow %', round(float((shade > 0.5).mean() * 100), 2), 'fit ok %', round(float(ok.mean() * 100), 1))
    gain = np.clip(cv2.GaussianBlur(lum(sm), (0, 0), 2.0) / np.maximum(cv2.GaussianBlur(lum(e15), (0, 0), 2.0), 3), 1, 3.2)
    up = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    out = img.astype(np.float32)
    G = up(gain)[..., None]; Ms = up(shade)[..., None]; Mc = up(cloud)[..., None]; Sm = cv2.resize(np.clip(sm, 0, 255), (W, H), interpolation=cv2.INTER_CUBIC)
    out = out * (1 - Ms) + np.clip(out * G, 0, 255) * Ms; del G, Ms
    rng = np.random.default_rng(3); nz = cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 0.8); nz = cv2.resize(nz, (W, H))[..., None] * 5
    out = out * (1 - Mc) + np.clip(Sm + nz, 0, 255) * Mc
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(RAW + f'/{name}_dc.png')
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((972, int(972 * H / W))).save(f'/tmp/{name}_dc_small.jpg', quality=82)
