"""c9 무기 묶음 B (12-04): 소환수 · 던지기 · 떼 · 정령 · 손 8개.

좌표 · 문법은 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
WEAPONS[id] = (build, view(고도°, 방위°), 외곽선 색[, 기울임°])
"""
import math
from mathutils import Vector
from rig import (toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rock, rivets,
                 NAVY, BROWN)
from weapons import V, feather, band

def _star(c, r, mat, y=0.0, depth=0.04, pts=4, inner=0.35, rot=0.0, **kw):
    """반짝 별 (XZ 평면)."""
    out = []
    for i in range(pts * 2):
        a = math.radians(rot + 90 + 180 * i / pts)
        rr = r if i % 2 == 0 else r * inner
        out.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
    return slab(out, depth, mat, y=y, inset=0.2, **kw)

def _dome(c, rx, ry, rz, mat, n=10, rings=5, **kw):
    """반구 껍질 (철모 · 머리 위)."""
    pts = []
    for k in range(rings + 1):
        t = k / rings
        h = math.sin(t * math.pi / 2)
        r = math.cos(t * math.pi / 2)
        for i in range(n):
            a = 2 * math.pi * i / n
            pts.append((c[0] + math.cos(a) * rx * r, c[1] + math.sin(a) * ry * r, c[2] + h * rz))
    return hull(pts, mat, **kw)

def _ball(c, r, mat, n=10, rings=6, sq=(1.0, 1.0, 1.0), **kw):
    """깎은 면 공 (양털 뭉치 · 빛구슬)."""
    pts = []
    for k in range(rings + 1):
        t = -math.pi / 2 + math.pi * k / rings
        for i in range(n):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / n
            pts.append((c[0] + math.cos(t) * math.cos(a) * r * sq[0], c[1] + math.cos(t) * math.sin(a) * r * sq[1],
                        c[2] + math.sin(t) * r * sq[2]))
    return hull(pts, mat, **kw)

# ===================================================================== 소환수
def arm_soldier():
    # 자폭 병사: 땅딸막한 몸 · 큰 철모 · 몸통을 두른 빨간 다이너마이트, 오른쪽으로 걸음
    olive = toon('olive', '#76804a', light='#a7b070', hatch=0.4)
    helm = toon('helm', '#5f6c3c', spec=0.45, light='#93a066', hatch=0.4)
    pants = toon('pants', '#8a7650', light='#b59d70')
    skin = toon('skin', '#d9a57a', light='#f3cda4')
    boot = toon('boot', '#3b3331', light='#62574f')
    tnt = toon('tnt', '#c4473a', shadow='#6a1f22', light='#e8745e')
    cap = toon('cap', '#e8dcc0')
    strap = toon('strap', '#5a3f2a', light='#80603f')
    dark = toon('dark', '#2e3036', light='#565a63')
    red = glow('red', '#ff4a36', core='#ffd2c4')
    spark = glow('spark', '#ffc23a', core='#fff6c8')
    # 먼 다리 (뒤로 밀기) · 먼 팔 (뒤로)
    limb((-0.04, 0.14, 0.44), (-0.2, 0.15, 0.14), 0.12, 0.1, pants, n=6)
    chunk((-0.2, 0.15, 0.07), (0.28, 0.17, 0.14), boot, rot=(0, 18, 0), top=(0.8, 0.9))
    limb((-0.04, 0.3, 0.9), (-0.16, 0.33, 0.7), 0.09, 0.08, olive, n=6)
    limb((-0.16, 0.33, 0.7), (-0.26, 0.33, 0.56), 0.08, 0.07, olive, n=6)
    chunk((-0.28, 0.33, 0.52), (0.13, 0.12, 0.13), skin)
    # 등짐
    box((0.2, 0.42, 0.38), (-0.33, 0, 0.78), mat=olive, bevel=0.03)
    box((0.04, 0.44, 0.06), (-0.33, 0, 0.9), mat=strap, bevel=0.01)
    # 엉덩이 · 몸통
    chunk((0.0, 0, 0.48), (0.42, 0.46, 0.2), pants)
    chunk((0.0, 0, 0.74), (0.5, 0.52, 0.42), olive, top=(0.92, 0.92), bot=(0.95, 0.95))
    box((0.52, 0.54, 0.06), (0.0, 0, 0.55), mat=strap, bevel=0.01)
    # 다이너마이트 조끼: 몸 옆 · 앞을 두른 빨간 막대
    for x in (-0.17, -0.085, 0.0, 0.085, 0.17):
        cyl(0.048, 0.3, (x, -0.28, 0.74), mat=tnt, n=8)
        cyl(0.034, 0.02, (x, -0.28, 0.9), mat=cap, n=8, outline=False)
    for y in (-0.16, -0.05, 0.06, 0.17):
        cyl(0.048, 0.3, (0.27, y, 0.74), mat=tnt, n=8)
        cyl(0.034, 0.02, (0.27, y, 0.9), mat=cap, n=8, outline=False)
    for z in (0.66, 0.82):
        box((0.46, 0.04, 0.045), (0.0, -0.33, z), mat=strap, bevel=0.006)
        box((0.04, 0.42, 0.045), (0.32, 0.0, z), mat=strap, bevel=0.006)
    # 시계 상자 + 빨간 불
    box((0.16, 0.06, 0.12), (0.02, -0.35, 0.74), mat=dark, bevel=0.012)
    box((0.05, 0.02, 0.05), (0.05, -0.385, 0.75), mat=red, bevel=0, outline=False)
    # 심지 + 불꽃 (등 위)
    limb((-0.2, -0.28, 0.9), (-0.28, -0.28, 1.02), 0.016, 0.014, dark, n=4)
    _star((-0.3, 1.06), 0.09, spark, y=-0.28, depth=0.05, pts=4, outline=False)
    # 가까운 다리 (앞으로)
    limb((0.06, -0.14, 0.44), (0.2, -0.15, 0.14), 0.12, 0.1, pants, n=6)
    chunk((0.25, -0.15, 0.07), (0.3, 0.18, 0.14), boot, top=(0.8, 0.9))
    # 머리 · 철모 (크게)
    chunk((0.05, 0, 1.08), (0.36, 0.38, 0.32), skin, top=(0.95, 0.95))
    chunk((0.25, 0, 1.06), (0.08, 0.1, 0.1), skin)
    box((0.06, 0.02, 0.07), (0.16, -0.19, 1.1), mat=dark, bevel=0, outline=False)
    box((0.1, 0.02, 0.025), (0.15, -0.19, 1.16), rot=(0, 12, 0), mat=dark, bevel=0, outline=False)
    limb((-0.02, -0.19, 1.16), (0.12, -0.19, 0.95), 0.014, 0.014, strap, n=4, outline=False)
    _dome((0.02, 0, 1.17), 0.27, 0.27, 0.24, helm, n=10)
    cyl(0.32, 0.045, (0.03, 0, 1.17), rot=(0, -6, 0), mat=helm, n=14)
    box((0.03, 0.2, 0.02), (0.0, -0.2, 1.3), rot=(70, 0, 0), mat=strap, bevel=0, outline=False)
    # 가까운 팔 (앞으로 · 기폭 스위치)
    limb((0.04, -0.31, 0.9), (0.16, -0.34, 0.72), 0.095, 0.085, olive, n=6)
    limb((0.16, -0.34, 0.72), (0.32, -0.34, 0.68), 0.085, 0.075, olive, n=6)
    chunk((0.36, -0.34, 0.68), (0.13, 0.12, 0.13), skin)
    box((0.12, 0.1, 0.16), (0.44, -0.34, 0.7), mat=dark, bevel=0.015)
    cyl(0.035, 0.05, (0.44, -0.34, 0.8), mat=red, n=8, outline=False)

def _horn(c, y, mat, r0=0.24, r1=0.07, turns=1.12, th=(0.12, 0.035), a0=40, steps=16):
    """숫양 뿔: XZ 평면 소용돌이 (위 -> 뒤 -> 아래 -> 앞으로 말림)."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        a = math.radians(a0 + 360 * turns * t)
        r = r0 + (r1 - r0) * t
        pts.append(V(c[0] + math.cos(a) * r, y, c[1] + math.sin(a) * r))
    for i in range(steps):
        t0, t1 = i / steps, (i + 1) / steps
        limb(pts[i], pts[i + 1], th[0] + (th[1] - th[0]) * t0, th[0] + (th[1] - th[0]) * t1, mat, n=6,
             sq=(1.0, 0.8))

def arm_sheep():
    # 숫양 돌격대: 뭉게뭉게 양털 몸 · 낮춘 검은 얼굴 · 크게 말린 뿔, 오른쪽으로 달림
    wool = toon('wool', '#e9dfc8', shadow='#8f8798', light='#fffaf0', hatch=0.45)
    wool2 = toon('wool2', '#d3c8ae', shadow='#7a7286', light='#f1e8d2', hatch=0.45)
    face = toon('face', '#4b4248', light='#776b72')
    horn = toon('horn', '#b88d52', shadow='#5c4022', light='#e4c286', hatch=0.5, outline=BROWN,
                bands=('xz', 0.13, 0.025, '#7a5a32'))
    hoof = toon('hoof', '#2c2729', light='#4e484b')
    eye = glow('eye', '#ffcf55')
    # 먼 다리
    for hip, knee, ft in (((0.18, 0.16, 0.42), (0.3, 0.17, 0.22), (0.16, 0.17, 0.1)),
                          ((-0.36, 0.16, 0.44), (-0.3, 0.17, 0.24), (-0.44, 0.17, 0.08))):
        limb(hip, knee, 0.1, 0.085, face, n=5)
        limb(knee, ft, 0.085, 0.07, face, n=5)
        chunk(tuple(V(*ft) + V(0.02, 0, -0.03)), (0.16, 0.13, 0.09), hoof)
    _horn((0.5, 0.66), 0.26, horn, r0=0.3, r1=0.08, th=(0.15, 0.05))
    # 몸 + 털 뭉치 (둥글게)
    loft([((-0.56, 0, 0.62), 0.24, 0.24), ((-0.38, 0, 0.65), 0.36, 0.34), ((0.0, 0, 0.67), 0.38, 0.36),
          ((0.24, 0, 0.64), 0.34, 0.32), ((0.38, 0, 0.6), 0.24, 0.24)], wool, n=10, jitter=0.05, seed=3)
    lumps = [(-0.44, 0.0, 0.84, 0.21), (-0.16, 0.0, 0.92, 0.23), (0.14, 0.0, 0.9, 0.21), (0.32, 0.0, 0.76, 0.17),
             (-0.62, 0.0, 0.6, 0.19), (-0.42, -0.18, 0.46, 0.2), (-0.1, -0.2, 0.42, 0.2), (0.16, -0.18, 0.46, 0.18),
             (-0.3, -0.22, 0.7, 0.19), (0.02, -0.24, 0.68, 0.19), (-0.56, -0.12, 0.72, 0.17)]
    for i, (x, y, z, r) in enumerate(lumps):
        _ball((x, y, z), r, wool if i % 3 else wool2, n=9, rings=5, sq=(1.05, 1.0, 0.9))
    _ball((-0.76, 0, 0.78), 0.1, wool2, n=8, rings=4)
    # 머리 (낮춰 앞으로)
    chunk((0.62, 0, 0.56), (0.34, 0.3, 0.32), face, rot=(0, 25, 0), top=(0.85, 0.85))
    limb((0.66, 0, 0.52), (0.92, 0, 0.36), 0.14, 0.09, face, n=6)
    chunk((0.94, 0, 0.34), (0.08, 0.13, 0.09), hoof)
    _ball((0.54, 0, 0.76), 0.13, wool2, n=8, rings=4)
    box((0.09, 0.02, 0.055), (0.76, -0.16, 0.56), rot=(0, 20, 0), mat=eye, bevel=0, outline=False)
    box((0.13, 0.025, 0.035), (0.76, -0.165, 0.62), rot=(0, 28, 0), mat=hoof, bevel=0, outline=False)
    # 가까운 다리 (앞다리 뻗고 뒷다리 밀기)
    for hip, knee, ft in (((0.22, -0.16, 0.4), (0.4, -0.17, 0.24), (0.56, -0.17, 0.1)),
                          ((-0.4, -0.16, 0.42), (-0.58, -0.17, 0.26), (-0.78, -0.17, 0.14))):
        limb(hip, knee, 0.105, 0.09, face, n=5)
        limb(knee, ft, 0.09, 0.075, face, n=5)
        chunk(tuple(V(*ft) + V(0.03, 0, -0.03)), (0.17, 0.13, 0.09), hoof)
    _horn((0.5, 0.66), -0.3, horn, r0=0.3, r1=0.08, th=(0.15, 0.05))

# ===================================================================== 던지기
def arm_cat():
    # 화염 술사: 남색 로브 · 꺾인 고깔모자 고양이, 앞발로 불덩이를 들어 올림
    fur = toon('fur', '#c98545', light='#eaae6a')
    fur2 = toon('fur2', '#8e5528', light='#b8783e')
    cream = toon('cream', '#f0dfc0', light='#fff6e4')
    robe = toon('robe', '#4f4a86', shadow='#221f44', light='#7a74b0', hatch=0.45)
    hat = toon('hat', '#45407a', shadow='#1d1a3c', light='#6f69a6', hatch=0.45)
    gold = toon('gold', '#d8aa48', spec=0.8, light='#f4d488')
    dark = toon('dark', '#2a2630')
    eyem = toon('eyem', '#c8d65a', light='#eef49a', hl=False)
    pink = toon('pink', '#d98a8a')
    fire = glow('fire', '#ff8a2a', core='#fff0b0')
    fire2 = glow('fire2', '#e8562a', core='#ffb040')
    # 꼬리 (뒤로 말려 올라감)
    pts = [V(-0.28, 0.12, 0.18), V(-0.5, 0.12, 0.26), V(-0.6, 0.12, 0.46), V(-0.56, 0.12, 0.66), V(-0.46, 0.12, 0.76)]
    for i in range(4):
        limb(pts[i], pts[i + 1], 0.075 - i * 0.008, 0.07 - i * 0.008, fur2 if i % 2 else fur, n=6)
    # 먼 팔 (아래)
    limb((0.0, 0.24, 0.66), (0.08, 0.28, 0.42), 0.1, 0.12, robe, n=6)
    chunk((0.1, 0.28, 0.36), (0.12, 0.11, 0.11), cream)
    # 로브
    loft([((-0.02, 0, 0.02), 0.42, 0.38), ((-0.01, 0, 0.22), 0.37, 0.34), ((0.02, 0, 0.5), 0.28, 0.27),
          ((0.04, 0, 0.74), 0.22, 0.22)], robe, n=10, axis='Z')
    loft([((-0.02, 0, 0.0), 0.43, 0.39), ((-0.02, 0, 0.07), 0.43, 0.39)], gold, n=10, axis='Z')
    box((0.04, 0.3, 0.46), (0.25, 0, 0.42), rot=(0, -14, 0), mat=gold, bevel=0.008)
    chunk((0.34, -0.12, 0.04), (0.16, 0.12, 0.08), cream)
    # 머리
    _ball((0.1, 0, 0.9), 0.27, fur, n=10, rings=6, sq=(1.0, 1.05, 0.85))
    for dy in (-0.07, 0.07):
        _ball((0.32, dy - 0.04, 0.8), 0.085, cream, n=8, rings=4)
    box((0.05, 0.07, 0.04), (0.38, -0.04, 0.87), mat=pink, bevel=0.008, outline=False)
    for phi in (-8, -58):
        a = math.radians(phi)
        c = (0.1 + math.cos(a) * 0.255, math.sin(a) * 0.27, 0.93)
        chunk(c, (0.03, 0.1, 0.12), eyem, rot=(0, 0, phi), outline=False)
        chunk((c[0] + math.cos(a) * 0.012, c[1] + math.sin(a) * 0.012, c[2]), (0.03, 0.03, 0.1), dark,
              rot=(0, 0, phi), outline=False)
    for y in (-0.12, 0.12):
        slab([(0.12, 1.06), (0.34, 1.08), (0.28, 1.34)], 0.09, fur, y=y, inset=0.2)
    slab([(0.17, 1.09), (0.29, 1.1), (0.26, 1.25)], 0.04, pink, y=-0.175, inset=0.2, outline=False)
    # 고깔모자 (꺾인 끝)
    cyl(0.42, 0.05, (0.02, 0, 1.13), rot=(0, -6, 0), mat=hat, n=14)
    hp = [V(-0.02, 0, 1.14), V(-0.07, 0, 1.45), V(-0.18, 0, 1.67), V(-0.42, 0, 1.75)]
    hr = [0.22, 0.14, 0.08, 0.015]
    for i in range(3):
        limb(hp[i], hp[i + 1], hr[i], hr[i + 1], hat, n=10)
    cyl(0.225, 0.07, (-0.02, 0, 1.19), mat=gold, n=10)
    _star((-0.06, 1.39), 0.07, gold, y=-0.17, depth=0.04, pts=5, inner=0.45, outline=False)
    # 가까운 팔 (앞으로 뻗어 올림) + 불덩이
    limb((0.12, -0.25, 0.62), (0.42, -0.32, 0.52), 0.1, 0.11, robe, n=6)
    limb((0.42, -0.32, 0.52), (0.64, -0.32, 0.64), 0.11, 0.14, robe, n=6)
    cyl(0.14, 0.04, (0.65, -0.32, 0.65), rot=(0, 55, 0), mat=gold, n=8)
    chunk((0.7, -0.32, 0.7), (0.13, 0.13, 0.13), cream)
    dx, dz = 0.1, -0.06
    slab([(0.5 + dx, 0.9 + dz), (0.48 + dx, 1.06 + dz), (0.56 + dx, 1.26 + dz), (0.62 + dx, 1.12 + dz),
          (0.7 + dx, 1.3 + dz), (0.76 + dx, 1.1 + dz), (0.86 + dx, 1.0 + dz), (0.8 + dx, 0.86 + dz),
          (0.6 + dx, 0.82 + dz)], 0.24, fire2, y=-0.28, inset=0.3)
    _ball((0.78, -0.32, 0.92), 0.15, fire, n=10, rings=6, outline=False)
    for c, r in (((0.96, 1.12), 0.05), ((0.58, 1.18), 0.035)):
        _ball((c[0], -0.32, c[1]), r, fire, n=6, rings=3, outline=False)

# ===================================================================== 떼
def arm_sw_mosquito():
    # 모기: 피 찬 빨간 배 · 큰 눈 · 굵은 침, 흰 띠 다리, 오른쪽으로 날아감
    body = toon('body', '#5f5652', light='#90857e', hatch=0.4)
    belly = toon('belly', '#a8463c', shadow='#55202a', light='#d47264', bands=('x', 0.13, 0.04, '#e9d7b6'))
    dark = toon('dark', '#36302f', light='#5d5554')
    leg = toon('leg', '#3d3634', light='#625a58', bands=('z', 0.1, 0.035, '#e6e0d2'))
    eye = toon('eye', '#8a2a34', shadow='#3c0f18', light='#c4505a', spec=0.9)
    wing = toon('wing', '#bccbd6', shadow='#6e7f92', light='#eef8ff', panel=('xz', 0.17, 0.014))
    glint = glow('glint', '#ffffff')
    # 먼 날개 · 다리
    slab([(0.06, 0.74), (0.08, 1.06), (-0.02, 1.32), (-0.18, 1.42), (-0.28, 1.32), (-0.18, 1.0), (-0.04, 0.72)],
         0.04, wing, y=0.14, inset=0.15)
    for a, b, c in (((0.08, 0.46), (0.3, 0.3), (0.36, 0.06)), ((-0.06, 0.46), (-0.18, 0.26), (-0.12, 0.02))):
        limb((a[0], 0.1, a[1]), (b[0], 0.14, b[1]), 0.032, 0.03, leg, n=5)
        limb((b[0], 0.14, b[1]), (c[0], 0.16, c[1]), 0.03, 0.02, leg, n=5)
    # 배 · 가슴 · 머리
    loft([((-0.1, 0, 0.58), 0.12, 0.13), ((-0.32, 0, 0.55), 0.17, 0.18), ((-0.58, 0, 0.48), 0.16, 0.16),
          ((-0.8, 0, 0.41), 0.1, 0.1), ((-0.92, 0, 0.37), 0.03, 0.03)], belly, n=8)
    chunk((0.02, 0, 0.6), (0.38, 0.3, 0.34), body, top=(0.8, 0.85), bot=(0.75, 0.8))
    chunk((0.3, 0, 0.53), (0.32, 0.3, 0.3), dark, top=(0.85, 0.85), bot=(0.85, 0.85))
    chunk((0.34, -0.08, 0.55), (0.24, 0.16, 0.24), eye, top=(0.85, 0.85), bot=(0.85, 0.85))
    box((0.05, 0.02, 0.05), (0.31, -0.165, 0.61), mat=glint, bevel=0, outline=False)
    # 침 (굵게) · 더듬이
    limb((0.42, 0, 0.47), (0.64, 0, 0.32), 0.055, 0.038, dark, n=6)
    limb((0.64, 0, 0.32), (0.92, 0, 0.14), 0.038, 0.018, dark, n=6)
    for y in (-0.06, 0.06):
        limb((0.36, y, 0.62), (0.5, y * 1.5, 0.78), 0.022, 0.012, dark, n=4)
    # 가까운 다리 · 날개
    for a, b, c in (((0.12, 0.46), (0.36, 0.28), (0.44, 0.04)), ((0.0, 0.44), (-0.08, 0.24), (0.02, 0.0)),
                    ((-0.12, 0.46), (-0.34, 0.3), (-0.4, 0.06))):
        limb((a[0], -0.1, a[1]), (b[0], -0.14, b[1]), 0.034, 0.032, leg, n=5)
        limb((b[0], -0.14, b[1]), (c[0], -0.16, c[1]), 0.032, 0.02, leg, n=5)
    slab([(0.04, 0.74), (-0.06, 1.06), (-0.26, 1.28), (-0.48, 1.32), (-0.5, 1.18), (-0.3, 0.96), (-0.06, 0.72)],
         0.05, wing, y=-0.16, inset=0.15)

def _crow_wing(sh, wr, y, cov, prim, scale=1.0, prim_angs=(80, 98, 116, 134), sec_angs=(160, 176, 192)):
    """까마귀 날개: 손가락처럼 벌어진 넓은 첫째깃 넷 + 뒤로 받친 둘째깃 셋 (굵게)."""
    sh, wr = V(*sh), V(*wr)
    limb((sh.x, y, sh.y), (wr.x, y, wr.y), 0.07 * scale, 0.05 * scale, cov, n=5)
    for i, ang in enumerate(prim_angs):
        feather(wr + V(-0.04 * i, -0.05 * i), ang, (0.58 - 0.04 * i) * scale, 0.16 * scale, prim, y=y + 0.006 * i,
                depth=0.06)
    for i, ang in enumerate(sec_angs):
        t = (i + 0.6) / len(sec_angs)
        b = wr.lerp(sh, t)
        feather(b, ang, 0.44 * scale, 0.2 * scale, prim, y=y + 0.02, depth=0.06)
    for i, ang in enumerate((150, 162, 174)):
        b = sh.lerp(wr, 0.85 - 0.3 * i)
        feather(b, ang, 0.3 * scale, 0.2 * scale, cov, y=y - 0.03, depth=0.06)

def arm_sw_sparrows():
    # 까마귀: 작고 검은 몸 (푸른 윤기 밝은 면) · 두 날개를 V 로 치켜듦 · 날카로운 회색 부리
    plum = toon('plum', '#30344a', shadow='#12131c', light='#6a7598', hatch=0.3)
    prim = toon('prim', '#3a3f56', shadow='#15161f', light='#7c87ad', bands=('z', 0.16, 0.03, '#596284'))
    far = toon('far', '#262a3a', shadow='#0f1018', light='#4f587a')
    beak = toon('beak', '#7d8294', shadow='#363a48', light='#b8bccb', spec=0.6)
    eye = glow('eye', '#e8dca0')
    leg = toon('leg', '#4a4d5a')
    _crow_wing((0.2, 0.64), (0.22, 1.08), 0.16, far, far, scale=0.85, prim_angs=(70, 86, 102, 118))
    # 꼬리 (쐐기 부채)
    for ang in (186, 194, 202, 210):
        feather(V(-0.42, 0.5), ang, 0.48, 0.15, prim if ang % 16 else far, y=0.0, depth=0.1)
    # 몸 · 머리 · 부리
    loft([((-0.5, 0, 0.5), 0.08, 0.08), ((-0.28, 0, 0.52), 0.16, 0.17), ((0.02, 0, 0.55), 0.19, 0.21),
          ((0.26, 0, 0.6), 0.16, 0.18), ((0.4, 0, 0.66), 0.12, 0.13)], plum, n=7)
    chunk((0.5, 0, 0.7), (0.28, 0.22, 0.24), plum, top=(0.8, 0.85), bot=(0.85, 0.9))
    slab([(0.58, 0.78), (0.76, 0.76), (1.0, 0.66), (0.96, 0.62), (0.74, 0.6), (0.6, 0.6)], 0.12, beak, inset=0.3)
    box((0.05, 0.02, 0.045), (0.55, -0.115, 0.74), mat=eye, bevel=0, outline=False)
    box((0.02, 0.02, 0.02), (0.565, -0.122, 0.745), mat=toon('pupil', '#101118', hl=False), bevel=0, outline=False)
    # 발 (접어 넣음)
    for y in (-0.06, 0.06):
        limb((0.02, y, 0.36), (-0.14, y, 0.28), 0.03, 0.022, leg, n=4)
    _crow_wing((0.12, 0.6), (-0.08, 1.1), -0.2, plum, prim)

# ===================================================================== 정령
def arm_sl_fairy():
    # 빛 정령: 금빛 머리 · 크림 꽃잎 옷 · 큰 민트 날개 넷, 앞에 든 금빛 빛구슬
    skin = toon('skin', '#f0d2b4', light='#fff0de')
    hair = toon('hair', '#e2b450', shadow='#8a5a2a', light='#ffdc88')
    dress = toon('dress', '#efe0a8', shadow='#a08a5a', light='#fff8dc')
    wing = toon('wing', '#b4e2d2', shadow='#5e8f8a', light='#eafff6', panel=('xz', 0.18, 0.016))
    wing2 = toon('wing2', '#a2d2c8', shadow='#4f7f7c', light='#d8f6ee', panel=('xz', 0.18, 0.016))
    dark = toon('dark', '#2e2a36')
    orb = glow('orb', '#ffd45e', core='#fffbea')
    halo = glow('halo', '#ffe9a0')
    # 먼 날개 쌍
    slab([(-0.02, 0.78), (-0.12, 1.08), (-0.34, 1.28), (-0.56, 1.28), (-0.6, 1.1), (-0.42, 0.9), (-0.14, 0.74)],
         0.04, wing2, y=0.1, inset=0.15)
    slab([(-0.04, 0.66), (-0.3, 0.6), (-0.5, 0.46), (-0.48, 0.34), (-0.3, 0.38), (-0.1, 0.56)],
         0.04, wing2, y=0.1, inset=0.15)
    # 다리 (모아 뒤로)
    for y in (-0.04, 0.04):
        limb((0.0, y, 0.4), (-0.1, y, 0.18), 0.045, 0.035, skin, n=5)
    # 꽃잎 치마 · 몸
    for i, (ang, ln) in enumerate(((-120, 0.3), (-95, 0.32), (-70, 0.3), (-140, 0.26), (-48, 0.24))):
        a = math.radians(ang)
        tip = (0.02 + math.cos(a) * ln, 0.6 + math.sin(a) * ln)
        n_ = (-math.sin(a) * 0.1, math.cos(a) * 0.1)
        slab([(0.02 + n_[0], 0.6 + n_[1]), tip, (0.02 - n_[0], 0.6 - n_[1])], 0.2 - 0.02 * (i % 2), dress,
             y=-0.02 * (i % 2), inset=0.25)
    limb((0.0, 0, 0.56), (0.03, 0, 0.78), 0.1, 0.08, dress, n=6)
    # 머리 · 머리칼
    _ball((0.07, 0, 0.94), 0.17, skin, n=10, rings=6)
    _ball((0.0, 0.02, 1.0), 0.17, hair, n=10, rings=6, sq=(1.0, 1.0, 0.85))
    _ball((-0.14, 0, 1.12), 0.09, hair, n=8, rings=4)
    slab([(-0.1, 1.0), (-0.28, 0.9), (-0.4, 0.7), (-0.3, 0.74), (-0.14, 0.86)], 0.12, hair, inset=0.25)
    box((0.045, 0.02, 0.065), (0.17, -0.15, 0.93), mat=dark, bevel=0, outline=False)
    # 가까운 날개 쌍
    slab([(0.0, 0.8), (-0.04, 1.14), (-0.22, 1.4), (-0.46, 1.46), (-0.54, 1.3), (-0.4, 1.04), (-0.12, 0.76)],
         0.05, wing, y=-0.12, inset=0.15)
    slab([(-0.02, 0.68), (-0.28, 0.66), (-0.52, 0.54), (-0.54, 0.4), (-0.34, 0.42), (-0.08, 0.58)],
         0.05, wing, y=-0.12, inset=0.15)
    # 팔 · 빛구슬
    limb((0.04, -0.1, 0.74), (0.2, -0.14, 0.7), 0.035, 0.03, skin, n=5)
    _ball((0.34, -0.14, 0.72), 0.15, orb, n=12, rings=6, outline=False)
    for c, r, rot in (((0.32, 0.96), 0.08, 0), ((0.56, 0.72), 0.07, 0), ((0.48, 0.92), 0.04, 45)):
        _star(c, r, halo, y=-0.2, depth=0.03, pts=4, inner=0.3, rot=rot, outline=False)

def arm_sl_ghost():
    # 유령: 앞으로 기운 흰-하늘 천 · 물결 치마 · 뒤로 말린 꼬리, 큰 남색 눈
    sheet = toon('sheet', '#dfe7f2', shadow='#7d87aa', light='#f8fbff', hatch=0.35)
    sheet2 = toon('sheet2', '#c9d4e6', shadow='#6c7698', light='#eaf0fa', hatch=0.35)
    eye = toon('eyeg', '#1c2134', light='#2a3048', hl=False)
    blush = toon('blush', '#e7b6c4', hl=False)
    glint = glow('glint', '#ffffff')
    soul = glow('soul', '#7fd8ff', core='#e8faff')
    # 몸 (위가 앞으로 기욺)
    secs = [(0.18, 0.4), (0.4, 0.4), (0.66, 0.38), (0.88, 0.33), (1.04, 0.24), (1.13, 0.12), (1.16, 0.02)]
    loft([((-0.1 + z * 0.18, 0, z), r, r * 0.92) for z, r in secs], sheet, n=12, axis='Z')
    # 물결 치마 (아래 · 뒤로 끌림)
    for k, ph in enumerate((-150, -100, -50, 0, 50, 140)):
        a = math.radians(ph)
        base = V(-0.07 + math.cos(a) * 0.36, math.sin(a) * 0.33, 0.24)
        tip = base + V(-0.2, 0, -0.26 - 0.04 * (k % 2))
        limb(base, tip, 0.13, 0.025, sheet if k % 2 else sheet2, n=6)
    # 꼬리 (뒤로 말려 올라감)
    tp = [V(-0.3, 0.0, 0.34), V(-0.56, 0.0, 0.2), V(-0.78, 0.0, 0.24), V(-0.88, 0.0, 0.4), V(-0.82, 0.0, 0.5)]
    tr = [0.2, 0.15, 0.1, 0.06, 0.02]
    for i in range(4):
        limb(tp[i], tp[i + 1], tr[i], tr[i + 1], sheet2, n=7)
    # 팔 (짧은 혹)
    limb((0.18, -0.28, 0.6), (0.42, -0.34, 0.6), 0.09, 0.05, sheet, n=6)
    limb((0.18, 0.28, 0.62), (0.38, 0.3, 0.66), 0.08, 0.05, sheet2, n=6)
    # 얼굴: 큰 눈 둘 · 작은 입 (앞오른쪽 면)
    for phi, z, s in ((-12, 0.84, 1.0), (-52, 0.84, 1.0)):
        a = math.radians(phi)
        c = V(0.06 + math.cos(a) * 0.33, math.sin(a) * 0.31, z)
        cyl(0.07 * s, 0.06, tuple(c), rot=(0, 0, phi), axis='X', mat=eye, n=10, outline=False)
        g = c + V(math.cos(a) * 0.03, math.sin(a) * 0.03, 0.03)
        box((0.025, 0.025, 0.025), tuple(g), mat=glint, bevel=0, outline=False)
    for phi in (-32,):
        a = math.radians(phi)
        c = V(0.03 + math.cos(a) * 0.37, math.sin(a) * 0.35, 0.7)
        cyl(0.04, 0.05, tuple(c), rot=(0, 0, phi), axis='X', mat=eye, n=8, outline=False)
    for phi in (2, -72):
        a = math.radians(phi)
        c = V(0.02 + math.cos(a) * 0.36, math.sin(a) * 0.34, 0.74)
        cyl(0.045, 0.03, tuple(c), rot=(0, 0, phi), axis='X', mat=blush, n=8, outline=False)
    # 영혼 불씨 (머리 위)
    slab([(0.06, 1.18), (0.1, 1.3), (0.06, 1.44), (0.16, 1.34), (0.2, 1.22), (0.14, 1.16)], 0.08, soul, inset=0.25)

# ===================================================================== 손
def arm_mine():
    # 지뢰: 납작한 올리브 원판 · 놋쇠 볼트 테 · 노란 띠, 위 누름판 + 가운데 단추 + 작은 빨간 불
    olive = toon('olive', '#6c714a', light='#9ea375', spec=0.3, hatch=0.35)
    plate = toon('plate', '#545843', light='#848a6a', spec=0.4, panel=('xy', 0.16, 0.02))
    steel = toon('steel', '#9aa0a6', spec=0.9, light='#d4d9dd')
    yel = toon('yel', '#d8a83c', light='#f2cc6c')
    dark = toon('dark', '#2f3130', light='#55574f')
    rv = toon('rivet', '#d4c79c', spec=0.6)
    red = glow('red', '#ff3a2a', core='#ff9a80')
    cyl(0.82, 0.24, (0, 0, 0.12), mat=olive, n=22)
    cyl(0.832, 0.08, (0, 0, 0.12), mat=yel, n=22, outline=False)
    cyl(0.82, 0.08, (0, 0, 0.28), r2=0.66, mat=olive, n=22)
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10
        cyl(0.035, 0.03, (math.cos(a) * 0.73, math.sin(a) * 0.73, 0.3), mat=rv, n=6, smooth=False, outline=False)
    # 누름판 (홈 넷) · 단추
    cyl(0.48, 0.1, (0, 0, 0.36), mat=plate, n=18)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        box((0.24, 0.035, 0.02), (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.415), rot=(0, 0, math.degrees(a)),
            mat=dark, bevel=0, outline=False)
    cyl(0.18, 0.08, (0, 0, 0.44), mat=dark, n=12)
    cyl(0.14, 0.1, (0, 0, 0.52), r2=0.12, mat=steel, n=12)
    # 빨간 불 (앞쪽 테 위)
    cyl(0.11, 0.06, (0.16, -0.56, 0.33), mat=dark, n=10)
    _ball((0.16, -0.56, 0.38), 0.085, red, n=10, rings=4, outline=False)

WEAPONS = {
    'arm_soldier': (arm_soldier, (6, 16), NAVY),
    'arm_sheep': (arm_sheep, (6, 14), NAVY),
    'arm_cat': (arm_cat, (8, 26), NAVY),
    'arm_sw_mosquito': (arm_sw_mosquito, (8, 14), NAVY),
    'arm_sw_sparrows': (arm_sw_sparrows, (6, 12), NAVY),
    'arm_sl_fairy': (arm_sl_fairy, (8, 24), NAVY),
    'arm_sl_ghost': (arm_sl_ghost, (10, 28), NAVY),
    'arm_mine': (arm_mine, (40, 20), NAVY),
}
