"""성장 체감 측정 분석 (tools/meeting/growth-g.ts 결과): python3 tools/meeting/growth-g.py <폴더>... [--est]
목표 (11-28 체감 회의 G): 고른 카드 가운데 ≥ +10% (웨이브 구간마다) · 죽은 카드(+2% 미만) ≤ 15~30% · 8웨이브 뒤 1등 몸 몫 ≤ 50% ·
새 무기 판 몫 ≥ 3% · 합성 카드 ≥ +25% · 판 길이 21웨이브 ±15%
"""
import glob, json, statistics as st, sys

def load(d):
    rows = []
    for f in sorted(glob.glob(f'{d}/growth*.json')):
        rows += json.load(open(f))
    picks = [p for r in rows for p in r['picks'] if p['noise'] is not None]
    for p in picks:
        p['ev'] = {k: e for k, e in p['ev'].items() if e.get('step') is not None}
    return rows, picks

med = lambda a: st.median(a) if a else float('nan')
def q(a, x):
    a = sorted(a)
    return a[min(len(a) - 1, int(x * len(a)))] if a else float('nan')
PH = [('w1-7', 1, 7), ('w8-14', 8, 14), ('w15+', 15, 999)]

args = [a for a in sys.argv[1:] if not a.startswith('--')]
print(f"{'안':22s} {'웨이브':>10s} | {'고른 카드 w1-7 · 8-14 · 15+ · 전체':>34s} | {'죽은':>5s} | {'1등 8+':>6s} {'8-14':>5s} {'15+':>5s} | {'새 몫':>5s} | {'합성':>5s} | {'새 카드 8-14 · 15+':>16s} | 고름/판")
for d in args:
    rows, picks = load(d)
    if not rows:
        continue
    waves = [r['wave'] for r in rows]
    pk = lambda P: [p['ev'][p['pick']]['step'] for p in P if p['pick'] in p['ev'] and not p['ev'][p['pick']].get('hand')]
    ph = [pk([p for p in picks if a <= p['wave'] <= b]) for _, a, b in PH]
    cards = [e for p in picks for e in p['ev'].values() if not e.get('hand')]
    dead = sum(1 for e in cards if e['step'] < 0.02) / max(1, len(cards))
    W = [w for r in rows for w in r['windows']]
    t8 = [w['topShare'] for w in W if w['wave'] >= 8]
    t814 = [w['topShare'] for w in W if 8 <= w['wave'] <= 14]
    t15 = [w['topShare'] for w in W if w['wave'] >= 15]
    fr = [s for w in W if w['wave'] >= 8 for s in w['fresh']]
    fz = [e['step'] for e in cards if e['kind'] in ('fuseNew', 'fuseGrow')]
    nw = lambda a, b: [e['step'] for p in picks if a <= p['wave'] <= b for e in p['ev'].values() if e['kind'] == 'new' and not e.get('hand')]
    print(f"{d.rstrip('/').split('/')[-1][:22]:22s} {med(waves):4.0f} ({q(waves,.25):.0f}~{q(waves,.75):.0f}) | {' · '.join(f'{med(x):+4.0%}' for x in ph)} · {med(pk(picks)):+4.0%} | {dead:5.0%} | {med(t8):6.0%} {med(t814):5.0%} {med(t15):5.0%} | {med(fr):5.1%} | {med(fz):+5.0%} | {med(nw(8,14)):+6.0%} · {med(nw(15,999)):+5.0%} | {med([len(r['picks']) for r in rows]):.0f}")
    if '--est' in sys.argv:
        for kind in ['new', 'upSep', 'upBody', 'passive', 'fuseNew', 'fuseGrow']:
            E = [e for e in cards if e['kind'] == kind and e.get('est') is not None]
            if len(E) < 5:
                continue
            xs = [e['est'] for e in E]; ys = [e['step'] for e in E]
            mx, my = st.mean(xs), st.mean(ys)
            sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys)); sxx = sum((x - mx) ** 2 for x in xs); syy = sum((y - my) ** 2 for y in ys)
            r = sxy / (sxx * syy) ** 0.5 if sxx > 0 and syy > 0 else float('nan')
            lo = [e['step'] for e in E if e['est'] < 0.03]
            hi = [e['step'] for e in E if e['est'] >= 0.03]
            print(f"   어림 {kind:9s} n{len(E):4d} 상관 {r:+.2f} 어림 가운데 {med(xs):+.1%} 잰 가운데 {med(ys):+.1%} | 어림<3%: n{len(lo)} 잰 {med(lo):+.1%} · 어림≥3%: 잰 {med(hi):+.1%}")
        cap = [w.get('cap', 0) for w in W if w['wave'] >= 8]
        if cap:
            print(f"   몫 상한 켜진 시간 (8웨이브 뒤) {st.mean(cap):.0%} · 몸 배율 가운데 {med([w['capF'] for w in W if w['wave'] >= 8 and w.get('cap')]):.2f} · 넘침 배율 가운데 {med([w['boost'] for w in W if w['wave'] >= 8 and w.get('cap')]):.2f}")
