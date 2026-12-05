"""deco 후처리: 검은 옻칠 판 + 금 계단 테 + 해살 (아르데코 엘리베이터 문 · 포스터 결).

카드 컷
1. 판: 네모 판의 네 모서리를 계단 둘로 깎음 (지구라트 모서리)
2. 테: 바깥 금 띠 → 검은 틈 → 가는 금 줄 → 안 판 (모두 같은 계단 모서리)
3. 안 판: 검정 위에 아래 가운데서 퍼지는 해살 (검정 · 짙은 청록 번갈아, 아주 옅게)
4. 석판 인쇄 결: 아주 옅은 낟알
판 컷 (C11_CUT=board): 판 없이 그림만 + 각진 금 띠 둘레 (네모로 넓힌 모양이라 모서리가 각짐),
그림과 금 띠 사이는 검은 틈 한 줄.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

GOLD_D = np.array([122, 90, 25], float) / 255
GOLD = np.array([201, 154, 51], float) / 255
GOLD_L = np.array([239, 205, 114], float) / 255
FIELD = np.array([18, 19, 22], float) / 255
RAY = np.array([24, 36, 38], float) / 255
GAP = np.array([14, 14, 16], float) / 255


def _noise(shape, cell, rnd):
    h, w = shape
    sm = rnd.random((max(2, h // cell + 2), max(2, w // cell + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _dil(m, r):
    """네모 넓히기 (각진 모서리): 가로 · 세로 따로 최대값."""
    r = int(round(r))
    if r <= 0:
        return m.copy()
    o = m.copy()
    # 가로
    a = o.copy()
    for s in range(1, r + 1):
        a[:, s:] = np.maximum(a[:, s:], o[:, :-s])
        a[:, :-s] = np.maximum(a[:, :-s], o[:, s:])
    b = a.copy()
    for s in range(1, r + 1):
        b[s:, :] = np.maximum(b[s:, :], a[:-s, :])
        b[:-s, :] = np.maximum(b[:-s, :], a[s:, :])
    return b


def _fillholes(m):
    im = Image.fromarray((m > 0.5).astype(np.uint8) * 255).copy()
    ImageDraw.floodfill(im, (0, 0), 128)
    return np.maximum((m > 0.5).astype(float), (np.asarray(im) == 0).astype(float))


def _soft(m, r=0.8):
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _stepped(x0, y0, x1, y1, s, n=2):
    """네 모서리를 안으로 꺾은 계단 n 단으로 깎은 네모 (화면 좌표, 시계 방향 점)."""
    P = []
    for (cx, cy), u, v in (((x0, y0), (0, -1), (1, 0)), ((x1, y0), (1, 0), (0, 1)),
                           ((x1, y1), (0, 1), (-1, 0)), ((x0, y1), (-1, 0), (0, -1))):
        px, py = cx - n * s * u[0], cy - n * s * u[1]
        P.append((px, py))
        for _ in range(n):
            px, py = px + v[0] * s, py + v[1] * s; P.append((px, py))
            px, py = px + u[0] * s, py + u[1] * s; P.append((px, py))
    return P


def _mask(poly, size, ss=2):
    m = Image.new('L', (size[0] * ss, size[1] * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in poly], fill=255)
    return np.asarray(m.resize(size, Image.LANCZOS)).astype(float) / 255


def _board(im):
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    Lm = max(W, H)
    m = int(Lm * 0.07)
    W3, H3 = W + 2 * m, H + 2 * m
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = a[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = a[..., :3]
    hard = (fa > 0.5).astype(float)
    g1 = _fillholes(_dil(hard, Lm * 0.007))
    g2 = _fillholes(_dil(hard, Lm * 0.024))
    g2i = _fillholes(_dil(hard, Lm * 0.0185))
    out = np.zeros((H3, W3, 4))
    # 금 띠: 바깥 짙은 금 한 줄 + 밝은 금 (위 · 왼쪽이 조금 밝게)
    yy = np.linspace(0, 1, H3)[:, None] * np.ones((1, W3))
    gold = GOLD_L[None, None, :] * (1 - 0.25 * yy[..., None]) + GOLD[None, None, :] * 0.25 * yy[..., None]
    s2 = _soft(g2, 0.9)
    s2i = _soft(g2i, 0.9)
    col = GOLD_D[None, None, :] * (1 - s2i[..., None]) + gold * s2i[..., None]
    out[..., :3] = col
    out[..., 3] = s2
    s1 = _soft(g1, 0.8)
    out[..., :3] = out[..., :3] * (1 - s1[..., None]) + GAP[None, None, :] * s1[..., None]
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return _board(im)
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rnd = np.random.default_rng(W * 7 + H)
    Lm = max(W, H)
    # 판 크기: 그림 + 여백, 너무 길쭉하면 짧은 쪽을 늘림
    m = int(Lm * 0.16)
    W2, H2 = W + 2 * m, H + 2 * m
    fa = np.zeros((H2, W2)); fa[m:m + H, m:m + W] = a[..., 3]
    fc = np.zeros((H2, W2, 3)); fc[m:m + H, m:m + W] = a[..., :3]
    ys, xs = np.nonzero(fa > 0.3)
    pad = Lm * 0.075
    x0, x1 = xs.min() - pad, xs.max() + pad
    y0, y1 = ys.min() - pad, ys.max() + pad
    w, h = x1 - x0, y1 - y0
    if w / h > 1.7:
        d = (w / 1.7 - h) / 2; y0 -= d; y1 += d
    elif h / w > 1.45:
        d = (h / 1.45 - w) / 2; x0 -= d; x1 += d
    ext = max(0.0, -x0, -y0, x1 - W2, y1 - H2)
    if ext > 0:
        e = int(ext) + 2
        fa = np.pad(fa, e); fc = np.pad(fc, ((e, e), (e, e), (0, 0)))
        x0 += e; x1 += e; y0 += e; y1 += e
        H2, W2 = fa.shape
    S = min(x1 - x0, y1 - y0)
    st = S * 0.045            # 계단 한 단
    t_out = S * 0.030          # 바깥 금 띠
    t_gap = S * 0.016          # 검은 틈
    t_in = S * 0.008           # 가는 금 줄
    outer = _mask(_stepped(x0, y0, x1, y1, st), (W2, H2))
    d1 = t_out
    gapm = _mask(_stepped(x0 + d1, y0 + d1, x1 - d1, y1 - d1, st), (W2, H2))
    d2 = d1 + t_gap
    linem = _mask(_stepped(x0 + d2, y0 + d2, x1 - d2, y1 - d2, st), (W2, H2))
    d3 = d2 + t_in
    field = _mask(_stepped(x0 + d3, y0 + d3, x1 - d3, y1 - d3, st), (W2, H2))
    yy, xx = np.mgrid[0:H2, 0:W2].astype(float)
    # 금: 위에서 아래로 계단 셋 (밝은 금 · 금 · 짙은 금 쪽으로)
    tq = np.clip((yy - y0) / (y1 - y0), 0, 1)
    gold = np.ones_like(tq)[..., None] * GOLD
    out = np.zeros((H2, W2, 4))
    out[..., :3] = gold
    out[..., 3] = outer
    out[..., :3] = out[..., :3] * (1 - gapm[..., None]) + GAP * gapm[..., None]
    out[..., :3] = out[..., :3] * (1 - linem[..., None]) + GOLD_L * linem[..., None]
    # 안 판: 해살 (아래 가운데에서)
    cx, cy = (x0 + x1) / 2, y1 - d3
    ang = np.arctan2(cy - yy, xx - cx)
    nr = 26
    k = np.floor((ang / math.pi) * nr)
    rays = (k.astype(int) % 2 == 0).astype(float)
    # 해살 끝을 살짝 부드럽게 (줄무늬 계단 깨짐 막기)
    rays = _soft(rays, 0.7)
    fieldc = FIELD[None, None, :] * (1 - rays[..., None]) + RAY[None, None, :] * rays[..., None]
    # 아래 가운데 떠오르는 해: 짙은 청록 반원 + 가는 금 테 셋 (그림 뒤)
    rr = np.hypot(xx - cx, yy - cy)
    R0 = (x1 - x0) * 0.22
    sun = _soft((rr < R0).astype(float), 0.8)
    fieldc = fieldc * (1 - sun[..., None]) + np.array([16, 44, 43]) / 255 * sun[..., None]
    lw = max(1.5, S * 0.006)
    for f in (1.0, 0.78, 0.56):
        ringm = _soft((np.abs(rr - R0 * f) < lw * (1.0 if f == 1.0 else 0.7)).astype(float), 0.7)
        fieldc = fieldc * (1 - ringm[..., None]) + GOLD[None, None, :] * 0.9 * ringm[..., None]
    out[..., :3] = out[..., :3] * (1 - field[..., None]) + fieldc * field[..., None]
    # 그림 (판 안에서만)
    fa2 = fa * outer
    out[..., :3] = out[..., :3] * (1 - fa2[..., None]) + fc * fa2[..., None]
    # 석판 낟알
    gr = (_noise((H2, W2), 2, rnd) - 0.5) * 0.05 + (_noise((H2, W2), max(6, W2 // 50), rnd) - 0.5) * 0.04
    out[..., :3] = np.clip(out[..., :3] * (1 + gr[..., None]), 0, 1)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
