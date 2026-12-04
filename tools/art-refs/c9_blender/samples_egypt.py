"""c11 egypt 샘플: 태양 기둥 (날개 해 원반) · 불딱정벌레 떼 (스카라베) · 말 떼 (전차) — 신왕국 벽화 식.

좌표: X = 앞(오른쪽), Z = 위. 모든 것은 XZ 평면의 납작한 면/띠, 카메라는 정옆.
그리는 순서 = 앞뒤 (나중에 부른 것이 앞). 면마다 가는 테두리 (붉은 갈색) 를 바로 위에 얹는다.
점 목록의 (x, z, 1) 은 꺾인 점.
"""
import math
import bmesh
from rig import _link, NAVY
from style_egypt import flat, BLUE, LAPIS, GREEN, RED, YEL, GOLD, BLACK, WHITE, BROWN, OL

OLW = 0.016          # 테두리 굵기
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
        # 겹친 변환: 뒤집기는 바깥 것과 곱함, 각도는 바깥 뒤집기에 따라 부호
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
    bm.faces.new(vs)
    return _link(bm, 'fig', flat(hx), outline=False)


def _band(c, w, hx, y, closed):
    """중심선 c [(x, z, u)] (이미 변환됨) + 굵기 -> 띠."""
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


def fill(pts, hx, n=8, ol=OL, w=OLW):
    """닫힌 윤곽 -> 평면 안료 + 가는 테두리."""
    c = _tc(pts, n, True)
    _face([(x, z) for x, z, _ in c], hx, _y())
    if ol:
        _band(c, w * _S(), ol, _y(), True)


def poly(pts, hx, ol=OL, w=OLW):
    fill([(p[0], p[1], 1) for p in pts], hx, n=1, ol=ol, w=w)


def line(pts, w, hx, n=8, ol=OL, ow=OLW, closed=False):
    """띠 (굵기 숫자 · 목록). ol 이면 테두리 색 띠를 먼저 깔아 양옆 테두리."""
    c = _tc(pts, n, closed)
    s = _S()
    if ol:
        ww = [v * s + 2 * ow * s for v in w] if not isinstance(w, (int, float)) else w * s + 2 * ow * s
        _band(c, ww, ol, _y(), closed)
    ww = [v * s for v in w] if not isinstance(w, (int, float)) else w * s
    _band(c, ww, hx, _y(), closed)


def disc(c, r, hx, ol=OL, w=OLW, n=24, sq=1.0):
    fill([(c[0] + math.cos(2 * math.pi * i / n) * r * sq, c[1] + math.sin(2 * math.pi * i / n) * r)
          for i in range(n)], hx, n=2, ol=ol, w=w)


def ring(c, r, wd, hx, n=24):
    line([(c[0] + math.cos(2 * math.pi * i / n) * r, c[1] + math.sin(2 * math.pi * i / n) * r) for i in range(n)],
         wd, hx, n=2, ol=None, closed=True)


def eye(c, L, tilt=0.0, line_col=BLACK):
    """호루스 눈 식: 흰 아몬드 + 검은 눈동자 + 눈 화장 꼬리."""
    ca, sa = math.cos(tilt), math.sin(tilt)
    R = lambda x, z: (c[0] + x * ca - z * sa, c[1] + x * sa + z * ca)
    H = L * 0.42
    fill([(*R(-L / 2, 0), 1), R(-L * 0.05, H / 2), (*R(L / 2, 0.0), 1), R(-L * 0.05, -H / 2)], WHITE,
         n=6, ol=line_col, w=L * 0.12)
    disc(R(L * 0.02, 0), H * 0.36, BLACK, ol=None, n=12)
    line([R(-L / 2, 0), R(-L * 0.85, -H * 0.15)], L * 0.10, line_col, n=2, ol=None)


def ankh(c, s, hx=BLUE):
    x, z = c
    line([(x, z + 0.62 * s), (x - 0.13 * s, z + 0.80 * s), (x, z + 1.0 * s), (x + 0.13 * s, z + 0.80 * s)],
         0.07 * s, hx, n=6, closed=True)
    line([(x - 0.24 * s, z + 0.58 * s, 1), (x + 0.24 * s, z + 0.58 * s, 1)], 0.09 * s, hx, n=1)
    line([(x, z + 0.58 * s, 1), (x, z, 1)], [0.08 * s, 0.13 * s], hx, n=1)


def glyphs(x, ztop, zbot, w, seed=0, lines=True):
    """상형문자 한 줄 (세로): 양옆 가는 줄 + 위에서 아래로 간단한 글자 (해 · 물결 · 빵 · 갈대 · 입 · 앙크 …)."""
    import random as _r
    rnd = _r.Random(seed)
    if lines:
        for dx in (-w / 2, w / 2):
            line([(x + dx, ztop, 1), (x + dx, zbot, 1)], w * 0.05, LAPIS, n=1, ol=None)
    g = w * 0.62
    z = ztop - w * 0.12
    kinds = ['sun', 'water', 'loaf', 'reed', 'mouth', 'ankh', 'bar', 'reed2', 'basket']
    last = None
    while True:
        k = rnd.choice([q for q in kinds if q != last]); last = k
        h = {'sun': g * 0.7, 'water': g * 0.32, 'loaf': g * 0.42, 'reed': g * 1.1, 'mouth': g * 0.36,
             'ankh': g * 1.1, 'bar': g * 0.22, 'reed2': g * 1.1, 'basket': g * 0.42}[k]
        if z - h < zbot:
            break
        cz = z - h / 2
        if k == 'sun':
            ring((x, cz), h * 0.42, h * 0.16, RED, n=14); disc((x, cz), h * 0.10, RED, ol=None, n=6)
        elif k == 'water':
            pts = [(x - g / 2 + i * g / 8, cz + (h * 0.35 if i % 2 else -h * 0.35), 1) for i in range(9)]
            line(pts, h * 0.22, BLUE, n=1, ol=None)
        elif k == 'loaf':
            fill([(x - g * 0.42, cz - h / 2, 1), (x - g * 0.30, cz + h * 0.2), (x, cz + h / 2), (x + g * 0.30, cz + h * 0.2),
                  (x + g * 0.42, cz - h / 2, 1)], LAPIS, n=3, ol=None)
        elif k == 'basket':
            fill([(x - g * 0.45, cz + h / 2, 1), (x + g * 0.45, cz + h / 2, 1), (x + g * 0.30, cz - h * 0.2), (x, cz - h / 2),
                  (x - g * 0.30, cz - h * 0.2)], BLACK, n=3, ol=None)
        elif k in ('reed', 'reed2'):
            xs = (x,) if k == 'reed' else (x - g * 0.2, x + g * 0.2)
            for xx in xs:
                fill([(xx, cz - h / 2, 1), (xx + g * 0.10, cz), (xx + g * 0.02, cz + h / 2, 1), (xx - g * 0.10, cz + h * 0.1)],
                     GREEN, n=3, ol=None)
        elif k == 'mouth':
            fill([(x - g * 0.45, cz, 1), (x, cz + h / 2), (x + g * 0.45, cz, 1), (x, cz - h / 2)], RED, n=3, ol=None)
        elif k == 'ankh':
            line([(x, cz + h * 0.06), (x - g * 0.16, cz + h * 0.26), (x, cz + h * 0.5), (x + g * 0.16, cz + h * 0.26)],
                 g * 0.09, BLUE, n=4, ol=None, closed=True)
            line([(x - g * 0.28, cz + h * 0.04, 1), (x + g * 0.28, cz + h * 0.04, 1)], g * 0.10, BLUE, n=1, ol=None)
            line([(x, cz + h * 0.04, 1), (x, cz - h / 2, 1)], g * 0.10, BLUE, n=1, ol=None)
        elif k == 'bar':
            line([(x - g * 0.42, cz, 1), (x + g * 0.42, cz, 1)], h * 0.7, BLACK, n=1, ol=None)
        z -= h + w * 0.16


# ===================================================================== 태양 기둥 (날개 해 원반 + 아텐 빛살)
def _wing():
    """오른쪽 날개: 원반 옆에서 밖으로 펴며 아래로 감싸 내려옴. 아래 줄부터 그려 위 줄 깃 끝이 아래를 덮음."""
    def T(u):
        return (0.30 + 1.06 * u, 1.90 + 0.12 * math.sin(math.pi * u * 0.8) - 0.62 * u * u)

    def B(u):
        return (0.24 + 0.86 * u, 1.42 - 0.66 * u ** 1.4)

    def P(u, f):
        a, b = T(u), B(u)
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)

    def row(f0, f1, n, cols, tip):
        for i in range(n):
            ua, ub = i / n, (i + 1) / n
            um = (ua + ub) / 2
            pts = [(*P(ua, f0), 1), (*P(ub, f0), 1), P(ub, f1), P(um, f1 + tip), P(ua, f1)]
            fill(pts, cols[i % len(cols)], n=5)

    fill([(*P(0, 0), 1)] + [P(k / 8, 0) for k in range(1, 8)] + [(*P(1, 0), 1), (*P(1, 0.9), 1)]
         + [P(k / 8, 0.9) for k in range(7, 0, -1)] + [(*P(0, 0.9), 1)], LAPIS, n=1)
    row(0.50, 1.0, 8, (BLUE, BLUE), 0.14)             # 긴 깃 (파랑, 끝 둥글게)
    row(0.27, 0.54, 9, (GREEN, RED), 0.12)            # 둘째 줄 (초록 · 빨강 번갈아)
    row(0.0, 0.30, 12, (GOLD,), 0.10)                 # 어깨 비늘 (금)
    line([P(k / 10, 0.0) for k in range(11)], 0.06, RED, n=3)


def arm_r_sunbeam():
    reset()
    # 빛 기둥 (옅은 금빛 쐐기) + 빛살 (해에서 땅으로, 끝은 손 · 가운데는 앙크)
    top = 1.30
    fill([(-0.22, top, 1), (0.22, top, 1), (0.78, 0.10, 1), (-0.78, 0.10, 1)], '#efcf78', n=1, w=0.012)
    N = 7
    for i in range(N):
        t = i / (N - 1)
        ex = -0.70 + 1.40 * t
        ez = 0.14
        sx = (t - 0.5) * 0.34
        if i == N // 2:
            line([(sx, top), (ex, 0.52)], [0.07, 0.08], '#cf6a2a', n=1, ow=0.012)
            ankh((0.0, 0.10), 0.44, BLUE)
            continue
        # 빛살: 위는 굵고 땅에 닿으며 뾰족 (손 대신)
        line([(sx, top), (sx + (ex - sx) * 0.8, top + (ez - top) * 0.8), (ex, ez)], [0.08, 0.07, 0.012], '#cf6a2a',
             n=4, ow=0.012)
    # 아래 양옆 상형문자
    for k, x in enumerate((-1.24, -1.03, 1.03, 1.24)):
        glyphs(x, 0.72, 0.10, 0.20, seed=k + 1)
    # 날개 둘
    _wing()
    with xf(mirror=True):
        _wing()
    # 우라에우스 (코브라 둘, 원반 아래 양옆)
    for mir in (False, True):
        with xf(0.0, 0.10, 1.0, 0, mirror=mir):
            line([(0.10, 1.24), (0.24, 1.12), (0.36, 1.04), (0.44, 1.10)], [0.06, 0.08, 0.09, 0.09], GOLD, n=6)
            fill([(0.34, 1.02), (0.47, 1.04), (0.52, 1.18), (0.50, 1.34), (0.44, 1.42), (0.37, 1.36), (0.34, 1.20)],
                 GOLD, n=6)
            fill([(0.39, 1.08), (0.46, 1.10), (0.47, 1.26), (0.43, 1.32), (0.39, 1.24)], RED, n=4, w=0.01)
            fill([(0.39, 1.36), (0.48, 1.43), (0.57, 1.42, 1), (0.58, 1.38, 1), (0.45, 1.33)], GOLD, n=4)
            disc((0.48, 1.51), 0.06, RED, w=0.012)
    # 해 원반: 금 테 + 붉은 원반
    disc((0.0, 1.64), 0.36, GOLD, w=0.022)
    disc((0.0, 1.64), 0.28, RED, w=0.016)


# ===================================================================== 불딱정벌레 떼 (스카라베)
def _scarab(big=True):
    """위에서 본 스카라베 (머리 위 +Z), 앞발로 붉은 해를 굴려 올림. 원점 = 가슴 가운데."""
    for m in (False, True):
        with xf(mirror=m):
            # 다리: 뒷다리 · 가운뎃다리 · 앞다리 (검정 마디 + 톱니)
            line([(0.20, -0.22), (0.36, -0.38), (0.40, -0.58), (0.46, -0.66, 1)], [0.12, 0.10, 0.07, 0.05], BLACK, n=4)
            line([(0.26, 0.00), (0.48, 0.04), (0.56, -0.14), (0.62, -0.22, 1)], [0.12, 0.10, 0.07, 0.05], BLACK, n=4)
            line([(0.16, 0.28), (0.36, 0.42), (0.32, 0.62), (0.22, 0.72, 1)], [0.12, 0.10, 0.07, 0.05], BLACK, n=4)
            for (x, z, tx, tz) in ((0.40, -0.48, 0.48, -0.46), (0.54, -0.08, 0.62, -0.04), (0.36, 0.52, 0.44, 0.56)):
                poly([(x, z + 0.03), (tx, tz), (x, z - 0.03)], BLACK, ol=None)
    # 딱지날개 (청색, 금 줄)
    for m in (False, True):
        with xf(mirror=m):
            fill([(0.0, 0.10, 1), (0.30, 0.10), (0.37, -0.12), (0.31, -0.38), (0.15, -0.54), (0.0, -0.58, 1)],
                 BLUE, n=6, w=0.02)
            for k in range(3):
                z = -0.05 - k * 0.14
                line([(0.05, z), (0.18, z - 0.01), (0.30 - k * 0.03, z - 0.03)], 0.025, GOLD, n=3, ol=None)
    line([(0.0, 0.10), (0.0, -0.57)], 0.03, BLACK, n=1, ol=None)
    # 앞가슴 (청금석 반달 + 금 테)
    fill([(-0.33, 0.10, 1), (-0.30, 0.26), (-0.17, 0.36), (0.0, 0.39), (0.17, 0.36), (0.30, 0.26), (0.33, 0.10, 1)],
         LAPIS, n=6, w=0.02)
    line([(-0.30, 0.12), (-0.24, 0.27), (0.0, 0.34), (0.24, 0.27), (0.30, 0.12)], 0.03, GOLD, n=4, ol=None)
    # 머리: 톱니 부채
    pts = []
    for i in range(13):
        a = math.radians(200 - i * (220 / 12))
        r = 0.20 if i % 2 == 0 else 0.15
        pts.append((math.cos(a) * r * 1.05, 0.38 + math.sin(a) * r * 0.85 + 0.02, 1))
    fill([(-0.17, 0.36, 1)] + pts[1:-1] + [(0.17, 0.36, 1)], GREEN, n=1, w=0.018)
    # 붉은 해 (앞발 사이)
    disc((0.0, 0.84), 0.25, GOLD, w=0.02)
    disc((0.0, 0.84), 0.19, RED, w=0.015)


def arm_sw_beetles():
    reset()
    for k, x in enumerate((-0.86, -0.64, 0.64, 0.86)):
        glyphs(x, 1.84, 0.98, 0.21, seed=k + 11)
    with xf(-0.82, 0.16, 0.56, 22):
        _scarab()
    with xf(0.82, 0.16, 0.56, -22):
        _scarab()
    with xf(0.0, 0.76, 1.0, 0):
        _scarab()


# ===================================================================== 말 떼 (전차)
HORSE = [(-0.30, 1.02), (0.20, 0.97), (0.62, 1.08), (0.80, 1.34), (0.94, 1.56), (1.06, 1.68),
         (1.16, 1.66), (1.34, 1.46), (1.50, 1.28), (1.53, 1.22, 1), (1.47, 1.17, 1), (1.30, 1.22),
         (1.14, 1.30), (1.04, 1.16), (0.98, 0.92), (0.88, 0.74), (0.50, 0.64), (0.0, 0.64), (-0.28, 0.70),
         (-0.42, 0.88)]


def _horse(col, near=True):
    W4 = [0.20, 0.12, 0.09, 0.07]
    farlegs = (([(0.80, 0.80), (1.02, 0.58), (1.12, 0.42), (1.22, 0.38)], W4),
               ([(-0.20, 0.78), (-0.40, 0.54), (-0.58, 0.40), (-0.72, 0.36)], [0.26, 0.12, 0.09, 0.07]))
    nearlegs = (([(0.86, 0.82), (1.12, 0.68), (1.32, 0.60), (1.44, 0.58)], W4),
                ([(-0.30, 0.82), (-0.50, 0.62), (-0.74, 0.50), (-0.88, 0.46)], [0.28, 0.13, 0.09, 0.07]))
    for pts, w in farlegs:
        line(pts, w, col, n=4)
        disc(pts[-1], 0.045, BLACK, n=8, w=0.01)
    # 꼬리
    line([(-0.36, 0.98), (-0.58, 0.96), (-0.74, 0.80), (-0.80, 0.62)], [0.06, 0.11, 0.09, 0.02], BLACK, n=5)
    fill(HORSE, col, n=8, w=0.02)
    for pts, w in nearlegs:
        line(pts, w, col, n=4)
        disc(pts[-1], 0.045, BLACK, n=8, w=0.01)
    # 귀 · 갈기 (짧게 깎은 검은 갈기)
    poly([(1.06, 1.64), (1.06, 1.78), (1.13, 1.66)], col)
    line([(0.66, 1.12), (0.82, 1.38), (0.96, 1.58), (1.06, 1.68)], [0.05, 0.08, 0.07, 0.04], BLACK, n=5, ol=None)
    eye((1.20, 1.50), 0.11, tilt=-0.75)
    if not near:
        return
    # 머리 장식: 금 받침 위 곧게 선 깃털 술 (빨강 · 파랑 · 빨강 부채)
    for k, (dx, ang, c) in enumerate(((-0.05, 16, RED), (0.05, -16, RED), (0.0, 0, BLUE))):
        a = math.radians(90 + ang)
        bx, bz = 1.08 + dx * 0.3, 1.74
        tx, tz = bx + math.cos(a) * 0.30, bz + math.sin(a) * 0.30
        line([(bx, bz), ((bx + tx) / 2, (bz + tz) / 2), (tx, tz)], [0.05, 0.10, 0.03], c, n=4, ow=0.012)
    fill([(1.02, 1.66, 1), (1.14, 1.66, 1), (1.12, 1.76, 1), (1.04, 1.76, 1)], GOLD, n=1, w=0.012)
    # 굴레 (금)
    line([(1.12, 1.66), (1.30, 1.30)], 0.035, GOLD, n=1, ow=0.008)
    line([(1.06, 1.44), (1.44, 1.30)], 0.035, GOLD, n=1, ow=0.008)
    # 등 깔개 (마름모 무늬 천) + 가슴띠
    fill([(0.66, 1.06), (0.20, 0.95), (-0.24, 0.99), (-0.30, 0.82, 1), (0.10, 0.76), (0.54, 0.80, 1)],
         YEL, n=6, w=0.018)
    for i in range(5):
        cx = -0.16 + i * 0.17
        cz = 0.89 + 0.01 * i
        poly([(cx - 0.07, cz), (cx, cz + 0.07), (cx + 0.07, cz), (cx, cz - 0.07)], BLUE if i % 2 else RED, w=0.01)
    line([(-0.24, 0.98), (0.20, 0.94), (0.66, 1.05)], 0.04, RED, n=4, ol=None)
    line([(0.96, 1.02), (0.88, 0.84), (0.70, 0.78)], 0.07, RED, n=4, ow=0.01)
    for t in (0.0, 0.5, 1.0):
        x = 0.95 - 0.20 * t; z = 0.98 - 0.18 * t
        disc((x, z), 0.03, GOLD, n=8, w=0.008)


def arm_c_horses():
    reset()
    for k, x in enumerate((0.0, 0.22, 0.44)):
        glyphs(x, 2.62, 1.48 + 0.05 * k, 0.21, seed=k + 21)
    # 먼 말 (어두운 갈색, 뒤 · 조금 앞 위)
    with xf(0.16, 0.08):
        _horse('#5a2c1a', near=False)
    # 채 (전차 바닥 -> 멍에)
    line([(-0.62, 0.54), (0.0, 0.70), (0.50, 0.98), (0.66, 1.12)], 0.05, BROWN, n=6)
    _horse('#b0502e', near=True)
    with xf(-0.98 * (1 - 1.22), 1.10 * (1 - 1.22), 1.22):   # 왕은 크게 (위계 비례)
        _rider()
    # 전차: 바퀴 (여섯 살) · 몸통 (D 꼴 판) · 화살통
    W0, R0 = (-1.02, 0.40), 0.40
    disc(W0, R0, GOLD, w=0.02)
    disc(W0, R0 - 0.07, '#e9dcbb', w=0.014)
    for k in range(6):
        a = math.radians(k * 60 + 15)
        line([W0, (W0[0] + math.cos(a) * (R0 - 0.06), W0[1] + math.sin(a) * (R0 - 0.06))], 0.045, RED, n=1,
             ow=0.01)
    disc(W0, 0.08, GOLD, n=12, w=0.012)
    fill([(-1.34, 0.50, 1), (-0.62, 0.50, 1), (-0.58, 0.78), (-0.66, 1.04), (-0.84, 1.14), (-1.06, 1.04),
          (-1.30, 0.80)], GOLD, n=6, w=0.02)
    fill([(-1.22, 0.58, 1), (-0.72, 0.58, 1), (-0.70, 0.80), (-0.78, 0.98), (-0.90, 1.02), (-1.04, 0.94),
          (-1.20, 0.76)], GREEN, n=6, w=0.014)
    disc((-0.94, 0.80), 0.10, RED, n=16, w=0.012)
    disc((-0.94, 0.80), 0.05, GOLD, n=12, w=0.008)
    # 화살통 (비스듬히, 깃 빼꼼)
    for k in range(3):
        line([(-0.50 + k * 0.035, 1.22 + k * 0.01), (-0.46 + k * 0.035, 1.34 + k * 0.01)], 0.035,
             (WHITE, RED, WHITE)[k], n=1, ow=0.008)
    fill([(-0.70, 0.62, 1), (-0.60, 0.58, 1), (-0.36, 1.18, 1), (-0.50, 1.24, 1)], RED, n=1, w=0.016)
    for t in (0.25, 0.55, 0.85):
        a = (-0.65 + 0.26 * t, 0.60 + 0.62 * t)
        line([(a[0] - 0.06, a[1] + 0.02), (a[0] + 0.07, a[1] - 0.02)], 0.035, GOLD, n=1, ol=None)
    # 고삐 (입에서 전차로)
    line([(1.40, 1.26), (0.80, 1.22), (0.10, 1.26), (-0.38, 1.44)], 0.022, BLACK, n=6, ol=None)


def _rider():
    """전차 위 파라오 (옆얼굴 · 앞가슴 어깨 · 파란 전쟁관 · 넓은 목걸이), 고삐 쥐고 채찍 듦."""
    SK = '#8c3d20'
    # 뒤 팔 (채찍 든 팔: 뒤로 쳐들고, 채찍은 머리 위로 휘어 앞으로)
    line([(-1.24, 2.10), (-1.10, 2.44), (-0.84, 2.58), (-0.60, 2.54)], [0.03, 0.025, 0.02, 0.015], BLACK, n=5,
         ol=None)
    line([(-1.16, 1.74), (-1.34, 1.86), (-1.26, 2.06)], [0.10, 0.08, 0.07], SK, n=4)
    disc((-1.25, 2.08), 0.05, SK, n=8, w=0.012)
    # 몸통 (어깨 넓게, 허리 가늘게)
    fill([(-1.22, 1.72), (-1.08, 1.80, 1), (-0.84, 1.80, 1), (-0.74, 1.70), (-0.86, 1.46), (-0.90, 1.24, 1),
          (-1.08, 1.24, 1), (-1.10, 1.46)], SK, n=5, w=0.018)
    # 흰 치마 (주름 앞자락)
    fill([(-1.14, 1.30, 1), (-0.86, 1.30, 1), (-0.74, 1.04, 1), (-1.16, 1.04, 1)], WHITE, n=1, w=0.016)
    line([(-0.98, 1.28), (-0.84, 1.06)], 0.02, '#c9b98f', n=1, ol=None)
    line([(-1.14, 1.30), (-0.86, 1.30)], 0.05, RED, n=1, ow=0.01)
    # 넓은 목걸이 (금 · 파랑 · 빨강 반달 줄)
    for k, c in enumerate((GOLD, BLUE, RED, GOLD)):
        r = 0.20 - k * 0.04
        if r <= 0.03:
            break
        fill([(-0.98 - r, 1.80, 1)] + [(-0.98 + math.cos(math.radians(180 + a)) * r,
                                         1.80 + math.sin(math.radians(180 + a)) * r * 0.9) for a in range(20, 180, 20)]
             + [(-0.98 + r, 1.80, 1)], c, n=1, w=0.01)
    # 머리 (옆얼굴, 오른쪽 봄)
    fill([(-1.02, 1.82), (-0.94, 1.84), (-0.88, 1.92), (-0.86, 2.00), (-0.82, 2.02, 1), (-0.84, 2.06),
          (-0.88, 2.10), (-0.92, 2.16), (-1.04, 2.14), (-1.06, 1.94)], SK, n=4, w=0.016)
    eye((-0.92, 2.08), 0.07, tilt=0.0)
    # 파란 전쟁관 (뒤로 부푼 투구 + 금 우라에우스)
    fill([(-0.86, 2.12, 1), (-0.90, 2.30), (-1.02, 2.40), (-1.16, 2.34), (-1.18, 2.18), (-1.10, 2.06, 1),
          (-1.04, 2.12, 1)], BLUE, n=5, w=0.018)
    for (x, z) in ((-1.06, 2.28), (-0.98, 2.22), (-1.12, 2.20), (-0.96, 2.32)):
        disc((x, z), 0.016, GOLD, n=6, ol=None)
    line([(-0.88, 2.16), (-0.84, 2.20), (-0.85, 2.25)], 0.03, GOLD, n=3, ow=0.008)
    # 앞 팔 (고삐 쥠)
    line([(-0.82, 1.74), (-0.64, 1.56), (-0.48, 1.40)], [0.10, 0.08, 0.07], SK, n=4)
    disc((-0.48, 1.38), 0.05, SK, n=8, w=0.012)


WEAPONS = {
    'arm_r_sunbeam': (arm_r_sunbeam, (0, 0), NAVY),
    'arm_sw_beetles': (arm_sw_beetles, (0, 0), NAVY),
    'arm_c_horses': (arm_c_horses, (0, 0), NAVY),
}
