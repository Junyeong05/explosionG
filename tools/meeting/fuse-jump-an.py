"""fuse-jump.ts 결과 요약: py -3 -I tools/meeting/fuse-jump-an.py <폴더> [<폴더2> ...] (폴더 안 fj-<꼬리표>-*.json 마다)"""
import glob, io, json, re, statistics as st, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
q = lambda a, p: a[min(len(a) - 1, int(len(a) * p))]
for d in sys.argv[1:]:
    for t in sorted({re.sub(r'-\d+\.json$', '', f.split('fj-', 1)[1]) for f in glob.glob(f'{d}/fj-*.json')}):
        rs = [r for p in glob.glob(f'{d}/fj-{t}-*.json') for r in json.load(open(p, encoding='utf-8'))]
        F = [f for r in rs for f in r['fus'] if f['pre'] > 0 and f['oPre'] > 0 and f['oPost'] > 0]
        j = sorted(f['post1'] / f['pre'] for f in F)
        j2 = sorted(f['post2'] / f['pre'] for f in F)
        sh = st.median(f['post1'] / (f['post1'] + f['oPost']) for f in F)
        print(f"{d.split('/')[-1]}/{t}: 판 {len(rs)} 웨이브 {st.mean(r['wave'] for r in rs):.2f} · 합성 {len(F)} ({len(F)/len(rs):.1f}/판) · 몸/둘 가운데 ×{q(j,.5):.2f} 25% ×{q(j,.25):.2f} 75% ×{q(j,.75):.2f} 90% ×{q(j,.9):.2f} · 15~30초 ×{q(j2,.5):.2f} · 몸 몫 {sh:.0%} · 레벨 {st.mean(f['lvPre'] for f in F):.1f}→{st.mean(f['lvPost'] for f in F):.1f}")
