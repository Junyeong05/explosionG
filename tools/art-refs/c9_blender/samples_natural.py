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
