"""아웃게임 성장 모델 (11-30): meta-power.ts 봇 결과 → 페이지 숫자 · 곡선.
python3 tools/meeting/outgame-model.py <meta 폴더> <틀.html> <출력.html> <요약.json>
- 강화 한 줄의 값: 같은 씨앗 짝으로 웨이브 차 (평균)
- 피해 → 웨이브: Δ = a · ln(D) 로 맞춤 (봇 D 1 · 1.25 · 1.5 · 2 · 3 · 5)
- 판 수 곡선: 판마다 부품 (웨이브에 비례) → 화력 먼저, 성장 다음 → 웨이브 = 바탕 + a·ln(피해) + 경험치 몫
- 도감: 판마다 무기 17 (봇 평균) · Lv5 넷 · 몸 1.1 · 재료 1.3 · 금테 0.6, 몬테카를로 40번"""
import glob, json, math, random, statistics as st, sys
from collections import defaultdict

D_, TPL, OUT, SUM = sys.argv[1:5]
runs = defaultdict(dict)
for f in glob.glob(D_ + '/meta-*.json'):
    k = tuple(float(x) for x in f.split('/')[-1].split('-')[1:4])
    for r in json.load(open(f)): runs[k][r['seed']] = r
base = runs[(1.0, 1.0, 0.0)]
def diff(k):
    xs = [runs[k][s]['wave'] - base[s]['wave'] for s in runs[k] if s in base]
    return st.mean(xs), st.stdev(xs) / math.sqrt(len(xs)) if len(xs) > 1 else 0
B = {'wave': st.mean(r['wave'] for r in base.values()), 'min': st.mean(r['min'] for r in base.values()), 'parts': st.mean(r['parts'] for r in base.values()),
     'weapons': st.mean(r['weapons'] for r in base.values()), 'fused': st.mean(r['fused'] for r in base.values())}
# 피해 → 웨이브 맞춤 (원점 지나는 a·lnD)
pts = [(math.log(k[0]), diff(k)[0]) for k in runs if k[1] == 1 and k[2] == 0 and k[0] > 1]
a = sum(x * y for x, y in pts) / sum(x * x for x, y in pts)
xp = {k[1]: diff(k)[0] for k in runs if k[0] == 1 and k[2] == 0 and k[1] > 1}
bxp = (sum(math.log(x) * y for x, y in xp.items()) / sum(math.log(x) ** 2 for x in xp)) if xp else 0
bxp = max(0.0, bxp)  # 봇: 경험치 ×1.25 · ×1.5 웨이브 −0.3 · −0.5 (흔들림 안) → 0 으로
# 부품 ~ 웨이브 (모든 판)
allr = [r for v in runs.values() for r in v.values()]
pw = sum(r['parts'] * r['wave'] for r in allr) / sum(r['wave'] ** 2 for r in allr)  # 부품 ≈ pw · 웨이브
COL = {'d': 'var(--c3)', 'x': 'var(--c2)', 'l': 'var(--c1)', 'c': 'var(--c4)'}
bars = []
for k in sorted(runs):
    if k == (1.0, 1.0, 0.0): continue
    m, se = diff(k)
    D, X, L = k
    if X == 1 and L == 0: name, col = f'피해 ×{D:g}', COL['d']
    elif D == 1 and L == 0: name, col = f'경험치 ×{X:g}', COL['x']
    elif D == 1 and X == 1: name, col = f'목숨 +{L:g}', COL['l']
    else: name, col = f'피해 ×{D:g} · 경험치 ×{X:g} · 목숨 +{L:g}', COL['c']
    bars.append({'name': name, 'd': round(m, 1), 'se': round(se, 1), 'col': col, 'k': k})
order = lambda b: (0 if '피해' in b['name'] and '·' not in b['name'] else 1 if '경험치' in b['name'] and '·' not in b['name'] else 2 if '목숨' in b['name'] and '·' not in b['name'] else 3, b['k'])
bars.sort(key=order)
for b in bars: del b['k']
if any('·' in b['name'] for b in bars):
    for b in bars:
        if '·' in b['name']: b['name'] = '셋 함께'

# 작업대 모델
FIRE = [500 + 400 * n for n in range(30)]
GROW = [800 + 600 * n for n in range(10)]
LIFE = [2000, 4000, 8000]
def wave_of(dmg, xpm, life, mast):
    w = B['wave'] + a * math.log(dmg * (1 + mast)) + bxp * math.log(xpm)
    return w + life * (lifeper if lifeper else 0)
lifeper = (diff((1.0, 1.0, 2.0))[0] / 2) if (1.0, 1.0, 2.0) in runs else 0
def sim(N, use_mast, use_shop=True):
    parts = 0; f = g = l = 0; xs = []; ys = []; r30 = None
    for k in range(1, N + 1):
        mast = min(10, k / 10) * 0.02 * 0.6 if use_mast else 0  # 평균 단 × 2% × 쓰는 갈래 몫(0.6)
        w = wave_of(1 + 0.05 * f, 1 + 0.04 * g, l, mast) if use_shop else wave_of(1, 1, 0, mast)
        parts += pw * w
        while use_shop:
            opts = []
            if f < 30: opts.append(('f', FIRE[f]))
            # 성장(경험치) 줄은 봇에서 웨이브를 안 밀어 모델에서 안 산다 (레벨 상한 정한 뒤 다시)
            if l < 3 and l * 8 < f + 1: opts.append(('l', LIFE[l]))
            if not opts: break
            n, c = min(opts, key=lambda o: o[1])
            if parts < c: break
            parts -= c
            if n == 'f': f += 1
            elif n == 'g': g += 1
            else: l += 1
        if f >= 30 and r30 is None: r30 = k
        xs.append(k); ys.append(round(w, 2))
    return xs, ys, r30
N = 300
xs, y0, _ = sim(N, False, False)
_, y1, r30 = sim(N, False)
_, y2, _ = sim(N, True)
step = 0.05 / (1 + 0.05 * 8) * a  # 화력 8 → 9 단
model = {'xs': xs[::5], 'series': [
    {'name': '강화 없음', 'col': 'var(--c5)', 'ys': y0[::5]},
    {'name': '작업대', 'col': 'var(--c3)', 'ys': y1[::5]},
    {'name': '작업대 + 숙련', 'col': 'var(--c4)', 'ys': y2[::5]}],
    'w25': round(a * math.log(2.5), 1), 'w15': round(a * math.log(1.5), 1), 'runs30': r30 or N, 'step8': round(step, 2), 'fireTotal': sum(FIRE)}

# 도감 몬테카를로
random.seed(7)
W, NWEAP = 327, 17
T = 40
acc = defaultdict(lambda: [0.0] * (N + 1))
for t in range(T):
    s1 = set(); s2 = set(); s3 = set(); s4 = set(); g5 = set()
    for k in range(1, N + 1):
        own = random.sample(range(W), NWEAP)
        s1.update(own)
        s2.update(random.sample(own, 4))
        nb = 1 + (random.random() < 0.1)
        bodies = random.sample(own, nb); s3.update(bodies)
        mats = random.sample([x for x in own if x not in bodies], 1 + (random.random() < 0.3)); s4.update(mats)
        if random.random() < 0.6: g5.add(random.choice(own))
        acc['1'][k] += len(s1) / T; acc['2'][k] += len(s2) / T; acc['34'][k] += (len(s3) + len(s4)) / T; acc['all'][k] += (len(s1) + len(s2) + len(s3) + len(s4) + 2 * len(g5)) / T
dx = list(range(0, N + 1, 5))
model['dexX'] = dx
model['dex'] = [
    {'name': '합계 (무기고 Lv)', 'col': 'var(--c4)', 'ys': [round(acc['all'][k]) for k in dx]},
    {'name': '★ 써 봄', 'col': 'var(--c1)', 'ys': [round(acc['1'][k]) for k in dx]},
    {'name': '★ Lv5', 'col': 'var(--c2)', 'ys': [round(acc['2'][k]) for k in dx]},
    {'name': '★ 몸 + 재료', 'col': 'var(--c3)', 'ys': [round(acc['34'][k]) for k in dx]}]
def when(lv):
    for k in range(1, N + 1):
        if acc['all'][k] >= lv: return k
    return None
LAD = [(20, '시작 무기 셋 중 고르기', '첫 판 끝에 거의 바로'), (100, '합성 기록 · 다시 해 보기', '합성을 몇 번 해 본 뒤'),
       (200, '레벨 묶음 ×3', '레벨 업 고르기 28번 → 10번 남짓'), (350, '웨이브 압축 ×3', '아는 구간을 빨리 지나기'),
       (550, '위험도 2~5', '적 +15%/단, 부품 · 숙련 +15%/단. 판 밖 성장이 보이는 주 축'), (800, '레벨 묶음 ×5 · 웨이브 압축 ×5', ''), (1000, '위험도 6~10', '몸 · 재료 별이 긴 꼬리')]
model['ladder'] = []
for lv, what, note in LAD:
    k = when(lv)
    model['ladder'].append({'when': f'판 {k}' if k else f'{N}판 +', 'what': f'Lv {lv} · {what}', 'note': note})
model['ladder'].insert(0, {'when': '판 1', 'what': '도감 · 작업대 · 일일 도전', 'note': '첫 결산에서 별 20개 안팎, 작업대 화력 1단'})
bot = {'base': B, 'bars': bars, 'a': a, 'bxp': bxp, 'lifeper': lifeper, 'pw': pw}
html = open(TPL).read().replace('__BOT__', json.dumps(bot, ensure_ascii=False)).replace('__MODEL__', json.dumps(model, ensure_ascii=False))
open(OUT, 'w').write(html)
json.dump({'bot': bot, 'model': {k: v for k, v in model.items() if k not in ('series', 'dex', 'xs', 'dexX')}}, open(SUM, 'w'), ensure_ascii=False, indent=1)
print('바탕', {k: round(v, 1) for k, v in B.items()}, 'a', round(a, 2), 'bxp', round(bxp, 2), 'life', round(lifeper, 2), 'pw', round(pw, 1))
for b in bars: print(b)
print('w25', model['w25'], 'w15', model['w15'], 'runs30', model['runs30'], 'step8', model['step8'])
print('end waves', y0[-1], y1[-1], y2[-1], 'at100', y1[99], y2[99])
for r in model['ladder']: print(r)
