"""c11 `poster` 샘플: 구성주의 · 선전 포스터 결 (빨강 · 검정 · 크림 · 황토, 망점, 낮은 각 대각선 구도).

- arm_t_howitzer  : 곡사포 (포탑) — 바퀴살 빨강 · 크림 방패 · 검정 포신이 오른쪽 위로 솟음, 포구 불꽃 쐐기
- arm_a_bomber    : 폭격기 (하늘) — 아래에서 올려다본 네 발 폭격기, 크림 몸 · 빨강 날개 끝 · 떨어지는 폭탄
- arm_s_megaphone : 확성기 (소리) — Rodchenko 풍 확성기, 입 앞으로 퍼지는 소리 호 (검정 · 크림)

좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
뒤 판 배치 (빨간 원 · 빛살 · 막대) 는 rig.POSTER_NOTE 로 후처리 (style_poster_post) 에 넘긴다.
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
import rig
from rig import toon, glow, box, cyl, prism, hull, limb, torus, loft, _link, NAVY


def V(*a):
    return Vector(a)


def flat(name, ink):
    st = rig.STYLE
    if st is not None and hasattr(st, 'flat'):
        return st.flat(name, ink)
    return glow(name, {'red': '#cf2a1e', 'black': '#17130f', 'cream': '#ece1c6', 'ochre': '#c99332'}[ink])


def note(s, light=None, tilt=0.0):
    """뒤 판 명령 (style_poster_post 문법) · 카메라 공간 빛 · WEAPONS 의 tilt (기준점 찍기용)."""
    rig.POSTER_NOTE = s
    rig.POSTER_LIGHT = light
    rig.POSTER_TILT = tilt


def anchor(name, p):
    """기준점: 점 하나짜리 메시 (style_poster.after_build 가 자리만 적고 지움)."""
    bm = bmesh.new()
    bm.verts.new(p)
    return _link(bm, 'anchor_' + name, None, outline=False)


def bez(p0, p1, p2, k=8):
    p0, p1, p2 = V(*p0), V(*p1), V(*p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (i / k for i in range(k + 1))]


def tube(pts, radii, mat, n=10, sq=(1.0, 1.0), name='tube', smooth=True, cap=True, up=None, **kw):
    P = [Vector(p) for p in pts]
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    if up is None:
        up = Vector((0, 1, 0)) if abs(T[0].y) < 0.9 else Vector((1, 0, 0))
    up = Vector(up)
    U = (up - T[0] * up.dot(T[0])).normalized()
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(P):
        if i:
            U = (U - T[i] * U.dot(T[i])).normalized()
        W = T[i].cross(U).normalized()
        r = max(radii[i], 0.003)
        rings.append([bm.verts.new(p + U * math.cos(a) * r * sq[0] + W * math.sin(a) * r * sq[1])
                      for a in (math.pi / n + 2 * math.pi * k / n for k in range(n))])
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=smooth, sharp_angle=80, **kw)


def snap():
    return {o.name for o in bpy.context.scene.objects}


def turn(before, pivot, rot):
    R = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    M = Matrix.Translation(V(*pivot)) @ R @ Matrix.Translation(-V(*pivot))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def annulus(c, axis, r0, r1, a0, a1, mat, depth=0.02, n=24, name='arc', up=(0, 0, 1)):
    """고리 조각 (소리 호 · 바퀴 테): 축 axis 에 수직인 평면, 각 a0..a1 (도, up 쪽이 0)."""
    ax = V(*axis).normalized()
    u = V(*up); u = (u - ax * u.dot(ax)).normalized()
    w = ax.cross(u).normalized()
    C = V(*c)
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        d = u * math.cos(a) + w * math.sin(a)
        rows.append([bm.verts.new(C + d * r + ax * z) for r, z in ((r0, -depth / 2), (r1, -depth / 2),
                                                                     (r1, depth / 2), (r0, depth / 2))])
    for A, B in zip(rows, rows[1:]):
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=False)


def star(c, axis, r_out, r_in, k, mat, rot0=0.0, depth=0.02, name='star', up=(0, 0, 1), jag=None):
    """납작한 별 쐐기 (포구 불꽃): 축에 수직 평면."""
    ax = V(*axis).normalized()
    u = V(*up); u = (u - ax * u.dot(ax)).normalized()
    w = ax.cross(u).normalized()
    C = V(*c)
    pts = []
    for i in range(2 * k):
        a = math.radians(rot0) + math.pi * i / k
        r = r_out * (jag[i // 2 % len(jag)] if jag else 1.0) if i % 2 == 0 else r_in
        pts.append(C + (u * math.cos(a) + w * math.sin(a)) * r)
    bm = bmesh.new()
    f = [bm.verts.new(p - ax * depth / 2) for p in pts]
    b = [bm.verts.new(p + ax * depth / 2) for p in pts]
    cf = bm.verts.new(C - ax * depth / 2); cb = bm.verts.new(C + ax * depth / 2)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((cf, f[j], f[i])); bm.faces.new((cb, b[i], b[j]))
        bm.faces.new((f[i], f[j], b[j], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=False)


# ===================================================================== 곡사포
def _wheel(y, mat_tyre, mat_spoke, mat_hub, r=0.42, c=(0.0, 0.42)):
    x0, z0 = c
    s = 1 if y > 0 else -1
    torus(r - 0.05, 0.07, (x0, y, z0), rot=(90, 0, 0), mat=mat_tyre, n=28, m=8, name='tyre')
    torus(r - 0.13, 0.03, (x0, y, z0), rot=(90, 0, 0), mat=mat_hub, n=28, m=6, name='rim')
    for i in range(10):
        a = math.radians(i * 36 + 9)
        p1 = V(x0 + math.cos(a) * 0.08, y, z0 + math.sin(a) * 0.08)
        p2 = V(x0 + math.cos(a) * (r - 0.13), y, z0 + math.sin(a) * (r - 0.13))
        limb(tuple(p1), tuple(p2), 0.032, 0.022, mat_spoke, n=5, name='spoke', sq=(1.0, 0.6))
    cyl(0.1, 0.12, (x0, y, z0), axis='Y', mat=mat_hub, n=12, smooth=False)
    cyl(0.05, 0.04, (x0, y - 0.07 * s, z0), axis='Y', mat=mat_tyre, n=8, smooth=False)


def arm_t_howitzer():
    if BOARD:
        note('', light=(0.35, 0.9, 0.8))
    else:
        note('fan:cream:@mz,0.3,8:@br>mz|-50,0,50;disc:red:@bm,0.41;'
             'lines:black:@tr,0.0,0.032,0.022,0.30,0.20:@tr>wh|0;shadow=0.022,0.03',
             light=(0.35, 0.9, 0.8))
    anchor('sh', (-0.1, 0, 0.95))
    anchor('tr', (-1.2, 0, 0.1))
    anchor('wh', (0.0, 0, 0.42))
    steel = toon('steel', '#17130f', ink='black', spec=0.6)
    iron = toon('iron', '#17130f', ink='black')
    shield = toon('shield', '#ece1c6', ink='cream', ht=0.46)
    redm = toon('red', '#cf2a1e', ink='red', ht=0.36, dark=0.08)
    ochre = toon('ochre', '#c99332', ink='ochre')
    fire_o = flat('fire_o', 'ochre')
    fire_c = flat('fire_c', 'cream')
    # 바퀴 둘 (먼 바퀴 먼저)
    _wheel(0.5, iron, redm, ochre)
    _wheel(-0.5, iron, redm, ochre)
    cyl(0.05, 1.0, (0.0, 0, 0.42), axis='Y', mat=iron, n=8)
    # 갈래 다리 (뒤로 벌어져 땅에 닿음)
    for s in (-1, 1):
        limb((0.0, 0.16 * s, 0.5), (-1.25, 0.55 * s, 0.04), 0.08, 0.06, iron, n=6, name='trail')
        box((0.2, 0.22, 0.06), (-1.3, 0.56 * s, 0.03), rot=(0, 0, 18 * s), mat=redm, bevel=0.01)
    # 받침 (요람 받침 덩이)
    hull([(-0.3, -0.18, 0.5), (0.25, -0.18, 0.5), (-0.3, 0.18, 0.5), (0.25, 0.18, 0.5),
          (-0.15, -0.14, 0.85), (0.15, -0.14, 0.85), (-0.15, 0.14, 0.85), (0.15, 0.14, 0.85)], iron)
    # 방패: 앞으로 기운 크림 판 (가운데 포 구멍 자리) + 빨강 사선 띠
    before = snap()
    prism([(-0.72, -0.1), (0.72, -0.1), (0.76, 0.78), (0.22, 0.92), (-0.22, 0.92), (-0.76, 0.78)], 0.04, shield,
          plane='XY', bevel=0.008)
    prism([(-0.76, 0.76), (0.76, 0.76), (0.76, 0.81), (-0.76, 0.81)], 0.055, iron, plane='XY', y=0.01,
          bevel=0.004)
    prism([(-0.74, 0.1), (-0.74, 0.3), (0.74, 0.62), (0.74, 0.42)], 0.045, redm, plane='XY', y=0.014, bevel=0)
    # 방패 = XY 판을 세워 X 를 바라보게
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))       # 판이 XZ (두께 Y)
            ob.data.transform(Matrix.Rotation(math.radians(90), 4, 'Z'))       # 두께가 X 로
            ob.data.transform(Matrix.Rotation(math.radians(-14), 4, 'Y'))
            ob.data.transform(Matrix.Translation(V(0.32, 0, 0.36)))
    # 포신: 요람 축 (0.0, 0, 0.78) 기준 32도 들어 올림
    before = snap()
    cyl(0.13, 0.9, (0.1, 0, 0.0), axis='X', mat=iron, n=12, smooth=False)          # 요람
    cyl(0.062, 0.95, (0.15, 0, 0.17), axis='X', mat=ochre, n=10)                   # 복좌기 (황토 쇠)
    cyl(0.07, 0.12, (0.62, 0, 0.17), axis='X', mat=iron, n=10, smooth=False)
    box((0.32, 0.26, 0.26), (-0.42, 0, 0.0), mat=steel, bevel=0.02)                 # 포미
    box((0.08, 0.28, 0.08), (-0.6, 0, -0.05), mat=redm, bevel=0.01)
    cyl(0.12, 1.6, (1.1, 0, 0.0), axis='X', r2=0.095, mat=steel, n=14)           # 포신
    cyl(0.1, 0.06, (0.95, 0, 0.0), axis='X', mat=iron, n=14, smooth=False)
    box((0.28, 0.3, 0.21), (1.98, 0, 0.0), mat=iron, bevel=0.02)                  # 포구 제퇴기
    for x in (1.9, 2.04):
        box((0.035, 0.32, 0.23), (x, 0, 0.0), mat=steel, bevel=0.005)
    # 포구 불꽃: 크림 안 별 + 황토 바깥 별 (포 축에 수직)
    star((2.2, 0, 0.0), (1, 0, 0), 0.7, 0.22, 7, fire_o, rot0=10, jag=(1.0, 0.7, 0.9, 0.62, 0.85, 0.75, 0.95))
    star((2.22, 0, 0.0), (1, 0, 0), 0.4, 0.13, 7, fire_c, rot0=35, jag=(1.0, 0.75, 0.9))
    cyl(0.18, 0.42, (2.34, 0, 0.0), axis='X', r2=0.02, mat=fire_c, n=10, smooth=False)
    anchor('mz', (2.22, 0, 0.0))
    anchor('br', (-0.4, 0, 0.0))
    anchor('bm', (0.25, 0, -0.45))
    turn(before, (0, 0, 0), (0, -38, 0))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Matrix.Translation(V(0.0, 0, 0.86)))


# ===================================================================== 폭격기
def arm_a_bomber():
    # 탐조등 빛줄기 둘 (아래 두 구석에서 비행기로) 뒤에 빨간 원: 잡힌 폭격기
    if BOARD:
        note('', light=(-0.3, 0.55, 0.95), tilt=18)
    else:
        note('poly:ochre:-0.52,0.62,-0.40,0.66,@c;poly:ochre:0.44,0.66,0.56,0.6,@c;'
             'disc:red:@c,0.37;shadow=0.02,0.035',
             light=(-0.3, 0.55, 0.95), tilt=18)
    anchor('c', (0.1, 0, 0.0))
    skin = toon('skin', '#ece1c6', ink='cream', ht=0.44)
    skin2 = toon('skin2', '#ece1c6', ink='cream', ht=0.5, dark=0.2)
    iron = toon('iron', '#17130f', ink='black', spec=0.5)
    redm = toon('red', '#cf2a1e', ink='red', ht=0.34, dark=0.07)
    glass = toon('glass', '#17130f', ink='black', spec=1.0)
    ochre = toon('ochre', '#c99332', ink='ochre')
    # 동체
    loft([((-1.55, 0, 0.18), 0.03, 0.05), ((-1.2, 0, 0.12), 0.1, 0.13), ((-0.6, 0, 0.04), 0.19, 0.22),
          ((0.3, 0, 0.0), 0.22, 0.25), ((0.95, 0, -0.01), 0.2, 0.22), ((1.28, 0, -0.03), 0.13, 0.15),
          ((1.4, 0, -0.04), 0.04, 0.05)], skin, n=12, smooth=True)
    loft([((1.08, 0, -0.03), 0.17, 0.19), ((1.38, 0, -0.04), 0.07, 0.08), ((1.43, 0, -0.04), 0.02, 0.02)], glass,
         n=12, smooth=True)                                     # 유리 코
    loft([((0.6, 0, 0.17), 0.08, 0.05), ((0.82, 0, 0.21), 0.1, 0.07), ((1.0, 0, 0.16), 0.06, 0.04)], glass, n=8,
         smooth=True)                                           # 조종석
    # 빨강 띠 (동체 둘레)
    loft([((-0.75, 0, 0.055), 0.183, 0.213), ((-0.55, 0, 0.04), 0.198, 0.228)], redm, n=12, smooth=True)
    # 주 날개 (테이퍼, 위쪽 꺾임) + 빨강 날개 끝
    for s in (-1, 1):
        prism([(0.38, 0.0), (0.18, 2.1 * s), (-0.08, 2.1 * s), (-0.3, 0.0)], 0.07, skin, plane='XY', y=-0.03,
              bevel=0.012, name='wing')
        prism([(0.2, 1.88 * s), (0.18, 2.1 * s), (-0.08, 2.1 * s), (-0.1, 1.88 * s)], 0.09, redm, plane='XY',
              y=-0.03, bevel=0.01, name='tip')
        # 엔진 둘씩: 검정 덮개 + 황토 스피너 + 세 날
        for yy in (0.62, 1.22):
            y = yy * s
            xf = 0.38 - 0.2 * yy / 2.1 + 0.02
            loft([((-0.2, y, -0.06), 0.07, 0.07), ((xf - 0.05, y, -0.05), 0.12, 0.12),
                  ((xf + 0.2, y, -0.04), 0.13, 0.13)], iron, n=10, smooth=True)
            cyl(0.07, 0.14, (xf + 0.3, y, -0.04), axis='X', r2=0.015, mat=ochre, n=10)
            for k in range(3):
                a = math.radians(20 + 120 * k)
                box((0.02, 0.07, 0.36), (xf + 0.25, y - math.sin(a) * 0.17, -0.04 + math.cos(a) * 0.17),
                    rot=(math.degrees(a), 0, 0), mat=iron, bevel=0.004)
    # 꼬리: 수평 꼬리날개 + 쌍 수직 꼬리 (빨강)
    prism([(-1.15, 0), (-1.3, -0.72), (-1.5, -0.72), (-1.48, 0), (-1.5, 0.72), (-1.3, 0.72)], 0.05, skin2,
          plane='XY', y=0.15, bevel=0.01)
    for s in (-1, 1):
        prism([(-1.5, 0.1), (-1.28, 0.1), (-1.36, 0.52), (-1.52, 0.55)], 0.04, redm, plane='XZ',
              y=0.72 * s, bevel=0.008)
        prism([(-1.5, 0.2), (-1.28, 0.2), (-1.36, -0.18), (-1.52, -0.2)], 0.04, redm, plane='XZ',
              y=0.72 * s, bevel=0.008)
    # 폭탄창 + 떨어지는 폭탄 셋 (검정, 크림 꼬리날개)
    box((0.7, 0.18, 0.04), (0.2, 0, -0.25), mat=iron, bevel=0.01)
    for i, (x, z) in enumerate(() if BOARD else ((0.15, -0.55), (-0.15, -0.95), (-0.45, -1.38))):
        loft([((x - 0.2, 0, z), 0.02, 0.02), ((x - 0.1, 0, z), 0.075, 0.075), ((x + 0.14, 0, z), 0.075, 0.075),
              ((x + 0.24, 0, z), 0.03, 0.03)], iron, n=10, smooth=True, name='bomb')
        for a in (0, 90):
            box((0.1, 0.012, 0.17), (x - 0.22, 0, z), rot=(a, 0, 0), mat=skin2, bevel=0)


# ===================================================================== 확성기
def arm_s_megaphone():
    # Rodchenko 풍: 입에서 뻗는 크림 외침 쐐기 + 그 안 글자 막대, 뒤에 빨간 원
    if BOARD:
        note('', light=(-0.2, 0.9, 0.75), tilt=24)
    else:
        note('disc:red:@md,0.37;fan:cream:@mo,0.6,17:@bk>mo|0;'
             'lines:black:@mo,0.2,0.032,0.026,0.30,0.22,0.26:@bk>mo|0;shadow=0.024,0.03',
             light=(-0.2, 0.9, 0.75), tilt=24)
    anchor('mo', (1.0, 0, 0))
    anchor('bk', (-0.5, 0, 0))
    anchor('md', (0.3, 0, -0.12))
    skin = toon('skin', '#ece1c6', ink='cream', ht=0.46)
    iron = toon('iron', '#17130f', ink='black', spec=0.5)
    inner = toon('inner', '#17130f', ink='black')
    redm = toon('red', '#cf2a1e', ink='red', ht=0.36, dark=0.08)
    ochre = toon('ochre', '#c99332', ink='ochre')
    arc_b = flat('arc_b', 'black')
    arc_c = flat('arc_c', 'cream')
    # 나팔: 뒤 좁고 앞 넓게 (조금 벌어지는 곡선)
    secs = []
    for i in range(9):
        t = i / 8
        x = -0.35 + 1.35 * t
        r = 0.13 + 0.34 * t ** 1.6
        secs.append(((x, 0, 0), r, r))
    loft(secs, skin, n=24, smooth=True, cap=False)
    loft([((x - 0.004, 0, 0), r * 0.94, r * 0.94) for (x, _, _), r, _ in secs[3:]], inner, n=24, smooth=True,
         cap=True, name='inside')
    loft([((0.86, 0, 0), 0.452, 0.452), ((1.02, 0, 0), 0.5, 0.5)], redm, n=24, smooth=True, cap=False,
         name='lip')                                                    # 입 빨강 테
    torus(0.5, 0.025, (1.02, 0, 0), rot=(0, 90, 0), mat=ochre, n=32, m=6, name='rim')
    loft([((0.05, 0, 0), 0.19, 0.19), ((0.15, 0, 0), 0.215, 0.215)], redm, n=24, smooth=True, cap=False,
         name='band')
    # 뒤 구동부 (검정 통 + 황토 마개)
    cyl(0.2, 0.36, (-0.48, 0, 0), axis='X', mat=iron, n=20, bevel=0.02)
    cyl(0.17, 0.06, (-0.68, 0, 0), axis='X', mat=ochre, n=20, smooth=False)
    for i in range(3):
        cyl(0.205, 0.025, (-0.58 + i * 0.1, 0, 0), axis='X', mat=redm if i == 1 else iron, n=20, smooth=False)
    # 손잡이 (권총 손잡이) + 방아쇠 + 위 손잡이 고리
    prism([(-0.5, -0.12), (-0.28, -0.12), (-0.36, -0.62), (-0.6, -0.62)], 0.13, iron, bevel=0.025)
    prism([(-0.28, -0.18), (-0.18, -0.2), (-0.22, -0.34), (-0.3, -0.32)], 0.05, redm, bevel=0.01)
    tube(bez((-0.6, 0, 0.18), (-0.36, 0, 0.42), (-0.06, 0, 0.18), 8), [0.032] * 9, iron, n=8, name='handle')


# ===================================================================== 4차 (12-05): 딱 맞는 무기 넷 + 판 컷
# 카드 컷 = 뒤 판 (무기마다 다른 구성주의 도형, 빨간 원 + 빛살 같이 쓰지 않음)
# 판 컷 (C11_CUT=board) = 대상만 + 크림 판 어긋남 (style_poster_post), 꾸밈은 작게
# 뒤 판 좌표: 렌더 긴 변 = 1, 원점 = 물건 가운데, y 아래 (style_poster_post 문법)
import os
from rig import chunk, rock
BOARD = os.environ.get('C11_CUT') == 'board'


def dome(c, R, H, mats, n=16, rings=6, scallop=0.05, inner=None, name='dome'):
    """낙하산 갓: 위가 볼록한 반구 (가장자리 살짝 물결) + 안쪽 껍질 inner."""
    C = V(*c)
    bm = bmesh.new()
    rows = []
    m = n * 2
    for i in range(rings + 1):
        t = i / rings                       # 0 = 꼭대기, 1 = 가장자리
        ph = max(t, 0.02) * math.pi / 2
        row = []
        for k in range(m):
            a = 2 * math.pi * k / m
            sc = 1.0 - scallop * (k % 2) * t ** 2
            r = math.sin(ph) * R * sc
            row.append(bm.verts.new(C + V(math.cos(a) * r, math.sin(a) * r, math.cos(ph) * H)))
        rows.append(row)
    for A, B in zip(rows, rows[1:]):
        for k in range(m):
            j = (k + 1) % m
            bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(rows[0])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _link(bm, name, mats[0], smooth=True)
    if inner is not None:
        loft([((C.x, C.y, C.z + math.cos(t * math.pi / 2) * H * 0.96), math.sin(t * math.pi / 2) * R * 0.96,
               math.sin(t * math.pi / 2) * R * 0.96) for t in (0.08, 0.3, 0.55, 0.8, 1.0)],
             inner, n=n, axis='Z', smooth=True, cap=False, name='dome_in')


def line3(p0, p1, r, mat, name='cord'):
    return limb(tuple(p0), tuple(p1), r, r, mat, n=4, name=name)


def puff(c, r, mat, n=12, rings=7, sq=(1.0, 1.0, 1.0)):
    """둥근 연기 덩이."""
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r * sq[2]), math.sin(t) * r * sq[0], math.sin(t) * r * sq[1]))
    return loft(secs, mat, n=n, axis='Z', smooth=True, name='puff')


# ===================================================================== 화염방사기
def arm_flamer():
    """방독면 병사 (외투 · 철모 · 등 연료통) 를 아래에서 올려다봄, 화염 막대가 오른쪽 위로.
    불 = 곧은 쐐기: 카드 컷은 빨강 / 검정 반반 (위 빨강, 아래 검정), 판 컷은 빨강 + 크림 속."""
    d = V(math.cos(math.radians(38)), 0, math.sin(math.radians(38)))
    nrm = V(-d.z, 0, d.x)
    S = V(0.08, -0.24, 1.08)
    E = S + d * 1.3
    if BOARD:
        note('', light=(-0.4, 0.85, 0.75))
    else:
        # 불 뒤 크림 판 (기운 네모) + 그 아래 가장자리 검정 막대 + 발밑 빨강 삼각 + 글자 막대
        note('bar:cream:-0.02,-0.47,0.54,0.58,-10;bar:black:0.081,0.101,0.54,0.032,-10;'
             'poly:red:-0.5,0.5,0.05,0.5,-0.5,-0.06;'
             'lines:black:0.16,0.2,0.0,0.026,0.018,0.34,0.22,0.28:-10;shadow=0.02,0.026',
             light=(-0.4, 0.85, 0.75))
    cloth = toon('cloth', '#c99332', ink='ochre', ht=0.46, dark=0.1)
    blk = toon('blk', '#17130f', ink='black', hi0=0.7, hmax=0.42)
    steel = toon('steel', '#17130f', ink='black', spec=0.6, hi0=0.6, hmax=0.5)
    mask = toon('mask', '#ece1c6', ink='cream', ht=0.5, dark=0.18)
    tank = toon('tank', '#cf2a1e', ink='red', ht=0.38, dark=0.08, spec=0.5)
    ochre = toon('ochre', '#c99332', ink='ochre', spec=0.5)
    sm = dict(smooth=True)
    # 장화 신은 다리 (외투 밑에서), 앞다리 앞으로 디딤
    limb((0.16, -0.12, 0.6), (0.4, -0.15, 0.36), 0.12, 0.1, blk, n=8, **sm)
    limb((0.4, -0.15, 0.36), (0.48, -0.16, 0.1), 0.1, 0.09, blk, n=8, **sm)
    chunk((0.56, -0.16, 0.06), (0.34, 0.17, 0.13), blk, top=(0.75, 0.9))
    limb((-0.1, 0.12, 0.6), (-0.3, 0.14, 0.36), 0.12, 0.1, blk, n=8, **sm)
    limb((-0.3, 0.14, 0.36), (-0.5, 0.15, 0.1), 0.1, 0.09, blk, n=8, **sm)
    chunk((-0.46, 0.15, 0.06), (0.34, 0.17, 0.13), blk, top=(0.75, 0.9), rot=(0, -8, 0))
    # 외투 (황토): 무릎까지 벌어진 자락 -> 허리 -> 넓은 가슴 · 어깨, 앞으로 기욺
    loft([((0.0, 0, 0.5), 0.36, 0.34), ((0.02, 0, 0.75), 0.28, 0.3), ((0.06, 0, 1.0), 0.23, 0.29),
          ((0.12, 0, 1.28), 0.26, 0.36), ((0.17, 0, 1.5), 0.22, 0.38), ((0.19, 0, 1.58), 0.11, 0.14)],
         cloth, n=16, axis='Z', smooth=True)
    loft([((0.06, 0, 0.98), 0.24, 0.3), ((0.065, 0, 1.06), 0.245, 0.305)], blk, n=16, axis='Z', smooth=True)
    box((0.04, 0.03, 0.5), (0.3, -0.12, 0.78), rot=(0, 6, 0), mat=blk, bevel=0)               # 자락 앞 틈
    # 등 연료통 둘 (빨강, 검정 띠)
    for y in (-0.15, 0.15):
        loft([((-0.3, y, 0.78), 0.03, 0.03), ((-0.3, y, 0.82), 0.13, 0.13), ((-0.3, y, 1.48), 0.14, 0.14),
              ((-0.3, y, 1.58), 0.07, 0.07), ((-0.3, y, 1.61), 0.02, 0.02)], tank, n=14, axis='Z', smooth=True)
        for z in (0.96, 1.34):
            loft([((-0.3, y, z), 0.147, 0.147), ((-0.3, y, z + 0.05), 0.147, 0.147)], blk, n=14, axis='Z',
                 smooth=True)
    # 머리: 둥근 철모 (검정, 넓은 챙) + 크림 방독면 (검정 둥근 눈, 검정 정화통)
    loft([((0.22, 0, 1.8), 0.3, 0.28), ((0.22, 0, 1.84), 0.27, 0.25), ((0.22, 0, 1.95), 0.22, 0.21),
          ((0.22, 0, 2.03), 0.14, 0.13), ((0.22, 0, 2.07), 0.03, 0.03)], steel, n=16, axis='Z', smooth=True)
    chunk((0.29, 0, 1.69), (0.26, 0.3, 0.27), mask, top=(0.85, 0.9), bot=(0.7, 0.75), shift=(0.02, 0))
    for y in (-0.085, 0.085):
        cyl(0.06, 0.05, (0.42, y, 1.73), axis='X', mat=steel, n=12, smooth=False)
        torus(0.06, 0.014, (0.43, y, 1.73), rot=(0, 90, 0), mat=ochre, n=12, m=4)
    cyl(0.065, 0.16, (0.45, 0, 1.56), axis='X', r2=0.075, rot=(0, 25, 0), mat=blk, n=10, smooth=False)
    tube(bez((0.48, 0, 1.5), (0.5, -0.25, 1.3), (0.25, -0.3, 1.24), 6), [0.028] * 7, blk, n=6, name='hose')
    # 화염 막대: 검정 관 + 황토 손잡이 · 끝 + 연료 호스 (통 -> 막대 뒤)
    limb(tuple(S), tuple(E), 0.05, 0.045, steel, n=8, smooth=True)
    limb(tuple(S + d * 0.08), tuple(S + d * 0.3), 0.07, 0.07, ochre, n=8, smooth=True)
    limb(tuple(E - d * 0.2), tuple(E), 0.065, 0.075, ochre, n=8, smooth=True)
    limb(tuple(S + d * 0.16), tuple(S + d * 0.16 - nrm * 0.17), 0.032, 0.032, blk, n=6)
    tube(bez((-0.3, 0, 0.78), (-0.1, -0.35, 0.62), tuple(S), 8), [0.04] * 9, blk, n=6, name='fuel')
    # 팔 (외투 소매) + 검정 장갑
    H1, H2 = S + d * 0.74, S + d * 0.18
    limb((0.2, -0.33, 1.48), (0.46, -0.36, 1.24), 0.11, 0.09, cloth, n=8, **sm)
    limb((0.46, -0.36, 1.24), tuple(H1 + V(-0.05, -0.02, -0.03)), 0.09, 0.075, cloth, n=8, **sm)
    chunk(tuple(H1), (0.15, 0.15, 0.15), blk)
    limb((0.1, 0.32, 1.48), (0.12, 0.14, 1.12), 0.11, 0.09, cloth, n=8, **sm)
    limb((0.12, 0.14, 1.12), tuple(H2 + V(-0.05, 0.05, -0.02)), 0.09, 0.075, cloth, n=8, **sm)
    chunk(tuple(H2), (0.15, 0.16, 0.15), blk)
    # 불: 곧은 쐐기
    Lf = 1.0 if BOARD else 1.55
    W = 0.34 if BOARD else 0.42
    fr, fk, fc = flat('fire_r', 'red'), flat('fire_k', 'black'), flat('fire_c', 'cream')

    def tri(pts, mat, y):
        prism([(p.x, p.z) for p in pts], 0.02, mat, y=y, bevel=0)
    P0, P1 = E + d * 0.04, E + d * Lf
    tip = P1 + nrm * 0.04
    if BOARD:
        tri([P0 + nrm * 0.05, P1 + nrm * (W + 0.05), P1 - nrm * (W - 0.05), P0 - nrm * 0.05], fr, -0.24)
        tri([P0 + nrm * 0.04, E + d * Lf * 0.75 + nrm * 0.1, E + d * Lf * 0.75 - nrm * 0.06, P0 - nrm * 0.04],
            fc, -0.26)
    else:
        tri([P0 + nrm * 0.05, P1 + nrm * (W + 0.06), tip, P0], fr, -0.24)
        tri([P0, tip, P1 - nrm * (W - 0.06), P0 - nrm * 0.05], fk, -0.24)
    star(tuple(E + d * 0.05 + V(0, -0.27, 0)), (0, 1, 0), 0.17, 0.075, 6, fc, rot0=10, depth=0.01,
         up=(0, 0, 1))


# ===================================================================== 낙하산 폭탄
def _parabomb(c, s, cream, redm, blk, tilt=0.0):
    """하나: 위 갓 (크림, 빨강 꼭지 · 테) + 줄 + 아래 검정 폭탄 (빨강 띠, 크림 날개). c = 갓 가운데."""
    before = snap()
    R, H = 0.62, 0.42
    dome((0, 0, 0), R, H, [cream], n=16, inner=blk)
    loft([((0, 0, H * 0.97), 0.15, 0.15), ((0, 0, H * 1.03), 0.03, 0.03)], redm, n=12, axis='Z', smooth=True)
    loft([((0, 0, 0.0), R * 1.0, R * 1.0), ((0, 0, 0.07), R * 0.985, R * 0.985)], redm, n=32, axis='Z',
         smooth=True, cap=False, name='rim')
    top = V(0, 0, -0.74)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        line3((math.cos(a) * R * 0.97, math.sin(a) * R * 0.97, 0.0), top, 0.01, blk)
    # 폭탄 (꼬리 위, 코 아래)
    loft([((0, 0, -0.74), 0.03, 0.03), ((0, 0, -0.82), 0.1, 0.1), ((0, 0, -1.0), 0.17, 0.17),
          ((0, 0, -1.25), 0.18, 0.18), ((0, 0, -1.42), 0.11, 0.11), ((0, 0, -1.5), 0.02, 0.02)], blk, n=14,
         axis='Z', smooth=True)
    loft([((0, 0, -1.08), 0.183, 0.183), ((0, 0, -1.16), 0.183, 0.183)], redm, n=14, axis='Z', smooth=True)
    for a in (0, 90):
        box((0.34, 0.022, 0.18), (0, 0, -0.83), rot=(0, 0, a), mat=cream, bevel=0)
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Matrix.Translation(V(*c)) @ Matrix.Rotation(math.radians(tilt), 4, 'Y')
                              @ Matrix.Diagonal(V(s, s, s, 1)))


def arm_a_para():
    cream = toon('canopy', '#ece1c6', ink='cream', ht=0.5, dark=0.2)
    redm = toon('red', '#cf2a1e', ink='red', ht=0.36, dark=0.08)
    blk = toon('bomb', '#17130f', ink='black', spec=0.6, hmax=0.5)
    if BOARD:
        note('', light=(-0.4, 0.9, 0.7))
        _parabomb((0, 0, 0), 1.0, cream, redm, blk, tilt=-12)
        return
    # 셋이 왼쪽 위 -> 오른쪽 아래로. 뒤 판: 빨강 사선 띠 (갓 셋을 꿰는) + 검정 가는 막대 + 검정 네모 (원 없음)
    note('bar:red:-0.62,-0.62,1.6,0.2,42;bar:black:-0.72,-0.42,1.5,0.022,42;'
         'bar:black:0.2,-0.5,0.13,0.13,42;shadow=0.024,0.03',
         light=(-0.4, 0.9, 0.7))
    _parabomb((-1.15, 0, 0.95), 0.8, cream, redm, blk, tilt=-14)
    _parabomb((0.0, 0, 0.0), 1.0, cream, redm, blk, tilt=-10)
    _parabomb((1.05, 0, -1.25), 0.68, cream, redm, blk, tilt=-6)


# ===================================================================== 군용 탐조등
def arm_r_flashlight():
    """삼각대 위 큰 탐조등이 오른쪽 위를 비춤: 빨강 통 · 크림 렌즈 · 검정 살. 빛 = 크림 쐐기 하나."""
    if BOARD:
        note('poly:cream:@l1,@f1,@f2,@l2', light=(-0.3, 0.85, 0.85))
    else:
        # 검정 밤하늘 네모 + 그 위를 가르는 크림 빛 쐐기 + 끝의 작은 빨강 원 (과녁) + 아래 황토 땅 띠
        note('bar:black:-0.08,-0.62,0.72,0.86,0;poly:cream:@l1,@f1,@f2,@l2;disc:red:@tg,0.075;'
             'bar:ochre:-0.5,0.47,1.1,0.035,0;shadow=0.022,0.028', light=(-0.3, 0.85, 0.85))
    drum = toon('drum', '#cf2a1e', ink='red', ht=0.38, dark=0.08, spec=0.5)
    blk = toon('blk', '#17130f', ink='black', spec=0.5, hmax=0.45)
    iron = toon('iron', '#17130f', ink='black', hmax=0.4)
    ochre = toon('ochre', '#c99332', ink='ochre', spec=0.4)
    leg = toon('leg', '#c99332', ink='ochre', ht=0.45)
    lens = flat('lens', 'cream')
    # 삼각대: 세 다리 + 가운데 기둥 + 받침
    hub = V(0, 0, 0.95)
    for a in (200, 320, 80):
        r = math.radians(a)
        foot = V(math.cos(r) * 0.72, math.sin(r) * 0.72, 0.0)
        limb(tuple(hub), tuple(foot), 0.06, 0.045, leg, n=6)
        chunk(tuple(foot + V(0, 0, 0.03)), (0.13, 0.13, 0.07), iron)
    cyl(0.075, 0.5, (0, 0, 1.15), mat=blk, n=10)
    cyl(0.18, 0.06, (0, 0, 1.38), mat=ochre, n=16)
    # 멍에 (U 자 받침)
    for y in (-0.47, 0.47):
        prism([(-0.1, 1.38), (0.1, 1.38), (0.07, 1.86), (-0.07, 1.86)], 0.07, blk, y=y, bevel=0.01)
    box((0.2, 1.0, 0.08), (0, 0, 1.42), mat=blk, bevel=0.01)
    # 통: 피벗 (0,0,1.82) 에서 위로 34도
    before = snap()
    loft([((-0.62, 0, 0), 0.1, 0.1), ((-0.58, 0, 0), 0.3, 0.3), ((-0.45, 0, 0), 0.4, 0.4),
          ((0.45, 0, 0), 0.42, 0.42), ((0.52, 0, 0), 0.44, 0.44)], drum, n=24, smooth=True)
    for x in (-0.3, 0.05):
        loft([((x, 0, 0), 0.43, 0.43), ((x + 0.06, 0, 0), 0.43, 0.43)], blk, n=24, smooth=True)
    loft([((0.5, 0, 0), 0.47, 0.47), ((0.62, 0, 0), 0.47, 0.47)], blk, n=24, smooth=True)     # 앞 테
    cyl(0.4, 0.02, (0.6, 0, 0), axis='X', mat=lens, n=24, smooth=False)
    for z in (-0.24, -0.08, 0.08, 0.24):                                                       # 앞 살
        box((0.03, 0.8, 0.025), (0.625, 0, z), mat=iron, bevel=0)
    box((0.03, 0.025, 0.8), (0.625, 0, 0), mat=iron, bevel=0)
    cyl(0.06, 1.04, (0, 0, 0), axis='Y', mat=ochre, n=10)                                     # 축
    box((0.5, 0.08, 0.12), (-0.15, 0, 0.46), mat=blk, bevel=0.01)                              # 손잡이
    for x in (-0.36, 0.06):
        box((0.06, 0.06, 0.1), (x, 0, 0.4), mat=blk, bevel=0)
    cyl(0.06, 0.18, (-0.25, 0, 0.5), mat=blk, n=8)                                            # 굴뚝 (통풍)
    cyl(0.1, 0.04, (-0.25, 0, 0.6), mat=blk, n=10)
    far = 1.55 if BOARD else 2.45
    anchor('l1', (0.62, 0, 0.36)); anchor('l2', (0.62, 0, -0.36))
    anchor('f1', (far, 0, 0.36 + far * 0.2)); anchor('f2', (far, 0, -0.36 - far * 0.2))
    anchor('tg', (2.3, 0, 0))
    turn(before, (0, 0, 0), (0, -34, 0))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Matrix.Translation(V(0.0, 0, 1.82)))


# ===================================================================== 증기 기관차
def arm_train():
    """아래에서 올려다본 3/4 앞 기관차: 검정 보일러 · 빨강 별판 · 크림 전조등 · 빨강 바퀴 · 크림 연기."""
    if BOARD:
        note('', light=(-0.45, 0.9, 0.7))
    else:
        # 뒤에서 퍼지는 빨강 · 검정 쐐기 번갈아 (원 없음) + 아래 크림 레일 띠
        note('fan:red:@fo,0.66,7:@fo>up|-64,-22,20,62;fan:black:@fo,0.66,7:@fo>up|-43,-1,41,83,-85;'
             'bar:cream:-0.55,0.4,1.1,0.03,0;shadow=0.024,0.03', light=(-0.45, 0.9, 0.7))
    boiler = toon('boiler', '#17130f', ink='black', spec=0.6, hi0=0.55, hmax=0.55)
    iron = toon('iron', '#17130f', ink='black', hmax=0.45)
    redm = toon('red', '#cf2a1e', ink='red', ht=0.38, dark=0.08, spec=0.4)
    ochre = toon('ochre', '#c99332', ink='ochre', spec=0.5)
    cream = toon('cream', '#ece1c6', ink='cream', ht=0.5, dark=0.2)
    lamp = flat('lamp', 'cream')
    # 보일러 (앞 = +X) + 연기실 앞판
    cyl(0.42, 2.0, (-0.1, 0, 0.95), axis='X', mat=boiler, n=24)
    for x in (-0.55, 0.15):
        cyl(0.435, 0.06, (x, 0, 0.95), axis='X', mat=ochre, n=24)
    cyl(0.45, 0.12, (0.94, 0, 0.95), axis='X', mat=iron, n=24)
    cyl(0.4, 0.04, (1.02, 0, 0.95), axis='X', mat=boiler, n=24)
    star((1.05, 0, 0.95), (1, 0, 0), 0.34, 0.135, 5, redm, rot0=0, depth=0.04, up=(0, 0, 1))
    torus(0.37, 0.03, (1.045, 0, 0.95), rot=(0, 90, 0), mat=cream, n=24, m=4)
    # 굴뚝 · 증기돔 · 전조등
    loft([((0.7, 0, 1.3), 0.15, 0.15), ((0.7, 0, 1.6), 0.13, 0.13), ((0.7, 0, 1.72), 0.2, 0.2),
          ((0.7, 0, 1.78), 0.2, 0.2)], iron, n=14, axis='Z', smooth=True)
    loft([((0.05, 0, 1.3), 0.17, 0.17), ((0.05, 0, 1.48), 0.15, 0.15), ((0.05, 0, 1.56), 0.08, 0.08)], ochre,
         n=14, axis='Z', smooth=True)
    cyl(0.12, 0.18, (1.0, 0, 1.47), axis='X', mat=iron, n=14)
    cyl(0.095, 0.02, (1.1, 0, 1.47), axis='X', mat=lamp, n=14, smooth=False)
    # 운전실 (빨강) + 검정 지붕 + 크림 창
    box((0.75, 1.0, 0.95), (-1.35, 0, 1.15), mat=redm, bevel=0.02)
    box((0.9, 1.1, 0.07), (-1.35, 0, 1.66), mat=iron, bevel=0.01)
    for y in (-0.505, 0.505):
        box((0.3, 0.02, 0.3), (-1.28, y, 1.3), mat=cream, bevel=0)
    box((0.02, 0.24, 0.26), (-0.97, -0.3, 1.32), mat=cream, bevel=0)
    # 발판 · 앞 완충보 (빨강) · 완충기 · 배장기
    box((2.7, 1.1, 0.06), (-0.25, 0, 0.5), mat=iron, bevel=0.005)
    box((0.12, 1.2, 0.22), (1.12, 0, 0.42), mat=redm, bevel=0.01)
    for y in (-0.4, 0.4):
        cyl(0.07, 0.16, (1.25, y, 0.42), axis='X', mat=iron, n=10)
        cyl(0.1, 0.03, (1.34, y, 0.42), axis='X', mat=ochre, n=12)
    hull([(1.15, -0.55, 0.32), (1.15, 0.55, 0.32), (1.45, 0, 0.0), (1.2, -0.45, 0.0), (1.2, 0.45, 0.0),
          (1.15, -0.55, 0.0), (1.15, 0.55, 0.0)], iron)
    # 바퀴: 큰 동륜 셋 (빨강, 검정 테) + 앞 작은 바퀴, 연결봉 (황토)
    for s in (-1, 1):
        y = 0.5 * s
        for x in (-0.75, -0.2, 0.35):
            cyl(0.3, 0.07, (x, y, 0.32), axis='Y', mat=redm, n=20)
            torus(0.29, 0.035, (x, y + 0.01 * s, 0.32), rot=(90, 0, 0), mat=iron, n=20, m=5)
            cyl(0.06, 0.09, (x, y + 0.01 * s, 0.32), axis='Y', mat=ochre, n=8)
        cyl(0.16, 0.06, (0.85, y, 0.18), axis='Y', mat=iron, n=14)
        box((1.2, 0.04, 0.06), (-0.2, y + 0.06 * s, 0.24), mat=ochre, bevel=0.005)
        cyl(0.16, 0.5, (0.72, 0.42 * s, 0.62), axis='X', mat=iron, n=12)          # 실린더
    # 연기: 둥근 크림 덩이가 굴뚝에서 뒤로 (판 컷은 짧게)
    pf = ((0.66, 1.98, 0.17), (0.42, 2.14, 0.23), (0.05, 2.24, 0.28), (-0.42, 2.3, 0.3))
    for (x, z, r) in (pf[:3] if BOARD else pf):
        puff((x, 0.0, z), r, cream, sq=(1.15, 0.9, 0.85))
    anchor('fo', (-0.3, 0, 1.0))
    anchor('up', (-0.3, 0, 3.0))


# ===================================================================== 5차 (12-05): 나머지 무기 전부
# 카드 컷 뒤 판은 무기마다 다른 구성주의 도형 (빨간 원 + 빛살 같이 쓰지 않음). 판 컷은 note('') = 대상만.
def _pm():
    return dict(
        blk=toon('blk', '#17130f', ink='black', spec=0.5, hi0=0.6, hmax=0.45),
        iron=toon('iron', '#17130f', ink='black', hmax=0.4),
        red=toon('red', '#cf2a1e', ink='red', ht=0.38, dark=0.08, spec=0.4),
        ochre=toon('ochre', '#c99332', ink='ochre', spec=0.4),
        wood=toon('wood', '#c99332', ink='ochre', ht=0.46, dark=0.1),
        cream=toon('cream', '#ece1c6', ink='cream', ht=0.5, dark=0.2),
    )


def _xform(before, M):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def _move(before, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0, pivot=(0, 0, 0)):
    R = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    M = (Matrix.Translation(V(*loc)) @ R @ Matrix.Diagonal(V(s, s, s, 1)) @ Matrix.Translation(-V(*pivot)))
    _xform(before, M)


def _boom(c, r, mats, axis=(0, 1, 0), k=7, rot0=0.0, up=(0, 0, 1)):
    """불 터짐: 바깥 빨강 별 + 안 크림 별 (축에 수직 납작)."""
    star(c, axis, r, r * 0.42, k, mats[0], rot0=rot0, depth=0.02, up=up, jag=(1.0, 0.72, 0.9, 0.64, 0.85))
    cc = V(*c) - V(*axis).normalized() * 0.03
    star(tuple(cc), axis, r * 0.55, r * 0.22, k, mats[1], rot0=rot0 + 18, depth=0.02, up=up, jag=(1.0, 0.75, 0.9))


# ------------------------------------------------------------------ 총 셋: 돌격소총 · 대물저격총 · 경기관총
T_RIFLE, T_AMR, T_LMG = 24, 26, 20


def arm_rifle():
    """옆모습 돌격소총: 검정 몸 · 황토 나무 (총몸 덮개 · 개머리) · 굽은 탄창, 빨간 쐐기 위로 비스듬히."""
    if BOARD:
        note('', light=(-0.4, 0.9, 0.7), tilt=T_RIFLE)
    else:
        note('poly:red:@wt,@w1,@w2;lines:black:@w1,0.06,0.03,0.022,0.34,0.24,0.3:@w1>wt|0;'
             'bar:cream:@cb,0.5,0.03,-8;shadow=0.02,0.026', light=(-0.4, 0.9, 0.7), tilt=T_RIFLE)
    m = _pm()
    blk, iron, wood = m['blk'], m['iron'], m['wood']
    box((0.82, 0.16, 0.22), (0.1, 0, 0.0), mat=blk, bevel=0.02)                          # 총몸
    loft([((-0.3, 0, 0.1), 0.075, 0.05), ((0.5, 0, 0.1), 0.075, 0.05)], blk, n=10, smooth=True)
    cyl(0.038, 1.05, (1.02, 0, 0.03), axis='X', mat=iron, n=10)                           # 총열
    loft([((0.52, 0, -0.01), 0.09, 0.09), ((0.98, 0, -0.01), 0.08, 0.08)], wood, n=10, smooth=True)
    loft([((0.55, 0, 0.13), 0.055, 0.045), ((0.95, 0, 0.12), 0.05, 0.04)], wood, n=8, smooth=True)
    prism([(1.26, 0.05), (1.36, 0.05), (1.34, 0.21), (1.3, 0.21)], 0.05, blk, bevel=0.005)  # 가늠쇠
    cyl(0.058, 0.18, (1.58, 0, 0.03), axis='X', mat=blk, n=10)                           # 소염기
    box((0.12, 0.1, 0.07), (0.46, 0, 0.17), mat=blk, bevel=0.01)
    prism([(0.24, -0.1), (0.44, -0.1), (0.5, -0.36), (0.6, -0.66), (0.4, -0.73), (0.31, -0.42)], 0.11, blk,
          bevel=0.02)                                                                      # 굽은 탄창
    prism([(-0.08, -0.08), (0.08, -0.08), (0.0, -0.46), (-0.16, -0.46)], 0.12, blk, bevel=0.02)  # 손잡이
    prism([(0.14, -0.1), (0.18, -0.1), (0.14, -0.22), (0.1, -0.2)], 0.04, m['red'], bevel=0.005)  # 방아쇠
    prism([(-0.28, 0.08), (-0.28, -0.12), (-1.08, -0.34), (-1.12, -0.12), (-1.06, 0.04)], 0.13, wood,
          bevel=0.025)                                                                     # 개머리
    prism([(-1.06, 0.05), (-1.12, -0.12), (-1.08, -0.35), (-1.14, -0.36), (-1.18, 0.04)], 0.14, blk, bevel=0.01)
    if not BOARD:
        _boom((1.74, -0.05, 0.03), 0.2, (flat('fr', 'ochre'), flat('fc', 'cream')), axis=(1, 0, 0))
    anchor('wt', (2.1, 0, 0.25)); anchor('w1', (-1.25, 0, -0.55)); anchor('w2', (-0.2, 0, -1.25))
    anchor('cb', (-0.9, 0, -1.05))


def arm_amr():
    """사람 키만 한 대물저격총: 아주 긴 총열 · 큰 제퇴기 · 크림 조준경 · 양각대, 위압적으로 올려다봄."""
    if BOARD:
        note('', light=(-0.4, 0.9, 0.7), tilt=T_AMR)
    else:
        note('bar:cream:@sb,0.22,1.25,-62;bar:red:@rb,1.45,0.05,-' + str(T_AMR) + ';'
             'lines:black:@lb,0.0,0.03,0.022,0.3,0.22:-' + str(T_AMR) + ';shadow=0.02,0.026',
             light=(-0.4, 0.9, 0.7), tilt=T_AMR)
    m = _pm()
    blk, iron, cream, red = m['blk'], m['iron'], m['cream'], m['red']
    box((1.0, 0.2, 0.3), (0.0, 0, 0.0), mat=blk, bevel=0.025)                            # 총몸
    cyl(0.07, 0.5, (0.72, 0, 0.04), axis='X', mat=blk, n=12)                              # 총열 덮개
    cyl(0.05, 2.0, (1.75, 0, 0.04), axis='X', mat=iron, n=12)                             # 총열
    box((0.32, 0.2, 0.17), (2.86, 0, 0.04), mat=blk, bevel=0.02)                          # 제퇴기
    for x in (2.78, 2.9):
        box((0.04, 0.22, 0.12), (x, 0, 0.04), mat=cream, bevel=0)
    # 조준경 (크림 관, 검정 앞뒤)
    for x in (-0.12, 0.32):
        box((0.08, 0.08, 0.14), (x, 0, 0.2), mat=blk, bevel=0.01)
    loft([((-0.5, 0, 0.32), 0.085, 0.085), ((-0.35, 0, 0.32), 0.06, 0.06), ((0.45, 0, 0.32), 0.06, 0.06),
          ((0.62, 0, 0.32), 0.1, 0.1), ((0.7, 0, 0.32), 0.1, 0.1)], cream, n=14, smooth=True)
    cyl(0.088, 0.03, (0.71, 0, 0.32), axis='X', mat=blk, n=14, smooth=False)
    cyl(0.07, 0.09, (0.1, 0, 0.42), mat=blk, n=10)
    # 탄창 · 손잡이 · 방아쇠
    box((0.22, 0.14, 0.36), (0.22, 0, -0.3), mat=red, bevel=0.02)
    prism([(-0.3, -0.14), (-0.12, -0.14), (-0.2, -0.56), (-0.38, -0.56)], 0.13, blk, bevel=0.02)
    # 뼈대 개머리 (검정 틀 + 빨강 뺨 받침)
    prism([(-0.5, 0.14), (-1.4, 0.06), (-1.42, -0.34), (-1.3, -0.36), (-1.28, -0.12), (-0.5, -0.12)], 0.12, blk,
          bevel=0.02)
    box((0.42, 0.14, 0.09), (-0.95, 0, 0.17), mat=red, bevel=0.015)
    cyl(0.04, 0.3, (-1.15, 0, -0.5), mat=blk, n=8)                                        # 뒤 외다리
    # 양각대 (황토 다리 둘, 벌어져 아래 앞으로)
    for s in (-1, 1):
        limb((1.25, 0.04 * s, -0.02), (1.55, 0.32 * s, -0.75), 0.035, 0.03, m['ochre'], n=6)
        box((0.14, 0.06, 0.04), (1.57, 0.33 * s, -0.77), mat=blk, bevel=0.005)
    anchor('sb', (0.4, 0, 0.9)); anchor('rb', (-1.6, 0, -0.95)); anchor('lb', (1.3, 0, -1.25))


def arm_g_lmg():
    """양각대 경기관총: 구멍 난 총열 덮개 · 위 빨강 탄창 · 운반 손잡이, 길게 뻗은 대각선."""
    if BOARD:
        note('', light=(-0.4, 0.9, 0.7), tilt=T_LMG)
    else:
        note('bar:red:@rb,1.4,0.24,-' + str(T_LMG) + ';bar:ochre:-0.6,0.36,1.2,0.035,0;'
             'lines:black:@lb,0.0,0.03,0.022,0.24,0.32,0.18:-' + str(T_LMG) + ';shadow=0.02,0.026',
             light=(-0.4, 0.9, 0.7), tilt=T_LMG)
    m = _pm()
    blk, iron, red, cream = m['blk'], m['iron'], m['red'], m['cream']
    box((0.95, 0.18, 0.26), (0.0, 0, 0.0), mat=blk, bevel=0.025)
    loft([((0.47, 0, 0.0), 0.1, 0.1), ((1.25, 0, 0.0), 0.1, 0.1)], cream, n=12, smooth=True)   # 총열 덮개
    for i in range(6):
        cyl(0.04, 0.22, (0.6 + i * 0.12, -0.06, 0.0), axis='Y', mat=blk, n=8, smooth=False)     # 구멍
    cyl(0.04, 0.6, (1.55, 0, 0.0), axis='X', mat=iron, n=10)
    cyl(0.06, 0.18, (1.9, 0, 0.0), axis='X', r2=0.075, mat=blk, n=10)                        # 소염기
    # 위 탄창 (굽은 빨강 상자, 위로 서서 앞으로 굽음)
    prism([(-0.12, 0.12), (0.16, 0.12), (0.24, 0.42), (0.36, 0.7), (0.12, 0.74), (0.02, 0.44)], 0.14, red,
          bevel=0.02)
    tube(bez((-0.25, 0, 0.14), (0.0, 0, 0.42), (0.38, 0, 0.14), 6), [0.03] * 7, blk, n=8, name='handle')
    prism([(-0.25, -0.12), (-0.08, -0.12), (-0.16, -0.5), (-0.34, -0.5)], 0.12, blk, bevel=0.02)
    prism([(-0.47, 0.12), (-1.2, 0.02), (-1.22, -0.34), (-0.9, -0.3), (-0.47, -0.13)], 0.13, m['wood'],
          bevel=0.025)
    for s in (-1, 1):
        limb((1.3, 0.05 * s, -0.06), (1.48, 0.36 * s, -0.68), 0.035, 0.03, blk, n=6)
        box((0.12, 0.06, 0.04), (1.5, 0.37 * s, -0.7), mat=red, bevel=0.005)
    anchor('rb', (-1.5, 0, -0.42)); anchor('lb', (1.0, 0, -1.0))


# ------------------------------------------------------------------ 사람 둘: 자폭 병사 · 폭파 공병
def _legs(blk, front, back):
    """장화 신은 두 다리: front/back = (엉덩이, 무릎, 발목) xz, y."""
    for (hip, knee, ank), y in (front, back):
        limb((hip[0], y, hip[1]), (knee[0], y, knee[1]), 0.12, 0.1, blk, n=8, smooth=True)
        limb((knee[0], y, knee[1]), (ank[0], y, ank[1]), 0.1, 0.09, blk, n=8, smooth=True)
        chunk((ank[0] + 0.07, y, ank[1] - 0.04), (0.32, 0.16, 0.12), blk, top=(0.75, 0.9))


def arm_soldier():
    """폭탄을 끌어안고 앞으로 기울어 걷는 병사: 빨강 외투 · 검정 철모 · 크림 폭탄, 도화선 불꽃."""
    if BOARD:
        note('', light=(-0.4, 0.85, 0.75))
    else:
        note('poly:black:-0.62,0.52,0.6,0.52,-0.62,-0.42;bar:cream:-0.5,0.44,1.1,0.03,0;'
             'lines:black:0.28,-0.34,0.0,0.026,0.018,0.3,0.2,0.26:0;shadow=0.02,0.026',
             light=(-0.4, 0.85, 0.75))
    m = _pm()
    blk, red, cream = m['blk'], m['red'], m['cream']
    coat = toon('coat', '#cf2a1e', ink='red', ht=0.42, dark=0.1)
    _legs(blk, (((0.12, 0.62), (0.42, 0.38), (0.5, 0.08)), -0.13), (((-0.08, 0.62), (-0.32, 0.36), (-0.6, 0.12)), 0.13))
    loft([((0.0, 0, 0.48), 0.33, 0.3), ((0.04, 0, 0.8), 0.25, 0.27), ((0.14, 0, 1.08), 0.22, 0.27),
          ((0.26, 0, 1.36), 0.25, 0.34), ((0.34, 0, 1.52), 0.2, 0.34), ((0.37, 0, 1.6), 0.1, 0.12)],
         coat, n=16, axis='Z', smooth=True)
    loft([((0.1, 0, 0.98), 0.23, 0.285), ((0.11, 0, 1.06), 0.235, 0.29)], blk, n=16, axis='Z', smooth=True)
    # 머리: 철모 (넓적한 돔 + 챙) + 크림 얼굴 덩이
    chunk((0.47, 0, 1.7), (0.22, 0.2, 0.24), cream, top=(0.85, 0.9), bot=(0.75, 0.8))
    loft([((0.44, 0, 1.76), 0.27, 0.25), ((0.44, 0, 1.8), 0.25, 0.23), ((0.42, 0, 1.92), 0.2, 0.19),
          ((0.41, 0, 1.99), 0.12, 0.11), ((0.41, 0, 2.02), 0.03, 0.03)], blk, n=16, axis='Z', smooth=True)
    # 폭탄: 가슴 앞 크림 공 + 검정 띠 + 도화선 + 불꽃
    bc = V(0.66, -0.08, 1.18)
    puff(tuple(bc), 0.3, cream, n=16, rings=9)
    loft([((bc.x, bc.y, bc.z - 0.04), 0.302, 0.302), ((bc.x, bc.y, bc.z + 0.04), 0.302, 0.302)], blk, n=16,
         axis='Z', smooth=True)
    cyl(0.07, 0.1, (bc.x, bc.y, bc.z + 0.32), mat=blk, n=10)
    tube(bez((bc.x, bc.y, bc.z + 0.36), (bc.x + 0.05, bc.y, bc.z + 0.52), (bc.x + 0.2, bc.y, bc.z + 0.56), 6),
         [0.018] * 7, blk, n=6, name='fuse')
    star((bc.x + 0.24, bc.y - 0.06, bc.z + 0.58), (0, 1, 0), 0.15, 0.06, 6, flat('spark', 'ochre'), depth=0.01)
    star((bc.x + 0.24, bc.y - 0.08, bc.z + 0.58), (0, 1, 0), 0.08, 0.035, 6, flat('spark2', 'cream'), rot0=20,
         depth=0.01)
    # 팔: 폭탄을 양쪽에서 감쌈
    for y, el, hd in ((-0.33, (0.5, -0.42, 1.22), (0.72, -0.38, 1.08)), (0.3, (0.48, 0.3, 1.24), (0.74, 0.22, 1.32))):
        limb((0.3, y, 1.46), el, 0.11, 0.09, coat, n=8, smooth=True)
        limb(el, hd, 0.09, 0.075, coat, n=8, smooth=True)
        chunk(hd, (0.14, 0.14, 0.14), blk)


def arm_granny():
    """다이너마이트 묶음을 머리 위로 든 공병: 황토 철모 · 크림 셔츠 · 검정 작업복 · 빨강 다이너마이트."""
    if BOARD:
        note('', light=(-0.4, 0.85, 0.75))
    else:
        note('bar:ochre:-0.08,-0.62,0.56,0.98,0;poly:red:-0.6,0.5,0.08,0.5,-0.6,-0.2;'
             'lines:black:-0.55,-0.36,0.0,0.026,0.02,0.28,0.18,0.24:0;shadow=0.02,0.026',
             light=(-0.4, 0.85, 0.75))
    m = _pm()
    blk, red, cream, ochre = m['blk'], m['red'], m['cream'], m['ochre']
    shirt = toon('shirt', '#ece1c6', ink='cream', ht=0.5, dark=0.16)
    _legs(blk, (((0.14, 0.62), (0.36, 0.36), (0.4, 0.06)), -0.14), (((-0.1, 0.62), (-0.3, 0.38), (-0.46, 0.08)), 0.14))
    # 작업복 (검정 멜빵바지) + 셔츠 가슴
    loft([((0.0, 0, 0.5), 0.3, 0.28), ((0.02, 0, 0.8), 0.25, 0.27), ((0.04, 0, 1.0), 0.23, 0.27)], blk, n=16,
         axis='Z', smooth=True)
    loft([((0.04, 0, 0.98), 0.235, 0.275), ((0.06, 0, 1.25), 0.25, 0.33), ((0.08, 0, 1.46), 0.21, 0.34),
          ((0.09, 0, 1.54), 0.1, 0.12)], shirt, n=16, axis='Z', smooth=True)
    for y in (-0.12, 0.12):
        box((0.07, 0.04, 0.5), (0.24, y * 0.9 - 0.12, 1.2), rot=(0, 8, 0), mat=blk, bevel=0)
    # 머리: 크림 얼굴 + 황토 철모 (가운데 크림 등)
    chunk((0.16, 0, 1.66), (0.22, 0.2, 0.24), cream, top=(0.85, 0.9), bot=(0.75, 0.8))
    loft([((0.14, 0, 1.73), 0.25, 0.24), ((0.14, 0, 1.77), 0.24, 0.23), ((0.13, 0, 1.9), 0.19, 0.18),
          ((0.12, 0, 1.97), 0.1, 0.1), ((0.12, 0, 2.0), 0.02, 0.02)], ochre, n=16, axis='Z', smooth=True)
    cyl(0.055, 0.05, (0.31, 0, 1.86), axis='X', mat=flat('lamp', 'cream'), n=12, smooth=False)
    # 든 팔 (가까운 쪽, 위로) + 다이너마이트 묶음
    limb((0.14, -0.32, 1.44), (0.48, -0.36, 1.72), 0.1, 0.085, shirt, n=8, smooth=True)
    limb((0.48, -0.36, 1.72), (0.66, -0.3, 2.1), 0.085, 0.07, shirt, n=8, smooth=True)
    chunk((0.68, -0.3, 2.16), (0.15, 0.15, 0.15), blk)
    before = snap()
    for i, (dy, dz) in enumerate(((-0.07, 0.0), (0.07, 0.0), (0.0, 0.11), (-0.14, 0.11), (0.14, 0.11))):
        cyl(0.065, 0.58, (0.0, dy, dz), axis='X', mat=red, n=10)
    for x in (-0.15, 0.15):
        loft([((x - 0.03, 0, 0.05), 0.23, 0.13), ((x + 0.03, 0, 0.05), 0.23, 0.13)], blk, n=12, smooth=True)
    tube(bez((-0.29, 0, 0.11), (-0.42, 0, 0.3), (-0.3, 0, 0.42), 6), [0.016] * 7, blk, n=6, name='fuse')
    _move(before, loc=(0.7, -0.3, 2.3), rot=(0, 18, 0))
    star((0.42, -0.38, 2.8), (0, 1, 0), 0.16, 0.06, 6, flat('spark', 'ochre'), depth=0.01)
    star((0.42, -0.4, 2.8), (0, 1, 0), 0.08, 0.035, 6, flat('spark2', 'cream'), rot0=20, depth=0.01)
    # 먼 팔: 앞으로 주먹
    limb((0.1, 0.3, 1.44), (0.34, 0.32, 1.2), 0.1, 0.085, shirt, n=8, smooth=True)
    limb((0.34, 0.32, 1.2), (0.6, 0.3, 1.26), 0.085, 0.07, shirt, n=8, smooth=True)
    chunk((0.66, 0.3, 1.27), (0.14, 0.14, 0.14), blk)


# ------------------------------------------------------------------ 하늘: 핵 · 소이 폭격 · 네이팜
def _fatbomb(m, trefoil=True):
    """뚱뚱한 폭탄 (앞 = +X): 검정 몸 · 빨강 띠 · 황토 상자 꼬리 · 크림 방사능 표지."""
    blk, red, ochre = m['blk'], m['red'], m['ochre']
    loft([((0.82, 0, 0), 0.03, 0.03), ((0.74, 0, 0), 0.26, 0.26), ((0.55, 0, 0), 0.44, 0.44),
          ((0.2, 0, 0), 0.52, 0.52), ((-0.2, 0, 0), 0.5, 0.5), ((-0.5, 0, 0), 0.38, 0.38),
          ((-0.68, 0, 0), 0.22, 0.22)], blk, n=20, smooth=True)
    loft([((0.02, 0, 0), 0.522, 0.522), ((0.14, 0, 0), 0.524, 0.524)], red, n=20, smooth=True, cap=False)
    # 상자 꼬리 (네 판)
    for a in (0, 90, 180, 270):
        r = math.radians(a)
        box((0.42, 0.04, 0.6), (-0.92, math.sin(r) * 0.3, math.cos(r) * 0.3), rot=(a, 0, 0), mat=ochre, bevel=0.005)
    limb((-0.66, 0, 0), (-0.9, 0, 0), 0.12, 0.06, blk, n=8)
    if trefoil:
        c = (0.18, -0.5, 0.0)
        cyl(0.24, 0.02, c, axis='Y', mat=flat('tf_bg', 'cream'), n=24, smooth=False)
        for k in range(3):
            annulus((0.18, -0.515, 0.0), (0, -1, 0), 0.05, 0.21, 60 * 2 * k - 30, 60 * 2 * k + 30,
                    flat('tf', 'black'), depth=0.01, up=(0, 0, 1))
        cyl(0.035, 0.012, (0.18, -0.52, 0.0), axis='Y', mat=flat('tf', 'black'), n=12, smooth=False)


def arm_nuke():
    """카드: 크림 버섯구름 앞으로 떨어지는 뚱뚱한 폭탄. 판: 코를 아래로 한 폭탄 하나."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
        before = snap()
        _fatbomb(m)
        _move(before, rot=(0, 52, 0))
        return
    note('bar:red:-0.62,-0.62,0.5,1.24,0;bar:black:-0.12,-0.62,0.04,1.24,0;'
         'lines:black:0.2,0.42,0.0,0.03,0.022,0.36,0.24,0.3:0;shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    cream = toon('cloud', '#ece1c6', ink='cream', ht=0.52, dark=0.22)
    ochre = toon('cloud_o', '#c99332', ink='ochre', ht=0.46, dark=0.1)
    # 버섯구름: 기둥 (위로 굵어짐) + 아래 고리 + 갓 (덩이 고리)
    loft([((-0.4, 0.6, 0.0), 0.5, 0.4), ((-0.4, 0.6, 0.2), 0.32, 0.3), ((-0.4, 0.6, 0.9), 0.2, 0.2),
          ((-0.4, 0.6, 1.6), 0.3, 0.3), ((-0.4, 0.6, 1.85), 0.45, 0.45)], cream, n=16, axis='Z', smooth=True)
    torus(0.42, 0.12, (-0.4, 0.6, 1.05), mat=ochre, n=20, m=8)
    for i in range(9):
        a = 2 * math.pi * i / 9
        puff((-0.4 + math.cos(a) * 0.62, 0.6 + math.sin(a) * 0.4, 2.05 + 0.05 * math.sin(a * 3)), 0.32, cream)
    puff((-0.4, 0.6, 2.35), 0.55, cream, sq=(1.25, 1.0, 0.75))
    for i in range(7):
        a = 2 * math.pi * (i + 0.5) / 7
        puff((-0.4 + math.cos(a) * 0.55, 0.6 + math.sin(a) * 0.35, 1.84), 0.2, ochre)
    for i in range(5):
        a = 2 * math.pi * i / 5
        puff((-0.4 + math.cos(a) * 0.55, 0.6 + math.sin(a) * 0.3, 0.05), 0.24, cream)
    before = snap()
    _fatbomb(m)
    _move(before, loc=(0.95, -0.8, 0.85), rot=(0, 55, 0), s=0.62)


def _stick(m, mat):
    """소이탄 막대 (앞 = +X): 육각 몸 · 검정 코 · 황토 꼬리."""
    cyl(0.1, 0.7, (0, 0, 0), axis='X', mat=mat, n=6, smooth=False, bevel=0.01)
    cyl(0.1, 0.1, (0.4, 0, 0), axis='X', r2=0.05, mat=m['blk'], n=6, smooth=False)
    for a in (0, 90):
        box((0.2, 0.02, 0.32), (-0.42, 0, 0), rot=(a, 0, 0), mat=m['ochre'], bevel=0)
    loft([((0.1, 0, 0), 0.104, 0.104), ((0.16, 0, 0), 0.104, 0.104)], m['blk'], n=6, smooth=False)


def arm_pizza():
    """소이 폭격: 빨강 막대 소이탄 묶음. 카드 = 흩어져 떨어지고 아래서 불 터짐, 판 = 셋 묶음 하나."""
    m = _pm()
    fires = (flat('fire_r', 'red'), flat('fire_c', 'cream'))
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
        before = snap()
        for dy, dz in ((0, 0.11), (-0.1, -0.06), (0.1, -0.06)):
            b0 = snap(); _stick(m, m['red']); _move(b0, loc=(0, dy, dz))
        loft([((-0.05, 0, 0.0), 0.25, 0.25), ((0.05, 0, 0.0), 0.25, 0.25)], m['blk'], n=12, smooth=True)
        _move(before, rot=(0, 60, 0), s=1.3)
        return
    note('poly:black:-0.62,0.62,0.62,0.62,0.62,0.18;bar:ochre:-0.62,-0.6,0.035,1.0,0;'
         'lines:black:-0.5,-0.52,0.0,0.026,0.02,0.32,0.22,0.27:0;shadow=0.02,0.026', light=(-0.4, 0.9, 0.75))
    for i, (x, z, a) in enumerate(((-0.9, 1.4, 62), (-0.35, 1.0, 58), (0.25, 1.35, 66), (-0.1, 0.35, 60),
                                    (0.6, 0.6, 64))):
        b0 = snap(); _stick(m, m['red']); _move(b0, loc=(x, 0, z), rot=(0, a, 0))
    _boom((0.55, -0.2, -0.5), 0.75, fires, k=9)
    _boom((-0.55, -0.15, -0.6), 0.45, fires, k=7, rot0=12)


def arm_a_chili():
    """네이팜: 크림 낙하 탱크가 굴러 떨어지며 빨강 · 검정 불길을 쏟음."""
    m = _pm()
    tank = toon('tank', '#ece1c6', ink='cream', ht=0.5, dark=0.18, spec=0.4)
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('bar:ochre:0.1,-0.62,0.52,0.8,0;bar:black:0.1,0.2,0.52,0.03,0;'
             'lines:black:-0.56,0.32,0.0,0.026,0.02,0.32,0.22,0.27:0;shadow=0.02,0.026', light=(-0.4, 0.9, 0.75))
    before = snap()
    loft([((0.9, 0, 0), 0.03, 0.03), ((0.8, 0, 0), 0.17, 0.17), ((0.5, 0, 0), 0.3, 0.3), ((0.0, 0, 0), 0.32, 0.32),
          ((-0.5, 0, 0), 0.22, 0.22), ((-0.85, 0, 0), 0.06, 0.06)], tank, n=18, smooth=True)
    loft([((0.15, 0, 0), 0.322, 0.322), ((0.25, 0, 0), 0.322, 0.322)], m['red'], n=18, smooth=True, cap=False)
    loft([((0.84, 0, 0), 0.12, 0.12), ((0.92, 0, 0), 0.02, 0.02)], m['blk'], n=12, smooth=True)
    for a in (0, 120, 240):
        prism([(-0.5, 0.18), (-0.85, 0.42), (-0.92, 0.42), (-0.8, 0.05)], 0.03, m['blk'], bevel=0, rot=(a, 0, 0))
    _move(before, rot=(0, 35, 0))
    # 불길: 꼬리 쪽에서 쏟아지는 빨강 혀 + 검정 혀 (곧은 쐐기)
    fr, fk = flat('fire_r', 'red'), flat('fire_k', 'black')
    L = 0.9 if BOARD else 1.5
    for (a, w, mat, y) in ((205, 0.42, fr, 0.1), (235, 0.3, fk, 0.12), (180, 0.22, fk, 0.13)):
        r = math.radians(a)
        o = V(-0.5, 0, 0.36)
        d = V(math.cos(r), 0, math.sin(r)); n = V(-d.z, 0, d.x)
        P1 = o + d * L
        prism([(o.x + n.x * 0.06, o.z + n.z * 0.06), (P1.x + n.x * w, P1.z + n.z * w),
               (P1.x - n.x * w * 0.3, P1.z - n.z * w * 0.3), (o.x - n.x * 0.06, o.z - n.z * 0.06)],
              0.02, mat, y=y, bevel=0)


# ------------------------------------------------------------------ 함정: 지뢰밭 · 클레이모어 · 핵지뢰
def _mine(m):
    blk, red, cream = m['blk'], m['red'], m['cream']
    cyl(0.5, 0.16, (0, 0, 0.08), mat=blk, n=28, bevel=0.03)
    torus(0.36, 0.035, (0, 0, 0.165), mat=cream, n=28, m=6)
    cyl(0.2, 0.08, (0, 0, 0.2), mat=red, n=20, bevel=0.01)
    for a in (0, 90):
        box((0.36, 0.03, 0.02), (0, 0, 0.245), rot=(0, 0, a), mat=blk, bevel=0)
    tube(bez((0.42, -0.1, 0.12), (0.62, 0, 0.14), (0.42, 0.1, 0.12), 6), [0.025] * 7, blk, n=6, name='handle')


def arm_tr_mines():
    """대전차 지뢰: 검은 원반 · 크림 테 · 빨강 압력판. 카드 = 둘이 황토 흙에 + 경고 삼각 표지."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
        _mine(m)
        return
    note('poly:black:-0.62,0.3,0.62,0.05,0.62,0.62,-0.62,0.62;lines:black:0.12,-0.48,0.0,0.026,0.02,0.3,0.2:0;'
         'shadow=0.02,0.026', light=(-0.4, 0.9, 0.75))
    box((2.6, 1.8, 0.1), (0.1, 0.25, -0.05), mat=toon('earth', '#c99332', ink='ochre', ht=0.48, dark=0.1),
        bevel=0.02)
    b0 = snap(); _mine(m); _move(b0, loc=(-0.45, -0.25, 0))
    b0 = snap(); _mine(m); _move(b0, loc=(0.6, 0.45, 0), rot=(0, 0, 40), s=0.85)
    # 경고 표지 (막대 + 빨강 삼각 + 크림 안 삼각 + 검정 느낌표)
    cyl(0.035, 1.0, (0.85, -0.35, 0.5), mat=m['blk'], n=8)
    prism([(0.5, 0.85), (1.2, 0.85), (0.85, 1.45)], 0.04, m['red'], y=-0.4, bevel=0.01)
    prism([(0.62, 0.92), (1.08, 0.92), (0.85, 1.31)], 0.02, flat('sign', 'cream'), y=-0.43, bevel=0)
    box((0.05, 0.01, 0.17), (0.85, -0.445, 1.14), mat=flat('mark', 'black'), bevel=0)
    box((0.05, 0.01, 0.05), (0.85, -0.445, 0.99), mat=flat('mark', 'black'), bevel=0)


def arm_tr_claymore():
    """굽은 황토 상자 (클레이모어) 가 검정 가위 다리 위에. 카드 = 앞으로 퍼지는 크림 부채꼴 하나."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('fan:cream:@cf,0.62,26:@cb>cf|0;bar:red:-0.62,0.4,1.24,0.04,0;'
             'lines:black:-0.55,-0.5,0.0,0.026,0.02,0.28,0.2,0.24:0;shadow=0.02,0.026', light=(-0.4, 0.9, 0.75))
    box_ = toon('clay', '#c99332', ink='ochre', ht=0.46, dark=0.1, spec=0.3)
    R0, R1, A = 1.1, 0.9, 30
    pts = [(R1 * math.cos(math.radians(a)) - 0.95, R1 * math.sin(math.radians(a))) for a in range(-A, A + 1, 6)]
    pts += [(R0 * math.cos(math.radians(a)) - 0.95, R0 * math.sin(math.radians(a))) for a in range(A, -A - 1, -6)]
    prism(pts, 0.5, box_, plane='XY', y=0.42, bevel=0.02)
    # 앞면 크림 글자 막대
    for i, (z, w) in enumerate(((0.56, 0.42), (0.47, 0.3))):
        box((0.02, w, 0.045), (0.155, 0, z), mat=flat('txt', 'cream'), bevel=0)
    # 위 기폭관 둘 + 선
    for y in (-0.22, 0.22):
        cyl(0.04, 0.12, (-0.02, y, 0.72), mat=m['blk'], n=8)
    tube(bez((-0.02, 0.22, 0.78), (-0.3, 0.3, 0.9), (-0.7, 0.2, 0.55), 6), [0.02] * 7, m['red'], n=6, name='wire')
    # 가위 다리 (둘씩 X)
    for y in (-0.38, 0.38):
        limb((-0.03, y, 0.2), (0.15, y * 1.2, -0.25), 0.025, 0.022, m['blk'], n=5)
        limb((0.0, y, 0.2), (-0.22, y * 1.2, -0.25), 0.025, 0.022, m['blk'], n=5)
    anchor('cf', (0.3, 0, 0.42)); anchor('cb', (-0.4, 0, 0.42))


def arm_tr_nuke():
    """핵지뢰: 크림 드럼 · 빨강 띠 둘 · 검정 방사능 표지 · 위 기폭 단추. 카드 = 검정 · 황토 경고 줄무늬."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        stripes = ';'.join('bar:%s:%.2f,-0.75,0.13,1.6,35' % ('black' if i % 2 else 'ochre', -0.95 + i * 0.13)
                           for i in range(13))
        note(stripes + ';bar:red:-0.62,0.36,1.24,0.06,0;shadow=0.024,0.03', light=(-0.4, 0.9, 0.75))
    drum = toon('drum', '#ece1c6', ink='cream', ht=0.5, dark=0.18, spec=0.3)
    cyl(0.52, 0.8, (0, 0, 0.44), mat=drum, n=28, bevel=0.03)
    for z in (0.16, 0.72):
        cyl(0.535, 0.07, (0, 0, z), mat=m['red'], n=28)
    cyl(0.54, 0.06, (0, 0, 0.03), mat=m['blk'], n=28)
    cyl(0.4, 0.06, (0, 0, 0.86), mat=m['blk'], n=24, bevel=0.01)
    cyl(0.1, 0.12, (0, 0, 0.94), mat=m['blk'], n=12)
    cyl(0.075, 0.05, (0, 0, 1.02), mat=m['red'], n=12)
    for a in (40, 160, 280):
        r = math.radians(a)
        tube(bez((math.cos(r) * 0.36, math.sin(r) * 0.36, 0.9), (math.cos(r) * 0.2, math.sin(r) * 0.2, 1.05),
                 (0, 0, 1.0), 5), [0.02] * 6, m['blk'], n=6, name='lead')
    c = V(0, -0.53, 0.44)
    for k in range(3):
        annulus(tuple(c), (0, -1, 0), 0.06, 0.24, 120 * k - 30, 120 * k + 30, flat('tf', 'black'), depth=0.02,
                up=(0, 0, 1))
    cyl(0.04, 0.02, tuple(c), axis='Y', mat=flat('tf', 'black'), n=12, smooth=False)


# ------------------------------------------------------------------ 돌격: 장갑차 · 수송 장갑차 · 롤러 · 전동차
def _wheel4(x, y, r, w, tyre, hub):
    cyl(r, w, (x, y, r), axis='Y', mat=tyre, n=18, bevel=0.02)
    cyl(r * 0.45, w + 0.02, (x, y, r), axis='Y', mat=hub, n=12)


def arm_c_bumper():
    """들이받는 장갑차: 황토 각진 몸 · 앞 빨강 충각 · 검정 바퀴 넷 · 작은 포탑."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('poly:red:-0.62,0.48,0.62,0.12,-0.62,-0.18;bar:black:-0.62,0.42,1.24,0.03,-8;'
             'lines:black:-0.52,-0.48,0.0,0.026,0.02,0.3,0.2,0.25:0;shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    body = toon('hullo', '#c99332', ink='ochre', ht=0.46, dark=0.1, spec=0.3)
    hull([(-0.95, -0.42, 0.3), (-0.95, 0.42, 0.3), (0.75, -0.42, 0.3), (0.75, 0.42, 0.3),
          (1.0, -0.36, 0.5), (1.0, 0.36, 0.5), (-1.0, -0.36, 0.72), (-1.0, 0.36, 0.72),
          (0.45, -0.34, 0.85), (0.45, 0.34, 0.85), (-0.85, -0.32, 0.88), (-0.85, 0.32, 0.88)], body)
    for x in (-0.62, 0.55):
        for y in (-0.42, 0.42):
            _wheel4(x, y, 0.26, 0.2, m['iron'], m['ochre'])
    # 충각 (앞 빨강 쐐기판)
    prism([(0.95, 0.15), (1.3, 0.28), (1.3, 0.55), (1.0, 0.62)], 0.9, m['red'], bevel=0.02)
    for z in (0.32, 0.46):
        box((0.04, 0.92, 0.03), (1.31, 0, z), mat=m['blk'], bevel=0)
    # 포탑 + 짧은 포 + 시야 틈
    loft([((-0.25, 0, 0.86), 0.3, 0.3), ((-0.25, 0, 1.02), 0.26, 0.26), ((-0.25, 0, 1.1), 0.16, 0.16)],
         m['blk'], n=14, axis='Z', smooth=True)
    cyl(0.04, 0.5, (0.18, 0, 0.98), axis='X', mat=m['blk'], n=8)
    box((0.04, 0.3, 0.04), (0.78, -0.2, 0.7), rot=(0, 0, 0), mat=m['blk'], bevel=0)
    box((0.5, 0.02, 0.06), (-0.2, -0.43, 0.6), mat=m['blk'], bevel=0)


def arm_c_bus():
    """수송 장갑차: 크림 긴 상자 몸 · 검정 바퀴 여덟 · 빨강 사선 띠 · 검정 시야 틈."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('poly:red:-0.62,0.56,0.62,0.0,0.62,0.4,-0.62,0.62;bar:black:-0.62,-0.5,0.6,0.08,0;'
             'lines:black:0.1,-0.5,0.0,0.026,0.02,0.34,0.24,0.28:0;shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    body = toon('hullc', '#ece1c6', ink='cream', ht=0.5, dark=0.18, spec=0.3)
    hull([(-1.45, -0.5, 0.28), (-1.45, 0.5, 0.28), (1.25, -0.5, 0.28), (1.25, 0.5, 0.28),
          (1.55, -0.44, 0.62), (1.55, 0.44, 0.62), (1.1, -0.42, 1.0), (1.1, 0.42, 1.0),
          (-1.5, -0.44, 1.02), (-1.5, 0.44, 1.02)], body)
    for x in (-1.05, -0.45, 0.35, 0.95):
        for y in (-0.5, 0.5):
            _wheel4(x, y, 0.25, 0.18, m['iron'], m['red'])
    # 빨강 사선 띠 (옆) + 시야 틈 · 문
    prism([(-1.3, 0.34), (-0.9, 0.34), (0.2, 0.98), (-0.2, 0.98)], 0.02, m['red'], y=-0.51, bevel=0)
    for x in (0.4, 0.7):
        box((0.18, 0.02, 0.05), (x, -0.505, 0.82), mat=m['blk'], bevel=0)
    for x in (-1.15, -0.55):
        box((0.16, 0.02, 0.05), (x, -0.505, 0.82), mat=m['blk'], bevel=0)
    box((0.02, 0.6, 0.06), (1.42, 0, 0.82), rot=(0, -40, 0), mat=m['blk'], bevel=0)
    box((0.4, 0.3, 0.08), (-0.4, 0, 1.05), mat=m['blk'], bevel=0.01)
    cyl(0.03, 0.4, (0.6, 0, 1.2), mat=m['blk'], n=6)


def arm_c_roller():
    """증기 롤러: 앞 크림 큰 원통 · 검정 보일러 · 황토 굴뚝 · 지붕 운전석 · 뒤 빨강 큰 바퀴."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('bar:red:-0.62,0.3,1.24,0.32,0;bar:black:-0.62,0.26,1.24,0.025,0;'
             'lines:black:-0.55,-0.5,0.0,0.026,0.02,0.3,0.2,0.25:0;shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    drum = toon('drumc', '#ece1c6', ink='cream', ht=0.5, dark=0.18, spec=0.4)
    cyl(0.48, 1.05, (1.05, 0, 0.48), axis='Y', mat=drum, n=28, bevel=0.02)
    for y in (-0.53, 0.53):
        cyl(0.2, 0.04, (1.05, y, 0.48), axis='Y', mat=m['blk'], n=16)
    # 원통 멍에 (검정 아치)
    prism([(0.6, 0.6), (1.5, 0.6), (1.4, 1.08), (0.7, 1.08)], 1.15, m['blk'], bevel=0.02)
    cyl(0.1, 0.3, (1.05, 0, 1.2), mat=m['blk'], n=10)
    # 보일러 + 굴뚝
    cyl(0.32, 1.35, (0.0, 0, 1.0), axis='X', mat=m['blk'], n=22)
    cyl(0.33, 0.05, (0.55, 0, 1.0), axis='X', mat=m['ochre'], n=22)
    loft([((0.45, 0, 1.25), 0.1, 0.1), ((0.45, 0, 1.85), 0.08, 0.08), ((0.45, 0, 1.95), 0.15, 0.15),
          ((0.45, 0, 2.0), 0.15, 0.15)], m['ochre'], n=12, axis='Z', smooth=True)
    # 몸 바닥 상자 + 운전석 (기둥 넷 + 지붕)
    box((1.4, 0.8, 0.35), (-0.55, 0, 0.72), mat=m['blk'], bevel=0.02)
    for x in (-1.15, -0.55):
        for y in (-0.36, 0.36):
            cyl(0.03, 0.85, (x, y, 1.3), mat=m['blk'], n=6)
    box((0.9, 0.95, 0.06), (-0.85, 0, 1.75), mat=m['red'], bevel=0.01)
    # 뒤 큰 바퀴 (빨강, 검정 테 · 살)
    for y in (-0.5, 0.5):
        cyl(0.55, 0.16, (-0.85, y, 0.55), axis='Y', mat=m['red'], n=24)
        torus(0.54, 0.045, (-0.85, y + (0.02 if y > 0 else -0.02), 0.55), rot=(90, 0, 0), mat=m['blk'], n=24, m=5)
        cyl(0.12, 0.2, (-0.85, y, 0.55), axis='Y', mat=m['blk'], n=10)


def _tramcar(m, front=True):
    """전동차 한 칸 (앞 = +X): 빨강 아래 · 크림 창 띠 · 검정 창 · 검정 둥근 지붕 · 집전기."""
    blk, red = m['blk'], m['red']
    cream = toon('band', '#ece1c6', ink='cream', ht=0.5, dark=0.18)
    box((1.5, 0.68, 0.48), (0, 0, 0.42), mat=red, bevel=0.02)
    box((1.5, 0.66, 0.34), (0, 0, 0.83), mat=cream, bevel=0.01)
    for x in (-0.5, -0.17, 0.16):
        box((0.26, 0.02, 0.22), (x, -0.335, 0.84), mat=blk, bevel=0)
    if front:
        box((0.02, 0.4, 0.22), (0.755, 0, 0.84), mat=blk, bevel=0)
        cyl(0.06, 0.03, (0.765, 0, 0.32), axis='X', mat=flat('lamp', 'cream'), n=12, smooth=False)
    loft([((-0.75, 0, 1.0), 0.36, 0.06), ((0.0, 0, 1.0), 0.36, 0.14), ((0.75, 0, 1.0), 0.36, 0.06)], blk, n=12,
         smooth=False)
    # 집전기 (마름모 팔)
    limb((-0.1, 0, 1.1), (0.15, 0, 1.45), 0.02, 0.02, blk, n=5)
    limb((0.35, 0, 1.1), (0.15, 0, 1.45), 0.02, 0.02, blk, n=5)
    box((0.06, 0.5, 0.03), (0.15, 0, 1.46), mat=blk, bevel=0)
    for x in (-0.5, 0.5):
        box((0.4, 0.5, 0.14), (x, 0, 0.13), mat=blk, bevel=0.01)
        for dx in (-0.12, 0.12):
            cyl(0.09, 0.62, (x + dx, 0, 0.1), axis='Y', mat=m['ochre'], n=10)


def arm_c_tram():
    """전동차: 판 = 한 칸 3/4 앞. 카드 = 세 칸이 대각선으로 질주 + 황토 레일 막대."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
        _tramcar(m)
        return
    note('bar:black:-0.62,-0.62,1.24,0.5,0;bar:ochre:-0.62,0.42,1.24,0.03,-14;bar:ochre:-0.62,0.5,1.24,0.03,-14;'
         'shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    for i in range(3):
        b0 = snap(); _tramcar(m, front=(i == 0)); _move(b0, loc=(-1.6 * i, 0, 0))
    for i in range(2):
        box((0.12, 0.08, 0.06), (-0.8 - 1.6 * i, 0, 0.28), mat=m['blk'], bevel=0)


# ------------------------------------------------------------------ 던지기 · 벽: 쌍 수류탄 · 전기 철조망
def _stickgren(m):
    """막대 수류탄 (앞 = +X 머리): 검정 머리 · 크림 띠 · 황토 나무 손잡이 · 빨강 끝 마개."""
    cyl(0.17, 0.4, (0.2, 0, 0), axis='X', mat=m['blk'], n=16, bevel=0.03)
    cyl(0.175, 0.05, (0.28, 0, 0), axis='X', mat=m['cream'], n=16)
    cyl(0.05, 0.95, (-0.47, 0, 0), axis='X', mat=m['wood'], n=10)
    cyl(0.065, 0.08, (-0.96, 0, 0), axis='X', mat=m['red'], n=10)


def arm_th_volley():
    """쌍 막대 수류탄: 머리부터 아래로 내리꽂는 둘 (나란히 엇갈려)."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('poly:red:-0.62,-0.62,0.1,-0.62,0.62,0.62,0.2,0.62;'
             'lines:black:-0.55,0.3,0.0,0.026,0.02,0.3,0.22,0.26:0;shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    for (loc, a) in (((-0.25, 0, 0.25), -58), ((0.3, -0.25, -0.15), -66)):
        b0 = snap(); _stickgren(m); _move(b0, loc=loc, rot=(0, -a + 180 - 2 * 0, 0))
    if not BOARD:
        for (x, z) in ((-0.75, 1.15), (-0.2, 0.8)):
            box((0.03, 0.02, 0.5), (x, 0.3, z), rot=(0, -30, 0), mat=flat('speed', 'black'), bevel=0)


def arm_wa_wire():
    """전기 철조망: 황토 X 틀 둘 · 검정 가시철사 고리 · 빨강/크림 번개."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('bar:black:-0.62,-0.2,1.24,0.82,0;bar:ochre:-0.62,0.4,1.24,0.035,0;'
             'lines:black:-0.55,-0.5,0.0,0.026,0.02,0.32,0.22,0.27:0;shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    for x in (-0.8, 0.8):
        for s in (-1, 1):
            limb((x - 0.38 * s, -0.35, 0.0), (x + 0.38 * s, 0.35, 0.95), 0.055, 0.05, m['wood'], n=6)
    limb((-1.1, 0, 0.48), (1.1, 0, 0.48), 0.05, 0.05, m['wood'], n=6)
    # 가시철사 고리 (나선)
    pts = []
    turns, rw = (5, 0.034) if BOARD else (9, 0.016)
    for i in range(121):
        t = i / 120
        a = t * 2 * math.pi * turns
        pts.append((-1.1 + 2.2 * t, math.cos(a) * 0.36, 0.48 + math.sin(a) * 0.36))
    tube(pts, [rw] * len(pts), m['iron'], n=5, name='wire', smooth=False)
    for i in range(0 if BOARD else 18):
        t = (i + 0.5) / 18
        p = pts[int(t * 120)]
        box((0.12, 0.012, 0.012), p, rot=(0, 45 + 90 * (i % 2), 0), mat=m['iron'], bevel=0)
    # 번개: 빨강 지그재그 + 크림 속
    zig = [(-0.75, 1.45), (-0.3, 0.95), (-0.42, 0.92), (0.2, 0.35), (0.05, 0.32), (0.7, -0.25),
           (0.25, 0.42), (0.4, 0.44), (-0.1, 0.98), (0.02, 1.0), (-0.45, 1.45)]
    s = 1.15 if BOARD else 1.0
    zz = [(x * s, 0.48 + (z - 0.48) * s) for x, z in zig]
    prism(zz, 0.02, flat('bolt', 'red'), y=-0.6, bevel=0)
    inner = [(x * 0.55 * s + 0.0, 0.48 + (z - 0.6) * 0.6 * s) for x, z in zig]
    prism(inner, 0.02, flat('bolt_c', 'cream'), y=-0.62, bevel=0)



# ------------------------------------------------------------------ 12-05 다시 배정: 투척병 · 집속탄 · 분쇄 트랙터
def arm_monkey():
    """수류탄을 던지는 투척병 (소련 포스터 결): 몸을 뒤로 젖히고 막대 수류탄을 머리 뒤로 감아 올림,
    먼 팔은 앞을 가리킴. 황토 군복 · 검정 철모 · 빨강 수류탄 머리."""
    if BOARD:
        note('', light=(-0.4, 0.85, 0.75))
    else:
        note('bar:red:-0.62,0.18,1.5,0.22,-28;bar:black:-0.62,0.46,1.24,0.03,0;'
             'lines:black:0.12,-0.5,0.0,0.026,0.018,0.3,0.2,0.26:0;shadow=0.02,0.026',
             light=(-0.4, 0.85, 0.75))
    m = _pm()
    blk, red, cream = m['blk'], m['red'], m['cream']
    tunic = toon('tunic', '#c99332', ink='ochre', ht=0.46, dark=0.1)
    # 다리: 앞다리 굽혀 디딤, 뒷다리 길게 뒤로 버팀
    _legs(blk, (((0.12, 0.62), (0.46, 0.4), (0.6, 0.08)), -0.13), (((-0.1, 0.62), (-0.42, 0.36), (-0.78, 0.1)), 0.13))
    # 몸: 뒤로 젖힘 (허리에서 왼쪽 위로)
    loft([((0.0, 0, 0.48), 0.32, 0.29), ((-0.04, 0, 0.8), 0.25, 0.27), ((-0.12, 0, 1.08), 0.22, 0.27),
          ((-0.22, 0, 1.34), 0.25, 0.34), ((-0.29, 0, 1.5), 0.2, 0.34), ((-0.32, 0, 1.58), 0.1, 0.12)],
         tunic, n=16, axis='Z', smooth=True)
    loft([((-0.08, 0, 0.98), 0.235, 0.285), ((-0.09, 0, 1.06), 0.24, 0.29)], blk, n=16, axis='Z', smooth=True)
    # 머리: 크림 얼굴 + 검정 철모 (앞을 봄)
    chunk((-0.26, 0, 1.7), (0.22, 0.2, 0.24), cream, top=(0.85, 0.9), bot=(0.75, 0.8))
    loft([((-0.29, 0, 1.76), 0.27, 0.25), ((-0.29, 0, 1.8), 0.25, 0.23), ((-0.31, 0, 1.92), 0.2, 0.19),
          ((-0.32, 0, 1.99), 0.12, 0.11), ((-0.32, 0, 2.02), 0.03, 0.03)], blk, n=16, axis='Z', smooth=True)
    # 먼 팔: 앞을 곧게 가리킴 (겨냥)
    limb((-0.2, 0.3, 1.44), (0.16, 0.32, 1.5), 0.1, 0.085, tunic, n=8, smooth=True)
    limb((0.16, 0.32, 1.5), (0.52, 0.3, 1.58), 0.085, 0.07, tunic, n=8, smooth=True)
    chunk((0.58, 0.3, 1.59), (0.13, 0.13, 0.13), blk)
    # 던지는 팔 (가까운 쪽): 어깨에서 뒤 위로 감아 올림
    limb((-0.26, -0.33, 1.44), (-0.56, -0.36, 1.66), 0.1, 0.085, tunic, n=8, smooth=True)
    limb((-0.56, -0.36, 1.66), (-0.7, -0.34, 1.98), 0.085, 0.07, tunic, n=8, smooth=True)
    chunk((-0.71, -0.34, 2.04), (0.14, 0.14, 0.14), blk)
    # 막대 수류탄: 손잡이 (황토 나무) 를 쥐고 머리 (빨강 + 검정 테) 는 뒤 위로
    before = snap()
    cyl(0.04, 0.5, (0.0, 0, 0.0), axis='X', mat=m['wood'], n=10)
    cyl(0.12, 0.3, (-0.38, 0, 0.0), axis='X', mat=red, n=14, bevel=0.02)
    cyl(0.125, 0.04, (-0.26, 0, 0.0), axis='X', mat=blk, n=14)
    cyl(0.06, 0.04, (0.26, 0, 0.0), axis='X', mat=blk, n=10)
    _move(before, loc=(-0.74, -0.38, 2.08), rot=(0, -30, 0))
    if not BOARD:
        # 던질 궤적 (검정 쐐기 셋, 머리 위로 앞쪽)
        for (x, z, a, L) in ((-0.2, 2.42, -8, 0.5), (0.4, 2.4, 8, 0.42), (0.9, 2.2, 22, 0.32)):
            box((L, 0.02, 0.05), (x, -0.4, z), rot=(0, a, 0), mat=flat('arc', 'black'), bevel=0)


def _bomblet(m, c, rot=0.0, s=1.0):
    b0 = snap()
    cyl(0.07, 0.16, (0, 0, 0), axis='Z', mat=m['blk'], n=10)
    cyl(0.072, 0.04, (0, 0, 0.02), axis='Z', mat=m['red'], n=10)
    for a in (0, 90):
        box((0.16, 0.012, 0.08), (0, 0, 0.12), rot=(0, 0, a), mat=m['ochre'], bevel=0)
    _move(b0, loc=c, rot=(0, rot, 0), s=s)


def arm_a_cluster():
    """집속탄: 황토 통 (뾰족 코 · 검정 꼬리날개) 의 배가 열려 작은 폭탄이 부채꼴로 쏟아짐."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('bar:black:-0.62,-0.62,1.24,0.36,0;fan:cream:@bay,0.78,26:90;bar:red:-0.62,0.5,1.24,0.06,0;'
             'lines:cream:-0.55,-0.5,0.0,0.026,0.02,0.32,0.22,0.27:0;shadow=0.02,0.026', light=(-0.4, 0.9, 0.75))
    can = toon('can', '#c99332', ink='ochre', ht=0.46, dark=0.1, spec=0.35)
    before = snap()
    loft([((1.34, 0, 0), 0.02, 0.02), ((1.18, 0, 0), 0.11, 0.11), ((0.9, 0, 0), 0.2, 0.2), ((0.6, 0, 0), 0.23, 0.23),
          ((-0.7, 0, 0), 0.23, 0.23), ((-0.92, 0, 0), 0.16, 0.16), ((-1.02, 0, 0), 0.09, 0.09)], can, n=20,
         smooth=True)
    loft([((1.36, 0, 0), 0.01, 0.01), ((1.2, 0, 0), 0.105, 0.105), ((1.02, 0, 0), 0.17, 0.17)], m['blk'], n=20,
         smooth=True)                                           # 검정 코 (신관)
    for x in (0.62, -0.58):
        loft([((x - 0.035, 0, 0), 0.234, 0.234), ((x + 0.035, 0, 0), 0.234, 0.234)], m['blk'], n=20, smooth=True,
             cap=False)
    # 꼬리날개 넷 (검정, 크게)
    for a in (45, 135, 225, 315):
        prism([(-0.55, 0.0), (-1.18, 0.0), (-1.34, 0.56), (-0.98, 0.56)], 0.03, m['blk'], bevel=0, rot=(a, 0, 0))
    # 열린 배 (검정 틈 + 젖혀진 덮개 판 둘)
    box((1.0, 0.26, 0.06), (0.0, 0, -0.21), mat=m['blk'], bevel=0)
    for s in (-1, 1):
        prism([(-0.5, 0.0), (0.5, 0.0), (0.5, -0.34), (-0.5, -0.34)], 0.025, can, bevel=0,
              loc=(0, 0.14 * s, -0.22), rot=(35 * s, 0, 0))
    anchor('bay', (0.0, 0, -0.3))
    _move(before, rot=(0, 28, 0))
    # 작은 폭탄: 판 = 막 빠져나온 다섯, 카드 = 부채꼴로 열여덟 가까이 (배 밑 = x -0.15 쯤)
    if BOARD:
        drops = ((-0.5, -0.5, 10), (-0.12, -0.62, -10), (0.22, -0.48, 20), (-0.32, -0.9, 0), (0.06, -0.95, -15))
        for x, z, r in drops:
            _bomblet(m, (x, -0.1, z), r, 1.4)
        return
    import random
    rnd = random.Random(7)
    for i in range(16):
        t = (i % 4) / 3.0
        row = i // 4
        dz = -0.6 - 0.36 * row
        spread = 0.25 + 0.3 * row
        x = -0.2 + (t - 0.5) * 2 * spread + rnd.uniform(-0.06, 0.06)
        _bomblet(m, (x, -0.1 + rnd.uniform(-0.1, 0.1), dz + rnd.uniform(-0.08, 0.08)), rnd.uniform(-35, 35),
                 1.0 - 0.08 * row)


def arm_c_tractor():
    """분쇄 트랙터 (궤도 트랙터 ChTZ 결): 검정 궤도 · 황토 바퀴 · 빨강 엔진 덮개와 운전칸 · 굴뚝,
    앞에 크림 이빨 분쇄 날. 묵직하게 밀고 감."""
    m = _pm()
    if BOARD:
        note('', light=(-0.4, 0.9, 0.75))
    else:
        note('poly:ochre:-0.62,0.26,0.62,0.06,0.62,0.62,-0.62,0.62;bar:black:-0.62,0.4,1.4,0.022,-9;'
             'bar:black:-0.62,0.5,1.4,0.022,-9;bar:black:-0.62,0.58,1.4,0.022,-9;'
             'bar:red:0.18,-0.62,0.44,0.5,0;lines:black:-0.55,-0.5,0.0,0.026,0.02,0.3,0.2,0.25:0;'
             'shadow=0.022,0.028', light=(-0.4, 0.9, 0.75))
    blk, red, ochre, cream = m['blk'], m['red'], m['ochre'], m['cream']
    hood = toon('hood', '#cf2a1e', ink='red', ht=0.4, dark=0.08, spec=0.4)
    # 궤도 (양쪽): 긴 둥근 고리 판 + 바퀴
    def stadium(x0, x1, z, r, n=10):
        pts = []
        for i in range(n + 1):
            a = -math.pi / 2 + math.pi * i / n
            pts.append((x1 + math.cos(a) * r, z + math.sin(a) * r))
        for i in range(n + 1):
            a = math.pi / 2 + math.pi * i / n
            pts.append((x0 + math.cos(a) * r, z + math.sin(a) * r))
        return pts
    for y in (-0.5, 0.5):
        prism(stadium(-0.95, 0.75, 0.3, 0.3), 0.3, blk, y=y, bevel=0.02)
        for x in (-0.95, 0.75):
            cyl(0.22, 0.34, (x, y, 0.3), axis='Y', mat=ochre, n=14)
            cyl(0.08, 0.36, (x, y, 0.3), axis='Y', mat=blk, n=10)
        for x in (-0.48, -0.1, 0.28):
            cyl(0.15, 0.34, (x, y, 0.22), axis='Y', mat=ochre, n=12)
        if not BOARD and y < 0:
            for i in range(14):
                box((0.03, 0.02, 0.07), (-0.92 + i * 0.13, y - 0.16, 0.58), mat=cream, bevel=0)
    # 몸: 빨강 엔진 덮개 (앞) + 검정 라디에이터 + 운전칸 (뒤, 빨강 지붕 · 검정 창)
    box((0.95, 0.62, 0.42), (0.22, 0, 0.82), mat=hood, bevel=0.03)
    box((0.1, 0.6, 0.48), (0.74, 0, 0.84), mat=blk, bevel=0.01)
    for z in (0.7, 0.8, 0.9, 1.0):
        box((0.02, 0.5, 0.025), (0.8, 0, z), mat=ochre, bevel=0)
    box((0.62, 0.8, 0.62), (-0.6, 0, 0.92), mat=hood, bevel=0.03)
    box((0.7, 0.9, 0.06), (-0.6, 0, 1.25), mat=blk, bevel=0.01)
    box((0.36, 0.02, 0.26), (-0.58, -0.41, 1.0), mat=blk, bevel=0)
    # 굴뚝 (검정 관) + 크림 연기 덩이
    cyl(0.06, 0.6, (0.45, 0, 1.25), mat=blk, n=10)
    cyl(0.09, 0.08, (0.45, 0, 1.56), mat=blk, n=10)
    if not BOARD:
        for (x, z, r) in ((0.3, 1.82, 0.14), (0.02, 1.98, 0.18), (-0.38, 2.06, 0.22)):
            puff((x, 0.2, z), r, cream, sq=(1.2, 0.9, 0.8))
    # 분쇄 날 (앞): 굽은 크림 판 + 검정 이빨 + 팔
    prism([(1.08, 0.04), (1.22, 0.08), (1.3, 0.4), (1.28, 0.78), (1.18, 0.9), (1.12, 0.6), (1.1, 0.3)], 1.3, cream,
          bevel=0.02)
    nt = 5 if BOARD else 8
    for i in range(nt):
        y = -0.6 + 1.2 * (i + 0.5) / nt
        prism([(1.1, 0.06), (1.42, -0.02), (1.14, 0.18)], 0.1, blk, y=y, bevel=0)
    for y in (-0.38, 0.38):
        limb((0.7, y, 0.55), (1.12, y, 0.5), 0.05, 0.05, blk, n=6)

WEAPONS = {
    'arm_t_howitzer': (arm_t_howitzer, (-14, 32), NAVY),
    'arm_a_bomber': (arm_a_bomber, (-62, 35), NAVY, 18),
    'arm_s_megaphone': (arm_s_megaphone, (-8, 42), NAVY, 24),
    'arm_flamer': (arm_flamer, (-12, 30), NAVY),
    'arm_a_para': (arm_a_para, (-6, 20), NAVY),
    'arm_r_flashlight': (arm_r_flashlight, (-10, 28), NAVY),
    'arm_train': (arm_train, (-8, 52), NAVY),
    # 5차 (12-05)
    'arm_rifle': (arm_rifle, (-6, 18), NAVY, T_RIFLE),
    'arm_amr': (arm_amr, (-8, 22), NAVY, T_AMR),
    'arm_g_lmg': (arm_g_lmg, (-6, 22), NAVY, T_LMG),
    'arm_soldier': (arm_soldier, (-12, 30), NAVY),
    'arm_granny': (arm_granny, (-12, 28), NAVY),
    'arm_nuke': (arm_nuke, (-6, 20), NAVY),
    'arm_pizza': (arm_pizza, (-6, 20), NAVY),
    'arm_a_chili': (arm_a_chili, (-6, 20), NAVY),
    'arm_tr_mines': (arm_tr_mines, (24, 22), NAVY),
    'arm_tr_claymore': (arm_tr_claymore, (8, 30), NAVY),
    'arm_tr_nuke': (arm_tr_nuke, (14, 25), NAVY),
    'arm_c_bumper': (arm_c_bumper, (-6, 35), NAVY),
    'arm_c_roller': (arm_c_roller, (-6, 35), NAVY),
    'arm_th_volley': (arm_th_volley, (-4, 20), NAVY),
    'arm_wa_wire': (arm_wa_wire, (4, 20), NAVY),
    'arm_monkey': (arm_monkey, (-12, 30), NAVY),
    'arm_a_cluster': (arm_a_cluster, (-14, 30), NAVY),
    'arm_c_tractor': (arm_c_tractor, (-6, 35), NAVY),
}


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 (대상만). 정옆 (0°, 0°) 에서 XZ 평면의 납작한 잉크 판 (앞 = -Y). 잉크는 빨강 · 검정 · 크림 · 황토뿐.
def _fxm():
    return dict(red=flat('fx_red', 'red'), blk=flat('fx_blk', 'black'), cream=flat('fx_cream', 'cream'),
                ochre=flat('fx_ochre', 'ochre'))


def _pl(pts, mat, y=0.0):
    return prism(pts, 0.01, mat, y=y, bevel=0, name='ink')


def _rc(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def fx_shot_poster():
    """탄: 리시츠키의 '빨간 쐐기' — 오른쪽을 찌르는 길쭉한 빨강 삼각, 밑동에 검정 띠,
    뒤로 크림 막대 셋 (길이가 줄어드는 구성주의 속도 막대). 머리 오른쪽."""
    note('')
    M = _fxm()
    _pl([(1.0, 0.0), (0.02, 0.2), (0.02, -0.2)], M['red'], y=0.0)
    _pl([(0.02, 0.2), (0.14, 0.176), (0.14, -0.176), (0.02, -0.2)], M['blk'], y=-0.01)
    for z, x0 in ((0.13, -0.22), (0.0, -0.34), (-0.13, -0.16)):
        _pl(_rc(x0, z - 0.035, -0.04, z + 0.035), M['cream'], y=0.0)


def fx_beam_poster():
    """광선 한 토막: 크림 심 · 검정 가는 줄 · 빨강 띠 · 가장자리 검정 막대 리듬 (위아래 반 칸 엇갈림).
    길이 4 · 높이 1, 막대 간격 0.5 (8 칸) 라 이어 붙여도 맞음. 좌우 끝은 그냥 잘림."""
    note('')
    M = _fxm()
    X0, X1 = -2.0, 2.0
    _pl(_rc(X0, -0.5, X1, 0.5), M['red'], y=0.0)
    _pl(_rc(X0, -0.17, X1, 0.17), M['cream'], y=-0.01)
    for s in (1, -1):
        _pl(_rc(X0, min(s * 0.22, s * 0.26), X1, max(s * 0.22, s * 0.26)), M['blk'], y=-0.01)
        ph = 0.0 if s > 0 else 0.25
        for i in range(-1, 9):
            x = X0 + ph + i * 0.5
            a, b = max(x, X0), min(x + 0.25, X1)
            if b - a > 0.01:
                _pl(_rc(a, min(s * 0.38, s * 0.5), b, max(s * 0.38, s * 0.5)), M['blk'], y=-0.01)


def fx_boom_poster():
    """폭발: 구성주의 빛살 — 빨강 톱니 별 (뾰족 열여섯) 위로 검정 쐐기 여덟이 뻗고, 황토 원 · 크림 심."""
    note('')
    M = _fxm()
    N = 16
    jag = (1.0, 0.70, 0.88, 0.64, 0.95, 0.72, 0.84, 0.66)
    P = []
    for i in range(2 * N):
        a = math.pi * i / N + 0.1
        r = jag[(i // 2) % len(jag)] if i % 2 == 0 else 0.42
        P.append((math.cos(a) * r, math.sin(a) * r))
    _pl(P, M['red'], y=0.0)
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.1 + math.pi / N * 2
        L = 0.92 if i % 2 == 0 else 0.74
        hw = 0.07
        _pl([(math.cos(a) * L, math.sin(a) * L), (math.cos(a + math.pi / 2) * hw, math.sin(a + math.pi / 2) * hw),
             (math.cos(a - math.pi / 2) * hw, math.sin(a - math.pi / 2) * hw)], M['blk'], y=-0.01)
    circ = lambda r, n=40: [(math.cos(2 * math.pi * k / n) * r, math.sin(2 * math.pi * k / n) * r) for k in range(n)]
    _pl(circ(0.40), M['ochre'], y=-0.02)
    _pl(circ(0.27), M['cream'], y=-0.03)


def fx_smoke_poster():
    """연기 덩이: 크림 잉크 공 넷 (석판 망점 명암: 그늘 쪽만 검정 점) — 명암 없는 회색 대신 점."""
    note('', light=(-0.5, 0.75, 0.8))
    cream = toon('fx_smoke', '#ece1c6', ink='cream', ht=0.42, dark=0.06)
    for c, r in (((-0.30, 0.0, -0.12), 0.40), ((0.30, 0.05, -0.14), 0.42), ((0.02, -0.05, 0.24), 0.46),
                 ((-0.02, -0.1, -0.30), 0.34)):
        puff(c, r, cream, n=20, rings=10)


def fx_ring_poster():
    """충격파 고리 (위에서 봄): 빨강 테 (반지름의 13%) + 바깥 반쪽에 검정 호 넷 (구성주의 원 · 호 리듬). 가운데는 빔."""
    note('')
    M = _fxm()
    annulus((0, 0, 0), (0, 1, 0), 0.87, 1.0, 0, 360, M['red'], depth=0.01, n=96, up=(0, 0, 1))
    for i in range(4):
        a0 = 90 * i + 20
        annulus((0, -0.01, 0), (0, 1, 0), 0.935, 1.0, a0, a0 + 40, M['blk'], depth=0.01, n=16, up=(0, 0, 1))


WEAPONS.update({
    'fx_shot_poster': (fx_shot_poster, (0, 0), NAVY),
    'fx_beam_poster': (fx_beam_poster, (0, 0), NAVY),
    'fx_boom_poster': (fx_boom_poster, (0, 0), NAVY),
    'fx_smoke_poster': (fx_smoke_poster, (0, 0), NAVY),
    'fx_ring_poster': (fx_ring_poster, (0, 0), NAVY),
})
