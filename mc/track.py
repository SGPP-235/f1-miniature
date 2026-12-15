# 중심선을 실제 출발선에서 시작하도록 다시 정렬하고 실제 고저 키를 붙임
# usage: python3 mc/track.py <rawdir>   -> <rawdir>/trk1.json
import sys, json, math, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from geo import *
raw = sys.argv[1]; co = json.load(open(raw + '/trk0.json'))['coords']; n = len(co)
P = np.array([ll2w(*c) for c in co]); seg = np.hypot(*(np.roll(P, -1, 0) - P).T); cum = np.concatenate([[0], np.cumsum(seg)]); L = cum[-1]
SF = 2917 / 3337 * L          # 헤어핀 1238 m, 누벨 시케인 2050 m 지점이 맞도록 잡은 출발선 위치
k = int(np.searchsorted(cum, SF) - 1); f = (SF - cum[k]) / seg[k]
sf = [co[k][0] + (co[(k + 1) % n][0] - co[k][0]) * f, co[k][1] + (co[(k + 1) % n][1] - co[k][1]) * f]
new = [sf] + [co[(k + 1 + j) % n] for j in range(n)]
if f < 0.08: new.pop()        # 출발선 바로 뒤 점이 너무 가까우면 뺌
old2new = {(k + 1 + j) % n: j + 1 for j in range(n)}
# [옛 점 번호, 해발 m] 실제 모나코 고저(출발선 7.5 m, 카지노 44.5 m, 항구 2.5 m)
EL = [(141, 7.6), (146, 8.6), (150, 10.0), (154, 14.0), (156, 16.5), (0, 24.5), (6, 33.5), (12, 41.0), (16, 44.0), (18, 44.6), (24, 43.0), (28, 39.5), (30, 37.5), (36, 32.0),
      (42, 27.5), (45, 26.0), (48, 23.0), (54, 16.0), (58, 10.5), (60, 9.0), (62, 8.2), (66, 7.2), (70, 6.0), (72, 5.0), (75, 3.6), (78, 3.1), (84, 2.8), (92, 2.8), (96, 2.6),
      (102, 2.5), (108, 2.6), (114, 2.8), (120, 3.4), (123, 4.2), (126, 5.4), (128, 6.0), (132, 6.6), (138, 7.2)]
elev = sorted([[old2new[a], h] for a, h in EL if old2new[a] < len(new)] + [[0, 7.5]])
json.dump({'coords': [[round(c[0], 6), round(c[1], 6)] for c in new], 'elev': elev, 'old2new': {str(a): b for a, b in old2new.items()}}, open(raw + '/trk1.json', 'w'))
print('start', sf, 'n', len(new), 'k', k, 'f', round(f, 2)); print(elev)
