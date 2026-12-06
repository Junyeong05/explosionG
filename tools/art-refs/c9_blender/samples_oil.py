"""c11 `oil` 샘플 (2차): 서양 판타지 유화. 1차의 '찰흙' 을 버리고 세부를 조각으로.

- 둥근 저해상 덩이 대신: 각진 껍질(hull) 머리 · 따로 붙인 비늘판 · 줄 진 뿔 · 손가락뼈와 찢긴 막 ·
  끝이 뾰족한 털 카드 수백 장 (덩어리가 아니라 다발이 실루엣을 만듦)
- 작은 조각은 재질별로 한 메시에 모음 (Acc) — 렌더가 느려지지 않게

- arm_pistol  : 부싯돌 권총 (호두나무 · 새김 놋쇠 · 나팔 총구)
- arm_su_wolf : 다이어 울프 (털 카드 · 으르렁)
- arm_dragon  : 서양 붉은 드래곤 — 12-05 다시: 날개 펴고 내리꽂으며 불 뿜기 (Frazetta · 옛 D&D 표지 결)
- arm_knight  : 기사단 — 문장 마갑을 두른 말 위 기사, 창을 겨누고 돌격 (연 · 연 꼬리 깃발 · 연 모양 방패)

4차 (12-05, 그림체에 딱 맞는 무기 넷 = D&D · MtG 카드 그림 소재):
- arm_hammer : 공중 — 드워프 전쟁 망치 (각진 쇠 머리 · 놋 띠 · 불빛 룬, 가죽 감은 자루)
- arm_wizard : 광선 — 번개 마법사 (두건 · 흰 수염 · 금 테 푸른 옷, 비틀린 지팡이 수정에서 갈래 번개)
- arm_th_axe : 투척 — 바이킹 수염 도끼 (간 날 띠 · 새긴 뼈 손잡이, 돌며 날아가는 각도)
- arm_bear   : 소환수 — 전쟁 곰 (뒷발로 서서 앞발을 치켜듦, 가슴 겹판 · 사슬 갑옷 · 어깨 판 · 투구판)
카드 컷 (칠한 바탕) / 판 컷 (대상만) 은 style_oil_post 가 C11_CUT 으로 가름.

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
    """12-05 다시 (유저 "다시"): 서 있는 붉은 용 -> 내리꽂으며 불을 뿜는 용 (Frazetta · 옛 D&D 표지 결).
    날개 둘을 위로 활짝 (막 · 손가락뼈 · 찢긴 끝), 목은 활처럼 휘어 머리가 아래로, 턱에서 불 줄기가 앞 아래로.
    카드: 불 줄기 (바탕은 style_oil_post 의 칠한 판) / 판: 용 하나 (날개 편 실루엣), 입에 불씨만."""
    import os
    board = os.environ.get('C11_CUT') == 'board'
    rnd = random.Random(3)
    red = toon('red', '#86160e', light='#d8402a', shadow='#260507', hi='#ffb070', pat='scales', pat_k=0.45,
               pat_scale=30, bump=0.35, spec=0.45, gloss=0.3, var=0.12)
    redd = toon('redd', '#5e120c', light='#a8301e', shadow='#1c0406', hi='#f08050', pat='scales', pat_k=0.4,
                pat_scale=30, bump=0.35, spec=0.3, var=0.12)
    plate = toon('plate', '#d2a064', light='#ffe0a0', shadow='#5a3420', spec=0.5, gloss=0.3, var=0.08)
    mem = toon('mem', '#6a1410', light='#c8462a', shadow='#22060a', glowy=0.2, var=0.2)
    mem_in = toon('mem_in', '#b8643c', light='#f8c888', shadow='#4e2018', glowy=0.35, var=0.18)
    # 판 컷: 먼 날개도 붉은 막 (밝은 안쪽 면이 막대처럼 읽혀 실루엣을 가름)
    mem_far = toon('mem_far', '#8e2a18', light='#d86a3e', shadow='#2e0a0a', glowy=0.3, var=0.18) if board else mem_in
    bone = toon('bone', '#6a1610', light='#d0603e', shadow='#200608', spec=0.4, gloss=0.3)
    horn = toon('horn', '#c4ac80', light='#fbf0d2', shadow='#4a3626', spec=0.6, gloss=0.25, var=0.1)
    claw = toon('claw', '#1c1412', light='#7a6050', spec=0.8, gloss=0.2)
    spk = toon('spk', '#3e0c0a', light='#b8482a', shadow='#140406', spec=0.45, gloss=0.25)
    maw = toon('maw', '#3a0e08', light='#c0501e', rim=0.1)
    tooth = toon('tooth', '#efe4c8', light='#fffbee', shadow='#7a6852', spec=0.5)
    eye = glow('eye', '#ffb020', core='#fff6c0')
    f_out = glow('dr_fo', '#c8301a', core='#ff8a30')
    f_in = glow('dr_fi', '#ffb040', core='#fff4c8')
    f_core = glow('dr_fc', '#ffe090', core='#fffdf0')

    # ---- 몸 선 (옆에서 본 등뼈): 꼬리 끝 -> 엉덩이 -> 가슴 -> 활 모양 목 (머리는 아래로)
    # 엉덩이가 가슴보다 높다 = 앞으로 내리꽂는 자세
    # ---- 먼 날개 (몸 너머, 앞쪽으로 펼쳐 머리 위에 솟음: 안쪽 면이 보여 밝은 막)
    _wing((0.12, 0.24, 0.72), (0.46, 0.5, 1.4), (0.92, 0.62, 2.1),
          [(1.5, 0.7, 3.0), (0.9, 0.72, 3.3), (0.2, 0.68, 3.05), (-0.36, 0.5, 2.0)], (-0.5, 0.26, 0.78),
          mem_far, bone, claw, 0.14, (0, 1, 0), rnd)
    # ---- 먼 다리 (뒤로 끌림 / 앞발은 웅크림)
    tube([(-0.62, 0.2, 0.62), (-0.86, 0.24, 0.42), (-1.1, 0.25, 0.36), (-1.28, 0.25, 0.3)],
         [0.17, 0.11, 0.07, 0.06], redd, n=12, soft=3, name='leg')
    _foot((-1.34, 0.25, 0.28), -1, redd, claw, s=0.9)
    tube([(0.18, 0.2, 0.3), (0.12, 0.24, 0.08), (0.34, 0.25, -0.04), (0.44, 0.25, -0.02)],
         [0.13, 0.09, 0.065, 0.06], redd, n=12, soft=3, name='leg')
    _foot((0.48, 0.25, -0.03), 1, redd, claw, s=0.85)
    # ---- 꼬리 (뒤로 길게 S 자, 끝은 위로 말림) + 배 비늘판 + 지느러미 + 끝 칼날
    tp, tr = cr([(-0.7, 0, 0.66), (-1.05, 0, 0.76), (-1.45, -0.04, 0.94), (-1.85, -0.08, 1.02), (-2.2, -0.1, 0.92),
                 (-2.45, -0.1, 1.02), (-2.58, -0.08, 1.24)], [0.22, 0.17, 0.125, 0.09, 0.065, 0.045, 0.025], 4)
    tube(tp, tr, red, n=16, name='tail')
    bands(tp[:-4], tr[:-4], plate, arc=55, n=7, inner=1.0, lip=1.07, gap=0.05)
    for i in range(0, len(tp) - 2):
        a, b = V(*tp[i]), V(*tp[i + 1])
        T = (b - a).normalized()
        U = (V(0, 0, 1) - T * T.z).normalized()
        r = tr[i]
        blade_fin(spk, tuple(a + U * r * 0.8), tuple(-T), tuple(U), r * (1.1 if i % 2 == 0 else 0.7), rake=0.6,
                  th=r * 0.12)
    tip = V(*tp[-1])
    for sgn in (-1, 1):   # 끝 칼날 (화살 깃처럼 갈라짐)
        hull_into(spk, [tip + V(0.0, -0.02, -0.03), tip + V(0.0, 0.02, -0.03), tip + V(0.12 * sgn, 0, 0.06),
                        tip + V(0.22 * sgn, 0, 0.32), tip + V(0.03 * sgn, -0.015, 0.14), tip + V(0.03 * sgn, 0.015, 0.14)])
    # ---- 몸통 (엉덩이 높고 가슴 낮게) + 배 비늘판
    bp, br = cr([(-0.78, 0, 0.66), (-0.4, 0, 0.58), (0.0, 0, 0.46), (0.3, 0, 0.42), (0.5, 0, 0.5)],
                [0.24, 0.31, 0.34, 0.3, 0.21], 4)
    tube(bp, br, red, n=20, sq=(1.12, 0.85), name='torso')
    bands(bp[1:-1], [r * 1.06 for r in br[1:-1]], plate, arc=48, n=9, inner=1.0, lip=1.1, gap=0.0)
    # ---- 목 (활 모양: 앞 위로 솟았다가 머리 쪽으로 꺾여 내려옴) + 목 아래 비늘판
    np_, nr_ = cr([(0.44, 0, 0.46), (0.62, 0, 0.74), (0.84, 0, 0.96), (1.08, 0, 1.02), (1.28, 0, 0.92)],
                  [0.22, 0.17, 0.145, 0.13, 0.12], 4)
    tube(np_, nr_, red, n=16, name='neck')
    bands(np_[1:-2], nr_[1:-2], plate, arc=58, n=9, down=(0.45, 0, -1), inner=1.0, lip=1.12, gap=0.0)
    # 등 · 목 지느러미 (뒤로 눕는 칼날 줄)
    spine = list(reversed(np_)) + [V(0.3, 0, 0.5), V(0.0, 0, 0.54), V(-0.4, 0, 0.66), V(-0.72, 0, 0.74)]
    sr = list(reversed(nr_)) + [0.3, 0.34, 0.31, 0.24]
    sp_pts, sp_r = cr([tuple(p) for p in spine], sr, 2)
    for i in range(1, len(sp_pts) - 1):
        a, b = V(*sp_pts[i]), V(*sp_pts[i + 1])
        T = (a - b).normalized()
        Nn = V(-T.z, 0, T.x)            # 등 쪽 (옆에서 본 곡선의 바깥)
        if Nn.z < 0:
            Nn = -Nn
        Nn.normalize()
        h = 0.08 + 0.05 * (i % 2) + 0.04 * min(1, i / 8)
        blade_fin(spk, tuple(a + Nn * sp_r[i] * 0.85), tuple(T), tuple(Nn), h, rake=0.65, th=0.02)
    flush()
    # ---- 머리: 예전 각진 쐐기 머리를 그대로 짓고 (머리 좌표계) 아래로 숙여 목 끝에 붙임. 턱은 크게 벌림
    before = snap()
    hinge = V(0.8, 0, 1.92)
    ja = math.radians(19)                 # 턱 벌림 (아래로)

    def jr(p):
        q = V(*p) - hinge
        return tuple(hinge + V(q.x * math.cos(ja) + q.z * math.sin(ja), q.y, -q.x * math.sin(ja) + q.z * math.cos(ja)))
    hull_into(red, [(0.72, -0.085, 2.09), (0.72, 0.085, 2.09), (0.7, -0.1, 1.98), (0.7, 0.1, 1.98),
                    (0.86, -0.12, 2.1), (0.86, 0.12, 2.1), (0.9, -0.125, 1.96), (0.9, 0.125, 1.96),
                    (1.04, -0.08, 2.06), (1.04, 0.08, 2.06), (1.06, -0.085, 1.95), (1.06, 0.085, 1.95),
                    (1.3, -0.048, 2.0), (1.3, 0.048, 2.0), (1.33, -0.045, 1.95), (1.33, 0.045, 1.95),
                    (1.36, 0, 1.975), (0.95, 0, 2.1)])
    for y in (-1, 1):
        hull_into(redd, [(0.84, 0.095 * y, 2.1), (1.02, 0.08 * y, 2.08), (1.03, 0.115 * y, 2.075),
                         (0.92, 0.15 * y, 2.08), (0.86, 0.14 * y, 2.12), (0.94, 0.1 * y, 2.135),
                         (0.9, 0.13 * y, 2.05)])
        spike((0.88, 0.13 * y, 2.11), (0.66, 0.2 * y, 2.14), 0.026, spk, n=6)
        ball((1.31, 0.032 * y, 1.995), 0.013, spk, n=6, rings=4, into=True)
        for k in range(3):
            spike((1.24 - k * 0.09, 0.03 * y, 2.01 + k * 0.012), (1.22 - k * 0.09, 0.045 * y, 2.06 + k * 0.012),
                  0.014, horn, n=5)
    # 아래턱 (벌림) + 입 속 (불빛) + 혀 + 이빨
    jaw = [(0.76, -0.085, 1.94), (0.76, 0.085, 1.94), (0.9, -0.095, 1.89), (0.9, 0.095, 1.89),
           (1.24, -0.042, 1.78), (1.24, 0.042, 1.78), (1.27, -0.035, 1.75), (1.27, 0.035, 1.75),
           (0.84, -0.075, 1.83), (0.84, 0.075, 1.83), (1.05, 0, 1.76)]
    hull_into(red, [jr(p) for p in jaw])
    hull_into(maw, [(0.8, -0.08, 1.95), (0.8, 0.08, 1.95), (1.3, -0.04, 1.952), (1.3, 0.04, 1.952),
                    jr((1.2, -0.036, 1.8)), jr((1.2, 0.036, 1.8)), jr((0.84, -0.07, 1.86)), jr((0.84, 0.07, 1.86))])
    tube([jr((0.9, 0, 1.88)), jr((1.08, 0, 1.86)), jr((1.2, 0.01, 1.9))], [0.035, 0.03, 0.015],
         toon('tongue', '#6a1a1e', light='#e06a48', spec=0.6), n=8, sq=(0.5, 1.0), into=True)
    for i in range(6):
        x = 0.97 + i * 0.056
        for y in (-1, 1):
            spike((x, 0.066 * y - y * i * 0.004, 1.955), (x + 0.01, 0.066 * y - y * i * 0.004, 1.9 + i * 0.003),
                  0.013 + 0.005 * (i == 4), tooth, n=5)
            spike(jr((x - 0.03, 0.062 * y - y * i * 0.005, 1.815 - i * 0.008)),
                  jr((x - 0.025, 0.062 * y - y * i * 0.005, 1.865 - i * 0.007)), 0.012, tooth, n=5)
    for y in (-1, 1):
        # 큰 뿔 (뒤로 휘어 목을 따라 누움, 마디 줄) + 작은 뿔 + 볼 가시 프릴
        spike((0.82, 0.08 * y, 2.1), (0.3, 0.2 * y, 2.22), 0.06, horn, n=10, bend=(0.56, 0.12 * y, 2.3), ridges=7)
        spike((0.76, 0.1 * y, 2.04), (0.4, 0.24 * y, 2.02), 0.036, horn, n=8, bend=(0.58, 0.2 * y, 2.1), ridges=5)
        for k in range(6):
            t = k / 5
            b = (0.8 + 0.12 * t, 0.1 * y, 2.0 - 0.17 * t)
            e = (0.5 + 0.18 * t, (0.24 - 0.06 * t) * y, 1.96 - 0.3 * t)
            spike(b, e, 0.028 - 0.003 * k, spk, n=6)
    for y in (-1, 1):
        hull([(0.95, 0.118 * y, 2.062), (1.01, 0.108 * y, 2.072), (1.03, 0.104 * y, 2.062), (0.97, 0.114 * y, 2.05)],
             eye, name='eye')
    flush()
    piv = V(0.78, 0, 2.03)
    hs, th = 1.45, math.radians(30)
    Mh = (Matrix.Translation(V(1.22, 0, 0.96)) @ Matrix.Rotation(th, 4, 'Y')
          @ Matrix.Diagonal(Vector((hs, hs, hs, 1))) @ Matrix.Translation(-piv))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(Mh)
    mouth = Mh @ V(1.26, 0, 1.86)
    fdir = V(0.84, 0, -0.54).normalized()      # 앞 아래로 비스듬히 (판에서 적을 덮침)
    # ---- 가까운 다리: 뒷다리는 뒤로 끌고 (발톱이 뒤를 향함), 앞발은 가슴 밑에 웅크려 발톱을 앞으로
    ball((-0.6, -0.24, 0.6), 0.25, red, n=14, rings=9, sq=(1.35, 0.55, 1.0))
    tube([(-0.55, -0.28, 0.58), (-0.82, -0.3, 0.38), (-1.08, -0.3, 0.3), (-1.24, -0.3, 0.24)],
         [0.18, 0.12, 0.075, 0.065], red, n=14, soft=3, name='leg')
    _foot((-1.3, -0.3, 0.22), -1, red, claw)
    spike((-0.82, -0.32, 0.42), (-0.74, -0.36, 0.56), 0.03, spk, n=6)
    ball((0.2, -0.25, 0.36), 0.17, red, n=14, rings=9, sq=(1.0, 0.6, 1.2))
    tube([(0.2, -0.27, 0.34), (0.1, -0.3, 0.08), (0.34, -0.31, -0.06), (0.46, -0.31, -0.04)],
         [0.15, 0.1, 0.07, 0.065], red, n=14, soft=3, name='leg')
    _foot((0.5, -0.31, -0.05), 1, red, claw)
    # ---- 가까운 날개 (위 · 뒤로 크게 펼침, 바깥 면 진홍, 끝이 찢김)
    _wing((0.02, -0.26, 0.7), (-0.36, -0.56, 1.42), (0.06, -0.72, 2.25),
          [(-0.12, -0.84, 3.35), (-1.0, -0.85, 3.2), (-1.8, -0.8, 2.56), (-2.15, -0.6, 1.62)],
          (-0.82, -0.27, 0.76), mem, bone, claw, 0.16, (0, -1, 0), rnd)
    flush()
    if board:
        # 판 컷: 불 줄기 대신 입속 불씨 (용 실루엣이 주인공)
        ball(tuple(mouth + fdir * 0.06), 0.07, f_in, n=10, rings=6)
        for k in range(4):
            _flame((f_out, f_in), tuple(mouth + fdir * 0.04), tuple(fdir + V(rnd.uniform(-0.2, 0.2), 0,
                                                                                rnd.uniform(-0.2, 0.2))),
                   rnd.uniform(0.2, 0.3), 0.06, rnd, sway=0.15)
        flush()
        return
    # ---- 불 줄기: 입에서 앞 아래로 퍼지며 굵어짐 (속은 흰빛 심, 겉은 주홍 혀), 끝에서 부푼 불덩이
    side = fdir.cross(V(0, -1, 0)).normalized()     # 불 줄기 단면 방향 (화면 안)
    FL = 2.3
    core_pts = [mouth + fdir * (FL * 0.85 * t) + side * (0.05 * math.sin(t * 5.0)) for t in (i / 8 for i in range(9))]
    tube([tuple(p) for p in core_pts], [0.05, 0.09, 0.13, 0.16, 0.18, 0.18, 0.15, 0.09, 0.02], f_core, n=10,
         sq=(0.6, 1.0), up=(0, -1, 0), into=True)
    for k in range(40):        # 겉 혀: 입에서 멀수록 넓게 퍼지고 길어짐 (줄기 = 혀 다발)
        t0 = rnd.uniform(0.0, 0.62)
        o = side * rnd.uniform(-1, 1) * (0.05 + 0.5 * t0)
        d = fdir + side * (o.dot(side) * 0.9 + rnd.uniform(-0.18, 0.18))
        L = rnd.uniform(0.7, 1.25) * (1.0 - 0.25 * t0)
        _flame((f_out, f_in), tuple(mouth + fdir * (FL * t0) + o + V(0, rnd.uniform(-0.12, 0.05), 0)), tuple(d), L,
               rnd.uniform(0.11, 0.2) * (0.7 + t0), rnd, sway=0.32)
    endc = mouth + fdir * FL * 0.86
    for k in range(13):        # 끝: 부딪혀 사방으로 갈라지는 혀 (덩이 없이)
        a = math.radians(-75 + 150 * k / 12 + rnd.uniform(-6, 6))
        d = fdir * math.cos(a) + side * math.sin(a)
        _flame((f_out, f_in), tuple(endc + side * math.sin(a) * 0.18 + V(0, -0.04, 0)), tuple(d),
               rnd.uniform(0.35, 0.7) * (1.1 - 0.4 * abs(math.sin(a))), rnd.uniform(0.08, 0.13), rnd, sway=0.35)
    for k in range(14):         # 날리는 불똥
        p = mouth + fdir * rnd.uniform(0.3, FL * 1.1) + side * rnd.uniform(-0.6, 0.6)
        ball(tuple(p + V(0, -0.1, 0)), rnd.uniform(0.012, 0.025), f_in, n=6, rings=4, into=True)
    flush(noshadow=('dr_fo', 'dr_fi', 'dr_fc'))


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


# ================================================================ 4차: 그림체에 딱 맞는 무기 넷
# 모서리가 선 조각 (껍질 · 판 · 따로 붙인 띠) 위주로 — 둥근 덩이 하나로 뭉뚱그리지 않음 (찰흙 느낌 줄이기)
def _hullp(mat, pts):
    """점 목록 -> 각진 껍질 (모아 두기)."""
    hull_into(mat, [tuple(p) for p in pts])


def _rect(cx, z, hx, hy):
    return [(cx + sx * hx, sy * hy, z) for sx in (-1, 1) for sy in (-1, 1)]


def _strokes(mat, segs, r=0.012):
    for a, b in segs:
        tube([a, b], [r, r], mat, n=5, into=True)


# ---------------------------------------------------------------- 공중: 거대 망치 (드워프 전쟁 망치)
def arm_hammer():
    steel = toon('hsteel', '#363b44', light='#7c8592', shadow='#0c0e12', spec=1.0, gloss=0.1, metal=1.0, var=0.1,
                 hi='#fff4dc')
    face = toon('hface', '#6a717c', light='#eef0f4', shadow='#14161c', spec=1.0, gloss=0.08, metal=1.0, var=0.05,
                hi='#ffffff')
    bronze = toon('hbronze', '#8c5a24', light='#f0b864', shadow='#2c1606', spec=0.9, gloss=0.2, metal=0.55,
                  pat='engrave', pat_k=0.45, pat_scale=14, bump=0.35)
    wood = toon('hwood', '#4e2c16', light='#946038', shadow='#160a04', pat='wood', pat_axis='x', pat_k=0.5, bump=0.3,
                spec=0.25)
    leather = toon('hleather', '#5c3218', light='#a8683c', shadow='#1a0a04', deco=('spiral', '#2c140a', 11.0),
                   spec=0.3, gloss=0.35, var=0.1)
    rune = glow('hrune', '#ff7a1e', core='#fff0b8')
    # 자루 (X 축, 머리는 +X 끝)
    tube([(-1.0, 0, 0), (-0.3, 0, 0), (0.4, 0, 0), (0.78, 0, 0)], [0.058, 0.06, 0.062, 0.066], wood, n=12,
         name='haft')
    tube([(-0.98, 0, 0), (-0.32, 0, 0)], [0.071, 0.071], leather, n=14, name='grip')
    for x in (-0.99, -0.31, 0.12):
        cyl(0.082, 0.05, (x, 0, 0), axis='X', mat=bronze, n=10, smooth=False)
    # 자루 끝: 깎은 놋 꼭지 (팔각 쌍뿔)
    _hullp(bronze, [(-1.04, 0.1 * math.cos(a), 0.1 * math.sin(a)) for a in (math.pi * k / 4 for k in range(8))]
           + [(-1.0, 0.07 * math.cos(a), 0.07 * math.sin(a)) for a in (math.pi * k / 4 for k in range(8))]
           + [(-1.2, 0, 0)])
    # 목 쇠: 칼라 + 자루를 따라 내려오는 쇠띠 넷
    cyl(0.1, 0.12, (0.66, 0, 0), axis='X', mat=bronze, n=8, smooth=False)
    for a in range(4):
        ang = math.pi / 4 + a * math.pi / 2
        y, z = math.cos(ang) * 0.068, math.sin(ang) * 0.068
        box((0.42, 0.04, 0.012), (0.45, y, z), rot=(math.degrees(ang) - 90, 0, 0), mat=steel, bevel=0.004)
    # 머리: 가운데 몸 + 양쪽 팔 (끝으로 갈수록 넓어지는 각진 껍질) + 때리는 면 (모따기)
    hx = 0.92
    box((0.42, 0.38, 0.46), (hx, 0, 0), mat=steel, bevel=0.02)
    for sg in (1, -1):
        secs = [(0.2, 0.18, 0.16), (0.5, 0.2, 0.18), (0.64, 0.235, 0.205)]
        pts = []
        for z, ax, ay in secs:
            pts += _rect(hx, z * sg, ax, ay)
        _hullp(steel, pts)
        _hullp(face, _rect(hx, 0.64 * sg, 0.235, 0.205) + _rect(hx, 0.7 * sg, 0.19, 0.165))
        box((0.5, 0.42, 0.06), (hx, 0, 0.3 * sg), mat=bronze, bevel=0.01)          # 놋 띠
        for yy in (-1, 1):                                                          # 띠 위 징
            ball((hx - 0.15, 0.215 * yy, 0.3 * sg), 0.022, bronze, n=8, rings=5, into=True)
            ball((hx + 0.15, 0.215 * yy, 0.3 * sg), 0.022, bronze, n=8, rings=5, into=True)
    # 위 뿔: 자루 방향으로 솟은 네모 송곳
    _hullp(steel, _rect(1.14, 0, 0.0, 0.0)[:0] + [(1.12, sy * 0.1, sz * 0.12) for sy in (-1, 1) for sz in (-1, 1)]
           + [(1.2, sy * 0.08, sz * 0.09) for sy in (-1, 1) for sz in (-1, 1)] + [(1.46, 0, 0)])
    # 룬: 앞면 (-Y) 에 새긴 각진 룬, 대장간 불빛처럼 타오름
    y = -0.196
    g = [  # 가운데 몸
        ((hx - 0.1, y, -0.16), (hx - 0.1, y, 0.16)), ((hx - 0.1, y, 0.06), (hx + 0.08, y, 0.16)),
        ((hx - 0.1, y, -0.02), (hx + 0.08, y, 0.08)), ((hx + 0.08, y, -0.16), (hx + 0.08, y, 0.0)),
    ]
    for sg in (1, -1):  # 양 팔: 세로획 + 사선 두 개 (팔마다 다르게)
        z0 = 0.47 * sg
        ya = -0.19 - 0.012
        g += [((hx - 0.12, ya, z0 - 0.09), (hx + 0.12, ya, z0 - 0.09)),
              ((hx - 0.12, ya, z0 - 0.09), (hx, ya, z0 + 0.09 * sg)),
              ((hx + 0.12, ya, z0 - 0.09), (hx, ya, z0 + 0.09 * sg))]
    _strokes(rune, g, 0.014)
    flush()


# ---------------------------------------------------------------- 투척: 도끼 (바이킹 수염 도끼)
def arm_th_axe():
    steel = toon('asteel', '#3a3d42', light='#9a9894', shadow='#0e0e10', spec=1.0, gloss=0.1, metal=1.0, var=0.03,
                 hi='#ffd8a0')
    edge = toon('aedge', '#d8d6d2', light='#ffffff', shadow='#6a6660', spec=1.0, gloss=0.06, metal=0.6, var=0.02,
                hi='#ffffff', rim=1.4)
    dark = toon('adark', '#2e3036', light='#6c7078', shadow='#0c0c10', spec=0.6, metal=0.6,
                pat='engrave', pat_k=0.6, pat_scale=10, bump=0.4)
    wood = toon('awood', '#5a3218', light='#a26a3c', shadow='#1a0c06', pat='wood', pat_axis='x', pat_k=0.5, bump=0.3)
    bone = toon('abone', '#cdbd98', light='#fff4d8', shadow='#5a4a34', pat='ridges', pat_axis='x', pat_scale=70,
                pat_k=0.55, bump=0.4, spec=0.35, gloss=0.3)
    leather = toon('aleath', '#4a2412', light='#8e5030', shadow='#160804', deco=('spiral', '#28100a', 14.0))
    # 자루 (X 축): 위는 나무, 아래 손잡이는 새긴 뼈 + 가죽 감기
    tube([(-0.95, 0, 0), (-0.4, 0, 0.01), (0.1, 0, 0.0), (0.22, 0, -0.005)], [0.05, 0.048, 0.046, 0.048], wood,
         n=12, name='haft')
    tube([(-0.92, 0, 0), (-0.5, 0, 0.006)], [0.06, 0.057], bone, n=14, name='bone')
    for x0, x1 in ((-0.5, -0.42), (-0.97, -0.9)):
        tube([(x0, 0, 0), (x1, 0, 0)], [0.062, 0.062], leather, n=12, into=True)
    _hullp(dark, [(-0.97, 0.07 * math.cos(a), 0.07 * math.sin(a)) for a in (math.pi * k / 3 for k in range(6))]
           + [(-1.06, 0.05 * math.cos(a), 0.05 * math.sin(a)) for a in (math.pi * k / 3 for k in range(6))])
    # 날 (XZ 윤곽: Z 가 날 쪽, 수염이 자루 쪽 (-X) 으로 늘어짐) — 마름모 단면 판
    prof = [(0.17, 0.09), (0.2, 0.3), (0.26, 0.52), (0.3, 0.62),               # 위 등 -> 날 끝 위
            (0.18, 0.66), (0.05, 0.665), (0.0, 0.64), (-0.06, 0.665),           # 날 (홈 하나)
            (-0.2, 0.65), (-0.33, 0.6), (-0.42, 0.53),                          # 수염 끝
            (-0.34, 0.47), (-0.2, 0.4), (-0.08, 0.27), (-0.02, 0.09)]           # 수염 아래 -> 눈
    slab(prof, 0.06, steel, inset=0.4, name='blade')
    # 날 끝 띠 (밝게 간 날): 날 윤곽 바깥쪽만 얇은 판
    ed = [(0.3, 0.62), (0.18, 0.66), (0.05, 0.665), (0.0, 0.64), (-0.06, 0.665), (-0.2, 0.65), (-0.33, 0.6),
          (-0.42, 0.53)]
    inner = [(x * 0.88 + 0.0, z - 0.1) for x, z in ed[::-1]]
    slab(ed + inner, 0.035, edge, inset=0.05, name='edge')
    # 눈 (자루 감싸는 쇠) + 뒤 망치 머리 + 새긴 띠
    _hullp(dark, [(x, y, z) for x in (-0.04, 0.2) for y in (-0.075, 0.075) for z in (-0.1, 0.1)]
           + [(0.08, sy * 0.09, sz * 0.05) for sy in (-1, 1) for sz in (-1, 1)])
    _hullp(steel, [(x, y, z) for x in (0.0, 0.16) for y in (-0.07, 0.07) for z in (-0.1, -0.2)])
    # 날 위 새긴 매듭 무늬 (어두운 홈 획)
    _strokes(dark, [((0.1, -0.035, 0.18), (0.05, -0.035, 0.36)), ((0.05, -0.035, 0.36), (-0.06, -0.034, 0.42)),
                    ((0.1, -0.035, 0.18), (0.16, -0.035, 0.34)), ((0.16, -0.035, 0.34), (0.08, -0.034, 0.46))], 0.01)
    flush()
    # 날 면이 위 (빛 · 불빛) 을 보게 자루 축으로 조금 돌림 (돌며 날아가는 중)
    Rx = Matrix.Rotation(math.radians(-20), 4, 'X')
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH':
            ob.data.transform(Rx)


# ---------------------------------------------------------------- 광선: 번개 마법사
def _robe(mat, rings, folds=7, amp=0.05, arc=None, name='robe'):
    """옷: 단면 (z, cx, ra, rb) 들을 이은 관, 세로 주름 (아래로 갈수록 깊게). arc=(도, 도) 면 그 호만 (망토 판)."""
    bm = bmesh.new()
    n = 40
    R = []
    zmax = max(r[0] for r in rings); zmin = min(r[0] for r in rings)
    for z, cx, ra, rb in rings:
        f = (zmax - z) / (zmax - zmin + 1e-6)
        ring = []
        for k in range(n + (1 if arc else 0)):
            a = (math.radians(arc[0] + (arc[1] - arc[0]) * k / n) if arc else 2 * math.pi * k / n)
            fold = 1 + amp * f * (math.sin(a * folds + 0.7) + 0.5 * math.sin(a * folds * 2.3 + 1.9))
            ring.append(bm.verts.new((cx + math.cos(a) * ra * fold, math.sin(a) * rb * fold, z)))
        R.append(ring)
    for A, B in zip(R, R[1:]):
        for k in range(n):
            j = (k + 1) % len(A)
            bm.faces.new((A[k], A[j], B[j], B[k]))
    if not arc:
        bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=True, sharp_angle=70)


def _bolt(mat, p0, d, L, rnd, r=0.022, segs=7, jag=0.12, branch=2):
    """갈라지는 번개: p0 에서 d 쪽으로 꺾이며 뻗음 (가지 몇)."""
    p = V(*p0); dv = V(*d).normalized()
    side = dv.cross(V(0, 1, 0)).normalized()
    pts = [tuple(p)]
    for i in range(segs):
        p = p + dv * (L / segs) + side * rnd.uniform(-jag, jag) + V(0, rnd.uniform(-0.02, 0.02), 0)
        pts.append(tuple(p))
    rad = [r * (1 - 0.7 * i / segs) for i in range(len(pts))]
    for a, b, ra, rb in zip(pts, pts[1:], rad, rad[1:]):
        tube([a, b], [ra, rb], mat, n=6, into=True)
    for k in range(branch):
        i = rnd.randrange(1, segs - 1)
        dd = (dv + side * rnd.choice([-1, 1]) * rnd.uniform(0.6, 1.0)).normalized()
        _bolt(mat, pts[i], dd, L * rnd.uniform(0.3, 0.45), rnd, r=rad[i] * 0.6, segs=4, jag=jag * 0.6, branch=0)
    return pts


def arm_wizard():
    rnd = random.Random(21)
    blue = toon('wblue', '#1c2e74', light='#4a6ad0', shadow='#080c26', pat='cloth', pat_scale=70, bump=0.06, var=0.12)
    blued = toon('wblued', '#141f52', light='#34509c', shadow='#05081a', var=0.1)
    gold = toon('wgold', '#b4862a', light='#ffe08a', shadow='#4a2c0c', spec=0.9, gloss=0.2, metal=0.5)
    skin = toon('wskin', '#a8705a', light='#e8b494', shadow='#3a1a14', var=0.08)
    beard = toon('wbeard', '#b8b4ac', light='#fbf8f0', shadow='#4a4650', var=0.1)
    wood = toon('wwood', '#4a3020', light='#8a6448', shadow='#140c08', pat='wood', pat_axis='z', pat_k=0.55, bump=0.35)
    belt = toon('wbelt', '#5a2e16', light='#9a5a30', shadow='#1a0804')
    crys = glow('wcrys', '#7fd4ff', core='#ffffff')
    bolt = glow('wbolt', '#5ab4ff', core='#ffffff')
    dark = toon('wdark', '#0a0a10', rim=0.0)
    # ---- 옷 (어깨 -> 바닥으로 넓게 퍼짐), 앞섶 금 테, 밑단 금 테
    rings = [(0.0, 0.02, 0.56, 0.5), (0.25, 0.02, 0.46, 0.42), (0.6, 0.02, 0.35, 0.31), (0.95, 0.03, 0.27, 0.24),
             (1.2, 0.04, 0.28, 0.25), (1.38, 0.05, 0.28, 0.26), (1.48, 0.06, 0.15, 0.15)]
    _robe(blue, rings, folds=7, amp=0.07)
    tube([(0.02 + math.cos(a) * 0.57, math.sin(a) * 0.51, 0.02) for a in (2 * math.pi * k / 40 for k in range(41))],
         [0.022] * 41, gold, n=6, into=True)
    for yy in (-0.035, 0.035):     # 앞섶 (+X 쪽) 세로 금 띠
        tube([(0.32, yy, 1.36), (0.3, yy, 0.95), (0.38, yy, 0.6), (0.48, yy * 1.4, 0.25), (0.58, yy * 1.6, 0.02)],
             [0.018] * 5, gold, n=5, soft=3, into=True)
    # 허리띠 + 매듭
    tube([(0.03 + math.cos(a) * 0.285, math.sin(a) * 0.255, 0.95) for a in (2 * math.pi * k / 30 for k in range(31))],
         [0.03] * 31, belt, n=6, into=True)
    tube([(0.27, -0.06, 0.95), (0.3, -0.09, 0.8), (0.31, -0.1, 0.66)], [0.025, 0.022, 0.018], belt, n=6, into=True)
    # 망토 (등 뒤로 늘어져 바람에 조금 날림)
    _robe(blued, [(0.05, -0.32, 0.36, 0.42), (0.5, -0.22, 0.3, 0.36), (1.0, -0.12, 0.24, 0.3), (1.4, -0.02, 0.2, 0.27),
                  (1.5, 0.0, 0.12, 0.18)], folds=5, amp=0.09, arc=(95, 265), name='cloak')
    # ---- 두건 (끝이 뒤로 처진 뾰족 두건), 얼굴은 두건 그늘 속
    hc = V(0.12, 0, 1.68)
    secs = [(1.4, 0.04, 0.29, 0.3), (1.58, 0.03, 0.27, 0.26), (1.74, 0.01, 0.24, 0.22), (1.88, -0.04, 0.19, 0.17),
            (1.98, -0.12, 0.12, 0.11), (2.04, -0.22, 0.06, 0.06), (2.06, -0.32, 0.01, 0.01)]
    _robe(blue, secs, folds=3, amp=0.03, name='hood')
    # 얼굴 (두건 입구 쪽, +X): 이마 그늘 · 큰 코 · 눈 둘 (그늘 속 반짝)
    _hullp(skin, [(0.2, -0.08, 1.72), (0.2, 0.08, 1.72), (0.27, -0.07, 1.66), (0.27, 0.07, 1.66),
                  (0.25, -0.07, 1.55), (0.25, 0.07, 1.55), (0.15, 0, 1.75), (0.18, -0.09, 1.6), (0.18, 0.09, 1.6)])
    _hullp(skin, [(0.26, -0.02, 1.68), (0.26, 0.02, 1.68), (0.34, 0, 1.6), (0.27, -0.03, 1.59), (0.27, 0.03, 1.59)])
    for yy in (-0.045, 0.045):
        ball((0.27, yy, 1.67), 0.012, crys, n=6, rings=4, into=True)
    _hullp(dark, [(0.19, -0.1, 1.79), (0.19, 0.1, 1.79), (0.27, -0.09, 1.74), (0.27, 0.09, 1.74),
                  (0.22, 0, 1.8)])
    # 눈썹 · 수염 (흰 수염이 가슴 아래까지 갈라져 흘러내림)
    for yy in (-1, 1):
        card(beard, (0.27, 0.05 * yy, 1.7), (0.4, 0.6 * yy, 0.1), (0, 0, 1), 0.1, 0.02, lift=0.2)
    for k in range(34):
        y0 = rnd.uniform(-0.09, 0.09)
        b = (0.26 + rnd.uniform(-0.02, 0.02), y0, 1.6 + rnd.uniform(-0.04, 0.0))
        d = (0.12 + rnd.uniform(-0.1, 0.08), y0 * 0.8, -1)
        card(beard, b, d, (1, 0, 0.1), 0.62 + rnd.uniform(-0.1, 0.28), 0.045, lift=0.12, curl=rnd.uniform(-0.05, 0.1),
             side_bend=rnd.uniform(-0.3, 0.3))
    for yy in (-1, 1):     # 콧수염
        card(beard, (0.31, 0.02 * yy, 1.58), (0.1, 0.8 * yy, -0.5), (1, 0, 0), 0.16, 0.025, lift=0.2, curl=0.1)
    # ---- 팔: 가까운 팔 (-Y) 을 높이 들어 지팡이를 쥠 (넓은 소매가 아래로 처짐)
    sh = V(0.08, -0.26, 1.36); hand = V(0.4, -0.36, 2.16)
    el = V(0.3, -0.42, 1.68)
    tube([tuple(sh), tuple(el), tuple(hand - V(0.02, 0, 0.1))], [0.1, 0.11, 0.13], blue, n=14, soft=3, into=True)
    # 소매 끝 (나팔처럼 벌어져 팔꿈치 쪽으로 처진 천)
    _hullp(blue, [tuple(hand + V(0.0, 0, -0.12) + V(math.cos(a) * 0.15, math.sin(a) * 0.13, 0)) for a in
                  (2 * math.pi * k / 10 for k in range(10))] + [tuple(el + V(0.04, 0, -0.22))])
    tube([tuple(hand + V(math.cos(a) * 0.15, -0.0 + math.sin(a) * 0.13, -0.12)) for a in
          (2 * math.pi * k / 20 for k in range(21))], [0.016] * 21, gold, n=5, into=True)
    ball(tuple(hand), 0.065, skin, n=10, rings=6, into=True)
    # 먼 팔: 앞으로 내밀어 손바닥을 폄 (주문)
    tube([(0.08, 0.26, 1.36), (0.3, 0.32, 1.2), (0.52, 0.3, 1.24)], [0.1, 0.11, 0.12], blue, n=12, soft=3, into=True)
    _hullp(blue, [(0.52 + 0.0, 0.3 + math.cos(a) * 0.13, 1.24 + math.sin(a) * 0.13) for a in
                  (2 * math.pi * k / 10 for k in range(10))] + [(0.4, 0.3, 1.02)])
    _hullp(skin, [(0.56, 0.27, 1.22), (0.56, 0.33, 1.22), (0.66, 0.26, 1.3), (0.66, 0.34, 1.3), (0.6, 0.3, 1.18),
                  (0.68, 0.3, 1.36)])
    # ---- 지팡이: 비틀린 나무 (마디 혹), 끝에 뿌리 발톱이 수정을 쥠
    sp = [(0.4, -0.36, 0.5), (0.42, -0.36, 0.95), (0.39, -0.36, 1.4), (0.41, -0.36, 1.9), (0.4, -0.36, 2.35),
          (0.43, -0.36, 2.6)]
    pts, _ = cr(sp, [0] * 6, 4)
    tube(pts, [0.04 + 0.008 * math.sin(i * 1.7) for i in range(len(pts))], wood, n=9, into=True)
    for z in (0.95, 1.5, 2.4):
        ball((0.41, -0.36, z), 0.06, wood, n=8, rings=5, sq=(1, 0.9, 1.3), into=True)
    top = V(0.43, -0.36, 2.74)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        o = V(math.cos(a), math.sin(a) * 0.8, 0)
        tube([(0.43, -0.36, 2.58), tuple(top + o * 0.11 + V(0, 0, -0.04)), tuple(top + o * 0.06 + V(0, 0, 0.12))],
             [0.03, 0.022, 0.008], wood, n=6, soft=2, into=True)
    _hullp(crys, [tuple(top + V(math.cos(a) * 0.09, math.sin(a) * 0.08, 0)) for a in
                  (2 * math.pi * k / 6 for k in range(6))] + [tuple(top + V(0, 0, 0.24)), tuple(top + V(0, 0, -0.1))])
    # ---- 갈래 번개 둘: 수정 끝에서 위로 갈라져 뻗음
    tip = top + V(0, -0.02, 0.24)
    _bolt(bolt, tuple(tip), (0.62, -0.79, 0.9), 0.8, rnd, r=0.038, segs=8, jag=0.09, branch=2)
    _bolt(bolt, tuple(tip), (-0.62, 0.79, 0.8), 0.7, rnd, r=0.034, segs=7, jag=0.09, branch=2)
    for k in range(8):     # 수정 둘레 튀는 불꽃
        a = rnd.uniform(0, 2 * math.pi)
        p = top + V(math.cos(a) * 0.16, -0.05, 0.08 + math.sin(a) * 0.16)
        q = p + V(math.cos(a) * 0.08, 0, math.sin(a) * 0.08)
        tube([tuple(p), tuple(q)], [0.008, 0.002], bolt, n=4, into=True)
    flush()
    # 좌우 뒤집기: 지팡이 든 팔이 먼 쪽 (+Y) 으로 -> 얼굴 · 수염이 팔에 가리지 않음
    M = Matrix.Scale(-1, 4, (0, 1, 0))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH':
            ob.data.transform(M)
            bm = bmesh.new(); bm.from_mesh(ob.data)
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            bm.to_mesh(ob.data); bm.free()


# ---------------------------------------------------------------- 소환수: 전쟁 곰 (갑옷 · 사슬, 뒷발로 섬)
def arm_bear():
    rnd = random.Random(17)
    under = toon('bunder', '#2a1c14', light='#4e382a', shadow='#100a08', var=0.1)
    furd = toon('bfurd', '#3a2418', light='#7a5236', shadow='#140c08', var=0.14, rim=0.35)
    furm = toon('bfurm', '#5e3a22', light='#a87448', shadow='#1c100a', var=0.14, rim=0.35)
    furl = toon('bfurl', '#7e5230', light='#cc955e', shadow='#26160c', var=0.14, rim=0.35)
    iron = toon('biron', '#4e545e', light='#c8ced8', shadow='#121418', spec=1.0, gloss=0.16, metal=0.85, var=0.08)
    irond = toon('birond', '#34383f', light='#8a909a', shadow='#0c0d10', spec=0.8, gloss=0.2, metal=0.7, var=0.08)
    mail = toon('bmail', '#33373e', light='#7e848e', shadow='#0c0d10', pat='scales', pat_scale=60, pat_k=0.7,
                bump=0.6, spec=0.8, gloss=0.25, metal=0.5)
    brass = toon('bbrass', '#94642a', light='#f0c070', shadow='#2c1808', spec=0.9, gloss=0.2, metal=0.5)
    nose = toon('bnose', '#141010', light='#5a5048', spec=0.9, gloss=0.2)
    maw = toon('bmaw', '#4a1410', light='#8a2c22', rim=0.3)
    fang = toon('bfang', '#e2d6bc', light='#fffaea', shadow='#7a6a58', spec=0.7, gloss=0.25)
    claw = toon('bclaw', '#1e1a18', light='#7a6a5c', spec=0.7, gloss=0.25)
    eye = glow('beye', '#ff9a18', core='#fff2a8')
    # 몸통 (서서 조금 앞으로 기욺): Z 축 단면
    T = [(0.48, -0.06, 0.26, 0.28), (0.7, -0.04, 0.4, 0.4), (0.98, 0.02, 0.42, 0.42), (1.28, 0.09, 0.4, 0.41),
         (1.52, 0.15, 0.37, 0.42), (1.72, 0.21, 0.31, 0.38), (1.88, 0.27, 0.22, 0.27), (1.98, 0.31, 0.12, 0.15)]
    loft([((cx, 0, z), ra, rb) for z, cx, ra, rb in T], under, n=20, axis='Z', smooth=True, name='torso')

    def tat(z):
        for a, b in zip(T, T[1:]):
            if a[0] <= z <= b[0]:
                t = (z - a[0]) / (b[0] - a[0])
                return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
        return T[0][1:] if z < T[0][0] else T[-1][1:]

    def fur_ring(z, n, L, W, mats, skip=None, down=0.85):
        cx, ra, rb = tat(z)
        for k in range(n):
            a = 2 * math.pi * k / n + rnd.uniform(-0.08, 0.08)
            if skip and skip(a, z):
                continue
            nv = V(math.cos(a) / ra, math.sin(a) / rb, 0).normalized()
            p = V(cx + math.cos(a) * ra, math.sin(a) * rb, z)
            d = V(0, 0, -1) * down + nv * 0.3 + V(rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35), 0)
            card(rnd.choice(mats), tuple(p - nv * 0.02 + V(0, 0, rnd.uniform(-0.025, 0.025))), tuple(d), tuple(nv),
                 L * rnd.uniform(0.75, 1.3), W * rnd.uniform(0.8, 1.15), lift=0.14, curl=rnd.uniform(-0.03, 0.08),
                 side_bend=rnd.uniform(-0.4, 0.4))

    # 갑옷이 덮는 곳 (가슴 앞 판 · 배 사슬) 은 털을 건너뜀
    def covered(a, z):
        front = math.cos(a) > 0.2
        return (0.62 < z < 1.62 and front)

    for i in range(39):
        z = 0.5 + i * 0.04
        fur_ring(z, 56, 0.26 + 0.06 * (z > 1.6), 0.024, [furm, furm, furm, furd, furd, furl], skip=covered)
    # 목 갈기 (어깨에 두툼)
    for i in range(6):
        fur_ring(1.78 + i * 0.04, 48, 0.28, 0.026, [furd, furm, furm, furl], down=0.7)
    flush()
    # ---- 다리 (뒷다리: 굵고 짧게 굽힘, 발바닥이 앞으로)
    for sy in (-1, 1):
        y = 0.24 * sy
        th = [(-0.02, y, 0.78), (0.18, y * 1.1, 0.46), (0.02, y * 1.1, 0.16), (0.06, y * 1.1, 0.06)]
        tube(th, [0.27, 0.2, 0.13, 0.12], under, n=14, soft=3, name='leg')
        ball((0.16, y * 1.1, 0.05), 0.13, under, n=12, rings=6, sq=(1.5, 1.0, 0.45), into=True)
        for k in (-1.5, -0.5, 0.5, 1.5):
            b = V(0.32, y * 1.1 + k * 0.05, 0.04)
            spike(tuple(b), tuple(b + V(0.12, 0, -0.04)), 0.022, claw, n=5, bend=tuple(b + V(0.09, 0, 0.0)))
        pts, _ = cr(th, [0] * 4, 4)
        for i, p in enumerate(pts[:-2]):
            f = i / len(pts)
            Tn = (V(*pts[i + 1]) - V(*p)).normalized()
            S0 = Tn.cross(V(0, 1, 0)).normalized(); U0 = Tn.cross(S0).normalized()
            r = 0.26 * (1 - f) + 0.12 * f
            for k in range(12):
                a = 2 * math.pi * k / 12 + i * 0.4
                nv = S0 * math.cos(a) + U0 * math.sin(a)
                card(rnd.choice([furd, furm, furl] if sy < 0 else [furd, furd, furm]), tuple(V(*p) + nv * r * 0.8),
                     tuple(V(0, 0, -1) + nv * 0.3 + V(-0.2, 0, 0)), tuple(nv), 0.18 * (1 - f) + 0.1, 0.028,
                     lift=0.22, side_bend=rnd.uniform(-0.3, 0.3))

    # ---- 앞다리: 가까운 팔 (-Y) 은 머리 위로 치켜들어 할퀴려 함, 먼 팔은 앞으로
    def arm(pts, rads, mats, pawc, pawd, s=1.0):
        tube(pts, rads, under, n=14, soft=3, name='arm')
        P, _ = cr(pts, [0] * len(pts), 4)
        for i, p in enumerate(P[:-1]):
            f = i / len(P)
            Tn = (V(*P[i + 1]) - V(*p)).normalized()
            up = V(0, 0, 1) if abs(Tn.z) < 0.9 else V(1, 0, 0)
            S0 = Tn.cross(up).normalized(); U0 = Tn.cross(S0).normalized()
            r = rads[0] * (1 - f) + rads[-1] * f
            for k in range(18):
                a = 2 * math.pi * k / 18 + i * 0.4
                nv = S0 * math.cos(a) + U0 * math.sin(a)
                card(rnd.choice(mats), tuple(V(*p) + nv * r * 0.8), tuple(V(0, 0, -1) * 0.7 + nv * 0.4 - Tn * 0.3),
                     tuple(nv), 0.2 * (1 - f) + 0.1, 0.028, lift=0.18, side_bend=rnd.uniform(-0.4, 0.4))
        c = V(*pawc); d = V(*pawd).normalized()
        ball(tuple(c), 0.13 * s, under, n=12, rings=6, sq=(1.1, 1.1, 1.1), into=True)
        side = d.cross(V(0, 1, 0)).normalized()
        for k in (-1.5, -0.5, 0.5, 1.5):
            b = c + d * 0.1 * s + V(0, k * 0.055 * s, 0)
            spike(tuple(b), tuple(b + d * 0.2 * s + side * 0.08 * s), 0.03 * s, claw, n=6,
                  bend=tuple(b + d * 0.14 * s + side * 0.0))

    arm([(0.2, -0.38, 1.66), (0.3, -0.56, 2.08), (0.38, -0.62, 2.5)], [0.2, 0.15, 0.12], [furm, furl, furl],
        (0.4, -0.62, 2.62), (0.7, 0, 0.6), s=1.2)
    arm([(0.24, 0.36, 1.66), (0.58, 0.42, 1.54), (0.82, 0.4, 1.58)], [0.19, 0.14, 0.11], [furd, furd, furm],
        (0.9, 0.4, 1.6), (1, 0, -0.4))
    flush()
    # ---- 갑옷: 가슴 앞 겹판 넷 (위가 아래를 덮음) + 리벳, 배 사슬 갑옷, 어깨 판, 가로지른 쇠사슬
    for i, z in enumerate((1.5, 1.36, 1.22, 1.08)):
        cx, ra, rb = tat(z)
        h = 0.16
        bm = bmesh.new()
        rows = []
        for zz, grow_ in ((z - h / 2, 1.08), (z + h / 2, 1.12)):
            cx2, ra2, rb2 = tat(zz)
            rows.append([bm.verts.new((cx2 + math.cos(a) * ra2 * grow_, math.sin(a) * rb2 * grow_, zz))
                         for a in (math.radians(-80 + 160 * k / 12) for k in range(13))])
        inn = [[bm.verts.new((v.co.x - math.cos(math.radians(-80 + 160 * k / 12)) * 0.03,
                               v.co.y - math.sin(math.radians(-80 + 160 * k / 12)) * 0.03, v.co.z))
                for k, v in enumerate(row)] for row in rows]
        A, B = rows; Ai, Bi = inn
        for k in range(12):
            bm.faces.new((A[k], A[k + 1], B[k + 1], B[k])); bm.faces.new((Ai[k], Bi[k], Bi[k + 1], Ai[k + 1]))
            bm.faces.new((B[k], B[k + 1], Bi[k + 1], Bi[k])); bm.faces.new((A[k], Ai[k], Ai[k + 1], A[k + 1]))
        bm.faces.new((A[0], B[0], Bi[0], Ai[0])); bm.faces.new((A[-1], Ai[-1], Bi[-1], B[-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _link(bm, 'lame', iron, smooth=True, sharp_angle=40)
        for k in (2, 6, 10):
            a = math.radians(-80 + 160 * k / 12)
            ball((cx + math.cos(a) * ra * 1.13, math.sin(a) * rb * 1.13, z + h / 2 - 0.03), 0.022, brass, n=8,
                 rings=5, into=True)
    _robe(mail, [(0.6, -0.04, 0.45, 0.45), (0.8, -0.02, 0.46, 0.46), (1.0, 0.02, 0.45, 0.45)], folds=6, amp=0.04,
          name='mail')
    for sy in (-1, 1):     # 어깨 판 (겹친 셋) + 가시
        for k in range(3):
            c = V(0.18 - 0.02 * k, 0.33 * sy, 1.74 - k * 0.09)
            ball(tuple(c), 0.2 - 0.025 * k, iron if k == 0 else irond, n=14, rings=7, sq=(1.05, 0.8, 0.55),
                 into=True)
        spike((0.18, 0.4 * sy, 1.82), (0.14, 0.55 * sy, 2.04), 0.05, iron, n=6)
    # 쇠사슬 (왼 어깨 -> 오른 허리로 가로질러 늘어짐)
    a0, a1 = V(0.3, -0.36, 1.66), V(0.42, 0.34, 0.98)
    n = 18
    for i in range(n):
        t = (i + 0.5) / n
        p = a0.lerp(a1, t) + V(0.16 * math.sin(t * math.pi), -0.05 * math.sin(t * math.pi), -0.06 * math.sin(t * math.pi))
        rot = (90 if i % 2 else 0, 0, math.degrees(math.atan2(a1.y - a0.y, a1.z - a0.z)))
        torus(0.04, 0.012, tuple(p), rot=(rot[0], -60, 0), mat=irond, n=10, m=5, sq=1.5)
    flush()
    # ---- 머리 (위로 들어 포효): 각진 껍질, 쇠 투구판 (이마 · 콧등) + 가시
    hb = snap()
    hx, hz = 0.46, 2.1
    hull([(0.32, -0.2, 2.24), (0.32, 0.2, 2.24), (0.3, -0.22, 2.04), (0.3, 0.22, 2.04), (0.42, -0.2, 1.94),
          (0.42, 0.2, 1.94), (0.52, -0.18, 2.24), (0.52, 0.18, 2.24), (0.56, -0.16, 2.02), (0.56, 0.16, 2.02),
          (0.42, 0, 2.32)], furm, name='skull')
    hull([(0.54, -0.12, 2.2), (0.54, 0.12, 2.2), (0.56, -0.12, 2.04), (0.56, 0.12, 2.04), (0.8, -0.08, 2.24),
          (0.8, 0.08, 2.24), (0.82, -0.07, 2.14), (0.82, 0.07, 2.14)], furl, name='snout')
    ball((0.84, 0, 2.21), 0.045, nose, n=10, rings=5, sq=(1, 1.15, 0.8))
    hull([(0.56, -0.1, 2.0), (0.56, 0.1, 2.0), (0.76, -0.06, 1.98), (0.76, 0.06, 1.98), (0.74, -0.05, 1.92),
          (0.74, 0.05, 1.92), (0.58, -0.09, 1.94), (0.58, 0.09, 1.94)], furm, name='jaw')
    hull([(0.56, -0.09, 2.04), (0.56, 0.09, 2.04), (0.8, -0.05, 2.12), (0.8, 0.05, 2.12), (0.77, -0.05, 1.99),
          (0.77, 0.05, 1.99)], maw, name='maw')
    for y in (-0.05, 0.05):
        spike((0.77, y, 2.13), (0.78, y, 2.04), 0.022, fang, n=6)
        spike((0.73, y, 1.99), (0.74, y, 2.07), 0.02, fang, n=6)
    for y in (-0.15, 0.15):     # 둥근 귀 (작게)
        hull([(0.36, y - 0.05, 2.26), (0.36, y + 0.05, 2.26), (0.34, y * 1.2, 2.36), (0.42, y * 1.1, 2.3)], furd,
             name='ear')
    for y in (-0.135, 0.135):
        hull([(0.55, y * 1.03, 2.2), (0.6, y * 0.92, 2.22), (0.61, y * 0.92, 2.205), (0.56, y * 1.03, 2.18)], eye,
             name='eye')
    # 투구판: 이마 -> 콧등을 덮는 쇠 + 가운데 뿔
    hull([(0.36, -0.15, 2.3), (0.36, 0.15, 2.3), (0.5, -0.17, 2.27), (0.5, 0.17, 2.27), (0.62, -0.11, 2.25),
          (0.62, 0.11, 2.25), (0.78, -0.06, 2.25), (0.78, 0.06, 2.25), (0.42, 0, 2.36), (0.6, 0, 2.3)], irond,
         name='chanfron')
    spike((0.5, 0, 2.3), (0.44, 0, 2.52), 0.05, iron, n=6, bend=(0.52, 0, 2.44))
    for y in (-1, 1):
        for k in range(10):
            card(rnd.choice([furd, furm]), (0.4 - k * 0.012, 0.19 * y, 2.16 - k * 0.025),
                 (-0.8, 0.5 * y, -0.4), (0, y, 0), 0.16 + rnd.uniform(0, 0.05), 0.04, lift=0.35)
    flush()
    grow(hb, (0.4, 0, 2.06), 1.5)



# ================================================================ 5차 (12-05, 전부 굽기): 나머지 오일 무기
# 4차 결을 그대로: 각진 조각 · 따로 붙인 띠 · 재질별 모으기. 주색이 겹치지 않게 (석궁 붉은 칠 나무 · 머스킷 흰 연기 ·
# 대포 청동 · 운석 불 · 썰매 검붉은 칠 + 순록 · 카빈 밝은 물푸레 + 놋 · 매머드 적갈 털 + 상아 · 나팔 초록 깃발 ·
# 나침반 황동 별 · 해자 회색 돌 + 불길)
def _flame(mats, base, d, L, w, rnd, sway=0.25, nrm=(0, -1, 0)):
    """불 혀: base 에서 d 쪽으로 휘며 가늘어짐. mats = (겉, 속) — 속은 짧고 가늘게, 조금 앞으로."""
    b = V(*base); dv = V(*d).normalized()
    side = dv.cross(V(*nrm)).normalized()
    s1 = rnd.uniform(-sway, sway); s2 = rnd.uniform(-sway, sway)
    for k, m in enumerate(mats):
        f = 1.0 - 0.38 * k
        ww = w * (1.0 - 0.45 * k)
        off = V(*nrm) * w * 0.35 * k
        pts = [b + off, b + dv * L * f * 0.35 + side * L * s1 * 0.3 + off,
               b + dv * L * f * 0.7 + side * L * s2 * 0.4 + off,
               b + dv * L * f + side * L * (s2 * 0.2 - s1 * 0.3) + off]
        tube([tuple(p) for p in pts], [ww, ww * 0.9, ww * 0.55, 0.002], m, n=7, sq=(0.5, 1.0), soft=2,
             up=nrm, into=True)


def _wheel(c, R, mat_rim, mat_spoke, mat_hub, spokes=10, w=0.06, iron=None):
    """나무 바퀴 (XZ 평면, Y 로 두께): 테 · 살 · 바퀴통 · 쇠 테."""
    torus(R * 0.9, R * 0.1, c, rot=(90, 0, 0), mat=mat_rim, n=32, m=6)
    if iron is not None:
        torus(R * 1.0, R * 0.035, c, rot=(90, 0, 0), mat=iron, n=32, m=5)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        p0 = V(*c) + V(math.cos(a), 0, math.sin(a)) * R * 0.16
        p1 = V(*c) + V(math.cos(a), 0, math.sin(a)) * R * 0.84
        tube([tuple(p0), tuple(p1)], [w * 0.5, w * 0.36], mat_spoke, n=5, into=True)
    cyl(R * 0.2, w * 2.2, c, axis='Y', mat=mat_hub, n=12, smooth=False)


def _rock(c, r, mat, rnd, n=22, sq=(1, 1, 1)):
    pts = []
    for i in range(n):
        z = rnd.uniform(-1, 1); a = rnd.uniform(0, 2 * math.pi); q = math.sqrt(1 - z * z)
        rr = r * rnd.uniform(0.78, 1.08)
        pts.append((c[0] + math.cos(a) * q * rr * sq[0], c[1] + math.sin(a) * q * rr * sq[1], c[2] + z * rr * sq[2]))
    _hullp(mat, pts)


def _move_new(before, M):
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


# ---------------------------------------------------------------- 총: 석궁 (위에서 본 T 자, 붉은 칠 개머리 · 뼈 상감)
def arm_crossbow():
    stock = toon('cbstock', '#6a2416', light='#b8553a', shadow='#1e0806', pat='wood', pat_axis='x', pat_k=0.45,
                 bump=0.3, spec=0.35, gloss=0.3)
    bone = toon('cbbone', '#d6c49a', light='#fff4d4', shadow='#5e4c34', spec=0.35, gloss=0.3, pat='engrave',
                pat_k=0.35, pat_scale=12, bump=0.3)
    prod = toon('cbprod', '#3e4654', light='#b4c0d2', shadow='#0c0e14', spec=1.0, gloss=0.1, metal=1.0, var=0.05,
                hi='#ffffff')
    iron = toon('cbiron', '#2e3034', light='#7a7e86', shadow='#0a0a0c', spec=0.8, gloss=0.18, metal=0.8)
    cord = toon('cbcord', '#c8b890', light='#f4ead0', shadow='#5a4c34', var=0.05)
    wrap = toon('cbwrap', '#2a1a10', light='#6a4a30', deco=('spiral', '#140a06', 16.0))
    head = toon('cbhead', '#5a606a', light='#e8ecf2', shadow='#14161a', spec=1.0, gloss=0.08, metal=1.0, hi='#ffffff')
    shaft = toon('cbshaft', '#8a6a3e', light='#d4b07a', shadow='#2e2010', pat='wood', pat_axis='x', pat_k=0.3)
    fl_r = toon('cbflr', '#a01e16', light='#e85a3c', shadow='#3a0806')
    fl_w = toon('cbflw', '#d8d0bc', light='#fffaf0', shadow='#6a6258')
    # 개머리 (위에서 본 윤곽: 뒤가 넓은 각진 판) — 두께는 Y
    prism([(0.56, 0.06), (0.56, -0.06), (-0.4, -0.075), (-0.62, -0.1), (-1.0, -0.16), (-1.04, 0.14),
           (-0.62, 0.095), (-0.4, 0.075)], 0.14, stock, bevel=0.02)
    # 뼈 상감: 개머리 앞면 (-Y) 길쭉한 판 + 뒤 마름모
    slab([(-0.36, 0.035), (0.3, 0.035), (0.32, -0.035), (-0.34, -0.035)], 0.02, bone, y=-0.075, inset=0.2)
    slab([(-0.95, 0.0), (-0.82, 0.08), (-0.69, 0.0), (-0.82, -0.08)], 0.02, bone, y=-0.075, inset=0.25)
    # 활 (프로드): Z 로 펼친 강철 활, 끝이 뒤로 휨 (단면 납작)
    zs = [-0.82 + i * 0.082 for i in range(21)]
    pp = [(0.5 - 0.3 * (z / 0.82) ** 2, -0.02, z) for z in zs]
    tube(pp, [0.045 + 0.04 * (1 - abs(z) / 0.82) for z in zs], prod, n=8, sq=(1.0, 0.55), up=(0, 1, 0), name='prod')
    for sz in (-1, 1):                    # 활 끝 고리
        torus(0.03, 0.01, (0.2, -0.02, sz * 0.82), rot=(90, 0, 0), mat=iron, n=10, m=4)
    # 활 묶음 (줄 감기) + 쇠 집
    _hullp(iron, [(x, y, z) for x in (0.42, 0.6) for y in (-0.09, 0.06) for z in (-0.11, 0.11)])
    for x in (0.44, 0.49, 0.54, 0.59):
        tube([(x, -0.1, -0.13), (x + 0.01, -0.1, 0.13)], [0.014, 0.014], cord, n=5, into=True)
    # 시위: 끝 -> 걸쇠 (당긴 채)
    for sz in (-1, 1):
        tube([(0.2, -0.04, sz * 0.82), (-0.2, -0.085, sz * 0.02)], [0.012, 0.012], cord, n=5, into=True)
    # 걸쇠 (쇠 너트) + 옆판
    cyl(0.055, 0.05, (-0.2, -0.08, 0.0), axis='Y', mat=iron, n=12, smooth=False)
    slab([(-0.32, 0.06), (-0.1, 0.06), (-0.08, -0.06), (-0.3, -0.07)], 0.015, iron, y=-0.078, inset=0.15)
    # 등자 (앞 쇠고리)
    tube([(0.58, -0.02, -0.07), (0.74, -0.02, -0.12), (0.84, -0.02, -0.05), (0.84, -0.02, 0.05),
          (0.74, -0.02, 0.12), (0.58, -0.02, 0.07)], [0.02] * 6, iron, n=6, soft=2, name='stirrup')
    # 손잡이 감기 (개머리 가운데)
    tube([(-0.55, 0, 0), (-0.42, 0, 0)], [0.11, 0.1], wrap, n=10, sq=(0.75, 1.0), into=True)
    # 볼트: 개머리 위 (-Y) 홈에 얹힘, 앞으로 쭉
    tube([(-0.18, -0.1, 0.0), (0.98, -0.1, 0.0)], [0.017, 0.017], shaft, n=6, into=True)
    _hullp(head, [(0.98, -0.1 + 0.03 * math.cos(a), 0.03 * math.sin(a)) for a in (math.pi * k / 2 for k in range(4))]
           + [(1.16, -0.1, 0.0)])
    for sz, m in ((1, fl_r), (-1, fl_w)):
        slab([(-0.18, 0.0), (-0.02, 0.0), (-0.06, sz * 0.055), (-0.2, sz * 0.06)], 0.008, m, y=-0.1, inset=0.1)
    flush()


# ---------------------------------------------------------------- 총: 머스킷 (긴 총 + 총구 연기 펑)
def arm_musket():
    walnut = toon('mkwal', '#4a2614', light='#8e5432', shadow='#140804', pat='wood', pat_axis='x', pat_k=0.5,
                  bump=0.3, spec=0.4, gloss=0.28)
    steel = toon('mksteel', '#4a4e56', light='#c4c8d0', shadow='#101216', spec=1.0, gloss=0.12, metal=1.0, var=0.05)
    brass = toon('mkbrass', '#a07a32', light='#f2d488', shadow='#3a2410', spec=0.9, gloss=0.18, metal=0.55)
    lockm = toon('mklock', '#5c6068', light='#d8dce2', shadow='#18191e', spec=1.0, gloss=0.15, metal=0.85,
                 pat='engrave', pat_k=0.55, pat_scale=16, bump=0.4)
    dark = toon('mkdark', '#1c1814', light='#5a4c40', spec=0.4)
    smoke = toon('mksmoke', '#b4b0aa', light='#f4f0e8', shadow='#5a5650', var=0.12, glowy=0.6, rim=1.6, core=0.3,
                 soft=0.12)
    smoked = toon('mksmoked', '#7a766e', light='#c8c2b6', shadow='#3a3632', var=0.12, glowy=0.4, soft=0.12)
    flash = glow('mkflash', '#ff8a2a', core='#fff4c0')
    # 개머리 · 앞 나무 (옆 윤곽)
    prism([(-1.06, -0.05), (-0.58, -0.02), (-0.3, 0.0), (1.28, 0.0), (1.3, -0.045), (1.28, -0.07), (-0.14, -0.07),
           (-0.26, -0.1), (-0.46, -0.11), (-0.72, -0.18), (-1.06, -0.34)], 0.1, walnut, bevel=0.02)
    # 놋 개머리판 · 볼 판
    prism([(-1.08, -0.04), (-1.05, -0.04), (-1.05, -0.35), (-1.08, -0.35)], 0.11, brass, bevel=0.006)
    slab([(-0.86, -0.1), (-0.7, -0.08), (-0.66, -0.15), (-0.8, -0.2)], 0.012, brass, y=-0.052, inset=0.3)
    # 총열 (길게) + 띠 + 가늠쇠
    tube([(-0.3, 0, 0.035), (0.6, 0, 0.035), (1.62, 0, 0.035)], [0.036, 0.032, 0.03], steel, n=12, name='barrel')
    cyl(0.018, 0.02, (1.63, 0, 0.035), axis='X', mat=dark, n=10)
    for x in (0.45, 0.88, 1.24):
        torus(0.042, 0.011, (x, 0, 0.02), rot=(0, 90, 0), mat=steel, n=14, m=5, sq=1.3)
    box((0.02, 0.012, 0.03), (1.56, 0, 0.075), mat=brass, bevel=0.003)
    # 꽂을대
    cyl(0.011, 1.3, (0.62, 0, -0.045), axis='X', mat=dark, n=6)
    # 자물쇠 판 · 공이치기 (백조 목) · 부시
    slab([(-0.4, 0.03), (-0.04, 0.03), (0.02, -0.01), (-0.06, -0.05), (-0.38, -0.05)], 0.025, lockm, y=-0.055,
         inset=0.15)
    tube(bez((-0.28, -0.07, 0.0), (-0.36, -0.075, 0.14), (-0.2, -0.075, 0.15), 6), [0.024] * 7, lockm, n=6,
         sq=(1.0, 0.6), name='cock')
    box((0.026, 0.04, 0.12), (-0.03, -0.066, 0.06), rot=(0, -12, 0), mat=lockm, bevel=0.005)
    # 방아쇠울 (놋) + 방아쇠
    tube(bez((-0.08, 0, -0.07), (-0.16, 0, -0.2), (-0.36, 0, -0.1), 8), [0.016] * 9, brass, n=6, name='guard')
    tube(bez((-0.18, 0, -0.07), (-0.2, 0, -0.12), (-0.17, 0, -0.16), 4), [0.016, 0.014, 0.012, 0.01, 0.008],
         lockm, n=5)
    # 총구 불빛 + 연기 펑 (앞으로 · 위로 부푼 덩이 여럿)
    rnd = random.Random(7)
    _hullp(flash, [(1.64, 0, 0.035)] + [(1.78, 0.05 * math.cos(a), 0.035 + 0.05 * math.sin(a))
                                         for a in (2 * math.pi * k / 6 for k in range(6))] + [(1.86, 0, 0.04)])
    for c, r in (((1.86, 0.0, 0.06), 0.1), ((2.0, 0.02, 0.12), 0.14), ((2.12, -0.02, 0.06), 0.12),
                 ((2.18, 0.04, 0.22), 0.15), ((2.02, 0.06, 0.28), 0.12), ((2.32, 0.02, 0.14), 0.13),
                 ((2.3, 0.08, 0.32), 0.11), ((1.94, 0.04, -0.02), 0.08), ((2.42, 0.06, 0.26), 0.09)):
        c = (1.86 + (c[0] - 1.86) * 1.5, c[1], 0.035 + (c[2] - 0.035) * 1.5)
        r = r * 1.45
        ball(c, r, smoke if rnd.random() < 0.7 else smoked, n=12, rings=8,
             sq=(rnd.uniform(0.9, 1.2), 0.9, rnd.uniform(0.8, 1.0)), into=True)
    flush()


# ---------------------------------------------------------------- 포탑: 성벽 대포 (청동 포신 · 나무 포가 · 포탄 더미)
def arm_cannon():
    bronze = toon('cnbronze', '#7c5a22', light='#e8c070', shadow='#2a1806', spec=0.9, gloss=0.2, metal=0.65,
                  hi='#fff0c0')
    patina = toon('cnpat', '#5c6a48', light='#a8b48a', shadow='#1e2418', spec=0.4, gloss=0.3, metal=0.3)
    wood = toon('cnwood', '#4e3622', light='#94704c', shadow='#160e08', pat='wood', pat_axis='x', pat_k=0.5,
                bump=0.35)
    iron = toon('cniron', '#2c2e32', light='#72767e', shadow='#0a0a0c', spec=0.8, gloss=0.2, metal=0.75)
    stone = toon('cnstone', '#4a443c', light='#8a8070', shadow='#1a1612', pat='plates', pat_k=0.4, var=0.15)
    bore = toon('cnbore', '#060404', rim=0.0)
    # 돌 바닥 (성벽 위 한 칸)
    _hullp(stone, [(x, y, z) for x in (-0.8, 0.85) for y in (-0.36, 0.36) for z in (-0.05, -0.13)])
    # 포가: 옆판 둘 (계단 모양) + 쇠 띠 + 뒤 가로판 + 굴대
    for y in (-0.2, 0.2):
        prism([(-0.7, -0.04), (0.42, -0.04), (0.42, 0.22), (0.16, 0.24), (0.04, 0.36), (-0.2, 0.36), (-0.3, 0.26),
               (-0.5, 0.2), (-0.7, 0.08)], 0.07, wood, y=y, bevel=0.012)
        for x in (-0.55, -0.1, 0.3):
            box((0.05, 0.08, 0.04), (x, y, 0.1), mat=iron, bevel=0.004)
    box((0.3, 0.42, 0.06), (-0.55, 0, 0.0), mat=wood, bevel=0.01)
    cyl(0.03, 0.78, (0.14, 0, 0.06), axis='Y', mat=iron, n=8)
    for y in (-0.3, 0.3):
        _wheel((0.14, y, 0.06), 0.17, wood, wood, iron, spokes=8, w=0.05, iron=iron)
    # 포신 (X 축으로 만들고 귀축 기준으로 들어 올림)
    b = snap()
    secs = [(-0.62, 0.09), (-0.58, 0.16), (-0.5, 0.2), (-0.3, 0.19), (-0.1, 0.17), (0.3, 0.15), (0.7, 0.13),
            (0.95, 0.12), (1.02, 0.15), (1.08, 0.15)]
    loft([((x, 0, 0), r, r) for x, r in secs], bronze, n=24, smooth=True, name='barrel')
    for x, r in ((-0.48, 0.215), (-0.1, 0.185), (0.3, 0.16), (0.98, 0.16)):       # 보강 띠
        torus(r, 0.022, (x, 0, 0), rot=(0, 90, 0), mat=bronze, n=24, m=5)
    ball((-0.7, 0, 0), 0.07, bronze, n=10, rings=6)                                # 꼬리 꼭지
    cyl(0.1, 0.02, (1.09, 0, 0), axis='X', mat=bore, n=16)
    for y in (-0.05, 0.05):                                                         # 돌고래 손잡이
        tube(bez((-0.12, y, 0.16), (0.0, y, 0.32), (0.12, y, 0.15), 6), [0.022] * 7, bronze, n=6)
    cyl(0.045, 0.48, (0.0, 0, 0), axis='Y', mat=bronze, n=10)                       # 귀축
    for p in ((0.5, -0.12, 0.06), (0.2, -0.15, -0.04), (0.75, -0.11, -0.05), (-0.3, -0.16, 0.06)):
        ball(p, 0.035, patina, n=8, rings=5, sq=(1.6, 0.3, 1.0))                   # 녹청 얼룩
    _move_new(b, Matrix.Translation(V(0.06, 0, 0.42)) @ Matrix.Rotation(math.radians(-12), 4, 'Y'))
    # 포탄 더미 (앞 가까이)
    for p in ((0.62, -0.28, 0.02), (0.76, -0.28, 0.02), (0.69, -0.2, 0.02), (0.69, -0.26, 0.13)):
        ball(p, 0.07, iron, n=12, rings=8, into=True)
    flush()


# ---------------------------------------------------------------- 공중: 운석우 (불타는 돌 + 꼬리 불)
def arm_meteor():
    rnd = random.Random(31)
    rockm = toon('mtrock', '#2a201c', light='#6a5444', shadow='#0a0606', pat='plates', pat_k=0.5, bump=0.5,
                 var=0.18, rim=1.6)
    hot = glow('mthot', '#ff5a14', core='#ffd27a')
    f_out = glow('mtfo', '#d0381a', core='#ff8a30')
    f_in = glow('mtfi', '#ffa83a', core='#fff2c0')
    # 큰 돌 (오른쪽 아래로 떨어짐) — 각진 껍질 셋을 겹쳐 울퉁불퉁
    C = V(0.55, 0, -0.35)
    _rock(tuple(C), 0.42, rockm, rnd, n=26)
    _rock(tuple(C + V(-0.1, -0.06, 0.18)), 0.24, rockm, rnd, n=16)
    _rock(tuple(C + V(0.16, -0.04, -0.12)), 0.22, rockm, rnd, n=16)
    # 갈라진 틈 (녹은 빛): 앞면 (-Y) 위 꺾인 선
    for k in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        p = C + V(math.cos(a) * 0.12, -0.34, math.sin(a) * 0.12)
        pts = [tuple(p)]
        for j in range(3):
            p = p + V(rnd.uniform(-0.09, 0.09), 0.02, rnd.uniform(-0.09, 0.09))
            pts.append(tuple(p))
        tube(pts, [0.016, 0.012, 0.008, 0.003], hot, n=5, into=True)
    # 뒤로 (왼쪽 위) 끌리는 꼬리 불: 굵은 혀 몇 + 가는 혀 여럿
    back = V(-0.82, 0, 0.57).normalized()
    side = V(0.57, 0, 0.82)
    for k in range(9):
        o = side * rnd.uniform(-0.28, 0.28)
        L = rnd.uniform(0.85, 1.35) * (1.0 - o.length * 0.8)
        _flame((f_out, f_in), tuple(C + o + back * 0.15 + V(0, rnd.uniform(-0.1, 0.1), 0)), tuple(back), L,
               rnd.uniform(0.12, 0.2), rnd, sway=0.18)
    # 돌 뒤 테두리를 감싸는 불
    for k in range(8):
        a = math.radians(100 + k * 22)
        o = V(math.cos(a), 0, math.sin(a)) * 0.34
        _flame((f_out, f_in), tuple(C + o), tuple(back * 0.8 + o.normalized() * 0.4), rnd.uniform(0.35, 0.55), 0.09,
               rnd, sway=0.2)
    # 작은 돌 조각 둘 (뒤따라 옴) + 각자 불 꼬리
    for c, r in (((-0.55, 0.05, 0.55), 0.1), ((-0.1, 0.1, 0.7), 0.07)):
        _rock(c, r, rockm, rnd, n=12)
        _flame((f_out, f_in), c, tuple(back), r * 5, r * 0.8, rnd, sway=0.15)
    flush()


# ---------------------------------------------------------------- 공중: 야간 폭격 (순록이 끄는 썰매가 폭탄을 뿌림)
def arm_santa():
    rnd = random.Random(12)
    lac = toon('stlac', '#3a0e0c', light='#8a2a1e', shadow='#100404', spec=0.6, gloss=0.2, var=0.08)
    gold = toon('stgold', '#a8802e', light='#f4d488', shadow='#3e2810', spec=0.9, gloss=0.18, metal=0.55)
    coat = toon('stcoat', '#8e1a14', light='#d04a32', shadow='#2a0606', pat='cloth', pat_scale=60, bump=0.06)
    fur = toon('stfur', '#c8c2b4', light='#fffaf0', shadow='#5e5a5a', var=0.08)
    sack = toon('stsack', '#5e4426', light='#a8845a', shadow='#1e140a', pat='cloth', pat_scale=40, bump=0.1)
    deer = toon('stdeer', '#5a3a22', light='#a8744a', shadow='#1a0e06', var=0.1)
    deerl = toon('stdeerl', '#b8a080', light='#efe0c4', shadow='#4a3a28', var=0.08)
    antler = toon('stant', '#8a7458', light='#e4d2b0', shadow='#2e2418', pat='ridges', pat_scale=50, pat_k=0.4)
    leath = toon('stleath', '#2a1a10', light='#6a4a30')
    bomb = toon('stbomb', '#1c1e22', light='#6a7078', shadow='#060608', spec=0.9, gloss=0.15, metal=0.6)
    spark = glow('stspark', '#ffb040', core='#fffbe0')
    # --- 썰매 (오른쪽으로 날아감): 옆판 (뒤 등받이 높고 앞이 말림) + 바닥
    prof = [(-0.7, 0.0), (0.3, 0.0), (0.46, 0.06), (0.56, 0.2), (0.52, 0.34), (0.42, 0.32), (0.36, 0.2),
            (0.2, 0.18), (-0.3, 0.2), (-0.5, 0.36), (-0.72, 0.4), (-0.76, 0.2)]
    for y in (-0.26, 0.26):
        prism(prof, 0.05, lac, y=y, bevel=0.012)
    box((1.2, 0.5, 0.05), (-0.2, 0, 0.03), mat=lac, bevel=0.01)
    # 금 테 (옆판 가장자리 + 소용돌이)
    tube([(-0.72, -0.29, 0.38), (-0.5, -0.29, 0.34), (-0.3, -0.29, 0.19), (0.2, -0.29, 0.17), (0.36, -0.29, 0.19),
          (0.42, -0.29, 0.3), (0.52, -0.29, 0.32)], [0.016] * 7, gold, n=6, soft=3, into=True)
    for c, r in (((0.47, -0.29, 0.25), 0.06), ((-0.62, -0.29, 0.26), 0.07)):
        tube([(c[0] + math.cos(t) * r * (1 - t / 9), c[1], c[2] + math.sin(t) * r * (1 - t / 9))
              for t in (k * 0.5 for k in range(14))], [0.014] * 14, gold, n=5, into=True)
    # 미끄럼대 (앞이 말려 올라감) + 받침
    for y in (-0.3, 0.3):
        tube([(-0.85, y, -0.12), (-0.2, y, -0.14), (0.4, y, -0.13), (0.7, y, -0.04), (0.8, y, 0.1), (0.72, y, 0.2),
              (0.62, y, 0.14)], [0.022] * 7, gold, n=6, soft=3, into=True)
        for x in (-0.5, 0.1):
            tube([(x, y, -0.13), (x + 0.05, y, 0.0)], [0.018, 0.018], gold, n=5, into=True)
    # --- 탄 사람 (두건 쓴 붉은 외투, 흰 털 테, 앞으로 숙여 고삐를 쥠)
    _hullp(coat, [(-0.42, -0.16, 0.2), (-0.42, 0.16, 0.2), (-0.05, -0.18, 0.2), (-0.05, 0.18, 0.2),
                  (-0.3, -0.13, 0.62), (-0.3, 0.13, 0.62), (-0.1, -0.14, 0.6), (-0.1, 0.14, 0.6)])
    _hullp(coat, [(-0.24, -0.1, 0.6), (-0.24, 0.1, 0.6), (-0.06, -0.1, 0.62), (-0.06, 0.1, 0.62),
                  (-0.2, 0, 0.84), (-0.26, -0.06, 0.74), (-0.26, 0.06, 0.74), (-0.36, 0, 0.78)])
    tube([(-0.06, -0.1, 0.6), (0.0, -0.11, 0.7), (-0.1, -0.12, 0.76)], [0.03] * 3, fur, n=6, soft=2, into=True)
    _hullp(fur, [(-0.06, -0.06, 0.6), (-0.06, 0.06, 0.6), (0.02, -0.04, 0.5), (0.02, 0.04, 0.5),
                 (-0.04, 0, 0.42)])                                                        # 흰 수염
    tube([(-0.18, -0.17, 0.52), (0.04, -0.19, 0.44), (0.18, -0.19, 0.42)], [0.05, 0.045, 0.04], coat, n=8, soft=2,
         into=True)                                                                        # 팔
    ball((0.2, -0.19, 0.42), 0.035, fur, n=8, rings=5, into=True)
    # 뒤 자루 (불룩한 폭탄 자루) + 삐져나온 폭탄
    _hullp(sack, [(-0.75, -0.18, 0.2), (-0.75, 0.18, 0.2), (-0.45, -0.18, 0.2), (-0.45, 0.18, 0.2),
                  (-0.72, -0.15, 0.52), (-0.72, 0.15, 0.52), (-0.5, -0.12, 0.5), (-0.6, 0, 0.66),
                  (-0.82, 0, 0.4)])
    ball((-0.62, -0.1, 0.66), 0.06, bomb, n=10, rings=6, into=True)
    # --- 순록 하나 (앞에서 뛰어오름): 몸 · 목 · 머리 · 뿔 · 다리 넷
    D = V(1.12, 0, 0.4)
    loft([((D.x + dx, 0, D.z + dz), ry, rz) for dx, dz, ry, rz in
          ((-0.34, -0.02, 0.06, 0.07), (-0.28, 0.0, 0.11, 0.12), (-0.1, 0.02, 0.12, 0.13), (0.1, 0.04, 0.12, 0.14),
           (0.24, 0.06, 0.1, 0.12), (0.3, 0.08, 0.05, 0.06))], deer, n=14, smooth=True, name='deer')
    loft([((D.x + dx, -0.02, D.z + dz), ry, rz) for dx, dz, ry, rz in
          ((-0.22, -0.08, 0.06, 0.05), (0.0, -0.06, 0.08, 0.06), (0.2, -0.02, 0.06, 0.05))], deerl, n=10,
         smooth=True)
    tube([tuple(D + V(0.24, 0, 0.08)), tuple(D + V(0.36, 0, 0.26)), tuple(D + V(0.42, 0, 0.38))], [0.08, 0.06, 0.05],
         deer, n=10, into=True)
    _hullp(deer, [tuple(D + V(x, y, z)) for x, y, z in
                  ((0.36, -0.05, 0.42), (0.36, 0.05, 0.42), (0.42, -0.06, 0.34), (0.42, 0.06, 0.34),
                   (0.6, -0.03, 0.36), (0.6, 0.03, 0.36), (0.58, 0, 0.31), (0.46, 0, 0.45))])
    ball(tuple(D + V(0.61, 0.0, 0.345)), 0.022, bomb, n=8, rings=5, into=True)
    for sy in (-1, 1):                    # 가지 뿔 + 귀
        b0 = D + V(0.42, sy * 0.04, 0.44)
        main = [b0, b0 + V(-0.06, sy * 0.06, 0.14), b0 + V(-0.16, sy * 0.1, 0.26), b0 + V(-0.3, sy * 0.1, 0.32)]
        tube([tuple(p) for p in main], [0.018, 0.015, 0.011, 0.004], antler, n=6, soft=2, into=True)
        for f, d in ((1, V(0.06, 0, 0.12)), (2, V(0.02, 0, 0.14)), (2, V(-0.1, 0, 0.1))):
            spike(tuple(main[f]), tuple(main[f] + d), 0.01, antler, n=5)
        _hullp(deer, [tuple(D + V(0.4, sy * 0.06, 0.42)), tuple(D + V(0.36, sy * 0.13, 0.48)),
                      tuple(D + V(0.42, sy * 0.08, 0.46))])
    for sy in (-1, 1):                    # 다리: 앞은 앞으로, 뒤는 뒤로 (뛰는 중)
        y = sy * 0.07
        tube([tuple(D + V(0.2, y, -0.04)), tuple(D + V(0.34, y, -0.12)), tuple(D + V(0.5, y, -0.08)),
              tuple(D + V(0.58, y, -0.14))], [0.045, 0.03, 0.022, 0.02], deer, n=7, soft=2, into=True)
        tube([tuple(D + V(-0.24, y, -0.04)), tuple(D + V(-0.38, y, -0.14)), tuple(D + V(-0.56, y, -0.16)),
              tuple(D + V(-0.66, y, -0.24))], [0.06, 0.035, 0.022, 0.02], deer, n=7, soft=2, into=True)
    spike(tuple(D + V(-0.32, 0, 0.06)), tuple(D + V(-0.42, 0, 0.14)), 0.03, deerl)
    # 마구 · 고삐 (썰매 앞 -> 순록 가슴) + 목 띠 방울
    for y in (-0.2, 0.2):
        tube([(0.62, y, 0.14), (0.8, y * 0.5, 0.3), (0.98, y * 0.4, 0.4)], [0.012] * 3, leath, n=5, soft=2,
             into=True)
    tube([(0.2, -0.19, 0.42), (0.6, -0.1, 0.5), (1.36, -0.06, 0.64)], [0.007] * 3, leath, n=4, soft=2, into=True)
    torus(0.13, 0.025, tuple(D + V(0.3, 0, 0.12)), rot=(0, 70, 0), mat=leath, n=16, m=5)
    for k in range(3):
        ball(tuple(D + V(0.32, -0.12 + k * 0.12, 0.02)), 0.025, gold, n=8, rings=5, into=True)
    # --- 떨어지는 폭탄 셋 (심지 불꽃)
    for c, r in (((-0.15, -0.05, -0.4), 0.11), ((0.3, 0.02, -0.6), 0.1), ((-0.5, 0.0, -0.66), 0.095)):
        ball(c, r, bomb, n=14, rings=9, into=True)
        cyl(r * 0.35, r * 0.4, (c[0], c[1], c[2] + r * 1.0), mat=bomb, n=8, smooth=False)
        tip = V(c[0] + r * 0.4, c[1], c[2] + r * 1.6)
        tube([(c[0], c[1], c[2] + r * 1.1), tuple(tip)], [0.008, 0.008], leath, n=4, into=True)
        for k in range(6):
            a = rnd.uniform(0, 2 * math.pi)
            tube([tuple(tip), tuple(tip + V(math.cos(a), -0.02, math.sin(a)) * rnd.uniform(0.04, 0.08))],
                 [0.009, 0.001], spark, n=4, into=True)
        ball(tuple(tip), 0.022, spark, n=8, rings=5, into=True)
    flush()


# ---------------------------------------------------------------- 총: 카빈 (짧은 밝은 물푸레 개머리 · 놋 기관부 · 레버)
def arm_g_carbine():
    ash = toon('cbash', '#9a6a36', light='#e8b878', shadow='#3a2410', pat='wood', pat_axis='x', pat_k=0.65,
               bump=0.4, spec=0.4, gloss=0.25)
    brass = toon('cbbr', '#a87c2c', light='#f8dc8c', shadow='#3e2610', spec=1.0, gloss=0.16, metal=0.6,
                 pat='engrave', pat_k=0.5, pat_scale=14, bump=0.4, hi='#fff6d0')
    brass2 = toon('cbbr2', '#a87c2c', light='#f8dc8c', shadow='#3e2610', spec=1.0, gloss=0.16, metal=0.6)
    blue = toon('cbblue', '#262a34', light='#7a8296', shadow='#08090c', spec=1.0, gloss=0.1, metal=1.0, var=0.04)
    bore = toon('cbbore', '#060505', rim=0.0)
    # 개머리 (뒤): 짧고 굽은 권총식 손목
    prism([(-0.22, 0.04), (-0.4, 0.02), (-0.62, -0.02), (-0.98, 0.0), (-0.98, -0.3), (-0.84, -0.3), (-0.56, -0.18),
           (-0.34, -0.12), (-0.22, -0.1)], 0.1, ash, bevel=0.022)
    prism([(-1.0, 0.0), (-0.97, 0.0), (-0.97, -0.3), (-1.0, -0.3)], 0.105, brass2, bevel=0.006)
    # 기관부 (놋, 새김) + 옆판 + 공이치기
    _hullp(brass, [(x, y, z) for x in (-0.24, 0.16) for y in (-0.055, 0.055) for z in (-0.1, 0.07)]
           + [(0.2, sy * 0.045, z) for sy in (-1, 1) for z in (-0.06, 0.05)])
    slab([(-0.16, 0.03), (0.08, 0.03), (0.1, -0.06), (-0.16, -0.06)], 0.012, brass2, y=-0.058, inset=0.25)
    tube(bez((-0.22, 0, 0.05), (-0.3, 0, 0.14), (-0.22, 0, 0.15), 5), [0.02] * 6, blue, n=6, sq=(1.0, 0.6))
    # 레버 고리 (손잡이 아래) + 방아쇠
    tube([(0.08, 0, -0.1), (0.06, 0, -0.18), (-0.12, 0, -0.2), (-0.3, 0, -0.17), (-0.36, 0, -0.12),
          (-0.3, 0, -0.08), (-0.16, 0, -0.12), (-0.06, 0, -0.1)], [0.017] * 8, blue, n=6, soft=2, name='lever')
    tube([(-0.06, 0, -0.1), (-0.08, 0, -0.15)], [0.012, 0.008], blue, n=5)
    # 총열 (짧고 굵은 팔각) + 아래 탄창관 + 앞 나무 + 놋 띠 · 안장 고리
    cyl(0.04, 0.72, (0.56, 0, 0.02), axis='X', mat=blue, n=8, smooth=False)
    cyl(0.026, 0.62, (0.5, 0, -0.06), axis='X', mat=blue, n=10)
    prism([(0.18, -0.02), (0.6, -0.02), (0.62, -0.09), (0.18, -0.1)], 0.085, ash, bevel=0.015)
    for x in (0.62, 0.85):
        torus(0.05, 0.012, (x, 0, -0.02), rot=(0, 90, 0), mat=brass2, n=14, m=5, sq=1.6)
    cyl(0.018, 0.02, (0.93, 0, 0.02), axis='X', mat=bore, n=8)
    box((0.016, 0.01, 0.03), (0.88, 0, 0.07), mat=brass2, bevel=0.003)
    box((0.06, 0.012, 0.03), (0.0, 0, 0.09), mat=blue, bevel=0.004)              # 가늠자
    torus(0.04, 0.01, (-0.05, -0.065, -0.02), rot=(90, 0, 0), mat=brass2, n=12, m=4)   # 안장 고리
    flush()


# ---------------------------------------------------------------- 돌격: 매머드 (적갈 긴 털 · 휜 상아, 옆으로 걸음)
def arm_c_mammoth():
    rnd = random.Random(23)
    under = toon('mmunder', '#2e160c', light='#5a301a', shadow='#100604', var=0.1)
    furd = toon('mmfurd', '#4a200e', light='#8e4422', shadow='#160804', var=0.14, rim=0.4)
    furm = toon('mmfurm', '#743416', light='#c46a32', shadow='#220c04', var=0.14, rim=0.4)
    furl = toon('mmfurl', '#9a4e22', light='#e8955a', shadow='#2e1206', var=0.14, rim=0.4)
    ivory = toon('mmivory', '#c8b48a', light='#fff6dc', shadow='#5a4a30', spec=0.6, gloss=0.25, pat='ridges',
                 pat_axis='x', pat_scale=40, pat_k=0.3)
    skin = toon('mmskin', '#5a2e18', light='#a8683e', shadow='#1a0a04', pat='ridges', pat_axis='z', pat_scale=60,
                pat_k=0.35)
    eye = toon('mmeye', '#0c0806', spec=1.0, gloss=0.1)
    # 몸 (X 축, 어깨 혹이 높고 엉덩이로 비탈짐): (x, z, ry, rz)
    T = [(-0.9, 0.98, 0.18, 0.22), (-0.78, 1.04, 0.34, 0.36), (-0.5, 1.1, 0.42, 0.44), (-0.1, 1.2, 0.46, 0.5),
         (0.25, 1.28, 0.46, 0.54), (0.5, 1.3, 0.4, 0.5), (0.68, 1.26, 0.3, 0.4)]
    loft([((x, 0, z), ry, rz) for x, z, ry, rz in T], under, n=18, smooth=True, name='body')

    def at(x):
        for a, b in zip(T, T[1:]):
            if a[0] <= x <= b[0]:
                t = (x - a[0]) / (b[0] - a[0])
                return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
        return T[0][1:] if x < T[0][0] else T[-1][1:]

    # 다리 넷 (굵은 기둥, 걸음: 가까운 앞 · 먼 뒤가 앞으로)
    legs = [(0.38, -0.22, 0.12, True), (0.42, 0.22, -0.06, False), (-0.58, -0.22, -0.1, True),
            (-0.52, 0.22, 0.1, False)]
    for x, y, sw, near in legs:
        tube([(x, y, 1.0), (x + sw * 0.4, y, 0.55), (x + sw, y, 0.12)], [0.2, 0.16, 0.15], under, n=12, soft=2,
             into=True)
        cyl(0.17, 0.08, (x + sw, y, 0.06), mat=skin, n=12, smooth=False)
        for k in range(26):
            f = rnd.uniform(0.0, 0.85)
            zz = 1.0 - f * 0.88
            a = rnd.uniform(0, 2 * math.pi)
            nv = V(math.cos(a), math.sin(a), 0)
            base = V(x + sw * f, y, zz) + nv * 0.15
            card(rnd.choice([furd, furm] if not near else [furm, furl, furd]), tuple(base),
                 tuple(V(0, 0, -1) + nv * 0.25), tuple(nv), rnd.uniform(0.18, 0.3), 0.04, lift=0.12,
                 side_bend=rnd.uniform(-0.3, 0.3))
    # 몸 털: 긴 털이 배 아래로 치마처럼 늘어짐
    for i in range(34):
        x = -0.9 + i * 0.047
        z, ry, rz = at(x)
        for k in range(44):
            a = 2 * math.pi * k / 44 + rnd.uniform(-0.06, 0.06)
            nv = V(0, math.cos(a) / ry, math.sin(a) / rz).normalized()
            p = V(x, math.cos(a) * ry, z + math.sin(a) * rz)
            low = (1 - math.sin(a)) * 0.5            # 아래쪽일수록 길게
            L = 0.22 + 0.42 * low + rnd.uniform(-0.05, 0.08)
            up = max(0.0, math.sin(a))
            d = V(-0.3 - 0.9 * up + rnd.uniform(-0.2, 0.2), 0, -1 + 0.8 * up) + nv * 0.25
            mats = [furd, furm] if math.cos(a) > 0.3 else [furm, furm, furl, furd]
            card(rnd.choice(mats), tuple(p - nv * 0.02), tuple(d), tuple(nv), L, 0.032, lift=0.1,
                 curl=rnd.uniform(-0.02, 0.06), side_bend=rnd.uniform(-0.3, 0.3))
    # 꼬리
    tube([(-0.9, 0, 1.0), (-1.0, 0, 0.8), (-1.02, 0, 0.62)], [0.04, 0.03, 0.02], under, n=6, into=True)
    for k in range(8):
        card(furd, (-1.02, rnd.uniform(-0.02, 0.02), 0.66), (rnd.uniform(-0.2, 0.2), 0, -1), (-1, 0, 0), 0.16, 0.02)
    flush()
    # 머리: 높은 정수리 혹 + 이마가 앞으로 비탈 (각진 껍질)
    H = V(0.86, 0, 1.46)
    _hullp(furd, [tuple(H + V(x, y, z)) for x, y, z in
                   ((-0.2, -0.22, -0.1), (-0.2, 0.22, -0.1), (0.0, -0.24, 0.12), (0.0, 0.24, 0.12), (-0.08, 0, 0.42),
                    (0.08, -0.12, 0.34), (0.08, 0.12, 0.34), (0.26, -0.17, 0.0), (0.26, 0.17, 0.0),
                    (0.22, -0.15, -0.28), (0.22, 0.15, -0.28), (0.0, -0.18, -0.3), (0.0, 0.18, -0.3))])
    for k in range(120):                      # 머리 털 (정수리에서 뒤 · 아래로)
        a = rnd.uniform(-0.2, math.pi + 0.2)
        p = H + V(rnd.uniform(-0.15, 0.12), math.cos(a) * 0.2, 0.1 + math.sin(a) * 0.28)
        card(rnd.choice([furm, furl, furd]), tuple(p), (-0.7, math.cos(a) * 0.4, -0.5),
             (rnd.uniform(-0.3, 0.3), math.cos(a), math.sin(a)), rnd.uniform(0.18, 0.3), 0.03, lift=0.15)
    ball(tuple(H + V(0.18, -0.17, 0.02)), 0.025, eye, n=8, rings=5, into=True)
    _hullp(furd, [tuple(H + V(x, y, z)) for x, y, z in
                  ((-0.08, -0.24, 0.0), (-0.16, -0.26, 0.08), (-0.2, -0.27, -0.08), (-0.1, -0.25, -0.14))])
    # 코 (주름진 긴 코, 아래로 늘어져 끝이 앞으로 말림)
    tp = [tuple(H + V(x, 0, z)) for x, z in ((0.26, -0.12), (0.36, -0.38), (0.4, -0.7), (0.36, -0.98),
                                             (0.28, -1.12), (0.34, -1.2))]
    tube(tp, [0.13, 0.1, 0.075, 0.06, 0.05, 0.04], skin, n=12, soft=4, into=True)
    # 상아: 앞으로 나가 위로 · 안으로 크게 휨
    for sy, s in ((-1, 1.0), (1, 0.95)):
        b0 = H + V(0.2, sy * 0.12, -0.26)
        pts = [b0, b0 + V(0.28, sy * 0.05, -0.36), b0 + V(0.66, sy * 0.1, -0.32), b0 + V(0.9, sy * 0.06, -0.04),
               b0 + V(0.86, sy * -0.04, 0.24)]
        pts = [tuple(H + (V(*p) - H) * s) for p in pts]
        tube(pts, [0.07, 0.065, 0.055, 0.04, 0.012], ivory, n=10, soft=4, name='tusk')
    flush()


# ---------------------------------------------------------------- 소리: 전투 나팔 (긴 전령 나팔 + 초록 문장 깃발)
def arm_s_trumpet():
    brass = toon('tpbrass', '#a8782a', light='#ffe08a', shadow='#3e2408', spec=1.0, gloss=0.12, metal=0.75,
                 hi='#fff8e0')
    brass2 = toon('tpbr2', '#8c6020', light='#e8b860', shadow='#2e1806', spec=0.9, gloss=0.2, metal=0.6,
                  pat='engrave', pat_k=0.5, pat_scale=14, bump=0.4)
    green = toon('tpgreen', '#1c4a2a', light='#4e9a5a', shadow='#06140a', pat='cloth', pat_scale=70, bump=0.06,
                 var=0.1, glowy=0.2)
    gold = toon('tpgold', '#b8892c', light='#ffe08a', shadow='#4a2c0c', spec=0.8, gloss=0.22, metal=0.45)
    bore = toon('tpbore', '#0a0604', rim=0.0)
    # 관: 입김 -> 곧은 관 -> 넓게 벌어진 나팔
    tube([(-1.0, 0, 0), (-0.96, 0, 0), (-0.9, 0, 0)], [0.04, 0.03, 0.018], brass, n=12)
    tube([(-0.9, 0, 0), (0.0, 0, 0), (0.55, 0, 0)], [0.02, 0.024, 0.03], brass, n=12, name='pipe')
    secs = [(0.55, 0.032), (0.72, 0.045), (0.86, 0.075), (0.96, 0.13), (1.02, 0.2), (1.05, 0.25)]
    loft([((x, 0, 0), r, r) for x, r in secs], brass, n=28, smooth=True, name='bell')
    torus(0.25, 0.014, (1.05, 0, 0), rot=(0, 90, 0), mat=brass2, n=32, m=5)
    cyl(0.22, 0.01, (1.05, 0, 0), axis='X', mat=bore, n=28)
    for x, r in ((-0.55, 0.045), (-0.15, 0.04), (0.38, 0.045)):      # 새긴 공 마디
        _hullp(brass2, [(x + dx, r * math.cos(a) * f, r * math.sin(a) * f)
                        for dx, f in ((-0.05, 0.6), (0, 1.0), (0.05, 0.6))
                        for a in (2 * math.pi * k / 8 for k in range(8))])
    # 깃발: 관에 매단 천 (아래로 늘어져 끝이 제비꼬리), 바람에 조금 물결
    bm = bmesh.new()
    nx, nz = 14, 10
    x0, x1, ztop, zbot = -0.48, 0.3, -0.03, -0.66
    grid = []
    for j in range(nz + 1):
        row = []
        for i in range(nx + 1):
            u, v = i / nx, j / nz
            x = x0 + (x1 - x0) * u
            notch = 0.16 * (1 - abs(u - 0.5) * 2) if j == nz else 0.0
            z = ztop + (zbot - ztop) * v + notch
            y = 0.04 * math.sin(u * 5.0 + v * 1.5) * v
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    edge = [grid[0][0].co.copy(), grid[nz][0].co.copy(), grid[nz][nx // 2].co.copy(), grid[nz][nx].co.copy(),
            grid[0][nx].co.copy()]
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.012)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _link(bm, 'banner', green, smooth=True, sharp_angle=70)
    # 금 테 (깃발 가장자리) + 가운데 문장 (금 고리 + 네 갈래)
    for a, b in zip(edge, edge[1:]):
        tube([tuple(a + V(0, -0.014, 0)), tuple(b + V(0, -0.014, 0))], [0.012, 0.012], gold, n=5, into=True)
    c = V(-0.09, -0.03, -0.3)
    torus(0.1, 0.014, tuple(c), rot=(90, 0, 0), mat=gold, n=24, m=5)
    for a in range(4):
        ang = math.radians(45 + 90 * a)
        d = V(math.cos(ang), 0, math.sin(ang))
        s = d.cross(V(0, 1, 0))
        _hullp(gold, [tuple(c + d * 0.02 + V(0, -0.005, 0)), tuple(c + d * 0.15 + V(0, -0.005, 0)),
                      tuple(c + d * 0.09 + s * 0.04 + V(0, -0.005, 0)),
                      tuple(c + d * 0.09 - s * 0.04 + V(0, -0.005, 0)), tuple(c + V(0, -0.02, 0))])
    # 매단 고리 · 술 둘
    for x in (-0.46, 0.28):
        torus(0.03, 0.008, (x, 0, -0.01), rot=(0, 90, 0), mat=gold, n=10, m=4)
    for x in (-0.48, 0.3):
        tube([(x, -0.01, -0.02), (x - 0.04, -0.02, -0.26), (x - 0.03, -0.02, -0.4)], [0.008] * 3, gold, n=4,
             soft=2, into=True)
        _hullp(gold, [(x - 0.03 + 0.03 * math.cos(a), -0.02 + 0.03 * math.sin(a), -0.42) for a in
                      (2 * math.pi * k / 6 for k in range(6))] + [(x - 0.03, -0.02, -0.56)])
    flush()


# ---------------------------------------------------------------- 회전체: 십자 칼날 (황동 나침반 별)
def arm_sp_compass():
    br_l = toon('cpbrl', '#b08a36', light='#ffe49a', shadow='#4a3010', spec=1.0, gloss=0.1, metal=0.75, hi='#ffffff')
    br_d = toon('cpbrd', '#6a4a1a', light='#c09048', shadow='#24160a', spec=0.9, gloss=0.14, metal=0.65)
    steel = toon('cpsteel', '#7a828e', light='#f4f6fa', shadow='#1c1e24', spec=1.0, gloss=0.06, metal=1.0,
                 hi='#ffffff')
    ring = toon('cpring', '#8c6424', light='#f0c870', shadow='#2e1a06', spec=0.9, gloss=0.18, metal=0.6,
                pat='engrave', pat_k=0.5, pat_scale=18, bump=0.4)
    dial = toon('cpdial', '#1a2230', light='#3e5068', shadow='#06080c', spec=0.8, gloss=0.08)
    red = toon('cpred', '#9a1a14', light='#e85030', shadow='#300404')

    # 별: 긴 날 넷 (등줄로 반은 밝게 · 반은 어둡게) + 짧은 날 넷 — XZ 평면, -Y 가 앞
    def blade(ang, L, w, mats, th=0.05):
        d = V(math.cos(ang), 0, math.sin(ang)); s = V(-math.sin(ang), 0, math.cos(ang))
        tip = d * L; root = d * 0.08
        for sg, m in ((1, mats[0]), (-1, mats[1])):
            _hullp(m, [tuple(root), tuple(root + V(0, -th, 0)), tuple(tip), tuple(d * L * 0.3 + s * sg * w),
                       tuple(s * sg * w * 0.5), tuple(root + V(0, th, 0))])
    for k in range(4):
        blade(math.radians(90 * k + 6), 1.0, 0.16, (br_l, br_d))
    for k in range(4):
        blade(math.radians(45 + 90 * k + 6), 0.62, 0.11, (steel, br_d), th=0.035)
    # 긴 날 끝 강철 날 (끝 1/3 을 갈아 빛남)
    for k in range(4):
        ang = math.radians(90 * k + 6)
        d = V(math.cos(ang), 0, math.sin(ang)); s = V(-math.sin(ang), 0, math.cos(ang))
        _hullp(steel, [tuple(d * 1.0), tuple(d * 0.66 + s * 0.06 + V(0, -0.022, 0)), tuple(d * 0.66 + s * 0.06),
                       tuple(d * 0.68 + V(0, -0.036, 0))])
    # 고리 (눈금 새김) + 가운데 판 · 바늘
    torus(0.42, 0.04, (0, -0.02, 0), rot=(90, 0, 0), mat=ring, n=48, m=6)
    for k in range(32):
        a = 2 * math.pi * k / 32
        box((0.012, 0.01, 0.05 if k % 4 == 0 else 0.03), (math.cos(a) * 0.36, -0.06, math.sin(a) * 0.36),
            rot=(0, -math.degrees(a) + 90, 0), mat=br_d, bevel=0)
    cyl(0.3, 0.05, (0, -0.03, 0), axis='Y', mat=dial, n=40)
    torus(0.3, 0.018, (0, -0.06, 0), rot=(90, 0, 0), mat=ring, n=40, m=5)
    _hullp(red, [(0, -0.07, 0.24), (0.035, -0.07, 0.0), (-0.035, -0.07, 0.0), (0, -0.09, 0.0)])
    _hullp(steel, [(0, -0.07, -0.24), (0.035, -0.07, 0.0), (-0.035, -0.07, 0.0), (0, -0.09, 0.0)])
    ball((0, -0.09, 0), 0.04, br_l, n=10, rings=6, into=True)
    flush()
    R = Matrix.Rotation(math.radians(-18), 4, 'Y')       # 돌아가는 중 (조금 비틀어)
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH':
            ob.data.transform(R)


# ---------------------------------------------------------------- 벽: 화염 해자 (성벽 돌 + 앞 도랑 불길)
def arm_wa_moat():
    rnd = random.Random(44)
    stone = toon('wmstone', '#6a665e', light='#c0b8a8', shadow='#22201c', pat='plates', pat_k=0.35, bump=0.4,
                 var=0.16)
    stoned = toon('wmstoned', '#4a4640', light='#8e867a', shadow='#161412', var=0.14)
    earth = toon('wmearth', '#1e140e', light='#4a3020', shadow='#080404', var=0.1)
    f_out = glow('wmfo', '#c8341a', core='#ff8a30')
    f_in = glow('wmfi', '#ffaa3c', core='#fff2c0')
    coal = glow('wmcoal', '#ff5a14', core='#ffc060')
    # 성벽: 돌 벽돌 줄 (어긋 쌓기) + 위 총안 (머리 넷)
    W0, W1 = -1.0, 1.0
    for row in range(5):
        z = 0.1 + row * 0.16
        x = W0 - (0.12 if row % 2 else 0.0)
        while x < W1:
            w = rnd.uniform(0.2, 0.3)
            x1 = min(x + w, W1)
            xa = max(x, W0)
            if x1 - xa > 0.05:
                box((x1 - xa - 0.018, 0.34, 0.145), ((xa + x1) / 2, 0.25 + rnd.uniform(-0.012, 0.012), z),
                    rot=(rnd.uniform(-1.5, 1.5), 0, rnd.uniform(-1.5, 1.5)),
                    mat=stone if rnd.random() < 0.7 else stoned, bevel=0.018)
            x = x1
    for xc in (-0.8, -0.27, 0.27, 0.8):
        box((0.3, 0.36, 0.24), (xc, 0.25, 0.97), mat=stone, bevel=0.02)
    box((2.06, 0.4, 0.06), (0, 0.25, 0.86), mat=stoned, bevel=0.01)
    # 도랑: 벽 앞 어두운 홈 + 돌 입술
    box((2.1, 0.5, 0.08), (0, -0.2, -0.02), mat=earth, bevel=0.01)
    for x in [W0 + i * 0.21 for i in range(10)]:
        _rock((x + 0.1, -0.48, 0.02), 0.07, stoned, rnd, n=10, sq=(1.4, 0.8, 0.7))
    # 불길: 도랑 따라 큰 혀 · 작은 혀 (위로, 바람에 조금 왼쪽)
    for i in range(16):
        x = W0 + 0.06 + i * 0.125 + rnd.uniform(-0.03, 0.03)
        L = rnd.uniform(0.45, 0.85) * (1.0 if i % 3 else 1.2)
        _flame((f_out, f_in), (x, -0.2 + rnd.uniform(-0.1, 0.1), 0.02), (rnd.uniform(-0.25, 0.05), 0, 1), L,
               rnd.uniform(0.09, 0.14), rnd, sway=0.22)
    for i in range(12):
        x = rnd.uniform(W0, W1)
        _flame((f_out, f_in), (x, -0.36, 0.02), (rnd.uniform(-0.2, 0.2), 0, 1), rnd.uniform(0.2, 0.35), 0.06, rnd)
    for i in range(18):                         # 숯불 알
        ball((rnd.uniform(W0, W1), rnd.uniform(-0.38, -0.05), 0.03), rnd.uniform(0.025, 0.04), coal, n=8, rings=5,
             into=True)
    flush()

WEAPONS = {
    'arm_pistol': (arm_pistol, (14, 18), NAVY, 14),
    'arm_su_wolf': (arm_su_wolf, (10, 30), NAVY),
    'arm_dragon': (arm_dragon, (-6, 16), NAVY, -12),
    'arm_knight': (arm_knight, (8, 28), NAVY),
    'arm_hammer': (arm_hammer, (12, 22), NAVY, 52),
    'arm_wizard': (arm_wizard, (6, 52), NAVY),
    'arm_th_axe': (arm_th_axe, (12, 16), NAVY, 38),
    'arm_bear': (arm_bear, (8, 40), NAVY),
    # 5차 (12-05, 전부 굽기)
    'arm_crossbow': (arm_crossbow, (10, 16), NAVY, 28),
    'arm_musket': (arm_musket, (10, 18), NAVY, 24),
    'arm_cannon': (arm_cannon, (14, 28), NAVY),
    'arm_meteor': (arm_meteor, (8, 14), NAVY),
    'arm_santa': (arm_santa, (10, 22), NAVY),
    'arm_g_carbine': (arm_g_carbine, (12, 18), NAVY, 26),
    'arm_c_mammoth': (arm_c_mammoth, (8, 26), NAVY),
    'arm_s_trumpet': (arm_s_trumpet, (10, 18), NAVY, 22),
    'arm_sp_compass': (arm_sp_compass, (10, 14), NAVY),
    'arm_wa_moat': (arm_wa_moat, (16, 22), NAVY),
}


# ================================================================ 6차 (12-05 다시 배정): 리볼버 · 산탄총 · 토네이도 · 작살총 · 바위 비 · 화염 정령
import os as _os
BOARD = _os.environ.get('C11_CUT') == 'board'   # 판 컷: 움직임 (연기 · 빛 · 흙먼지) 을 덜고 대상만


# ---------------------------------------------------------------- 총: 리볼버 (서부 싱글 액션, 상아 손잡이 · 푸른 강철)
def arm_revolver():
    blue = toon('rvblue', '#262c3a', light='#8a96b0', shadow='#07080c', spec=1.0, gloss=0.1, metal=1.0, var=0.05,
                hi='#ffffff')
    case = toon('rvcase', '#4a4650', light='#b8a8c4', shadow='#121016', spec=0.9, gloss=0.14, metal=0.8, var=0.22,
                pat='engrave', pat_k=0.35, pat_scale=10, bump=0.3)
    ivory = toon('rvivory', '#e2d4b0', light='#fff8e4', shadow='#6a5638', spec=0.5, gloss=0.25, var=0.1, pat='veins',
                 pat_k=0.2, bump=0.15)
    brass = toon('rvbrass', '#a87a2e', light='#f4d27a', shadow='#3e2410', spec=0.9, gloss=0.18, metal=0.55)
    bore = toon('rvbore', '#060505', rim=0.0)
    flash = glow('rvflash', '#ff9a2a', core='#fff4c0')
    # 총열 (길고 둥근) + 가늠쇠 + 탄피 배출 막대 집 (총열 아래)
    cyl(0.058, 0.92, (0.62, 0, 0.0), axis='X', mat=blue, n=20)
    cyl(0.03, 0.02, (1.085, 0, 0.0), axis='X', mat=bore, n=12)
    box((0.05, 0.016, 0.05), (1.03, 0, 0.07), mat=blue, bevel=0.004)
    cyl(0.032, 0.5, (0.42, 0, -0.085), axis='X', mat=blue, n=12)
    ball((0.68, 0, -0.085), 0.036, blue, n=10, rings=6)
    box((0.06, 0.07, 0.07), (0.2, 0, -0.05), mat=blue, bevel=0.01)
    # 몸통 (색 얼룩 경화 강철): 실린더 창을 둘러싼 틀 + 뒤로 내려가는 손잡이 목
    prism([(-0.34, 0.1), (0.17, 0.1), (0.17, -0.12), (0.06, -0.16), (-0.22, -0.16), (-0.36, -0.06)], 0.13, case,
          bevel=0.02)
    # 실린더 (여섯 홈) + 축 핀
    cyl(0.135, 0.3, (0.0, 0, -0.015), axis='X', mat=blue, n=28, bevel=0.012)
    for k in range(6):
        a = 2 * math.pi * k / 6 + math.pi / 6
        cyl(0.03, 0.22, (0.0, math.cos(a) * 0.132, -0.015 + math.sin(a) * 0.132), axis='X', mat=bore, n=8)
    cyl(0.022, 0.08, (0.19, 0, -0.015), axis='X', mat=blue, n=8)
    # 공이치기 (뒤로 젖힌 넓은 박차)
    tube(bez((-0.3, 0, 0.06), (-0.38, 0, 0.2), (-0.5, 0, 0.24), 6), [0.035, 0.034, 0.032, 0.03, 0.03, 0.034, 0.04],
         case, n=8, sq=(1.0, 0.6), name='hammer')
    # 방아쇠울 (놋) + 방아쇠
    tube(bez((0.04, 0, -0.15), (-0.02, 0, -0.34), (-0.24, 0, -0.18), 10), [0.022] * 11, brass, n=8, name='guard')
    tube(bez((-0.06, 0, -0.15), (-0.1, 0, -0.22), (-0.07, 0, -0.27), 5), [0.024, 0.021, 0.018, 0.015, 0.012, 0.01],
         blue, n=6)
    # 손잡이 (쟁기 손잡이 꼴, 상아) + 등쇠
    gp = bez((-0.26, 0, -0.1), (-0.36, 0, -0.38), (-0.6, 0, -0.62), 12)
    tube(gp, [0.1 + 0.035 * (i / 12) for i in range(13)], ivory, n=16, sq=(1.0, 0.72), name='grip', sharp=40)
    tube(bez((-0.36, 0, 0.0), (-0.48, 0, -0.32), (-0.72, 0, -0.6), 8), [0.024] * 9, blue, n=6)
    ball((-0.64, 0, -0.68), 0.07, blue, n=10, rings=6, sq=(1.2, 0.85, 0.7))
    for p in ((-0.32, -0.1, -0.24), (-0.48, -0.12, -0.46)):
        cyl(0.018, 0.02, p, axis='Y', mat=brass, n=10)
    if not BOARD:
        # 한 발: 총구 불 + 앞으로 길게 뻗는 금빛 탄 자국
        _hullp(flash, [(1.1, 0, 0)] + [(1.24, 0.06 * math.cos(a), 0.06 * math.sin(a))
                                       for a in (2 * math.pi * k / 6 for k in range(6))] + [(1.34, 0, 0.0)])
        tube([(1.36, 0, 0.0), (2.2, 0, 0.0)], [0.006, 0.03], flash, n=8, into=True)
        ball((2.24, 0, 0.0), 0.035, brass, n=10, rings=6, sq=(1.6, 1, 1))
    flush()


# ---------------------------------------------------------------- 총: 사냥용 산탄총 (나란한 두 총열 · 공이치기 둘, 넓게 퍼지는 산탄)
def arm_shotgun():
    walnut = toon('sgwal', '#5a2e16', light='#a8683a', shadow='#160804', pat='wood', pat_axis='x', pat_k=0.55,
                  bump=0.35, spec=0.45, gloss=0.25)
    steel = toon('sgsteel', '#30343c', light='#a8b0bc', shadow='#0a0b0e', spec=1.0, gloss=0.1, metal=1.0, var=0.05)
    silver = toon('sgsil', '#8a8c90', light='#f0f0f2', shadow='#24262a', spec=1.0, gloss=0.12, metal=0.9,
                  pat='engrave', pat_k=0.6, pat_scale=16, bump=0.45, hi='#ffffff')
    bore = toon('sgbore', '#060505', rim=0.0)
    flash = glow('sgflash', '#ff8a2a', core='#fff2b8')
    shot = toon('sgshot', '#3a3a3e', light='#c8ccd4', shadow='#0a0a0c', spec=1.0, gloss=0.1, metal=1.0)
    smoke = toon('sgsmoke', '#a8a49c', light='#f0ece2', shadow='#4a4640', var=0.12, glowy=0.6, rim=1.6, core=0.3,
                 soft=0.12)
    # 개머리 (영국식 곧은 손목)
    prism([(-1.12, -0.04), (-0.62, -0.01), (-0.24, 0.02), (-0.2, -0.1), (-0.36, -0.12), (-0.7, -0.2), (-1.12, -0.36)],
          0.11, walnut, bevel=0.022)
    # 기관부 (은 새김, 둥근 몸) + 공이치기 둘 (양옆으로 벌어진 박차)
    _hullp(silver, [(x, y, z) for x in (-0.26, 0.06) for y in (-0.07, 0.07) for z in (-0.1, 0.06)]
           + [(-0.3, sy * 0.05, z) for sy in (-1, 1) for z in (-0.06, 0.03)])
    for sy in (-1, 1):
        tube(bez((-0.16, sy * 0.06, 0.04), (-0.26, sy * 0.075, 0.16), (-0.32, sy * 0.09, 0.15), 6), [0.026] * 7,
             silver, n=6, sq=(1.0, 0.6))
    # 두 총열 (나란히) + 가운데 띠 + 총구
    for sy in (-1, 1):
        cyl(0.044, 1.18, (0.65, sy * 0.044, 0.0), axis='X', mat=steel, n=16)
        cyl(0.03, 0.02, (1.245, sy * 0.044, 0.0), axis='X', mat=bore, n=12)
    box((1.1, 0.03, 0.02), (0.62, 0, 0.05), mat=steel, bevel=0.004)
    ball((1.2, 0, 0.065), 0.012, silver, n=8, rings=4)
    # 앞 나무 + 방아쇠울 + 방아쇠 둘
    prism([(0.06, -0.04), (0.46, -0.04), (0.5, -0.08), (0.06, -0.11)], 0.1, walnut, bevel=0.015)
    tube(bez((0.02, 0, -0.1), (-0.06, 0, -0.26), (-0.28, 0, -0.12), 8), [0.018] * 9, silver, n=6, name='guard')
    for x in (-0.06, -0.13):
        tube(bez((x, 0, -0.1), (x - 0.03, 0, -0.16), (x + 0.0, 0, -0.2), 4), [0.016, 0.014, 0.012, 0.01, 0.008], steel,
             n=5)
    rnd = random.Random(5)
    f_out = glow('sgfo', '#d0381a', core='#ff8a30')
    f_in = glow('sgfi', '#ffa83a', core='#fff2c0')
    # 총구 불꽃: 앞으로 넓게 부채꼴로 터지는 불 혀 (가까이 쓸어버리는 산탄)
    nf = 7 if BOARD else 11
    for k in range(nf):
        a = math.radians(-30 + 60 * k / (nf - 1))
        L = (0.55 if BOARD else 0.7) * (1.0 - 0.35 * abs(k - (nf - 1) / 2) / ((nf - 1) / 2)) * rnd.uniform(0.85, 1.1)
        _flame((f_out, f_in), (1.26, 0, 0.0), (math.cos(a), 0, math.sin(a)), L, 0.09, rnd, sway=0.12)
    ball((1.3, 0, 0.0), 0.09, f_in, n=10, rings=6)
    # 산탄 알: 불 앞으로 흩어짐 (판 컷은 몇 알만 크게)
    ns = 7 if BOARD else 13
    for k in range(ns):
        a = math.radians(-28 + 56 * k / (ns - 1) + rnd.uniform(-3, 3))
        d = rnd.uniform(0.85, 1.05) if BOARD else rnd.uniform(0.85, 1.25)
        p = V(1.26 + math.cos(a) * d, rnd.uniform(-0.08, 0.08), math.sin(a) * d)
        ball(tuple(p), 0.045 if BOARD else 0.036, shot, n=8, rings=5)
        if not BOARD:
            tube([tuple(p - V(math.cos(a), 0, math.sin(a)) * 0.25), tuple(p)], [0.002, 0.014], f_in, n=5, into=True)
    flush()


# ---------------------------------------------------------------- 이벤트: 토네이도 (커리 '캔자스 위의 토네이도' 식 평원 회오리)
def arm_tornado():
    """12-05 다시 (유저 "다시": 돌덩이와 구멍만 보이고 회오리가 없음).
    카드: 커리 '캔자스 위의 토네이도' (1929) 식 — 밝은 누런 풀빛 지평 하늘 앞에 검은 깔때기가 무거운 벽 구름에서
    땅까지 내려옴, 밑동에서 흙먼지 · 부스러기가 돌고, 왼쪽 아래 농가 (헛간 · 풍차 · 휜 나무) 가 크기를 알려 줌.
    판: 깔때기 하나 (어두운 판에서 뜨게 밝은 흙빛 회색), 위 작은 구름 갓 · 밑동 먼지."""
    rnd = random.Random(19)
    H = 2.2                                   # 깔때기: 땅 (z 0.3) -> 구름 밑 (z 0.3 + H)
    Z0 = 0.3

    def cx(z):                                # 밧줄처럼 살짝 S 로 휘는 축
        t = (z - Z0) / H
        return 0.32 + (0.26 if BOARD else 0.16) * math.sin(t * 3.4 + 0.6) - 0.1 * t

    def rad(t):                               # t 0 (땅) .. 1 (구름)
        return 0.06 + 0.1 * t + (0.4 if BOARD else 0.34) * t ** 2.4

    if BOARD:
        funnel = toon('tnfun_b', '#6e665a', light='#d4c6a6', shadow='#2a2520', var=0.2, pat='cloth', pat_k=0.35,
                      glowy=0.15, soft=0.12, rim=1.2)
        band = toon('tnband_b', '#9a8c70', light='#efe0bc', shadow='#3a3226', var=0.15, soft=0.1)
        cloud = toon('tncloud_b', '#33363c', light='#6a6e76', shadow='#16171a', var=0.25, soft=0.5, glowy=0.35, rim=1.0)
        dust = toon('tndust_b', '#7a6c58', light='#c4b494', shadow='#3a3228', var=0.25, soft=0.5, glowy=0.4)
    else:
        funnel = toon('tnfun', '#34332f', light='#6e6a5e', shadow='#121110', var=0.2, pat='cloth', pat_k=0.35,
                      glowy=0.1, soft=0.12, rim=0.6)
        band = toon('tnband', '#55504a', light='#9a9282', shadow='#1e1c18', var=0.15, soft=0.1)
        cloud = toon('tncloud', '#272928', light='#3c3e3a', shadow='#151616', var=0.25, soft=0.6, glowy=0.5, rim=0.15)
        dust = toon('tndust', '#6a6050', light='#a69a80', shadow='#3a3428', var=0.25, soft=0.5, glowy=0.5, rim=0.3)
    debris = toon('tndeb', '#2a2018', light='#6a5640', shadow='#0e0a08')
    plank = toon('tnplank', '#7a5a38', light='#d0a874', shadow='#241608', pat='wood', pat_axis='x', pat_k=0.4)
    # ---- 깔때기: 위가 넓고 아래로 가는 밧줄 (단면 흔들림)
    zs = [Z0 + H * i / 40 for i in range(41)]
    bul = lambda z: 1.0 + 0.07 * math.sin(z * 9.0 + 1.0) + 0.04 * math.sin(z * 23.0)   # 부푼 마디 (매끈한 원뿔 아님)
    loft([((cx(z), 0, z), rad((z - Z0) / H) * bul(z), rad((z - Z0) / H) * 0.92 * bul(z)) for z in zs], funnel, n=24,
         axis='Z', smooth=True, jitter=0.05, seed=3)
    # 감아 도는 가닥 (나선, 밝은 먼지 띠) = 빨아들여 돌림
    # 감아 도는 바람 줄: 높이마다 끊긴 호 (양 끝이 가늘고 조금 비스듬히 오름) = 빨아들여 돌림 (나사 줄처럼 고르지 않게)
    nb = 13 if BOARD else 10
    for k in range(nb):
        t = (k + rnd.uniform(0.1, 0.8)) / nb
        z = Z0 + 0.06 + t * (H - 0.2)
        a0 = rnd.uniform(-2.6, -1.2)                 # 앞쪽 (-Y) 을 지나가게
        span = rnd.uniform(2.6, 4.2)
        rise = rnd.uniform(0.04, 0.12) * (0.5 + t)
        w = (0.022 if BOARD else 0.012) * (0.6 + t) * rnd.uniform(0.7, 1.3)
        pts, rr = [], []
        for i in range(25):
            u = i / 24
            a = a0 + span * u
            zz = z + rise * u
            r = rad((zz - Z0) / H) * 1.04
            pts.append((cx(zz) + math.cos(a) * r, math.sin(a) * r, zz))
            rr.append(0.002 + w * math.sin(math.pi * u) ** 0.7)
        tube(pts, rr, band, n=6, into=True)
    # ---- 밑동: 땅에서 일어나 소용돌이로 빨려 드는 흙먼지 치마 + 도는 부스러기
    nd = 12 if BOARD else 26
    for k in range(nd):
        a = 2 * math.pi * k / nd + rnd.uniform(-0.2, 0.2)
        d = rnd.uniform(0.05, 0.34 if BOARD else 0.55)
        z = Z0 + (rnd.uniform(0.0, 0.3) + 0.6 * max(0.0, 0.22 - d) if BOARD else
                  rnd.uniform(0.0, 0.12) + 0.3 * max(0.0, 0.3 - d))
        ball((cx(Z0) + math.cos(a) * d, math.sin(a) * d * 0.5 - 0.05, z), rnd.uniform(0.06, 0.12) * (1.3 - d),
             dust, n=10, rings=6, sq=(1.3, 1.0, 0.95) if BOARD else (1.8, 1.0, 0.6), into=True)
    for k in range(6 if BOARD else 16):
        z = Z0 + rnd.uniform(0.1, 1.2)
        a = rnd.uniform(0, 2 * math.pi)
        r = rad((z - Z0) / H) + rnd.uniform(0.08, 0.3)
        box((rnd.uniform(0.03, 0.07), 0.012, rnd.uniform(0.015, 0.03)), (cx(z) + math.cos(a) * r, -0.3, z),
            rot=(rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 90)), mat=debris, bevel=0.003)
    # ---- 위: 무거운 벽 구름 (깔때기가 그 밑에서 나옴)
    top = Z0 + H
    if BOARD:
        lobes = [(cx(top) - 0.42, -0.06, 0.26), (cx(top) - 0.12, 0.04, 0.34), (cx(top) + 0.25, 0.0, 0.32),
                 (cx(top) + 0.56, -0.08, 0.22)]
    else:
        lobes = [(x, 0.05 * math.cos(x * 2.1) + rnd.uniform(-0.04, 0.04), rnd.uniform(0.26, 0.36))
                 for x in [-0.95 + 2.1 * k / 8 for k in range(9)]]
    for k, (x, dz, r) in enumerate(lobes):
        ball((x, 0.05 + 0.04 * (k % 2), top + 0.1 + dz), r, cloud, n=16, rings=9,
             sq=(1.4, 1.0, 0.7) if BOARD else (1.5, 1.0, 0.55), into=True)
    if BOARD:
        flush()
        return
    # ---- 농가 (왼쪽 아래, 작게): 헛간 · 풍차 · 바람에 휜 나무 · 울타리
    barn = toon('tnbarn', '#6e2a1c', light='#b4563a', shadow='#22100a', var=0.12, pat='wood', pat_axis='z',
                pat_k=0.3)
    roof = toon('tnroof', '#3a3430', light='#7a7066', shadow='#141210')
    wood = toon('tnwood', '#3a2c20', light='#7a6248', shadow='#120c08')
    leaf = toon('tnleaf', '#3e4a26', light='#7a8a46', shadow='#151a0c', var=0.2)
    bx, by, bz = -0.82, -0.25, Z0
    box((0.34, 0.2, 0.2), (bx, by, bz + 0.1), mat=barn, bevel=0.004)
    prism([(bx - 0.2, bz + 0.2), (bx + 0.2, bz + 0.2), (bx, bz + 0.34)], 0.24, roof, y=by, bevel=0.0)
    box((0.08, 0.01, 0.11), (bx + 0.06, by - 0.105, bz + 0.055), mat=wood, bevel=0.0)
    # 풍차: 가는 쇠 탑 + 날개 바퀴
    wx = -0.48
    for s_ in (-1, 1):
        tube([(wx + 0.06 * s_, by, Z0), (wx + 0.012 * s_, by, Z0 + 0.5)], [0.008, 0.006], wood, n=5, into=True)
    for k in range(3):
        z = Z0 + 0.12 + k * 0.13
        w_ = 0.05 - 0.012 * k
        tube([(wx - w_, by, z), (wx + w_, by, z)], [0.004, 0.004], wood, n=4, into=True)
    for k in range(10):
        a = 2 * math.pi * k / 10 + 0.3
        tube([(wx, by - 0.02, Z0 + 0.52), (wx + math.cos(a) * 0.1, by - 0.02, Z0 + 0.52 + math.sin(a) * 0.1)],
             [0.006, 0.012], wood, n=4, into=True)
    tube([(wx, by, Z0 + 0.52), (wx - 0.16, by, Z0 + 0.54)], [0.005, 0.003], wood, n=4, into=True)
    # 바람에 휜 나무 (깔때기 쪽으로)
    tx = -1.12
    tube([(tx, by + 0.05, Z0), (tx + 0.04, by + 0.05, Z0 + 0.22), (tx + 0.12, by + 0.05, Z0 + 0.38)], [0.02, 0.015,
                                                                                                    0.01], wood,
         n=6, into=True)
    for (dx, dz, r) in ((0.12, 0.42, 0.11), (0.2, 0.38, 0.08), (0.05, 0.36, 0.08), (0.26, 0.44, 0.06)):
        ball((tx + dx, by + 0.05, Z0 + dz), r, leaf, n=10, rings=6, sq=(1.5, 1.0, 0.8), into=True)
    # 울타리 말뚝 (앞 밭 가)
    for k in range(9):
        x = -1.3 + k * 0.18
        tube([(x, -0.45, Z0 - 0.16), (x, -0.45, Z0 - 0.04)], [0.007, 0.006], wood, n=4, into=True)
    tube([(-1.3, -0.45, Z0 - 0.08), (0.16, -0.45, Z0 - 0.09)], [0.004, 0.004], wood, n=4, into=True)
    # 날려 오는 판자 둘
    for (z, a, s) in ((0.95, 0.8, 0.9), (1.5, 2.6, 0.7)):
        p = (cx(z) - rad((z - Z0) / H) - 0.25, -0.35, z)
        box((0.16 * s, 0.015, 0.035 * s), p, rot=(rnd.uniform(-40, 40), rnd.uniform(-50, 50), rnd.uniform(-30, 30)),
            mat=plank, bevel=0.003)
    flush()
    # ---- 그림 판 (뒤): 둥근 화판에 하늘 · 지평 · 밭을 칠함 (가장자리 들쭉날쭉) — 깔때기가 밝은 지평 하늘 앞에 서게
    R0, CZ = 1.62, 1.35
    sky = [(CZ + R0, '#2c302e'), (2.55, '#3c403a'), (2.1, '#6a6e5a'), (1.6, '#9ea084'), (1.05, '#c8c49a'),
           (0.6, '#e0d8ac'), (Z0 + 0.02, '#ece2b2')]
    land = [(Z0 + 0.02, '#8a7a4a'), (Z0 - 0.12, '#a68a4a'), (Z0 - 0.3, '#8a6c36'), (CZ - R0, '#4e3a20')]

    def half_w(z):
        q = (z - CZ) / R0
        return R0 * math.sqrt(max(0.0, 1 - q * q))

    def band_poly(z0, z1, steps=6):
        R, L = [], []
        for i in range(steps + 1):
            z = z0 + (z1 - z0) * i / steps
            R.append((half_w(z) * (1.0 + 0.03 * math.sin(z * 7.0) + 0.015 * math.sin(z * 19.0)), z))
            L.append((-half_w(z) * (1.0 + 0.03 * math.sin(z * 6.0 + 1.0) + 0.015 * math.sin(z * 17.0)), z))
        return R + L[::-1]

    def paint(stops, y, name):
        for k in range(len(stops) - 1):
            (za, ca), (zb, cb) = stops[k], stops[k + 1]
            n = 4
            for i in range(n):
                f0, f1 = i / n, (i + 1) / n
                z0 = zb + (za - zb) * f0
                z1 = zb + (za - zb) * f1
                f = (f0 + f1) / 2
                c = tuple(int(int(cb[1 + 2 * m:3 + 2 * m], 16) * (1 - f) + int(ca[1 + 2 * m:3 + 2 * m], 16) * f)
                          for m in range(3))
                col = '#%02x%02x%02x' % c
                pts = band_poly(min(z0, z1), max(z0, z1))
                if len(pts) >= 3 and half_w((z0 + z1) / 2) > 0.02:
                    prism(pts, 0.01, glow('%s%d_%d' % (name, k, i), col, core=col), y=y, bevel=0.0)
    paint(sky, 1.2, 'tnsky')
    paint(land, 1.2, 'tnland')
    # 하늘 결: 지평 쪽 밝은 띠 위로 비스듬한 구름 줄 (왼쪽이 밝게 갈라짐)
    streak = glow('tnstreak', '#55584a', core='#55584a')
    for k in range(7):
        z = 1.9 + 0.12 * k + rnd.uniform(-0.04, 0.04)
        w_ = half_w(z) * 0.9
        x0 = rnd.uniform(-w_, -w_ * 0.2)
        tube([(x0, 1.1, z), (x0 + w_ * 0.8, 1.1, z + 0.05), (x0 + w_ * 1.5, 1.1, z + 0.02)],
             [0.01, 0.035, 0.008], streak, n=5, into=True)
    # 밭 고랑 (지평으로 모이는 줄)
    furrow = glow('tnfurrow', '#6e5a30', core='#6e5a30')
    for k in range(9):
        xb = -1.4 + k * 0.36
        tube([(xb * 0.35, 1.1, Z0 - 0.02), (xb, 1.1, CZ - R0 * 0.75)], [0.005, 0.016], furrow, n=4, into=True)
    flush()


# ---------------------------------------------------------------- 총: 작살총 (19세기 포경 어깨 작살총, 미늘 작살 · 밧줄)
def arm_g_harpoon():
    iron = toon('hpiron', '#2e3036', light='#8a909c', shadow='#08090c', spec=0.9, gloss=0.16, metal=0.85, var=0.12)
    brass = toon('hpbrass', '#9a742c', light='#f0cc78', shadow='#3a2410', spec=0.9, gloss=0.2, metal=0.55)
    oak = toon('hpoak', '#6a4626', light='#c08a54', shadow='#1c0e06', pat='wood', pat_axis='x', pat_k=0.55, bump=0.3)
    head = toon('hphead', '#4a505a', light='#dfe4ec', shadow='#121418', spec=1.0, gloss=0.08, metal=1.0, hi='#ffffff')
    rope = toon('hprope', '#b49a66', light='#f0dcae', shadow='#4a3a20', var=0.1, deco=('spiral', '#6a5432', 22.0))
    # 짧은 개머리 (어깨 받침) + 손잡이
    prism([(-0.95, -0.02), (-0.4, 0.04), (-0.22, 0.04), (-0.22, -0.1), (-0.42, -0.12), (-0.62, -0.2), (-0.95, -0.32)],
          0.12, oak, bevel=0.02)
    # 굵고 짧은 총열 (쇠) + 놋 띠 + 아가리
    cyl(0.095, 0.78, (0.17, 0, 0.0), axis='X', mat=iron, n=20, bevel=0.01)
    cyl(0.11, 0.08, (0.54, 0, 0.0), axis='X', mat=iron, n=20, bevel=0.01)
    for x in (-0.12, 0.2, 0.46):
        torus(0.1, 0.016, (x, 0, 0), rot=(0, 90, 0), mat=brass, n=20, m=5)
    # 받침 갈래 (회전 걸이: 배 난간에 꽂는 Y 자 쇠) + 기둥
    tube([(0.12, 0, -0.1), (0.12, 0, -0.2), (0.12, 0, -0.62)], [0.03, 0.035, 0.035], iron, n=8)
    for sy in (-1, 1):
        tube(bez((0.12, 0, -0.2), (0.12, sy * 0.12, -0.12), (0.12, sy * 0.12, 0.0), 5), [0.022] * 6, iron, n=6)
    # 공이치기 · 방아쇠 · 방아쇠울
    tube(bez((-0.24, 0, 0.06), (-0.3, 0, 0.16), (-0.22, 0, 0.18), 5), [0.024] * 6, iron, n=6, sq=(1.0, 0.6))
    tube(bez((-0.1, 0, -0.09), (-0.16, 0, -0.24), (-0.34, 0, -0.12), 8), [0.016] * 9, brass, n=6)
    # 작살: 아가리에서 길게 나온 쇠 자루 + 미늘 셋 달린 넓은 촉 + 자루 고리
    tube([(0.5, 0, 0.0), (1.85, 0, 0.0)], [0.026, 0.024], iron, n=8)
    _hullp(head, [(1.8, 0.0, 0.0), (2.32, 0.0, 0.0), (1.9, 0.0, 0.24), (1.9, 0.0, -0.24), (1.82, 0.05, 0.0),
                  (1.82, -0.05, 0.0)])
    for sz in (-1, 1):                                       # 뒤로 꺾인 미늘
        _hullp(head, [(1.9, 0.0, sz * 0.23), (1.62, 0.0, sz * 0.36), (1.84, 0.03, sz * 0.08), (1.84, -0.03, sz * 0.08)])
    torus(0.05, 0.014, (0.7, 0, 0.0), rot=(0, 90, 0), mat=iron, n=14, m=5)
    # 밧줄: 자루 고리에서 늘어져 아래로 사려 감김 (판 컷은 짧게)
    if BOARD:
        tube(bez((0.7, -0.02, -0.05), (0.6, -0.05, -0.45), (0.2, -0.06, -0.5), 10), [0.026] * 11, rope, n=8)
    else:
        tube(bez((0.7, -0.02, -0.05), (0.75, -0.06, -0.55), (0.45, -0.08, -0.72), 12), [0.026] * 13, rope, n=8)
        for k in range(4):
            torus(0.26 - k * 0.012, 0.026, (0.3, -0.05, -0.76 + k * 0.045), rot=(8, 0, 0), mat=rope, n=24, m=6)
    flush()


# ---------------------------------------------------------------- 공중: 바위 비 (무너지는 하늘에서 쏟아지는 화강암 덩이)
def arm_a_boulders():
    rnd = random.Random(23)
    gran = toon('bdgran', '#6a6660', light='#c8c0b0', shadow='#1a1816', pat='plates', pat_k=0.55, bump=0.55, var=0.2,
                rim=1.4)
    gran2 = toon('bdgran2', '#5a5048', light='#b4a48c', shadow='#16120e', pat='plates', pat_k=0.5, bump=0.5, var=0.2,
                 rim=1.4)
    moss = toon('bdmoss', '#4a5a30', light='#9aaa64', shadow='#141a0c', var=0.2)
    dust = toon('bddust', '#5e554a', light='#8a806e', shadow='#3a342c', var=0.25, glowy=0.6, soft=0.4, rim=0.3)
    rocks = [((0.3, 0.0, 0.25), 0.5, gran), ((-0.55, 0.15, 0.95), 0.34, gran2), ((0.75, 0.1, 1.15), 0.26, gran2),
             ((-0.6, 0.05, -0.2), 0.24, gran), ((0.05, 0.2, 1.55), 0.18, gran), ((-1.0, 0.2, 1.6), 0.14, gran2)]
    if BOARD:
        rocks = [((0.1, 0.0, 0.0), 0.5, gran), ((-0.45, 0.15, 0.48), 0.32, gran2), ((0.5, 0.1, 0.52), 0.26, gran2)]
    for c, r, m in rocks:
        C = V(*c)
        _rock(c, r, m, rnd, n=24, sq=(1.15, 1.0, 0.9))
        _rock(tuple(C + V(r * 0.3, -r * 0.2, r * 0.25)), r * 0.55, m, rnd, n=14)
        if r > 0.25:
            ball(tuple(C + V(-r * 0.25, -r * 0.55, r * 0.5)), r * 0.28, moss, n=8, rings=5, sq=(1.4, 0.4, 0.8),
                 into=True)
    if not BOARD:
        # 튀는 돌 부스러기 + 바닥에 닿아 이는 흙먼지
        for k in range(8):
            _rock((rnd.uniform(-1.1, 1.1), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.6, 1.4)), rnd.uniform(0.03, 0.06),
                  gran2, rnd, n=8)
        for k in range(5):
            ball((-0.5 + rnd.uniform(-0.35, 0.35), 0.1, -0.55 + rnd.uniform(0, 0.12)), rnd.uniform(0.12, 0.2), dust, n=10,
                 rings=6, sq=(1.4, 1, 0.7), into=True)
    flush()


# ---------------------------------------------------------------- 정령: 화염 정령 (흑요석 몸에 불이 타오르는 원소 정령, 불씨를 쏨)
def arm_sl_pumpkin():
    rnd = random.Random(29)
    rock = toon('fsrock', '#241c1a', light='#6a4a3a', shadow='#080404', pat='plates', pat_k=0.5, bump=0.5, var=0.15,
                rim=1.8, spec=0.5, gloss=0.2)
    hot = glow('fshot', '#ff5a14', core='#ffd27a')
    f_out = glow('fsfo', '#d0381a', core='#ff8a30')
    f_in = glow('fsfi', '#ffa83a', core='#fff2c0')
    eye = glow('fseye', '#fff0a0', core='#ffffff')
    # 몸: 불기둥 (아래는 가는 불꼬리, 가슴에서 넓어져 어깨 · 머리 위로 치솟음) — 다리 없이 떠 있음
    for k in range(26 if not BOARD else 18):
        t = k / (25 if not BOARD else 17)
        z = 0.15 + 1.45 * t
        w = 0.06 + 0.3 * math.sin(math.pi * min(1.0, t * 1.25)) ** 0.8
        a = rnd.uniform(0, 2 * math.pi)
        base = (math.cos(a) * w * 0.6, math.sin(a) * w * 0.4, z)
        d = (math.cos(a) * 0.35 + rnd.uniform(-0.15, 0.15), 0, 1.0)
        _flame((f_out, f_in), base, d, rnd.uniform(0.35, 0.6) * (0.6 + 0.6 * t), 0.06 + w * 0.35, rnd, sway=0.25)
    for k in range(7):                                     # 아래 불꼬리 (가늘게 휘어 내려감)
        o = (k - 3) * 0.04
        _flame((f_out, f_in), (o, 0.0, 0.55), (o * 2 - 0.25, 0, -1.0), rnd.uniform(0.4, 0.6), 0.07, rnd, sway=0.35)
    # 흑요석 조각: 가슴 판 · 어깨 판 (불 속에 떠 있는 갑옷) + 각진 두개 가면 (눈 구멍에서 빛)
    _hullp(rock, [(-0.18, -0.14, 1.0), (0.18, -0.14, 1.0), (-0.24, -0.08, 1.3), (0.24, -0.08, 1.3), (0.0, -0.24, 1.18),
                  (0.0, -0.02, 0.86), (-0.12, 0.05, 1.2), (0.12, 0.05, 1.2)])
    for sx in (-1, 1):
        _hullp(rock, [(sx * 0.3, -0.05, 1.36), (sx * 0.5, -0.02, 1.44), (sx * 0.46, 0.06, 1.3), (sx * 0.36, -0.12, 1.3),
                      (sx * 0.46, -0.04, 1.56)])
    _hullp(rock, [(-0.13, -0.1, 1.58), (0.13, -0.1, 1.58), (0.0, -0.2, 1.6), (-0.11, 0.0, 1.8), (0.11, 0.0, 1.8),
                  (0.0, -0.14, 1.76), (-0.04, -0.06, 1.94), (0.04, -0.06, 1.94), (0.0, -0.18, 1.5)])
    for sx in (-1, 1):
        ball((sx * 0.055, -0.175, 1.7), 0.03, eye, n=8, rings=5, sq=(1.6, 0.6, 0.6))
    for k in range(5):                                      # 갑옷 판 틈 (녹은 빛)
        p0 = V(rnd.uniform(-0.12, 0.12), -0.21, rnd.uniform(1.0, 1.25))
        pts = [tuple(p0)]
        for j in range(3):
            p0 = p0 + V(rnd.uniform(-0.06, 0.06), 0.0, rnd.uniform(-0.06, 0.06)); pts.append(tuple(p0))
        tube(pts, [0.014, 0.01, 0.007, 0.003], hot, n=5, into=True)
    # 머리 불 (두개 뒤에서 높이 치솟는 불꽃 갈기)
    for k in range(9):
        a = math.radians(70 + k * 5)
        _flame((f_out, f_in), (math.cos(a) * 0.1, 0.05, 1.82), (math.cos(a) * 0.5 - 0.15, 0, 1.0),
               rnd.uniform(0.5, 0.8), 0.08, rnd, sway=0.22)
    # 팔: 흑요석 팔뚝 + 불로 된 위팔, 오른손은 앞으로 내밀어 불씨를 던짐
    tube([(0.44, 0, 1.38), (0.66, -0.06, 1.18), (0.86, -0.1, 1.24)], [0.07, 0.065, 0.055], rock, n=8, soft=2)
    tube([(-0.44, 0, 1.38), (-0.6, 0.0, 1.12), (-0.62, 0.0, 0.9)], [0.07, 0.065, 0.055], rock, n=8, soft=2)
    for (p0, d) in (((0.86, -0.1, 1.24), (0.4, 0, 1.0)), ((-0.62, 0.0, 0.9), (-0.3, 0, 1.0))):
        for k in range(4):
            _flame((f_out, f_in), p0, (d[0] + rnd.uniform(-0.3, 0.3), 0, d[2]), 0.3, 0.06, rnd)
    ball((0.9, -0.1, 1.26), 0.09, hot, n=12, rings=7)
    if not BOARD:
        for (p0, r) in (((1.35, -0.05, 1.34), 0.075), ((1.78, -0.05, 1.44), 0.06)):
            ball(p0, r, hot, n=10, rings=6)
            _flame((f_out, f_in), p0, (-1.0, 0, -0.2), r * 6, r * 0.9, rnd, sway=0.1)
    flush()


WEAPONS.update({
    'arm_revolver': (arm_revolver, (14, 18), NAVY, 14),
    'arm_shotgun': (arm_shotgun, (22, 18), NAVY, 22),
    'arm_tornado': (arm_tornado, (3, 0), NAVY),
    'arm_g_harpoon': (arm_g_harpoon, (12, 18), NAVY, 18),
    'arm_a_boulders': (arm_a_boulders, (8, 14), NAVY),
    'arm_sl_pumpkin': (arm_sl_pumpkin, (8, 16), NAVY),
})


# ================================================================ 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 · 대상만, 정면 (0°, 0°). 운석 · 머스킷 연기와 같은 재질 결 (불 혀 _flame · 연기 공), 덩어리 크게.
def _fx_fire():
    return (glow('fxfo', '#c8381a', core='#ff8a30'), glow('fxfi', '#ffa83a', core='#fff2c0'))


def _fx_smoke_mats():
    return (toon('fxsmoke', '#8a827a', light='#e4ddd2', shadow='#3e3832', var=0.14, glowy=0.5, rim=1.4, core=0.3,
                 soft=0.14),
            toon('fxsmoked', '#5e5650', light='#a89e92', shadow='#262220', var=0.14, glowy=0.35, soft=0.14))


def fx_shot_oil():
    """탄: 옆에서 본 달군 탄환 (머리 오른쪽) + 뒤로 끌리는 불 혀 (운석 꼬리 결)."""
    rnd = random.Random(4)
    f_out, f_in = _fx_fire()
    hot = glow('fxshot', '#ff7a1a', core='#fff6d8')
    ball((0.62, -0.05, 0.0), 0.26, hot, n=16, rings=10, sq=(1.25, 1.0, 1.0))
    for k in range(7):
        z = (k - 3) * 0.06
        L = rnd.uniform(1.05, 1.45) * (1.0 - abs(z) * 1.6)
        _flame((f_out, f_in), (0.55, 0.0, z), (-1.0, 0.0, -z * 0.25), L, rnd.uniform(0.12, 0.17), rnd, sway=0.10)
    flush()


def fx_beam_oil():
    """광선 한 토막 (4 : 1, 좌우 잘린 띠): 흰 금빛 심 · 주황 불빛 띠 · 위아래로 뒤로 흘러 나부끼는 불 혀."""
    rnd = random.Random(8)
    f_out, f_in = _fx_fire()
    outer = glow('fxbo', '#e0601e', core='#ffb050')
    core = glow('fxbc', '#ffd27a', core='#fffbea')
    X0, X1 = -2.0, 2.0
    for s in (1, -1):
        for k in range(10):
            x = X0 + 0.32 + k * 0.4 + (0.2 if s < 0 else 0.0)
            if x > X1 - 0.05:
                continue
            _flame((f_out, f_in), (x, 0.05, 0.1 * s), (-0.75, 0.0, s * 0.66), rnd.uniform(0.26, 0.38),
                   rnd.uniform(0.1, 0.13), rnd, sway=0.25)
    tube([(X0, 0.0, 0.0), (X1, 0.0, 0.0)], [0.18, 0.18], outer, n=16, sq=(1.0, 1.0), name='beam_o')
    tube([(X0, -0.25, 0.0), (X1, -0.25, 0.0)], [0.09, 0.09], core, n=12, sq=(1.0, 1.0), name='beam_c')
    flush()


def fx_boom_oil():
    """폭발 한 송이 (정면): 하얗게 끓는 불덩이 + 사방으로 뻗는 불 혀 (길이 들쭉날쭉) + 뒤 위쪽 그을린 연기 덩이."""
    rnd = random.Random(21)
    f_out, f_in = _fx_fire()
    hot = glow('fxboom', '#ff8a2a', core='#fff6d8')
    sm, smd = _fx_smoke_mats()
    for k in range(7):
        a = math.radians(rnd.uniform(20, 160) if k < 5 else rnd.uniform(200, 340))
        r = rnd.uniform(0.5, 0.68)
        ball((math.cos(a) * r, 0.45, math.sin(a) * r), rnd.uniform(0.24, 0.32), smd if k % 2 else sm, n=12, rings=8,
             into=True)
    n = 15
    for k in range(n):
        a = 2 * math.pi * (k + rnd.uniform(-0.25, 0.25)) / n
        d = (math.cos(a), 0.0, math.sin(a))
        L = (0.78, 0.5, 0.66)[k % 3] * rnd.uniform(0.9, 1.1)
        _flame((f_out, f_in), (d[0] * 0.18, 0.1, d[2] * 0.18), d, L, rnd.uniform(0.15, 0.2), rnd, sway=0.18)
    ball((0.0, -0.3, 0.0), 0.34, hot, n=18, rings=12)
    flush()


def fx_smoke_oil():
    """연기 덩이: 부푼 연기 공 여럿 (머스킷 연기 결, 밝은 쪽 왼쪽 위)."""
    rnd = random.Random(13)
    sm, smd = _fx_smoke_mats()
    for c, r in (((0.0, 0.0, 0.0), 0.42), ((-0.36, 0.1, -0.16), 0.34), ((0.38, 0.08, -0.18), 0.32),
                 ((0.12, -0.05, 0.32), 0.3), ((-0.26, 0.02, 0.28), 0.26), ((0.44, 0.12, 0.2), 0.22),
                 ((-0.1, -0.12, -0.36), 0.24)):
        ball(c, r, sm if rnd.random() < 0.7 else smd, n=14, rings=9,
             sq=(rnd.uniform(0.95, 1.15), 0.9, rnd.uniform(0.85, 1.0)), into=True)
    flush()


def fx_ring_oil():
    """충격파 고리 (위에서 본): 옅은 금빛 흙먼지 고리 (굵기 반지름 12% 안팎, 굵기가 물결치듯 고르지 않게), 가운데는 비움."""
    dust = toon('fxdust', '#c4ac80', light='#fff2d0', shadow='#6a5a40', var=0.16, glowy=0.6, rim=1.4, core=0.35,
                soft=0.14)
    pts, rad = [], []
    n = 120
    for i in range(n + 1):
        t = 2 * math.pi * i / n
        R = 0.935 + 0.008 * math.sin(3 * t + 0.4)
        pts.append((math.cos(t) * R, 0.0, math.sin(t) * R))
        rad.append(0.055 + 0.01 * math.sin(5 * t) + 0.006 * math.sin(11 * t + 1.0))
    tube(pts, rad, dust, n=10, cap=False, name='ring')
    flush()


WEAPONS.update({
    'fx_shot_oil': (fx_shot_oil, (0, 0), NAVY),
    'fx_beam_oil': (fx_beam_oil, (0, 0), NAVY),
    'fx_boom_oil': (fx_boom_oil, (0, 0), NAVY),
    'fx_smoke_oil': (fx_smoke_oil, (0, 0), NAVY),
    'fx_ring_oil': (fx_ring_oil, (0, 0), NAVY),
})
