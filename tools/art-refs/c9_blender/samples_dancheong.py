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
                             press, even, board, compose, to_png)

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


PAINT = {
    'arm_cows': paint_cows,
    'arm_pistol': paint_pistol,
    'arm_su_wolf': paint_wolf,
    'arm_dragon': paint_dragon,
    'arm_bull_kr': paint_bull,
}


# ===================================================================== Blender 쪽
def _plane(wid):
    return lambda: paint_plane(wid)


WEAPONS = {wid: (_plane(wid), (0, 0), NAVY) for wid in PAINT}


if __name__ == '__main__' and '--paint' in sys.argv:
    i = sys.argv.index('--paint')
    wid, out = sys.argv[i + 1], sys.argv[i + 2]
    to_png(PAINT[wid](), out)
