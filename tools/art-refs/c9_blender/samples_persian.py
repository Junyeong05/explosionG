"""c12 persian 샘플: 페르시아 세밀화 식으로 새로 그린 무기 넷 (실루엣 · 주색이 서로 다름).

- arm_elephant    (돌격) 전투 코끼리 : 회색 코끼리 + 청금석 꽃무늬 깔개 · 금 메달리온 · 양파 지붕 가마 · 붉은 타지 쓴 몰이꾼
- arm_s_flute     (음파) 최면 피리   : 무늬 바구니에서 솟아 피리를 감고 오르는 코브라 (터키석 비늘) + 금 구름띠 가락
- arm_m_charm     (주문) 매혹       : 장미와 나이팅게일 (골 오 볼볼) — 주홍 겹꽃 장미 + 노래하는 새
- arm_r_magnifier (광선) 태양 렌즈   : 놋쇠 아스트롤라베 (왕좌 · 고리 · 청금석 판 · 금 레테) 가운데 렌즈에서 모인 햇빛

좌표: X = 앞(오른쪽), Z = 위. 모든 것은 XZ 평면의 납작한 면/띠, 카메라는 정옆.
그리는 순서 = 앞뒤 (나중에 부른 것이 앞). 면마다 아주 가는 먹 갈색 윤곽.
카드 컷은 그림 칸 (금박 하늘 · 초록 땅 · 바위 · 꽃 덤불 · 글 칸 · 색 줄 테) 을 먼저 깔고 무기가 테를 뚫고 나온다.
판 컷 (C11_CUT=board) 은 무기만.
점 목록의 (x, z, 1) 은 꺾인 점.
"""
import math, os, random
import bmesh
from rig import _link, NAVY
from style_persian import (mat, LAPIS, ULTRA, TURQ, GOLD, SKY, VERM, CRIM, PINK, LAV, WHITE, GREEN, SAGE, DGREEN,
                           BROWN, GREY, SKIN, INK, OCHRE)

BOARD = os.environ.get('C11_CUT') == 'board'

OLW = 0.010          # 윤곽 굵기 (머리카락 선)
_ord = [0]
_tf = [(0.0, 0.0, 1.0, 0.0, 1.0)]   # (dx, dz, s, ang, sx)


def P(base, fg=GOLD, kind='flower', cell=0.07, r=0.16, c2=None):
    """무늬 재질 지정."""
    return ('pat', base, fg, kind, cell, r, c2)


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
    P_ = [(p[0], p[1]) for p in pts]
    cor = [len(p) > 2 and p[2] for p in pts]
    m = len(P_)

    def tan(i):
        if cor[i]:
            return (0.0, 0.0)
        if closed:
            a, b = P_[(i - 1) % m], P_[(i + 1) % m]
        else:
            a, b = P_[max(i - 1, 0)], P_[min(i + 1, m - 1)]
        return ((b[0] - a[0]) * 0.5, (b[1] - a[1]) * 0.5)

    segs = m if closed else m - 1
    out = []
    for i in range(segs):
        j = (i + 1) % m
        p0, p1, m0, m1 = P_[i], P_[j], tan(i), tan(j)
        for k in range(n):
            t = k / n
            h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t
            h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
            out.append((h00 * p0[0] + h10 * m0[0] + h01 * p1[0] + h11 * m1[0],
                        h00 * p0[1] + h10 * m0[1] + h01 * p1[1] + h11 * m1[1], i + t))
    if not closed:
        out.append((P_[-1][0], P_[-1][1], float(m - 1)))
    return out


def _wid(w, u):
    if isinstance(w, (int, float)):
        return w
    i = min(int(u), len(w) - 2)
    t = u - i
    return w[i] * (1 - t) + w[i + 1] * t


def _face(c, spec, y):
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
    return _link(bm, 'fig', mat(spec), outline=False)


def _band(c, w, spec, y, closed):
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
    return _link(bm, 'band', mat(spec), outline=False)


def _tc(pts, n, closed):
    return [(*_T(x, z), u) for x, z, u in curve(pts, n, closed)]


def fill(pts, spec, n=8, ol=INK, w=OLW):
    """닫힌 윤곽 -> 평면 안료 (또는 무늬) + 가는 윤곽."""
    c = _tc(pts, n, True)
    _face([(x, z) for x, z, _ in c], spec, _y())
    if ol:
        _band(c, w * _S(), ol, _y(), True)


def poly(pts, spec, ol=INK, w=OLW):
    fill([(p[0], p[1], 1) for p in pts], spec, n=1, ol=ol, w=w)


def line(pts, w, spec, n=8, ol=INK, ow=OLW * 0.8, closed=False):
    """띠 (굵기 숫자 · 목록). ol 이면 윤곽 색 띠를 먼저 깔아 양옆 윤곽."""
    c = _tc(pts, n, closed)
    s = _S()
    if ol:
        ww = [v * s + 2 * ow * s for v in w] if not isinstance(w, (int, float)) else w * s + 2 * ow * s
        _band(c, ww, ol, _y(), closed)
    ww = [v * s for v in w] if not isinstance(w, (int, float)) else w * s
    _band(c, ww, spec, _y(), closed)


def hair(pts, spec=INK, w=OLW, n=6, closed=False):
    line(pts, w, spec, n=n, ol=None, closed=closed)


def circ(c, r, n=24, sq=1.0, a0=0.0):
    return [(c[0] + math.cos(a0 + 2 * math.pi * i / n) * r * sq, c[1] + math.sin(a0 + 2 * math.pi * i / n) * r)
            for i in range(n)]


def disc(c, r, spec, ol=INK, w=OLW, n=24, sq=1.0):
    fill(circ(c, r, n, sq), spec, n=2, ol=ol, w=w)


def ring(c, r, wd, spec, n=32, ol=None):
    line(circ(c, r, n), wd, spec, n=2, ol=ol, closed=True)


def lobed(c, r, k, depth, spec, rot=0.0, ol=INK, w=OLW, sq=1.0):
    """꽃잎 · 메달리온처럼 k 갈래로 오목볼록한 둥근 꼴."""
    pts = []
    N = k * 4
    for i in range(N):
        a = rot + 2 * math.pi * i / N
        rr = r * (1 - depth * (0.5 - 0.5 * math.cos(k * (a - rot))))
        pts.append((c[0] + math.cos(a) * rr * sq, c[1] + math.sin(a) * rr))
    fill(pts, spec, n=3, ol=ol, w=w)


def arc(c, r, a0, a1, n=10, sq=1.0):
    return [(c[0] + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r * sq,
             c[1] + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(n + 1)]


def spiral(c, r0, turns, ccw=True, n=14):
    """안으로 말리는 소용돌이 점들 (구름띠 · 덩굴 끝)."""
    pts = []
    for i in range(n + 1):
        t = i / n
        a = (1 if ccw else -1) * 2 * math.pi * turns * t
        r = r0 * (1 - 0.8 * t)
        pts.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r))
    return pts


# ------------------------------------------------------------------ 그림 칸 (카드 컷 배경)
def _rect(x0, z0, x1, z1):
    return [(x0, z0, 1), (x1, z0, 1), (x1, z1, 1), (x0, z1, 1)]


def tchi(c, L, s=1.0, mirror=False, col=WHITE, olc=ULTRA):
    """중국에서 온 구름띠 (치): 양 끝이 말린 리본."""
    with xf(c[0], c[1], s, 0, mirror):
        mid = [(-L * 0.30, 0.02), (-L * 0.1, 0.07), (L * 0.1, -0.02), (L * 0.32, 0.04)]
        left = spiral((-L * 0.42, 0.0), 0.10, 1.1, ccw=False)
        right = spiral((L * 0.44, 0.02), 0.08, 1.1, ccw=True)
        pts = list(reversed(left)) + mid + right
        line(pts, [0.05] + [0.06] * (len(pts) - 2) + [0.03], col, n=3, ol=olc, ow=0.010)


def tuft(c, seed, s=1.0):
    """꽃 덤불: 가는 줄기 부채 + 작은 꽃 (흰 · 주홍 · 분홍)."""
    rnd = random.Random(seed)
    with xf(c[0], c[1], s):
        k = rnd.randint(4, 6)
        for i in range(k):
            a = math.radians(55 + 70 * i / (k - 1) + rnd.uniform(-6, 6))
            L = rnd.uniform(0.16, 0.26)
            tip = (math.cos(a) * L, math.sin(a) * L)
            hair([(0, 0), (tip[0] * 0.5 + 0.01, tip[1] * 0.55), tip], GREEN, w=0.012, n=3)
            if i % 2 == 0:
                lp = (tip[0] * 0.5, tip[1] * 0.5)
                fill([lp, (lp[0] + 0.05 * math.cos(a - 0.9), lp[1] + 0.05 * math.sin(a - 0.9)),
                      (lp[0] + 0.09 * math.cos(a - 0.3), lp[1] + 0.09 * math.sin(a - 0.3))], GREEN, n=2, ol=None)
            fc = rnd.choice((WHITE, VERM, PINK, WHITE))
            lobed(tip, 0.032, 5, 0.45, fc, rot=rnd.random(), w=0.006)
            disc(tip, 0.010, GOLD, ol=None, n=8)


def rocks(x0, x1, zb, h, seed, cols=(LAV, PINK, '#cdb98a')):
    """해면 같은 바위 무더기: 둥근 혹이 이어진 덩어리를 겹쳐 쌓고, 혹마다 안쪽에 밝은 테 (세밀화 바위 결)."""
    rnd = random.Random(seed)
    n = 3
    for i in range(n):
        cx = x0 + (x1 - x0) * (0.22 + 0.56 * i / (n - 1)) + rnd.uniform(-0.04, 0.04)
        wd = (x1 - x0) * 0.50
        hh = h * (0.55 + 0.45 * rnd.random()) * (1.0 if i == 1 else 0.8)
        k = 4
        prof = lambda u: zb + hh * math.sin(math.pi * u) ** 0.6
        pts = [(cx - wd / 2, zb, 1)]
        lobes = []
        for j in range(k):
            ua, ub = j / k, (j + 1) / k
            lob = []
            for s_ in range(1, 7):
                t = s_ / 7
                u = ua + (ub - ua) * t
                bump = (ub - ua) * wd * 0.42 * math.sin(math.pi * t) ** 0.8
                lob.append((cx - wd / 2 + wd * u, prof(u) + bump))
            pts += lob
            lobes.append(lob)
            if j < k - 1:
                pts.append((cx - wd / 2 + wd * ub, prof(ub), 1))
        pts.append((cx + wd / 2, zb, 1))
        fill(pts, cols[(i + seed) % len(cols)], n=2)
        for lob in lobes:
            mx = sum(p[0] for p in lob) / len(lob)
            inner = [(mx + (p[0] - mx) * 0.72, p[1] - 0.035) for p in lob[1:-1]]
            hair(inner, WHITE, w=0.010, n=2)
            hair([(mx + (lob[0][0] - mx) * 0.5, lob[1][1] - 0.10), (mx, lob[1][1] - 0.16)], INK, w=0.005, n=1)


def script(x0, x1, zb, h, seed):
    """가짜 나스탈리크 한 줄 (오른쪽에서 왼쪽): 낱말마다 글자가 왼쪽 아래로 층층이 내려가고 (나스탈리크의 비스듬한 낱말),
    끝은 길게 눕는 꼬리나 사발 꼴. 굵기는 굵다 가늘다 (갈대 펜)."""
    rnd = random.Random(seed)
    x = x1 - h * 0.1
    while x > x0 + h * 1.0:
        z = zb + h * 0.45
        for j in range(rnd.randint(1, 3)):
            if rnd.random() < 0.45:      # 세운 획 (알리프 · 람)
                line([(x + h * 0.08, z + h * 0.55), (x, z - h * 0.05)], [h * 0.06, h * 0.12], INK, n=1, ol=None)
            else:                         # 이빨 · 이음 획
                line([(x, z + h * 0.10), (x - h * 0.10, z), (x - h * 0.26, z - h * 0.10)], [h * 0.05, h * 0.12, h * 0.05],
                     INK, n=3, ol=None)
            if rnd.random() < 0.5:
                for k in range(rnd.randint(1, 2)):
                    poly([(x - h * (0.05 + 0.12 * k), z + h * 0.32), (x - h * (0.0 + 0.12 * k), z + h * 0.37),
                          (x - h * (0.05 + 0.12 * k), z + h * 0.42), (x - h * (0.10 + 0.12 * k), z + h * 0.37)], INK, ol=None)
            x -= h * 0.22
            z -= h * 0.16
        if rnd.random() < 0.55:          # 길게 눕는 꼬리
            w_ = h * rnd.uniform(0.9, 1.5)
            line([(x + h * 0.05, z), (x - w_ * 0.45, z - h * 0.18), (x - w_, z - h * 0.02)],
                 [h * 0.05, h * 0.15, h * 0.03], INK, n=5, ol=None)
            x -= w_ + h * 0.25
        else:                             # 사발 (눈 · 이)
            w_ = h * rnd.uniform(0.5, 0.7)
            line([(x + h * 0.02, z + h * 0.05), (x - w_ * 0.2, z - h * 0.30), (x - w_ * 0.65, z - h * 0.36),
                  (x - w_, z - h * 0.05)], [h * 0.05, h * 0.15, h * 0.12, h * 0.03], INK, n=4, ol=None)
            disc((x - w_ * 0.45, z + h * 0.12), h * 0.05, INK, ol=None, n=4)
            x -= w_ + h * 0.30


def panel(x0, z0, x1, z1, seed, lines=2):
    """글 칸: 크림 바탕 · 금 칸 줄 · 가짜 나스탈리크 줄."""
    poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], GOLD, w=0.008)
    g = 0.025
    poly([(x0 + g, z0 + g), (x1 - g, z0 + g), (x1 - g, z1 - g), (x0 + g, z1 - g)], '#f3ead2', w=0.006)
    hh = (z1 - z0 - 2 * g) / lines
    for i in range(lines):
        zc = z1 - g - hh * (i + 0.5)
        if i:
            hair([(x0 + g, z1 - g - hh * i, 1), (x1 - g, z1 - g - hh * i, 1)], GOLD, w=0.010, n=1)
        script(x0 + g + 0.02, x1 - g - 0.02, zc - hh * 0.24, hh * 0.60, seed + i)


def picture(x0, z0, x1, z1, hz, seed=0, night=False, rock_side='L', panel_side='R', tufts=8, hill=0.12):
    """그림 칸: 금박 (밤이면 청금석 + 금 별) 하늘 · 높은 지평선의 초록 땅 · 바위 · 꽃 덤불 · 글 칸 · 색 줄 테."""
    rnd = random.Random(seed)
    # 색 줄 테 (자드발): 바깥에서 안으로
    for off, wd, col in ((0.110, 0.012, VERM), (0.085, 0.016, LAPIS), (0.045, 0.040, GOLD), (0.018, 0.010, INK)):
        line(_rect(x0 - off, z0 - off, x1 + off, z1 + off), wd, col, n=1, ol=None, closed=True)
    for off in (0.065, 0.025):
        line(_rect(x0 - off, z0 - off, x1 + off, z1 + off), 0.006, INK, n=1, ol=None, closed=True)
    # 하늘
    poly(_rect(x0, z0, x1, z1), LAPIS if night else SKY, ol=None)
    if night:
        for i in range(26):
            sx, sz = rnd.uniform(x0 + 0.05, x1 - 0.05), rnd.uniform(hz + 0.05, z1 - 0.05)
            r = rnd.uniform(0.018, 0.032)
            fill([(sx + math.cos(math.pi * j / 4) * (r if j % 2 == 0 else r * 0.35),
                   sz + math.sin(math.pi * j / 4) * (r if j % 2 == 0 else r * 0.35), 1) for j in range(8)],
                 GOLD, n=1, ol=None)
        # 초승달
        cm = (x0 + (x1 - x0) * (0.12 if panel_side == 'R' else 0.88), z1 - 0.22)
        disc(cm, 0.10, GOLD, w=0.006)
        disc((cm[0] + 0.045, cm[1] + 0.03), 0.085, LAPIS, ol=None)
    else:
        tchi((x0 + (x1 - x0) * 0.30, z1 - 0.20), 0.55, 0.9)
        tchi((x0 + (x1 - x0) * 0.72, z1 - 0.40), 0.45, 0.8, mirror=True)
    # 바위 (지평선 위로 솟음)
    if rock_side in ('L', 'LR'):
        rocks(x0 - 0.02, x0 + (x1 - x0) * 0.42, hz - 0.12, 0.55, seed + 1)
    if rock_side in ('R', 'LR'):
        rocks(x1 - (x1 - x0) * 0.42, x1 + 0.02, hz - 0.12, 0.50, seed + 2)
    # 땅: 높은 지평선 · 언덕 하나 · 잔 점 무늬
    hpts = [(x1, z0, 1), (x0, z0, 1)]
    m = 10
    for j in range(m + 1):
        u = j / m
        hpts.append((x0 + (x1 - x0) * u, hz + hill * math.sin(math.pi * (u * 1.3 + 0.1)) + 0.02 * math.sin(9 * u),
                     1 if j in (0, m) else 0))
    fill(hpts, P(SAGE, '#86a065', 'dots', 0.09, 0.09), n=4)
    # 꽃 덤불
    for i in range(tufts):
        tx = x0 + 0.15 + (x1 - x0 - 0.3) * (i + rnd.uniform(0.1, 0.9)) / tufts
        tz = z0 + 0.08 + rnd.uniform(0.0, (hz - z0) * 0.75)
        tuft((tx, tz), seed * 31 + i, s=rnd.uniform(0.8, 1.1))
    # 글 칸
    pw, ph = (x1 - x0) * 0.30, 0.36
    if panel_side == 'R':
        panel(x1 - pw, z1 - ph, x1, z1, seed + 5)
    elif panel_side == 'L':
        panel(x0, z1 - ph, x0 + pw, z1, seed + 5)


# ===================================================================== 전투 코끼리
def _mahout():
    """몰이꾼: 터키석 겉옷 (금 점) · 흰 터번에 붉은 타지 막대 (사파비 키질바시) · 갈고리 막대."""
    # 늘어뜨린 다리
    line([(0.86, 1.98), (0.95, 1.82), (1.02, 1.66)], [0.09, 0.08, 0.07], P(TURQ, GOLD, 'dots', 0.04, 0.14))
    fill([(1.0, 1.66), (1.10, 1.62), (1.12, 1.58, 1), (0.98, 1.60, 1)], VERM, n=2, w=0.008)     # 신
    # 몸통 (겉옷)
    fill([(0.70, 1.94, 1), (1.00, 1.94, 1), (0.98, 2.14), (0.93, 2.30), (0.84, 2.34), (0.76, 2.28), (0.72, 2.12)],
         P(TURQ, GOLD, 'dots', 0.04, 0.14), n=5)
    line([(0.73, 2.08), (0.86, 2.10), (0.99, 2.07)], 0.035, VERM, n=3, ow=0.006)                  # 허리띠
    # 팔 + 갈고리 막대
    line([(0.92, 2.27), (1.04, 2.18), (1.14, 2.20)], [0.06, 0.05, 0.045], P(TURQ, GOLD, 'dots', 0.04, 0.14), n=3)
    line([(1.02, 2.36), (1.40, 2.02)], 0.018, GOLD, n=1, ow=0.005)
    line([(1.40, 2.02), (1.46, 2.04), (1.47, 2.10), (1.43, 2.12)], 0.014, GOLD, n=3, ow=0.004)
    disc((1.14, 2.20), 0.028, SKIN, n=10, w=0.006)
    # 머리: 달 같은 둥근 얼굴 (3/4)
    disc((0.86, 2.42), 0.075, SKIN, n=20, w=0.007)
    hair([(0.89, 2.44), (0.91, 2.44)], INK, w=0.008, n=1)
    hair([(0.86, 2.44), (0.84, 2.44)], INK, w=0.008, n=1)
    hair([(0.875, 2.385), (0.895, 2.385)], VERM, w=0.008, n=1)
    line([(0.80, 2.38), (0.79, 2.34), (0.82, 2.33)], 0.02, INK, n=3, ol=None)      # 수염 끝
    # 터번 (흰 감은 천) + 붉은 타지 막대
    fill([(0.77, 2.46), (0.80, 2.53), (0.88, 2.56), (0.96, 2.52), (0.95, 2.46), (0.86, 2.48)], WHITE, n=4, w=0.007)
    for t in (0.3, 0.6):
        hair([(0.78 + 0.18 * t, 2.47 + 0.02), (0.80 + 0.16 * t, 2.53)], '#b9ae98', w=0.006, n=1)
    fill([(0.845, 2.54, 1), (0.885, 2.54, 1), (0.875, 2.72), (0.865, 2.74), (0.855, 2.72)], VERM, n=3, w=0.007)


def _howdah():
    """가마: 금 받침 · 붉은 난간 (청금석 아치 셋) · 가는 금 기둥 · 양파 지붕 (청금석 금 꽃) · 꼭지."""
    poly([(-0.80, 1.80), (0.52, 1.80), (0.56, 1.90), (-0.84, 1.90)], P(GOLD, VERM, 'dots', 0.045, 0.12))
    poly([(-0.78, 1.90), (0.50, 1.90), (0.50, 2.18), (-0.78, 2.18)], VERM)
    for i in range(3):
        cx = -0.56 + i * 0.42
        fill([(cx - 0.13, 1.94, 1), (cx + 0.13, 1.94, 1), (cx + 0.13, 2.06), (cx + 0.06, 2.12), (cx, 2.15, 1),
              (cx - 0.06, 2.12), (cx - 0.13, 2.06)], P(LAPIS, GOLD, 'diaper', 0.05, 0.22, GOLD), n=4, w=0.007)
    hair([(-0.78, 2.18, 1), (0.50, 2.18, 1)], GOLD, w=0.03, n=1)
    for x in (-0.74, -0.14, 0.46):
        line([(x, 2.19, 1), (x, 2.46, 1)], 0.03, GOLD, n=1, ow=0.006)
    # 처마 (술 달린 띠)
    poly([(-0.92, 2.46), (0.64, 2.46), (0.60, 2.56), (-0.88, 2.56)], P(VERM, GOLD, 'dots', 0.045, 0.14))
    for i in range(12):
        x = -0.86 + i * 0.13
        fill([(x - 0.025, 2.46, 1), (x + 0.025, 2.46, 1), (x, 2.40, 1)], GOLD, n=1, w=0.005)
    # 양파 지붕
    dome = [(-0.84, 2.56, 1), (-0.86, 2.72), (-0.74, 2.90), (-0.48, 3.05), (-0.24, 3.16), (-0.14, 3.26, 1),
            (-0.04, 3.16), (0.20, 3.05), (0.46, 2.90), (0.58, 2.72), (0.56, 2.56, 1)]
    fill(dome, P(LAPIS, GOLD, 'flower', 0.075, 0.10, WHITE), n=6)
    line([(-0.82, 2.62), (-0.14, 2.64), (0.54, 2.62)], 0.035, GOLD, n=3, ow=0.006)
    # 꼭지: 금 구슬 · 가는 창
    disc((-0.14, 3.30), 0.045, GOLD, n=14, w=0.007)
    line([(-0.14, 3.34, 1), (-0.14, 3.52, 1)], [0.03, 0.008], GOLD, n=1, ow=0.005)
    disc((-0.14, 3.42), 0.025, GOLD, n=10, w=0.006)


def _leg(xt, xb, col):
    """코끼리 다리: 위가 굵고 발목에서 좁아졌다가 발이 둥글게 벌어짐."""
    xm = xt + (xb - xt) * 0.6
    fill([(xt - 0.16, 1.02), (xm - 0.13, 0.55), (xb - 0.12, 0.26), (xb - 0.15, 0.08), (xb - 0.13, 0.0, 1),
          (xb + 0.17, 0.0, 1), (xb + 0.17, 0.10), (xb + 0.13, 0.28), (xm + 0.14, 0.55), (xt + 0.16, 1.02)], col, n=4)


def arm_elephant():
    reset()
    if not BOARD:
        picture(-1.42, -0.20, 1.92, 2.95, 1.95, seed=3, rock_side='L', panel_side='R', tufts=13)
    G2 = '#737782'
    W5 = [0.30, 0.28, 0.27, 0.29]
    # 먼 다리 (짙은 회색)
    for x0, x1 in ((-0.70, -0.82), (0.48, 0.60)):
        _leg(x0, x1, G2)
    # 꼬리
    line([(-1.10, 1.32), (-1.20, 1.05), (-1.22, 0.70)], [0.04, 0.03, 0.025], GREY, n=4, ow=0.006)
    fill([(-1.22, 0.74), (-1.27, 0.58), (-1.22, 0.52), (-1.17, 0.58)], INK, n=3, ol=None)
    # 몸 (+ 머리)
    body = [(-1.15, 1.05), (-1.12, 1.42), (-0.88, 1.70), (-0.30, 1.82), (0.30, 1.82), (0.66, 1.80), (0.88, 1.98),
            (1.10, 2.03), (1.30, 1.93), (1.42, 1.70), (1.44, 1.45), (1.38, 1.22), (1.22, 1.10), (1.02, 1.04),
            (0.86, 0.86), (0.30, 0.72), (-0.40, 0.72), (-0.92, 0.80)]
    fill(body, GREY, n=8)
    # 코 (마디 주름 가는 선)
    trunk = [(1.36, 1.50), (1.44, 1.20), (1.47, 0.90), (1.44, 0.60), (1.50, 0.38), (1.62, 0.30), (1.72, 0.37),
             (1.70, 0.46)]
    line(trunk, [0.24, 0.21, 0.18, 0.15, 0.12, 0.09, 0.07, 0.05], GREY, n=6)
    for i, t in enumerate(range(2, 26, 2)):
        c = curve(trunk, 6)
        p = c[min(t * 2, len(c) - 2)]
        q = c[min(t * 2 + 1, len(c) - 1)]
        dx, dz = q[0] - p[0], q[1] - p[1]
        d = math.hypot(dx, dz) or 1
        hw = 0.07 * (1 - t / 30)
        hair([(p[0] - dz / d * hw, p[1] + dx / d * hw), (p[0] + dz / d * hw, p[1] - dx / d * hw)], '#5c606a',
             w=0.006, n=1)
    # 어금니 (흰 · 금 고리 둘)
    fill([(1.26, 1.16), (1.46, 1.06), (1.64, 1.04), (1.76, 1.12, 1), (1.62, 1.10), (1.46, 1.14), (1.30, 1.22)],
         WHITE, n=5)
    for x in (1.40, 1.52):
        hair([(x, 1.07), (x + 0.01, 1.15)], GOLD, w=0.03, n=1)
    # 가까운 다리 (발톱 흰 호)
    for x0, x1 in ((-0.52, -0.62), (0.72, 0.84)):
        _leg(x0, x1, GREY)
        for k in (-1, 0, 1):
            fill(arc((x1 + 0.02 + k * 0.085, 0.02), 0.04, 0, 180, 6) + [(x1 + 0.02 + k * 0.085 - 0.04, 0.02, 1)],
                 WHITE, n=1, w=0.006)
        for zz in (0.36, 0.44, 0.52):
            hair([(x1 - 0.11, zz), (x1 - 0.02, zz - 0.015), (x1 + 0.10, zz + 0.005)], '#5c606a', w=0.006, n=3)
        # 발목 금 방울 줄
        line([(x1 - 0.13, 0.24), (x1 + 0.13, 0.25)], 0.035, GOLD, n=1, ow=0.006)
        for k in (-1, 0, 1):
            disc((x1 + k * 0.09, 0.20), 0.025, GOLD, n=10, w=0.005)
    # 귀
    fill([(0.94, 1.72), (0.80, 1.58), (0.74, 1.30), (0.82, 1.08), (0.98, 1.00), (1.08, 1.16), (1.10, 1.50)],
         '#7f838e', n=6)
    hair([(0.92, 1.66), (0.83, 1.42), (0.86, 1.14), (0.98, 1.06)], PINK, w=0.012, n=5)
    # 눈 · 이마 장식 (금 판 + 붉은 술)
    fill([(1.17, 1.63), (1.23, 1.66), (1.28, 1.63), (1.23, 1.60)], WHITE, n=3, w=0.007)
    disc((1.225, 1.63), 0.018, INK, ol=None, n=10)
    fill([(1.18, 1.98), (1.32, 1.90), (1.40, 1.72), (1.32, 1.70), (1.20, 1.84)], P(GOLD, VERM, 'dots', 0.04, 0.16), n=4)
    line([(1.36, 1.72), (1.38, 1.60)], 0.018, GOLD, n=1, ow=0.005)
    fill([(1.36, 1.60), (1.41, 1.60), (1.42, 1.48, 1), (1.35, 1.48, 1)], VERM, n=2, w=0.006)
    # 깔개 (청금석 꽃무늬 · 주홍 테 · 금 메달리온 · 술)
    cap = [(-1.02, 1.62), (-0.70, 1.80), (0.0, 1.84), (0.60, 1.82), (0.70, 1.62), (0.70, 0.86, 1), (0.10, 0.78),
           (-0.60, 0.80), (-1.00, 0.92, 1)]
    fill(cap, P(LAPIS, GOLD, 'flower', 0.085, 0.11, VERM), n=6)
    line([(0.70, 1.62), (0.70, 0.86, 1), (0.10, 0.78), (-0.60, 0.80), (-1.00, 0.92, 1), (-1.02, 1.62)],
         0.10, P(VERM, GOLD, 'dots', 0.05, 0.13), n=6)
    for i in range(14):
        t = i / 13
        x = 0.66 - t * 1.62
        z = (0.86 - 0.06 * min(t, 0.4) / 0.4) if t < 0.4 else (0.80 + 0.12 * (t - 0.4) / 0.6)
        line([(x, z), (x, z - 0.10)], [0.025, 0.01], GOLD, n=1, ow=0.004)
        disc((x, z - 0.11), 0.022, VERM if i % 2 else GOLD, n=8, w=0.005)
    lobed((-0.15, 1.30), 0.30, 8, 0.22, GOLD, rot=0.0)
    lobed((-0.15, 1.30), 0.20, 8, 0.25, P(TURQ, WHITE, 'flower', 0.05, 0.12, VERM), rot=math.pi / 8, w=0.008)
    disc((-0.15, 1.30), 0.06, VERM, n=16, w=0.007)
    # 목걸이 방울
    line([(0.78, 1.86), (0.92, 1.30), (1.04, 1.06)], 0.04, VERM, n=4, ow=0.006)
    for t in (0.15, 0.45, 0.75):
        c = curve([(0.78, 1.86), (0.92, 1.30), (1.04, 1.06)], 6)
        p = c[int(t * (len(c) - 1))]
        disc((p[0] + 0.05, p[1] - 0.05), 0.045, GOLD, n=14, w=0.006)
    _howdah()
    _mahout()


# ===================================================================== 최면 피리 (뱀 부리기)
SNAKE = P(TURQ, LAPIS, 'diaper', 0.055, 0.28, GOLD)


def arm_s_flute():
    reset()
    if not BOARD:
        picture(-0.98, -0.18, 1.42, 2.82, 1.75, seed=7, rock_side='R', panel_side='L', tufts=12, hill=0.10)
    body = [(-0.02, 0.40), (-0.20, 0.80), (-0.04, 1.12), (0.40, 1.27), (0.92, 1.38), (1.06, 1.56), (0.88, 1.74),
            (0.44, 1.86), (0.16, 2.04), (0.06, 2.26)]
    bw = [0.25, 0.25, 0.24, 0.23, 0.22, 0.21, 0.20, 0.19, 0.18, 0.17]
    # 뱀 몸 전부 (피리 뒤로 지나는 쪽이 됨)
    line(body, bw, SNAKE, n=8, ow=0.010)
    hair([(p[0] + 0.02, p[1] - 0.03) for p in body[1:]], '#e8dcb0', w=0.022, n=6)
    # 피리 (갈대 나이: 금 띠 · 손가락 구멍 · 놋 물부리)
    f0, f1 = (0.34, 0.30), (0.98, 2.34)
    line([f0, f1], 0.085, '#d9b46a', n=1, ow=0.010)
    dx, dz = f1[0] - f0[0], f1[1] - f0[1]
    for t in (0.05, 0.30, 0.50, 0.92):
        a = (f0[0] + dx * t, f0[1] + dz * t)
        line([(a[0] - dx * 0.012, a[1] - dz * 0.012), (a[0] + dx * 0.012, a[1] + dz * 0.012)], 0.10, GOLD, n=1, ow=0.006)
    for t in (0.70, 0.76, 0.82, 0.88):
        disc((f0[0] + dx * t, f0[1] + dz * t), 0.016, INK, ol=None, n=8)
    line([(f1[0] - dx * 0.02, f1[1] - dz * 0.02), (f1[0] + dx * 0.04, f1[1] + dz * 0.04)], [0.10, 0.07], GOLD, n=1,
         ow=0.006)
    # 피리 앞으로 감기는 몸 (오른쪽으로 건너가는 쪽)
    seg = curve(body, 8)[20:38]
    line([(p[0], p[1]) for p in seg], [_wid(bw, p[2]) for p in seg], SNAKE, n=1, ow=0.010)
    # 두건: 넓은 삽 꼴 (터키석 비늘) + 크림 목 앞 · 붉은 목 띠
    H = (0.04, 2.44)
    hood = [(H[0] - 0.02, H[1] - 0.26, 1), (H[0] + 0.14, H[1] - 0.16), (H[0] + 0.25, H[1] + 0.02),
            (H[0] + 0.24, H[1] + 0.20), (H[0] + 0.12, H[1] + 0.30), (H[0] + 0.02, H[1] + 0.32),
            (H[0] - 0.10, H[1] + 0.30), (H[0] - 0.22, H[1] + 0.20), (H[0] - 0.25, H[1] + 0.02), (H[0] - 0.16, H[1] - 0.16)]
    fill(hood, SNAKE, n=6)
    fill([(H[0] - 0.02, H[1] - 0.22, 1), (H[0] + 0.08, H[1] - 0.10), (H[0] + 0.12, H[1] + 0.08), (H[0] + 0.07, H[1] + 0.24),
          (H[0] - 0.02, H[1] + 0.27), (H[0] - 0.10, H[1] + 0.22), (H[0] - 0.13, H[1] + 0.06), (H[0] - 0.10, H[1] - 0.10)],
         '#efe2b8', n=6, w=0.007)
    for k in range(3):
        z = H[1] - 0.04 + k * 0.08
        hair([(H[0] - 0.11, z), (H[0] - 0.02, z - 0.015), (H[0] + 0.10, z)], CRIM, w=0.022, n=3)
    # 머리: 옆모습, 오른쪽 (피리 끝) 을 내려다봄 · 금 눈 · 갈래 혀
    head = [(H[0] - 0.10, H[1] + 0.30), (H[0] - 0.08, H[1] + 0.40), (H[0] + 0.04, H[1] + 0.45), (H[0] + 0.20, H[1] + 0.42),
            (H[0] + 0.33, H[1] + 0.34, 1), (H[0] + 0.22, H[1] + 0.29), (H[0] + 0.08, H[1] + 0.27)]
    fill(head, TURQ, n=4)
    fill([(H[0] - 0.02, H[1] + 0.42), (H[0] + 0.12, H[1] + 0.44), (H[0] + 0.24, H[1] + 0.39), (H[0] + 0.10, H[1] + 0.38)],
         LAPIS, n=3, ol=None)
    disc((H[0] + 0.14, H[1] + 0.37), 0.026, GOLD, n=12, w=0.006)
    disc((H[0] + 0.145, H[1] + 0.37), 0.010, INK, ol=None, n=8)
    hair([(H[0] + 0.32, H[1] + 0.33), (H[0] + 0.44, H[1] + 0.29)], VERM, w=0.012, n=1)
    hair([(H[0] + 0.44, H[1] + 0.29), (H[0] + 0.50, H[1] + 0.31)], VERM, w=0.010, n=1)
    hair([(H[0] + 0.44, H[1] + 0.29), (H[0] + 0.49, H[1] + 0.25)], VERM, w=0.010, n=1)
    # 바구니 (마름모 그물 짜임 · 금 테) — 뱀 아래를 덮음
    BAS = P('#b5743a', '#6f3f1c', 'diaper', 0.07, 0.30, VERM)
    basket = [(-0.48, 0.52), (-0.52, 0.32), (-0.44, 0.10), (-0.26, 0.0, 1), (0.30, 0.0, 1), (0.48, 0.10), (0.56, 0.32),
              (0.52, 0.52)]
    fill(basket, BAS, n=5)
    line([(-0.54, 0.52), (0.0, 0.57), (0.56, 0.52)], 0.07, P(GOLD, VERM, 'dots', 0.04, 0.14), n=4)
    line([(-0.48, 0.18), (0.04, 0.15), (0.50, 0.18)], 0.04, LAPIS, n=4, ow=0.006)
    # 뚜껑 (바구니에 기대 둠, 비스듬히)
    with xf(-0.66, 0.02, 1.0, 18):
        fill([(-0.20, 0.0, 1), (0.20, 0.0, 1), (0.22, 0.10), (0.12, 0.20), (0.0, 0.23), (-0.12, 0.20), (-0.22, 0.10)],
             BAS, n=4)
        line([(-0.21, 0.04, 1), (0.21, 0.04, 1)], 0.04, GOLD, n=1, ow=0.006)
        disc((0.0, 0.26), 0.04, GOLD, n=12, w=0.006)
    # 가락: 피리 끝에서 뱀 쪽으로 피어오르는 금 구름띠
    if not BOARD:
        tchi((0.92, 2.66), 0.45, 0.62, mirror=True, col=GOLD, olc=INK)
        tchi((0.70, 2.95), 0.45, 0.48, mirror=False, col=GOLD, olc=INK)


# ===================================================================== 매혹 (장미와 나이팅게일)
def _leaf(c, ang, L, col=GREEN):
    a = math.radians(ang)
    ux, uz = math.cos(a), math.sin(a)
    nx, nz = -uz, ux
    w = L * 0.36
    pts = [c]
    K = 10
    for i in range(1, K):
        t = i / K
        s = math.sin(math.pi * t ** 0.8) * w * (1.04 if i % 2 else 0.97)
        pts.append((c[0] + ux * L * t + nx * s, c[1] + uz * L * t + nz * s))
    pts.append((c[0] + ux * L, c[1] + uz * L, 1))
    for i in range(K - 1, 0, -1):
        t = i / K
        s = math.sin(math.pi * t ** 0.8) * w * (1.04 if i % 2 else 0.97)
        pts.append((c[0] + ux * L * t - nx * s, c[1] + uz * L * t - nz * s))
    fill(pts, col, n=4)
    for t in (0.3, 0.5, 0.7):
        for sg in (-1, 1):
            hair([(c[0] + ux * L * t, c[1] + uz * L * t),
                  (c[0] + ux * L * (t + 0.12) + sg * nx * w * 0.55, c[1] + uz * L * (t + 0.12) + sg * nz * w * 0.55)],
                 '#c9d98a', w=0.005, n=1)
    hair([c, (c[0] + ux * L * 0.9, c[1] + uz * L * 0.9)], '#c9d98a', w=0.008, n=1)


def _rose(c, r):
    lobed(c, r, 6, 0.28, CRIM, rot=0.2)
    lobed(c, r * 0.80, 6, 0.30, VERM, rot=0.2 + math.pi / 6)
    lobed(c, r * 0.58, 5, 0.32, P(VERM, '#f0b090', 'dots', 0.035, 0.12), rot=0.5)
    lobed(c, r * 0.40, 5, 0.34, PINK, rot=0.5 + math.pi / 5, w=0.008)
    disc(c, r * 0.20, GOLD, n=16, w=0.008)
    for i in range(10):
        a = 2 * math.pi * i / 10
        disc((c[0] + math.cos(a) * r * 0.13, c[1] + math.sin(a) * r * 0.13), r * 0.025, INK, ol=None, n=6)
    for i in range(12):        # 꽃잎 결 가는 선
        a = 2 * math.pi * (i + 0.5) / 12 + 0.2
        hair([(c[0] + math.cos(a) * r * 0.62, c[1] + math.sin(a) * r * 0.62),
              (c[0] + math.cos(a) * r * 0.88, c[1] + math.sin(a) * r * 0.88)], '#7a1626', w=0.006, n=1)


def _bud(c, ang, L):
    a = math.radians(ang)
    ux, uz = math.cos(a), math.sin(a)
    nx, nz = -uz, ux
    w = L * 0.34
    fill([(c[0] + nx * w * 0.6, c[1] + nz * w * 0.6), (c[0] + ux * L * 0.5 + nx * w, c[1] + uz * L * 0.5 + nz * w),
          (c[0] + ux * L, c[1] + uz * L, 1), (c[0] + ux * L * 0.5 - nx * w, c[1] + uz * L * 0.5 - nz * w),
          (c[0] - nx * w * 0.6, c[1] - nz * w * 0.6)], VERM, n=4)
    for s in (-1, 1):
        fill([(c[0], c[1]), (c[0] + ux * L * 0.55 + s * nx * w * 0.9, c[1] + uz * L * 0.55 + s * nz * w * 0.9, 1),
              (c[0] + ux * L * 0.2 + s * nx * w * 0.2, c[1] + uz * L * 0.2 + s * nz * w * 0.2)], GREEN, n=2, w=0.006)


def _bulbul():
    """나이팅게일 (불불): 올리브 갈색 등 · 비늘 깃 날개 · 크림 가슴 잔 점 · 검은 볏 · 흰 뺨 · 붉은 꽁지 밑. 오른쪽 보고 노래."""
    BK = '#6d5a3a'
    # 꽁지 (길게 아래 왼쪽)
    fill([(-0.50, 1.00), (-0.80, 0.70), (-0.92, 0.52, 1), (-0.84, 0.50), (-0.70, 0.62), (-0.46, 0.90)],
         P(BK, '#3c2f1e', 'stripe', 0.05, 0.25), n=4)
    # 몸
    body = [(-0.48, 0.96), (-0.36, 1.18), (-0.20, 1.30), (-0.06, 1.38), (0.04, 1.46), (0.06, 1.40), (0.02, 1.24),
            (-0.06, 1.06), (-0.20, 0.94), (-0.36, 0.90)]
    fill(body, BK, n=6)
    # 가슴 (크림 + 잔 점)
    fill([(0.03, 1.38), (0.02, 1.22), (-0.06, 1.06), (-0.20, 0.95), (-0.32, 0.92), (-0.18, 1.08), (-0.06, 1.24)],
         P('#efe2c4', '#8a6a44', 'dots', 0.03, 0.12), n=5, w=0.006)
    fill([(-0.40, 0.92), (-0.30, 0.90), (-0.36, 0.84)], VERM, n=2, w=0.006)         # 붉은 꽁지 밑
    # 날개 (비늘 깃 · 금 가는 테)
    wing = [(-0.30, 1.22), (-0.10, 1.30), (0.0, 1.24), (-0.10, 1.10), (-0.30, 0.98), (-0.56, 0.86), (-0.50, 0.98)]
    fill(wing, P('#5a4a2e', GOLD, 'diaper', 0.04, 0.22, '#3c2f1e'), n=6)
    for i in range(4):
        x = -0.48 + i * 0.07
        hair([(x, 0.90 + i * 0.035), (x + 0.10, 1.02 + i * 0.03)], '#2a1a12', w=0.006, n=1)
    # 머리 + 검은 볏
    head = [(0.0, 1.36), (-0.02, 1.48), (0.04, 1.58), (0.14, 1.60), (0.21, 1.54), (0.22, 1.47), (0.16, 1.40),
            (0.08, 1.36)]
    fill(head, '#2c241c', n=5)
    fill([(0.02, 1.56), (-0.04, 1.70, 1), (0.08, 1.62), (0.14, 1.60)], '#2c241c', n=3)
    fill([(0.10, 1.40), (0.18, 1.42), (0.16, 1.48), (0.10, 1.47)], WHITE, n=3, w=0.006)      # 흰 뺨
    disc((0.15, 1.53), 0.022, WHITE, n=10, w=0.005)
    disc((0.155, 1.53), 0.012, INK, ol=None, n=8)
    # 부리 (벌림: 노래)
    poly([(0.21, 1.53), (0.32, 1.56), (0.22, 1.50)], '#3a2e22', w=0.005)
    poly([(0.21, 1.49), (0.31, 1.47), (0.21, 1.47)], '#3a2e22', w=0.005)
    # 발 (가지 쥠)
    for x in (-0.16, -0.06):
        hair([(x, 0.98), (x - 0.02, 0.86), (x + 0.04, 0.84)], '#5a3a24', w=0.012, n=2)


def arm_m_charm():
    reset()
    if not BOARD:
        picture(-1.12, -0.18, 1.16, 2.12, 1.62, seed=11, rock_side='L', panel_side='R', tufts=11, hill=0.08)
    # 가지 (아래 왼쪽에서 올라와 장미로) + 가시
    stem = [(-0.95, -0.05), (-0.60, 0.40), (-0.20, 0.78), (0.20, 1.05), (0.42, 1.35), (0.48, 1.55)]
    line(stem, [0.07, 0.065, 0.06, 0.055, 0.05, 0.045], '#5c6a2e', n=6, ow=0.008)
    c = curve(stem, 6)
    for i in range(3, len(c) - 3, 4):
        p, q = c[i], c[i + 1]
        dx, dz = q[0] - p[0], q[1] - p[1]
        d = math.hypot(dx, dz) or 1
        s = 1 if (i // 4) % 2 else -1
        poly([(p[0] + s * (-dz / d) * 0.025, p[1] + s * (dx / d) * 0.025),
              (p[0] + s * (-dz / d) * 0.07 + dx / d * 0.03, p[1] + s * (dx / d) * 0.07 + dz / d * 0.03),
              (p[0] + dx / d * 0.04, p[1] + dz / d * 0.04)], '#5c6a2e', w=0.005)
    # 곁가지 + 봉오리
    line([(-0.40, 0.58), (-0.62, 0.92), (-0.66, 1.18)], [0.04, 0.035, 0.03], '#5c6a2e', n=4, ow=0.007)
    _bud((-0.66, 1.18), 95, 0.22)
    line([(0.30, 1.18), (0.66, 1.22), (0.86, 1.06)], [0.04, 0.035, 0.03], '#5c6a2e', n=4, ow=0.007)
    _bud((0.86, 1.06), -35, 0.20)
    # 잎
    for (x, z, a, L) in ((-0.78, 0.20, 160, 0.30), (-0.50, 0.48, 20, 0.30), (-0.28, 0.70, 150, 0.28),
                         (0.08, 0.96, 10, 0.30), (0.30, 1.16, 140, 0.26), (0.55, 1.20, 60, 0.24),
                         (-0.56, 0.86, 170, 0.24), (0.70, 1.14, -80, 0.22)):
        _leaf((x, z), a, L, GREEN if (int(x * 10) % 2) else '#3f7848')
    # 새는 가지 위 (왼쪽), 장미는 오른쪽 위
    with xf(-0.02, -0.12):
        _bulbul()
    _rose((0.50, 1.72), 0.44)
    # 노래 (부리에서 피어오르는 금 구름띠)
    if not BOARD:
        with xf(-0.42, 1.78, 0.55, 15, mirror=True):
            tchi((0, 0), 0.45, 1.0, col=GOLD, olc=INK)


# ===================================================================== 태양 렌즈 (아스트롤라베)
def _flame(c, ang, L, w, outer=VERM, inner=GOLD):
    a = math.radians(ang)
    ux, uz = math.cos(a), math.sin(a)
    nx, nz = -uz, ux

    def Q(t, s):
        bend = 0.2 * t * t * L
        return (c[0] + ux * t * L + nx * (s * w * (1 - t) ** 0.8 + bend), c[1] + uz * t * L + nz * (s * w * (1 - t) ** 0.8 + bend))
    fill([Q(0, -1), Q(0.35, -1.05), Q(0.7, -0.7), (*Q(1, 0), 1), Q(0.7, 0.7), Q(0.35, 1.05), Q(0, 1), Q(-0.12, 0)],
         outer, n=4, w=0.008)
    fill([Q(0.05, -0.5), Q(0.4, -0.5), (*Q(0.75, 0), 1), Q(0.4, 0.5), Q(0.05, 0.5)], inner, n=4, ol=None)


def arm_r_magnifier():
    reset()
    if not BOARD:
        picture(-1.06, -0.14, 1.74, 2.40, 1.50, seed=19, night=True, rock_side='R', panel_side='L', tufts=12, hill=0.08)
    C = (0.0, 1.0)
    R = 0.86
    BR = '#b08030'      # 놋쇠 (금박보다 짙게)
    # 햇빛: 렌즈에서 모여 오른쪽 아래로 꽂힘 (판 컷은 짧게)
    tip = (1.45, 0.18) if not BOARD else (1.18, 0.40)
    fill([(0.10, 1.12), (tip[0], tip[1], 1), (0.14, 0.86)], P(GOLD, '#f4e2a0', 'stripe', 0.05, 0.4), n=1, w=0.008)
    hair([(0.12, 0.99), tip], VERM, w=0.018, n=1)
    for k, a in enumerate((-60, -20, 20, 60, 100, 140, 180)):
        _flame(tip, a - 25, 0.20 if k % 2 else 0.28, 0.06)
    disc(tip, 0.06, GOLD, n=12, w=0.006)
    # 왕좌 (쿠르시): 잎 꼴 금 판 + 청금석 · 터키석 박음 + 고리걸이 + 고리
    thr = [(-0.30, 1.70, 1), (-0.36, 1.86), (-0.30, 1.98), (-0.18, 2.06), (-0.10, 2.16), (0.0, 2.22, 1),
           (0.10, 2.16), (0.18, 2.06), (0.30, 1.98), (0.36, 1.86), (0.30, 1.70, 1)]
    fill(thr, BR, n=4)
    lobed((0.0, 1.98), 0.10, 4, 0.3, P(LAPIS, GOLD, 'dots', 0.03, 0.14), rot=math.pi / 4, w=0.007)
    for m in (-1, 1):
        fill([(m * 0.14, 1.84), (m * 0.24, 1.88), (m * 0.20, 1.96), (m * 0.12, 1.92)], TURQ, n=3, w=0.006)
    poly([(-0.05, 2.20), (0.05, 2.20), (0.05, 2.32), (-0.05, 2.32)], BR, w=0.007)
    ring((0.0, 2.46), 0.13, 0.045, BR, ol=None)
    ring((0.0, 2.46), 0.155, 0.008, INK); ring((0.0, 2.46), 0.105, 0.008, INK)
    # 어미판 (테두리 눈금 고리)
    disc(C, R, BR, n=64)
    ring(C, R * 0.90, 0.006, INK, n=64)
    for i in range(72):
        a = 2 * math.pi * i / 72
        L = 0.06 if i % 6 == 0 else 0.03
        hair([(C[0] + math.cos(a) * R * 0.96, C[1] + math.sin(a) * R * 0.96),
              (C[0] + math.cos(a) * (R * 0.96 - L), C[1] + math.sin(a) * (R * 0.96 - L))], INK, w=0.005, n=1)
    # 판 (청금석 + 금 가는 선: 높이 원 · 지평선)
    disc(C, R * 0.78, LAPIS, n=56, w=0.008)
    for k in range(5):
        rr = R * (0.18 + 0.11 * k)
        line(circ((C[0], C[1] + 0.10 + 0.03 * k), rr, 40), 0.006, GOLD, n=1, ol=None, closed=True) if rr < R * 0.6 else None
    hair([(C[0] - R * 0.76, C[1] - 0.06), (C[0], C[1] - 0.20), (C[0] + R * 0.76, C[1] - 0.06)], GOLD, w=0.006, n=6)
    hair([(C[0] - R * 0.78, C[1], 1), (C[0] + R * 0.78, C[1], 1)], GOLD, w=0.006, n=1)
    hair([(C[0], C[1] - R * 0.78, 1), (C[0], C[1] + R * 0.78, 1)], GOLD, w=0.006, n=1)
    # 레테 (금 투각: 황도 고리 + 불꽃 꼴 별 바늘 + 덩굴)
    ring((C[0], C[1] + 0.16), 0.46, 0.05, BR, ol=None)
    ring((C[0], C[1] + 0.16), 0.485, 0.006, INK); ring((C[0], C[1] + 0.16), 0.435, 0.006, INK)
    for k, a in enumerate((20, 75, 130, 200, 250, 300, 345)):
        r0 = 0.30
        ar = math.radians(a)
        base = (C[0] + math.cos(ar) * r0, C[1] + math.sin(ar) * r0)
        tipp = (C[0] + math.cos(ar + 0.25) * 0.68, C[1] + math.sin(ar + 0.25) * 0.68)
        mid = (C[0] + math.cos(ar + 0.05) * 0.50, C[1] + math.sin(ar + 0.05) * 0.50)
        line([base, mid, tipp], [0.05, 0.04, 0.008], BR, n=4, ow=0.005)
        hair(spiral((base[0] + math.cos(ar - 1.2) * 0.06, base[1] + math.sin(ar - 1.2) * 0.06), 0.05, 0.9, n=8),
             BR, w=0.018, n=1)
    ring(C, 0.30, 0.035, BR, ol=None)
    ring(C, 0.32, 0.005, INK); ring(C, 0.282, 0.005, INK)
    # 자 (가로지르는 가는 금 막대)
    line([(-0.80, 0.70, 1), (0.80, 1.30, 1)], 0.05, BR, n=1, ow=0.006)
    # 가운데 렌즈: 수정 (옅은 터키석) 안에 해 얼굴 없이 빛살 해
    disc(C, 0.20, '#cfe9e2', n=32, w=0.010)
    for i in range(12):
        a = 2 * math.pi * i / 12
        L = 0.17 if i % 2 == 0 else 0.13
        fill([(C[0] + math.cos(a - 0.12) * 0.08, C[1] + math.sin(a - 0.12) * 0.08),
              (C[0] + math.cos(a) * L, C[1] + math.sin(a) * L, 1),
              (C[0] + math.cos(a + 0.12) * 0.08, C[1] + math.sin(a + 0.12) * 0.08)], GOLD, n=1, w=0.005)
    disc(C, 0.085, VERM, n=20, w=0.007)
    disc((C[0] - 0.03, C[1] + 0.03), 0.025, '#f6d9a0', ol=None, n=10)


WEAPONS = {
    'arm_elephant': (arm_elephant, (0, 0), NAVY),
    'arm_s_flute': (arm_s_flute, (0, 0), NAVY),
    'arm_m_charm': (arm_m_charm, (0, 0), NAVY),
    'arm_r_magnifier': (arm_r_magnifier, (0, 0), NAVY),
}


# ===================================================================== 13차 (25종 옮김): 대분신 (마주 본 공작 한 쌍) ·
# 가속 (날개 달린 말) · 홍수 (누흐의 방주) · 원반 (카샨 광택 접시) · 감시의 눈 (부테 눈 부적)
def _peacock():
    """공작 (오른쪽 봄, 발 = z 0): 청금석 몸 · 긴 목 · 볏 · 눈 무늬 꼬리 (아래 뒤로 늘어짐)."""
    TAIL = P(GREEN, DGREEN, 'diaper', 0.06, 0.26, GOLD)
    tail = [(-0.22, 0.82), (-0.62, 0.78), (-0.98, 0.6), (-1.22, 0.36), (-1.3, 0.14, 1), (-1.05, 0.2), (-0.72, 0.36),
            (-0.36, 0.56)]
    fill(tail, TAIL, n=5)
    for k in range(7):
        t = (k + 0.5) / 7
        x = -0.3 - 0.95 * t
        z = 0.7 - 0.5 * t ** 1.2 + 0.06 * (k % 2) - 0.03
        hair([(-0.25, 0.7), (x, z)], GOLD, w=0.006, n=1)
        disc((x, z), 0.07, GOLD, n=14, w=0.006)
        disc((x, z), 0.048, TURQ, n=12, ol=None)
        disc((x + 0.006, z), 0.024, LAPIS, ol=None, n=10)
    # 다리
    for x in (-0.04, 0.1):
        line([(x, 0.58), (x + 0.02, 0.06)], 0.03, '#9a8a78', n=1, ow=0.006)
        hair([(x + 0.02, 0.04), (x + 0.12, 0.0)], INK, w=0.014, n=1)
        hair([(x + 0.02, 0.04), (x - 0.08, 0.01)], INK, w=0.014, n=1)
    # 몸 (청금석 + 금 점)
    body = [(0.12, 0.56), (0.24, 0.72), (0.26, 0.9), (0.18, 1.0), (0.0, 0.98), (-0.26, 0.86), (-0.42, 0.68),
            (-0.28, 0.56)]
    fill(body, P(ULTRA, GOLD, 'dots', 0.05, 0.12), n=5)
    # 날개 (황토 깃 줄)
    fill([(0.04, 0.92), (-0.24, 0.84), (-0.46, 0.66), (-0.2, 0.64), (0.06, 0.74)],
         P(OCHRE, BROWN, 'stripe', 0.04, 0.3), n=4)
    for i in range(3):
        hair([(-0.06 - i * 0.12, 0.88 - i * 0.06), (-0.12 - i * 0.12, 0.66)], BROWN, w=0.006, n=1)
    # 목 · 머리 · 볏 · 부리
    line([(0.14, 0.92), (0.26, 1.14), (0.22, 1.34), (0.3, 1.5)], [0.12, 0.09, 0.07, 0.07], P(ULTRA, TURQ, 'dots', 0.04,
         0.14), n=5)
    disc((0.33, 1.53), 0.075, ULTRA, n=16)
    fill([(0.3, 1.5), (0.38, 1.49), (0.36, 1.55)], WHITE, n=1, ol=None)
    disc((0.35, 1.56), 0.014, INK, ol=None, n=8)
    poly([(0.39, 1.56), (0.5, 1.51), (0.39, 1.49)], OCHRE, w=0.006)
    for a in (100, 80, 60):
        tip = (0.31 + math.cos(math.radians(a)) * 0.22, 1.58 + math.sin(math.radians(a)) * 0.22)
        hair([(0.31, 1.6), tip], INK, w=0.008, n=1)
        disc(tip, 0.028, TURQ, n=10, w=0.006)


def _cypress(x, z, h):
    """사이프러스 (짙은 초록 불꽃 꼴) + 감아 오르는 꽃 덩굴."""
    fill([(x, z, 1), (x + h * 0.13, z + h * 0.18), (x + h * 0.12, z + h * 0.55), (x + h * 0.05, z + h * 0.85),
          (x, z + h, 1), (x - h * 0.05, z + h * 0.85), (x - h * 0.12, z + h * 0.55), (x - h * 0.13, z + h * 0.18)],
         P(DGREEN, '#3f7848', 'stripe', 0.05, 0.3), n=4)
    vine = [(x - h * 0.1, z + h * 0.1), (x + h * 0.08, z + h * 0.3), (x - h * 0.08, z + h * 0.5),
            (x + h * 0.06, z + h * 0.7), (x - h * 0.02, z + h * 0.86)]
    hair(vine, GREEN, w=0.012, n=4)
    for i, p in enumerate(vine):
        lobed(p, 0.04, 5, 0.45, (PINK, WHITE, VERM)[i % 3], rot=i, w=0.006)


def arm_m_cloneX():
    reset()
    if not BOARD:
        picture(-1.75, -0.18, 1.75, 2.6, 1.55, seed=23, rock_side='LR', panel_side='R', tufts=10, hill=0.08)
    _cypress(0.0, 0.0, 1.5 if not BOARD else 1.3)
    with xf(-0.82, 0.0):
        _peacock()
    with xf(0.82, 0.0, 1.0, 0.0, True):
        _peacock()
    if not BOARD:
        # 두 부리 사이 금 구름띠 (같은 것이 둘로)
        tchi((0.0, 1.82), 0.35, 0.5, col=GOLD, olc=INK)


# ===================================================================== 가속 (날개 달린 흰 말, 하늘을 달림)
def _wing(root, s=1.0):
    """페르시아 천사 날개: 금 · 주홍 · 군청 겹 깃 (뒤 위로 솟음)."""
    rx, rz = root
    for k, (ang, L, col) in enumerate(((150, 1.25, ULTRA), (138, 1.35, TURQ), (126, 1.3, VERM), (114, 1.2, GOLD),
                                       (102, 1.05, ULTRA), (92, 0.9, VERM))):
        a = math.radians(ang)
        ux, uz = math.cos(a), math.sin(a)
        nx, nz = -uz, ux
        L *= s
        w = 0.11 * s
        fill([(rx, rz), (rx + ux * L * 0.5 + nx * w, rz + uz * L * 0.5 + nz * w),
              (rx + ux * L, rz + uz * L, 1), (rx + ux * L * 0.5 - nx * w * 0.6, rz + uz * L * 0.5 - nz * w * 0.6)],
             col, n=4, w=0.008)
        hair([(rx + ux * L * 0.15, rz + uz * L * 0.15), (rx + ux * L * 0.9, rz + uz * L * 0.9)], WHITE, w=0.006, n=1)
    # 어깨 덮깃 (금 비늘)
    fill([(rx + 0.05, rz - 0.05), (rx - 0.35 * s, rz + 0.25 * s), (rx - 0.2 * s, rz + 0.55 * s),
          (rx + 0.1 * s, rz + 0.35 * s)], P(GOLD, VERM, 'diaper', 0.05, 0.25), n=4)


def _winghorse():
    W = '#f2ece0'
    # 먼 다리
    for pts in ([(0.45, 0.9), (0.62, 0.62), (0.82, 0.56)], [(-0.5, 0.9), (-0.72, 0.62), (-0.98, 0.5)]):
        line(pts, [0.09, 0.06, 0.05], '#d8d0c0', n=4)
        poly([pts[-1], (pts[-1][0] + 0.07, pts[-1][1] - 0.03), (pts[-1][0] + 0.02, pts[-1][1] - 0.07)], INK, w=0.004)
    _wing((0.0, 1.2), 1.0)
    # 꼬리 (헤나 물들여 묶음)
    line([(-0.78, 1.06), (-1.02, 1.2), (-1.22, 1.08), (-1.3, 0.86)], [0.08, 0.09, 0.08, 0.04], OCHRE, n=5)
    line([(-0.98, 1.17), (-1.02, 1.24)], 0.05, VERM, n=1)
    body = [(-0.7, 1.2), (-0.2, 1.18), (0.35, 1.2), (0.7, 1.5), (0.95, 1.78), (1.0, 1.94, 1), (1.06, 1.8), (1.38, 1.55),
            (1.32, 1.46), (1.12, 1.5), (0.95, 1.38), (0.75, 1.1), (0.62, 0.9), (0.2, 0.82), (-0.4, 0.84),
            (-0.78, 0.95), (-0.8, 1.1)]
    fill(body, W, n=6)
    # 갈기 (주홍 가닥)
    for k in range(6):
        t = k / 5
        x, z = 0.95 - 0.3 * t, 1.78 - 0.4 * t
        fill([(x, z), (x - 0.12, z + 0.02), (x - 0.18, z - 0.06, 1), (x - 0.05, z - 0.06)], VERM, n=2, w=0.006)
    # 안장 깔개 (진홍 꽃무늬 + 금 술)
    fill([(-0.42, 1.19), (0.3, 1.21), (0.34, 0.98), (0.1, 0.9, 1), (-0.36, 0.9, 1), (-0.48, 1.0)],
         P(CRIM, GOLD, 'flower', 0.06, 0.18, WHITE), n=4)
    line([(-0.36, 0.9), (0.1, 0.9)], 0.04, GOLD, n=1, ow=0.006)
    for x in (-0.3, -0.18, -0.06, 0.06):
        hair([(x, 0.88), (x, 0.8)], GOLD, w=0.012, n=1)
    fill([(-0.1, 1.2), (0.12, 1.22), (0.1, 1.3), (-0.08, 1.3)], P(LAPIS, GOLD, 'dots', 0.03, 0.14), n=2)
    # 머리 굴레 (금) · 눈 · 콧구멍
    hair([(0.98, 1.84), (1.08, 1.64), (1.2, 1.5)], GOLD, w=0.02, n=3)
    hair([(1.05, 1.66), (1.3, 1.58)], GOLD, w=0.02, n=1)
    disc((1.1, 1.72), 0.022, INK, ol=None, n=8)
    disc((1.33, 1.53), 0.012, INK, ol=None, n=6)
    line([(0.7, 1.32), (0.62, 1.04), (0.6, 0.92)], 0.05, P(GOLD, VERM, 'dots', 0.03, 0.15), n=3, ow=0.005)  # 가슴띠
    # 가까운 다리 (날듯이 앞뒤로 뻗음)
    for pts in ([(0.55, 0.95), (0.9, 0.76), (1.2, 0.72)], [(-0.6, 0.95), (-0.9, 0.76), (-1.2, 0.64)]):
        line(pts, [0.1, 0.065, 0.05], W, n=4)
        poly([pts[-1], (pts[-1][0] + 0.08, pts[-1][1] - 0.03), (pts[-1][0] + 0.02, pts[-1][1] - 0.08)], INK, w=0.004)
        for p in pts[1:]:
            hair([(p[0] - 0.05, p[1] + 0.02), (p[0] + 0.05, p[1] - 0.02)], VERM, w=0.012, n=1)


def arm_m_haste():
    reset()
    if not BOARD:
        picture(-1.55, -0.3, 1.7, 2.75, 0.9, seed=29, rock_side='R', panel_side='L', tufts=8, hill=0.06)
        for c, L, s, m in (((-1.0, 0.55), 0.55, 0.9, True), ((0.4, 0.42), 0.6, 1.0, False), ((1.1, 2.3), 0.45, 0.7, True)):
            tchi(c, L, s, mirror=m)
    with xf(0.0, 0.15 if not BOARD else 0.0):
        _winghorse()
    if not BOARD:
        # 빠르기: 발 뒤로 금 구름띠
        tchi((-1.35, 1.05), 0.4, 0.55, col=GOLD, olc=INK)


# ===================================================================== 홍수 (누흐의 방주가 큰 물결에 올라탐)
WATER = P('#7f97b2', '#c9d6e2', 'stripe', 0.045, 0.18)


def _wave(x0, x1, z, h, curl=1):
    """은빛 물결 한 줄: 볼록 마루 + 끝마다 말린 거품 소용돌이 (흰 가는 선)."""
    n = 4
    pts = [(x1, z - h, 1), (x0, z - h, 1)]
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t, z + h * 0.35 * math.sin(math.pi * t * 2 + 0.5) * 0.5 + (0.2 * h if i % 2 else 0)))
    fill(pts, WATER, n=4)
    for i in range(n):
        t = (i + 0.5) / n
        c = (x0 + (x1 - x0) * t, z + h * 0.1)
        hair(spiral(c, h * 0.35, 1.2, ccw=(i % 2 == 0)), WHITE, w=0.012, n=2)
        hair(arc((c[0], c[1] - h * 0.3), h * 0.5, 30, 150, 8), WHITE, w=0.008, n=1)


def _ark():
    # 선체 (뱃머리 · 고물이 높이 솟은 나무배, 판자 줄)
    hull = [(-1.15, 1.05), (-1.0, 0.72), (-0.7, 0.5), (0.0, 0.44), (0.7, 0.5), (1.0, 0.72), (1.22, 1.12), (1.3, 1.2, 1),
            (1.08, 1.0), (0.8, 0.86, 1), (-0.8, 0.86, 1), (-1.02, 0.98)]
    fill(hull, P(BROWN, OCHRE, 'stripe', 0.06, 0.18), n=5)
    hair([(-0.95, 0.75), (0.0, 0.6), (0.98, 0.76)], OCHRE, w=0.02, n=4)
    for x in (-0.6, -0.2, 0.2, 0.6):
        disc((x, 0.72), 0.04, GOLD, n=10, w=0.006)
    # 집 (선실: 주홍 벽 + 터키석 돔 + 창)
    poly([(-0.55, 0.86), (0.45, 0.86), (0.45, 1.28), (-0.55, 1.28)], P(VERM, GOLD, 'dots', 0.05, 0.12))
    for x in (-0.35, -0.05, 0.25):
        fill([(x - 0.07, 0.9, 1), (x + 0.07, 0.9, 1), (x + 0.07, 1.1), (x, 1.18, 1), (x - 0.07, 1.1)], LAPIS, n=2,
             w=0.006)
    fill([(-0.45, 1.28), (0.35, 1.28), (0.3, 1.42), (0.12, 1.6), (-0.05, 1.68, 1), (-0.22, 1.6), (-0.4, 1.42)],
         P(TURQ, LAPIS, 'diaper', 0.06, 0.25, WHITE), n=4)
    line([(-0.05, 1.68), (-0.05, 1.86)], 0.02, GOLD, n=1, ow=0.005)
    disc((-0.05, 1.9), 0.04, GOLD, n=10, w=0.006)
    # 돛대 + 흰 돛 (바람에 부풂)
    line([(0.75, 0.86), (0.75, 2.05)], 0.035, BROWN, n=1, ow=0.006)
    fill([(0.78, 1.95), (1.15, 1.8), (1.25, 1.45), (1.12, 1.15, 1), (0.78, 1.2)], P(WHITE, '#d8ccb0', 'stripe', 0.05,
                                                                                    0.15), n=4)
    if not BOARD:
        # 누흐 (흰 터번 · 초록 옷 · 금 불꽃 후광)
        for k, a in enumerate(range(40, 141, 25)):
            fill([(-0.85 + math.cos(math.radians(a)) * 0.1, 1.28 + math.sin(math.radians(a)) * 0.1),
                  (-0.85 + math.cos(math.radians(a)) * 0.26, 1.28 + math.sin(math.radians(a)) * 0.3, 1),
                  (-0.85 + math.cos(math.radians(a + 12)) * 0.1, 1.28 + math.sin(math.radians(a + 12)) * 0.1)],
                 GOLD, n=1, w=0.005)
        poly([(-0.98, 0.86), (-0.72, 0.86), (-0.75, 1.12), (-0.95, 1.12)], GREEN)
        disc((-0.85, 1.2), 0.07, SKIN, n=12, w=0.006)
        fill([(-0.93, 1.24), (-0.85, 1.32), (-0.77, 1.24), (-0.85, 1.22)], WHITE, n=3, w=0.006)
        fill([(-0.86, 1.16), (-0.8, 1.15), (-0.84, 1.08)], WHITE, n=2, w=0.005)


def arm_m_flood():
    reset()
    if not BOARD:
        picture(-1.75, -0.35, 1.75, 2.6, 1.2, seed=31, rock_side='L', panel_side='R', tufts=5, hill=0.05)
    # 뒤 물결 -> 방주 -> 앞 큰 물결 (아래에서 솟아 밀어 올림)
    _wave(-1.75 if not BOARD else -1.4, 1.75 if not BOARD else 1.45, 0.65, 0.26)
    _ark()
    _wave(-1.6 if not BOARD else -1.35, 1.6 if not BOARD else 1.35, 0.34, 0.34)
    # 마루에서 솟구친 물보라 (말린 혀 셋)
    for c, s, m in (((-1.25, 0.6), 0.55, True), ((1.3, 0.62), 0.55, False)):
        with xf(c[0], c[1], s, 25 if m else -25, m):
            fill([(0.0, 0.0), (0.2, 0.3), (0.12, 0.62), (0.3, 0.72), (0.42, 0.58), (0.34, 0.5), (0.3, 0.2), (0.25, 0.0)],
                 WATER, n=4)
            hair(spiral((0.3, 0.62), 0.08, 1.2), WHITE, w=0.012, n=2)


# ===================================================================== 원반 (돌며 날아가는 카샨 광택 접시)
def _plate_pts(c, r, n=40, tilt=0.48, rot=-14.0):
    t = math.radians(rot)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        u, v = math.cos(a) * r, math.sin(a) * r * tilt
        out.append((c[0] + u * math.cos(t) - v * math.sin(t), c[1] + u * math.sin(t) + v * math.cos(t)))
    return out


def _pm(c, u, v, tilt=0.48, rot=-14.0):
    t = math.radians(rot)
    v *= tilt
    return (c[0] + u * math.cos(t) - v * math.sin(t), c[1] + u * math.sin(t) + v * math.cos(t))


def arm_sp_disc():
    reset()
    C = (0.0, 1.0)
    if not BOARD:
        picture(-1.7, -0.1, 1.5, 2.3, 1.0, seed=37, rock_side='R', panel_side='L', tufts=9, hill=0.07)
    # 도는 결 (뒤에서 따라오는 구름띠 · 가는 금 활)
    # 도는 결: 접시 둘레를 따라 뒤쪽에 겹친 활 (금 · 흰 · 군청), 손잡이처럼 보이지 않게 둘레에 붙임
    for k, col in enumerate((GOLD, WHITE, ULTRA, GOLD)):
        r = 1.02 + k * 0.09
        a0, a1 = 150 - k * 4, 215 + k * 3
        line(_plate_pts(C, r, 60)[int(60 * a0 / 360):int(60 * a1 / 360)], [0.05, 0.035, 0.012][min(k, 2)] + 0.02, col,
             n=2, ow=0.006)
        line(_plate_pts(C, r, 60)[int(60 * (a0 + 180) / 360):int(60 * (a1 + 180) / 360)], 0.03, col, n=2, ow=0.006)
    # 접시 아래 두께 (굽 그늘)
    fill(_plate_pts((C[0] + 0.02, C[1] - 0.07), 0.95), '#9fb0c0', n=2)
    fill(_plate_pts(C, 0.95), WHITE, n=2)
    line(_plate_pts(C, 0.88), 0.07, ULTRA, n=1, ol=None, closed=True)
    line(_plate_pts(C, 0.88, 64), 0.012, GOLD, n=1, ol=None, closed=True)
    # 테 안 잔 무늬 (광택 갈색 반원 줄)
    for i in range(20):
        a = 2 * math.pi * i / 20
        p = _pm(C, math.cos(a) * 0.76, math.sin(a) * 0.76)
        fill([_pm(C, math.cos(a - 0.1) * 0.7, math.sin(a - 0.1) * 0.7), p,
              _pm(C, math.cos(a + 0.1) * 0.7, math.sin(a + 0.1) * 0.7)], OCHRE, n=1, ol=None)
    # 가운데 샴사 (여덟 뿔 별, 광택 금 + 청록)
    star = []
    for i in range(16):
        a = 2 * math.pi * i / 16
        r = 0.58 if i % 2 == 0 else 0.36
        star.append((*_pm(C, math.cos(a) * r, math.sin(a) * r), 1))
    fill(star, P(OCHRE, '#7a4a2c', 'dots', 0.04, 0.14), n=1, w=0.008)
    fill(_plate_pts(C, 0.3, 28), TURQ, n=2, w=0.008)
    fill(_plate_pts(C, 0.17, 20), P(LAPIS, GOLD, 'dots', 0.03, 0.14), n=2, w=0.006)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        hair([_pm(C, math.cos(a) * 0.32, math.sin(a) * 0.32), _pm(C, math.cos(a) * 0.5, math.sin(a) * 0.5)], INK,
             w=0.006, n=1)


# ===================================================================== 감시의 눈 (부테 꼴 눈 부적 + 불꽃 후광)
BOTEH = [(0.0, 0.2), (0.44, 0.34), (0.66, 0.68), (0.64, 1.06), (0.48, 1.38), (0.44, 1.6), (0.56, 1.8),
         (0.76, 1.84, 1), (0.52, 1.98), (0.26, 1.88), (0.08, 1.64), (-0.22, 1.36), (-0.52, 1.06), (-0.64, 0.7),
         (-0.48, 0.38)]


def arm_sl_eye():
    reset()
    if not BOARD:
        picture(-1.3, -0.2, 2.1, 2.55, 1.2, seed=41, night=True, rock_side='L', panel_side='R', tufts=8, hill=0.06)
        # 꿰뚫는 빛 (금 줄) -> 오른쪽 아래
        fill([(0.4, 0.8), (1.95, 0.22, 1), (0.44, 0.66)], P(GOLD, '#f4e2a0', 'stripe', 0.05, 0.4), n=1, w=0.008)
        hair([(0.42, 0.73), (1.95, 0.22)], TURQ, w=0.016, n=1)
        lobed((1.95, 0.22), 0.12, 8, 0.55, GOLD, w=0.006)
    # 불꽃 후광 (위 · 옆으로 타오름)
    for a, L in ((90, 0.42), (60, 0.36), (120, 0.36), (30, 0.3), (150, 0.3), (5, 0.24), (175, 0.24)):
        r0 = 0.66
        c = (math.cos(math.radians(a)) * r0, 0.95 + math.sin(math.radians(a)) * r0 * 1.15)
        _flame(c, a, L, 0.1)
    fill(BOTEH, LAPIS, n=6, w=0.012)
    line(BOTEH, 0.07, P(TURQ, GOLD, 'dots', 0.035, 0.16), n=6, ol=INK, ow=0.008, closed=True)
    # 꼬리 쪽 꽃 덩굴 (금)
    hair([(0.1, 1.35), (0.25, 1.55), (0.38, 1.75)], GOLD, w=0.012, n=3)
    for p in ((0.12, 1.4), (0.3, 1.62)):
        lobed(p, 0.05, 5, 0.45, VERM, rot=0.3, w=0.005)
    # 눈 (흰 아몬드 + 군청 홍채 + 터키석 테 + 먹 눈동자 + 빛)
    E = (0.0, 0.82)
    eye = [(E[0] - 0.42, E[1], 1)] + [(E[0] - 0.42 + 0.84 * t, E[1] + 0.26 * math.sin(math.pi * t)) for t in
                                      (0.15, 0.35, 0.5, 0.65, 0.85)] + [(E[0] + 0.42, E[1], 1)] + \
          [(E[0] - 0.42 + 0.84 * t, E[1] - 0.2 * math.sin(math.pi * t)) for t in (0.85, 0.65, 0.5, 0.35, 0.15)]
    fill(eye, WHITE, n=3, w=0.012)
    disc(E, 0.19, TURQ, n=20, w=0.008)
    disc(E, 0.14, ULTRA, n=18, ol=None)
    disc(E, 0.07, INK, ol=None, n=14)
    disc((E[0] - 0.05, E[1] + 0.06), 0.03, WHITE, ol=None, n=8)
    # 속눈썹 (먹 가는 선)
    for t in (0.2, 0.35, 0.5, 0.65, 0.8):
        x = E[0] - 0.42 + 0.84 * t
        z = E[1] + 0.26 * math.sin(math.pi * t)
        hair([(x, z), (x + (t - 0.5) * 0.12, z + 0.08)], INK, w=0.01, n=1)


WEAPONS_13 = {
    'arm_m_cloneX': (arm_m_cloneX, (0, 0), NAVY),
    'arm_m_haste': (arm_m_haste, (0, 0), NAVY),
    'arm_m_flood': (arm_m_flood, (0, 0), NAVY),
    'arm_sp_disc': (arm_sp_disc, (0, 0), NAVY),
    'arm_sl_eye': (arm_sl_eye, (0, 0), NAVY),
}
WEAPONS.update(WEAPONS_13)


# ===================================================================== 12-05 다시 배정: 불의 제단 · 불의 마구스 · 무굴 대포 · 차크람 · 디브
# 실루엣 · 주색: 화염탑 = 높은 흰 제단 기둥 + 위에 큰 주홍 불 (밑에 번진 불), 화염 술사 = 진홍 겉옷 사람 + 치켜든 불덩이,
# 소이포 = 놋쇠 긴 포신 + 붉은 바퀴 둘 + 포구 불, 고리 칼날 = 강철 고리 둘 (금 상감, 가운데 뚫림),
# 마인 = 초록 얼룩 디브 (뿔 · 엄니) 가 연기에서 솟아 터키석 구슬을 치켜듦
STEEL = '#8b9bb0'      # 강철 (차크람)
STEEL_D = '#5d6c82'
BRASS = '#b08030'      # 놋쇠 (대포)
DIV = '#5f8a62'        # 디브 살빛 (초록)
DIV_D = '#2f4d36'


def _altar(board=False):
    """조로아스터 불 제단 (아타시단): 계단 밑단 · 잘록한 기둥 · 계단 윗단 · 불 사발 — 발 z 0, 사발 윗면 z 1.30."""
    k = 1.25 if board else 1.0
    steps = ((0.00, 0.12, 0.62), (0.12, 0.24, 0.50), (0.24, 0.32, 0.38))
    for z0, z1, hw in steps:
        poly([(-hw * k, z0), (hw * k, z0), (hw * k, z1), (-hw * k, z1)], GOLD if z0 == 0.12 else WHITE)
    shaft = [(-0.26 * k, 0.32), (0.26 * k, 0.32), (0.20 * k, 0.62), (0.22 * k, 0.96), (-0.22 * k, 0.96),
             (-0.20 * k, 0.62)]
    fill(shaft, WHITE if board else P(WHITE, LAPIS, 'diaper', 0.08, 0.30, GOLD), n=1)
    if not board:   # 가운데 감실 (청금석 아치 + 금 불 표지)
        fill([(-0.09, 0.42), (0.09, 0.42), (0.09, 0.66), (0.0, 0.78, 1), (-0.09, 0.66)], LAPIS, n=3)
        lobed((0.0, 0.58), 0.05, 5, 0.4, GOLD, w=0.006)
    for z0, z1, hw in ((0.96, 1.04, 0.36), (1.04, 1.14, 0.48), (1.14, 1.30, 0.60)):
        poly([(-hw * k, z0), (hw * k, z0), (hw * k, z1), (-hw * k, z1)],
             TURQ if z0 == 1.04 else (WHITE if board else P(WHITE, VERM, 'dots', 0.05, 0.16)))
    # 불 (가운데 크게 · 양옆 갈래)
    for a, L, w in ((112, 0.70, 0.18), (68, 0.70, 0.18), (90, 1.15 if board else 1.05, 0.30)):
        _flame((0.0, 1.30), a, L * k, w * k)


def arm_flametower():
    reset()
    if not BOARD:
        picture(-1.25, -0.18, 1.55, 2.80, 1.45, seed=53, night=True, rock_side='L', panel_side='R', tufts=8,
                hill=0.06)
    if BOARD:
        _altar(board=True)
        for x, s in ((-0.86, 1), (0.86, -1)):        # 밑에 번진 불
            _flame((x, 0.0), 90 + 12 * s, 0.50, 0.17)
        return
    # 바닥에 번진 불바다 (제단 둘레)
    for x, L in ((-1.05, 0.42), (-0.78, 0.55), (0.78, 0.55), (1.05, 0.42), (1.30, 0.32)):
        _flame((x, 0.02), 90 + (8 if x < 0 else -8), L, 0.14)
    _altar()
    # 불티 (금 점)
    for x, z in ((-0.42, 2.30), (0.38, 2.52), (0.62, 2.10), (-0.20, 2.62)):
        lobed((x, z), 0.04, 4, 0.5, GOLD, w=0.005)


# --------------------------------------------------------------------- 화염 술사 (샤나메의 불의 마구스: 흰 높은 모자 · 흰 수염 · 진홍 겉옷)
def _magus(board=False):
    """발 z 0, 오른쪽을 봄. 먼 팔을 치켜들어 불덩이를 던짐, 가까운 손엔 바르솜 (가는 막대 다발)."""
    ROBE = CRIM if board else P(CRIM, GOLD, 'flower', 0.075, 0.13, WHITE)
    # 먼 팔 (치켜듦) — 몸보다 먼저
    line([(0.06, 1.42), (0.30, 1.70), (0.46, 1.98)], [0.15, 0.13, 0.10], ROBE, n=4)
    disc((0.49, 2.03), 0.055, SKIN, n=12)
    # 겉옷 (발목까지, 자락이 벌어짐)
    robe = [(-0.17, 1.46), (0.17, 1.46), (0.24, 1.10), (0.32, 0.56), (0.44, 0.06), (-0.40, 0.04), (-0.30, 0.58),
            (-0.24, 1.10)]
    fill(robe, ROBE, n=5)
    # 앞섶 터키석 띠 · 금 허리띠
    line([(0.14, 1.42), (0.24, 0.80), (0.38, 0.08)], 0.06, TURQ, n=4)
    line([(-0.25, 0.98, 1), (0.27, 1.00, 1)], 0.06, GOLD, n=1)
    if not board:
        line([(0.02, 0.98), (-0.02, 0.70), (0.04, 0.52)], 0.03, GOLD, n=3)
    # 신 (검정 뾰족 신)
    for x in (-0.30, 0.12):
        fill([(x, 0.06), (x + 0.24, 0.04), (x + 0.30, 0.10, 1), (x + 0.20, 0.0), (x, -0.01)], INK, n=3, ol=None)
    # 머리: 긴 얼굴 옆모습 · 흰 긴 수염 · 높은 흰 모자 (금 띠)
    fill([(-0.08, 1.50), (-0.11, 1.68), (-0.02, 1.80), (0.12, 1.78), (0.16, 1.70), (0.21, 1.64, 1), (0.16, 1.60),
          (0.15, 1.54), (0.04, 1.48)], SKIN, n=4)
    fill([(-0.04, 1.62), (0.06, 1.58), (0.17, 1.56), (0.16, 1.42), (0.10, 1.24), (0.04, 1.12, 1), (-0.02, 1.30),
          (-0.08, 1.50)], WHITE, n=5)
    fill([(0.08, 1.69), (0.12, 1.705), (0.15, 1.69), (0.12, 1.675)], INK, n=2, ol=None)
    hair([(0.06, 1.725), (0.15, 1.73)], INK, w=0.012, n=1)
    fill([(-0.14, 1.76), (0.16, 1.78), (0.12, 2.06), (0.02, 2.18, 1), (-0.10, 2.06)], WHITE, n=5)
    line([(-0.14, 1.80, 1), (0.16, 1.82, 1)], 0.05, GOLD, n=1)
    # 가까운 팔 (아래로, 바르솜 다발)
    line([(-0.02, 1.40), (0.10, 1.16), (0.24, 1.04)], [0.14, 0.12, 0.10], ROBE, n=4)
    disc((0.27, 1.03), 0.05, SKIN, n=12)
    for k in range(3 if board else 5):
        o = (k - 2) * 0.018
        hair([(0.10 + o, 0.70), (0.44 + o, 1.38)], GOLD, w=0.016, n=1)


def _fireball(c, r, ang=200.0):
    """던진 불덩이: 뒤로 끌리는 불 혀 + 주홍 공 + 금 속."""
    for d, L in ((-28, 0.9), (0, 1.25), (28, 0.9), (-55, 0.6), (55, 0.6)):
        _flame(c, ang + d, r * 2.6 * L, r * 0.55)
    disc(c, r, VERM, n=20)
    disc(c, r * 0.55, GOLD, ol=None, n=14)


def arm_cat():
    reset()
    if BOARD:
        _magus(board=True)
        _fireball((0.66, 2.26), 0.22, ang=215)
        return
    picture(-1.05, -0.18, 1.85, 2.85, 1.35, seed=61, rock_side='R', panel_side='L', tufts=10, hill=0.08)
    _magus()
    _fireball((0.64, 2.24), 0.18, ang=215)
    # 먼저 던진 불덩이 (오른쪽 아래로 날아감) + 떨어진 자리 불
    _fireball((1.30, 1.30), 0.13, ang=150)
    for x, L in ((1.30, 0.40), (1.52, 0.30), (1.10, 0.28)):
        _flame((x, 0.30), 90, L, 0.12)


# --------------------------------------------------------------------- 소이포 (바부르나마의 무굴 대포: 놋쇠 포신 · 짐승 머리 포구 · 붉은 수레)
def _gun(board=False):
    k = 1.2 if board else 1.0
    a, b = (-1.00, 0.92), (0.95, 1.10)
    dx, dz = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dz); ux, uz = dx / d, dz / d; nx, nz = -uz, ux
    R0, R1 = 0.17 * k, 0.12 * k
    # 수레 (밤색 들보 · 금 못) — 포신 뒤
    poly([(-1.18, 0.62), (0.55, 0.78), (0.55, 0.92), (-1.18, 0.80)], BROWN)
    if not board:
        for t in (0.15, 0.4, 0.65, 0.9):
            disc((-1.18 + 1.73 * t, 0.71 + 0.15 * t), 0.022, GOLD, n=8, w=0.005)
    # 포신 (놋쇠, 끝으로 가늘게) + 꽁무니 꼭지
    disc((a[0] - ux * 0.06, a[1] - uz * 0.06), 0.09 * k, BRASS, n=14)
    body = [(a[0] + nx * R0, a[1] + nz * R0), (b[0] + nx * R1, b[1] + nz * R1),
            (b[0] - nx * R1, b[1] - nz * R1), (a[0] - nx * R0, a[1] - nz * R0)]
    poly(body, BRASS if board else P(BRASS, GOLD, 'diaper', 0.07, 0.25, VERM))
    # 테 (금 고리 · 먹 선)
    for t in ((0.05, 0.45, 0.85) if board else (0.05, 0.25, 0.45, 0.65, 0.85)):
        cx, cz = a[0] + dx * t, a[1] + dz * t
        r = (R0 + (R1 - R0) * t) * 1.18
        poly([(cx - ux * 0.03 + nx * r, cz - uz * 0.03 + nz * r), (cx + ux * 0.03 + nx * r, cz + uz * 0.03 + nz * r),
              (cx + ux * 0.03 - nx * r, cz + uz * 0.03 - nz * r), (cx - ux * 0.03 - nx * r, cz - uz * 0.03 - nz * r)],
             GOLD)
    # 짐승 머리 포구 (벌린 입, 위턱이 말림)
    mx, mz = b
    fill([(mx - ux * 0.02 + nx * R1 * 1.2, mz - uz * 0.02 + nz * R1 * 1.2),
          (mx + ux * 0.16 + nx * R1 * 1.9, mz + uz * 0.16 + nz * R1 * 1.9),
          (mx + ux * 0.26 + nx * R1 * 1.5, mz + uz * 0.26 + nz * R1 * 1.5, 1),
          (mx + ux * 0.14 + nx * R1 * 0.6, mz + uz * 0.14 + nz * R1 * 0.6),
          (mx + ux * 0.14 - nx * R1 * 0.6, mz + uz * 0.14 - nz * R1 * 0.6),
          (mx + ux * 0.22 - nx * R1 * 1.3, mz + uz * 0.22 - nz * R1 * 1.3, 1),
          (mx + ux * 0.06 - nx * R1 * 1.5, mz + uz * 0.06 - nz * R1 * 1.5),
          (mx - ux * 0.02 - nx * R1 * 1.2, mz - uz * 0.02 - nz * R1 * 1.2)], BRASS, n=3)
    disc((mx + ux * 0.06 + nx * R1 * 1.05, mz + uz * 0.06 + nz * R1 * 1.05), 0.025 * k, INK, ol=None, n=8)
    # 바퀴 둘 (주홍 테 · 금 바퀴통)
    for wc in ((-0.70, 0.40), (0.30, 0.40)):
        wr = 0.38 * (1.05 if board else 1.0)
        ring(wc, wr, 0.09 * k, VERM, n=36, ol=INK)
        for j in range(4 if board else 8):
            aa = math.pi * j / (4 if board else 8)
            line([(wc[0] + math.cos(aa) * wr * 0.92, wc[1] + math.sin(aa) * wr * 0.92),
                  (wc[0] - math.cos(aa) * wr * 0.92, wc[1] - math.sin(aa) * wr * 0.92)], 0.035 * k, BROWN, n=1,
                 ow=0.006)
        disc(wc, 0.09 * k, GOLD, n=14)
    # 포구 불 + 날아가는 불 포탄
    fb = (mx + ux * 0.26, mz + uz * 0.26)
    ang = math.degrees(math.atan2(uz, ux))
    for d_, L in ((0, 0.62), (-26, 0.40), (26, 0.40)):
        _flame(fb, ang + d_, L * k, 0.16 * k)
    return fb


def arm_t_incendiary():
    reset()
    if BOARD:
        _gun(board=True)
        return
    picture(-1.40, -0.20, 2.10, 2.40, 1.45, seed=67, rock_side='R', panel_side='L', tufts=10, hill=0.07)
    _gun()
    # 불 포탄 (검은 공 + 뒤로 끌리는 불) · 떨어진 자리에 불바다
    _flame((1.80, 1.72), 200, 0.42, 0.10)
    disc((1.80, 1.72), 0.09, INK, n=14)
    for x, L in ((1.55, 0.36), (1.78, 0.48), (2.00, 0.32)):
        _flame((x, 0.62), 90, L, 0.13)
    for x, z in ((1.40, 0.95), (2.05, 1.05)):
        lobed((x, z), 0.04, 4, 0.5, GOLD, w=0.005)


# --------------------------------------------------------------------- 고리 칼날 (무굴 차크람: 날 선 강철 고리 · 금 상감 덩굴, 둘이 돌며 날아감)
def _ell(c, r, sq, rot, n=40):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, z = math.cos(a) * r, math.sin(a) * r * sq
        out.append((c[0] + x * ca - z * sa, c[1] + x * sa + z * ca))
    return out


def _chakram(c, R, sq=0.42, rot=-12.0, board=False):
    wd = R * (0.38 if board else 0.32)
    rm = R - wd / 2
    line(_ell(c, rm, sq, rot), wd, STEEL, n=2, ol=INK, ow=0.010, closed=True)
    line(_ell(c, R - wd * 0.12, sq, rot), wd * 0.16, '#dfe6ee', n=2, ol=None, closed=True)   # 날 선 바깥 결
    line(_ell(c, rm - wd * 0.12, sq, rot), wd * (0.10 if board else 0.12), GOLD, n=2, ol=None, closed=True)
    if not board:
        pts = _ell(c, rm - wd * 0.12, sq, rot, n=16)
        for i, p in enumerate(pts):
            if i % 2 == 0:
                lobed(p, wd * 0.16, 4, 0.5, VERM, rot=0.3, w=0.004)
    line(_ell(c, R - wd, sq, rot), wd * 0.10, STEEL_D, n=2, ol=None, closed=True)        # 안쪽 턱


def _swish(c, R, sq, rot):
    """도는 날의 바람 자국: 고리 뒤 (왼쪽) 에 흰 초승달 (금 가는 테)."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for i in range(13):
        a = math.radians(105 + 150 * i / 12)
        r = R * 1.22
        x, z = math.cos(a) * r, math.sin(a) * r * sq
        pts.append((c[0] + x * ca - z * sa, c[1] + x * sa + z * ca))
    for i in range(12, -1, -1):
        a = math.radians(105 + 150 * i / 12)
        r = R * (1.02 + 0.10 * math.sin(math.pi * i / 12))
        x, z = math.cos(a) * r, math.sin(a) * r * sq
        pts.append((c[0] + x * ca - z * sa, c[1] + x * sa + z * ca))
    fill([(p[0], p[1], 1) for p in pts], WHITE, n=1, ol=GOLD, w=0.012)


def arm_sp_donut():
    reset()
    if BOARD:
        for c, R, sq, rot in (((-0.46, 0.34), 0.60, 0.62, 18), ((0.42, -0.06), 0.72, 0.58, -14)):
            _swish(c, R, sq, rot)
            _chakram(c, R, sq=sq, rot=rot, board=True)
        return
    picture(-1.45, -0.55, 1.65, 2.10, 0.55, seed=71, rock_side='L', panel_side='R', tufts=8, hill=0.06)
    # 도는 자국 (금 · 흰 호)
    for c, R, a0, a1 in (((-0.62, 1.10), 0.85, 120, 230), ((0.45, 0.55), 1.00, 110, 220)):
        hair(arc(c, R, a0, a1, n=12, sq=0.55), WHITE, w=0.020, n=4)
        hair(arc(c, R * 1.12, a0 + 10, a1 - 10, n=12, sq=0.55), GOLD, w=0.012, n=4)
    for c, R, sq, rot in (((-0.62, 1.10), 0.58, 0.62, 20), ((0.45, 0.55), 0.70, 0.56, -14)):
        _swish(c, R, sq, rot)
        _chakram(c, R, sq=sq, rot=rot)
    # 베인 잎 · 꽃 (날아가며 자른 덤불 조각)
    for x, z, a in ((1.30, 0.95, 30), (1.42, 0.70, -20), (1.20, 0.40, 60)):
        fill([(x, z), (x + 0.10 * math.cos(math.radians(a) - 0.6), z + 0.10 * math.sin(math.radians(a) - 0.6)),
              (x + 0.16 * math.cos(math.radians(a)), z + 0.16 * math.sin(math.radians(a)), 1),
              (x + 0.10 * math.cos(math.radians(a) + 0.6), z + 0.10 * math.sin(math.radians(a) + 0.6))], GREEN, n=2,
             w=0.006)


# --------------------------------------------------------------------- 마인 (샤나메의 디브: 얼룩 살 · 뿔 · 엄니 · 연기에서 솟아 구슬을 치켜듦)
def _div(board=False):
    SK = DIV if board else P(DIV, DIV_D, 'dots', 0.09, 0.16)
    # 연기 (아래에서 말려 올라 허리로): 라벤더 띠 + 흰 말림
    smoke = [(0.30, -0.40), (0.05, -0.22), (-0.22, -0.30), (-0.30, -0.06), (-0.10, 0.12), (0.20, 0.20),
             (0.22, 0.44), (0.0, 0.62)]
    line(smoke, [0.10, 0.16, 0.22, 0.26, 0.30, 0.34, 0.40, 0.46], LAV, n=6, ol=INK, ow=0.010)
    if not board:
        hair(spiral((0.30, -0.40), 0.10, 1.0, ccw=False), WHITE, w=0.020, n=1)
        tchi((-0.55, 0.30), 0.40, 0.8, col=WHITE, olc=LAV)
    # 치마 (주홍 + 금 띠) · 허리
    fill([(-0.30, 0.60), (0.30, 0.60), (0.36, 0.86), (-0.34, 0.86)], VERM if board else P(VERM, GOLD, 'dots', 0.05, 0.14))
    line([(-0.34, 0.86, 1), (0.36, 0.86, 1)], 0.06, GOLD, n=1)
    # 팔 (둘 다 치켜듦, 금 팔찌, 갈고리 손톱)
    for sx in (-1, 1):
        sh, el, ha = (sx * 0.40, 1.48), (sx * 0.66, 1.88), (sx * 0.34, 2.22)
        line([sh, el, ha], [0.22, 0.17, 0.13], SK, n=4)
        line([(el[0] - sx * 0.02, el[1] - 0.20), (el[0] + sx * 0.08, el[1] - 0.14)], 0.05, GOLD, n=1)
        for k in range(3):
            a = math.radians(90 + sx * (20 + 25 * k))
            fill([(ha[0] + math.cos(a) * 0.05, ha[1] + math.sin(a) * 0.05),
                  (ha[0] + math.cos(a) * 0.16, ha[1] + math.sin(a) * 0.16 + 0.02, 1),
                  (ha[0] + math.cos(a + 0.3) * 0.06, ha[1] + math.sin(a + 0.3) * 0.06)], WHITE, n=2, w=0.006)
    # 몸통 (넓은 어깨 · 가슴 · 배 근육 선)
    torso = [(-0.30, 0.86), (0.30, 0.86), (0.36, 1.10), (0.48, 1.42), (0.38, 1.58), (0.0, 1.62), (-0.38, 1.58),
             (-0.48, 1.42), (-0.36, 1.10)]
    fill(torso, SK, n=4)
    if not board:
        hair([(-0.30, 1.36), (-0.12, 1.26), (0.0, 1.32), (0.12, 1.26), (0.30, 1.36)], DIV_D, w=0.014, n=4)
        hair([(0.0, 1.26), (0.0, 0.92)], DIV_D, w=0.012, n=1)
        for z in (1.12, 1.00):
            hair([(-0.14, z), (0.14, z)], DIV_D, w=0.010, n=1)
    # 목걸이 (금 사슬 + 주홍 알)
    line([(-0.22, 1.56), (0.0, 1.46), (0.22, 1.56)], 0.04, GOLD, n=4)
    disc((0.0, 1.44), 0.04, VERM, n=10, w=0.005)
    # 머리 (각진 턱 · 매부리코 · 부릅뜬 눈 · 엄니 · 뾰족 귀 · 굽은 뿔 둘 · 흐트러진 털)
    for sx in (-1, 1):
        horn = [(sx * 0.12, 1.94), (sx * 0.34, 1.98), (sx * 0.52, 2.10), (sx * 0.60, 2.32)]
        line(horn, [0.13, 0.10, 0.06, 0.015], '#e8d9b0', n=5)
        if not board:
            for t in (0.25, 0.5):
                p = curve(horn, 5)[int(t * 15)]
                hair([(p[0] - 0.04, p[1] - 0.01), (p[0] + 0.04, p[1] + 0.01)], INK, w=0.006, n=1)
        fill([(sx * 0.20, 1.86), (sx * 0.38, 1.94, 1), (sx * 0.22, 1.76)], SK, n=2)
    head = [(-0.20, 1.60), (-0.22, 1.82), (-0.14, 1.98), (0.0, 2.02), (0.14, 1.98), (0.22, 1.82), (0.20, 1.60),
            (0.10, 1.52), (-0.10, 1.52)]
    fill(head, SK, n=4)
    fill([(-0.20, 1.98), (-0.08, 2.10), (0.06, 2.12), (0.20, 2.00), (0.10, 1.96), (-0.04, 2.02), (-0.14, 1.94)],
         INK, n=3, ol=None)
    for sx in (-1, 1):   # 부릅뜬 눈 (흰 + 먹 눈동자) · 치켜뜬 눈썹
        fill([(sx * 0.03, 1.84), (sx * 0.08, 1.87), (sx * 0.14, 1.85), (sx * 0.09, 1.81)], WHITE, n=2, w=0.006)
        disc((sx * 0.085, 1.845), 0.018, INK, ol=None, n=8)
        hair([(sx * 0.02, 1.88), (sx * 0.15, 1.93)], INK, w=0.018, n=1)
    fill([(0.0, 1.84), (0.04, 1.72), (0.0, 1.70), (-0.04, 1.72)], DIV_D, n=2, w=0.006)
    fill([(-0.10, 1.62), (0.10, 1.62), (0.07, 1.57), (-0.07, 1.57)], CRIM, n=2, w=0.006)
    for sx in (-1, 1):
        fill([(sx * 0.06, 1.62), (sx * 0.10, 1.62), (sx * 0.09, 1.71, 1)], WHITE, n=1, w=0.005)


def _orb(c, r, board=False):
    """마법 구슬: 금 불꽃 후광 + 터키석 구슬 + 흰 소용돌이."""
    for i in range(8 if board else 12):
        a = 360 * i / (8 if board else 12) + 10
        _flame((c[0] + math.cos(math.radians(a)) * r * 0.9, c[1] + math.sin(math.radians(a)) * r * 0.9), a,
               r * (0.55 if i % 2 else 0.75), r * 0.18, outer=GOLD, inner='#f4e2a0')
    disc(c, r, TURQ, n=28, w=0.012)
    disc(c, r * 0.70, '#7fd6cf', ol=None, n=24)
    hair(spiral(c, r * 0.55, 1.2, n=16), WHITE, w=0.03 if board else 0.02, n=1)


def arm_sl_genie():
    reset()
    if BOARD:
        _div(board=True)
        _orb((0.0, 2.62), 0.34, board=True)
        return
    picture(-1.30, -0.62, 1.40, 3.30, 0.62, seed=79, night=True, rock_side='LR', panel_side=None, tufts=6, hill=0.05)
    _div()
    _orb((0.0, 2.62), 0.30)
    # 던질 곳으로 흐르는 빛 (터키석 가는 줄)
    for d in (0.0, 0.08):
        hair([(0.30, 2.66 + d), (0.80, 2.80 + d), (1.20, 2.60 + d)], TURQ, w=0.014, n=4)


WEAPONS.update({
    'arm_flametower': (arm_flametower, (0, 0), NAVY),
    'arm_cat': (arm_cat, (0, 0), NAVY),
    'arm_t_incendiary': (arm_t_incendiary, (0, 0), NAVY),
    'arm_sp_donut': (arm_sp_donut, (0, 0), NAVY),
    'arm_sl_genie': (arm_sl_genie, (0, 0), NAVY),
})


# ===================================================================== 공격 그림 (12-07): 홍수 벽 조각
# 게임이 가로로 겹쳐 이어 화면 폭 벽으로 씀: 옆에서 본 조각 하나, 밑변 평평 · 좌우 끝 높이 같음, 아래 1/3 꽉 찬 물.
# 좌우 끝 (이음매) 엔 먹 윤곽을 두지 않는다 (면은 ol=None, 위 · 아래 윤곽만 따로).
DEEPW = P('#4f6d96', '#7f97b2', 'stripe', 0.045, 0.2)


def atk_flood():
    """홍수 벽 조각: arm_m_flood 의 은빛 물결 (빗금 은청 · 흰 소용돌이 · 먹 갈색 머리카락 윤곽) 으로
    넘실대는 물마루 하나. 마루 끝은 세밀화 구름띠처럼 왼쪽으로 감기는 소용돌이, 금선이 마루 결을 따라감.
    아래는 짙은 청 물 띠 + 엇갈린 소용돌이 줄."""
    reset()
    X = 1.7
    # 뒤 물 몸: 왼쪽 잔물결 → 솟는 앞면 → 마루 → 오른쪽 등. 좌우 끝 높이 같음 (z 0.92)
    top = [(-X, 0.92), (-1.4, 1.0), (-1.1, 0.94), (-0.8, 1.0), (-0.52, 1.1), (-0.32, 1.28), (-0.16, 1.5),
           (0.04, 1.68), (0.3, 1.78), (0.56, 1.7), (0.84, 1.44), (1.12, 1.14), (1.42, 0.98), (X, 0.92)]
    body = [(X, 0.0, 1)] + [(-X, 0.0, 1)] + [(-X, 0.92, 1)] + top[1:-1] + [(X, 0.92, 1)]
    fill(body, WATER, n=6, ol=None)
    hair(top[1:-1], INK, w=OLW, n=6)
    # 금선: 마루 결을 따라 안쪽으로 나란히 (세밀화 물의 금 · 은 줄)
    for k, (dz, w) in enumerate(((0.12, 0.014), (0.24, 0.01))):
        pts = [(x + 0.04 * (k + 1), z - dz) for x, z in top[3:12]]
        hair(pts, GOLD, w=w, n=6)
    # 마루 끝 감김: 구름띠 끝처럼 왼쪽으로 크게 말려 들어가는 소용돌이 (물 + 흰 나선 + 먹 윤곽)
    curlp = [(0.04, 1.68), (-0.22, 1.8), (-0.52, 1.76), (-0.74, 1.56), (-0.74, 1.32), (-0.58, 1.2),
             (-0.4, 1.24), (-0.34, 1.4), (-0.44, 1.48), (-0.54, 1.42), (-0.5, 1.34), (-0.42, 1.36),
             (-0.3, 1.46, 1), (-0.16, 1.5)]
    fill(curlp, WATER, n=6)
    hair(spiral((-0.5, 1.46), 0.22, 1.35, ccw=False, n=18), WHITE, w=0.02, n=2)
    hair([(-0.04, 1.62), (-0.28, 1.7), (-0.52, 1.66), (-0.66, 1.5)], GOLD, w=0.014, n=4)
    # 마루 거품: 마루 위 끝을 따라 붙은 흰 비늘 (반달 줄, 먹 윤곽) — 바깥으로 튀어나가지 않게
    for t in range(6):
        x = -0.6 + 0.2 * t
        z = (1.74 if x < 0.04 else 1.78 - 0.5 * max(0.0, x - 0.3)) + (0.02 if t % 2 else 0.0)
        z = min(z, {0: 1.66, 1: 1.76, 2: 1.79, 3: 1.76, 4: 1.76, 5: 1.74}[t])
        fill(arc((x, z - 0.02), 0.09, 0, 180, 6) + [(x - 0.09, z - 0.02, 1)], WHITE, n=2, w=0.008)
    # 등 쪽 큰 소용돌이 둘 (물 몸 안, 흰 머리카락 선)
    for c, r, ccw in (((0.5, 1.32), 0.2, True), ((-0.05, 1.08), 0.18, False), ((1.1, 0.96), 0.14, True),
                      ((-1.1, 0.8), 0.13, False)):
        hair(spiral(c, r, 1.25, ccw=ccw, n=16), WHITE, w=0.014, n=2)
        hair(arc((c[0], c[1] - r * 0.7), r * 1.15, 25, 155, 8), WHITE, w=0.009, n=1)
    # 앞 아래 물 띠 (짙은 청, 위 끝 넘실, 밑변 평평): 아래 1/3 을 꽉 채움
    N = 14
    wt = [(-X + 2 * X * i / N, 0.6 + (0.07 if i % 2 else 0.0)) for i in range(N + 1)]
    fill([(X, 0.0, 1), (-X, 0.0, 1)] + [(-X, 0.6, 1)] + wt[1:-1] + [(X, 0.6, 1)], DEEPW, n=4, ol=None)
    hair(wt[1:-1], INK, w=OLW, n=4)
    hair([(x, z - 0.05) for x, z in wt[1:-1]], GOLD, w=0.012, n=4)
    for row, zc in enumerate((0.38, 0.14)):
        for i in range(8):
            x = -X + 0.25 + (2 * X - 0.5) * (i + 0.5 * (row % 2)) / 7.5
            if abs(x) > X - 0.15:
                continue
            hair(spiral((x, zc), 0.1, 1.2, ccw=(i + row) % 2 == 0, n=12), WHITE, w=0.012, n=2)
    # 밑변 먹 한 줄 (이음매 앞에서 끊음)
    hair([(-X + 0.08, 0.0), (X - 0.08, 0.0)], INK, w=OLW, n=1)


WEAPONS.update({
    'atk_flood': (atk_flood, (0, 0), NAVY),
})


# ------------------------------------------------------------------ 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 둘레가 금박 테 (style_persian_post) 이고 둘러싸인 틈은 메워지므로, 고리는 여섯 토막 (틈으로 가운데가 트임).
def fx_shot_persian():
    """탄: 주홍 불덩이 (금 속 · 연백 반짝, 머리 오른쪽) + 뒤로 끌리며 끝이 말리는 세밀화 불꽃 혀 셋 (주홍 · 금)."""
    reset()
    c = (0.62, 0.0)
    _flame((0.58, 0.06), 166, 1.15, 0.20)
    _flame((0.58, -0.06), 194, 1.15, 0.20)
    _flame((0.56, 0.0), 180, 1.70, 0.27)
    disc(c, 0.30, VERM, n=24)
    disc((c[0] + 0.04, c[1] + 0.02), 0.17, GOLD, ol=None, n=16)
    disc((c[0] + 0.10, c[1] + 0.08), 0.05, WHITE, ol=None, n=8)


def fx_beam_persian():
    """광선 한 토막: 청금석 띠 + 터키석 안 띠 + 연백 심, 금선 넷 · 청금석 위 금 점 줄 (채식 테두리 결). 좌우 끝은 곧게."""
    reset()
    X = 2.0
    for h, col in ((0.5, LAPIS), (0.30, TURQ), (0.14, WHITE)):
        fill(_rect(-X, -h, X, h), col, n=1, ol=None)
    for s in (1, -1):
        hair([(-X, s * 0.14), (X, s * 0.14)], GOLD, w=0.022, n=1)
        hair([(-X, s * 0.30), (X, s * 0.30)], GOLD, w=0.022, n=1)
        hair([(-X, s * 0.5), (X, s * 0.5)], INK, w=OLW * 1.5, n=1)
        for i in range(16):
            disc((-X + 0.125 + 0.25 * i, s * 0.40), 0.045, GOLD, ol=None, n=10)


def fx_boom_persian():
    """폭발: 샴사 (해 메달리온) — 끝이 말리는 불꽃 혀 열둘 (주홍 · 금 속) + 금 여덟 잎 · 주홍 잎 · 연백 심 · 금 점."""
    reset()
    for i in range(12):
        a = i * 30 + 15
        L = 0.78 if i % 2 == 0 else 0.58
        _flame((math.cos(math.radians(a)) * 0.42, math.sin(math.radians(a)) * 0.42), a, L, 0.21)
    lobed((0, 0), 0.60, 8, 0.18, GOLD)
    lobed((0, 0), 0.45, 8, 0.22, VERM, rot=math.pi / 8)
    disc((0, 0), 0.27, WHITE, n=24)
    disc((0, 0), 0.12, GOLD, n=14)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        disc((math.cos(a) * 0.53, math.sin(a) * 0.53), 0.035, LAPIS, ol=None, n=8)


def fx_smoke_persian():
    """연기 덩이: 세밀화 구름 (치) — 연백 · 라벤더 둥근 혹이 겹친 덩이 (먹 갈색 머리카락 윤곽) + 혹마다 군청 소용돌이 선."""
    reset()
    lobes = (((0.40, 0.30), 0.24, LAV), ((-0.38, -0.12), 0.36, WHITE), ((0.36, -0.14), 0.34, WHITE),
             ((0.04, -0.30), 0.30, WHITE), ((0.0, 0.16), 0.44, WHITE))
    for c, r, col in lobes:
        disc(c, r, col, n=28)
    for k, (c, r, col) in enumerate(lobes):
        hair(spiral(c, r * 0.62, 1.25, ccw=k % 2 == 0, n=16), ULTRA, w=0.022, n=2)


def fx_ring_persian():
    """충격파 고리: 청금석 띠 여섯 토막 (먹 윤곽 · 가운데 금선 · 가운데 금 점), 토막 사이 틈으로 가운데가 비어 있음."""
    reset()
    R, W = 0.935, 0.13
    gap = 10.0
    for k in range(6):
        a0, a1 = k * 60 + 30 + gap / 2, (k + 1) * 60 + 30 - gap / 2
        pts = arc((0, 0), R, a0, a1, n=12)
        line(pts, W, LAPIS, n=2)
        hair(pts[1:-1], GOLD, w=0.026, n=2)
        am = math.radians((a0 + a1) / 2)
        disc((math.cos(am) * R, math.sin(am) * R), 0.05, GOLD, n=10)


WEAPONS.update({
    'fx_shot_persian': (fx_shot_persian, (0, 0), NAVY),
    'fx_beam_persian': (fx_beam_persian, (0, 0), NAVY),
    'fx_boom_persian': (fx_boom_persian, (0, 0), NAVY),
    'fx_smoke_persian': (fx_smoke_persian, (0, 0), NAVY),
    'fx_ring_persian': (fx_ring_persian, (0, 0), NAVY),
})
