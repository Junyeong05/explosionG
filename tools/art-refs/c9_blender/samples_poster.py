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
    for i, (x, z) in enumerate(((0.15, -0.55), (-0.15, -0.95), (-0.45, -1.38))):
        loft([((x - 0.2, 0, z), 0.02, 0.02), ((x - 0.1, 0, z), 0.075, 0.075), ((x + 0.14, 0, z), 0.075, 0.075),
              ((x + 0.24, 0, z), 0.03, 0.03)], iron, n=10, smooth=True, name='bomb')
        for a in (0, 90):
            box((0.1, 0.012, 0.17), (x - 0.22, 0, z), rot=(a, 0, 0), mat=skin2, bevel=0)


# ===================================================================== 확성기
def arm_s_megaphone():
    # Rodchenko 풍: 입에서 뻗는 크림 외침 쐐기 + 그 안 글자 막대, 뒤에 빨간 원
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


WEAPONS = {
    'arm_t_howitzer': (arm_t_howitzer, (-14, 32), NAVY),
    'arm_a_bomber': (arm_a_bomber, (-62, 35), NAVY, 18),
    'arm_s_megaphone': (arm_s_megaphone, (-8, 42), NAVY, 24),
}
