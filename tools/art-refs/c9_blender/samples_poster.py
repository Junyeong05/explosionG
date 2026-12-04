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


WEAPONS = {
    'arm_t_howitzer': (arm_t_howitzer, (-14, 32), NAVY),
    'arm_a_bomber': (arm_a_bomber, (-62, 35), NAVY, 18),
    'arm_s_megaphone': (arm_s_megaphone, (-8, 42), NAVY, 24),
    'arm_flamer': (arm_flamer, (-12, 30), NAVY),
    'arm_a_para': (arm_a_para, (-6, 20), NAVY),
    'arm_r_flashlight': (arm_r_flashlight, (-10, 28), NAVY),
    'arm_train': (arm_train, (-8, 52), NAVY),
}
