"""c12 natural 샘플: 거미 떼 · 모기 떼 · 독 포자밭 · 피라냐 떼 — 19세기 박물학 도판 식.

형태 규칙: 도판의 표본처럼 정확하고 마른 비율 (장난감 · 동글동글 금지). 몸 마디 · 다리 마디 · 날개 맥 ·
비늘 · 주름살처럼 '관찰한' 구조를 보여 준다. 카드 컷은 한 장에 큰 표본 하나 + 작은 그림 (Fig. 2 · 3),
판 컷 (BOARD) 은 큰 표본 하나만, 다리 · 더듬이는 굵고 적게.

좌표: X = 오른쪽, Z = 위, -Y = 카메라 쪽. 거미 · 모기는 등이 카메라를 보는 위에서 본 표본 (머리 = +Z),
버섯 · 물고기는 옆모습 (물고기 머리 = +X).
"""
import math, os, random
import bpy, bmesh
from mathutils import Vector, Matrix
from rig import loft, prism, slab, hull, _link, NAVY
from style_natural import mat, caption

BOARD = os.environ.get('C11_CUT') == 'board'


# ------------------------------------------------------------------ 도구
def _snap():
    return {o.name for o in bpy.context.scene.objects}


def place(before, M, local=False):
    """before 뒤에 만든 메시를 M 으로 (작은 그림 Fig. 2 · 3 을 옮기고 돌림).
    local: 메시 대신 물체를 옮김 (물체 좌표로 칠을 가르는 재질 — 물고기 배 — 이 따라오게)."""
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            if local:
                ob.matrix_world = M @ ob.matrix_world
            else:
                ob.data.transform(M)


def M_of(loc=(0, 0, 0), s=1.0, ry=0.0, rx=0.0, rz=0.0):
    return (Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(ry), 4, 'Y')
            @ Matrix.Rotation(math.radians(rx), 4, 'X') @ Matrix.Rotation(math.radians(rz), 4, 'Z')
            @ Matrix.Diagonal(Vector((s, s, s, 1))))


def egg(c, rx, ry, rz, m, n=18, rings=12, k=0.0, name='egg', **kw):
    """타원체 (k>0 이면 +Z 쪽이 뾰족한 알)."""
    secs = []
    for i in range(rings):
        t = math.pi * (i + 0.5) / rings
        z = -math.cos(t)
        w = math.sin(t) * (1 - k * z * 0.5)
        secs.append(((c[0], c[1], c[2] + z * rz), w * rx, w * ry))
    return loft(secs, m, n=n, axis='Z', smooth=True, name=name, **kw)


def spline(ctrl, k=6):
    P = [Vector(p) for p in ctrl]
    out = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for s in range(k):
            t = s / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return out


def tube(pts, r, m, n=8, name='tube', **kw):
    """3D 점을 따라가는 관, 반지름 r (숫자 또는 점마다)."""
    bm = bmesh.new()
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = Vector((0, 1, 0))
        if abs(u.dot(t)) > 0.95:
            u = Vector((0, 0, 1))
        w = t.cross(u).normalized(); u = w.cross(t).normalized()
        rr = max(r[i] if isinstance(r, (list, tuple)) else r, 0.002)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * j / n) + w * math.sin(2 * math.pi * j / n)) * rr)
                      for j in range(n)])
    for A, B in zip(rings, rings[1:]):
        for j in range(n):
            q = (j + 1) % n
            bm.faces.new((A[j], A[q], B[q], B[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, m, smooth=True, sharp_angle=80, **kw)


def seg_tube(pts, radii, mats, cuts, name='seg'):
    """한 줄 점을 cuts (점 번호) 에서 끊어 마디마다 다른 재질 (다리 마디 띠)."""
    idx = [0] + list(cuts) + [len(pts) - 1]
    for k in range(len(idx) - 1):
        a, b = idx[k], idx[k + 1]
        tube(pts[a:b + 1], radii[a:b + 1], mats[k % len(mats)], name=f'{name}{k}')


def polar(c, ang, r, y):
    a = math.radians(ang)
    return (c[0] + math.sin(a) * r, y, c[2] + math.cos(a) * r)


# ------------------------------------------------------------------ 거미 (Lycosa)
def spider(B=BOARD):
    car = mat('sp_car', 'sepia', tone=0.48, axis=(0.3, 0.2, 1.0), soft=True, stip=0.5)
    abd = mat('sp_abd', 'ochre', tone=0.5, axis=(1.0, 0.15, 0.2), soft=True, stip=0.6)
    mark = mat('sp_mark', 'umber', tone=0.25, soft=True)
    legd = mat('sp_legd', 'sepia', tone=0.42, axis=(1, 0.2, 0.6))
    legl = mat('sp_legl', 'ochre', tone=0.7, axis=(1, 0.2, 0.6))
    eye = mat('sp_eye', 'umber', ink=1.0)
    chel = mat('sp_chel', 'umber', tone=0.3, soft=True)
    C = (0.0, 0.0, 0.24)
    egg(C, 0.23, 0.12, 0.27, car, name='carapace')
    egg((0, 0.03, -0.36), 0.30, 0.19, 0.42, abd, k=-0.25, name='abdomen')
    egg((0, -0.02, -0.04), 0.06, 0.06, 0.06, car, name='pedicel')
    if not B:
        # 등 무늬: 심장 자국 (창 모양) + 옆 갈매기 점
        egg((0, -0.17, -0.2), 0.065, 0.035, 0.2, mark, k=0.4, name='cardiac')
        for k in range(3):
            z = -0.45 - k * 0.11
            for sx in (-1, 1):
                egg((sx * (0.12 - k * 0.025), -0.13 + k * 0.012, z), 0.05 - k * 0.01, 0.03, 0.025, mark,
                    name='chev', rings=6, n=10)
        # 머리 가슴 가운데 줄 (흰 띠 대신 짙은 홈)
        egg((0, -0.115, 0.22), 0.025, 0.02, 0.16, mark, name='fovea', rings=8, n=10)
    # 눈: 앞 줄 넷 + 큰 가운데 둘 + 뒤 둘 (Lycosidae)
    for x, z, r in ((0.045, 0.43, 0.035), (-0.045, 0.43, 0.035), (0.08, 0.36, 0.028), (-0.08, 0.36, 0.028),
                    (0.025, 0.485, 0.016), (-0.025, 0.485, 0.016), (0.065, 0.48, 0.014), (-0.065, 0.48, 0.014)):
        if B and r < 0.03:
            continue
        egg((x, -0.105 if z < 0.45 else -0.08, z), r, r * 0.8, r, eye, name='eye', rings=6, n=10)
    # 위턱 (chelicerae) + 엄니
    for sx in (-1, 1):
        egg((sx * 0.055, -0.04, 0.53), 0.055, 0.05, 0.09, chel, name='chel')
    # 다리 넷 쌍: (방향°, 길이, 굽는 쪽)
    LEGS = ((28, 1.18, -1), (62, 1.0, -1), (112, 0.92, 1), (152, 1.22, 1))
    th = 1.9 if B else 1.0
    for sx in (-1, 1):
        for ang, Lg, bend in LEGS:
            if B:
                Lg *= 0.82
            a0 = ang
            ctrl = []
            for t, da, y in ((0.0, 0, -0.02), (0.36, 0, -0.2), (0.62, 10, -0.15), (0.86, 18, -0.02), (1.0, 22, 0.04)):
                r = 0.19 + Lg * t
                p = polar(C, a0 + bend * da, r, y)
                ctrl.append((sx * p[0], p[1], p[2]))
            pts = spline(ctrl, 5)
            n = len(pts)
            radii = [th * (0.042 - 0.028 * (i / (n - 1)) ** 0.8) for i in range(n)]
            # 넓적다리 (짙게) | 무릎 (밝게) | 정강이 (짙게) | 발목 (밝게) | 발끝 (짙게)
            seg_tube(pts, radii, [legd, legl], [int(n * 0.36), int(n * 0.44), int(n * 0.66), int(n * 0.84)],
                     name='leg')
        # 더듬이다리 (pedipalp)
        ctrl = [polar(C, 8, 0.24, -0.04), polar(C, 12, 0.42, -0.12), polar(C, 22, 0.55, -0.06)]
        pts = spline([(sx * p[0], p[1], p[2]) for p in ctrl], 5)
        seg_tube(pts, [th * 0.034] * len(pts), [legd, legl], [len(pts) // 2], name='palp')


def arm_sw_spiders():
    caption('Lycosa tarantula.', 'Pl. XIV.', '1. 2. 3.')
    spider()
    if not BOARD:
        b = _snap(); spider(); place(b, M_of((-1.05, 0.0, -1.55), 0.38, ry=-28))
        b = _snap(); spider(); place(b, M_of((1.05, 0.0, -1.5), 0.34, ry=34, rx=-55))


# ------------------------------------------------------------------ 모기 (Culex)
def mosquito(B=BOARD):
    th = mat('mq_th', 'sepia', tone=0.5, soft=True, stip=0.5, axis=(1, 0.2, 0.3))
    ab_d = mat('mq_abd', 'umber', tone=0.4, soft=True, axis=(1, 0.1, 0.2))
    ab_l = mat('mq_abl', 'bone' if not B else 'ochre', tone=0.85 if not B else 0.6, soft=True, axis=(1, 0.1, 0.2))
    head = mat('mq_head', 'sepia', tone=0.45, soft=True)
    eye = mat('mq_eye', 'umber', ink=0.95, soft=True)
    prob = mat('mq_prob', 'umber', tone=0.3)
    wing = mat('mq_wing', 'slate', tone=1.0, flat=0.92, rim=0.0, axis=(0.2, 0.1, 1.0), cross=1.0)
    vein = mat('mq_vein', 'sepia', ink=0.8)
    legd = mat('mq_legd', 'umber', tone=0.35)
    legl = mat('mq_legl', 'bone', tone=0.9)
    hair = mat('mq_hair', 'sepia', tone=0.4)
    s = 1.0
    # 날개 (몸 뒤, 등 쪽에서 비스듬히 펼침): 긴 칼날 모양 + 맥 다섯
    for sx in (-1, 1):
        root = Vector((sx * 0.07, 0.06, 0.24))
        ang = math.radians(128 if not B else 118)
        d = Vector((sx * math.sin(ang), 0.0, math.cos(ang)))
        nrm = Vector((-d.z, 0, d.x)) * (1 if sx > 0 else -1)
        Lw, Ww = (1.0, 0.17) if not B else (0.85, 0.24)
        prof = []
        for i in range(13):
            t = i / 12
            w = Ww * (math.sin(math.pi * min(1, t * 1.05)) ** 0.6) * (0.35 + 0.65 * t ** 0.3)
            p = root + d * (Lw * t)
            prof.append(p + nrm * w * 0.55)
        for i in range(12, -1, -1):
            t = i / 12
            w = Ww * (math.sin(math.pi * min(1, t * 1.05)) ** 0.6) * (0.35 + 0.65 * t ** 0.3)
            p = root + d * (Lw * t)
            prof.append(p - nrm * w * 0.45)
        prism([(p.x, p.z) for p in prof], 0.01, wing, y=0.06, bevel=0.0, name='wing')
        if not B:
            for f in (-0.18, 0.16):
                pts = []
                for i in range(1, 12):
                    t = i / 12
                    w = Ww * (math.sin(math.pi * min(1, t * 1.05)) ** 0.6) * (0.35 + 0.65 * t ** 0.3)
                    p = root + d * (Lw * t * (0.97 if abs(f) < 0.3 else 0.9)) + nrm * w * f
                    pts.append((p.x, 0.045, p.z))
                ob = tube(pts, 0.0035, vein, n=5, name='vein')
                ob['noline'] = True
    # 가슴 · 머리 · 배
    egg((0, -0.01, 0.22), 0.12, 0.11, 0.16, th, name='thorax')
    egg((0, -0.03, 0.42), 0.075, 0.07, 0.07, head, name='head')
    for sx in (-1, 1):
        egg((sx * 0.048, -0.05, 0.43), 0.042, 0.045, 0.055, eye, name='eye', rings=8, n=12)
    nseg = 8 if not B else 5
    for i in range(nseg):
        t = i / (nseg - 1)
        z = 0.06 - (0.92 if not B else 0.75) * t
        rr = 0.072 - 0.022 * t
        egg((0, 0.0, z), rr, rr * 0.8, 0.07 if not B else 0.095, ab_d if i % 2 == 0 else ab_l, name='abd')
    # 주둥이 (침) + 수염
    tube([(0, -0.05, 0.47), (0, -0.06, 0.75), (0, -0.05, 1.02 if not B else 0.82)],
         [0.014 * (1.7 if B else 1), 0.011 * (1.7 if B else 1), 0.005 * (1.7 if B else 1)], prob, name='prob')
    if not B:
        for sx in (-1, 1):
            tube([(sx * 0.02, -0.06, 0.47), (sx * 0.03, -0.07, 0.62)], [0.01, 0.007], prob, name='palp')
            # 깃털 더듬이: 줄기 + 마디마다 털 고리
            stem = spline([(sx * 0.03, -0.06, 0.48), (sx * 0.1, -0.06, 0.66), (sx * 0.2, -0.05, 0.84)], 6)
            tube(stem, 0.005, hair, n=5, name='ant')
            for k in range(2, len(stem), 2):
                p = Vector(stem[k]); t = k / len(stem)
                for a in range(-3, 4):
                    aa = math.radians(a * 28)
                    tip = p + Vector((math.sin(aa) * 0.06 * (1 - t * 0.5), 0, math.cos(aa) * 0.02 - 0.0))
                    tube([p, tip], [0.0025, 0.0012], hair, n=4, name='plume')
    # 다리 셋 쌍: 아주 길고 가늘게, 흰 · 검은 마디 띠
    LEGS = ((30, 1.25, -1), (95, 1.15, 1), (150, 1.4, 1)) if not B else ((38, 0.8, -1), (98, 0.72, 1), (148, 0.85, 1))
    tk = 2.6 if B else 1.0
    C = (0, 0, 0.2)
    for sx in (-1, 1):
        for ang, Lg, bend in LEGS:
            ctrl = []
            for t, da, y in ((0.0, 0, -0.02), (0.3, 0, -0.18), (0.55, 8, -0.12), (0.8, 16, -0.02), (1.0, 24, 0.04)):
                p = polar(C, ang + bend * da, 0.1 + Lg * t, y)
                ctrl.append((sx * p[0], p[1], p[2]))
            pts = spline(ctrl, 6)
            n = len(pts)
            radii = [tk * (0.016 - 0.01 * i / (n - 1)) for i in range(n)]
            cuts = [int(n * 0.3), int(n * 0.36), int(n * 0.55), int(n * 0.6), int(n * 0.8), int(n * 0.85)]
            seg_tube(pts, radii, [legd, legl], cuts if not B else cuts[:4], name='leg')


def arm_sw_mosquito():
    caption('Culex pipiens.', 'Pl. VIII.', '1. 2. 3.')
    mosquito()
    if not BOARD:
        b = _snap(); mosquito(); place(b, M_of((-1.15, 0.0, -1.45), 0.4, ry=-38))
        b = _snap(); mosquito(); place(b, M_of((1.1, 0.0, -1.5), 0.36, ry=50, rx=-62))


# ------------------------------------------------------------------ 독버섯 (Amanita)
def _cap_pts(R, H, n=10, flat=0.25):
    """갓 옆 단면 (가장자리 -> 꼭대기): (반지름, 높이)."""
    out = []
    for i in range(n + 1):
        t = i / n
        a = t * math.pi / 2
        r = R * math.cos(a)
        z = H * (math.sin(a) ** (1 - flat)) * (1 - 0.15 * (1 - t))
        out.append((r, z))
    return out


def mushroom(base, R, H, stemH, stemR, cap, stem, wart, tilt=0.0, nw=22, ring=True, seed=1, gill=None, B=False):
    bx, by, bz = base
    before = _snap()
    # 대: 아래 둥근 뿌리 (volva) -> 위로 가늘게, 턱받이 (ring)
    secs = []
    for i in range(10):
        t = i / 9
        r = stemR * (1.0 + 0.9 * math.exp(-((t - 0.04) / 0.11) ** 2)) * (1 - 0.18 * t)
        secs.append(((0, 0, t * stemH), r, r))
    loft(secs, stem, n=14, axis='Z', smooth=True, name='stem')
    if ring:
        loft([((0, 0, stemH * 0.80), stemR * 0.95, stemR * 0.95), ((0, 0, stemH * 0.74), stemR * 1.75, stemR * 1.75),
              ((0, 0, stemH * 0.70), stemR * 1.85, stemR * 1.85)], stem, n=16, axis='Z', smooth=True, name='annulus')
        if not B:
            for k in range(3):
                egg((0, 0, stemH * (0.04 + k * 0.05)), stemR * (2.0 - k * 0.15), stemR * (2.0 - k * 0.15), stemR * 0.25,
                    stem, rings=6, n=16, name='volva')
    # 갓 아래 주름 (짙은 원반) + 갓
    z0 = stemH * 0.97
    if gill:
        loft([((0, 0, z0 - 0.01), stemR * 1.1, stemR * 1.1), ((0, 0, z0 + H * 0.12), R * 0.97, R * 0.97)],
             gill, n=22, axis='Z', smooth=True, name='gill')
    prof = _cap_pts(R, H)
    secs = [((0, 0, z0 + z), max(r, 0.004), max(r, 0.004)) for r, z in prof]
    loft(secs, cap, n=24, axis='Z', smooth=True, name='cap')
    # 사마귀 (흰 껍질 조각): 갓 겉면 위 점들
    rnd = random.Random(seed)
    for k in range(nw):
        t = rnd.uniform(0.1, 0.93) if not B else rnd.uniform(0.3, 0.9)
        a = rnd.uniform(0, 2 * math.pi)
        i = int(t * (len(prof) - 1))
        r, z = prof[i]
        nr = math.cos(t * math.pi / 2); nz = math.sin(t * math.pi / 2)
        p = Vector((math.cos(a) * r, math.sin(a) * r, z0 + z)) + Vector((math.cos(a) * nr, math.sin(a) * nr, nz)) * 0.008
        sz = R * rnd.uniform(0.045, 0.075) * (1.8 if B else 1)
        ob = egg((0, 0, 0), sz, sz, sz * 0.45, wart, rings=5, n=8, name='wart')
        n = Vector((math.cos(a) * nr, math.sin(a) * nr, nz)).normalized()
        q = Vector((0, 0, 1)).rotation_difference(n)
        ob.data.transform(Matrix.Translation(p) @ q.to_matrix().to_4x4())
    place(before, M_of((bx, by, bz), 1.0, ry=tilt))


def section(base, R, H, stemH, stemR, skin, flesh, gillm):
    """세로로 자른 반쪽 (도판의 단면도): 카메라 쪽에 붙인 납작한 단면."""
    bx, by, bz = base
    z0 = stemH * 0.97
    prof = _cap_pts(R, H)
    out = [(r, z0 + z) for r, z in prof] + [(-r, z0 + z) for r, z in reversed(prof)]
    stem_l = [(-stemR * (1.0 + 0.9 * math.exp(-((t - 0.04) / 0.11) ** 2)) * (1 - 0.18 * t), t * stemH)
              for t in [i / 9 for i in range(10)]]
    # 겉 (붉은 껍질) = 갓 윤곽, 안 (흰 살) 은 조금 안쪽
    cap_poly = [(x + bx, z + bz) for x, z in out]
    prism(cap_poly, 0.01, skin, y=by, bevel=0.0, name='sec_skin')
    inner = [(x * 0.93 + bx, z0 + (z - z0) * 0.86 + bz + 0.01) for x, z in out]
    prism(inner, 0.01, flesh, y=by - 0.012, bevel=0.0, name='sec_flesh')
    gl = [(-R * 0.92 + bx, z0 + 0.02 + bz), (R * 0.92 + bx, z0 + 0.02 + bz), (stemR * 1.2 + bx, z0 + H * 0.2 + bz),
          (-stemR * 1.2 + bx, z0 + H * 0.2 + bz)]
    gl = [(-R * 0.9 + bx, z0 + 0.025 + bz), (-stemR * 1.1 + bx, z0 + 0.025 + bz), (-stemR * 1.1 + bx, z0 + H * 0.22 + bz)]
    prism(gl, 0.01, gillm, y=by - 0.02, bevel=0.0, name='sec_gill')
    gl2 = [(R * 0.9 + bx, z0 + 0.025 + bz), (stemR * 1.1 + bx, z0 + H * 0.22 + bz), (stemR * 1.1 + bx, z0 + 0.025 + bz)]
    prism(gl2, 0.01, gillm, y=by - 0.02, bevel=0.0, name='sec_gill')
    stem_poly = [(x + bx, z + bz) for x, z in stem_l] + [(-x + bx, z + bz) for x, z in reversed(stem_l)]
    prism(stem_poly, 0.01, flesh, y=by - 0.012, bevel=0.0, name='sec_stem')


def arm_f_flowers():
    caption('Amanita muscaria.', 'Pl. XXIII.', '1. 2. 3.')
    B = BOARD
    cap = mat('mu_cap', 'carmine', tone=0.62, soft=True, stip=0.7, axis=(1.0, 0.3, 0.5))
    stem = mat('mu_stem', 'bone', tone=0.9, soft=True, axis=(0, 0.2, 1.0), cross=1.0)
    wart = mat('mu_wart', 'bone', tone=1.0, rim=0.1, cross=1.0)
    gill = mat('mu_gill', 'gamboge', tone=0.7, axis=(1, 0, 0.0), cross=1.0)
    moss = mat('mu_moss', 'olive', tone=0.5, stip=0.8, soft=True)
    blade = mat('mu_blade', 'olive', tone=0.55, axis=(1, 0, 0.3))
    spore = mat('mu_spore', 'sepia', ink=0.9)
    mushroom((0.0, 0.0, 0.0), 0.62, 0.36, 1.05, 0.085, cap, stem, wart, tilt=-6, nw=26 if not B else 9, gill=gill, B=B)
    mushroom((-0.62, -0.05, 0.0), 0.26, 0.4, 0.42, 0.075, cap, stem, wart, tilt=12, nw=16 if not B else 6,
             ring=False, seed=4, B=B)
    if not B:
        mushroom((0.55, -0.12, 0.0), 0.16, 0.2, 0.3, 0.045, cap, stem, wart, tilt=-14, nw=8, ring=False, seed=7)
        # Fig. 3: 세로 단면 (오른쪽 떨어져)
        skin = mat('mu_skin', 'carmine', tone=0.55, axis=(1, 0, 0.2))
        flesh = mat('mu_flesh', 'bone', tone=1.0, cross=1.0, rim=0.0)
        gs = mat('mu_gs', 'gamboge', tone=0.55, axis=(1, 0, 0), cross=1.0, rim=0.0)
        section((1.45, -0.3, -0.05), 0.42, 0.26, 0.78, 0.06, skin, flesh, gs)
        # 포자: 주름 아래에서 오른쪽 위로 흩날림
        rnd = random.Random(3)
        for k in range(26):
            t = k / 26
            x = 0.35 + t * 0.95 + rnd.uniform(-0.12, 0.12)
            z = 0.9 + math.sin(t * 2.6) * 0.25 + t * 0.55 + rnd.uniform(-0.1, 0.1)
            r = rnd.uniform(0.008, 0.016)
            ob = egg((x, -0.5, z), r, r, r, spore, rings=4, n=6, name='spore')
            ob['noline'] = True
    # 이끼 흙덩이 + 풀잎
    egg((-0.1, 0.05, 0.0), 0.95 if not B else 0.82, 0.35, 0.1, moss, name='moss')
    rnd = random.Random(9)
    for k in range(9 if not B else 5):
        x = rnd.uniform(-0.95, 0.75) if not B else rnd.uniform(-0.8, 0.6)
        h = rnd.uniform(0.18, 0.32)
        lean = rnd.uniform(-0.12, 0.12)
        w = 0.025 if not B else 0.045
        slab([(x - w, 0.04), (x + w, 0.04), (x + lean + 0.004, h)], 0.01, blade, y=-0.3, name='blade')


# ------------------------------------------------------------------ 피라냐 (Serrasalmus)
def piranha(B=BOARD):
    # 몸 옆 (XZ): 등 짙은 올리브 · 옆 은회 (slate) · 배 · 목 붉은 녹 (rust)
    body = mat('pi_body', 'slate', tone=0.8, soft=True, axis=(0.12, 0.1, 1.0), stip=0.3,
               scales=None if B else 0.062, split=(('rust', (0.3, 0, -1.0), 0.13), ('olive', (-0.1, 0, 1.0), 0.25)))
    fin = mat('pi_fin', 'umber', tone=0.82, axis=(1.0, 0, 0.35), cross=1.0, flat=0.5, rim=0.0)
    finr = mat('pi_finr', 'rust', tone=0.8, axis=(1.0, 0, 0.15), cross=1.0, flat=0.5, rim=0.0)
    tail = mat('pi_tail', 'umber', tone=0.78, axis=(0.0, 0, 1.0), cross=1.0, flat=0.5, rim=0.0)
    jaw = mat('pi_jaw', 'rust', tone=0.6, soft=True)
    tooth = mat('pi_tooth', 'bone', tone=1.0, rim=0.0, cross=1.0)
    eyeb = mat('pi_eyeb', 'carmine', tone=0.6)
    pupil = mat('pi_pupil', 'umber', ink=1.0)
    gillm = mat('pi_gill', 'umber', tone=0.3)
    mouth = mat('pi_mouth', 'umber', ink=0.85)
    # 몸통: X 를 따라 단면 (x, 두께 반, 높이 반, 가운데 z)
    S = [(0.66, 0.03, 0.06, -0.02), (0.6, 0.06, 0.16, 0.0), (0.48, 0.1, 0.28, 0.02), (0.3, 0.13, 0.38, 0.02),
         (0.1, 0.14, 0.42, 0.0), (-0.12, 0.13, 0.4, -0.01), (-0.34, 0.1, 0.3, -0.01), (-0.52, 0.06, 0.17, 0.0),
         (-0.64, 0.04, 0.09, 0.0), (-0.7, 0.035, 0.08, 0.0)]
    loft([((x, 0, zc), t, h) for x, t, h, zc in S], body, n=16, axis='X', smooth=True, name='body')
    # 아래턱 (앞으로 튀어나옴) + 이빨
    loft([((0.42, 0, -0.12), 0.07, 0.07), ((0.58, 0, -0.1), 0.05, 0.055), ((0.7, 0, -0.06), 0.03, 0.035)],
         jaw, n=12, axis='X', smooth=True, name='jaw')
    prism([(0.44, -0.05), (0.69, -0.03), (0.66, -0.07), (0.46, -0.08)], 0.02, mouth, y=-0.06, bevel=0.0, name='mouth')
    nt = 6 if not B else 4
    tw = 0.032 if not B else 0.05
    for k in range(nt):
        x = 0.47 + k * (0.21 / (nt - 1))
        prism([(x - tw / 2, -0.045), (x + tw / 2, -0.045), (x + 0.004, -0.045 + tw * 1.3)], 0.02, tooth,
              y=-0.075, bevel=0.0, name='tooth_lo')
        prism([(x - tw / 2 + 0.01, -0.03), (x + tw / 2 + 0.01, -0.03), (x + 0.012, -0.03 - tw * 1.15)], 0.02, tooth,
              y=-0.075, bevel=0.0, name='tooth_up')
    # 눈 (붉은 홍채 + 검은 눈동자) · 아가미 덮개 활
    egg((0.43, -0.11, 0.12), 0.06, 0.03, 0.06, eyeb, rings=8, n=14, name='eye')
    egg((0.435, -0.135, 0.12), 0.032, 0.02, 0.032, pupil, rings=6, n=12, name='pupil')
    if not B:
        arc = []
        for i in range(9):
            a = math.radians(-70 + i * 17.5)
            arc.append((0.3 + math.cos(a) * 0.16 - 0.16, -0.12 - 0.02 * math.cos(a), 0.0 + math.sin(a) * 0.26))
        tube(arc, 0.008, gillm, n=6, name='opercle')
    # 지느러미: 등 · 기름 · 뒷 · 가슴 · 배 · 꼬리 (갈라진 꼬리)
    prism([(0.05, 0.38), (-0.06, 0.62), (-0.14, 0.6), (-0.28, 0.3)], 0.015, fin, y=0.0, bevel=0.0, name='dorsal')
    prism([(-0.42, 0.22), (-0.47, 0.32), (-0.53, 0.31), (-0.54, 0.15)], 0.015, fin, y=0.0, bevel=0.0, name='adipose')
    prism([(-0.02, -0.36), (-0.1, -0.5), (-0.2, -0.47), (-0.34, -0.36), (-0.5, -0.24), (-0.54, -0.13), (-0.4, -0.25)],
          0.015, finr, y=0.0, bevel=0.0, name='anal')
    prism([(0.3, -0.05), (0.18, -0.12), (0.1, -0.2), (0.22, -0.12)], 0.012, finr, y=-0.14, bevel=0.0, name='pect')
    prism([(0.08, -0.36), (-0.02, -0.5), (-0.08, -0.46), (-0.02, -0.36)], 0.012, finr, y=-0.08, bevel=0.0,
          name='pelvic')
    prism([(-0.66, 0.06), (-0.88, 0.36), (-1.02, 0.42), (-0.94, 0.14), (-0.88, 0.0), (-0.94, -0.14), (-1.02, -0.42),
           (-0.88, -0.36), (-0.66, -0.06)], 0.015, tail, y=0.0, bevel=0.0, name='caudal')
    if not B:
        # 옆구리 잔 점 (은빛 바탕의 검은 반점)
        spot = mat('pi_spot', 'umber', tone=0.3, rim=0.0)
        rnd = random.Random(5)
        for k in range(16):
            x = rnd.uniform(-0.45, 0.25); z = rnd.uniform(-0.05, 0.22) - x * 0.05
            r = rnd.uniform(0.014, 0.022)
            ob = egg((x, -0.155 + abs(x) * 0.12, z), r, 0.01, r * 1.1, spot, rings=5, n=8, name='spot')
            ob['noline'] = True
        # 지느러미 살 (가는 줄)
        rays = mat('pi_ray', 'umber', tone=0.35)
        for k in range(7):
            t = k / 6
            a = (-0.66, 0.0)
            b = (-0.95 + 0.02 * abs(t - 0.5), -0.38 + 0.76 * t)
            tube([(a[0], -0.01, a[1] * 0.5), (b[0], -0.01, b[1])], 0.004, rays, n=4, name='ray')
        for k in range(6):
            t = k / 5
            tube([(0.02 - t * 0.28, -0.01, 0.36 - t * 0.04), (-0.06 - t * 0.2, -0.01, 0.6 - t * 0.28)], 0.0035, rays,
                 n=4, name='ray')


def arm_sw_piranha():
    caption('Serrasalmus piraya.', 'Pl. XXXI.', '1. 2.')
    piranha()
    if not BOARD:
        b = _snap(); piranha(); place(b, M_of((-0.12, 0.0, -1.0), 0.55, ry=4), local=True)


WEAPONS = {
    'arm_sw_spiders': (arm_sw_spiders, (0, 0), NAVY),
    'arm_sw_mosquito': (arm_sw_mosquito, (0, 0), NAVY),
    'arm_f_flowers': (arm_f_flowers, (7, 0), NAVY),
    'arm_sw_piranha': (arm_sw_piranha, (0, 0), NAVY),
}


# ================================================================== 13차 (25종 옮김): 말벌 · 하이에나 · 벌레잡이통풀 ·
# 두꺼비 · 고깔해파리 · 등에 · 개미 · 폭탄먼지벌레 · 메뚜기. 떼 무기는 카드에서 표본을 작게 여럿 (유저: 떼 벌레가 너무 큼).
def wing2d(root, ang, L, W, m, sx=1, y=0.06, veins=(), vm=None, skew=0.55):
    """XZ 평면 날개 (뿌리 root, 머리 = 0°, 뒤로 갈수록 큰 각)."""
    root = Vector(root)
    a = math.radians(ang)
    d = Vector((sx * math.sin(a), 0.0, math.cos(a)))
    nrm = Vector((-d.z, 0.0, d.x)) * sx

    def wv(t):
        return W * (math.sin(math.pi * min(1, t * 1.04)) ** 0.55) * (0.4 + 0.6 * t ** 0.35)
    N = 12
    prof = [root + d * (L * i / N) + nrm * wv(i / N) * skew for i in range(N + 1)]
    prof += [root + d * (L * i / N) - nrm * wv(i / N) * (1 - skew) for i in range(N, -1, -1)]
    prism([(p.x, p.z) for p in prof], 0.01, m, y=y, bevel=0.0, name='wing')
    if vm is not None and not BOARD:
        for f in veins:
            pts = [(p.x, y - 0.015, p.z) for p in
                   (root + d * (L * t * 0.94) + nrm * wv(t) * f * (skew if f > 0 else 1 - skew)
                    for t in [i / 10 for i in range(1, 10)])]
            ob = tube(pts, 0.0032, vm, n=4, name='vein')
            ob['noline'] = True


def legs_top(C, LEGS, th, mats, r0=0.1, ys=(-0.02, -0.16, -0.12, -0.02, 0.03), k=5, cuts=(0.32, 0.4, 0.66, 0.74)):
    """위에서 본 다리 쌍 (거미 · 모기와 같은 꼴): LEGS = (방향°, 길이, 굽는 쪽)."""
    for sx in (-1, 1):
        for ang, Lg, bend in LEGS:
            ctrl = []
            for (t, da), y in zip(((0.0, 0), (0.33, 0), (0.6, 10), (0.85, 18), (1.0, 24)), ys):
                p = polar(C, ang + bend * da, r0 + Lg * t, y)
                ctrl.append((sx * p[0], p[1], p[2]))
            pts = spline(ctrl, k)
            n = len(pts)
            radii = [th * (1.0 - 0.6 * i / (n - 1)) for i in range(n)]
            seg_tube(pts, radii, mats, [int(n * c) for c in cuts], name='leg')


def on_surf(c, rx, ry, rz, x, z):
    """타원체 c 의 카메라 쪽 겉 (x, z 에서의 y)."""
    u = 1 - ((x - c[0]) / rx) ** 2 - ((z - c[2]) / rz) ** 2
    return c[1] - ry * math.sqrt(max(u, 0.0))


def group(fn, figs):
    """카드 컷 떼: 같은 표본을 작게 여럿 (위치 · 크기 · 돌림)."""
    for loc, s, ry, rx in figs:
        b = _snap(); fn(); place(b, M_of(loc, s, ry=ry, rx=rx))


# ------------------------------------------------------------------ 말벌 (Vespa crabro)
def wasp(B=BOARD):
    yel = mat('wa_yel', 'gamboge', tone=0.82, soft=True, axis=(0.2, 0.1, 1.0))
    blk = mat('wa_blk', 'umber', tone=0.32, soft=True, axis=(0.2, 0.1, 1.0))
    rus = mat('wa_rus', 'rust', tone=0.52, soft=True, stip=0.5, axis=(1, 0.2, 0.4))
    eye = mat('wa_eye', 'umber', tone=0.22, soft=True)
    wing = mat('wa_wing', 'ochre', tone=1.0, flat=0.9, rim=0.0, axis=(0.2, 0.1, 1.0), cross=1.0)
    vein = mat('wa_vein', 'sepia', ink=0.8)
    legr = mat('wa_legr', 'rust', tone=0.6)
    legd = mat('wa_legd', 'umber', tone=0.35)
    for sx in (-1, 1):
        wing2d((sx * 0.08, 0.07, 0.2), 108, 0.95 if not B else 0.8, 0.2 if not B else 0.26, wing, sx, y=0.08,
               veins=(-0.3, 0.25), vm=vein)
        wing2d((sx * 0.07, 0.09, 0.12), 128, 0.62 if not B else 0.5, 0.16 if not B else 0.2, wing, sx, y=0.1,
               veins=(0.0,), vm=vein)
    egg((0, 0, 0.17), 0.14, 0.12, 0.17, rus, name='thorax')
    egg((0, -0.02, 0.4), 0.14, 0.1, 0.09, yel, name='head')
    for sx in (-1, 1):
        egg((sx * 0.1, -0.05, 0.41), 0.045, 0.05, 0.08, eye, rings=8, n=12, name='eye')
        tube(spline([(sx * 0.04, -0.07, 0.47), (sx * 0.07, -0.08, 0.6), (sx * 0.17, -0.06, 0.7),
                     (sx * 0.24, -0.05, 0.78)], 4), 0.012 * (1.8 if B else 1), legd, n=6, name='ant')
    egg((0, 0, -0.02), 0.045, 0.045, 0.05, blk, name='petiole')
    ns = 6 if not B else 4
    for i in range(ns):
        t = i / (ns - 1)
        z = -0.12 - 0.62 * t
        rr = 0.2 * math.sin(math.pi * (0.22 + 0.7 * t)) + 0.03
        egg((0, 0.0, z), rr, rr * 0.75, 0.1 if not B else 0.13, yel, name='gas')
        egg((0, -0.006, z + 0.065), rr * 0.98, rr * 0.75, 0.04, blk, rings=6, name='band')
    tube([(0, 0, -0.82), (0, -0.01, -0.9)], [0.015, 0.003], blk, n=6, name='sting')
    legs_top((0, 0, 0.17), ((40, 0.55, -1), (95, 0.55, 1), (140, 0.7, 1)), 0.02 * (2.0 if B else 1), [legd, legr])


def arm_bees():
    caption('Vespa crabro.', 'Pl. XVII.', '1. 2. 3. 4. 5.')
    if BOARD:
        wasp()
    else:
        group(wasp, (((0.0, 0.0, 0.2), 0.62, 0, 0), ((-1.2, 0.0, 0.85), 0.42, -30, 0), ((1.2, 0.0, 0.9), 0.42, 25, 0),
                     ((-1.15, 0.0, -0.75), 0.42, -150, 0), ((1.2, 0.0, -0.7), 0.42, 160, 0)))
# (하이에나 · 폭약 하이에나는 아래 15차 해부 다시 그림으로 옮김)


# ------------------------------------------------------------------ 벌레잡이통풀 (Nepenthes) — 독 함정
def pitcher(base, s, m_low, m_up, rim, lid, tilt=0.0):
    before = _snap()
    R = [(0.0, 0.06), (0.1, 0.17), (0.3, 0.24), (0.5, 0.22), (0.62, 0.16), (0.8, 0.17), (0.95, 0.2), (1.0, 0.205)]
    loft([((0, 0, z), r, r * 0.92) for z, r in R], m_low, n=20, axis='Z', smooth=True, name='pitcher')
    loft([((0, 0, 0.97), 0.21, 0.19), ((0, -0.01, 1.03), 0.25, 0.23), ((0, -0.02, 1.07), 0.22, 0.2),
          ((0, 0, 1.05), 0.18, 0.16)], rim, n=22, axis='Z', smooth=True, name='peristome')
    # 뚜껑 (뒤로 젖혀 섬)
    lid_o = egg((0, 0, 0), 0.22, 0.03, 0.17, lid, rings=8, n=16, name='lid')
    lid_o.data.transform(Matrix.Translation(Vector((0, 0.2, 1.17))) @ Matrix.Rotation(math.radians(-30), 4, 'X'))
    tube([(0, 0.2, 1.02), (0, 0.22, 1.08)], 0.05, m_up, n=8, name='lid_neck')
    # 앞 날개 두 줄 (가는 술)
    for sx in (-1, 1):
        pts = [(sx * 0.05, -0.2 - 0.03 * math.sin(math.pi * t), 0.15 + 0.75 * t) for t in [i / 8 for i in range(9)]]
        tube(pts, 0.012, m_up, n=5, name='frill')
    place(before, M_of(base, s, ry=tilt))


def arm_tr_poison():
    caption('Nepenthes rafflesiana.', 'Pl. LIX.', '1. 2.')
    B = BOARD
    low = mat('ne_low', 'olive', tone=0.66, soft=True, stip=0.7, axis=(0.0, 0.25, 1.0),
              split=(('rust', (0, 0, 1), 0.62),))
    up = mat('ne_up', 'rust', tone=0.5, soft=True)
    rim = mat('ne_rim', 'carmine', tone=0.5, soft=True, axis=(1, 0.0, 0.0), cross=1.0)
    lid = mat('ne_lid', 'olive', tone=0.6, soft=True, axis=(1, 0, 0.3), split=(('rust', (0, -0.3, 1), 1.3),))
    leafm = mat('ne_leaf', 'olive', tone=0.55, axis=(1, 0, 0.5))
    tend = mat('ne_tend', 'olive', tone=0.45)
    pitcher((0.0, 0.0, 0.0), 1.0, low, up, rim, lid)
    # 덩굴손: 통 밑에서 잎 끝으로
    tube(spline([(0.0, 0.0, 0.02), (-0.08, 0.0, -0.22), (-0.32, 0.0, -0.32), (-0.55, 0.0, -0.2)], 5),
         0.022 if not B else 0.04, tend, n=6, name='tendril')
    if not B:
        leaf = [(-0.55, -0.2)]
        for i in range(1, 12):
            t = i / 11
            leaf.append((-0.55 - 0.85 * t, -0.2 - 0.1 * math.sin(math.pi * t) + 0.18 * math.sin(math.pi * t) ** 0.7))
        for i in range(10, 0, -1):
            t = i / 11
            leaf.append((-0.55 - 0.85 * t, -0.2 - 0.1 * math.sin(math.pi * t) - 0.12 * math.sin(math.pi * t) ** 0.7))
        slab(leaf, 0.03, leafm, y=0.05, name='leaf')
        pitcher((1.0, 0.1, -0.1), 0.5, low, up, rim, lid, tilt=-10)
        tube(spline([(1.0, 0.1, -0.08), (0.9, 0.1, -0.32), (0.6, 0.1, -0.36)], 5), 0.016, tend, n=6, name='tendril')


# ------------------------------------------------------------------ 두꺼비 (Bufo vulgaris) — 독늪
def toad(B=BOARD):
    skin = mat('to_skin', 'olive', tone=0.5, soft=True, stip=0.8, axis=(0.3, 0.2, 1.0),
               split=(('ochre', (0, 0, -1), -0.2),))
    dark = mat('to_dark', 'umber', tone=0.38, soft=True, stip=0.6)
    wart = mat('to_wart', 'sepia', tone=0.42, soft=True)
    iris = mat('to_iris', 'gamboge', tone=0.75, cross=1.0)
    pup = mat('to_pup', 'umber', ink=1.0)
    C = (0.0, 0.0, 0.34)
    egg(C, 0.55, 0.38, 0.3, skin, name='body')
    egg((0.48, -0.02, 0.42), 0.3, 0.3, 0.2, skin, name='head')
    egg((0.25, -0.2, 0.6), 0.17, 0.08, 0.07, dark, name='parotoid')
    egg((0.55, -0.14, 0.58), 0.09, 0.09, 0.08, dark, name='eyelid')
    egg((0.58, -0.22, 0.56), 0.055, 0.03, 0.045, iris, rings=8, n=12, name='iris')
    egg((0.6, -0.25, 0.56), 0.035, 0.01, 0.012, pup, rings=6, n=10, name='pupil')
    ob = tube(spline([(0.78, -0.16, 0.38), (0.6, -0.26, 0.4), (0.38, -0.3, 0.44)], 4), 0.01, pup, n=5, name='mouth')
    ob['noline'] = True
    # 앞다리 (팔꿈치 굽혀 버팀)
    for dy, mm in ((0.18, dark), (-0.27, skin)):
        p = spline([(0.4, dy, 0.32), (0.45, dy - 0.03, 0.14), (0.58, dy - 0.04, 0.03)], 4)
        tube(p, [0.08 - 0.004 * i for i in range(len(p))], mm, name='arm')
        for a in (-30, 0, 30):
            tube([(0.58, dy - 0.04, 0.03), (0.58 + 0.12 * math.cos(math.radians(a)),
                                             dy - 0.04 + 0.08 * math.sin(math.radians(a)), 0.01)], 0.022, mm, n=5,
                 name='toe')
    # 뒷다리 (접은 넓적다리 + 긴 발)
    egg((-0.28, -0.3, 0.24), 0.3, 0.1, 0.16, skin, name='thigh')
    egg((-0.08, -0.34, 0.1), 0.24, 0.08, 0.08, skin, name='shin')
    egg((0.1, -0.33, 0.02), 0.2, 0.06, 0.03, dark, name='foot')
    # 사마귀 (가까운 겉)
    rnd = random.Random(12)
    nw = 30 if not B else 12
    for k in range(nw):
        x = rnd.uniform(-0.42, 0.3)
        z = rnd.uniform(0.24, 0.58)
        y = on_surf(C, 0.55, 0.38, 0.3, x, z)
        if y > -0.05:
            continue
        r = rnd.uniform(0.022, 0.04) * (1.5 if B else 1)
        egg((x, y + 0.01, z), r, r * 0.7, r, wart, rings=5, n=8, name='wart')


def arm_f_swamp():
    caption('Bufo vulgaris.', 'Pl. XXXVII.', '1. 2. 3.')
    B = BOARD
    toad()
    mud = mat('sw_mud', 'umber', tone=0.5, stip=0.8, soft=True)
    egg((-0.05, 0.05, -0.01), 0.95 if not B else 0.8, 0.4, 0.07, mud, name='mud')
    if not B:
        water = mat('sw_water', 'verdigris', tone=0.85, flat=0.6, rim=0.0, axis=(0, 0, 1.0), cross=1.0)
        reed = mat('sw_reed', 'olive', tone=0.55, axis=(1, 0, 0.2))
        prism([(-1.5, -0.04), (1.5, -0.04), (1.45, -0.12), (-1.45, -0.12)], 0.02, water, y=-0.45, bevel=0.0,
              name='water')
        for x, h, ln in ((-0.85, 1.15, -0.1), (-0.7, 0.9, 0.08), (0.95, 1.0, 0.1), (0.8, 0.75, -0.06)):
            slab([(x - 0.025, 0.0), (x + 0.025, 0.0), (x + ln + 0.003, h)], 0.01, reed, y=0.2, name='reed')
        # 그림 2 · 3: 올챙이 · 알 끈
        tad = mat('sw_tad', 'umber', tone=0.3, soft=True)
        for k, (x, z, a) in enumerate(((1.15, 0.55, 20), (1.35, 0.3, -15), (1.05, 0.15, 10))):
            egg((x, -0.3, z), 0.06, 0.04, 0.045, tad, name='tad')
            tube(spline([(x - 0.05, -0.3, z), (x - 0.13, -0.3, z + 0.03 * math.sin(a)), (x - 0.22, -0.3, z - 0.02)], 4),
                 [0.03, 0.025, 0.02, 0.015, 0.01, 0.007, 0.005, 0.004, 0.003], tad, n=6, name='tail')
        beads = mat('sw_bead', 'bone', tone=0.95, cross=1.0)
        for i in range(14):
            t = i / 13
            egg((-1.4 + t * 0.55, -0.3, 0.15 + 0.12 * math.sin(t * 5)), 0.028, 0.02, 0.028, beads, rings=5, n=8,
                name='spawn')


# ------------------------------------------------------------------ 고깔해파리 (Physalia) — 산성 웅덩이
def arm_f_acid():
    caption('Physalia physalis.', 'Pl. LXIV.', '1.')
    B = BOARD
    flo = mat('ph_float', 'violet', tone=0.85, soft=True, flat=0.35, axis=(1.0, 0.1, 0.2), cross=0.9)
    sail = mat('ph_sail', 'rose', tone=0.75, axis=(1.0, 0.0, 0.6), cross=1.0, flat=0.4)
    ten = mat('ph_ten', 'slate', tone=0.55)
    pol = mat('ph_pol', 'violet', tone=0.6, soft=True)
    bead = mat('ph_bead', 'umber', tone=0.35)
    S = [(-0.62, 0.05, 0.06), (-0.5, 0.13, 0.14), (-0.2, 0.18, 0.2), (0.15, 0.2, 0.24), (0.42, 0.18, 0.24),
         (0.58, 0.12, 0.17), (0.66, 0.05, 0.08)]
    loft([((x, 0, 0.9 + 0.08 * math.sin(x * 2.4)), ry, rz) for x, ry, rz in S], flo, n=16, axis='X', smooth=True,
         name='float')
    crest = [(-0.45, 1.0)]
    for i in range(9):
        t = i / 8
        crest.append((-0.45 + 0.95 * t, 1.12 + 0.16 * math.sin(math.pi * t) + (0.05 if i % 2 else 0.0)))
    crest += [(0.5, 1.02)]
    prism(crest, 0.02, sail, y=0.0, bevel=0.0, name='sail')
    if not B:
        for k in range(5):
            x = -0.45 + 0.95 * (k + 0.5) / 5
            ob = tube([(x, -0.015, 1.03), (x + 0.05, -0.015, 1.18 + 0.1 * math.sin(math.pi * (k + 0.5) / 5))], 0.004,
                      ten, n=4, name='rib')
            ob['noline'] = True
    rnd = random.Random(7)
    nt = 13 if not B else 5
    for k in range(nt):
        x0 = -0.32 + 0.7 * (k + 0.5) / nt
        L = rnd.uniform(1.3, 2.0) if not B else (0.85 + 0.15 * (k % 2))
        ph = rnd.uniform(0, 6)
        T = [i / 11 for i in range(12)]
        pts = [(x0 + 0.08 * math.sin(ph + t * 7) * t + (-0.15 * t if not B else 0.0), 0.03 * (k % 3 - 1), 0.74 - L * t)
               for t in T]
        tube(pts, [0.04 * (1 - t * 0.6) if B else 0.012 * (1 - t * 0.5) for t in T], ten, n=6, name='tent')
        if not B:
            for i in range(2, 12, 2):
                p = pts[i]
                egg((p[0], p[1] - 0.01, p[2]), 0.02, 0.02, 0.02, bead, rings=4, n=6, name='bead')
    # 먹이 촉수 (짧은 덩이)
    for k in range(6 if not B else 3):
        x = -0.25 + 0.55 * k / (5 if not B else 2)
        loft([((x, -0.02, 0.76), 0.035, 0.035), ((x + 0.02, -0.02, 0.62), 0.045, 0.045), ((x, -0.02, 0.5), 0.02, 0.02)],
             pol, n=10, axis='Z', smooth=True, name='polyp')


# ------------------------------------------------------------------ 등에 (Tabanus bovinus) — 쇠파리
def horsefly(B=BOARD):
    th = mat('tb_th', 'slate', tone=0.5, soft=True, stip=0.5, axis=(1, 0.2, 0.3))
    ab = mat('tb_ab', 'ochre', tone=0.5, soft=True, axis=(1, 0.1, 0.2))
    tri = mat('tb_tri', 'bone', tone=0.9, soft=True)
    eye = mat('tb_eye', 'verdigris', tone=0.6, soft=True, stip=0.7)
    head = mat('tb_head', 'sepia', tone=0.5, soft=True)
    wing = mat('tb_wing', 'sepia', tone=1.0, flat=0.85, rim=0.0, axis=(0.2, 0.1, 1.0), cross=1.0)
    vein = mat('tb_vein', 'umber', ink=0.75)
    legd = mat('tb_legd', 'umber', tone=0.35)
    legl = mat('tb_legl', 'ochre', tone=0.6)
    for sx in (-1, 1):
        wing2d((sx * 0.1, 0.07, 0.2), 122, 0.82 if not B else 0.72, 0.26 if not B else 0.3, wing, sx, y=0.08,
               veins=(-0.35, 0.1, 0.45), vm=vein, skew=0.6)
    egg((0, 0, 0.2), 0.17, 0.14, 0.18, th, name='thorax')
    if not B:
        for x in (-0.07, 0.0, 0.07):
            ob = egg((x, -0.135, 0.2), 0.012, 0.01, 0.14, mat('tb_str', 'umber', tone=0.3), rings=6, n=6, name='str')
            ob['noline'] = True
    egg((0, -0.02, 0.43), 0.2, 0.12, 0.1, head, name='head')
    for sx in (-1, 1):
        egg((sx * 0.095, -0.06, 0.45), 0.105, 0.08, 0.1, eye, rings=10, n=14, name='eye')
        tube([(sx * 0.02, -0.1, 0.52), (sx * 0.05, -0.1, 0.62), (sx * 0.07, -0.08, 0.68)],
             [0.015 * (1.8 if B else 1), 0.01 * (1.8 if B else 1), 0.006], legd, n=5, name='ant')
    egg((0, 0, -0.28), 0.24, 0.11, 0.38, ab, name='abd')
    if not B:
        for i in range(4):
            z = -0.05 - i * 0.15
            ob = egg((0, -0.1, z), 0.035, 0.01, 0.04, tri, rings=5, n=6, k=0.5, name='tri')
            ob['noline'] = True
            ob = tube([(-0.21 + 0.03 * i, -0.06, z - 0.07), (0.21 - 0.03 * i, -0.06, z - 0.07)], 0.004,
                      mat('tb_seg', 'umber', tone=0.3), n=4, name='seg')
            ob['noline'] = True
    legs_top((0, 0, 0.2), ((38, 0.5, -1), (95, 0.48, 1), (145, 0.6, 1)), 0.022 * (2.0 if B else 1), [legd, legl])


def arm_sw_flies():
    caption('Tabanus bovinus.', 'Pl. IX.', '1. 2. 3. 4.')
    if BOARD:
        horsefly()
    else:
        group(horsefly, (((-0.62, 0.0, 0.55), 0.55, -20, 0), ((0.68, 0.0, 0.7), 0.5, 18, 0),
                         ((-0.55, 0.0, -0.75), 0.5, -165, 0), ((0.7, 0.0, -0.6), 0.55, 150, 0)))


# ------------------------------------------------------------------ 붉은 숲개미 (Formica rufa) — 옆모습
def ant(B=BOARD):
    red = mat('an_red', 'rust', tone=0.55, soft=True, stip=0.5, axis=(0.3, 0.2, 1.0))
    blk = mat('an_blk', 'umber', tone=0.3, soft=True, axis=(0.2, 0.1, 1.0))
    eye = mat('an_eye', 'umber', ink=1.0)
    legm = mat('an_leg', 'rust', tone=0.45)
    legf = mat('an_legf', 'umber', tone=0.3)
    egg((-0.55, 0.0, 0.34), 0.32, 0.22, 0.25, blk, name='gaster')
    if not B:
        for i in range(3):
            x = -0.36 - i * 0.14
            ob = tube([(x, -0.05, 0.12 + 0.02 * i), (x - 0.03, -0.2, 0.34), (x, -0.05, 0.56 - 0.02 * i)], 0.006,
                      mat('an_seg', 'sepia', tone=0.6), n=4, name='seg')
            ob['noline'] = True
    prism([(-0.27, 0.24), (-0.2, 0.46), (-0.14, 0.44), (-0.16, 0.24)], 0.09, red, y=0.0, bevel=0.01, name='node')
    loft([((-0.18, 0, 0.3), 0.06, 0.06), ((-0.05, 0, 0.38), 0.1, 0.1), ((0.1, 0, 0.44), 0.11, 0.13),
          ((0.24, 0, 0.47), 0.09, 0.1), ((0.32, 0, 0.45), 0.06, 0.06)], red, n=14, axis='X', smooth=True,
         name='thorax')
    egg((0.48, 0.0, 0.5), 0.15, 0.12, 0.14, red, name='head')
    egg((0.53, -0.1, 0.55), 0.035, 0.02, 0.028, eye, rings=6, n=8, name='eye')
    for dy in (-0.05, 0.05):
        tube([(0.6, dy, 0.42), (0.7, dy, 0.38), (0.74, dy, 0.33)], [0.03, 0.02, 0.008], blk, n=5, name='mandible')
    # 팔꿈치 더듬이: 위로 곧은 자루 -> 앞으로 꺾임
    for dy, mm in ((0.05, legf), (-0.06, legm)):
        tube([(0.56, dy, 0.6), (0.62, dy, 0.82), (0.74, dy, 0.86), (0.88, dy, 0.8)],
             [0.018 * (1.6 if B else 1)] * 3 + [0.01], mm, n=5, name='antenna')
    # 다리 셋 쌍 (먼 쪽 짙게)
    for dy, mm, off in ((0.1, legf, 0.04), (-0.11, legm, 0.0)):
        for x0, kx, fx in ((0.25, 0.42, 0.55), (0.1, 0.05, 0.0), (-0.05, -0.32, -0.55)):
            x0 += off; kx += off; fx += off
            pts = spline([(x0, dy, 0.38), (kx, dy, 0.5 if x0 > 0.0 else 0.42), (fx, dy, 0.02)], 4)
            tube(pts, [0.03 * (1.6 if B else 1) * (1 - 0.5 * i / (len(pts) - 1)) for i in range(len(pts))], mm, n=6,
                 name='leg')


def arm_sw_ants():
    caption('Formica rufa.', 'Pl. V.', '1-6.')
    if BOARD:
        ant()
    else:
        group(ant, (((-0.15, 0.0, 0.35), 0.58, 0, 0), ((1.05, 0.0, 0.62), 0.42, 8, 0), ((-1.25, 0.0, 0.62), 0.42, -6, 0),
                    ((-0.95, 0.0, -0.55), 0.42, 10, 0), ((0.45, 0.0, -0.45), 0.42, -8, 0),
                    ((1.4, 0.0, -0.25), 0.36, 14, 0)))


# ------------------------------------------------------------------ 폭탄먼지벌레 (Brachinus crepitans) — 위에서
def bombardier(B=BOARD):
    ely = mat('bo_ely', 'verdigris', tone=0.45, soft=True, axis=(1.0, 0.0, 0.0), cross=0.7, stip=0.3)
    rus = mat('bo_rus', 'rust', tone=0.6, soft=True, stip=0.4, axis=(1, 0.2, 0.3))
    eye = mat('bo_eye', 'umber', ink=1.0)
    legm = mat('bo_leg', 'rust', tone=0.62)
    legd = mat('bo_legd', 'rust', tone=0.42)
    egg((0, 0, -0.12), 0.27, 0.15, 0.44, ely, name='elytra')
    ob = tube([(0, -0.155, 0.3), (0, -0.17, -0.1), (0, -0.12, -0.52)], 0.006, mat('bo_sut', 'umber', tone=0.3), n=4,
              name='suture')
    ob['noline'] = True
    egg((0, -0.02, 0.38), 0.15, 0.1, 0.11, rus, name='pronotum')
    egg((0, -0.02, 0.56), 0.11, 0.09, 0.1, rus, name='head')
    for sx in (-1, 1):
        egg((sx * 0.09, -0.05, 0.6), 0.035, 0.03, 0.035, eye, rings=6, n=8, name='eye')
        tube([(sx * 0.03, -0.08, 0.66), (sx * 0.06, -0.08, 0.72), (sx * 0.04, -0.06, 0.76)], [0.02, 0.012, 0.006],
             legd, n=5, name='mandible')
        tube(spline([(sx * 0.06, -0.06, 0.64), (sx * 0.16, -0.06, 0.82), (sx * 0.3, -0.05, 0.96),
                     (sx * 0.38, -0.04, 1.08)], 4), 0.014 * (1.8 if B else 1), legm, n=5, name='ant')
    legs_top((0, 0, 0.3), ((40, 0.5, -1), (100, 0.5, 1), (145, 0.62, 1)), 0.022 * (2.0 if B else 1), [legd, legm],
             r0=0.12)


def arm_sw_ladybug():
    caption('Brachinus crepitans.', 'Pl. XXVI.', '1. 2.')
    if BOARD:
        bombardier()
    else:
        group(bombardier, (((-0.55, 0.0, 0.3), 0.68, -12, 0), ((0.72, 0.0, -0.3), 0.55, 20, 0)))
        # 그림 1 꽁무니에서 뿜는 김 (점각 구름)
        puff = mat('bo_puff', 'bone', tone=0.9, stip=0.9, soft=True, cross=1.0)
        dot = mat('bo_dot', 'sepia', ink=0.85)
        bx, bz = -0.55 + 0.4 * math.sin(math.radians(12)) * 0.68 * 1.4, 0.3 - 0.56 * 0.68 - 0.08
        for dx, dz, r in ((0.0, -0.06, 0.07), (0.05, -0.18, 0.1), (-0.02, -0.33, 0.12), (0.14, -0.34, 0.08)):
            egg((bx + dx, -0.25, bz + dz), r, r * 0.6, r, puff, name='puff')
        rnd = random.Random(2)
        for k in range(24):
            ob = egg((bx + rnd.uniform(-0.15, 0.25), -0.4, bz + rnd.uniform(-0.5, 0.0)), 0.009, 0.009, 0.009, dot,
                     rings=4, n=6, name='mist')
            ob['noline'] = True


# ------------------------------------------------------------------ 사막메뚜기 (Schistocerca gregaria) — 옆모습
def locust(B=BOARD):
    body = mat('lo_body', 'olive', tone=0.6, soft=True, stip=0.4, axis=(1.0, 0.1, 0.2))
    pron = mat('lo_pron', 'olive', tone=0.5, soft=True, stip=0.6)
    head = mat('lo_head', 'ochre', tone=0.62, soft=True)
    wing = mat('lo_wing', 'ochre', tone=0.75, flat=0.5, rim=0.0, axis=(1.0, 0.0, 0.5), cross=1.0)
    spot = mat('lo_spot', 'umber', tone=0.3)
    fem = mat('lo_fem', 'ochre', tone=0.58, soft=True, axis=(0.3, 0.0, 1.0))
    tib = mat('lo_tib', 'rose', tone=0.55)
    legm = mat('lo_leg', 'olive', tone=0.5)
    eye = mat('lo_eye', 'umber', tone=0.3, soft=True)
    loft([((-0.95, 0, 0.32), 0.04, 0.04), ((-0.8, 0, 0.32), 0.07, 0.07), ((-0.45, 0, 0.32), 0.09, 0.1),
          ((-0.15, 0, 0.33), 0.1, 0.12)], body, n=12, axis='X', smooth=True, name='abd')
    loft([((-0.2, 0, 0.36), 0.11, 0.14), ((0.05, 0, 0.4), 0.13, 0.18), ((0.22, 0, 0.42), 0.12, 0.17)], pron, n=14,
         axis='X', smooth=True, name='thorax')
    egg((0.36, 0.0, 0.4), 0.12, 0.11, 0.17, head, name='head')
    egg((0.4, -0.08, 0.48), 0.045, 0.04, 0.06, eye, rings=8, n=10, name='eye')
    tube(spline([(0.42, -0.06, 0.55), (0.55, -0.06, 0.66), (0.72, -0.05, 0.72)], 4), 0.012 * (1.8 if B else 1),
         legm, n=5, name='antenna')
    # 앞날개 (가죽 날개): 등 위 길게 꼬리 넘어
    tw = [(0.12, 0.5), (-0.4, 0.5), (-0.9, 0.46), (-1.12, 0.4), (-1.1, 0.34), (-0.9, 0.34), (-0.4, 0.4), (0.1, 0.44)]
    prism(tw, 0.24, wing, y=0.0, bevel=0.01, name='tegmina')
    if not B:
        rnd = random.Random(3)
        for k in range(14):
            x = rnd.uniform(-1.0, -0.1); z = rnd.uniform(0.38, 0.47)
            ob = egg((x, -0.13, z), 0.02, 0.005, 0.014, spot, rings=4, n=6, name='spot')
            ob['noline'] = True
    # 뒷다리: 굵은 넓적다리 (뒤로 솟음) + 가는 정강이 아래로
    for dy in (0.13, -0.14):
        loft([((0.02, dy, 0.26), 0.06, 0.08), ((-0.2, dy, 0.33), 0.065, 0.12), ((-0.45, dy, 0.43), 0.05, 0.09),
              ((-0.66, dy, 0.5), 0.03, 0.04)], fem, n=12, axis='X', smooth=True, name='femur')
        tube([(-0.66, dy, 0.48), (-0.4, dy, 0.3), (-0.1, dy, 0.08)], 0.025 * (1.6 if B else 1), tib, n=6, name='tibia')
        tube([(-0.1, dy, 0.08), (0.08, dy, 0.02)], 0.02 * (1.6 if B else 1), legm, n=5, name='tarsus')
        if not B and dy < 0:
            for i in range(6):
                t = 0.15 + i * 0.13
                p = (-0.66 + 0.56 * t, dy - 0.02, 0.48 - 0.4 * t)
                ob = tube([p, (p[0] - 0.03, p[1], p[2] - 0.05)], 0.006, spot, n=4, name='spine')
                ob['noline'] = True
    # 앞 · 가운데 다리
    for dy, xs in ((0.1, (0.22, 0.04)), (-0.11, (0.25, 0.06))):
        for x0 in xs:
            tube(spline([(x0, dy, 0.3), (x0 + 0.08, dy, 0.18), (x0 + 0.03, dy, 0.0)], 3),
                 0.022 * (1.6 if B else 1), legm, n=5, name='leg')


def arm_sw_locusts():
    caption('Schistocerca gregaria.', 'Pl. XI.', '1-5.')
    if BOARD:
        locust()
    else:
        group(locust, (((0.0, 0.0, 0.35), 0.55, 0, 0), ((-1.25, 0.0, 0.85), 0.4, -8, 0), ((1.25, 0.0, 0.95), 0.4, 10, 0),
                       ((-1.1, 0.0, -0.4), 0.4, 6, 0), ((1.15, 0.0, -0.3), 0.4, -12, 0)))


WEAPONS_13 = {
    'arm_bees': (arm_bees, (0, 0), NAVY),
    'arm_tr_poison': (arm_tr_poison, (0, 0), NAVY),
    'arm_f_swamp': (arm_f_swamp, (0, 0), NAVY),
    'arm_f_acid': (arm_f_acid, (0, 0), NAVY),
    'arm_sw_flies': (arm_sw_flies, (0, 0), NAVY),
    'arm_sw_ants': (arm_sw_ants, (0, 0), NAVY),
    'arm_sw_ladybug': (arm_sw_ladybug, (0, 0), NAVY),
    'arm_sw_locusts': (arm_sw_locusts, (0, 0), NAVY),
}

WEAPONS.update(WEAPONS_13)


# ================================================================== 14차 (다시 배정): 공룡 · 빙판 돌격대 · 상어 · 매머드.
# 돌격 (stamp) 무기 넷: 모두 옆모습 (머리 = +X), 판 위를 가로지르는 짐승. 주색: 공룡 올리브 · 펭귄 검정/흰 + 얼음 ·
# 상어 회청 · 매머드 녹슨 갈색 (하이에나 황토와 겹치지 않게).
def keep_above(ob, co, no):
    """ob 메시를 평면 (co, no) 앞쪽만 남기고 자른 면은 메움 (검은 등 덮개 · 흰 배 가르기)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector(co),
                               plane_no=Vector(no).normalized(), clear_inner=True)
    cut = [e for e in r['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if cut:
        bmesh.ops.holes_fill(bm, edges=cut, sides=0)
    bm.to_mesh(ob.data); bm.free()
    return ob


def ground_strip(name, w, B=BOARD, wash='olive', z=-0.02, x=0.0):
    g = mat(name, wash, tone=0.55, stip=0.8, soft=True)
    egg((x, 0.05, z), w, 0.35, 0.07 if not B else 0.06, g, name='ground')


# ================================================================== 15차 (유저 "다시"): 공룡 · 빙판 돌격대 · 상어 · 매머드 · 폭약 하이에나.
# 예전 것은 공 · 상자 · 소시지를 이은 장난감이었다. 이번에는 도판 (Gould · Wolf · Hawkins · Knight · Bloch) 처럼
# 옆 윤곽을 실제 비율로 점을 많이 찍어 그리고 (ribbon: 위 · 아래 가장자리 두 줄), 그 사이를 타원 단면으로 부풀린다.
# 다리는 가운데 줄 + 앞 · 뒤 너비 (limb) 로: 허벅지 · 무릎 · 정강이 · 발목 · 발. 가까운 다리는 밝게, 먼 다리는 짙게.
def _ilist(vals, nc, k):
    """조절점마다 값 -> spline(ctrl, k) 의 점마다 값 (구간마다 곧게)."""
    if not isinstance(vals, (list, tuple)):
        return [vals] * ((nc - 1) * k + 1)
    out = []
    for i in range(nc - 1):
        for s in range(k):
            t = s / k
            out.append(vals[i] * (1 - t) + vals[i + 1] * t)
    out.append(vals[-1])
    return out


def _sp(c, k):
    return [Vector(p) for p in c] if k == 1 else spline(c, k)


def ribbon(A, B, wid, m, k=5, n=18, y=0.0, ex=2.0, name='rib', secs=None, **kw):
    """옆모습 띠 -> 부피. A · B = (x, z) 가장자리 두 줄 (같은 수), 짝마다 A-B 를 지름으로 한 단면,
    가로 (Y) 반지름 wid (숫자 또는 조절점마다). ex > 2 면 단면이 조금 각진 (근육 덩어리) 타원.
    secs 에 리스트를 주면 단면 (cx, cz, ux, uz, w, y) 를 담음 (겉에 무늬 붙일 때)."""
    PA = _sp([(a[0], 0.0, a[1]) for a in A], k)
    PB = _sp([(b[0], 0.0, b[1]) for b in B], k)
    W = _ilist(wid, len(A), k)
    Y = _ilist(y, len(A), k)
    bm = bmesh.new()
    rings = []
    for i in range(len(PA)):
        a, b = PA[i], PB[i]
        c = (a + b) / 2
        u = (a - b) / 2
        if secs is not None:
            secs.append((c.x, c.z, u.x, u.z, W[i], Y[i]))
        ring = []
        for j in range(n):
            th = 2 * math.pi * j / n
            co, si = math.cos(th), math.sin(th)
            co = math.copysign(abs(co) ** (2 / ex), co)
            si = math.copysign(abs(si) ** (2 / ex), si)
            ring.append(bm.verts.new((c.x + u.x * co, Y[i] + max(W[i], 0.002) * si, c.z + u.z * co)))
        rings.append(ring)
    for R0, R1 in zip(rings, rings[1:]):
        for j in range(n):
            q = (j + 1) % n
            bm.faces.new((R0[j], R0[q], R1[q], R1[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, m, smooth=True, sharp_angle=89, **kw)


def limb(C, wf, wb, lat, m, y=0.0, k=5, n=14, ex=2.2, name='limb', **kw):
    """가운데 줄 C (x, z) + 진행 방향 왼쪽 너비 wf · 오른쪽 너비 wb (아래로 가는 다리면 wf = 앞 (+X), wb = 뒤).
    lat = 가로 반지름. 관절마다 너비가 달라 허벅지 · 무릎 · 정강이 · 발목이 생김."""
    P = _sp([(c[0], 0.0, c[1]) for c in C], k)
    WF = _ilist(wf, len(C), k)
    WB = _ilist(wb, len(C), k)
    A, B = [], []
    for i in range(len(P)):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        t = Vector((t.x, t.z)).normalized()
        nn = Vector((-t.y, t.x))
        A.append((P[i].x + nn.x * WF[i], P[i].z + nn.y * WF[i]))
        B.append((P[i].x - nn.x * WB[i], P[i].z - nn.y * WB[i]))
    return ribbon(A, B, _ilist(lat, len(C), k), m, k=1, n=n, y=_ilist(y, len(C), k), ex=ex, name=name, **kw)


def surf(secs, x, z, ex=2.0, lift=0.004):
    """ribbon 단면표에서 (x, z) 의 카메라 쪽 겉 y (무늬 · 털을 겉에 붙임)."""
    best = min(range(len(secs)), key=lambda i: abs(secs[i][0] - x) + 0.3 * abs(secs[i][1] - z))
    cx, cz, ux, uz, w, y0 = secs[best]
    r = max(math.hypot(ux, uz), 1e-4)
    s = min(abs(z - cz) / r, 0.995)
    return y0 - w * (1 - s ** ex) ** (1 / ex) - lift


def top_of(secs, x):
    j = min(range(len(secs)), key=lambda q: abs(secs[q][0] - x))
    return secs[j][1] + math.hypot(secs[j][2], secs[j][3])


def bot_of(secs, x):
    j = min(range(len(secs)), key=lambda q: abs(secs[q][0] - x))
    return secs[j][1] - math.hypot(secs[j][2], secs[j][3])


def strand(pts, r0, m, r1=0.0, n=6, name='hair', line=True, k=4):
    """끝으로 가늘어지는 털 · 끈 한 가닥."""
    P = spline(pts, k)
    rr = [r0 + (r1 - r0) * i / (len(P) - 1) for i in range(len(P))]
    ob = tube(P, rr, m, n=n, name=name)
    if not line:
        ob['noline'] = True
    return ob


def spot(c, rx, rz, m, ang=0.0, name='spot'):
    """겉에 붙인 납작한 먹 무늬 (윤곽선 없음)."""
    ob = egg(c, rx, 0.006, rz, m, rings=6, n=10, name=name)
    if ang:
        ob.data.transform(Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(ang), 4, 'Y')
                          @ Matrix.Translation(-Vector(c)))
    ob['noline'] = True
    return ob


def claw(p, d, L, r, m, name='claw', curl=0.3):
    """발톱: p 에서 d (x, z) 방향으로 아래로 휜 원뿔."""
    dx, dz = d
    nrm = math.hypot(dx, dz)
    dx, dz = dx / nrm, dz / nrm
    q1 = (p[0] + dx * L * 0.55, p[1], p[2] + dz * L * 0.55)
    q2 = (p[0] + dx * L, p[1], p[2] + dz * L - L * curl)
    return tube([p, q1, q2], [r, r * 0.6, 0.002], m, n=6, name=name)


# ------------------------------------------------------------------ 점박이 하이에나 (Crocuta crocuta) — 폭약 짐을 지고 내달림
def hyena(B=BOARD):
    fur = mat('hy_fur', 'ochre', tone=0.78, soft=True, stip=0.55, axis=(1.0, 0.0, 0.28))
    furf = mat('hy_furf', 'ochre', tone=0.5, soft=True, stip=0.4, axis=(1.0, 0.0, 0.2))
    muz = mat('hy_muz', 'umber', tone=0.42, soft=True, axis=(0.3, 0.0, 1.0))
    dark = mat('hy_dark', 'umber', tone=0.25, soft=True, axis=(1.0, 0.0, 0.3))
    spm = mat('hy_spot', 'umber', ink=0.62)
    eye = mat('hy_eye', 'umber', ink=1.0)
    clw = mat('hy_claw', 'umber', tone=0.3)
    mouth = mat('hy_mouth', 'umber', tone=0.15)
    tooth = mat('hy_tooth', 'bone', tone=0.95, cross=1.0)
    # 몸: 높은 어깨 -> 낮은 엉덩이로 비스듬히 떨어지는 등 (점박이 하이에나의 첫 인상)
    X = [-0.86, -0.79, -0.7, -0.56, -0.36, -0.14, 0.08, 0.26, 0.4, 0.48]
    T = [0.70, 0.755, 0.785, 0.81, 0.845, 0.9, 0.97, 1.01, 0.99, 0.94]
    Bt = [0.64, 0.56, 0.5, 0.47, 0.475, 0.46, 0.44, 0.45, 0.52, 0.62]
    Wd = [0.04, 0.12, 0.15, 0.16, 0.165, 0.18, 0.19, 0.18, 0.16, 0.13]
    body = []
    ribbon(list(zip(X, T)), list(zip(X, Bt)), Wd, fur, name='body', secs=body)
    # 굵은 목 (머리를 낮게 앞으로)
    neck = []
    limb([(0.3, 0.8), (0.46, 0.81), (0.58, 0.8), (0.64, 0.8)], [0.18, 0.15, 0.13, 0.11], [0.27, 0.18, 0.12, 0.1],
         [0.15, 0.14, 0.12, 0.11], fur, name='neck', secs=neck)
    # 머리: 높은 정수리 (시상릉) · 짧고 뭉툭한 주둥이, 입은 조금 벌림
    HX = [0.55, 0.61, 0.67, 0.73, 0.78, 0.83, 0.875, 0.915, 0.945]
    HT = [0.91, 0.955, 0.965, 0.945, 0.905, 0.865, 0.84, 0.82, 0.795]
    HB = [0.70, 0.69, 0.69, 0.70, 0.71, 0.715, 0.72, 0.725, 0.74]
    HW = [0.12, 0.135, 0.14, 0.125, 0.1, 0.085, 0.075, 0.065, 0.04]
    head = []
    hm = mat('hy_head', 'ochre', tone=0.66, soft=True, stip=0.55, axis=(1.0, 0.0, 0.5),
             split=[('umber', (1.0, 0.0, 0.25), 1.03)])
    ribbon(list(zip(HX, HT)), list(zip(HX, HB)), HW, hm, name='head', secs=head)
    # 아래턱 (깊고 센 턱, 조금 벌림)
    JX = [0.56, 0.62, 0.7, 0.78, 0.85, 0.9, 0.93]
    ribbon(list(zip(JX, [0.74, 0.725, 0.715, 0.712, 0.715, 0.718, 0.72])),
           list(zip(JX, [0.7, 0.655, 0.64, 0.648, 0.662, 0.676, 0.69])),
           [0.06, 0.1, 0.09, 0.075, 0.06, 0.048, 0.03], hm, k=4, name='jaw')
    # 입술 선 (입꼬리에서 앞으로, 살짝 벌어진 앞니 자리)
    if not B:
        strand([(0.74, surf(head, 0.74, 0.712) - 0.004, 0.712), (0.84, surf(head, 0.84, 0.716) - 0.006, 0.716),
                (0.925, surf(head, 0.925, 0.728) - 0.004, 0.726)], 0.006, mouth, r1=0.004, name='lip', line=False)
    if not B:
        for x0, z0, dz in ((0.9, 0.73, -0.026), (0.87, 0.727, -0.018)):
            prism([(x0 - 0.009, z0), (x0 + 0.009, z0), (x0, z0 + dz)], 0.02, tooth, y=surf(head, x0, z0) + 0.02,
                  bevel=0.0, name='fang')
        egg((0.945, surf(head, 0.94, 0.79) + 0.012, 0.785), 0.02, 0.014, 0.016, eye, rings=6, n=8, name='nose')
    # 눈 (아몬드) + 눈두덩
    ey = surf(head, 0.755, 0.87)
    egg((0.76, ey, 0.87), 0.02 if not B else 0.026, 0.01, 0.012 if not B else 0.017, eye, rings=6, n=8, name='eye')
    if not B:
        strand([(0.73, ey - 0.002, 0.888), (0.76, ey - 0.006, 0.896), (0.785, ey - 0.002, 0.887)], 0.007, muz,
               r1=0.003, name='brow')
    # 둥근 귀 (가까운 것 · 먼 것)
    for dy, mm in ((0.07, furf), (-0.06, fur)):
        ribbon([(0.65, 0.93), (0.655, 0.985), (0.64, 1.035), (0.618, 1.06)],
               [(0.595, 0.92), (0.58, 0.975), (0.587, 1.03), (0.618, 1.06)], [0.022, 0.024, 0.02, 0.006], mm,
               k=4, n=12, y=dy, name='ear')
    # 다리: 앞다리 길고 곧게, 뒷다리 짧고 구부정 (뒤꿈치 낮음). (가운데 줄, 앞 너비, 뒤 너비)
    FN = ([(0.2, 0.88), (0.33, 0.7), (0.3, 0.5), (0.43, 0.3), (0.52, 0.17), (0.58, 0.115), (0.65, 0.1)],
          [0.1, 0.085, 0.06, 0.038, 0.03, 0.028, 0.02], [0.1, 0.095, 0.085, 0.036, 0.03, 0.03, 0.022])
    FF = ([(0.18, 0.88), (0.3, 0.7), (0.24, 0.5), (0.23, 0.3), (0.235, 0.12), (0.26, 0.05), (0.33, 0.03)],
          [0.1, 0.085, 0.06, 0.04, 0.032, 0.03, 0.022], [0.1, 0.095, 0.085, 0.038, 0.032, 0.032, 0.024])
    HN = ([(-0.56, 0.7), (-0.62, 0.6), (-0.5, 0.42), (-0.62, 0.32), (-0.76, 0.22), (-0.86, 0.1), (-0.9, 0.06),
           (-0.97, 0.035)],
          [0.12, 0.15, 0.08, 0.06, 0.034, 0.032, 0.03, 0.022], [0.12, 0.15, 0.08, 0.075, 0.048, 0.034, 0.032, 0.024])
    HF = ([(-0.56, 0.7), (-0.6, 0.6), (-0.4, 0.45), (-0.44, 0.34), (-0.5, 0.24), (-0.42, 0.12), (-0.36, 0.09),
           (-0.3, 0.085)],
          [0.12, 0.15, 0.08, 0.06, 0.034, 0.032, 0.03, 0.022], [0.12, 0.15, 0.08, 0.075, 0.048, 0.034, 0.032, 0.024])
    LK = 1.3 if B else 1.0
    for (C, wf, wb), dy, mm in ((FF, 0.12, furf), (HF, 0.12, furf), (FN, -0.12, fur), (HN, -0.12, fur)):
        limb(C, [w * LK for w in wf], [w * LK for w in wb], [0.07, 0.075, 0.06, 0.05, 0.04, 0.036, 0.036, 0.03][:len(C)], mm, y=dy, name='leg')
        if not B:
            tip = C[-1]
            d = (C[-1][0] - C[-2][0], C[-1][1] - C[-2][1])
            egg(((tip[0] + C[-2][0]) / 2, dy, (tip[1] + C[-2][1]) / 2 - 0.006), 0.05, 0.04, 0.026, mm, rings=6,
                n=10, name='paw')
            for oy in (-0.025, 0.0, 0.022):
                claw((tip[0] + 0.01, dy + oy, tip[1] - 0.008), d, 0.035, 0.008, clw)
    # 꼬리: 짧고 끝이 검은 털 붓, 달릴 때 뒤로 늘어짐
    limb([(-0.8, 0.72), (-0.9, 0.66), (-0.98, 0.57), (-1.04, 0.47), (-1.07, 0.4)], [0.025, 0.03, 0.04, 0.045, 0.01],
         [0.025, 0.03, 0.04, 0.045, 0.01], [0.025, 0.03, 0.04, 0.04, 0.01], dark, k=4, name='tail')
    # 갈기: 목 · 어깨 위로 짧게 곧추선 털 (뒤로 비스듬히)
    nm = 44 if not B else 10
    rm = random.Random(3)
    for i in range(nm):
        t = i / (nm - 1)
        x = 0.62 - t * 0.9
        top = top_of(body, x) if x < 0.3 else top_of(neck, x)
        h = rm.uniform(0.035, 0.06) * (1 - t * 0.55) * (1.5 if B else 1.0)
        strand([(x, 0.0, top - 0.015), (x - h * 0.5, 0.0, top + h * 0.55), (x - h * 1.0, 0.0, top + h * 0.7)],
               0.008 if not B else 0.026, dark, name='mane')
    # 점박이 무늬 (몸 · 목): 고르지 않은 크기
    rnd = random.Random(11)
    nsp = 70 if not B else 12
    for i in range(nsp):
        x = rnd.uniform(-0.74, 0.32)
        j = min(range(len(body)), key=lambda q: abs(body[q][0] - x))
        cz, r = body[j][1], math.hypot(body[j][2], body[j][3])
        z = cz + r * rnd.uniform(-0.6, 0.75)
        s = rnd.uniform(0.012, 0.024) * (2.2 if B else 1.0)
        spot((x, surf(body, x, z), z), s, s * rnd.uniform(0.7, 1.0), spm, ang=rnd.uniform(0, 180))
    if not B:
        for i in range(10):
            x = rnd.uniform(0.38, 0.6)
            z = rnd.uniform(0.72, 0.88)
            s = rnd.uniform(0.015, 0.024)
            spot((x, surf(neck, x, z) - 0.01, z), s, s * 0.8, spm)
    # 짐: 등에 묶은 폭약 다발 (붉은 막대 · 노끈) + 가슴띠 · 불붙은 심지
    canvas = mat('hy_pack', 'sepia', tone=0.6, soft=True, axis=(1.0, 0.0, 0.1))
    stick = mat('hy_stick', 'carmine', tone=0.66, soft=True, axis=(1.0, 0.0, 0.0))
    cord = mat('hy_cord', 'umber', tone=0.3)
    fuse = mat('hy_fuse', 'umber', tone=0.25)
    spark = mat('hy_spark', 'gamboge', tone=1.0, cross=1.0)
    back = top_of(body, -0.06)
    ribbon([(-0.3, 0.875), (-0.06, 0.93), (0.18, 0.995)], [(-0.3, 0.76), (-0.06, 0.79), (0.18, 0.86)],
           [0.185, 0.2, 0.2], canvas, k=4, ex=2.6, name='pad')
    # 막대 다발: 곧추 세운 붉은 종이 막대 (앞줄 셋 · 뒷줄 둘), 노끈 두 번 감음
    bx, bz, rs_, hs = -0.04, back - 0.01, (0.036 if not B else 0.05), (0.24 if not B else 0.26)
    sticks = ([(-0.07, -0.04), (0.0, -0.05), (0.07, -0.04), (-0.035, 0.03), (0.035, 0.03)] if not B
              else [(-0.055, -0.03), (0.0, -0.04), (0.055, -0.03)])
    for ox, oy in sticks:
        x0 = bx + ox * (1.0 if not B else 1.25)
        tube([(x0 - 0.012, oy, bz), (x0, oy, bz + hs * 0.5), (x0 + 0.012, oy, bz + hs)], rs_, stick, n=12,
             name='stick')
        if not B:
            ob = egg((x0 + 0.012, oy - 0.004, bz + hs), rs_ * 0.85, rs_ * 0.85, 0.006, cord, rings=4, n=10,
                     name='stickend')
    for zc in ((bz + 0.07, bz + 0.17) if not B else (bz + 0.12,)):
        pts = [(bx + 0.125 * math.cos(a) * (1.0 if not B else 1.15), 0.075 * math.sin(a) - 0.005, zc)
               for a in [math.pi * (0.5 + q / 8) for q in range(9)]]
        strand(pts, 0.01 if not B else 0.02, cord, r1=0.01 if not B else 0.02, name='cord')
    for xg in ((0.12,) if B else (0.12, -0.28)):
        j = min(range(len(body)), key=lambda q: abs(body[q][0] - xg))
        cx, cz, ux, uz, w, _y = body[j]
        rz = math.hypot(ux, uz)
        pts = [(xg + 0.02 * math.cos(a), -(w + 0.008) * math.sin(a), cz + (rz + 0.008) * math.cos(a))
               for a in [math.pi * q / 10 for q in range(11)]]
        strand(pts, 0.012 if not B else 0.022, cord, r1=0.012 if not B else 0.022, name='girth')
    f0 = (bx + 0.01, -0.02, bz + hs)
    fpts = [f0, (bx + 0.04, -0.03, bz + hs + 0.08), (bx + 0.1, -0.04, bz + hs + 0.11), (bx + 0.15, -0.05, bz + hs + 0.09)]
    strand(fpts, 0.008 if not B else 0.016, fuse, r1=0.006 if not B else 0.014, name='fuse')
    sx, sy, sz = fpts[-1]
    ns = 8 if not B else 6
    for a in range(ns):
        ang = math.radians(a * (360 / ns) + 10)
        L = (0.07 if a % 2 == 0 else 0.04) * (1.5 if B else 1.0)
        prism([(sx + math.cos(ang + 0.25) * 0.012, sz + math.sin(ang + 0.25) * 0.012),
               (sx + math.cos(ang) * L, sz + math.sin(ang) * L),
               (sx + math.cos(ang - 0.25) * 0.012, sz + math.sin(ang - 0.25) * 0.012)], 0.01, spark, y=sy - 0.02,
              bevel=0.0, name='spark')
    if not B:
        rs = random.Random(5)
        for q in range(6):
            a = rs.uniform(-1.2, 1.9)
            d = rs.uniform(0.09, 0.16)
            egg((sx + math.cos(a) * d, sy - 0.02, sz + math.sin(a) * d), 0.008, 0.008, 0.008, spark, rings=4, n=6,
                name='ember')


def arm_su_pigs():
    caption('Crocuta crocuta.', 'Pl. XLII.', '1.')
    hyena()
    ground_strip('hy_ground', 1.2 if not BOARD else 1.0, wash='olive', x=-0.15)
    if not BOARD:
        blade = mat('hy_blade', 'olive', tone=0.55, axis=(1, 0, 0.3))
        rnd = random.Random(4)
        for k in range(9):
            x = rnd.uniform(-1.25, 1.0)
            h = rnd.uniform(0.08, 0.18)
            slab([(x - 0.015, 0.02), (x + 0.015, 0.02), (x + rnd.uniform(-0.06, 0.06), h)], 0.01, blade, y=-0.3,
                 name='blade')


WEAPONS.update({'arm_su_pigs': (arm_su_pigs, (0, 0), NAVY)})


# ------------------------------------------------------------------ 티라노사우루스 (Tyrannosaurus rex) — 성큼 걷는 복원도
# 엉덩이 높이 1.0 (= 약 3.2 m). 몸은 수평으로 눕고 꼬리가 뒤로 곧게 뻗어 무게를 받친다. 가까운 다리는 앞으로 디디고
# 먼 다리는 뒤로 차고 나감 (발끝만 땅에). 머리는 깊고 길며 입을 벌림.
def rex(B=BOARD):
    skin = mat('dn_skin', 'olive', tone=0.66, soft=True, stip=0.55, axis=(1.0, 0.0, 0.22),
               split=[('ochre', (0.0, 0.0, -1.0), -0.8)])
    skinf = mat('dn_skinf', 'olive', tone=0.45, soft=True, stip=0.4, axis=(1.0, 0.0, 0.15))
    legm = mat('dn_leg', 'olive', tone=0.62, soft=True, stip=0.5, axis=(1.0, 0.0, 0.05))
    headm = mat('dn_head', 'olive', tone=0.64, soft=True, stip=0.5, axis=(1.0, 0.0, 0.6),
                split=[('ochre', (0.0, 0.0, -1.0), -1.2)])
    jawm = mat('dn_jaw', 'ochre', tone=0.62, soft=True, stip=0.5, axis=(1.0, 0.0, 0.6))
    clw = mat('dn_claw', 'umber', tone=0.3)
    tooth = mat('dn_tooth', 'bone', tone=0.95, cross=1.0)
    mouth = mat('dn_mouth', 'carmine', tone=0.15)
    eye = mat('dn_eye', 'umber', ink=1.0)
    fold = mat('dn_fold', 'umber', ink=0.7)
    # 몸통 + 꼬리 (꼬리 끝 -> 가슴): 위 = 등줄기, 아래 = 꼬리 밑 · 배
    X = [-2.1, -1.8, -1.45, -1.1, -0.75, -0.4, -0.1, 0.2, 0.5, 0.8, 1.02, 1.16]
    T = [0.82, 0.86, 0.915, 0.98, 1.05, 1.13, 1.19, 1.215, 1.2, 1.165, 1.14, 1.15]
    if B:   # 판 컷: 꼬리를 줄이고 조금 들어 실루엣을 짧고 굵게
        X = [x if x > -0.4 else -0.4 + (x + 0.4) * 0.7 for x in X]
        T = [t + (0.06 * (-0.4 - x) if x < -0.4 else 0.0) for x, t in zip(X, T)]
    Bt = [0.805, 0.81, 0.82, 0.83, 0.83, 0.8, 0.76, 0.68, 0.64, 0.65, 0.72, 0.84]
    if B:
        Bt = [b + (T[i] - [0.82, 0.86, 0.915, 0.98, 1.05, 1.13][i] if i < 6 else 0.0) for i, b in enumerate(Bt)]
    Wd = [0.008, 0.03, 0.05, 0.075, 0.1, 0.14, 0.18, 0.22, 0.24, 0.22, 0.18, 0.15]
    body = []
    ribbon(list(zip(X, T)), list(zip(X, Bt)), Wd, skin, name='body', secs=body)
    # 짧고 굵은 S 목
    limb([(1.04, 0.98), (1.2, 1.05), (1.33, 1.16), (1.43, 1.24)], [0.17, 0.15, 0.13, 0.12], [0.2, 0.17, 0.14, 0.12],
         [0.15, 0.14, 0.13, 0.13], skin, name='neck')
    # 머리뼈 (위턱까지): 뒤가 높고 깊은 머리, 눈 위 혹, 주둥이 끝으로 낮아짐
    hb = _snap()
    HX = [1.36, 1.44, 1.53, 1.62, 1.72, 1.82, 1.91, 1.99, 2.04, 2.07]
    HT = [1.4, 1.46, 1.47, 1.445, 1.41, 1.385, 1.36, 1.33, 1.295, 1.268]
    HB = [1.12, 1.115, 1.12, 1.13, 1.145, 1.16, 1.18, 1.2, 1.218, 1.24]
    HW = [0.15, 0.17, 0.16, 0.13, 0.11, 0.095, 0.08, 0.065, 0.045, 0.02]
    head = []
    ribbon(list(zip(HX, HT)), list(zip(HX, HB)), HW, headm, name='skull', secs=head)
    prism([(1.42, 1.14), (2.02, 1.21), (1.98, 0.96), (1.46, 1.1)], 0.12, mouth, y=0.0, bevel=0.0, name='mouth')
    if not B:
        # 이빨: 위 아홉 (뒤로 휜 바나나 이빨, 가운데가 가장 큼)
        for k in range(9):
            x = 1.56 + k * 0.05
            z = 1.14 + (x - 1.36) / 0.64 * 0.07
            Lt = 0.055 * math.sin(math.pi * (0.25 + 0.6 * k / 8)) + 0.02
            yy = surf(head, x, z + 0.02) + 0.022
            prism([(x - 0.014, z + 0.01), (x + 0.016, z + 0.01), (x - 0.006, z - Lt)], 0.016, tooth, y=yy,
                  bevel=0.0, name='tooth')
        # 콧구멍 · 뺨 주름
        egg((1.99, surf(head, 1.99, 1.29) + 0.006, 1.29), 0.022, 0.01, 0.012, eye, rings=6, n=8, name='nostril')
        strand([(1.43, surf(head, 1.43, 1.22), 1.22), (1.47, surf(head, 1.47, 1.26) - 0.002, 1.27),
                (1.5, surf(head, 1.5, 1.33), 1.34)], 0.007, fold, r1=0.003, name='fold', line=False)
    # 눈 위 뿔 혹 (눈썹뼈) · 눈
    for bx_, bz_, r_ in ((1.585, 1.455, 0.04), (1.69, 1.415, 0.022)):
        egg((bx_, surf(head, bx_, bz_ - 0.03) + 0.025, bz_ - 0.012), r_, 0.035, r_ * 0.45, headm, rings=6, n=10,
            name='horn')
    ey = surf(head, 1.6, 1.37)
    egg((1.6, ey, 1.375), 0.022 if not B else 0.03, 0.01, 0.016 if not B else 0.022, eye, rings=6, n=8, name='eye')
    # 아래턱: 뒤가 깊고 앞이 얕음, 경첩에서 크게 벌림 (덮치는 순간)
    jb = _snap()
    JX = [1.38, 1.48, 1.6, 1.73, 1.86, 1.96, 2.0]
    JT = [1.15, 1.13, 1.105, 1.08, 1.055, 1.035, 1.025]
    JB = [1.0, 0.975, 0.97, 0.98, 0.995, 1.005, 1.012]
    ribbon(list(zip(JX, JT)), list(zip(JX, JB)), [0.15, 0.14, 0.12, 0.1, 0.08, 0.06, 0.04], jawm, name='jaw')
    if not B:
        for k in range(7):
            x = 1.6 + k * 0.05
            z = 1.105 - (x - 1.6) / 0.37 * 0.075
            Lt = 0.04 * math.sin(math.pi * (0.3 + 0.5 * k / 6)) + 0.015
            prism([(x - 0.012, z - 0.008), (x + 0.012, z - 0.008), (x - 0.004, z + Lt)], 0.016, tooth,
                  y=-0.1 + k * 0.007, bevel=0.0, name='tooth')
    place(jb, Matrix.Translation(Vector((1.42, 0, 1.13))) @ Matrix.Rotation(math.radians(9), 4, 'Y')
          @ Matrix.Translation(Vector((-1.42, 0, -1.13))))
    # 머리 전체를 조금 크게 (티라노는 머리가 몸에 비해 크다)
    place(hb, Matrix.Translation(Vector((1.4, 0, 1.2))) @ Matrix.Diagonal(Vector((1.13, 1.13, 1.13, 1)))
          @ Matrix.Translation(Vector((-1.4, 0, -1.2))))
    if not B:
        # 목 주름
        for xs in (1.12, 1.18, 1.24):
            strand([(xs, -0.15, 1.0), (xs + 0.03, -0.155, 1.07), (xs + 0.05, -0.15, 1.13)], 0.006, fold, r1=0.002,
                   name='fold', line=False)
    # 짧은 팔 (두 손가락)
    for dy, mm in ((0.14, skinf), (-0.16, legm)):
        limb([(1.0, 0.8), (1.03, 0.7), (1.1, 0.66), (1.15, 0.64)], [0.035, 0.03, 0.022, 0.016],
             [0.04, 0.03, 0.022, 0.016], 0.03, mm, y=dy, k=4, n=10, name='arm')
        if not B:
            for oy in (-0.012, 0.012):
                claw((1.15, dy + oy, 0.64), (1.0, -0.4), 0.05, 0.008, clw)
    # 뒷다리: (가운데 줄, 앞 너비, 뒤 너비). 허벅지 큰 북채 · 무릎 · 긴 정강이 · 발목 · 발허리 · 발가락 셋
    NEAR = ([(-0.03, 1.17), (0.0, 1.1), (0.03, 0.96), (0.26, 0.62), (0.22, 0.46), (0.14, 0.27), (0.18, 0.14), (0.23, 0.06)],
            [0.03, 0.12, 0.22, 0.12, 0.09, 0.06, 0.05, 0.055], [0.03, 0.14, 0.27, 0.12, 0.13, 0.065, 0.05, 0.055])
    FAR = ([(-0.03, 1.17), (0.0, 1.1), (0.02, 0.96), (0.14, 0.62), (0.02, 0.48), (-0.24, 0.33), (-0.33, 0.2), (-0.38, 0.1)],
           [0.03, 0.12, 0.22, 0.12, 0.09, 0.06, 0.05, 0.052], [0.03, 0.14, 0.27, 0.12, 0.13, 0.065, 0.05, 0.052])
    LK = 1.2 if B else 1.0
    for (C, wf, wb), dy, mm, toes in ((FAR, 0.18, skinf, 'off'), (NEAR, -0.2, legm, 'flat')):
        limb(C, [w * LK for w in wf], [w * LK for w in wb], [0.04, 0.1, 0.15, 0.1, 0.09, 0.065, 0.06, 0.06], mm,
             y=dy, name='leg', n=16)
        fx, fz = C[-1]
        for oy, Lt in ((-0.045, 0.16), (0.0, 0.2), (0.045, 0.15)):
            if toes == 'flat':
                P = [(fx - 0.02, fz + 0.01), (fx + Lt * 0.5, 0.035), (fx + Lt, 0.025)]
                cd = (1.0, -0.2)
            else:
                P = [(fx - 0.02, fz + 0.01), (fx + Lt * 0.35, fz - 0.05), (fx + Lt * 0.55, 0.02)]
                cd = (0.5, -1.0)
            limb(P, [0.04, 0.03, 0.02], [0.04, 0.03, 0.02], [0.04, 0.032, 0.02], mm, y=dy + oy, k=4, n=10,
                 name='toe')
            if not B:
                claw((P[-1][0], dy + oy - 0.005, P[-1][1]), cd, 0.06, 0.016, clw, curl=0.4)
        # 며느리발톱 (발허리 뒤)
        if not B:
            hx, hz = C[-2]
            claw((hx - 0.04, dy, hz), (-0.6, -1.0), 0.04, 0.01, clw)
    if not B:
        # 허벅지 · 옆구리 주름
        for xs, zs in ((0.42, 0.7), (0.5, 0.66), (-0.3, 0.9)):
            strand([(xs, surf(body, xs, zs), zs), (xs + 0.04, surf(body, xs + 0.04, zs + 0.1), zs + 0.1),
                    (xs + 0.06, surf(body, xs + 0.06, zs + 0.2), zs + 0.2)], 0.006, fold, r1=0.002,
                   name='fold', line=False)


def arm_dino():
    caption('Tyrannosaurus rex.', 'Pl. LXXII.', '1.')
    rex()
    ground_strip('dn_ground', 1.75 if not BOARD else 1.2, wash='ochre', x=-0.1)


WEAPONS.update({'arm_dino': (arm_dino, (0, 0), NAVY)})


# ------------------------------------------------------------------ 털매머드 (Elephas primigenius) — 나이트 (Knight) 식 복원도, 무겁게 걷는 옆모습
# 어깨 높이 1.0. 높은 정수리 혹 + 어깨 혹, 엉덩이로 가파르게 떨어지는 등, 기둥 다리 (팔꿈치 · 무릎 · 발목이 보임),
# 옆구리 · 배 · 목 아래로 늘어진 긴 털 (끝이 들쭉날쭉한 털 다발), 앞으로 휘어 안으로 말린 상아.
def mammoth(B=BOARD):
    hide = mat('mm_hide', 'rust', tone=0.6, soft=True, stip=0.5, axis=(1.0, 0.0, 0.12))
    hidef = mat('mm_hidef', 'rust', tone=0.42, soft=True, stip=0.4, axis=(1.0, 0.0, 0.1))
    hair = mat('mm_hair', 'rust', tone=0.5, soft=True, axis=(1.0, 0.0, 0.06), cross=0.8)
    hair2 = mat('mm_hair2', 'sepia', tone=0.46, soft=True, axis=(1.0, 0.0, 0.06), cross=0.8)
    hairf = mat('mm_hairf', 'umber', tone=0.3, soft=True, axis=(1.0, 0.0, 0.06), cross=0.8)
    tusk = mat('mm_tusk', 'bone', tone=0.9, soft=True, axis=(0.3, 0.0, 1.0), cross=1.0)
    trunkm = mat('mm_trunk', 'rust', tone=0.56, soft=True, axis=(0.15, 0.0, 1.0))
    nail = mat('mm_nail', 'bone', tone=0.8)
    eye = mat('mm_eye', 'umber', ink=1.0)
    # 몸통 (엉덩이 -> 가슴)
    X = [-0.84, -0.78, -0.68, -0.52, -0.3, -0.06, 0.14, 0.3, 0.42, 0.5]
    T = [0.6, 0.7, 0.77, 0.82, 0.87, 0.94, 1.01, 1.04, 1.0, 0.93]
    Bt = [0.5, 0.42, 0.38, 0.36, 0.35, 0.35, 0.37, 0.41, 0.48, 0.56]
    Wd = [0.1, 0.22, 0.28, 0.32, 0.35, 0.36, 0.35, 0.32, 0.27, 0.22]
    body = []
    ribbon(list(zip(X, T)), list(zip(X, Bt)), Wd, hide, name='body', secs=body, ex=2.3)
    # 머리: 높은 돔, 목 자리가 오목, 이마는 가파르게 내려옴
    HX = [0.4, 0.47, 0.54, 0.6, 0.66, 0.71, 0.75, 0.78, 0.8]
    HT = [0.96, 1.08, 1.15, 1.15, 1.1, 1.02, 0.94, 0.86, 0.8]
    HB = [0.56, 0.54, 0.55, 0.57, 0.6, 0.63, 0.66, 0.69, 0.72]
    HW = [0.2, 0.22, 0.21, 0.2, 0.18, 0.16, 0.14, 0.11, 0.06]
    head = []
    ribbon(list(zip(HX, HT)), list(zip(HX, HB)), HW, hide, name='head', secs=head)
    # 코: 이마에서 내려와 땅 가까이서 앞으로 말림
    limb([(0.73, 0.94), (0.76, 0.84), (0.8, 0.66), (0.81, 0.46), (0.8, 0.3), (0.77, 0.17), (0.72, 0.1), (0.67, 0.11), (0.65, 0.15)],
         [0.04, 0.1, 0.075, 0.065, 0.055, 0.048, 0.04, 0.032, 0.025],
         [0.04, 0.1, 0.075, 0.065, 0.055, 0.048, 0.04, 0.032, 0.025],
         [0.05, 0.1, 0.075, 0.065, 0.055, 0.048, 0.04, 0.032, 0.025], trunkm, k=5, n=14, name='trunk')
    if not B:
        # 코 주름 (가로 고리)
        for k in range(9):
            t = k / 8
            z = 0.74 - t * 0.5
            x = 0.79 + 0.02 * math.sin(t * 2.5)
            strand([(x - 0.06, -0.04, z + 0.01), (x, -0.075, z), (x + 0.06, -0.04, z + 0.01)], 0.004, eye, r1=0.004,
                   name='ring', line=False)
    # 상아: 입가에서 아래 · 앞으로 나와 위로 크게 휘고 끝이 안으로 말림 (가까운 것 · 먼 것)
    for dy, sc, mm in ((-0.14, 1.0, tusk), (0.14, 0.94, tusk)):
        q = [(0.72, dy, 0.66), (0.8, dy * 1.2, 0.52), (0.95, dy * 1.5, 0.42), (1.12, dy * 1.6, 0.44),
             (1.24, dy * 1.4, 0.56), (1.27, dy * 0.9, 0.71), (1.2, dy * 0.3, 0.8)]
        q = [(0.72 + (p[0] - 0.72) * sc, p[1], 0.66 + (p[2] - 0.66) * sc) for p in q]
        P = spline(q, 5)
        tube(P, [0.055 * (1 - 0.82 * i / (len(P) - 1)) + 0.006 for i in range(len(P))], mm, n=12, name='tusk')
    # 눈 · 작은 귀 (털 속)
    ey = surf(head, 0.69, 0.87)
    egg((0.69, ey, 0.87), 0.022 if not B else 0.026, 0.01, 0.015 if not B else 0.018, eye, rings=6, n=8, name='eye')
    if not B:
        strand([(0.66, ey - 0.003, 0.89), (0.69, ey - 0.008, 0.9), (0.72, ey - 0.003, 0.888)], 0.006, eye, r1=0.003,
               name='lid', line=False)
    # 다리: 굵은 기둥, 앞다리는 곧고 (팔꿈치 뒤로), 뒷다리는 무릎이 배 높이에서 앞으로.
    FN = ([(0.24, 0.85), (0.23, 0.6), (0.2, 0.42), (0.26, 0.22), (0.3, 0.1), (0.31, 0.04)],
          [0.13, 0.12, 0.1, 0.085, 0.09, 0.1], [0.14, 0.13, 0.14, 0.085, 0.09, 0.1])
    FF = ([(0.2, 0.85), (0.18, 0.6), (0.13, 0.42), (0.09, 0.22), (0.07, 0.1), (0.07, 0.04)],
          [0.13, 0.12, 0.1, 0.085, 0.09, 0.1], [0.14, 0.13, 0.14, 0.085, 0.09, 0.1])
    HN = ([(-0.56, 0.78), (-0.55, 0.56), (-0.5, 0.38), (-0.58, 0.2), (-0.63, 0.1), (-0.63, 0.04)],
          [0.15, 0.16, 0.12, 0.085, 0.09, 0.1], [0.15, 0.16, 0.11, 0.1, 0.095, 0.1])
    HF = ([(-0.52, 0.78), (-0.46, 0.56), (-0.36, 0.38), (-0.4, 0.2), (-0.4, 0.1), (-0.39, 0.04)],
          [0.15, 0.16, 0.12, 0.085, 0.09, 0.1], [0.15, 0.16, 0.11, 0.1, 0.095, 0.1])
    for (C, wf, wb), dy, mm in ((FF, 0.2, hidef), (HF, 0.2, hidef), (FN, -0.2, hide), (HN, -0.2, hide)):
        limb(C, wf, wb, [0.12, 0.12, 0.11, 0.095, 0.1, 0.1], mm, y=dy, name='leg', n=16)
        fx, fz = C[-1]
        egg((fx, dy, 0.03), 0.105, 0.1, 0.035, mm, rings=6, n=14, name='sole')
        if not B and dy < 0:
            for k, ox in enumerate((-0.04, 0.02, 0.07)):
                egg((fx + ox, dy - 0.075 + abs(ox) * 0.35, 0.035), 0.022, 0.012, 0.018, nail, rings=5, n=8,
                    name='nail')
    # 짧은 꼬리 + 끝 털
    limb([(-0.82, 0.66), (-0.88, 0.58), (-0.9, 0.48), (-0.9, 0.4)], [0.02, 0.018, 0.016, 0.03],
         [0.02, 0.018, 0.016, 0.03], 0.02, hairf, k=4, name='tail')
    # 긴 털: 옆구리 · 배 · 어깨 · 목 아래에서 늘어진 털 다발. 걸을 때 살짝 뒤로 쏠림.
    rnd = random.Random(21)

    def lock(x0, z0, L, w, y, mm, sway=0.06):
        ctrl = [(x0, z0), (x0 - sway * 0.3, z0 - L * 0.35), (x0 - sway * 0.7 + rnd.uniform(-0.01, 0.01), z0 - L * 0.7),
                (x0 - sway, z0 - L)]
        limb(ctrl, [w, w * 0.8, w * 0.5, 0.004], [w, w * 0.8, w * 0.5, 0.004],
             [w * 0.55, w * 0.45, w * 0.3, 0.004], mm, y=y, k=4, n=8, ex=2.0, name='lock')

    # 겹겹이 (위 줄은 짧게, 아래 줄은 무릎까지): 몸 전체가 털로 덮여 아래 가장자리가 들쭉날쭉
    if not B:
        rows = ((0.86, 26, 0.1, 0.16, 0.03), (0.66, 28, 0.14, 0.2, 0.032), (0.46, 30, 0.16, 0.24, 0.034),
                (0.26, 32, 0.2, 0.3, 0.034))   # (붙는 높이 비율, 수, 늘어진 길이 최소 · 최대, 너비)
    else:
        rows = ((0.7, 10, 0.14, 0.2, 0.06), (0.4, 12, 0.2, 0.3, 0.065))
    for r, (frac, cnt, L0, L1, w) in enumerate(rows):
        for i in range(cnt):
            x = -0.76 + 1.24 * (i + rnd.uniform(-0.35, 0.35)) / cnt
            bot = bot_of(body, x)
            topz = top_of(body, x)
            z0 = bot + (topz - bot) * frac
            L = rnd.uniform(L0, L1) + (0.12 if frac < 0.3 else 0.0)
            y = surf(body, x, z0, ex=2.3) + 0.015 - 0.004 * r
            lock(x, z0, L, w * rnd.uniform(0.8, 1.2), y, hair if (i + r) % 3 else hair2, sway=rnd.uniform(0.03, 0.08))
    # 목 아래 · 가슴 털 (턱 밑에서 무릎까지 늘어진 수염 같은 털)
    nb = 10 if not B else 4
    for i in range(nb):
        x = 0.36 + 0.3 * i / (nb - 1)
        z0 = 0.66 - 0.05 * i / (nb - 1)
        L = rnd.uniform(0.26, 0.36) if not B else 0.3
        lock(x, z0, L, 0.035 if not B else 0.06, -0.17 + 0.05 * i / nb, hair if i % 2 else hair2, sway=0.05)
    # 다리 윗부분 털 (가까운 다리 앞 · 뒤)
    if not B:
        for C, xs in ((FN, (0.16, 0.24, 0.31)), (HN, (-0.66, -0.58, -0.48))):
            for x in xs:
                lock(x, 0.5, rnd.uniform(0.18, 0.24), 0.03, -0.31, hair2, sway=0.04)
    # 먼 쪽 털 (배 아래 그늘 속으로 비침)
    for i in range(14 if not B else 5):
        x = -0.7 + 1.1 * i / (13 if not B else 4)
        lock(x, bot_of(body, x) + 0.1, rnd.uniform(0.2, 0.28), 0.035 if not B else 0.06, 0.15, hairf, sway=0.05)
    # 정수리 · 어깨 혹 위 거친 털 (짧게 곧추섬)
    nt = 40 if not B else 0
    for i in range(nt):
        t = i / (nt - 1)
        if t < 0.3:
            x = 0.66 - t / 0.3 * 0.24
            top = top_of(head, x)
        else:
            x = 0.42 - (t - 0.3) / 0.7 * 1.0
            top = top_of(body, x)
        h = rnd.uniform(0.035, 0.06)
        strand([(x, -0.02, top - 0.025), (x - h * 0.8, -0.02, top + h * 0.25), (x - h * 1.5, -0.02, top + h * 0.05)],
               0.008, hair, name='crest')


def arm_c_mammoth():
    caption('Elephas primigenius.', 'Pl. LXXX.', '1.')
    mammoth()
    ground_strip('mm_ground', 1.35 if not BOARD else 1.15, wash='sepia', x=0.15)


WEAPONS.update({'arm_c_mammoth': (arm_c_mammoth, (0, 0), NAVY)})


# ------------------------------------------------------------------ 황제펭귄 (Aptenodytes forsteri) — 배로 미끄러지는 (터보건) 옆모습
# 몸길이 약 1.2. 배를 얼음에 대고 누워 머리를 앞으로 쳐들고, 지느러미 날개는 뒤 · 옆으로 펴고, 발로 얼음을 밀어냄.
# 몸은 앞 1/3 이 가장 두툼한 방추형, 꼬리 깃은 짧고 뻣뻣. 등은 짙은 청회색, 머리 · 턱은 검정, 귀 무늬 노랑.
def penguin_slide(B=BOARD):
    white = mat('pg_white', 'bone', tone=0.97, soft=True, flat=0.7, axis=(1.0, 0.0, 0.35))
    back = mat('pg_back', 'slate', tone=-0.1, soft=True, axis=(1.0, 0.0, 0.3), cross=0.45)
    black = mat('pg_black', 'umber', tone=-0.35, soft=True, axis=(1.0, 0.0, 0.5), cross=0.3)
    gold = mat('pg_gold', 'gamboge', tone=0.85, soft=True, axis=(0.4, 0.0, 1.0))
    bill = mat('pg_bill', 'umber', tone=0.2, soft=True, axis=(0.2, 0.0, 1.0))
    billp = mat('pg_billp', 'rust', tone=0.8, soft=True)
    foot = mat('pg_foot', 'umber', tone=0.15, soft=True, axis=(0.2, 0.0, 1.0))
    eye = mat('pg_eye', 'umber', ink=1.0)
    # 몸 (꼬리 -> 목)
    X = [-0.64, -0.56, -0.44, -0.28, -0.08, 0.12, 0.28, 0.4, 0.48]
    T = [0.13, 0.17, 0.235, 0.305, 0.35, 0.36, 0.34, 0.305, 0.3]
    Bt = [0.11, 0.085, 0.045, 0.016, 0.005, 0.006, 0.028, 0.07, 0.125]
    Wd = [0.012, 0.05, 0.12, 0.19, 0.23, 0.235, 0.21, 0.165, 0.13]
    sec = []
    ribbon(list(zip(X, T)), list(zip(X, Bt)), Wd, white, name='body', secs=sec)
    cloak = ribbon([(x, t + 0.006) for x, t in zip(X, T)], [(x, b - 0.006) for x, b in zip(X, Bt)],
                   [w + 0.008 for w in Wd], back, name='cloak')
    keep_above(cloak, (0.0, 0.0, 0.2), (-0.14, 0.0, 1.0))
    # 머리 (검정): 목을 앞으로 뻗고 머리를 조금 쳐듦
    HX = [0.42, 0.49, 0.56, 0.62, 0.67, 0.7]
    HT = [0.32, 0.37, 0.395, 0.395, 0.375, 0.345]
    HB = [0.14, 0.175, 0.22, 0.255, 0.28, 0.3]
    HW = [0.13, 0.12, 0.11, 0.095, 0.075, 0.045]
    head = []
    ribbon(list(zip(HX, HT)), list(zip(HX, HB)), HW, black, name='head', secs=head)
    # 목 옆 귀 무늬 (노랑, 눈 뒤에서 목 아래로 번짐) + 목 앞 흰 턱받이
    egg((0.54, surf(head, 0.54, 0.26) - 0.004, 0.25), 0.065, 0.02, 0.035, gold, name='ear')
    if not B:
        egg((0.47, surf(head, 0.47, 0.2) - 0.002, 0.19), 0.05, 0.02, 0.03, gold, name='ear2')
    # 부리: 길고 살짝 아래로 굽음, 아래 부리 옆에 주황 띠
    limb([(0.68, 0.33), (0.76, 0.316), (0.84, 0.293), (0.9, 0.266)], [0.028, 0.022, 0.014, 0.004],
         [0.022, 0.018, 0.012, 0.004], [0.03, 0.022, 0.014, 0.004], bill, k=4, n=10, name='bill')
    if not B:
        limb([(0.69, 0.311), (0.77, 0.298), (0.84, 0.28)], [0.008, 0.007, 0.004], [0.008, 0.006, 0.003],
             0.012, billp, y=-0.018, k=4, n=8, name='mandible')
    ey = surf(head, 0.61, 0.345)
    egg((0.61, ey, 0.345), 0.016 if not B else 0.024, 0.008, 0.012 if not B else 0.018, eye, rings=6, n=8,
        name='eye')
    # 지느러미 날개: 어깨에서 뒤 · 위로 펴서 균형 (넓은 뿌리, 가는 끝, 앞 가장자리 두툼)
    limb([(0.24, 0.27), (0.1, 0.32), (-0.04, 0.36), (-0.16, 0.38), (-0.24, 0.385)],
         [0.035, 0.04, 0.035, 0.025, 0.006], [0.03, 0.035, 0.03, 0.02, 0.006],
         [0.018, 0.016, 0.014, 0.01, 0.004], black, y=0.24, k=4, n=10, name='flipper')
    limb([(0.26, 0.2), (0.14, 0.15), (0.0, 0.1), (-0.12, 0.06), (-0.2, 0.035)],
         [0.04, 0.045, 0.04, 0.028, 0.008], [0.03, 0.035, 0.03, 0.02, 0.006],
         [0.018, 0.016, 0.014, 0.01, 0.004], back, y=-0.27, k=4, n=10, name='flipper')
    # 꼬리 깃 (뻣뻣한 쐐기)
    limb([(-0.6, 0.12), (-0.68, 0.11), (-0.74, 0.105)], [0.02, 0.014, 0.003], [0.015, 0.01, 0.003],
         [0.03, 0.02, 0.005], black, k=3, n=8, name='tail')
    # 발: 뒤로 뻗어 얼음을 밂 (가까운 발 · 먼 발), 발가락 셋 + 발톱
    for dy, mm in ((0.07, foot), (-0.08, foot)):
        limb([(-0.46, 0.06), (-0.56, 0.035), (-0.63, 0.022)], [0.025, 0.02, 0.016], [0.025, 0.02, 0.016],
             0.025, mm, y=dy, k=4, n=10, name='leg')
        for oy, L in ((-0.022, 0.07), (0.0, 0.085), (0.022, 0.065)):
            limb([(-0.62, 0.022), (-0.62 - L * 0.6, 0.016), (-0.62 - L, 0.012)], [0.012, 0.01, 0.004],
                 [0.01, 0.008, 0.003], [0.014, 0.01, 0.004], mm, y=dy + oy, k=3, n=8, name='toe')
    # 앞가슴에 튀는 얼음 가루
    ice = mat('pg_ice', 'verdigris', tone=0.9, axis=(0.3, 0.0, 1.0), cross=1.0)
    rnd = random.Random(7)
    for k in range(7 if not B else 3):
        x = 0.42 + rnd.uniform(0.0, 0.3)
        z = 0.02 + rnd.uniform(0.0, 0.12)
        s = rnd.uniform(0.02, 0.045) * (1.5 if B else 1.0)
        prism([(x, z), (x + s, z + s * 0.4), (x + s * 0.4, z + s * 1.1)], 0.015, ice, y=-0.24, bevel=0.0,
              name='shard')


def floe(w, x=0.0, z=-0.02, trail=True):
    ice = mat('pg_floe', 'slate', tone=0.82, axis=(1.0, 0.0, 0.12), cross=1.0)
    prism([(x - w, z), (x - w * 0.94, z - 0.07), (x + w * 0.88, z - 0.08), (x + w, z - 0.01), (x + w * 0.6, z + 0.015),
           (x - w * 0.4, z + 0.015)], 0.5, ice, y=0.05, bevel=0.0, name='floe')
    if trail and not BOARD:
        # 미끄러진 자국 (얼음 위 가는 홈 줄)
        groove = mat('pg_groove', 'slate', ink=0.55)
        for k, dz in enumerate((0.0, 0.006)):
            ob = tube([(x - w * 0.9, -0.22, z + 0.016 + dz), (x + w * 0.1, -0.22, z + 0.016 + dz)], 0.0035, groove,
                      n=4, name='groove')
            ob['noline'] = True


def arm_penguin():
    caption('Aptenodytes forsteri.', 'Pl. LXVI.', '1. 2. 3.')
    if BOARD:
        # 판 컷: 가슴을 조금 들어 (지느러미로 밀며) 실루엣을 덜 납작하게
        b = _snap(); penguin_slide()
        place(b, Matrix.Translation(Vector((-0.6, 0, 0.05))) @ Matrix.Rotation(math.radians(-9), 4, 'Y')
              @ Matrix.Translation(Vector((0.6, 0, -0.05))))
        floe(0.8, x=-0.05, trail=False)
    else:
        group(penguin_slide, (((0.05, 0.0, 0.52), 1.0, 0, 0), ((-0.62, 0.0, -0.3), 0.62, 0, 0),
                              ((0.62, 0.0, -0.3), 0.62, 0, 0)))
        floe(0.9, x=-0.05, z=0.5)
        floe(0.6, x=-0.66, z=-0.32)
        floe(0.6, x=0.66, z=-0.32)


WEAPONS.update({'arm_penguin': (arm_penguin, (0, 0), NAVY)})


# ------------------------------------------------------------------ 백상아리 (Carcharodon carcharias) — 블로흐 (Bloch) 식 어류 도판, 옆모습
# 몸길이 2.0 (주둥이 +1.0 · 꼬리 끝 -1.15). 원뿔 주둥이 · 가장 굵은 곳은 첫 등지느러미 아래 · 가는 꼬리자루 + 옆 용골,
# 거의 대칭인 초승달 꼬리, 큰 낫 모양 가슴지느러미, 아가미 틈 다섯, 검은 눈, 입을 벌려 위 · 아래 이빨.
# 등은 회청, 배는 흰색 (경계가 들쭉날쭉).
def shark(B=BOARD):
    skin = mat('sk_skin', 'slate', tone=0.6, soft=True, stip=0.3, axis=(1.0, 0.0, 0.18))
    belly = mat('sk_belly', 'bone', tone=0.97, soft=True, flat=0.55, axis=(1.0, 0.0, 0.18))
    fin = mat('sk_fin', 'slate', tone=0.48, soft=True, axis=(1.0, 0.0, 0.5))
    finf = mat('sk_finf', 'slate', tone=0.32, soft=True, axis=(1.0, 0.0, 0.5))
    jawm = mat('sk_jaw', 'bone', tone=0.85, soft=True, axis=(1.0, 0.0, 0.3))
    gill = mat('sk_gill', 'umber', ink=0.8)
    mouth = mat('sk_mouth', 'umber', tone=0.12)
    gum = mat('sk_gum', 'rose', tone=0.6, soft=True)
    tooth = mat('sk_tooth', 'bone', tone=0.98, cross=1.0)
    eye = mat('sk_eye', 'umber', ink=1.0)
    # 몸 (꼬리자루 -> 주둥이): 위 = 등, 아래 = 배 · 위턱
    X = [-0.86, -0.76, -0.62, -0.45, -0.25, -0.02, 0.2, 0.4, 0.56, 0.7, 0.82, 0.92, 0.98, 1.01]
    T = [0.06, 0.07, 0.1, 0.155, 0.22, 0.27, 0.285, 0.27, 0.235, 0.19, 0.14, 0.095, 0.06, 0.035]
    Bt = [0.0, -0.01, -0.035, -0.08, -0.14, -0.18, -0.19, -0.17, -0.14, -0.115, -0.08, -0.045, -0.01, 0.015]
    Wd = [0.035, 0.045, 0.065, 0.1, 0.14, 0.18, 0.19, 0.18, 0.15, 0.12, 0.09, 0.06, 0.035, 0.01]
    body = []
    ribbon(list(zip(X, T)), list(zip(X, Bt)), Wd, belly, name='body', secs=body)
    # 짙은 등 (흰 배와 날카롭게 갈림: 입꼬리에서 꼬리자루로 조금씩 올라감)
    cloak = ribbon([(x, t + 0.005) for x, t in zip(X, T)], [(x, b - 0.005) for x, b in zip(X, Bt)],
                   [w + 0.006 for w in Wd], skin, name='cloak')
    keep_above(cloak, (0.55, 0.0, -0.085), (0.09, 0.0, 1.0))
    # 꼬리자루 옆 용골 (납작한 이랑)
    limb([(-0.6, 0.035), (-0.74, 0.035), (-0.86, 0.035)], [0.012, 0.016, 0.01], [0.012, 0.016, 0.01],
         [0.075, 0.06, 0.045], fin, k=3, n=10, name='keel')
    # 아래턱 (벌림): 경첩 (0.52, -0.13) 에서 앞으로, 조금 내려옴
    JX = [0.5, 0.6, 0.7, 0.79, 0.85, 0.88]
    JT = [-0.12, -0.135, -0.15, -0.165, -0.175, -0.18]
    JB = [-0.19, -0.2, -0.21, -0.215, -0.212, -0.205]
    ribbon(list(zip(JX, JT)), list(zip(JX, JB)), [0.13, 0.115, 0.095, 0.07, 0.05, 0.03], jawm, name='jaw')
    prism([(0.52, -0.115), (0.86, -0.05), (0.88, -0.17), (0.56, -0.13)], 0.14, mouth, y=0.0, bevel=0.0, name='mouth')
    if not B:
        # 위턱 잇몸 (앞으로 내민 분홍 턱) + 세모 이빨 (위 넓게 · 아래 가늘게)
        limb([(0.6, -0.1), (0.72, -0.078), (0.84, -0.05)], [0.012, 0.012, 0.008], [0.014, 0.014, 0.01],
             [0.1, 0.08, 0.05], gum, k=3, n=10, name='gum')
        for k in range(7):
            x = 0.62 + k * 0.035
            z = -0.112 + (x - 0.6) * 0.27
            Lt = 0.04 - k * 0.002
            prism([(x - 0.015, z), (x + 0.015, z), (x + 0.002, z - Lt)], 0.012, tooth,
                  y=surf(body, x, z) + 0.03, bevel=0.0, name='tooth')
        for k in range(6):
            x = 0.6 + k * 0.042
            z = -0.135 - (x - 0.5) / 0.38 * 0.045
            prism([(x - 0.01, z), (x + 0.01, z), (x + 0.002, z + 0.034)], 0.012, tooth, y=-0.1 + k * 0.01,
                  bevel=0.0, name='tooth')
        # 아가미 틈 다섯 (뒤로 갈수록 짧게, 살짝 휨)
        for k in range(5):
            x = 0.42 - k * 0.055
            z0, z1 = 0.12 - k * 0.006, -0.12 + k * 0.01
            pts = [(x + 0.012, surf(body, x + 0.012, z0), z0), (x - 0.008, surf(body, x - 0.008, (z0 + z1) / 2),
                   (z0 + z1) / 2), (x + 0.004, surf(body, x + 0.004, z1), z1)]
            strand(pts, 0.007, gill, r1=0.004, name='gill', line=False)
        # 옆줄 · 콧구멍
        lat = [(x, surf(body, x, z) - 0.002, z) for x, z in ((0.55, 0.13), (0.3, 0.1), (0.0, 0.075), (-0.3, 0.06),
                                                              (-0.6, 0.045))]
        strand(lat, 0.0035, gill, r1=0.0025, name='lat', line=False)
        egg((0.93, surf(body, 0.93, 0.01), 0.005), 0.016, 0.008, 0.006, eye, rings=5, n=8, name='naris')
    else:
        for k in range(3):
            x = 0.4 - k * 0.08
            strand([(x, surf(body, x, 0.1), 0.1), (x - 0.01, surf(body, x - 0.01, -0.1), -0.1)], 0.014, gill,
                   r1=0.012, name='gill', line=False)
    ey = surf(body, 0.8, 0.06)
    egg((0.8, ey, 0.06), 0.022 if not B else 0.03, 0.01, 0.02 if not B else 0.028, eye, rings=6, n=10, name='eye')
    # 지느러미: A = 앞 가장자리, B = 뒷 가장자리 (뿌리 -> 끝)
    # 첫 등지느러미: 곧은 앞 가장자리, 오목한 뒷 가장자리, 아래 뒤 끝이 떨어짐
    ribbon([(0.22, 0.26), (0.14, 0.38), (0.06, 0.5), (-0.02, 0.62), (-0.07, 0.7)],
           [(-0.14, 0.23), (-0.12, 0.3), (-0.1, 0.42), (-0.085, 0.56), (-0.07, 0.7)],
           [0.035, 0.025, 0.016, 0.009, 0.003], fin, k=4, n=12, name='dorsal')
    # 가슴지느러미 (가까운 것 · 먼 것): 낫 모양, 아래 · 뒤로
    for dy, mm, sc in ((0.17, finf, 0.9), (-0.17, fin, 1.0)):
        A = [(0.38, -0.12), (0.32, -0.24), (0.22, -0.36), (0.08, -0.46), (-0.04, -0.52)]
        Bb = [(0.22, -0.1), (0.18, -0.18), (0.1, -0.28), (0.02, -0.4), (-0.04, -0.52)]
        A = [(0.3 + (p[0] - 0.3) * sc, -0.11 + (p[1] + 0.11) * sc) for p in A]
        Bb = [(0.3 + (p[0] - 0.3) * sc, -0.11 + (p[1] + 0.11) * sc) for p in Bb]
        ribbon(A, Bb, [0.03, 0.022, 0.015, 0.009, 0.003], mm, y=dy, k=4, n=12, name='pectoral')
    # 배지느러미 · 둘째 등지느러미 · 뒷지느러미 (작게)
    ribbon([(-0.4, -0.11), (-0.45, -0.17), (-0.52, -0.22)], [(-0.5, -0.07), (-0.52, -0.14), (-0.52, -0.22)],
           [0.02, 0.012, 0.003], fin, y=-0.06, k=3, n=10, name='pelvic')
    ribbon([(-0.6, 0.1), (-0.63, 0.15), (-0.67, 0.18)], [(-0.68, 0.075), (-0.68, 0.12), (-0.67, 0.18)],
           [0.012, 0.008, 0.002], fin, k=3, n=8, name='dorsal2')
    ribbon([(-0.62, -0.03), (-0.65, -0.08), (-0.69, -0.11)], [(-0.7, -0.01), (-0.7, -0.06), (-0.69, -0.11)],
           [0.012, 0.008, 0.002], fin, k=3, n=8, name='anal')
    # 꼬리: 초승달 (위 잎이 조금 김), 가운데 오목
    ribbon([(-0.82, 0.07), (-0.92, 0.19), (-1.02, 0.33), (-1.1, 0.47), (-1.14, 0.54)],
           [(-0.9, 0.02), (-0.97, 0.11), (-1.04, 0.24), (-1.1, 0.4), (-1.14, 0.54)],
           [0.035, 0.026, 0.017, 0.01, 0.003], fin, k=4, n=12, name='caudal')
    ribbon([(-0.82, 0.0), (-0.9, -0.1), (-0.98, -0.22), (-1.05, -0.33), (-1.08, -0.39)],
           [(-0.9, 0.03), (-0.96, -0.05), (-1.01, -0.15), (-1.05, -0.28), (-1.08, -0.39)],
           [0.035, 0.026, 0.017, 0.01, 0.003], fin, k=4, n=12, name='caudal')


def arm_su_shark():
    caption('Carcharodon carcharias.', 'Pl. XXXIV.', '1. 2.')
    shark()
    if not BOARD:
        b = _snap(); shark(); place(b, M_of((-0.15, 0.0, -1.05), 0.55, ry=8), local=True)


WEAPONS.update({'arm_su_shark': (arm_su_shark, (0, 0), NAVY)})


# ================================================================== 공격 그림 (12-07): 독 포자밭에 흩어 심는 독버섯 한 송이
def atk_flowers():
    """광대버섯 (Amanita muscaria) 한 송이 세운 옆모습: 밑동 (주머니) 이 아래 · 갓이 위, 세로로 긴.
    arm_f_flowers 와 같은 재질 (카민 담채 갓 · 뼈빛 대 · 흰 사마귀 · 담황 주름), 흙 · 풀 없이 버섯만."""
    cap = mat('mu_cap', 'carmine', tone=0.62, soft=True, stip=0.7, axis=(1.0, 0.3, 0.5))
    stem = mat('mu_stem', 'bone', tone=0.9, soft=True, axis=(0, 0.2, 1.0), cross=1.0)
    wart = mat('mu_wart', 'bone', tone=1.0, rim=0.1, cross=1.0)
    gill = mat('mu_gill', 'gamboge', tone=0.7, axis=(1, 0, 0.0), cross=1.0)
    mushroom((0.0, 0.0, 0.0), 0.54, 0.40, 1.30, 0.09, cap, stem, wart, tilt=0, nw=13, gill=gill, seed=11, B=True)


WEAPONS.update({'atk_flowers': (atk_flowers, (0, 0), NAVY)})


# ===================================================================== 12-07 2차 공통 연출 (판 컷: 대상만, 투명 배경)
# 이 그림체 무기가 낸 탄 · 광선 · 폭발 · 연기 · 충격 고리. 동판 조각선 + 옅은 수채 + 갈색 잉크 윤곽.
# 판 후처리가 오린 둘레 안 갇힌 틈을 종이로 메우므로 고리는 네 조각 (사이 틈) 으로 끊어 가운데가 비게 한다.
def _fx_ball(c, r, m, sq=(1.0, 1.0, 1.0), n=22, name='puff'):
    secs = []
    k = 12
    for i in range(k + 1):
        a = math.pi * i / k
        x = c[0] - r * sq[0] * math.cos(a)
        rr = max(1e-3, r * math.sin(a))
        secs.append(((x, c[1], c[2]), rr * sq[1], rr * sq[2]))
    return loft(secs, m, n=n, smooth=True, name=name, axis='X')


# ------------------------------------------------------------------ 탄: 납 탄알 (오자이브 머리 오른쪽, 둘레 감는 조각선) + 뒤 가는 바람 획 셋
def fx_shot_natural():
    lead = mat('fx_lead', 'slate', tone=0.62, axis=(1.0, 0.0, 0.0), cross=0.7)
    loft([((-0.42, 0, 0), 0.17, 0.17), ((-0.34, 0, 0), 0.21, 0.21), ((0.1, 0, 0), 0.21, 0.21), ((0.32, 0, 0), 0.18, 0.18),
          ((0.48, 0, 0), 0.11, 0.11), ((0.57, 0, 0), 0.04, 0.04), ((0.6, 0, 0), 0.01, 0.01)], lead, n=24, smooth=True,
         name='shot')
    wind = mat('fx_wind', 'none', tone=0.4, cross=1.0)
    for z, L in ((0.12, 0.34), (0.0, 0.5), (-0.12, 0.3)):
        tube([(-0.46, 0.02, z), (-0.46 - L * 0.5, 0.02, z + 0.01), (-0.46 - L, 0.02, z + 0.03)],
             [0.035, 0.022, 0.006], wind, n=8, name='wind')


# ------------------------------------------------------------------ 광선: 빛살 띠 (가운데 종이빛 심, 위아래로 조각선이 짙어짐, 담황 칠), 좌우는 잘린 끝
def fx_beam_natural():
    ray = mat('fx_ray', 'gamboge', tone=0.93, axis=(0.0, 0.0, 1.0), cross=0.9, rim=2.8, flat=0.9)
    loft([((-1.2, 0, 0), 0.3, 0.3), ((1.2, 0, 0), 0.3, 0.3)], ray, n=32, smooth=True, name='ray')


# ------------------------------------------------------------------ 폭발: 뒤 연기 덩이 (갈색 점각) + 붉은 불 혀 + 앞 종이빛 담황 심
def fx_boom_natural():
    smoke = mat('fx_bsm', 'sepia', tone=0.55, stip=0.7, soft=True, axis=(0.6, 0.2, 1.0))
    fire = mat('fx_bfire', 'rust', tone=0.78, axis=(1.0, 0.3, 0.2), cross=0.85)
    core = mat('fx_bcore', 'gamboge', tone=1.0, rim=0.15, cross=1.0, flat=0.5)
    rnd = random.Random(17)
    # 연기: 고르지 않게 부푼 덩이 (위로 더 솟음)
    for k, (a, d, r) in enumerate(((15, 0.55, 0.36), (62, 0.62, 0.42), (105, 0.7, 0.38), (150, 0.55, 0.3),
                                   (200, 0.5, 0.26), (250, 0.42, 0.24), (300, 0.5, 0.3), (340, 0.6, 0.28))):
        ra = math.radians(a)
        _fx_ball((math.cos(ra) * d, 0.3 + 0.02 * k, math.sin(ra) * d * 1.05 + 0.06), r, smoke,
                 sq=(1.0, 0.8, 0.9), name='bpuff')
    # 불 혀: 길이 · 폭 · 휨이 제각각인 날카로운 불꽃 (꽃잎처럼 고르지 않게)
    for i in range(13):
        a = math.radians(i * 360 / 13 + rnd.uniform(-10, 10))
        L = rnd.uniform(0.62, 1.12)
        w = rnd.uniform(0.07, 0.12)
        bend = rnd.uniform(-0.25, 0.25)
        ca, sa = math.cos(a), math.sin(a)
        nx, nz = -sa, ca
        mx, mz = ca * (0.3 + L) * 0.55 + nx * bend * L * 0.3, sa * (0.3 + L) * 0.55 + nz * bend * L * 0.3
        hull([(ca * 0.25 + nx * w, -0.05, sa * 0.25 + nz * w), (ca * 0.25 - nx * w, -0.05, sa * 0.25 - nz * w),
              (mx + nx * w * 0.6, -0.05, mz + nz * w * 0.6), (mx - nx * w * 0.6, -0.05, mz - nz * w * 0.6),
              (ca * 0.25, -0.12, sa * 0.25), (mx, -0.1, mz)], fire, name='tongue')
        tx, tz = ca * L + nx * bend * L * 0.6, sa * L + nz * bend * L * 0.6
        hull([(mx + nx * w * 0.6, -0.05, mz + nz * w * 0.6), (mx - nx * w * 0.6, -0.05, mz - nz * w * 0.6),
              (tx, -0.05, tz), (mx, -0.1, mz)], fire, name='tip')
    # 튀는 돌 조각 (갈색 깎은 덩이)
    grit = mat('fx_bgrit', 'umber', tone=0.45, cross=0.6)
    for k, a in enumerate((35, 130, 205, 290)):
        ra = math.radians(a)
        hull([(math.cos(ra) * 1.15 + rnd.uniform(-0.07, 0.07), rnd.uniform(-0.05, 0.05),
               math.sin(ra) * 1.15 + rnd.uniform(-0.07, 0.07)) for _ in range(7)], grit, name='grit')
    _fx_ball((0, -0.25, 0), 0.32, core, name='core')


# ------------------------------------------------------------------ 연기: 점각 친 잿빛 덩이 넷 (슬레이트 담채)
def fx_smoke_natural():
    sm = mat('fx_sm', 'slate', tone=0.78, stip=0.8, soft=True, axis=(0.6, 0.2, 1.0))
    for k, (x, z, r) in enumerate(((-0.42, -0.1, 0.42), (0.4, -0.14, 0.38), (0.0, 0.24, 0.5), (0.52, 0.3, 0.28))):
        _fx_ball((x, 0.05 * k, z), r, sm, name='puff')


# ------------------------------------------------------------------ 충격 고리: 위에서 본 물결 고리 네 조각 (둘레 감는 조각선 + 세피아 칠, 끝이 가늘게)
def fx_ring_natural():
    rm = mat('fx_ring', 'sepia', tone=0.7, axis=(0.0, 1.0, 0.0), cross=0.9, rim=0.5)
    for a0 in (10, 100, 190, 280):
        n = 16
        a1 = a0 + 79
        pts = [(math.cos(math.radians(a0 + (a1 - a0) * i / n)) * 0.93, 0.0,
                math.sin(math.radians(a0 + (a1 - a0) * i / n)) * 0.93) for i in range(n + 1)]
        rr = [0.065 * min(1.0, 0.55 + 2.6 * min(i, n - i) / n) for i in range(n + 1)]
        tube(pts, rr, rm, n=10, name='ringarc')


WEAPONS.update({
    'fx_shot_natural': (fx_shot_natural, (0, 0), NAVY),
    'fx_beam_natural': (fx_beam_natural, (0, 0), NAVY),
    'fx_boom_natural': (fx_boom_natural, (0, 0), NAVY),
    'fx_smoke_natural': (fx_smoke_natural, (0, 0), NAVY),
    'fx_ring_natural': (fx_ring_natural, (0, 0), NAVY),
})
