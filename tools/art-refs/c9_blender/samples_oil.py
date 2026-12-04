"""c11 `oil` 샘플 (2차): 서양 판타지 유화. 1차의 '찰흙' 을 버리고 세부를 조각으로.

- 둥근 저해상 덩이 대신: 각진 껍질(hull) 머리 · 따로 붙인 비늘판 · 줄 진 뿔 · 손가락뼈와 찢긴 막 ·
  끝이 뾰족한 털 카드 수백 장 (덩어리가 아니라 다발이 실루엣을 만듦)
- 작은 조각은 재질별로 한 메시에 모음 (Acc) — 렌더가 느려지지 않게

- arm_pistol  : 부싯돌 권총 (호두나무 · 새김 놋쇠 · 나팔 총구)
- arm_su_wolf : 다이어 울프 (털 카드 · 으르렁)
- arm_dragon  : 서양 붉은 드래곤 (참고: 바위 위 붉은 용 그림)
- arm_knight  : 기사단 — 문장 마갑을 두른 말 위 기사, 창을 겨누고 돌격 (연 · 연 꼬리 깃발 · 연 모양 방패)

좌표는 weapons.py 와 같다: X = 앞(오른쪽), Z = 위, -Y = 카메라 쪽.
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix
from rig import toon, glow, box, cyl, prism, slab, hull, limb, torus, loft, _link, NAVY


def V(*a):
    return Vector(a)


# ================================================================ 도구
ACC = {}


def acc(mat):
    if mat.name not in ACC:
        ACC[mat.name] = (bmesh.new(), mat)
    return ACC[mat.name][0]


def flush(sharp=48, noshadow=()):
    """모은 조각을 재질별 메시 하나로."""
    for k, (bm, mat) in list(ACC.items()):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = _link(bm, 'acc_' + k, mat, smooth=True, sharp_angle=sharp)
        if k in noshadow:
            ob.visible_shadow = False
    ACC.clear()


def merge(dst, src):
    vm = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            dst.faces.new([vm[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def cr(pts, radii, k=4):
    """Catmull-Rom 으로 점 · 굵기를 고르게."""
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


def tube_bm(bm, pts, radii, n=10, sq=(1.0, 1.0), cap=True, up=None, twist=0.0):
    P = [Vector(p) for p in pts]
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    if up is None:
        up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    up = Vector(up)
    U = (up - T[0] * up.dot(T[0])).normalized()
    rings = []
    for i, p in enumerate(P):
        if i:
            U = (U - T[i] * U.dot(T[i])).normalized()
        W = T[i].cross(U).normalized()
        r = max(radii[i], 0.002)
        ring = []
        for k in range(n):
            a = math.pi / n + 2 * math.pi * k / n + twist * i
            ring.append(bm.verts.new(p + U * math.cos(a) * r * sq[0] + W * math.sin(a) * r * sq[1]))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((A[k], A[j], B[j], B[k]))
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return rings


def tube(pts, radii, mat, n=10, sq=(1.0, 1.0), name='tube', smooth=True, cap=True, soft=0, up=None, into=False,
         sharp=60, **kw):
    if soft:
        pts, radii = cr(pts, radii, soft)
    if into:
        tube_bm(acc(mat), pts, radii, n, sq, cap, up)
        return None
    bm = bmesh.new()
    tube_bm(bm, pts, radii, n, sq, cap, up)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=smooth, sharp_angle=sharp, **kw)


def hull_into(mat, pts):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    res = bmesh.ops.convex_hull(bm, input=bm.verts)
    junk = {g for g in res['geom_interior'] + res['geom_unused'] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(junk), context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    merge(acc(mat), bm)


def bez(p0, p1, p2, k=8):
    p0, p1, p2 = V(*p0), V(*p1), V(*p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (i / k for i in range(k + 1))]


def spike(base, tip, r, mat, n=6, bend=None, into=True, ridges=0, sq=(1, 1)):
    """뿔 · 가시 · 발톱 · 이빨: base -> tip (bend 를 주면 휨). ridges>0 이면 줄 진 뿔 (고리 마디)."""
    k = max(6, ridges * 3) if ridges else 6
    if bend is None:
        bend = V(*base).lerp(V(*tip), 0.5)
    pts = bez(base, bend, tip, k)
    rad = []
    for i in range(k + 1):
        t = i / k
        r0 = r * (1 - t) ** 1.1 + 0.0015
        if ridges and 0 < i < k:
            r0 *= 1.0 + 0.16 * (i % 3 == 0)
        rad.append(r0)
    return tube(pts, rad, mat, n=n, into=into, sq=sq)


def ball(c, r, mat, n=12, rings=7, sq=(1, 1, 1), into=False, **kw):
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        secs.append(((c[0], c[1], c[2] - math.cos(t) * r * sq[2]), math.sin(t) * r * sq[0], math.sin(t) * r * sq[1]))
    if into:
        bm = acc(mat)
        rs = []
        for (cx, cy, cz), ra, rb in secs:
            rs.append([bm.verts.new((cx + math.cos(a) * ra, cy + math.sin(a) * rb, cz))
                       for a in (2 * math.pi * k / n for k in range(n))])
        for A, B in zip(rs, rs[1:]):
            for k in range(n):
                j = (k + 1) % n
                bm.faces.new((A[k], A[j], B[j], B[k]))
        bm.faces.new(rs[0][::-1]); bm.faces.new(rs[-1])
        return None
    return loft(secs, mat, n=n, axis='Z', smooth=True, **kw)


def card(mat, base, d, nrm, length, width, lift=0.25, curl=0.0, side_bend=0.0, rnd=None):
    """털 카드: base 에서 d 쪽으로 눕는 뾰족한 다발 (단면 마름모 -> 가운데 등줄이 빛을 받음)."""
    b = Vector(base); d = Vector(d).normalized(); nv = Vector(nrm).normalized()
    s = d.cross(nv)
    if s.length < 1e-4:
        s = Vector((0, 1, 0))
    s.normalize()
    pts = [b,
           b + d * length * 0.3 + nv * length * lift * 0.5,
           b + d * length * 0.62 + nv * length * lift * 0.7 + s * side_bend * length * 0.3,
           b + d * length * 0.88 + nv * length * (lift * 0.6 - curl) + s * side_bend * length * 0.7,
           b + d * length + nv * length * (lift * 0.4 - curl * 1.8) + s * side_bend * length]
    rad = [width, width * 0.92, width * 0.66, width * 0.3, 0.0015]
    tube_bm(acc(mat), pts, rad, n=4, sq=(0.28, 1.0), up=tuple(nv))


def snap():
    return {o.name for o in bpy.context.scene.objects}


def grow(before, pivot, s):
    M = Matrix.Translation(V(*pivot)) @ Matrix.Diagonal(Vector((s, s, s, 1))) @ Matrix.Translation(-V(*pivot))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def bands(pts, radii, mat, step=1, arc=72, lip=1.07, inner=0.96, down=(0, 0, -1), n=9, gap=0.15):
    """배 · 목 앞 비늘판: 곡선을 따라 아래쪽 반원 띠를 하나씩 (뒤 끝이 들려 겹친 판)."""
    P = [Vector(p) for p in pts]
    bm = acc(mat)
    for i in range(0, len(P) - 1, step):
        a, b = P[i], P[i + 1]
        T = (b - a).normalized()
        Dn = Vector(down) - T * Vector(down).dot(T)
        Dn.normalize()
        S = T.cross(Dn)
        ra, rb = radii[i], radii[i + 1]
        rows = []
        for f, rr in ((0.0, inner), (1.0 - gap, lip)):
            c = a.lerp(b, f)
            r = (ra + (rb - ra) * f) * rr
            rows.append([bm.verts.new(c + (Dn * math.cos(t) + S * math.sin(t)) * r)
                         for t in (math.radians(-arc + 2 * arc * k / (n - 1)) for k in range(n))])
        # 두께 (안쪽 겹)
        inn = [[bm.verts.new(c.co - (c.co - (a.lerp(b, 0.5))).normalized() * 0.012) for c in row] for row in rows]
        A, B = rows
        Ai, Bi = inn
        for k in range(n - 1):
            bm.faces.new((A[k], A[k + 1], B[k + 1], B[k]))
            bm.faces.new((Ai[k], Bi[k], Bi[k + 1], Ai[k + 1]))
        for k in range(n - 1):
            bm.faces.new((B[k], B[k + 1], Bi[k + 1], Bi[k]))
            bm.faces.new((A[k], Ai[k], Ai[k + 1], A[k + 1]))
        bm.faces.new((A[0], B[0], Bi[0], Ai[0]))
        bm.faces.new((A[-1], Ai[-1], Bi[-1], B[-1]))


def blade_fin(mat, base, T, U, h, rake=0.55, w=0.6, th=0.018):
    """등 가시 지느러미: 등선 위 뒤로 휜 칼날 (각진 껍질)."""
    b = Vector(base); T = Vector(T).normalized(); U = Vector(U).normalized()
    S = T.cross(U).normalized()
    tip = b + U * h - T * h * rake
    f0 = b + T * h * w * 0.5
    f1 = b - T * h * w * 0.5
    mid = b.lerp(tip, 0.55) - T * h * 0.08
    hull_into(mat, [f0 + S * th, f0 - S * th, f1 + S * th, f1 - S * th, mid + S * th * 0.5, mid - S * th * 0.5,
                    tip])


# ================================================================ 부싯돌 권총
def arm_pistol():
    walnut = toon('walnut', '#6e3a1c', light='#b8743e', pat='wood', pat_k=0.55, pat_scale=2.6, var=0.14, spec=0.35,
                  gloss=0.3, bump=0.35)
    brass = toon('brass', '#a87a2e', light='#f4d27a', shadow='#3e2410', spec=0.9, gloss=0.18, metal=0.55,
                 pat='engrave', pat_k=0.45, pat_scale=12, bump=0.4)
    brass2 = toon('brass2', '#a87a2e', light='#f4d27a', shadow='#3e2410', spec=0.9, gloss=0.18, metal=0.55)
    steel = toon('steel', '#6a6f78', light='#dfe3ea', shadow='#1e2028', spec=1.0, gloss=0.12, metal=1.0, var=0.06)
    lockm = toon('lockm', '#6f747c', light='#e4e6ea', shadow='#1e2028', spec=1.0, gloss=0.15, metal=0.85,
                 pat='engrave', pat_k=0.6, pat_scale=16, bump=0.45)
    dark = toon('dark', '#2a2420', light='#6a5a4c', spec=0.5)
    flint = toon('flint', '#4c4a46', light='#8a8478', spec=0.3)
    bore = toon('bore', '#0b0807', rim=0.0)
    # 총열: 팔각 숨통 -> 둥근 총열 -> 나팔 총구
    cyl(0.1, 0.3, (0.02, 0, 0.0), axis='X', mat=steel, n=8, smooth=False, bevel=0.008)
    tube([(0.15, 0, 0.0), (0.5, 0, 0.0), (0.8, 0, 0.0), (0.92, 0, 0.0), (1.0, 0, 0.0), (1.05, 0, 0.0)],
         [0.082, 0.077, 0.074, 0.085, 0.12, 0.145], steel, n=24, name='barrel')
    torus(0.145, 0.024, (1.055, 0, 0), rot=(0, 90, 0), mat=brass2, n=24, m=8)
    cyl(0.118, 0.02, (1.07, 0, 0), axis='X', mat=bore, n=20)
    for x in (0.18, 0.62, 0.9):
        torus(0.083 if x < 0.85 else 0.09, 0.016, (x, 0, 0), rot=(0, 90, 0), mat=brass2, n=18, m=6)
    for x in (0.4, 0.7):                       # 총열 새김 띠
        torus(0.078, 0.007, (x, 0, 0), rot=(0, 90, 0), mat=brass2, n=18, m=4)
    ball((0.86, 0, 0.082), 0.018, brass2, n=8, rings=4)
    # 앞 개머리 + 놋쇠 코
    prism([(-0.25, -0.02), (0.62, -0.02), (0.68, -0.07), (0.62, -0.14), (-0.2, -0.16)], 0.17, walnut, bevel=0.03)
    cyl(0.072, 0.1, (0.66, 0, -0.08), axis='X', r2=0.06, mat=brass, n=12)
    # 꽂을대 + 고리
    cyl(0.02, 0.7, (0.32, 0, -0.19), axis='X', mat=dark, n=8)
    cyl(0.03, 0.05, (0.67, 0, -0.19), axis='X', mat=brass2, n=10)
    for x in (0.2, 0.45):
        torus(0.032, 0.012, (x, 0, -0.19), rot=(0, 90, 0), mat=brass2, n=12, m=5)
    # 손잡이: 아래로 크게 휘며 굵어져 둥근 개머리 (옆이 납작한 단면)
    gp = bez((-0.15, 0, -0.05), (-0.55, 0, -0.08), (-0.78, 0, -0.56), 14)
    tube(gp, [0.115, 0.11, 0.106, 0.101, 0.098, 0.098, 0.1, 0.104, 0.11, 0.118, 0.127, 0.137, 0.148, 0.16, 0.168],
         walnut, n=16, sq=(1.0, 0.7), name='grip', sharp=40)
    # 놋쇠 개머리 덮개 + 귀 (가지)
    ball((-0.81, 0, -0.62), 0.155, brass, n=18, rings=10, sq=(0.7, 0.95, 0.8))
    for y in (-0.125, 0.125):
        spike((-0.74, y * 0.9, -0.53), (-0.56, y * 0.78, -0.33), 0.022, brass2, n=6, bend=(-0.64, y * 0.86, -0.4), into=False)
    ball((-0.9, 0, -0.76), 0.04, brass2, n=8, rings=4)
    # 자물쇠 판 (새김 쇠) + 나사
    slab([(-0.5, 0.03), (-0.36, 0.07), (0.04, 0.07), (0.1, 0.0), (0.04, -0.08), (-0.36, -0.09), (-0.52, -0.05)],
         0.035, lockm, y=-0.105, inset=0.15)
    slab([(-0.5, 0.0), (-0.3, 0.05), (0.02, 0.04), (-0.3, -0.06)], 0.02, brass, y=0.1, inset=0.2)
    for p in ((-0.42, -0.126, 0.0), (-0.05, -0.126, -0.04), (-0.24, -0.126, 0.03)):
        cyl(0.017, 0.012, p, axis='Y', mat=steel, n=10)
    # 공이치기 (백조 목) + 부싯돌 + 물림쇠 + 위 나사
    tube(bez((-0.3, -0.135, -0.01), (-0.4, -0.145, 0.17), (-0.2, -0.145, 0.2), 8),
         [0.036, 0.034, 0.031, 0.028, 0.026, 0.025, 0.026, 0.028, 0.03], lockm, n=8, sq=(1.0, 0.6), name='cock')
    box((0.1, 0.06, 0.03), (-0.17, -0.145, 0.215), mat=lockm, bevel=0.006)
    box((0.09, 0.06, 0.024), (-0.16, -0.145, 0.135), mat=lockm, bevel=0.006)
    hull([(-0.13, -0.17, 0.15), (-0.13, -0.12, 0.15), (-0.13, -0.17, 0.2), (-0.13, -0.12, 0.2),
          (-0.06, -0.145, 0.18)], flint)
    cyl(0.016, 0.09, (-0.17, -0.145, 0.27), mat=lockm, n=8)
    cyl(0.028, 0.012, (-0.17, -0.145, 0.315), mat=lockm, n=10)
    # 부시 (L 자 쇠) + 불접시 + 부시 용수철
    box((0.035, 0.06, 0.19), (0.03, -0.12, 0.13), rot=(0, -12, 0), mat=lockm, bevel=0.007)
    box((0.11, 0.07, 0.03), (-0.01, -0.12, 0.04), mat=steel, bevel=0.006)
    tube(bez((0.12, -0.12, -0.04), (0.2, -0.122, -0.03), (0.08, -0.122, 0.0), 5), [0.012] * 6, lockm, n=6)
    # 방아쇠울 (끝이 말린 놋쇠) + 방아쇠
    tube(bez((0.04, 0, -0.15), (-0.02, 0, -0.38), (-0.3, 0, -0.22), 10), [0.024] * 11, brass, n=8, name='guard')
    tube(bez((-0.3, 0, -0.22), (-0.44, 0, -0.15), (-0.4, 0, -0.27), 5), [0.022, 0.02, 0.018, 0.016, 0.016, 0.02],
         brass2, n=6)
    tube(bez((-0.06, 0, -0.14), (-0.1, 0, -0.23), (-0.06, 0, -0.3), 5), [0.026, 0.023, 0.02, 0.017, 0.014, 0.012],
         lockm, n=6, name='trigger')
    # 손잡이 위 놋쇠 방패 장식 + 결 따라 홈 (손잡이 새김)
    slab([(-0.56, -0.14), (-0.46, -0.09), (-0.39, -0.18), (-0.46, -0.27), (-0.56, -0.23)], 0.014, brass,
         y=-0.098, inset=0.3)
    flush()


# ================================================================ 다이어 울프
WOLF_BODY = [(-0.9, 0.86, 0.13, 0.14), (-0.78, 0.86, 0.23, 0.25), (-0.5, 0.86, 0.26, 0.28),
             (-0.15, 0.9, 0.28, 0.33), (0.15, 0.97, 0.32, 0.4), (0.42, 1.0, 0.33, 0.42), (0.62, 0.97, 0.27, 0.34),
             (0.76, 0.93, 0.17, 0.2)]


def _wbody(x):
    B = WOLF_BODY
    if x <= B[0][0]:
        return B[0][1:]
    for a, b in zip(B, B[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0]); t = t * t * (3 - 2 * t)
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    return B[-1][1:]


def _paw(c, mat, claw, s=1.0):
    c = V(*c)
    ball(tuple(c + V(0, 0, 0.012)), 0.11 * s, mat, n=12, rings=6, sq=(1.3, 0.95, 0.48), into=True)
    for k in (-1.5, -0.5, 0.5, 1.5):
        b = c + V(0.1 * s - abs(k) * 0.02, k * 0.045 * s, -0.005)
        ball(tuple(b), 0.035 * s, mat, n=8, rings=4, sq=(1.3, 1, 0.8), into=True)
        spike(tuple(b + V(0.02, 0, 0)), tuple(b + V(0.09 * s, 0, -0.045 * s)), 0.018 * s, claw, n=5,
              bend=tuple(b + V(0.07 * s, 0, 0.0)))


def arm_su_wolf():
    rnd = random.Random(7)
    under = toon('under', '#2a2725', light='#4e4842', var=0.1)
    furd = toon('furd', '#34312e', light='#7c746a', shadow='#141214', var=0.14, rim=0.35)
    furm = toon('furm', '#4b4741', light='#968b7c', shadow='#191719', var=0.14, rim=0.35)
    furl = toon('furl', '#6b655b', light='#c4b8a2', shadow='#26221f', var=0.14, rim=0.35)
    furp = toon('furp', '#8a8274', light='#d8ccb4', shadow='#3a3430', var=0.12, rim=0.35)
    skin = toon('skin', '#3a3532', light='#7a6e62', var=0.1)
    nose = toon('nose', '#121010', light='#5a5450', spec=0.9, gloss=0.2)
    maw = toon('maw', '#4a1512', light='#8a2c24', rim=0.3)
    gum = toon('gum', '#7a2a26', light='#c05a4a', spec=0.6, gloss=0.25)
    fang = toon('fang', '#e2d6bc', light='#fffaea', shadow='#7a6a58', spec=0.7, gloss=0.25)
    claw = toon('claw', '#1c1816', light='#6a5a50', spec=0.7, gloss=0.25)
    eye = glow('eye', '#f0a018', core='#fff4b0')

    def fur_at(x, a, L, W, back=1.0, lift=0.3, mats=None):
        zc, ra, rb = _wbody(x)
        p = V(x, math.cos(a) * ra, zc + math.sin(a) * rb)
        nv = V(0, math.cos(a) / ra, math.sin(a) / rb).normalized()
        tang = V(0, -math.sin(a) * ra, math.cos(a) * rb).normalized()
        down = -tang if tang.z > 0 else tang
        d = V(-1, 0, 0) * back + down * 0.45 + nv * 0.15 + V(rnd.uniform(-0.15, 0.1), rnd.uniform(-0.2, 0.2),
                                                             rnd.uniform(-0.15, 0.15))
        m = (mats or [furd, furm, furm, furl])[rnd.randrange(len(mats or [1, 2, 3, 4]))]
        card(m, p - nv * 0.02, d, nv, L * rnd.uniform(0.8, 1.2), W * rnd.uniform(0.8, 1.2), lift=lift,
             curl=rnd.uniform(-0.05, 0.12), side_bend=rnd.uniform(-0.25, 0.25))

    # ---- 먼 다리 (뒤쪽)
    tube([(0.38, 0.18, 0.8), (0.44, 0.2, 0.46), (0.47, 0.21, 0.18), (0.54, 0.21, 0.08)],
         [0.17, 0.1, 0.075, 0.07], under, n=10, soft=3, name='leg')
    _paw((0.6, 0.21, 0.06), skin, claw)
    tube([(-0.6, 0.17, 0.78), (-0.48, 0.19, 0.44), (-0.68, 0.2, 0.22), (-0.62, 0.2, 0.08)],
         [0.19, 0.11, 0.07, 0.065], under, n=10, soft=3, name='leg')
    _paw((-0.56, 0.2, 0.06), skin, claw)
    # ---- 몸 바탕 (어두운 속털)
    loft([((x, 0, zc), ra, rb) for x, zc, ra, rb in WOLF_BODY], under, n=18, smooth=True, name='torso')
    # ---- 꼬리 (털 카드로 덥수룩, 낮게 늘어짐)
    tp = bez((-0.82, 0, 0.88), (-1.15, -0.02, 0.86), (-1.24, -0.04, 0.42), 10)
    tube(tp, [0.07, 0.08, 0.085, 0.08, 0.075, 0.065, 0.055, 0.045, 0.035, 0.02, 0.008], under, n=8, name='tail')
    for i, p in enumerate(tp[:-1]):
        T = (V(*tp[i + 1]) - V(*p)).normalized()
        for k in range(9):
            a = 2 * math.pi * k / 9 + i * 0.4
            up = V(0, 0, 1)
            S = T.cross(up).normalized(); U = S.cross(T).normalized()
            nv = (S * math.cos(a) + U * math.sin(a))
            card(rnd.choice([furd, furm, furd, furl]), tuple(V(*p) + nv * 0.05), T * 0.9 + nv * 0.5, nv,
                 0.26 + 0.1 * math.sin(i / 10 * math.pi), 0.045, lift=0.3, curl=0.04,
                 side_bend=rnd.uniform(-0.3, 0.3))
    # ---- 몸 털: 등 · 옆구리 (뒤로 눕고 아래로 늘어짐), 어깨 갈기는 길게
    for i in range(44):
        x = -0.86 + i * 0.038 + rnd.uniform(-0.01, 0.01)
        for k in range(24):
            a = math.radians(-115 + k * 230 / 23 + rnd.uniform(-5, 5)) + (math.pi if False else 0)
            # a: -115..115 을 위 (+90) 중심으로 -> 실제 각 = 90 + (a)
            ang = math.pi / 2 + a
            mane = max(0.0, min(1.0, (x - 0.2) / 0.35))
            top = math.sin(ang)          # 1 = 등
            L = 0.15 + 0.07 * max(top, 0) + 0.2 * mane
            belly = top < -0.55
            mats = [furp, furl, furm] if belly else ([furd, furd, furm, furl] if top > 0.3 else [furd, furm, furm])
            fur_at(x, ang, L * (0.7 if belly else 1.0), 0.042 + 0.012 * mane, back=1.0 - 0.3 * mane,
                   lift=0.32 + 0.2 * mane, mats=mats)
    # ---- 목 + 머리 (어깨보다 낮게 앞으로 내밀어 으르렁)
    tube([(0.55, 0, 1.0), (0.8, 0, 0.92), (0.98, 0, 0.84)], [0.3, 0.25, 0.2], under, n=14, name='neck')
    for i in range(10):
        x = 0.62 + i * 0.04
        for k in range(16):
            ang = math.radians(-100 + k * 290 / 15 + rnd.uniform(-6, 6))
            r = 0.3 - 0.1 * (i / 10)
            zc = 1.0 - 0.17 * (i / 10)
            nv = V(0.15, math.cos(ang), math.sin(ang)).normalized()
            p = V(x, math.cos(ang) * r, zc + math.sin(ang) * r)
            d = V(-1, 0, 0) + nv * 0.5 + V(0, 0, -0.3) + V(rnd.uniform(-0.2, 0.2), 0, rnd.uniform(-0.2, 0.2))
            card(rnd.choice([furd, furm, furl, furm]), tuple(p), d, nv, 0.3 + rnd.uniform(0, 0.14), 0.05,
                 lift=0.45, curl=0.1, side_bend=rnd.uniform(-0.3, 0.3))
    flush()
    before = snap()
    hx, hz = 1.05, 0.84
    # 머리뼈: 각진 껍질 (이마 · 광대 · 주둥이 면이 또렷)
    hull([(0.92, -0.15, 0.96), (0.92, 0.15, 0.96), (0.9, -0.17, 0.8), (0.9, 0.17, 0.8), (0.95, -0.12, 0.7),
          (0.95, 0.12, 0.7), (1.05, -0.155, 0.9), (1.05, 0.155, 0.9), (1.08, -0.14, 0.76), (1.08, 0.14, 0.76),
          (1.02, 0, 1.0), (1.14, -0.1, 0.92), (1.14, 0.1, 0.92)], furm, name='skull')
    hull([(1.1, -0.1, 0.92), (1.1, 0.1, 0.92), (1.16, -0.08, 0.76), (1.16, 0.08, 0.76), (1.46, -0.05, 0.8),
          (1.46, 0.05, 0.8), (1.44, -0.045, 0.72), (1.44, 0.045, 0.72), (1.28, 0, 0.88)], furl, name='snout')
    hull([(0.98, -0.14, 0.96), (0.98, 0.14, 0.96), (1.16, -0.115, 0.915), (1.16, 0.115, 0.915), (1.08, 0, 0.99),
          (1.02, -0.1, 1.0), (1.02, 0.1, 1.0)], furd, name='brow')
    for k in range(4):     # 콧등 주름 (으르렁)
        x = 1.2 + k * 0.05
        tube([(x, -0.07, 0.855), (x + 0.012, 0, 0.885 - k * 0.006), (x, 0.07, 0.855)],
             [0.01, 0.014, 0.01], furd, n=5, into=True)
    ball((1.48, 0, 0.775), 0.042, nose, n=10, rings=5, sq=(1, 1.15, 0.75))
    hull([(1.06, -0.09, 0.72), (1.06, 0.09, 0.72), (1.36, -0.045, 0.56), (1.36, 0.045, 0.56),
          (1.34, -0.04, 0.5), (1.34, 0.04, 0.5), (1.1, -0.08, 0.64), (1.1, 0.08, 0.64)], furp, name='jaw')
    hull([(1.1, -0.075, 0.77), (1.1, 0.075, 0.77), (1.45, -0.035, 0.73), (1.45, 0.035, 0.73),
          (1.35, -0.035, 0.57), (1.35, 0.035, 0.57), (1.12, 0, 0.68)], maw, name='maw')
    tube([(1.12, -0.078, 0.772), (1.28, -0.064, 0.748), (1.45, -0.04, 0.73)], [0.016, 0.014, 0.01], gum, n=6,
         into=True)
    for y in (-0.055, 0.055):
        spike((1.39, y, 0.745), (1.41, y, 0.6), 0.024, fang, n=6, bend=(1.42, y, 0.67))
        spike((1.3, y, 0.585), (1.3, y, 0.71), 0.02, fang, n=6)
    for x in (1.17, 1.23, 1.29, 1.34):
        spike((x, -0.065, 0.76), (x, -0.066, 0.71), 0.011, fang, n=4)
        spike((x - 0.02, -0.055, 0.6), (x - 0.02, -0.056, 0.64), 0.01, fang, n=4)
    for y in (-0.11, 0.11):          # 귀: 뒤로 젖힌 뾰족 귀 (안쪽 밝게)
        hull([(0.97, y - 0.08, 0.95), (0.97, y + 0.08, 0.95), (0.92, y, 1.01), (0.88, y, 0.95),
              (0.79, y * 1.4, 1.33)], furd, name="ear")
        hull([(0.965, y * 1.2 - 0.04 * (1 if y < 0 else -1) - 0.03, 0.97), (0.95, y * 1.25, 0.97),
              (0.83, y * 1.42, 1.25)], furp, name="ear_in")
    for y in (-0.128, 0.128):        # 눈: 가는 사선
        hull([(1.06, y * 1.03, 0.87), (1.15, y * 0.96, 0.896), (1.16, y * 0.96, 0.876), (1.07, y * 1.03, 0.852)],
             eye, name='eye')
    # 뺨 털 · 턱 밑 털 (뒤로 뻗는 볼수염)
    for y in (-1, 1):
        for k in range(12):
            card(rnd.choice([furm, furl, furd]), (1.04 - k * 0.012, 0.15 * y, 0.9 - k * 0.026),
                 (-0.9, 0.5 * y, -0.25 - k * 0.12), (0, y, 0), 0.17 + rnd.uniform(0, 0.06), 0.035, lift=0.35)
    for k in range(6):
        card(furp, (1.1 + k * 0.03, -0.04 + 0.016 * k, 0.6), (-0.3, 0, -1), (0, -1, -0.2), 0.12, 0.03, lift=0.2)
    for y in (-1, 1):      # 이마 · 머리 위 짧은 털
        for k in range(10):
            card(furd, (1.06 - k * 0.03, 0.07 * y, 0.98 - k * 0.004), (-1, 0.3 * y, 0.15), (0, 0.3 * y, 1), 0.14,
                 0.035, lift=0.3)
    tube([(1.0, -0.155, 0.97), (1.07, -0.162, 0.87), (1.16, -0.13, 0.78)], [0.01, 0.013, 0.008],
         toon('scar', '#a08878', light='#e0c4ae', var=0.05), n=5)
    flush()
    grow(before, (0.98, 0, 0.84), 1.36)
    # ---- 가까운 다리 (앞: 버팀 / 뒤: 웅크림) — 굵고 짧게, 윗다리 털
    tube([(0.42, -0.2, 0.84), (0.52, -0.23, 0.46), (0.62, -0.24, 0.18), (0.72, -0.24, 0.08)],
         [0.2, 0.11, 0.08, 0.075], under, n=12, soft=3, name='leg')
    _paw((0.78, -0.24, 0.06), skin, claw, s=1.1)
    tube([(-0.6, -0.18, 0.82), (-0.42, -0.21, 0.46), (-0.62, -0.22, 0.2), (-0.52, -0.22, 0.08)],
         [0.23, 0.12, 0.075, 0.07], under, n=12, soft=3, name='leg')
    _paw((-0.46, -0.22, 0.06), skin, claw, s=1.05)
    # 다리 털: 네 다리 둘레에 아래 · 뒤로 눕는 카드 (위는 길고 발목으로 갈수록 짧게)
    for legp in (((0.38, 0.18, 0.8), (0.44, 0.2, 0.46), (0.47, 0.21, 0.16)),
                 ((-0.6, 0.17, 0.78), (-0.48, 0.19, 0.44), (-0.66, 0.2, 0.2)),
                 ((0.42, -0.2, 0.84), (0.52, -0.23, 0.46), (0.62, -0.24, 0.16)),
                 ((-0.6, -0.18, 0.82), (-0.42, -0.21, 0.46), (-0.6, -0.22, 0.18))):
        pts, _ = cr(legp, [0, 0, 0], 4)
        for i, p in enumerate(pts[:-1]):
            f = i / (len(pts) - 1)
            T = (V(*pts[i + 1]) - V(*p)).normalized()
            S0 = T.cross(V(0, 1, 0)).normalized(); U0 = T.cross(S0).normalized()
            r = 0.15 * (1 - f) + 0.055 * f
            for k in range(10):
                a = 2 * math.pi * k / 10 + i * 0.5
                nv = S0 * math.cos(a) + U0 * math.sin(a)
                q = V(*p) + nv * r * 0.75
                card(rnd.choice([furd, furm, furl] if legp[0][1] < 0 else [furd, furd, furm]), tuple(q),
                     tuple(T * 0.8 + V(-0.35, 0, 0) + nv * 0.25), tuple(nv), 0.12 * (1 - f) + 0.06, 0.04 - 0.012 * f,
                     lift=0.25, curl=0.05, side_bend=rnd.uniform(-0.3, 0.3))
    flush()


# ================================================================ 서양 드래곤
def _foot(c, fwd, mat, claw, s=1.0, toes=4):
    c = V(*c)
    ball(tuple(c + V(0.02, 0, 0.02)), 0.11 * s, mat, n=12, rings=6, sq=(1.25, 0.9, 0.6), into=True)
    for k in range(toes):
        y = (k - (toes - 1) / 2) * 0.055 * s
        b = c + V(0.07 * s * fwd, y, 0.0)
        tip_b = b + V(0.1 * s * fwd, y * 0.5, -0.02)
        tube([tuple(b), tuple(b.lerp(tip_b, 0.5) + V(0, 0, 0.025 * s)), tuple(tip_b)], [0.034 * s, 0.03 * s, 0.026 * s],
             mat, n=7, into=True)
        spike(tuple(tip_b), tuple(tip_b + V(0.09 * s * fwd, y * 0.3, -0.07 * s)), 0.026 * s, claw, n=6,
              bend=tuple(tip_b + V(0.08 * s * fwd, 0, 0.0)))
    # 뒤 며느리 발톱
    spike(tuple(c + V(-0.08 * s * fwd, 0, 0.02)), tuple(c + V(-0.16 * s * fwd, 0, -0.04)), 0.02 * s, claw, n=5)


def _wing(sh, el, wr, tips, back, mem, bone, claw, bulge, nrm, rnd, tear=True):
    """박쥐 날개: 위팔 · 아래팔 · 손목 (마디 혹) + 손가락 넷, 손가락 사이 막은 깊게 파인 호 + 찢긴 자리."""
    S, E, Wr = V(*sh), V(*el), V(*wr)
    tube([sh, tuple(S.lerp(E, 0.5) + V(0, 0, 0.03)), el], [0.09, 0.07, 0.075], bone, n=10, into=True)
    tube([el, tuple(E.lerp(Wr, 0.5)), wr], [0.075, 0.05, 0.06], bone, n=10, into=True)
    ball(el, 0.08, bone, n=10, rings=6, into=True)
    ball(wr, 0.068, bone, n=10, rings=6, into=True)
    spike(wr, tuple(Wr + V(0.06, 0, 0.2)), 0.04, claw, n=6, bend=tuple(Wr + V(-0.02, 0, 0.14)))
    spike(el, tuple(E + V(-0.12, 0, 0.12)), 0.035, claw, n=6)
    outline = []
    pts = [V(*t) for t in tips] + [V(*back)]
    for i, t in enumerate(tips):
        T = V(*t)
        kn = Wr.lerp(T, 0.45) + (T - Wr).cross(V(0, 1, 0)).normalized() * 0.035
        tube([tuple(Wr), tuple(kn), tuple(T)], [0.04, 0.03, 0.006], bone, n=7, into=True)
        ball(tuple(kn), 0.034, bone, n=8, rings=5, into=True)
        outline.append(T)
        nxt = pts[i + 1]
        m = 9
        for j in range(1, m):
            f = j / m
            q = T.lerp(nxt, f)
            sc = 0.26 * math.sin(f * math.pi) + 0.02
            p = q.lerp(Wr, sc)
            if tear and rnd.random() < 0.28:   # 찢긴 홈: 안쪽으로 V 자
                p = p.lerp(Wr, rnd.uniform(0.05, 0.12))
            outline.append(p)
    outline.append(V(*back))
    outline += [V(*back).lerp(S, 0.5), S, E]
    bm = bmesh.new()
    c = bm.verts.new(Wr)
    vs = [bm.verts.new(p) for p in outline]
    for a, b in zip(vs, vs[1:]):
        bm.faces.new((c, a, b))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    nv = V(*nrm); rmax = max((p - Wr).length for p in outline)
    for v in bm.verts:
        if v.is_boundary:
            continue
        d = (v.co - Wr).length / rmax
        v.co += nv * bulge * math.sin(min(1.0, d) * math.pi) * 0.5
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _link(bm, 'membrane', mem, smooth=True, sharp_angle=89)
    ob.visible_shadow = False
    return ob


def arm_dragon():
    rnd = random.Random(3)
    red = toon('red', '#86160e', light='#c42a1a', shadow='#260507', hi='#ff9058', pat='scales', pat_k=0.45, pat_scale=30,
               bump=0.35, spec=0.45, gloss=0.3, var=0.12)
    redd = toon('redd', '#5e120c', light='#a8301e', shadow='#1c0406', hi='#f08050', pat='scales', pat_k=0.4, pat_scale=30,
                bump=0.35, spec=0.3, var=0.12)
    plate = toon('plate', '#d2ac74', light='#fbe6b4', shadow='#5a3420', spec=0.5, gloss=0.3, var=0.08)
    mem = toon('mem', '#7e1812', light='#d04a2a', shadow='#2e080c', glowy=0.25, var=0.18)
    mem_in = toon('mem_in', '#c07a50', light='#f6d09a', shadow='#5a2c22', glowy=0.25, var=0.16)
    bone = toon('bone', '#7a1a12', light='#d4603e', shadow='#26080a', spec=0.4, gloss=0.3)
    horn = toon('horn', '#c4ac80', light='#fbf0d2', shadow='#4a3626', spec=0.6, gloss=0.25, var=0.1)
    claw = toon('claw', '#1c1412', light='#7a6050', spec=0.8, gloss=0.2)
    spk = toon('spk', '#4e0f0c', light='#b8482a', shadow='#1a0608', spec=0.45, gloss=0.25)
    maw = toon('maw', '#38100c', light='#7a241a', rim=0.2)
    tooth = toon('tooth', '#efe4c8', light='#fffbee', shadow='#7a6852', spec=0.5)
    eye = glow('eye', '#ffb020', core='#fff6c0')
    # ---- 먼 날개 (머리 뒤로 솟음, 안쪽 면이 보여 밝은 막)
    _wing((0.05, 0.22, 1.28), (-0.05, 0.42, 1.85), (0.3, 0.55, 2.6),
          [(0.75, 0.62, 3.02), (1.3, 0.66, 2.82), (1.62, 0.6, 2.32), (1.55, 0.52, 1.8)], (0.25, 0.3, 1.25),
          mem_in, bone, claw, 0.12, (0, 1, 0), rnd)
    # ---- 먼 다리
    tube([(-0.5, 0.22, 0.84), (-0.28, 0.27, 0.5), (-0.55, 0.28, 0.24), (-0.45, 0.28, 0.08)],
         [0.2, 0.12, 0.08, 0.07], redd, n=12, soft=3, name='leg')
    _foot((-0.38, 0.28, 0.06), 1, redd, claw)
    tube([(0.32, 0.24, 1.0), (0.24, 0.27, 0.6), (0.42, 0.28, 0.26), (0.5, 0.28, 0.08)],
         [0.16, 0.1, 0.075, 0.07], redd, n=12, soft=3, name='leg')
    _foot((0.56, 0.28, 0.06), 1, redd, claw)
    # ---- 꼬리 + 등 지느러미 + 끝 칼날
    tp, tr = cr([(-0.8, 0, 0.8), (-1.1, 0, 0.6), (-1.42, -0.05, 0.42), (-1.75, -0.12, 0.38), (-2.02, -0.2, 0.5),
                 (-2.18, -0.26, 0.72), (-2.22, -0.28, 0.92)], [0.2, 0.15, 0.115, 0.085, 0.062, 0.045, 0.025], 4)
    tube(tp, tr, red, n=16, name='tail')
    bands(tp[:-3], [r * 1.0 for r in tr[:-3]], plate, arc=55, n=7, inner=1.0, lip=1.07, gap=0.05)
    for i in range(0, len(tp) - 2):
        a, b = V(*tp[i]), V(*tp[i + 1])
        T = (b - a).normalized()
        U = (V(0, 0, 1) - T * T.z).normalized()
        r = tr[i]
        blade_fin(spk, tuple(a + U * r * 0.8), tuple(T), tuple(U), r * (1.1 if i % 2 == 0 else 0.7), rake=0.6,
                  th=r * 0.12)
    tip = V(*tp[-1])
    for sgn in (-1, 1):   # 끝 가시 둘 (화살 깃처럼 갈라짐)
        hull_into(spk, [tip + V(0.0, -0.02, -0.03), tip + V(0.0, 0.02, -0.03), tip + V(0.1 * sgn, 0, 0.05),
                        tip + V(0.2 * sgn, 0, 0.3), tip + V(0.03 * sgn, -0.015, 0.12), tip + V(0.03 * sgn, 0.015, 0.12)])
    spike(tuple(tip), tuple(tip + V(-0.02, -0.02, 0.36)), 0.035, spk, n=6)
    # ---- 몸통 (가슴을 들고 선 자세) + 배 비늘판
    secs = [((-0.95, 0, 0.8), 0.16, 0.17), ((-0.7, 0, 0.82), 0.27, 0.29), ((-0.35, 0, 0.88), 0.31, 0.34),
            ((0.0, 0, 0.98), 0.33, 0.39), ((0.28, 0, 1.1), 0.31, 0.37), ((0.48, 0, 1.22), 0.22, 0.25)]
    loft(secs, red, n=20, smooth=True, name='torso')
    bp, br = cr([(x, 0, z) for (x, y, z), ra, rb in secs[1:]], [rb for _, ra, rb in secs[1:]], 3)
    bands(bp, [r * 0.97 for r in br], plate, arc=50, n=9, inner=1.0, lip=1.12, gap=0.0)
    # ---- 목 (S 자로 위로) + 목 앞 비늘판 + 목 · 등 지느러미
    np_, nr_ = cr([(0.4, 0, 1.12), (0.6, 0, 1.38), (0.66, 0, 1.66), (0.7, 0, 1.88), (0.84, 0, 2.02)],
                  [0.25, 0.19, 0.155, 0.14, 0.13], 4)
    tube(np_, nr_, red, n=16, name='neck')
    bands(np_[1:-2], nr_[1:-2], plate, arc=62, n=9, down=(1, 0, -0.35), inner=1.0, lip=1.12, gap=0.0)
    spine = list(reversed(np_)) + [V(0.2, 0, 1.15), V(-0.1, 0, 1.07), V(-0.4, 0, 0.98), V(-0.7, 0, 0.9)]
    sr = list(reversed(nr_)) + [0.36, 0.38, 0.33, 0.28]
    sp_pts, sp_r = cr([tuple(p) for p in spine], sr, 2)
    for i in range(1, len(sp_pts) - 1, 1):
        a, b = V(*sp_pts[i]), V(*sp_pts[i + 1])
        T = (a - b).normalized()          # 뒤쪽 -> 앞쪽 (지느러미는 뒤로 눕게 -T 쪽)
        U = (V(0, 0, 1) - T * T.z); U.y = 0; U.normalize()
        Nn = U
        h = 0.09 + 0.06 * (i % 2) + 0.04 * min(1, i / 8)
        blade_fin(spk, tuple(a + Nn * sp_r[i] * 0.85), tuple(-T), tuple(Nn), h, rake=0.65, th=0.02)
    # ---- 머리: 각진 쐐기 (껍질 면) + 눈썹 혹 + 줄 진 뿔 + 볼 가시 + 벌린 턱
    flush()
    before = snap()
    # 머리뼈 (뒤 넓고 앞으로 좁아지는 쐐기) + 콧등
    hull_into(red, [(0.72, -0.085, 2.09), (0.72, 0.085, 2.09), (0.7, -0.1, 1.98), (0.7, 0.1, 1.98),
                    (0.86, -0.12, 2.1), (0.86, 0.12, 2.1), (0.9, -0.125, 1.96), (0.9, 0.125, 1.96),
                    (1.04, -0.08, 2.06), (1.04, 0.08, 2.06), (1.06, -0.085, 1.95), (1.06, 0.085, 1.95),
                    (1.3, -0.048, 2.0), (1.3, 0.048, 2.0), (1.33, -0.045, 1.95), (1.33, 0.045, 1.95),
                    (1.36, 0, 1.975), (0.95, 0, 2.1)])
    # 눈썹 혹 (눈 위로 튀어나와 그늘을 만듦) + 뒤로 뻗는 가시
    for y in (-1, 1):
        hull_into(redd, [(0.84, 0.095 * y, 2.1), (1.02, 0.08 * y, 2.08), (1.03, 0.115 * y, 2.075),
                         (0.92, 0.15 * y, 2.08), (0.86, 0.14 * y, 2.12), (0.94, 0.1 * y, 2.135),
                         (0.9, 0.13 * y, 2.05)])
        spike((0.88, 0.13 * y, 2.11), (0.7, 0.2 * y, 2.2), 0.026, spk, n=6)
        ball((1.31, 0.032 * y, 1.995), 0.013, maw, n=6, rings=4, into=True)
        for k in range(3):     # 콧등 작은 뿔 줄
            spike((1.24 - k * 0.09, 0.03 * y, 2.01 + k * 0.012), (1.22 - k * 0.09, 0.045 * y, 2.06 + k * 0.012),
                  0.014, horn, n=5)
    # 아래턱 (벌림) + 입 속
    hull_into(red, [(0.76, -0.085, 1.94), (0.76, 0.085, 1.94), (0.9, -0.095, 1.89), (0.9, 0.095, 1.89),
                    (1.24, -0.042, 1.78), (1.24, 0.042, 1.78), (1.27, -0.035, 1.75), (1.27, 0.035, 1.75),
                    (0.84, -0.075, 1.83), (0.84, 0.075, 1.83), (1.05, 0, 1.76)])
    hull_into(maw, [(0.84, -0.08, 1.95), (0.84, 0.08, 1.95), (1.3, -0.04, 1.952), (1.3, 0.04, 1.952),
                    (1.22, -0.036, 1.81), (1.22, 0.036, 1.81)])
    tube([(0.9, 0, 1.88), (1.08, 0, 1.86), (1.2, 0.01, 1.9)], [0.035, 0.03, 0.015],
         toon('tongue', '#6a1a1e', light='#c04a48', spec=0.6), n=8, sq=(0.5, 1.0), into=True)
    for i in range(6):
        x = 0.97 + i * 0.056
        for y in (-1, 1):
            spike((x, 0.066 * y - y * i * 0.004, 1.955), (x + 0.01, 0.066 * y - y * i * 0.004, 1.905 + i * 0.003),
                  0.012 + 0.004 * (i == 4), tooth, n=5)
            spike((x - 0.03, 0.062 * y - y * i * 0.005, 1.815 - i * 0.008), (x - 0.025, 0.062 * y - y * i * 0.005,
                                                                             1.86 - i * 0.007), 0.011, tooth, n=5)
    for y in (-1, 1):
        # 큰 뿔 (뒤로 휘어 올라감, 마디 줄) + 작은 뿔 + 볼 · 턱 가시 프릴 (부채)
        spike((0.82, 0.08 * y, 2.1), (0.36, 0.2 * y, 2.44), 0.058, horn, n=10, bend=(0.58, 0.1 * y, 2.4),
              ridges=7)
        spike((0.76, 0.1 * y, 2.04), (0.42, 0.24 * y, 2.1), 0.036, horn, n=8, bend=(0.6, 0.2 * y, 2.14),
              ridges=5)
        for k in range(6):
            t = k / 5
            b = (0.8 + 0.12 * t, 0.1 * y, 2.0 - 0.17 * t)
            e = (0.52 + 0.18 * t, (0.24 - 0.06 * t) * y, 1.98 - 0.3 * t)
            spike(b, e, 0.028 - 0.003 * k, spk, n=6)
    # 눈: 눈썹 밑 가는 아몬드 (작게 · 빛나게)
    for y in (-1, 1):
        hull([(0.95, 0.118 * y, 2.062), (1.01, 0.108 * y, 2.072), (1.03, 0.104 * y, 2.062), (0.97, 0.114 * y, 2.05)],
             eye, name='eye')
    flush()
    grow(before, (0.82, 0, 2.0), 1.5)
    # ---- 가까운 다리 (뒤: 굵은 허벅지 · 역관절 / 앞: 곧게 버팀) + 무릎 가시
    ball((-0.52, -0.26, 0.74), 0.26, red, n=14, rings=9, sq=(1.35, 0.55, 1.0))
    tube([(-0.45, -0.3, 0.74), (-0.26, -0.32, 0.46), (-0.52, -0.32, 0.22), (-0.42, -0.32, 0.07)],
         [0.19, 0.12, 0.08, 0.07], red, n=14, soft=3, name='leg')
    _foot((-0.36, -0.32, 0.06), 1, red, claw)
    spike((-0.28, -0.34, 0.47), (-0.16, -0.36, 0.56), 0.03, spk, n=6)
    ball((0.3, -0.27, 0.98), 0.2, red, n=14, rings=9, sq=(1.0, 0.6, 1.2))
    tube([(0.32, -0.28, 1.0), (0.24, -0.31, 0.6), (0.42, -0.32, 0.26), (0.5, -0.32, 0.08)],
         [0.18, 0.12, 0.08, 0.07], red, n=14, soft=3, name='leg')
    _foot((0.57, -0.32, 0.06), 1, red, claw)
    spike((0.25, -0.33, 0.62), (0.12, -0.36, 0.66), 0.03, spk, n=6)
    # ---- 가까운 날개 (뒤로 · 위로 크게 펼침, 바깥 면 진홍)
    _wing((0.05, -0.26, 1.3), (-0.22, -0.5, 1.84), (0.12, -0.64, 2.6),
          [(-0.5, -0.74, 2.86), (-1.2, -0.76, 2.58), (-1.75, -0.7, 2.0), (-1.85, -0.52, 1.3)],
          (-0.7, -0.28, 0.96), mem, bone, claw, 0.12, (0, -1, 0), rnd)
    flush()


# ================================================================ 기사단 (말 탄 기사 돌격)
def _place(ob, origin, xdir, zhint=(0, 0, 1)):
    X = Vector(xdir).normalized()
    Y = Vector(zhint).cross(X).normalized()
    Z = X.cross(Y).normalized()
    M = Matrix((X, Y, Z)).transposed().to_4x4()
    M.translation = Vector(origin)
    ob.matrix_world = M
    return ob


def arm_knight():
    rnd = random.Random(5)
    blue = toon('blue', '#1f3b86', light='#5a82d6', shadow='#0a1230', pat='cloth', pat_scale=60, bump=0.08,
                var=0.1)
    gold = toon('gold', '#b88a2c', light='#ffe08a', shadow='#4a2c0c', spec=0.9, gloss=0.2, metal=0.5)
    red = toon('redc', '#a11e1a', light='#e8553a', shadow='#3a0810', var=0.1)
    steel = toon('steel', '#727986', light='#eef1f6', shadow='#1a1c24', spec=1.0, gloss=0.12, metal=1.0, var=0.05)
    bay = toon('bay', '#4a2a1a', light='#9a6040', shadow='#1a0c08', spec=0.4, gloss=0.3, var=0.1)
    hoof = toon('hoof', '#221a16', light='#6a5a4c', spec=0.5)
    hair = toon('hair', '#1e1612', light='#6a4a36', shadow='#0a0606', var=0.1)
    leather = toon('leather', '#5a3420', light='#a8663e', spec=0.35)
    wood = toon('lwood', '#7e1410', light='#c83a26', shadow='#2a0608', deco=('spiral', '#efe4c6', 2.0), var=0.08)
    plume_r = toon('plume_r', '#b0201a', light='#f06a48', shadow='#3a0810', var=0.1)
    plume_w = toon('plume_w', '#d8d0c0', light='#fffaf0', shadow='#6a6070', var=0.08)
    dark = toon('dark', '#0c0a0a', rim=0.0)
    eye = toon('heye', '#0e0a08', spec=1.0, gloss=0.1)
    # ---------------- 말 몸 (마갑 속)
    body = [(-0.95, 1.32, 0.12, 0.14), (-0.85, 1.33, 0.26, 0.3), (-0.6, 1.32, 0.32, 0.36), (-0.2, 1.26, 0.31, 0.37),
            (0.2, 1.27, 0.31, 0.38), (0.5, 1.33, 0.3, 0.37), (0.7, 1.4, 0.22, 0.28), (0.8, 1.45, 0.12, 0.15)]
    loft([((x, 0, z), ra, rb) for x, z, ra, rb in body], bay, n=16, smooth=True, name='barrel')

    def bodyat(x):
        for a, b in zip(body, body[1:]):
            if a[0] <= x <= b[0]:
                t = (x - a[0]) / (b[0] - a[0])
                return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
        return body[0][1:] if x < body[0][0] else body[-1][1:]
    # ---------------- 다리 (달리는 자세)
    legs = [((0.55, 0.16, 1.0), (0.82, 0.16, 0.66), (1.06, 0.16, 0.44), (1.17, 0.16, 0.37)),      # 먼 앞: 뻗음
            ((-0.45, 0.18, 1.0), (-0.62, 0.18, 0.6), (-0.42, 0.18, 0.36), (-0.32, 0.18, 0.3)),     # 먼 뒤: 밑으로
            ((0.55, -0.16, 1.0), (0.86, -0.17, 0.8), (0.8, -0.17, 0.52), (0.7, -0.17, 0.46)),       # 가까운 앞: 접어 올림
            ((-0.55, -0.18, 1.0), (-0.95, -0.19, 0.62), (-1.17, -0.19, 0.38), (-1.3, -0.19, 0.3))]  # 가까운 뒤: 뒤로 참
    for a, b, c, d in legs:
        far = a[1] > 0
        m = bay
        tube([a, tuple(V(*a).lerp(V(*b), 0.4) + (V(*b) - V(*a)).cross(V(0, 1, 0)).normalized() * 0.03), b], [0.17, 0.13, 0.08], m, n=12, into=True)
        ball(b, 0.085, m, n=10, rings=6, into=True)
        tube([b, tuple(V(*b).lerp(V(*c), 0.5)), c], [0.075, 0.055, 0.06], m, n=10, into=True)
        ball(c, 0.072, m, n=10, rings=6, into=True)
        tube([c, d], [0.06, 0.062], m, n=10, into=True)
        D = (V(*d) - V(*c)).normalized()
        tube([d, tuple(V(*d) + D * 0.12)], [0.07, 0.088], hoof, n=12, into=True)
        for k in range(6):     # 발목 털 (깃)
            card(hair, tuple(V(*c).lerp(V(*d), 0.6) + V(0, (-0.03 if not far else 0.03), 0)),
                 tuple(-V(*(V(*d) - V(*c)))*0.2 + V(-0.6, rnd.uniform(-0.3, 0.3), -0.4)), (0, -1 if not far else 1, 0),
                 0.1, 0.022, lift=0.25)
    # ---------------- 목 · 머리 (말 목은 천으로 덮고, 얼굴엔 쇠 투구 판)
    nk = bez((0.55, 0, 1.45), (0.84, 0, 1.82), (1.06, 0, 1.96), 8)
    tube(nk, [0.26, 0.25, 0.23, 0.21, 0.19, 0.17, 0.16, 0.15, 0.14], blue, n=16, name='crinet')
    flush()
    hb0 = snap()
    # 머리: 이마 -> 긴 콧등 -> 주둥이, 둥근 볼 (각진 껍질 둘)
    hull_into(bay, [(0.98, -0.085, 2.06), (0.98, 0.085, 2.06), (0.94, -0.12, 1.9), (0.94, 0.12, 1.9),
                    (1.0, -0.13, 1.8), (1.0, 0.13, 1.8), (1.12, -0.12, 1.78), (1.12, 0.12, 1.78),
                    (1.1, -0.1, 1.98), (1.1, 0.1, 1.98)])
    hull_into(bay, [(1.06, -0.09, 1.98), (1.06, 0.09, 1.98), (1.1, -0.1, 1.8), (1.1, 0.1, 1.8),
                    (1.42, -0.065, 1.66), (1.42, 0.065, 1.66), (1.46, -0.06, 1.58), (1.46, 0.06, 1.58),
                    (1.38, -0.055, 1.5), (1.38, 0.055, 1.5), (1.24, -0.06, 1.6), (1.24, 0.06, 1.6)])
    hull_into(bay, [(1.12, -0.06, 1.74), (1.12, 0.06, 1.74), (1.36, -0.045, 1.5), (1.36, 0.045, 1.5),
                    (1.34, -0.04, 1.45), (1.34, 0.04, 1.45), (1.18, -0.05, 1.62), (1.18, 0.05, 1.62)])
    # 얼굴 쇠 판 (챈프런)
    hull_into(steel, [(1.0, -0.09, 2.08), (1.0, 0.09, 2.08), (1.1, -0.115, 1.95), (1.1, 0.115, 1.95),
                      (1.45, -0.07, 1.67), (1.45, 0.07, 1.67), (1.2, 0, 1.94), (1.44, -0.05, 1.6), (1.44, 0.05, 1.6)])
    spike((1.15, 0, 1.95), (1.26, 0, 2.06), 0.025, steel, n=6)
    for y in (-1, 1):
        hull_into(bay, [(0.98, 0.05 * y, 2.04), (1.02, 0.08 * y, 2.04), (1.0, 0.065 * y, 2.0), (0.93, 0.08 * y, 2.2)])
        ball((1.06, 0.125 * y, 1.91), 0.026, eye, n=8, rings=5, into=True)
        ball((1.44, 0.058 * y, 1.58), 0.02, dark, n=6, rings=4, into=True)
    # 고삐 · 재갈
    torus(0.03, 0.008, (1.34, -0.07, 1.6), rot=(90, 0, 0), mat=gold, n=12, m=4)
    flush()
    grow(hb0, (1.0, 0, 1.95), 1.32)          # 말 머리를 크게 (작게 봐도 말로 읽히게)
    tube(bez((1.45, -0.1, 1.5), (0.9, -0.16, 1.7), (0.28, -0.24, 1.92), 8), [0.01] * 9, leather, n=5, into=True)
    # 꼬리 (뒤로 흩날림)
    for k in range(26):
        b = V(-0.95, rnd.uniform(-0.05, 0.05), 1.42 + rnd.uniform(-0.04, 0.04))
        d = V(-1, rnd.uniform(-0.25, 0.25), rnd.uniform(-0.55, 0.0))
        card(hair, tuple(b), tuple(d), (0, rnd.choice([-1, 1]) * 0.3, 1), 0.55 + rnd.uniform(0, 0.25), 0.04,
             lift=0.1, curl=rnd.uniform(0.0, 0.15), side_bend=rnd.uniform(-0.3, 0.3))
    # ---------------- 마갑 (문장 천): 몸을 덮고 무릎 위까지 늘어짐, 돌격 바람에 뒤로 날림 + 금 테
    xs = [-1.02 + i * (1.84 / 24) for i in range(25)]
    prof = []
    for th in range(-100, 101, 10):
        prof.append(('arc', math.radians(th)))
    bm = bmesh.new()
    grid = []
    hem_pts = {-1: [], 1: []}
    for xi, x in enumerate(xs):
        zc, ra, rb = bodyat(min(max(x, -0.9), 0.75))
        ra = max(ra, 0.22) * 1.07; rb = max(rb, 0.24) * 1.06
        u = xi / (len(xs) - 1)
        row = []
        # 아래로 늘어진 부분 (가까운 쪽) -> 등 -> 먼 쪽
        hem = 0.8 + 0.04 * math.sin(x * 7.0) + (0.1 if x > 0.45 else 0) + (0.06 if x < -0.85 else 0)
        for side in (-1,):
            for j, f in enumerate((1.0, 0.75, 0.5, 0.25)):
                th = math.radians(100)
                z0 = zc + math.cos(th) * rb
                z = z0 + (hem - z0) * f
                fl = f * f
                yy = side * (math.sin(th) * ra + 0.03 + 0.07 * fl + 0.035 * fl * math.sin(x * 22 + 1.3))
                row.append((x - 0.22 * fl * (0.5 + 0.5 * (1 - u)) + 0.02 * math.sin(x * 22), yy, z))
            if True:
                hem_pts[side].append(row[0])
        for _, th in prof:
            row.append((x, math.sin(th) * ra, zc + math.cos(th) * rb))
        for f in (0.25, 0.5, 0.75, 1.0):
            th = math.radians(100)
            z0 = zc + math.cos(th) * rb
            z = z0 + (hem - z0) * f
            fl = f * f
            yy = (math.sin(th) * ra + 0.03 + 0.07 * fl + 0.035 * fl * math.sin(x * 22 + 1.3))
            row.append((x - 0.22 * fl * (0.5 + 0.5 * (1 - u)) + 0.02 * math.sin(x * 22), yy, z))
        hem_pts[1].append(row[-1])
        grid.append([bm.verts.new(p) for p in row])
    for A, B in zip(grid, grid[1:]):
        for k in range(len(A) - 1):
            bm.faces.new((A[k], A[k + 1], B[k + 1], B[k]))
    for R in (grid[0], grid[-1]):     # 앞 · 뒤 막
        bm.faces.new(R if R is grid[-1] else R[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cap = _link(bm, 'caparison', blue, smooth=True, sharp_angle=70)
    for side in (-1, 1):
        hp = hem_pts[side]
        tube([(p[0], p[1] + side * 0.006, p[2] + 0.025) for p in hp], [0.03] * len(hp), gold, n=6, sq=(0.5, 1.0),
             cap=True, into=True)
    # 마갑 위 문장: 금 십자 (크로스 파테) 둘 — 옆구리 · 가슴
    def cross_pattee(c, s, nrm, mat):
        c = V(*c); nv = V(*nrm).normalized()
        up = V(0, 0, 1); sd = up.cross(nv).normalized(); up = nv.cross(sd).normalized()
        th = 0.012
        for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            dvec = sd * ax + up * ay
            pvec = sd * ay + up * ax
            p_in = c + dvec * s * 0.12
            p_out = c + dvec * s
            pts = [p_in + pvec * s * 0.1, p_in - pvec * s * 0.1, p_out + pvec * s * 0.36, p_out - pvec * s * 0.36]
            hull_into(mat, [q + nv * th for q in pts] + [q - nv * th for q in pts])
        hull_into(mat, [c + (sd * a + up * b) * s * 0.13 + nv * th * k for a in (-1, 1) for b in (-1, 1) for k in (-1, 1)])
    zc, ra, rb = bodyat(-0.45)
    cross_pattee((-0.5, -(ra * 1.07 + 0.075), zc - 0.12), 0.2, (0, -1, 0), gold)
    # ---------------- 안장 (뒤 높은 등받이)
    hull_into(leather, [(-0.36, -0.2, 1.68), (-0.36, 0.2, 1.68), (-0.3, -0.18, 1.95), (-0.3, 0.18, 1.95),
                        (-0.24, -0.2, 1.68), (-0.24, 0.2, 1.68), (-0.26, -0.16, 1.96), (-0.26, 0.16, 1.96)])
    tube([(-0.33, -0.19, 1.96), (-0.31, 0, 1.99), (-0.33, 0.19, 1.96)], [0.018, 0.02, 0.018], gold, n=6, into=True)
    # ---------------- 기사 (왼쪽이 카메라 쪽: 방패를 보이고, 창은 오른팔에 끼워 말 목 위로 겨눔)
    lean = 0.14
    KS = 1.12
    def P(x, y, z):        # 앞으로 숙임 + 엉덩이 기준으로 조금 크게
        x, y, z = -0.08 + (x + 0.08) * KS, y * KS, 1.75 + (z - 1.75) * KS
        return (x + (z - 1.75) * lean, y, z)
    # 몸통 (겉옷 + 가슴판)
    hull_into(red, [P(-0.2, -0.15, 1.78), P(-0.2, 0.15, 1.78), P(0.06, -0.15, 1.78), P(0.06, 0.15, 1.78),
                    P(-0.18, -0.2, 2.12), P(-0.18, 0.2, 2.12), P(0.12, -0.19, 2.1), P(0.12, 0.19, 2.1),
                    P(-0.12, -0.22, 2.3), P(-0.12, 0.22, 2.3), P(0.06, -0.2, 2.3), P(0.06, 0.2, 2.3)])
    # 겉옷 자락 (허벅지 위로 펄럭)
    for side in (-1, 1):
        hull_into(red, [P(-0.22, 0.17 * side, 1.82), P(0.08, 0.17 * side, 1.82), P(0.1, 0.24 * side, 1.62),
                        P(-0.36, 0.25 * side, 1.6), P(-0.42, 0.22 * side, 1.66), P(-0.05, 0.19 * side, 1.84)])
    tube([P(-0.21, -0.16, 1.8), P(-0.07, -0.17, 1.83), P(0.08, -0.16, 1.82)], [0.018] * 3, gold, n=6, into=True)
    # 목가리개 · 어깨받이 (쇠)
    tube([P(-0.03, 0, 2.3), P(-0.02, 0, 2.38)], [0.11, 0.085], steel, n=12, into=True)
    for y in (-1, 1):
        ball(P(-0.04, 0.22 * y, 2.27), 0.1, steel, n=12, rings=7, sq=(1.1, 0.9, 0.85), into=True)
        for k in range(3):
            tube([P(-0.12, (0.24 + 0.01 * k) * y, 2.2 - k * 0.05), P(-0.04, (0.27 + 0.01 * k) * y, 2.22 - k * 0.05),
                  P(0.05, (0.24 + 0.01 * k) * y, 2.2 - k * 0.05)], [0.03, 0.035, 0.03], steel, n=6, into=True)
    # 투구 (큰 통 투구, 끝이 조금 뾰족) + 눈 틈 + 금 십자 띠 + 깃 장식
    flush()
    hb = snap()
    hc = V(0.108, 0, 2.52)          # 원래 크기로 만들고 아래에서 옮김
    loft([((hc.x, 0, 2.38), 0.12, 0.125), ((hc.x, 0, 2.5), 0.13, 0.135), ((hc.x, 0, 2.6), 0.125, 0.13),
          ((hc.x, 0, 2.66), 0.09, 0.095), ((hc.x, 0, 2.69), 0.03, 0.03)], steel, n=16, axis='Z', smooth=True,
         name='helm', sharp_angle=35)
    box((0.03, 0.2, 0.018), (hc.x + 0.122, 0, 2.53), mat=dark, bevel=0.0)
    box((0.022, 0.022, 0.24), (hc.x + 0.131, 0, 2.5), mat=gold, bevel=0.004)
    box((0.02, 0.24, 0.02), (hc.x + 0.128, 0, 2.565), mat=gold, bevel=0.004)
    for k in range(4):
        for y in (-1, 1):
            cyl(0.006, 0.01, (hc.x + 0.11, 0.05 * y, 2.44 - k * 0.025), axis='X', mat=dark, n=6)
    for k in range(9):         # 깃 장식 (붉은 · 흰 깃이 뒤로)
        y = (k - 4) * 0.018
        card(plume_r if k % 3 else plume_w, (hc.x, y, 2.68), (-1, y * 1.5, 0.35 - k * 0.02), (0, 0, 1),
             0.48 + 0.06 * (k % 2), 0.045, lift=0.35, curl=0.3, side_bend=rnd.uniform(-0.2, 0.2))
    flush()
    hn = V(*P(0.0, 0, 2.52))
    Mh = Matrix.Translation(hn) @ Matrix.Diagonal(Vector((KS, KS, KS, 1))) @ Matrix.Translation(-hc)
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in hb:
            ob.data.transform(Mh)
    # 가까운 다리 (쇠 다리 · 등자)
    tube([P(-0.06, -0.21, 1.78), P(0.16, -0.36, 1.58), P(0.2, -0.38, 1.5)], [0.085, 0.07, 0.065], steel, n=12,
         into=True)
    ball(P(0.2, -0.385, 1.5), 0.068, steel, n=10, rings=6, into=True)
    tube([P(0.2, -0.38, 1.5), (0.1, -0.38, 1.18), (0.08, -0.38, 1.1)], [0.062, 0.05, 0.048], steel, n=12, into=True)
    hull_into(steel, [(0.04, -0.42, 1.06), (0.04, -0.34, 1.06), (0.26, -0.39, 1.04), (0.05, -0.41, 1.14),
                      (0.05, -0.35, 1.14), (0.27, -0.38, 1.07)])
    torus(0.06, 0.01, (0.1, -0.38, 1.04), rot=(0, 0, 0), mat=gold, n=12, m=4)
    tube([(0.1, -0.36, 1.06), (0.0, -0.3, 1.45), (-0.05, -0.26, 1.7)], [0.012] * 3, leather, n=5, into=True)
    # 가까운 팔 (왼팔: 방패 + 고삐)
    tube([P(-0.04, -0.27, 2.2), P(-0.02, -0.34, 2.0), P(0.18, -0.3, 1.95)], [0.06, 0.055, 0.05], steel, n=10,
         soft=2, into=True)
    # 연 모양 방패 (붉은 바탕 · 금 테 · 금 십자): 카메라 쪽, 조금 앞으로 돌림
    sc = V(*P(0.06, -0.47, 1.95))
    rot = Matrix.Rotation(math.radians(24), 3, 'Z') @ Matrix.Rotation(math.radians(-6), 3, 'X')
    W2, H2 = 0.25, 0.43
    def sh_pt(s, t, off=0.0):
        # s: -1..1 가로, t: -1..1 세로 (아래 끝이 뾰족). 가로로 둥글게 굽음 (카메라 쪽 볼록)
        y = -0.07 * (1 - s * s) - off
        return sc + rot @ V(s * W2, y, t * H2)
    outline = []
    for k in range(9):        # 윗변 (조금 둥근)
        s = -1 + 2 * k / 8
        outline.append((s, 0.86 + 0.08 * (1 - s * s)))
    for k in range(1, 12):   # 옆 -> 아래 끝
        f = k / 12
        s = 1 - f
        t = 0.86 - f * 1.86 - 0.0
        s = (1 - f) * (1 - 0.15 * math.sin(f * math.pi))
        outline.append((s, 0.86 - 1.86 * f ** 1.15))
    outline.append((0.0, -1.0))
    left = [(-s, t) for s, t in reversed(outline[9:-1])]
    outline = outline + left
    front = [sh_pt(s, t) for s, t in outline] + [sh_pt(0, 0.1)]
    back = [sh_pt(s, t, -0.035) for s, t in outline]
    hull_into(red, front + back + [sh_pt(s, t, 0.0) for s in (-0.5, 0.5) for t in (-0.3, 0.4)])
    tube([sh_pt(s * 0.99, t * 0.99, 0.004) for s, t in outline + outline[:1]], [0.016] * (len(outline) + 1), gold,
         n=6, cap=False, into=True)
    # 방패 십자
    cc = sh_pt(0, 0.12, 0.012)
    nrm = (rot @ V(0, -1, 0))
    cross_pattee(tuple(cc), 0.15, tuple(nrm), gold)
    ball(tuple(sh_pt(0, 0.12, 0.02)), 0.022, gold, n=8, rings=5, into=True)
    # ---------------- 창 (오른팔에 끼워 말 목 너머로): 나선 무늬 자루 · 손 막이 · 쇠 촉 · 제비꼬리 깃발
    butt = V(*P(-0.6, 0.24, 2.1)); tipp = V(2.45, -0.2, 2.02)
    Lh = (tipp - butt).length
    bm = bmesh.new()
    prof = [(0.0, 0.03), (0.05, 0.04), (0.7, 0.034), (0.86, 0.045), (1.1, 0.055), (Lh * 0.55, 0.045),
            (Lh - 0.3, 0.025), (Lh - 0.26, 0.03)]
    tube_bm(bm, [(x, 0, 0) for x, r in prof], [r for x, r in prof], n=14, up=(0, 0, 1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    shaft = _link(bm, 'lance', wood, smooth=True, sharp_angle=60)
    _place(shaft, butt, tipp - butt)
    Mw = shaft.matrix_world.copy()
    def LW(x, y, z):
        return tuple(Mw @ V(x, y, z))
    # 손 막이 (넓은 원뿔, 앞이 넓음) + 쇠 촉 (마름모 단면)
    bm = bmesh.new()
    tube_bm(bm, [(0.74, 0, 0), (0.8, 0, 0), (0.98, 0, 0), (1.0, 0, 0)], [0.05, 0.07, 0.17, 0.165], n=18, up=(0, 0, 1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    vp = _link(bm, 'vamplate', steel, smooth=True, sharp_angle=40)
    vp.matrix_world = Mw
    bm = bmesh.new()
    tube_bm(bm, [(Lh - 0.28, 0, 0), (Lh - 0.2, 0, 0), (Lh - 0.12, 0, 0), (Lh + 0.12, 0, 0)],
            [0.03, 0.035, 0.05, 0.003], n=4, up=(0, 0, 1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    tp_ = _link(bm, 'lancetip', steel, smooth=True, sharp_angle=30)
    tp_.matrix_world = Mw
    for x in (Lh - 0.3, 0.72):
        bm = bmesh.new()
        tube_bm(bm, [(x - 0.015, 0, 0), (x + 0.015, 0, 0)], [0.04, 0.04], n=12, up=(0, 0, 1))
        g = _link(bm, 'ring', gold, smooth=True, sharp_angle=60); g.matrix_world = Mw
    # 깃발 (제비꼬리, 위 붉음 / 아래 금빛): 촉 뒤에서 뒤로 펄럭
    fl = toon('pennant', '#b3231c', light='#f26a44', shadow='#3a0810', deco=('split', '#d4a640', 'z', 0.0),
              var=0.1, glowy=0.2)
    bm = bmesh.new()
    x0 = Lh - 0.36; FL = 0.95; FH = 0.17
    def fpt(u, v):        # u 0..1 (뒤로), v -1..1 (아래..위)
        x = x0 - u * FL
        h = FH * (1 - 0.3 * u)
        z = v * h - 0.0 - u * 0.05
        y = 0.1 * u * math.sin(u * 8.5 + v * 0.9) + 0.025 * math.sin(u * 17 + v)
        return (x, y, z)
    def gridf(us, vfn):
        rows = []
        for u in us:
            vs = vfn(u)
            rows.append([bm.verts.new(fpt(u, v)) for v in vs])
        for A, B in zip(rows, rows[1:]):
            for k in range(len(A) - 1):
                bm.faces.new((A[k], A[k + 1], B[k + 1], B[k]))
    gridf([i / 20 * 0.66 for i in range(21)], lambda u: [-1 + 2 * k / 8 for k in range(9)])
    def tail(sign):
        def vf(u):
            g = (u - 0.66) / 0.34 * 0.75
            lo, hi = (g, 1.0) if sign > 0 else (-1.0, -g)
            return [lo + (hi - lo) * k / 4 for k in range(5)]
        return vf
    us = [0.66 + i / 10 * 0.34 for i in range(11)]
    gridf(us, tail(1)); gridf(us, tail(-1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    fo = _link(bm, 'pennant', fl, smooth=True, sharp_angle=80)
    fo.matrix_world = Mw @ Matrix.Translation((0, 0, 0))
    # 깃발 끈
    for v in (-1, 1):
        bm = bmesh.new()
        tube_bm(bm, [(x0 + 0.01, 0, v * FH * 0.95), (x0 + 0.01, 0.0, v * 0.02)], [0.008, 0.008], n=5, up=(1, 0, 0))
        g = _link(bm, 'tie', gold, smooth=True); g.matrix_world = Mw
    # 오른팔 (먼 쪽): 창을 겨드랑이에 끼움
    tube([P(-0.04, 0.27, 2.2), P(-0.1, 0.3, 2.0), LW(0.95, 0.0, -0.06)], [0.06, 0.055, 0.05], steel, n=10, soft=2,
         into=True)
    ball(LW(0.68, 0.0, -0.02), 0.06, steel, n=10, rings=6, into=True)
    flush()


WEAPONS = {
    'arm_pistol': (arm_pistol, (14, 18), NAVY, 14),
    'arm_su_wolf': (arm_su_wolf, (10, 30), NAVY),
    'arm_dragon': (arm_dragon, (10, 24), NAVY),
    'arm_knight': (arm_knight, (8, 28), NAVY),
}
