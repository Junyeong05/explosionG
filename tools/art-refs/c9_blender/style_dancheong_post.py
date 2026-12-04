"""c11 `dancheong` 후처리: 칠한 나무 판 느낌 (테두리는 더하지 않음 — 알파 그대로).

- 안료 결: 광물 안료의 잔 얼룩 (밝기 ±)
- 나뭇결: 가로로 길게 늘인 잡음 + 옅은 판 이음 줄 (천장 널판)
- 칠 벗겨짐: 드문드문 작은 조각이 벗겨져 어두운 나무가 비침
- 세월: 흰색은 살짝 누렇게, 채도 조금 낮춤
"""
import numpy as np
from PIL import Image

WOOD = np.array([0x2b, 0x1d, 0x15]) / 255


def _noise(h, w, sx, sy, seed):
    """sx, sy 픽셀 크기의 부드러운 잡음 (0..1)."""
    rng = np.random.default_rng(seed)
    gh, gw = h // sy + 3, w // sx + 3
    n = rng.random((gh, gw)).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8)).resize((gw * sx, gh * sy), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[:h, :w] / 255


def post(im):
    a = np.asarray(im, dtype=np.float32) / 255
    H, W = a.shape[:2]
    rgb, A = a[..., :3], a[..., 3]
    # 세월: 흰빛 누렇게 + 채도 조금 낮춤
    L = (rgb @ np.array([0.3, 0.59, 0.11]))[..., None]
    rgb = L + (rgb - L) * 0.92
    rgb = rgb * np.array([1.0, 0.975, 0.92])
    # 안료 결
    g = _noise(H, W, 3, 3, 1) - 0.5
    g2 = _noise(H, W, 14, 14, 2) - 0.5
    rgb = rgb * (1 + g[..., None] * 0.07 + g2[..., None] * 0.06)
    # 나뭇결: 가로로 긴 잡음 줄 + 판 이음 (아주 옅게)
    gr = _noise(H, W, 220, 4, 3)
    gr = np.abs(np.sin(gr * 18.0))
    rgb = rgb * (1 - (gr[..., None] < 0.18) * 0.07)
    ys = np.arange(H)[:, None]
    seam = (np.mod(ys + (_noise(H, W, 300, 40, 4) * 6).astype(int), 190) < 2).astype(np.float32)
    rgb = rgb * (1 - seam[..., None] * 0.22)
    # 칠 벗겨짐: 작은 조각 (가장자리 쪽에 조금 더)
    ch = _noise(H, W, 7, 5, 5) * 0.7 + _noise(H, W, 40, 30, 6) * 0.3
    flake = np.clip((ch - 0.845) / 0.03, 0, 1)
    rgb = rgb * (1 - flake[..., None] * 0.6) + WOOD * flake[..., None] * 0.6
    out = np.concatenate([np.clip(rgb, 0, 1), A[..., None]], -1)
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')
