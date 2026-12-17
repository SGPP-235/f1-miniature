# 2025 결승 랩 기록(TracingInsights/2025, 랩별 시간·타이어·피트·트랙 상태)을 페이지 RACES 형식으로 변환
# usage: [YEAR=2026] python3 gp/race.py "<GP 폴더 이름>" <out.json>
import sys, os, json, urllib.request, urllib.parse
gp, out = sys.argv[1], sys.argv[2]
base = 'https://raw.githubusercontent.com/TracingInsights/' + os.environ.get('YEAR', '2025') + '/main/' + urllib.parse.quote(gp) + '/Race/'   # YEAR=2026: 2025년에 열리지 않은 서킷(마드리드)
get = lambda u: json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'race-fetch/1.0'}), timeout=60).read())
drivers = get(base + 'drivers.json')['drivers']
TY = {'SOFT': 'S', 'MEDIUM': 'M', 'HARD': 'H', 'INTERMEDIATE': 'I', 'WET': 'W'}
L = []
for dv in drivers:
    c = dv['driver']
    try: lt = get(base + urllib.parse.quote(c) + '/laptimes.json')
    except Exception as e: print('skip', c, e); continue
    L.append((dv, lt))
# 출발 시각: 1랩 시작(lST) 중 가장 이른 값
t0 = min(lt['lST'][0] for dv, lt in L if lt['lST'] and lt['lST'][0] not in (None, 'None'))
num = lambda v: None if v in (None, 'None', '') else float(v)
D = []; maxlap = 0; stat = {}
for dv, lt in L:
    e = []; ty = ''; pin = []
    for k in range(len(lt['lap'])):
        se = num(lt['sesT'][k]); tm = num(lt['time'][k])
        if se is None and tm is not None and e: se = t0 + e[-1] + tm
        if se is None: break
        e.append(round(se - t0, 2)); ty += TY.get(lt['compound'][k], 'M')
        if num(lt['pin'][k]) is not None: pin.append(int(lt['lap'][k]))
        st = str(lt['status'][k] or ''); lap = int(lt['lap'][k]); stat.setdefault(lap, set()).update(st)
    if not e: continue
    maxlap = max(maxlap, len(e))
    pos = [p for p in lt['pos'] if p not in (None, 'None')]
    D.append({'c': dv['driver'], 'n': dv['fn'] + ' ' + dv['ln'], 'num': dv['dn'], 'team': dv['team'], 'e': e, 'ty': ty, 'pin': [p for p in pin if p < len(e)], 'pf': int(pos[-1]) if pos else 99})
status = []
for lap in range(1, maxlap + 1):
    s = stat.get(lap, set()); status.append('RED' if '5' in s else 'SC' if '4' in s else 'VSC' if ('6' in s or '7' in s) else '')
# 최종 순위: 완주 랩 수 → 마지막 랩 시각
D.sort(key=lambda d: (-len(d['e']), d['e'][-1]))
for i, d in enumerate(D): d['pf'] = i + 1
json.dump({'laps': maxlap, 'drivers': D, 'status': status}, open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
print(gp, 'drivers', len(D), 'laps', maxlap, 'status', ''.join(s[:1] or '.' for s in status))
for d in D[:6]: print(d['c'], len(d['e']), d['e'][-1], d['ty'], d['pin'])
