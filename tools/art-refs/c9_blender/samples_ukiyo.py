"""c11 ukiyo 샘플 모델: 다네가시마 화승 권총 · 오카미 (일본 늑대 영) · 류 (일본 용).

형태 말 (form language): 에도 판화가 그리는 그대로
- 털 · 갈기 · 불꽃 · 연기 · 물보라는 모두 끝이 말리는 '불꽃 말림' (curl) 획 하나의 되풀이
- 몸은 S 자 흐름, 판(XZ) 위에 납작하게 펼친 구도 (판화는 옆모습이 기본)
- 색은 판마다 납작: 남 · 프러시안 블루 · 주홍 · 황토 · 뼈빛 · 먹, 무늬판 (비늘 · 청해파 · 나뭇결)
좌표: X 오른쪽, Z 위, -Y 가 보는 사람 쪽.
"""
import math
import bpy, bmesh
from mathutils import Vector
from rig import toon, glow, box, cyl, prism, slab, hull, loft, _link, NAVY
import style_ukiyo as U

V = Vector

# ===================================================================== 도구
def spline(ctrl, per=10):
    """Catmull-Rom: 제어점을 지나는 매끈한 점열."""
    P = [V(p) for p in ctrl]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return out

def tube(pts, radii, mat, n=12, name='tube', mat2=None, belly=None, sq=1.0, cap=True, **kw):
    """점열을 따라가는 매끈한 관 + UV (u = 길이, v = 둘레).
    radii: 숫자 · 목록 · 함수(t). mat2 + belly=(중심 각°, 반폭°) 이면 배 쪽 면에 두 번째 재질.
    둘레 기준: n = 판(XZ) 안에서 진행 방향의 왼쪽, w = 그와 진행에 수직 (대개 보는 쪽)."""
    P = [V(p) for p in pts]
    m = len(P)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    rings, us = [], [0.0]
    for i in range(1, m):
        us.append(us[-1] + (P[i] - P[i - 1]).length)
    for i, p in enumerate(P):
        t = (P[min(i + 1, m - 1)] - P[max(i - 1, 0)]).normalized()
        nn = V((-t.z, 0, t.x))
        if nn.length < 1e-4:
            nn = V((1, 0, 0))
        nn.normalize()
        w = t.cross(nn).normalized()
        tt = i / (m - 1)
        r = radii(tt) if callable(radii) else (radii[i] if isinstance(radii, (list, tuple)) else radii)
        rings.append([bm.verts.new(p + nn * math.cos(2 * math.pi * k / n) * r +
                                   w * math.sin(2 * math.pi * k / n) * r * sq) for k in range(n)])
    for i in range(m - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(n):
            j = (k + 1) % n
            f = bm.faces.new((A[k], A[j], B[j], B[k]))
            for lp, (uu, vv) in zip(f.loops, ((us[i], k / n), (us[i], (k + 1) / n),
                                              (us[i + 1], (k + 1) / n), (us[i + 1], k / n))):
                lp[uvl].uv = (uu, vv)
            if mat2 is not None and belly:
                a = 360.0 * (k + 0.5) / n
                d = abs(((a - belly[0] + 180) % 360) - 180)
                f.material_index = 1 if d < belly[1] else 0
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _link(bm, name, mat, smooth=True, sharp_angle=80, **kw)
    if mat2 is not None:
        ob.data.materials.append(mat2)
    return ob

def curl_line(x0, z0, ang, length, w, bend=0.6, curl=1.6, n=18, w_end=0.0, head=0.0):
    """불꽃 말림 획의 중심선: [(점, 각(라디안), t, 굵기)]. (x0,z0) 에서 ang° 로 나가 끝이 말린다.
    bend: 처음부터 휘는 정도, curl: 끝에서 감기는 정도 (+ 왼쪽(반시계)으로 감김, - 오른쪽).
    head>0: 시작이 둥근 머리 (쉼표 · 도모에)."""
    a = math.radians(ang)
    p = V((x0, z0, 0))
    ds = length / n
    sg = 1 if curl >= 0 else -1
    cen = []
    for i in range(n + 1):
        t = i / n
        wi = w * (1 - t) ** 0.65 + w_end * t
        if head:
            wi = max(wi, head * math.sqrt(max(0.0, 1 - (t / 0.22) ** 2)))
        cen.append((p.copy(), a, t, wi))
        k = (abs(bend) + abs(curl) * 9.0 * t ** 2.4) / length
        a += k * ds * sg
        p += V((math.cos(a), math.sin(a), 0)) * ds
    return cen

def curl_pts(x0, z0, ang, length, w, **kw):
    cen = curl_line(x0, z0, ang, length, w, **kw)
    L, R = [], []
    for c, aa, t, wi in cen:
        nrm = V((-math.sin(aa), math.cos(aa), 0))
        L.append(c + nrm * wi / 2); R.append(c - nrm * wi / 2)
    poly = L + R[::-1]
    return [(q.x, q.y) for q in poly]

def curl(x0, z0, ang, length, w, mat, y=0.0, depth=0.04, **kw):
    ext = {k: kw.pop(k) for k in list(kw) if k in ('bend', 'curl', 'n', 'w_end', 'head')}
    return prism(curl_pts(x0, z0, ang, length, w, **ext), depth, mat, y=y, bevel=0, **kw)

def teardrop(cx, cz, r, h, sway, n=14):
    """도깨비불: 둥근 밑 + 흔들리며 위로 뾰족해지는 꼬리."""
    pts = []
    for i in range(n + 1):                      # 아래 반원 (오른쪽 -> 왼쪽 거꾸로 돌아 왼쪽 위로)
        a = math.radians(0 - 180 * i / n)
        pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    tip = (cx + sway, cz + h)
    def bez(p0, p1, p2, k=10):
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (j / k for j in range(1, k + 1))]
    pts += bez((cx - r, cz), (cx - r * 0.9 - sway * 0.5, cz + h * 0.55), tip)
    pts += bez(tip, (cx + r * 1.1 + sway * 0.2, cz + h * 0.4), (cx + r, cz))[:-1]
    return pts

def claw3(base, ang, s, mat, y):
    """세 발톱 (류): 부채꼴로 벌린 굽은 발톱 셋."""
    for da in (-38, 0, 38):
        a = math.radians(ang + da)
        p0 = V(base) + V((math.cos(a), 0, math.sin(a))) * s * 0.25
        curl(p0.x, p0.z, ang + da, s * 0.85, s * 0.2, mat, y=y, depth=0.05, bend=0.2, curl=-0.9, n=10)

# ===================================================================== 류: 일본 용
def arm_dragon():
    body = toon('ryu', '#6f9a6a', pat='scales', pat_col='#2f4b3a', pat_map='uv', pat_scale=(14, 7), pat_rot=90,
                edge=0.75, edge_col='#24384a')
    belly = toon('ryu_belly', '#e4c47c', pat='bars', pat_col='#9b6f2c', pat_map='uv', pat_scale=(1, 3.2),
                 pat_rot=90, edge=0.4)
    mane = toon('mane', U.VERMIL, edge=0.0, boka=('z', 0.6, 1.4, '#e98a4a', 0.5))
    horn = toon('horn', '#e8d9b4', edge=0.6, edge_col='#a88a5a')
    claw = toon('claw', '#efe3c4', edge=0.0)
    sumi = toon('sumi', U.SUMI, edge=0.0)
    eye = toon('eye', '#f2c14a', edge=0.0)
    mouth = toon('mouth', U.BENI, edge=0.0)
    tooth = toon('tooth', '#f4ecd6', edge=0.0)
    wave = toon('wave', U.PRUSSIAN, pat='stripe', pat_col='#5d8db8', pat_map='xz', pat_scale=(1.3, 5.5),
                edge=0.0, boka=('z', -0.95, -0.45, U.INDIGO, 0.85))
    foam = toon('foam', '#f1e8d2', edge=0.0)
    spine = toon('spine', '#b5432a', edge=0.0)

    # --- 몸 (S 자 굽이, 앞뒤로 겹쳐 감김)
    ctrl = [(0.86, 0, 0.98), (0.62, 0.04, 0.80), (0.28, 0.08, 0.84), (-0.06, 0.05, 0.66), (-0.20, -0.04, 0.32),
            (0.04, -0.14, 0.06), (0.44, -0.12, 0.02), (0.70, -0.02, -0.22), (0.56, 0.10, -0.52),
            (0.14, 0.14, -0.58), (-0.26, 0.10, -0.46), (-0.58, 0.04, -0.54), (-0.84, 0.0, -0.74)]
    path = spline(ctrl, 10)
    def rad(t):
        if t < 0.12:
            return 0.105 + 0.03 * t / 0.12
        return max(0.016, 0.135 * (1 - ((t - 0.12) / 0.88) ** 1.6))
    tube(path, rad, body, n=16, mat2=belly, belly=(40, 48), name='ryu_body')
    # 등지느러미 가시: 진행 오른쪽(-n) 으로 톱니 (배는 +n 쪽)
    for i in range(3, len(path) - 6, 4):
        p, q = path[i], path[i + 1]
        t = (q - p).normalized(); nn = V((-t.z, 0, t.x)).normalized()
        r = rad(i / (len(path) - 1))
        nn = -nn
        b0 = p + nn * r * 0.75
        tip = p + nn * (r + 0.1) - t * 0.07
        b1 = p + nn * r * 0.75 + t * 0.07
        prism([(b0.x, b0.z), (tip.x, tip.z), (b1.x, b1.z)], 0.03, spine, y=p.y + 0.02, bevel=0)
    # 꼬리 끝 불꽃 술
    e = path[-1]
    for ang, L, c in ((200, 0.26, -1.4), (235, 0.2, 1.2), (170, 0.18, 1.3)):
        curl(e.x + 0.02, e.z, ang, L, 0.07, mane, y=e.y - 0.02, curl=c, bend=0.3)

    # --- 다리 넷: 어깨 -> 팔꿈치 -> 발목, 세 발톱 + 팔꿈치 불꽃 술
    def leg(sh, el, wr, y, ang, near=True):
        pts = spline([sh, el, wr], 6)
        tube(pts, lambda t: 0.06 * (1 - t) + 0.035 * t, body, n=10, name='leg')
        for a2, L2, c2 in ((ang + 150, 0.2, 1.3), (ang + 185, 0.16, -1.3)):
            curl(el[0], el[2], a2, L2, 0.06, mane, y=y - 0.03, curl=c2, bend=0.2)
        claw3(wr, ang, 0.16, claw, y - 0.01)
    leg((0.0, -0.18, 0.56), (0.26, -0.24, 0.48), (0.38, -0.24, 0.62), -0.24, 60)
    leg((-0.12, 0.2, 0.62), (-0.36, 0.22, 0.76), (-0.46, 0.22, 0.94), 0.2, 110)
    leg((0.62, -0.12, -0.14), (0.88, -0.16, -0.06), (0.98, -0.16, 0.12), -0.16, 70)
    leg((0.46, 0.2, -0.42), (0.30, 0.22, -0.78), (0.44, 0.22, -0.92), 0.22, -40)

    # --- 머리 (오른쪽 위, 긴 주둥이 · 벌린 입 · 짙은 눈썹 · 사슴뿔 · 수염 · 갈기)
    hy = -0.04
    loft([((0.80, hy, 1.04), 0.10, 0.11), ((0.92, hy, 1.08), 0.12, 0.13), ((1.04, hy, 1.10), 0.11, 0.10),
          ((1.18, hy, 1.10), 0.085, 0.075), ((1.32, hy, 1.10), 0.075, 0.065), ((1.40, hy, 1.12), 0.06, 0.06)],
         body, n=12, smooth=True, name='head')
    # 코 (말린 콧구멍 덩이)
    loft([((1.34, hy, 1.16), 0.05, 0.05), ((1.42, hy, 1.19), 0.06, 0.06), ((1.48, hy, 1.17), 0.04, 0.045)],
         body, n=10, smooth=True, name='nose')
    curl(1.40, 1.20, 140, 0.1, 0.035, sumi, y=hy - 0.07, curl=1.5, bend=0.4)
    # 아래턱 (벌림)
    loft([((0.92, hy, 0.98), 0.08, 0.06), ((1.08, hy, 0.94), 0.07, 0.05), ((1.24, hy, 0.88), 0.05, 0.04),
          ((1.32, hy, 0.86), 0.035, 0.03)], body, n=10, smooth=True, name='jaw')
    prism([(1.0, 1.02), (1.36, 1.06), (1.30, 0.9), (1.0, 0.98)], 0.1, mouth, y=hy, bevel=0)
    for x, z0, z1 in ((1.30, 1.05, 0.97), (1.12, 1.03, 0.97)):
        prism([(x - 0.025, z0), (x + 0.025, z0), (x + 0.01, z1)], 0.14, tooth, y=hy, bevel=0, outline=False)
    for x, z0, z1 in ((1.26, 0.9, 0.97), (1.10, 0.95, 1.0)):
        prism([(x - 0.02, z0), (x + 0.02, z0), (x + 0.005, z1)], 0.14, tooth, y=hy, bevel=0, outline=False)
    # 눈 (치켜뜬 황금 눈 + 먹 눈동자) · 눈썹 불꽃
    prism([(0.96, 1.14), (1.08, 1.18), (1.06, 1.12), (0.98, 1.10)], 0.02, eye, y=hy - 0.13, bevel=0)
    prism([(1.02, 1.16), (1.05, 1.165), (1.045, 1.12), (1.02, 1.12)], 0.02, sumi, y=hy - 0.145, bevel=0,
          outline=False)
    curl(1.10, 1.19, 160, 0.26, 0.07, horn, y=hy - 0.11, curl=1.2, bend=0.3)
    # 사슴뿔 (뒤 위로, 가지 하나씩)
    for yy, s in ((hy - 0.05, 1.0), (hy + 0.08, 0.85)):
        a = spline([(0.92, yy, 1.18), (0.84, yy, 1.36), (0.70, yy, 1.48)], 5)
        tube(a, lambda t: 0.032 * (1 - t) * s + 0.008, horn, n=8, name='antler')
        b = spline([(0.86, yy, 1.32), (0.94, yy, 1.44), (0.92, yy, 1.54)], 4)
        tube(b, lambda t: 0.022 * (1 - t) * s + 0.006, horn, n=8, name='antler')
    # 수염 (길게 흐름)
    tube(spline([(1.44, hy - 0.06, 1.16), (1.56, hy - 0.06, 1.28), (1.46, hy - 0.06, 1.44), (1.28, hy - 0.06, 1.46),
                 (1.20, hy - 0.06, 1.38)], 6), lambda t: 0.014 * (1 - t) + 0.004, sumi, n=6, name='whisker')
    tube(spline([(1.38, hy - 0.06, 0.92), (1.52, hy - 0.06, 0.84), (1.58, hy - 0.06, 0.66), (1.50, hy - 0.06, 0.56),
                 (1.42, hy - 0.06, 0.62)], 6), lambda t: 0.014 * (1 - t) + 0.004, sumi, n=6, name='whisker')
    # 갈기 (머리 뒤 · 목을 따라 주홍 불꽃 말림)
    for x, z, ang, L, c in ((0.84, 1.14, 150, 0.36, 1.2), (0.78, 1.04, 175, 0.4, 1.4), (0.74, 0.92, 200, 0.34, -1.3),
                            (0.86, 0.94, 215, 0.26, 1.3), (0.62, 0.92, 160, 0.3, 1.3), (0.48, 0.96, 150, 0.26, -1.2)):
        curl(x, z, ang, L, 0.1, mane, y=0.12, curl=c, bend=0.35)
    # 턱수염
    for x, ang, c in ((1.0, 250, -1.2), (1.1, 260, 1.2)):
        curl(x, 0.9, ang, 0.22, 0.07, mane, y=hy - 0.02, curl=c, bend=0.3)

    # --- 물결 (호쿠사이 파도: 프러시안 블루 + 뼈빛 물보라 손가락)
    def nami(x0, z0, s, y, flip=1):
        """한 파도: 넓은 밑동에서 솟아 앞으로 말려 떨어지는 큰 말림 + 마루 바깥의 물보라 손가락."""
        ang = 100 if flip > 0 else 80
        c = -1.25 * flip
        cen = curl_line(x0, z0, ang, 0.95 * s, 0.55 * s, bend=0.55, curl=c, n=26)
        prism(curl_pts(x0, z0, ang, 0.95 * s, 0.55 * s, bend=0.55, curl=c, n=26), 0.06, wave, y=y, bevel=0)
        # 바깥 = 감기는 반대쪽 (오른쪽으로 감기면 왼쪽 법선)
        for i in range(9, 25, 2):
            p, a, t, wi = cen[i]
            nrm = V((-math.sin(a), math.cos(a), 0)) * flip
            q = p + nrm * wi * 0.42
            fa = math.degrees(a) + 70 * flip
            curl(q.x, q.y, fa, (0.2 - 0.1 * t) * s, (0.09 - 0.04 * t) * s, foam, y=y - 0.035, curl=c * 1.2,
                 bend=0.3, n=10)
    # 바다 띠 (밑) + 파도 셋
    prism([(-1.0, -1.12), (1.0, -1.12), (1.0, -0.98), (0.6, -0.94), (0.0, -0.99), (-0.5, -0.94), (-1.0, -0.98)],
          0.05, wave, y=0.35, bevel=0)
    nami(-0.62, -1.08, 0.85, 0.3, 1)
    nami(0.62, -1.08, 0.7, 0.32, -1)
    nami(-0.05, -1.1, 0.55, -0.3, 1)

# ===================================================================== 오카미: 일본 늑대 영
def arm_su_wolf():
    fur = toon('fur', '#e8ddc2', edge=0.75, edge_col='#6f7486', boka=('z', 0.56, 0.84, '#8f909c', 0.9))
    back = toon('back', '#5b6172', edge=0.4, edge_col='#2b3040')
    sumi = toon('sumi', U.SUMI, edge=0.0)
    mouth = toon('mouth', U.BENI, edge=0.0)
    tooth = toon('tooth', '#f6efdc', edge=0.0)
    eye = toon('eye', '#f0b432', edge=0.0)
    cloud = toon('cloud', '#efe4c8', edge=0.0, boka=('z', 0.05, -0.14, '#d7b26a', 0.8))
    cloud2 = toon('cloud2', U.OCHRE, edge=0.0)
    # 몸: 가슴 깊고 허리 가는 마른 몸 (X 방향 단면)
    loft([((-0.64, 0, 0.66), 0.1, 0.11), ((-0.52, 0, 0.68), 0.15, 0.16), ((-0.32, 0, 0.66), 0.11, 0.1),
          ((-0.12, 0, 0.64), 0.11, 0.11), ((0.08, 0, 0.6), 0.15, 0.2), ((0.28, 0, 0.56), 0.16, 0.25),
          ((0.44, 0, 0.62), 0.14, 0.19), ((0.52, 0, 0.68), 0.1, 0.12)], fur, n=14, smooth=True, name='body')
    # 갈비 (마른 옆구리: 먹 획 셋)
    for x in (-0.02, 0.08, 0.18):
        curl(x, 0.72, 262, 0.2, 0.024, sumi, y=-0.2, curl=0.15, bend=0.5, outline=False)
    # 배 털 (아래로 늘어진 말림)
    for x, c in ((-0.3, 1.3), (-0.14, -1.3), (0.02, 1.3)):
        curl(x, 0.56, 250, 0.18, 0.07, fur, y=-0.16, curl=c, bend=0.2)
    # 목 · 머리 (낮게 앞으로 내밀고 으르렁)
    tube(spline([(0.4, 0, 0.66), (0.6, 0, 0.66), (0.74, 0, 0.6)], 5), lambda t: 0.14 - 0.04 * t, fur, n=12)
    loft([((0.68, 0, 0.62), 0.09, 0.1), ((0.78, 0, 0.64), 0.12, 0.13), ((0.88, 0, 0.62), 0.11, 0.11),
          ((1.0, 0, 0.58), 0.07, 0.07), ((1.12, 0, 0.55), 0.05, 0.05), ((1.2, 0, 0.54), 0.04, 0.035)],
         fur, n=12, smooth=True, name='skull')
    # 아래턱 (크게 벌림)
    loft([((0.82, 0, 0.52), 0.07, 0.05), ((0.96, 0, 0.44), 0.05, 0.04), ((1.08, 0, 0.38), 0.035, 0.03),
          ((1.12, 0, 0.37), 0.025, 0.02)], fur, n=10, smooth=True, name='jaw')
    prism([(0.86, 0.56), (1.16, 0.53), (1.1, 0.39), (0.86, 0.5)], 0.08, mouth, y=0, bevel=0)
    for x, z0, z1 in ((1.12, 0.52, 0.43), (0.98, 0.54, 0.48)):
        prism([(x - 0.02, z0), (x + 0.02, z0), (x, z1)], 0.12, tooth, y=0, bevel=0, outline=False)
    for x, z0, z1 in ((1.06, 0.39, 0.47), (0.94, 0.43, 0.49)):
        prism([(x - 0.018, z0), (x + 0.018, z0), (x, z1)], 0.12, tooth, y=0, bevel=0, outline=False)
    cyl(0.03, 0.06, (1.21, -0.0, 0.56), axis='Y', mat=sumi, n=8, outline=False)
    # 눈: 치켜뜬 노란 눈 + 먹 눈썹 (사나움)
    prism([(0.84, 0.69), (0.94, 0.70), (0.91, 0.65), (0.85, 0.66)], 0.02, eye, y=-0.12, bevel=0)
    prism([(0.89, 0.70), (0.91, 0.70), (0.905, 0.655), (0.89, 0.66)], 0.02, sumi, y=-0.135, bevel=0, outline=False)
    curl(0.96, 0.72, 165, 0.18, 0.04, sumi, y=-0.12, curl=0.6, bend=0.2)
    # 콧등 주름 (먹 획)
    for x in (0.98, 1.04):
        curl(x, 0.62, 100, 0.05, 0.018, sumi, y=-0.06, curl=0.0, bend=0.4, outline=False)
    # 귀 (뒤로 젖힘, 뾰족)
    for yy, m in ((-0.06, fur), (0.07, back)):
        slab([(0.74, 0.70), (0.86, 0.72), (0.66, 0.92), (0.70, 0.78)], 0.05, m, y=yy, inset=0.3)
    # 뺨 갈기 (뒤로 흐르는 말림)
    for x, z, ang, L, c in ((0.78, 0.56, 200, 0.28, -1.4), (0.74, 0.5, 220, 0.24, 1.3), (0.7, 0.62, 185, 0.26, 1.4)):
        curl(x, z, ang, L, 0.09, fur, y=-0.12, curl=c, bend=0.3)
    # 등 갈기: 곤두선 먹빛 회색 말림 (목 -> 엉덩이)
    for i, (x, z) in enumerate(((0.72, 0.74), (0.6, 0.8), (0.46, 0.84), (0.3, 0.84), (0.14, 0.82), (-0.02, 0.78),
                                (-0.18, 0.77), (-0.34, 0.8), (-0.5, 0.84))):
        curl(x, z - 0.07, 112 + 5 * i, 0.32 - 0.012 * i, 0.085, back, y=0.05, curl=0.55 if i % 2 else 0.35, bend=0.25)
    # 가슴 털 (아래로 흐름)
    for x, ang, c in ((0.42, 250, -1.3), (0.3, 245, 1.3), (0.18, 240, -1.2)):
        curl(x, 0.42, ang, 0.2, 0.08, fur, y=-0.1, curl=c, bend=0.2)
    # 다리: 길고 마름. 먼 쪽 (뒤) 은 짙게
    def leg(pts, y, m, r0=0.07, r1=0.035):
        tube(spline([(p[0], y, p[1]) for p in pts], 5), lambda t: r0 * (1 - t) + r1 * t, m, n=10, name='leg')
        x, z = pts[-1]
        loft([((x - 0.02, y, z - 0.02), 0.045, 0.03), ((x + 0.06, y, z - 0.04), 0.05, 0.03),
              ((x + 0.12, y, z - 0.05), 0.035, 0.02)], m, n=10, smooth=True, name='paw')
        for dx in (0.11, 0.14):
            curl(x + dx, z - 0.04, -30, 0.05, 0.02, sumi, y=y - 0.03, curl=-1.0, bend=0.3, outline=False)
    leg([(0.32, 0.46), (0.36, 0.24), (0.44, 0.06)], 0.1, back, 0.06, 0.028)          # 앞 먼
    leg([(-0.46, 0.56), (-0.3, 0.34), (-0.5, 0.18), (-0.44, 0.06)], 0.1, back, 0.07, 0.028)   # 뒤 먼
    leg([(0.3, 0.46), (0.52, 0.3), (0.7, 0.07)], -0.12, fur, 0.075, 0.03)   # 앞 가까운 (앞으로 뻗음)
    leg([(-0.54, 0.6), (-0.32, 0.34), (-0.62, 0.2), (-0.6, 0.06)], -0.12, fur, 0.09, 0.03)  # 뒤 가까운
    # 팔꿈치 · 뒤꿈치 털 술
    for x, z, ang, c in ((0.5, 0.32, 200, 1.3), (-0.32, 0.34, 190, -1.3), (-0.6, 0.22, 200, 1.3)):
        curl(x, z, ang, 0.16, 0.06, fur, y=-0.16, curl=c, bend=0.3)
    # 꼬리: 위로 솟는 불꽃 다발
    for x, z, ang, L, w_, c, m, yy in ((-0.6, 0.7, 128, 0.62, 0.2, 1.1, fur, -0.02),
                                       (-0.62, 0.66, 150, 0.56, 0.17, -1.2, back, 0.03),
                                       (-0.6, 0.72, 110, 0.5, 0.15, 1.3, back, -0.06),
                                       (-0.66, 0.62, 172, 0.42, 0.14, 1.3, fur, -0.08),
                                       (-0.62, 0.68, 140, 0.4, 0.12, -1.4, fur, -0.1)):
        curl(x, z, ang, L, w_, m, y=yy, curl=c, bend=0.5)
    # 발밑 구름 (상서로운 구름: 둥근 덩이들 + 황토 소용돌이)
    lobes = ((-0.8, 0.0, 0.09), (-0.62, 0.02, 0.13), (-0.4, -0.01, 0.11), (-0.18, 0.02, 0.14), (0.06, -0.01, 0.11),
             (0.3, 0.02, 0.14), (0.52, 0.0, 0.11), (0.72, 0.02, 0.13), (0.9, 0.0, 0.09))
    top = []
    for i in range(121):
        x = -0.89 + 1.88 * i / 120
        z = max((cz + math.sqrt(max(0.0, r * r - (x - cx) ** 2)) for cx, cz, r in lobes), default=0.0)
        top.append((x, max(z, -0.04)))
    poly = top + [(0.95, -0.08), (0.6, -0.12), (0.1, -0.1), (-0.4, -0.13), (-0.85, -0.08)]
    prism(poly, 0.05, cloud, y=0.18, bevel=0)
    for x, c in ((-0.6, 1.0), (-0.16, -1.0), (0.3, 1.0), (0.72, -1.0)):
        curl(x - 0.06 * c, -0.04, 90 - 60 * c, 0.2, 0.035, cloud2, y=0.14, curl=1.6 * c, bend=0.5, n=20,
             outline=False)

# ===================================================================== 다네가시마 화승 권총 (바조즈츠)
def arm_pistol():
    iron = toon('iron', '#56667a', edge=0.0, boka=('z', 0.24, 0.38, '#2a3a52', 0.75), shine=0.0)
    brass = toon('brass', '#d2a447', edge=0.0, shine=0.9, shine_col='#f6dc8c')
    lac = toon('lacquer', '#a7392a', pat='grain', pat_col='#6e2018', pat_map='xz', pat_scale=(0.9, 2.4),
               pat_amt=0.8, edge=0.0, boka=('z', 0.25, -0.35, '#5e1c16', 0.55))
    rod = toon('rod', '#d8b67a', edge=0.0)
    cord = toon('cord', '#8c6a3c', pat='stripe', pat_col='#5a4024', pat_map='uv', pat_scale=(14, 1), pat_rot=60)
    ember = toon('ember', '#f06a2a', edge=0.0)
    smoke = toon('smoke', '#e6e2d6', edge=0.0, boka=('z', 0.4, 0.85, '#9fb0c0', 0.7))
    tassel = toon('tassel', U.VERMIL, pat='stripe', pat_col='#7c1e18', pat_map='xz', pat_scale=(30, 0.5),
                  pat_rot=90, edge=0.0)
    sumi = toon('sumi', U.SUMI, edge=0.0)
    zb = 0.30
    # 총열: 긴 팔각 (뒤 굵고 앞 가늘게) + 포구 나팔 + 놋쇠 띠
    cyl(0.078, 1.6, (0.62, 0, zb), axis='X', mat=iron, n=8, r2=0.064, smooth=False, rot=(22.5, 0, 0))
    cyl(0.082, 0.1, (1.45, 0, zb), axis='X', mat=iron, n=8, smooth=False, rot=(22.5, 0, 0))
    for x in (0.08, 0.95, 1.32):
        cyl(0.085, 0.045, (x, 0, zb), axis='X', mat=brass, n=8, smooth=False, rot=(22.5, 0, 0))
    box((0.05, 0.03, 0.05), (1.42, 0, zb + 0.09), mat=brass, bevel=0)           # 앞 가늠쇠
    box((0.06, 0.04, 0.05), (0.02, 0, zb + 0.09), mat=iron, bevel=0)            # 뒤 가늠자
    # 총열 옆 놋쇠 상감: 구름 말림 둘
    curl(0.5, zb - 0.035, 10, 0.34, 0.05, brass, y=-0.076, depth=0.01, curl=1.5, bend=0.2, outline=False)
    # 총상 (주홍 옻칠 나무): 총열 밑을 따라 앞까지, 뒤는 아래로 꺾인 손잡이
    prism([(1.18, zb - 0.02), (1.18, zb - 0.1), (0.4, zb - 0.13), (0.06, zb - 0.15), (-0.14, zb - 0.2),
           (-0.42, -0.08), (-0.56, -0.26), (-0.6, -0.36), (-0.76, -0.33), (-0.80, -0.22), (-0.62, 0.04),
           (-0.42, zb - 0.02), (-0.22, zb + 0.04)], 0.15, lac, bevel=0.02)
    # 손잡이 마키에 판: 주홍 옻칠 위 금 청해파
    makie = toon('makie', '#9c3326', pat='seigaiha', pat_col='#d9ad4e', pat_map='xz', pat_scale=(4.2, 8.4),
                 edge=0.0)
    prism([(-0.24, zb - 0.05), (-0.42, zb - 0.1), (-0.58, 0.0), (-0.7, -0.17), (-0.6, -0.21), (-0.44, -0.04),
           (-0.2, zb - 0.16)], 0.006, makie, y=-0.078, bevel=0)
    # 개머리 놋쇠 덮개
    prism([(-0.56, -0.26), (-0.6, -0.36), (-0.76, -0.33), (-0.80, -0.22), (-0.75, -0.18), (-0.71, -0.27),
           (-0.6, -0.29)], 0.16, brass, bevel=0.01)
    # 꽂을대 (총상 밑)
    cyl(0.018, 1.0, (0.72, 0, zb - 0.155), axis='X', mat=rod, n=8)
    # 기관부: 놋쇠 판 + 화약 접시 + S 자 용두(火鋏) + 방아쇠
    box((0.36, 0.02, 0.09), (-0.02, -0.08, zb - 0.06), mat=brass, bevel=0.005)
    box((0.1, 0.05, 0.03), (-0.1, -0.06, zb - 0.0), mat=brass, bevel=0.005)        # 접시
    box((0.1, 0.012, 0.05), (-0.1, -0.09, zb + 0.03), mat=brass, bevel=0.0)        # 접시 뚜껑
    sk = dict(bend=1.1, curl=0.5, w_end=0.04, n=18)
    curl(0.14, zb - 0.08, 92, 0.4, 0.065, brass, y=-0.1, depth=0.025, **sk)
    sp = curl_line(0.14, zb - 0.08, 92, 0.4, 0.065, **sk)[-1][0]
    cyl(0.03, 0.03, (0.14, -0.12, zb - 0.08), axis='Y', mat=brass, n=10, outline=False)
    prism([(-0.06, zb - 0.18), (-0.02, zb - 0.18), (-0.06, zb - 0.32), (-0.1, zb - 0.3)], 0.04, brass, bevel=0)
    # 가문 (도모에 셋) : 손잡이 옆 놋쇠
    cxm, czm = -0.5, 0.0
    cyl(0.075, 0.012, (cxm, -0.082, czm), axis='Y', mat=brass, n=20, outline=True)
    for k in range(3):
        a = 90 + k * 120
        ox, oz = cxm + math.cos(math.radians(a)) * 0.03, czm + math.sin(math.radians(a)) * 0.03
        curl(ox, oz, a + 90, 0.075, 0.0, sumi, y=-0.092, depth=0.006, curl=0.8, bend=1.4, head=0.036,
             outline=False)
    # 화승 (불붙은 노끈): 용두 끝에서 손목을 감고 늘어짐 + 불씨 + 말린 연기
    tip = V((sp.x, -0.12, sp.y))
    tube(spline([tuple(tip), (tip.x - 0.14, -0.13, tip.z - 0.06), (-0.34, -0.13, 0.02), (-0.26, -0.13, -0.18),
                 (-0.34, -0.13, -0.4)], 6), 0.02, cord, n=8, name='cord')
    cyl(0.03, 0.06, tuple(tip + V((0.03, 0, 0.0))), axis='X', mat=ember, n=8, outline=False)
    # 연기: 가늘게 올라가 넓어지며 S 로 감기는 띠 (판화의 연기 말림)
    sk1 = dict(bend=0.6, curl=-0.25, n=16, w_end=0.06)
    c1 = curl_line(tip.x + 0.03, tip.z + 0.02, 75, 0.34, 0.025, **sk1)
    curl(tip.x + 0.03, tip.z + 0.02, 75, 0.34, 0.025, smoke, y=-0.11, **sk1)
    e, ea = c1[-1][0], math.degrees(c1[-1][1])
    curl(e.x, e.y, ea, 0.4, 0.07, smoke, y=-0.11, bend=0.4, curl=1.3, n=22)
    # 술 (주홍 비단 술): 개머리에서 늘어짐
    tube(spline([(-0.78, 0.0, -0.32), (-0.82, -0.02, -0.42), (-0.8, -0.02, -0.5)], 4), 0.012, sumi, n=6)
    loft([((-0.8, -0.02, -0.5), 0.03, 0.03), ((-0.8, -0.02, -0.54), 0.04, 0.04)], toon('knot', U.OCHRE, edge=0),
         n=10, axis='Z', smooth=True)
    loft([((-0.8, -0.02, -0.56), 0.035, 0.035), ((-0.8, -0.02, -0.66), 0.05, 0.05),
          ((-0.8, -0.02, -0.78), 0.065, 0.06)], tassel, n=12, axis='Z', smooth=True, name='tassel')

from rig import torus  # noqa: E402

WEAPONS = {
    'arm_pistol': (arm_pistol, (6, 10), NAVY),
    'arm_su_wolf': (arm_su_wolf, (8, 8), NAVY),
    'arm_dragon': (arm_dragon, (6, 6), NAVY),
}
