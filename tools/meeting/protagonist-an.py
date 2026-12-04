"""판의 주인공 요약: python3 tools/meeting/protagonist-an.py <폴더> [태그 ...]
태그마다 4분 뒤 30초 창의 1·2·3등 몫 가운데 · 몸 수 · 2% 못 내는 몸 · 15% 넘는 몸 · 끝 웨이브 · 판 시간 · 합성 수"""
import glob, json, os, statistics as st, sys

d = sys.argv[1]
tags = sys.argv[2:] or sorted({os.path.basename(f).rsplit('-', 1)[0] for f in glob.glob(f'{d}/hero-*.json')})
med = lambda xs: st.median(xs) if xs else 0
out = {}
for t in tags:
    rows = [r for f in glob.glob(f'{d}/{t}-[0-9].json') for r in json.load(open(f, encoding='utf-8'))]
    if not rows:
        continue
    S = [s for r in rows for s in r['samples'] if s['min'] >= 4]
    late = [s for r in rows for s in r['samples'] if s['min'] >= 8]
    g = lambda ss, k: med([(s['s'] + [0, 0, 0, 0])[k] for s in ss])
    o = {
        'runs': len(rows),
        'wave': med([r['wave'] for r in rows]),
        'min': round(med([r['min'] for r in rows]), 1),
        'fused': med([r['fused'] for r in rows]),
        's1': round(g(S, 0), 3), 's2': round(g(S, 1), 3), 's3': round(g(S, 2), 3),
        's1late': round(g(late, 0), 3), 's2late': round(g(late, 1), 3), 's3late': round(g(late, 2), 3),
        'bodies': med([s['bodies'] for s in S]), 'bodiesLate': med([s['bodies'] for s in late]),
        'idle': med([s['idle'] for s in S]), 'idleLate': med([s['idle'] for s in late]),
        'heroes': med([s['heroes'] for s in S]),
        'a1': round(med([(s['a'] + [0])[0] for s in S]), 3),
        # 2등이 15% 넘는 창 비율
        'two15': round(sum(1 for s in S if len(s['s']) > 1 and s['s'][1] >= 0.15) / max(1, len(S)), 2),
        'three10': round(sum(1 for s in S if len(s['s']) > 2 and s['s'][2] >= 0.10) / max(1, len(S)), 2),
    }
    # 합친 몸 수별 1·2등 몫 (4분 뒤)
    for n in (0, 1, 2, 3):
        ss = [x for x in S if x.get('fb', -1) == n]
        if ss:
            o[f'fb{n}'] = [len(ss), round(g(ss, 0), 3), round(g(ss, 1), 3), round(g(ss, 2), 3)]
    o['nS'] = len(S); o['nLate'] = len(late)
    out[t] = o
    print(t, json.dumps(o, ensure_ascii=False))
json.dump(out, open(f'{d}/summary.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
