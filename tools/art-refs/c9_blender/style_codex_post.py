"""codex 후처리: 안료 얼룩 + 병풍처럼 접힌 사슴 가죽 책 (코덱스) 쪽 위에 올리기.

1. 그림: 광물 안료 얼룩 (색 면만 살짝 들쭉날쭉) · 검은 선은 따뜻한 먹색
2. 책 쪽: 그림을 감싸는 석회 칠한 가죽 면 (조금 기울임), 가장자리 닳아 가죽 갈색이 비침,
   접힌 자국 (세로 골, 왼쪽 면이 살짝 어둡게) · 빨강 테 선 (코덱스 칸 선)
3. 아래 · 오른쪽으로 접힌 쪽들이 겹친 두께 (병풍책)

판 컷 (환경변수 C11_CUT=board, 4차): 책 쪽 없이 대상만. 어두운 판에서 검은 선이 묻히지 않게
대상 둘레에만 석회 바탕이 들쭉날쭉 남은 조각 (굵기가 0 ~ 조금으로 바뀌고 군데군데 끊김, 가장자리는 가죽빛).
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

GESSO = np.array([238, 226, 198], float) / 255
HIDE = np.array([150, 104, 62], float) / 255
EDGE = np.array([112, 74, 44], float) / 255
REDLINE = np.array([178, 58, 40], float) / 255
INK = np.array([30, 23, 19], float) / 255


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _mask(poly, size, ss=2):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in poly], fill=255)
    return np.asarray(m.resize(size, Image.LANCZOS)).astype(float) / 255


def _worn(P, rnd, amp):
    """곧은 변을 잘게 나눠 조금씩 안으로 닳게."""
    out = []
    n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(2, int(L / (amp * 6)))
        dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = dy, -dx          # 안쪽 (시계 방향 점 순서)
        for j in range(k):
            t = j / k
            s = rnd.uniform(0, 1) ** 2 * amp if j else 0
            out.append((a[0] + (b[0] - a[0]) * t + nx * s, a[1] + (b[1] - a[1]) * t + ny * s))
    return out


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return post_board(im)
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3]
    rnd = np.random.default_rng(W * 7 + H)
    # --- 1. 안료 얼룩
    lum = rgb.max(axis=2)
    ink = (lum < 0.2)[..., None].astype(float)
    mott = (_noise((H, W), max(6, W // 40), rnd) - 0.5) * 0.10 + (_noise((H, W), 3, rnd) - 0.5) * 0.05
    rgb = np.clip(rgb * (1 + mott[..., None]), 0, 1)
    rgb = rgb * (1 - ink) + INK * ink

    # --- 2. 책 쪽
    Lm = max(W, H)
    m = int(Lm * 0.16)
    W2, H2 = W + 2 * m, H + 2 * m
    fig = np.zeros((H2, W2, 4))
    fig[m:m + H, m:m + W, :3] = rgb
    fig[m:m + H, m:m + W, 3] = al
    ys, xs = np.nonzero(al > 0.3)
    pad = -Lm * 0.05   # 쪽은 그림보다 조금 작게: 깃 끝 · 빛살 끝이 쪽 밖으로 나옴
    x0, x1 = xs.min() + m - pad, xs.max() + m + pad
    y0, y1 = ys.min() + m - pad, ys.max() + m + pad
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ang = math.radians(-2.0)

    def R(x, y):
        dx, dy = x - cx, y - cy
        return (cx + dx * math.cos(ang) - dy * math.sin(ang), cy + dx * math.sin(ang) + dy * math.cos(ang))
    prnd = random.Random(W * 13 + H * 7)
    page = [R(x0, y0), R(x1, y0), R(x1, y1), R(x0, y1)]
    # 접힌 쪽 겹 (아래 · 오른쪽으로 두 장)
    out = np.zeros((H2, W2, 4))
    th = Lm * 0.016
    for k, shade in ((2, 0.62), (1, 0.80)):
        P = [(x + th * k * 0.8, y + th * k) for x, y in page]
        mk = _mask(_worn(P, prnd, Lm * 0.004), (W2, H2))
        colr = GESSO * shade
        out[..., :3] = out[..., :3] * (1 - mk[..., None]) + colr * mk[..., None]
        out[..., 3] = np.maximum(out[..., 3], mk)
        # 겹 사이 가죽 갈색 선
        ed = mk - np.asarray(Image.fromarray((mk * 255).astype(np.uint8)).filter(
            ImageFilter.MinFilter(3))).astype(float) / 255
        out[..., :3] = out[..., :3] * (1 - ed[..., None]) + EDGE * ed[..., None]
    face = _mask(_worn(page, prnd, Lm * 0.006), (W2, H2))
    # 석회 면: 얼룩 · 잔 결
    lo = _noise((H2, W2), max(10, W2 // 7), rnd) - 0.5
    sp = _noise((H2, W2), 2, rnd) - 0.5
    shade = 1.0 + lo * 0.045 + sp * 0.04
    X = np.arange(W2)[None, :].astype(float)
    Y = np.arange(H2)[:, None].astype(float)
    # 접힌 골: 왼쪽 38% 쯤 세로 (기운 쪽 따라)
    fx = x0 + (x1 - x0) * 0.38
    u = (X - cx) * math.cos(-ang) - (Y - cy) * math.sin(-ang) + cx    # 쪽 좌표 x
    v = (X - cx) * math.sin(-ang) + (Y - cy) * math.cos(-ang) + cy    # 쪽 좌표 y
    left = np.clip((fx - u) / (Lm * 0.006), 0, 1)
    shade = shade * (1 - 0.07 * left)
    crease = np.exp(-((u - fx) / (Lm * 0.004)) ** 2)
    shade = shade * (1 - 0.18 * crease) + 0.06 * np.exp(-((u - fx - Lm * 0.008) / (Lm * 0.004)) ** 2)
    pg = np.clip(GESSO[None, None, :] * shade[..., None], 0, 1)
    # 닳은 가장자리: 석회가 벗겨져 가죽이 비침
    inner = np.asarray(Image.fromarray((face * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(Lm * 0.010))).astype(float) / 255
    flake = _noise((H2, W2), max(4, W2 // 60), rnd)
    hide = np.clip((1 - inner) * 2.6 - 0.55 + (flake - 0.5) * 1.0, 0, 1) * (flake > 0.5)
    pg = pg * (1 - hide[..., None]) + HIDE * hide[..., None]
    # 빨강 테 선 (안쪽)
    ins = Lm * 0.022
    tw = Lm * 0.0055
    rl = ((np.abs(u - (x0 + ins)) < tw) | (np.abs(u - (x1 - ins)) < tw)) & (v > y0 + ins - tw) & (v < y1 - ins + tw)
    rl |= ((np.abs(v - (y0 + ins)) < tw) | (np.abs(v - (y1 - ins)) < tw)) & (u > x0 + ins - tw) & (u < x1 - ins + tw)
    rlf = np.asarray(Image.fromarray((rl * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))) / 255
    rlf = rlf * (0.85 + 0.15 * (flake > 0.3))
    pg = pg * (1 - rlf[..., None]) + REDLINE * rlf[..., None]
    out[..., :3] = out[..., :3] * (1 - face[..., None]) + pg * face[..., None]
    out[..., 3] = np.maximum(out[..., 3], face)
    # --- 그림 얹기 (석회 결이 조금 비침)
    fa = fig[..., 3]
    fc = fig[..., :3] * (1 + sp[..., None] * 0.06)
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post_board(im):
    """판 컷: 안료 얼룩 + 대상 둘레에만 남은 석회 조각 (고른 테 아님)."""
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3]
    rnd = np.random.default_rng(W * 7 + H)
    lum = rgb.max(axis=2)
    ink = (lum < 0.2)[..., None].astype(float)
    mott = (_noise((H, W), max(6, W // 40), rnd) - 0.5) * 0.10 + (_noise((H, W), 3, rnd) - 0.5) * 0.05
    rgb = np.clip(rgb * (1 + mott[..., None]), 0, 1)
    rgb = rgb * (1 - ink) + INK * ink
    ys, xs = np.nonzero(al > 0.3)
    Lm = int(max(xs.max() - xs.min(), ys.max() - ys.min()))
    m = int(Lm * 0.05)
    W2, H2 = W + 2 * m, H + 2 * m
    fa = np.zeros((H2, W2))
    fa[m:m + H, m:m + W] = al
    fc = np.zeros((H2, W2, 3))
    fc[m:m + H, m:m + W] = rgb
    # 석회 조각: 대상 모양을 흐려 문턱을 잡음 - 문턱을 잡음으로 흔들어 굵기가 바뀌고 군데군데 끊김
    r = float(Lm * 0.017)
    g = np.asarray(Image.fromarray((fa * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))) / 255
    nz = _noise((H2, W2), max(8, int(Lm / 14)), rnd)
    nz2 = _noise((H2, W2), max(3, int(Lm / 60)), rnd)
    thr = 0.14 + 0.6 * np.clip((nz - 0.3) * 1.8, 0, 1) + (nz2 - 0.5) * 0.12
    gz = np.clip((g - thr) / 0.035, 0, 1)
    gz = np.maximum(gz, fa)
    sp = _noise((H2, W2), 2, rnd) - 0.5
    lo = _noise((H2, W2), max(10, W2 // 7), rnd) - 0.5
    pg = np.clip(GESSO[None, None, :] * (1 + lo[..., None] * 0.05 + sp[..., None] * 0.05), 0, 1)
    # 가장자리 닳음: 석회가 얇은 곳은 가죽 빛
    edge = np.clip((g - thr) / 0.12, 0, 1)
    hide = np.clip(1 - edge * 1.6 + (nz2 - 0.5) * 0.6, 0, 1)
    pg = pg * (1 - hide[..., None] * 0.75) + HIDE * (hide[..., None] * 0.75)
    out = np.zeros((H2, W2, 4))
    out[..., :3] = pg
    out[..., 3] = gz
    fcc = fc * (1 + sp[..., None] * 0.06)
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fcc * fa[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
