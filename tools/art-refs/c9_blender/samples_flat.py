"""c11 `flat` 샘플: 무난하고 쓸 만한 현대 게임 아이콘 결 (현대 · SF · 기계 무기를 넓게 받칠 기본).

- arm_pistol          : 현대 반자동 권총 (건메탈 슬라이드 · 폴리머 몸 · 주황 한 줄)
- arm_su_wolf         : 마른 회청색 늑대, 머리를 낮추고 으르렁 (날카로운 털 다발 몇 개)
- arm_dragon          : 깔끔한 현대 판타지 드레이크 (청록 몸 · 모래색 배판 · 녹 주황 날개막)
- arm_minigun         : 미니건 (여섯 총열 · 건메탈 몸 · 놋쇠 탄띠 · 노란 경고 띠)
- arm_satellite_laser : 궤도 레이저 위성 (금박 몸 · 파란 태양판 · 청록 렌즈)
- arm_c_bus           : 수송 장갑차 (8륜 APC, 모래색 장갑 · 원격 포탑 · 주황 표지)

좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
from rig import toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, _link, NAVY


def V(*a):
    return Vector(a)


# ---------------------------------------------------------------- 도구
def cr(pts, radii, k=4):
    P = [Vector(p) for p in pts]
    if len(P) < 3:
        return P, list(radii)
    E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    R = [radii[0]] + list(radii) + [radii[-1]]
    out, rr = [], []
    for i in range(1, len(E) - 2):
        p0, p1, p2, p3 = E[i - 1], E[i], E[i + 1], E[i + 2]
        for j in range(k):
            t = j / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
            rr.append(R[i] + (R[i + 1] - R[i]) * (t * t * (3 - 2 * t)))
    out.append(P[-1]); rr.append(radii[-1])
    return out, rr


def tube(pts, radii, mat, n=10, sq=(1.0, 1.0), name='tube', smooth=True, cap=True, soft=0, up=None, **kw):
    if soft:
        pts, radii = cr(pts, radii, soft)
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


def grow(before, pivot, s):
    M = Matrix.Translation(V(*pivot)) @ Matrix.Diagonal(Vector((s, s, s, 1))) @ Matrix.Translation(-V(*pivot))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def turn(before, pivot, rot):
    """before 뒤에 만든 메시를 pivot 기준으로 돌림 (도 단위 XYZ)."""
    from mathutils import Euler
    R = Euler([math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4()
    M = Matrix.Translation(V(*pivot)) @ R @ Matrix.Translation(-V(*pivot))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def bez(p0, p1, p2, k=8):
    p0, p1, p2 = V(*p0), V(*p1), V(*p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (i / k for i in range(k + 1))]


def spike(base, tip, r, mat, n=5, bend=None, name='spike'):
    if bend is None:
        return limb(base, tip, r, r * 0.04, mat, n=n, name=name, smooth=True)
    pts = bez(base, bend, tip, 6)
    rad = [r * (1 - i / 6) ** 1.15 + 0.002 for i in range(7)]
    return tube(pts, rad, mat, n=n, name=name)


def ball(c, r, mat, n=12, rings=7, sq=(1, 1, 1), **kw):
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r * sq[2]), math.sin(t) * r * sq[0], math.sin(t) * r * sq[1]))
    return loft(secs, mat, n=n, axis='Z', smooth=True, **kw)


def sheet(outline, centre, mat, name='sheet', bulge=0.0, normal=(0, -1, 0)):
    bm = bmesh.new()
    c = bm.verts.new(centre)
    vs = [bm.verts.new(p) for p in outline]
    for a, b in zip(vs, vs[1:]):
        bm.faces.new((c, a, b))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    if bulge:
        nv = Vector(normal); cen = Vector(centre)
        rmax = max((Vector(p) - cen).length for p in outline)
        for v in bm.verts:
            if v.is_boundary:
                continue
            d = (v.co - cen).length / rmax
            v.co += nv * bulge * math.sin(min(1.0, d) * math.pi) * 0.5
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=True, sharp_angle=89)


def tuft(base, d, length, width, mat, side=(0, 1, 0), flat=0.45):
    """날카로운 털 다발: 납작한 삼각 덩이 (그래픽한 쐐기)."""
    b = V(*base); d = V(*d).normalized()
    s = V(*side)
    if abs(s.dot(d)) > 0.95:
        s = V(1, 0, 0)
    s = (s - d * s.dot(d)).normalized()
    t = d.cross(s).normalized()
    pts = [b + s * width, b - s * width, b + t * width * flat, b - t * width * flat,
           b + d * length * 0.55 + s * width * 0.35, b + d * length]
    return hull(pts, mat, smooth=False, name='tuft')


def lock(base, d, length, width, mat, nrm=(0, 0, 1), droop=0.25, thin=0.38):
    """털 타래: base 에서 d 쪽으로 휘며 끝이 뾰족한 납작한 덩이 (몸 겉에 눕는 털)."""
    b = V(*base); d = V(*d).normalized(); nv = V(*nrm).normalized()
    side = d.cross(nv)
    if side.length < 1e-3:
        side = V(0, 1, 0)
    mid = b + d * length * 0.5 + nv * width * 0.3
    tipp = b + d * length - nv * length * droop
    return tube([tuple(b), tuple(mid), tuple(tipp)], [width, width * 0.7, 0.006], mat, n=7, sq=(1.0, thin),
                up=tuple(side.normalized()), soft=2, name='lock')


# ===================================================================== 현대 권총
def arm_pistol():
    gun = toon('gun', '#69788a', light='#a9b6c6', metal=True, spec=0.7)
    poly = toon('poly', '#3c424d', light='#646d7c')
    polyd = toon('polyd', '#272b33', light='#454b57')
    acc = toon('acc', '#e8792c', light='#ffb15e', spec=0.3)
    steel = toon('steel', '#8d96a3', light='#d3dae3', metal=True, spec=0.9)
    bore = toon('bore', '#0d0f13', ao=False)
    # 슬라이드: 앞이 비스듬히 깎인 긴 덩이 (윗면 모따기)
    prism([(-0.62, 0.0), (0.66, 0.0), (0.7, 0.05), (0.7, 0.13), (0.6, 0.2), (-0.58, 0.2), (-0.64, 0.15)],
          0.2, gun, bevel=0.022)
    # 슬라이드 위 모따기 띠 (밝은 쇠)
    prism([(-0.56, 0.2), (0.58, 0.2), (0.54, 0.23), (-0.52, 0.23)], 0.12, steel, bevel=0.01)
    # 뒤 톱니 (가는 홈)
    for i in range(6):
        box((0.018, 0.02, 0.13), (-0.5 + i * 0.045, -0.1, 0.1), mat=polyd, bevel=0, outline=False)
    # 배출구 + 주황 줄
    box((0.22, 0.02, 0.07), (0.06, -0.1, 0.14), mat=polyd, bevel=0.004)
    box((0.62, 0.016, 0.022), (0.2, -0.105, 0.045), mat=acc, bevel=0, outline=False)
    # 가늠자 · 가늠쇠
    box((0.07, 0.09, 0.05), (-0.52, 0, 0.255), mat=polyd, bevel=0.008)
    box((0.05, 0.04, 0.05), (0.58, 0, 0.25), mat=acc, bevel=0.008)
    # 총구 + 총열 끝
    cyl(0.052, 0.04, (0.71, 0, 0.1), axis='X', mat=steel, n=12)
    cyl(0.032, 0.03, (0.725, 0, 0.1), axis='X', mat=bore, n=10, outline=False)
    # 몸 (프레임) + 레일
    prism([(-0.5, 0.0), (0.6, 0.0), (0.62, -0.05), (0.56, -0.12), (0.12, -0.12), (0.02, -0.07), (-0.36, -0.07),
           (-0.48, -0.05)], 0.17, poly, bevel=0.015)
    for i in range(3):
        box((0.05, 0.02, 0.03), (0.3 + i * 0.09, -0.087, -0.085), mat=polyd, bevel=0, outline=False)
    # 손잡이 (비스듬히, 아래가 조금 넓음) + 결 판 + 탄창 바닥판
    prism([(-0.36, -0.06), (-0.12, -0.06), (-0.22, -0.66), (-0.5, -0.7), (-0.52, -0.6)], 0.18, poly, bevel=0.03)
    prism([(-0.33, -0.12), (-0.17, -0.12), (-0.25, -0.58), (-0.46, -0.6)], 0.02, polyd, y=-0.092, bevel=0.006)
    for i in range(5):
        z = -0.18 - i * 0.085
        box((0.13, 0.012, 0.012), (-0.27 - i * 0.017, -0.104, z), rot=(0, 10, 0), mat=poly, bevel=0, outline=False)
    prism([(-0.24, -0.66), (-0.5, -0.71), (-0.52, -0.77), (-0.22, -0.72)], 0.19, acc, bevel=0.012)
    # 방아쇠울 + 방아쇠
    tube(bez((0.12, 0, -0.1), (0.13, 0, -0.32), (-0.13, 0, -0.27), 8), [0.024] * 9, poly, n=6, sq=(1, 1.6),
         name='guard')
    tube(bez((-0.0, 0, -0.08), (-0.05, 0, -0.17), (-0.02, 0, -0.24), 4), [0.026, 0.022, 0.018, 0.015, 0.012],
         steel, n=6, name='trigger')
    # 공이치기 뒤 꼬리 (비버테일)
    prism([(-0.5, -0.02), (-0.36, -0.06), (-0.4, 0.0)], 0.14, poly, bevel=0.01)


# ===================================================================== 늑대
def arm_su_wolf():
    fur = toon('fur', '#7c8796', light='#b5c0cd', soft=1)
    furd = toon('furd', '#4a5260', light='#6f7a8a', soft=1)
    fure = toon('fure', '#3b424e', light='#59636f')
    pale = toon('pale', '#c6ccd3', light='#eef1f4', soft=1)
    paled = toon('paled', '#a7afb9', light='#d8dde3')
    nose = toon('nose', '#16181c', spec=0.6)
    maw = toon('maw', '#6a1e22', light='#9a3a36')
    fang = toon('fang', '#ece4d2', light='#ffffff', spec=0.4)
    claw = toon('claw', '#1c1e22', spec=0.5)
    eye = glow('eye', '#ffb21e', core='#fff2b0')
    # 먼 다리
    tube([(0.4, 0.15, 0.8), (0.5, 0.17, 0.44), (0.54, 0.18, 0.14), (0.64, 0.18, 0.05)],
         [0.14, 0.085, 0.058, 0.052], furd, n=10, soft=3, name='leg')
    spike((0.62, 0.18, 0.05), (0.78, 0.18, 0.02), 0.062, furd, n=6)
    tube([(-0.6, 0.15, 0.82), (-0.44, 0.17, 0.48), (-0.66, 0.18, 0.2), (-0.6, 0.18, 0.05)],
         [0.17, 0.095, 0.058, 0.052], furd, n=10, soft=3, name='leg')
    spike((-0.6, 0.18, 0.05), (-0.45, 0.18, 0.02), 0.062, furd, n=6)
    # 꼬리: 굵은 붓, 아래로 늘어짐
    tp = bez((-0.82, 0, 0.98), (-1.2, 0, 0.92), (-1.36, 0, 0.56), 7)
    tube(tp, [0.08, 0.12, 0.15, 0.16, 0.15, 0.12, 0.08, 0.02], fur, n=12, sq=(0.8, 1.0), name='tail')
    tuft((-1.3, 0, 0.66), (-0.35, 0, -1), 0.26, 0.08, furd, side=(1, 0, 0))
    for p in tp[2:6:2]:
        tuft(tuple(p), (-0.5, 0, 0.6), 0.2, 0.07, furd, side=(1, 0, 0))
    # 몸: 높은 어깨 · 깊은 가슴 · 들린 배
    secs = [((-0.88, 0, 0.88), 0.12, 0.13), ((-0.68, 0, 0.9), 0.19, 0.2), ((-0.38, 0, 0.9), 0.19, 0.18),
            ((-0.08, 0, 0.94), 0.21, 0.23), ((0.2, 0, 1.0), 0.25, 0.31), ((0.42, 0, 1.02), 0.26, 0.32),
            ((0.6, 0, 0.96), 0.2, 0.25), ((0.7, 0, 0.9), 0.12, 0.15)]
    loft(secs, fur, n=14, smooth=True)
    # 등 짙은 안장: 몸 등선 위로 살짝 솟음
    loft([((x, 0, z + rb * 0.6), ra * 0.72, rb * 0.52) for (x, y, z), ra, rb in secs[:-1]], furd, n=12,
         smooth=True)
    # 가슴 밝은 털
    loft([((0.44, -0.02, 0.84), 0.17, 0.16), ((0.6, -0.02, 0.8), 0.17, 0.18), ((0.74, -0.02, 0.84), 0.11, 0.13)],
         pale, n=12, smooth=True)
    # 목 · 머리 (낮게 앞으로)
    tube([(0.5, 0, 1.02), (0.76, 0, 0.94), (0.96, 0, 0.86)], [0.25, 0.21, 0.17], fur, n=14, name='neck')
    before = snap()
    chunk((1.03, 0, 0.85), (0.27, 0.25, 0.22), fur, rot=(0, 10, 0), top=(0.7, 0.75), bot=(0.95, 0.9),
          smooth=True)
    hull([(0.96, -0.12, 0.95), (0.96, 0.12, 0.95), (1.15, -0.09, 0.91), (1.15, 0.09, 0.91), (1.06, 0, 0.99),
          (0.98, 0, 1.0)], fur, smooth=True, name='brow')
    tube([(1.1, 0, 0.87), (1.3, 0, 0.81), (1.48, 0, 0.76)], [0.095, 0.07, 0.048], fur, n=10, sq=(1.0, 0.85),
         name='snout')
    ball((1.5, 0, 0.775), 0.042, nose, n=8, rings=5, sq=(1, 1.1, 0.8))
    tube([(1.06, 0, 0.73), (1.22, 0, 0.63), (1.38, 0, 0.56)], [0.07, 0.055, 0.035], paled, n=9, sq=(1.0, 0.8),
         name='jaw')
    hull([(1.08, -0.06, 0.79), (1.08, 0.06, 0.79), (1.45, -0.03, 0.745), (1.45, 0.03, 0.745),
          (1.36, -0.03, 0.58), (1.36, 0.03, 0.58), (1.12, 0, 0.69)], maw, smooth=True, name='maw')
    for y in (-0.05, 0.05):
        spike((1.4, y, 0.755), (1.42, y, 0.63), 0.022, fang, n=6, bend=(1.43, y, 0.69))
        spike((1.31, y, 0.61), (1.31, y, 0.71), 0.018, fang, n=6)
    for x in (1.2, 1.27, 1.34):
        spike((x, -0.055, 0.77), (x + 0.005, -0.055, 0.72), 0.011, fang, n=4)
    for y in (-0.1, 0.1):           # 귀: 높고 뾰족, 뒤로 조금 젖힘
        hull([(1.04, y - 0.03, 0.95), (0.88, y + 0.03, 0.95), (0.96, y * 1.25, 0.98), (0.95, y * 0.8, 0.99),
              (0.9, y * 1.2, 1.3)], furd, name='ear')
        hull([(1.0, y * 1.2 - 0.012, 0.98), (0.92, y * 1.2 - 0.012, 0.98), (0.915, y * 1.22 - 0.012, 1.2)], fure,
             name='earin', outline=False)
    for y in (-0.12, 0.12):         # 눈: 짧은 아몬드
        hull([(1.08, y * 1.02, 0.885), (1.14, y * 0.97, 0.902), (1.15, y * 0.97, 0.888), (1.09, y * 1.02, 0.87)],
             eye, name='eye')
    for y in (-1, 1):               # 볼 털: 뒤로 뻗는 쐐기
        tuft((1.0, 0.12 * y, 0.79), (-0.8, 0.35 * y, -0.35), 0.22, 0.065, pale, side=(0, 0, 1))
    grow(before, (0.96, 0, 0.86), 1.45)
    # 갈기: 목을 두르는 겹친 털 타래 (뒤로 흐름, 등 쪽 짙게 · 아래 밝게)
    import random
    rnd = random.Random(3)
    for ring in range(3):
        t = 0.15 + ring * 0.32
        cx = 0.5 + (0.96 - 0.5) * t
        cz = 1.02 + (0.86 - 1.02) * t
        r = 0.25 + (0.17 - 0.25) * t + 0.02
        for k in range(8):
            ang = math.radians(-150 + k * 25 + rnd.uniform(-6, 6) + ring * 8)
            nr = V(0, math.sin(ang), math.cos(ang))
            base = V(cx, 0, cz) + nr * r
            d = V(-1.0, 0, 0) + nr * 0.45
            m = furd if math.cos(ang) > 0.55 else (pale if math.cos(ang) < -0.35 else fur)
            L = 0.42 + 0.08 * ring + rnd.uniform(0, 0.08)
            lock(tuple(base), tuple(d), L, 0.11, m, nrm=tuple(nr), droop=0.18)
    # 등 갈기 (어깨 -> 허리, 짧아짐)
    for i, (x, z) in enumerate(((0.3, 1.32), (0.12, 1.26), (-0.08, 1.18), (-0.3, 1.1))):
        for sg in (-1, 1):
            lock((x, sg * 0.05, z), (-1, sg * 0.3, 0.25), 0.34 - i * 0.05, 0.09, furd, nrm=(0, sg * 0.5, 1),
                 droop=0.2)
    for i, x in enumerate((0.14, -0.1, -0.34)):     # 배 아래 털
        tuft((x, -0.05, 0.74 + i * 0.03), (-0.5, 0, -1), 0.16, 0.06, fur)
    # 가까운 다리 (어깨 · 허벅지 덩이 먼저)
    ball((0.44, -0.16, 0.9), 0.2, fur, n=12, rings=8, sq=(0.9, 0.55, 1.25))
    ball((-0.56, -0.15, 0.86), 0.23, fur, n=12, rings=8, sq=(1.25, 0.6, 1.05))
    tube([(0.42, -0.17, 0.88), (0.54, -0.2, 0.46), (0.62, -0.21, 0.16), (0.72, -0.21, 0.05)],
         [0.17, 0.11, 0.068, 0.058], fur, n=12, soft=3, name='leg')
    spike((0.7, -0.21, 0.05), (0.86, -0.21, 0.02), 0.066, fur, n=6)
    for k in (-1, 0, 1):
        spike((0.86, -0.21 + k * 0.035, 0.035), (0.92, -0.21 + k * 0.035, -0.0), 0.014, claw, n=4)
    tube([(-0.58, -0.16, 0.86), (-0.38, -0.19, 0.5), (-0.62, -0.2, 0.2), (-0.54, -0.2, 0.05)],
         [0.22, 0.12, 0.068, 0.058], fur, n=12, soft=3, name='leg')
    spike((-0.54, -0.2, 0.05), (-0.38, -0.2, 0.02), 0.066, fur, n=6)
    tuft((-0.56, -0.22, 0.84), (-0.6, -0.2, -0.6), 0.26, 0.08, furd)


# ===================================================================== 드레이크
def _foot(c, fwd, mat, claw, toes=3, s=1.0):
    c = V(*c)
    ball(tuple(c + V(0.02, 0, 0.01)), 0.1 * s, mat, n=10, rings=6, sq=(1.3, 0.85, 0.55))
    for k in range(toes):
        y = (k - (toes - 1) / 2) * 0.06 * s
        b = c + V(0.08 * s * fwd, y, -0.02)
        spike(tuple(b), tuple(b + V(0.13 * s * fwd, y * 0.4, -0.06 * s)), 0.028 * s, claw, n=5,
              bend=tuple(b + V(0.09 * s * fwd, y * 0.3, 0.03 * s)))


def _wing(sh, el, wr, tips, back, mem, bone, claw, bulge, nrm):
    tube([sh, el, wr], [0.075, 0.058, 0.045], bone, n=8, name='wbone')
    spike(wr, tuple(V(*wr) + V(0.06, 0, 0.16)), 0.035, claw, n=5, bend=tuple(V(*wr) + V(0.0, 0, 0.12)))
    W = V(*wr)
    outline = []
    pts = [V(*t) for t in tips] + [V(*back)]
    for i, t in enumerate(tips):
        T = V(*t)
        mid = W.lerp(T, 0.5) + (T - W).cross(V(0, 1, 0)).normalized() * 0.04
        tube([tuple(W), tuple(mid), tuple(T)], [0.03, 0.022, 0.007], bone, n=6, name='finger')
        outline.append(T)
        nxt = pts[i + 1]
        for f in (0.2, 0.4, 0.6, 0.8):
            q = T.lerp(nxt, f)
            sc = 0.24 * math.sin(f * math.pi) + 0.03
            outline.append(q.lerp(W, sc))
    outline.append(V(*back))
    outline += [V(*back).lerp(V(*sh), 0.5), V(*sh), V(*el)]
    sheet([tuple(p) for p in outline], tuple(W), mem, name='membrane', bulge=bulge, normal=nrm)


def arm_dragon():
    body = toon('body', '#2f6b70', light='#5fa3a2', spec=0.25, soft=1)
    bodyd = toon('bodyd', '#244f57', light='#3f7a80', soft=1)
    plate = toon('plate', '#d2b27a', light='#f2dcaa', soft=1)
    mem = toon('mem', '#b4532f', light='#e08a50', ao=False)
    mem_in = toon('mem_in', '#8e3f2a', light='#c06a42', ao=False)
    horn = toon('horn', '#d8ccb0', light='#fbf2dc', spec=0.3)
    claw = toon('claw', '#1d2226', spec=0.5)
    spk = toon('spk', '#1f3f46', light='#36646c')
    maw = toon('maw', '#4a1418', ao=False)
    tooth = toon('tooth', '#f0e8d4', spec=0.3)
    eye = glow('eye', '#ffcf3a', core='#fffbd0')
    # ---- 먼 날개
    _wing((0.05, 0.22, 1.28), (-0.05, 0.42, 1.85), (0.3, 0.55, 2.6),
          [(0.75, 0.62, 3.0), (1.3, 0.66, 2.8), (1.6, 0.6, 2.3)], (0.15, 0.3, 1.25),
          mem_in, bodyd, claw, 0.1, (0, 1, 0))
    # ---- 먼 다리
    tube([(-0.5, 0.22, 0.84), (-0.28, 0.27, 0.5), (-0.55, 0.28, 0.24), (-0.45, 0.28, 0.08)],
         [0.17, 0.1, 0.07, 0.06], bodyd, n=10, soft=3, name='leg')
    _foot((-0.38, 0.28, 0.06), 1, bodyd, claw)
    tube([(0.32, 0.24, 1.0), (0.24, 0.27, 0.6), (0.42, 0.28, 0.26), (0.5, 0.28, 0.08)],
         [0.14, 0.09, 0.065, 0.06], bodyd, n=10, soft=3, name='leg')
    _foot((0.56, 0.28, 0.06), 1, bodyd, claw)
    # ---- 꼬리 (길게 휘어 올라감) + 끝 칼날
    tp = [(-0.8, 0, 0.8), (-1.1, 0, 0.6), (-1.42, -0.05, 0.42), (-1.75, -0.12, 0.38), (-2.02, -0.2, 0.5),
          (-2.18, -0.26, 0.72), (-2.22, -0.28, 0.92)]
    tube(tp, [0.16, 0.12, 0.095, 0.07, 0.052, 0.04, 0.02], body, n=12, soft=3, name='tail')
    for i in range(len(tp) - 2):
        a, b = V(*tp[i]), V(*tp[i + 1])
        p = a
        r = [0.16, 0.12, 0.095, 0.07, 0.052][i]
        d = (b - a).normalized()
        up = (V(0, 0, 1) - d * d.z).normalized()
        spike(tuple(p + up * r * 0.8), tuple(p + up * r * 2.0 - d * r * 1.3), r * 0.4, spk, n=4)
    tip = V(*tp[-1])
    slab([(tip.x, tip.z - 0.06), (tip.x - 0.16, tip.z + 0.04), (tip.x - 0.06, tip.z + 0.1),
          (tip.x - 0.02, tip.z + 0.36), (tip.x + 0.04, tip.z + 0.12), (tip.x + 0.14, tip.z + 0.06)], 0.05, spk,
         y=tip.y, inset=0.45, name='tailblade')
    # ---- 몸통 + 배판
    secs = [((-0.95, 0, 0.8), 0.14, 0.15), ((-0.7, 0, 0.82), 0.23, 0.25), ((-0.35, 0, 0.88), 0.27, 0.3),
            ((0.0, 0, 0.98), 0.29, 0.35), ((0.28, 0, 1.1), 0.27, 0.33), ((0.48, 0, 1.22), 0.2, 0.22)]
    loft(secs, body, n=14, smooth=True, name='torso')
    loft([((x, y - 0.05, z - rb * 0.2), ra * 0.95, rb * 0.9) for (x, y, z), ra, rb in secs[1:]], plate, n=14,
         smooth=True, name='belly')
    # 배판 마디 (가는 홈)
    for x in (-0.55, -0.35, -0.15, 0.05, 0.22):
        box((0.012, 0.36, 0.02), (x, -0.08, 0.6 + (x + 0.6) * 0.18), rot=(0, -20, 0), mat=bodyd, bevel=0,
            outline=False)
    # ---- 목 + 목 앞 비늘 띠
    npts = [(0.4, 0, 1.12), (0.6, 0, 1.38), (0.66, 0, 1.66), (0.7, 0, 1.88), (0.84, 0, 2.02)]
    tube(npts, [0.22, 0.17, 0.14, 0.125, 0.115], body, n=14, soft=3, name='neck')
    tube([(x + 0.06, y, z - 0.01) for x, y, z in npts[:-1]], [0.18, 0.135, 0.105, 0.09], plate, n=12, soft=3,
         sq=(0.75, 1.0), name='throat')
    # 등 가시 (목 -> 등): 짙은 판 가시
    for p, d, s in (((0.64, 0, 1.95), (-0.8, 0, 0.5), 0.08),
                    ((0.56, 0, 1.74), (-0.9, 0, 0.4), 0.09), ((0.46, 0, 1.5), (-0.9, 0, 0.5), 0.1),
                    ((0.26, 0, 1.38), (-0.6, 0, 0.8), 0.11), ((0.0, 0, 1.3), (-0.6, 0, 0.8), 0.12),
                    ((-0.3, 0, 1.15), (-0.6, 0, 0.8), 0.11), ((-0.58, 0, 1.04), (-0.7, 0, 0.7), 0.09)):
        P = V(*p); D = V(*d).normalized()
        hull([tuple(P + V(0.07, 0.025, -0.02)), tuple(P + V(0.07, -0.025, -0.02)),
              tuple(P + V(-0.07, 0.025, -0.04)), tuple(P + V(-0.07, -0.025, -0.04)), tuple(P + D * s * 2.0)],
             spk, name='fin')
    # ---- 머리: 길고 각진 쐐기
    before = snap()
    loft([((0.74, 0, 2.04), 0.08, 0.08), ((0.8, 0, 2.05), 0.115, 0.105), ((0.92, 0, 2.06), 0.12, 0.1),
          ((1.04, 0, 2.03), 0.092, 0.08), ((1.16, 0, 2.0), 0.07, 0.065), ((1.27, 0, 1.98), 0.06, 0.055),
          ((1.33, 0, 1.97), 0.042, 0.04)], body, n=12, smooth=True, name='skull')
    for y in (-0.105, 0.105):
        hull([(0.86, y, 2.14), (1.05, y * 0.85, 2.12), (1.04, y * 1.12, 2.08), (0.88, y * 1.2, 2.09),
              (0.95, y, 2.17)], bodyd, name='brow')
    loft([((0.78, 0, 1.94), 0.09, 0.055), ((0.92, 0, 1.88), 0.085, 0.045), ((1.08, 0, 1.83), 0.065, 0.036),
          ((1.24, 0, 1.79), 0.042, 0.028), ((1.28, 0, 1.785), 0.028, 0.018)], bodyd, n=10, smooth=True, name='jaw')
    hull([(0.86, -0.075, 1.94), (0.86, 0.075, 1.94), (1.28, -0.042, 1.95), (1.28, 0.042, 1.95),
          (1.22, -0.038, 1.83), (1.22, 0.038, 1.83)], maw, name='maw')
    for i in range(4):
        x = 1.0 + i * 0.075
        spike((x, -0.062 + i * 0.004, 1.95), (x + 0.01, -0.062 + i * 0.004, 1.895), 0.014, tooth, n=4)
    # 뿔: 뒤로 길게 휜 한 쌍 + 짧은 뺨 가시
    for y in (-1, 1):
        spike((0.84, 0.08 * y, 2.12), (0.56, 0.15 * y, 2.44), 0.05, horn, n=7, bend=(0.62, 0.1 * y, 2.2))
        spike((0.82, 0.1 * y, 1.95), (0.6, 0.18 * y, 1.88), 0.032, horn, n=5)
    for y in (-0.115, 0.115):
        hull([(0.92, y * 1.06, 2.09), (1.04, y * 0.86, 2.11), (1.06, y * 0.84, 2.08), (0.93, y * 1.04, 2.06),
              (0.98, y * 1.03, 2.1)], eye, name='eye')
    grow(before, (0.82, 0, 2.0), 1.35)
    # ---- 가까운 다리
    ball((-0.52, -0.24, 0.74), 0.24, body, n=12, rings=8, sq=(1.35, 0.55, 1.0))
    tube([(-0.45, -0.28, 0.74), (-0.26, -0.3, 0.46), (-0.52, -0.3, 0.22), (-0.42, -0.3, 0.07)],
         [0.17, 0.1, 0.07, 0.06], body, n=12, soft=3, name='leg')
    _foot((-0.36, -0.3, 0.06), 1, body, claw)
    ball((0.3, -0.25, 0.98), 0.18, body, n=12, rings=8, sq=(1.0, 0.6, 1.2))
    tube([(0.32, -0.26, 1.0), (0.24, -0.29, 0.6), (0.42, -0.3, 0.26), (0.5, -0.3, 0.08)],
         [0.16, 0.1, 0.07, 0.06], body, n=12, soft=3, name='leg')
    _foot((0.57, -0.3, 0.06), 1, body, claw)
    # ---- 가까운 날개 (뒤 · 위로 크게)
    _wing((0.05, -0.26, 1.3), (-0.22, -0.5, 1.84), (0.12, -0.64, 2.6),
          [(-0.55, -0.74, 2.82), (-1.25, -0.76, 2.5), (-1.8, -0.7, 1.88), (-1.85, -0.52, 1.2)],
          (-0.7, -0.28, 0.96), mem, bodyd, claw, 0.1, (0, -1, 0))


# ===================================================================== 미니건
def arm_minigun():
    gun = toon('gun', '#5f6a7a', light='#9ba7b8', metal=True, spec=0.6)
    gund = toon('gund', '#383e49', light='#5d6573', metal=True, spec=0.4)
    steel = toon('steel', '#9aa4b0', light='#dfe6ee', metal=True, spec=0.9)
    yel = toon('yel', '#e7b02f', light='#ffd970')
    brass = toon('brass', '#c99a3c', light='#f6d27a', metal=True, spec=0.8)
    bore = toon('bore', '#0c0e12', ao=False)
    # 뒤 몸통: 모따기 상자 (옆 판 하나 더)
    prism([(-0.95, 0.24), (-0.1, 0.24), (0.04, 0.12), (0.04, -0.16), (-0.08, -0.26), (-0.95, -0.26),
           (-1.02, -0.18), (-1.02, 0.17)], 0.46, gun, bevel=0.03)
    prism([(-0.86, 0.16), (-0.16, 0.16), (-0.08, 0.08), (-0.08, -0.16), (-0.86, -0.16)], 0.03, gund, y=-0.24,
          bevel=0.008)
    # 노란 경고 띠 (옆 판 위 비스듬 줄)
    for i in range(3):
        x = -0.78 + i * 0.12
        prism([(x, -0.14), (x + 0.05, -0.14), (x + 0.13, 0.0), (x + 0.08, 0.0)], 0.012, yel, y=-0.258, bevel=0,
              outline=False)
    # 뒤 모터
    cyl(0.2, 0.2, (-1.1, 0, 0.0), axis='X', mat=gund, n=12, smooth=False, bevel=0.012)
    cyl(0.12, 0.12, (-1.24, 0, 0.0), axis='X', mat=steel, n=12, smooth=False, bevel=0.01)
    # 총열 다발 (여섯) + 가운데 축
    for i in range(6):
        a = 2 * math.pi * i / 6 + math.pi / 6
        cyl(0.052, 1.36, (0.72, math.cos(a) * 0.15, math.sin(a) * 0.15), axis='X', mat=steel, n=10)
    cyl(0.06, 1.3, (0.7, 0, 0), axis='X', mat=gund, n=8)
    # 총열 죔쇠: 뒤 굵은 통 · 가운데 · 앞 고리
    cyl(0.27, 0.2, (0.13, 0, 0), axis='X', mat=gun, n=12, smooth=False, bevel=0.015)
    cyl(0.235, 0.07, (0.7, 0, 0), axis='X', mat=gund, n=12, smooth=False, bevel=0.01)
    cyl(0.235, 0.1, (1.36, 0, 0), axis='X', mat=gun, n=12, smooth=False, bevel=0.012)
    for i in range(6):
        a = 2 * math.pi * i / 6 + math.pi / 6
        cyl(0.034, 0.02, (1.415, math.cos(a) * 0.15, math.sin(a) * 0.15), axis='X', mat=bore, n=8, outline=False)
    # 위 손잡이
    tube([(-0.78, 0, 0.24), (-0.72, 0, 0.44), (-0.26, 0, 0.44), (-0.2, 0, 0.24)], [0.04] * 4, gund, n=8,
         soft=2, name='handle')
    # 뒤 쥐는 손잡이 (아래)
    prism([(-0.9, -0.24), (-0.72, -0.24), (-0.78, -0.6), (-0.95, -0.6)], 0.14, gund, bevel=0.02)
    # 탄약 상자 + 노란 띠 + 탄띠 (놋쇠 탄 줄)
    box((0.46, 0.34, 0.36), (-0.3, -0.04, -0.54), mat=gun, bevel=0.025)
    box((0.48, 0.36, 0.05), (-0.3, -0.04, -0.39), mat=gund, bevel=0.01)
    box((0.46, 0.012, 0.06), (-0.3, -0.216, -0.6), mat=yel, bevel=0, outline=False)
    # 탄띠: 상자에서 몸통 옆으로 휘어 오르는 놋쇠 탄 줄
    belt = bez((-0.1, -0.2, -0.42), (0.12, -0.26, -0.3), (0.06, -0.26, -0.1), 7)
    for p in belt:
        cyl(0.034, 0.17, tuple(p), axis='Y', mat=brass, n=8, smooth=False, bevel=0.006)
        cyl(0.02, 0.06, (p.x + 0.07, p.y, p.z), axis='X', mat=brass, n=6, outline=False)


# ===================================================================== 궤도 레이저 위성
def arm_satellite_laser():
    wht = toon('wht', '#cfd5dc', light='#f4f6f8', spec=0.3)
    gold = toon('gold', '#c9932e', light='#f3cd6c', metal=True, spec=0.8)
    goldd = toon('goldd', '#9a6a1e', light='#c99a40')
    gun = toon('gun', '#5a6676', light='#97a3b4', metal=True, spec=0.6)
    gund = toon('gund', '#353c47', light='#59616e', metal=True, spec=0.4)
    cell = toon('cell', '#2a4a9a', light='#5a86d6', shadow='#1a2c62', spec=0.7, glint='#b4dcff')
    lens = glow('lens', '#2ad8f0', core='#e6ffff')
    ring = glow('ring', '#1aa6c8')
    # 몸통: 굵은 육각 기둥 (금박) + 흰 머리 판
    cyl(0.36, 0.66, (-0.2, 0, 0), axis='X', mat=gold, n=6, smooth=False, bevel=0.02)
    cyl(0.39, 0.1, (0.15, 0, 0), axis='X', mat=wht, n=6, smooth=False, bevel=0.015)
    cyl(0.39, 0.1, (-0.55, 0, 0), axis='X', mat=wht, n=6, smooth=False, bevel=0.015)
    for x in (-0.38, -0.2, -0.02):
        cyl(0.365, 0.015, (x, 0, 0), axis='X', mat=goldd, n=6, smooth=False, outline=False)
    # 레이저 포: 통 -> 냉각 지느러미 -> 나팔 -> 렌즈
    cyl(0.22, 0.34, (0.36, 0, 0), axis='X', mat=gun, n=12, smooth=False, bevel=0.012)
    for i in range(4):
        cyl(0.28, 0.035, (0.27 + i * 0.07, 0, 0), axis='X', mat=gund, n=12, smooth=False, bevel=0.004)
    loft([((0.52, 0, 0), 0.21, 0.21), ((0.66, 0, 0), 0.27, 0.27), ((0.82, 0, 0), 0.3, 0.3)], wht, n=16,
         smooth=False, bevel=0.01)
    loft([((0.82, 0, 0), 0.32, 0.32), ((0.89, 0, 0), 0.32, 0.32)], gun, n=16, bevel=0.008)
    cyl(0.25, 0.02, (0.9, 0, 0), axis='X', mat=lens, n=16, smooth=False, outline=False)
    cyl(0.29, 0.012, (0.896, 0, 0), axis='X', mat=ring, n=16, smooth=False, outline=False)
    cyl(0.16, 0.012, (0.912, 0, 0), axis='X', mat=ring, n=16, smooth=False, outline=False)
    cyl(0.13, 0.012, (0.916, 0, 0), axis='X', mat=glow('lensc', '#f4ffff'), n=16, smooth=False, outline=False)
    # 뒤 엔진 · 접시 안테나
    cyl(0.16, 0.14, (-0.68, 0, 0), axis='X', r2=0.11, mat=gund, n=10)
    limb((-0.22, 0, 0.32), (-0.22, 0, 0.52), 0.025, 0.025, gund, n=6)
    cyl(0.04, 0.1, (-0.22, 0, 0.56), r2=0.22, mat=wht, n=12, smooth=False)
    limb((-0.22, 0, 0.59), (-0.22, 0, 0.76), 0.018, 0.006, gund, n=4)
    # 태양판: 위 · 아래 (넓고 짧게), 칸마다 따로
    for s in (-1, 1):
        limb((-0.2, 0, s * 0.3), (-0.2, 0, s * 0.48), 0.03, 0.03, gund, n=6)
        box((0.12, 0.12, 0.08), (-0.2, 0, s * 0.48), mat=gun, bevel=0.01)
        z0 = s * 0.54
        box((0.86, 0.045, 0.66), (-0.2, 0, z0 + s * 0.33), mat=gund, bevel=0.008)
        for r_ in range(2):
            for c_ in range(3):
                box((0.255, 0.03, 0.29), (-0.2 + (c_ - 1) * 0.272, -0.014, z0 + s * (0.17 + r_ * 0.31)),
                    mat=cell, bevel=0.004, outline=False)
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH':
            ob.data.transform(Matrix.Rotation(math.radians(-28), 4, 'Z'))
            ob.data.transform(Matrix.Rotation(math.radians(-12), 4, 'Y'))


# ===================================================================== 수송 장갑차
def arm_c_bus():
    """수송 장갑차: 8륜 APC (길고 낮은 차체 · 비스듬한 앞 장갑 · 바퀴 윗부분을 덮는 옆 치마 · 원격 포탑)."""
    sand = toon('sand', '#b3a07a', light='#ddcca4', shadow='#6f6350')
    sandd = toon('sandd', '#8c7c5c', light='#b2a27e', shadow='#564b3a')
    gun = toon('gun', '#4f5764', light='#8994a4', metal=True, spec=0.6)
    tyre = toon('tyre', '#2a2d33', light='#474c55')
    hub = toon('hub', '#6d7480', light='#a9b1bd', metal=True, spec=0.5)
    acc = toon('acc', '#e8792c', light='#ffb15e')
    glass = glow('glass', '#5fd4e8', core='#d8fbff')
    lamp = glow('lamp', '#ffd27a', core='#fffbe8')
    # 차체: 옆 윤곽 (길고 낮게, 앞 비스듬 장갑 두 단 · 뒤 수직 문)
    prism([(-1.35, 0.26), (1.05, 0.26), (1.32, 0.44), (1.12, 0.68), (0.55, 0.76), (-1.3, 0.76), (-1.38, 0.66)],
          0.8, sand, bevel=0.03)
    # 옆 치마 장갑 (바퀴 윗부분을 덮음) + 위 턱
    for y in (-0.46, 0.46):
        prism([(-1.3, 0.3), (1.08, 0.3), (1.2, 0.42), (1.08, 0.6), (-1.3, 0.6)], 0.06, sandd, y=y, bevel=0.012)
    box((2.36, 0.08, 0.03), (-0.12, -0.47, 0.6), mat=sand, bevel=0.006)
    # 볼트 줄 · 옆 문 · 주황 표지
    for i in range(8):
        cyl(0.014, 0.02, (-1.2 + i * 0.32, -0.495, 0.34), axis='Y', mat=sand, n=6, smooth=False, outline=False)
    box((0.34, 0.02, 0.2), (-0.78, -0.49, 0.46), mat=sand, bevel=0.006)
    box((0.14, 0.012, 0.045), (0.6, -0.494, 0.5), mat=acc, bevel=0, outline=False)
    # 앞 관측창 + 전조등
    prism([(0.7, 0.66), (1.0, 0.63), (1.06, 0.6), (0.74, 0.64)], 0.46, glass, bevel=0, outline=False)
    for y in (-0.28, 0.28):
        box((0.05, 0.1, 0.06), (1.24, y, 0.42), mat=lamp, bevel=0.006)
    # 지붕: 해치 · 원격 포탑 · 안테나
    box((0.4, 0.36, 0.05), (-0.65, 0.0, 0.785), mat=sandd, bevel=0.01)
    cyl(0.17, 0.08, (0.15, 0, 0.8), mat=gun, n=10, smooth=False, bevel=0.01)
    box((0.32, 0.22, 0.16), (0.16, 0, 0.92), mat=sandd, bevel=0.02, taper=(0.85, 0.9))
    cyl(0.03, 0.6, (0.6, 0, 0.94), axis='X', mat=gun, n=8)
    cyl(0.042, 0.08, (0.9, 0, 0.94), axis='X', mat=gun, n=8)
    box((0.06, 0.08, 0.06), (0.06, -0.13, 1.02), mat=glass, bevel=0.006)
    limb((-0.3, 0.28, 0.76), (-0.42, 0.3, 1.12), 0.01, 0.006, gun, n=4)
    # 바퀴 넷 x 둘 (치마 안쪽)
    for y in (-0.36, 0.36):
        o = 1 if y < 0 else -1
        for x in (-1.02, -0.55, 0.32, 0.8):
            cyl(0.21, 0.16, (x, y, 0.21), axis='Y', mat=tyre, n=16, smooth=False, bevel=0.03)
            cyl(0.1, 0.03, (x, y - 0.08 * o, 0.21), axis='Y', mat=hub, n=8, smooth=False, bevel=0.006)
            cyl(0.032, 0.03, (x, y - 0.1 * o, 0.21), axis='Y', mat=gun, n=6, smooth=False, outline=False)


WEAPONS = {
    'arm_pistol': (arm_pistol, (8, 12), NAVY),
    'arm_su_wolf': (arm_su_wolf, (8, 24), NAVY),
    'arm_dragon': (arm_dragon, (8, 20), NAVY),
    'arm_minigun': (arm_minigun, (12, 18), NAVY),
    'arm_satellite_laser': (arm_satellite_laser, (14, 14), NAVY),
    'arm_c_bus': (arm_c_bus, (14, 26), NAVY),
}
