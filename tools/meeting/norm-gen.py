"""개선 norm 표 만들기 (12-05): weapon-audit 결과 → src/data/fix-norm.ts (무기마다 피해 배율).
  py -3 -I tools/meeting/norm-gen.py <dps-rank result.json> [<이번 표를 켠 채 잰 result.json>]
첫 판: 배율 = 목표 / 지금. 둘째 판부터 (켠 채 잰 결과를 주면): 배율 = 지금 배율 × 목표 / 켠 채 잰 값.
지금 = 무기 초당 딜이 레벨마다 전체 가운데의 몇 배인지 (Lv1 · 3 · 5 기하 평균).
목표: 딜 무기는 지금^K 를 [LO, HI] 로 자름, 제어 무기 (멈춤 · 느림 · 매혹 · 밀기 큰 것) 는 [CLO, CHI].
피해 없는 주문 · 밀기 전용 고압 수포 (지금 ×0.1 아래 제어) 는 그대로 (1).
"""
import json
import math
import re
import sys

K, LO, HI = 0.35, 0.8, 1.25
# 성장 (Lv5 / Lv1): 가운데 쪽으로 G^GK · 가운데^(1-GK), 가운데의 1/GB ~ GB 배로 자름. 기본 쿨 GCD 초 넘는 큰 한 방은 18초 판에서 한두 번만 쏴서 성장이 안 보여 뺌
GK, GB, GCD = 0.4, 1.35, 9
CLO, CHI = 0.6, 1.0
# 배율 상한: 매혹 · 블랙홀처럼 피해가 무기 배율을 안 따라가는 무기는 올려도 안 오르고, 합성 반응 (몸 배율) 만 부푼다
MMAX = 2.0
# 고른 뒤 봇 판 웨이브가 예전과 같게 적 체력 배율 (센 무기가 깎여 봇 48판 21.8 → 19.8 웨이브)
HPC = float(__import__('os').environ.get('HPC', 0.9))
OUT = 'src/data/fix-norm.ts'


def load(p):
    d = json.load(open(p, encoding='utf-8'))
    return {w['id']: w for w in d['weapons']}


def ratio(w):
    return math.exp(sum(math.log(max(w[f'vx{L}'], 1e-3)) for L in (1, 3, 5)) / 3)


base = load(sys.argv[1])
cur, curg = {}, {}
try:
    txt = open(OUT, encoding='utf-8').read()
    head, _, tail = txt.partition('export const GROW')
    cur = {k: float(v) for k, v in re.findall(r"(arm_\w+): ([0-9.]+)", head)}
    curg = {k: float(v) for k, v in re.findall(r"(arm_\w+): ([0-9.]+)", tail)}
except FileNotFoundError:
    pass
specs = json.load(open('docs/design/dps-rank/specs.json', encoding='utf-8'))
gs = sorted(w['g'] for w in base.values() if not w['fusion'] and 'vx1' in w and w.get('g'))
GMED = gs[len(gs) // 2]
now = load(sys.argv[2]) if len(sys.argv) > 2 else None

table = {}
grow = {}
for id_, w in base.items():
    if w['fusion'] or w.get('d5', 0) < 1 or 'vx1' not in w:
        continue
    r0 = ratio(w)
    if w['util'] and r0 < 0.1:
        continue
    lo, hi = (CLO, CHI) if w['util'] else (LO, HI)
    t = min(hi, max(lo, r0 ** K))
    if now:
        m = cur.get(id_, 1.0) * t / ratio(now[id_])
    else:
        m = t / r0
    m = round(min(MMAX, m), 3)
    if abs(m - 1) > 0.02:
        table[id_] = m
    # 성장: 레벨 L 피해 × g^((L-3)/2) → Lv5/Lv1 이 g² 배
    if (specs.get(id_, {}).get('cd') or 0) > GCD or not w.get('g'):
        continue
    gt = min(GMED * GB, max(GMED / GB, w['g'] ** GK * GMED ** (1 - GK)))
    gnow = now[id_]['g'] if now else w['g']
    g = round(curg.get(id_, 1.0) * math.sqrt(gt / gnow), 3) if now else round(math.sqrt(gt / w['g']), 3)
    if abs(g - 1) > 0.02:
        grow[id_] = g

lines = [f'  {k}: {v},' for k, v in sorted(table.items())]
src = f"""/**
 * 개선 norm (12-05, 유저: "딜 강한 애 + 딜 강한 애 → 딜 포텐 폭발이 걱정. 기본 무기는 딜이 다 높지 않게, 편차도 크지 않게").
 * 기본 무기마다 피해 배율 (Chaos.dmgMul). 혼자 든 판 초당 딜이 전체 가운데의 몇 배인지 (Lv1 · 3 · 5 기하 평균) 를
 * 딜 무기는 ×{LO}~{HI}, 제어 무기 (멈춤 · 느림 · 매혹 · 밀기 큰 것) 는 ×{CLO}~{CHI} 로 모은다 (지금^{K} 를 자름).
 * 만든 것: tools/meeting/norm-gen.py (측정 weapon-audit → dps-rank.py). 정리 docs/design/dps-rank.md. 고치기 전 꼬리표 'norm'.
 * 피해 없는 주문 · 밀기 전용 고압 수포 · 합성 레시피 무기는 없음 (1).
 */
export const NORM: Record<string, number> = {{
{chr(10).join(lines)}
}};

/** 고르기로 센 무기가 깎인 만큼 도파민 모드 적 체력 (World.spawnEnemy, 봇 판 웨이브를 예전에 맞춤) */
export const NORM_HP = {HPC};

/** 성장 고르기: 레벨 L 피해 × GROW^((L-3)/2) (Lv3 그대로, Lv5/Lv1 이 GROW² 배). 성장이 가운데 ×{GMED} 에서 먼 무기를 ×{round(GMED / GB, 2)}~{round(GMED * GB, 2)} 로 */
export const GROW: Record<string, number> = {{
{chr(10).join(f'  {k}: {v},' for k, v in sorted(grow.items()))}
}};
"""
open(OUT, 'w', encoding='utf-8').write(src)
ms = sorted(table.values())
print(f'성장 {len(grow)} 무기, GMED {GMED}', sorted(grow.values())[:1], sorted(grow.values())[-1:])
print(f'{len(table)} 무기, 배율 {ms[0]} ~ {ms[-1]}, 가운데 {ms[len(ms) // 2]}')
