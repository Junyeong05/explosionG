"""c11 codex 샘플: 아즈텍 · 믹스텍 코덱스 식으로 새로 그린 무기 셋 (갈래가 서로 다름).

- arm_dragon    (돌격) : 깃털 뱀 케찰코아틀 — 옥빛 몸 · 황토 배 · 깃털 볏 · 말린 주둥이 · 방울 꼬리
- arm_r_sunbeam (공중) : 해 토나티우 — 빛살 원반 · 옥 구슬 고리 · 내려 꽂히는 빛기둥 · 불꽃 두루마리
- arm_th_spoons (투척) : 부싯돌 칼 테크파틀 — 빨강/흰 반쪽 날 · 기호 눈 · 이빨 · 청록 손잡이 · 깃털

좌표: X = 오른쪽, Z = 위. 모든 것은 XZ 평면의 납작한 면, 카메라는 정옆. 뒤에 그린 면이 앞 (카메라 쪽).
면마다 같은 굵기의 검은 선을 따로 두른다 (shape). 점 (x, z, 1) 은 꺾인 점.
"""
import math
import bmesh
from rig import _link, NAVY
from style_codex import col, C

LW = 0.03          # 코덱스 선 굵기 (그림마다 set_lw 로)
_D = [0]


def set_lw(w):
    global LW
    LW = w
    _D[0] = 0


def nd():
    _D[0] += 1
    return -0.002 * _D[0]


# ------------------------------------------------------------------ 곡선
def curve(pts, n=10, closed=False):
    """Catmull-Rom (Hermite). 점 (x, z[, 1=꺾임]). 반환 [(x, z, u)]."""
    P = [(p[0], p[1]) for p in pts]
    cor = [len(p) > 2 and p[2] for p in pts]
    m = len(P)
    if n <= 1:
        out = [(P[i][0], P[i][1], float(i)) for i in range(m)]
        return out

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


def _dedup(c, closed):
    out = []
    for p in c:
        if out and abs(out[-1][0] - p[0]) + abs(out[-1][1] - p[1]) < 1e-5:
            continue
        out.append(p)
    if closed and len(out) > 2 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 1e-5:
        out.pop()
    return out


def _fill(c, mat, y):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, z, *_ in c]
    try:
        bm.faces.new(vs)
    except ValueError:
        bm.free(); return None
    return _link(bm, 'f', mat, outline=False)


def _wid(w, u):
    if isinstance(w, (int, float)):
        return w
    i = min(int(u), len(w) - 2)
    t = u - i
    return w[i] * (1 - t) + w[i + 1] * t


def _band(c, w, mat, y, closed):
    """선 (마이터 이음). c = [(x, z, u)]."""
    k = len(c)
    if k < 2:
        return
    bm = bmesh.new()
    L, R = [], []
    for i in range(k):
        if closed:
            a, p, b = c[(i - 1) % k], c[i], c[(i + 1) % k]
        else:
            a, p, b = c[max(i - 1, 0)], c[i], c[min(i + 1, k - 1)]
        n1 = n2 = None
        if a is not p:
            dx, dz = p[0] - a[0], p[1] - a[1]; d = math.hypot(dx, dz) or 1
            n1 = (-dz / d, dx / d)
        if b is not p:
            dx, dz = b[0] - p[0], b[1] - p[1]; d = math.hypot(dx, dz) or 1
            n2 = (-dz / d, dx / d)
        n1 = n1 or n2; n2 = n2 or n1
        nx, nz = n1[0] + n2[0], n1[1] + n2[1]
        d = math.hypot(nx, nz)
        if d < 1e-6:
            nx, nz = n1; s = 1.0
        else:
            nx, nz = nx / d, nz / d
            cs = nx * n1[0] + nz * n1[1]
            s = min(1.0 / max(cs, 1e-3), 2.2)
        hw = _wid(w, p[2] if len(p) > 2 else 0) / 2 * s
        L.append(bm.verts.new((p[0] + nx * hw, y, p[1] + nz * hw)))
        R.append(bm.verts.new((p[0] - nx * hw, y, p[1] - nz * hw)))
    rng = range(k) if closed else range(k - 1)
    for i in rng:
        j = (i + 1) % k
        try:
            bm.faces.new((L[i], L[j], R[j], R[i]))
        except ValueError:
            pass
    _link(bm, 'ln', col('black'), outline=False)


def _circ(c, r, n=24, sq=1.0, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, z = math.cos(a) * r * sq, math.sin(a) * r
        out.append((c[0] + x * ca - z * sa, c[1] + x * sa + z * ca, 1))
    return out


# ------------------------------------------------------------------ 그리기
def shape(pts, k, n=8, w=None, line=True):
    """색 면 + 그 둘레 검은 선. k = 안료 키."""
    c = _dedup(curve(pts, n, closed=True), True)
    _fill(c, col(k), nd())
    if line:
        _band(c, w or LW, None, nd(), True)


def line(pts, w=None, n=8, closed=False):
    c = _dedup(curve(pts, n, closed=closed), closed)
    y = nd()
    _band(c, w or LW, None, y, closed)
    if not closed:   # 둥근 끝
        for p in (c[0], c[-1]):
            _fill(_circ(p, (w or LW) / 2, 10), col('black'), y)


def dot(c, r, k, line_=True, sq=1.0, w=None):
    shape(_circ(c, r, 24, sq), k, n=1, w=w, line=line_)


def blob(c, r, k='black'):
    _fill(_circ(c, r, 16), col(k), nd())


def xf(pts, o=(0, 0), s=1.0, rot=0.0, mx=1):
    """점 목록 옮기기: 좌우 뒤집기 mx · 크기 s · 돌리기 rot(°) · 옮기기 o."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    out = []
    for p in pts:
        x, z = p[0] * s * mx, p[1] * s
        q = (o[0] + x * ca - z * sa, o[1] + x * sa + z * ca)
        out.append(q + tuple(p[2:]))
    return out


def tube(cl, widths, n=8, off=0.0):
    """가운데 선 cl + 굵기 -> 닫힌 윤곽 (왼쪽 변 + 오른쪽 변 거꾸로). off: 가운데를 옆으로 밂 (굵기 비율)."""
    c = curve(cl, n)
    Ls, Rs = [], []
    k = len(c)
    for i in range(k):
        a, b = c[max(i - 1, 0)], c[min(i + 1, k - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dz) or 1
        nx, nz = -dz / d, dx / d
        hw = _wid(widths, c[i][2]) / 2
        cx, cz = c[i][0] + nx * hw * off * 2, c[i][1] + nz * hw * off * 2
        Ls.append((cx + nx * hw, cz + nz * hw))
        Rs.append((cx - nx * hw, cz - nz * hw))
    return [(x, z, 1) for x, z in Ls] + [(x, z, 1) for x, z in Rs[::-1]], c


def frame_at(c, t):
    """곡선 c 위 t (0..1) 의 점 · 접선 · 법선."""
    k = len(c)
    f = t * (k - 1)
    i = min(int(f), k - 2)
    s = f - i
    p = (c[i][0] * (1 - s) + c[i + 1][0] * s, c[i][1] * (1 - s) + c[i + 1][1] * s)
    dx, dz = c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]; d = math.hypot(dx, dz) or 1
    return p, (dx / d, dz / d), (-dz / d, dx / d), c[i][2] * (1 - s) + c[i + 1][2] * s


# ------------------------------------------------------------------ 공통 무늬
def feather(base, tip, wd, k='jade', tipk='maya', rachis=True):
    """깃털 하나: base -> tip, 너비 wd. 끝은 다른 안료 (tipk) 로."""
    bx, bz = base; tx, tz = tip
    dx, dz = tx - bx, tz - bz; L = math.hypot(dx, dz) or 1
    ux, uz = dx / L, dz / L; nx, nz = -uz, ux

    def P(a, b):
        return (bx + ux * a * L + nx * b * wd, bz + uz * a * L + nz * b * wd)
    body = [(*P(0, -0.35), 1), P(0.35, -0.55), P(0.75, -0.42), (*P(1.0, 0), 1), P(0.75, 0.42), P(0.35, 0.55),
            (*P(0, 0.35), 1)]
    shape(body, k, n=6)
    if tipk:
        shape([(*P(0.62, -0.47), 1), P(0.80, -0.38), (*P(1.0, 0), 1), P(0.80, 0.38), (*P(0.62, 0.47), 1)], tipk, n=6)
    if rachis:
        line([P(0.05, 0), P(0.6, 0)], LW * 0.7, n=1)


def flame(o, h, mx=1, k='red', inner='ochre'):
    """불꽃 두루마리 (위로 솟아 끝이 바깥으로 말림)."""
    L = [(-0.42, 0, 1), (-0.50, 0.30), (-0.36, 0.66), (-0.08, 0.92), (0.26, 1.02), (0.54, 0.92), (0.62, 0.70),
         (0.48, 0.54), (0.30, 0.58), (0.26, 0.70, 1), (0.14, 0.62), (0.08, 0.42), (0.22, 0.20), (0.42, 0, 1)]
    shape(xf(L, o, h, mx=mx), k, n=6)
    I = [(-0.22, 0, 1), (-0.26, 0.24), (-0.14, 0.50), (0.04, 0.64), (0.00, 0.40), (0.10, 0.18), (0.22, 0, 1)]
    shape(xf(I, o, h, mx=mx), inner, n=6)


def eye(c, r, look=(0.0, 0.35)):
    """코덱스 눈: 양끝이 뾰족한 흰 아몬드에 검은 눈동자가 위 눈꺼풀에 매달림."""
    A = [(-1.35, -0.05, 1), (-0.55, 0.70), (0.45, 0.72), (1.35, 0.05, 1), (0.45, -0.62), (-0.55, -0.60)]
    shape(xf(A, c, r), 'white', n=6)
    blob((c[0] + look[0] * r, c[1] + look[1] * r), r * 0.46)


# ===================================================================== 깃털 뱀
def arm_dragon():
    set_lw(0.036)
    # 몸 가운데 선: 머리 (오른쪽 위) -> 한 번 굽이쳐 왼쪽 -> 꼬리가 아래로 말림
    CL = [(0.70, 0.55), (0.40, 0.20), (0.00, 0.02), (-0.40, 0.15), (-0.70, 0.45), (-0.98, 0.48), (-1.16, 0.22),
          (-1.12, -0.08)]
    WD = [0.48, 0.50, 0.48, 0.44, 0.38, 0.31, 0.23, 0.16]
    out, c = tube(CL, WD, n=10)
    # --- 등 깃털 (꼬리 -> 머리, 머리 쪽이 위) — 몸 바깥 (왼쪽 법선 쪽)
    nF = 8
    for i in range(nF, 0, -1):
        t = 0.04 + 0.86 * i / nF
        p, tg, nm, u = frame_at(c, t)
        hw = _wid(WD, u) / 2
        base = (p[0] + nm[0] * hw * 0.55, p[1] + nm[1] * hw * 0.55)
        L = 0.40 + 0.22 * hw / 0.24
        tip = (base[0] + (tg[0] * 0.70 + nm[0] * 0.72) * L, base[1] + (tg[1] * 0.70 + nm[1] * 0.72) * L)
        feather(base, tip, 0.24, k='jade' if i % 2 else 'turq', tipk='maya' if i % 2 else 'red')
    # --- 꼬리 방울 + 꼬리 깃털 다발
    tp = c[-1]
    for a, ln, k, tk in ((-150, 0.56, 'jade', 'maya'), (-118, 0.66, 'turq', 'red'), (-88, 0.54, 'jade', 'ochre')):
        ar = math.radians(a)
        feather((tp[0] + 0.02, tp[1] - 0.22), (tp[0] + math.cos(ar) * ln, tp[1] - 0.22 + math.sin(ar) * ln), 0.24,
                k=k, tipk=tk)
    for j in range(3):
        z = tp[1] - 0.02 - j * 0.09
        shape([(tp[0] - 0.10, z + 0.045, 1), (tp[0] + 0.10, z + 0.045, 1), (tp[0] + 0.08, z - 0.05, 1),
               (tp[0] - 0.08, z - 0.05, 1)], 'ochre', n=1)
    # --- 몸 (옥빛) + 배 띠 (황토, 오른쪽 법선 쪽) + 배 마디 줄
    shape(out, 'jade', n=1)
    bel, cb = tube(CL, [w * 0.40 for w in WD], n=10, off=-0.66)
    shape(bel, 'ochre', n=1)
    for i in range(1, 19):
        t = i / 19
        p, tg, nm, u = frame_at(cb, t)
        hw = _wid(WD, u) * 0.20
        line([(p[0] + nm[0] * hw, p[1] + nm[1] * hw), (p[0] - nm[0] * hw, p[1] - nm[1] * hw)], LW * 0.8, n=1)
    # 등 쪽 마름모 무늬 (빨강/청록 · 검은 점)
    for i in range(1, 8):
        t = 0.03 + i / 8.6
        p, tg, nm, u = frame_at(c, t)
        hw = _wid(WD, u) / 2
        q = (p[0] + nm[0] * hw * 0.25, p[1] + nm[1] * hw * 0.25)
        s = hw * 0.44
        dm = [(q[0] + tg[0] * s, q[1] + tg[1] * s, 1), (q[0] + nm[0] * s * 0.7, q[1] + nm[1] * s * 0.7, 1),
              (q[0] - tg[0] * s, q[1] - tg[1] * s, 1), (q[0] - nm[0] * s * 0.7, q[1] - nm[1] * s * 0.7, 1)]
        shape(dm, 'red' if i % 2 else 'turq', n=1, w=LW * 0.8)
        blob(q, s * 0.2)
    # --- 머리 (오른쪽을 봄, 입을 벌림) — 각진 턱
    # 볏 깃털 (뒤로 솟음) — 머리보다 먼저
    for a, ln, k, tk in ((150, 0.80, 'turq', 'maya'), (128, 0.98, 'jade', 'red'), (106, 0.92, 'turq', 'ochre'),
                         (86, 0.70, 'jade', 'maya')):
        ar = math.radians(a)
        b = (0.84, 0.94)
        feather(b, (b[0] + math.cos(ar) * ln, b[1] + math.sin(ar) * ln), 0.27, k=k, tipk=tk)
    # 아래턱
    shape([(0.60, 0.44, 1), (0.92, 0.36, 1), (1.20, 0.22, 1), (1.34, 0.22, 1), (1.30, 0.08, 1), (0.98, 0.08, 1),
           (0.62, 0.22, 1)], 'jade', n=1)
    # 입 안 (빨강) + 갈라진 혀
    shape([(0.78, 0.48, 1), (1.30, 0.48, 1), (1.30, 0.24, 1), (0.84, 0.36, 1)], 'red', n=1)
    shape([(0.96, 0.38, 1), (1.30, 0.36), (1.56, 0.30, 1), (1.70, 0.40, 1), (1.62, 0.28, 1), (1.74, 0.17, 1),
           (1.54, 0.21, 1), (1.30, 0.29), (0.96, 0.32, 1)], 'red', n=4)
    # 아래 이빨 · 송곳니
    for x in (0.98, 1.10):
        shape([(x - 0.05, 0.30 - (x - 0.9) * 0.4, 1), (x + 0.05, 0.27 - (x - 0.9) * 0.4, 1),
               (x, 0.40 - (x - 0.9) * 0.4, 1)], 'white', n=1, w=LW * 0.8)
    shape([(1.18, 0.23, 1), (1.29, 0.23, 1), (1.24, 0.42, 1)], 'white', n=1)
    # 위턱 + 말려 올라간 주둥이 (각진 계단)
    UJ = [(0.58, 0.62, 1), (0.60, 0.92, 1), (0.80, 1.04, 1), (1.12, 1.00, 1), (1.30, 0.94, 1), (1.36, 1.10),
          (1.48, 1.22), (1.62, 1.18), (1.66, 1.06), (1.58, 0.98), (1.50, 1.02, 1), (1.48, 0.94, 1), (1.50, 0.80, 1),
          (1.44, 0.50, 1), (0.76, 0.48, 1)]
    shape(UJ, 'jade', n=6)
    dot((1.56, 1.09), 0.045, 'ochre', w=LW * 0.8)
    # 주둥이 띠 (빨강 입술 판)
    shape([(1.14, 0.98, 1), (1.30, 0.93, 1), (1.47, 0.86, 1), (1.42, 0.62, 1), (1.30, 0.80, 1), (1.12, 0.86, 1)],
          'red', n=1, w=LW * 0.9)
    # 위 이빨 · 송곳니
    for x in (0.90, 1.02, 1.14):
        shape([(x - 0.05, 0.49, 1), (x + 0.05, 0.49, 1), (x, 0.38, 1)], 'white', n=1, w=LW * 0.8)
    shape([(1.26, 0.50, 1), (1.42, 0.50, 1), (1.36, 0.14, 1)], 'white', n=1)
    # 눈: 붉은 눈두덩 판 + 흰 눈 (위에 붙은 검은 눈동자) + 굵은 검은 눈썹
    eye((0.96, 0.74), 0.085, look=(0.05, 0.36))
    shape([(0.74, 0.80, 1), (0.82, 0.94), (1.02, 1.00), (1.20, 0.94), (1.24, 0.82), (1.16, 0.76, 1), (1.12, 0.86),
           (0.98, 0.88), (0.84, 0.84), (0.78, 0.76, 1)], 'red', n=6)
    # 뺨: 옥 구슬 귀걸이
    dot((0.66, 0.56), 0.08, 'maya')
    dot((0.66, 0.56), 0.035, 'white', line_=False)


# ===================================================================== 해 · 빛기둥
def arm_r_sunbeam():
    set_lw(0.034)
    O = (0.0, 0.40)
    # 빛살 (뒤): 큰 넷 (황토 + 빨강 속) · 대각선 작은 넷 (청록)
    for i in range(8):
        a = math.radians(90 + 45 * i)
        big = i % 2 == 0
        if i == 4:      # 아래는 빛기둥이 가림
            continue
        r0, r1, hw = (0.56, 1.22, 0.24) if big else (0.56, 1.00, 0.15)
        ca, sa = math.cos(a), math.sin(a)

        def P(r, s):
            return (O[0] + ca * r - sa * s, O[1] + sa * r + ca * s)
        shape([(*P(r0, -hw), 1), (*P(r1, 0), 1), (*P(r0, hw), 1)], 'ochre' if big else 'turq', n=1)
        if big:
            shape([(*P(r0 + 0.06, -hw * 0.45), 1), (*P(r1 - 0.20, 0), 1), (*P(r0 + 0.06, hw * 0.45), 1)], 'red', n=1)
        else:
            dot(P(r1 - 0.02, 0), 0.06, 'maya')
    # 빛기둥: 원반 아래에서 내려 꽂힘 (가운데 빨강 · 양옆 황토 · 옥 구슬)
    top, bot = O[1] - 0.30, -1.36
    shape([(-0.27, top, 1), (0.27, top, 1), (0.36, bot, 1), (-0.36, bot, 1)], 'ochre', n=1)
    shape([(-0.09, top, 1), (0.09, top, 1), (0.12, bot, 1), (-0.12, bot, 1)], 'red', n=1)
    for j in range(5):
        z = top - 0.22 - j * 0.30
        f = (z - top) / (bot - top)
        xo = 0.185 + 0.03 * f
        for s in (-1, 1):
            dot((s * xo, z), 0.045, 'turq', w=LW * 0.8)
    # 원반
    dot(O, 0.62, 'ochre')
    for i in range(12):
        a = 2 * math.pi * (i + 0.5) / 12
        dot((O[0] + math.cos(a) * 0.53, O[1] + math.sin(a) * 0.53), 0.05, 'turq', w=LW * 0.8)
    dot(O, 0.44, 'red')
    # 계단 뇌문 고리 (빨강 위 흰 이빨)
    for i in range(16):
        a = 2 * math.pi * i / 16
        ca, sa = math.cos(a), math.sin(a)

        def P(r, s):
            return (O[0] + ca * r - sa * s, O[1] + sa * r + ca * s)
        shape([(*P(0.44, -0.05), 1), (*P(0.36, -0.05), 1), (*P(0.36, 0.0), 1), (*P(0.40, 0.0), 1),
               (*P(0.40, 0.05), 1), (*P(0.44, 0.05), 1)], 'white', n=1, w=LW * 0.6)
    dot(O, 0.30, 'ochre')
    # 다섯 점 (한가운데 · 네 방향)
    dot(O, 0.09, 'red')
    for i in range(4):
        a = math.radians(45 + 90 * i)
        dot((O[0] + math.cos(a) * 0.18, O[1] + math.sin(a) * 0.18), 0.055, 'turq', w=LW * 0.8)
    # 땅에 닿는 불꽃 두루마리
    flame((-0.40, bot - 0.02), 0.62, mx=-1)
    flame((0.40, bot - 0.02), 0.62, mx=1)
    flame((0.0, bot - 0.02), 0.50, mx=1, k='ochre', inner='red')
    # 땅 띠 (계단 뇌문)
    gz = bot - 0.02
    shape([(-0.92, gz, 1), (0.92, gz, 1), (0.92, gz - 0.20, 1), (-0.92, gz - 0.20, 1)], 'brown', n=1)
    x = -0.86
    while x < 0.80:
        shape([(x, gz - 0.17, 1), (x, gz - 0.05, 1), (x + 0.18, gz - 0.05, 1), (x + 0.18, gz - 0.11, 1),
               (x + 0.08, gz - 0.11, 1), (x + 0.08, gz - 0.17, 1)], 'ochre', n=1, w=LW * 0.6)
        x += 0.24


# ===================================================================== 부싯돌 칼
def arm_th_spoons():
    set_lw(0.034)
    # 날 (테크파틀): 뒤 끝 둥글게 · 앞 끝 뾰족, 위 반쪽 빨강 / 아래 반쪽 흰색
    top = [(-0.12, 0.02), (0.10, 0.28), (0.52, 0.42), (1.00, 0.36), (1.42, 0.18), (1.80, 0.02, 1)]
    bot = [(1.80, 0.02, 1), (1.42, -0.14), (1.00, -0.28), (0.52, -0.34), (0.10, -0.24), (-0.12, 0.02)]
    mid = [(1.80, 0.02, 1), (1.36, 0.08), (0.84, 0.08), (0.30, 0.02), (-0.12, 0.02, 1)]
    shape(top + bot[1:-1], 'white')
    shape([(-0.12, 0.02, 1)] + top[1:] + mid[1:-1], 'red')
    # 뗀 자국 (흰 반쪽의 잔 물결 선)
    for x in (0.26, 0.48, 1.36, 1.54):
        line([(x, -0.04), (x + 0.05, -0.12), (x + 0.02, -0.19)], LW * 0.55, n=4)
    # 얼굴: 기호 눈 (위에 붙은 눈동자) · 검은 눈썹 판 · 이빨 드러낸 입 (아래 날 가장자리)
    eye((0.46, 0.17), 0.10, look=(0.05, 0.36))
    line([(0.28, 0.27), (0.46, 0.33), (0.64, 0.28)], LW * 0.9, n=6)
    shape([(0.70, -0.31, 1), (0.80, -0.06, 1), (1.22, -0.06, 1), (1.30, -0.22, 1)], 'dred', n=1)
    for x in (0.86, 0.99, 1.12):
        shape([(x - 0.06, -0.07, 1), (x + 0.06, -0.07, 1), (x, -0.20, 1)], 'white', n=1, w=LW * 0.75)
    for x in (0.80, 0.93, 1.06, 1.19):
        zb = -0.30 + (x - 0.8) * 0.22
        shape([(x - 0.06, zb, 1), (x + 0.06, zb + 0.01, 1), (x, zb + 0.13, 1)], 'white', n=1, w=LW * 0.75)
    # 손잡이 끝 깃털 (부채꼴)
    for a, ln, k, tk in ((158, 0.52, 'jade', 'maya'), (180, 0.60, 'turq', 'red'), (202, 0.52, 'jade', 'ochre')):
        ar = math.radians(a)
        feather((-0.56, 0.0), (-0.56 + math.cos(ar) * ln, math.sin(ar) * ln), 0.24, k=k, tipk=tk)
    # 손잡이: 청록 감김 + 황토 띠 + 빨강 끝
    shape([(-0.08, 0.17, 1), (-0.58, 0.14, 1), (-0.58, -0.14, 1), (-0.08, -0.17, 1)], 'turq', n=1)
    for x in (-0.20, -0.36):
        shape([(x - 0.04, 0.165, 1), (x + 0.04, 0.165, 1), (x + 0.04, -0.165, 1), (x - 0.04, -0.165, 1)],
              'ochre', n=1, w=LW * 0.75)
    shape([(-0.64, 0.21, 1), (-0.54, 0.21, 1), (-0.54, -0.21, 1), (-0.64, -0.21, 1)], 'red', n=1)


WEAPONS = {
    'arm_dragon': (arm_dragon, (0, 0), NAVY),
    'arm_r_sunbeam': (arm_r_sunbeam, (0, 0), NAVY),
    'arm_th_spoons': (arm_th_spoons, (0, 0), NAVY, 32),
}
