"""noir 후처리: 판에서 떠 보이게 하는 빛 테 둘 (고른 외곽선이 아님).

1. 빛 쪽 (왼쪽 위) 가장자리 안쪽: 가는 밝은 테 (따뜻한 흰빛) — 센 해가 모서리를 긁은 자리
2. 검은 쪽 가장자리 안쪽: 그 그림의 별색 되비침 (Hades 식 역광) — 검정이 판 색에 묻히지 않게.
   검은 화소 위에만, 빛 반대쪽을 향한 가장자리에만 그림
3. 별색은 그림 안 화소 수로 알아냄 (style_noir.SPOT 의 색 중 가장 많은 것)
"""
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
    rgb = rgb * (1 - back[..., None]) + spot[None, None, :] * back[..., None]
    rgb = rgb * (1 - lit[..., None] * 0.9) + RIMC[None, None, :] * lit[..., None] * 0.9
    a[..., :3] = np.clip(rgb, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8), 'RGBA')
