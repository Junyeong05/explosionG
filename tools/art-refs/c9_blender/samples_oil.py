"""c11 `oil` 샘플: 서양 판타지 형태 언어로 다시 디자인.

- arm_pistol  : 부싯돌 권총 (호두나무 개머리 · 새김 놋쇠 · 나팔 총구, 모험가의 총)
- arm_su_wolf : 다이어 울프 (거대 · 덥수룩 · 상처 · 으르렁, 무거운 어깨)
- arm_dragon  : 서양 드래곤 (네 다리 · 박쥐 날개 · 뿔 머리 · 가시 꼬리 · 배 비늘판, 바위 위에서 몸을 세움)

좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math
import bpy, bmesh
from mathutils import Vector
from rig import toon, glow, box, cyl, prism, slab, hull, limb, chunk, torus, loft, rock, _link, NAVY


def V(*a):
    return Vector(a)


# ---------------------------------------------------------------- 도구
def cr(pts, radii, k=4):
    """Catmull-Rom 으로 점 · 굵기를 고르게 늘림 (각진 관절 없이)."""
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
    """3D 곡선을 따라 굵기가 바뀌는 관 (평행 이동 틀이라 어느 방향이든). soft>0 이면 곡선을 고르게."""
    if soft:
        pts, radii = cr(pts, radii, soft)
    P = [Vector(p) for p in pts]
    T = []
    for i in range(len(P)):
        T.append((P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized())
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
        ring = []
        for k in range(n):
            a = math.pi / n + 2 * math.pi * k / n
            ring.append(bm.verts.new(p + U * math.cos(a) * r * sq[0] + W * math.sin(a) * r * sq[1]))
        rings.append(ring)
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


def grow(before, pivot, s, rot=None):
    """before 뒤에 만든 메시를 pivot 기준으로 s 배 (머리 키우기)."""
    from mathutils import Matrix
    M = Matrix.Translation(V(*pivot)) @ Matrix.Diagonal(Vector((s, s, s, 1))) @ Matrix.Translation(-V(*pivot))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def bez(p0, p1, p2, k=8):
    """2차 베지어 점들."""
    p0, p1, p2 = V(*p0), V(*p1), V(*p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (i / k for i in range(k + 1))]


def spike(base, tip, r, mat, n=5, bend=None, name='spike'):
    """뿔 · 가시 · 발톱: base -> tip, bend 를 주면 휜 원뿔."""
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
    """막 (날개 막): centre 에서 부채꼴로 채운 얇은 면. bulge 로 가운데를 normal 쪽으로 부풀림."""
    bm = bmesh.new()
    c = bm.verts.new(centre)
    vs = [bm.verts.new(p) for p in outline]
    for a, b in zip(vs, vs[1:]):
        bm.faces.new((c, a, b))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
    if bulge:
        nv = Vector(normal)
        cen = Vector(centre)
        rmax = max((Vector(p) - cen).length for p in outline)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for v in bm.verts:
            if v.is_boundary:
                continue
            d = (v.co - cen).length / rmax
            v.co += nv * bulge * math.sin(min(1.0, d) * math.pi) * 0.5
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _link(bm, name, mat, smooth=True, sharp_angle=89)
    return ob


# ===================================================================== 부싯돌 권총
def arm_pistol():
    # 짧고 굵은 모험가 권총: 나팔 총구 · 팔각 숨통 · 새김 자물쇠 · 크게 휜 호두나무 손잡이 + 놋쇠 둥근 개머리
    walnut = toon('walnut', '#6a361a', light='#a8643a', pat='wood', pat_k=0.5, pat_scale=2.4, var=0.22)
    brass = toon('brass', '#b3863a', light='#f2d080', spec=0.9, pat='engrave', pat_k=0.4, pat_scale=12)
    brass2 = toon('brass2', '#a27630', light='#e8c070', spec=0.9)
    steel = toon('steel', '#5f636c', light='#b8bcc4', spec=0.95, var=0.1)
    lockm = toon('lockm', '#7d8188', light='#d0d2d6', spec=0.95, pat='engrave', pat_k=0.5, pat_scale=16)
    dark = toon('dark', '#2a2420', light='#4a4038', spec=0.4)
    flint = toon('flint', '#5d5a55', light='#8a8478', spec=0.3)
    bore = toon('bore', '#0e0a08', rim=0.0)
    # 총열: 팔각 숨통 -> 둥근 총열 -> 나팔 총구
    cyl(0.1, 0.3, (0.02, 0, 0.0), axis='X', mat=steel, n=8, smooth=False, bevel=0.012)
    tube([(0.15, 0, 0.0), (0.5, 0, 0.0), (0.8, 0, 0.0), (0.92, 0, 0.0), (1.0, 0, 0.0), (1.05, 0, 0.0)],
         [0.082, 0.077, 0.074, 0.085, 0.12, 0.145], steel, n=16, name='barrel')
    torus(0.145, 0.024, (1.055, 0, 0), rot=(0, 90, 0), mat=brass2, n=18, m=6)
    cyl(0.118, 0.02, (1.07, 0, 0), axis='X', mat=bore, n=16)
    for x in (0.18, 0.62):
        torus(0.086, 0.02, (x, 0, 0), rot=(0, 90, 0), mat=brass2, n=14, m=5)
    ball((0.86, 0, 0.082), 0.02, brass2, n=8, rings=4)        # 가늠쇠
    # 앞 개머리 (총열 아래) + 놋쇠 코
    prism([(-0.25, -0.02), (0.62, -0.02), (0.68, -0.07), (0.62, -0.14), (-0.2, -0.16)], 0.17, walnut, bevel=0.035)
    cyl(0.072, 0.1, (0.66, 0, -0.08), axis='X', r2=0.06, mat=brass, n=10)
    # 꽂을대 + 고리
    cyl(0.02, 0.7, (0.32, 0, -0.19), axis='X', mat=dark, n=6)
    cyl(0.03, 0.05, (0.67, 0, -0.19), axis='X', mat=brass2, n=8)
    torus(0.034, 0.013, (0.42, 0, -0.19), rot=(0, 90, 0), mat=brass2, n=10, m=4)
    # 손목 · 손잡이: 아래로 크게 휘며 굵어져 둥근 개머리
    gp = bez((-0.15, 0, -0.05), (-0.55, 0, -0.08), (-0.78, 0, -0.56), 10)
    tube(gp, [0.115, 0.108, 0.1, 0.098, 0.1, 0.108, 0.12, 0.135, 0.15, 0.165, 0.172], walnut, n=14,
         sq=(1.0, 0.72), name='grip')
    # 놋쇠 개머리 덮개 (둥근 끝) + 옆 끈
    ball((-0.82, 0, -0.63), 0.17, brass, n=16, rings=9, sq=(0.78, 1.0, 1.0))
    for y in (-0.125, 0.125):
        spike((-0.74, y, -0.53), (-0.55, y * 0.82, -0.3), 0.034, brass2, n=5)
    ball((-0.9, 0, -0.75), 0.04, brass2, n=8, rings=4)
    # 자물쇠 판 (가까운 쪽, 새김 쇠)
    slab([(-0.5, 0.03), (-0.36, 0.07), (0.04, 0.07), (0.1, 0.0), (0.04, -0.08), (-0.36, -0.09), (-0.52, -0.05)],
         0.035, lockm, y=-0.105, inset=0.2)
    slab([(-0.5, 0.0), (-0.3, 0.05), (0.02, 0.04), (-0.3, -0.06)], 0.02, brass, y=0.1, inset=0.2)
    # 공이치기 (백조 목) + 부싯돌 + 물림쇠
    tube(bez((-0.3, -0.135, -0.01), (-0.38, -0.145, 0.17), (-0.2, -0.145, 0.2), 6),
         [0.036, 0.033, 0.03, 0.027, 0.026, 0.028, 0.03], lockm, n=7, name='cock')
    box((0.1, 0.06, 0.03), (-0.17, -0.145, 0.215), mat=lockm, bevel=0.007)
    box((0.09, 0.06, 0.024), (-0.16, -0.145, 0.135), mat=lockm, bevel=0.007)
    hull([(-0.13, -0.17, 0.15), (-0.13, -0.12, 0.15), (-0.13, -0.17, 0.2), (-0.13, -0.12, 0.2),
          (-0.06, -0.145, 0.18)], flint)
    spike((-0.17, -0.145, 0.225), (-0.17, -0.145, 0.32), 0.016, lockm, n=6)
    # 부시 (L 자 쇠) + 불접시
    box((0.035, 0.06, 0.19), (0.03, -0.12, 0.13), rot=(0, -12, 0), mat=lockm, bevel=0.009)
    box((0.11, 0.07, 0.03), (-0.01, -0.12, 0.04), mat=steel, bevel=0.007)
    # 방아쇠울 (놋쇠 고리) + 방아쇠
    tube(bez((0.04, 0, -0.15), (-0.02, 0, -0.38), (-0.3, 0, -0.22), 8), [0.024] * 9, brass, n=6, name='guard')
    tube(bez((-0.06, 0, -0.14), (-0.1, 0, -0.23), (-0.06, 0, -0.3), 4), [0.026, 0.023, 0.019, 0.015, 0.012],
         lockm, n=6, name='trigger')
    # 손잡이 위 놋쇠 방패 장식
    slab([(-0.56, -0.14), (-0.46, -0.09), (-0.39, -0.18), (-0.46, -0.27), (-0.56, -0.23)], 0.014, brass,
         y=-0.098, inset=0.3)


# ===================================================================== 다이어 울프
def _tuft(base, d, length, width, mat, side=None):
    """털 다발 하나: base 에서 d 방향으로 뾰족한 삼각 덩이."""
    b = V(*base); d = V(*d).normalized()
    s = V(*(side or (0, 1, 0)))
    if abs(s.dot(d)) > 0.95:
        s = V(1, 0, 0)
    s = (s - d * s.dot(d)).normalized()
    t = d.cross(s).normalized()
    pts = [b + s * width, b - s * width, b + t * width * 0.6, b - t * width * 0.6, b + d * length]
    return hull(pts, mat, smooth=True, name='tuft')


def lock(base, d, length, width, mat, nrm=(0, 0, 1), droop=0.25, thin=0.38):
    """털 타래: base 에서 d 쪽으로 휘며 늘어진 납작한 덩이 (몸 겉에 눕는 털)."""
    b = V(*base); d = V(*d).normalized(); nv = V(*nrm).normalized()
    side = d.cross(nv)
    if side.length < 1e-3:
        side = V(0, 1, 0)
    mid = b + d * length * 0.5 + nv * width * 0.25
    tipp = b + d * length - nv * length * droop
    return tube([tuple(b), tuple(mid), tuple(tipp)], [width, width * 0.72, 0.006], mat, n=7, sq=(1.0, thin),
                up=tuple(side.normalized()), soft=2, name='lock')


def paw(c, mat, claw, s=1.0, fwd=1):
    c = V(*c)
    ball(tuple(c + V(0, 0, 0.01)), 0.12 * s, mat, n=10, rings=6, sq=(1.25, 0.95, 0.5))
    for k in (-1, 0, 1):
        b = c + V(0.11 * s * fwd, k * 0.055 * s, -0.01)
        spike(tuple(b), tuple(b + V(0.07 * s * fwd, 0, -0.05 * s)), 0.02 * s, claw, n=5)


def arm_su_wolf():
    # 거대한 다이어 울프: 어깨 혹이 높고 머리를 낮춰 으르렁, 굵고 짧은 다리 · 큰 발, 덥수룩한 갈기 · 흉터
    fur = toon('fur', '#3e3e42', light='#78736c', pat='fur', pat_k=0.3, var=0.2,
               belly=('z', 1.1, '#68696c'))
    furl = toon('furl', '#5c5d61', light='#a6a096', pat='fur', pat_k=0.3, var=0.2)
    furd = toon('furd', '#2e2e32', light='#5c5854', pat='fur', pat_k=0.25, var=0.2)
    ruff = toon('ruff', '#48494d', light='#8a857c', pat='fur', pat_k=0.25, var=0.22)
    tip = toon('tip', '#94918a', light='#cdc6b8', var=0.2)
    pale = toon('pale', '#9a968c', light='#ccc4b4', var=0.15)
    nose = toon('nose', '#151210', spec=0.7)
    maw = toon('maw', '#5c1a16', light='#8a3028', rim=0.3)
    gum = toon('gum', '#7a2a26', light='#a84a40', spec=0.4)
    fang = toon('fang', '#e6dcc4', light='#fff6e0', spec=0.6)
    claw = toon('claw', '#1e1a18', spec=0.6)
    scar = toon('scar', '#a08878', light='#d0b4a0', var=0.05)
    eye = glow('eye', '#f0a018', core='#fff2a0')
    import random
    rnd = random.Random(7)
    # 먼 다리 (뒤)
    tube([(0.4, 0.18, 0.78), (0.44, 0.2, 0.46), (0.46, 0.21, 0.18), (0.54, 0.21, 0.08)],
         [0.19, 0.12, 0.09, 0.085], furd, n=10, soft=3, name='leg')
    paw((0.6, 0.21, 0.06), furd, claw)
    tube([(-0.6, 0.17, 0.78), (-0.48, 0.19, 0.44), (-0.68, 0.2, 0.22), (-0.62, 0.2, 0.08)],
         [0.21, 0.13, 0.085, 0.08], furd, n=10, soft=3, name='leg')
    paw((-0.56, 0.2, 0.06), furd, claw)
    # 꼬리: 낮게 늘어진 덥수룩한 꼬리 (타래로)
    tp = bez((-0.8, 0, 0.86), (-1.1, 0, 0.82), (-1.16, -0.02, 0.42), 6)
    tube(tp, [0.1, 0.13, 0.14, 0.13, 0.11, 0.08, 0.03], furd, n=10, name='tail')
    for i, p in enumerate(tp[:-1]):
        for sgn in (-1, 1):
            lock(tuple(p), (-0.4, sgn * 0.5, -0.8), 0.22, 0.07, furd if (i + sgn) % 2 else ruff,
                 nrm=(0, sgn, 0.3), droop=0.15)
    # 몸: 높은 어깨 혹 · 깊은 가슴 · 낮은 엉덩이
    loft([((-0.88, 0, 0.8), 0.14, 0.15), ((-0.7, 0, 0.82), 0.25, 0.26), ((-0.42, 0, 0.84), 0.26, 0.28),
          ((-0.1, 0, 0.9), 0.29, 0.34), ((0.18, 0, 1.0), 0.34, 0.43), ((0.42, 0, 1.02), 0.35, 0.45),
          ((0.62, 0, 0.96), 0.28, 0.36), ((0.72, 0, 0.9), 0.18, 0.22)], fur, n=14, smooth=True, jitter=0.03, seed=5)
    # 몸 털 타래: 옆구리 · 엉덩이에 눕는 털 (가까운 쪽)
    for i in range(0):
        x = 0.3 - (i % 7) * 0.17 + rnd.uniform(-0.03, 0.03)
        row = i // 7
        z = 0.98 - row * 0.2 + (0.06 if x > 0 else 0)
        yy = -(0.3 if x > -0.2 else 0.25) - row * 0.02
        lock((x, yy, z), (-1, -0.15, -0.35 - row * 0.2), 0.26, 0.085, fur if i % 3 else ruff, nrm=(0, -1, 0.2),
             droop=0.12)
    # 목 · 머리 (어깨보다 낮게 앞으로 내밈) — 머리는 크게
    tube([(0.55, 0, 1.0), (0.8, 0, 0.9), (0.98, 0, 0.82)], [0.31, 0.26, 0.2], fur, n=14, name='neck')
    before = snap()
    chunk((1.04, 0, 0.82), (0.28, 0.27, 0.26), furl, rot=(0, 10, 0), top=(0.75, 0.8), bot=(0.95, 0.9),
          smooth=True)
    hull([(0.98, -0.14, 0.93), (0.98, 0.14, 0.93), (1.17, -0.11, 0.89), (1.17, 0.11, 0.89), (1.09, 0, 0.97),
          (1.0, 0, 0.99)], furd, smooth=True, name='brow')
    tube([(1.1, 0, 0.85), (1.28, 0, 0.8), (1.46, 0, 0.75)], [0.11, 0.08, 0.055], furl, n=10, sq=(1.0, 0.85),
         name='snout')
    for k in range(3):     # 콧등 주름 (으르렁)
        x = 1.18 + k * 0.055
        tube([(x, -0.07, 0.86), (x + 0.01, 0, 0.885), (x, 0.07, 0.86)], [0.012, 0.016, 0.012], furd, n=5,
             name='wrinkle')
    ball((1.48, 0, 0.765), 0.045, nose, n=8, rings=5, sq=(1, 1.1, 0.8))
    tube([(1.06, 0, 0.7), (1.22, 0, 0.6), (1.37, 0, 0.52)], [0.08, 0.06, 0.038], pale, n=9, sq=(1.0, 0.8),
         name='jaw')
    hull([(1.08, -0.07, 0.77), (1.08, 0.07, 0.77), (1.44, -0.035, 0.73), (1.44, 0.035, 0.73),
          (1.35, -0.035, 0.55), (1.35, 0.035, 0.55), (1.12, 0, 0.67)], maw, smooth=True, name='maw')
    tube([(1.12, -0.075, 0.77), (1.28, -0.06, 0.745), (1.44, -0.04, 0.73)], [0.018, 0.016, 0.012], gum, n=5)
    for y in (-0.055, 0.055):
        spike((1.38, y, 0.74), (1.4, y, 0.6), 0.024, fang, n=6, bend=(1.41, y, 0.67))
        spike((1.29, y, 0.6), (1.29, y, 0.71), 0.019, fang, n=6)
    for x in (1.2, 1.28):
        spike((x, -0.06, 0.755), (x, -0.06, 0.7), 0.012, fang, n=4)
    for y in (-0.11, 0.11):          # 귀: 뒤로 젖힌 뾰족 귀
        hull([(0.98, y - 0.075, 0.95), (0.98, y + 0.075, 0.95), (0.93, y, 1.0), (0.9, y, 0.95),
              (0.85, y * 1.3, 1.24)], furd, name='ear', smooth=True)
    for y in (-0.128, 0.128):        # 눈: 가는 사선 (치켜뜸)
        hull([(1.07, y * 1.02, 0.868), (1.16, y * 0.96, 0.892), (1.17, y * 0.96, 0.874), (1.08, y * 1.02, 0.85)],
             eye, name='eye')
    tube([(1.0, -0.15, 0.96), (1.07, -0.16, 0.87), (1.16, -0.13, 0.78)], [0.012, 0.015, 0.01], scar, n=5,
         name='scar')
    # 뺨 털 (뒤로 뻗는 볼수염)
    for y in (-1, 1):
        for k in range(3):
            lock((1.02, 0.13 * y, 0.8 - k * 0.05), (-0.8, 0.4 * y, -0.3 - k * 0.2), 0.16, 0.05, furl,
                 nrm=(0, y, 0), droop=0.1)
    grow(before, (0.98, 0, 0.84), 1.25)
    # 갈기: 목 · 어깨를 두르는 굵은 타래 (뒤로 흐름)
    for i in range(36):
        ring = i % 3
        x = 0.58 + 0.12 * ring + rnd.uniform(-0.03, 0.03)
        t = (x - 0.55) / 0.43
        r = 0.31 - 0.11 * t
        zc = 1.0 - 0.18 * t
        ang = math.radians(-120 + (i // 3) * 240 / 11 + rnd.uniform(-8, 8))
        nr = (0, math.sin(ang), math.cos(ang) * 1.05)
        y = nr[1] * r
        z = zc + nr[2] * r
        d = (-0.85, nr[1] * 0.3, nr[2] * 0.3 - 0.1)
        lock((x, y, z), d, 0.3 + rnd.uniform(0, 0.14), 0.07, ruff if (i % 4) else tip, nrm=nr, droop=0.3,
             thin=0.3)
    for i in range(8):               # 앞가슴 털 (아래로)
        y = -0.24 + i * 0.065
        lock((0.7 + rnd.uniform(-0.03, 0.03), y, 0.74), (0.2, y * 0.5, -1.0), 0.26 + rnd.uniform(0, 0.07), 0.075,
             ruff if i % 3 else pale, nrm=(1, 0, 0), droop=0.08)
    # 등 갈기: 머리 뒤에서 꼬리까지 등선을 따라 눕는 짙은 타래 (실루엣을 덥수룩하게)
    top = [(-0.88, 0.95), (-0.7, 1.08), (-0.42, 1.12), (-0.1, 1.24), (0.18, 1.43), (0.42, 1.47), (0.62, 1.32),
           (0.8, 1.16), (0.95, 1.06)]
    def top_z(x):
        for (x0, z0), (x1, z1) in zip(top, top[1:]):
            if x0 <= x <= x1:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return top[-1][1]
    for i in range(24):
        x = 0.92 - i * 0.075 + rnd.uniform(-0.02, 0.02)
        z = top_z(x) - 0.04
        sg = 1 if i % 2 else -1
        lock((x, sg * rnd.uniform(0.0, 0.06), z), (-1, sg * 0.35, 0.12 + rnd.uniform(0, 0.22)),
             0.26 + rnd.uniform(0, 0.12), 0.075, furd if i % 3 else ruff, nrm=(0, sg * 0.4, 1), droop=0.22,
             thin=0.3)
    for i in range(8):               # 배 털
        x = 0.2 - i * 0.12
        lock((x, -0.14 + (i % 2) * 0.28, 0.6 + i * 0.012), (-0.35, 0, -1), 0.17, 0.07, fur, nrm=(0, -1, 0),
             droop=0.05)
    # 가까운 다리 (앞: 버팀 / 뒤: 웅크림) — 굵고 짧게
    tube([(0.42, -0.2, 0.84), (0.52, -0.23, 0.46), (0.62, -0.24, 0.18), (0.72, -0.24, 0.08)],
         [0.22, 0.13, 0.095, 0.09], furl, n=12, soft=3, name='leg')
    paw((0.78, -0.24, 0.06), furl, claw, s=1.1)
    tube([(-0.6, -0.18, 0.82), (-0.42, -0.21, 0.46), (-0.62, -0.22, 0.2), (-0.52, -0.22, 0.08)],
         [0.25, 0.14, 0.09, 0.085], furl, n=12, soft=3, name='leg')
    paw((-0.46, -0.22, 0.06), furl, claw, s=1.05)
    for p, d in (((-0.5, -0.4, 0.66), (-0.6, -0.2, -0.7)), ((0.5, -0.4, 0.66), (-0.2, -0.3, -1)),
                 ((0.42, -0.38, 0.76), (-0.5, -0.4, -0.8)), ((-0.62, -0.38, 0.78), (-0.7, -0.2, -0.6))):
        lock(p, d, 0.2, 0.08, furl, nrm=(0, -1, 0), droop=0.08)


# ===================================================================== 서양 드래곤
def _foot(c, fwd, mat, claw, toes=3, s=1.0):
    c = V(*c)
    ball(tuple(c + V(0.02, 0, 0.01)), 0.12 * s, mat, n=10, rings=6, sq=(1.2, 0.85, 0.55))
    for k in range(toes):
        y = (k - (toes - 1) / 2) * 0.065 * s
        b = c + V(0.09 * s * fwd, y, -0.02)
        spike(tuple(b), tuple(b + V(0.14 * s * fwd, y * 0.4, -0.06 * s)), 0.032 * s, claw, n=5,
              bend=tuple(b + V(0.1 * s * fwd, y * 0.3, 0.03 * s)))


def _wing(sh, el, wr, tips, back, mem, bone, claw, bulge, nrm):
    """박쥐 날개: 어깨-팔꿈치-손목 뼈 + 손목에서 손가락, 손가락 사이 막은 안쪽으로 오목하게."""
    tube([sh, el, wr], [0.085, 0.065, 0.05], bone, n=8, name='wbone')
    spike(wr, tuple(V(*wr) + V(0.08, 0, 0.18)), 0.04, claw, n=5, bend=tuple(V(*wr) + V(0.0, 0, 0.13)))
    W = V(*wr)
    outline = []
    pts = [V(*t) for t in tips] + [V(*back)]
    for i, t in enumerate(tips):
        T = V(*t)
        mid = W.lerp(T, 0.5) + (T - W).cross(V(0, 1, 0)).normalized() * 0.04
        tube([tuple(W), tuple(mid), tuple(T)], [0.035, 0.026, 0.008], bone, n=6, name='finger')
        outline.append(T)
        nxt = pts[i + 1]
        for f in (0.2, 0.4, 0.6, 0.8):
            q = T.lerp(nxt, f)
            sc = 0.22 * math.sin(f * math.pi) + 0.03
            outline.append(q.lerp(W, sc))
    outline.append(V(*back))
    outline += [V(*back).lerp(V(*sh), 0.5), V(*sh), V(*el)]
    sheet([tuple(p) for p in outline], tuple(W), mem, name='membrane', bulge=bulge, normal=nrm)


def arm_dragon():
    red = toon('red', '#86201a', light='#c84a2a', pat='scales', pat_k=0.35, pat_scale=13, spec=0.35)
    redd = toon('redd', '#561510', light='#8e3420', pat='scales', pat_k=0.3, pat_scale=13, spec=0.3)
    plate = toon('plate', '#c9a26c', light='#f0d49a', pat='plates', pat_axis='x', pat_scale=0.1, spec=0.3,
                 var=0.12)
    plate_n = toon('plate_n', '#c9a26c', light='#f0d49a', pat='plates', pat_axis='z', pat_scale=0.09, spec=0.3,
                   var=0.12)
    mem = toon('mem', '#7e1e16', light='#b4482c', var=0.15, sheen=0.3)
    mem_in = toon('mem_in', '#b06446', light='#e0a476', var=0.18)
    horn = toon('horn', '#c8b48a', light='#f0e2bc', spec=0.35, var=0.15)
    claw = toon('claw', '#221a16', light='#5a4a40', spec=0.6)
    spk = toon('spk', '#5a140e', light='#a03c24', spec=0.3)
    maw = toon('maw', '#3a100c', rim=0.2)
    tooth = toon('tooth', '#eee2c6', spec=0.4)
    eye = glow('eye', '#ffb020', core='#fff4b0')
    # ---- 먼 날개 (몸 뒤, 머리 뒤로 솟음, 안쪽 면이 보여 밝은 막)
    _wing((0.05, 0.22, 1.28), (-0.05, 0.42, 1.85), (0.3, 0.55, 2.6),
          [(0.75, 0.62, 3.0), (1.3, 0.66, 2.8), (1.6, 0.6, 2.3)], (0.15, 0.3, 1.25),
          mem_in, redd, claw, 0.12, (0, 1, 0))
    # ---- 먼 다리
    tube([(-0.5, 0.22, 0.84), (-0.28, 0.27, 0.5), (-0.55, 0.28, 0.24), (-0.45, 0.28, 0.08)],
         [0.2, 0.12, 0.08, 0.07], redd, n=10, soft=3, name='leg')
    _foot((-0.38, 0.28, 0.06), 1, redd, claw)
    tube([(0.32, 0.24, 1.0), (0.24, 0.27, 0.6), (0.42, 0.28, 0.26), (0.5, 0.28, 0.08)],
         [0.16, 0.1, 0.075, 0.07], redd, n=10, soft=3, name='leg')
    _foot((0.56, 0.28, 0.06), 1, redd, claw)
    # ---- 꼬리 + 가시 + 끝 칼날
    tp = [(-0.8, 0, 0.8), (-1.1, 0, 0.6), (-1.42, -0.05, 0.42), (-1.75, -0.12, 0.38), (-2.02, -0.2, 0.5),
          (-2.18, -0.26, 0.72), (-2.22, -0.28, 0.92)]
    tube(tp, [0.18, 0.14, 0.11, 0.08, 0.06, 0.045, 0.025], red, n=12, soft=3, name='tail')
    for i in range(len(tp) - 2):
        a, b = V(*tp[i]), V(*tp[i + 1])
        for f in (0.0, 0.5):
            p = a.lerp(b, f)
            r = [0.18, 0.14, 0.11, 0.08, 0.06][i] * (1 - f * 0.2)
            d = (b - a).normalized()
            up = (V(0, 0, 1) - d * d.z).normalized()
            spike(tuple(p + up * r * 0.8), tuple(p + up * r * 2.3 - d * r * 1.2), r * 0.42, spk, n=4)
    tip = V(*tp[-1])
    slab([(tip.x, tip.z - 0.06), (tip.x - 0.17, tip.z + 0.04), (tip.x - 0.07, tip.z + 0.1),
          (tip.x - 0.02, tip.z + 0.4), (tip.x + 0.04, tip.z + 0.12), (tip.x + 0.15, tip.z + 0.06)], 0.06, spk,
         y=tip.y, inset=0.45, name='tailblade')
    # ---- 몸통 (가슴을 들고 선 자세) + 배 비늘 띠
    secs = [((-0.95, 0, 0.8), 0.15, 0.16), ((-0.7, 0, 0.82), 0.26, 0.28), ((-0.35, 0, 0.88), 0.3, 0.33),
            ((0.0, 0, 0.98), 0.33, 0.39), ((0.28, 0, 1.1), 0.31, 0.37), ((0.48, 0, 1.22), 0.22, 0.25)]
    loft(secs, red, n=14, smooth=True, name='torso')
    loft([((x, y, z - rb * 0.16), ra * 0.8, rb * 0.92) for (x, y, z), ra, rb in secs[1:]], plate, n=14,
         smooth=True, name='belly')
    # ---- 목 (S자로 위로) + 목 앞 비늘 띠
    npts = [(0.4, 0, 1.12), (0.6, 0, 1.38), (0.66, 0, 1.66), (0.7, 0, 1.88), (0.84, 0, 2.02)]
    tube(npts, [0.25, 0.19, 0.155, 0.14, 0.13], red, n=14, soft=3, name='neck')
    tube([(x + 0.06, y, z - 0.01) for x, y, z in npts[:-1]], [0.2, 0.15, 0.12, 0.1], plate_n, n=12, soft=3,
         sq=(0.75, 1.0), name='throat')
    # 등 가시 (목 -> 등)
    for p, d, s in (((0.64, 0, 1.95), (-0.8, 0, 0.5), 0.1),
                    ((0.56, 0, 1.74), (-0.9, 0, 0.4), 0.11), ((0.46, 0, 1.5), (-0.9, 0, 0.5), 0.12),
                    ((0.28, 0, 1.4), (-0.6, 0, 0.8), 0.13), ((0.02, 0, 1.32), (-0.6, 0, 0.8), 0.14),
                    ((-0.28, 0, 1.17), (-0.6, 0, 0.8), 0.13), ((-0.56, 0, 1.07), (-0.7, 0, 0.7), 0.11),
                    ((-0.8, 0, 0.95), (-0.8, 0, 0.6), 0.09)):
        P = V(*p); D = V(*d).normalized()
        spike(tuple(P), tuple(P + D * s * 2.2), s * 0.45, spk, n=4)
    # ---- 머리: 길고 각진 쐐기 (크게)
    before = snap()
    loft([((0.74, 0, 2.04), 0.09, 0.09), ((0.8, 0, 2.05), 0.125, 0.115), ((0.92, 0, 2.06), 0.13, 0.11),
          ((1.04, 0, 2.03), 0.1, 0.085), ((1.16, 0, 2.0), 0.075, 0.07), ((1.27, 0, 1.98), 0.065, 0.06),
          ((1.33, 0, 1.97), 0.045, 0.045)], red, n=12, smooth=True, name='skull')
    for y in (-1, 1):   # 콧구멍
        ball((1.3, 0.035 * y, 2.01), 0.014, maw, n=6, rings=4)
    for y in (-0.11, 0.11):
        hull([(0.86, y, 2.15), (1.05, y * 0.85, 2.13), (1.04, y * 1.12, 2.09), (0.88, y * 1.2, 2.1),
              (0.95, y, 2.18)], redd, smooth=True, name='brow')
    loft([((0.78, 0, 1.94), 0.1, 0.06), ((0.92, 0, 1.88), 0.095, 0.05), ((1.08, 0, 1.83), 0.07, 0.04),
          ((1.24, 0, 1.79), 0.045, 0.03), ((1.28, 0, 1.785), 0.03, 0.02)], red, n=10, smooth=True, name='jaw')
    hull([(0.86, -0.08, 1.94), (0.86, 0.08, 1.94), (1.28, -0.045, 1.95), (1.28, 0.045, 1.95),
          (1.22, -0.04, 1.82), (1.22, 0.04, 1.82)], maw, name='maw')
    for i in range(5):
        x = 0.98 + i * 0.065
        spike((x, -0.065 + i * 0.004, 1.95), (x + 0.01, -0.065 + i * 0.004, 1.9), 0.015, tooth, n=4)
        spike((x - 0.02, -0.06 + i * 0.004, 1.82), (x - 0.02, -0.06 + i * 0.004, 1.87), 0.013, tooth, n=4)
    spike((1.2, 0, 2.06), (1.26, 0, 2.16), 0.03, horn, n=5, bend=(1.2, 0, 2.13))
    for y in (-1, 1):
        for b, t in (((0.86, 0.09, 1.9), (0.62, 0.2, 1.84)), ((0.84, 0.1, 1.98), (0.62, 0.22, 2.02)),
                     ((0.9, 0.08, 1.84), (0.72, 0.16, 1.72))):
            spike((b[0], b[1] * y, b[2]), (t[0], t[1] * y, t[2]), 0.035, spk, n=4)
    for y in (-1, 1):
        spike((0.86, 0.09 * y, 2.12), (0.42, 0.2 * y, 2.42), 0.06, horn, n=7, bend=(0.62, 0.14 * y, 2.38))
        spike((0.8, 0.11 * y, 2.06), (0.5, 0.22 * y, 2.12), 0.035, horn, n=6, bend=(0.62, 0.2 * y, 2.16))
    for y in (-0.122, 0.122):
        hull([(0.92, y * 1.06, 2.09), (1.04, y * 0.86, 2.11), (1.06, y * 0.84, 2.08), (0.93, y * 1.04, 2.06),
              (0.98, y * 1.03, 2.1)], eye, name='eye')
    grow(before, (0.82, 0, 2.0), 1.4)
    # ---- 가까운 다리 (뒤: 굵은 허벅지 · 역관절 / 앞: 곧게 버팀)
    ball((-0.52, -0.26, 0.74), 0.26, red, n=12, rings=8, sq=(1.35, 0.55, 1.0))
    tube([(-0.45, -0.3, 0.74), (-0.26, -0.32, 0.46), (-0.52, -0.32, 0.22), (-0.42, -0.32, 0.07)],
         [0.19, 0.12, 0.08, 0.07], red, n=12, soft=3, name='leg')
    _foot((-0.36, -0.32, 0.06), 1, red, claw)
    ball((0.3, -0.27, 0.98), 0.2, red, n=12, rings=8, sq=(1.0, 0.6, 1.2))
    tube([(0.32, -0.28, 1.0), (0.24, -0.31, 0.6), (0.42, -0.32, 0.26), (0.5, -0.32, 0.08)],
         [0.18, 0.12, 0.08, 0.07], red, n=12, soft=3, name='leg')
    _foot((0.57, -0.32, 0.06), 1, red, claw)
    # ---- 가까운 날개 (뒤로 · 위로 크게 펼침, 바깥 면 진홍)
    _wing((0.05, -0.26, 1.3), (-0.22, -0.5, 1.84), (0.12, -0.64, 2.6),
          [(-0.55, -0.74, 2.82), (-1.25, -0.76, 2.5), (-1.8, -0.7, 1.88), (-1.85, -0.52, 1.2)],
          (-0.7, -0.28, 0.96), mem, red, claw, 0.12, (0, -1, 0))


WEAPONS = {
    'arm_pistol': (arm_pistol, (14, 18), NAVY, 14),
    'arm_su_wolf': (arm_su_wolf, (10, 30), NAVY),
    'arm_dragon': (arm_dragon, (10, 24), NAVY),
}
