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



# ===================================================================== 25종 배정 (12-05): 기계 · 재즈 여섯
# 주색을 나눔: 공습 = 검정 + 크림 · 진홍 꼬리, 축전탑 = 검은 기둥 + 금 감은 줄, 장갑차 = 청록,
# 발진기 = 진홍 바이올린, 음향 포 = 크림/검정 해살 스피커, 십자 칼날 = 크롬 별 + 청록 심

# --------------------------------------------------------------------- 공습 (옆에서 본 내리꽂는 유선형 전투기 + 폭탄 줄)
def _plane(full=True):
    # 날개 (아래로 비친 후퇴익, 크림 + 금 앞전)
    poly([(0.46, -0.08), (-0.12, -0.10), (-0.62, -0.66), (-0.36, -0.70)], Gv([(0, '#d9cfb4'), (0.5, CREAM)], -0.70, -0.08))
    line([(0.46, -0.08, 1), (-0.36, -0.70, 1)], 0.05, GOLD_L, n=1)
    # 수평 꼬리
    poly([(-0.86, 0.0), (-1.10, 0.0), (-1.30, -0.22), (-1.14, -0.24)], CREAM)
    # 몸통: 검은 물방울 (위 크롬 띠 한 줄)
    body = [(1.18, 0.0), (1.02, 0.17), (0.56, 0.25), (-0.20, 0.21), (-1.06, 0.09), (-1.28, 0.03, 1),
            (-1.10, -0.05), (-0.20, -0.15), (0.56, -0.19), (1.02, -0.14)]
    fill(body, BLACK, n=6)
    line([(0.98, 0.10), (0.40, 0.17), (-0.40, 0.13), (-1.04, 0.05)], [0.03, 0.035, 0.03, 0.0], CH3, n=6)
    # 엔진 덮개 (크롬 계단) + 프로펠러 원판 (흐린 금 타원)
    fill([(1.18, 0.0), (1.02, 0.17), (0.80, 0.22, 1), (0.80, -0.18, 1), (1.02, -0.14)],
         Gv(CHROME, -0.18, 0.22), n=6)
    for k in range(3):
        line([(0.86 + k * 0.07, -0.16), (0.86 + k * 0.07, 0.19)], 0.018, CH0, n=1)
    disc((1.24, 0.0), 0.42, Gh([(0, GOLD_D), (0.5, GOLD_L)], 1.18, 1.30), sq=0.13, n=28)
    disc((1.24, 0.0), 0.06, GOLD_W, n=12)
    # 조종석 (청록 유리 계단 셋)
    for k in range(3):
        x0 = 0.18 + k * 0.13
        poly([(x0, 0.22 - k * 0.0), (x0 + 0.12, 0.24), (x0 + 0.12, 0.34 - 0.02 * k), (x0 + 0.02, 0.33 - 0.02 * k)],
             TEAL_L if k == 1 else TEAL)
    # 수직 꼬리 (진홍) + 금 줄
    poly([(-0.78, 0.10), (-1.20, 0.05), (-1.34, 0.50), (-1.14, 0.52)], Gv(CRIMS, 0.05, 0.52))
    line([(-0.86, 0.12, 1), (-1.18, 0.50, 1)], 0.03, GOLD_L, n=1)
    if full:   # 몸 옆 진홍 화살 줄
        poly([(0.62, -0.02), (-0.70, -0.02), (-0.80, -0.09), (0.70, -0.09)], CRIM)


def arm_airstrike():
    reset()
    ang = -20.0
    # 속도 줄 (금 셋, 꼬리 뒤로)
    with xf(0.0, 0.0, 1.0, ang):
        for k, (z, L) in enumerate(((0.32, 1.1), (0.05, 1.5), (-0.24, 1.0))):
            if BOARD and k != 1:
                continue
            line([(-1.30 - L, z, 1), (-1.28, z, 1)], [0.0, 0.05], GOLD_L if k != 1 else GOLD, n=1)
        if not BOARD:   # 뒤 편대 둘
            for dx, dz, s in ((-0.70, 1.00, 0.42), (0.40, 1.24, 0.34)):
                with xf(dx, dz, s):
                    _plane(full=False)
        _plane(full=True)
    # 폭탄 줄 (내리꽂는 길 아래로)
    nb = 2 if BOARD else 4
    for i in range(nb):
        x, z = 0.30 - i * 0.40, -0.80 - i * 0.16
        s = (1.6 if BOARD else 1.3) - i * 0.18
        fill([(x, z - 0.16 * s), (x + 0.055 * s, z - 0.06 * s), (x + 0.055 * s, z + 0.06 * s, 1),
              (x - 0.055 * s, z + 0.06 * s, 1), (x - 0.055 * s, z - 0.06 * s)],
             G(GOLDS, (x - 0.06 * s, z), (x + 0.06 * s, z + 0.02 * s)), n=4)
        poly([(x - 0.08 * s, z + 0.12 * s), (x + 0.08 * s, z + 0.12 * s), (x + 0.04 * s, z + 0.05 * s),
              (x - 0.04 * s, z + 0.05 * s)], CRIM)


# --------------------------------------------------------------------- 축전탑 (테슬라 코일: 계단 받침 · 금 감은 검은 기둥 · 크롬 고리 + 번개 둘)
def _zig(p0, p1, k, amp, w, paint, seed=1):
    import random
    r = random.Random(seed)
    pts = [(p0[0], p0[1], 1)]
    for i in range(1, k):
        t = i / k
        x = p0[0] + (p1[0] - p0[0]) * t
        z = p0[1] + (p1[1] - p0[1]) * t + (amp if i % 2 else -amp) * (0.7 + 0.3 * r.random())
        pts.append((x, z, 1))
    pts.append((p1[0], p1[1], 1))
    line(pts, [w] + [w * 0.8] * (k - 1) + [0.0], paint, n=1)


def arm_t_battery():
    reset()
    # 번개 둘 (고리에서 양옆 아래로)
    for m in (-1, 1):
        L = 1.05 if BOARD else 1.35
        _zig((m * 0.62, 2.10), (m * L, 1.86 if BOARD else 0.90), 4 if BOARD else 5, 0.09, 0.11 if BOARD else 0.07,
             TEAL_L, seed=3 + m)
        if not BOARD:
            _zig((m * 0.55, 2.16), (m * 1.25, 1.70), 4, 0.07, 0.045, CREAM, seed=7 + m)
    # 받침 (계단 셋: 검정 + 금 갓)
    for k, (hw, z0, z1) in enumerate(((0.62, 0.0, 0.14), (0.50, 0.14, 0.28), (0.38, 0.28, 0.40))):
        rect(-hw, z0, hw, z1, Gv([(0, BLACK), (0.6, INK)], z0, z1))
        rect(-hw, z1 - 0.03, hw, z1, GOLD_L if k != 1 else GOLD)
    # 기둥: 검정 원통 (크롬 가장자리 띠) + 금 감은 줄 (고르게)
    zc0, zc1 = 0.40, 1.80
    rect(-0.26, zc0, 0.26, zc1, Gh([(0, CH2), (0.10, BLACK), (0.80, INK), (0.92, CH1)], -0.26, 0.26))
    nw = 8 if BOARD else 13
    for i in range(nw):
        z = zc0 + 0.08 + i * (zc1 - zc0 - 0.16) / (nw - 1)
        line([(-0.26, z - 0.02, 1), (0.26, z + 0.02, 1)], 0.045 if BOARD else 0.035, G(GOLDS, (-0.26, z), (0.26, z)), n=1)
    rect(-0.32, zc1 - 0.04, 0.32, zc1 + 0.04, GOLD)
    # 목 (크롬 계단)
    rect(-0.10, zc1 + 0.04, 0.10, 1.96, Gh([(0, CH4), (0.5, CH2), (0.8, CH1)], -0.10, 0.10))
    # 크롬 고리 (납작한 도넛, 옆에서): 위아래 계단 띠
    fill([(math.cos(2 * math.pi * i / 40) * 0.68, 2.10 + math.sin(2 * math.pi * i / 40) * 0.18) for i in range(40)],
         Gv(CHROME, 1.92, 2.28), n=2)
    line([(-0.60, 2.10, 1), (0.60, 2.10, 1)], 0.03, GOLD_L, n=1)
    # 꼭대기 금 별
    for a in range(8):
        ang = math.radians(a * 45 + 90)
        L = 0.16 if a % 2 == 0 else 0.08
        poly([(math.cos(ang + 1.2) * 0.03, 2.36 + math.sin(ang + 1.2) * 0.03),
              (math.cos(ang) * L, 2.36 + math.sin(ang) * L),
              (math.cos(ang - 1.2) * 0.03, 2.36 + math.sin(ang - 1.2) * 0.03)], GOLD_W)
    disc((0.0, 2.36), 0.04, GOLD_L, n=12)


# --------------------------------------------------------------------- 수송 장갑차 (유선형 물방울 버스, 청록 + 크롬 속도 줄)
def arm_c_bus():
    reset()
    if not BOARD:
        line([(-2.0, 0.02, 1), (1.60, 0.02, 1)], [0.01, 0.04], CH2, n=1)
        for k, z in enumerate((0.30, 0.48, 0.66)):
            line([(-2.3 + k * 0.15, z, 1), (-1.55, z, 1)], [0.0, 0.035], GOLD_L if k != 1 else GOLD, n=1)
    # 바퀴 (치마에 반쯤 가린 둘)
    for wx in (-0.86, 0.80):
        disc((wx, 0.16), 0.17, CH0, n=24)
        disc((wx, 0.16), 0.08, Gv(CHROME, 0.08, 0.24), n=16)
    # 몸: 앞 (오른쪽) 은 둥근 코, 뒤로 낮게 흘러내림
    body = [(-1.50, 0.22, 1), (1.20, 0.22, 1), (1.42, 0.30), (1.52, 0.52), (1.44, 0.80), (1.20, 1.00), (0.70, 1.08),
            (-0.20, 1.06), (-0.90, 0.96), (-1.36, 0.72), (-1.56, 0.42)]
    fill(body, Gv(TEALS, 0.22, 1.08), n=8)
    # 장갑 창 (가는 검은 틈 줄) + 크림 창 띠
    band = [(-1.30, 0.62, 1), (1.30, 0.62), (1.42, 0.72), (1.30, 0.88), (1.10, 0.92), (-0.90, 0.86), (-1.30, 0.68)]
    fill(band, CREAM, n=6)
    x = -1.02
    nwin = 4 if BOARD else 7
    step = 2.20 / nwin
    for i in range(nwin):
        rect(x, 0.70, x + step * 0.62, 0.82, BLACK)
        x += step
    # 앞 유리 (검정 계단)
    poly([(1.16, 0.70), (1.36, 0.70), (1.30, 0.86), (1.14, 0.90)], BLACK)
    # 치마 (검정) + 크롬 속도 줄 셋 (차 몸을 가로지름)
    fill([(-1.50, 0.22, 1), (1.20, 0.22, 1), (1.42, 0.30), (1.46, 0.36, 1), (-1.54, 0.36, 1)], BLACK, n=4)
    for k, z in enumerate((0.42, 0.48, 0.54)):
        line([(-1.56 + 0.04 * k, z, 1), (1.50 - 0.01 * k, z, 1)], 0.025, CH3 if k != 1 else CH2, n=1)
    # 바퀴 덮개 (청록 반원 자국 위 금 테)
    for wx in (-0.86, 0.80):
        arc((wx, 0.22), 0.24, 0, 180, 0.04, GOLD_L, n=16)
    # 코 크롬 그릴 + 금 전조등
    for k in range(3):
        line([(1.36 + 0.03 * k, 0.34), (1.44 + 0.02 * k, 0.50)], 0.022, CH3, n=1)
    disc((1.47, 0.62), 0.07, GOLD_W, n=16)
    disc((1.47, 0.62), 0.035, GOLD, n=10)
    # 지붕 금 셰브런 (장갑 표식)
    for k in range(2 if BOARD else 3):
        xx = -0.10 + k * 0.20
        poly([(xx - 0.10, 0.94), (xx + 0.02, 0.94), (xx + 0.10, 1.00), (xx + 0.02, 1.06), (xx - 0.10, 1.06),
              (xx - 0.02, 1.00)], GOLD_L)


# --------------------------------------------------------------------- 고주파 발진기 (진홍 계단 바이올린 + 활 + 톱니 고주파)
def arm_s_violin():
    reset()
    with xf(0.0, 0.0, 1.0, -22.0):
        # 고주파 (톱니 파동, 바이올린 양옆으로)
        if not BOARD:
            for m in (-1, 1):
                for k in range(3):
                    x0 = m * (0.62 + k * 0.22)
                    pts = [(x0 + m * 0.04 * (i % 2), -0.40 + i * 0.13, 1) for i in range(8)]
                    line(pts, 0.03, (CREAM, GOLD_L, TEAL_L)[k], n=1)
        # 몸 (8 자, 진홍 계단 띠: 왼쪽 밝음)
        body = [(0.0, -0.98), (0.34, -0.92), (0.50, -0.70), (0.46, -0.44), (0.30, -0.28, 1), (0.30, -0.10, 1),
                (0.40, 0.02), (0.42, 0.26), (0.28, 0.42), (0.0, 0.46), (-0.28, 0.42), (-0.42, 0.26), (-0.40, 0.02),
                (-0.30, -0.10, 1), (-0.30, -0.28, 1), (-0.46, -0.44), (-0.50, -0.70), (-0.34, -0.92)]
        fill(body, Gh([(0, CRIM_L), (0.35, CRIM), (0.75, CRIM_D)], -0.50, 0.50), n=6, ol=GOLD, w=0.035)
        # f 구멍 (검정) · 받침 (금)
        if not BOARD:
            for m in (-1, 1):
                line([(m * 0.18, -0.10), (m * 0.14, -0.30), (m * 0.20, -0.50)], [0.0, 0.04, 0.0], BLACK, n=4)
        poly([(-0.18, -0.44), (0.18, -0.44), (0.12, -0.36), (-0.12, -0.36)], GOLD_L)
        # 지판 (검정) + 줄 (금)
        rect(-0.07, -0.30, 0.07, 1.08, BLACK)
        for k in range(4 if not BOARD else 2):
            xx = -0.045 + k * (0.09 / (3 if not BOARD else 1))
            line([(xx, -0.70, 1), (xx, 1.10, 1)], 0.012, GOLD_L, n=1)
        # 꼬리판 (검정)
        poly([(-0.09, -0.58), (0.09, -0.58), (0.06, -0.86), (-0.06, -0.86)], BLACK)
        # 줄감개 머리 (계단 두루마리: 검정 + 금)
        rect(-0.09, 1.08, 0.09, 1.36, Gh([(0, INK), (0.5, BLACK)], -0.09, 0.09))
        for k in range(2):
            rect(-0.17, 1.14 + k * 0.12, -0.09, 1.18 + k * 0.12, GOLD)
            rect(0.09, 1.14 + k * 0.12, 0.17, 1.18 + k * 0.12, GOLD)
        disc((0.0, 1.44), 0.10, Gv([(0, CRIM_D), (0.5, CRIM)], 1.34, 1.54), n=20)
        disc((0.0, 1.44), 0.045, GOLD_L, n=10)
    # 활 (비스듬히 가로지름: 크롬 막대 + 크림 털)
    a, b = (-1.00, -0.06), (0.94, 0.42)
    line([(a[0], a[1], 1), (b[0], b[1], 1)], 0.05 if BOARD else 0.035, Gv([(0, CH1), (0.5, CH3)], a[1], b[1]), n=1)
    line([(a[0] + 0.06, a[1] - 0.07, 1), (b[0] - 0.04, b[1] - 0.06, 1)], 0.02, CREAM, n=1)
    rect(a[0] - 0.04, a[1] - 0.10, a[0] + 0.08, a[1] + 0.03, GOLD)


# --------------------------------------------------------------------- 음향 포 (해살 스피커: 둥근 그릴 · 크롬 테 · 계단 받침 + 퍼지는 고리)
def arm_s_orchestra():
    reset()
    c, R = (0.0, 1.10), 0.78
    # 퍼지는 소리 고리 (크림 · 청록, 계단으로 끊김)
    rings = ((1.00, 0.06, TEAL_L),) if BOARD else ((1.02, 0.05, TEAL_L), (1.20, 0.04, CREAM), (1.36, 0.03, TEAL))
    for r, w, col in rings:
        for a0 in range(-60, 241, 60):
            arc(c, r, a0 + 8, a0 + 52, w, col, n=10)
    # 받침 (계단 둘, 검정 + 금 갓) + 목
    rect(-0.18, 0.12, 0.18, 0.40, Gh([(0, CH3), (0.5, CH2), (0.8, CH1)], -0.18, 0.18))
    for k, (hw, z0, z1) in enumerate(((0.66, 0.0, 0.12), (0.46, 0.12, 0.22))):
        rect(-hw, z0, hw, z1, BLACK)
        rect(-hw, z1 - 0.025, hw, z1, GOLD_L)
    # 크롬 테 (두 겹)
    disc(c, R + 0.10, Gv(CHROME, c[1] - R - 0.10, c[1] + R + 0.10), n=48)
    disc(c, R, BLACK, n=48)
    # 그릴: 금 천 위 가로 검은 살 (1930 년대 라디오 스피커 결) + 가운데 세로 크롬 지느러미 셋
    disc(c, R * 0.96, Gv([(0, GOLD_D), (0.3, GOLD), (0.7, GOLD_L)], c[1] - R, c[1] + R), n=48)
    nb = 7 if BOARD else 11
    for k in range(nb):
        z = c[1] - R * 0.86 + k * (R * 1.72) / (nb - 1)
        hw = math.sqrt(max(0.0, (R * 0.96) ** 2 - (z - c[1]) ** 2))
        if hw > 0.05:
            rect(c[0] - hw, z - 0.035, c[0] + hw, z + 0.035, BLACK)
    for k, (dx, h) in enumerate(((-0.17, 0.52), (0.0, 0.66), (0.17, 0.52))):
        rect(c[0] + dx - 0.055, c[1] - h, c[0] + dx + 0.055, c[1] + h,
             Gh([(0, CH4), (0.4, CH3), (0.75, CH1)], c[0] + dx - 0.055, c[0] + dx + 0.055))
    # 가운데 진홍 단추 (계단 둘)
    disc(c, 0.13, GOLD_L, n=24)
    disc(c, 0.09, Gv(CRIMS, c[1] - 0.09, c[1] + 0.09), n=20)


# --------------------------------------------------------------------- 십자 칼날 (나침 별 칼날: 크롬 넷 · 금 넷 · 청록 심)
def arm_sp_compass():
    reset()
    # 회전 자국 (금 호 넷, 칼끝 뒤로)
    if not BOARD:
        for k in range(4):
            a0 = 90 * k + 18
            arc((0.0, 0.0), 1.14, a0, a0 + 50, 0.03, GOLD, n=12)
            arc((0.0, 0.0), 1.24, a0 + 6, a0 + 36, 0.02, GOLD_D, n=10)
    # 짧은 금 칼날 넷 (사선)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        L, w = 0.70, 0.14
        tip = (math.cos(a) * L, math.sin(a) * L)
        l = (math.cos(a + math.pi / 2) * w, math.sin(a + math.pi / 2) * w)
        poly([(0, 0), (l[0], l[1]), tip], GOLD_L)
        poly([(0, 0), tip, (-l[0], -l[1])], GOLD_D)
    # 긴 크롬 칼날 넷 (갈고리처럼 한쪽으로 휘어 도는 결)
    for k in range(4):
        a = math.radians(90 * k)
        L, w = 1.10, 0.22
        ca, sa = math.cos(a), math.sin(a)
        R = lambda x, z: (x * ca - z * sa, x * sa + z * ca)
        poly([R(0, 0), R(0.30, w), R(L * 0.72, w * 0.55), R(L, 0.10)], Gh([(0, CH4), (0.6, CH3)], 0, L) if k % 2 == 0
             else Gv([(0, CH4), (0.6, CH3)], 0, L))
        poly([R(0, 0), R(L, 0.10), R(L * 0.60, -w * 0.45), R(0.26, -w)], CH1)
        line([R(0.14, 0.0), R(L * 0.92, 0.08)], 0.02, GOLD_L, n=1)
    # 심: 청록 원 + 금 테 + 검은 가는 십자
    disc((0, 0), 0.30, GOLD, n=32)
    disc((0, 0), 0.25, Gv(TEALS, -0.25, 0.25), n=32)
    disc((0, 0), 0.09, GOLD_W, n=16)
    if not BOARD:
        for k in range(8):
            a = math.radians(45 * k)
            line([(math.cos(a) * 0.12, math.sin(a) * 0.12, 1), (math.cos(a) * 0.22, math.sin(a) * 0.22, 1)], 0.02,
                 BLACK, n=1)


WEAPONS = {
    'arm_c_tram': (arm_c_tram, (0, 0), NAVY),
    'arm_bolttower': (arm_bolttower, (0, 0), NAVY),
    'arm_s_trumpet': (arm_s_trumpet, (0, 0), NAVY),
    'arm_a_bomber': (arm_a_bomber, (0, 0), NAVY),
    'arm_airstrike': (arm_airstrike, (0, 0), NAVY),
    'arm_t_battery': (arm_t_battery, (0, 0), NAVY),
    'arm_c_bus': (arm_c_bus, (0, 0), NAVY),
    'arm_s_violin': (arm_s_violin, (0, 0), NAVY),
    'arm_s_orchestra': (arm_s_orchestra, (0, 0), NAVY),
    'arm_sp_compass': (arm_sp_compass, (0, 0), NAVY),
}


# ===================================================================== 12-05 다시 배정: 아홉 (총 둘 · 기계 인간 · 소리 셋 · 광선 둘 · 정령)
# 주색 나눔: 기관단총 = 크롬 쇠 + 금 드럼 + 자단, 로봇 = 은 크롬 + 금 마디, 아크 건 = 청록 + 흰 번개,
# 색소폰 = 금 J + 청록 물결, 사이렌 = 진홍 쌍나팔, 마이크 = 크롬 알약 + 진홍 톱니 하울링,
# 탐조등 = 크림 빛기둥, 죽음의 광선 = 에메랄드 일직선, 번개 정령 = 금 날개 인물 + 상아 번개
ROSE_D, ROSE, ROSE_L = '#3e140e', '#6e2a18', '#9c4a2a'     # 자단 (총 나무)
ROSES = [(0.0, ROSE_D), (0.35, ROSE), (0.78, ROSE_L)]
EM_D, EM, EM_L = '#0b4a2c', '#1f9a58', '#7fe0a0'          # 에메랄드 (죽음의 광선)


def _sun(c, r0, r1, n, paint, rot=90.0, k=0.5, w=0.30):
    """해살 별: n 갈래 (긴 것 · 짧은 것 번갈아)."""
    for a in range(n):
        ang = math.radians(rot + a * 360 / n)
        L = r1 if a % 2 == 0 else r1 * k
        d = w * math.pi / n
        poly([(c[0] + math.cos(ang + d) * r0, c[1] + math.sin(ang + d) * r0),
              (c[0] + math.cos(ang) * L, c[1] + math.sin(ang) * L),
              (c[0] + math.cos(ang - d) * r0, c[1] + math.sin(ang - d) * r0)], paint)


def _bolt_path(p0, p1, k, amp, seed=1):
    import random
    r = random.Random(seed)
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    pts = [(p0[0], p0[1], 1)]
    for i in range(1, k):
        t = i / k
        o = (amp if i % 2 else -amp) * (0.6 + 0.4 * r.random())
        pts.append((p0[0] + dx * t + nx * o, p0[1] + dz * t + nz * o, 1))
    pts.append((p1[0], p1[1], 1))
    return pts


def _zbolt(p0, p1, k, amp, w, paint, core=None, seed=1):
    """번개 한 줄: 겉 (paint) + 가는 속 (core)."""
    P = _bolt_path(p0, p1, k, amp, seed)
    line(P, [w] * k + [w * 0.2], paint, n=1)
    if core:
        line(P, [w * 0.4] * k + [0.0], core, n=1)


# --------------------------------------------------------------------- 기관단총 (톰슨: 드럼 탄창 · 냉각 핀 · 앞 손잡이 + 쏟아지는 탄 부채)
def arm_smg():
    reset()
    mz = (1.34, 0.30)
    if not BOARD:
        # 탄 부채 (총구 앞으로 퍼지는 끊긴 줄)
        for k, a in enumerate((-9, -4.5, 0, 4.5, 9)):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            for j in range(3):
                d0 = 0.30 + j * 0.42 + (k % 2) * 0.14
                line([(mz[0] + ca * d0, mz[1] + sa * d0, 1), (mz[0] + ca * (d0 + 0.24), mz[1] + sa * (d0 + 0.24), 1)],
                     [0.0, 0.035], GOLD_L if (j + k) % 2 else CREAM, n=1)
        # 튀는 탄피 (금 네모 셋)
        for k, (x, z, d) in enumerate(((-0.02, 0.78, 20), (0.22, 0.98, -30), (-0.26, 1.04, 55))):
            with xf(x, z, 1.0, d):
                rect(-0.035, -0.07, 0.035, 0.07, Gh(GOLDS, -0.035, 0.035))
    _sun(mz, 0.05, 0.36 if BOARD else 0.30, 8, GOLD_L, rot=0, k=0.45, w=0.5)
    disc(mz, 0.08, GOLD_W, n=16)
    # 개머리 (자단, 계단 띠) + 크롬 개머리판
    stock = [(-0.36, 0.40, 1), (-1.22, 0.30), (-1.30, 0.28, 1), (-1.30, -0.10, 1), (-1.22, -0.10, 1), (-0.80, 0.06),
             (-0.44, 0.16, 1)]
    fill(stock, Gv(ROSES, -0.10, 0.40), n=6)
    rect(-1.34, -0.12, -1.27, 0.30, Gh([(0, CH1), (0.5, CH3)], -1.34, -1.27))
    if not BOARD:
        line([(-0.50, 0.33, 1), (-1.16, 0.25, 1)], 0.02, ROSE_L, n=1)
    # 권총 손잡이 (자단)
    fill([(-0.26, 0.18, 1), (-0.10, 0.18, 1), (-0.22, -0.30), (-0.30, -0.36, 1), (-0.44, -0.30, 1), (-0.36, -0.06)],
         Gh([(0, ROSE_L), (0.4, ROSE), (0.8, ROSE_D)], -0.44, -0.10), n=4)
    # 방아쇠울 (크롬)
    arc((-0.02, 0.17), 0.11, 180, 360, 0.03, CH2, n=12)
    line([(-0.02, 0.16, 1), (-0.05, 0.08, 1)], 0.025, GOLD, n=1)
    # 드럼 탄창 (금 계단 원 + 검은 고리 + 크롬 심)
    dc = (0.34, -0.12)
    disc(dc, 0.34, Gv(GOLDS, dc[1] - 0.34, dc[1] + 0.34), n=40)
    disc(dc, 0.25, BLACK, n=36)
    disc(dc, 0.22, Gv([(0, GOLD_D), (0.4, GOLD), (0.8, GOLD_L)], dc[1] - 0.22, dc[1] + 0.22), n=36)
    if not BOARD:
        for a in range(0, 360, 45):
            r = math.radians(a)
            line([(dc[0] + math.cos(r) * 0.10, dc[1] + math.sin(r) * 0.10, 1),
                  (dc[0] + math.cos(r) * 0.20, dc[1] + math.sin(r) * 0.20, 1)], 0.018, GOLD_D, n=1)
    disc(dc, 0.08, Gv(CHROME, dc[1] - 0.08, dc[1] + 0.08), n=20)
    # 몸통 (크롬 계단 띠: 위가 밝음)
    rx = [(-0.40, 0.16, 1), (0.42, 0.16, 1), (0.42, 0.40, 1), (0.10, 0.44, 1), (-0.36, 0.44, 1), (-0.40, 0.40, 1)]
    fill(rx, Gv([(0, CH1), (0.35, CH2), (0.7, CH3), (0.9, CH4)], 0.16, 0.44), n=1)
    rect(-0.30, 0.25, 0.30, 0.29, CH0)                       # 몸통 가로 홈
    disc((0.02, 0.47), 0.045, GOLD_L, n=12)                  # 장전 손잡이
    rect(-0.34, 0.44, -0.26, 0.52, CH2)                      # 가늠자
    # 총열 + 냉각 핀 + 보정기
    rect(0.40, 0.26, 1.18, 0.34, Gv([(0, CH1), (0.5, CH3), (0.8, CH4)], 0.26, 0.34))
    nf = 4 if BOARD else 8
    for i in range(nf):
        x = 0.46 + i * (0.36 / (nf - 1))
        rect(x - 0.016, 0.22, x + 0.016, 0.38, CH3 if i % 2 == 0 else CH2)
    rect(1.12, 0.23, 1.30, 0.37, Gv([(0, CH0), (0.5, CH1), (0.8, CH2)], 0.23, 0.37))
    for x in (1.17, 1.22):
        rect(x - 0.012, 0.32, x + 0.012, 0.37, BLACK)
    rect(1.06, 0.34, 1.10, 0.41, CH2)                        # 가늠쇠
    # 앞 손잡이 (자단 세로, 손가락 홈 계단)
    fill([(0.86, 0.26, 1), (1.02, 0.26, 1), (1.00, -0.18, 1), (0.92, -0.22, 1), (0.84, -0.18, 1)],
         Gh([(0, ROSE_L), (0.45, ROSE), (0.85, ROSE_D)], 0.84, 1.02), n=1)
    if not BOARD:
        for z in (0.12, 0.0, -0.10):
            rect(0.84, z - 0.012, 0.88, z + 0.012, ROSE_D)


# --------------------------------------------------------------------- 전투 로봇 (메트로폴리스 기계 인간: 은 크롬 · 금 마디 · 가슴 진홍 심)
def _limb(p0, p1, w0, w1, light_left=True):
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    st = [(0, CH4), (0.3, CH3), (0.62, CH2), (0.86, CH1)]
    if not light_left:
        st = [(0, CH1), (0.18, CH2), (0.45, CH3), (0.75, CH4)]
    mx, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    w = max(w0, w1)
    a, b = (mx + nx * w, mz + nz * w), (mx - nx * w, mz - nz * w)
    if (a[0] > b[0]) == light_left:
        a, b = b, a
    poly([(p0[0] + nx * w0, p0[1] + nz * w0), (p1[0] + nx * w1, p1[1] + nz * w1),
          (p1[0] - nx * w1, p1[1] - nz * w1), (p0[0] - nx * w0, p0[1] - nz * w0)], G(st, a, b))


def _joint(c, r):
    disc(c, r, Gv(GOLDS, c[1] - r, c[1] + r), n=16)


def arm_robot():
    reset()
    k = 1.25 if BOARD else 1.0     # 판 컷: 팔다리 굵게
    # 다리 (넓게 버팀): 넓적다리 · 무릎 금 · 정강이 · 각진 발
    for m, hip, knee, ank in ((-1, (-0.16, 1.32), (-0.26, 0.74), (-0.30, 0.14)),
                              (1, (0.16, 1.32), (0.26, 0.74), (0.30, 0.14))):
        _limb(hip, knee, 0.11 * k, 0.08 * k, m < 0)
        _limb(knee, ank, 0.085 * k, 0.06 * k, m < 0)
        _joint(knee, 0.085 * k)
        poly([(ank[0] - 0.08 * k, ank[1] + 0.04), (ank[0] + 0.08 * k, ank[1] + 0.04),
              (ank[0] + m * 0.20, 0.0), (ank[0] - m * 0.10, 0.0)], Gv(CHROME, 0.0, ank[1] + 0.04))
    # 왼팔 (내림)
    _limb((-0.42, 2.12), (-0.58, 1.62), 0.085 * k, 0.07 * k)
    _limb((-0.58, 1.62), (-0.60, 1.14), 0.07 * k, 0.06 * k)
    _joint((-0.58, 1.62), 0.07 * k)
    poly([(-0.68, 1.16), (-0.52, 1.16), (-0.54, 0.98), (-0.66, 0.96)], Gv(CHROME, 0.96, 1.16))
    # 오른팔 (주먹 듦)
    _limb((0.42, 2.12), (0.74, 1.74), 0.085 * k, 0.07 * k, False)
    _limb((0.74, 1.74), (0.86, 2.28), 0.07 * k, 0.065 * k, False)
    _joint((0.74, 1.74), 0.07 * k)
    poly([(0.76, 2.26), (0.96, 2.28), (0.96, 2.48), (0.78, 2.46)], Gv(CHROME, 2.26, 2.48))
    rect(0.76, 2.26, 0.96, 2.30, GOLD)
    # 골반 (뒤집힌 계단 사다리꼴) + 허리 고리 셋
    poly([(-0.30, 1.50), (0.30, 1.50), (0.22, 1.22), (0.0, 1.12), (-0.22, 1.22)],
         Gh([(0, CH4), (0.3, CH3), (0.6, CH2), (0.85, CH1)], -0.30, 0.30))
    for i in range(3):
        z = 1.52 + i * 0.07
        hw = 0.17 + i * 0.012
        rect(-hw, z, hw, z + 0.05, GOLD_L if i == 1 else CH3)
    # 몸통 (어깨 넓고 허리로 좁아짐)
    torso = [(-0.44, 2.24, 1), (0.44, 2.24, 1), (0.36, 2.02), (0.22, 1.73, 1), (-0.22, 1.73, 1), (-0.36, 2.02)]
    fill(torso, Gh([(0, CH4), (0.25, CH3), (0.55, CH2), (0.8, CH1)], -0.44, 0.44), n=4)
    # 가슴판 셰브런 (금) + 진홍 심 (자폭 핵)
    for i in range(3 if not BOARD else 2):
        z = 2.08 - i * 0.10
        line([(-0.30 + i * 0.04, z + 0.06, 1), (0.0, z - 0.04, 1), (0.30 - i * 0.04, z + 0.06, 1)], 0.03,
             GOLD_L if i != 1 else GOLD, n=1)
    disc((0.0, 1.86), 0.09, GOLD, n=20)
    disc((0.0, 1.86), 0.065, Gv(CRIMS, 1.80, 1.92), n=18)
    # 어깨 (금 테 둥근 갑)
    for m in (-1, 1):
        disc((m * 0.42, 2.16), 0.12 * k, Gv(CHROME, 2.04, 2.28), n=20, a0=0, a1=180)
        line([(m * 0.42 - 0.12 * k, 2.16, 1), (m * 0.42 + 0.12 * k, 2.16, 1)], 0.03, GOLD_L, n=1)
    # 목 (고리 셋)
    for i in range(3):
        rect(-0.07, 2.24 + i * 0.05, 0.07, 2.27 + i * 0.05, CH3 if i % 2 == 0 else GOLD)
    # 머리 (각진 투구 얼굴) + 가운데 볏 + 귀 고리
    head = [(0.0, 2.88), (0.14, 2.84), (0.19, 2.68), (0.16, 2.50), (0.08, 2.40, 1), (-0.08, 2.40, 1), (-0.16, 2.50),
            (-0.19, 2.68), (-0.14, 2.84)]
    fill(head, Gh([(0, CH4), (0.3, CH3), (0.6, CH2), (0.85, CH1)], -0.19, 0.19), n=5)
    line([(0.0, 2.92, 1), (0.0, 2.58, 1)], [0.05, 0.02], GOLD_L, n=1)
    for m in (-1, 1):
        disc((m * 0.19, 2.64), 0.05, GOLD, n=12)
        # 가는 아몬드 눈 (검은 틈)
        poly([(m * 0.03, 2.66), (m * 0.08, 2.69), (m * 0.13, 2.665), (m * 0.08, 2.65)], BLACK)
    rect(-0.04, 2.48, 0.04, 2.495, BLACK)


# --------------------------------------------------------------------- 아크 건 (청록 유선형 권총 + 번갯빛 무늬 + 넷으로 옮겨 가는 번개)
def arm_g_arc():
    reset()
    mz = (1.10, 0.36)
    if not BOARD:
        hops = [mz, (1.62, 0.70), (2.00, 0.30), (2.42, 0.62), (2.76, 0.22)]
        for i in range(4):
            _zbolt(hops[i], hops[i + 1], 4, 0.06, 0.07, TEAL_L, CH4, seed=11 + i)
        for i, h in enumerate(hops[1:]):
            _sun(h, 0.03, 0.15 - i * 0.012, 8, GOLD_W, rot=0, k=0.45, w=0.5)
    else:
        _zbolt(mz, (1.70, 0.52), 3, 0.07, 0.11, TEAL_L, CH4, seed=11)
    # 손잡이 (검정 + 청록 판 + 금 테)
    grip = [(-0.40, 0.22, 1), (-0.12, 0.22, 1), (-0.30, -0.34), (-0.40, -0.44, 1), (-0.60, -0.40, 1), (-0.54, -0.06)]
    fill(grip, BLACK, n=4)
    fill([(-0.36, 0.14, 1), (-0.20, 0.14, 1), (-0.34, -0.28), (-0.42, -0.36, 1), (-0.52, -0.34, 1), (-0.46, -0.06)],
         Gh([(0, TEAL_L), (0.4, TEAL), (0.8, TEAL_D)], -0.52, -0.20), n=4)
    if not BOARD:
        for k in range(3):
            line([(-0.46 + k * 0.03, -0.06 - k * 0.09, 1), (-0.30 + k * 0.012, -0.02 - k * 0.09, 1)], 0.018, GOLD, n=1)
    # 방아쇠울 (금)
    arc((0.02, 0.22), 0.12, 180, 360, 0.03, GOLD, n=12)
    # 몸통 (물방울 유선형: 뒤가 둥글고 크게, 청록 계단 띠)
    body = [(-0.74, 0.40), (-0.60, 0.58), (-0.20, 0.62), (0.40, 0.52), (0.52, 0.46, 1), (0.52, 0.24, 1),
            (-0.20, 0.20), (-0.60, 0.24)]
    fill(body, Gv(TEALS, 0.20, 0.62), n=6)
    # 몸통 번개 무늬 (금 지그재그 한 줄)
    line([(-0.62, 0.40, 1), (-0.36, 0.48, 1), (-0.26, 0.36, 1), (0.02, 0.48, 1), (0.10, 0.36, 1), (0.42, 0.42, 1)],
         0.045 if BOARD else 0.035, GOLD_L, n=1)
    # 꼬리 지느러미 (계단 셋, 크롬)
    for k in range(3):
        poly([(-0.66 + k * 0.10, 0.56), (-0.56 + k * 0.10, 0.56), (-0.66 + k * 0.08, 0.76 - k * 0.06),
              (-0.74 + k * 0.08, 0.76 - k * 0.06)], CH3 if k != 1 else CH2)
    # 총열 + 방열 원판 셋 (앞으로 작아지는 계단)
    rect(0.50, 0.32, 1.02, 0.40, Gv([(0, CH1), (0.5, CH3), (0.8, CH4)], 0.32, 0.40))
    for k, (x, h) in enumerate(((0.62, 0.20), (0.76, 0.16), (0.90, 0.12))):
        rect(x - 0.035, mz[1] - h, x + 0.035, mz[1] + h, Gv(CHROME, mz[1] - h, mz[1] + h))
    # 총구 공 (크롬 + 금 고리)
    disc(mz, 0.09, Gv(CHROME, mz[1] - 0.09, mz[1] + 0.09), n=20)
    arc(mz, 0.11, -70, 70, 0.025, GOLD_L, n=10)


# --------------------------------------------------------------------- 저음 공명기 (재즈 색소폰: 금 J 몸 · 진주 키 + 부드러운 청록 물결)
def arm_s_sax():
    reset()
    bell = (0.56, 0.26)
    # 소리 물결 (나팔 입에서 위로 고르게 퍼지는 매끈한 호)
    waves = ((0.40, 0.07, TEAL_L),) if BOARD else ((0.38, 0.06, TEAL_L), (0.60, 0.05, CREAM), (0.82, 0.045, TEAL))
    for r, w, col in waves:
        arc(bell, r, 18, 128, w, col, n=24)
    with xf(0.0, 0.0, 1.0, -8.0):
        # 몸 (목 -> 곧은 몸 -> U 굽이 -> 나팔목): 금 띠
        path = [(-0.52, 1.32), (-0.30, 1.36), (-0.14, 1.16), (-0.10, 0.60), (-0.06, 0.0), (-0.02, -0.44), (0.12, -0.66),
                (0.34, -0.70), (0.50, -0.50), (0.56, -0.12)]
        wd = [0.05, 0.06, 0.10, 0.15, 0.19, 0.24, 0.28, 0.30, 0.32, 0.36]
        line(path, wd, Gh([(0, GOLD_L), (0.3, GOLD), (0.65, GOLD_D)], -0.25, 0.40), n=8)
        # 나팔 (벌어진 입) + 밝은 테
        fill([(0.40, -0.16, 1), (0.39, 0.0), (0.33, 0.12), (0.22, 0.20), (0.14, 0.24, 1), (0.98, 0.24, 1), (0.88, 0.19),
              (0.78, 0.10), (0.73, -0.02), (0.72, -0.16, 1)],
             Gh([(0, GOLD_L), (0.35, GOLD), (0.8, GOLD_D)], 0.14, 0.98), n=5)
        fill([(0.56 + math.cos(math.radians(a)) * 0.40, 0.25 + math.sin(math.radians(a)) * 0.07) for a in range(0, 360, 15)],
             GOLD_W, n=2)
        fill([(0.56 + math.cos(math.radians(a)) * 0.32, 0.25 + math.sin(math.radians(a)) * 0.045) for a in range(0, 360, 15)],
             BLACK, n=2)
        # 마우스피스 (검정)
        poly([(-0.52, 1.35), (-0.70, 1.33), (-0.72, 1.29), (-0.52, 1.29)], BLACK)
        # 키 (진주 원 + 금 테) + 키 막대
        line([(0.06, 1.0, 1), (0.13, -0.40, 1)], 0.022, GOLD_D, n=1)
        keys = ((-0.13, 0.96), (-0.11, 0.74), (-0.09, 0.52), (-0.07, 0.24), (-0.05, 0.00)) if not BOARD else \
            ((-0.11, 0.80), (-0.08, 0.36))
        for c in keys:
            disc(c, 0.065 if not BOARD else 0.08, GOLD_D, n=14)
            disc(c, 0.045 if not BOARD else 0.058, IVORY, n=12)
        if not BOARD:
            for c in ((0.22, -0.36), (0.36, -0.46)):
                disc(c, 0.07, GOLD_D, n=14)
                disc(c, 0.05, GOLD_L, n=12)
        # 몸 이음 고리
        rect(-0.21, 1.10, 0.0, 1.14, GOLD_W)


# --------------------------------------------------------------------- 사이렌 (공습 사이렌: 진홍 몸 쌍나팔 + 기둥 + 넓은 계단 물결)
def arm_s_siren():
    reset()
    c = (0.0, 1.40)
    # 넓게 울리는 소리 (양옆 계단 호: 진홍 · 크림 · 청록, 마지막은 얼어붙은 청록)
    if not BOARD:
        for m in (False, True):
            with xf(mirror=m):
                for r, w, col in ((1.02, 0.07, CRIM_L), (1.26, 0.05, CREAM), (1.48, 0.06, TEAL_L)):
                    for a0, a1 in ((-38, -14), (-8, 8), (14, 38)):
                        arc(c, r, a0, a1, w, col, n=8)
    # 기둥 (검정 + 금 고리) + 계단 받침
    rect(-0.07, 0.30, 0.07, 1.22, Gh([(0, CH2), (0.2, BLACK), (0.8, INK), (0.92, CH1)], -0.07, 0.07))
    for z in (0.60, 0.92):
        rect(-0.11, z, 0.11, z + 0.05, GOLD)
    for k, (hw, z0, z1) in enumerate(((0.56, 0.0, 0.12), (0.40, 0.12, 0.22), (0.24, 0.22, 0.32))):
        rect(-hw, z0, hw, z1, Gv([(0, CRIM_D), (0.5, CRIM)], z0, z1))
        rect(-hw, z1 - 0.025, hw, z1, GOLD_L)
    # 쌍나팔 (가운데 드럼에서 양옆으로 벌어짐): 크롬 원뿔 + 입 (검은 틈 살)
    for m in (False, True):
        with xf(mirror=m):
            fill([(0.30, 1.24, 1), (0.30, 1.56, 1), (0.86, 1.78, 1), (0.86, 1.02, 1)],
                 Gv([(0, CH1), (0.3, CH2), (0.6, CH3), (0.85, CH4)], 1.02, 1.78), n=1)
            fill([(0.84, 1.00, 1), (0.84, 1.80, 1), (0.98, 1.80, 1), (0.98, 1.00, 1)], Gv(CRIMS, 1.00, 1.80), n=1)
            ns = 3 if BOARD else 5
            for i in range(ns):
                z = 1.08 + i * (0.64 / (ns - 1))
                rect(0.87, z - 0.03, 0.95, z + 0.03, BLACK)
            for x in (0.48, 0.66):
                h = 0.17 + (x - 0.30) * 0.36
                rect(x - 0.014, 1.40 - h, x + 0.014, 1.40 + h, GOLD_D)
    # 가운데 드럼 (진홍 계단 + 금 띠) + 꼭대기 전동기 덮개 (계단 지구라트)
    rect(-0.34, 1.08, 0.34, 1.72, Gh([(0, CRIM_L), (0.3, CRIM), (0.75, CRIM_D)], -0.34, 0.34))
    for z in (1.18, 1.62):
        rect(-0.36, z - 0.03, 0.36, z + 0.03, GOLD_L)
    for k in range(3 if not BOARD else 2):
        x = -0.18 + k * (0.36 / (2 if not BOARD else 1))
        rect(x - 0.02, 1.24, x + 0.02, 1.56, CRIM_D)
    for k, (hw, z0, z1) in enumerate(((0.26, 1.72, 1.82), (0.18, 1.82, 1.90), (0.10, 1.90, 1.98))):
        rect(-hw, z0, hw, z1, Gh([(0, CH4), (0.4, CH3), (0.8, CH1)], -hw, hw))
    disc((0.0, 2.04), 0.06, GOLD_W, n=12)


# --------------------------------------------------------------------- 하울링 증폭기 (리본 마이크: 크롬 알약 · 검은 띠 · 금 받침 + 진홍 톱니 하울링)
def arm_s_howl():
    reset()
    c = (0.0, 1.46)
    # 하울링 (양옆 날카로운 톱니 호: 진홍 · 금, 귀를 태움)
    nw = 1 if BOARD else 3
    for m in (-1, 1):
        for i in range(nw):
            r = 0.62 + i * 0.24
            pts = []
            n = 9
            for j in range(n + 1):
                a = math.radians(-46 + 92 * j / n)
                rr = r + (0.06 if j % 2 else -0.04)
                pts.append((c[0] + m * math.cos(a) * rr, c[1] + math.sin(a) * rr, 1))
            line(pts, 0.07 if BOARD else (0.055 - i * 0.008), (CRIM_L, GOLD_L, CRIM)[i], n=1)
    # 받침 (계단 + 기둥)
    rect(-0.05, 0.30, 0.05, 0.86, Gh([(0, CH3), (0.5, CH1)], -0.05, 0.05))
    for k, (hw, z0, z1) in enumerate(((0.44, 0.0, 0.12), (0.30, 0.12, 0.22), (0.16, 0.22, 0.32))):
        rect(-hw, z0, hw, z1, BLACK if k != 1 else INK)
        rect(-hw, z1 - 0.025, hw, z1, GOLD_L)
    # 멍에 (금 U)
    line([(-0.40, 1.42, 1), (-0.40, 0.92, 1), (0.40, 0.92, 1), (0.40, 1.42, 1)], 0.07, G(GOLDS, (0, 0.86), (0, 1.0)), n=1)
    rect(-0.10, 0.84, 0.10, 0.96, GOLD)
    for m in (-1, 1):
        disc((m * 0.40, 1.46), 0.07, GOLD_L, n=14)
        disc((m * 0.40, 1.46), 0.03, GOLD_D, n=8)
    # 알약 몸 (크롬, 위아래 둥근 끝)
    R = 0.32
    pill = [(-R, 1.10)] + [(math.cos(math.radians(a)) * R, 1.82 + math.sin(math.radians(a)) * R * 0.75)
                            for a in range(180, -1, -15)] + [(R, 1.10)] + \
           [(math.cos(math.radians(a)) * R, 1.10 + math.sin(math.radians(a)) * R * 0.75) for a in range(0, -181, -15)]
    fill([(x, z, 1) for x, z in pill], Gh([(0, CH4), (0.22, CH3), (0.5, CH2), (0.78, CH1)], -R, R), n=1)
    # 그릴 (가로 살, 계단)
    nb = 4 if BOARD else 7
    for half in (0, 1):
        for i in range(nb):
            z = (1.64 + i * 0.06) if half == 0 else (0.92 + i * 0.06)
            if 1.0 < z < 2.06 and not (1.28 < z < 1.60):
                hw = R * (0.86 if 1.0 < z < 1.92 else 0.6)
                rect(-hw, z, hw, z + 0.024, CH1)
    # 가운데 검은 띠 + 금 테 + 진홍 번개 문장
    rect(-R - 0.01, 1.30, R + 0.01, 1.58, BLACK)
    line([(-R, 1.30, 1), (R, 1.30, 1)], 0.025, GOLD_L, n=1)
    line([(-R, 1.58, 1), (R, 1.58, 1)], 0.025, GOLD_L, n=1)
    poly([(0.05, 1.55), (-0.08, 1.43), (0.0, 1.43), (-0.05, 1.33), (0.09, 1.46), (0.01, 1.46)], CRIM_L)


# --------------------------------------------------------------------- 집속 조명 (할리우드 탐조등: 받침 위 기운 드럼 등 + 크림 빛기둥)
def arm_r_flashlight():
    reset()
    ang = 32.0
    hc = (-0.30, 0.86)
    # 빛기둥 (계단 셋: 크림 겉 · 상아 · 흰 속), 끝으로 넓어짐
    L = 1.6 if BOARD else 2.9
    with xf(hc[0], hc[1], 1.0, ang):
        for w0, w1, col in ((0.30, 0.66, '#d9cba4'), (0.24, 0.46, CREAM), (0.12, 0.22, GOLD_W)):
            if BOARD and col == '#d9cba4':
                w1 = 0.48
            poly([(0.46, -w0), (0.46 + L, -w1), (0.46 + L, w1), (0.46, w0)], col)
        # 빛 속 꿰인 자리 둘 (금 해살)
        if not BOARD:
            for x in (1.40, 2.30):
                _sun((x, 0.0), 0.03, 0.17, 8, GOLD, rot=0, k=0.5, w=0.5)
    # 받침 (트레일러: 계단 단 + 바퀴)
    if not BOARD:
        for wx in (-0.78, 0.18):
            disc((wx, 0.14), 0.14, CH0, n=20)
            disc((wx, 0.14), 0.06, Gv(CHROME, 0.08, 0.20), n=12)
    for k, (hw, z0, z1) in enumerate(((0.66, 0.12, 0.26), (0.48, 0.26, 0.36))):
        rect(hc[0] - hw, z0, hc[0] + hw, z1, Gv([(0, BLACK), (0.6, INK)], z0, z1))
        rect(hc[0] - hw, z1 - 0.025, hc[0] + hw, z1, GOLD_L)
    # 멍에 (금 기둥 둘)
    for m in (-1, 1):
        poly([(hc[0] + m * 0.30, 0.36), (hc[0] + m * 0.20, 0.36), (hc[0] + m * 0.18, hc[1]), (hc[0] + m * 0.30, hc[1])],
             G(GOLDS, (hc[0] - 0.3, 0), (hc[0] + 0.3, 0.2)))
    with xf(hc[0], hc[1], 1.0, ang):
        # 드럼 등 (크롬 원통 옆모습) + 뒤 방열 핀
        rect(-0.56, -0.34, 0.40, 0.34, Gv([(0, CH1), (0.18, CH2), (0.36, CH3), (0.5, CH0), (0.6, CH1), (0.78, CH3),
                                           (0.92, CH4)], -0.34, 0.34))
        nf = 3 if BOARD else 5
        for i in range(nf):
            x = -0.50 + i * 0.07
            rect(x - 0.016, -0.40, x + 0.016, 0.40, CH2 if i % 2 else CH3)
        if not BOARD:
            for z in (-0.18, 0.18):
                rect(-0.30, z - 0.012, 0.36, z + 0.012, CH0)
        # 앞 테 (금) + 렌즈 (상아, 옆에서 납작)
        rect(0.38, -0.40, 0.48, 0.40, G(GOLDS, (0.38, -0.40), (0.38, 0.40)))
        fill([(0.48, -0.36, 1), (0.54, -0.30), (0.56, 0.0), (0.54, 0.30), (0.48, 0.36, 1)], GOLD_W, n=4)
    disc(hc, 0.07, GOLD, n=14)


# --------------------------------------------------------------------- 죽음의 광선 (테슬라 기계: 계단 탑 · 크롬 구 · 투사관 + 에메랄드 일직선)
def arm_r_death():
    reset()
    sc = (0.0, 1.62)
    # 광선 (한 줄을 통째로: 일직선, 겉 에메랄드 · 속 연두 · 심 상아)
    x0, x1 = 0.70, (2.10 if BOARD else 3.0)
    for w, col in ((0.26, EM_D), (0.18, EM), (0.10, EM_L), (0.04, IVORY)):
        poly([(x0, sc[1] - w / 2), (x1, sc[1] - w / 2), (x1, sc[1] + w / 2), (x0, sc[1] + w / 2)], col)
    if not BOARD:
        for x in (1.30, 1.90, 2.50):          # 빛줄기 마디 (계단 고리)
            rect(x - 0.03, sc[1] - 0.20, x + 0.03, sc[1] + 0.20, EM_L)
        _sun((x1, sc[1]), 0.05, 0.36, 8, EM_L, rot=0, k=0.5, w=0.5)
    # 탑 (검정 계단 지구라트 + 진홍 창 띠 + 금 갓)
    tiers = [(0.62, 0.0, 0.34), (0.48, 0.34, 0.70), (0.34, 0.70, 1.06), (0.20, 1.06, 1.30)]
    for k, (hw, za, zb) in enumerate(tiers):
        rect(-hw, za, hw, zb, Gh([(0, CH2), (0.22, CH1), (0.6, CH0)], -hw, hw))
        if not BOARD or k < 2:
            rect(-hw * 0.12, za + 0.06, hw * 0.12, zb - 0.08, Gv(CRIMS, za, zb))
        rect(-hw - 0.02, zb - 0.04, hw + 0.02, zb, GOLD_L)
    # 크롬 구 + 금 고리 (적도 띠)
    disc(sc, 0.42, Gv(CHROME, sc[1] - 0.42, sc[1] + 0.42), n=40)
    fill([(math.cos(2 * math.pi * i / 36) * 0.56, sc[1] + math.sin(2 * math.pi * i / 36) * 0.09) for i in range(36)],
         G(GOLDS, (0, sc[1] - 0.09), (0, sc[1] + 0.09)), n=2)
    disc(sc, 0.12, BLACK, n=20)
    # 투사관 (구에서 오른쪽으로: 계단 고리 셋, 끝이 넓어짐)
    rect(0.30, sc[1] - 0.09, 0.72, sc[1] + 0.09, Gv([(0, CH1), (0.5, CH3), (0.8, CH4)], sc[1] - 0.09, sc[1] + 0.09))
    for k, (x, h) in enumerate(((0.42, 0.13), (0.56, 0.16), (0.70, 0.20))):
        rect(x - 0.03, sc[1] - h, x + 0.03, sc[1] + h, GOLD if k != 1 else GOLD_L)
    # 꼭대기 피뢰 바늘
    poly([(-0.04, sc[1] + 0.40), (0.04, sc[1] + 0.40), (0.0, sc[1] + 0.80)], Gh([(0, CH4), (0.5, CH2)], -0.04, 0.04))
    disc((0.0, sc[1] + 0.82), 0.04, EM_L, n=10)


# --------------------------------------------------------------------- 번개 정령 ('전기의 정령' 금 조각상: 날개 · 든 번개 다발 · 감은 청록 전선)
def arm_sl_spark():
    reset()
    k = 1.2 if BOARD else 1.0
    # 날개 (뒤, 계단 깃 넷씩)
    for m in (-1, 1):
        root = (m * 0.10, 2.26)
        for i, (a, L) in enumerate(((8, 0.66), (26, 0.86), (44, 1.02), (62, 1.12), (80, 1.16))):
            d = (m * math.cos(math.radians(a)), math.sin(math.radians(a)))
            nv = (-d[1], d[0])
            w = 0.09 * k
            tip = (root[0] + d[0] * L, root[1] + d[1] * L)
            poly([(root[0] + nv[0] * w, root[1] + nv[1] * w),
                  (root[0] + d[0] * L * 0.62 + nv[0] * w * 1.5, root[1] + d[1] * L * 0.62 + nv[1] * w * 1.5), tip,
                  (root[0] + d[0] * L * 0.70 - nv[0] * w * 0.9, root[1] + d[1] * L * 0.70 - nv[1] * w * 0.9),
                  (root[0] - nv[0] * w, root[1] - nv[1] * w)],
                 G([(0, GOLD_D), (0.35, GOLD), (0.72, GOLD_L)], root, tip) if i % 2 == 0 else
                 G([(0, GOLD_D), (0.5, GOLD)], root, tip))
    # 번개 다발 (든 손 위로 퍼짐: 상아 겉 · 밝은 금 속)
    hand = (0.32, 3.00)
    for j, (dx, dz) in enumerate(((-0.10, 0.62), (0.30, 0.52), (0.56, 0.22))):
        _zbolt(hand, (hand[0] + dx, hand[1] + dz), 3, 0.07, 0.12 * k, IVORY, GOLD_L, seed=21 + j)
    if not BOARD:     # 옮겨 가는 번개 (둘)
        _zbolt((0.88, 3.22), (1.50, 2.40), 4, 0.08, 0.09, IVORY, GOLD_L, seed=31)
        _zbolt((1.50, 2.40), (1.30, 1.50), 4, 0.07, 0.08, IVORY, GOLD_L, seed=32)
        for c in ((1.50, 2.40), (1.30, 1.50)):
            _sun(c, 0.03, 0.14, 8, GOLD_W, rot=0, k=0.45, w=0.5)
    # 받침 지구 (카드: 크롬 구 + 금 경선)
    if not BOARD:
        g = (0.04, 0.40)
        disc(g, 0.26, Gv(CHROME, g[1] - 0.26, g[1] + 0.26), n=32)
        for sq in (0.35, 0.75):
            arc(g, 0.26, -90, 90, 0.02, GOLD, n=16, sq=sq)
            arc(g, 0.26, 90, 270, 0.02, GOLD, n=16, sq=sq)
        line([(g[0] - 0.26, g[1], 1), (g[0] + 0.26, g[1], 1)], 0.02, GOLD, n=1)
    # 다리 (오른발 딛고, 왼발 뒤로 접음): 금 계단 원통
    GL = lambda a, b: Gh([(0, GOLD_L), (0.35, GOLD), (0.8, GOLD_D)], a, b)
    line([(0.08, 1.80), (0.06, 1.20), (0.04, 0.66)], [0.16 * k, 0.11 * k, 0.07 * k], GL(-0.1, 0.2), n=4)
    line([(-0.08, 1.80), (-0.22, 1.30), (-0.44, 1.08)], [0.16 * k, 0.11 * k, 0.07 * k], GL(-0.5, 0.0), n=4)
    # 허리천 (진홍 계단 주름, 뒤로 날림)
    fill([(-0.16, 1.92, 1), (0.16, 1.92, 1), (0.20, 1.70), (0.06, 1.62, 1), (-0.10, 1.66), (-0.44, 1.52, 1),
          (-0.30, 1.72)], Gv(CRIMS, 1.52, 1.92), n=3)
    # 몸통 (역삼각) + 감은 청록 전선
    fill([(-0.24, 2.36, 1), (0.24, 2.36, 1), (0.14, 1.90, 1), (-0.14, 1.90, 1)], GL(-0.24, 0.24), n=1)
    for z in (2.24, 2.08, 1.96):
        line([(-0.22, z + 0.05, 1), (0.20, z - 0.05, 1)], 0.04 if not BOARD else 0.05, TEAL_L, n=1)
    # 팔: 오른팔 위로 (번개 다발), 왼팔 아래로 (전선 끝)
    line([(0.20, 2.32), (0.30, 2.66), (0.32, 2.96)], [0.08 * k, 0.07 * k, 0.06 * k], GL(0.1, 0.45), n=4)
    line([(-0.20, 2.32), (-0.38, 2.02), (-0.46, 1.74)], [0.08 * k, 0.07 * k, 0.06 * k], GL(-0.6, -0.1), n=4)
    if not BOARD:
        line([(-0.46, 1.74), (-0.52, 1.50), (-0.40, 1.30), (-0.56, 1.10)], 0.04, TEAL_L, n=6)
    # 머리 (작고 각진) + 목
    rect(-0.04, 2.36, 0.04, 2.44, GOLD)
    fill([(0.0, 2.68), (0.08, 2.64), (0.09, 2.52), (0.04, 2.43, 1), (-0.04, 2.43, 1), (-0.09, 2.52), (-0.08, 2.64)],
         GL(-0.09, 0.09), n=4)
    poly([(-0.09, 2.60), (0.0, 2.70), (0.09, 2.60), (0.06, 2.66), (-0.06, 2.66)], GOLD_D)


WEAPONS.update({
    'arm_smg': (arm_smg, (0, 0), NAVY),
    'arm_robot': (arm_robot, (0, 0), NAVY),
    'arm_g_arc': (arm_g_arc, (0, 0), NAVY),
    'arm_s_sax': (arm_s_sax, (0, 0), NAVY),
    'arm_s_siren': (arm_s_siren, (0, 0), NAVY),
    'arm_s_howl': (arm_s_howl, (0, 0), NAVY),
    'arm_r_flashlight': (arm_r_flashlight, (0, 0), NAVY),
    'arm_r_death': (arm_r_death, (0, 0), NAVY),
    'arm_sl_spark': (arm_sl_spark, (0, 0), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 둘레가 금 계단 띠 (style_deco_post) 이고 둘러싸인 틈은 메워지므로, 고리는 여덟 토막 (틈으로 가운데가 트임).
def fx_shot_deco():
    """탄: 진홍 계단 띠 유선형 물방울 (머리 오른쪽) + 금 코 · 검은 띠 + 뒤로 뻗는 속도 줄 셋 (크림 · 밝은 금)."""
    reset()
    for z, x0, w, col in ((0.15, -1.10, 0.08, CREAM), (-0.15, -1.20, 0.08, CREAM), (0.0, -1.60, 0.13, GOLD_L)):
        line([(x0, z, 1), (-0.05, z, 1)], [0.0, w], col, n=1)
    body = [(1.05, 0.0, 1), (0.80, 0.20), (0.40, 0.30), (0.0, 0.28), (-0.25, 0.16), (-0.33, 0.0), (-0.25, -0.16),
            (0.0, -0.28), (0.40, -0.30), (0.80, -0.20)]
    fill(body, Gv(CRIMS, -0.30, 0.30), n=6)
    fill([(1.05, 0.0, 1), (0.80, 0.20), (0.62, 0.262, 1), (0.62, -0.262, 1), (0.80, -0.20)], Gv(GOLDS, -0.26, 0.26),
         n=6)
    poly([(0.50, 0.28), (0.56, 0.272), (0.56, -0.272), (0.50, -0.28)], BLACK)
    line([(-0.15, 0.16, 1), (0.38, 0.215, 1)], [0.0, 0.035], IVORY, n=1)


def fx_beam_deco():
    """광선 한 토막: 위아래 대칭 계단 띠 (짙은 청록 → 청록 → 밝은 청록 → 크림 → 상아 심) + 금 가는 줄 둘. 좌우 끝은 곧게."""
    reset()
    X = 2.0
    st = [(0.0, TEAL_D), (0.14, TEAL), (0.28, TEAL_L), (0.38, CREAM), (0.45, IVORY), (0.55, CREAM), (0.62, TEAL_L),
          (0.72, TEAL), (0.86, TEAL_D)]
    rect(-X, -0.5, X, 0.5, Gv(st, -0.5, 0.5))
    for s in (1, -1):
        rect(-X, s * 0.355 - 0.018, X, s * 0.355 + 0.018, GOLD_L)


def fx_boom_deco():
    """폭발: 해살 (긴 금 살 · 짧은 진홍 살 번갈아) + 가운데 계단 동심원 (진홍 → 금 → 밝은 금 → 상아 → 흰 금)."""
    reset()
    _sun((0, 0), 0.30, 0.86, 8, CRIM_L, rot=90 + 22.5, k=1.0, w=0.5)
    _sun((0, 0), 0.30, 1.18, 8, GOLD_L, rot=90, k=1.0, w=0.5)
    for r, col in ((0.60, CRIM), (0.49, GOLD), (0.39, GOLD_L), (0.27, IVORY), (0.13, GOLD_W)):
        disc((0, 0), r, col, n=40)


def fx_smoke_deco():
    """연기 덩이: 둥근 혹 넷이 겹친 구름 (크롬 회색 계단 띠, 위가 밝음) + 혹마다 동심 호 줄 (포스터 구름)."""
    reset()
    lobes = (((-0.36, -0.14), 0.40), ((0.36, -0.16), 0.38), ((0.02, -0.30), 0.34), ((0.0, 0.18), 0.48))
    paint = Gv([(0.0, CH1), (0.28, CH2), (0.58, CH3), (0.84, CH4)], -0.64, 0.66)
    for c, r in lobes:
        disc(c, r, paint, n=36)
    for c, r in lobes:
        arc(c, r * 0.72, 35, 145, 0.035, CH1, n=16)
        arc(c, r * 0.44, 50, 130, 0.03, CH1, n=10)


def fx_ring_deco():
    """충격파 고리: 금 계단 띠 블록 여덟 (안 금 → 밝은 금 → 바깥 상아), 블록 사이 틈으로 가운데가 비어 있음."""
    reset()
    R0, R1 = 0.87, 1.0
    gap = 11.0
    for k in range(8):
        a0, a1 = k * 45 + gap / 2, (k + 1) * 45 - gap / 2
        am = math.radians((a0 + a1) / 2)
        N = 8
        outer = [(math.cos(math.radians(a0 + (a1 - a0) * i / N)) * R1, math.sin(math.radians(a0 + (a1 - a0) * i / N)) * R1)
                 for i in range(N + 1)]
        inner = [(math.cos(math.radians(a1 - (a1 - a0) * i / N)) * R0, math.sin(math.radians(a1 - (a1 - a0) * i / N)) * R0)
                 for i in range(N + 1)]
        g = G([(0.0, GOLD), (0.36, GOLD_L), (0.72, IVORY)], (math.cos(am) * R0, math.sin(am) * R0),
              (math.cos(am) * R1, math.sin(am) * R1))
        poly(outer + inner, g)


WEAPONS.update({
    'fx_shot_deco': (fx_shot_deco, (0, 0), NAVY),
    'fx_beam_deco': (fx_beam_deco, (0, 0), NAVY),
    'fx_boom_deco': (fx_boom_deco, (0, 0), NAVY),
    'fx_smoke_deco': (fx_smoke_deco, (0, 0), NAVY),
    'fx_ring_deco': (fx_ring_deco, (0, 0), NAVY),
})
