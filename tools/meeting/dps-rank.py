"""무기 딜 랭킹 · 편차 (12-05): weapon-audit 결과 (혼자 Lv1 · 3 · 5, 씨앗 여섯, 18초) → 표 페이지 데이터.
  [OLD=<고치기 전 result.json>] py -3 -I tools/meeting/dps-rank.py <audit 폴더> <meta.json> <출력 json> [<틀 page.tpl.html> <페이지 html>]
meta.json = [{id, name, emoji, cat, fusion}] (ARMS 공격 무기). 초당 딜 = 피해 합 / 씨앗 수 / 18초.
"""
import glob
import json
import math
import statistics as st
import sys

SEC = 18
MIN_D = 0.2  # 피해 없는 무기로 치는 선 (Lv5 초당, 단위 고침 뒤 고압 수포 0.8)
src, meta_p, out_p = sys.argv[1], sys.argv[2], sys.argv[3]
meta = {m['id']: m for m in json.load(open(meta_p, encoding='utf-8'))}
rows = []
for f in sorted(glob.glob(f'{src}/audit-*.json')):
    rows += json.load(open(f, encoding='utf-8'))

LV = (1, 3, 5)
CTL, PUSH = 30, 800  # 제어 무기로 치는 선 (Lv5 기준, 공격 무기의 위 10% 언저리)
W = {}
for r in rows:
    m = meta[r['w']]
    w = W.setdefault(r['w'], {'id': r['w'], 'name': m['name'], 'emoji': m['emoji'], 'cat': m['cat'], 'fusion': m['fusion']})
    per = [p / SEC for p in r['per']]
    w[f'd{r["lv"]}'] = round(sum(per) / len(per), 1)
    mu = sum(per) / len(per)
    w[f'cv{r["lv"]}'] = round(st.pstdev(per) / mu, 3) if mu > 0 else 0
    if r['lv'] == 5:
        # 제어: 적을 멈춤 · 느리게 · 매혹한 적-초 (판 하나), 밀어낸 거리 (px, 판 하나)
        w['ctl'] = round((r['stop'] + r['slow'] + r['charm']) / len(per))
        w['push'] = round(r['push'] / len(per))
        w['util'] = w['ctl'] >= CTL or w['push'] >= PUSH
    if r.get('err'):
        w['err'] = r['err']


def q(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo, hi = math.floor(k), math.ceil(k)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def gini(xs):
    xs = sorted(xs)
    n = len(xs)
    s = sum(xs)
    return sum((2 * i - n + 1) * x for i, x in enumerate(xs)) / (n * s)


def summary(xs):
    med = st.median(xs)
    mean = sum(xs) / len(xs)
    lg = [math.log(x) for x in xs]
    return {
        'n': len(xs), 'mean': round(mean, 1), 'median': round(med, 1), 'sd': round(st.pstdev(xs), 1),
        'cv': round(st.pstdev(xs) / mean, 3), 'geo': round(math.exp(sum(lg) / len(lg)), 1),
        'logsd': round(st.pstdev(lg), 3),
        'min': round(min(xs), 1), 'max': round(max(xs), 1),
        'p10': round(q(xs, .1), 1), 'p25': round(q(xs, .25), 1), 'p75': round(q(xs, .75), 1), 'p90': round(q(xs, .9), 1),
        'gini': round(gini(xs), 3),
        'in25': round(sum(1 for x in xs if .75 <= x / med <= 1.25) / len(xs), 3),
        'in50': round(sum(1 for x in xs if .5 <= x / med <= 1.5) / len(xs), 3),
        'under50': sum(1 for x in xs if x < med * .5),
        'over2': sum(1 for x in xs if x > med * 2),
        'top10share': round(sum(sorted(xs)[-max(1, len(xs) // 10):]) / sum(xs), 3),
    }


ws = list(W.values())
base = [w for w in ws if not w['fusion']]
zero = [w for w in base if w.get('d5', 0) < MIN_D]
live = [w for w in base if w.get('d5', 0) >= MIN_D]
out = {'levels': {}, 'cats': {}, 'zero': [w['id'] for w in zero], 'sec': SEC}
for L in LV:
    xs = [w[f'd{L}'] for w in live if w[f'd{L}'] > 0]
    S = summary(xs)
    out['levels'][L] = S
    out.setdefault('pure', {})[L] = summary([w[f'd{L}'] for w in live if w[f'd{L}'] > 0 and not w['util']])
    order = sorted(live, key=lambda w: -w[f'd{L}'])
    lmean = math.log(S['geo'])
    for i, w in enumerate(order):
        d = w[f'd{L}']
        w[f'r{L}'] = i + 1
        w[f'vm{L}'] = round(d / S['mean'] - 1, 3)  # 평균보다 몇 %
        w[f'vx{L}'] = round(d / S['median'], 3)  # 중간값의 몇 배
        w[f'z{L}'] = round((math.log(d) - lmean) / S['logsd'], 2) if d > 0 else None
for w in ws:
    if w.get('d1', 0) > 0:
        w['g'] = round(w['d5'] / w['d1'], 2)
cats = sorted({w['cat'] for w in live})
for c in cats:
    cw = [w for w in live if w['cat'] == c]
    o = {}
    for L in LV:
        xs = [w[f'd{L}'] for w in cw if w[f'd{L}'] > 0]
        cm = st.median(xs)
        o[L] = {'n': len(xs), 'median': round(cm, 1), 'min': round(min(xs), 1), 'max': round(max(xs), 1),
                'spread': round(max(xs) / min(xs), 1), 'vx': round(cm / out['levels'][L]['median'], 3),
                'cv': round(st.pstdev(xs) / (sum(xs) / len(xs)), 3)}
        for w in cw:
            w[f'cx{L}'] = round(w[f'd{L}'] / cm, 3)
    out['cats'][c] = o
fus = [w for w in ws if w['fusion']]
out['weapons'] = sorted(ws, key=lambda w: (w['fusion'], -(w.get('d5') or 0)))
json.dump(out, open(out_p, 'w', encoding='utf-8'), ensure_ascii=False)

for L in LV:
    S = out['levels'][L]
    print(f"Lv{L}", {k: S[k] for k in ('n', 'mean', 'median', 'geo', 'cv', 'logsd', 'min', 'max', 'p10', 'p90', 'in25', 'in50', 'under50', 'over2', 'gini', 'top10share')})
for L in LV:
    S = out['pure'][L]
    print(f"pure Lv{L}", {k: S[k] for k in ('n', 'mean', 'median', 'cv', 'logsd', 'min', 'max', 'p10', 'p90', 'in25', 'in50', 'under50', 'over2')})
print('util', sum(1 for w in live if w['util']))
print('zero', [(w['id'], w['cat']) for w in zero])
print('err', [(w['id'], w['err']) for w in ws if w.get('err')])
L = 5
print('TOP', [(w['name'], w['cat'], w['d5'], w['vx5']) for w in sorted(live, key=lambda w: -w['d5'])[:15]])
print('BOT', [(w['name'], w['cat'], w['d5'], w['vx5']) for w in sorted(live, key=lambda w: w['d5'])[:15]])
print('CATS', sorted([(c, out['cats'][c][5]['median'], out['cats'][c][5]['vx'], out['cats'][c][5]['spread']) for c in cats], key=lambda x: -x[1]))
if len(sys.argv) > 5:
    import re
    lab = dict(re.findall(r"^\s+(\w+): '([^']+)',", open('src/data/chaos.ts', encoding='utf-8').read().split('CATEGORY_LABEL')[1].split('};')[0], re.M))
    keep = ('name', 'emoji', 'cat', 'fusion', 'd1', 'd3', 'd5', 'cv5', 'g', 'ctl', 'push', 'util')
    data = {'catName': {c: lab[c] for c in lab if c not in ('wall', 'passive')}, 'md5': out['levels'][5]['median'],
            'w': [{k: w[k] for k in keep if k in w} for w in out['weapons']]}
    # OLD=<고치기 전 result.json> 이면 같이 넣어 페이지에서 전 / 지금을 바꿔 본다
    if __import__('os').environ.get('OLD'):
        od = json.load(open(__import__('os').environ['OLD'], encoding='utf-8'))
        data['old'] = [{k: w[k] for k in keep if k in w} for w in od['weapons']]
        data['oldMd5'] = od['levels']['5']['median']
    tpl = open(sys.argv[4], encoding='utf-8').read()
    open(sys.argv[5], 'w', encoding='utf-8').write(tpl.replace('__DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':'))))
print('FUS', [(w['name'], w.get('d5')) for w in fus])
