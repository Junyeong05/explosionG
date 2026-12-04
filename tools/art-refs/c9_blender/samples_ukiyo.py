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
