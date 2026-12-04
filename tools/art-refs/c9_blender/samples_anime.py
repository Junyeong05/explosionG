"""c10 애니 셀 (anime) 샘플: 정령 · 회전체 — 빛의 발키리 · 망령 · 톱날 원반.

정령은 어른 비율 (8등신), 동그란 눈 없음. 몸을 앞으로 기울여 나는 자세.
좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math
from mathutils import Vector
from rig import (toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, NAVY)
from weapons import V, rot_all
from weapons_b import _ball, _star


def _shard(base, ang, length, width, mat, y=0.0, depth=0.05, **kw):
    """길쭉한 마름모 결정 조각 (XZ 평면, ang 도 방향)."""
    a = math.radians(ang)
    d = Vector((math.cos(a), math.sin(a)))
    n = Vector((-d.y, d.x))
    b = Vector(base)
    pts = [b, b + d * length * 0.32 + n * width * 0.5, b + d * length, b + d * length * 0.4 - n * width * 0.42]
    return slab([(p.x, p.y) for p in pts], depth, mat, y=y, inset=0.4, **kw)


def _strand(pts, w, mat, y=0.0, depth=0.06, **kw):
    """머리칼 · 천 자락: 중심선을 따라 끝이 뾰족해지는 판 (XZ)."""
    P = [Vector(p) for p in pts]
    left, right = [], []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = Vector((-t.y, t.x))
        ww = w * (1 - i / (len(P) - 1)) ** 0.8 + 0.004
        left.append(p + n * ww / 2); right.append(p - n * ww / 2)
    poly = left + right[::-1]
    return slab([(p.x, p.y) for p in poly], depth, mat, y=y, inset=0.3, **kw)


# ===================================================================== 빛의 발키리
def _wing(root, y, sc, m1, m2, side):
    """결정 날개: 앞 가장자리 (어깨 -> 손목, 위-뒤) + 손목의 긴 칼날 깃 셋 + 팔 아래 덮깃 셋.
    각도는 몸을 기울이기 (26°) 전 값."""
    R = Vector(root)
    a = math.radians(151)
    W = R + Vector((math.cos(a), math.sin(a))) * 0.62 * sc
    for i, t in enumerate((0.3, 0.58, 0.86)):
        P = R.lerp(W, t)
        _shard(P, 236 - 7 * i, (0.42 + 0.16 * i) * sc, 0.22 * sc, m2, y=y - side * 0.02)
    for i, (ang, ln) in enumerate(((172, 1.0), (192, 0.96), (212, 0.84))):
        _shard(W, ang, ln * sc, 0.22 * sc, m1, y=y + side * 0.012 * i)
    _shard(root, 151, 0.74 * sc, 0.17 * sc, m1, y=y + side * 0.04)


def arm_sl_fairy():
    armor = toon('armor', '#e6e8f0', spec=0.7)
    gold = toon('gold', '#d6a23e', spec=0.9)
    skin = toon('skin', '#f2d2bc')
    hair = toon('hair', '#f0e2be', spec=0.6)
    cloth = toon('cloth', '#2f3f8a')
    scarf = toon('scarf', '#c43040')
    crystal = toon('crystal', '#8ccfe4', spec=0.9)
    crystal2 = toon('crystal2', '#6aaed0', spec=0.9)
    lightm = glow('spear', '#bfefff', core='#ffffff')
    eye = toon('eye', '#2a2f5a')
    # 먼 날개 (결정 조각 부채)
    _wing((-0.1, 1.34), 0.16, 0.9, crystal2, crystal2, 1)
    # 목도리 (뒤로 날림)
    _strand([(-0.02, 1.48), (-0.3, 1.44), (-0.6, 1.32), (-0.86, 1.36), (-1.06, 1.24)], 0.13, scarf, y=0.04)
    # 먼 팔 (뒤로 뻗음)
    limb((-0.0, 0.14, 1.4), (-0.18, 0.18, 1.24), 0.04, 0.032, armor, n=6)
    limb((-0.18, 0.18, 1.24), (-0.34, 0.2, 1.1), 0.032, 0.026, skin, n=6)
    # 다리 (모아 뒤로 뻗음)
    for y, dx in ((0.05, -0.06), (-0.05, 0.0)):
        limb((0.0, y, 0.95), (-0.02 + dx, y, 0.52), 0.065, 0.045, armor, n=7)
        limb((-0.02 + dx, y, 0.52), (-0.1 + dx, y, 0.1), 0.045, 0.024, armor, n=7)
        cyl(0.05, 0.05, (-0.02 + dx, y, 0.52), axis='Y', mat=gold, n=8)
    # 갑옷 치마 (짧은 판) + 긴 천 자락 (뒤로)
    _strand([(-0.06, 0.98), (-0.2, 0.7), (-0.42, 0.42), (-0.6, 0.2)], 0.2, cloth, y=0.08)
    _strand([(0.0, 0.96), (-0.06, 0.66), (-0.18, 0.36), (-0.34, 0.12)], 0.16, cloth, y=-0.1)
    loft([((0.0, 0, 1.02), 0.1, 0.13), ((-0.01, 0, 0.9), 0.15, 0.16), ((-0.03, 0, 0.82), 0.17, 0.17)], armor,
         n=10, axis='Z')
    # 몸통 (가는 허리 · 흉갑)
    loft([((0.0, 0, 0.98), 0.09, 0.11), ((0.0, 0, 1.12), 0.08, 0.1), ((0.01, 0, 1.28), 0.11, 0.15),
          ((0.0, 0, 1.4), 0.09, 0.16), ((0.0, 0, 1.44), 0.05, 0.08)], armor, n=10, axis='Z')
    loft([((0.0, 0, 1.06), 0.095, 0.115), ((0.0, 0, 1.09), 0.095, 0.115)], gold, n=10, axis='Z')
    # 목 · 머리
    limb((0.01, 0, 1.44), (0.03, 0, 1.53), 0.035, 0.032, skin, n=6)
    _ball((0.05, 0, 1.62), 0.085, skin, sq=(1.0, 0.9, 1.15))
    box((0.026, 0.02, 0.01), (0.12, -0.05, 1.635), rot=(0, -10, 0), mat=eye, bevel=0, outline=False)
    # 머리칼 (뒤로 길게 날림)
    _ball((-0.01, 0, 1.665), 0.088, hair, sq=(0.95, 0.98, 1.0))
    for i, (pts, w) in enumerate((([(0.0, 1.7), (-0.26, 1.66), (-0.52, 1.56), (-0.78, 1.58)], 0.16),
                                  ([(-0.02, 1.62), (-0.24, 1.5), (-0.5, 1.4), (-0.7, 1.28)], 0.14),
                                  ([(0.04, 1.73), (-0.2, 1.76), (-0.44, 1.72), (-0.62, 1.78)], 0.1))):
        _strand(pts, w, hair, y=-0.02 + 0.03 * i, depth=0.1)
    # 날개 머리띠 (투구 날개 둘)
    loft([((0.04, 0, 1.66), 0.095, 0.1), ((0.04, 0, 1.69), 0.095, 0.1)], gold, n=10, axis='Z')
    for y in (-0.1, 0.1):
        _shard((0.0, 1.68), 150, 0.24, 0.07, gold, y=y, depth=0.02)
    # 가까운 날개
    _wing((-0.1, 1.32), -0.18, 1.0, crystal, crystal2, -1)
    # 가까운 팔: 창을 앞으로 겨눔
    limb((0.02, -0.15, 1.4), (0.18, -0.2, 1.26), 0.042, 0.034, armor, n=6)
    limb((0.18, -0.2, 1.26), (0.36, -0.2, 1.3), 0.034, 0.028, skin, n=6)
    cyl(0.04, 0.05, (0.18, -0.2, 1.26), axis='Y', mat=gold, n=8)
    limb((-0.42, -0.21, 1.14), (0.86, -0.21, 1.46), 0.018, 0.018, gold, n=6)
    _shard((0.84, 1.455), 14, 0.36, 0.11, lightm, y=-0.21, depth=0.04, outline=True)


# ===================================================================== 망령
def arm_sl_ghost():
    cloak = toon('cloak', '#3f5c9c')
    cloak2 = toon('cloak2', '#314a86')
    inner = toon('inner', '#6a48a0')
    bonem = toon('bonem', '#dfe2ea')
    gold = toon('gold', '#c99a3c', spec=0.9)
    iron = toon('iron', '#5a6170', spec=0.7)
    void = toon('void', '#0f1020', raw=True)
    soul = glow('soul', '#7fe6ff', core='#f0feff')
    eye = glow('eyes', '#9ff0ff', core='#ffffff')
    # 먼 소매 + 등불
    loft([((0.0, 0.22, 1.32), 0.06, 0.06), ((0.02, 0.27, 1.12), 0.08, 0.08), ((0.06, 0.3, 0.98), 0.11, 0.1)],
         cloak2, n=8, axis='Z')
    limb((0.07, 0.3, 0.96), (0.08, 0.3, 0.84), 0.012, 0.012, iron, n=4)
    cyl(0.08, 0.03, (0.08, 0.3, 0.82), mat=iron, n=6, smooth=False)
    cyl(0.065, 0.16, (0.08, 0.3, 0.72), mat=soul, n=6, smooth=False)
    cyl(0.085, 0.04, (0.08, 0.3, 0.62), r2=0.05, mat=iron, n=6, smooth=False)
    for k in range(3):
        a = math.radians(60 * k - 60)
        limb((0.08 + math.cos(a) * 0.075, 0.3 + math.sin(a) * 0.075, 0.8),
             (0.08 + math.cos(a) * 0.075, 0.3 + math.sin(a) * 0.075, 0.64), 0.01, 0.01, iron, n=4)
    # 해진 자락 (뒤로 길게 날림)
    for y, pts, w in ((0.12, [(-0.1, 0.7), (-0.4, 0.5), (-0.7, 0.42), (-1.02, 0.5)], 0.22),
                      (0.0, [(-0.16, 0.56), (-0.44, 0.3), (-0.74, 0.16), (-0.98, 0.18)], 0.2),
                      (-0.12, [(-0.06, 0.62), (-0.3, 0.36), (-0.5, 0.12), (-0.62, -0.06)], 0.18)):
        _strand(pts, w, cloak2 if y else inner, y=y, depth=0.05)
    # 몸 (위가 앞으로, 아래는 뒤로 흘러 뾰족)
    loft([((0.06, 0, 1.38), 0.12, 0.16), ((0.04, 0, 1.22), 0.19, 0.22), ((-0.04, 0, 0.98), 0.22, 0.23),
          ((-0.16, 0, 0.72), 0.2, 0.2), ((-0.34, 0, 0.48), 0.13, 0.13), ((-0.56, 0, 0.32), 0.02, 0.02)],
         cloak, n=10, axis='Z')
    # 어깨 망토 (해진 끝)
    pts = [(-0.18, 1.42), (0.18, 1.42), (0.22, 1.2)]
    for i in range(7):
        t = i / 6
        pts.append((0.2 - 0.44 * t, 1.08 - (0.1 if i % 2 else 0.0) - 0.06 * t))
    pts.append((-0.26, 1.2))
    slab(pts, 0.5, cloak2, inset=0.25)
    # 두건 (끝이 뒤로 휘어)
    loft([((0.08, 0, 1.38), 0.15, 0.16), ((0.13, 0, 1.5), 0.16, 0.16), ((0.1, 0, 1.62), 0.13, 0.13),
          ((-0.02, 0, 1.72), 0.06, 0.06), ((-0.2, 0, 1.74), 0.01, 0.01)], cloak, n=10, axis='Z')
    chunk((0.22, 0, 1.5), (0.08, 0.2, 0.2), void, top=(1.0, 0.85), outline=False)
    for y, r in ((-0.05, -14), (0.05, 14)):
        box((0.02, 0.06, 0.014), (0.26, y, 1.53), rot=(r, 0, 0), mat=eye, bevel=0, outline=False)
    box((0.06, 0.06, 0.04), (0.16, -0.14, 1.36), mat=gold, bevel=0.01)
    # 가까운 소매 (앞으로 뻗음, 끝이 넓은 종 소매) + 뼈 손 + 영혼 불
    loft([((0.06, -0.18, 1.3), 0.07, 0.07), ((0.28, -0.24, 1.18), 0.09, 0.09), ((0.48, -0.24, 1.2), 0.13, 0.13)],
         cloak, n=8, axis='X')
    loft([((0.47, -0.24, 1.2), 0.11, 0.11), ((0.49, -0.24, 1.2), 0.11, 0.11)], inner, n=8, axis='X',
         outline=False)
    for k, (dz, ln) in enumerate(((0.05, 0.16), (0.0, 0.19), (-0.05, 0.15))):
        limb((0.5, -0.24, 1.2 + dz), (0.6, -0.24, 1.22 + dz * 1.6), 0.016, 0.012, bonem, n=5)
        limb((0.6, -0.24, 1.22 + dz * 1.6), (0.5 + ln, -0.24, 1.17 + dz * 2), 0.012, 0.004, bonem, n=5)
    _ball((0.8, -0.24, 1.26), 0.09, soul, outline=False)
    _star((0.8, 1.26), 0.18, soul, y=-0.25, depth=0.02, pts=4, inner=0.18, rot=12, outline=False)


# ===================================================================== 톱날 원반
def arm_sp_disc():
    steel = toon('steel', '#c3cad3', spec=0.9)
    body = toon('body', '#3d4352', spec=0.5)
    red = toon('red', '#c83a3a')
    gold = toon('gold', '#d6a23e', spec=0.9)
    dark = toon('dark', '#262a36')
    n, Rr, Rt = 10, 0.8, 1.06
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = 2 * math.pi / n
        for r, k in ((Rr, 0.0), (Rr + 0.06, 0.25), (Rt * 0.96, 0.62), (Rt, 0.8), (Rr + 0.1, 0.9)):
            pts.append((math.cos(a + k * s) * r, math.sin(a + k * s) * r))
    prism(pts, 0.1, steel, plane='XY', y=0.05, bevel=0.012)
    cyl(0.8, 0.14, (0, 0, 0.07), mat=body, n=30)
    cyl(0.64, 0.02, (0, 0, 0.15), mat=red, n=30)
    cyl(0.58, 0.022, (0, 0, 0.152), mat=body, n=30, outline=False)
    # 휘어 도는 홈 셋 (도는 방향)
    for k in range(3):
        a0 = math.radians(120 * k)
        arc = []
        for j in range(7):
            t = j / 6
            a = a0 + t * 1.3
            r = 0.3 + 0.22 * t
            arc.append((math.cos(a) * r, math.sin(a) * r))
        poly = [(x * 1.0, y * 1.0) for x, y in arc]
        inner = []
        for j in range(6, -1, -1):
            t = j / 6
            a = a0 + t * 1.3 + 0.18 * (1 - t)
            r = 0.3 + 0.22 * t
            inner.append((math.cos(a) * (r - 0.06 * (1 - t) - 0.02), math.sin(a) * (r - 0.06 * (1 - t) - 0.02)))
        prism(poly + inner, 0.02, dark, plane='XY', y=0.17, bevel=0.0, outline=False)
    cyl(0.26, 0.14, (0, 0, 0.2), mat=gold, n=12)
    cyl(0.16, 0.06, (0, 0, 0.29), mat=dark, n=6, smooth=False)


WEAPONS = {
    'arm_sl_fairy': (lambda: (arm_sl_fairy(), rot_all(26, 'Y')), (10, 26), NAVY),
    'arm_sl_ghost': (lambda: (arm_sl_ghost(), rot_all(10, 'Y')), (12, 24), NAVY),
    'arm_sp_disc': (arm_sp_disc, (50, 14), NAVY, 0),
}
