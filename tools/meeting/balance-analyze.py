"""전체 밸런스 측정 정리 (tools/meeting/balance-sweep.ts 결과): python3 balance-analyze.py <폴더> <이름표.json> <출력.json>
무기마다: 혼자 초당 피해 (Lv1·3·5) · 레벨 성장 · CC (멈춤 · 느림 · 매혹 몫, 밀어냄) · 몸 점수 (몸일 때 따로 대비) · 재료 점수 (재료일 때 따로 대비) · 역할.
갈래 정리 · 구조별 · 이상한 것 목록."""
import glob, json, statistics as st, sys
from collections import defaultdict

D, NAMES, OUTP = sys.argv[1], sys.argv[2], sys.argv[3]
names = json.load(open(NAMES))  # id -> {name, cat, kind}
rows = [r for f in sorted(glob.glob(D + '/bal-*.json')) for r in json.load(open(f))]
SEC = 36.0  # 18초 두 판

def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None
def q(xs, p):
    xs = sorted(x for x in xs if x is not None)
    return xs[min(len(xs) - 1, int(p * (len(xs) - 1)))] if xs else None
def frac(m, k):
    return m[k] / m['alive'] if m['alive'] > 0 else 0
def lock2(m):
    # 12-01 rulefix: 잠금 = 3.5초 넘게 산 적이 저항 아닐 때 멈춘 몫 (적-초 20 넘을 때만). 예전 결과(lk 없음)면 None
    lk = m.get('lk')
    if not lk or lk['oldA'] < 20: return None
    return lk['oldStop'] / lk['oldA']
def ratio(r):
    return r['fu']['dmg'] / r['sep']['dmg'] if r['sep']['dmg'] > 0 else None

W = defaultdict(lambda: {'solo': {}, 'A': [], 'B': []})
errs = []
for r in rows:
    if r['kind'] == 'solo':
        W[r['w']]['solo'][r['lv']] = r['m']
        if r['m'].get('err'): errs.append(('혼자', r['w'], r['m']['err']))
    elif r['kind'] in ('asA', 'asB'):
        W[r['w']]['A' if r['kind'] == 'asA' else 'B'].append(r)
        for k in ('sep', 'fu'):
            if r[k].get('err'): errs.append((r['kind'], '+'.join(r['ids']), r[k]['err']))

weapons = []
for w, d in W.items():
    s1, s3, s5 = d['solo'].get(1), d['solo'].get(3), d['solo'].get(5)
    if not s3: continue
    A = [ratio(r) for r in d['A']]
    B = [ratio(r) for r in d['B']]
    bshare = [r['fu']['by'].get(w, 0) / r['fu']['dmg'] for r in d['B'] if r['fu']['dmg'] > 0]
    ashare = [r['fu']['by'].get(w, 0) / r['fu']['dmg'] for r in d['A'] if r['fu']['dmg'] > 0]
    ccA = [frac(r['fu'], 'stop') - frac(r['sep'], 'stop') for r in d['A']]
    ccB = [frac(r['fu'], 'stop') - frac(r['sep'], 'stop') for r in d['B']]
    lockA = max([frac(r['fu'], 'stop') for r in d['A']] or [0])
    lockB = max([frac(r['fu'], 'stop') for r in d['B']] or [0])
    l2 = [x for x in (lock2(r['fu']) for r in d['A'] + d['B']) if x is not None]
    weapons.append({
        'id': w, 'name': names[w]['name'], 'cat': names[w]['cat'], 'kind': names[w]['kind'],
        'dps1': round(s1['dmg'] / SEC, 1) if s1 else None, 'dps3': round(s3['dmg'] / SEC, 1), 'dps5': round(s5['dmg'] / SEC, 1) if s5 else None,
        'grow': round(s5['dmg'] / s1['dmg'], 2) if s1 and s5 and s1['dmg'] > 0 else None,
        'kills3': s3['kills'], 'leaks3': s3['leaks'],
        'stop': round(frac(s3, 'stop'), 3), 'slow': round(frac(s3, 'slow'), 3), 'charm': round(frac(s3, 'charm'), 3), 'push': round(s3['push'] / SEC, 1),
        'body': round(med(A), 2) if med(A) else None, 'bodyLo': round(q(A, 0), 2) if A else None, 'bodyHi': round(q(A, 1), 2) if A else None,
        'mat': round(med(B), 2) if med(B) else None, 'matLo': round(q(B, 0), 2) if B else None, 'matHi': round(q(B, 1), 2) if B else None,
        'bShare': round(med(bshare), 3) if bshare else None, 'aShare': round(med(ashare), 3) if ashare else None,
        'ccA': round(med(ccA), 3) if ccA else None, 'ccB': round(med(ccB), 3) if ccB else None, 'lock': round(max(lockA, lockB), 2), 'lock2': round(max(l2), 2) if l2 else None,
        'reactB': med([r['fu']['reacts'] for r in d['B']]),
    })

mb = med([w['body'] for w in weapons])
mm = med([w['mat'] for w in weapons])
for w in weapons:
    b = (w['body'] or 0) / mb
    m = (w['mat'] or 0) / mm
    w['bodyN'], w['matN'] = round(b, 2), round(m, 2)
    if b >= 1.2 and m >= 1.2: role = '둘 다'
    elif b >= m * 1.3 and b >= 1.0: role = '몸'
    elif m >= b * 1.3 and m >= 1.0: role = '재료'
    elif b < 0.75 and m < 0.75: role = '둘 다 약함'
    else: role = '보통'
    w['role'] = role

cats = defaultdict(list)
for w in weapons: cats[w['cat']].append(w)
catrows = []
for c, ws in sorted(cats.items()):
    catrows.append({'cat': c, 'n': len(ws), 'dps3': round(med([w['dps3'] for w in ws]), 1), 'grow': round(med([w['grow'] for w in ws]), 2),
                    'body': round(med([w['body'] for w in ws]), 2), 'mat': round(med([w['mat'] for w in ws]), 2),
                    'stop': round(med([w['stop'] for w in ws]), 3), 'slow': round(med([w['slow'] for w in ws]), 3), 'push': round(med([w['push'] for w in ws]), 1),
                    'roles': {r: sum(1 for w in ws if w['role'] == r) for r in ('몸', '재료', '둘 다', '보통', '둘 다 약함')}})

shapes = []
for k in ('asA', '2+1 몸에 더함', '2+1 사슬', '1+2', '3+1', '2+2'):
    rs = [r for r in rows if r['kind'] == k]
    xs = [ratio(r) for r in rs]
    xs = [x for x in xs if x is not None]
    stopd = [frac(r['fu'], 'stop') - frac(r['sep'], 'stop') for r in rs]
    leakd = [r['fu']['leaks'] - r['sep']['leaks'] for r in rs]
    shapes.append({'shape': '1+1' if k == 'asA' else k, 'n': len(rs), 'med': round(med(xs), 2), 'p10': round(q(xs, 0.1), 2), 'p90': round(q(xs, 0.9), 2),
                   'weak': sum(1 for x in xs if x < 1), 'big': sum(1 for x in xs if x > 15), 'stopd': round(med(stopd), 3), 'leakd': med(leakd)})

# 이상한 것
anom = []
for e in errs[:30]: anom.append({'kind': '오류', 'what': f'{e[0]} {e[1]}', 'detail': e[2]})
for w in weapons:
    if w['dps3'] == 0 and w['stop'] < 0.02 and w['slow'] < 0.02 and w['charm'] < 0.02 and w['push'] < 1:
        anom.append({'kind': '혼자 아무것도 안 함', 'what': f"{w['name']} ({w['cat']})", 'detail': f"피해 0 · CC 0 (Lv3 18초 두 판)"})
    if w['grow'] is not None and w['grow'] < 1.1:
        anom.append({'kind': '레벨 올려도 안 셈', 'what': f"{w['name']} ({w['cat']})", 'detail': f"Lv1→5 피해 ×{w['grow']}"})
    # 잠금: 저항 중 · 금방 죽는 적을 뺀 몫 (lock2) 이 있으면 그것으로, 없으면 예전 몫
    lk = w['lock2'] if w['lock2'] is not None else w['lock']
    if lk >= 0.6:
        anom.append({'kind': '잠금 의심 (적이 60% 넘게 멈춤)', 'what': f"{w['name']} ({w['cat']})", 'detail': f"합성 판 멈춤 몫 최대 {lk} (그냥 잰 몫 {w['lock']})"})
    if w['bShare'] is not None and w['bShare'] < 0.01 and w['stop'] < 0.02:
        anom.append({'kind': '재료로 넣으면 거의 안 일함', 'what': f"{w['name']} ({w['cat']})", 'detail': f"재료 피해 몫 {w['bShare']}"})
pairs = [r for r in rows if r['kind'] in ('asA', 'asB')]
seen = set()
for r in sorted(pairs, key=lambda r: ratio(r) or 9):
    x = ratio(r)
    if x is None or x >= 0.75: break
    key = '+'.join(r['ids'])
    if key in seen: continue
    seen.add(key)
    anom.append({'kind': '합치면 약해짐 (따로의 ¾ 미만)', 'what': ' > '.join(names[i]['name'] for i in r['ids']), 'detail': f"×{x:.2f} · 처치 {r['sep']['kills']}→{r['fu']['kills']}"})
for r in sorted(pairs, key=lambda r: -(ratio(r) or 0))[:12]:
    x = ratio(r)
    if x and x > 20:
        anom.append({'kind': '튀게 셈 (따로의 20배 넘음)', 'what': ' > '.join(names[i]['name'] for i in r['ids']), 'detail': f"×{x:.1f} · 처치 {r['sep']['kills']}→{r['fu']['kills']}"})
for r in rows:
    if r['kind'] in ('asA', 'asB') and r['fu']['leaks'] - r['sep']['leaks'] >= 6:
        anom.append({'kind': '합치면 더 놓침', 'what': ' > '.join(names[i]['name'] for i in r['ids']), 'detail': f"놓침 {r['sep']['leaks']}→{r['fu']['leaks']}"})

out = {'weapons': weapons, 'cats': catrows, 'shapes': shapes, 'anom': anom, 'medBody': mb, 'medMat': mm,
       'counts': {'jobs': len(rows), 'weapons': len(weapons), 'errors': len(errs)}}
json.dump(out, open(OUTP, 'w'), ensure_ascii=False)
print('무기', len(weapons), '오류', len(errs), '몸 가운데', mb, '재료 가운데', mm)
from collections import Counter
print('역할', Counter(w['role'] for w in weapons))
for s in shapes: print(s)
print('이상', Counter(a['kind'] for a in anom))
