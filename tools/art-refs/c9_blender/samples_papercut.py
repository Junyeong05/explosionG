"""c12 papercut 샘플: 소이 상자 (폭죽 묶음) · 부유 기뢰 (궁등) · 역병 쥐떼 (십이지 쥐) · 들소 떼 (십이지 소).

좌표: X = 앞(오른쪽), Z = 위. 모든 것은 XZ 평면의 납작한 면/띠, 카메라는 정옆.
그리는 순서 = 앞뒤 (나중에 부른 것이 앞). 종이는 RED (+ 금종이 GOLD 조금),
오린 구멍은 HOLE 키 색으로 종이 위에 얹는다 (후처리가 구멍으로 바꿈).
무늬 말: teeth (锯齿 톱니 털) · moons (月牙 초승달) · swirl (云纹 소용돌이) · rosette (团花) · cloud (如意云).
점 목록의 (x, z, 1) 은 꺾인 점.
"""
import math, os
import bmesh
from rig import _link, NAVY
from style_papercut import flat, RED, GOLD, HOLE

BOARD = os.environ.get('C11_CUT') == 'board'   # 판 컷: 잔 무늬 덜고 구멍은 크게

_ord = [0]
_tf = [(0.0, 0.0, 1.0, 0.0, 1.0)]   # (dx, dz, s, ang, sx)


def _y():
    _ord[0] += 1
    return -0.002 * _ord[0]


def reset():
    _ord[0] = 0
    _tf[:] = [(0.0, 0.0, 1.0, 0.0, 1.0)]


def _T(x, z):
    dx, dz, s, a, sx = _tf[-1]
    x *= sx
    ca, sa = math.cos(a), math.sin(a)
    return (dx + s * (x * ca - z * sa), dz + s * (x * sa + z * ca))


def _S():
    return _tf[-1][2]


class xf:
    """with xf(dx, dz, s, deg, mirror): 안의 그림을 옮기고 · 키우고 · 돌리고 · 뒤집음."""
    def __init__(self, dx=0.0, dz=0.0, s=1.0, deg=0.0, mirror=False):
        self.v = (dx, dz, s, math.radians(deg), -1.0 if mirror else 1.0)

    def __enter__(self):
        pdx, pdz, ps, pa, psx = _tf[-1]
        dx, dz, s, a, sx = self.v
        ox, oz = _T(dx, dz)
        _tf.append((ox, oz, ps * s, pa + a * psx, psx * sx))

    def __exit__(self, *e):
        _tf.pop()


# ------------------------------------------------------------------ 곡선 · 면 · 띠
def curve(pts, n=10, closed=False):
    """Hermite (Catmull-Rom). 반환 [(x, z, u)]."""
    P = [(p[0], p[1]) for p in pts]
    cor = [len(p) > 2 and p[2] for p in pts]
    m = len(P)

    def tan(i):
        if cor[i]:
            return (0.0, 0.0)
        if closed:
            a, b = P[(i - 1) % m], P[(i + 1) % m]
        else:
            a, b = P[max(i - 1, 0)], P[min(i + 1, m - 1)]
        return ((b[0] - a[0]) * 0.5, (b[1] - a[1]) * 0.5)

    segs = m if closed else m - 1
    out = []
    for i in range(segs):
        j = (i + 1) % m
        p0, p1, m0, m1 = P[i], P[j], tan(i), tan(j)
        for k in range(n):
            t = k / n
            h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t
            h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
            out.append((h00 * p0[0] + h10 * m0[0] + h01 * p1[0] + h11 * m1[0],
                        h00 * p0[1] + h10 * m0[1] + h01 * p1[1] + h11 * m1[1], i + t))
    if not closed:
        out.append((P[-1][0], P[-1][1], float(m - 1)))
    return out


def _wid(w, u):
    if isinstance(w, (int, float)):
        return w
    i = min(int(u), len(w) - 2)
    t = u - i
    return w[i] * (1 - t) + w[i + 1] * t


def _face(c, hx, y):
    bm = bmesh.new()
    vs, last = [], None
    for x, z in c:
        if last and abs(last[0] - x) + abs(last[1] - z) < 1e-6:
            continue
        vs.append(bm.verts.new((x, y, z))); last = (x, z)
    if len(vs) > 2 and abs(vs[0].co.x - vs[-1].co.x) + abs(vs[0].co.z - vs[-1].co.z) < 1e-6:
        bm.verts.remove(vs.pop())
    if len(vs) < 3:
        bm.free(); return None
    bm.faces.new(vs)
    return _link(bm, 'fig', flat(hx), outline=False)


def _band(c, w, hx, y, closed):
    if closed:
        c = c + [c[0]]
    bm = bmesh.new()
    L, R = [], []
    k = len(c)
    for i in range(k):
        if closed:
            a, b = c[(i - 1) % (k - 1)], c[(i + 1) % (k - 1)]
        else:
            a, b = c[max(i - 1, 0)], c[min(i + 1, k - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / d, dx / d
        hw = _wid(w, c[i][2]) / 2
        L.append(bm.verts.new((c[i][0] + nx * hw, y, c[i][1] + nz * hw)))
        R.append(bm.verts.new((c[i][0] - nx * hw, y, c[i][1] - nz * hw)))
    for i in range(k - 1):
        bm.faces.new((L[i], L[i + 1], R[i + 1], R[i]))
    return _link(bm, 'band', flat(hx), outline=False)


def _tc(pts, n, closed):
    return [(*_T(x, z), u) for x, z, u in curve(pts, n, closed)]


def fill(pts, hx=RED, n=8):
    c = _tc(pts, n, True)
    _face([(x, z) for x, z, _ in c], hx, _y())


def poly(pts, hx=RED):
    fill([(p[0], p[1], 1) for p in pts], hx, n=1)


def line(pts, w, hx=RED, n=8, closed=False):
    c = _tc(pts, n, closed)
    s = _S()
    ww = [v * s for v in w] if not isinstance(w, (int, float)) else w * s
    _band(c, ww, hx, _y(), closed)


def disc(c, r, hx=RED, n=28, sq=1.0):
    fill([(c[0] + math.cos(2 * math.pi * i / n) * r * sq, c[1] + math.sin(2 * math.pi * i / n) * r)
          for i in range(n)], hx, n=2)


def ring(c, r, wd, hx=HOLE, n=28):
    line([(c[0] + math.cos(2 * math.pi * i / n) * r, c[1] + math.sin(2 * math.pi * i / n) * r) for i in range(n)],
         wd, hx, n=2, closed=True)


# ------------------------------------------------------------------ 오림 무늬
def cut(pts, n=8):
    fill(pts, HOLE, n)


def slit(pts, w, n=8):
    """칼 선 (가는 구멍 띠). w 는 숫자 · 목록."""
    line(pts, w, HOLE, n)


def _resample(pts, k, n=10):
    """곡선을 길이로 고르게 k 점 (점 · 단위 접선)."""
    c = curve(pts, n)
    acc = [0.0]
    for i in range(1, len(c)):
        acc.append(acc[-1] + math.hypot(c[i][0] - c[i - 1][0], c[i][1] - c[i - 1][1]))
    L = acc[-1]
    out = []
    j = 0
    for q in range(k):
        s = L * (q + 0.5) / k
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        t = (s - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)
        x = c[j][0] + (c[j + 1][0] - c[j][0]) * t
        z = c[j][1] + (c[j + 1][1] - c[j][1]) * t
        dx, dz = c[j + 1][0] - c[j][0], c[j + 1][1] - c[j][1]
        d = math.hypot(dx, dz) or 1
        out.append((x, z, dx / d, dz / d))
    return out, L


def teeth(pts, k, depth, side=1, frac=0.62, hx=HOLE):
    """锯齿纹: 길을 따라 가는 세모 구멍 k 개 (밑변은 길 위, 꼭지는 side 쪽 법선으로)."""
    P, L = _resample(pts, k)
    bw = L / k * frac / 2
    for x, z, tx, tz in P:
        nx, nz = -tz * side, tx * side
        poly([(x - tx * bw, z - tz * bw), (x + tx * bw, z + tz * bw), (x + nx * depth, z + nz * depth)], hx)


def crescent(c, r, ang, w, hx=HOLE, span=180):
    """月牙: 바깥 원호 (ang 쪽으로 부풂) + 안쪽 타원호 -> 가운데 굵기 w, 양끝 뾰족."""
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    h = span / 2
    N = 9
    for i in range(N + 1):
        t = math.radians(-h + span * i / N)
        u, v = math.cos(t) * r, math.sin(t) * r
        pts.append((c[0] + u * ca - v * sa, c[1] + u * sa + v * ca) + ((1,) if i in (0, N) else ()))
    for i in range(N - 1, 0, -1):
        t = math.radians(-h + span * i / N)
        u, v = math.cos(t) * (r - w), math.sin(t) * r * 0.98
        pts.append((c[0] + u * ca - v * sa, c[1] + u * sa + v * ca))
    fill(pts, hx, n=3)


def moons(pts, k, r, w, side=1, hx=HOLE):
    """月牙 줄: 길을 따라 초승달 k 개, 부푼 쪽이 side 법선."""
    P, L = _resample(pts, k)
    for x, z, tx, tz in P:
        nx, nz = -tz * side, tx * side
        crescent((x, z), r, math.degrees(math.atan2(nz, nx)), w, hx)


def almond(c, L, H, ang=0.0, hx=HOLE):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    R = lambda x, z: (c[0] + x * ca - z * sa, c[1] + x * sa + z * ca)
    fill([(*R(-L / 2, 0), 1), R(0, H / 2), (*R(L / 2, 0), 1), R(0, -H / 2)], hx, n=6)


def swirl(c, r, turns=1.6, w=0.03, ang0=0.0, cw=False, hx=HOLE, tail=0.0):
    """云纹: 바깥에서 안으로 감기는 칼 선 (끝으로 가늘게). tail>0 이면 바깥 끝에서 곧게 뻗는 꼬리."""
    N = int(14 * turns) + 2
    sg = -1 if cw else 1
    pts, ws = [], []
    if tail:
        a = math.radians(ang0)
        pts.append((c[0] + math.cos(a) * (r + tail) , c[1] + math.sin(a) * (r + tail) - sg * tail * 0.4))
        ws.append(w * 0.5)
    for i in range(N + 1):
        t = i / N
        a = math.radians(ang0) + sg * t * turns * 2 * math.pi
        rr = r * (1 - 0.78 * t)
        pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
        ws.append(w * (1 - 0.55 * t))
    line(pts, ws, hx, n=3)


def teardrop(c, r0, r1, ang, wd, hx=HOLE):
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    P = lambda r, s: (c[0] + r * ca - s * sa, c[1] + r * sa + s * ca)
    rm = r0 + (r1 - r0) * 0.62
    fill([(*P(r0, 0), 1), P(rm, wd / 2), P(r1, wd * 0.18), P(r1 + wd * 0.12, 0), P(r1, -wd * 0.18),
          P(rm, -wd / 2)], hx, n=5)


def rosette(c, r, k=8, gold=False, simple=False):
    """团花: 가운데 구멍 고리 + 꽃잎 구멍 k + 바깥 초승달 고리 (종이는 바큇살처럼 이어짐)."""
    if gold:
        disc(c, r * 0.34, GOLD, n=20)
    if simple:
        for i in range(k):
            teardrop(c, r * 0.30, r * 0.95, 90 + i * 360 / k, r * 0.42)
        disc(c, r * 0.14, HOLE, n=14)
        return
    ring(c, r * 0.21, r * 0.07, n=20)
    disc(c, r * 0.07, HOLE, n=10)
    for i in range(k):
        teardrop(c, r * 0.36, r * 0.74, 90 + i * 360 / k, r * 0.30)
    for i in range(k):
        a = 90 + (i + 0.5) * 360 / k
        crescent((c[0] + math.cos(math.radians(a)) * r * 0.80, c[1] + math.sin(math.radians(a)) * r * 0.80),
                 r * 0.17, a, r * 0.07)


def cloud(c, s, flip=False, holes=True):
    """如意云 한 덩이 (종이): 세 갈래 둥근 머리 + 감긴 칼 선 + 아래로 흐르는 꼬리."""
    with xf(c[0], c[1], s, 0, mirror=flip):
        disc((0.0, 0.0), 0.30, n=22)
        disc((-0.34, -0.08), 0.22, n=18)
        disc((0.32, -0.10), 0.20, n=18)
        line([(0.40, -0.22), (0.62, -0.25), (0.82, -0.18), (0.92, -0.06)], [0.20, 0.15, 0.09, 0.02])
        if holes:
            swirl((0.0, 0.0), 0.21, 1.4, 0.055, 200, cw=True)
            swirl((-0.34, -0.08), 0.15, 1.2, 0.045, 340)
            swirl((0.32, -0.10), 0.13, 1.2, 0.045, 160, cw=True)
            slit([(0.50, -0.24), (0.68, -0.23), (0.82, -0.14)], [0.035, 0.028, 0.008])


# ===================================================================== 역병 쥐떼 (십이지 쥐)
RAT_BODY = [(1.14, 0.40, 1), (1.00, 0.50), (0.82, 0.62), (0.62, 0.76), (0.40, 0.88), (0.12, 0.97), (-0.18, 0.98),
            (-0.46, 0.88), (-0.70, 0.66), (-0.84, 0.42, 1), (-0.70, 0.24), (-0.40, 0.17), (0.00, 0.19), (0.34, 0.21),
            (0.62, 0.27), (0.86, 0.32), (1.02, 0.36)]


def _paw(p, ang, s):
    """발: 가늘고 날카로운 발가락 셋 (갈고리)."""
    with xf(p[0], p[1], s, ang):
        for k, (dx, dz) in enumerate(((0.16, 0.03), (0.17, -0.03), (0.12, -0.09))):
            line([(0.0, 0.0), (dx * 0.6, dz * 0.6), (dx, dz - 0.02)], [0.06, 0.035, 0.008])


def _rat(board):
    # 꼬리: 길게 휘어 올라가 감김
    tail = [(-0.80, 0.40), (-1.08, 0.30), (-1.40, 0.34), (-1.62, 0.56), (-1.60, 0.86), (-1.40, 1.02), (-1.18, 0.98),
            (-1.12, 0.80), (-1.24, 0.72)]
    line(tail, [0.11, 0.09, 0.08, 0.075, 0.07, 0.06, 0.05, 0.04, 0.02], n=8)
    # 다리 (먼 쪽 먼저)
    line([(0.42, 0.30), (0.36, 0.12), (0.46, 0.02)], [0.13, 0.08, 0.06])
    _paw((0.46, 0.02), -10, 0.85)
    line([(-0.20, 0.30), (-0.10, 0.12), (0.04, 0.04)], [0.16, 0.09, 0.06])
    _paw((0.04, 0.04), -8, 0.85)
    fill(RAT_BODY, n=8)
    # 뒷다리: 넓적다리 + 길게 뒤로 뻗은 발
    fill([(-0.75, 0.62), (-0.35, 0.66), (-0.22, 0.42), (-0.40, 0.24), (-0.62, 0.20), (-0.80, 0.34)], n=6)
    line([(-0.50, 0.30), (-0.74, 0.14), (-0.98, 0.04)], [0.18, 0.10, 0.07])
    _paw((-0.98, 0.04), 185, 0.95)
    # 앞다리: 앞으로 뻗음
    line([(0.62, 0.36), (0.80, 0.18), (0.96, 0.08)], [0.15, 0.09, 0.06])
    _paw((0.96, 0.08), 5, 0.9)
    # 귀: 뒤로 젖힌 잎꼴
    fill([(0.36, 0.84), (0.28, 1.02), (0.36, 1.16), (0.50, 1.18, 1), (0.60, 1.06), (0.62, 0.90)], n=6)
    # 수염 (이어진 종이 선)
    if not board:
        for (ex, ez) in ((1.42, 0.56), (1.46, 0.44), (1.40, 0.30)):
            line([(1.00, 0.44), ((1.00 + ex) / 2, (0.44 + ez) / 2 + 0.02), (ex, ez)], [0.028, 0.02, 0.008])
    # ---- 오림
    almond((0.80, 0.56), 0.17 if board else 0.16, 0.08 if board else 0.07, 20)   # 가늘고 치켜 올라간 눈
    if board:
        rosette((-0.48, 0.48), 0.20, k=5, simple=True)
        teeth([(0.28, 0.82), (0.00, 0.90), (-0.36, 0.84)], 4, 0.15, side=-1)
        crescent((0.46, 1.02), 0.09, 150, 0.045)
        return
    slit([(0.72, 0.63), (0.80, 0.66), (0.90, 0.62)], [0.012, 0.02, 0.008], n=4)      # 눈썹
    slit([(1.10, 0.39), (1.00, 0.37), (0.90, 0.36)], [0.02, 0.016, 0.006], n=4)      # 입
    crescent((0.46, 1.02), 0.09, 150, 0.035)                                         # 귓속
    slit([(0.36, 0.86), (0.48, 0.84), (0.60, 0.88)], 0.018, n=3)                     # 귀 밑 칼 선
    moons([(0.62, 0.66), (0.58, 0.48), (0.62, 0.30)], 4, 0.06, 0.025, side=1)        # 목 띠 (월아)
    teeth([(0.30, 0.82), (0.08, 0.90), (-0.20, 0.90), (-0.48, 0.78)], 11, 0.10, side=-1)   # 등 털
    teeth([(-0.30, 0.22), (0.00, 0.24), (0.40, 0.27)], 8, 0.08, side=1)              # 배 털
    rosette((-0.48, 0.47), 0.17, k=6)                                                # 엉덩이 团花
    swirl((0.34, 0.50), 0.12, 1.5, 0.032, 120)                                       # 어깨 구름
    moons([(0.14, 0.66), (-0.14, 0.70)], 2, 0.07, 0.028, side=1)
    moons([(0.18, 0.40), (-0.12, 0.38)], 2, 0.07, 0.028, side=-1)
    TP, _ = _resample(tail[:7], 9)                                                   # 꼬리 마디
    for px, pz, tx, tz in TP:
        slit([(px - tz * 0.07, pz + tx * 0.07, 1), (px - tz * 0.004, pz + tx * 0.004, 1)], 0.022, n=1)
    moons([(-0.36, 0.56), (-0.10, 0.54), (0.16, 0.54)], 3, 0.06, 0.024, side=-1)    # 가운데 비늘 줄



def arm_rats():
    reset()
    _rat(BOARD)


# ===================================================================== 들소 떼 (십이지 소)
def _hoof(p, ang, s):
    with xf(p[0], p[1], s, ang):
        poly([(-0.09, 0.06), (0.09, 0.06), (0.12, -0.08), (-0.11, -0.08)])
        slit([(0.0, 0.0), (0.0, -0.10)], 0.03, n=1)


def _ox(board):
    # 꼬리 + 술
    line([(-1.04, 0.90), (-1.22, 0.92), (-1.36, 0.76), (-1.40, 0.52)], [0.07, 0.06, 0.05, 0.04])
    fill([(-1.40, 0.58), (-1.30, 0.46), (-1.30, 0.30, 1), (-1.38, 0.38), (-1.42, 0.26, 1), (-1.48, 0.38),
          (-1.56, 0.30, 1), (-1.52, 0.46)], n=4)
    # 먼 쪽 다리
    line([(0.42, 0.38), (0.36, 0.06), (0.26, -0.10)], [0.26, 0.15, 0.12])
    _hoof((0.26, -0.12), 10, 1.0)
    line([(-0.48, 0.40), (-0.52, 0.06), (-0.42, -0.10)], [0.28, 0.15, 0.12])
    _hoof((-0.42, -0.12), -5, 1.0)
    # 먼 뿔
    line([(0.94, 0.94), (0.90, 1.12), (0.98, 1.30), (1.12, 1.42)], [0.15, 0.11, 0.07, 0.015])
    # 몸
    fill([(0.70, 1.06), (0.42, 1.16), (0.06, 1.06), (-0.46, 1.02), (-0.90, 0.98), (-1.08, 0.82), (-1.11, 0.56),
          (-0.98, 0.36), (-0.70, 0.29), (-0.20, 0.24), (0.30, 0.26), (0.68, 0.30), (0.94, 0.44), (1.04, 0.70),
          (0.96, 0.96)], n=8)
    # 머리 (낮춰 들이받음)
    fill([(0.84, 1.00), (1.10, 0.92), (1.30, 0.66), (1.40, 0.42), (1.38, 0.26, 1), (1.22, 0.20), (1.04, 0.28),
          (0.90, 0.44), (0.80, 0.72)], n=6)
    # 귀 (뒤로)
    fill([(0.90, 0.86), (0.70, 0.94), (0.58, 0.90, 1), (0.70, 0.82), (0.88, 0.78)], n=4)
    # 가까운 다리
    line([(0.74, 0.46), (0.98, 0.16), (1.14, -0.08)], [0.28, 0.16, 0.13])
    _hoof((1.16, -0.10), 30, 1.05)
    line([(-0.78, 0.56), (-0.98, 0.16), (-1.24, -0.06)], [0.36, 0.17, 0.13])
    _hoof((-1.27, -0.08), -40, 1.05)
    # 가까운 뿔 (앞으로 쓸어 올림)
    horn = [(1.00, 0.90), (1.20, 1.00), (1.38, 1.12), (1.47, 1.32), (1.42, 1.50)]
    line(horn, [0.17, 0.14, 0.10, 0.06, 0.012])
    # ---- 오림
    almond((1.10, 0.68), 0.19 if board else 0.15, 0.08 if board else 0.06, -28)   # 성난 눈
    if board:
        rosette((-0.20, 0.66), 0.30, k=6, simple=True)
        swirl((0.52, 0.70), 0.17, 1.3, 0.06, 90)
        crescent((1.32, 0.34), 0.05, 200, 0.03)
        return
    slit([(0.98, 0.78), (1.10, 0.80), (1.22, 0.74)], [0.014, 0.024, 0.008], n=4)     # 눈썹
    crescent((1.33, 0.33), 0.05, 200, 0.025)                                         # 콧구멍
    slit([(1.36, 0.24), (1.24, 0.26), (1.14, 0.30)], [0.02, 0.016, 0.006], n=4)      # 입
    ring((1.20, 0.18), 0.07, 0.022, hx=RED, n=16)                                    # 코뚜레 (종이 고리)
    moons([(1.04, 0.94), (1.22, 1.04), (1.38, 1.16), (1.45, 1.32)], 4, 0.05, 0.022, side=1)   # 뿔 마디
    moons([(0.62, 1.03), (0.30, 1.08), (-0.10, 1.00), (-0.50, 0.96), (-0.88, 0.92)], 12, 0.065, 0.026, side=-1)  # 등 (비늘)
    teeth([(-0.80, 0.36), (-0.30, 0.30), (0.20, 0.31), (0.62, 0.35)], 12, 0.10, side=1)   # 배 털
    teeth([(0.88, 0.86), (0.94, 0.64), (0.88, 0.44)], 6, 0.11, side=1)               # 목 주름
    rosette((-0.22, 0.65), 0.30, k=8, gold=True)                                     # 옆구리 团花 (금 속)
    swirl((0.55, 0.70), 0.18, 1.6, 0.04, 60)                                         # 어깨 구름
    swirl((-0.80, 0.68), 0.17, 1.6, 0.04, 120, cw=True)                              # 엉덩이 구름
    for p0, p1 in (((0.86, 0.30), (1.02, 0.08)), ((-0.92, 0.36), (-1.10, 0.06))):    # 다리 힘줄
        slit([p0, p1], [0.025, 0.008], n=1)


def arm_cows():
    reset()
    if not BOARD:
        # 발굽 아래 흙먼지 구름 (같은 종이: 발굽에 닿게)
        cloud((-1.20, -0.20), 0.62, flip=True)
        cloud((0.10, -0.24), 0.52)
    _ox(BOARD)


# ===================================================================== 부유 기뢰 (궁등)
def _lantern(board):
    cz, hw, hh = 0.92, 0.80, 0.60
    # 걸이 끈 + 매듭
    line([(0.0, 1.56), (0.0, 2.02)], 0.05)
    if not board:
        with xf(0.0, 1.86, 1.0, 45):     # 盘长结 (마름모 매듭)
            poly([(-0.12, -0.12), (0.12, -0.12), (0.12, 0.12), (-0.12, 0.12)])
            for d in (-0.05, 0.05):
                slit([(-0.09, d, 1), (0.09, d, 1)], 0.025, n=1)
                slit([(d, -0.09, 1), (d, 0.09, 1)], 0.025, n=1)
        line([(-0.16, 2.08), (0.0, 2.02), (0.16, 2.08)], 0.04, n=3)
    # 술 (금 매듭 + 붉은 술, 아래 끝은 톱니)
    tz = 0.04
    fill([(-0.13, tz + 0.10, 1), (0.13, tz + 0.10, 1), (0.22, -0.58, 1), (0.13, -0.66, 1), (0.04, -0.58, 1),
          (-0.04, -0.68, 1), (-0.13, -0.58, 1), (-0.22, -0.66, 1)], n=1)
    poly([(-0.16, tz + 0.10), (0.16, tz + 0.10), (0.16, tz - 0.04), (-0.16, tz - 0.04)], GOLD)
    disc((0.0, tz + 0.18), 0.08, GOLD, n=14)
    # 몸 (위아래 판판한 타원)
    pts = []
    for i in range(36):
        a = 2 * math.pi * i / 36
        x, z = math.cos(a) * hw, math.sin(a) * hh
        pts.append((x, cz + z * (0.92 if abs(math.sin(a)) > 0.9 else 1.0)))
    fill(pts, n=2)
    # 위 · 아래 금 테
    for (z0, z1, w) in ((cz + hh - 0.06, cz + hh + 0.12, 0.46), (cz - hh - 0.12, cz - hh + 0.06, 0.40)):
        poly([(-w, z0), (w, z0), (w, z1), (-w, z1)], GOLD)
        if not board:      # 回纹 띠: 네모 구멍 줄
            n = 7
            for i in range(n):
                x = -w + (i + 0.5) * 2 * w / n
                cut([(x - 0.035, (z0 + z1) / 2 - 0.04, 1), (x + 0.035, (z0 + z1) / 2 - 0.04, 1),
                     (x + 0.035, (z0 + z1) / 2 + 0.04, 1), (x - 0.035, (z0 + z1) / 2 + 0.04, 1)], n=1)
    # ---- 오림: 등살 (자오선 칼 선) — 가운데 띠에서 끊김
    band = 0.22 if not board else 0.0
    fs = (-0.62, -0.32, 0.32, 0.62) if board else (-0.72, -0.48, -0.24, 0.24, 0.48, 0.72)
    for f in fs:
        for sgn in (1, -1):
            seg = []
            for k in range(9):
                t = band / hh + (0.94 - band / hh) * k / 8
                zz = sgn * t * hh
                xx = f * hw * math.sqrt(max(0.0, 1 - t * t))
                seg.append((xx, cz + zz))
            if board:
                slit(seg, 0.07)
            else:
                slit(seg, [0.034] * 4 + [0.03, 0.026, 0.02, 0.014, 0.008], n=4)
    if board:
        disc((0.0, cz), 0.16, HOLE, n=16)
        return
    # 가운데 띠: 동전 (外圆内方) + 양옆 구름
    ring((0.0, cz), 0.21, 0.035, n=28)
    poly([(-0.07, cz - 0.07), (0.07, cz - 0.07), (0.07, cz + 0.07), (-0.07, cz + 0.07)], HOLE)
    for i in range(4):
        a = 45 + i * 90
        crescent((math.cos(math.radians(a)) * 0.13, cz + math.sin(math.radians(a)) * 0.13), 0.055, a, 0.024)
    for m in (False, True):
        with xf(mirror=m):
            swirl((0.40, cz + 0.03), 0.10, 1.4, 0.03, 180, cw=True)
            slit([(0.50, cz - 0.04), (0.64, cz - 0.07), (0.74, cz - 0.02)], [0.026, 0.02, 0.006], n=4)
    teeth([(-0.64, cz - 0.17), (0.64, cz - 0.17)], 16, 0.05, side=1)
    teeth([(-0.64, cz + 0.17), (0.64, cz + 0.17)], 16, 0.05, side=-1)
    # 술 결 (세로 칼 선)
    for x in (-0.08, 0.0, 0.08):
        slit([(x * 0.8, tz - 0.08), (x * 1.6, -0.52)], [0.018, 0.012], n=1)


def arm_a_balloons():
    reset()
    if not BOARD:
        # 떠 있는 구름 (아래 양옆, 술에 닿게)
        cloud((-0.62, -0.30), 0.62, flip=False)
        cloud((0.62, -0.10), 0.52, flip=True)
    _lantern(BOARD)


# ===================================================================== 소이 상자 (폭죽 줄: 鞭炮)
CORD = [(-0.86, 1.62), (-0.52, 1.30), (-0.30, 0.92), (-0.02, 0.58), (0.34, 0.30)]


def _cracker(L, w, board):
    """폭죽 하나: +X 로 길이 L, 굵기 w 의 관. 카드 컷은 감은 띠 칼 선 둘 + 가운데 마름모 구멍."""
    poly([(0.0, -w / 2), (L, -w / 2), (L, w / 2), (0.0, w / 2)])
    if board:
        return
    for x in (0.07, L - 0.05):
        slit([(x, -w / 2 + 0.025, 1), (x, w / 2 - 0.025, 1)], 0.022, n=1)
    xm = (0.07 + L - 0.05) / 2
    poly([(xm - 0.07, 0.0), (xm, w * 0.30), (xm + 0.07, 0.0), (xm, -w * 0.30)], HOLE)


def _string(board):
    P, L = _resample(CORD, 6 if board else 9)
    cl, cw = (0.40, 0.21) if board else (0.38, 0.15)
    # 가운데 줄 (끈)
    line(CORD, 0.08 if board else 0.05, n=8)
    for j, (x, z, tx, tz) in enumerate(P):
        for side in (1, -1):
            nx, nz = -tz * side, tx * side
            dx, dz = nx * 0.92 + tx * 0.40, nz * 0.92 + tz * 0.40
            with xf(x - dx * 0.02, z - dz * 0.02, 1.0, math.degrees(math.atan2(dz, dx))):
                _cracker(cl, cw, board)
    # 위: 거는 고리 + 금 斗方
    top = (-0.98, 1.76)
    line([(-0.86, 1.62), top], 0.06 if board else 0.045, n=1)
    with xf(top[0] - 0.08, top[1] + 0.08, 1.0, 45):
        s = 0.17 if board else 0.15
        poly([(-s, -s), (s, -s), (s, s), (-s, s)], GOLD)
        if not board:
            for i in range(4):
                teardrop((0.0, 0.0), 0.03, 0.12, i * 90 + 45, 0.07)
            disc((0.0, 0.0), 0.025, HOLE, n=8)
    if not board:
        ring((top[0] - 0.24, top[1] + 0.24), 0.07, 0.03, hx=RED, n=14)
    # 아래 끝: 터지는 별 (붉은 가시 + 금 속)
    bc, R = (0.58, 0.10), (0.52 if board else 0.54)
    K = 8 if board else 12
    pts = []
    for i in range(2 * K):
        a = math.radians(i * 180 / K + 12)
        r = R * (1.0 if i % 4 == 0 else 0.74 if i % 2 == 0 else 0.30)
        pts.append((bc[0] + math.cos(a) * r, bc[1] + math.sin(a) * r, 1))
    fill(pts, n=1)
    disc(bc, R * 0.24, GOLD, n=18)
    if board:
        disc(bc, R * 0.10, HOLE, n=10)
        return
    for i in range(K):
        a = math.radians(i * 360 / K + 12)
        r0, r1 = R * 0.32, R * (0.82 if i % 2 == 0 else 0.56)
        slit([(bc[0] + math.cos(a) * r0, bc[1] + math.sin(a) * r0),
              (bc[0] + math.cos(a) * r1, bc[1] + math.sin(a) * r1)], [0.03, 0.008], n=1)
    for i in range(8):
        a = math.radians(i * 45 + 22)
        teardrop(bc, R * 0.04, R * 0.20, i * 45 + 22, R * 0.07)


def _spark(c, r, hx=RED):
    pts = []
    for i in range(8):
        a = math.radians(i * 45)
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr, 1))
    fill(pts, hx, n=1)


def arm_tr_crackers():
    reset()
    if not BOARD:
        # 터진 자리 연기 구름 (별 뒤) + 날아간 조각 + 불티
        cloud((0.80, -0.30), 0.55, flip=True)
        for (x, z, a) in ((1.18, 0.62, 30), (0.98, -0.42, -60)):
            with xf(x, z, 1.0, a):
                _cracker(0.24, 0.11, False)
        for (x, z, r) in ((1.12, 0.92, 0.08), (0.22, 0.86, 0.06), (1.34, 0.30, 0.06), (0.12, -0.40, 0.07)):
            _spark((x, z), r)
    _string(BOARD)



# ===================================================================== 12-05 굽기 (옮겨 온 무기 다섯)

# ---- 폭탄 까마귀 → 십이지 닭 (낫 꼬리 · 볏 · 성큼 걷는 다리)
ROO_TAIL = [
    ([(-0.55, 0.95), (-0.8, 1.35), (-1.1, 1.62), (-1.42, 1.6), (-1.6, 1.36)], [0.24, 0.2, 0.16, 0.1, 0.02]),
    ([(-0.6, 0.9), (-0.95, 1.2), (-1.3, 1.25), (-1.58, 1.02), (-1.62, 0.78)], [0.22, 0.18, 0.14, 0.09, 0.02]),
    ([(-0.62, 0.82), (-1.0, 0.95), (-1.32, 0.82), (-1.46, 0.56), (-1.4, 0.36)], [0.2, 0.16, 0.12, 0.08, 0.02]),
    ([(-0.6, 0.72), (-0.92, 0.68), (-1.12, 0.5), (-1.14, 0.28)], [0.17, 0.13, 0.09, 0.02]),
]


def _rooster(board):
    for pts, w in ROO_TAIL:
        line(pts, w, n=8)
    # 다리 (성큼: 앞발 들고 뒷발 디딤) + 발가락 · 며느리발톱
    for hip, knee, foot, ang in (((0.08, 0.5), (0.26, 0.3), (0.3, 0.1), 10), ((-0.25, 0.5), (-0.34, 0.26), (-0.5, 0.04), 0)):
        line([hip, knee, foot], [0.17, 0.08, 0.06])
        with xf(foot[0], foot[1], 1.0, ang):
            for dx, dz in ((0.22, -0.03), (0.18, -0.09), (-0.14, -0.04)):
                line([(0.0, 0.0), (dx * 0.6, dz * 0.6), (dx, dz)], [0.05, 0.035, 0.008])
        line([((knee[0] + foot[0]) / 2, (knee[1] + foot[1]) / 2), ((knee[0] + foot[0]) / 2 - 0.1, (knee[1] + foot[1]) / 2 + 0.02)],
             [0.04, 0.008])
    # 몸 · 목 · 머리
    fill([(0.56, 0.95), (0.5, 0.7), (0.32, 0.5), (0.0, 0.4), (-0.35, 0.42), (-0.62, 0.58), (-0.72, 0.82), (-0.6, 0.98),
          (-0.3, 1.06), (0.05, 1.08), (0.3, 1.12)], n=8)
    fill([(0.28, 1.05), (0.38, 1.36), (0.5, 1.58), (0.66, 1.68), (0.8, 1.62), (0.84, 1.5), (0.72, 1.3), (0.62, 1.08),
          (0.56, 0.9)], n=6)
    # 볏 (톱니 봉우리) · 부리 · 턱볏
    fill([(0.5, 1.6, 1), (0.46, 1.76, 1), (0.56, 1.74, 1), (0.6, 1.9, 1), (0.68, 1.78, 1), (0.76, 1.9, 1), (0.8, 1.76, 1),
          (0.9, 1.76, 1), (0.84, 1.62, 1)], n=1)
    poly([(0.82, 1.61), (1.02, 1.54), (0.82, 1.5)])
    fill([(0.78, 1.5, 1), (0.88, 1.42), (0.82, 1.28), (0.72, 1.36)], n=4)
    # ---- 오림
    almond((0.7, 1.56), 0.13 if board else 0.1, 0.065 if board else 0.05, 10)
    if board:
        rosette((-0.12, 0.76), 0.24, k=5, simple=True)
        for pts, w in ROO_TAIL[:3]:
            slit(pts[1:-1], 0.06)
        return
    teeth([(0.44, 1.44), (0.5, 1.2), (0.52, 0.98)], 6, 0.12, side=1)                     # 목 깃
    slit([(0.3, 0.95), (0.05, 1.0), (-0.3, 0.92), (-0.5, 0.72), (-0.3, 0.6), (0.05, 0.62), (0.25, 0.78)], 0.025)
    moons([(0.2, 0.86), (-0.05, 0.89), (-0.3, 0.82)], 4, 0.06, 0.024, side=-1)          # 날개 깃 (월아)
    moons([(0.12, 0.74), (-0.12, 0.76), (-0.36, 0.71)], 4, 0.06, 0.024, side=-1)
    swirl((0.38, 0.74), 0.11, 1.5, 0.03, 90)                                            # 가슴 구름
    teeth([(-0.4, 0.5), (-0.1, 0.44), (0.2, 0.52)], 7, 0.08, side=1)                    # 배 털
    for pts, w in ROO_TAIL:                                                             # 꼬리 깃대
        slit(pts[1:-1], 0.028)
    crescent((0.68, 1.78), 0.05, 90, 0.02)


def arm_chicken():
    reset()
    if not BOARD:
        cloud((-0.3, -0.12), 0.5, flip=True)
        cloud((0.62, -0.08), 0.42)
    _rooster(BOARD)


# ---- 파쇄 기관총 → 화총 (손 대포) + 넷으로 갈라지는 탄
def _cannon(board):
    with xf(-0.3, 0.62, 1.0, 12):
        line([(-1.32, 0.0), (-0.74, 0.0)], [0.1, 0.15])                                  # 나무 자루
        fill([(-0.78, 0.15, 1), (-0.6, 0.22), (-0.4, 0.23), (-0.18, 0.14, 1), (0.9, 0.12, 1), (0.98, 0.18, 1),
              (1.08, 0.18, 1), (1.08, -0.18, 1), (0.98, -0.18, 1), (0.9, -0.12, 1), (-0.18, -0.14, 1), (-0.4, -0.23),
              (-0.6, -0.22), (-0.78, -0.15, 1)], n=4)
        line([(-0.52, 0.2), (-0.58, 0.38), (-0.46, 0.5)], [0.045, 0.035, 0.02])          # 심지
        for x in ((0.1, 0.45, 0.8) if not board else (0.3, 0.75)):
            slit([(x, -0.11, 1), (x, 0.11, 1)], 0.03 if not board else 0.05, n=1)
        if board:
            disc((-0.48, 0.0), 0.08, HOLE, n=12)
        else:
            rosette((-0.48, 0.0), 0.15, k=6, simple=True)
            teeth([(0.0, -0.13), (0.88, -0.11)], 9, 0.05, side=1)
    # 받침 (A 자 다리 + 가로대)
    line([(-0.12, 0.66), (-0.4, 0.0)], [0.1, 0.07])
    line([(0.12, 0.7), (0.38, 0.0)], [0.1, 0.07])
    line([(-0.5, 0.0), (0.5, 0.0)], 0.07)
    # 갈라지는 탄: 파편 넷 (붉은 가시) + 금 속
    bc = (1.3, 0.96)
    R = 0.62 if not board else 0.56
    for i in range(4):
        a = 45 + 90 * i
        teardrop(bc, 0.06, R, a, 0.26 if not board else 0.3, hx=RED)
    disc(bc, 0.13, GOLD, n=16)
    disc(bc, 0.05, HOLE, n=10)
    if board:
        return
    for i in range(4):
        a = math.radians(45 + 90 * i)
        slit([(bc[0] + math.cos(a) * 0.2, bc[1] + math.sin(a) * 0.2),
              (bc[0] + math.cos(a) * 0.46, bc[1] + math.sin(a) * 0.46)], [0.03, 0.008], n=1)
    for (x, z, r) in ((1.3, 1.5, 0.07), (1.84, 0.96, 0.07), (1.3, 0.4, 0.06)):
        _spark((x, z), r)


def arm_popcorn():
    reset()
    if not BOARD:
        cloud((0.95, 0.42), 0.38, flip=True)
    _cannon(BOARD)


# ---- 분신 → 손오공 분신 (거울에 비친 듯 마주 보는 원숭이 둘 + 가운데 금 여의봉 · 동경)
def _monkey(board):
    line([(-0.62, 0.55), (-0.92, 0.6), (-1.06, 0.88), (-0.96, 1.12), (-0.78, 1.14), (-0.72, 0.98)],
         [0.08, 0.07, 0.06, 0.05, 0.04, 0.02])                                            # 꼬리
    line([(-0.45, 0.45), (-0.64, 0.22), (-0.52, 0.02)], [0.15, 0.09, 0.07])                # 먼 다리
    poly([(-0.6, 0.06), (-0.4, 0.06), (-0.36, -0.02), (-0.62, -0.02)])
    fill([(-0.2, 1.08), (-0.48, 0.98), (-0.66, 0.72), (-0.6, 0.45), (-0.36, 0.34), (-0.14, 0.42), (-0.08, 0.7),
          (-0.1, 0.95)], n=6)                                                             # 몸
    disc((-0.14, 1.2), 0.2, n=22)                                                         # 머리
    disc((-0.3, 1.3), 0.075, n=12)                                                        # 귀
    fill([(0.0, 1.24), (0.12, 1.17), (0.1, 1.06), (-0.04, 1.04)], n=4)                     # 주둥이
    line([(-0.32, 1.32), (-0.14, 1.4), (0.03, 1.33)], 0.05, GOLD, n=4)                    # 금고아 (머리 테)
    line([(-0.32, 0.42), (-0.1, 0.28), (-0.2, 0.04)], [0.17, 0.1, 0.07])                   # 가까운 다리
    poly([(-0.28, 0.08), (-0.06, 0.08), (-0.02, 0.0), (-0.3, 0.0)])
    line([(-0.2, 0.96), (-0.06, 0.76), (0.18, 0.74)], [0.1, 0.07, 0.06])                    # 아래 팔 (봉 잡음)
    if not board:
        line([(-0.16, 1.0), (0.0, 1.0), (0.18, 1.1)], [0.09, 0.06, 0.05])                    # 위 팔
    # ---- 오림
    almond((-0.03, 1.2), 0.1 if board else 0.08, 0.05 if board else 0.04, 15)
    if board:
        swirl((-0.42, 0.66), 0.14, 1.2, 0.05, 90)
        return
    slit([(-0.12, 1.34), (-0.2, 1.2), (-0.12, 1.06), (0.02, 1.02)], 0.02)                 # 얼굴 테
    teeth([(-0.2, 1.06), (-0.44, 0.98), (-0.62, 0.74)], 6, 0.09, side=-1)                  # 등 털
    swirl((-0.42, 0.66), 0.13, 1.6, 0.035, 90)                                            # 엉덩이 구름
    moons([(-0.18, 0.86), (-0.2, 0.6)], 3, 0.05, 0.02, side=1)                            # 가슴
    crescent((-0.3, 1.3), 0.04, 200, 0.018)
    for p0, p1 in (((-0.4, 0.38), (-0.56, 0.18)), ((-0.24, 0.36), (-0.14, 0.24))):
        slit([p0, p1], [0.022, 0.006], n=1)


def arm_m_clone():
    reset()
    if not BOARD:
        cloud((-0.62, -0.1), 0.48, flip=True)
        cloud((0.62, -0.1), 0.48)
    # 가운데 여의봉 (금, 양끝 테) + 위 동경 (거울)
    line([(0.0, -0.06), (0.0, 1.62)], 0.08, GOLD, n=1)
    for z in (-0.04, 1.6):
        poly([(-0.07, z - 0.05), (0.07, z - 0.05), (0.07, z + 0.05), (-0.07, z + 0.05)], GOLD)
    disc((0.0, 1.92), 0.26, GOLD, n=28)
    ring((0.0, 1.92), 0.19, 0.03, n=24)
    if not BOARD:
        rosette((0.0, 1.92), 0.15, k=6, simple=True)
    else:
        disc((0.0, 1.92), 0.07, HOLE, n=12)
    for m in (False, True):
        with xf(mirror=m):
            with xf(-0.18, 0.0):
                _monkey(BOARD)


# ---- 집속탄 → 석류 (多子: 갈라진 틈의 금 씨 + 쏟아지는 씨 폭탄)
def _pomegranate(board):
    # 가지 · 잎
    line([(-1.0, 1.98), (-0.5, 1.86), (-0.06, 1.66)], [0.07, 0.06, 0.05])
    for (c, L, H, a) in (((-0.62, 2.1), 0.5, 0.2, 25), ((-0.36, 1.66), 0.44, 0.18, -30)):
        almond(c, L, H, a, hx=RED)
        if not board:
            slit([(c[0] - math.cos(math.radians(a)) * L * 0.36, c[1] - math.sin(math.radians(a)) * L * 0.36),
                  (c[0] + math.cos(math.radians(a)) * L * 0.36, c[1] + math.sin(math.radians(a)) * L * 0.36)],
                 [0.02, 0.006], n=1)
    # 꽃받침 왕관 (뾰족 다섯)
    fill([(-0.26, 1.42, 1), (-0.4, 1.82, 1), (-0.17, 1.64, 1), (-0.1, 1.98, 1), (0.0, 1.7, 1), (0.1, 1.98, 1),
          (0.17, 1.64, 1), (0.4, 1.82, 1), (0.26, 1.42, 1)], n=1)
    # 열매 (여섯 모로 살짝 각진 둥근 몸)
    pts = []
    for i in range(36):
        t = 2 * math.pi * i / 36
        r = 0.7 * (1 + 0.09 * math.cos(6 * t + math.pi / 2))
        pts.append((math.cos(t) * r, 0.86 + math.sin(t) * r * 0.94))
    fill(pts, n=2)
    # 갈라진 틈 (아래 오른쪽, 들쭉날쭉) = 금종이 + 붉은 씨
    split = [(-0.56, 0.5, 1), (-0.36, 0.72, 1), (-0.2, 0.56, 1), (0.0, 0.8, 1), (0.16, 0.58, 1), (0.36, 0.78, 1),
             (0.5, 0.56, 1), (0.64, 0.66, 1), (0.6, 0.36, 1), (0.36, 0.14, 1), (0.06, 0.06, 1), (-0.3, 0.16, 1)]
    fill(split, GOLD, n=1)
    if board:
        for (x, z) in ((-0.2, 0.42), (0.06, 0.38), (0.32, 0.44)):
            almond((x, z), 0.16, 0.11, 70, hx=RED)
    else:
        for (x, z) in ((-0.34, 0.42), (-0.14, 0.5), (0.06, 0.46), (0.26, 0.52), (0.46, 0.48), (-0.18, 0.3),
                       (0.02, 0.26), (0.22, 0.3), (0.4, 0.3)):
            almond((x, z), 0.1, 0.07, 70, hx=RED)
    # 쏟아지는 씨 폭탄 (금 물방울, 아래로)
    drops = ((0.0, -0.12, 0.9), (0.3, -0.24, 0.8), (-0.26, -0.3, 0.8), (0.12, -0.56, 0.7), (0.46, -0.6, 0.65),
             (-0.12, -0.84, 0.6), (0.3, -0.92, 0.55)) if not board else ((0.0, -0.1, 1.2), (0.3, -0.3, 1.1),
                                                                         (-0.22, -0.34, 1.1))
    for x, z, s in drops:
        teardrop((x, z), 0.0, 0.18 * s, 90, 0.13 * s, hx=GOLD)
    if board:
        disc((-0.28, 1.04), 0.13, HOLE, n=14)
        return
    # ---- 오림
    rosette((-0.2, 1.06), 0.26, k=6)
    swirl((0.34, 1.1), 0.14, 1.5, 0.035, 120)
    moons([(-0.56, 0.8), (-0.6, 1.0), (-0.5, 1.24), (-0.3, 1.4)], 5, 0.055, 0.022, side=-1)
    teeth([(-0.14, 1.5), (0.18, 1.48)], 4, 0.07, side=-1)
    moons([(0.48, 0.74), (0.6, 0.9), (0.56, 1.1)], 3, 0.055, 0.022, side=1)


def arm_a_cluster():
    reset()
    _pomegranate(BOARD)


# ---- 보급 폭탄 → 종이우산에 매달린 상자 (창살 오림 · 금 斗方)
def _crate(board, big=True):
    # 우산 (반원 덮개 + 아래 물결 테) + 꼭지
    W, top, base = 0.9, 2.08, 1.5
    pts = []
    for i in range(17):
        t = math.pi * i / 16
        pts.append((math.cos(t) * W, base + math.sin(t) * (top - base)))
    k = 4
    for j in range(k):
        x0 = -W + j * 2 * W / k
        x1 = x0 + 2 * W / k
        for q in (1, 2):
            u = q / 3
            pts.append((x0 + (x1 - x0) * u, base + 0.07 * math.sin(math.pi * u)))
        pts.append((x1, base, 1))
    fill(pts, n=2)
    line([(0.0, top - 0.02), (0.0, top + 0.18)], 0.05, n=1)
    disc((0.0, top + 0.2), 0.06, GOLD, n=12)
    # 줄 넷 (우산 끝에서 상자 모서리로)
    sw = 0.03 if not board else 0.055
    for xa, xb in ((-0.9, -0.36), (-0.3, -0.18), (0.3, 0.18), (0.9, 0.36)):
        line([(xa, base + 0.02), (xb, 1.0)], sw, n=1)
    # 상자 + 위 매듭 + 아래 술
    poly([(-0.44, 0.08), (0.44, 0.08), (0.44, 1.0), (-0.44, 1.0)])
    for dx in (-0.12, 0.12):
        ring((dx, 1.08), 0.08, 0.05 if not board else 0.07, hx=RED, n=14)
    fill([(-0.1, 0.1, 1), (0.1, 0.1, 1), (0.14, -0.22, 1), (0.05, -0.17, 1), (0.0, -0.26, 1), (-0.05, -0.17, 1),
          (-0.14, -0.22, 1)], n=1)
    # 가운데 금 斗方 (마름모)
    with xf(0.0, 0.54, 1.0, 45):
        s = 0.2 if not board else 0.22
        poly([(-s, -s), (s, -s), (s, s), (-s, s)], GOLD)
        if not board:
            for i in range(4):
                teardrop((0.0, 0.0), 0.03, 0.15, i * 90 + 45, 0.08)
            disc((0.0, 0.0), 0.03, HOLE, n=8)
        else:
            disc((0.0, 0.0), 0.07, HOLE, n=10)
    # 창살 오림: 둘레 네모 구멍
    if board:
        for (x, z) in ((-0.28, 0.24), (0.28, 0.24), (-0.28, 0.84), (0.28, 0.84)):
            cut([(x - 0.08, z - 0.08, 1), (x + 0.08, z - 0.08, 1), (x + 0.08, z + 0.08, 1), (x - 0.08, z + 0.08, 1)], n=1)
    else:
        for i in range(5):
            for j in range(5):
                if 1 <= i <= 3 and 1 <= j <= 3:
                    continue
                x = -0.32 + i * 0.16
                z = 0.22 + j * 0.16
                cut([(x - 0.05, z - 0.05, 1), (x + 0.05, z - 0.05, 1), (x + 0.05, z + 0.05, 1), (x - 0.05, z + 0.05, 1)],
                    n=1)
        # 우산살 칼 선
        for i in range(1, 8):
            t = math.pi * i / 8
            slit([(math.cos(t) * 0.12, base + 0.1 + math.sin(t) * 0.4), (math.cos(t) * 0.8, base + 0.08 + math.sin(t) * 0.42)],
                 [0.025, 0.012], n=1)
        teeth([(-0.8, base + 0.14), (0.8, base + 0.14)], 12, 0.05, side=1)


def arm_a_gifts():
    reset()
    if not BOARD:
        with xf(-1.12, 0.62, 0.52):
            _crate(False)
        cloud((0.9, 0.02), 0.42, flip=True)
    _crate(BOARD)



# ===================================================================== 12-05 다시 배정 (숫양 · 군견 · 화염륜 · 독나방)

# ---- 숫양 돌격대 → 십이지 양 (머리 숙여 뛰어드는 숫양: 감긴 뿔 · 구름 털 · 뻗은 다리)
def _ram(board):
    # 꼬리 (짧게 치켜듦)
    fill([(-0.86, 0.88), (-1.02, 1.0), (-1.12, 1.08, 1), (-1.06, 0.92), (-0.92, 0.78)], n=4)
    # 먼 쪽 다리 (앞: 접어 올림 · 뒤: 뒤로 뻗음)
    line([(0.5, 0.52), (0.68, 0.32), (0.58, 0.16)], [0.15, 0.08, 0.06])
    _hoof((0.57, 0.12), -20, 0.7)
    line([(-0.62, 0.56), (-0.84, 0.36), (-1.12, 0.12)], [0.17, 0.09, 0.06])
    _hoof((-1.14, 0.1), -50, 0.7)
    # 몸 (앞이 낮게 기운 타원) + 등 위 털 덩이 (둥근 혹 줄: 구름 털)
    body = []
    for i in range(32):
        t = 2 * math.pi * i / 32
        body.append((-0.08 + math.cos(t) * 0.86, 0.74 + math.sin(t) * 0.34 - math.cos(t) * 0.08))
    fill(body, n=2)
    curls = [(-0.78, 0.92), (-0.5, 1.04), (-0.18, 1.08), (0.14, 1.04), (0.42, 0.94), (-0.92, 0.66),
             (-0.6, 0.42), (-0.24, 0.36), (0.1, 0.36)]
    for (x, z) in curls:
        disc((x, z), 0.15, n=18)
    # 머리 (숙여 앞 아래로: 볼록한 콧등)
    fill([(0.6, 0.98), (0.86, 1.04), (1.02, 0.94), (1.16, 0.72), (1.26, 0.48), (1.24, 0.37, 1), (1.1, 0.35),
          (0.98, 0.44), (0.82, 0.54), (0.62, 0.64)], n=6)
    # 가까운 다리 (앞: 앞으로 뻗어 디딤 · 뒤: 박차고 뒤로)
    line([(0.62, 0.5), (0.9, 0.3), (1.1, 0.12)], [0.17, 0.09, 0.065])
    _hoof((1.12, 0.09), 20, 0.75)
    line([(-0.5, 0.52), (-0.66, 0.26), (-0.98, -0.02)], [0.2, 0.1, 0.065])
    _hoof((-1.0, -0.05), -40, 0.75)
    # 뿔: 머리 위에서 나와 뒤 · 아래 · 앞으로 크게 감김 (굵은 띠). 둘레를 칼로 오려 머리 · 몸과 떨어져 보이게
    hc = (0.66, 0.9)
    hp, hw = [], []
    N = 28
    for i in range(N + 1):
        t = i / N
        a = math.radians(50 + 350 * t)
        r = 0.3 - 0.1 * t
        hp.append((hc[0] + math.cos(a) * r, hc[1] + math.sin(a) * r))
        hw.append(0.2 - 0.12 * t if t < 0.85 else 0.08 * (1 - t) / 0.15 + 0.012)
    line(hp[3:], [w + (0.07 if board else 0.045) for w in hw[3:]], HOLE, n=2)
    line(hp, hw, n=2)
    # ---- 오림
    almond((1.0, 0.72), 0.15 if board else 0.12, 0.07 if board else 0.05, -40)               # 성난 눈
    if board:
        for (x, z) in curls[:2] + curls[5:7]:
            swirl((x, z), 0.09, 1.2, 0.05, 90)
        rosette((-0.3, 0.72), 0.22, k=5, simple=True)
        return
    for i, (x, z) in enumerate(curls):                                                    # 털 = 소용돌이
        if i == 4:
            continue
        swirl((x, z), 0.1, 1.4, 0.03, 90 + 40 * i, cw=bool(i % 2))
    HP, _ = _resample(hp[2:-3], 10)                                                       # 뿔 마디
    for px, pz, tx, tz in HP:
        slit([(px - tz * 0.07, pz + tx * 0.07, 1), (px + tz * 0.07, pz - tx * 0.07, 1)], 0.022, n=1)
    rosette((-0.3, 0.72), 0.24, k=8, gold=True)                                          # 옆구리 团花
    swirl((0.2, 0.6), 0.12, 1.5, 0.03, 60)                                               # 어깨 구름
    slit([(1.06, 0.56), (1.14, 0.46), (1.2, 0.4)], [0.016, 0.02, 0.006], n=3)             # 콧등 칼 선
    crescent((1.2, 0.4), 0.04, 230, 0.02)                                                # 콧구멍
    teeth([(0.82, 0.54), (0.98, 0.44)], 3, 0.07, side=-1)                                 # 턱 털
    for p0, p1 in (((0.76, 0.28), (0.98, 0.16)), ((-0.6, 0.3), (-0.84, 0.08))):          # 다리 힘줄
        slit([p0, p1], [0.022, 0.006], n=1)


def arm_sheep():
    reset()
    if not BOARD:
        cloud((-1.06, -0.24), 0.5, flip=True)
        # 박치기 불똥 (뿔 앞)
        _spark((1.56, 0.6), 0.16)
        _spark((1.5, 0.98), 0.08)
        _spark((1.66, 0.28), 0.07)
    _ram(BOARD)


# ---- 군견 → 십이지 개 (달려 무는 군견: 벌린 입 · 선 귀 · 금 목줄 · 길게 뻗은 다리)
def _dogpaw(p, ang, s):
    with xf(p[0], p[1], s, ang):
        fill([(-0.08, 0.04), (0.08, 0.05), (0.16, 0.0, 1), (0.08, -0.04), (-0.08, -0.04)], n=3)


def _hound(board):
    # 꼬리 (뒤로 흘러 끝이 살짝 올라감)
    line([(-0.9, 0.92), (-1.16, 1.02), (-1.44, 1.08), (-1.66, 1.16)], [0.11, 0.08, 0.05, 0.012])
    # 먼 쪽 다리
    line([(0.6, 0.56), (0.92, 0.42), (1.2, 0.36)], [0.14, 0.08, 0.06])
    _dogpaw((1.22, 0.36), 5, 0.9)
    line([(-0.74, 0.66), (-1.06, 0.56), (-1.34, 0.4)], [0.16, 0.08, 0.06])
    _dogpaw((-1.36, 0.38), 200, 0.9)
    # 몸: 깊은 가슴 · 잘록한 허리 · 엉덩이
    fill([(0.74, 1.04), (0.4, 1.0), (0.0, 0.96), (-0.4, 0.96), (-0.74, 1.0), (-0.94, 0.9), (-0.98, 0.7),
          (-0.86, 0.56), (-0.58, 0.58), (-0.3, 0.66), (0.0, 0.6), (0.3, 0.44), (0.6, 0.42), (0.82, 0.56),
          (0.88, 0.8)], n=8)
    # 목 · 머리 (벌린 입: 위턱 · 아래턱 사이가 빔)
    fill([(0.58, 1.0), (0.78, 1.16), (0.96, 1.3), (1.12, 1.34), (1.26, 1.28), (1.6, 1.16), (1.62, 1.1, 1),
          (1.3, 1.07), (1.2, 1.03, 1), (1.46, 0.92, 1), (1.42, 0.88), (1.16, 0.9), (1.0, 0.84), (0.86, 0.68)], n=6)
    fill([(1.0, 1.3), (0.94, 1.56, 1), (1.04, 1.48), (1.14, 1.32)], n=4)                    # 선 귀
    # 가까운 다리 (앞: 앞으로 뻗음 · 뒤: 뒤로 박참) + 넓적다리
    line([(0.52, 0.56), (0.74, 0.3), (1.02, 0.18)], [0.17, 0.09, 0.065])
    _dogpaw((1.04, 0.17), -5, 1.0)
    fill([(-0.5, 0.92), (-0.86, 0.94), (-0.94, 0.72), (-0.74, 0.52), (-0.5, 0.6)], n=5)
    line([(-0.72, 0.62), (-0.96, 0.34), (-1.28, 0.2)], [0.2, 0.09, 0.065])
    _dogpaw((-1.3, 0.19), 190, 1.0)
    # 금 목줄
    line([(0.7, 1.1), (0.84, 0.82)], 0.09, GOLD, n=1)
    # ---- 오림
    almond((1.14, 1.2), 0.13 if board else 0.1, 0.06 if board else 0.045, 15)            # 눈
    if board:
        rosette((-0.66, 0.76), 0.18, k=5, simple=True)
        slit([(0.6, 0.94), (0.0, 0.9), (-0.5, 0.88)], 0.05)
        return
    for x in (1.3, 1.4, 1.5):                                                            # 송곳니 (위턱)
        poly([(x - 0.03, 1.08), (x + 0.03, 1.08), (x, 1.0)], RED)
    poly([(1.34, 0.94), (1.4, 0.95), (1.37, 1.01)], RED)
    slit([(1.0, 1.42), (1.02, 1.34)], [0.03, 0.01], n=1)                                  # 귓속
    slit([(1.22, 1.26), (1.36, 1.22), (1.5, 1.18)], [0.012, 0.018, 0.006], n=3)          # 콧등
    slit([(0.6, 0.96), (0.2, 0.92), (-0.2, 0.9), (-0.56, 0.92)], [0.01, 0.025, 0.025, 0.01])   # 등줄
    moons([(0.66, 0.66), (0.44, 0.6), (0.2, 0.62)], 4, 0.07, 0.025, side=1)               # 갈비 (월아)
    swirl((0.5, 0.8), 0.12, 1.5, 0.032, 80)                                              # 어깨 구름
    rosette((-0.7, 0.76), 0.18, k=6)                                                     # 엉덩이 团花
    teeth([(-0.3, 0.7), (0.0, 0.64), (0.26, 0.5)], 6, 0.08, side=1)                       # 배 털
    teeth([(-1.0, 0.96), (-1.3, 1.05), (-1.56, 1.12)], 5, 0.06, side=-1)                  # 꼬리 털
    for p0, p1 in (((0.66, 0.4), (0.9, 0.24)), ((-0.84, 0.46), (-1.1, 0.28))):           # 다리 힘줄
        slit([p0, p1], [0.022, 0.006], n=1)


def arm_dog():
    reset()
    if not BOARD:
        cloud((-0.2, -0.14), 0.48, flip=True)
        cloud((0.96, -0.12), 0.38)
    _hound(BOARD)


# ---- 화염륜 → 나타의 풍화륜 (불 혀가 한쪽으로 휘감긴 바퀴 + 금 바퀴통)
def _flame(c, r0, r1, ang, sweep, w, hx=RED):
    """바퀴 둘레의 불 혀: ang 도 자리 r0 에서 나와 sweep 도 휘어 r1 끝 (뾰족)."""
    a, s = math.radians(ang), math.radians(sweep)
    hw = math.radians(w) / 2
    P = lambda r, t: (c[0] + math.cos(t) * r, c[1] + math.sin(t) * r)
    pts = [(*P(r0, a - hw), 1), P(r0 + (r1 - r0) * 0.45, a - hw * 0.4 + s * 0.4),
           (*P(r1, a + s), 1), P(r0 + (r1 - r0) * 0.55, a + hw * 1.1 + s * 0.5), (*P(r0, a + hw), 1)]
    fill(pts, hx, n=6)
    return P, a, s


def _wheel(board):
    c = (0.0, 0.0)
    R = 0.66
    K = 8 if board else 10
    # 불 혀 (바퀴 뒤, 왼쪽 · 위로 갈수록 길게: 굴러가는 쪽 반대로 날림)
    for i in range(K):
        ang = i * 360 / K + 10
        L = 1.12 + 0.36 * max(0.0, math.cos(math.radians(ang - 150)))
        P, a, s = _flame(c, R * 0.86, L * (1.0 if not board else 0.94), ang, 34, 36 if board else 30)
        if not board:
            slit([P(R * 1.02, a + s * 0.1), P(R + (L - R) * 0.5, a + s * 0.42), P(L - 0.12, a + s * 0.8)],
                 [0.012, 0.024, 0.006], n=4)
    # 바퀴 테 + 살 + 바퀴통
    disc(c, R, n=40)
    ring(c, R * 0.62, R * 0.36 if board else R * 0.34, n=36)
    nsp = 6 if board else 8
    for i in range(nsp):
        a = math.radians(i * 360 / nsp + 22.5)
        line([(math.cos(a) * R * 0.3, math.sin(a) * R * 0.3), (math.cos(a) * R * 0.86, math.sin(a) * R * 0.86)],
             0.09 if board else 0.06, n=1)
    disc(c, R * 0.32, GOLD, n=24)
    disc(c, R * 0.1, HOLE, n=12)
    if board:
        return
    # ---- 오림: 테의 월아 줄 · 바퀴통 꽃잎
    for i in range(16):
        a = i * 360 / 16
        crescent((math.cos(math.radians(a)) * R * 0.9, math.sin(math.radians(a)) * R * 0.9), 0.05, a, 0.02)
    for i in range(6):
        teardrop(c, R * 0.13, R * 0.27, 90 + 60 * i, R * 0.1)


def arm_sp_firewheel():
    reset()
    if not BOARD:
        # 바퀴 아래 바람 구름 (풍: 바퀴를 받침) + 날린 불똥
        cloud((-0.5, -0.92), 0.6, flip=True)
        cloud((0.56, -0.98), 0.5)
        for (x, z, r) in ((-1.5, 0.9, 0.08), (-1.66, 0.3, 0.06), (1.3, 1.0, 0.06)):
            _spark((x, z), r)
    _wheel(BOARD)


# ---- 독나방 떼 → 나비 전지 (홀리는 눈알 무늬 날개 · 깃털 더듬이, 셋이 날아듦)
def _moth_half(board):
    # 앞날개 · 뒷날개 (오른쪽 반, 몸 가운데 x = 0)
    fw = [(0.04, 0.12), (0.22, 0.46), (0.52, 0.74), (0.86, 0.86), (1.08, 0.8, 1), (1.04, 0.56), (0.9, 0.3),
          (0.6, 0.08), (0.06, -0.02)]
    hw = [(0.04, 0.0), (0.46, -0.04), (0.78, -0.24), (0.84, -0.5), (0.7, -0.7), (0.5, -0.76, 1), (0.38, -0.62),
          (0.22, -0.46), (0.06, -0.24)]
    fill(hw, n=6)
    fill(fw, n=6)
    # 깃털 더듬이 (가는 잎꼴)
    almond((0.2, 0.62), 0.5, 0.11, 58, hx=RED)
    line([(0.03, 0.34), (0.1, 0.46)], 0.03, n=1)
    # ---- 오림
    if board:
        ring((0.66, 0.48), 0.15, 0.07, n=22)                                            # 앞날개 눈알
        disc((0.66, 0.48), 0.05, GOLD, n=12)
        disc((0.52, -0.36), 0.1, HOLE, n=16)                                             # 뒷날개 눈알
        return
    ring((0.66, 0.48), 0.16, 0.04, n=24)
    swirl((0.66, 0.48), 0.11, 1.5, 0.026, 90)                                            # 홀리는 소용돌이
    disc((0.66, 0.48), 0.035, GOLD, n=10)
    for (p0, p1) in (((0.12, 0.14), (0.42, 0.52)), ((0.16, 0.06), (0.5, 0.2)), ((0.86, 0.6), (0.98, 0.72))):
        slit([p0, p1], [0.022, 0.006], n=1)                                              # 날개맥
    teeth([(1.04, 0.62), (0.94, 0.36), (0.66, 0.12)], 7, 0.08, side=-1)                   # 바깥 톱니 가장자리
    ring((0.52, -0.38), 0.12, 0.035, n=20)
    disc((0.52, -0.38), 0.045, HOLE, n=10)
    moons([(0.24, -0.16), (0.5, -0.12), (0.72, -0.26)], 3, 0.05, 0.02, side=1)
    teeth([(0.8, -0.46), (0.66, -0.66)], 3, 0.06, side=1)
    for k in range(4):                                                                   # 더듬이 깃
        t = 0.25 + 0.17 * k
        x, z = 0.2 + (t - 0.5) * 0.5 * math.cos(math.radians(58)), 0.62 + (t - 0.5) * 0.5 * math.sin(math.radians(58))
        slit([(x - 0.03, z + 0.02, 1), (x + 0.04, z - 0.03, 1)], 0.014, n=1)


def _moth(board):
    for m in (False, True):
        with xf(mirror=m):
            _moth_half(board)
    # 몸: 마디진 배 · 가슴 · 머리
    almond((0.0, -0.22), 0.66, 0.16, 90, hx=RED)
    disc((0.0, 0.16), 0.11, n=16)
    disc((0.0, 0.32), 0.075, n=14)
    if not board:
        for z in (-0.1, -0.24, -0.38):
            slit([(-0.05, z, 1), (0.05, z, 1)], 0.018, n=1)


def arm_sw_butterfly():
    reset()
    if BOARD:
        _moth(True)
        return
    # 셋이 날아듦: 큰 하나 + 뒤로 작은 둘, 흩날리는 금 독가루
    with xf(-1.5, 0.95, 0.46, 24):
        _moth(False)
    with xf(-1.42, -0.62, 0.42, -18):
        _moth(False)
    with xf(0.3, 0.1, 1.0, -12):
        _moth(False)
    for (x, z, r) in ((-0.82, 0.62, 0.05), (-0.98, 0.18, 0.04), (-0.7, -0.2, 0.05), (-1.0, -0.98, 0.035),
                      (-0.9, 1.3, 0.04), (-0.5, -0.82, 0.04)):
        poly([(x - r, z), (x, z + r * 1.6), (x + r, z), (x, z - r * 1.6)], GOLD)

WEAPONS = {
    'arm_tr_crackers': (arm_tr_crackers, (0, 0), NAVY),
    'arm_a_balloons': (arm_a_balloons, (0, 0), NAVY),
    'arm_rats': (arm_rats, (0, 0), NAVY),
    'arm_cows': (arm_cows, (0, 0), NAVY, 16 if BOARD else 10),   # 위로 들이받음
    'arm_chicken': (arm_chicken, (0, 0), NAVY),
    'arm_popcorn': (arm_popcorn, (0, 0), NAVY),
    'arm_m_clone': (arm_m_clone, (0, 0), NAVY),
    'arm_a_cluster': (arm_a_cluster, (0, 0), NAVY),
    'arm_a_gifts': (arm_a_gifts, (0, 0), NAVY),
    'arm_sheep': (arm_sheep, (0, 0), NAVY),
    'arm_dog': (arm_dog, (0, 0), NAVY),
    'arm_sp_firewheel': (arm_sp_firewheel, (0, 0), NAVY),
    'arm_sw_butterfly': (arm_sw_butterfly, (0, 0), NAVY),
}


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 종이는 붉은 종이 · 금종이 둘 뿐 (후처리가 파란 기를 구멍으로 빼서 회색 · 흰 종이는 못 씀) -> 연기는 금종이.
def fx_shot_papercut():
    """탄: 붉은 종이 물방울 (머리 오른쪽) + 금종이 머리 · 구멍 눈 + 뒤로 흩날리는 종이 꼬리 셋 (가운데에 아몬드 칼 구멍) · 소용돌이 칼 선."""
    reset()
    line([(-0.15, 0.12), (-0.62, 0.24), (-1.05, 0.24), (-1.36, 0.14)], [0.22, 0.15, 0.08, 0.0])
    line([(-0.15, -0.12), (-0.62, -0.24), (-1.05, -0.24), (-1.36, -0.14)], [0.22, 0.15, 0.08, 0.0])
    line([(-0.15, 0.0), (-0.80, 0.0), (-1.70, 0.0)], [0.30, 0.16, 0.0])
    fill([(1.05, 0.0, 1), (0.80, 0.22), (0.40, 0.32), (0.0, 0.30), (-0.30, 0.18), (-0.42, 0.0), (-0.30, -0.18),
          (0.0, -0.30), (0.40, -0.32), (0.80, -0.22)])
    fill([(0.96, 0.0, 1), (0.76, 0.15), (0.52, 0.21), (0.33, 0.13), (0.28, 0.0), (0.33, -0.13), (0.52, -0.21),
          (0.76, -0.15)], GOLD)
    swirl((-0.02, 0.0), 0.19, 1.4, 0.055, 90, cw=True)
    almond((-0.74, 0.0), 0.34, 0.07)


def fx_beam_papercut():
    """광선 한 토막: 붉은 종이 띠 + 가운데 금종이 심 + 위아래 톱니 (锯齿) 세모 구멍 줄. 좌우 끝은 곧게 (무늬 주기 0.25 로 이어 붙음)."""
    reset()
    X = 2.0
    poly([(-X, -0.45), (X, -0.45), (X, 0.45), (-X, 0.45)])
    poly([(-X, -0.13), (X, -0.13), (X, 0.13), (-X, 0.13)], GOLD)
    for s in (1, -1):
        for i in range(16):
            x = -X + 0.125 + 0.25 * i
            poly([(x - 0.085, s * 0.36), (x + 0.085, s * 0.36), (x, s * 0.20)], HOLE)


def fx_boom_papercut():
    """폭발: 바람개비처럼 휜 붉은 불 혀 열 + 사이 금종이 짧은 혀 + 붉은 둥근 판 (구멍 고리 · 초승달 칼 자국) + 금 꽃 심 (团花)."""
    reset()
    c = (0.0, 0.0)
    for i in range(10):
        _flame(c, 0.50, 0.86, i * 36 + 18, 26, 22, hx=GOLD)
    for i in range(10):
        _flame(c, 0.50, 1.12, i * 36, 32, 30)
    disc(c, 0.62, n=40)
    ring(c, 0.47, 0.055, n=36)
    for i in range(10):
        a = i * 36 + 18
        crescent((math.cos(math.radians(a)) * 0.555, math.sin(math.radians(a)) * 0.555), 0.045, a, 0.02)
    disc(c, 0.34, GOLD, n=28)
    for i in range(6):
        teardrop(c, 0.13, 0.29, 90 + 60 * i, 0.10)
    disc(c, 0.08, HOLE, n=12)


def fx_smoke_papercut():
    """연기 덩이: 금종이 구름 (둥근 혹 넷이 이어진 한 장) + 혹마다 감기는 云纹 칼 선."""
    reset()
    lobes = (((0.0, 0.20), 0.42, 200, True), ((-0.38, -0.10), 0.34, 340, False), ((0.38, -0.12), 0.32, 160, True),
             ((0.0, -0.28), 0.30, 270, False))
    for cc, r, a0, cw in lobes:
        disc(cc, r, GOLD, n=28)
    for cc, r, a0, cw in lobes:
        swirl(cc, r * 0.72, 1.4, r * 0.16, a0, cw=cw)


def fx_ring_papercut():
    """충격파 고리: 붉은 종이 가는 테 + 바깥 톱니 술 (锯齿) 서른둘, 가운데는 비어 있음."""
    reset()
    R, W = 0.90, 0.08
    ring((0, 0), R, W, hx=RED, n=48)
    for i in range(32):
        a = math.radians(i * 360 / 32)
        b = math.radians(360 / 32 * 0.42)
        r0 = R + W / 2 - 0.01
        poly([(math.cos(a - b) * r0, math.sin(a - b) * r0), (math.cos(a) * 1.0, math.sin(a) * 1.0),
              (math.cos(a + b) * r0, math.sin(a + b) * r0)])


WEAPONS.update({
    'fx_shot_papercut': (fx_shot_papercut, (0, 0), NAVY),
    'fx_beam_papercut': (fx_beam_papercut, (0, 0), NAVY),
    'fx_boom_papercut': (fx_boom_papercut, (0, 0), NAVY),
    'fx_smoke_papercut': (fx_smoke_papercut, (0, 0), NAVY),
    'fx_ring_papercut': (fx_ring_papercut, (0, 0), NAVY),
})
