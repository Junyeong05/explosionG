"""개선 gun 보정 값 만들기 (12-06): weapon-audit 두 번 (전 OLDS=gun,flock · 지금, ONLY=gun) 을 맞대어
무기마다 혼자 든 판 딜이 전과 같게 되는 피해 배율 [Lv1, Lv3, Lv5] 를 src/data/fix-gun-k.ts 로 쓴다 (기본 0.5~2.5).
  py -3 -I tools/meeting/gun-gen.py <전 audit 폴더> <지금 audit 폴더> <출력 ts>
REFINE=1: 출력 ts 의 배율에 (전 / 지금) 을 곱한다 (지금 audit 를 지금 배율로 잰 경우)."""
import glob, json, os, re, sys
old_dir, new_dir, out = sys.argv[1:4]
def load(d):
    r = {}
    for f in glob.glob(os.path.join(d, 'audit-*.json')):
        for x in json.load(open(f, encoding='utf-8')):
            r[(x['w'], x['lv'])] = x
    return r
o, n = load(old_dir), load(new_dir)
# 배율 범위 (12-07 gunrate: 고압 수포 · 미니건 요새처럼 크게 벗어나는 것은 KMIN=0.2 KMAX=5 로 넓힘)
KMIN, KMAX = float(os.environ.get('KMIN', 0.5)), float(os.environ.get('KMAX', 2.5))
cur = {}
if os.environ.get('REFINE') == '1':
    for m in re.finditer(r'^  (\w+): \[([\d.]+), ([\d.]+), ([\d.]+)\],$', open(out, encoding='utf-8').read(), re.M):
        cur[m.group(1)] = [float(m.group(i)) for i in (2, 3, 4)]
K = {}
for w in sorted({w for w, _ in o}):
    ks = []
    for i, lv in enumerate((1, 3, 5)):
        a, b = o.get((w, lv)), n.get((w, lv))
        base = cur.get(w, [1, 1, 1])[i]
        k = a['dmg'] / b['dmg'] * base if a and b and a['dmg'] > 0 and b['dmg'] > 0 else base
        ks.append(round(min(KMAX, max(KMIN, k)), 3))
    if any(abs(k - 1) > 0.03 for k in ks):
        K[w] = ks
print('보정', len(K))
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: py -3 -I tools/meeting/gun-gen.py (손으로 고치지 않는다)\n')
    f.write('/** 개선 gun: 총마다 느리게 한 뒤 혼자 든 판 딜이 전과 같게 하는 피해 배율 [Lv1, Lv3, Lv5] (기본 0.5~2.5). 없으면 1 */\n')
    f.write('export const GUN_K: Record<string, [number, number, number]> = {\n')
    for w in sorted(K):
        f.write(f'  {w}: [{K[w][0]}, {K[w][1]}, {K[w][2]}],\n')
    f.write('};\n')
