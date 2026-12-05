"""papercut 후처리: 붉은 종이 한 장을 오린 전지.

1. 키 색 (#0000ff) = 오린 구멍 -> 알파 0 (가장자리 섞임은 풀어서 종이 색 되살림)
2. 종이 결: 아주 옅은 얼룩 + 가는 섬유 (밝고 어두운 짧은 실) — 색은 붉은 종이 하나
   칼로 자른 가장자리 안쪽 한 픽셀은 살짝 짙게 (자른 면이 또렷하게)
3. 카드 컷: 금박 뿌린 선지 (洒金宣) 한 장 위에 붙임 — 종이 가장자리는 손으로 뜯은 듯 살짝 들쭉날쭉,
   붙인 종이 아래 아주 옅은 그림자, 오른쪽 아래 낙관 (붉은 도장) 하나
4. 판 컷 (C11_CUT=board): 바탕 없이 오린 종이 그 자체 + 아주 옅은 그림자 (구멍으로 판이 비침)
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

XUAN = np.array([241, 232, 211], float) / 255     # 선지
FLECK = np.array([214, 172, 72], float) / 255     # 뿌린 금박
SEAL = (178, 38, 30)


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _erode(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MinFilter(2 * int(r) + 1))).astype(float) / 255


def _unkey(im):
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3]
    k = np.clip((rgb[..., 2] - 0.11) / 0.89, 0, 1)
    inv = np.maximum(1 - k, 1e-3)
    rgb = rgb.copy()
    rgb[..., 0] = np.clip(rgb[..., 0] / inv, 0, 1)
    rgb[..., 1] = np.clip(rgb[..., 1] / inv, 0, 1)
    rgb[..., 2] = np.clip((rgb[..., 2] - k) / inv, 0, 0.2)
    al = al * (1 - k)
    return rgb, al


def _fibers(shape, rnd, n, Lm, val):
    h, w = shape
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = rnd.random() * w, rnd.random() * h
        ang = rnd.random() * math.pi
        L = Lm * (0.01 + rnd.random() * 0.03)
        pts = [(x, y)]
        for _k in range(4):
            ang += (rnd.random() - 0.5) * 0.9
            x += math.cos(ang) * L / 4; y += math.sin(ang) * L / 4
            pts.append((x, y))
        d.line(pts, fill=int(val * (0.5 + rnd.random() * 0.5)), width=1)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(0.5))).astype(float) / 255


def _paper(rgb, al, rnd, Lm):
    """붉은 (· 금) 종이 결."""
    H, W = al.shape
    lo = _noise((H, W), max(6, int(Lm * 0.06)), rnd) - 0.5
    sp = _noise((H, W), 2, rnd) - 0.5
    lt = _fibers((H, W), rnd, int(Lm * 1.2), Lm, 1.0)
    dk = _fibers((H, W), rnd, int(Lm * 0.6), Lm, 1.0)
    f = 1 + lo * 0.07 + sp * 0.05 - dk * 0.10
    rgb = np.clip(rgb * f[..., None] + lt[..., None] * 0.10 * np.array([1.0, 0.55, 0.5]), 0, 1)
    # 자른 가장자리 한 픽셀 안쪽: 살짝 짙게
    hard = (al > 0.5).astype(float)
    edge = np.clip(hard - _erode(hard, max(1, Lm * 0.0016)), 0, 1)
    edge = _blur(edge, 0.5) * hard
    rgb = rgb * (1 - 0.18 * edge[..., None])
    return rgb


def _shadow(al, dx, dy, r):
    H, W = al.shape
    s = np.zeros_like(al)
    dx, dy = int(round(dx)), int(round(dy))
    s[max(0, dy):H, max(0, dx):W] = al[0:H - max(0, dy), 0:W - max(0, dx)]
    return _blur(s, r)


def _deckle(x0, y0, x1, y1, prnd, Lm):
    """선지 한 장: 네 변을 살짝 들쭉날쭉 (뜯은 결)."""
    pts = []
    for (ax, ay, bx, by) in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)):
        L = math.hypot(bx - ax, by - ay)
        n = max(8, int(L / (Lm * 0.012)))
        nx, ny = (by - ay) / L, -(bx - ax) / L
        for i in range(n):
            t = i / n
            j = (prnd.random() - 0.5) * Lm * 0.006 + math.sin(t * 9 + prnd.random()) * Lm * 0.002
            pts.append((ax + (bx - ax) * t + nx * j, ay + (by - ay) * t + ny * j))
    return pts


def _seal(size, prnd):
    """낙관: 붉은 네모 도장 + 하얀 새김 획 몇 (전서 느낌의 곧은 획)."""
    S = size * 4
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=S * 0.08, fill=SEAL + (235,))
    w = max(2, int(S * 0.07))
    m = S * 0.16
    W2 = (236, 226, 205, 255)
    d.rectangle((m * 0.55, m * 0.55, S - m * 0.55, S - m * 0.55), outline=W2, width=max(1, w // 2))
    # 두 글자 (왼 · 오른 세로줄)
    for col in (0, 1):
        cx0 = m + col * (S - 2 * m) / 2 + S * 0.04
        cx1 = cx0 + (S - 2 * m) / 2 - S * 0.08
        ys = [m + (S - 2 * m) * t for t in (0.08, 0.36, 0.64, 0.92)]
        for yy in ys[: 3 + col]:
            d.line((cx0, yy, cx1, yy), fill=W2, width=w)
        xm = (cx0 + cx1) / 2 + (prnd.random() - 0.5) * S * 0.04
        d.line((xm, ys[0], xm, ys[-1] if col else ys[2]), fill=W2, width=w)
        if col == 0:
            d.line((cx0, ys[2], cx0 + S * 0.02, ys[3]), fill=W2, width=w)
            d.line((cx1, ys[2], cx1, ys[3]), fill=W2, width=w)
    im = im.resize((size, size), Image.LANCZOS)
    # 도장 결: 인주가 덜 묻은 자리
    a = np.asarray(im).astype(float)
    rnd = np.random.default_rng(size)
    n = _noise((size, size), max(2, size // 6), rnd)
    a[..., 3] *= np.clip(0.55 + n * 0.8, 0, 1)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def _board(rgb, al, rnd, Lm):
    H, W = al.shape
    m = int(Lm * 0.05)
    H3, W3 = H + 2 * m, W + 2 * m
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = al
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = rgb
    fc = _paper(fc, fa, rnd, Lm)
    fc = np.clip(fc * 1.10, 0, 1)    # 어두운 판 위에서 붉은 종이가 죽지 않게
    sh = _shadow(fa, Lm * 0.010, Lm * 0.014, Lm * 0.008) * 0.45
    out = np.zeros((H3, W3, 4))
    out[..., 3] = sh * (1 - fa)
    out[..., :3] = 0.02
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    W, H = im.size
    rnd = np.random.default_rng(W * 7 + H)
    prnd = random.Random(W * 13 + H * 7)
    Lm = max(W, H)
    rgb, al = _unkey(im)
    if os.environ.get('C11_CUT') == 'board':
        return _board(rgb, al, rnd, Lm)
    # --- 선지 한 장
    m = int(Lm * 0.10)
    W3, H3 = W + 2 * m, H + 2 * m
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = al
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = rgb
    ys, xs = np.nonzero(fa > 0.3)
    pad = Lm * 0.055
    x0, x1 = xs.min() - pad, xs.max() + pad
    y0, y1 = ys.min() - pad, ys.max() + pad
    poly = _deckle(x0, y0, x1, y1, prnd, Lm)
    pm = Image.new('L', (W3 * 2, H3 * 2), 0)
    ImageDraw.Draw(pm).polygon([(x * 2, y * 2) for x, y in poly], fill=255)
    sheet = np.asarray(pm.resize((W3, H3), Image.LANCZOS)).astype(float) / 255
    lo = _noise((H3, W3), max(10, W3 // 6), rnd) - 0.5
    md = _noise((H3, W3), max(4, W3 // 50), rnd) - 0.5
    fib = _fibers((H3, W3), rnd, int(Lm * 2.0), Lm, 1.0)
    bg = XUAN[None, None, :] * (1 + lo[..., None] * 0.05 + md[..., None] * 0.03 - fib[..., None] * 0.06)
    # 뿌린 금박: 작은 조각 (모서리 각진 다각형)
    fl = Image.new('L', (W3, H3), 0)
    d = ImageDraw.Draw(fl)
    for _ in range(int(Lm * 0.05)):
        cx, cy = prnd.uniform(x0, x1), prnd.uniform(y0, y1)
        r = Lm * prnd.uniform(0.002, 0.007)
        k = prnd.randint(3, 6)
        a0 = prnd.random() * 6.3
        d.polygon([(cx + math.cos(a0 + i * 6.283 / k + prnd.uniform(-.4, .4)) * r * prnd.uniform(0.5, 1.2),
                    cy + math.sin(a0 + i * 6.283 / k + prnd.uniform(-.4, .4)) * r * prnd.uniform(0.5, 1.2))
                   for i in range(k)], fill=prnd.randint(150, 230))
    fl = np.asarray(fl).astype(float) / 255
    fsh = 1 + (_noise((H3, W3), 3, rnd) - 0.5) * 0.4
    bg = bg * (1 - fl[..., None]) + np.clip(FLECK[None, None, :] * fsh[..., None], 0, 1) * fl[..., None]
    # 선지 가장자리: 살짝 짙고 얇게 (뜯긴 섬유)
    inner = _blur(sheet, Lm * 0.004)
    bg = bg * (0.94 + 0.06 * np.clip((inner - 0.5) * 2.5, 0, 1))[..., None]
    out = np.zeros((H3, W3, 4))
    out[..., :3] = np.clip(bg, 0, 1)
    out[..., 3] = sheet
    # 선지 아래 그림자 (판에서 살짝 뜸)
    ssh = _shadow(sheet, Lm * 0.006, Lm * 0.009, Lm * 0.006) * 0.45 * (1 - sheet)
    # 붙인 종이 그림자
    sh = _shadow(fa, Lm * 0.004, Lm * 0.006, Lm * 0.0035) * 0.30 * (1 - fa)
    out[..., :3] = out[..., :3] * (1 - sh[..., None] * np.array([0.75, 0.85, 0.9]))
    # 낙관 (오른쪽 아래, 그림과 안 겹치는 쪽 아래 구석)
    ss = int(Lm * 0.075)
    seal = np.asarray(_seal(ss, prnd)).astype(float) / 255
    sx, sy = int(x1 - pad * 0.35 - ss), int(y1 - pad * 0.30 - ss)
    sa = np.zeros((H3, W3)); scol = np.zeros((H3, W3, 3))
    sa[sy:sy + ss, sx:sx + ss] = seal[..., 3]; scol[sy:sy + ss, sx:sx + ss] = seal[..., :3]
    sa = sa * (1 - _blur((fa > 0.1).astype(float), 2) > 0.5) * sheet
    out[..., :3] = out[..., :3] * (1 - sa[..., None]) + scol * sa[..., None]
    # 오린 종이
    fc = _paper(fc, fa, rnd, Lm)
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(np.maximum(out[..., 3], fa), ssh)
    # 선지 바깥 그림자 자리 색
    outside = (1 - sheet) * (1 - fa)
    out[..., :3] = out[..., :3] * (1 - outside[..., None]) + 0.02 * outside[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
