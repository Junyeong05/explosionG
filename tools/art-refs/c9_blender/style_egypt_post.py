"""egypt 후처리: 색칠한 석회 벽 조각 위 얕은 부조.

1. 안료 결: 면마다 아주 옅은 얼룩 · 낟알 (붓 자국), 색은 평면 그대로
2. 파낸 부조 (sunk relief): 그림 윤곽 바로 바깥에 파낸 벽 — 빛(왼쪽 위) 쪽은 그늘, 반대쪽은 밝은 날
3. 벽 조각: 네모난 벽돌 조각에 모서리 한둘이 깨져 나감 (들쭉날쭉한 깨진 면 + 아래 · 오른쪽 두께)
   석회 바탕 (크림) · 얼룩 · 가는 금
4. 발 아래 색 블록 띠 (이집트 무덤 벽 테두리: 파랑 · 빨강 · 초록 · 노랑 칸, 검은 줄 사이)
5. 벗겨진 칠: 깨진 가장자리 · 금 근처에서 칠이 떨어져 석회가 드러남 (조금)
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PLASTER = np.array([228, 212, 176], float) / 255
EDGE = np.array([150, 128, 96], float) / 255       # 깨진 두께 (석회 속)
GYPS = np.array([238, 230, 210], float) / 255      # 칠이 벗겨진 곳
LIGHT = np.array([-0.70, -0.72])                   # 빛 방향 (화면: 왼쪽 위에서)
BAND = [(47, 108, 166), (176, 60, 38), (60, 138, 104), (219, 164, 60)]
INK = (27, 22, 19)


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _dilate(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MaxFilter(2 * int(r) + 1))).astype(float) / 255


def _jag(p, q, amp, depth, rnd, out):
    if depth == 0:
        out.append(p); return
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    s = rnd.uniform(-1.0, 1.0) * amp * L
    m = (m[0] + nx * s, m[1] + ny * s)
    _jag(p, m, amp * 0.8, depth - 1, rnd, out)
    _jag(m, q, amp * 0.8, depth - 1, rnd, out)


def _slab(x0, y0, x1, y1, rnd, Lm):
    """네모 벽 조각: 모서리 둘을 비스듬히 깨뜨리고, 변은 살짝 들쭉날쭉."""
    W, H = x1 - x0, y1 - y0
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    broken = rnd.sample(range(4), 2)
    P = []
    for i, c in enumerate(cs):
        if i in broken:
            a = rnd.uniform(0.10, 0.20) * min(W, H)
            b = rnd.uniform(0.10, 0.20) * min(W, H)
            prv, nxt = cs[i - 1], cs[(i + 1) % 4]
            def toward(p, q, d):
                L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
                return (p[0] + (q[0] - p[0]) / L * d, p[1] + (q[1] - p[1]) / L * d)
            P += [toward(c, prv, a), toward(c, nxt, b)]
        else:
            P.append(c)
    out = []
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        # 원래 네모 변은 덜 (잘 다듬은 벽 면), 깨진 변은 더 들쭉날쭉
        straight = abs(p[0] - q[0]) < 1 or abs(p[1] - q[1]) < 1
        _jag(p, q, 0.012 if straight else 0.06, 5, rnd, out)
    return out


def _mask(poly, size, ss=2):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in poly], fill=255)
    return np.asarray(m.resize(size, Image.LANCZOS)).astype(float) / 255


def _band(size, x0, x1, y0, h):
    """색 블록 띠: 위아래 검은 줄 + 칸 (파랑 · 빨강 · 초록 · 노랑, 사이 흰 · 검은 가름)."""
    im = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    t = max(2, int(h * 0.12))
    d.rectangle((x0, y0, x1, y0 + t), fill=INK + (255,))
    d.rectangle((x0, y0 + h - t, x1, y0 + h), fill=INK + (255,))
    cw = h * 0.95
    x = x0 - cw * 0.3
    k = 0
    while x < x1:
        col = BAND[k % 4]
        d.rectangle((int(x), y0 + t, int(x + cw), y0 + h - t), fill=col + (255,))
        g = max(1, int(cw * 0.10))
        d.rectangle((int(x + cw), y0 + t, int(x + cw + g), y0 + h - t), fill=(236, 226, 202, 255))
        d.rectangle((int(x + cw + g), y0 + t, int(x + cw + 2 * g), y0 + h - t), fill=INK + (255,))
        x += cw + 3 * g
        k += 1
    return im


HALO = 0.024   # 판 컷 석고 테 두께 (긴 변 비율)


def _board(im):
    """판 컷 (C11_CUT=board): 벽 조각 · 색 띠 없이 그림만.
    - 안료 결 · 살짝 벗겨진 칠은 그대로
    - 그림 둘레를 따라가는 옅은 석고빛 테 (파낸 부조의 바닥): 가장자리는 깨진 석고처럼 들쭉날쭉,
      그 안쪽에 부조 그늘 (빛 쪽 어둡게 · 반대쪽 밝게) 이 한 줄 — 공통 스티커 테가 아닌 벽화의 '파낸 자리'
    """
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rnd = np.random.default_rng(W * 7 + H)
    Lm = max(W, H)
    m = int(Lm * 0.08)
    W3, H3 = W + 2 * m, H + 2 * m
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = a[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = a[..., :3]
    # 안료 결
    tex = (_noise((H3, W3), max(5, W3 // 60), rnd) - 0.5) * 0.10 + (_noise((H3, W3), 2, rnd) - 0.5) * 0.06
    fc = np.clip(fc * (1 + tex[..., None]), 0, 1)
    # 석고 테: 넓히고 · 흔들고 · 둘러싸인 틈은 메움
    r = Lm * HALO
    hard = (fa > 0.5).astype(float)
    sm = _blur(_dilate(hard, r), r * 0.8)
    wob = _noise((H3, W3), max(5, int(Lm * 0.015)), rnd) - 0.5
    wob2 = _noise((H3, W3), max(12, int(Lm * 0.05)), rnd) - 0.5
    halo = (np.clip((sm - 0.45 + wob * 0.22 + wob2 * 0.25) / 0.05, 0, 1) > 0.5)
    hm = Image.fromarray((halo * 255).astype(np.uint8)).copy()
    ImageDraw.floodfill(hm, (0, 0), 128)
    halo = np.maximum(halo.astype(float), (np.asarray(hm) == 0).astype(float))
    halo = _blur(halo, 1.0)
    md = _noise((H3, W3), max(4, W3 // 40), rnd) - 0.5
    sp = _noise((H3, W3), 2, rnd) - 0.5
    plas = np.clip(PLASTER[None, None, :] * 0.96 * (1 + md[..., None] * 0.08 + sp[..., None] * 0.05), 0, 1)
    # 깨진 바깥 끝: 석회 속 (짙은 흙빛) 한 줄
    inner = _blur(halo, Lm * 0.004)
    rimk = np.clip(1 - (inner - 0.5) * 2.6, 0, 1) * halo
    plas = plas * (1 - 0.35 * rimk[..., None]) + EDGE[None, None, :] * 0.35 * rimk[..., None]
    out = np.zeros((H3, W3, 4))
    out[..., :3] = plas
    out[..., 3] = halo * 0.95
    # 부조 그늘 (그림 바로 바깥)
    rr = max(2.0, Lm * 0.006)
    s2 = _blur(hard, rr * 0.9)
    gy, gx = np.gradient(s2)
    gn = np.hypot(gx, gy) + 1e-6
    ndl = (-(gx * LIGHT[0] + gy * LIGHT[1])) / gn / math.hypot(*LIGHT)
    wall = _blur(np.clip(_dilate(hard, rr) - hard, 0, 1), 0.6) * (1 - hard) * halo
    out[..., :3] = out[..., :3] * (1 - 0.55 * (np.clip(ndl, 0, 1) * wall)[..., None])
    out[..., :3] = out[..., :3] + (1 - out[..., :3]) * 0.40 * (np.clip(-ndl, 0, 1) * wall)[..., None]
    # 벗겨진 칠 (조금, 그림 안 노이즈 섬만)
    fl = _noise((H3, W3), max(4, W3 // 70), rnd)
    fl2 = _noise((H3, W3), max(12, W3 // 18), rnd)
    flake = np.clip((fl * 0.6 + fl2 * 0.4 - 0.86) / 0.04, 0, 1) * hard
    gyp = np.clip(GYPS[None, None, :] * (1 + md[..., None] * 0.2), 0, 1)
    fc = fc * (1 - flake[..., None]) + gyp * flake[..., None]
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return _board(im)
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3]
    rnd = np.random.default_rng(W * 7 + H)
    prnd = random.Random(W * 13 + H * 7)
    Lm = max(W, H)

    # --- 2. 캔버스 · 조각 크기
    m = int(Lm * 0.10)
    gap = int(Lm * 0.012)
    bh = int(Lm * 0.055)
    W2, H2 = W + 2 * m, H + 2 * m + gap + bh
    fig = np.zeros((H2, W2, 4))
    fig[m:m + H, m:m + W, :3] = rgb
    fig[m:m + H, m:m + W, 3] = al
    # 그림이 차지한 곳 -> 네모 벽 조각
    ys, xs = np.nonzero(fig[..., 3] > 0.3)
    pad = Lm * 0.022
    x0, x1 = xs.min() - pad, xs.max() + pad
    y0, y1 = ys.min() - pad, m + H + gap + bh + pad * 0.5
    by0 = m + H + gap
    th = (Lm * 0.010, Lm * 0.016)
    W3, H3 = W2 + int(th[0]) + 4, H2 + int(th[1]) + 4
    poly = _slab(x0, y0, x1, y1, prnd, Lm)
    face_m = _mask(poly, (W3, H3))
    thick_m = _mask([(x + th[0], y + th[1]) for x, y in poly], (W3, H3))

    # 석회 면
    lo = _noise((H3, W3), max(10, W3 // 7), rnd) - 0.5
    md = _noise((H3, W3), max(4, W3 // 40), rnd) - 0.5
    sp = _noise((H3, W3), 2, rnd) - 0.5
    shade = 1.0 + lo * 0.07 + md * 0.04 + sp * 0.035
    inner = _blur(face_m, Lm * 0.010)
    shade = shade * (0.90 + 0.10 * np.clip((inner - 0.5) * 2.2, 0, 1))
    face = np.clip(PLASTER[None, None, :] * shade[..., None], 0, 1)
    out = np.zeros((H3, W3, 4))
    out[..., :3] = EDGE[None, None, :] * (1 + md[..., None] * 0.3)
    out[..., 3] = thick_m
    out[..., :3] = out[..., :3] * (1 - face_m[..., None]) + face * face_m[..., None]
    out[..., 3] = np.maximum(out[..., 3], face_m)

    # --- 4. 색 블록 띠
    band = np.asarray(_band((W3, H3), int(x0), int(x1), by0, bh)).astype(float) / 255
    fa = np.zeros((H3, W3)); fa[:H2, :W2] = fig[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[:H2, :W2] = fig[..., :3]
    ba = band[..., 3] * face_m
    fc = fc * fa[..., None] + band[..., :3] * (ba * (1 - fa))[..., None]
    fa = np.maximum(fa, ba)
    fc = np.where(fa[..., None] > 1e-4, fc / np.maximum(fa, 1e-4)[..., None], 0)

    # --- 1. 안료 결
    tex = (_noise((H3, W3), max(5, W3 // 60), rnd) - 0.5) * 0.10 + (_noise((H3, W3), 2, rnd) - 0.5) * 0.06
    fc = np.clip(fc * (1 + tex[..., None]), 0, 1)

    # --- 2. 파낸 부조: 그림 바로 바깥 벽 (빛 쪽 그늘 · 반대쪽 밝음) + 그림 안 가장자리 살짝 둥글게
    r = max(2.0, Lm * 0.006)
    hard = (fa > 0.5).astype(float)
    sm = _blur(hard, r * 0.9)
    gy, gx = np.gradient(sm)
    gn = np.hypot(gx, gy) + 1e-6
    # 바깥 방향 법선 = -grad. 빛 쪽 (법선이 빛을 향함) 벽은 안쪽으로 기울어 그늘
    ndl = (-(gx * LIGHT[0] + gy * LIGHT[1])) / gn / math.hypot(*LIGHT)
    wall = np.clip(_dilate(hard, r) - hard, 0, 1)
    wall = _blur(wall, 0.6)
    wall = wall * (1 - hard) * face_m
    dark = np.clip(ndl, 0, 1) * wall
    lite = np.clip(-ndl, 0, 1) * wall
    out[..., :3] = out[..., :3] * (1 - 0.55 * dark[..., None]) + 0.0
    out[..., :3] = out[..., :3] + (1 - out[..., :3]) * 0.45 * lite[..., None]
    # 그림 안: 가장자리에서 살짝 그늘 (오목한 바닥)
    inn = _blur(hard, r * 1.6)
    rim_in = np.clip(1 - inn, 0, 1) * hard * 0.25
    fc = fc * (1 - rim_in[..., None] * np.clip(-ndl + 0.3, 0, 1)[..., None] * 0.6)

    # --- 5. 벗겨진 칠: 조각 가장자리 · 노이즈 섬 (그림 · 띠 위에서만)
    edge_near = np.clip(1 - _blur(face_m, Lm * 0.025) * 1.25, 0, 1) ** 0.7
    fl = _noise((H3, W3), max(4, W3 // 70), rnd)
    fl2 = _noise((H3, W3), max(12, W3 // 18), rnd)
    flake = np.clip((fl * 0.6 + fl2 * 0.4 + edge_near * 0.55 - 0.86) / 0.04, 0, 1)
    flake = flake * fa
    plas = np.clip(GYPS[None, None, :] * (1 + md[..., None] * 0.2), 0, 1)
    fc = fc * (1 - flake[..., None]) + plas * flake[..., None]
    # 벗겨진 가장자리 그늘 한 줄
    fe = np.clip(_dilate(flake, 1.5) - flake, 0, 1) * fa
    fc = fc * (1 - 0.25 * fe[..., None])

    # --- 얹기 (석회 면 안에서만)
    fa = fa * face_m
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]

    # --- 가는 금 두어 줄 (깨진 모서리에서 안으로)
    cr = Image.new('L', (W3, H3), 0)
    d = ImageDraw.Draw(cr)
    for _ in range(2):
        i = prnd.randrange(len(poly))
        x, y = poly[i]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ang = math.atan2(cy - y, cx - x) + prnd.uniform(-0.5, 0.5)
        pts = [(x, y)]
        for _k in range(6):
            ang += prnd.uniform(-0.6, 0.6)
            step = Lm * prnd.uniform(0.02, 0.045)
            x += math.cos(ang) * step; y += math.sin(ang) * step
            pts.append((x, y))
        d.line(pts, fill=255, width=max(1, int(Lm * 0.0025)))
    crm = np.asarray(cr).astype(float) / 255 * face_m
    out[..., :3] = out[..., :3] * (1 - 0.45 * crm[..., None])
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
