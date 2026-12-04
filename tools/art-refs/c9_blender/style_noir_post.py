"""noir 후처리: 판에서 떠 보이게 하는 빛 테 둘 (고른 외곽선이 아님).

1. 빛 쪽 (왼쪽 위) 가장자리 안쪽: 가는 밝은 테 (따뜻한 흰빛) — 센 해가 모서리를 긁은 자리
2. 검은 쪽 가장자리 안쪽: 그 그림의 별색 되비침 (Hades 식 역광) — 검정이 판 색에 묻히지 않게.
   검은 화소 위에만, 빛 반대쪽을 향한 가장자리에만 그림
3. 별색은 그림 안 화소 수로 알아냄 (style_noir.SPOT 의 색 중 가장 많은 것)
"""
import os
import numpy as np
from PIL import Image, ImageFilter

SPOTS = {'red': ((179, 18, 27), (232, 53, 42), (255, 70, 52)),
         'sulphur': ((217, 164, 18), (255, 224, 74), (255, 214, 60)),
         'teal': ((26, 158, 152), (95, 240, 222), (70, 235, 215))}
RIMC = np.array([1.0, 0.95, 0.84])
U = np.array([-0.83, -0.56])               # 빛 쪽 (화면 x 오른쪽, y 아래)
U = U / np.linalg.norm(U)
LIT_W, BACK_W = 4.5, 6.5                   # 1024 기준 픽셀


def shift(a, dx, dy):
    return np.roll(np.roll(a, int(round(dy)), 0), int(round(dx)), 1)


def edge_from(A, d, w, n=4):
    """d 방향 바깥이 비어 있는 가장자리 띠 (안쪽 w 픽셀), 부드럽게 여러 번 밀어 합침."""
    out = np.zeros_like(A)
    for i in range(1, n + 1):
        s = w * i / n
        out = np.maximum(out, A * (1 - shift(A, -d[0] * s, -d[1] * s)))
    return out


def which_spot(rgb, A):
    m = A > 0.9
    best, bn = 'red', -1
    for k, cols in SPOTS.items():
        n = 0
        for c in cols[:2]:
            n += int((np.abs(rgb[m] - np.array(c) / 255).max(-1) < 0.06).sum())
        if n > bn:
            best, bn = k, n
    return best


def post(im):
    a = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255
    H0, W0 = a.shape[:2]
    k = max(H0, W0) / 1024.0
    P = int(max(H0, W0) * 0.03)
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    A = a[..., 3]
    rgb = a[..., :3].copy()
    spot = np.array(SPOTS[which_spot(rgb, A)][2]) / 255
    lum = rgb.max(-1)
    dark = (lum < 0.09).astype(np.float32)
    # 1. 빛 쪽 밝은 테 (가장자리 바로 안, 가늘게)
    lit = edge_from(A, U, LIT_W * k) * (A > 0.5)
    lit = np.asarray(Image.fromarray((lit * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6 * k)),
                     np.float32) / 255
    # 2. 검은 쪽 별색 역광: 빛 반대쪽 + 아래쪽을 향한 가장자리, 검은 화소 위에만
    back = edge_from(A, -U, BACK_W * k)
    back = back * dark * (A > 0.5)
    back = np.asarray(Image.fromarray((back * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8 * k)),
                      np.float32) / 255
    if BOARD():
        # 판 컷: 테를 굵게 (28px 에서 한 화소쯤 남게), 방향을 부채꼴로 넓혀 실루엣 둘레 대부분을 덮음
        # (빛 쪽 반은 흰빛, 검은 쪽 반은 별색 — 고른 테두리가 아니라 빛 방향으로 갈린 역광)
        def rot(v, deg):
            c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg))
            return np.array([v[0] * c - v[1] * s_, v[0] * s_ + v[1] * c])
        lit = np.zeros_like(A); back = np.zeros_like(A)
        for dg in (-30, 0, 30):
            lit = np.maximum(lit, edge_from(A, rot(U, dg), 8 * k, 5))
            back = np.maximum(back, edge_from(A, rot(-U, dg), 11 * k, 5))
        lit = lit * (A > 0.5) * (1 - back)
        back = back * (A > 0.5) * np.maximum(dark, 0.35)
        lit = lit * np.maximum(1 - dark, 0.6)
        lit = np.asarray(Image.fromarray((lit * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0 * k)),
                         np.float32) / 255
        back = np.asarray(Image.fromarray((back * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0 * k)),
                          np.float32) / 255
    rgb = rgb * (1 - back[..., None]) + spot[None, None, :] * back[..., None]
    rgb = rgb * (1 - lit[..., None] * 0.9) + RIMC[None, None, :] * lit[..., None] * 0.9
    a[..., :3] = np.clip(rgb, 0, 1)
    if not BOARD():
        a = _spotlight(a, spot)
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')


def BOARD():
    return os.environ.get('C11_CUT') == 'board'


def _spotlight(a, spot):
    """카드 컷 받침: 코믹 표지식 둥근 조명 원 (별색을 눌러 둔 평평한 색, 가장자리 딱 끊김).
    대상보다 작게 두어 대상이 원 밖으로 삐져나옴 — 검은 덩어리가 원 위에서 읽힌다."""
    ys, xs = np.nonzero(a[..., 3] > 0.5)
    if not len(ys):
        return a
    hh, ww = ys.max() - ys.min(), xs.max() - xs.min()
    R = 0.36 * max(hh, ww)
    # 원이 화면 밖으로 잘리지 않게 여백
    py_ = int(max(0, R - hh / 2) + 4)
    a = np.pad(a, ((py_, py_), (4, 4), (0, 0)))
    A = a[..., 3]
    ys, xs = np.nonzero(A > 0.5)
    H, W = A.shape
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    cy -= 0.04 * R
    S = 3
    yy, xx = np.mgrid[0:H * S, 0:W * S] / S
    d = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    disc = (d < R).astype(np.float32).reshape(H, S, W, S).mean((1, 3))
    col = spot * 0.3 + np.array([0.11, 0.105, 0.12]) * 0.7
    # 아래 반쪽은 조금 더 어둡게 (빛이 위에서)
    ramp = np.clip((np.mgrid[0:H, 0:W][0] - (cy - R)) / (2 * R), 0, 1)
    colp = col[None, None, :] * (1.08 - 0.22 * ramp[..., None])
    out_a = A + disc * (1 - A)
    rgb = (a[..., :3] * A[..., None] + colp * (disc * (1 - A))[..., None]) / np.maximum(out_a, 1e-4)[..., None]
    return np.dstack([rgb, out_a])
