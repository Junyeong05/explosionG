"""unit-check.ts 결과 요약: [OLD=unit+norm] py -3 -I tools/meeting/unit-check-an.py <폴더> [<출력 json>] (OLD = 비교할 고치기 전 꼬리표)"""
import glob, io, json, os, statistics as st, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BANDS = ['1-3', '4-7', '8-12', '13-17', '18-22', '23+']
out = {}
OLD = 'old-' + os.environ.get('OLD', 'unit+norm')
for tag in ('now', OLD):
    rs = []
    for f in glob.glob(f'{sys.argv[1]}/unit-{tag}-*.json'):
        rs += json.load(open(f, encoding='utf-8'))
    o = {'runs': len(rs), 'wave': round(st.mean(r['wave'] for r in rs), 2), 'min': round(st.mean(r['min'] for r in rs), 2), 'bands': []}
    for i, b in enumerate(BANDS):
        hpN = [x for r in rs for x in r['bands'][i]['hpN']]
        hp = [x for r in rs for x in r['bands'][i]['hp']]
        hit = sorted(x for r in rs for x in r['bands'][i]['hit'])
        ttk = [x for r in rs for x in r['bands'][i]['ttk']]
        sec = sum(r['bands'][i]['sec'] for r in rs)
        dmg = sum(r['bands'][i]['dmg'] for r in rs)
        if not hit:
            continue
        o['bands'].append({'w': b, 'hpN': round(st.mean(hpN), 1) if hpN else None, 'hp': round(st.mean(hp), 1), 'hitMed': round(st.median(hit), 2),
                           'hit90': round(hit[int(len(hit) * .9)], 1), 'hitMax': round(hit[-1], 1), 'dps': round(dmg / max(1, sec), 1),
                           'ttk': round(st.median(ttk), 2) if ttk else None, 'n': len(hp),
                           'hit99': round(hit[int(len(hit) * .99)], 1)})
    out[tag] = o
N, O = out['now'], out[OLD]
print('판', N['runs'], '웨이브 지금', N['wave'], '전', O['wave'], '· 분', N['min'], O['min'])
print('웨이브 | 보통 적 체력 전→지금 (배) | 한 방 가운데 | 한 방 90% | 99% | 가장 큰 | 초당 피해 | 잡는 시간')
for a, b in zip(O['bands'], N['bands']):
    print(f"{a['w']:>5} | {a['hpN']}→{b['hpN']} (×{b['hpN']/a['hpN']:.3f}) | {a['hitMed']}→{b['hitMed']} | {a['hit90']}→{b['hit90']} | {a['hit99']}→{b['hit99']} | {a['hitMax']}→{b['hitMax']} | {a['dps']}→{b['dps']} | {a['ttk']}→{b['ttk']}초")
if len(sys.argv) > 2:
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
