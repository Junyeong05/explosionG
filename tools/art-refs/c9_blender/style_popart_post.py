"""c11 `popart` 후처리: Blender 값 지도 -> 1960년대 코믹 인쇄.

들어오는 통로 (style_popart 참고): R = 붓 먹선, G = 밝기 (1 = 반짝), B = 판 번호 / NPAL (20)
판마다:
- 빨강 · 노랑 · 청 (납작): 바탕 = 원색, 그늘 = 원색 위 먹 사선, 가장 어두운 데 = 먹, 반짝 = 크림
- 크림: 바탕 = 종이, 그늘 = 청 벤데이 점, 어둠 = 먹
- 먹: 먹, 빛 받는 데 = 청 반짝 줄 (만화 검은 털 · 머리의 파란 윤기)
- 쇠: 밝음 = 종이, 바탕 = 청 점, 그늘 = 청, 어둠 = 먹
- 살 · 노랑 점: 종이 위 빨강/노랑 점, 그늘 = 큰 점, 어둠 = 먹
- 효과 도형: 음영 없는 납작한 색
마지막에 종이 결 · 바랜 잉크 · 색판 살짝 어긋남.
"""
import numpy as np
from PIL import Image

PAPER = np.array([0.945, 0.905, 0.80])
RED = np.array([0.84, 0.22, 0.17])
YEL = np.array([0.97, 0.80, 0.22])
BLUE = np.array([0.20, 0.45, 0.72])
INK = np.array([0.07, 0.06, 0.07])
DOT = 17.0          # 벤데이 점 간격 (raw px, 1024 기준)
HATCH = 13.0        # 그늘 사선 간격
DARK, SHADE, LIT = 0.2, 0.42, 0.8
SEED = 7
NPAL = 20.0       # style_popart.NPAL 과 같게


def lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _box1(a, r, axis):
    if r < 1:
        return a
    p = [(0, 0)] * a.ndim
    p[axis] = (r + 1, r)
    s = np.pad(a, p, mode='edge').cumsum(axis)
    k = 2 * r + 1
    hi = np.take(s, np.arange(k, s.shape[axis]), axis=axis)
    lo = np.take(s, np.arange(0, s.shape[axis] - k), axis=axis)
    return (hi - lo) / k


def blur(a, sigma):
    r = max(1, int(round(sigma * 0.95)))
    if sigma < 0.6:
        return a
    for _ in range(3):
        a = _box1(_box1(a, r, 0), r, 1)
    return a


def vnoise(shape, cell, rng):
    H, W = shape
    h, w = max(2, H // cell + 2), max(2, W // cell + 2)
    small = rng.random((h, w)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w * cell, h * cell), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[:H, :W] / 255


def dots(H, W, S, rad, ang=15.0):
    """고른 점 (돌린 정사각 격자). rad: 반지름 비율 (배열 가능). 반환: 0..1 덮임 (가장자리 부드럽게)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.radians(ang)
    u = (xx * np.cos(a) + yy * np.sin(a)) / S
    v = (-xx * np.sin(a) + yy * np.cos(a)) / S
    du = u - np.floor(u + 0.5); dv = v - np.floor(v + 0.5)
    d = np.sqrt(du * du + dv * dv) * S
    return np.clip(rad * S - d + 0.7, 0, 1)


def stripes(H, W, S, width, ang=-35.0):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.radians(ang)
    s = (xx * np.cos(a) + yy * np.sin(a)) / S
    d = np.abs(s - np.floor(s + 0.5)) * S
    return np.clip(width * S * 0.5 - d + 0.7, 0, 1)


def _fix_idx(Bf, A):
    """테두리 섞임 (두 판 사이 값) 을 이웃의 깨끗한 번호로."""
    idx = np.rint(Bf).astype(int)
    good = (np.abs(Bf - idx) < 0.22) | (A < 0.5)
    for _ in range(4):
        if good.all():
            break
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1)):
            sh_i = np.roll(np.roll(idx, dy, 0), dx, 1)
            sh_g = np.roll(np.roll(good, dy, 0), dx, 1)
            take = (~good) & sh_g
            idx = np.where(take, sh_i, idx)
            good = good | take
    return idx


def mix(a, b, k):
    return a * (1 - k[..., None]) + b * k[..., None]


def post(im):
    rng = np.random.default_rng(SEED)
    a = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255
    H0, W0 = a.shape[:2]
    P = int(max(H0, W0) * 0.03)
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    H, W = a.shape[:2]
    A = a[..., 3]
    R, G, B = lin(a[..., 0]), lin(a[..., 1]), lin(a[..., 2])
    line = np.clip(R, 0, 1)
    keep = np.clip(1 - line, 0.02, 1)
    T = np.clip(G / keep, 0, 1)
    idx = _fix_idx(np.clip(B / keep, 0, 1) * NPAL, A)
    # 선 밑 밝기 · 번호 메우기 (선이 지나간 자리는 이웃 값)
    w = (1 - line) * (A > 0.5)
    tf = blur(T * w, 3) / np.maximum(blur(w, 3), 1e-3)
    T = np.where(line > 0.5, tf, T)
    # 그늘 · 어둠 경계를 조금 둥글게 (먹 덩어리가 계단지지 않게)
    Ts = blur(T, 1.5)
    spec = T > 0.97
    dark = Ts < DARK
    shade = (Ts < SHADE) & ~dark
    lit = (Ts > LIT) & ~spec
    one = np.ones((H, W), np.float32)
    d_small = dots(H, W, DOT, 0.30)
    d_big = dots(H, W, DOT, 0.42)
    hat = stripes(H, W, HATCH, 0.42)
    hl = stripes(H, W, HATCH * 1.4, 0.38, ang=55.0)
    rgb = np.broadcast_to(PAPER, (H, W, 3)).copy()

    def flat(col, m):
        c = np.broadcast_to(col, (H, W, 3))
        out = c.copy()
        out = np.where(shade[..., None], mix(c, INK, hat * 0.95), out)
        out = np.where(dark[..., None], INK, out)
        out = np.where(spec[..., None], PAPER, out)
        return out

    def dotted(col, m):
        pap = np.broadcast_to(PAPER, (H, W, 3))
        out = mix(pap, col, d_small)
        out = np.where(lit[..., None], pap, out)
        out = np.where(shade[..., None], mix(pap, col, d_big), out)
        out = np.where(dark[..., None], INK, out)
        out = np.where(spec[..., None], pap, out)
        return out

    layers = {}
    layers[1] = lambda: flat(RED, None)
    layers[2] = lambda: flat(YEL, None)
    layers[3] = lambda: flat(BLUE, None)

    def cream():
        pap = np.broadcast_to(PAPER, (H, W, 3))
        out = pap.copy()
        out = np.where(shade[..., None], mix(pap, BLUE, d_small), out)
        out = np.where(dark[..., None], INK, out)
        return out
    layers[4] = cream

    def black():
        # 만화식 검정: 그늘은 먹, 빛 쪽은 먹 위 청 줄 -> 가장 밝은 데는 청으로 메움
        out = np.broadcast_to(INK, (H, W, 3)).copy()
        out = np.where((Ts > 0.42)[..., None], mix(INK, BLUE, hl), out)
        out = np.where((Ts > 0.68)[..., None], np.broadcast_to(BLUE, (H, W, 3)), out)
        out = np.where(spec[..., None], mix(BLUE, PAPER, hl), out)
        return out
    layers[5] = black

    def metal():
        pap = np.broadcast_to(PAPER, (H, W, 3))
        out = mix(pap, BLUE, d_small)
        out = np.where((Ts > 0.9)[..., None], pap, out)
        out = np.where(shade[..., None], mix(pap, BLUE, d_big), out)
        # 쇠는 먹으로 메우지 않음: 가장 어두운 데도 청 (쇠 주먹 · 동체가 판 색에 묻히지 않게), 아주 깊은 데만 청 위 먹 줄
        out = np.where((Ts < 0.3)[..., None], np.broadcast_to(BLUE, (H, W, 3)), out)
        out = np.where((Ts < 0.1)[..., None], mix(BLUE, INK, hat), out)
        out = np.where(spec[..., None], pap, out)
        return out
    layers[6] = metal
    layers[7] = lambda: dotted(RED, None)
    layers[8] = lambda: dotted(YEL, None)
    layers[9] = lambda: np.broadcast_to(YEL, (H, W, 3))
    layers[10] = lambda: np.broadcast_to(RED, (H, W, 3))
    layers[11] = lambda: np.broadcast_to(PAPER, (H, W, 3))
    layers[12] = lambda: np.broadcast_to(INK, (H, W, 3))

    def glowl():
        return np.where((T > 0.55)[..., None], np.broadcast_to(PAPER, (H, W, 3)), np.broadcast_to(YEL, (H, W, 3)))
    layers[13] = glowl

    def rdots():
        c = np.broadcast_to(RED, (H, W, 3))
        out = c.copy()
        out = np.where(shade[..., None], mix(c, INK, d_small), out)
        out = np.where(dark[..., None], INK, out)
        out = np.where(spec[..., None], PAPER, out)
        return out
    layers[14] = rdots
    # 4차: 효과 도형 벤데이 점 (음영 없이 고른 큰 점)
    layers[16] = lambda: mix(np.broadcast_to(PAPER, (H, W, 3)), BLUE, d_big)
    layers[17] = lambda: mix(np.broadcast_to(PAPER, (H, W, 3)), RED, d_big)

    for k in np.unique(idx[A > 0.02]):
        if k in layers:
            m = idx == k
            rgb = np.where(m[..., None], layers[k](), rgb)
    # 색판 살짝 어긋남 (먹선은 제자리, 색만 오른쪽 아래로 2px)
    rgb = np.roll(np.roll(rgb, 2, 0), 2, 1)
    # 바랜 인쇄: 잉크가 종이 쪽으로 조금, 종이 결
    grain = vnoise((H, W), 3, rng)
    blot = vnoise((H, W), 40, rng)
    rgb = rgb * (0.95 + 0.05 * grain[..., None]) + PAPER * 0.06 * blot[..., None]
    # 먹선
    rgb = mix(rgb, INK, np.clip(line * 1.15, 0, 1))
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(A, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
