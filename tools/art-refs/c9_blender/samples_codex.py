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
    set_lw(0.044 if BOARD else 0.034)
    # 날 (테크파틀): 뒤 끝 둥글게 · 앞 끝 뾰족, 위 반쪽 빨강 / 아래 반쪽 흰색
    top = [(-0.12, 0.02), (0.10, 0.28), (0.52, 0.42), (1.00, 0.36), (1.42, 0.18), (1.80, 0.02, 1)]
    bot = [(1.80, 0.02, 1), (1.42, -0.14), (1.00, -0.28), (0.52, -0.34), (0.10, -0.24), (-0.12, 0.02)]
    mid = [(1.80, 0.02, 1), (1.36, 0.08), (0.84, 0.08), (0.30, 0.02), (-0.12, 0.02, 1)]
    shape(top + bot[1:-1], 'white')
    shape([(-0.12, 0.02, 1)] + top[1:] + mid[1:-1], 'red')
    # 뗀 자국 (흰 반쪽의 잔 물결 선)
    for x in (() if BOARD else (0.26, 0.48, 1.36, 1.54)):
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


# ===================================================================== 4차 (12-05): 코덱스에 딱 맞는 무기 넷
# 카드 컷 = 사슴 가죽 책 쪽 위 (style_codex_post), 판 컷 (C11_CUT=board) = 대상만 · 선 조금 굵게 · 잔 무늬 덜기
import os

BOARD = os.environ.get('C11_CUT') == 'board'


def sector(O, r0, r1, a0, a1, n=8):
    """고리 조각 (도): 바깥 호 a0 -> a1, 안 호 a1 -> a0."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((O[0] + math.cos(a) * r1, O[1] + math.sin(a) * r1, 1))
    for i in range(n + 1):
        a = math.radians(a1 - (a1 - a0) * i / n)
        out.append((O[0] + math.cos(a) * r0, O[1] + math.sin(a) * r0, 1))
    return out


def polar(O, r, a, s=0.0):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return (O[0] + ca * r - sa * s, O[1] + sa * r + ca * s)


def disc(O, r, k, n=96, w=None, line_=True):
    shape(_circ(O, r, n), k, n=1, w=w, line=line_)


def day_glyph(c, s, kind, rot):
    """날 기호 (작게): 0 점 셋 · 1 부싯돌 · 2 계단 뇌문 · 3 옥 고리 · 4 꽃."""
    T = lambda pts: xf(pts, c, s, rot)
    w = LW * 0.6
    if kind == 0:
        for z in (-0.55, 0.0, 0.55):
            shape(T(_circ((0, z), 0.22, 12)), 'red', n=1, w=w)
    elif kind == 1:
        shape(T([(0, 0.95, 1), (0.42, 0.1), (0, -0.95, 1), (-0.42, 0.1)]), 'white', n=4, w=w)
        shape(T([(0, 0.95, 1), (0.42, 0.1), (0, -0.95, 1), (0.02, 0.0, 1)]), 'red', n=4, w=w)
    elif kind == 2:
        line(T([(-0.6, -0.8), (-0.6, 0.6), (0.6, 0.6), (0.6, -0.3), (0.0, -0.3), (0.0, 0.15)]), w * 1.4, n=1)
    elif kind == 3:
        shape(T(_circ((0, 0), 0.62, 16)), 'turq', n=1, w=w)
        shape(T(_circ((0, 0), 0.26, 10)), 'white', n=1, w=w)
    else:
        for i in range(4):
            shape(T(_circ(polar((0, 0), 0.45, 45 + 90 * i), 0.3, 10)), 'red', n=1, w=w)
        shape(T(_circ((0, 0), 0.28, 10)), 'ochre', n=1, w=w)


# ------------------------------------------------------------------ 해돌 (잭팟)
def arm_jackpot():
    set_lw(0.030 if BOARD else 0.022)
    O = (0.0, 0.0)
    # 1. 바깥 불뱀 고리: 청록 바탕 위 빨강 · 황토 몸 마디
    disc(O, 1.0, 'turq')
    n = 24
    for i in range(n):
        a0 = 90 + 360 * i / n + 2.2
        a1 = a0 + 360 / n - 4.4
        shape(sector(O, 0.885, 0.968, a0, a1, 4), 'red' if i % 2 else 'ochre', n=1, w=LW * 0.75)
        if not BOARD:
            am = (a0 + a1) / 2
            shape([(*polar(O, 0.90, am - 4), 1), (*polar(O, 0.95, am), 1), (*polar(O, 0.90, am + 4), 1)],
                  'ochre' if i % 2 else 'red', n=1, w=LW * 0.5)
    # 2. 옥 구슬 고리
    disc(O, 0.885, 'ochre')
    nb = 14 if BOARD else 20
    for i in range(nb):
        a = 90 + 360 * (i + 0.5) / nb
        dot(polar(O, 0.832, a), 0.042 if BOARD else 0.034, 'turq', w=LW * 0.7)
    # 3. 해 빛살 여덟 (끝이 구슬 고리 · 불뱀 고리로 파고듦)
    for i in range(8):
        a = 90 + 45 * i
        big = i % 2 == 0
        r1, hw = (0.97, 0.15) if big else (0.88, 0.11)
        shape([(*polar(O, 0.55, a, -hw), 1), (*polar(O, r1, a), 1), (*polar(O, 0.55, a, hw), 1)],
              'ochre' if big else 'white', n=1)
        shape([(*polar(O, 0.6, a, -hw * 0.45), 1), (*polar(O, r1 - 0.13, a), 1), (*polar(O, 0.6, a, hw * 0.45), 1)],
              'red' if big else 'turq', n=1, w=LW * 0.8)
    # 4. 날 기호 스무 칸 (흰 고리)
    disc(O, 0.72, 'white')
    nd_ = 10 if BOARD else 20
    for i in range(nd_):
        a = 90 + 360 * i / nd_
        line([polar(O, 0.555, a), polar(O, 0.72, a)], LW * 0.8, n=1)
        am = a + 180 / nd_
        if not BOARD:
            day_glyph(polar(O, 0.638, am), 0.055, i % 5, am - 90)
        else:
            dot(polar(O, 0.638, am), 0.045, ('red', 'turq')[i % 2], w=LW * 0.7)
    # 5. 빨강 고리 + 네 해 칸 (옛 해 넷, 대각선) + 발톱 손 (심장을 쥠)
    disc(O, 0.56, 'red')
    for i in range(4):
        a = 45 + 90 * i
        c = polar(O, 0.385, a)
        sq = [(*polar(c, 0.13, a + 45 + 90 * j), 1) for j in range(4)]
        shape(sq, 'turq', n=1)
        dot(c, 0.065, 'ochre', w=LW * 0.8)
        blob(c, 0.026)
    for s in (-1, 1):
        hand = xf([(0.30, 0.10, 1), (0.47, 0.12), (0.52, 0.0), (0.47, -0.12), (0.30, -0.10, 1)], (0, 0), 1, 0, mx=s)
        shape(hand, 'ochre', n=4)
        for zz in (0.07, -0.01, -0.09):
            shape(xf([(0.50, zz + 0.03, 1), (0.60, zz), (0.53, zz - 0.035, 1)], (0, 0), 1, 0, mx=s), 'black', n=3,
                  line=False)
        dot((s * 0.47, 0.0), 0.05, 'dred', w=LW * 0.7)
    # 6. 토나티우 얼굴: 부싯돌 혀 · 옥 귀걸이 · 황토 얼굴 · 청록 머리띠 · 기호 눈
    for s in (-1, 1):
        dot((s * 0.31, 0.02), 0.085, 'turq')
        dot((s * 0.31, 0.02), 0.035, 'white', w=LW * 0.7)
    disc(O, 0.29, 'skin', n=64)
    shape(sector(O, 0.20, 0.295, 22, 158, 10), 'turq', n=1, w=LW * 0.9)
    for a in (50, 90, 130):
        dot(polar(O, 0.248, a), 0.03, 'ochre', w=LW * 0.6)
    for s in (-1, 1):
        eye((s * 0.105, 0.045), 0.062, look=(0.0, 0.32))
        shape(xf([(0.03, 0.105, 1), (0.19, 0.15, 1), (0.18, 0.115, 1), (0.04, 0.085, 1)], (0, 0), 1, 0, mx=s),
              'black', n=1, line=False)                      # 치켜 올라간 눈썹
    line([(0.0, 0.03), (0.04, -0.05), (-0.02, -0.065)], LW * 0.8, n=1)
    shape([(-0.12, -0.095, 1), (0.12, -0.095, 1), (0.09, -0.19, 1), (-0.09, -0.19, 1)], 'dred', n=1, w=LW * 0.8)
    for x in (-0.075, -0.025, 0.025, 0.075):
        shape([(x - 0.022, -0.095, 1), (x + 0.022, -0.095, 1), (x, -0.135, 1)], 'white', n=1, w=LW * 0.5)
    # 부싯돌 칼 혀: 벌린 입에서 아래로 (빨강/흰 반쪽)
    shape([(-0.05, -0.15, 1), (0.05, -0.15, 1), (0.075, -0.32), (0.0, -0.50, 1), (-0.075, -0.32)], 'white', n=4)
    shape([(0.0, -0.15, 1), (0.05, -0.15, 1), (0.075, -0.32), (0.0, -0.50, 1)], 'red', n=4, w=LW * 0.8)
    # 7. 위 날짜 칸 (13 갈대 자리): 일곱 점 = 777
    if not BOARD:
        shape([(-0.17, 0.90, 1), (0.17, 0.90, 1), (0.17, 1.10, 1), (-0.17, 1.10, 1)], 'ochre', n=1)
        shape([(-0.13, 0.93, 1), (0.13, 0.93, 1), (0.13, 1.07, 1), (-0.13, 1.07, 1)], 'red', n=1, w=LW * 0.8)
        for x, z in [(-0.09, 1.035), (-0.03, 1.035), (0.03, 1.035), (0.09, 1.035),
                     (-0.06, 0.965), (0.0, 0.965), (0.06, 0.965)]:
            dot((x, z), 0.021, 'white', w=LW * 0.5)


# ------------------------------------------------------------------ 독수리 (내리꽂기)
def _wing_T(T, P, S, a0, a1, r_cov, bands, prim, prim_len, wd):
    """S 에서 부채꼴 날개: 긴 깃 (prim = [(안료, 끝 안료)]) 먼저, 그 위로 띠 (bands = [(반지름, 안료)]) 를 밖->안."""
    n = len(prim)
    for i, (k, tk) in enumerate(prim):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        b = polar(S, r_cov * 0.85, a)
        L = prim_len * (1.0 - 0.25 * (i / max(n - 1, 1)))
        feather(P(b), P(polar(S, r_cov * 0.85 + L, a)), wd, k=k, tipk=tk, rachis=not BOARD)
    for r, k in bands:
        pts = [(*S, 1)]
        m = 8
        for j in range(m + 1):
            a = a0 - 3 + (a1 - a0 + 6) * j / m
            rr = r * (0.93 if j % 2 else 1.0)       # 깃 끝처럼 물결
            pts.append(polar(S, rr, a) + (1,))
        shape(T(pts), k, n=1)


def _leg(T, P, hip, far=False):
    hx, hz = hip
    knee = (hx + 0.24, hz - 0.20)
    ank = (hx + 0.50, hz - 0.34)
    # 깃 바지 (아래로 늘어진 깃 셋)
    for j in range(3):
        b = (hx + 0.04 + j * 0.07, hz)
        feather(P(b), P((b[0] + 0.06, b[1] - 0.30 + j * 0.03)), 0.14, k='dred' if far else 'brown',
                tipk='black' if far else 'ochre', rachis=False)
    leg = 'skin' if far else 'ochre'
    shape(T([(knee[0] - 0.04, knee[1] + 0.03, 1), (knee[0] + 0.05, knee[1] + 0.05, 1),
             (ank[0] + 0.04, ank[1] + 0.03, 1), (ank[0] - 0.03, ank[1] - 0.04, 1)]), leg, n=1)
    # 발가락 셋 앞 + 하나 뒤, 발톱 검정
    for ang, L in ((0, 0.22), (-34, 0.20), (30, 0.18), (196, 0.13)):
        tip = polar(ank, L, ang)
        shape(T([(ank[0], ank[1] + 0.03, 1), (tip[0], tip[1] + 0.025, 1), (tip[0], tip[1] - 0.025, 1),
                 (ank[0], ank[1] - 0.03, 1)]), leg, n=1, w=LW * 0.8)
        ct = polar(tip, 0.13, ang - 75 if ang < 90 else ang + 75)
        shape(T([(*polar(tip, 0.04, ang + 90), 1), polar(tip, 0.09, ang - 25), (*ct, 1),
                 (*polar(tip, 0.035, ang - 90), 1)]), 'black', n=4, line=False)


def arm_eagle():
    set_lw(0.040 if BOARD else 0.030)
    rot = -34.0
    T = lambda pts: xf(pts, (0.0, 0.0), 1.0, rot)
    P = lambda p: T([p])[0][:2]
    nprim = 5 if BOARD else 6
    # 꼬리 (흰 깃 · 검은 끝)
    for i, a in enumerate((150, 165, 180, 195, 210)):
        b = (-0.52, 0.0)
        feather(P(b), P(polar(b, 0.62 - 0.05 * abs(i - 2), a)), 0.20, k='white', tipk='black', rachis=not BOARD)
    # 먼 날개 (뒤, 어둡게)
    _wing_T(T, P, (0.08, 0.34), 74, 122, 0.44, [(0.62, 'dred'), (0.46, 'brown')],
            [('brown', 'black')] * nprim, 0.86, 0.21)
    _leg(T, P, (0.18, -0.16), far=True)
    # 몸 · 배
    body = [(-0.62, 0.04), (-0.30, 0.26), (0.10, 0.34), (0.42, 0.28), (0.60, 0.10), (0.52, -0.12), (0.18, -0.26),
            (-0.20, -0.22), (-0.50, -0.10)]
    shape(T(body), 'brown')
    belly = [(-0.40, -0.12), (-0.05, -0.04), (0.30, 0.0), (0.54, -0.04), (0.50, -0.13), (0.18, -0.25),
             (-0.20, -0.21)]
    shape(T(belly), 'ochre')
    for x in ((-0.05, 0.25) if BOARD else (-0.15, 0.05, 0.25, 0.42)):
        line(T([(x - 0.06, -0.07), (x, -0.15), (x + 0.06, -0.07)]), LW * 0.8, n=1)
    # 가까운 날개 (위로 젖힘: 계단 띠 - 덮깃 갈색 · 빨강 · 청록 · 긴 깃 흰/검)
    S = (0.02, 0.26)
    _wing_T(T, P, S, 104, 168, 0.50, [(0.74, 'turq'), (0.62, 'red'), (0.48, 'brown')],
            [('white', 'black')] * nprim, 1.02, 0.22)
    if not BOARD:
        for a in (100, 118, 136):
            for r in (0.22, 0.36):  # noqa
                dot(P(polar(S, r, a)), 0.028, 'ochre', w=LW * 0.6)
    _leg(T, P, (0.30, -0.16), far=False)
    # 머리: 볏 깃 셋 -> 머리 -> 흰 뺨 -> 부리
    hc = (0.70, 0.22)
    for a, k, tk in ((150, 'turq', 'red'), (128, 'jade', 'maya'), (172, 'red', 'ochre')):
        feather(P(polar(hc, 0.10, a)), P(polar(hc, 0.50, a)), 0.15, k=k, tipk=tk, rachis=False)
    head = [(0.50, 0.08), (0.52, 0.30), (0.66, 0.40), (0.84, 0.38), (0.92, 0.26, 1), (0.88, 0.08), (0.70, 0.0)]
    shape(T(head), 'brown')
    shape(T([(0.62, 0.04), (0.74, 0.16), (0.88, 0.12, 1), (0.84, 0.03), (0.70, -0.02)]), 'white', w=LW * 0.85)
    beak = [(0.84, 0.36, 1), (1.00, 0.33), (1.10, 0.22), (1.12, 0.08), (1.06, 0.00, 1), (1.04, 0.12), (0.96, 0.18),
            (0.86, 0.16, 1)]
    shape(T(beak), 'ochre', n=6)
    shape(T([(0.84, 0.36, 1), (0.92, 0.35), (0.92, 0.17, 1), (0.86, 0.16, 1)]), 'red', n=4, w=LW * 0.8)
    line(T([(0.90, 0.20), (1.00, 0.17), (1.05, 0.08)]), LW * 0.8, n=4)
    eye(P((0.76, 0.27)), 0.052, look=(0.15, 0.32))
    line(T([(0.66, 0.34), (0.76, 0.37), (0.86, 0.33)]), LW * 1.3, n=4)


# ------------------------------------------------------------------ 깃털 뱀 (S 로 감김)
def _qhead(H, Hp, s):
    """arm_dragon 의 머리를 옮겨 그림. H = 점 목록 변환, Hp = 점 하나, s = 배율."""
    for a, ln, k, tk in ((150, 0.80, 'turq', 'maya'), (128, 0.98, 'jade', 'red'), (106, 0.92, 'turq', 'ochre'),
                         (86, 0.70, 'jade', 'maya')):
        ar = math.radians(a)
        b = (0.84, 0.94)
        feather(Hp(b), Hp((b[0] + math.cos(ar) * ln, b[1] + math.sin(ar) * ln)), 0.27 * s, k=k, tipk=tk,
                rachis=not BOARD)
    shape(H([(0.60, 0.44, 1), (0.92, 0.36, 1), (1.20, 0.22, 1), (1.34, 0.22, 1), (1.30, 0.08, 1), (0.98, 0.08, 1),
             (0.62, 0.22, 1)]), 'jade', n=1)
    shape(H([(0.78, 0.48, 1), (1.30, 0.48, 1), (1.30, 0.24, 1), (0.84, 0.36, 1)]), 'red', n=1)
    shape(H([(0.96, 0.38, 1), (1.30, 0.36), (1.56, 0.30, 1), (1.70, 0.40, 1), (1.62, 0.28, 1), (1.74, 0.17, 1),
             (1.54, 0.21, 1), (1.30, 0.29), (0.96, 0.32, 1)]), 'red', n=4)
    for x in (0.98, 1.10):
        shape(H([(x - 0.05, 0.30 - (x - 0.9) * 0.4, 1), (x + 0.05, 0.27 - (x - 0.9) * 0.4, 1),
                 (x, 0.40 - (x - 0.9) * 0.4, 1)]), 'white', n=1, w=LW * 0.8)
    shape(H([(1.18, 0.23, 1), (1.29, 0.23, 1), (1.24, 0.42, 1)]), 'white', n=1)
    UJ = [(0.58, 0.62, 1), (0.60, 0.92, 1), (0.80, 1.04, 1), (1.12, 1.00, 1), (1.30, 0.94, 1), (1.36, 1.10),
          (1.48, 1.22), (1.62, 1.18), (1.66, 1.06), (1.58, 0.98), (1.50, 1.02, 1), (1.48, 0.94, 1), (1.50, 0.80, 1),
          (1.44, 0.50, 1), (0.76, 0.48, 1)]
    shape(H(UJ), 'jade', n=6)
    dot(Hp((1.56, 1.09)), 0.045 * s, 'ochre', w=LW * 0.8)
    shape(H([(1.14, 0.98, 1), (1.30, 0.93, 1), (1.47, 0.86, 1), (1.42, 0.62, 1), (1.30, 0.80, 1), (1.12, 0.86, 1)]),
          'red', n=1, w=LW * 0.9)
    for x in (0.90, 1.02, 1.14):
        shape(H([(x - 0.05, 0.49, 1), (x + 0.05, 0.49, 1), (x, 0.38, 1)]), 'white', n=1, w=LW * 0.8)
    shape(H([(1.26, 0.50, 1), (1.42, 0.50, 1), (1.36, 0.14, 1)]), 'white', n=1)
    eye(Hp((0.96, 0.74)), 0.085 * s, look=(0.05, 0.36))
    shape(H([(0.74, 0.80, 1), (0.82, 0.94), (1.02, 1.00), (1.20, 0.94), (1.24, 0.82), (1.16, 0.76, 1), (1.12, 0.86),
             (0.98, 0.88), (0.84, 0.84), (0.78, 0.76, 1)]), 'red', n=6)
    dot(Hp((0.66, 0.56)), 0.08 * s, 'maya')
    dot(Hp((0.66, 0.56)), 0.035 * s, 'white', line_=False)


def fret(q, tg, nm, s, k):
    """계단 뇌문 칸: 빨강 · 청록 네모 + 안에 검은 계단 갈고리."""
    P = lambda a, b: (q[0] + tg[0] * a * s + nm[0] * b * s, q[1] + tg[1] * a * s + nm[1] * b * s)
    shape([(*P(-1, -0.75), 1), (*P(1, -0.75), 1), (*P(1, 0.75), 1), (*P(-1, 0.75), 1)], k, n=1, w=LW * 0.8)
    if not BOARD:
        line([P(-0.6, -0.75), P(-0.6, 0.35), P(0.55, 0.35), P(0.55, -0.25), P(0.0, -0.25), P(0.0, 0.0)], LW * 0.75,
             n=1)


def arm_sw_snakes():
    set_lw(0.042 if BOARD else 0.034)
    # 가운데 선: 목 (위) -> S 두 번 -> 꼬리 (아래)
    CL = [(0.05, 0.86), (-0.40, 0.84), (-0.74, 0.55), (-0.50, 0.18), (0.20, 0.04), (0.72, -0.22), (0.60, -0.62),
          (0.00, -0.74), (-0.56, -0.86), (-0.66, -1.14), (-0.30, -1.30)]
    WD = [0.40, 0.42, 0.42, 0.40, 0.38, 0.35, 0.31, 0.27, 0.22, 0.17, 0.12]
    out, c = tube(CL, WD, n=10)
    # 등 깃털 (꼬리 -> 목): 몸 한쪽
    nF = 9 if BOARD else 13
    for i in range(nF, 0, -1):
        t = 0.04 + 0.88 * i / (nF + 0.5)
        p, tg, nm, u = frame_at(c, t)
        nm = (-nm[0], -nm[1])
        hw = _wid(WD, u) / 2
        base = (p[0] + nm[0] * hw * 0.5, p[1] + nm[1] * hw * 0.5)
        L = 0.38 + 0.26 * hw / 0.2
        tip = (base[0] + (-tg[0] * 0.55 + nm[0] * 0.8) * L, base[1] + (-tg[1] * 0.55 + nm[1] * 0.8) * L)
        feather(base, tip, 0.22, k='jade' if i % 2 else 'turq', tipk='maya' if i % 2 else 'red', rachis=not BOARD)
    # 꼬리 깃 다발
    tp = c[-1]
    for a, ln, k, tk in ((200, 0.46, 'jade', 'maya'), (232, 0.54, 'turq', 'red'), (262, 0.44, 'jade', 'ochre')):
        ar = math.radians(a)
        feather((tp[0] + 0.02, tp[1]), (tp[0] + math.cos(ar) * ln, tp[1] + math.sin(ar) * ln), 0.22, k=k, tipk=tk,
                rachis=not BOARD)
    shape(out, 'jade', n=1)
    bel, cb = tube(CL, [w * 0.40 for w in WD], n=10, off=0.66)
    shape(bel, 'ochre', n=1)
    nb = 12 if BOARD else 22
    for i in range(1, nb):
        p, tg, nm, u = frame_at(cb, i / nb)
        hw = _wid(WD, u) * 0.20
        line([(p[0] + nm[0] * hw, p[1] + nm[1] * hw), (p[0] - nm[0] * hw, p[1] - nm[1] * hw)], LW * 0.8, n=1)
    # 비늘: 계단 뇌문 칸 (빨강 · 청록 번갈아)
    nfr = 6 if BOARD else 9
    for i in range(nfr):
        t = 0.06 + 0.86 * i / (nfr - 1)
        p, tg, nm, u = frame_at(c, t)
        hw = _wid(WD, u) / 2
        q = (p[0] - nm[0] * hw * 0.22, p[1] - nm[1] * hw * 0.22)
        fret(q, tg, nm, hw * 0.42, 'red' if i % 2 else 'turq')
    # 머리: 목 CL[0] 에서 오른쪽을 봄
    neck = CL[0]
    s = 0.74
    H = lambda pts: xf([(p[0] - 0.66, p[1] - 0.52) + tuple(p[2:]) for p in pts], neck, s, 8.0)
    Hp = lambda p: H([p])[0][:2]
    _qhead(H, Hp, s)


# ------------------------------------------------------------------ 죽음의 해골 (광선)
_FLAME = [(-0.42, 0, 1), (-0.50, 0.30), (-0.36, 0.66), (-0.08, 0.92), (0.26, 1.02), (0.54, 0.92), (0.62, 0.70),
          (0.48, 0.54), (0.30, 0.58), (0.26, 0.70, 1), (0.14, 0.62), (0.08, 0.42), (0.22, 0.20), (0.42, 0, 1)]


def arm_r_death():
    set_lw(0.040 if BOARD else 0.030)
    rot = -14.0
    T = lambda pts: xf(pts, (0.0, 0.0), 1.0, rot)
    P = lambda p: T([p])[0][:2]
    # 광선: 벌린 입에서 오른쪽으로 (황토 테 · 빨강 속 · 흰 부싯돌 마디 · 가장자리 불꽃)
    x0, x1 = 0.40, (1.05 if BOARD else 2.35)
    z0 = -0.28
    w0, w1 = 0.15, (0.24 if BOARD else 0.36)
    if not BOARD:
        for xx, up in ((0.95, 1), (1.45, -1), (1.90, 1), (1.25, 1), (1.70, -1), (2.15, -1)):
            f = (xx - x0) / (x1 - x0)
            hw = w0 + (w1 - w0) * f
            o = (xx, z0 + up * (hw - 0.03))
            pts = xf(_FLAME, (0, 0), 0.30, 0, mx=1)
            pts = [(p[0] + o[0], o[1] + up * p[1]) + tuple(p[2:]) for p in pts]
            shape(T(pts), 'red' if up > 0 else 'ochre', n=6)
    shape(T([(x0, z0 + w0, 1), (x1, z0 + w1, 1), (x1 + 0.10, z0, 1), (x1, z0 - w1, 1), (x0, z0 - w0, 1)]),
          'ochre', n=1)
    shape(T([(x0, z0 + w0 * 0.55, 1), (x1, z0 + w1 * 0.55, 1), (x1 + 0.02, z0, 1), (x1, z0 - w1 * 0.55, 1),
             (x0, z0 - w0 * 0.55, 1)]), 'red', n=1)
    if not BOARD:
        x = 0.75
        while x < x1 - 0.2:
            f = (x - x0) / (x1 - x0)
            hw = (w0 + (w1 - w0) * f) * 0.42
            shape(T([(x - 0.11, z0, 1), (x, z0 + hw, 1), (x + 0.11, z0, 1), (x, z0 - hw, 1)]), 'white', n=1,
                  w=LW * 0.8)
            x += 0.36
    # 끝: 계단 별
    e = (x1 + 0.06, z0)
    big = 0.26 if BOARD else 0.36
    for i in range(8):
        a = 22.5 + 45 * i
        shape(T([(*polar(e, 0.09, a - 15), 1), (*polar(e, big if i % 2 else big * 0.72, a), 1),
                 (*polar(e, 0.09, a + 15), 1)]), 'ochre' if i % 2 else 'red', n=1)
    dot(P(e), 0.11 if BOARD else 0.13, 'white')
    dot(P(e), 0.05, 'red', w=LW * 0.8)
    # 종이 부채 (뒤통수, 주름 접은 흰/황토 장미)
    fc = (-0.70, 0.52)
    nfan = 8 if BOARD else 12
    for i in range(nfan):
        a = 360 * i / nfan
        shape(T([(*polar(fc, 0.07, a - 12), 1), (*polar(fc, 0.30, a - 9), 1), (*polar(fc, 0.30, a + 9), 1),
                 (*polar(fc, 0.07, a + 12), 1)]), 'white' if i % 2 else 'ochre', n=1, w=LW * 0.8)
    dot(P(fc), 0.11, 'red')
    dot(P(fc), 0.045, 'black', line_=False)
    # 검은 곱슬 머리 + 별 눈 (밤 · 죽음의 기호)
    hair = [(-0.62, -0.05), (-0.78, 0.18), (-0.72, 0.44), (-0.55, 0.70), (-0.30, 0.86), (-0.02, 0.88),
            (0.10, 0.74), (-0.20, 0.62), (-0.40, 0.40), (-0.45, 0.10)]
    shape(T(hair), 'black', n=6)
    for c, r in (((-0.58, 0.30), 0.065), ((-0.40, 0.66), 0.06), ((-0.14, 0.78), 0.055)):
        dot(P(c), r, 'white', w=LW * 0.7)
        blob(P(c), r * 0.45)
    # 아래턱 (벌림): 경첩 jh 에서 -24도
    jh = (-0.12, -0.12)
    ca, sa = math.cos(math.radians(-24)), math.sin(math.radians(-24))
    JT = lambda pts: T([(jh[0] + (p[0] - jh[0]) * ca - (p[1] - jh[1]) * sa,
                         jh[1] + (p[0] - jh[0]) * sa + (p[1] - jh[1]) * ca) + tuple(p[2:]) for p in pts])
    for x in (0.10, 0.22, 0.34, 0.45):
        shape(JT([(x - 0.045, -0.15, 1), (x + 0.045, -0.15, 1), (x + 0.04, -0.06, 1), (x - 0.04, -0.06, 1)]),
              'white', n=1, w=LW * 0.8)
    jaw = [(-0.30, -0.06), (-0.05, -0.14), (0.48, -0.14), (0.54, -0.22), (0.50, -0.34), (0.08, -0.38),
           (-0.26, -0.26)]
    shape(JT(jaw), 'white')
    line(JT([(-0.10, -0.24), (0.30, -0.27)]), LW * 0.7, n=4)
    # 윗니 + 두개골 (뼈 흰색)
    for x in (0.12, 0.24, 0.36, 0.48):
        shape(T([(x - 0.05, -0.08, 1), (x + 0.05, -0.08, 1), (x + 0.045, -0.26, 1), (x - 0.045, -0.26, 1)]),
              'white', n=1, w=LW * 0.8)
    CR = [(-0.56, 0.02), (-0.52, 0.42), (-0.30, 0.68), (0.02, 0.76), (0.34, 0.66), (0.50, 0.44), (0.54, 0.22),
          (0.62, 0.06, 1), (0.58, -0.14, 1), (0.04, -0.14, 1), (-0.18, -0.04), (-0.46, -0.10)]
    shape(T(CR), 'white')
    # 붉은 칠 (이마 띠)
    shape(T([(-0.42, 0.50), (-0.20, 0.66), (0.10, 0.70), (0.30, 0.62), (0.20, 0.56), (-0.05, 0.58), (-0.30, 0.44)]),
          'red', n=6, w=LW * 0.8)
    # 큰 눈구멍: 검정 -> 빨강 테 -> 흰 눈알 (위에 매달린 눈동자)
    dot(P((0.20, 0.28)), 0.21, 'black')
    dot(P((0.20, 0.28)), 0.15, 'red', w=LW * 0.8)
    dot(P((0.20, 0.28)), 0.095, 'white', w=LW * 0.8)
    blob(P((0.21, 0.31)), 0.05)
    # 코 구멍 · 옥 귀 장식
    shape(T([(0.46, 0.14, 1), (0.54, 0.06), (0.52, -0.04, 1), (0.44, 0.0)]), 'black', n=4, line=False)
    dot(P((-0.26, 0.16)), 0.10, 'turq')
    dot(P((-0.26, 0.16)), 0.042, 'white', w=LW * 0.7)
    if not BOARD:
        for c in ((-0.05, 0.44), (-0.18, 0.30)):
            dot(P(c), 0.03, 'dred', w=LW * 0.5)



# ===================================================================== 5차 (12-05): 나머지 무기
C.setdefault('stone', '#a09684')     # 현무암 (올멕 두상): 코덱스 돌 기호의 회갈색


def _rect(x0, z0, x1, z1):
    return [(x0, z0, 1), (x1, z0, 1), (x1, z1, 1), (x0, z1, 1)]


def _steps(x0, x1, z0, z1, k='white', step=0.24):
    """계단 뇌문 띠 (x0..x1, 높이 z0..z1 안에)."""
    h = z1 - z0
    x = x0
    while x + step * 0.8 < x1:
        shape([(x, z0 + h * 0.12, 1), (x, z1 - h * 0.12, 1), (x + step * 0.75, z1 - h * 0.12, 1),
               (x + step * 0.75, z0 + h * 0.5, 1), (x + step * 0.35, z0 + h * 0.5, 1),
               (x + step * 0.35, z0 + h * 0.12, 1)], k, n=1, w=LW * 0.6)
        x += step


# ------------------------------------------------------------------ 햇빛 집중: 해 칸 + 빛기둥 셋
def arm_a_sunray():
    set_lw(0.044 if BOARD else 0.032)
    # 빛기둥 셋 (뒤): 해 칸 아래에서 벌어지며 내려 꽂힘, 흰 테 · 빨강 속
    bot = -1.30 if BOARD else -1.55
    for x0, x1, dz in ((-0.40, -0.80, 0.18), (0.0, 0.0, 0.0), (0.40, 0.80, 0.18)):
        hw0, hw1 = 0.17, 0.25
        b = bot + dz
        shape([(x0 - hw0, 0.1, 1), (x0 + hw0, 0.1, 1), (x1 + hw1, b, 1), (x1 - hw1, b, 1)], 'white', n=1)
        shape([(x0 - hw0 * 0.4, 0.1, 1), (x0 + hw0 * 0.4, 0.1, 1), (x1 + hw1 * 0.4, b + 0.12, 1),
               (x1 - hw1 * 0.4, b + 0.12, 1)], 'red', n=1, w=LW * 0.8)
        if not BOARD:
            for f in (0.35, 0.7):
                xc = x0 + (x1 - x0) * f
                zc = 0.1 + (b - 0.1) * f
                hw = (hw0 + (hw1 - hw0) * f) * 0.4
                shape([(xc - hw, zc + 0.05, 1), (xc + hw, zc + 0.05, 1), (xc + hw, zc - 0.05, 1),
                       (xc - hw, zc - 0.05, 1)], 'ochre', n=1, w=LW * 0.6)
    # 위 햇살 왕관 (황토 삼각 다섯)
    for i, x in enumerate((-0.56, -0.28, 0.0, 0.28, 0.56)):
        h = 0.42 if i % 2 == 0 else 0.30
        shape([(x - 0.13, 1.25, 1), (x, 1.25 + h, 1), (x + 0.13, 1.25, 1)], 'ochre', n=1)
        if not BOARD:
            shape([(x - 0.05, 1.27, 1), (x, 1.25 + h * 0.62, 1), (x + 0.05, 1.27, 1)], 'red', n=1, w=LW * 0.6)
    # 해 칸: 마야 파랑 테 (흰 점) -> 빨강 바탕
    shape(_rect(-0.74, -0.06, 0.74, 1.30), 'maya', n=1)
    if not BOARD:
        for i in range(7):
            x = -0.6 + 0.2 * i
            dot((x, 1.18), 0.04, 'white', w=LW * 0.6)
            dot((x, 0.06), 0.04, 'white', w=LW * 0.6)
        for z in (0.32, 0.62, 0.92):
            for x in (-0.66, 0.66):
                dot((x, z), 0.04, 'white', w=LW * 0.6)
    shape(_rect(-0.58, 0.12, 0.58, 1.12), 'red', n=1)
    # 옥 귀걸이
    for sx in (-1, 1):
        dot((sx * 0.45, 0.56), 0.10, 'turq')
        dot((sx * 0.45, 0.56), 0.04, 'white', w=LW * 0.6)
    # 토나티우 얼굴 (각진 얼굴 · 청록 머리띠 · 기호 눈 · 부싯돌 혀)
    face = [(-0.34, 0.98, 1), (0.34, 0.98, 1), (0.36, 0.50), (0.24, 0.24), (0.0, 0.16), (-0.24, 0.24), (-0.36, 0.50)]
    shape(face, 'skin', n=6)
    shape([(-0.38, 0.86, 1), (0.38, 0.86, 1), (0.38, 1.02, 1), (-0.38, 1.02, 1)], 'turq', n=1)
    if not BOARD:
        for x in (-0.22, 0.0, 0.22):
            dot((x, 0.94), 0.035, 'ochre', w=LW * 0.6)
    for sx in (-1, 1):
        eye((sx * 0.14, 0.70), 0.072 if not BOARD else 0.085, look=(0.0, 0.32))
    line([(0.0, 0.66), (0.04, 0.52), (-0.02, 0.50)], LW * 0.8, n=1)
    shape([(-0.15, 0.44, 1), (0.15, 0.44, 1), (0.11, 0.32, 1), (-0.11, 0.32, 1)], 'dred', n=1, w=LW * 0.8)
    if not BOARD:
        for x in (-0.07, 0.0, 0.07):
            shape([(x - 0.025, 0.44, 1), (x + 0.025, 0.44, 1), (x, 0.39, 1)], 'white', n=1, w=LW * 0.5)
    shape([(-0.06, 0.36, 1), (0.06, 0.36, 1), (0.08, 0.16), (0.0, -0.06, 1), (-0.08, 0.16)], 'white', n=4)
    shape([(0.0, 0.36, 1), (0.06, 0.36, 1), (0.08, 0.16), (0.0, -0.06, 1)], 'red', n=4, w=LW * 0.8)


# ------------------------------------------------------------------ 용암 웅덩이: 흑요석 화산 기호
def arm_f_lava():
    set_lw(0.044 if BOARD else 0.032)
    gz = -0.62
    # 불꽃 두루마리 (분화구, 뒤)
    flame((-0.16, 0.70), 0.62, mx=-1)
    flame((0.18, 0.70), 0.70, mx=1)
    flame((0.0, 0.70), 0.48, mx=1, k='ochre', inner='red')
    if not BOARD:     # 연기 두루마리
        for sx, x in ((-1, -0.55), (1, 0.62)):
            line(xf([(0.0, 0.0), (0.05, 0.25), (0.25, 0.35), (0.35, 0.2), (0.22, 0.12)], (x, 1.25), 1.0, 0, mx=sx),
                 LW * 1.1, n=6)
    # 산 (흑요석 갈색, 밑 모서리가 말림: 산 기호 tepetl)
    hill = [(-1.10, gz, 1), (-1.18, gz + 0.12), (-1.06, gz + 0.22), (-0.92, gz + 0.20), (-0.74, 0.12),
            (-0.48, 0.52), (-0.30, 0.74, 1), (0.30, 0.74, 1), (0.48, 0.52), (0.74, 0.12), (0.92, gz + 0.20),
            (1.06, gz + 0.22), (1.18, gz + 0.12), (1.10, gz, 1)]
    shape(hill, 'brown', n=6)
    # 흘러내리는 용암 (빨강, 황토 속)
    for cl, wd in (([(-0.14, 0.74), (-0.24, 0.40), (-0.46, 0.05), (-0.58, gz + 0.05)], [0.20, 0.22, 0.26, 0.30]),
                   ([(0.16, 0.74), (0.26, 0.42), (0.38, 0.10), (0.52, gz + 0.05)], [0.18, 0.20, 0.24, 0.28])):
        outl, _ = tube(cl, wd, n=6)
        shape(outl, 'red', n=1)
        inl, _ = tube(cl, [w * 0.35 for w in wd], n=6)
        shape(inl, 'ochre', n=1, w=LW * 0.6)
    # 흑요석 조각 (검정 쐐기)
    chips = (((0.0, 0.10), -15),) if BOARD else (((-0.62, -0.22), 20), ((0.0, 0.20), -15), ((0.74, -0.30), 35))
    for c, a in chips:
        shape(xf([(-0.12, 0.0, 1), (0.0, 0.16, 1), (0.10, 0.02, 1), (0.0, -0.10, 1)], c, 1.0, a), 'black', n=1)
    # 용암 웅덩이 띠: 진사 빨강 + 흰 계단 뇌문
    shape(_rect(-1.22, gz - 0.30, 1.22, gz + 0.02), 'red', n=1)
    _steps(-1.14, 1.14, gz - 0.28, gz, 'ochre' if BOARD else 'white', step=0.46 if BOARD else 0.32)
    if not BOARD:
        for x in (-0.9, -0.2, 0.55):
            dot((x + 0.12, gz + 0.08), 0.06, 'ochre', w=LW * 0.6)


# ------------------------------------------------------------------ 집속 수류탄: 깃털 단 의식 항아리
def arm_th_pinata():
    set_lw(0.044 if BOARD else 0.032)
    # 쏟아지는 파편 (뒤, 카드만): 흑요석 쐐기 · 빨강/황토 알
    if not BOARD:
        O = (0.0, 0.74)
        for r, a, k in ((1.30, 30, 'black'), (1.42, 62, 'red'), (1.36, 118, 'black'), (1.25, 150, 'ochre'),
                        (1.55, 44, 'ochre'), (1.58, 136, 'red'), (1.05, 12, 'red'), (1.08, 168, 'black')):
            c = polar(O, r, a)
            if k == 'black':
                shape(xf([(-0.10, 0.0, 1), (0.0, 0.08, 1), (0.14, 0.0, 1), (0.0, -0.06, 1)], c, 1.0, a), k, n=1)
            else:
                dot(c, 0.055, k, w=LW * 0.7)
            line([polar(O, r - 0.34, a), polar(O, r - 0.16, a)], LW * 0.6, n=1)
    # 깃털 부채 (입에서)
    for a, ln, k, tk in ((48, 0.62, 'jade', 'maya'), (68, 0.78, 'turq', 'red'), (90, 0.86, 'jade', 'ochre'),
                         (112, 0.78, 'turq', 'red'), (132, 0.62, 'jade', 'maya')):
        feather((0.0, 0.74), polar((0.0, 0.74), ln, a), 0.22, k=k, tipk=tk, rachis=not BOARD)
    # 세 발 (황토 판 다리)
    for x in (-0.36, 0.0, 0.36):
        shape([(x - 0.10, -0.62, 1), (x + 0.10, -0.62, 1), (x + 0.06, -0.98, 1), (x - 0.06, -0.98, 1)],
              'ochre', n=1)
    # 몸: 아래 마야 파랑 (옥 고리 무늬) · 어깨 꺾임 위 흰 (빨강 계단)
    shape([(-0.74, -0.02, 1), (-0.64, -0.36), (-0.38, -0.66, 1), (0.38, -0.66, 1), (0.64, -0.36), (0.74, -0.02, 1)],
          'maya', n=6)
    for x in ((-0.30, 0.30) if BOARD else (-0.38, 0.0, 0.38)):
        dot((x, -0.30), 0.12, 'jade', w=LW * 0.8)
        dot((x, -0.30), 0.05, 'white', w=LW * 0.6)
    shape([(-0.74, -0.02, 1), (0.74, -0.02, 1), (0.44, 0.28), (0.26, 0.40, 1), (-0.26, 0.40, 1), (-0.44, 0.28)],
          'white', n=6)
    if not BOARD:
        _steps(-0.46, 0.50, 0.04, 0.24, 'red', step=0.24)
    # 목 · 벌어진 입 (빨강)
    shape([(-0.26, 0.40, 1), (0.26, 0.40, 1), (0.32, 0.64, 1), (0.44, 0.72, 1), (0.44, 0.82, 1), (-0.44, 0.82, 1),
           (-0.44, 0.72, 1), (-0.32, 0.64, 1)], 'red', n=1)
    # 종이 띠 (목에 매어 늘어짐)
    if not BOARD:
        for sx in (-1, 1):
            band, _ = tube(xf([(0.30, 0.52), (0.52, 0.42), (0.66, 0.20), (0.70, -0.10)], (0, 0), 1, 0, mx=sx),
                           [0.09, 0.09, 0.09, 0.10], n=5)
            shape(band, 'white', n=1, w=LW * 0.7)


# ------------------------------------------------------------------ 석상 투척: 올멕 거대 두상 (옆모습)
def arm_th_moai():
    set_lw(0.046 if BOARD else 0.034)
    if not BOARD:       # 날아오는 흔적 (검은 줄 · 돌 부스러기)
        for z, ln in ((0.55, 0.55), (0.15, 0.75), (-0.25, 0.5)):
            line([(-1.0 - ln, z + 0.18), (-1.0, z)], LW * 0.9, n=1)
        for c in ((-1.35, -0.55), (-1.15, 0.85)):
            shape(xf([(-0.06, 0.0, 1), (0.0, 0.07, 1), (0.07, 0.0, 1), (0.0, -0.05, 1)], c, 1.0, 20), 'stone', n=1)
    # 머리 (현무암): 오른쪽을 봄 (넓적한 코 · 두꺼운 입술 · 무거운 턱)
    head = [(-0.78, -0.10), (-0.80, 0.30), (-0.62, 0.70), (0.10, 0.80), (0.56, 0.46), (0.60, 0.26, 1),
            (0.54, 0.16), (0.60, 0.04), (0.80, -0.18), (0.78, -0.24, 1), (0.62, -0.26), (0.72, -0.34),
            (0.70, -0.44, 1), (0.56, -0.46), (0.68, -0.54), (0.64, -0.66, 1), (0.48, -0.78), (0.10, -0.86),
            (-0.40, -0.84), (-0.70, -0.60)]
    shape(head, 'stone', n=6)
    line([(0.48, -0.47), (0.66, -0.45)], LW * 0.9, n=1)
    line([(0.62, -0.24), (0.52, -0.22), (0.46, -0.14)], LW * 0.8, n=4)
    line([(0.40, -0.10), (0.36, -0.30), (0.42, -0.58)], LW * 0.7, n=4)
    if not BOARD:     # 돌 기호 말림
        for c in ((-0.20, -0.50), (0.06, -0.66)):
            line(xf([(0.0, 0.0), (0.08, 0.06), (0.14, 0.0), (0.08, -0.05)], c, 1.0, 0), LW * 0.6, n=5)
    # 눈 (아몬드, 무거운 눈꺼풀)
    eye((0.36, 0.13), 0.085 if not BOARD else 0.10, look=(0.25, 0.30))
    line([(0.22, 0.24), (0.36, 0.27), (0.50, 0.22)], LW * 1.0, n=4)
    # 투구 (옥 초록 · 흰 띠 · 빨강 점) + 귀 덮개
    helm = [(-0.84, -0.04, 1), (-0.88, 0.40), (-0.66, 0.86), (-0.10, 1.02), (0.40, 0.86), (0.62, 0.52),
            (0.66, 0.36, 1), (0.40, 0.42), (-0.20, 0.44), (-0.60, 0.30)]
    shape(helm, 'jade', n=6)
    shape([(-0.62, 0.30), (-0.20, 0.44), (0.40, 0.42), (0.66, 0.36, 1), (0.64, 0.46, 1), (0.40, 0.54),
           (-0.18, 0.56), (-0.66, 0.42)], 'white', n=6, w=LW * 0.8)
    for x, z in (((-0.20, 0.50), (0.30, 0.48)) if BOARD else ((-0.40, 0.46), (0.0, 0.50), (0.38, 0.48))):
        dot((x, z), 0.035, 'red', w=LW * 0.5)
    if not BOARD:
        for x, z in ((-0.40, 0.72), (0.05, 0.80)):
            shape(xf([(-0.08, 0.0, 1), (0.0, 0.08, 1), (0.08, 0.0, 1), (0.0, -0.08, 1)], (x, z), 1.0, 0),
                  'turq', n=1, w=LW * 0.6)
    shape([(-0.34, 0.36, 1), (-0.02, 0.38, 1), (0.02, -0.20, 1), (-0.34, -0.26, 1)], 'jade', n=1)
    dot((-0.16, 0.06), 0.11, 'ochre', w=LW * 0.8)
    dot((-0.16, 0.06), 0.045, 'black', line_=False)


WEAPONS = {
    'arm_dragon': (arm_dragon, (0, 0), NAVY),
    'arm_r_sunbeam': (arm_r_sunbeam, (0, 0), NAVY),
    'arm_th_spoons': (arm_th_spoons, (0, 0), NAVY, 32),
    # 4차: 코덱스에 딱 맞는 무기 넷 (C11_CUT=board 면 판 컷)
    'arm_jackpot': (arm_jackpot, (0, 0), NAVY),
    'arm_eagle': (arm_eagle, (0, 0), NAVY),
    'arm_sw_snakes': (arm_sw_snakes, (0, 0), NAVY),
    'arm_r_death': (arm_r_death, (0, 0), NAVY),
    # 5차 (12-05)
    'arm_a_sunray': (arm_a_sunray, (0, 0), NAVY),
    'arm_f_lava': (arm_f_lava, (0, 0), NAVY),
    'arm_th_pinata': (arm_th_pinata, (0, 0), NAVY),
    'arm_th_moai': (arm_th_moai, (0, 0), NAVY),
}


# ===================================================================== 12-05 다시 배정: 취관 · 화산 · 흑요석 칼날 비 · 새 불 고리
# 실루엣 · 주색: 독침총 = 마야 파랑 긴 대롱 (비스듬히) + 사냥꾼 머리 + 옥 독침, 화산 = 옥 초록 종 꼴 산 + 높이 솟는 불 기둥,
# 칼날 비 = 검은 흑요석 날 넷이 비스듬히 쏟아짐 (흰 결), 불고리 = 빨강 · 황토 마디 고리 + 바깥으로 뻗는 불 여덟 (가운데 뚫림)

# ------------------------------------------------------------------ 독침총: 마야 취관 사냥꾼 (포폴 부의 우나푸, 볼에 검은 점)
def arm_dart():
    set_lw(0.046 if BOARD else 0.032)
    H, s = ((-1.00, 0.30), 0.80) if BOARD else ((-1.00, 0.30), 0.66)
    a = math.radians(26 if BOARD else 20)
    ux, uz = math.cos(a), math.sin(a)
    TL = 1.45 if BOARD else 1.85
    M = (H[0] + s * 0.44, H[1] - s * 0.04)
    E = (M[0] + ux * TL, M[1] + uz * TL)
    at = lambda t: (M[0] + ux * TL * t, M[1] + uz * TL * t)
    # 어깨 · 가슴 (옥 구슬 목걸이)
    shape([(-1.50, -0.80, 1), (-1.46, -0.24), (-1.22, -0.02), (-0.90, -0.02), (-0.66, -0.30), (-0.56, -0.80, 1)],
          'skin', n=6)
    for i in range(3 if BOARD else 5):
        if BOARD:
            dot((-1.24 + 0.16 * i, -0.10 - 0.05 * math.sin(math.pi * i / 2)), 0.07, 'jade', w=LW * 0.6)
            continue
        dot((-1.30 + 0.13 * i, -0.08 - 0.05 * math.sin(math.pi * i / 4)), 0.055, 'jade', w=LW * 0.6)
    # 먼 팔 (대롱 뒤)
    P2 = at(0.30)
    far, _ = tube([(-0.72, -0.50), (-0.36, -0.20), P2], [0.20, 0.17, 0.14], n=5)
    shape(far, 'skin', n=1)
    # 대롱 (마야 파랑, 끝으로 조금 가늘게) + 빨강 띠 + 황토 입 대
    outl, _ = tube([M, E], [0.22 if BOARD else 0.15, 0.17 if BOARD else 0.12], n=1)
    shape(outl, 'maya', n=1)
    for t in ((0.55, 0.85) if BOARD else (0.45, 0.62, 0.80, 0.94)):
        c = at(t)
        hw = (0.12 if BOARD else 0.09)
        q = [(c[0] - ux * 0.04 - uz * hw, c[1] - uz * 0.04 + ux * hw, 1), (c[0] + ux * 0.04 - uz * hw, c[1] + uz * 0.04 + ux * hw, 1),
             (c[0] + ux * 0.04 + uz * hw, c[1] + uz * 0.04 - ux * hw, 1), (c[0] - ux * 0.04 + uz * hw, c[1] - uz * 0.04 - ux * hw, 1)]
        shape(q, 'red', n=1, w=LW * 0.7)
    # 머리: 검은 머리 (뒤로 묶음) · 옆얼굴 (부푼 볼) · 빨강 머리띠 · 옥 깃 · 청록 귀걸이
    if not BOARD:
        feather(xf([(-0.20, 0.50)], H, s)[0], xf([(-0.95, 0.95)], H, s)[0], 0.20, k='jade', tipk='red')
    hair = [(-0.52, 0.10), (-0.42, 0.46), (-0.10, 0.62), (0.22, 0.58), (0.30, 0.44), (0.04, 0.40), (-0.22, 0.26),
            (-0.30, -0.10), (-0.46, -0.34), (-0.62, -0.12)]
    shape(xf(hair, H, s), 'black', n=6)
    face = [(-0.30, -0.36), (-0.32, 0.06), (-0.20, 0.36), (0.06, 0.46), (0.20, 0.40), (0.26, 0.28), (0.44, 0.08, 1),
            (0.34, 0.04), (0.48, -0.02), (0.46, -0.10, 1), (0.38, -0.14), (0.34, -0.26), (0.20, -0.38), (-0.04, -0.46)]
    shape(xf(face, H, s), 'skin', n=6)
    shape(xf([(-0.36, 0.30, 1), (0.20, 0.50, 1), (0.24, 0.40, 1), (-0.32, 0.18, 1)], H, s), 'red', n=1)
    eye(xf([(0.12, 0.24)], H, s)[0], 0.055 * s / 0.62, look=(0.30, 0.30))
    for c in (((0.12, -0.06),) if BOARD else ((0.06, -0.02), (0.18, -0.12), (0.04, -0.20))):   # 볼의 검은 점
        blob(xf([c], H, s)[0], 0.035 * s / 0.62 * (1.4 if BOARD else 1.0))
    dot(xf([(-0.12, 0.0)], H, s)[0], 0.07, 'turq', w=LW * 0.7)
    dot(xf([(-0.12, 0.0)], H, s)[0], 0.025, 'white', w=LW * 0.5)
    # 황토 입 대 (입에 문 끝)
    c = at(0.02)
    shape([(c[0] - uz * 0.10, c[1] + ux * 0.10, 1), (c[0] + ux * 0.10 - uz * 0.10, c[1] + uz * 0.10 + ux * 0.10, 1),
           (c[0] + ux * 0.10 + uz * 0.10, c[1] + uz * 0.10 - ux * 0.10, 1), (c[0] + uz * 0.10, c[1] - ux * 0.10, 1)],
          'ochre', n=1, w=LW * 0.8)
    # 가까운 팔 · 두 손 (대롱 위로 쥠)
    P1 = at(0.10)
    near, _ = tube([(-1.02, -0.52), (-0.80, -0.20), P1], [0.22, 0.18, 0.15], n=5)
    shape(near, 'skin', n=1)
    for p in (P1, P2):
        dot(p, 0.11, 'skin', sq=0.85)
        for k in (-1, 0, 1):
            q = (p[0] + ux * 0.045 * k, p[1] + uz * 0.045 * k)
            line([(q[0] - uz * 0.08, q[1] + ux * 0.08), (q[0] + uz * 0.02, q[1] - ux * 0.02)], LW * 0.6, n=1)
    # 독침 (옥 촉 · 흰 솜 꼬리) + 날아가는 줄 + 독 방울
    d0 = (E[0] + ux * (0.30 if BOARD else 0.36), E[1] + uz * (0.30 if BOARD else 0.36))
    d1 = (d0[0] + ux * (0.45 if BOARD else 0.55), d0[1] + uz * (0.45 if BOARD else 0.55))
    line([d0, d1], LW * (1.6 if BOARD else 1.4), n=1)
    hw = 0.11 if BOARD else 0.065
    shape([(d1[0] - uz * hw, d1[1] + ux * hw, 1), (d1[0] + ux * (0.30 if BOARD else 0.24), d1[1] + uz * (0.30 if BOARD else 0.24), 1),
           (d1[0] + uz * hw, d1[1] - ux * hw, 1)], 'jade', n=1)
    dot(d0, 0.09 if BOARD else 0.075, 'white')
    if not BOARD:
        for k, o in enumerate((-0.10, 0.0, 0.10)):
            p0 = (E[0] + ux * 0.04 - uz * o, E[1] + uz * 0.04 + ux * o)
            line([p0, (p0[0] + ux * 0.20, p0[1] + uz * 0.20)], LW * 0.6, n=1)
        for j, c in enumerate(((d1[0] + 0.10, d1[1] - 0.16), (d1[0] + 0.22, d1[1] - 0.26))):
            shape([(c[0], c[1] + 0.06, 1), (c[0] + 0.04, c[1] - 0.01), (c[0], c[1] - 0.05), (c[0] - 0.04, c[1] - 0.01)],
                  'jade', n=4, w=LW * 0.6)
        # 숨 두루마리 (대롱 입에서)
        line(xf([(0.0, 0.0), (0.06, 0.16), (0.22, 0.20), (0.26, 0.08), (0.16, 0.04)], (E[0] - 0.1, E[1] + 0.14), 1.0),
             LW * 0.9, n=6)


# ------------------------------------------------------------------ 화산: 포포카테페틀 (연기 산) — 옥 산 기호에서 불 기둥이 솟음
def arm_volcano():
    set_lw(0.046 if BOARD else 0.032)
    gz = -0.62
    # 솟는 불 기둥 (위 -> 아래 순서로, 아래가 앞)
    flame((0.02, 2.10), 0.58, mx=1, k='red', inner='ochre')
    flame((-0.02, 1.52), 0.74, mx=-1, k='red', inner='ochre')
    flame((0.0, 0.92), 0.92, mx=1, k='ochre', inner='red')
    # 튀는 용암 방울
    drops = (((-0.62, 2.02), 0.08), ((0.66, 1.78), 0.08)) if BOARD else \
        (((-0.62, 2.06), 0.07), ((0.70, 1.86), 0.07), ((-0.78, 1.46), 0.06), ((0.86, 1.30), 0.055), ((-0.40, 2.62), 0.05),
         ((0.48, 2.56), 0.05))
    for c, r in drops:
        dot(c, r, 'red')
        dot(c, r * 0.45, 'ochre', w=LW * 0.5)
    if not BOARD:   # 연기 두루마리 (포포카 = 연기)
        for sx, base in ((-1, (-0.42, 2.66)), (1, (0.40, 2.80))):
            for k, (dx, dz, r) in enumerate(((0.0, 0.0, 0.13), (0.12 * sx, 0.14, 0.11), (0.26 * sx, 0.22, 0.10))):
                dot((base[0] + dx, base[1] + dz), r, 'white')
            line(xf([(0.0, 0.0), (0.06, 0.16), (0.22, 0.20), (0.26, 0.08), (0.16, 0.04)], (base[0] + 0.30 * sx, base[1] + 0.20),
                    1.0, 0, mx=sx), LW * 0.9, n=6)
    # 산 기호 (테페틀): 종 꼴 옥 산 · 밑 모서리 말림
    hill = [(-1.04, gz, 1), (-1.16, gz + 0.12), (-1.10, gz + 0.26), (-0.94, gz + 0.26), (-0.84, -0.16), (-0.74, 0.24),
            (-0.58, 0.66), (-0.40, 0.94), (-0.22, 1.06, 1), (0.22, 1.06, 1), (0.40, 0.94), (0.58, 0.66), (0.74, 0.24),
            (0.84, -0.16), (0.94, gz + 0.26), (1.10, gz + 0.26), (1.16, gz + 0.12), (1.04, gz, 1)]
    shape(hill, 'jade', n=6)
    # 분화구 (빨강 아가리) · 흘러내린 용암 하나
    shape([(-0.24, 1.06, 1), (0.24, 1.06, 1), (0.16, 0.94, 1), (-0.16, 0.94, 1)], 'red', n=1)
    if not BOARD:
        outl, _ = tube([(0.10, 0.96), (0.26, 0.60), (0.32, 0.20)], [0.10, 0.12, 0.08], n=5)
        shape(outl, 'red', n=1, w=LW * 0.7)
        # 산 결 (돌 기호: 말린 선 · 점)
        for c in ((-0.46, 0.30), (0.52, -0.10), (-0.20, -0.30)):
            line(xf([(0.0, 0.0), (0.08, 0.06), (0.14, 0.0), (0.08, -0.05)], c, 1.2, 0), LW * 0.7, n=5)
        for c in ((-0.60, -0.10), (0.06, 0.40), (0.30, -0.36), (-0.30, 0.62)):
            dot(c, 0.035, 'ochre', w=LW * 0.5)
    # 땅 띠 (황토 + 검은 점) · 땅에서 솟는 불 (카드)
    shape(_rect(-1.24, gz - 0.24, 1.24, gz + 0.02), 'ochre', n=1)
    if not BOARD:
        for i in range(9):
            dot((-1.08 + 0.27 * i, gz - 0.11), 0.035, 'black', line_=False)
        flame((-1.40, gz - 0.02), 0.34, mx=-1)
        flame((1.40, gz - 0.02), 0.34, mx=1)


# ------------------------------------------------------------------ 칼날 비: 흑요석 날 (마콰우이틀 날) 이 비스듬히 쏟아짐
_BLADE = [(0.0, -0.32, 1), (0.0, 0.32, 1), (0.30, 0.44), (0.62, 0.42), (1.0, 0.0, 1), (0.62, -0.40), (0.30, -0.42)]
_FACET = [(0.06, -0.02, 1), (0.06, 0.16, 1), (0.40, 0.24), (0.70, 0.18), (0.95, 0.01, 1), (0.60, -0.02), (0.30, -0.04)]


def _blade(c, L, wd, rot, facet=True):
    sc = lambda pts: [(x * L - L / 2, z * wd) + tuple(p[2:]) for p in pts for x, z in [p[:2]]]
    shape(xf(sc(_BLADE), c, 1.0, rot), 'black', n=5)
    if facet:
        shape(xf(sc(_FACET), c, 1.0, rot), 'white', n=4, w=LW * 0.6)


def arm_m_cards():
    set_lw(0.046 if BOARD else 0.032)
    rot = -58.0
    ux, uz = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    if BOARD:
        nx, nz = -uz, ux
        for k, st, L in ((-1.5, 0.0, 1.00), (-0.5, 0.45, 1.10), (0.5, -0.15, 1.05), (1.5, 0.35, 0.95)):
            _blade((nx * k * 0.46 + ux * st, nz * k * 0.46 + uz * st), L, 0.30, rot)
        return
    # 하늘 띠 (일위카틀: 마야 파랑 + 별 눈)
    shape(_rect(-1.40, 1.70, 1.40, 2.10), 'maya', n=1)
    for x in (-1.05, -0.35, 0.35, 1.05):
        eye((x, 1.90), 0.10, look=(0.0, 0.0))
    for x in (-0.70, 0.0, 0.70):
        dot((x, 1.90), 0.05, 'white', w=LW * 0.6)
    # 쏟아지는 날 + 뒤 줄
    for c, L in (((-0.95, 1.20), 0.62), ((-0.25, 1.30), 0.66), ((0.55, 1.22), 0.62), ((1.10, 0.80), 0.58),
                 ((-0.70, 0.40), 0.60), ((0.10, 0.55), 0.64), ((0.75, 0.10), 0.56), ((-1.15, -0.20), 0.52)):
        t = (c[0] - ux * L * 0.75, c[1] - uz * L * 0.75)
        line([t, (t[0] - ux * 0.22, t[1] - uz * 0.22)], LW * 0.6, n=1)
        _blade(c, L, 0.24, rot)
    # 땅 띠 (갈색) + 꽂힌 날 + 빨강 튄 점
    gz = -0.72
    shape(_rect(-1.40, gz - 0.24, 1.40, gz + 0.04), 'brown', n=1)
    for x in (-0.40, 0.30, 1.00):
        _blade((x, gz + 0.16), 0.46, 0.20, rot, facet=False)
        for dx, dz in ((-0.14, 0.12), (0.14, 0.16)):
            dot((x + dx, gz + dz), 0.03, 'red', w=LW * 0.5)


# ------------------------------------------------------------------ 불고리: 새 불 의식 (마디 고리 + 바깥으로 뻗는 불 여덟, 가운데 불 송곳)
_FL_O = [(-0.42, 0, 1), (-0.50, 0.30), (-0.36, 0.66), (-0.08, 0.92), (0.26, 1.02), (0.54, 0.92), (0.62, 0.70),
         (0.48, 0.54), (0.30, 0.58), (0.26, 0.70, 1), (0.14, 0.62), (0.08, 0.42), (0.22, 0.20), (0.42, 0, 1)]
_FL_I = [(-0.22, 0, 1), (-0.26, 0.24), (-0.14, 0.50), (0.04, 0.64), (0.00, 0.40), (0.10, 0.18), (0.22, 0, 1)]


def arm_f_firering():
    set_lw(0.048 if BOARD else 0.034)
    O = (0.0, 0.0)
    r0, r1 = (0.48, 0.76) if BOARD else (0.50, 0.74)
    # 바깥 불 여덟 (고리 뒤)
    for i in range(8):
        a = 22.5 + 45 * i
        b = polar(O, r1 - 0.06, a)
        h = 0.56 if BOARD else 0.48
        k, inner = ('red', 'ochre') if i % 2 == 0 else ('ochre', 'red')
        shape(xf(_FL_O, b, h, a - 90, mx=1 if i % 2 else -1), k, n=6)
        shape(xf(_FL_I, b, h, a - 90, mx=1 if i % 2 else -1), inner, n=6)
    # 마디 고리 (빨강 · 황토 번갈아, 마디마다 흰 점)
    for i in range(8):
        a0, a1 = 45 * i, 45 * (i + 1)
        shape(sector(O, r0, r1, a0, a1, n=8), 'red' if i % 2 == 0 else 'ochre', n=1)
        if not BOARD:
            dot(polar(O, (r0 + r1) / 2, (a0 + a1) / 2), 0.05, 'white', w=LW * 0.6)
    if BOARD:
        return
    # 안쪽 청록 고리 (불뱀 시우코아틀 결)
    for i in range(4):
        shape(sector(O, r0 - 0.08, r0, 90 * i + 4, 90 * (i + 1) - 4, n=6), 'turq', n=1, w=LW * 0.7)
    # 가운데: 불 송곳 (가로 판 + 세운 송곳) + 작은 불 · 연기
    shape(_rect(-0.30, -0.22, 0.30, -0.08), 'brown', n=1)
    for x in (-0.16, 0.16):
        dot((x, -0.15), 0.03, 'black', line_=False)
    shape(_rect(-0.03, -0.10, 0.03, 0.28), 'ochre', n=1, w=LW * 0.7)
    flame((0.0, -0.10), 0.20, mx=1)
    line(xf([(0.0, 0.0), (0.05, 0.10), (0.14, 0.12), (0.16, 0.05), (0.10, 0.02)], (0.06, 0.28), 1.0), LW * 0.7, n=5)


WEAPONS.update({
    'arm_dart': (arm_dart, (0, 0), NAVY),
    'arm_volcano': (arm_volcano, (0, 0), NAVY),
    'arm_m_cards': (arm_m_cards, (0, 0), NAVY),
    'arm_f_firering': (arm_f_firering, (0, 0), NAVY),
})


# ------------------------------------------------------------------ 공격 그림 (판 컷 · 대상만)
# atk_firering: 새 불 의식 불고리의 불꽃 혀 하나. 게임이 원 둘레에 바깥을 보게 돌려 세움 -> 밑 평평 · 끝 위.
_AF_O = [(-0.40, 0.0, 1), (-0.47, 0.32), (-0.45, 0.60), (-0.55, 0.84), (-0.62, 1.10, 1), (-0.38, 0.98), (-0.24, 1.20),
         (-0.10, 1.50), (0.08, 1.76), (0.30, 1.88), (0.52, 1.80), (0.58, 1.58), (0.46, 1.42), (0.30, 1.46),
         (0.25, 1.58, 1), (0.15, 1.48), (0.14, 1.26), (0.22, 0.96), (0.32, 0.62), (0.40, 0.30), (0.40, 0.0, 1)]
_AF_I = [(-0.22, 0.0, 1), (-0.27, 0.32), (-0.21, 0.66), (-0.08, 0.98), (0.06, 1.26, 1), (0.04, 0.94), (0.12, 0.62),
         (0.21, 0.30), (0.21, 0.0, 1)]


def atk_firering():
    set_lw(0.06)
    shape(_AF_O, 'red', n=6)
    shape(_AF_I, 'ochre', n=6)
    # 밑 띠 (황토 + 검은 점 둘): 땅에 박힌 불 기호의 받침선
    shape(_rect(-0.40, -0.12, 0.40, 0.02), 'ochre', n=1)
    for x in (-0.18, 0.18):
        dot((x, -0.05), 0.035, 'black', line_=False)


WEAPONS.update({
    'atk_firering': (atk_firering, (0, 0), NAVY),
})


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷 (대상만). 색 면마다 같은 굵기 검은 선 (코덱스 선). 광선은 좌우 끝에 선을 두르지 않음.
C.setdefault('smoke', '#c9c0ae')     # 연기: 석회 회색
C.setdefault('smoke2', '#9d9382')


def _flame_r(o, h, rot, mx=1, k='red', inner='ochre'):
    """flame() 을 돌린 것: rot (도) 만큼 (0 = 위로 솟음)."""
    L = [(-0.42, 0, 1), (-0.50, 0.30), (-0.36, 0.66), (-0.08, 0.92), (0.26, 1.02), (0.54, 0.92), (0.62, 0.70),
         (0.48, 0.54), (0.30, 0.58), (0.26, 0.70, 1), (0.14, 0.62), (0.08, 0.42), (0.22, 0.20), (0.42, 0, 1)]
    shape(xf(L, o, h, rot=rot, mx=mx), k, n=6)
    I = [(-0.22, 0, 1), (-0.26, 0.24), (-0.14, 0.50), (0.04, 0.64), (0.00, 0.40), (0.10, 0.18), (0.22, 0, 1)]
    shape(xf(I, o, h, rot=rot, mx=mx), inner, n=6)


def _hband(x0, x1, z, w):
    """가로 검은 선 (끝 마감 없이 잘림)."""
    _band([(x0, z, 0.0), (x1, z, 1.0)], w, None, nd(), False)


def fx_shot_codex():
    """탄: 흑요석 · 부싯돌 칼 (tecpatl) — 양끝 뾰족한 렌즈, 위 반 빨강 · 아래 반 흰, 검은 선.
    뒤에 옆으로 누운 불꽃 두루마리 꼬리 (빨강 · 황토). 머리 오른쪽."""
    set_lw(0.04)
    _flame_r((0.16, 0.0), 0.36, 90)
    lens = [(1.0, 0.0, 1), (0.80, 0.15), (0.50, 0.21), (0.22, 0.15), (0.06, 0.0, 1), (0.22, -0.15), (0.50, -0.21),
            (0.80, -0.15)]
    shape(lens, 'white', n=6)
    upper = [(1.0, 0.0, 1), (0.80, 0.15), (0.50, 0.21), (0.22, 0.15), (0.06, 0.0, 1), (0.50, 0.015, 1)]
    shape(upper, 'red', n=6)


def fx_beam_codex():
    """광선 한 토막: 흰 심 · 황토 띠 · 진사 빨강 줄 · 가장자리 청록 띠에 흰 옥 구슬 (chalchihuitl) 줄.
    길이 4 · 높이 1, 구슬 간격 0.5 (8 칸) 라 이어 붙여도 맞음. 좌우 끝은 선 없이 잘림."""
    set_lw(0.035)
    X0, X1 = -2.0, 2.0
    for z0, z1, k in ((-0.5, 0.5, 'turq'), (-0.29, 0.29, 'red'), (-0.17, 0.17, 'ochre'), (-0.06, 0.06, 'white')):
        shape(_rect(X0, z0, X1, z1), k, n=1, line=False)
    for z in (0.5, 0.29, 0.17, -0.17, -0.29, -0.5):
        _hband(X0, X1, z, LW)
    for s in (1, -1):
        for i in range(8):
            x = X0 + 0.25 + i * 0.5
            dot((x, s * 0.395), 0.062, 'white')
            blob((x, s * 0.395), 0.022, 'black')


def fx_boom_codex():
    """폭발: 불꽃 두루마리 열 (빨강 · 황토, 길고 짧게 엇갈려 바깥으로 말림) · 빨강 원반 · 황토 고리 · 흰 심 (검은 점 눈)."""
    set_lw(0.035)
    N = 10
    for i in range(N):
        ang = 360.0 * i / N
        h = 0.62 if i % 2 == 0 else 0.46
        rad = math.radians(ang)
        o = (math.cos(rad) * 0.34, math.sin(rad) * 0.34)
        _flame_r(o, h, ang - 90, mx=1)
    disc((0.0, 0.0), 0.44, 'red', n=64)
    disc((0.0, 0.0), 0.33, 'ochre', n=56)
    disc((0.0, 0.0), 0.22, 'white', n=48)
    blob((0.0, 0.0), 0.05)


def fx_smoke_codex():
    """연기 덩이: 석회 회색 혹 넷 (검은 선) + 위에 말린 연기 두루마리 선 둘 (코덱스의 연기 · 말 기호 결)."""
    set_lw(0.035)
    puffs = (((-0.30, -0.12), 0.40), ((0.30, -0.14), 0.42), ((0.02, 0.24), 0.46), ((-0.02, -0.30), 0.34))
    for c, r in puffs:                        # 선 먼저 (바깥만 남게 속을 위에서 덮음)
        dot(c, r, 'smoke', line_=True)
    for c, r in puffs:
        dot(c, r - LW * 0.5, 'smoke', line_=False)

    def curl(c, r0, turns, s=1):
        pts = []
        n = int(12 * turns)
        for i in range(n + 1):
            t = i / n
            a = s * 2 * math.pi * turns * t + 0.4
            r = r0 * (1 - 0.8 * t)
            pts.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r))
        return pts
    line(curl((0.04, 0.22), 0.27, 1.2), LW * 1.2, n=1)
    line(curl((0.30, -0.16), 0.21, 1.0, -1), LW * 1.1, n=1)


def fx_ring_codex():
    """충격파 고리 (위에서 봄): 청록 테 (반지름의 14%) 에 진사 빨강 블록 여덟, 안팎 검은 선. 가운데는 빔."""
    set_lw(0.03)
    K = 8
    for i in range(K):
        a0 = 360.0 * i / K
        shape(sector((0, 0), 0.86, 1.0, a0, a0 + 34, n=8), 'turq', n=1, line=False)
        shape(sector((0, 0), 0.86, 1.0, a0 + 34, a0 + 45, n=3), 'red', n=1, line=False)
    for r in (1.0, 0.86):
        c = [(math.cos(2 * math.pi * i / 96) * r, math.sin(2 * math.pi * i / 96) * r, 0.0) for i in range(96)]
        _band(c, LW, None, nd(), True)
    for i in range(K):
        for a in (360.0 * i / K + 34, 360.0 * i / K + 45):
            p0, p1 = polar((0, 0), 0.86, a), polar((0, 0), 1.0, a)
            _band([(p0[0], p0[1], 0.0), (p1[0], p1[1], 1.0)], LW * 0.8, None, nd(), False)


WEAPONS.update({
    'fx_shot_codex': (fx_shot_codex, (0, 0), NAVY),
    'fx_beam_codex': (fx_beam_codex, (0, 0), NAVY),
    'fx_boom_codex': (fx_boom_codex, (0, 0), NAVY),
    'fx_smoke_codex': (fx_smoke_codex, (0, 0), NAVY),
    'fx_ring_codex': (fx_ring_codex, (0, 0), NAVY),
})
