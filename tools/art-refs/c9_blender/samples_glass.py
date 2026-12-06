"""c11 glass 샘플: 바퀴식 권총 · 일어선 늑대 (문장) · 와이번 (동물 우화집 · 성 게오르기우스 창).

모두 XZ 평면의 납작한 유리 조각 (정면에서 봄). 뒤에서 앞으로 그린 순서 = 겹침 순서.
pane(pts, 색) : 조각 하나. J(색) 으로 새 유리 (색이 조금씩 다름 -> 사이에 납선),
               같은 hex 를 다시 쓰면 한 유리로 합쳐짐 (납 없음).
cut(path)    : 한 유리를 가르는 납선.  gris(path, w): 그리자유 붓선 (맨 앞).
납 반폭이 약 0.02 라서 유리로 보이려면 폭 0.08 이상. 잔 것 (발톱 끝 · 눈) 은 납 끝이나 그리자유로.
X = 오른쪽(앞), Z = 위.
"""
import math, random, colorsys
from rig import prism, glow_base, hex3, NAVY
from style_glass import GRIS, _hex

# 유리 색 (sRGB) — 중세 유리처럼 깊고 진하게, 흰 유리는 푸른 녹 기운
COBALT = '#1f46b2'
RUBY = '#b3142b'
EMER = '#178c46'
GOLD = '#e39d1d'
PALEG = '#efc650'
VIOLET = '#6e2f8e'
ARGENT = '#b9cdd0'
WHITE = '#ebe0bf'
LEADKEY = '#ff00ff'

_K = [0]
_USED = set()


def _reset():
    _K[0] = 0
    _USED.clear()
    _USED.update({GRIS, LEADKEY})


def J(base, j=1.0, dv=0.0):
    """새 유리 한 장: base 를 조금 흔든 hex (판 안에서 겹치지 않게)."""
    h, s, v = colorsys.rgb_to_hsv(*hex3(base))
    rnd = random.Random(len(_USED) * 7919 + int(h * 997))
    for _ in range(80):
        hh = (h + rnd.uniform(-0.010, 0.010) * j) % 1.0
        ss = min(1, max(0, s * (1 + rnd.uniform(-0.07, 0.07) * j)))
        vv = min(1, max(0, v * (1 + dv + rnd.uniform(-0.06, 0.06) * j)))
        hx = _hex(colorsys.hsv_to_rgb(hh, ss, vv))
        if hx not in _USED:
            _USED.add(hx)
            return hx
    raise RuntimeError('색 모자람')


def _dedupe(pts, eps=1e-4):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    while len(out) > 2 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def pane(pts, color):
    _K[0] += 1
    pts = _dedupe([(float(p[0]), float(p[1])) for p in pts])
    m = glow_base('gl_' + color, color)
    return prism(pts, 0.0008, m, y=-0.002 * _K[0], bevel=0, outline=False, name='pane')


# ---------------------------------------------------------------- 곡선
def _cr(p0, p1, p2, p3, t):
    t2 = t * t; t3 = t2 * t
    return tuple(0.5 * (2 * p1[i] + (-p0[i] + p2[i]) * t + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2
                        + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3) for i in range(2))


def spl(P, n=6, closed=False):
    P = [tuple(p[:2]) for p in P]
    m = len(P)
    if m < 3 and not closed:
        out = []
        for k in range(n):
            t = k / n
            out.append((P[0][0] + (P[1][0] - P[0][0]) * t, P[0][1] + (P[1][1] - P[0][1]) * t))
        return out + [P[1]]
    out = []
    segs = m if closed else m - 1
    for i in range(segs):
        p0 = P[(i - 1) % m] if closed else P[max(i - 1, 0)]
        p1 = P[i % m]; p2 = P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed else P[min(i + 2, m - 1)]
        for k in range(n):
            out.append(_cr(p0, p1, p2, p3, k / n))
    if not closed:
        out.append(P[-1])
    return out


def shape(pts, n=6):
    """닫힌 윤곽: (x,z) 는 부드럽게, (x,z,1) 은 꺾인 모서리."""
    corner = [len(p) > 2 for p in pts]
    P = [tuple(p[:2]) for p in pts]
    if not any(corner):
        return spl(P, n, True)
    m = len(P); first = corner.index(True); out = []
    i = first
    while True:
        j = (i + 1) % m
        seg = [P[i]]
        while not corner[j]:
            seg.append(P[j]); j = (j + 1) % m
        seg.append(P[j])
        out += spl(seg, n)[:-1]
        i = j
        if i == first:
            break
    return out


def ribbon(path, w, n=6, cap=False):
    """중심선 path 를 따라 반폭 w (숫자 또는 점마다) 인 띠 윤곽. cap: 두 끝을 둥글게."""
    C = spl(path, n)
    m = len(path)
    if not isinstance(w, (list, tuple)):
        w = [w] * m
    W = []
    for k in range(len(C)):
        f = k / n
        i = min(int(f), m - 2); t = f - i
        W.append(w[i] + (w[i + 1] - w[i]) * t)
    L, R, T = [], [], []
    N = len(C)
    for k, c in enumerate(C):
        a = C[max(k - 1, 0)]; b = C[min(k + 1, N - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, tz) or 1.0
        T.append(math.atan2(tz, tx))
        nx, nz = -tz / ln, tx / ln
        L.append((c[0] + nx * W[k], c[1] + nz * W[k]))
        R.append((c[0] - nx * W[k], c[1] - nz * W[k]))
    out = list(L)
    if cap and W[-1] > 0.004:
        th = T[-1]
        out += [(C[-1][0] + math.cos(th + math.pi / 2 - math.pi * j / 8) * W[-1],
                 C[-1][1] + math.sin(th + math.pi / 2 - math.pi * j / 8) * W[-1]) for j in range(1, 8)]
    out += R[::-1]
    if cap and W[0] > 0.004:
        th = T[0]
        out += [(C[0][0] + math.cos(th - math.pi / 2 - math.pi * j / 8) * W[0],
                 C[0][1] + math.sin(th - math.pi / 2 - math.pi * j / 8) * W[0]) for j in range(1, 8)]
    return out


def flames(root, tips, n=5, pull=0.42):
    """불꽃 털 뭉치: root = 몸 안쪽 밑변 점들 (순서대로), tips = 끝점들. 끝은 뾰족, 사이 골은 둥글게."""
    pts = [tuple(root[0]) + (1,)]
    pts += [tuple(p) for p in root[1:-1]]
    pts.append(tuple(root[-1]) + (1,))
    cx = sum(p[0] for p in root) / len(root); cz = sum(p[1] for p in root) / len(root)
    for i, t in enumerate(tips):
        pts.append(tuple(t) + (1,))
        if i + 1 < len(tips):
            a, b = tips[i], tips[i + 1]
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            pts.append((m[0] + (cx - m[0]) * pull, m[1] + (cz - m[1]) * pull))
    return shape(pts, n)


def cut(path, n=6):
    """한 유리 안을 가르는 납선 (후처리가 고른 굵기로 그림)."""
    pane(ribbon(path, 0.004, n), LEADKEY)


def circle(c, r, n=24, sq=1.0):
    return [(c[0] + math.cos(2 * math.pi * i / n) * r, c[1] + math.sin(2 * math.pi * i / n) * r * sq)
            for i in range(n)]


def gris(path, w=0.014, n=6, taper=True):
    """그리자유 붓선: 가운데 굵고 끝이 가는 선."""
    m = len(path)
    if taper:
        ws = [w * (0.35 + 0.65 * math.sin(math.pi * i / (m - 1))) for i in range(m)]
    else:
        ws = [w] * m
    pane(ribbon(path, ws, n), GRIS)


def gdot(c, r):
    pane(circle(c, r, 12), GRIS)


def paw(c, ang, col, r=0.075, L=0.11, spread=34):
    """발: 둥근 발바닥 + 앞으로 휜 발톱 셋 (같은 유리 -> 실루엣 가시). 발가락 사이는 그리자유."""
    pane(circle(c, r, 18), col)
    for i in (-1, 0, 1):
        a = math.radians(ang + i * spread)
        b0 = (c[0] + math.cos(a + 0.5) * r * 0.8, c[1] + math.sin(a + 0.5) * r * 0.8)
        b1 = (c[0] + math.cos(a - 0.5) * r * 0.8, c[1] + math.sin(a - 0.5) * r * 0.8)
        mid = (c[0] + math.cos(a) * (r + L * 0.55), c[1] + math.sin(a) * (r + L * 0.55))
        tip = (mid[0] + math.cos(a - 0.9) * L * 0.5, mid[1] + math.sin(a - 0.9) * L * 0.5)
        pane(shape([b0 + (1,), (mid[0] + math.cos(a + 1.2) * 0.022, mid[1] + math.sin(a + 1.2) * 0.022),
                    tip + (1,), (mid[0] - math.cos(a + 1.2) * 0.012, mid[1] - math.sin(a + 1.2) * 0.012),
                    b1 + (1,)], 3), col)
    for i in (-0.5, 0.5):
        a = math.radians(ang + i * spread)
        gris([(c[0] + math.cos(a) * r * 0.2, c[1] + math.sin(a) * r * 0.2),
              (c[0] + math.cos(a) * r * 1.05, c[1] + math.sin(a) * r * 1.05)], 0.010, 2)


# ===================================================================== 권총 (바퀴식, 창 그림처럼)
def arm_pistol():
    _reset()
    # 손잡이 (루비 나무) 위 · 아래 두 장
    grip = [(0.04, 0.17, 1), (-0.30, 0.15), (-0.54, -0.04), (-0.68, -0.34), (-0.78, -0.60, 1), (-0.48, -0.70, 1),
            (-0.42, -0.44), (-0.28, -0.22), (-0.08, -0.08), (0.08, 0.02, 1)]
    pane(shape(grip, 6), J(RUBY))
    pane(shape([(-0.64, -0.24, 1), (-0.68, -0.34), (-0.78, -0.60, 1), (-0.48, -0.70, 1), (-0.42, -0.44),
                (-0.38, -0.34, 1)], 6), J(RUBY, dv=-0.12))
    pane(ribbon([(-0.70, -0.22), (-0.34, -0.37)], [0.045, 0.045], 2), J(GOLD))
    # 끝 사과 (금테 + 에메랄드)
    pane(circle((-0.64, -0.72), 0.17, 26), J(GOLD))
    pane(circle((-0.64, -0.72), 0.10, 20), J(EMER))
    # 앞 개머리 (루비, 총열 아래) + 금 끝
    pane(shape([(-0.06, 0.16, 1), (0.78, 0.16, 1), (0.78, 0.04, 1), (0.30, 0.00), (-0.06, -0.01, 1)], 6),
         J(RUBY, dv=0.06))
    pane(shape([(0.74, 0.17, 1), (0.88, 0.17, 1), (0.88, 0.02, 1), (0.74, 0.03, 1)], 2), J(GOLD))
    # 총열 (흰 쇠 유리) 세 마디 + 금띠
    xs = [-0.42, 0.08, 0.50, 1.00]
    z0 = lambda x: 0.13 + 0.02 * (x + 0.42) / 1.42
    z1 = lambda x: 0.37 - 0.04 * (x + 0.42) / 1.42
    for i in range(3):
        x0, x1 = xs[i], xs[i + 1]
        pane([(x0, z0(x0)), (x1, z0(x1)), (x1, z1(x1)), (x0, z1(x0))], J(ARGENT, dv=(0.0, -0.08, 0.04)[i]))
    for x in (0.08, 0.50):
        pane([(x - 0.045, 0.10), (x + 0.045, 0.10), (x + 0.045, 0.39), (x - 0.045, 0.39)], J(GOLD))
    # 포구 (금 나팔꼴)
    pane(shape([(0.96, 0.11, 1), (1.12, 0.05, 1), (1.12, 0.41, 1), (0.96, 0.37, 1)], 2), J(GOLD))
    # 자물쇠 판 (코발트) + 바퀴 (금 · 루비 심) + 공이 (금)
    pane(shape([(-0.66, 0.22, 1), (-0.42, 0.34), (-0.08, 0.31), (0.06, 0.20, 1), (-0.10, 0.03), (-0.42, 0.03),
                (-0.64, 0.14)], 6), J(COBALT))
    pane(circle((-0.27, 0.17), 0.13, 24), J(GOLD))
    pane(circle((-0.27, 0.17), 0.055, 14), J(RUBY))
    cock = J(PALEG)
    pane(ribbon([(-0.52, 0.26), (-0.62, 0.42), (-0.54, 0.58), (-0.38, 0.60)], [0.06, 0.055, 0.05, 0.05], 6,
                cap=True), cock)
    # 방아쇠울 · 방아쇠 (금)
    pane(ribbon([(0.04, 0.02), (0.08, -0.16), (-0.08, -0.31), (-0.30, -0.24)], 0.038, 6, cap=True), J(GOLD))
    pane(ribbon([(-0.12, 0.02), (-0.13, -0.10), (-0.20, -0.18)], [0.04, 0.034, 0.02], 5), J(PALEG))
    # 불꽃 (포구 앞, 문장식 세 갈래 + 흰 속불)
    pane(flames([(1.10, 0.04), (1.12, 0.23), (1.10, 0.42)],
                [(1.46, 0.62), (1.72, 0.30), (1.46, -0.14)], pull=0.28), J(GOLD, dv=0.08))
    pane(flames([(1.12, 0.10), (1.14, 0.23), (1.12, 0.36)], [(1.40, 0.36), (1.54, 0.22), (1.38, 0.06)], pull=0.2),
         J(WHITE))
    # ---- 그리자유
    for i in range(3):
        x0, x1 = xs[i] + 0.06, xs[i + 1] - 0.08
        gris([(x0, 0.19), (x1, 0.20)], 0.012, 2, taper=False)
    for a in range(0, 360, 60):
        r = math.radians(a)
        gris([(-0.27 + math.cos(r) * 0.06, 0.17 + math.sin(r) * 0.06),
              (-0.27 + math.cos(r) * 0.115, 0.17 + math.sin(r) * 0.115)], 0.013, 2)
    for k in range(4):
        gris([(-0.30 + k * 0.09, 0.08), (-0.52 + k * 0.09, -0.18)], 0.009, 2, taper=False)
        gris([(-0.54 + k * 0.09, 0.02), (-0.28 + k * 0.09, -0.15)], 0.009, 2, taper=False)
    gris([(0.04, 0.09), (0.2, 0.12), (0.32, 0.07), (0.36, 0.04), (0.31, 0.05)], 0.012)
    gris([(0.40, 0.09), (0.55, 0.12), (0.66, 0.08), (0.70, 0.05), (0.65, 0.06)], 0.012)
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        gris([(-0.64, -0.72), (-0.64 + math.cos(r) * 0.07, -0.72 + math.sin(r) * 0.07)], 0.014, 2)
    gris([(-0.60, 0.20), (-0.50, 0.26), (-0.44, 0.22)], 0.010)
    gris([(-0.04, 0.24), (-0.10, 0.27), (-0.14, 0.24)], 0.010)


# ===================================================================== 늑대 (일어선 늑대, 문장)
def arm_su_wolf():
    _reset()
    # 먼 뒷다리 (들어 올려 할큄) · 먼 앞다리 -- 어두운 유리
    far = J(ARGENT, dv=-0.32)
    pane(ribbon([(-0.14, -0.42), (0.10, -0.54), (0.22, -0.72), (0.36, -0.76)], [0.13, 0.10, 0.08, 0.075], 6,
                cap=True), far)
    paw((0.40, -0.76), 0, far, r=0.08)
    cut([(0.10, -0.42), (0.10, -0.66)])
    far2 = J(ARGENT, dv=-0.36)
    pane(ribbon([(0.16, 0.10), (0.38, 0.00), (0.54, 0.06), (0.64, 0.05)], [0.11, 0.09, 0.075, 0.07], 6, cap=True),
         far2)
    paw((0.68, 0.06), 8, far2, r=0.08)
    # 꼬리: 굵게 위로 말려 올라감 + 끝 코발트 불꽃 뭉치
    tc = J(ARGENT, dv=-0.08)
    tail = [(-0.34, -0.16), (-0.58, -0.08), (-0.74, 0.14), (-0.72, 0.40), (-0.60, 0.56)]
    pane(ribbon(tail, [0.08, 0.11, 0.125, 0.115, 0.08], 6, cap=True), tc)
    pane(flames([(-0.84, 0.40), (-0.72, 0.36), (-0.58, 0.40)],
                [(-0.40, 0.66), (-0.44, 0.86), (-0.62, 0.92), (-0.82, 0.78)]), J(COBALT))
    cut([(-0.58, -0.22), (-0.58, 0.04)])
    cut([(-0.88, 0.22), (-0.60, 0.26)])
    # 선 뒷다리 아래 + 발
    leg = J(ARGENT, dv=-0.12)
    pane(ribbon([(-0.30, -0.50), (-0.24, -0.72), (-0.36, -0.88), (-0.32, -0.98)], [0.115, 0.09, 0.075, 0.07], 6,
                cap=True), leg)
    pane(ribbon([(-0.36, -0.99), (-0.14, -1.01)], [0.07, 0.065], 3, cap=True), leg)
    paw((-0.10, -1.00), -4, leg, r=0.075)
    cut([(-0.36, -0.76), (-0.14, -0.72)])
    # 입 안 (어두운 루비)
    pane([(0.56, 0.62), (0.74, 0.70), (0.92, 0.70), (0.86, 0.50)], J(RUBY, dv=-0.45))
    # 몸 (머리 · 목 · 몸통 · 넓적다리 한 윤곽) -> 납으로 나눔
    body = J(ARGENT)
    B = [(0.88, 0.725, 1), (0.78, 0.80), (0.62, 0.88), (0.48, 0.96), (0.34, 0.92, 1), (0.20, 0.80), (0.08, 0.62),
         (-0.04, 0.44), (-0.16, 0.24), (-0.26, 0.06), (-0.40, -0.12), (-0.50, -0.34), (-0.42, -0.54),
         (-0.26, -0.62), (-0.08, -0.54), (0.00, -0.38), (0.02, -0.20), (0.12, -0.04), (0.28, 0.14), (0.40, 0.34),
         (0.42, 0.50), (0.52, 0.56), (0.70, 0.54), (0.86, 0.50, 1), (0.86, 0.565, 1), (0.58, 0.625, 1),
         (0.74, 0.665), (0.91, 0.675, 1)]
    pane(shape(B, 6), body)
    cut([(0.40, 0.86), (0.44, 0.68), (0.47, 0.55)])
    cut([(0.06, 0.30), (0.20, 0.22), (0.32, 0.17)])
    cut([(-0.30, 0.00), (-0.16, -0.18), (0.02, -0.26)])
    # 갈기: 목 뒤 코발트 불꽃 털 (윤곽 위로 넘침)
    pane(flames([(0.32, 0.82), (0.22, 0.64), (0.10, 0.44), (0.00, 0.28)],
                [(-0.22, 0.22), (-0.26, 0.44), (-0.18, 0.66), (-0.06, 0.86), (0.12, 1.00)]), J(COBALT, dv=0.12))
    cut([(0.02, 0.56), (-0.20, 0.56)])
    # 귀 (뒤로 뾰족, 안 루비)
    pane(shape([(0.34, 0.86, 1), (0.28, 1.20, 1), (0.56, 0.93, 1)], 2), J(ARGENT, dv=0.06))
    pane(shape([(0.36, 0.93, 1), (0.32, 1.10, 1), (0.47, 0.955, 1)], 2), J(RUBY))
    # 송곳니 · 혀
    pane([(0.72, 0.665), (0.80, 0.672), (0.765, 0.565)], J(WHITE))
    pane(ribbon([(0.62, 0.60), (0.82, 0.60), (0.97, 0.55), (1.02, 0.44), (0.98, 0.36)],
                [0.04, 0.048, 0.048, 0.04, 0.02], 6, cap=True), J(RUBY))
    # 가까운 앞다리 (높이 쳐듦) + 발
    fore = J(ARGENT, dv=0.04)
    pane(ribbon([(0.16, 0.30), (0.40, 0.26), (0.56, 0.38), (0.70, 0.40)], [0.125, 0.10, 0.08, 0.075], 6,
                cap=True), fore)
    paw((0.74, 0.41), 12, fore, r=0.082)
    cut([(0.42, 0.18), (0.40, 0.36)])
    # ---- 그리자유: 눈 · 눈썹 · 코 · 입술 · 털 · 넓적다리 소용돌이
    gris([(0.52, 0.86), (0.62, 0.91), (0.74, 0.84)], 0.02)
    gris([(0.56, 0.815), (0.62, 0.84), (0.69, 0.815)], 0.012)
    gdot((0.625, 0.82), 0.02)
    gris([(0.66, 0.78), (0.72, 0.76), (0.76, 0.78)], 0.009)
    gdot((0.875, 0.735), 0.02)
    gris([(0.64, 0.71), (0.76, 0.73), (0.88, 0.715)], 0.009)
    gris([(0.46, 0.80), (0.50, 0.70), (0.53, 0.62)], 0.011)
    gris([(-0.30, -0.26), (-0.40, -0.36), (-0.34, -0.48), (-0.22, -0.46), (-0.22, -0.36), (-0.30, -0.34)], 0.016)
    for p in ([(0.02, 0.18), (0.12, 0.10)], [(-0.08, 0.10), (0.04, 0.00)], [(-0.16, 0.00), (-0.04, -0.10)]):
        gris(p, 0.012)
    for p in ([(0.30, 0.48), (0.34, 0.40), (0.34, 0.30)], [(0.20, 0.44), (0.24, 0.34), (0.24, 0.26)],
              [(0.36, 0.58), (0.40, 0.50)]):
        gris(p, 0.012)
    for t in (tail[1], tail[2], tail[3]):
        gris([(t[0] + 0.05, t[1] - 0.04), (t[0] - 0.06, t[1] + 0.03)], 0.011)
    gris([(0.30, 0.30), (0.44, 0.31), (0.56, 0.40)], 0.009)


# ===================================================================== 와이번 (두 다리, 박쥐 날개)
def arm_dragon():
    _reset()
    # 먼 날개 (보라 막, 머리 뒤 위로) + 손가락
    pane(shape([(0.04, 0.30, 1), (0.12, 0.86, 1), (0.48, 1.10, 1), (0.44, 0.90), (0.48, 0.72, 1), (0.32, 0.64),
                (0.18, 0.42, 1)], 5), J(VIOLET, dv=-0.05))
    pane(ribbon([(0.04, 0.32), (0.12, 0.86), (0.48, 1.10)], [0.05, 0.04, 0.01], 4, cap=True), J(EMER, dv=-0.25))
    cut([(0.13, 0.84), (0.34, 0.70)])
    # 꼬리 (뒤로 감겨 고리, 화살촉 끝)
    tailc = J(EMER, dv=-0.05)
    tail = [(-0.08, -0.44), (-0.34, -0.72), (-0.68, -0.74), (-0.90, -0.48), (-0.84, -0.20), (-0.64, -0.12),
            (-0.54, -0.28)]
    pane(ribbon(tail, [0.15, 0.125, 0.10, 0.085, 0.07, 0.055, 0.045], 6, cap=True), tailc)
    pane(shape([(-0.62, -0.24, 1), (-0.44, -0.30, 1), (-0.50, -0.50, 1), (-0.62, -0.42)], 2), J(RUBY))
    for k in range(1, 5):
        a, b = tail[k], tail[k + 1]
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz); nx, nz = -dz / ln * 0.16, dx / ln * 0.16
        cut([(mx + nx, mz + nz), (mx - nx, mz - nz)])
    # 먼 다리 (앞으로 들어 할큄)
    fl = J(EMER, dv=-0.32)
    pane(ribbon([(0.06, -0.26), (0.28, -0.40), (0.46, -0.30)], [0.10, 0.075, 0.062], 6, cap=True), fl)
    paw((0.50, -0.28), 18, fl, r=0.068)
    # 가까운 날개: 손가락 끝 넷, 막 (루비 · 보라 번갈아)
    sh, el, wr = (0.0, 0.26), (-0.28, 0.48), (-0.32, 0.92)
    tips = [(-0.76, 1.12), (-1.04, 0.76), (-1.04, 0.34), (-0.78, 0.02)]
    root = (-0.12, -0.06)
    mids = []
    for a, b in zip(tips, tips[1:]):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        mids.append((m[0] + (wr[0] - m[0]) * 0.25, m[1] + (wr[1] - m[1]) * 0.25))
    memb = [RUBY, VIOLET, RUBY]
    for i in range(3):
        pane(shape([wr + (1,), tips[i] + (1,), mids[i], tips[i + 1] + (1,)], 5), J(memb[i]))
    pane(shape([wr + (1,), tips[3] + (1,), (-0.44, -0.04), root + (1,), sh + (1,), el + (1,)], 5), J(VIOLET, dv=0.1))
    pane(shape([sh + (1,), el + (1,), wr + (1,), (-0.40, 1.04, 1), tips[0] + (1,), (-0.46, 1.04), (-0.20, 0.84),
                (-0.12, 0.52), (0.08, 0.34, 1)], 4), J(RUBY, dv=0.08))
    cut([(el[0] - 0.02, el[1]), (-0.50, 0.30), (tips[3][0] * 0.55 + wr[0] * 0.45, tips[3][1] * 0.55 + wr[1] * 0.45)])
    arm = J(EMER, dv=0.06)
    for t in tips:
        pane(ribbon([wr, ((wr[0] + t[0]) / 2, (wr[1] + t[1]) / 2 + 0.03), t], [0.06, 0.045, 0.012], 4), arm)
    pane(ribbon([sh, el, wr], [0.075, 0.06, 0.05], 5, cap=True), arm)
    pane(ribbon([wr, (-0.26, 1.04), (-0.18, 1.14)], [0.045, 0.03, 0.006], 3), arm)
    # 몸 (목 · 몸통 · 넓적다리 한 윤곽) + 등 가시 (같은 유리)
    green = J(EMER)
    for p in ((0.26, 0.64), (0.16, 0.48), (0.04, 0.26), (-0.10, 0.06), (-0.18, -0.14), (-0.24, -0.34)):
        pane([(p[0] + 0.05, p[1] + 0.08), (p[0] - 0.17, p[1] + 0.07), (p[0] + 0.05, p[1] - 0.09)], green)
    B = [(0.52, 0.58), (0.44, 0.46), (0.40, 0.32), (0.40, 0.16), (0.34, -0.02), (0.22, -0.20), (0.10, -0.34),
         (0.06, -0.42), (0.16, -0.50), (0.20, -0.62), (0.06, -0.68), (-0.14, -0.62), (-0.24, -0.52), (-0.28, -0.34),
         (-0.22, -0.10), (-0.12, 0.10), (0.00, 0.30), (0.14, 0.46), (0.22, 0.62), (0.32, 0.74), (0.46, 0.72)]
    pane(shape(B, 6), green)
    cut([(0.08, 0.42), (0.24, 0.30), (0.40, 0.24)])
    cut([(-0.20, -0.14), (-0.02, -0.20), (0.20, -0.18)])
    # 배 비늘 (금 마디, 앞쪽 윤곽 안)
    bp = spl([(0.32, -0.08), (0.37, 0.10), (0.37, 0.28), (0.42, 0.44), (0.50, 0.56)], 1)
    for a, b in zip(bp, bp[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz); nx, nz = -dz / ln, dx / ln
        w = 0.14
        pane([(a[0] + nx * w * 0.1, a[1] + nz * w * 0.1), (b[0] + nx * w * 0.1, b[1] + nz * w * 0.1),
              (b[0] + nx * w, b[1] + nz * w), (a[0] + nx * w, a[1] + nz * w)], J(GOLD, dv=0.04))
    # 불길 (입 앞, 문장식 불꽃 혀)
    pane(flames([(0.80, 0.72), (0.86, 0.56), (0.80, 0.40)],
                [(1.12, 0.90), (1.48, 0.62), (1.40, 0.36), (1.08, 0.20)], pull=0.28), J(GOLD, dv=0.1))
    pane(flames([(0.84, 0.66), (0.90, 0.56), (0.84, 0.46)], [(1.14, 0.70), (1.28, 0.52), (1.10, 0.38)], pull=0.2),
         J(WHITE))
    # 머리: 아래턱 -> 윗머리 -> 뿔
    pane(shape([(0.44, 0.58), (0.60, 0.53), (0.88, 0.52, 1), (0.86, 0.44, 1), (0.60, 0.44), (0.44, 0.48)], 5),
         J(EMER, dv=-0.12))
    head = J(EMER, dv=0.14)
    pane(shape([(0.34, 0.66), (0.46, 0.80), (0.64, 0.82), (0.94, 0.69, 1), (0.92, 0.61, 1), (0.64, 0.59),
                (0.48, 0.55), (0.36, 0.58)], 6), head)
    pane(ribbon([(0.48, 0.78), (0.34, 0.90), (0.18, 0.95), (0.08, 0.88)], [0.05, 0.04, 0.026, 0.006], 5), J(PALEG))
    # 가까운 다리 + 발
    lg = J(EMER, dv=0.03)
    pane(ribbon([(0.10, -0.56), (0.06, -0.80), (0.20, -0.90)], [0.09, 0.065, 0.058], 6, cap=True), lg)
    paw((0.25, -0.90), -10, lg, r=0.07)
    # ---- 그리자유
    gris([(0.52, 0.74), (0.63, 0.80), (0.75, 0.74)], 0.018)
    gris([(0.57, 0.715), (0.63, 0.735), (0.70, 0.715)], 0.011)
    gdot((0.635, 0.716), 0.017)
    gdot((0.88, 0.665), 0.016)
    gris([(0.64, 0.615), (0.76, 0.625), (0.88, 0.60)], 0.009)
    for cx, cz in ((0.06, 0.00), (-0.08, -0.14), (0.12, -0.12), (-0.12, -0.36), (0.04, -0.34), (0.26, 0.38),
                   (0.28, 0.54), (0.14, 0.14), (-0.02, 0.12), (-0.14, -0.50)):
        pts = [(cx - 0.06 + 0.12 * k / 6, cz - 0.04 * math.sin(math.pi * k / 6)) for k in range(7)]
        gris(pts, 0.011)
    for i in range(3):
        m = mids[i]
        gris([((wr[0] * 0.6 + m[0] * 0.4), (wr[1] * 0.6 + m[1] * 0.4)), (m[0], m[1])], 0.010)
    gris([(-0.04, -0.46), (0.06, -0.54), (0.12, -0.50)], 0.013)


# ===================================================================== 뿔 기병 (일유니콘, 돌진하는 문장 짐승)
def hoof(c, ang, col, w=0.085, L=0.12):
    """갈라진 굽 (금 유리): ang 방향으로 뻗은 사다리꼴 + 가운데 갈림 그리자유."""
    a = math.radians(ang)
    ux, uz = math.cos(a), math.sin(a)
    nx, nz = -uz, ux
    p = [(c[0] - nx * w * 0.8, c[1] - nz * w * 0.8), (c[0] + nx * w * 0.8, c[1] + nz * w * 0.8),
         (c[0] + nx * w + ux * L, c[1] + nz * w + uz * L), (c[0] - nx * w + ux * L, c[1] - nz * w + uz * L)]
    pane(p, col)
    gris([(c[0] + ux * L * 0.35, c[1] + uz * L * 0.35), (c[0] + ux * L * 1.0, c[1] + uz * L * 1.0)], 0.010, 2)


def arm_su_unicorn():
    _reset()
    gold = J(GOLD)
    # 먼 다리 둘 (어두운 흰 유리): 앞으로 뻗은 앞다리 · 땅 짚은 뒷다리
    far = J(ARGENT, dv=-0.32)
    pane(ribbon([(0.18, 0.08), (0.42, 0.18), (0.60, 0.14), (0.72, 0.20)], [0.10, 0.075, 0.062, 0.058], 6,
                cap=True), far)
    hoof((0.74, 0.21), 20, gold)
    far2 = J(ARGENT, dv=-0.36)
    pane(ribbon([(-0.26, -0.28), (-0.08, -0.50), (-0.20, -0.72), (-0.12, -0.90)], [0.12, 0.08, 0.062, 0.058], 6,
                cap=True), far2)
    hoof((-0.11, -0.92), -80, gold)
    # 사자 꼬리 + 끝 루비 불꽃 뭉치
    tc = J(ARGENT, dv=-0.1)
    pane(ribbon([(-0.58, -0.06), (-0.80, 0.02), (-0.88, 0.24), (-0.78, 0.42)], [0.07, 0.06, 0.055, 0.05], 6,
                cap=True), tc)
    pane(flames([(-0.86, 0.38), (-0.76, 0.36), (-0.66, 0.42)],
                [(-0.52, 0.62), (-0.64, 0.80), (-0.84, 0.76), (-0.98, 0.56)], pull=0.3), J(RUBY))
    # 가까운 뒷다리 (땅 박차기)
    hl = J(ARGENT, dv=-0.12)
    pane(ribbon([(-0.46, -0.30), (-0.34, -0.54), (-0.50, -0.74), (-0.44, -0.94)], [0.13, 0.085, 0.065, 0.06], 6,
                cap=True), hl)
    hoof((-0.43, -0.96), -80, gold)
    cut([(-0.50, -0.58), (-0.26, -0.50)])
    # 몸 (머리 · 목 · 몸통 · 넓적다리 한 윤곽) + 염소 수염 (같은 유리)
    body = J(ARGENT)
    pane(ribbon([(0.66, 0.47), (0.65, 0.36), (0.60, 0.26)], [0.045, 0.035, 0.006], 5), body)
    B = [(0.80, 0.50, 1), (0.83, 0.58), (0.72, 0.70), (0.60, 0.80), (0.48, 0.85, 1), (0.38, 0.76), (0.22, 0.56),
         (0.04, 0.36), (-0.20, 0.22), (-0.46, 0.10), (-0.62, -0.04), (-0.66, -0.24), (-0.56, -0.40),
         (-0.42, -0.46), (-0.28, -0.36), (-0.10, -0.20), (0.12, -0.08), (0.30, 0.02), (0.38, 0.20), (0.44, 0.38),
         (0.56, 0.46), (0.70, 0.44)]
    pane(shape(B, 6), body)
    cut([(0.40, 0.82), (0.46, 0.62), (0.50, 0.44)])
    cut([(-0.34, 0.16), (-0.32, -0.08), (-0.24, -0.32)])
    cut([(-0.04, 0.32), (0.02, 0.06), (0.10, -0.10)])
    # 불꽃 갈기 (코발트, 목 뒤로 넘실)
    pane(flames([(0.46, 0.82), (0.34, 0.66), (0.20, 0.50), (0.06, 0.38)],
                [(-0.16, 0.40), (-0.12, 0.70), (0.10, 0.92), (0.38, 1.04)], pull=0.26), J(COBALT, dv=0.12))
    # 목 띠 (루비 + 금 가장자리) -- 문장 짐승의 목걸이
    pane(ribbon([(0.11, 0.48), (0.27, 0.36), (0.43, 0.24)], 0.07, 5), J(RUBY))
    # 귀
    pane(shape([(0.47, 0.80, 1), (0.42, 1.00, 1), (0.58, 0.84, 1)], 2), J(ARGENT, dv=0.06))
    # 뿔: 금 · 옅은 금 번갈은 비스듬한 마디 (꼬인 뿔)
    b0, b1 = (0.58, 0.80), (1.14, 1.32)
    ux, uz = b1[0] - b0[0], b1[1] - b0[1]
    ln = math.hypot(ux, uz); ux, uz = ux / ln, uz / ln
    nx, nz = -uz, ux
    w0 = 0.10
    tip = (b1[0] + ux * 0.06, b1[1] + uz * 0.06)
    pane([(b0[0] + nx * w0, b0[1] + nz * w0), (b0[0] - nx * w0, b0[1] - nz * w0), tip], J(GOLD))
    # 꼬인 결: 비스듬한 그리자유 줄
    for i in range(1, 6):
        t = i / 6.4
        wt = w0 * (1 - t)
        c = (b0[0] + ux * ln * t, b0[1] + uz * ln * t)
        gris([(c[0] - nx * wt * 0.9 - ux * 0.035, c[1] - nz * wt * 0.9 - uz * 0.035),
              (c[0] + nx * wt * 0.9 + ux * 0.035, c[1] + nz * wt * 0.9 + uz * 0.035)], max(0.008, 0.016 * (1 - t)), 2)
    # 가까운 앞다리 (높이 접어 올림)
    fl = J(ARGENT, dv=0.04)
    pane(ribbon([(0.24, 0.10), (0.48, 0.06), (0.56, -0.12), (0.66, -0.20)], [0.115, 0.08, 0.062, 0.058], 6,
                cap=True), fl)
    hoof((0.68, -0.21), -30, gold)
    cut([(0.40, -0.04), (0.56, 0.14)])
    # ---- 그리자유: 사나운 눈 · 콧구멍 · 입 · 어깨와 넓적다리 소용돌이 · 갈기 결
    gris([(0.56, 0.74), (0.64, 0.79), (0.74, 0.72)], 0.02)
    gris([(0.60, 0.69), (0.65, 0.71), (0.71, 0.685)], 0.012)
    gdot((0.655, 0.69), 0.018)
    gdot((0.79, 0.56), 0.017)
    gris([(0.70, 0.50), (0.78, 0.51), (0.82, 0.53)], 0.009)
    gris([(-0.44, -0.12), (-0.54, -0.22), (-0.48, -0.32), (-0.38, -0.28), (-0.40, -0.20)], 0.016)
    gris([(0.18, 0.18), (0.24, 0.08), (0.32, 0.10), (0.30, 0.18)], 0.013)
    for p in ([(-0.16, 0.10), (-0.08, -0.02)], [(-0.24, 0.06), (-0.16, -0.08)], [(-0.08, 0.16), (0.00, 0.04)]):
        gris(p, 0.011)
    for p in ([(0.30, 0.72), (0.14, 0.62), (0.02, 0.56)], [(0.36, 0.84), (0.24, 0.80), (0.16, 0.72)]):
        gris(p, 0.010)


# ===================================================================== 4차 (12-05): 그림체에 딱 맞는 무기 넷
# 카드 컷 = 창 (둥근 장미창 · 뾰족 아치 창) 안에 든 그림, 판 컷 (C11_CUT=board) = 대상만, 조각 적고 크게.
import os
ICE = '#5f9fd6'
ICE_L = '#b6d8ee'
FROST = '#e4eef2'
NIGHTB = '#16245e'
AMBER = '#c8641c'


def _board():
    return os.environ.get('C11_CUT') == 'board'


def _rot(p, a, c=(0.0, 0.0)):
    ca, sa = math.cos(a), math.sin(a)
    x, z = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * ca - z * sa, c[1] + x * sa + z * ca)


def arcpiece(c, r0, r1, a0, a1, n=8):
    """고리 조각 (도)."""
    o = [(c[0] + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r1,
          c[1] + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r1) for i in range(n + 1)]
    o += [(c[0] + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r0,
           c[1] + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r0) for i in range(n, -1, -1)]
    return o


def ring_lead(r, c=(0.0, 0.0)):
    """둥근 납 한 줄 (바탕을 동심원으로 가름)."""
    pane(ribbon([(c[0] + math.cos(math.radians(t)) * r, c[1] + math.sin(math.radians(t)) * r)
                 for t in range(0, 361, 8)], 0.004, 2), LEADKEY)


def _chord(c, R, p, d):
    """직선 p + t d 가 원 (c, R) 과 만나는 두 점 (없으면 None)."""
    fx, fz = p[0] - c[0], p[1] - c[1]
    a = d[0] * d[0] + d[1] * d[1]
    b = 2 * (fx * d[0] + fz * d[1])
    cc = fx * fx + fz * fz - R * R
    disc = b * b - 4 * a * cc
    if disc <= 0:
        return None
    sq = math.sqrt(disc)
    t0, t1 = (-b - sq) / (2 * a), (-b + sq) / (2 * a)
    return [(p[0] + d[0] * t0, p[1] + d[1] * t0), (p[0] + d[0] * t1, p[1] + d[1] * t1)]


def diaper(c, R, step, angs=(45, -45)):
    """둥근 바탕을 가르는 격자 납 (마름모 무늬)."""
    for ang in angs:
        d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
        nrm = (-d[1], d[0])
        k = int(R / step) + 1
        for i in range(-k, k + 1):
            off = (i + 0.5) * step
            ch = _chord(c, R, (c[0] + nrm[0] * off, c[1] + nrm[1] * off), d)
            if ch:
                cut(ch, 2)


def roundel(R, band=0.13, bg=None, border=None, nb=20, step=0.24, c=(0.0, 0.0), foils=0, foil_col=None):
    """둥근 창: 테 조각 nb 개 (번갈아) + 바탕 (격자 납) [+ 안쪽 작은 원 고리 (장미창)]."""
    bg = bg or NIGHTB
    border = border or (RUBY, GOLD)
    foil_col = foil_col or RUBY
    for i in range(nb):
        pane(arcpiece(c, R - band, R, 90 + 360 * i / nb, 90 + 360 * (i + 1) / nb, 6), J(border[i % len(border)]))
    pane(circle(c, R - band, 96), J(bg))
    if step:
        diaper(c, R - band, step)
    if foils:
        rf = band * 0.42
        for i in range(foils):
            a = 2 * math.pi * (i + 0.5) / foils
            pane(circle((c[0] + math.cos(a) * (R - band - rf * 1.15), c[1] + math.sin(a) * (R - band - rf * 1.15)),
                        rf, 16), J(foil_col if i % 2 == 0 else GOLD))


def _clip_poly_line(P, p0, d):
    """직선 p0 + t d 가 다각형 P 안에 드는 구간들."""
    ts = []
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        ex, ez = b[0] - a[0], b[1] - a[1]
        den = d[0] * ez - d[1] * ex
        if abs(den) < 1e-12:
            continue
        t = ((a[0] - p0[0]) * ez - (a[1] - p0[1]) * ex) / den
        u = ((a[0] - p0[0]) * d[1] - (a[1] - p0[1]) * d[0]) / den
        if 0 <= u < 1:
            ts.append(t)
    ts.sort()
    out = []
    for i in range(0, len(ts) - 1, 2):
        t0, t1 = ts[i], ts[i + 1]
        out.append([(p0[0] + d[0] * t0, p0[1] + d[1] * t0), (p0[0] + d[0] * t1, p0[1] + d[1] * t1)])
    return out


def lancet(w, z0, zs, band=0.12, bg=None, border=None, step=0.24, nbs=26):
    """뾰족 아치 창 (같은 변 아치). 테는 한 유리를 납으로 토막냄, 바탕은 마름모 격자 납."""
    bg = bg or NIGHTB
    border = border or RUBY

    def outline(w, z0, zs, n=18):
        pts = [(-w, z0), (-w, zs)]
        for i in range(1, n):
            a = math.radians(180 - 60 * i / n)
            pts.append((w + math.cos(a) * 2 * w, zs + math.sin(a) * 2 * w))
        pts.append((0.0, zs + math.sqrt(3) * w))
        for i in range(1, n):
            a = math.radians(60 - 60 * i / n)
            pts.append((-w + math.cos(a) * 2 * w, zs + math.sin(a) * 2 * w))
        pts.append((w, zs)); pts.append((w, z0))
        return pts
    pane(outline(w, z0, zs), J(border))
    P = outline(w - band, z0 + band, zs)
    dense = []
    for a, b in zip(P, P[1:] + P[:1]):
        L = math.hypot(b[0] - a[0], b[1] - a[1]); k = max(1, int(L / 0.03))
        dense += [(a[0] + (b[0] - a[0]) * t / k, a[1] + (b[1] - a[1]) * t / k) for t in range(k)]
    tot = len(dense)
    cx = 0.0; cz = (z0 + zs) / 2 + 0.3
    for i in range(nbs):
        p = dense[int(i * tot / nbs)]
        dx, dz = p[0] - cx, p[1] - cz
        ln = math.hypot(dx, dz) or 1
        cut([p, (p[0] + dx / ln * band * 1.0, p[1] + dz / ln * band * 1.0)], 2)
    pane(P, J(bg))
    if step:
        for ang in (45, -45):
            d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
            nrm = (-d[1], d[0])
            for i in range(-16, 17):
                off = (i + 0.5) * step
                p0 = (cx + nrm[0] * off, cz + nrm[1] * off)
                for sgm in _clip_poly_line(P, p0, d):
                    cut(sgm, 2)


def star4g(c, r, col, rot=0.0, k=0.34):
    pts = []
    for i in range(8):
        a = rot + math.pi / 4 * i
        rr = r if i % 2 == 0 else r * k
        pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
    pane(pts, col)


# --------------------------------------------------------------------- 프리즘 (빛 갈래)
def arm_r_prism():
    _reset()
    B = _board()
    if not B:
        roundel(1.0, band=0.12, border=(RUBY, GOLD), nb=22, step=0.25)
        sc, off = 0.86, (0.0, -0.02)
    else:
        sc, off = 1.0, (0.0, 0.0)
    T = lambda p: (p[0] * sc + off[0], p[1] * sc + off[1])
    # 들어오는 흰 빛 (왼쪽 아래 -> 왼쪽 면)
    hit = (-0.20, 0.04)
    src = (-1.0, -0.30) if not B else (-0.92, -0.42)
    pane([T(p) for p in ribbon([src, hit], [0.055, 0.05] if not B else [0.09, 0.08], 2)], J(WHITE))
    # 갈래 빛 (오른쪽 면에서 부채꼴로)
    O = (0.20, 0.04)
    cols = [RUBY, GOLD, PALEG, EMER, COBALT, VIOLET] if not B else [RUBY, GOLD, EMER, COBALT]
    a_top, a_bot = (18, -40) if not B else (30, -46)
    n = len(cols)
    for i, c in enumerate(cols):
        a0 = math.radians(a_top + (a_bot - a_top) * i / n)
        a1 = math.radians(a_top + (a_bot - a_top) * (i + 1) / n)

        def endp(a):
            if not B:
                return _chord((0, 0), 0.87 / sc, O, (math.cos(a), math.sin(a)))[1]
            return (O[0] + math.cos(a) * 0.86, O[1] + math.sin(a) * 0.86)
        e0, e1 = endp(a0), endp(a1)
        s0 = (O[0] - 0.02 * i, O[1] + 0.11 - 0.22 * i / n)
        s1 = (O[0] - 0.02 * (i + 1), O[1] + 0.11 - 0.22 * (i + 1) / n)
        pane([T(s0), T(e0), T(e1), T(s1)], J(c, dv=0.08))
    # 프리즘 (세모, 위가 꼭짓점): 왼쪽 밝은 면 · 오른쪽 그늘 면 [· 아래 띠]
    A, Bl, Br = (0.0, 0.54), (-0.52, -0.38), (0.52, -0.38)
    M = (0.05, -0.38)
    pane([T(A), T(Bl), T(M)], J(FROST))
    pane([T(A), T(M), T(Br)], J(ICE_L, dv=-0.12))
    if not B:
        gris([T((-0.30, -0.16)), T((-0.12, 0.20)), T((-0.03, 0.40))], 0.010)
        gris([T((0.12, 0.22)), T((0.28, -0.10))], 0.008)
    else:
        gris([(-0.32, -0.20), (-0.12, 0.22)], 0.018)


# --------------------------------------------------------------------- 천사 (고딕 창 천사, 빛의 활)
def _wing(s, B):
    """s = +1 오른쪽 / -1 왼쪽. 위로 곧게 선 날개: 겉깃 (금) + 첫째깃 (초록, 깃 끝 톱니)."""
    X = lambda p: (p[0] * s, p[1])
    edge = [(0.44, 1.10), (0.50, 0.98), (0.56, 0.86), (0.60, 0.70), (0.64, 0.56), (0.66, 0.38), (0.66, 0.20),
            (0.62, 0.02), (0.56, -0.16), (0.48, -0.36), (0.38, -0.50)]
    pts = [(0.14, 0.16, 1), (0.15, 0.55), (0.20, 0.92), (0.33, 1.20, 1)]
    for i, e in enumerate(edge):
        if i % 2 == 0:
            pts.append(e + (1,))
        else:
            pts.append((e[0] - 0.05, e[1] + 0.02, 1))
    pts += [(0.26, -0.18), (0.18, 0.0, 1)]
    pane([X(p) for p in shape(pts, 4)], J(EMER, dv=-0.02 if s > 0 else -0.12))
    if not B:
        for a, b in (((0.24, 0.10), (0.64, 0.12)), ((0.22, -0.10), (0.58, -0.22)), ((0.30, 0.40), (0.66, 0.46)),
                     ((0.36, 0.72), (0.60, 0.78))):
            cut([X(a), X(b)])
        for k in range(5):
            z = -0.22 + 0.24 * k
            gris([X((0.40, z + 0.02)), X((0.58, z + 0.10))], 0.008, 2)
    cov = [(0.14, 0.16, 1), (0.15, 0.55), (0.20, 0.92), (0.33, 1.20, 1), (0.40, 0.98), (0.44, 0.72),
           (0.42, 0.42), (0.34, 0.18), (0.22, 0.04, 1)]
    pane([X(p) for p in shape(cov, 5)], J(GOLD, dv=0.02 if s > 0 else -0.08))
    if not B:
        cut([X((0.17, 0.62)), X((0.43, 0.66))])
        for k in range(4):
            z = 0.12 + 0.18 * k
            gris([X((0.20, z + 0.10)), X((0.30, z)), X((0.38, z + 0.08))], 0.009)


def arm_sl_angel():
    _reset()
    B = _board()
    if not B:
        lancet(0.92, -1.24, 0.06, band=0.12, border=RUBY, step=0.27)
        star4g((0.0, 1.30), 0.11, J(PALEG))
    for s in (-1, 1):
        _wing(s, B)
    # 후광
    hc = (0.0, 0.50)
    if not B:
        pane(circle(hc, 0.27, 40), J(RUBY, dv=0.05))
        pane(circle(hc, 0.215, 36), J(GOLD, dv=0.06))
    else:
        pane(circle(hc, 0.28, 40), J(GOLD, dv=0.06))
    # 빛의 활 (오른쪽)
    bow = [(0.50, 0.46), (0.70, 0.26), (0.78, -0.04), (0.70, -0.34), (0.50, -0.56)]
    pane(ribbon(bow, [0.022, 0.05, 0.06, 0.05, 0.022] if not B else [0.035, 0.07, 0.08, 0.07, 0.035], 6,
                cap=True), J(PALEG, dv=0.1))
    if not B:
        gris([(0.50, 0.46), (0.47, -0.04), (0.50, -0.56)], 0.006, 4, taper=False)
    # 속옷 (코발트, 발끝까지 퍼짐)
    robe = [(-0.10, 0.30, 1), (-0.24, 0.22), (-0.27, -0.10), (-0.33, -0.55), (-0.42, -0.94, 1), (-0.20, -0.99),
            (0.0, -1.0), (0.20, -0.99), (0.42, -0.94, 1), (0.33, -0.55), (0.27, -0.10), (0.24, 0.22), (0.10, 0.30, 1)]
    pane(shape(robe, 5), J(COBALT, dv=0.14))
    if not B:
        for x0, x1 in ((-0.04, -0.10), (0.12, 0.18), (0.26, 0.34)):
            gris([(x0, -0.44), (x1, -0.92)], 0.010)
    for x in (-0.12, 0.12):
        pane(shape([(x - 0.07, -0.96, 1), (x + 0.07, -0.96, 1), (x + 0.05, -1.06), (x - 0.05, -1.06)], 3),
             J(WHITE))
    # 겉옷 (루비): 어깨에서 비스듬히 감아 내림
    mantle = [(-0.12, 0.28, 1), (-0.27, 0.20), (-0.32, -0.12), (-0.37, -0.50), (-0.40, -0.80, 1), (-0.10, -0.64),
              (0.12, -0.42), (0.28, -0.20, 1), (0.25, 0.10), (0.20, 0.22), (0.06, 0.24, 1)]
    pane(shape(mantle, 5), J(RUBY, dv=0.08))
    if not B:
        cut([(-0.28, 0.06), (-0.10, -0.10), (0.10, -0.12)])
        cut([(-0.34, -0.36), (-0.18, -0.46)])
        for p in ([(-0.20, 0.10), (-0.24, -0.30)], [(-0.06, -0.02), (-0.20, -0.50)], [(0.10, -0.02), (0.02, -0.30)]):
            gris(p, 0.010)
    pane(ribbon([(-0.40, -0.80), (-0.10, -0.64), (0.12, -0.42), (0.28, -0.20)], 0.035 if not B else 0.05, 4),
         J(GOLD))
    # 오른팔 (소매) + 손 + 빛 화살
    pane(ribbon([(0.20, 0.16), (0.34, 0.02), (0.48, -0.06)], [0.075, 0.065, 0.055], 5, cap=True), J(RUBY, dv=-0.14))
    pane(ribbon([(0.40, -0.13), (0.90, 0.09)], 0.018 if not B else 0.03, 2), J(WHITE, dv=0.02))
    pane([(0.84, 0.15), (1.0, 0.13), (0.89, 0.01)], J(GOLD, dv=0.1))
    pane(circle((0.53, -0.06), 0.055, 14), J(WHITE))
    # 목 · 머리 (머리칼 금 + 얼굴 흰)
    pane(shape([(-0.05, 0.36, 1), (0.05, 0.36, 1), (0.06, 0.26, 1), (-0.06, 0.26, 1)], 2), J(WHITE, dv=-0.06))
    pane(shape([(0.0, 0.67), (0.13, 0.62), (0.16, 0.46), (0.12, 0.33), (0.0, 0.30), (-0.12, 0.33), (-0.16, 0.46),
                (-0.13, 0.62)], 6), J(PALEG, dv=-0.06))
    pane(shape([(0.0, 0.60), (0.095, 0.55), (0.105, 0.44), (0.07, 0.36), (0.0, 0.335), (-0.07, 0.36),
                (-0.105, 0.44), (-0.095, 0.55)], 6), J(WHITE))
    for s in (-1, 1):
        gris([(s * 0.065, 0.505), (s * 0.04, 0.515), (s * 0.015, 0.505)], 0.010 if not B else 0.016)
        gdot((s * 0.04, 0.488), 0.012 if not B else 0.016)
        gris([(s * 0.075, 0.535), (s * 0.04, 0.55), (s * 0.012, 0.54)], 0.006)
    gris([(0.0, 0.52), (-0.008, 0.45), (0.012, 0.425)], 0.006)
    gris([(-0.025, 0.385), (0.0, 0.378), (0.025, 0.385)], 0.007)
    if not B:
        for s in (-1, 1):
            gris([(s * 0.03, 0.64), (s * 0.11, 0.58), (s * 0.13, 0.42)], 0.008)


# --------------------------------------------------------------------- 궤도 행성 (장미창 속 고리 행성)
def arm_sp_saturn():
    _reset()
    B = _board()
    phi = math.radians(-22)
    if not B:
        roundel(1.42, band=0.12, border=(COBALT, GOLD), nb=24, step=0.0, foils=16, foil_col=RUBY)
        for k in range(12):
            a = math.radians(15 + 30 * k)
            cut([(math.cos(a) * 1.05, math.sin(a) * 1.05), (math.cos(a) * 1.20, math.sin(a) * 1.20)], 2)
        ring_lead(1.05)
        for (x, z, r) in ((-0.62, 0.66, 0.10), (0.66, -0.70, 0.09), (0.18, 0.88, 0.07), (-0.84, -0.40, 0.07),
                          (0.86, 0.50, 0.07), (-0.30, -0.90, 0.06)):
            star4g((x, z), r, J(WHITE if r > 0.075 else PALEG))
    Rp = 0.50
    a_in, a_mid, a_out = 0.66, 0.84, 1.02
    sq = 0.30

    def ring_part(r0, r1, t0, t1, n=8):
        o = []
        for i in range(n + 1):
            t = t0 + (t1 - t0) * i / n
            o.append(_rot((math.cos(t) * r1, math.sin(t) * r1 * sq), phi))
        for i in range(n, -1, -1):
            t = t0 + (t1 - t0) * i / n
            o.append(_rot((math.cos(t) * r0, math.sin(t) * r0 * sq), phi))
        return o

    segs = 2 if B else 4

    def ring(t0, t1):
        for (r0, r1), col in zip(((a_in, a_mid), (a_mid + 0.012, a_out)), (ICE_L, ICE)):
            for k in range(segs):
                u0 = t0 + (t1 - t0) * k / segs
                u1 = t0 + (t1 - t0) * (k + 1) / segs
                pane(ring_part(r0, r1, u0, u1), J(col, dv=(0.06 if k % 2 else -0.04)))
    ring(0, math.pi)
    bands = [-Rp, -0.30, -0.10, 0.10, 0.30, Rp] if not B else [-Rp, -0.17, 0.17, Rp]
    cols = [GOLD, AMBER, PALEG, GOLD, AMBER] if not B else [GOLD, PALEG, AMBER]
    for (v0, v1), col in zip(zip(bands, bands[1:]), cols):
        pts = []
        n = 10
        for i in range(n + 1):
            v = v0 + (v1 - v0) * i / n
            pts.append(_rot((math.sqrt(max(Rp * Rp - v * v, 0)), v), phi))
        for i in range(n, -1, -1):
            v = v0 + (v1 - v0) * i / n
            pts.append(_rot((-math.sqrt(max(Rp * Rp - v * v, 0)), v), phi))
        pane(_dedupe(pts), J(col, dv=0.02))
    if not B:
        gris([_rot((-0.30, 0.34), phi), _rot((-0.12, 0.43), phi)], 0.012)
        for v in (-0.20, 0.0, 0.20):
            w = math.sqrt(Rp * Rp - v * v) * 0.8
            gris([_rot((-w, v), phi), _rot((0.0, v + 0.025), phi), _rot((w, v), phi)], 0.007)
    ring(math.pi, 2 * math.pi)


# --------------------------------------------------------------------- 얼음탑 (눈송이 장미창)
def arm_frost():
    _reset()
    B = _board()
    if not B:
        R = 1.24
        for i in range(24):
            pane(arcpiece((0, 0), R - 0.13, R, 90 + 15 * i, 105 + 15 * i, 4), J(ICE if i % 2 else COBALT))
        pane(circle((0, 0), R - 0.13, 96), J(NIGHTB))
        ring_lead(0.68)
        for k in range(6):
            a = math.radians(120 + 60 * k)
            cut([(math.cos(a) * 0.30, math.sin(a) * 0.30), (math.cos(a) * 1.11, math.sin(a) * 1.11)], 2)
    Lm = 1.11 if not B else 1.0
    wsh = 0.075 if not B else 0.11
    for k in range(6):
        a = math.radians(90 + 60 * k)
        P = lambda u, v, a=a: _rot((u, v), a)
        brs = ((0.50, 0.30, 0.085), (0.26, 0.17, 0.06)) if not B else ((0.48, 0.32, 0.12),)
        for (u0, ln, wb) in brs:
            for sgn in (1, -1):
                e = (u0 + ln * 0.80, sgn * ln * 0.95)
                pane([P(u0 - wb * 0.4, 0), P(e[0] - wb * 0.3, e[1] + sgn * wb * 0.5),
                      P(e[0] + wb * 0.45, e[1] - sgn * wb * 0.05), P(u0 + wb * 0.9, 0)],
                     J(ICE_L if u0 > 0.4 else ICE, dv=0.04 * sgn))
        pane([P(0.18, 0), P(0.24, wsh), P(0.56, wsh * 0.92), P(0.56, -wsh * 0.92), P(0.24, -wsh)], J(FROST))
        pane([P(0.56, wsh * 0.92), P(Lm - 0.20, wsh * 0.75), P(Lm - 0.20, -wsh * 0.75), P(0.56, -wsh * 0.92)],
             J(ICE, dv=0.1))
        pane([P(Lm - 0.20, wsh * 1.5), P(Lm, 0), P(Lm - 0.20, -wsh * 1.5), P(Lm - 0.26, 0)], J(ICE_L, dv=0.06))
        if not B:
            gris([P(0.26, 0), P(0.52, 0)], 0.008, 2)
            gris([P(0.60, 0), P(0.86, 0)], 0.007, 2)
    hexa = [_rot((0.24, 0), math.radians(90 + 60 * k + 30)) for k in range(6)]
    pane(hexa, J(FROST, dv=0.06))
    if not B:
        star4g((0, 0), 0.13, J(WHITE, dv=0.1), rot=math.pi / 2)
    else:
        pane(circle((0, 0), 0.10, 12), J(WHITE, dv=0.1))


WEAPONS = {
    'arm_pistol': (arm_pistol, (0, 0), NAVY, 22),
    'arm_su_wolf': (arm_su_wolf, (0, 0), NAVY),
    'arm_dragon': (arm_dragon, (0, 0), NAVY),
    'arm_su_unicorn': (arm_su_unicorn, (0, 0), NAVY),
    'arm_r_prism': (arm_r_prism, (0, 0), NAVY),
    'arm_sl_angel': (arm_sl_angel, (0, 0), NAVY),
    'arm_sp_saturn': (arm_sp_saturn, (0, 0), NAVY),
    'arm_frost': (arm_frost, (0, 0), NAVY),
}


# ===================================================================== 5차 (12-05, 전부 굽기): 나머지 유리 무기 아홉
# 카드 = 창 (장미창 · 뾰족 아치) 안 그림, 판 = 대상만 (조각 적고 크게, 그리자유 굵게 · 적게).
def star5(c, r, col, rot=90.0, k=0.45):
    pts = []
    for i in range(10):
        a = math.radians(rot + 36 * i)
        rr = r if i % 2 == 0 else r * k
        pts.append((c[0] + math.cos(a) * rr, c[1] + math.sin(a) * rr))
    pane(pts, col)


def _tail(c, d, L, w, cols):
    """c 에서 d 쪽으로 가늘어지는 불꼬리 (겹 띠: 바깥 -> 안)."""
    e = (c[0] + d[0] * L, c[1] + d[1] * L)
    for k, col in enumerate(cols):
        f = 1.0 - k * 0.42
        e2 = (c[0] + d[0] * L * (1 - k * 0.22), c[1] + d[1] * L * (1 - k * 0.22))
        pane(ribbon([c, ((c[0] + e2[0]) / 2, (c[1] + e2[1]) / 2), e2], [w * f, w * f * 0.6, 0.006], 4), J(col))
    return e


# --------------------------------------------------------------------- 유성 파편 (떨어지는 별)
def arm_stars():
    _reset()
    B = _board()
    d = (0.74, 0.67)
    if not B:
        lancet(0.86, -1.2, 0.0, band=0.12, border=COBALT, step=0.26)
        for (x, z, r) in ((0.5, 1.0, 0.1), (-0.55, 0.62, 0.09), (0.56, -0.62, 0.09)):
            star4g((x, z), r, J(WHITE))
        for (c, r, L) in (((0.36, 0.56), 0.27, 0.62), ((-0.24, -0.5), 0.44, 0.95)):
            _tail(c, d, L, r * 1.0, [RUBY, GOLD])
            star5(c, r, J(PALEG), rot=90 + 20, k=0.55)
            pane(circle(c, r * 0.3, 12), J(WHITE, dv=0.06))
    else:
        c = (-0.3, -0.3)
        _tail(c, d, 1.15, 0.34, [RUBY, GOLD, PALEG])
        cut([(c[0] + 0.25, c[1] + 0.5), (c[0] + 0.5, c[1] + 0.25)], 2)
        star5(c, 0.46, J(PALEG), rot=90 + 20, k=0.52)
        pane(circle(c, 0.15, 12), J(WHITE, dv=0.06))
        gris([(c[0] - 0.22, c[1] + 0.02), (c[0] - 0.08, c[1] + 0.2)], 0.016)


# --------------------------------------------------------------------- 대변이 (별빛 소용돌이)
def _spiral(sc, arm_w, cols, n_arm=3, turn=260):
    for k in range(n_arm):
        a0 = 2 * math.pi * k / n_arm
        P, W = [], []
        m = 9
        for i in range(m):
            t = i / (m - 1)
            a = a0 + math.radians(turn) * t
            r = (0.14 + 0.82 * t) * sc
            P.append((math.cos(a) * r, math.sin(a) * r))
            W.append(arm_w * (1.0 - 0.85 * t) * (0.5 + 0.5 * min(1, t * 4)))
        pane(ribbon(P, W, 4), J(cols[k % len(cols)], dv=0.04 * k))


def arm_m_polyX():
    _reset()
    B = _board()
    if not B:
        roundel(1.24, band=0.12, border=(VIOLET, GOLD), nb=22, step=0.27)
        _spiral(0.95, 0.2, [VIOLET, COBALT, '#9a4fc0'])
        for (x, z, r) in ((0.55, 0.62, 0.07), (-0.7, 0.3, 0.06), (0.2, -0.82, 0.07), (-0.45, -0.6, 0.05),
                          (0.82, -0.2, 0.05)):
            star4g((x, z), r, J(WHITE))
        pane(circle((0, 0), 0.2, 20), J(PALEG))
        star4g((0, 0), 0.15, J(WHITE, dv=0.08), rot=math.pi / 4)
        for a in (30, 150, 270):
            r = math.radians(a)
            gris([(math.cos(r) * 0.3, math.sin(r) * 0.3), (math.cos(r + 0.5) * 0.5, math.sin(r + 0.5) * 0.5)], 0.008)
    else:
        _spiral(1.1, 0.34, [VIOLET, COBALT, '#9a4fc0'], turn=230)
        pane(circle((0, 0), 0.27, 22), J(PALEG))
        star4g((0, 0), 0.2, J(WHITE, dv=0.08), rot=math.pi / 4)


# --------------------------------------------------------------------- 불씨 함정 (제단 촛불)
def _candle(s, B):
    T = lambda p: (p[0] * s, p[1] * s)
    # 촛대: 넓은 발 · 기둥 마디 · 받침 접시 (금)
    pane([T(p) for p in shape([(-0.42, -1.0, 1), (0.42, -1.0, 1), (0.3, -0.86), (0.1, -0.78, 1), (-0.1, -0.78, 1),
                               (-0.3, -0.86)], 4)], J(GOLD))
    pane([T(p) for p in [(-0.07, -0.8), (0.07, -0.8), (0.07, -0.42), (-0.07, -0.42)]], J(AMBER))
    pane([T(p) for p in circle((0, -0.6), 0.12, 14)], J(GOLD, dv=0.06))
    pane([T(p) for p in shape([(-0.38, -0.38, 1), (0.38, -0.38, 1), (0.3, -0.46), (-0.3, -0.46)], 3)], J(GOLD, dv=-0.06))
    # 초 (흰 밀랍, 흘러내린 자국)
    wax = [(-0.17, -0.4, 1), (0.17, -0.4, 1), (0.17, 0.22, 1), (0.1, 0.25), (0.04, 0.18), (-0.04, 0.24), (-0.17, 0.2, 1)]
    pane([T(p) for p in shape(wax, 3)], J(WHITE))
    if not B:
        cut([T((-0.17, -0.06)), T((0.0, -0.1)), T((0.17, -0.04))], 3)
        gris([T((0.1, 0.18)), T((0.12, 0.02)), T((0.11, -0.12))], 0.012)
        gris([T((-0.08, 0.2)), T((-0.1, 0.06))], 0.01)
    # 심지 · 불꽃 (바깥 루비 -> 금 -> 옅은 금)
    pane([T(p) for p in [(-0.012, 0.24), (0.012, 0.24), (0.012, 0.32), (-0.012, 0.32)]], GRIS)
    fl = lambda w, h, z0: [T(p) for p in shape([(0.0, z0 + h, 1), (w * 0.5, z0 + h * 0.5), (w, z0 + h * 0.18),
                                               (w * 0.7, z0), (0.0, z0 - h * 0.08), (-w * 0.7, z0), (-w, z0 + h * 0.18),
                                               (-w * 0.5, z0 + h * 0.5)], 5)]
    pane(fl(0.2, 0.62, 0.26), J(RUBY))
    pane(fl(0.13, 0.42, 0.28), J(GOLD))
    pane(fl(0.07, 0.22, 0.3), J(PALEG, dv=0.1))


def arm_tr_ember():
    _reset()
    B = _board()
    if not B:
        lancet(0.8, -1.2, 0.0, band=0.12, border=EMER, step=0.25, bg='#2a1650')
        pane(circle((0.0, 0.52), 0.42, 30), J(AMBER, dv=-0.1))
        pane(circle((0.0, 0.52), 0.3, 26), J(GOLD, dv=-0.2))
        _candle(0.92, B)
        for (x, z, r) in ((-0.42, 0.66, 0.06), (0.44, 0.9, 0.05), (0.36, 0.3, 0.05), (-0.3, 1.02, 0.045)):
            pane([(x, z + r * 1.6), (x + r, z), (x, z - r * 1.2), (x - r, z)], J(RUBY if r > 0.05 else GOLD, dv=0.1))
        # 바닥 판 (밟는 자리): 쪼개진 붉은 판석
        pane([(-0.68, -1.06), (0.68, -1.06), (0.6, -0.92), (-0.6, -0.92)], J(RUBY, dv=-0.2))
    else:
        _candle(1.0, B)


# --------------------------------------------------------------------- 위성 추락 (얼굴 있는 달이 불꼬리 끌고)
def _moon(c, r, B):
    # 불꼬리 (오른쪽 위로)
    d = (0.72, 0.69)
    tips = []
    for k, (off, L) in enumerate(((-0.7, 1.5), (0.0, 2.1), (0.7, 1.6))):
        nrm = (-d[1], d[0])
        b = (c[0] + nrm[0] * off * r + d[0] * r * 0.4, c[1] + nrm[1] * off * r + d[1] * r * 0.4)
        tips.append((b, L))
    for col, sh in ((RUBY, 1.0), (GOLD, 0.7)):
        for (b, L) in tips:
            e = (b[0] + d[0] * L * r * sh, b[1] + d[1] * L * r * sh)
            w = r * 0.36 * sh
            pane(ribbon([(b[0] - d[0] * 0.1, b[1] - d[1] * 0.1), ((b[0] + e[0]) / 2, (b[1] + e[1]) / 2), e],
                        [w, w * 0.55, 0.006], 4), J(col))
    # 달 (흰 은빛, 그늘 쪽 초승 조각)
    pane(circle(c, r, 40), J(ARGENT, dv=0.06))
    sh = []
    for i in range(21):
        a = math.radians(-60 + 180 * i / 20)
        sh.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r))
    for i in range(20, -1, -1):
        a = math.radians(-60 + 180 * i / 20)
        sh.append((c[0] + math.cos(a) * r * 0.62 + r * 0.32, c[1] + math.sin(a) * r * 0.86 - r * 0.04))
    pane(_dedupe(sh), J(ARGENT, dv=-0.22))
    # 얼굴 (그리자유): 엄한 눈썹 · 감은 눈 · 코 · 입
    w = 0.02 if B else 0.012
    for s in (-1, 1):
        x = c[0] - r * 0.12 + s * r * 0.28
        # 눈썹: 낮고 곧은 활 (덤덤한 옛 창 얼굴)
        gris([(x - r * 0.17, c[1] + r * 0.24), (x, c[1] + r * 0.3), (x + r * 0.17, c[1] + r * 0.25)], w)
        # 뜬 눈 (위 눈꺼풀 선 + 눈동자)
        gris([(x - r * 0.13, c[1] + r * 0.12), (x, c[1] + r * 0.17), (x + r * 0.13, c[1] + r * 0.11)], w * 0.8,
             taper=False)
        gdot((x + r * 0.02, c[1] + r * 0.08), r * 0.055)
    gris([(c[0] - r * 0.1, c[1] + r * 0.14), (c[0] - r * 0.18, c[1] - r * 0.16), (c[0] - r * 0.06, c[1] - r * 0.2)], w)
    gris([(c[0] - r * 0.36, c[1] - r * 0.4), (c[0] - r * 0.12, c[1] - r * 0.37), (c[0] + r * 0.12, c[1] - r * 0.42)],
         w, taper=False)
    if not B:
        for (x, z, rr) in ((0.3, 0.4, 0.06), (0.12, -0.5, 0.05)):
            gdot((c[0] + x * r * 1.4, c[1] + z * r * 1.4), rr * r * 0.6)


def arm_a_moon():
    _reset()
    B = _board()
    if not B:
        roundel(1.2, band=0.12, border=(COBALT, ARGENT), nb=22, step=0.25)
        for (x, z, r) in ((-0.62, 0.5, 0.07), (0.66, -0.4, 0.07), (-0.2, 0.86, 0.05), (-0.8, -0.1, 0.05)):
            star4g((x, z), r, J(PALEG))
        _moon((-0.2, -0.22), 0.44, B)
    else:
        _moon((-0.25, -0.25), 0.58, B)


# --------------------------------------------------------------------- 빙판 (금 간 얼음판)
def _ice_slab(s, B):
    T = lambda p: (p[0] * s, p[1] * s)
    top = [(0.0, -0.5), (1.1, 0.02), (0.0, 0.52), (-1.1, 0.02)]
    th = 0.16
    # 두께 (앞 두 면: 코발트 · 짙은 얼음)
    pane([T(p) for p in [(-1.1, 0.02), (0.0, -0.5), (0.0, -0.5 - th), (-1.1, 0.02 - th)]], J(COBALT, dv=0.1))
    pane([T(p) for p in [(0.0, -0.5), (1.1, 0.02), (1.1, 0.02 - th), (0.0, -0.5 - th)]], J(ICE, dv=-0.2))
    # 윗면: 부딪친 자리에서 쐐기 조각으로 갈라짐
    c = (0.12, 0.02)
    dense = []
    for a, b in zip(top, top[1:] + top[:1]):
        for k in range(12):
            t = k / 12
            dense.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    marks = [0, 5, 11, 17, 22, 27, 33, 40, 44] if not B else [0, 8, 17, 26, 35, 42]
    cols = [ICE_L, FROST, ICE, ICE_L, FROST, ICE, FROST, ICE_L, ICE]
    for i, m0 in enumerate(marks):
        m1 = marks[(i + 1) % len(marks)]
        seg = dense[m0:m1 + 1] if m1 > m0 else dense[m0:] + dense[:m1 + 1]
        pane([T(c)] + [T(p) for p in seg], J(cols[i % len(cols)], dv=0.03 * (i % 3)))
    if not B:
        # 둘레 금 (안쪽 고리 납)
        ring = [(c[0] + (p[0] - c[0]) * 0.45, c[1] + (p[1] - c[1]) * 0.45) for p in top]
        cut([T(p) for p in ring + ring[:1]], 2)
        for p in (dense[8], dense[30]):
            gris([T((c[0] + (p[0] - c[0]) * 0.55, c[1] + (p[1] - c[1]) * 0.55)),
                  T((c[0] + (p[0] - c[0]) * 0.85, c[1] + (p[1] - c[1]) * 0.85 + 0.03))], 0.008)
    # 솟은 얼음 결정 (뒤쪽)
    for (x, h, w, col) in ((-0.38, 0.5, 0.12, ICE_L), (-0.2, 0.34, 0.1, FROST), (0.42, 0.42, 0.11, ICE_L)):
        z0 = 0.2
        pane([T((x - w, z0)), T((x - w * 0.6, z0 + h * 0.8)), T((x, z0 + h)), T((x + w * 0.6, z0 + h * 0.8)),
              T((x + w, z0))], J(col, dv=0.05))
        pane([T((x, z0)), T((x, z0 + h)), T((x + w * 0.6, z0 + h * 0.8)), T((x + w, z0))], J(ICE, dv=0.05))


def arm_f_ice():
    _reset()
    B = _board()
    if not B:
        roundel(1.24, band=0.12, border=(EMER, ARGENT), nb=22, step=0.26)
        for (x, z, r) in ((-0.5, 0.75, 0.07), (0.55, 0.7, 0.06), (0.0, 0.95, 0.05)):
            star4g((x, z), r, J(WHITE))
        _ice_slab(0.92, B)
    else:
        _ice_slab(1.0, B)


# --------------------------------------------------------------------- 거품 늪 (무지갯빛 방울에 갇힌 적)
IRID = [VIOLET, COBALT, EMER, GOLD, RUBY, COBALT]


def _bubble(c, r, B, imp=False, k0=0):
    pane(circle(c, r, 36), J(ARGENT, dv=-0.04))
    if imp:
        s = r * 0.9
        pane(shape([(c[0] - 0.22 * s, c[1] - 0.34 * s), (c[0] - 0.2 * s, c[1] + 0.06 * s), (c[0] - 0.36 * s, c[1] + 0.3 * s, 1),
                    (c[0] - 0.12 * s, c[1] + 0.2 * s), (c[0], c[1] + 0.34 * s), (c[0] + 0.12 * s, c[1] + 0.2 * s),
                    (c[0] + 0.36 * s, c[1] + 0.3 * s, 1), (c[0] + 0.2 * s, c[1] + 0.06 * s),
                    (c[0] + 0.22 * s, c[1] - 0.34 * s)], 3), J('#5a6a7c'))
        gdot((c[0] - 0.08 * s, c[1] + 0.12 * s), 0.035 * s)
        gdot((c[0] + 0.08 * s, c[1] + 0.12 * s), 0.035 * s)
    band = max(0.09, r * 0.2)
    n = 6 if not B else 5
    for i in range(n):
        a0 = 100 + 360 * i / n
        pane(arcpiece(c, r - band, r, a0, a0 + 360 / n, 8), J(IRID[(i + k0) % len(IRID)], dv=0.12))
    pane(arcpiece(c, r * 0.5, r * 0.7, 120, 165, 6), J(WHITE, dv=0.1))
    pane(arcpiece(c, r * 0.5, r * 0.66, -60, -25, 4), J(WHITE, dv=-0.05))


def arm_f_soap():
    _reset()
    B = _board()
    if not B:
        roundel(1.24, band=0.12, border=(VIOLET, EMER), nb=22, step=0.26)
        # 바닥 늪 (초록 물결 조각)
        Rin = 1.11
        for i, z0 in enumerate((-0.6, -0.82)):
            xa = math.sqrt(Rin * Rin - (z0 - 0.07) ** 2)
            wave = [(-xa + 2 * xa * k / 24, z0 + 0.06 * math.sin(k * 1.3 + i * 2) * (1 if 0 < k < 24 else 0))
                    for k in range(25)]
            a0 = math.atan2(wave[-1][1], wave[-1][0])
            a1 = math.atan2(wave[0][1], wave[0][0])
            arc = [(math.cos(a0 + (a1 - a0) * t / 16) * Rin, math.sin(a0 + (a1 - a0) * t / 16) * Rin) for t in range(1, 16)]
            pane(wave + arc, J(EMER, dv=-0.12 * i))
        _bubble((-0.08, 0.0), 0.56, B)
        _bubble((0.6, 0.58), 0.26, B, k0=2)
        _bubble((-0.7, 0.3), 0.2, B, k0=4)
        _bubble((0.66, -0.3), 0.17, B, k0=1)
    else:
        _bubble((-0.12, -0.08), 0.64, B)
        _bubble((0.66, 0.42), 0.3, B, k0=2)
        _bubble((0.74, -0.4), 0.2, B, k0=4)


# --------------------------------------------------------------------- 불고리 (불 마법진 장미창)
def _fire_ring(r0, r1, L, n, B):
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        w = math.pi / n * 0.92
        base0 = (math.cos(a - w) * r1 * 0.96, math.sin(a - w) * r1 * 0.96)
        base1 = (math.cos(a + w) * r1 * 0.96, math.sin(a + w) * r1 * 0.96)
        tip = (math.cos(a + 0.18) * (r1 + L), math.sin(a + 0.18) * (r1 + L))
        mid = (math.cos(a - 0.1) * (r1 + L * 0.5), math.sin(a - 0.1) * (r1 + L * 0.5))
        pane(shape([base0 + (1,), mid, tip + (1,), (math.cos(a + w * 0.6) * (r1 + L * 0.3),
                                                    math.sin(a + w * 0.6) * (r1 + L * 0.3)), base1 + (1,)], 4),
             J(GOLD if i % 2 else RUBY, dv=0.05))
    for i in range(n):
        a0 = 360 * i / n
        pane(arcpiece((0, 0), r0, r1, a0, a0 + 360 / n, 4), J(RUBY if i % 2 else AMBER, dv=-0.05))


def arm_f_firering():
    _reset()
    B = _board()
    if not B:
        roundel(1.3, band=0.12, border=(RUBY, GOLD), nb=24, step=0.0, foils=12, foil_col=GOLD)
        _fire_ring(0.42, 0.56, 0.32, 12, B)
        # 가운데 마법진: 육각 별 (금 띠)
        for k in range(2):
            pts = [(math.cos(math.radians(90 + 120 * i + 60 * k)) * 0.34,
                    math.sin(math.radians(90 + 120 * i + 60 * k)) * 0.34) for i in range(3)]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                pane(ribbon([a, b], 0.03, 2), J(PALEG, dv=0.05))
        pane(circle((0, 0), 0.09, 12), J(RUBY))
    else:
        _fire_ring(0.5, 0.7, 0.4, 10, B)


# --------------------------------------------------------------------- 성역 (빛살 감싼 아몬드 후광 + 십자)
def arm_f_holy():
    _reset()
    B = _board()
    s = 0.86 if not B else 1.0
    if not B:
        lancet(0.86, -1.2, 0.0, band=0.12, border=GOLD, step=0.26, bg=COBALT)
    H, W = 1.0 * s, 0.6 * s
    oc = (0.0, -0.18 if not B else 0.0)
    ves = shape([(0, H, 1), (W * 0.72, H * 0.52), (W, 0), (W * 0.72, -H * 0.52), (0, -H, 1), (-W * 0.72, -H * 0.52),
                 (-W, 0), (-W * 0.72, H * 0.52)], 6)
    ves = [(p[0] + oc[0], p[1] + oc[1]) for p in ves]
    N = len(ves)
    nr = 16 if not B else 10
    for i in range(nr):
        a, b = int(i * N / nr), int((i + 1) * N / nr)
        seg = ves[a:b + 1] if b < N else ves[a:] + ves[:1]
        pane([oc] + seg, J(GOLD if i % 2 else PALEG, dv=0.04))
    pane(circle(oc, 0.3 * s, 26), J(WHITE, dv=0.02))
    # 십자 (루비 가운데)
    cw = 0.07 * s if not B else 0.09
    pane([(oc[0] - cw, oc[1] - 0.5 * s), (oc[0] + cw, oc[1] - 0.5 * s), (oc[0] + cw, oc[1] + 0.2 * s),
          (oc[0] + 0.3 * s, oc[1] + 0.2 * s), (oc[0] + 0.3 * s, oc[1] + 0.2 * s + 2 * cw), (oc[0] + cw, oc[1] + 0.2 * s + 2 * cw),
          (oc[0] + cw, oc[1] + 0.52 * s), (oc[0] - cw, oc[1] + 0.52 * s), (oc[0] - cw, oc[1] + 0.2 * s + 2 * cw),
          (oc[0] - 0.3 * s, oc[1] + 0.2 * s + 2 * cw), (oc[0] - 0.3 * s, oc[1] + 0.2 * s), (oc[0] - cw, oc[1] + 0.2 * s)],
         J(RUBY, dv=0.08))
    if not B:
        pane(circle((oc[0], oc[1] + 0.2 * s + cw), cw * 0.8, 10), J(PALEG))
        for (x, z) in ((-0.5, 0.95), (0.5, 0.95)):
            star4g((x, z), 0.07, J(WHITE))


# --------------------------------------------------------------------- 분광 광선 (무지갯빛 굵은 빛줄)
def arm_r_rainbow():
    _reset()
    B = _board()
    if not B:
        roundel(1.24, band=0.12, border=(ARGENT, COBALT), nb=22, step=0.26)
    ang = math.radians(28)
    d = (math.cos(ang), math.sin(ang))
    nrm = (-d[1], d[0])
    src = (-0.72, -0.4) if not B else (-0.78, -0.42)
    L = 1.62 if not B else 1.7
    cols = [RUBY, GOLD, PALEG, EMER, COBALT, VIOLET]
    bw = 0.075 if not B else 0.095
    tot = bw * len(cols)
    segs = 4 if not B else 3
    for i, col in enumerate(cols):
        o0 = tot / 2 - bw * i
        o1 = o0 - bw
        for k in range(segs):
            t0, t1 = L * k / segs, L * (k + 1) / segs
            flare = lambda t: 1.0 + 0.25 * t / L
            P = lambda t, o: (src[0] + d[0] * t + nrm[0] * o * flare(t), src[1] + d[1] * t + nrm[1] * o * flare(t))
            pane([P(t0, o0), P(t1, o0), P(t1, o1), P(t0, o1)], J(col, dv=0.06 * (k % 2)))
    # 빛 근원: 금 보석 (팔각 별) + 흰 가운데
    star4g(src, 0.34 if not B else 0.4, J(GOLD), rot=math.pi / 8, k=0.5)
    pane(circle(src, 0.15 if not B else 0.18, 16), J(WHITE))
    if not B:
        gris([(src[0] - 0.07, src[1] + 0.02), (src[0] + 0.02, src[1] + 0.09)], 0.01)
        end = (src[0] + d[0] * L, src[1] + d[1] * L)
        star4g((end[0] + 0.02, end[1] + 0.02), 0.2, J(WHITE, dv=0.05), rot=math.pi / 4)


WEAPONS.update({
    'arm_stars': (arm_stars, (0, 0), NAVY),
    'arm_m_polyX': (arm_m_polyX, (0, 0), NAVY),
    'arm_tr_ember': (arm_tr_ember, (0, 0), NAVY),
    'arm_a_moon': (arm_a_moon, (0, 0), NAVY),
    'arm_f_ice': (arm_f_ice, (0, 0), NAVY),
    'arm_f_soap': (arm_f_soap, (0, 0), NAVY),
    'arm_f_firering': (arm_f_firering, (0, 0), NAVY),
    'arm_f_holy': (arm_f_holy, (0, 0), NAVY),
    'arm_r_rainbow': (arm_r_rainbow, (0, 0), NAVY),
})


# ===================================================================== 12-05 다시 배정: 운명의 수레바퀴 (로타 포르투나에 장미창)
# 금 바퀴 · 바큇살 여덟 · 손잡이 못 여덟 (키 바퀴 실루엣) · 위 세 칸 금 유리에 그리자유 'VII' (777) ·
# 가운데 눈 가린 포르투나 얼굴 · 꼭대기 왕관, 카드는 바퀴 뒤로 터지는 호박 빛살
def _vii(th, r0, h, w):
    """칸 (각 th) 안에 바깥쪽이 위인 'VII' 그리자유."""
    t = (math.sin(th), -math.cos(th))
    u = (math.cos(th), math.sin(th))
    P = lambda x, y: (u[0] * y + t[0] * x, u[1] * y + t[1] * x)
    y0, y1 = r0, r0 + h
    sw = 0.016
    gris([P(-w * 0.50, y1), P(-w * 0.28, y0)], sw, 2, taper=False)
    gris([P(-w * 0.28, y0), P(-w * 0.06, y1)], sw, 2, taper=False)
    for x in (w * 0.16, w * 0.40):
        gris([P(x, y0), P(x, y1)], sw, 2, taper=False)
    for y in (y0, y1):
        gris([P(w * 0.06, y), P(w * 0.50, y)], sw * 0.7, 2, taper=False)


def arm_jackpot():
    _reset()
    B = _board()
    s = 1.0 if B else 0.92
    if not B:
        roundel(1.34, band=0.12, border=(VIOLET, GOLD), nb=24, step=0.27)
        # 바퀴 뒤로 터지는 빛살 (777 이면 터짐)
        for i in range(16):
            a = math.radians(11.25 + 22.5 * i)
            L = 1.18 if i % 2 == 0 else 1.02
            d = math.radians(4.5)
            pane([(math.cos(a - d) * 0.80, math.sin(a - d) * 0.80), (math.cos(a) * L, math.sin(a) * L),
                  (math.cos(a + d) * 0.80, math.sin(a + d) * 0.80)], J(AMBER if i % 2 else PALEG, dv=0.04))
    R0, R1, R2 = 0.20 * s, 0.80 * s, 0.95 * s
    # 손잡이 못 여덟 (바큇살 끝을 테 밖으로 이음)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        d = (math.cos(a), math.sin(a))
        pane(ribbon([(d[0] * R2 * 0.96, d[1] * R2 * 0.96), (d[0] * R2 * 1.16, d[1] * R2 * 1.16)],
                    0.040 if not B else 0.055, 2), J(GOLD, dv=-0.05))
        pane(circle((d[0] * R2 * 1.20, d[1] * R2 * 1.20), 0.065 if not B else 0.085, 14), J(GOLD, dv=0.05))
    # 테 (금 조각 여덟)
    for k in range(8):
        pane(arcpiece((0, 0), R1, R2, 22.5 + 45 * k, 67.5 + 45 * k, 8), J(GOLD))
    # 칸 여덟: 위 셋 = 밝은 금 유리 (VII), 나머지 = 보석 유리
    cols = {2: PALEG, 1: PALEG, 3: PALEG, 0: RUBY, 4: RUBY, 5: COBALT, 6: EMER, 7: COBALT} if not B else \
        {2: PALEG, 1: RUBY, 3: RUBY, 0: COBALT, 4: COBALT, 5: EMER, 6: VIOLET, 7: EMER}
    for k in range(8):
        c0 = 45 * k - 22.5
        pane(arcpiece((0, 0), R0, R1, c0, c0 + 45, 8), J(cols[k], dv=0.06 if cols[k] == PALEG else 0.0))
    # 바큇살 (흰 은 유리 띠)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        d = (math.cos(a), math.sin(a))
        pane(ribbon([(d[0] * R0 * 0.9, d[1] * R0 * 0.9), (d[0] * R1 * 1.01, d[1] * R1 * 1.01)],
                    0.042 if not B else 0.06, 2), J(ARGENT, dv=0.05))
    if not B:
        for k in (1, 2, 3):
            _vii(math.radians(45 * k), 0.40, 0.22, 0.26)
        for k in (0, 4, 5, 6, 7):         # 나머지 칸: 잎 덩굴 그리자유
            a = math.radians(45 * k)
            u = (math.cos(a), math.sin(a))
            gris([(u[0] * 0.30, u[1] * 0.30), (u[0] * 0.50 + u[1] * 0.06, u[1] * 0.50 - u[0] * 0.06),
                  (u[0] * 0.66, u[1] * 0.66)], 0.012)
    # 가운데: 금 고리 + 눈 가린 포르투나 얼굴
    pane(circle((0, 0), R0 * 1.12, 28), J(GOLD, dv=0.08))
    pane(circle((0, 0), R0 * 0.82, 24), J(WHITE))
    fw = 0.012 if not B else 0.02
    gris([(-R0 * 0.70, R0 * 0.10), (0.0, R0 * 0.18), (R0 * 0.70, R0 * 0.10)], fw * 2.2, 4, taper=False)   # 눈가리개
    gris([(0.0, R0 * 0.05), (-R0 * 0.08, -R0 * 0.25), (R0 * 0.04, -R0 * 0.30)], fw)
    gris([(-R0 * 0.22, -R0 * 0.50), (0.0, -R0 * 0.46), (R0 * 0.22, -R0 * 0.50)], fw, taper=False)
    # 꼭대기 왕관 (테 위에 얹힘)
    zc = R2 * 1.0
    crown = [(-0.20, zc - 0.02, 1), (0.20, zc - 0.02, 1), (0.22, zc + 0.20, 1), (0.12, zc + 0.10, 1), (0.0, zc + 0.24, 1),
             (-0.12, zc + 0.10, 1), (-0.22, zc + 0.20, 1)]
    pane(shape(crown, 2), J(GOLD, dv=0.12))
    pane(circle((0.0, zc + 0.05), 0.045, 12), J(RUBY))
    if not B:
        for x in (-0.12, 0.12):
            gdot((x, zc + 0.04), 0.014)


WEAPONS.update({
    'arm_jackpot': (arm_jackpot, (0, 0), NAVY),
})


# --------------------------------------------------------------------- 공격 그림 (판 컷 · 대상만)
PALEB = '#cfe2f2'


def _lens(c, r0, r1, a, w):
    """가운데에서 바깥으로 뻗는 뾰족 꽃잎 (r0 -> r1, 반폭 w 도)."""
    P = lambda r, t: (c[0] + math.cos(math.radians(t)) * r, c[1] + math.sin(math.radians(t)) * r)
    rm = (r0 + r1) / 2
    return shape([P(r0, a) + (1,), P(rm * 0.9, a - w), P(r1 * 0.96, a - w * 0.55), P(r1, a) + (1,),
                  P(r1 * 0.96, a + w * 0.55), P(rm * 0.9, a + w)], 5)


def atk_holy():
    """성역 바닥: 위에서 본 장미창 원판 (정원 · 가운데 대칭). 게임이 장판 크기로 깔고 천천히 돌림."""
    _reset()
    O = (0.0, 0.0)
    R = 1.0
    nb = 24
    for i in range(nb):   # 바깥 테: 금 · 옅은 금 번갈아
        pane(arcpiece(O, R - 0.12, R, 360 * i / nb, 360 * (i + 1) / nb, 4), J(GOLD if i % 2 else PALEG, dv=0.04))
    nw = 16
    for i in range(nw):   # 바탕: 옅은 파랑 쐐기 (납이 바퀴살처럼)
        a0, a1 = 360 * i / nw, 360 * (i + 1) / nw
        pane([O] + [(math.cos(math.radians(a0 + (a1 - a0) * k / 4)) * (R - 0.12),
                     math.sin(math.radians(a0 + (a1 - a0) * k / 4)) * (R - 0.12)) for k in range(5)],
             J(PALEB if i % 2 else ICE_L, dv=0.03))
    for i in range(8):    # 꽃잎 여덟 (금) + 사이 작은 꽃잎 (하양)
        a = 90 + 45 * i
        pane(_lens(O, 0.22, 0.84, a, 13), J(GOLD if i % 2 else PALEG, dv=0.05))
        pane(_lens(O, 0.36, 0.70, a + 22.5, 9), J(WHITE, dv=0.06))
    for i in range(8):    # 테 안 작은 원 (하양)
        a = math.radians(90 + 45 * i + 22.5)
        pane(circle((math.cos(a) * 0.80, math.sin(a) * 0.80), 0.06, 14), J(FROST))
    for i in range(8):    # 가운데: 금 고리 + 흰 빛
        pane(arcpiece(O, 0.16, 0.25, 360 * i / 8, 360 * (i + 1) / 8, 4), J(GOLD if i % 2 else PALEG, dv=0.08))
    pane(circle(O, 0.16, 24), J(WHITE, dv=0.08))


def atk_ice():
    """빙판: 위에서 본 금 간 얼음판 한 장 (둥근 불규칙 원 · 깨진 모서리, 금 = 납선)."""
    _reset()
    rnd = random.Random(11)
    n = 22
    edge = []
    for i in range(n):   # 모난 가장자리 (곧은 토막 = 깨진 얼음 모서리)
        t = 2 * math.pi * (i + rnd.uniform(-0.25, 0.25)) / n
        r = 1.0 + 0.04 * math.sin(3 * t + 0.6) + rnd.uniform(-0.06, 0.05)
        if i in (5, 15):
            r -= 0.08
        edge.append((math.cos(t) * r, math.sin(t) * r * 0.96))
    c = (0.12, -0.08)   # 부딪친 자리 (조금 비켜)
    marks = [0, 3, 5, 8, 10, 13, 15, 18, 20]
    MID = '#93bfe3'
    cols_o = [ICE_L, FROST, PALEB, MID, FROST, ICE_L, PALEB, FROST, MID]
    cols_i = [FROST, PALEB, FROST, ICE_L, FROST, PALEB, ICE_L, FROST, PALEB]
    k_in = [0.50, 0.32, 0.58, 0.40, 0.30, 0.55, 0.42, 0.34, 0.60]
    for i, m0 in enumerate(marks):
        m1 = marks[(i + 1) % len(marks)]
        seg = edge[m0:m1 + 1] if m1 > m0 else edge[m0:] + edge[:m1 + 1]
        ka, kb = k_in[i], k_in[(i + 1) % len(k_in)]
        pa = (c[0] + (seg[0][0] - c[0]) * ka, c[1] + (seg[0][1] - c[1]) * ka)
        pb = (c[0] + (seg[-1][0] - c[0]) * kb, c[1] + (seg[-1][1] - c[1]) * kb)
        # 안 금은 곧게 가다 한 번 꺾임 (거미줄처럼 고르지 않게)
        q = seg[len(seg) // 2]
        km = (ka + kb) / 2 + rnd.uniform(-0.12, 0.12)
        kink = (c[0] + (q[0] - c[0]) * km, c[1] + (q[1] - c[1]) * km)
        pane(seg + [pb, kink, pa], J(cols_o[i], dv=0.02 * (i % 3)))
        pane([c, pa, kink, pb], J(cols_i[i], dv=0.03))
        if i in (1, 4, 7):   # 바깥 조각에 잔금 하나 (안 금에서 가장자리 쪽으로)
            e = seg[len(seg) // 2]
            cut([kink, ((kink[0] + e[0]) / 2 + 0.05, (kink[1] + e[1]) / 2 - 0.03), (e[0] * 0.97, e[1] * 0.97)], 2)
    pane(circle(c, 0.06, 10), J(FROST, dv=0.1))


WEAPONS.update({
    'atk_holy': (atk_holy, (0, 0), NAVY),
    'atk_ice': (atk_ice, (0, 0), NAVY),
})


# --------------------------------------------------------------------- 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 · 대상만. 잔 조각 없이 굵은 유리 몇 장 (작게 써도 납 그물이 덩어리로 읽히게).
SMOKE_G = '#8d93a6'    # 잿빛 푸른 유리 (연기)
SMOKE_L = '#b3aec2'    # 옅은 보랏빛 잿빛


def fx_shot_glass():
    """탄: 옆에서 본 불붙은 구슬, 머리 오른쪽. 뒤로 루비 · 호박 불꼬리 (끝이 뾰족한 유리 혀)."""
    _reset()
    pane(flames([(0.40, 0.34), (0.10, 0.0), (0.40, -0.34)],
                [(-0.56, 0.30), (-1.16, 0.02), (-0.56, -0.28)], 4, 0.22), J(RUBY))
    pane(flames([(0.42, 0.22), (0.22, 0.0), (0.42, -0.22)],
                [(-0.26, 0.14), (-0.74, -0.02), (-0.26, -0.16)], 4, 0.22), J(AMBER, dv=0.12))
    # 머리: 앞이 뾰족한 금 구슬, 앞쪽 반달은 흰 유리 (빛 받는 쪽)
    pane(shape([(1.02, 0.0, 1), (0.82, 0.30), (0.50, 0.37), (0.24, 0.24), (0.16, 0.0), (0.24, -0.24),
                (0.50, -0.37), (0.82, -0.30)], 5), J(PALEG, dv=0.04))
    pane(shape([(1.02, 0.0, 1), (0.82, 0.30), (0.56, 0.365, 1), (0.66, 0.18), (0.69, 0.0), (0.66, -0.18),
                (0.56, -0.365, 1), (0.82, -0.30)], 5), J(WHITE, dv=0.08))


def fx_beam_glass():
    """광선 한 토막 (4 : 1, 좌우는 잘린 띠): 흰 심 · 옅은 금 띠 · 바깥 루비/호박 불 혀 띠. 조각은 폭 0.5 마다 되풀이."""
    _reset()
    X0, X1, P = -2.0, 2.0, 0.5
    n = int(round((X1 - X0) / P))
    for s in (1, -1):
        # 바깥 띠: 조각마다 가운데가 바깥으로 살짝 뾰족 (불빛 혀), 납이 비스듬히 가름
        for i in range(n):
            a, b = X0 + i * P, X0 + (i + 1) * P
            k = 0.06
            a0, b0 = (a + k * s if i else a), (b + k * s if i < n - 1 else b)
            pts = [(a, 0.19 * s), (b, 0.19 * s), (b0, 0.33 * s), ((a + b) / 2 + 0.05, 0.40 * s), (a0, 0.33 * s)]
            pane(pts, J(RUBY if i % 2 else AMBER, dv=-0.04))
    # 금 심 (긴 조각, 비스듬한 납) + 가운데 흰 심
    for i in range(4):
        a, b = X0 + i * 1.0, X0 + (i + 1) * 1.0
        e0, e1 = (0.07 if i else 0), (0.07 if i < 3 else 0)
        pane([(a - e0, -0.195), (b - e1, -0.195), (b + e1, 0.195), (a + e0, 0.195)], J(PALEG, dv=0.06))
    for i in range(2):
        a, b = X0 + i * 2.0 + (0.5 if i else 0), X0 + (i + 1) * 2.0 + (0.5 if i == 0 else 0)
        pane([(a, -0.085), (b, -0.085), (b, 0.085), (a, 0.085)], J(WHITE, dv=0.12))


def fx_boom_glass():
    """폭발 한 송이 (정면): 흰 심 (납으로 갈라진 조각) · 금 불꽃 혀 · 루비/호박 불 혀 (길이 들쭉날쭉, 바깥으로 곧게) ·
    뒤로 잿빛 연기 덩이."""
    _reset()
    rnd = random.Random(5)
    for a, r in ((140, 0.32), (30, 0.28), (255, 0.27)):
        t = math.radians(a)
        pane(circle((math.cos(t) * 0.60, math.sin(t) * 0.60), r, 18), J(SMOKE_G if a != 30 else SMOKE_L))
    def tongue(a, r1, L, w, sway, col):
        b0 = (math.cos(a - w) * r1, math.sin(a - w) * r1)
        b1 = (math.cos(a + w) * r1, math.sin(a + w) * r1)
        tip = (math.cos(a + sway) * (r1 + L), math.sin(a + sway) * (r1 + L))
        m0 = (math.cos(a - w * 0.55 - sway) * (r1 + L * 0.5), math.sin(a - w * 0.55 - sway) * (r1 + L * 0.5))
        m1 = (math.cos(a + w * 0.55 - sway) * (r1 + L * 0.45), math.sin(a + w * 0.55 - sway) * (r1 + L * 0.45))
        pane(shape([b0 + (1,), m0, tip + (1,), m1, b1 + (1,)], 4), col)
    n = 12
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n + rnd.uniform(-0.07, 0.07)
        L = (0.52, 0.30, 0.44, 0.26)[i % 4] + rnd.uniform(-0.04, 0.04)
        tongue(a, 0.48, L, math.pi / n * 1.0, rnd.uniform(-0.10, 0.10), J(RUBY if i % 2 else AMBER, dv=0.02))
    m = 10
    for i in range(m):
        a = 2 * math.pi * i / m + rnd.uniform(-0.06, 0.06)
        tongue(a, 0.28, 0.24 + 0.08 * (i % 2), math.pi / m * 1.05, rnd.uniform(-0.08, 0.08),
               J(GOLD if i % 2 else PALEG, dv=0.04))
    # 흰 심: 둥근 조각을 납 셋이 갈라 (깨진 빛 덩이)
    core = circle((0, 0), 0.31, 30)
    for k in range(3):
        a0, a1 = 2 * math.pi * k / 3 + 0.4, 2 * math.pi * (k + 1) / 3 + 0.4
        pts = [(0.04, 0.03)] + [(math.cos(a0 + (a1 - a0) * j / 8) * 0.31, math.sin(a0 + (a1 - a0) * j / 8) * 0.31)
                                for j in range(9)]
        pane(pts, J(WHITE if k != 1 else PALEG, dv=0.1))


def fx_smoke_glass():
    """연기 덩이: 잿빛 유리 둥근 덩이 넷이 겹친 구름 (납이 덩이를 가름) + 그리자유 소용돌이 한 획."""
    _reset()
    for (c, r, col) in (((-0.34, -0.16), 0.40, SMOKE_G), ((0.36, -0.20), 0.36, SMOKE_G),
                        ((0.02, 0.18), 0.48, SMOKE_L), ((0.44, 0.30), 0.26, SMOKE_L)):
        pane(circle(c, r, 26), J(col, dv=0.03))
    gris([(-0.22, 0.10), (-0.06, 0.34), (0.20, 0.32), (0.24, 0.12), (0.08, 0.06)], 0.022, 4)
    gris([(-0.52, -0.22), (-0.36, -0.36), (-0.14, -0.28)], 0.016, 4)


def fx_ring_glass():
    """충격파 고리 (위에서 본): 금 · 옅은 금 유리 조각 열여섯을 이은 고리, 가운데는 비움. 테 굵기 반지름 13%."""
    _reset()
    n = 16
    for i in range(n):
        pane(arcpiece((0, 0), 0.87, 1.0, 360 * i / n, 360 * (i + 1) / n, 5), J(GOLD if i % 2 else PALEG, dv=0.04))


WEAPONS.update({
    'fx_shot_glass': (fx_shot_glass, (0, 0), NAVY),
    'fx_beam_glass': (fx_beam_glass, (0, 0), NAVY),
    'fx_boom_glass': (fx_boom_glass, (0, 0), NAVY),
    'fx_smoke_glass': (fx_smoke_glass, (0, 0), NAVY),
    'fx_ring_glass': (fx_ring_glass, (0, 0), NAVY),
})
