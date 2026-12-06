"""c11 ukiyo v2 샘플: 판화 한 장으로 그린 무기.

- arm_pistol  : 마키에 화승 단총 (스리모노 정물: 가로 판, 위 쪽빛 이치몬지, 청해파 가라즈리)
- arm_bomb_jp : 호로쿠비야 (焙烙火矢: 흙 단지 폭탄 + 새끼줄 망 + 심지 불 + 부적) 네모 스리모노, 위 연지 보카시
- arm_su_wolf : 오카미 (옆모습, 바위 위에서 으르렁) 부채 판 (우치와에), 쥐색 밤하늘 + 달
- arm_dragon  : 구름 속 용 (몸은 구름에 들락날락, 여의주) 세로 판
- arm_tsunami : 해일 (호쿠사이 큰 파도: 손톱 물보라, 베로 보카시) 가로 판
좌표: X 오른쪽, Z 위, -Y 가 보는 사람 쪽. 옆모습 (판화는 옆모습이 기본), 카메라 정면.
먹 (U.SUMI) 재질 = 먹판 (가는 털 결 · 주름 · 글씨 획).
"""
import math, random
import bpy, bmesh
from mathutils import Vector
import rig
from rig import toon, box, cyl, prism, slab, loft, _link, NAVY
import style_ukiyo as U

V = Vector


def _cfg(**kw):
    rig.STYLE.CFG.clear()
    rig.STYLE.CFG.update(kw)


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


def tube(pts, radii, mat, n=12, name='tube', sq=1.0, cap=True, **kw):
    """점열을 따라가는 관 + UV (u = 길이, v = 둘레). radii: 숫자 · 목록 · 함수(t)."""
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
    if cap:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _link(bm, name, mat, smooth=True, sharp_angle=80, **kw)


def curl_line(x0, z0, ang, length, w, bend=0.6, curl=1.6, n=18, w_end=0.0, head=0.0, pw=0.65):
    """끝이 말리는 획의 중심선: [(점, 각, t, 굵기)]. curl + 반시계로 감김."""
    a = math.radians(ang)
    p = V((x0, z0, 0))
    ds = length / n
    sg = 1 if curl >= 0 else -1
    cen = []
    for i in range(n + 1):
        t = i / n
        wi = w * (1 - t) ** pw + w_end * t
        if head:
            wi = max(wi, head * math.sqrt(max(0.0, 1 - (t / 0.22) ** 2)))
        cen.append((p.copy(), a, t, wi))
        k = (abs(bend) + abs(curl) * 9.0 * t ** 2.4) / length
        a += k * ds * sg
        p += V((math.cos(a), math.sin(a), 0)) * ds
    return cen


def curl_pts(x0, z0, ang, length, w, **kw):
    cen = curl_line(x0, z0, ang, length, w, **kw)
    Lf, R = [], []
    for c, aa, t, wi in cen:
        nrm = V((-math.sin(aa), math.cos(aa), 0))
        Lf.append(c + nrm * wi / 2); R.append(c - nrm * wi / 2)
    return [(q.x, q.y) for q in Lf + R[::-1]]


INK2D = [False]        # 참이면 curl · disc 의 윤곽도 Freestyle 대신 붓 획 먹선


def curl(x0, z0, ang, length, w, mat, y=0.0, depth=0.02, **kw):
    ext = {k: kw.pop(k) for k in list(kw) if k in ('bend', 'curl', 'n', 'w_end', 'head', 'pw')}
    pts = curl_pts(x0, z0, ang, length, w, **ext)
    if INK2D[0]:
        return blob(pts, mat, y=y, depth=depth, outline=kw.get('outline', True), ink=kw.get('ink'), corner=75)
    return prism(pts, depth, mat, y=y, bevel=0, **kw)


def stroke(pts, w0, w1, mat, y=-0.3, depth=0.01, per=6, outline=False, mid=None):
    """붓 획 하나 (먹판 털 결 · 주름): 점열을 따라 굵기 w0 -> (mid) -> w1 인 납작한 띠."""
    P = spline([(p[0], 0, p[1]) for p in pts], per) if len(pts) > 2 else \
        [V((pts[0][0], 0, pts[0][1])).lerp(V((pts[1][0], 0, pts[1][1])), i / per) for i in range(per + 1)]
    n = len(P)
    Lf, R = [], []
    for i, p in enumerate(P):
        t = i / (n - 1)
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        nr = V((-d.z, 0, d.x))
        if mid is None:
            w = w0 + (w1 - w0) * t
        else:
            w = (w0 + (mid - w0) * t / 0.4) if t < 0.4 else (mid + (w1 - mid) * (t - 0.4) / 0.6)
        Lf.append(p + nr * w / 2); R.append(p - nr * w / 2)
    poly = [(q.x, q.z) for q in Lf + R[::-1]]
    return prism(poly, depth, mat, y=y, bevel=0, outline=outline)


def closed(ctrl, per=6):
    """닫힌 Catmull-Rom: 제어점 (x, z) 을 지나는 매끈한 윤곽."""
    P = [V((p[0], 0, p[1])) for p in ctrl]
    n = len(P)
    out = []
    for i in range(n):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for k in range(per):
            t = k / per
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((q.x, q.z))
    return out


def _area(poly):
    return sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly))) / 2


def _normals(poly):
    """바깥 법선 (x, z) 과 접선."""
    ccw = _area(poly) > 0
    n = len(poly)
    out = []
    for i in range(n):
        a, b = poly[i - 1], poly[(i + 1) % n]
        tx, tz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, tz) or 1
        tx, tz = tx / L, tz / L
        out.append(((tz, -tx) if ccw else (-tz, tx), (tx, tz)))
    return out


def furry(poly, zone, tooth=0.03, flow=(-1, 0), every=3, rnd=None):
    """털 가장자리: zone(x, z) 가 참인 곳의 윤곽에 결 방향(flow) 으로 누운 톱니."""
    rnd = rnd or random.Random(1)
    nm = _normals(poly)
    out = []
    for i, (p, (nr, tg)) in enumerate(zip(poly, nm)):
        if zone(*p) and i % every == 0:
            s = tooth * rnd.uniform(0.6, 1.3)
            out.append((p[0] + nr[0] * s + flow[0] * s * 0.9, p[1] + nr[1] * s + flow[1] * s * 0.9))
        else:
            out.append(p)
    return out


def kebori(poly, zone, mat, y, L=0.07, w=0.011, flow=(-1, 0), every=2, rnd=None, inset=0.7):
    """먹판 털 결 (毛彫り): 윤곽 안쪽에서 바깥으로 결 따라 나가는 가는 획들."""
    rnd = rnd or random.Random(2)
    nm = _normals(poly)
    for i, (p, (nr, tg)) in enumerate(zip(poly, nm)):
        if not zone(*p) or i % every:
            continue
        l = L * rnd.uniform(0.6, 1.2)
        a = (p[0] - nr[0] * l * inset, p[1] - nr[1] * l * inset)
        b = (p[0] + nr[0] * l * 0.05 + flow[0] * l * 0.5, p[1] + nr[1] * l * 0.05 + flow[1] * l * 0.5)
        m = ((a[0] + b[0]) / 2 + flow[0] * l * 0.15, (a[1] + b[1]) / 2 + flow[1] * l * 0.15)
        stroke([a, m, b], w, w * 0.15, mat, y=y, per=3)


def hairs(x, z, ang, n, L, mat, y, spread=10, gap=0.02, w=0.009, bend=8, rnd=None):
    """털 결 한 묶음 (몸 안쪽: 어깨 · 허벅지 결)."""
    rnd = rnd or random.Random(3)
    a0 = math.radians(ang)
    for i in range(n):
        ox = x - math.sin(a0) * gap * (i - n / 2); oz = z + math.cos(a0) * gap * (i - n / 2)
        a = a0 + math.radians(rnd.uniform(-spread, spread) * 0.3)
        l = L * rnd.uniform(0.7, 1.1)
        b = math.radians(bend)
        p1 = (ox + math.cos(a) * l * 0.5, oz + math.sin(a) * l * 0.5)
        p2 = (ox + math.cos(a + b) * l, oz + math.sin(a + b) * l)
        stroke([(ox, oz), p1, p2], w, w * 0.15, mat, y=y, per=3)


def limb(pts, widths, mat, y=0.0, depth=0.04, per=6, outline=True, ink=None, clip=None):
    """2D 다리 · 꼬리: 점 (x, z) 을 따라 굵기 widths (점마다) 인 띠 (끝은 둥글게 닫힘)."""
    P = spline([(p[0], 0, p[1]) for p in pts], per)
    n = len(P)
    m = len(widths) - 1
    Lf, R = [], []
    for i, p in enumerate(P):
        f = i / (n - 1) * m
        j = min(int(f), m - 1); t = f - j
        w = widths[j] * (1 - t) + widths[j + 1] * t
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        nr = V((-d.z, 0, d.x))
        Lf.append(p + nr * w / 2); R.append(p - nr * w / 2)
    poly = [(q.x, q.z) for q in Lf + R[::-1]]
    return blob(poly, mat, y=y, depth=depth, outline=outline, ink=ink, clip=clip), poly


INK_W = 0.016          # 먹선 굵기 (모델 단위), 그림마다 바꿈


def ribbon(pts, widths):
    """점열 (x, z) 과 점마다 굵기 -> 띠 다각형."""
    n = len(pts)
    Lf, R = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, tz) or 1
        nx, nz = -tz / L, tx / L
        w = widths[i] / 2
        Lf.append((p[0] + nx * w, p[1] + nz * w)); R.append((p[0] - nx * w, p[1] - nz * w))
    return Lf + R[::-1]


def strip(pts, widths, mat, y):
    """띠를 사각 조각으로 이은 납작한 메시 (스스로 겹쳐도 안 깨짐)."""
    n = len(pts)
    bm = bmesh.new()
    Lv, Rv = [], []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, tz) or 1
        nx, nz = -tz / L, tx / L
        w = widths[i] / 2
        Lv.append(bm.verts.new((p[0] + nx * w, y, p[1] + nz * w)))
        Rv.append(bm.verts.new((p[0] - nx * w, y, p[1] - nz * w)))
    for i in range(n - 1):
        try:
            bm.faces.new((Lv[i], Lv[i + 1], Rv[i + 1], Rv[i]))
        except ValueError:
            pass
    return _link(bm, 'ink', mat, outline=False)


def ink_outline(poly, y, w=None, clip=None, corner=58, closed_=True, orient=35, rnd=None):
    """먹판 윤곽: 다각형 둘레를 모서리에서 끊어 붓 획 여럿으로 (획마다 들어가고 빠짐 + 방향 따라 굵기)."""
    w = w or INK_W
    rnd = rnd or random.Random(len(poly))
    n = len(poly)
    pts = list(poly) + ([poly[0]] if closed_ else [])
    m = len(pts)
    ok = [clip(*p) if clip else True for p in pts]
    # 모서리 찾기
    cut = set()
    for i in range(1, m - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        a1 = math.atan2(b[1] - a[1], b[0] - a[0]); a2 = math.atan2(c[1] - b[1], c[0] - b[0])
        d = abs((math.degrees(a2 - a1) + 180) % 360 - 180)
        if d > corner:
            cut.add(i)
    runs, cur = [], []
    for i in range(m):
        if not ok[i]:
            if len(cur) > 1:
                runs.append(cur)
            cur = []
            continue
        cur.append(pts[i])
        if i in cut:
            if len(cur) > 1:
                runs.append(cur)
            cur = [pts[i]]
    if len(cur) > 1:
        runs.append(cur)
    for run in runs:
        k = len(run)
        seg = [math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(k - 1)]
        tot = sum(seg) or 1
        acc = [0.0]
        for sgm in seg:
            acc.append(acc[-1] + sgm)
        ws = []
        wr = w * rnd.uniform(0.85, 1.1)
        for i in range(k):
            a, b = run[max(i - 1, 0)], run[min(i + 1, k - 1)]
            th = math.atan2(b[1] - a[1], b[0] - a[0])
            cal = 0.5 + 0.5 * abs(math.sin(th - math.radians(orient)))
            t = acc[i] / tot
            e = min(acc[i], tot - acc[i]) / max(1e-6, min(tot * 0.3, w * 6))
            tap = 0.3 + 0.7 * min(1.0, e) ** 0.7
            ws.append(wr * cal * tap)
        strip(run, ws, U_SUMI(), y)


def U_SUMI():
    return U.sumi()


def blob(poly, mat, y=0.0, depth=0.04, outline=True, ink=None, clip=None, corner=58):
    """2D 판 하나 (옆 윤곽). outline 이면 Freestyle 대신 붓 획 먹선 (ink_outline) 을 앞면에 붙임."""
    ob = prism(poly, depth, mat, y=y, bevel=0, outline=False)
    if outline:
        ink_outline(poly, y - depth / 2 - 0.003, w=ink, clip=clip, corner=corner)
    return ob


def disc(cx, cz, r, mat, y=0.0, depth=0.02, n=24, outline=True, sx=1.0, ink=None):
    pts = [(cx + math.cos(2 * math.pi * i / n) * r * sx, cz + math.sin(2 * math.pi * i / n) * r) for i in range(n)]
    if INK2D[0]:
        return blob(pts, mat, y=y, depth=depth, outline=outline, ink=ink, corner=80)
    return prism(pts, depth, mat, y=y, bevel=0, outline=outline)


def tomoe(cx, cz, r, mat, y, depth=0.006):
    """세 도모에 (가문)."""
    for k in range(3):
        a = 90 + k * 120
        ox, oz = cx + math.cos(math.radians(a)) * r * 0.42, cz + math.sin(math.radians(a)) * r * 0.42
        curl(ox, oz, a + 90, r * 1.0, 0.0, mat, y=y, depth=depth, curl=0.8, bend=1.4, head=r * 0.5,
             outline=False)


FLAME = [(0.0, 0.0), (-0.34, 0.1), (-0.5, 0.32), (-0.44, 0.52), (-0.62, 0.74), (-0.32, 0.64), (-0.26, 0.86),
         (-0.4, 1.08), (-0.08, 0.96), (0.04, 1.34), (0.14, 1.0), (0.38, 1.12), (0.3, 0.8), (0.54, 0.7),
         (0.42, 0.5), (0.52, 0.28), (0.34, 0.08)]


def flame(x, z, s, mats, y, ang=90, seed=1):
    """판화 불꽃 (화염): 혀 여럿이 말려 오르는 한 덩이 + 안쪽 황벽 불꽃."""
    outer, inner = mats
    r = math.radians(ang - 90)
    def tf(pts, k, dz=0.0):
        out = []
        for px, pz in pts:
            px, pz = px * k, pz * k + dz
            out.append((x + (px * math.cos(r) - pz * math.sin(r)) * s, z + (px * math.sin(r) + pz * math.cos(r)) * s))
        return out
    blob(closed(tf(FLAME, 1.0), 4), outer, y=y, ink=INK_W * 0.8, corner=70)
    blob(closed(tf(FLAME, 0.52, 0.12), 4), inner, y=y - 0.01, outline=False)


# ===================================================================== 화승 단총 (바조즈츠)
def arm_pistol():
    INK2D[0] = False
    _cfg(shape='rect', margin=(0.04, 0.12, 0.04, 0.03), aspect=1.75, seed=11,
         sky=[('#3a5675', 0.0, 0.2, 0.92, 0.0)], emboss=(0.022, 0.07),
         title={'pos': 'tr', 'text': '連鎖爆發', 'sub': '短筒', 'col': '#dcc26e', 'subcol': '#c3cfc0',
                'w': 0.052, 'h': 0.36},
         sign={'pos': 'br', 'text': '爆斎画'}, line=(1.35, 1.3))
    iron = toon('iron', '#4c5563', boka=('z', 0.38, 0.22, '#2f3644', 0.8), pat='karakusa', pat_col='#9c9a8e',
                pat_map='xz', pat_scale=(3.2, 3.2), pat_amt=0.75)
    iron2 = toon('iron2', '#4c5563', boka=('z', 0.38, 0.22, '#2f3644', 0.8))
    brass = toon('brass', U.KIHADA, boka=('z', 0.3, 0.18, U.OCHRE, 0.9))
    lac = toon('lac', '#8c3a2c', pat='grain', pat_col='#6e2a20', pat_map='xz', pat_scale=(1.1, 2.6), pat_amt=0.7,
               boka=('z', 0.2, -0.3, '#5d2219', 0.6))
    makie = toon('makie', '#3b4257', pat='seigaiha', pat_col='#c9a24c', pat_map='xz', pat_scale=(6.0, 12.0))
    rod = toon('rod', '#d6c08c')
    cord = toon('cord', '#9a7a4a', pat='rope', pat_col='#6d5432', pat_map='uv', pat_scale=(22, 1))
    ember = toon('ember', U.SHU)
    ember2 = toon('ember2', U.KIHADA)
    smoke = toon('smoke', '#d9d4c6', boka=('z', 0.45, 0.9, U.SORA, 0.65))
    tassel = toon('tassel', U.BENI, pat='shima', pat_col='#7a2528', pat_map='xz', pat_scale=(28, 1))
    knot = toon('knot', U.MURASAKI)
    sm = U.sumi()
    zb = 0.30
    cyl(0.074, 1.6, (0.62, 0, zb), axis='X', mat=iron, n=8, r2=0.06, smooth=False, rot=(22.5, 0, 0))
    cyl(0.084, 0.11, (1.46, 0, zb), axis='X', mat=iron2, n=8, smooth=False, rot=(22.5, 0, 0))
    for x in (0.08, 0.9, 1.3):
        cyl(0.082, 0.045, (x, 0, zb), axis='X', mat=brass, n=8, smooth=False, rot=(22.5, 0, 0))
    box((0.05, 0.03, 0.05), (1.43, 0, zb + 0.09), mat=brass, bevel=0)
    box((0.06, 0.04, 0.05), (0.04, 0, zb + 0.085), mat=iron2, bevel=0)
    # 총상 (주칠 나무)
    prism([(1.2, zb - 0.02), (1.2, zb - 0.1), (0.4, zb - 0.13), (0.06, zb - 0.15), (-0.14, zb - 0.2),
           (-0.42, -0.08), (-0.56, -0.26), (-0.6, -0.36), (-0.76, -0.33), (-0.80, -0.22), (-0.62, 0.04),
           (-0.42, zb - 0.02), (-0.22, zb + 0.04)], 0.15, lac, bevel=0.0)
    # 손잡이 마키에 판 (먹빛 옻칠 위 금 청해파)
    prism([(-0.24, zb - 0.06), (-0.42, zb - 0.11), (-0.56, 0.0), (-0.68, -0.17), (-0.6, -0.21), (-0.44, -0.05),
           (-0.22, zb - 0.16)], 0.006, makie, y=-0.078, bevel=0)
    prism([(-0.56, -0.26), (-0.6, -0.36), (-0.76, -0.33), (-0.80, -0.22), (-0.75, -0.18), (-0.71, -0.27),
           (-0.6, -0.29)], 0.16, brass, bevel=0)
    cyl(0.018, 1.0, (0.72, 0, zb - 0.155), axis='X', mat=rod, n=8)
    # 기관부: 놋쇠 판 · 화약 접시 · S 자 용두 · 방아쇠
    box((0.36, 0.02, 0.09), (-0.02, -0.08, zb - 0.06), mat=brass, bevel=0)
    box((0.1, 0.05, 0.03), (-0.1, -0.06, zb), mat=brass, bevel=0)
    box((0.1, 0.012, 0.05), (-0.1, -0.09, zb + 0.03), mat=brass, bevel=0)
    sk = dict(bend=1.1, curl=0.5, w_end=0.04, n=18)
    curl(0.14, zb - 0.08, 92, 0.4, 0.065, brass, y=-0.1, depth=0.025, **sk)
    sp = curl_line(0.14, zb - 0.08, 92, 0.4, 0.065, **sk)[-1][0]
    cyl(0.03, 0.03, (0.14, -0.12, zb - 0.08), axis='Y', mat=brass, n=12, outline=False)
    prism([(-0.06, zb - 0.18), (-0.02, zb - 0.18), (-0.06, zb - 0.32), (-0.1, zb - 0.3)], 0.04, brass, bevel=0)
    # 가문: 놋쇠 원 + 세 도모에 (먹)
    disc(-0.47, 0.0, 0.075, brass, y=-0.085, depth=0.01)
    ring = [(-0.47 + math.cos(2 * math.pi * i / 24) * 0.05, math.sin(2 * math.pi * i / 24) * 0.05) for i in range(25)]
    stroke(ring, 0.014, 0.014, sm, y=-0.095, per=2)
    stroke([(-0.47, 0.05), (-0.47, -0.05)], 0.016, 0.016, sm, y=-0.095)
    stroke([(-0.52, 0.0), (-0.42, 0.0)], 0.016, 0.016, sm, y=-0.095)
    # 화승 (노끈) + 불씨 + 연기
    tip = V((sp.x, -0.12, sp.y))
    tube(spline([tuple(tip), (tip.x - 0.14, -0.13, tip.z - 0.06), (-0.34, -0.13, 0.02), (-0.26, -0.13, -0.18),
                 (-0.36, -0.13, -0.42)], 6), 0.02, cord, n=8, name='cord')
    disc(tip.x + 0.04, tip.z + 0.01, 0.035, ember, y=-0.15)
    disc(tip.x + 0.04, tip.z + 0.01, 0.016, ember2, y=-0.16, outline=False)
    sk1 = dict(bend=0.6, curl=-0.25, n=16, w_end=0.06)
    c1 = curl_line(tip.x + 0.05, tip.z + 0.03, 75, 0.32, 0.03, **sk1)
    curl(tip.x + 0.05, tip.z + 0.03, 75, 0.32, 0.03, smoke, y=-0.11, **sk1)
    e, ea = c1[-1][0], math.degrees(c1[-1][1])
    curl(e.x, e.y, ea, 0.42, 0.075, smoke, y=-0.11, bend=0.4, curl=1.3, n=22)
    # 술 (연지 비단 술, 보라 매듭)
    tube(spline([(-0.78, 0.0, -0.32), (-0.82, -0.02, -0.42), (-0.8, -0.02, -0.5)], 4), 0.012, knot, n=6)
    loft([((-0.8, -0.02, -0.49), 0.034, 0.034), ((-0.8, -0.02, -0.55), 0.042, 0.042)], knot, n=12, axis='Z',
         smooth=True)
    prism([(-0.84, -0.56), (-0.76, -0.56), (-0.72, -0.8), (-0.88, -0.8)], 0.06, tassel, y=-0.02, bevel=0)
    for x in (-0.86, -0.82, -0.78, -0.74):
        stroke([(x + 0.02, -0.6), (x + 0.005, -0.79)], 0.006, 0.003, sm, y=-0.06)


# ===================================================================== 호로쿠비야 (焙烙火矢)
def arm_bomb_jp():
    global INK_W
    INK_W = 0.014
    INK2D[0] = True
    _cfg(shape='rect', margin=(0.08, 0.1, 0.08, 0.06), aspect=0.92, seed=23,
         sky=[('#9c3a38', 0.0, 0.26, 0.88, 0.0), ('#5f747e', 1.0, 0.8, 0.6, 0.0)],
         title={'pos': 'tl', 'text': '連鎖爆發', 'sub': '焙烙火矢', 'col': '#e0cf8a', 'subcol': '#d9b9a8',
                'w': 0.06, 'h': 0.32},
         sign={'pos': 'br', 'text': '爆斎画'}, line=(1.0, 1.1))
    clay = toon('clay', '#a2704a', boka=('z', 0.0, 0.36, '#4a3328', 0.92), edge=0.6, edge_col='#5e3b28')
    wood = toon('plug', '#b88a52', pat='grain', pat_col='#8a6236', pat_map='xz', pat_scale=(4, 8))
    rope = toon('rope', '#cdb172', pat='rope', pat_col='#8f7440', pat_map='uv', pat_scale=(16, 1))
    fuse = toon('fuse', '#7d5d3c', pat='rope', pat_col='#4f3a26', pat_map='uv', pat_scale=(30, 1))
    paper = toon('ofuda', U.GOFUN, boka=('z', -0.2, -0.75, '#d8cdb4', 0.7))
    red = toon('seal', U.BENI)
    redcord = toon('redcord', U.SHU, pat='shima', pat_col=U.GOFUN, pat_map='uv', pat_scale=(18, 1), pat_rot=90)
    fire_o = toon('fire_o', U.SHU, boka=('z', 0.75, 1.25, U.TAN, 0.8))
    fire_i = toon('fire_i', U.KIHADA)
    spark = toon('spark', U.TAN)
    sm = U.sumi()
    R = 0.42
    secs = []
    for i in range(17):
        t = i / 16
        a = -math.pi / 2 + math.pi * t
        r = math.cos(a) * R * (1.0 - 0.1 * max(0, math.sin(a)))
        secs.append(((0, 0, math.sin(a) * R * 0.9), max(r, 0.004), max(r, 0.004)))
    loft(secs, clay, n=32, axis='Z', smooth=True, name='pot')
    zt = R * 0.9
    cyl(0.13, 0.07, (0, 0, zt + 0.0), mat=clay, n=24)
    cyl(0.15, 0.03, (0, 0, zt + 0.045), mat=clay, n=24)
    cyl(0.09, 0.12, (0, 0, zt + 0.11), mat=wood, n=16, r2=0.08)
    # 새끼줄 망: 엇갈린 나선 두 갈래 -> 마름모 그물
    def sph(lon, lat, rr=R + 0.018):
        return (math.sin(lon) * math.cos(lat) * rr, -math.cos(lon) * math.cos(lat) * rr,
                math.sin(lat) * rr * 0.9)
    for sg in (1, -1):
        for l0 in range(-150, 151, 30):
            pts = [sph(math.radians(l0 + sg * l * 1.0), math.radians(l)) for l in range(-66, 67, 4)]
            pts = [p for p in pts if p[1] < 0.08]
            if len(pts) > 3:
                tube(pts, 0.014, rope, n=8, name='net')
    for lat in (-66, 64):
        pts = [sph(math.radians(lo), math.radians(lat)) for lo in range(-180, 181, 10)]
        tube(pts, 0.02, rope, n=8, name='ring')
    # 들고 다니는 고리
    tube(spline([(-0.17, -0.02, 0.36), (-0.24, -0.03, 0.62), (0.0, -0.03, 0.8), (0.24, -0.03, 0.62),
                 (0.17, -0.02, 0.36)], 8), 0.022, rope, n=8, name='loop')
    # 심지 + 큰 불꽃 + 불똥
    fz = zt + 0.17
    path = spline([(0.0, -0.02, fz), (0.07, -0.03, fz + 0.1), (0.22, -0.03, fz + 0.12), (0.36, -0.03, fz + 0.24)], 8)
    tube(path, lambda t: 0.024 * (1 - t) + 0.016, fuse, n=8, name='fuse')
    fx, fzz = path[-1].x, path[-1].z
    flame(fx, fzz, 0.4, (fire_o, fire_i), y=-0.06, ang=78, seed=3)
    rnd = random.Random(4)
    for _ in range(11):
        a = math.radians(rnd.uniform(-20, 200)); dd = rnd.uniform(0.3, 0.5)
        cx, cz = fx + math.cos(a) * dd, fzz + 0.12 + math.sin(a) * dd * 0.85
        disc(cx, cz, rnd.uniform(0.01, 0.02), spark, y=-0.1, n=10, outline=rnd.random() < 0.5)
    for a0, c in ((150, 1.4), (30, -1.4), (95, 1.2)):
        a = math.radians(a0)
        curl(fx + math.cos(a) * 0.36, fzz + 0.15 + math.sin(a) * 0.3, a0, 0.12, 0.022, spark, y=-0.1, curl=c, bend=0.3)
    # 부적 (오후다): 망에 붉은 끈으로 묶여 왼쪽 아래로 늘어짐
    ox, oz = -0.4, -0.2
    prism([(ox - 0.075, oz), (ox + 0.075, oz + 0.012), (ox + 0.085, oz - 0.5), (ox - 0.07, oz - 0.51)], 0.01,
          paper, y=-0.5, bevel=0)
    def glyph(cx, cz, s, kind):
        if kind == 0:
            stroke([(cx - s, cz + s * 0.6), (cx + s, cz + s * 0.65)], s * 0.32, s * 0.2, sm, y=-0.52)
            stroke([(cx, cz + s), (cx + s * 0.05, cz - s)], s * 0.3, s * 0.12, sm, y=-0.52)
            stroke([(cx - s * 0.8, cz - s * 0.1), (cx + s * 0.8, cz - s * 0.05)], s * 0.28, s * 0.16, sm, y=-0.52)
        elif kind == 1:
            stroke([(cx - s * 0.9, cz + s * 0.8), (cx + s * 0.9, cz + s * 0.8)], s * 0.3, s * 0.18, sm, y=-0.52)
            stroke([(cx - s * 0.1, cz + s * 0.8), (cx - s * 0.7, cz - s)], s * 0.3, s * 0.1, sm, y=-0.52)
            stroke([(cx + s * 0.05, cz + s * 0.2), (cx + s * 0.8, cz - s)], s * 0.3, s * 0.14, sm, y=-0.52)
        else:
            stroke([(cx - s * 0.7, cz + s), (cx - s * 0.7, cz - s)], s * 0.28, s * 0.16, sm, y=-0.52)
            stroke([(cx - s * 0.7, cz + s), (cx + s * 0.7, cz + s), (cx + s * 0.65, cz - s)], s * 0.28, s * 0.14,
                   sm, y=-0.52)
            stroke([(cx - s * 0.6, cz), (cx + s * 0.6, cz)], s * 0.24, s * 0.14, sm, y=-0.52)
    for i, kd in enumerate((0, 1, 2)):
        glyph(ox + 0.005, oz - 0.08 - i * 0.12, 0.04, kd)
    prism([(ox - 0.035, oz - 0.41), (ox + 0.045, oz - 0.41), (ox + 0.05, oz - 0.48), (ox - 0.03, oz - 0.48)], 0.01,
          red, y=-0.52, bevel=0)
    tube(spline([(ox, -0.5, oz + 0.01), (-0.38, -0.45, -0.08), (-0.33, -0.4, -0.02)], 6), 0.014, redcord, n=8)
    tube(spline([(ox, -0.52, oz + 0.01), (ox - 0.08, -0.52, oz - 0.08), (ox - 0.12, -0.52, oz - 0.2)], 6),
         lambda t: 0.013 * (1 - t) + 0.005, redcord, n=8)
    tube(spline([(ox, -0.52, oz + 0.01), (ox - 0.03, -0.52, oz - 0.12), (ox - 0.02, -0.52, oz - 0.26)], 6),
         lambda t: 0.013 * (1 - t) + 0.005, redcord, n=8)


# ===================================================================== 오카미 (일본 늑대): 바위 위 으르렁, 달
def arm_su_wolf():
    _cfg(shape='fan', margin=(0.05, 0.26, 0.05, -0.12), aspect=1.08, seed=31,
         sky=[('#36435a', 0.0, 0.78, 0.95, 0.0)], moon=(0.6, 0.3, 0.17, '#eddcab'),
         title={'pos': 'tl', 'text': '連鎖爆發', 'sub': '狼', 'col': '#d9c37a', 'subcol': '#c9cfc4',
                'w': 0.052, 'h': 0.3, 'dx': 0.1, 'dy': 0.06},
         sign={'pos': 'tr', 'text': '爆斎画', 'dx': -0.1, 'dy': 0.1, 'kiwame': False}, line=(1.0, 1.0))
    rnd = random.Random(5)
    global INK_W
    INK_W = 0.017
    INK2D[0] = True
    fur = toon('fur', '#a89a84', boka=('z', 0.64, 0.92, '#57534e', 0.9), boka2=('z', 0.56, 0.38, '#e2d6bc', 0.8))
    far = toon('farfur', '#7c766d', boka=('z', 0.45, 0.05, '#4f4b46', 0.5))
    earin = toon('earin', '#8d6f5c')
    mouth = toon('mouth', U.BENI)
    gum = toon('gum', '#c9706a')
    tooth = toon('tooth', U.GOFUN)
    eye = toon('eye', U.KIHADA)
    rock = toon('rock', '#7d8a8c', boka=('z', -0.12, 0.03, '#3c4d5c', 0.85), boka2=('z', -0.2, -0.45, '#5d6a70', 0.6))
    moss = toon('moss', U.KUSA)
    grass = toon('grass', '#8a8f5a', boka=('z', 0.0, 0.45, '#b9a160', 0.8))
    plume = toon('plume', '#c8ab72')
    sm = U.sumi()
    # --- 몸통 (목 · 가슴 · 배 · 엉덩이)
    body = closed([(0.18, 0.9), (0.36, 0.88), (0.5, 0.8), (0.56, 0.62), (0.5, 0.54), (0.44, 0.48), (0.34, 0.42),
                   (0.15, 0.4), (-0.05, 0.44), (-0.25, 0.52), (-0.42, 0.52), (-0.58, 0.5), (-0.67, 0.6),
                   (-0.65, 0.74), (-0.5, 0.8), (-0.25, 0.79), (0.0, 0.83)], 10)
    zone_hack = lambda x, z: z > 0.8 and -0.1 < x < 0.5
    zone_chest = lambda x, z: x > 0.3 and z < 0.62 and z > 0.41
    zone_belly = lambda x, z: z < 0.52 and -0.45 < x < 0.3
    zone_rump = lambda x, z: x < -0.6 and z < 0.72
    body = furry(body, zone_hack, 0.03, (-0.7, 0.5), 2, rnd)
    body = furry(body, zone_chest, 0.022, (0.0, -1.0), 2, rnd)
    body = furry(body, zone_belly, 0.02, (-0.4, -1.0), 2, rnd)
    body = furry(body, zone_rump, 0.016, (-0.3, -1.0), 2, rnd)
    blob(body, fur, y=0.0)
    kebori(body, zone_hack, sm, -0.08, L=0.07, w=0.008, flow=(-0.7, 0.5), every=2, rnd=rnd)
    kebori(body, zone_chest, sm, -0.08, L=0.05, w=0.008, flow=(0.0, -1.0), every=2, rnd=rnd)
    kebori(body, zone_belly, sm, -0.08, L=0.04, w=0.007, flow=(-0.4, -1.0), every=3, rnd=rnd)
    # 꼬리 (낮게 뻗음, 숱 많음)
    tl, tpoly = limb([(-0.6, 0.76), (-0.78, 0.64), (-0.88, 0.44), (-0.87, 0.2)], [0.08, 0.15, 0.14, 0.02], fur,
                     y=0.03, outline=False)
    bpy.data.objects.remove(tl)
    tpoly = furry(tpoly, lambda x, z: z < 0.7, 0.024, (-0.2, -1.0), 2, rnd)
    blob(tpoly, fur, y=0.03, clip=lambda x, z: not (x > -0.68 and z > 0.62))
    kebori(tpoly, lambda x, z: z < 0.66, sm, -0.08, L=0.05, w=0.007, flow=(-0.2, -1.0), every=2, rnd=rnd)
    # --- 다리: 먼 쪽 (짙게, 뒤) / 가까운 쪽
    def paw(x0, mat, y):
        blob(closed([(x0 - 0.045, 0.085), (x0 + 0.05, 0.095), (x0 + 0.14, 0.05), (x0 + 0.16, 0.005),
                     (x0 - 0.045, 0.0)], 5), mat, y=y)
        for dx in (0.06, 0.1):
            stroke([(x0 + dx, 0.06), (x0 + dx + 0.01, 0.02)], 0.01, 0.004, sm, y=y - 0.03)
    for pts, ws, x0 in (([(0.12, 0.66), (0.1, 0.42), (0.06, 0.14), (0.08, 0.05)], [0.17, 0.13, 0.085, 0.078], 0.06),
                        ([(-0.4, 0.7), (-0.3, 0.42), (-0.48, 0.22), (-0.46, 0.05)],
                         [0.25, 0.16, 0.095, 0.08], -0.48)):
        limb(pts, ws, far, y=0.07, clip=lambda x, z: z < 0.5)
        paw(x0, far, 0.07)
    for pts, ws, x0 in (([(0.2, 0.84), (0.27, 0.62), (0.25, 0.42), (0.32, 0.14), (0.35, 0.05)],
                         [0.03, 0.23, 0.15, 0.09, 0.08], 0.33),
                        ([(-0.46, 0.82), (-0.53, 0.62), (-0.42, 0.42), (-0.6, 0.22), (-0.57, 0.05)],
                         [0.04, 0.3, 0.18, 0.1, 0.082], -0.6)):
        _, lp = limb(pts, ws, fur, y=-0.05, per=8, clip=lambda x, z: z < 0.68)
        paw(x0, fur, -0.05)
        kebori(lp, lambda x, z: 0.28 < z < 0.6, sm, -0.09, L=0.04, w=0.007, flow=(-0.5, -1.0), every=3, rnd=rnd,
               inset=0.5)
    # 어깨 · 허벅지 결
    hairs(0.33, 0.68, 250, 4, 0.09, sm, -0.1, gap=0.02, bend=-14, rnd=rnd)
    hairs(-0.5, 0.66, 245, 5, 0.1, sm, -0.1, gap=0.022, bend=14, rnd=rnd)
    hairs(0.42, 0.78, 215, 4, 0.08, sm, -0.1, gap=0.018, bend=-10, rnd=rnd)
    hairs(0.0, 0.74, 200, 4, 0.08, sm, -0.1, gap=0.02, bend=8, rnd=rnd)
    # --- 머리 (낮게 내밀고 으르렁)
    blob(closed([(0.440, 0.880), (0.390, 0.980), (0.540, 0.820)], 4), fur, y=0.02)          # 귀 (뒤로 젖힘)
    blob(closed([(0.450, 0.860), (0.420, 0.930), (0.500, 0.840)], 4), earin, y=0.0, outline=False)
    head = closed([(0.420, 0.800), (0.560, 0.830), (0.700, 0.770), (0.840, 0.720), (0.960, 0.690), (1.010, 0.650), (1.000, 0.600),
                   (0.900, 0.585), (0.780, 0.565), (0.710, 0.550), (0.620, 0.520), (0.520, 0.540), (0.440, 0.620)], 8)
    zone_cheek = lambda x, z: x < 0.74 and z < 0.7
    head = furry(head, zone_cheek, 0.03, (-1.080, -0.480), 3, rnd)
    blob(head, fur, y=-0.02)
    kebori(head, zone_cheek, sm, -0.1, L=0.05, flow=(-1.0, -0.4), every=3, rnd=rnd)
    blob(closed([(0.700, 0.555), (0.800, 0.500), (0.880, 0.452), (0.935, 0.428), (0.905, 0.402), (0.770, 0.428),
                 (0.650, 0.490)], 6), fur, y=-0.015)                                      # 아래턱 (벌림)
    blob([(0.690, 0.565), (0.985, 0.612), (0.935, 0.442), (0.710, 0.518)], mouth, y=0.01)
    blob(closed([(0.720, 0.565), (0.920, 0.592), (0.980, 0.600), (0.920, 0.580), (0.760, 0.558)], 3), gum, y=-0.04,
         outline=False)
    for tri in (((0.920, 0.590), (0.948, 0.590), (0.936, 0.520)), ((0.870, 0.584), (0.888, 0.584), (0.880, 0.552)),
                ((0.820, 0.577), (0.836, 0.577), (0.828, 0.550)), ((0.868, 0.462), (0.896, 0.452), (0.893, 0.53)),
                ((0.812, 0.487), (0.83, 0.478), (0.83, 0.512))):
        blob(list(tri), tooth, y=-0.035, depth=0.01)
    blob(closed([(0.975, 0.695), (1.020, 0.672), (1.018, 0.632), (0.980, 0.635)], 4), sm, y=-0.04, outline=False)
    blob(closed([(0.675, 0.695), (0.720, 0.715), (0.758, 0.700), (0.720, 0.685)], 4), eye, y=-0.04, depth=0.01)
    blob(closed([(0.723, 0.710), (0.735, 0.710), (0.735, 0.690), (0.723, 0.690)], 3), sm, y=-0.05, outline=False)
    stroke([(0.620, 0.755), (0.700, 0.740), (0.780, 0.710)], 0.026, 0.006, sm, y=-0.05)       # 성난 눈썹
    for x0 in (0.81, 0.86, 0.91):
        zz = 0.705 - (x0 - 0.81) * 0.3
        stroke([(x0, zz), (x0 + 0.012, zz - 0.018), (x0 + 0.016, zz - 0.036)], 0.011, 0.003, sm, y=-0.05)
    stroke([(0.720, 0.552), (0.820, 0.566), (0.920, 0.584), (0.990, 0.600)], 0.012, 0.004, sm, y=-0.05)
    stroke([(0.580, 0.700), (0.620, 0.640), (0.660, 0.600)], 0.014, 0.004, sm, y=-0.05)         # 뺨 선
    # --- 바위 (위 짙은 쪽빛 보카시 · 이끼 점 · 금)
    blob(closed([(-1.12, 0.0), (-0.86, 0.035), (-0.55, 0.0), (-0.25, 0.025), (0.15, 0.0), (0.5, 0.02),
                 (0.74, -0.02), (0.84, -0.14), (0.9, -0.4), (0.98, -0.7), (-1.14, -0.7), (-1.16, -0.2)], 5),
         rock, y=0.2)
    for _ in range(26):
        x = rnd.uniform(-1.05, 0.75); z = rnd.uniform(-0.05, 0.01)
        disc(x, z, rnd.uniform(0.01, 0.018), moss if rnd.random() < 0.6 else sm, y=0.1, n=8, outline=False)
    for pts in (((0.62, -0.04), (0.66, -0.16), (0.62, -0.3)), ((-0.2, -0.08), (-0.14, -0.2), (-0.18, -0.34)),
                ((-0.7, -0.06), (-0.76, -0.18)), ((0.2, -0.1), (0.26, -0.22))):
        stroke(list(pts), 0.016, 0.003, sm, y=0.1)
    # --- 억새 (앞)
    for x0, ang, L, c in ((-1.06, 100, 0.56, 0.4), (-0.98, 78, 0.42, -0.7), (-1.12, 112, 0.46, 0.6),
                          (0.84, 80, 0.42, -0.5), (0.92, 70, 0.5, -0.5), (0.76, 96, 0.3, 0.6)):
        curl(x0, -0.12, ang, L, 0.032, grass, y=-0.25, curl=c, bend=0.3, n=16, pw=1.2, ink=0.008)


# ===================================================================== 류: 구름 속 용 + 여의주 (세로 판)
def arm_dragon():
    global INK_W
    INK_W = 0.014
    INK2D[0] = True
    _cfg(shape='rect', margin=(0.05, 0.05, 0.05, 0.05), aspect=0.8, seed=41,
         sky=[('#2c3646', 0.0, 0.62, 0.95, 0.15), ('#58606a', 1.0, 0.7, 0.6, 0.0)],
         title={'pos': 'tl', 'text': '連鎖爆發', 'sub': '龍', 'col': '#d8c070', 'subcol': '#cfc1a0',
                'w': 0.06, 'h': 0.3},
         sign={'pos': 'br', 'text': '爆斎画', 'kiwame': False}, line=(1.0, 1.0))
    rnd = random.Random(9)
    body = toon('ryu', '#6d8a64', pat='uroko', pat_col='#3c5a46', pat_map='uv', pat_scale=(9.5, 4.0),
                edge=0.55, edge_col='#33504a')
    limbm = toon('ryu_leg', '#6d8a64', boka=('x', -0.2, 0.6, '#4c6a52', 0.3))
    belly = toon('ryu_belly', '#d6b35e', boka=('z', 0.9, -0.5, '#c08a3c', 0.5))
    mane = toon('mane', U.SHU, boka=('z', 1.2, 0.6, U.TAN, 0.5))
    spine = toon('spine', U.TAN)
    horn = toon('horn', '#e2cfa0', boka=('x', 0.3, 0.05, '#a88552', 0.8))
    claw = toon('claw', U.GOFUN)
    mouth = toon('mouth', U.BENI)
    tongue = toon('tongue', '#cf6a5a')
    tooth = toon('tooth', U.GOFUN)
    eyew = toon('eyew', U.GOFUN)
    eye = toon('eye', U.KIHADA)
    cloud = toon('cloud', '#e4dccb', boka=('z', 0.0, -0.12, '#a3a7a8', 0.75))
    cloud2 = toon('cloud2', '#e4dccb', boka=('z', -0.28, -0.44, '#a3a7a8', 0.75))
    pearl = toon('pearl', '#e9e4d2', boka=('z', 0.92, 0.78, '#8fb0c0', 0.7))
    fire = toon('fire', U.SHU)
    sm = U.sumi()
    # --- 몸 (굽이: 구름 뒤로 들락날락)
    ctrl = [(0.3, 0.97), (0.12, 0.93), (-0.12, 0.83), (-0.3, 0.64), (-0.26, 0.4), (-0.02, 0.26), (0.3, 0.18),
            (0.5, 0.0), (0.36, -0.2), (0.04, -0.28), (-0.28, -0.36), (-0.5, -0.56), (-0.56, -0.74)]
    path = spline([(x, 0, z) for x, z in ctrl], 12)
    n = len(path)
    def rad(t):
        return 0.09 + 0.02 * math.sin(min(1, t / 0.4) * math.pi / 2) if t < 0.45 else max(0.012, 0.11 * (1 - ((t - 0.45) / 0.55) ** 1.4))
    R = [rad(i / (n - 1)) for i in range(n)]
    tube(path, R, body, n=16, name='ryu_body', outline=False)
    P2 = [(p.x, p.z) for p in path]
    nr = []
    for i in range(n):
        a, b = P2[max(i - 1, 0)], P2[min(i + 1, n - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]; L = math.hypot(tx, tz) or 1
        nr.append((-tz / L, tx / L))
    off = lambda i, f: (P2[i][0] + nr[i][0] * R[i] * f, P2[i][1] + nr[i][1] * R[i] * f)
    # 배 비늘 띠 (-n 쪽) + 마디 먹선
    band = [off(i, -0.3) for i in range(n)] + [off(i, -0.97) for i in range(n)][::-1]
    prism(band, 0.01, belly, y=-0.2, bevel=0, outline=False)
    for i in range(3, n - 4, 3):
        stroke([off(i, -0.32), off(i + 1, -0.66), off(i, -0.96)], 0.009, 0.004, sm, y=-0.215, per=2)
    # 등 지느러미 가시 (+n 쪽, 뒤)
    for i in range(4, n - 8, 4):
        t = (P2[i + 1][0] - P2[i][0], P2[i + 1][1] - P2[i][1]); tl = math.hypot(*t) or 1; t = (t[0] / tl, t[1] / tl)
        b0 = off(i, 0.8); b1 = off(i + 3, 0.8)
        tip = off(i + 1, 1.0 + 0.9 * (1 - i / n))
        tip = (tip[0] - t[0] * 0.03, tip[1] - t[1] * 0.03)
        blob([b0, tip, b1], spine, y=0.06, ink=0.008)
    # 몸 윤곽 먹선 (양쪽), 굵기는 몸 굵기 따라
    for f in (1.0, -1.0):
        pts = [off(i, f * 0.98) for i in range(n)]
        ws = [INK_W * (0.45 + 0.55 * min(1.0, R[i] / 0.1)) * (0.4 + 0.6 * min(1.0, i / 4, (n - 1 - i) / 6)) for i in range(n)]
        strip(pts, ws, sm, -0.21)
    # 꼬리 끝 불꽃 술
    e = P2[-1]
    for ang, L, c in ((200, 0.22, -1.2), (240, 0.18, 1.1), (165, 0.16, 1.2)):
        curl(e[0], e[1], ang, L, 0.07, mane, y=-0.05, curl=c, bend=0.3, ink=0.009)

    # --- 다리: 굵은 팔 -> 가는 팔뚝 -> 발목 덩이 + 세 발톱, 팔꿈치 불꽃 술. 몸에 붙는 쪽은 먹선 안 그림
    def near_body(x, z):
        return min((x - P2[i][0]) ** 2 + (z - P2[i][1]) ** 2 - (R[i] * 1.05) ** 2 for i in range(0, n, 2)) < 0
    def leg(pts, ws, ang, y):
        _, lp = limb(pts, ws, limbm, y=y, ink=0.011, per=8, clip=lambda x, z: not near_body(x, z))
        el = pts[len(pts) // 2]
        for a2, L2, c2 in ((ang + 160, 0.17, 1.3), (ang + 200, 0.13, -1.3)):
            curl(el[0], el[1], a2, L2, 0.055, mane, y=y + 0.02, curl=c2, bend=0.2, ink=0.008)
        wx, wz = pts[-1]
        disc(wx, wz, ws[-1] * 0.75, limbm, y=y - 0.005, ink=0.009)
        for da in (-42, 0, 42):
            a = math.radians(ang + da)
            p0 = (wx + math.cos(a) * ws[-1] * 0.55, wz + math.sin(a) * ws[-1] * 0.55)
            curl(p0[0], p0[1], ang + da, 0.11, 0.03, claw, y=y - 0.012, curl=-0.9, bend=0.25, n=10, ink=0.007)
    leg([(0.0, 0.86), (0.05, 0.76), (0.12, 0.69), (0.24, 0.71), (0.33, 0.74)], [0.13, 0.11, 0.08, 0.06, 0.055], 15,
        -0.25)
    leg([(-0.24, 0.74), (-0.34, 0.7), (-0.44, 0.74), (-0.48, 0.84)], [0.12, 0.09, 0.065, 0.05], 95, 0.05)
    leg([(0.42, 0.1), (0.54, 0.14), (0.64, 0.1), (0.7, -0.02)], [0.13, 0.1, 0.07, 0.055], -55, -0.25)
    leg([(0.08, -0.26), (0.06, -0.4), (0.04, -0.5), (0.14, -0.58)], [0.12, 0.09, 0.065, 0.05], -15, 0.05)

    # --- 머리 (오른쪽 위, 벌린 입)
    hy = -0.26
    before = {o.name for o in bpy.context.scene.objects}
    for (bx, bz), s in (((0.33, 1.12), 1.0), ((0.37, 1.13), 0.85)):          # 사슴뿔 둘
        limb([(bx, bz), (bx - 0.1, bz + 0.12), (bx - 0.26, bz + 0.2)], [0.045 * s, 0.03 * s, 0.01], horn,
             y=hy + 0.04 + (0.02 if s < 1 else 0), ink=0.009)
        limb([(bx - 0.12, bz + 0.13), (bx - 0.1, bz + 0.24)], [0.025 * s, 0.008], horn, y=hy + 0.035, ink=0.008)
    for x, z, ang, L, c in ((0.3, 1.08, 165, 0.3, 1.2), (0.28, 1.0, 190, 0.32, -1.3), (0.22, 0.94, 205, 0.26, 1.3),
                            (0.12, 0.96, 175, 0.24, -1.2), (0.0, 0.9, 190, 0.22, 1.3), (-0.1, 0.84, 205, 0.2, -1.2)):
        curl(x, z, ang, L, 0.09, mane, y=hy + 0.08, curl=c, bend=0.35, ink=0.01)          # 갈기
    blob(closed([(0.27, 1.08), (0.36, 1.135), (0.46, 1.125), (0.53, 1.095), (0.63, 1.075), (0.7, 1.11),
                 (0.765, 1.085), (0.775, 1.035), (0.7, 1.005), (0.58, 0.995), (0.46, 0.98), (0.37, 0.965),
                 (0.29, 0.97), (0.25, 1.02)], 6), limbm, y=hy)
    blob(closed([(0.46, 0.975), (0.56, 0.945), (0.66, 0.905), (0.725, 0.885), (0.7, 0.858), (0.56, 0.875),
                 (0.42, 0.92)], 5), limbm, y=hy + 0.01)                                   # 아래턱
    blob([(0.44, 0.985), (0.765, 1.012), (0.73, 0.885), (0.46, 0.952)], mouth, y=hy + 0.03)
    curl(0.52, 0.94, 0, 0.3, 0.05, tongue, y=hy + 0.02, curl=0.9, bend=0.4, ink=0.008)     # 혀
    for tri in (((0.7, 1.008), (0.722, 1.01), (0.712, 0.955)), ((0.62, 1.0), (0.638, 1.0), (0.63, 0.965)),
                ((0.66, 0.9), (0.68, 0.895), (0.674, 0.945)), ((0.58, 0.92), (0.596, 0.915), (0.592, 0.95))):
        blob(list(tri), tooth, y=hy - 0.03, depth=0.01, ink=0.005)
    blob(closed([(0.455, 1.07), (0.49, 1.092), (0.53, 1.088), (0.545, 1.068), (0.5, 1.058)], 4), eye, y=hy - 0.03,
         ink=0.009)                                                                    # 치켜뜬 눈
    blob(closed([(0.5, 1.088), (0.512, 1.088), (0.514, 1.062), (0.502, 1.062)], 3), sm, y=hy - 0.04, outline=False)
    curl(0.53, 1.12, 160, 0.2, 0.05, horn, y=hy - 0.02, curl=1.2, bend=0.3, ink=0.008)     # 눈썹 불꽃
    curl(0.75, 1.1, 150, 0.08, 0.02, sm, y=hy - 0.04, curl=1.5, bend=0.4, outline=False)    # 콧구멍
    stroke([(0.74, 1.06), (0.86, 1.14), (0.98, 1.18), (1.06, 1.28), (1.02, 1.36)], 0.014, 0.003, sm, y=hy - 0.04)
    stroke([(0.7, 0.9), (0.8, 0.82), (0.88, 0.72), (0.86, 0.62)], 0.013, 0.003, sm, y=hy - 0.04)   # 수염
    for x, ang, c in ((0.5, 255, -1.2), (0.58, 262, 1.2), (0.44, 245, 1.1)):
        curl(x, 0.9, ang, 0.18, 0.06, mane, y=hy + 0.03, curl=c, bend=0.3, ink=0.008)      # 턱수염
    piv = V((0.3, 0, 1.0))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            for v in ob.data.vertices:
                v.co.x = piv.x + (v.co.x - piv.x) * 1.22
                v.co.z = piv.z + (v.co.z - piv.z) * 1.22
    # --- 여의주 + 불꽃
    px, pz, pr = 0.98, 0.82, 0.08
    for ang, L, c in ((60, 0.2, 1.2), (100, 0.24, -1.0), (140, 0.18, 1.2), (20, 0.16, -1.2), (180, 0.14, 1.3)):
        a = math.radians(ang)
        curl(px + math.cos(a) * pr * 0.6, pz + math.sin(a) * pr * 0.6, ang, L, 0.06, fire, y=-0.28, curl=c,
             bend=0.3, ink=0.008)
    disc(px, pz, pr, pearl, y=-0.32, n=32, ink=0.01)
    # --- 구름 (앞): 몸을 가림
    kumo([(-0.5, 0.48, 0.1), (-0.36, 0.52, 0.13), (-0.2, 0.5, 0.11), (-0.06, 0.47, 0.09)], cloud, y=-0.45)
    kumo([(-0.2, -0.3, 0.1), (-0.04, -0.27, 0.14), (0.14, -0.3, 0.12), (0.32, -0.28, 0.13), (0.5, -0.32, 0.1),
          (0.64, -0.36, 0.07)], cloud2, y=-0.45)
    kumo([(-0.66, -0.66, 0.08), (-0.5, -0.64, 0.11), (-0.34, -0.68, 0.08)], cloud2, y=-0.45)


def kumo(lobes, mat, y, swirl=True, ink=None, flat=0.55):
    """서운 (판화 구름): 둥근 덩이들의 윗선 + 납작한 아랫선, 덩이마다 먹 소용돌이."""
    x0 = min(cx - r for cx, cz, r in lobes) + 0.002
    x1 = max(cx + r for cx, cz, r in lobes) - 0.002
    top, bot = [], []
    N = 90
    for i in range(N + 1):
        x = x0 + (x1 - x0) * i / N
        hs = [(cz, math.sqrt(max(0.0, r * r - (x - cx) ** 2))) for cx, cz, r in lobes if abs(x - cx) < r]
        if not hs:
            continue
        top.append((x, max(cz + h for cz, h in hs)))
        bot.append((x, min(cz - h * flat for cz, h in hs)))
    poly = top + bot[::-1]
    blob(poly, mat, y=y, ink=ink)
    if swirl:
        for cx, cz, r in lobes:
            pts = []
            for k in range(14):
                a = math.radians(200 - k * 22)
                rr = r * (0.62 - k * 0.032)
                pts.append((cx + math.cos(a) * rr, cz + r * 0.12 + math.sin(a) * rr * 0.8))
            stroke(pts, (ink or INK_W) * 0.7, 0.002, U.sumi(), y=y - 0.03, per=2)


# ===================================================================== 4차 (12-05): 판화에 딱 맞는 무기 넷
def _board():
    """판 컷 (C11_CUT=board): 화지 · 하늘 · 바위 같은 받침 없이 대상만."""
    import os
    return os.environ.get('C11_CUT') == 'board'


def _mirror_x(before):
    """새로 만든 메시를 좌우로 뒤집음 (호쿠사이 파도는 왼쪽으로 말림)."""
    from mathutils import Matrix
    M = Matrix.Scale(-1, 4, (1, 0, 0))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)
            bm = bmesh.new(); bm.from_mesh(ob.data)
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.to_mesh(ob.data); bm.free()


def _xform(before, rx=0.0, ry=0.0, s=1.0):
    from mathutils import Matrix
    M = Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rx), 4, 'X') @ \
        Matrix.Diagonal(Vector((s, s, s, 1)))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)


def zigzag(pts, w0, w1):
    """번개: 꺾인 점열을 굵기 w0 -> w1 로 (모서리는 날카롭게)."""
    n = len(pts)
    ws = [w0 + (w1 - w0) * i / (n - 1) for i in range(n)]
    return ribbon(pts, ws)


def bolt(pts, w0, w1, outer, inner, y, branches=()):
    blob(zigzag(pts, w0, w1), outer, y=y, ink=INK_W * 0.8, corner=40)
    blob(zigzag(pts, w0 * 0.42, w1 * 0.3), inner, y=y - 0.008, outline=False)
    for bp in branches:
        blob(zigzag(bp, w0 * 0.45, w1 * 0.6), outer, y=y + 0.004, ink=INK_W * 0.6, corner=40)


# ----------------------------------------------------------------- 해일 (4차: 왼쪽으로 말림 · 판 컷은 큰 파도만)
def arm_tsunami():
    global INK_W
    INK_W = 0.016
    INK2D[0] = True
    b = _board()
    _cfg(shape='rect', margin=(-0.12, 0.05, -0.12, -0.04), aspect=1.3, seed=53,
         sky=[('#7c7d80', 0.0, 0.34, 0.75, 0.0)],
         title={'pos': 'tr', 'text': '連鎖爆發', 'col': '#d9c37a', 'w': 0.045, 'h': 0.32},
         sign={'pos': 'tr', 'text': '爆斎画', 'kiwame': False, 'dx': -0.065, 'dy': 0.0}, line=(1.0, 1.0),
         halo=('#b9cdd3', 0.85))
    rnd = random.Random(13)
    b0 = {o.name for o in bpy.context.scene.objects}
    wave = toon('wave', U.BERO, boka=('z', 0.3, -0.5, U.AI, 0.55))
    deep = toon('deep', U.AI, boka=('z', 0.5, -0.2, '#22344f', 0.6))
    foam = toon('foam', '#ece4d0')
    line_w = toon('wline', '#d9dfdc')
    sea = toon('sea', U.BERO, boka=('z', -0.3, -0.6, U.AI, 0.7))

    def bands(cen, f0, f1, t0=0.0, t1=1.0):
        Lf, Rr = [], []
        for c, aa, t, wi in cen:
            if t < t0 or t > t1:
                continue
            nx, nz = -math.sin(aa), math.cos(aa)
            Lf.append((c.x + nx * wi * f1, c.y + nz * wi * f1)); Rr.append((c.x + nx * wi * f0, c.y + nz * wi * f0))
        return Lf + Rr[::-1], Lf, Rr

    def big_wave(x0, z0, ang, L, w, curl_, y, claws=True, s=1.0, n=70, pw=1.15, bend=0.5):
        cen = curl_line(x0, z0, ang, L, w, bend=bend, curl=curl_, n=n, pw=pw, w_end=0.0)
        body, outer, inner = bands(cen, -0.5, 0.5)
        blob(body, wave, y=y)
        d, _, _ = bands(cen, -0.5, -0.18, 0.0, 0.97)
        blob(d, deep, y=y - 0.01, outline=False)
        for f, t0, t1 in ((0.36, 0.02, 0.62), (0.24, 0.05, 0.72), (0.12, 0.08, 0.8), (0.0, 0.12, 0.86),
                          (-0.12, 0.2, 0.8), (0.44, 0.0, 0.45)):
            pts = [(c.x - math.sin(aa) * wi * f, c.y + math.cos(aa) * wi * f) for c, aa, t, wi in cen if t0 < t < t1]
            if len(pts) > 2:
                ws = [0.022 * s * math.sin(math.pi * i / (len(pts) - 1)) + 0.002 for i in range(len(pts))]
                strip(pts, ws, line_w, y - 0.02)
        fb, fo, fi = bands(cen, 0.05, 0.5, 0.8, 0.995)
        blob(fb, foam, y=y - 0.03)
        if claws:
            for c, aa, t, wi in cen:
                if not (0.42 < t < 0.97) or rnd.random() > 0.38:
                    continue
                nx, nz = -math.sin(aa), math.cos(aa)
                bx, bz = c.x + nx * wi * 0.4, c.y + nz * wi * 0.4
                fa = math.degrees(aa) + 62 + rnd.uniform(-10, 10)
                ln = 0.3 * s * rnd.uniform(0.75, 1.15) * (1.2 - t * 0.55)
                curl(bx, bz, fa, ln, ln * 0.4, foam, y=y - 0.04, curl=-1.4, bend=0.45, n=14,
                     ink=INK_W * 0.55 * (0.5 + 0.5 * s))
                curl(bx + nx * ln * 0.25, bz + nz * ln * 0.25, fa + 28, ln * 0.55, ln * 0.22, foam, y=y - 0.045,
                     curl=-1.6, bend=0.4, n=10, ink=INK_W * 0.45 * (0.5 + 0.5 * s))
        return cen

    cen = big_wave(-0.72, -0.78, 72, 2.55, 1.1, -1.12, 0.0)
    for _ in range(40 if not b else 18):
        x = rnd.uniform(0.0, 0.9); z = rnd.uniform(0.0, 0.95)
        if b and (x > 0.75 or z < 0.3):
            continue
        disc(x, z, rnd.uniform(0.008, 0.017) * (1.6 if b else 1.0), foam, y=-0.3, n=8, ink=0.004)
    if not b:
        big_wave(0.62, -0.6, 80, 0.95, 0.42, -1.1, 0.1, s=0.6)
        big_wave(0.05, -0.72, 78, 0.64, 0.3, -1.15, 0.05, s=0.45)
        top = [(-1.6 + 3.2 * i / 60, -0.52 + 0.03 * math.sin(i * 0.9)) for i in range(61)]
        blob(top + [(1.6, -0.95), (-1.6, -0.95)], sea, y=-0.08, clip=lambda x, z: z > -0.6)
        for k in range(4):
            z = -0.6 - k * 0.075
            pts = [(-1.6 + 3.2 * i / 40, z + 0.012 * math.sin(i * 0.8 + k)) for i in range(41)]
            strip(pts, [0.007] * 41, line_w, -0.11)
    _mirror_x(b0)


# ----------------------------------------------------------------- 폭풍 속 도리이 (번개가 문을 꿰뚫음)
def arm_t_torii():
    global INK_W
    INK_W = 0.016
    INK2D[0] = True
    b = _board()
    _cfg(shape='rect', margin=(0.06, 0.04, 0.06, 0.02), aspect=0.8, seed=71,
         sky=[('#2b303d', 0.0, 0.62, 0.96, 0.25), ('#7d8a92', 0.62, 0.9, 0.5, 0.0)],
         title={'pos': 'tl', 'text': '連鎖爆發', 'sub': '雷鳥居', 'col': '#d9c37a', 'subcol': '#c9cfc4',
                'w': 0.06, 'h': 0.3},
         sign={'pos': 'br', 'text': '爆斎画', 'kiwame': False, 'dy': -0.25}, line=(1.0, 1.0),
         halo=('#ead79a', 0.9))
    rnd = random.Random(71)
    shu = toon('t_shu', U.SHU, boka=('z', -0.1, -0.75, '#9a3b25', 0.55))
    shu2 = toon('t_shu2', '#c8603c')
    blk = U.sumi('t_black')
    plaque = toon('t_plaque', '#2e3a4a')
    gold = toon('t_gold', U.KIHADA)
    bolt_o = toon('t_bolt', '#f0d77a', boka=('z', 1.2, -0.6, '#f4e7b8', 0.5))
    bolt_i = toon('t_bolt_i', '#fbf5df')
    rock = toon('t_rock', '#6d6a64', boka=('z', -0.65, -0.95, '#3d3d40', 0.8))
    rock2 = toon('t_rock2', '#8b8274', boka=('z', -0.7, -0.95, '#55504a', 0.8))
    sea = toon('t_sea', U.AI, pat='stripe', pat_col='#5d7a94', pat_map='xz', pat_scale=(1.0, 6.0))
    rain = toon('t_rain', '#54606c')
    rain2 = toon('t_rain2', '#9aa6ae')
    sm = U.sumi()
    # 기둥 (조금 안으로 기욺) + 검은 받침 (가메바라)
    for s_ in (-1, 1):
        xb, xt = s_ * 0.44, s_ * 0.4
        blob([(xb - 0.07, -0.72), (xb + 0.07, -0.72), (xt + 0.06, 0.56), (xt - 0.06, 0.56)], shu, y=0.0)
        blob([(xb - 0.085, -0.8), (xb + 0.085, -0.8), (xb + 0.075, -0.7), (xb - 0.075, -0.7)], blk, y=-0.01,
             outline=False)
        # 기둥 위 · 아래 그늘 띠 (보카시 대신 가는 먹)
    # 누키 (아래 가로대: 기둥 밖으로 나옴)
    blob([(-0.66, 0.33), (0.66, 0.33), (0.66, 0.41), (-0.66, 0.41)], shu, y=-0.02)
    # 가쿠즈카 + 현판
    blob([(-0.03, 0.41), (0.03, 0.41), (0.03, 0.52), (-0.03, 0.52)], shu2, y=-0.025)
    blob([(-0.09, 0.42), (0.09, 0.42), (0.09, 0.58), (-0.09, 0.58)], plaque, y=-0.04)
    blob([(-0.065, 0.44), (0.065, 0.44), (0.065, 0.56), (-0.065, 0.56)], plaque, y=-0.045, outline=False)
    for z in (0.53, 0.5, 0.47):
        stroke([(-0.03, z), (0.03, z)], 0.012, 0.008, gold, y=-0.05)
    # 시마키 (주) + 가사기 (검정): 끝이 위로 휘어 오름
    def lintel(z0, z1, x1, lift, ext=0.0):
        top, bot = [], []
        for i in range(31):
            x = -x1 + 2 * x1 * i / 30
            f = (abs(x) / x1) ** 2.4
            top.append((x, z1 + lift * f))
            bot.append((x, z0 + lift * f * 0.8))
        top[0] = (top[0][0] - ext, top[0][1] + ext * 0.5)
        top[-1] = (top[-1][0] + ext, top[-1][1] + ext * 0.5)
        return bot + top[::-1]
    blob(lintel(0.56, 0.63, 0.72, 0.05), shu, y=-0.02)
    blob(lintel(0.63, 0.71, 0.8, 0.09, 0.03), blk, y=-0.02)
    # 번개: 하늘에서 문 사이로 바위까지 (앞에)
    bolt([(0.22, 1.32), (0.02, 1.02), (0.16, 0.92), (-0.08, 0.52), (0.1, 0.36), (-0.1, -0.02), (0.08, -0.16),
          (-0.04, -0.66)], 0.11, 0.03, bolt_o, bolt_i, y=-0.12,
         branches=([(0.16, 0.92), (0.36, 0.78), (0.3, 0.68), (0.46, 0.5)],
                   [(-0.1, -0.02), (-0.26, -0.18), (-0.22, -0.28), (-0.32, -0.42)]))
    # 번개 끝 부서짐 (바위에 튀는 불똥)
    star = []
    for i in range(16):
        a = math.radians(i * 22.5 + 8)
        r = (0.2 if i % 2 == 0 else 0.07) * (1.0 if i % 4 == 0 else 0.72)
        star.append((-0.04 + math.cos(a) * r * 1.25, -0.66 + math.sin(a) * r * 0.7))
    blob(star, bolt_o, y=-0.125, ink=INK_W * 0.7, corner=40)
    disc(-0.04, -0.66, 0.05, bolt_i, y=-0.13, n=16, outline=False, sx=1.4)
    if b:
        return
    # 바위 해안
    for pts, m in (([(-1.0, -0.98), (-1.0, -0.74), (-0.82, -0.62), (-0.6, -0.68), (-0.42, -0.6), (-0.22, -0.7),
                     (-0.1, -0.78), (-0.1, -0.98)], rock),
                   ([(-0.15, -0.98), (-0.1, -0.76), (0.1, -0.66), (0.3, -0.72), (0.52, -0.62), (0.7, -0.7),
                     (0.8, -0.82), (0.82, -0.98)], rock2)):
        blob(pts, m, y=0.05)
    for pts in (([(-0.82, -0.66), (-0.74, -0.8), (-0.76, -0.94)]), ([(-0.42, -0.62), (-0.36, -0.78)]),
                ([(0.3, -0.72), (0.36, -0.86), (0.32, -0.96)]), ([(0.52, -0.64), (0.6, -0.8)])):
        stroke(pts, 0.014, 0.004, sm, y=0.0)
    blob([(0.78, -0.98), (0.8, -0.8), (1.0, -0.78), (1.0, -0.98)], sea, y=0.08)
    blob([(-1.0, -0.8), (-0.95, -0.72), (-1.0, -0.7)], sea, y=0.1, outline=False)
    # 비 (히로시게의 사선 빗줄기: 진한 줄 · 옅은 줄)
    for i in range(46):
        x = -1.05 + 2.3 * rnd.random()
        z0 = 1.35 - rnd.random() * 0.3
        L = rnd.uniform(0.9, 2.1)
        a = math.radians(-74)
        x1, z1 = x + math.cos(a) * L, z0 + math.sin(a) * L
        strip([(x, z0), ((x + x1) / 2, (z0 + z1) / 2), (x1, z1)], [0.004, 0.006, 0.004], rain if i % 3 else rain2,
              0.3 if i % 2 else -0.3)


# ----------------------------------------------------------------- 큰 사방 표창 (돌면서, 삼잎 바탕)
def arm_sp_star():
    global INK_W
    INK_W = 0.015
    INK2D[0] = True
    b = _board()
    _cfg(shape='rect', margin=(0.1, 0.1, 0.1, 0.08), aspect=1.0, seed=79,
         sky=[('#3a5675', 0.0, 0.2, 0.9, 0.0)], ground_pat=('asanoha', '#c98f80', 0.11, 0.42),
         title={'pos': 'tr', 'text': '連鎖爆發', 'sub': '手裏剣', 'col': '#dcc26e', 'subcol': '#c3cfc0',
                'w': 0.055, 'h': 0.3},
         sign={'pos': 'bl', 'text': '爆斎画', 'kiwame': False}, line=(1.0, 1.0),
         halo=('#c7d6da', 0.85))
    b0 = {o.name for o in bpy.context.scene.objects}
    lit = toon('s_lit', '#aab0b5', boka=('x', 0.3, 0.95, '#d6d8d2', 0.6))
    shd = toon('s_shd', '#4b5462', boka=('x', 0.3, 0.95, '#3a4250', 0.5))
    brass = toon('s_brass', U.KIHADA, boka=('z', 0.12, -0.2, U.OCHRE, 0.8))
    blk = U.sumi('s_black')
    cord = toon('s_cord', U.BENI, pat='rope', pat_col='#7a2528', pat_map='uv', pat_scale=(26, 1))
    tassel = toon('s_tassel', U.BENI, pat='shima', pat_col='#7a2528', pat_map='xz', pat_scale=(30, 1), pat_rot=0)
    knot = toon('s_knot', U.MURASAKI)
    arc = toon('s_arc', '#cfdcdf' if b else U.AI)
    sm = U.sumi()
    # 날 넷: 날마다 밝은 면 (위) · 어두운 면 (아래) 두 쪽 + 가운데 등줄 먹선
    for k in range(4):
        a = math.radians(90 * k)
        c, s_ = math.cos(a), math.sin(a)

        def R(p):
            return (p[0] * c - p[1] * s_, p[0] * s_ + p[1] * c)
        tip, side, base = (1.0, 0.0), (0.3, 0.15), (0.13, 0.085)
        blob([R(tip), R(side), R(base), R((0.13, 0.0))], lit, y=0.0, ink=INK_W)
        blob([R(tip), R((0.13, 0.0)), R((base[0], -base[1])), R((side[0], -side[1]))], shd, y=0.0, ink=INK_W)
        # 날 끝 빛 (가는 흰 줄)
        stroke([R((0.36, 0.1)), R((0.8, 0.03))], 0.012, 0.004, toon('s_glint', '#eeeadb'), y=-0.02)
    # 가운데 놋쇠 테 + 구멍 + 못
    disc(0, 0, 0.2, brass, y=-0.03, n=32, ink=INK_W * 0.9)
    disc(0, 0, 0.085, blk, y=-0.04, n=24, outline=False)
    ring = [(math.cos(2 * math.pi * i / 32) * 0.15, math.sin(2 * math.pi * i / 32) * 0.15) for i in range(33)]
    stroke(ring, 0.01, 0.01, sm, y=-0.05, per=2)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        disc(math.cos(a) * 0.15, math.sin(a) * 0.15, 0.018, blk, y=-0.06, n=10, outline=False)
    # 붉은 술: 가운데 고리에서 뒤로 휘날림 (도는 반대쪽)
    path = spline([(0.0, -0.1, -0.08), (-0.12, -0.1, -0.2), (-0.34, -0.1, -0.26), (-0.52, -0.1, -0.44),
                   (-0.6, -0.1, -0.66)], 6)
    tube(path, 0.022, cord, n=8, name='cord')
    e = path[-1]
    disc(e.x, e.z, 0.04, knot, y=-0.12, n=16, ink=INK_W * 0.7)
    blob([(e.x - 0.05, e.z - 0.02), (e.x + 0.05, e.z - 0.03), (e.x + 0.02, e.z - 0.3), (e.x - 0.1, e.z - 0.28)],
         tassel, y=-0.11)
    for f in (0.15, 0.4, 0.65, 0.9):
        x0 = e.x - 0.05 + 0.1 * f
        stroke([(x0, e.z - 0.05), (x0 - 0.04 * f - 0.02, e.z - 0.28)], 0.006, 0.003, sm, y=-0.13)
    # 도는 결: 날 끝 뒤를 따르는 판 칼 자국 호 (판 컷은 짧고 밝게)
    n_arc = 0 if b else 4     # 판 컷: 게임이 돌려 주므로 호 없이 표창만
    for k in range(n_arc):
        a0 = 90 * k + 8
        for j, (rr, span, w) in enumerate(((1.08, 62, 0.034), (1.2, 40, 0.02)) if not b else ((1.08, 46, 0.034),)):
            pts = [(math.cos(math.radians(a0 + span * i / 16)) * rr, math.sin(math.radians(a0 + span * i / 16)) * rr)
                   for i in range(17)]
            ws = [w * (1 - i / 16) ** 0.8 + 0.002 for i in range(17)]
            strip(pts, ws, arc, -0.02)
    _xform(b0, rx=0.0, ry=-14, s=1.0)
    # 거의 납작하게 눕힘 (조금 비스듬): X 축으로 기울여 세로를 조금 줄임
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in b0:
            for v in ob.data.vertices:
                v.co.z *= 0.86


# ----------------------------------------------------------------- 지옥 등롱 (불타는 조칭 · 火 글자 · 요괴 얼굴)
def arm_t_inferno():
    global INK_W
    INK_W = 0.016
    INK2D[0] = True
    b = _board()
    _cfg(shape='rect', margin=(0.12, 0.05, 0.12, 0.06), aspect=0.74, seed=83,
         sky=[('#262b3b', 0.0, 0.75, 0.96, 0.2)], moon=None,
         title={'pos': 'tr', 'text': '連鎖爆發', 'sub': '提灯', 'col': '#d9c37a', 'subcol': '#d6b9a6',
                'w': 0.06, 'h': 0.3},
         sign={'pos': 'bl', 'text': '爆斎画', 'kiwame': False}, line=(1.0, 1.0),
         halo=('#efc66a', 0.9))
    paper = toon('c_paper', '#f1d58a', boka=('x', 0.1, 0.33, U.TAN, 0.75), boka2=('x', -0.1, -0.33, U.TAN, 0.75))
    blk = U.sumi('c_black')
    face = toon('c_face', '#b9663c')
    mouth = toon('c_mouth', '#9c3a2c')
    tongue = toon('c_tongue', U.BENI)
    fire_o = toon('c_fire_o', U.SHU, boka=('z', 0.9, 1.6, U.TAN, 0.8))
    fire_m = toon('c_fire_m', U.TAN)
    fire_i = toon('c_fire_i', U.KIHADA)
    sm = U.sumi()
    # 몸통: 길쭉한 등롱 (위아래가 조금 납작한 타원)
    W, Hh = 0.34, 0.56

    def half(z):
        t = min(1.0, abs(z) / Hh)
        return W * (1 - t ** 2.6) ** (1 / 2.6)
    body = []
    for i in range(41):
        z = Hh - 2 * Hh * i / 40
        body.append((half(z), z))
    body = body + [(-x, z) for x, z in body[::-1]]
    blob(body, paper, y=0.0)
    # 대살 (가로 먹선, 가운데가 조금 처짐 = 밑에서 본 둥근 몸)
    for i in range(1, 14):
        z = Hh - 2 * Hh * i / 14
        w = half(z) * 0.98
        pts = [(-w + 2 * w * j / 12, z - 0.018 * math.sin(math.pi * j / 12)) for j in range(13)]
        ws = [0.009 * (0.35 + 0.65 * math.sin(math.pi * j / 12)) for j in range(13)]
        strip(pts, ws, sm, -0.03)
    # 火 (먹판 붓글씨)
    yk = -0.05
    stroke([(-0.15, 0.1), (-0.12, 0.05), (-0.09, -0.0)], 0.05, 0.03, sm, y=yk, mid=0.055)
    stroke([(0.16, 0.13), (0.12, 0.07), (0.08, 0.02)], 0.05, 0.03, sm, y=yk, mid=0.055)
    stroke([(0.0, 0.27), (0.0, 0.08), (-0.07, -0.08), (-0.21, -0.22)], 0.06, 0.012, sm, y=yk, mid=0.055)
    stroke([(-0.005, 0.02), (0.08, -0.12), (0.22, -0.22)], 0.03, 0.02, sm, y=yk, mid=0.07)
    # 요괴 얼굴 (주름 사이에 어렴풋이): 한쪽 눈 · 찢어진 입 · 혀
    blob([(-0.2, 0.35), (-0.13, 0.39), (-0.06, 0.36), (-0.13, 0.33)], face, y=-0.02, outline=False)
    blob([(0.06, 0.37), (0.13, 0.41), (0.2, 0.36), (0.13, 0.34)], face, y=-0.02, outline=False)
    disc(0.13, 0.372, 0.016, mouth, y=-0.025, n=10, outline=False)
    mo = [(-0.24, -0.34), (-0.1, -0.4), (0.06, -0.41), (0.22, -0.35), (0.06, -0.37), (-0.1, -0.365)]
    blob(mo, mouth, y=-0.02, outline=False)
    blob([(-0.02, -0.39), (0.06, -0.4), (0.07, -0.5), (0.03, -0.55), (-0.01, -0.5)], tongue, y=-0.025, ink=INK_W * 0.5)
    # 위아래 검은 테 + 걸이
    blob([(-0.2, Hh - 0.02), (0.2, Hh - 0.02), (0.18, Hh + 0.08), (-0.18, Hh + 0.08)], blk, y=-0.03, outline=False)
    blob([(-0.2, -Hh + 0.02), (0.2, -Hh + 0.02), (0.18, -Hh - 0.08), (-0.18, -Hh - 0.08)], blk, y=-0.03,
         outline=False)
    # 불: 위 구멍에서 말려 오르는 판화 불꽃 (혀 여럿) + 옆으로 튀는 불 혀
    flame(0.0, Hh + 0.06, 0.62, (fire_o, fire_i), y=0.02, ang=90)
    blob(closed([(x * 0.62 * 0.75, Hh + 0.08 + z * 0.62 * 0.75) for x, z in FLAME], 4), fire_m, y=0.015,
         outline=False)
    blob(closed([(x * 0.62 * 0.42, Hh + 0.16 + z * 0.62 * 0.42) for x, z in FLAME], 4), fire_i, y=0.01,
         outline=False)
    for x0, z0, a, sc in ((-0.24, Hh + 0.02, 118, 0.26), (0.24, Hh + 0.02, 62, 0.24), (-0.3, Hh - 0.16, 132, 0.17),
                          (0.31, Hh - 0.14, 48, 0.16)):
        flame(x0, z0, sc, (fire_o, fire_i), y=0.03, ang=a)
    rnd = random.Random(83)
    for _ in range(9):
        a = math.radians(rnd.uniform(30, 150)); dd = rnd.uniform(0.55, 0.85)
        disc(math.cos(a) * dd * 0.8, Hh + 0.3 + math.sin(a) * dd * 0.7, rnd.uniform(0.012, 0.024), fire_i, y=-0.1,
             n=10, ink=INK_W * 0.4)
    if b:
        return
    # 카드: 등롱을 거는 대 (검은 막대) 위로
    blob([(-0.012, Hh + 0.08), (0.012, Hh + 0.08), (0.012, Hh + 0.16), (-0.012, Hh + 0.16)], blk, y=0.05,
         outline=False)


from rig import torus  # noqa: E402,F401

WEAPONS = {
    'arm_tsunami': (arm_tsunami, (0, 0), NAVY),
    'arm_dragon': (arm_dragon, (0, 0), NAVY),
    'arm_su_wolf': (arm_su_wolf, (3, 4), NAVY),
    'arm_pistol': (arm_pistol, (3, 4), NAVY, 4),
    'arm_bomb_jp': (arm_bomb_jp, (4, 0), NAVY),
    # 4차 (12-05): 판화에 딱 맞는 무기 넷 (해일은 위에서 왼쪽 말림으로 고침)
    'arm_t_torii': (arm_t_torii, (0, 0), NAVY),
    'arm_sp_star': (arm_sp_star, (0, 0), NAVY),
    'arm_t_inferno': (arm_t_inferno, (0, 0), NAVY),
}


# ===================================================================== 5차 (12-05 전부 굽기): 우키요에 배정 무기 20
def _card(sub, sky, aspect=1.0, seed=1, pos='tr', halo=('#d6dbd2', 0.85), moon=None, shape='rect',
          margin=(0.08, 0.06, 0.08, 0.05), ground_pat=None, sign='bl'):
    kw = dict(shape=shape, margin=margin, aspect=aspect, seed=seed, sky=sky,
              title={'pos': pos, 'text': '連鎖爆發', 'sub': sub, 'col': '#d9c37a', 'subcol': '#c9cfc4',
                     'w': 0.055, 'h': 0.3},
              sign={'pos': sign, 'text': '爆斎画', 'kiwame': False}, line=(1.0, 1.0), halo=halo)
    if moon:
        kw['moon'] = moon
    if ground_pat:
        kw['ground_pat'] = ground_pat
    _cfg(**kw)


def _ink(w=0.016):
    global INK_W
    INK_W = w
    INK2D[0] = True


def _tf(pts, dx=0.0, dz=0.0, s=1.0, ang=0.0, sx=1.0):
    a = math.radians(ang)
    c, s_ = math.cos(a), math.sin(a)
    return [(dx + (x * sx * c - z * s_) * s, dz + (x * sx * s_ + z * c) * s) for x, z in pts]


def _ell(cx, cz, rx, rz, n=28, a0=0.0, ang=0.0):
    pts = [(math.cos(2 * math.pi * i / n + a0) * rx, math.sin(2 * math.pi * i / n + a0) * rz) for i in range(n)]
    return _tf(pts, cx, cz, 1.0, ang)


def _star4(cx, cz, r, mats, y, ang=0.0, ink=None):
    """작은 사방 표창 (밝은 면 · 어두운 면)."""
    lit, shd = mats
    for k in range(4):
        a = ang + 90 * k
        tip = _tf([(r, 0)], cx, cz, 1, a)[0]
        sd = _tf([(r * 0.28, r * 0.2)], cx, cz, 1, a)[0]
        sd2 = _tf([(r * 0.28, -r * 0.2)], cx, cz, 1, a)[0]
        blob([(cx, cz), sd, tip], lit, y=y, ink=ink or INK_W * 0.7, corner=40)
        blob([(cx, cz), tip, sd2], shd, y=y, ink=ink or INK_W * 0.7, corner=40)
    disc(cx, cz, r * 0.14, U.sumi('st_hole'), y=y - 0.02, n=10, outline=False)


def _rain(rnd, n, mats, ang=-74, box_=(-1.05, 1.25, 1.35, 0.3), L=(0.9, 2.0)):
    for i in range(n):
        x = box_[0] + (box_[1] - box_[0]) * rnd.random()
        z0 = box_[2] - rnd.random() * box_[3]
        l_ = rnd.uniform(*L)
        a = math.radians(ang)
        x1, z1 = x + math.cos(a) * l_, z0 + math.sin(a) * l_
        strip([(x, z0), ((x + x1) / 2, (z0 + z1) / 2), (x1, z1)], [0.004, 0.006, 0.004], mats[i % len(mats)],
              0.3 if i % 2 else -0.3)


def _band(cen, f0=-0.5, f1=0.5):
    Lf, R = [], []
    for c, aa, t, wi in cen:
        nx, nz = -math.sin(aa), math.cos(aa)
        Lf.append((c.x + nx * wi * f1, c.y + nz * wi * f1)); R.append((c.x + nx * wi * f0, c.y + nz * wi * f0))
    return Lf + R[::-1]


# ----------------------------------------------------------------- 고압 수포: 에도 소방 수총 (龍吐水) + 물줄기
def arm_water():
    _ink(0.016)
    b = _board()
    _card('龍吐水', [('#3a5675', 0.0, 0.24, 0.92, 0.0)], aspect=1.15, seed=101, pos='tl', sign='br',
          halo=('#c7d9de', 0.85), ground_pat=('seigaiha', '#9fb2b8', 0.12, 0.3))
    rnd = random.Random(101)
    wood = toon('w_wood', '#a0703f', pat='grain', pat_col='#7d5530', pat_map='xz', pat_scale=(2.0, 5.0), pat_amt=0.6,
                boka=('z', -0.2, -0.62, '#5e3d24', 0.7))
    wood2 = toon('w_wood2', '#7d5530')
    band = U.sumi('w_band')
    brass = toon('w_brass', U.KIHADA, boka=('z', 0.3, 0.0, U.OCHRE, 0.8))
    jet = toon('w_jet', U.BERO, boka=('x', -0.2, 0.9, U.AI, 0.5))
    foam = toon('w_foam', '#ece4d0')
    wl = toon('w_line', '#d9dfdc')
    crest = toon('w_crest', U.SHU)
    sm = U.sumi()
    # 물통 (앞면 · 윗면 · 옆면)
    blob([(-0.82, -0.72), (-0.12, -0.72), (-0.12, -0.18), (-0.82, -0.18)], wood, y=0.0)
    blob([(-0.82, -0.18), (-0.12, -0.18), (0.0, -0.08), (-0.7, -0.08)], wood2, y=0.0)
    blob([(-0.12, -0.72), (0.0, -0.62), (0.0, -0.08), (-0.12, -0.18)], wood2, y=0.0)
    for z in (-0.62, -0.32):
        blob([(-0.83, z - 0.03), (-0.11, z - 0.03), (-0.11, z + 0.03), (-0.83, z + 0.03)], band, y=-0.05,
             outline=False)
    # 가문 (주 동그라미 + 水)
    disc(-0.47, -0.47, 0.1, crest, y=-0.06, n=24, ink=INK_W * 0.7)
    stroke([(-0.47, -0.39), (-0.47, -0.56), (-0.5, -0.54)], 0.022, 0.01, sm, y=-0.08)
    stroke([(-0.53, -0.44), (-0.5, -0.48), (-0.55, -0.53)], 0.016, 0.008, sm, y=-0.08)
    stroke([(-0.42, -0.43), (-0.44, -0.47), (-0.4, -0.54)], 0.016, 0.008, sm, y=-0.08)
    # 펌프 기둥 + 지렛대
    blob([(-0.52, -0.12), (-0.42, -0.12), (-0.42, 0.22), (-0.52, 0.22)], wood2, y=-0.02)
    blob(_tf([(-0.5, -0.03), (0.5, -0.03), (0.5, 0.03), (-0.5, 0.03)], -0.47, 0.24, 1, 14), wood, y=-0.04)
    for sx in (-1, 1):
        cx, cz = _tf([(sx * 0.48, 0)], -0.47, 0.24, 1, 14)[0]
        blob([(cx - 0.035, cz), (cx + 0.035, cz), (cx + 0.035, cz - 0.16), (cx - 0.035, cz - 0.16)], wood2, y=-0.05)
    disc(-0.47, 0.24, 0.035, brass, y=-0.07, n=12, ink=INK_W * 0.6)
    # 놋쇠 관: 통 옆에서 위로 서서 오른쪽으로 꺾임
    limb([(-0.06, -0.3), (0.04, -0.1), (0.1, 0.12), (0.22, 0.22)], [0.07, 0.065, 0.06, 0.05], brass, y=-0.03)
    blob(_tf([(0.0, -0.04), (0.14, -0.03), (0.14, 0.03), (0.0, 0.04)], 0.2, 0.22, 1, 22), brass, y=-0.035)
    # 물줄기: 굵게 뻗다가 호쿠사이 손톱 물보라로 부서짐
    cen = curl_line(0.32, 0.27, 24, 1.05 if not b else 0.8, 0.13 if not b else 0.22, bend=0.25, curl=-0.35, n=40,
                    pw=0.4, w_end=0.06 if not b else 0.1)
    blob(_band(cen), jet, y=-0.02)
    for f in (0.2, -0.15):
        pts = [(c.x - math.sin(aa) * wi * f, c.y + math.cos(aa) * wi * f) for c, aa, t, wi in cen if 0.05 < t < 0.85]
        strip(pts, [0.012 * math.sin(math.pi * i / (len(pts) - 1)) + 0.002 for i in range(len(pts))], wl, -0.05)
    e = cen[-1][0]
    for k, (a, ln) in enumerate(((60, 0.26), (20, 0.3), (-20, 0.24), (100, 0.18), (-60, 0.18))):
        curl(e.x - 0.02, e.y, a, ln, ln * 0.4, foam, y=-0.06 - 0.005 * k, curl=-1.4 if a > 0 else 1.4, bend=0.4,
             n=12, ink=INK_W * 0.55)
    for _ in range(14 if not b else 8):
        a = math.radians(rnd.uniform(-70, 80)); d = rnd.uniform(0.2, 0.38)
        disc(e.x + math.cos(a) * d, e.y + math.sin(a) * d, rnd.uniform(0.012, 0.024), foam, y=-0.1, n=8, ink=0.004)
    if b:
        return
    blob([(-1.0, -0.8), (1.0, -0.8), (1.0, -0.7), (-1.0, -0.7)], toon('w_pool', U.SORA), y=0.1, outline=False)


# ----------------------------------------------------------------- 화염탑: 가가리비 (세 발 쇠 화톳불) + 치솟는 불기둥
def arm_flametower():
    _ink(0.016)
    b = _board()
    _card('篝火', [('#262b3b', 0.0, 0.8, 0.96, 0.2)], aspect=0.74, seed=103, halo=('#efb56a', 0.9))
    iron = U.sumi('ft_iron')
    iron2 = toon('ft_iron2', '#4a4f5a')
    fo = toon('ft_o', U.SHU, boka=('z', 0.4, 1.4, '#d8463a', 0.7))
    fm = toon('ft_m', U.TAN)
    fi = toon('ft_i', U.KIHADA)
    steam = toon('ft_steam', '#d9d4c6', boka=('z', 0.0, 1.0, U.SORA, 0.6))
    for p0, p1 in (((-0.5, -0.9), (0.12, -0.02)), ((0.5, -0.9), (-0.12, -0.02)), ((0.0, -0.92), (0.0, -0.05))):
        limb([p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), p1], [0.045, 0.04, 0.035],
             iron if p0[0] else iron2, y=0.05 if p0[0] == 0 else 0.0)
    blob([(-0.12, -0.38), (0.12, -0.38), (0.12, -0.32), (-0.12, -0.32)], iron2, y=-0.03)
    bas = [(-0.36, 0.12), (0.36, 0.12), (0.22, -0.12), (-0.22, -0.12)]
    blob(bas, toon('ft_glow', U.TAN), y=0.02)
    for i in range(6):
        x0 = -0.3 + 0.12 * i
        blob([(x0 - 0.018, 0.12), (x0 + 0.018, 0.12), (x0 * 0.62 + 0.014, -0.12), (x0 * 0.62 - 0.014, -0.12)], iron,
             y=-0.02, outline=False)
    for z, w in ((0.1, 0.36), (-0.02, 0.3), (-0.11, 0.23)):
        blob([(-w, z - 0.022), (w, z - 0.022), (w, z + 0.022), (-w, z + 0.022)], iron, y=-0.03, outline=False)
    for (x, z, s_, a) in ((0.0, 0.1, 0.78, 90), (0.04, 0.62, 0.62, 95), (-0.03, 1.02, 0.42, 85)):
        flame(x, z, s_, (fo, fi), y=0.03 - z * 0.02, ang=a)
        blob(closed([(x + px * s_ * 0.7, z + 0.05 + pz * s_ * 0.7) for px, pz in FLAME], 4), fm,
             y=0.02 - z * 0.02, outline=False)
    for x0, z0, a, sc in ((-0.32, 0.2, 125, 0.3), (0.32, 0.22, 55, 0.3), (-0.22, 0.6, 115, 0.22),
                          (0.24, 0.66, 62, 0.2)):
        flame(x0, z0, sc, (fo, fi), y=0.04, ang=a)
    rnd = random.Random(103)
    for _ in range(10):
        a = math.radians(rnd.uniform(40, 140)); d = rnd.uniform(0.5, 1.0)
        disc(math.cos(a) * d * 0.55, 0.6 + math.sin(a) * d * 0.7, rnd.uniform(0.012, 0.022), fi, y=-0.1, n=10,
             ink=INK_W * 0.4)
    if b:
        return
    for x0 in (-0.7, -0.55, 0.58, 0.72):
        pts = [(x0 + 0.05 * math.sin(i * 0.9), -0.4 + i * 0.09) for i in range(9)]
        strip(pts, [0.03 * (1 - i / 9) + 0.006 for i in range(9)], steam, -0.05)


# ----------------------------------------------------------------- 번개 폭풍: 먹구름 + 벼락 셋 + 소나기 사선
def arm_storm():
    _ink(0.016)
    b = _board()
    _card('雷雨', [('#2b303d', 0.0, 0.7, 0.96, 0.25), ('#6d7a84', 0.7, 0.95, 0.5, 0.0)], aspect=0.9, seed=109,
          pos='tl', sign='br', halo=('#ead79a', 0.9))
    rnd = random.Random(109)
    cl = toon('st_cloud', '#4a5060', boka=('z', 0.4, 0.75, '#2b2f3a', 0.8))
    cl2 = toon('st_cloud2', '#646a78', boka=('z', 0.3, 0.6, '#3c414c', 0.6))
    bo = toon('st_bolt', '#f0d77a', boka=('z', 0.6, -0.6, '#f4e7b8', 0.5))
    bi = toon('st_bolt_i', '#fbf5df')
    kumo([(-0.7, 0.52, 0.2), (-0.42, 0.62, 0.28), (-0.06, 0.66, 0.3), (0.3, 0.62, 0.26), (0.62, 0.52, 0.2)], cl,
         y=0.0, flat=0.45)
    kumo([(-0.5, 0.4, 0.14), (-0.22, 0.44, 0.18), (0.12, 0.43, 0.17), (0.42, 0.38, 0.13)], cl2, y=-0.04, flat=0.4)
    bolt([(-0.32, 0.36), (-0.44, 0.08), (-0.34, 0.02), (-0.5, -0.36), (-0.4, -0.42), (-0.56, -0.78)], 0.1, 0.03, bo,
         bi, y=-0.1, branches=([(-0.34, 0.02), (-0.18, -0.16), (-0.22, -0.26)],))
    bolt([(0.1, 0.38), (0.0, 0.12), (0.12, 0.06), (0.02, -0.3), (0.1, -0.34), (-0.02, -0.66)], 0.08, 0.025, bo, bi,
         y=-0.11)
    bolt([(0.46, 0.34), (0.38, 0.12), (0.48, 0.06), (0.36, -0.22), (0.46, -0.26), (0.34, -0.5)], 0.07, 0.02, bo, bi,
         y=-0.12)
    rain = toon('st_rain', '#54606c'); rain2 = toon('st_rain2', '#9aa6ae')
    if b:
        for i in range(10):
            x = -0.7 + 1.4 * i / 9 + rnd.uniform(-0.05, 0.05)
            strip([(x, 0.3), (x - 0.12, -0.12)], [0.012, 0.008], rain2 if i % 2 else rain, -0.06)
        return
    _rain(rnd, 50, (rain, rain2), ang=-72, box_=(-1.0, 1.3, 0.5, 0.2), L=(0.7, 1.4))


# ----------------------------------------------------------------- 화산: 붉은 후지 (가이후카이세이) 가 터짐
def arm_volcano():
    _ink(0.016)
    b = _board()
    _card('噴火', [('#3a5675', 0.0, 0.3, 0.9, 0.0), ('#c9d4d0', 0.3, 0.65, 0.4, 0.0)], aspect=1.25, seed=113,
          halo=('#efc68a', 0.85), sign='br', pos='tl')
    rnd = random.Random(113)
    mt = toon('v_mt', '#9a4b33', boka=('z', 0.1, -0.7, '#5a2e24', 0.8), boka2=('z', 0.25, 0.45, '#b8654a', 0.6))
    snow = toon('v_snow', U.GOFUN)
    lava = toon('v_lava', U.SHU, boka=('z', 0.0, 1.0, U.TAN, 0.6))
    fo = toon('v_fo', U.SHU); fi = toon('v_fi', U.KIHADA)
    smoke = toon('v_smoke', '#6f6a66', boka=('z', 0.8, 1.3, '#3f3b3a', 0.7))
    tree = toon('v_tree', '#3f5a48')
    W0, top = 1.05, 0.28

    def side(t):
        return top - (top + 0.75) * (t ** 0.62)
    cone = [(-0.14 - (W0 - 0.14) * i / 20, side(i / 20)) for i in range(21)][::-1]
    cone = cone + [(0.14 + (W0 - 0.14) * i / 20, side(i / 20)) for i in range(21)]
    blob(cone, mt, y=0.0)
    for x0, L, a in ((-0.1, 0.32, -110), (-0.03, 0.22, -98), (0.05, 0.3, -82), (0.12, 0.2, -70), (-0.16, 0.18, -125)):
        curl(x0, top - 0.01, a, L, 0.05, snow, y=-0.03, curl=0.0, bend=0.1, n=10, pw=1.0, ink=INK_W * 0.5)
    for pts in ([(-0.06, 0.26), (-0.16, 0.02), (-0.3, -0.2), (-0.36, -0.42)],
                [(0.08, 0.26), (0.2, 0.0), (0.26, -0.24), (0.4, -0.5)]):
        limb(pts, [0.06, 0.05, 0.035, 0.015], lava, y=-0.04, ink=INK_W * 0.6)
    flame(0.0, top - 0.02, 0.55, (fo, fi), y=-0.02, ang=90)
    for x0, a, sc in ((-0.12, 120, 0.3), (0.12, 60, 0.3)):
        flame(x0, top, sc, (fo, fi), y=-0.01, ang=a)
    for k in range(9):
        a = math.radians(30 + 120 * k / 8 + rnd.uniform(-6, 6)); d = rnd.uniform(0.62, 0.92)
        x, z = math.cos(a) * d * 0.9, top + 0.3 + math.sin(a) * d * 0.62
        disc(x, z, rnd.uniform(0.03, 0.05), lava, y=-0.1, n=12, ink=INK_W * 0.6)
        disc(x, z, 0.014, fi, y=-0.12, n=8, outline=False)
    if b:
        return
    kumo([(-0.3, 1.05, 0.14), (-0.08, 1.12, 0.18), (0.18, 1.08, 0.15), (0.36, 1.02, 0.1)], smoke, y=0.1)
    for i in range(16):
        x = -1.05 + 2.1 * i / 15
        disc(x, -0.72 + rnd.uniform(-0.02, 0.04), rnd.uniform(0.07, 0.1), tree, y=-0.2, n=14, sx=0.8, ink=INK_W * 0.6)


# ===================================================================== 12-05 다시 (유저 "다시" 여섯): 무사 그림 · 나마즈에 대신 진짜 지진 · 신경 · 와다이코 · 갑옷 게 · 마키비시
# 구니요시 · 호쿠사이 판화처럼: 대각선 큰 동작, 먹선 굵기 흔들림, 납작한 색판 + 무늬판, 제목 칸.
def _circ(cx, cz, r, n=40, sx=1.0, a0=0.0, a1=360.0, closed_=False):
    k = n if closed_ else n + 1
    return [(cx + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r * sx,
             cz + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(k)]


# ----------------------------------------------------------------- 표창수: 구니요시 무사 그림 — 지붕 마루에서 크게 내딛고 방금 표창을 놓은 순간
def _ninja_fig(M, ox=0.0, oz=0.0, board=False):
    sm = U.sumi()
    T = lambda pts: _tf(pts, ox, oz, 1.0)
    P = lambda x, z: T([(x, z)])[0]
    rnd = random.Random(41)
    iw = INK_W
    # ---- 먼 쪽: 띠 꼬리 · 두건 꼬리 (바람에 뒤로)
    for pts, ws, mat, yy in (([(-0.26, 0.07), (-0.42, 0.15), (-0.6, 0.09), (-0.78, 0.17), (-0.96, 0.12)],
                              [0.075, 0.085, 0.075, 0.06, 0.012], M['obi'], 0.16),
                             ([(-0.26, 0.04), (-0.4, -0.03), (-0.56, 0.02), (-0.7, -0.04)],
                              [0.065, 0.07, 0.055, 0.012], M['obi2'], 0.165),
                             ([(0.12, 0.72), (-0.0, 0.8), (-0.16, 0.8), (-0.3, 0.86)],
                              [0.05, 0.055, 0.045, 0.01], M['hood'], 0.15),
                             ([(0.12, 0.7), (-0.02, 0.72), (-0.16, 0.68), (-0.26, 0.72)],
                              [0.045, 0.045, 0.035, 0.008], M['hood'], 0.155)):
        limb(T(pts), ws, mat, y=yy, per=6, ink=iw * 0.8)
    # ---- 칼 (등에 비스듬히: 칼집 끝은 엉덩이 뒤, 자루는 어깨 위)
    _, sp = limb(T([(-0.5, -0.02), (-0.22, 0.38), (-0.02, 0.7)]), [0.05, 0.06, 0.062], M['saya'], y=0.12, per=3)
    blob(T([(-0.53, -0.06), (-0.47, 0.0), (-0.52, 0.02), (-0.56, -0.03)]), M['iron'], y=0.115, ink=iw * 0.6)
    disc(*P(-0.02, 0.71), 0.055, M['iron'], y=0.11, n=16, sx=1.0)
    _, hp = limb(T([(0.0, 0.73), (0.06, 0.86), (0.1, 0.94)]), [0.05, 0.048, 0.046], M['tsuka'], y=0.105, per=3)
    for t in (0.2, 0.45, 0.7):
        x, z = 0.0 + 0.1 * t, 0.73 + 0.21 * t
        stroke(T([(x - 0.025, z + 0.01), (x + 0.025, z - 0.01)]), 0.01, 0.01, sm, y=0.09)
    # ---- 뒷다리 (쭉 뻗어 발끝으로 마루를 참): 통 넓은 바지 + 각반 + 짚신
    _, th = limb(T([(-0.1, 0.06), (-0.3, -0.05), (-0.5, -0.17)]), [0.27, 0.24, 0.18], M['pants2'], y=0.08, per=5)
    blob(T([(-0.42, -0.06), (-0.58, -0.1), (-0.6, -0.22), (-0.55, -0.2), (-0.53, -0.28), (-0.47, -0.24),
            (-0.43, -0.27), (-0.4, -0.18)]), M['pants2'], y=0.075, corner=50)
    stroke(T([(-0.47, -0.12), (-0.55, -0.2), (-0.52, -0.27)]), 0.012, 0.004, sm, y=0.05)
    _, sh = limb(T([(-0.54, -0.24), (-0.67, -0.34), (-0.8, -0.44)]), [0.12, 0.1, 0.075], M['wrap2'], y=0.085, per=4)
    for t in (0.2, 0.4, 0.6, 0.8):
        x, z = -0.5 - 0.3 * t, -0.2 - 0.24 * t
        stroke(T([(x - 0.03, z - 0.045), (x + 0.035, z + 0.035)]), 0.012, 0.006, sm, y=0.06)
    blob(T(closed([(-0.76, -0.4), (-0.84, -0.47), (-0.97, -0.55), (-0.95, -0.58), (-0.82, -0.56), (-0.74, -0.47)], 4)),
         M['tabi'], y=0.075)
    stroke(T([(-0.79, -0.44), (-0.86, -0.53)]), 0.012, 0.006, sm, y=0.06)
    for pts in (((-0.12, 0.02), (-0.26, -0.08), (-0.4, -0.14)), ((-0.2, 0.12), (-0.34, 0.02), (-0.46, -0.1)),
                ((-0.44, -0.26), (-0.5, -0.2), (-0.47, -0.12))):
        stroke(T(list(pts)), 0.016, 0.004, sm, y=0.06)
    # ---- 뒤팔 (팔꿈치 뒤로, 주먹에 표창 둘을 부채처럼)
    limb(T([(0.04, 0.48), (-0.12, 0.44), (-0.27, 0.4)]), [0.13, 0.11, 0.095], M['cloth2'], y=0.07, per=4)
    limb(T([(-0.27, 0.4), (-0.36, 0.52), (-0.43, 0.64)]), [0.09, 0.08, 0.07], M['tekko'], y=0.065, per=4)
    for (x, z, a) in ((-0.54, 0.78, 20), (-0.42, 0.82, 55)):
        _star4(*P(x, z), 0.075, (M['lit'], M['shd']), y=0.07, ang=a, ink=iw * 0.6)
    disc(*P(-0.45, 0.68), 0.05, M['skin'], y=0.06, n=14)
    stroke(T([(-0.48, 0.7), (-0.42, 0.72)]), 0.008, 0.004, sm, y=0.05)
    # ---- 몸통 (앞으로 숙이고 비틂) · 저고리 자락 (뒤로 날림)
    blob(T(closed([(-0.2, 0.1), (-0.38, 0.16), (-0.5, 0.08), (-0.44, 0.02), (-0.3, -0.02), (-0.16, -0.02)], 4)),
         M['cloth2'], y=0.03)
    torso = closed([(-0.24, 0.08), (-0.18, 0.3), (-0.06, 0.48), (0.06, 0.56), (0.2, 0.52), (0.27, 0.38), (0.22, 0.2),
                    (0.16, 0.06), (0.04, -0.03), (-0.16, -0.02)], 6)
    blob(T(torso), M['cloth'], y=0.0)
    # 깃 (안에 입은 붉은 가노코)
    blob(T([(0.05, 0.55), (0.15, 0.5), (0.2, 0.38), (0.12, 0.44)]), M['under'], y=-0.01, ink=iw * 0.6)
    stroke(T([(0.02, 0.54), (0.12, 0.4), (0.16, 0.24)]), 0.02, 0.008, sm, y=-0.02)
    for pts in (((0.2, 0.36), (0.1, 0.26), (0.04, 0.12)), ((-0.1, 0.4), (-0.12, 0.26), (-0.18, 0.14)),
                ((0.14, 0.2), (0.06, 0.14), (0.0, 0.06))):
        stroke(T(list(pts)), 0.016, 0.004, sm, y=-0.02)
    # 띠 (주홍 줄무늬) + 매듭
    blob(T([(-0.25, 0.12), (0.17, 0.12), (0.14, 0.03), (-0.24, 0.02)]), M['obi'], y=-0.02, ink=iw * 0.8)
    blob(T(closed([(-0.28, 0.1), (-0.2, 0.14), (-0.17, 0.06), (-0.25, 0.02)], 3)), M['obi2'], y=-0.03, ink=iw * 0.6)
    # ---- 앞다리 (무릎 굽혀 크게 내딛음)
    _, th2 = limb(T([(-0.04, 0.03), (0.18, -0.03), (0.37, -0.09)]), [0.28, 0.25, 0.19], M['pants'], y=-0.04, per=5)
    limb(T([(0.4, -0.2), (0.35, -0.35), (0.29, -0.5)]), [0.125, 0.105, 0.08], M['wrap'], y=-0.045, per=4)
    blob(T([(0.27, -0.0), (0.45, -0.04), (0.49, -0.2), (0.44, -0.17), (0.41, -0.25), (0.36, -0.2), (0.31, -0.24),
            (0.29, -0.14)]), M['pants'], y=-0.05, corner=50)
    stroke(T([(0.44, -0.08), (0.47, -0.17), (0.42, -0.23)]), 0.012, 0.004, sm, y=-0.08)
    for t in (0.15, 0.38, 0.6, 0.82):
        z = -0.24 - 0.26 * t
        x = 0.38 - 0.09 * t
        stroke(T([(x - 0.06, z - 0.03), (x + 0.055, z + 0.03)]), 0.012, 0.006, sm, y=-0.07)
    blob(T(closed([(0.24, -0.47), (0.36, -0.48), (0.5, -0.53), (0.53, -0.57), (0.23, -0.57)], 4)), M['tabi'],
         y=-0.045)
    stroke(T([(0.42, -0.53), (0.44, -0.57)]), 0.01, 0.006, sm, y=-0.07)
    blob(T([(0.22, -0.56), (0.55, -0.56), (0.55, -0.59), (0.22, -0.59)]), M['straw'], y=-0.05, ink=iw * 0.5)
    for pts in (((0.0, -0.03), (0.14, -0.1), (0.28, -0.16)), ((0.04, 0.08), (0.18, 0.02), (0.3, -0.06)),
                ((0.3, -0.18), (0.26, -0.12), (0.3, -0.05))):
        stroke(T(list(pts)), 0.017, 0.004, sm, y=-0.07)
    # ---- 앞팔 (쭉 뻗어 손을 펼침: 방금 놓음)
    limb(T([(0.16, 0.47), (0.3, 0.5), (0.45, 0.53)]), [0.14, 0.12, 0.1], M['cloth'], y=-0.08, per=4)
    stroke(T([(0.38, 0.49), (0.44, 0.53), (0.4, 0.57)]), 0.014, 0.004, sm, y=-0.1)
    limb(T([(0.45, 0.53), (0.57, 0.565), (0.68, 0.6)]), [0.095, 0.08, 0.068], M['tekko'], y=-0.085, per=4)
    hx, hz = 0.72, 0.61
    blob(T(closed([(0.67, 0.58), (0.74, 0.57), (0.78, 0.61), (0.74, 0.65), (0.67, 0.64)], 3)), M['skin'], y=-0.09)
    for (a, L) in ((48, 0.08), (22, 0.1), (2, 0.1), (-18, 0.085), (-55, 0.06)):
        x1, z1 = hx + 0.03 + math.cos(math.radians(a)) * L, hz + math.sin(math.radians(a)) * L
        limb(T([(hx + 0.03, hz), (x1, z1)]), [0.026, 0.018], M['skin'], y=-0.088, per=2, ink=iw * 0.55)
    # ---- 머리 (두건: 눈만 드러남, 앞으로 숙임)
    hc = (0.25, 0.65)
    H = lambda pts: T(_tf(pts, hc[0], hc[1], 1.0, -12))
    blob(H(closed([(-0.12, 0.02), (-0.09, 0.11), (0.0, 0.14), (0.09, 0.11), (0.13, 0.03), (0.14, -0.04),
                   (0.12, -0.1), (0.04, -0.14), (-0.06, -0.13), (-0.12, -0.06)], 5)), M['hood'], y=-0.05)
    blob(H([(0.0, 0.05), (0.14, 0.045), (0.152, -0.035), (0.01, -0.025)]), M['skin'], y=-0.06, outline=False)
    blob(H(closed([(0.04, 0.004), (0.085, 0.026), (0.13, 0.012), (0.09, -0.012)], 3)), M['eyew'], y=-0.065,
         outline=False)
    disc(*H([(0.1, 0.006)])[0], 0.015, sm, y=-0.07, n=10, outline=False)
    stroke(H([(0.02, 0.062), (0.08, 0.052), (0.15, 0.022)]), 0.03, 0.01, sm, y=-0.07)
    stroke(H([(0.035, 0.004), (0.085, 0.03), (0.135, 0.012)]), 0.012, 0.004, sm, y=-0.072)
    stroke(H([(0.05, -0.014), (0.13, -0.016)]), 0.007, 0.003, sm, y=-0.07)
    stroke(H([(0.148, 0.02), (0.158, -0.02)]), 0.01, 0.004, sm, y=-0.07)
    for pts in (((-0.06, 0.08), (-0.02, 0.0), (-0.06, -0.08)), ((0.0, -0.06), (0.06, -0.1), (0.1, -0.08))):
        stroke(H(list(pts)), 0.012, 0.003, sm, y=-0.07)
    # 두건 매듭 (뒤통수)
    blob(H(closed([(-0.14, 0.04), (-0.1, 0.08), (-0.08, 0.02), (-0.12, -0.0)], 3)), M['hood'], y=-0.055, ink=iw * 0.6)


def arm_ninja():
    _ink(0.013)
    b = _board()
    _card('手裏剣', [('#232c3d', 0.0, 0.75, 0.95, 0.12)], aspect=1.25, seed=107, moon=(0.22, 0.24, 0.13, '#efdcaa'),
          halo=('#c7d6da', 0.85), pos='tr', sign='bl')
    M = dict(cloth=toon('nj_cloth', U.AI, boka=('z', 0.55, 0.0, '#24364f', 0.55), pat='asanoha', pat_col='#3a5478',
                        pat_map='xz', pat_scale=(9, 5.2), pat_amt=0.55),
             cloth2=toon('nj_cloth2', '#2c3d5a', pat='asanoha', pat_col='#34486a', pat_map='xz', pat_scale=(9, 5.2),
                         pat_amt=0.5),
             pants=toon('nj_pants', '#4a5a74', boka=('z', 0.05, -0.15, '#34425a', 0.6), pat='shima', pat_col='#3b4a62',
                        pat_map='xz', pat_scale=(14, 1), pat_rot=35, pat_amt=0.45),
             pants2=toon('nj_pants2', '#394860', pat='shima', pat_col='#30405a', pat_map='xz', pat_scale=(14, 1),
                         pat_rot=35, pat_amt=0.4),
             wrap=toon('nj_wrap', '#d9d0bb', boka=('x', 0.4, 0.25, '#b3ab9b', 0.5)),
             wrap2=toon('nj_wrap2', '#b3ab9b'),
             tekko=toon('nj_tekko', '#3c3f4a', pat='kikko', pat_col='#6e6a62', pat_map='xz', pat_scale=(10, 10),
                        pat_amt=0.7),
             tabi=toon('nj_tabi', '#40444e'), straw=toon('nj_straw', '#c9a86a'),
             skin=toon('nj_skin', '#e6c49a'), eyew=toon('nj_eyew', '#f2ead6'),
             hood=toon('nj_hood', '#3b3f52', boka=('z', 0.8, 0.6, '#2f3446', 0.4)),
             under=toon('nj_under', U.BENI, pat='kanoko', pat_col='#f0dcc8', pat_map='xz', pat_scale=(26, 26)),
             obi=toon('nj_obi', U.SHU, pat='shima', pat_col='#8e3324', pat_map='xz', pat_scale=(30, 1), pat_rot=80),
             obi2=toon('nj_obi2', '#9a3a2a'),
             saya=toon('nj_saya', '#64302a', boka=('z', 0.2, 0.6, '#7c3c30', 0.5)),
             tsuka=toon('nj_tsuka', '#cfc4a8', pat='kanoko', pat_col='#3a3530', pat_map='xz', pat_scale=(30, 30)),
             iron=toon('nj_iron', '#5b5f66'),
             lit=toon('nj_lit', '#c2c7c9', boka=('x', 0.3, 0.95, '#ece9df', 0.6)), shd=toon('nj_shd', '#4e5663'))
    ox = -0.28
    _ninja_fig(M, ox=ox, board=b)
    # 날아가는 표창 셋 + 바람 줄 (먹 · 옅은 쪽)
    trail = toon('nj_trail', '#d7e2e4' if b else '#9fb3bd')
    hx, hz = 0.72 + ox + 0.06, 0.62
    stars = ((0.74, 0.84, 15, 0.14), (0.86, 0.52, 40, 0.15)) if b else         ((0.78, 0.9, 15, 0.1), (0.98, 0.62, 40, 0.11), (0.8, 0.34, 70, 0.095))
    for (x, z, a, r) in stars:
        _star4(x, z, r, (M['lit'], M['shd']), y=-0.12, ang=a, ink=INK_W * 0.7)
        dx, dz = x - hx, z - hz
        L = math.hypot(dx, dz); ux, uz = dx / L, dz / L
        for k, off in enumerate((0.0,) if b else (-0.03, 0.0, 0.03)):
            nx, nz = -uz * off, ux * off
            s0, s1 = (0.3, 0.72) if b else (0.18 + 0.1 * abs(k - 1), 0.78)
            pts = [(hx + nx + ux * L * (s0 + (s1 - s0) * i / 8), hz + nz + uz * L * (s0 + (s1 - s0) * i / 8))
                   for i in range(9)]
            strip(pts, [0.003 + (0.012 if (k == 1 or b) else 0.007) * i / 8 for i in range(9)], trail, -0.06)
    if b:
        return
    # 지붕 마루 (기와 마루 + 끝 기와) + 기와 비탈 (줄) + 달 앞 구름
    tile = toon('nj_tile', '#5d6670', boka=('z', -0.62, -0.95, '#3f4852', 0.7))
    ridge = toon('nj_ridge', '#4b545e')
    blob([(-1.35, -0.585), (1.2, -0.585), (1.2, -0.68), (-1.35, -0.68)], ridge, y=0.2)
    blob(closed([(1.05, -0.58), (1.1, -0.48), (1.2, -0.46), (1.24, -0.58)], 3), ridge, y=0.19)
    blob([(-1.35, -0.68), (1.2, -0.68), (1.2, -1.0), (-1.35, -1.0)], tile, y=0.25)
    for i in range(23):
        x = -1.32 + 2.5 * i / 22
        stroke([(x, -0.69), (x - 0.06, -1.0)], 0.012, 0.01, U.sumi(), y=0.22)
    for i in range(24):
        disc(-1.3 + 2.48 * i / 23, -0.69, 0.024, ridge, y=0.21, n=10, ink=INK_W * 0.5)
    cl = toon('nj_cloud', '#59647a', boka=('z', 0.55, 0.75, '#3a4458', 0.7))
    kumo([(-1.05, 0.62, 0.08), (-0.9, 0.66, 0.11), (-0.72, 0.63, 0.09), (-0.58, 0.6, 0.06)], cl, y=0.3, flat=0.4)


# ----------------------------------------------------------------- 지진: 안세이 대지진 판화 — 땅이 갈라져 들리고 집이 기울어 무너짐, 흙먼지
def _house(bx, bz, w, h, ang, M, y, tiles=True, lean_roof=0.0):
    """에도 마치야 한 채: 아래 판벽 · 위 회벽 · 격자창 · 기와 지붕 (밑변 가운데 (bx, bz) 기준으로 ang 만큼 기욺)."""
    sm = U.sumi()
    T = lambda pts: _tf(pts, bx, bz, 1.0, ang)
    hw, wh = w / 2, h * 0.6
    blob(T([(-hw, 0.0), (hw, 0.0), (hw, wh * 0.42), (-hw, wh * 0.42)]), M['wood'], y=y)
    blob(T([(-hw, wh * 0.42), (hw, wh * 0.42), (hw, wh), (-hw, wh)]), M['wall'], y=y)
    for x in (-hw + 0.012, -hw * 0.05, hw - 0.012):
        stroke(T([(x, 0.0), (x, wh)]), 0.016, 0.014, sm, y=y - 0.03)
    stroke(T([(-hw, wh * 0.42), (hw, wh * 0.42)]), 0.012, 0.012, sm, y=y - 0.03)
    for i in range(5):
        x = -hw + 0.04 + (w - 0.08) * i / 4
        stroke(T([(x, 0.02), (x, wh * 0.4)]), 0.006, 0.006, sm, y=y - 0.03)
    blob(T([(hw * 0.1, wh * 0.52), (hw * 0.82, wh * 0.52), (hw * 0.82, wh * 0.88), (hw * 0.1, wh * 0.88)]), M['lat'],
         y=y - 0.01, ink=INK_W * 0.6)
    for i in range(6):
        x = hw * 0.1 + hw * 0.72 * (i + 0.5) / 6
        stroke(T([(x, wh * 0.53), (x, wh * 0.87)]), 0.007, 0.007, sm, y=y - 0.035)
    # 지붕 (처마 넓게) · 마루 · 기와 줄
    r0, r1 = wh, h
    roof = [(-hw - 0.08, r0), (hw + 0.08, r0), (hw - 0.03 + lean_roof, r1), (-hw + 0.03 + lean_roof, r1)]
    blob(T(roof), M['roof'], y=y - 0.02)
    blob(T([(-hw + 0.0 + lean_roof, r1 - 0.01), (hw + lean_roof, r1 - 0.01), (hw - 0.01 + lean_roof, r1 + 0.035),
            (-hw + 0.01 + lean_roof, r1 + 0.035)]), M['ridge'], y=y - 0.03, ink=INK_W * 0.7)
    blob(T(closed([(hw + lean_roof - 0.01, r1 - 0.005), (hw + lean_roof + 0.04, r1 + 0.06),
                   (hw + lean_roof + 0.06, r1 + 0.0)], 3)), M['ridge'], y=y - 0.035, ink=INK_W * 0.6)
    if tiles:
        n = max(5, int(w / 0.06))
        for i in range(n + 1):
            t = i / n
            a = (-hw - 0.08 + (w + 0.16) * t, r0)
            b_ = (-hw + 0.03 + lean_roof + (w - 0.06) * t, r1)
            stroke(T([a, b_]), 0.009, 0.007, sm, y=y - 0.035)
        stroke(T([(-hw - 0.08, r0 + 0.012), (hw + 0.08, r0 + 0.012)]), 0.016, 0.016, sm, y=y - 0.036)


def _dust(lobes, mat, y, streak=None, rnd=None, ink=None):
    """흙먼지: 크기 제각각 덩이의 윗선 (소용돌이 없이) + 위로 흩어지는 옅은 결."""
    kumo(lobes, mat, y=y, swirl=False, ink=ink or INK_W * 0.55, flat=0.35)
    if streak is not None:
        rnd = rnd or random.Random(3)
        for cx, cz, r in lobes[::2]:
            x0, z0 = cx + rnd.uniform(-r, r) * 0.5, cz + r * 0.6
            stroke([(x0, z0), (x0 + rnd.uniform(-0.04, 0.04), z0 + r * 0.6), (x0 + rnd.uniform(-0.08, 0.08), z0 + r * 1.1)],
                   0.012, 0.002, streak, y=y - 0.03)


def arm_quake():
    _ink(0.014)
    b = _board()
    _card('地震', [('#3f3a3c', 0.0, 0.55, 0.92, 0.3), ('#b4583a', 0.3, 0.6, 0.0, 0.6)], aspect=1.3, seed=127,
          halo=('#d9c9a4', 0.85), pos='tl', sign='br', margin=(0.0, 0.07, 0.0, 0.0))
    if not _board():
        rig.STYLE.CFG.pop('aspect', None)
    rnd = random.Random(127)
    sm = U.sumi()
    M = dict(wood=toon('q_wood', '#6b4a32', boka=('z', 0.0, 0.2, '#57402e', 0.4)),
             wall=toon('q_wall', '#e6dcc4', boka=('x', -0.3, 0.3, '#cfc3a6', 0.5)),
             lat=toon('q_lat', '#7f4e32'),
             roof=toon('q_roof', '#6a737c', boka=('z', 0.6, 0.2, '#4b535c', 0.5)),
             ridge=toon('q_ridge', '#4b535c'))
    earth = toon('q_earth', '#b08850', boka=('z', -0.2, -0.85, '#6e4f30', 0.8), pat='stripe', pat_col='#8e6a3e',
                 pat_map='xz', pat_scale=(1.0, 7.0), pat_amt=0.5)
    earth2 = toon('q_earth2', '#a07a48', boka=('z', -0.4, -0.85, '#5e4329', 0.8), pat='stripe', pat_col='#7e5a34',
                  pat_map='xz', pat_scale=(1.0, 7.0), pat_amt=0.5)
    grass = toon('q_grass', U.KUSA)
    wall_in = toon('q_crackwall', U.TAISHA, boka=('z', -0.1, -0.4, '#4f2f22', 0.8))
    dust = toon('q_dust', '#c9b48c', boka=('z', -0.2, 0.5, '#e4d8bc', 0.7))
    dust2 = toon('q_dust2', '#a99572', boka=('z', -0.5, -0.1, '#c9b48c', 0.6))
    if b:
        # 판 컷: 둘로 쪼개져 V 로 벌어진 땅덩이 + 기우는 집 하나 + 갈라진 틈에서 오르는 먼지
        L_ = [(-0.86, -0.08), (-0.06, 0.16), (-0.02, -0.02), (-0.1, -0.16), (-0.03, -0.3), (-0.12, -0.46),
              (-0.06, -0.58), (-0.82, -0.58)]
        R_ = [(0.14, -0.1), (0.86, -0.2), (0.84, -0.58), (0.06, -0.58), (0.13, -0.44), (0.06, -0.32), (0.15, -0.22)]
        blob([(-0.12, 0.14), (0.18, -0.08), (0.16, -0.6), (-0.12, -0.6)], sm, y=0.1, outline=False)
        blob(L_, earth, y=0.0, corner=40)
        blob(R_, earth2, y=0.0, corner=40)
        blob([(-0.06, 0.16), (0.04, 0.04), (0.02, -0.14), (-0.02, -0.02)], wall_in, y=-0.01, outline=False)
        blob([(-0.86, -0.08), (-0.06, 0.16), (-0.07, 0.1), (-0.86, -0.14)], grass, y=-0.02, outline=False)
        blob([(0.14, -0.1), (0.86, -0.2), (0.86, -0.25), (0.14, -0.15)], grass, y=-0.02, outline=False)
        _house(-0.5, 0.03, 0.52, 0.58, -24, M, y=-0.05, tiles=False)
        _dust([(0.0, 0.14, 0.08), (0.1, 0.22, 0.11), (0.2, 0.18, 0.07)], dust, -0.12)
        for pts in (((-0.09, -0.2), (-0.3, -0.24), (-0.4, -0.18), (-0.56, -0.22)),
                    ((0.12, -0.38), (0.32, -0.36), (0.42, -0.44), (0.6, -0.42))):
            stroke(list(pts), 0.03, 0.008, sm, y=-0.06)
        return
    # ---- 먼 거리: 지붕들 (옅은 먹) + 불길과 연기 (안세이 대지진의 불)
    far = toon('q_far', '#8a7e74')
    far_pts = [(-1.3, -0.14)]
    x = -1.3
    while x < 1.3:
        w_ = rnd.uniform(0.18, 0.32); hh = rnd.uniform(0.05, 0.12)
        far_pts += [(x + 0.02, -0.14 + hh), (x + w_ * 0.5, -0.14 + hh + 0.05), (x + w_ - 0.02, -0.14 + hh)]
        x += w_
    far_pts += [(1.3, -0.14), (1.3, -0.5), (-1.3, -0.5)]
    blob(far_pts, far, y=0.5, ink=INK_W * 0.5)
    smoke = toon('q_smoke', '#5e5452', boka=('z', 0.3, 0.95, '#3f3836', 0.7))
    kumo([(0.7, 0.06, 0.12), (0.84, 0.2, 0.16), (0.98, 0.36, 0.17), (1.12, 0.5, 0.14), (1.24, 0.62, 0.1)], smoke,
         y=0.48, swirl=False, flat=0.3)
    fo, fi = toon('q_fire', U.SHU), toon('q_fire_i', U.KIHADA)
    for x0, s_ in ((0.74, 0.22), (0.92, 0.3), (1.12, 0.24)):
        flame(x0, -0.1, s_, (fo, fi), y=0.46)
    # ---- 땅: 왼쪽 판이 크게 들리고 오른쪽 판이 꺼짐, 그 사이 갈라진 틈
    top_l = [(-1.3, -0.36), (-0.06, 0.04)]
    crack_l = [(-0.06, 0.04), (-0.02, -0.22), (-0.11, -0.4), (-0.03, -0.55), (-0.12, -0.72), (-0.06, -0.86),
               (-0.1, -1.02)]
    crack_r = [(0.16, -0.5), (0.22, -0.6), (0.1, -0.7), (0.17, -0.82), (0.08, -1.02)]
    crack_l[-1] = (-0.1, -1.06); crack_r[-1] = (0.08, -1.06)
    blob([(-0.14, 0.06), (0.26, -0.44), (0.26, -1.06), (-0.14, -1.06)], sm, y=0.15, outline=False)
    blob(top_l + crack_l[1:] + [(-1.3, -1.06)], earth, y=0.0, corner=40)
    blob([(0.16, -0.5), (1.3, -0.44), (1.3, -1.06)] + crack_r[::-1][:-1], earth2, y=0.0, corner=40)
    # 틈 안쪽 벽 (들린 판의 단면 · 꺼진 판의 단면)
    blob([(-0.06, 0.04), (0.06, -0.08), (0.04, -0.36), (-0.02, -0.22)], wall_in, y=-0.01, ink=INK_W * 0.5)
    blob([(0.16, -0.5), (0.26, -0.5), (0.26, -0.64), (0.22, -0.6)], wall_in, y=-0.01, outline=False)
    # 풀 가장자리 (찢긴 풀뿌리)
    blob([(-1.3, -0.36), (-0.06, 0.04), (-0.08, -0.02), (-1.3, -0.42)], grass, y=-0.02, outline=False)
    blob([(0.16, -0.5), (1.3, -0.44), (1.3, -0.49), (0.16, -0.55)], grass, y=-0.02, outline=False)
    for i in range(6):
        x0, z0 = -0.07 + 0.01 * i, 0.02 - 0.06 * i
        stroke([(x0, z0), (x0 + 0.05, z0 - 0.02), (x0 + 0.08, z0 - 0.06)], 0.008, 0.002, sm, y=-0.03)
    # 잔 금 (가지 친 균열)
    for pts in (((-0.12, -0.42), (-0.3, -0.36), (-0.42, -0.46), (-0.6, -0.4)),
                ((-0.3, -0.36), (-0.36, -0.24), (-0.5, -0.2)),
                ((-0.08, -0.7), (-0.32, -0.74), (-0.44, -0.66)),
                ((0.16, -0.66), (0.36, -0.64), (0.48, -0.72), (0.66, -0.68)),
                ((0.36, -0.64), (0.42, -0.56)),
                ((0.12, -0.88), (0.34, -0.92), (0.5, -0.86))):
        stroke(list(pts), 0.024, 0.004, sm, y=-0.03)
    # ---- 집: 들린 판 위에서 틈 쪽으로 기욺 · 꺼진 판 위 집은 틈으로 쓰러짐 · 그 뒤 집도 기욺
    _house(0.9, -0.44, 0.42, 0.5, 9, M, y=0.06)
    _house(-0.7, -0.24, 0.58, 0.62, -22, M, y=-0.05)
    _house(0.46, -0.48, 0.5, 0.54, 27, M, y=-0.07, lean_roof=-0.06)
    # ---- 날리는 기와 · 흙덩이
    for i in range(10):
        x = rnd.uniform(0.1, 0.7); z = rnd.uniform(0.1, 0.44)
        a = rnd.uniform(0, 180)
        blob(_tf([(-0.03, -0.012), (0.03, -0.012), (0.03, 0.012), (-0.03, 0.012)], x, z, 1, a), M['ridge'], y=-0.12,
             ink=INK_W * 0.5)
    for i in range(8):
        x = rnd.uniform(-0.25, 0.3); z = rnd.uniform(0.0, 0.3)
        blob(_tf(closed([(-0.03, 0.0), (0.0, 0.025), (0.035, 0.0), (0.0, -0.025)], 2), x, z, 1, rnd.uniform(0, 90)),
             earth2, y=-0.12, ink=INK_W * 0.5)
    # ---- 흙먼지 (틈에서 · 집 밑에서 솟음)
    # 흙먼지: 크기 제각각 덩이 (소용돌이 없음) + 끝이 말리는 판화 연기 띠 몇 가닥
    streak = toon('q_streak', '#8a7a62')
    _dust([(-0.2, -0.04, 0.06), (-0.1, 0.06, 0.1), (0.02, 0.12, 0.08), (0.1, 0.04, 0.11), (0.22, -0.04, 0.07),
           (0.3, -0.12, 0.05)], dust, -0.14, streak, rnd)
    _dust([(-1.24, -0.42, 0.05), (-1.12, -0.38, 0.08), (-0.98, -0.34, 0.06), (-0.86, -0.32, 0.05)], dust2, -0.13)
    _dust([(0.22, -0.52, 0.05), (0.32, -0.48, 0.07), (0.44, -0.5, 0.05), (0.56, -0.52, 0.06), (0.68, -0.5, 0.04)],
          dust2, -0.13)


# ----------------------------------------------------------------- 거울 반사: 신경 (청동 거울 뒷면 무늬) 이 비쭈기 가지에 걸려 반사광을 쏨
def _shinkyo(M, cx, cz, R, sx, y, board=False):
    sm = U.sumi()
    E = lambda r, a: (cx + math.cos(math.radians(a)) * r * sx, cz + math.sin(math.radians(a)) * r)
    # 두께 (오른쪽 초승달) · 바깥 테
    disc(cx + R * 0.1, cz, R, M['edge'], y=y + 0.03, n=56, sx=sx)
    disc(cx, cz, R, M['rim'], y=y, n=56, sx=sx)
    # 톱니 띠 (거치문)
    disc(cx, cz, R * 0.86, M['band'], y=y - 0.01, n=56, sx=sx, outline=False)
    K = 18 if board else 30
    for i in range(K):
        a0, a1 = 360 * i / K, 360 * (i + 1) / K
        blob([E(R * 0.86, a0), E(R * 0.86, a1), E(R * 0.74, (a0 + a1) / 2)], M['rim'], y=y - 0.015, outline=False)
    _ring(cx, cz, R * 0.86, 0.014, sm, y - 0.03, n=56, sx=sx)
    # 안 띠 (녹청) + 젖꼭지 돌기 여덟 + 사이 구름 소용돌이
    disc(cx, cz, R * 0.72, M['patina'], y=y - 0.02, n=56, sx=sx)
    if not board:
        for i in range(8):
            a = 22.5 + 45 * i
            x, z = E(R * 0.56, a)
            disc(x, z, R * 0.055, M['boss'], y=y - 0.03, n=12, sx=sx, ink=INK_W * 0.5)
            a2 = a + 22.5
            x2, z2 = E(R * 0.56, a2)
            pts = [(x2 + math.cos(math.radians(150 - k * 30)) * R * 0.06 * (1 - k * 0.08) * sx,
                    z2 + math.sin(math.radians(150 - k * 30)) * R * 0.06 * (1 - k * 0.08)) for k in range(10)]
            stroke(pts, 0.01, 0.003, sm, y=y - 0.035, per=2)
        _ring(cx, cz, R * 0.42, 0.012, sm, y - 0.035, n=48, sx=sx)
    # 가운데 꼭지 (뉴) + 빛
    disc(cx, cz, R * 0.17, M['knob'], y=y - 0.04, n=24, sx=sx)
    disc(cx - R * 0.05 * sx, cz + R * 0.05, R * 0.06, M['knob_hi'], y=y - 0.05, n=12, sx=sx, outline=False)
    # 테 빛 (왼쪽 위 호)
    _ring(cx, cz, R * 0.94, 0.02, M['rim_hi'], y - 0.02, n=24, sx=sx, a0=100, a1=170)


# ----------------------------------------------------------------- 거울 반사 (12-05 다시, 유저 "다시"):
# 아마테라스 바위굴 (天岩戸) — 굴 틈에서 새어 나온 빛줄기가 비쭈기 가지에 걸린 야타 거울의 '닦은 앞면' 에 맞고
# 꺾여 오른쪽 아래로 넓게 쏟아짐 (들어오는 빛 / 나가는 빛이 거울에서 Λ 로 꺾임). 앞면은 은빛 · 빛 줄 (광택) 로.
# 판 컷: 거울 앞면 + 두 빛줄기 (가는 것 들어옴 · 넓은 것 나감) 만.
def _clip_half(poly, nx, nz, d):
    """다각형을 nx*x + nz*z <= d 쪽만 남김 (서덜랜드-호지먼 한 번)."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        fa, fb = nx * a[0] + nz * a[1] - d, nx * b[0] + nz * b[1] - d
        if fa <= 0:
            out.append(a)
        if (fa <= 0) != (fb <= 0):
            t = fa / (fa - fb)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _sheen(cx, cz, rx, rz, ang, d0, d1):
    """타원 안 비스듬한 빛 줄 (거울 광택): 방향 ang 에 수직인 두 평행선 사이."""
    a = math.radians(ang)
    nx, nz = -math.sin(a), math.cos(a)
    poly = _ell(cx, cz, rx, rz, n=48)
    poly = _clip_half(poly, nx, nz, nx * cx + nz * cz + d1)
    poly = _clip_half(poly, -nx, -nz, -(nx * cx + nz * cz + d0))
    return poly


def _beam(A, B, wa, wb):
    ax, az = A; bx, bz = B
    L = math.hypot(bx - ax, bz - az)
    nx, nz = -(bz - az) / L, (bx - ax) / L
    return [(ax + nx * wa / 2, az + nz * wa / 2), (bx + nx * wb / 2, bz + nz * wb / 2),
            (bx - nx * wb / 2, bz - nz * wb / 2), (ax - nx * wa / 2, az - nz * wa / 2)]


def _star(cx, cz, r, r2, k, ang=0.0):
    return [(cx + math.cos(math.radians(ang + 180 * i / k)) * (r if i % 2 == 0 else r2),
             cz + math.sin(math.radians(ang + 180 * i / k)) * (r if i % 2 == 0 else r2)) for i in range(2 * k)]


def _yata(M, cx, cz, rx, rz, y, board=False):
    """야타 거울 앞면 (아래를 보게 기울어 세로로 눌린 타원): 뒤 두께 · 청동 테 · 은빛 닦은 면 · 광택 줄."""
    sm = U.sumi()
    # 뒤 두께 (기울어 위로 보이는 테 뒷면) + 매다는 고리
    blob(_ell(cx, cz + rz * 0.16, rx * 1.02, rz * 1.04, n=48), M['back'], y=y + 0.03)
    disc(cx, cz + rz * 1.12, rx * 0.09, M['rim'], y=y + 0.035, n=16, ink=INK_W * 0.7)
    # 청동 테
    blob(_ell(cx, cz, rx, rz, n=48), M['rim'], y=y)
    # 닦은 앞면 (은빛, 오른쪽 아래로 차가워짐) + 안 테 먹선
    face = _ell(cx, cz, rx * 0.86, rz * 0.84, n=48)
    blob(face, M['face'], y=y - 0.012, ink=INK_W * 0.6)
    # 광택: 왼쪽 위에서 오른쪽 아래로 비스듬한 흰 줄 둘 (굵은 것 · 가는 것) — 비치는 면이라는 표시
    for d0, d1 in ((-0.34, -0.2), (-0.12, -0.07)) if board else ((-0.36, -0.22), (-0.14, -0.09), (0.3, 0.34)):
        p = _sheen(cx, cz, rx * 0.86, rz * 0.84, 35, d0 * rx, d1 * rx)
        if len(p) >= 3:
            blob(p, M['gloss'], y=y - 0.02, outline=False)
    # 테 빛 (왼쪽 위 호) · 테 안 먹 호 (오른쪽 아래 그늘)
    arc = [(cx + math.cos(math.radians(a)) * rx * 0.93, cz + math.sin(math.radians(a)) * rz * 0.92)
           for a in range(100, 176, 6)]
    stroke(arc, 0.022, 0.012, M['rim_hi'], y=y - 0.015)
    if not board:
        arc2 = [(cx + math.cos(math.radians(a)) * rx * 0.93, cz + math.sin(math.radians(a)) * rz * 0.92)
                for a in range(-80, 2, 6)]
        stroke(arc2, 0.012, 0.02, sm, y=y - 0.016)


def arm_r_mirror():
    _ink(0.014)
    b = _board()
    _card('神鏡', [('#1c2030', 0.0, 0.85, 0.97, 0.45)], aspect=1.2, seed=173, pos='tr', sign='bl',
          halo=('#f0dfa0', 0.9))
    M = dict(back=toon('mr2_back', '#6e5228', boka=('x', -0.2, 0.4, '#4a361c', 0.6)),
             rim=toon('mr2_rim', '#b48a3e', boka=('z', 0.4, -0.3, '#7a5a2a', 0.7)),
             face=toon('mr2_face', '#e4e8e2', boka=('x', -0.25, 0.45, '#9fb0b6', 0.75)),
             gloss=toon('mr2_gloss', '#fcfbf2'),
             rim_hi=toon('mr2_rim_hi', '#f0dc98'))
    beam = toon('mr2_beam', '#e9cf72', boka=('x', 0.2, 1.3, '#f6e8b4', 0.7))
    beam_in = toon('mr2_beam_in', '#ecd27a', boka=('z', 1.0, 0.2, '#f8ecc0', 0.6))
    core = toon('mr2_core', '#fffbea')
    flash = toon('mr2_flash', U.KIHADA)
    # 거울은 거의 정면 (닦은 면이 보이게), 빛은 왼쪽 위에서 가늘게 내리꽂혀 면 가운데서 꺾여 오른쪽으로 넓게 나감
    if b:
        cx, cz, rx, rz = 0.0, 0.0, 0.46, 0.42
        P = (cx - 0.08, cz + 0.04)
        O = (-0.46, 0.8)
        E = (0.9, -0.1)
        # 들어오는 빛: 막대처럼 안 보이게 먹선 없이 끝이 가는 빛 (흰 심) + 빛 알갱이
        blob(_beam(O, P, 0.02, 0.1), beam_in, y=-0.05, outline=False)
        blob(_beam(O, P, 0.006, 0.035), core, y=-0.055, outline=False)
        for t, r in ((0.35, 0.05), (0.62, 0.04)):
            blob(_star(O[0] + (P[0] - O[0]) * t + 0.05, O[1] + (P[1] - O[1]) * t, r, r * 0.25, 4, 0), core,
                 y=-0.06, ink=INK_W * 0.3, corner=30)
        blob(_beam(P, E, 0.07, 0.6), beam, y=-0.05, ink=INK_W * 0.9, corner=30)
        blob(_beam(P, E, 0.025, 0.18), core, y=-0.06, outline=False)
        _yata(M, cx, cz, rx, rz, 0.0, board=True)
        blob(_star(P[0], P[1], 0.15, 0.045, 8, 12), flash, y=-0.08, ink=INK_W * 0.6, corner=30)
        disc(P[0], P[1], 0.04, core, y=-0.09, n=12, outline=False)
        return
    cx, cz, rx, rz = 0.04, -0.1, 0.5, 0.46
    P = (cx - 0.06, cz + 0.02)
    S = (-0.62, 0.66)                       # 해 (아마테라스의 빛)
    E = (1.36, -0.34)
    # ---- 해: 붉은 해 + 가로지르는 구름 띠 (판화 해)
    sun = toon('mr2_sun', U.SHU, boka=('z', 0.9, 0.45, '#d8743e', 0.6))
    disc(S[0], S[1], 0.2, sun, y=0.2, n=40)
    cl = toon('mr2_cloud', '#3a4256', boka=('z', 0.62, 0.48, '#4c5670', 0.6))
    kumo([(-1.1, 0.56, 0.08), (-0.94, 0.6, 0.11), (-0.76, 0.57, 0.09), (-0.6, 0.6, 0.1), (-0.44, 0.56, 0.08)], cl,
         y=0.15)
    # ---- 빛: 해에서 내리꽂는 가는 줄기 -> 거울 면 -> 꺾여 오른쪽 아래로 넓게 (가운데 심 · 줄 · 반짝)
    blob(_beam(S, P, 0.08, 0.1), beam_in, y=-0.04, ink=INK_W * 0.5, corner=30)
    blob(_beam(S, P, 0.035, 0.02), core, y=-0.05, outline=False)
    blob(_beam(P, E, 0.07, 0.6), beam, y=-0.04, ink=INK_W * 0.9, corner=30)
    for k, (f, w) in enumerate(((0.0, 0.14), (0.36, 0.05), (-0.36, 0.05))):
        blob(_beam(P, (E[0], E[1] + f * 0.5), 0.02, w), core, y=-0.05 - 0.002 * k, outline=False)
    for (x, z, r) in ((0.72, -0.02, 0.05), (1.06, -0.4, 0.06), (0.98, 0.02, 0.04)):
        blob(_star(x, z, r, r * 0.25, 4, 8), core, y=-0.06, ink=INK_W * 0.35, corner=30)
    # ---- 거울 + 맞은 자리 빛 터짐
    _yata(M, cx, cz, rx, rz, 0.0)
    blob(_star(P[0], P[1], 0.17, 0.05, 8, 12), flash, y=-0.08, ink=INK_W * 0.6, corner=30)
    disc(P[0], P[1], 0.045, core, y=-0.09, n=12, outline=False)
    # ---- 비쭈기 가지 (오른쪽 위에서 들어옴) + 잎 + 매단 붉은 끈 (술 없음)
    twig = toon('mr2_twig', '#5e3d24')
    leaf = toon('mr2_leaf', '#3f5a48', boka=('z', 0.5, 0.75, '#5b7d70', 0.6))
    cord = toon('mr2_cord', U.BENI)
    gz = 0.56
    limb([(1.4, gz + 0.1), (0.9, gz + 0.02), (0.4, gz + 0.0), (-0.12, gz + 0.05)], [0.055, 0.045, 0.035, 0.02], twig,
         y=0.02, per=4)
    rnd = random.Random(173)
    for i in range(11):
        t = i / 10
        x = 1.3 - 1.4 * t
        z = gz + 0.02 * math.sin(t * 3) + (0.03 if i % 2 else -0.03)
        a = (60 if i % 2 else -60) + 180 + rnd.uniform(-15, 15)
        blob(_tf(closed([(0, 0), (0.09, 0.035), (0.19, 0.0), (0.09, -0.035)], 3), x, z, 1, a), leaf, y=0.0,
             ink=INK_W * 0.55)
    top = (cx, cz + rz * 1.12)
    for dx in (-0.1, 0.14):
        limb([top, (cx + dx * 0.6, (top[1] + gz) / 2), (cx + dx, gz)], [0.024, 0.024, 0.022], cord, y=0.01, per=3,
             ink=INK_W * 0.5)
    # ---- 아래: 판화 구름 (왼쪽 아래 · 오른쪽 끝) 으로 빈 곳을 채움
    cl2 = toon('mr2_cloud2', '#e2d6b4', boka=('z', -0.5, -0.75, '#cbbd96', 0.6))
    kumo([(-1.2, -0.62, 0.12), (-1.0, -0.56, 0.16), (-0.78, -0.6, 0.13), (-0.58, -0.66, 0.1)], cl2, y=0.1)


# ----------------------------------------------------------------- 공명 북: 와다이코를 북채로 내려치는 순간 — 걷어붙인 팔 · 세 도모에 · 울려 퍼지는 테
def mitsudomoe(cx, cz, r, mat, y, sx=1.0, rot=90.0):
    """세 도모에: 머리 (둥근) 가 꼬리 (가늘게 휘어 바깥으로) 를 끌며 반시계로 도는 가문."""
    for k in range(3):
        th0 = rot + 120 * k
        hr = r * 0.24
        rho0 = r * 0.5
        cen, ws = [], []
        n = 18
        for i in range(n + 1):
            t = i / n
            th = math.radians(th0 - 125 * t)
            rho = rho0 + (r * 0.92 - rho0) * t ** 1.3
            cen.append((math.cos(th) * rho, math.sin(th) * rho))
            ws.append(2 * hr * (1 - t) ** 0.9 + 0.004)
        poly = ribbon(cen, ws)
        poly = [(cx + x * sx, cz + z) for x, z in poly]
        blob(poly, mat, y=y, outline=False)
        disc(cx + cen[0][0] * sx, cz + cen[0][1], hr, mat, y=y - 0.001, n=20, sx=sx, outline=False)


def _drum(M, cx, cz, R, sx, y, board=False):
    sm = U.sumi()
    E = lambda c, r, a, s=sx: (c[0] + math.cos(math.radians(a)) * r * s, c[1] + math.sin(math.radians(a)) * r)
    bx = cx + R * 0.95
    back = (bx, cz)
    # 통: 앞 가죽 (왼쪽) -> 배 불룩 -> 뒤 가죽 (오른쪽, 조금 작게)
    top = [(cx + (bx - cx) * t, cz + R * (1.0 + 0.14 * math.sin(math.pi * t)) - 0.04 * t) for t in [i / 14 for i in range(15)]]
    bot = [(x, 2 * cz - z) for x, z in top]
    arc = [E(back, R * 0.96, a, sx * 0.9) for a in range(90, -91, -12)]
    blob(top + arc + bot[::-1], M['shell'], y=y + 0.03)
    # 통 무늬: 금 도모에 문장 (보이는 배 쪽) + 쇠고리 + 통 결
    xr = cx + R * sx
    if not board:
        for t in (0.25, 0.75):
            x = xr + (bx + R * 0.86 * sx * 0.9 - xr) * t
            pts = [(x + 0.04 * math.sin(math.pi * u), cz - R * 1.05 + 2.1 * R * u) for u in [i / 10 for i in range(11)]]
            stroke(pts, 0.01, 0.01, sm, y=y + 0.0)
        mx = (xr + bx + R * 0.86 * sx * 0.9) / 2
        disc(mx, cz + 0.12, 0.12, M['gold'], y=y + 0.0, n=20, sx=0.62)
        mitsudomoe(mx, cz + 0.12, 0.1, sm, y - 0.005, sx=0.62)
        _ring(mx, cz - R * 0.55, 0.07, 0.02, M['iron'], y - 0.0, n=20, sx=0.62)
        blob(_ell(mx, cz - R * 0.47, 0.03, 0.045), M['iron'], y=y - 0.002, ink=INK_W * 0.5)
    # 앞 가죽 테 (가죽 끈 테) · 징 두 줄 · 가죽
    disc(cx, cz, R, M['rim'], y=y, n=48, sx=sx)
    for r_, n_ in ((0.95, 26), (0.885, 24)):
        for i in range(n_):
            a = 360 * i / n_ + (0 if r_ > 0.9 else 7)
            x, z = E((cx, cz), R * r_, a)
            disc(x, z, 0.022 if not board else 0.03, M['tack'], y=y - 0.01, n=8, outline=False)
        if board:
            break
    disc(cx, cz, R * 0.82, M['head'], y=y - 0.02, n=48, sx=sx)
    mitsudomoe(cx, cz, R * 0.62, M['tom'], y - 0.03, sx=sx)


def arm_s_drum():
    _ink(0.014)
    b = _board()
    _card('太鼓', [('#262b3b', 0.0, 0.75, 0.95, 0.15)], aspect=1.1, seed=157, pos='tr', sign='br',
          halo=('#efc68a', 0.88), margin=(0.0, 0.06, 0.06, 0.05))
    M = dict(shell=toon('dr_shell', U.SHU, boka=('z', 0.5, 0.8, '#8e3a25', 0.7), boka2=('z', -0.35, -0.62, '#8e3a25', 0.7)),
             rim=toon('dr_rim', '#4a3328'), tack=toon('dr_tack', U.KIHADA), head=toon('dr_head', '#e8d9b4',
                                                                                         boka=('x', -0.25, -0.6, '#c9b48a', 0.7)),
             tom=U.sumi('dr_tom'), gold=toon('dr_gold', '#d8b25c'), iron=toon('dr_iron', '#5b5f66'))
    stick = toon('dr_stick', '#d6b47a', boka=('x', -0.6, -1.0, '#a8824a', 0.6))
    ring = toon('dr_ring', '#ead58c' if b else U.KIHADA, pat=None if b else 'seigaiha', pat_col='#c9a24c',
                pat_map='xz', pat_scale=(9, 18), pat_amt=0.5)
    ring2 = toon('dr_ring2', '#ead58c' if b else U.TAN, pat=None if b else 'seigaiha', pat_col='#a85a30',
                 pat_map='xz', pat_scale=(9, 18), pat_amt=0.5)
    flash = toon('dr_flash', '#fbf3d8')
    cx, cz, R, sx = (-0.12, 0.0, 0.62, 0.66)
    # ---- 울림: 가죽에서 퍼지는 굵은 테 (끊긴 호), 바깥으로 갈수록 가늘게
    rs = ((0.9, 0.07, ring), (1.12, 0.06, ring2), (1.34, 0.05, ring)) if not b else ((0.88, 0.075, ring),
                                                                                 (1.1, 0.06, ring))
    for k, (r_, w_, m_) in enumerate(rs):
        segs = ((100, 168), (176, 252), (48, 90), (262, 300)) if not b else ((105, 170), (178, 250))
        for a0, a1 in segs:
            pts = _circ(cx, cz, R * r_, n=16, sx=0.74, a0=a0 + 3 * k, a1=a1 - 3 * k)
            blob(ribbon(pts, [w_] * 17), m_, y=0.12, ink=INK_W * 0.6, corner=70)
            strip(pts[1:-1], [0.008] * 15, U.sumi(), 0.1)
    # ---- 받침 (판 컷은 없음)
    if not b:
        stand = toon('dr_stand', '#5e3d24')
        for p in (((cx - 0.3, -0.98), (cx + 0.4, -0.48)), ((cx + 0.8, -0.98), (cx + 0.1, -0.48))):
            limb(list(p), [0.07, 0.06], stand, y=0.08, per=2)
        blob([(cx - 0.36, -0.98), (cx + 0.86, -0.98), (cx + 0.86, -0.92), (cx - 0.36, -0.92)], stand, y=0.07)
    _drum(M, cx, cz, R, sx, 0.0, board=b)
    tip = (cx - 0.1, cz - 0.3)
    if b:
        limb([(-0.9, -0.52), tip], [0.075, 0.055], stick, y=-0.08, per=2)
        disc(tip[0] - 0.01, tip[1], 0.045, stick, y=-0.085, n=12)
        return
    # ---- 북채 둘: 하나는 가죽 가운데를 때림 (북채 끝은 화면 밖 손), 하나는 높이 치켜든 채 휘두름 자국
    limb([(-1.3, -0.62), tip], [0.08, 0.055], stick, y=-0.08, per=2)
    disc(tip[0] - 0.01, tip[1], 0.045, stick, y=-0.085, n=12)
    up_tip = (-0.62, 0.96)
    limb([(-1.3, 0.3), up_tip], [0.08, 0.055], stick, y=-0.08, per=2)
    disc(up_tip[0] + 0.01, up_tip[1] + 0.01, 0.045, stick, y=-0.085, n=12)
    mo = toon('dr_motion', '#9aa0aa')
    for k in range(3):
        pts = _circ(-1.3, 0.3, 0.86 - k * 0.1, n=12, a0=52 - k * 2, a1=10 + k * 4)
        strip(pts, [0.005 + 0.012 * math.sin(math.pi * i / 12) for i in range(13)], mo, -0.07)
    # 맞은 자리: 작은 흰 번쩍 + 짧은 먹 빛살 (도모에 위)
    st = []
    for i in range(16):
        a = math.radians(i * 22.5 + 11)
        r_ = 0.13 if i % 2 == 0 else 0.05
        st.append((tip[0] + math.cos(a) * r_ * sx, tip[1] + math.sin(a) * r_))
    blob(st, flash, y=-0.04, ink=INK_W * 0.5, corner=40)
    for i in range(8):
        a = math.radians(i * 45 + 22)
        stroke([(tip[0] + math.cos(a) * 0.17 * sx, tip[1] + math.sin(a) * 0.17),
                (tip[0] + math.cos(a) * 0.25 * sx, tip[1] + math.sin(a) * 0.25)], 0.014, 0.003, U.sumi(), y=-0.05)


# ----------------------------------------------------------------- 강철 게: 쇠 갑옷 두른 큰 게 — 한쪽 집게를 높이 치켜들고 옆걸음 (단노우라 파도)
_CLAW_PALM = [(-0.2, -0.06), (-0.16, 0.07), (-0.02, 0.12), (0.14, 0.125), (0.25, 0.08), (0.29, 0.0), (0.25, -0.1),
              (0.08, -0.14), (-0.1, -0.13)]
_CLAW_FIX = [(0.2, -0.12), (0.27, 0.0), (0.36, 0.02), (0.46, 0.06), (0.55, 0.13), (0.53, 0.03), (0.45, -0.07),
             (0.32, -0.13)]
_CLAW_DAC = [(0.18, 0.06), (0.24, 0.16), (0.36, 0.19), (0.48, 0.17), (0.57, 0.1), (0.5, 0.09), (0.39, 0.08),
             (0.28, 0.04)]


def _claw(M, at, ang, s, y, mirror=False, open_=22, board=False):
    """큰 집게: 부푼 손바닥 + 굵은 고정 손가락 + 벌어진 움직이는 손가락 (안쪽 톱니, 끝은 주홍)."""
    sx = -1 if mirror else 1
    T = lambda pts: _tf(pts, at[0], at[1], s, ang, sx)
    hinge = (0.22, 0.08)
    a = math.radians(open_)
    dac = [(hinge[0] + (x - hinge[0]) * math.cos(a) - (z - hinge[1]) * math.sin(a),
            hinge[1] + (x - hinge[0]) * math.sin(a) + (z - hinge[1]) * math.cos(a)) for x, z in _CLAW_DAC]
    blob(T(dac), M['claw2'], y=y + 0.006, corner=45)
    blob(T(_CLAW_FIX), M['claw2'], y=y + 0.003, corner=45)
    blob(T(closed(_CLAW_PALM, 4)), M['claw'], y=y)
    # 손가락 끝 주홍 (끝 삼각)
    for poly in (dac, _CLAW_FIX):
        i = max(range(len(poly)), key=lambda k: poly[k][0])
        tip = poly[i]
        blob(T([(tip[0] - 0.08, tip[1] + 0.03), tip, (tip[0] - 0.08, tip[1] - 0.04)]), M['tip'], y=y - 0.004,
             outline=False)
    if board:
        return
    # 안쪽 톱니 (희게)
    for poly, rng_, up in ((_CLAW_FIX, (1, 4), 1), (dac, (5, 7), -1)):
        for k in range(rng_[0], rng_[1]):
            p, q = poly[k], poly[k + 1] if k + 1 < len(poly) else poly[0]
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            blob(T([p, (m[0], m[1] + 0.035 * up), q]), M['tooth'], y=y - 0.006, ink=INK_W * 0.4, corner=30)
    # 손바닥 결: 등 쪽 밝은 줄 + 먹 골 + 위 모서리 가시 (주홍)
    stroke(T([(-0.16, 0.05), (0.0, 0.095), (0.2, 0.08)]), 0.022, 0.006, M['hi'], y=y - 0.008)
    stroke(T([(-0.14, -0.04), (0.04, -0.02), (0.24, -0.04)]), 0.014, 0.004, U.sumi(), y=y - 0.01)
    for x in (-0.1, 0.0, 0.1):
        blob(T([(x - 0.025, 0.11), (x + 0.01, 0.17), (x + 0.03, 0.115)]), M['tip'], y=y + 0.002, ink=INK_W * 0.35,
             corner=30)


def _crab2(M, board=False):
    sm = U.sumi()
    iw = INK_W
    # ---- 걷는 다리 넷씩: 넓적다리는 위로 · 바깥으로, 아랫마디는 꺾여 땅을 짚음
    for sx in (-1, 1):
        for k in range(4):
            base = (sx * (0.36 - 0.02 * k), 0.1 - 0.1 * k)
            a1 = math.radians(34 - 24 * k)
            knee = (base[0] + sx * math.cos(a1) * 0.34, base[1] + math.sin(a1) * 0.34)
            a2 = a1 - math.radians(78)
            mid = (knee[0] + sx * math.cos(a2) * 0.26, knee[1] + math.sin(a2) * 0.26)
            a3 = a2 - math.radians(22)
            tip = (mid[0] + sx * math.cos(a3) * 0.17, mid[1] + math.sin(a3) * 0.17)
            mat = M['leg'] if k % 2 else M['leg2']
            yy = 0.06 + 0.012 * k
            _, p1 = limb([base, knee], [0.085, 0.07], mat, y=yy, per=2, ink=iw * 0.9)
            limb([knee, mid], [0.065, 0.05], mat, y=yy - 0.004, per=2, ink=iw * 0.9)
            limb([mid, tip], [0.045, 0.008], M['claw2'], y=yy - 0.008, per=2, ink=iw * 0.8)
            disc(knee[0], knee[1], 0.04, mat, y=yy - 0.006, n=10, ink=iw * 0.5)
            # 넓적다리 위 가시 (주홍)
            n_sp = 2 if board else 4
            for j in range(n_sp):
                t = 0.25 + 0.6 * j / max(1, n_sp - 1)
                px, pz = base[0] + (knee[0] - base[0]) * t, base[1] + (knee[1] - base[1]) * t
                ux, uz = (knee[0] - base[0]) / 0.34, (knee[1] - base[1]) / 0.34
                nx, nz = -uz * sx, ux * sx
                if nz < 0:
                    nx, nz = -nx, -nz
                blob([(px - ux * 0.02 + nx * 0.03, pz - uz * 0.02 + nz * 0.03),
                      (px + ux * 0.02 + nx * 0.08, pz + uz * 0.02 + nz * 0.08),
                      (px + ux * 0.02 + nx * 0.03, pz + uz * 0.02 + nz * 0.03)], M['tip'], y=yy + 0.004,
                     ink=iw * 0.4, corner=30)
    # ---- 집게 팔: 오른쪽은 높이 치켜들어 벌림, 왼쪽은 앞으로 낮게 겨눔
    for base, elbow, wrist in (((0.34, 0.18), (0.56, 0.34), (0.62, 0.52)), ((-0.34, 0.16), (-0.56, 0.1),
                                                                            (-0.68, 0.22))):
        limb([base, elbow], [0.13, 0.115], M['leg2'], y=0.03, per=2, ink=iw)
        limb([elbow, wrist], [0.115, 0.1], M['shell'], y=0.025, per=2, ink=iw)
        disc(elbow[0], elbow[1], 0.065, M['leg2'], y=0.02, n=12, ink=iw * 0.6)
        if not board:
            for t in (0.3, 0.6):
                px, pz = base[0] + (elbow[0] - base[0]) * t, base[1] + (elbow[1] - base[1]) * t
                blob([(px - 0.025, pz + 0.05), (px, pz + 0.11), (px + 0.025, pz + 0.05)], M['tip'], y=0.035,
                     ink=iw * 0.4, corner=30)
    _claw(M, (0.7, 0.66), 66, 1.0, 0.0, open_=24, board=board)
    _claw(M, (-0.8, 0.28), -22, 0.92, 0.0, mirror=True, open_=18, board=board)
    # ---- 등딱지 (앞 가장자리 톱니 · 옆 큰 가시): 갑옷 미늘처럼 가로 띠 + 금 못
    half = [(0.0, 0.3), (0.06, 0.34), (0.1, 0.3), (0.16, 0.35), (0.2, 0.3), (0.27, 0.36), (0.3, 0.29), (0.37, 0.33),
            (0.39, 0.25), (0.54, 0.27), (0.43, 0.17), (0.44, 0.06), (0.38, -0.08), (0.26, -0.19), (0.12, -0.24),
            (0.0, -0.25)]
    cara = half + [(-x, z) for x, z in half[::-1][1:-1]]
    blob(cara, M['shell'], y=-0.02, corner=40)
    for k, (z0, sag, w) in enumerate(((0.16, 0.05, 0.38), (0.04, 0.06, 0.4), (-0.08, 0.06, 0.34))):
        pts = [(-w + 2 * w * i / 10, z0 - sag * math.sin(math.pi * i / 10)) for i in range(11)]
        stroke(pts, 0.018, 0.018, sm, y=-0.05)
        stroke([(x, z + 0.025) for x, z in pts[1:-1]], 0.012, 0.012, M['hi'], y=-0.05)
        if not board:
            for i in range(1, 10, 2):
                x, z = pts[i]
                disc(x, z - 0.035, 0.016, M['gold'], y=-0.055, n=8, ink=iw * 0.35)
    stroke([(0.0, 0.28), (0.0, 0.18)], 0.02, 0.012, sm, y=-0.05)
    for sx in (-1, 1):
        limb([(sx * 0.07, 0.3), (sx * 0.1, 0.4)], [0.035, 0.03], M['leg2'], y=-0.01, per=2, ink=iw * 0.6)
        disc(sx * 0.1, 0.42, 0.028, sm, y=-0.02, n=10, outline=False)


def arm_su_crab():
    _ink(0.014)
    b = _board()
    _card('平家蟹', [('#55687a', 0.0, 0.35, 0.85, 0.0)], aspect=1.2, seed=149, pos='tl', sign='br',
          halo=('#d6d0b5', 0.85), ground_pat=('seigaiha', '#a9bac0', 0.09, 0.22), margin=(0.0, 0.07, 0.0, 0.0))
    if not _board():
        rig.STYLE.CFG.pop('aspect', None)
    M = dict(shell=toon('cr_shell', '#56687e', boka=('z', 0.32, 0.0, '#3a4759', 0.6), pat='kikko', pat_col='#4c5d72',
                        pat_map='xz', pat_scale=(5, 5), pat_amt=0.35),
             claw=toon('cr_claw', '#5e7088', boka=('z', 0.95, 0.4, '#8b9db0', 0.55)),
             claw2=toon('cr_claw2', '#4a5a6e'),
             leg=toon('cr_leg', '#66788e'), leg2=toon('cr_leg2', '#47566a'),
             tip=toon('cr_tip', U.SHU), hi=toon('cr_hi', '#9fb0c0'), gold=toon('cr_gold', U.KIHADA),
             tooth=toon('cr_tooth', '#e6dcc4'))
    if b:
        _crab2(M, board=True)
        return
    _crab2(M)
    # ---- 단노우라 바다: 게가 밀물 속에 서 있음 (다리 끝이 물에 잠김), 물마루 손톱 물보라 + 떠도는 헤이케 깃발
    sea = toon('cr_sea', '#3f6585', boka=('z', -0.5, -1.0, '#2e4566', 0.7))
    foam = toon('cr_foam', '#ece4d0')
    top = []
    for i in range(41):
        x = -1.3 + 2.6 * i / 40
        top.append((x, -0.5 + 0.035 * math.sin(i * 0.9) + 0.02 * math.sin(i * 2.3)))
    blob(top + [(1.3, -1.06), (-1.3, -1.06)], sea, y=-0.15, corner=80)
    for k in range(5):
        z = -0.6 - 0.085 * k
        pts = [(-1.28 + 2.56 * i / 30, z + 0.018 * math.sin(i * 1.1 + k * 1.7)) for i in range(31)]
        strip(pts, [0.01 + 0.006 * math.sin(i * 0.7 + k) for i in range(31)], foam, -0.17)
    for k in range(9):
        x0 = -1.2 + 2.4 * k / 8
        curl(x0, -0.5 + 0.03 * math.sin(k * 2.0), 30 if k % 2 else 150, 0.09, 0.035, foam, y=-0.18,
             curl=-1.5 if k % 2 else 1.5, bend=0.4, n=10, ink=INK_W * 0.45)
    flag = toon('cr_flag', U.SHU)
    blob([(-0.62, -0.74), (-0.3, -0.7), (-0.26, -0.86), (-0.44, -0.82), (-0.58, -0.9)], flag, y=-0.19,
         ink=INK_W * 0.6)
    stroke([(-0.66, -0.66), (-0.24, -0.62)], 0.014, 0.01, U.sumi(), y=-0.2)


# ----------------------------------------------------------------- 마름쇠: 무쇠 마키비시 — 주머니에서 쏟아져 흩날리고, 앞에 큰 놈 하나가 가시를 세움
_TETRA = [(0.0, 0.0, 1.0), (0.9428, 0.0, -0.3333), (-0.4714, 0.8165, -0.3333), (-0.4714, -0.8165, -0.3333)]


def _makibishi(cx, cz, s, M, y, yaw=90.0, pitch=25.0, board=False, rust=True, shadow=None, w=0.2):
    """무쇠 마키비시: 정사면체 네 가시 (셋은 땅을 짚고 하나는 위로). 3D 방향을 돌려 화면에 투영, 먼 가시부터.
    가시마다 밝은 면 · 그늘 면 + 날 빛 · 녹. 가운데는 두드려 뭉친 마디 + 끈 구멍."""
    sm = U.sumi()
    cy, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    tips = []
    for (x, yy, z) in _TETRA:
        x, yy = x * cy - yy * sy_, x * sy_ + yy * cy
        yy, z = yy * cp - z * sp, yy * sp + z * cp
        tips.append((x, yy, z))
    if shadow is not None:
        gz = cz + min(t[2] for t in tips) * s
        blob(_ell(cx + 0.06 * s, gz - 0.02 * s, 1.0 * s, 0.16 * s), shadow, y=y + 0.05, outline=False)
    order = sorted(range(4), key=lambda i: -tips[i][1])
    light = (-0.6, 0.8)
    for n_, i in enumerate(order):
        x, dep, z = tips[i]
        L = math.hypot(x, z)
        tx, tz = cx + x * s, cz + z * s
        ww = w * s * (1.0 + 0.35 * max(0.0, -dep))                  # 이쪽으로 온 가시는 조금 굵게
        yy = y - 0.012 * n_
        if L < 0.3:
            disc(tx, tz, ww * 0.9, M['mid'], y=yy, n=14, ink=INK_W * 0.6)
            disc(tx - ww * 0.25, tz + ww * 0.25, ww * 0.35, M['hi'], y=yy - 0.005, n=10, outline=False)
            continue
        ux, uz = x / L, z / L
        nx, nz = -uz, ux
        lit_side = (nx * light[0] + nz * light[1]) > 0
        A, B = (M['lit'], M['shd']) if lit_side else (M['shd'], M['lit'])
        # 살짝 휜 원뿔 (두드린 쇠): 밑동 넓게 -> 끝 뾰족
        c1 = (cx + x * s * 0.45 + nx * ww * 0.55, cz + z * s * 0.45 + nz * ww * 0.55)
        c2 = (cx + x * s * 0.45 - nx * ww * 0.55, cz + z * s * 0.45 - nz * ww * 0.55)
        blob([(cx, cz), (cx + nx * ww, cz + nz * ww), c1, (tx, tz)], A, y=yy, corner=35)
        blob([(cx, cz), (tx, tz), c2, (cx - nx * ww, cz - nz * ww)], B, y=yy, corner=35)
        strip([(cx + ux * 0.12 * s, cz + uz * 0.12 * s), (cx + x * s * 0.5, cz + z * s * 0.5),
               (tx - ux * 0.05 * s, tz - uz * 0.05 * s)], [0.02 * s, 0.014 * s, 0.003], M['hi'], yy - 0.006)
        if rust and not board:
            rx, rz = cx + x * s * 0.6, cz + z * s * 0.6
            blob(_tf(closed([(-0.06, 0.0), (0.0, 0.03), (0.06, 0.0), (0.0, -0.03)], 2), rx, rz, s,
                     math.degrees(math.atan2(uz, ux))), M['rust'], y=yy - 0.004, outline=False)
    # 가운데: 두드려 뭉친 마디 (울퉁불퉁 네모꼴, 구멍 없음)
    knot = [(cx + math.cos(math.radians(a)) * 0.17 * s * (1.0 + 0.18 * ((i * 7) % 3 - 1)),
             cz + math.sin(math.radians(a)) * 0.15 * s * (1.0 + 0.18 * ((i * 5) % 3 - 1))) for i, a in
            enumerate(range(15, 375, 45))]
    blob(knot, M['mid'], y=y - 0.06, ink=INK_W * 0.6, corner=60)
    blob([(cx - 0.12 * s, cz + 0.02 * s), (cx - 0.04 * s, cz + 0.12 * s), (cx + 0.02 * s, cz + 0.06 * s)], M['hi'],
         y=y - 0.065, outline=False)


def arm_tr_lego():
    _ink(0.014)
    b = _board()
    _card('撒菱', [('#38302c', 0.0, 0.45, 0.92, 0.2), ('#b05a3a', 0.3, 0.55, 0.0, 0.5)], aspect=1.2, seed=151,
          pos='tr', sign='bl', halo=('#d8c9a6', 0.85), margin=(0.0, 0.07, 0.0, 0.0))
    if not _board():
        rig.STYLE.CFG.pop('aspect', None)
    M = dict(lit=toon('ca_lit', '#7d716a', boka=('z', 0.2, 0.9, '#a39588', 0.6)), shd=toon('ca_shd', '#4d4542'),
             mid=toon('ca_mid', '#5f5550'), hi=toon('ca_hi', '#c9bca8'), rust=toon('ca_rust', '#8e4a2a'))
    if b:
        M['lit'] = toon('ca_lit_b', '#a39a90', boka=('z', 0.2, 0.9, '#cdc4b6', 0.6))
        M['shd'] = toon('ca_shd_b', '#5e5550')
        M['mid'] = toon('ca_mid_b', '#746a63')
        _makibishi(-0.5, -0.3, 0.42, M, 0.06, yaw=60, pitch=22, board=True, w=0.22)
        _makibishi(0.1, 0.0, 0.86, M, 0.0, yaw=96, pitch=24, board=True, w=0.22)
        return
    rnd = random.Random(151)
    shadow = toon('ca_shadow', '#56442f')
    # ---- 땅 (낮은 눈높이: 멀리 갈수록 작게) + 자갈 + 억새 덤불
    ground = toon('ca_ground', '#6e5842', boka=('z', -0.1, -0.95, '#43362a', 0.85))
    blob([(-1.3, -0.08), (-0.5, -0.04), (0.3, -0.1), (1.3, -0.05), (1.3, -1.06), (-1.3, -1.06)], ground, y=0.3,
         ink=INK_W * 0.7)
    peb = toon('ca_peb', '#8a7a66')
    for i in range(30):
        z = rnd.uniform(-0.98, -0.12)
        k = 0.4 + 0.6 * (-z)
        disc(rnd.uniform(-1.25, 1.25), z, rnd.uniform(0.01, 0.022) * k * 1.6, peb if i % 3 else U.sumi(), y=0.25, n=8,
             sx=1.6, outline=False)
    grass = toon('ca_grass', '#8a8f5a', boka=('z', -0.5, 0.0, '#b9a160', 0.8))
    for gx, gz, n_, sc in ((-1.0, -1.04, 7, 0.9), (0.98, -1.04, 6, 0.8)):
        for j in range(n_):
            ang = 66 + 48 * j / max(1, n_ - 1) + rnd.uniform(-6, 6)
            c_ = (0.6 if ang > 90 else -0.6) * rnd.uniform(0.5, 1.0)
            curl(gx + rnd.uniform(-0.05, 0.05) * sc, gz, ang, rnd.uniform(0.4, 0.6) * sc, 0.035 * sc, grass,
                 y=(-0.3 if gz < -0.5 else 0.2) - 0.002 * j, curl=c_, bend=0.3, n=14, pw=1.2, ink=0.008)
    # ---- 흩날리는 마키비시 (포물선) + 바람 줄
    mo = toon('ca_motion', '#a8a49a')
    path = [(-1.04, 0.5), (-0.74, 0.6), (-0.44, 0.6), (-0.16, 0.5), (0.06, 0.32), (0.22, 0.12)]
    for k, (x, z) in enumerate(path):
        s_ = 0.09 + 0.016 * k
        _makibishi(x + rnd.uniform(-0.03, 0.03), z + rnd.uniform(-0.03, 0.03), s_, M, -0.04 - 0.01 * k,
                   yaw=rnd.uniform(0, 120), pitch=rnd.uniform(-50, 70), rust=False)
    for off in (-0.07, 0.0, 0.07):
        pts = spline_xz([(-1.3, 0.38 + off), (-1.0, 0.56 + off), (-0.6, 0.66 + off), (-0.24, 0.58 + off)])
        strip(pts, [0.003 + 0.008 * math.sin(math.pi * i / (len(pts) - 1)) for i in range(len(pts))], mo, 0.1)
    # ---- 땅에 박힌 것들 (멀수록 작게) + 앞에 큰 놈
    for (x, z, s_, yw) in ((-0.74, -0.24, 0.1, 10), (-0.28, -0.18, 0.09, 80), (0.58, -0.2, 0.1, 50),
                           (0.94, -0.42, 0.14, 100), (-0.96, -0.56, 0.16, 30), (-0.46, -0.5, 0.15, 60),
                           (0.08, -0.4, 0.13, 35)):
        _makibishi(x, z, s_, M, 0.0, yaw=yw + 50, pitch=24, shadow=shadow)
    _makibishi(0.36, -0.52, 0.5, M, -0.12, yaw=96, pitch=24, shadow=shadow, w=0.22)


WEAPONS.update({
    'arm_water': (arm_water, (0, 0), NAVY),
    'arm_flametower': (arm_flametower, (0, 0), NAVY),
    'arm_ninja': (arm_ninja, (0, 0), NAVY),
    'arm_storm': (arm_storm, (0, 0), NAVY),
    'arm_volcano': (arm_volcano, (0, 0), NAVY),
    'arm_quake': (arm_quake, (0, 0), NAVY),
})


# ===================================================================== 5차 이어서 (12-05): 우키요에 배정 무기 나머지 열
def _ring(cx, cz, r, w, mat, y, n=48, sx=1.0, a0=0.0, a1=360.0):
    pts = [(cx + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r * sx,
            cz + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(n + 1)]
    strip(pts, [w] * len(pts), mat, y)


# ----------------------------------------------------------------- 지정사수 소총: 긴 다네가시마 화승총 + 풍경 (스리모노 정물)
def arm_g_dmr():
    _ink(0.014)
    b = _board()
    _card('火縄銃', [('#3a5675', 0.0, 0.22, 0.9, 0.0)], aspect=1.3, seed=131, pos='tl', sign='br',
          halo=('#d6dbd2', 0.85), ground_pat=('asanoha', '#b8a98a', 0.1, 0.3))
    wood = toon('dm_wood', '#8a4a2a', pat='grain', pat_col='#5e2f1c', pat_map='xz', pat_scale=(1.0, 8.0),
                pat_amt=0.5, boka=('z', -0.05, -0.2, '#4e2616', 0.6))
    iron = U.sumi('dm_iron')
    iron2 = toon('dm_iron2', '#3c4150')
    brass = toon('dm_brass', U.KIHADA, boka=('z', 0.1, -0.1, U.OCHRE, 0.7))
    cord = toon('dm_cord', U.BENI, pat='rope', pat_col='#6e2226', pat_map='uv', pat_scale=(30, 1))
    glass = toon('dm_glass', '#cfe0e2', boka=('z', -0.1, -0.35, U.SORA, 0.7))
    paper = toon('dm_paper', U.SHU)
    sm = U.sumi()
    A = 30 if b else 10
    K = 1.9 if b else 1.0      # 판 컷: 22~28px 에서 선이 아닌 덩어리로 읽히게 두께를 키움
    R = lambda pts: _tf([(x, z * K) for x, z in pts], 0.0, 0.0, 1.0, A)
    # 개머리 (짧게 휜 뺨 대는 개머리) + 총대 (총열 아래 앞까지)
    blob(R(closed([(-1.02, -0.13), (-1.0, 0.03), (-0.6, 0.035), (-0.2, 0.03), (0.72, 0.03), (0.74, -0.025),
                   (-0.2, -0.035), (-0.5, -0.06), (-0.66, -0.15), (-0.9, -0.17)], 3)), wood, y=0.0)
    # 총열 (팔각 쇠, 위에 놋쇠 상감 줄) + 총구 굵게
    blob(R([(-0.42, 0.025), (0.98, 0.04), (0.98, 0.085), (-0.42, 0.075)]), iron, y=-0.02)
    blob(R([(0.92, 0.03), (1.02, 0.03), (1.02, 0.095), (0.92, 0.095)]), iron2, y=-0.025)
    stroke(R([(-0.38, 0.062), (0.92, 0.072)]), 0.008, 0.006, brass, y=-0.035)
    # 놋쇠 띠 셋 + 가늠쇠
    for x in (0.05, 0.42, 0.78):
        blob(R([(x - 0.018, -0.03), (x + 0.018, -0.03), (x + 0.018, 0.09), (x - 0.018, 0.09)]), brass, y=-0.04,
             ink=INK_W * 0.5)
    blob(R([(0.94, 0.09), (0.97, 0.09), (0.965, 0.12)]), brass, y=-0.04, outline=False)
    # 화승 집게 (놋쇠 뱀 꼴) + 화약 접시 + 방아쇠
    limb(R([(-0.3, 0.02), (-0.36, 0.1), (-0.3, 0.16)]), [0.03, 0.026, 0.02], brass, y=-0.05, ink=INK_W * 0.6)
    blob(R([(-0.27, 0.07), (-0.2, 0.07), (-0.2, 0.1), (-0.27, 0.1)]), brass, y=-0.05, ink=INK_W * 0.5)
    limb(R([(-0.38, -0.04), (-0.4, -0.1), (-0.36, -0.13)]), [0.02, 0.018, 0.012], brass, y=-0.03, ink=INK_W * 0.5)
    # 화승 (붉은 끈): 집게에서 총대 아래로 감겨 늘어짐 · 끝에 불씨
    cpath = R([(-0.3, 0.16), (-0.22, 0.24), (-0.1, 0.2), (-0.14, 0.02), (-0.26, -0.12), (-0.18, -0.26),
               (0.0, -0.24), (0.08, -0.32)])
    if b:
        cpath = cpath[:5]
    tube(spline([(x, -0.1, z) for x, z in cpath], 5), 0.014, cord, n=8, name='cord')
    if not b:
        ex, ez = cpath[-1]
        disc(ex, ez, 0.02, toon('dm_ember', U.TAN), y=-0.12, n=10, ink=INK_W * 0.4)
        # 풍경: 총열에 매단 유리 종 + 붉은 단자쿠
        hx, hz = R([(0.6, 0.04)])[0]
        stroke([(hx, hz), (hx, hz - 0.22)], 0.006, 0.006, sm, y=-0.06)
        bell = [(hx - 0.09, hz - 0.36), (hx - 0.08, hz - 0.28), (hx - 0.04, hz - 0.23), (hx, hz - 0.22),
                (hx + 0.04, hz - 0.23), (hx + 0.08, hz - 0.28), (hx + 0.09, hz - 0.36)]
        blob(bell, glass, y=-0.07)
        for k, x in enumerate((-0.05, 0.0, 0.05)):
            stroke([(hx + x - 0.02, hz - 0.33), (hx + x + 0.02, hz - 0.27)], 0.012, 0.006,
                   toon('dm_paint', (U.BENI, U.AI, U.BENI)[k]), y=-0.08)
        stroke([(hx, hz - 0.36), (hx, hz - 0.44)], 0.004, 0.004, sm, y=-0.06)
        blob([(hx - 0.035, hz - 0.44), (hx + 0.035, hz - 0.44), (hx + 0.03, hz - 0.68), (hx - 0.04, hz - 0.66)], paper,
             y=-0.07, ink=INK_W * 0.6)
        stroke([(hx, hz - 0.5), (hx - 0.005, hz - 0.6)], 0.012, 0.006, sm, y=-0.09)


# ----------------------------------------------------------------- 작살총: 쿠니요시 고래잡이 (등에 꽂힌 작살 + 줄)
def _harpoon(mats, ox=0.0, oz=0.0, s=1.0, ang=30, y=0.0, board=False):
    shaft, iron, iron_l, rope, tassel = mats
    K = 1.8 if board else 1.0  # 판 컷: 두께를 키움
    T = lambda pts: _tf([(x, z * K) for x, z in pts], ox, oz, s, ang)
    blob(T([(-0.95, -0.026), (0.42, -0.03), (0.42, 0.03), (-0.95, 0.026)]), shaft, y=y)
    for x in (-0.7, -0.2):
        blob(T([(x - 0.03, -0.034), (x + 0.03, -0.034), (x + 0.03, 0.034), (x - 0.03, 0.034)]), iron, y=y - 0.01,
             outline=False)
    # 쇠 촉: 긴 목 + 큰 미늘 둘 (뒤로 꺾임)
    blob(T([(0.4, -0.04), (0.62, -0.025), (0.62, 0.025), (0.4, 0.04)]), iron, y=y - 0.02)
    blob(T([(0.6, -0.03), (1.08, 0.0), (0.6, 0.03)]), iron_l, y=y - 0.03, corner=40)
    blob(T([(0.86, 0.012), (0.7, 0.16), (0.66, 0.14), (0.76, 0.02)]), iron_l, y=y - 0.025, corner=40)
    blob(T([(0.86, -0.012), (0.7, -0.16), (0.66, -0.14), (0.76, -0.02)]), iron_l, y=y - 0.025, corner=40)
    stroke(T([(0.62, 0.0), (1.0, 0.0)]), 0.008, 0.002, toon('hp_glint', '#e6e4da'), y=y - 0.04)
    # 붉은 술 (촉 뒤)
    blob(T([(0.38, 0.03), (0.3, 0.2), (0.22, 0.22), (0.3, 0.04)]), tassel, y=y - 0.03, ink=INK_W * 0.6)
    blob(T([(0.38, -0.03), (0.28, -0.2), (0.2, -0.21), (0.3, -0.04)]), tassel, y=y - 0.03, ink=INK_W * 0.6)
    # 줄 (꼬리 고리에서 뒤로 물결치며)
    pts = [(-0.95, 0.0), (-1.1, 0.12), (-1.3, 0.02), (-1.45, -0.14), (-1.62, -0.06)] if not board else \
        [(-0.95, 0.0), (-1.04, 0.14), (-0.92, 0.24), (-0.8, 0.14)]
    tube(spline([(x, y - 0.05, z) for x, z in T(pts)], 6), 0.018 * s, rope, n=8, name='hrope')


def arm_g_harpoon():
    _ink(0.015)
    b = _board()
    _card('捕鯨', [('#5f747e', 0.0, 0.3, 0.85, 0.0)], aspect=1.3, seed=137, pos='tl', sign='br',
          halo=('#cfd8d6', 0.85))
    mats = (toon('hp_shaft', '#a8763f', pat='grain', pat_col='#7d5530', pat_map='uv', pat_scale=(12, 1), pat_amt=0.5),
            U.sumi('hp_iron'), toon('hp_iron_l', '#6e7682', boka=('z', 0.1, -0.2, '#3e4450', 0.6)),
            toon('hp_rope', '#d6c08c', pat='rope', pat_col='#9a7a4a', pat_map='uv', pat_scale=(40, 1)),
            toon('hp_tassel', U.BENI))
    if b:
        _harpoon(mats, 0.0, 0.0, 1.0, 34, board=True)
        return
    rnd = random.Random(137)
    whale = toon('hp_whale', '#2a3140', pat='kanoko', pat_col='#e8e0c8', pat_map='xz', pat_scale=(9, 9), pat_amt=0.0)
    belly = toon('hp_belly', '#d9d0b6', pat='stripe', pat_col='#9f9884', pat_map='xz', pat_scale=(1.0, 14.0))
    spot = toon('hp_spot', '#e8e0c8')
    wave = toon('hp_wave', U.BERO, boka=('z', 0.0, -0.6, U.AI, 0.6))
    foam = toon('hp_foam', '#ece4d0')
    wl = toon('hp_wl', '#d9dfdc')
    # 고래 (물 위로 솟은 검은 몸: 왼쪽 뭉툭한 머리 · 오른쪽 치켜든 꼬리 + 흰 점박이)
    fluke = [(0.84, 0.04), (1.0, 0.3), (0.94, 0.66), (1.08, 0.5), (1.26, 0.7), (1.2, 0.38), (1.04, 0.0)]
    blob(fluke, whale, y=0.11, corner=45)
    back = closed([(-1.16, -0.3), (-1.12, 0.06), (-0.86, 0.32), (-0.4, 0.46), (0.2, 0.42), (0.66, 0.24),
                   (0.98, 0.02), (1.06, -0.3)], 8)
    blob(back + [(1.06, -0.5), (-1.16, -0.5)], whale, y=0.1)
    for _ in range(22):
        x = rnd.uniform(-0.7, 0.8); zt = 0.44 - 0.7 * (x / 1.1) ** 2
        z = rnd.uniform(-0.2, zt - 0.08)
        disc(x, z, rnd.uniform(0.016, 0.03), spot, y=0.05, n=10, outline=False)
    blob([(-1.16, -0.26), (-0.6, -0.16), (0.0, -0.12), (0.6, -0.18), (1.06, -0.3), (1.06, -0.42), (-1.16, -0.42)],
         belly, y=0.06, outline=False)
    disc(-0.84, 0.0, 0.035, spot, y=0.04, n=12, ink=INK_W * 0.5)
    disc(-0.835, 0.0, 0.016, U.sumi(), y=0.03, n=8, outline=False)
    stroke([(-1.14, -0.12), (-0.96, -0.15), (-0.74, -0.14)], 0.016, 0.006, spot, y=0.04)
    # 등에 꽂힌 작살 둘 (줄이 뒤로)
    _harpoon(mats, -0.28, 0.66, 0.7, -38, y=-0.05)
    _harpoon(mats, 0.32, 0.72, 0.62, -62, y=-0.06)
    # 물보라 (숨구멍)
    for a, L in ((70, 0.4), (95, 0.46), (115, 0.38)):
        curl(0.62, 0.36, a, L, 0.06, foam, y=-0.02, curl=1.2 if a > 90 else -1.2, bend=0.3, n=12, ink=INK_W * 0.5)
    # 앞 파도 (손톱 물보라)
    for x0, s_ in ((-1.15, 1.35), (-0.3, 1.15), (0.5, 1.3)):
        cen = curl_line(x0, -0.72, 70, 0.7 * s_, 0.32 * s_, bend=0.5, curl=-1.2, n=40, pw=1.1)
        blob(_band(cen), wave, y=-0.1)
        e = cen[-1][0]
        for k, a in enumerate((20, 60, 100)):
            curl(e.x, e.y, a - 40, 0.18 * s_, 0.06 * s_, foam, y=-0.12 - 0.003 * k, curl=-1.4, bend=0.4, n=10,
                 ink=INK_W * 0.45)
    for k in range(3):
        z = -0.58 - k * 0.08
        strip([(-1.2 + 2.4 * i / 30, z + 0.01 * math.sin(i)) for i in range(31)], [0.006] * 31, wl, -0.13)


# ----------------------------------------------------------------- 조명탄총: 료고쿠 하나비 (국화 불꽃 + 솟는 불씨 꼬리)
def _burst(cx, cz, R, mats, y, n=22, seed=1, ring2=True):
    gold, red, white, core = mats
    rnd = random.Random(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.05, 0.05)
        r0, r1 = R * 0.18, R * rnd.uniform(0.86, 1.0)
        pts = [(cx + math.cos(a) * (r0 + (r1 - r0) * t), cz + math.sin(a) * (r0 + (r1 - r0) * t) - 0.06 * R * t * t)
               for t in (0.0, 0.35, 0.7, 1.0)]
        stroke(pts, 0.012 * R / 0.6, 0.034 * R / 0.6, gold, y=y, mid=0.02 * R / 0.6)
        disc(pts[-1][0], pts[-1][1], 0.026 * R / 0.6, red if i % 2 else white, y=y - 0.01, n=8, ink=INK_W * 0.35)
    if ring2:
        for i in range(n // 2):
            a = 2 * math.pi * (i + 0.5) / (n // 2)
            disc(cx + math.cos(a) * R * 0.55, cz + math.sin(a) * R * 0.55, 0.02 * R / 0.6, white, y=y - 0.012, n=8,
                 outline=False)
    disc(cx, cz, R * 0.12, core, y=y - 0.02, n=16, ink=INK_W * 0.5)


def arm_g_flare():
    _ink(0.015)
    b = _board()
    _card('花火', [('#1f2636', 0.0, 0.9, 0.98, 0.3)], aspect=0.86, seed=139, pos='tr', sign='bl',
          halo=('#e9d48a', 0.9))
    gold = toon('fl_gold', U.KIHADA, boka=('z', 0.4, 0.9, '#f2e3a8', 0.6))
    red = toon('fl_red', U.SHU)
    white = toon('fl_white', '#f4eedd')
    core = toon('fl_core', '#fbf3d6')
    trail = toon('fl_trail', U.TAN)
    if b:
        _burst(0.0, 0.12, 0.62, (gold, red, white, core), y=0.0, n=18, seed=3, ring2=False)
        # 솟아오른 꼬리 (아래로 짧게): 불씨 길
        strip([(0.0, -0.06), (0.03, -0.34), (0.0, -0.62)], [0.03, 0.022, 0.006], trail, -0.03)
        for k in range(4):
            disc(0.03 * (-1) ** k, -0.3 - 0.1 * k, 0.018, gold, y=-0.04, n=8, outline=False)
        return
    _burst(0.04, 0.46, 0.6, (gold, red, white, core), y=0.0, n=22, seed=3)
    _burst(-0.5, 0.86, 0.3, (toon('fl_blue', '#9fc2c9'), red, white, core), y=0.02, n=14, seed=5, ring2=False)
    _burst(0.56, 0.9, 0.22, (gold, white, red, core), y=0.02, n=12, seed=7, ring2=False)
    # 솟는 조명탄 꼬리 (아래 다리 쪽에서 위로 휘며)
    pts = [(0.3, -0.62), (0.22, -0.3), (0.1, 0.0), (0.05, 0.3)]
    _strip_auto(spline_xz(pts), 0.008, 0.04, trail, -0.03)
    # 료고쿠 다리 (검은 실루엣) + 강물 빛 띠
    bridge = toon('fl_bridge', '#232833')
    top = [(-1.1 + 2.2 * i / 30, -0.42 + 0.12 * math.sin(math.pi * i / 30)) for i in range(31)]
    blob(top + [(1.1, -0.5), (-1.1, -0.5)], bridge, y=0.2, outline=False)
    for i in range(12):
        x = -1.0 + 2.0 * i / 11
        zt = -0.42 + 0.12 * math.sin(math.pi * (x + 1.1) / 2.2)
        blob([(x - 0.012, zt), (x + 0.012, zt), (x + 0.012, -0.78), (x - 0.012, -0.78)], bridge, y=0.2, outline=False)
    river = toon('fl_river', '#2c3e57', pat='stripe', pat_col='#40597a', pat_map='xz', pat_scale=(1.0, 10.0))
    blob([(-1.1, -0.66), (1.1, -0.66), (1.1, -0.96), (-1.1, -0.96)], river, y=0.25, outline=False)
    for x, w in ((0.04, 0.1), (-0.5, 0.06)):
        strip([(x - w, -0.74), (x + w, -0.74)], [0.012, 0.012], gold, 0.15)


def spline_xz(pts):
    P = spline([(x, 0, z) for x, z in pts], 6)
    return [(p.x, p.z) for p in P]


def _strip_auto(pts, w0, w1, mat, y):
    n = len(pts)
    strip(pts, [w0 + (w1 - w0) * i / (n - 1) for i in range(n)], mat, y)


# ----------------------------------------------------------------- 화염륜: 와뉴도 (불타는 소달구지 바퀴 + 가운데 성난 얼굴)
def _wheel(mats, board=False):
    wood, wood2, iron, skin, fo, fi = mats
    sm = U.sumi()
    rnd = random.Random(163)
    # 뒤로 끌리는 불 (굴러가는 반대쪽: 왼쪽)
    for k in range(7):
        a = 100 + k * 26
        x, z = math.cos(math.radians(a)) * 0.6, math.sin(math.radians(a)) * 0.6
        flame(x, z, 0.36 + 0.08 * (k % 2), (fo, fi), y=0.05, ang=a + 40)
    for k in range(4):
        a = -40 + k * 30
        x, z = math.cos(math.radians(a)) * 0.62, math.sin(math.radians(a)) * 0.62
        flame(x, z, 0.2, (fo, fi), y=0.05, ang=a + 60)
    # 바퀴 살 (12) + 테 (굵은 검은 나무 + 쇠 징)
    for k in range(12):
        a = math.radians(k * 30 + 8)
        stroke([(math.cos(a) * 0.2, math.sin(a) * 0.2), (math.cos(a) * 0.56, math.sin(a) * 0.56)], 0.05, 0.04, wood,
               y=0.0)
    _ring(0, 0, 0.6, 0.12, wood2, -0.01, n=48)
    ink_outline([(math.cos(2 * math.pi * i / 48) * 0.66, math.sin(2 * math.pi * i / 48) * 0.66) for i in range(48)],
                -0.03, w=INK_W * 0.9, corner=80)
    ink_outline([(math.cos(2 * math.pi * i / 48) * 0.54, math.sin(2 * math.pi * i / 48) * 0.54) for i in range(48)],
                -0.03, w=INK_W * 0.7, corner=80)
    for k in range(12):
        a = math.radians(k * 30 + 23)
        disc(math.cos(a) * 0.6, math.sin(a) * 0.6, 0.022, iron, y=-0.04, n=8, outline=False)
    # 가운데 얼굴 (와뉴도: 민머리 성난 사내 머리): 바퀴통 대신, 테 안을 거의 채움
    head = closed([(0.0, 0.36), (0.2, 0.3), (0.3, 0.12), (0.28, -0.1), (0.18, -0.28), (0.0, -0.34), (-0.18, -0.28),
                   (-0.28, -0.1), (-0.3, 0.12), (-0.2, 0.3)], 4)
    blob(head, skin, y=-0.05)
    red = toon('wh_red', '#b8402e')
    for z in (0.24, 0.2):
        stroke([(-0.12, z), (0.0, z + 0.015), (0.12, z)], 0.008, 0.004, sm, y=-0.07)
    for sx in (-1, 1):
        # 짙은 눈썹 (안쪽이 내려앉은 굵은 붓)
        blob([(sx * 0.02, 0.08), (sx * 0.2, 0.17), (sx * 0.26, 0.12), (sx * 0.06, 0.04)], sm, y=-0.07, outline=False)
        # 부릅뜬 눈 (흰자 + 작은 눈동자, 붉은 눈가)
        blob([(sx * 0.06, 0.02), (sx * 0.12, 0.07), (sx * 0.21, 0.06), (sx * 0.22, 0.02), (sx * 0.14, -0.01)],
             toon('wh_eye', '#f2e8c8'), y=-0.075, ink=INK_W * 0.6)
        disc(sx * 0.12, 0.03, 0.022, sm, y=-0.08, n=8, outline=False)
        stroke([(sx * 0.05, -0.02), (sx * 0.14, -0.04), (sx * 0.22, 0.0)], 0.01, 0.004, red, y=-0.07)
        # 콧방울 · 팔자 주름
        stroke([(sx * 0.03, -0.02), (sx * 0.06, -0.08), (sx * 0.03, -0.1)], 0.014, 0.006, sm, y=-0.07)
        stroke([(sx * 0.09, -0.08), (sx * 0.16, -0.16), (sx * 0.15, -0.24)], 0.012, 0.004, sm, y=-0.07)
    # 벌린 입 (이를 악문 위아래 이)
    blob([(-0.12, -0.14), (0.0, -0.12), (0.12, -0.14), (0.1, -0.24), (0.0, -0.26), (-0.1, -0.24)],
         toon('wh_mouth', '#5e1f1a'), y=-0.07, ink=INK_W * 0.8)
    blob([(-0.11, -0.145), (0.11, -0.145), (0.1, -0.175), (-0.1, -0.175)], toon('wh_teeth', '#efe7d4'), y=-0.08,
         outline=False)
    blob([(-0.08, -0.22), (0.08, -0.22), (0.07, -0.245), (-0.07, -0.245)], toon('wh_teeth', '#efe7d4'), y=-0.08,
         outline=False)
    # 수염 그루터기 (턱 둘레 먹 점)
    for i in range(10):
        a = math.radians(205 + i * 13)
        disc(math.cos(a) * 0.24, -0.04 + math.sin(a) * 0.26, 0.008, sm, y=-0.075, n=6, outline=False)
    if not board:
        for _ in range(8):
            a = math.radians(rnd.uniform(110, 250)); d = rnd.uniform(0.95, 1.2)
            disc(math.cos(a) * d, math.sin(a) * d * 0.8, rnd.uniform(0.014, 0.026), fi, y=-0.1, n=10, ink=INK_W * 0.4)


def arm_sp_firewheel():
    _ink(0.016)
    b = _board()
    _card('輪入道', [('#1f2433', 0.0, 0.8, 0.96, 0.2)], aspect=1.0, seed=163, pos='tr', sign='bl',
          halo=('#efb56a', 0.9))
    mats = (toon('wh_wood', '#6a4a30'), toon('wh_wood2', '#3a2a22', pat='grain', pat_col='#241a15', pat_map='uv',
                                                   pat_scale=(20, 1), pat_amt=0.5),
            toon('wh_iron', '#9aa0a8'), toon('wh_skin', '#d29a74', boka=('z', -0.1, -0.24, '#a8704e', 0.6)),
            toon('wh_fo', U.SHU, boka=('z', 0.2, 1.0, '#d8463a', 0.5)), toon('wh_fi', U.KIHADA))
    _wheel(mats, board=b)
    if b:
        return
    road = toon('wh_road', '#4a4540', boka=('z', -0.75, -0.95, '#2e2a27', 0.6))
    blob([(-1.1, -0.95), (1.1, -0.95), (1.1, -0.68), (-1.1, -0.66)], road, y=0.3)
    smoke = toon('wh_smoke', '#5d5a58', boka=('z', 0.6, 1.0, '#3a3838', 0.7))
    kumo([(-0.9, 0.7, 0.14), (-0.7, 0.78, 0.18), (-0.48, 0.74, 0.12)], smoke, y=0.35)


# ----------------------------------------------------------------- 소용돌이: 히로시게 나루토 (쪽빛 소용돌이 + 흰 물보라)
def _whirl(mats, ox=0.0, oz=0.0, s=1.0, y=0.0, sq=0.48, arms=3, board=False):
    c1, c2, c3, c4, foam = mats
    T = lambda pts: _tf(pts, ox, oz, s)
    for k, (col, f) in enumerate(((c1, 1.0), (c2, 0.78), (c3, 0.56), (c4, 0.3))):
        blob(T(_ell(0.0, -0.04 * k, 1.0 * f, sq * f, n=40)), col, y=y - 0.01 * k, outline=(k == 0))
    # 흰 물보라 나선 (바깥에서 안으로, 끝이 가늘게)
    for j in range(arms):
        ph = 2 * math.pi * j / arms
        pts, ws = [], []
        for i in range(44):
            t = i / 43
            a = ph + t * 2.6 * math.pi
            r = 1.0 - 0.88 * t
            pts.append((math.cos(a) * r * 0.98, -0.16 * t + math.sin(a) * r * sq * 0.98))
            ws.append(0.05 * (1 - t) ** 0.8 + 0.004)
        strip(T(pts), [w * s for w in ws], foam, y - 0.06)
    # 가장자리 손톱 물보라
    for i in range(9 if not board else 7):
        a = 2 * math.pi * i / (9 if not board else 7) + 0.3
        x, z = math.cos(a) * 1.0, math.sin(a) * sq
        bx, bz = T([(x, z)])[0]
        curl(bx, bz, math.degrees(a) + 100, 0.2 * s, 0.07 * s, foam, y=y - 0.07, curl=-1.4, bend=0.4, n=10,
             ink=INK_W * 0.45)


def arm_f_whirlpool():
    _ink(0.015)
    b = _board()
    _card('鳴門', [('#3a5675', 0.0, 0.25, 0.9, 0.0)], aspect=1.25, seed=167, pos='tl', sign='br',
          halo=('#c7d9de', 0.85))
    mats = (toon('wp_c1', U.SORA), toon('wp_c2', U.BERO), toon('wp_c3', U.AI), toon('wp_c4', '#1a2638'),
            toon('wp_foam', '#ece4d0'))
    if b:
        _whirl(mats, 0.0, 0.0, 1.0, board=True, sq=0.56)
        return
    sea = toon('wp_sea', U.BERO, pat='stripe', pat_col='#5d7a94', pat_map='xz', pat_scale=(1.0, 8.0))
    blob([(-1.2, -0.95), (1.2, -0.95), (1.2, 0.5), (-1.2, 0.5)], sea, y=0.4, outline=False)
    _whirl(mats, 0.1, -0.2, 0.82, y=0.0)
    _whirl(mats, -0.72, 0.32, 0.36, y=0.02, arms=2)
    # 바위 + 소나무 (오른쪽 위)
    rock = toon('wp_rock', '#6d6a64', boka=('z', 0.2, 0.0, '#3d3d40', 0.8))
    blob([(0.6, 0.3), (0.72, 0.5), (0.9, 0.56), (1.08, 0.5), (1.2, 0.34), (1.2, 0.24), (0.62, 0.24)], rock, y=0.1)
    pine = toon('wp_pine', '#3f5a48')
    stroke([(0.9, 0.5), (0.86, 0.66), (0.76, 0.76)], 0.03, 0.016, U.sumi(), y=0.05)
    for x, z in ((0.76, 0.78), (0.9, 0.72), (0.66, 0.74)):
        disc(x, z, 0.06, pine, y=0.0, n=12, sx=1.6, ink=INK_W * 0.5)


# ----------------------------------------------------------------- 유령: 에도 유령화 (흰 수의 · 늘어진 손 · 긴 머리 · 발 없음 + 혼불)
def _yurei(mats, board=False):
    robe, robe2, hair, skin, band, fire_o, fire_i = mats
    sm = U.sumi()
    # 혼불 둘 (앞, 푸른 불): 판 컷은 하나
    for (x, z, s_) in (((0.56, 0.3, 0.26),) if board else ((0.62, 0.36, 0.24), (-0.66, -0.06, 0.18))):
        flame(x, z - s_ * 0.5, s_, (fire_o, fire_i), y=-0.12, ang=96)
    # 수의 (어깨에서 아래로 가늘어지는 꼬리: 발 없음)
    body = closed([(-0.22, 0.42), (0.22, 0.44), (0.32, 0.2), (0.28, -0.2), (0.16, -0.6), (0.02, -0.9),
                   (-0.12, -0.98), (-0.08, -0.7), (-0.2, -0.3), (-0.3, 0.1)], 6)
    blob(body, robe, y=0.0)
    # 왼쪽 여밈 (흰 옷 깃) + 주름 먹선
    stroke([(-0.08, 0.42), (0.04, 0.2), (0.08, -0.1)], 0.022, 0.01, sm, y=-0.02)
    for pts in (((0.18, 0.1), (0.14, -0.3), (0.06, -0.7)), ((-0.18, 0.0), (-0.12, -0.36), (-0.06, -0.66))):
        stroke(list(pts), 0.014, 0.003, toon('yu_fold', '#9aa7aa'), y=-0.02)
    # 소매 (앞으로 늘어져 흔들림) + 축 처진 손 (우라메시야)
    for sx in (-1, 1):
        blob(closed([(sx * 0.12, 0.36), (sx * 0.34, 0.3), (sx * 0.4, 0.06), (sx * 0.3, -0.12), (sx * 0.16, 0.0)], 4),
             robe2, y=-0.03)
    for sx in (-1, 1):
        limb([(sx * 0.24, 0.06), (sx * 0.12, 0.02), (sx * 0.08, -0.06)], [0.05, 0.04, 0.03], skin, y=-0.05,
             ink=INK_W * 0.5)
        for k in range(3):
            stroke([(sx * (0.08 - 0.015 * k), -0.06), (sx * (0.06 - 0.012 * k), -0.16)], 0.014, 0.006, skin, y=-0.055)
    # 머리: 갸름한 창백한 얼굴 (고개 숙임) + 흰 세모 이마 띠
    blob(closed([(-0.1, 0.5), (0.1, 0.5), (0.11, 0.66), (0.0, 0.78), (-0.11, 0.66)], 4), skin, y=-0.04)
    blob([(-0.07, 0.72), (0.07, 0.72), (0.0, 0.8)], band, y=-0.06, ink=INK_W * 0.5, corner=40)
    for sx in (-1, 1):
        stroke([(sx * 0.07, 0.62), (sx * 0.03, 0.605)], 0.01, 0.004, sm, y=-0.06)
    stroke([(-0.025, 0.535), (0.025, 0.535)], 0.008, 0.008, toon('yu_lip', '#8a6a7a'), y=-0.06)
    # 긴 머리: 정수리에서 어깨 · 가슴 앞까지 흐트러져 늘어짐 (먹 굵은 다발)
    hb = closed([(-0.16, 0.6), (-0.12, 0.82), (0.0, 0.88), (0.12, 0.82), (0.16, 0.6), (0.12, 0.66), (0.0, 0.78),
                 (-0.12, 0.66)], 3)
    blob(hb, hair, y=-0.07)
    rnd = random.Random(179)
    for sx in (-1, 1):
        for k in range(4):
            x0 = sx * (0.08 + 0.03 * k)
            L = 0.5 + 0.18 * k + rnd.uniform(-0.05, 0.05)
            pts = [(x0, 0.74), (x0 + sx * 0.06, 0.5), (x0 + sx * (0.02 + rnd.uniform(-0.03, 0.03)), 0.74 - L * 0.7),
                   (x0 + sx * rnd.uniform(-0.04, 0.06), 0.74 - L)]
            stroke(pts, 0.05 - 0.006 * k, 0.004, hair, y=-0.075 - 0.002 * k)


def arm_sl_ghost():
    _ink(0.015)
    b = _board()
    _card('幽霊', [('#2a2f3b', 0.0, 0.85, 0.96, 0.2)], aspect=0.7, seed=179, pos='tr', sign='bl',
          halo=('#c9d6d6', 0.85))
    mats = (toon('yu_robe', '#e9e6dc', boka=('z', -0.3, -0.95, '#8fa3aa', 0.85)), toon('yu_robe2', '#d6d8d2',
                                                                                    boka=('z', 0.0, -0.15, '#a9b6b8', 0.6)),
            U.sumi('yu_hair'), toon('yu_skin', '#e4ddd0', boka=('z', 0.55, 0.5, '#c7c6bb', 0.5)),
            toon('yu_band', '#f6f3ea'), toon('yu_fo', '#6fa3a8', boka=('z', 0.0, 0.4, '#9fc8c4', 0.6)),
            toon('yu_fi', '#d6ece6'))
    if not b:
        # 버드나무 가지 (위에서 늘어짐)
        willow = toon('yu_willow', U.KUSA)
        rnd = random.Random(181)
        for i in range(9):
            x = -0.62 + 0.14 * i + rnd.uniform(-0.03, 0.03)
            L = rnd.uniform(0.5, 1.1)
            stroke([(x, 1.2), (x + 0.04, 1.2 - L * 0.5), (x - 0.02, 1.2 - L)], 0.012, 0.004, willow, y=0.3)
            for k in range(5):
                zz = 1.15 - L * (k + 1) / 6
                blob(_tf(closed([(0, 0), (0.05, 0.012), (0.1, 0.0), (0.05, -0.012)], 2), x + 0.01, zz, 1,
                         -70 + rnd.uniform(-20, 20)), willow, y=0.28, outline=False)
    _yurei(mats, board=b)
    if b:
        return
    mist = toon('yu_mist', '#c9d0cc')
    for z in (-0.86, -0.96):
        strip([(-0.9 + 1.8 * i / 30, z + 0.02 * math.sin(i * 0.7)) for i in range(31)], [0.03] * 31, mist, 0.2)


WEAPONS.update({
    'arm_g_dmr': (arm_g_dmr, (0, 0), NAVY),
    'arm_g_harpoon': (arm_g_harpoon, (0, 0), NAVY),
    'arm_g_flare': (arm_g_flare, (0, 0), NAVY),
    'arm_su_crab': (arm_su_crab, (0, 0), NAVY),
    'arm_tr_lego': (arm_tr_lego, (0, 0), NAVY),
    'arm_s_drum': (arm_s_drum, (0, 0), NAVY),
    'arm_sp_firewheel': (arm_sp_firewheel, (0, 0), NAVY),
    'arm_f_whirlpool': (arm_f_whirlpool, (0, 0), NAVY),
    'arm_r_mirror': (arm_r_mirror, (0, 0), NAVY),
    'arm_sl_ghost': (arm_sl_ghost, (0, 0), NAVY),
})


# ===================================================================== 12-05 다시 배정 (옮겨 온 무기 둘)
# ----------------------------------------------------------------- 쌍날 원반: 둥근 원반 수리검 (히라 슈리켄) 한 쌍, 검게 그을린 쇠 + 바람개비 날
def _hira(cx, cz, R, mats, y, rot=0.0, K=8, board=False):
    lit, shd, body, brass, edge = mats
    sm = U.sumi()
    blk = U.sumi('hy_black')
    rin = 0.44 * R
    # 날: 바람개비처럼 한쪽으로 휜 이빨 (밝은 면 · 어두운 면 두 쪽)
    for k in range(K):
        a = rot + 360.0 * k / K
        b0 = _tf([(rin, 0)], cx, cz, 1, a - 180.0 / K)[0]
        b1 = _tf([(rin, 0)], cx, cz, 1, a + 180.0 / K)[0]
        bm = _tf([(rin * 0.98, 0)], cx, cz, 1, a)[0]
        tip = _tf([(R, 0)], cx, cz, 1, a + 0.8 * 180.0 / K)[0]
        blob([b0, tip, bm], lit, y=y, ink=INK_W * 0.8, corner=40)
        blob([bm, tip, b1], shd, y=y, ink=INK_W * 0.8, corner=40)
    # 몸 (원판) + 판 칼 자국 홈 고리 + 놋쇠 테 + 구멍
    disc(cx, cz, rin * 1.02, body, y=y - 0.01, n=40, ink=INK_W * 0.9)
    ring = [(cx + math.cos(2 * math.pi * i / 40) * rin * 0.74, cz + math.sin(2 * math.pi * i / 40) * rin * 0.74)
            for i in range(41)]
    stroke(ring, 0.012 * R, 0.012 * R, sm, y=y - 0.02, per=2)
    disc(cx, cz, rin * 0.4, brass, y=y - 0.03, n=32, ink=INK_W * 0.8)
    disc(cx, cz, rin * 0.17, blk, y=y - 0.04, n=20, outline=False)
    if not board:
        # 날 끝 빛 (가는 흰 줄, 몇 이빨만)
        for k in range(0, K, 2):
            a = rot + 360.0 * k / K
            p0 = _tf([(rin * 1.05, 0)], cx, cz, 1, a)[0]
            p1 = _tf([(R * 0.85, 0)], cx, cz, 1, a + 0.6 * 180.0 / K)[0]
            stroke([p0, p1], 0.012 * R, 0.004 * R, edge, y=y - 0.02)
        # 쇠 무늬 (두드린 자국 점)
        rnd = random.Random(int(cx * 100) + 7)
        for _ in range(7):
            aa = rnd.uniform(0, 2 * math.pi); dd = rnd.uniform(0.5, 0.9) * rin
            disc(cx + math.cos(aa) * dd, cz + math.sin(aa) * dd, 0.012 * R, sm, y=y - 0.02, n=6, outline=False)


def arm_sp_yoyo():
    _ink(0.016)
    b = _board()
    _card('平手裏剣', [('#223049', 0.0, 1.0, 0.85, 0.55), ('#3f6585', 0.6, 1.0, 0.0, 0.5)], aspect=1.0, seed=211,
          pos='tr', sign='bl', halo=('#c9d3d6', 0.85), ground_pat=('seigaiha', '#7f98aa', 0.1, 0.32))
    mats = (toon('hy_lit', '#8e96a0', boka=('x', 0.3, 0.95, '#b9bdb8', 0.6)), toon('hy_shd', '#2c3240'),
            toon('hy_body', '#454c5a', boka=('z', 0.6, -0.6, '#2a2f3a', 0.7)),
            toon('hy_brass', U.KIHADA, boka=('z', 0.1, -0.2, U.OCHRE, 0.8)), toon('hy_edge', '#eeeadb'))
    b0 = {o.name for o in bpy.context.scene.objects}
    # 둘: 앞 큰 원반 (왼쪽 위) · 뒤 작은 원반 (오른쪽 아래), 서로 반대로 돎
    _hira(-0.34, 0.24, 0.78, mats, 0.0, rot=8, board=b)
    _hira(0.52, -0.36, 0.6, mats, 0.2, rot=-14, board=b)
    if not b:
        # 도는 결: 원반마다 날 끝을 따르는 판 칼 자국 호 둘
        arc = toon('hy_arc', U.GOFUN)
        for (cx, cz, R, a0s) in ((-0.34, 0.24, 0.78, (100, 280)), (0.52, -0.36, 0.6, (20, 200))):
            for a0 in a0s:
                pts = [(cx + math.cos(math.radians(a0 + 55 * i / 14)) * R * 1.16,
                        cz + math.sin(math.radians(a0 + 55 * i / 14)) * R * 1.16) for i in range(15)]
                ws = [0.03 * (1 - i / 14) ** 0.8 + 0.002 for i in range(15)]
                strip(pts, ws, arc, -0.05)
    _xform(b0, rx=0.0, ry=-10, s=1.0)
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in b0:
            for v in ob.data.vertices:
                v.co.z *= 0.9


# ----------------------------------------------------------------- 쌍 수류탄: 호로쿠비야 둘 (흙 단지 + 새끼줄 망 + 타는 심지), 내리꽂힘
def _place(before, loc=(0, 0, 0), ry=0.0, s=1.0):
    M = (Matrix.Translation(V(loc)) @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Diagonal(V((s, s, s, 1))))
    for ob in bpy.context.scene.objects:
        if ob.type == 'MESH' and ob.name not in before:
            ob.data.transform(M)
    return M


def _horoku(loc, s, ry, mats, board=False, fuse_dir=(-0.3, 0.3)):
    clay, wood, rope, fuse = mats
    b0 = {o.name for o in bpy.context.scene.objects}
    R = 0.42
    secs = []
    for i in range(17):
        a = -math.pi / 2 + math.pi * i / 16
        r = math.cos(a) * R * (1.0 - 0.1 * max(0, math.sin(a)))
        secs.append(((0, 0, math.sin(a) * R * 0.9), max(r, 0.004), max(r, 0.004)))
    loft(secs, clay, n=32, axis='Z', smooth=True, name='pot')
    zt = R * 0.9
    cyl(0.13, 0.07, (0, 0, zt), mat=clay, n=24)
    cyl(0.15, 0.03, (0, 0, zt + 0.045), mat=clay, n=24)
    cyl(0.09, 0.12, (0, 0, zt + 0.11), mat=wood, n=16, r2=0.08)

    def sph(lon, lat, rr=R + 0.018):
        return (math.sin(lon) * math.cos(lat) * rr, -math.cos(lon) * math.cos(lat) * rr, math.sin(lat) * rr * 0.9)
    step = 30 if not board else 45
    for sg in (1, -1):
        for l0 in range(-150, 151, step):
            pts = [sph(math.radians(l0 + sg * l), math.radians(l)) for l in range(-66, 67, 4)]
            pts = [p for p in pts if p[1] < 0.08]
            if len(pts) > 3:
                tube(pts, 0.016 if not board else 0.022, rope, n=8, name='net')
    for lat in (-66, 64):
        tube([sph(math.radians(lo), math.radians(lat)) for lo in range(-180, 181, 10)], 0.022, rope, n=8, name='ring')
    # 심지 (뒤 위로 끌림)
    fz = zt + 0.17
    dx, dz = fuse_dir
    path = spline([(0.0, -0.02, fz), (dx * 0.3, -0.03, fz + 0.1), (dx * 0.7, -0.03, fz + dz * 0.5),
                   (dx, -0.03, fz + dz)], 8)
    tube(path, lambda t: 0.024 * (1 - t) + 0.016, fuse, n=8, name='fuse')
    M = _place(b0, loc, ry, s)
    e = M @ V((path[-1].x, path[-1].y, path[-1].z))
    return e


def arm_th_volley():
    _ink(0.015)
    b = _board()
    _card('焙烙二連', [('#2b2a3a', 0.0, 1.0, 0.8, 0.3), ('#b5523a', 0.55, 1.0, 0.0, 0.7)], aspect=1.0, seed=223,
          pos='tl', sign='br', halo=('#e7c78a', 0.85), ground_pat=('asanoha', '#9a8a78', 0.11, 0.3))
    clay = toon('hv_clay', '#a2704a', boka=('z', 0.0, 0.36, '#4a3328', 0.92), edge=0.6, edge_col='#5e3b28')
    clay2 = toon('hv_clay2', '#9a6844', boka=('z', 0.0, 0.36, '#46301f', 0.92), edge=0.6, edge_col='#583625')
    wood = toon('hv_plug', '#b88a52', pat='grain', pat_col='#8a6236', pat_map='xz', pat_scale=(4, 8))
    rope = toon('hv_rope', '#cdb172', pat='rope', pat_col='#8f7440', pat_map='uv', pat_scale=(16, 1))
    fuse = toon('hv_fuse', '#7d5d3c', pat='rope', pat_col='#4f3a26', pat_map='uv', pat_scale=(30, 1))
    fo = toon('hv_fo', U.SHU, boka=('z', 0.75, 1.25, U.TAN, 0.8))
    fi = toon('hv_fi', U.KIHADA)
    spark = toon('hv_spark', U.TAN)
    # 둘: 오른쪽 아래로 내리꽂힘 (앞 큰 것 · 뒤 위 작은 것), 심지 불은 왼쪽 위로 끌림
    pots = ((-0.3, 0.0, -0.32, 1.0, -28, clay), (0.55, 0.25, 0.42, 0.8, -24, clay2))
    ends = []
    for (x, y, z, s, ry, cm) in pots:
        ends.append(_horoku((x, y, z), s, ry, (cm, wood, rope, fuse), board=b, fuse_dir=(-0.32, 0.26)))
    for k, e in enumerate(ends):
        flame(e.x, e.z, 0.34 if k == 0 else 0.28, (fo, fi), y=-0.6, ang=128, seed=3 + k)
    if b:
        return
    rnd = random.Random(29)
    for e in ends:
        for _ in range(7):
            a = math.radians(rnd.uniform(90, 220)); dd = rnd.uniform(0.25, 0.45)
            disc(e.x + math.cos(a) * dd, e.z + 0.08 + math.sin(a) * dd * 0.85, rnd.uniform(0.01, 0.02), spark,
                 y=-0.65, n=10, outline=rnd.random() < 0.5)
    # 내리꽂는 결: 단지 뒤 (왼쪽 위) 로 끌리는 판 칼 자국 줄
    sw = toon('hv_speed', U.GOFUN)
    for (x, z, L) in ((-0.55, 0.05, 0.7), (-0.35, -0.2, 0.8), (0.3, 0.7, 0.6), (0.45, 0.55, 0.7), (-0.05, -0.45, 0.6)):
        a = math.radians(148)
        pts = [(x + math.cos(a) * L * i / 6, z + math.sin(a) * L * i / 6) for i in range(7)]
        strip(pts, [0.018 * (1 - i / 6) + 0.003 for i in range(7)], sw, 0.5)


from mathutils import Matrix  # noqa: E402

WEAPONS.update({
    'arm_sp_yoyo': (arm_sp_yoyo, (0, 0), NAVY),
    'arm_th_volley': (arm_th_volley, (0, 0), NAVY),
})


# ===================================================================== 공격 그림 (12-07): 해일 벽 조각
def _dense(poly, step=0.03):
    """닫힌 다각형 변을 잘게 나눔 (윤곽 clip 이 끝만 빼도록)."""
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / step))
        for j in range(k):
            out.append((a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k))
    return out


def atk_tsunami():
    """해일 벽 조각 (판 컷만): 가나가와 큰 파도 마루 하나가 왼쪽으로 말리고, 아래 1/3 은 꽉 찬 쪽빛 물 띠.
    밑변 평평 · 좌우 끝 높이 같음 · 좌우 끝엔 먹선 없음 (게임이 가로로 겹쳐 이어 화면 폭 벽으로 씀).
    arm_tsunami 의 big_wave (갈퀴 거품 · 베로 · 흰 물줄 · 먹선) 를 그대로. 그리는 건 오른쪽 말림 → 끝에 뒤집음."""
    global INK_W
    INK_W = 0.014
    INK2D[0] = True
    _cfg(seed=57, line=(1.0, 1.0), halo=('#b9cdd3', 0.35), halo_r=0.5)
    rnd = random.Random(57)
    b0 = {o.name for o in bpy.context.scene.objects}
    wave = toon('aw_wave', U.BERO, boka=('z', 0.25, -0.35, U.AI, 0.5))
    deep = toon('aw_deep', U.AI, boka=('z', 0.3, -0.2, '#22344f', 0.6))
    foam = toon('aw_foam', '#ece4d0')
    line_w = toon('aw_wline', '#d9dfdc')
    sea = toon('aw_sea', U.BERO, boka=('z', -0.15, -0.5, U.AI, 0.8))
    X0, X1, ZB = -0.78, 0.78, -0.5
    side = lambda x, z: abs(x) < X1 - 0.04          # 좌우 끝 (이음매) 엔 먹선 없음

    def bands(cen, f0, f1, t0=0.0, t1=1.0):
        Lf, Rr = [], []
        for c, aa, t, wi in cen:
            if t < t0 or t > t1:
                continue
            nx, nz = -math.sin(aa), math.cos(aa)
            Lf.append((c.x + nx * wi * f1, c.y + nz * wi * f1)); Rr.append((c.x + nx * wi * f0, c.y + nz * wi * f0))
        return Lf + Rr[::-1], Lf, Rr

    # 뒤: 물 몸 (밑변 평평, 왼쪽 = 마루 등 쪽은 마루로 솟아오르고, 오른쪽 = 말린 혀 밑은 낮은 골)
    top = [(X0, -0.12), (-0.62, -0.08), (-0.5, -0.02), (-0.38, 0.06), (-0.26, 0.1), (0.0, 0.0), (0.2, -0.14),
           (0.38, -0.2), (0.56, -0.16), (X1, -0.12)]
    body = _dense([(p.x, p.z) for p in spline([(x, 0, z) for x, z in top], 4)] + [(X1, ZB), (X0, ZB)])
    blob(body, wave, y=0.06, clip=side)
    # 큰 마루 (big_wave 그대로, 크기만 줄임): 아래 끝은 물 띠에 묻힘 (먹선 빼고)
    cen = curl_line(-0.42, -0.42, 74, 1.42, 0.62, bend=0.5, curl=-1.12, n=70, pw=1.15, w_end=0.0)
    s = 0.6
    bd, _, _ = bands(cen, -0.5, 0.5)
    blob(bd, wave, y=0.0, clip=lambda x, z: z > -0.3)
    d, _, _ = bands(cen, -0.5, -0.18, 0.0, 0.97)
    blob(d, deep, y=-0.01, outline=False)
    for f, t0, t1 in ((0.36, 0.02, 0.62), (0.24, 0.05, 0.72), (0.12, 0.08, 0.8), (0.0, 0.12, 0.86),
                      (-0.12, 0.2, 0.8)):
        pts = [(c.x - math.sin(aa) * wi * f, c.y + math.cos(aa) * wi * f) for c, aa, t, wi in cen if t0 < t < t1]
        if len(pts) > 2:
            ws = [0.026 * s * math.sin(math.pi * i / (len(pts) - 1)) + 0.002 for i in range(len(pts))]
            strip(pts, ws, line_w, -0.03)
    fb, _, _ = bands(cen, 0.05, 0.5, 0.8, 0.995)
    blob(fb, foam, y=-0.04)
    for c, aa, t, wi in cen:
        if not (0.42 < t < 0.97) or rnd.random() > 0.45:
            continue
        nx, nz = -math.sin(aa), math.cos(aa)
        bx, bz = c.x + nx * wi * 0.4, c.y + nz * wi * 0.4
        fa = math.degrees(aa) + 62 + rnd.uniform(-10, 10)
        ln = 0.2 * rnd.uniform(0.8, 1.15) * (1.2 - t * 0.55)
        curl(bx, bz, fa, ln, ln * 0.42, foam, y=-0.05, curl=-1.4, bend=0.45, n=14, ink=INK_W * 0.55)
        curl(bx + nx * ln * 0.25, bz + nz * ln * 0.25, fa + 28, ln * 0.55, ln * 0.22, foam, y=-0.055,
             curl=-1.6, bend=0.4, n=10, ink=INK_W * 0.45)
    # 앞: 아래 물 띠 (꽉 찬 쪽 · 위 끝은 출렁이는 흰 거품 줄, 밑변 평평) — 마루 밑동을 덮음
    zt = -0.28
    tp = [(X0 + (X1 - X0) * i / 40, zt + 0.025 * math.sin(i * 0.9) + (0.03 if 8 < i < 22 else 0.0)) for i in range(41)]
    blob(_dense(tp + [(X1, ZB), (X0, ZB)]), sea, y=-0.07, clip=lambda x, z: side(x, z) and z > ZB + 0.01)
    for k in range(3):
        z = zt - 0.06 - k * 0.055
        pts = [(X0 + 0.02 + (X1 - X0 - 0.04) * i / 40, z + 0.012 * math.sin(i * 0.8 + k)) for i in range(41)]
        strip(pts, [0.012 - 0.002 * k] * 41, line_w, -0.1)
    # 흰 거품 알 몇 (마루 위 · 말린 혀 앞)
    for _ in range(14):
        x = rnd.uniform(0.0, 0.7); z = rnd.uniform(0.1, 0.55)
        disc(x, z, rnd.uniform(0.012, 0.022), foam, y=-0.3, n=8, ink=0.004)
    _mirror_x(b0)


WEAPONS.update({
    'atk_tsunami': (atk_tsunami, (0, 0), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷만 (색판 + 먹판, 둘레는 그 빛깔 보카시 조금). 판에서 아주 작게 쓰므로 덩어리 하나 · 굵은 먹선.
def _fx_cfg(seed, halo, hs):
    _cfg(seed=seed, line=(1.15, 1.15), halo=(halo, hs), halo_r=0.5)


def fx_shot_ukiyo():
    """탄: 오른쪽은 호분 흰 불알 머리 (먹 테), 뒤로는 주홍 불혀 셋이 말리며 끌림 (안쪽 황벽)."""
    _ink(0.018)
    _fx_cfg(301, '#efc27a', 0.4)
    fo = toon('ufs_fo', U.SHU, boka=('x', -0.1, -0.8, U.BENI, 0.6))
    fi = toon('ufs_fi', U.KIHADA, boka=('x', 0.0, -0.5, U.TAN, 0.5))
    head = toon('ufs_head', U.GOFUN, boka=('x', 0.3, 0.0, U.KIHADA, 0.6))
    curl(0.12, 0.05, 176, 0.72, 0.13, fo, y=0.01, bend=0.04, curl=-0.3, n=18, ink=INK_W * 0.7)
    curl(0.12, -0.05, 184, 0.66, 0.12, fo, y=0.012, bend=0.04, curl=0.3, n=18, ink=INK_W * 0.7)
    curl(0.16, 0.0, 180, 1.05, 0.26, fo, y=0.0, bend=0.03, curl=-0.22, n=22, ink=INK_W * 0.85)
    curl(0.16, 0.0, 180, 0.66, 0.13, fi, y=-0.01, bend=0.03, curl=-0.22, n=16, outline=False)
    nose = closed([(0.48, 0.0), (0.36, 0.1), (0.14, 0.13), (0.02, 0.05), (0.02, -0.05), (0.14, -0.13), (0.36, -0.1)], 4)
    blob(nose, head, y=-0.03, ink=INK_W * 0.9, corner=80)


def fx_beam_ukiyo():
    """광선 토막: 판화식 띠 겹 (주홍 바깥 · 단 · 황벽 · 호분 심), 위아래만 출렁이는 먹선, 좌우 끝은 잘린 그대로."""
    _ink(0.018)
    _fx_cfg(311, '#efc27a', 0.3)
    X = 1.0
    side = lambda x, z: abs(x) < X - 0.03

    def band(h, wob, ph, mat, y, outline=True):
        top = [(-X + 2 * X * i / 40, h + wob * math.sin(i * 0.55 + ph)) for i in range(41)]
        bot = [(X - 2 * X * i / 40, -h - wob * math.sin(i * 0.55 + ph + 1.3)) for i in range(41)]
        blob(_dense(top + bot), mat, y=y, outline=outline, clip=side, corner=85)
    band(0.2, 0.012, 0.0, toon('ufb_o', U.SHU, boka=('z', -0.05, -0.2, U.BENI, 0.5)), 0.0)
    band(0.135, 0.008, 1.0, toon('ufb_m', U.TAN), -0.01, outline=False)
    band(0.08, 0.005, 2.0, toon('ufb_k', U.KIHADA), -0.02, outline=False)
    strip([(-X + 2 * X * i / 20, 0.0) for i in range(21)], [0.06] * 21, toon('ufb_c', U.GOFUN), -0.03)
    # 띠 사이 가는 먹 결 (판목 선 두 줄, 좌우 끝 앞에서 끊음)
    for z, ph in ((0.135, 1.0), (-0.135, 2.3)):
        pts = [(-X + 0.05 + (2 * X - 0.1) * i / 30, z + 0.008 * math.sin(i * 0.73 + ph)) for i in range(31)]
        strip(pts, [INK_W * 0.45] * 31, U.sumi(), -0.04)


def fx_boom_ukiyo():
    """폭발: 판화 불꽃 혀 아홉이 둥글게 터져 나가고 (주홍 · 안 황벽), 가운데 호분 흰 심, 둘레에 쥐색 서운 연기 셋."""
    _ink(0.017)
    _fx_cfg(321, '#efb56a', 0.45)
    fo = toon('ufo_fo', U.SHU)
    fi = toon('ufo_fi', U.KIHADA)
    under = toon('ufo_u', U.BENI)
    core = toon('ufo_c', U.KIHADA, boka=('z', -0.2, 0.2, '#f4e6b0', 0.6))
    white = toon('ufo_w', U.GOFUN)
    smoke = toon('ufo_s', U.USUZUMI, boka=('z', 0.1, -0.25, U.NEZUMI, 0.7))
    rnd = random.Random(322)
    for a, r, s in ((215, 0.5, 0.17), (330, 0.52, 0.15), (95, 0.54, 0.13)):
        x, z = math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r
        kumo([(x - s * 0.6, z, s * 0.8), (x + s * 0.5, z - s * 0.1, s * 0.7), (x, z + s * 0.4, s * 0.75)], smoke,
             y=0.1, ink=INK_W * 0.7, flat=0.8)
    disc(0, 0, 0.36, under, y=0.06, n=32, outline=False)
    for i in range(9):
        a = 90 + i * 40 + rnd.uniform(-6, 6)
        r0 = 0.14
        flame(math.cos(math.radians(a)) * r0, math.sin(math.radians(a)) * r0, 0.33 + 0.05 * (i % 2), (fo, fi),
              y=0.02 - 0.002 * i, ang=a)
    disc(0, 0, 0.25, core, y=-0.04, n=28, ink=INK_W * 0.9)
    disc(-0.03, 0.03, 0.13, white, y=-0.06, n=20, outline=False)


def fx_smoke_ukiyo():
    """연기 덩이: 판화 서운 (둥근 덩이 윗선 + 덩이마다 먹 소용돌이), 옅은 먹 → 쥐색 보카시."""
    _ink(0.018)
    _fx_cfg(331, '#c9c3b5', 0.35)
    m = toon('ufm_s', U.USUZUMI, boka=('z', 0.2, -0.35, U.NEZUMI, 0.8))
    kumo([(-0.3, -0.06, 0.26), (0.26, -0.1, 0.26), (0.0, 0.16, 0.32), (-0.06, -0.24, 0.22)], m, y=0.0,
         ink=INK_W, flat=0.9)


def fx_ring_ukiyo():
    """충격파 고리: 호분 흰 띠 고리에 안쪽 옅은 쪽 띠, 안팎으로 칼로 판 먹선. 가운데는 빈다."""
    _ink(0.02)
    _fx_cfg(341, '#d6dbd2', 0.25)
    R, w = 0.5, 0.07
    _ring(0, 0, R, w, toon('ufr_b', U.GOFUN), 0.0, n=64)
    _ring(0, 0, R - w * 0.28, w * 0.3, toon('ufr_s', U.SORA), -0.01, n=64)
    for rr, ww in ((R + w / 2, INK_W), (R - w / 2, INK_W * 0.8)):
        ink_outline([(math.cos(2 * math.pi * i / 72) * rr, math.sin(2 * math.pi * i / 72) * rr) for i in range(72)],
                    -0.03, w=ww, corner=80)


WEAPONS.update({
    'fx_shot_ukiyo': (fx_shot_ukiyo, (0, 0), NAVY),
    'fx_beam_ukiyo': (fx_beam_ukiyo, (0, 0), NAVY),
    'fx_boom_ukiyo': (fx_boom_ukiyo, (0, 0), NAVY),
    'fx_smoke_ukiyo': (fx_smoke_ukiyo, (0, 0), NAVY),
    'fx_ring_ukiyo': (fx_ring_ukiyo, (0, 0), NAVY),
})
