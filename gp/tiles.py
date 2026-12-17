# 새 서킷 주변 Esri 항공사진 / OSM 지도 타일 / Terrarium DEM 타일을 받아 한 장으로 이어 붙임
# usage: TRK=<id> python3 gp/tiles.py <esri|osm|dem> <zoom> <half_m>
import sys, os, math, json, io, urllib.request, concurrent.futures as cf
from PIL import Image
sys.path.insert(0, __file__.rsplit("/", 1)[0]); from geo import LON0, LAT0, RAW
kind, z, half = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); out = RAW
URL = {'esri': 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
       'osm': 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
       'dem': 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',
       'eox': 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2023_3857/default/g/{z}/{y}/{x}.jpg',   # Sentinel-2 구름 없는 합성(EOX, CC BY 4.0): 구름 가린 곳 메우기용
       'wb': 'https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/WMTS/1.0.0/default028mm/MapServer/tile/' + os.environ.get('WB', '') + '/{z}/{y}/{x}'}[kind]   # Esri Wayback 과거판(WB=릴리스 번호): 최신판에 구름이 낀 곳(실버스톤)
n = 2 ** z
mx = lambda lon: (lon + 180) / 360 * n
my = lambda lat: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
dlon = half / (111320 * math.cos(math.radians(LAT0))); dlat = half / 110540
x0, x1 = int(mx(LON0 - dlon)), int(mx(LON0 + dlon)); y0, y1 = int(my(LAT0 + dlat)), int(my(LAT0 - dlat))
if kind == 'wb' and os.path.exists(os.path.join(out, f'esri{z}.json')):   # 기존 Esri 모자이크와 같은 타일 범위로 받아 그대로 갈아 끼움
    e = json.load(open(os.path.join(out, f'esri{z}.json'))); x0, y0 = e['x0'], e['y0']; x1, y1 = x0 + e['W'] // 256 - 1, y0 + e['H'] // 256 - 1
os.makedirs(out, exist_ok=True); td = os.path.join(out, f'{kind}{z}'); os.makedirs(td, exist_ok=True)
def get(t):
    x, y = t; f = os.path.join(td, f'{y}_{x}')
    if os.path.exists(f) and os.path.getsize(f) > 100: return
    for a in range(4):
        try:
            rq = urllib.request.Request(URL.format(z=z, x=x, y=y), headers={'User-Agent': 'tile-fetch/1.0'})
            buf = urllib.request.urlopen(rq, timeout=40).read(); open(f, 'wb').write(buf); return   # 받은 뒤에 파일을 열어야 실패한 타일이 빈 파일로 남지 않음
        except Exception as e: err = e
    print('fail', x, y, err)
T = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
with cf.ThreadPoolExecutor(6 if kind != 'osm' else 2) as ex: list(ex.map(get, T))
W, H = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
im = Image.new('RGB', (W, H))
for x, y in T:
    f = os.path.join(td, f'{y}_{x}')
    if os.path.exists(f) and os.path.getsize(f) > 100: im.paste(Image.open(f).convert('RGB'), ((x - x0) * 256, (y - y0) * 256))
im.save(os.path.join(out, f'{kind}{z}.png'))
json.dump({'z': z, 'x0': x0, 'y0': y0, 'W': W, 'H': H, 'n': n}, open(os.path.join(out, f'{kind}{z}.json'), 'w'))
print(kind, z, W, H, len(T))
