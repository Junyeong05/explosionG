"""greek 후처리: 새김선 구멍 내기 + 깨진 도기 조각 위에 올리기.

1. 렌더의 키 색 (#00ff00) 은 새김선: 알파를 빼서 구멍으로 -> 아래 흙빛이 그대로 비침
2. 도기 조각: 그림을 감싸는 들쭉날쭉한 다각형 (깨진 모서리), 아래 · 오른쪽에 조각 두께,
   항아리 곡면 그늘 (가로로 밝음 -> 어두움) · 물레 자국 · 흙 얼룩 · 깨진 가장자리 어둡게
3. 발 아래 뇌문 띠 조각 (조각 모양으로 잘림)
4. 검은 광택: 위쪽이 살짝 밝은 윤 + 덜 구워진 갈색 얼룩 조금
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CLAY = np.array([206, 116, 60], float) / 255
EDGE = (104, 46, 24)
GLOSS = np.array([20, 15, 12], float) / 255
BROWN = np.array([52, 32, 20], float) / 255
KEY = np.array([0.0, 1.0, 0.0])


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _jag(p, q, amp, depth, rnd, out, c):
    """깨진 모서리: 중간점을 주로 바깥 (c 반대) 으로 밀며 잘게 나눔."""
    if depth == 0:
        out.append(p); return
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    if (m[0] - c[0]) * nx + (m[1] - c[1]) * ny < 0:
        nx, ny = -nx, -ny
    s = rnd.uniform(-0.12, 1.0) * amp * L
    m = (m[0] + nx * s, m[1] + ny * s)
    _jag(p, m, amp * 0.75, depth - 1, rnd, out, c)
    _jag(m, q, amp * 0.75, depth - 1, rnd, out, c)


def _hull(P):
    P = sorted(set(P))
    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def _isect(a, b, c, d):
    """선 ab 와 선 cd 의 교점 (평행이면 None)."""
    r = (b[0] - a[0], b[1] - a[1]); s = (d[0] - c[0], d[1] - c[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-9:
        return None
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den
    return (a[0] + r[0] * t, a[1] + r[1] * t)


def _tri_area(a, b, c):
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2


def _reduce(H, k, rnd):
    """볼록 다각형을 감싸는 k 각형: 변 하나를 지우고 이웃 두 변을 늘여 만나게 (더하는 넓이가 작은 것부터)."""
    H = list(H)
    while len(H) > k:
        n = len(H)
        best = None
        for i in range(n):
            a, b, c, d = H[i - 1], H[i], H[(i + 1) % n], H[(i + 2) % n]
            X = _isect(a, b, c, d)
            if X is None:
                continue
            # X 는 b 쪽으로 a->b 를 늘인 곳이어야 (뒤쪽 교점이면 버림)
            if (X[0] - b[0]) * (b[0] - a[0]) + (X[1] - b[1]) * (b[1] - a[1]) < -1e-6:
                continue
            ar = _tri_area(b, X, c) * rnd.uniform(0.7, 1.3)
            if best is None or ar < best[0]:
                best = (ar, i, X)
        if best is None:
            break
        _, i, X = best
        j = (i + 1) % n
        H[i] = X
        del H[j]
    return H


def _shard(need, c, Lmax, rnd):
    """need (bool 배열) 를 모두 품는 깨진 조각: 볼록 껍질 -> 각 수를 줄여 각진 조각 -> 깨진 모서리."""
    ys, xs = np.nonzero(need[::2, ::2])
    H = _hull(list(zip((xs * 2).tolist(), (ys * 2).tolist())))
    k = rnd.choice((5, 6, 6, 7))
    P = _reduce(H, k, rnd)
    cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P)
    mg = Lmax * 0.012
    P = [(x + (x - cx) / (math.hypot(x - cx, y - cy) or 1) * mg, y + (y - cy) / (math.hypot(x - cx, y - cy) or 1) * mg)
         for x, y in P]
    out = []
    for i in range(len(P)):
        _jag(P[i], P[(i + 1) % len(P)], 0.045, 4, rnd, out, (cx, cy))
    return out


def _mask(poly, size, ss=2):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in poly], fill=255)
    return m.resize(size, Image.LANCZOS)


def _meander(size, x0, x1, y0, h, t):
    """발 아래 띠: 위아래 줄 + 갈고리 뇌문 (아래 줄로 이어짐)."""
    m = Image.new('L', size, 0)
    d = ImageDraw.Draw(m)
    d.rectangle((x0, y0, x1, y0 + t), fill=255)
    d.rectangle((x0, y0 + h - t, x1, y0 + h), fill=255)
    s = (h - 2 * t) / 5.2                  # 칸 크기
    top = y0 + t + s * 0.6
    bot = y0 + h - t
    x = x0 + s * 0.4
    while x < x1:
        P = [(x, bot), (x, top), (x + 3 * s, top), (x + 3 * s, top + 2.6 * s), (x + 1.3 * s, top + 2.6 * s),
             (x + 1.3 * s, top + 1.4 * s)]
        d.line([(int(a), int(b)) for a, b in P], fill=255, width=max(1, int(t)), joint='curve')
        x += 4.2 * s
    return m


def _board(im):
    """판 컷 (C11_CUT=board): 도기 조각 없이 그림만.
    - 새김선은 구멍 대신 흙빛으로 채움 (어두운 판이 비치면 선이 사라지므로)
    - 그림 둘레를 바짝 따라가는 얇은 흙빛 반점 (남긴 도기 바탕) — 가장자리는 손으로 칠한 듯 들쭉날쭉,
      바깥쪽 끝은 살짝 짙게 (구운 흙의 깨진 가장자리)
    """
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3]
    rnd = np.random.default_rng(W * 7 + H)
    k = np.clip(rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2]), 0, 1)
    k = np.clip((k - 0.04) / 0.92, 0, 1)
    inv = np.maximum(1 - k, 1e-3)[..., None]
    rgb = np.clip((rgb - k[..., None] * KEY) / inv, 0, 1)
    # 새김선 자리: 흙빛 (구멍 대신)
    lum = rgb.max(axis=2)
    dark = (lum < 0.16)[..., None].astype(float)
    yy = np.linspace(0, 1, H)[:, None, None]
    sheen = 0.05 * np.clip(1 - yy * 1.6, 0, 1)
    blot = _noise((H, W), max(8, W // 14), rnd)
    blot = np.clip((blot - 0.62) / 0.2, 0, 1)[..., None] * 0.55
    g = GLOSS + (BROWN - GLOSS) * blot + sheen
    rgb = rgb * (1 - dark) + g * dark
    tex = (_noise((H, W), max(6, W // 30), rnd)[..., None] - 0.5) * 0.10
    rgb = np.clip(rgb * (1 + tex * (1 - dark)), 0, 1)
    incl = CLAY * 1.04
    rgb = rgb * (1 - k[..., None]) + incl[None, None, :] * k[..., None]
    # 캔버스 넓힘
    Lm = max(W, H)
    m = int(Lm * 0.08)
    W2, H2 = W + 2 * m, H + 2 * m
    A = np.zeros((H2, W2)); A[m:m + H, m:m + W] = al
    C = np.zeros((H2, W2, 3)); C[m:m + H, m:m + W] = rgb
    # 흙빛 반점: 실루엣을 넓히고 (작은 틈은 메움) 가장자리를 붓질처럼 흔듦
    r = Lm * HALO
    hard = Image.fromarray(((A > 0.3) * 255).astype(np.uint8))
    big = hard.filter(ImageFilter.MaxFilter(2 * int(r) + 1))
    sm = np.asarray(big.filter(ImageFilter.GaussianBlur(r * 0.9))).astype(float) / 255
    wob = _noise((H2, W2), max(6, int(Lm * 0.02)), rnd) - 0.5
    halo = np.clip((sm - 0.42 + wob * 0.22) / 0.06, 0, 1)
    # 둘러싸인 틈 (활과 시위 사이 · 다리 사이 고리) 은 메움: 흙 바탕 한 덩이
    hm = Image.fromarray(((halo > 0.5) * 255).astype(np.uint8)).copy()
    ImageDraw.floodfill(hm, (0, 0), 128)
    holes = (np.asarray(hm) == 0).astype(float)
    halo = np.maximum((halo > 0.5).astype(float), holes)
    halo = np.asarray(Image.fromarray((halo * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255
    # 흙 면 색 (얼룩 · 낟알) + 바깥 끝 짙게
    lo = _noise((H2, W2), max(10, W2 // 8), rnd) - 0.5
    sp = _noise((H2, W2), 3, rnd) - 0.5
    face = CLAY[None, None, :] * (1.0 + lo[..., None] * 0.10 + sp[..., None] * 0.06)
    inner = np.asarray(Image.fromarray((halo * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(Lm * 0.006))).astype(float) / 255
    rimk = np.clip(1 - (inner - 0.5) * 2.4, 0, 1) * halo
    face = face * (1 - 0.28 * rimk[..., None])
    out = np.zeros((H2, W2, 4))
    out[..., :3] = np.clip(face, 0, 1)
    out[..., 3] = halo
    out[..., :3] = out[..., :3] * (1 - A[..., None]) + C * A[..., None]
    out[..., 3] = np.maximum(out[..., 3], A)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


HALO = 0.022   # 판 컷 흙빛 반점 두께 (긴 변 비율)


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return _board(im)
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3]
    # --- 1. 새김선 -> 구멍
    k = np.clip(rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2]), 0, 1)
    k = np.clip((k - 0.04) / 0.92, 0, 1)
    inv = np.maximum(1 - k, 1e-3)[..., None]
    rgb = np.clip((rgb - k[..., None] * KEY) / inv, 0, 1)
    fal = al * (1 - k)
    # --- 검은 광택 (어두운 화소만)
    lum = rgb.max(axis=2)
    dark = (lum < 0.16)[..., None].astype(float)
    rnd = np.random.default_rng(W * 7 + H)
    yy = np.linspace(0, 1, H)[:, None, None]
    sheen = 0.05 * np.clip(1 - yy * 1.6, 0, 1)
    blot = _noise((H, W), max(8, W // 14), rnd)
    blot = np.clip((blot - 0.62) / 0.2, 0, 1)[..., None] * 0.55
    g = GLOSS + (BROWN - GLOSS) * blot + sheen
    # 유약 두께: 왼쪽 위를 향한 가장자리에 아주 옅은 윤
    A = Image.fromarray((fal * 255).astype(np.uint8))
    sh = max(2, int(max(W, H) * 0.004))
    off = Image.new('L', A.size, 0); off.paste(A, (sh, sh))
    rim = np.clip(np.asarray(A).astype(float) - np.asarray(off).astype(float), 0, 255) / 255
    rim = np.asarray(Image.fromarray((rim * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sh * 0.6))) / 255
    g = g + rim[..., None] * np.array([0.10, 0.09, 0.09])
    rgb = rgb * (1 - dark) + g * dark
    # 덧칠 (빨강 · 흰): 살짝 얼룩
    tex = (_noise((H, W), max(6, W // 30), rnd)[..., None] - 0.5) * 0.10
    rgb = np.clip(rgb * (1 + tex * (1 - dark)), 0, 1)

    # --- 2. 캔버스 · 조각
    Lm = max(W, H)
    m = int(Lm * 0.30)
    gap = int(Lm * 0.008)
    bh = int(Lm * 0.075)
    W2, H2 = W + 2 * m, H + 2 * m + gap + bh
    fig = np.zeros((H2, W2, 4))
    fig[m:m + H, m:m + W, :3] = rgb
    fig[m:m + H, m:m + W, 3] = fal
    need_img = Image.new('L', (W2, H2), 0)
    need_img.paste(Image.fromarray((al > 0.3).astype(np.uint8) * 255), (m, m))
    need_img = need_img.filter(ImageFilter.MaxFilter(2 * int(Lm * 0.024) + 1))
    by0 = m + H + gap
    d = ImageDraw.Draw(need_img)
    # 띠는 그림의 바닥 (발 · 손잡이 끝) 아래만 꼭 들어가게 -> 조각이 그림을 바짝 감쌈
    low = al[int(H * 0.86):] > 0.3
    cols = np.nonzero(low.any(axis=0))[0]
    fx0, fx1 = (cols.min(), cols.max()) if len(cols) else (W * 0.25, W * 0.75)
    d.rectangle((m + fx0 - Lm * 0.03, by0, m + fx1 + Lm * 0.03, by0 + bh), fill=255)
    need = np.asarray(need_img) > 0
    ys, xs = np.nonzero(need)
    c = ((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2)
    prnd = random.Random(W * 13 + H * 7)
    poly = _shard(need, c, Lm, prnd)
    # 두께 (오른쪽 아래로 비침)
    th = (Lm * 0.012, Lm * 0.020)
    pad = int(Lm * 0.03)
    W3, H3 = W2 + pad, H2 + pad
    face_m = np.asarray(_mask(poly, (W3, H3))).astype(float) / 255
    thick_m = np.asarray(_mask([(x + th[0], y + th[1]) for x, y in poly], (W3, H3))).astype(float) / 255
    # 흙 면 색
    X = np.linspace(0, 1, W3)[None, :]
    Y = np.linspace(0, 1, H3)[:, None]
    curve = 1.0 + 0.10 * np.cos((X - 0.38) * math.pi * 1.15) - 0.05 - 0.04 * Y
    lo = _noise((H3, W3), max(10, W3 // 8), rnd) - 0.5
    sp = _noise((H3, W3), 3, rnd) - 0.5
    wheel = np.sin(Y * H3 / (Lm * 0.011) + lo * 3.0) * 0.012
    shade = curve + lo * 0.08 + sp * 0.05 + wheel
    # 깨진 가장자리 쪽 어둡게 (가장자리에서 안으로 번짐)
    inner = np.asarray(Image.fromarray((face_m * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(Lm * 0.012))).astype(float) / 255
    shade = shade * (0.86 + 0.14 * np.clip((inner - 0.5) * 2.2, 0, 1))
    face = np.clip(CLAY[None, None, :] * shade[..., None], 0, 1)
    edge = np.array(EDGE, float)[None, None, :] / 255 * (1 + lo[..., None] * 0.2)
    out = np.zeros((H3, W3, 4))
    out[..., :3] = edge
    out[..., 3] = thick_m
    # 면 (위로 덮기)
    out[..., :3] = out[..., :3] * (1 - face_m[..., None]) + face * face_m[..., None]
    out[..., 3] = np.maximum(out[..., 3], face_m)
    # --- 3. 뇌문 띠 (면 안에서만)
    bm = np.asarray(_meander((W3, H3), 0, W3, by0, bh, max(2, Lm * 0.0075))).astype(float) / 255
    bm = bm * face_m
    out[..., :3] = out[..., :3] * (1 - bm[..., None]) + GLOSS[None, None, :] * bm[..., None]
    # --- 4. 그림 얹기
    fa = np.zeros((H3, W3)); fa[:H2, :W2] = fig[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[:H2, :W2] = fig[..., :3]
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
