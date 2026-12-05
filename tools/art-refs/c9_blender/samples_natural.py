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


# ------------------------------------------------------------------ 줄무늬 하이에나 (Hyaena striata)
def hyena(B=BOARD):
    fur = mat('hy_fur', 'ochre', tone=0.66, soft=True, stip=0.6, axis=(0.1, 0.2, 1.0))
    furd = mat('hy_furd', 'ochre', tone=0.5, soft=True, axis=(0.1, 0.2, 1.0))
    mane = mat('hy_mane', 'umber', tone=0.35, axis=(1.0, 0.0, 0.25))
    strp = mat('hy_strp', 'umber', ink=0.75)
    nose = mat('hy_nose', 'umber', tone=0.3, soft=True)
    eye = mat('hy_eye', 'umber', ink=1.0)
    # 몸: 높은 어깨 · 낮은 엉덩이
    S = [(-0.78, 0.13, 0.15, 0.66), (-0.6, 0.19, 0.22, 0.7), (-0.3, 0.21, 0.25, 0.76), (0.0, 0.22, 0.28, 0.83),
         (0.28, 0.21, 0.31, 0.9), (0.45, 0.17, 0.26, 0.98)]
    loft([((x, 0, zc), ry, rz) for x, ry, rz, zc in S], fur, n=16, axis='X', smooth=True, name='body')
    loft([((0.4, 0, 1.0), 0.15, 0.2), ((0.6, 0, 1.08), 0.12, 0.15), ((0.74, 0, 1.12), 0.11, 0.13)], fur, n=14,
         axis='X', smooth=True, name='neck')
    egg((0.86, 0.0, 1.1), 0.17, 0.13, 0.14, furd, name='head')
    loft([((0.92, 0, 1.06), 0.09, 0.1), ((1.08, 0, 1.0), 0.065, 0.07), ((1.18, 0, 0.98), 0.05, 0.05)], nose, n=12,
         axis='X', smooth=True, name='muzzle')
    egg((0.93, -0.11, 1.15), 0.025, 0.01, 0.018, eye, rings=6, n=8, name='eye')
    for dy in (-0.05, 0.06):
        prism([(0.74, 1.18), (0.76, 1.42), (0.86, 1.36), (0.86, 1.2)], 0.05, furd, y=dy, bevel=0.0, name='ear')
    # 갈기 (목에서 등 가운데까지 곧추선 검은 털)
    crest = [(0.82, 1.2)]
    for i in range(14):
        t = i / 13
        x = 0.78 - t * 1.25
        z = 1.22 - t * 0.3 + (0.17 if i % 2 == 0 else 0.08) * (1 - t * 0.6)
        crest.append((x, z))
    crest += [(-0.5, 0.9), (0.0, 1.02), (0.4, 1.14), (0.7, 1.18)]
    prism(crest, 0.05, mane, y=0.0, bevel=0.0, name='mane')
    prism(crest, 0.02, mane, y=-0.16, bevel=0.0, name='mane_n')
    # 다리 (먼 쪽 짙게)
    for dy, mm in ((0.12, furd), (-0.13, fur)):
        p = spline([(0.36, dy, 0.82), (0.4, dy, 0.42), (0.38, dy, 0.2), (0.42, dy, 0.03)], 4)
        tube(p, [max(0.04, 0.085 - 0.012 * i) for i in range(len(p))], mm, name='fleg')
        p = spline([(-0.58, dy, 0.66), (-0.66, dy, 0.38), (-0.74, dy, 0.18), (-0.66, dy, 0.03)], 4)
        tube(p, [max(0.04, 0.1 - 0.015 * i) for i in range(len(p))], mm, name='hleg')
        egg((0.46, dy, 0.03), 0.06, 0.05, 0.03, mm, rings=6, n=10, name='paw')
        egg((-0.62, dy, 0.03), 0.06, 0.05, 0.03, mm, rings=6, n=10, name='paw')
    # 꼬리 (털 많은 붓)
    tube(spline([(-0.76, 0, 0.72), (-0.86, 0, 0.6), (-0.92, 0, 0.42), (-0.94, 0, 0.3)], 4),
         [0.05, 0.07, 0.08, 0.085, 0.08, 0.075, 0.065, 0.05, 0.035, 0.02, 0.01, 0.005, 0.003], mane, name='tail')
    # 옆구리 줄무늬 (몸 겉에 그린 먹 띠)
    ns = 6 if not B else 4
    for k in range(ns):
        t = k / (ns - 1)
        x = 0.25 - 0.85 * t
        zc = 0.83 - 0.15 * t + 0.02
        rz = 0.25 - 0.08 * t
        pts = []
        for j in range(6):
            u = -0.6 + 1.1 * j / 5
            pts.append((x - 0.07 * u, -0.215 + 0.06 * u * u, zc + u * rz))
        ob = tube(pts, 0.018 if not B else 0.035, strp, n=5, name='stripe')
        ob['noline'] = True
    if not B:
        for z in (0.45, 0.33, 0.21):
            for x in (0.4, -0.7):
                ob = tube([(x - 0.06, -0.19, z), (x + 0.06, -0.19, z - 0.02)], 0.012, strp, n=4, name='legstripe')
                ob['noline'] = True


def arm_su_pigs():
    caption('Hyaena striata.', 'Pl. XLII.', '1.')
    hyena()
    moss = mat('hy_ground', 'olive', tone=0.55, stip=0.8, soft=True)
    egg((0.0, 0.05, -0.02), 1.15 if not BOARD else 0.95, 0.35, 0.07, moss, name='ground')
    if not BOARD:
        blade = mat('hy_blade', 'olive', tone=0.55, axis=(1, 0, 0.3))
        rnd = random.Random(4)
        for k in range(8):
            x = rnd.uniform(-1.1, 1.0)
            h = rnd.uniform(0.12, 0.24)
            slab([(x - 0.02, 0.03), (x + 0.02, 0.03), (x + rnd.uniform(-0.08, 0.08), h)], 0.01, blade, y=-0.3,
                 name='blade')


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
    'arm_su_pigs': (arm_su_pigs, (0, 0), NAVY),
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


# ------------------------------------------------------------------ 티라노사우루스 (Tyrannosaurus rex) — 성큼 걷는 옆모습
def rex(B=BOARD):
    skin = mat('dn_skin', 'olive', tone=0.56, soft=True, stip=0.55, axis=(0.15, 0.2, 1.0),
               split=[('ochre', (0.25, 0.0, -1.0), -0.72)])
    skind = mat('dn_skind', 'olive', tone=0.42, soft=True, axis=(0.15, 0.2, 1.0))
    jaw = mat('dn_jaw', 'ochre', tone=0.62, soft=True, stip=0.5, axis=(1.0, 0.1, 0.3))
    claw = mat('dn_claw', 'umber', tone=0.3)
    tooth = mat('dn_tooth', 'bone', tone=0.95, cross=1.0)
    mouth = mat('dn_mouth', 'carmine', tone=0.35)
    eye = mat('dn_eye', 'umber', ink=1.0)
    # 몸 (꼬리 끝 -> 목): 사선으로 기운 몸, 꼬리는 뒤로 곧게 뻗어 균형
    S = [(-1.62, 0.02, 0.03, 0.66), (-1.35, 0.05, 0.07, 0.72), (-1.0, 0.09, 0.12, 0.8), (-0.65, 0.15, 0.19, 0.88),
         (-0.35, 0.21, 0.27, 0.95), (-0.08, 0.25, 0.32, 0.98), (0.2, 0.24, 0.31, 1.03), (0.42, 0.19, 0.25, 1.12),
         (0.58, 0.14, 0.18, 1.24), (0.7, 0.13, 0.16, 1.33)]
    loft([((x, 0, zc), ry, rz) for x, ry, rz, zc in S], skin, n=16, axis='X', smooth=True, name='body')
    # 머리: 길고 깊은 주둥이 (위턱) + 살짝 벌린 아래턱
    loft([((0.64, 0, 1.4), 0.14, 0.17), ((0.8, 0, 1.44), 0.15, 0.19), ((0.98, 0, 1.43), 0.13, 0.16),
          ((1.16, 0, 1.38), 0.1, 0.12), ((1.3, 0, 1.34), 0.075, 0.08), ((1.36, 0, 1.33), 0.05, 0.05)],
         skin, n=14, axis='X', smooth=True, name='skull')
    loft([((0.7, 0, 1.28), 0.12, 0.09), ((0.9, 0, 1.22), 0.11, 0.07), ((1.1, 0, 1.16), 0.08, 0.05),
          ((1.24, 0, 1.13), 0.05, 0.035)], jaw, n=12, axis='X', smooth=True, name='jaw')
    # 입 안 (어두운 틈)
    prism([(0.76, 1.3), (1.3, 1.27), (1.22, 1.17), (0.78, 1.24)], 0.16, mouth, y=0.0, bevel=0.0, name='mouth')
    if not B:
        for k in range(7):
            x = 0.84 + k * 0.065
            zt = 1.285 - k * 0.006
            prism([(x - 0.018, zt), (x + 0.018, zt), (x + 0.004, zt - 0.06)], 0.02, tooth, y=-0.1, bevel=0.0,
                  name='tooth')
            if k < 6:
                zb = 1.2 - k * 0.012
                prism([(x + 0.01, zb), (x + 0.04, zb), (x + 0.03, zb + 0.045)], 0.02, tooth, y=-0.085, bevel=0.0,
                      name='tooth')
        # 눈 위 뿔 볏 · 콧구멍
        egg((0.79, -0.06, 1.58), 0.06, 0.05, 0.03, skind, rings=6, n=10, name='brow')
        egg((1.27, -0.07, 1.39), 0.02, 0.01, 0.012, eye, rings=6, n=8, name='nostril')
    egg((0.79, -0.135, 1.5), 0.03 if not B else 0.04, 0.012, 0.024 if not B else 0.03, eye, rings=6, n=8, name='eye')
    # 작은 앞다리 (두 손가락)
    for dy, mm in ((0.1, skind), (-0.15, skin)):
        p = spline([(0.4, dy, 1.0), (0.48, dy, 0.88), (0.56, dy, 0.86)], 4)
        tube(p, 0.035 if not B else 0.05, mm, name='arm')
        if not B:
            tube([(0.56, dy, 0.86), (0.6, dy, 0.82)], [0.014, 0.004], claw, n=5, name='finger')
    # 뒷다리: 가까운 다리는 앞으로 디딤, 먼 다리는 뒤로 차고 나감
    LEG = {-1: ((-0.12, 0.88), (0.12, 0.5), (-0.02, 0.18), (0.06, 0.03)),
           1: ((-0.26, 0.86), (-0.38, 0.48), (-0.68, 0.3), (-0.6, 0.05))}
    rad = [0.2, 0.19, 0.17, 0.14, 0.11, 0.09, 0.08, 0.07, 0.06, 0.055, 0.05, 0.045, 0.04]
    for side, dy, mm in ((1, 0.2, skind), (-1, -0.22, skin)):
        hip, knee, ank, foot = LEG[side]
        p = spline([(hip[0], dy, hip[1]), ((hip[0] + knee[0]) / 2 + 0.06, dy, (hip[1] + knee[1]) / 2),
                    (knee[0], dy, knee[1]), (ank[0], dy, ank[1]), (foot[0], dy, foot[1])], 4)
        tube(p, [rad[min(i, len(rad) - 1)] * (1.15 if B else 1.0) for i in range(len(p))], mm, n=10, name='leg')
        # 발가락 셋 (앞으로)
        for k, dz in enumerate((-0.04, 0.0, 0.04)):
            fx, fz = foot
            toe = [(fx, dy + dz, fz + 0.02), (fx + 0.13, dy + dz * 2.2, fz), (fx + 0.2, dy + dz * 2.6, fz - 0.015)]
            tube(toe, [0.04, 0.03, 0.012], claw if k == 1 else mm, n=6, name='toe')
    if not B:
        # 등줄기 작은 돌기 줄
        for k in range(10):
            x = 0.5 - k * 0.2
            j = min(range(len(S)), key=lambda i: abs(S[i][0] - x))
            egg((x, 0.0, S[j][3] + S[j][2] * 0.96), 0.035, 0.03, 0.03, skind, rings=6, n=8, name='scute')


def arm_dino():
    caption('Tyrannosaurus rex.', 'Pl. LXXII.', '1.')
    rex()
    ground_strip('dn_ground', 1.5 if not BOARD else 1.05, wash='ochre', x=-0.25)


# ------------------------------------------------------------------ 황제펭귄 (Aptenodytes forsteri) — 배로 미끄러짐
def penguin_slide(B=BOARD):
    white = mat('pg_white', 'bone', tone=0.95, soft=True, flat=0.6, axis=(1.0, 0.1, 0.25))
    black = mat('pg_black', 'umber', tone=-0.45, soft=True, axis=(1.0, 0.15, 0.3), cross=0.28)
    gold = mat('pg_gold', 'gamboge', tone=0.85, soft=True)
    bill = mat('pg_bill', 'umber', tone=0.3)
    billp = mat('pg_billp', 'rose', tone=0.75)
    eye = mat('pg_eye', 'umber', ink=1.0)
    S = [(-0.72, 0.04, 0.04, 0.16), (-0.55, 0.12, 0.1, 0.18), (-0.3, 0.21, 0.17, 0.2), (0.0, 0.25, 0.2, 0.22),
         (0.28, 0.23, 0.19, 0.24), (0.46, 0.17, 0.15, 0.28), (0.58, 0.13, 0.13, 0.34)]
    secs = [((x, 0, zc), ry, rz) for x, ry, rz, zc in S]
    loft(secs, white, n=16, axis='X', smooth=True, name='body')
    cloak = loft([(c, ry * 1.03, rz * 1.03) for c, ry, rz in secs], black, n=16, axis='X', smooth=True, name='cloak')
    keep_above(cloak, (0, 0, 0.23), (-0.22, 0, 1.0))
    # 머리 (검게) + 목 옆 노란 귀 무늬
    egg((0.7, 0, 0.42), 0.15, 0.115, 0.12, black, name='head')
    egg((0.6, -0.085, 0.33), 0.09, 0.05, 0.06, gold, name='ear')
    egg((0.66, 0.0, 0.32), 0.1, 0.1, 0.07, white, name='throat')
    # 부리: 길고 아래로 살짝 굽음, 아래 부리에 분홍 띠
    tube(spline([(0.8, 0, 0.43), (0.94, 0, 0.42), (1.06, 0, 0.38)], 3), [0.04, 0.03, 0.022, 0.016, 0.01, 0.006, 0.003],
         bill, n=8, name='bill')
    if not B:
        tube([(0.84, -0.02, 0.405), (0.98, -0.015, 0.385)], [0.016, 0.01], billp, n=6, name='mandible')
    egg((0.74, -0.1, 0.45), 0.018 if not B else 0.026, 0.01, 0.015 if not B else 0.022, eye, rings=6, n=8, name='eye')
    # 날개 (지느러미): 몸 옆에서 뒤 · 위로 뻗어 균형
    for dy in (-0.27, 0.27):
        prism([(0.22, 0.3), (0.12, 0.36), (-0.32, 0.56), (-0.4, 0.55), (-0.3, 0.46), (0.14, 0.26)],
              0.03, black, y=dy, bevel=0.0, name='flipper')
    # 발: 뒤로 끌림
    for dy in (-0.08, 0.08):
        tube([(-0.6, dy, 0.1), (-0.78, dy, 0.06), (-0.86, dy, 0.05)], [0.035, 0.03, 0.02], bill, n=6, name='foot')
    # 앞가슴에 튀는 얼음 조각
    ice = mat('pg_ice', 'verdigris', tone=0.88, axis=(0.3, 0.1, 1.0), cross=1.0)
    rnd = random.Random(7)
    for k in range(5 if not B else 2):
        x = 0.62 + rnd.uniform(0.0, 0.35)
        z = 0.03 + rnd.uniform(0.0, 0.12)
        s = rnd.uniform(0.03, 0.06) * (1.4 if B else 1.0)
        prism([(x, z), (x + s, z + s * 0.4), (x + s * 0.5, z + s * 1.2)], 0.02, ice, y=-0.2, bevel=0.0, name='shard')


def floe(w, x=0.0, z=-0.02):
    ice = mat('pg_floe', 'slate', tone=0.82, axis=(1.0, 0.1, 0.12), cross=1.0)
    prism([(x - w, z), (x - w * 0.92, z - 0.08), (x + w * 0.85, z - 0.09), (x + w, z - 0.01), (x + w * 0.6, z + 0.02),
           (x - w * 0.4, z + 0.02)], 0.5, ice, y=0.05, bevel=0.0, name='floe')


def arm_penguin():
    caption('Aptenodytes forsteri.', 'Pl. LXVI.', '1. 2. 3.')
    if BOARD:
        penguin_slide()
        floe(0.95)
    else:
        group(penguin_slide, (((0.0, 0.0, 0.42), 0.95, 0, 0), ((-0.74, 0.0, -0.4), 0.68, 0, 0),
                              ((0.74, 0.0, -0.4), 0.68, 0, 0)))
        floe(1.45, x=0.0, z=-0.42)


# ------------------------------------------------------------------ 백상아리 (Carcharodon carcharias) — 옆모습
def shark(B=BOARD):
    skin = mat('sk_skin', 'slate', tone=0.5, soft=True, axis=(0.15, 0.1, 1.0), stip=0.25,
               split=[('bone', (0.0, 0.0, -1.0), 0.02)])
    fin = mat('sk_fin', 'slate', tone=0.4, axis=(0.3, 0.1, 1.0))
    gill = mat('sk_gill', 'umber', ink=0.75)
    mouth = mat('sk_mouth', 'carmine', tone=0.35)
    tooth = mat('sk_tooth', 'bone', tone=0.98, cross=1.0)
    eye = mat('sk_eye', 'umber', ink=1.0)
    # 몸: 방추형, 뾰족한 원뿔 주둥이, 꼬리자루 가늘게
    S = [(-1.25, 0.025, 0.035, 0.1), (-1.05, 0.05, 0.07, 0.07), (-0.8, 0.1, 0.14, 0.04), (-0.45, 0.17, 0.24, 0.02),
         (-0.1, 0.21, 0.29, 0.0), (0.25, 0.2, 0.27, 0.0), (0.55, 0.15, 0.2, 0.02), (0.78, 0.09, 0.12, 0.04),
         (0.92, 0.04, 0.05, 0.05), (0.97, 0.01, 0.01, 0.05)]
    loft([((x, 0, zc), ry, rz) for x, ry, rz, zc in S], skin, n=16, axis='X', smooth=True, name='body')
    # 입: 주둥이 아래 초승 틈 (살짝 벌림)
    prism([(0.42, -0.14), (0.62, -0.1), (0.76, -0.05), (0.7, -0.12), (0.5, -0.2)], 0.24, mouth, y=0.0,
          bevel=0.0, name='mouth')
    if not B:
        for k in range(6):
            x = 0.48 + k * 0.045
            z = -0.135 + k * 0.014
            prism([(x - 0.014, z), (x + 0.014, z), (x + 0.0, z - 0.045)], 0.02, tooth, y=-0.1, bevel=0.0,
                  name='tooth')
        for k in range(5):
            x = 0.2 - k * 0.06
            ob = tube([(x + 0.02, -0.235, 0.1), (x - 0.01, -0.25, 0.0), (x, -0.235, -0.1)], 0.008, gill, n=4,
                      name='gill')
            ob['noline'] = True
        # 옆줄 (lateral line)
        ob = tube(spline([(0.55, -0.16, 0.11), (0.1, -0.215, 0.06), (-0.4, -0.18, 0.05), (-0.9, -0.08, 0.06)], 3),
                  0.004, gill, n=4, name='lat')
        ob['noline'] = True
    else:
        for k in range(3):
            x = 0.18 - k * 0.09
            ob = tube([(x + 0.02, -0.23, 0.08), (x, -0.23, -0.08)], 0.016, gill, n=4, name='gill')
            ob['noline'] = True
    egg((0.66, -0.11, 0.09), 0.025 if not B else 0.035, 0.01, 0.022 if not B else 0.03, eye, rings=6, n=8, name='eye')
    # 지느러미
    prism([(0.05, 0.22), (-0.12, 0.62), (-0.2, 0.64), (-0.2, 0.55), (-0.32, 0.2)], 0.05, fin, y=0.0, bevel=0.0,
          name='dorsal')
    prism([(0.2, -0.12), (0.05, -0.2), (-0.32, -0.56), (-0.24, -0.58), (-0.06, -0.38), (0.06, -0.24)], 0.04, fin,
          y=-0.18, bevel=0.0, name='pectoral')
    prism([(-0.55, -0.12), (-0.7, -0.28), (-0.74, -0.24), (-0.72, -0.1)], 0.03, fin, y=-0.05, bevel=0.0, name='pelvic')
    prism([(-0.72, 0.15), (-0.8, 0.26), (-0.85, 0.12)], 0.03, fin, y=0.0, bevel=0.0, name='dorsal2')
    prism([(-0.85, -0.05), (-0.92, -0.15), (-0.96, -0.04)], 0.03, fin, y=0.0, bevel=0.0, name='anal')
    # 꼬리: 위 잎이 긴 초승달
    prism([(-1.18, 0.08), (-1.48, 0.6), (-1.56, 0.62), (-1.42, 0.2), (-1.36, 0.06), (-1.46, -0.3), (-1.4, -0.32),
           (-1.18, 0.05)], 0.04, fin, y=0.0, bevel=0.0, name='tail')


def arm_su_shark():
    caption('Carcharodon carcharias.', 'Pl. XXXIV.', '1. 2.')
    shark()
    if not BOARD:
        b = _snap(); shark(); place(b, M_of((-0.2, 0.0, -1.05), 0.55, ry=6), local=True)


# ------------------------------------------------------------------ 매머드 (Elephas primigenius) — 복원도, 아주 무겁게
def mammoth(B=BOARD):
    hide = mat('mm_hide', 'rust', tone=0.48, soft=True, stip=0.55, axis=(1.0, 0.1, 0.18))
    hided = mat('mm_hided', 'rust', tone=0.36, soft=True, axis=(1.0, 0.1, 0.18))
    hair = mat('mm_hair', 'umber', tone=0.34, axis=(1.0, 0.0, 0.08), cross=0.85)
    tusk = mat('mm_tusk', 'bone', tone=0.86, soft=True, axis=(0.2, 0.1, 1.0), cross=1.0)
    eye = mat('mm_eye', 'umber', ink=1.0)
    # 몸: 높은 어깨 혹 · 뒤로 떨어지는 등
    S = [(-0.95, 0.28, 0.3, 1.0), (-0.75, 0.42, 0.46, 1.03), (-0.4, 0.48, 0.55, 1.1), (0.0, 0.5, 0.6, 1.18),
         (0.35, 0.47, 0.6, 1.26), (0.6, 0.38, 0.52, 1.32)]
    loft([((x, 0, zc), ry, rz) for x, ry, rz, zc in S], hide, n=18, axis='X', smooth=True, name='body')
    # 어깨 혹 + 높은 정수리 혹
    egg((0.4, 0.0, 1.78), 0.32, 0.34, 0.2, hide, name='hump')
    egg((0.92, 0.0, 1.5), 0.3, 0.28, 0.38, hide, k=0.3, name='head')
    egg((0.84, 0.0, 1.88), 0.16, 0.18, 0.12, hided, name='dome')
    # 코: 길게 늘어져 끝이 말림
    p = spline([(1.12, 0, 1.36), (1.22, 0, 1.0), (1.24, 0, 0.62), (1.18, 0, 0.38), (1.06, 0, 0.32), (1.02, 0, 0.42)], 4)
    tube(p, [max(0.035, 0.13 - 0.0055 * i) for i in range(len(p))], hided, n=10, name='trunk')
    # 상아: 앞 아래로 나와 위 · 안으로 휨 (가까운 것 + 먼 것)
    for dy, sc in ((-0.16, 1.0), (0.16, 0.92)):
        q = spline([(1.08, dy, 1.18), (1.32, dy * 1.4, 0.85), (1.62, dy * 1.7, 0.82), (1.82, dy * 1.5, 1.05),
                    (1.76, dy * 1.1, 1.35)], 4)
        tube(q, [0.085 * sc * (1 - 0.8 * i / (len(q) - 1)) + 0.012 for i in range(len(q))], tusk, n=10, name='tusk')
    egg((0.98, -0.25, 1.5), 0.03 if not B else 0.04, 0.012, 0.022 if not B else 0.03, eye, rings=6, n=8, name='eye')
    egg((0.72, -0.26, 1.5), 0.1, 0.03, 0.12, hided, name='ear')
    # 다리: 굵은 기둥 (가까운 쪽 앞 디딤, 먼 쪽 짙게)
    for dy, mm, fx, hx in ((0.25, hided, 0.3, -0.5), (-0.26, hide, 0.52, -0.7)):
        for x0, x1 in ((fx, fx + 0.04), (hx, hx - 0.03)):
            p = spline([(x0, dy, 1.0), (x0 + 0.02, dy, 0.55), (x1, dy, 0.08)], 3)
            tube(p, [0.2, 0.19, 0.17, 0.16, 0.15, 0.15, 0.16], mm, n=12, name='leg')
            egg((x1, dy, 0.04), 0.17, 0.15, 0.05, mm, rings=6, n=12, name='foot')
    # 털 치마: 배 아래 · 어깨에서 늘어진 긴 털 (아래 가장자리 들쭉날쭉)
    for dy, w in ((0.0, 0.8),):
        pts = [(0.72, 0.95)]
        n = 15 if not B else 8
        for i in range(n + 1):
            t = i / n
            x = 0.72 - t * 1.6
            z = 0.58 + 0.12 * t - (0.0 if i % 2 == 0 else 0.11) + 0.08 * math.sin(t * 9)
            pts.append((x, z))
        pts.append((-0.85, 0.85))
        prism(pts, w, hair, y=dy, bevel=0.0, name='skirt')
    # 등 털 갈기 (혹 위 거친 털)
    nc = 12 if not B else 7
    crest = [(1.0, 1.9)]
    for i in range(nc):
        t = i / (nc - 1)
        x = 0.95 - t * 1.85
        z = 1.95 - 0.75 * t ** 1.3 + (0.07 if i % 2 == 0 else -0.02)
        crest.append((x, z))
    crest += [(-0.85, 1.15), (0.0, 1.55), (0.6, 1.8)]
    prism(crest, 0.12, hair, y=0.0, bevel=0.0, name='crest')
    # 짧은 꼬리 (털 붓)
    tube(spline([(-0.92, 0, 1.15), (-1.02, 0, 0.98), (-1.04, 0, 0.82)], 3), [0.05, 0.05, 0.045, 0.05, 0.06, 0.05, 0.02],
         hair, n=8, name='tail')


def arm_c_mammoth():
    caption('Elephas primigenius.', 'Pl. LXXX.', '1.')
    mammoth()
    ground_strip('mm_ground', 1.55 if not BOARD else 1.2, wash='sepia', x=0.25)


WEAPONS_14 = {
    'arm_dino': (arm_dino, (0, 0), NAVY),
    'arm_penguin': (arm_penguin, (0, 0), NAVY),
    'arm_su_shark': (arm_su_shark, (0, 0), NAVY),
    'arm_c_mammoth': (arm_c_mammoth, (0, 0), NAVY),
}
WEAPONS.update(WEAPONS_14)
