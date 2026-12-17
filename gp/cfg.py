# 새 서킷 공통 설정: 트랙 id → 원점(트랙 중심), 범위
import json, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
TR = {
  'silverstone': {'geo': 'gb-1948', 'core': 1700, 'mid': 4200, 'far': 14000, 'osmz': 17, 'esig': 60},
  'mexico':      {'geo': 'mx-1962', 'core': 1300, 'mid': 3600, 'far': 14000, 'osmz': 18, 'esig': 260, 'escale': 0.3, 'dflat': 14},
  'austria':     {'geo': 'at-1969', 'core': 1500, 'mid': 4200, 'far': 16000, 'osmz': 17, 'esig': 45},
  'spa':         {'geo': 'be-1925', 'core': 1600, 'mid': 4200, 'far': 16000, 'osmz': 17, 'esig': 35},
  'abudhabi':    {'geo': 'ae-2009', 'core': 1800, 'mid': 4200, 'far': 14000, 'osmz': 17, 'esig': 260, 'escale': 0.4, 'dflat': 14, 'water': 1},
  'singapore':   {'geo': 'sg-2008', 'core': 1300, 'mid': 3600, 'far': 14000, 'osmz': 18, 'esig': 260, 'escale': 0.3, 'dflat': 14, 'water': 1, 'farSea': 0.4, 'shadow': {'az': 228, 'k': 2.0, 'cap': 290}},
}
def load(tid, raw):
    g = json.load(open(os.path.join(raw, TR[tid]['geo'] + '.geojson')))['features'][0]['geometry']['coordinates']
    lon0 = sum(c[0] for c in g[:-1]) / (len(g) - 1); lat0 = sum(c[1] for c in g[:-1]) / (len(g) - 1)
    return g, lon0, lat0
