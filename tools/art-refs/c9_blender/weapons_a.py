"""c9 시작 무기 묶음 A (12-04): 권총 · 기관단총 · 테슬라 코일 · 앰프 · 하울링 증폭기 · 분쇄 트랙터 · 네이팜 · 운석우.

weapons.py 와 같은 문법: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
WEAPONS[id] = (build, view(고도°, 방위°), 외곽선 색[, 기울임°])
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from rig import (toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rock, rivets, vent,
                 _link, NAVY, BROWN)
from weapons import V, feather

# ---------------------------------------------------------------- 도구
def _snap():
    return {o.name for o in bpy.context.scene.objects}

def _xf_new(before, loc=(0, 0, 0), ry=0.0, rz=0.0, s=1.0):
    """before 뒤에 만든 메시만 한 덩어리로 돌리고 옮김 (기울인 기타 · 비스듬한 나팔)."""
    M = (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(rz), 4, 'Z')
         @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Diagonal(Vector((s, s, s, 1))))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)

def ball(c, r, mat, n=12, rings=7, **kw):
    """공 (Z 축 단면을 이은 것)."""
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r), math.sin(t) * r, math.sin(t) * r))
    return loft(secs, mat, n=n, axis='Z', smooth=True, **kw)

def tube(pts, radii, mat, n=10, sq=(1.0, 1.0), smooth=True, name='tube', **kw):
    """XZ 평면 곡선을 따라 굵기가 바뀌는 관 (고추 몸 · 꼭지)."""
    bm = bmesh.new()
    P = [Vector((p[0], p[1] if len(p) == 3 else 0.0, p[-1])) for p in pts]
    side = Vector((0, 1, 0))
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        w = t.cross(side).normalized()
        r = max(radii[i], 0.004)
        ring = []
        for k in range(n):
            a = math.pi / n + 2 * math.pi * k / n
            ring.append(bm.verts.new(p + side * math.cos(a) * r * sq[0] + w * math.sin(a) * r * sq[1]))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=smooth, **kw)

def flame(c, ang, length, width, mats, y=0.0, depth=0.08, tongues=2):
    """겹친 불꽃 (바깥 → 안 mats 순서, 뒤 → 앞). c 에서 ang 방향으로 뻗음."""
    a = math.radians(ang)
    d = Vector((math.cos(a), math.sin(a)))
    nrm = Vector((-d.y, d.x))
    c = Vector(c)
    for i, m in enumerate(mats):
        s = 1.0 - 0.3 * i
        L, W = length * s, width * s
        pts = [c - d * W * 0.25 + nrm * W * 0.5, c + d * L * 0.35 + nrm * W * 0.55]
        if tongues >= 2:
            pts += [c + d * L * 0.62 + nrm * W * 0.48, c + d * L * 0.58 + nrm * W * 0.2]
        pts += [c + d * L, c + d * L * 0.6 - nrm * W * 0.3]
        if tongues >= 2:
            pts += [c + d * L * 0.72 - nrm * W * 0.52, c + d * L * 0.4 - nrm * W * 0.5]
        pts += [c - d * W * 0.25 - nrm * W * 0.45, c - d * W * 0.45]
        slab([(p.x, p.y) for p in pts], depth, m, y=y - 0.03 * i, inset=0.3)

# ===================================================================== 총
def arm_pistol():
    # 리볼버: 큰 실린더 · 굵은 총열(아래 덮개) · 굽은 나무 손잡이 + 금 메달
    steel = toon('steel', '#6c7c90', spec=0.85, light='#aebdcc', hatch=0.45)
    cylm = toon('cylm', '#94a0ad', spec=0.9, light='#d3dbe2')
    dark = toon('dark', '#3a3f4a', light='#636a78')
    wood = toon('wood', '#8b4a2c', light='#bd7448', hatch=0.7, hatch_base=0.35, grain=0.6, outline=BROWN)
    gold = toon('gold', '#dcab4a', spec=0.9)
    bore = toon('bore', '#1b1e25', hl=False)
    rv = toon('rivet', '#cfd3d6', spec=0.6)
    # 틀
    prism([(-0.44, 0.36), (0.34, 0.36), (0.38, 0.3), (0.38, -0.02), (0.14, -0.08), (-0.12, -0.08),
           (-0.32, -0.04), (-0.48, 0.12), (-0.5, 0.28)], 0.22, steel, bevel=0.025)
    # 손잡이 (아래 뒤로 굽음)
    prism([(-0.18, 0.02), (-0.46, 0.14), (-0.62, 0.0), (-0.72, -0.46), (-0.68, -0.62), (-0.46, -0.66),
           (-0.36, -0.52), (-0.24, -0.2)], 0.26, wood, bevel=0.03)
    cyl(0.06, 0.03, (-0.5, -0.135, -0.3), axis='Y', mat=gold, n=10, smooth=False)
    box((0.06, 0.27, 0.08), (-0.56, 0, -0.64), rot=(0, -10, 0), mat=dark, bevel=0.01)
    # 총열 + 통 아래 덮개 + 윗 줄
    cyl(0.105, 0.72, (0.72, 0, 0.24), axis='X', mat=steel, n=12)
    box((0.68, 0.17, 0.15), (0.7, 0, 0.12), mat=steel, bevel=0.03)
    box((0.76, 0.09, 0.06), (0.72, 0, 0.36), mat=dark, bevel=0.01)
    for x in (0.48, 0.64, 0.8):
        box((0.08, 0.095, 0.02), (x, 0, 0.385), mat=bore, bevel=0, outline=False)
    prism([(0.98, 0.38), (1.06, 0.38), (1.06, 0.46), (1.0, 0.46)], 0.06, dark, bevel=0.005)
    cyl(0.055, 0.02, (1.085, 0, 0.24), axis='X', mat=bore, n=10, outline=False)
    # 실린더 (크게, 밝은 쇠 · 홈 둘)
    cyl(0.16, 0.5, (0.06, 0, 0.17), axis='X', mat=dark, n=12)
    cyl(0.22, 0.42, (0.06, 0, 0.17), axis='X', mat=cylm, n=12)
    for dz in (0.1, -0.06):
        box((0.3, 0.02, 0.055), (0.06, -0.2 + abs(dz) * 0.25, 0.17 + dz), mat=dark, bevel=0, outline=False)
    # 공이치기 · 방아쇠울 · 나사
    prism([(-0.4, 0.3), (-0.3, 0.36), (-0.44, 0.54), (-0.58, 0.52), (-0.5, 0.42)], 0.1, dark, bevel=0.01)
    torus(0.11, 0.028, (-0.06, 0, -0.14), rot=(90, 0, 0), mat=dark, sq=1.15)
    prism([(-0.06, -0.06), (0.0, -0.06), (-0.06, -0.2), (-0.1, -0.18)], 0.05, dark, bevel=0)
    rivets((-0.3, -0.112, 0.26), (0.26, -0.112, 0.26), 3, rv, r=0.022)

def arm_smg():
    # 짧은 기관단총: 모래색 몸통 · 짧은 구멍 총열 덮개 · 곧은 긴 탄창 · 접은 개머리 (짤막하게)
    tan = toon('tan', '#b99c68', light='#e2c990', hatch=0.35, panel=('x', 0.32, 0.018, 0.05))
    blk = toon('blk', '#383b42', light='#646a75')
    steel = toon('steel', '#7e858d', spec=0.85, light='#bcc2c8')
    ora = toon('ora', '#d47a32', spec=0.3, light='#f0a462')
    hole = toon('hole', '#17191d', hl=False)
    # 개머리 (접힌 덩어리)
    box((0.26, 0.24, 0.36), (-0.7, 0, 0.12), mat=blk, bevel=0.025)
    box((0.07, 0.28, 0.44), (-0.85, 0, 0.12), mat=blk, bevel=0.015)
    # 몸통
    prism([(-0.56, 0.3), (0.42, 0.3), (0.5, 0.22), (0.5, -0.06), (0.4, -0.12), (-0.48, -0.12), (-0.58, -0.02),
           (-0.58, 0.22)], 0.3, tan, bevel=0.03)
    box((0.86, 0.14, 0.06), (-0.04, 0, 0.34), mat=blk, bevel=0.01)
    for x in (-0.3, -0.16, -0.02, 0.12, 0.26):
        box((0.06, 0.145, 0.02), (x, 0, 0.37), mat=hole, bevel=0, outline=False)
    box((0.1, 0.14, 0.12), (-0.4, 0, 0.42), mat=blk, bevel=0.012)
    box((0.08, 0.14, 0.12), (0.34, 0, 0.42), mat=blk, bevel=0.012)
    box((0.26, 0.02, 0.1), (0.04, -0.152, 0.18), mat=hole, bevel=0, outline=False)
    box((0.14, 0.1, 0.07), (0.3, -0.18, 0.2), mat=blk, bevel=0.01)
    box((0.5, 0.02, 0.04), (-0.2, -0.152, 0.02), mat=ora, bevel=0, outline=False)
    # 총열 덮개 (구멍) · 소염기
    cyl(0.125, 0.36, (0.68, 0, 0.1), axis='X', mat=blk, n=10)
    for x in (0.6, 0.72):
        for dz in (0.04, -0.04):
            cyl(0.03, 0.02, (x, -0.118, 0.1 + dz), axis='Y', mat=hole, n=6, smooth=False, outline=False)
    cyl(0.135, 0.16, (0.93, 0, 0.1), axis='X', mat=steel, n=8, smooth=False, bevel=0.01)
    for dz in (0.06, -0.06):
        box((0.1, 0.02, 0.03), (0.93, -0.13, 0.1 + dz), mat=hole, bevel=0, outline=False)
    cyl(0.06, 0.02, (1.015, 0, 0.1), axis='X', mat=hole, n=8, outline=False)
    # 탄창 (곧고 길게, 아래가 앞으로) · 탄창 받이 · 손잡이 · 방아쇠울
    box((0.27, 0.26, 0.14), (0.24, 0, -0.16), mat=tan, bevel=0.015)
    box((0.18, 0.2, 0.64), (0.25, 0, -0.42), rot=(0, -8, 0), mat=blk, bevel=0.02)
    box((0.23, 0.24, 0.07), (0.295, 0, -0.74), rot=(0, -8, 0), mat=ora, bevel=0.012)
    prism([(-0.32, -0.08), (-0.1, -0.08), (-0.16, -0.58), (-0.38, -0.58), (-0.42, -0.5)], 0.22, blk, bevel=0.02)
    torus(0.075, 0.024, (0.03, 0, -0.19), rot=(90, 0, 0), mat=blk, sq=1.2)

# ===================================================================== 광선
def arm_tesla():
    # 테슬라 코일: 계단 받침 · 구리 감은 기둥 · 큰 은 고리 · 꼭대기 불꽃 공 + 번개 둘
    iron = toon('iron', '#4a4f5d', light='#7b8292', panel=('z', 0.12, 0.018), hatch=0.4)
    copper = toon('copper', '#c27b45', spec=0.7, light='#eba96c', bands=('z', 0.08, 0.028, '#6b3a1d'))
    ceramic = toon('ceramic', '#ddd6c2', light='#fffaea')
    steel = toon('steel', '#a6afba', spec=0.9, light='#e0e6ec')
    spark = glow('spark', '#62d4ff', core='#f0fcff')
    rv = toon('rivet', '#d8d2be', spec=0.5)
    cyl(0.74, 0.2, (0, 0, 0.1), mat=iron, n=8, smooth=False, bevel=0.015)
    cyl(0.56, 0.16, (0, 0, 0.28), r2=0.48, mat=iron, n=8, smooth=False, bevel=0.012)
    for a in range(0, 360, 45):
        r = math.radians(a + 22.5)
        cyl(0.026, 0.03, (math.cos(r) * 0.64, math.sin(r) * 0.64, 0.2), mat=rv, n=6, smooth=False, outline=False)
    cyl(0.4, 0.08, (0, 0, 0.4), mat=ceramic, n=12)
    cyl(0.31, 0.74, (0, 0, 0.8), mat=copper, n=14)
    for z in (0.46, 1.16):
        cyl(0.38, 0.08, (0, 0, z), mat=ceramic, n=12)
    cyl(0.08, 0.2, (0, 0, 1.28), mat=steel, n=8)
    torus(0.46, 0.2, (0, 0, 1.42), mat=steel, n=16, m=8)
    ball((0, 0, 1.58), 0.17, spark, n=10, rings=6)
    for s in (1, -1):
        pts = [V(s * 0.12, 0, 1.64), V(s * 0.38, -0.02, 1.84), V(s * 0.52, -0.02, 1.7), V(s * 0.82, -0.04, 1.86)]
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            limb(p0, p1, 0.08 - i * 0.015, 0.07 - i * 0.018, spark, n=4)

# ===================================================================== 음파
def arm_s_guitar():
    # 트위드 앰프 (큰 스피커 하나) + 오른쪽에 기댄 일렉 기타
    tweed = toon('tweed', '#d6c08e', light='#f1e0b2', hatch=0.55, hatch_base=0.18, hatch_n=40, outline=BROWN)
    leather = toon('leather', '#5c3b28', light='#8a5a3e', outline=BROWN)
    grille = toon('grille', '#6f3d2b', light='#96583e', panel=('xz', 0.075, 0.016), outline=BROWN)
    cone = toon('cone', '#3b3433', light='#655b58', outline=BROWN)
    chrome = toon('chrome', '#c3c7cc', spec=1.0, light='#eef1f4')
    gold = toon('gold', '#d9aa4c', spec=0.9)
    jewel = glow('jewel', '#ff5a3a', core='#ffd0b0')
    box((1.4, 0.62, 1.1), (0, 0, 0.6), mat=tweed, bevel=0.05)
    box((1.22, 0.02, 0.74), (0, -0.315, 0.48), mat=grille, bevel=0.008)
    box((1.22, 0.02, 0.16), (0, -0.315, 0.98), mat=chrome, bevel=0.006)
    for i, x in enumerate((-0.44, -0.28, -0.12, 0.04)):
        cyl(0.05, 0.06, (x, -0.34, 0.98), axis='Y', mat=gold, n=8, smooth=False, bevel=0.006)
    cyl(0.045, 0.05, (0.42, -0.335, 0.98), axis='Y', mat=jewel, n=8, outline=False)
    # 스피커 (크게)
    cyl(0.34, 0.03, (-0.04, -0.33, 0.48), axis='Y', mat=cone, n=18)
    torus(0.31, 0.035, (-0.04, -0.345, 0.48), rot=(90, 0, 0), mat=leather, n=18, m=5, outline=False)
    cyl(0.12, 0.04, (-0.04, -0.36, 0.48), axis='Y', mat=chrome, n=12)
    # 모서리 가죽 · 손잡이 · 발
    for x in (-0.66, 0.66):
        for z in (0.1, 1.1):
            box((0.13, 0.66, 0.13), (x, 0, z), mat=leather, bevel=0.02)
    box((0.42, 0.1, 0.06), (0, 0, 1.2), mat=leather, bevel=0.015)
    for x in (-0.22, 0.22):
        box((0.06, 0.12, 0.08), (x, 0, 1.17), mat=chrome, bevel=0.008)
    # 기타 (세워 만든 뒤 기울여 옮김)
    b0 = _snap()
    body = toon('gbody', '#5e9e8f', spec=0.6, light='#9bd0c0', outline=BROWN)
    guard = toon('guard', '#efe6d2', light='#fffaf0', outline=BROWN)
    neck = toon('neck', '#b07a46', light='#d8a26a', grain=0.5, outline=BROWN)
    fret = toon('fret', '#4a3326', light='#6b4a38', outline=BROWN)
    cyl(0.31, 0.14, (0, 0, 0), axis='Y', mat=body, n=18)
    cyl(0.24, 0.14, (0, 0, 0.36), axis='Y', mat=body, n=16)
    box((0.4, 0.14, 0.3), (0, 0, 0.18), mat=body, bevel=0.0)
    slab([(-0.18, 0.02), (0.08, 0.1), (0.1, 0.42), (-0.06, 0.46), (-0.2, 0.3)], 0.02, guard, y=-0.075, inset=0.1)
    for z in (0.12, 0.3):
        box((0.2, 0.03, 0.06), (0, -0.09, z), mat=chrome, bevel=0.008, outline=False)
    box((0.24, 0.04, 0.07), (0, -0.085, -0.1), mat=fret, bevel=0.01)
    box((0.12, 0.08, 0.92), (0, 0, 0.98), mat=neck, bevel=0.012)
    box((0.1, 0.02, 0.88), (0, -0.045, 0.98), mat=fret, bevel=0, outline=False)
    prism([(-0.08, 1.42), (0.09, 1.42), (0.12, 1.72), (-0.06, 1.68)], 0.08, neck, bevel=0.012)
    for z in (1.5, 1.6):
        cyl(0.03, 0.05, (0.13, 0, z), axis='X', mat=chrome, n=6, smooth=False)
    _xf_new(b0, loc=(0.9, -0.42, 0.34), ry=-18)

def arm_s_howl():
    # 하울링 증폭기: 쇠 증폭 상자 위에 비스듬한 큰 나팔 확성기, 입은 주황 · 노랑으로 타오름 + 불꽃 혀
    horn = toon('horn', '#a9472f', light='#d87452', spec=0.45, hatch=0.45)
    brass = toon('brass', '#d8a84a', spec=0.85, light='#f4cf7c')
    iron = toon('iron', '#3f424c', light='#6b6f7b', panel=('z', 0.13, 0.016), hatch=0.35)
    fire = glow('fire', '#ff7d26')
    fire2 = glow('fire2', '#ffc24a')
    core = glow('core', '#fff1b8')
    hole = toon('hole', '#1a1b20', hl=False)
    rv = toon('rivet', '#d8cfb4', spec=0.5)
    # 증폭 상자 (주황 통풍구) · 기둥
    box((1.0, 0.7, 0.52), (0, 0, 0.27), mat=iron, bevel=0.03)
    box((1.06, 0.76, 0.06), (0, 0, 0.55), mat=hole, bevel=0.012)
    for i in range(3):
        box((0.46, 0.02, 0.06), (-0.12, -0.355, 0.16 + i * 0.11), mat=fire, bevel=0, outline=False)
    for x in (0.26, 0.4):
        cyl(0.05, 0.05, (x, -0.37, 0.36), axis='Y', mat=brass, n=8, smooth=False, bevel=0.006)
    rivets((-0.44, -0.355, 0.46), (0.44, -0.355, 0.46), 5, rv, r=0.02)
    cyl(0.09, 0.5, (0, 0, 0.82), mat=iron, n=8)
    cyl(0.14, 0.08, (0, 0, 0.62), mat=brass, n=8, smooth=False)
    # 나팔 (X 로 만든 뒤 돌림)
    b0 = _snap()
    cyl(0.22, 0.34, (-0.55, 0, 0), axis='X', mat=iron, n=12)
    cyl(0.16, 0.12, (-0.78, 0, 0), axis='X', r2=0.09, mat=iron, n=12)
    cyl(0.235, 0.06, (-0.42, 0, 0), axis='X', mat=brass, n=12)
    loft([((-0.4, 0, 0), 0.13, 0.13), ((-0.1, 0, 0), 0.16, 0.16), ((0.15, 0, 0), 0.22, 0.22),
          ((0.38, 0, 0), 0.32, 0.32), ((0.56, 0, 0), 0.46, 0.46), ((0.68, 0, 0), 0.6, 0.6),
          ((0.74, 0, 0), 0.68, 0.68)], horn, n=16, smooth=True)
    torus(0.68, 0.055, (0.745, 0, 0), rot=(0, 90, 0), mat=brass, n=18, m=6)
    cyl(0.64, 0.02, (0.74, 0, 0), axis='X', mat=fire, n=18, outline=False)
    cyl(0.42, 0.02, (0.755, 0, 0), axis='X', mat=fire2, n=16, outline=False)
    cyl(0.2, 0.02, (0.77, 0, 0), axis='X', mat=core, n=12, outline=False)
    box((0.3, 0.2, 0.22), (-0.15, 0, -0.2), mat=iron, bevel=0.02)
    _xf_new(b0, loc=(0.02, 0, 1.1), ry=-22, rz=-32)
    # 불꽃 혀 (입 위에서 위로)
    flame((0.74, 1.72), 72, 0.5, 0.3, (fire, fire2), y=-0.32, depth=0.1)
    flame((1.02, 1.5), 40, 0.38, 0.24, (fire, fire2), y=-0.44, depth=0.08, tongues=1)

# ===================================================================== 돌격
def arm_c_tractor():
    # 빨간 농기 트랙터: 큰 뒷바퀴(돌기) · 작은 앞바퀴 · 운전실, 앞에 가시 박힌 분쇄 드럼
    red = toon('red', '#b4442f', spec=0.4, light='#e07758', panel=('x', 0.3, 0.018, 0.05), hatch=0.3)
    cream = toon('cream', '#e2d1a4', light='#fff3d0')
    tire = toon('tire', '#3a3c42', light='#62666f')
    dark = toon('dark', '#2e3036', light='#555963')
    steel = toon('steel', '#878d94', spec=0.8, light='#c2c7cc', hatch=0.35, panel=('y', 0.2, 0.02))
    teeth = toon('teeth', '#cfd3d7', spec=0.7, light='#f2f4f6')
    glass = toon('glass', '#8db6c6', spec=1.0, light='#d8eef6')
    lamp = glow('lamp', '#ffe8a0')
    rv = toon('rivet', '#e6d8b0', spec=0.5)
    # 바퀴
    def wheel(cx, cz, r, w, y, lugs, rim_r):
        cyl(r, w, (cx, y, cz), axis='Y', mat=tire, n=20)
        for k in range(lugs):
            a = 360 * k / lugs + 7
            ra = math.radians(a)
            box((r * 0.26, w * 0.96, 0.09), (cx + math.cos(ra) * r * 0.99, y, cz + math.sin(ra) * r * 0.99),
                rot=(0, 90 - a, 0), mat=tire, bevel=0.01)
        if y < 0:
            cyl(rim_r, w + 0.01, (cx, y, cz), axis='Y', mat=cream, n=14, outline=False)
            cyl(rim_r * 0.4, w + 0.03, (cx, y, cz), axis='Y', mat=red, n=8, smooth=False, outline=False)
    wheel(-0.52, 0.56, 0.56, 0.32, 0.36, 12, 0.3)
    wheel(0.46, 0.3, 0.3, 0.22, 0.3, 8, 0.16)
    # 차대 · 덮개 · 그릴
    box((1.26, 0.36, 0.22), (0.03, 0, 0.45), mat=dark, bevel=0.015)
    box((0.9, 0.52, 0.42), (0.19, 0, 0.8), mat=red, bevel=0.035)
    box((0.92, 0.54, 0.07), (0.19, 0, 0.6), mat=cream, bevel=0.01)
    box((0.05, 0.44, 0.34), (0.64, 0, 0.8), mat=dark, bevel=0.008)
    for z in (0.7, 0.77, 0.84, 0.91):
        box((0.02, 0.36, 0.03), (0.665, 0, z), mat=toon('slot', '#6b6f78', hl=False), bevel=0, outline=False)
    box((0.04, 0.1, 0.07), (0.65, -0.18, 0.92), mat=lamp, bevel=0, outline=False)
    cyl(0.06, 0.46, (0.4, 0.08, 1.2), mat=dark, n=8)
    cyl(0.08, 0.06, (0.4, 0.08, 1.45), mat=dark, n=8)
    # 흙받이 (뒷바퀴 위 아치)
    arc = [(math.cos(math.radians(a)) * 0.68 - 0.52, math.sin(math.radians(a)) * 0.68 + 0.56) for a in range(15, 166, 15)]
    arc_in = [(math.cos(math.radians(a)) * 0.6 - 0.52, math.sin(math.radians(a)) * 0.6 + 0.56) for a in range(165, 14, -15)]
    prism(arc + arc_in, 0.4, red, y=-0.37, bevel=0.012)
    # 운전실
    box((0.66, 0.66, 0.52), (-0.5, 0, 1.36), mat=red, bevel=0.025)
    box((0.5, 0.02, 0.36), (-0.5, -0.335, 1.4), mat=glass, bevel=0, outline=False)
    box((0.02, 0.52, 0.36), (-0.165, 0, 1.4), mat=glass, bevel=0, outline=False)
    box((0.82, 0.8, 0.08), (-0.5, 0, 1.65), mat=cream, bevel=0.015)
    rivets((-0.78, -0.335, 1.16), (-0.22, -0.335, 1.16), 4, rv, r=0.02)
    box((0.16, 0.2, 0.14), (-1.0, 0, 0.5), mat=dark, bevel=0.015)
    # 분쇄 드럼 (가시) + 팔
    for y in (-0.42, 0.42):
        limb((0.5, y * 0.8, 0.56), (1.22, y * 1.32, 0.42), 0.075, 0.075, red, n=6)
        cyl(0.15, 0.08, (1.22, y * 1.32, 0.42), axis='Y', mat=dark, n=8, smooth=False)
    cyl(0.36, 1.0, (1.22, 0, 0.42), axis='Y', mat=steel, n=16)
    for k in range(9):
        a = math.radians(360 * k / 9 + 20)
        d = Vector((math.cos(a), math.sin(a)))
        nr = Vector((-d.y, d.x))
        c = Vector((1.22, 0.42))
        for j, y in enumerate((-0.36, 0.0, 0.36)):
            sh = 0.12 if j == 1 else 0.0
            dd = Vector((math.cos(a + sh), math.sin(a + sh)))
            nn = Vector((-dd.y, dd.x))
            base = c + dd * 0.33
            pts = [base + nn * 0.12, c + dd * 0.58, base - nn * 0.12]
            slab([(p.x, p.y) for p in pts], 0.16, teeth, y=y, inset=0.25)

# ===================================================================== 하늘
def arm_a_chili():
    # 네이팜 고추: 통통하게 굽은 빨간 고추, 초록 꼭지가 심지처럼 타들어감
    red = toon('chili', '#c23a2a', shadow='#6b1d22', light='#ea6b4c', spec=0.8)
    green = toon('green', '#5e8e3a', light='#94c262', hatch=0.3)
    stem = toon('stem', '#6c873a', light='#a4bf64')
    fire = glow('fire', '#ff7d26')
    fire2 = glow('fire2', '#ffc94e')
    core = glow('core', '#fff3c4')
    pts = [(-0.66, 0.5), (-0.46, 0.46), (-0.2, 0.3), (0.06, 0.08), (0.3, -0.1), (0.5, -0.2), (0.68, -0.22),
           (0.8, -0.16), (0.86, -0.06)]
    rr = [0.27, 0.35, 0.36, 0.32, 0.26, 0.18, 0.11, 0.06, 0.015]
    tube(pts, rr, red, n=12, sq=(0.95, 1.0))
    # 꼭지: 둥근 받침 + 잎 다섯
    tube([(-0.84, 0.6), (-0.74, 0.54), (-0.64, 0.5)], [0.14, 0.2, 0.18], green, n=10)
    for ang, y in ((-200, -0.16), (-160, -0.2), (-120, -0.18), (-250, -0.1), (-60, -0.12)):
        feather(V(-0.66, 0.52), ang, 0.32, 0.17, green, y=y, depth=0.07)
    # 꼭지 줄기 (심지) + 불꽃
    tube([(-0.84, 0.6), (-0.98, 0.72), (-1.0, 0.88), (-0.92, 1.0)], [0.075, 0.068, 0.06, 0.055], stem, n=8)
    flame((-0.9, 1.02), 80, 0.56, 0.38, (fire, fire2, core), y=-0.02, depth=0.12)

def arm_meteor():
    # 운석: 깎은 면 갈색 돌 (아래 왼쪽으로 떨어짐) + 위 오른쪽으로 짧은 불꼬리, 앞면 금은 달아오름
    rockm = toon('rock', '#6b5546', shadow='#2a1f22', light='#a58670', hatch=0.55)
    rock2 = toon('rock2', '#54433a', shadow='#221a1c', light='#86705f', hatch=0.55)
    lava = glow('lava', '#ff8a1f', core='#ffe27a')
    fire0 = glow('fire0', '#e2552a')
    fire = glow('fire', '#ff8a2a')
    fire2 = glow('fire2', '#ffc94e')
    core = glow('core', '#fff3c4')
    # 꼬리 (돌 뒤, 위 오른쪽 40°)
    a = math.radians(40)
    d = Vector((math.cos(a), math.sin(a)))
    nr = Vector((-d.y, d.x))
    shape = [(-0.1, 0.56), (0.45, 0.54), (0.82, 0.4), (1.08, 0.48), (1.02, 0.22), (1.5, 0.06), (1.08, -0.1),
             (1.22, -0.3), (0.8, -0.3), (0.45, -0.5), (-0.1, -0.56), (-0.45, 0.0)]
    for i, (m, s) in enumerate(((fire0, 1.0), (fire, 0.8), (fire2, 0.58), (core, 0.36))):
        pts = [d * (u * s) + nr * (v * s) for u, v in shape]
        slab([(p.x, p.y) for p in pts], 0.1, m, y=0.4 - i * 0.07, inset=0.25, outline=(i == 0))
    # 꼬리 속 작은 돌
    for (u, v, s, sd) in ((1.05, 0.12, 0.13, 3), (0.78, -0.2, 0.09, 5)):
        p = d * u + nr * v
        chunk((p.x, 0.05, p.y), (s * 1.6, s * 1.4, s * 1.4), rock2, jitter=s * 0.3, seed=sd)
    # 돌
    rock((0, 0, 0), (1.0, 0.9, 0.94), rockm, seed=9, n=40, corner=0.22)
    for p, s, sd in (((-0.3, -0.26, 0.26), 0.3, 2), ((0.22, -0.3, -0.24), 0.28, 4)):
        rock(p, (s * 1.2, s, s), rock2, seed=sd, n=14, corner=0.25)
    # 달아오른 앞 (아래 왼쪽) 금
    for pts in (((-0.42, -0.4, -0.06), (-0.22, -0.43, -0.2), (-0.02, -0.44, -0.12), (0.12, -0.42, -0.3)),
                ((-0.2, -0.42, 0.1), (-0.06, -0.45, 0.02))):
        for p0, p1 in zip(pts, pts[1:]):
            limb(p0, p1, 0.035, 0.03, lava, n=4, outline=False)
    slab([(-0.5, -0.1), (-0.36, -0.36), (-0.1, -0.5), (0.0, -0.44), (-0.28, -0.3), (-0.42, -0.02)], 0.12, lava,
         y=-0.2, inset=0.2)

WEAPONS = {
    'arm_pistol': (arm_pistol, (8, 14), NAVY),
    'arm_smg': (arm_smg, (10, 16), NAVY),
    'arm_tesla': (arm_tesla, (16, 20), NAVY),
    'arm_s_guitar': (arm_s_guitar, (12, 26), BROWN),
    'arm_s_howl': (arm_s_howl, (12, 20), NAVY),
    'arm_c_tractor': (arm_c_tractor, (8, 16), NAVY),
    'arm_a_chili': (arm_a_chili, (10, 10), BROWN),
    'arm_meteor': (arm_meteor, (10, 10), NAVY),
}
