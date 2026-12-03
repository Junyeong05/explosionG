"""c9 무기 20: 무기마다 build 함수 하나.

좌표: X = 앞(화면 오른쪽), Z = 위, Y = 깊이 (-Y 가 카메라 쪽 = 가까운 쪽).
크기는 대략 길이 2~3 단위. 외곽선 굵기는 rig.finish 가 물건 크기에 맞춰 같게 맞춘다.
WEAPONS[id] = (build, view(고도°, 방위°), 외곽선 색[, 기울임°])
"""
import math, random
from mathutils import Vector, Matrix
from rig import (toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rock, squash, rivets, vent,
                 NAVY, BROWN)

def V(*a):
    return Vector(a)

def rotx(p, deg, origin=(0, 0, 0)):
    o = Vector(origin)
    return o + Matrix.Rotation(math.radians(deg), 3, 'X') @ (Vector(p) - o)

def feather(base, ang, length, width, mat, y=0.0, depth=0.05, bend=0.0, **kw):
    """뾰족한 깃 · 칼날 하나 (XZ 평면, ang 도 방향)."""
    a = math.radians(ang)
    d = Vector((math.cos(a), math.sin(a)))
    n = Vector((-d.y, d.x))
    b = Vector(base)
    pts = [b + n * width * 0.5,
           b + d * length * 0.55 + n * (width * 0.45 + bend),
           b + d * length,
           b + d * length * 0.6 - n * (width * 0.35 - bend),
           b - n * width * 0.5]
    return slab([(p.x, p.y) for p in pts], depth, mat, y=y, inset=0.45, **kw)

def half_shell(x0, x1, zc, ry, rz, mat, n=8, scale=1.08, lift=0.0, **kw):
    """몸통 위를 덮는 반원통 판 (갑옷 판)."""
    pts = []
    for x in (x0, x1):
        for i in range(n + 1):
            a = math.pi * i / n
            pts.append((x, math.cos(a) * ry * scale, zc + lift + math.sin(a) * rz * scale))
    return hull(pts, mat, **kw)

def band(x, zc, ry, rz, w, mat, scale=1.06, n=8, **kw):
    """몸통 둘레 띠 (끈 · 고리)."""
    return loft([((x - w / 2, 0, zc), ry * scale, rz * scale), ((x + w / 2, 0, zc), ry * scale, rz * scale)],
                mat, n=n, **kw)

def zigzag(x0, x1, ztop, zbot, teeth, depth, mat, y=0.0, jag=0.5, **kw):
    """아래 끝이 톱니인 판 (털 술 · 천 자락)."""
    pts = [(x0, ztop), (x1, ztop)]
    for i in range(teeth * 2 + 1):
        t = 1 - i / (teeth * 2)
        x = x0 + (x1 - x0) * t
        z = zbot if i % 2 == 0 else zbot + (ztop - zbot) * jag
        pts.append((x, z))
    return prism(pts, depth, mat, y=y, **kw)

# ===================================================================== 총
def arm_shotgun():
    # 서부 목판: 나뭇결 + 굵은 해칭, 짧고 두툼하게 (몸 비 2.6:1 이하)
    wood = toon('wood', '#ab6b3b', hatch=0.85, hatch_base=0.5, hatch_n=30, grain=0.85, outline=BROWN)
    woodd = toon('woodd', '#74452a', hatch=0.85, hatch_n=30, outline=BROWN)
    steel = toon('steel', '#71879a', spec=0.85, hatch=0.7, hatch_n=30, outline=BROWN, panel=('x', 0.4, 0.02, 0.08))
    dark = toon('dark', '#464e59', light='#737c88')
    brass = toon('brass', '#e0ae4e', spec=0.9)
    rv = toon('rivet', '#c9c4b4', spec=0.6)
    prism([(-0.22, 0.13), (-0.86, 0.07), (-0.92, 0.0), (-0.9, -0.5), (-0.8, -0.55), (-0.5, -0.3), (-0.22, -0.18)],
          0.25, wood, bevel=0.03)
    box((0.07, 0.26, 0.58), (-0.915, 0, -0.24), rot=(0, 3, 0), mat=dark, bevel=0.012)
    rivets((-0.9, -0.135, 0.0), (-0.9, -0.135, -0.46), 3, rv, r=0.022)
    # 기관부 (크게) + 탄 띠
    prism([(-0.26, 0.17), (0.34, 0.17), (0.34, -0.17), (0.04, -0.17), (-0.06, -0.25), (-0.26, -0.2)],
          0.22, steel, bevel=0.026)
    box((0.22, 0.02, 0.08), (0.08, -0.112, 0.08), mat=dark, bevel=0, outline=False)
    rivets((-0.2, -0.114, 0.13), (0.28, -0.114, 0.13), 4, rv)
    box((0.32, 0.04, 0.15), (0.0, -0.128, -0.07), mat=dark, bevel=0.01)
    for x in (-0.11, -0.04, 0.03, 0.1):
        cyl(0.032, 0.04, (x, -0.155, -0.07), axis='Y', mat=brass, n=8, smooth=False, outline=False)
    torus(0.075, 0.02, (-0.12, 0, -0.27), rot=(90, 0, 0), mat=dark, sq=1.3)
    prism([(-0.12, -0.18), (-0.08, -0.18), (-0.11, -0.31), (-0.15, -0.3)], 0.05, dark, bevel=0)
    # 총열 (굵고 짧게) + 통풍 덮개
    cyl(0.115, 0.68, (0.68, 0, 0.06), axis='X', mat=steel, n=12)
    box((0.62, 0.07, 0.035), (0.67, 0, 0.19), mat=dark, bevel=0.006)
    for x in (0.45, 0.57, 0.69, 0.81):
        box((0.05, 0.075, 0.02), (x, 0, 0.2), mat=toon('slot', '#22262d', hl=False), bevel=0, outline=False)
    cyl(0.138, 0.1, (1.03, 0, 0.06), axis='X', mat=steel, n=12)
    cyl(0.085, 0.02, (1.085, 0, 0.06), axis='X', mat=toon('bore', '#1e2129', hl=False), n=12, outline=False)
    box((0.04, 0.04, 0.045), (0.98, 0, 0.21), mat=brass, bevel=0.005)
    # 탄창관 + 펌프 (나무)
    cyl(0.078, 0.56, (0.62, 0, -0.15), axis='X', mat=steel, n=10)
    cyl(0.09, 0.05, (0.9, 0, -0.15), axis='X', mat=dark, n=10)
    box((0.06, 0.18, 0.34), (0.95, 0, -0.04), mat=dark, bevel=0.012)
    prism([(0.38, -0.02), (0.84, -0.02), (0.87, -0.06), (0.87, -0.28), (0.84, -0.31), (0.41, -0.31),
           (0.38, -0.27)], 0.29, wood, bevel=0.025)
    for x in (0.5, 0.62, 0.74):
        box((0.03, 0.3, 0.26), (x, 0, -0.165), mat=woodd, bevel=0, outline=False)

def arm_sniper():
    olive = toon('olive', '#8a9554', light='#bcc47a', panel=('x', 0.36, 0.02, 0.1))
    dark = toon('dark', '#555a50', light='#7d8476')
    metal = toon('metal', '#6f747a', spec=0.8)
    scope = toon('scope', '#454b46', spec=0.9, light='#737a74')
    lens = glow('lens', '#5fd0b4', core='#dafff2')
    # 개머리
    prism([(-1.15, 0.07), (-0.52, 0.09), (-0.38, -0.03), (-0.38, -0.12), (-0.62, -0.13), (-0.94, -0.27),
           (-1.1, -0.42), (-1.18, -0.4)], 0.17, olive, bevel=0.028)
    box((0.38, 0.13, 0.07), (-0.8, 0, 0.12), mat=dark, bevel=0.015)
    box((0.06, 0.18, 0.52), (-1.17, 0, -0.16), mat=dark, bevel=0.012)
    prism([(-0.42, -0.08), (-0.22, -0.08), (-0.29, -0.43), (-0.47, -0.43)], 0.14, dark, bevel=0.02)
    # 기관부 · 덮개
    box((0.85, 0.18, 0.21), (0.03, 0, 0.0), mat=olive, bevel=0.032)
    prism([(0.45, 0.095), (1.22, 0.075), (1.26, 0.02), (1.22, -0.08), (0.45, -0.105)], 0.16, olive, bevel=0.028)
    for x in (0.66, 0.86, 1.05):
        box((0.13, 0.02, 0.045), (x, -0.081, 0.0), mat=dark, bevel=0, outline=False)
    cyl(0.05, 0.4, (1.42, 0, 0.0), axis='X', mat=metal, n=8)
    box((0.2, 0.13, 0.13), (1.7, 0, 0.0), mat=dark, bevel=0.018)
    box((0.02, 0.14, 0.05), (1.66, 0, 0.0), mat=toon('slot', '#2a2d2a'), bevel=0, outline=False)
    box((0.26, 0.14, 0.38), (0.12, 0, -0.25), rot=(0, -10, 0), mat=dark, bevel=0.02)
    torus(0.062, 0.015, (-0.2, 0, -0.15), rot=(90, 0, 0), mat=dark, sq=1.3)
    limb((-0.08, -0.09, 0.05), (-0.02, -0.2, -0.04), 0.02, 0.02, metal, n=6)
    box((0.06, 0.06, 0.06), (-0.02, -0.21, -0.05), mat=metal, bevel=0.01)
    # 조준경 (과장)
    for x in (-0.12, 0.3):
        box((0.07, 0.09, 0.14), (x, 0, 0.17), mat=dark, bevel=0.012)
    cyl(0.1, 0.78, (0.1, 0, 0.32), axis='X', mat=scope, n=12)
    cyl(0.1, 0.22, (0.6, 0, 0.32), axis='X', r2=0.165, mat=scope, n=12)
    cyl(0.145, 0.025, (0.715, 0, 0.32), axis='X', mat=lens, n=12, outline=False)
    cyl(0.14, 0.16, (-0.37, 0, 0.32), axis='X', r2=0.1, mat=scope, n=12)
    for x in (-0.05, 0.25):
        cyl(0.108, 0.04, (x, 0, 0.32), axis='X', mat=metal, n=12)
    cyl(0.06, 0.1, (0.1, 0, 0.44), mat=metal, n=8)
    cyl(0.055, 0.07, (0.1, -0.12, 0.32), axis='Y', mat=metal, n=8)
    # 양각대 (펼침)
    for y, dx in ((-0.06, 0.24), (0.06, 0.08)):
        limb((1.12, y, -0.08), (1.12 + dx, y * 1.6, -0.5), 0.026, 0.022, metal, n=6)
        box((0.07, 0.05, 0.03), (1.12 + dx, y * 1.6, -0.51), mat=dark, bevel=0.008)
    squash(sx=0.85, sz=1.45)   # 작은 받침에서 덜 가늘게

def arm_minigun():
    # 디젤펑크: 건메탈 몸 + 황토 판 + 밝은 총열 다발, 앞 놋쇠 고리
    plate = toon('plate', '#6c6e6c', light='#a2a49c', panel=('x', 0.3, 0.02, 0.05), hatch=0.3)
    ochre = toon('ochre', '#d0952f', spec=0.4, light='#f1c35e', panel=('z', 0.22, 0.016))
    dark = toon('dark', '#3e3d3b', light='#6b6964')
    barrel = toon('barrel', '#a9afb6', spec=0.9, light='#dfe4e8')
    brass = toon('brass', '#e2b14c', spec=0.9)
    rv = toon('rivet', '#e8d6a6', spec=0.6)
    hole = toon('hole', '#17191d', hl=False)
    prism([(-0.95, 0.3), (-0.02, 0.3), (0.12, 0.17), (0.12, -0.2), (-0.02, -0.32), (-0.95, -0.32),
           (-1.03, -0.24), (-1.03, 0.22)], 0.52, plate, bevel=0.035)
    prism([(-0.88, 0.22), (-0.1, 0.22), (-0.04, 0.12), (-0.04, -0.2), (-0.12, -0.25), (-0.88, -0.25)],
          0.03, ochre, y=-0.27, bevel=0.008)
    for z in (0.17, -0.2):
        rivets((-0.83, -0.29, z), (-0.13, -0.29, z), 6, rv, r=0.024)
    vent((-0.47, -0.29, -0.02), 0.32, 0.2, 4, hole)
    cyl(0.22, 0.24, (-1.14, 0, 0.0), axis='X', mat=dark, n=8, smooth=False, bevel=0.01)
    cyl(0.13, 0.1, (-1.3, 0, 0.0), axis='X', mat=brass, n=8)
    # 총열 다발 (굵게)
    for i in range(6):
        a = 2 * math.pi * i / 6 + math.pi / 6
        cyl(0.064, 1.24, (0.74, math.cos(a) * 0.17, math.sin(a) * 0.17), axis='X', mat=barrel, n=8)
    cyl(0.06, 1.3, (0.76, 0, 0), axis='X', mat=dark, n=6)
    for x in (0.36, 0.86):
        cyl(0.27, 0.12, (x, 0, 0), axis='X', mat=ochre, n=6, smooth=False, bevel=0.012)
    cyl(0.3, 0.12, (1.38, 0, 0), axis='X', mat=brass, n=8, smooth=False, bevel=0.012)
    for i in range(6):
        a = 2 * math.pi * i / 6 + math.pi / 6
        cyl(0.04, 0.02, (1.445, math.cos(a) * 0.17, math.sin(a) * 0.17), axis='X', mat=hole, n=6, outline=False)
    # 손잡이 · 탄약 상자 · 탄띠
    prism([(-0.72, 0.29), (-0.64, 0.54), (-0.2, 0.54), (-0.12, 0.29), (-0.2, 0.29), (-0.26, 0.45),
           (-0.58, 0.45), (-0.64, 0.29)], 0.1, dark, bevel=0.015)
    prism([(-0.86, -0.3), (-0.66, -0.3), (-0.74, -0.64), (-0.92, -0.64)], 0.16, dark, bevel=0.02)
    box((0.5, 0.38, 0.4), (-0.25, -0.05, -0.58), mat=ochre, bevel=0.025)
    box((0.52, 0.4, 0.05), (-0.25, -0.05, -0.39), mat=dark, bevel=0.01)
    rivets((-0.45, -0.245, -0.7), (-0.05, -0.245, -0.7), 4, rv, r=0.022)
    for i in range(5):
        t = i / 4
        box((0.07, 0.06, 0.13), (-0.02 + t * 0.12, -0.26, -0.42 + t * 0.2), rot=(0, -40 + t * 30, 0),
            mat=brass, bevel=0.008)

def arm_rocket():
    # 군용 포스터: 짧고 굵은 통, 진한 올리브 · 놋쇠 탄두, 뚜렷한 꼬리 날개 (글자 없음)
    khaki = toon('khaki', '#86844a', light='#b9b46c', panel=('x', 0.45, 0.022, 0.1))
    olive = toon('olive', '#4f5a30', shadow='#22281a', light='#7a8650')
    yel = toon('yel', '#e8b53a')
    brass = toon('brass', '#c99a3e', shadow='#6e4f1e', light='#efc66a', spec=0.7)
    wband = toon('wband', '#3e4626', shadow='#1b1f12', light='#626d40')
    dark = toon('dark', '#40433a', light='#696d5f')
    rv = toon('rivet', '#d8d3b6', spec=0.5)
    lens = glow('lens', '#8ff0d8', core='#f2fffb')
    cyl(0.26, 1.36, (-0.13, 0, 0), axis='X', mat=khaki, n=12)
    cyl(0.3, 0.13, (0.58, 0, 0), axis='X', mat=olive, n=12)
    cyl(0.37, 0.3, (-0.94, 0, 0), axis='X', r2=0.27, mat=olive, n=12)
    for x in (-0.58, 0.36):
        cyl(0.268, 0.1, (x, 0, 0), axis='X', mat=yel, n=12)
        rivets((x - 0.09, -0.255, 0.1), (x - 0.09, -0.255, -0.1), 3, rv, r=0.02)
    # 탄두: 진한 띠 + 놋쇠 뾰족 머리 (몸보다 굵게)
    cyl(0.3, 0.22, (0.75, 0, 0), axis='X', r2=0.33, mat=wband, n=10)
    cyl(0.33, 0.16, (0.94, 0, 0), axis='X', mat=wband, n=10)
    cyl(0.335, 0.06, (0.86, 0, 0), axis='X', mat=brass, n=10)
    cyl(0.33, 0.5, (1.27, 0, 0), axis='X', r2=0.04, mat=brass, n=10)
    # 탄두 날개 (탄두 뒤 넷) · 꼬리 날개 (뒤 끝, 크게)
    for rx in (0, 90, 180, 270):
        slab([(0.62, 0.28), (0.78, 0.28), (0.66, 0.46), (0.56, 0.46)], 0.05, wband, inset=0.2, rot=(rx, 0, 0))
        slab([(-0.86, 0.3), (-1.0, 0.3), (-1.2, 0.62), (-1.06, 0.62)], 0.06, olive, inset=0.2, rot=(rx, 0, 0))
    # 스텐실 판 + 갈매기표
    box((0.42, 0.02, 0.2), (-0.15, -0.265, 0.0), mat=toon('stencil', '#b9b676'), bevel=0, outline=False)
    for i in range(2):
        for s in (1, -1):
            box((0.05, 0.025, 0.12), (-0.24 + i * 0.13 + 0.03, -0.272, s * 0.04), rot=(0, 35 * s, 0), mat=dark,
                bevel=0, outline=False)
    # 손잡이 · 조준기 · 어깨판
    prism([(-0.2, -0.22), (-0.02, -0.22), (-0.08, -0.64), (-0.26, -0.64)], 0.15, dark, bevel=0.02)
    prism([(0.24, -0.22), (0.4, -0.22), (0.4, -0.55), (0.22, -0.55)], 0.15, dark, bevel=0.02)
    torus(0.07, 0.018, (0.06, 0, -0.32), rot=(90, 0, 0), mat=dark, sq=1.2)
    box((0.36, 0.14, 0.18), (0.02, -0.28, 0.2), mat=olive, bevel=0.02)
    cyl(0.06, 0.04, (0.21, -0.28, 0.2), axis='X', mat=lens, n=8, outline=False)
    box((0.07, 0.04, 0.22), (0.16, -0.3, 0.36), mat=dark, bevel=0.008)
    box((0.34, 0.2, 0.1), (-0.55, 0, -0.3), mat=dark, bevel=0.02)

def arm_crossbow():
    # 중세 사본: 짙은 참나무(결) + 금박 상감, 굵게
    oak = toon('oak', '#73482a', light='#a56d43', hatch=0.6, grain=0.8, outline=BROWN)
    gold = toon('gold', '#e2b74c', spec=1.0, light='#ffe08a')
    steel = toon('steel', '#959ba2', spec=0.85, hatch=0.4, outline=BROWN)
    string = toon('string', '#e6dcbf')
    shaft = toon('shaft', '#cfa56a')
    prism([(-0.95, -0.04), (-0.92, 0.1), (0.85, 0.1), (0.93, 0.0), (0.85, -0.11), (-0.12, -0.11),
           (-0.3, -0.22), (-0.8, -0.42), (-0.95, -0.39)], 0.22, oak, bevel=0.025)
    for x, zc, h in ((-0.84, -0.14, 0.52), (-0.28, -0.06, 0.32), (0.45, 0.0, 0.23)):
        box((0.06, 0.24, h + 0.03), (x, 0, zc), mat=gold, bevel=0.008)
    box((0.05, 0.24, 0.5), (-0.96, 0, -0.14), mat=gold, bevel=0.008)
    # 금박 상감: 옆면 마름모 셋 + 윗선
    for x in (-0.6, 0.05, 0.7):
        slab([(x - 0.07, 0.0), (x, 0.05), (x + 0.07, 0.0), (x, -0.05)], 0.02, gold, y=-0.115, inset=0.2,
             outline=False)
    box((1.6, 0.02, 0.025), (0.02, -0.115, 0.075), mat=gold, bevel=0, outline=False)
    box((0.9, 0.02, 0.025), (0.38, -0.115, -0.085), mat=gold, bevel=0, outline=False)
    box((0.5, 0.02, 0.025), (-0.62, -0.115, -0.3), rot=(0, 24, 0), mat=gold, bevel=0, outline=False)
    for s_ in (1, -1):
        slab([(0.62, 0.4 * s_), (0.68, 0.5 * s_), (0.74, 0.4 * s_), (0.68, 0.3 * s_)], 0.17, gold, inset=0.2, outline=False)
    box((0.2, 0.26, 0.28), (0.74, 0, 0.0), mat=gold, bevel=0.02)
    up = [(0.84, 0.1), (0.9, 0.34), (0.82, 0.6), (0.66, 0.82), (0.53, 0.98), (0.44, 0.94),
          (0.54, 0.76), (0.68, 0.55), (0.72, 0.33), (0.66, 0.1)]
    slab(up, 0.15, steel, inset=0.3)
    slab([(x, -z) for x, z in up][::-1], 0.15, steel, inset=0.3)
    for s in (1, -1):
        box((0.1, 0.16, 0.1), (0.48, 0, 0.95 * s), mat=gold, bevel=0.012)
        limb((0.48, 0, 0.94 * s), (-0.08, 0, 0.1 if s > 0 else -0.02), 0.02, 0.02, string, n=4)
    cyl(0.036, 1.05, (0.42, 0, 0.13), axis='X', mat=shaft, n=6)
    slab([(0.92, 0.17), (1.05, 0.25), (1.36, 0.13), (1.05, 0.01), (0.92, 0.09)], 0.07, steel, inset=0.3)
    slab([(-0.14, 0.15), (0.14, 0.15), (-0.08, 0.3)], 0.04, gold, inset=0.2)
    slab([(-0.14, 0.11), (0.14, 0.11), (-0.08, -0.03)], 0.04, gold, inset=0.2)
    cyl(0.06, 0.07, (-0.08, 0, 0.1), axis='Y', mat=gold, n=8)
    prism([(-0.42, -0.12), (-0.34, -0.12), (-0.56, -0.5), (-0.64, -0.47)], 0.05, steel, bevel=0)

def arm_a_bomber():
    # 위 앞 3/4: 넓은 날개 · 굵은 엔진, 판 이음선 · 리벳 · 유리 창틀
    body = toon('body', '#8f9a52', spec=0.25, light='#c4cd7c', panel=('x', 0.34, 0.02, 0.05))
    wingm = toon('wing', '#8f9a52', light='#c4cd7c', panel=('xy', 0.42, 0.02, 0.07))
    steel = toon('steel', '#8d9197', spec=0.7, light='#c8ccd0', panel=('x', 0.12, 0.018))
    dark = toon('dark', '#4a4c47', light='#77796f')
    glass = toon('glass', '#6fb0c0', spec=1.0, light='#d8f4fa', panel=('x', 0.1, 0.014))
    prop = toon('prop', '#3f413d', light='#666a62')
    yel = toon('yel', '#ebb83a', spec=0.4)
    bomb = toon('bomb', '#62645b', spec=0.5)
    rv = toon('rivet', '#d8dbc8', spec=0.5)
    loft([((-1.2, 0, 0.2), 0.05, 0.07), ((-0.85, 0, 0.13), 0.12, 0.15), ((-0.3, 0, 0.04), 0.22, 0.26),
          ((0.4, 0, 0.02), 0.24, 0.28), ((0.92, 0, 0.0), 0.21, 0.24), ((1.08, 0, -0.01), 0.15, 0.18)], body, n=8)
    loft([((-0.3, 0, -0.06), 0.225, 0.2), ((0.85, 0, -0.08), 0.215, 0.18)], steel, n=8)
    cyl(0.16, 0.2, (1.18, 0, -0.01), axis='X', r2=0.06, mat=glass, n=8, smooth=False)
    chunk((0.68, 0, 0.29), (0.4, 0.28, 0.15), glass, top=(0.55, 0.6))
    chunk((-0.25, 0, 0.3), (0.22, 0.2, 0.1), glass, top=(0.5, 0.5))
    for y in (-0.04, 0.04):
        cyl(0.022, 0.24, (1.36, y, -0.06), axis='X', mat=dark, n=6)
    # 날개 (넓게) · 꼬리
    prism([(0.42, -1.45), (0.68, 0), (0.42, 1.45), (0.1, 1.45), (-0.08, 0), (0.1, -1.45)], 0.07, wingm,
          plane='XY', y=-0.02, bevel=0.014)
    for y in (-1.2, -0.75, -0.3):
        rivets((0.38 + (1.45 - abs(y)) * 0.0, y, 0.02), (0.14, y, 0.02), 3, rv, r=0.02, axis='Z')
    prism([(-1.0, 0), (-1.14, -0.55), (-1.32, -0.55), (-1.28, 0), (-1.32, 0.55), (-1.14, 0.55)], 0.05, wingm,
          plane='XY', y=0.18, bevel=0.01)
    prism([(-1.3, 0.18), (-1.0, 0.18), (-1.12, 0.62), (-1.3, 0.66)], 0.05, body, bevel=0.012)
    box((0.1, 0.06, 0.4), (-1.26, 0, 0.42), mat=steel, bevel=0.01)
    # 엔진 둘 (크게: 회색 덮개 · 노란 스피너 · 날개 셋)
    for y in (-0.72, 0.72):
        loft([((-0.05, y, -0.05), 0.09, 0.1), ((0.35, y, -0.02), 0.15, 0.16), ((0.74, y, 0.0), 0.16, 0.17)],
             steel, n=8)
        vent((0.4, y - 0.14, -0.02), 0.14, 0.12, 3, toon('hole', '#1c1e22', hl=False))
        cyl(0.17, 0.06, (0.75, y, 0.0), axis='X', mat=dark, n=8)
        cyl(0.09, 0.16, (0.84, y, 0.0), axis='X', r2=0.02, mat=yel, n=8)
        for k in range(3):
            a = math.radians(30 + 120 * k)
            box((0.025, 0.09, 0.4), (0.82, y - math.sin(a) * 0.21, math.cos(a) * 0.21), rot=(math.degrees(a), 0, 0),
                mat=prop, bevel=0.006)
    # 폭탄
    loft([((-0.26, 0, -0.4), 0.03, 0.03), ((-0.12, 0, -0.4), 0.11, 0.11), ((0.24, 0, -0.4), 0.11, 0.11),
          ((0.38, 0, -0.4), 0.05, 0.05)], bomb, n=8)
    cyl(0.114, 0.05, (0.1, 0, -0.4), axis='X', mat=yel, n=8, smooth=False, outline=False)
    for a in (0, 90):
        box((0.13, 0.015, 0.22), (-0.3, 0, -0.4), rot=(a, 0, 0), mat=bomb, bevel=0)
    box((0.1, 0.06, 0.1), (0.05, 0, -0.28), mat=dark, bevel=0.01)

def arm_satellite():
    # 레이저 위성: 굵은 몸통 + 대포 같은 큰 렌즈 (아래 오른쪽을 겨눔), 짧고 넓은 판
    white = toon('white', '#e3dcc6', light='#fff8e6', panel=('x', 0.2, 0.018, 0.05))
    teal = toon('teal', '#2e8a84', spec=0.8, light='#5bbdb1', panel=('xy', 0.14, 0.014, 0.0))
    dark = toon('dark', '#454b55', light='#737a86', panel=('x', 0.1, 0.016))
    gold = toon('gold', '#d8aa46', spec=0.85)
    lens = glow('lens', '#2fd2bc', core='#c8fff4')
    hole = toon('hole', '#22262c', hl=False)
    rv = toon('rivet', '#c8c2ae', spec=0.5)
    loft([((-0.62, 0, 0), 0.38, 0.38), ((0.35, 0, 0), 0.38, 0.38)], white, n=8, bevel=0.02)
    box((0.8, 0.13, 0.03), (-0.12, 0, 0.355), mat=teal, bevel=0, outline=False)
    cyl(0.4, 0.1, (-0.3, 0, 0), axis='X', mat=gold, n=8, smooth=False)
    vent((0.0, -0.355, -0.05), 0.24, 0.2, 3, hole)
    rivets((-0.55, -0.355, 0.12), (-0.38, -0.355, 0.12), 3, rv, r=0.02)
    # 대포 렌즈
    loft([((0.35, 0, 0), 0.36, 0.36), ((0.5, 0, 0), 0.44, 0.44), ((0.78, 0, 0), 0.44, 0.44)], dark, n=8, bevel=0.015)
    loft([((0.78, 0, 0), 0.47, 0.47), ((0.88, 0, 0), 0.47, 0.47)], white, n=8, bevel=0.012)
    cyl(0.34, 0.03, (0.89, 0, 0), axis='X', mat=lens, n=8, smooth=False, outline=False)
    box((0.01, 0.1, 0.1), (0.91, -0.12, 0.12), rot=(45, 0, 0), mat=glow('glint', '#ffffff'), bevel=0, outline=False)
    # 뒤 엔진 · 접시 안테나
    box((0.16, 0.5, 0.5), (-0.7, 0, 0), mat=dark, bevel=0.02)
    cyl(0.12, 0.14, (-0.84, 0, 0), axis='X', r2=0.08, mat=dark, n=8)
    limb((-0.3, 0, 0.35), (-0.3, 0, 0.6), 0.04, 0.04, dark, n=6)
    cyl(0.06, 0.14, (-0.3, 0, 0.66), r2=0.3, mat=white, n=8, smooth=False)
    limb((-0.3, 0, 0.66), (-0.3, 0, 0.88), 0.03, 0.01, dark, n=4)
    # 태양판 (짧고 넓게, ±Y)
    for s in (-1, 1):
        limb((-0.15, s * 0.36, 0), (-0.15, s * 0.6, 0), 0.04, 0.04, dark, n=6)
        box((0.12, 0.1, 0.12), (-0.15, s * 0.6, 0), mat=gold, bevel=0.01)
        box((0.66, 0.72, 0.05), (-0.15, s * 1.0, 0), mat=white, bevel=0.012)
        box((0.6, 0.66, 0.03), (-0.15, s * 1.0, 0.02), mat=teal, bevel=0.005, outline=False)
    rot_all(22)

def arm_volcano():
    # 다크 판타지: 현무암 결(가로 층 · 금) + 단 진 그늘, 용암 가장자리 빛
    rock = toon('rock', '#5a5160', shadow='#221e29', light='#9a8c9c', hatch=0.5, panel=('z', 0.16, 0.022, 0.03))
    rock2 = toon('rock2', '#463f4b', shadow='#1d1a23', light='#7a6f7d', hatch=0.5)
    lava = glow('lava', '#ff8a1f', core='#ffe27a')
    lava2 = glow('lava2', '#ff6a1a')
    lavac = glow('lavac', '#ffd860', core='#fff6d0')
    rings = [(0.0, 1.0), (0.22, 0.88), (0.5, 0.62), (0.8, 0.4), (0.93, 0.34), (0.86, 0.25)]
    loft([((0, 0, z), r, r) for z, r in rings], rock, n=11, axis='Z', jitter=0.08, seed=3)
    cyl(0.27, 0.05, (0, 0, 0.86), mat=lavac, n=11, smooth=False, outline=False)
    torus(0.32, 0.05, (0, 0, 0.92), mat=lava2, n=14, m=5, outline=False)
    torus(0.3, 0.025, (0, 0, 0.955), mat=lavac, n=14, m=4, outline=False)
    # 단 진 바위 턱 (현무암 기둥 느낌)
    for z, r, a0 in ((0.24, 0.9, -150), (0.5, 0.65, -40), (0.12, 0.98, 10)):
        for k in range(3):
            a = math.radians(a0 + k * 24)
            chunk((math.cos(a) * r, math.sin(a) * r, z), (0.22, 0.18, 0.1), rock2, top=(0.8, 0.8), jitter=0.02,
                  seed=k + int(z * 10), rot=(0, 0, math.degrees(a)))
    rnd = random.Random(5)
    for th, w, lo in ((-95, 0.075, 0.05), (-55, 0.055, 0.3), (-135, 0.055, 0.25)):
        pts = []
        for z, r in ((0.9, 0.36), (0.66, 0.53), (0.4, 0.71), (0.16, 0.9)):
            if z < lo:
                break
            a = math.radians(th + rnd.uniform(-8, 8))
            pts.append(V(math.cos(a) * r * 1.03, math.sin(a) * r * 1.03, z))
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            limb(p0, p1, w * (0.95 + i * 0.3), w * (0.95 + (i + 1) * 0.3), lava2, n=4, sq=(1.0, 0.5), outline=False)
            q0, q1 = V(p0.x * 1.05, p0.y * 1.05, p0.z), V(p1.x * 1.05, p1.y * 1.05, p1.z)
            limb(q0, q1, w * (0.45 + i * 0.15), w * (0.45 + (i + 1) * 0.15), lavac, n=4, sq=(1.0, 0.5), outline=False)
    # 빛나는 금 (가는 지그재그)
    for th, z0 in ((-75, 0.62), (-118, 0.45), (-30, 0.4)):
        a = math.radians(th)
        p = [V(math.cos(a) * 0.62, math.sin(a) * 0.62, z0)]
        for k in range(3):
            z = z0 - 0.13 * (k + 1)
            r = 0.62 + (z0 - z) * 0.85
            aa = a + math.radians(7 if k % 2 else -7)
            p.append(V(math.cos(aa) * r * 1.02, math.sin(aa) * r * 1.02, z))
        for p0, p1 in zip(p, p[1:]):
            limb(p0, p1, 0.022, 0.018, lava, n=4, outline=False)
    rnd = random.Random(11)
    for ang, el, L in ((90, 80, 0.55), (60, 62, 0.42), (125, 60, 0.45), (20, 45, 0.32), (160, 48, 0.33)):
        a, e = math.radians(ang), math.radians(el)
        base = V(math.cos(a) * 0.08, 0, 0.88)
        tip = base + V(math.cos(a) * math.cos(e), -0.05, math.sin(e)) * L
        limb(base, tip, 0.07, 0.005, lava, n=4)
    for p, s in (((-0.42, -0.1, 1.38), 0.09), ((0.5, 0, 1.3), 0.07), ((0.12, -0.05, 1.55), 0.06)):
        chunk(p, (s * 1.6, s * 1.4, s * 1.5), rock2, jitter=s * 0.3, seed=int(p[0] * 100))
    for p, s in (((-0.25, 0, 1.25), 0.05), ((0.3, -0.1, 1.42), 0.045)):
        chunk(p, (s * 1.5, s * 1.3, s * 1.4), lava, jitter=s * 0.3, seed=7)
    for p, s in (((-0.8, -0.35, 0.08), 0.17), ((0.85, -0.25, 0.1), 0.15), ((0.2, -0.85, 0.08), 0.13)):
        chunk(p, (s * 1.8, s * 1.5, s * 1.2), rock2, top=(0.6, 0.6), jitter=s * 0.25, seed=int(p[1] * 100))

def arm_eagle():
    # 우키요에: 크림 · 황토 · 먹 세 색, 깃에 납작한 띠 무늬
    body = toon('body', '#b9843f', shadow='#5e3c22', light='#e0b06a', hatch=0.4, outline=BROWN,
                bands=('x', 0.12, 0.03, '#7a5228'))
    ink = toon('ink', '#2e2a2c', shadow='#141214', light='#56504f', outline=BROWN, bands=('z', 0.14, 0.045, '#e9dcb8'))
    ink2 = toon('ink2', '#3a3436', shadow='#161416', light='#5e5756', outline=BROWN, bands=('x', 0.13, 0.04, '#d9c9a0'))
    far = toon('far', '#3d3433', shadow='#191516', light='#5b504c', outline=BROWN, bands=('z', 0.14, 0.04, '#9c8a68'))
    cream = toon('cream', '#ece0c0', shadow='#a8936c', light='#fff8e4', outline=BROWN)
    beak = toon('beak', '#e0a83a', spec=0.4)
    claw = toon('claw', '#2e2a2c', light='#56504f')
    leg = toon('leg', '#e0b142')
    eye = glow('eye', '#ffd24a')
    _wing((0.1, 0.32), (0.02, 0.98), far, far, 0.24, (84, 96, 108, 120), 0.55, sec_n=3, scale=0.9)
    loft([((-0.55, 0, 0.0), 0.1, 0.1), ((-0.2, 0, 0.05), 0.19, 0.2), ((0.2, 0, 0.12), 0.21, 0.24),
          ((0.45, 0, 0.26), 0.15, 0.16), ((0.6, 0, 0.34), 0.12, 0.13)], body, n=7)
    chunk((0.72, 0, 0.39), (0.28, 0.21, 0.22), cream, top=(0.8, 0.8), bot=(0.9, 0.9))
    slab([(0.6, 0.48), (0.88, 0.47), (0.74, 0.43)], 0.23, ink, y=0, inset=0.1)
    slab([(0.8, 0.46), (0.98, 0.44), (1.1, 0.33), (1.08, 0.2), (1.03, 0.27), (0.95, 0.31), (0.82, 0.3)],
         0.13, beak, inset=0.25)
    box((0.06, 0.02, 0.05), (0.79, -0.108, 0.41), mat=eye, bevel=0, outline=False)
    box((0.02, 0.02, 0.02), (0.775, -0.118, 0.42), mat=glow('glint', '#ffffff'), bevel=0, outline=False)
    for ang in (182, 192, 202, 212):
        feather(V(-0.5, 0.0), ang, 0.52, 0.14, ink2 if ang % 20 else cream, y=0.0, depth=0.1)
    for y, dx in ((0.1, -0.08), (-0.1, 0.0)):
        chunk((0.18 + dx, y, -0.1), (0.24, 0.15, 0.22), cream, bot=(0.6, 0.7))
        limb((0.22 + dx, y, -0.16), (0.42 + dx, y, -0.36), 0.04, 0.035, leg, n=5)
        for k, (dz, ln) in enumerate(((0.06, 0.2), (-0.02, 0.22), (-0.1, 0.16))):
            b = V(0.42 + dx, -0.36 + dz * 0.4)
            limb((b.x, y, b.y), (b.x + ln * 0.8, y, b.y + dz - 0.04), 0.03, 0.022, leg, n=4)
            feather(V(b.x + ln * 0.8, b.y + dz - 0.04), -70 + k * 10, 0.1, 0.05, claw, y=y, depth=0.04)
    _wing((0.16, 0.28), (-0.02, 0.92), body, ink, -0.22, (96, 108, 120, 132, 144, 156), 0.7)

def arm_a_anchor():
    # 해양 동판화: 굵은 해칭, 두꺼운 자루 · 큰 갈고리 · 큰 고리, 짧은 사슬 (네모에 가깝게)
    iron = toon('iron', '#90948d', spec=0.4, hatch=0.9, hatch_base=0.5, hatch_n=30, outline=BROWN, light='#c8ccc1')
    iron2 = toon('iron2', '#787c76', spec=0.3, hatch=0.8, hatch_n=30, outline=BROWN)
    brass = toon('brass', '#cfa04e', spec=0.8, hatch=0.6, hatch_n=30, outline=BROWN)
    box((0.3, 0.26, 1.16), (0, 0, 0.02), mat=iron, bevel=0.045)
    chunk((0, 0, -0.62), (0.46, 0.3, 0.22), iron, top=(0.8, 0.9))
    for s in (-1, 1):
        pts = []
        for k in range(6):
            a = math.radians(-90 + k * 13)
            pts.append(V(math.cos(a) * 0.82 * s, 0, 0.02 + math.sin(a) * 0.64))
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            limb(p0, p1, 0.16 - i * 0.008, 0.152 - i * 0.008, iron, n=6, sq=(1.0, 0.8))
        end = pts[-1]
        tdir = (pts[-1] - pts[-2]).normalized()
        e2, t2 = V(end.x, end.z, 0), V(tdir.x, tdir.z, 0)
        n2 = V(-t2.y, t2.x, 0)
        fl = [e2 - t2 * 0.16 + n2 * 0.32, e2 + t2 * 0.5, e2 - t2 * 0.16 - n2 * 0.32, e2 - t2 * 0.32]
        slab([(p.x, p.y) for p in fl], 0.2, iron, inset=0.3)
    box((0.15, 1.1, 0.15), (0, 0, 0.42), mat=iron2, bevel=0.03)
    for y in (-0.58, 0.58):
        box((0.2, 0.1, 0.2), (0, y, 0.42), mat=iron2, bevel=0.02)
    torus(0.23, 0.065, (0, 0, 0.8), rot=(90, 0, 0), mat=brass, n=12, m=6)
    d = V(math.cos(math.radians(55)), 0, math.sin(math.radians(55)))
    p = V(0.1, 0, 1.02)
    for i in range(2):
        c = p + d * (0.27 * i + 0.08)
        rot = (90, -55, 0) if i % 2 == 0 else (0, -55, 0)
        torus(0.1, 0.042, tuple(c), rot=rot, mat=iron, n=10, m=5, sq=1.5)

def _horse_leg(hip, knee, hoof, mat, hoofm, r=(0.1, 0.065, 0.05)):
    limb(hip, knee, r[0], r[1], mat, n=6)
    limb(knee, hoof, r[1], r[2], mat, n=6)
    chunk(tuple(V(*hoof) + V(0.02, 0, -0.03)), (0.11, 0.1, 0.08), hoofm, top=(0.8, 0.8))

def arm_knight():
    steel = toon('steel', '#9ea6af', spec=0.9, hatch=0.55, light='#d8dee4')
    plum = toon('plum', '#6a456f', hatch=0.55, light='#946a99', bands=('z', 0.6, 0.04, '#d0a64a'))
    horse = toon('horse', '#7a5a43', hatch=0.4, light='#a68166')
    gold = toon('gold', '#d0a64a', spec=0.8)
    lance = toon('lance', '#c7a46c', light='#e6caa0')
    dark = toon('dark', '#3c3d47', light='#5f6170')
    # 말: 몸 · 앞으로 뻗은 목 · 앞아래 머리 (창보다 낮게)
    loft([((-0.72, 0, 0.66), 0.17, 0.2), ((-0.5, 0, 0.68), 0.24, 0.28), ((0.1, 0, 0.7), 0.25, 0.29),
          ((0.42, 0, 0.74), 0.24, 0.29), ((0.58, 0, 0.82), 0.18, 0.22)], horse, n=8)
    limb((0.45, 0, 0.86), (0.86, 0, 1.08), 0.19, 0.13, horse, n=6, sq=(0.75, 1))
    limb((0.84, 0, 1.12), (1.2, 0, 0.88), 0.13, 0.075, horse, n=6, sq=(0.8, 1))
    chunk((1.06, 0, 1.08), (0.3, 0.2, 0.06), steel, rot=(0, 34, 0), top=(0.8, 0.9))
    for y in (-0.05, 0.05):
        slab([(0.78, 1.2), (0.86, 1.22), (0.8, 1.38)], 0.04, horse, y=y, inset=0.2)
    box((0.04, 0.02, 0.03), (0.95, -0.105, 1.06), mat=dark, bevel=0, outline=False)
    slab([(0.42, 1.0), (0.86, 1.16), (0.82, 1.28), (0.74, 1.2), (0.67, 1.27), (0.6, 1.16), (0.52, 1.21),
          (0.44, 1.1)], 0.08, dark, inset=0.15)
    slab([(-0.72, 0.8), (-0.9, 0.68), (-1.12, 0.4), (-0.98, 0.44), (-1.06, 0.28), (-0.82, 0.56), (-0.7, 0.68)],
         0.08, dark, inset=0.2)
    _horse_leg((0.42, -0.13, 0.52), (0.74, -0.14, 0.36), (0.88, -0.14, 0.1), horse, dark, r=(0.11, 0.07, 0.055))
    _horse_leg((0.36, 0.13, 0.52), (0.5, 0.14, 0.28), (0.34, 0.14, 0.16), horse, dark, r=(0.11, 0.07, 0.055))
    _horse_leg((-0.56, -0.13, 0.55), (-0.84, -0.14, 0.34), (-1.02, -0.14, 0.12), horse, dark, r=(0.13, 0.075, 0.055))
    _horse_leg((-0.5, 0.13, 0.55), (-0.4, 0.14, 0.28), (-0.54, 0.14, 0.06), horse, dark, r=(0.13, 0.075, 0.055))
    # 마의 (몸 뒤쪽 · 톱니 자락) + 가슴 쇠판
    prism([(-0.8, 0.98), (0.2, 1.02), (0.3, 0.9), (0.3, 0.5), (0.2, 0.4), (0.12, 0.5), (0.0, 0.4), (-0.12, 0.5),
           (-0.24, 0.4), (-0.36, 0.5), (-0.48, 0.4), (-0.6, 0.5), (-0.72, 0.4), (-0.82, 0.56)], 0.62, plum, bevel=0.02)
    box((1.04, 0.64, 0.045), (-0.29, 0, 1.0), mat=gold, bevel=0.01)
    chunk((0.5, 0, 0.74), (0.22, 0.54, 0.38), steel, top=(0.75, 0.9), bevel=0.01)
    # 기사 (크게)
    chunk((-0.08, 0, 1.3), (0.34, 0.4, 0.48), steel, top=(1.15, 1.15), bot=(0.85, 0.85))
    chunk((-0.09, 0, 1.06), (0.36, 0.44, 0.14), plum)
    chunk((0.0, 0, 1.68), (0.25, 0.25, 0.28), steel, top=(0.85, 0.85))
    box((0.2, 0.265, 0.03), (0.05, 0, 1.7), mat=dark, bevel=0, outline=False)
    slab([(-0.12, 1.8), (0.06, 1.84), (-0.08, 2.02), (-0.34, 1.96)], 0.05, plum, inset=0.2)
    slab([(-0.4, 1.5), (0.02, 1.5), (0.02, 1.12), (-0.19, 0.84), (-0.4, 1.12)], 0.05, gold, y=0.34, inset=0.1)
    slab([(-0.37, 1.47), (-0.01, 1.47), (-0.01, 1.13), (-0.19, 0.89), (-0.37, 1.13)], 0.05, plum, y=0.3, inset=0.1)
    chunk((-0.04, -0.24, 1.46), (0.26, 0.16, 0.18), steel, top=(0.8, 0.9))
    limb((-0.04, -0.26, 1.4), (0.06, -0.29, 1.18), 0.07, 0.06, steel, n=6)
    limb((0.06, -0.29, 1.18), (0.28, -0.28, 1.29), 0.06, 0.055, steel, n=6)
    chunk((0.31, -0.28, 1.3), (0.11, 0.11, 0.11), steel)
    limb((-0.08, -0.2, 1.06), (0.1, -0.32, 0.84), 0.085, 0.07, steel, n=6)
    limb((0.1, -0.32, 0.84), (0.04, -0.33, 0.58), 0.07, 0.055, steel, n=6)
    chunk((0.09, -0.33, 0.55), (0.17, 0.08, 0.07), dark)
    # 창 (말 머리 위로)
    limb((-0.4, -0.28, 1.27), (1.85, -0.28, 1.4), 0.055, 0.016, lance, n=6)
    cyl(0.16, 0.16, (0.42, -0.28, 1.317), axis='X', r2=0.05, mat=steel, n=8)
    limb((1.6, -0.28, 1.386), (1.98, -0.28, 1.41), 0.04, 0.004, steel, n=4)

def arm_rhino():
    skin = toon('skin', '#8e877a', hatch=0.55, light='#bdb5a3')
    plate = toon('plate', '#6f757b', spec=0.6, light='#a3a9ae', panel=('x', 0.19, 0.018, 0.0))
    horn = toon('horn', '#e6d8b2', spec=0.3, light='#fff6dc')
    strap = toon('strap', '#6b4a2e')
    brass = toon('brass', '#d1a046', spec=0.85)
    dark = toon('dark', '#3e3d42', light='#5f5e66')
    loft([((-0.88, 0, 0.62), 0.24, 0.28), ((-0.6, 0, 0.66), 0.36, 0.38), ((-0.1, 0, 0.7), 0.4, 0.42),
          ((0.3, 0, 0.76), 0.38, 0.44), ((0.56, 0, 0.72), 0.3, 0.32)], skin, n=8)
    limb((0.5, 0, 0.74), (1.12, 0, 0.5), 0.26, 0.13, skin, n=6, sq=(0.85, 1))
    # 뿔 (과장)
    pts = [V(1.0, 0, 0.6), V(1.18, 0, 0.84), V(1.3, 0, 1.1), V(1.32, 0, 1.32)]
    rr = [0.13, 0.095, 0.05, 0.006]
    for i in range(3):
        limb(pts[i], pts[i + 1], rr[i], rr[i + 1], horn, n=6)
    limb((0.82, 0, 0.76), (0.94, 0, 0.98), 0.065, 0.006, horn, n=5)
    for y in (-0.12, 0.12):
        slab([(0.52, 0.92), (0.62, 0.94), (0.52, 1.1)], 0.05, skin, y=y, inset=0.2)
    box((0.05, 0.02, 0.04), (0.8, -0.2, 0.72), mat=dark, bevel=0, outline=False)
    # 다리 (배 밑 틈)
    for (hip, foot, r0) in (((0.36, -0.22, 0.5), (0.46, -0.24, 0.06), 0.15),
                            ((0.3, 0.22, 0.5), (0.16, 0.24, 0.07), 0.14),
                            ((-0.6, -0.22, 0.5), (-0.74, -0.24, 0.06), 0.16),
                            ((-0.55, 0.22, 0.5), (-0.4, 0.24, 0.07), 0.15)):
        limb(hip, foot, r0, r0 * 0.75, skin, n=6)
        chunk(tuple(V(*foot) + V(0.02, 0, -0.02)), (0.24, 0.22, 0.1), dark, top=(0.85, 0.85))
    # 쇠판 갑옷
    for x0, x1 in ((-0.78, -0.4), (-0.42, -0.02), (-0.04, 0.36)):
        zc = 0.66 if x0 < -0.5 else 0.72
        half_shell(x0, x1, zc, 0.4, 0.42, plate, scale=1.1, bevel=0.012)
        for xr in (x0 + 0.08, x1 - 0.08):
            box((0.04, 0.03, 0.04), (xr, -0.43, zc + 0.04), mat=brass, bevel=0, outline=False)
    chunk((0.78, 0, 0.84), (0.3, 0.3, 0.1), plate, rot=(0, 25, 0), top=(0.7, 0.8))
    band(0.42, 0.75, 0.38, 0.44, 0.05, strap, scale=1.04)
    limb((-0.88, 0, 0.7), (-1.0, 0, 0.5), 0.03, 0.02, skin, n=4)

def arm_train():
    # 스팀펑크: 그을린 짙은 초록 + 바랜 놋쇠, 리벳 · 판 이음, 큰 배장기
    green = toon('green', '#4b5e4f', spec=0.35, light='#7a917c', panel=('x', 0.21, 0.018, 0.06),
                 grad=('x', 0.2, 1.0, '#2c2f31', 0.6))
    cab = toon('cab', '#4b5e4f', light='#7a917c', panel=('x', 0.18, 0.018, 0.02), grad=('z', 0.95, 1.2, '#2c2f31', 0.5))
    soot = toon('soot', '#3e4045', light='#6f737b', hatch=0.5, grad=('z', 1.1, 1.45, '#1d1e22', 0.7))
    brass = toon('brass', '#c29a4c', spec=0.8, light='#ead090')
    iron = toon('iron', '#6a6e72', spec=0.5, light='#9da2a6')
    wheel = toon('wheel', '#585b60', light='#878b92', panel=('xz', 0.11, 0.022))
    fire = glow('fire', '#ffa53a', core='#ffe08a')
    lamp = glow('lamp', '#ffe9a6')
    dark = toon('dark', '#2d2e33', light='#53565e')
    rv = toon('rivet', '#d7c08a', spec=0.6)
    cyl(0.3, 1.26, (0.34, 0, 0.68), axis='X', mat=green, n=12)
    cyl(0.325, 0.3, (1.1, 0, 0.68), axis='X', mat=soot, n=12)
    cyl(0.28, 0.05, (1.27, 0, 0.68), axis='X', mat=soot, n=12)
    rivets((1.0, -0.31, 0.84), (1.0, -0.31, 0.52), 4, rv, r=0.022)
    for x in (0.0, 0.42, 0.88):
        cyl(0.312, 0.05, (x, 0, 0.68), axis='X', mat=brass, n=12)
    cyl(0.1, 0.22, (1.1, 0, 1.06), mat=soot, n=10)
    cyl(0.1, 0.22, (1.1, 0, 1.27), r2=0.21, mat=soot, n=10)
    cyl(0.225, 0.06, (1.1, 0, 1.41), mat=dark, n=10)
    cyl(0.12, 0.16, (0.5, 0, 1.0), mat=brass, n=10)
    cyl(0.085, 0.07, (0.5, 0, 1.11), mat=brass, n=10)
    cyl(0.1, 0.12, (0.12, 0, 0.98), mat=green, n=10)
    cyl(0.025, 0.14, (-0.18, 0, 1.03), mat=brass, n=6)
    box((0.15, 0.17, 0.15), (1.2, 0, 1.05), mat=soot, bevel=0.015)
    box((0.02, 0.11, 0.1), (1.28, 0, 1.05), mat=lamp, bevel=0, outline=False)
    # 운전실
    box((0.55, 0.7, 0.64), (-0.56, 0, 0.86), mat=cab, bevel=0.02)
    box((0.7, 0.8, 0.07), (-0.56, 0, 1.21), mat=dark, bevel=0.015)
    box((0.28, 0.02, 0.26), (-0.56, -0.355, 0.95), mat=brass, bevel=0, outline=False)
    box((0.22, 0.025, 0.2), (-0.56, -0.36, 0.95), mat=fire, bevel=0, outline=False)
    rivets((-0.8, -0.356, 0.6), (-0.32, -0.356, 0.6), 5, rv, r=0.02)
    box((2.12, 0.74, 0.08), (0.2, 0, 0.39), mat=dark, bevel=0.012)
    rivets((-0.7, -0.372, 0.39), (1.1, -0.372, 0.39), 10, rv, r=0.018)
    for x in (-0.45, 0.06, 0.57):
        for y, s in ((-0.31, 1), (0.31, -1)):
            cyl(0.26, 0.07, (x, y, 0.27), axis='Y', mat=dark, n=16)
            cyl(0.205, 0.03, (x, y - 0.045 * s, 0.27), axis='Y', mat=wheel, n=16, outline=False)
            cyl(0.065, 0.04, (x, y - 0.065 * s, 0.27), axis='Y', mat=brass, n=8, outline=False)
    cyl(0.14, 0.07, (1.02, -0.29, 0.15), axis='Y', mat=dark, n=12)
    cyl(0.1, 0.03, (1.02, -0.33, 0.15), axis='Y', mat=wheel, n=12, outline=False)
    box((1.08, 0.035, 0.07), (0.06, -0.41, 0.2), mat=iron, bevel=0.01)
    box((0.62, 0.035, 0.06), (0.84, -0.42, 0.26), rot=(0, -9, 0), mat=brass, bevel=0.01)
    box((0.34, 0.16, 0.22), (1.0, -0.3, 0.34), mat=soot, bevel=0.02)
    prism([(1.2, 0.46), (1.32, 0.46), (1.62, 0.02), (1.2, 0.02)], 0.74, iron, bevel=0.02)
    for z in (0.12, 0.24, 0.36):
        box((0.04, 0.02, 0.2), (1.25 + (0.46 - z) * 0.68, -0.375, z), rot=(0, 34, 0), mat=dark, bevel=0,
            outline=False)
    box((0.09, 0.88, 0.13), (1.25, 0, 0.45), mat=dark, bevel=0.015)

def arm_c_bikers():
    paint = toon('paint', '#d48a2b', spec=0.8)
    chrome = toon('chrome', '#b9bec5', spec=1.0, light='#eef1f4')
    tire = toon('tire', '#3b3e46', light='#686c78')
    eng = toon('eng', '#5d616a', spec=0.6, light='#8b909a')
    leather = toon('leather', '#704b30', hatch=0.3, light='#9a6c48')
    skin = toon('skin', '#c8956a', light='#e6b88e')
    pants = toon('pants', '#555b4a', light='#7c836d')
    helm = toon('helm', '#3f434b', spec=0.9, light='#7a808c')
    lamp = glow('lamp', '#ffe8a0')
    dark = toon('dark', '#2f3238', light='#575c66')
    beard = toon('beard', '#5c3d27')
    for x in (-0.76, 0.96):
        cyl(0.33, 0.17, (x, 0, 0.33), axis='Y', mat=tire, n=16)
        cyl(0.2, 0.18, (x, 0, 0.33), axis='Y', mat=chrome, n=10, outline=False)
        cyl(0.065, 0.2, (x, 0, 0.33), axis='Y', mat=dark, n=8, outline=False)
    # 뒷 흙받이
    arc = [(math.cos(math.radians(a)) * 0.42 - 0.76, math.sin(math.radians(a)) * 0.42 + 0.33) for a in range(20, 171, 15)]
    arc_in = [(math.cos(math.radians(a)) * 0.36 - 0.76, math.sin(math.radians(a)) * 0.36 + 0.33) for a in range(170, 19, -15)]
    prism(arc + arc_in, 0.2, paint, bevel=0.01)
    # 뼈대 · 앞포크 (길게 누운)
    limb((-0.76, 0, 0.33), (-0.15, 0, 0.42), 0.035, 0.035, dark, n=6)
    limb((-0.4, 0, 0.8), (0.48, 0, 0.96), 0.04, 0.04, dark, n=6)
    limb((0.48, 0, 0.96), (0.12, 0, 0.36), 0.04, 0.04, dark, n=6)
    for y in (-0.09, 0.09):
        limb((0.96, y, 0.33), (0.5, y, 1.1), 0.035, 0.035, chrome, n=6)
    box((0.12, 0.26, 0.08), (0.52, 0, 1.06), mat=chrome, bevel=0.01)
    cyl(0.1, 0.12, (0.66, 0, 1.0), axis='X', mat=chrome, n=10)
    cyl(0.08, 0.02, (0.73, 0, 1.0), axis='X', mat=lamp, n=10, outline=False)
    chunk((0.2, 0, 0.98), (0.5, 0.27, 0.2), paint, top=(0.8, 0.7), rot=(0, 8, 0))
    slab([(-0.6, 0.84), (-0.12, 0.88), (0.02, 0.96), (-0.1, 0.8), (-0.6, 0.76)], 0.27, dark, inset=0.2)
    # 엔진 (V 둘)
    chunk((0.04, 0, 0.52), (0.44, 0.3, 0.26), eng, top=(0.9, 0.9))
    box((0.16, 0.28, 0.3), (-0.06, 0, 0.75), rot=(0, -22, 0), mat=eng, bevel=0.02)
    box((0.16, 0.28, 0.3), (0.18, 0, 0.75), rot=(0, 22, 0), mat=eng, bevel=0.02)
    for z in (0.0, 0.09):
        limb((0.12, -0.18, 0.48 + z), (-0.3, -0.21, 0.38 + z), 0.038, 0.038, chrome, n=6)
        limb((-0.3, -0.21, 0.38 + z), (-1.08, -0.21, 0.46 + z), 0.038, 0.045, chrome, n=6)
    # 사람 (팔이 몸에서 떨어지게 · 다른 색)
    chunk((-0.2, 0, 1.3), (0.34, 0.36, 0.52), leather, rot=(0, 22, 0), top=(1.1, 1.1), bot=(0.85, 0.85))
    chunk((-0.28, 0, 1.0), (0.3, 0.32, 0.16), pants)
    chunk((0.0, 0, 1.68), (0.23, 0.22, 0.23), helm, top=(0.85, 0.85))
    box((0.06, 0.2, 0.06), (0.11, 0, 1.68), mat=chrome, bevel=0.008)
    slab([(0.06, 1.6), (0.14, 1.58), (0.06, 1.44), (-0.02, 1.54)], 0.17, beard, inset=0.15)
    for y in (-0.26, 0.26):
        limb((-0.1, y, 1.48), (0.14, y * 1.15, 1.3), 0.07, 0.06, skin, n=6)
        limb((0.14, y * 1.15, 1.3), (0.38, y, 1.31), 0.06, 0.05, skin, n=6)
        chunk((0.41, y, 1.31), (0.09, 0.09, 0.09), dark)
        limb((0.38, y, 1.31), (0.5, y * 0.4, 1.12), 0.022, 0.022, chrome, n=4)
    limb((-0.3, -0.16, 0.98), (0.12, -0.22, 0.86), 0.1, 0.08, pants, n=6)
    limb((0.12, -0.22, 0.86), (0.22, -0.24, 0.5), 0.08, 0.065, pants, n=6)
    chunk((0.26, -0.24, 0.45), (0.2, 0.11, 0.12), dark, top=(0.8, 1))

def arm_c_dozer():
    yel = toon('yel', '#eab62b', spec=0.45, light='#ffe27a', panel=('x', 0.3, 0.02, 0.04), hatch=0.3)
    blk = toon('blk', '#35373c', light='#62666f')
    steel = toon('steel', '#8f9397', spec=0.8)
    glass = toon('glass', '#86b8b3', spec=1.0, light='#d6f0ea')
    track = toon('track', '#3f4147', light='#6a6e77')
    beacon = glow('beacon', '#ffb52e', core='#fff0a8')
    tr = [(-0.95, 0.12), (-0.85, 0.02), (0.55, 0.02), (0.7, 0.15), (0.65, 0.38), (0.55, 0.44), (-0.85, 0.44),
          (-0.97, 0.32)]
    for y in (-0.33, 0.33):
        prism(tr, 0.3, track, y=y, bevel=0.025)
    for i in range(10):
        x = -0.86 + i * 0.155
        box((0.07, 0.3, 0.05), (x, -0.33, 0.0), mat=blk, bevel=0.008, outline=False)
        if x < 0.55:
            box((0.07, 0.3, 0.04), (x, -0.33, 0.46), mat=blk, bevel=0.008, outline=False)
    for x in (-0.58, -0.25, 0.08, 0.38):
        cyl(0.1, 0.03, (x, -0.485, 0.2), axis='Y', mat=steel, n=8, outline=False)
    cyl(0.14, 0.04, (-0.8, -0.49, 0.25), axis='Y', mat=yel, n=8, smooth=False, outline=False)
    # 몸 · 운전실
    box((0.78, 0.64, 0.4), (0.24, 0, 0.64), mat=yel, bevel=0.03)
    box((0.03, 0.5, 0.3), (0.64, 0, 0.64), mat=blk, bevel=0, outline=False)
    box((0.62, 0.64, 0.7), (-0.46, 0, 0.8), mat=yel, bevel=0.03)
    box((0.74, 0.72, 0.07), (-0.46, 0, 1.18), mat=blk, bevel=0.015)
    box((0.44, 0.02, 0.38), (-0.46, -0.322, 0.9), mat=glass, bevel=0, outline=False)
    box((0.02, 0.5, 0.36), (-0.145, 0, 0.9), mat=glass, bevel=0, outline=False)
    cyl(0.045, 0.42, (0.42, 0.14, 1.0), mat=blk, n=8)
    box((0.07, 0.07, 0.06), (-0.3, 0, 1.25), mat=beacon, bevel=0.01)
    # 삽날 (과장: 몸보다 높고 넓게)
    blade = [(0.95, 0.0), (1.25, 0.0), (1.2, 0.08), (1.13, 0.26), (1.11, 0.46), (1.15, 0.68), (1.28, 0.9),
             (1.2, 0.96), (1.0, 0.92), (0.95, 0.62)]
    prism(blade, 1.12, yel, bevel=0.025)
    box((0.08, 1.14, 0.07), (1.21, 0, 0.035), mat=steel, bevel=0.01)
    for z in (0.18, 0.4, 0.62, 0.82):
        box((0.045, 0.02, 0.24), (1.07, -0.565, z), rot=(0, 45, 0), mat=blk, bevel=0, outline=False)
    for y in (-0.42, 0.42):
        limb((-0.1, y, 0.24), (1.0, y, 0.3), 0.06, 0.06, yel, n=4)
    limb((0.4, -0.36, 0.74), (0.72, -0.4, 0.68), 0.055, 0.055, yel, n=6)
    limb((0.72, -0.4, 0.68), (0.98, -0.4, 0.62), 0.035, 0.035, steel, n=6)
    prism([(-0.92, 0.5), (-1.02, 0.5), (-1.08, 0.12), (-1.2, 0.0), (-1.04, 0.02), (-0.97, 0.2)], 0.1, blk,
          bevel=0.01)

# ===================================================================== 소환수
def arm_robot():
    # 땅딸막한 전투 메카: 짧은 다리 · 큰 몸통/어깨 · 큰 팔 대포 = 한 덩어리
    armor = toon('armor', '#a6a9a2', shadow='#4f535e', light='#d2d4ca', panel=('xz', 0.24, 0.018, 0.05))
    frame = toon('frame', '#3b3e46', light='#666b76', panel=('z', 0.12, 0.016))
    acc = toon('acc', '#c58a2c', spec=0.4, light='#e8b456')
    visor = glow('visor', '#6ff0cf', core='#effff9')
    metal = toon('metal', '#80868e', spec=0.85, light='#b9bec4')
    rv = toon('rivet', '#d3d0c2', spec=0.5)
    hole = toon('hole', '#1c1e23', hl=False)
    chunk((0, 0, 0.66), (0.4, 0.5, 0.24), frame, bevel=0.015)
    chunk((0.03, 0, 1.06), (0.72, 0.78, 0.6), armor, top=(1.1, 1.12), bot=(0.75, 0.72), bevel=0.035)
    box((0.05, 0.44, 0.16), (0.4, 0, 1.02), mat=acc, bevel=0.01)
    vent((0.0, -0.38, 0.92), 0.3, 0.18, 3, hole)
    chunk((0.2, 0, 1.42), (0.26, 0.24, 0.2), armor, top=(0.7, 0.75), bevel=0.015)
    box((0.05, 0.2, 0.05), (0.335, 0, 1.42), mat=visor, bevel=0, outline=False)
    slab([(0.12, 1.5), (-0.2, 1.62), (-0.1, 1.48)], 0.06, acc, inset=0.2)
    box((0.36, 0.56, 0.56), (-0.44, 0, 1.1), mat=frame, bevel=0.03)
    vent((-0.44, -0.285, 1.1), 0.24, 0.32, 4, hole)
    for y in (-0.15, 0.15):
        cyl(0.12, 0.2, (-0.56, y, 0.78), r2=0.07, mat=metal, n=8)
    # 먼 어깨 · 주먹
    chunk((-0.02, 0.5, 1.22), (0.44, 0.24, 0.38), armor, top=(0.8, 1.0), bevel=0.02)
    chunk((0.2, 0.52, 0.82), (0.26, 0.22, 0.28), armor, bevel=0.015)
    # 다리 (짧고 굵게)
    for hip, knee, ankle, y in (((0.06, -0.22, 0.62), (0.22, -0.24, 0.4), (0.16, -0.24, 0.12), -0.24),
                                ((-0.06, 0.22, 0.62), (-0.1, 0.24, 0.38), (-0.28, 0.24, 0.13), 0.24)):
        limb(hip, knee, 0.13, 0.12, frame, n=6)
        limb(knee, ankle, 0.19, 0.15, armor, n=4, phase=math.pi / 4, bevel=0.012)
        chunk(knee, (0.2, 0.24, 0.16), acc, bevel=0.01)
        a = V(*ankle)
        prism([(a.x - 0.18, a.z - 0.14), (a.x + 0.3, a.z - 0.14), (a.x + 0.26, a.z - 0.02), (a.x + 0.06, a.z + 0.06),
               (a.x - 0.16, a.z + 0.04)], 0.28, frame, y=y, bevel=0.015)
    # 가까운 어깨 (크게) + 팔 대포 (크게)
    chunk((0.0, -0.52, 1.24), (0.56, 0.28, 0.46), armor, top=(0.78, 1.0), bevel=0.03)
    box((0.42, 0.02, 0.08), (0.0, -0.665, 1.27), mat=acc, bevel=0, outline=False)
    rivets((-0.2, -0.665, 1.13), (0.2, -0.665, 1.13), 4, rv, r=0.024)
    box((0.84, 0.34, 0.4), (0.38, -0.56, 0.84), mat=armor, bevel=0.04)
    vent((0.44, -0.735, 0.84), 0.28, 0.24, 3, hole)
    box((0.12, 0.35, 0.41), (0.1, -0.56, 0.84), mat=acc, bevel=0.01)
    for z in (0.92, 0.76):
        cyl(0.07, 0.42, (1.0, -0.56, z), axis='X', mat=metal, n=8)
    box((0.1, 0.3, 0.36), (1.24, -0.56, 0.84), mat=frame, bevel=0.015)

def arm_bear():
    # 북유럽 목판: 어깨 혹 · 무거운 머리/턱, 털 해칭, 갑옷 판 이음 · 리벳
    fur = toon('fur', '#8a6140', hatch=0.75, hatch_base=0.3, outline=BROWN, light='#b58759')
    fur2 = toon('fur2', '#6a482f', hatch=0.75, outline=BROWN, light='#906947')
    iron = toon('iron', '#7b7e7a', spec=0.4, light='#abaea7', hatch=0.4, outline=BROWN, panel=('x', 0.12, 0.018))
    strap = toon('strap', '#4f3726')
    gold = toon('gold', '#cc9c42', spec=0.85)
    ivory = toon('ivory', '#ebdfc3')
    dark = toon('dark', '#2e2626')
    eye = glow('eye', '#ffcc55')
    rv = toon('rivet', '#e0c27a', spec=0.6)
    loft([((-0.8, 0, 0.58), 0.26, 0.3), ((-0.5, 0, 0.63), 0.36, 0.38), ((-0.05, 0, 0.72), 0.4, 0.46),
          ((0.26, 0, 0.88), 0.4, 0.54), ((0.52, 0, 0.8), 0.32, 0.4)], fur, n=8, jitter=0.03, seed=2)
    # 어깨 혹 털 (뾰족)
    slab([(-0.2, 1.08), (0.0, 1.3), (0.1, 1.24), (0.22, 1.44), (0.32, 1.34), (0.44, 1.38), (0.52, 1.14)], 0.5, fur2,
         inset=0.2)
    limb((0.5, 0, 0.82), (0.98, 0, 0.68), 0.33, 0.25, fur, n=6)
    limb((0.98, 0, 0.66), (1.34, 0, 0.54), 0.18, 0.11, fur, n=6)
    box((0.08, 0.13, 0.09), (1.36, 0, 0.58), mat=dark, bevel=0.01)
    limb((0.82, 0, 0.48), (1.26, 0, 0.3), 0.12, 0.065, fur2, n=5)
    for x in (1.06, 1.18):
        slab([(x, 0.5), (x + 0.05, 0.5), (x + 0.025, 0.41)], 0.12, ivory, inset=0.2, outline=False)
        slab([(x - 0.02, 0.33), (x + 0.03, 0.33), (x + 0.005, 0.41)], 0.1, ivory, inset=0.2, outline=False)
    for y in (-0.16, 0.16):
        chunk((0.74, y, 1.04), (0.13, 0.08, 0.14), fur, top=(0.3, 0.4))
    box((0.06, 0.02, 0.035), (1.02, -0.2, 0.75), mat=eye, bevel=0, outline=False)
    chunk((0.92, 0, 0.92), (0.44, 0.4, 0.1), iron, top=(0.7, 0.8), rot=(0, 14, 0), bevel=0.01)
    slab([(0.42, 0.66), (0.86, 0.56), (0.8, 0.42), (0.74, 0.5), (0.68, 0.36), (0.62, 0.48), (0.55, 0.34),
          (0.5, 0.46), (0.42, 0.4)], 0.6, fur2, inset=0.12)
    for hip, paw, r0, m in (((0.42, -0.22, 0.62), (0.58, -0.24, 0.16), 0.18, fur),
                            ((0.3, 0.22, 0.62), (0.18, 0.24, 0.16), 0.17, fur2),
                            ((-0.56, -0.22, 0.58), (-0.7, -0.24, 0.15), 0.19, fur),
                            ((-0.5, 0.22, 0.58), (-0.32, 0.24, 0.15), 0.17, fur2)):
        limb(hip, paw, r0, r0 * 0.72, m, n=6)
        chunk(tuple(V(*paw) + V(0.04, 0, -0.08)), (0.28, 0.2, 0.14), m, top=(0.8, 0.9))
        if paw[1] < 0:
            for dy in (-0.06, 0.0, 0.06):
                limb((paw[0] + 0.15, paw[1] + dy, 0.06), (paw[0] + 0.25, paw[1] + dy, 0.0), 0.025, 0.006, ivory,
                     n=4, outline=False)
    # 갑옷: 등 판 셋 (혹 뒤) · 리벳 · 끈
    for (x0, x1, sc, lift) in ((-0.5, -0.34, 1.07, 0.0), (-0.37, -0.21, 1.06, 0.02), (-0.24, -0.08, 1.05, 0.03)):
        half_shell(x0, x1, 0.7, 0.4, 0.46, iron, scale=sc, lift=lift, bevel=0.01)
        cyl(0.024, 0.03, ((x0 + x1) / 2, -0.45, 0.74), axis='Y', mat=rv, n=6, smooth=False, outline=False)
    band(0.08, 0.76, 0.4, 0.5, 0.08, strap, scale=1.05)
    box((0.1, 0.03, 0.1), (0.08, -0.45, 0.6), mat=gold, bevel=0.01)
    zigzag(-0.6, 0.38, 0.45, 0.2, 6, 0.66, fur, jag=0.5, bevel=0.01)

def _wolf(o, s, mat, eye=None, teeth=None, seed=0, dark=None):
    dark = dark or mat
    def P(x, y, z):
        return tuple(V(*o) + V(x, y, z) * s)
    oy = V(*o).y
    loft([(P(-0.55, 0, 0.6), 0.13 * s, 0.15 * s), (P(-0.3, 0, 0.62), 0.16 * s, 0.19 * s),
          (P(0.05, 0, 0.65), 0.18 * s, 0.25 * s), (P(0.32, 0, 0.68), 0.19 * s, 0.27 * s),
          (P(0.48, 0, 0.74), 0.15 * s, 0.18 * s)], mat, n=7, jitter=0.04, seed=seed)
    limb(P(0.42, 0, 0.74), P(0.68, 0, 0.9), 0.16 * s, 0.12 * s, mat, n=6)
    chunk(P(0.75, 0, 0.92), (0.24 * s, 0.22 * s, 0.19 * s), mat, top=(0.8, 0.8))
    limb(P(0.77, 0, 0.94), P(1.1, 0, 0.84), 0.11 * s, 0.04 * s, mat, n=5)
    limb(P(0.79, 0, 0.83), P(1.04, 0, 0.67), 0.07 * s, 0.03 * s, dark, n=5)
    for y in (-0.08, 0.08):
        slab([(P(0.6, 0, 0)[0], P(0, 0, 1.0)[2]), (P(0.78, 0, 0)[0], P(0, 0, 1.02)[2]),
              (P(0.63, 0, 0)[0], P(0, 0, 1.34)[2])], 0.07 * s, dark, y=oy + y * s, inset=0.2)
    if teeth:
        slab([(P(0.92, 0, 0)[0], P(0, 0, 0.82)[2]), (P(0.97, 0, 0)[0], P(0, 0, 0.82)[2]), (P(0.94, 0, 0)[0], P(0, 0, 0.75)[2])],
             0.12 * s, teeth, y=oy, inset=0.1, outline=False)
    if eye:
        box((0.08 * s, 0.02, 0.05 * s), P(0.86, -0.1, 0.95), mat=eye, bevel=0, outline=False)
    def F(pts, d, m):
        slab([(P(x, 0, 0)[0], P(0, 0, z)[2]) for x, z in pts], d * s, m, y=oy, inset=0.25)
    F([(0.32, 0.94), (0.62, 1.0), (0.5, 0.84), (0.58, 0.72), (0.4, 0.6), (0.36, 0.74), (0.2, 0.84)], 0.42, dark)
    F([(-0.4, 0.76), (-0.25, 0.9), (-0.18, 0.82), (-0.05, 0.96), (0.05, 0.86), (0.2, 0.96), (0.0, 0.8), (-0.3, 0.72)],
      0.22, dark)
    for a, b, c, y, r in (((0.38, 0.52), (0.62, 0.34), (0.9, 0.24), -0.11, 0.14),
                          ((0.35, 0.52), (0.52, 0.3), (0.72, 0.14), 0.11, 0.13),
                          ((-0.45, 0.52), (-0.7, 0.38), (-0.96, 0.26), -0.11, 0.17),
                          ((-0.42, 0.52), (-0.6, 0.32), (-0.8, 0.18), 0.11, 0.16)):
        limb(P(a[0], y, a[1]), P(b[0], y, b[1]), r * s, 0.1 * s, dark, n=5)
        limb(P(b[0], y, b[1]), P(c[0], y, c[1]), 0.1 * s, 0.065 * s, dark, n=5)
        chunk(P(c[0] + 0.04, y, c[1] - 0.03), (0.17 * s, 0.11 * s, 0.09 * s), dark)
    F([(-0.5, 0.68), (-0.75, 0.84), (-1.12, 0.96), (-0.94, 0.8), (-1.06, 0.74), (-0.7, 0.62), (-0.52, 0.58)], 0.16,
      dark)

def arm_su_wolf():
    # 수묵: 덮치려는 한 마리, 밝은 회색 몸 + 먹 악센트, 붉은 눈 하나
    body = toon('wolf', '#8a8794', shadow='#33313b', light='#b9b6c2', hatch=0.9, hatch_base=0.2, hatch_n=40)
    ink = toon('ink', '#36353c', shadow='#121116', light='#57555d', hatch=0.9, hatch_n=40)
    _wolf_pounce(body, ink, glow('red', '#ef4a2c'), toon('teeth', '#f2eee2'))

def arm_su_crab():
    # 스팀펑크 놋쇠 + 강철: 판 이음 · 리벳, 집게 손바닥은 밝은 놋쇠에 짙은 이음
    brass = toon('brass', '#cc9c44', spec=0.5, light='#ecc875', panel=('x', 0.22, 0.02, 0.04))
    palm = toon('palm', '#d6a74c', shadow='#8a6630', light='#f3d384', spec=0.5, panel=('z', 0.12, 0.022))
    steel = toon('steel', '#959ca2', spec=0.5, light='#c9d0d4', panel=('z', 0.1, 0.016))
    dark = toon('dark', '#55565a', light='#808086')
    eye = glow('eye', '#ffcf55', core='#fff3c8')
    rv = toon('rivet', '#ece0b8', spec=0.6)
    def ring(z, sc, rx=0.66, ry=0.48):
        return [(math.cos(math.radians(a)) * rx * sc,
                 math.sin(math.radians(a)) * ry * sc * (1.1 if math.sin(math.radians(a)) < 0 else 1), z)
                for a in range(0, 360, 30)]
    hull(ring(0.24, 0.7) + ring(0.44, 1.0) + ring(0.66, 0.74) + ring(0.74, 0.42), brass, bevel=0.015)
    hull(ring(0.4, 1.05) + ring(0.48, 1.05), steel)
    for a in range(195, 350, 18):
        r = math.radians(a)
        cyl(0.024, 0.03, (math.cos(r) * 0.71, math.sin(r) * 0.53 - 0.02, 0.44), axis='Y', mat=rv, n=6,
            smooth=False, outline=False)
    box((0.34, 0.24, 0.08), (0.0, 0.06, 0.77), mat=steel, bevel=0.015)
    for x in (-0.24, 0.24):
        cyl(0.045, 0.26, (x, 0.26, 0.82), mat=dark, n=8)
        cyl(0.065, 0.04, (x, 0.26, 0.96), mat=brass, n=8)
    for x in (-0.15, 0.15):
        cyl(0.028, 0.18, (x, -0.36, 0.8), mat=dark, n=6)
        cyl(0.055, 0.08, (x, -0.36, 0.92), mat=eye, n=6, smooth=False)
    for sx in (-1, 1):
        for y in (-0.02, 0.18, 0.38):
            b = V(sx * 0.58, y, 0.36)
            k = V(sx * 0.9, y * 1.25, 0.56)
            t = V(sx * 1.04, y * 1.4, 0.02)
            limb(b, k, 0.075, 0.065, steel, n=5)
            limb(k, t, 0.065, 0.01, steel, n=5)
            chunk(tuple(k), (0.11, 0.11, 0.11), brass)
    for sx, sc in ((1, 1.25), (-1, 0.85)):
        b = V(sx * 0.42, -0.3, 0.45)
        e = V(sx * 0.82, -0.5, 0.56)
        c = V(sx * 0.84, -0.6, 0.62 + 0.34 * sc)
        limb(b, e, 0.085, 0.075, steel, n=5)
        limb(e, c, 0.075, 0.1 * sc, palm, n=5)
        chunk(tuple(c), (0.36 * sc, 0.3 * sc, 0.42 * sc), palm, top=(0.95, 0.85), bot=(0.75, 0.75), bevel=0.012)
        cyl(0.025, 0.03, tuple(c + V(-sx * 0.06 * sc, -0.16 * sc, 0)), axis='Y', mat=rv, n=6, smooth=False,
            outline=False)
        cyl(0.025, 0.03, tuple(c + V(sx * 0.06 * sc, -0.16 * sc, 0)), axis='Y', mat=rv, n=6, smooth=False,
            outline=False)
        top = c + V(0, 0, 0.2 * sc)
        for side, r0, (m1, m2) in ((1, 0.13, ((0.24, -0.03, 0.26), (0.05, -0.05, 0.52))),
                                   (-1, 0.11, ((0.22, -0.04, 0.2), (0.0, -0.06, 0.42)))):
            p0 = top + V(side * sx * 0.1 * sc, 0, 0)
            p1 = top + V(side * sx * m1[0] * sc, m1[1], m1[2] * sc)
            p2 = top + V(side * sx * m2[0] * sc, m2[1], m2[2] * sc)
            m = palm if side > 0 else steel
            limb(p0, p1, r0 * sc, r0 * 0.75 * sc, m, n=5)
            limb(p1, p2, r0 * 0.75 * sc, 0.014, m, n=5)

def arm_su_kangaroo():
    # 깎은 면 로우폴리: 해칭 없이 면마다 한 색, 돌 층 선 · 틈 이끼, 가슴 핵 크게
    stone = toon('stone', '#9a9483', shadow='#34323b', light='#e8e1ca', panel=('z', 0.22, 0.024, 0.02),
                 bands=('x', 0.46, 0.03, '#8fb852'))
    stone2 = toon('stone2', '#7e7a72', shadow='#2a2830', light='#c8c1ad', panel=('z', 0.22, 0.024, 0.02),
                  bands=('x', 0.46, 0.03, '#7ea548'))
    core = glow('core', '#ffb43c', core='#fff0b0')
    dark = toon('dark', '#2e2c33', hl=False)
    R = dict(corner=0.3, n=10)
    # 한 덩어리: 짧은 다리 둘 · 큰 몸통 (핵) · 몸에 붙은 어깨 · 다리에 닿는 큰 주먹
    for sy, m, seed in ((1, stone2, 21), (-1, stone, 22)):
        rock((-0.05, sy * 0.3, 0.2), (0.5, 0.44, 0.46), m, seed=seed, flat=0.25, **R)
    rock((-0.05, 0, 0.78), (0.86, 1.0, 0.86), stone, seed=5, **R)
    rock((0.1, 0, 1.32), (0.4, 0.42, 0.36), stone2, seed=7, **R)
    cyl(0.21, 0.06, (0.33, 0, 0.8), axis='X', mat=dark, n=6, smooth=False, outline=False)
    cyl(0.16, 0.08, (0.35, 0, 0.8), axis='X', mat=core, n=6, smooth=False, outline=False)
    for y in (-0.08, 0.08):
        box((0.04, 0.08, 0.05), (0.29, y, 1.34), mat=core, bevel=0, outline=False)
    for sy, m, seed in ((1, stone2, 30), (-1, stone, 40)):
        rock((-0.02, sy * 0.58, 1.08), (0.54, 0.48, 0.54), m, seed=seed, **R)
        rock((0.22, sy * 0.64, 0.46), (0.58, 0.52, 0.6), m, seed=seed + 3, n=12, corner=0.3)

def _wing(sh, wr, mat_cov, mat_prim, y, prim_angs, prim_len, sec_n=4, scale=1.0):
    """깃으로만 만든 날개: 어깨 sh -> 손목 wr, 손목에서 첫째깃 부채, 팔 따라 덮깃 · 둘째깃."""
    sh, wr = V(*sh), V(*wr)
    limb((sh.x, y, sh.y), (wr.x, y, wr.y), 0.07 * scale, 0.05 * scale, mat_cov, n=5)
    for i, ang in enumerate(prim_angs):
        feather(wr + V(-0.02 * i, -0.03 * i), ang, prim_len * (1 - 0.06 * i) * scale, 0.12 * scale, mat_prim,
                y=y + 0.005 * i)
    for i in range(sec_n):
        t = (i + 0.5) / sec_n
        b = sh.lerp(wr, t)
        feather(b, 205 - 8 * i, 0.42 * scale, 0.13 * scale, mat_prim, y=y + 0.02)
    for i in range(3):
        t = (i + 0.3) / 3
        b = sh.lerp(wr, t)
        feather(b, 160 - 6 * i, 0.3 * scale, 0.15 * scale, mat_cov, y=y - 0.02)

def rot_all(deg, axis='Y'):
    """장면 메시 전부를 원점 기준으로 돌림 (외곽선 붙이기 전)."""
    import bpy
    R = Matrix.Rotation(math.radians(deg), 4, axis)
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH':
            ob.data.transform(ob.matrix_world.inverted() @ R @ ob.matrix_world)

def _wolf_sit(body, ink, eye, teeth):
    """앉아 우는 늑대 (오른쪽을 봄): 몸은 밝은 회색, 다리 · 귀 · 갈기 · 꼬리는 먹."""
    # 꼬리 (땅을 따라 뒤로 휘어)
    slab([(-0.34, 0.12), (-0.6, 0.08), (-0.86, 0.22), (-0.96, 0.4), (-0.8, 0.3), (-0.62, 0.24), (-0.4, 0.3)],
         0.18, ink, y=0.12, inset=0.25)
    # 먼 쪽 앞다리 · 뒷발
    limb((0.18, 0.13, 0.62), (0.26, 0.14, 0.08), 0.085, 0.065, ink, n=5)
    chunk((0.33, 0.14, 0.04), (0.18, 0.11, 0.08), ink)
    chunk((0.0, 0.22, 0.05), (0.38, 0.13, 0.1), ink, top=(0.8, 0.9))
    # 엉덩이 · 몸 · 가슴
    chunk((-0.22, 0, 0.3), (0.58, 0.5, 0.52), body, top=(0.75, 0.85), bot=(0.95, 1.0), bevel=0.01)
    limb((-0.2, 0, 0.42), (0.1, 0, 0.88), 0.28, 0.24, body, n=7)
    chunk((0.2, 0, 0.74), (0.32, 0.38, 0.48), body, top=(0.9, 0.9), bot=(0.6, 0.7))
    # 뒷다리 허벅지 (가까운 쪽, 먹 띠) · 가까운 뒷발
    chunk((-0.18, -0.24, 0.26), (0.44, 0.08, 0.36), ink, top=(0.7, 1.0), rot=(0, -20, 0))
    chunk((0.02, -0.22, 0.05), (0.4, 0.13, 0.1), ink, top=(0.8, 0.9))
    # 갈기
    slab([(-0.06, 0.98), (0.06, 1.16), (0.14, 1.02), (0.26, 1.12), (0.36, 0.94), (0.32, 0.78), (0.14, 0.8),
          (-0.04, 0.82)], 0.46, ink, inset=0.22)
    # 목 · 머리 (위로 치켜듦)
    limb((0.14, 0, 0.88), (0.32, 0, 1.14), 0.19, 0.15, body, n=6)
    chunk((0.36, 0, 1.2), (0.28, 0.27, 0.25), body, rot=(0, -32, 0), top=(0.8, 0.8))
    limb((0.42, 0, 1.25), (0.68, 0, 1.5), 0.12, 0.05, body, n=5)
    limb((0.42, 0, 1.15), (0.66, 0, 1.28), 0.075, 0.03, ink, n=5)
    slab([(0.56, 1.36), (0.6, 1.34), (0.6, 1.42)], 0.12, teeth, inset=0.1, outline=False)
    slab([(0.55, 1.26), (0.59, 1.27), (0.56, 1.33)], 0.1, teeth, inset=0.1, outline=False)
    for y in (-0.09, 0.09):
        slab([(0.22, 1.26), (0.34, 1.3), (0.18, 1.52)], 0.08, ink, y=y, inset=0.2)
    box((0.08, 0.02, 0.05), (0.45, -0.14, 1.3), rot=(0, -30, 0), mat=eye, bevel=0, outline=False)
    # 가까운 앞다리
    limb((0.24, -0.13, 0.62), (0.3, -0.14, 0.08), 0.095, 0.07, ink, n=5)
    chunk((0.37, -0.14, 0.04), (0.19, 0.12, 0.08), ink)

def _wolf_pounce(body, ink, eye, teeth):
    """덮치려는 늑대 (오른쪽): 몸 낮게 수평, 머리 낮춰 앞으로 · 입 벌려 으르렁, 앞발 하나 뻗고 뒷다리 웅크림."""
    # 꼬리 (뒤로 들어 올림)
    slab([(-0.42, 0.6), (-0.6, 0.78), (-0.72, 1.04), (-0.62, 0.94), (-0.66, 0.84), (-0.5, 0.66), (-0.38, 0.52)],
         0.17, ink, inset=0.25)
    # 먼 쪽 다리 (몸 뒤)
    for y in (0.15,):
        limb((-0.34, y, 0.48), (-0.14, y, 0.26), 0.14, 0.09, ink, n=5)
        limb((-0.14, y, 0.26), (-0.38, y, 0.12), 0.09, 0.06, ink, n=5)
        chunk((-0.3, y, 0.04), (0.2, 0.11, 0.08), ink)
        limb((0.24, y, 0.42), (0.3, y, 0.2), 0.1, 0.07, ink, n=5)
        limb((0.3, y, 0.2), (0.26, y, 0.06), 0.07, 0.06, ink, n=5)
        chunk((0.32, y, 0.04), (0.18, 0.11, 0.08), ink)
    # 몸 (엉덩이가 어깨보다 조금 높게)
    loft([((-0.5, 0, 0.6), 0.17, 0.2), ((-0.28, 0, 0.6), 0.22, 0.27), ((0.0, 0, 0.56), 0.23, 0.29),
          ((0.24, 0, 0.52), 0.22, 0.28), ((0.36, 0, 0.5), 0.17, 0.2)], body, n=7, jitter=0.03, seed=4)
    chunk((-0.38, 0, 0.5), (0.4, 0.46, 0.44), body, top=(0.85, 0.9), bot=(0.7, 0.8))
    # 갈기 · 등털
    slab([(0.08, 0.76), (0.18, 0.88), (0.26, 0.79), (0.36, 0.84), (0.42, 0.74), (0.52, 0.7), (0.48, 0.56),
          (0.3, 0.6), (0.14, 0.62)], 0.4, ink, inset=0.22)
    slab([(-0.42, 0.78), (-0.3, 0.88), (-0.24, 0.8), (-0.12, 0.88), (-0.04, 0.78), (-0.2, 0.72), (-0.4, 0.72)],
         0.24, ink, inset=0.25)
    # 목 · 머리 (낮게 앞으로)
    limb((0.32, 0, 0.56), (0.56, 0, 0.5), 0.19, 0.16, body, n=6)
    chunk((0.62, 0, 0.5), (0.28, 0.27, 0.25), body, rot=(0, 8, 0), top=(0.8, 0.8))
    limb((0.68, 0, 0.53), (0.94, 0, 0.45), 0.12, 0.05, body, n=5)
    limb((0.66, 0, 0.41), (0.9, 0, 0.28), 0.075, 0.03, ink, n=5)
    for x, z0, z1 in ((0.8, 0.46, 0.39), (0.88, 0.44, 0.38)):
        slab([(x - 0.025, z0), (x + 0.025, z0), (x, z1)], 0.12, teeth, inset=0.1, outline=False)
    for x, z0, z1 in ((0.76, 0.33, 0.39), (0.84, 0.3, 0.36)):
        slab([(x - 0.022, z0), (x + 0.022, z0), (x, z1)], 0.1, teeth, inset=0.1, outline=False)
    for y in (-0.09, 0.09):
        slab([(0.5, 0.6), (0.62, 0.62), (0.4, 0.8)], 0.08, ink, y=y, inset=0.2)
    box((0.09, 0.02, 0.05), (0.72, -0.14, 0.56), rot=(0, 8, 0), mat=eye, bevel=0, outline=False)
    # 가까운 뒷다리 (웅크림) · 앞다리 (앞으로 뻗음)
    limb((-0.36, -0.17, 0.48), (-0.12, -0.18, 0.26), 0.16, 0.1, ink, n=5)
    limb((-0.12, -0.18, 0.26), (-0.36, -0.18, 0.12), 0.1, 0.065, ink, n=5)
    chunk((-0.28, -0.18, 0.04), (0.22, 0.12, 0.09), ink)
    limb((0.3, -0.15, 0.44), (0.52, -0.16, 0.24), 0.11, 0.08, ink, n=5)
    limb((0.52, -0.16, 0.24), (0.8, -0.16, 0.08), 0.08, 0.06, ink, n=5)
    chunk((0.84, -0.16, 0.05), (0.2, 0.12, 0.08), ink)

WEAPONS = {
    'arm_shotgun': (arm_shotgun, (8, 14), BROWN),
    'arm_sniper': (arm_sniper, (8, 14), NAVY),
    'arm_minigun': (arm_minigun, (10, 16), NAVY),
    'arm_rocket': (arm_rocket, (8, 14), NAVY),
    'arm_crossbow': (arm_crossbow, (8, 16), BROWN),
    'arm_a_bomber': (arm_a_bomber, (38, 40), NAVY),
    'arm_satellite': (arm_satellite, (28, 34), NAVY),
    'arm_volcano': (arm_volcano, (30, 20), NAVY),
    'arm_eagle': (arm_eagle, (6, 10), BROWN),
    'arm_a_anchor': (arm_a_anchor, (18, 32), BROWN),
    'arm_knight': (arm_knight, (6, 14), NAVY),
    'arm_rhino': (arm_rhino, (6, 14), NAVY),
    'arm_train': (arm_train, (8, 16), NAVY),
    'arm_c_bikers': (arm_c_bikers, (6, 12), NAVY),
    'arm_c_dozer': (arm_c_dozer, (9, 18), NAVY),
    'arm_robot': (arm_robot, (8, 20), NAVY),
    'arm_bear': (arm_bear, (6, 12), BROWN),
    'arm_su_wolf': (arm_su_wolf, (12, 28), NAVY),
    'arm_su_crab': (arm_su_crab, (30, 24), NAVY),
    'arm_su_kangaroo': (arm_su_kangaroo, (10, 40), NAVY),
}
