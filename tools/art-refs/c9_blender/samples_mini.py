"""c10 미니어처 (mini) 샘플: 함정 · 투척 — 지뢰밭 · 집속 수류탄 · 화염 술사.

받침은 style_mini.after_build 가 모든 물건 아래에 붙인다. 색은 차분하게 (장난감 색 빼기).
좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math
from rig import (toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rock, NAVY)
from weapons import V, band
from weapons_b import _star, _ball as bball
from weapons_c import arm_tr_mines
from weapons_a import ball


def arm_th_pinata():
    # 집속 수류탄: 짙은 쇠 통 + 빛바랜 색 띠 셋, 둘레에 끈으로 묶은 자탄 여섯 (흙빛 셋 · 녹빛 셋)
    can = toon('can', '#565b55', spec=0.3)
    dark = toon('dark', '#34363a')
    steel = toon('steel', '#8f969c', spec=0.8)
    brass = toon('brass', '#b8914a', spec=0.8)
    strap = toon('strap', '#6a4b33')
    rose = toon('rose', '#9a5a55')
    ochre = toon('ochre', '#b48e4e')
    sage = toon('sage', '#6c8778')
    clay = toon('clay', '#8a6a4c')
    olive = toon('olive', '#6d7350')
    cyl(0.46, 0.62, (0, 0, 0.31), mat=can, n=16)
    for z, r0, r1, m in ((0.66, 0.46, 0.38, rose), (0.74, 0.38, 0.29, ochre), (0.82, 0.29, 0.2, sage)):
        cyl(r0, 0.08, (0, 0, z), r2=r1, mat=m, n=16, smooth=False)
    cyl(0.14, 0.1, (0, 0, 0.9), mat=dark, n=10)
    cyl(0.12, 0.12, (0, 0, 1.0), mat=brass, n=10)
    box((0.3, 0.08, 0.06), (0.12, 0, 1.06), mat=steel, bevel=0.01)
    torus(0.13, 0.035, (0.34, -0.12, 1.04), mat=brass, n=14, m=6)
    for k in range(6):
        a = math.radians(-60 + 60 * k + 30)
        c = (math.cos(a) * 0.66, math.sin(a) * 0.66, 0.28)
        ball(c, 0.27, clay if k % 2 else olive, n=14, rings=8)
        cyl(0.06, 0.06, (c[0], c[1], c[2] + 0.25), mat=dark, n=6, smooth=False)
    torus(0.8, 0.045, (0, 0, 0.28), mat=strap, n=28, m=5, sq=1.0)


def arm_cat():
    # 화염 술사: 고양이 귀가 솟은 두건 · 긴 로브 · 줄무늬 꼬리, 한 손엔 지팡이 · 한 손엔 불덩이 (어른 비율)
    robe = toon('robe', '#8e4a38')
    robe2 = toon('robe2', '#6e3a2e')
    cloak = toon('cloak', '#4e4642')
    trim = toon('trim', '#b8904c', spec=0.3)
    fur = toon('fur', '#a8774c', bands=('x', 0.11, 0.045, '#5e4030'))
    cream = toon('cream', '#cdb796')
    void = toon('void', '#1c1817')
    wood = toon('wood', '#5e4632')
    iron = toon('iron', '#6e706e', spec=0.7)
    eye = glow('eye', '#f2b04a')
    fire = glow('fire', '#ff8a32', core='#ffe2a6')
    fire2 = glow('fire2', '#e0562a', core='#ffa040')
    # 꼬리 (로브 뒤에서 나와 말림)
    tp = [V(-0.22, 0.12, 0.3), V(-0.44, 0.14, 0.2), V(-0.6, 0.14, 0.28), V(-0.66, 0.14, 0.48), V(-0.58, 0.14, 0.62)]
    for i in range(4):
        limb(tp[i], tp[i + 1], 0.05 - i * 0.006, 0.046 - i * 0.006, fur, n=8)
    # 지팡이 (먼 손)
    limb((0.3, 0.3, 0.02), (0.36, 0.3, 1.86), 0.026, 0.026, wood, n=8)
    torus(0.07, 0.02, (0.37, 0.3, 1.9), rot=(90, 0, 0), mat=iron, n=12, m=5)
    cyl(0.04, 0.12, (0.355, 0.3, 1.78), mat=iron, n=8)
    # 로브 (발목까지, 주름)
    loft([((0, 0, 0.0), 0.38, 0.34), ((0, 0, 0.3), 0.31, 0.28), ((0.01, 0, 0.7), 0.22, 0.2),
          ((0.02, 0, 1.0), 0.2, 0.18), ((0.03, 0, 1.24), 0.22, 0.21), ((0.04, 0, 1.3), 0.12, 0.12)],
         robe, n=14, axis='Z', smooth=True, jitter=0.05, seed=3)
    loft([((0, 0, -0.01), 0.39, 0.35), ((0, 0, 0.06), 0.375, 0.335)], trim, n=14, axis='Z', smooth=True,
         jitter=0.05, seed=3)
    for y in (-0.1, 0.1):
        chunk((0.34, y, 0.04), (0.14, 0.1, 0.07), cloak)
    band(0.02, 0.76, 0.215, 0.195, 0.07, trim, scale=1.04, n=14)
    loft([((-0.0, 0, 0.82), 0.12, 0.012), ((0.02, 0, 0.82), 0.12, 0.012)], trim, n=4)
    # 망토 (어깨 위로 덮고 뒤로 처짐)
    loft([((-0.04, 0, 0.62), 0.24, 0.28), ((-0.02, 0, 0.95), 0.25, 0.27), ((0.01, 0, 1.22), 0.25, 0.25),
          ((0.03, 0, 1.33), 0.15, 0.15)], cloak, n=14, axis='Z', smooth=True, jitter=0.04, seed=8)
    # 두건 + 고양이 귀
    loft([((0.05, 0, 1.3), 0.15, 0.16), ((0.06, 0, 1.44), 0.17, 0.17), ((0.04, 0, 1.58), 0.15, 0.15),
          ((0.0, 0, 1.68), 0.08, 0.09), ((-0.04, 0, 1.71), 0.02, 0.02)], cloak, n=14, axis='Z', smooth=True)
    for y in (-0.1, 0.1):
        cyl(0.05, 0.12, (0.03, y * 0.9, 1.66), r2=0.006, rot=(-y * 160, -14, 0), mat=cloak, n=8, smooth=False)
    chunk((0.17, 0, 1.46), (0.07, 0.19, 0.2), void, top=(1.0, 0.8))
    chunk((0.21, 0, 1.41), (0.06, 0.08, 0.06), cream, top=(0.8, 0.8))
    for y in (-0.05, 0.05):
        box((0.02, 0.04, 0.016), (0.205, y, 1.5), mat=eye, bevel=0, outline=False)
    # 먼 팔 (지팡이를 쥠)
    limb((0.0, 0.2, 1.2), (0.12, 0.28, 0.98), 0.08, 0.1, robe2, n=8)
    limb((0.12, 0.28, 0.98), (0.28, 0.3, 1.02), 0.1, 0.11, robe2, n=8)
    chunk((0.33, 0.3, 1.02), (0.07, 0.07, 0.08), cream)
    # 가까운 팔 (앞으로 내밀어 손바닥 위 불덩이)
    limb((0.04, -0.21, 1.2), (0.2, -0.29, 1.0), 0.08, 0.1, robe2, n=8)
    limb((0.2, -0.29, 1.0), (0.4, -0.29, 1.1), 0.1, 0.12, robe2, n=8)
    cyl(0.12, 0.03, (0.4, -0.29, 1.1), rot=(0, 60, 0), mat=trim, n=10)
    chunk((0.47, -0.29, 1.14), (0.08, 0.08, 0.06), cream)
    slab([(0.42, 1.2), (0.4, 1.34), (0.46, 1.5), (0.5, 1.38), (0.56, 1.54), (0.6, 1.36), (0.66, 1.26),
          (0.6, 1.18)], 0.16, fire2, y=-0.29, inset=0.3, outline=False)
    bball((0.53, -0.29, 1.29), 0.1, fire, n=12, rings=7, outline=False)


WEAPONS = {
    'arm_tr_mines': (arm_tr_mines, (48, 20), NAVY),
    'arm_th_pinata': (arm_th_pinata, (46, 18), NAVY),
    'arm_cat': (arm_cat, (22, 24), NAVY),
}
