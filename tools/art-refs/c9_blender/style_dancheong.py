"""c11 그림체 키트 dancheong (2차) — 단청 · 민화: 절 천장 널판에 손으로 칠한 그림.

1차 (concept-art/c11/dancheong_v1) 는 거리장으로 칠한 고른 띠라 '종이 오려 붙이기' 같았다.
2차는 붓으로 칠한 판을 흉내 낸다.

알아보는 점
- 검게 옻칠한 천장 널판 (널 이음 · 나뭇결 · 갈라짐 · 두께가 보이는 깨진 판 조각) 위에 그림
- 손 붓 선: 굵기가 눌렀다 빠지는 가는 흰 선 · 먹선, 끝이 마른 붓으로 갈라짐. 벡터처럼 고른 테두리 없음
- 칠 겹: 어두운 바탕 -> 밝은 덧칠 -> 흰 하이라이트 획. 고르지 않은 칠 · 안료 알갱이 · 붓결
- 세월: 칠 벗겨짐 (나무가 비침) · 결 따라 갈라짐 · 그을음 · 흰색이 누레짐
- 무늬 밀도: 낱낱이 테 두른 비늘 · 겹겹 갈기 가닥 · 꼬인 줄 · 털 획 수천

구조
- 이 파일: 붓 엔진 (numpy + PIL, 시스템 파이썬) + 널판 + Blender 쪽 붙이기 (그림 PNG 를 판 하나로 올림)
- samples_dancheong.py: 그림 (권총 · 늑대 · 용 · 황소). `py -3 samples_dancheong.py --paint <id> <png>` 로 따로도 칠함
- Blender 안 파이썬에는 PIL 이 없어서 그림은 시스템 파이썬 (py -3, 또는 DANCHEONG_PY) 하위 과정으로 칠해 받는다
"""
import math, os
import numpy as np

try:
    import bpy
    import rig
    from rig import _nodes, lin4, hex3, _MATS
except ImportError:          # 시스템 파이썬 (그림 칠하기)
    bpy = None

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ 안료 (낡은 절 천장 색)
PAL = dict(
    ink='#17110d', white='#efe9d8', cream='#e6d6ae', bone='#d9cfb8',
    red='#d4472a', red_d='#8e2a1b', red_l='#ee8a5c', vermil='#e2603a', brick='#9c3b22',
    green='#2f9358', green_d='#175236', green_l='#78c477', green_p='#c3e3a6',
    blue='#3d5da8', blue_d='#1f3270', blue_l='#7d9bd6', blue_p='#c3d1ee',
    sky='#6d86b8', sky_d='#3f5487', sky_l='#a9bbdf',
    ochre='#d9a03c', ochre_d='#8e5a1a', ochre_l='#f0cf7a',
    grey='#7d8288', grey_d='#3c4048', grey_l='#b6bcc2',
    gold='#c9963a', gold_d='#6e4a1a', gold_l='#f2d58a',
    pink='#eea38e',
)


def C(h):
    if not isinstance(h, str):
        return np.asarray(h, np.float32)
    h = PAL.get(h, h).lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def mixc(a, b, t):
    return C(a) * (1 - t) + C(b) * t


# ------------------------------------------------------------------ 곡선 도구 (설계 좌표: x 오른쪽, y 아래)
def spline(pts, n=10, closed=False):
    P = [np.array(p, float) for p in pts]
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-2])
    return np.array(out)


def resample(pts, step, closed=False):
    P = np.asarray(pts, float)
    if closed:
        P = np.vstack([P, P[:1]])
    seg = np.hypot(*(P[1:] - P[:-1]).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    L = cum[-1]
    n = max(2, int(math.ceil(L / max(step, 1e-6))) + 1)
    s = np.linspace(0, L, n)
    out = np.stack([np.interp(s, cum, P[:, 0]), np.interp(s, cum, P[:, 1])], 1)
    if closed:
        out = out[:-1]
    return out


def normals(P, closed=False):
    if closed:
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        T = np.gradient(P, axis=0)
    T = T / (np.hypot(T[:, 0], T[:, 1])[:, None] + 1e-9)
    return np.stack([-T[:, 1], T[:, 0]], 1), T


def noise1(n, wl, rng):
    """길이 n 의 부드러운 1D 잡음 (진폭 ~1). wl = 파장 (점 개수)."""
    k = max(2, int(n / max(wl, 1)) + 3)
    g = rng.uniform(-1, 1, k)
    x = np.linspace(0, k - 2.0001, n)
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    return g[i] * (1 - f) + g[i + 1] * f


def arc(c, r, a0, a1, n=24, rx=None):
    rx = r if rx is None else rx
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([c[0] + np.cos(a) * rx, c[1] + np.sin(a) * r], 1)


def spiral(c, r0, r1, a0, turns, n=60):
    t = np.linspace(0, 1, n)
    a = math.radians(a0) + 2 * math.pi * turns * t
    r = r0 + (r1 - r0) * t
    return np.stack([c[0] + np.cos(a) * r, c[1] + np.sin(a) * r], 1)


def ribbon_poly(path, w):
    P = np.asarray(path, float)
    N, _ = normals(P)
    w = np.broadcast_to(np.asarray(w, float), (len(P),))
    return np.vstack([P + N * w[:, None], (P - N * w[:, None])[::-1]])


def press(n, a=0.12, b=0.35, lo=0.15, end=0.05):
    """붓 누름: 시작은 빨리 눌렀다 (a), 끝은 천천히 빠짐 (b). lo = 시작 굵기 비, end = 끝 굵기 비."""
    t = np.linspace(0, 1, n)
    up = np.clip(t / max(a, 1e-6), 0, 1)
    up = lo + (1 - lo) * np.sin(up * math.pi / 2)
    dn = np.clip((1 - t) / max(b, 1e-6), 0, 1)
    dn = end + (1 - end) * np.sin(dn * math.pi / 2)
    return np.minimum(up, dn)


def even(n):
    """고른 굵기 (양 끝만 조금)."""
    return press(n, 0.06, 0.08, 0.5, 0.5)


def _orient(P):
    """normals() 법선에 곱하면 바깥 쪽이 되는 부호."""
    a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return -1.0 if a > 0 else 1.0


# ------------------------------------------------------------------ 붓 엔진
class Painter:
    """설계 좌표 (w x h, y 아래) 를 k 배 픽셀로 칠하는 판. 칠 겹 하나 (P 미리 곱한 색, A)."""

    def __init__(self, w, h, k=2.0, seed=1):
        self.k = k
        self.w, self.h = w, h
        self.W, self.H = int(math.ceil(w * k)), int(math.ceil(h * k))
        self.P = np.zeros((self.H, self.W, 3), np.float32)
        self.A = np.zeros((self.H, self.W), np.float32)
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self._nz = {}
        self._streak = {}
        self.masks = {}

    # -- 잡음
    def nz(self, s, seed=0, sx=None, sy=None):
        """캔버스 크기 부드러운 잡음 0..1, 칸 크기 s 픽셀 (sx, sy 로 늘이기)."""
        from PIL import Image
        sx = sx or s
        sy = sy or s
        key = (sx, sy, seed)
        if key not in self._nz:
            r = np.random.default_rng(1000 + seed * 7 + self.seed)
            gw, gh = int(self.W / sx) + 3, int(self.H / sy) + 3
            g = (r.random((gh, gw)) * 255).astype(np.uint8)
            im = Image.fromarray(g).resize((int(gw * sx), int(gh * sy)), Image.BICUBIC)
            self._nz[key] = np.asarray(im, np.float32)[:self.H, :self.W] / 255
        return self._nz[key]

    def streak(self, ang, seed=0):
        """붓결 (ang 도 방향으로 길게 늘인 잡음) 512 타일."""
        from PIL import Image
        b = int(round((ang % 180) / 15)) % 12
        key = (b, seed)
        if key not in self._streak:
            r = np.random.default_rng(77 + b * 13 + seed)
            g = (r.random((190, 38)) * 255).astype(np.uint8)
            im = Image.fromarray(g).resize((760, 760), Image.BICUBIC)   # 가로 20px · 세로 4px 칸
            im = im.rotate(b * 15, resample=Image.BICUBIC)
            self._streak[key] = np.asarray(im, np.float32)[124:636, 124:636] / 255
        return self._streak[key]

    # -- 좌표 · 마스크
    def px(self, pts):
        return np.asarray(pts, float) * self.k

    def rough(self, P, amp, wl, closed=True, step=1.5):
        """손 떨림: 외곽을 촘촘히 다시 찍어 법선 방향으로 잡음만큼 밀기 (픽셀 단위)."""
        P = resample(P, step, closed)
        if amp <= 0 or len(P) < 4:
            return P
        N, _ = normals(P, closed)
        n = noise1(len(P), wl / step, self.rng) * 0.75 + noise1(len(P), wl * 0.3 / step, self.rng) * 0.25
        return P + N * (n * amp)[:, None]

    def _mask(self, poly_px, ss=2):
        from PIL import Image, ImageDraw
        x0 = int(math.floor(poly_px[:, 0].min())) - 2
        y0 = int(math.floor(poly_px[:, 1].min())) - 2
        x1 = int(math.ceil(poly_px[:, 0].max())) + 3
        y1 = int(math.ceil(poly_px[:, 1].max())) + 3
        X0, Y0 = max(x0, 0), max(y0, 0)
        X1, Y1 = min(x1, self.W), min(y1, self.H)
        if X1 <= X0 or Y1 <= Y0:
            return None
        w, h = X1 - X0, Y1 - Y0
        im = Image.new('L', (w * ss, h * ss), 0)
        q = (poly_px - [X0, Y0]) * ss
        ImageDraw.Draw(im).polygon([tuple(p) for p in q], fill=255)
        if ss > 1:
            im = im.resize((w, h), Image.BOX)
        return np.asarray(im, np.float32) / 255, X0, Y0

    def mask(self, pts, name=None, rough=0.4, smooth=0, add=None):
        """전체 캔버스 마스크 (자르기용). add = 이미 있는 마스크 이름에 더함."""
        P = self.px(pts)
        if smooth:
            P = spline(P, smooth, True)
        P = self.rough(P, rough * self.k, 10 * self.k)
        out = np.zeros((self.H, self.W), np.float32)
        r = self._mask(P)
        if r is not None:
            m, x0, y0 = r
            out[y0:y0 + m.shape[0], x0:x0 + m.shape[1]] = m
        if add is not None:
            out = np.maximum(out, self.masks[add])
        if name:
            self.masks[name] = out
        return out

    def ribbon_mask_poly(self, path, w, prof=None, rough=0.3, smooth=0):
        P = self.px(path)
        if smooth:
            P = spline(P, smooth, False)
        P = resample(P, 1.2)
        n = len(P)
        if prof is None:
            prof = press(n)
        elif callable(prof):
            prof = prof(n)
        else:
            prof = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(prof)), prof)
        ww = np.full(n, float(w)) if np.ndim(w) == 0 else \
            np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)
        jit = 1 + noise1(n, 14, self.rng) * rough * 0.4
        return ribbon_poly(P, ww * self.k * prof * jit), P

    # -- 칠하기
    def _apply(self, m, x0, y0, col, alpha=1.0, var=0.08, gran=0.10, clip=None, brush=None, under=False,
               dry=None, wood=0.0):
        h, w = m.shape
        sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        a = m * alpha
        if clip is not None:
            cm = self.masks[clip] if isinstance(clip, str) else clip
            a = a * cm[sl]
        if dry is not None:
            a = a * dry
        if not a.any():
            return
        if callable(col):
            ys = (np.arange(y0, y0 + h) + 0.5) / self.k
            xs = (np.arange(x0, x0 + w) + 0.5) / self.k
            X, Y = np.meshgrid(xs, ys)
            c = np.asarray(col(X, Y), np.float32)
        else:
            c = np.broadcast_to(C(col), (h, w, 3)).astype(np.float32).copy()
        if var:
            lo = self.nz(36, 1)[sl] - 0.5
            c = c * (1 + lo[..., None] * var * 1.6)
        if brush is not None:
            st = self.streak(brush, (x0 * 7 + y0) % 3)
            s = st[np.ix_(np.arange(y0, y0 + h) % 512, np.arange(x0, x0 + w) % 512)] - 0.5
            c = c * (1 + s[..., None] * 0.18)
            a = a * np.clip(1.0 + s * 0.3, 0, 1)
        if gran:
            g = self.nz(1.3, 2)[sl]
            g2 = self.nz(2.2, 3)[sl]
            c = c * (1 - gran * np.clip((g - 0.62) * 3, 0, 1)[..., None]) \
                + gran * 0.5 * np.clip((g2 - 0.74) * 3, 0, 1)[..., None]
        if wood:
            gr = self.nz(1, 5, sx=60, sy=1.6)[sl]
            a = a * (1 - wood * np.clip((gr - 0.55) * 4, 0, 1))
        c = np.clip(c, 0, 1)
        A0 = self.A[sl]
        if under:
            self.P[sl] += c * (a * (1 - A0))[..., None]
            self.A[sl] = A0 + a * (1 - A0)
        else:
            self.P[sl] = c * a[..., None] + self.P[sl] * (1 - a[..., None])
            self.A[sl] = a + A0 * (1 - a)

    def fill(self, pts, col, alpha=1.0, rough=0.5, wl=12, var=0.08, gran=0.10, clip=None, brush=None,
             under=False, wood=0.0, smooth=0):
        P = self.px(pts)
        if smooth:
            P = spline(P, smooth, True)
        P = self.rough(P, rough * self.k, wl * self.k)
        r = self._mask(P)
        if r is None:
            return
        m, x0, y0 = r
        self._apply(m, x0, y0, col, alpha, var, gran, clip, brush, under, wood=wood)

    def line(self, path, w, col, prof=None, alpha=1.0, rough=0.3, dry=0.0, clip=None, var=0.05, gran=0.05,
             smooth=0, under=False):
        """붓 선: 반지름 w (설계 단위), prof = 누름 곡선 (함수 · 배열). dry > 0 이면 끝이 갈라짐."""
        poly, P = self.ribbon_mask_poly(path, w, prof, rough, smooth)
        r = self._mask(poly)
        if r is None:
            return
        m, x0, y0 = r
        dm = None
        if dry > 0 and len(P) > 6:
            from PIL import Image, ImageDraw
            h, w_ = m.shape
            tm = Image.new('L', (w_, h), 0)
            d = ImageDraw.Draw(tm)
            n = len(P)
            Nn, _ = normals(P)
            rad = float(np.max(np.hypot(*(poly[:n] - P).T))) + 3
            for i in range(n - 1):
                t = i / (n - 1)
                q = [P[i] + Nn[i] * rad, P[i + 1] + Nn[i + 1] * rad, P[i + 1] - Nn[i + 1] * rad, P[i] - Nn[i] * rad]
                d.polygon([(float(p[0] - x0), float(p[1] - y0)) for p in q], fill=int(t * 255))
            tt = np.asarray(tm, np.float32) / 255
            dv = P[-1] - P[0]
            st = self.streak(math.degrees(math.atan2(-dv[1], dv[0])), 1)
            s = st[np.ix_(np.arange(y0, y0 + h) % 512, np.arange(x0, x0 + w_) % 512)]
            thr = np.clip((tt - (1 - dry)) / max(dry, 1e-3), 0, 1) * 0.8
            dm = np.where(thr > 0, np.clip((s - thr) * 6 + 0.5, 0, 1), 1.0)
        self._apply(m, x0, y0, col, alpha, var, gran, clip, None, under, dry=dm)

    def outline(self, pts, w, col, closed=True, seg_len=70, **kw):
        """모양 둘레를 몇 획으로 나눠 긋기 (붓을 떼었다 다시 댄 자리가 남음)."""
        P = np.asarray(pts, float)
        if closed:
            P = np.vstack([P, P[:1]])
        P = resample(P, 0.8)
        n = len(P)
        L = np.sum(np.hypot(*(P[1:] - P[:-1]).T))
        seg = max(1, int(L / seg_len))
        cuts = np.linspace(0, n - 1, seg + 1).astype(int)
        for i in range(seg):
            a2 = max(0, cuts[i] - 2)
            b2 = min(n, cuts[i + 1] + 3)
            if b2 - a2 < 3:
                continue
            self.line(P[a2:b2], w, col, prof=lambda m: press(m, 0.1, 0.15, 0.35, 0.3), **kw)

    def rgba(self):
        a = self.A[..., None]
        rgb = np.where(a > 1e-4, self.P / np.maximum(a, 1e-4), 0)
        return np.concatenate([np.clip(rgb, 0, 1), a], -1)


# ------------------------------------------------------------------ 세월 (칠 겹에)
def age_paint(pt, flake=1.0, crack=1.0):
    """칠 벗겨짐 · 결 따라 갈라짐 · 그을음 · 흰색 누레짐."""
    rgb = pt.rgba()
    c, A = rgb[..., :3], rgb[..., 3]
    L = (c @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
    c = L + (c - L) * 0.94
    c = c * np.array([1.0, 0.975, 0.915], np.float32)
    so = pt.nz(90, 11) * 0.6 + pt.nz(26, 12) * 0.4
    c = c * (1 - np.clip((so - 0.5) * 0.5, 0, 0.16)[..., None])
    # 붓결 (칠 전체에 아주 옅게)
    st = pt.nz(1, 17, sx=30, sy=3.5)
    c = c * (1 + (st[..., None] - 0.5) * 0.05)
    fl = pt.nz(14, 13, sx=22, sy=9) * 0.6 + pt.nz(60, 14) * 0.4
    hole = np.clip((fl - (0.77 - 0.03 * flake)) / 0.02, 0, 1) * min(flake, 1)
    hole = hole * np.clip((pt.nz(3, 18) - 0.25) * 3, 0, 1)    # 벗겨진 자리 가장자리가 들쭉날쭉
    A2 = A * (1 - hole * 0.9)
    gr = pt.nz(1, 15, sx=90, sy=1.4)
    cr = np.clip((gr - 0.86) * 8, 0, 1) * np.clip((pt.nz(40, 16) - 0.45) * 3, 0, 1) * crack
    c = c * (1 - cr[..., None] * 0.5)
    pt.P = (c * A2[..., None]).astype(np.float32)
    pt.A = A2.astype(np.float32)


# ------------------------------------------------------------------ 널판 (판 조각)
def board(w, h, k, outline_pts, seed=5, depth=8.0, plank=110.0):
    """옻칠한 천장 널판 조각 -> (rgba, 윗면 마스크). outline_pts = 판 윗면 모양 (설계 좌표).
    두께: 아래 · 조금 오른쪽으로 depth 만큼 옆면이 보임."""
    from PIL import Image, ImageDraw, ImageFilter
    pt = Painter(w, h, k, seed)
    rng = np.random.default_rng(seed)
    Q = resample(np.asarray(outline_pts, float) * k, 2.0, True)
    N, _ = normals(Q, True)
    o = _orient(Q)
    n = len(Q)
    chip = noise1(n, 40, rng) * 1.4 + noise1(n, 8, rng) * 0.7
    for _ in range(max(4, n // 120)):
        c = rng.integers(0, n)
        L = int(rng.integers(6, 26))
        idx = (c + np.arange(L)) % n
        chip[idx] -= rng.uniform(2.5, 8) * np.sin(np.linspace(0, math.pi, L)) ** 0.6
    Q = Q + N * o * (chip * k)[:, None]
    side = Q + np.array([depth * 0.3, depth]) * k
    H_, W_ = pt.H, pt.W
    out = np.zeros((H_, W_, 4), np.float32)
    yy = (np.arange(H_) + 0.5)[:, None]

    def put(r, col):
        if r is None:
            return
        m, x0, y0 = r
        hh, ww = m.shape
        sl = (slice(y0, y0 + hh), slice(x0, x0 + ww))
        o_ = out[sl]
        o_[..., :3] = col[sl] * m[..., None] + o_[..., :3] * (1 - m[..., None])
        o_[..., 3] = m + o_[..., 3] * (1 - m)

    # 나뭇결
    warp = pt.nz(70, 21) * 26 + pt.nz(16, 22) * 5
    ring = np.sin((yy + warp * k / 2) / (2.1 * k) + pt.nz(200, 23, sx=320, sy=50) * 9)
    fine = pt.nz(1, 24, sx=120, sy=1.5)
    nplank = int(h / plank) + 2
    edges = (np.arange(nplank + 1) * plank + rng.uniform(-plank * 0.5, 0)) * k
    edges = edges + np.concatenate([[0], rng.uniform(-14, 14, nplank)]) * k
    pid = np.clip(np.searchsorted(edges, yy[:, 0]), 0, nplank)
    tone = rng.uniform(-0.07, 0.07, nplank + 2).astype(np.float32)
    col = np.broadcast_to(mixc(LACQ[0], LACQ[1], 0.5), (H_, W_, 3)).copy()
    col *= (1 + tone[pid])[:, None, None]
    col = col * (1 + ring[..., None] * 0.07) * (1 + (fine[..., None] - 0.5) * 0.24)
    dust = np.clip((pt.nz(50, 25) * 0.6 + pt.nz(9, 26) * 0.4 - 0.55) * 2.2, 0, 1)
    col = col * (1 - dust[..., None] * 0.3) + C('#4c4844') * dust[..., None] * 0.3
    for e in edges[1:-1]:
        ey = e + (pt.nz(80, 27) - 0.5) * 3 * k
        g = np.clip(1 - np.abs(yy - ey) / (1.7 * k), 0, 1)
        col = col * (1 - g[..., None] * 0.8)
        hl = np.clip(1 - np.abs(yy - ey - 2.8 * k) / (1.1 * k), 0, 1)
        col = col + hl[..., None] * 0.04
    crk_im = Image.new('L', (W_, H_), 0)
    dr = ImageDraw.Draw(crk_im)
    for _ in range(5):
        cy = rng.uniform(0.08, 0.92) * H_
        x0 = rng.uniform(-0.1, 0.7) * W_
        L = rng.uniform(0.12, 0.4) * W_
        xs = np.linspace(x0, x0 + L, 90)
        ys = cy + np.cumsum(rng.normal(0, 0.5, 90)) * k * 0.4
        for i in range(89):
            wdt = max(1, int(k * 1.4 * math.sin(math.pi * i / 89) + 0.5))
            dr.line([(xs[i], ys[i]), (xs[i + 1], ys[i + 1])], fill=255, width=wdt)
    crk = np.asarray(crk_im, np.float32) / 255
    sidec = np.broadcast_to(C('#4a3121'), (H_, W_, 3)).copy() * (1 + (fine[..., None] - 0.5) * 0.35)
    sidec = sidec * (1 + (pt.nz(1, 29, sx=2, sy=60)[..., None] - 0.5) * 0.25)   # 옆면은 세로 결
    put(pt._mask(side), sidec)
    mt = pt._mask(Q)
    put(mt, col)
    top = np.zeros((H_, W_), np.float32)
    if mt is not None:
        m, x0, y0 = mt
        hh, ww = m.shape
        sl = (slice(y0, y0 + hh), slice(x0, x0 + ww))
        top[sl] = m
        im = Image.fromarray((m * 255).astype(np.uint8))
        er = np.asarray(im.filter(ImageFilter.MinFilter(int(2.2 * k) * 2 + 1)), np.float32) / 255
        rim = np.clip(m - er, 0, 1) * np.clip(pt.nz(6, 28)[sl] * 1.5 - 0.25, 0, 1)
        o_ = out[sl]
        o_[..., :3] = o_[..., :3] * (1 - rim[..., None] * 0.6) + C('#6e4d34') * (rim * 0.6)[..., None]
    return out, top, crk


LACQ = ('#241a14', '#30231a')


def compose(bd, pt, flake=1.0):
    """널판 (board() 결과) 위에 칠 겹을 얹음 (칠은 윗면 안만) + 판 금이 칠 위로도."""
    out, top, crk = bd
    age_paint(pt, flake)
    a = np.clip(pt.A, 0, 1) * top
    paint = np.where(pt.A[..., None] > 1e-4, pt.P / np.maximum(pt.A[..., None], 1e-4), 0)
    rgb = out[..., :3] * (1 - a[..., None]) + paint * a[..., None]
    rgb = rgb * (1 - crk[..., None] * 0.75 * top[..., None])
    return np.concatenate([np.clip(rgb, 0, 1), out[..., 3:4]], -1)


def to_png(rgba, path, scale=1.0):
    from PIL import Image
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    im.save(path)
    return im


# ------------------------------------------------------------------ Blender 쪽: 하위 과정으로 칠해 판으로 올림
def _sys_python():
    import shutil
    for c in (os.environ.get('DANCHEONG_PY'), shutil.which('py'), shutil.which('python3'), shutil.which('python')):
        if c:
            return c
    raise RuntimeError('시스템 파이썬을 못 찾음 (DANCHEONG_PY)')


def paint_plane(wid):
    """samples_dancheong.py --paint <wid> 를 시스템 파이썬에서 돌려 PNG 를 받고, 장면에 판 하나로."""
    import subprocess, tempfile, bmesh
    cut = os.environ.get('C11_CUT') or 'card'      # 판 컷 (4차) 도 하위 과정에 그대로 넘어감 (환경 물려받음)
    out = os.path.join(tempfile.gettempdir(), 'c11_dancheong_' + cut + '_' + wid + '.png')
    exe = _sys_python()
    pre = ['-3'] if os.path.splitext(os.path.basename(exe))[0].lower() == 'py' else []
    p = subprocess.run([exe] + pre + ['-I', os.path.join(HERE, 'samples_dancheong.py'), '--paint', wid, out],
                       capture_output=True, text=True, env=dict(os.environ))
    if p.returncode:
        raise RuntimeError(p.stdout + p.stderr)
    img = bpy.data.images.load(out)
    img.colorspace_settings.name = 'sRGB'
    img.alpha_mode = 'STRAIGHT'
    img.pack()
    W, H = img.size
    s = 2.0 / max(W, H)
    x0, x1, z0, z1 = -W * s / 2, W * s / 2, -H * s / 2, H * s / 2
    m = bpy.data.materials.new(wid)
    nt, outn = _nodes(m)
    N, L = nt.nodes, nt.links
    tx = N.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Linear'; tx.extension = 'CLIP'
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(tx.outputs['Color'], em.inputs[0])
    tr = N.new('ShaderNodeBsdfTransparent')
    mx = N.new('ShaderNodeMixShader')
    L.new(tx.outputs['Alpha'], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], outn.inputs[0])
    try:
        m.surface_render_method = 'DITHERED'
    except Exception:
        pass
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in ((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new('UVMap')
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = c
    return rig._link(bm, wid, m, outline=False)


# ------------------------------------------------------------------ 기본 무기용 (rig.toon 대체: 단청 색 계단)
def _family(base):
    import colorsys
    r, g, b = hex3(base)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    if s < 0.18:
        if v > 0.75:
            return ('white', 'cream', 'ochre_d')
        if v > 0.4:
            return ('sky_l', 'sky', 'sky_d')
        return ('blue_l', 'blue_d', 'ink')
    hd = h * 360
    if hd < 20 or hd >= 330:
        return ('red_l', 'red', 'red_d')
    if hd < 70:
        return ('ochre_l', 'ochre', 'ochre_d')
    if hd < 170:
        return ('green_l', 'green', 'green_d')
    return ('blue_l', 'blue', 'blue_d')


def hwi(name, cols, edges=None):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    nt, out = _nodes(m)
    N, L = nt.nodes, nt.links
    n = len(cols)
    edges = edges or [(i + 1) / n for i in range(n - 1)]
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    els = ramp.color_ramp.elements
    els[0].position = 0.0; els[0].color = lin4(PAL.get(cols[0], cols[0]))
    els[1].position = edges[0]; els[1].color = lin4(PAL.get(cols[1], cols[1]))
    for e, c in zip(edges[1:], cols[2:]):
        el = els.new(e); el.color = lin4(PAL.get(c, c))
    L.new(lw.outputs['Facing'], ramp.inputs[0])
    em = N.new('ShaderNodeEmission'); em.inputs[1].default_value = 1.0
    L.new(ramp.outputs[0], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    _MATS[name] = m
    return m


def toon(name, base, *a, **kw):
    if name in _MATS:
        return _MATS[name]
    li, b, dk = _family(base)
    return hwi(name, [li, b, dk, 'white'], edges=[0.35, 0.62, 0.86])


def glow(name, color, core=None):
    return hwi(name, ['ochre_l', 'vermil', 'red'], edges=[0.4, 0.7])


finish_kw = {'no_outline': True}
