"""개선 thin 보정 값 만들기 (12-06).

weapon-audit 두 번 (전 OLDS=thin · 줄이고 보정 없이 THIN_COMP=0) 을 맞대어, 무기마다 혼자 든 판 딜이 전과 같게 되는 피해 배율 (Lv1 · 3 · 5 기하 평균) 을
src/data/fix-thin-k.ts 로 쓴다. 물체 수 최대 (maxAct) 전/후도 요약.
  py -3 -I tools/meeting/thin-gen.py <전 audit 폴더> <보정 없는 audit 폴더> <출력 ts>
다듬기 (한 번 더): 지금 배율로 잰 audit 를 둘째에, REFINE=1 이면 출력 ts 의 배율에 (전 / 지금) 을 곱한다.
"""
import glob
import json
import math
import os
import sys

old_dir, nc_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]


def load(d):
    rows = {}
    for f in glob.glob(os.path.join(d, 'audit-*.json')):
        for r in json.load(open(f, encoding='utf-8')):
            rows[(r['w'], r['lv'])] = r
    return rows


old, nc = load(old_dir), load(nc_dir)
cur = {}
if os.environ.get('REFINE') == '1':
    import re
    for m in re.finditer(r'^  (arm_\w+): ([\d.]+),$', open(out, encoding='utf-8').read(), re.M):
        cur[m.group(1)] = float(m.group(2))
ws = sorted({w for w, _ in old})
K = {}
act_o, act_n = [], []
for w in ws:
    rs = []
    for lv in (1, 3, 5):
        a, b = old.get((w, lv)), nc.get((w, lv))
        if not a or not b:
            continue
        act_o.append(a['maxAct'])
        act_n.append(b['maxAct'])
        if a['dmg'] > 0 and b['dmg'] > 0:
            rs.append(a['dmg'] / b['dmg'])
    if not rs:
        continue
    k = math.exp(sum(math.log(x) for x in rs) / len(rs)) * cur.get(w, 1)
    k = min(4.0, max(0.8, k))
    if abs(k - 1) > 0.02:
        K[w] = round(k, 3)

ks = sorted(K.values())
print(f'무기 {len(ws)} · 보정 {len(K)} · 배율 가운데 {ks[len(ks) // 2]:.2f} · 10% {ks[len(ks) // 10]:.2f} · 90% {ks[len(ks) * 9 // 10]:.2f}')
mo, mn = sum(act_o) / len(act_o), sum(act_n) / len(act_n)
print(f'혼자 든 판 물체 수 최대 평균: 전 {mo:.1f} → 지금 {mn:.1f} ({mn / mo * 100:.0f}%)')
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// 만든 파일: py -3 -I tools/meeting/thin-gen.py (손으로 고치지 않는다)\n')
    f.write('/** 개선 thin: 무기마다 줄인 뒤 한 발 피해 배율 (혼자 든 판 딜이 전과 같게, Lv1 · 3 · 5 기하 평균, 0.8~4). 없으면 이론 값 */\n')
    f.write('export const THIN_K: Record<string, number> = {\n')
    for w in sorted(K):
        f.write(f'  {w}: {K[w]},\n')
    f.write('};\n')
