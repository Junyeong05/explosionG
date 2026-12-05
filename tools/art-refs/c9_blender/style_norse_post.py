"""norse 후처리: 나무 조각 결 마무리 + 판 컷 둘레.

카드 컷: 렌더에 판자 · 룬 띠가 이미 있다. 여기서는
  1. 아주 고운 나무 먼지 낟알 (평면 CG 느낌 빼기)
  2. 판 가장자리로 갈수록 손때 · 그을음 (기름 먹은 오래된 나무)
판 컷 (C11_CUT=board): 짐승만 렌더됨. 그 둘레를 칼로 오려 낸 판자 조각으로 감싼다:
  - 실루엣을 넓힌 둘레 (각진 칼 자국 꺾임), 짙은 나무 + 가로 결
  - 빛 쪽 (왼쪽 위) 모서리는 모따기 밝은 날, 반대쪽은 그늘진 두께
  - 둘러싸인 틈 (다리 사이 등) 은 판자로 메움 -> 덩어리 하나
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PLANK = np.array([98, 66, 41], float) / 255     # 판자 (짐승보다 밝게: 검은 까마귀도 떨어져 보이게)
PLANK_L = np.array([150, 104, 64], float) / 255  # 모따기 밝은 날
LIGHT = np.array([-0.70, -0.72])                  # 화면 빛 (왼쪽 위)


def _noise(shape, cell, rnd, sx=1.0):
    h, w = shape
    sm = rnd.random((max(2, int(h / cell) + 2), max(2, int(w / (cell * sx)) + 2)))
    im = Image.fromarray((sm * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255


def _blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(float) / 255


def _dilate(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.MaxFilter(2 * int(r) + 1))).astype(float) / 255


def _grain(shape, rnd, Lm):
    """가로 나뭇결: 가로로 길쭉한 노이즈 줄."""
    H, W = shape
    g = _noise((H, W), max(2, Lm * 0.006), rnd, sx=14) - 0.5
    g2 = _noise((H, W), max(3, Lm * 0.02), rnd, sx=6) - 0.5
    return g * 0.20 + g2 * 0.14


def _dust(rgb, al, rnd, Lm):
    H, W = al.shape
    sp = _noise((H, W), 1.2, rnd) - 0.5
    return np.clip(rgb * (1 + sp[..., None] * 0.07), 0, 1)


def _board(im):
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rnd = np.random.default_rng(W * 5 + H)
    Lm = max(W, H)
    m = int(Lm * 0.08)
    W3, H3 = W + 2 * m, H + 2 * m
    fa = np.zeros((H3, W3)); fa[m:m + H, m:m + W] = a[..., 3]
    fc = np.zeros((H3, W3, 3)); fc[m:m + H, m:m + W] = a[..., :3]
    fc = _dust(fc, fa, rnd, Lm)
    hard = (fa > 0.5).astype(float)
    # 둘레: 넓히고 · 큰 흔들림 (칼로 오린 판) · 둘러싸인 틈 메움
    r = Lm * 0.030
    sm = _blur(_dilate(hard, r), r * 0.9)
    wob = _noise((H3, W3), max(6, Lm * 0.05), rnd) - 0.5
    halo = (sm - 0.42 + wob * 0.30) > 0
    hm = Image.fromarray((halo * 255).astype(np.uint8))
    # 칼 자국: 낮은 해상도에서 선형으로 키워 가장자리를 짧은 곧은 면들로 (계단 없이)
    k = 9
    small = hm.resize((max(8, W3 // k), max(8, H3 // k)), Image.BOX)
    hm = small.resize((W3, H3), Image.BILINEAR).point(lambda v: 255 if v > 120 else 0)
    hm2 = hm.copy()
    ImageDraw.floodfill(hm2, (0, 0), 128)
    halo = np.maximum(np.asarray(hm).astype(float) / 255, (np.asarray(hm2) == 0).astype(float))
    halo = np.maximum(halo, hard)
    halo = _blur(halo, 0.8)
    # 판자 면: 짙은 나무 + 가로 결
    gr = _grain((H3, W3), rnd, Lm)
    blot = _noise((H3, W3), max(6, Lm * 0.08), rnd) - 0.5
    wood = np.clip(PLANK[None, None, :] * (1 + gr[..., None] + blot[..., None] * 0.18), 0, 1)
    # 모따기: 둘레 바깥 끝 띠 (빛 쪽 밝게, 반대쪽 그늘)
    s2 = _blur(halo, Lm * 0.004)
    gy, gx = np.gradient(s2)
    gn = np.hypot(gx, gy) + 1e-6
    ndl = ((gx * LIGHT[0] + gy * LIGHT[1]) / gn) / math.hypot(*LIGHT)   # 안쪽을 향한 기울기 . 빛
    edge = np.clip(1 - np.abs(s2 - 0.5) * 2.2, 0, 1) * (halo > 0.05)
    edge = _blur(edge, 0.7)
    lite = np.clip(-ndl, 0, 1) * edge
    dark = np.clip(ndl, 0, 1) * edge
    wood = wood * (1 - 0.15 * edge[..., None])
    wood = wood + (PLANK_L[None, None, :] - wood) * (0.85 * lite[..., None])
    wood = wood * (1 - 0.55 * dark[..., None])
    # 짐승 발치 그늘 (오른쪽 아래로 드리운)
    sh = np.zeros_like(hard)
    d = int(Lm * 0.012)
    sh[d:, d:] = hard[:-d, :-d]
    sh = _blur(sh, Lm * 0.008) * (1 - hard)
    wood = wood * (1 - 0.5 * sh[..., None])
    out = np.zeros((H3, W3, 4))
    out[..., :3] = wood
    out[..., 3] = halo
    out[..., :3] = out[..., :3] * (1 - fa[..., None]) + fc * fa[..., None]
    out[..., 3] = np.maximum(out[..., 3], fa)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')


def post(im):
    if os.environ.get('C11_CUT') == 'board':
        return _board(im)
    W, H = im.size
    a = np.asarray(im.convert('RGBA')).astype(float) / 255
    rgb, al = a[..., :3], a[..., 3]
    rnd = np.random.default_rng(W * 3 + H)
    Lm = max(W, H)
    rgb = _dust(rgb, al, rnd, Lm)
    # 손때: 판 가장자리 쪽 어둡게 (안쪽 거리)
    inner = _blur((al > 0.5).astype(float), Lm * 0.05)
    grime = np.clip(1 - (inner - 0.5) * 2.0, 0, 1) * (al > 0.5)
    mott = _noise(al.shape, max(6, Lm * 0.04), rnd)
    rgb = rgb * (1 - (0.30 * grime * (0.6 + 0.4 * mott))[..., None])
    out = np.dstack([rgb, al])
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA')
