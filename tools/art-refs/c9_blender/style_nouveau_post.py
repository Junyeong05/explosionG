"""nouveau 후처리: 칸 색 그림 -> 무하 석판화.

입력 (Blender): 칸마다 정확한 한 색, 손 선 = LINE 색, 금속 금 = GOLD · GOLD2 색.
1. 칸 경계 (색이 바뀌는 곳) 와 바깥 윤곽에 갈색 선. 굵기는 경계마다 따로:
   바깥 윤곽은 굵고 그늘 쪽 (오른쪽 아래) 은 더 굵게, 안쪽은 가늘게, 낮은 주파수 흔들림으로 붓처럼 들쭉날쭉
2. 칸 채색: 석판 결 (고운 종이 · 잉크 얼룩), 빛은 왼쪽 위, 선 가까이 같은 색 조금 진하게 (부드러운 입체)
3. 금 칸: 황토 -> 밝은 금 띠가 흐르는 금속 + 작은 반짝
4. 손 선 (LINE) 은 그대로 갈색 선
"""
import os
import numpy as np
from PIL import Image, ImageFilter

LINEKEY = (0x38, 0x20, 0x0f)
GOLDKEYS = ((0xc9, 0xa2, 0x4a), (0xa8, 0x84, 0x3a))
INK = np.array([56, 32, 18], np.float32)
INK2 = np.array([78, 46, 24], np.float32)
K_OUT = 0.0062     # 바깥 윤곽 반폭 / 긴 변
K_IN = 0.0030      # 안쪽 경계 반폭
K_SHADE = 0.018    # 선 가까이 진해지는 거리

DIRS4 = ((0, 1), (0, -1), (1, 0), (-1, 0))
DIRS8 = DIRS4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _sh(a, dy, dx):
    return np.roll(np.roll(a, dy, 0), dx, 1)


def _blur(a, s):
    lo, hi = float(a.min()), float(a.max())
    span = (hi - lo) or 1.0
    im = Image.fromarray(np.clip((a - lo) / span * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(s))).astype(np.float32) / 255 * span + lo


def _noise(h, w, gh, gw, seed):
    rnd = np.random.RandomState(seed)
    small = Image.fromarray((rnd.rand(gh, gw) * 255).astype(np.uint8))
    return np.asarray(small.resize((w, h), Image.BICUBIC)).astype(np.float32) / 255


def _lines(bnd, wmap, R):
    """경계 화소 bnd 에서 굵기 wmap (반폭, 화소) 만큼 퍼진 선 (경계마다 굵기가 다름)."""
    line = bnd.copy()
    cur = bnd.copy()
    W = np.where(bnd, wmap, 0).astype(np.float32)
    for i in range(1, R + 1):
        dirs = DIRS8 if i % 2 else DIRS4
        nw = np.zeros_like(W)
        for dy, dx in dirs:
            nw = np.maximum(nw, _sh(W, dy, dx))
        new = (nw >= i) & ~cur
        if not new.any():
            break
        W = np.where(new, nw, W)
        cur |= new
        line |= new
    return line


def post(im):
    W0, H0 = im.size
    L = max(W0, H0)
    R = int(L * K_OUT * 1.9) + 2
    P = R + 4 + (int(L * 0.07) if os.environ.get('C11_CUT') == 'board' else 0)
    src = np.zeros((H0 + 2 * P, W0 + 2 * P, 4), np.uint8)
    src[P:P + H0, P:P + W0] = np.asarray(im.convert('RGBA'))
    H, W = src.shape[:2]
    rgb = src[..., :3].astype(np.int32)
    A = src[..., 3] > 127
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    drawn = A & (np.abs(rgb - np.array(LINEKEY)).max(-1) <= 3)
    gold = np.zeros((H, W), bool)
    for g in GOLDKEYS:
        gold |= A & (np.abs(rgb - np.array(g)).max(-1) <= 3)
    F = A & ~drawn
    # 경계: 바깥 (채움 옆이 빈칸) / 안 (옆이 다른 색 채움)
    outer = np.zeros((H, W), bool)
    inner = np.zeros((H, W), bool)
    for dy, dx in DIRS4:
        nA = _sh(A, dy, dx)
        nF = _sh(F, dy, dx)
        outer |= F & ~nA
        inner |= F & nF & (key != _sh(key, dy, dx))
    # 바깥 윤곽의 그늘 쪽: 바깥 방향이 오른쪽 아래면 굵게
    ab = _blur(A.astype(np.float32), L * 0.006)
    gy, gx = np.gradient(ab)
    gn = np.sqrt(gx * gx + gy * gy) + 1e-6
    side = (-gx * 0.62 - gy * 0.78) / gn         # 바깥 법선 · (오른쪽 아래)
    wob = _noise(H, W, 9, 9, 3)
    wob2 = _noise(H, W, 23, 23, 8)
    wv = 0.55 + 0.75 * wob + 0.35 * (wob2 - 0.5)
    w_out = L * K_OUT * np.clip(wv * (1 + 0.55 * side), 0.45, 2.2)
    w_in = L * K_IN * np.clip(0.6 + 0.8 * wob2 + 0.2 * (wob - 0.5), 0.45, 1.6)
    wmap = np.where(outer, w_out, w_in)
    bnd = outer | inner
    line = _lines(bnd, wmap, R) | drawn
    # ---- 채색
    base = np.stack([(key >> 16) & 255, (key >> 8) & 255, key & 255], -1).astype(np.float32)
    # 칸 안: 선에서 떨어진 거리 -> 가까울수록 같은 색 진하게 (석판의 둘째 판)
    D = max(4, int(L * K_SHADE))
    d = np.zeros((H, W), np.float32)
    cur = line | ~A
    for i in range(D):
        nxt = cur.copy()
        for dy, dx in (DIRS8 if i % 2 else DIRS4):
            nxt |= _sh(cur, dy, dx)
        cur = nxt
        d += ~cur
    g = np.clip(d / D, 0, 1)
    g = g * g * (3 - 2 * g)
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
    lightdir = ((X / W) * 0.55 + (Y / H) * 0.85)           # 0 왼쪽 위 .. 1.4 오른쪽 아래
    lit = 1.06 - 0.10 * lightdir
    rim = 0.86 + 0.14 * g
    paper = _noise(H, W, 180, 180, 21)
    blot = _noise(H, W, 14, 14, 5)
    tex = 1 + 0.035 * (paper - 0.5) + 0.06 * (blot - 0.5)
    col = base * (lit * rim * tex)[..., None]
    # 진한 쪽은 색을 조금 따뜻하게 (갈색 잉크가 비침)
    warm = (1 - rim)[..., None] * 0.9
    col = col * (1 - warm) + (col * 0.8 + np.array([30, 14, 0], np.float32)) * warm
    # ---- 금
    if gold.any():
        ph = (X * 0.8 + Y * 0.6) / (L * 0.045) + _noise(H, W, 7, 7, 31) * 5.0
        band = 0.5 + 0.5 * np.sin(ph)
        band = band ** 1.6
        dark = np.array([126, 88, 34], np.float32)
        mid = np.array([204, 164, 82], np.float32)
        hi = np.array([246, 224, 160], np.float32)
        gk = (0.25 + 0.75 * g)[..., None]
        gc = dark + (mid - dark) * gk
        gc = gc + (hi - gc) * (band * g)[..., None] * 0.75
        isdark = np.zeros((H, W), bool)
        isdark |= A & (np.abs(rgb - np.array(GOLDKEYS[1])).max(-1) <= 3)
        gc = np.where(isdark[..., None], gc * 0.78, gc)
        sp = (_noise(H, W, 60, 60, 41) > 0.9) & (g > 0.6)
        gc = np.where(sp[..., None], np.minimum(gc + 50, 255), gc)
        col = np.where(gold[..., None], gc, col)
    col = np.clip(col, 0, 255)
    # ---- 선 색 (조금씩 다른 갈색)
    lc = INK + (INK2 - INK) * _noise(H, W, 30, 30, 51)[..., None]
    out = np.zeros((H, W, 4), np.float32)
    out[..., :3] = np.where(line[..., None], lc, col)
    alpha = A | line
    out[..., :3] = np.where(alpha[..., None], out[..., :3], INK)
    a_soft = np.clip(_blur(alpha.astype(np.float32), 0.7) * 1.2, 0, 1)
    out[..., 3] = np.where(alpha, 1.0, a_soft) * 255
    if os.environ.get('C11_CUT') == 'board':
        out = _paper_haze(out, alpha, L)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')


def _paper_haze(out, alpha, L):
    """판 컷: 후광 대신 석판 종이빛이 그림 둘레로 옅게 번짐 (테가 아니라 바림)."""
    a = alpha.astype(np.float32)
    h1 = _blur(a, L * 0.010)
    h2 = _blur(a, L * 0.030)
    ha = np.clip(h1 * 0.30 + h2 * 0.22, 0, 0.42)
    hc = np.array([232, 214, 178], np.float32)
    fa = out[..., 3:4] / 255
    hA = ha[..., None]
    ta = fa + hA * (1 - fa)
    rgb = (out[..., :3] * fa + hc * hA * (1 - fa)) / np.maximum(ta, 1e-4)
    return np.concatenate([rgb, ta * 255], -1)
