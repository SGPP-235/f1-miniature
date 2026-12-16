# 공통 좌표 변환: 경위도 <-> 모자이크 픽셀 <-> 데이터 좌표(m, x 동 / z 남). 원점은 환경변수 TRK 트랙의 중심
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cfg import TR, load
TRK = os.environ['TRK']; RAW = os.environ.get('RAW', '/home/user/gpraw/' + TRK)
COORDS, LON0, LAT0 = load(TRK, RAW)
KX, KZ = math.cos(math.radians(LAT0)) * 111320, 110540
def ll2w(lon, lat): return ((lon - LON0) * KX, -(lat - LAT0) * KZ)
def w2ll(x, z): return (LON0 + x / KX, LAT0 - z / KZ)
class Mosaic:
    def __init__(s, meta):
        m = json.load(open(meta)); s.n, s.x0, s.y0, s.W, s.H = m['n'], m['x0'], m['y0'], m['W'], m['H']
    def ll2px(s, lon, lat):
        return ((lon + 180) / 360 * s.n - s.x0) * 256, ((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * s.n - s.y0) * 256
    def px2ll(s, px, py):
        lon = (px / 256 + s.x0) / s.n * 360 - 180
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (py / 256 + s.y0) / s.n))))
        return lon, lat
    def w2px(s, x, z): return s.ll2px(*w2ll(x, z))
    def px2w(s, px, py): return ll2w(*s.px2ll(px, py))
