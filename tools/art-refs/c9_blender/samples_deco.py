"""c12 deco 샘플: 전동차 · 낙뢰탑 · 전투 나팔 · 폭격기 — 아르데코 포스터 (카상드르 · 크라이슬러) 식.

좌표: X = 앞(오른쪽), Z = 위. 모든 것은 XZ 평면의 납작한 면/띠, 카메라는 정옆.
그리는 순서 = 앞뒤 (나중에 부른 것이 앞). 테두리 선은 거의 없다: 면과 면이 맞닿는 납작한 판.
칠 = 색 하나 ('#rrggbb') 또는 G(띠, p0, p1): p0 -> p1 방향 계단 띠 (크롬 · 금).
점 목록의 (x, z, 1) 은 꺾인 점.
"""
import math, os
import bmesh
from rig import _link, NAVY
from style_deco import (flat, grad, BLACK, INK, CREAM, IVORY, GOLD_D, GOLD, GOLD_L, GOLD_W, TEAL_D, TEAL, TEAL_L,
                        CRIM_D, CRIM, CRIM_L, CH0, CH1, CH2, CH3, CH4, CHROME, GOLDS, CRIMS, TEALS)

BOARD = os.environ.get('C11_CUT') == 'board'   # 판 컷: 잔 것 덜고 덩어리 하나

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


class G:
    """계단 띠 칠: stops [(0~1, 색)], p0 -> p1 (지금 변환 안의 좌표)."""
    def __init__(self, stops, p0, p1, interp='CONSTANT'):
        self.stops, self.p0, self.p1, self.interp = stops, p0, p1, interp


def _mat(paint):
    if isinstance(paint, str):
        return flat(paint)
    return grad(paint.stops, _T(*paint.p0), _T(*paint.p1), paint.interp)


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


def _face(c, mat, y):
    bm = bmesh.new()
    vs, last = [], None
    for x, z in c:
        if last and abs(last[0] - x) + abs(last[1] - z) < 1e-6:
            continue
        vs.append(bm.verts.new((x, y, z))); last = (x, z)
    if len(vs) > 2 and abs(vs[0].co.x - vs[-1].co.x) + abs(vs[0].co.z - vs[-1].co.z) < 1e-6:
        bm.verts.remove(vs.pop())
    bm.faces.new(vs)
    return _link(bm, 'fig', mat, outline=False)


def _band(c, w, mat, y, closed):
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
    return _link(bm, 'band', mat, outline=False)


def _tc(pts, n, closed):
    return [(*_T(x, z), u) for x, z, u in curve(pts, n, closed)]


def fill(pts, paint, n=8, ol=None, w=0.02):
    c = _tc(pts, n, True)
    _face([(x, z) for x, z, _ in c], _mat(paint), _y())
    if ol:
        _band(c, w * _S(), _mat(ol), _y(), True)


def poly(pts, paint, ol=None, w=0.02):
    fill([(p[0], p[1], 1) for p in pts], paint, n=1, ol=ol, w=w)


def rect(x0, z0, x1, z1, paint, ol=None, w=0.02):
    poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], paint, ol=ol, w=w)


def line(pts, w, paint, n=8, closed=False):
    c = _tc(pts, n, closed)
    s = _S()
    ww = [v * s for v in w] if not isinstance(w, (int, float)) else w * s
    _band(c, ww, _mat(paint), _y(), closed)


def disc(c, r, paint, n=36, sq=1.0, a0=0.0, a1=360.0, ol=None, w=0.02):
    if a1 - a0 >= 359.9:
        pts = [(c[0] + math.cos(2 * math.pi * i / n) * r * sq, c[1] + math.sin(2 * math.pi * i / n) * r)
               for i in range(n)]
        fill(pts, paint, n=2, ol=ol, w=w)
    else:
        pts = [(c[0], c[1], 1)]
        k = max(3, int(n * (a1 - a0) / 360))
        for i in range(k + 1):
            a = math.radians(a0 + (a1 - a0) * i / k)
            pts.append((c[0] + math.cos(a) * r * sq, c[1] + math.sin(a) * r, 1))
        poly([(p[0], p[1]) for p in pts], paint, ol=ol, w=w)


def arc(c, r, a0, a1, wd, paint, n=24, sq=1.0):
    pts = [(c[0] + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r * sq,
            c[1] + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(n + 1)]
    line([(x, z, 1) for x, z in pts], wd, paint, n=1)


def Gv(stops, z0, z1, x=0.0):
    """세로 (아래 z0 -> 위 z1) 계단 띠."""
    return G(stops, (x, z0), (x, z1))


def Gh(stops, x0, x1, z=0.0):
    return G(stops, (x0, z), (x1, z))


# ===================================================================== 전동차 (유선형 세 칸)
def _car(lead=True, pant=True, stripes_back=0.0, dim=False):
    """옆모습 한 칸 (앞 +X). 바닥 z 0.16, 지붕 z 0.96. lead = 물방울 코."""
    z0, z1 = 0.16, 0.96
    # 바퀴 (치마 아래 반쯤)
    for wx in (-0.72, 0.58):
        for dx in (-0.16, 0.16):
            disc((wx + dx, 0.15), 0.115, CH0, n=20)
            disc((wx + dx, 0.15), 0.06, Gv(CHROME, 0.09, 0.21), n=16)
    # 판토그래프 (마름모, 지붕 위) + 닿는 곳 불꽃
    if pant:
        line([(0.05, 0.96, 1), (-0.20, 1.18, 1), (0.05, 1.40, 1), (0.30, 1.18, 1)], 0.04, CH2, n=1, closed=True)
        line([(-0.22, 1.42, 1), (0.32, 1.42, 1)], 0.05, CH3, n=1)
        if not BOARD:
            for a in range(8):
                ang = math.radians(a * 45 + 22.5)
                L = 0.16 if a % 2 == 0 else 0.10
                line([(0.05, 1.45, 1), (0.05 + math.cos(ang) * L, 1.45 + math.sin(ang) * L, 1)],
                     [0.035, 0.0], GOLD_L, n=1)
    if lead:
        body = [(-1.10, z0, 1), (0.66, z0, 1), (1.00, 0.21), (1.19, 0.40), (1.17, 0.60), (1.00, 0.80), (0.70, 0.93),
                (0.36, z1, 1), (-1.10, z1, 1)]
    else:
        body = [(-1.10, z0, 1), (1.02, z0, 1), (1.10, 0.26), (1.10, 0.86), (1.02, z1, 1), (-1.02, z1, 1),
                (-1.10, 0.86), (-1.10, 0.26)]
    # 지붕 크롬 (몸 위로 살짝)
    roof = [(-1.06, 0.80, 1), (0.36, 0.80, 1), (0.36, 1.02, 1), (-1.06, 1.02, 1)] if lead else \
        [(-1.02, 0.80, 1), (1.02, 0.80, 1), (1.02, 1.02, 1), (-1.02, 1.02, 1)]
    fill(roof, Gv([(0, CH1), (0.4, CH3), (0.75, CH4)], 0.80, 1.02), n=1)
    # 몸 (진홍 계단 띠)
    fill(body, Gv([(0, CRIM_D), (0.4, CRIM)] if dim else CRIMS, z0, z1), n=10)
    # 크림 창 띠 + 검은 창
    if lead:
        band = [(-1.10, 0.52, 1), (0.98, 0.52), (1.13, 0.62), (1.00, 0.78), (0.76, 0.86), (-1.10, 0.86, 1)]
    else:
        band = [(-1.10, 0.52, 1), (1.10, 0.52, 1), (1.10, 0.86, 1), (-1.10, 0.86, 1)]
    fill(band, '#cfc4a8' if dim else CREAM, n=6)
    nwin = 4 if lead else 5
    x = -0.98
    for i in range(nwin):
        rect(x, 0.59, x + 0.27, 0.80, BLACK)
        x += 0.36
    if lead:
        poly([(0.56, 0.59), (0.98, 0.59), (1.04, 0.64), (0.92, 0.75), (0.72, 0.81), (0.56, 0.81)], BLACK)
    # 치마 (검정) + 속도 줄 (금 셋)
    if lead:
        fill([(-1.10, z0, 1), (0.66, z0, 1), (1.00, 0.21), (1.08, 0.27, 1), (-1.10, 0.27, 1)], BLACK, n=4)
    else:
        rect(-1.10, z0, 1.10, 0.27, BLACK)
    for k, z in enumerate((0.33, 0.39, 0.45)):
        xe = (1.165 - 0.006 * k) if lead else 1.10
        line([(-1.10 - stripes_back * (1 - 0.18 * k), z, 1), (xe, z, 1)],
             [0.0, 0.03] if stripes_back else 0.03, GOLD_L if k != 1 else GOLD, n=1)
    if lead:
        # 코: 크롬 콧날 (계단 셋) + 금 전조등
        for k in range(3):
            line([(1.02 + 0.03 * k, 0.24 + 0.05 * k), (1.12 + 0.02 * k, 0.33 + 0.05 * k)], 0.022, CH3, n=1)
        disc((1.10, 0.52), 0.065, GOLD_W, n=20)
        disc((1.10, 0.52), 0.035, GOLD, n=12)


def arm_c_tram():
    reset()
    # 원근: 뒤 칸일수록 작고 높게 (멀어지는 선로), 앞 칸이 거의 다 가림
    if not BOARD:
        line([(-3.0, 0.40), (-2.1, 0.22), (-0.9, 0.035), (1.45, 0.02, 1)], [0.010, 0.022, 0.045, 0.05], CH2, n=10)
        # 가공선 (금 한 줄)
        line([(-3.0, 1.64, 1), (1.40, 1.42, 1)], [0.008, 0.016], GOLD, n=1)
    cars = [(-1.30, 0.20, 0.80)] if BOARD else [(-2.18, 0.36, 0.64), (-1.30, 0.20, 0.80)]
    for dx, dz, s in cars:
        with xf(dx, dz, s):
            _car(lead=False, pant=False, dim=True)
    _car(lead=True)


# ===================================================================== 낙뢰탑 (크라이슬러 왕관 + 벼락)
def _bolt():
    """오른쪽 벼락: 탑 끝에서 바깥 아래로 꺾여 내려감."""
    P = [(0.10, 3.02), (0.78, 2.52), (0.56, 2.44), (1.16, 1.86), (0.94, 1.78), (1.46, 1.06),
         (0.70, 1.70), (0.92, 1.78), (0.34, 2.30), (0.56, 2.38)]
    poly(P, G(GOLDS, (0.62, 1.95), (0.92, 2.25)))


def arm_bolttower():
    reset()
    for m in (False, True):
        with xf(mirror=m):
            _bolt()
    # 기단 셋 (지구라트): 청록 바탕 + 크롬 기둥 + 검은 창 줄 + 금 갓 띠
    tiers = [(0.74, 0.00, 0.52), (0.58, 0.52, 1.02), (0.44, 1.02, 1.46)]
    for t, (hw, za, zb) in enumerate(tiers):
        rect(-hw, za, hw, zb, Gv(TEALS, za, zb))
        npil = 5 if BOARD else 7
        for i in range(npil):
            cx = -hw + (i + 0.5) * (2 * hw / npil)
            pw = 2 * hw / npil * 0.34
            rect(cx - pw / 2, za, cx + pw / 2, zb - 0.06, Gh([(0, CH3), (0.5, CH2), (0.75, CH1)], cx - pw / 2, cx + pw / 2))
            if not BOARD and i < npil - 1:
                gx = cx + hw / npil
                for k in range(3):
                    zz = za + 0.07 + k * (zb - za - 0.1) / 3
                    rect(gx - 0.025, zz, gx + 0.025, zz + (zb - za) / 3 * 0.55, BLACK)
        rect(-hw - 0.03, zb - 0.06, hw + 0.03, zb, GOLD_L)
    # 왕관: 겹 아치 넷 (크라이슬러): 위 (작고 뒤) 부터 그려 아래 아치가 앞을 가림, 위 아치는 초승달로 보임
    arches = [(0.44 - k * 0.075, 1.50 + k * 0.27) for k in range(4)]
    for k in range(3, -1, -1):
        r, cz = arches[k]
        rect(-r, cz - 0.30, r, cz, Gh([(0, CH3), (0.5, CH2), (0.8, CH1)], -r, r))
        disc((0.0, cz), r, Gv(CHROME, cz, cz + r), a0=0, a1=180, n=48)
        nt = 7 if BOARD else 9
        for j in range(nt):
            a = math.pi * (j + 0.5) / nt
            d = math.pi / nt * 0.30
            r0, r1 = r * (0.40 if k == 0 else 0.64), r * 0.92
            poly([(math.cos(a - d) * r0, cz + math.sin(a - d) * r0),
                  (math.cos(a) * r1, cz + math.sin(a) * r1),
                  (math.cos(a + d) * r0, cz + math.sin(a + d) * r0)], BLACK)
        line([(-r, cz, 1), (r, cz, 1)], 0.035, GOLD_L, n=1)
    # 첨탑 (바늘) + 금 별
    poly([(-0.08, 2.40), (0.08, 2.40), (0.0, 3.02)], Gh([(0, CH4), (0.5, CH2), (0.75, CH1)], -0.08, 0.08))
    for a in range(8):
        ang = math.radians(a * 45 + 90)
        L = 0.17 if a % 2 == 0 else 0.09
        poly([(math.cos(ang + 1.2) * 0.03, 3.04 + math.sin(ang + 1.2) * 0.03),
              (math.cos(ang) * L, 3.04 + math.sin(ang) * L),
              (math.cos(ang - 1.2) * 0.03, 3.04 + math.sin(ang - 1.2) * 0.03)], GOLD_W)
    disc((0.0, 3.04), 0.045, GOLD_L, n=16)


# ===================================================================== 전투 나팔 (곧은 전령 나팔 + 깃발 + 소리 부채)
def arm_s_trumpet():
    reset()
    ang = 16.0
    sa, ca = math.sin(math.radians(ang)), math.cos(math.radians(ang))
    R = lambda x, z: (x * ca - z * sa, x * sa + z * ca)
    # 깃발 (나팔에 매달려 곧게 드리움): 검정 + 금 테 + 계단 끝 + 금 해살 문장
    x0, x1 = -0.62, 0.28
    a, b = R(x0, -0.05), R(x1, -0.05)
    bot = -0.62
    cx = (a[0] + b[0]) / 2
    hw = (b[0] - a[0]) / 2
    flag = [a, b, (b[0], bot), (cx + hw * 0.62, bot), (cx + hw * 0.62, bot - 0.12), (cx + hw * 0.26, bot - 0.12),
            (cx + hw * 0.26, bot - 0.24), (cx, bot - 0.34), (cx - hw * 0.26, bot - 0.24), (cx - hw * 0.26, bot - 0.12),
            (cx - hw * 0.62, bot - 0.12), (cx - hw * 0.62, bot), (a[0], bot)]
    poly(flag, Gv([(0, CRIM_D), (0.5, CRIM)], bot - 0.34, a[1]))
    ins = 0.045
    inner = [(p[0] + (ins if p[0] < cx else -ins), p[1] + (ins if p[1] < -0.3 else -ins)) for p in flag]
    line([(p[0], p[1], 1) for p in inner], 0.022, GOLD_L, n=1, closed=True)
    ez = (a[1] + bot) / 2 + 0.02
    disc((cx, ez - 0.08), 0.20, GOLD, a0=0, a1=180, n=32)
    disc((cx, ez - 0.08), 0.10, CRIM_D, a0=0, a1=180, n=24)
    for j in range(7):
        t = math.pi * (j + 0.5) / 7
        line([(cx + math.cos(t) * 0.12, ez - 0.08 + math.sin(t) * 0.12, 1),
              (cx + math.cos(t) * 0.18, ez - 0.08 + math.sin(t) * 0.18, 1)], 0.02, CRIM_D, n=1)
    rect(cx - 0.22, ez - 0.12, cx + 0.22, ez - 0.085, GOLD)
    with xf(0, 0, 1, ang):
        # 소리 부채 (계단 호): 청록 · 크림 · 청록
        ns = 2 if BOARD else 3
        cols = [TEAL_L, CREAM, TEAL]
        for k in range(ns):
            r = 0.30 + k * 0.24
            arc((1.40, 0.0), r + 0.08, -48 + k * 4, 48 - k * 4, 0.10, cols[k], n=20)
        # 관 (금 띠: 관을 가로질러 계단)
        line([(-1.30, 0.0, 1), (0.70, 0.0, 1)], 0.11, G(GOLDS, (0, -0.055), (0, 0.055)), n=1)
        # 입대
        poly([(-1.46, 0.075), (-1.30, 0.03), (-1.30, -0.03), (-1.46, -0.075)], G(GOLDS, (0, -0.075), (0, 0.075)))
        # 마디 (크롬 고리) · 마름모 손잡이
        for x in (-0.95, -0.05, 0.55):
            rect(x - 0.04, -0.09, x + 0.04, 0.09, Gv([(0, CH1), (0.5, CH3), (0.8, CH4)], -0.09, 0.09))
        poly([(-0.50, 0.0), (-0.42, 0.10), (-0.34, 0.0), (-0.42, -0.10)], G(GOLDS, (-0.42, -0.10), (-0.42, 0.10)))
        # 나팔꽃 (벨): 계단 금, 앞 테두리 밝은 금
        bell = [(0.60, 0.055), (0.92, 0.11), (1.14, 0.25), (1.27, 0.44), (1.33, 0.56, 1), (1.38, 0.56, 1),
                (1.38, -0.56, 1), (1.33, -0.56, 1), (1.27, -0.44), (1.14, -0.25), (0.92, -0.11), (0.60, -0.055)]
        fill(bell, G(GOLDS, (0, -0.56), (0, 0.56)), n=8)
        for x, h in ((1.04, 0.17), (1.20, 0.33)):
            line([(x, -h, 1), (x, h, 1)], 0.022, GOLD_D, n=1)
        line([(1.37, -0.56, 1), (1.37, 0.56, 1)], 0.05, GOLD_W, n=1)


# ===================================================================== 폭격기 (위에서 본 네 발 폭격기 + 폭탄 여덟)
def _bomb(c, s):
    x, z = c
    fill([(x, z - 0.16 * s), (x + 0.055 * s, z - 0.06 * s), (x + 0.055 * s, z + 0.06 * s, 1),
          (x - 0.055 * s, z + 0.06 * s, 1), (x - 0.055 * s, z - 0.06 * s)], G(GOLDS, (x - 0.06 * s, z), (x + 0.06 * s, z + 0.02 * s)), n=4)
    poly([(x - 0.08 * s, z + 0.12 * s), (x + 0.08 * s, z + 0.12 * s), (x + 0.04 * s, z + 0.05 * s),
          (x - 0.04 * s, z + 0.05 * s)], BLACK)


def arm_a_bomber():
    reset()
    # 폭탄 여덟: 꼬리 뒤로 V 자로 떨어지며 작아짐
    for i in range(2 if BOARD else 4):
        for m in (-1, 1):
            s = (1.5 if BOARD else 1.15) - i * 0.17
            _bomb((m * (0.20 + i * 0.25), (-1.50 if BOARD else -1.55) - i * 0.26), s)
    for m in (False, True):
        with xf(mirror=m):
            # 꼬리 날개
            poly([(0.06, -0.98), (0.64, -1.06), (0.66, -1.20), (0.06, -1.24)], IVORY)
            rect(0.60, -1.24, 0.66, -1.02, BLACK)
            # 주날개 (상아) + 검은 속도 줄 셋 + 끝 금
            wing = [(0.10, 0.44), (1.66, 0.22), (1.74, 0.12), (1.70, 0.00), (0.10, -0.20)]
            poly(wing, IVORY)
            for k in range(3):
                z0 = 0.36 - k * 0.07
                line([(0.20, z0 - 0.005 * k, 1), (1.30 - 0.18 * k, z0 - 0.17 - 0.012 * k + 0.035 * k, 1)],
                     [0.035, 0.010], BLACK, n=1)
            poly([(1.66, 0.22), (1.74, 0.12), (1.70, 0.00), (1.60, 0.01), (1.62, 0.20)], GOLD)
            # 엔진 둘 (크롬 물방울) + 프로펠러
            for ex in (0.58, 1.12):
                fill([(ex, 0.74), (ex + 0.085, 0.60), (ex + 0.075, 0.0), (ex, -0.32), (ex - 0.075, 0.0),
                      (ex - 0.085, 0.60)], Gh([(0, CH4), (0.32, CH3), (0.55, CH1), (0.80, CH0)], ex - 0.085, ex + 0.085), n=6)
                line([(ex - 0.30, 0.80, 1), (ex + 0.30, 0.80, 1)], [0.03, 0.03], GOLD_L, n=1)
                disc((ex, 0.80), 0.045, GOLD_W, n=12)
    # 몸통 (크롬 원통 띠) + 검은 유리 코 + 금 셰브런
    body = [(0.0, 1.34), (0.13, 1.12), (0.18, 0.60), (0.15, -0.40), (0.06, -1.20), (0.0, -1.30, 1),
            (-0.06, -1.20), (-0.15, -0.40), (-0.18, 0.60), (-0.13, 1.12)]
    fill(body, Gh([(0, CH4), (0.28, CH3), (0.50, CH2), (0.70, CH1), (0.86, CH0)], -0.18, 0.18), n=6)
    fill([(0.0, 1.34), (0.11, 1.16), (0.0, 1.06), (-0.11, 1.16)], BLACK, n=3)
    for k in range(3):
        z = 0.30 - k * 0.11
        line([(-0.16, z - 0.10, 1), (0.0, z, 1), (0.16, z - 0.10, 1)], 0.04, GOLD_L if k != 1 else GOLD, n=1)
    # 꼬리 지느러미 (위에서 본 두 장)
    for m in (-1, 1):
        rect(m * 0.30 - 0.025, -1.30, m * 0.30 + 0.025, -0.98, BLACK)


WEAPONS = {
    'arm_c_tram': (arm_c_tram, (0, 0), NAVY),
    'arm_bolttower': (arm_bolttower, (0, 0), NAVY),
    'arm_s_trumpet': (arm_s_trumpet, (0, 0), NAVY),
    'arm_a_bomber': (arm_a_bomber, (0, 0), NAVY),
}
