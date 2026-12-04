"""c10 `print` 후처리: 종이로 오려 낸 테두리 + 종이 결.

판 (#1a1d25) 이 어두워서 먹 그림을 종이 조각 위에 얹는다: 실루엣을 둥글게 넓혀 종이색으로 깔고
(가장자리는 손으로 오린 듯 조금 울퉁불퉁), 종이에는 옅은 섬유 결 · 얼룩, 가장자리 안쪽은 살짝 그을림.
"""
import numpy as np
from PIL import Image, ImageFilter

PAPER = np.array([0xec, 0xdf, 0xc2]) / 255
EDGE = np.array([0xc9, 0xb5, 0x8e]) / 255
MARGIN = 30        # 종이 여백 (raw px, 1024 기준)


def _blur(a, s):
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(s)), dtype=np.float32) / 255


def _noise(h, w, s, seed):
    rng = np.random.default_rng(seed)
    n = rng.random((h // s + 2, w // s + 2)).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8)).resize((w + 2 * s, h + 2 * s), Image.BICUBIC)
    return np.asarray(im, dtype=np.float32)[s:s + h, s:s + w] / 255


def post(im):
    W0, H0 = im.size
    pad = MARGIN * 3
    big = Image.new('RGBA', (W0 + 2 * pad, H0 + 2 * pad), (0, 0, 0, 0))
    big.paste(im, (pad, pad))
    a = np.asarray(big, dtype=np.float32) / 255
    H, W = a.shape[:2]
    A = a[..., 3]
    # 종이 조각: 넓힌 실루엣 (가장자리를 노이즈로 조금 흔듦)
    d = _blur((A > 0.5).astype(np.float32), MARGIN * 0.55)
    rough = (_noise(H, W, 18, 1) - 0.5) * 0.05 + (_noise(H, W, 5, 2) - 0.5) * 0.03
    cut = np.clip((d + rough - 0.06) / 0.04, 0, 1)
    cut = np.maximum(cut, A)
    # 종이 결: 섬유 (가는 노이즈) + 얼룩 (큰 노이즈), 가장자리 안쪽 그을림
    fib = _noise(H, W, 2, 3) - 0.5
    blot = _noise(H, W, 60, 4) - 0.5
    inner = np.clip((d - 0.06) / 0.5, 0, 1)        # 0 = 가장자리, 1 = 안쪽
    paper = PAPER[None, None, :] * (1 + fib[..., None] * 0.05 + blot[..., None] * 0.06)
    paper = paper * (1 - (1 - inner[..., None]) ** 3 * 0.5) + EDGE * ((1 - inner[..., None]) ** 3 * 0.5)
    rgb = a[..., :3]
    out = paper * (1 - A[..., None]) + rgb * A[..., None]
    # 그림 속 종이색 칸에도 같은 결 (먹 · 강조색은 그대로에 가깝게)
    papery = np.clip(1 - np.abs(rgb - PAPER).sum(-1) / 0.12, 0, 1) * A
    out = out * (1 - papery[..., None]) + paper * papery[..., None]
    o = np.concatenate([np.clip(out, 0, 1), cut[..., None]], -1)
    return Image.fromarray((o * 255 + 0.5).astype(np.uint8), 'RGBA')
