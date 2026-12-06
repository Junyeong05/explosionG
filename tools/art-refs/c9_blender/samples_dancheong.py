"""c11 dancheong 샘플 (2차): 절 천장 널판에 손으로 칠한 단청 · 민화.

- arm_dragon : 천장 용 (해인사 · 쌍계사 천장 용 다루듯) — 낱낱이 흰 테 두른 비늘 수백, 꼬인 줄 배 띠, 초록 갈기 가닥,
               사슴뿔 · 흰 수염 · 붉은 코, 매 발톱, 둘레에 운문 (구름 무늬)
- arm_su_wolf: 민화 늑대 — 긴 주둥이 · 곧은 귀 · 덥수룩한 꼬리, 잿빛 푸른 몸에 털 획 수천, 오방색은 입 · 목 띠 · 풀
- arm_bull_kr: 민화 · 십장생 황소 — 머리 숙이고 뿔 앞세워 돌진, 누런 몸 털 획, 붉은 굴레 · 코뚜레, 흙먼지는 운문
- arm_cows   : 들소 떼 — 황소 셋이 겹쳐 비스듬히 위로 돌진
- arm_pistol : 단청 권총 — 청동 총열 마디 · 머리초 띠를 칠한 붉은 자루 · 금 장식 · 붉은 술

그림은 설계 좌표 (가로 ~1000, y 아래) 로 짓고 style_dancheong.Painter 가 k 배 픽셀로 칠한다.
`py -3 samples_dancheong.py --paint <id> <png>` (Blender 에서는 style_dancheong.paint_plane 이 이걸 부름).
"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from style_dancheong import (C, PAL, mixc, Painter, spline, resample, normals, noise1, arc, spiral, ribbon_poly,
                             press, even, board, compose, to_png, age_paint)

try:
    import bpy  # noqa
    import rig
    from rig import NAVY
    from style_dancheong import paint_plane
except ImportError:
    bpy = None
    NAVY = '#0e1019'

K = 2.0     # 설계 1 = 2 픽셀


# ===================================================================== 공통 도구
class Xf:
    """국소 좌표 -> 설계 좌표 (이동 o, 회전 rot 도, 배율 s, 좌우 뒤집기 fx)."""

    def __init__(self, o=(0, 0), s=1.0, rot=0.0, fx=False):
        self.o = np.array(o, float)
        self.s = s
        a = math.radians(rot)
        self.R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        self.fx = -1.0 if fx else 1.0

    def __call__(self, pts):
        P = np.asarray(pts, float).reshape(-1, 2) * [self.fx, 1.0]
        return (P @ self.R.T) * self.s + self.o

    def w(self, v):
        return v * self.s


def inside(pts, poly):
    """점들이 다각형 안인가 (짝홀)."""
    pts = np.asarray(pts, float)
    P = np.asarray(poly, float)
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    ax, ay = P[:, 0][None], P[:, 1][None]
    bx, by = np.roll(P[:, 0], -1)[None], np.roll(P[:, 1], -1)[None]
    c = ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax)
    return (np.sum(c, 1) % 2) == 1


def runs(mask):
    """참인 구간들 (시작, 끝)."""
    out, s = [], None
    for i, m in enumerate(mask):
        if m and s is None:
            s = i
        if not m and s is not None:
            out.append((s, i)); s = None
    if s is not None:
        out.append((s, len(mask)))
    return out


def blob_outline(pt, polys, w, col, margin=1.5, only=None, **kw):
    """여러 다각형 합친 모양의 바깥 테만 붓으로 (다른 조각 안에 든 부분은 건너뜀). only = 테를 그을 조각 번호."""
    for i, p in enumerate(polys):
        if only is not None and i not in only:
            continue
        P = resample(p, 1.5, True)
        hid = np.zeros(len(P), bool)
        for j, q in enumerate(polys):
            if i != j:
                N, _ = normals(P, True)
                hid |= inside(P, q)
        vis = ~hid
        # 닫힌 고리: 처음 · 끝이 이어지면 하나로
        rr = runs(vis)
        if len(rr) >= 2 and rr[0][0] == 0 and rr[-1][1] == len(P):
            a = np.vstack([P[rr[-1][0]:], P[:rr[0][1]]])
            segs = [a] + [P[s:e] for s, e in rr[1:-1]]
        elif len(rr) == 1 and rr[0] == (0, len(P)):
            segs = [np.vstack([P, P[:2]])]
        else:
            segs = [P[s:e] for s, e in rr]
        for s in segs:
            if len(s) >= 4:
                pt.outline(s, w, col, closed=False, **kw)


def circ(c, r, n=40, rx=None):
    return arc(c, r, 0, 360, n, rx)[:-1]


def tuft(base, tip, w, bend=0.25, hook=0.3, n=18):
    """불꽃 혀 · 털 다발 윤곽: 밑이 넓고 S 로 휘어 끝이 갈고리."""
    bx, by = base; tx, ty = tip
    dx, dy = tx - bx, ty - by
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    cen, wid = [], []
    for i in range(n + 1):
        t = i / n
        off = L * (bend * math.sin(math.pi * t) + hook * t ** 3)
        cen.append((bx + dx * t + nx * off, by + dy * t + ny * off))
        wid.append(w * (1 - t) ** 0.85 * (1 + 0.3 * math.sin(math.pi * t * 0.9)))
    cen = np.array(cen)
    N, _ = normals(cen)
    wid = np.array(wid)[:, None]
    return np.vstack([cen + N * wid, (cen - N * wid)[::-1][1:]]), cen


def flame_tufts(pt, roots, fam, ink=True, clip=None, white=True, lines=3):
    """불꽃 털 다발: 어두운 바탕 -> 밝은 덧칠 -> 가는 흰 선 · 먹선 (손 획)."""
    for b, t, w, bend, hook in roots:
        poly, cen = tuft(b, t, w, bend, hook)
        pt.fill(poly, fam[2], rough=0.5, clip=clip)
        poly2, _ = tuft(b, t, w * 0.62, bend, hook)
        pt.fill(poly2, fam[1], rough=0.6, clip=clip, brush=0)
        # 가운데 결 따라 밝은 획 몇 개
        for j in range(lines):
            f = (j - (lines - 1) / 2) * 0.28
            N, _ = normals(cen)
            ww = np.linspace(w, 0, len(cen))[:, None]
            path = cen[:int(len(cen) * 0.92)] + N[:int(len(cen) * 0.92)] * ww[:int(len(cen) * 0.92)] * f
            pt.line(path, max(w * 0.07, 1.0), fam[0], dry=0.3, clip=clip)
        if white:
            pt.outline(poly, max(w * 0.045, 0.9), 'white', seg_len=60, clip=clip)
        if ink:
            pt.outline(poly, max(w * 0.03, 0.7), 'ink', seg_len=90, clip=clip, alpha=0.8)


CLOUD = {'red': ('#f2a36c', '#d9542e', '#8c2a1a'), 'green': ('#8fd08a', '#2f9358', '#165034'),
         'orange': ('#f4c86a', '#e3822e', '#9a4a18'), 'blue': ('#a9bbdf', '#5b75b0', '#2b3e78'),
         'ochre': ('#f3d58a', '#d9a03c', '#8e5a1a')}


def cloud(pt, c, s, kind='red', flip=False, tail=1.0, rot=0.0):
    """단청 운문: 말린 머리 둘 · 셋 + 꼬리. 바탕 -> 밝은 띠 -> 흰 선, 소용돌이는 어두운 선 + 흰 선."""
    X = Xf(c, s, rot, flip)
    li, mid, dk = CLOUD[kind]
    lobes = [((0, 0), 30), ((40, -8), 22), ((-36, -4), 20), ((8, -30), 18)]
    polys = [X(circ(p, r, 36)) for p, r in lobes]
    if tail:
        tp = spline([(-30, 18), (-62, 26), (-96, 20), (-124 * tail, 4), (-140 * tail, -10)], 6)
        poly = ribbon_poly(tp, np.linspace(16, 2, len(tp)))
        polys.append(X(poly))
    for p in polys:
        pt.fill(p, dk, rough=0.4)
    # 안쪽 덧칠 (조금 작게, 아래 오른쪽으로 비켜서 어두운 바탕이 테처럼 남음)
    for (p, r) in lobes:
        pt.fill(X(circ((p[0] - 1.5, p[1] - 1.5), r * 0.82, 30)), mid, rough=0.5, brush=30)
        pt.fill(X(circ((p[0] - 3, p[1] - 3), r * 0.5, 24)), li, rough=0.6, alpha=0.85)
    if tail:
        pt.fill(X(ribbon_poly(tp, np.linspace(10, 1, len(tp)))), mid, rough=0.4)
    # 소용돌이
    for (p, r), turns in zip(lobes, (1.3, 1.1, 1.1, 1.0)):
        sp = spiral(p, r * 0.72, r * 0.08, 200, -turns, 40)
        pt.line(X(sp), X.w(r * 0.13), dk, prof=lambda n: press(n, 0.05, 0.5, 0.8, 0.1))
        sp2 = spiral(p, r * 0.86, r * 0.18, 205, -turns, 40)
        pt.line(X(sp2), X.w(r * 0.07), 'white', prof=lambda n: press(n, 0.05, 0.6, 0.6, 0.1), dry=0.25)
    blob_outline(pt, polys, X.w(1.8), 'white', seg_len=45)


def claw_foot(pt, X, toes, col=('#e8e4d8', '#a9b2bd', '#4c5560'), wtoe=7.0):
    """매 발톱: toes = [(밑, 마디, 끝)] 국소 좌표. 발가락 (비늘 마디) + 갈고리 발톱."""
    for b, m, t in toes:
        P = spline([b, m, t], 8)
        pt.line(X(P[:-6]), X.w(wtoe), col[2], prof=lambda n: press(n, 0.02, 0.2, 1, 0.7), rough=0.2)
        pt.line(X(P[:-6]), X.w(wtoe * 0.7), col[1], prof=lambda n: press(n, 0.02, 0.2, 1, 0.6), rough=0.2)
        # 발가락 마디 흰 금
        for f in (0.35, 0.6):
            i = int(len(P) * f)
            N, T = normals(P)
            q = [P[i] + N[i] * wtoe * 0.7, P[i] - N[i] * wtoe * 0.7]
            pt.line(X(q), X.w(0.9), col[0], prof=even)
        # 발톱: 끝에서 갈고리
        d = P[-1] - P[-7]
        d = d / (np.hypot(*d) + 1e-9)
        n_ = np.array([-d[1], d[0]])
        hook = [P[-7], P[-7] + d * 10, P[-7] + d * 16 + n_ * 6, P[-7] + d * 15 + n_ * 13]
        hp = spline(hook, 6)
        pt.line(X(hp), X.w(wtoe * 0.62), col[0], prof=lambda n: np.linspace(1, 0.08, n), rough=0.1)
        pt.line(X(hp), X.w(1.0), col[2], prof=lambda n: np.linspace(1, 0.1, n))


# ===================================================================== 용
def d_spine():
    ctrl = [(585, 312), (650, 360), (700, 450), (672, 540), (560, 582), (420, 560), (300, 520), (196, 560),
            (170, 660), (238, 742), (370, 770), (520, 744), (650, 700), (760, 690), (840, 728), (880, 790),
            (850, 840)]
    ctrl = [((x - 520) * 1.1 + 520, (y - 600) * 1.12 + 600) for x, y in ctrl]
    P = resample(spline(ctrl, 14), 2.0)
    n = len(P)
    t = np.linspace(0, 1, n)
    w = 56 * (1 - t ** 1.6 * 0.86) * (0.9 + 0.1 * np.sin(t * math.pi))
    w[:12] *= np.linspace(0.92, 1, 12)
    return P, w, t


def draw_dragon(pt):
    P, w, t = d_spine()
    n = len(P)
    N, T = normals(P)
    # 등 쪽 = +N (몸 오른쪽), 배 쪽 = -N
    back = P + N * w[:, None]
    belly = P - N * w[:, None]
    body = np.vstack([back, belly[::-1]])

    # -- 구름 (뒤)
    cloud(pt, (170, 150), 1.0, 'green', flip=True)
    cloud(pt, (880, 200), 0.95, 'red', flip=False, tail=0.8)
    cloud(pt, (110, 400), 0.75, 'orange', flip=False, tail=0.6)
    cloud(pt, (470, 670), 0.68, 'red', flip=True, tail=0.6)
    cloud(pt, (900, 520), 0.8, 'green', flip=True, tail=0.6)
    cloud(pt, (120, 880), 0.7, 'blue', flip=True, tail=0.6)

    # -- 등지느러미 (붉은 불꽃 톱니, 몸 뒤)
    fins = []
    for i in range(10, n - 40, 9):
        b = back[i] - N[i] * 4
        L = 26 * (w[i] / 46) ** 0.7 + 6
        tip = back[i] + N[i] * L + T[i] * L * 0.75
        fins.append((tuple(b - T[i] * 6), tuple(tip), 8.5 * (w[i] / 46) ** 0.6 + 2, 0.08, 0.18))
    for b, tp, ww, bd, hk in fins:
        poly, cen = tuft(b, tp, ww, bd, hk, 10)
        pt.fill(poly, '#8e2a1b', rough=0.3)
        poly2, _ = tuft(b, tp, ww * 0.55, bd, hk, 10)
        pt.fill(poly2, '#e2603a', rough=0.3)
        pt.line(cen[:-2], 0.8, '#f4c86a', dry=0.3)
        pt.outline(poly, 0.8, 'white', seg_len=200, alpha=0.9)

    # -- 다리 (먼 쪽 둘: 몸 뒤). 엉덩이 = 몸 위 한 점, 무릎 · 발은 그 점에서 비켜서
    def at(f):
        return P[int(f * (n - 1))]
    h1, h2 = at(0.13), at(0.40)
    draw_leg(pt, h1, h1 + (92, -38), h1 + (140, -96), far=True, ang=-40)
    draw_leg(pt, h2, h2 + (-62, -54), h2 + (-112, -96), far=True, ang=210)
    h3, h4 = at(0.31), at(0.71)
    draw_leg(pt, h3, h3 + (-20, 104), h3 + (-92, 140), far=False, ang=150)
    draw_leg(pt, h4, h4 + (70, 70), h4 + (120, 104), far=False, ang=60)

    # -- 몸
    pt.mask(body, 'body', rough=0.2)
    pt.fill(body, '#2b3e6e', rough=0.3, var=0.06)
    # 배 쪽 (v: 가운데 0 -> 배 끝 1): 초록 띠 0.40-0.52 · 꼬인 줄 0.52-0.84 · 석황 배 비늘 0.84-1
    vb = lambda v: P - N * (w * v)[:, None]
    pt.fill(np.vstack([vb(0.80), vb(1.05)[::-1]]), '#d9a03c', rough=0.2, clip='body', brush=0)
    for i in range(6, n - 4, 6):
        a_ = P[i] - N[i] * w[i] * 0.84
        b_ = P[i] - N[i] * w[i] * 1.05
        pt.line([a_, b_ + T[i] * 2], max(1.0, w[i] * 0.03), '#8e3a1a', prof=even, clip='body')
        pt.line([a_ + T[i] * 3, b_ + T[i] * 5], max(0.7, w[i] * 0.022), '#f3d58a', clip='body')
    pt.fill(np.vstack([vb(0.38), vb(0.54)[::-1]]), '#2f9358', rough=0.2, clip='body')
    pt.line(vb(0.44)[2:-8], 0.9, '#8fd08a', prof=even, clip='body', alpha=0.8)
    v0, v1 = 0.52, 0.84
    for i in range(0, n - 8, 5):
        j = i + 5
        q = [P[i] - N[i] * w[i] * v0, P[j] - N[j] * w[j] * v0, P[j + 3] - N[j + 3] * w[j + 3] * v1,
             P[i + 3] - N[i + 3] * w[i + 3] * v1]
        red = (i // 5) % 2
        pt.fill(q, '#d4472a' if red else '#efe9d8', rough=0.12, clip='body', var=0.05)
        # 마디마다 그늘 획 (꼬인 느낌)
        pt.line([q[1], q[2]], max(0.6, w[i] * 0.03), '#7a1a12' if red else '#b9ad94', prof=even, clip='body',
                alpha=0.9)
    pt.line(vb(v0)[2:-8], 1.0, '#4a120c', prof=even, clip='body')
    pt.line(vb(v1)[2:-8], 1.0, '#4a120c', prof=even, clip='body')

    # 비늘: 꼬리 -> 머리 순 (머리 쪽 비늘이 위로 덮임), 흰 테 호는 꼬리 쪽
    rows = [(-0.40, 0), (-0.12, 1), (0.16, 0), (0.44, 1), (0.72, 0), (0.98, 1)]
    step = 8
    idx = list(range(4, n - 6, step))
    for ii in reversed(idx):
        for v, off in rows:
            i = min(n - 1, ii + off * step // 2)
            r = w[i] * 0.21
            if r < 2.0:
                continue
            c = P[i] + N[i] * w[i] * v
            ang = math.degrees(math.atan2(T[i][1], T[i][0]))
            sc = circ(c, r * 1.12, 22)
            pt.fill(sc, '#3f5487', rough=0.15, clip='body', var=0.05, gran=0.05)
            # 밝은 덧칠: 꼬리 쪽으로 치우친 초승달
            lc = c + T[i] * r * 0.25
            pt.fill(circ(lc, r * 0.82, 18), '#7f97c8', rough=0.2, clip='body', var=0.06, alpha=0.95)
            pt.fill(circ(lc + T[i] * r * 0.2, r * 0.45, 14), '#a9bbdf', rough=0.25, clip='body', alpha=0.8)
            # 흰 테: 꼬리 쪽 반원 호
            rim = arc(c, r * 1.02, ang - 95, ang + 95, 14)
            pt.line(rim, max(0.75, r * 0.13), 'white', prof=lambda m: press(m, 0.3, 0.4, 0.2, 0.15), clip='body',
                    rough=0.2)
    # 등줄: 초록 띠 + 흰 선
    pt.line(P[2:-8] + N[2:-8] * (w[2:-8] * 0.93)[:, None], 1.0, '#2f9358',
            prof=lambda m: np.interp(np.linspace(0, 1, m), [0, 1], [4.2, 1.0]), clip='body')
    # 몸 테: 먹선 (굵기 흔들림) + 안쪽 흰 선
    for side in (back, belly):
        pt.outline(side[:-2], 1.25, 'ink', closed=False, seg_len=110)
    pt.outline(belly[:-6] + N[:-6] * 3.0, 0.9, 'white', closed=False, seg_len=80, alpha=0.8)

    # -- 가까운 다리


    # -- 꼬리 끝 털 (불꽃 갈기 다발)
    tb = P[-6]
    flame_tufts(pt, [(tuple(tb), (tb[0] + 70, tb[1] + 10), 15, -0.3, 0.4),
                     (tuple(tb), (tb[0] + 40, tb[1] + 60), 13, 0.3, -0.3),
                     (tuple(tb), (tb[0] + 76, tb[1] + 46), 12, 0.2, 0.3)],
                ('#8fd08a', '#2f9358', '#165034'))

    # -- 머리
    draw_dragon_head(pt, Xf((566, 236), 1.3))


def draw_leg(pt, hip, knee, foot, far=False, ang=0.0):
    base = '#26365f' if far else '#33497e'
    lite = '#5d76aa' if far else '#7f97c8'
    path = spline([hip, knee, foot], 10)
    wl = np.linspace(27, 14, len(path))
    poly = ribbon_poly(path, wl)
    pt.fill(poly, base, rough=0.3)
    pt.fill(ribbon_poly(path, wl * 0.55), lite, rough=0.4, alpha=0.8, brush=0)
    # 다리 비늘 마디 (가로 흰 호)
    N, T = normals(path)
    for i in range(4, len(path) - 3, 4):
        c = path[i]
        a = math.degrees(math.atan2(T[i][1], T[i][0]))
        pt.line(arc(c, wl[i] * 0.85, a - 70, a + 70, 10), 0.8, 'white', prof=even, alpha=0.8)
    pt.outline(poly, 1.1, 'ink', seg_len=80)
    # 팔꿈치 불꽃 털 (주홍)
    kn = np.array(knee)
    dk = np.array(knee) - np.array(hip)
    dk = dk / np.hypot(*dk)
    tipd = np.array([-dk[1], dk[0]]) * (1 if not far else -1)
    flame_tufts(pt, [(tuple(kn), tuple(kn - dk * 30 + tipd * 34), 10, 0.25, 0.4),
                     (tuple(kn - dk * 6), tuple(kn - dk * 50 + tipd * 16), 8, 0.2, 0.4)],
                ('#f4c86a', '#e2603a', '#8e2a1b'), lines=2)
    # 발: 발톱 넷이 부챗살
    X = Xf(foot, 1.0, ang)
    toes = [((0, 0), (16, -12), (30, -22)), ((0, 0), (20, -3), (36, -4)), ((0, 0), (18, 8), (31, 16)),
            ((-2, 2), (-6, 16), (-2, 28))]
    X = Xf(foot, 1.35, ang)
    pt.fill(X(circ((0, 0), 11, 20)), base, rough=0.3)
    claw_foot(pt, X, toes, wtoe=5.5)


def draw_dragon_head(pt, X):
    """머리 (왼쪽을 봄). 국소 좌표: (0,0) = 정수리 근처. 주둥이가 -x 쪽."""
    # 갈기: 머리 뒤로 흩날리는 초록 가닥 (겹겹: 짙은 바탕 다발 -> 밝은 다발 -> 가는 선)
    rng = np.random.default_rng(4)
    for layer, (fam, wd, Ls, cnt) in enumerate(((('#78c477', '#23774a', '#123f2a'), 16, 150, 15),
                                                 (('#c3e3a6', '#2f9358', '#175236'), 11, 120, 13),
                                                 (('#e8f2c8', '#78c477', '#2f9358'), 6, 90, 9))):
        roots = []
        for k in range(cnt):
            f = k / (cnt - 1)
            a = math.radians(-95 + f * 175 + rng.uniform(-5, 5))
            L = Ls * 0.72 * (0.75 + 0.35 * math.sin(f * math.pi)) + rng.uniform(-10, 10)
            b = (34 + math.cos(a) * 14, 8 + math.sin(a) * 26)
            tip = (b[0] + math.cos(a) * L + 30, b[1] + math.sin(a) * L * 0.8 + 10)
            roots.append((X([b])[0], X([tip])[0], X.w(wd), rng.uniform(0.15, 0.35) * (1 if k % 2 else -1), 0.55))
        flame_tufts(pt, roots, fam, lines=3 if layer < 2 else 2, white=layer == 2, ink=layer == 0)
    # 뿔 (사슴뿔, 뒤 · 위로): 상아색, 짙은 테, 가지 둘
    for o, sc in (((14, -34), 1.0), ((-4, -40), 0.82)):
        main = spline([o, (o[0] + 30 * sc, o[1] - 40 * sc), (o[0] + 80 * sc, o[1] - 72 * sc),
                       (o[0] + 132 * sc, o[1] - 84 * sc)], 8)
        pr = lambda n: np.linspace(1, 0.3, n)
        pt.line(X(main), X.w(11 * sc), '#4a3a24', prof=pr, rough=0.2)
        pt.line(X(main), X.w(8.5 * sc), '#e9dfc4', prof=pr, rough=0.3)
        pt.line(X(main + [2, 2]), X.w(3 * sc), '#b9a57c', prof=pr, rough=0.3, alpha=0.8)
        for f, d in ((0.38, (36, -34)), (0.66, (30, -50))):
            i = int(len(main) * f)
            br = spline([main[i], main[i] + np.array(d) * sc * 0.55, main[i] + np.array(d) * sc], 6)
            pt.line(X(br), X.w(8 * sc), '#4a3a24', prof=lambda n: np.linspace(1, 0.3, n), rough=0.2)
            pt.line(X(br), X.w(5.5 * sc), '#e9dfc4', prof=lambda n: np.linspace(1, 0.25, n), rough=0.3)
        pt.line(X(main - [1.5, 2]), X.w(1.4), '#fffaf0', prof=lambda n: press(n, 0.2, 0.6, 0.1, 0.05), alpha=0.9)

    # 머리 덩어리 (위턱 + 정수리): 주둥이는 길게 뻗다 끝이 들려 붉은 코 말림
    skull = spline([(54, -8), (36, -40), (4, -50), (-36, -42), (-78, -34), (-118, -30), (-150, -36), (-170, -50),
                    (-184, -50), (-190, -34), (-180, -18), (-150, -8), (-110, -2), (-70, 6), (-30, 20), (10, 30),
                    (44, 22)], 6, True)
    # 아래턱: 경첩 (24, 34) 에서 아래로 벌림
    hinge = np.array([24.0, 34.0])
    a = math.radians(-14)
    Rj = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    J = lambda pts: (np.asarray(pts, float) - hinge) @ Rj.T + hinge
    jaw = J(spline([(24, 30), (-20, 32), (-70, 28), (-120, 22), (-156, 24), (-164, 34), (-150, 44), (-110, 46),
                    (-60, 52), (-10, 56), (26, 46)], 6, True))
    # 입 안 (붉은 목구멍)
    mouth = np.vstack([spline([(40, 26), (-30, 18), (-100, 0), (-146, -4)], 6), [(-152, 14)],
                       J(spline([(-146, 26), (-100, 24), (-30, 30), (30, 32)], 6))])
    pt.fill(X(mouth), '#4e0e0a', rough=0.3)
    pt.fill(X(spline([(10, 24), (-60, 16), (-120, 10), (-110, 22), (-40, 30)], 6, True)), '#9a2416', rough=1.0,
            alpha=0.7)
    # 혀 (입 밖으로 말려 나옴)
    tongue = spline([(-20, 30), (-80, 30), (-140, 34), (-186, 30), (-214, 14), (-220, -4), (-208, -10)], 8)
    pt.line(X(tongue), X.w(8), '#c83a22', prof=lambda n: np.linspace(1, 0.25, n), rough=0.3)
    pt.line(X(tongue + [0, -2]), X.w(2.2), '#f2a36c', prof=lambda n: np.linspace(1, 0.1, n), rough=0.3, alpha=0.9)
    # 아래턱 (바탕 -> 밝은 덧칠 -> 흰 선)
    pt.fill(X(jaw), '#2b3e6e', rough=0.3)
    pt.fill(X(J(spline([(10, 36), (-50, 36), (-120, 30), (-150, 34), (-110, 40), (-40, 46)], 6, True))), '#7f97c8',
            alpha=0.85, brush=0)
    for x, l in ((-148, 24), (-46, 20)):          # 아래 송곳니
        q = J([(x - 6, 26), (x + 6, 26), (x + 1, 26 - l)])
        pt.fill(X(q), '#efe9d8', rough=0.15)
        pt.line(X([q[0], q[2]]), X.w(0.6), '#8a8270', prof=even, alpha=0.7)
    for x in (-128, -108, -88, -68, -26):
        pt.fill(X(J([(x - 4, 26), (x + 4, 26), (x, 18)])), '#efe9d8', rough=0.1)
    pt.line(X(J(spline([(16, 40), (-40, 44), (-100, 38), (-150, 36)], 6))), X.w(1.1), 'white', dry=0.3)
    pt.outline(X(jaw), X.w(0.9), 'ink', seg_len=70, alpha=0.85)
    # 위턱 · 머리
    pt.fill(X(skull), '#2b3e6e', rough=0.3)
    pt.fill(X(spline([(34, -30), (0, -40), (-50, -30), (-110, -22), (-160, -36), (-176, -40), (-170, -26),
                      (-120, -12), (-60, -2), (-10, 10), (30, 10)], 6, True)), '#6d86b8', rough=0.6, brush=0)
    pt.fill(X(spline([(20, -30), (-20, -36), (-70, -26), (-120, -20), (-90, -14), (-30, -16), (10, -16)], 6, True)),
            '#a9bbdf', rough=0.8, alpha=0.75)
    # 얼굴 비늘 (작은 흰 테 호, 줄지어)
    for row, (y0, xs) in enumerate(((-24, range(-10, 40, 14)), (-8, range(-24, 34, 14)), (8, range(-6, 30, 14)))):
        for cx in xs:
            pt.line(X(arc((cx + (row % 2) * 6, y0), 6.5, -20, 160, 8)), X.w(0.85), 'white', prof=even, alpha=0.85)
    # 위 송곳니 · 이
    for x, l in ((-142, 30), (-52, 26)):
        q = [(x - 7, -4), (x + 7, -2), (x, -4 + l)]
        pt.fill(X(q), '#efe9d8', rough=0.15)
        pt.line(X([q[0], q[2]]), X.w(0.6), '#8a8270', prof=even, alpha=0.7)
    for x in (-124, -104, -84, -30, -12):
        pt.fill(X([(x - 4, -2), (x + 4, 0), (x, 10)]), '#efe9d8', rough=0.1)
    # 붉은 코 (위로 말린 윗입술 끝) + 흰 콧구멍 소용돌이
    nose = spline([(-150, -40), (-166, -62), (-190, -70), (-212, -58), (-216, -36), (-202, -20), (-182, -16),
                   (-166, -24)], 6, True)
    pt.fill(X(nose), '#a8301c', rough=0.4)
    pt.fill(X(spline([(-160, -46), (-176, -62), (-198, -62), (-206, -46), (-194, -30), (-176, -30)], 6, True)),
            '#d9542e', rough=0.6, brush=0)
    pt.fill(X(spline([(-172, -56), (-190, -60), (-196, -50), (-180, -44)], 6, True)), '#f2a36c', alpha=0.8)
    pt.line(X(spiral((-192, -42), 11, 2, 200, -1.2, 30)), X.w(1.4), 'white', prof=lambda n: press(n, 0.05, 0.6, 0.7, 0.1))
    pt.fill(X(circ((-192, -40), 3.5, 10)), '#3a0c06')
    pt.outline(X(nose), X.w(0.9), 'ink', seg_len=60, alpha=0.85)
    pt.outline(X(skull), X.w(1.0), 'ink', seg_len=80, alpha=0.85)
    # 흰 선 (단청 백선): 윗입술 · 콧등 · 광대 소용돌이 · 눈두덩
    pt.line(X(spline([(-150, -6), (-110, 0), (-70, 8), (-30, 22), (8, 30)], 6)), X.w(1.3), 'white', dry=0.3)
    pt.line(X(spline([(-150, -40), (-112, -34), (-74, -40), (-40, -48), (0, -50)], 6)), X.w(1.1), 'white', dry=0.3)
    pt.line(X(spiral((22, 8), 15, 3, 160, -1.15, 30)), X.w(1.2), 'white', prof=lambda n: press(n, 0.05, 0.6, 0.6, 0.1))
    pt.line(X(spiral((22, 8), 9, 2, 170, -1.0, 20)), X.w(0.8), '#d4472a', prof=even, alpha=0.9)
    # 눈썹: 초록 불꽃 + 흰 눈썹 가시
    flame_tufts(pt, [(tuple(X([(-80, -40)])[0]), tuple(X([(4, -80)])[0]), X.w(12), -0.2, 0.35),
                     (tuple(X([(-60, -42)])[0]), tuple(X([(24, -66)])[0]), X.w(9), -0.2, 0.35)],
                ('#c3e3a6', '#2f9358', '#175236'), lines=2)
    for k in range(5):
        b = (-84 + k * 8, -42)
        pt.line(X(spline([b, (b[0] + 10, b[1] - 14 - k), (b[0] + 24, b[1] - 22 - k * 2)], 4)), X.w(1.4), 'white',
                prof=lambda n: press(n, 0.1, 0.8, 0.7, 0.02))
    eye = spline([(-78, -26), (-62, -38), (-38, -36), (-30, -22), (-54, -16)], 6, True)
    pt.fill(X(eye), '#efe9d8', rough=0.2)
    pt.fill(X(circ((-52, -27), 8, 18)), '#e3a93e', rough=0.1)
    pt.fill(X(circ((-53, -27), 3.4, 12)), '#120c08', rough=0.1)
    pt.fill(X(circ((-50, -30), 1.4, 8)), '#fffaf0')
    pt.outline(X(eye), X.w(1.6), '#8e2a1b', seg_len=40)
    pt.line(X([(-84, -30), (-64, -42), (-34, -40), (-24, -26)]), X.w(1.8), 'ink', smooth=6)
    # 콧등 주름
    for k in range(3):
        x = -100 - k * 14
        pt.line(X(spline([(x, -36), (x - 6, -28), (x - 2, -20)], 4)), X.w(1.0), 'white', prof=even)
    # 볼 지느러미 (흰 · 붉은 가시)
    for k in range(5):
        a = math.radians(20 + k * 18)
        b = (34, 30)
        tip = (b[0] + math.cos(a) * 46, b[1] + math.sin(a) * 40)
        poly, cen = tuft(X([b])[0], X([tip])[0], X.w(6), 0.15, 0.2, 8)
        pt.fill(poly, '#efe9d8', rough=0.2)
        pt.line(cen[:-2], 0.7, '#d4472a', prof=even)
    # 흰 수염 (턱 아래 가닥, 길이 · 휨 제각각, 뒤로 쓸림)
    rng = np.random.default_rng(9)
    for k in range(16):
        f = k / 15
        b = np.array([-128 + f * 150 + rng.uniform(-4, 4), 84 - f * 30])
        L = 26 + rng.uniform(0, 26) + f * 14
        d = np.array([0.45 + f * 0.4, 1.0])
        d = d / np.hypot(*d)
        nn = np.array([-d[1], d[0]])
        hook = rng.uniform(0.25, 0.5) * L
        path = spline([b, b + d * L * 0.5 + nn * 3, b + d * L - nn * 2, b + d * L + d * 6 + nn * hook * 0.5], 5)
        col = ['#efe9d8', '#e0d8c2', '#f6f0e0'][k % 3]
        pt.line(X(path), X.w(3.4 + rng.uniform(-0.6, 0.8)), '#5a5446', prof=lambda n: press(n, 0.05, 0.9, 1, 0.02),
                alpha=0.6)
        pt.line(X(path), X.w(2.6 + rng.uniform(-0.5, 0.6)), col, prof=lambda n: press(n, 0.05, 0.9, 1, 0.02),
                dry=0.2)
    # 긴 수염 (코에서 말려 뒤로)
    for path in ([(-190, -36), (-226, -70), (-232, -120), (-200, -150), (-160, -150)],
                 [(-178, 4), (-224, 30), (-260, 70), (-250, 110), (-220, 120)]):
        P = spline(path, 10)
        pt.line(X(P), X.w(3.2), '#efe9d8', prof=lambda n: press(n, 0.05, 0.85, 0.6, 0.02), rough=0.2, dry=0.25)


# ===================================================================== 털 (민화 털 획)
def hair(pt, poly, flow, cols, n=600, L=16.0, w=0.9, clip=None, seed=1, bend=0.25, alpha=0.9, jit=14):
    """poly 안에 털 획 n 개: 방향 flow(x, y) -> (dx, dy), cols = [(색, 몫)], 길이 L, 굵기 w (설계 단위)."""
    rng = np.random.default_rng(seed)
    P = np.asarray(poly, float)
    x0, y0 = P.min(0)
    x1, y1 = P.max(0)
    pts = np.stack([rng.uniform(x0, x1, n * 4), rng.uniform(y0, y1, n * 4)], 1)
    pts = pts[inside(pts, P)][:n]
    cw = np.array([c[1] for c in cols], float)
    cw /= cw.sum()
    for p in pts:
        d = np.asarray(flow(p[0], p[1]), float)
        d = d / (np.hypot(*d) + 1e-9)
        a = math.radians(rng.uniform(-jit, jit))
        d = np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a)])
        nn = np.array([-d[1], d[0]])
        l = L * rng.uniform(0.6, 1.25)
        b = rng.uniform(-bend, bend) * l
        path = [p, p + d * l * 0.5 + nn * b * 0.6, p + d * l + nn * b]
        col = cols[rng.choice(len(cols), p=cw)][0]
        pt.line(spline(path, 3), w * rng.uniform(0.75, 1.2), col, prof=lambda m: press(m, 0.15, 0.7, 0.4, 0.05),
                clip=clip, alpha=alpha * rng.uniform(0.75, 1), var=0, gran=0, rough=0.1)


def fringe(pt, poly, cols, every=5.0, L=9.0, w=0.8, out=1.0, slant=0.6, seed=2, skip=None, alpha=0.95):
    """윤곽을 따라 털 끝이 삐죽 (out > 0 바깥으로, < 0 안으로). skip(x, y) 참이면 건너뜀."""
    from style_dancheong import _orient
    rng = np.random.default_rng(seed)
    Q = resample(poly, every, True)
    N, T = normals(Q, True)
    o = _orient(Q)
    for i, q in enumerate(Q):
        if skip is not None and skip(q[0], q[1]):
            continue
        nn = N[i] * o * out
        l = L * rng.uniform(0.6, 1.3)
        d = nn + T[i] * slant * rng.uniform(0.6, 1.4)
        d = d / np.hypot(*d)
        p0 = q - nn * l * 0.35
        col = cols[rng.integers(len(cols))]
        pt.line([p0, p0 + d * l * 0.6, p0 + d * l], w * rng.uniform(0.8, 1.2), col,
                prof=lambda m: press(m, 0.1, 0.75, 0.6, 0.02), alpha=alpha, var=0, gran=0, rough=0.1)


def curl(pt, c, r, col, w=1.2, turns=1.4, a0=0.0, alpha=0.9, white=None):
    """민화 털 소용돌이."""
    pt.line(spiral(c, r, r * 0.12, a0, turns, 40), w, col, prof=lambda m: press(m, 0.05, 0.6, 0.7, 0.1),
            alpha=alpha)
    if white:
        pt.line(spiral(c, r * 1.15, r * 0.25, a0 + 20, turns, 40), w * 0.6, white,
                prof=lambda m: press(m, 0.05, 0.6, 0.5, 0.1), alpha=0.8)


def _loc(X, x, y):
    """설계 좌표 -> 국소 좌표."""
    q = np.linalg.solve(X.R, (np.array([x, y]) - X.o) / X.s)
    return q * [X.fx, 1]


def _dir(X, d):
    return X.R @ (np.asarray(d, float) * [X.fx, 1])


# ===================================================================== 황소 (민화 · 십장생)
BULL = dict(base='#b8762e', dark='#6e3c14', deep='#3e200c', light='#e2ae5c', pale='#f0d39a', belly='#e9cc94')


def draw_bull(pt, X, seed=3, tag='bull', dust=True, hair_k=1.0, pal=None):
    """오른쪽으로 머리 숙여 돌진하는 황소. 국소 좌표: 몸길이 ~560, 바닥 y ~230."""
    B = dict(BULL, **(pal or {}))
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    hk = hair_k * X.s ** 2 * 2.2
    if dust:
        cloud(pt, X([(-290, 214)])[0], X.s * 0.95, 'ochre', flip=not X.fx < 0, tail=0.8, rot=0)
        cloud(pt, X([(120, 258)])[0], X.s * 0.7, 'orange', flip=not X.fx < 0, tail=0.6)
    # -- 꼬리 (채찍처럼 위로 휘고 끝에 검은 털 술)
    tail = O([(-236, -84), (-280, -140), (-320, -160), (-352, -140), (-366, -190)], 8)
    pt.line(tail, X.w(7), B['dark'], prof=lambda m: np.linspace(1, 0.45, m))
    pt.line(tail, X.w(4), B['base'], prof=lambda m: np.linspace(1, 0.3, m))
    tb = tail[-6]
    for k in range(9):
        a = -130 + k * 14 + rng.uniform(-5, 5)
        d = _dir(X, (math.cos(math.radians(a)), math.sin(math.radians(a))))
        q = [tb, tb + d * X.w(22) + _dir(X, (-6, 0)) * X.s, tb + d * X.w(40) + _dir(X, (-14, -4)) * X.s]
        pt.line(spline(q, 4), X.w(3.2), B['deep'], prof=lambda m: press(m, 0.1, 0.8, 0.8, 0.02), dry=0.3)
    # -- 다리 · 몸 모양 (국소 좌표). 다리 = 마디 점 + 굵기 (허벅지 굵고 정강이 가늘게)
    def limb(j, ws):
        p = spline(j, 8)
        w = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(ws)), ws)
        return ribbon_poly(p, w), p
    LF = limb([(140, 30), (170, 110), (214, 166), (266, 204), (282, 216)], [52, 32, 16, 12, 11])
    LH = limb([(-190, 0), (-214, 84), (-270, 140), (-320, 196), (-334, 210)], [66, 42, 17, 12, 11])
    FF = limb([(90, 50), (92, 130), (70, 190), (52, 226)], [36, 22, 13, 11])
    FH = limb([(-120, 30), (-120, 120), (-140, 180), (-136, 228)], [46, 22, 13, 11])
    torso_l = spline([(-250, -40), (-226, -90), (-140, -100), (-40, -116), (40, -156), (100, -194), (170, -190),
                      (230, -152), (264, -80), (274, -10), (246, 54), (196, 90), (124, 112), (40, 110), (-50, 98),
                      (-140, 82), (-210, 62), (-250, 14)], 6, True)
    # 먼 다리 (어둡게, 몸 뒤)
    for poly_l, path in (FF, FH):
        lp = X(poly_l)
        pt.fill(lp, B['dark'], rough=0.4)
        pt.fill(lp, B['deep'], alpha=0.4, rough=1.5, brush=90)
        hair(pt, lp, lambda x, y: _dir(X, (0.2, 1.0)), [(B['deep'], 3), (B['base'], 1)], n=int(60 * hk),
             L=X.w(9), w=X.w(0.7), seed=seed + 31)
        pt.outline(lp, X.w(0.8), B['deep'], seg_len=60)
    hoof(pt, X, FF[1], B)
    hoof(pt, X, FH[1], B)
    # -- 몸 (몸통 + 가까운 다리 둘 한 덩어리)
    body = X(torso_l)
    parts = [body, X(LF[0]), X(LH[0])]
    tb_ = tag + '_b'
    pt.mask(body, tb_, rough=0.3)
    pt.mask(parts[1], add=tb_, name=tb_)
    pt.mask(parts[2], add=tb_, name=tb_)
    for q in parts:
        pt.fill(q, B['base'], rough=0.4, var=0.1)
    # 휘: 등 · 배 그늘, 옆구리 밝게 (붓으로 덧칠)
    pt.fill(S([(-250, -70), (-180, -100), (20, -140), (110, -182), (220, -140), (170, -136), (40, -112),
               (-120, -90), (-240, -50)]), B['dark'], alpha=0.55, clip=tb_, rough=3, brush=0)
    pt.fill(S([(-200, -50), (-100, -74), (20, -84), (130, -120), (200, -70), (150, 10), (20, 40), (-140, 20)]),
            B['light'], alpha=0.55, clip=tb_, rough=4, brush=0)
    pt.fill(S([(-190, 60), (-50, 76), (100, 86), (200, 72), (150, 116), (-60, 104), (-210, 80)]),
            B['dark'], alpha=0.5, clip=tb_, rough=3, brush=0)
    for poly_l, path in (LF, LH):
        pt.fill(X(ribbon_poly(path[len(path) // 3:], 9)), B['dark'], alpha=0.45, clip=tb_, rough=2, brush=60)
    # 목 · 가슴 주름 (늘어진 턱밑살)
    for k in range(4):
        x = 192 + k * 14
        pt.line(O([(x, -80 + k * 12), (x - 10, -20 + k * 8), (x - 26, 40 + k * 2)], 4), X.w(1.2), B['dark'],
                alpha=0.8)
    hair(pt, body, lambda x, y: _flow_bull(X, x, y),
         [(B['deep'], 3), (B['dark'], 4), (B['light'], 3), (B['pale'], 1.2)],
         n=int(700 * hk), L=X.w(15), w=X.w(0.85), clip=tb_, seed=seed)
    for poly_l, path in (LF, LH):
        hair(pt, X(poly_l), lambda x, y: _dir(X, (0.25, 1.0)), [(B['deep'], 3), (B['light'], 2), (B['dark'], 2)],
             n=int(180 * hk), L=X.w(11), w=X.w(0.8), clip=tb_, seed=seed + 5)
    # 어깨 · 엉덩이 털 소용돌이 (민화)
    for c, r in (((130, -90), 28), ((-180, -40), 30)):
        curl(pt, X([c])[0], X.w(r), B['deep'], X.w(1.6), 1.5 * X.fx, 30, white=B['pale'])
    fringe(pt, body, [B['dark'], B['deep'], B['base']], every=X.w(5), L=X.w(9), w=X.w(0.9), out=1.0,
           slant=0.8 * X.fx, seed=seed + 1)
    blob_outline(pt, parts, X.w(0.9), B['deep'], seg_len=55, alpha=0.85)
    hoof(pt, X, LF[1], B)
    hoof(pt, X, LH[1], B)
    # -- 머리 (숙여서 앞을 봄): 머리 쪽 좌표는 (14, 46) 만큼 아래로 옮긴 Xh
    X0 = X
    X = Xf(X0([(14, 46)])[0], X0.s, math.degrees(math.atan2(X0.R[1, 0], X0.R[0, 0])), X0.fx < 0)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    # 먼 뿔 (머리 뒤에서 위로 솟음)
    hornf = O([(244, -124), (230, -166), (240, -204), (272, -228), (302, -228)], 8)
    pt.line(hornf, X.w(12), '#4a3a24', prof=lambda m: np.linspace(1, 0.12, m))
    pt.line(hornf, X.w(9), '#c9bb96', prof=lambda m: np.linspace(1, 0.1, m))
    head = S([(222, -112), (240, -134), (290, -132), (326, -96), (350, -40), (370, 10), (380, 50), (370, 80),
              (332, 88), (286, 64), (244, 20), (220, -40)])
    th = tag + '_h'
    pt.mask(head, th)
    pt.fill(head, B['base'], rough=0.4)
    pt.fill(S([(282, -120), (322, -90), (348, -26), (366, 30), (338, 20), (300, -40), (270, -90)]), B['light'],
            alpha=0.6, clip=th, rough=2)
    hair(pt, head, lambda x, y: _dir(X, (0.5, 1.0)), [(B['deep'], 3), (B['dark'], 2), (B['pale'], 1)],
         n=int(160 * hk), L=X.w(9), w=X.w(0.7), clip=th, seed=seed + 9)
    curl(pt, X([(318, -84)])[0], X.w(15), B['deep'], X.w(1.3), 1.3 * X.fx, 0, white=B['pale'])
    muz = S([(330, 30), (366, 30), (382, 56), (376, 84), (340, 90), (316, 64)])
    pt.fill(muz, '#6e5048', rough=0.4, clip=th)
    pt.fill(S([(338, 36), (364, 38), (374, 56), (346, 54)]), '#9a7a6c', alpha=0.85, clip=th)
    pt.fill(S([(356, 50), (372, 50), (374, 62), (360, 64)]), '#2a1a16')
    pt.line(O([(334, 72), (356, 80), (372, 78)], 4), X.w(1.4), '#4a2a22', alpha=0.9)
    pt.outline(muz, X.w(0.8), '#4a2a22', seg_len=40, alpha=0.7)
    # 코뚜레 (나무 고리) + 붉은 굴레 줄
    ring = X(arc((360, 88), 15, -40, 250, 30))
    pt.line(ring, X.w(4), '#4a3220', prof=even)
    pt.line(ring, X.w(2.4), '#c9963a', prof=even)
    for rp in (O([(250, -96), (292, -54), (326, -4), (350, 36)], 6), O([(238, -60), (272, 4), (314, 50), (350, 72)], 6),
               O([(248, -100), (232, -40), (234, 6)], 6)):
        pt.line(rp, X.w(3.6), '#7a1a12', prof=even)
        pt.line(rp, X.w(2.4), '#d4472a', prof=even)
        pt.line(rp, X.w(0.8), '#f2a36c', prof=even, alpha=0.8)
    # 굴레 매듭에 오방 술
    kn = X([(234, 6)])[0]
    for k, c in enumerate(('#d4472a', '#2f9358', '#3d5da8', '#d9a03c')):
        q = X([(234 - 10 + k * 7, 6 + 30), (234 - 14 + k * 8, 6 + 62)])
        pt.line([kn, q[0], q[1]], X.w(2.6), c, prof=lambda m: press(m, 0.1, 0.6, 0.9, 0.2), dry=0.3)
    pt.fill(X(circ((234, 6), 7, 14)), '#d9a03c')
    # 귀
    ear = S([(246, -100), (214, -126), (190, -134), (198, -112), (232, -90)])
    pt.fill(ear, B['dark'], rough=0.3)
    pt.fill(S([(238, -102), (212, -122), (200, -124), (222, -106)]), '#c48a6a', alpha=0.9)
    pt.outline(ear, X.w(0.8), B['deep'], seg_len=40)
    # 눈 (치켜뜬 흰자 · 붉은 테, 사나운 눈썹)
    eye = S([(272, -70), (286, -80), (302, -76), (296, -64), (280, -62)], 5)
    pt.fill(eye, '#efe9d8', rough=0.1)
    pt.fill(X(circ((290, -72), 4.8, 12)), '#1a100a', rough=0.05)
    pt.outline(eye, X.w(1.0), '#8e2a1b', seg_len=30)
    pt.line(O([(264, -82), (282, -94), (306, -88)], 4), X.w(2.2), B['deep'], prof=lambda m: press(m, 0.1, 0.5, 0.4))
    blob_outline(pt, [head, body], X.w(0.9), B['deep'], only=[0], seg_len=50, alpha=0.85)
    fringe(pt, head, [B['dark'], B['deep']], every=X.w(6), L=X.w(6), w=X.w(0.7), slant=0.5, seed=seed + 3,
           alpha=0.7)
    # 콧김
    for k in range(2):
        sp = O([(382, 66 + k * 12), (408, 74 + k * 16), (428, 70 + k * 18), (436, 56 + k * 18), (426, 48 + k * 18)], 6)
        pt.line(sp, X.w(2.0 - k * 0.5), '#efe9d8', prof=lambda m: press(m, 0.1, 0.6, 0.5, 0.05), dry=0.4, alpha=0.85)
    # 가까운 뿔: 앞으로 휘어 위로
    horn = O([(262, -120), (286, -160), (330, -180), (372, -170), (394, -146)], 8)
    up = _dir(X, (0, 3)) * X.s
    pt.line(horn, X.w(15), '#4a3a24', prof=lambda m: np.linspace(1, 0.12, m))
    pt.line(horn, X.w(11.5), '#e2d6b4', prof=lambda m: np.linspace(1, 0.1, m))
    pt.line(horn + up, X.w(3), '#a8946a', prof=lambda m: np.linspace(1, 0.1, m), alpha=0.8)
    N, T = normals(horn)
    for f in (0.12, 0.22, 0.32):
        i = int(len(horn) * f)
        pt.line([horn[i] + N[i] * X.w(9), horn[i] - N[i] * X.w(9)], X.w(0.9), '#8a7a5a', prof=even)
    pt.line(horn - up, X.w(1.2), '#fffaf0', prof=lambda m: press(m, 0.2, 0.6, 0.1, 0.05))


def hoof(pt, X, path, B):
    """다리 끝 (국소 path) 에 갈라진 검은 굽."""
    e = path[-1]
    d = path[-1] - path[-4]
    d = d / (np.hypot(*d) + 1e-9)
    n = np.array([-d[1], d[0]])
    q = [e - d * 4 + n * 12, e + d * 14 + n * 14, e + d * 18 - n * 10, e - d * 2 - n * 12]
    hp = X(spline(q, 4, True))
    pt.fill(hp, '#1c140e', rough=0.3)
    pt.line(X([e - d * 2, e + d * 16]), X.w(1.0), '#6a5a48', alpha=0.8)
    pt.line(X([e - d * 4 + n * 10, e - d * 2 - n * 10]), X.w(1.0), '#efe9d8', alpha=0.6)


def _flow_bull(X, x, y):
    loc = _loc(X, x, y)
    d = (-1.0, 0.18 + 0.004 * max(loc[1], -60))
    if loc[0] > 150:
        d = (-0.4, 1.0)           # 목 · 가슴: 아래로
    return _dir(X, d)


# ===================================================================== 늑대 (민화)
WOLF = dict(base='#6e7a8a', dark='#38414f', deep='#1b2029', light='#a7b2c0', pale='#e2e4e2', cream='#d6cdb6')


def grass(pt, c, s=1.0, seed=1, cols=('#78c477', '#2f9358', '#175236')):
    """민화 풀 포기: 가는 잎이 부챗살로 (진한 잎 위에 밝은 잎)."""
    rng = np.random.default_rng(seed)
    for layer, col in enumerate((cols[2], cols[1], cols[0])):
        for k in range(7 - layer * 2):
            a = math.radians(-90 + rng.uniform(-55, 55))
            L = s * rng.uniform(30, 60) * (1 - layer * 0.18)
            b = np.array(c) + [rng.uniform(-8, 8) * s, 0]
            tip = b + [math.cos(a) * L, math.sin(a) * L]
            mid = (b + tip) / 2 + [rng.uniform(-10, 10) * s, 0]
            pt.line(spline([b, mid, tip], 5), s * (3.4 - layer * 0.7), col, prof=lambda m: press(m, 0.05, 0.9, 1, 0.02))


def draw_wolf(pt, X, seed=11):
    """오른쪽을 보고 머리 낮춰 으르렁대며 다가오는 늑대. 국소 좌표: 바닥 y ~205."""
    W = WOLF
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))

    def limb(j, ws):
        p = spline(j, 8)
        w = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(ws)), ws)
        return ribbon_poly(p, w), p

    # -- 붉은 해 · 구름 · 풀 (민화 배경, 오방색)
    sun = X([(300, -180)])[0]
    pt.fill(circ(sun, X.w(34), 48), '#c8381f', rough=0.4)
    pt.fill(circ(sun + [-4, -4], X.w(26), 40), '#e0542e', rough=0.6, alpha=0.8, brush=30)
    pt.outline(circ(sun, X.w(34), 48), X.w(1.2), 'white', seg_len=40)
    cloud(pt, X([(170, -176)])[0], X.s * 0.8, 'blue', flip=True, tail=0.8)
    cloud(pt, X([(-230, -150)])[0], X.s * 0.72, 'green', flip=False, tail=0.7)
    # -- 꼬리 (덥수룩, 아래 뒤로 늘어짐)
    tail_p = spline([(-214, -46), (-262, -36), (-300, -6), (-322, 34), (-330, 70)], 8)
    tw = np.interp(np.linspace(0, 1, len(tail_p)), [0, 0.35, 0.75, 1], [18, 30, 26, 6])
    tail = X(ribbon_poly(tail_p, tw))
    pt.fill(tail, W['dark'], rough=0.8)
    pt.fill(X(ribbon_poly(tail_p, tw * 0.6)), W['base'], rough=1.2, alpha=0.7)
    hair(pt, tail, lambda x, y: _dir(X, _tail_dir(X, x, y, tail_p)),
         [(W['deep'], 3), (W['light'], 2), (W['dark'], 2), (W['pale'], 0.6)], n=int(260 * X.s ** 2 * 2.2),
         L=X.w(18), w=X.w(0.9), seed=seed + 1)
    fringe(pt, tail, [W['deep'], W['dark'], W['light']], every=X.w(3.5), L=X.w(11), w=X.w(0.9), slant=1.2,
           seed=seed + 2)
    pt.fill(X(ribbon_poly(tail_p[-8:], tw[-8:] * 0.8)), W['deep'], alpha=0.9, rough=0.8)
    # -- 다리
    LF = limb([(140, 30), (168, 96), (196, 146), (228, 176), (250, 186)], [32, 20, 11, 9, 8])
    LH = limb([(-168, -4), (-176, 76), (-214, 128), (-220, 186), (-204, 200)], [46, 30, 12, 9, 8])
    FF = limb([(90, 30), (96, 108), (98, 168), (110, 200)], [28, 15, 10, 8])
    FH = limb([(-110, 10), (-100, 96), (-128, 146), (-120, 200)], [36, 17, 10, 8])
    for poly_l, path in (FF, FH):
        lp = X(poly_l)
        pt.fill(lp, W['dark'], rough=0.4)
        hair(pt, lp, lambda x, y: _dir(X, (0.1, 1.0)), [(W['deep'], 3), (W['base'], 1)], n=int(50 * X.s ** 2 * 2.2),
             L=X.w(8), w=X.w(0.7), seed=seed + 3)
        pt.outline(lp, X.w(0.8), W['deep'], seg_len=60)
        paw(pt, X, path, W, far=True)
    # -- 몸통
    torso_l = spline([(-226, -36), (-200, -72), (-120, -80), (-20, -84), (60, -96), (130, -104), (180, -86),
                      (206, -44), (212, 8), (186, 50), (126, 68), (50, 56), (-30, 36), (-110, 38), (-180, 30),
                      (-228, 2)], 6, True)
    body = X(torso_l)
    parts = [body, X(LF[0]), X(LH[0])]
    tb = 'wolf_b'
    pt.mask(body, tb, rough=0.3)
    pt.mask(parts[1], add=tb, name=tb)
    pt.mask(parts[2], add=tb, name=tb)
    for q in parts:
        pt.fill(q, W['base'], rough=0.4, var=0.1)
    # 휘: 검푸른 등 안장, 밝은 옆구리, 크림색 배 · 가슴
    pt.fill(S([(-230, -60), (-160, -84), (0, -92), (120, -110), (190, -80), (150, -70), (40, -60), (-80, -50),
               (-200, -30)]), W['deep'], alpha=0.7, clip=tb, rough=3, brush=0)
    pt.fill(S([(-180, -30), (-80, -40), (40, -40), (150, -50), (180, 0), (100, 30), (-40, 20), (-160, 10)]),
            W['light'], alpha=0.45, clip=tb, rough=4, brush=0)
    pt.fill(S([(130, -10), (200, -20), (210, 20), (180, 56), (120, 70), (60, 56), (100, 30)]), W['cream'],
            alpha=0.85, clip=tb, rough=3)
    pt.fill(S([(-110, 30), (-30, 30), (40, 50), (-30, 44), (-120, 44)]), W['cream'], alpha=0.6, clip=tb, rough=2)
    for poly_l, path in (LF, LH):
        pt.fill(X(ribbon_poly(path[len(path) // 2:], 6)), W['light'], alpha=0.4, clip=tb, rough=1.5)
    hair(pt, body, lambda x, y: _flow_wolf(X, x, y), [(W['deep'], 4), (W['dark'], 3), (W['light'], 3),
                                                       (W['pale'], 1.5)],
         n=int(900 * X.s ** 2 * 2.2), L=X.w(16), w=X.w(0.8), clip=tb, seed=seed)
    for poly_l, path in (LF, LH):
        hair(pt, X(poly_l), lambda x, y: _dir(X, (0.15, 1.0)), [(W['deep'], 3), (W['light'], 2), (W['dark'], 2)],
             n=int(160 * X.s ** 2 * 2.2), L=X.w(10), w=X.w(0.75), clip=tb, seed=seed + 5)
    # 어깨 · 엉덩이 털 소용돌이 (민화)
    for c, r in (((110, -50), 22), ((-160, -34), 26)):
        curl(pt, X([c])[0], X.w(r), W['deep'], X.w(1.4), 1.4 * X.fx, 20, white=W['pale'])
    # 목 갈기: 목덜미 · 가슴에 길게 곤두선 털 (바깥으로)
    ruff = S([(150, -104), (196, -96), (222, -50), (226, 10), (200, 50), (170, 40), (180, -40)])
    fringe(pt, body, [W['deep'], W['dark'], W['base'], W['light']], every=X.w(3.2), L=X.w(11), w=X.w(0.85),
           slant=-0.9 * X.fx, seed=seed + 7)
    fringe(pt, ruff, [W['deep'], W['dark'], W['cream']], every=X.w(3), L=X.w(18), w=X.w(1.0), slant=-1.0 * X.fx,
           seed=seed + 8)
    blob_outline(pt, parts, X.w(0.8), W['deep'], seg_len=55, alpha=0.8)
    paw(pt, X, LF[1], W)
    paw(pt, X, LH[1], W)
    # -- 머리 (낮추고 앞으로, 긴 주둥이 · 곧은 귀)
    ear_far = S([(184, -84), (180, -150), (206, -92)])
    pt.fill(ear_far, W['deep'], rough=0.3)
    head = S([(186, -84), (222, -100), (260, -92), (284, -76), (330, -62), (356, -54), (362, -44), (354, -34),
              (330, -30), (300, -22), (264, -6), (226, 6), (198, -16)])
    th = 'wolf_h'
    pt.mask(head, th)
    # 아래턱 (벌림) + 입 안
    mouth = S([(296, -26), (352, -34), (344, -14), (300, -8)])
    pt.fill(mouth, '#6a1810', rough=0.2)
    jaw = S([(262, -6), (300, -18), (344, -12), (342, -2), (300, 6), (262, 10)])
    pt.fill(jaw, W['cream'], rough=0.3)
    hair(pt, jaw, lambda x, y: _dir(X, (-1, 0.3)), [(W['dark'], 2), (W['light'], 1)], n=int(30 * X.s ** 2 * 2.2),
         L=X.w(6), w=X.w(0.6), seed=seed + 9)
    pt.outline(jaw, X.w(0.8), W['deep'], seg_len=40)
    # 혀 · 이빨
    pt.line(O([(300, -14), (322, -14), (338, -8), (344, 2)], 4), X.w(3.2), '#d4472a', prof=lambda m: np.linspace(1, 0.4, m))
    for x0 in (306, 318, 330, 340):
        pt.fill(X([(x0 - 3, -28), (x0 + 3, -28), (x0, -20)]), '#efe9d8', rough=0.1)
    pt.fill(X([(334, -30), (341, -30), (338, -16)]), '#efe9d8', rough=0.1)
    pt.fill(X([(326, -8), (332, -8), (330, -20)]), '#efe9d8', rough=0.1)
    pt.fill(head, W['base'], rough=0.4)
    pt.fill(S([(186, -84), (222, -100), (260, -92), (284, -76), (250, -74), (210, -70)]), W['deep'], alpha=0.65,
            clip=th, rough=2)
    pt.fill(S([(250, -50), (300, -40), (350, -44), (330, -32), (290, -24), (250, -30)]), W['pale'], alpha=0.8,
            clip=th, rough=1.5)
    pt.fill(S([(210, -30), (250, -24), (262, -6), (226, 6), (204, -10)]), W['cream'], alpha=0.8, clip=th, rough=2)
    hair(pt, head, lambda x, y: _dir(X, (-1.0, 0.15)), [(W['deep'], 3), (W['dark'], 2), (W['pale'], 1.2)],
         n=int(160 * X.s ** 2 * 2.2), L=X.w(8), w=X.w(0.6), clip=th, seed=seed + 10)
    # 코 · 주둥이 주름 (으르렁)
    pt.fill(S([(346, -58), (362, -52), (364, -42), (352, -42)]), '#141010', rough=0.2)
    for k in range(3):
        x = 296 + k * 12
        pt.line(O([(x, -70 + k * 2), (x + 6, -62 + k * 2), (x + 2, -54 + k * 2)], 3), X.w(1.0), W['deep'],
                alpha=0.9)
    # 눈 (가늘고 치켜 올라간 노란 눈, 짙은 눈두덩)
    eye = S([(250, -72), (264, -80), (280, -78), (270, -70)], 5)
    pt.fill(eye, '#e3b13e', rough=0.1)
    pt.fill(X(circ((266, -75), 2.6, 10)), '#120c08')
    pt.outline(eye, X.w(1.1), '#120c08', seg_len=30)
    pt.line(O([(240, -76), (258, -88), (284, -84)], 4), X.w(2.0), W['deep'], prof=lambda m: press(m, 0.1, 0.5, 0.4))
    pt.line(O([(244, -66), (262, -64), (282, -70)], 4), X.w(0.8), W['pale'], alpha=0.8)
    # 볼 갈기 (뺨 털이 뒤로 삐침)
    cheek = S([(200, -40), (236, -32), (250, -10), (226, 8), (196, -6)])
    fringe(pt, cheek, [W['pale'], W['cream'], W['light']], every=X.w(3), L=X.w(12), w=X.w(0.8), slant=-1.2 * X.fx,
           seed=seed + 11, skip=lambda x, y: _loc(X, x, y)[0] > 236)
    blob_outline(pt, [head, body], X.w(0.8), W['deep'], only=[0], seg_len=50, alpha=0.85)
    # 귀 (곧게 선 뾰족 귀, 안은 밝은 털)
    ear = S([(210, -88), (224, -162), (250, -90)])
    pt.fill(ear, W['dark'], rough=0.3)
    pt.fill(S([(219, -94), (226, -146), (240, -96)]), '#c9a896', alpha=0.9, rough=0.3)
    pt.line(O([(212, -92), (222, -150)], 3), X.w(1.1), W['pale'], dry=0.3)
    fringe(pt, S([(219, -94), (226, -146), (240, -96)]), [W['pale']], every=X.w(3), L=X.w(7), w=X.w(0.6), out=-1,
           slant=0.3, seed=seed + 12)
    pt.outline(ear, X.w(0.9), W['deep'], seg_len=40)
    # 풀 (앞)
    for c, sd in (((-260, 206), 1), ((30, 210), 2), ((280, 200), 3)):
        grass(pt, X([c])[0], X.s, seed + sd)


def paw(pt, X, path, W, far=False):
    e = path[-1]
    d = path[-1] - path[-4]
    d = d / (np.hypot(*d) + 1e-9)
    f = np.array([1.0, 0.0])
    pp = X(spline([e - f * 10 + [0, -6], e + f * 14 + [0, -4], e + f * 18 + [0, 6], e - f * 10 + [0, 6]], 4, True))
    pt.fill(pp, W['deep'] if far else W['dark'], rough=0.3)
    for k in range(3):
        c = e + f * (6 + k * 5) + [0, 6]
        pt.line(X([c, c + [4, 3]]), X.w(1.0), '#e8e2d2', prof=lambda m: np.linspace(1, 0.1, m))


def _tail_dir(X, x, y, tail_p):
    loc = _loc(X, x, y)
    i = int(np.argmin(np.hypot(*(tail_p - loc).T)))
    j = min(i + 3, len(tail_p) - 1)
    d = tail_p[j] - tail_p[max(i - 3, 0)]
    return d


def _flow_wolf(X, x, y):
    loc = _loc(X, x, y)
    d = (-1.0, 0.12 + 0.004 * max(loc[1], -40))
    if loc[0] > 150:
        d = (-0.6, 0.8)
    return _dir(X, d)


# ===================================================================== 권총 (단청을 칠한 조선 총)
BR = dict(dk='#3e2610', base='#8e5c24', mid='#c08a3a', li='#efd08a', glint='#fff6dc')
GD = dict(dk='#5a3c14', base='#c9963a', li='#f2d58a')
HWI = [('#efe9d8', 3), ('#7d9bd6', 4), ('#3d5da8', 5), ('#1f3270', 4), ('#efe9d8', 3), ('#ee8a5c', 4),
       ('#d4472a', 5), ('#8e2a1b', 4), ('#efe9d8', 3), ('#78c477', 4), ('#2f9358', 5), ('#175236', 4)]


def tube(pt, X, x0, x1, yc, r0, r1, cols, n=40, clip=None):
    """옆에서 본 둥근 통을 칠한 띠로: cols = (어둠, 바탕, 중간, 밝음, 반짝). 위가 밝고 아래가 어두움."""
    xs = np.linspace(x0, x1, n)
    r = np.linspace(r0, r1, n)

    def strip(a, b):
        top = np.stack([xs, yc + r * a], 1)
        bot = np.stack([xs, yc + r * b], 1)[::-1]
        return X(np.vstack([top, bot]))
    pt.fill(strip(-1, 1), cols[0], rough=0.25, clip=clip)
    pt.fill(strip(-0.92, 0.55), cols[1], rough=0.4, clip=clip, brush=0)
    pt.fill(strip(-0.8, 0.1), cols[2], rough=0.6, clip=clip, brush=0, alpha=0.9)
    pt.fill(strip(-0.68, -0.32), cols[3], rough=0.6, clip=clip, alpha=0.9)
    pt.line(X(np.stack([xs[2:-3], yc - r[2:-3] * 0.52], 1)), X.w(1.1), cols[4], dry=0.4, clip=clip,
            prof=lambda m: press(m, 0.2, 0.5, 0.2, 0.05))
    return strip(-1, 1)


def ring(pt, X, x, yc, r, w, cols=None):
    """통에 두른 마디 고리 (조금 튀어나옴)."""
    c = cols or GD
    q = X([(x - w, yc - r), (x + w, yc - r), (x + w, yc + r), (x - w, yc + r)])
    pt.fill(q, c['dk'], rough=0.3)
    pt.fill(X([(x - w * 0.6, yc - r * 0.92), (x + w * 0.5, yc - r * 0.92), (x + w * 0.5, yc + r * 0.5),
               (x - w * 0.6, yc + r * 0.5)]), c['base'], rough=0.3)
    pt.line(X([(x - w * 0.2, yc - r * 0.85), (x - w * 0.2, yc + r * 0.2)]), X.w(w * 0.25), c['li'], dry=0.3)
    pt.outline(q, X.w(0.8), '#1a1008', seg_len=40, alpha=0.8)


def hwi_band(pt, X, x0, yc_top, yc_bot, flip=False, clip=None, seq=HWI):
    """머리초 휘: 색 띠를 밝음 -> 어둠 으로 줄지어 (세로 띠)."""
    x = x0
    for col, wd in (seq[::-1] if flip else seq):
        q = X([(x, yc_top), (x + wd, yc_top), (x + wd, yc_bot), (x, yc_bot)])
        pt.fill(q, col, rough=0.3, clip=clip, var=0.06)
        x += wd
    return x


def lotus(pt, c, r, rot=0.0, cols=('#f6c9b8', '#e0543a', '#8e2a1b')):
    """연화 (연꽃 머리초): 꽃잎 여덟 · 흰 테 · 노란 가운데."""
    for layer, (rr, k0) in enumerate(((1.0, 0.0), (0.68, 22.5))):
        for k in range(8):
            a = math.radians(rot + k0 + k * 45)
            d = np.array([math.cos(a), math.sin(a)])
            nn = np.array([-d[1], d[0]])
            tip = c + d * r * rr
            base = c + d * r * 0.2
            pet = spline([base + nn * r * 0.16 * rr, c + d * r * 0.62 * rr + nn * r * 0.26 * rr, tip,
                          c + d * r * 0.62 * rr - nn * r * 0.26 * rr, base - nn * r * 0.16 * rr], 5, True)
            pt.fill(pet, cols[2] if layer == 0 else cols[1], rough=0.2)
            pt.fill(spline([base, c + d * r * 0.55 * rr + nn * r * 0.14 * rr, tip - d * r * 0.12,
                            c + d * r * 0.55 * rr - nn * r * 0.14 * rr], 5, True), cols[0 if layer else 1],
                    rough=0.2, alpha=0.9)
            pt.outline(pet, r * 0.04 + 0.5, '#efe9d8', seg_len=80, alpha=0.9)
    pt.fill(circ(c, r * 0.24, 20), '#e3a93e', rough=0.2)
    pt.fill(circ(c, r * 0.12, 14), '#8e5a1a', rough=0.2)
    for k in range(10):
        a = math.radians(k * 36)
        pt.fill(circ(c + np.array([math.cos(a), math.sin(a)]) * r * 0.18, r * 0.035, 8), '#f4e6b0')


def draw_pistol(pt, X):
    """오른쪽을 보는 권총. 국소 좌표: 총열 y -40, 손잡이는 왼쪽 아래로, 술은 손잡이 끝에 매달림."""
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    Y = -40
    # -- 술 (매듭 + 늘어진 붉은 술): 맨 뒤
    knot = np.array([-206.0, 192.0])
    cord = O([(-210, 166), (-214, 182), (-206, 196)], 4)
    pt.line(cord, X.w(3.5), '#7a1a12', prof=even)
    # 매듭 (국화 매듭: 고리 넷)
    for k in range(4):
        a = math.radians(45 + k * 90)
        c = knot + np.array([math.cos(a), math.sin(a)]) * 9
        pt.fill(X(circ(c, 7.5, 16)), '#3d5da8' if k % 2 else '#d4472a', rough=0.3)
        pt.line(X(arc(c, 5, 200, 340, 8)), X.w(1.0), '#efe9d8', prof=even, alpha=0.8)
    pt.fill(X(circ(knot, 6, 14)), '#e3a93e', rough=0.2)
    # 술 가닥
    rng = np.random.default_rng(5)
    top = knot + [0, 12]
    pt.fill(S([top + [-9, 0], top + [9, 0], top + [8, 14], top + [-8, 14]]), '#d9a03c', rough=0.3)
    for k in range(26):
        x = -12 + k * 0.95 + rng.uniform(-0.6, 0.6)
        b = top + [x * 0.6, 14]
        e = top + [x * 1.25 + rng.uniform(-3, 3), 14 + rng.uniform(62, 76)]
        m = (b + e) / 2 + [rng.uniform(-3, 3), 0]
        col = ['#8e2a1b', '#d4472a', '#e2603a', '#d4472a'][k % 4]
        pt.line(O([b, m, e], 4), X.w(1.5), col, prof=lambda n: press(n, 0.02, 0.4, 1, 0.3), rough=0.2)
    pt.line(O([top + [-10, 18], top + [10, 18]], 2), X.w(2.2), '#e3a93e', prof=even)
    # -- 꽂을대 (총열 아래 나무 막대)
    pt.line(X([(-10, Y + 46), (352, Y + 46)]), X.w(4.6), '#4a2a14', prof=even)
    pt.line(X([(-10, Y + 45), (352, Y + 45)]), X.w(2.8), '#9c6a3a', prof=even)
    pt.fill(S([(346, Y + 40), (360, Y + 40), (362, Y + 52), (346, Y + 52)]), GD['base'], rough=0.2)
    # -- 앞 나무 (총열 받침): 붉은 옻칠 + 끝 초록 띠
    fore = S([(-40, Y - 6), (300, Y - 4), (322, Y + 10), (316, Y + 38), (-40, Y + 40)], 4)
    pt.fill(fore, '#7e2a18', rough=0.3)
    pt.fill(S([(-40, Y + 10), (296, Y + 12), (310, Y + 22), (-40, Y + 26)], 4), '#b4452a', rough=0.5, alpha=0.9,
            brush=0)
    hwi_band(pt, X, 262, Y - 4, Y + 39, seq=[('#efe9d8', 3), ('#78c477', 4), ('#2f9358', 5), ('#175236', 5),
                                             ('#efe9d8', 3)])
    pt.outline(fore, X.w(0.9), '#1a0c08', seg_len=60, alpha=0.85)
    # -- 총열 (청동): 둥근 통 + 마디 고리 + 나팔 총구
    bar = tube(pt, X, -40, 404, Y, 30, 24, (BR['dk'], BR['base'], BR['mid'], BR['li'], BR['glint']))
    mz = S([(396, Y - 30), (428, Y - 38), (436, Y - 34), (436, Y + 34), (428, Y + 38), (396, Y + 30)], 3)
    pt.fill(mz, BR['dk'], rough=0.3)
    pt.fill(S([(400, Y - 26), (428, Y - 33), (430, Y + 6), (400, Y + 6)], 3), BR['mid'], rough=0.3)
    pt.fill(S([(404, Y - 23), (426, Y - 29), (426, Y - 16), (404, Y - 13)], 3), BR['li'], rough=0.3)
    pt.fill(X([(432, Y - 30), (440, Y - 30), (440, Y + 30), (432, Y + 30)]), '#1a1008', rough=0.2)
    pt.outline(mz, X.w(0.9), '#1a1008', seg_len=50)
    for x in (70, 170, 270, 380):
        ring(pt, X, x, Y, 31, 7)
    # 총열 무늬: 넝쿨 (가는 금 선) 사이사이
    for x0 in (90, 190, 290):
        sp = spline([(x0, Y + 8), (x0 + 18, Y - 10), (x0 + 38, Y + 6), (x0 + 58, Y - 10), (x0 + 72, Y + 4)], 6)
        pt.line(X(sp), X.w(1.1), GD['li'], prof=lambda m: press(m, 0.1, 0.4, 0.3, 0.1), alpha=0.85)
        for k in range(2):
            c = sp[int(len(sp) * (0.3 + k * 0.4))]
            pt.line(X(spiral(c, 5, 1, 90, -1.0, 16)), X.w(0.9), GD['li'], prof=even, alpha=0.85)
    pt.outline(bar, X.w(0.9), '#1a1008', seg_len=80, alpha=0.85)
    # 약실 머리초 띠 (단청 휘)
    hwi_band(pt, X, -36, Y - 30, Y + 30)
    pt.line(X([(-38, Y - 30), (16, Y - 30)]), X.w(1.0), '#1a1008', prof=even, alpha=0.8)
    pt.line(X([(-38, Y + 30), (16, Y + 30)]), X.w(1.0), '#1a1008', prof=even, alpha=0.8)
    # 가늠쇠
    pt.fill(X([(404, Y - 30), (412, Y - 42), (418, Y - 30)]), GD['base'], rough=0.1)
    # -- 손잡이 (붉은 옻칠 나무, 단청 무늬)
    grip = S([(-30, Y - 30), (-104, Y - 36), (-150, Y - 20), (-190, 20), (-220, 80), (-236, 130), (-232, 160),
              (-208, 172), (-180, 168), (-168, 140), (-150, 90), (-120, 46), (-84, 22), (-30, 18)], 6)
    pt.mask(grip, 'grip', rough=0.2)
    pt.fill(grip, '#7e2a18', rough=0.3)
    pt.fill(S([(-40, Y - 22), (-104, Y - 26), (-146, Y - 8), (-184, 30), (-212, 86), (-222, 136), (-206, 156),
               (-186, 150), (-172, 112), (-146, 64), (-110, 28), (-40, 8)], 6), '#b4452a', rough=1.0, clip='grip',
            alpha=0.9, brush=60)
    # 가운데 판: 초록 바탕 + 흰 금문 (마름모 격자)
    panel = S([(-148, 0), (-172, 36), (-196, 86), (-204, 124), (-192, 132), (-180, 100), (-160, 58), (-136, 22)], 6)
    pt.mask(panel, 'panel', rough=0.2)
    pt.fill(panel, '#2f9358', rough=0.3)
    for k in range(-14, 16):
        a = np.array([-230.0, 0.0]) + [k * 14, 0]
        pt.line(X([a, a + [120, 200]]), X.w(0.9), '#c3e3a6', prof=even, clip='panel', alpha=0.85)
        pt.line(X([a + [120, 0], a + [0, 200]]), X.w(0.9), '#c3e3a6', prof=even, clip='panel', alpha=0.85)
    pt.outline(panel, X.w(2.2), '#efe9d8', seg_len=50)
    pt.outline(panel, X.w(0.8), '#175236', seg_len=60)
    # 연꽃 (손잡이 위쪽 머리초 가운데)
    lotus(pt, X([(-106, -8)])[0], X.w(25), rot=10)
    # 손잡이 끝: 휘 띠 + 금 고리
    for k, (col, d) in enumerate((('#efe9d8', 0), ('#3d5da8', 4), ('#1f3270', 9), ('#efe9d8', 14))):
        pt.line(O([(-240, 146 - d), (-210, 154 - d), (-172, 146 - d)], 4), X.w(2.6), col, prof=even, clip='grip')
    pt.outline(grip, X.w(1.0), '#1a0c08', seg_len=60, alpha=0.85)
    cap = S([(-238, 150), (-216, 172), (-180, 172), (-170, 160), (-192, 156), (-224, 146)], 4)
    pt.fill(cap, GD['dk'], rough=0.2)
    pt.fill(S([(-230, 152), (-214, 166), (-186, 166), (-194, 160), (-220, 152)], 4), GD['base'], rough=0.2)
    pt.line(O([(-222, 156), (-192, 162)], 2), X.w(1.0), GD['li'], prof=even)
    # -- 방아쇠 울 · 방아쇠 (금)
    guard = O([(-26, 18), (-32, 54), (-62, 76), (-102, 64), (-118, 40)], 8)
    pt.line(guard, X.w(5.2), GD['dk'], prof=even)
    pt.line(guard, X.w(3.4), GD['base'], prof=even)
    pt.line(guard, X.w(1.0), GD['li'], prof=lambda m: press(m, 0.2, 0.4, 0.2, 0.1))
    trig = O([(-66, 18), (-70, 34), (-62, 50)], 4)
    pt.line(trig, X.w(4), '#2a1a10', prof=lambda m: np.linspace(1, 0.5, m))
    pt.line(trig, X.w(2), GD['base'], prof=lambda m: np.linspace(1, 0.4, m))
    # -- 격발 쇠 (S 자 공이치기, 금) + 판
    plate = S([(-30, Y - 26), (-100, Y - 30), (-108, Y + 2), (-30, Y + 14)], 4)
    pt.fill(plate, GD['dk'], rough=0.2)
    pt.fill(S([(-36, Y - 22), (-96, Y - 24), (-100, Y - 4), (-36, Y + 4)], 4), GD['base'], rough=0.3, brush=0)
    for x in (-50, -88):
        pt.fill(X(circ((x, Y - 8), 3.4, 10)), GD['li'], rough=0.1)
        pt.fill(X(circ((x + 0.8, Y - 7.2), 1.6, 8)), GD['dk'])
    pt.outline(plate, X.w(0.8), '#1a0c08', seg_len=50)
    # 공이 (용 머리 닮은 굽은 쇠) + 앞 부시
    fr = S([(-52, Y - 28), (-48, Y - 62), (-36, Y - 66), (-38, Y - 28)], 4)
    pt.fill(fr, GD['dk'], rough=0.2)
    pt.fill(S([(-48, Y - 32), (-45, Y - 58), (-40, Y - 58), (-42, Y - 32)], 4), GD['base'], rough=0.2)
    ham = S([(-74, Y - 28), (-96, Y - 34), (-104, Y - 56), (-94, Y - 78), (-70, Y - 84), (-56, Y - 76), (-62, Y - 66),
             (-78, Y - 66), (-84, Y - 52), (-70, Y - 40)], 6)
    pt.fill(ham, GD['dk'], rough=0.2)
    pt.fill(S([(-78, Y - 34), (-94, Y - 40), (-98, Y - 56), (-90, Y - 72), (-72, Y - 78), (-64, Y - 74),
               (-80, Y - 70), (-88, Y - 54), (-76, Y - 42)], 6), GD['base'], rough=0.3)
    pt.line(O([(-92, Y - 46), (-90, Y - 64), (-74, Y - 74)], 4), X.w(1.2), GD['li'], prof=lambda m: press(m, 0.2, 0.4, 0.2, 0.1))
    pt.fill(X(circ((-66, Y - 78), 4, 10)), '#d4472a', rough=0.1)
    pt.outline(ham, X.w(0.8), '#1a0c08', seg_len=40)


# ===================================================================== 판에 얹기
def make(draw, w, h, board_pts, seed=5, plank=110, flake=1.0):
    pt = Painter(w, h, K, seed)
    draw(pt)
    bd = board(w, h, K, board_pts, seed=seed, plank=plank)
    return compose(bd, pt, flake)


def paint_dragon():
    w, h = 1000, 960
    bp = [(28, 40), (980, 30), (972, 930), (36, 940)]
    return make(draw_dragon, w, h, bp, seed=5, flake=0.5)


def paint_bull():
    w, h = 1000, 720
    bp = [(24, 30), (978, 24), (974, 690), (30, 696)]
    return make(lambda pt: draw_bull(pt, Xf((520, 296), 1.12)), w, h, bp, seed=7, flake=0.6)


def paint_wolf():
    w, h = 1000, 640
    bp = [(26, 28), (976, 34), (970, 610), (32, 604)]
    return make(lambda pt: draw_wolf(pt, Xf((476, 340), 1.3)), w, h, bp, seed=9, flake=0.6)


def paint_pistol():
    w, h = 1000, 640

    def draw(pt):
        cloud(pt, (830, 480), 0.9, 'blue', flip=True, tail=0.8)
        cloud(pt, (610, 560), 0.6, 'red', flip=False, tail=0.6)
        cloud(pt, (120, 96), 0.7, 'green', flip=False, tail=0.6)
        draw_pistol(pt, Xf((372, 232), 1.3, -9))
    bp = [(26, 30), (976, 24), (972, 612), (30, 606)]
    return make(draw, w, h, bp, seed=13, flake=0.6)


def paint_cows():
    """들소 떼: 황소 셋 (검은 소 · 칡소 · 누렁소) 이 엇갈려 겹쳐 오른쪽 위로 돌진 (뒤 -> 앞 순서로 칠함)."""
    if BOARD:
        return board_cows()      # 5차: 판 컷 (소만)
    w, h = 1000, 860
    black = dict(base='#4a3a30', dark='#2a1f18', deep='#140e0a', light='#7a6250', pale='#a88e74')
    brindle = dict(base='#8a5a2a', dark='#3e2412', deep='#1e120a', light='#c08a46', pale='#e0b878')

    def draw(pt):
        cloud(pt, (130, 120), 0.75, 'green', flip=False, tail=0.6)
        cloud(pt, (890, 770), 0.7, 'blue', flip=True, tail=0.6)
        draw_bull(pt, Xf((360, 300), 0.56, -18), seed=21, tag='c0', dust=False, pal=black)
        draw_bull(pt, Xf((700, 330), 0.6, -18), seed=22, tag='c1', dust=False, pal=brindle)
        draw_bull(pt, Xf((480, 600), 0.72, -18), seed=23, tag='c2', dust=True)
    bp = [(26, 28), (976, 34), (970, 832), (32, 826)]
    return make(draw, w, h, bp, seed=17, flake=0.6)


# ===================================================================== 4차 (12-05): 단청 · 민화에 딱 맞는 무기 넷
# 카드 컷 = 옻칠 널판 위 그림 (배경 운문 · 까치 · 소리 고리 포함). 판 컷 (C11_CUT=board) = 대상만 (make_board).
BOARD = os.environ.get('C11_CUT') == 'board'
INK = '#1b120c'


def stripe(pt, path, w, col=INK, clip=None, dry=0.25, smooth=6, alpha=1.0, prof=None):
    """민화 호랑이 줄무늬: 굵게 눌렀다 가늘게 빠지는 붓 획."""
    pt.line(spline(path, smooth), w, col, prof=prof or (lambda m: press(m, 0.12, 0.75, 0.45, 0.02)), clip=clip,
            dry=dry, rough=0.5, alpha=alpha)


# ===================================================================== 호랑이 (까치 호랑이)
TIGER = dict(base='#d98a2a', dark='#a4561a', deep='#4a240c', light='#f0b850', pale='#f6e2b0', white='#efe9d8')


def pine(pt, X, seed=4):
    """소나무 가지 (국소 좌표: 가지 0..520, 아래로 처짐) + 솔잎 부채."""
    rng = np.random.default_rng(seed)
    br = X(spline([(0, 0), (120, 30), (260, 40), (400, 70), (520, 60)], 8))
    pt.line(br, X.w(20), '#3a2414', prof=lambda m: np.linspace(1, 0.45, m), rough=0.6)
    pt.line(br, X.w(13), '#7a4a26', prof=lambda m: np.linspace(1, 0.4, m), rough=0.8)
    for k in range(9):           # 솔 껍질 비늘
        i = int(len(br) * (0.08 + k * 0.1))
        pt.line(X(arc(_loc(X, *br[i]), 9, 200, 340, 8)), X.w(1.6), '#2a180c', prof=even, alpha=0.8)
    tw = X(spline([(250, 40), (300, -10), (330, -50)], 6))
    pt.line(tw, X.w(8), '#4a2e18', prof=lambda m: np.linspace(1, 0.4, m))
    for c, r, a0 in (((60, -10), 70, 200), ((190, 0), 78, 210), ((330, -60), 64, 200), ((470, 30), 70, 215),
                     ((400, -10), 54, 190)):
        cc = X([c])[0]
        for layer, col in enumerate(('#123a24', '#1f5a36', '#3f8a52')):
            nn = 26 - layer * 6
            for j in range(nn):
                a = math.radians(a0 + 140 * j / (nn - 1) + rng.uniform(-3, 3))
                L = X.w(r) * (1 - layer * 0.16) * rng.uniform(0.85, 1.05)
                pt.line([cc, cc + np.array([math.cos(a), math.sin(a)]) * L], X.w(2.2 - layer * 0.4), col,
                        prof=lambda m: press(m, 0.05, 0.85, 0.9, 0.05), rough=0.1, var=0, gran=0)
        pt.fill(circ(cc, X.w(9), 14), '#3a2414')


def magpie(pt, X):
    """까치: 오른쪽 아래를 보고 가지에 앉음. 검은 몸 · 흰 배 · 청록빛 날개 · 긴 꼬리."""
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    tail = S([(-40, 6), (-150, 70), (-176, 84), (-160, 60), (-44, -12)])
    pt.fill(tail, '#14181e', rough=0.3)
    pt.line(O([(-50, 0), (-160, 70)]), X.w(3), '#2f6a7a', alpha=0.8)
    body = S([(-50, -10), (-20, -40), (30, -46), (64, -30), (70, 0), (40, 24), (-10, 24), (-46, 10)])
    pt.fill(body, '#14181e', rough=0.3)
    pt.fill(S([(-10, 0), (30, -6), (60, 0), (40, 22), (0, 22)]), '#efe9d8', rough=0.4)
    wing = S([(-44, -16), (-10, -38), (34, -34), (10, -6), (-36, 2)])
    pt.fill(wing, '#1d3a48', rough=0.3)
    pt.line(O([(-30, -12), (0, -26), (24, -26)]), X.w(3.5), '#3f8a9a', alpha=0.9)
    pt.fill(S([(-6, -14), (14, -22), (20, -14), (0, -8)]), '#efe9d8', rough=0.2)
    head = S([(50, -36), (66, -62), (92, -64), (104, -48), (96, -30), (70, -24)])
    pt.fill(head, '#14181e', rough=0.2)
    pt.fill(X([(100, -54), (128, -48), (100, -42)]), '#14181e', rough=0.1)
    pt.fill(X(circ((86, -50), 4.5, 12)), '#efe9d8')
    pt.fill(X(circ((87, -50), 2.4, 10)), '#120c08')
    pt.outline(body, X.w(1.0), '#efe9d8', seg_len=40, alpha=0.7)
    pt.outline(head, X.w(1.0), '#efe9d8', seg_len=40, alpha=0.7)
    pt.outline(tail, X.w(1.0), '#efe9d8', seg_len=50, alpha=0.6)
    for x in (10, 26):        # 발
        pt.line(O([(x, 22), (x + 4, 40)]), X.w(1.8), '#2a1a10', prof=even)


def draw_tiger(pt, X, seed=31, board=False):
    """오른쪽으로 걷다 얼굴만 돌려 이쪽을 보는 민화 호랑이. 국소 좌표: 바닥 y ~206."""
    T = TIGER
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    hk = X.s ** 2 * 2.2

    def limb(j, ws):
        p = spline(j, 8)
        w = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(ws)), ws)
        return ribbon_poly(p, w), p

    # -- 꼬리: 등 위로 S 로 치켜듦, 검은 고리 · 검은 끝
    tp = spline([(-236, -56), (-292, -96), (-318, -170), (-292, -236), (-236, -262), (-196, -236), (-206, -206)], 8)
    tw = np.interp(np.linspace(0, 1, len(tp)), [0, 0.5, 1], [24, 17, 11])
    tail = X(ribbon_poly(tp, tw))
    pt.mask(tail, 'tg_t', rough=0.2)
    pt.fill(tail, T['base'], rough=0.4)
    pt.fill(X(ribbon_poly(tp, tw * 0.45)), T['light'], alpha=0.5, rough=1, clip='tg_t')
    hair(pt, tail, lambda x, y: _dir(X, _tail_dir(X, x, y, tp)), [(T['dark'], 2), (T['light'], 2), (T['deep'], 1)],
         n=int(120 * hk), L=X.w(9), w=X.w(0.7), clip='tg_t', seed=seed + 1)
    N, _ = normals(tp)
    for f in np.linspace(0.12, 0.86, 7):
        i = int(len(tp) * f)
        q = [tp[i] + N[i] * tw[i] * 1.2, tp[i] - N[i] * tw[i] * 1.2]
        stripe(pt, X(q), X.w(5.5), clip='tg_t', smooth=2, prof=lambda m: press(m, 0.3, 0.3, 0.5, 0.4))
    pt.fill(X(ribbon_poly(tp[-14:], tw[-14:] * 1.05)), INK, rough=0.5, clip='tg_t')
    pt.outline(tail, X.w(1.0), T['deep'], seg_len=50, alpha=0.8)
    # -- 다리
    LF = limb([(150, 20), (196, 90), (238, 148), (262, 190), (276, 202)], [54, 36, 24, 20, 19])
    LH = limb([(-170, 0), (-150, 90), (-196, 140), (-234, 186), (-224, 202)], [74, 48, 26, 20, 19])
    FF = limb([(100, 40), (98, 120), (88, 178), (94, 202)], [42, 28, 20, 18])
    FH = limb([(-120, 30), (-96, 110), (-90, 170), (-74, 202)], [50, 28, 20, 18])
    for poly_l, path in (FF, FH):
        lp = X(poly_l)
        pt.fill(lp, T['dark'], rough=0.4)
        hair(pt, lp, lambda x, y: _dir(X, (0.1, 1.0)), [(T['deep'], 2), (T['base'], 2)], n=int(60 * hk),
             L=X.w(8), w=X.w(0.7), seed=seed + 3)
        for f in (0.35, 0.55, 0.75):
            i = int(len(path) * f)
            Nn, _ = normals(path)
            stripe(pt, X([path[i] + Nn[i] * 26, path[i] - Nn[i] * 10]), X.w(4), clip=None, smooth=2)
        pt.outline(lp, X.w(0.9), T['deep'], seg_len=60)
        tiger_paw(pt, X, path, far=True)
    # -- 몸통 + 가까운 다리 둘
    torso_l = spline([(-252, -40), (-222, -88), (-120, -98), (0, -102), (100, -110), (170, -98), (216, -58),
                      (226, 4), (198, 56), (132, 76), (40, 68), (-60, 58), (-150, 58), (-222, 38), (-258, 0)], 6, True)
    body = X(torso_l)
    parts = [body, X(LF[0]), X(LH[0])]
    tb = 'tg_b'
    pt.mask(body, tb, rough=0.3)
    pt.mask(parts[1], add=tb, name=tb)
    pt.mask(parts[2], add=tb, name=tb)
    for q in parts:
        pt.fill(q, T['base'], rough=0.4, var=0.1)
    pt.fill(S([(-250, -60), (-160, -92), (0, -98), (120, -110), (200, -80), (150, -70), (40, -66), (-80, -60),
               (-200, -40)]), T['dark'], alpha=0.5, clip=tb, rough=3, brush=0)
    pt.fill(S([(-180, -30), (-80, -50), (40, -50), (150, -60), (186, -10), (110, 20), (-40, 10), (-160, 4)]),
            T['light'], alpha=0.5, clip=tb, rough=4, brush=0)
    pt.fill(S([(-200, 30), (-80, 40), (60, 52), (170, 40), (200, 60), (120, 80), (-60, 66), (-210, 50)]),
            T['pale'], alpha=0.9, clip=tb, rough=3)
    hair(pt, body, lambda x, y: _flow_wolf(X, x, y), [(T['deep'], 2), (T['dark'], 3), (T['light'], 3),
                                                       (T['pale'], 1)],
         n=int(800 * hk), L=X.w(14), w=X.w(0.8), clip=tb, seed=seed)
    for poly_l, path in (LF, LH):
        hair(pt, X(poly_l), lambda x, y: _dir(X, (0.15, 1.0)), [(T['deep'], 2), (T['light'], 2), (T['dark'], 2)],
             n=int(160 * hk), L=X.w(10), w=X.w(0.75), clip=tb, seed=seed + 5)
    # 줄무늬: 등에서 배 쪽으로 불꽃처럼 휘며 빠짐 (가운데는 두 갈래)
    rng = np.random.default_rng(seed + 40)
    for k, x in enumerate(np.linspace(-226, 180, 13)):
        yb = -96 - 8 * math.sin((x + 250) / 470 * math.pi)
        L = 70 + 40 * math.sin((x + 250) / 470 * math.pi) + rng.uniform(-10, 10)
        bend = 14 if k % 2 else -10
        path = [(x, yb - 8), (x + bend * 0.5, yb + L * 0.35), (x - bend * 0.3, yb + L * 0.7), (x + bend, yb + L)]
        stripe(pt, X(path), X.w(9 + rng.uniform(-1.5, 2)), clip=tb)
        if k % 3 == 1:
            stripe(pt, X([(x + 10, yb + 20), (x + 26, yb + 44), (x + 22, yb + 70)]), X.w(5), clip=tb, smooth=4)
    for poly_l, path in (LF, LH):
        Nn, _ = normals(path)
        for f in (0.2, 0.38, 0.56, 0.72):
            i = int(len(path) * f)
            stripe(pt, X([path[i] + Nn[i] * 30, path[i] + Nn[i] * 2, path[i] - Nn[i] * 12]), X.w(5.5), clip=tb,
                   smooth=3)
    fringe(pt, body, [T['dark'], T['deep'], T['base']], every=X.w(4.5), L=X.w(8), w=X.w(0.9), slant=-0.8 * X.fx,
           seed=seed + 7)
    blob_outline(pt, parts, X.w(1.1), T['deep'], seg_len=55, alpha=0.9)
    tiger_paw(pt, X, LF[1])
    tiger_paw(pt, X, LH[1])
    # -- 얼굴 (이쪽을 봄): 넓은 볼 갈기 · 치켜 뜬 눈 · 크게 벌려 웃는 입
    H0 = (262, -78)
    Hx = Xf(X([H0])[0], X.s * 1.0, math.degrees(math.atan2(X.R[1, 0], X.R[0, 0])), X.fx < 0)
    Hx0 = Hx
    Hx = _Wide(Hx, 1.14)
    HS = lambda pts, n=6: Hx(spline(pts, n, True))
    HO = lambda pts, n=6: Hx(spline(pts, n, False))
    for sx in (-1, 1):           # 귀 (뒷면 흰 점)
        ear = HS([(sx * 60, -62), (sx * 80, -98), (sx * 92, -96), (sx * 100, -70), (sx * 86, -54)], 4)
        pt.fill(ear, INK, rough=0.3)
        pt.line(HO([(sx * 74, -66), (sx * 84, -86)], 2), Hx.w(1.4), T['pale'], dry=0.4, alpha=0.8)
        fringe(pt, ear, [T['dark'], INK], every=Hx.w(3), L=Hx.w(6), w=Hx.w(0.8), slant=0.2, seed=seed + 20 + sx)
    ruff = HS([(-84, -40), (-112, -6), (-110, 34), (-84, 64), (-44, 84), (0, 90), (44, 84), (84, 64), (110, 34),
               (112, -6), (84, -40), (40, -70), (0, -78), (-40, -70)])
    pt.fill(ruff, T['pale'], rough=0.6)
    fringe(pt, ruff, [T['white'], T['pale'], T['dark']], every=Hx.w(3.5), L=Hx.w(14), w=Hx.w(1.0), slant=0.3,
           seed=seed + 11)
    head = HS([(-78, -46), (-62, -72), (-28, -84), (0, -86), (28, -84), (62, -72), (78, -46), (88, -6), (82, 28),
               (60, 54), (26, 68), (0, 70), (-26, 68), (-60, 54), (-82, 28), (-88, -6)])
    pt.mask(head, 'tg_h', rough=0.2)
    pt.fill(head, T['base'], rough=0.4)
    pt.fill(HS([(-60, -60), (0, -82), (60, -60), (40, -30), (0, -20), (-40, -30)]), T['light'], alpha=0.5,
            clip='tg_h', rough=3)
    hair(pt, head, lambda x, y: _dir(Hx, (np.sign(_loc(Hx, x, y)[0]) or 1, 0.3)),
         [(T['dark'], 3), (T['light'], 2), (T['deep'], 1)], n=int(200 * Hx.s ** 2 * 2.2), L=Hx.w(8),
         w=Hx.w(0.7), clip='tg_h', seed=seed + 12)
    # 이마 줄무늬 (王 처럼 가로 셋 + 가운데 세로) · 볼 줄무늬
    for y, hw in ((-66, 26), (-52, 34), (-38, 22)):
        stripe(pt, HO([(-hw, y + 3), (0, y - 2), (hw, y + 3)], 4), Hx.w(4.2), clip='tg_h', smooth=4,
               prof=lambda m: press(m, 0.3, 0.3, 0.3, 0.3))
    stripe(pt, HO([(0, -80), (0, -46)], 2), Hx.w(4.0), clip='tg_h', smooth=2)
    for sx in (-1, 1):
        for k, y in enumerate((-20, 0, 20, 38)):
            stripe(pt, HO([(sx * 92, y - 6), (sx * 70, y), (sx * (52 + k * 2), y + 8)], 4), Hx.w(4.6), clip='tg_h')
    # 흰 볼 · 주둥이
    for sx in (-1, 1):
        pt.fill(HS([(sx * 8, 10), (sx * 30, 4), (sx * 50, 18), (sx * 46, 40), (sx * 22, 46), (sx * 6, 34)]),
                T['white'], rough=0.5, clip='tg_h')
        for k in range(2):
            for j in range(3):
                pt.fill(Hx(circ((sx * (24 + j * 7), 22 + k * 7), 1.3, 8)), INK, alpha=0.8)
    # 눈: 치켜 올라간 아몬드 · 노란 눈 · 붉은 테 · 검은 눈동자 · 무거운 눈썹 (성난)
    for sx in (-1, 1):
        ey = HS([(sx * 14, -24), (sx * 30, -36), (sx * 52, -40), (sx * 60, -30), (sx * 44, -18), (sx * 24, -16)], 5)
        pt.fill(ey, '#f2c23a', rough=0.1)
        pt.fill(HS([(sx * 22, -22), (sx * 34, -32), (sx * 50, -34), (sx * 54, -28), (sx * 40, -20)], 5), '#e08a20',
                rough=0.1, alpha=0.6)
        pt.fill(Hx(circ((sx * 37, -28), 6.2, 14)), '#120c08', rough=0.05)
        pt.fill(Hx(circ((sx * 35, -30), 1.8, 8)), '#fffaf0')
        pt.outline(ey, Hx.w(1.6), '#8e2a1b', seg_len=40)
        pt.outline(ey, Hx.w(0.8), INK, seg_len=40)
        stripe(pt, HO([(sx * 4, -28), (sx * 28, -46), (sx * 66, -52)], 4), Hx.w(7), smooth=4,
               prof=lambda m: press(m, 0.1, 0.5, 0.7, 0.1))
    # 코 · 입 (크게 벌려 웃음, 송곳니)
    nose = HS([(-14, 0), (14, 0), (10, 14), (0, 18), (-10, 14)], 4)
    pt.fill(nose, '#7a2a24', rough=0.2)
    pt.fill(HS([(-8, 2), (6, 2), (2, 8), (-6, 8)], 4), '#c46a5a', rough=0.2)
    mouth = HS([(-46, 40), (-24, 46), (0, 46), (24, 46), (46, 40), (34, 60), (0, 70), (-34, 60)], 6)
    pt.fill(mouth, '#7a1a12', rough=0.2)
    pt.fill(HS([(-24, 58), (0, 54), (24, 58), (0, 66)], 4), '#d4472a', rough=0.2)
    for sx in (-1, 1):
        pt.fill(Hx([(sx * 28, 43), (sx * 40, 43), (sx * 33, 68)]), T['white'], rough=0.1)
        pt.fill(Hx([(sx * 24, 68), (sx * 34, 64), (sx * 27, 48)]), T['white'], rough=0.1)
    for x in (-15, -5, 5, 15):
        pt.fill(Hx([(x - 4, 45), (x + 4, 45), (x, 50)]), T['white'], rough=0.1)
    pt.outline(mouth, Hx.w(1.2), INK, seg_len=40)
    pt.line(HO([(0, 18), (0, 30), (-14, 38), (-30, 40)], 4), Hx.w(1.4), INK, prof=even)
    pt.line(HO([(0, 30), (14, 38), (30, 40)], 4), Hx.w(1.4), INK, prof=even)
    pt.outline(head, Hx.w(1.0), T['deep'], seg_len=50, alpha=0.8)
    for sx in (-1, 1):           # 흰 수염
        for k in range(3):
            pt.line(HO([(sx * 46, 24 + k * 6), (sx * 90, 18 + k * 10), (sx * (124 - k * 6), 22 + k * 16)], 5),
                    Hx.w(1.1), T['white'], prof=lambda m: press(m, 0.05, 0.8, 0.8, 0.05), alpha=0.9)


class _Wide:
    """Xf 를 감싸 국소 x 만 k 배 (얼굴을 옆으로 넓게)."""

    def __init__(self, X, k):
        self.X, self.k = X, k
        self.s, self.R, self.o, self.fx = X.s, X.R, X.o, X.fx

    def __call__(self, pts):
        P = np.asarray(pts, float).reshape(-1, 2) * [self.k, 1.0]
        return self.X(P)

    def w(self, v):
        return self.X.w(v)


def tiger_paw(pt, X, path, far=False):
    e = path[-1]
    pp = X(spline([e + [-18, -8], e + [16, -8], e + [26, 4], e + [18, 10], e + [-18, 10]], 4, True))
    pt.fill(pp, TIGER['dark'] if far else TIGER['base'], rough=0.3)
    pt.outline(pp, X.w(0.9), TIGER['deep'], seg_len=40)
    if not far:
        for k in range(3):
            c = e + np.array([8 + k * 6, 8])
            pt.line(X(spline([c, c + [5, 4], c + [3, 9]], 3)), X.w(1.6), '#efe9d8',
                    prof=lambda m: np.linspace(1, 0.1, m))


# ===================================================================== 화차 (신기전)
WOOD = dict(dk='#3e1a10', base='#9c3b22', mid='#c45a34', li='#ee8a5c')     # 석간주 칠한 나무
GRN = dict(dk='#123a24', base='#2f9358', li='#78c477', pale='#c3e3a6')


def wheel(pt, c, r, far=False, spokes=12):
    """나무 바퀴: 쇠 테 · 붉은 테 · 살 · 금 바퀴통."""
    tone = 0.55 if far else 1.0
    dim = lambda h: mixc(h, '#1a0c08', 1 - tone)
    pt.fill(circ(c, r, 64), dim('#2a1a14'), rough=0.4)
    pt.fill(circ(c, r * 0.92, 60), dim(WOOD['base']), rough=0.5, brush=0)
    pt.line(arc(c, r * 0.96, 200, 300, 20), r * 0.03, dim(WOOD['li']), prof=even, alpha=0.8)
    pt.fill(circ(c, r * 0.78, 56), dim('#1a0c08'), rough=0.3)
    for k in range(spokes):
        a = math.radians(k * 360 / spokes + 8)
        d = np.array([math.cos(a), math.sin(a)])
        pt.line([c + d * r * 0.16, c + d * r * 0.8], r * 0.05, dim(WOOD['dk']), prof=even)
        pt.line([c + d * r * 0.16, c + d * r * 0.8], r * 0.03, dim(WOOD['mid']), prof=even)
    pt.fill(circ(c, r * 0.2, 24), dim(GD['dk']), rough=0.2)
    pt.fill(circ(c, r * 0.15, 20), dim(GD['base']), rough=0.2)
    pt.fill(circ(c, r * 0.06, 12), dim('#1a1008'))
    for k in range(8):           # 쇠 테 못
        a = math.radians(k * 45 + 20)
        pt.fill(circ(c + np.array([math.cos(a), math.sin(a)]) * r * 0.96, r * 0.025, 8), dim('#8a8070'))
    if not far:
        pt.outline(circ(c, r, 64), r * 0.012, '#efe9d8', seg_len=60, alpha=0.7)
        pt.outline(circ(c, r * 0.78, 56), r * 0.01, '#efe9d8', seg_len=60, alpha=0.5)


def arrow(pt, a, b, w, rng, tube=True, fletch=True):
    """신기전 하나: a (뒤, 깃) -> b (앞, 촉). 앞쪽에 붉은 종이 약통."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = b - a
    L = np.hypot(*d)
    u = d / L
    n = np.array([-u[1], u[0]])
    pt.line([a, b], w * 0.55, '#3a2414', prof=even, var=0, gran=0)
    pt.line([a, b], w * 0.3, '#c9a46a', prof=even, var=0, gran=0)
    if tube:
        t0, t1 = b - u * L * 0.32, b - u * L * 0.08
        pt.line([t0, t1], w * 1.5, '#5a140c', prof=even)
        pt.line([t0, t1], w * 1.15, '#c8381f', prof=even)
        pt.line([t0 - n * w * 0.5, t1 - n * w * 0.5], w * 0.3, '#ee8a5c', prof=even, alpha=0.8)
        for f in (0.1, 0.9):
            q = t0 + (t1 - t0) * f
            pt.line([q + n * w * 1.5, q - n * w * 1.5], w * 0.35, '#d9a03c', prof=even)
    pt.fill([b + u * w * 3.2, b + n * w * 1.3, b - n * w * 1.3], '#2a2a2a', rough=0.1)
    pt.fill([b + u * w * 2.6, b + n * w * 0.6, b - n * w * 0.2], '#a9b2bd', rough=0.1)
    for s in ((1, -1) if fletch else ()):            # 깃
        pt.fill([a + u * w * 1.0, a + u * w * 6 + n * s * w * 1.8, a + u * w * 7, a + u * w * 1.5],
                '#efe9d8' if s > 0 else '#c9bfa8', rough=0.1)


def draw_hwacha(pt, X, seed=41, board=False):
    """화차: 두 바퀴 수레 위에 신기전 틀을 위로 들어 앞 (오른쪽 위) 으로 겨눔. 국소: 바퀴 축 (0, 0), 바닥 y 120."""
    rng = np.random.default_rng(seed)
    R = 118
    SH = 300 if board else 400   # 채 길이
    ang = -19.0                  # 틀 기울기 (오른쪽 위로)
    F = Xf(X([(0, -78)])[0], X.s, ang + math.degrees(math.atan2(X.R[1, 0], X.R[0, 0])), X.fx < 0)
    FS = lambda pts: F(np.asarray(pts, float))
    # 먼 바퀴
    wheel(pt, X([(-26, -12)])[0], X.w(R), far=True)
    # 먼 채 (뒤로 길게 땅에 닿음)
    pt.line(FS([(-SH, 34), (60, 34)]), F.w(11), WOOD['dk'], prof=even)
    pt.line(FS([(-SH, 34), (60, 34)]), F.w(7), mixc(WOOD['base'], '#1a0c08', 0.35), prof=even)
    # 신기전 뒤쪽 (깃이 틀 뒤로 나옴)
    rows = np.linspace(-150, -24, 8)
    for k, v in enumerate(rows):
        for j in range(2):
            u0 = -150 - rng.uniform(40, 80) - j * 14
            arrow(pt, F([(u0, v + j * 6)])[0], F([(-120, v + j * 6)])[0], F.w(4.2), rng, tube=False)
    # 틀 (신기전기): 옆판 초록 + 붉은 테 + 운문, 앞 끝 머리초
    box = FS([(-150, -168), (206, -168), (206, -8), (-150, -8)])
    pt.fill(box, WOOD['dk'], rough=0.3)
    pt.fill(FS([(-142, -160), (198, -160), (198, -16), (-142, -16)]), GRN['base'], rough=0.4, brush=0)
    pt.fill(FS([(-142, -160), (198, -160), (198, -136), (-142, -136)]), GRN['li'], rough=0.5, alpha=0.6)
    if not board:
        for c, s, kind in (((-60, -88), 0.55, 'red'), ((70, -96), 0.5, 'blue')):
            cloud(pt, F([c])[0], F.s * s, kind, flip=False, tail=0.6, rot=F_rot(F))
    else:
        cloud(pt, F([(20, -92)])[0], F.s * 0.62, 'red', flip=False, tail=0.7, rot=F_rot(F))
    hwi_band(pt, F, 150, -160, -16)
    hwi_band(pt, F, -142, -160, -16, flip=True)
    for v in (-168, -8):         # 붉은 테 (위 · 아래 가름대)
        pt.line(FS([(-156, v), (212, v)]), F.w(9), WOOD['dk'], prof=even)
        pt.line(FS([(-156, v), (212, v)]), F.w(6), WOOD['base'], prof=even)
        pt.line(FS([(-156, v - 2), (212, v - 2)]), F.w(1.4), WOOD['li'], prof=even, alpha=0.8)
    for u in (-150, 206):
        pt.line(FS([(u, -172), (u, -4)]), F.w(9), WOOD['dk'], prof=even)
        pt.line(FS([(u, -172), (u, -4)]), F.w(6), WOOD['base'], prof=even)
    pt.outline(box, F.w(1.2), '#efe9d8', seg_len=70, alpha=0.75)
    for u in (-150, 28, 206):    # 금 장식 못
        for v in (-168, -8):
            pt.fill(circ(F([(u, v)])[0], F.w(5), 12), GD['base'], rough=0.1)
            pt.fill(circ(F([(u - 1, v - 1)])[0], F.w(2.2), 8), GD['li'])
    # 신기전 앞쪽 (틀 앞으로 빽빽이 삐죽): 줄마다 길이 다르게
    for k, v in enumerate(rows):
        for j in range(2):
            L = rng.uniform(170, 240) + (k % 3) * 18 - j * 30
            arrow(pt, F([(200, v + j * 6)])[0], F([(206 + L, v + j * 6 - 4)])[0], F.w(4.6), rng, fletch=False)
    # 수레 바탕 (가로 판) + 가까운 채
    deck = FS([(-210, -6), (240, -6), (240, 22), (-210, 22)])
    pt.fill(deck, WOOD['dk'], rough=0.3)
    pt.fill(FS([(-204, -2), (234, -2), (234, 14), (-204, 14)]), WOOD['base'], rough=0.4, brush=0)
    hwi_band(pt, F, 196, -2, 18, seq=[('#efe9d8', 3), ('#78c477', 4), ('#2f9358', 5), ('#175236', 5),
                                      ('#efe9d8', 3)])
    pt.outline(deck, F.w(1.0), '#efe9d8', seg_len=60, alpha=0.6)
    sh = FS([(-SH - 40, 48), (80, 48)])
    pt.line(sh, F.w(13), WOOD['dk'], prof=even)
    pt.line(sh, F.w(9), WOOD['base'], prof=even)
    pt.line(FS([(-SH - 40, 44), (80, 44)]), F.w(2), WOOD['li'], prof=even, alpha=0.8)
    hwi_band(pt, F, -SH, 38, 58, seq=[('#efe9d8', 3), ('#7d9bd6', 4), ('#3d5da8', 5), ('#1f3270', 4),
                                       ('#efe9d8', 3)])
    pt.fill(circ(F([(-SH - 46, 48)])[0], F.w(12), 16), GD['dk'], rough=0.1)
    pt.fill(circ(F([(-SH - 46, 48)])[0], F.w(8), 14), GD['base'], rough=0.1)
    for u in (-160, 40):         # 틀 받침 기둥
        pt.line(FS([(u, -6), (u + 8, 40)]), F.w(9), WOOD['dk'], prof=even)
        pt.line(FS([(u, -6), (u + 8, 40)]), F.w(5.5), WOOD['mid'], prof=even)
    # 가까운 바퀴
    wheel(pt, X([(0, 0)])[0], X.w(R))
    if not board:                # 불티 (쏘는 순간)
        for k in range(3):
            v = rows[1 + k * 3]
            b = F([(420 + k * 12, v)])[0]
            flame_tufts(pt, [(b, b + _dir(F, (60, -6)) * F.s, F.w(12), 0.15, 0.2)],
                        ('#f4c86a', '#e3822e', '#9a4a18'), ink=False, lines=2)


def F_rot(F):
    return math.degrees(math.atan2(F.R[1, 0], F.R[0, 0]))


# ===================================================================== 범종 (비천상 종)
BZ = dict(dk='#24342a', base='#4f7457', mid='#7aa070', li='#b9d394', glint='#eef4cc')


def bell_profile():
    return spline([(-100, -200), (-126, -188), (-138, -150), (-146, -80), (-160, 10), (-176, 96), (-182, 150),
                   (-174, 190), (-160, 202), (160, 202), (174, 190), (182, 150), (176, 96), (160, 10), (146, -80),
                   (138, -150), (126, -188), (100, -200)], 6, True)


def apsara(pt, X):
    """비천상 (2): 오른쪽 위로 날아오르는 천녀. 몸은 가로로 길게, 머리는 작게, 천의는 뒤로 S 로 길게 날림."""
    G1, G2, G3 = '#6e4a1a', '#c9963a', '#f2d58a'
    O = lambda pts, n=6: X(spline(pts, n, False))
    S = lambda pts, n=6: X(spline(pts, n, True))
    # 천의 (뒤로 길게)
    for p, wd in (([(-10, 4), (-50, 20), (-96, 6), (-130, -24), (-160, -20), (-178, 4)], 3.4),
                  ([(0, -6), (-40, -30), (-80, -50), (-120, -46), (-150, -62)], 3.0),
                  ([(-30, 20), (-70, 40), (-116, 40), (-150, 54)], 2.6),
                  ([(34, -30), (40, -64), (24, -92), (-2, -100)], 2.4)):
        pt.line(O(p), X.w(wd + 1.6), G1, prof=lambda m: press(m, 0.05, 0.7, 0.9, 0.1))
        pt.line(O(p), X.w(wd), G2, prof=lambda m: press(m, 0.05, 0.7, 0.9, 0.1))
        pt.line(O(p), X.w(wd * 0.35), G3, prof=lambda m: press(m, 0.05, 0.7, 0.9, 0.1), alpha=0.9)
    # 다리 (뒤로 뻗어 무릎 굽힘) · 몸 (가슴을 앞으로)
    legs = S([(-6, 6), (-50, 14), (-86, 30), (-96, 40), (-80, 42), (-44, 28), (-6, 22)])
    pt.fill(legs, G2, rough=0.3)
    body = S([(-8, 0), (14, -16), (40, -26), (52, -18), (44, 0), (20, 16), (-6, 20)])
    pt.fill(body, G2, rough=0.3)
    pt.line(O([(-80, 34), (-40, 22), (0, 12)]), X.w(1.2), G3, alpha=0.9)
    # 팔: 앞으로 뻗어 연꽃을 받쳐 듦
    pt.line(O([(40, -20), (62, -30), (78, -40)]), X.w(3.2), G2, prof=even)
    pt.line(O([(30, -10), (58, -14), (78, -36)]), X.w(2.8), G2, prof=even)
    for k in range(5):
        a = math.radians(-150 + k * 30)
        c = X([(82, -44)])[0]
        pt.line([c, c + np.array([math.cos(a), math.sin(a)]) * X.w(11)], X.w(3), G3,
                prof=lambda m: press(m, 0.1, 0.6, 1, 0.1))
    # 머리 · 두광 · 보관
    pt.fill(X(circ((52, -40), 14, 24)), G1, rough=0.2)
    pt.fill(X(circ((52, -40), 11, 20)), G2, rough=0.2)
    pt.fill(X(circ((54, -38), 6.5, 14)), '#e0c88a', rough=0.1)
    pt.line(O([(48, -46), (54, -50), (62, -46)], 3), X.w(1.6), G1, prof=even)
    pt.outline(body, X.w(0.8), G1, seg_len=30)
    pt.outline(legs, X.w(0.8), G1, seg_len=30)
    # 구름 (아래)
    for c, r in (((-40, 54), 12), ((-14, 58), 14), ((12, 52), 11)):
        pt.fill(X(circ(c, r, 16)), G2, rough=0.4)
        pt.line(X(spiral(c, r * 0.7, r * 0.1, 200, -1.1, 20)), X.w(1.0), G1, prof=even)


def draw_bell(pt, X, board=False):
    """보에 매단 범종. 국소: 종 가운데 (0, 0), 종 높이 -196..200, 보는 y -300."""
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    # -- 보 (단청: 초록 몸 · 끝 머리초 · 가운데 금문)
    bx = 190 if board else 330
    by0, by1 = -330, -286
    beam = X([(-bx, by0), (bx, by0), (bx, by1), (-bx, by1)])
    pt.fill(beam, '#2a170e', rough=0.3)
    pt.fill(X([(-bx + 4, by0 + 4), (bx - 4, by0 + 4), (bx - 4, by1 - 4), (-bx + 4, by1 - 4)]), GRN['base'],
            rough=0.4, brush=0)
    pt.fill(X([(-bx + 4, by0 + 4), (bx - 4, by0 + 4), (bx - 4, by0 + 14), (-bx + 4, by0 + 14)]), GRN['li'],
            alpha=0.6, rough=0.5)
    x = hwi_band(pt, X, -bx + 4, by0 + 4, by1 - 4)
    if not board:
        lotus(pt, X([(x + 26, (by0 + by1) / 2)])[0], X.w(20), rot=0)
        hwi_band(pt, X, x + 50, by0 + 4, by1 - 4, flip=True)
    xr = bx - 4 - sum(w for _, w in HWI)
    hwi_band(pt, X, xr, by0 + 4, by1 - 4, flip=True)
    if not board:
        lotus(pt, X([(xr - 26, (by0 + by1) / 2)])[0], X.w(20), rot=0)
        hwi_band(pt, X, xr - 50 - sum(w for _, w in HWI), by0 + 4, by1 - 4)
    # 가운데 금문 (마름모 고리)
    for k in range(-2, 3):
        c = X([(k * 26, (by0 + by1) / 2)])[0]
        q = [c + X.w(1) * np.array(v) for v in ((0, -14), (14, 0), (0, 14), (-14, 0))]
        pt.fill(q, '#d4472a' if k % 2 else '#3d5da8', rough=0.2)
        pt.outline(q, X.w(1.2), '#efe9d8', seg_len=30)
    pt.outline(beam, X.w(1.2), '#efe9d8', seg_len=80, alpha=0.8)
    # -- 고리: 쇠 고리 둘 (보에 감김 -> 종 용뉴)
    for y0, y1 in ((by1 - 6, -246), (-262, -222)):
        ring_p = X(arc((0, (y0 + y1) / 2), (y1 - y0) / 2 + 6, 0, 360, 30, rx=14))
        pt.line(ring_p, X.w(5), '#1a1410', prof=even)
        pt.line(ring_p, X.w(3), '#6a6458', prof=even)
    # -- 음통 (대롱) + 용뉴 (용이 몸을 휘어 고리를 물음)
    tube_p = X([(-30, -246), (-14, -246), (-14, -196), (-30, -196)])
    pt.fill(tube_p, BZ['dk'], rough=0.2)
    pt.fill(X([(-28, -244), (-20, -244), (-20, -198), (-28, -198)]), BZ['mid'], rough=0.2)
    for y in (-238, -222, -206):
        pt.line(X([(-32, y), (-12, y)]), X.w(2), GD['base'], prof=even)
    dr = O([(40, -196), (46, -226), (26, -252), (0, -248), (-6, -232)], 8)
    pt.line(dr, X.w(13), BZ['dk'], prof=lambda m: press(m, 0.05, 0.3, 1, 0.6))
    pt.line(dr, X.w(9), BZ['mid'], prof=lambda m: press(m, 0.05, 0.3, 1, 0.6))
    pt.line(dr, X.w(3), BZ['li'], prof=lambda m: press(m, 0.05, 0.3, 1, 0.6), alpha=0.8)
    hd = S([(-20, -246), (-6, -258), (8, -252), (6, -236), (-12, -232)])
    pt.fill(hd, BZ['mid'], rough=0.2)
    pt.fill(X(circ((0, -248), 2.5, 8)), '#d4472a')
    for k in range(4):           # 갈기 (불꽃 혀)
        b = X([(30 - k * 8, -246 + k * 4)])[0]
        pt.line([b, b + _dir(X, (6 + k, -16)) * X.s], X.w(2.4), GD['base'], prof=lambda m: np.linspace(1, 0.1, m))
    # -- 종 몸
    prof_l = bell_profile()
    bell = X(prof_l)
    pt.mask(bell, 'bell', rough=0.2)
    pt.fill(bell, BZ['base'], rough=0.3)
    xs = np.linspace(-180, 180, 9)
    # 원통 명암: 왼쪽 어둡게 · 가운데 왼쪽 밝게 (붓으로 세로 띠)
    for x0, x1, col, al in ((-180, -110, BZ['dk'], 0.8), (-110, -70, BZ['dk'], 0.35), (-60, 10, BZ['mid'], 0.8),
                            (-40, -10, BZ['li'], 0.6), (110, 180, BZ['dk'], 0.6)):
        pt.fill(X([(x0, -210), (x1, -210), (x1 + 6, 210), (x0 - 6, 210)]), col, alpha=al, clip='bell', rough=2,
                brush=90)
    pt.line(O([(-30, -186), (-34, 0), (-40, 190)], 6), X.w(2.4), BZ['glint'], clip='bell', dry=0.5, alpha=0.7)
    # 상대 · 하대 (넝쿨 띠)
    for y0, y1 in ((-188, -158), (162, 194)):
        pt.fill(X([(-190, y0), (190, y0), (190, y1), (-190, y1)]), BZ['dk'], clip='bell', rough=0.4, alpha=0.9)
        pt.line(X([(-190, y0 + 1), (190, y0 + 1)]), X.w(1.6), GD['li'], clip='bell', prof=even, alpha=0.8)
        pt.line(X([(-190, y1 - 1), (190, y1 - 1)]), X.w(1.6), GD['li'], clip='bell', prof=even, alpha=0.8)
        ym = (y0 + y1) / 2
        xs_ = np.linspace(-170, 170, 120)
        pt.line(X(np.stack([xs_, ym + np.sin(xs_ / 14) * (y1 - y0) * 0.25], 1)), X.w(1.6), GD['base'], clip='bell',
                prof=even)
        for x in np.arange(-168, 170, 44):
            pt.line(X(spiral((x, ym), (y1 - y0) * 0.3, 1, 90, -1.0, 16)), X.w(1.3), GD['li'], clip='bell',
                    prof=even, alpha=0.9)
    # 연곽 (아홉 꼭지 네모) 둘
    for cx in (-104, 104):
        q = X([(cx - 40, -150), (cx + 40, -150), (cx + 40, -66), (cx - 40, -66)])
        pt.fill(q, BZ['dk'], clip='bell', rough=0.2)
        pt.outline(q, X.w(2.4), GD['base'], seg_len=60, clip='bell')
        for i in range(3):
            for j in range(3):
                c = (cx - 24 + j * 24, -132 + i * 24)
                pt.fill(X(circ(c, 8, 16)), GD['dk'], clip='bell', rough=0.1)
                pt.fill(X(circ((c[0] - 1.5, c[1] - 1.5), 6, 14)), GD['base'], clip='bell', rough=0.1)
                pt.fill(X(circ((c[0] - 2.5, c[1] - 2.5), 2.4, 8)), GD['li'], clip='bell')
    # 비천상 · 당좌 (연꽃 치는 자리)
    apsara(pt, Xf(X([(-4, 40)])[0], X.s * (0.76 if not board else 0.8), -14 + math.degrees(math.atan2(X.R[1, 0], X.R[0, 0]))))
    lotus(pt, X([(104, 118)])[0], X.w(30), rot=8, cols=(GD['li'], GD['base'], GD['dk']))
    pt.outline(bell, X.w(1.2), '#efe9d8', seg_len=70, alpha=0.6)
    pt.outline(bell, X.w(0.8), BZ['dk'], seg_len=70, alpha=0.9)


def sound_rings(pt, c, s):
    """종소리: 흰 붓 고리 (끊어진 호) + 금빛 덧."""
    for k, r in enumerate((250, 300, 350)):
        for a0, a1 in ((-160, -110), (-80, -20), (10, 60), (110, 170)):
            a0 += k * 12
            a1 += k * 12
            P = arc(c, r * s, a0, a1, 26, rx=r * s * 1.08)
            pt.line(P, s * (3.4 - k * 0.7), '#efe9d8', prof=lambda m: press(m, 0.2, 0.5, 0.2, 0.05), dry=0.35,
                    alpha=0.9 - k * 0.15)


# ===================================================================== 거북 (십장생 · 폭탄)
TURT = dict(dk='#1e2a22', base='#4e6e52', mid='#7a9a6a', li='#b8cf98')
HEXC = [('#3d5da8', '#7d9bd6'), ('#d4472a', '#ee8a5c'), ('#2f9358', '#78c477'), ('#d9a03c', '#f0cf7a'),
        ('#efe9d8', '#ffffff')]


def hexagon(c, r, rot=0.0):
    return np.array([(c[0] + math.cos(math.radians(rot + 60 * k)) * r, c[1] + math.sin(math.radians(rot + 60 * k)) * r)
                     for k in range(6)])


def draw_turtle(pt, X, seed=51, board=False):
    """오른쪽으로 걷는 장수 거북. 오방색 육각 등딱지 · 등에 묶은 비격진천뢰 (심지에 불) · 초록 털 꼬리.
    국소: 바닥 y 130, 등딱지 x -250..250."""
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))

    def limb(j, ws):
        p = spline(j, 8)
        w = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(ws)), ws)
        return ribbon_poly(p, w), p

    # -- 털 꼬리 (녹모: 뒤로 길게 흐르는 초록 털 다발)
    fam = ('#78c477', '#2f9358', '#165034')
    roots = []
    for k in range(5):
        b = X([(-236, 20 + k * 10)])[0]
        t = X([(-400 - k * 14 + rng.uniform(-10, 10), -40 + k * 34)])[0]
        roots.append((b, t, X.w(22 - k * 2), 0.25 * (1 if k % 2 else -1), 0.3))
    flame_tufts(pt, roots, fam, lines=3)
    # -- 먼 다리 (어둡게)
    FF = tleg(168, 200, 30)
    FH = tleg(-150, -172, 32)
    for poly_l, path in (FF, FH):
        lp = X(poly_l)
        pt.fill(lp, TURT['dk'], rough=0.3)
        pt.fill(lp, TURT['base'], alpha=0.4, rough=1)
        claws(pt, X, path, far=True)
    # -- 머리 · 목 (오른쪽으로 쭉 뻗음)
    neck = limb([(196, 12), (256, -6), (318, -26)], [60, 44, 34])
    nk = X(neck[0])
    pt.mask(nk, 'tt_n', rough=0.2)
    pt.fill(nk, TURT['base'], rough=0.3)
    for k in range(5):           # 목 주름
        x = 214 + k * 22
        pt.line(O([(x, -26 - k * 4), (x + 6, 0 - k * 4), (x + 2, 24 - k * 5)], 4), X.w(1.6), TURT['dk'], clip='tt_n',
                alpha=0.9)
    pt.fill(S([(210, 20), (300, -10), (320, 0), (220, 32)]), '#d9c89a', clip='tt_n', alpha=0.9, rough=1)
    head = S([(296, -52), (330, -78), (380, -78), (414, -58), (430, -30), (424, -6), (396, 8), (346, 8), (306, -6)])
    pt.mask(head, 'tt_h', rough=0.2)
    pt.fill(head, TURT['base'], rough=0.3)
    pt.fill(S([(316, -60), (352, -76), (398, -70), (380, -54), (336, -50)]), TURT['li'], alpha=0.7, rough=1,
            clip='tt_h')
    for c, r in (((340, -34), 9), ((326, -14), 8), ((360, -50), 7), ((356, -14), 7), ((392, -66), 6)):  # 머리 비늘
        pt.fill(X(circ(c, r, 14)), TURT['mid'], clip='tt_h', rough=0.2, alpha=0.8)
        pt.outline(X(circ(c, r, 14)), X.w(1.1), TURT['dk'], seg_len=20, alpha=0.85)
    pt.fill(S([(384, -10), (424, -18), (426, -4), (398, 8)]), '#d9c89a', rough=0.2, clip='tt_h')   # 턱 아래
    pt.line(O([(378, -10), (404, -18), (428, -16)], 4), X.w(1.8), TURT['dk'], prof=even)
    pt.fill(S([(414, -58), (434, -40), (428, -22), (416, -30)]), '#d9c89a', rough=0.2, clip='tt_h')  # 부리 끝
    eye = S([(368, -52), (384, -60), (400, -54), (388, -44)], 5)
    pt.fill(eye, '#e3b13e', rough=0.1)
    pt.fill(X(circ((386, -52), 4.0, 10)), '#120c08')
    pt.outline(eye, X.w(1.3), '#120c08', seg_len=30)
    pt.line(O([(360, -56), (380, -70), (404, -62)], 4), X.w(3.0), TURT['dk'], prof=lambda m: press(m, 0.1, 0.5, 0.4))
    pt.outline(head, X.w(1.0), TURT['dk'], seg_len=50)
    pt.outline(nk, X.w(1.0), TURT['dk'], seg_len=60, alpha=0.8)
    # -- 등딱지: 오방색 육각 판 (낱낱이 흰 테 · 안 육각 · 가운데 점)
    shell_l = spline([(-262, 40), (-244, -40), (-180, -110), (-80, -150), (20, -158), (120, -136), (200, -86),
                      (252, -10), (262, 40), (150, 52), (0, 56), (-150, 52)], 6, True)
    shell = X(shell_l)
    pt.mask(shell, 'tt_s', rough=0.2)
    pt.fill(shell, '#1a1410', rough=0.3)
    r = 34
    for i in range(-5, 6):
        for j in range(-4, 2):
            cx = i * r * 1.5
            cy = j * r * math.sqrt(3) + (r * math.sqrt(3) / 2 if i % 2 else 0) + 26
            c = (cx, cy)
            col = HEXC[(i * 2 + j * 3) % 5]
            pt.fill(X(hexagon(c, r * 0.9)), col[0], clip='tt_s', rough=0.3)
            pt.fill(X(hexagon((cx - 2, cy - 2), r * 0.58)), col[1], clip='tt_s', rough=0.3, alpha=0.9)
            pt.fill(X(hexagon(c, r * 0.24)), '#1a1410', clip='tt_s', rough=0.2)
            pt.outline(X(hexagon(c, r * 0.9)), X.w(1.6), '#efe9d8', seg_len=60, clip='tt_s')
            pt.outline(X(hexagon(c, r * 0.58)), X.w(0.8), '#1a1410', seg_len=60, clip='tt_s', alpha=0.7)
    # 둥근 맛: 위 · 아래 가장자리 어둡게
    pt.fill(S([(-270, 20), (-250, -50), (-180, -120), (-80, -160), (20, -168), (120, -146), (210, -92),
               (262, -12), (270, 20), (230, -30), (150, -100), (20, -134), (-120, -112), (-220, -40)]),
            '#1a1410', alpha=0.45, clip='tt_s', rough=4)
    # 가장자리 판 (주황 · 붉은 띠 고리)
    rim = X(ribbon_poly(spline([(-262, 30), (-150, 44), (0, 48), (150, 44), (262, 30)], 8), 12))
    pt.fill(rim, '#8e2a1b', rough=0.3)
    xs = np.linspace(-250, 250, 16)
    for k in range(15):
        x0, x1 = xs[k] + 2, xs[k + 1] - 2
        y = 44 - 14 * (abs((x0 + x1) / 2) / 262) ** 2
        pt.fill(X([(x0, y - 9), (x1, y - 9), (x1, y + 9), (x0, y + 9)]), '#d9a03c' if k % 2 else '#e2603a',
                rough=0.3)
    pt.outline(rim, X.w(1.2), '#efe9d8', seg_len=60)
    pt.outline(shell, X.w(1.4), '#efe9d8', seg_len=70, alpha=0.85)
    # -- 가까운 다리 (비늘 · 발톱)
    LF = tleg(140, 176, 38)
    LH = tleg(-176, -206, 40)
    for k, (poly_l, path) in enumerate((LF, LH)):
        lp = X(poly_l)
        tg = 'tt_l' + str(k)
        pt.mask(lp, tg, rough=0.2)
        pt.fill(lp, TURT['base'], rough=0.3)
        pt.fill(X(ribbon_poly(path, 12)), TURT['li'], alpha=0.35, clip=tg, rough=2)
        # 비늘: 줄지어 엇갈린 반달 (U) 획
        x0, x1 = path[0][0], path[-1][0]
        for row, y in enumerate(np.arange(58, 124, 13)):
            xc = x0 + (x1 - x0) * (y - 40) / 90
            for j in range(-3, 4):
                c = (xc + j * 14 + (7 if row % 2 else 0), y)
                pt.line(X(arc(c, 6.5, 20, 160, 10)), X.w(1.3), TURT['dk'], prof=even, clip=tg, alpha=0.85)
                pt.line(X(arc((c[0], c[1] - 2), 4, 40, 140, 8)), X.w(0.9), TURT['li'], prof=even, clip=tg, alpha=0.7)
        pt.outline(lp, X.w(1.1), TURT['dk'], seg_len=50)
        claws(pt, X, path)
    # -- 등에 묶은 비격진천뢰: 무쇠 공 · 쇠 띠 · 붉은 끈 · 불붙은 심지
    bc = (0, -196)
    br_ = 72
    for sx in (-1, 1):           # 붉은 끈 (공에서 등딱지 가장자리로)
        cord = O([(sx * 40, -150), (sx * 120, -100), (sx * 200, -20), (sx * 230, 30)], 8)
        pt.line(cord, X.w(6), '#5a140c', prof=even)
        pt.line(cord, X.w(4.2), '#d4472a', prof=even)
        pt.line(cord, X.w(1.2), '#f2a36c', prof=even, alpha=0.8)
    pt.fill(X(circ(bc, br_, 48)), '#14161a', rough=0.3)
    pt.fill(X(circ((bc[0] - 14, bc[1] - 14), br_ * 0.72, 40)), '#2e3238', rough=0.6, brush=30)
    pt.fill(X(circ((bc[0] - 26, bc[1] - 28), br_ * 0.3, 24)), '#5a6068', rough=0.8, alpha=0.8)
    pt.line(X(arc((bc[0] - 4, bc[1] - 4), br_ * 0.8, 200, 250, 12)), X.w(2.2), '#c9d0d6', dry=0.4, alpha=0.8)
    for a in (0, 90):            # 쇠 띠 (십자)
        P = X(arc(bc, br_ * 0.99, -90, 90, 30, rx=br_ * 0.26)) if a == 0 else \
            X(arc(bc, br_ * 0.26, 0, 180, 30, rx=br_ * 0.99))
        pt.line(P, X.w(5), '#6a5a3a', prof=even)
        pt.line(P, X.w(3), GD['base'], prof=even)
    pt.outline(X(circ(bc, br_, 48)), X.w(1.4), '#efe9d8', seg_len=70, alpha=0.8)
    cap = X([(-14, bc[1] - br_ - 2), (14, bc[1] - br_ - 2), (12, bc[1] - br_ - 16), (-12, bc[1] - br_ - 16)])
    pt.fill(cap, GD['dk'], rough=0.1)
    pt.fill(X([(-8, bc[1] - br_ - 4), (8, bc[1] - br_ - 4), (7, bc[1] - br_ - 13), (-7, bc[1] - br_ - 13)]),
            GD['base'], rough=0.1)
    fuse = O([(0, bc[1] - br_ - 16), (14, bc[1] - br_ - 40), (40, bc[1] - br_ - 50), (56, bc[1] - br_ - 72)], 6)
    pt.line(fuse, X.w(3.4), '#3a2414', prof=even)
    pt.line(fuse, X.w(2), '#c9a46a', prof=even)
    tip = fuse[-1]
    flame_tufts(pt, [(tip, tip + _dir(X, (-34, -50)) * X.s, X.w(11), -0.25, -0.35),
                     (tip, tip + _dir(X, (46, -38)) * X.s, X.w(10), 0.25, 0.35)],
                ('#f2a36c', '#d9542e', '#8c2a1a'), lines=2)
    flame_tufts(pt, [(tip, tip + _dir(X, (8, -84)) * X.s, X.w(15), 0.2, 0.3),
                     (tip, tip + _dir(X, (-12, -62)) * X.s, X.w(9), -0.2, -0.3)],
                ('#f4c86a', '#e3822e', '#9a4a18'), lines=2)
    for k in range(6):           # 불티
        a = math.radians(rng.uniform(-170, -10))
        q = tip + np.array([math.cos(a), math.sin(a)]) * X.w(rng.uniform(26, 50))
        pt.fill(circ(q, X.w(rng.uniform(2, 3.5)), 8), '#f4c86a')


def tleg(xt, xf_, w):
    """거북 다리: 등딱지 밑 (xt, 30) 에서 굵은 기둥이 내려와 발 (xf_, 130) 이 앞뒤로 퍼짐. -> (윤곽, 가운데 선)."""
    pts = [(xt - w, 30), (xt - w * 1.08, 64), (xf_ - w * 0.78, 100), (xf_ - w * 1.0, 124), (xf_ - w * 0.7, 132),
           (xf_ + w * 1.2, 132), (xf_ + w * 1.25, 120), (xf_ + w * 0.82, 100), (xt + w * 1.0, 64), (xt + w, 30)]
    return spline(pts, 6, True), spline([(xt, 30), ((xt + xf_) / 2, 80), (xf_ + w * 0.3, 126)], 6)


def claws(pt, X, path, far=False):
    e = path[-1]
    for k, dx in enumerate((-4, 12, 28)):
        c = e + np.array([dx, 2])
        pt.line(X(spline([c, c + [9, 1], c + [14, 7]], 3)), X.w(3.4), '#e8dcb4' if not far else '#8a8068',
                prof=lambda m: np.linspace(1, 0.15, m))


# ===================================================================== 판 컷 받침 (가칠 조각)
def make_board(draw, w, h, seed=5, flake=0.35):
    """판 컷: 널판 없이 대상만. 대상 둘레에만 붓으로 칠한 뇌록 가칠이 들쭉날쭉 남음 (고른 테 아님)."""
    from PIL import Image, ImageFilter
    pt = Painter(w, h, K, seed)
    draw(pt)
    age_paint(pt, flake, crack=0.4)
    A = np.clip(pt.A, 0, 1)
    ys, xs = np.nonzero(A > 0.3)
    Lm = float(max(xs.max() - xs.min(), ys.max() - ys.min()))
    g = np.asarray(Image.fromarray((A * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(Lm * 0.009)),
                   np.float32) / 255
    nz = pt.nz(max(8, Lm / 12), 61)
    nz2 = pt.nz(max(3, Lm / 70), 62)
    thr = 0.22 + 0.6 * np.clip((nz - 0.3) * 1.9, 0, 1) + (nz2 - 0.5) * 0.12
    gz = np.clip((g - thr) / 0.04, 0, 1)
    st = pt.nz(1, 63, sx=26, sy=3)
    ground = np.broadcast_to(C('#3f6a5c'), A.shape + (3,)).astype(np.float32).copy()
    ground = ground * (1 + (st[..., None] - 0.5) * 0.35) * (1 + (nz2[..., None] - 0.5) * 0.15)
    edge = np.clip((g - thr) / 0.1, 0, 1)
    gz = gz * np.clip(0.55 + 0.45 * edge + (st - 0.5) * 0.6, 0, 1)         # 붓이 마른 가장자리
    paint = np.where(A[..., None] > 1e-4, pt.P / np.maximum(A[..., None], 1e-4), 0)
    a = np.maximum(A, gz)
    rgb = (paint * A[..., None] + ground * (gz * (1 - A))[..., None]) / np.maximum(a[..., None], 1e-4)
    return np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1)


# ===================================================================== 칠하기 (카드 · 판)
def paint_tiger():
    if BOARD:
        return make_board(lambda pt: draw_tiger(pt, Xf((470, 380), 1.2), board=True), 1000, 760, seed=33)
    w, h = 1000, 800

    def draw(pt):
        pine(pt, Xf((40, 90), 1.0))
        magpie(pt, Xf((600, 120), 0.95))
        cloud(pt, (900, 700), 0.7, 'blue', flip=True, tail=0.7)
        draw_tiger(pt, Xf((470, 470), 1.0))
        for c, sd in (((180, 690), 1), ((560, 700), 2), ((820, 690), 3)):
            grass(pt, c, 1.0, sd)
    bp = [(26, 28), (976, 34), (970, 772), (32, 766)]
    return make(draw, w, h, bp, seed=31, flake=0.55)


def paint_hwacha():
    if BOARD:
        return make_board(lambda pt: draw_hwacha(pt, Xf((470, 470), 1.05), board=True), 1000, 800, seed=43)
    w, h = 1000, 760

    def draw(pt):
        cloud(pt, (150, 130), 0.8, 'green', flip=False, tail=0.7)
        cloud(pt, (860, 640), 0.7, 'blue', flip=True, tail=0.6)
        draw_hwacha(pt, Xf((440, 480), 0.98))
    bp = [(26, 30), (976, 24), (972, 732), (30, 726)]
    return make(draw, w, h, bp, seed=41, flake=0.55)


def paint_bell():
    if BOARD:
        return make_board(lambda pt: draw_bell(pt, Xf((500, 480), 1.15), board=True), 1000, 1000, seed=47)
    w, h = 1000, 1000

    def draw(pt):
        sound_rings(pt, (500, 600), 1.1)
        cloud(pt, (140, 840), 0.75, 'red', flip=False, tail=0.7)
        cloud(pt, (870, 860), 0.7, 'green', flip=True, tail=0.6)
        draw_bell(pt, Xf((500, 560), 1.38))
    bp = [(30, 26), (974, 32), (970, 972), (26, 966)]
    return make(draw, w, h, bp, seed=45, flake=0.55)


def paint_turtle():
    if BOARD:
        return make_board(lambda pt: draw_turtle(pt, Xf((530, 470), 1.05), board=True), 1000, 760, seed=53)
    w, h = 1000, 760

    def draw(pt):
        cloud(pt, (820, 140), 0.75, 'blue', flip=True, tail=0.7)
        cloud(pt, (160, 120), 0.6, 'red', flip=False, tail=0.6)
        draw_turtle(pt, Xf((530, 450), 0.98))
        for c, sd in (((120, 600), 4), ((470, 606), 5), ((860, 600), 6)):
            grass(pt, c, 1.0, sd)
    bp = [(26, 28), (976, 34), (970, 732), (32, 726)]
    return make(draw, w, h, bp, seed=51, flake=0.55)


# ===================================================================== 5차 (12-05, 전부 굽기): 나머지 무기 여덟 + 들소 떼 판 컷
# 카드 = make (옻칠 널판 + 운문 · 소품), 판 = make_board (대상만, 크게). 오방색 · 흰 테 · 먹선, 둥글둥글 금지.
CLOUD['storm'] = ('#8a96b4', '#3c4766', '#161c30')
CLOUD['gas'] = ('#e6ec9a', '#a8b83a', '#4e5a14')
CLOUD['smoke'] = ('#d8d2c4', '#8e887c', '#3e3a34')
BRZ = dict(dk='#2e2410', base='#6e5a2a', mid='#a08a4a', li='#d6c27e', glint='#fff4c8')    # 놋쇠 (총통)


def _rot(F):
    return math.degrees(math.atan2(F.R[1, 0], F.R[0, 0]))


def _sub(X, o, rot=0.0, s=1.0):
    """X 안의 국소 점 o 를 원점으로, rot 도 더 돌린 하위 좌표."""
    return Xf(X([o])[0], X.s * s, rot + _rot(X), X.fx < 0)


def _spark(pt, c, r, rng, n=6, col='#f4c86a'):
    for k in range(n):
        a = math.radians(rng.uniform(0, 360))
        q = np.asarray(c) + np.array([math.cos(a), math.sin(a)]) * r * rng.uniform(0.7, 1.3)
        pt.fill(circ(q, r * rng.uniform(0.06, 0.1), 8), col)


# ===================================================================== 박격포 (완구 · 비격진천뢰)
def draw_mortar(pt, X, seed=61, board=False):
    """나무 포가 위에 하늘로 높이 든 놋쇠 완구 (주둥이가 사발처럼 벌어짐), 입에 비격진천뢰. 국소: 바닥 y 120."""
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    # -- 포가: 뒤 다리 · 바닥 틀
    for x0, x1 in ((-170, -200), (150, 190)):
        pt.line(X([(x0 * 0.7, 40), (x1, 122)]), X.w(10), WOOD['dk'], prof=even)
        pt.line(X([(x0 * 0.7, 40), (x1, 122)]), X.w(6.5), mixc(WOOD['base'], '#1a0c08', 0.4), prof=even)
    bed = X([(-230, 70), (230, 70), (230, 108), (-230, 108)])
    pt.fill(bed, WOOD['dk'], rough=0.3)
    pt.fill(X([(-224, 75), (224, 75), (224, 102), (-224, 102)]), WOOD['base'], rough=0.4, brush=0)
    pt.line(X([(-224, 78), (224, 78)]), X.w(1.6), WOOD['li'], prof=even, alpha=0.8)
    hwi_band(pt, X, -224, 75, 102)
    hwi_band(pt, X, 224 - sum(w for _, w in HWI), 75, 102, flip=True)
    pt.outline(bed, X.w(1.1), '#efe9d8', seg_len=60, alpha=0.7)
    for x in (-150, 150):        # 바닥 받침 발
        q = X([(x - 26, 104), (x + 26, 104), (x + 32, 124), (x - 32, 124)])
        pt.fill(q, WOOD['dk'], rough=0.2)
        pt.fill(X([(x - 20, 108), (x + 20, 108), (x + 24, 120), (x - 24, 120)]), WOOD['mid'], rough=0.3)
    # -- 포신 (축 F: 뒤 -> 주둥이), 귀축 (0, -40), 하늘로 52 도
    F = _sub(X, (0, -40), -52, 1.45)
    pt.fill(F(np.vstack([arc((-150, 0), 32, 90, 270, 16)])), BRZ['dk'], rough=0.2)      # 꽁무니 둥근 끝
    tube(pt, F, -150, -60, 0, 32, 38, (BRZ['dk'], BRZ['base'], BRZ['mid'], BRZ['li'], BRZ['glint']))
    tube(pt, F, -60, 40, 0, 46, 52, (BRZ['dk'], BRZ['base'], BRZ['mid'], BRZ['li'], BRZ['glint']))
    tube(pt, F, 40, 116, 0, 54, 76, (BRZ['dk'], BRZ['base'], BRZ['mid'], BRZ['li'], BRZ['glint']))
    for x, r, w in ((-148, 36, 6), (-96, 40, 7), (-60, 50, 8), (-6, 54, 9), (40, 58, 8), (116, 82, 9)):
        ring(pt, F, x, 0, r, w, BRZ)
    pt.fill(F(circ((-134, 0), 6, 10)), '#1a1008')       # 심지 구멍
    # 새긴 글자 띠 (명문: 짧은 먹 획 몇)
    for k in range(5):
        x = -40 + k * 14
        pt.line(F([(x, -22), (x, -6)]), F.w(1.6), BRZ['dk'], prof=even, alpha=0.85)
        pt.line(F([(x - 4, -14), (x + 4, -14)]), F.w(1.2), BRZ['dk'], prof=even, alpha=0.85)
    # 주둥이 (사발 입) + 입에 걸친 비격진천뢰
    mouth = F(arc((122, 0), 80, 0, 360, 40, rx=18))[:-1]
    pt.fill(mouth, BRZ['li'], rough=0.2)
    pt.fill(F(arc((124, 0), 68, 0, 360, 36, rx=13))[:-1], '#120c08', rough=0.2)
    bc = F([(150, -6)])[0]
    br = F.w(50)
    pt.fill(circ(bc, br, 40), '#14161a', rough=0.3)
    pt.fill(circ(bc + _dir(X, (-12, -12)) * X.s, br * 0.7, 32), '#2e3238', rough=0.6, brush=30)
    pt.fill(circ(bc + _dir(X, (-22, -24)) * X.s, br * 0.28, 20), '#5a6068', rough=0.8, alpha=0.8)
    for P in (arc((0, 0), 1, -90, 90, 24, rx=0.26), arc((0, 0), 0.26, 0, 180, 24, rx=1)):
        P = bc + np.asarray(P) * br * 0.99
        pt.line(P, F.w(3.4), '#6a5a3a', prof=even)
        pt.line(P, F.w(2), GD['base'], prof=even)
    pt.outline(circ(bc, br, 40), F.w(1.2), '#efe9d8', seg_len=60, alpha=0.8)
    tip = bc + _dir(X, (34, -40)) * X.s
    pt.line(spline([bc + _dir(X, (10, -46)) * X.s, bc + _dir(X, (22, -60)) * X.s, tip], 4), X.w(2.4), '#c9a46a',
            prof=even)
    flame_tufts(pt, [(tip, tip + _dir(X, (30, -40)) * X.s, X.w(10), 0.2, 0.3),
                     (tip, tip + _dir(X, (-10, -44)) * X.s, X.w(8), -0.2, -0.3)],
                ('#f4c86a', '#e3822e', '#9a4a18'), lines=2)
    # -- 포가 앞 볼판 (귀축을 잡음): 붉은 판 · 초록 속판 · 운문 · 금 귀축
    cheek = S([(-96, 100), (86, 100), (52, 20), (20, -56), (-26, -58), (-64, 0)], 4)
    pt.mask(cheek, 'mo_c', rough=0.2)
    pt.fill(cheek, WOOD['dk'], rough=0.3)
    pt.fill(S([(-84, 92), (76, 92), (46, 22), (16, -46), (-22, -48), (-56, 2)], 4), WOOD['base'], rough=0.4,
            brush=0)
    pt.fill(S([(-60, 86), (50, 86), (34, 46), (-42, 46)], 3), GRN['base'], rough=0.3, clip='mo_c')
    pt.line(X([(-56, 50), (38, 50)]), X.w(1.6), GRN['li'], prof=even, alpha=0.8)
    pt.outline(cheek, X.w(1.3), '#efe9d8', seg_len=60, alpha=0.85)
    tc = X([(0, -40)])[0]
    pt.fill(circ(tc, X.w(16), 18), GD['dk'], rough=0.1)
    pt.fill(circ(tc, X.w(11), 16), GD['base'], rough=0.1)
    pt.fill(circ(tc - X.w(3), X.w(4), 8), GD['li'])
    for x in (-80, 70):
        pt.fill(circ(X([(x, 90)])[0], X.w(5), 10), GD['base'])
    if not board:
        _spark(pt, tip, X.w(40), rng, 6)


def paint_mortar():
    if BOARD:
        return make_board(lambda pt: draw_mortar(pt, Xf((470, 560), 1.5), board=True), 1000, 900, seed=63)
    w, h = 1000, 860

    def draw(pt):
        cloud(pt, (170, 140), 0.8, 'green', tail=0.7)
        cloud(pt, (860, 720), 0.7, 'blue', flip=True, tail=0.6)
        cloud(pt, (820, 150), 0.6, 'smoke', flip=True, tail=0.8)
        draw_mortar(pt, Xf((470, 560), 1.32))
    bp = [(26, 30), (976, 24), (972, 832), (30, 826)]
    return make(draw, w, h, bp, seed=61, flake=0.55)


# ===================================================================== 웜홀 (삼태극 회오리)
def draw_wormhole(pt, X, seed=71, board=False):
    """빨아들이는 회오리: 바깥 휘감는 오방색 꼬리 여섯 -> 단청 띠 고리 -> 삼태극 소용돌이 -> 검은 눈. 국소: 가운데 (0, 0)."""
    rng = np.random.default_rng(seed)
    R = 170
    # -- 바깥 꼬리 (운문 꼬리처럼 안으로 말려 들어감)
    fams = [('#a9bbdf', '#3d5da8', '#1f3270'), ('#f2a36c', '#d4472a', '#8e2a1b'), ('#8fd08a', '#2f9358', '#165034'),
            ('#f3d58a', '#d9a03c', '#8e5a1a'), ('#a9bbdf', '#3d5da8', '#1f3270'), ('#f2a36c', '#d4472a', '#8e2a1b')]
    for k in range(6):
        a0 = k * 60 + 10
        t = np.linspace(0, 1, 60)
        ang = np.radians(a0 + 120 * t)
        r = R * (1.95 - 0.95 * t)
        path = np.stack([np.cos(ang) * r, np.sin(ang) * r], 1)
        wd = 6 + 26 * np.sin(np.pi * np.clip(t * 1.1, 0, 1)) ** 0.8
        poly = X(ribbon_poly(path, wd))
        li, mid, dk = fams[k]
        pt.fill(poly, dk, rough=0.4)
        pt.fill(X(ribbon_poly(path, wd * 0.6)), mid, rough=0.5, brush=0)
        pt.line(X(path[8:50] + normals(path)[0][8:50] * (wd[8:50, None] * 0.2)), X.w(2.2), li, dry=0.3)
        pt.outline(poly, X.w(1.4), '#efe9d8', seg_len=60)
        # 꼬리 끝 말림 (바깥)
        c = path[0]
        pt.line(X(spiral(c, 18, 3, math.degrees(ang[0]) + 90, -1.1, 26)), X.w(4), dk,
                prof=lambda m: press(m, 0.05, 0.5, 0.8, 0.1))
        pt.line(X(spiral(c, 22, 5, math.degrees(ang[0]) + 95, -1.0, 26)), X.w(1.6), '#efe9d8',
                prof=lambda m: press(m, 0.05, 0.5, 0.6, 0.1))
    # -- 단청 띠 고리 (붉은 · 금 · 푸른 칸)
    pt.fill(X(circ((0, 0), R + 26, 72)), '#1a1410', rough=0.2)
    n = 24
    for k in range(n):
        a0, a1 = 360 * k / n + 1.5, 360 * (k + 1) / n - 1.5
        q = np.vstack([arc((0, 0), R + 22, a0, a1, 6), arc((0, 0), R + 4, a1, a0, 6)])
        pt.fill(X(q), ('#d4472a', '#d9a03c', '#3d5da8', '#2f9358')[k % 4], rough=0.2)
        pt.fill(X(circ(((R + 13) * math.cos(math.radians((a0 + a1) / 2)), (R + 13) * math.sin(math.radians((a0 + a1) / 2))),
                       3.2, 8)), '#efe9d8')
    pt.outline(X(circ((0, 0), R + 26, 72)), X.w(1.6), '#efe9d8', seg_len=70)
    # -- 삼태극 소용돌이 (붉 · 푸 · 노, 안으로 230 도 감김)
    def bound(a):
        s = np.linspace(0, 1, 40)
        return np.stack([np.cos(np.radians(a + 230 * s)) * R * (1 - s), np.sin(np.radians(a + 230 * s)) * R * (1 - s)], 1)
    cols = [('#d4472a', '#ee8a5c', '#8e2a1b'), ('#3d5da8', '#7d9bd6', '#1f3270'), ('#d9a03c', '#f0cf7a', '#8e5a1a')]
    for k in range(3):
        a = k * 120 - 90
        poly = np.vstack([arc((0, 0), R, a, a + 120, 30), bound(a + 120), bound(a)[::-1]])
        pt.mask(X(poly), 'wh' + str(k), rough=0.1)
        pt.fill(X(poly), cols[k][0], rough=0.2)
        inner = np.vstack([arc((0, 0), R * 0.86, a + 14, a + 106, 24), bound(a + 104)[6:30] * 0.98,
                           bound(a + 16)[6:30][::-1] * 0.98])
        pt.fill(X(inner), cols[k][1], rough=1.5, alpha=0.55, clip='wh' + str(k), brush=0)
        pt.line(X(bound(a + 60)[2:34]), X.w(1.8), cols[k][2], dry=0.3, clip='wh' + str(k), alpha=0.7)
    for k in range(3):
        pt.line(X(bound(k * 120 - 90)), X.w(2.4), '#efe9d8', prof=lambda m: press(m, 0.05, 0.4, 1, 0.2))
    pt.outline(X(circ((0, 0), R, 64)), X.w(1.2), '#efe9d8', seg_len=60)
    # -- 검은 눈 (구멍) + 금 테
    pt.fill(X(circ((0, 0), 36, 32)), GD['base'], rough=0.2)
    pt.fill(X(circ((0, 0), 30, 30)), '#0a0808', rough=0.2)
    pt.fill(X(circ((-6, -6), 12, 16)), '#2a2238', rough=0.6, alpha=0.8)
    pt.line(X(spiral((0, 0), 26, 4, 0, -1.2, 40)), X.w(1.2), '#7d9bd6', prof=even, alpha=0.7)
    # -- 빨려드는 조각 (작은 운문 · 돌 부스러기)
    if not board:
        for k in range(7):
            a = math.radians(rng.uniform(0, 360))
            rr = rng.uniform(R * 1.7, R * 2.3)
            c = X([(math.cos(a) * rr, math.sin(a) * rr)])[0]
            pt.fill(circ(c, X.w(rng.uniform(4, 8)), 8), rng.choice(['#efe9d8', '#d9a03c', '#7d9bd6']))


def paint_wormhole():
    if BOARD:
        return make_board(lambda pt: draw_wormhole(pt, Xf((500, 500), 1.2), board=True), 1000, 1000, seed=73)
    w, h = 1000, 1000

    def draw(pt):
        cloud(pt, (130, 860), 0.7, 'green', tail=0.6)
        cloud(pt, (880, 130), 0.7, 'red', flip=True, tail=0.6)
        draw_wormhole(pt, Xf((500, 500), 1.2))
    bp = [(30, 26), (974, 32), (970, 972), (26, 966)]
    return make(draw, w, h, bp, seed=71, flake=0.55)


# ===================================================================== 점착 지대 (옹기 + 조청)
ONG = dict(dk='#1e100a', base='#4a2818', mid='#6e3e22', li='#a06a40', glaze='#c89058')
AMB = dict(dk='#7a3a08', base='#d0841a', mid='#e8a83a', li='#ffd878', glint='#fff6d8')


def draw_jar(pt, X, seed=81, board=False):
    """조청이 넘쳐 흐르는 옹기 (손가락으로 그은 난초 무늬 · 금줄). 국소: 바닥 y 170, 입 y -150."""
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    # -- 바닥 조청 웅덩이 (넓게 퍼짐 = 잡는 자리)
    pool = S([(-300, 168), (-220, 148), (-60, 150), (120, 146), (280, 152), (330, 172), (250, 196), (60, 204),
              (-140, 202), (-280, 192)], 5)
    pt.fill(pool, AMB['dk'], rough=0.6)
    pt.fill(S([(-270, 168), (-180, 156), (60, 158), (250, 160), (296, 174), (200, 188), (-100, 192), (-250, 186)], 5),
            AMB['base'], rough=0.8, brush=0)
    pt.line(O([(-220, 166), (-60, 162), (120, 160), (230, 166)], 5), X.w(2.4), AMB['li'], dry=0.4, alpha=0.9)
    pt.outline(pool, X.w(1.2), '#efe9d8', seg_len=50, alpha=0.75)
    # -- 항아리 몸
    prof = [(-92, -150), (-124, -130), (-176, -80), (-200, -10), (-190, 70), (-160, 130), (-112, 170), (112, 170),
            (160, 130), (190, 70), (200, -10), (176, -80), (124, -130), (92, -150)]
    body = S(prof, 6)
    pt.mask(body, 'jr', rough=0.2)
    pt.fill(body, ONG['base'], rough=0.3)
    pt.fill(S([(-196, -40), (-150, -100), (-110, -80), (-140, 40), (-150, 150), (-190, 60)]), ONG['dk'], alpha=0.7,
            clip='jr', rough=3, brush=90)
    pt.fill(S([(120, -110), (180, -60), (190, 60), (150, 150), (130, 60), (110, -40)]), ONG['dk'], alpha=0.5, clip='jr',
            rough=3, brush=90)
    pt.fill(S([(-90, -110), (-40, -126), (-30, 60), (-60, 150), (-90, 40)]), ONG['mid'], alpha=0.8, clip='jr', rough=3,
            brush=90)
    pt.line(O([(-66, -100), (-74, 0), (-70, 120)], 4), X.w(5), ONG['glaze'], clip='jr', dry=0.5, alpha=0.7)
    # 어깨 띠 + 손가락 무늬 (난초 잎 세 획 · 둥근 파도 띠)
    pt.line(O([(-178, -70), (-90, -92), (0, -96), (90, -92), (178, -70)], 5), X.w(2.2), ONG['li'], clip='jr',
            prof=even, alpha=0.9)
    xs = np.linspace(-170, 170, 90)
    pt.line(X(np.stack([xs, -80 + 10 * np.sin(xs / 16) + 0.0006 * xs ** 2], 1)), X.w(1.8), ONG['li'], clip='jr',
            prof=even, alpha=0.85)
    for (b, m, t) in (((-40, 120), (-80, 20), (-150, -40)), ((-20, 120), (10, 10), (90, -46)),
                      ((0, 124), (-10, 40), (30, -30)), ((10, 120), (70, 60), (150, 30))):
        pt.line(O([b, m, t], 6), X.w(4.2), ONG['li'], clip='jr', prof=lambda m: press(m, 0.05, 0.6, 0.5, 0.05),
                dry=0.3, alpha=0.9)
    pt.outline(body, X.w(1.2), '#efe9d8', seg_len=60, alpha=0.6)
    pt.outline(body, X.w(0.8), ONG['dk'], seg_len=60)
    # 입 (전) + 안 어둠
    lip = X(arc((0, -150), 18, 0, 360, 40, rx=100))[:-1]
    pt.fill(lip, ONG['li'], rough=0.2)
    pt.fill(X(arc((0, -150), 12, 0, 360, 36, rx=84))[:-1], ONG['dk'], rough=0.2)
    # -- 금줄 (새끼줄 + 붉은 고추 · 숯 · 흰 종이)
    rope = O([(-140, -116), (-60, -104), (40, -104), (140, -116)], 6)
    pt.line(rope, X.w(6), '#6e5a2a', prof=even)
    pt.line(rope, X.w(4), '#c8a860', prof=even)
    for k in range(14):
        i = int(len(rope) * (k + 0.5) / 14)
        pt.line([rope[i] + X.w(1) * np.array([-3, -4]), rope[i] + X.w(1) * np.array([3, 4])], X.w(1.2), '#6e5a2a',
                prof=even)
    for x, kind in ((-90, 'pep'), (-40, 'paper'), (10, 'pep'), (60, 'char'), (110, 'pep')):
        a = rope[int(len(rope) * (x + 150) / 300)]
        if kind == 'pep':
            pp = [a, a + _dir(X, (4, 30)) * X.s, a + _dir(X, (-2, 58)) * X.s]
            pt.line(spline(pp, 4), X.w(7), '#8e1a10', prof=lambda m: press(m, 0.1, 0.8, 0.7, 0.1))
            pt.line(spline(pp, 4), X.w(4.5), '#d4301e', prof=lambda m: press(m, 0.1, 0.8, 0.7, 0.1))
            pt.fill(circ(a, X.w(4), 8), '#2f9358')
        elif kind == 'paper':
            pt.fill([a + X.w(1) * np.array(v) for v in ((-8, 0), (8, 0), (10, 40), (-6, 40))], '#efe9d8', rough=0.3)
        else:
            pt.fill([a + X.w(1) * np.array(v) for v in ((-9, 2), (9, 2), (11, 22), (-8, 24))], '#141210', rough=0.6)
    # -- 넘쳐 흐르는 조청 (입 위 소복 + 몸을 타고 긴 방울)
    top = S([(-104, -152), (-70, -180), (-30, -172), (10, -196), (60, -180), (106, -166), (110, -146), (60, -136),
             (-60, -136)], 5)
    pt.fill(top, AMB['base'], rough=0.3)
    pt.fill(S([(-70, -164), (-20, -180), (40, -176), (70, -162), (10, -156)], 4), AMB['li'], rough=0.5, alpha=0.9)
    for x0, L, wd in ((-98, 200, 10), (-30, 70, 8), (40, 250, 11), (96, 110, 9)):
        y0 = -146
        xe = x0 * (1.2 + 0.3 * L / 270)
        pth = spline([(x0, y0), (x0 * 1.55 + 6, y0 + 50), (xe * 1.2 - 8, y0 + L * 0.6), (xe * 1.24, y0 + L)], 8)
        pth[:, 0] = np.clip(pth[:, 0], -200, 200)
        wdp = wd * press(len(pth), 0.05, 0.2, 1.0, 0.6)
        wdp[-8:] *= np.linspace(1.0, 1.5, 8)
        drip = X(ribbon_poly(pth, wdp))
        pt.fill(drip, AMB['dk'], rough=0.3)
        pt.fill(X(ribbon_poly(pth, wdp * 0.7)), AMB['base'], rough=0.4)
        pt.line(X(pth[3:-4] + np.array([-wd * 0.25, 0])), X.w(wd * 0.18), AMB['li'], dry=0.3, alpha=0.9)
        pt.fill(X(circ(pth[-1] + np.array([-wd * 0.3, -wd * 0.2]), wd * 0.32, 10)), AMB['glint'], alpha=0.9)
        pt.outline(drip, X.w(1.0), '#efe9d8', seg_len=50, alpha=0.7)
    pt.outline(top, X.w(1.2), '#efe9d8', seg_len=50, alpha=0.8)
    pt.fill(X(circ((-30, -172), 6, 10)), AMB['glint'])
    if not board:     # 걸려 든 깃털 · 발자국 (잡힘)
        for k in range(3):
            c = X([(-250 + k * 220 + rng.uniform(-20, 20), 178)])[0]
            pt.line([c, c + _dir(X, (rng.uniform(-30, 30), -40)) * X.s], X.w(3), '#efe9d8',
                    prof=lambda m: press(m, 0.05, 0.6, 0.6, 0.05), alpha=0.85)


def paint_jar():
    if BOARD:
        return make_board(lambda pt: draw_jar(pt, Xf((500, 520), 1.4), board=True), 1000, 1000, seed=83)
    w, h = 1000, 900

    def draw(pt):
        cloud(pt, (160, 140), 0.75, 'blue', tail=0.7)
        cloud(pt, (860, 150), 0.6, 'red', flip=True, tail=0.6)
        draw_jar(pt, Xf((500, 480), 1.45))
        for c, sd in (((110, 760), 7), ((900, 770), 8)):
            grass(pt, c, 1.0, sd)
    bp = [(26, 28), (976, 34), (970, 872), (32, 866)]
    return make(draw, w, h, bp, seed=81, flake=0.55)


# ===================================================================== 뇌운 (먹구름 운문 + 벼락 셋)
def bolt_poly(pts, w0, w1):
    P = np.asarray(pts, float)
    return ribbon_poly(P, np.linspace(w0, w1, len(P)))


def draw_thundercloud(pt, X, seed=91, board=False):
    """먹빛 운문 덩어리에서 벼락 세 줄기가 꺾이며 내리꽂힘. 국소: 구름 가운데 (0, -120), 땅 y 260."""
    rng = np.random.default_rng(seed)
    # -- 벼락 (구름 뒤에서 시작)
    for k, (x0, x1, L) in enumerate(((-170, -230, 380), (10, 40, 420), (180, 250, 360))):
        pts = [(x0, -110)]
        n = 6
        for i in range(1, n + 1):
            t = i / n
            pts.append((x0 + (x1 - x0) * t + (34 if i % 2 else -30) * (1 - t * 0.4), -110 + L * t))
        poly = X(bolt_poly(pts, 30, 6))
        pt.fill(poly, '#8e2a1b', rough=0.2)
        pt.fill(X(bolt_poly(pts, 23, 4)), '#d9a03c', rough=0.3)
        pt.fill(X(bolt_poly(pts, 9, 1.5)), '#fff2b0', rough=0.3)
        pt.outline(poly, X.w(1.4), '#efe9d8', seg_len=50)
        # 곁가지
        i = 3
        q = [pts[i], (pts[i][0] + (40 if k % 2 else -44), pts[i][1] + 40), (pts[i][0] + (24 if k % 2 else -60), pts[i][1] + 90)]
        pt.fill(X(bolt_poly(q, 8, 1.5)), '#d9a03c', rough=0.2)
        pt.outline(X(bolt_poly(q, 8, 1.5)), X.w(1.0), '#efe9d8', seg_len=40)
        if not board:          # 땅에 닿은 불똥
            e = X([pts[-1]])[0]
            flame_tufts(pt, [(e, e + _dir(X, (-30, -26)) * X.s, X.w(8), -0.2, -0.3),
                             (e, e + _dir(X, (30, -26)) * X.s, X.w(8), 0.2, 0.3)],
                        ('#f4c86a', '#e3822e', '#9a4a18'), lines=1)
    # -- 먹구름: 운문 여러 겹 (뒤 큰 것 -> 앞)
    for c, s, kind, fl in (((-200, -170), 1.9, 'storm', False), ((190, -180), 2.0, 'storm', True),
                           ((0, -210), 2.3, 'storm', False), ((-120, -100), 1.6, 'blue', True),
                           ((130, -96), 1.7, 'storm', False), ((10, -110), 1.5, 'storm', True)):
        cloud(pt, X([c])[0], X.s * s, kind, flip=fl, tail=0.7, rot=_rot(X))
    # 구름 속 번쩍 (노란 획)
    for c in ((-60, -170), (90, -150)):
        q = X([c, (c[0] + 20, c[1] + 16), (c[0] + 6, c[1] + 22), (c[0] + 30, c[1] + 44)])
        pt.line(q, X.w(3), '#f0cf7a', prof=even, alpha=0.9)
    if not board:
        for k in range(10):    # 빗줄기
            x = rng.uniform(-320, 320)
            y = rng.uniform(-40, 160)
            pt.line(X([(x, y), (x - 10, y + 40)]), X.w(1.4), '#a9bbdf', prof=even, alpha=0.6)


def paint_thundercloud():
    if BOARD:
        return make_board(lambda pt: draw_thundercloud(pt, Xf((500, 400), 1.2), board=True), 1000, 860, seed=93)
    w, h = 1000, 900

    def draw(pt):
        draw_thundercloud(pt, Xf((500, 450), 1.05))
        for c, sd in (((160, 780), 9), ((520, 790), 10), ((860, 780), 11)):
            grass(pt, c, 1.0, sd)
    bp = [(26, 28), (976, 34), (970, 872), (32, 866)]
    return make(draw, w, h, bp, seed=91, flake=0.55)


# ===================================================================== 전쟁 북 (장구)
def draw_janggu(pt, X, seed=101, board=False):
    """옆으로 누운 장구: 붉은 칠 허리 (오방 띠 · 금 고리), 흰 가죽 두 면, 붉은 · 푸른 조임줄, 위에 궁채 · 열채.
    국소: 가운데 (0, 0), 면 반지름 140."""
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    R = 140
    xl, xr = -230, 230
    # -- 왼 면 (뒤로 보이는 테만)
    lh = X(arc((xl, 0), R, 0, 360, 48, rx=46))[:-1]
    pt.fill(lh, '#8e2a1b', rough=0.2)
    pt.fill(X(arc((xl + 4, 0), R * 0.9, 0, 360, 44, rx=38))[:-1], '#c9bfa8', rough=0.3)
    pt.outline(lh, X.w(1.2), '#efe9d8', seg_len=60)
    # -- 몸통 (사발 둘 + 잘록한 허리)
    top = [(-214, -118), (-150, -100), (-80, -62), (-30, -40), (30, -40), (80, -62), (150, -100), (214, -118)]
    prof = top + [(x, -y) for x, y in top[::-1]]
    body = S(prof, 6)
    pt.mask(body, 'jg', rough=0.2)
    pt.fill(body, '#9c2a18', rough=0.3)
    pt.fill(S([(-210, -100), (-140, -84), (-60, -44), (60, -44), (140, -84), (210, -100), (200, -60), (60, -18),
               (-60, -18), (-200, -60)]), '#e0583a', alpha=0.75, clip='jg', rough=2, brush=0)
    pt.fill(S([(-210, 100), (-60, 40), (60, 40), (210, 100), (200, 120), (-200, 120)]), '#4a0e08', alpha=0.6,
            clip='jg', rough=2)
    pt.line(O([(-200, -88), (-70, -40), (70, -40), (200, -88)], 5), X.w(2), '#f6c0a0', clip='jg', dry=0.4, alpha=0.8)
    # 허리 금 고리 · 양 끝 오방 띠 (머리초)
    for x in (-40, 40):
        pt.fill(X([(x - 8, -60), (x + 8, -60), (x + 8, 60), (x - 8, 60)]), GD['base'], clip='jg', rough=0.2)
        pt.line(X([(x - 3, -50), (x - 3, 20)]), X.w(2), GD['li'], clip='jg', dry=0.3)
    for sgn in (-1, 1):
        x0 = sgn * 196
        seq = [('#efe9d8', 5), ('#3d5da8', 7), ('#efe9d8', 4), ('#2f9358', 7), ('#efe9d8', 4), ('#d9a03c', 7)]
        x = x0
        for col, wd in seq:
            xa = x if sgn < 0 else x - wd
            pt.fill(X([(xa, -140), (xa + wd, -140), (xa + wd, 140), (xa, 140)]), col, clip='jg', rough=0.2)
            x += wd * (1 if sgn < 0 else -1)
    if not board:
        lotus(pt, X([(-118, 0)])[0], X.w(30), rot=10)
        lotus(pt, X([(118, 0)])[0], X.w(30), rot=-10)
    pt.outline(body, X.w(1.3), '#efe9d8', seg_len=60, alpha=0.85)
    # -- 조임줄: 왼 테 -> 오른 테 W 꼴 (붉 · 푸 번갈아) + 가죽 조이개
    ys = np.linspace(-120, 120, 9)
    for k in range(len(ys) - 1):
        a = (xl + 20, ys[k] if k % 2 == 0 else ys[k + 1])
        b = (xr - 26, ys[k + 1] if k % 2 == 0 else ys[k])
        col = ('#d4472a', '#8e2a1b') if k % 2 == 0 else ('#3d5da8', '#1f3270')
        pt.line(X([a, b]), X.w(4), col[1], prof=even)
        pt.line(X([a, b]), X.w(2.6), col[0], prof=even)
        m = (np.array(a) * 0.3 + np.array(b) * 0.7)
        pt.fill(X([m + [-10, -7], m + [10, -7], m + [10, 7], m + [-10, 7]]), '#c8a868', rough=0.2)
        pt.outline(X([m + [-10, -7], m + [10, -7], m + [10, 7], m + [-10, 7]]), X.w(0.8), '#3a2414', seg_len=30)
    # -- 오른 면 (가죽 앞면, 붉은 테 + 푸른 테 + 가운데 태극 점)
    rh = X(arc((xr, 0), R, 0, 360, 56, rx=58))[:-1]
    pt.fill(rh, '#8e2a1b', rough=0.2)
    pt.fill(X(arc((xr, 0), R * 0.94, 0, 360, 52, rx=53))[:-1], '#3d5da8', rough=0.2)
    pt.fill(X(arc((xr + 2, 0), R * 0.86, 0, 360, 52, rx=48))[:-1], '#e8dcc0', rough=0.3)
    pt.fill(X(arc((xr - 6, -16), R * 0.6, 0, 360, 40, rx=30))[:-1], '#fff6e6', rough=1.0, alpha=0.6)
    tg = X(arc((xr + 4, 0), 30, 0, 360, 30, rx=13))[:-1]
    pt.fill(tg, '#3d5da8', rough=0.1)
    pt.fill(X(np.vstack([arc((xr + 4, 0), 30, -90, 90, 16, rx=13), arc((xr + 4, 15), 15, 90, -90, 10, rx=6.5),
                         arc((xr + 4, -15), 15, 90, 270, 10, rx=6.5)])), '#d4472a', rough=0.1)
    for k in range(16):          # 테 못 (흰 점)
        a = math.radians(k * 22.5)
        pt.fill(X(circ((xr + math.cos(a) * 52, math.sin(a) * R * 0.9), 3, 8)), '#efe9d8')
    pt.outline(rh, X.w(1.4), '#efe9d8', seg_len=60)
    # -- 채: 궁채 (둥근 머리) · 열채 (가는 대)
    st = O([(-60, -250), (60, -200), (170, -120)], 4)
    pt.line(st, X.w(7), '#3a2414', prof=even)
    pt.line(st, X.w(4.5), '#c9a46a', prof=even)
    pt.fill(X(circ((-64, -252), 17, 18)), '#3a2414', rough=0.1)
    pt.fill(X(circ((-66, -254), 13, 16)), '#d9a03c', rough=0.1)
    st2 = O([(40, -260), (150, -190), (260, -96)], 4)
    pt.line(st2, X.w(4), '#2a3a1a', prof=even)
    pt.line(st2, X.w(2.4), '#9ab86a', prof=even)
    for f in (0.25, 0.5, 0.75):
        i = int(len(st2) * f)
        pt.line([st2[i] + X.w(1) * np.array([-4, -4]), st2[i] + X.w(1) * np.array([4, 4])], X.w(1.6), '#2a3a1a',
                prof=even)
    # 술 (궁채 끝)
    for k in range(5):
        b = X([(-60, -236)])[0]
        pt.line([b, b + _dir(X, (-20 + k * 8, 50)) * X.s], X.w(2.4), '#d4472a', prof=lambda m: press(m, 0.1, 0.8, 0.8, 0.1))


def paint_janggu():
    if BOARD:
        return make_board(lambda pt: draw_janggu(pt, Xf((500, 440), 1.35), board=True), 1000, 800, seed=103)
    w, h = 1000, 860

    def draw(pt):
        sound_rings(pt, (500, 500), 1.05)
        cloud(pt, (140, 760), 0.7, 'green', tail=0.6)
        cloud(pt, (880, 120), 0.6, 'blue', flip=True, tail=0.6)
        draw_janggu(pt, Xf((490, 500), 1.28))
    bp = [(26, 30), (976, 24), (972, 832), (30, 826)]
    return make(draw, w, h, bp, seed=101, flake=0.55)


# ===================================================================== 법륜 (불꽃 두른 금 바퀴)
def draw_dharma(pt, X, seed=111, board=False, far=False):
    """여덟 살 금 바퀴: 살 끝 보주 · 남색 속판 · 가운데 연꽃, 둘레에 돌며 타오르는 화염문. 국소: 가운데 (0, 0)."""
    dim = (lambda h: mixc(h, '#1a0c08', 0.4)) if far else (lambda h: h)
    R = 150
    # -- 화염문 (바퀴 둘레, 도는 쪽으로 휨)
    roots = []
    for k in range(12):
        a = math.radians(k * 30 + 8)
        d = np.array([math.cos(a), math.sin(a)])
        b = X([d * (R + 4)])[0]
        t = X([d * (R + 74) + np.array([-d[1], d[0]]) * 40])[0]
        roots.append((b, t, X.w(26), 0.3, 0.35))
    fam = ('#f4c86a', '#e3822e', '#9a4a18') if not far else ('#c8904a', '#9a4a20', '#5a2a10')
    flame_tufts(pt, roots, fam, lines=2)
    # -- 바퀴: 테 (금) + 속판 (남색)
    pt.fill(X(circ((0, 0), R + 16, 72)), dim('#3a2410'), rough=0.2)
    pt.fill(X(circ((0, 0), R + 10, 72)), dim(GD['base']), rough=0.3, brush=0)
    pt.line(X(arc((0, 0), R + 6, 190, 290, 30)), X.w(3), dim(GD['li']), dry=0.3)
    pt.fill(X(circ((0, 0), R - 12, 64)), dim('#1f3270'), rough=0.2)
    pt.fill(X(circ((-14, -14), R - 50, 48)), dim('#3d5da8'), rough=2, alpha=0.5, brush=0)
    for k in range(32):          # 테 위 구슬 띠
        a = math.radians(k * 360 / 32)
        pt.fill(X(circ(((R - 0) * math.cos(a), (R - 0) * math.sin(a)), 3.4, 8)), dim('#efe9d8'))
    # -- 살 여덟 (금, 가운데 붉은 줄) + 살 끝 보주 (테 밖으로)
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        d = np.array([math.cos(a), math.sin(a)])
        n_ = np.array([-d[1], d[0]])
        sp = X([d * 40 + n_ * 9, d * (R - 8) + n_ * 6, d * (R - 8) - n_ * 6, d * 40 - n_ * 9])
        pt.fill(sp, dim(GD['dk']), rough=0.2)
        pt.fill(X([d * 44 + n_ * 6, d * (R - 12) + n_ * 4, d * (R - 12) - n_ * 1, d * 44 - n_ * 2]), dim(GD['li']),
                rough=0.2)
        pt.line(X([d * 50, d * (R - 20)]), X.w(1.6), dim('#d4472a'), prof=even)
        c = d * (R + 26)
        pt.fill(X(circ(c, 15, 18)), dim(GD['dk']), rough=0.1)
        pt.fill(X(circ(c, 11, 16)), dim('#d4472a' if k % 2 else '#2f9358'), rough=0.1)
        pt.fill(X(circ(c - d * 3 - n_ * 3, 4, 8)), '#efe9d8', alpha=0.9)
        pt.line(X([d * (R + 8), d * (R + 12)]), X.w(6), dim(GD['base']), prof=even)
    pt.outline(X(circ((0, 0), R + 16, 72)), X.w(1.5), '#efe9d8', seg_len=70)
    pt.outline(X(circ((0, 0), R - 12, 64)), X.w(1.0), '#efe9d8', seg_len=70, alpha=0.7)
    # -- 바퀴통: 연꽃 + 삼보 소용돌이
    pt.fill(X(circ((0, 0), 52, 40)), dim(GD['dk']), rough=0.1)
    lotus(pt, X([(0, 0)])[0], X.w(48), rot=0)
    pt.fill(X(circ((0, 0), 14, 20)), dim('#3d5da8'), rough=0.1)
    pt.line(X(spiral((0, 0), 11, 2, 0, -1.2, 24)), X.w(1.4), '#efe9d8', prof=even)


def paint_dharma():
    if BOARD:
        return make_board(lambda pt: draw_dharma(pt, Xf((500, 500), 1.6), board=True), 1000, 1000, seed=113)
    w, h = 1000, 1000

    def draw(pt):
        cloud(pt, (150, 860), 0.75, 'green', tail=0.6)
        cloud(pt, (860, 870), 0.7, 'red', flip=True, tail=0.6)
        draw_dharma(pt, Xf((300, 300), 0.95), far=True)
        draw_dharma(pt, Xf((560, 560), 1.4))
    bp = [(30, 26), (974, 32), (970, 972), (26, 966)]
    return make(draw, w, h, bp, seed=111, flake=0.55)


# ===================================================================== 독 포자밭 (민화 모란 · 괴석)
def petal(c, a, L, W, cup=0.0):
    d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
    n = np.array([-d[1], d[0]])
    c = np.asarray(c, float)
    return spline([c + n * W * 0.22, c + d * L * 0.5 + n * W * 0.58, c + d * L * 0.94 + n * W * 0.46,
                   c + d * L * (0.9 + cup) + n * W * 0.12, c + d * L * 1.0, c + d * L * (0.9 + cup) - n * W * 0.12,
                   c + d * L * 0.94 - n * W * 0.46, c + d * L * 0.5 - n * W * 0.58, c - n * W * 0.22], 5, True)


def peony(pt, X, c, r, cols, rng):
    """옆에서 본 모란: 뒤 꽃잎 부채 -> 앞 잔 꽃잎 -> 노란 꽃술 (흰 테 · 짙은 밑동)."""
    dk, base, li = cols
    for a in np.linspace(-200, 20, 8):           # 뒤 꽃잎 (위로 벌어짐)
        p = X(petal(c, a + rng.uniform(-6, 6), r * rng.uniform(0.88, 1.08), r * 0.58))
        pt.fill(p, dk, rough=0.6)
        pt.fill(X(petal(c, a, r * 0.86, r * 0.42)), base, rough=0.8, brush=0)
        pt.outline(p, X.w(1.2), '#efe9d8', seg_len=40, alpha=0.9)
    pt.fill(X(circ((c[0], c[1] - r * 0.12), r * 0.26, 16)), '#f0c43a', rough=0.4)   # 꽃술
    for k in range(14):
        a = math.radians(rng.uniform(-170, -10))
        q = np.array(c) + np.array([math.cos(a), math.sin(a) * 0.8]) * r * rng.uniform(0.15, 0.34) - [0, r * 0.12]
        pt.fill(X(circ(q, r * 0.035, 6)), '#fff2a0')
    for a in np.linspace(-150, -30, 4):          # 앞 잔 꽃잎 (아래로 감쌈)
        cc = (c[0], c[1] + r * 0.32)
        p = X(petal(cc, a + 180 + rng.uniform(-8, 8), r * 0.62, r * 0.6))
        pt.fill(p, base, rough=0.6)
        pt.fill(X(petal(cc, a + 180, r * 0.44, r * 0.34)), li, rough=0.8, alpha=0.9)
        pt.outline(p, X.w(1.2), '#efe9d8', seg_len=40, alpha=0.9)
    for k in range(5):           # 꽃잎 결 (짙은 붓 획)
        a = math.radians(-160 + k * 35)
        b = np.array(c) + np.array([math.cos(a), math.sin(a)]) * r * 0.3
        pt.line(X([b, b + np.array([math.cos(a), math.sin(a)]) * r * 0.45]), X.w(1.4), dk, alpha=0.7,
                prof=lambda m: press(m, 0.1, 0.6, 0.6, 0.05))


def leaf3(pt, X, b, a, L, cols=('#123a24', '#2f9358', '#78c477')):
    """모란 잎: 세 갈래."""
    for da, s in ((0, 1.0), (-38, 0.72), (38, 0.72)):
        p = X(petal(b, a + da, L * s, L * s * 0.42))
        pt.fill(p, cols[0], rough=0.4)
        pt.fill(X(petal(b, a + da, L * s * 0.9, L * s * 0.22)), cols[1], rough=0.5)
        d = np.array([math.cos(math.radians(a + da)), math.sin(math.radians(a + da))])
        pt.line(X([np.asarray(b) + d * L * s * 0.1, np.asarray(b) + d * L * s * 0.8]), X.w(1.2), cols[2], prof=even,
                alpha=0.8)
        pt.outline(p, X.w(0.9), '#efe9d8', seg_len=40, alpha=0.6)


def draw_flowers(pt, X, seed=121, board=False):
    """괴석 옆에 핀 독 모란 셋 (자홍 · 분홍 · 흰), 꽃가루 포자가 연둣빛 운문으로 피어오름. 국소: 바닥 y 200."""
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    # -- 괴석 (뒤 왼쪽, 구멍 뚫린 푸른 바위)
    rock = X([(-290, 200), (-316, 120), (-282, 60), (-306, -10), (-276, -84), (-300, -150), (-246, -214),
              (-214, -170), (-226, -110), (-186, -60), (-200, 10), (-160, 70), (-176, 140), (-140, 200)])
    pt.mask(rock, 'fl_r', rough=0.3)
    pt.fill(rock, '#2b3e78', rough=0.6)
    pt.fill(X([(-296, 110), (-270, 50), (-292, -20), (-262, -90), (-284, -150), (-244, -196), (-236, -120),
               (-250, -40), (-230, 40), (-250, 150)]), '#5b75b0', rough=2, alpha=0.7, clip='fl_r', brush=60)
    for path in ([(-300, -150), (-262, -120), (-250, -60)], [(-290, 20), (-250, 0), (-210, 30)],
                 [(-300, 130), (-260, 110), (-220, 150)], [(-240, -200), (-226, -150)]):
        pt.line(X(spline(path, 4)), X.w(2.6), '#101830', clip='fl_r', dry=0.3, alpha=0.9)
    for c, r in (((-252, -100), 12), ((-226, 64), 9)):
        pt.fill(X(arc(c, r, 0, 360, 14, rx=r * 0.6))[:-1], '#101830', rough=0.6)
    pt.outline(rock, X.w(1.3), '#efe9d8', seg_len=60, alpha=0.8)
    # -- 줄기 · 잎
    heads = [((-40, -120), 104, ('#7a0e3a', '#c8285e', '#f27aa0')), ((150, -30), 92, ('#8e2a6a', '#e070a8', '#ffc4dc')),
             ((-30, 60), 84, ('#8e7a6a', '#efe9d8', '#ffffff'))]
    for (c, r, _), base in zip(heads, ((-60, 200), (110, 200), (20, 200))):
        st = O([base, ((base[0] + c[0]) / 2 + 20, (base[1] + c[1]) / 2), (c[0], c[1] + r * 0.4)], 6)
        pt.line(st, X.w(5), '#2a3a14', prof=even)
        pt.line(st, X.w(3), '#5a7a2a', prof=even)
    for b, a, L in (((-60, 150), -150, 90), ((-30, 120), -30, 84), ((110, 140), -40, 90), ((130, 80), -150, 70),
                    ((40, 170), -20, 80), ((-100, 40), -160, 70), ((60, 10), -10, 64)):
        leaf3(pt, X, b, a, L)
    # -- 꽃 (뒤 -> 앞)
    for c, r, cols in heads:
        peony(pt, X, c, r, cols, rng)
    # -- 꽃가루 포자: 연둣빛 운문 몇 + 작은 점 (꽃 위로 피어오름)
    if not board:
        for c, s, fl in (((-170, -250), 0.7, False), ((110, -190), 0.8, True), ((250, -110), 0.55, False)):
            cloud(pt, X([c])[0], X.s * s, 'gas', flip=fl, tail=0.7)
    else:
        cloud(pt, X([(60, -170)])[0], X.s * 0.72, 'gas', flip=True, tail=0.6)
    for k in range(26):
        q = X([(rng.uniform(-260, 280), rng.uniform(-280, -40))])[0]
        pt.fill(circ(q, X.w(rng.uniform(2.5, 5)), 8), rng.choice(['#e6ec9a', '#c8d84a', '#fff2a0']), alpha=0.9)
    # 바닥 풀
    for c, sd in (((-200, 205), 12), ((180, 205), 13)):
        grass(pt, X([c])[0], X.s * 0.8, sd)


def paint_flowers():
    if BOARD:
        return make_board(lambda pt: draw_flowers(pt, Xf((520, 560), 1.4), board=True), 1000, 1000, seed=123)
    w, h = 1000, 940

    def draw(pt):
        cloud(pt, (860, 800), 0.7, 'blue', flip=True, tail=0.6)
        draw_flowers(pt, Xf((500, 560), 1.3))
    bp = [(26, 28), (976, 34), (970, 912), (32, 906)]
    return make(draw, w, h, bp, seed=121, flake=0.55)


# ===================================================================== 최루탄 (불붙은 마늘)
def draw_garlic(pt, X, seed=131, board=False):
    """통마늘 하나 (쪽마다 자줏빛 줄 · 흰 껍질), 붉은 끈으로 묶은 꼭지가 심지가 되어 탐, 매운 연둣빛 김. 국소: 가운데 (0, 0)."""
    rng = np.random.default_rng(seed)
    S = lambda pts, n=6: X(spline(pts, n, True))
    O = lambda pts, n=6: X(spline(pts, n, False))
    # -- 뿌리 수염 (아래)
    for k in range(13):
        b = X([(-60 + k * 10, 150)])[0]
        d = _dir(X, (rng.uniform(-30, 30) + (k - 6) * 6, 60))
        pt.line(spline([b, b + d * X.w(0.5), b + d * X.w(1.0) + _dir(X, (rng.uniform(-14, 14), 0)) * X.s], 4),
                X.w(2.4), '#8a7a5a', prof=lambda m: press(m, 0.05, 0.7, 0.9, 0.1), dry=0.3)
    pt.fill(S([(-70, 140), (70, 140), (60, 162), (-60, 162)], 3), '#6e5a3a', rough=0.3)
    # -- 쪽 다섯 (뒤 -> 앞): 둥근 배 -> 위로 뾰족
    cloves = [(-120, 0.86, '#d8ccb4'), (120, 0.86, '#d8ccb4'), (-64, 0.98, '#ebe2cc'), (64, 0.98, '#ebe2cc'),
              (0, 1.04, '#f6f0e2')]
    for x, s, col in cloves:
        prof = [(x * 0.2, -190 * s), (x * 0.45 - 40 * s, -120 * s), (x - 90 * s, -10), (x - 80 * s, 100),
                (x - 30 * s, 150), (x + 30 * s, 150), (x + 80 * s, 100), (x + 90 * s, -10), (x * 0.45 + 40 * s, -120 * s)]
        cl = S(prof, 6)
        tg = 'gl' + str(x)
        pt.mask(cl, tg, rough=0.2)
        pt.fill(cl, col, rough=0.3)
        pt.fill(S([(x + 30 * s, -100 * s), (x + 84 * s, -10), (x + 70 * s, 110), (x + 20 * s, 150), (x + 40 * s, 40)], 4),
                '#a8946e', alpha=0.75, clip=tg, rough=3, brush=90)
        for k in range(4):       # 자줏빛 줄 (밑에서 위로 빠짐)
            xx = x + (-50 + k * 30) * s
            pt.line(O([(xx, 150), (xx * 1.02, 60), (xx * 0.9 + x * 0.1, -60)], 4), X.w(3.0), '#7a2a62', clip=tg,
                    prof=lambda m: press(m, 0.2, 0.7, 0.4, 0.1), dry=0.5, alpha=0.6)
        pt.line(O([(x - 40 * s, -60 * s), (x - 52 * s, 40), (x - 40 * s, 120)], 4), X.w(2.4), '#ffffff', clip=tg,
                dry=0.4, alpha=0.8)
        pt.outline(cl, X.w(2.0), '#4e3e26', seg_len=50, alpha=0.95)
        pt.outline(cl, X.w(0.9), '#ffffff', seg_len=60, alpha=0.5)
    # 바깥 얇은 껍질 (찢긴 조각)
    for p in ([(-130, 60), (-160, 120), (-110, 150), (-120, 100)], [(140, 30), (170, 100), (130, 140), (140, 80)]):
        pt.fill(S(p, 3), '#f6f0e2', alpha=0.75, rough=0.5)
        pt.outline(S(p, 3), X.w(0.9), '#b8a888', seg_len=40)
    # -- 꼭지 (말린 줄기) + 붉은 끈 + 심지 불
    neck = S([(-16, -196), (16, -196), (12, -250), (-10, -250)], 3)
    pt.fill(neck, '#a89268', rough=0.3)
    pt.line(O([(0, -196), (2, -246)], 2), X.w(1.4), '#6e5a3a', prof=even)
    for y in (-206, -216):
        pt.line(X([(-22, y), (22, y + 4)]), X.w(3.6), '#8e1a10', prof=even)
        pt.line(X([(-22, y), (22, y + 4)]), X.w(2.4), '#d4301e', prof=even)
    for sgn in (-1, 1):          # 끈 매듭 꼬리
        pt.line(O([(sgn * 20, -210), (sgn * 46, -196), (sgn * 54, -160)], 4), X.w(3), '#d4301e',
                prof=lambda m: press(m, 0.1, 0.7, 0.9, 0.2))
    fuse = O([(0, -250), (14, -276), (6, -300), (20, -322)], 4)
    pt.line(fuse, X.w(3.4), '#3a2414', prof=even)
    pt.line(fuse, X.w(2), '#c9a46a', prof=even)
    tip = fuse[-1]
    flame_tufts(pt, [(tip, tip + _dir(X, (-30, -48)) * X.s, X.w(13), -0.25, -0.35),
                     (tip, tip + _dir(X, (36, -44)) * X.s, X.w(12), 0.25, 0.35),
                     (tip, tip + _dir(X, (4, -78)) * X.s, X.w(16), 0.2, 0.3)],
                ('#f4c86a', '#e3822e', '#9a4a18'), lines=2)
    # -- 매운 김 (연둣빛 운문, 아래 · 옆으로 번짐)
    if not board:
        cloud(pt, X([(-250, 80)])[0], X.s * 0.9, 'gas', flip=False, tail=0.8)
        cloud(pt, X([(260, -40)])[0], X.s * 0.8, 'gas', flip=True, tail=0.8)
        _spark(pt, tip, X.w(60), rng, 7)
    else:
        cloud(pt, X([(-190, 120)])[0], X.s * 0.62, 'gas', flip=False, tail=0.6)


def paint_garlic():
    if BOARD:
        return make_board(lambda pt: draw_garlic(pt, Xf((500, 580), 1.45), board=True), 1000, 1000, seed=133)
    w, h = 1000, 960

    def draw(pt):
        cloud(pt, (860, 830), 0.7, 'blue', flip=True, tail=0.6)
        cloud(pt, (150, 140), 0.6, 'red', tail=0.6)
        draw_garlic(pt, Xf((500, 560), 1.32))
    bp = [(26, 28), (976, 34), (970, 932), (32, 926)]
    return make(draw, w, h, bp, seed=131, flake=0.55)


# ===================================================================== 들소 떼 판 컷 (소만, 운문 · 흙먼지 없음)
def board_cows():
    black = dict(base='#4a3a30', dark='#2a1f18', deep='#140e0a', light='#7a6250', pale='#a88e74')
    brindle = dict(base='#8a5a2a', dark='#3e2412', deep='#1e120a', light='#c08a46', pale='#e0b878')

    def draw(pt):
        draw_bull(pt, Xf((360, 300), 0.62, -18), seed=21, tag='c0', dust=False, pal=black)
        draw_bull(pt, Xf((700, 330), 0.66, -18), seed=22, tag='c1', dust=False, pal=brindle)
        draw_bull(pt, Xf((480, 600), 0.8, -18), seed=23, tag='c2', dust=False)
    return make_board(draw, 1000, 860, seed=19)


PAINT = {
    'arm_cows': paint_cows,
    'arm_pistol': paint_pistol,
    'arm_su_wolf': paint_wolf,
    'arm_dragon': paint_dragon,
    'arm_bull_kr': paint_bull,
    # 4차: 단청 · 민화에 딱 맞는 무기 넷 (C11_CUT=board 면 판 컷)
    'arm_su_tiger': paint_tiger,
    'arm_mlrs': paint_hwacha,
    'arm_bell': paint_bell,
    'arm_su_turtle': paint_turtle,
    # 5차: 나머지 (전부 굽기)
    'arm_mortar': paint_mortar,
    'arm_m_wormhole': paint_wormhole,
    'arm_tr_glue': paint_jar,
    'arm_a_thundercloud': paint_thundercloud,
    'arm_s_janggu': paint_janggu,
    'arm_sp_wheel': paint_dharma,
    'arm_f_flowers': paint_flowers,
    'arm_th_garlic': paint_garlic,
}


# ===================================================================== 12-05 다시 배정: 파쇄 수류탄 = 비격진천뢰
# 무쇠 공 (주물 이음 테 · 금 못 · 네모 개구 뚜껑 + 목곡 · 타는 심지) 에 터지기 직전 붉게 갈라진 금.
# 카드는 던져 날아온 길 (연기 운문 꼬리) + 운문, 판은 공 · 심지 불만. 동글동글한 장난감 꼴이 아니라 무거운 무쇠.
IRON = dict(dk='#0e1014', base='#252a32', mid='#40464f', li='#727a86', glint='#c4cad2')


def draw_bigyeok(pt, X, seed=141, board=False):
    """비격진천뢰. 국소: 공 가운데 (0, 0), 반지름 170, 위가 -y."""
    rng = np.random.default_rng(seed)
    O = lambda pts, n=6: X(spline(pts, n, False))
    R = 170
    if not board:     # 날아온 길: 연기 운문 꼬리 (왼쪽 아래 뒤로)
        cloud(pt, X([(-260, 170)])[0], X.s * 1.25, 'smoke', flip=False, tail=1.0, rot=-14)
    body = X(circ((0, 0), R, 72))
    pt.mask(body, 'bg', rough=0.15)
    pt.fill(body, IRON['base'] if not board else '#3c434e', rough=0.2)
    # 그늘 (오른쪽 아래 초승) -> 붓으로 문지른 빛 (왼쪽 위 호 획)
    pt.fill(X(spline([(40, -160), (150, -70), (160, 60), (90, 150), (-20, 172), (60, 120), (110, 20), (90, -90)], 6,
                     True)), IRON['dk'], clip='bg', rough=2.0, brush=80, alpha=0.9)
    for k, (r0, a0, a1, w, col, al) in enumerate(((0.80, 150, 250, 22, IRON['mid'], 0.85), (0.62, 160, 240, 16, IRON['mid'], 0.8),
                                                   (0.74, 175, 235, 7, IRON['li'], 0.9), (0.52, 185, 228, 5, IRON['li'], 0.8),
                                                   (0.86, 195, 222, 3, IRON['glint'], 0.8))):
        tt = np.radians(np.linspace(a0, a1, 24))
        pt.line(X(np.stack([np.cos(tt) * R * r0, np.sin(tt) * R * r0], 1)), X.w(w), col, clip='bg', dry=0.45,
                alpha=al, prof=lambda m: press(m, 0.1, 0.6, 0.7, 0.1))
    # 주물 곰보 (작은 어두운 점)
    for k in range(46 if not board else 14):
        a, d = rng.uniform(0, 2 * math.pi), R * math.sqrt(rng.uniform(0.04, 0.85))
        pt.fill(X(circ((math.cos(a) * d, math.sin(a) * d), rng.uniform(3, 6), 8)), IRON['dk'], clip='bg',
                alpha=0.55, rough=0.3)
    # 이음 테 (적도: 살짝 위에서 본 타원 아래 반쪽, 두툼하게 돋음) + 금 못
    t = np.linspace(math.pi * 0.02, math.pi * 0.98, 40)
    seam = np.stack([np.cos(t) * R * 1.0, np.sin(t) * R * 0.30 + 6], 1)
    pt.line(X(seam + [0, 6]), X.w(16), IRON['dk'], clip='bg', prof=even)
    pt.line(X(seam), X.w(12), IRON['mid'], clip='bg', prof=even)
    pt.line(X(seam - [0, 4]), X.w(3.0), IRON['li'], clip='bg', prof=even, alpha=0.9)
    for tt in np.linspace(0.16, 0.84, 6 if not board else 4):
        p = (math.cos(math.pi * tt) * R, math.sin(math.pi * tt) * R * 0.30 + 6)
        pt.fill(X(circ(p, 9, 12)), GD['dk'], clip='bg')
        pt.fill(X(circ((p[0] - 2, p[1] - 2), 6, 10)), GD['base'], clip='bg')
        pt.fill(X(circ((p[0] - 3, p[1] - 3), 2.5, 8)), GD['li'], clip='bg')
    # 복련 연판문 (뚜껑 둘레에 아래로 엎은 연꽃잎 고리, 돋을새김: 앞쪽 반만 보임)
    npet = 8 if not board else 6
    for i in range(npet):
        tt = math.pi * (0.04 + 0.92 * (i + 0.5) / npet)
        sx = math.sin(tt)
        bx, by = math.cos(tt) * R * 0.30, -R * 0.90 + sx * R * 0.08
        tx, ty = math.cos(tt) * R * 0.56, -R * 0.62 + sx * R * 0.20
        d = np.array([tx - bx, ty - by]); L = float(np.hypot(*d)); d = d / L
        nn = np.array([-d[1], d[0]])
        hw = R * 0.85 / npet * (0.5 + 0.5 * sx)
        b, t_ = np.array([bx, by]), np.array([tx, ty])
        Q = lambda f, g: tuple(b + d * L * f + nn * hw * g)
        pet = X(spline([Q(0.0, -0.8), Q(0.55, -1.0), Q(1.0, 0.0), Q(0.55, 1.0), Q(0.0, 0.8)], 4, True))
        pt.fill(pet, GD['dk'], rough=0.2, clip='bg')
        pt.fill(X(spline([Q(0.05, -0.5), Q(0.5, -0.62), Q(0.86, 0.0), Q(0.5, 0.3), Q(0.05, 0.3)], 4, True)), GD['base'],
                rough=0.3, clip='bg')
        pt.line(X([Q(0.15, -0.25), Q(0.7, -0.2)]), X.w(2.0), GD['li'], clip='bg', prof=even, alpha=0.9)
        pt.outline(pet, X.w(0.9), '#efe9d8', seg_len=40, alpha=0.8)
    # 터지기 직전 갈라진 금 (붉게 달아오름, 아래 오른쪽)
    cracks = ([(150, 60), (110, 52), (86, 80), (52, 70), (30, 96)],
              [(120, 110), (96, 120), (90, 150)],
              [(60, -40), (90, -10), (80, 24), (110, 40)])
    for cr in (cracks if not board else cracks[:2]):
        P = X(np.asarray(cr, float))
        pt.line(P, X.w(9 if not board else 12), '#3a0c06', clip='bg', prof=lambda m: press(m, 0.1, 0.5, 0.9, 0.2))
        pt.line(P, X.w(5.5 if not board else 8), '#d9542e', clip='bg', prof=lambda m: press(m, 0.1, 0.5, 0.9, 0.2))
        pt.line(P, X.w(2.2 if not board else 3.4), '#ffd878', clip='bg', prof=lambda m: press(m, 0.1, 0.5, 0.9, 0.2))
    pt.outline(body, X.w(1.6 if not board else 3.2), '#efe9d8', seg_len=60, alpha=0.85)
    pt.outline(body, X.w(1.0), INK, seg_len=80, alpha=0.8)
    # 개구 뚜껑 (네모 쇠판) + 목곡 (나무 심지대) + 타는 심지
    cap = X([(-40, -R + 14), (40, -R + 14), (32, -R - 16), (-32, -R - 16)])
    pt.fill(cap, IRON['mid'], rough=0.2)
    pt.fill(X([(-32, -R + 8), (10, -R + 8), (8, -R - 10), (-26, -R - 10)]), IRON['li'], rough=0.4, alpha=0.8)
    pt.outline(cap, X.w(1.2), '#efe9d8', seg_len=60, alpha=0.85)
    plug = X([(-14, -R - 16), (14, -R - 16), (12, -R - 44), (-12, -R - 44)])
    pt.fill(plug, WOOD['base'], rough=0.3)
    pt.line(X([(-8, -R - 20), (-8, -R - 40)]), X.w(3), WOOD['li'], prof=even, alpha=0.8)
    pt.outline(plug, X.w(1.0), '#efe9d8', seg_len=50, alpha=0.8)
    fuse = O([(0, -R - 44), (16, -R - 76), (8, -R - 104), (30, -R - 132)], 4)
    pt.line(fuse, X.w(5 if not board else 7), '#3a2414', prof=even)
    pt.line(fuse, X.w(3 if not board else 4.5), '#c9a46a', prof=even)
    tip = fuse[-1]
    flame_tufts(pt, [(tip, tip + _dir(X, (-30, -52)) * X.s, X.w(15), -0.25, -0.35),
                     (tip, tip + _dir(X, (40, -46)) * X.s, X.w(14), 0.25, 0.35),
                     (tip, tip + _dir(X, (6, -84)) * X.s, X.w(18), 0.2, 0.3)],
                ('#f4c86a', '#e3822e', '#9a4a18'), lines=2)
    if not board:
        _spark(pt, tip, X.w(70), rng, 8)
        # 갈라진 틈에서 튀는 쇳조각 셋 (각진 조각 + 흰 테)
        for (x, y, rr, a0) in ((230, 40, 22, 10), (250, 120, 16, 70), (196, 170, 18, 130)):
            q = [(x + math.cos(math.radians(a0 + a)) * rr * f, y + math.sin(math.radians(a0 + a)) * rr * f)
                 for a, f in ((0, 1.0), (100, 0.7), (190, 1.1), (280, 0.6))]
            pt.fill(X(q), IRON['mid'], rough=0.2)
            pt.outline(X(q), X.w(1.0), '#efe9d8', seg_len=40, alpha=0.8)
        _spark(pt, X([(210, 100)])[0], X.w(60), rng, 6, col='#ee8a5c')


def paint_bigyeok():
    if BOARD:
        return make_board(lambda pt: draw_bigyeok(pt, Xf((500, 600), 1.45), board=True), 1000, 1000, seed=143)
    w, h = 1000, 900

    def draw(pt):
        cloud(pt, (190, 150), 1.05, 'red', tail=0.7)
        cloud(pt, (850, 780), 0.9, 'blue', flip=True, tail=0.6)
        draw_bigyeok(pt, Xf((560, 520), 1.25))
    bp = [(26, 28), (976, 34), (970, 872), (32, 866)]
    return make(draw, w, h, bp, seed=141, flake=0.55)


PAINT['arm_th_melon'] = paint_bigyeok

# ===================================================================== Blender 쪽
def _plane(wid):
    return lambda: paint_plane(wid)


WEAPONS = {wid: (_plane(wid), (0, 0), NAVY) for wid in PAINT}


# ===================================================================== 공통 연출 (12-07 2차): 탄 · 광선 · 폭발 · 연기 · 고리
# 판 컷만 (make_board: 대상 + 둘레 뇌록 가칠 조금). 판에서 아주 작게 쓰므로 덩어리 하나 · 굵은 붓.
# 단청 식: 어두운 바탕 -> 밝은 덧칠 -> 흰 선 · 먹선, 색은 계단 (휘) 으로.
FIRE_O = ('#f4c86a', '#e3822e', '#9a4a18')
FIRE_R = ('#ee8a5c', '#d4472a', '#8e2a1b')
ONES = lambda m: np.ones(m)


def draw_fx_shot(pt):
    """탄: 오른쪽은 황 · 흰 불알 머리 (흰 테 · 먹 테), 뒤로 화염문 불 혀 셋이 갈고리로 말리며 끌림."""
    hb = (640, 210)
    flame_tufts(pt, [(hb, (300, 120), 46, -0.18, -0.3), (hb, (320, 300), 44, 0.18, 0.3)], FIRE_R, lines=2)
    flame_tufts(pt, [(hb, (150, 205), 74, 0.06, -0.22)], FIRE_O, lines=3)
    head = spline([(880, 210), (800, 146), (690, 138), (615, 210), (690, 282), (800, 274)], 8, True)
    pt.fill(head, 'ochre_d', rough=0.3)
    pt.fill(spline([(860, 206), (792, 158), (700, 152), (640, 206), (700, 262), (792, 256)], 8, True), 'ochre',
            rough=0.4, brush=0)
    pt.fill(spline([(830, 196), (780, 168), (712, 166), (668, 200), (712, 236), (780, 230)], 8, True), 'ochre_l',
            rough=0.5)
    pt.line(spline([(700, 178), (760, 170), (812, 184)], 6), 7, 'white', dry=0.3)
    pt.outline(head, 2.6, 'white', seg_len=60)
    pt.outline(head, 1.6, INK, seg_len=90, alpha=0.85)


def draw_fx_beam(pt):
    """광선 토막: 휘 (색 계단) 띠 — 바깥 검붉은 띠 -> 주홍 -> 밝은 주홍 -> 황 -> 흰 심, 띠 사이 흰 선, 위아래 끝 먹선.
    좌우 끝은 잘린 그대로 (선 · 테 없음)."""
    W, cy = 1400, 170
    for h, col, br in ((112, 'red_d', None), (90, 'red', 0), (66, 'red_l', 0), (42, 'ochre_l', 0), (18, 'white', None)):
        pt.fill([(0, cy - h), (W, cy - h), (W, cy + h), (0, cy + h)], col, rough=0.35, brush=br)
    for h, w, col in ((90, 2.4, 'white'), (66, 2.0, 'white'), (42, 1.8, 'white'), (112, 3.0, INK)):
        for s in (-1, 1):
            pt.line([(x, cy + s * h) for x in np.linspace(0, W, 30)], w, col, prof=ONES, rough=0.4,
                    alpha=0.9 if col == 'white' else 0.85)


def draw_fx_boom(pt):
    """폭발: 화염문 불 혀가 둥글게 터져 나감 (뒤 붉은 혀 열 · 앞 주황 혀 열), 가운데 황 · 흰 불알 + 흰 소용돌이."""
    c = np.array([500.0, 500.0])
    rng = np.random.default_rng(601)
    roots = []
    for i in range(10):
        a = 2 * math.pi * i / 10 + rng.uniform(-0.08, 0.08)
        d = np.array([math.cos(a), math.sin(a)])
        s = 1 if i % 2 else -1
        roots.append((c + d * 120, c + d * rng.uniform(400, 440), 70, 0.2 * s, 0.32 * s))
    flame_tufts(pt, roots, FIRE_R, lines=2)
    roots = []
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10 + rng.uniform(-0.08, 0.08)
        d = np.array([math.cos(a), math.sin(a)])
        s = -1 if i % 2 else 1
        roots.append((c + d * 100, c + d * rng.uniform(300, 340), 56, 0.2 * s, 0.32 * s))
    flame_tufts(pt, roots, FIRE_O, lines=2)
    body = circ(c, 160, 48)
    for r, col, br in ((160, 'ochre_d', None), (136, 'ochre', 0), (96, 'ochre_l', None), (44, 'white', None)):
        pt.fill(circ(c - (160 - r) * 0.12, r, 44), col, rough=0.4, brush=br)
    pt.line(spiral(c, 118, 20, 200, -1.15, 50), 7, 'white', prof=lambda m: press(m, 0.05, 0.6, 0.6, 0.1), dry=0.25,
            alpha=0.9)
    pt.outline(body, 3.0, 'white', seg_len=60)
    pt.outline(body, 2.0, INK, seg_len=90, alpha=0.85)


def draw_fx_smoke(pt):
    """연기 덩이: 단청 운문 (말린 머리 덩이) — 어두운 바탕 -> 밝은 띠 -> 흰 선, 덩이마다 소용돌이. 꼬리 없이 둥글게."""
    li, mid, dk = CLOUD['smoke']
    c = np.array([450.0, 450.0])
    lobes = [((0, 30), 150), ((150, 60), 112), ((-150, 56), 116), ((40, -120), 124), ((-90, -100), 96),
             ((10, 170), 100)]
    polys = [circ(c + np.array(p), r, 40) for p, r in lobes]
    for p in polys:
        pt.fill(p, dk, rough=0.5)
    for p, r in lobes:
        q = c + np.array(p)
        pt.fill(circ(q - 6, r * 0.84, 34), mid, rough=0.6, brush=30)
        pt.fill(circ(q - 12, r * 0.5, 26), li, rough=0.7, alpha=0.85)
    for (p, r), turns in zip(lobes, (1.3, 1.1, 1.1, 1.2, 1.0, 1.0)):
        q = c + np.array(p)
        pt.line(spiral(q, r * 0.72, r * 0.08, 200, -turns, 40), r * 0.12, dk,
                prof=lambda n: press(n, 0.05, 0.5, 0.8, 0.1))
        pt.line(spiral(q, r * 0.86, r * 0.18, 205, -turns, 40), r * 0.06, 'white',
                prof=lambda n: press(n, 0.05, 0.6, 0.6, 0.1), dry=0.25)
    blob_outline(pt, polys, 3.4, 'white', seg_len=45)
    blob_outline(pt, polys, 2.0, INK, seg_len=70, alpha=0.8)


def draw_fx_ring(pt):
    """충격파 고리: 휘 (색 계단) 를 둥글게 만 띠 — 바깥 먹선 · 검푸름 -> 쪽 -> 밝은 쪽 -> 흰 선 -> 안 먹선. 가운데는 빈다."""
    c = np.array([500.0, 500.0])
    R = 410

    def ring(r, w, col, **kw):
        # 반원 둘로 나눠 긋는다 (한 획으로 닫으면 겹친 자리가 짝홀 채우기로 비어 이음매가 남음)
        for a0 in (-4, 176):
            pt.line(arc(c, r, a0, a0 + 188, 64), w, col, prof=ONES, rough=0.0, **kw)
    ring(R, 30, 'blue_d')
    ring(R - 4, 21, 'blue')
    ring(R - 9, 12, 'blue_l')
    ring(R - 15, 3.2, 'white')
    ring(R + 21, 2.4, 'white', alpha=0.9)
    ring(R + 30, 2.6, INK, alpha=0.85)
    ring(R - 30, 2.4, INK, alpha=0.85)


def paint_fx_shot():
    return make_board(draw_fx_shot, 1000, 420, seed=603, flake=0.2)


def paint_fx_beam():
    return make_board(draw_fx_beam, 1400, 340, seed=605, flake=0.15)


def paint_fx_boom():
    return make_board(draw_fx_boom, 1000, 1000, seed=607, flake=0.25)


def paint_fx_smoke():
    return make_board(draw_fx_smoke, 900, 900, seed=609, flake=0.25)


def paint_fx_ring():
    return make_board(draw_fx_ring, 1000, 1000, seed=611, flake=0.15)


FX = {'fx_shot_dancheong': paint_fx_shot, 'fx_beam_dancheong': paint_fx_beam, 'fx_boom_dancheong': paint_fx_boom,
      'fx_smoke_dancheong': paint_fx_smoke, 'fx_ring_dancheong': paint_fx_ring}
PAINT.update(FX)
WEAPONS.update({wid: (_plane(wid), (0, 0), NAVY) for wid in FX})


if __name__ == '__main__' and '--paint' in sys.argv:
    i = sys.argv.index('--paint')
    wid, out = sys.argv[i + 1], sys.argv[i + 2]
    to_png(PAINT[wid](), out)
