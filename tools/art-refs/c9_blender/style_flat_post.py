"""c11 `flat` 후처리: 깨끗한 게임 아이콘 마감.

- 바깥 윤곽: 빛 쪽(왼쪽 위)은 가늘고 그늘 쪽(오른쪽 아래)은 굵은 짙은 남색 선 (알파를 그늘 쪽으로 밀어 키움)
- 빛 쪽 밝은 테: 실루엣 안쪽, 빛 쪽 가장자리에 한 줄 (그 자리 색을 밝게)
- 밑 그림자: 아주 흐린 어두운 타원 (판 위에 놓인 듯)
"""
import numpy as np
from PIL import Image, ImageFilter

INK = np.array([0.045, 0.05, 0.072])
SHADOW = np.array([0.02, 0.022, 0.03])
RIM = np.array([1.0, 0.97, 0.9])
U = np.array([-0.55, -0.835])            # 빛 쪽 (화면 x 오른쪽, y 아래)
U = U / np.linalg.norm(U)
# 1024 기준 픽셀
R_THIN, R_THICK, PUSH = 2.6, 6.8, 4.6
RIM_W, RIM_K = 8.0, 0.72
SHADOW_K = 0.42


def shift(a, dx, dy):
    """내용을 (dx, dy) 만큼 옮김 (정수)."""
    return np.roll(np.roll(a, int(round(dy)), 0), int(round(dx)), 1)


def dilate(a, r, ox=0.0, oy=0.0):
    out = np.zeros_like(a)
    ri = int(np.ceil(r))
    for iy in range(-ri, ri + 1):
        for ix in range(-ri, ri + 1):
            d = (ix * ix + iy * iy) ** 0.5
            if d > r + 0.5:
                continue
            w = min(1.0, r + 0.5 - d)
            out = np.maximum(out, shift(a, ix + ox, iy + oy) * w)
    return out


def blur(a, s):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(s)), dtype=np.float32) / 255


def post(im):
    a = np.asarray(im.convert('RGBA'), dtype=np.float32) / 255
    H0, W0 = a.shape[:2]
    k = max(H0, W0) / 1024.0
    P = int(max(H0, W0) * 0.07)
    a = np.pad(a, ((P, P), (P, P), (0, 0)))
    H, W = a.shape[:2]
    A = a[..., 3]
    rgb = a[..., :3]
    # 빛 쪽 밝은 테
    w = RIM_W * k
    inner = shift(A, -U[0] * w, -U[1] * w)       # 빛 쪽에서 w 만큼 안쪽 값
    rim = np.clip(A - inner, 0, 1) * (A > 0.5)
    rim = rim * RIM_K
    lum = rgb.mean(-1, keepdims=True)
    rimc = rgb * 0.3 + RIM[None, None, :] * 0.7 * (0.75 + 0.25 * lum)
    rgb = rgb * (1 - rim[..., None]) + rimc * rim[..., None]
    # 바깥 윤곽: 얇은 한 겹 + 그늘 쪽으로 민 굵은 겹
    O = np.maximum(dilate(A, R_THIN * k), dilate(A, R_THICK * k, -U[0] * PUSH * k, -U[1] * PUSH * k))
    O = np.maximum(O, A)
    # 밑 그림자 타원
    ys, xs = np.nonzero(A > 0.5)
    S = np.zeros_like(A)
    if len(ys):
        y1 = ys.max()
        x0, x1 = xs.min(), xs.max()
        # 아래 20% 줄들의 무게 중심
        low = ys > y1 - (y1 - ys.min()) * 0.2
        cx = xs[low].mean() * 0.6 + (x0 + x1) / 2 * 0.4
        rx = (x1 - x0) * 0.36
        ry = max(6.0, (x1 - x0) * 0.045)
        cy = y1 + ry * 0.2
        yy, xx = np.mgrid[0:H, 0:W]
        e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        S = np.clip(1.0 - e, 0, 1) ** 0.8
        S = blur(S, 10 * k) * SHADOW_K
    # 합치기: 그림자 -> 윤곽 -> 그림
    out_a = S
    out_rgb = SHADOW[None, None, :] * np.ones_like(rgb)
    na = O + out_a * (1 - O)
    out_rgb = (INK[None, None, :] * O[..., None] + out_rgb * (out_a * (1 - O))[..., None]) / np.maximum(na, 1e-4)[..., None]
    out_a = na
    na = A + out_a * (1 - A)
    out_rgb = (rgb * A[..., None] + out_rgb * (out_a * (1 - A))[..., None]) / np.maximum(na, 1e-4)[..., None]
    out = np.dstack([np.clip(out_rgb, 0, 1), np.clip(na, 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
