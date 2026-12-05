"""arm-count.ts 결과 요약: py -3 -I tools/meeting/arm-count-an.py <폴더> [<출력 json>]"""
import glob, io, json, re, statistics as st, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tags = sorted({re.sub(r'-\d+\.json$', '', f.split('arm-', 1)[1]) for f in glob.glob(f'{sys.argv[1]}/arm-*.json')}, key=lambda t: (t != 'now', t))
WS = [1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 24]
out = {}
for t in tags:
    rs = [r for f in glob.glob(f'{sys.argv[1]}/arm-{t}-*.json') for r in json.load(open(f, encoding='utf-8'))]
    o = {'runs': len(rs), 'wave': round(st.mean(r['wave'] for r in rs), 2), 'min': round(st.mean(r['min'] for r in rs), 2), 'w': {}}
    for w in WS:
        xs = [r['waves'][w] for r in rs if w < len(r['waves']) and r['waves'][w]]
        if len(xs) < 8:
            continue
        m = lambda k: round(st.mean(x[k] for x in xs), 2)
        o['w'][w] = {'n': len(xs), 'arms': m('arms'), 'bodies': m('bodies'), 'lv': m('lv'), 'near': m('near'), 'leak': m('leak'), 'alive': m('alive'),
                     'ttk': round(st.median(x['ttk'] for x in xs if x['ttk'] is not None), 2), 'near80': round(sum(x['near'] > 0.8 for x in xs) / len(xs), 2)}
    out[t] = o
    print(f"\n== {t}: {o['runs']}판 웨이브 {o['wave']} · {o['min']}분")
    print('웨이브 | 무기 | 몸 | 레벨 합 | 가장 가까이 (0~1) | 80% 넘은 판 | 샌 목숨 | 화면 적 | 잡는 시간')
    for w, b in o['w'].items():
        print(f"{w:>3} | {b['arms']} | {b['bodies']} | {b['lv']} | {b['near']} | {b['near80']} | {b['leak']} | {b['alive']} | {b['ttk']}초")
if len(sys.argv) > 2:
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
